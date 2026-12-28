"""Full text (Docs.md 3d): SQLite FTS5, PostgreSQL a maintained tsvector column with a GIN index. One small interface,
the same text body and the same query rules on both:

- the body is title, text, note, correspondent, tags, the values of the own fields and those of the typed custom
  fields of the document's space (`_body`, `custom_words`);
- words are split at everything that is not a letter or digit, case and accents do not matter;
- every word must occur; the last word also matches as a prefix ("rech" finds "Rechnung"); "words in quotes" must
  occur in this order; best hits first (SQLite bm25, PostgreSQL ts_rank_cd; a hit in the title counts more).

SQLite: the FTS5 table `document_fts` (tokenizer unicode61, diacritics removed) and `document_fts_key`, which maps a
document to its FTS row, so an update finds the row by key instead of reading the whole table.

PostgreSQL: the column `document.search_vector` (not in the ORM model: SQLite has no such type) with a GIN index,
written by `index` with the text search configuration `docs_search`: `simple` (no stemming – documents come in seven
languages and Docs stores no language per document; the same as SQLite) plus the `unaccent` dictionary when the
extension could be created (schema step 5; PostgreSQL ships it in contrib). Without it, accents are still removed
before indexing (`fold`), only letters that do not decompose (ß, æ, ø, ł …) then stay as they are. Words are split
before PostgreSQL sees them, so its parser does not keep "12.03.2025" or "RE-2025-001" as one token (SQLite does not
either). A tsvector holds at most 1 MB of distinct words (lexemes): of a document's body at most MAX_PG_BODY characters
are read, and of those words only as many as fit into PG_LEXEME_BYTES (`pg_body`; a long Chinese or Japanese text has no
spaces, so each run between punctuation is one word of three bytes per character). Should PostgreSQL still refuse a
document's vector, that document alone gets the vector of its title (else an empty one) and a warning in the log – the
others of the chunk are indexed, an upload or a change never fails over it, and the backfill does not pick it again.
Documents written before step 5 are indexed in the background in chunks (`backfill`, a job every minute; it writes
only rows that still have no vector, so an edit made meanwhile is never overwritten) – until then the search does not
find them yet.

Snippets come plain (no markers): the app marks the hits itself, in snippets and in the document text alike.
"""
import re
import unicodedata
from contextvars import ContextVar

from sqlalchemy import ColumnClause, Engine, bindparam, func, literal_column, text

from .config import settings

MAX_PG_BODY = 400_000
PG_LEXEME_BYTES = 600_000  # distinct words of one body; PostgreSQL allows 1,048,575 bytes (margin for unaccent and case)
PG_MAX_WORD = 2047  # bytes; PostgreSQL leaves longer words out of a tsvector anyway
RANK_AMONG = 2000  # PostgreSQL ranks among the newest this many hits (see ranked)
SNIPPET_WORDS = 16
CONFIG = "docs_search"
_SPLIT = re.compile(r"[\W_]+")
_MARKS = re.compile("[\u0300-\u036f]+")


def ensure_index(engine: Engine) -> None:
    if engine.dialect.name == "sqlite":
        with engine.begin() as c:
            create_sqlite(c)
        return
    from sqlalchemy import inspect
    if "search_vector" not in {c["name"] for c in inspect(engine).get_columns("document")}:
        with engine.begin() as c:  # the table came after step 5 ran (a database made in parts): the same, idempotent
            migrate_step(c)


def create_sqlite(conn) -> None:
    conn.execute(text("CREATE VIRTUAL TABLE IF NOT EXISTS document_fts USING fts5(document_id UNINDEXED, title, body, "
                      "tokenize='unicode61 remove_diacritics 2')"))
    conn.execute(text("CREATE TABLE IF NOT EXISTS document_fts_key (k INTEGER PRIMARY KEY, document_id VARCHAR(36) NOT NULL UNIQUE)"))


# While a batch runs (batch.py): the documents to index, done once per chunk by `flush`.
DEFER: ContextVar[dict | None] = ContextVar("docs_search_defer", default=None)


def _body(doc, custom: str = "") -> str:
    from .searchterms import compound_words
    tags = " ".join(t.name for t in doc.tags)
    return " ".join(filter(None, [doc.text, doc.note, doc.correspondent.name if doc.correspondent else None,
                                  tags, " ".join(str(v) for v in (doc.fields or {}).values()), custom,
                                  compound_words(doc.title, doc.text, doc.note, tags)]))  # Stromrechnung: also strom, rechnung


def custom_words(session, ids: list[str]) -> dict[str, str]:
    """The values of the typed custom fields (fields.py) of these documents as words, one query for many: text, choice
    and web address as they are, numbers and amounts (with their currency) and dates as written in Docs; yes/no and
    links to other documents are not words. Only fields of the document's own space count (as in document.get)."""
    from decimal import Decimal
    from sqlalchemy import select
    from . import models as m
    from .fields import FieldDef, FieldValue
    out: dict[str, list[str]] = {}
    for start in range(0, len(ids), 500):
        rows = session.execute(select(FieldValue.document_id, FieldDef.type, FieldValue.v_text, FieldValue.v_num, FieldValue.v_date,
                                      FieldValue.currency)
                               .join(FieldDef, FieldDef.id == FieldValue.field_id).join(m.Document, m.Document.id == FieldValue.document_id)
                               .where(FieldValue.document_id.in_(ids[start:start + 500]), FieldDef.space_id == m.Document.space_id)).all()
        for doc_id, kind, v_text, v_num, v_date, currency in rows:
            if kind in ("text", "select", "url") and v_text:
                word = v_text
            elif kind in ("number", "money") and v_num is not None:
                n = Decimal(str(v_num))
                word = f"{n:.2f} {currency or ''}".strip() if kind == "money" else format(n.normalize(), "f")
            elif kind == "date" and v_date is not None:
                word = v_date.isoformat()
            else:
                continue
            out.setdefault(doc_id, []).append(word)
    return {k: " ".join(v) for k, v in out.items()}


def fold(s: str) -> str:
    """Words for PostgreSQL: every run of non-letters and non-digits becomes one space, accents are removed (the
    combining diacritics of Latin, Greek and Cyrillic letters, as SQLite's remove_diacritics; the marks of other
    scripts, such as the Japanese dakuten, stay)."""
    s = unicodedata.normalize("NFC", _MARKS.sub("", unicodedata.normalize("NFKD", s or "")))
    return _SPLIT.sub(" ", s).strip()


def pg_body(body: str) -> str:
    """The body as PostgreSQL indexes it: folded (`fold`), at most MAX_PG_BODY characters read, and cut after the word
    whose distinct words would pass PG_LEXEME_BYTES (UTF-8, lower case) – the tsvector limit is on distinct words,
    not on characters."""
    folded = fold((body or "")[:MAX_PG_BODY])
    if len(folded.encode("utf-8")) <= PG_LEXEME_BYTES:
        return folded
    seen: set[str] = set()
    used, out = 0, []
    for w in folded.split(" "):
        size = len(w.encode("utf-8"))
        if not w or size > PG_MAX_WORD:
            continue
        key = w.lower()
        if key not in seen:
            size = len(key.encode("utf-8"))
            if used + size > PG_LEXEME_BYTES:
                break
            seen.add(key)
            used += size
        out.append(w)
    return " ".join(out)


# Documents PostgreSQL refused to index even with their title alone (this process): the backfill skips them.
_FAILED: set[str] = set()


def _sqlite(session_or_conn) -> bool:
    bind = session_or_conn.get_bind() if hasattr(session_or_conn, "get_bind") else session_or_conn
    return bind.dialect.name == "sqlite"


_PG_SET = (f"setweight(to_tsvector('{CONFIG}', :t), 'A') || setweight(to_tsvector('{CONFIG}', :b), 'D')")


def index_rows(conn, rows: list[tuple[str, str, str]], only_missing: bool = False) -> None:
    """Write the full-text entries of these documents: (id, title, body). `only_missing` (the backfill): only documents
    that still have no entry, so a newer entry written meanwhile stays."""
    if not rows:
        return
    if _sqlite(conn):
        if only_missing:
            have = set(conn.execute(text("SELECT document_id FROM document_fts_key WHERE document_id IN :ids")
                                    .bindparams(bindparam("ids", expanding=True)), {"ids": [r[0] for r in rows]}).scalars())
            rows = [r for r in rows if r[0] not in have]
            if not rows:
                return
        ids = [r[0] for r in rows]
        conn.execute(text("INSERT OR IGNORE INTO document_fts_key(document_id) VALUES (:id)"), [{"id": i} for i in ids])
        keys = dict(conn.execute(text("SELECT document_id, k FROM document_fts_key WHERE document_id IN :ids")
                                 .bindparams(bindparam("ids", expanding=True)), {"ids": ids}).all())
        conn.execute(text("DELETE FROM document_fts WHERE rowid IN :ks").bindparams(bindparam("ks", expanding=True)),
                     {"ks": list(keys.values())})
        conn.execute(text("INSERT INTO document_fts(rowid, document_id, title, body) VALUES (:k, :id, :t, :b)"),
                     [{"k": keys[i], "id": i, "t": t, "b": b} for i, t, b in rows])
        return
    from sqlalchemy.exc import DBAPIError
    guard = " AND d.search_vector IS NULL" if only_missing else ""
    try:  # one statement for the whole chunk (the backfill writes 500 at a time; one round trip instead of 500)
        with conn.begin_nested():
            conn.execute(text(f"UPDATE document AS d SET search_vector = {_PG_SET.replace(':t', 'v.t').replace(':b', 'v.b')} "
                              "FROM unnest(CAST(:ids AS text[]), CAST(:ts AS text[]), CAST(:bs AS text[])) AS v(id, t, b) "
                              f"WHERE d.id = v.id{guard}"),
                         {"ids": [r[0] for r in rows], "ts": [fold(r[1]) for r in rows], "bs": [pg_body(r[2]) for r in rows]})
        return
    except DBAPIError:
        if len(rows) > 1:  # one document refused: the others are indexed one by one
            for r in rows:
                index_rows(conn, [r], only_missing)
            return
    import logging
    doc_id, title = rows[0][0], fold(rows[0][1])
    where = f"WHERE id = :id{guard.replace('d.', '')}"
    for vector, params in ((f"setweight(to_tsvector('{CONFIG}', :t), 'A')", {"id": doc_id, "t": title}), ("''::tsvector", {"id": doc_id})):
        try:
            with conn.begin_nested():
                conn.execute(text(f"UPDATE document SET search_vector = {vector} {where}"), params)
            logging.getLogger("docs.search").warning("full text: document %s indexed by its title only (PostgreSQL refused its text)", doc_id)
            return
        except DBAPIError:
            continue
    _FAILED.add(doc_id)
    logging.getLogger("docs.search").warning("full text: document %s could not be indexed", doc_id)


def index(session, doc) -> None:
    later = DEFER.get()
    if later is not None:
        later[doc.id] = doc
        return
    session.flush()  # the document's row exists before its entry is written (PostgreSQL: the same row)
    index_rows(session, [(doc.id, doc.title or "", _body(doc, custom_words(session, [doc.id]).get(doc.id, "")))])
    from . import refs
    refs.dirty(session, [doc.id])  # its numbers and citations are looked at again (reference links)


def flush(session) -> None:
    """Index the documents a batch collected (DEFER) in one go."""
    later = DEFER.get()
    if not later:
        return
    docs = list(later.values())
    later.clear()
    session.flush()
    custom = custom_words(session, [d.id for d in docs])
    index_rows(session, [(d.id, d.title or "", _body(d, custom.get(d.id, ""))) for d in docs])
    from . import refs
    refs.dirty(session, [d.id for d in docs])


def reindex(session, ids: list[str], chunk: int = 500) -> None:
    """Write the entries of these documents again from what is stored now (a restore: the document rows, their tags
    and custom field values come from the set's tables after the documents were first indexed)."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from . import models as m
    for start in range(0, len(ids), chunk):
        part = ids[start:start + chunk]
        docs = session.scalars(select(m.Document).options(selectinload(m.Document.tags)).where(m.Document.id.in_(part))).all()
        custom = custom_words(session, part)
        index_rows(session, [(d.id, d.title or "", _body(d, custom.get(d.id, ""))) for d in docs])


def forget(session, ids: list[str]) -> None:
    """Remove the entries of documents removed for good (SQLite; on PostgreSQL they go with the row)."""
    if not ids or not _sqlite(session):
        return
    session.execute(text("DELETE FROM document_fts WHERE rowid IN (SELECT k FROM document_fts_key WHERE document_id IN :ids)")
                    .bindparams(bindparam("ids", expanding=True)), {"ids": ids})
    session.execute(text("DELETE FROM document_fts_key WHERE document_id IN :ids").bindparams(bindparam("ids", expanding=True)), {"ids": ids})


def backfill(session, chunk: int = 500) -> int:
    """Index up to `chunk` documents that have no entry yet (PostgreSQL after schema step 5, or documents written
    without one); each call is its own transaction. Returns how many it indexed (0: done)."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    from . import models as m
    if _sqlite(session):
        missing = select(m.Document.id).where(text("document.id NOT IN (SELECT document_id FROM document_fts_key)"))
    else:
        missing = select(m.Document.id).where(text("document.search_vector IS NULL"))
    if _FAILED:
        missing = missing.where(m.Document.id.not_in(sorted(_FAILED)[:5000]))
    ids = list(session.scalars(missing.limit(chunk)))
    if not ids:
        return 0
    docs = session.scalars(select(m.Document).options(selectinload(m.Document.tags)).where(m.Document.id.in_(ids))).all()
    custom = custom_words(session, ids)
    index_rows(session, [(d.id, d.title or "", _body(d, custom.get(d.id, ""))) for d in docs], only_missing=True)
    session.commit()
    return len(docs)


BODY_VERSION = 2  # 2: the parts of compounds are words of their own (searchterms.compound_words)


def body_update(session, chunk: int = 500) -> int:
    """Write the entries of documents indexed before the body last changed (BODY_VERSION), oldest id first, one chunk
    per call; the progress is the setting `search_body` ({"version", "after"}). Returns how many it wrote (0: done)."""
    from sqlalchemy import select
    from . import models as m
    row = session.get(m.Setting, "search_body")
    state = dict(row.value or {}) if row is not None else {}
    if state.get("version") == BODY_VERSION and state.get("done"):
        return 0
    if state.get("version") != BODY_VERSION:
        state = {"version": BODY_VERSION, "after": ""}
    ids = list(session.scalars(select(m.Document.id).where(m.Document.id > state.get("after", "")).order_by(m.Document.id).limit(chunk)))
    if ids:
        reindex(session, ids, chunk)
        state["after"] = ids[-1]
    else:
        state["done"] = True
    if row is None:
        session.add(m.Setting(key="search_body", value=state))
    else:
        row.value = state
    session.commit()
    return len(ids)


def backfill_for(seconds: float) -> int:
    """Index documents without an entry for at most about `seconds` (start-up and the job in main.py); with time left,
    documents indexed before the body last changed (body_update)."""
    import logging
    import time
    from . import db
    end, done = time.monotonic() + seconds, 0
    with db.SessionLocal() as session:
        while time.monotonic() < end:
            try:
                n = backfill(session)
            except Exception:  # never stops the start or the job: the next run tries again
                session.rollback()
                logging.getLogger("docs.search").exception("full text: indexing documents without an entry failed")
                break
            done += n
            if not n:
                break
        while time.monotonic() < end:
            try:
                n = body_update(session)
            except Exception:  # noqa: BLE001 – the next run tries again
                session.rollback()
                logging.getLogger("docs.search").exception("full text: updating older entries failed")
                break
            if not n:
                break
    if done:
        logging.getLogger("docs.search").info("full text: %d documents indexed", done)
    return done


# --- queries --------------------------------------------------------------------------------------------------------

def parse(q: str, any_word: bool = False) -> list[tuple[list[str], bool]]:
    """The query as groups of words: [(words, prefix)]. A group of several words is a phrase (in quotes, or a word
    with punctuation such as 12.03.2025). Only the last group is a prefix (with `any_word`: every one, or-ed)."""
    groups: list[tuple[list[str], bool]] = []
    parts = re.split(r'("[^"]*")', q or "")
    for part in parts:
        if part.startswith('"') and part.endswith('"') and len(part) >= 2:
            words = fold(part[1:-1]).lower().split()
            if words:
                groups.append((words, False))
            continue
        for w in part.replace('"', " ").split():
            if w == "OR":
                continue
            words = fold(w).lower().split()
            if words:
                groups.append((words, any_word))
    if groups and not any_word and not (q or "").rstrip().endswith('"'):
        groups[-1] = (groups[-1][0], True)
    return groups


def groups_of(q: str, any_word: bool = False, expand: bool = False, extra: dict[str, list[str]] | None = None) -> list:
    """The query as groups that must all occur (with `any_word`: any): each group a list of alternatives, each
    alternative a list of terms (words of a phrase, prefix) that must all occur. Without `expand` every group has one
    alternative of one term (`parse`); with it a single typed word also matches its similar words
    (searchterms.variants; `extra`: more terms per folded word, from the language model)."""
    from .searchterms import variants
    raw: list[tuple[str | None, list[str], bool]] = []
    for part in re.split(r'("[^"]*")', q or ""):
        if part.startswith('"') and part.endswith('"') and len(part) >= 2:
            words = fold(part[1:-1]).lower().split()
            if words:
                raw.append((None, words, False))
            continue
        for w in part.replace('"', " ").split():
            if w == "OR":
                continue
            words = fold(w).lower().split()
            if words:
                raw.append((w, words, any_word))
    if raw and not any_word and not (q or "").rstrip().endswith('"'):
        raw[-1] = (raw[-1][0], raw[-1][1], True)
    out = []
    for typed, words, prefix in raw:
        if expand and typed is not None and len(words) == 1:
            out.append(variants(typed, prefix, (extra or {}).get(words[0])))
        else:
            out.append([[(words, prefix)]])
    return out


def _fts_query(groups, any_word: bool) -> str:
    def term(ws, prefix):
        return '"' + " ".join(ws) + '"' + ("*" if prefix else "")

    def alt(terms):
        return term(*terms[0]) if len(terms) == 1 else "(" + " AND ".join(term(*t) for t in terms) + ")"

    def group(alts):
        return alt(alts[0]) if len(alts) == 1 else "(" + " OR ".join(alt(a) for a in alts) + ")"
    return (" OR " if any_word else " AND ").join(group(g) for g in groups)


def _ts_query(groups, any_word: bool) -> str:
    def term(ws, prefix):
        toks = [f"'{w}'" for w in ws]
        if prefix:
            toks[-1] += ":*"
        return toks[0] if len(toks) == 1 else "(" + " <-> ".join(toks) + ")"

    def alt(terms):
        return term(*terms[0]) if len(terms) == 1 else "(" + " & ".join(term(*t) for t in terms) + ")"

    def group(alts):
        return alt(alts[0]) if len(alts) == 1 else "(" + " | ".join(alt(a) for a in alts) + ")"
    return (" | " if any_word else " & ").join(group(g) for g in groups)


def ranked(session, base, q: str, limit: int, any_word: bool = False, expand: bool = False,
           extra: dict[str, list[str]] | None = None) -> list[str]:
    """Ids of the documents of `base` (a select of m.Document with the list's filters and rights) that match `q`,
    best first, at most `limit`; `expand`: similar words too (groups_of)."""
    from sqlalchemy import select
    from . import models as m
    groups = groups_of(q, any_word, expand, extra)
    if not groups:
        return []
    ids = base.with_only_columns(m.Document.id)
    if _sqlite(session):
        # the hits with their rank first (a materialized CTE), then the list's filters: joined directly, SQLite's
        # planner looped over the hits once per document of a tag filter (20 s for a word plus a tag in 50,000)
        from sqlalchemy import column, table
        fts = table("document_fts", column("rowid"))
        key = table("document_fts_key", column("k"), column("document_id"))
        hits = (select(key.c.document_id.label("id"), func.bm25(literal_column("document_fts"), 0.0, 5.0, 1.0).label("r"))
                .select_from(fts.join(key, key.c.k == fts.c.rowid))
                .where(literal_column("document_fts").op("MATCH")(bindparam("fts_q", _fts_query(groups, any_word))))
                .cte("hits").prefix_with("MATERIALIZED"))
        stmt = ids.join(hits, hits.c.id == m.Document.id).order_by(hits.c.r, m.Document.id)
    else:
        # Two steps: the newest RANK_AMONG hits (found by the GIN index; the vectors are not read), then ts_rank_cd
        # among them. Ranking reads every vector it ranks, which took over a second for a common word in 200,000
        # documents; so with more hits than that the best come from the newest ones (load test, README › Performance).
        tsq = func.to_tsquery(literal_column(f"'{CONFIG}'::regconfig"), bindparam("ts_q", _ts_query(groups, any_word)))
        vec: ColumnClause = literal_column("document.search_vector")
        cand = (ids.add_columns(vec.label("sv")).where(vec.op("@@")(tsq)).order_by(m.Document.created_at.desc())
                .limit(max(RANK_AMONG, limit)).subquery())
        stmt = select(cand.c.id).order_by(func.ts_rank_cd(cand.c.sv, tsq, 1).desc(), cand.c.id)
    return list(session.scalars(stmt.limit(limit)))


def snippets(session, q: str, ids: list[str], any_word: bool = False, expand: bool = False,
             extra: dict[str, list[str]] | None = None) -> dict[str, str]:
    """A plain piece of text around the hits for each of these documents (the caller may read them)."""
    groups = groups_of(q, any_word, expand, extra)
    if not groups or not ids:
        return {}
    if any(len(g) > 1 for g in groups):  # similar words: FTS5 re-reads every prefix term per row (0.5 s for a page)
        return _snippets_of(session, groups, ids)
    if _sqlite(session):
        rows = session.execute(text(f"SELECT document_id, snippet(document_fts, 2, '', '', ' … ', {SNIPPET_WORDS}) FROM document_fts "
                                    "WHERE document_fts MATCH :q AND rowid IN (SELECT k FROM document_fts_key WHERE document_id IN :ids)")
                               .bindparams(bindparam("ids", expanding=True)), {"q": _fts_query(groups, any_word), "ids": ids}).all()
    else:
        opts = f'StartSel="", StopSel="", MaxWords={SNIPPET_WORDS}, MinWords={SNIPPET_WORDS // 2}, MaxFragments=1, FragmentDelimiter=" … "'
        rows = session.execute(text(f"SELECT id, ts_headline('{CONFIG}', left(coalesce(text, ''), 100000), to_tsquery('{CONFIG}', :q), :o) "
                                    "FROM document WHERE id IN :ids").bindparams(bindparam("ids", expanding=True)),
                               {"q": _ts_query(groups, any_word), "o": opts, "ids": ids}).all()
    return {r[0]: " ".join((r[1] or "").split()) for r in rows if r[1] and r[1].strip()}


_TOKEN = re.compile(r"[^\W_]+")


def _snippets_of(session, groups, ids: list[str]) -> dict[str, str]:
    """Snippets for a query with similar words, read here: around the first word of the text that one of the terms
    matches (a word, or a prefix), SNIPPET_WORDS words, plain."""
    from sqlalchemy import select
    from . import models as m
    from .searchterms import split_compound
    exact: set[str] = set()
    prefixes: set[str] = set()
    for g in groups:
        for alt in g:
            for ws, prefix in alt:
                exact.update(ws[:-1])
                (prefixes if prefix else exact).add(ws[-1])
    pre = tuple(sorted(prefixes))
    out: dict[str, str] = {}
    for doc_id, body in session.execute(select(m.Document.id, func.substr(m.Document.text, 1, 100_000)).where(m.Document.id.in_(ids))):
        tokens = list(_TOKEN.finditer(body or ""))

        def found(w: str) -> bool:
            return w in exact or w.startswith(pre)

        def inside(w: str) -> bool:  # a part of a compound (the full text holds the parts as words: compound_words)
            parts = split_compound(w) if len(w) >= 7 else None
            return bool(parts) and any(found(x) for x in parts or ())
        words: list[str] = []
        hit = None
        for i, t in enumerate(tokens if pre or exact else ()):  # stops at the first hit; folded words kept for the parts
            words.append(fold(t.group(0)).lower())
            if found(words[-1]):
                hit = i
                break
        if hit is None:
            hit = next((i for i, w in enumerate(words) if inside(w)), None)
        if hit is None:
            continue
        a, b = max(0, hit - SNIPPET_WORDS // 4), min(len(tokens), hit + SNIPPET_WORDS - SNIPPET_WORDS // 4)
        piece = " ".join(body[tokens[a].start():tokens[b - 1].end()].split())
        out[doc_id] = ("… " if a else "") + piece + (" …" if b < len(tokens) else "")
    return out


def matching_ids(session, q: str, limit: int = 500, any_word: bool = False, within=None, expand: bool = False) -> list[tuple[str, str]]:
    """[(document_id, snippet)] best first; `within`: a select of m.Document (filters, rights) – default: every
    document not in the trash."""
    from sqlalchemy import select
    from . import models as m
    base = within if within is not None else select(m.Document).where(m.Document.deleted_at.is_(None))
    ids = ranked(session, base, q, limit, any_word, expand)
    snips = snippets(session, q, ids, any_word, expand)
    return [(i, snips.get(i, "")) for i in ids]


# --- schema step 5 (db.py) ------------------------------------------------------------------------------------------

def migrate_step(conn) -> None:
    """SQLite: the key table, filled from the existing FTS rows (no re-indexing). PostgreSQL: the column, the
    unaccent extension when it can be created, the configuration `docs_search`, the GIN index and a small index of
    the documents still to index; the entries themselves are written afterwards in chunks (`backfill`)."""
    import logging
    from sqlalchemy import inspect
    if not inspect(conn).has_table("document"):
        return  # a database without documents yet (create_all makes the table, ensure_index and the next start the rest)
    if conn.dialect.name == "sqlite":
        create_sqlite(conn)
        conn.execute(text("INSERT OR IGNORE INTO document_fts_key(k, document_id) SELECT rowid, document_id FROM document_fts"))
        conn.execute(text("DELETE FROM document_fts WHERE rowid NOT IN (SELECT k FROM document_fts_key)"))  # duplicates of old
        gone = "SELECT k FROM document_fts_key WHERE document_id NOT IN (SELECT id FROM document)"
        conn.execute(text(f"DELETE FROM document_fts WHERE rowid IN ({gone})"))  # documents removed for good before step 5
        conn.execute(text(f"DELETE FROM document_fts_key WHERE k IN ({gone})"))
        return
    conn.execute(text("ALTER TABLE document ADD COLUMN IF NOT EXISTS search_vector tsvector"))
    unaccent = False
    try:
        with conn.begin_nested():
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))
        unaccent = True
    except Exception as exc:  # noqa: BLE001 – no right to create it, or contrib not installed: accents folded in Python
        logging.getLogger("docs.search").warning("PostgreSQL extension unaccent not available (%s); accents are removed by Docs, "
                                                 "ß, æ, ø and the like stay as they are", str(exc).splitlines()[0][:200])
    if not conn.execute(text("SELECT 1 FROM pg_ts_config WHERE cfgname = :n AND cfgnamespace = current_schema()::regnamespace"),
                        {"n": CONFIG}).first():
        conn.execute(text(f"CREATE TEXT SEARCH CONFIGURATION {CONFIG} (COPY = simple)"))
        if unaccent:
            conn.execute(text(f"ALTER TEXT SEARCH CONFIGURATION {CONFIG} ALTER MAPPING FOR word, numword, hword, hword_part, "
                              "numhword, hword_numpart WITH unaccent, simple"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_document_search ON document USING gin (search_vector)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_document_search_todo ON document (id) WHERE search_vector IS NULL"))


def unaccent_on(session) -> bool | None:
    """Whether PostgreSQL removes ß, æ, ø … too (the unaccent dictionary is part of `docs_search`); None on SQLite."""
    if _sqlite(session):
        return None
    return bool(session.execute(text("SELECT 1 FROM pg_ts_config_map mp JOIN pg_ts_config c ON c.oid = mp.mapcfg "
                                     "JOIN pg_ts_dict d ON d.oid = mp.mapdict WHERE c.cfgname = :n AND d.dictname = 'unaccent' LIMIT 1"),
                                {"n": CONFIG}).first())


__all__ = ["backfill", "ensure_index", "flush", "forget", "index", "index_rows", "matching_ids", "migrate_step", "parse", "ranked",
           "settings", "snippets"]
