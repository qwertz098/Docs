"""The WebDAV intake (dav.py): its routes on Docs itself (`/dav/…`, home network or behind Authelia's bypass rule) and on
the internal listener for the intake port (`/api/v1/intake/dav/…`, the intake token plus the app password), and the
commands of Settings › Sources (the address, the app password, the folder levels)."""
import asyncio
import os
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import Response

from . import dav, filecrypt, fileencryption
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

METHODS = ["OPTIONS", "PROPFIND", "PROPPATCH", "MKCOL", "PUT", "DELETE", "MOVE", "COPY", "LOCK", "UNLOCK", "GET", "HEAD"]
REALM = 'Basic realm="Docs", charset="UTF-8"'
XML = 'text/xml; charset="utf-8"'

router = APIRouter()
internal_router = APIRouter(prefix="/api/v1/intake")


def _text(status: int, text: str = "", headers: dict | None = None) -> Response:
    return Response(text, status_code=status, media_type="text/plain; charset=utf-8", headers={**dav.HEADERS, **(headers or {})})


def _xml(status: int, body: str, headers: dict | None = None) -> Response:
    return Response(body, status_code=status, media_type=XML, headers={**dav.HEADERS, **(headers or {})})


def _max_body(method: str) -> int:
    return settings.max_upload_mb * 1024 * 1024 if method == "PUT" else dav.MAX_XML


async def _body(request: Request, method: str) -> bytes:
    """The request body, refused (413) as soon as it is larger than an upload may be: announced (Content-Length,
    macOS Finder's X-Expected-Entity-Length with a chunked body) or while it streams in."""
    limit = _max_body(method)
    for name in ("content-length", "x-expected-entity-length"):
        try:
            if int(request.headers.get(name) or 0) > limit:
                raise dav.DavError(413, "Too large.")
        except ValueError:
            raise dav.DavError(400, f"Bad {name}.")
    buf, size = bytearray(), 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise dav.DavError(413, "Too large.")
        buf += chunk
    return bytes(buf)


def _who(header: str | None) -> str | None:
    from . import db
    with db.SessionLocal() as session:
        u = dav.person_of(session, header)
        return u.id if u is not None else None


async def serve(request: Request, path: str, internal: bool) -> Response:
    """One WebDAV request. `internal`: from the intake port, which keeps the limits per address itself."""
    method = request.method.upper()
    if method == "OPTIONS":  # before the sign-in: Windows asks without credentials first
        return Response(status_code=200, headers={**dav.HEADERS, "Content-Length": "0"})
    ip = request.client.host if request.client else "?"
    if not internal and (wait := dav.LIMITS.allow(ip)):
        return _text(429, "Too many requests, try again later.", {"Retry-After": str(wait)})
    header = request.headers.get("authorization")
    uid = await asyncio.to_thread(_who, header)
    if uid is None:
        if header and not internal:
            dav.LIMITS.failed(ip)
        return _text(401, "The app password from Docs (Settings › Sources) is needed.", {"WWW-Authenticate": REALM})
    try:
        parts = dav.segments(path)
        if method == "PUT" and (path.endswith("/") or not parts):
            raise dav.DavError(405, "A file needs a name.")
        body = await _body(request, method) if method in ("PUT", "PROPFIND", "PROPPATCH", "LOCK", "MKCOL") else b""
        heads = {k: request.headers.get(k, "") for k in ("depth", "destination", "overwrite", "content-type", "if", "timeout")}
        heads["lang"] = request.headers.get("accept-language", "")
        return await asyncio.to_thread(_work, uid, method, parts, heads, body)
    except dav.DavError as exc:
        return _text(exc.status, str(exc))


def _work(uid: str, method: str, parts: list[str], heads: dict, body: bytes) -> Response:
    from . import db
    with db.SessionLocal() as session:
        try:
            out = HANDLERS.get(method, _not_allowed)(session, uid, parts, heads, body)
            session.commit()
            return out
        except dav.DavError:
            session.rollback()
            raise


# --- methods -------------------------------------------------------------------------------------------------------

def _state(session, uid: str, lock: bool = False) -> dict:
    st = dav.state_of(session, uid, lock)
    dav.prune(session, st)
    return st


def _parent_ok(state: dict, parts: list[str]) -> bool:
    above = parts[:-1]
    return not above or "/".join(above) in state["folders"]


def _propfind(session, uid, parts, heads, body) -> Response:
    mode, wanted = dav.requested_props(body)
    st = _state(session, uid)
    res = dav.resource(st, parts)
    if res is None:
        raise dav.DavError(404, "Not found.")
    entries = [res] + (dav.children(st, parts) if res["folder"] and heads.get("depth", "").strip() != "0" else [])
    return _xml(207, dav.multistatus(entries, mode, wanted))


def _proppatch(session, uid, parts, heads, body) -> Response:
    props = dav.patched_props(body)
    res = dav.resource(_state(session, uid), parts)
    if res is None:
        raise dav.DavError(404, "Not found.")
    return _xml(207, dav.patch_status(parts, res["folder"], props))


def _mkcol(session, uid, parts, heads, body) -> Response:
    if body.strip():
        raise dav.DavError(415, "MKCOL takes no body.")
    st = _state(session, uid, lock=True)
    if not parts or dav.resource(st, parts) is not None:
        raise dav.DavError(405, "It is there already.")
    if not _parent_ok(st, parts):
        raise dav.DavError(409, "The folder above is missing.")
    dav.add_folder(st, parts)
    dav.save_state(session, uid, st)
    return _text(201)


def _actor(session, uid: str) -> tuple[str, str]:
    from . import auth
    u = auth.user_of(session, uid)
    return f"dav:{u.login}"[:120], auth.personal_space(session, u).id


def _take(session, uid: str, parts: list[str], data: bytes, ctype: str | None, lang: str) -> dict:
    """The file into the normal intake of the person's space, with what its folders give (given.py); committed."""
    from . import filing, given, i18n
    actor, space = _actor(session, uid)
    try:
        d = filing.add_document(session, data, parts[-1], None if (ctype or "").startswith("application/octet-stream") else ctype,
                                actor, source="intake", space_id=space)
        session.commit()
    except CommandError as exc:
        session.rollback()
        if exc.status == 202:
            return {"kind": "quarantine"}
        if exc.status == 409 and exc.code == "duplicate":
            return {"kind": "duplicate"}
        status = {400: 415, 422: 415, 413: 413}.get(exc.status, 502)
        raise dav.DavError(status, i18n.detail(str(exc), exc.code, i18n.lang_of(lang)))
    levels = dav.state_of(session, uid).get("levels") or None
    try:
        g = given.from_form(folder="/".join(parts[:-1]), levels=levels)
    except CommandError:  # levels saved before a key was renamed: every level a tag
        g = given.from_form(folder="/".join(parts[:-1]))
    given.apply(Context(session=session, actor=actor, via="api", user_id=uid, how="intake"), [d], g)
    session.commit()
    return {"kind": "doc", "doc": d.id}


def _put(session, uid, parts, heads, body) -> Response:
    st = _state(session, uid)
    path, name = "/".join(parts), parts[-1]
    if path in st["folders"] or (parts[:-1] and "/".join(parts[:-1]) in st["files"]):
        raise dav.DavError(409 if path not in st["folders"] else 405, "A folder of that name, or a file above.")
    existed = path in st["files"]
    ctype = (heads.get("content-type") or "").split(";")[0].strip() or None
    entry: dict = {"size": len(body), "type": ctype}
    if dav.JUNK.match(name):
        entry["kind"] = "junk"  # the client's metadata: thrown away
    elif not body:
        entry["kind"] = "empty"  # the name is reserved; the content follows in the next PUT
    elif dav.TEMP.match(name):
        key = secrets.token_hex(16)
        folder = dav.staging_dir()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / key).write_bytes(fileencryption.seal(session, body))
        entry.update(kind="staged", staged=key)
    else:
        entry.update(_take(session, uid, parts, body, ctype, heads.get("lang", "")))
    st = _state(session, uid, lock=True)
    if path in st["files"]:
        dav._drop_staged(st["files"][path])
    dav.add_folder(st, parts[:-1])
    dav.remember(st, parts, **entry)
    dav.save_state(session, uid, st)
    res = dav.resource(st, parts)
    return _text(204 if existed else 201, headers={"ETag": f'"{res["etag"]}"'} if res else None)


def _trash(session, uid: str, doc_id: str | None) -> None:
    """An own upload that is still on the stack goes to the trash (document.delete, audited)."""
    from . import documents
    from . import models as m
    d = session.get(m.Document, doc_id) if doc_id else None
    if d is None or d.deleted_at is not None or d.status != "inbox":
        return
    actor, _ = _actor(session, uid)
    documents.delete_document(Context(session=session, actor=actor, via="api", user_id=uid, how="intake"), s.IdIn(id=d.id))


def _delete(session, uid, parts, heads, body) -> Response:
    if not parts:
        raise dav.DavError(403, "The folder itself stays.")
    st = _state(session, uid, lock=True)
    path = "/".join(parts)
    if path in st["folders"]:
        for f in [f for f in st["folders"] if f == path or f.startswith(path + "/")]:
            st["folders"].pop(f)
        gone = [k for k in st["files"] if k.startswith(path + "/")]
    elif path in st["files"]:
        gone = [path]
    else:
        raise dav.DavError(404, "Not found.")
    for k in gone:
        e = st["files"].pop(k)
        dav._drop_staged(e)
        _trash(session, uid, e.get("doc"))
    dav.save_state(session, uid, st)
    return _text(204)


def _move(session, uid, parts, heads, body) -> Response:
    target = dav.destination(heads.get("destination"))
    overwrite = (heads.get("overwrite") or "T").strip().upper() != "F"
    st = _state(session, uid, lock=True)
    src, dst = "/".join(parts), "/".join(target)
    if not parts or not target or src == dst or dst.startswith(src + "/"):
        raise dav.DavError(403, "Not possible.")
    if dav.resource(st, parts) is None:
        raise dav.DavError(404, "Not found.")
    if not _parent_ok(st, target):
        raise dav.DavError(409, "The folder above the destination is missing.")
    there = dav.resource(st, target)
    if there is not None:
        if not overwrite:
            raise dav.DavError(412, "The destination exists.")
        if there["folder"]:
            raise dav.DavError(403, "A folder is not replaced.")
        dav._drop_staged(st["files"].pop(dst))
    if src in st["folders"]:
        for f in [f for f in st["folders"] if f == src or f.startswith(src + "/")]:
            st["folders"][dst + f[len(src):]] = st["folders"].pop(f)
        for k in [k for k in st["files"] if k.startswith(src + "/")]:
            st["files"][dst + k[len(src):]] = st["files"].pop(k)
        dav.save_state(session, uid, st)
        return _text(204 if there else 201)
    e = st["files"].pop(src)
    if e.get("kind") == "staged" and not dav.TEMP.match(target[-1]) and not dav.JUNK.match(target[-1]):
        # the copy under a temporary name is complete: now it is taken in under its real name
        key = e.get("staged") or ""
        try:
            data = filecrypt.unseal((dav.staging_dir() / key).read_bytes())
        except OSError:
            raise dav.DavError(409, "The file is gone; copy it again.")
        dav.save_state(session, uid, st)
        session.commit()
        taken = _take(session, uid, target, data, e.get("type"), heads.get("lang", ""))
        dav._drop_staged(e)
        st = _state(session, uid, lock=True)
        dav.remember(st, target, size=len(data), type=e.get("type"), **taken)
    else:
        st["files"][dst] = e
    dav.save_state(session, uid, st)
    return _text(204 if there else 201)


def _lock(session, uid, parts, heads, body) -> Response:
    import uuid
    owner = dav.lock_owner(body)
    st = _state(session, uid, lock=True)
    status = 200
    if dav.resource(st, parts) is None:  # LOCK on a new name makes an empty file (RFC 4918, 7.3)
        if not _parent_ok(st, parts):
            raise dav.DavError(409, "The folder above is missing.")
        dav.remember(st, parts, kind="empty", size=0)
        dav.save_state(session, uid, st)
        status = 201
    held = (heads.get("if") or "").strip()
    token = held[held.find("<") + 1:held.find(">")] if not body.strip() and held.startswith("(<") and ">" in held else f"opaquelocktoken:{uuid.uuid4()}"
    return _xml(status, dav.lock_answer(parts, token, owner), {"Lock-Token": f"<{token}>"})


def _unlock(session, uid, parts, heads, body) -> Response:
    return _text(204)


def _get(session, uid, parts, heads, body) -> Response:
    res = dav.resource(_state(session, uid), parts)
    if res is None:
        raise dav.DavError(404, "Not found.")
    if res["folder"]:
        return _text(200, "Docs: copy files into this folder; they go to your stack. Nothing can be read here.")
    raise dav.DavError(403, "Files here are only taken in, never read back.")


def _head(session, uid, parts, heads, body) -> Response:
    if dav.resource(_state(session, uid), parts) is None:
        raise dav.DavError(404, "Not found.")
    return _text(200)


def _copy(session, uid, parts, heads, body) -> Response:
    raise dav.DavError(403, "Files here are only taken in, never copied.")


def _not_allowed(session, uid, parts, heads, body) -> Response:
    raise dav.DavError(405, "Not supported here.")


HANDLERS = {"PROPFIND": _propfind, "PROPPATCH": _proppatch, "MKCOL": _mkcol, "PUT": _put, "DELETE": _delete, "MOVE": _move,
            "LOCK": _lock, "UNLOCK": _unlock, "GET": _get, "HEAD": _head, "COPY": _copy}


# --- routes --------------------------------------------------------------------------------------------------------

@router.api_route("/dav", methods=METHODS, include_in_schema=False)
async def dav_root(request: Request):
    return await serve(request, "", internal=False)


@router.api_route("/dav/{path:path}", methods=METHODS, include_in_schema=False)
async def dav_path(request: Request, path: str):
    return await serve(request, path, internal=False)


@router.options("/", include_in_schema=False)
def dav_server_options():
    """Windows' WebDAV client asks the server's root first which methods it knows."""
    return Response(status_code=200, headers={**dav.HEADERS, "Content-Length": "0"})


def _guard(request: Request) -> Response | None:
    from . import inbox
    if not inbox.token_ok(request.headers.get("X-Docs-Intake-Token")):
        return _text(401, "token")
    return None


@internal_router.api_route("/dav", methods=METHODS, include_in_schema=False)
async def dav_internal_root(request: Request):
    return _guard(request) or await serve(request, "", internal=True)


@internal_router.api_route("/dav/{path:path}", methods=METHODS, include_in_schema=False)
async def dav_internal_path(request: Request, path: str):
    return _guard(request) or await serve(request, path, internal=True)


# --- Settings › Sources ----------------------------------------------------------------------------------------------

class DavAccess(s.BaseModel):
    enabled: bool = s.Field(description="An app password exists: the WebDAV folder takes files")
    urls: list[str] = s.Field(description="Addresses of the WebDAV folder (intake port, public address); the app adds its own")
    user: str = s.Field(description="User name to enter (the login; the app password identifies the person)")
    password: str | None = s.Field(None, description="The app password (only for the person themselves)")
    levels: str = s.Field("", description="What each folder level is, as for the folder script (empty: every level a tag)")
    show_minutes: int = s.Field(description="How long an upload stays visible in the folder")
    max_upload_mb: int


class DavSettingsIn(s.BaseModel):
    levels: str = s.Field("", max_length=400, description="tag, correspondent, type, field:<Name>, skip per level, comma-separated "
                                                          "(schlagwort, korrespondent, dokumentart, feld:<Name>, ignorieren)")


def _uid(ctx: Context) -> str:
    from .auth import seed
    return ctx.user_id or seed(ctx.session).id


def _out(ctx: Context, st: dict) -> DavAccess:
    from . import auth
    urls = []
    for name in ("DOCS_INTAKE_URL", "DOCS_PUBLIC_URL"):
        base = os.environ.get(name, "").strip().rstrip("/")
        if base.startswith(("http://", "https://")) and f"{base}/dav/" not in urls:
            urls.append(f"{base}/dav/")
    pw = dav.password_of(st)
    return DavAccess(enabled=pw is not None, urls=urls, user=auth.user_of(ctx.session, _uid(ctx)).login, password=pw,
                     levels=str(st.get("levels") or ""), show_minutes=dav.show_minutes(), max_upload_mb=settings.max_upload_mb)


@command("dav.access", "My WebDAV intake: addresses, user name, app password and folder levels", input=s.Empty, output=DavAccess,
         method="GET", path="/dav-access", people_only=True, tag="intake")
def access(ctx: Context, p: s.Empty) -> DavAccess:
    return _out(ctx, dav.state_of(ctx.session, _uid(ctx)))


@command("dav.renew", "Make a new app password for my WebDAV intake (the old one stops working at once)", input=s.Empty,
         output=DavAccess, method="POST", path="/dav-access", kind="write", people_only=True, tag="intake")
def renew(ctx: Context, p: s.Empty) -> DavAccess:
    from .auditlog import audit
    uid = _uid(ctx)
    st = dav.state_of(ctx.session, uid, lock=True)
    dav.new_password(st)
    st.setdefault("made", datetime.now(timezone.utc).isoformat())
    dav.save_state(ctx.session, uid, st)
    audit(ctx.session, ctx.actor, "dav_password", None, {"user": uid, "via": ctx.via})
    return _out(ctx, st)


@command("dav.settings", "Set what each folder level of my WebDAV intake is (as the folder script's levels)", input=DavSettingsIn,
         output=DavAccess, method="POST", path="/dav-access/settings", kind="write", people_only=True, tag="intake")
def save_settings(ctx: Context, p: DavSettingsIn) -> DavAccess:
    from . import given
    given.levels_of(p.levels)  # 400 bad_levels for an unknown key
    uid = _uid(ctx)
    st = dav.state_of(ctx.session, uid, lock=True)
    st["levels"] = given.clean(p.levels, 400)
    dav.save_state(ctx.session, uid, st)
    return _out(ctx, st)


@command("dav.off", "Switch my WebDAV intake off: the app password stops working, folders and the list are forgotten",
         input=s.Empty, output=DavAccess, method="DELETE", path="/dav-access", kind="write", people_only=True, tag="intake")
def off(ctx: Context, p: s.Empty) -> DavAccess:
    from . import models as m
    from .auditlog import audit
    uid = _uid(ctx)
    st = dav.state_of(ctx.session, uid, lock=True)
    for e in st["files"].values():
        dav._drop_staged(e)
    row = ctx.session.get(m.Setting, dav.KEY + uid)
    if row is not None:
        ctx.session.delete(row)
        ctx.session.flush()
    audit(ctx.session, ctx.actor, "dav_off", None, {"user": uid, "via": ctx.via})
    return _out(ctx, {"folders": {}, "files": {}})
