"""Web pages and Office files as PDF, made by a renderer of its own (owner 2026-12-14: „Gotenberg"; decisions.md).

With DOCS_RENDER_URL (Compose profile `render`: http://gotenberg:3000) an HTML file – a fetched receipt, an upload, a
mail attachment, a file from a folder, the intake port or the desktop app – is turned into a PDF there and stored with
it: the HTML stays the document's original, bit for bit; the PDF is a derived, machine-made file next to it
(`derived: rendered`, like the unlocked copy of a password-protected PDF) that pages, preview, text and payment codes
are read from. Office files (Word, Excel, PowerPoint, OpenDocument, RTF) get such a PDF too, for their pages; their text
is still read from the file itself (officetext.py) where Docs can. Without a renderer, or when it fails, everything
stays as before: an HTML file goes to the quarantine, an Office file is kept without pages.

Docs never opens an HTML file with a browser engine itself: the renderer runs in its own container (Gotenberg, MIT; its
Chromium and LibreOffice are separate programs in that image) in an internal network without internet, with JavaScript
switched off and every address refused except the converted file itself (compose.yaml). What comes back is checked like
any file from outside (sandbox.check) before it is kept.

The protocol is a small, documented subset of Gotenberg 8, so another renderer (later the desktop app's web view) can
answer the same two routes:

- POST {DOCS_RENDER_URL}/forms/chromium/convert/html – multipart, the page as the file `index.html`; form fields
  paperWidth/paperHeight (inches, A4), marginTop/Bottom/Left/Right (inches), printBackground, skipNetworkIdleEvent.
- POST {DOCS_RENDER_URL}/forms/libreoffice/convert – multipart, the Office file under its own name (the extension says
  the format).
- Both answer 200 with the PDF (application/pdf); GET /health answers 200 when the renderer is up.

Limits: DOCS_RENDER_MAX_MB (default 50) for what is sent and what comes back, DOCS_RENDER_TIMEOUT_S (default 60) per
file, redirects are never followed. Every failure is logged and gives None (the caller keeps today's behaviour); a 404
from the Office route means a renderer without Office (the desktop app's) and is not logged as a failure.

DOCS_RENDER_URL may carry credentials (`http://docs:<secret>@127.0.0.1:<port>`, the desktop app's renderer): they are
sent as HTTP basic auth on every route and never logged or shown (log lines name the route only, the status only
whether the renderer answers). /health needs none.
"""
import logging
import os
import re
import time

import httpx

log = logging.getLogger("docs.render")

TRANSPORT: httpx.BaseTransport | None = None  # tests: a fake renderer
HTML_EXT = ("html", "htm", "xhtml")
# Office formats LibreOffice converts, and how the document page names them ("Made from Word")
OFFICE_KIND = {"doc": "word", "docx": "word", "rtf": "word", "xls": "excel", "xlsx": "excel", "ppt": "powerpoint",
               "pptx": "powerpoint", "odt": "opendocument", "ods": "opendocument", "odp": "opendocument"}
# A4 in inches, margins of 1 cm
PAGE = {"paperWidth": "8.27", "paperHeight": "11.7", "marginTop": "0.39", "marginBottom": "0.39", "marginLeft": "0.39",
        "marginRight": "0.39", "printBackground": "true", "skipNetworkIdleEvent": "true", "preferCssPageSize": "false"}
HTML_ROUTE, OFFICE_ROUTE = "/forms/chromium/convert/html", "/forms/libreoffice/convert"
_HEALTH: dict[str, tuple[float, bool]] = {}
HEALTH_SECONDS = 60


def url() -> str:
    return os.environ.get("DOCS_RENDER_URL", "").strip().rstrip("/")


def _base() -> tuple[str, httpx.BasicAuth | None]:
    """The renderer's address without credentials, and those as basic auth: httpx logs every request's address, so the
    secret never stands in it."""
    u = httpx.URL(url())
    auth = httpx.BasicAuth(u.username, u.password) if u.username or u.password else None
    return str(u.copy_with(username=None, password=None)).rstrip("/"), auth


def enabled() -> bool:
    return bool(url())


def timeout_s() -> float:
    try:
        return max(1.0, float(os.environ.get("DOCS_RENDER_TIMEOUT_S", "60")))
    except ValueError:
        return 60.0


def max_bytes() -> int:
    try:
        return max(1, int(os.environ.get("DOCS_RENDER_MAX_MB", "50"))) * 1024 * 1024
    except ValueError:
        return 50 * 1024 * 1024


def _ext(filename: str) -> str:
    name = (filename or "").lower().rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1] if "." in name else ""


_MARKUP = re.compile(rb"\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*)*<(?:!doctype\s+html|html[\s>])", re.I | re.S)


def is_html(data: bytes, filename: str, declared: str | None = None) -> bool:
    """A web page: by its extension, the declared type or its first bytes (<!doctype html>, <html>)."""
    if _ext(filename) in HTML_EXT:
        return True
    if (declared or "").split(";", 1)[0].strip().lower() in ("text/html", "application/xhtml+xml"):
        return True
    head = data[:2048].lstrip(b"\xef\xbb\xbf")
    return bool(_MARKUP.match(head))


def kind_of(data: bytes, filename: str, declared: str | None = None) -> str | None:
    """html | word | excel | powerpoint | opendocument, or None: nothing the renderer makes a PDF of."""
    if is_html(data, filename, declared):
        return "html"
    return OFFICE_KIND.get(_ext(filename))


def _post(route: str, files: dict, data: dict | None = None) -> bytes | None:
    """One conversion; the PDF, or None (logged) for every failure: not reachable, an error, too large, too slow, no PDF."""
    if not enabled():
        return None
    limit = max_bytes()
    deadline = time.monotonic() + timeout_s()
    try:
        base, auth = _base()
        with httpx.Client(transport=TRANSPORT, timeout=timeout_s(), follow_redirects=False, auth=auth) as c:
            with c.stream("POST", f"{base}{route}", files=files, data=data or {}) as r:
                if r.status_code == 404 and route == OFFICE_ROUTE:  # a renderer without Office (the desktop app's): quietly none
                    log.debug("renderer has no Office route")
                    return None
                if r.status_code != 200:
                    log.warning("renderer %s answered HTTP %s", route, r.status_code)
                    return None
                size = r.headers.get("content-length", "")
                if size.isdigit() and int(size) > limit:
                    log.warning("renderer %s: the PDF is larger than %d MB", route, limit // 2**20)
                    return None
                buf = bytearray()
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > limit:
                        log.warning("renderer %s: the PDF is larger than %d MB", route, limit // 2**20)
                        return None
                    if time.monotonic() > deadline:
                        log.warning("renderer %s took longer than %s s", route, timeout_s())
                        return None
    except httpx.TimeoutException:
        log.warning("renderer %s took longer than %s s", route, timeout_s())
        return None
    except httpx.HTTPError as exc:
        log.warning("renderer %s not reachable (%s)", route, type(exc).__name__)
        _HEALTH.clear()
        return None
    pdf = bytes(buf)
    if not pdf.startswith(b"%PDF-"):
        log.warning("renderer %s sent no PDF", route)
        return None
    return pdf


def html_to_pdf(data: bytes, filename: str) -> bytes | None:
    """A web page as an A4 PDF (Chromium in the renderer, JavaScript off, nothing loaded). None: not made."""
    if not data or len(data) > max_bytes():
        log.info("renderer: %s not sent (empty or larger than %d MB)", _ext(filename) or "file", max_bytes() // 2**20)
        return None
    return _post(HTML_ROUTE, {"files": ("index.html", data, "text/html")}, PAGE)


def office_to_pdf(data: bytes, filename: str) -> bytes | None:
    """An Office file as PDF (LibreOffice in the renderer). None: not made."""
    ext = _ext(filename)
    if ext not in OFFICE_KIND or not data or len(data) > max_bytes():
        return None
    return _post(OFFICE_ROUTE, {"files": (f"document.{ext}", data, "application/octet-stream")})


def to_pdf(data: bytes, filename: str, kind: str) -> bytes | None:
    return html_to_pdf(data, filename) if kind == "html" else office_to_pdf(data, filename)


def health() -> bool | None:
    """None: no renderer set up; else whether it answers GET /health (kept for a minute)."""
    if not enabled():
        return None
    now = time.monotonic()
    got = _HEALTH.get(url())
    if got and now - got[0] < HEALTH_SECONDS:
        return got[1]
    try:
        base, _auth = _base()  # /health needs no credentials
        with httpx.Client(transport=TRANSPORT, timeout=3, follow_redirects=False) as c:
            ok = c.get(f"{base}/health").status_code == 200
    except httpx.HTTPError:
        ok = False
    _HEALTH[url()] = (now, ok)
    return ok
