"""The desktop app (devices.py): fetch the token once after the approval and upload files (routes: the app has no
credential before the claim, and uploads are file streams), who the token belongs to and ending it (commands), and the
files of the archive as a drive (drive.py; a route: a file stream with ranges, read scope needed). With a
sign-in service in front, only the device paths pass it without its sign-in (authelia/configuration.yml), plus the app
ending its own token: the device token is the key, Docs checks it."""
import functools
import logging
import re

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import auditlog, devices, documents, drive
from . import schemas as s
from .api import _ctx, store_files
from .commands import CommandError, Context, command
from .config import settings
from .db import get_session

router = APIRouter(prefix="/api/v1/device")
log = logging.getLogger("docs.devices")


class ClaimIn(BaseModel):
    secret: str = Field(description="The pairing secret whose SHA-256 the person approved")


class ClaimOut(BaseModel):
    token: str = Field(description="Device token (Authorization: Bearer); shown only this once")
    device_id: str
    name: str
    login: str


class DeviceMe(BaseModel):
    login: str
    name: str
    device: str | None = Field(None, description="Name of this connected desktop app (None without sign-in)")
    space: str = Field(description="Name of the personal space uploads go to")
    version: str
    max_upload_mb: int = Field(description="Largest file Docs takes (DOCS_MAX_UPLOAD_MB): the app checks the size before it uploads")
    desktop_min_version: str | None = Field(None, description="Oldest desktop app version this Docs works with "
                                            "(DOCS_DESKTOP_MIN_VERSION); an older app asks its person to update. None: any")
    read: bool = Field(False, description="May read the archive (archive as a drive): the person allowed it for this device, "
                                          "or Docs runs without sign-in")
    device_id: str | None = Field(None, description="Id of this connected desktop app (asking for the read scope: "
                                                    "/settings#device_read=<id>)")


_VERSION = re.compile(r"v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)")


def desktop_min_version() -> str | None:
    """DOCS_DESKTOP_MIN_VERSION as the app reads it ("0.2.0", "v0.2.0" → "0.2.0"); anything else is no minimum (a typo
    must not lock every app out), logged once."""
    raw = settings.desktop_min_version.strip()
    if not raw:
        return None
    m = _VERSION.fullmatch(raw)
    if m is None:
        _warn_once(raw)
        return None
    return m.group(1)


@functools.lru_cache(maxsize=4)
def _warn_once(raw: str) -> None:
    log.warning("DOCS_DESKTOP_MIN_VERSION=%r is not a version like 0.2.0: ignored", raw[:40])


def _device_ctx(session: Session, request: Request):
    """The context of a device route: a device token, nobody signed in at all (DOCS_AUTH=none), or the desktop app's
    own Docs ("only this computer": the service token of DOCS_REQUIRE_TOKEN)."""
    ctx = _ctx(session, request)
    if ctx.how not in ("device", "none") and not (ctx.how == "service" and settings.require_token):
        raise CommandError("Connect the desktop app in Docs first (Settings › Desktop app).", 401, code="device_token_required")
    return ctx


@router.post("/claim", response_model=ClaimOut, operation_id="device.claim", tags=["device"],
             summary="Desktop app: fetch the device token once, after the person approved the pairing (404 until then)")
def claim(body: ClaimIn, session: Session = Depends(get_session)):
    from . import auth
    got = devices.claim(session, body.secret.strip())
    if got is None:
        raise CommandError("Not approved yet.", 404, code="device_not_approved")
    d, token = got
    u = auth.user_of(session, d.user_id)
    auditlog.audit(session, u.login, "device_connect", None, {"device": d.id, "name": d.name})
    session.commit()
    return ClaimOut(token=token, device_id=d.id, name=d.name, login=u.login)


def _device_person(ctx: Context):
    """Who a device command is for: a device token, nobody signed in at all (DOCS_AUTH=none), or the desktop app's own
    Docs ("only this computer": the service token of DOCS_REQUIRE_TOKEN)."""
    if ctx.how not in ("device", "none") and not (ctx.how == "service" and settings.require_token):
        raise CommandError("Connect the desktop app in Docs first (Settings › Desktop app).", 401, code="device_token_required")
    from . import auth
    return auth.user_of(ctx.session, ctx.user_id)


@command("device.me", "Desktop app: who the device token belongs to and where uploads go", input=s.Empty, output=DeviceMe,
         method="GET", path="/device/me", tag="device")
def me(ctx: Context, p: s.Empty) -> DeviceMe:
    from . import __version__, auth
    u = _device_person(ctx)
    dev = devices.find(ctx.session, ctx.token) if ctx.how == "device" and ctx.token else None
    sp = auth.personal_space(ctx.session, u)
    read = dev.read_granted_at is not None if dev is not None else ctx.how != "device"
    return DeviceMe(login=u.login, name=u.name, device=dev.name if dev else None, space=sp.name, version=__version__,
                    max_upload_mb=settings.max_upload_mb, desktop_min_version=desktop_min_version(), read=read,
                    device_id=dev.id if dev else None)


class DeviceUploadResult(BaseModel):
    # warnings and errors before the documents: the folder script for Windows reads only the start of the answer
    warnings: list[dict] = Field([], description="What was given with the files but not set (given.py): code, message, field")
    errors: list[dict]
    added: list[s.DocumentDetail]


@router.post("/upload", response_model=DeviceUploadResult, operation_id="device.upload", tags=["device"],
             summary="Desktop app and folder script: upload files into the person's own personal space; `tags`: the "
                     "sub-folder names (as on the server's personal drop folders); `correspondent`, `doctype`, repeated "
                     "`field` (Name=Value), or `folder` (the sub-folder path) with `levels` (what each folder level is)")
def upload(request: Request, files: list[UploadFile] = File(...), tags: list[str] = Form([]), correspondent: str | None = Form(None),
           doctype: str | None = Form(None), field: list[str] = Form([]), folder: str | None = Form(None),
           levels: str | None = Form(None), session: Session = Depends(get_session)):
    from . import auth, given
    ctx = _device_ctx(session, request)
    space = auth.personal_space(session, auth.user_of(session, ctx.user_id)).id
    g = given.from_form(tags, correspondent, doctype, field, folder, levels)
    added, errors = store_files(session, files, ctx.actor, space, source="desktop", lang=ctx.lang)
    warnings = given.apply(ctx, added, g)
    session.commit()
    return DeviceUploadResult(added=[documents.detail(d) for d in added], errors=errors, warnings=given.in_lang(warnings, ctx.lang))


@command("device.disconnect", "Desktop app: end its own device token (the profile was removed in the app)", input=s.Empty,
         output=s.Ok, method="POST", path="/device/disconnect", kind="write", tag="device")
def disconnect(ctx: Context, p: s.Empty) -> s.Ok:
    if ctx.how != "device" or not ctx.token:
        raise CommandError("Only a connected desktop app can disconnect itself.", 401, code="device_token_required")
    d = devices.find(ctx.session, ctx.token)
    if d is not None:
        auditlog.audit(ctx.session, ctx.actor, "device_disconnect", None, {"device": d.id, "name": d.name})
        ctx.session.delete(d)
    return s.Ok()


_RANGE = re.compile(r"bytes=(\d*)-(\d*)")


@router.get("/drive/files/{id}", operation_id="device.drive_file", tags=["device"],
            summary="Archive as a drive: the file of a document as the drive shows it (the machine-made PDF of a web page or an "
                    "Office file, else the newest original, bit for bit); one byte range (Range: bytes=a-b) is answered with 206",
            responses={200: {"content": {"application/octet-stream": {}}}, 206: {"content": {"application/octet-stream": {}}}})
def drive_file(id: str, request: Request, session: Session = Depends(get_session)):
    from . import erp, storage
    from . import models as m
    ctx = _ctx(session, request)  # a person, or a device token with the read scope (auth.who)
    drive._check_device(ctx)
    d = session.get(m.Document, id)
    if d is None or d.owner_app != "docs" or d.deleted_at is not None or not erp.can_read(ctx, d):
        raise CommandError("Document not found.", 404, code="not_found")
    f, kind = drive.served_file(d)
    if f is None:
        raise CommandError("Document not found.", 404, code="not_found")
    size = storage.size(f.storage_key)
    headers = {"Accept-Ranges": "bytes", "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store",
               "X-Docs-Kind": kind}
    status, start, end = 200, 0, size - 1
    want = request.headers.get("range")
    mt = _RANGE.fullmatch(want.strip()) if want else None  # several ranges or another unit: the whole file (RFC 9110)
    if mt is not None and (mt.group(1) or mt.group(2)):
        if mt.group(1):
            start = int(mt.group(1))
            end = min(int(mt.group(2)), size - 1) if mt.group(2) else size - 1
        else:  # the last n bytes
            start = max(0, size - int(mt.group(2)))
        if start >= size or start > end:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})
        status = 206
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    if start == 0:  # once per reading, not for every further range
        dev = devices.find(session, ctx.token) if ctx.how == "device" and ctx.token else None
        auditlog.audit(session, ctx.actor, "download", d.id, {"file": f.id, "drive": True, **({"device": dev.name} if dev else {})})
        session.commit()
    headers["Content-Length"] = str(end - start + 1 if size else 0)
    # streamed in pieces: a range of a large file never reads the whole file (Windows asks in 4 MiB pieces)
    return StreamingResponse(storage.chunks(f.storage_key, start, end), status_code=status, media_type="application/octet-stream",
                             headers=headers)
