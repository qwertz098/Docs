"""Saved views, tasks, the export of a view or a search as ZIP, and the system overview (counts)."""
import csv
import io
import os
import zipfile
from datetime import datetime
from pathlib import PurePath

from sqlalchemy import func, select

from . import __version__, reading, storage
from . import models as m
from . import schemas as s
from .auditlog import audit
from .commands import CommandError, Context, command
from .config import settings
from .documents import list_documents
from .filing import _safe_name, main_file
from .masterdata import _readable
from .proposals import list_proposals


def cell(value):
    """A value for a CSV file people open in a spreadsheet: text that starts like a formula (= + - @, tab, carriage
    return) gets a leading apostrophe so it is never run (CSV/formula injection). Numbers stay numbers."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value

def _view_out(ctx: Context, v: m.View) -> s.ViewOut:
    try:
        r = list_documents(ctx, s.ListIn.model_validate({**(v.query or {}), "limit": 3}))
        n, previews = r.total, [x.id for x in r.items]
    except Exception:
        n, previews = 0, []
    period = None
    if (v.query or {}).get("year") in ("current", "last"):
        from . import region
        rng = region.year_range(ctx, (v.query or {})["year"])
        if rng is not None:
            start, end = rng
            period = str(start.year) if start.year == end.year else f"{start.year}/{end.year % 100:02d}"
    return s.ViewOut(id=v.id, name=v.name, query=v.query or {}, count=n, builtin=v.builtin, hidden=bool(v.hidden), position=v.position, previews=previews,
                     period=period)


BUILTIN_VIEWS = [  # key, name (the UI translates by key), query
    ("todo", "To do", {"todo": True, "sort": "due"}),
    ("unpaid", "Unpaid", {"tag": "unpaid", "sort": "due"}),
    ("recent", "Recently filed", {"status": "filed", "since_days": 30}),
    ("tax_last", "Tax last year (return)", {"tag": "tax", "year": "last"}),
    ("tax", "Tax this year (collecting)", {"tag": "tax", "year": "current"}),
    ("contracts", "Contracts and insurance", {"doc_types": ["contract", "insurance"]}),
    ("statements", "Bank statements", {"doc_type": "statement", "sort": "date"}),
    ("paper", "Paper originals", {"has_asn": True, "sort": "asn"}),
    ("trash", "Trash", {"trash": True}),
]


def seed_views(session) -> None:
    have = {b for (b,) in session.execute(select(m.View.builtin).where(m.View.builtin.is_not(None))).all()}
    for i, (key, name, query) in enumerate(BUILTIN_VIEWS):
        if key not in have:
            session.add(m.View(name=name, query=query, builtin=key, position=i))
    session.commit()


@command("view.list", "Saved views (search plus tags) with counts", input=s.Empty, output=s.ViewList, method="GET", path="/views")
def list_views(ctx: Context, p: s.Empty) -> s.ViewList:
    q = select(m.View).order_by(m.View.position.is_(None), m.View.position, m.View.name)
    if ctx.user_id:
        q = q.where((m.View.owner_id == ctx.user_id) | m.View.owner_id.is_(None))
    return s.ViewList(items=[_view_out(ctx, v) for v in ctx.session.scalars(q)])


@command("view.create", "Save a view: a search with tag filters (documents are found under every tag they carry)",
         input=s.ViewIn, output=s.ViewOut, method="POST", path="/views", kind="write")
def create_view(ctx: Context, p: s.ViewIn) -> s.ViewOut:
    q = {k: v for k, v in s.ListIn.model_validate(p.query).model_dump(exclude_defaults=True).items() if k not in ("limit", "offset")}
    v = m.View(name=p.name.strip()[:200], query=q, owner_id=ctx.user_id)
    ctx.session.add(v)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "view_create", None, {"name": v.name, "query": q})
    return _view_out(ctx, v)


@command("view.update", "Rename, hide or move a view (views that come with Docs are hidden, not deleted)", input=s.ViewUpdateIn,
         output=s.ViewOut, method="PATCH", path="/views/{id}", kind="write")
def update_view(ctx: Context, p: s.ViewUpdateIn) -> s.ViewOut:
    v = ctx.session.get(m.View, p.id)
    if v is None or (v.owner_id and v.owner_id != ctx.user_id):
        raise CommandError("View not found.", 404)
    if p.name:
        v.name = p.name.strip()[:200]
    if p.hidden is not None:
        v.hidden = p.hidden
    if p.position is not None:
        v.position = p.position
    return _view_out(ctx, v)


@command("view.delete", "Delete a saved view (the documents stay)", input=s.ViewIdIn, output=s.Ok, method="DELETE",
         path="/views/{id}", kind="propose")
def delete_view(ctx: Context, p: s.ViewIdIn) -> s.Ok:
    v = ctx.session.get(m.View, p.id)
    if v is None or (v.owner_id and v.owner_id != ctx.user_id):
        raise CommandError("View not found.", 404, code="not_found")
    if v.builtin:
        v.hidden = True  # views that come with Docs are hidden, so they do not come back on the next start
        return s.Ok()
    ctx.session.delete(v)
    audit(ctx.session, ctx.actor, "view_delete", None, {"name": v.name})
    return s.Ok()


def export_max() -> int:
    return max(1, int(os.environ.get("DOCS_EXPORT_MAX", "5000") or 5000))


def export_query(ctx: Context, query: dict, name: str) -> tuple[bytes, str, bool]:
    """ZIP with the originals (unchanged) and index.csv for a view or any search: every filter of document.list,
    page by page, up to DOCS_EXPORT_MAX documents (truncated = True when more matched)."""
    query = {k: v for k, v in query.items() if k not in ("limit", "offset")}
    ids: list[str] = []
    total, offset, cap = 0, 0, export_max()
    while len(ids) < cap:
        page = list_documents(ctx, s.ListIn.model_validate({**query, "limit": 500, "offset": offset}))
        total = page.total
        ids += [x.id for x in page.items]
        offset += 500
        if not page.items or offset >= total:
            break
    truncated = total > cap or len(ids) > cap
    ids = ids[:cap]
    docs = [d for d in (ctx.session.get(m.Document, i) for i in ids) if d is not None]
    buf = io.BytesIO()
    rows = io.StringIO()
    w = csv.writer(rows, delimiter=";")
    w.writerow(["file", "title", "date", "correspondent", "type", "amount", "tags", "sha256", "document_id"])
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in enumerate(docs, 1):
            mf = main_file(d)
            fname = f"{n:03d}_{_safe_name(d.title)}{PurePath(mf.filename).suffix}"
            z.writestr(fname, storage.get(mf.storage_key))
            w.writerow([cell(x) for x in (fname, d.title, d.doc_date or "", d.correspondent.name if d.correspondent else "",
                                          d.doc_type.code if d.doc_type else "", d.amount if d.amount is not None else "",
                                          ",".join(t.name for t in d.tags), mf.sha256, d.id)])
        z.writestr("index.csv", rows.getvalue())
    audit(ctx.session, ctx.actor, "export", None, {"name": name, "query": query, "documents": len(docs), "truncated": truncated})
    ctx.session.commit()
    return buf.getvalue(), f"{_safe_name(name)}.zip", truncated


@command("task.list", "My tasks: documents with the status tag 'todo', due first", input=s.Empty, output=s.DocumentList,
         method="GET", path="/tasks")
def list_tasks(ctx: Context, p: s.Empty) -> s.DocumentList:
    res = list_documents(ctx, s.ListIn(todo=True, limit=500))
    res.items.sort(key=lambda x: (x.due_date is None, x.due_date or datetime.max.date()))
    return res


_BYTES: dict[tuple, tuple[float, int]] = {}
BYTES_SECONDS = 300


def _stored_bytes(ctx: Context, mine) -> int:
    """The size of the originals the person may read, remembered for a few minutes per set of spaces: it adds up
    every file (half of the info call's time with 200,000 documents), and the app asks for the info on every page."""
    import time
    from . import auth
    key = tuple(sorted(auth.readable(ctx.session, ctx.user_id))) if ctx.user_id else ("*",)
    hit = _BYTES.get(key)
    if hit and time.monotonic() - hit[0] < BYTES_SECONDS:
        return hit[1]
    n = ctx.session.scalar(select(func.coalesce(func.sum(m.StoredFile.size_bytes), 0)).join(m.Document)
                           .where(m.StoredFile.role != "derived", mine)) or 0
    if len(_BYTES) > 1000:
        _BYTES.clear()
    _BYTES[key] = (time.monotonic(), int(n))
    return int(n)


@command("system.info", "Version, database, text recognition, chat, counts (stack, tasks, trash)", input=s.Empty,
         output=s.InfoOut, method="GET", path="/info")
def info(ctx: Context, p: s.Empty) -> s.InfoOut:
    from . import auth
    mine = _readable(ctx)
    live = select(func.count()).select_from(m.Document).where(m.Document.deleted_at.is_(None), mine)
    shared = select(auth.Space.id).where(auth.Space.kind == "inbox")
    counts = {"documents": ctx.session.scalar(live),
              "stack": ctx.session.scalar(live.where(m.Document.status == "inbox", m.Document.space_id.not_in(shared))),
              "tasks": list_documents(ctx, s.ListIn(todo=True, limit=1)).total,
              "trash": ctx.session.scalar(select(func.count()).select_from(m.Document).where(m.Document.deleted_at.is_not(None), mine)),
              "proposals": len(list_proposals(ctx, s.Empty()).items),
              # the quarantine is the administrators' business (W5)
              "quarantine": ctx.session.scalar(select(func.count()).select_from(m.Quarantine).where(m.Quarantine.status == "held"))
              if ctx.user_id is None or auth.is_admin(ctx.session, ctx.user_id) else 0,
              "bytes": _stored_bytes(ctx, mine)}
    inbox = ctx.session.scalars(shared).first()
    if inbox and (ctx.user_id is None or auth.sees_shared_inbox(ctx.session, ctx.user_id)):
        counts["shared_inbox"] = ctx.session.scalar(select(func.count()).select_from(m.Document).where(
            m.Document.deleted_at.is_(None), m.Document.space_id == inbox))
    try:
        import shutil
        counts["disk_free"] = shutil.disk_usage(settings.storage_dir if settings.storage_dir.exists() else settings.data_dir).free
    except OSError:
        pass
    from . import updates
    admin = ctx.user_id is None or auth.is_admin(ctx.session, ctx.user_id)
    return s.InfoOut(version=__version__, database="sqlite" if settings.is_sqlite else "postgresql", storage="folder",
                     ocr=reading.status(), assistant=bool(settings.assistant_url), keep_capture_metadata=settings.keep_capture_metadata, counts=counts,
                     last_update=updates.last_update(ctx.session) if admin else None)
