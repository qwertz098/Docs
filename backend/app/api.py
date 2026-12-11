"""HTTP API: one typed route per command (generated from the registry, operation id = command name, so Swagger at /docs
shows every function with its schema), plus the binary routes (upload, capture, file content, thumbnail, export).

Errors are JSON `{"detail": str, "code"?: str}` (main.py turns every CommandError into that). Routes that read files or
check, read and store documents are plain `def` routes: FastAPI runs them in its thread pool, so the event loop (and
/health) stays responsive while a document is checked, recognised and indexed (P1)."""
import inspect
import re
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Path, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, create_model
from sqlalchemy.orm import Session

from . import auditlog, commands, documents, filecheck, filing, masterdata, schemas as s, storage, views
from . import models as m
from .commands import REGISTRY, CommandError, Context
from .db import get_session
from .config import settings
from . import auth as auth_schemas

router = APIRouter(prefix="/api/v1")
# Routes only the intake port and the own mail receiver use (shared token). Served by the internal listener when
# DOCS_INTERNAL_SOCKET is set (main.py), else by the main app as before.
intake_router = APIRouter(prefix="/api/v1")

# Paths a person who has to choose a new password may still use.
_PASSWORD_FREE = {("GET", "/api/v1/me"), ("POST", "/api/v1/account/password"), ("POST", "/api/v1/auth/logout")}


def content_disposition(kind: str, filename: str) -> str:
    """RFC 6266/5987: an ASCII fallback plus the exact UTF-8 name (non-Latin-1 names broke the header before)."""
    fallback = re.sub(r'[^A-Za-z0-9._ -]', "_", filename).strip() or "download"
    return f"{kind}; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"


def _ctx(session: Session, request: Request) -> Context:
    from . import auth
    from . import i18n
    w = auth.who(session, request)
    user = w.user
    loc = {"lang": i18n.lang_of(request.headers.get("accept-language")), "locale": (request.headers.get("accept-language") or "")[:200]}
    if user.must_change_password and auth.passwords_here() and (request.method, request.url.path) not in _PASSWORD_FREE:
        raise CommandError("Please choose a new password first.", 403, code="password_change_required")
    ip = client_ip(request)
    if w.how == "service":
        name = (request.headers.get("X-Docs-Actor") or "service").strip()[:120] or "service"
        return Context(session=session, actor=name, via="api", user_id=user.id, how=w.how, ip=ip, **loc)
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


# --- binary routes ---------------------------------------------------------------------------------------

def _max_bytes() -> int:
    return settings.max_upload_mb * 1024 * 1024


def read_upload(f: UploadFile) -> bytes:
    """The content of an uploaded file, read at most one byte past the limit (the check then says "too large")."""
    f.file.seek(0)
    return f.file.read(_max_bytes() + 1)


class UploadResult(BaseModel):
    added: list[s.DocumentDetail]
    errors: list[dict]


@router.post("/documents/upload", response_model=UploadResult, operation_id="document.upload_files", tags=["document"],
             summary="Upload one or more files (multipart); each becomes a document on the unsorted stack")
def upload(request: Request, files: list[UploadFile] = File(...), space_id: str | None = Form(None), session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    space = auth.default_space(ctx, space_id)
    added, errors = [], []
    for f in files:
        try:
            d = filing.add_document(session, read_upload(f), f.filename or "document", f.content_type, ctx.actor, space_id=space)
            session.commit()
            added.append(documents.detail(d))
        except CommandError as exc:
            session.rollback()
            errors.append({"filename": f.filename, "message": str(exc), "status": exc.status, "code": exc.code})
    return UploadResult(added=added, errors=errors)


@router.post("/capture", response_model=s.DocumentDetail, operation_id="capture.upload", tags=["capture"],
             summary="Mobile capture: the corrected PDF plus the unchanged camera images (originals) in one document")
def capture(request: Request, pdf: UploadFile = File(..., description="PDF made on the device"),
            images: list[UploadFile] = File([], description="Unchanged camera images (originals)"),
            title: str | None = Form(None), keep_metadata: bool | None = Form(None),
            tags: str | None = Form(None, description="Comma separated tag names"), space_id: str | None = Form(None),
            session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    space = auth.default_space(ctx, space_id)
    sources = [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", read_upload(i)) for n, i in enumerate(images, 1)]
    d = filing.add_document(session, read_upload(pdf), pdf.filename or "capture.pdf", "application/pdf", ctx.actor,
                             source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata, space_id=space)
    session.commit()
    if tags:
        documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=[t.strip() for t in tags.split(",") if t.strip()]))
        session.commit()
    return documents.detail(d)


@router.get("/files/{file_id}", operation_id="file.content", tags=["document"],
            summary="Content of a stored file (original, bit for bit); inline only for PDF and images",
            responses={200: {"content": {"application/octet-stream": {}}}})
def file_content(file_id: str, request: Request, download: bool = False, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    f = session.get(m.StoredFile, file_id)
    if f is None or f.role == "derived" or f.document.space_id not in auth.readable(session, ctx.user_id):
        raise CommandError("File not found.", 404, code="not_found")
    media, headers = filecheck.safe_headers(f.content_type, f.filename, inline=not download)
    auditlog.audit(session, ctx.actor, "view" if not download else "download", f.document_id, {"file": f.id})
    session.commit()
    return Response(storage.get(f.storage_key), media_type=media, headers=headers)


@router.get("/documents/{id}/original", operation_id="document.original", tags=["document"],
            summary="The newest original of a document as a download (for dragging it out to the desktop)",
            responses={200: {"content": {"application/octet-stream": {}}}})
def document_original(id: str, request: Request, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or d.space_id not in auth.readable(session, ctx.user_id):
        raise CommandError("Document not found.", 404, code="not_found")
    return file_content(filing.main_file(d).id, request, download=True, session=session)


@router.get("/documents/{id}/thumbnail", operation_id="document.thumbnail", tags=["document"], summary="Preview image (derived)",
            responses={200: {"content": {"image/webp": {}}}})
def thumbnail(id: str, request: Request, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    t = filing.thumb_file(d) if d and d.space_id in auth.readable(session, ctx.user_id) else None
    if t is None:
        raise CommandError("No preview.", 404, code="not_found")
    return Response(storage.get(t.storage_key), media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/documents/{id}/page/{n}", operation_id="document.page_preview", tags=["document"],
            summary="One page as a picture (derived, for display; PDFs and images)", responses={200: {"content": {"image/webp": {}}}})
def page_preview(id: str, n: int, request: Request, w: int = 1200, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or d.space_id not in auth.readable(session, ctx.user_id):
        raise CommandError("Document not found.", 404, code="not_found")
    f = filing.main_file(d)
    from . import sandbox
    try:
        webp = sandbox.page(storage.get(f.storage_key), f.content_type, n, max(200, min(w, 2400)))
    except ValueError as exc:
        raise CommandError("The page cannot be shown.", 404 if "page" in str(exc) or "type" in str(exc) else 422, code="no_page")
    except Exception:
        raise CommandError("The page cannot be shown.", 422, code="no_page")
    return Response(webp, media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


def _zip_response(data: bytes, name: str, truncated: bool) -> Response:
    headers = {"Content-Disposition": content_disposition("attachment", name)}
    if truncated:
        headers["X-Docs-Truncated"] = "1"
    return Response(data, media_type="application/zip", headers=headers)


@router.get("/views/{id}/export", operation_id="view.export", tags=["view"],
            summary="A saved view as ZIP: the originals unchanged plus index.csv", responses={200: {"content": {"application/zip": {}}}})
def export_view(id: str, request: Request, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    v = session.get(m.View, id)
    if v is None or (v.owner_id and v.owner_id != ctx.user_id):
        raise CommandError("View not found.", 404, code="not_found")
    data, name, truncated = views.export_query(ctx, v.query or {}, v.name)
    return _zip_response(data, name, truncated)


@router.get("/export", operation_id="document.export", tags=["document"],
            summary="Any search as ZIP (the same filters as document.list; limit and offset are ignored). If more documents "
                    "match than DOCS_EXPORT_MAX (default 5000), the ZIP holds the first ones and the header X-Docs-Truncated is 1",
            responses={200: {"content": {"application/zip": {}}}})
def export_search(request: Request, q: Annotated[s.ListIn, Query()], session: Session = Depends(get_session)):
    query = q.model_dump(exclude_defaults=True, exclude={"limit", "offset"})
    data, name, truncated = views.export_query(_ctx(session, request), query, q.q or q.tag or "export")
    return _zip_response(data, name, truncated)


# --- sign-in (DOCS_AUTH=local), sign-out, passwords ---------------------------------------------------------------

def _local_host(request: Request) -> bool:
    return (request.url.hostname or "").strip("[]").lower() in ("localhost", "127.0.0.1", "::1")


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/auth/login", operation_id="auth.login", tags=["auth"],
             summary="Sign in with login and password (DOCS_AUTH=local); sets the session cookie. Over plain http only "
                     "on localhost or with DOCS_INSECURE_COOKIE=1 (code https_required)")
def login(body: auth_schemas.LoginIn, request: Request, session: Session = Depends(get_session)):
    from . import auth
    if not auth.cookies_here():
        raise CommandError("Sign-in happens at the sign-in service in front of Docs." if settings.auth == "proxy" else
                           "This Docs runs without sign-in.", 400, code="proxy_auth" if settings.auth == "proxy" else "no_auth")
    if request.url.scheme != "https" and not settings.auth_insecure_cookie and not _local_host(request):
        raise CommandError("Sign-in needs HTTPS: open Docs through its https:// address (Caddy or another reverse proxy). "
                           "Only for a test in a trusted network: DOCS_INSECURE_COOKIE=1.", 400, code="https_required")
    user = auth.login(session, body, client_ip(request))
    resp = JSONResponse(auth.me_out(session, user, "session").model_dump(mode="json"))
    resp.set_cookie(auth.COOKIE, auth.make_session(session, user.id), max_age=auth.SESSION_SECONDS, httponly=True, samesite="strict",
                    secure=not settings.auth_insecure_cookie)
    auditlog.audit(session, user.login, "login", None, {})
    session.commit()
    return resp


@router.post("/auth/logout", operation_id="auth.logout", tags=["auth"],
             summary="Sign out: ends this session (all=1: every session of the person). DOCS_AUTH=proxy: answers the "
                     "sign-in service's logout address as `redirect`")
def logout(request: Request, all: bool = False, session: Session = Depends(get_session)):
    import os
    from . import auth
    redirect = None
    try:
        w = auth.who(session, request)
    except CommandError:
        w = None
    if w is not None and w.token:
        if all:
            auth.revoke(session, w.user.id)
        else:
            auth.end_session(session, w.token)
        session.commit()
    elif w is not None and all and w.how == "proxy":
        auth.revoke(session, w.user.id)
        session.commit()
    if w is not None and w.how == "proxy":  # signed in at the service in front: sign out there
        redirect = os.environ.get("DOCS_AUTH_LOGOUT_URL", "").strip() or None
    resp = JSONResponse({"ok": True, "redirect": redirect})
    resp.delete_cookie(auth.COOKIE)
    return resp


@router.get("/auth/return", include_in_schema=False)
def auth_return(to: str = "/"):
    """A plain navigation past the app's service worker (M3): with a sign-in service in front, an expired sign-in is
    redirected to its portal on the way here, and afterwards this sends the person back to the page they were on."""
    from fastapi.responses import RedirectResponse
    target = to if to.startswith("/") and not to.startswith(("//", "/\\")) and "\\" not in to else "/"
    return RedirectResponse(target[:2000], status_code=303, headers={"Cache-Control": "no-store"})


class PasswordIn(BaseModel):
    current: str
    new: str


class ResetIn(BaseModel):
    admin_password: str


def _password_user(session, request: Request):
    from . import auth
    if not auth.passwords_here():
        raise CommandError("Passwords are managed at the sign-in service." if settings.auth == "proxy" else
                           "This Docs runs without sign-in.", 409, code="proxy_auth" if settings.auth == "proxy" else "no_auth")
    w = auth.who(session, request)
    if w.how not in ("session", "proxy"):
        raise CommandError("Only a signed-in person can do this.", 403, code="people_only")
    return w


@router.post("/account/password", operation_id="account.password", tags=["auth"], status_code=204,
             summary="Change my password (needs the current one); ends all my other sessions")
def change_password(body: PasswordIn, request: Request, session: Session = Depends(get_session)):
    from . import auth
    w = _password_user(session, request)
    auth.verify_own_password(session, w.user, body.current, client_ip(request))
    if body.new == body.current:
        raise CommandError("The new password is the old one.", 400, code="same_password")
    auth.set_password(session, w.user, body.new)
    auth.revoke(session, w.user.id, keep=w.token, keep_proxy=auth.proxy_cookie_digest(request) if w.how == "proxy" else None)
    auditlog.audit(session, w.user.login, "password_change", None, {})
    session.commit()
    from . import authelia
    authelia.sync(session)
    return Response(status_code=204)


@router.post("/users/{id}/password-reset", operation_id="user.password_reset", tags=["auth"],
             summary="Administrators: a one-time password for a person (who then chooses their own); ends their sessions")
def password_reset(id: str, body: ResetIn, request: Request, session: Session = Depends(get_session)):
    import secrets
    from . import auth
    w = _password_user(session, request)
    if not w.user.is_admin:
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    auth.verify_own_password(session, w.user, body.admin_password, client_ip(request))
    u = session.get(auth.User, id)
    if u is None:
        raise CommandError("Person not found.", 404, code="not_found")
    one_time = "-".join(secrets.token_hex(3) for _ in range(3))  # 3 × 6 hex digits, easy to read out
    auth.set_password(session, u, one_time, must_change=True)
    mine = u.id == w.user.id
    auth.revoke(session, u.id, keep=w.token if mine else None, keep_proxy=auth.proxy_cookie_digest(request) if mine and w.how == "proxy" else None)
    auditlog.audit(session, w.user.login, "password_reset", None, {"login": u.login})
    session.commit()
    from . import authelia
    authelia.sync(session)
    return {"one_time_password": one_time}


@router.get("/auth/notifications", operation_id="auth.notifications", tags=["auth"],
            summary="Administrators, DOCS_AUTH_PROVIDER=authelia: the newest messages of Authelia's file notifier (confirmation "
                    "codes to pass on when no mail server is set up)")
def auth_notifications(request: Request, session: Session = Depends(get_session)):
    from . import auth, authelia
    ctx = _ctx(session, request)
    if not auth.is_admin(session, ctx.user_id) or ctx.via == "mcp":
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    return authelia.notifications(20) if authelia.managed() else []


@router.get("/paper/labels.pdf", operation_id="paper.labels", tags=["paper"],
            summary="ASN labels as a PDF for a label sheet (text and QR code), from a number on, skipping used labels",
            responses={200: {"content": {"application/pdf": {}}}})
def paper_labels(request: Request, start: int | None = Query(None, ge=1), count: int = Query(27, ge=1, le=2000),
                 layout: str | None = None, skip: int = Query(0, ge=0, le=500), session: Session = Depends(get_session)):
    from . import paper
    _ctx(session, request)
    cfg = paper.settings_of(session)
    first = start or paper.next_asn(session)
    data = paper.labels_pdf(cfg, first, count, layout or cfg["layout"], skip)
    name = f"asn-{first:0{int(cfg['digits'])}d}-{first + count - 1:0{int(cfg['digits'])}d}.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": content_disposition("inline", name)})


# --- banking: statement files in, transfer files and GiroCodes out ---------------------------------------------------

def _mapping_form(mapping: str | None) -> dict | None:
    import json
    if not mapping:
        return None
    try:
        value = json.loads(mapping)
    except ValueError as exc:
        raise CommandError("mapping: JSON expected.", 400, code="bad_mapping") from exc
    return value if isinstance(value, dict) else None


@router.post("/accounts/{id}/import", operation_id="account.import", tags=["banking"],
             summary="Import a bank statement file (CAMT.053/052, MT940, CSV) into an account; the file is kept as a document. "
                     "CSV: the account's column mapping, or `mapping` (JSON, remembered for the account), or a recognised layout; "
                     "an unknown layout answers 409 csv_mapping_needed with a preview")
def import_statement(id: str, request: Request, file: UploadFile = File(...), mapping: str | None = Form(None),
                     session: Session = Depends(get_session)):
    from . import banking, csvimport, i18n, sandbox
    ctx = _ctx(session, request)
    data = read_upload(file)
    name = file.filename or "statement"
    given = _mapping_form(mapping)
    try:
        acc = banking._acc(ctx, id, write=True)
        filing.check_file(session, data, name, file.content_type or "", ctx.actor)  # before anything reads it
        try:
            acct_iban, rows, fmt, bal, used = banking.parse_checked(data, name, given or acc.csv_mapping)
        except (ValueError, KeyError) as exc:
            text = str(exc)
            if text == i18n.bank("csv_mapping", "en"):
                try:
                    preview = _translate_preview(sandbox.csv_preview(data), ctx.lang)
                except ValueError:
                    preview = None
                raise CommandError(i18n.bank("csv_mapping", ctx.lang), 409, code="csv_mapping_needed", preview=preview) from exc
            raise CommandError(i18n.bank("err_statement", ctx.lang, i18n.bank_from_en(text, ctx.lang)), 400,
                               code="statement_unreadable", csv=fmt_is_csv(name, data)) from exc
        if acct_iban and banking.norm_iban(acct_iban) != acc.iban:
            raise CommandError(i18n.bank("err_other_account", ctx.lang, acct_iban, acc.iban), 409, code="other_account")
        doc_id = None
        try:
            d = filing.add_document(session, data, file.filename or f"kontoauszug.{fmt}", file.content_type, ctx.actor, source="import",
                                     space_id=acc.space_id)
            d.doc_type_id = masterdata._doc_type(session, "statement").id
            d.status = "filed"
            doc_id = d.id
        except CommandError:
            session.rollback()  # the same file again: bookings are still checked against duplicates
            acc = banking._acc(ctx, id, write=True)
        new, dup = banking.import_rows(session, acc, rows, doc_id)
        if fmt == "csv" and used and (given or not acc.csv_mapping):
            acc.csv_mapping = csvimport.clean(used)  # remembered for the next statement of this account
        from . import contracts
        contracts.ensure_for_account(session, acc)
        if bal:
            contracts.record_balance(session, acc.id, bal[0], bal[1], doc_id)
        proposals = banking.propose(session, acc)
        auditlog.audit(session, ctx.actor, "statement_import", doc_id, {"account": acc.id, "format": fmt, "new": new, "duplicates": dup, "proposals": proposals})
        session.commit()
    except CommandError:
        session.rollback()
        raise
    return {"format": fmt, "new": new, "duplicates": dup, "proposals": proposals, "document_id": doc_id, "mapping": used}


def fmt_is_csv(name: str, data: bytes) -> bool:
    head = data[:600].lstrip()
    return not head.startswith(b"<") and b":20:" not in data[:400] and not name.lower().endswith((".sta", ".mt940", ".940", ".xml"))


@router.post("/accounts/{id}/csv-preview", operation_id="account.csv_preview", tags=["banking"],
             summary="CSV import preview: header, first rows raw and as read with the given (or guessed, or preset) column mapping")
def csv_preview(id: str, request: Request, file: UploadFile = File(...), mapping: str | None = Form(None), preset: str | None = Form(None),
                session: Session = Depends(get_session)):
    from . import banking, i18n, sandbox
    ctx = _ctx(session, request)
    banking._acc(ctx, id, write=True)
    data = read_upload(file)
    filing.check_file(session, data, file.filename or "statement.csv", file.content_type or "", ctx.actor)
    try:
        out = sandbox.csv_preview(data, _mapping_form(mapping), preset)
    except (ValueError, KeyError) as exc:
        raise CommandError(i18n.bank("err_statement", ctx.lang, i18n.bank_from_en(str(exc), ctx.lang)), 400, code="statement_unreadable") from exc
    return _translate_preview(out, ctx.lang)


def _translate_preview(out: dict, lang: str) -> dict:
    from . import i18n
    if out.get("error"):
        out["error"] = i18n.bank_from_en(out["error"], lang)
    for row in out.get("parsed") or []:
        if row and row.get("error"):
            row["error"] = i18n.bank_from_en(row["error"], lang)
    return out


@router.get("/transfers/{id}/file", operation_id="transfer.file", tags=["banking"], summary="The SEPA transfer file (pain.001 XML)",
            responses={200: {"content": {"application/xml": {}}}})
def transfer_file(id: str, request: Request, session: Session = Depends(get_session)):
    from . import banking, i18n
    ctx = _ctx(session, request)
    b = session.get(banking.TransferBatch, id)
    if b is None or not banking._visible(ctx, b.account_id):
        raise CommandError(i18n.bank("err_transfer_file", ctx.lang), 404, code="transfer_not_found")
    return Response(b.xml, media_type="application/xml", headers={"Content-Disposition": content_disposition("attachment", b.filename)})


def _payee(ctx, id: str, name: str | None, iban: str | None):
    from . import banking, i18n
    d = documents._doc(ctx, id, write=False)
    pd = banking.payment_data(ctx.session, d, ctx.lang)
    iban = iban or pd["iban"]
    name = name or pd["name"]
    if not iban:
        raise CommandError(i18n.bank("err_no_iban", ctx.lang), 409, code="no_iban")
    problem = banking.iban_problem(iban, ctx.lang)
    if problem:
        raise CommandError(problem, 409, code="bad_iban")
    if not name:
        raise CommandError(i18n.bank("err_no_payee", ctx.lang), 409, code="no_payee")
    return pd, iban, name


@router.get("/documents/{id}/girocode.svg", operation_id="document.girocode", tags=["banking"],
            summary="GiroCode (EPC QR, euro only) of an invoice for the banking app; name, IBAN, amount, purpose can be overridden",
            responses={200: {"content": {"image/svg+xml": {}}}})
def girocode(id: str, request: Request, name: str | None = None, iban: str | None = None, amount: float | None = None,
             purpose: str | None = None, bic: str | None = None, currency: str | None = None, session: Session = Depends(get_session)):
    import io as _io
    import segno
    from . import banking, i18n
    ctx = _ctx(session, request)
    pd, iban, name = _payee(ctx, id, name, iban)
    cur = (currency or pd["currency"] or "EUR").upper()
    if cur != "EUR":
        raise CommandError(i18n.bank("err_girocode_chf" if cur == "CHF" else "err_girocode_currency", ctx.lang, cur), 409, code="not_euro")
    payload = banking.girocode_payload(name, iban, amount if amount is not None else pd["amount"], purpose or pd["purpose"], bic or pd["bic"])
    buf = _io.BytesIO()
    segno.make_qr(payload, error="m", encoding="utf-8").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.get("/documents/{id}/qrbill.svg", operation_id="document.qrbill", tags=["banking"],
            summary="Swiss QR-bill code (Swiss QR Code with the Swiss cross, CHF or EUR) of an invoice for the banking app; "
                    "payee, address, IBAN, amount, currency, reference and message can be overridden",
            responses={200: {"content": {"image/svg+xml": {}}}})
def qrbill_svg(id: str, request: Request, name: str | None = None, iban: str | None = None, amount: float | None = None,
               currency: str | None = None, street: str | None = None, number: str | None = None, postal_code: str | None = None,
               town: str | None = None, country: str | None = None, reference: str | None = None, message: str | None = None,
               session: Session = Depends(get_session)):
    from . import i18n, qrbill
    ctx = _ctx(session, request)
    pd, iban, name = _payee(ctx, id, name, iban)
    adr = pd["address"]
    try:
        text = qrbill.payload(iban=iban, name=name, street=street if street is not None else adr["street"],
                              number=number if number is not None else adr["number"],
                              postal_code=postal_code if postal_code is not None else (adr["postal_code"] or ""),
                              town=town if town is not None else (adr["town"] or ""), country=(country or adr["country"] or "").upper(),
                              amount=amount if amount is not None else pd["amount"], currency=(currency or pd["currency"] or "CHF").upper(),
                              reference=reference if reference is not None else pd["reference"],
                              message=message if message is not None else pd["purpose"])
    except qrbill.QrBillError as exc:
        raise CommandError(i18n.bank(exc.key, ctx.lang, *exc.args_), 409, code="qrbill_invalid") from exc
    return Response(qrbill.svg(text), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/banking/blz", operation_id="banking.blz_upload", tags=["banking"],
             summary="Administrators: upload the Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT) for bank names and BIC")
def blz_upload(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    if not auth.is_admin(session, ctx.user_id) or ctx.via == "mcp":
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    data = read_upload(file)
    lines = data.decode("latin-1", errors="replace").splitlines()
    if not lines or not all(len(x) >= 150 and x[:8].isdigit() for x in lines[:5]):
        raise CommandError("This is not the Bundesbank bank code file (fixed-width text, one bank code per line).", 400, code="not_blz")
    (settings.data_dir / "blz.txt").write_bytes(data)
    return {"banks": sum(1 for x in lines if len(x) >= 150 and x[8] == "1")}


# --- intake port and own mail receiver (internal listener, shared token; no sign-in cookie) --------------------------

_CODE = re.compile(r"[A-Za-z0-9_-]{20,64}")


def _intake_guard(request: Request) -> None:
    from . import inbox
    if not inbox.token_ok(request.headers.get("X-Docs-Intake-Token")):
        raise CommandError("token", 401, code="unauthenticated")


def _intake_user(session, code: str):
    from . import inbox
    u = inbox.user_of_code(session, code) if _CODE.fullmatch(code or "") else None
    if u is None:
        raise CommandError("Unknown link.", 404, code="unknown_link")
    return u


@intake_router.get("/intake/{code}", include_in_schema=False)
def intake_who(code: str, request: Request, session: Session = Depends(get_session)):
    _intake_guard(request)
    return {"name": _intake_user(session, code).name}


@intake_router.post("/intake/{code}", include_in_schema=False)
def intake_upload(code: str, request: Request, files: list[UploadFile] = File(...), session: Session = Depends(get_session)):
    from . import auth
    _intake_guard(request)
    u = _intake_user(session, code)
    space = auth.personal_space(session, u).id
    accepted, errors = 0, []
    for f in files:
        try:
            filing.add_document(session, read_upload(f), f.filename or "datei", f.content_type, f"intake:{u.login}", source="intake", space_id=space)
            session.commit()
            accepted += 1
        except CommandError as exc:
            session.rollback()
            errors.append({"filename": f.filename, "message": str(exc), "code": exc.code})
    return {"accepted": accepted, "errors": errors}


@intake_router.post("/inbox/receive", include_in_schema=False)
async def inbox_receive(request: Request):
    import asyncio
    from . import db, inbox
    _intake_guard(request)
    raw = await request.body()
    to = [x.strip() for x in request.headers.get("X-Envelope-To", "").split(",") if x.strip()]

    def work():
        with db.SessionLocal() as session:
            try:
                out = inbox.receive(Context(session=session, actor="inbox", via="api", user_id=None), raw,
                                    request.headers.get("X-Envelope-From"), to)
                session.commit()
                return out
            except CommandError:
                session.rollback()
                raise
    out = await asyncio.to_thread(work)
    return {"documents": out["documents"]}


@intake_router.post("/intake/{code}/capture", include_in_schema=False)
def intake_capture(code: str, request: Request, pdf: UploadFile = File(...), images: list[UploadFile] = File([]),
                   title: str | None = Form(None), keep_metadata: bool | None = Form(None), tags: str | None = Form(None),
                   session: Session = Depends(get_session)):
    """The intake app's scan: like /capture, for the person of the intake code; typed tags are matched to existing
    ones (typos forgiven), unknown words only suggested."""
    from . import auth, inbox
    _intake_guard(request)
    u = _intake_user(session, code)
    space = auth.personal_space(session, u).id
    sources = [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", read_upload(i)) for n, i in enumerate(images, 1)]
    try:
        d = filing.add_document(session, read_upload(pdf), pdf.filename or "scan.pdf", "application/pdf", f"intake:{u.login}",
                                 source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata, space_id=space)
        if tags:
            route = inbox.parse_local(session, "+".join(x.strip() for x in tags.split(",") if x.strip()) + f"+{u.login}")
            inbox.apply(session, d, {**route, "space_id": space})
        session.commit()
    except CommandError:
        session.rollback()
        raise
    return {"id": d.id, "title": d.title}
