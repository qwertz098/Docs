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
from typing import Any, TypeVar

from sqlalchemy import select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

T = TypeVar("T")

MAX_MESSAGE = 40 * 1024 * 1024


SHARED_DEFAULT = ["eingang", "inbox"]


def settings_of(session) -> dict:
    """The mail-in settings. Per person two lists (Kristian 2026-12-11: „Jeder Nutzer kann mehrere zulässige
    Mailadressen als Absender hinterlegen“): `own` addresses (unique across people; they say who forwards a mail) and
    `allowed` senders (external addresses or @domain, may overlap). Settings from before the split kept one list
    `senders`: it becomes `allowed`, and an address equal to the person's account e-mail also `own`."""
    row = session.get(m.Setting, "inbox")
    raw = dict(row.value) if row is not None and row.value else {}
    cfg = {"domain": "", "require_sender": True, "shared_addresses": list(SHARED_DEFAULT), **raw}
    if "allowed" not in raw:
        from .auth import User
        legacy = raw.get("senders") or {}
        cfg["allowed"] = {uid: list(lst) for uid, lst in legacy.items()}
        own = {}
        for uid, lst in legacy.items():
            u = session.get(User, uid)
            mail = (u.email or "").strip().lower() if u else ""
            if mail and mail in {a.strip().lower() for a in lst}:
                own[uid] = [mail]
        cfg["own"] = own
    cfg.setdefault("own", {})
    cfg.pop("senders", None)
    return cfg


def _store(session, cfg: dict) -> None:
    value = {k: cfg[k] for k in ("domain", "require_sender", "shared_addresses", "own", "allowed")}
    row = session.get(m.Setting, "inbox")
    if row is None:
        session.add(m.Setting(key="inbox", value=value))
    else:
        row.value = value
    session.flush()


_UMLAUTS: dict[str, str | int | None] = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}


def _fold(t: str) -> str:
    t = t.lower().translate(str.maketrans(_UMLAUTS))
    return re.sub(r"[^a-z0-9]", "", t)


def _close(word: str, candidates: dict[str, T]) -> T | None:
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
    from .auth import Space, User, personal_space, seed
    from .auth import writable as auth_writable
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
    writable = {personal_space(session, user).id} | set(auth_writable(session, user.id))  # incl. groups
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
    """The person's own addresses and allowed senders (a whole domain as "@firma.de")."""
    if not cfg.get("require_sender", True):
        return True
    allowed = {a.strip().lower() for a in [*(cfg.get("own") or {}).get(user_id, []), *(cfg.get("allowed") or {}).get(user_id, [])] if a.strip()}
    addr = parseaddr(sender)[1].lower()
    return addr in allowed or ("@" + addr.split("@")[-1]) in allowed


def sender_known(cfg: dict, sender: str) -> bool:
    """Someone's own address or allowed sender (the shared-inbox address takes mail from these)."""
    return any(sender_allowed(cfg, uid, sender) for uid in {*(cfg.get("own") or {}), *(cfg.get("allowed") or {})}) \
        or not cfg.get("require_sender", True)


def person_of(session, cfg: dict, sender: str):
    """Who forwards a mail: the active person whose own addresses contain the sender (unique across people)."""
    from .auth import User
    addr = parseaddr(sender or "")[1].lower()
    if not addr:
        return None
    for uid, lst in (cfg.get("own") or {}).items():
        if addr in {a.strip().lower() for a in lst}:
            u = session.get(User, uid)
            return u if u is not None and u.active else None
    return None


def apply(session, doc: m.Document, route: dict) -> None:
    """Put a document from mail where the address says: space, known tags; unknown words as suggestions."""
    from .masterdata import _tag_by_name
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


# --- forwarding markers: "Fwd: Stromrechnung @kristian #steuer" ---------------------------------------------------
# Kristian 2026-12-11: „Beim mailanbieter mailanfang und Betreff mit @name für Zuordnung nutzen die man beim weiterleiten
# reinschreibt“. Only honoured when the sender is someone's own address; @target only where that person may write.

_AT = re.compile(r"(?<![\w.@&])@([^\W_][\w.\-]{0,79})", re.UNICODE)
_HASH = re.compile(r"(?<![\w&#/])#([^\W_][\w\-/]{0,79})", re.UNICODE)
_QUOTE_START = re.compile(r"^\s*(>|-{2,}.*(original|forward|weitergeleitet|ursprüngliche|message|nachricht).*|begin forwarded message|"
                          r"(von|from|de|da|发件人|差出人)\s*:|on .* wrote:|am .* schrieb .*:)", re.IGNORECASE)


def _head_lines(text: str, limit: int = 5) -> tuple[list[str], int]:
    """The first non-empty lines of the mail body, before any quoted or forwarded part; and where they end."""
    lines = (text or "").splitlines()
    out, end = [], 0
    for i, line in enumerate(lines):
        if _QUOTE_START.match(line):
            break
        if line.strip():
            out.append(line)
            end = i + 1
            if len(out) >= limit:
                break
    return out, end


def markers(subject: str, text: str) -> dict:
    """@names and #tags from the subject and the beginning of the body; both come back without the markers."""
    head, end = _head_lines(text)
    names, tags = [], []
    for part in [subject or "", *head]:
        names += [x.rstrip(".-") for x in _AT.findall(part)]
        tags += [x.rstrip("-/") for x in _HASH.findall(part)]

    def strip(t: str) -> str:
        return re.sub(r"[ \t]{2,}", " ", _HASH.sub("", _AT.sub("", t))).strip()
    lines = (text or "").splitlines()
    body = "\n".join([strip(x) for x in lines[:end]] + lines[end:]).strip() if (names or tags) else (text or "")
    return {"names": list(dict.fromkeys(n for n in names if n)), "tags": list(dict.fromkeys(t for t in tags if t)),
            "subject": strip(subject or "") if (names or tags) else (subject or ""), "text": body}


def resolve_target(session, names: list[str]) -> tuple[Any, str | None]:
    """The one space the @names mean (a person's personal space or an entity), typo-tolerant; (None, reason) when
    unknown, ambiguous or pointing at more than one target."""
    from .auth import Space, User, personal_space
    cands: dict[str, list] = {}
    for u in session.scalars(select(User).where(User.active.is_(True))):
        sp = personal_space(session, u)
        for k in {_fold(u.login), _fold(u.name)}:
            cands.setdefault(k, []).append(sp)
    for sp in session.scalars(select(Space).where(Space.kind == "entity")):
        cands.setdefault(_fold(sp.name), []).append(sp)
    found = {}
    for name in names:
        w = _fold(name)
        hits = cands.get(w)
        if not hits:
            close = difflib.get_close_matches(w, list(cands), n=2, cutoff=0.8 if len(w) >= 6 else 0.75) if len(w) >= 4 else []
            if len(close) > 1 and difflib.SequenceMatcher(None, w, close[0]).ratio() - difflib.SequenceMatcher(None, w, close[1]).ratio() < 0.1:
                return None, "ambiguous"
            hits = cands.get(close[0]) if close else None
        if not hits:
            return None, "unknown"
        if len({h.id for h in hits}) > 1:
            return None, "ambiguous"
        found[hits[0].id] = hits[0]
    if len(found) != 1:
        return None, "ambiguous" if found else "unknown"
    return next(iter(found.values())), None


def tag_words(session, words: list[str]) -> dict:
    """Words read as existing tags (typos forgiven); the rest only as suggestions."""
    tags = {_fold(t.name): t for t in session.scalars(select(m.Tag))}
    found, unknown, corrected = [], [], {}
    for word in words:
        t = _close(word, tags)
        if t is not None:
            found.append(t.name)
            if _fold(t.name) != _fold(word):
                corrected[word] = t.name
        else:
            unknown.append(word)
    return {"tags": list(dict.fromkeys(found)), "unknown": unknown, "corrected": corrected}


def shared_on(cfg: dict) -> bool:
    return bool(cfg.get("shared_addresses"))


def is_shared_local(cfg: dict, local: str | None) -> bool:
    parts = [p for p in re.split(r"[+]", (local or "").strip().lower()) if p]
    return bool(parts) and parts[-1] in {a.strip().lower() for a in cfg.get("shared_addresses") or []}


def plan(session, cfg: dict, msg, sender: str, local: str | None) -> dict:
    """Where a mail goes. Precedence: an explicit @marker (from someone's own address, only into a space that person
    may write) > the person in the address > the shared-inbox address. Result keys: `how` (marker | address | shared |
    refuse | none), `space_id`, `route` (True: the letter decides, "hold": shared inbox without auto-assignment),
    `recipient`, `tags`/`unknown`/`corrected`, `user_id`, `why`, plus the cleaned `subject` and `text`."""
    from .auth import writable
    from . import routing
    subject = (msg["Subject"] or "").strip()
    mk = markers(subject, mail_text(msg))
    forwarder = person_of(session, cfg, sender)
    names, mtags = (mk["names"], mk["tags"]) if forwarder is not None else ([], [])
    out: dict[str, Any] = {"how": "none", "space_id": None, "route": False, "recipient": None, "tags": [], "unknown": [], "corrected": {},
           "user_id": forwarder.id if forwarder else None, "why": None, "subject": mk["subject"] if forwarder else subject,
           "text": mk["text"] if forwarder else mail_text(msg), "markers": names}
    if mtags:
        out.update(tag_words(session, mtags))
    if names and forwarder is not None:  # names are only read from a known forwarder
        target, why = resolve_target(session, names)
        if target is not None and target.id in writable(session, forwarder.id):
            out.update(how="marker", space_id=target.id,
                       recipient={"space_id": target.id, "name": target.name, "kind": "person" if target.kind == "personal" else "entity",
                                  "sure": True, "by": "marker", "candidates": []})
            return out
        why = why or "not_allowed"
        if shared_on(cfg):
            out.update(how="shared", space_id=routing.inbox_space(session, create=True).id, route="hold", why=why)
        else:
            out.update(how="refuse", why=why)
        return out
    if local and is_shared_local(cfg, local) and shared_on(cfg):
        if not sender_known(cfg, sender):
            out.update(how="refuse", why="sender")
            return out
        extra = [p for p in re.split(r"[+]", local) if p][:-1]
        if extra:
            r = tag_words(session, extra)
            out["tags"] = list(dict.fromkeys(out["tags"] + r["tags"]))
            out["unknown"] = list(dict.fromkeys(out["unknown"] + r["unknown"]))
            out["corrected"] = {**out["corrected"], **r["corrected"]}
        out.update(how="shared", space_id=routing.inbox_space(session, create=True).id, route=True)
        return out
    if local:
        r = parse_local(session, local, sender, cfg)
        if r["user_id"] is None:
            out.update(how="refuse", why="no_person")
        elif not sender_allowed(cfg, r["user_id"], sender):
            out.update(how="refuse", why="sender")
        else:
            out.update(how="address", space_id=r["space_id"], user_id=r["user_id"], tags=list(dict.fromkeys(r["tags"] + out["tags"])),
                       unknown=list(dict.fromkeys(r["unknown"] + out["unknown"])), corrected={**r["corrected"], **out["corrected"]},
                       user=r["user"], space=r["space"])
    return out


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


def note_mail(docs: list, msg, dropped: list[str], with_text: bool, text: str | None = None) -> None:
    """W7: what did not arrive is said on the documents of a mail ("2 attachments not taken: …"), and the mail's own
    text is kept as a note when only the attachments are stored."""
    lines = []
    if dropped:
        lines.append(f"{len(dropped)} attachment(s) not taken: " + "; ".join(dropped))
    if with_text:
        text = mail_text(msg) if text is None else text
        if text:
            lines.append("Mail text:\n" + text[:5000])
    if not lines:
        return
    for d in docs:
        d.note = "\n\n".join(x for x in [d.note, *lines] if x)


def receive(ctx: Context, raw: bytes, envelope_from: str | None = None, envelope_to: list[str] | None = None) -> dict:
    """One message from the own receiver: decide where it goes (markers, address, shared inbox, see `plan`), check the
    sender, store attachments (or the mail)."""
    from .filing import add_document
    from .auditlog import audit
    if len(raw) > MAX_MESSAGE:
        raise CommandError("The message is too large.", 413)
    cfg = settings_of(ctx.session)
    msg = email.message_from_bytes(raw, policy=policy.default)
    locals_ = [a.rpartition("@")[0] for a in (envelope_to or []) if a.lower().endswith("@" + cfg["domain"].lower())] or addresses_for(cfg, msg)
    if not cfg["domain"] or not locals_:
        raise CommandError("Not for this inbox.", 404)
    sender = envelope_from or (msg["From"] or "")
    route = plan(ctx.session, cfg, msg, sender, locals_[0])
    if route["how"] in ("refuse", "none"):
        audit(ctx.session, "inbox", "inbox_reject", None, {"from": parseaddr(sender)[1], "to": locals_[0], "why": route["why"] or "no person",
                                                            "markers": route["markers"]})
        ctx.session.commit()
        if route["why"] == "sender":
            raise CommandError("Sender not allowed for this address.", 403, code="sender")
        if route["why"] in ("ambiguous", "unknown", "not_allowed"):
            raise CommandError("The @name in the mail is unclear or not allowed for this sender.", 403, code="marker_refused")
        raise CommandError("No person found in the address.", 403, code="no_person")
    subject = (route["subject"] or "(ohne Betreff)").strip()[:250]
    made, dropped = [], []
    kw = {"space_id": route["space_id"], "route": route["route"], "recipient": route["recipient"]}
    for i, att in enumerate(msg.iter_attachments(), 1):
        payload = att.get_payload(decode=True)
        data = payload if isinstance(payload, bytes) else b""
        if not data:
            continue
        name = att.get_filename() or f"anhang{i}"
        try:
            made.append(add_document(ctx.session, data, name, att.get_content_type(), "inbox", source="mail", **kw))
        except CommandError as exc:
            if exc.status != 409:  # duplicates are no loss; refused and quarantined files are named on the documents
                dropped.append(f"{name}: {exc}")
    stored_mail = not made
    if not made:
        made.append(add_document(ctx.session, raw, f"{subject[:80]}.eml", "message/rfc822", "inbox", source="mail", title=subject, **kw))
    note_mail(made, msg, dropped, with_text=not stored_mail, text=route["text"])
    for d in made:
        d.fields = {**(d.fields or {}), "mail_from": parseaddr(sender)[1], "mail_subject": subject, "mail_to": locals_[0]}
        apply(ctx.session, d, {**route, "space_id": None})
    audit(ctx.session, "inbox", "inbox_receive", None, {"to": locals_[0], "how": route["how"], "documents": [d.id for d in made],
                                                         "tags": route["tags"], "unknown": route["unknown"], "dropped": len(dropped)})
    return {"documents": [d.id for d in made], "how": route["how"], "user": route.get("user"), "space": route.get("space"),
            "space_id": made[0].space_id if made else None, "tags": route["tags"], "unknown": route["unknown"], "corrected": route["corrected"]}


# --- commands ------------------------------------------------------------------------------------------------------

class InboxSettings(s.BaseModel):
    domain: str = s.Field("", description="Domain of the mail-in addresses, e.g. docs.example.com; empty = off")
    require_sender: bool = s.Field(True, description="Accept mail only from listed senders (strongly advised)")
    shared_addresses: list[str] = s.Field(SHARED_DEFAULT, description="Local parts that go to the shared inbox (eingang@…, inbox@…); "
                                                                       "empty = no shared-inbox address")
    own: dict[str, list[str]] = s.Field({}, description="Per person id: own mail addresses (unique across people; who forwards)")
    allowed: dict[str, list[str]] = s.Field({}, description="Per person id: allowed external senders (addresses or @domain)")
    senders: dict[str, list[str]] | None = s.Field(None, description="Old single list per person; saved as allowed senders")


class SendersIn(s.BaseModel):
    user_id: str | None = s.Field(None, description="Whose lists (administrators: anyone; others: only their own)")
    own: list[str] = s.Field([], description="Own mail addresses (each belongs to one person only)")
    allowed: list[str] = s.Field([], description="Allowed senders: addresses or a whole domain as @firma.de")


class SendersOut(s.BaseModel):
    user_id: str
    own: list[str]
    allowed: list[str]


class AddressIn(s.BaseModel):
    address: str = s.Field(description="An address to try, e.g. versicherng+auto+kristian@docs.example.com")


class AddressOut(s.BaseModel):
    user: str | None = s.Field(None, description="None: no person in the address; the sender then decides, or the mail is refused")
    space: str | None = None
    tags: list[str]
    unknown: list[str] = s.Field(description="Words that fit no tag: only suggested on the document")
    corrected: dict[str, str] = s.Field(description="Typos read as an existing tag")


_ADDR = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_ALLOWED = re.compile(r"[^@\s]*@[^@\s]+\.[^@\s]+")


def _clean_own(lst: list[str]) -> list[str]:
    out = sorted({a.strip().lower() for a in lst if a.strip()})
    bad = [a for a in out if not _ADDR.fullmatch(a)]
    if bad:
        raise CommandError(f"Not a mail address: {bad[0]} (own addresses are full addresses, no @domain).", 400, code="bad_address")
    return out


def _clean_allowed(lst: list[str]) -> list[str]:
    return sorted({a.strip().lower() for a in lst if _ALLOWED.fullmatch(a.strip())})


def _check_unique(cfg: dict, user_id: str, own: list[str]) -> None:
    for uid, lst in (cfg.get("own") or {}).items():
        if uid == user_id:
            continue
        taken = set(own) & {a.lower() for a in lst}
        if taken:
            raise CommandError(f"{sorted(taken)[0]} is already the own address of another person; each own address belongs to one "
                               "person (it tells Docs who forwards a mail).", 409, code="own_address_taken")


def _visible(ctx: Context, cfg: dict) -> InboxSettings:
    from .auth import is_admin
    out = {k: cfg[k] for k in ("domain", "require_sender", "shared_addresses", "own", "allowed")}
    if ctx.user_id and not is_admin(ctx.session, ctx.user_id):  # S10: a person sees only their own lists
        out["own"] = {k: v for k, v in (cfg.get("own") or {}).items() if k == ctx.user_id}
        out["allowed"] = {k: v for k, v in (cfg.get("allowed") or {}).items() if k == ctx.user_id}
    return InboxSettings(**out)


@command("inbox.settings", "Mail-in addresses: domain, shared-inbox address, own addresses and allowed senders per person",
         input=s.Empty, output=InboxSettings, method="GET", path="/inbox")
def get_settings(ctx: Context, p: s.Empty) -> InboxSettings:
    return _visible(ctx, settings_of(ctx.session))


@command("inbox.save", "Set the mail-in domain, the shared-inbox address and everyone's lists (administration)", input=InboxSettings,
         output=InboxSettings, method="POST", path="/inbox", kind="write", admin=True, people_only=True)
def save_settings(ctx: Context, p: InboxSettings) -> InboxSettings:
    dom = p.domain.strip().lower()
    if dom and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", dom):
        raise CommandError("domain: e.g. docs.example.com")
    cfg = settings_of(ctx.session)
    shared = sorted({a.strip().lower() for a in p.shared_addresses if re.fullmatch(r"[a-z0-9._-]{1,64}", a.strip().lower())})
    allowed = {**(cfg.get("allowed") or {}), **{uid: _clean_allowed(v) for uid, v in (p.allowed or {}).items()},
               **{uid: _clean_allowed(v) for uid, v in (p.senders or {}).items()}}
    own = {**(cfg.get("own") or {})}
    for uid, lst in (p.own or {}).items():
        own[uid] = _clean_own(lst)
    seen: dict[str, str] = {}
    for uid, lst in own.items():
        for a in lst:
            if a in seen and seen[a] != uid:
                raise CommandError(f"{a} is the own address of two people; each own address belongs to one person.", 409,
                                   code="own_address_taken")
            seen[a] = uid
    cfg.update(domain=dom, require_sender=p.require_sender, shared_addresses=shared, own=own, allowed=allowed)
    _store(ctx.session, cfg)
    return _visible(ctx, cfg)


@command("inbox.senders_save", "My own mail addresses and allowed senders (administrators may set anyone's)", input=SendersIn,
         output=SendersOut, method="POST", path="/inbox/senders", kind="write", people_only=True)
def save_senders(ctx: Context, p: SendersIn) -> SendersOut:
    from .auth import User, is_admin, seed
    from .auditlog import audit
    me = ctx.user_id or seed(ctx.session).id
    uid = p.user_id or me
    if uid != me and not is_admin(ctx.session, me):
        raise CommandError("Only an administrator may change someone else's senders.", 403, code="admin_required")
    if ctx.session.get(User, uid) is None:
        raise CommandError("Person not found.", 404)
    cfg = settings_of(ctx.session)
    own = _clean_own(p.own)
    _check_unique(cfg, uid, own)
    cfg["own"] = {**(cfg.get("own") or {}), uid: own}
    cfg["allowed"] = {**(cfg.get("allowed") or {}), uid: _clean_allowed(p.allowed)}
    _store(ctx.session, cfg)
    audit(ctx.session, ctx.actor, "inbox_senders", None, {"user": uid, "own": len(own), "allowed": len(cfg["allowed"][uid])})
    return SendersOut(user_id=uid, own=own, allowed=cfg["allowed"][uid])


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
