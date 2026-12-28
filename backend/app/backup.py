"""Backup and restore. A backup set is readable without Docs:

    <set>/README.txt                   what this is
    <set>/SPEC.md                      exact format for developers and language models
    <set>/index.html                   offline page: search, filter by tag, space, year; links to the files
    <set>/index.csv                    one row per document
    <set>/docs.json                    all metadata (spaces, people without passwords, tags, documents, files)
    <set>/files/<space>/<year>/<date>_<title>.<ext>    originals bit for bit (camera images next to them)
    <set>/database/                    exact database copy (SQLite file) for a full restore
    <set>/removed/                     rows of tables an update removed (removed-contracts-accounts-<date>.json)
    <set>/opentodo/                    OpenTodo of this stack (profile opentodo): its own backup format (backup_opentodo.py)
    <set>/checksums.sha256             checksums, `sha256sum -c checksums.sha256`

Standalone: `python -m app.backup create|list|verify|restore`, or the API (administrators). In the Werkbank the suite's
`suite backup` (later Tresor) calls `create` and keeps the set with the others.
"""
import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path, PurePath

from sqlalchemy import select

from . import __version__, storage
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .i18n import Msg
from .importer import ImportJobOut

FORMAT = "docs-backup/1"
# Readable names of the fixed status tags in index.csv and index.html (docs.json keeps the codes).
STATUS_NAMES = {"todo": "To do", "done": "Done", "important": "Important", "paid": "Paid", "unpaid": "Unpaid", "tax": "Tax"}


def backup_dir() -> Path:
    import os
    return Path(os.environ.get("DOCS_BACKUP_DIR") or settings.data_dir / "backups")


def _name(text: str, limit: int = 80) -> str:
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", text or "").strip(" .") or "Dokument"
    return text[:limit]


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _kept_copy(f: m.StoredFile) -> bool:
    """The unlocked copy of a password-protected PDF (pdflock.py) and the PDF of a web page or an Office file (render.py):
    kept for good, so they are in the set next to their original."""
    from .filing import kept_copy
    return kept_copy(f)


def collect(session) -> dict:
    """Everything except passwords, keys and derived files (but the unlocked copies of password-protected PDFs and the
    PDFs of web pages and Office files)."""
    from . import auth, fields, filing, paper
    from .commands import Context
    reader = Context(session=session)
    users = [{"id": u.id, "name": u.name, "login": u.login, "is_admin": u.is_admin, "active": u.active, "email": u.email,
              "password_hash": u.password_hash, "must_change_password": bool(u.must_change_password)}
             for u in session.scalars(select(auth.User))]
    spaces = [{"id": x.id, "name": x.name, "kind": x.kind, "owner_id": x.owner_id} for x in session.scalars(select(auth.Space))]
    members = [{"space_id": x.space_id, "user_id": x.user_id, "access": x.access} for x in session.scalars(select(auth.Membership))]
    groups = [{"id": g.id, "name": g.name, "description": g.description, "sync": bool(g.sync),
               "members": sorted(session.scalars(select(auth.GroupMember.user_id).where(auth.GroupMember.group_id == g.id))),
               "spaces": [{"space_id": a.space_id, "access": a.access}
                          for a in session.scalars(select(auth.GroupAccess).where(auth.GroupAccess.group_id == g.id))]}
              for g in session.scalars(select(auth.Group).order_by(auth.Group.name))]
    tags = [{"id": t.id, "name": t.name, "kind": t.kind, "parent_id": t.parent_id, "group": t.group, "color": t.color, "match": t.match,
             "matching": t.matching}
            for t in session.scalars(select(m.Tag))]
    views = [{"id": v.id, "name": v.name, "query": v.query, "owner_id": v.owner_id} for v in session.scalars(select(m.View))]
    docs = []
    for d in session.scalars(select(m.Document).where(m.Document.absorbed_into.is_(None)).order_by(m.Document.created_at)):  # absorbed: their files are in the document that took them
        src = dict(session.execute(select(m.DocumentTag.tag_id, m.DocumentTag.source).where(m.DocumentTag.document_id == d.id)).all())
        docs.append({
            "id": d.id, "space_id": d.space_id, "title": d.title, "status": d.status, "doc_type": d.doc_type.code if d.doc_type else None,
            "correspondent": d.correspondent.name if d.correspondent else None, "doc_date": d.doc_date.isoformat() if d.doc_date else None,
            "amount": float(d.amount) if d.amount is not None else None, "currency": d.currency,
            "due_date": d.due_date.isoformat() if d.due_date else None, "asn": d.asn, "asn_label": paper.label_of(session, d), "fields": d.fields or {}, "note": d.note,
            "text": d.text, "text_source": d.text_source, "source": d.source, "created_by": d.created_by,
            "created_at": d.created_at.isoformat(), "deleted_at": d.deleted_at.isoformat() if d.deleted_at else None,
            "tags": [{"name": t.name, "group": t.group, "kind": t.kind, "source": src.get(t.id)} for t in d.tags],
            "custom_fields": [{"name": c.name, "type": c.type, "value": c.value} for c in fields.values_for(reader, [d]).get(d.id, [])],
            "files": [{"id": f.id, "role": f.role, "version": f.version, "filename": f.filename, "content_type": f.content_type,
                       "size_bytes": f.size_bytes, "sha256": f.sha256, "storage_key": f.storage_key, "created_at": f.created_at.isoformat(),
                       "created_by": f.created_by,
                       **({"derived": filing.copy_info(f)} if f.role == "derived" else {}),
                       **({"original_of": (f.check_detail or {}).get("original_of")} if f.role == "original" else {})}
                      for f in d.files if f.role in ("main", "source", "original") or _kept_copy(f)]})
    return {"format": FORMAT, "docs_version": __version__, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "users": users, "spaces": spaces, "memberships": members, "groups": groups, "tags": tags, "views": views, "documents": docs,
            "learned": learned_data(session)}


# Settings that belong to what Docs learned or was told about mail-in; never tokens (intake codes, calendar feeds,
# secret mail-in addresses) or sessions: those are not restored as valid.
LEARNED_SETTINGS = ("inbox", "shared_inbox", "personal_folders")


def learned_data(session) -> dict:
    """What Docs learned (Settings › Learned) and the mail-in lists, for docs.json."""
    from . import routing
    settings_rows = {}
    for row in session.scalars(select(m.Setting)):
        if row.key in LEARNED_SETTINGS or row.key.startswith("learned:"):
            value = dict(row.value or {})
            if row.key == "inbox":
                value.pop("secret", None)
            settings_rows[row.key] = value
    variants = [{"variant": v.variant, "space_id": v.space_id, "count": v.count}
                for v in session.scalars(select(routing.RecipientVariant).order_by(routing.RecipientVariant.id))]
    names = {"tag": {t.id: t.name for t in session.scalars(select(m.Tag))},
             "correspondent": {c.id: c.name for c in session.scalars(select(m.Correspondent))},
             "doc_type": {d.id: d.code for d in session.scalars(select(m.DocType))}}
    return {"settings": settings_rows, "recipient_variants": variants, "names": names}


def invalidate_secrets(session) -> None:
    """After a restore: no session, agent or device token, intake code, calendar feed or secret mail-in address of the
    old installation stays valid (each person signs in again and makes new links)."""
    from . import auth, devices
    now = datetime.now(timezone.utc)
    for model in (auth.AuthSession, auth.LoginThrottle, auth.ProxySeen, devices.Device):  # devices: connected anew
        for row in session.scalars(select(model)):
            session.delete(row)
    for u in session.scalars(select(auth.User)):
        u.sessions_valid_since = now
    for row in session.scalars(select(m.Setting)):
        if row.key == "intake_codes" or row.key.startswith("calendar:"):
            session.delete(row)
        elif row.key == "inbox" and (row.value or {}).get("secret"):
            row.value = {k: v for k, v in row.value.items() if k != "secret"}
    session.commit()


def create(session, target: Path | None = None, label: str = "", base_set: dict | None = None) -> Path:
    """A full set, or with `base_set` ({"name": set name, "files": {file id: backup path}}) a differential set: only files
    that are not in the base set are copied; the others are referenced as ../<base set>/files/... ."""
    session.commit()  # the database copy (another connection) and data/ (this session) show the same state
    data = collect(session)
    data["backup"] = {"kind": "differential", "base": base_set["name"]} if base_set else {"kind": "full"}
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    root = (target or backup_dir()) / (stamp + (f"_{_name(label, 40)}" if label else ""))
    files_dir = root / "files"
    files_dir.mkdir(parents=True)
    spaces = {x["id"]: x["name"] for x in data["spaces"]}
    used: set[str] = set()
    rows = []
    apps = {i: (o, k) for i, o, k in session.execute(select(m.Document.id, m.Document.owner_app, m.Document.ext_kind)
                                                     .where(m.Document.owner_app != "docs"))}
    for d in data["documents"]:
        space = _name(spaces.get(d["space_id"], "No space"), 60) + (" (trash)" if d["deleted_at"] else "")
        date = d["doc_date"] or d["created_at"][:10]
        base = f"{space}/{date[:4]}/{date}_{_name(d['title'])}"
        for f in d["files"]:
            if base_set and f["id"] in base_set["files"]:
                f["backup_path"] = f"../{base_set['name']}/{base_set['files'][f['id']]}"
                continue
            ext = PurePath(f["filename"]).suffix.lower() or ".bin"
            rel = base + (f"_camera-{len([x for x in used if x.startswith(base + '_camera')]) + 1}" if f["role"] == "source"
                          else f"_original-{len([x for x in used if x.startswith(base + '_original')]) + 1}" if f["role"] == "original"
                          else f"_{(f.get('derived') or {}).get('how') or 'unlocked'}" if f["role"] == "derived" else "")
            n = 2
            candidate = rel + ext
            while candidate in used:
                candidate = f"{rel}_{n}{ext}"
                n += 1
            used.add(candidate)
            try:
                content = storage.get(f["storage_key"])
            except (OSError, ValueError):
                content = None
            if content is None or hashlib.sha256(content).hexdigest() != f["sha256"]:
                # Missing or changed in storage: not copied, marked, everything else is still saved.
                f["backup_path"], f["damaged"] = "", True
                data.setdefault("problems", []).append(f"{'missing' if content is None else 'changed'}: "
                                                       f"{_app_label(d['id'], *apps[d['id']]) if d['id'] in apps else candidate}")
                continue
            dest = files_dir / candidate
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
            f["backup_path"] = "files/" + candidate
        main = max((f for f in d["files"] if f["role"] == "main"), key=lambda f: f["version"], default=None)  # the current version
        rows.append({"title": d["title"], "space": spaces.get(d["space_id"], ""), "date": d["doc_date"] or "", "correspondent": d["correspondent"] or "",
                     "type": d["doc_type"] or "", "amount": d["amount"] if d["amount"] is not None else "", "currency": d["currency"] or "",
                     "due": d["due_date"] or "",
                     "tags": ", ".join(STATUS_NAMES.get(t["name"], t["name"]) if t["kind"] == "status" else t["name"] for t in d["tags"]), "status": d["status"],
                     "trash": "yes" if d["deleted_at"] else "", "file": main.get("backup_path", "") if main else "", "sha256": main["sha256"] if main else "",
                     "document_id": d["id"]})
    from . import backup_tables
    data["tables"] = backup_tables.dump(session, root / "data")  # every table with user data (SPEC.md › data/)
    data.setdefault("problems", []).extend(f"quarantine file {p['quarantine']}: {p['problem']}" for p in backup_tables.quarantine_files(session, root))
    from . import backup_opentodo
    todo_part, todo_problems = backup_opentodo.add_to_set(root)  # the OpenTodo of this stack (DOCS_BACKUP_OPENTODO)
    if todo_part:
        data["opentodo"] = todo_part
    data["problems"].extend(todo_problems)
    if not data["problems"]:
        data.pop("problems")
    (root / "docs.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(root / "index.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["title"], delimiter=";")
        w.writeheader()
        from .views import cell
        w.writerows({k: cell(v) for k, v in r.items()} for r in rows)  # no formulas from titles or tags in a spreadsheet
    (root / "index.html").write_text(_index_html(data, rows), encoding="utf-8")
    (root / "SPEC.md").write_text(SPEC, encoding="utf-8")
    (root / "README.txt").write_text(README, encoding="utf-8")
    removed = sorted(settings.data_dir.glob("removed-contracts-accounts-*.json"))
    if removed:  # what the update that removed contracts and accounts took out of the database (db.py, step 2)
        (root / "removed").mkdir()
        for p in removed:
            shutil.copyfile(p, root / "removed" / p.name)
    if session.get_bind().dialect.name == "sqlite":
        (root / "database").mkdir()
        src = sqlite3.connect(session.get_bind().url.database)
        dst = sqlite3.connect(root / "database" / "docs.sqlite3")
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
    sums = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            sums.append(f"{_sha(p)}  {p.relative_to(root).as_posix()}")
    (root / "checksums.sha256").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return root


def _app_label(doc_id: str, owner: str, kind: str | None) -> str:
    """An app's document in a finding: `ERP document <id> (<reference kind>)` – its path holds its title (owner's
    decision of 2026-12-14 for the integrity report, applied to backup findings too)."""
    from .integrity import named
    return named("", doc_id, owner, kind)


def _app_files(root: Path, data: dict) -> dict[str, str]:
    """Backup path of every file of an app's document → how a finding names it. The app is known from data/document.json
    (owner_app, ext_kind), else from the document's space (kind `app`, named after the app)."""
    rows: dict[str, tuple[str, str | None]] = {}
    try:
        table = json.loads((root / "data" / "document.json").read_text(encoding="utf-8"))
        cols = table["columns"]
        for r in table.get("rows") or []:
            row = dict(zip(cols, r))
            if row.get("owner_app") not in (None, "docs"):
                rows[row["id"]] = (str(row["owner_app"]), row.get("ext_kind"))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    app_spaces = {x["id"]: str(x.get("name") or "app").lower() for x in data.get("spaces") or [] if x.get("kind") == "app"}
    out: dict[str, str] = {}
    for d in data.get("documents") or []:
        app = rows.get(d["id"]) or ((app_spaces[d["space_id"]], None) if d.get("space_id") in app_spaces else None)
        if app is None:
            continue
        for f in d.get("files") or []:
            if f.get("backup_path"):
                out[f["backup_path"]] = _app_label(d["id"], *app)
    return out


def verify(root: Path) -> list[str]:
    """Problems found (empty = fine): every checksum, and every document file against docs.json. A file of an app's
    document (the ERP's) is named `ERP document <id> (<kind>)`, never by its path, which holds its title."""
    problems = []
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    hidden = _app_files(root, data)
    for line in (root / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        p = root / rel
        if not p.exists():
            problems.append(f"missing: {hidden.get(rel, rel)}")
        elif _sha(p) != digest:
            problems.append(f"changed: {hidden.get(rel, rel)}")
    base = (data.get("backup") or {}).get("base")
    if base and not (root.parent / base / "docs.json").exists():
        return problems + [f"base set missing: {base} (a differential set needs its full set next to it)"]
    for d in data["documents"]:
        for f in d["files"]:
            if f.get("damaged"):
                continue  # known when the set was made: listed under "problems" in docs.json
            fp = file_path(root, f)
            if fp is None or not fp.is_file() or _sha(fp) != f["sha256"]:
                problems.append(f"document file wrong: {hidden.get(f.get('backup_path') or '', f.get('backup_path'))}")
    from . import backup_opentodo
    return problems + backup_opentodo.verify(root)


def file_path(root: Path, f: dict) -> Path | None:
    """Where a document file of a set lies: in the set, or (differential set) in its full set next to it."""
    rel = f.get("backup_path") or ""
    p = (root / rel).resolve()
    return p if p.is_relative_to(root.parent.resolve()) else None


def files_of(root: Path) -> dict[str, str]:
    """{file id: backup path} of a full set (the base of a differential set)."""
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    return {f["id"]: f["backup_path"] for d in data["documents"] for f in d["files"] if f.get("backup_path") and not f["backup_path"].startswith("../")}


def restore_removed(root: Path, old_tables: bool = True) -> list[str]:
    """The export of the tables an update removed survives a restore (fifth review, 4): `removed/*.json` of the set goes
    back into the data folder (where every later set takes it from), unless a file of that name is there. A set made
    before that update (`old_tables`) still holds those tables in `data/`; they are not imported – their rows are
    written into a `removed-contracts-accounts-<date>.json` of the same format instead. Returns notes for the person."""
    from . import db
    notes: list[str] = []
    for src in sorted((root / "removed").glob("removed-*.json")) if (root / "removed").is_dir() else []:
        dest = settings.data_dir / src.name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            notes.append(Msg("removed_back", "{0}: put back into the data folder ({1}); the rows of the contracts and accounts "
                             "removed from Docs stay with every later backup set.", src.name, dest.parent))
    if not old_tables or not (root / "data").is_dir():
        return notes
    tables: dict[str, dict] = {}
    for name in reversed(db.REMOVED_TABLES):  # parents first, as step 2 writes them
        f = root / "data" / f"{name}.json"
        if f.is_file():
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("rows"):
                tables[name] = {"columns": data.get("columns") or [], "rows": data["rows"]}
    if not tables:
        return notes
    have = db.removed_export_of(tables)  # restored before: not a second file
    if have is not None:
        return notes + [Msg("removed_there", "{0}: not imported (contracts and accounts left Docs); their rows are in {1}.",
                            ", ".join(tables), have)]
    path = db.removed_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    out = {"format": "docs-removed/1", "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "why": f"Contracts and accounts left Docs (decision of 2026-12-12). These are the rows of the removed tables in the "
                  f"backup set {root.name} (made before that update), for MiniERP or another program to take over.",
           "tables": tables}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    rows = sum(len(t["rows"]) for t in tables.values())
    return notes + [Msg("removed_written", "{0}: not imported (contracts and accounts left Docs on 2026-12-12); their {1} rows "
                        "from this set are in {2}.", ", ".join(tables), rows, path)]


def restore(root: Path) -> str:
    """Restore into an EMPTY data folder (the app must be stopped): the exact database copy when there is one,
    the files from the set at their storage keys. Every file is checked against its checksum first."""
    problems = verify(root)
    if problems:
        raise RuntimeError("The set is damaged: " + "; ".join(problems[:5]))
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    store = settings.storage_dir
    if store.exists() and any(store.iterdir()):
        raise RuntimeError(f"{store} is not empty; restore only into an empty data folder.")
    db_copy = root / "database" / "docs.sqlite3"
    if not (db_copy.exists() and settings.is_sqlite):
        # PostgreSQL, or a set without a database copy: rebuild through the importer (same ids, tags, text, files).
        from . import db, importer
        db.init()
        with db.SessionLocal() as session:
            r = importer.run(session, importer.DocsBackup(root), actor="restore", keep_ids=True)
            session.commit()
        return "\n".join([f"restored from docs.json: {r.new} documents, {r.skipped} already there, {len(r.errors)} errors",
                          *r.errors, *r.notes, *_opentodo_hint(root)])
    encrypt = _encrypts(db_copy)
    marks: dict[str, str | None] = {}
    for d in data["documents"]:
        for f in d["files"]:
            src = file_path(root, f)
            if src is None:  # verify() already refused such a set; kept for the reader
                raise RuntimeError(f"document file outside the set: {f.get('backup_path')}")
            marks[f["storage_key"]] = storage.put(f["storage_key"], src.read_bytes(), encrypt)  # refuses a key outside the storage
    target = Path(settings.database_url.removeprefix("sqlite:///"))  # SQLite with its database copy (see above)
    if target.exists():
        raise RuntimeError(f"{target} exists; restore only into an empty data folder.")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(db_copy, target)
    from . import backup_tables, db, fileencryption
    marks |= backup_tables.restore_quarantine_files(root, lambda key, content: storage.put(key, content, encrypt))
    notes = restore_removed(root, old_tables=False)  # an old database copy: step 2 of db.init writes its own export
    db.init()
    with db.SessionLocal() as session:
        fileencryption.restored(session, marks)
        invalidate_secrets(session)
    return "\n".join(["database and files restored", *notes, *_opentodo_hint(root)])


def _encrypts(db_copy: Path) -> bool:
    """Whether the installation of this database copy kept its files encrypted (fileencryption.py).
    `immutable`: SQLite writes nothing beside the copy, the set may be read-only."""
    from . import fileencryption
    con = sqlite3.connect(f"{db_copy.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
    try:
        row = con.execute("SELECT value FROM setting WHERE key = ?", (fileencryption.KEY,)).fetchone()
    finally:
        con.close()
    return bool(row and json.loads(row[0]).get("encrypted"))


def _opentodo_hint(root: Path) -> list[str]:
    from . import backup_opentodo
    hint = backup_opentodo.restore_hint(root)
    return [hint] if hint else []


# --- texts in the set -------------------------------------------------------------------------------------------

README = """Docs backup
===========
This folder is a complete backup and can be read without Docs.

- index.html: open it in a browser to search, filter by tag, space and year, and open the files.
- index.csv: one row per document for a spreadsheet (separator ;).
- files/<space>/<year>/: the originals, bit for bit; camera images lie next to their PDF (_camera-1, ...), and so does
  the unlocked copy Docs made of a password-protected PDF (_unlocked, machine-made; the original is unchanged).
- docs.json: all metadata (tags, correspondent, amounts, text, ASN) for a restore or an import elsewhere.
- database/: exact copy of the database (SQLite installations only).
- opentodo/: only with the OpenTodo of this installation (Compose profile opentodo): its data in OpenTodo's own
  backup format, with its own README.txt on how to restore it.
- checksums.sha256: check that nothing changed with `sha256sum -c checksums.sha256`.
- SPEC.md: the exact format, for developers and language models.

docs.json also holds what Docs learned (suggestion words per space, shared-inbox recipient variants, cost categories
of objects, Settings › Learned) and the mail-in lists, so suggestions and the shared inbox work as before
after a restore. Sign-ins, agent and device tokens, intake links, calendar feeds and secret mail-in addresses are never
restored as valid: each person signs in again and makes new links.

data/ holds every table with user data, one JSON file per table (SPEC.md), so a restore without the database copy is
complete. It contains the people's password hashes (scrypt, as stored: people sign in with their passwords after a
restore). Stored secrets (mailbox, source and backup passwords, AI keys, notification channels, remembered passwords
of password-protected PDFs) stay encrypted with the installation's key (DOCS_SECRET_KEY or secret.key in the data
folder), which is NOT in this set: keep it apart; without it those secrets have to be entered again (documents already
opened need no PDF password: their unlocked copies are in files/). quarantine/ holds files held in the quarantine (unchecked files from
outside – do not open them).

docs.json, index.* and files/ contain no keys. The database copy (database/, SQLite only) is the
whole database: it holds the password hashes (scrypt) of the people, the intake codes and the encrypted mailbox,
source and AI-key secrets (useless without the installation's secret key, which is not in this set). Keep this
folder as protected as the server itself.
"""

SPEC = """# Docs backup format `docs-backup/1`

A backup set is a folder named `YYYY-MM-DD_HHMMSS[_label]`. Everything in it is plain files; no Docs program is needed
to read it. This file describes the format for developers and language models (import into another system, audits,
recovery).

## Files

| Path | Content |
|---|---|
| `docs.json` | All metadata, UTF-8 JSON, schema below. The source of truth for a restore. |
| `index.csv` | One row per document, `;` separated, UTF-8 with BOM. Columns: `title; space; date; correspondent; type; amount; currency; due; tags; status; trash; file; sha256; document_id`. `tags` is a `, ` separated list. |
| `index.html` | Offline viewer (search, filters) generated from the same data; no network access. |
| `files/<space>/<year>/<date>_<title>[_camera-n][_n].<ext>` | The stored files, bit for bit. `<date>` is the document date, else the storage date. Trashed documents are in `<space> (trash)`. |
| `data/<table>.json` | Every table with user data, one file per table (see "Tables" below). With them a restore needs no database copy. |
| `quarantine/<id>.bin` | Files held in the quarantine (unchecked files from outside; no extension on purpose – do not open). |
| `database/docs.sqlite3` | Exact copy of the SQLite database (only for SQLite installations). |
| `removed/removed-contracts-accounts-<date>.json` | Only after the update that removed contracts and accounts from Docs (2026-12-12): the rows of the removed tables (`contract`, `contract_value`, `contract_doc`, `contract_reminder`, `bank_account`, `bank_txn`, `payment_link`, `transfer_batch`) as they were, format `docs-removed/1`: `{"tables": {"<table>": {"columns": […], "rows": [[…]]}}}`, values as in `data/`. Not restored into the database; a restore puts the file back into the data folder (later sets carry it again). A set made before that update holds those tables in `data/` instead: a restore writes their rows into such a file and names it. For MiniERP or another program. |
| `opentodo/opentodo-<YYYYMMDD-HHMMSS>-<generation8>.tar` | Only with the OpenTodo of this installation (Compose profile `opentodo`, `DOCS_BACKUP_OPENTODO`): its data in OpenTodo's own backup format – a plain tar with `manifest.json` (`format: opentodo-backup`, `formatVersion: 1`, `schemaVersion` = the database's `PRAGMA user_version`, `generation`, `compression: none`, `encrypted: false`, `files: [{name, size, sha256}]`), then `opentodo.db` (consistent SQLite copy, journal mode DELETE), `push_vapid.pem`, `attachments/<xx>/<id>` and `avatars/<id>.jpg`; never `secrets/`. Restored by OpenTodo itself (`opentodo restore <archive>` while it is stopped); `opentodo/README.txt` has the commands. `docs.json` names it under `opentodo: {archive, files, size, schema}`. |
| `checksums.sha256` | `sha256  relative/path` for every file of the set except itself (`sha256sum -c` format). |
| `README.txt` | Short note on what the folder is. |

## Full and differential sets

A full set holds every file. A **differential** set (scheduled backups) holds only the files added since its full set;
`docs.json`, `index.csv`, `index.html` and the database copy are complete. Its other files are referenced as
`../<full set>/files/...` and `docs.json` names the full set in `backup.base`. Keep a differential set next to its full
set; a restore takes the full set plus the newest differential set. Scheduled sets are named `..._full` and `..._diff`.

## `docs.json`

```json
{
  "format": "docs-backup/1",
  "docs_version": "0.1.0",
  "backup":      {"kind": "full|differential", "base": "2026-12-07_023000_full (differential only)"},
  "created_at": "2026-12-11T21:05:00+00:00",
  "users":       [{"id": "uuid", "name": "P1", "login": "p1", "is_admin": false, "active": true, "email": "p1@example.org|null",
                   "password_hash": "scrypt$…|null", "must_change_password": false}],
  "tables":      {"app_user": 3, "document": 120, "…": 0},
  "spaces":      [{"id": "uuid", "name": "P1", "kind": "personal|entity|inbox", "owner_id": "uuid|null"}],
  "memberships": [{"space_id": "uuid", "user_id": "uuid", "access": "read|write"}],
  "groups":      [{"id": "uuid", "name": "Buchhaltung", "description": "text|null", "sync": false, "members": ["user uuid"],
                   "spaces": [{"space_id": "uuid", "access": "read|write"}]}],
  "tags":        [{"id": "uuid", "name": "Auto", "kind": "label|status", "parent_id": "uuid of the tag above|null",
                   "group": "Bereich|null", "color": "#2E7D32", "match": "kfz fahrzeug|null", "matching": "none|any|all|exact|regex|auto"}],
  "views":       [{"id": "uuid", "name": "Steuer 2026", "query": {"tags": ["tax"], "q": "..."}, "owner_id": "uuid|null"}],
  "learned":     {"settings": {"learned:<space uuid>": {"forgot": {"tag:<uuid>": ["word"]}, "skip": {"tag:<uuid>": ["document uuid"]}, "used": {}, "corrected": {}},
                               "inbox": {"domain": "...", "own": {}, "allowed": {}, "pending": {}, "shared_addresses": []},
                               "shared_inbox": {"visibility": "admins|all"}, "personal_folders": {"enabled": false}},
                  "recipient_variants": [{"variant": "familie b", "space_id": "uuid", "count": 2}],
                  "names": {"tag": {"uuid": "Auto"}, "correspondent": {"uuid": "HDI"}, "doc_type": {"uuid": "invoice"}}},
  "documents": [{
    "id": "uuid", "space_id": "uuid", "title": "HDI Beitragsrechnung Kfz", "status": "inbox|filed",
    "doc_type": "invoice|null", "correspondent": "HDI|null", "doc_date": "YYYY-MM-DD|null",
    "amount": 486.2, "currency": "EUR", "due_date": "YYYY-MM-DD|null", "asn": 17, "asn_label": "ASN 00017|F-00017|null",
    "fields": {"iban": "...", "invoice_number": "..."}, "note": "text|null",
    "custom_fields": [{"name": "Vertragsende", "type": "date", "value": "2027-03-31"},
                      {"name": "Beitrag", "type": "money", "value": {"amount": 486.2, "currency": "EUR"}}],
    "text": "extracted or recognised text|null", "text_source": "textlayer|ocr|ai_ocr|mixed|docx|office|mail|text|external|none",
    "source": "upload|capture|mail|import|api", "created_by": "login", "created_at": "ISO 8601", "deleted_at": "ISO 8601|null",
    "tags": [{"name": "Auto", "group": "Bereich", "kind": "label", "source": "user|ai|rule|erp|mail"}],
    "files": [{"id": "uuid", "role": "main|source|derived|original (several main files: the versions, the highest version is the current one; original: the original file of a document merged into this one, `original_of` names it)", "version": 1, "filename": "original name", "content_type": "application/pdf",
               "size_bytes": 12345, "sha256": "hex", "storage_key": "v/<file id>|r/<file id>", "created_at": "ISO 8601",
               "created_by": "login|null (who stored this version)",
               "backup_path": "files/P1/2026/2026-12-03_HDI Beitragsrechnung Kfz.pdf",
               "derived": {"how": "unlocked|rendered", "machine_made": true, "from_file": "uuid", "from_sha256": "hex", "pages_copyable": false,
                           "at": "ISO 8601", "by": "login", "opened_with": "uuid (remembered password)|absent",
                           "from_kind": "html|word|excel|powerpoint|opendocument (rendered only)", "text_from_copy": true}}]
  }]
}
```

Meaning:

- **Spaces**: every document belongs to one space. `personal` spaces belong to one person (`owner_id`); `entity` spaces
  (household, company) have members. `memberships` give `read` or `write`; a personal space can be shared the same way.
  `groups` get `read` or `write` on spaces like a person, their `members` inherit it (the highest right counts). The
  `inbox` space is the shared inbox of a central scanner (documents not yet assigned to a recipient).
- **Tags** are the only order (there are no folders). A document carries any number; `status` tags are fixed states
  (`todo`, `done`, `important`, `paid`, `tax`). `source` says who set a tag. A label may sit under another label
  (`parent_id`, at most 5 levels): a filter on the upper tag also finds the documents of the tags below it.
- **Files**: `role: main` is the document (versions by `version`), `role: source` are the unchanged camera images behind a
  capture. Files are never re-encoded; `sha256` is of the exact bytes. `role: derived` (with `derived.how: unlocked`) is
  the machine-made copy without the password protection of a password-protected PDF (`from_sha256`: the original it was
  made from, which stays the source of truth); it is restored with the set, so no password is needed afterwards.
  `derived.how: rendered` is the machine-made PDF of a web page or an Office file (`_rendered.pdf`, made by the renderer
  of the Compose profile `render`; `text_from_copy`: the document's text was read from it); it is restored with the set
  too, so no renderer is needed afterwards.
- **Learned** (`learned`): what Docs learned and shows in Settings › Learned. Suggestion words are learned from the
  documents of a space that carry a tag, correspondent or type (so they come back with the documents); `learned:<space>`
  keeps the words a person deleted (`forgot`), the documents such an entry no longer learns from (`skip`) and usage counts;
  its keys name entries by id (`tag:<uuid>`), `names` gives each id's name or code (ids may change on a restore). `recipient_variants` are the ways a recipient was written
  on letters of the shared inbox (`count` > 0: assignments, < 0: sent back, "not this one"). The cost categories of
  objects are learned from the confirmed costs (`data/object_cost.json`), like tags. `inbox` holds the mail-in domain, own addresses (confirmed and pending) and
  allowed senders per person. Users carry `email`; no password, session, token, intake code or secret mail-in address.
- **Text** is for search only; `text_source` tells whether it is exact (`textlayer`; `docx`, `office`, `mail`, `text`
  read from the file itself) or recognised (`ocr`, `ai_ocr`). A mail's headers are in `fields` (`mail_from`, `mail_to`,
  `mail_cc`, `mail_date`, `mail_subject`, `mail_attachments`); `fields._locked` marks a PDF that needs a password.
- Not in `docs.json`: keys and derived files (thumbnails, search index, embeddings) other than the unlocked copies and
  the PDFs of web pages and Office files;
  passwords only as the hashes in `users` and `data/app_user.json`; remembered PDF passwords only encrypted in
  `data/pdf_password.json`.
  The SQLite copy in `database/` is the complete database: password hashes, intake codes and encrypted secrets
  (decryptable only with the installation's secret key, which no set contains). Protect the set like the server.

## Tables (`data/`)

`data/<table>.json` is `{"table": "<name>", "columns": ["id", …], "rows": [[…], …]}`: one row per list, values in
the order of `columns` – text, numbers, booleans and JSON as they are, dates and times ISO 8601, decimals as text,
bytes base64. `docs.json` › `tables` gives the row count per table. The tables:

| Table | Content |
|---|---|
| `app_user` | people: login, name, e-mail, administrator, active, `password_hash` (scrypt as stored), `must_change_password`, `sessions_valid_since` (set anew on restore) |
| `oidc_identity` | accounts at an OpenID Connect sign-in service that sign a person in: issuer and the account's fixed id there (`subject`) |
| `space`, `membership`, `access_group`, `group_member`, `group_access` | spaces (personal, entity, shared inbox), who may read or write, groups and their rights |
| `document`, `document_tag` | every stored value of the documents (also suggestions, paper place, destroy date) and the tags with who set them |
| `tag`, `correspondent`, `doc_type` | the order with matching rules |
| `saved_view` | own views |
| `workflow` | workflows with their state |
| `object_kind`, `docs_object`, `object_cost` | object kinds with their cost categories, objects (property, vehicle …) with their tag, and the costs read from their documents (proposed, confirmed, not a cost) |
| `notify_channel` | reminder channels; `config` is `{"encrypted": "…"}` (Fernet, installation key) |
| `pdf_password` | remembered passwords of password-protected PDFs: for one document (`document_id`) or known in a space (`space_id`), `label`, `secret_enc` (Fernet, installation key; useless without it), created, last used, documents opened |
| `mailbox`, `mail_ref`, `mail_part`, `source` | IMAP mailboxes and folder/WebDAV sources (`password_enc` encrypted as stored), which mail went to which document, which documents came with the same mail |
| `todo_connection`, `todo_link` | each person's OpenTodo connection (address, account, default project; `token_enc` and `hook_secret_enc` Fernet, installation key: entered again after a restore elsewhere) and their links of tasks and notes to documents (title, due date and state as last seen) |
| `proposal` | agents' proposals and what was decided |
| `quarantine` | quarantine records (the held files under `quarantine/`) |
| `recipient_variant` | shared-inbox recipient variants (count > 0 assignments, < 0 "not this one") |
| `audit_log` | the log with its hash chain (restored only into an installation without a log) |
| `setting` | every setting: mail-in, paper/ASN boxes and rules, backup plan, region, AI (keys encrypted), app links (`app_link:<app>`: address, can-read token encrypted), Learned page state … |

Left out on purpose: `auth_session` (sign-ins and agent tokens), `login_throttle`, `proxy_seen` (sessions of a sign-in
service), `schema_migration` (the restoring installation keeps its own), `stored_file` (the originals are in
`documents[].files` with the unlocked copies of password-protected PDFs, other derived files are made again), `chunk` (embeddings, made again), and the settings
`intake_codes`, `calendar:*` (tokens), `import_job` (running state) and `versions`, `last_update`, `whats_new:*` (this
installation's updates and who saw their notes); secret mail-in addresses are removed from `inbox`.

## Restore

- Docs: stop it, then `python -m app.backup restore <set>` into an empty data folder (checks every checksum first).
  With SQLite the database copy is used; with PostgreSQL, or without a copy, the documents are rebuilt from `docs.json`
  (same ids). For a differential set name the differential set; its full set must lie next to it.
- Into an installation that was started before (it made its built-in tags, document types, object kinds, views,
  workflow templates and first administrator under ids of its own): such rows are matched by login, name or code
  instead of doubled and every reference is rewritten to them; rows that still cannot be restored are named in the
  result.
- Another system: read `docs.json`, take each document's `files[].backup_path`, map `tags`, `correspondent`, `doc_type`,
  `doc_date`, `amount` to its fields. Paperless-ngx: tags → tags, correspondent → correspondent, doc_type → document type,
  `asn` → archive serial number (`asn_label` with the number range's prefix), `custom_fields` → custom fields (typed
  definitions and values also in `data/field_def.json` and `data/field_value.json`, number ranges in `data/asn_range.json`).
"""


def _index_html(data: dict, rows: list[dict]) -> str:
    payload = json.dumps([{**r, "text": (next((d["text"] for d in data["documents"] if d["id"] == r["document_id"]), "") or "")[:4000]}
                          for r in rows], ensure_ascii=False).replace("</", "<\\/")
    return INDEX_HTML.replace("__DATA__", payload).replace("__CREATED__", html.escape(data["created_at"]))


INDEX_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self'">
<title>Docs – backup</title>
<style>
:root{--bg:#EEF1F5;--panel:#fff;--line:#D5DBE3;--fg:#1B2330;--muted:#5D6878;--accent:#1F6FD1}
@media (prefers-color-scheme:dark){:root{--bg:#12161D;--panel:#1B212B;--line:#323B49;--fg:#E3E8EF;--muted:#9AA5B5;--accent:#5AA2F5}}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}
header{background:var(--panel);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;gap:12px;flex-wrap:wrap;align-items:center}
h1{font-size:18px;margin:0 12px 0 0}input,select{height:34px;border:1px solid var(--line);border-radius:8px;padding:0 10px;background:var(--panel);color:var(--fg)}
input{flex:1;min-width:200px}main{padding:16px 20px}.tags{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.tag{border:1px dashed var(--line);border-radius:14px;padding:3px 10px;cursor:pointer;background:none;color:var(--muted)}.tag.on{border-style:solid;border-color:var(--accent);color:var(--accent)}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:12px;color:var(--muted)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}a{color:var(--accent)}.muted{color:var(--muted);font-size:12px}
</style></head><body>
<header><h1>Docs – backup</h1><span class="muted">__CREATED__</span>
<input id="q" type="search" placeholder="Search title, text, correspondent, tags…" aria-label="Search">
<select id="space" aria-label="Space"><option value="">All spaces</option></select>
<select id="year" aria-label="Year"><option value="">All years</option></select></header>
<main><div class="tags" id="tags"></div><div class="muted" id="count"></div>
<table><thead><tr><th>Date</th><th>Title</th><th>Correspondent</th><th>Amount</th><th>Tags</th><th>Space</th></tr></thead><tbody id="rows"></tbody></table></main>
<script>
const D=__DATA__;const $=id=>document.getElementById(id);const chosen=new Set();
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tags=[...new Set(D.flatMap(r=>r.tags?r.tags.split(', '):[]))].sort();
for(const s of [...new Set(D.map(r=>r.space))].sort())$('space').insertAdjacentHTML('beforeend',`<option>${esc(s)}</option>`);
for(const y of [...new Set(D.map(r=>(r.date||'').slice(0,4)).filter(Boolean))].sort().reverse())$('year').insertAdjacentHTML('beforeend',`<option>${y}</option>`);
for(const t of tags){const b=document.createElement('button');b.className='tag';b.textContent=t;b.onclick=()=>{chosen.has(t)?chosen.delete(t):chosen.add(t);b.classList.toggle('on');draw()};$('tags').append(b)}
function draw(){const q=$('q').value.toLowerCase().split(/\\s+/).filter(Boolean),sp=$('space').value,yr=$('year').value;
const out=D.filter(r=>{const t=r.tags?r.tags.split(', '):[];const hay=(r.title+' '+r.correspondent+' '+r.tags+' '+r.text+' '+r.type).toLowerCase();
return q.every(w=>hay.includes(w))&&(!sp||r.space===sp)&&(!yr||(r.date||'').startsWith(yr))&&[...chosen].every(c=>t.includes(c))});
$('count').textContent=out.length+' of '+D.length+' documents';
$('rows').innerHTML=out.map(r=>`<tr><td class="n">${esc(r.date)}</td><td><a href="${encodeURI(r.file)}">${esc(r.title)}</a>${r.trash?' <span class="muted">(trash)</span>':''}</td><td>${esc(r.correspondent)}</td><td class="n">${r.amount!==''?esc(r.amount)+' '+esc(r.currency):''}</td><td>${esc(r.tags)}</td><td>${esc(r.space)}</td></tr>`).join('')}
['q','space','year'].forEach(id=>$(id).addEventListener('input',draw));draw();
</script></body></html>
"""


# --- commands (administrators) and command line ---------------------------------------------------------------------

class BackupOut(s.BaseModel):
    name: str
    path: str
    documents: int
    size_bytes: int
    kind: str = s.Field("full", description="full | differential")
    base: str | None = s.Field(None, description="the full set a differential set belongs to")
    scheduled: bool = False
    problems: list[str] = s.Field([], description="files that were missing or changed when the set was made")
    opentodo: str | None = s.Field(None, description="OpenTodo's archive in the set (Compose profile opentodo), restored with OpenTodo "
                                                     "itself (opentodo/README.txt)")


class BackupList(s.BaseModel):
    items: list[BackupOut]


class BackupIn(s.BaseModel):
    label: str = ""


class BackupNameIn(s.BaseModel):
    name: str


class VerifyOut(s.BaseModel):
    ok: bool
    problems: list[str]



def _out(p: Path) -> BackupOut:
    try:
        data = json.loads((p / "docs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    info = data.get("backup") or {}
    return BackupOut(name=p.name, path=str(p), documents=len(data.get("documents", [])),
                     size_bytes=sum(f.stat().st_size for f in p.rglob("*") if f.is_file()), kind=info.get("kind", "full"),
                     base=info.get("base"), scheduled=bool(re.match(r"^\d{4}-\d{2}-\d{2}_\d{6}_(full|diff)$", p.name)),
                     problems=data.get("problems", []), opentodo=(data.get("opentodo") or {}).get("archive"))


@command("backup.create", "Make a backup set now (readable folder with originals, index.html, SPEC.md, checksums)",
         input=BackupIn, output=BackupOut, method="POST", path="/backups", kind="propose", admin=True)
def create_cmd(ctx: Context, p: BackupIn) -> BackupOut:
    from . import integrity
    from .auditlog import audit
    if integrity.settings_of(ctx.session)["before_backup"]:
        integrity.check(ctx.session)
    root = create(ctx.session, label=p.label)
    audit(ctx.session, ctx.actor, "backup", None, {"set": root.name})
    return _out(root)


@command("backup.list", "Backup sets", input=s.Empty, output=BackupList, method="GET", path="/backups", admin=True)
def list_cmd(ctx: Context, p: s.Empty) -> BackupList:
    base = backup_dir()
    return BackupList(items=[_out(x) for x in sorted(base.iterdir(), reverse=True) if (x / "docs.json").exists()] if base.exists() else [])


@command("backup.verify", "Check a backup set (every checksum and every document file)", input=BackupNameIn, output=VerifyOut,
         method="POST", path="/backups/{name}/verify", admin=True)
def verify_cmd(ctx: Context, p: BackupNameIn) -> VerifyOut:
    root = backup_dir() / _name(p.name, 120)
    if not (root / "docs.json").exists():
        raise CommandError("Backup set not found.", 404)
    problems = verify(root)
    return VerifyOut(ok=not problems, problems=problems)


@command("backup.restore", "Bring back every document of a set that is missing here (same ids, tags, text); nothing is "
         "overwritten or removed. Runs in the background like an import (see import.status)", input=BackupNameIn,
         output=ImportJobOut, method="POST", path="/backups/{name}/restore", kind="write", admin=True, people_only=True)
def restore_cmd(ctx: Context, p: BackupNameIn) -> ImportJobOut:
    from . import importer
    root = backup_dir() / _name(p.name, 120)
    if not (root / "docs.json").exists():
        raise CommandError("Backup set not found.", 404)
    return importer.start_cmd(ctx, importer.ImportIn(kind="docs_backup", path=str(root), keep_ids=True))


def main() -> None:
    from . import db
    ap = argparse.ArgumentParser(prog="python -m app.backup", description="Docs backup and restore")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--to", type=Path); c.add_argument("--label", default="")
    sub.add_parser("list")
    v = sub.add_parser("verify"); v.add_argument("set", type=Path)
    r = sub.add_parser("restore"); r.add_argument("set", type=Path)
    a = ap.parse_args()
    if a.cmd == "restore":
        print(restore(a.set))
        return
    if a.cmd == "verify":
        problems = verify(a.set)
        print("ok" if not problems else "\n".join(problems))
        raise SystemExit(1 if problems else 0)
    db.init()
    with db.SessionLocal() as session:
        if a.cmd == "create":
            print(create(session, a.to, a.label))
        else:
            for x in sorted(backup_dir().iterdir(), reverse=True) if backup_dir().exists() else []:
                print(x)


if __name__ == "__main__":
    main()
