"""Scheduled backups (full, differential, rolling), integrity runs, restore from docs.json."""
import json
from datetime import datetime

import pytest

from conftest import pdf_with_text
from test_core import API, upload


class Clock:
    """Lets each run have its own time (set names are made from the clock)."""

    def __init__(self, start: datetime):
        self.t = start

    def now(self, tz=None):
        return self.t

    def __call__(self, *a, **k):  # datetime(...) still works
        return datetime(*a, **k)


@pytest.fixture()
def clock(monkeypatch):
    import app.backup as backup_mod
    c = Clock(datetime(2026, 12, 7, 2, 30))

    class FakeDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return c.t
    monkeypatch.setattr(backup_mod, "datetime", FakeDateTime)
    return c


def test_schedule_slots():
    from app import schedule
    now = datetime(2026, 12, 11, 1, 0)  # Friday 01:00
    assert schedule.last_slot("daily", "02:30", now) == datetime(2026, 12, 10, 2, 30)
    assert schedule.last_slot("weekly", "02:30", now, weekday=6) == datetime(2026, 12, 6, 2, 30)
    assert schedule.last_slot("monthly", "02:30", now, day=15) == datetime(2026, 11, 15, 2, 30)
    assert schedule.due("daily", "02:30", "2026-12-10T02:00:00", now)
    assert not schedule.due("daily", "02:30", "2026-12-10T02:31:00", now)
    assert schedule.next_slot("daily", "02:30", now) == datetime(2026, 12, 11, 2, 30)


def test_full_then_differential_then_rolling(client, tmp_path, monkeypatch, clock):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    from app import backup, backup_plan, db
    upload(client, "a.pdf", pdf_with_text("Rechnung A"))
    r = client.put(f"{API}/backups/plan", json={"enabled": True, "mode": "differential", "full_every": "weekly", "keep_full": 1}).json()
    assert r["enabled"] and r["next_run"]

    def run_at(t):
        clock.t = t
        with db.SessionLocal() as s:
            out = backup_plan.run(s, now=t)
            s.commit()
        assert out.get("last_error") is None, out
        return out["last_set"]

    full1 = run_at(datetime(2026, 12, 7, 2, 30))  # Monday: first run is full
    assert full1.endswith("_full")
    upload(client, "b.pdf", pdf_with_text("Rechnung B"))
    diff1 = run_at(datetime(2026, 12, 8, 2, 30))  # same week: differential
    assert diff1.endswith("_diff")
    root = tmp_path / "backups" / diff1
    data = json.loads((root / "docs.json").read_text())
    assert data["backup"] == {"kind": "differential", "base": full1} and len(data["documents"]) == 2
    copied = [p for p in (root / "files").rglob("*") if p.is_file()]
    assert len(copied) == 1 and "b" in copied[0].name  # only the new file
    assert backup.verify(root) == []
    # a manual set is never removed by retention
    client.post(f"{API}/backups", json={"label": "by hand"})
    full2 = run_at(datetime(2026, 12, 14, 2, 30))  # next week: full again; keep_full=1 removes the older pair
    assert full2.endswith("_full")
    names = sorted(p.name for p in (tmp_path / "backups").iterdir() if not p.name.startswith("."))
    assert full1 not in names and diff1 not in names and full2 in names
    assert any(n.endswith("_by hand") for n in names)


def test_integrity_finds_changes_and_pauses_retention(client, tmp_path, monkeypatch, clock):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    from app import backup_plan, db
    from app import models as m
    d = upload(client, "a.pdf", pdf_with_text("Rechnung A"))
    ok = client.post(f"{API}/integrity/run").json()
    assert ok["problems"] == [] and ok["files"] >= 1 and ok["last_ok"]
    client.put(f"{API}/backups/plan", json={"enabled": True, "mode": "full", "keep_full": 1})
    with db.SessionLocal() as s:
        clock.t = datetime(2026, 12, 7, 2, 30)
        backup_plan.run(s, now=clock.t)
        s.commit()
        f = s.query(m.StoredFile).filter_by(document_id=d["id"], role="main").one()
        key = f.storage_key
    from app.config import settings
    (settings.storage_dir / key).write_bytes(b"changed on disk")
    bad = client.post(f"{API}/integrity/run").json()
    assert any(p.startswith("changed:") for p in bad["problems"])
    with db.SessionLocal() as s:
        clock.t = datetime(2026, 12, 8, 2, 30)
        out = backup_plan.run(s, now=clock.t)
        s.commit()
    assert out.get("retention_paused") and "integrity" in out["last_error"], out
    sets = [p.name for p in (tmp_path / "backups").iterdir() if p.name.endswith("_full")]
    assert len(sets) == 2  # keep_full=1, but the older good set stays while there are problems


def test_target_checks(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    assert client.post(f"{API}/backups/plan/test").json()["ok"]
    client.put(f"{API}/backups/plan", json={"target": "rclone", "rclone_remote": "nocolon"})
    r = client.post(f"{API}/backups/plan/test").json()
    assert not r["ok"]
    assert client.put(f"{API}/backups/plan", json={"target": "ftp"}).status_code == 400


def test_webdav_target_upload_list_remove(monkeypatch, tmp_path):
    import httpx
    from app import backup_plan
    store: dict[str, bytes] = {}
    dirs: set[str] = set()

    def fake(method, url, **kw):
        path = httpx.URL(url).path
        if method == "MKCOL":
            dirs.add(path.rstrip("/"))
            return httpx.Response(201)
        if method == "PUT":
            store[path] = kw["content"]
            return httpx.Response(201)
        if method == "DELETE":
            for k in [k for k in store if k.startswith(path)]:
                del store[k]
            dirs.discard(path.rstrip("/"))
            return httpx.Response(204)
        if method == "PROPFIND":
            names = sorted({d.split("/")[-1] for d in dirs if d.count("/") == 3})
            body = "".join(f"<d:response><d:href>/dav/docs/{n}/</d:href></d:response>" for n in names)
            return httpx.Response(207, content=f'<d:multistatus xmlns:d="DAV:"><d:response><d:href>/dav/docs/</d:href></d:response>{body}</d:multistatus>'.encode())
        return httpx.Response(400)
    from app import net
    monkeypatch.setattr(net, "request", lambda method, url, session=None, **kw: fake(method, url, **kw))
    root = tmp_path / "2026-12-07_023000_full"
    (root / "files" / "Me").mkdir(parents=True)
    (root / "docs.json").write_text("{}")
    (root / "files" / "Me" / "a b.pdf").write_bytes(b"%PDF")
    t = backup_plan.WebDav("https://cloud.example/dav/docs", "u", "p")
    t.upload(root)
    assert b"%PDF" in [v for k, v in store.items() if k.endswith(("a%20b.pdf", "a b.pdf"))]
    assert t.names() == ["2026-12-07_023000_full"]
    t.remove("2026-12-07_023000_full")
    assert not [k for k in store if "023000" in k]


def test_restore_rebuilds_from_docs_json(client, tmp_path, monkeypatch):
    """A set without a database copy (as with PostgreSQL) restores through the importer, keeping ids and tags."""
    import shutil
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    d = upload(client, "a.pdf", pdf_with_text("Rechnung Nr. 7 Stadtwerke"))
    client.patch(f"{API}/documents/{d['id']}", json={"title": "Strom", "doc_date": "2026-12-01"})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Haus"]})
    r = client.post(f"{API}/backups", json={"label": ""}).json()
    root = tmp_path / "backups" / r["name"]
    shutil.rmtree(root / "database", ignore_errors=True)  # SQLite only
    sums = [l for l in (root / "checksums.sha256").read_text().splitlines() if "database/" not in l]
    (root / "checksums.sha256").write_text("\n".join(sums) + "\n")
    # an empty second installation
    from app import db, importer
    from app.config import settings
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    db.init(f"sqlite:///{other / 'docs.sqlite3'}")
    from app import auth, masterdata
    with db.SessionLocal() as s:
        masterdata.seed(s)
        auth.seed(s)
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert (res.new, res.skipped, res.errors) == (1, 0, [])
        from app import models as m
        doc = s.get(m.Document, d["id"])
        assert doc.title == "Strom" and [t.name for t in doc.tags] == ["Haus"] and doc.status == "inbox"
        again = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert again.new == 0 and again.skipped == 1
