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
import re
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
    cfg.setdefault("pending", {})
    cfg.setdefault("secret", {})
    cfg.pop("senders", None)
    # a person's account e-mail is always theirs (third review M3): as someone else's own address it counts for nobody
    accounts = account_mails(session)
    cfg["own"] = {uid: [a for a in lst if accounts.get(a.strip().lower(), uid) == uid] for uid, lst in cfg["own"].items()}
    return cfg


def account_mails(session) -> dict[str, str]:
    """Account e-mail (lower case) → person id."""
    from .auth import User
    return {u.email.strip().lower(): u.id for u in session.scalars(select(User).where(User.email.is_not(None))) if (u.email or "").strip()}


def _drop_from_others(cfg: dict, addresses, uid: str) -> None:
    """Addresses that just became `uid`'s own are no longer waiting for anybody else (fourth review): the other people's
    pending lists forget them at this moment. (An address added later by someone else still waits, never confirmable,
    so the answer never tells whose an address is – third review M3.)"""
    gone = {a.strip().lower() for a in addresses}
    cfg["pending"] = {k: kept for k, lst in (cfg.get("pending") or {}).items()
                      if (kept := [a for a in lst if k == uid or a.lower() not in gone])}


def _store(session, cfg: dict) -> None:
    value = {k: cfg[k] for k in ("domain", "require_sender", "shared_addresses", "own", "allowed", "pending", "secret")}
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
    if parts and cfg is not None and (owner := secret_owner(cfg, parts[-1])) is not None:  # exact, never a near match
        user = session.get(User, owner)
        user = user if user is not None and user.active else None
        parts = parts[:-1]
    elif parts and (hit := _close(parts[-1], users)) is not None:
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


def person_of(session, cfg: dict, sender: str, local: str | None = None):
    """Who forwards a mail: the active person whose confirmed own addresses contain the sender (unique across people).
    A person who asked for it (S15: sender addresses can be forged) is only taken as the forwarder of mails sent to
    their secret personal address."""
    from .auth import User
    addr = parseaddr(sender or "")[1].lower()
    if not addr:
        return None
    for uid, lst in (cfg.get("own") or {}).items():
        if addr in {a.strip().lower() for a in lst}:
            u = session.get(User, uid)
            if u is None or not u.active:
                return None
            sec = (cfg.get("secret") or {}).get(uid) or {}
            if sec.get("only") and secret_owner(cfg, ([p for p in re.split(r"[+]", local or "") if p] or [""])[-1]) != uid:
                return None
            return u
    return None


def secret_owner(cfg: dict, part: str | None) -> str | None:
    """The person whose secret mail-in address this local part is (exact match, case-insensitive)."""
    w = (part or "").strip().lower()
    if not w:
        return None
    return next((uid for uid, sec in (cfg.get("secret") or {}).items() if (sec or {}).get("local") == w), None)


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
# `#Name=Wert` sets a custom field, `#korrespondent=…`/`#dokumentart=…` the correspondent or type (given.py; owner
# 2026-12-14): the value runs to the next blank, or is quoted ("…", „…“, “…”). Read before the #tags, so the name never
# becomes a tag.
_FIELD = re.compile(r'(?<![\w&#/])#([^\W_][\w\-]{0,79})=(?:"([^"\n]{0,300})"|„([^“”\n]{0,300})[“”]|“([^”\n]{0,300})”|(\S{0,300}))', re.UNICODE)
_QUOTE_START = re.compile(r"^\s*(>|-{2,}.*(original|forward|weitergeleitet|ursprüngliche|message|nachricht).*|begin forwarded message|"
                          r"(von|from|de|da|发件人|差出人)\s*:|on .* wrote:|am .* schrieb .*:)", re.IGNORECASE)


QUOTE_LOOK = 300  # characters of a line that can start a quote ("-----Original Message-----"): a line of 100,000 dashes
# took hours with `-{2,}.*(original|…)` (ReDoS sweep after fable review 6b)


def _head_lines(text: str, limit: int = 5) -> tuple[list[str], int]:
    """The first non-empty lines of the mail body, before any quoted or forwarded part; and where they end."""
    lines = (text or "").splitlines()
    out, end = [], 0
    for i, line in enumerate(lines):
        if _QUOTE_START.match(line[:QUOTE_LOOK]):
            break
        if line.strip():
            out.append(line)
            end = i + 1
            if len(out) >= limit:
                break
    return out, end


# `#mail` is no tag but an instruction (owner 2026-12-13: „nur der Mail-Tag, der ist natürlich so“): keep the mail itself
# as a document too, also where a mailbox stores only attachments. Exactly this word (any case), no typos, no
# translations; it never becomes or matches a tag.
MAIL_MARKER = "mail"


def markers(subject: str, text: str) -> dict:
    """@names, #tags and #Name=Wert from the subject and the beginning of the body; all come back without the markers.
    `mail`: the control marker #mail was there (it is not among the tags); `fields`: [(name, value)] (#tag=… and
    #schlagwort=… are tags)."""
    from .given import target_of
    head, end = _head_lines(text)
    names, tags, fields = [], [], []
    for part in [subject or "", *head]:
        for x in _FIELD.finditer(part):
            name, value = x.group(1), next((v for v in x.groups()[1:] if v is not None), "")
            if x.group(5) is not None:  # unquoted: up to the blank, without a sentence's end ("#Jahr=2026.") or a stray quote
                value = value.strip('"„“”').rstrip(".,;:!?")
            if target_of(name) == "tag":
                tags.append(value)
            else:
                fields.append((name, value))
        part = _FIELD.sub(" ", part)
        names += [x.rstrip(".-") for x in _AT.findall(part)]
        tags += [x.rstrip("-/") for x in _HASH.findall(part)]
    keep = any(t.lower() == MAIL_MARKER for t in tags)
    tags = [t for t in tags if t.lower() != MAIL_MARKER]

    def strip(t: str) -> str:
        return re.sub(r"[ \t]{2,}", " ", _HASH.sub("", _AT.sub("", _FIELD.sub("", t)))).strip()
    found = bool(names or tags or keep or fields)
    lines = (text or "").splitlines()
    body = "\n".join([strip(x) for x in lines[:end]] + lines[end:]).strip() if found else (text or "")
    return {"names": list(dict.fromkeys(n for n in names if n)), "tags": list(dict.fromkeys(t for t in tags if t)),
            "subject": strip(subject or "") if found else (subject or ""), "text": body, "mail": keep, "fields": fields}


def drop_mail_marker(subject: str) -> str:
    """The subject without #mail (only that marker), for a mail whose other markers decided nothing."""
    return re.sub(r"[ \t]{2,}", " ", _HASH.sub(lambda x: "" if x.group(1).rstrip("-/").lower() == MAIL_MARKER else x.group(0), subject or "")).strip()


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
    `recipient`, `tags`/`unknown`/`corrected`, `user_id`, `why`, `refused` (why an @name decided nothing), `keep_mail`
    (#mail from a known forwarder: keep the mail itself too), plus the cleaned `subject` and `text`. An unclear or forbidden @name never sends a mail to the shared inbox unless it was
    addressed there: the person in the address keeps it, with a note."""
    from .auth import writable
    from . import routing
    subject = (msg["Subject"] or "").strip()
    mk = markers(subject, mail_text(msg))
    forwarder = person_of(session, cfg, sender, local)
    names, mtags = (mk["names"], mk["tags"]) if forwarder is not None else ([], [])
    out: dict[str, Any] = {"how": "none", "space_id": None, "route": False, "recipient": None, "tags": [], "unknown": [], "corrected": {},
           "user_id": forwarder.id if forwarder else None, "why": None, "subject": mk["subject"] if forwarder else subject,
           "text": mk["text"] if forwarder else mail_text(msg), "markers": names,
           "keep_mail": bool(mk["mail"] and forwarder is not None),  # #mail: same sender rule as the other markers
           "fields": mk["fields"] if forwarder is not None else [], "given_by": forwarder.id if forwarder else None}
    if mtags:
        out.update(tag_words(session, mtags))
    if names and forwarder is not None:  # names are only read from a known forwarder
        target, why = resolve_target(session, names)
        if target is not None and target.id in writable(session, forwarder.id):
            out.update(how="marker", space_id=target.id,
                       recipient={"space_id": target.id, "name": target.name, "kind": "person" if target.kind == "personal" else "entity",
                                  "sure": True, "by": "marker", "candidates": []})
            return out
        # unclear or not allowed (third review M1): the @name decides nothing, the document says so; the shared inbox
        # only when the mail went to the shared-inbox address, otherwise the person in the address keeps it
        out["refused"] = why or "not_allowed"
        if local and is_shared_local(cfg, local) and shared_on(cfg):
            out.update(how="shared", space_id=routing.inbox_space(session, create=True).id, route="hold", why=out["refused"])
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
            out.update(how="refuse", why=out.get("refused") or "no_person")
        elif not sender_allowed(cfg, r["user_id"], sender):
            out.update(how="refuse", why="sender")
        else:
            out.update(how="address", space_id=r["space_id"], user_id=r["user_id"], tags=list(dict.fromkeys(r["tags"] + out["tags"])),
                       unknown=list(dict.fromkeys(r["unknown"] + out["unknown"])), corrected={**r["corrected"], **out["corrected"]},
                       user=r["user"], space=r["space"])
    elif out.get("refused"):
        out["why"] = out["refused"]
    return out


def marker_note(route: dict, lang: str = "en") -> str | None:
    """The note on a document whose @name was unclear or not allowed (it was filed without it), in `lang`."""
    from .notify import text
    if not route.get("refused") or not route.get("markers"):
        return None
    return text("marker_note", lang, "@" + ", @".join(route["markers"]))


def apply_given(ctx: Context, docs: list, route: dict) -> list[dict]:
    """The #Name=Wert markers of a mail on its documents (given.py: correspondent, type, custom fields; choices added
    as the forwarder may); what was not set is said in a note on each document, as for an unclear @name."""
    from . import given
    from .notify import text
    g = given.from_markers(route.get("fields") or [])
    if not docs or not (g or g.warnings):
        return []
    warnings = given.apply(ctx, docs, g, source="mail", person=route.get("given_by"), tags=False)
    if warnings:
        names = ", ".join(dict.fromkeys("#" + (w.get("field") or "?") for w in warnings))
        for d in docs:
            why = text("given_note", note_lang(ctx.session, d.space_id, route.get("user_id")), names)
            d.note = "\n\n".join(x for x in [d.note, why] if x)
    return warnings


def note_lang(session, space_id: str | None, user_id: str | None) -> str:
    """Language of whoever reads a note: the owner of the personal space the document is in, else the person the mail
    came from, else the installation's language."""
    from .auth import Space
    from .notify import lang_of
    space = session.get(Space, space_id) if space_id else None
    return lang_of(session, (space.owner_id if space is not None and space.owner_id else None) or user_id)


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
    sender, store the attachments (without any, the mail; with #mail, both; an original forwarded as an attachment as
    the mail, mailparts.py), linked as one group."""
    from .filing import add_document
    from .auditlog import audit
    if len(raw) > MAX_MESSAGE:
        raise CommandError("The message is too large.", 413)
    cfg = settings_of(ctx.session)
    from . import mailparts
    msg, problem = mailparts.parse(raw)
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
    kw = {"space_id": route["space_id"], "route": route["route"], "recipient": route["recipient"]}
    dropped: list[str] = []
    # the attachments; the mail itself too with #mail, or an original mail forwarded as an attachment in its place
    delivery = mailparts.split(msg, raw, subject, keep=route["keep_mail"], label="anhang", problem=problem)
    dropped += delivery.dropped

    def add(f: mailparts.File, title: str | None):
        try:
            return add_document(ctx.session, f.data, f.name, f.content_type, "inbox", source="mail", title=title, **kw)
        except CommandError as exc:
            if exc.status != 409:  # duplicates are no loss; refused and quarantined files are named on the documents
                dropped.append(f"{f.name}: {exc}")
            return None
    mailparts.store(delivery, add)
    if not delivery.docs:  # nothing else came in: the mail itself (a duplicate of a stored mail is refused, as before)
        delivery.groups.insert(0, mailparts.Group(subject=subject, docs=[(add_document(
            ctx.session, raw, f"{subject[:80]}.eml", "message/rfc822", "inbox", source="mail", title=subject, **kw), "mail")]))
    made = [d for d, _, _ in delivery.docs]
    stored_mail = any(part == "mail" and not g.original for _, part, g in delivery.docs)
    note_mail(made, msg, dropped, with_text=not stored_mail, text=route["text"])
    for d in made:
        if (why := marker_note(route, note_lang(ctx.session, d.space_id, route.get("user_id")))) is not None:
            d.note = "\n\n".join(x for x in [d.note, why] if x)
    for d, part, g in delivery.docs:
        d.fields = {**(d.fields or {}), **mailparts.fields(g, part, parseaddr(sender)[1], subject), "mail_to": locals_[0]}
        apply(ctx.session, d, {**route, "space_id": None})
    apply_given(ctx, [d for d, _, _ in delivery.docs], route)
    mailparts.link(ctx.session, delivery)
    audit(ctx.session, "inbox", "inbox_receive", None, {"to": locals_[0], "how": route["how"], "documents": [d.id for d in made],
                                                         "tags": route["tags"], "unknown": route["unknown"], "dropped": len(dropped),
                                                         **({"fields": [n for n, _ in route["fields"]]} if route.get("fields") else {})})
    return {"documents": [d.id for d in made], "how": route["how"], "user": route.get("user"), "space": route.get("space"),
            "space_id": made[0].space_id if made else None, "tags": route["tags"], "unknown": route["unknown"], "corrected": route["corrected"]}


# --- commands ------------------------------------------------------------------------------------------------------

class InboxSettings(s.BaseModel):
    domain: str = s.Field("", description="Domain of the mail-in addresses, e.g. docs.example.com; empty = off")
    require_sender: bool = s.Field(True, description="Accept mail only from listed senders (strongly advised)")
    shared_addresses: list[str] = s.Field(SHARED_DEFAULT, description="Local parts that go to the shared inbox (eingang@…, inbox@…); "
                                                                       "empty = no shared-inbox address")
    own: dict[str, list[str]] = s.Field({}, description="Per person id: confirmed own mail addresses (unique across people; who "
                                                         "forwards). Set by an administrator: confirmed at once")
    allowed: dict[str, list[str]] = s.Field({}, description="Per person id: allowed external senders (addresses or @domain)")
    senders: dict[str, list[str]] | None = s.Field(None, description="Old single list per person; saved as allowed senders")
    pending: dict[str, list[str]] = s.Field({}, description="Per person id: own addresses waiting for confirmation (read only)")


class SendersIn(s.BaseModel):
    user_id: str | None = s.Field(None, description="Whose lists (administrators: anyone; others: only their own)")
    own: list[str] = s.Field([], description="Own mail addresses (each belongs to one person only). A new one counts only once "
                                             "confirmed: by a link sent to it (outgoing mail set up) or by an administrator")
    allowed: list[str] = s.Field([], description="Allowed senders: addresses or a whole domain as @firma.de")


class SendersOut(s.BaseModel):
    user_id: str
    own: list[str] = s.Field(description="Confirmed own addresses")
    allowed: list[str]
    pending: list[str] = s.Field([], description="Own addresses waiting for confirmation")
    confirm_by: str = s.Field("admin", description="How pending addresses get confirmed: mail (a link was sent) | admin")


class ConfirmIn(s.BaseModel):
    token: str = s.Field(description="The token from the confirmation link")


class ApproveIn(s.BaseModel):
    user_id: str
    address: str
    accept: bool = s.Field(True, description="True: confirm the address as the person's own; False: drop it")


class SecretIn(s.BaseModel):
    enabled: bool = s.Field(True, description="Have a secret personal mail-in address")
    only: bool = s.Field(False, description="Honour @name/#tag markers only on mails to the secret address (S15: sender "
                                            "addresses can be forged)")
    rotate: bool = s.Field(False, description="Make a new secret address (the old one stops working)")


class SecretOut(s.BaseModel):
    local: str | None = s.Field(None, description="Local part of the secret address, e.g. anna.k7x2m9")
    address: str | None = s.Field(None, description="The full address (None while no mail-in domain is set)")
    only: bool = False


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
    bad = [a for a in out if len(a) > 254 or not _ADDR.fullmatch(a)]  # the length first: no quadratic match on a long entry
    if bad:
        raise CommandError(f"Not a mail address: {bad[0][:80]} (own addresses are full addresses, no @domain).", 400, code="bad_address")
    return out


def _clean_allowed(lst: list[str]) -> list[str]:
    return sorted({a.strip().lower() for a in lst if len(a.strip()) <= 254 and _ALLOWED.fullmatch(a.strip())})


def _taken_by(session, cfg: dict, address: str, user_id: str) -> str | None:
    """Another person this address belongs to: their confirmed own address or their account e-mail."""
    a = address.strip().lower()
    acc = account_mails(session).get(a)
    if acc is not None and acc != user_id:
        return acc
    return next((uid for uid, lst in (cfg.get("own") or {}).items() if uid != user_id and a in {x.lower() for x in lst}), None)


def _check_unique(session, cfg: dict, user_id: str, own: list[str]) -> None:
    """Administrators: an address that is someone else's own address or account e-mail is refused."""
    for a in own:
        if _taken_by(session, cfg, a, user_id) is not None:
            raise CommandError(f"{a} is already the own address or account e-mail of another person; each own address belongs to "
                               "one person (it tells Docs who forwards a mail).", 409, code="own_address_taken")


def _mail_out() -> bool:
    import os
    return bool(os.environ.get("DOCS_SMTP_HOST", "").strip())


def _addr_hash(address: str) -> str:
    import hashlib
    return hashlib.sha256(address.strip().lower().encode()).hexdigest()[:32]


CONFIRM_DAYS = 3


def confirm_link(user_id: str, address: str) -> str:
    from .notify import base_url
    from .tokens import sign
    return f"{base_url()}/settings/sources?confirm=" + sign("own_address", user_id, _addr_hash(address), seconds=CONFIRM_DAYS * 86400)


def _send_confirmation(session, user_id: str, address: str) -> None:
    from .auth import User
    from .workflows import send_mail
    import logging
    u = session.get(User, user_id)
    who = u.name if u else "?"
    try:
        send_mail(address, "Docs: confirm your mail address / Mail-Adresse bestätigen",
                  f"{who} wants to use this address as an own address in Docs (mails from it may then assign documents).\n"
                  f"Confirm while signed in as {who} (valid {CONFIRM_DAYS} days):\n{confirm_link(user_id, address)}\n\n"
                  "If this was not you, ignore this mail: nothing changes.\n\n"
                  f"{who} möchte diese Adresse in Docs als eigene Adresse nutzen. Bestätigen (angemeldet als {who}, "
                  f"{CONFIRM_DAYS} Tage gültig):\n{confirm_link(user_id, address)}\nWaren Sie das nicht, ignorieren Sie diese Mail.")
    except Exception as exc:  # noqa: BLE001  the address stays pending; an administrator can still confirm it
        logging.getLogger("docs.inbox").warning("confirmation mail: %s", exc)


def _visible(ctx: Context, cfg: dict) -> InboxSettings:
    from .auth import is_admin
    out = {k: cfg[k] for k in ("domain", "require_sender", "shared_addresses", "own", "allowed", "pending")}
    if ctx.user_id and not is_admin(ctx.session, ctx.user_id):  # S10: a person sees only their own lists
        for k in ("own", "allowed", "pending"):
            out[k] = {uid: v for uid, v in (cfg.get(k) or {}).items() if uid == ctx.user_id}
    return InboxSettings(**out)


@command("inbox.settings", "Mail-in addresses: domain, shared-inbox address, own addresses and allowed senders per person",
         input=s.Empty, output=InboxSettings, method="GET", path="/inbox")
def get_settings(ctx: Context, p: s.Empty) -> InboxSettings:
    return _visible(ctx, settings_of(ctx.session))


@command("inbox.save", "Set the mail-in domain, the shared-inbox address and everyone's lists (administration)", input=InboxSettings,
         output=InboxSettings, method="POST", path="/inbox", kind="write", admin=True, people_only=True)
def save_settings(ctx: Context, p: InboxSettings) -> InboxSettings:
    dom = p.domain.strip().lower()
    if dom and (len(dom) > 253 or not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", dom)):
        raise CommandError("domain: e.g. docs.example.com")
    cfg = settings_of(ctx.session)
    shared = sorted({a.strip().lower() for a in p.shared_addresses if re.fullmatch(r"[a-z0-9._-]{1,64}", a.strip().lower())})
    allowed = {**(cfg.get("allowed") or {}), **{uid: _clean_allowed(v) for uid, v in (p.allowed or {}).items()},
               **{uid: _clean_allowed(v) for uid, v in (p.senders or {}).items()}}
    own = {**(cfg.get("own") or {})}
    for uid, lst in (p.own or {}).items():
        own[uid] = _clean_own(lst)
    seen: dict[str, str] = {}
    accounts = account_mails(ctx.session)
    for uid, lst in own.items():
        for a in lst:
            if (a in seen and seen[a] != uid) or accounts.get(a, uid) != uid:
                raise CommandError(f"{a} is the own address or account e-mail of another person; each own address belongs to one "
                                   "person.", 409, code="own_address_taken")
            seen[a] = uid
    pending = {uid: [a for a in lst if a not in own.get(uid, [])] for uid, lst in (cfg.get("pending") or {}).items()}
    before = cfg.get("own") or {}
    for uid, lst in own.items():
        tmp = {"pending": pending}
        _drop_from_others(tmp, set(lst) - set(before.get(uid, [])), uid)
        pending = tmp["pending"]
    cfg.update(domain=dom, require_sender=p.require_sender, shared_addresses=shared, own=own, allowed=allowed,
               pending={k: v for k, v in pending.items() if v})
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
    wanted = _clean_own(p.own)
    trusted = ctx.user_id is None or is_admin(ctx.session, me)  # an administrator's word (or the sole user) confirms
    u = ctx.session.get(User, uid)
    account = (u.email or "").strip().lower() if u else ""
    had = set((cfg.get("own") or {}).get(uid, []))
    was_pending = set((cfg.get("pending") or {}).get(uid, []))
    if trusted:
        _check_unique(ctx.session, cfg, uid, wanted)
        own, pending = wanted, []
    else:  # third review M3: a new address counts only once confirmed; the answer never says whose an address is
        own = [a for a in wanted if a in had or (a == account and _taken_by(ctx.session, cfg, a, uid) is None)]
        pending = [a for a in wanted if a not in own]
        for a in pending:
            if a not in was_pending and _mail_out() and _taken_by(ctx.session, cfg, a, uid) is None:
                _send_confirmation(ctx.session, uid, a)
    cfg["own"] = {**(cfg.get("own") or {}), uid: own}
    cfg["pending"] = {k: v for k, v in {**(cfg.get("pending") or {}), uid: pending}.items() if v}
    if trusted:
        _drop_from_others(cfg, set(own) - had, uid)
    cfg["allowed"] = {**(cfg.get("allowed") or {}), uid: _clean_allowed(p.allowed)}
    _store(ctx.session, cfg)
    audit(ctx.session, ctx.actor, "inbox_senders", None, {"user": uid, "own": len(own), "pending": len(pending),
                                                          "allowed": len(cfg["allowed"][uid])})
    return SendersOut(user_id=uid, own=own, allowed=cfg["allowed"][uid], pending=pending, confirm_by="mail" if _mail_out() else "admin")


@command("inbox.own_confirm", "Confirm an own mail address with the link Docs sent to it (signed in as the person who added it)",
         input=ConfirmIn, output=SendersOut, method="POST", path="/inbox/own/confirm", kind="write", people_only=True)
def confirm_own(ctx: Context, p: ConfirmIn) -> SendersOut:
    from .auth import seed
    from .auditlog import audit
    from .tokens import verify
    me = ctx.user_id or seed(ctx.session).id
    parts = verify("own_address", p.token.strip(), 2)
    cfg = settings_of(ctx.session)
    pending = list((cfg.get("pending") or {}).get(me, []))
    hit = next((a for a in pending if parts and parts[0] == me and _addr_hash(a) == parts[1]), None)
    if hit is None or _taken_by(ctx.session, cfg, hit, me) is not None:  # one neutral answer for every reason
        raise CommandError("This confirmation link is not valid (any more), or it was made for someone else.", 400, code="confirm_invalid")
    cfg["own"] = {**(cfg.get("own") or {}), me: sorted({*(cfg.get("own") or {}).get(me, []), hit})}
    cfg["pending"] = {k: v for k, v in {**(cfg.get("pending") or {}), me: [a for a in pending if a != hit]}.items() if v}
    _drop_from_others(cfg, [hit], me)
    _store(ctx.session, cfg)
    audit(ctx.session, ctx.actor, "inbox_own_confirmed", None, {"user": me, "by": "mail"})
    return SendersOut(user_id=me, own=cfg["own"][me], allowed=(cfg.get("allowed") or {}).get(me, []), pending=cfg["pending"].get(me, []),
                      confirm_by="mail" if _mail_out() else "admin")


@command("inbox.own_approve", "Confirm or drop a person's pending own mail address (administration)", input=ApproveIn, output=SendersOut,
         method="POST", path="/inbox/own/approve", kind="write", admin=True, people_only=True)
def approve_own(ctx: Context, p: ApproveIn) -> SendersOut:
    from .auditlog import audit
    cfg = settings_of(ctx.session)
    a = p.address.strip().lower()
    pending = list((cfg.get("pending") or {}).get(p.user_id, []))
    if a not in pending:
        raise CommandError("No such pending address.", 404, code="not_found")
    if p.accept:
        _check_unique(ctx.session, cfg, p.user_id, [a])
        cfg["own"] = {**(cfg.get("own") or {}), p.user_id: sorted({*(cfg.get("own") or {}).get(p.user_id, []), a})}
    cfg["pending"] = {k: v for k, v in {**(cfg.get("pending") or {}), p.user_id: [x for x in pending if x != a]}.items() if v}
    if p.accept:
        _drop_from_others(cfg, [a], p.user_id)
    _store(ctx.session, cfg)
    audit(ctx.session, ctx.actor, "inbox_own_approved" if p.accept else "inbox_own_dropped", None, {"user": p.user_id})
    return SendersOut(user_id=p.user_id, own=(cfg.get("own") or {}).get(p.user_id, []), allowed=(cfg.get("allowed") or {}).get(p.user_id, []),
                      pending=cfg["pending"].get(p.user_id, []), confirm_by="mail" if _mail_out() else "admin")


def _secret_out(cfg: dict, uid: str) -> SecretOut:
    sec = (cfg.get("secret") or {}).get(uid) or {}
    local = sec.get("local")
    return SecretOut(local=local, address=f"{local}@{cfg['domain']}" if local and cfg.get("domain") else None, only=bool(sec.get("only")))


@command("inbox.secret", "My secret personal mail-in address (S15 mitigation)", input=s.Empty, output=SecretOut, method="GET",
         path="/inbox/secret")
def get_secret(ctx: Context, p: s.Empty) -> SecretOut:
    from .auth import seed
    return _secret_out(settings_of(ctx.session), ctx.user_id or seed(ctx.session).id)


@command("inbox.secret_save", "Make, renew or drop my secret personal mail-in address; optionally honour @name/#tag markers only "
         "on mails to it", input=SecretIn, output=SecretOut, method="POST", path="/inbox/secret", kind="write", people_only=True)
def save_secret(ctx: Context, p: SecretIn) -> SecretOut:
    import secrets
    from .auth import User, seed
    from .auditlog import audit
    uid = ctx.user_id or seed(ctx.session).id
    u = ctx.session.get(User, uid)
    cfg = settings_of(ctx.session)
    sec = dict((cfg.get("secret") or {}).get(uid) or {})
    if not p.enabled:
        sec = {}
    else:
        if p.rotate or not sec.get("local"):
            base = re.sub(r"[^a-z0-9]", "", (u.login if u else "me").lower())[:30] or "me"
            alphabet = "abcdefghijkmnpqrstuvwxyz23456789"
            sec["local"] = f"{base}.{''.join(secrets.choice(alphabet) for _ in range(8))}"
        sec["only"] = bool(p.only)
    cfg["secret"] = {k: v for k, v in {**(cfg.get("secret") or {}), uid: sec}.items() if v}
    _store(ctx.session, cfg)
    audit(ctx.session, ctx.actor, "inbox_secret", None, {"user": uid, "enabled": bool(sec), "only": bool(sec.get("only")), "rotated": p.rotate})
    return _secret_out(cfg, uid)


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
