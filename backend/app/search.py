"""Full text: SQLite FTS5, PostgreSQL to_tsvector (Docs.md 3d). One small interface."""
from sqlalchemy import Engine, text

from .config import settings


def ensure_index(engine: Engine) -> None:
    if engine.dialect.name == "sqlite":
        with engine.begin() as c:
            c.execute(text("CREATE VIRTUAL TABLE IF NOT EXISTS document_fts USING fts5(document_id UNINDEXED, title, body, "
                           "tokenize='unicode61 remove_diacritics 2')"))


def index(session, doc) -> None:
    if session.get_bind().dialect.name != "sqlite":
        return
    session.execute(text("DELETE FROM document_fts WHERE document_id = :id"), {"id": doc.id})
    body = " ".join(filter(None, [doc.text, doc.note, doc.correspondent.name if doc.correspondent else None,
                                  " ".join(t.name for t in doc.tags), " ".join(str(v) for v in (doc.fields or {}).values())]))
    session.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:id, :t, :b)"), {"id": doc.id, "t": doc.title, "b": body})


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
