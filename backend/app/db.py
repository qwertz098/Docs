"""Database: SQLite (small installations) or PostgreSQL, same models."""
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str):
    kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {"pool_pre_ping": True}
    engine = create_engine(url, **kwargs)
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _pragmas(conn, _):
            cur = conn.cursor()
            cur.execute("PRAGMA journal_mode=WAL")
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA busy_timeout=10000")
            cur.close()
        _close_cursors_on_checkin(engine)
    return engine


def _close_cursors_on_checkin(engine) -> None:
    """SQLite: no connection goes back to the pool with a statement still running on it.

    A query whose rows were not all read (a streamed Core result, `yield_per`, `fetchone` of several rows) keeps its
    statement active while its cursor lives, and with it the WAL read snapshot of the moment it started. The pool's reset
    on return does not end that: Python's sqlite3 sends no ROLLBACK outside an explicit transaction and, since Python
    3.11, no longer resets the statements on rollback. A cursor kept alive past its session (by an exception's traceback
    in a reference cycle, which may wait for a full garbage collection, or by anything else) thus leaves one pooled
    connection reading the database as it was: every n-th request (n = pool size) misses rows written since, and a
    sign-in made a moment ago answers 401. So every cursor the engine opens is remembered with its connection and closed
    when the connection is checked in; a result read after its session ended fails loudly instead of reading old rows."""
    import weakref

    @event.listens_for(engine, "before_cursor_execute")
    def _remember(conn, cursor, *_):
        cursors = conn.info.get("cursors")
        if cursors is None:
            cursors = conn.info["cursors"] = weakref.WeakSet()
        cursors.add(cursor)

    @event.listens_for(engine, "checkin")
    def _close(dbapi_connection, record):
        cursors = record.info.pop("cursors", None)
        for cur in list(cursors or ()):
            try:
                cur.close()
            except Exception:  # noqa: BLE001  a cursor of a connection that is gone: nothing left to end
                pass


engine = None
SessionLocal = sessionmaker(expire_on_commit=False)


def init(url: str | None = None) -> None:
    """Connect and bring the schema up to date (`migrate`)."""
    global engine
    url = url or settings.database_url
    if url.startswith("sqlite:///"):
        from pathlib import Path
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(url)
    SessionLocal.configure(bind=engine)
    from . import ai_hints, apps, auth, batch, deadlines, devices, duplicates, fields, incomplete, models, objects, oidc, reminders, reply, routing, sources, todos  # noqa: F401
    migrate(engine)
    from . import updates
    with SessionLocal() as session:
        updates.record(session, LAST_MIGRATION, bool(LAST_MIGRATION.get("existed")))
    from . import search
    search.ensure_index(engine)
    try:
        search.backfill_for(5.0)  # documents without a full-text entry (after step 5); the rest: the job in main.py
    except Exception:  # the search waits for the job; Docs starts all the same
        import logging
        logging.getLogger("docs.search").exception("full text: indexing at start failed")


# --- schema versions ------------------------------------------------------------------------------------------------
# A small own migration mechanism instead of Alembic (no new dependency; third review R5). The table
# `schema_migration` records every numbered step that ran. Version 1 is the baseline: the schema of 0.1.0 as
# create_all makes it; a database from the prototype (made by create_all, perhaps missing newer nullable columns) is
# brought to it and recorded the same way. Additive changes – new tables, new nullable columns, new indexes declared
# on existing tables – keep being applied on every start; everything else (renames, data changes, NOT NULL, constraints) is a numbered step appended to
# MIGRATIONS, run once, in order, in one transaction each – also on SQLite, where pysqlite would commit every DROP or
# ALTER on its own: there the step runs inside an explicit BEGIN IMMEDIATE (which also keeps a second process out). A
# database newer than this program is refused, so an older version is never started on it after an update (roll back
# with the backup taken before the update, Betrieb.md). A step that writes files (step 2) must still be re-runnable: a
# crash after its file and before the commit leaves the database as it was, and the next start runs the step again.
# Before the first pending step on a database with data, a backup set is made with the normal backup (updates.py,
# Paperless comparison no. 9); it reads through the models after the additive columns are added, so a future step that
# renames or drops a column the models still read must come with models that read the old and the new state.

def _baseline(conn) -> None:
    """Version 1: nothing beyond create_all and the added columns (they run before every step)."""


# Contracts and accounts left Docs (Kristian 2026-12-12: contracts and money belong to the ERP). Their tables, children
# first (the order they are dropped in), and the JSON columns among them.
REMOVED_TABLES = ("payment_link", "bank_txn", "transfer_batch", "contract_value", "contract_doc", "contract_reminder", "contract",
                  "bank_account")
_REMOVED_JSON = {"csv_mapping", "items", "reasons", "remind_to"}
REMOVED_FILE = "removed-contracts-accounts-{date}.json"


def _plain(value, column: str, kind=None):
    """A value of a removed row for JSON: dates and times ISO 8601, decimals as text, bytes base64, JSON as JSON – the
    same on SQLite (which answers numbers as floats and times as text) and PostgreSQL. `kind`: the column's type."""
    import base64
    import json
    from datetime import date, datetime, timezone
    from decimal import Decimal
    from sqlalchemy import DateTime, Float, Numeric
    if value is None:
        return None
    if isinstance(kind, Numeric) and not isinstance(kind, Float) and isinstance(value, int | float | Decimal):
        d = Decimal(str(value))
        return str(d.quantize(Decimal(1).scaleb(-kind.scale)) if kind.scale is not None else d)
    if isinstance(kind, DateTime) and isinstance(value, str):  # SQLite keeps Docs' UTC times without the offset
        try:
            v = datetime.fromisoformat(value)
        except ValueError:
            return value
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).isoformat()
    if isinstance(value, str) and column in _REMOVED_JSON:
        try:
            return json.loads(value)
        except ValueError:
            return value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, bytes | bytearray | memoryview):
        return base64.b64encode(bytes(value)).decode()
    return value


def removed_export_of(tables: dict):
    """An export file in the data folder that holds exactly these tables already (a step that ran again after a crash,
    a set restored twice), or None."""
    import json
    for p in sorted(settings.data_dir.glob(REMOVED_FILE.format(date="*"))):
        try:
            if json.loads(p.read_text(encoding="utf-8")).get("tables") == tables:
                return p
        except (OSError, ValueError):
            continue
    return None


def removed_file_path():
    """Where step 2 writes the rows of the removed tables: the data folder, one file per day (a second run on the
    same day gets -2, -3 …)."""
    from datetime import date
    base = settings.data_dir / REMOVED_FILE.format(date=date.today().isoformat())
    n, path = 2, base
    while path.exists():
        path = base.with_name(f"{base.stem}-{n}.json")
        n += 1
    return path


def _remove_contracts_accounts(conn) -> None:
    """Version 2: contracts, value history, contract reminders, accounts, bookings, payment links and transfer files
    are no longer part of Docs. Their rows are written to `removed-contracts-accounts-<date>.json` in the data folder
    (format docs-removed/1: per table its columns and rows, values as in a backup set's data/), which the next backup
    sets carry along (backup.py, `removed/`; a restore puts it back, backup.restore_removed), so MiniERP can take them
    over; then the tables are dropped. No file when every one of them is empty."""
    import json
    import os
    from datetime import datetime, timezone
    from sqlalchemy import inspect, text
    insp = inspect(conn)
    present = [t for t in REMOVED_TABLES if insp.has_table(t)]
    if not present:
        return
    tables, total = {}, 0
    for t in reversed(present):  # parents first in the file: easier to read
        types = {c["name"]: c["type"] for c in insp.get_columns(t)}
        cols = list(types)
        rows = conn.execute(text(f'SELECT * FROM "{t}"')).mappings().all()
        tables[t] = {"columns": cols, "rows": [[_plain(r[c], c, types[c]) for c in cols] for r in rows]}
        total += len(rows)
    if total and removed_export_of(tables) is None:  # run again after a crash before the commit: the file is there
        out = {"format": "docs-removed/1", "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "why": "Contracts and accounts left Docs (decision of 2026-12-12: contracts and money belong to the ERP). "
                      "These are the rows of the removed tables at the update, for MiniERP or another program to take over.",
               "tables": tables}
        path = removed_file_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
    for t in present:
        conn.execute(text(f'DROP TABLE "{t}"'))


def _owner_ref_index(conn) -> None:
    """Version 3: the index of the ERP link (owner_app, external_ref kind and id; columns added before every step). Since
    declared indexes are also created on every start (`_add_missing_indexes`, before the steps), this step usually finds
    it there already; it stays so the numbering of databases that recorded it keeps meaning the same."""
    from sqlalchemy import text
    conn.execute(text('CREATE INDEX IF NOT EXISTS ix_document_owner_ref ON document (owner_app, ext_kind, ext_id)'))


def _asn_ranges(conn) -> None:
    """Version 4: several ASN ranges (Paperless-ngx comparison, item 10). The ASN is unique within its range, no longer
    across all documents: the default range is made from the paper settings (prefix, digits; the next number after the
    highest one given), every document with an ASN gets it, and the unique index moves to (asn_range_id, asn).
    PostgreSQL drops the old unique constraint. SQLite cannot drop a column's UNIQUE without copying the whole table
    (with foreign keys switched off, outside a transaction); so the old column is renamed to `asn_v1` (keeping its
    UNIQUE, now holding only NULLs), a new `asn` column takes the numbers – all inside this step's transaction. SQLite's
    rename also moves every index on the column to `asn_v1` – among them `uq_document_asn`, which the additive step
    (`_add_missing_indexes`) has already made before the numbered steps: such indexes are dropped before the rename and
    made again on the new column."""
    import json
    import uuid
    from datetime import datetime, timezone
    from sqlalchemy import inspect, text
    insp = inspect(conn)
    cols = {c["name"] for c in insp.get_columns("document")}
    if conn.dialect.name == "postgresql":
        for uc in insp.get_unique_constraints("document"):
            if uc["column_names"] == ["asn"] and uc.get("name"):
                conn.execute(text(f'ALTER TABLE document DROP CONSTRAINT "{uc["name"]}"'))
    else:
        unique = any(u["column_names"] == ["asn"] for u in insp.get_unique_constraints("document")) or \
            any(i["column_names"] == ["asn"] and i.get("unique") for i in insp.get_indexes("document"))
        if unique and "asn_v1" not in cols:
            on_asn = [(n, ddl) for n, ddl in conn.execute(text("SELECT name, sql FROM sqlite_master WHERE type = 'index' AND "
                                                               "tbl_name = 'document' AND sql IS NOT NULL")).all()
                      if "asn" in {r[2] for r in conn.exec_driver_sql(f'PRAGMA index_info("{n}")')}]
            for n, _ in on_asn:
                conn.execute(text(f'DROP INDEX "{n}"'))
            conn.execute(text('ALTER TABLE document RENAME COLUMN asn TO asn_v1'))
            conn.execute(text('ALTER TABLE document ADD COLUMN asn INTEGER'))
            conn.execute(text('UPDATE document SET asn = asn_v1, asn_v1 = NULL WHERE asn_v1 IS NOT NULL'))
            for _, ddl in on_asn:
                conn.execute(text(ddl))
    if "asn_range_id" not in {c["name"] for c in inspect(conn).get_columns("document")}:
        conn.execute(text('ALTER TABLE document ADD COLUMN asn_range_id VARCHAR(36)'))
    row = conn.execute(text("SELECT id FROM asn_range WHERE builtin = 'default'")).first()
    if row is None:
        raw = conn.execute(text("SELECT value FROM setting WHERE key = 'paper'")).scalar()
        cfg = (json.loads(raw) if isinstance(raw, str) else raw) or {}
        top = conn.execute(text("SELECT COALESCE(MAX(asn), 0) FROM document")).scalar() or 0
        rid = str(uuid.uuid4())
        conn.execute(text("INSERT INTO asn_range (id, name, prefix, separator, digits, next_number, builtin, created_at) "
                          "VALUES (:id, :name, :prefix, ' ', :digits, :next, 'default', :at)"),
                     {"id": rid, "name": "Standard", "prefix": str(cfg.get("prefix") or "ASN")[:8], "digits": int(cfg.get("digits") or 5),
                      "next": int(top) + 1, "at": datetime.now(timezone.utc)})
    else:
        rid = row[0]
    conn.execute(text("UPDATE document SET asn_range_id = :r WHERE asn IS NOT NULL AND asn_range_id IS NULL"), {"r": rid})
    conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_document_asn ON document (asn_range_id, asn)"))


def _fulltext(conn) -> None:
    """Version 5: full text done right on PostgreSQL (maintained tsvector column, GIN index, unaccent) and the key
    table of SQLite's FTS5 rows (search.migrate_step). The PostgreSQL entries are written afterwards in chunks of 500,
    each its own transaction (search.backfill: at start for a few seconds, then a job every minute), so a large
    database is not locked for long; the step and the backfill can run again."""
    from . import search
    search.migrate_step(conn)


# Indexes the load test with 50,000 and 200,000 documents asked for (backend/scripts/bench_large.py, README ›
# Performance). Partial indexes (WHERE …) and expressions work the same on SQLite and PostgreSQL; the lists' queries
# carry exactly these conditions and sort expressions. Most of them hold every column a count needs: SQLite keeps the
# text inside the row, so reading rows for a count was the slow part, and PostgreSQL counts from the index alone.
# - live: the default list and its count (newest first, owner, space); trash and status the same for their part;
# - sorted by date or due date without sorting the whole table; a year's documents;
# - per space: the counts of tags, correspondents and types (facets), and the tag filter's join;
# - a type's documents and the paper originals (views) counted from their own index;
# - correspondent, tag, file, history: found from their side (also what deleting a correspondent needs).
INDEXES = (
    "ix_document_live ON document (owner_app, created_at, space_id) WHERE deleted_at IS NULL",
    "ix_document_trash ON document (owner_app, created_at, space_id) WHERE deleted_at IS NOT NULL",
    "ix_document_status ON document (status, owner_app, created_at, space_id) WHERE deleted_at IS NULL",
    "ix_document_by_date ON document (owner_app, (doc_date IS NULL), doc_date DESC, created_at DESC) WHERE deleted_at IS NULL",
    "ix_document_by_due ON document (owner_app, (due_date IS NULL), due_date, created_at DESC) WHERE deleted_at IS NULL",
    "ix_document_doc_date ON document (doc_date, owner_app, space_id) WHERE deleted_at IS NULL",
    "ix_document_live_space ON document (space_id, correspondent_id, doc_type_id, id) WHERE deleted_at IS NULL",
    "ix_document_correspondent ON document (correspondent_id)",
    "ix_document_doc_type ON document (doc_type_id, owner_app, space_id) WHERE deleted_at IS NULL",
    "ix_document_paper ON document (owner_app, asn, space_id) WHERE deleted_at IS NULL AND asn IS NOT NULL",
    "ix_document_tag_tag ON document_tag (tag_id, document_id)",
    "ix_stored_file_document ON stored_file (document_id)",
    "ix_audit_log_document ON audit_log (document_id)",
)
# SQLite only: a full-text hit is checked against the list (live, owner, space) from the index instead of the row,
# which SQLite reads past the text (PostgreSQL ranks its hits differently, search.ranked).
SQLITE_INDEXES = ("ix_document_live_id ON document (id, owner_app, space_id) WHERE deleted_at IS NULL",)


def _load_indexes(conn) -> None:
    """Version 6: the indexes of the load test (INDEXES). They come after step 4, which on SQLite moves `asn` to a new
    column (`ix_document_paper` on the old one would have followed it to `asn_v1`). On PostgreSQL each takes a few seconds on 200,000 documents,
    during which writes to the table wait (not reads)."""
    from sqlalchemy import inspect, text
    have = set(inspect(conn).get_table_names())
    for ddl in INDEXES + (SQLITE_INDEXES if conn.dialect.name == "sqlite" else ()):
        if ddl.split(" ON ")[1].split(" ")[0] in have:
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {ddl}"))
    if conn.dialect.name == "postgresql":
        conn.execute(text("ANALYZE document"))  # fresh statistics for the planner (partial indexes)
    else:
        conn.execute(text("ANALYZE"))


def _todo_links(conn) -> None:
    """Version 7: the OpenTodo links (todos.py; the tables themselves are additive): a person links a task or note to a
    document once, and a webhook finds the links of its item."""
    from . import todos
    todos.migrate_step(conn)


def _tag_source_width(conn) -> None:
    """Version 8: who set a tag (`document_tag.source`) holds an app's name since every app of the suite may tag its
    documents (app link, 2026-12-20): app names have up to 20 characters, the column had 10 (PostgreSQL refused
    `vereinsheim`). SQLite does not enforce the length; its column stays as it is."""
    from sqlalchemy import text
    if conn.dialect.name == "postgresql":
        conn.execute(text("ALTER TABLE document_tag ALTER COLUMN source TYPE VARCHAR(20)"))


def _sealed_files(conn) -> None:
    """Version 9: stored files may be encrypted (fileencryption.py; the columns `sealed` are additive). Nothing to do
    here, but an older Docs would hand out encrypted files as they are: this number keeps it from starting."""


def _deadline_keys(conn) -> None:
    """Version 10: the deadlines found in documents (deadlines.py; the table itself is additive) are one entry per
    document, kind, day and time, so reading a text again updates them instead of doubling them."""
    from . import deadlines
    deadlines.migrate_step(conn)


MIGRATIONS: list[tuple[int, str, object]] = [
    (1, "baseline: schema of 0.1.0 (create_all; prototype databases get their missing nullable columns)", _baseline),
    (2, "contracts and accounts removed: rows to removed-contracts-accounts-<date>.json, tables dropped", _remove_contracts_accounts),
    (3, "ERP link: index on document (owner_app, ext_kind, ext_id)", _owner_ref_index),
    (4, "several ASN ranges: default range from the paper settings, ASN unique within its range", _asn_ranges),
    (5, "full text: PostgreSQL tsvector column with GIN index and unaccent, SQLite FTS key table", _fulltext),
    (6, "load test: indexes for lists, trash, stack, dates, tags, correspondents, types, files, history", _load_indexes),
    (7, "OpenTodo: one link per person, document and item; links found by the item's id", _todo_links),
    (8, "app link: tag source holds an app's name (up to 20 characters)", _tag_source_width),
    (9, "file encryption: stored files may be encrypted (an older version cannot read them)", _sealed_files),
    (10, "deadlines: one entry per document, kind, day and time", _deadline_keys),
]


def _lock(conn) -> None:
    """One process migrates at a time (several workers starting together on PostgreSQL)."""
    from sqlalchemy import text
    if conn.dialect.name == "postgresql":
        conn.execute(text("SELECT pg_advisory_xact_lock(4711002)"))


def schema_version(eng=None) -> int:
    from sqlalchemy import inspect, text
    eng = eng or engine
    if not inspect(eng).has_table("schema_migration"):
        return 0
    with eng.connect() as conn:
        return int(conn.execute(text("SELECT COALESCE(MAX(version), 0) FROM schema_migration")).scalar() or 0)


# What the last `migrate` did (db.init records it, updates.record): whether the database had data before, the steps
# that ran and the backup taken before them.
LAST_MIGRATION: dict = {}


@contextmanager
def _update_lock(eng):
    """Held while the backup before the steps and the steps run: a second process starting at the same time (several
    workers on PostgreSQL) waits, then finds nothing left to do and makes no second backup. Another key than `_lock`,
    which each step takes in its own transaction."""
    if eng.dialect.name != "postgresql":
        yield
        return
    from sqlalchemy import text
    with eng.connect() as conn:
        conn.execute(text("SELECT pg_advisory_lock(4711003)"))
        conn.commit()
        try:
            yield
        finally:
            conn.execute(text("SELECT pg_advisory_unlock(4711003)"))
            conn.commit()


def _versions(eng) -> set[int]:
    from sqlalchemy import text
    with eng.connect() as conn:
        return {int(v) for v in conn.execute(text("SELECT version FROM schema_migration")).scalars()}


def migrate(eng) -> list[int]:
    """Bring the schema up to date; returns the numbers of the steps that ran now. Before the first numbered step on a
    database with data, a backup set is made (updates.backup_before_steps); if it fails nothing is changed."""
    from datetime import datetime, timezone
    from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, text
    from . import updates
    LAST_MIGRATION.clear()
    existed = updates.has_data(eng)
    LAST_MIGRATION["existed"] = existed
    meta = MetaData()
    table = Table("schema_migration", meta, Column("version", Integer, primary_key=True), Column("name", String(200)),
                  Column("applied_at", DateTime(timezone=True)))
    latest = max(v for v, _, _ in MIGRATIONS)
    with eng.begin() as conn:
        _lock(conn)
        meta.create_all(conn)
        have = {int(v) for v in conn.execute(text("SELECT version FROM schema_migration")).scalars()}
    if have and max(have) > latest:
        raise RuntimeError(f"The database has schema version {max(have)}, this Docs knows up to {latest}: start the newer "
                           "version, or restore the backup taken before the update.")
    from .backup_tables import _models
    _models()  # every table is known (the backup before the steps reads them all)
    Base.metadata.create_all(eng)  # additive: new tables
    _add_missing_columns(eng)  # additive: new nullable columns (also how a prototype database reaches the baseline)
    _add_missing_indexes(eng)  # additive: new indexes on existing tables
    _unique_indexes(eng)  # uniqueness behind check-then-insert (review 6a), after mending what an older version let in
    ran: list[int] = []
    with _update_lock(eng):
        have = _versions(eng)
        pending = [v for v, _, _ in MIGRATIONS if v not in have]
        if pending and existed:
            LAST_MIGRATION.update(updates.backup_before_steps(eng, max(have, default=0), latest))
        for version, name, step in sorted(MIGRATIONS, key=lambda m: m[0]):
            if version in have:
                continue
            with eng.begin() as conn:
                if conn.dialect.name == "sqlite":
                    conn.exec_driver_sql("BEGIN IMMEDIATE")  # pysqlite would commit each DDL statement on its own
                _lock(conn)
                if conn.execute(text("SELECT 1 FROM schema_migration WHERE version = :v"), {"v": version}).first():
                    continue  # another process was quicker
                step(conn)  # type: ignore[operator]
                conn.execute(table.insert().values(version=version, name=name[:200], applied_at=datetime.now(timezone.utc)))
            ran.append(version)
    if ran and not existed:  # a new database: no label was printed before, so the printed labels are known from the start
        with eng.begin() as conn:
            conn.execute(text("UPDATE asn_range SET printed_to = 0 WHERE printed_to IS NULL"))
    LAST_MIGRATION["ran"] = ran
    return ran


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


# Uniqueness the code checks before an insert, held by the database too (review 6a, finding 11): one space per app (two
# first uploads at once made two), one number per main version of a document (two new versions at once got the same).
# Created on every start like the additive indexes; what an older version let in is mended first and logged.
UNIQUE_INDEXES = (
    ("uq_space_app_name", "space", "(name) WHERE kind = 'app'"),
    ("uq_stored_file_main_version", "stored_file", "(document_id, version) WHERE role = 'main'"),
)


def _unique_indexes(eng) -> None:
    from sqlalchemy import inspect, text
    with eng.begin() as conn:
        _lock(conn)
        have = set(inspect(conn).get_table_names())
        if "space" in have:
            _merge_app_spaces(conn)
        if "stored_file" in have:
            _renumber_versions(conn)
        for name, table, cols in UNIQUE_INDEXES:
            if table in have:
                conn.execute(text(f"CREATE UNIQUE INDEX IF NOT EXISTS {name} ON {table} {cols}"))


def _merge_app_spaces(conn) -> None:
    """Two spaces of the same app: everything in the later ones moves to the first (by id), the later ones go."""
    import logging
    from sqlalchemy import text
    first: dict[str, str] = {}
    for sid, name in conn.execute(text("SELECT id, name FROM space WHERE kind = 'app' ORDER BY name, id")).all():
        if name not in first:
            first[name] = sid
            continue
        for table in Base.metadata.sorted_tables:
            if "space_id" not in table.c or table.name == "space":
                continue
            if table.c.space_id.primary_key:  # memberships and group rights: none belong on an app's space (auth.py)
                conn.execute(table.delete().where(table.c.space_id == sid))
            else:
                conn.execute(table.update().where(table.c.space_id == sid).values(space_id=first[name]))
        conn.execute(text("DELETE FROM space WHERE id = :id"), {"id": sid})
        logging.getLogger("docs.db").warning("Two spaces of the app %s: the documents of %s moved to %s.", name, sid, first[name])


def _renumber_versions(conn) -> None:
    """Two main files of a document with the same version number: that document's main versions are numbered again in
    the order they were stored (its derived files follow the newest)."""
    import logging
    from sqlalchemy import text
    docs = conn.execute(text("SELECT DISTINCT document_id FROM stored_file WHERE role = 'main' "
                             "GROUP BY document_id, version HAVING COUNT(*) > 1")).scalars().all()
    for doc_id in docs:
        mains = conn.execute(text("SELECT id, version FROM stored_file WHERE document_id = :d AND role = 'main' "
                                  "ORDER BY version, created_at, id"), {"d": doc_id}).all()
        top = max(v for _, v in mains)
        for n, (fid, _) in enumerate(mains, 1):
            conn.execute(text("UPDATE stored_file SET version = :n WHERE id = :id"), {"n": n, "id": fid})
        conn.execute(text("UPDATE stored_file SET version = :n WHERE document_id = :d AND role = 'derived' AND version = :top"),
                     {"n": len(mains), "d": doc_id, "top": top})
        logging.getLogger("docs.db").warning("Document %s had main versions with the same number: numbered 1 to %d again.", doc_id, len(mains))


def _add_missing_indexes(eng) -> None:
    """Additive schema updates: indexes declared on existing tables are created when missing (see `migrate`)."""
    with eng.begin() as conn:
        for table in Base.metadata.sorted_tables:
            for ix in table.indexes:
                ix.create(conn, checkfirst=True)


def _add_missing_columns(eng) -> None:
    """Additive schema updates: new nullable columns are added to existing tables (see `migrate`)."""
    from sqlalchemy import inspect, text
    insp = inspect(eng)
    with eng.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name not in have and col.nullable:
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col.type.compile(eng.dialect)}'))
