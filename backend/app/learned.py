"""What Docs has learned, visible and correctable (Kristian 2026-12-11: „Erlerntes einsehbar.“).

Docs learns in these places, all per space:
- suggestions: the words a tag, correspondent or document type is recognised by, learned from the documents of a
  space that carry it (masterdata.pool). Deleting such an entry makes it no longer learn from the documents it had
  learned from (documents tagged later teach it anew); resetting a space does that for every entry.
- shared-inbox recipient variants: how a recipient was written on letters (routing.RecipientVariant).
- cost categories of objects: the words a category is recognised by, learned from the confirmed costs of the
  space's objects of one kind (objects.py; entries `cost:<kind>:<category>`), forgotten and reset like suggestions.
Filing rules are never learned: matching rules are set by a person in Settings › Filing.

Per space, a Setting row `learned:<space id>` keeps the deleted words (`forgot`, shown) and the documents an entry no
longer learns from (`skip`: those it had learned from when it was deleted), how often an entry was used for a
suggestion and when last (`used`), how often a person corrected such a suggestion (`corrected`), and the documents
that got an entry from a batch but do not teach it (`quiet`): a batch is one decision, so only its first document per
space teaches (Kristian 2026-12-12: „Ja, Stapelbearbeitung so bauen“ – „eine Stapelzuordnung zählt als eine
Entscheidung, nicht als 37“); setting the entry on such a document again by hand makes it teach. A person sees and
changes only what was learned for spaces they may write; administrators also every recipient variant (they come from
the shared inbox). Nothing here shows text of a space the person cannot read."""
from contextvars import ContextVar
from datetime import datetime, timezone

from sqlalchemy import func, select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

PREFIX = "learned:"
SECTIONS = ("suggestions", "variants", "costs")
KINDS = ("tag", "correspondent", "doc_type")


def _row(session, space_id: str | None):
    return session.get(m.Setting, f"{PREFIX}{space_id or '-'}")


# While a batch runs (batch.py): the entries whose correction it already counted (a batch counts once), or "off" while a
# batch is undone (taking back is no correction).
COUNTED: ContextVar[set | str | None] = ContextVar("docs_learned_counted", default=None)


def _count_once(key: str) -> bool:
    seen = COUNTED.get()
    if seen == "off":
        return False
    if isinstance(seen, set):
        if key in seen:
            return False
        seen.add(key)
    return True


def state(session, space_id: str | None) -> dict:
    row = _row(session, space_id)
    v = dict(row.value or {}) if row is not None else {}
    return {"forgot": dict(v.get("forgot") or {}), "skip": dict(v.get("skip") or {}), "used": dict(v.get("used") or {}),
            "corrected": dict(v.get("corrected") or {}), "quiet": dict(v.get("quiet") or {})}


def quiet(session, space_id: str | None) -> dict:
    """Entry key → documents that carry the entry from a batch but do not teach it (all but the batch's first)."""
    return state(session, space_id)["quiet"]


def hush(session, space_id: str | None, key: str, doc_ids: list[str]) -> None:
    if not doc_ids or space_id is None:
        return
    st = state(session, space_id)
    st["quiet"][key] = sorted({*(st["quiet"].get(key) or []), *doc_ids})
    _save(session, space_id, st)


def unhush(session, space_id: str | None, key: str, doc_ids: list[str], force: bool = False) -> None:
    """The entry was set on these documents by hand (`force`: a batch that set it was undone): they teach again."""
    if space_id is None or (COUNTED.get() is not None and not force):
        return
    row = _row(session, space_id)
    have = ((row.value or {}).get("quiet") or {}).get(key) if row is not None else None
    if not have or not set(doc_ids) & set(have):
        return
    st = state(session, space_id)
    left = sorted(set(have) - set(doc_ids))
    if left:
        st["quiet"][key] = left
    else:
        st["quiet"].pop(key, None)
    _save(session, space_id, st)


def _save(session, space_id: str | None, value: dict) -> None:
    row = _row(session, space_id)
    if row is None:
        session.add(m.Setting(key=f"{PREFIX}{space_id or '-'}", value=value))
    else:
        row.value = value
    session.flush()


def forgotten(session, space_id: str | None) -> dict:
    """Entry key ("tag:<id>") → words deleted on the Learned page (shown there)."""
    return state(session, space_id)["forgot"]


def skipped(session, space_id: str | None) -> dict:
    """Entry key → documents the entry no longer learns from (those it had learned from when it was deleted)."""
    return state(session, space_id)["skip"]


def _keys(sug: dict) -> list[str]:
    out = []
    for k in ("correspondent", "doc_type"):
        w = (sug.get(k) or {}).get("why") if isinstance(sug.get(k), dict) else None
        if w and w.get("by") == "learned" and w.get("id"):
            out.append(f"{w['kind']}:{w['id']}")
    for t in sug.get("tags") or []:
        w = t.get("why") if isinstance(t, dict) else None
        if w and w.get("by") == "learned" and w.get("id"):
            out.append(f"tag:{w['id']}")
    return out


def note_used(session, space_id: str | None, sug: dict) -> None:
    keys = _keys(sug)
    if not keys or space_id is None:
        return
    st = state(session, space_id)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for k in keys:
        u = dict(st["used"].get(k) or {})
        st["used"][k] = {"n": int(u.get("n") or 0) + 1, "last": now}
    _save(session, space_id, st)


def note_corrected(session, space_id: str | None, sug: dict | None, field: str, value: str | None) -> None:
    """A person set `field` (correspondent, doc_type) to something else than a learned suggestion: count it."""
    entry = (sug or {}).get(field)
    w = entry.get("why") if isinstance(entry, dict) else None
    if not w or not isinstance(entry, dict) or w.get("by") != "learned" or space_id is None or (value or "") == (entry.get("value") or ""):
        return
    key = f"{w['kind']}:{w['id']}"
    if not _count_once(key):
        return
    st = state(session, space_id)
    st["corrected"][key] = int(st["corrected"].get(key) or 0) + 1
    _save(session, space_id, st)


def note_tag_removed(session, space_id: str | None, sug: dict | None, tag_id: str) -> None:
    for t in (sug or {}).get("tags") or []:
        w = t.get("why") if isinstance(t, dict) else None
        if w and w.get("by") == "learned" and w.get("id") == tag_id and space_id is not None:
            if not _count_once(f"tag:{tag_id}"):
                return
            st = state(session, space_id)
            st["corrected"][f"tag:{tag_id}"] = int(st["corrected"].get(f"tag:{tag_id}") or 0) + 1
            _save(session, space_id, st)
            return


# --- commands ------------------------------------------------------------------------------------------------------

class Entry(s.BaseModel):
    key: str = s.Field(description="tag:<id> | correspondent:<id> | doc_type:<id>")
    kind: str
    id: str
    name: str
    words: list[str] = s.Field(description="The words it is recognised by in this space")
    documents: int = s.Field(description="Documents of the space that carry it and teach it (what it learned from: confirmed by people; "
                                         "a batch counts as one)")
    used: int = 0
    last_used: str | None = None
    corrected: int = s.Field(0, description="How often a person changed such a suggestion")
    forgotten: int = s.Field(0, description="Words deleted before (no longer learned)")


class CostEntry(s.BaseModel):
    key: str = s.Field(description="cost:<kind code>:<category key>")
    kind: str = s.Field(description="Object kind code (property, vehicle, …)")
    kind_name: str
    category: str = s.Field(description="Category key")
    name: str = s.Field(description="Category name")
    words: list[str] = s.Field(description="The words it is recognised by in this space")
    documents: int = s.Field(description="Confirmed costs of this category it learned from")
    corrected: int = s.Field(0, description="How often a person changed such a suggestion")
    forgotten: int = 0


class SpaceLearned(s.BaseModel):
    space_id: str
    name: str
    kind: str
    suggestions: list[Entry]
    variants: list[dict] = s.Field(description="Shared-inbox recipient variants pointing to this space")
    costs: list[CostEntry] = s.Field([], description="Cost categories of objects learned in this space")


class LearnedOut(s.BaseModel):
    spaces: list[SpaceLearned]
    all_variants: list[dict] | None = s.Field(None, description="Administrators: every recipient variant of the shared inbox")
    filing_rules: list[str] = s.Field([], description="Filing rules are not learned (always empty); matching rules are in Settings › Filing")


class ForgetIn(s.BaseModel):
    space_id: str
    key: str = s.Field(description="The entry: tag:<id>, correspondent:<id>, doc_type:<id> or cost:<kind>:<category>")


class ResetIn(s.BaseModel):
    space_id: str
    section: str = s.Field(description="suggestions | variants | costs")


def _spaces(ctx: Context) -> list:
    from .auth import Space, seed, writable
    ids = writable(ctx.session, ctx.user_id or seed(ctx.session).id)
    return list(ctx.session.scalars(select(Space).where(Space.id.in_(ids), Space.kind != "inbox").order_by(Space.kind, Space.name)))


def _entries(session, space_id: str, p: dict | None = None) -> list[Entry]:
    from .masterdata import _pool
    p = p if p is not None else _pool(session, space_id)
    st = state(session, space_id)
    out = []
    for kind, items, col in (("tag", p["tags"], None), ("correspondent", p["correspondents"], m.Document.correspondent_id),
                             ("doc_type", p["doc_types"], m.Document.doc_type_id)):
        for it in items:
            if not it.get("learned"):
                continue
            q = select(func.count()).select_from(m.Document).where(m.Document.space_id == space_id, m.Document.deleted_at.is_(None))
            if col is None:
                q = q.join(m.DocumentTag, m.DocumentTag.document_id == m.Document.id).where(m.DocumentTag.tag_id == it["id"])
            else:
                q = q.where(col == it["id"])
            key = f"{kind}:{it['id']}"
            if st["quiet"].get(key):  # documents of a batch that do not teach (all but its first)
                q = q.where(m.Document.id.not_in(st["quiet"][key]))
            u = st["used"].get(key) or {}
            out.append(Entry(key=key, kind=kind, id=it["id"], name=it["name"], words=it["learned"], documents=session.scalar(q) or 0,
                             used=int(u.get("n") or 0), last_used=u.get("last"), corrected=int(st["corrected"].get(key) or 0),
                             forgotten=len(st["forgot"].get(key) or [])))
    return out


def _variants(session, space_ids: set[str] | None) -> list[dict]:
    from . import routing
    out = routing.variants(Context(session, "learned", "ui"), s.Empty()).items
    return [v.model_dump() for v in out if space_ids is None or v.space_id in space_ids]


def _cost_docs(session, space_id: str, kind: str, category: str, live_only: bool = True):
    """Documents a cost category learned from (each once): confirmed costs of that category, objects of that kind in the
    space; `live_only`: not in the trash (forgetting also skips trashed ones, in case they come back)."""
    from .objects import Obj, ObjectCost, ObjectKind
    q = (select(ObjectCost.document_id).join(Obj, Obj.id == ObjectCost.object_id).join(ObjectKind, ObjectKind.id == Obj.kind_id)
         .where(Obj.space_id == space_id, ObjectKind.code == kind, ObjectCost.category == category, ObjectCost.state == "confirmed"))
    if live_only:  # a cost set aside (its document left the object) teaches nothing while it is
        q = q.join(m.Document, m.Document.id == ObjectCost.document_id).where(m.Document.deleted_at.is_(None),
                                                                                ObjectCost.detached_at.is_(None))
    return q.distinct()


def _cost_entries(session, space_id: str, p: dict | None = None) -> list[CostEntry]:
    from .masterdata import _pool
    from .objects import ObjectKind
    st = state(session, space_id)
    kinds = {k.code: k for k in session.scalars(select(ObjectKind))}
    out = []
    for code, cats in ((p if p is not None else _pool(session, space_id)).get("costs") or {}).items():
        k = kinds.get(code)
        names = {c["key"]: c.get("name") or c["key"] for c in (k.categories if k else []) or []}
        for cat, words in cats.items():
            key = f"cost:{code}:{cat}"
            n = session.scalar(select(func.count()).select_from(_cost_docs(session, space_id, code, cat).subquery())) or 0
            out.append(CostEntry(key=key, kind=code, kind_name=k.name if k else code, category=cat, name=names.get(cat, cat), words=words,
                                 documents=n, corrected=int(st["corrected"].get(key) or 0), forgotten=len(st["forgot"].get(key) or [])))
    return out


@command("learned.list", "What Docs has learned for the spaces I may write: suggestion words, shared-inbox recipient variants, "
         "cost categories of objects", input=s.Empty, output=LearnedOut, method="GET", path="/learned")
def list_learned(ctx: Context, p: s.Empty) -> LearnedOut:
    from . import auth
    spaces = _spaces(ctx)
    ids = {sp.id for sp in spaces}
    variants = _variants(ctx.session, ids)
    out = []
    from .masterdata import _pool
    for sp in spaces:
        p_ = _pool(ctx.session, sp.id)  # built once per space for both lists (fresh: the page shows what is learned now)
        out.append(SpaceLearned(space_id=sp.id, name=sp.name, kind=sp.kind, suggestions=_entries(ctx.session, sp.id, p_),
                                variants=[v for v in variants if v["space_id"] == sp.id], costs=_cost_entries(ctx.session, sp.id, p_)))
    admin = not ctx.user_id or auth.is_admin(ctx.session, ctx.user_id)
    return LearnedOut(spaces=out, all_variants=_variants(ctx.session, None) if admin else None)


def _forget(session, space_id: str, key: str) -> int:
    from .masterdata import _pool, forget_pool
    kind, _, item = key.partition(":")
    if kind == "cost":
        return _forget_cost(session, space_id, key, item)
    if kind not in KINDS or not item:
        raise CommandError("Unknown entry.", 404, code="not_found")
    p = _pool(session, space_id)
    group = {"tag": p["tags"], "correspondent": p["correspondents"], "doc_type": p["doc_types"]}[kind]
    words = next((it.get("learned") or [] for it in group if it["id"] == item), [])
    q = select(m.Document.id).where(m.Document.space_id == space_id)
    q = q.join(m.DocumentTag, m.DocumentTag.document_id == m.Document.id).where(m.DocumentTag.tag_id == item) if kind == "tag" \
        else q.where((m.Document.correspondent_id if kind == "correspondent" else m.Document.doc_type_id) == item)
    st = state(session, space_id)
    st["forgot"][key] = sorted({*(st["forgot"].get(key) or []), *words})
    st["skip"][key] = sorted({*(st["skip"].get(key) or []), *session.scalars(q)})
    st["used"].pop(key, None)
    st["corrected"].pop(key, None)
    _save(session, space_id, st)
    forget_pool(space_id)
    return len(words)


def _forget_cost(session, space_id: str, key: str, item: str) -> int:
    from .masterdata import _pool, forget_pool
    code, _, cat = item.partition(":")
    if not code or not cat:
        raise CommandError("Unknown entry.", 404, code="not_found")
    words = ((_pool(session, space_id).get("costs") or {}).get(code) or {}).get(cat) or []
    st = state(session, space_id)
    st["forgot"][key] = sorted({*(st["forgot"].get(key) or []), *words})
    st["skip"][key] = sorted({*(st["skip"].get(key) or []), *session.scalars(_cost_docs(session, space_id, code, cat, live_only=False))})
    st["used"].pop(key, None)
    st["corrected"].pop(key, None)
    _save(session, space_id, st)
    forget_pool(space_id)
    return len(words)


@command("learned.forget", "Delete a learned suggestion entry of a space (its current words are no longer learned)", input=ForgetIn,
         output=s.Ok, method="POST", path="/learned/forget", kind="propose")
def forget(ctx: Context, p: ForgetIn) -> s.Ok:
    from . import auth
    from .auditlog import audit
    auth.require(ctx, p.space_id, write=True)
    n = _forget(ctx.session, p.space_id, p.key)
    audit(ctx.session, ctx.actor, "learned_forget", None, {"space": p.space_id, "entry": p.key, "words": n})
    return s.Ok()


@command("learned.reset", "Reset what was learned for a space: suggestions, shared-inbox recipient variants or cost categories of objects",
         input=ResetIn, output=s.Ok, method="POST", path="/learned/reset", kind="propose")
def reset(ctx: Context, p: ResetIn) -> s.Ok:
    from . import auth, routing
    from .auditlog import audit
    if p.section not in SECTIONS:
        raise CommandError("section: suggestions, variants or costs.")
    auth.require(ctx, p.space_id, write=True)
    n = 0
    if p.section == "suggestions":
        for e in _entries(ctx.session, p.space_id):
            n += _forget(ctx.session, p.space_id, e.key)
    elif p.section == "variants":
        for row in ctx.session.scalars(select(routing.RecipientVariant).where(routing.RecipientVariant.space_id == p.space_id)):
            ctx.session.delete(row)
            n += 1
    else:
        for c in _cost_entries(ctx.session, p.space_id):
            n += _forget_cost(ctx.session, p.space_id, c.key, c.key.removeprefix("cost:"))
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "learned_reset", None, {"space": p.space_id, "section": p.section, "count": n})
    return s.Ok()
