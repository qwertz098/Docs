"""OpenTodo's data in a Docs backup set (decision of 2026-12-14: "die Sicherung nimmt das OpenTodo-Volume abschaltbar
mit"). With the Compose profile `opentodo` the volume `opentodo-data` is mounted read-only into Docs at
DOCS_OPENTODO_DATA_DIR (/opentodo). Each backup set then gets `opentodo/opentodo-<UTC time>-<generation>.tar`: an
archive in OpenTodo's own backup format (docs/backups.md of OpenTodo: a plain tar with `manifest.json`, `opentodo.db`,
`push_vapid.pem`, `attachments/<xx>/<id>`, `avatars/<id>.jpg`), so OpenTodo's own command restores it – with its
checks, the safety copy of the current database and a new log generation, so the devices hand back what they hold:

    docker compose stop opentodo
    docker compose run --rm --no-deps -v "$PWD/backups/<set>/opentodo/<archive>.tar:/restore/archive:ro" \\
        opentodo restore /restore/archive
    docker compose start opentodo

- The database copy is taken while OpenTodo runs, with SQLite's online backup (sqlite3.Connection.backup) from a
  read-only connection: one consistent state, WAL included. Read-only mount: while OpenTodo runs its -wal and -shm
  files exist and SQLite reads them without writing; when it is stopped (no -wal) the file is opened as immutable.
  The copy is switched to journal mode DELETE, so it needs no -wal file to be read (like OpenTodo's VACUUM INTO).
- Attachment files and profile pictures are written once and never changed (OpenTodo's backups.md), so the files
  copied after the database match it; files that appeared later are extra and harmless.
- Never in it, like in OpenTodo's own archives: `secrets/` (backup destination credentials, the assistant's keys),
  `backups/`, `tmp/`, the lock file, -wal and -shm.
- DOCS_BACKUP_OPENTODO: empty (default) = when the volume holds an OpenTodo database; 0 = never; 1 = always (a missing
  database is a problem of the set). Every file of the part is in the set's checksums.sha256, and verify() also checks
  the archive's own manifest.

The format follows OpenTodo's published description; no code of OpenTodo (AGPL-3.0) is in Docs."""
import hashlib
import json
import os
import re
import sqlite3
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

FORMAT = "opentodo-backup"
FORMAT_VERSION = 1
DB = "opentodo.db"
EXTRA = ("push_vapid.pem",)
DIR = "opentodo"
_ATTACHMENT = re.compile(r"^attachments/[A-Za-z0-9-]{1,2}/[A-Za-z0-9-]{1,64}$")
_AVATAR = re.compile(r"^avatars/[A-Za-z0-9-]{1,64}\.jpg$")
_GENERATION = re.compile(r"^[0-9a-f]{8}")


def source() -> Path | None:
    raw = os.environ.get("DOCS_OPENTODO_DATA_DIR", "").strip()
    return Path(raw) if raw else None


def mode() -> str:
    """auto | on | off (DOCS_BACKUP_OPENTODO)."""
    raw = os.environ.get("DOCS_BACKUP_OPENTODO", "").strip().lower()
    if raw in ("0", "off", "false", "no"):
        return "off"
    if raw in ("1", "on", "true", "yes"):
        return "on"
    return "auto"


def _sha(path: Path) -> tuple[int, str]:
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
    return n, h.hexdigest()


def _open_ro(db: Path) -> sqlite3.Connection:
    """A read-only connection to OpenTodo's database on a read-only mount (see the module text)."""
    uri = f"file:{quote(str(db))}?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True)
        con.execute("SELECT count(*) FROM sqlite_master").fetchone()
        return con
    except sqlite3.OperationalError:
        if db.with_name(db.name + "-wal").exists():
            raise  # OpenTodo runs (or crashed with changes in its WAL): never read past them
        return sqlite3.connect(uri + "&immutable=1", uri=True)  # stopped: nobody writes, no -wal or -shm to create


def snapshot(src: Path, dest: Path) -> dict:
    """A consistent copy of OpenTodo's database at `dest`; returns its schema version and log generation."""
    s = _open_ro(src)
    d = sqlite3.connect(dest)
    try:
        s.backup(d)
        d.execute("PRAGMA journal_mode=DELETE")
        ok = d.execute("PRAGMA quick_check").fetchone()[0]
        if ok != "ok":
            raise sqlite3.DatabaseError(f"quick_check: {ok}")
        schema = int(d.execute("PRAGMA user_version").fetchone()[0])
        try:
            row = d.execute("SELECT value FROM settings WHERE key = 'generation'").fetchone()
        except sqlite3.Error:
            row = None
        return {"schema": schema, "generation": str(row[0]) if row and row[0] else ""}
    finally:
        d.close()
        s.close()


def _data_files(src: Path) -> tuple[list[tuple[str, Path]], list[str]]:
    """(archive name, path) of the push key, the attachment files and the profile pictures; problems for files that
    cannot be read (only those OpenTodo's restore takes: nothing from secrets/, backups/ or tmp/)."""
    out, problems = [], []
    for name in EXTRA:
        p = src / name
        if p.is_file() and not p.is_symlink():
            out.append((name, p))
    for top, rule in (("attachments", _ATTACHMENT), ("avatars", _AVATAR)):
        base = src / top
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_symlink() or not p.is_file():
                continue
            rel = p.relative_to(src).as_posix()
            if rule.match(rel):
                out.append((rel, p))
    for name, p in out:
        if not os.access(p, os.R_OK):
            problems.append(f"OpenTodo: {name} cannot be read (the volume belongs to another user?)")
    return [(n, p) for n, p in out if os.access(p, os.R_OK)], problems


def add_to_set(root: Path, now: datetime | None = None) -> tuple[dict | None, list[str]]:
    """Write OpenTodo's part into the set at `root` when it is wanted: ({archive, files, size, schema}, problems), or
    (None, problems) when there is no part."""
    m, src = mode(), source()
    if m == "off":
        return None, []
    if src is None or not (src / DB).is_file():
        if m == "on":
            return None, [f"OpenTodo: no database at {src or 'DOCS_OPENTODO_DATA_DIR (not set)'}/{DB}; its part is missing"]
        return None, []
    when = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    part = root / DIR
    part.mkdir(parents=True, exist_ok=True)
    tmp_db = part / ".snapshot.db"
    try:
        try:
            info = snapshot(src / DB, tmp_db)
        except sqlite3.Error as exc:
            return None, [f"OpenTodo: the database could not be copied ({exc}); its part is missing"]
        files, problems = _data_files(src)
        entries = [(DB, tmp_db), *files]
        listed: list[dict[str, Any]] = []
        for name, p in entries:
            size, digest = _sha(p)
            listed.append({"name": name, "size": size, "sha256": digest})
        gen = info["generation"]
        manifest = {"format": FORMAT, "formatVersion": FORMAT_VERSION, "appVersion": "", "schemaVersion": info["schema"],
                    "createdAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "generation": gen, "compression": "none", "encrypted": False,
                    "files": listed}
        g8 = gen[:8] if _GENERATION.match(gen) else "00000000"
        archive = part / f"opentodo-{when.strftime('%Y%m%d-%H%M%S')}-{g8}.tar"
        raw = json.dumps(manifest, indent=1).encode()
        mtime = int(when.timestamp())
        with tarfile.open(archive, "w", format=tarfile.PAX_FORMAT) as tar:
            _add_bytes(tar, "manifest.json", raw, mtime)
            for (name, p), want in zip(entries, listed, strict=True):
                ti = tarfile.TarInfo(name)
                ti.size, ti.mode, ti.mtime = want["size"], 0o600, mtime
                with open(p, "rb") as fh:
                    tar.addfile(ti, fh)
        (part / "README.txt").write_text(README.replace("<archive>", archive.name), encoding="utf-8")
        return {"archive": f"{DIR}/{archive.name}", "files": len(listed), "size": archive.stat().st_size, "schema": info["schema"]}, problems
    finally:
        for p in (tmp_db, *(tmp_db.with_name(tmp_db.name + x) for x in ("-journal", "-wal", "-shm"))):
            p.unlink(missing_ok=True)


def _add_bytes(tar: tarfile.TarFile, name: str, raw: bytes, mtime: int) -> None:
    import io
    ti = tarfile.TarInfo(name)
    ti.size, ti.mode, ti.mtime = len(raw), 0o600, mtime
    tar.addfile(ti, io.BytesIO(raw))


def archives(root: Path) -> list[Path]:
    d = root / DIR
    return sorted(d.glob("opentodo-*.tar")) if d.is_dir() else []


def verify(root: Path) -> list[str]:
    """Problems inside OpenTodo's archives of a set: manifest first, the database second, every listed entry with its
    size and SHA-256 (what OpenTodo's restore checks before it changes anything)."""
    problems = []
    for a in archives(root):
        rel = a.relative_to(root).as_posix()
        try:
            with tarfile.open(a, "r:") as tar:
                members = tar.getmembers()
                if len(members) < 2 or members[0].name != "manifest.json" or members[1].name != DB:
                    problems.append(f"{rel}: not an OpenTodo backup (manifest.json, {DB} first)")
                    continue
                f = tar.extractfile(members[0])
                manifest = json.loads(f.read() if f else b"{}")
                if manifest.get("format") != FORMAT:
                    problems.append(f"{rel}: not an OpenTodo backup manifest")
                    continue
                want = {x["name"]: x for x in manifest.get("files") or []}
                for mem in members[1:]:
                    w = want.pop(mem.name, None)
                    if w is None:
                        continue
                    h = hashlib.sha256()
                    fh = tar.extractfile(mem)
                    for chunk in iter(lambda: fh.read(1 << 20), b"") if fh else []:
                        h.update(chunk)
                    if mem.size != w["size"] or h.hexdigest() != w["sha256"]:
                        problems.append(f"{rel}: {mem.name} changed")
                problems += [f"{rel}: {n} missing" for n in want]
        except (OSError, tarfile.TarError, ValueError, KeyError) as exc:
            problems.append(f"{rel}: unreadable ({type(exc).__name__})")
    return problems


def restore_hint(root: Path) -> str | None:
    """What to run to bring OpenTodo back from this set (Docs cannot do it: OpenTodo must be stopped)."""
    found = archives(root)
    if not found:
        return None
    return ("OpenTodo's data is in this set as well; restore it with OpenTodo itself (it must be stopped):\n"
            "  docker compose stop opentodo\n"
            f'  docker compose run --rm --no-deps -v "$PWD/backups/{root.name}/{DIR}/{found[-1].name}:/restore/archive:ro" '
            "opentodo restore /restore/archive\n"
            "  docker compose start opentodo")


README = """OpenTodo's data
===============
<archive> is a backup of the OpenTodo of this installation (Compose profile "opentodo"), made by Docs together with
this set, in OpenTodo's own backup format: a plain tar (`tar -tf <archive>` lists it) with manifest.json (format
opentodo-backup, sizes and SHA-256 of every entry), opentodo.db (a consistent copy of the SQLite database, readable
with any SQLite tool), push_vapid.pem (the web push key, when there is one), attachments/ and avatars/.
Not in it, as in OpenTodo's own backups: secrets/ (backup destination credentials, the assistant's keys).

Restore it with OpenTodo itself, while it is stopped; it checks every entry first, keeps the current database as
opentodo.db.pre-restore-<time> and gives the database a new log generation, so the devices hand back what they hold:

  docker compose stop opentodo
  docker compose run --rm --no-deps -v "$PWD/backups/<set>/opentodo/<archive>:/restore/archive:ro" opentodo restore /restore/archive
  docker compose start opentodo
"""
