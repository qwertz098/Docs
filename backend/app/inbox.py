"""Mail-in addresses: tag1+tag2+person@docs.example.com (Kristian 2026-12-11: "eigenes postfach über selbe compose /
domain docs.example.com an die ich sachen schicken kann. ggf. gleich mit tags … mit schreibfehler"; "unbekannte
mailschlagworte nicht direkt übernehmen (Schreibfehler)").

The local part is split at "+". The last part names a person (login or name) if one fits, any part may name a
space (entity) the person writes in, the rest are tags. Matching forgives case, umlauts and small typos; a word that
fits no existing tag is only offered as a suggestion, never created.

Two ways in, both reaching `receive()`:
- IMAP catch-all: a mailbox that collects *@docs.example.com; mail.py hands each message's recipients here.
- Own receiver (Compose profile "mx", app/mx.py): takes mail for the domain on port 25 and posts it to Docs over the
  internal network. Only senders listed for a person are accepted; nothing is ever relayed.
"""
import difflib
import email
import re
from email import policy
from email.utils import getaddresses, parseaddr

from sqlalchemy import select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

MAX_MESSAGE = 40 * 1024 * 1024


def settings_of(session) -> dict:
    row = session.get(m.Setting, "inbox")
    return {"domain": "", "senders": {}, "require_sender": True, **(row.value if row is not None and row.value else {})}


def _fold(t: str) -> str:
    t = t.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}))
    return re.sub(r"[^a-z0-9]", "", t)


def _close(word: str, candidates: dict[str, object]) -> object | None:
    """Exact (folded) or near match: one typo in short words, two in long ones."""
    w = _fold(word)
    if not w:
        return None
    if w in candidates:
        return candidates[w]
    best = difflib.get_close_matches(w, list(candidates), n=1, cutoff=0.8 if len(w) >= 6 else 0.75)
    if best and (len(w) >= 4):
        return candidates[best[0]]
    return None


def parse_local(session, local: str, sender: str | None = None, cfg: dict | None = None) -> dict:
    """Which person, space and tags an address means; unknown words come back as suggestions.

    The person is the last part of the address (typos allowed). If none matches: the one person whose allowed senders
    include the sender, or the only person of a one-person Docs; otherwise nobody (user_id None) and the mail is
    refused, so a mistyped address never lands with someone else."""
    from .auth import Membership, Space, User, personal_space, seed
    parts = [p for p in re.split(r"[+]", local.strip()) if p]
    users = {}
    for u in session.scalars(select(User).where(User.active.is_(True))):
        users[_fold(u.login)] = u
        users.setdefault(_fold(u.name), u)
    user = None
    if parts and (hit := _close(parts[-1], users)) is not None:
        user = hit
        parts = parts[:-1]
    if user is None and sender and cfg is not None:
        owners = [u for u in set(users.values()) if sender_allowed({**cfg, "require_sender": True}, u.id, sender)]
        user = owners[0] if len(owners) == 1 else None
    if user is None:
        people = set(users.values())
        user = next(iter(people)) if len(people) == 1 else (seed(session) if not people else None)
    if user is None:
        return {"user_id": None, "user": None, "space_id": None, "space": None, "tags": [], "unknown": parts, "corrected": {}}
    writable = {personal_space(session, user).id} | {x.space_id for x in session.scalars(select(Membership).where(
        Membership.user_id == user.id, Membership.access == "write"))}
    spaces = {_fold(sp.name): sp for sp in session.scalars(select(Space).where(Space.id.in_(writable), Space.kind == "entity"))}
    tags = {_fold(t.name): t for t in session.scalars(select(m.Tag))}
    space, found, unknown, corrected = None, [], [], {}
    for word in parts:
        if space is None and (sp := _close(word, spaces)) is not None:
            space = sp
            continue
        t = _close(word, tags)
        if t is not None:
            found.append(t.name)
            if _fold(t.name) != _fold(word):
                corrected[word] = t.name
        else:
            unknown.append(word)
    return {"user_id": user.id, "user": user.login, "space_id": (space or personal_space(session, user)).id,
            "space": space.name if space else None, "tags": found, "unknown": unknown, "corrected": corrected}


def addresses_for(cfg: dict, msg) -> list[str]:
    """Local parts of all recipients at the inbox domain (envelope headers first, then To/Cc)."""
    dom = cfg["domain"].lower().strip()
    if not dom:
        return []
    heads = []
    for h in ("Delivered-To", "X-Original-To", "Envelope-To", "To", "Cc"):
        heads += msg.get_all(h, [])
    out = []
    for _, addr in getaddresses(heads):
        local, _, d = addr.rpartition("@")
        if d.lower() == dom and local and local not in out:
            out.append(local)
    return out


def sender_allowed(cfg: dict, user_id: str, sender: str) -> bool:
    if not cfg.get("require_sender", True):
        return True
    allowed = {a.strip().lower() for a in (cfg.get("senders") or {}).get(user_id, []) if a.strip()}
    addr = parseaddr(sender)[1].lower()
    return addr in allowed or ("@" + addr.split("@")[-1]) in allowed  # a whole domain as "@firma.de"


def apply(session, doc: m.Document, route: dict) -> None:
    """Put a document from mail where the address says: space, known tags; unknown words as suggestions."""
    from .service import _tag_by_name
    if route["space_id"] and doc.space_id != route["space_id"]:
        doc.space_id = route["space_id"]
    have = {t.id for t in doc.tags}
    for name in route["tags"]:
        t = _tag_by_name(session, name, create=False)
        if t is not None and t.id not in have:
            session.add(m.DocumentTag(document_id=doc.id, tag_id=t.id, source="mail"))
            have.add(t.id)
    if route["unknown"]:
        sug = dict(doc.suggestions or {})
        tags = [x for x in sug.get("tags", []) if isinstance(x, dict)]
        for w in route["unknown"]:
            if not any(_fold(x.get("name", "")) == _fold(w) for x in tags):
                tags.append({"name": w, "group": None, "existing": False, "source": "mail", "check": "check"})
        sug["tags"] = tags
        doc.suggestions = sug
    session.flush()
    session.expire(doc, ["tags"])


def mail_text(msg) -> str:
    part = None
    try:
        part = msg.get_body(preferencelist=("plain", "html"))
        text = part.get_content() if part is not None else ""
    except (KeyError, LookupError, ValueError):
        text = ""
    if part is not None and part.get_content_type() == "text/html":
        text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", text or "")).strip()


def note_mail(docs: list, msg, dropped: list[str], with_text: bool) -> None:
    """W7: what did not arrive is said on the documents of a mail ("2 attachments not taken: …"), and the mail's own
    text is kept as a note when only the attachments are stored."""
    lines = []
    if dropped:
        lines.append(f"{len(dropped)} attachment(s) not taken: " + "; ".join(dropped))
    if with_text:
        text = mail_text(msg)
        if text:
            lines.append("Mail text:\n" + text[:5000])
    if not lines:
        return
    for d in docs:
        d.note = "\n\n".join(x for x in [d.note, *lines] if x)


def receive(ctx: Context, raw: bytes, envelope_from: str | None = None, envelope_to: list[str] | None = None) -> dict:
    """One message from the own receiver: route by address, check the sender, store attachments (or the mail)."""
    from .service import add_document, audit
    if len(raw) > MAX_MESSAGE:
        raise CommandError("The message is too large.", 413)
    cfg = settings_of(ctx.session)
    msg = email.message_from_bytes(raw, policy=policy.default)
    locals_ = [a.rpartition("@")[0] for a in (envelope_to or []) if a.lower().endswith("@" + cfg["domain"].lower())] or addresses_for(cfg, msg)
    if not cfg["domain"] or not locals_:
        raise CommandError("Not for this inbox.", 404)
    sender = envelope_from or (msg["From"] or "")
    route = parse_local(ctx.session, locals_[0], sender, cfg)
    if route["user_id"] is None:
        audit(ctx.session, "inbox", "inbox_reject", None, {"from": parseaddr(sender)[1], "to": locals_[0], "why": "no person"})
        ctx.session.commit()
        raise CommandError("No person found in the address.", 403)
    if not sender_allowed(cfg, route["user_id"], sender):
        audit(ctx.session, "inbox", "inbox_reject", None, {"from": parseaddr(sender)[1], "to": locals_[0]})
        ctx.session.commit()
        raise CommandError("Sender not allowed for this address.", 403)
    subject = (msg["Subject"] or "(ohne Betreff)").strip()[:250]
    made, dropped = [], []
    for i, att in enumerate(msg.iter_attachments(), 1):
        data = att.get_payload(decode=True) or b""
        if not data:
            continue
        name = att.get_filename() or f"anhang{i}"
        try:
            made.append(add_document(ctx.session, data, name, att.get_content_type(), "inbox", source="mail", space_id=route["space_id"]))
        except CommandError as exc:
            if exc.status != 409:  # duplicates are no loss; refused and quarantined files are named on the documents
                dropped.append(f"{name}: {exc}")
    stored_mail = not made
    if not made:
        made.append(add_document(ctx.session, raw, f"{subject[:80]}.eml", "message/rfc822", "inbox", source="mail", title=subject,
                                 space_id=route["space_id"]))
    note_mail(made, msg, dropped, with_text=not stored_mail)
    for d in made:
        d.fields = {**(d.fields or {}), "mail_from": parseaddr(sender)[1], "mail_subject": subject, "mail_to": locals_[0]}
        apply(ctx.session, d, route)
    audit(ctx.session, "inbox", "inbox_receive", None, {"to": locals_[0], "documents": [d.id for d in made], "tags": route["tags"],
                                                         "unknown": route["unknown"], "dropped": len(dropped)})
    return {"documents": [d.id for d in made], **route}


# --- commands ------------------------------------------------------------------------------------------------------

class InboxSettings(s.BaseModel):
    domain: str = s.Field("", description="Domain of the mail-in addresses, e.g. docs.example.com; empty = off")
    senders: dict[str, list[str]] = s.Field({}, description="Per person id: allowed sender addresses (or @domain)")
    require_sender: bool = s.Field(True, description="Accept mail only from listed senders (strongly advised)")


class AddressIn(s.BaseModel):
    address: str = s.Field(description="An address to try, e.g. versicherng+auto+kristian@docs.example.com")


class AddressOut(s.BaseModel):
    user: str | None = s.Field(None, description="None: no person in the address; the sender then decides, or the mail is refused")
    space: str | None = None
    tags: list[str]
    unknown: list[str] = s.Field(description="Words that fit no tag: only suggested on the document")
    corrected: dict[str, str] = s.Field(description="Typos read as an existing tag")


@command("inbox.settings", "Mail-in addresses: domain and allowed senders per person", input=s.Empty, output=InboxSettings,
         method="GET", path="/inbox")
def get_settings(ctx: Context, p: s.Empty) -> InboxSettings:
    from .auth import is_admin
    cfg = {k: v for k, v in settings_of(ctx.session).items() if k in InboxSettings.model_fields}
    if ctx.user_id and not is_admin(ctx.session, ctx.user_id):  # S10: a person sees only their own allowed senders
        cfg["senders"] = {k: v for k, v in (cfg.get("senders") or {}).items() if k == ctx.user_id}
    return InboxSettings(**cfg)


@command("inbox.save", "Set the mail-in domain and the allowed senders (administration)", input=InboxSettings, output=InboxSettings,
         method="POST", path="/inbox", kind="write", admin=True, people_only=True)
def save_settings(ctx: Context, p: InboxSettings) -> InboxSettings:
    dom = p.domain.strip().lower()
    if dom and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", dom):
        raise CommandError("domain: e.g. docs.example.com")
    clean = {uid: sorted({a.strip().lower() for a in lst if re.fullmatch(r"[^@\s]*@[^@\s]+\.[^@\s]+", a.strip())}) for uid, lst in p.senders.items()}
    value = {"domain": dom, "senders": clean, "require_sender": p.require_sender}
    row = ctx.session.get(m.Setting, "inbox")
    if row is None:
        ctx.session.add(m.Setting(key="inbox", value=value))
    else:
        row.value = value
    ctx.session.flush()
    return InboxSettings(**value)


@command("inbox.try", "Show how an address is read: person, space, tags, typos, unknown words", input=AddressIn, output=AddressOut,
         method="POST", path="/inbox/try")
def try_address(ctx: Context, p: AddressIn) -> AddressOut:
    local = p.address.strip().rpartition("@")[0] or p.address.strip()
    r = parse_local(ctx.session, local)
    return AddressOut(user=r["user"], space=r["space"], tags=r["tags"], unknown=r["unknown"], corrected=r["corrected"])


def token() -> str:
    """Shared secret between Docs and its own mail receiver (both read the same secret key)."""
    import hashlib
    from .auth import _secret
    return hashlib.sha256(b"inbox:" + _secret()).hexdigest()


def token_ok(value: str | None) -> bool:
    import os
    from .tokens import ascii_equal
    return ascii_equal(value, os.environ.get("DOCS_INBOX_TOKEN") or token())


# --- intake codes: one personal link per person for the intake port -----------------------------------------------

def _codes(session) -> dict:
    row = session.get(m.Setting, "intake_codes")
    return dict(row.value) if row is not None and row.value else {}


def code_for(session, user_id: str, rotate: bool = False) -> str:
    import secrets
    codes = _codes(session)
    if rotate or user_id not in codes:
        codes[user_id] = secrets.token_urlsafe(18)
        row = session.get(m.Setting, "intake_codes")
        if row is None:
            session.add(m.Setting(key="intake_codes", value=codes))
        else:
            row.value = codes
        session.flush()
    return codes[user_id]


def user_of_code(session, code: str):
    from .auth import User
    from .tokens import ascii_equal
    for uid, c in _codes(session).items():
        if ascii_equal(c, code):
            u = session.get(User, uid)
            return u if u is not None and u.active else None
    return None


class IntakeOut(s.BaseModel):
    link: str | None = s.Field(description="Personal intake link (intake port); None when DOCS_INTAKE_URL is not set")
    code: str
    mail_domain: str = ""


@command("intake.my_link", "My personal intake link (upload only) and mail-in domain", input=s.Empty, output=IntakeOut,
         method="GET", path="/intake-link")
def my_link(ctx: Context, p: s.Empty) -> IntakeOut:
    import os
    from .auth import seed
    uid = ctx.user_id or seed(ctx.session).id
    code = code_for(ctx.session, uid)
    base = os.environ.get("DOCS_INTAKE_URL", "").rstrip("/")
    return IntakeOut(link=f"{base}/i/{code}" if base else None, code=code, mail_domain=settings_of(ctx.session)["domain"])


@command("intake.rotate", "Make a new intake link (the old one stops working)", input=s.Empty, output=IntakeOut,
         method="POST", path="/intake-link", kind="write", people_only=True)
def rotate(ctx: Context, p: s.Empty) -> IntakeOut:
    from .auth import seed
    code_for(ctx.session, ctx.user_id or seed(ctx.session).id, rotate=True)
    return my_link(ctx, s.Empty())
