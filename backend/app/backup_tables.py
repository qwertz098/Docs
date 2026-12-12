"""Every table with user data in the readable backup set (`data/<table>.json`), so the restore from the set is complete
without a database copy (PostgreSQL). Decided for the first release: the readable set must be complete.

Each file holds `{"table", "columns", "rows"}`; a row is a list of values in the order of `columns`: text, numbers,
booleans and JSON as they are, dates and times as ISO 8601, decimals as text, bytes as base64. Secrets stay as they are
stored: mailbox and source passwords, AI keys and the WebDAV password of the backup plan are encrypted with the
installation's key (`DOCS_SECRET_KEY` or `<data>/secret.key`, never in a set); a notification channel's `config`
(tokens, push subscriptions, webhook addresses) is encrypted with the same key here. Without that key a restore brings
back everything else; those secrets have to be entered again.

Left out on purpose (EXCLUDED): sign-in sessions and agent tokens, connected desktop apps (device tokens), failed
sign-in counters, sessions of the sign-in service, the schema version table (a restore makes its own), derived data
(stored files other than the originals – the originals are in `documents[].files`; text pieces with their embeddings,
rebuilt), and settings that are tokens or running state (EXCLUDED_SETTINGS)."""
import base64
import json
import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Date, DateTime, LargeBinary, Numeric, insert, select, text

log = logging.getLogger("docs.backup")

EXCLUDED = {
    "auth_session": "sign-in sessions and agent tokens: never restored as valid",
    "device": "connected desktop apps (device tokens): never restored as valid, the app is connected anew",
    "login_throttle": "failed sign-in counters",
    "proxy_seen": "sessions of the sign-in service in front",
    "schema_migration": "schema versions: the restoring installation keeps its own",
    "stored_file": "the originals are in documents[].files (bytes under files/); derived files are made again",
    "chunk": "text pieces with embeddings for the semantic search: made again from the text",
}
EXCLUDED_SETTINGS = {"intake_codes": "personal intake links (tokens)", "import_job": "state of a running import"}
EXCLUDED_SETTING_PREFIXES = {"calendar:": "calendar feed tokens"}
# tables the importer fills from documents[] first (document rows are completed from data/document.json afterwards)
WITH_DOCUMENTS = {"document", "document_tag"}
ENCRYPTED_JSON = {("notify_channel", "config")}


def _models() -> None:
    from . import auth, banking, contracts, devices, models, notify, reminders, reply, routing, sources, workflows  # noqa: F401  (register tables)


def tables():
    _models()
    from .db import Base
    return [t for t in Base.metadata.sorted_tables if t.name not in EXCLUDED]


def _fernet():
    from .mail import _fernet as f
    return f()


def _enc(value, col, table: str):
    if value is None:
        return None
    if (table, col.name) in ENCRYPTED_JSON:
        return {"encrypted": _fernet().encrypt(json.dumps(value).encode()).decode()}
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, bytes | bytearray | memoryview):
        return base64.b64encode(bytes(value)).decode()
    return value


def _dec(value, col, table: str):
    if value is None:
        return None
    if (table, col.name) in ENCRYPTED_JSON:
        try:
            return json.loads(_fernet().decrypt(str(value["encrypted"]).encode()))
        except Exception:  # noqa: BLE001  another installation key: the secret has to be entered again
            return {}
    if isinstance(col.type, DateTime):
        v = datetime.fromisoformat(value)
        return v if v.tzinfo or not col.type.timezone else v.replace(tzinfo=timezone.utc)
    if isinstance(col.type, Date):
        return date.fromisoformat(value)
    if isinstance(col.type, Numeric):
        return Decimal(str(value)) if col.type.asdecimal else value
    if isinstance(col.type, LargeBinary):
        return base64.b64decode(value)
    return value


def _keep_setting(key: str) -> bool:
    return key not in EXCLUDED_SETTINGS and not any(key.startswith(p) for p in EXCLUDED_SETTING_PREFIXES)


def dump(session, folder: Path) -> dict[str, int]:
    """Write data/<table>.json for every table; returns the row count per table."""
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    for t in tables():
        cols = list(t.columns)
        pk = [c for c in t.primary_key.columns]
        rows = []
        for r in session.execute(select(t).order_by(*pk)).all():
            values = dict(zip([c.name for c in cols], r))
            if t.name == "setting":
                if not _keep_setting(values["key"]):
                    continue
                if values["key"] == "inbox" and isinstance(values["value"], dict):  # secret mail-in addresses are tokens
                    values["value"] = {k: v for k, v in values["value"].items() if k != "secret"}
            rows.append([_enc(values[c.name], c, t.name) for c in cols])
        (folder / f"{t.name}.json").write_text(json.dumps({"table": t.name, "columns": [c.name for c in cols], "rows": rows},
                                                          ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        counts[t.name] = len(rows)
    return counts


def _read(folder: Path, table) -> list[dict]:
    p = folder / f"{table.name}.json"
    if not p.is_file():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    known = {c.name: c for c in table.columns}
    out = []
    for r in data.get("rows") or []:
        out.append({name: _dec(v, known[name], table.name) for name, v in zip(data["columns"], r) if name in known})
    return out


def _pk(table, row: dict) -> tuple:
    return tuple(row.get(c.name) for c in table.primary_key.columns)


def _existing(session, table) -> set[tuple]:
    pk = list(table.primary_key.columns)
    return {tuple(r) for r in session.execute(select(*pk)).all()}


def _self_ref_order(table, rows: list[dict]) -> list[dict]:
    """Rows of a table that points to itself (tag.parent_id): parents first."""
    refs = [fk for fk in table.foreign_keys if fk.column.table is table]
    if not refs:
        return rows
    col, target = refs[0].parent.name, refs[0].column.name
    done: set = set()
    out, rest = [], list(rows)
    while rest:
        ready = [r for r in rest if r.get(col) is None or r.get(col) in done or not any(x.get(target) == r.get(col) for x in rows)]
        if not ready:
            ready = rest
        for r in ready:
            out.append(r)
            done.add(r.get(target))
        rest = [r for r in rest if r not in ready]
    return out


def _insert_missing(session, table, rows: list[dict]) -> list[tuple]:
    """Insert the rows whose key is not there yet; a row that clashes with another unique value is skipped. Returns
    the keys inserted."""
    have = _existing(session, table)
    n = []
    for row in _self_ref_order(table, rows):
        if _pk(table, row) in have:
            continue
        try:
            with session.begin_nested():
                session.execute(insert(table).values(**row))
            n.append(_pk(table, row))
        except Exception as exc:  # noqa: BLE001  e.g. a login or group name the installation already has
            log.warning("restore %s %s: skipped (%s)", table.name, _pk(table, row), str(exc).splitlines()[0][:200])
    return n


def fix_sequences(session) -> None:
    """PostgreSQL: counters of integer keys continue after the restored rows."""
    if session.get_bind().dialect.name != "postgresql":
        return
    for t in tables():
        pk = list(t.primary_key.columns)
        if len(pk) == 1 and pk[0].autoincrement in (True, "auto") and pk[0].type.python_type is int:
            seq = session.execute(text("SELECT pg_get_serial_sequence(:t, :c)"), {"t": t.name, "c": pk[0].name}).scalar()
            if seq:
                session.execute(text(f'SELECT setval(:s, COALESCE((SELECT MAX("{pk[0].name}") FROM "{t.name}"), 0) + 1, false)'), {"s": seq})


def restore_before(session, folder: Path) -> list[str]:
    """Before the documents: every table that does not hang on a document (people with their password hashes,
    spaces, groups, tags, names, accounts, contracts, workflows, settings …). Rows that are there already stay as they
    are; the audit log only into an installation without one (its hash chain). Returns the settings restored now
    (the import of the documents touches some of them; restore_after puts them back as they were in the set)."""
    now = datetime.now(timezone.utc)
    settings_now: list[str] = []
    for t in tables():
        if t.name in WITH_DOCUMENTS or _needs_document(t):
            continue
        rows = _read(folder, t)
        if t.name == "app_user":
            rows = [{**r, "sessions_valid_since": now} for r in rows]  # no session of before the restore counts
        if t.name == "audit_log" and session.execute(select(t.c.id).limit(1)).first() is not None:
            continue
        done = _insert_missing(session, t, rows)
        if t.name == "setting":
            settings_now = [k[0] for k in done]
    session.flush()
    fix_sequences(session)
    session.commit()
    return settings_now


def _needs_document(t) -> bool:
    return any(fk.column.table.name in ("document", "stored_file") for fk in t.foreign_keys)


def restore_after(session, folder: Path, new_docs: set[str], settings_now: list[str] | None = None) -> None:
    """After the documents: the documents restored now get every stored value back (suggestions, paper place …, the
    tags' sources); the tables that hang on documents are filled; settings restored now are set as in the set."""
    _models()
    from .db import Base
    by = {t.name: t for t in Base.metadata.sorted_tables}
    st = by["setting"]
    for row in _read(folder, st):
        if row["key"] in (settings_now or []):
            session.execute(st.update().where(st.c.key == row["key"]).values(value=row["value"], active=row.get("active", True)))
    doc = by["document"]
    exists = {name: _existing(session, by[name]) for name in ("space", "correspondent", "doc_type")}
    for row in _read(folder, doc):
        if row["id"] not in new_docs:
            continue
        values = {k: v for k, v in row.items() if k != "id"}
        for col, ref in (("space_id", "space"), ("correspondent_id", "correspondent"), ("doc_type_id", "doc_type")):
            if values.get(col) is not None and (values[col],) not in exists[ref]:
                values.pop(col)
        session.execute(doc.update().where(doc.c.id == row["id"]).values(**values))
    dt = by["document_tag"]
    have = _existing(session, dt)
    for row in _read(folder, dt):
        if row["document_id"] not in new_docs:
            continue
        if _pk(dt, row) in have:
            session.execute(dt.update().where(dt.c.document_id == row["document_id"], dt.c.tag_id == row["tag_id"]).values(source=row.get("source")))
        else:
            _insert_missing(session, dt, [row])
    for t in tables():
        if t.name not in WITH_DOCUMENTS and _needs_document(t):
            _insert_missing(session, t, _read(folder, t))
    session.flush()
    fix_sequences(session)
    session.commit()


def quarantine_files(session, root: Path) -> list[dict]:
    """Held files of the quarantine go into the set as quarantine/<id>.bin (no extension: nothing opens them by
    accident); returns problems."""
    from . import models as m
    from . import storage
    out = []
    for q in session.scalars(select(m.Quarantine).where(m.Quarantine.status == "held")):
        try:
            data = storage.get(q.storage_key)
        except (OSError, ValueError):
            data = None
        if data is None:
            out.append({"quarantine": q.id, "problem": "missing"})
            continue
        (root / "quarantine").mkdir(exist_ok=True)
        (root / "quarantine" / f"{q.id}.bin").write_bytes(data)
    return out


def restore_quarantine_files(root: Path) -> None:
    from . import storage
    folder = root / "data"
    q = next((t for t in tables() if t.name == "quarantine"), None)
    if q is None:
        return
    for row in _read(folder, q):
        src = root / "quarantine" / f"{row['id']}.bin"
        if src.is_file():
            dest = storage._path(row["storage_key"])
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(src.read_bytes())
