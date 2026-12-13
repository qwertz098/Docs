"""Password-protected PDFs (from the Paperless comparison, owner 2026-12-13: „und alles Offene dann auch noch umsetzen.").

A PDF that does not open without a password (payslips, some invoices) is stored as it came and marked (`_locked` in
the document's fields, reading.py). A person enters the password once (`document.unlock`): Docs makes a copy without the
protection – a derived, machine-made file next to the original, never a replacement – checks it like a file from
outside, and reads text, pictures and payment codes from it from then on. The original stays bit for bit.

The password is used for this one step only: it is not stored, not written to the history or a log, not put into an
address, and it reaches the sandbox (if set up) only in a request header. Only people may enter one (agents could try
passwords one after the other), and wrong attempts slow down like failed sign-ins, per document and per address.

A document another app owns (ERP link) is read only in Docs: the copy would be a new file on it, so unlocking is
refused with 409 `app_owned` like any other change (the app sends an unprotected version with document.add_version);
whoever may not read it gets 404. A new version removes the copy of the older one (filing.add_version).

A backup does not carry the copy (derived files are made again, and this one needs the password): after a restore the
text is there, and a person enters the password again for pictures.

The copy notes whether the PDF's permissions allow taking pages out (`pages_copyable`: the owner password, or the
permission to change or assemble it); only then may split and merge copy its pages (pages.py).
"""
import hashlib
from datetime import datetime, timezone
from pathlib import PurePath

from pydantic import SecretStr

from . import filecheck, search, storage
from . import schemas as s
from .auditlog import audit, audit_now
from .commands import CommandError, Context, command


class UnlockIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    password: SecretStr = s.Field(description="The PDF's password (user or owner password); used once, never stored")


def _keys(ctx: Context, doc_id: str) -> list[str]:
    return [f"pdf:{doc_id}|{ctx.user_id or '-'}"] + ([f"pdfip:{ctx.ip[:60]}"] if ctx.ip else [])


@command("document.unlock", "Open a password-protected PDF once with its password: Docs makes a machine-made copy without the "
         "protection for text, pictures and payment codes; the original stays unchanged and the password is not stored. "
         "A document another app owns (ERP link): 409 app_owned",
         input=UnlockIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/unlock", kind="write", people_only=True)
def unlock(ctx: Context, p: UnlockIn) -> s.DocumentDetail:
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
        audit_now(ctx.session, ctx.actor, "unlock_failed", d.id, {"via": ctx.via})
        raise CommandError("The password does not open this PDF.", 400, code="wrong_password") from None
    except ValueError as exc:
        raise CommandError(f"The PDF cannot be opened: {exc}"[:300], 422, code="not_unlockable") from None
    finally:
        del password
    auth.throttle_ok(ctx.session, keys)
    check = sandbox.check(pdf, "unlocked.pdf", "application/pdf")
    if check.status != filecheck.CLEAN:  # what the protection hid is checked like any file from outside
        audit_now(ctx.session, ctx.actor, "unlock_refused", d.id, {"check": check.as_dict()})
        raise CommandError(f"The opened PDF was not kept: {' '.join(check.reasons)}", 422, code="unlocked_suspicious")
    check.findings.append(f"Machine-made copy without the password protection of {f.filename} (SHA-256 {f.sha256[:12]}…); the original is unchanged.")
    copy = filing._store_file(ctx.session, d, pdf, f"{PurePath(f.filename).stem} (unlocked).pdf"[:255], "application/pdf", "derived", f.version, check)
    copy.check_detail = {**(copy.check_detail or {}), "derived": "unlocked", "machine_made": True, "from_file": f.id, "pages_copyable": copyable,
                         "from_sha256": f.sha256, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": ctx.actor}
    if filing.thumb_file(d) is None and (thumb := sandbox.thumbnail(pdf, "application/pdf")):
        filing._store_file(ctx.session, d, thumb, "thumbnail.webp", "image/webp", "derived", f.version, None)
    ctx.session.flush()
    ctx.session.refresh(d)
    notes = filing.process_text(ctx.session, d, pdf, copy.filename, "application/pdf")
    audit(ctx.session, ctx.actor, "unlock", d.id, {"copy": copy.id, "sha256": hashlib.sha256(pdf).hexdigest(), "original": f.sha256,
                                                   "notes": notes, "via": ctx.via})
    search.index(ctx.session, d)
    semantic.index_document(ctx.session, d)
    from . import duplicates
    duplicates.refresh(ctx.session, d)  # the text came from the copy: compared anew
    return documents.detail(d)
