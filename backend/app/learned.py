"""What Docs has learned, visible and correctable (Kristian 2026-12-11: „Erlerntes einsehbar.“).

Docs learns in three places, all per space:
- suggestions: the words a tag, correspondent or document type is recognised by, learned from the documents of a
  space that carry it (masterdata.pool). Deleting such an entry makes it no longer learn from the documents it had
  learned from (documents tagged later teach it anew); resetting a space does that for every entry.
- shared-inbox recipient variants: how a recipient was written on letters (routing.RecipientVariant).
- CSV column mappings: per account (banking.Account.csv_mapping).
Filing rules are never learned: matching rules are set by a person in Settings › Filing.

Per space, a Setting row `learned:<space id>` keeps the deleted words (`forgot`, shown) and the documents an entry no
longer learns from (`skip`: those it had learned from when it was deleted), how often an entry was used for a
suggestion and when last (`used`), and how often a person corrected such a suggestion (`corrected`). A person sees and
changes only what was learned for spaces they may write; administrators also every recipient variant (they come from
the shared inbox). Nothing here shows text of a space the person cannot read."""
from datetime import datetime, timezone

from sqlalchemy import func, select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

PREFIX = "learned:"
SECTIONS = ("suggestions", "variants", "csv")
KINDS = ("tag", "correspondent", "doc_type")


def _row(session, space_id: str | None):
    return session.get(m.Setting, f"{PREFIX}{space_id or '-'}")


def state(session, space_id: str | None) -> dict:
    row = _row(session, space_id)
    v = dict(row.value or {}) if row is not None else {}
    return {"forgot": dict(v.get("forgot") or {}), "skip": dict(v.get("skip") or {}), "used": dict(v.get("used") or {}),
            "corrected": dict(v.get("corrected") or {})}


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
    st = state(session, space_id)
    key = f"{w['kind']}:{w['id']}"
    st["corrected"][key] = int(st["corrected"].get(key) or 0) + 1
    _save(session, space_id, st)


def note_tag_removed(session, space_id: str | None, sug: dict | None, tag_id: str) -> None:
    for t in (sug or {}).get("tags") or []:
        w = t.get("why") if isinstance(t, dict) else None
        if w and w.get("by") == "learned" and w.get("id") == tag_id and space_id is not None:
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
    documents: int = s.Field(description="Documents of the space that carry it (what it learned from: confirmed by people)")
    used: int = 0
    last_used: str | None = None
    corrected: int = s.Field(0, description="How often a person changed such a suggestion")
    forgotten: int = s.Field(0, description="Words deleted before (no longer learned)")


class CsvEntry(s.BaseModel):
    account_id: str
    name: str
    preset: str | None = None
    delimiter: str = ""
    decimal: str = ""
    date_format: str = ""
    columns: dict = {}


class SpaceLearned(s.BaseModel):
    space_id: str
    name: str
    kind: str
    suggestions: list[Entry]
    variants: list[dict] = s.Field(description="Shared-inbox recipient variants pointing to this space")
    csv: list[CsvEntry]


class LearnedOut(s.BaseModel):
    spaces: list[SpaceLearned]
    all_variants: list[dict] | None = s.Field(None, description="Administrators: every recipient variant of the shared inbox")
    filing_rules: list[str] = s.Field([], description="Filing rules are not learned (always empty); matching rules are in Settings › Filing")


class ForgetIn(s.BaseModel):
    space_id: str
    key: str = s.Field(description="The entry: tag:<id>, correspondent:<id> or doc_type:<id>")


class ResetIn(s.BaseModel):
    space_id: str
    section: str = s.Field(description="suggestions | variants | csv")


def _spaces(ctx: Context) -> list:
    from .auth import Space, seed, writable
    ids = writable(ctx.session, ctx.user_id or seed(ctx.session).id)
    return list(ctx.session.scalars(select(Space).where(Space.id.in_(ids), Space.kind != "inbox").order_by(Space.kind, Space.name)))


def _entries(session, space_id: str) -> list[Entry]:
    from .masterdata import _pool
    p = _pool(session, space_id)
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
            u = st["used"].get(key) or {}
            out.append(Entry(key=key, kind=kind, id=it["id"], name=it["name"], words=it["learned"], documents=session.scalar(q) or 0,
                             used=int(u.get("n") or 0), last_used=u.get("last"), corrected=int(st["corrected"].get(key) or 0),
                             forgotten=len(st["forgot"].get(key) or [])))
    return out


def _variants(session, space_ids: set[str] | None) -> list[dict]:
    from . import routing
    out = routing.variants(Context(session, "learned", "ui"), s.Empty()).items
    return [v.model_dump() for v in out if space_ids is None or v.space_id in space_ids]


@command("learned.list", "What Docs has learned for the spaces I may write: suggestion words, shared-inbox recipient variants, CSV "
         "column mappings", input=s.Empty, output=LearnedOut, method="GET", path="/learned")
def list_learned(ctx: Context, p: s.Empty) -> LearnedOut:
    from . import auth, banking
    spaces = _spaces(ctx)
    ids = {sp.id for sp in spaces}
    variants = _variants(ctx.session, ids)
    accounts = list(ctx.session.scalars(select(banking.Account).where(banking.Account.space_id.in_(ids), banking.Account.csv_mapping.is_not(None))))
    out = []
    for sp in spaces:
        csv = [CsvEntry(account_id=a.id, name=a.name, **{k: (a.csv_mapping or {}).get(k) or ("" if k != "columns" else {})
                                                         for k in ("delimiter", "decimal", "date_format", "columns")},
                        preset=(a.csv_mapping or {}).get("preset")) for a in accounts if a.space_id == sp.id]
        out.append(SpaceLearned(space_id=sp.id, name=sp.name, kind=sp.kind, suggestions=_entries(ctx.session, sp.id),
                                variants=[v for v in variants if v["space_id"] == sp.id], csv=csv))
    admin = not ctx.user_id or auth.is_admin(ctx.session, ctx.user_id)
    return LearnedOut(spaces=out, all_variants=_variants(ctx.session, None) if admin else None)


def _forget(session, space_id: str, key: str) -> int:
    from .masterdata import _pool, forget_pool
    kind, _, item = key.partition(":")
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


@command("learned.forget", "Delete a learned suggestion entry of a space (its current words are no longer learned)", input=ForgetIn,
         output=s.Ok, method="POST", path="/learned/forget", kind="propose")
def forget(ctx: Context, p: ForgetIn) -> s.Ok:
    from . import auth
    from .auditlog import audit
    auth.require(ctx, p.space_id, write=True)
    n = _forget(ctx.session, p.space_id, p.key)
    audit(ctx.session, ctx.actor, "learned_forget", None, {"space": p.space_id, "entry": p.key, "words": n})
    return s.Ok()


@command("learned.reset", "Reset what was learned for a space: suggestions, shared-inbox recipient variants or CSV column mappings",
         input=ResetIn, output=s.Ok, method="POST", path="/learned/reset", kind="propose")
def reset(ctx: Context, p: ResetIn) -> s.Ok:
    from . import auth, banking, routing
    from .auditlog import audit
    if p.section not in SECTIONS:
        raise CommandError("section: suggestions, variants or csv.")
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
        for a in ctx.session.scalars(select(banking.Account).where(banking.Account.space_id == p.space_id)):
            if a.csv_mapping is not None:
                a.csv_mapping = None
                n += 1
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "learned_reset", None, {"space": p.space_id, "section": p.section, "count": n})
    return s.Ok()
