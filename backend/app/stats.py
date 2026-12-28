"""Statistics of the own archive (owner 2026-12-28: „Mir gefällt auch das Statistik-Dashboard.“): numbers and series for
the page *Statistics*, computed in the database over exactly the documents the asking person may read – the same query
as document.list (documents._query_ids: readable spaces, the shared inbox apart, no trash, Docs' own documents).

Filters: one space (`space_id`) and a range of years (`year_from`, `year_to`, the document date; documents without a
date then drop out, as in the list's date filter). The stack, due dates, storage and the recognition counts describe
the archive as it is now and take only the space.

- documents per period: added (created_at) and dated (doc_date), each counted on its own axis within the range;
  months for a range up to three years, years beyond
- types, correspondents: the most frequent (counts per id in one GROUP BY)
- tags: labels only; a tag counts its own documents and those of every tag below it, each document once (one scan of
  document_tag with one COUNT(DISTINCT …) per tag that has tags below it)
- amounts: per currency, never added across currencies; a credit note counts negative, a payment reminder not at all
  (it repeats an invoice, objects._cost_amount); by the document's type, not a suggestion
- due: open due dates in the next 30 and 90 days, overdue ones still tagged unpaid
- stack: size and age, storage: the originals' bytes, recognition: how often a learned suggestion was taken or changed
  (learned.py `used` / `corrected`), text: how the text was read (text layer, OCR, AI text recognition …)

An answer that took longer than SLOW_SECONDS to compute (a large archive: about 0.5 s with 200,000 documents on
PostgreSQL) is kept for STATS_SECONDS per person, rights and filters, so the scans run once a minute at most; a small
archive is always counted afresh. The storage per space is kept for STORAGE_SECONDS (as system.info keeps its bytes)."""
import time as clock
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import case, distinct, func, literal_column, select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

STATS_SECONDS = 60
SLOW_SECONDS = 0.3
MONTHS_UP_TO_YEARS = 3  # a range of more years is shown per year
TAG_COLUMNS = 200  # COUNT(DISTINCT …) columns per scan of document_tag
_CACHE: dict[tuple, tuple[float, "StatsOut"]] = {}
STORAGE_SECONDS = 300
_FILES: dict[str, tuple[float, dict]] = {}


class StatsIn(s.BaseModel):
    space_id: str | None = s.Field(None, description="Only this space (one the person may read; else nothing)")
    year_from: int | None = s.Field(None, ge=1, le=9999, description="First year of the document date (default: the oldest)")
    year_to: int | None = s.Field(None, ge=1, le=9999, description="Last year of the document date (default: the newest)")
    top: int = s.Field(10, ge=1, le=50, description="How many correspondents and tags")


class PeriodRow(s.BaseModel):
    period: str = s.Field(description="YYYY-MM or YYYY")
    added: int = s.Field(description="Documents added in this period")
    dated: int = s.Field(description="Documents whose document date lies in this period")


class Named(s.BaseModel):
    id: str
    name: str
    code: str | None = s.Field(None, description="Document types: the code (the app shows built-in ones in its language)")
    count: int


class TagRow(s.BaseModel):
    id: str
    name: str
    path: str = s.Field(description="Parent › child")
    color: str
    count: int = s.Field(description="Documents with this tag or one below it (each once)")
    own: int = s.Field(description="Documents with this tag itself")
    below: int = s.Field(description="How many tags are below it")


class AmountRow(s.BaseModel):
    period: str
    total: float = s.Field(description="Sum with credit notes negative")
    credits: float = s.Field(description="Sum of the credit notes (negative or 0)")
    count: int


class CurrencyAmounts(s.BaseModel):
    currency: str
    total: float
    count: int
    periods: list[AmountRow] = s.Field(description="Per period of the answer (months or years)")
    years: list[AmountRow]


class DueOut(s.BaseModel):
    next30: int
    next90: int
    overdue_unpaid: int = s.Field(description="Due date passed, still tagged unpaid")


class StackOut(s.BaseModel):
    size: int
    oldest_days: int | None
    ages: dict[str, int] = s.Field(description="week (< 7 days), month (< 30), quarter (< 90), older")


class StorageOut(s.BaseModel):
    bytes: int = s.Field(description="Originals and versions (no previews)")
    files: int
    documents: int


class RecognitionOut(s.BaseModel):
    used: int = s.Field(description="Learned suggestions made (tags, correspondents, types)")
    corrected: int = s.Field(description="Of those, changed by a person")
    accepted_share: float | None = s.Field(description="1 - corrected / used; None without suggestions")


class StatsOut(s.BaseModel):
    total: int = s.Field(description="Documents in the range")
    undated: int = s.Field(description="Of all documents (without range): without a document date")
    year_from: int
    year_to: int
    years: list[int] = s.Field(description="Years that have documents (document date or added)")
    period: str = s.Field(description="month | year: the step of `per_period` and of the amounts' `periods`")
    per_period: list[PeriodRow]
    types: list[Named]
    untyped: int
    correspondents: list[Named]
    no_correspondent: int
    tags: list[TagRow]
    amounts: list[CurrencyAmounts]
    due: DueOut
    stack: StackOut
    storage: StorageOut
    recognition: RecognitionOut
    text_sources: dict[str, int] = s.Field(description="How the text was read: textlayer, ocr, ai_ocr, mixed, external, none")
    computed_at: datetime


def _key(col, kind: str, sqlite: bool):
    """YYYY-MM or YYYY of a date or timestamp column (SQLite keeps them as ISO text)."""
    if sqlite:
        return func.substr(col, 1, 7 if kind == "month" else 4)
    # the pattern as a literal: as a bound parameter, PostgreSQL sees the GROUP BY as another expression than the column
    return func.to_char(col, literal_column("'YYYY-MM'" if kind == "month" else "'YYYY'"))


def _periods(kind: str, y0: int, y1: int) -> list[str]:
    if kind == "year":
        return [str(y) for y in range(y0, y1 + 1)]
    return [f"{y}-{mo:02d}" for y in range(y0, y1 + 1) for mo in range(1, 13)]


def _year_of(v) -> int | None:
    if v is None:
        return None
    if isinstance(v, date | datetime):
        return v.year
    try:
        return int(str(v)[:4])
    except ValueError:
        return None


def _money(v) -> float:
    return round(float(v or 0), 2)


def _sign_of_types(session) -> dict[str, str]:
    """Type id → credit_note | reminder for the types that change an amount's sign or drop it."""
    from .suggest import HEADING_TYPES, builtin_type
    out = {}
    for tid, code, name in session.execute(select(m.DocType.id, m.DocType.code, m.DocType.name)):
        kind = builtin_type(code, name)
        if kind in HEADING_TYPES:
            out[tid] = kind
    return out


def _tags(ctx: Context, ids, top: int) -> list[TagRow]:
    from .masterdata import tag_tree
    session = ctx.session
    labels = {i: (n, c) for i, n, c in session.execute(select(m.Tag.id, m.Tag.name, m.Tag.color).where(m.Tag.kind == "label"))}
    if not labels:
        return []
    own = dict(session.execute(select(m.DocumentTag.tag_id, func.count()).where(m.DocumentTag.document_id.in_(ids),
                                                                               m.DocumentTag.tag_id.in_(list(labels)))
                               .group_by(m.DocumentTag.tag_id)).all())
    tree = tag_tree(session)
    counts = {t: int(n) for t, n in own.items()}
    parents = [t for t in labels if tree.children.get(t)]
    for i in range(0, len(parents), TAG_COLUMNS):
        chunk = parents[i:i + TAG_COLUMNS]
        below = {t: sorted(tree.below([t])) for t in chunk}
        every = sorted({x for xs in below.values() for x in xs})
        cols = [func.count(distinct(case((m.DocumentTag.tag_id.in_(below[t]), m.DocumentTag.document_id)))) for t in chunk]
        row = session.execute(select(*cols).where(m.DocumentTag.document_id.in_(ids), m.DocumentTag.tag_id.in_(every))).one()
        for t, n in zip(chunk, row):
            counts[t] = int(n or 0)
    best = sorted((t for t in counts if counts[t] and t in labels), key=lambda t: (-counts[t], labels[t][0].lower()))[:top]
    return [TagRow(id=t, name=labels[t][0], path=tree.path(t), color=labels[t][1] or "#5D6878", count=counts[t],
                   own=int(own.get(t) or 0), below=len(tree.below([t])) - 1) for t in best]


def _amounts(ctx: Context, q, kind: str, sqlite: bool, periods: list[str], years: list[str]) -> list[CurrencyAmounts]:
    signs = _sign_of_types(ctx.session)
    credit_ids = [t for t, k in signs.items() if k == "credit_note"]
    reminder_ids = [t for t, k in signs.items() if k == "reminder"]
    credit = m.Document.doc_type_id.in_(credit_ids or [""])
    signed = case((credit, -func.abs(m.Document.amount)), else_=m.Document.amount)
    q = q.where(m.Document.amount.is_not(None), m.Document.currency.is_not(None), m.Document.doc_date.is_not(None))
    if reminder_ids:
        from sqlalchemy import or_
        q = q.where(or_(m.Document.doc_type_id.is_(None), m.Document.doc_type_id.not_in(reminder_ids)))
    per = _key(m.Document.doc_date, kind, sqlite)
    rows = ctx.session.execute(q.with_only_columns(m.Document.currency, per, func.sum(signed),
                                                   func.sum(case((credit, -func.abs(m.Document.amount)), else_=0)), func.count())
                               .group_by(m.Document.currency, per)).all()
    by: dict[str, dict[str, list]] = {}
    for cur, period, total, credits, n in rows:
        by.setdefault(cur, {})[str(period)] = [float(total or 0), float(credits or 0), int(n)]
    out = []
    for cur in sorted(by, key=lambda c: (-sum(v[2] for v in by[c].values()), c)):
        cells = by[cur]
        yearly: dict[str, list] = {}
        for period, (total, credits, n) in cells.items():
            y = yearly.setdefault(period[:4], [0.0, 0.0, 0])
            y[0] += total
            y[1] += credits
            y[2] += n
        rows_p = [AmountRow(period=p, total=_money(cells.get(p, [0])[0]), credits=_money(cells.get(p, [0, 0])[1]),
                            count=int(cells.get(p, [0, 0, 0])[2])) for p in periods]
        rows_y = [AmountRow(period=y, total=_money(yearly.get(y, [0])[0]), credits=_money(yearly.get(y, [0, 0])[1]),
                            count=int(yearly.get(y, [0, 0, 0])[2])) for y in years]
        out.append(CurrencyAmounts(currency=cur, total=_money(sum(v[0] for v in cells.values())),
                                   count=sum(v[2] for v in cells.values()), periods=rows_p, years=rows_y))
    return out


def _files_per_space(session) -> dict[str | None, tuple[int, int]]:
    """Space → bytes and number of the originals and versions of its live documents (no previews), for the whole
    installation and kept for STORAGE_SECONDS: it adds up every file (a quarter of a second with 200,000 documents),
    and storage grows slowly. The caller adds up the spaces the person may read."""
    hit = _FILES.get("all")
    if hit and clock.monotonic() - hit[0] < STORAGE_SECONDS:
        return hit[1]
    rows = session.execute(select(m.Document.space_id, func.coalesce(func.sum(m.StoredFile.size_bytes), 0), func.count())
                           .join(m.Document, m.Document.id == m.StoredFile.document_id)
                           .where(m.StoredFile.role != "derived", m.Document.deleted_at.is_(None), m.Document.owner_app == "docs")
                           .group_by(m.Document.space_id)).all()
    out = {sp: (int(b or 0), int(n or 0)) for sp, b, n in rows}
    _FILES["all"] = (clock.monotonic(), out)
    return out


def _recognition(ctx: Context, spaces: list[str] | None) -> RecognitionOut:
    from . import learned
    keys = [f"{learned.PREFIX}{sp}" for sp in spaces] if spaces is not None else None
    q = select(m.Setting.value).where(m.Setting.key.like(f"{learned.PREFIX}%"))
    if keys is not None:
        q = q.where(m.Setting.key.in_(keys or [""]))
    used = corrected = 0
    for value in ctx.session.scalars(q):
        v = value or {}
        used += sum(int((u or {}).get("n") or 0) for u in (v.get("used") or {}).values() if isinstance(u, dict))
        corrected += sum(int(c or 0) for c in (v.get("corrected") or {}).values())
    corrected = min(corrected, used) if used else corrected
    return RecognitionOut(used=used, corrected=corrected, accepted_share=round(1 - corrected / used, 4) if used else None)


def compute(ctx: Context, p: StatsIn) -> StatsOut:
    from . import auth
    from .config import settings
    from .documents import _query_ids
    if p.year_from and p.year_to and p.year_from > p.year_to:
        raise CommandError("year_from is after year_to.", 400, code="bad_range")
    session = ctx.session
    sqlite = settings.is_sqlite
    base = _query_ids(ctx, s.ListIn(space_id=p.space_id))
    # the years that have documents, for the range picker and the default range
    lo_d, hi_d, lo_a, hi_a = session.execute(base.with_only_columns(func.min(m.Document.doc_date), func.max(m.Document.doc_date),
                                                                   func.min(m.Document.created_at), func.max(m.Document.created_at))).one()
    have = [y for y in (_year_of(lo_d), _year_of(hi_d), _year_of(lo_a), _year_of(hi_a)) if y]
    this_year = date.today().year
    y0 = p.year_from or (min(have) if have else this_year)
    y1 = p.year_to or (max(have) if have else this_year)
    y0, y1 = min(y0, y1), max(y0, y1)
    kind = "month" if y1 - y0 + 1 <= MONTHS_UP_TO_YEARS else "year"
    periods = _periods(kind, y0, y1)
    ranged = p.year_from is not None or p.year_to is not None
    q = base.where(m.Document.doc_date >= date(y0, 1, 1), m.Document.doc_date <= date(y1, 12, 31)) if ranged else base
    ids = q.with_only_columns(m.Document.id)

    dated_key = _key(m.Document.doc_date, kind, sqlite)
    dated = dict(session.execute(base.where(m.Document.doc_date >= date(y0, 1, 1), m.Document.doc_date <= date(y1, 12, 31))
                                 .with_only_columns(dated_key, func.count()).group_by(dated_key)).all())
    added_key = _key(m.Document.created_at, kind, sqlite)
    added = dict(session.execute(base.where(m.Document.created_at >= datetime(y0, 1, 1, tzinfo=timezone.utc),
                                            m.Document.created_at < datetime(y1 + 1, 1, 1, tzinfo=timezone.utc))
                                 .with_only_columns(added_key, func.count()).group_by(added_key)).all())
    dated = {str(k): int(v) for k, v in dated.items()}
    added = {str(k): int(v) for k, v in added.items()}
    per_period = [PeriodRow(period=x, added=added.get(x, 0), dated=dated.get(x, 0)) for x in periods]

    # types, correspondents and how the text was read in one scan (a few thousand groups at most), the totals from them
    groups = session.execute(q.with_only_columns(m.Document.doc_type_id, m.Document.correspondent_id, m.Document.text_source, func.count())
                             .group_by(m.Document.doc_type_id, m.Document.correspondent_id, m.Document.text_source)).all()
    by_type: dict = {}
    by_corr: dict = {}
    text_sources: dict[str, int] = {}
    for tid, cid, src, n in groups:
        by_type[tid] = by_type.get(tid, 0) + int(n)
        by_corr[cid] = by_corr.get(cid, 0) + int(n)
        text_sources[str(src or "none")] = text_sources.get(str(src or "none"), 0) + int(n)
    total = sum(by_type.values())
    undated = session.scalar(base.where(m.Document.doc_date.is_(None)).with_only_columns(func.count())) or 0

    type_names = {i: (c, n) for i, c, n in session.execute(select(m.DocType.id, m.DocType.code, m.DocType.name))}
    types = sorted((Named(id=i, code=type_names[i][0], name=type_names[i][1], count=n) for i, n in by_type.items() if i in type_names),
                   key=lambda x: (-x.count, x.name.lower()))
    untyped = by_type.get(None, 0)
    no_corr = by_corr.get(None, 0)
    best = sorted(((i, n) for i, n in by_corr.items() if i is not None), key=lambda x: -x[1])[:p.top]
    names = dict(session.execute(select(m.Correspondent.id, m.Correspondent.name).where(m.Correspondent.id.in_([i for i, _ in best] or [""]))).all())
    correspondents = sorted((Named(id=i, name=names.get(i, "?"), count=n) for i, n in best), key=lambda x: (-x.count, x.name.lower()))

    tags = _tags(ctx, ids, p.top)
    amounts = _amounts(ctx, q, kind, sqlite, periods, [str(y) for y in range(y0, y1 + 1)])

    today = date.today()
    soon = lambda days: session.scalar(base.where(m.Document.due_date >= today, m.Document.due_date <= today + timedelta(days=days))  # noqa: E731
                                       .with_only_columns(func.count())) or 0
    unpaid = select(m.DocumentTag.document_id).join(m.Tag, m.Tag.id == m.DocumentTag.tag_id).where(m.Tag.name == "unpaid", m.Tag.kind == "status")
    due = DueOut(next30=soon(30), next90=soon(90),
                 overdue_unpaid=session.scalar(base.where(m.Document.due_date < today, m.Document.id.in_(unpaid)).with_only_columns(func.count())) or 0)

    stack_q = base.where(m.Document.status == "inbox")
    if p.space_id is None:  # the shared inbox is its own list already (_query_ids); the stack is the person's
        stack_q = stack_q.where(m.Document.space_id.not_in(select(auth.Space.id).where(auth.Space.kind == "inbox")))
    now = datetime.now(timezone.utc)
    marks = [now - timedelta(days=d) for d in (7, 30, 90)]
    size, oldest, w, mo, qu = session.execute(stack_q.with_only_columns(
        func.count(), func.min(m.Document.created_at),
        func.sum(case((m.Document.created_at >= marks[0], 1), else_=0)),
        func.sum(case((m.Document.created_at >= marks[1], 1), else_=0)),
        func.sum(case((m.Document.created_at >= marks[2], 1), else_=0)))).one()
    w, mo, qu, size = int(w or 0), int(mo or 0), int(qu or 0), int(size or 0)
    if isinstance(oldest, str):
        oldest = datetime.fromisoformat(oldest)
    if oldest is not None and oldest.tzinfo is None:
        oldest = oldest.replace(tzinfo=timezone.utc)
    stack = StackOut(size=size, oldest_days=(now - oldest).days if oldest else None,
                     ages={"week": w, "month": mo - w, "quarter": qu - mo, "older": size - qu})

    spaces: list[str] | None
    if p.space_id is not None:
        spaces = [p.space_id] if ctx.user_id is None or p.space_id in auth.readable(session, ctx.user_id) else []
    else:
        spaces = auth.readable(session, ctx.user_id) if ctx.user_id is not None else None
    files = _files_per_space(session)
    inbox = set(auth.inbox_ids(session)) if p.space_id is None else set()
    mine = [k for k in files if (spaces is None or k in spaces) and k not in inbox]
    docs_all = total if not ranged else (session.scalar(base.with_only_columns(func.count())) or 0)
    storage = StorageOut(bytes=sum(files[k][0] for k in mine), files=sum(files[k][1] for k in mine), documents=int(docs_all))

    recognition = _recognition(ctx, spaces)

    years = sorted({y for y in have} | set(range(min(have), max(have) + 1))) if have else [this_year]
    return StatsOut(total=int(total), undated=int(undated), year_from=y0, year_to=y1, years=years, period=kind, per_period=per_period,
                    types=types, untyped=untyped, correspondents=correspondents, no_correspondent=no_corr, tags=tags, amounts=amounts,
                    due=due, stack=stack, storage=storage, recognition=recognition, text_sources=text_sources, computed_at=now)


@command("stats.overview", "Statistics of the documents I may read: per month or year (added, document date), types, correspondents, "
         "tags (a tag counts the tags below it), amounts per currency (credit notes negative), due dates, stack, storage, recognition",
         input=StatsIn, output=StatsOut, method="GET", path="/stats")
def overview(ctx: Context, p: StatsIn) -> StatsOut:
    from . import auth
    readable = tuple(sorted(auth.readable(ctx.session, ctx.user_id))) if ctx.user_id is not None else ("*",)
    key = (ctx.user_id, ctx.how, ctx.app, readable, p.space_id, p.year_from, p.year_to, p.top, date.today())
    hit = _CACHE.get(key)
    if hit and clock.monotonic() < hit[0]:
        return hit[1]
    began = clock.monotonic()
    out = compute(ctx, p)
    took = clock.monotonic() - began
    # an empty archive is never remembered: on a slow machine "no documents yet" stood there a minute after the first upload
    if took < SLOW_SECONDS or not out.total:
        return out
    if len(_CACHE) > 500:
        _CACHE.clear()
    _CACHE[key] = (clock.monotonic() + min(STATS_SECONDS, max(5, 20 * took)), out)  # the dearer, the longer
    return out
