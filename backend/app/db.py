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
    """Connect and create the schema. The prototype uses create_all; Alembic migrations come with the first release."""
    global engine
    url = url or settings.database_url
    if url.startswith("sqlite:///"):
        from pathlib import Path
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(url)
    SessionLocal.configure(bind=engine)
    from . import auth, devices, models, routing, sources  # noqa: F401
    Base.metadata.create_all(engine)
    _add_missing_columns(engine)
    from . import search
    search.ensure_index(engine)


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _add_missing_columns(eng) -> None:
    """Prototype schema updates without Alembic: new nullable columns are added to existing tables."""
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
