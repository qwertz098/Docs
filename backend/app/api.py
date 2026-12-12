"""HTTP API: one typed route per command (generated from the registry, operation id = command name, so Swagger at /docs
shows every function with its schema), plus the routes that carry files or set cookies, each area in its own router:
documents and files (api_documents), sign-in and passwords (api_auth), banking files (api_banking), and the intake
port with the own mail receiver (api_intake).

Errors are JSON `{"detail": str, "code"?: str}` (main.py turns every CommandError into that). Routes that read files or
check, read and store documents are plain `def` routes: FastAPI runs them in its thread pool, so the event loop (and
/health) stays responsive while a document is checked, recognised and indexed (P1)."""
import inspect
import re
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, FastAPI, Path, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import create_model
from sqlalchemy.orm import Session

from . import commands, filing
from . import models as m
from . import schemas as s
from .commands import REGISTRY, CommandError, Context
from .config import settings
from .db import get_session

# The command routes (build() fills it from the registry).
router = APIRouter(prefix="/api/v1")

# Paths a person who has to choose a new password may still use.
_PASSWORD_FREE = {("GET", "/api/v1/me"), ("POST", "/api/v1/account/password"), ("POST", "/api/v1/auth/logout")}


def content_disposition(kind: str, filename: str) -> str:
    """RFC 6266/5987: an ASCII fallback plus the exact UTF-8 name (non-Latin-1 names broke the header before)."""
    fallback = re.sub(r'[^A-Za-z0-9._ -]', "_", filename).strip() or "download"
    return f"{kind}; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"




def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _ctx(session: Session, request: Request) -> Context:
    from . import auth
    from . import i18n
    w = auth.who(session, request)
    user = w.user
    loc = {"lang": i18n.lang_of(request.headers.get("accept-language")), "locale": (request.headers.get("accept-language") or "")[:200]}
    from . import reading  # text recognition expects the reader's language for files that do not say theirs
    reading.reader_lang.set(loc["lang"] if loc["locale"] else None)
    if user.must_change_password and auth.passwords_here() and (request.method, request.url.path) not in _PASSWORD_FREE:
        raise CommandError("Please choose a new password first.", 403, code="password_change_required")
    ip = client_ip(request)
    if w.how == "service":
        name = (request.headers.get("X-Docs-Actor") or "service").strip()[:120] or "service"
        return Context(session=session, actor=name, via="api", user_id=user.id, how=w.how, ip=ip, **loc)
    if w.how == "device":  # a connected desktop app (devices.py): reaches only the device routes
        return Context(session=session, actor=f"{user.login[:100]} (desktop)", via="api", user_id=user.id, how=w.how, ip=ip, **loc)
    if w.how == "agent":
        return Context(session=session, actor=f"agent for {user.login}", via="mcp", user_id=user.id, how=w.how, ip=ip, **loc)
    return Context(session=session, actor=user.login[:120], via="ui", user_id=user.id, how=w.how, ip=ip, **loc)


def _make_route(cmd: commands.Command):
    path_params = re.findall(r"{(\w+)}", cmd.path)
    fields = cmd.input.model_fields
    rest = {k: (v.annotation, v) for k, v in fields.items() if k not in path_params}
    rest_model = create_model(f"{cmd.input.__name__}_{cmd.name.replace('.', '_')}_rest", **rest) if rest else None  # type: ignore[call-overload]

    def endpoint(request: Request, session: Session = Depends(get_session), **kwargs):
        data = {k: kwargs[k] for k in path_params}
        body = kwargs.get("payload")
        if body is not None:
            data.update(body.model_dump(exclude_unset=True))
        ctx = _ctx(session, request)
        try:
            out = commands.run(ctx, cmd.name, data)
            if isinstance(out, s.ProposalOut) and cmd.output is not s.ProposalOut:
                return JSONResponse(out.model_dump(mode="json"), status_code=202)  # an agent's proposal, not the result
            return Response(status_code=204) if cmd.output is s.NoContent else out
        except CommandError as exc:
            session.rollback()
            if exc.status == 202:
                return JSONResponse({"ok": False, "quarantined": True, "code": "quarantined", "message": str(exc)}, status_code=202)
            raise

    params = [inspect.Parameter("request", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=Request),
              inspect.Parameter("session", inspect.Parameter.KEYWORD_ONLY, default=Depends(get_session), annotation=Session)]
    for name in path_params:
        params.append(inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=Annotated[str, Path()]))
    if rest_model is not None:
        kind = Query() if cmd.method in ("GET", "DELETE") else None
        ann = Annotated[rest_model, kind] if kind is not None else rest_model
        params.append(inspect.Parameter("payload", inspect.Parameter.KEYWORD_ONLY, annotation=ann))
    endpoint.__signature__ = inspect.Signature(params)  # type: ignore[attr-defined]  # FastAPI reads it
    endpoint.__name__ = cmd.name.replace(".", "_")
    rights = " Administrators only." if cmd.admin else ""
    rights += " People only (not agents)." if cmd.people_only else ""
    rights += " With several people: administrators only." if cmd.shared else ""
    extra = {"status_code": 204, "response_model": None} if cmd.output is s.NoContent else {"response_model": cmd.output}
    router.add_api_route(cmd.path, endpoint, methods=[cmd.method], **extra, operation_id=cmd.name,
                         summary=cmd.summary, tags=[cmd.name.split(".")[0]],
                         description=f"Command `{cmd.name}` ({cmd.kind}).{rights} Also available as MCP tool `{cmd.name.replace('.', '_')}`.")


_built = False


def build() -> None:
    global _built
    if _built:
        return
    _built = True
    for cmd in REGISTRY.values():
        _make_route(cmd)



def include(app: FastAPI) -> None:
    """All routes of the main app: the file routes of each area first, then the command routes, then the intake routes
    (refused by the guard when the internal listener serves them)."""
    from . import api_auth, api_banking, api_devices, api_documents, api_intake
    build()
    for r in (api_documents.router, api_auth.router, api_banking.router, api_devices.router, router, api_intake.router):
        app.include_router(r)


# --- reading uploads -------------------------------------------------------------------------------------

def _max_bytes() -> int:
    return settings.max_upload_mb * 1024 * 1024


def read_upload(f: UploadFile) -> bytes:
    """The content of an uploaded file, read at most one byte past the limit (the check then says "too large")."""
    f.file.seek(0)
    return f.file.read(_max_bytes() + 1)



def capture_sources(images: list[UploadFile]) -> list[tuple[str, str, bytes]]:
    """The unchanged camera images of a scan, kept next to the PDF as its originals."""
    return [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", read_upload(i)) for n, i in enumerate(images, 1)]


def store_files(session: Session, files: list[UploadFile], actor: str, space_id: str, source: str = "upload",
                fallback: str = "document", title: str | None = None, lang: str = "en") -> tuple[list[m.Document], list[dict]]:
    """Every file a document of its own, committed one by one: one refused file does not stop the others. `title`
    is meant for a single file (the caller decides). Messages in the reader's language (`lang`), like the errors of
    every other request."""
    from . import i18n
    added, errors = [], []
    for f in files:
        try:
            d = filing.add_document(session, read_upload(f), f.filename or fallback, f.content_type, actor, source=source, space_id=space_id,
                                    title=title)
            session.commit()
            added.append(d)
        except CommandError as exc:
            session.rollback()
            errors.append({"filename": f.filename, "message": i18n.detail(str(exc), exc.code, lang), "status": exc.status, "code": exc.code})
    return added, errors
