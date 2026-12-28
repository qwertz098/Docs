"""Typed custom fields per space (Paperless-ngx comparison, item 10; Kristian 2026-12-13: „und alles Offene dann auch
noch umsetzen."): an administrator (or the sole user) defines fields for a space – text, number, money with currency,
date, yes/no, a choice of options, a web address or a link to another document – and people and agents set their
values on the documents of that space.

- Definitions (`field_def`) belong to one space; names are unique per space (any case). Shared master data like tags:
  with more than one person only administrators change them (`shared`), for agents a change is a proposal.
- Values (`field_value`) are one row per document and field with typed columns, so `document.list` filters and sorts
  by them with an index: measured with 50,000 documents, a condition on the value table took 0.5–3 ms on SQLite and
  PostgreSQL against 20–45 ms for the same condition on the JSON column `document.fields` (which has no index); sorting
  by a field 26 ms (PostgreSQL) and 72 ms (SQLite) against 58 and 28 ms. `document.fields` keeps the values Docs reads
  itself (IBAN, invoice number, mail header, bank file values) and what workflows write as `fields.<name>`.
- Money follows the currency rules (skills/docs/references/currencies.md): an ISO 4217 code (400 `bad_currency`), a
  finite amount below a trillion (400 `bad_amount`), amounts in different currencies are never compared or added – a
  money condition names its currency.
- A value belongs to the field of the document's space: lists and the document show only those; moved to another space,
  a document takes its values to the fields of the same name and type there (the others stay, hidden, until it comes back).
"""
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, and_, delete, func, or_, select
from sqlalchemy.orm import Mapped, aliased, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

TYPES = ("text", "number", "money", "date", "boolean", "select", "url", "document")
OPS = ("eq", "ne", "lt", "gt", "contains", "empty", "not_empty")
MAX_FIELDS = 100  # per space
MAX_TEXT = 1000
MAX_NUMBER = Decimal(10) ** 15
MAX_OPTIONS = 100


def _uuid() -> str:
    return str(uuid.uuid4())


class FieldDef(Base):
    __tablename__ = "field_def"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str] = mapped_column(ForeignKey("space.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    type: Mapped[str] = mapped_column(String(10))
    currency: Mapped[str | None] = mapped_column(String(3))  # money: the currency of a value given as a plain number
    options: Mapped[list | None] = mapped_column(JSON)  # select: the choices, in their order
    position: Mapped[int] = mapped_column(Integer, default=0)
    ai_suggest: Mapped[bool | None] = mapped_column(Boolean)  # the language model may propose values (aifields.py)
    ai_hint: Mapped[str | None] = mapped_column(String(300))  # what the model should look for ("the meter number, 8 digits")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class FieldValue(Base):
    """One value: text, select, url and document (the linked document's id) in v_text; number and money in v_num (money
    with its currency); date in v_date; boolean in v_bool."""
    __tablename__ = "field_value"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    field_id: Mapped[str] = mapped_column(ForeignKey("field_def.id", ondelete="CASCADE"), primary_key=True)
    v_text: Mapped[str | None] = mapped_column(String(MAX_TEXT))
    v_num: Mapped[Decimal | None] = mapped_column(Numeric(24, 6))
    v_date: Mapped[date | None] = mapped_column(Date)
    v_bool: Mapped[bool | None] = mapped_column(Boolean)
    currency: Mapped[str | None] = mapped_column(String(3))
    __table_args__ = (Index("ix_field_value_num", "field_id", "v_num"), Index("ix_field_value_date", "field_id", "v_date"),
                      Index("ix_field_value_text", "field_id", "v_text"))


# --- schemas ----------------------------------------------------------------------------------------------------------

class FieldDefIn(s.BaseModel):
    id: str | None = s.Field(None, description="Empty: a new field; else the field to change (its space and, once it has values, its "
                                               "type stay)")
    space_id: str | None = s.Field(None, description="The space the field belongs to (new fields; default: the personal space)")
    name: str = s.Field(min_length=1, max_length=80)
    type: str = s.Field(description="text | number | money | date | boolean | select | url | document")
    currency: str | None = s.Field(None, description="money: ISO 4217 code of values given as a plain number (required for money)")
    options: list[str] = s.Field([], max_length=MAX_OPTIONS, description="select: the choices (an option in use cannot be removed)")
    position: int | None = s.Field(None, description="Order on the document; empty: a new field comes last, a changed one stays")
    ai_suggest: bool | None = s.Field(None, description="The AI may propose values (shown as suggestions, never written); empty: as it is")
    ai_hint: str | None = s.Field(None, max_length=300, description="What the AI should look for in this field; empty: as it is, '' clears")


class FieldDefOut(s.BaseModel):
    id: str
    space_id: str
    name: str
    type: str
    currency: str | None = None
    options: list[str] = []
    position: int = 0
    used: int = s.Field(0, description="Documents with a value")
    ai_suggest: bool = s.Field(False, description="The AI may propose values")
    ai_hint: str = ""


class FieldDefList(s.BaseModel):
    items: list[FieldDefOut]


class FieldListIn(s.BaseModel):
    space_id: str | None = s.Field(None, description="Only this space's fields; default: of every space I may read")


class FieldIdIn(s.BaseModel):
    id: str = s.Field(description="Field id")


class SetFieldsIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    values: dict[str, Any] = s.Field(description='Field id or name → value; null clears. text/url/select: a string (select: one of the '
                                                 'options); number: a number; money: {"amount": 12.5, "currency": "EUR"} or a number in the '
                                                 'field\'s currency; date: "YYYY-MM-DD"; boolean: true/false; document: the linked '
                                                 'document\'s id')


# --- values -----------------------------------------------------------------------------------------------------------

def _err(f: FieldDef, code: str, what: str) -> CommandError:
    return CommandError(f"{f.name}: {what}", 400, code=code, field=f.name)


def _today_plus(v: str) -> date | None:
    mm = re.fullmatch(r"\s*+today\s*+(?:([+-])\s*+(\d{1,5}))?\s*+", v)  # possessive: no quadratic blank runs
    if not mm:
        return None
    days = int(mm.group(2) or 0) * (-1 if mm.group(1) == "-" else 1)
    return date.today() + timedelta(days=days)


def _date(f: FieldDef, value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    v = str(value or "").strip()
    rel = _today_plus(v)
    if rel is not None:
        return rel
    try:
        return date.fromisoformat(v[:10])
    except ValueError as exc:
        raise _err(f, "bad_date", "a date as YYYY-MM-DD.") from exc


def _number(f: FieldDef, value) -> Decimal:
    if isinstance(value, bool):
        raise _err(f, "bad_number", "a number.")
    try:
        v = Decimal(str(value).strip().replace(",", ".") if isinstance(value, str) else str(value))
    except (InvalidOperation, ValueError) as exc:
        raise _err(f, "bad_number", "a number.") from exc
    if not v.is_finite() or abs(v) >= MAX_NUMBER:
        raise _err(f, "bad_number", f"a finite number below {MAX_NUMBER:,}.")
    return v.quantize(Decimal("0.000001"))


def _bool(f: FieldDef, value) -> bool:
    if isinstance(value, bool):
        return value
    v = str(value).strip().lower()
    if v in ("1", "true", "yes", "ja", "y", "on"):
        return True
    if v in ("0", "false", "no", "nein", "n", "off"):
        return False
    raise _err(f, "bad_boolean", "true or false.")


def columns(ctx: Context, f: FieldDef, value, doc_id: str | None = None) -> dict:
    """The typed columns of a value for this field, checked; CommandError (400, a code per type) for what the type does
    not take. `doc_id`: the document the value is for (a document link to itself is refused)."""
    from .money import amount, required
    out: dict[str, Any] = {"v_text": None, "v_num": None, "v_date": None, "v_bool": None, "currency": None}
    if f.type in ("text", "select", "url", "document"):
        if not isinstance(value, str | int | float) or isinstance(value, bool):
            raise _err(f, "bad_text", "a text.")
        v = " ".join(str(value).split()) if f.type != "text" else str(value).strip()
        if not v or len(v) > MAX_TEXT:
            raise _err(f, "bad_text", f"a text of 1 to {MAX_TEXT} characters.")
        if f.type == "select":
            hit = next((o for o in f.options or [] if o.lower() == v.lower()), None)
            if hit is None:
                raise _err(f, "bad_option", f"one of {', '.join(f.options or [])}.")
            v = hit
        elif f.type == "url":
            parts = urlsplit(v)
            if parts.scheme.lower() not in ("http", "https") or not parts.netloc or " " in v:
                raise _err(f, "bad_url", "a web address starting with https:// or http://.")
        elif f.type == "document":
            other = ctx.session.get(m.Document, v)
            if other is None or other.id == doc_id or not _readable(ctx, other):
                raise _err(f, "bad_link", "the id of another document you may read.")
        out["v_text"] = v
    elif f.type == "number":
        out["v_num"] = _number(f, value)
    elif f.type == "money":
        if isinstance(value, dict):
            amt, cur = value.get("amount"), value.get("currency") or f.currency
        else:
            amt, cur = value, f.currency
        if amt is None or isinstance(amt, bool):
            raise CommandError(f"{f.name}: an amount.", 400, code="bad_amount", field=f.name)
        out["v_num"] = amount(amt, field=f.name)
        out["currency"] = required(cur, field=f"{f.name}: currency")
    elif f.type == "date":
        out["v_date"] = _date(f, value)
    elif f.type == "boolean":
        out["v_bool"] = _bool(f, value)
    return out


def _readable(ctx: Context, d: m.Document) -> bool:
    if d.deleted_at is not None:
        return False
    if ctx.how == "app":
        return d.owner_app == ctx.app
    if d.owner_app != "docs":
        return False
    if ctx.user_id is None:
        return True
    from . import auth
    return d.space_id in auth.readable(ctx.session, ctx.user_id)


def plain(f: FieldDef, v: FieldValue):
    """A stored value as the API answers it."""
    if f.type in ("text", "select", "url", "document"):
        return v.v_text
    if f.type == "number":
        if v.v_num is None:
            return None
        n = Decimal(str(v.v_num))
        return int(n) if n == n.to_integral_value() else float(n)
    if f.type == "money":
        return {"amount": float(Decimal(str(v.v_num)).quantize(Decimal("0.01"))), "currency": v.currency} if v.v_num is not None else None
    if f.type == "date":
        return v.v_date.isoformat() if v.v_date else None
    if f.type == "boolean":
        return v.v_bool
    return None


def snapshot_of(v: FieldValue) -> dict:
    """The columns of a value as JSON (batch undo)."""
    return {"t": v.v_text, "n": str(Decimal(str(v.v_num)).normalize()) if v.v_num is not None else None,
            "d": v.v_date.isoformat() if v.v_date else None, "b": v.v_bool, "c": v.currency}


def _defs_of_space(session, space_id: str | None) -> list[FieldDef]:
    if not space_id:
        return []
    return list(session.scalars(select(FieldDef).where(FieldDef.space_id == space_id).order_by(FieldDef.position, FieldDef.name)))


def reader_for(session) -> Context:
    """Who reads the answer being built, bound to `session`: the caller of a REST route (commands.READER, set for every
    request) or of the running command (CURRENT); a context without a person (an internal job, which reads everything)
    only when neither is known. Titles of linked documents follow it on every path (review 6c, 6)."""
    import dataclasses
    from .commands import CURRENT, READER
    who = READER.get() or CURRENT.get()
    if who is None:
        return Context(session=session)
    return who if who.session is session else dataclasses.replace(who, session=session)


def _link_titles(ctx: Context, ids: set[str]) -> dict[str, str]:
    if not ids:
        return {}
    return {d.id: d.title for d in ctx.session.scalars(select(m.Document).where(m.Document.id.in_(ids))) if _readable(ctx, d)}


def custom_of(ctx: Context, d: m.Document) -> list[s.CustomValue]:
    """Every field of the document's space with its value (None when empty): document.get."""
    defs = _defs_of_space(ctx.session, d.space_id)
    if not defs:
        return []
    vals = {v.field_id: v for v in ctx.session.scalars(select(FieldValue).where(FieldValue.document_id == d.id,
                                                                                 FieldValue.field_id.in_([f.id for f in defs])))}
    links = _link_titles(ctx, {v.v_text for f in defs if f.type == "document" and (v := vals.get(f.id)) is not None and v.v_text})
    out = []
    for f in defs:
        v = vals.get(f.id)
        value = plain(f, v) if v is not None else None
        out.append(s.CustomValue(field_id=f.id, name=f.name, type=f.type, value=value,
                                 link_title=links.get(value) if f.type == "document" and isinstance(value, str) else None))
    return out


def values_for(ctx: Context, docs: list[m.Document]) -> dict[str, list[s.CustomValue]]:
    """The set values of many documents in one query (lists): only fields of each document's own space."""
    if not docs:
        return {}
    space = {d.id: d.space_id for d in docs}
    rows = ctx.session.execute(select(FieldValue, FieldDef).join(FieldDef, FieldDef.id == FieldValue.field_id)
                               .where(FieldValue.document_id.in_(list(space))).order_by(FieldDef.position, FieldDef.name)).all()
    links = _link_titles(ctx, {v.v_text for v, f in rows if f.type == "document" and v.v_text})
    out: dict[str, list[s.CustomValue]] = {}
    for v, f in rows:
        if f.space_id != space.get(v.document_id):
            continue
        value = plain(f, v)
        if value is None:
            continue
        out.setdefault(v.document_id, []).append(s.CustomValue(field_id=f.id, name=f.name, type=f.type, value=value,
                                                               link_title=links.get(value) if f.type == "document" else None))
    return out


def field_of(session, d: m.Document, key: str) -> FieldDef | None:
    """The field of the document's space with this id or name (any case)."""
    if not d.space_id or not key:
        return None
    f = session.get(FieldDef, key)
    if f is not None:
        return f if f.space_id == d.space_id else None
    return session.scalars(select(FieldDef).where(FieldDef.space_id == d.space_id, func.lower(FieldDef.name) == key.strip().lower())).first()


class Money(NamedTuple):
    """A money value for a workflow condition: compared only with an amount of its currency."""
    amount: float
    currency: str | None
    default: str | None  # the field's currency: the one a condition means when it names none


def value_of(session, d: m.Document, key: str):
    """A field's value on a document (workflow conditions `custom.<name>`): money with its currency (`Money`)."""
    f = field_of(session, d, key)
    if f is None:
        return None
    v = session.get(FieldValue, (d.id, f.id))
    if v is None:
        return None
    out = plain(f, v)
    if f.type == "money" and isinstance(out, dict):
        return Money(out["amount"], out["currency"], f.currency)
    if f.type == "date" and out:
        return date.fromisoformat(out)
    return out


def snapshot(session, d: m.Document) -> dict:
    """{field id: columns} of a document (batch: before and after, for the undo)."""
    return {v.field_id: snapshot_of(v) for v in session.scalars(select(FieldValue).where(FieldValue.document_id == d.id))}


def restore(session, d: m.Document, values: dict) -> None:
    """Put a snapshot back (batch undo): values the batch set go, values it changed or cleared come back."""
    session.execute(delete(FieldValue).where(FieldValue.document_id == d.id))
    for fid, c in (values or {}).items():
        if session.get(FieldDef, fid) is None:
            continue
        session.add(FieldValue(document_id=d.id, field_id=fid, v_text=c.get("t"), v_num=Decimal(c["n"]) if c.get("n") is not None else None,
                               v_date=date.fromisoformat(c["d"]) if c.get("d") else None, v_bool=c.get("b"), currency=c.get("c")))
    session.flush()


def store(ctx: Context, d: m.Document, f: FieldDef, value) -> tuple[Any, Any]:
    """Set (or with None clear) one value, checked; returns (before, after) as the API shows them."""
    row = ctx.session.get(FieldValue, (d.id, f.id))
    before = plain(f, row) if row is not None else None
    if value is None or (isinstance(value, str) and not value.strip()):
        if row is not None:
            ctx.session.delete(row)
        return before, None
    cols = columns(ctx, f, value, d.id)
    if row is None:
        row = FieldValue(document_id=d.id, field_id=f.id)
        ctx.session.add(row)
    for k, v in cols.items():
        setattr(row, k, v)
    ctx.session.flush()
    return before, plain(f, row)


def same(ctx: Context, d: m.Document, f: FieldDef, value) -> bool:
    """Whether setting this value would change nothing (batch preview); CommandError for a value the field refuses."""
    row = ctx.session.get(FieldValue, (d.id, f.id))
    if value is None or (isinstance(value, str) and not value.strip()):
        return row is None
    cols = columns(ctx, f, value, d.id)
    if row is None:
        return False
    return snapshot_of(row) == snapshot_of(FieldValue(**cols))


def moved(session, d: m.Document, before: str | None) -> None:
    """A document moved to another space takes its values to the fields of the same name and type there."""
    if not before or before == d.space_id:
        return
    old = {f.id: f for f in _defs_of_space(session, before)}
    new = {(f.name.lower(), f.type): f for f in _defs_of_space(session, d.space_id)}
    for v in list(session.scalars(select(FieldValue).where(FieldValue.document_id == d.id, FieldValue.field_id.in_(list(old) or [""])))):
        f = old[v.field_id]
        target = new.get((f.name.lower(), f.type))
        if target is None or session.get(FieldValue, (d.id, target.id)) is not None:
            continue
        if f.type == "select" and v.v_text not in (target.options or []):
            continue
        session.add(FieldValue(document_id=d.id, field_id=target.id, v_text=v.v_text, v_num=v.v_num, v_date=v.v_date, v_bool=v.v_bool,
                               currency=v.currency))
        session.delete(v)
    session.flush()


# --- filters and sorting of document.list -----------------------------------------------------------------------------

def _visible_defs(ctx: Context, key: str) -> list[FieldDef]:
    """The fields a condition or sort names: by id, or by name (any case) in every space the caller may read."""
    from . import auth
    q = select(FieldDef)
    f = ctx.session.get(FieldDef, key) if key else None
    q = q.where(FieldDef.id == key) if f is not None else q.where(func.lower(FieldDef.name) == (key or "").strip().lower())
    if ctx.user_id is not None and ctx.how != "app":
        q = q.where(FieldDef.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    return list(ctx.session.scalars(q))


def _cond_for(ctx: Context, f: FieldDef, c: s.FieldCond):
    """The SQL condition (on field_value) of one field, or None when the condition cannot hold for this field (a value
    the type does not take, a money condition without currency, contains on a number …)."""
    base: Any = FieldValue.field_id == f.id
    col: Any
    want: Any
    if c.op == "not_empty":
        return base
    value = c.value
    try:
        if f.type in ("text", "select", "url", "document"):
            if value is None:
                return None
            v = str(value).strip().lower()
            if c.op == "contains":
                esc = v.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                return and_(base, func.lower(FieldValue.v_text).like(f"%{esc}%", escape="\\"))
            col, want = func.lower(FieldValue.v_text), v
        elif f.type in ("number", "money"):
            if c.op == "contains":
                return None
            if f.type == "money":
                amt = value.get("amount") if isinstance(value, dict) else value
                cur = (value.get("currency") if isinstance(value, dict) else None) or c.currency or f.currency
                from .money import code
                cur = code(cur, default=None)
                if cur is None:
                    return None
                base = and_(base, FieldValue.currency == cur)
                want = _number(f, amt)
            else:
                want = _number(f, value)
            col = FieldValue.v_num
        elif f.type == "date":
            if c.op == "contains":
                return None
            col, want = FieldValue.v_date, _date(f, value)
        elif f.type == "boolean":
            if c.op not in ("eq", "ne"):
                return None
            col, want = FieldValue.v_bool, _bool(f, value)
        else:
            return None
    except CommandError:
        return None
    if c.op in ("eq", "ne"):
        return and_(base, col == want)  # ne: the documents NOT among these (below)
    if c.op == "lt":
        return and_(base, col < want)
    if c.op == "gt":
        return and_(base, col > want)
    return None


def apply_conditions(ctx: Context, q, conds: list[s.FieldCond]):
    """Narrow a document query by field conditions (all must hold). A condition on a field nobody may read matches no
    document (empty and ≠: every document)."""
    for c in conds:
        if c.op not in OPS:
            raise CommandError(f"field condition op: {', '.join(OPS)}", 400, code="bad_op")
        defs = _visible_defs(ctx, c.field)
        if c.op in ("empty", "ne"):
            hits = []
            for f in defs:
                cond = FieldValue.field_id == f.id if c.op == "empty" else _cond_for(ctx, f, c.model_copy(update={"op": "eq"}))
                if cond is not None:  # (a document without a space is never NULL here: NOT NULL would drop it)
                    hits.append(and_(func.coalesce(m.Document.space_id, "") == f.space_id,
                                     m.Document.id.in_(select(FieldValue.document_id).where(cond))))
            if hits:
                q = q.where(~or_(*hits))
            continue
        parts = []
        for f in defs:
            cond = _cond_for(ctx, f, c)
            if cond is not None:
                parts.append(and_(m.Document.space_id == f.space_id, m.Document.id.in_(select(FieldValue.document_id).where(cond))))
        q = q.where(or_(*parts)) if parts else q.where(m.Document.id.is_(None))
    return q


_SORT_COL = {"text": "v_text", "select": "v_text", "url": "v_text", "document": "v_text", "number": "v_num", "money": "v_num",
             "date": "v_date", "boolean": "v_bool"}


def sort_by(ctx: Context, q, key: str) -> tuple[Any, tuple]:
    """`field:<id or name>[:desc]`: the query joined with the field's values and the order (documents without a value
    last). Money sorts by amount within one currency first."""
    parts = key.split(":")
    name, desc = parts[1] if len(parts) > 1 else "", len(parts) > 2 and parts[2] == "desc"
    defs = _visible_defs(ctx, name)
    if not defs:
        return q, (m.Document.created_at.desc(),)
    v = aliased(FieldValue)
    own = or_(*[and_(v.field_id == f.id, m.Document.space_id == f.space_id) for f in defs])  # one row per document at most
    q = q.outerjoin(v, and_(v.document_id == m.Document.id, own))
    first = (v.currency,) if any(f.type == "money" for f in defs) else ()
    kinds = [c for c in ("v_num", "v_date", "v_text", "v_bool") if c in {_SORT_COL.get(f.type, "v_text") for f in defs}]
    if len(kinds) == 1:
        col = getattr(v, kinds[0])
        return q, (col.is_(None), *first, col.desc() if desc else col, m.Document.created_at.desc())
    # fields of one name but different types in different spaces: numbers, then dates, texts, yes/no – each among its
    # own kind, the same order on SQLite and PostgreSQL (NULLs placed explicitly); documents without a value last
    cols = [getattr(v, k) for k in kinds]
    order: list = [and_(*[c.is_(None) for c in cols]), *first]
    for c in cols:
        order += [c.is_(None), c.desc() if desc else c]
    return q, (*order, m.Document.created_at.desc())


# --- commands ---------------------------------------------------------------------------------------------------------

def _out(session, f: FieldDef) -> FieldDefOut:
    used = session.scalar(select(func.count()).select_from(FieldValue).where(FieldValue.field_id == f.id)) or 0
    return FieldDefOut(id=f.id, space_id=f.space_id, name=f.name, type=f.type, currency=f.currency, options=list(f.options or []),
                       position=f.position or 0, used=used, ai_suggest=bool(f.ai_suggest), ai_hint=f.ai_hint or "")


def _manage(ctx: Context, space_id: str) -> None:
    """Who defines fields of a space: administrators (any space), the sole user, and – where only one person uses Docs –
    whoever may write there (the command is `shared`: with several people only administrators get here)."""
    from . import auth
    sp = ctx.session.get(auth.Space, space_id)
    if sp is None:
        raise CommandError("Space not found.", 404, code="not_found")
    if sp.kind == "inbox":
        raise CommandError("The shared inbox has no fields; define them in the spaces documents are assigned to.", 400, code="inbox_space")
    if sp.kind == "app":
        raise CommandError("An app's space has no fields.", 400, code="app_space")
    if ctx.user_id is not None and not auth.is_admin(ctx.session, ctx.user_id):
        auth.require(ctx, space_id, write=True)


@command("field.list", "Custom fields (typed: text, number, money, date, boolean, select, url, document link) of the spaces I may "
         "read, or of one space", input=FieldListIn, output=FieldDefList, method="GET", path="/fields", tag="field")
def list_fields(ctx: Context, p: FieldListIn) -> FieldDefList:
    from . import auth
    q = select(FieldDef).order_by(FieldDef.space_id, FieldDef.position, FieldDef.name)
    if p.space_id:
        q = q.where(FieldDef.space_id == p.space_id)
    if ctx.user_id is not None and not auth.is_admin(ctx.session, ctx.user_id):
        q = q.where(FieldDef.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    return FieldDefList(items=[_out(ctx.session, f) for f in ctx.session.scalars(q)])


@command("field.save", "Define a custom field for a space or change one (name, options, currency, order; the type only while no "
         "document has a value). Administrators, or the sole user; agents: a proposal", input=FieldDefIn, output=FieldDefOut,
         method="POST", path="/fields", kind="propose", tag="field", shared=True)
def save_field(ctx: Context, p: FieldDefIn) -> FieldDefOut:
    from . import auth
    from .auditlog import audit
    from .money import required
    name = " ".join(p.name.split())[:80]
    if not name:
        raise CommandError("A field needs a name.", 400, code="name_required")
    if p.type not in TYPES:
        raise CommandError(f"type: {', '.join(TYPES)}", 400, code="bad_type")
    f = ctx.session.get(FieldDef, p.id) if p.id else None
    if p.id and f is None:
        raise CommandError("Field not found.", 404, code="not_found")
    space_id = f.space_id if f is not None else (p.space_id or auth.default_space(ctx))
    _manage(ctx, space_id)
    clash = ctx.session.scalars(select(FieldDef).where(FieldDef.space_id == space_id, func.lower(FieldDef.name) == name.lower(),
                                                       FieldDef.id != (f.id if f else ""))).first()
    if clash is not None:
        raise CommandError(f"The space has a field „{clash.name}“ already.", 409, code="name_taken")
    if f is None and (ctx.session.scalar(select(func.count()).select_from(FieldDef).where(FieldDef.space_id == space_id)) or 0) >= MAX_FIELDS:
        raise CommandError(f"A space has at most {MAX_FIELDS} fields.", 400, code="too_many_fields")
    used = ctx.session.scalar(select(func.count()).select_from(FieldValue).where(FieldValue.field_id == f.id)) if f is not None else 0
    if f is not None and f.type != p.type and used:
        raise CommandError("The type of a field with values cannot change; make a new field.", 409, code="type_in_use")
    currency = required(p.currency, "currency") if p.type == "money" else None
    options: list[str] = []
    if p.type == "select":
        for o in p.options:
            o = " ".join(str(o).split())[:MAX_TEXT]
            if o and o.lower() not in {x.lower() for x in options}:
                options.append(o)
        if not options:
            raise CommandError("A choice field needs at least one option.", 400, code="options_required")
        if f is not None and used:
            gone = [o for o in (f.options or []) if o not in options]
            if gone and ctx.session.scalars(select(FieldValue.document_id).where(FieldValue.field_id == f.id, FieldValue.v_text.in_(gone))).first():
                raise CommandError(f"Option in use: {', '.join(gone)}.", 409, code="option_in_use")
    if f is None:
        last = ctx.session.scalar(select(func.max(FieldDef.position)).where(FieldDef.space_id == space_id))
        f = FieldDef(space_id=space_id, position=(last + 1) if last is not None else 0)
        ctx.session.add(f)
    f.name, f.type, f.currency, f.options = name, p.type, currency, options or None
    if p.position is not None:
        f.position = p.position
    if p.ai_suggest is not None:
        f.ai_suggest = bool(p.ai_suggest) and p.type != "document"  # a model knows no other documents
    if p.ai_hint is not None:
        f.ai_hint = " ".join(p.ai_hint.split())[:300] or None
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "field_save", None, {"field": f.id, "space": space_id, "name": name, "type": p.type})
    return _out(ctx.session, f)


@command("field.delete", "Delete a custom field with all its values (agents: a proposal)", input=FieldIdIn, output=s.Ok, method="DELETE",
         path="/fields/{id}", kind="propose", tag="field", shared=True)
def delete_field(ctx: Context, p: FieldIdIn) -> s.Ok:
    from .auditlog import audit
    f = ctx.session.get(FieldDef, p.id)
    if f is None:
        raise CommandError("Field not found.", 404, code="not_found")
    _manage(ctx, f.space_id)
    n = ctx.session.scalar(select(func.count()).select_from(FieldValue).where(FieldValue.field_id == f.id)) or 0
    had = list(ctx.session.scalars(select(FieldValue.document_id).where(FieldValue.field_id == f.id)))
    ctx.session.execute(delete(FieldValue).where(FieldValue.field_id == f.id))
    ctx.session.delete(f)
    ctx.session.flush()
    from . import search
    from sqlalchemy.orm import selectinload
    for start in range(0, len(had), 500):  # their values are no longer searched words
        for d in ctx.session.scalars(select(m.Document).options(selectinload(m.Document.tags)).where(m.Document.id.in_(had[start:start + 500]))):
            search.index(ctx.session, d)
    audit(ctx.session, ctx.actor, "field_delete", None, {"field": f.id, "name": f.name, "values": n})
    return s.Ok(message=f"{n} values removed")


@command("document.set_fields", "Set or clear custom field values of a document (fields of its space, by id or name; each value "
         "checked against the field's type)", input=SetFieldsIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/fields",
         kind="write", tag="field")
def set_fields(ctx: Context, p: SetFieldsIn) -> s.DocumentDetail:
    from . import search
    from .auditlog import audit
    from .documents import _doc, detail
    d = _doc(ctx, p.id)
    if not p.values:
        raise CommandError("Name at least one field.", 400, code="no_values")
    changes = {}
    touched = []
    for key, value in p.values.items():
        f = field_of(ctx.session, d, key)
        if f is None:
            raise CommandError(f"The document's space has no field „{key}“.", 400, code="unknown_field", field=key)
        before, after = store(ctx, d, f, value)
        touched.append(f.id)
        if before != after:
            changes[f.name] = [before, after]
    from . import aifields
    aifields.drop(d, touched)  # a field with a value of its own needs no proposal any more
    if changes:
        d.updated_at = datetime.now(timezone.utc)
        audit(ctx.session, ctx.actor, "fields", d.id, {"changes": {k: [str(a), str(b)] for k, (a, b) in changes.items()}})
        search.index(ctx.session, d)
    return detail(d)
