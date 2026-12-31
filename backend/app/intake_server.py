"""Intake: the only port that has to face the internet (Kristian 2026-12-11: "exposure vermindern: optional nur
konsumierenden port"). It takes files and nothing else: no reading, no search, no settings, no database.

Start in the same image as Docs:  python -m app.intake_server   (port 8091)
- GET  /i/<code>   a small upload page for the person with this intake code (phone: camera or files)
- GET  /i/<code>/sw.js   the intake app's service worker: the page opens without network, with its waiting scans
- POST /i/<code>   files; each is passed to Docs over the internal network (POST /api/v1/intake) with the shared
                   token. Docs checks the code, puts the files on that person's stack and, with the sandbox, checks
                   and reads them there. The folder script (tools/docs-send.*) adds the file's folder and what
                   each folder level is (`folder`, `levels`), extra `tags`.
- /dav/…   the WebDAV intake (dav.py): every request is passed to Docs (/api/v1/intake/dav/…) with the person's app
                   password, which Docs checks; limits per address here (DOCS_DAV_PER_MINUTE, wrong passwords).
- POST /i/<code>/share   the share menu of the phone (Web Share Target of the installed intake app). The intake app's
                   service worker normally takes the share into the app's waiting queue; only without it the share
                   arrives here and is passed on like the upload above (same limits), then the page opens.
Limits: size per file, files per request, requests per address and minute. Docs itself stays in the home network.
"""
import html
import io
import os
import re
import time
from collections import deque
from urllib.parse import quote

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse

app = FastAPI(title="Docs Intake", docs_url=None, redoc_url=None, openapi_url=None)
_hits: dict[str, deque] = {}
_swept = [0.0]
# Intake codes are made by secrets.token_urlsafe(18) (24 characters of A-Z a-z 0-9 _ -); nothing else reaches Docs (S5).
CODE = re.compile(r"[A-Za-z0-9_-]{20,64}")


def _docs() -> str:
    return os.environ.get("DOCS_INTERNAL_URL", "http://docs:8080").rstrip("/")


def _client(timeout: float) -> httpx.Client:
    """To Docs: over the shared Unix socket (DOCS_INTERNAL_SOCKET, N4: no network to Docs), else over DOCS_INTERNAL_URL."""
    sock = os.environ.get("DOCS_INTERNAL_SOCKET", "").strip()
    if sock:
        return httpx.Client(transport=httpx.HTTPTransport(uds=sock), base_url="http://docs", timeout=timeout)
    return httpx.Client(base_url=_docs(), timeout=timeout)


def _path(code: str, rest: str = "") -> str:
    if not CODE.fullmatch(code or ""):
        raise HTTPException(404, "Unknown link.")
    return f"/api/v1/intake/{quote(code, safe='')}{rest}"


def _limit(ip: str) -> None:
    per_min = int(os.environ.get("DOCS_INTAKE_PER_MINUTE", "30"))
    now = time.monotonic()
    if now - _swept[0] > 60 or len(_hits) > 10000:  # forget addresses that were quiet for a minute (S16)
        for k in [k for k, q in _hits.items() if not q or now - q[-1] > 60]:
            _hits.pop(k, None)
        _swept[0] = now
    q = _hits.setdefault(ip, deque())
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= per_min:
        raise HTTPException(429, "Too many requests, try again in a minute.")
    q.append(now)


async def _bounded_body(request: Request, max_bytes: int) -> bytes:
    """The request body, refused as soon as it is larger than allowed (announced or while it streams in)."""
    try:
        announced = int(request.headers.get("content-length") or 0)
    except ValueError:
        raise HTTPException(400, "Bad Content-Length.")
    if announced > max_bytes:
        raise HTTPException(413, "Too large.")
    buf, size = bytearray(), 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > max_bytes:
            raise HTTPException(413, "Too large.")
        buf += chunk
    return bytes(buf)


def _lang(request: Request) -> str:
    from .i18n import lang_of
    return lang_of(request.headers.get("accept-language"))


PAGE_TEXT = {
    "de": {"title": "Docs – Einwurf", "h1": "Einwurf in Docs", "intro": "Dateien und Fotos landen auf dem Stapel von <b>{who}</b>. Sonst kann man hier nichts sehen.",
           "photo": "Foto aufnehmen", "files": "Dateien wählen", "sending": "Wird gesendet …", "ok": "Datei(en) angenommen.", "error": "Fehler",
           "invalid": "Dieser Einwurf-Link gilt nicht (mehr). Den aktuellen Link gibt es in Docs unter Einstellungen › Quellen.",
           "app_name": "Docs Einwurf", "app_short": "Einwurf"},
    "en": {"title": "Docs – intake", "h1": "Send to Docs", "intro": "Files and photos land on the stack of <b>{who}</b>. Nothing else can be seen here.",
           "photo": "Take a photo", "files": "Choose files", "sending": "Sending …", "ok": "file(s) accepted.", "error": "Error",
           "invalid": "This intake link is not valid (any more). The current link is in Docs under Settings › Sources.",
           "app_name": "Docs intake", "app_short": "Intake"},
}

# Security headers of every answer of the intake port; pages get a CSP of their own (`_csp`).
HEADERS = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex"}


def _csp(nonce: str | None = None) -> str:
    script = f"'nonce-{nonce}'" if nonce else "'self'"
    return (f"default-src 'self'; script-src {script}; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            "connect-src 'self'; worker-src 'self' blob:; manifest-src 'self'; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'")


INVALID = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Docs</title><style>body{{margin:0;font:16px/1.5 system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;padding:16px}}
main{{max-width:420px}}</style></head><body><main><h1>Docs</h1><p>{text}</p></main>
<script nonce="{nonce}">if('serviceWorker' in navigator)navigator.serviceWorker.getRegistrations().then(rs=>rs.forEach(r=>{{
if(new URL(r.scope).pathname.replace(/\\/+$/,'')===location.pathname.replace(/\\/+$/,''))r.unregister()}})).catch(()=>{{}})</script></body></html>"""


def _invalid_page(request: Request):
    """A link that is not valid (any more): a page a person understands instead of JSON, and it removes the link's
    service worker, so the installed intake app stops opening the old page from its cache."""
    import secrets
    nonce = secrets.token_urlsafe(16)
    lang = _lang(request)
    body = INVALID.format(lang=lang, text=html.escape(PAGE_TEXT[lang]["invalid"]), nonce=nonce)
    return HTMLResponse(body, status_code=404, headers={**HEADERS, "Cache-Control": "no-store", "Content-Security-Policy": _csp(nonce)})

PAGE = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
:root{--bg:#EEF1F5;--fg:#17202a;--panel:#fff;--accent:#1F6FD1;--muted:#5D6878}
@media (prefers-color-scheme:dark){:root{--bg:#11161d;--fg:#e6ebf1;--panel:#1a222c;--muted:#9aa7b5}}
body{margin:0;font:16px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--fg);display:grid;place-items:center;min-height:100vh}
main{background:var(--panel);border-radius:16px;padding:24px;width:min(420px,calc(100vw - 32px));box-sizing:border-box}
h1{margin:0 0 4px;font-size:22px}p{color:var(--muted);margin:0 0 16px}label{display:block;margin:10px 0;padding:14px;border-radius:12px;
text-align:center;font-weight:600;background:var(--accent);color:#fff;cursor:pointer}label.alt{background:transparent;color:var(--accent);border:1px solid var(--accent)}
input{display:none}#out{margin-top:12px;color:var(--muted)}</style></head><body><main>
<h1>{h1}</h1><p>{intro}</p>
<label>{photo}<input type="file" accept="image/*" capture="environment" multiple></label>
<label class="alt">{files}<input type="file" multiple></label><div id="out"></div></main>
<script>for(const i of document.querySelectorAll('input'))i.onchange=async()=>{const f=new FormData();for(const x of i.files)f.append('files',x,x.name);
const o=document.getElementById('out');o.textContent='{sending}';try{const r=await fetch(location.pathname,{method:'POST',body:f});const j=await r.json();
o.textContent=r.ok?`${j.accepted} {ok}`:(j.detail||'{error}')}catch(e){o.textContent='{error}: '+e}i.value=''}</script></body></html>"""


@app.get("/health")
def health():
    return {"ok": True}


def _token() -> str:
    t = os.environ.get("DOCS_INBOX_TOKEN", "")
    if not t:
        raise HTTPException(503, "Intake is not configured (DOCS_INBOX_TOKEN).")
    return t


def _who(code: str) -> str:
    with _client(20) as c:
        r = c.get(_path(code), headers={"X-Docs-Intake-Token": _token()})
    if r.status_code != 200:
        raise HTTPException(404, "Unknown link.")
    return r.json().get("name", "")


def _web():
    from pathlib import Path
    d = Path(os.environ.get("DOCS_WEB_DIR", "/app/web"))
    return d if (d / "intake.html").exists() else None


@app.get("/i/{code}", response_class=HTMLResponse)
def page(code: str, request: Request):
    """The intake app (scanner with straightening, offline queue) if the web build is there, else a plain upload page."""
    _limit(request.client.host if request.client else "?")
    try:
        who = _who(code)
    except HTTPException as exc:
        if exc.status_code == 404:
            return _invalid_page(request)
        raise
    web = _web()
    head = {**HEADERS, "Cache-Control": "no-store", "Content-Security-Policy": _csp()}
    if web is not None:
        import re
        body = (web / "intake.html").read_text(encoding="utf-8")
        body = re.sub(r'<script[^>]*registerSW\.js[^>]*></script>', "", body)  # the main app's service worker is not for the intake
        body = body.replace("<head>", f'<head><link rel="manifest" href="/i/{html.escape(code)}/manifest.webmanifest">', 1)
        return HTMLResponse(body, headers=head)
    import secrets
    nonce = secrets.token_urlsafe(16)
    lang = _lang(request)
    page = PAGE.replace("{lang}", lang).replace("<script>", f'<script nonce="{nonce}">')
    for k, v in PAGE_TEXT[lang].items():
        page = page.replace("{" + k + "}", v if k != "intro" else v.replace("{who}", html.escape(who)))
    return HTMLResponse(page, headers={**head, "Content-Security-Policy": _csp(nonce)})


@app.get("/i/{code}/who")
def who(code: str, request: Request):
    _limit(request.client.host if request.client else "?")
    return {"name": _who(code), "max_upload_mb": int(os.environ.get("DOCS_MAX_UPLOAD_MB", "100"))}


@app.get("/i/{code}/manifest.webmanifest")
def manifest(code: str, request: Request):
    from fastapi.responses import JSONResponse
    if not CODE.fullmatch(code or ""):
        raise HTTPException(404, "Unknown link.")
    from .filecheck import share_accept
    text = PAGE_TEXT[_lang(request)]
    # In the share menu of Android (Chrome, Edge, Samsung Internet) as its own target: the share goes to the intake
    # app's waiting queue (share-sw.js) and up when there is a connection, also when only the intake port is open.
    share = {"action": f"/i/{code}/share", "method": "POST", "enctype": "multipart/form-data",
             "params": {"title": "title", "text": "text", "url": "url", "files": [{"name": "files", "accept": share_accept()}]}}
    return JSONResponse({"id": f"/i/{code}", "name": text["app_name"], "short_name": text["app_short"], "lang": _lang(request), "start_url": f"/i/{code}",
                         "scope": f"/i/{code}", "display": "standalone", "theme_color": "#1F6FD1", "background_color": "#EEF1F5",
                         "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}],
                         "share_target": share},
                        media_type="application/manifest+json")


# The intake app's service worker (W10): keeps the page and its assets so /i/<code> opens without network; the scans
# and shares themselves wait in the app's queue (IndexedDB), never in here. Only GET of the page, its assets, the colour scheme and /who are
# answered from the cache; uploads always go to the network. A link that is no longer valid (404) is forgotten.
SERVICE_WORKER = """// Docs intake app: offline start for this personal link (generated by the intake port)
// Shares from the phone's share menu (POST <scope>/share) go into the app's waiting queue: share-sw.js of the web app.
try { importScripts('/share-sw.js') } catch (e) { /* no web build: the share goes to the intake port itself */ }
const SCOPE = new URL(self.registration.scope).pathname.replace(/\\/+$/, '')
const CACHE = 'docs-intake-1'
const KEEP = 80
const ASSET = /^\\/(assets\\/|icon-(192|512)\\.png$)/
async function store(key, res) {
  const c = await caches.open(CACHE)
  await c.put(key, res)
  const assets = (await c.keys()).filter(k => ASSET.test(new URL(k.url).pathname))
  for (const k of assets.slice(0, Math.max(0, assets.length - KEEP))) await c.delete(k)
}
async function page(req) {
  try {
    const res = await fetch(req, { cache: 'no-store' })
    if (res.ok) await store(SCOPE, res.clone())
    else if (res.status === 404) await (await caches.open(CACHE)).delete(SCOPE)
    return res
  } catch (e) {
    return (await caches.match(SCOPE)) || Response.error()
  }
}
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const res = await fetch(SCOPE, { cache: 'no-store' })
    if (!res.ok) return
    const html = await res.clone().text()
    await store(SCOPE, res)
    const c = await caches.open(CACHE)
    await c.add('/wb-themes.js').catch(() => undefined)
    for (const m of new Set([...html.matchAll(/(?:src|href)="(\\/assets\\/[^"]+)"/g)].map(x => x[1]))) await c.add(m).catch(() => undefined)
  })().catch(() => undefined).then(() => self.skipWaiting()))
})
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()))
self.addEventListener('fetch', event => {
  const req = event.request
  const url = new URL(req.url)
  if (req.method !== 'GET' || url.origin !== self.location.origin) return
  if (req.mode === 'navigate' && url.pathname.replace(/\\/+$/, '') === SCOPE) event.respondWith(page(req))
  else if (ASSET.test(url.pathname)) {
    event.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => { if (res.ok) store(req, res.clone()); return res })))
  } else if (url.pathname === SCOPE + '/who' || url.pathname === '/wb-themes.js') {
    event.respondWith(fetch(req).then(res => { if (res.ok) store(req, res.clone()); return res }).catch(async () => (await caches.match(req)) || Response.error()))
  }
})
"""


@app.get("/i/{code}/sw.js")
def service_worker(code: str, request: Request):
    from fastapi.responses import Response
    _limit(request.client.host if request.client else "?")
    if not CODE.fullmatch(code or ""):
        raise HTTPException(404, "Unknown link.")
    return Response(SERVICE_WORKER, media_type="text/javascript; charset=utf-8",
                    headers={"Service-Worker-Allowed": f"/i/{code}", "Cache-Control": "no-cache", "X-Robots-Tag": "noindex"})


@app.middleware("http")
async def scans_from_the_app(request: Request, call_next):
    """The installed Docs app sends scans here when Docs itself cannot be reached (VPN off). Only this upload may come
    from another origin; it needs the personal code and gives nothing back but "stored"."""
    response = await call_next(request)
    if request.method == "POST" and request.url.path.startswith("/i/") and request.url.path.endswith("/capture"):
        response.headers["Access-Control-Allow-Origin"] = "*"
    return response


@app.post("/i/{code}/capture")
async def capture(code: str, request: Request):
    """The scan of the intake app (PDF plus camera images) passed through to Docs as it came."""
    _limit(request.client.host if request.client else "?")
    path = _path(code, "/capture")
    max_bytes = (int(os.environ.get("DOCS_MAX_UPLOAD_MB", "100")) + 20) * 1024 * 1024
    body = await _bounded_body(request, max_bytes)
    import asyncio

    def forward():
        with _client(600) as c:
            return c.post(path, content=body, headers={"X-Docs-Intake-Token": _token(), "Content-Type": request.headers.get("content-type", ""),
                                                      "Accept-Language": request.headers.get("accept-language", "")})
    r = await asyncio.to_thread(forward)
    if r.status_code == 202:  # held in the quarantine: taken, like an upload (not an error)
        from fastapi.responses import JSONResponse
        answer = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        return JSONResponse({"ok": False, "quarantined": True, "code": "quarantined", "message": answer.get("message") or answer.get("detail") or ""},
                            status_code=202)
    if r.status_code != 200:
        raise HTTPException(r.status_code if r.status_code in (404, 409, 413, 422) else 502,
                            r.json().get("detail", "Not accepted.") if r.headers.get("content-type", "").startswith("application/json") else "Not accepted.")
    return r.json()


def _static(name: str):
    from fastapi.responses import FileResponse
    web = _web()
    if web is None:
        raise HTTPException(404)
    target = (web / name).resolve()
    if web.resolve() not in target.parents or not target.is_file():
        raise HTTPException(404)
    return FileResponse(target, headers={"Cache-Control": "public, max-age=604800, immutable"} if name.startswith("assets/") else {})


@app.get("/assets/{name}")
def assets(name: str):
    return _static(f"assets/{name}")


@app.get("/share-accept.json")
def share_accept():
    """The file types the share handler checks shared files against (the same list as the main app's)."""
    resp = _static("share-accept.json")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/share-sw.js")
def share_sw():
    """The share handler the intake app's service worker imports (the same file as in the main app)."""
    resp = _static("share-sw.js")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/wb-themes.js")
def wb_themes():
    """The colour scheme script the page loads first (the same file as in the main app)."""
    resp = _static("wb-themes.js")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/icon-192.png")
def icon192():
    return _static("icon-192.png")


@app.get("/icon-512.png")
def icon512():
    return _static("icon-512.png")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """nosniff, no referrer, no framing for every answer (Niedrig: intake page without security headers)."""
    response = await call_next(request)
    for k, v in HEADERS.items():
        response.headers.setdefault(k, v)
    return response


@app.middleware("http")
async def size_first(request: Request, call_next):
    """Refuse an upload whose announced size is too large before its body is read (S16)."""
    if request.method == "POST" and request.url.path.startswith("/i/"):
        limit = int(os.environ.get("DOCS_MAX_UPLOAD_MB", "100")) * int(os.environ.get("DOCS_INTAKE_MAX_FILES", "20")) * 1024 * 1024 + 20 * 1024 * 1024
        try:
            if int(request.headers.get("content-length") or 0) > limit:
                from fastapi.responses import JSONResponse
                return JSONResponse({"detail": "Too large."}, status_code=413)
        except ValueError:
            pass
    return await call_next(request)


# What the folder script gives with a file (its folder names, given.py in Docs): passed on cut to these limits; Docs
# itself checks and cuts them further.
MAX_GIVEN, MAX_GIVEN_LEN = 20, 300


def _given(tags: list[str], correspondent: str | None, doctype: str | None, field: list[str], folder: str | None = None,
           levels: str | None = None) -> dict:
    out: dict = {}
    for key, values in (("tags", tags), ("field", field)):
        kept = [v[:MAX_GIVEN_LEN] for v in values if v and v.strip()][:MAX_GIVEN]
        if kept:
            out[key] = kept
    for key, value, most in (("correspondent", correspondent, MAX_GIVEN_LEN), ("doctype", doctype, MAX_GIVEN_LEN),
                             ("folder", folder, 4 * MAX_GIVEN_LEN), ("levels", levels, 4 * MAX_GIVEN_LEN)):
        if value and value.strip():
            out[key] = value[:most]
    return out


def _forward(code: str, request: Request, files: list[UploadFile], title: str | None = None, given: dict | None = None) -> dict:
    """Files to Docs for the person of the code, with the limits of the intake port; Docs checks and stores them."""
    _limit(request.client.host if request.client else "?")
    path = _path(code)
    if len(files) > int(os.environ.get("DOCS_INTAKE_MAX_FILES", "20")):
        raise HTTPException(413, "Too many files at once.")
    max_bytes = int(os.environ.get("DOCS_MAX_UPLOAD_MB", "100")) * 1024 * 1024
    parts = []
    for f in files:
        data = f.file.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(413, f"{f.filename}: too large.")
        parts.append(("files", (f.filename or "datei", data, f.content_type or "application/octet-stream")))
    with _client(600) as c:
        form = {**({"title": title} if title else {}), **(given or {})}
        r = c.post(path, files=parts, data=form or None,
                   headers={"X-Docs-Intake-Token": _token(), "Accept-Language": request.headers.get("accept-language", "")})
    if r.status_code != 200:
        raise HTTPException(r.status_code if r.status_code in (400, 404, 413, 429) else 502, r.json().get("detail", "Not accepted.") if r.headers.get("content-type", "").startswith("application/json") else "Not accepted.")
    return r.json()


@app.post("/i/{code}")
def upload(code: str, request: Request, files: list[UploadFile] = File(...), tags: list[str] = Form([]),
           correspondent: str | None = Form(None), doctype: str | None = Form(None), field: list[str] = Form([]),
           folder: str | None = Form(None), levels: str | None = Form(None)):
    """Files from the page or the folder script (tools/docs-send.*): `folder` (the file's sub-folder path) with `levels`
    (what each folder level is), extra `tags`; `correspondent`, `doctype` and repeated `field` (Name=Value)."""
    return _forward(code, request, files, given=_given(tags, correspondent, doctype, field, folder, levels))


SHARE_TEXT = {"de": {"title": "Docs – Teilen", "failed": "Das Geteilte kam nicht an:", "back": "Zum Einwurf"},
              "en": {"title": "Docs – share", "failed": "The share did not arrive:", "back": "To the intake"}}


@app.post("/i/{code}/share")
def share(code: str, request: Request, files: list[UploadFile] = File([]), title: str | None = Form(None),
          text: str | None = Form(None), url: str | None = Form(None)):
    """The share menu without the intake app's service worker: passed on like an upload (same limits and checks),
    then the intake page opens. Shared text or a link without files becomes a note (sharing.py)."""
    from fastapi.responses import RedirectResponse
    from starlette.datastructures import Headers
    from .sharing import note
    parts = [f for f in files if f.filename or f.size]
    if not parts and (n := note(title, text, url)):
        parts = [UploadFile(io.BytesIO(n[1]), filename=n[0], size=len(n[1]), headers=Headers({"content-type": "text/plain; charset=utf-8"}))]
    try:
        if not parts:
            raise HTTPException(422, "Nothing was shared.")
        out = _forward(code, request, parts, (title or "").strip()[:300] or None if len(parts) == 1 else None)
    except HTTPException as exc:
        if exc.status_code == 404:
            return _invalid_page(request)
        import secrets
        nonce, lang = secrets.token_urlsafe(16), _lang(request)
        tx = SHARE_TEXT[lang]
        body = INVALID.format(lang=lang, nonce=nonce, text=f'{html.escape(tx["failed"])} {html.escape(str(exc.detail))}<br><a href="/i/{html.escape(code)}">{html.escape(tx["back"])}</a>')
        body = re.sub(r"<script.*?</script>", "", body, flags=re.S).replace("<title>Docs</title>", f"<title>{html.escape(tx['title'])}</title>")
        return HTMLResponse(body, status_code=exc.status_code, headers={**HEADERS, "Cache-Control": "no-store", "Content-Security-Policy": _csp(nonce)})
    taken = out.get("accepted", 0) + sum(1 for e in out.get("errors", []) if e.get("status") in (202, 409))
    return RedirectResponse(f"/i/{code}?stored={taken}&refused={len(parts) - taken}", status_code=303)


# --- WebDAV intake (dav.py): passed to Docs over the internal socket, with the limits per address kept here ---------

DAV_METHODS = ["OPTIONS", "PROPFIND", "PROPPATCH", "MKCOL", "PUT", "DELETE", "MOVE", "COPY", "LOCK", "UNLOCK", "GET", "HEAD"]


def _dav_forward(method: str, path: str, headers: dict, body: bytes) -> httpx.Response:
    with _client(600) as c:
        return c.request(method, f"/api/v1/intake/dav/{quote(path)}", content=body,
                         headers={**headers, "X-Docs-Intake-Token": _token()})


async def _dav(request: Request, path: str):
    import asyncio
    from fastapi.responses import Response
    from . import dav
    if request.method == "OPTIONS":
        return Response(status_code=200, headers={**dav.HEADERS, "Content-Length": "0"})
    ip = request.client.host if request.client else "?"
    if wait := dav.LIMITS.allow(ip):
        return Response("Too many requests, try again later.", status_code=429, headers={"Retry-After": str(wait)})
    heads = {k: v for k in dav.FORWARD if k != "content-length" and (v := request.headers.get(k))}
    if request.method == "PUT":  # the password first: a body is read only for a person Docs knows
        probe = await asyncio.to_thread(_dav_forward, "HEAD", "", {k: v for k, v in heads.items() if k == "authorization"}, b"")
        if probe.status_code == 401:
            if heads.get("authorization"):
                dav.LIMITS.failed(ip)
            return Response(probe.content, status_code=401, headers={k: probe.headers[k] for k in dav.BACK if k in probe.headers})
        limit = int(os.environ.get("DOCS_MAX_UPLOAD_MB", "100")) * 1024 * 1024
        try:
            if int(request.headers.get("x-expected-entity-length") or 0) > limit:
                raise HTTPException(413, "Too large.")
        except ValueError:
            raise HTTPException(400, "Bad X-Expected-Entity-Length.")
    else:
        limit = dav.MAX_XML
    body = await _bounded_body(request, limit)
    r = await asyncio.to_thread(_dav_forward, request.method, path, heads, body)
    if r.status_code == 401 and heads.get("authorization"):
        dav.LIMITS.failed(ip)
    return Response(r.content, status_code=r.status_code, headers={k: r.headers[k] for k in dav.BACK if k in r.headers})


@app.api_route("/dav", methods=DAV_METHODS, include_in_schema=False)
async def dav_root(request: Request):
    """WebDAV intake: a folder to copy files into with the person's app password (README › Security)."""
    return await _dav(request, "")


@app.api_route("/dav/{path:path}", methods=DAV_METHODS, include_in_schema=False)
async def dav_path(request: Request, path: str):
    return await _dav(request, path)


@app.options("/", include_in_schema=False)
def dav_server_options():
    from fastapi.responses import Response
    from . import dav
    return Response(status_code=200, headers={**dav.HEADERS, "Content-Length": "0"})


def main() -> None:
    missing = [n for n in ['DOCS_INBOX_TOKEN'] if not os.environ.get(n)]
    if missing:
        raise SystemExit(f"Set {', '.join(missing)} in .env (see examples/team-full.env).")
    import uvicorn
    if os.environ.get("DOCS_DATABASE_URL"):
        print("Warning: DOCS_DATABASE_URL is set in the intake; it is not used and should be removed.", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("DOCS_INTAKE_PORT", "8091")), workers=1, access_log=False, proxy_headers=True,
                forwarded_allow_ips=os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1"))


if __name__ == "__main__":
    main()
