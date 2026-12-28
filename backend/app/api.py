"""HTTP API: one typed route per command (generated from the registry, operation id = command name, so Swagger at /docs
shows every function with its schema). The few routes that are not commands (NOT_COMMANDS: they set or clear the
browser's sign-in cookie, carry file streams, or are reached by something that is not a signed-in person) are in their
own routers: documents and files (api_documents), sign-in (api_auth), the desktop app (api_devices), the intake port
with the own mail receiver (api_intake); main.py has the rest.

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

# Every route that is not a command, and why (Kristian 2026-12-12: „Alles immer über api und mcp.“ – exceptions only where
# it cannot be otherwise). README "Not commands, and why" lists them; tests/test_api_surface.py checks that the app has
# no other route, that the web app calls nothing else, and that every command is an MCP tool.
NOT_COMMANDS: list[tuple[str, str, str]] = [
    ("POST", "/api/v1/auth/login", "sets the browser's sign-in cookie (HttpOnly); the caller has no credential yet"),
    ("POST", "/api/v1/auth/logout", "clears the browser's sign-in cookie (API clients end a token with it too)"),
    ("GET", "/api/v1/auth/options", "the login card asks which ways to sign in there are; the caller has no credential yet"),
    ("GET", "/api/v1/auth/oidc/start", "a browser navigation to the OpenID Connect sign-in service (redirect, sets the cookie of this sign-in)"),
    ("GET", "/api/v1/auth/oidc/callback", "the way back from there: checks the answer and sets the browser's sign-in cookie (redirect)"),
    ("GET", "/api/v1/auth/return", "a browser navigation back from the sign-in service's portal (redirect past the service worker)"),
    ("GET", "/api/v1/auth/local", "desktop app, only this computer: turns the one-time ticket of auth.local_ticket into the sign-in "
                                  "cookie (redirect)"),
    ("POST", "/api/v1/device/claim", "desktop app: fetches its device token once after the approval; before that it has no credential"),
    ("POST", "/api/v1/device/upload", "desktop app and folder script: file upload (multipart stream) with the device token, which "
                                      "reaches nothing else, or without one under DOCS_AUTH=none; tags, folder + levels, "
                                      "correspondent, doctype, field (given.py); version_of: a changed file "
                                      "becomes a new version of the document the app made from it"),
    ("GET", "/api/v1/device/drive/files/{id}", "archive as a drive: file download (stream, one byte range) for the desktop app's "
                                               "drive; a device token needs the read scope the person granted"),
    ("POST", "/api/v1/documents/upload", "file upload (multipart stream); the command document.upload takes a file as base64"),
    ("POST", "/api/v1/documents/{id}/versions", "file upload (multipart stream) of a new version; the command document.add_version "
                                                "takes it as base64"),
    ("POST", "/api/v1/capture", "scan upload: the PDF and the unchanged camera images (multipart stream)"),
    ("GET", "/api/v1/files/{file_id}", "file download (stream)"),
    ("GET", "/api/v1/documents/{id}/original", "file download (stream)"),
    ("GET", "/api/v1/documents/{id}/thumbnail", "picture (stream)"),
    ("GET", "/api/v1/documents/{id}/page/{n}", "page picture (stream); the command document.page_image answers it as base64"),
    ("GET", "/api/v1/views/{id}/export", "ZIP download (stream)"),
    ("GET", "/api/v1/export", "ZIP download (stream)"),
    ("GET", "/api/v1/paper/labels.pdf", "PDF download (stream)"),
    ("GET", "/api/v1/documents/{id}/as-shown.pdf", "PDF download (stream): the pages turned as shown, a machine-made copy"),
    ("GET", "/api/v1/documents/{id}/working.pdf", "PDF (stream): the working version – pages turned as shown, text layer, active content left out; ?download=1 as an attachment"),
    ("GET", "/api/v1/paper/asn-sheets.pdf", "PDF download (stream); it records the numbers printed, like labels.pdf"),
    ("GET", "/api/v1/paper/separator.pdf", "PDF download (stream); the command paper.separator_sheet answers it as base64"),
    ("GET", "/api/v1/agent/skill.zip", "ZIP download (stream) of the agent skill; the command agent.skill answers it as base64"),
    ("GET", "/api/v1/intake/{code}", "intake port (internal socket): the intake container asks for the person of an intake link; "
                                     "keyed by the link and the internal token, not by a sign-in"),
    ("POST", "/api/v1/intake/{code}", "intake port (internal socket): files for the person of an intake link (multipart stream); "
                                      "the folder script's tags, folder + levels, correspondent, doctype, field (given.py)"),
    ("POST", "/api/v1/intake/{code}/capture", "intake port (internal socket): a scan for the person of an intake link (multipart stream)"),
    ("POST", "/api/v1/opentodo/hook/{conn_id}", "OpenTodo's webhook (todos.py): a server, not a signed-in person; the signature with "
                                                "the secret of that connection is the key, rate-limited"),
    ("*", "/api/v1/intake/dav", "WebDAV intake from the intake port (internal socket): the internal token plus the person's app "
                                "password; the WebDAV methods are not commands (file streams, XML answers)"),
    ("*", "/api/v1/intake/dav/{path:path}", "WebDAV intake from the intake port (internal socket), below the folder"),
    ("*", "/dav", "WebDAV intake (dav.py): scanners, phone apps and file managers copy files in with the person's app password "
                  "(HTTP Basic, not a sign-in); write-only, the listing shows only their own recent uploads"),
    ("*", "/dav/{path:path}", "WebDAV intake below the folder: PROPFIND, PUT (stream), MKCOL, MOVE, DELETE, LOCK, UNLOCK"),
    ("OPTIONS", "/", "WebDAV clients (Windows) ask the server's root which methods it knows; answers only headers"),
    ("POST", "/api/v1/inbox/receive", "own mail receiver (internal socket): the raw mail (stream), from the mail container, not a person"),
    ("POST", "/share", "Web Share Target of the installed app: a browser form post with files, answered with a redirect"),
    ("GET", "/act/{token}", "button link of a reminder mail: a confirmation page for a browser without sign-in (signed link)"),
    ("POST", "/act/{token}", "button link of a reminder mail: the confirmation runs the workflow button (document.press)"),
    ("GET", "/calendar/{token}.ics", "calendar subscription: iCalendar stream behind a signed link (calendar apps cannot sign in)"),
    ("GET", "/health", "health check"),
    ("GET", "/health/proof", "desktop app, only this computer: proves this Docs knows the app's token before the app sends it"),
    ("GET", "/.well-known/krischan.json", "manifest for the suite's chat (static)"),
    ("GET", "/openapi.json", "the API description itself"),
    ("GET", "/docs", "Swagger UI: the API description to read and try (signed in)"),
    ("GET", "/docs/oauth2-redirect", "part of the Swagger UI"),
    ("GET", "/redoc", "ReDoc: the API description to read (signed in)"),
    ("*", "/mcp", "the MCP endpoint: every command is a tool there"),
    ("GET", "/{path:path}", "the web app: index.html, assets, service worker, manifest (static files)"),
    # the intake port (its own container, intake_server.py): what the intake app on a phone calls
    ("GET", "/i/{code}/who", "intake port: whose link this is (forwarded over the internal socket)"),
    ("POST", "/i/{code}", "intake port: files (multipart stream, forwarded)"),
    ("POST", "/i/{code}/capture", "intake port: a scan (multipart stream, forwarded)"),
    ("POST", "/i/{code}/share", "intake port: shared files from the intake app (multipart stream, forwarded)"),
    # /dav and /dav/{path:path} on the intake port too: forwarded to /api/v1/intake/dav over the internal socket
]

_NOT_COMMAND_PATHS = {path for _, path, _ in NOT_COMMANDS}
# The routes that are not commands an app's service token may use (its own documents' files; uploads of its documents).
APP_ROUTES = {"/api/v1/documents/upload", "/api/v1/documents/{id}/versions", "/api/v1/files/{file_id}", "/api/v1/documents/{id}/original",
              "/api/v1/documents/{id}/thumbnail", "/api/v1/documents/{id}/page/{n}"}

# Paths a person who has to choose a new password may still use.
_PASSWORD_FREE = {("GET", "/api/v1/me"), ("POST", "/api/v1/account/password"), ("POST", "/api/v1/auth/logout")}


def content_disposition(kind: str, filename: str) -> str:
    """RFC 6266/5987: an ASCII fallback plus the exact UTF-8 name (non-Latin-1 names broke the header before)."""
    fallback = re.sub(r'[^A-Za-z0-9._ -]', "_", filename).strip() or "download"
    return f"{kind}; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"




def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _ctx(session: Session, request: Request) -> Context:
    ctx = _make_ctx(session, request)
    commands.READER.set(ctx)  # who reads the answer (documents.detail shows only documents they may read)
    return ctx


def _make_ctx(session: Session, request: Request) -> Context:
    from . import auth
    from . import i18n
    w = auth.who(session, request)
    user = w.user
    if w.how == "app":  # a service token of another app (apps.py): acts as the app, never as a person
        from . import apps
        route = getattr(request.scope.get("route"), "path", None)
        if route in _NOT_COMMAND_PATHS and route not in APP_ROUTES:  # of the routes that are not commands, only its file routes
            raise CommandError("A service token may not do this.", 403, code="app_scope")
        return Context(session=session, actor=apps.actor(w.app or "", request.headers.get("X-Docs-Actor")), via="api", user_id=None,
                       how="app", ip=client_ip(request), lang=i18n.lang_of(request.headers.get("accept-language")),
                       locale=(request.headers.get("accept-language") or "")[:200], app=w.app)
    loc = {"lang": i18n.lang_of(request.headers.get("accept-language")), "locale": (request.headers.get("accept-language") or "")[:200]}
    from . import reading  # text recognition expects the reader's language for files that do not say theirs
    reading.reader_lang.set(loc["lang"] if loc["locale"] else None)
    from . import region  # numeric dates in documents are read in the order of the reader's country (dates.py)
    region.reader_locale.set(loc["locale"] or None)
    if user.must_change_password and auth.passwords_here() and (request.method, request.url.path) not in _PASSWORD_FREE:
        raise CommandError("Please choose a new password first.", 403, code="password_change_required")
    ip = client_ip(request)
    loc["token"] = w.token  # type: ignore[assignment]
    if w.how == "proxy":
        loc["proxy_digest"] = auth.proxy_cookie_digest(request)  # type: ignore[assignment]
    if w.how == "service":
        from . import apps
        return Context(session=session, actor=apps.service_actor(request.headers.get("X-Docs-Actor")), via="api", user_id=user.id, how=w.how, ip=ip, **loc)
    if w.how == "device":  # a connected desktop app (devices.py): reaches only the device routes
        return Context(session=session, actor=f"{user.login[:100]} (desktop)", via="api", user_id=user.id, how=w.how, ip=ip, **loc)
    if w.how == "agent":
        return Context(session=session, actor=f"agent for {user.login}", via="mcp", user_id=user.id, how=w.how, ip=ip, **loc)
    return Context(session=session, actor=user.login[:120], via="ui", user_id=user.id, how=w.how, ip=ip, **loc)


def _in_url(annotation):
    """A list of objects in a URL (GET): each one as JSON text; the command's model reads it (schemas.ListIn)."""
    from typing import get_args, get_origin
    from pydantic import BaseModel
    if get_origin(annotation) is list and any(isinstance(a, type) and issubclass(a, BaseModel) for a in get_args(annotation)):
        return list[str]
    return annotation


def query_model(model, name: str, skip: tuple = ()):
    """The model of a GET route's query: lists of objects become lists of JSON texts."""
    from pydantic.fields import FieldInfo
    rest = {}
    for k, v in model.model_fields.items():
        if k in skip:
            continue
        ann = _in_url(v.annotation)
        rest[k] = (ann, v if ann is v.annotation else FieldInfo.merge_field_infos(v, annotation=ann, default=[]))
    return create_model(name, **rest) if rest else None  # type: ignore[call-overload]


def _make_route(cmd: commands.Command):
    path_params = re.findall(r"{(\w+)}", cmd.path)
    fields = cmd.input.model_fields
    if cmd.method in ("GET", "DELETE"):
        rest_model = query_model(cmd.input, f"{cmd.input.__name__}_{cmd.name.replace('.', '_')}_rest", tuple(path_params))
    else:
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
                return JSONResponse({"ok": False, "quarantined": True, "code": "quarantined", "message": str(exc), **(exc.extra or {})},
                                    status_code=202)
            raise

    params = [inspect.Parameter("request", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=Request),
              inspect.Parameter("session", inspect.Parameter.KEYWORD_ONLY, default=Depends(get_session), annotation=Session)]
    for name in path_params:
        params.append(inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=Annotated[str, Path()]))
    if rest_model is not None:
        kind = Query() if cmd.method in ("GET", "DELETE") else None
        ann = Annotated[rest_model, kind] if kind is not None else rest_model
        optional = kind is None and not any(f.is_required() for f in rest_model.model_fields.values())
        params.append(inspect.Parameter("payload", inspect.Parameter.KEYWORD_ONLY, annotation=ann,
                                        **({"default": None} if optional else {})))  # no body needed when nothing is required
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



def routes(app) -> list[tuple[str, str, str | None]]:
    """(method, path, operation id) of every HTTP route of an app, routers included (for the API surface test)."""
    from starlette.routing import Mount, Route
    out: list[tuple[str, str, str | None]] = []

    def walk(items, prefix: str = "") -> None:
        for r in items:
            inner = getattr(r, "original_router", None)
            if inner is not None:
                walk(inner.routes, prefix)
            elif isinstance(r, Mount):
                out.append(("*", prefix + r.path, None))
            elif isinstance(r, Route):
                for method in sorted((r.methods or {"GET"}) - {"HEAD"}):
                    out.append((method, prefix + r.path, getattr(r, "operation_id", None)))
    walk(app.routes)
    return out


def include(app: FastAPI) -> None:
    """All routes of the main app: the file routes of each area first, then the command routes, then the intake routes
    (refused by the guard when the internal listener serves them)."""
    from . import api_auth, api_dav, api_devices, api_documents, api_intake, todos
    build()
    for r in (api_documents.router, api_auth.router, api_devices.router, todos.router, router, api_dav.internal_router, api_intake.router,
              api_dav.router):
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
            doc = exc.extra.get("document_id")  # 409 duplicate: the document that holds the file already
            errors.append({"filename": f.filename, "message": i18n.detail(str(exc), exc.code, lang), "status": exc.status, "code": exc.code,
                           **({"document_id": doc} if isinstance(doc, str) else {})})
    return added, errors
