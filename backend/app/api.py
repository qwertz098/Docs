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
    data = storage.get(f.storage_key)
    import io
    from PIL import Image, ImageOps
    try:
        if f.content_type == "application/pdf":
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(data)
            if not 1 <= n <= len(doc):
                raise HTTPException(404, "No such page.")
            page = doc[n - 1]
            img = page.render(scale=min(4.0, max(200, min(w, 2400)) / max(page.get_width(), 1))).to_pil()
        elif f.content_type in reading.IMAGE_TYPES and n == 1:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            img.thumbnail((min(w, 2400), min(w, 2400) * 2))
        else:
            raise HTTPException(404, "No picture for this file type.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "The page cannot be shown.")
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="WEBP", quality=82)
    return Response(buf.getvalue(), media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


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

@router.post("/auth/login", operation_id="auth.login", tags=["auth"], summary="Sign in with login and password; sets the session cookie")
def login(body: auth_schemas.LoginIn, session: Session = Depends(get_session)):
    from . import auth
    try:
        user = auth.login(session, body)
    except CommandError as exc:
        raise HTTPException(exc.status, str(exc))
    resp = JSONResponse(auth.me_out(session, user).model_dump(mode="json"))
    resp.set_cookie(auth.COOKIE, auth.make_session(user.id), max_age=auth.SESSION_SECONDS, httponly=True, samesite="strict",
                     secure=False if settings.auth_insecure_cookie else True)
    return resp


@router.post("/auth/logout", operation_id="auth.logout", tags=["auth"], summary="Sign out")
def logout():
    from . import auth
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE)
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
