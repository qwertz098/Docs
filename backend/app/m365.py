"""Microsoft 365 as a source: OneDrive (personal, work or school) and SharePoint document libraries over Microsoft
Graph, next to folder and WebDAV sources (sources.py). Kristian 2026-12-11: "Alles umsetzen bitte, auch die späteren
Punkte".

- **Sign-in:** the OAuth 2.0 device code flow against the owner's own app registration (client id and tenant in the
  source; a public client, no secret anywhere). Docs shows a code, the administrator enters it at Microsoft's page;
  the refresh token is stored encrypted like every source password (mail.encrypt) and renewed on every use. Scopes:
  `Files.Read.All` when files are kept, `Files.ReadWrite.All` when they are moved or deleted, plus `User.Read` (the
  account's name) and `offline_access`. Changing client id, tenant or "after" to something that needs more rights
  asks for the sign-in again.
- **Folder:** a drive (/me/drives) and a folder in it, or the address of a SharePoint library or folder (resolved over
  /shares). Sub-folder names can become tags, as with folder sources.
- **New files:** delta queries. A personal OneDrive gives the delta of the folder itself; OneDrive for Business and
  SharePoint only of the drive's root, so Docs keeps the ids of the folders below the chosen one and ignores the rest
  (it never stores names of files elsewhere in the drive). The delta link is kept, so each run asks only for changes.
- **Afterwards:** keep (remembered), move to the sub-folder Docs-abgelegt (refused files to Docs-abgelehnt) or delete
  (OneDrive's recycle bin), as with folder sources. Every file goes through the same checks, sandbox and quarantine
  (filing.add_document); files above the upload limit are refused before they are downloaded.
- **Network:** only Microsoft's sign-in and Graph hosts of the chosen cloud (DOCS_M365_CLOUD), always https, through
  the pinned transport of net.py (no internal addresses). Links Graph returns (next pages, downloads) are followed only
  to those hosts and to Microsoft's download hosts (*.sharepoint.com, *.1drv.com, …; DOCS_M365_DOWNLOAD_HOSTS adds
  more); the access token is never sent to a download host.
- **Contact data rule:** this transfers only the owner's own files from their own cloud into Docs; no document
  content or contact data goes to Microsoft.

Operator presets (Compose `.env`): DOCS_M365_CLIENT_ID, DOCS_M365_TENANT (default `common`), DOCS_M365_CLOUD
(`global`, `usgov`, `usgov-dod`, `china`), DOCS_M365_DOWNLOAD_HOSTS."""
import base64
import copy
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import quote, urlparse

import httpx

from . import schemas as s
from .commands import CommandError

CLOUDS = {"global": ("login.microsoftonline.com", "graph.microsoft.com"),
          "usgov": ("login.microsoftonline.us", "graph.microsoft.us"),
          "usgov-dod": ("login.microsoftonline.us", "dod-graph.microsoft.us"),
          "china": ("login.chinacloudapi.cn", "microsoftgraph.chinacloudapi.cn")}
DOWNLOAD_SUFFIXES = (".sharepoint.com", ".sharepoint.us", ".sharepoint.cn", ".sharepoint-df.com", ".1drv.com", ".1drv.ms",
                     ".livefilestore.com", ".onedrive.com", ".microsoftpersonalcontent.com")
CLIENT_ID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
TENANT = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,99}")
SELECT = "id,name,size,file,folder,root,deleted,parentReference,lastModifiedDateTime"
MAX_PAGES = 50  # per run; a large first sync continues in the next run
MAX_KEPT = 20000  # folders and waiting files kept in the source's state
TRANSPORT: httpx.BaseTransport | None = None  # tests: a mocked Microsoft
_tokens: dict[str, tuple[str, float]] = {}  # source id -> (access token, expiry); in memory only


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def defaults() -> dict:
    return {"client_id": _env("DOCS_M365_CLIENT_ID"), "tenant": _env("DOCS_M365_TENANT", "common"), "cloud": cloud()}


def cloud() -> str:
    c = _env("DOCS_M365_CLOUD", "global").lower()
    return c if c in CLOUDS else "global"


def hosts() -> tuple[str, str]:
    return CLOUDS[cloud()]


def download_ok(url: str) -> bool:
    u = urlparse(url)
    host = (u.hostname or "").lower()
    extra = tuple("." + x.strip().lower().lstrip("*.") for x in _env("DOCS_M365_DOWNLOAD_HOSTS").split(",") if x.strip())
    return u.scheme == "https" and any(host.endswith(sfx) or host == sfx[1:] for sfx in DOWNLOAD_SUFFIXES + extra)


def check_settings(client_id: str, tenant: str) -> tuple[str, str]:
    client_id, tenant = (client_id or "").strip(), (tenant or "").strip() or "common"
    if not CLIENT_ID.fullmatch(client_id):
        raise CommandError("Microsoft 365: the application (client) id of your app registration looks like "
                           "00000000-0000-0000-0000-000000000000.", 400, code="m365_client_id")
    if not TENANT.fullmatch(tenant):
        raise CommandError("Microsoft 365: tenant is common, organizations, consumers, a tenant id or a domain.", 400, code="m365_tenant")
    return client_id, tenant


def scope(after: str) -> str:
    files = "Files.Read.All" if after == "keep" else "Files.ReadWrite.All"
    return f"offline_access User.Read {files}"


def needs_write(after: str) -> bool:
    return after != "keep"


def mail_scope(after: str) -> str:
    """Outlook mail (m365_mail.py): read only when mails are kept, else read and write (move, mark read, category)."""
    return f"offline_access User.Read {'Mail.Read' if after == 'keep' else 'Mail.ReadWrite'}"


def scope_for(x) -> str:
    st = x.m365 or {}
    return mail_scope(st.get("after", "keep")) if st.get("mail") else scope(x.after)


def state(x) -> dict:
    return copy.deepcopy(x.m365 or {})


def _http(session) -> httpx.Client:
    if TRANSPORT is not None:
        return httpx.Client(transport=TRANSPORT, timeout=60, follow_redirects=False)
    from .net import pinned_transport
    return httpx.Client(transport=pinned_transport(session), timeout=60, follow_redirects=False)


def _raw_error(r: httpx.Response) -> str:
    """Microsoft's own text of an error, as it came (with its trace and correlation ids): only for "details"."""
    try:
        body = r.json()
    except ValueError:
        return (r.text or "")[:500]
    err = body.get("error")
    if isinstance(err, dict):
        inner = err.get("innerError") or {}
        ids = " ".join(f"{k}: {inner[k]}" for k in ("request-id", "client-request-id", "date") if isinstance(inner, dict) and inner.get(k))
        return f"{err.get('code') or ''}: {err.get('message') or ''} {ids}".strip()[:500]
    return str(body.get("error_description") or err or "")[:500]


_TRACE = re.compile(r"(?<!\s)\s*+(Trace ID|Correlation ID|Timestamp|request-id|client-request-id)\s*+:\s*+\S+(\s+\S+Z)?", re.I)  # blanks: from the start of a run, possessive


def _error_text(r: httpx.Response) -> str:
    """Microsoft's text without trace ids and timestamps (fourth review: those go to "details")."""
    text = _raw_error(r)
    text = _TRACE.sub("", text)
    text = re.sub(r"^\s*AADSTS\d+:\s*", "", text)
    return text.strip().rstrip(".")[:200]


# Known Microsoft errors (AADSTS codes of the sign-in, codes of Graph): a clear text and its own code, which the web app
# translates (`errCode_<code>`); Microsoft's own text stays under "details".
_KNOWN: dict[str, tuple[str, str]] = {
    "AADSTS700016": ("m365_app_unknown", "Microsoft 365 does not know this application (client) id: check it in the app registration."),
    "AADSTS7000218": ("m365_public_client", "Microsoft 365: allow public client flows in the app registration (Authentication)."),
    "AADSTS50020": ("m365_other_tenant", "This Microsoft account does not belong to the tenant of the source."),
    "AADSTS65001": ("m365_consent", "Microsoft 365: the permissions have not been granted (consent) yet."),
    "AADSTS90002": ("m365_tenant_unknown", "Microsoft 365 does not know this tenant."),
    "AADSTS50126": ("m365_signin_required", "Microsoft 365: please sign in again."),
    "AADSTS700082": ("m365_signin_required", "Microsoft 365: please sign in again."),
    "accessDenied": ("m365_forbidden", "Microsoft 365: no access to this folder or library."),
    "itemNotFound": ("m365_not_found", "Microsoft 365: not found (was the folder moved or deleted?)."),
    "activityLimitReached": ("m365_throttled", "Microsoft 365 asks to wait (too many requests); the next run continues."),
}


def _known(r: httpx.Response) -> tuple[str, str] | None:
    raw = _raw_error(r)
    for key, hit in _KNOWN.items():
        if re.search(rf"\b{key}\b", raw):
            return hit
    try:
        codes = r.json().get("error_codes") or []
    except (ValueError, AttributeError):
        codes = []
    for c in codes if isinstance(codes, list) else []:
        if f"AADSTS{c}" in _KNOWN:
            return _KNOWN[f"AADSTS{c}"]
    return None


def _ms_error(r: httpx.Response, text: str, status: int, code: str, **extra) -> CommandError:
    """A Microsoft error for the person: a known one in clear words, otherwise `text`; Microsoft's own wording with its
    trace ids only as `details` (the web app shows it folded away)."""
    known = _known(r)
    if known is not None:
        code, text = known
    raw = _raw_error(r)
    return CommandError(text, status, code=code, **({"details": raw} if raw else {}), **extra)


# --- sign-in (device code flow) -----------------------------------------------------------------------------------------

def _login_url(st: dict, path: str) -> str:
    login, _ = hosts()
    return f"https://{login}/{quote(st['tenant'], safe='')}/oauth2/v2.0/{path}"


def start_signin(session, x) -> dict:
    from .mail import encrypt
    st = state(x)
    if not st.get("client_id"):
        raise CommandError("Microsoft 365: enter the application (client) id of your app registration first.", 400, code="m365_client_id")
    with _http(session) as c:
        r = c.post(_login_url(st, "devicecode"), data={"client_id": st["client_id"], "scope": scope_for(x)})
    if r.status_code != 200:
        raise _ms_error(r, f"Microsoft 365 refuses the sign-in: {_error_text(r) or r.status_code}", 502, "m365_signin_failed")
    d = r.json()
    uri = str(d.get("verification_uri") or d.get("verification_url") or "")
    if not uri.startswith("https://") or not d.get("device_code") or not d.get("user_code"):
        raise CommandError("Microsoft 365 sent an unexpected answer to the sign-in.", 502, code="m365_signin_failed")
    interval = max(1, int(d.get("interval") or 5))
    expires = time.time() + int(d.get("expires_in") or 900)
    st["device"] = {"code": encrypt(str(d["device_code"])), "expires": expires, "interval": interval, "scope": scope_for(x)}
    x.m365 = st
    return {"user_code": str(d["user_code"])[:20], "verification_uri": uri[:200], "interval": interval,
            "expires_at": datetime.fromtimestamp(expires, timezone.utc), "message": str(d.get("message") or "")[:400]}


def poll_signin(session, x) -> str:
    """One look at the token endpoint: pending | done | declined | expired. Saves the refresh token when done."""
    from .mail import decrypt, encrypt
    st = state(x)
    dev = st.get("device")
    if not dev:
        return "done" if x.password_enc else "expired"
    if time.time() > float(dev.get("expires") or 0):
        st.pop("device", None)
        x.m365 = st
        return "expired"
    with _http(session) as c:
        r = c.post(_login_url(st, "token"), data={"grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                                                  "client_id": st["client_id"], "device_code": decrypt(dev["code"])})
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code == 200 and body.get("access_token"):
        if not body.get("refresh_token"):
            raise CommandError("Microsoft 365 gave no refresh token (is offline_access allowed?).", 502, code="m365_signin_failed")
        x.password_enc = encrypt(body["refresh_token"])
        _tokens[x.id] = (body["access_token"], time.time() + int(body.get("expires_in") or 3600) - 120)
        st.pop("device", None)
        st["scope"] = dev.get("scope") or scope_for(x)
        x.m365 = st
        me = Graph(session, x).json("GET", "/me", params={"$select": "userPrincipalName,mail,displayName"})
        x.username = str(me.get("userPrincipalName") or me.get("mail") or me.get("displayName") or "")[:200] or None
        return "done"
    err = body.get("error")
    if err == "authorization_pending":
        return "pending"
    if err == "slow_down":
        dev["interval"] = int(dev.get("interval") or 5) + 5
        x.m365 = st
        return "pending"
    st.pop("device", None)
    x.m365 = st
    if err == "authorization_declined":
        return "declined"
    if err in ("expired_token", "bad_verification_code", "code_expired"):
        return "expired"
    raise _ms_error(r, f"Microsoft 365 sign-in failed: {_error_text(r) or r.status_code}", 502, "m365_signin_failed")


def sign_out(x) -> None:
    st = state(x)
    for k in ("device", "scope"):
        st.pop(k, None)
    x.m365 = st
    x.password_enc = None
    x.username = None
    _tokens.pop(x.id, None)


# --- Graph -------------------------------------------------------------------------------------------------------------

class Graph:
    def __init__(self, session, x):
        self.session, self.x = session, x
        self.login, self.host = hosts()
        self.base = f"https://{self.host}/v1.0"

    def token(self, force: bool = False) -> str:
        from .mail import decrypt, encrypt
        cached = _tokens.get(self.x.id)
        if cached and not force and cached[1] > time.time():
            return cached[0]
        if not self.x.password_enc:
            raise CommandError("Microsoft 365: not signed in (Settings › Sources › Sign in).", 400, code="m365_signin_required")
        st = state(self.x)
        with _http(self.session) as c:
            r = c.post(_login_url(st, "token"), data={"grant_type": "refresh_token", "client_id": st.get("client_id", ""),
                                                      "refresh_token": decrypt(self.x.password_enc),
                                                      "scope": st.get("scope") or scope_for(self.x)})
        body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        if r.status_code != 200 or not body.get("access_token"):
            if body.get("error") in ("invalid_grant", "interaction_required", "invalid_client", "unauthorized_client"):
                raise _ms_error(r, "Microsoft 365: please sign in again.", 400, "m365_signin_required")
            raise _ms_error(r, f"Microsoft 365 sign-in answers {r.status_code}: {_error_text(r)}", 502, "m365_error")
        if body.get("refresh_token"):  # Microsoft rotates refresh tokens: keep the newest
            self.x.password_enc = encrypt(body["refresh_token"])
        tok = str(body["access_token"])
        _tokens[self.x.id] = (tok, time.time() + int(body.get("expires_in") or 3600) - 120)
        return tok

    def url(self, path: str) -> str:
        if path.startswith("https://"):
            u = urlparse(path)
            if (u.hostname or "").lower() != self.host:
                raise CommandError("Microsoft Graph sent a link to another host; not followed.", 502, code="m365_outside")
            return path
        return self.base + path

    def request(self, method: str, path: str, ok: tuple[int, ...] = (), **kw) -> httpx.Response:
        url = self.url(path)
        with _http(self.session) as c:
            extra = kw.pop("headers", None) or {}
            for attempt in (0, 1):
                r = c.request(method, url, headers={**extra, "Authorization": f"Bearer {self.token(force=attempt > 0)}"}, **kw)
                if r.status_code != 401:
                    break
        if r.status_code in ok or r.status_code < 400:
            return r
        if r.status_code in (429, 503):
            raise CommandError("Microsoft 365 asks to wait (too many requests); the next run continues.", 503, code="m365_throttled")
        if r.status_code == 401:
            raise CommandError("Microsoft 365: please sign in again.", 400, code="m365_signin_required")
        if r.status_code == 403:
            raise _ms_error(r, "Microsoft 365: no access to this folder or library.", 403, "m365_forbidden")
        if r.status_code == 404:
            raise CommandError("Microsoft 365: not found (was the folder moved or deleted?).", 404, code="m365_not_found")
        raise _ms_error(r, f"Microsoft Graph answers {r.status_code}: {_error_text(r)}", 502, "m365_error", graph_status=r.status_code)

    def json(self, method: str, path: str, **kw) -> dict:
        r = self.request(method, path, **kw)
        try:
            return r.json()
        except ValueError:
            raise CommandError("Microsoft Graph sent no JSON.", 502, code="m365_error")

    def download(self, drive: str, item: str, max_bytes: int) -> bytes:
        r = self.request("GET", f"/drives/{quote(drive, safe='')}/items/{quote(item, safe='')}/content", ok=(302,))
        if r.status_code in (301, 302, 303, 307, 308):
            loc = r.headers.get("location", "")
            if not download_ok(loc):
                raise CommandError("Microsoft 365 sent a download address outside Microsoft's download hosts; not followed.", 502,
                                   code="m365_outside")
            buf = bytearray()
            with _http(self.session) as c:  # a pre-authenticated, short-lived link: no access token goes along
                with c.stream("GET", loc) as d:
                    if d.status_code != 200:
                        raise CommandError(f"Microsoft 365 download answers {d.status_code}.", 502, code="m365_error")
                    for chunk in d.iter_bytes():
                        buf += chunk
                        if len(buf) > max_bytes:
                            raise CommandError("The file is larger than the upload limit.", 422, code="too_large")
            return bytes(buf)
        if len(r.content) > max_bytes:
            raise CommandError("The file is larger than the upload limit.", 422, code="too_large")
        return r.content


# --- choosing the folder -------------------------------------------------------------------------------------------------

class DriveOut(s.BaseModel):
    id: str
    name: str
    kind: str = s.Field(description="personal | business | documentLibrary")
    owner: str | None = None


class FolderOut(s.BaseModel):
    id: str
    name: str
    children: int | None = None


class BrowseOut(s.BaseModel):
    drives: list[DriveOut] = []
    drive_id: str | None = None
    item_id: str | None = None
    path: str | None = s.Field(None, description="Where the shown folder is (drive › folder › …)")
    parent_id: str | None = None
    folders: list[FolderOut] = []


def _drive_out(d: dict) -> DriveOut:
    owner = ((d.get("owner") or {}).get("user") or {}).get("displayName") or ((d.get("owner") or {}).get("group") or {}).get("displayName")
    return DriveOut(id=str(d.get("id")), name=str(d.get("name") or d.get("driveType") or "OneDrive")[:200],
                    kind=str(d.get("driveType") or ""), owner=owner)


def _path_of(item: dict, drive_name: str) -> str:
    p = ((item.get("parentReference") or {}).get("path") or "")
    p = p.split(":", 1)[1] if ":" in p else ""
    parts = [x for x in p.split("/") if x] + ([item.get("name")] if "root" not in item and item.get("name") else [])
    return " › ".join([drive_name] + [str(x) for x in parts])


def browse(session, x, drive_id: str | None, item_id: str | None, url: str | None) -> BrowseOut:
    g = Graph(session, x)
    out = BrowseOut()
    if url:
        u = urlparse(url.strip())
        if u.scheme != "https" or not u.hostname:
            raise CommandError("The address of the library or folder starts with https://", 400, code="bad_url")
        share = "u!" + base64.urlsafe_b64encode(url.strip().encode()).decode().rstrip("=")
        item = g.json("GET", f"/shares/{share}/driveItem", params={"$select": "id,name,folder,root,parentReference"})
        if "folder" not in item and "root" not in item:
            raise CommandError("That address is a file, not a folder or library.", 400, code="m365_not_folder")
        drive_id, item_id = str((item.get("parentReference") or {}).get("driveId") or ""), str(item["id"])
        if not drive_id:
            raise CommandError("Microsoft 365 did not say which drive that folder is in.", 502, code="m365_error")
    if not drive_id:
        drives = g.json("GET", "/me/drives").get("value") or []
        out.drives = [_drive_out(d) for d in drives][:100]
        return out
    d = g.json("GET", f"/drives/{quote(drive_id, safe='')}", params={"$select": "id,name,driveType,owner"})
    path = f"/drives/{quote(drive_id, safe='')}/" + (f"items/{quote(item_id, safe='')}" if item_id else "root")
    item = g.json("GET", path, params={"$select": "id,name,folder,root,parentReference"})
    if "folder" not in item and "root" not in item:
        raise CommandError("That is a file, not a folder.", 400, code="m365_not_folder")
    out.drive_id, out.item_id = drive_id, str(item["id"])
    out.path = _path_of(item, _drive_out(d).name)
    out.parent_id = None if "root" in item else (item.get("parentReference") or {}).get("id")
    nxt: str | None = path + "/children"
    params: dict | None = {"$select": "id,name,folder", "$top": "200"}
    pages = 0
    while nxt and pages < 10:
        page = g.json("GET", nxt, params=params)
        out.folders += [FolderOut(id=str(c["id"]), name=str(c.get("name") or "")[:200], children=(c.get("folder") or {}).get("childCount"))
                        for c in page.get("value") or [] if "folder" in c]
        nxt, params, pages = page.get("@odata.nextLink"), None, pages + 1
    out.folders.sort(key=lambda f: f.name.lower())
    return out


def choose(session, x, drive_id: str, item_id: str) -> None:
    g = Graph(session, x)
    d = g.json("GET", f"/drives/{quote(drive_id, safe='')}", params={"$select": "id,name,driveType,owner"})
    item = g.json("GET", f"/drives/{quote(drive_id, safe='')}/items/{quote(item_id, safe='')}",
                  params={"$select": "id,name,folder,root,parentReference,webUrl"})
    if "folder" not in item and "root" not in item:
        raise CommandError("That is a file, not a folder.", 400, code="m365_not_folder")
    st = state(x)
    if (st.get("drive_id"), st.get("item_id")) != (drive_id, str(item["id"])):
        for k in ("delta", "next", "folders", "pending"):
            st.pop(k, None)
        x.seen, x.refused = [], []
    st.update(drive_id=drive_id, item_id=str(item["id"]), drive_type=str(d.get("driveType") or ""))
    x.m365 = st
    x.path = _path_of(item, _drive_out(d).name)[:1000]


# --- new files (delta) ---------------------------------------------------------------------------------------------------

def _where(folders: dict, target: str, parent: str | None, recursive: bool) -> tuple[str, list[str]]:
    """Where a parent folder lies: ("below", sub-folder names from the chosen folder down), ("elsewhere", []) – outside,
    or in a folder Docs writes to itself, or deeper while sub-folders are off – or ("unknown", []) while a first sync
    has not yet delivered every folder."""
    from .sources import DONE_DIR, REJECTED_DIR
    names: list[str] = []
    cur = parent
    for _ in range(64):
        if cur == target:
            names.reverse()
            return ("below", names) if recursive or not names else ("elsewhere", [])
        if cur is None:
            return "elsewhere", []
        f = folders.get(cur)
        if f is None:
            return "unknown", []
        if f[0] in (DONE_DIR, REJECTED_DIR):
            return "elsewhere", []
        names.append(f[0])
        cur = f[1]
    return "elsewhere", []


def list_files(session, x, skip: set[str]) -> tuple[list[tuple[str, list[str], str]], dict[str, str]]:
    """[(item id, sub-folder names, seen key)] of the files waiting below the chosen folder, and their names."""
    st = state(x)
    drive, target = st.get("drive_id"), st.get("item_id")
    if not drive or not target:
        raise CommandError("Microsoft 365: choose a folder first (Settings › Sources).", 400, code="m365_no_folder")
    g = Graph(session, x)
    folders: dict[str, list] = st.get("folders") or {}
    pending: dict[str, dict] = st.get("pending") or {}
    folders[target] = folders.get(target) or ["", None]
    if st.get("drive_type") == "personal":
        start = f"/drives/{quote(drive, safe='')}/items/{quote(target, safe='')}/delta"
    else:  # OneDrive for Business and SharePoint: delta only for the whole drive
        start = f"/drives/{quote(drive, safe='')}/root/delta"
    nxt = st.get("next") or st.get("delta") or start
    params: dict | None = None if (st.get("next") or st.get("delta")) else {"$select": SELECT}
    done = False
    for _ in range(MAX_PAGES):
        r = g.request("GET", nxt, params=params, ok=(410,))
        params = None
        if r.status_code == 410:  # the delta link is too old: start over (files already taken are remembered)
            folders, pending, nxt, params = {target: ["", None]}, {}, start, {"$select": SELECT}
            st.pop("delta", None)
            continue
        page = r.json()
        for it in page.get("value") or []:
            iid = str(it.get("id") or "")
            if not iid or iid == target:
                continue
            parent = (it.get("parentReference") or {}).get("id")
            if "deleted" in it:
                folders.pop(iid, None)
                pending.pop(iid, None)
            elif "folder" in it or "root" in it:
                folders[iid] = [str(it.get("name") or ""), parent]
            elif "file" in it:
                pending[iid] = {"n": str(it.get("name") or iid)[:255], "p": parent, "s": it.get("size"),
                                "m": it.get("lastModifiedDateTime")}
        if page.get("@odata.deltaLink"):
            st["delta"] = page["@odata.deltaLink"]
            st.pop("next", None)
            done = True
            break
        nxt = page.get("@odata.nextLink")
        if not nxt:
            done = True
            break
        st["next"] = nxt
    # keep only what lies below the chosen folder; parents not seen yet may still come (large first sync)
    below = {fid: f for fid, f in folders.items() if fid == target or _where(folders, target, f[1], True)[0] == "below"}
    if done:
        folders = below
    else:
        folders = {**{k: v for k, v in folders.items() if k not in below and len(folders) < MAX_KEPT}, **below}
    out, names = [], {}
    for iid, f in list(pending.items()):
        where, subs = _where(folders, target, f.get("p"), x.recursive)
        if where != "below":
            if done or where == "elsewhere":
                pending.pop(iid, None)  # elsewhere in the drive: not kept
            continue
        key = f"{iid}|{f.get('s') if f.get('s') is not None else ''}|{f.get('m') or ''}"
        if key in skip:
            pending.pop(iid, None)
            continue
        if str(f.get("n", "")).startswith("."):
            pending.pop(iid, None)
            continue
        out.append((iid, subs, key))
        names[iid] = f["n"]
    st["folders"] = dict(list(folders.items())[:MAX_KEPT])
    st["pending"] = dict(list(pending.items())[:MAX_KEPT])
    x.m365 = st
    return sorted(out, key=lambda t: (t[1], names[t[0]])), names


def take(session, x, iid: str) -> bytes:
    from .config import settings
    st = state(x)
    size = (st.get("pending") or {}).get(iid, {}).get("s")
    limit = settings.max_upload_mb * 1024 * 1024
    if isinstance(size, int) and size > limit:
        raise CommandError(f"The file is larger than {settings.max_upload_mb} MB.", 422, code="too_large")
    return Graph(session, x).download(st["drive_id"], iid, limit)


def _subfolder(g: Graph, drive: str, target: str, name: str) -> str:
    base = f"/drives/{quote(drive, safe='')}/items/{quote(target, safe='')}"
    r = g.request("GET", f"{base}:/{quote(name)}:", params={"$select": "id,folder"}, ok=(404,))
    if r.status_code == 200:
        return str(r.json()["id"])
    r = g.request("POST", f"{base}/children", json={"name": name, "folder": {}, "@microsoft.graph.conflictBehavior": "fail"}, ok=(409,))
    if r.status_code == 409:
        return str(g.json("GET", f"{base}:/{quote(name)}:", params={"$select": "id"})["id"])
    return str(r.json()["id"])


def after(session, x, iid: str, refused: bool) -> None:
    """Move to Docs-abgelegt / Docs-abgelehnt or delete (keep is handled by the caller)."""
    from .sources import DONE_DIR, REJECTED_DIR
    st = state(x)
    drive, target = st["drive_id"], st["item_id"]
    g = Graph(session, x)
    item = f"/drives/{quote(drive, safe='')}/items/{quote(iid, safe='')}"
    if x.after == "delete" and not refused:
        g.request("DELETE", item, ok=(404,))
        return
    folder = _subfolder(g, drive, target, REJECTED_DIR if refused else DONE_DIR)
    g.request("PATCH", item, params={"@microsoft.graph.conflictBehavior": "rename"}, json={"parentReference": {"id": folder}})


def forget(x, iid: str) -> None:
    st = state(x)
    if iid in (st.get("pending") or {}):
        st["pending"].pop(iid, None)
        x.m365 = st
