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

router = APIRouter(prefix="/api/v1")


def actor(request: Request) -> str:
    """Single user without sign-in in the prototype; a header names the program when another app calls."""
    return request.headers.get("X-Docs-Actor", "user")[:120]


def _ctx(session: Session, request: Request) -> Context:
    via = "api" if request.headers.get("X-Docs-Actor") else "ui"
    return Context(session=session, actor=actor(request), via=via)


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
        try:
            return commands.run(_ctx(session, request), cmd.name, data)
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
async def upload(request: Request, files: list[UploadFile] = File(...), session: Session = Depends(get_session)):
    added, errors = [], []
    for f in files:
        try:
            d = service.add_document(session, await f.read(), f.filename or "document", f.content_type, actor(request))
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
                  tags: str | None = Form(None, description="Comma separated tag names"), session: Session = Depends(get_session)):
    sources = [(i.filename or f"page{n}.jpg", i.content_type or "image/jpeg", await i.read()) for n, i in enumerate(images, 1)]
    try:
        d = service.add_document(session, await pdf.read(), pdf.filename or "capture.pdf", "application/pdf", actor(request),
                                 source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata)
        session.commit()
        if tags:
            ctx = _ctx(session, request)
            service.tag_document(ctx, s.TagChangeIn(id=d.id, add=[t.strip() for t in tags.split(",") if t.strip()]))
            session.commit()
        return service.detail(session.get(m.Document, d.id))
    except CommandError as exc:
        raise HTTPException(exc.status if exc.status >= 400 else 409, str(exc))


@router.get("/files/{file_id}", operation_id="file.content", tags=["document"],
            summary="Content of a stored file (original, bit for bit); inline only for PDF and images",
            responses={200: {"content": {"application/octet-stream": {}}}})
def file_content(file_id: str, request: Request, download: bool = False, session: Session = Depends(get_session)):
    f = session.get(m.StoredFile, file_id)
    if f is None or f.role == "derived":
        raise HTTPException(404, "File not found.")
    media, headers = filecheck.safe_headers(f.content_type, f.filename, inline=not download)
    service.audit(session, actor(request), "view" if not download else "download", f.document_id, {"file": f.id})
    session.commit()
    return Response(storage.get(f.storage_key), media_type=media, headers=headers)


@router.get("/documents/{id}/thumbnail", operation_id="document.thumbnail", tags=["document"], summary="Preview image (derived)",
            responses={200: {"content": {"image/webp": {}}}})
def thumbnail(id: str, session: Session = Depends(get_session)):
    d = session.get(m.Document, id)
    t = service.thumb_file(d) if d else None
    if t is None:
        raise HTTPException(404, "No preview.")
    return Response(storage.get(t.storage_key), media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/views/{id}/export", operation_id="view.export", tags=["view"],
            summary="A saved view as ZIP: the originals unchanged plus index.csv", responses={200: {"content": {"application/zip": {}}}})
def export_view(id: str, request: Request, session: Session = Depends(get_session)):
    v = session.get(m.View, id)
    if v is None:
        raise HTTPException(404, "View not found.")
    data, name = service.export_query(_ctx(session, request), v.query or {}, v.name)
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/export", operation_id="document.export", tags=["document"],
            summary="Any search as ZIP (same filters as document.list)", responses={200: {"content": {"application/zip": {}}}})
def export_search(request: Request, q: Annotated[s.ListIn, Query()], session: Session = Depends(get_session)):
    data, name = service.export_query(_ctx(session, request), q.model_dump(exclude_defaults=True), q.q or q.tag or "export")
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})
