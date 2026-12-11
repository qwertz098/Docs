"""HTTP API: one typed route per command (generated from the registry, operation id = command name, so Swagger at /docs
shows every function with its schema), plus the binary routes (upload, capture, file content, thumbnail, export)."""
import inspect
import re
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, Query, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, create_model
from sqlalchemy.orm import Session

from . import commands, filecheck, schemas as s, service, storage
from . import models as m
from .commands import REGISTRY, CommandError, Context
from .db import get_session
from .config import settings
from . import auth as auth_schemas

router = APIRouter(prefix="/api/v1")


def actor(request: Request) -> str:
    """A header names the program when another app calls (e.g. the ERP); otherwise the signed-in person."""
    return request.headers.get("X-Docs-Actor", "user")[:120]


def _ctx(session: Session, request: Request) -> Context:
    from . import auth
    try:
        user = auth.current_user(session, request)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    via = "api" if request.headers.get("X-Docs-Actor") else "ui"
    name = request.headers.get("X-Docs-Actor") or user.login
    return Context(session=session, actor=name[:120], via=via, user_id=user.id)


def _error(exc: CommandError):
    raise HTTPException(exc.status if exc.status >= 400 else 409, str(exc)) if exc.status >= 400 else None


def _make_route(cmd: commands.Command):
    path_params = re.findall(r"{(\w+)}", cmd.path)
    fields = cmd.input.model_fields
    rest = {k: (v.annotation, v) for k, v in fields.items() if k not in path_params}
    rest_model = create_model(f"{cmd.input.__name__}_{cmd.name.replace('.', '_')}_rest", **rest) if rest else None

    def endpoint(request: Request, session: Session = Depends(get_session), **kwargs):
        data = {k: kwargs[k] for k in path_params}
        body = kwargs.get("payload")
        if body is not None:
            data.update(body.model_dump(exclude_unset=True))
        ctx = _ctx(session, request)
        try:
            return commands.run(ctx, cmd.name, data)
        except CommandError as exc:
            if exc.status == 202:
                return JSONResponse({"ok": False, "quarantined": True, "message": str(exc)}, status_code=202)
            raise HTTPException(exc.status, str(exc))

    params = [inspect.Parameter("request", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=Request),
              inspect.Parameter("session", inspect.Parameter.KEYWORD_ONLY, default=Depends(get_session), annotation=Session)]
    for name in path_params:
        params.append(inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=Annotated[str, Path()]))
    if rest_model is not None:
        kind = Query() if cmd.method in ("GET", "DELETE") else None
        ann = Annotated[rest_model, kind] if kind is not None else rest_model
        params.append(inspect.Parameter("payload", inspect.Parameter.KEYWORD_ONLY, annotation=ann))
    endpoint.__signature__ = inspect.Signature(params)
    endpoint.__name__ = cmd.name.replace(".", "_")
    router.add_api_route(cmd.path, endpoint, methods=[cmd.method], response_model=cmd.output, operation_id=cmd.name,
                         summary=cmd.summary, tags=[cmd.name.split(".")[0]],
                         description=f"Command `{cmd.name}` ({cmd.kind}). Also available as MCP tool `{cmd.name.replace('.', '_')}`.")


_built = False


def build() -> None:
    global _built
    if _built:
        return
    _built = True
    for cmd in REGISTRY.values():
        _make_route(cmd)


# --- binary routes ---------------------------------------------------------------------------------------

class UploadResult(BaseModel):
    added: list[s.DocumentDetail]
    errors: list[dict]


@router.post("/documents/upload", response_model=UploadResult, operation_id="document.upload_files", tags=["document"],
             summary="Upload one or more files (multipart); each becomes a document on the unsorted stack")
async def upload(request: Request, files: list[UploadFile] = File(...), space_id: str | None = Form(None), session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    try:
        space = auth.default_space(ctx, space_id)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    added, errors = [], []
    for f in files:
        try:
            d = service.add_document(session, await f.read(), f.filename or "document", f.content_type, ctx.actor, space_id=space)
            session.commit()
            added.append(service.detail(d))
        except CommandError as exc:
            session.rollback()
            errors.append({"filename": f.filename, "message": str(exc), "status": exc.status})
    return UploadResult(added=added, errors=errors)


@router.post("/capture", response_model=s.DocumentDetail, operation_id="capture.upload", tags=["capture"],
             summary="Mobile capture: the corrected PDF plus the unchanged camera images (originals) in one document")
async def capture(request: Request, pdf: UploadFile = File(..., description="PDF made on the device"),
                  images: list[UploadFile] = File([], description="Unchanged camera images (originals)"),
                  title: str | None = Form(None), keep_metadata: bool | None = Form(None),
                  tags: str | None = Form(None, description="Comma separated tag names"), space_id: str | None = Form(None),
                  session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    try:
        space = auth.default_space(ctx, space_id)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    sources = [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", await i.read()) for n, i in enumerate(images, 1)]
    try:
        d = service.add_document(session, await pdf.read(), pdf.filename or "capture.pdf", "application/pdf", ctx.actor,
                                 source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata, space_id=space)
        session.commit()
        if tags:
            service.tag_document(ctx, s.TagChangeIn(id=d.id, add=[t.strip() for t in tags.split(",") if t.strip()]))
            session.commit()
        return service.detail(session.get(m.Document, d.id))
    except CommandError as exc:
        raise HTTPException(exc.status if exc.status >= 400 else 409, str(exc))


@router.get("/files/{file_id}", operation_id="file.content", tags=["document"],
            summary="Content of a stored file (original, bit for bit); inline only for PDF and images",
            responses={200: {"content": {"application/octet-stream": {}}}})
def file_content(file_id: str, request: Request, download: bool = False, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    f = session.get(m.StoredFile, file_id)
    if f is None or f.role == "derived" or f.document.space_id not in auth.readable(session, ctx.user_id):
        raise HTTPException(404, "File not found.")
    media, headers = filecheck.safe_headers(f.content_type, f.filename, inline=not download)
    service.audit(session, ctx.actor, "view" if not download else "download", f.document_id, {"file": f.id})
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
        raise HTTPException(404, "Document not found.")
    return file_content(service.main_file(d).id, request, download=True, session=session)


@router.get("/documents/{id}/thumbnail", operation_id="document.thumbnail", tags=["document"], summary="Preview image (derived)",
            responses={200: {"content": {"image/webp": {}}}})
def thumbnail(id: str, request: Request, session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    t = service.thumb_file(d) if d and d.space_id in auth.readable(session, ctx.user_id) else None
    if t is None:
        raise HTTPException(404, "No preview.")
    return Response(storage.get(t.storage_key), media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/documents/{id}/page/{n}", operation_id="document.page_preview", tags=["document"],
            summary="One page as a picture (derived, for display; PDFs and images)", responses={200: {"content": {"image/webp": {}}}})
def page_preview(id: str, n: int, request: Request, w: int = 1200, session: Session = Depends(get_session)):
    from . import auth, reading
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or d.space_id not in auth.readable(session, ctx.user_id):
        raise HTTPException(404, "Document not found.")
    f = service.main_file(d)
    from . import sandbox
    try:
        webp = sandbox.page(storage.get(f.storage_key), f.content_type, n, w)
    except ValueError as exc:
        raise HTTPException(404 if "page" in str(exc) or "type" in str(exc) else 422, "The page cannot be shown.")
    except Exception:
        raise HTTPException(422, "The page cannot be shown.")
    return Response(webp, media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/views/{id}/export", operation_id="view.export", tags=["view"],
            summary="A saved view as ZIP: the originals unchanged plus index.csv", responses={200: {"content": {"application/zip": {}}}})
def export_view(id: str, request: Request, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    v = session.get(m.View, id)
    if v is None or (v.owner_id and v.owner_id != ctx.user_id):
        raise HTTPException(404, "View not found.")
    data, name = service.export_query(ctx, v.query or {}, v.name)
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/export", operation_id="document.export", tags=["document"],
            summary="Any search as ZIP (same filters as document.list)", responses={200: {"content": {"application/zip": {}}}})
def export_search(request: Request, q: Annotated[s.ListIn, Query()], session: Session = Depends(get_session)):
    data, name = service.export_query(_ctx(session, request), q.model_dump(exclude_defaults=True), q.q or q.tag or "export")
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


# --- sign-in (DOCS_AUTH=local) ----------------------------------------------------------------------------------

@router.post("/auth/login", operation_id="auth.login", tags=["auth"],
             summary="Sign in with login and password; sets the session cookie, or asks for the second factor")
def login(body: auth_schemas.LoginIn, session: Session = Depends(get_session)):
    from . import auth, twofactor
    try:
        user = auth.login(session, body)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    if twofactor.has_second(session, user.id) or twofactor.required():
        kinds = {f.kind for f in twofactor.factors(session, user.id)}
        resp = JSONResponse({"second_factor": {"passkey": "passkey" in kinds, "code": bool(kinds & {"totp", "recovery"})},
                             "setup_required": not twofactor.has_second(session, user.id)})
        resp.set_cookie(twofactor.PENDING_COOKIE, twofactor.make_pending(user.id), max_age=twofactor.PENDING_SECONDS, httponly=True,
                        samesite="strict", secure=not settings.auth_insecure_cookie)
        return resp
    return _signed_in(session, user)


def _signed_in(session, user, body: dict | None = None):
    from . import auth, twofactor
    resp = JSONResponse({**auth.me_out(session, user).model_dump(mode="json"), **(body or {})})
    resp.set_cookie(auth.COOKIE, auth.make_session(user.id), max_age=auth.SESSION_SECONDS, httponly=True, samesite="strict",
                    secure=False if settings.auth_insecure_cookie else True)
    resp.delete_cookie(twofactor.PENDING_COOKIE)
    session.commit()
    return resp


def _pending_user(session, request: Request):
    from . import auth, twofactor
    uid = twofactor.read_pending(request.cookies.get(twofactor.PENDING_COOKIE))
    user = session.get(auth.User, uid) if uid else None
    if user is None or not user.active:
        raise HTTPException(401, "Please sign in again.")
    return user


def _account_user(session, request: Request):
    """Signed in, or in the pending step of someone who still has to set up a second factor (DOCS_REQUIRE_2FA)."""
    from . import auth, twofactor
    try:
        return auth.current_user(session, request), False
    except CommandError:
        user = _pending_user(session, request)
        if twofactor.has_second(session, user.id):
            raise HTTPException(401, "Please confirm with your second factor first.")
        return user, True


class CodeIn(BaseModel):
    code: str


class PasskeyIn(BaseModel):
    credential: dict
    name: str = ""


@router.post("/auth/2fa/code", operation_id="auth.second_code", tags=["auth"], summary="Second step: a TOTP or recovery code")
def second_code(body: CodeIn, request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user = _pending_user(session, request)
    try:
        ok = twofactor.check_code(session, user.id, body.code)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    if not ok:
        session.commit()
        raise HTTPException(401, "The code does not fit.")
    return _signed_in(session, user)


@router.post("/auth/2fa/passkey/options", operation_id="auth.second_passkey_options", tags=["auth"], summary="Second step: passkey challenge")
def second_passkey_options(request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user = _pending_user(session, request)
    try:
        return twofactor.passkey_login_options(session, user.id, request)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))


@router.post("/auth/2fa/passkey", operation_id="auth.second_passkey", tags=["auth"], summary="Second step: the signed passkey answer")
def second_passkey(body: PasskeyIn, request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user = _pending_user(session, request)
    try:
        ok = twofactor.passkey_login(session, user.id, request, body.credential)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    if not ok:
        session.commit()
        raise HTTPException(401, "The passkey was not accepted.")
    return _signed_in(session, user)


@router.get("/account/2fa", operation_id="account.second_factors", tags=["auth"], summary="My second factors")
def my_factors(request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user, _ = _account_user(session, request)
    items = [{"id": f.id, "kind": f.kind, "name": f.name, "created_at": f.created_at.isoformat(),
              "last_used_at": f.last_used_at.isoformat() if f.last_used_at else None}
             for f in twofactor.factors(session, user.id) if f.kind != "recovery"]
    rec = twofactor.factors(session, user.id, "recovery")
    return {"required": twofactor.required(), "items": items, "recovery_left": len(rec[0].data.get("hashes", [])) if rec else 0,
            "auth": settings.auth}


@router.post("/account/2fa/passkey/options", operation_id="account.passkey_options", tags=["auth"], summary="Start adding a passkey")
def add_passkey_options(request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user, _ = _account_user(session, request)
    return twofactor.passkey_register_options(session, user, request)


@router.post("/account/2fa/passkey", operation_id="account.passkey_add", tags=["auth"], summary="Add a passkey")
def add_passkey(body: PasskeyIn, request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    from .service import audit
    user, pending = _account_user(session, request)
    try:
        codes = twofactor.passkey_register(session, user, request, body.credential, body.name)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    audit(session, user.login, "second_factor_add", None, {"kind": "passkey"})
    if pending:
        return _signed_in(session, user, {"recovery_codes": codes})
    session.commit()
    return {"recovery_codes": codes}


@router.post("/account/2fa/totp/start", operation_id="account.totp_start", tags=["auth"], summary="Start setting up an authenticator app")
def totp_start(request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    user, _ = _account_user(session, request)
    return twofactor.totp_start(user.id, user.login)


@router.post("/account/2fa/totp", operation_id="account.totp_add", tags=["auth"], summary="Confirm the authenticator app with a code")
def totp_add(body: CodeIn, request: Request, session: Session = Depends(get_session)):
    from . import twofactor
    from .service import audit
    user, pending = _account_user(session, request)
    try:
        codes = twofactor.totp_confirm(session, user.id, body.code)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    audit(session, user.login, "second_factor_add", None, {"kind": "totp"})
    if pending:
        return _signed_in(session, user, {"recovery_codes": codes})
    session.commit()
    return {"recovery_codes": codes}


@router.post("/account/2fa/recovery", operation_id="account.recovery_new", tags=["auth"], summary="New recovery codes (the old ones stop working)")
def recovery_new(request: Request, session: Session = Depends(get_session)):
    from . import auth, twofactor
    try:
        user = auth.current_user(session, request)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    codes = twofactor.new_recovery(session, user.id)
    session.commit()
    return {"recovery_codes": codes}


@router.delete("/account/2fa/{factor_id}", operation_id="account.second_factor_remove", tags=["auth"], summary="Remove a passkey or the authenticator app")
def factor_remove(factor_id: str, request: Request, session: Session = Depends(get_session)):
    from . import auth, twofactor
    from .service import audit
    try:
        user = auth.current_user(session, request)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    f = session.get(twofactor.Factor, factor_id)
    if f is None or f.user_id != user.id:
        raise HTTPException(404, "Not found.")
    others = [x for x in twofactor.factors(session, user.id) if x.kind in ("passkey", "totp") and x.id != f.id]
    if twofactor.required() and not others:
        raise HTTPException(409, "A second factor is required here; add another one first.")
    session.delete(f)
    if not others:
        for r in twofactor.factors(session, user.id, "recovery"):
            session.delete(r)
    audit(session, user.login, "second_factor_remove", None, {"kind": f.kind})
    session.commit()
    return {"ok": True}


@router.post("/auth/logout", operation_id="auth.logout", tags=["auth"], summary="Sign out")
def logout():
    from . import auth
    from . import twofactor
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE)
    resp.delete_cookie(twofactor.PENDING_COOKIE)
    return resp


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
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{name}"'})


# --- banking: statement files in, transfer files and GiroCodes out ---------------------------------------------------

@router.post("/accounts/{id}/import", operation_id="account.import", tags=["banking"],
             summary="Import a bank statement file (CAMT.053/052, MT940, CSV) into an account; the file is kept as a document")
async def import_statement(id: str, request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    from . import banking
    ctx = _ctx(session, request)
    data = await file.read()
    try:
        acc = banking._acc(ctx, id, write=True)
        try:
            acct_iban, rows, fmt = banking.parse(data, file.filename or "statement")
        except (ValueError, KeyError) as exc:
            raise CommandError(f"Statement not readable: {exc}", 400) from exc
        if acct_iban and banking.norm_iban(acct_iban) != acc.iban:
            raise CommandError(f"The statement belongs to {acct_iban}, not to {acc.iban}.", 409)
        doc_id = None
        try:
            d = service.add_document(session, data, file.filename or f"kontoauszug.{fmt}", file.content_type, ctx.actor, source="import",
                                     space_id=acc.space_id)
            d.doc_type_id = service._doc_type(session, "statement").id
            d.status = "filed"
            doc_id = d.id
        except CommandError:
            session.rollback()  # the same file again: bookings are still checked against duplicates
            acc = banking._acc(ctx, id, write=True)
        new, dup = banking.import_rows(session, acc, rows, doc_id)
        from . import contracts
        contracts.ensure_for_account(session, acc)
        bal = banking.closing_balance(data, fmt)
        if bal:
            contracts.record_balance(session, acc.id, bal[0], bal[1], doc_id)
        proposals = banking.propose(session, acc)
        service.audit(session, ctx.actor, "statement_import", doc_id, {"account": acc.id, "format": fmt, "new": new, "duplicates": dup, "proposals": proposals})
        session.commit()
    except CommandError as exc:
        session.rollback()
        raise HTTPException(exc.status if exc.status >= 400 else 400, str(exc))
    return {"format": fmt, "new": new, "duplicates": dup, "proposals": proposals, "document_id": doc_id}


@router.get("/transfers/{id}/file", operation_id="transfer.file", tags=["banking"], summary="The SEPA transfer file (pain.001 XML)",
            responses={200: {"content": {"application/xml": {}}}})
def transfer_file(id: str, request: Request, session: Session = Depends(get_session)):
    from . import banking
    ctx = _ctx(session, request)
    b = session.get(banking.TransferBatch, id)
    if b is None or not banking._visible(ctx, b.account_id):
        raise HTTPException(404, "Transfer file not found.")
    return Response(b.xml, media_type="application/xml", headers={"Content-Disposition": f'attachment; filename="{b.filename}"'})


@router.get("/documents/{id}/girocode.svg", operation_id="document.girocode", tags=["banking"],
            summary="GiroCode (EPC QR) of an invoice for the banking app; name, IBAN, amount, purpose can be overridden",
            responses={200: {"content": {"image/svg+xml": {}}}})
def girocode(id: str, request: Request, name: str | None = None, iban: str | None = None, amount: float | None = None,
             purpose: str | None = None, bic: str | None = None, session: Session = Depends(get_session)):
    import io as _io
    import segno
    from . import banking
    ctx = _ctx(session, request)
    try:
        d = service._doc(ctx, id, write=False)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    pd = banking.payment_data(session, d)
    iban = iban or pd["iban"]
    name = name or pd["name"]
    problem = banking.iban_problem(iban) if iban else "Keine IBAN auf der Rechnung gefunden."
    if problem or not name:
        raise HTTPException(409, problem or "Kein Empfängername.")
    payload = banking.girocode_payload(name, iban, amount if amount is not None else pd["amount"], purpose or pd["purpose"], bic or pd["bic"])
    buf = _io.BytesIO()
    segno.make_qr(payload, error="m", encoding="utf-8").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/banking/blz", operation_id="banking.blz_upload", tags=["banking"],
             summary="Upload the Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT) for bank names and BIC")
async def blz_upload(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    from . import banking
    from .config import settings as cfg
    _ctx(session, request)
    data = await file.read()
    lines = data.decode("latin-1", errors="replace").splitlines()
    if not lines or not all(len(x) >= 150 and x[:8].isdigit() for x in lines[:5]):
        raise HTTPException(400, "This is not the Bundesbank bank code file (fixed-width text, one bank code per line).")
    (cfg.data_dir / "blz.txt").write_bytes(data)
    return {"banks": sum(1 for x in lines if len(x) >= 150 and x[8] == "1")}


# --- intake port and own mail receiver (internal network, shared token; no sign-in cookie) ---------------------------

def _intake_guard(request: Request) -> None:
    from . import inbox
    if not inbox.token_ok(request.headers.get("X-Docs-Intake-Token")):
        raise HTTPException(401, "token")


@router.get("/intake/{code}", include_in_schema=False)
def intake_who(code: str, request: Request, session: Session = Depends(get_session)):
    from . import inbox
    _intake_guard(request)
    u = inbox.user_of_code(session, code)
    if u is None:
        raise HTTPException(404, "Unknown link.")
    return {"name": u.name}


@router.post("/intake/{code}", include_in_schema=False)
async def intake_upload(code: str, request: Request, files: list[UploadFile] = File(...), session: Session = Depends(get_session)):
    from . import auth, inbox
    _intake_guard(request)
    u = inbox.user_of_code(session, code)
    if u is None:
        raise HTTPException(404, "Unknown link.")
    space = auth.personal_space(session, u).id
    accepted, errors = 0, []
    for f in files:
        try:
            service.add_document(session, await f.read(), f.filename or "datei", f.content_type, f"intake:{u.login}", source="intake", space_id=space)
            session.commit()
            accepted += 1
        except CommandError as exc:
            session.rollback()
            errors.append({"filename": f.filename, "message": str(exc)})
    return {"accepted": accepted, "errors": errors}


@router.post("/inbox/receive", include_in_schema=False)
async def inbox_receive(request: Request, session: Session = Depends(get_session)):
    from . import inbox
    _intake_guard(request)
    raw = await request.body()
    to = [x.strip() for x in request.headers.get("X-Envelope-To", "").split(",") if x.strip()]
    try:
        out = inbox.receive(Context(session=session, actor="inbox", via="api", user_id=None), raw, request.headers.get("X-Envelope-From"), to)
        session.commit()
    except CommandError as exc:
        session.rollback()
        raise HTTPException(exc.status if exc.status >= 400 else 400, str(exc))
    return {"documents": out["documents"]}


@router.post("/intake/{code}/capture", include_in_schema=False)
async def intake_capture(code: str, request: Request, pdf: UploadFile = File(...), images: list[UploadFile] = File([]),
                         title: str | None = Form(None), keep_metadata: bool | None = Form(None), tags: str | None = Form(None),
                         session: Session = Depends(get_session)):
    """The intake app's scan: like /capture, for the person of the intake code; typed tags are matched to existing
    ones (typos forgiven), unknown words only suggested."""
    from . import auth, inbox
    _intake_guard(request)
    u = inbox.user_of_code(session, code)
    if u is None:
        raise HTTPException(404, "Unknown link.")
    space = auth.personal_space(session, u).id
    sources = [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", await i.read()) for n, i in enumerate(images, 1)]
    try:
        d = service.add_document(session, await pdf.read(), pdf.filename or "scan.pdf", "application/pdf", f"intake:{u.login}",
                                 source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata, space_id=space)
        if tags:
            route = inbox.parse_local(session, "+".join(x.strip() for x in tags.split(",") if x.strip()) + f"+{u.login}")
            inbox.apply(session, d, {**route, "space_id": space})
        session.commit()
    except CommandError as exc:
        session.rollback()
        raise HTTPException(exc.status if exc.status >= 400 else 409, str(exc))
    return {"id": d.id, "title": d.title}
