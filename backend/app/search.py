"""Full text: SQLite FTS5, PostgreSQL to_tsvector (Docs.md 3d). One small interface."""
from contextvars import ContextVar

from sqlalchemy import Engine, bindparam, text

from .config import settings


def ensure_index(engine: Engine) -> None:
    if engine.dialect.name == "sqlite":
        with engine.begin() as c:
            c.execute(text("CREATE VIRTUAL TABLE IF NOT EXISTS document_fts USING fts5(document_id UNINDEXED, title, body, "
                           "tokenize='unicode61 remove_diacritics 2')"))


# While a batch runs (batch.py): the documents to index, done once per chunk by `flush` – the FTS5 table finds a
# document's row only by reading the whole table, so one DELETE for a hundred documents instead of one each.
DEFER: ContextVar[dict | None] = ContextVar("docs_search_defer", default=None)


def _body(doc) -> str:
    return " ".join(filter(None, [doc.text, doc.note, doc.correspondent.name if doc.correspondent else None,
                                  " ".join(t.name for t in doc.tags), " ".join(str(v) for v in (doc.fields or {}).values())]))


def index(session, doc) -> None:
    if session.get_bind().dialect.name != "sqlite":
        return
    later = DEFER.get()
    if later is not None:
        later[doc.id] = doc
        return
    session.execute(text("DELETE FROM document_fts WHERE document_id = :id"), {"id": doc.id})
    session.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:id, :t, :b)"), {"id": doc.id, "t": doc.title, "b": _body(doc)})


def flush(session) -> None:
    """Index the documents a batch collected (DEFER) in one go."""
    later = DEFER.get()
    if not later or session.get_bind().dialect.name != "sqlite":
        if later is not None:
            later.clear()
        return
    docs = list(later.values())
    later.clear()
    session.execute(text("DELETE FROM document_fts WHERE document_id IN :ids").bindparams(bindparam("ids", expanding=True)),
                    {"ids": [d.id for d in docs]})
    session.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:id, :t, :b)"),
                    [{"id": d.id, "t": d.title, "b": _body(d)} for d in docs])


def _fts_query(q: str, any_word: bool = False) -> str:
    words = [w.replace('"', "") for w in q.split() if w.strip() and w != "OR"]
    return (" OR " if any_word else " ").join(f'"{w}"*' for w in words)


def matching_ids(session, q: str, limit: int = 500, any_word: bool = False) -> list[tuple[str, str]]:
    """[(document_id, snippet)] best first."""
    if session.get_bind().dialect.name == "sqlite":
        rows = session.execute(text("SELECT document_id, snippet(document_fts, 2, '[', ']', ' … ', 12) FROM document_fts "
                                    "WHERE document_fts MATCH :q ORDER BY rank LIMIT :n"), {"q": _fts_query(q, any_word), "n": limit}).all()
        return [(r[0], r[1]) for r in rows]
    import re
    words = [w for w in re.findall(r"\w+", q) if w != "OR"]
    tsq = (" | " if any_word else " & ").join(f"{w}:*" for w in words) or "''"
    rows = session.execute(text("SELECT id, ts_headline('simple', coalesce(text, title), to_tsquery('simple', :q), 'MaxWords=20, MinWords=6') "
                                "FROM document WHERE deleted_at IS NULL AND to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(text,'') || ' ' || "
                                "coalesce(note,'')) @@ to_tsquery('simple', :q) LIMIT :n"), {"q": tsq, "n": limit}).all()
    return [(r[0], r[1]) for r in rows]


__all__ = ["ensure_index", "index", "matching_ids", "settings"]
