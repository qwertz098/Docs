"""Storing files as documents: the check before anything is created (sandbox, quarantine), the original files bit for
bit, text recognition and suggestions, and the shared-inbox recipient (routing.py)."""
import hashlib
import re
import uuid
from pathlib import PurePath

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from . import filecheck, fileencryption, search, storage
from . import models as m
from .auditlog import audit, audit_now
from .commands import CommandError, Context
from .config import settings
from .masterdata import suggest_for

KIND_MIME = {"pdf": "application/pdf", "png": "image/png", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
             "tiff": "image/tiff", "text": "text/plain", "zip": "application/zip"}


def _safe_name(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", PurePath(name or "document").name).strip() or "document"
    return name[:200]


def strip_jpeg_metadata(data: bytes) -> bytes:
    """Remove EXIF/XMP (APP1) and IPTC (APP13) segments of a JPEG without re-encoding the image."""
    if data[:2] != b"\xff\xd8":
        return data
    out, i = bytearray(b"\xff\xd8"), 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker == 0xDA:  # start of scan: the rest is image data
            break
        length = int.from_bytes(data[i + 2:i + 4], "big")
        if marker not in (0xE1, 0xED):
            out += data[i:i + 2 + length]
        i += 2 + length
    return bytes(out + data[i:])


def _store_file(session, doc: m.Document, data: bytes, filename: str, ctype: str, role: str, version: int,
                check: filecheck.CheckResult | None, actor: str | None = None) -> m.StoredFile:
    f = m.StoredFile(id=str(uuid.uuid4()), document_id=doc.id, role=role, version=version, filename=filename, content_type=ctype,
                     size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), storage_key="",
                     check_result=check.status if check else "internal", check_detail=check.as_dict() if check else None,
                     created_by=actor[:120] if actor else None)
    f.storage_key = f"v/{f.id}" if role != "derived" else f"r/{f.id}"
    f.sealed = fileencryption.put(session, f.storage_key, data)
    if not (role == "derived" and ctype == "image/webp"):  # a new version or copy: the working version is made again (working.py)
        doc.working_key = None
    session.add(f)
    return f


def check_out(status: str, reasons: list[str], quarantine_id: str | None = None) -> dict:
    """The `check` of an upload answer: clean | quarantined | rejected, the reasons and the quarantine entry."""
    out: dict = {"status": "quarantined" if status == filecheck.SUSPICIOUS else status, "reasons": list(reasons)}
    if quarantine_id:
        out["quarantine_id"] = quarantine_id
    return out


def check_file(session, data: bytes, filename: str, ctype: str, actor: str, source: str = "upload", space_id: str | None = None,
               meta: dict | None = None, rendered: bytes | None = None) -> tuple[filecheck.CheckResult, str]:
    """Check one file (sandbox, if set up). Rejected: an audit entry and 422. Suspicious: kept in the quarantine,
    an audit entry and 202. Both are recorded on their own (S17): the caller's transaction is not committed here.
    Both errors carry `check` ({status, reasons, quarantine_id}); `meta`: what an app meant the file for (app link).
    A web page held only for its possible script content is turned into a PDF by the renderer instead (render.py) and
    stored with it (`res.rendered`); `rendered`: such a PDF made before (a restore), used instead of the renderer."""
    if not data:
        raise CommandError("The file is empty.", 400, code="empty")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise CommandError(f"The file is larger than {settings.max_upload_mb} MB.", 413, code="too_large")
    from . import sandbox
    res = sandbox.check(data, filename, ctype)
    _render_web_page(res, data, filename, ctype, rendered)
    if res.status == filecheck.REJECTED:
        audit_now(session, actor, "reject", None, {"file": filename, "check": res.as_dict()})
        raise CommandError(f"„{filename}“ was not accepted: {' '.join(res.reasons)}", 422, code="rejected", reasons=list(res.reasons),
                           check=check_out(filecheck.REJECTED, res.reasons))
    if res.status == filecheck.SUSPICIOUS:
        sha = hashlib.sha256(data).hexdigest()
        held = session.scalars(select(m.Quarantine).where(m.Quarantine.sha256 == sha, m.Quarantine.status == "held",
                                                          m.Quarantine.space_id.is_(None) if space_id is None else m.Quarantine.space_id == space_id)).first()
        if held is not None and (held.meta or None) == (meta or None):  # the same file for the same space is held already (M1)
            raise CommandError(f"„{filename}“ was put into quarantine: {' '.join(res.reasons)}", 202, code="quarantined", quarantine_id=held.id,
                               reasons=list(res.reasons), check=check_out(filecheck.SUSPICIOUS, res.reasons, held.id))
        q = m.Quarantine(id=str(uuid.uuid4()), filename=filename, content_type=ctype, sha256=sha,
                         storage_key="", findings=res.as_dict(), size_bytes=len(data), source=source, actor=actor[:160], space_id=space_id,
                         meta=meta or None)
        q.storage_key = f"q/{q.id}"
        q.sealed = fileencryption.put(session, q.storage_key, data)
        audit_now(session, actor, "quarantine", None, {"file": filename, "check": res.as_dict(), "quarantine": q.id}, extra=[q])
        raise CommandError(f"„{filename}“ was put into quarantine: {' '.join(res.reasons)}", 202, code="quarantined", quarantine_id=q.id,
                           reasons=list(res.reasons), check=check_out(filecheck.SUSPICIOUS, res.reasons, q.id))
    return res, ("text/html" if res.rendered and res.rendered[2] == "html" else stored_type(res.kind, filename, ctype))


def _render_web_page(res: filecheck.CheckResult, data: bytes, filename: str, ctype: str, given: bytes | None,
                     released: bool = False) -> None:
    """A web page (HTML) with nothing against it but its possible script content – or a clean one – becomes a PDF made by
    the renderer (render.py); the result then counts as clean and carries the PDF. Without a renderer, or when it
    fails, nothing changes (a held web page goes to the quarantine as before). `released`: an administrator released
    it from the quarantine – it gets its PDF too, and its findings stay as they are."""
    from . import render
    if res.kind != "text" or not render.is_html(data, filename, ctype) or (given is None and not render.enabled()):
        return
    if not released and not (res.status == filecheck.CLEAN
                             or (res.status == filecheck.SUSPICIOUS and res.web_page and len(res.reasons) == 1)):
        return
    made = _make_copy(data, filename, "html", given)
    if made is None:
        return
    if released:
        res.findings.append("Web page rendered to a PDF.")
        res.rendered = (made[0], made[1], "html")
        return
    held = res.status == filecheck.SUSPICIOUS
    res.status, res.reasons = filecheck.CLEAN, []
    res.findings.append("Web page rendered to a PDF without JavaScript and without loading anything from outside; the page itself "
                        "is kept unchanged and only offered as a download." if held else "Web page rendered to a PDF.")
    res.rendered = (made[0], made[1], "html")


def _make_copy(data: bytes, filename: str, kind: str, given: bytes | None = None) -> tuple[bytes, filecheck.CheckResult] | None:
    """The renderer's PDF of a web page or an Office file (`given`: one made before), checked like a file from outside.
    None: no PDF, or its check found something (logged; the caller keeps today's behaviour)."""
    import logging
    from . import render, sandbox
    pdf = given if given is not None else render.to_pdf(data, filename, kind)
    if not pdf:
        return None
    check = sandbox.check(pdf, "rendered.pdf", "application/pdf")
    if check.status != filecheck.CLEAN:
        logging.getLogger("docs.render").warning("the PDF made of a %s file was not kept: %s", kind, " ".join(check.reasons)[:300])
        return None
    return pdf, check


def _keep_copy(session, doc: m.Document, f: m.StoredFile, data: bytes, ctype: str, res: filecheck.CheckResult, actor: str,
               given: bytes | None = None) -> m.StoredFile | None:
    """The machine-made PDF of a web page or an Office file next to its original `f` (role derived, `derived: rendered`):
    from the check (a web page) or made now (an Office file, when a renderer is set up or `given`). None: no copy."""
    from . import officetext, render
    if res.rendered is not None:
        pdf, check, kind = res.rendered
    else:
        kind = render.OFFICE_KIND.get(PurePath(f.filename.lower()).suffix.lstrip("."))
        if kind is None or res.kind not in ("zip", "office", "ole", "rtf") or (given is None and not render.enabled()):
            return None
        made = _make_copy(data, f.filename, kind, given)
        if made is None:
            return None
        pdf, check = made
    from datetime import datetime, timezone
    ext = PurePath(f.filename.lower()).suffix.lstrip(".")
    check.findings.append(f"Machine-made PDF of {f.filename} (SHA-256 {f.sha256[:12]}…), made by the renderer; the original is unchanged.")
    copy = _store_file(session, doc, pdf, f"{PurePath(f.filename).stem}.pdf"[:255], "application/pdf", "derived", f.version, check, actor)
    copy.check_detail = {**(copy.check_detail or {}), "derived": "rendered", "machine_made": True, "from_file": f.id, "from_sha256": f.sha256,
                         "from_kind": kind, "text_from_copy": kind == "html" or ext not in officetext.EXTENSIONS,
                         "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": actor}
    from . import sandbox
    try:
        copy.pages = int(sandbox.codes(pdf, "application/pdf", 0)["count"]) or None
    except (ValueError, ImportError, KeyError, TypeError):
        copy.pages = None
    return copy


def _stored(session, doc: m.Document, f: m.StoredFile, data: bytes, ctype: str, res: filecheck.CheckResult, actor: str,
            given: bytes | None = None) -> tuple[bytes, str, str]:
    """After a new main file `f`: its machine-made PDF (a web page, an Office file) and the preview. Returns what text,
    suggestions and codes are read from: the PDF of a web page (or of an Office file Docs cannot read itself), else the
    original."""
    from . import sandbox
    copy = _keep_copy(session, doc, f, data, ctype, res, actor, given)
    shown = (storage.get(copy.storage_key), "application/pdf") if copy is not None else (data, ctype)
    thumb = sandbox.thumbnail(*shown)
    if thumb:
        _store_file(session, doc, thumb, "thumbnail.webp", "image/webp", "derived", f.version, None)
    if copy is not None and (copy.check_detail or {}).get("text_from_copy"):
        return shown[0], copy.filename, "application/pdf"
    return data, f.filename, ctype


def stored_type(kind: str, filename: str, declared: str | None) -> str:
    """The media type a file is stored with: from its content (a sender's or browser's claim does not count), a mail
    as a mail (an .eml is text, an .msg a compound file)."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if kind == "text" and ext == "eml":
        return "message/rfc822"
    if kind == "ole" and ext == "msg":
        return "application/vnd.ms-outlook"
    return KIND_MIME.get(kind, declared or "application/octet-stream")


MAIL_FIELDS = ("mail_from", "mail_to", "mail_cc", "mail_date", "mail_subject", "mail_attachments")


def process_text(session, doc: m.Document, data: bytes, filename: str, ctype: str) -> list[str]:
    from . import pages, reading, sandbox
    r = sandbox.read(data, filename, ctype, lang=reading.hint_for(session), rotation=pages.rotation(doc))
    doc.text, doc.text_source = (r["text"] or None), r["source"]
    if r.get("fields") is not None or any(k in (doc.fields or {}) for k in MAIL_FIELDS):  # a mail's headers (mailtext.py)
        doc.fields = {**{k: v for k, v in (doc.fields or {}).items() if k not in MAIL_FIELDS}, **(r.get("fields") or {})}
    if r.get("locked"):  # the original needs a password (pdflock.py); the mark stays when its unlocked copy is read
        doc.fields = {**(doc.fields or {}), "_locked": True}
    elif "_locked" in (doc.fields or {}) and unlocked_file(doc) is None:
        doc.fields = {k: v for k, v in (doc.fields or {}).items() if k != "_locked"}
    if r.get("form_fields") or "_form" in (doc.fields or {}):  # a PDF form: the document page offers filling it in (pdfforms.py)
        doc.fields = {**{k: v for k, v in (doc.fields or {}).items() if k != "_form"}, **({"_form": int(r["form_fields"])} if r.get("form_fields") else {})}
    pages.after_reading(doc, r)  # the angles pages were read at, rotations the orientation detection proposes
    from . import einvoice_docs, paper, receipts
    note = einvoice_docs.recognise(session, doc, data, filename)  # an e-invoice: its data (and a pure XML one its readable text)
    if note:
        r.setdefault("notes", []).append(note)
    codes = paper.first_page_codes(data, ctype)  # QR codes of the first page: an ASN label, a receipt's TSE code
    receipts.recognise(session, doc, data, ctype, codes)  # the TSE code of a receipt (read locally, never fetched)
    doc.suggestions = {**suggest_for(session, doc.text or "", doc.space_id, einvoice_docs.of(doc), receipts.of(doc)), **_kept(doc)}
    after_text(session, doc)
    subject = (r.get("fields") or {}).get("mail_subject")
    if subject and "title" not in doc.suggestions:  # a mail is called by its subject
        doc.suggestions["title"] = {"value": str(subject)[:300], "source": "rules", "check": "found"}
    from . import bankfiles
    bankfiles.recognise(session, doc, data, filename)  # statements and payment files: type and fields from the file itself
    note = paper.take_asn_from_codes(session, doc, codes)  # the label's QR code first (surer than its text)
    if note is None:
        note = paper.take_asn_from_text(session, doc)
    if note:
        r.setdefault("notes", []).append(note)
    if r.get("pages"):
        for f in doc.files:
            if f.role == "main" and f.pages is None and not (f.content_type == "text/html" and rendered_file(doc) is not None):
                f.pages = r["pages"]
    return r.get("notes", [])


def _kept(doc: m.Document) -> dict:
    """Suggestion entries that new suggestions do not replace: where a shared-inbox document came from (routing.py),
    which values were given with the file (given.py) and the proposals for custom fields (aifields.py)."""
    return {k: v for k, v in (doc.suggestions or {}).items() if k in ("_recipient", "_given", "_custom")}


def after_text(session, doc: m.Document, ai: bool = True) -> None:
    """Once a document's text is (re)read: deadlines by rules (deadlines.py) and, unless `ai` is off (imports of old
    documents: no model request per document), the model's proposals for the custom fields that allow it (aifields.py)."""
    from . import aifields, deadlines
    deadlines.refresh(session, doc)
    if ai:
        aifields.recognise(session, doc)


def resuggest(session, doc: m.Document) -> None:
    """Suggestions renewed from the stored text for the document's space as it is now (its tags, names, types and what
    it learned), e.g. after a move; no new reading. What came from the file itself stays: the ASN of a label, a mail's
    subject as title, where a shared-inbox document came from; a bank file keeps only what bankfiles.recognise left."""
    from . import einvoice_docs, receipts
    old = doc.suggestions or {}
    new = {**suggest_for(session, doc.text or "", doc.space_id, einvoice_docs.of(doc), receipts.of(doc)), **_kept(doc)}
    for k in ("asn", "title", "_notes"):
        if k in old and k not in new:
            new[k] = old[k]
    if (doc.fields or {}).get("bank_format"):
        new = {k: v for k, v in new.items() if k in ("tags", "title", "_recipient", "_notes", "asn", "_given")}
    doc.suggestions = new


def add_document(session, data: bytes, filename: str, content_type: str | None, actor: str, source: str = "upload",
                 title: str | None = None, sources: list[tuple[str, str, bytes]] | None = None,
                 keep_metadata: bool | None = None, space_id: str | None = None, text: str | None = None,
                 text_source: str = "external", quiet: bool = False, doc_id: str | None = None,
                 precheck: tuple[filecheck.CheckResult, str] | None = None, route: bool | str = False,
                 recipient: dict | None = None, owner_app: str = "docs", external_ref: dict | None = None,
                 rendered: bytes | None = None) -> m.Document:
    """Store a new document. Imports pass the text they already have (no second recognition), quiet=True (no
    workflows for old documents) and, for a restore, the original document id. `route`: a document of the shared
    inbox; the recipient on the letter decides its space when that is sure (routing.py); "hold": it stays in the
    shared inbox with the letter's candidates only. `recipient`: a decision made before (mail-in markers).
    `owner_app`/`external_ref`: a document another app owns (app link): filed at once, workflows leave it alone, a
    duplicate is the same file for the same reference (409 `duplicate` with the document id). A web page or an Office
    file gets a machine-made PDF next to it when a renderer is set up (render.py); `rendered`: that PDF from a backup set."""
    filename = _safe_name(filename)
    if space_id is None:
        from . import auth
        space_id = auth.personal_space(session, auth.seed(session)).id
    keep = settings.keep_capture_metadata if keep_metadata is None else keep_metadata
    # Every file is checked before anything is created (S17): a refused camera image leaves no half document behind.
    meta = {"owner_app": owner_app, "external_ref": external_ref, "title": title} if owner_app != "docs" else None
    res, ctype = precheck or check_file(session, data, filename, content_type or "", actor, source, space_id, meta=meta, rendered=rendered)
    if precheck and res.rendered is None and res.status == filecheck.SUSPICIOUS:  # released from the quarantine: a web page still becomes a PDF
        _render_web_page(res, data, filename, content_type or "", rendered, released=True)
        ctype = "text/html" if res.rendered else ctype
    checked = []
    for name, sctype, sdata in sources or []:
        name = _safe_name(name)
        if not keep and sctype == "image/jpeg":
            sdata = strip_jpeg_metadata(sdata)
        sres, sctype2 = check_file(session, sdata, name, sctype, actor, source, space_id)
        checked.append((name, sctype2, sdata, sres))
    sha = hashlib.sha256(data).hexdigest()
    ext = external_ref or {}
    _serialise(session, "dup", sha, owner_app, *((ext.get("kind"), ext.get("id")) if owner_app != "docs" else (space_id,)))
    dup = duplicate_of(session, sha, owner_app, ext, space_id)
    if dup:
        raise CommandError(f"„{filename}“ is already stored (document {dup}).", 409, code="duplicate", document_id=dup)
    if doc_id and session.get(m.Document, doc_id) is not None:
        doc_id = None
    doc = m.Document(id=doc_id or str(uuid.uuid4()), space_id=space_id, title=(title or PurePath(filename).stem)[:300], source=source, created_by=actor, fields={}, suggestions={},
                     owner_app=owner_app, ext_app=ext.get("app"), ext_kind=ext.get("kind"), ext_id=ext.get("id"),
                     status="filed" if owner_app != "docs" else "inbox")
    session.add(doc)
    session.flush()
    main = _store_file(session, doc, data, filename, ctype, "main", 1, res, actor)
    for name, sctype2, sdata, sres in checked:
        _store_file(session, doc, sdata, name, sctype2, "source", 1, sres, actor)
    session.flush()
    read = _stored(session, doc, main, data, ctype, res, actor, rendered)
    session.flush()
    session.refresh(doc)
    if text is None:
        notes = process_text(session, doc, *read)
        from . import pdflock
        pdflock.try_known(session, doc, actor, data)  # a locked PDF: the remembered passwords of its space (never an app's document)
    else:
        doc.text, doc.text_source, notes = (text or None), text_source, []
        doc.suggestions = suggest_for(session, doc.text or "", space_id)
        session.flush()
        after_text(session, doc, ai=not quiet)
    if route or recipient:
        from . import routing
        rec = recipient or routing.decide(session, doc.text or "")
        if route == "hold":
            rec = {**rec, "sure": False, "held": True}
        if rec.get("sure") and rec.get("space_id"):
            doc.space_id = rec["space_id"]
            from . import einvoice_docs, receipts
            doc.suggestions = suggest_for(session, doc.text or "", doc.space_id, einvoice_docs.of(doc), receipts.of(doc))
        doc.suggestions = {**(doc.suggestions or {}), "_recipient": rec}
        session.flush()
    sug = doc.suggestions or {}
    if title is None and "title" in sug:
        doc.title = str(sug["title"]["value"])[:300]
    audit(session, actor, "create", doc.id, {"file": filename, "sha256": sha, "source": source, "sources": len(sources or []),
                                            "keep_metadata": keep, "notes": notes,
                                            **({"owner_app": owner_app} if owner_app != "docs" else {}),
                                            **({"recipient": (doc.suggestions or {})["_recipient"].get("name"),
                                                "routed": doc.space_id != space_id} if "_recipient" in (doc.suggestions or {}) else {})})
    search.index(session, doc)
    from . import duplicates, semantic
    duplicates.refresh(session, doc)  # "looks like …": a second scan of the same letter
    note = semantic.index_document(session, doc)
    if note:
        doc.fields = {**(doc.fields or {}), "_index_note": note}
    from . import workflows
    if not quiet:
        workflows.fire(Context(session, actor, "ui"), "added", doc)
    return doc


def _serialise(session, *scope) -> None:
    """Writers of the same scope one after the other until commit (check-then-insert, review 6a): PostgreSQL takes a
    transaction lock on the scope's hash, SQLite the database's write lock (it has no finer one)."""
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        key = int.from_bytes(hashlib.sha256("\x1f".join(str(x) for x in scope).encode()).digest()[:8], "big", signed=True)
        session.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": key})
    elif dialect == "sqlite":
        session.execute(text("UPDATE audit_log SET id = id WHERE 0"))


def duplicate_of(session, sha: str, owner_app: str, ext: dict, space_id: str | None, doc_id: str | None = None) -> str | None:
    """The document that already holds this file (main file, any version): Docs' own documents within the space; an
    app's documents within the same reference (and always the document itself, `doc_id`)."""
    q = select(m.StoredFile.document_id).join(m.Document).where(m.StoredFile.sha256 == sha, m.StoredFile.role.in_(("main", "original")),
                                                                  m.Document.deleted_at.is_(None))
    if doc_id is not None:
        own = session.execute(q.where(m.Document.id == doc_id)).first()
        if own:
            return own[0]
    if owner_app == "docs":
        q = q.where(m.Document.owner_app == "docs", m.Document.space_id == space_id)
    else:
        q = q.where(m.Document.owner_app == owner_app)
        for col, key in ((m.Document.ext_kind, "kind"), (m.Document.ext_id, "id")):
            q = q.where(col == ext[key]) if ext.get(key) else q.where(col.is_(None))
    row = session.execute(q).first()
    return row[0] if row else None


def add_version(session, doc: m.Document, data: bytes, filename: str, content_type: str | None, actor: str,
                precheck: tuple[filecheck.CheckResult, str] | None = None) -> m.StoredFile:
    """A new main file at the end of the document's version chain (document.add_version): the same checks as a new
    document (sandbox, quarantine); the older versions stay as they are (never re-encoded). Text, suggestions, preview
    and the search index follow the new version, as for an upload: a mail gets its headers, a password-protected PDF
    its mark (the unlocked copy of an older version is removed)."""
    filename = _safe_name(filename)
    ext = {"kind": doc.ext_kind, "id": doc.ext_id} if doc.owner_app != "docs" else {}
    meta = {"owner_app": doc.owner_app, "external_ref": {"app": doc.ext_app, **ext} if ext.get("kind") else None, "document_id": doc.id}
    res, ctype = precheck or check_file(session, data, filename, content_type or "", actor, "api", doc.space_id, meta=meta)
    if precheck and res.rendered is None and res.status == filecheck.SUSPICIOUS:  # released from the quarantine: a web page still becomes a PDF
        _render_web_page(res, data, filename, content_type or "", None, released=True)
        ctype = "text/html" if res.rendered else ctype
    sha = hashlib.sha256(data).hexdigest()
    # one new version of a document at a time (two at once took the same number, review 6a); the same file for the same
    # reference too (a retried upload running in parallel)
    _serialise(session, "version", doc.id)
    _serialise(session, "dup", sha, doc.owner_app, *((doc.ext_kind, doc.ext_id) if doc.owner_app != "docs" else (doc.space_id,)))
    dup = duplicate_of(session, sha, doc.owner_app, ext, doc.space_id, doc_id=doc.id)
    if dup:
        raise CommandError(f"„{filename}“ is already stored (document {dup}).", 409, code="duplicate", document_id=dup)
    stored = session.scalar(select(func.max(m.StoredFile.version)).where(m.StoredFile.document_id == doc.id, m.StoredFile.role == "main"))
    version = max([stored or 0, *(f.version for f in doc.files if f.role == "main")]) + 1
    f = _store_file(session, doc, data, filename, ctype, "main", version, res, actor)
    try:
        with session.begin_nested():  # the unique index behind the lock (db.UNIQUE_INDEXES): a clean answer, never a 500
            session.flush()
    except IntegrityError:
        storage.remove(f.storage_key)
        raise CommandError("Another version of this document was stored at the same moment; send yours again.", 409,
                           code="version_conflict") from None
    # Derived files belong to the version they were made from: the preview and the unlocked copy of a password-protected
    # PDF (pdflock.py) go; a preview of the new version is made, a new locked PDF is tried with the remembered passwords
    # (pdflock.try_known) or waits for its password like an upload.
    # The machine-made PDF of a web page or an Office file goes too; the new version gets its own (render.py).
    for old in [x for x in doc.files if x.role == "derived"]:
        storage.remove(old.storage_key)
        session.delete(old)
    # So do the page state (pages.py: rotation per page, proposed turns, the angles pages were read at – they were of the
    # older version's pages) and the text signature of the possible duplicates: both are made again from the new version.
    doc.page_state = None
    session.flush()
    session.refresh(doc)
    read = _stored(session, doc, f, data, ctype, res, actor)
    session.flush()
    session.refresh(doc)
    notes = process_text(session, doc, *read)
    from . import pdflock
    pdflock.try_known(session, doc, actor, data)  # a locked new version: the document's remembered password, then its space's
    audit(session, actor, "add_version", doc.id, {"file": filename, "sha256": sha, "version": version, "notes": notes})
    search.index(session, doc)
    from . import duplicates, semantic
    semantic.index_document(session, doc)
    duplicates.refresh(session, doc)  # a new signature from the new text, the hints looked for again
    return f


def store_released(session, data: bytes, q: m.Quarantine, actor: str, space_id: str) -> m.Document:
    """A file an administrator released from the quarantine: stored as it is, with the findings and a note."""
    f = q.findings or {}
    res = filecheck.CheckResult(status=filecheck.SUSPICIOUS, kind=f.get("kind") or "unknown", findings=list(f.get("findings") or []),
                                reasons=list(f.get("reasons") or []), scanner=f.get("scanner"))
    res.findings.append(f"Released from the quarantine by {actor}.")
    pre = (res, stored_type(res.kind, q.filename, q.content_type))
    meta = q.meta or {}
    target = session.get(m.Document, meta["document_id"]) if meta.get("document_id") else None
    if target is not None:  # a new version an app sent (app link)
        add_version(session, target, data, q.filename, q.content_type, actor, precheck=pre)
        target.note = ((target.note or "") + f"\nA version released from the quarantine by {actor}: {' '.join(res.reasons)}").strip()
        return target
    d = add_document(session, data, q.filename, q.content_type, actor, source=q.source or "upload", space_id=space_id,
                     precheck=pre, owner_app=meta.get("owner_app") or "docs", external_ref=meta.get("external_ref"),
                     title=meta.get("title"))
    d.note = ((d.note or "") + f"\nReleased from the quarantine by {actor}: {' '.join(res.reasons)}").strip()
    return d


def main_file(doc: m.Document) -> m.StoredFile:
    mains = [f for f in doc.files if f.role == "main"]
    if not mains:
        raise CommandError("The document has no file.", 404)
    return max(mains, key=lambda f: f.version)


def thumb_file(doc: m.Document) -> m.StoredFile | None:
    return next((f for f in doc.files if f.role == "derived" and f.content_type == "image/webp"), None)


def unlocked_file(doc: m.Document) -> m.StoredFile | None:
    """The machine-made copy of a password-protected PDF without the protection (pdflock.py), if a person made one."""
    return next((f for f in doc.files if f.role == "derived" and (f.check_detail or {}).get("derived") == "unlocked"), None)


def rendered_file(doc: m.Document) -> m.StoredFile | None:
    """The machine-made PDF of a web page or an Office file (render.py), if the renderer made one."""
    return next((f for f in doc.files if f.role == "derived" and (f.check_detail or {}).get("derived") == "rendered"), None)


KEPT_COPIES = ("unlocked", "rendered")


def preview(f: m.StoredFile) -> bool:
    """A preview picture (made again whenever needed); not a kept copy and not the working version (working.py)."""
    return f.role == "derived" and not kept_copy(f) and (f.check_detail or {}).get("derived") != "working"


def kept_copy(f: m.StoredFile) -> bool:
    """A machine-made file kept for good next to its original (listed, backed up, checked by the integrity run): the
    unlocked copy of a password-protected PDF or the PDF of a web page or an Office file. Previews are made again."""
    return f.role == "derived" and (f.check_detail or {}).get("derived") in KEPT_COPIES


def view_file(doc: m.Document) -> m.StoredFile:
    """The file pages and pictures are shown from: the unlocked copy of a password-protected PDF, the PDF of a web page
    or an Office file, else the original."""
    return unlocked_file(doc) or rendered_file(doc) or main_file(doc)


def read_file(doc: m.Document) -> m.StoredFile:
    """The file text is read from: as view_file, but an Office file Docs reads itself (docx, xlsx, …) keeps its own text."""
    r = rendered_file(doc)
    return unlocked_file(doc) or (r if r is not None and (r.check_detail or {}).get("text_from_copy") else None) or main_file(doc)


def restore_rendered(session, doc: m.Document, pdf: bytes, info: dict, actor: str) -> m.StoredFile | None:
    """A backup set's machine-made PDF of a web page or an Office file (importer, restore): kept as it was, after the same
    check, when it belongs to the document's current original (`from_sha256`) and the document has none yet."""
    if rendered_file(doc) is not None:
        return None
    f = main_file(doc)
    if info.get("from_sha256") and info["from_sha256"] != f.sha256:
        return None
    res = filecheck.CheckResult(kind="text" if f.content_type == "text/html" else "zip")
    kind = info.get("from_kind") or ("html" if f.content_type == "text/html" else None)
    made = _make_copy(b"", f.filename, kind, pdf) if kind else None
    if made is None or kind is None:
        return None
    res.rendered = (made[0], made[1], kind)
    copy = _keep_copy(session, doc, f, b"", f.content_type, res, actor)
    if copy is not None:
        detail = copy.check_detail or {}
        copy.check_detail = {**detail, "at": info.get("at") or detail.get("at"),
                             "by": info.get("by") or actor, "restored": True}
        for old in [x for x in doc.files if preview(x)]:
            storage.remove(old.storage_key)
            session.delete(old)
        from . import sandbox
        if thumb := sandbox.thumbnail(pdf, "application/pdf"):
            _store_file(session, doc, thumb, "thumbnail.webp", "image/webp", "derived", f.version, None)
        session.flush()
        session.refresh(doc)
    return copy


def copy_info(f: m.StoredFile) -> dict:
    """What a backup set keeps about a machine-made file kept for good (docs.json `files[].derived`)."""
    c = f.check_detail or {}
    if c.get("derived") == "rendered":
        return {"how": "rendered", "machine_made": True, "from_file": c.get("from_file"), "from_sha256": c.get("from_sha256"),
                "from_kind": c.get("from_kind"), "text_from_copy": bool(c.get("text_from_copy")), "at": c.get("at"), "by": c.get("by")}
    from . import pdflock
    return pdflock.copy_info(f)
