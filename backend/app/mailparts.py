"""One incoming mail as the documents it becomes, the same for mailboxes (mail.take_message) and the own receiver
(inbox.receive). Owner 2026-12-13: „Ja, die beiden kleinen Punkte mitbauen“.

- **Groups:** the documents of one mail – the mail itself (when kept) and its attachments – form a group (models.MailPart)
  and show each other (document.get `mail_group`). Without the mail itself the attachments still show its subject.
- **Forwarded as an attachment** (Outlook, Thunderbird: "Forward as attachment"): an original mail attached as a
  message/rfc822 part, or as an .eml or .msg file, is kept as the mail – with its own sender, date and headers – instead
  of the forwarding mail around it, and its own attachments become documents of its group (one level: a mail attached
  to the original stays a file). The markers of the forwarding mail (#mail, @name, #tag) still count for all of them.
  An attached part is written out as it came (headers not folded again); an .eml or .msg file is kept bit for bit.

Parsing here only takes the MIME structure apart (Python's `email`, as the mail path always did); an Outlook file's
attachments are read where files from outside are read (sandbox.msg_parts).

Whatever a mail contains, the mail itself is stored (fable review 6b, 3): an attached mail that cannot be opened stays a
plain attachment, an attachment that cannot be taken out at all (a broken header, a mail nested deeper than MAX_DEPTH)
is named in `dropped` and the incoming mail is kept as it came, so nothing of it is lost. No exception leaves `split`.
"""
import email
import io
import uuid
from dataclasses import dataclass, field
from email import policy
from email.generator import BytesGenerator
from email.parser import BytesParser
from email.message import EmailMessage
from typing import Callable

from . import models as m

MAX_ATTACHMENT = 50 * 1024 * 1024
MAX_DEPTH = 20  # mails inside mails inside …: deeper ones are not written out again (300 levels ran out of stack)


@dataclass
class File:
    data: bytes
    name: str
    content_type: str


@dataclass
class Group:
    """One mail of a delivery: the incoming mail, or an original attached to it."""
    subject: str
    sender: str = ""
    mail: File | None = None  # the mail itself, when it is to be kept
    original: bool = False
    attachments: list[File] = field(default_factory=list)
    docs: list[tuple[m.Document, str]] = field(default_factory=list)  # (document, "mail" | "attachment")


@dataclass
class Delivery:
    groups: list[Group]
    dropped: list[str]  # attachments not taken (too large, or not readable), named on the documents

    @property
    def docs(self) -> list[tuple[m.Document, str, Group]]:
        return [(d, part, g) for g in self.groups for d, part in g.docs]

    @property
    def forwarded(self) -> bool:
        """An original mail came attached: it is the mail, the forwarding mail around it is not kept."""
        return any(g.original for g in self.groups)


def _linesep(raw: bytes) -> str:
    return "\r\n" if b"\r\n" in raw[:65536] else "\n"


def _flatten(part: EmailMessage, linesep: str) -> bytes:
    buf = io.BytesIO()
    BytesGenerator(buf, mangle_from_=False, policy=policy.default.clone(refold_source="none", linesep=linesep)).flatten(part)
    return buf.getvalue()


def _name(subject: str, ext: str) -> str:
    keep = "".join(c for c in (subject or "mail")[:80] if c not in '/\\:*?"<>|\0').strip() or "mail"
    return f"{keep}.{ext}"


def _depth(part: EmailMessage) -> int:
    """How many mails are nested in an attached mail (message/rfc822 in message/rfc822 …), counted without recursion."""
    n = 0
    while n <= MAX_DEPTH and part.get_content_type() == "message/rfc822" and part.is_multipart():
        inner = part.get_payload(0)
        if not isinstance(inner, EmailMessage):
            break
        part, n = inner, n + 1
    return n


def _files(msg: EmailMessage, linesep: str, dropped: list[str], label: str, failed: list[str] | None = None) -> list[File]:
    """The attachments of a mail as files; an attached mail as an .eml file (not taken apart). One that cannot be taken
    out (a broken header, too deeply nested) is named in `dropped` and in `failed`."""
    out: list[File] = []
    failed = [] if failed is None else failed
    try:
        atts = list(msg.iter_attachments())
    except Exception as exc:  # noqa: BLE001  a MIME structure Python cannot walk: no attachments, the mail is kept
        failed.append(f"attachments: cannot be taken out of the mail ({type(exc).__name__})")
        dropped.append(failed[-1])
        return out
    for i, att in enumerate(atts, 1):
        try:
            given = att.get_filename()
        except Exception:  # noqa: BLE001  a broken file name parameter (IndexError, embedded NUL …): a name of our own
            given = None
        name = given or f"{label}{i}"
        try:
            ctype = att.get_content_type()
            if ctype == "message/rfc822" and att.is_multipart():
                inner = att.get_payload(0)
                if isinstance(inner, EmailMessage) and _depth(att) > MAX_DEPTH:
                    raise ValueError(f"mails nested more than {MAX_DEPTH} deep")
                data = _flatten(inner, linesep) if isinstance(inner, EmailMessage) else b""
                name = given or _name(str(inner.get("Subject") or "") if isinstance(inner, EmailMessage) else "", "eml")
            else:
                payload = att.get_payload(decode=True)
                data = payload if isinstance(payload, bytes) else b""
        except Exception as exc:  # noqa: BLE001  RecursionError, LookupError, IndexError … out of Python's email
            why = str(exc)[:120] if type(exc) is ValueError else type(exc).__name__
            failed.append(f"{name}: cannot be taken out of the mail ({why})")
            dropped.append(failed[-1])
            continue
        if not data:
            continue
        if len(data) > MAX_ATTACHMENT:
            dropped.append(f"{name}: larger than {MAX_ATTACHMENT // 2**20} MB")
            continue
        out.append(File(data, name, ctype))
    return out


def _original(f: File, dropped: list[str], label: str) -> Group | None:
    """An attached file that is a mail (.eml or .msg) as a group of its own; None when it is none, or when it cannot be
    opened (it stays a plain attachment, kept as it came)."""
    mine: list[str] = []
    try:
        g = _open_original(f, mine, label)
    except Exception:  # noqa: BLE001  RecursionError, LookupError, IndexError …: a plain attachment
        return None
    dropped += mine
    return g


def _open_original(f: File, dropped: list[str], label: str) -> Group | None:
    from . import mailtext, sandbox
    low = f.name.lower()
    if mailtext.is_msg(f.data) and (low.endswith(".msg") or f.content_type == "application/vnd.ms-outlook"):
        try:
            got = sandbox.msg_parts(f.data, MAX_ATTACHMENT)
        except ValueError:
            return None  # not readable as a message: stays a plain attachment
        import base64
        dropped += got.get("dropped") or []
        return Group(subject=got.get("subject") or "", sender=got.get("sender") or "", mail=File(f.data, f.name, "application/vnd.ms-outlook"),
                     original=True, attachments=[File(base64.b64decode(a["data"]), a["name"], a["content_type"]) for a in got["attachments"]])
    if low.endswith(".eml") or f.content_type == "message/rfc822":
        if not mailtext.looks_like_mail(f.data):
            return None
        inner = email.message_from_bytes(f.data, policy=policy.default)
        if not isinstance(inner, EmailMessage):  # pragma: no cover - policy.default always gives one
            return None
        return Group(subject=str(inner.get("Subject") or "").strip(), sender=str(inner.get("From") or "").strip(),
                     mail=File(f.data, f.name if low.endswith(".eml") else _name(str(inner.get("Subject") or ""), "eml"), "message/rfc822"),
                     original=True, attachments=_files(inner, _linesep(f.data), dropped, label))
    return None


def parse(raw: bytes) -> tuple[EmailMessage, str | None]:
    """The incoming mail, and None; when Python's `email` cannot take it apart (a mail nested a thousand deep runs out
    of stack) its headers only, and why – `split` then keeps it as it came."""
    try:
        msg = email.message_from_bytes(raw, policy=policy.default)
        if isinstance(msg, EmailMessage):
            return msg, None
    except Exception as exc:  # noqa: BLE001  RecursionError …
        problem = f"the mail cannot be taken apart ({type(exc).__name__}); it is kept as it came"
    else:  # pragma: no cover - policy.default always gives an EmailMessage
        problem = "the mail cannot be taken apart; it is kept as it came"
    try:
        head = BytesParser(policy=policy.default).parsebytes(raw, headersonly=True)
    except Exception:  # noqa: BLE001  not even the headers: an empty message, the raw mail is still kept
        head = EmailMessage()
    return head if isinstance(head, EmailMessage) else EmailMessage(), problem


def split(msg: EmailMessage, raw: bytes, subject: str, keep: bool, label: str = "attachment", problem: str | None = None) -> Delivery:
    """The groups of a mail. `keep`: keep the incoming mail itself (a mailbox with store_mail, or #mail) – unless an
    original came attached, which is kept in its place. `subject`: the incoming mail's (markers removed). `problem`:
    why the mail could not be parsed (`parse`): it is kept as it came."""
    linesep = _linesep(raw)
    dropped: list[str] = [problem] if problem else []
    failed: list[str] = list(dropped)
    originals: list[Group] = []
    rest: list[File] = []
    for f in _files(msg, linesep, dropped, label, failed):
        g = _original(f, dropped, label)
        if g is not None:
            originals.append(g)
        else:
            rest.append(f)
    if len(originals) == 1 and not failed:  # the forwarding mail's own files belong to the one mail it forwards
        originals[0].attachments += rest
        return Delivery(originals, dropped)
    keep = (keep and not originals) or bool(failed)  # an attachment that could not be taken out: the mail as it came
    head = Group(subject=subject, mail=File(raw, _name(subject, "eml"), "message/rfc822") if keep else None, attachments=rest)
    return Delivery([head, *originals] if head.mail or rest else originals, dropped)


def store(delivery: Delivery, add: Callable[[File, str | None], m.Document | None]) -> None:
    """Every group's mail (first) and attachments through `add(file, title)` (None: not stored, e.g. a duplicate)."""
    for g in delivery.groups:
        if g.mail is not None:
            d = add(g.mail, g.subject or None)
            if d is not None:
                g.docs.append((d, "mail"))
        for f in g.attachments:
            d = add(f, None)
            if d is not None:
                g.docs.append((d, "attachment"))


def keep_incoming(delivery: Delivery, raw: bytes, subject: str, add: Callable[[File, str | None], m.Document | None]) -> m.Document | None:
    """Store the incoming mail itself after all (nothing else was stored), as a group of its own."""
    d = add(File(raw, _name(subject, "eml"), "message/rfc822"), subject or None)
    if d is not None:
        delivery.groups.insert(0, Group(subject=subject, docs=[(d, "mail")]))
    return d


def fields(g: Group, part: str, sender: str, subject: str) -> dict:
    """The mail fields a document of the group gets: who sent the mail and its subject; for an original forwarded as an
    attachment who forwarded it (the original's own headers are read from its file)."""
    if not g.original:
        return {"mail_from": sender, "mail_subject": subject}
    if part == "mail":
        return {"mail_forwarded_by": sender}
    return {"mail_from": g.sender, "mail_subject": g.subject, "mail_forwarded_by": sender}


def link(session, delivery: Delivery) -> None:
    """Write the groups (models.MailPart), so the mail and its attachments show each other."""
    for g in delivery.groups:
        if not g.docs:
            continue
        gid = str(uuid.uuid4())
        for d, part in g.docs:
            if session.get(m.MailPart, d.id) is None:
                session.add(m.MailPart(document_id=d.id, group_id=gid, part=part, subject=(g.subject or "")[:300]))
    session.flush()
