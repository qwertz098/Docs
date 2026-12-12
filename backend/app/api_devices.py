"""Routes of the desktop app (devices.py): fetch the token once after the approval, who the token belongs to, and
upload into the person's own space. With a sign-in service in front, only the device paths pass it without its
sign-in (authelia/configuration.yml), plus the app ending its own token: the device token is the key, Docs checks it."""
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import auditlog, devices, documents
from . import schemas as s
from .api import _ctx, store_files
from .api_documents import UploadResult
from .commands import CommandError
from .config import settings
from .db import get_session

router = APIRouter(prefix="/api/v1/device")
MAX_TAGS, MAX_TAG = 10, 60  # sub-folder names that become tags: at most 10, each cut to 60 characters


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


@router.get("/me", response_model=DeviceMe, operation_id="device.me", tags=["device"],
            summary="Desktop app: who the device token belongs to and where uploads go")
def me(request: Request, session: Session = Depends(get_session)):
    from . import __version__, auth
    ctx = _device_ctx(session, request)
    u = auth.user_of(session, ctx.user_id)
    dev = devices.find(session, auth.bearer(request)) if ctx.how == "device" else None
    sp = auth.personal_space(session, u)
    session.commit()
    return DeviceMe(login=u.login, name=u.name, device=dev.name if dev else None, space=sp.name, version=__version__,
                    max_upload_mb=settings.max_upload_mb)


@router.post("/upload", response_model=UploadResult, operation_id="device.upload", tags=["device"],
             summary="Desktop app: upload files (watched folder, Send to, scanner) into the person's own personal space; "
                     "`tags`: the sub-folder names of the watched folder (as on the server's personal drop folders)")
def upload(request: Request, files: list[UploadFile] = File(...), tags: list[str] = Form([]), session: Session = Depends(get_session)):
    from . import auth
    ctx = _device_ctx(session, request)
    space = auth.personal_space(session, auth.user_of(session, ctx.user_id)).id
    names = list(dict.fromkeys(n for n in (" ".join(x.split()).strip()[:MAX_TAG] for x in tags) if n))[:MAX_TAGS]
    added, errors = store_files(session, files, ctx.actor, space, source="desktop")
    for d in added if names else []:
        documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=names, group=None, source="rule"))
        session.commit()
    return UploadResult(added=[documents.detail(d) for d in added], errors=errors)


@router.post("/disconnect", response_model=s.Ok, operation_id="device.disconnect", tags=["device"],
             summary="Desktop app: end its own device token (the profile was removed in the app)")
def disconnect(request: Request, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    if ctx.how != "device":
        raise CommandError("Only a connected desktop app can disconnect itself.", 401, code="device_token_required")
    d = devices.find(session, auth.bearer(request))
    if d is not None:
        auditlog.audit(session, ctx.actor, "device_disconnect", None, {"device": d.id, "name": d.name})
        session.delete(d)
        session.commit()
    return s.Ok()
