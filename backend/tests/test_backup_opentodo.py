"""OpenTodo's data in a backup set (Compose profile `opentodo`, DOCS_BACKUP_OPENTODO): a consistent copy of its SQLite
database while it runs (WAL not yet checkpointed), its push key, attachments and profile pictures, in OpenTodo's own
backup format (manifest first, database second, sizes and SHA-256), never its secrets; the set's checksums and verify()
cover it; switched off and missing cases. A temporary SQLite file stands in for OpenTodo; invented data only."""
import hashlib
import json
import sqlite3
import tarfile

import pytest

API = "/api/v1"


@pytest.fixture()
def otdata(tmp_path, monkeypatch):
    """An OpenTodo data folder as its image writes it, with a server connection that is still open (WAL mode)."""
    d = tmp_path / "opentodo-data"
    (d / "attachments" / "9f").mkdir(parents=True)
    (d / "avatars").mkdir()
    (d / "secrets").mkdir()
    (d / "backups").mkdir()
    (d / "tmp").mkdir()
    (d / "attachments" / "9f" / "9f2c41d0-0000-4000-8000-000000000001").write_bytes(b"%PDF-1.7 attachment")
    (d / "attachments" / "9f" / "not an attachment.txt").write_text("skip")
    (d / "avatars" / "u-1.jpg").write_bytes(b"\xff\xd8\xff avatar")
    (d / "push_vapid.pem").write_text("-----BEGIN EC PRIVATE KEY-----\nexample\n-----END EC PRIVATE KEY-----\n")
    (d / "secrets" / "backup.json").write_text('{"passphrase": "never in a backup"}')
    (d / "backups" / "opentodo-20261201-030000-4f1c0a9e.tar").write_bytes(b"older archive")
    (d / "opentodo.lock").write_text("")
    con = sqlite3.connect(d / "opentodo.db", isolation_level=None)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA wal_autocheckpoint=0")  # everything below stays in the WAL file
    con.execute("PRAGMA user_version=42")
    con.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL DEFAULT 0)")
    con.execute("INSERT INTO settings(key, value) VALUES ('generation', '4f1c0a9e2b7d4c55a1e0f3b2c8d9e7f6')")
    con.execute("CREATE TABLE tasks (id TEXT PRIMARY KEY, title TEXT)")
    con.executemany("INSERT INTO tasks VALUES (?, ?)", [(f"t{i}", f"Aufgabe {i}") for i in range(500)])
    assert (d / "opentodo.db-wal").stat().st_size > 0
    monkeypatch.setenv("DOCS_OPENTODO_DATA_DIR", str(d))
    monkeypatch.delenv("DOCS_BACKUP_OPENTODO", raising=False)
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    yield d
    con.close()


def _make(client, tmp_path, label: str = "") -> tuple:
    r = client.post(f"{API}/backups", json={"label": label})
    assert r.status_code == 200, r.text
    return tmp_path / "backups" / r.json()["name"], r.json()


def test_part_in_opentodo_format(client, otdata, tmp_path):
    from app import backup
    root, out = _make(client, tmp_path)
    archives = sorted((root / "opentodo").glob("opentodo-*.tar"))
    assert len(archives) == 1 and archives[0].name.endswith("-4f1c0a9e.tar")
    assert out["opentodo"] == f"opentodo/{archives[0].name}"
    data = json.loads((root / "docs.json").read_text())
    assert data["opentodo"]["archive"] == out["opentodo"] and data["opentodo"]["schema"] == 42 and not data.get("problems")
    with tarfile.open(archives[0]) as tar:
        names = tar.getnames()
        assert names[:2] == ["manifest.json", "opentodo.db"]  # what OpenTodo's restore reads first
        assert set(names) == {"manifest.json", "opentodo.db", "push_vapid.pem", "attachments/9f/9f2c41d0-0000-4000-8000-000000000001",
                              "avatars/u-1.jpg"}  # never secrets/, backups/, tmp/, the lock, -wal or -shm
        manifest = json.loads(tar.extractfile("manifest.json").read())
        assert manifest["format"] == "opentodo-backup" and manifest["formatVersion"] == 1 and manifest["schemaVersion"] == 42
        assert manifest["compression"] == "none" and manifest["encrypted"] is False
        assert manifest["generation"] == "4f1c0a9e2b7d4c55a1e0f3b2c8d9e7f6" and manifest["createdAt"].endswith("Z")
        for f in manifest["files"]:
            raw = tar.extractfile(f["name"]).read()
            assert len(raw) == f["size"] and hashlib.sha256(raw).hexdigest() == f["sha256"]
        tar.extract("opentodo.db", tmp_path / "x", filter="data")
    copy = sqlite3.connect(tmp_path / "x" / "opentodo.db")
    assert copy.execute("SELECT count(*) FROM tasks").fetchone()[0] == 500  # the rows still only in OpenTodo's WAL
    assert copy.execute("PRAGMA journal_mode").fetchone()[0] == "delete"  # readable without a -wal file
    assert copy.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    copy.close()
    assert not list((root / "opentodo").glob(".snapshot*"))
    assert "secrets" not in (root / "opentodo" / "README.txt").read_text().split("Not in it")[0]
    # the set's checksums cover the part; verify() also opens the archive
    assert f"opentodo/{archives[0].name}" in (root / "checksums.sha256").read_text()
    assert backup.verify(root) == []
    hint = backup._opentodo_hint(root)
    assert hint and "opentodo restore /restore/archive" in hint[0] and archives[0].name in hint[0]


def test_tampered_archive_is_found(client, otdata, tmp_path):
    from app import backup, backup_opentodo
    root, _ = _make(client, tmp_path)
    a = backup_opentodo.archives(root)[0]
    raw = bytearray(a.read_bytes())
    i = raw.find(b"%PDF-1.7 attachment")
    raw[i] = ord("X")
    a.write_bytes(bytes(raw))
    problems = backup.verify(root)
    assert any("changed" in p and "opentodo/" in p for p in problems)
    assert any("attachments/9f/" in p for p in backup_opentodo.verify(root))


def test_switched_off_and_missing(client, otdata, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_BACKUP_OPENTODO", "0")
    root, out = _make(client, tmp_path, "s1")
    assert out["opentodo"] is None and not (root / "opentodo").exists()
    # auto: no OpenTodo database in the volume (profile not used) – no part, no problem
    monkeypatch.delenv("DOCS_BACKUP_OPENTODO")
    monkeypatch.setenv("DOCS_OPENTODO_DATA_DIR", str(tmp_path / "empty"))
    (tmp_path / "empty").mkdir()
    root, out = _make(client, tmp_path, "s2")
    assert out["opentodo"] is None and not out["problems"]
    # on: the missing database is a problem of the set
    monkeypatch.setenv("DOCS_BACKUP_OPENTODO", "1")
    root, out = _make(client, tmp_path, "s3")
    assert out["opentodo"] is None and any(p.startswith("OpenTodo:") for p in out["problems"])


def test_stopped_opentodo_is_read_as_immutable(tmp_path, monkeypatch):
    """On the read-only mount a stopped OpenTodo has no -wal/-shm and SQLite may not create them: the plain read-only
    open fails there (checked by hand with a read-only bind mount), so the file is opened as immutable – but never while
    a -wal file exists (OpenTodo runs, or crashed with changes in it)."""
    from app import backup_opentodo
    db = tmp_path / "opentodo.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t (x)")
    con.execute("INSERT INTO t VALUES (1)")
    con.commit()
    con.close()
    real = sqlite3.connect
    seen = []

    def connect(database, *a, **k):
        seen.append(database)
        if "immutable=1" not in str(database):
            raise sqlite3.OperationalError("unable to open database file")
        return real(database, *a, **k)
    monkeypatch.setattr(backup_opentodo.sqlite3, "connect", connect)
    assert backup_opentodo._open_ro(db).execute("SELECT x FROM t").fetchone() == (1,)
    assert seen[-1].endswith("?mode=ro&immutable=1")
    db.with_name("opentodo.db-wal").write_bytes(b"")
    with pytest.raises(sqlite3.OperationalError):
        backup_opentodo._open_ro(db)
