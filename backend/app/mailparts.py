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
"""
import email
import io
import uuid
from dataclasses import dataclass, field
from email import policy
from email.generator import BytesGenerator
from email.message import EmailMessage
from typing import Callable

from . import models as m

MAX_ATTACHMENT = 50 * 1024 * 1024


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
    dropped: list[str]  # attachments not taken (too large), named on the documents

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


def _files(msg: EmailMessage, linesep: str, dropped: list[str], label: str) -> list[File]:
    """The attachments of a mail as files; an attached mail as an .eml file (not taken apart)."""
    out = []
    for i, att in enumerate(msg.iter_attachments(), 1):
        ctype = att.get_content_type()
        name = att.get_filename() or f"{label}{i}"
        if ctype == "message/rfc822" and att.is_multipart():
            inner = att.get_payload(0)
            data = _flatten(inner, linesep) if isinstance(inner, EmailMessage) else b""
            name = att.get_filename() or _name(str(inner.get("Subject") or "") if isinstance(inner, EmailMessage) else "", "eml")
        else:
            payload = att.get_payload(decode=True)
            data = payload if isinstance(payload, bytes) else b""
        if not data:
            continue
        if len(data) > MAX_ATTACHMENT:
            dropped.append(f"{name}: larger than {MAX_ATTACHMENT // 2**20} MB")
            continue
        out.append(File(data, name, ctype))
    return out


def _original(f: File, dropped: list[str], label: str) -> Group | None:
    """An attached file that is a mail (.eml or .msg) as a group of its own; None when it is none."""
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


def split(msg: EmailMessage, raw: bytes, subject: str, keep: bool, label: str = "attachment") -> Delivery:
    """The groups of a mail. `keep`: keep the incoming mail itself (a mailbox with store_mail, or #mail) – unless an
    original came attached, which is kept in its place. `subject`: the incoming mail's (markers removed)."""
    linesep = _linesep(raw)
    dropped: list[str] = []
    originals: list[Group] = []
    rest: list[File] = []
    for f in _files(msg, linesep, dropped, label):
        g = _original(f, dropped, label)
        if g is not None:
            originals.append(g)
        else:
            rest.append(f)
    if len(originals) == 1:  # the forwarding mail's own files belong to the one mail it forwards
        originals[0].attachments += rest
        return Delivery(originals, dropped)
    head = Group(subject=subject, mail=File(raw, _name(subject, "eml"), "message/rfc822") if keep and not originals else None, attachments=rest)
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
