"""Send documents by mail, by hand (Paperless comparison: "Per Mail senden" adapted; owner 2026-12-13: „und alles
Offene dann auch noch umsetzen."): a person picks documents (one on its page, or a selection of the list) and an
address they type; Docs sends the working versions (working.py, owner 2026-12-16; the original where there is none yet,
where it is the working version itself – e-invoices, signed PDFs – or when the person asks for it) – optionally the unlocked copy of a password-protected PDF and the read text –
over the SMTP server of the installation (DOCS_SMTP_*, the same as reminders).

Never automatic: no workflow action and no schedule sends documents (decision 2026-12-13; nothing of a document leaves
without a person's decision). An agent may only propose it (kind "propose"): a person sees the address and the
documents and confirms, as for every share outside (CLAUDE.md). Limits: DOCS_SEND_MAIL_MAX_MB (all attachments of one
mail, default 20; checked from the stored sizes before a file is read) and DOCS_SEND_MAIL_PER_HOUR (mails per person,
default 20; counted per person whichever way they came – browser, desktop app, agent's proposal – and per service token,
never per the name a token sends along). Line breaks and other control characters in the subject and in file names
become spaces (a title may hold them). Every document gets an entry in its history with the recipients and the files'
checksums – never the message or the document's content."""
import mimetypes
import os
import re
import smtplib
import unicodedata
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import PurePath

from pydantic import BaseModel, Field
from sqlalchemy import select

from . import models as m
from . import storage
from .auditlog import audit
from .commands import CommandError, Context, command

MAX_DOCS = 50
MAX_TO = 5
_ADDR = re.compile(r"[^@\s,;<>\"']+@[^@\s,;<>\"']+\.[^@\s,;<>\"'.]{2,}")


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def max_bytes() -> int:
    return int(float(_env("DOCS_SEND_MAIL_MAX_MB", "20")) * 1024 * 1024)


def per_hour() -> int:
    return int(_env("DOCS_SEND_MAIL_PER_HOUR", "20"))


def configured() -> bool:
    return bool(_env("DOCS_SMTP_HOST"))


class SendMailIn(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=MAX_DOCS, description="Documents to send (each must be readable by me)")
    to: list[str] = Field(min_length=1, max_length=MAX_TO, description="Recipient addresses, typed by the person")
    subject: str = Field("", max_length=200, description="Empty: the document's title (several: the first and how many more)")
    message: str = Field("", max_length=5000, description="Text of the mail above the list of documents")
    unlocked: bool = Field(False, description="Also the unlocked copy of a password-protected PDF, where Docs has one")
    original: bool = Field(False, description="The original instead of the working version (document.working; owner 2026-12-16: the "
                                              "working version is what is sent). E-invoices and signed PDFs always go as the original")
    text: bool = Field(False, description="Also the read text of each document as a .txt file")


class SendMailOut(BaseModel):
    sent: int = Field(description="Documents in the mail")
    to: list[str]
    attachments: int
    size_bytes: int
    left_this_hour: int


def _addresses(values: list[str]) -> list[str]:
    out: list[str] = []
    for v in values:
        a = (v or "").strip()
        if not _ADDR.fullmatch(a) or "\n" in a or "\r" in a:
            raise CommandError(f"„{a[:80]}“ is not a mail address.", 400, code="bad_address")
        if a.lower() not in [x.lower() for x in out]:
            out.append(a)
    return out


def _sender_key(ctx: Context) -> str:
    """Who the hourly limit counts: a person by their account (not the name a request carries), a token by itself."""
    if ctx.how == "app":
        return f"app:{ctx.app}"
    if ctx.how == "service":
        return "service-token"
    if ctx.user_id:
        return f"user:{ctx.user_id}"
    return f"actor:{ctx.actor}"


def _sent_last_hour(session, ctx: Context) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    key = _sender_key(ctx)
    rows = session.execute(select(m.AuditLog.actor, m.AuditLog.detail).where(m.AuditLog.action == "send_mail_batch", m.AuditLog.at >= since)).all()
    return sum(1 for actor, detail in rows if (detail or {}).get("by", None) == key or ("by" not in (detail or {}) and actor == ctx.actor))


def header_text(value: str, limit: int = 200) -> str:
    """Text for a mail header (subject, file name, display name): every line or paragraph separator and control
    character becomes a space, runs of spaces one – the mail library refuses them, and a header must never break."""
    out = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else c for c in value or "")
    return " ".join(out.split())[:limit]


def _file(d: m.Document, p: SendMailIn) -> m.StoredFile:
    """The working version when there is one ready (or the original is it), else the original; the original also where the
    working version holds the unlocked pages of a password-protected PDF, unless the person sends the unlocked copy."""
    from . import working
    from .filing import main_file
    if p.original or (working.status(d).protected and not p.unlocked):
        return main_file(d)
    return working.file_for(d) or main_file(d)


def _planned_size(docs: list[m.Document], p: SendMailIn) -> int:
    """The attachments' size from the stored file sizes, before any file is read."""
    from .filing import unlocked_file
    size = 0
    for d in docs:
        size += int(_file(d, p).size_bytes or 0)
        if p.unlocked and (u := unlocked_file(d)) is not None:
            size += int(u.size_bytes or 0)
        if p.text and d.text:
            size += len(d.text.encode("utf-8"))
    return size


def _attachments(docs: list[m.Document], p: SendMailIn) -> list[tuple[str, str, bytes, m.Document, m.StoredFile | None]]:
    from .filing import main_file, unlocked_file
    out: list[tuple[str, str, bytes, m.Document, m.StoredFile | None]] = []
    used: set[str] = set()

    def name(n: str) -> str:
        n = header_text(n, 180).replace("/", "_").replace("\\", "_")
        base, ext = PurePath(n).stem or "document", PurePath(n).suffix
        cand, i = f"{base}{ext}", 2
        while cand.lower() in used:
            cand, i = f"{base} ({i}){ext}", i + 1
        used.add(cand.lower())
        return cand
    for d in docs:
        f = _file(d, p)
        out.append((name(f.filename if f.role == "main" else f"{PurePath(main_file(d).filename).stem}.pdf"), f.content_type,
                    storage.get(f.storage_key), d, f))
        if p.unlocked and (u := unlocked_file(d)) is not None:
            out.append((name(u.filename), u.content_type, storage.get(u.storage_key), d, u))
        if p.text and d.text:
            out.append((name(f"{PurePath(f.filename).stem or d.title[:60]}.txt"), "text/plain", d.text.encode("utf-8"), d, None))
    return out


def deliver(to: list[str], subject: str, body: str, files: list[tuple[str, str, bytes]], reply_to: str | None = None) -> None:
    """One mail over the installation's SMTP server (DOCS_SMTP_HOST, _PORT, _STARTTLS, _USER, _PASSWORD, _FROM)."""
    msg = EmailMessage()
    sender = _env("DOCS_SMTP_FROM") or _env("DOCS_SMTP_USER") or to[0]
    msg["From"] = sender
    msg["To"] = ", ".join(to)
    if reply_to:
        msg["Reply-To"] = reply_to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=sender.rsplit("@", 1)[-1] if "@" in sender else None)
    msg.set_content(body)
    for filename, ctype, data in files:
        main, _, sub = (ctype or mimetypes.guess_type(filename)[0] or "application/octet-stream").partition("/")
        msg.add_attachment(data, maintype=main, subtype=sub or "octet-stream", filename=filename)
    with smtplib.SMTP(_env("DOCS_SMTP_HOST"), int(_env("DOCS_SMTP_PORT", "587")), timeout=60) as smtp:
        if _env("DOCS_SMTP_STARTTLS", "1") == "1":
            smtp.starttls()
        if _env("DOCS_SMTP_USER"):
            smtp.login(_env("DOCS_SMTP_USER"), _env("DOCS_SMTP_PASSWORD"))
        smtp.send_message(msg)


@command("document.send_mail", "Send documents by mail to addresses the person types: the originals, optionally the unlocked copy "
         "of a password-protected PDF and the read text, over the installation's SMTP server. Never automatic; agents: proposal "
         "only (a person confirms address and documents). Limits: DOCS_SEND_MAIL_MAX_MB per mail (413 mail_too_large), "
         "DOCS_SEND_MAIL_PER_HOUR per person (429 rate_limited); 409 no_smtp without DOCS_SMTP_HOST. The history of each document "
         "records the recipients and checksums, never the content", input=SendMailIn, output=SendMailOut, method="POST",
         path="/documents/send-mail", kind="propose")
def send_mail(ctx: Context, p: SendMailIn) -> SendMailOut:
    from . import auth
    from .documents import _doc
    if not configured():
        raise CommandError("No mail server is set up (DOCS_SMTP_HOST): Docs cannot send mail.", 409, code="no_smtp")
    to = _addresses(p.to)
    docs, seen = [], set()
    for doc_id in p.ids:
        if doc_id in seen:
            continue
        seen.add(doc_id)
        docs.append(_doc(ctx, doc_id, write=False))  # reading is enough, as for a download; 404 for what the person may not read
    left = per_hour() - _sent_last_hour(ctx.session, ctx)
    if left <= 0:
        raise CommandError(f"At most {per_hour()} mails an hour; please wait a little.", 429, code="rate_limited", limit=per_hour())

    def too_large(size: int) -> CommandError:
        return CommandError(f"The attachments are {size / 1048576:.1f} MB, a mail from Docs takes at most {max_bytes() / 1048576:.0f} MB: "
                            "send fewer documents at once.", 413, code="mail_too_large", size_bytes=size, limit_bytes=max_bytes())
    if _planned_size(docs, p) > max_bytes():  # before reading 50 documents into memory
        raise too_large(_planned_size(docs, p))
    files = _attachments(docs, p)
    size = sum(len(x[2]) for x in files)
    if size > max_bytes():
        raise too_large(size)
    person = auth.user_of(ctx.session, ctx.user_id) if ctx.user_id else None
    subject = header_text(p.subject) or header_text(docs[0].title if len(docs) == 1 else f"{docs[0].title} (+{len(docs) - 1})") or "Docs"
    lines = [p.message.strip(), ""] if p.message.strip() else []
    lines += [f"- {d.title}" + (f" ({d.doc_date.isoformat()})" if d.doc_date else "") for d in docs]
    if person is not None:
        lines += ["", f"{person.name} – Docs"]
    reply_to = formataddr((header_text(person.name, 120), person.email)) if person is not None and person.email else None
    try:
        deliver(to, subject[:200], "\n".join(lines), [(n, c, b) for n, c, b, _, _ in files], reply_to)
    except (OSError, smtplib.SMTPException) as exc:
        raise CommandError(f"The mail server did not take the mail: {exc}", 502, code="smtp_failed")
    except ValueError as exc:  # a header the mail library refuses (should not happen after header_text): never a 500
        raise CommandError(f"The mail could not be made: {exc}", 400, code="bad_mail")
    audit(ctx.session, ctx.actor, "send_mail_batch", None, {"to": to, "documents": len(docs), "attachments": len(files), "size_bytes": size,
                                                            "by": _sender_key(ctx)})
    for d in docs:
        audit(ctx.session, ctx.actor, "send_mail", d.id, {"to": to, "files": [{"file": f.id if f else "text", "sha256": f.sha256 if f else None}
                                                                              for _, _, _, x, f in files if x is d]})
    return SendMailOut(sent=len(docs), to=to, attachments=len(files), size_bytes=size, left_this_hour=left - 1)
