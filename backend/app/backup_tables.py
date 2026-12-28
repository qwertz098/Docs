"""Every table with user data in the readable backup set (`data/<table>.json`), so the restore from the set is complete
without a database copy (PostgreSQL). Decided for the first release: the readable set must be complete.

Each file holds `{"table", "columns", "rows"}`; a row is a list of values in the order of `columns`: text, numbers,
booleans and JSON as they are, dates and times as ISO 8601, decimals as text, bytes as base64. Secrets stay as they are
stored: mailbox and source passwords, AI keys, the WebDAV password of the backup plan and remembered passwords of
password-protected PDFs (`pdf_password.secret_enc`) and the OpenTodo token and webhook secret (`todo_connection`) are encrypted with the installation's key (`DOCS_SECRET_KEY` or
`<data>/secret.key`, never in a set); a notification channel's `config` (tokens, push subscriptions, webhook addresses)
is encrypted with the same key here. Without that key a restore brings back everything else; those secrets have to be
entered again (the unlocked copies of PDFs opened before come back, so they need no password).

Left out on purpose (EXCLUDED): sign-in sessions and agent tokens, connected desktop apps (device tokens), failed
sign-in counters, sessions of the sign-in service, the schema version table (a restore makes its own), derived data
(stored files other than the originals – the originals and the unlocked copies of password-protected PDFs are in
`documents[].files`; text pieces with their embeddings, rebuilt; text signatures for possible duplicates and page
fingerprints for incomplete scans, rebuilt), and settings that are tokens or running state (EXCLUDED_SETTINGS)."""
import base64
import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Date, DateTime, LargeBinary, Numeric, insert, select, text

from .i18n import Msg

log = logging.getLogger("docs.backup")

EXCLUDED = {
    "auth_session": "sign-in sessions and agent tokens: never restored as valid",
    "device": "connected desktop apps (device tokens): never restored as valid, the app is connected anew",
    "login_throttle": "failed sign-in counters",
    "proxy_seen": "sessions of the sign-in service in front",
    "schema_migration": "schema versions: the restoring installation keeps its own",
    "stored_file": "the originals, unlocked PDF copies and rendered PDFs of web pages and Office files are in documents[].files (bytes under "
                   "files/); other derived files are made again",
    "chunk": "text pieces with embeddings for the semantic search: made again from the text",
    "doc_signature": "text signatures for possible duplicates: made again from the text (duplicates.backfill)",
    "doc_band": "bands of those signatures: made again with them",
    "page_print": "page fingerprints for incomplete scans: made again from the text and the page state (incomplete.backfill)",
    "page_band": "bands of those fingerprints: made again with them",
    "doc_number": "the documents' own numbers for reference links: made again from the documents (refs.backfill)",
    "ref_scan": "which documents were looked at for reference links: all are looked at again after a restore",
}
EXCLUDED_SETTINGS = {"intake_codes": "personal intake links (tokens)", "import_job": "state of a running import",
                     "versions": "the versions this installation ran (updates.py): the restoring installation keeps its own",
                     "last_update": "this installation's last database update (updates.py)",
                     "deadline_job": "state of a running search for deadlines (deadlines.py)",
                     "search_body": "progress of writing older full-text entries anew (search.body_update)"}
EXCLUDED_SETTING_PREFIXES = {"calendar:": "calendar feed tokens", "dav:": "WebDAV app passwords, folders and recent uploads (tokens, running state)", "whats_new:": "who saw \"What's new\" of this installation (updates.py)"}
# tables the importer fills from documents[] first (document rows are completed from data/document.json afterwards)
WITH_DOCUMENTS = {"document", "document_tag"}
LEFT_OUT = {("quarantine", "sealed")}  # how a file lay in the storage here (fileencryption.py)
ENCRYPTED_JSON = {("notify_channel", "config")}


def _models() -> None:
    from . import ai_hints, auth, batch, deadlines, devices, duplicates, fields, incomplete, models, notify, objects, oidc, reminders, reply, routing, sources, todos, workflows, refs  # noqa: F401  (register tables)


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
    from . import models as m
    # documents merged into another one (their files are its originals) are no documents of their own in a set
    absorbed = set(session.scalars(select(m.Document.id).where(m.Document.absorbed_into.is_not(None))))
    for t in tables():
        cols = [c for c in t.columns if (t.name, c.name) not in LEFT_OUT]
        pk = [c for c in t.primary_key.columns]
        on_doc = [c.name for c in cols if any(fk.column.table.name == "document" and fk.column.name == "id" for fk in c.foreign_keys)]
        if t.name == "document":
            on_doc = ["id"]
        rows = []
        for r in session.execute(select(*cols).order_by(*pk)).all():
            values = dict(zip([c.name for c in cols], r))
            if absorbed and any(values[c] in absorbed for c in on_doc):
                continue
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


# Rows the restoring installation may already have under another id – made on its first start (built-in tags, document
# types, object kinds, views and workflow templates, the first administrator with a personal space) or made again by a
# person – are matched by these columns (fifth review, 1). The row there is kept and every reference to the set's id is
# rewritten to it; without this the set's row clashed on its unique value and everything hanging on it (objects with
# all their costs, spaces) was skipped. `space`: a personal space by its owner, the shared inbox by its kind.
NATURAL_KEYS: dict[str, tuple[str, ...]] = {
    "app_user": ("login",), "access_group": ("name",), "correspondent": ("name",), "doc_type": ("code",),
    "object_kind": ("code",), "tag": ("name", "kind", "parent_id"), "saved_view": ("builtin",), "workflow": ("name",),
    "asn_range": ("builtin",), "field_def": ("space_id", "name")}
# Into an installation without documents (a new one, started once) the set's values replace what its first start made;
# into one in use, rows already there stay as they are. People and spaces always stay (passwords are never overwritten).
TAKE_WHEN_FRESH = {"tag", "doc_type", "saved_view", "workflow", "asn_range"}
# Columns that hold the id of a person or space without a foreign key.
SOFT_REFS = {("saved_view", "owner_id"): "app_user", ("quarantine", "space_id"): "space", ("proposal", "user_id"): "app_user",
             ("proposal", "space_id"): "space", ("mailbox", "space_id"): "space", ("source", "space_id"): "space",
             ("workflow", "space_id"): "space", ("workflow", "created_by"): "app_user", ("reminder", "created_by"): "app_user"}
_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


@dataclass
class RestoreState:
    """What a restore from data/ found: ids of the set matched to rows here, rows it could not restore (with the
    reason), notes for the person, and the settings restored now."""
    ids: dict[str, dict] = field(default_factory=dict)  # table → {id in the set: id here}
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    settings_now: list[str] = field(default_factory=list)
    fresh: bool = False

    def flat(self) -> dict:
        return {old: new for m in self.ids.values() for old, new in m.items() if old != new}


def _natural(table, row: dict) -> tuple | None:
    if table.name == "space":
        if row.get("kind") == "personal" and row.get("owner_id"):
            return ("personal", row["owner_id"])
        return ("inbox",) if row.get("kind") == "inbox" else None
    if table.name == "workflow":
        from .workflows import TEMPLATE
        return (row.get("name"),) if row.get("name") in {w["name"] for w in TEMPLATE} else None
    cols = NATURAL_KEYS.get(table.name)
    if not cols or row.get(cols[0]) is None:
        return None
    return tuple(row.get(c) for c in cols)


def _natural_index(session, table) -> dict[tuple, object]:
    if (table.name not in NATURAL_KEYS and table.name != "space") or len(table.primary_key.columns) != 1:
        return {}
    pk = list(table.primary_key.columns)[0].name
    out: dict[tuple, object] = {}
    for r in session.execute(select(table)).mappings():
        key = _natural(table, dict(r))
        if key is not None:
            out.setdefault(key, r[pk])
    return out


def swap_ids(value, flat: dict):
    """A JSON value or setting key with the set's ids replaced by the ids here (`learned:<space>`, `{"<person>": …}`)."""
    if not flat:
        return value
    if isinstance(value, str):
        return _ID.sub(lambda h: flat.get(h.group(0), h.group(0)), value) if _ID.search(value) else value
    if isinstance(value, list):
        return [swap_ids(v, flat) for v in value]
    if isinstance(value, dict):
        return {swap_ids(k, flat): swap_ids(v, flat) for k, v in value.items()}
    return value


def translate(table, row: dict, state: RestoreState) -> dict:
    """The row with its references (foreign keys, ids kept without one, ids inside JSON) pointing to the rows here."""
    if not state.ids:
        return row
    out = dict(row)
    flat = None
    for c in table.columns:
        v = out.get(c.name)
        if v is None:
            continue
        fk = next(iter(c.foreign_keys), None)
        ref = fk.column.table.name if fk is not None else SOFT_REFS.get((table.name, c.name))
        if ref is not None:
            out[c.name] = state.ids.get(ref, {}).get(v, v)
        elif c.type.__class__.__name__ == "JSON" or (table.name == "setting" and c.name == "key"):
            flat = state.flat() if flat is None else flat
            out[c.name] = swap_ids(v, flat)
    return out


def _take(session, table, here, row: dict, state: RestoreState) -> None:
    """A row of the set matched to one here: object kinds get the set's cost categories they lack (costs name them);
    in a new installation the set's values replace what its first start made."""
    pk = list(table.primary_key.columns)[0]
    if table.name == "object_kind":
        cur = session.execute(select(table.c.categories).where(pk == here)).scalar() or []
        keys = {c.get("key") for c in cur}
        extra = [c for c in row.get("categories") or [] if c.get("key") not in keys]
        if extra:
            session.execute(table.update().where(pk == here).values(categories=[*cur, *extra]))
    elif state.fresh and table.name in TAKE_WHEN_FRESH:
        keep = {pk.name, *NATURAL_KEYS.get(table.name, ())}
        session.execute(table.update().where(pk == here).values(**{k: v for k, v in row.items() if k not in keep}))


def _insert_missing(session, table, rows: list[dict], state: RestoreState | None = None) -> list[tuple]:
    """Insert the rows whose key is not there yet; a row matched by its natural key (NATURAL_KEYS) is mapped to the
    row here; a row that still clashes or misses what it points to is not restored and named in `state.problems`.
    Returns the keys inserted."""
    state = state if state is not None else RestoreState()
    have = _existing(session, table)
    known = _natural_index(session, table)
    single = list(table.primary_key.columns)[0].name if len(table.primary_key.columns) == 1 else None
    n = []
    for raw in _self_ref_order(table, rows):
        row = translate(table, raw, state)
        if _pk(table, row) in have:
            continue
        key = _natural(table, row)
        if single and key is not None and key in known:
            state.ids.setdefault(table.name, {})[raw[single]] = known[key]
            _take(session, table, known[key], row, state)
            continue
        try:
            with session.begin_nested():
                session.execute(insert(table).values(**row))
            n.append(_pk(table, row))
            if single and key is not None:
                known[key] = row[single]
        except Exception as exc:  # noqa: BLE001  e.g. what it points to was not restored either
            reason = str(exc).splitlines()[0][:200]
            log.warning("restore %s %s: skipped (%s)", table.name, _pk(table, row), reason)
            state.problems.append(Msg("row_not_restored", "{0} {1}: not restored ({2})", table.name,
                                      "/".join(str(k) for k in _pk(table, row)), reason))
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


def _order(tables_: list) -> list:
    """People and spaces first: other tables name them without a foreign key (SOFT_REFS, setting keys)."""
    return sorted(tables_, key=lambda t: t.name not in ("app_user", "space"))


def restore_before(session, folder: Path) -> RestoreState:
    """Before the documents: every table that does not hang on a document (people with their password hashes,
    spaces, groups, tags, names, objects, workflows, settings …). Rows that are there already stay as they
    are (matched by id or NATURAL_KEYS); the audit log only into an installation without one (its hash chain). Returns
    the state of the restore: matched ids, rows not restored, and the settings restored now (the import of the
    documents touches some of them; restore_after puts them back as they were in the set)."""
    from . import models as m
    now = datetime.now(timezone.utc)
    state = RestoreState(fresh=session.execute(select(m.Document.id).limit(1)).first() is None)
    for t in _order(tables()):
        if t.name in WITH_DOCUMENTS or _needs_document(t):
            continue
        rows = _read(folder, t)
        if t.name == "app_user":
            rows = [{**r, "sessions_valid_since": now} for r in rows]  # no session of before the restore counts
        if t.name == "audit_log" and session.execute(select(t.c.id).limit(1)).first() is not None:
            if rows:
                state.notes.append(Msg("audit_kept", "audit_log: the {0} entries of the set were not restored; this installation "
                                       "keeps its own log (hash chain). They stay readable in the set (data/audit_log.json).", len(rows)))
            continue
        done = _insert_missing(session, t, rows, state)
        if t.name == "setting":
            state.settings_now = [k[0] for k in done]
    session.flush()
    fix_sequences(session)
    session.commit()
    return state


def _needs_document(t) -> bool:
    return any(fk.column.table.name in ("document", "stored_file") for fk in t.foreign_keys)


def restore_after(session, folder: Path, new_docs: set[str], state: RestoreState | None = None) -> None:
    """After the documents: the documents restored now get every stored value back (suggestions, paper place …, the
    tags' sources); the tables that hang on documents are filled; settings restored now are set as in the set."""
    _models()
    from .db import Base
    state = state if state is not None else RestoreState()
    by = {t.name: t for t in Base.metadata.sorted_tables}
    st = by["setting"]
    for row in _read(folder, st):
        row = translate(st, row, state)
        if row["key"] in state.settings_now:
            session.execute(st.update().where(st.c.key == row["key"]).values(value=row["value"], active=row.get("active", True)))
    doc = by["document"]
    exists = {name: _existing(session, by[name]) for name in ("space", "correspondent", "doc_type")}
    for row in _read(folder, doc):
        if row["id"] not in new_docs:
            continue
        values = {k: v for k, v in translate(doc, row, state).items() if k != "id"}
        for col, ref in (("space_id", "space"), ("correspondent_id", "correspondent"), ("doc_type_id", "doc_type")):
            if values.get(col) is not None and (values[col],) not in exists[ref]:
                values.pop(col)
        session.execute(doc.update().where(doc.c.id == row["id"]).values(**values))
    dt = by["document_tag"]
    have = _existing(session, dt)
    for row in _read(folder, dt):
        if row["document_id"] not in new_docs:
            continue
        row = translate(dt, row, state)
        if _pk(dt, row) in have:
            session.execute(dt.update().where(dt.c.document_id == row["document_id"], dt.c.tag_id == row["tag_id"]).values(source=row.get("source")))
        else:
            _insert_missing(session, dt, [row], state)
    for t in tables():
        if t.name not in WITH_DOCUMENTS and _needs_document(t):
            _insert_missing(session, t, _read(folder, t), state)
    session.flush()
    from . import search
    search.reindex(session, sorted(new_docs))  # note, tags, custom field values came only now: their words too
    from .masterdata import settle_types
    settle_types(session)  # the set's own "Mahnung" type: the unused built-in "reminder" of the first start goes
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


def restore_quarantine_files(root: Path, put: Callable[[str, bytes], str | None]) -> dict[str, str | None]:
    """Put the held files back with `put` (key, bytes; returns the mark); returns how they lie now, by storage key (fileencryption.py)."""
    from . import storage
    folder = root / "data"
    marks: dict[str, str | None] = {}
    q = next((t for t in tables() if t.name == "quarantine"), None)
    if q is None:
        return marks
    for row in _read(folder, q):
        src = root / "quarantine" / f"{row['id']}.bin"
        if src.is_file() and not storage.exists(row["storage_key"]):
            marks[row["storage_key"]] = put(row["storage_key"], src.read_bytes())
    return marks
