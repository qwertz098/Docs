"""Routes for documents and files: upload, mobile capture, file content, previews, ZIP export, ASN labels, the agent skill as ZIP."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import applink, auditlog, documents, filecheck, filing, reading, storage, views
from . import models as m
from . import schemas as s
from .api import _ctx, capture_sources, content_disposition, query_model, read_upload, store_files
from .commands import CommandError
from .db import get_session

router = APIRouter(prefix="/api/v1")


class UploadResult(BaseModel):
    added: list[s.DocumentDetail]
    errors: list[dict]



@router.post("/documents/upload", response_model=UploadResult, operation_id="document.upload_files", tags=["document"],
             summary="Upload one or more files (multipart); each becomes a document on the unsorted stack")
def upload(request: Request, files: list[UploadFile] = File(...), space_id: str | None = Form(None),
           title: str | None = Form(None, description="Title of the document (only with a single file)"),
           tags: str | None = Form(None, description="Comma separated tag names for every new document"),
           owner_app: str | None = Form(None, description="An app's service token: its app (erp); exactly one file"),
           external_ref: str | None = Form(None, description='An app\'s service token: {"kind": "purchase_doc", "id": "…"} as JSON'),
           session: Session = Depends(get_session)):
    from . import auth
    ctx = _ctx(session, request)
    if ctx.how == "app" or owner_app or external_ref:  # an app's document (ERP link): one file, the answer of document.upload
        return _app_upload(ctx, files, title, space_id, owner_app, external_ref, tags)
    added, errors = store_files(session, files, ctx.actor, auth.default_space(ctx, space_id),
                                title=title.strip()[:300] if title and title.strip() and len(files) == 1 else None, lang=ctx.lang)
    names = [t.strip() for t in (tags or "").split(",") if t.strip()]
    if names:
        for d in added:
            documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=names))
        session.commit()
    return UploadResult(added=[documents.detail(d) for d in added], errors=errors)


def _ref(raw: str | None) -> s.ExternalRef | None:
    import json
    if not raw:
        return None
    try:
        return s.ExternalRef.model_validate(json.loads(raw))
    except ValueError as exc:
        raise CommandError("external_ref: JSON {\"kind\": …, \"id\": …}.", 400, code="bad_ref") from exc


def _app_upload(ctx, files: list[UploadFile], title, space_id, owner_app, external_ref, tags):
    from fastapi.responses import JSONResponse
    from . import commands
    commands.check(ctx, commands.REGISTRY["document.upload"])
    if len(files) != 1:
        raise CommandError("An app's document: exactly one file per request.", 400, code="one_file")
    f = files[0]
    try:
        d = documents.store_upload(ctx, read_upload(f), f.filename or "document", f.content_type, title.strip()[:300] if title else None,
                                   space_id, owner_app, _ref(external_ref))
        if tags:
            documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=[t.strip() for t in tags.split(",") if t.strip()]))
        ctx.session.commit()
    except CommandError:
        ctx.session.rollback()
        raise
    return JSONResponse(documents.with_check(d).model_dump(mode="json"))


@router.post("/documents/{id}/versions", response_model=s.VersionOut, operation_id="document.add_version_file", tags=["document"],
             summary="A new version of a document's file (multipart); the command document.add_version takes it as base64")
def add_version_file(id: str, request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    from . import commands
    ctx = _ctx(session, request)
    commands.check(ctx, commands.REGISTRY["document.add_version"])
    try:
        out = documents.new_version(ctx, id, read_upload(file), file.filename or "document", file.content_type)
        session.commit()
    except CommandError:
        session.rollback()
        raise
    return out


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
    sources = capture_sources(images)
    d = filing.add_document(session, read_upload(pdf), pdf.filename or "capture.pdf", "application/pdf", ctx.actor,
                             source="capture", title=title or None, sources=sources, keep_metadata=keep_metadata, space_id=space)
    session.commit()
    if tags:
        documents.tag_document(ctx, s.TagChangeIn(id=d.id, add=[t.strip() for t in tags.split(",") if t.strip()]))
        session.commit()
    return documents.detail(d)


@router.get("/files/{file_id}", operation_id="file.content", tags=["document"],
            summary="Content of a stored file (original, bit for bit, or a machine-made copy: the unlocked copy of a password-protected "
                    "PDF, the PDF of a web page or an Office file); inline only for PDF and images",
            responses={200: {"content": {"application/octet-stream": {}}}})
def file_content(file_id: str, request: Request, download: bool = False, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    f = session.get(m.StoredFile, file_id)
    kept = f is not None and filing.kept_copy(f)  # the unlocked copy of a locked PDF, the PDF of a web page or an Office file
    if f is None or (f.role == "derived" and not kept) or not applink.can_read(ctx, f.document):  # an app's document: the app decides (applink.py)
        raise CommandError("File not found.", 404, code="not_found")
    media, headers = filecheck.safe_headers(f.content_type, f.filename, inline=not download)
    auditlog.audit(session, ctx.actor, "view" if not download else "download", f.document_id, {"file": f.id})
    session.commit()
    return Response(storage.get(f.storage_key), media_type=media, headers=headers)


@router.get("/documents/{id}/original", operation_id="document.original", tags=["document"],
            summary="The newest original of a document as a download (for dragging it out to the desktop)",
            responses={200: {"content": {"application/octet-stream": {}}}})
def document_original(id: str, request: Request, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or not applink.can_read(ctx, d):
        raise CommandError("Document not found.", 404, code="not_found")
    return file_content(filing.main_file(d).id, request, download=True, session=session)


@router.get("/documents/{id}/as-shown.pdf", operation_id="document.as_shown_pdf", tags=["document"],
            summary="The document as Docs shows it, as a PDF download: its pages turned as shown (/Rotate, nothing encoded "
                    "again); a machine-made copy, the original stays as it is", responses={200: {"content": {"application/pdf": {}}}})
def document_as_shown(id: str, request: Request, session: Session = Depends(get_session)):
    from . import pages
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or not applink.can_read(ctx, d):
        raise CommandError("Document not found.", 404, code="not_found")
    data, name = pages.as_shown(d)
    auditlog.audit(session, ctx.actor, "download", d.id, {"as_shown": True})
    session.commit()
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": content_disposition("attachment", name)})


@router.get("/documents/{id}/working.pdf", operation_id="document.working_pdf", tags=["document"],
            summary="The working version as a PDF (document.working): pages turned as shown, a text layer on scanned pages, active "
                    "content left out; a machine-made copy, the original stays unchanged. Not made yet: the pages as shown "
                    "(header X-Docs-Working: pending). `download`: as an attachment", responses={200: {"content": {"application/pdf": {}}}})
def document_working(id: str, request: Request, download: bool = False, session: Session = Depends(get_session)):
    from . import pages, working
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or not applink.can_read(ctx, d):
        raise CommandError("Document not found.", 404, code="not_found")
    st = working.status(d)
    if st.state == "pending" and working._xml_invoice(d) is not None:  # an XML e-invoice has no pages to show meanwhile: lay it out now
        st = working.build(session, d)
    if st.state == "none":
        raise CommandError("This document has no working version (its file has no pages): use the original.", 404, code="no_working")
    if not download and not st.viewable:
        # Shown in the browser's PDF viewer only where active content was looked for and left out: not while it is being
        # made, not an e-invoice or a signed PDF kept as it is (they are downloaded instead).
        raise CommandError("This working version cannot be shown in the browser's PDF viewer: download it.", 409, code="not_viewable")
    f = working.file_for(d)
    stem = (d.title or "document").strip()[:120] or "document"
    if f is not None:
        data = storage.get(f.storage_key)
    else:
        data = pages.as_shown(d)[0]
    auditlog.audit(session, ctx.actor, "download" if download else "view", d.id,
                   {"working": True, **({"file": f.id} if f is not None else {"pending": True})})
    session.commit()
    # Shown in the app's own frame (the browser's PDF viewer), never in another site's.
    return Response(data, media_type="application/pdf", headers={
        "Content-Disposition": content_disposition("attachment" if download else "inline", f"{stem}.pdf"),
        "X-Docs-Working": st.state, "X-Frame-Options": "SAMEORIGIN", "Content-Security-Policy": "frame-ancestors 'self'",
        "Cache-Control": "private, no-cache"})


@router.get("/documents/{id}/thumbnail", operation_id="document.thumbnail", tags=["document"],
            summary="Preview image (derived, turned like the first page; `r` only keeps the browser's cache apart per rotation)",
            responses={200: {"content": {"image/webp": {}}}})
def thumbnail(id: str, request: Request, r: int = 0, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    t = filing.thumb_file(d) if d and applink.can_read(ctx, d) else None
    if t is None:
        raise CommandError("No preview.", 404, code="not_found")
    return Response(storage.get(t.storage_key), media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"})


@router.get("/documents/{id}/page/{n}", operation_id="document.page_preview", tags=["document"],
            summary="One page as a picture (derived, for display; PDFs and images), turned as the page is shown (document.rotate); "
                    "`r` only keeps the browser's cache apart per rotation", responses={200: {"content": {"image/webp": {}}}})
def page_preview(id: str, n: int, request: Request, w: int = 1200, r: int = 0, session: Session = Depends(get_session)):
    ctx = _ctx(session, request)
    d = session.get(m.Document, id)
    if d is None or not applink.can_read(ctx, d):
        raise CommandError("Document not found.", 404, code="not_found")
    f = filing.view_file(d)  # a password-protected PDF: its unlocked copy, if a person made one
    from . import pages, sandbox
    try:
        webp = sandbox.page(storage.get(f.storage_key), f.content_type, n, max(200, min(w, reading.PAGE_MAX_WIDTH)), pages.angle_of(d, n))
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


_LIST_QUERY = query_model(s.ListIn, "ListIn_export")


@router.get("/export", operation_id="document.export", tags=["document"],
            summary="Any search as ZIP (the same filters as document.list; limit and offset are ignored). If more documents "
                    "match than DOCS_EXPORT_MAX (default 5000), the ZIP holds the first ones and the header X-Docs-Truncated is 1",
            responses={200: {"content": {"application/zip": {}}}})
def export_search(request: Request, raw: Annotated[_LIST_QUERY, Query()], session: Session = Depends(get_session)):  # type: ignore[valid-type]
    q = s.ListIn.model_validate(raw.model_dump(exclude_unset=True))  # type: ignore[attr-defined]  # field_filters: JSON texts in the URL
    query = q.model_dump(mode="json", exclude_defaults=True, exclude={"limit", "offset"})
    data, name, truncated = views.export_query(_ctx(session, request), query, q.q or q.tag or "export")
    return _zip_response(data, name, truncated)



@router.get("/paper/labels.pdf", operation_id="paper.labels", tags=["paper"],
            summary="ASN labels as a PDF for a label sheet (text and QR code), from a number on, skipping used labels; range_id: the "
                    "labels of that number range (its prefix and format; default: the default range)",
            responses={200: {"content": {"application/pdf": {}}}})
def paper_labels(request: Request, start: int | None = Query(None, ge=1, le=999_999_999), count: int = Query(27, ge=1, le=2000),
                 layout: str | None = None, skip: int = Query(0, ge=0, le=500), range_id: str | None = None,
                 session: Session = Depends(get_session)):
    from . import paper
    _ctx(session, request)
    cfg = paper.settings_of(session)
    r = session.get(m.AsnRange, range_id) if range_id else paper.default_range(session)
    if r is None:
        raise CommandError("Number range not found.", 404, code="not_found")
    first = start or paper.next_in(session, r)
    data = paper.labels_pdf(cfg, first, count, layout or cfg["layout"], skip, r=r)
    paper.printed(session, r, first + count - 1)  # these labels exist now: never handed out again
    session.commit()  # and a default range made just now
    stem = f"{r.prefix}{r.separator or ''}".strip().replace(" ", "-").replace("/", "-").lower() or "asn"
    name = f"{stem}-{first:0{int(r.digits)}d}-{first + count - 1:0{int(r.digits)}d}.pdf".replace("--", "-")
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": content_disposition("inline", name)})



@router.get("/paper/asn-sheets.pdf", operation_id="paper.asn_sheets", tags=["paper"],
            summary="ASN sheets as a PDF (A4, two pages each, the code on both sides): a separator sheet per number that gives the "
                    "document after it that ASN; from the range's next number on (start), count sheets; range_id as for labels",
            responses={200: {"content": {"application/pdf": {}}}})
def paper_asn_sheets(request: Request, start: int | None = Query(None, ge=1, le=999_999_999), count: int = Query(10, ge=1, le=200),
                     range_id: str | None = None, lang: str | None = None, session: Session = Depends(get_session)):
    from . import pages, paper
    ctx = _ctx(session, request)
    cfg = paper.settings_of(session)
    r = session.get(m.AsnRange, range_id) if range_id else paper.default_range(session)
    if r is None:
        raise CommandError("Number range not found.", 404, code="not_found")
    first = start or paper.next_in(session, r)
    place = cfg.get("mode", "single") == "single" and not r.box
    labels = [(paper.fmt(r, n), (paper.location_for(cfg, n, r) or "") if place else "") for n in range(first, first + count)]
    data, _ = pages.asn_sheets_pdf(pages.sheet_lang(ctx, lang), labels)
    paper.printed(session, r, first + count - 1)  # these numbers are on paper now: never handed out again
    session.commit()
    stem = f"{r.prefix}{r.separator or ''}".strip().replace(" ", "-").replace("/", "-").lower() or "asn"
    name = f"{stem}-sheets-{first:0{int(r.digits)}d}-{first + count - 1:0{int(r.digits)}d}.pdf".replace("--", "-")
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": content_disposition("inline", name)})


@router.get("/paper/separator.pdf", operation_id="paper.separator_pdf", tags=["paper"],
            summary="The separator sheet for batch scans as a PDF to print (two pages, front and back); the command "
                    "paper.separator_sheet answers it as base64", responses={200: {"content": {"application/pdf": {}}}})
def separator_pdf(request: Request, lang: str | None = None, session: Session = Depends(get_session)):
    from . import pages
    ctx = _ctx(session, request)
    data, used = pages.separator_pdf(pages.sheet_lang(ctx, lang))
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": content_disposition("inline", f"docs-separator-{used}.pdf")})


@router.get("/agent/skill.zip", operation_id="agent.skill_zip", tags=["agent"],
            summary="The skill for AI agents (skills/docs) as a ZIP for uploading to Claude or Claude Code; the command agent.skill "
                    "answers it as base64 (zip=true)", responses={200: {"content": {"application/zip": {}}}})
def agent_skill_zip(request: Request, session: Session = Depends(get_session)):
    from . import skill
    _ctx(session, request)  # signed in, like every command (the skill itself holds nothing of this installation)
    return _zip_response(skill.zip_bytes(), f"{skill.NAME}-skill.zip", False)
