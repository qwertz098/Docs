"""Working version of a document (owner 2026-12-16: „eine abschliessende Arbeitsversion wo (offline?) alle dinge
eingearbeitet werden und dann nur noch mit dieser hantiert wird (ansicht, download, sharing) und das original voll im
hintergrund bleibt“; on the cost of text recognition: „das liegt dann in der arbeitsversion“).

One PDF per document that holds everything Docs knows about its pages: made from the file whose pages are shown (the
newest original – a filled-in form is its own version –, the unlocked copy of a password-protected PDF, the PDF of a
web page or an Office file), its pages turned as shown, an invisible text layer on scanned pages, attachments, form and
bookmarks taken over, active content left out (archivepdf.py). It is what people view in the browser's PDF viewer,
download and send; the original stays as it is, bit for bit, and can always be had.

Made in the background (job "working versions", a time budget per minute: text recognition takes seconds per scanned
page on a NAS), stored as a derived file marked machine-made, made again when what it is made from changes
(`Document.working_key` is cleared: a new version, a turn, an unlocked or rendered copy). Where it would be the same as
the original (a PDF with text on every page, nothing turned, nothing active) no copy is stored: the original is the
working version. A file type without pages has none; then the original is what is downloaded and sent – except an
XML e-invoice (XRechnung, UBL, CII): its working version is a readable PDF Docs lays out from the invoice's data
(einvoice_pdf.py, owner 2026-12-17), marked as made from the XML; the XML stays the original.
"""
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from . import models as m
from . import storage
from .commands import CommandError, Context, command

log = logging.getLogger("docs.working")

VERSION = 1  # of how the working version is made: a higher number makes every one again
HOW = "working"


class WorkingOut(BaseModel):
    state: str = Field(description="ready: a working version is stored | original: the original is the working version (nothing "
                                   "to add) | pending: it is being made in the background (downloads meanwhile get the pages as "
                                   "shown) | none: the file has no pages (the original is used)")
    pages_with_text_layer: list[int] = Field([], description="Pages that got an invisible text layer from text recognition")
    turned: list[int] = Field([], description="Pages turned as shown")
    left_out: list[str] = Field([], description="Active content left out (JavaScript, actions)")
    kept_as_is: str | None = Field(None, description="Why the original is the working version although it could get more: e-invoice | signed")
    protected: bool = Field(False, description="Made from the unlocked copy of a password-protected PDF: downloads and mails take the "
                                               "original unless the person asks for the unlocked pages")
    from_einvoice: bool = Field(False, description="A readable PDF Docs made from the data of an XML e-invoice (the XML is the original "
                                                   "and the invoice that counts)")
    viewable: bool = Field(False, description="Safe to show in the browser's PDF viewer: active content was looked for and left out")
    reason: str | None = Field(None, description="Why there is none (state none)")
    made_at: str | None = None


SOURCE_TYPES = ("application/pdf", "image/jpeg", "image/png")  # what can go into a PDF without encoding it again


def _source(d: m.Document) -> m.StoredFile | None:
    from .pages import _paged_file
    try:
        f = _paged_file(d, copy=True)
    except CommandError:
        return None
    return f if f.content_type in SOURCE_TYPES else None


def _xml_invoice(d: m.Document) -> m.StoredFile | None:
    """The main file when it is a pure XML e-invoice (no PDF around it): its working version is laid out from its data."""
    from .einvoice_docs import of
    from .filing import main_file
    inv = of(d)
    if not inv or inv.get("embedded"):
        return None
    try:
        f = main_file(d)
    except CommandError:
        return None
    return None if f.content_type == "application/pdf" else f


def _can_read() -> bool:
    import shutil

    from . import sandbox
    return bool(shutil.which("tesseract") or sandbox.enabled())


def key_of(d: m.Document) -> str:
    """What the working version is made from: the source file, the turns and whether text recognition is there; it starts
    with VERSION, so the background job finds the ones made the older way."""
    from .filing import main_file
    from .pages import rotation
    try:
        main = main_file(d).sha256
    except CommandError:
        main = ""
    src = _source(d)
    from . import einvoice_pdf
    xml = _xml_invoice(d) is not None if src is None else False
    raw = json.dumps([main, src.sha256 if src else None, sorted(rotation(d).items()), _can_read(), einvoice_pdf.TEMPLATE if xml else None])
    return f"{VERSION}:{hashlib.sha256(raw.encode()).hexdigest()[:56]}"


def _info(d: m.Document) -> dict:
    return (d.page_state or {}).get("working") or {}


def stored_file(d: m.Document) -> m.StoredFile | None:
    return next((f for f in d.files if f.role == "derived" and (f.check_detail or {}).get("derived") == HOW), None)


def status(d: m.Document) -> WorkingOut:
    info = _info(d)
    fresh = bool(d.working_key) and d.working_key == info.get("key") and d.working_key == key_of(d)
    state = "pending" if fresh or _source(d) is not None or _xml_invoice(d) is not None else "none"  # a file without pages: none, without waiting
    if fresh:
        state = info.get("state") or "pending"
        if state == "ready" and stored_file(d) is None:
            state = "pending"
    kept = info.get("kept_as_is") if fresh else None
    return WorkingOut(state=state, pages_with_text_layer=info.get("layered") or [], turned=info.get("turned") or [],
                      left_out=info.get("stripped") or [], kept_as_is=kept,
                      protected=bool(info.get("protected")) if fresh else False,
                      from_einvoice=bool(info.get("einvoice")) if fresh else False,
                      viewable=state == "ready" or (state == "original" and not kept),
                      reason=(info.get("reason") if fresh else "no pages") if state == "none" else None,
                      made_at=info.get("at") if fresh else None)


def _keep_as_is(d: m.Document, src: m.StoredFile) -> str | None:
    """An original that must go out as it is: an e-invoice (its PDF/A-3 with the invoice XML is what the law asks for) or
    a digitally signed PDF (any change breaks the signature). Its working version is the original itself."""
    from .filing import main_file
    if src.id != main_file(d).id:
        return None
    if (d.fields or {}).get("_einvoice"):
        return "e-invoice"
    if src.content_type == "application/pdf" and _signed(storage.get(src.storage_key)):
        return "signed"
    return None


def _signed(data: bytes) -> bool:
    """A signature field that holds a signature, or a document time stamp (a PDF that cannot be read but looks signed
    counts as signed: it stays as it is)."""
    if b"/ByteRange" not in data:
        return False
    import io

    from pypdf import PdfReader
    try:
        r = PdfReader(io.BytesIO(data))
        if r.is_encrypted:
            return True
        root = r.root_object
        form = root.get("/AcroForm")
        fields = list((form.get_object().get("/Fields") or []) if form is not None else [])
        seen: set[int] = set()
        while fields:
            f: Any = fields.pop().get_object()
            if id(f) in seen or len(seen) > 100000:
                continue
            seen.add(id(f))
            if f.get("/FT") == "/Sig" and f.get("/V") is not None:
                return True
            fields.extend(f.get("/Kids") or [])
        perms = root.get("/Perms")
        return perms is not None and any(k in perms.get_object() for k in ("/DocMDP", "/UR3"))
    except Exception:  # noqa: BLE001  unreadable: keep it as it is
        return True


def stale(d: m.Document) -> None:
    """What the working version is made from changed: the background job makes it again."""
    d.working_key = None


def build(session, d: m.Document) -> WorkingOut:
    """Make the working version now (in the reader child process or the sandbox: the file came from outside)."""
    from . import reading, sandbox
    from .filing import _store_file, main_file
    from .pages import rotation
    key = key_of(d)
    src = _source(d)
    info: dict = {"key": key, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    out = None
    why = _keep_as_is(d, src) if src is not None else None
    if src is not None and why is None:
        langs = reading.languages(reading.hint_for(session), (d.text or "")[:2000]) if _can_read() else None
        try:  # the long part (seconds per scanned page), without holding the document
            out = sandbox.archive(storage.get(src.storage_key), src.content_type, rotation(d), langs)
        except ValueError as exc:
            info |= {"state": "none", "reason": str(exc)[:200]}
    xml = _xml_invoice(d) if src is None else None
    made = _from_einvoice(xml, info) if xml is not None else None
    # Meanwhile a person may have filed a new version, turned a page or changed fields: take the document again, locked,
    # and keep the result only when it was made from what is there now (the next run makes it otherwise).
    session.execute(select(m.Document.id).where(m.Document.id == d.id).with_for_update())  # the row only: no outer joins
    session.refresh(d)
    if key_of(d) != key:
        return status(d)
    old = stored_file(d)
    if src is not None and src.id != main_file(d).id and (src.check_detail or {}).get("derived") == "unlocked":
        info["protected"] = True
    if xml is not None and made is not None:
        stem = (d.title or xml.filename.rsplit(".", 1)[0] or "invoice").strip()[:120]
        f = _store_file(session, d, made, f"{stem}.pdf"[:255], "application/pdf", "derived", xml.version, None)
        f.check_detail = {**(f.check_detail or {}), "derived": HOW, "machine_made": True, "from_file": xml.id,
                          "from_sha256": xml.sha256, "from_einvoice": True, "at": info["at"]}
        if f not in d.files:
            d.files.append(f)
        info |= {"state": "ready", "file": f.id, "einvoice": True}
    elif src is None:
        info.setdefault("state", "none")
        info.setdefault("reason", "no pages")
    elif why is not None:
        info |= {"state": "original", "kept_as_is": why}
    else:
        if out is not None:
            info |= {"layered": out.get("layered") or [], "turned": out.get("turned") or [], "stripped": out.get("stripped") or []}
            same = (src.id == main_file(d).id and src.content_type == "application/pdf"
                    and not (info["layered"] or info["turned"] or info["stripped"]))
            if same:
                info["state"] = "original"
            else:
                stem = (d.title or src.filename.rsplit(".", 1)[0] or "document").strip()[:120]
                f = _store_file(session, d, out["pdf"], f"{stem}.pdf"[:255], "application/pdf", "derived", src.version, None)
                f.check_detail = {**(f.check_detail or {}), "derived": HOW, "machine_made": True, "from_file": src.id,
                                  "from_sha256": src.sha256, "at": info["at"]}
                if f not in d.files:  # the answer below must already see it
                    d.files.append(f)
                info |= {"state": "ready", "file": f.id}
    if old is not None and info.get("file") != old.id:
        storage.remove(old.storage_key)
        d.files.remove(old)
        session.delete(old)
    d.page_state = {**(d.page_state or {}), "working": info}
    d.working_key = key
    session.flush()
    return status(d)


def _from_einvoice(f: m.StoredFile, info: dict) -> bytes | None:
    """The readable PDF of an XML e-invoice: read in the sandbox like every file from outside, laid out by Docs."""
    from . import einvoice, einvoice_pdf, sandbox
    try:
        got = sandbox.einvoice(storage.get(f.storage_key), f.filename)
    except Exception as exc:  # noqa: BLE001  the reader did not answer: no working version this time
        info |= {"state": "none", "reason": f"e-invoice not read: {type(exc).__name__}"[:200]}
        return None
    if "error" in got:
        info |= {"state": "none", "reason": str(got["error"].get("detail") or got["error"].get("code"))[:200]}
        return None
    r = got["result"]
    lang = einvoice_pdf.language_of(r)
    return einvoice_pdf.render(r, einvoice.check(r, lang)[0], lang)


def budget() -> float:
    return float(os.environ.get("DOCS_WORKING_SECONDS", "20") or 20)


def backfill(session, seconds: float | None = None) -> int:
    """Background job: working versions of documents that have none or an outdated one, newest first, for at most
    `seconds` (DOCS_WORKING_SECONDS, default 20 a minute: text recognition must not take the NAS from the others)."""
    end = time.monotonic() + (budget() if seconds is None else seconds)
    D = m.Document
    ids = list(session.scalars(select(D.id).where(D.deleted_at.is_(None), or_(D.working_key.is_(None), ~D.working_key.startswith(f"{VERSION}:"))).order_by(D.created_at.desc()).limit(200)))
    done = 0
    for doc_id in ids:
        if time.monotonic() > end:
            break
        d = session.get(D, doc_id)
        if d is None:
            continue
        try:
            build(session, d)
            session.commit()
        except Exception as exc:  # noqa: BLE001  one file does not stop the others; it is not tried again until it changes
            session.rollback()
            log.warning("working version of %s: %s", doc_id, exc)
            d = session.get(D, doc_id)
            if d is not None:
                d.page_state = {**(d.page_state or {}), "working": {"key": key_of(d), "state": "none", "reason": str(exc)[:200]}}
                d.working_key = key_of(d)
                session.commit()
        done += 1
    return done


def file_for(d: m.Document) -> m.StoredFile | None:
    """The file to view, download and send as the working version; None: not there yet (pending) or none."""
    from .filing import main_file
    st = status(d)
    if st.state == "ready":
        return stored_file(d)
    if st.state == "original":
        return main_file(d)
    return None


# --- commands -------------------------------------------------------------------------------------------------

class IdIn(BaseModel):
    id: str


@command("document.working", "The working version of a document: the PDF people view, download and send (pages turned as shown, "
         "a text layer on scanned pages, active content left out; the original stays unchanged). State ready, original "
         "(the original is it), pending or none; the file: GET /api/v1/documents/{id}/working.pdf",
         input=IdIn, output=WorkingOut, method="GET", path="/documents/{id}/working")
def working(ctx: Context, p: IdIn) -> WorkingOut:
    from .documents import _doc
    return status(_doc(ctx, p.id, deleted=None, write=False))


@command("document.working_make", "Make the working version of a document now instead of waiting for the background (text "
         "recognition: seconds per scanned page)", input=IdIn, output=WorkingOut, method="POST", path="/documents/{id}/working",
         kind="write")
def working_make(ctx: Context, p: IdIn) -> WorkingOut:
    from .documents import _doc
    d = _doc(ctx, p.id, deleted=False, write=True)
    out = build(ctx.session, d)
    ctx.session.commit()
    return out
