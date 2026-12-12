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
    from . import auth, devices, models, reminders, reply, routing, sources  # noqa: F401
    migrate(engine)
    from . import search
    search.ensure_index(engine)


# --- schema versions ------------------------------------------------------------------------------------------------
# A small own migration mechanism instead of Alembic (no new dependency; third review R5). The table
# `schema_migration` records every numbered step that ran. Version 1 is the baseline: the schema of 0.1.0 as
# create_all makes it; a database from the prototype (made by create_all, perhaps missing newer nullable columns) is
# brought to it and recorded the same way. Additive changes – new tables, new nullable columns – keep being applied on
# every start; everything else (renames, data changes, NOT NULL, constraints) is a numbered step appended to
# MIGRATIONS, run once, in order, in one transaction each. A database newer than this program is refused, so an older
# version is never started on it after an update (roll back with the backup taken before the update, Betrieb.md).

def _baseline(conn) -> None:
    """Version 1: nothing beyond create_all and the added columns (they run before every step)."""


MIGRATIONS: list[tuple[int, str, object]] = [
    (1, "baseline: schema of 0.1.0 (create_all; prototype databases get their missing nullable columns)", _baseline),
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
