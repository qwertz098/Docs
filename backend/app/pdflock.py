"""Password-protected PDFs (from the Paperless comparison, owner 2026-12-13: „und alles Offene dann auch noch umsetzen.";
keeping the copy and remembering passwords: „Gesperrte PDFs. Passwort mit ablegen und oder entsperren").

A PDF that does not open without a password (payslips, bank statements, some invoices) is stored as it came and marked
(`_locked` in the document's fields, reading.py). A person enters the password (`document.unlock`): Docs makes a copy
without the protection – a derived, machine-made file next to the original (`derived: unlocked`), never a replacement –
checks it like a file from outside, and reads text, pictures and payment codes from it from then on. The original stays
bit for bit and remains the source of truth.

**The copy is kept for good**: it is in every backup set (`documents[].files`, role `derived`, next to its original) and
comes back with a restore, so no password is needed after one; the integrity run reads it like an original.

**Remembering the password** is optional per unlock (`remember`, off by default): for this document only, or as a known
password of the document's space (`remember_for: space`, e.g. the bank that always uses the same password). It is
stored only encrypted with the installation's key (Fernet, `DOCS_SECRET_KEY` or `<data>/secret.key`, like mailbox
passwords) in `pdf_password`, and is write-only: no answer, history entry, log line or address ever holds it; the app
only shows that a password is remembered (name, created, last used, documents opened) and can forget it. Remembered
passwords are tried on new locked PDFs of the space and on new versions (`try_known`, in the sandbox when one is set
up): only the stored ones, at most MAX_TRIES of them (the document's own first, then the most recently used) – nothing
is guessed. A stored password that does not open the PDF, or that cannot be decrypted (a restore with another key), is
skipped silently and logged by its id only. Backups carry the encrypted values (useless without the key); the unlocked
copies make them unnecessary for documents already opened.

**A newly remembered password of a space** (owner 2026-12-13, asked whether it should also open the PDFs stored
before: „2 ja“) is also tried once on the space's documents that are still locked (`try_stored`): that one password,
once per document, in chunks of STORED_CHUNK – the first chunk right away (the answer of document.unlock says how many
it opened), the rest by the job every minute – with the same rules as for new PDFs (sandbox, wrong ones skipped and
logged by id, an app's document never). The list of remembered passwords shows how many stored documents it opened and
whether it is still at it.

Only people enter, remember, list and forget passwords; agents (MCP, agent tokens) and apps' service tokens are refused
(they could try passwords one after the other) but profit from the automatic unlocking. Wrong attempts at
`document.unlock` slow down like failed sign-ins, per document and per address.

A document another app owns (app link) is read only in Docs: the copy would be a new file on it, so unlocking is
refused with 409 `app_owned` like any other change (the app sends an unprotected version with document.add_version)
and remembered passwords are never tried on it; whoever may not read it gets 404. A new version removes the copy of the
older one (filing.add_version) and the remembered passwords are tried on it.

The copy notes whether the PDF's permissions allow taking pages out (`pages_copyable`: the owner password, or the
permission to change or assemble it); only then may split and merge copy its pages (pages.py).
"""
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import PurePath
from typing import Literal

from pydantic import SecretStr
from sqlalchemy import or_, select

from . import filecheck, search, storage
from . import models as m
from . import schemas as s
from .auditlog import audit, audit_now
from .commands import CommandError, Context, command

log = logging.getLogger("docs.pdflock")
MAX_TRIES = 10  # remembered passwords tried on one new locked PDF; nothing is guessed
MAX_KNOWN = 20  # known passwords per space
STORED_CHUNK = 20  # stored locked documents a newly remembered space password is tried on per run (one try each)


class UnlockIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    password: SecretStr = s.Field(description="The PDF's password (user or owner password); never shown again")
    remember: bool = s.Field(False, description="Remember the password, stored encrypted and never shown again: for this document, "
                                                "or as a known password of the space (remember_for)")
    remember_for: Literal["document", "space"] = s.Field("document", description="document: only for this document (its new versions); "
                                                         "space: also tried on new locked PDFs of this space")
    label: str | None = s.Field(None, max_length=120, description="Name of the remembered password, e.g. 'Bank statements' (default: "
                                                                  "the document's title); never the password itself")


class PdfPasswordOut(s.PdfPasswordRef):
    document_id: str | None = s.Field(None, description="scope document: the document (shown only to who may read it)")
    document_title: str | None = None
    created_at: datetime
    created_by: str
    last_used_at: datetime | None = None
    opened_count: int = s.Field(0, description="Documents it opened")
    usable: bool = s.Field(True, description="False: this installation's key does not decrypt it (a restore on another machine); "
                                             "it is skipped and can be forgotten")
    stored_opened: int = s.Field(0, description="A known password of the space: stored locked documents it opened when it was remembered")
    stored_pending: bool = s.Field(False, description="Still being tried on the space's stored locked documents")


class StoredTry(s.BaseModel):
    opened: int = s.Field(description="Stored locked documents of the space the newly remembered password opened so far")
    pending: bool = s.Field(description="More stored documents are still being tried (in the background, every minute)")


class UnlockOut(s.DocumentDetail):
    stored: StoredTry | None = s.Field(None, description="remember_for space: the new known password tried on the space's documents "
                                                         "stored still locked (the first ones right away, the rest in the background)")


class PdfPasswordList(s.BaseModel):
    items: list[PdfPasswordOut]


class SpacePasswordsIn(s.BaseModel):
    id: str = s.Field(description="Space id")


class PdfPasswordIdIn(s.BaseModel):
    id: str = s.Field(description="Id of the remembered password")


# --- the stored passwords -------------------------------------------------------------------------------------------

def _encrypt(password: str) -> str:
    from .mail import _fernet
    return _fernet().encrypt(password.encode()).decode()


def _decrypt(row: m.PdfPassword) -> str | None:
    """The password, or None when this installation's key does not open it (a restore on another machine)."""
    from cryptography.fernet import InvalidToken
    from .mail import _fernet
    try:
        return _fernet().decrypt((row.secret_enc or "").encode()).decode()
    except (InvalidToken, ValueError):
        log.warning("remembered PDF password %s cannot be decrypted (another secret key); skipped", row.id)
        return None


def _remember(session, d: m.Document, password: str, scope: str, label: str | None, actor: str) -> m.PdfPassword:
    """Store the password encrypted: one per document, or a known password of the document's space (the same password
    twice is kept once)."""
    label = (label or "").strip()[:120] or d.title[:120]
    if label == password:
        raise CommandError("The name must not be the password.", 400, code="label_is_password")
    row: m.PdfPassword | None
    if scope == "document":
        row = session.scalars(select(m.PdfPassword).where(m.PdfPassword.document_id == d.id)).first()
        if row is None:
            row = m.PdfPassword(document_id=d.id, label=label, secret_enc="", created_by=actor[:160], opened_count=0)
            session.add(row)
        row.secret_enc, row.label = _encrypt(password), label
    else:
        known = list(session.scalars(select(m.PdfPassword).where(m.PdfPassword.space_id == d.space_id, m.PdfPassword.document_id.is_(None))))
        row = next((r for r in known if _decrypt(r) == password), None)
        if row is None:
            if len(known) >= MAX_KNOWN:
                raise CommandError(f"A space keeps at most {MAX_KNOWN} known passwords; forget one in the space's settings first.", 409,
                                   code="too_many_passwords")
            row = m.PdfPassword(space_id=d.space_id, label=label, secret_enc=_encrypt(password), created_by=actor[:160], opened_count=0)
            session.add(row)
        else:
            row.label = label
        # tried once on the documents stored still locked (try_stored); remembered again: tried again from the start
        row.stored_state, row.stored_cursor, row.stored_opened = "pending", None, row.stored_opened or 0
    row.last_used_at, row.opened_count = datetime.now(timezone.utc), (row.opened_count or 0) + 1
    session.flush()
    return row


def _aware(v: datetime | None) -> datetime:
    v = v or datetime(1970, 1, 1, tzinfo=timezone.utc)
    return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


def _candidates(session, d: m.Document) -> list[m.PdfPassword]:
    """The remembered passwords to try on a document: its own first, then the known ones of its space, most recently
    used first."""
    own = list(session.scalars(select(m.PdfPassword).where(m.PdfPassword.document_id == d.id)))
    known = sorted(session.scalars(select(m.PdfPassword).where(m.PdfPassword.space_id == d.space_id, m.PdfPassword.document_id.is_(None))),
                   key=lambda r: (_aware(r.last_used_at or r.created_at), _aware(r.created_at)), reverse=True)
    return (own + known)[:MAX_TRIES]


def ref_of(session, d: m.Document) -> s.PdfPasswordRef | None:
    """What DocumentDetail shows: the remembered password that belongs to or opened this document (never its value)."""
    if session is None or "_locked" not in (d.fields or {}):
        return None
    from .filing import unlocked_file
    row = session.scalars(select(m.PdfPassword).where(m.PdfPassword.document_id == d.id)).first()
    if row is None:
        u = unlocked_file(d)
        with_id = (u.check_detail or {}).get("opened_with") if u is not None else None
        row = session.get(m.PdfPassword, with_id) if with_id else None
    if row is None:
        return None
    return s.PdfPasswordRef(id=row.id, scope="document" if row.document_id else "space", label=row.label)


# --- the copy -------------------------------------------------------------------------------------------------------

def _keep_copy(session, d: m.Document, f: m.StoredFile, pdf: bytes, copyable: bool, actor: str, via: str,
               opened_with: str | None = None, auto: bool = False) -> m.StoredFile | None:
    """Check the unlocked PDF like a file from outside and keep it as the document's machine-made copy; text, pictures
    and payment codes are read from it. None: the check found something (recorded in the history; nothing kept)."""
    from . import filing, sandbox
    check = sandbox.check(pdf, "unlocked.pdf", "application/pdf")
    if check.status != filecheck.CLEAN:  # what the protection hid is checked like any file from outside
        audit_now(session, actor, "unlock_refused", d.id, {"check": check.as_dict(), **({"auto": True} if auto else {})})
        return None
    check.findings.append(f"Machine-made copy without the password protection of {f.filename} (SHA-256 {f.sha256[:12]}…); the original is unchanged.")
    copy = filing._store_file(session, d, pdf, f"{PurePath(f.filename).stem} (unlocked).pdf"[:255], "application/pdf", "derived", f.version, check)
    copy.check_detail = {**(copy.check_detail or {}), "derived": "unlocked", "machine_made": True, "from_file": f.id, "pages_copyable": copyable,
                         "from_sha256": f.sha256, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": actor,
                         **({"opened_with": opened_with} if opened_with else {})}
    if filing.thumb_file(d) is None and (thumb := sandbox.thumbnail(pdf, "application/pdf")):
        filing._store_file(session, d, thumb, "thumbnail.webp", "image/webp", "derived", f.version, None)
    session.flush()
    session.refresh(d)
    notes = filing.process_text(session, d, pdf, copy.filename, "application/pdf")
    audit(session, actor, "unlock", d.id, {"copy": copy.id, "sha256": hashlib.sha256(pdf).hexdigest(), "original": f.sha256,
                                           "notes": notes, "via": via, **({"auto": True} if auto else {}),
                                           **({"password": opened_with} if opened_with else {})})
    return copy


def try_known(session, d: m.Document, actor: str, data: bytes | None = None) -> bool:
    """A new locked PDF or a new version (filing.py): try the remembered passwords of the document and its space (at most
    MAX_TRIES, in the sandbox when one is set up). True: one opened it and the copy is kept. Wrong ones are skipped
    silently and logged by their id only; an app's document (app link) is left alone."""
    from . import filing, sandbox
    if d.owner_app != "docs" or not (d.fields or {}).get("_locked") or filing.unlocked_file(d) is not None:
        return False
    f = filing.main_file(d)
    if f.content_type != "application/pdf":
        return False
    rows = _candidates(session, d)
    if not rows:
        return False
    original = data if data is not None else storage.get(f.storage_key)
    for row in rows:
        password = _decrypt(row)
        if password is None:
            continue
        try:
            pdf, copyable = sandbox.unlock_pdf(original, password)
        except sandbox.WrongPassword:
            log.info("remembered PDF password %s does not open document %s; skipped", row.id, d.id)
            continue
        except sandbox.SandboxDown:  # says nothing about this password: the next one is tried (fable review 6b, 5)
            log.info("the sandbox did not answer for document %s and remembered password %s", d.id, row.id)
            continue
        except ValueError as exc:  # the type only: nothing of an error text that might echo the password reaches the log
            log.info("document %s cannot be opened with a remembered password (%s)", d.id, type(exc).__name__)
            return False
        finally:
            del password
        if _keep_copy(session, d, f, pdf, copyable, actor, "auto", opened_with=row.id, auto=True) is None:
            return False
        row.last_used_at, row.opened_count = datetime.now(timezone.utc), (row.opened_count or 0) + 1
        session.flush()
        return True
    return False


def try_stored(session, row: m.PdfPassword, limit: int | None = None) -> int:
    """One chunk for a newly remembered known password of a space: try it (only it, once each) on the space's documents
    stored still locked, in the order of their ids from where the last chunk stopped; at most `limit` tries. Documents
    of another app (app link), in the trash, already opened or not PDFs are passed over. Returns how many it opened;
    `stored_state` becomes done when the space has no more."""
    from . import duplicates, filing, sandbox, semantic
    if row.stored_state != "pending" or not row.space_id:
        return 0
    password = _decrypt(row)
    if password is None:
        row.stored_state = "done"
        return 0
    limit = limit or STORED_CHUNK
    opened = tried = 0
    try:
        while tried < limit:
            q = select(m.Document).where(m.Document.space_id == row.space_id, m.Document.owner_app == "docs", m.Document.deleted_at.is_(None))
            if row.stored_cursor:
                q = q.where(m.Document.id > row.stored_cursor)
            batch = list(session.scalars(q.order_by(m.Document.id).limit(200)))
            if not batch:
                row.stored_state = "done"
                break
            down = False
            for d in batch:
                before, row.stored_cursor = row.stored_cursor, d.id
                if not (d.fields or {}).get("_locked") or filing.unlocked_file(d) is not None:
                    continue
                f = filing.main_file(d)
                if f.content_type != "application/pdf":
                    continue
                tried += 1
                try:
                    pdf, copyable = sandbox.unlock_pdf(storage.get(f.storage_key), password)
                except sandbox.WrongPassword:
                    log.info("remembered PDF password %s does not open stored document %s; skipped", row.id, d.id)
                except sandbox.SandboxDown:  # this document again in a later run
                    log.info("the sandbox did not answer for stored document %s; tried again later", d.id)
                    row.stored_cursor, down = before, True
                    break
                except (ValueError, OSError) as exc:  # the type only (see try_known)
                    log.info("stored document %s cannot be opened with a remembered password (%s)", d.id, type(exc).__name__)
                else:
                    if _keep_copy(session, d, f, pdf, copyable, "system", "auto", opened_with=row.id, auto=True) is not None:
                        opened += 1
                        row.last_used_at, row.opened_count = datetime.now(timezone.utc), (row.opened_count or 0) + 1
                        search.index(session, d)
                        semantic.index_document(session, d)
                        duplicates.refresh(session, d)
                if tried >= limit:
                    break
            if tried >= limit or down:
                break
            if len(batch) < 200:  # every document of the space was looked at
                row.stored_state = "done"
                break
    finally:
        del password
    row.stored_opened = (row.stored_opened or 0) + opened
    session.flush()
    if opened:
        log.info("remembered PDF password %s opened %d stored documents", row.id, opened)
    return opened


def stored_job(session, seconds: float = 30.0) -> int:
    """The job every minute: newly remembered known passwords on the stored locked documents of their space, chunk by
    chunk, each chunk its own transaction, for at most about `seconds`."""
    import time
    end, done = time.monotonic() + seconds, 0
    for row_id in list(session.scalars(select(m.PdfPassword.id).where(m.PdfPassword.stored_state == "pending"))):
        while time.monotonic() < end:
            row = session.get(m.PdfPassword, row_id)
            if row is None or row.stored_state != "pending":
                break
            cursor = row.stored_cursor
            done += try_stored(session, row)
            session.commit()
            if row.stored_state == "pending" and row.stored_cursor == cursor:  # no step forward (the sandbox did not answer)
                break
    return done


def restore_copy(session, d: m.Document, pdf: bytes, filename: str, info: dict, actor: str) -> m.StoredFile | None:
    """A backup set's unlocked copy (importer, restore): kept as it was, after the same check, when it belongs to the
    restored original (`from_sha256`). No password is needed."""
    from . import filing, sandbox
    if filing.unlocked_file(d) is not None:
        return None
    f = filing.main_file(d)
    if info.get("from_sha256") and info["from_sha256"] != f.sha256:
        return None
    check = sandbox.check(pdf, "unlocked.pdf", "application/pdf")
    if check.status != filecheck.CLEAN:
        audit(session, actor, "unlock_refused", d.id, {"check": check.as_dict(), "restore": True})
        return None
    copy = filing._store_file(session, d, pdf, (filename or f"{PurePath(f.filename).stem} (unlocked).pdf")[:255], "application/pdf",
                              "derived", f.version, check)
    copy.check_detail = {**(copy.check_detail or {}), "derived": "unlocked", "machine_made": True, "from_file": f.id,
                         "pages_copyable": bool(info.get("pages_copyable")), "from_sha256": f.sha256,
                         "at": info.get("at") or datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": info.get("by") or actor,
                         **({"opened_with": info["opened_with"]} if info.get("opened_with") else {}), "restored": True}
    if filing.thumb_file(d) is None and (thumb := sandbox.thumbnail(pdf, "application/pdf")):
        filing._store_file(session, d, thumb, "thumbnail.webp", "image/webp", "derived", f.version, None)
    session.flush()
    session.refresh(d)
    return copy


def copy_info(f: m.StoredFile) -> dict:
    """What a backup set keeps about an unlocked copy (docs.json `files[].derived`)."""
    c = f.check_detail or {}
    return {"how": "unlocked", "machine_made": True, "from_file": c.get("from_file"), "from_sha256": c.get("from_sha256"),
            "pages_copyable": bool(c.get("pages_copyable")), "at": c.get("at"), "by": c.get("by"),
            **({"opened_with": c["opened_with"]} if c.get("opened_with") else {})}


# --- commands -------------------------------------------------------------------------------------------------------

def _keys(ctx: Context, doc_id: str) -> list[str]:
    return [f"pdf:{doc_id}|{ctx.user_id or '-'}"] + ([f"pdfip:{ctx.ip[:60]}"] if ctx.ip else [])


@command("document.unlock", "Open a password-protected PDF with its password: Docs keeps a machine-made copy without the "
         "protection for text, pictures and payment codes (in backups too); the original stays unchanged. `remember` stores the "
         "password encrypted for this document or as a known password of the space (tried on new locked PDFs there); it is "
         "never shown again. A document another app owns (app link): 409 app_owned",
         input=UnlockIn, output=UnlockOut, method="POST", path="/documents/{id}/unlock", kind="write", people_only=True)
def unlock(ctx: Context, p: UnlockIn) -> UnlockOut:
    from . import auth, documents, filing, sandbox, semantic
    d = documents._doc(ctx, p.id)  # an app's document: 409 app_owned (the copy is a change), 404 when not readable
    f = filing.main_file(d)
    if f.content_type != "application/pdf":
        raise CommandError("Only a PDF can be opened with a password.", 400, code="not_pdf")
    if filing.unlocked_file(d) is not None:
        raise CommandError("The PDF has been opened already.", 409, code="already_unlocked")
    password = p.password.get_secret_value()
    if not password or len(password) > 1024:
        raise CommandError("Please enter the password.", 400, code="password_missing")
    if p.remember and (p.label or "").strip() == password:
        raise CommandError("The name must not be the password.", 400, code="label_is_password")
    keys = _keys(ctx, d.id)
    try:
        auth.throttle_count(ctx.session, keys)  # counted (and committed) before the attempt, taken back when it opens
    except CommandError as exc:
        raise CommandError(f"Too many wrong passwords; try again in {exc.extra.get('retry_after', 60)} seconds.", 429,
                           code="too_many_attempts", retry_after=exc.extra.get("retry_after")) from None
    original = storage.get(f.storage_key)
    try:
        pdf, copyable = sandbox.unlock_pdf(original, password)
    except sandbox.WrongPassword:
        del password
        audit_now(ctx.session, ctx.actor, "unlock_failed", d.id, {"via": ctx.via})
        raise CommandError("The password does not open this PDF.", 400, code="wrong_password") from None
    except sandbox.SandboxDown:  # not a wrong password: the attempt is not counted, and no transport text is shown
        del password
        auth.throttle_ok(ctx.session, keys)
        ctx.session.commit()
        raise CommandError("The sandbox did not answer; please try again later.", 503, code="sandbox_unavailable") from None
    except ValueError as exc:
        del password
        raise CommandError(f"The PDF cannot be opened: {exc}"[:300], 422, code="not_unlockable") from None
    auth.throttle_ok(ctx.session, keys)
    try:
        remembered = _remember(ctx.session, d, password, p.remember_for, p.label, ctx.actor) if p.remember else None
    finally:
        del password
    if _keep_copy(ctx.session, d, f, pdf, copyable, ctx.actor, ctx.via, opened_with=remembered.id if remembered else None) is None:
        raise CommandError("The opened PDF was not kept: the check found something suspicious.", 422, code="unlocked_suspicious")
    if remembered is not None:  # its id, name and scope only
        audit(ctx.session, ctx.actor, "pdf_password_remember", d.id, {"password": remembered.id, "scope": p.remember_for,
                                                                      "label": remembered.label, "via": ctx.via})
    search.index(ctx.session, d)
    semantic.index_document(ctx.session, d)
    from . import duplicates
    duplicates.refresh(ctx.session, d)  # the text came from the copy: compared anew
    stored = None
    if remembered is not None and p.remember_for == "space":  # also the space's documents stored still locked: the first chunk now
        n = try_stored(ctx.session, remembered)
        stored = StoredTry(opened=n, pending=remembered.stored_state == "pending")
        if n:
            audit(ctx.session, ctx.actor, "pdf_password_stored", d.id, {"password": remembered.id, "opened": n, "pending": stored.pending})
    return UnlockOut(**documents.detail(d).model_dump(), stored=stored)


def _may_manage(ctx: Context, space_id: str | None) -> bool:
    from . import auth
    sp = ctx.session.get(auth.Space, space_id) if space_id else None
    if sp is not None and sp.kind == "app":  # an app's PDFs are the app's business; no person has rights there
        return False
    return ctx.user_id is None or auth.is_admin(ctx.session, ctx.user_id) or space_id in auth.writable(ctx.session, ctx.user_id)


def _space_of(session, row: m.PdfPassword) -> str | None:
    if row.document_id:
        d = session.get(m.Document, row.document_id)
        return d.space_id if d is not None else None
    return row.space_id


@command("pdf_password.list", "Remembered passwords of password-protected PDFs in a space: known passwords of the space and those of "
         "single documents, by name with created, last used and documents opened – never the password. Administrators and who may "
         "write in the space; people only", input=SpacePasswordsIn, output=PdfPasswordList, method="GET",
         path="/spaces/{id}/pdf-passwords", people_only=True)
def list_cmd(ctx: Context, p: SpacePasswordsIn) -> PdfPasswordList:
    from . import auth
    if ctx.session.get(auth.Space, p.id) is None or not _may_manage(ctx, p.id):
        raise CommandError("Not allowed for this space.", 403, code="forbidden")
    docs = select(m.Document.id).where(m.Document.space_id == p.id)
    rows = ctx.session.scalars(select(m.PdfPassword).where(or_(m.PdfPassword.space_id == p.id, m.PdfPassword.document_id.in_(docs)))
                               .order_by(m.PdfPassword.created_at)).all()
    readable = set(auth.readable(ctx.session, ctx.user_id)) if ctx.user_id else None
    items = []
    for r in rows:
        d = ctx.session.get(m.Document, r.document_id) if r.document_id else None
        shown = d is not None and (readable is None or d.space_id in readable)
        items.append(PdfPasswordOut(id=r.id, scope="document" if r.document_id else "space", label=r.label,
                                    document_id=r.document_id if shown else None, document_title=d.title if shown and d is not None else None,
                                    created_at=r.created_at, created_by=r.created_by, last_used_at=r.last_used_at,
                                    opened_count=r.opened_count or 0, usable=_decrypt(r) is not None,
                                    stored_opened=r.stored_opened or 0, stored_pending=r.stored_state == "pending"))
    return PdfPasswordList(items=items)


@command("pdf_password.forget", "Forget a remembered password of password-protected PDFs (documents opened with it keep their "
         "unlocked copy). Administrators and who may write in the space; people only", input=PdfPasswordIdIn, output=s.Ok,
         method="DELETE", path="/pdf-passwords/{id}", kind="write", people_only=True)
def forget_cmd(ctx: Context, p: PdfPasswordIdIn) -> s.Ok:
    row = ctx.session.get(m.PdfPassword, p.id)
    if row is None or not _may_manage(ctx, _space_of(ctx.session, row)):
        raise CommandError("Not found.", 404, code="not_found")
    audit(ctx.session, ctx.actor, "pdf_password_forget", row.document_id, {"password": row.id, "label": row.label,
                                                                           "scope": "document" if row.document_id else "space"})
    ctx.session.delete(row)
    ctx.session.flush()
    return s.Ok()
