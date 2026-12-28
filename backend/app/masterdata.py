"""Master data shared by every space: tags (labels and status), correspondents and document types, with their
matching; the pool of names the suggestions pick from (cached per space). Correspondents and document types share one
implementation (`_Names`): they differ only in the model, the document column and the length of the name."""
import re
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, or_, select

from . import models as m
from . import schemas as s
from . import search, suggest
from .auditlog import audit
from .commands import CommandError, Context, command

STATUS_TAGS = [("todo", "#A86400"), ("done", "#2E7D32"), ("important", "#C62828"), ("unpaid", "#C62828"), ("paid", "#1F6FD1"), ("tax", "#6A1B9A")]
# Built-in document types; the app shows them in the reader's language (frontend: dt_<code>). Payment reminders and
# credit notes since 2026-12-12 (owner: „Belegaeten ok“), till receipts (Kassenbon, receipts.py) since 2026-12-14.
DOC_TYPES = [("invoice", "Invoice"), ("contract", "Contract"), ("letter", "Letter"), ("receipt", "Receipt"),
             ("till_receipt", "Till receipt"), ("insurance", "Insurance"), ("tax", "Tax"), ("payslip", "Payslip"),
             ("statement", "Statement"), ("reminder", "Payment reminder"), ("credit_note", "Credit note"), ("other", "Other")]


def seed(session) -> None:
    """Status tags and document types, at every start: what is missing is added, so an installation of before gets the
    types of a newer version. A type is there by its code, a payment reminder or credit note also by the name a person
    gave their own type ("Mahnung", "Gutschrift", "Avoir" …, suggest.TYPE_NAMES): then the built-in one is not added and
    the person's type is left as it is."""
    for name, color in STATUS_TAGS:
        if not session.scalars(select(m.Tag).where(m.Tag.name == name, m.Tag.kind == "status")).first():
            session.add(m.Tag(name=name, kind="status", color=color))
    have = [(t.code, t.name) for t in session.scalars(select(m.DocType))]
    for code, name in DOC_TYPES:
        if suggest.type_named(code, have) is None:
            session.add(m.DocType(code=code, name=name))
            have.append((code, name))
    session.commit()


def settle_types(session) -> list[str]:
    """After a restore: a built-in payment reminder or credit note type that the installation's first start made, while
    the restored set brought the person's own type of that name ("Mahnung"), is removed when nothing uses it (no
    document, no workflow) and nobody changed it – else the person would see the type twice. Returns the codes removed."""
    from .workflows import Workflow
    gone = []
    defaults = dict(DOC_TYPES)
    types = list(session.scalars(select(m.DocType)))
    for code in suggest.TYPE_NAMES:
        built = next((t for t in types if t.code == code), None)
        if built is None or built.name != defaults[code] or built.match or (built.matching or "auto") != "auto":
            continue
        if suggest.type_named(code, [(t.code, t.name) for t in types if t is not built]) is None:
            continue
        if session.scalar(select(m.Document.id).where(m.Document.doc_type_id == built.id).limit(1)) is not None:
            continue
        if any(_names_type(w.conditions, code) or _names_type(w.actions, code) for w in session.scalars(select(Workflow))):
            continue
        session.delete(built)
        types.remove(built)
        gone.append(code)
    if gone:
        session.flush()
        forget_pool(all_spaces=True)
    return gone


def _names_type(steps, code: str) -> bool:
    """A workflow's conditions or actions name this document type."""
    for x in steps or []:
        if isinstance(x, dict) and x.get("field") == "doc_type":
            v = x.get("value")
            if code == v or (isinstance(v, list) and code in v):
                return True
    return False


# Who sets a tag besides an app (an app's tag carries the app's name, set only with its service token: documents.tag_document)
TAG_SOURCES = frozenset({"user", "ai", "rule", "rules", "llm", "mail"})


def _tag(t: m.Tag, source: str | None = None) -> s.TagOut:
    return s.TagOut(id=t.id, name=t.name, kind=t.kind, color=t.color, parent_id=t.parent_id, group=t.group, match=t.match,
                    matching=t.matching or "auto", source=source, source_app=bool(source) and source not in TAG_SOURCES)


# --- tag hierarchy (owner 2026-12-14: „… der Tag-Hierarchie“) ------------------------------------------------------
# A label may sit under another label (Tag.parent_id). A filter on a tag also finds the documents of every tag below it.
# The tree is read whole from the small tag table and walked in Python: the same on SQLite and PostgreSQL, safe against
# a cycle that came in from outside (a restore, an import), and the list's filter stays "tag_id IN (…)" on the index.

MAX_TAG_DEPTH = 5  # levels, a tag at the top is level 1


@dataclass
class TagTree:
    parent: dict[str, str | None]  # tag id → parent id
    children: dict[str, list[str]]
    by_name: dict[str, list[str]]  # lower-case name → tag ids (names are unique only under one parent)
    names: dict[str, str]

    def below(self, roots) -> set[str]:
        """These tags and every tag under them (cycle-safe)."""
        seen: set[str] = set()
        stack = list(roots)
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            stack.extend(self.children.get(x, ()))
        return seen

    def ancestors(self, tag_id: str) -> list[str]:
        """Parent, grandparent … up to the top (a cycle stops the walk)."""
        out: list[str] = []
        x = self.parent.get(tag_id)
        while x and x not in out and x != tag_id:
            out.append(x)
            x = self.parent.get(x)
        return out

    def ids(self, names, exact: bool = False) -> set[str]:
        """The tags of these names (any letter case) and, unless `exact`, every tag under them."""
        hit = [i for n in names for i in self.by_name.get((n or "").strip().lower(), [])]
        return set(hit) if exact else self.below(hit)

    def height(self, tag_id: str) -> int:
        """Levels of the subtree under and with this tag (a tag without children: 1)."""
        best, stack, seen = 1, [(tag_id, 1)], set()
        while stack:
            x, level = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            best = max(best, level)
            stack.extend((c, level + 1) for c in self.children.get(x, ()))
        return best

    def path(self, tag_id: str) -> str:
        return " › ".join(self.names.get(x, "") for x in [*reversed(self.ancestors(tag_id)), tag_id])


def tag_tree(session) -> TagTree:
    tree = TagTree({}, {}, {}, {})
    for tag_id, parent_id, name in session.execute(select(m.Tag.id, m.Tag.parent_id, m.Tag.name)):
        tree.parent[tag_id] = parent_id
        tree.names[tag_id] = name
        tree.by_name.setdefault(name.lower(), []).append(tag_id)
        if parent_id:
            tree.children.setdefault(parent_id, []).append(tag_id)
    return tree


def _check_parent(session, t: m.Tag, parent_id: str | None, name: str | None = None) -> None:
    """A label under another label: not under itself or a tag below it, at most MAX_TAG_DEPTH levels, no second tag of
    the same name under one parent. Status tags stay at the top (tasks and workflows use them)."""
    name = name if name is not None else t.name
    if parent_id:
        parent = session.get(m.Tag, parent_id)
        if parent is None:
            raise CommandError("Parent tag not found.", 404, code="tag_parent_not_found")
        if t.id is not None and parent_id == t.id:
            raise CommandError("A tag cannot be its own parent.", 400, code="tag_parent_self")
        if t.kind == "status" or parent.kind == "status":
            raise CommandError("Status tags stay at the top level and hold no tags below them.", 400, code="tag_parent_status")
        tree = tag_tree(session)
        if t.id is not None and parent_id in tree.below([t.id]):
            raise CommandError("A tag cannot go under a tag below it (that would be a circle).", 400, code="tag_cycle")
        depth = 1 + len(tree.ancestors(parent_id)) + (tree.height(t.id) if t.id in tree.parent else 1)
        if depth > MAX_TAG_DEPTH:
            raise CommandError(f"Tags nest at most {MAX_TAG_DEPTH} levels deep.", 400, code="tag_too_deep", max_depth=MAX_TAG_DEPTH)
    if parent_id and session.scalars(select(m.Tag.id).where(m.Tag.name == name, m.Tag.kind == t.kind, m.Tag.parent_id == parent_id,
                                                            *([m.Tag.id != t.id] if t.id else []))).first():
        raise CommandError(f"„{name}“ already exists under this parent.", 409, code="tag_exists")


# --- names --------------------------------------------------------------------------------------------

def _correspondent(session, name: str) -> m.Correspondent:
    c = session.scalars(select(m.Correspondent).where(func.lower(m.Correspondent.name) == name.strip().lower())).first()
    if c is None:
        c = m.Correspondent(name=name.strip()[:200])
        session.add(c)
        session.flush()
    return c


def _doc_type(session, code: str) -> m.DocType:
    """The type of this code; for a built-in reminder or credit note code the person's own type of that name when the
    built-in one is not there; else a new type."""
    t = session.scalars(select(m.DocType).where(m.DocType.code == code)).first()
    if t is None and code in suggest.TYPE_NAMES:
        own = suggest.type_named(code, [(x.code, x.name) for x in session.scalars(select(m.DocType))])
        t = session.scalars(select(m.DocType).where(m.DocType.code == own)).first() if own else None
    if t is None:
        t = m.DocType(code=code[:40], name=code[:120].capitalize())
        session.add(t)
        session.flush()
    return t


def _tag_by_name(session, name: str, create: bool = True, group: str | None = None) -> m.Tag | None:
    name = name.strip()
    # the exact name too: SQLite's lower() leaves letters beyond ASCII as they are ("Ärzte")
    t = session.scalars(select(m.Tag).where(or_(m.Tag.name == name, func.lower(m.Tag.name) == name.lower())).order_by(m.Tag.kind.desc())).first()
    if t is None and create:
        t = m.Tag(name=name[:120], kind="label", group=(group or None))
        session.add(t)
        session.flush()
    return t


# --- suggestions pool: cached per space (P3) ------------------------------------------------------------------------

POOL_SECONDS = 600
_pools: dict[str | None, tuple[float, dict]] = {}


def forget_pool(space_id: str | None = None, all_spaces: bool = False) -> None:
    """Drop cached pools: after tag, correspondent or type changes (all), or after a document of a space was tagged."""
    if all_spaces:
        _pools.clear()
    else:
        _pools.pop(space_id, None)


def pool(session, space_id: str | None = None) -> dict:
    """The existing tags, correspondents and types the suggestions pick from; `auto` items carry words learned from
    the documents of the same space that already have them (as Paperless-ngx learns its matching). Learned words never
    cross spaces. Cached for a few minutes per space; changes to tags and names drop the cache."""
    import time
    hit = _pools.get(space_id)
    if hit and time.monotonic() - hit[0] < POOL_SECONDS:
        return hit[1]
    out = _pool(session, space_id)
    _pools[space_id] = (time.monotonic(), out)
    return out


def ranked(counts) -> list[tuple[str, int]]:
    """Words by how many documents have them, ties in alphabetical order: what is learned does not depend on the order
    the documents come from the database (a restore into PostgreSQL returns them in another order)."""
    return sorted(counts.items(), key=lambda wn: (-wn[1], wn[0]))


def _pool(session, space_id: str | None) -> dict:
    from collections import Counter
    live = select(m.Document).where(m.Document.deleted_at.is_(None))
    if space_id is not None:
        live = live.where(m.Document.space_id == space_id)
    total = session.scalar(select(func.count()).select_from(live.subquery())) or 1
    doc_freq: Counter = Counter()
    docs_words: dict[str, set[str]] = {}
    for d in session.scalars(live.order_by(m.Document.created_at.desc()).limit(2000)):
        ws = suggest.words(f"{d.title} {(d.text or '')[:20000]}")
        docs_words[d.id] = ws
        doc_freq.update(ws)

    def learned(doc_ids: list[str], aside: list[str] | None = None) -> list[str]:
        """`aside`: documents that carry the entry but do not teach it (a batch's all but first): neither for nor
        against its words."""
        if len(doc_ids) < 2:
            return []
        c: Counter = Counter()
        for i in doc_ids:
            c.update(docs_words.get(i, set()))
        apart: Counter = Counter()
        for i in aside or []:
            apart.update(docs_words.get(i, set()))
        need = max(2, int(len(doc_ids) * 0.6))
        # a word is distinctive when it is rare among the OTHER documents of the space (the address on every letter is
        # not); a space that holds little else still learns (learning test suite: a holiday-house space with one supplier)
        others = max(0, total - len(doc_ids) - len(aside or []))
        # only words in at least `need` documents can qualify: sorting just those gives the same first 400 (cheaper)
        top = ranked({w: n for w, n in c.items() if n >= need})[:400]
        return [w for w, n in top if doc_freq[w] - n - apart[w] <= max(1, others * 0.5)][:30]

    from . import learned as learned_state
    skip = learned_state.skipped(session, space_id)
    hushed = learned_state.quiet(session, space_id)
    learned_from = learned

    def keep(key: str, doc_ids: list[str]) -> list[str]:  # documents of an entry deleted on the Learned page teach it no more
        gone = set(skip.get(key, []))
        quiet = set(hushed.get(key, []))  # a batch is one decision: only its first document teaches
        return learned_from([i for i in doc_ids if i not in gone and i not in quiet], [i for i in doc_ids if i in quiet and i not in gone])

    # which of the sampled documents carry which tag, correspondent and type: three queries for the whole pool
    # instead of one per tag, correspondent and type (load test: 1,500 correspondents took minutes)
    by_tag: dict[str, list[str]] = {}
    by_corr: dict[str, list[str]] = {}
    by_type: dict[str, list[str]] = {}
    sample = list(docs_words)
    for start in range(0, len(sample), 500):
        part = sample[start:start + 500]
        for doc_id, tag_id in session.execute(select(m.DocumentTag.document_id, m.DocumentTag.tag_id).where(m.DocumentTag.document_id.in_(part))):
            by_tag.setdefault(tag_id, []).append(doc_id)
        for doc_id, corr_id, type_id in session.execute(select(m.Document.id, m.Document.correspondent_id, m.Document.doc_type_id)
                                                        .where(m.Document.id.in_(part))):
            if corr_id:
                by_corr.setdefault(corr_id, []).append(doc_id)
            if type_id:
                by_type.setdefault(type_id, []).append(doc_id)
    tags = []
    for t in session.scalars(select(m.Tag)):
        item = {"id": t.id, "name": t.name, "group": t.group, "kind": t.kind, "match": t.match, "matching": t.matching or "auto"}
        if t.kind == "status":
            item["matching"] = t.matching if t.matching != "auto" else "none"
        elif item["matching"] == "auto":
            item["learned"] = keep(f"tag:{t.id}", by_tag.get(t.id, []))
        tags.append(item)
    corrs = []
    for c in session.scalars(select(m.Correspondent)):
        item = {"id": c.id, "name": c.name, "match": c.match, "matching": c.matching or "auto"}
        if item["matching"] == "auto":
            item["learned"] = keep(f"correspondent:{c.id}", by_corr.get(c.id, []))
        corrs.append(item)
    types = []
    for dt in session.scalars(select(m.DocType)):
        item = {"id": dt.id, "code": dt.code, "name": dt.code, "label": dt.name, "match": dt.match, "matching": dt.matching or "auto"}
        if item["matching"] == "auto":  # learned like tags (the code itself is no word of a letter)
            item["learned"] = keep(f"doc_type:{dt.id}", by_type.get(dt.id, []))
        types.append(item)
    from . import objects  # cost categories of objects: learned from the confirmed costs of the space (objects.py)
    costs = objects.learned_words(session, space_id, learned_from, keep, docs_words)
    return {"tags": tags, "correspondents": corrs, "doc_types": types, "costs": costs}


def suggest_for(session, text: str, space_id: str | None, einvoice: dict | None = None, receipt: dict | None = None) -> dict:
    """Suggestions for a text in a space (the pool of that space), noting which learned entries were used. `einvoice`:
    what a document's e-invoice holds (einvoice_docs, field `_einvoice`), `receipt`: the TSE code of a receipt
    (receipts.py, field `_receipt`): their values beat the text's."""
    from . import ai_hints, learned, region
    the_pool = pool(session, space_id)
    hints = ai_hints.hints_for(session, space_id, all_types=True)
    if hints:  # a copy: the pool itself is kept for the space (_pools)
        the_pool = {**the_pool, "hints": hints}
    out = suggest.suggest(text, the_pool, region.date_order(session))
    if receipt:
        from . import receipts
        out = receipts.overlay(out, receipt, the_pool)
    if einvoice:
        from . import einvoice_docs
        out = einvoice_docs.overlay(out, einvoice, the_pool)
    learned.note_used(session, space_id, out)
    return out


def _readable(ctx: Context):
    """Only documents the asking person may read count (internal jobs see everything)."""
    from . import auth
    return m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]) if ctx.user_id else True


def _counts(ctx: Context, col) -> dict:
    return dict(ctx.session.execute(select(col, func.count()).where(m.Document.deleted_at.is_(None), col.is_not(None), _readable(ctx))
                                    .group_by(col)).all())


MATCHINGS = ("none", "any", "all", "exact", "regex", "auto")


def _check_matching(matching: str | None, match: str | None) -> None:
    if matching and matching not in MATCHINGS:
        raise CommandError(f"matching: {', '.join(MATCHINGS)}")
    if matching == "regex" and match:
        problem = suggest.regex_problem(match)
        if problem:
            raise CommandError(f"Regular expression: {problem}", 400, code="bad_regex")


def _named(x, counts: dict) -> s.NamedOut:
    return s.NamedOut(id=x.id, name=x.name, code=getattr(x, "code", None), match=x.match, matching=x.matching or "auto", count=counts.get(x.id, 0))


# --- tags -----------------------------------------------------------------------------------------------

@command("tag.list", "All tags (labels and status) with parent, path and document counts (count: carrying the tag itself; "
         "count_tree: carrying it or a tag below it, each document once)", input=s.Empty, output=s.TagList, method="GET", path="/tags")
def list_tags(ctx: Context, p: s.Empty) -> s.TagList:
    live = (m.Document.deleted_at.is_(None), _readable(ctx))
    counts = dict(ctx.session.execute(select(m.DocumentTag.tag_id, func.count()).join(m.Document)
                                      .where(*live).group_by(m.DocumentTag.tag_id)).all())
    tree = tag_tree(ctx.session)
    items = []
    for t in ctx.session.scalars(select(m.Tag).order_by(m.Tag.kind.desc(), m.Tag.group, m.Tag.name)):
        out = _tag(t)
        out.count = counts.get(t.id, 0)
        out.path = tree.path(t.id)
        below = tree.below([t.id])
        if len(below) == 1:
            out.count_tree = out.count
        elif not any(counts.get(i) for i in below - {t.id}):
            out.count_tree = out.count
        else:  # one query per tag that has tags below it (documents carrying several of them count once)
            out.count_tree = ctx.session.scalar(select(func.count(func.distinct(m.DocumentTag.document_id))).join(m.Document)
                                                .where(m.DocumentTag.tag_id.in_(sorted(below)), *live)) or 0
        items.append(out)
    return s.TagList(items=items)


@command("tag.create", "Create a label or status tag", input=s.TagIn, output=s.TagOut, method="POST", path="/tags", kind="write", shared=True)
def create_tag(ctx: Context, p: s.TagIn) -> s.TagOut:
    forget_pool(all_spaces=True)
    if p.kind not in ("label", "status"):
        raise CommandError("kind is label or status.")
    _check_matching(p.matching, p.match)
    t = m.Tag(name=p.name.strip()[:120], kind=p.kind, color=p.color, group=p.group, match=p.match, matching=p.matching)
    _check_parent(ctx.session, t, p.parent_id or None)
    t.parent_id = p.parent_id or None
    ctx.session.add(t)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "tag_create", None, {"name": t.name})
    return _tag(t)


@command("tag.update", "Rename or recolour a tag, change its group or matching, or put it under another tag (parent_id; \"\" moves it "
         "to the top level)", input=s.TagUpdateIn, output=s.TagOut, method="PATCH", path="/tags/{id}", kind="write", shared=True)
def update_tag(ctx: Context, p: s.TagUpdateIn) -> s.TagOut:
    forget_pool(all_spaces=True)
    t = ctx.session.get(m.Tag, p.id)
    if t is None:
        raise CommandError("Tag not found.", 404)
    _check_matching(p.matching, p.match if p.match is not None else t.match)
    name = p.name.strip()[:120] if p.name and p.name.strip() else t.name
    parent_id = t.parent_id if p.parent_id is None else (p.parent_id or None)
    if parent_id != t.parent_id or name != t.name:
        _check_parent(ctx.session, t, parent_id, name)
    if parent_id != t.parent_id:
        before = t.parent_id
        t.parent_id = parent_id
        audit(ctx.session, ctx.actor, "tag_parent", None, {"name": name, "from": before, "to": parent_id})
    if p.name and p.name.strip():
        t.name = name
    if p.color:
        t.color = p.color
    for k in ("group", "match", "matching"):
        if getattr(p, k) is not None:
            setattr(t, k, getattr(p, k) or None if k != "matching" else getattr(p, k))
    return _tag(t)


@command("tag.delete", "Delete a tag (documents keep everything else)", input=s.IdIn, output=s.Ok, method="DELETE", path="/tags/{id}", kind="propose", shared=True)
def delete_tag(ctx: Context, p: s.IdIn) -> s.Ok:
    forget_pool(all_spaces=True)
    t = ctx.session.get(m.Tag, p.id)
    if t is None:
        raise CommandError("Tag not found.", 404)
    if t.kind == "status":
        raise CommandError("Status tags stay (tasks and workflows use them).", 409)
    _lift_children(ctx.session, t, t.parent_id)
    ctx.session.delete(t)
    audit(ctx.session, ctx.actor, "tag_delete", None, {"name": t.name})
    return s.Ok()


def _lift_children(session, t: m.Tag, to: str | None) -> None:
    """The tags right under `t` move to `to` (deleting: its parent, or the top level); one whose name is taken there
    goes to the top level instead (names are unique only under one parent)."""
    for child in list(session.scalars(select(m.Tag).where(m.Tag.parent_id == t.id))):
        clash = to is not None and session.scalars(select(m.Tag.id).where(m.Tag.name == child.name, m.Tag.kind == child.kind,
                                                                          m.Tag.parent_id == to, m.Tag.id != child.id)).first()
        child.parent_id = None if clash or to == child.id else to
    session.flush()


@command("tag.merge", "Merge two tags (documents carry the one that stays)", input=s.MergeIn, output=s.TagOut, method="POST",
         path="/tags/{id}/merge", kind="propose", shared=True)
def merge_tag(ctx: Context, p: s.MergeIn) -> s.TagOut:
    forget_pool(all_spaces=True)
    a, b = ctx.session.get(m.Tag, p.id), ctx.session.get(m.Tag, p.into)
    if a is None or b is None or a.id == b.id:
        raise CommandError("Tag not found.", 404)
    if a.kind == "status":
        raise CommandError("Status tags stay (tasks and workflows use them).", 409)
    have = set(ctx.session.scalars(select(m.DocumentTag.document_id).where(m.DocumentTag.tag_id == b.id)))
    moved = 0
    for dt in list(ctx.session.scalars(select(m.DocumentTag).where(m.DocumentTag.tag_id == a.id))):
        if dt.document_id not in have:
            ctx.session.add(m.DocumentTag(document_id=dt.document_id, tag_id=b.id, source=dt.source))
            moved += 1
        ctx.session.delete(dt)
    if a.id in tag_tree(ctx.session).ancestors(b.id):  # the one that stays was below: it takes the other's place first
        taken = a.parent_id and ctx.session.scalars(select(m.Tag.id).where(m.Tag.name == b.name, m.Tag.kind == b.kind,
                                                                           m.Tag.parent_id == a.parent_id, m.Tag.id != b.id)).first()
        b.parent_id = None if taken else a.parent_id
        ctx.session.flush()
    _lift_children(ctx.session, a, b.id)
    ctx.session.delete(a)
    audit(ctx.session, ctx.actor, "tag_merge", None, {"from": a.name, "into": b.name, "documents": moved})
    return _tag(b)


# --- correspondents and document types (one implementation) ------------------------------------------------------

@dataclass(frozen=True)
class _Names:
    model: Any  # m.Correspondent | m.DocType
    column: Any  # the document column that points at it
    what: str  # "Correspondent" | "Document type" (messages)
    action: str  # audit action prefix
    name_len: int
    key: str  # what the audit entry of a deletion names: "name" or "code"


CORRESPONDENT_NAMES = _Names(m.Correspondent, m.Document.correspondent_id, "Correspondent", "correspondent", 200, "name")
DOC_TYPE_NAMES = _Names(m.DocType, m.Document.doc_type_id, "Document type", "doc_type", 120, "code")


def _list(ctx: Context, k: _Names) -> s.NamedList:
    counts = _counts(ctx, k.column)
    return s.NamedList(items=[_named(x, counts) for x in ctx.session.scalars(select(k.model).order_by(k.model.name))])


def _create(ctx: Context, k: _Names, p: s.NamedIn, **values):
    x = k.model(name=p.name.strip()[:k.name_len], match=p.match or None, matching=p.matching, **values)
    ctx.session.add(x)
    ctx.session.flush()
    return x


def _get(ctx: Context, k: _Names, item_id: str):
    x = ctx.session.get(k.model, item_id)
    if x is None:
        raise CommandError(f"{k.what} not found.", 404)
    return x


def _update(ctx: Context, k: _Names, p: s.MatchIn) -> s.NamedOut:
    forget_pool(all_spaces=True)
    x = _get(ctx, k, p.id)
    _check_matching(p.matching, p.match)
    if p.name:
        x.name = p.name.strip()[:k.name_len]
    if p.match is not None:
        x.match = p.match or None
    if p.matching:
        x.matching = p.matching
    return _named(x, _counts(ctx, k.column))


def _merge(ctx: Context, k: _Names, p: s.MergeIn) -> s.NamedOut:
    forget_pool(all_spaces=True)
    a, b = ctx.session.get(k.model, p.id), ctx.session.get(k.model, p.into)
    if a is None or b is None or a.id == b.id:
        raise CommandError(f"{k.what} not found.", 404)
    docs = list(ctx.session.scalars(select(m.Document).where(k.column == a.id)))
    for d in docs:
        setattr(d, k.column.key, b.id)
    words = " ".join(x for x in (b.match, a.match) if x) if a.matching == b.matching and a.matching in ("any", "all") else b.match
    b.match = words
    ctx.session.delete(a)
    ctx.session.flush()
    for d in docs:
        search.index(ctx.session, d)
    audit(ctx.session, ctx.actor, f"{k.what.lower().replace(' ', '_')}_merge", None, {"from": a.name, "into": b.name, "documents": len(docs)})
    return _named(b, _counts(ctx, k.column))


def _delete(ctx: Context, k: _Names, p: s.IdIn) -> s.Ok:
    forget_pool(all_spaces=True)
    x = _get(ctx, k, p.id)
    for d in ctx.session.scalars(select(m.Document).where(k.column == x.id)):
        setattr(d, k.column.key, None)
    ctx.session.delete(x)
    audit(ctx.session, ctx.actor, f"{k.action}_delete", None, {k.key: getattr(x, k.key)})
    return s.Ok()


@command("correspondent.list", "All correspondents with document counts", input=s.Empty, output=s.NamedList, method="GET", path="/correspondents")
def list_correspondents(ctx: Context, p: s.Empty) -> s.NamedList:
    return _list(ctx, CORRESPONDENT_NAMES)


@command("correspondent.create", "Create a correspondent (company, authority, person) with optional matching",
         input=s.NamedIn, output=s.NamedOut, method="POST", path="/correspondents", kind="write", shared=True)
def create_correspondent(ctx: Context, p: s.NamedIn) -> s.NamedOut:
    forget_pool(all_spaces=True)
    _check_matching(p.matching, p.match)
    if ctx.session.scalars(select(m.Correspondent).where(func.lower(m.Correspondent.name) == p.name.strip().lower())).first():
        raise CommandError(f"„{p.name}“ already exists.", 409)
    c = _create(ctx, CORRESPONDENT_NAMES, p)
    audit(ctx.session, ctx.actor, "correspondent_create", None, {"name": c.name})
    return _named(c, {})


@command("correspondent.update", "Rename a correspondent or set its matching (words, regex, auto)", input=s.MatchIn,
         output=s.NamedOut, method="PATCH", path="/correspondents/{id}", kind="write", shared=True)
def update_correspondent(ctx: Context, p: s.MatchIn) -> s.NamedOut:
    return _update(ctx, CORRESPONDENT_NAMES, p)


@command("correspondent.merge", "Merge two correspondents (documents move to the one that stays)", input=s.MergeIn,
         output=s.NamedOut, method="POST", path="/correspondents/{id}/merge", kind="propose", shared=True)
def merge_correspondent(ctx: Context, p: s.MergeIn) -> s.NamedOut:
    return _merge(ctx, CORRESPONDENT_NAMES, p)


@command("correspondent.delete", "Delete a correspondent (documents stay, without correspondent)", input=s.IdIn, output=s.Ok,
         method="DELETE", path="/correspondents/{id}", kind="propose", shared=True)
def delete_correspondent(ctx: Context, p: s.IdIn) -> s.Ok:
    return _delete(ctx, CORRESPONDENT_NAMES, p)


@command("doc_type.list", "All document types with document counts", input=s.Empty, output=s.NamedList, method="GET", path="/doc-types")
def list_doc_types(ctx: Context, p: s.Empty) -> s.NamedList:
    return _list(ctx, DOC_TYPE_NAMES)


@command("doc_type.create", "Create a document type (e.g. Kontoauszug) with optional matching", input=s.NamedIn, output=s.NamedOut,
         method="POST", path="/doc-types", kind="write", shared=True)
def create_doc_type(ctx: Context, p: s.NamedIn) -> s.NamedOut:
    forget_pool(all_spaces=True)
    _check_matching(p.matching, p.match)
    code = (p.code or re.sub(r"[^a-z0-9]+", "_", p.name.strip().lower()).strip("_"))[:40]
    if not code or ctx.session.scalars(select(m.DocType).where(m.DocType.code == code)).first():
        raise CommandError(f"Code „{code}“ already exists.", 409)
    t = _create(ctx, DOC_TYPE_NAMES, p, code=code)
    audit(ctx.session, ctx.actor, "doc_type_create", None, {"code": code})
    return _named(t, {})


@command("doc_type.update", "Rename a document type or set its matching (the code stays: workflows and the ERP use it)",
         input=s.MatchIn, output=s.NamedOut, method="PATCH", path="/doc-types/{id}", kind="write", shared=True)
def update_doc_type(ctx: Context, p: s.MatchIn) -> s.NamedOut:
    return _update(ctx, DOC_TYPE_NAMES, p)


@command("doc_type.merge", "Merge two document types", input=s.MergeIn, output=s.NamedOut, method="POST",
         path="/doc-types/{id}/merge", kind="propose", shared=True)
def merge_doc_type(ctx: Context, p: s.MergeIn) -> s.NamedOut:
    return _merge(ctx, DOC_TYPE_NAMES, p)


@command("doc_type.delete", "Delete a document type (documents stay, without type)", input=s.IdIn, output=s.Ok, method="DELETE",
         path="/doc-types/{id}", kind="propose", shared=True)
def delete_doc_type(ctx: Context, p: s.IdIn) -> s.Ok:
    return _delete(ctx, DOC_TYPE_NAMES, p)
