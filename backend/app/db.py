"""Database: SQLite (small installations) or PostgreSQL, same models."""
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
    return engine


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
    from . import apps, auth, batch, devices, fields, models, objects, reminders, reply, routing, sources  # noqa: F401
    migrate(engine)
    from . import search
    search.ensure_index(engine)


# --- schema versions ------------------------------------------------------------------------------------------------
# A small own migration mechanism instead of Alembic (no new dependency; third review R5). The table
# `schema_migration` records every numbered step that ran. Version 1 is the baseline: the schema of 0.1.0 as
# create_all makes it; a database from the prototype (made by create_all, perhaps missing newer nullable columns) is
# brought to it and recorded the same way. Additive changes – new tables, new nullable columns – keep being applied on
# every start; everything else (renames, data changes, NOT NULL, constraints) is a numbered step appended to
# MIGRATIONS, run once, in order, in one transaction each – also on SQLite, where pysqlite would commit every DROP or
# ALTER on its own: there the step runs inside an explicit BEGIN IMMEDIATE (which also keeps a second process out). A
# database newer than this program is refused, so an older version is never started on it after an update (roll back
# with the backup taken before the update, Betrieb.md). A step that writes files (step 2) must still be re-runnable: a
# crash after its file and before the commit leaves the database as it was, and the next start runs the step again.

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
    """Version 3: the index of the ERP link (owner_app, external_ref kind and id; columns added before every step)."""
    from sqlalchemy import text
    conn.execute(text('CREATE INDEX IF NOT EXISTS ix_document_owner_ref ON document (owner_app, ext_kind, ext_id)'))


def _asn_ranges(conn) -> None:
    """Version 4: several ASN ranges (Paperless-ngx comparison, item 10). The ASN is unique within its range, no longer
    across all documents: the default range is made from the paper settings (prefix, digits; the next number after the
    highest one given), every document with an ASN gets it, and the unique index moves to (asn_range_id, asn).
    PostgreSQL drops the old unique constraint. SQLite cannot drop a column's UNIQUE without copying the whole table
    (with foreign keys switched off, outside a transaction); so the old column is renamed to `asn_v1` (keeping its
    UNIQUE, now holding only NULLs), a new `asn` column takes the numbers – all inside this step's transaction."""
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
            conn.execute(text('ALTER TABLE document RENAME COLUMN asn TO asn_v1'))
            conn.execute(text('ALTER TABLE document ADD COLUMN asn INTEGER'))
            conn.execute(text('UPDATE document SET asn = asn_v1, asn_v1 = NULL WHERE asn_v1 IS NOT NULL'))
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


MIGRATIONS: list[tuple[int, str, object]] = [
    (1, "baseline: schema of 0.1.0 (create_all; prototype databases get their missing nullable columns)", _baseline),
    (2, "contracts and accounts removed: rows to removed-contracts-accounts-<date>.json, tables dropped", _remove_contracts_accounts),
    (3, "ERP link: index on document (owner_app, ext_kind, ext_id)", _owner_ref_index),
    (4, "several ASN ranges: default range from the paper settings, ASN unique within its range", _asn_ranges),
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


def migrate(eng) -> list[int]:
    """Bring the schema up to date; returns the numbers of the steps that ran now."""
    from datetime import datetime, timezone
    from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, text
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
    Base.metadata.create_all(eng)  # additive: new tables
    _add_missing_columns(eng)  # additive: new nullable columns (also how a prototype database reaches the baseline)
    ran = []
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
    return ran


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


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
