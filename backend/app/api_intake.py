"""The intake port and the own mail receiver: served on the internal listener (DOCS_INTERNAL_SOCKET, main.py) or, without
it, by the main app; authorised by a shared token plus the person's intake code, never by a sign-in cookie."""
import re

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from . import filing
from .api import capture_sources, read_upload, store_files
from .commands import CommandError, Context
from .db import get_session

router = APIRouter(prefix="/api/v1")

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


@router.get("/intake/{code}", include_in_schema=False)
def intake_who(code: str, request: Request, session: Session = Depends(get_session)):
    _intake_guard(request)
    return {"name": _intake_user(session, code).name}


@router.post("/intake/{code}", include_in_schema=False)
def intake_upload(code: str, request: Request, files: list[UploadFile] = File(...), title: str | None = Form(None),
                  session: Session = Depends(get_session)):
    """Files from the intake port (its page, the intake app's shares). `title` only with a single file; each error
    carries its status (202 quarantine and 409 already there mean: taken)."""
    from . import auth, notify
    _intake_guard(request)
    u = _intake_user(session, code)
    one = (title or "").strip()[:300] or None
    added, errors = store_files(session, files, f"intake:{u.login}", auth.personal_space(session, u).id, source="intake",
                                fallback=notify.text("name_file", notify.lang_of(session, u.id)),
                                title=one if len(files) == 1 else None)
    return {"accepted": len(added), "errors": [{k: e[k] for k in ("filename", "message", "code", "status")} for e in errors]}


@router.post("/inbox/receive", include_in_schema=False)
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


@router.post("/intake/{code}/capture", include_in_schema=False)
def intake_capture(code: str, request: Request, pdf: UploadFile = File(...), images: list[UploadFile] = File([]),
                   title: str | None = Form(None), keep_metadata: bool | None = Form(None), tags: str | None = Form(None),
                   session: Session = Depends(get_session)):
    """The intake app's scan: like /capture, for the person of the intake code; typed tags are matched to existing
    ones (typos forgiven), unknown words only suggested."""
    from . import auth, inbox
    _intake_guard(request)
    u = _intake_user(session, code)
    space = auth.personal_space(session, u).id
    sources = capture_sources(images)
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
