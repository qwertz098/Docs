"""Update test from 0.1.0 (Paperless comparison no. 9): a database at the baseline schema of 0.1.0 (schema version 1,
tests/data/schema-0.1.0-*.sql, made from the code of that version by tests/make_baseline_schema.py), filled with
representative data, is started with the current Docs: the backup set before the update is made, every numbered step
runs, and the data is still there – people, spaces, tags, documents with their files, own fields and history, views,
workflows, channels, reminders, proposals; contracts and accounts went to their export file (step 2).

Marker `upgrade` (part of every run; alone: pytest -m upgrade). Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on
PostgreSQL."""
import hashlib
import json
import os
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import MetaData, text

from conftest import database_url, pdf_with_text

pytestmark = pytest.mark.upgrade

DATA = Path(__file__).parent / "data"
NOW = datetime(2026, 12, 12, 9, 30, tzinfo=timezone.utc)
ADMIN, ANNA = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
SP_ADMIN, SP_ANNA, SP_FIRM = "s1000000-0000-0000-0000-000000000001", "s1000000-0000-0000-0000-000000000002", "s1000000-0000-0000-0000-000000000003"
DOC1, DOC2, DOC3 = "d1000000-0000-0000-0000-000000000001", "d1000000-0000-0000-0000-000000000002", "d1000000-0000-0000-0000-000000000003"


def _baseline(eng) -> None:
    """The tables of 0.1.0 as its create_all made them, and its version table at step 1."""
    sql = (DATA / f"schema-0.1.0-{eng.dialect.name}.sql").read_text(encoding="utf-8")
    with eng.begin() as c:
        for stmt in sql.split(";\n"):
            stmt = "\n".join(line for line in stmt.splitlines() if not line.startswith("--")).strip()
            if stmt:
                c.exec_driver_sql(stmt)
        c.exec_driver_sql("CREATE TABLE schema_migration (version INTEGER NOT NULL PRIMARY KEY, name VARCHAR(200), applied_at "
                          + ("TIMESTAMP WITH TIME ZONE" if eng.dialect.name == "postgresql" else "DATETIME") + ")")
        c.execute(text("INSERT INTO schema_migration (version, name, applied_at) VALUES (1, :n, :at)"),
                  {"n": "baseline: schema of 0.1.0 (create_all; prototype databases get their missing nullable columns)", "at": NOW})


def ins(c, table, rows) -> None:
    for row in rows:  # one by one: the rows of a table do not all name the same columns
        c.execute(table.insert().values(**row))


def _fill(eng, storage: Path) -> dict:
    """Representative rows of 0.1.0, written through the reflected old tables (values typed by each database)."""
    from app import auth
    from app.auditlog import _hash
    meta = MetaData()
    meta.reflect(eng)
    t = meta.tables
    pdf = pdf_with_text("Stadtwerke Musterstadt\nRechnung 4711\nBetrag 84,20 EUR")
    v2 = pdf_with_text("Stadtwerke Musterstadt\nRechnung 4711 korrigiert\nBetrag 80,00 EUR")
    note = "Zählerstand 12345".encode()
    files = {"f1": pdf, "f2": v2, "f3": note}
    fid = {k: f"{k}000000-0000-0000-0000-000000000000" for k in files}
    (storage / "v").mkdir(parents=True, exist_ok=True)
    for key, data in files.items():
        (storage / "v" / fid[key]).write_bytes(data)
    with eng.begin() as c:
        ins(c, t["app_user"], [
            {"id": ADMIN, "name": "Admin", "login": "me", "password_hash": auth.hash_password("admin-secret-pw"), "is_admin": True,
             "active": True, "created_at": NOW, "email": "admin@example.org", "lang": "de"},
            {"id": ANNA, "name": "Anna Schmidt", "login": "anna", "password_hash": auth.hash_password("anna-secret-pw"), "is_admin": False,
             "active": True, "created_at": NOW, "lang": "fr"}])
        ins(c, t["space"], [{"id": SP_ADMIN, "name": "Admin", "kind": "personal", "owner_id": ADMIN},
                                        {"id": SP_ANNA, "name": "Anna Schmidt", "kind": "personal", "owner_id": ANNA},
                                        {"id": SP_FIRM, "name": "Musterfirma GmbH", "kind": "entity", "owner_id": None}])
        ins(c, t["membership"], [{"space_id": SP_FIRM, "user_id": ANNA, "access": "write"}])
        ins(c, t["access_group"], [{"id": "g1", "name": "Buchhaltung", "description": "Belege", "sync": False, "created_at": NOW}])
        ins(c, t["group_member"], [{"group_id": "g1", "user_id": ANNA}])
        ins(c, t["tag"], [
            {"id": "t-paid", "name": "paid", "kind": "status", "color": "#22aa55", "matching": "none"},
            {"id": "t-strom", "name": "Strom", "kind": "label", "color": "#3366ff", "group": "Haus", "match": "Stadtwerke", "matching": "any"}])
        ins(c, t["correspondent"], [{"id": "c1", "name": "Stadtwerke Musterstadt", "match": "Stadtwerke", "matching": "any"}])
        ins(c, t["doc_type"], [{"id": "dt1", "code": "invoice", "name": "Rechnung", "matching": "auto"}])
        common = {"owner_app": "docs", "suggestions": {}, "source": "upload", "created_by": "me", "created_at": NOW, "updated_at": NOW}
        ins(c, t["document"], [
            {**common, "id": DOC1, "space_id": SP_ANNA, "title": "Stromrechnung Dezember", "status": "filed", "doc_type_id": "dt1",
             "correspondent_id": "c1", "doc_date": date(2026, 12, 1), "amount": "84.20", "currency": "EUR", "due_date": date(2026, 12, 15),
             "asn": 17, "paper_location": "Ordner 3", "destroy_after": date(2036, 12, 31), "fields": {"invoice_number": "4711", "iban": "DE02120300000000202051"},
             "text": "Stadtwerke Musterstadt Rechnung 4711", "text_source": "textlayer", "note": "Abschlag geändert"},
            {**common, "id": DOC2, "space_id": SP_FIRM, "title": "Zählerstand", "status": "inbox", "fields": {}, "text": "Zählerstand 12345",
             "text_source": "textlayer", "source": "mail"},
            {**common, "id": DOC3, "space_id": SP_ADMIN, "title": "Alter Brief im Papierkorb", "status": "filed", "fields": {},
             "deleted_at": NOW}])
        ins(c, t["document_tag"], [{"document_id": DOC1, "tag_id": "t-paid", "source": "user"},
                                               {"document_id": DOC1, "tag_id": "t-strom", "source": "rule"}])

        def sf(key, doc, version, name, ctype):
            data = files[key]
            return {"id": fid[key], "document_id": doc, "role": "main", "version": version, "filename": name, "content_type": ctype,
                    "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "storage_key": f"v/{fid[key]}",
                    "check_result": "clean", "check_detail": {"reasons": []}, "pages": 1 if ctype == "application/pdf" else None, "created_at": NOW}
        ins(c, t["stored_file"], [sf("f1", DOC1, 1, "rechnung.pdf", "application/pdf"), sf("f2", DOC1, 2, "rechnung-korrigiert.pdf", "application/pdf"),
                                              sf("f3", DOC2, 1, "zaehler.txt", "text/plain")])
        ins(c, t["saved_view"], [{"id": "v1", "name": "Strom 2026", "query": {"tags": ["Strom"], "year": 2026}, "owner_id": ANNA, "created_at": NOW}])
        ins(c, t["workflow"], [{"id": "w1", "name": "Strom erkennen", "enabled": True, "position": 9, "trigger": {"type": "added"},
                                            "conditions": [{"field": "correspondent", "op": "is", "value": "Stadtwerke Musterstadt"}],
                                            "actions": [{"type": "add_tags", "tags": ["Strom"]}], "space_id": SP_ANNA, "created_by": ANNA}])
        ins(c, t["notify_channel"], [{"id": "n1", "user_id": ANNA, "kind": "mail", "name": "Mail", "config": {"address": "anna@example.org"},
                                                  "minimal": True, "enabled": True}])
        ins(c, t["reminder"], [{"id": "r1", "document_id": DOC1, "created_by": ANNA, "day": date(2026, 12, 14), "hour": 8,
                                            "message": "Bezahlen", "recipients": [], "created_at": NOW}])
        ins(c, t["proposal"], [{"id": "p1", "command": "document.delete", "payload": {"id": DOC2}, "actor": "agent for anna (agent)",
                                            "status": "open", "created_at": NOW, "user_id": ANNA, "space_id": SP_FIRM, "document_id": DOC2}])
        ins(c, t["setting"], [{"key": "learned:" + SP_ANNA, "value": {"words": {"strom": 3}}, "active": True}])
        ins(c, t["bank_account"], [{"id": "ba1", "space_id": SP_ANNA, "name": "Giro", "iban": "DE02120300000000202051", "currency": "EUR"}])
        ins(c, t["contract"], [{"id": "k1", "space_id": SP_ANNA, "kind": "energy", "name": "Strom", "provider": "Stadtwerke Musterstadt",
                                            "account_id": "ba1", "amount": "84.20", "currency": "EUR", "interval": "monthly", "start": date(2025, 1, 1)}])
        if eng.dialect.name == "sqlite":  # 0.1.0's full-text table on SQLite (search.ensure_index, filled on every write)
            c.exec_driver_sql("CREATE VIRTUAL TABLE document_fts USING fts5(document_id UNINDEXED, title, body, tokenize='unicode61 remove_diacritics 2')")
            for doc_id, title, body in ((DOC1, "Stromrechnung Dezember", "Stadtwerke Musterstadt Rechnung 4711 Abschlag geändert Stadtwerke Musterstadt paid Strom 4711 DE02120300000000202051"),
                                        (DOC2, "Zählerstand", "Zählerstand 12345")):
                c.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:i, :t, :b)"), {"i": doc_id, "t": title, "b": body})
        prev = "0" * 64
        rows = []
        for i, (action, doc, detail) in enumerate((("upload", DOC1, {"file": "rechnung.pdf"}), ("tag", DOC1, {"add": ["paid"]}),
                                                   ("add_version", DOC1, {"version": 2})), 1):
            at = NOW.replace(microsecond=0)
            h = _hash(prev, at, "me", action, doc, detail)
            rows.append({"at": at, "actor": "me", "action": action, "document_id": doc, "detail": detail, "prev_hash": prev, "hash": h})
            prev = h
        ins(c, t["audit_log"], rows)
    return files


@pytest.fixture()
def old_database(tmp_path, monkeypatch):
    from sqlalchemy import create_engine
    from app import auth, masterdata
    from app.config import settings
    url = database_url(tmp_path)
    for key, value in (("database_url", url), ("data_dir", tmp_path), ("storage_dir", tmp_path / "files"), ("secret_key", "test-secret"),
                       ("ocr", "off"), ("auth", "local"), ("auth_insecure_cookie", True)):
        monkeypatch.setattr(settings, key, value)
    for key in ("ocr_url", "llm_url", "embed_url", "clamav_host"):
        monkeypatch.setattr(settings, key, "")
    for key in [k for k in os.environ if re.fullmatch(r"DOCS_APP_\w+_(URL|CAN_READ_TOKEN)|DOCS_ERP_\w+", k)]:
        monkeypatch.delenv(key)  # no app link from the developer's environment
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver")
    monkeypatch.setenv("DOCS_CONSUME_ROOT", str(tmp_path / "consume"))
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.delenv("DOCS_SKIP_PRE_MIGRATION_BACKUP", raising=False)
    monkeypatch.setattr(auth, "SCRYPT_N", 2 ** 12)
    masterdata._pools.clear()
    eng = create_engine(url)
    _baseline(eng)
    files = _fill(eng, tmp_path / "files")
    eng.dispose()
    return url, files, tmp_path


def _start(url):
    from fastapi.testclient import TestClient
    from app.main import create_app
    return TestClient(create_app(url, jobs=False))


def test_update_from_0_1_0_keeps_the_data(old_database):
    from app import db
    url, files, tmp = old_database
    with _start(url) as client:
        latest = max(v for v, _, _ in db.MIGRATIONS)
        assert db.LAST_MIGRATION["ran"] == [v for v, _, _ in sorted(db.MIGRATIONS, key=lambda x: x[0]) if v > 1] and db.schema_version() == latest
        # the backup set before the update: complete, with the old database's documents and files
        sets = sorted((tmp / "backups").iterdir())
        assert len(sets) == 1 and sets[0].name.endswith(f"_before-update-1-to-{latest}")
        data = json.loads((sets[0] / "docs.json").read_text(encoding="utf-8"))
        assert {d["id"] for d in data["documents"]} == {DOC1, DOC2, DOC3}
        assert sorted(f["version"] for d in data["documents"] if d["id"] == DOC1 for f in d["files"]) == [1, 2]
        from app.backup import verify
        assert verify(sets[0]) == []
        # people sign in with their old passwords
        assert client.post("/api/v1/auth/login", json={"login": "anna", "password": "anna-secret-pw"}).status_code == 200
        me = client.get("/api/v1/me").json()
        assert me["login"] == "anna" and me["name"] == "Anna Schmidt"
        d = client.get(f"/api/v1/documents/{DOC1}").json()
        assert d["title"] == "Stromrechnung Dezember" and d["status"] == "filed" and d["doc_type"] == "invoice"
        assert d["correspondent"] == "Stadtwerke Musterstadt" and d["amount"] == 84.2 and d["currency"] == "EUR"
        assert (d["doc_date"], d["due_date"], d["asn"], d["paper_location"], d["destroy_after"]) == ("2026-12-01", "2026-12-15", 17, "Ordner 3", "2036-12-31")
        assert d["fields"] == {"invoice_number": "4711", "iban": "DE02120300000000202051"} and d["note"] == "Abschlag geändert"
        assert sorted(x["name"] for x in d["tags"]) == ["Strom", "paid"]
        assert d["owner_app"] == "docs" and d["external_ref"] is None
        mains = sorted((f for f in d["files"] if f["role"] == "main"), key=lambda f: f["version"])
        assert [f["version"] for f in mains] == [1, 2]
        for f, key in zip(mains, ("f1", "f2")):  # every version bit for bit
            assert client.get(f"/api/v1/files/{f['id']}").content == files[key]
        assert [h["action"] for h in client.get("/api/v1/audit", params={"document_id": DOC1}).json()["items"]][-3:] == ["add_version", "tag", "upload"]
        # the ASN stays unique within its range after step `_asn_ranges` (on SQLite the index on (range, asn) must not
        # have followed the old column to asn_v1), and the database refuses a second 17 in the default range itself
        from sqlalchemy import inspect
        ix = {i["name"]: i["column_names"] for i in inspect(db.engine).get_indexes("document")}
        assert ix["uq_document_asn"] == ["asn_range_id", "asn"] and not any("asn_v1" in cols for cols in ix.values())
        assert client.patch(f"/api/v1/documents/{DOC2}", json={"asn": 17}).json()["code"] == "asn_taken"
        with pytest.raises(Exception), db.engine.begin() as c:
            c.execute(text("UPDATE document SET asn = 17, asn_range_id = (SELECT asn_range_id FROM document WHERE id = :a) "
                           "WHERE id = :b"), {"a": DOC1, "b": DOC2})
        # the firm's document through the membership; search finds old text
        assert client.get(f"/api/v1/documents/{DOC2}").json()["space_id"] == SP_FIRM
        assert DOC1 in [x["id"] for x in client.get("/api/v1/documents", params={"q": "Rechnung 4711"}).json()["items"]]
        assert any(v["name"] == "Strom 2026" for v in client.get("/api/v1/views").json()["items"])
        assert any(w["name"] == "Strom erkennen" and w["space_id"] == SP_ANNA for w in client.get("/api/v1/workflows").json()["items"])
        assert [x["config"].get("address") for x in client.get("/api/v1/notify/channels").json()["items"]] == ["anna@example.org"]
        assert [r["message"] for r in client.get("/api/v1/reminders", params={"document_id": DOC1}).json()["items"]] == ["Bezahlen"]
        assert [p["id"] for p in client.get("/api/v1/proposals").json()["items"]] == ["p1"]
        # "What's new" once: the installation is from before these records
        wn = client.get("/api/v1/whats-new").json()
        assert wn["show"] and wn["entries"][0]["version"] == "0.1.0"
        client.post("/api/v1/whats-new/seen")
        assert client.get("/api/v1/whats-new").json()["show"] is False
        # the administrator sees the update in the status; contracts and accounts are in their export file
        client.post("/api/v1/auth/logout")
        assert client.post("/api/v1/auth/login", json={"login": "me", "password": "admin-secret-pw"}).status_code == 200
        last = client.get("/api/v1/info").json()["last_update"]
        assert (last["from"], last["to"], last["backup"], last["skipped"]) == (1, latest, sets[0].name, False)
        assert client.get("/api/v1/whats-new").json()["show"] is True  # per person
    export = json.loads(next(tmp.glob("removed-contracts-accounts-*.json")).read_text(encoding="utf-8"))
    assert export["tables"]["contract"]["rows"][0][export["tables"]["contract"]["columns"].index("name")] == "Strom"
    db.engine.dispose()
    # a second start: nothing to do, no second backup
    with _start(url):
        assert db.LAST_MIGRATION["ran"] == [] and len(list((tmp / "backups").iterdir())) == 1
    db.engine.dispose()


def test_a_failing_backup_stops_the_update_and_the_override_skips_it(old_database, monkeypatch):
    from app import backup, db

    def broken(*a, **k):
        raise OSError("No space left on device")
    monkeypatch.setattr(backup, "create", broken)
    url, files, tmp = old_database
    with pytest.raises(RuntimeError, match="backup before the update failed: No space left on device.*DOCS_SKIP_PRE_MIGRATION_BACKUP=1"):
        _start(url)
    assert db.schema_version() == 1  # nothing changed
    with db.engine.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM contract")).scalar() == 1
    db.engine.dispose()
    monkeypatch.setenv("DOCS_SKIP_PRE_MIGRATION_BACKUP", "1")
    with _start(url) as client:
        assert db.schema_version() == max(v for v, _, _ in db.MIGRATIONS)
        assert client.post("/api/v1/auth/login", json={"login": "me", "password": "admin-secret-pw"}).status_code == 200
        last = client.get("/api/v1/info").json()["last_update"]
        assert last["skipped"] is True and last["backup"] is None
        with db.engine.connect() as c:  # Anna's personal document: not the administrator's to read
            assert c.execute(text("SELECT title FROM document WHERE id = :i"), {"i": DOC1}).scalar() == "Stromrechnung Dezember"
    db.engine.dispose()
