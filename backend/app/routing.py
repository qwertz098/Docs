"""Shared inbox of a central scanner and personal drop folders (Kristian 2026-12-11: „Quellordner für alle Nutzer. Z.b.
zentraler scanner“, „Persönliche quellordner?“, „Ok“).

Shared inbox: an administrator marks a folder source as "shared inbox". Each new document from it gets a recipient
suggestion from the address block of the letter: the names of the people and entities Docs knows, plus the name
variants learned from earlier assignments (stored per target space). Sure: the document goes straight into the
recipient's space, nobody else sees it. Unsure: it stays in the shared inbox space, which only administrators see
(default) or all members (setting). Assigning teaches the matcher; "wrong recipient" sends a document back and unteaches.

Personal drop folders: with the switch on, Docs creates `<consume root>/personal/<login>/` for every active person and
files what lands there into that person's personal space (sub-folders become tags). The path is never chosen by a
person, symbolic links are refused, folders of deactivated people are ignored."""
import hashlib
import logging
import re
from contextvars import ContextVar
from pathlib import Path

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

log = logging.getLogger("docs.routing")
INBOX_NAME = "Shared inbox"
WINDOW_LINES = 40  # the address block sits in the upper part of a letter
SURE_AFTER = 2  # a learned way of writing a recipient decides alone only after this many identical assignments
LEGAL = {"gmbh", "ag", "kg", "se", "eg", "ug", "mbh", "ev", "gbr", "ohg", "co", "kgaa", "ltd", "inc", "llc", "sarl", "sas", "spa", "srl",
         "bv", "nv", "plc"}
TITLES = {"herr", "herrn", "frau", "mr", "mrs", "ms", "miss", "dr", "prof", "an", "z", "hd", "zhd", "attn", "c", "o", "m", "mme", "sig",
          "sra", "sr", "signora", "signor", "monsieur", "madame", "senor", "senora"}


class RecipientVariant(Base):
    """A way a recipient is written on letters, learned from assignments: `count` > 0 points to the space, < 0 means
    "this is not the recipient" (a document was sent back)."""
    __tablename__ = "recipient_variant"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant: Mapped[str] = mapped_column(String(200))
    space_id: Mapped[str] = mapped_column(ForeignKey("space.id", ondelete="CASCADE"), index=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (UniqueConstraint("variant", "space_id", name="uq_recipient_variant"),)


# --- settings ----------------------------------------------------------------------------------------------------

def _setting(session, key: str) -> dict:
    row = session.get(m.Setting, key)
    return dict(row.value or {}) if row is not None else {}


def _put(session, key: str, value: dict) -> None:
    row = session.get(m.Setting, key)
    if row is None:
        session.add(m.Setting(key=key, value=value))
    else:
        row.value = value
    session.flush()


def folders_on(session) -> bool:
    return bool(_setting(session, "personal_folders").get("enabled"))


def inbox_space(session, create: bool = False):
    from .auth import Space
    sp = session.scalars(select(Space).where(Space.kind == "inbox")).first()
    if sp is None and create:
        sp = Space(name=INBOX_NAME, kind="inbox")
        session.add(sp)
        session.flush()
    return sp


# --- matching the address block ---------------------------------------------------------------------------------

_LATIN_FOLD: dict[str, str | int | None] = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "é": "e", "è": "e", "à": "a", "ç": "c",
                                            "ñ": "n", "ø": "o", "å": "a"}


def _tokens(text: str) -> list[str]:
    t = text.lower().translate(str.maketrans(_LATIN_FOLD))
    return re.findall(r"[^\W_]+", t)


def _lines(text: str) -> list[list[str]]:
    out = []
    for line in (text or "").splitlines():
        toks = _tokens(line)
        if toks:
            out.append(toks)
        if len(out) >= WINDOW_LINES:
            break
    return out


def _window(text: str) -> list[list[str]]:
    """The upper part of the letter line by line; an empty list stands for an empty line (it separates blocks)."""
    out: list[list[str]] = []
    filled = 0
    for line in (text or "").splitlines():
        toks = _tokens(line)
        out.append(toks)
        filled += bool(toks)
        if filled >= WINDOW_LINES:
            break
    return out


def _postcode(toks: list[str]) -> str | None:
    """How a line carries a postcode: "start" ("12345 Stadt", "D 12345 Stadt", "Springfield IL 62704", "London SW1A 1AA"),
    "inline" (a one-line address such as the sender's return line "Hauptstr. 1, 12345 Stadt") or None."""
    for i, w in enumerate(toks):
        if re.fullmatch(r"\d{4,5}", w) and i + 1 < len(toks) and toks[i + 1].isalpha():
            return "start" if i <= 1 else "inline"
        if re.fullmatch(r"\d{3}", w) and i + 1 < len(toks) and re.fullmatch(r"\d{4}", toks[i + 1]) and i <= 1:
            return "start"  # 〒100-0001
    if len(toks) >= 2:
        us = re.fullmatch(r"\d{5}", toks[-1]) and len(toks[-2]) == 2 and toks[-2].isalpha()
        uk = re.fullmatch(r"[a-z]{1,2}\d[a-z\d]?", toks[-2]) and re.fullmatch(r"\d[a-z]{2}", toks[-1])
        if us or uk:
            return "start" if len(toks) <= 5 else "inline"
    return None


CONTACT = {"tel", "telefon", "phone", "fax", "email", "mail", "www", "iban", "bic", "ust", "steuernr", "web", "mobil", "hotline"}
# words that open a recipient's address ("Frau", "Herrn", "Familie", "z. Hd.", "Attn"); not "Dr" or "Prof", which a sender has too
RECIPIENT_WORDS = {"herr", "herrn", "frau", "familie", "eheleute", "an", "zhd", "hd", "mr", "mrs", "ms", "miss", "attn", "family",
                   "mme", "madame", "monsieur", "famille", "sig", "signora", "signor", "famiglia", "sra", "sr", "senor", "senora", "familia"}


def _blocks(text: str) -> list[dict]:
    """The address blocks of a letter: the lines right above a postcode line, up to an empty line, another address or
    five lines. Each block knows whether it looks like the recipient's (a title such as "Frau" or "Familie", or the
    sender's one-line return address right above it) or like the sender's (at the very top with contact data below)."""
    win = _window(text)
    first = next((i for i, t in enumerate(win) if t), -1)
    out = []
    for i, toks in enumerate(win):
        if _postcode(toks) != "start":
            continue
        rows: list[list[str]] = []
        j = i - 1
        while j >= 0 and len(rows) < 5 and win[j] and _postcode(win[j]) is None:
            rows.insert(0, win[j])
            j -= 1
        if not rows:
            continue
        k = j
        while k >= 0 and not win[k]:
            k -= 1
        after_return = k >= 0 and _postcode(win[k]) == "inline"
        titled = any(r[0] in RECIPIENT_WORDS or r[:2] == ["z", "hd"] for r in rows)
        below = []
        for t in win[i + 1:i + 4]:
            if not t:
                break
            below.append(t)
        contact = any(set(t) & CONTACT for t in below)
        out.append({"rows": rows, "recipient": titled or after_return, "contact": contact and not titled,
                    "sender": (j + 1 == first and not titled and not after_return) or (contact and not titled)})
    return out


def recipient_block(text: str) -> tuple[list[list[str]], bool]:
    """The lines of the recipient's address block and whether that block is clear. Clear: the one block that looks like a
    recipient's, or the one block left besides the sender's. Unclear: all blocks that are not the sender's (names
    there are read, but not learned blindly). Never the sender's block, never the letter's body."""
    blocks = _blocks(text)
    hinted = [b for b in blocks if b["recipient"]]
    if len(hinted) == 1:
        return hinted[0]["rows"], True
    rest = [b for b in blocks if not b["sender"]]
    if not hinted and len(rest) == 1 and len(blocks) > 1:
        return rest[0]["rows"], True
    pool = hinted or rest or [b for b in blocks if len(blocks) == 1 and not b["contact"]]
    return [r for b in pool for r in b["rows"]], False


def _has(line: list[str], seq: list[str]) -> bool:
    n = len(seq)
    return n > 0 and any(line[i:i + n] == seq for i in range(len(line) - n + 1))


ARTICLES = {"die", "der", "den", "dem", "the", "le", "la", "les", "el", "il", "lo"}
# role words that name no one ("An die Patientin", "An alle Haushalte"): never learned as a way of writing a recipient
GENERIC = {"patientin", "patient", "kunde", "kundin", "mieter", "mieterin", "alle", "haushalte", "haushalt", "bewohner", "anwohner",
           "eigentuemer", "customer", "tenant", "resident", "occupant", "client", "cliente", "kunden", "mitglied", "member"}


def _clean(toks: list[str]) -> list[str]:
    i = 0
    while i < len(toks) and (toks[i] in TITLES or toks[i] in ARTICLES):
        i += 1
    return toks[i:]


def _name_like(toks: list[str]) -> bool:
    return 1 <= len(toks) <= 6 and not any(any(c.isdigit() for c in w) for w in toks) and not (set(toks) & LEGAL) \
        and any(len(w) >= 3 for w in toks) and not set(toks) <= GENERIC | ARTICLES


def _targets(session) -> list[dict]:
    """People (their personal spaces) and entities, each with its names and how strongly a name points to it."""
    from .auth import Space, User, personal_space
    out = []
    for u in session.scalars(select(User).where(User.active.is_(True)).order_by(User.name)):
        names = []
        full = _tokens(u.name or "")
        if len(full) >= 2:
            names.append((full, 3))
        elif full and len(full[0]) >= 4:
            names.append((full, 2))
        login = _tokens(u.login or "")
        if len(login) == 1 and len(login[0]) >= 4 and login != full:
            names.append((login, 1))
        out.append({"space_id": personal_space(session, u).id, "name": u.name, "kind": "person", "names": names})
    for sp in session.scalars(select(Space).where(Space.kind == "entity").order_by(Space.name)):
        toks = _tokens(sp.name or "")
        if not toks:
            continue
        out.append({"space_id": sp.id, "name": sp.name, "kind": "entity",
                    "names": [(toks, 3 if len(toks) >= 2 else 2 if len(toks[0]) >= 5 else 1)]})
    return out


def decide(session, text: str) -> dict:
    """The recipient of a letter: {space_id, name, kind, score, sure, candidates}. Sure only when one target is named
    clearly (full name, entity name or a variant learned from at least SURE_AFTER assignments) inside the recipient's
    address block and no other target comes close. A name anywhere else (the sender's block, the body: "your doctor Bob
    Meier will be informed") makes a target a candidate at most."""
    lines = _lines(text)
    block, _clear = recipient_block(text)
    targets = {t["space_id"]: t for t in _targets(session)}
    score: dict[str, int] = {}
    blocked: set[str] = set()

    def hit(sid: str, strength: int, toks: list[str]) -> None:
        if any(_has(line, toks) for line in block):
            score[sid] = max(score.get(sid, 0), strength)
        elif any(_has(line, toks) for line in lines):
            score[sid] = max(score.get(sid, 0), 1)

    for sid, t in targets.items():
        for toks, strength in t["names"]:
            hit(sid, strength, toks)
    rows = [r for r in session.scalars(select(RecipientVariant)) if r.space_id in targets and r.count]
    positive: dict[str, set[str]] = {}
    for r in rows:
        if r.count > 0:
            positive.setdefault(r.variant, set()).add(r.space_id)
    for r in rows:
        if not any(_has(line, r.variant.split()) for line in lines):
            continue
        if r.count < 0:
            blocked.add(r.space_id)
        else:
            sure = r.count >= SURE_AFTER and len(positive.get(r.variant, ())) == 1
            hit(r.space_id, 3 if sure else 2, r.variant.split())
    for sid in blocked:  # sent back before for such a letter: never sure again, only a candidate
        if sid in score:
            score[sid] = min(score[sid], 1)
    ranked = sorted(score.items(), key=lambda kv: (-kv[1], targets[kv[0]]["name"].lower()))
    cands = [{"space_id": sid, "name": targets[sid]["name"], "kind": targets[sid]["kind"], "score": sc} for sid, sc in ranked[:5]]
    if not cands:
        return {"space_id": None, "name": None, "kind": None, "score": 0, "sure": False, "candidates": []}
    top = cands[0]
    sure = top["score"] >= 3 and all(c["score"] < 2 for c in cands[1:])
    return {**top, "sure": sure, "candidates": cands}


def _learnable(text: str, target_names: list[list[str]]) -> list[str]:
    """Name lines of the recipient's address block worth remembering for a target: lines that share a word with its
    names; without such a line, the name lines of the block, but only when the block is clear. Never the sender's
    block or line, never the body."""
    block, clear = recipient_block(text)
    words = {w for toks in target_names for w in toks if len(w) >= 3}
    names = [" ".join(_clean(t)) for t in block if _name_like(_clean(t))]
    near = [" ".join(_clean(t)) for t in block if _name_like(_clean(t)) and set(_clean(t)) & words]
    if near:
        return list(dict.fromkeys(near))[:3]
    return list(dict.fromkeys(names))[:3] if clear else []


# While a batch runs (batch.py): (variant, space) → the step it added. A batch is one decision, so a way of writing a
# recipient counts at most once per batch and one batch never makes it "sure" (SURE_AFTER); undoing the batch takes
# exactly these steps back.
BATCH_STEPS: ContextVar[dict | None] = ContextVar("docs_routing_batch", default=None)


def learn(session, text: str, space_id: str, positive: bool = True) -> list[str]:
    from .auth import Space, User
    sp = session.get(Space, space_id)
    if sp is None:
        return []
    if sp.kind == "personal":
        u = session.get(User, sp.owner_id)
        names = [_tokens(u.name or ""), _tokens(u.login or "")] if u else []
    else:
        names = [_tokens(sp.name or "")]
    learned = _learnable(text, names)
    if not positive:  # sent back: the lines that pointed here (names included) mean "not this one"
        hit = [" ".join(_clean(t)) for t in _lines(text) if _name_like(_clean(t))
               and any(_has(t, n) for n in names if n)]
        learned = list(dict.fromkeys(learned + hit))[:5]
    steps = BATCH_STEPS.get()
    for v in learned:
        v = v[:200]
        if steps is not None:
            if (v, space_id) in steps:
                continue
        row = session.scalars(select(RecipientVariant).where(RecipientVariant.variant == v, RecipientVariant.space_id == space_id)).first()
        if row is None:
            row = RecipientVariant(variant=v, space_id=space_id, count=0)
            session.add(row)
        before = row.count or 0
        row.count = max(1, before + 1) if positive else min(-1, before - 1)
        if steps is not None:
            steps[(v, space_id)] = row.count - before
    session.flush()
    return learned


def _target_space(session, space_id: str):
    from .auth import Space, User
    sp = session.get(Space, space_id)
    if sp is None or sp.kind not in ("personal", "entity"):
        raise CommandError("A recipient is a person or an entity.", 400, code="bad_recipient")
    if sp.kind == "personal":
        u = session.get(User, sp.owner_id)
        if u is None or not u.active:
            raise CommandError("This person is switched off.", 400, code="inactive")
    return sp


def _move(ctx: Context, d: m.Document, space_id: str) -> None:
    from .masterdata import suggest_for
    keep = {k: v for k, v in (d.suggestions or {}).items() if k == "_recipient"}
    d.space_id = space_id
    from . import einvoice_docs, receipts
    d.suggestions = {**suggest_for(ctx.session, d.text or "", space_id, einvoice_docs.of(d), receipts.of(d)), **keep}
    ctx.session.flush()


def place(session, d: m.Document, space_id: str, recipient: dict | None = None, letter: bool = False) -> None:
    """Put an already stored document where mail-in decided: `letter` (the shared-inbox address) lets the address block
    decide (sure: the recipient's space, else the shared inbox `space_id`); otherwise `space_id`, with `recipient`."""
    rec = recipient
    if letter:
        rec = decide(session, d.text or "")
        space_id = rec["space_id"] if rec.get("sure") else space_id
    if rec is not None:
        d.suggestions = {**(d.suggestions or {}), "_recipient": rec}
    _move(Context(session, "inbox", "ui"), d, space_id)


# --- commands: shared inbox -----------------------------------------------------------------------------------------

class ScanSettings(s.BaseModel):
    inbox_visibility: str = s.Field("admins", description="Who sees the shared inbox: admins (default) | all (every active person)")
    personal_folders: bool = s.Field(False, description="Personal drop folders <consume root>/personal/<login>/")


class ScanSettingsOut(ScanSettings):
    shared_inbox_space_id: str | None = None
    personal_root: str = ""


class Recipient(s.BaseModel):
    space_id: str
    name: str
    kind: str = s.Field(description="person | entity")


class RecipientList(s.BaseModel):
    items: list[Recipient]


class AssignIn(s.BaseModel):
    id: str = s.Field(description="Document id (in the shared inbox)")
    space_id: str = s.Field(description="The recipient's space: a person's personal space or an entity")


class AssignOut(s.BaseModel):
    id: str
    space_id: str
    learned: list[str] = []


def _settings_out(session) -> ScanSettingsOut:
    from .auth import inbox_visibility
    from .sources import consume_root
    sp = inbox_space(session)
    return ScanSettingsOut(inbox_visibility=inbox_visibility(session), personal_folders=folders_on(session),
                           shared_inbox_space_id=sp.id if sp else None, personal_root=shown_path(consume_root() / "personal"))


@command("scan.settings", "Shared inbox (who sees it) and personal drop folders; administrators", input=s.Empty,
         output=ScanSettingsOut, method="GET", path="/scan-settings", admin=True)
def get_settings(ctx: Context, p: s.Empty) -> ScanSettingsOut:
    return _settings_out(ctx.session)


@command("scan.settings_save", "Who sees the shared inbox (admins | all) and personal drop folders on or off; administrators",
         input=ScanSettings, output=ScanSettingsOut, method="POST", path="/scan-settings", kind="propose", admin=True)
def save_settings(ctx: Context, p: ScanSettings) -> ScanSettingsOut:
    from .auditlog import audit
    if p.inbox_visibility not in ("admins", "all"):
        raise CommandError("inbox_visibility: admins or all.")
    _put(ctx.session, "shared_inbox", {**_setting(ctx.session, "shared_inbox"), "visibility": p.inbox_visibility})
    _put(ctx.session, "personal_folders", {"enabled": p.personal_folders})
    if p.personal_folders:
        ensure_all(ctx.session)
    audit(ctx.session, ctx.actor, "scan_settings", None, p.model_dump())
    return _settings_out(ctx.session)


@command("shared_inbox.recipients", "Who a shared-inbox document can be assigned to (people and entities); for those who see "
         "the shared inbox", input=s.Empty, output=RecipientList, method="GET", path="/shared-inbox/recipients")
def recipients(ctx: Context, p: s.Empty) -> RecipientList:
    from . import auth
    sp = inbox_space(ctx.session)
    if sp is None or (ctx.user_id and not auth.sees_shared_inbox(ctx.session, ctx.user_id)):
        raise CommandError("Not allowed.", 403, code="forbidden")
    return RecipientList(items=[Recipient(space_id=t["space_id"], name=t["name"], kind=t["kind"]) for t in _targets(ctx.session)])


class InboxItem(s.DocumentSummary):
    recipient: dict | None = s.Field(None, description="The recipient read from the address block (candidates, sure, held)")


class InboxList(s.BaseModel):
    items: list[InboxItem]


@command("shared_inbox.list", "The documents waiting in the shared inbox with their recipient suggestions, in one answer; for "
         "those who see the shared inbox", input=s.Empty, output=InboxList, method="GET", path="/shared-inbox")
def list_inbox(ctx: Context, p: s.Empty) -> InboxList:
    from . import auth
    from .documents import summaries
    sp = inbox_space(ctx.session)
    if sp is None or (ctx.user_id and not auth.sees_shared_inbox(ctx.session, ctx.user_id)):
        raise CommandError("Not allowed.", 403, code="forbidden")
    docs = list(ctx.session.scalars(select(m.Document).where(m.Document.space_id == sp.id, m.Document.deleted_at.is_(None))
                                    .order_by(m.Document.created_at.desc()).limit(200)))
    return InboxList(items=[InboxItem(**x.model_dump(), recipient=(d.suggestions or {}).get("_recipient"))
                            for d, x in zip(docs, summaries(ctx, docs))])


@command("shared_inbox.assign", "Assign a document of the shared inbox to its recipient (a person or an entity); Docs learns "
         "the way the recipient was written", input=AssignIn, output=AssignOut, method="POST", path="/shared-inbox/{id}/assign",
         kind="propose")
def assign(ctx: Context, p: AssignIn) -> AssignOut:
    from .documents import _doc
    from .auditlog import audit
    from . import workflows
    d = _doc(ctx, p.id)  # needs write access to the shared inbox (who sees it)
    src = inbox_space(ctx.session)
    if src is None or d.space_id != src.id:
        raise CommandError("The document is not in the shared inbox.", 409, code="not_in_shared_inbox")
    target = _target_space(ctx.session, p.space_id)
    learned = learn(ctx.session, d.text or "", target.id)
    rec = dict((d.suggestions or {}).get("_recipient") or {})
    rec.update({"assigned": target.id, "assigned_by": ctx.actor})
    d.suggestions = {**(d.suggestions or {}), "_recipient": rec}
    _move(ctx, d, target.id)
    audit(ctx.session, ctx.actor, "assign", d.id, {"to": target.name, "learned": learned})
    workflows.fire(Context(ctx.session, ctx.actor, "ui"), "added", d, only_space=True)
    return AssignOut(id=d.id, space_id=target.id, learned=learned)


@command("shared_inbox.return", "Wrong recipient: send a document that came from the shared inbox back there (Docs unlearns "
         "the match)", input=s.IdIn, output=AssignOut, method="POST", path="/shared-inbox/{id}/return", kind="propose")
def send_back(ctx: Context, p: s.IdIn) -> AssignOut:
    from .documents import _doc
    from .auditlog import audit
    d = _doc(ctx, p.id)
    src = inbox_space(ctx.session)
    if src is None or "_recipient" not in (d.suggestions or {}) or d.space_id is None or d.space_id == src.id:
        raise CommandError("The document did not come from the shared inbox.", 409, code="not_from_shared_inbox")
    unlearned = learn(ctx.session, d.text or "", d.space_id, positive=False)
    rec = dict(d.suggestions["_recipient"])
    rec.update({"sure": False, "returned_from": d.space_id, "returned_by": ctx.actor})
    d.suggestions = {**(d.suggestions or {}), "_recipient": rec}
    _move(ctx, d, src.id)
    audit(ctx.session, ctx.actor, "return", d.id, {"unlearned": unlearned})
    return AssignOut(id=d.id, space_id=src.id, learned=unlearned)


class VariantOut(s.BaseModel):
    id: int
    variant: str = s.Field(description="How the recipient was written on letters (lower case, without titles)")
    space_id: str
    name: str = s.Field(description="The person or entity it points to")
    count: int = s.Field(description="> 0: assignments that taught it; < 0: sent back (\"not this one\")")
    sure: bool = s.Field(description="Decides alone (learned from at least SURE_AFTER identical assignments, unique)")


class VariantList(s.BaseModel):
    items: list[VariantOut]
    sure_after: int = SURE_AFTER


class VariantIdIn(s.BaseModel):
    id: int = s.Field(description="Id of a learned variant")


def _variant_scope(ctx: Context) -> set[str] | None:
    """Which learned variants a person may see and forget: administrators all (None), others those pointing into
    spaces they may write (their own space, entities, groups)."""
    from . import auth
    if not ctx.user_id or auth.is_admin(ctx.session, ctx.user_id):
        return None
    return set(auth.writable(ctx.session, ctx.user_id))


@command("shared_inbox.variants", "Learned ways of writing recipients on letters (from assignments in the shared inbox); "
         "administrators see all, others those pointing to their spaces", input=s.Empty, output=VariantList, method="GET",
         path="/shared-inbox/variants")
def variants(ctx: Context, p: s.Empty) -> VariantList:
    scope = _variant_scope(ctx)
    names = {t["space_id"]: t["name"] for t in _targets(ctx.session)}
    rows = [r for r in ctx.session.scalars(select(RecipientVariant).order_by(RecipientVariant.variant, RecipientVariant.id))
            if scope is None or r.space_id in scope]
    positive: dict[str, set[str]] = {}
    for r in rows:
        if r.count > 0:
            positive.setdefault(r.variant, set()).add(r.space_id)
    return VariantList(items=[VariantOut(id=r.id, variant=r.variant, space_id=r.space_id, name=names.get(r.space_id, "?"), count=r.count,
                                         sure=r.count >= SURE_AFTER and len(positive.get(r.variant, ())) == 1) for r in rows])


@command("shared_inbox.variant_delete", "Forget a learned way of writing a recipient (letters written so are no longer assigned "
         "by it)", input=VariantIdIn, output=s.Ok, method="DELETE", path="/shared-inbox/variants/{id}", kind="propose")
def forget_variant(ctx: Context, p: VariantIdIn) -> s.Ok:
    from .auditlog import audit
    row = ctx.session.get(RecipientVariant, p.id)
    scope = _variant_scope(ctx)
    if row is None or (scope is not None and row.space_id not in scope):
        raise CommandError("Not found.", 404, code="not_found")
    audit(ctx.session, ctx.actor, "variant_forget", None, {"variant": row.variant, "count": row.count})
    ctx.session.delete(row)
    ctx.session.flush()
    return s.Ok()


# --- personal drop folders -------------------------------------------------------------------------------------------

def _folder_name(login: str) -> str:
    """The folder name for a login: the login itself when it is a plain name, else a cleaned name plus a short hash
    (so two logins never share a folder)."""
    clean = re.sub(r"[^a-z0-9._@-]", "_", (login or "").lower()).strip("._")[:80]
    if clean and clean == login:
        return clean
    return f"{clean or 'user'}-{hashlib.sha256((login or '').encode()).hexdigest()[:8]}"


def shown_path(path: Path | str) -> str:
    """A path below the consume root as people know it on their network (DOCS_CONSUME_DISPLAY, e.g. \\\\nas\\scan or
    smb://nas/scan); without that setting the path inside the container."""
    import os
    from .sources import consume_root
    display = os.environ.get("DOCS_CONSUME_DISPLAY", "").strip().rstrip("/\\")
    if not display:
        return str(path)
    try:
        rel = Path(path).resolve().relative_to(consume_root())
    except ValueError:
        return str(path)
    sep = "\\" if "\\" in display else "/"
    return display + "".join(sep + part for part in rel.parts)


def personal_root() -> Path:
    from .sources import consume_root
    return consume_root() / "personal"


def ensure_drop_folder(session, user) -> Path | None:
    """Create the person's drop folder (switch on, person active). Refuses symbolic links on the way."""
    if user is None or not user.active or not folders_on(session):
        return None
    from .sources import folder_of
    base = personal_root()
    target = base / _folder_name(user.login)
    try:
        if base.is_symlink() or target.is_symlink():
            log.warning("personal drop folder %s: symbolic link refused", target)
            return None
        base.mkdir(parents=True, exist_ok=True)
        target.mkdir(exist_ok=True)
        return folder_of(str(target))
    except (OSError, CommandError) as exc:
        log.warning("personal drop folder %s: %s", target, exc)
        return None


def ensure_all(session) -> None:
    from .auth import User
    for u in session.scalars(select(User).where(User.active.is_(True))):
        ensure_drop_folder(session, u)


def drop_folder_shown(session, user) -> str | None:
    """The path shown to the person in Settings › General (only when the switch is on)."""
    if not folders_on(session) or not user.active:
        return None
    path = ensure_drop_folder(session, user)
    return shown_path(path) if path else None


def run_personal(session) -> dict:
    """Take new files from every active person's drop folder into their personal space. Two logins that would share a
    folder are both skipped; folders of deactivated people and unknown folders are ignored."""
    from .auth import User, personal_space
    from .sources import RunOut, Source, consume_files
    totals = {"people": 0, "documents": 0, "failed": 0}
    if not folders_on(session):
        return totals
    people = list(session.scalars(select(User).where(User.active.is_(True))))
    names: dict[str, list] = {}
    for u in people:
        names.setdefault(_folder_name(u.login), []).append(u)
    for name, us in names.items():
        if len(us) != 1:
            log.warning("personal drop folder %s: claimed by several people, skipped", name)
            continue
        u = us[0]
        folder = ensure_drop_folder(session, u)
        if folder is None:
            continue
        x = Source(name=f"personal:{u.login}", kind="folder", path=str(folder), recursive=True, subfolder_tags=True, tags=[],
                   after="move", enabled=True, seen=[])
        out = RunOut()
        consume_files(Context(session, f"drop:{u.login}", "ui"), x, out, space_id=personal_space(session, u).id)
        session.commit()
        totals["people"] += 1
        totals["documents"] += out.documents
        totals["failed"] += out.failed
        if out.documents or out.failed:
            from .auditlog import audit
            audit(session, f"drop:{u.login}", "drop_run", None, {"documents": out.documents, "failed": out.failed})
            session.commit()
    return totals
