"""Intake over WebDAV (decision 2026-12-28, item 5: „Einwurf per WebDAV"): a folder that scanners, phone apps,
Windows ("Map network drive"), macOS Finder ("Connect to Server") and Linux file managers can copy files into. It is
write-only: every file goes through the normal intake (whole-file check, sandbox, quarantine, reading) into the
person's own space, like the intake link; nothing of the archive is ever listed or read.

Sign-in: HTTP Basic with a personal **app password** (Settings › Sources; made, shown, renewed or switched off by the
person; the user name is not checked, the 144-bit password identifies the person). Basic, not a code in the address:
every WebDAV client asks for user and password, and a password in a header does not end up in proxy logs or the
history of a file manager. Served at `/dav/` by Docs itself (home network, behind Authelia with a bypass rule for
`/dav`) and by the intake port (`intake_server.py`, which passes each request over the internal socket to
`/api/v1/intake/dav/…`). Wrong passwords: after MAX_FAILS within FAIL_WINDOW seconds an address gets 429 for that
long; requests per address and minute are limited (DOCS_DAV_PER_MINUTE).

What a listing shows (PROPFIND): the folders the person made (MKCOL; kept) and their own uploads of the last
DOCS_DAV_SHOW_MINUTES minutes that are still on the stack – clients check a copied file right after the copy. A
folder level maps like the folder script's (`given.py`, the person's own `levels`, by default every level a tag).

The subset of RFC 4918 that the clients need: OPTIONS (DAV 1, 2 – Finder mounts read-only without class 2), PROPFIND
depth 0 and 1 (infinity is answered as 1), PROPPATCH (Windows sets file times after a copy: answered 200, nothing
stored), MKCOL, PUT (streamed, the upload size limit; an empty PUT – Windows and Finder create the file first – only
reserves the name), DELETE (an own upload still on the stack goes to the trash), MOVE (folders, and files under a
temporary name such as `x.pdf.part` that a client renames when the copy is complete), LOCK/UNLOCK (Office and Finder
lock before writing; the locks are not kept: one person, one folder). macOS `._*` and `.DS_Store`, Windows
`Thumbs.db` and `desktop.ini` are taken and thrown away. GET of a file is refused (write-only), COPY too.
"""
import os
import re
import threading
import time
import unicodedata
from collections import deque
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from urllib.parse import quote, unquote, urlparse
from xml.sax.saxutils import escape

PREFIX = "/dav"
NS = "DAV:"
MAX_DEPTH, MAX_SEGMENT, MAX_FOLDERS, MAX_FILES = 10, 200, 200, 500
MAX_XML = 256 * 1024  # a PROPFIND, PROPPATCH or LOCK body
MAX_FAILS, FAIL_WINDOW = 10, 600
ALLOW = "OPTIONS, PROPFIND, PROPPATCH, MKCOL, PUT, DELETE, MOVE, LOCK, UNLOCK, HEAD, GET"
HEADERS = {"DAV": "1, 2", "MS-Author-Via": "DAV", "Allow": ALLOW}
# Request headers the intake port passes on to Docs, and answer headers it passes back.
FORWARD = ("authorization", "depth", "destination", "overwrite", "content-type", "content-length", "if", "lock-token",
           "timeout", "x-expected-entity-length", "accept-language", "user-agent")
BACK = ("dav", "ms-author-via", "allow", "content-type", "lock-token", "www-authenticate", "etag", "location", "retry-after")
# Thrown away (metadata of the client's file system); kept briefly in the listing so the client finds what it wrote.
JUNK = re.compile(r"^(\._.*|\.DS_Store|Thumbs\.db|desktop\.ini|\.localized)$", re.I)
# A temporary name: held until the client renames it (MOVE) to the real one, then taken in.
TEMP = re.compile(r"^(~\$.*|\.~lock\..*|.*\.(part|filepart|partial|crdownload|tmp|temp|download))$", re.I)
_BAD = re.compile(r"[\x00-\x1f\x7f\\]")


def show_minutes() -> int:
    return max(1, int(os.environ.get("DOCS_DAV_SHOW_MINUTES", "10")))


def per_minute() -> int:
    return max(1, int(os.environ.get("DOCS_DAV_PER_MINUTE", "300")))


# --- limits per address (Docs itself and the intake port) ----------------------------------------------------------

class Limiter:
    """Requests per address and minute, and wrong passwords per address (after MAX_FAILS within FAIL_WINDOW seconds
    the address waits FAIL_WINDOW). In memory: one process (the intake port runs one worker, Docs one per container)."""

    def __init__(self):
        self.hits: dict[str, deque] = {}
        self.fails: dict[str, deque] = {}
        self.swept = 0.0
        self.lock = threading.Lock()

    def _sweep(self, now: float) -> None:
        if now - self.swept < 60 and len(self.hits) + len(self.fails) < 10000:
            return
        for table, keep in ((self.hits, 60), (self.fails, FAIL_WINDOW)):
            for k in [k for k, q in table.items() if not q or now - q[-1] > keep]:
                table.pop(k, None)
        self.swept = now

    def allow(self, ip: str) -> int | None:
        """None when the request may go on, else the seconds to wait (429 Retry-After)."""
        now = time.monotonic()
        with self.lock:
            self._sweep(now)
            f = self.fails.get(ip)
            while f and now - f[0] > FAIL_WINDOW:
                f.popleft()
            if f and len(f) >= MAX_FAILS:
                return int(FAIL_WINDOW - (now - f[0])) + 1
            q = self.hits.setdefault(ip, deque())
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= per_minute():
                return int(60 - (now - q[0])) + 1
            q.append(now)
        return None

    def failed(self, ip: str) -> None:
        with self.lock:
            self.fails.setdefault(ip, deque()).append(time.monotonic())


LIMITS = Limiter()


# --- paths and XML -------------------------------------------------------------------------------------------------

class DavError(Exception):
    def __init__(self, status: int, message: str = ""):
        super().__init__(message)
        self.status = status


def segments(path: str) -> list[str]:
    """The decoded path below /dav as its parts (Unicode NFC, so a macOS name in decomposed form is the same). Refused
    (400): `.` and `..`, backslashes and control characters, parts over MAX_SEGMENT characters, deeper than MAX_DEPTH."""
    parts = [unicodedata.normalize("NFC", p) for p in (path or "").split("/") if p]
    for p in parts:
        if p in (".", "..") or _BAD.search(p) or len(p) > MAX_SEGMENT or not p.strip():
            raise DavError(400, "Bad path.")
    if len(parts) > MAX_DEPTH + 1:
        raise DavError(400, "Too deep.")
    return parts


def destination(header: str | None) -> list[str]:
    """The target of a MOVE: an absolute URL or path below /dav (any host: behind proxies the host differs)."""
    raw = unquote(urlparse((header or "").strip()).path or "")
    if raw.rstrip("/") != PREFIX and not raw.startswith(PREFIX + "/"):
        raise DavError(502 if header else 400, "The destination is not in this folder.")
    return segments(raw[len(PREFIX):])


def href(parts: list[str], folder: bool) -> str:
    p = PREFIX + "/" + "/".join(quote(x, safe="") for x in parts)
    return p + ("/" if folder and parts else "")


def requested_props(body: bytes) -> tuple[str, list[tuple[str, str]]]:
    """("allprop" | "propname" | "prop", [(namespace, name)]) of a PROPFIND body; an empty body is allprop. 400 for
    XML that is not well-formed, has a DTD, or is not a propfind."""
    if not body.strip():
        return "allprop", []
    root = _parse(body)
    if root.tag != f"{{{NS}}}propfind":
        raise DavError(400, "Not a propfind.")
    for child in root:
        if child.tag == f"{{{NS}}}propname":
            return "propname", []
        if child.tag == f"{{{NS}}}prop":
            return "prop", [_qname(x.tag) for x in child]
    return "allprop", []


def patched_props(body: bytes) -> list[tuple[str, str]]:
    """The properties a PROPPATCH sets or removes (answered 200 each, nothing kept)."""
    root = _parse(body)
    if root.tag != f"{{{NS}}}propertyupdate":
        raise DavError(400, "Not a propertyupdate.")
    out = []
    for action in root:
        for prop in action:
            if prop.tag == f"{{{NS}}}prop":
                out += [_qname(x.tag) for x in prop]
    return out


def lock_owner(body: bytes) -> str:
    if not body.strip():
        return ""
    root = _parse(body)
    owner = root.find(f"{{{NS}}}owner")
    return " ".join("".join(owner.itertext()).split())[:200] if owner is not None else ""


def _parse(body: bytes):
    from xml.etree import ElementTree as ET
    from . import safexml
    if len(body) > MAX_XML:
        raise DavError(413, "Too large.")
    try:
        return safexml.parse(body, max_elements=5000)
    except (safexml.Refused, ET.ParseError):
        raise DavError(400, "Bad XML.")


def _qname(tag: str) -> tuple[str, str]:
    if tag.startswith("{"):
        ns, _, name = tag[1:].partition("}")
        return ns, name
    return "", tag


def _when(at: datetime) -> tuple[str, str]:
    at = at.astimezone(timezone.utc)
    return format_datetime(at, usegmt=True), at.strftime("%Y-%m-%dT%H:%M:%SZ")


def _props(entry: dict, wanted: list[tuple[str, str]] | None, names_only: bool = False) -> tuple[list[str], list[str]]:
    """(found, missing) property elements of a resource; `wanted` None: all of RFC 4918's live properties."""
    modified, created = _when(entry["at"])
    folder = entry["folder"]
    have = {
        "resourcetype": "<D:collection/>" if folder else "",
        "displayname": escape(entry["name"]),
        "getlastmodified": modified,
        "creationdate": created,
        "getetag": escape(f'"{entry["etag"]}"'),
        "supportedlock": "<D:lockentry><D:lockscope><D:exclusive/></D:lockscope><D:locktype><D:write/></D:locktype></D:lockentry>",
        "lockdiscovery": "",
    }
    if not folder:
        have["getcontentlength"] = str(entry["size"])
        have["getcontenttype"] = escape(entry.get("type") or "application/octet-stream")
    found: list[str] = []
    missing: list[str] = []
    if wanted is None:
        for k, v in have.items():
            found.append(f"<D:{k}/>" if names_only or not v else f"<D:{k}>{v}</D:{k}>")
        return found, missing
    for ns, name in wanted:
        if ns == NS and name in have:
            v = have[name]
            found.append(f"<D:{name}>{v}</D:{name}>" if v else f"<D:{name}/>")
        elif ns == NS and folder and name in ("quota-available-bytes", "quota-used-bytes"):
            # Windows asks for the free space before a copy: plenty (the upload limit applies per file)
            found.append(f"<D:{name}>{10 ** 12 if name == 'quota-available-bytes' else 0}</D:{name}>")
        else:
            missing.append(f'<x:{name} xmlns:x="{escape(ns)}"/>' if ns else f"<{name}/>")
    return found, missing


def multistatus(entries: list[dict], mode: str, wanted: list[tuple[str, str]]) -> str:
    out = ['<?xml version="1.0" encoding="utf-8"?>\n<D:multistatus xmlns:D="DAV:">']
    for e in entries:
        found, missing = _props(e, None if mode != "prop" else wanted, names_only=mode == "propname")
        out.append(f"<D:response><D:href>{escape(href(e['parts'], e['folder']))}</D:href>")
        if found:
            out.append(f"<D:propstat><D:prop>{''.join(found)}</D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat>")
        if missing:
            out.append(f"<D:propstat><D:prop>{''.join(missing)}</D:prop><D:status>HTTP/1.1 404 Not Found</D:status></D:propstat>")
        out.append("</D:response>")
    out.append("</D:multistatus>")
    return "".join(out)


def patch_status(parts: list[str], folder: bool, props: list[tuple[str, str]]) -> str:
    items = "".join(f'<x:{n} xmlns:x="{escape(ns)}"/>' if ns else f"<{n}/>" for ns, n in props)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<D:multistatus xmlns:D="DAV:"><D:response>'
            f"<D:href>{escape(href(parts, folder))}</D:href><D:propstat><D:prop>{items}</D:prop>"
            "<D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response></D:multistatus>")


def lock_answer(parts: list[str], token: str, owner: str, timeout: str = "Second-3600") -> str:
    own = f"<D:owner><D:href>{escape(owner)}</D:href></D:owner>" if owner else ""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<D:prop xmlns:D="DAV:"><D:lockdiscovery><D:activelock>'
            "<D:locktype><D:write/></D:locktype><D:lockscope><D:exclusive/></D:lockscope><D:depth>0</D:depth>"
            f"{own}<D:timeout>{timeout}</D:timeout><D:locktoken><D:href>{token}</D:href></D:locktoken>"
            f"<D:lockroot><D:href>{escape(href(parts, False))}</D:href></D:lockroot></D:activelock></D:lockdiscovery></D:prop>")


# --- the person: app password and state ----------------------------------------------------------------------------

KEY = "dav:"  # Setting "dav:<user id>": the app password (encrypted and its SHA-256), levels, folders, recent uploads


def _sha(password: str) -> str:
    import hashlib
    return hashlib.sha256(("docs-dav:" + password).encode("utf-8")).hexdigest()


def basic(header: str | None) -> tuple[str, str] | None:
    import base64
    import binascii
    kind, _, value = (header or "").strip().partition(" ")
    if kind.lower() != "basic" or not value.strip():
        return None
    try:
        raw = base64.b64decode(value.strip(), validate=True)
    except (binascii.Error, ValueError):
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    user, sep, password = text.partition(":")
    return (user, password) if sep else None


def person_of(session, header: str | None):
    """The active person whose app password this Basic header carries, else None."""
    import hmac
    from sqlalchemy import select
    from . import models as m
    from .auth import User
    cred = basic(header)
    if cred is None or not (16 <= len(cred[1]) <= 200):
        return None
    sha = _sha(cred[1])
    for row in session.scalars(select(m.Setting).where(m.Setting.key.like(KEY + "%"))):
        if hmac.compare_digest(str((row.value or {}).get("sha") or ""), sha):
            u = session.get(User, row.key[len(KEY):])
            return u if u is not None and u.active else None
    return None


def _row(session, uid: str, lock: bool = False):
    from sqlalchemy import select
    from . import models as m
    q = select(m.Setting).where(m.Setting.key == KEY + uid)
    if lock and session.get_bind().dialect.name != "sqlite":
        q = q.with_for_update()
    return session.scalars(q).first()


def state_of(session, uid: str, lock: bool = False) -> dict:
    row = _row(session, uid, lock)
    v = dict(row.value or {}) if row is not None else {}
    v.setdefault("folders", {})
    v.setdefault("files", {})
    return v


def save_state(session, uid: str, state: dict) -> None:
    from . import models as m
    row = _row(session, uid)
    if row is None:
        session.add(m.Setting(key=KEY + uid, value=state))
    else:
        row.value = dict(state)
    session.flush()


def password_of(state: dict) -> str | None:
    from .mail import decrypt
    from .commands import CommandError
    if not state.get("pw"):
        return None
    try:
        return decrypt(state["pw"])
    except CommandError:
        return None


def new_password(state: dict) -> str:
    import secrets
    from .mail import encrypt
    pw = secrets.token_urlsafe(18)
    state["pw"], state["sha"] = encrypt(pw), _sha(pw)
    return pw


# --- what the folder holds -----------------------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _at(v: str | None) -> datetime:
    try:
        return datetime.fromisoformat(v or "")
    except ValueError:
        return _now()


def staging_dir():
    from .config import settings
    return settings.data_dir / "dav-staging"


def _drop_staged(entry: dict) -> None:
    key = entry.get("staged")
    if key and re.fullmatch(r"[a-f0-9]{32}", key):
        try:
            (staging_dir() / key).unlink()
        except OSError:
            pass


def prune(session, state: dict) -> None:
    """Forget uploads older than the listing keeps them, and those no longer on the stack (filed, deleted)."""
    from sqlalchemy import select
    from . import models as m
    limit = _now() - timedelta(minutes=show_minutes())
    files = state["files"]
    docs = [e["doc"] for e in files.values() if e.get("doc")]
    pending = set(session.scalars(select(m.Document.id).where(m.Document.id.in_(docs), m.Document.status == "inbox",
                                                              m.Document.deleted_at.is_(None)))) if docs else set()
    for path, e in list(files.items()):
        if _at(e.get("at")) < limit or (e.get("doc") and e["doc"] not in pending):
            _drop_staged(e)
            files.pop(path)


def _entry(parts: list[str], folder: bool, at: datetime, size: int = 0, kind: str = "", ctype: str | None = None) -> dict:
    import hashlib
    tag = hashlib.sha1(f"{'/'.join(parts)}|{at.isoformat()}|{size}|{kind}".encode()).hexdigest()[:16]
    return {"parts": parts, "folder": folder, "name": parts[-1] if parts else "Docs", "at": at, "size": size, "etag": tag, "type": ctype}


def resource(state: dict, parts: list[str]) -> dict | None:
    path = "/".join(parts)
    if not parts:
        return _entry([], True, _at(state.get("made")))
    if path in state["folders"]:
        return _entry(parts, True, _at(state["folders"][path]))
    e = state["files"].get(path)
    if e is not None:
        return _entry(parts, False, _at(e.get("at")), int(e.get("size") or 0), e.get("kind", ""), e.get("type"))
    return None


def children(state: dict, parts: list[str]) -> list[dict]:
    depth = len(parts)
    base = "/".join(parts)
    out = []
    for path in sorted(state["folders"]):
        p = path.split("/")
        if len(p) == depth + 1 and (not base or path.startswith(base + "/")):
            out.append(_entry(p, True, _at(state["folders"][path])))
    for path, e in sorted(state["files"].items()):
        p = path.split("/")
        if len(p) == depth + 1 and (not base or path.startswith(base + "/")):
            out.append(_entry(p, False, _at(e.get("at")), int(e.get("size") or 0), e.get("kind", ""), e.get("type")))
    return out


def add_folder(state: dict, parts: list[str]) -> None:
    """The folder and the folders above it (a PUT into a folder that was not made first is taken: scanners do that)."""
    for i in range(1, len(parts) + 1):
        path = "/".join(parts[:i])
        if path not in state["folders"]:
            if len(state["folders"]) >= MAX_FOLDERS:
                raise DavError(507, "Too many folders.")
            state["folders"][path] = _now().isoformat()


def remember(state: dict, parts: list[str], **entry) -> None:
    if len(state["files"]) >= MAX_FILES:  # the oldest go first
        for path in sorted(state["files"], key=lambda k: state["files"][k].get("at", ""))[:len(state["files"]) - MAX_FILES + 1]:
            _drop_staged(state["files"].pop(path))
    state["files"]["/".join(parts)] = {"at": _now().isoformat(), **entry}


__all__ = ["ALLOW", "BACK", "DavError", "FORWARD", "HEADERS", "JUNK", "LIMITS", "Limiter", "PREFIX", "TEMP", "children",
           "destination", "href", "lock_answer", "multistatus", "patch_status", "person_of", "requested_props", "resource",
           "segments", "state_of"]
