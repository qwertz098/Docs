"""Schema versions (third review R5): baseline on new and on prototype databases, numbered steps run once, a newer
database is refused. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import pytest
from sqlalchemy import inspect, text

from conftest import database_url


@pytest.fixture(autouse=True)
def _backups(tmp_path, monkeypatch):
    """Where the backup before the numbered steps goes (updates.backup_before_steps): never the shared default folder."""
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))


def _steps() -> list[int]:
    """The numbered steps of this Docs (1 … latest), so the tests below need no change when a step is added."""
    from app import db
    return sorted(v for v, _, _ in db.MIGRATIONS)


def _engine(tmp_path):
    from app import db
    return db.make_engine(database_url(tmp_path))


def test_new_database_gets_the_baseline(tmp_path):
    from app import auth, db, models, routing, sources  # noqa: F401
    eng = _engine(tmp_path)
    assert db.migrate(eng) == _steps()
    assert db.schema_version(eng) == _steps()[-1] and db.migrate(eng) == []
    assert not (tmp_path / "backups").exists()  # a brand-new database needs no backup
    with eng.connect() as c:
        assert c.execute(text("SELECT name FROM schema_migration")).scalar().startswith("baseline")
    eng.dispose()


def test_prototype_database_upgrades_from_the_create_all_state(tmp_path):
    from app import db
    eng = _engine(tmp_path)
    db.Base.metadata.create_all(eng)  # what the prototype made: no version table ...
    with eng.begin() as c:  # ... and a nullable column an older prototype did not have yet
        c.execute(text('ALTER TABLE "document" DROP COLUMN "destroy_after"'))
        c.execute(text("INSERT INTO setting (key, value, active) VALUES ('kept', '{\"a\": 1}', :t)"), {"t": True})
    assert "destroy_after" not in {x["name"] for x in inspect(eng).get_columns("document")}
    assert db.schema_version(eng) == 0
    assert db.migrate(eng) == _steps()
    assert "destroy_after" in {x["name"] for x in inspect(eng).get_columns("document")}
    sets = list((tmp_path / "backups").iterdir())  # the database had data: a backup set before the steps
    assert [x.name.split("_", 2)[-1] for x in sets] == [f"before-update-0-to-{_steps()[-1]}"] and (sets[0] / "docs.json").exists()
    with eng.connect() as c:
        assert c.execute(text("SELECT key FROM setting")).scalar() == "kept"  # data stays
    eng.dispose()


def test_numbered_steps_run_once_in_order_and_a_newer_database_is_refused(tmp_path, monkeypatch):
    from app import db
    eng = _engine(tmp_path)
    db.migrate(eng)
    calls = []
    a, b = _steps()[-1] + 1, _steps()[-1] + 2

    def step_a(conn):
        calls.append(a)
        conn.execute(text("UPDATE setting SET active = :f WHERE key = 'x'"), {"f": False})

    def step_b(conn):
        calls.append(b)
    known = list(db.MIGRATIONS)
    monkeypatch.setattr(db, "MIGRATIONS", [*known, (b, "b", step_b), (a, "a", step_a)])
    assert db.migrate(eng) == [a, b] and calls == [a, b]
    assert db.migrate(eng) == [] and calls == [a, b]
    assert db.schema_version(eng) == b
    monkeypatch.setattr(db, "MIGRATIONS", known)  # an older Docs on this database
    with pytest.raises(RuntimeError, match=f"schema version {b}"):
        db.migrate(eng)
    eng.dispose()


def test_a_failing_step_changes_nothing(tmp_path, monkeypatch):
    from app import db
    eng = _engine(tmp_path)
    db.migrate(eng)

    def broken(conn):
        conn.execute(text("INSERT INTO setting (key, value, active) VALUES ('half', '{}', :t)"), {"t": True})
        raise ValueError("step failed")
    latest = _steps()[-1]
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, (latest + 1, "broken", broken)])
    with pytest.raises(ValueError):
        db.migrate(eng)
    assert db.schema_version(eng) == latest
    with eng.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM setting WHERE key = 'half'")).scalar() == 0
    eng.dispose()


# --- step 2: contracts and accounts left Docs (2026-12-12) -------------------------------------------------------------

def _old_tables():
    """The tables of 0.1.0 before contracts and accounts left Docs (as banking.py and contracts.py made them)."""
    from sqlalchemy import JSON, Column, Date, DateTime, ForeignKey, Integer, MetaData, Numeric, String, Table, Text
    meta = MetaData()
    Table("document", meta, Column("id", String(36), primary_key=True))  # only what the foreign keys need; not created here
    Table("bank_account", meta, Column("id", String(36), primary_key=True), Column("space_id", String(36)), Column("name", String(120)),
          Column("iban", String(34)), Column("bic", String(11)), Column("holder", String(70)), Column("currency", String(3)),
          Column("csv_mapping", JSON))
    Table("bank_txn", meta, Column("id", String(36), primary_key=True), Column("account_id", ForeignKey("bank_account.id", ondelete="CASCADE")),
          Column("booking_date", Date), Column("value_date", Date), Column("amount", Numeric(14, 2)), Column("currency", String(3)),
          Column("name", String(140)), Column("iban", String(34)), Column("purpose", Text), Column("reference", String(140)),
          Column("statement_doc_id", String(36)), Column("status", String(10)), Column("fingerprint", String(64)))
    Table("payment_link", meta, Column("id", String(36), primary_key=True), Column("txn_id", ForeignKey("bank_txn.id", ondelete="CASCADE")),
          Column("document_id", ForeignKey("document.id", ondelete="CASCADE")), Column("state", String(10)), Column("score", Integer),
          Column("reasons", JSON), Column("created_at", DateTime(timezone=True)), Column("decided_by", String(120)))
    Table("transfer_batch", meta, Column("id", String(36), primary_key=True), Column("account_id", ForeignKey("bank_account.id", ondelete="CASCADE")),
          Column("created_at", DateTime(timezone=True)), Column("created_by", String(120)), Column("execution_date", Date),
          Column("version", String(20)), Column("items", JSON), Column("total", Numeric(14, 2)), Column("filename", String(120)), Column("xml", Text))
    Table("contract", meta, Column("id", String(36), primary_key=True), Column("space_id", String(36)), Column("kind", String(12)),
          Column("name", String(160)), Column("provider", String(160)), Column("number", String(80)), Column("iban", String(34)),
          Column("account_id", ForeignKey("bank_account.id", ondelete="SET NULL")), Column("amount", Numeric(14, 2)), Column("currency", String(3)),
          Column("interval", String(10)), Column("start", Date), Column("end", Date), Column("notice_until", Date), Column("note", Text),
          Column("remind_to", JSON))
    Table("contract_value", meta, Column("id", String(36), primary_key=True), Column("contract_id", ForeignKey("contract.id", ondelete="CASCADE")),
          Column("at", Date), Column("label", String(60)), Column("value", Numeric(16, 2)), Column("document_id", String(36)),
          Column("state", String(10)), Column("created_at", DateTime(timezone=True)))
    Table("contract_doc", meta, Column("contract_id", ForeignKey("contract.id", ondelete="CASCADE"), primary_key=True),
          Column("document_id", ForeignKey("document.id", ondelete="CASCADE"), primary_key=True))
    Table("contract_reminder", meta, Column("contract_id", String(36), primary_key=True), Column("what", String(40), primary_key=True),
          Column("day", Date, primary_key=True), Column("sent_at", DateTime(timezone=True)))
    return meta


def test_contracts_and_accounts_are_exported_then_dropped(tmp_path, monkeypatch):
    """A database of 0.1.0 with contracts, accounts, bookings, payments and a transfer file: step 2 writes every row to
    removed-contracts-accounts-<date>.json in the data folder and drops the tables; the next backup set carries the file."""
    import json
    from datetime import date, datetime, timezone
    from decimal import Decimal
    from app import db, models as m
    from app.config import settings
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    eng = _engine(tmp_path)
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS[:1])  # the Docs before the update
    assert db.migrate(eng) == [1]
    old = _old_tables()
    for name in ("bank_account", "bank_txn", "payment_link", "transfer_batch", "contract", "contract_value", "contract_doc", "contract_reminder"):
        old.tables[name].create(eng)
    now = datetime(2026, 12, 10, 9, 30, tzinfo=timezone.utc)
    with eng.begin() as c:
        c.execute(m.Document.__table__.insert().values(id="doc-1", title="Stromrechnung"))
        c.execute(old.tables["bank_account"].insert().values(id="acc-1", name="Giro", iban="DE89370400440532013000", currency="EUR",
                                                              csv_mapping={"delimiter": ";", "decimal": ","}))
        c.execute(old.tables["bank_txn"].insert().values(id="txn-1", account_id="acc-1", booking_date=date(2026, 12, 10), amount=Decimal("-88.20"),
                                                          currency="EUR", name="Stadtwerke", status="linked", fingerprint="f" * 64))
        c.execute(old.tables["payment_link"].insert().values(id="pl-1", txn_id="txn-1", document_id="doc-1", state="confirmed", score=90,
                                                              reasons=[{"code": "amount"}], created_at=now))
        c.execute(old.tables["transfer_batch"].insert().values(id="tb-1", account_id="acc-1", created_at=now, created_by="me",
                                                                execution_date=date(2026, 12, 14), version="pain.001.001.09", items=[{"amount": 88.2}],
                                                                total=Decimal("88.20"), filename="sammel.xml", xml="<Document/>"))
        c.execute(old.tables["contract"].insert().values(id="con-1", kind="pension", name="Riester", account_id="acc-1",
                                                          notice_until=date(2027, 1, 31), remind_to=[{"type": "group", "id": "g"}]))
        c.execute(old.tables["contract_value"].insert().values(id="cv-1", contract_id="con-1", at=date(2026, 1, 1), label="Rückkaufswert",
                                                                value=Decimal("12345.67"), state="confirmed", created_at=now))
        c.execute(old.tables["contract_doc"].insert().values(contract_id="con-1", document_id="doc-1"))
        c.execute(old.tables["contract_reminder"].insert().values(contract_id="con-1", what="Kündigungsfrist", day=date(2027, 1, 31), sent_at=now))
    monkeypatch.undo()  # the updated Docs (MIGRATIONS with step 2); the data folder again for the file
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    assert db.migrate(eng) == _steps()[1:]
    left = set(inspect(eng).get_table_names())
    assert not left & set(db.REMOVED_TABLES) and "document" in left
    files = list((tmp_path / "data").glob("removed-contracts-accounts-*.json"))
    assert len(files) == 1 and files[0].name == f"removed-contracts-accounts-{date.today().isoformat()}.json"
    out = json.loads(files[0].read_text(encoding="utf-8"))
    assert out["format"] == "docs-removed/1" and set(out["tables"]) == set(db.REMOVED_TABLES)

    def rows(table):
        t = out["tables"][table]
        return [dict(zip(t["columns"], r)) for r in t["rows"]]
    assert rows("bank_account")[0]["csv_mapping"] == {"delimiter": ";", "decimal": ","} and rows("bank_account")[0]["iban"] == "DE89370400440532013000"
    assert rows("bank_txn")[0]["amount"] == "-88.20" and rows("bank_txn")[0]["booking_date"] == "2026-12-10"
    assert rows("payment_link")[0]["reasons"] == [{"code": "amount"}] and rows("payment_link")[0]["document_id"] == "doc-1"
    assert rows("payment_link")[0]["created_at"] == "2026-12-10T09:30:00+00:00"  # with the offset, on SQLite as on PostgreSQL
    assert rows("transfer_batch")[0]["xml"] == "<Document/>" and rows("transfer_batch")[0]["items"] == [{"amount": 88.2}]
    assert rows("contract")[0]["remind_to"] == [{"type": "group", "id": "g"}] and rows("contract")[0]["notice_until"] == "2027-01-31"
    assert rows("contract_value")[0]["value"] == "12345.67" and rows("contract_doc") == [{"contract_id": "con-1", "document_id": "doc-1"}]
    assert rows("contract_reminder")[0]["what"] == "Kündigungsfrist"
    with eng.connect() as c:
        assert c.execute(text("SELECT title FROM document")).scalar() == "Stromrechnung"  # documents stay
    assert db.migrate(eng) == [] and len(list((tmp_path / "data").glob("removed-*.json"))) == 1
    eng.dispose()


def test_step_2_is_one_transaction_and_runs_again_after_a_crash(tmp_path, monkeypatch):
    """A crash after the tables were dropped and before the version was recorded leaves the database as it was (also on
    SQLite, where pysqlite commits a DROP on its own); the next start runs the step again without a second file."""
    from app import db
    from app.config import settings
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    eng = _engine(tmp_path)
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS[:1])
    db.migrate(eng)
    old = _old_tables()
    for name in ("bank_account", "contract"):
        old.tables[name].create(eng)
    with eng.begin() as c:
        c.execute(old.tables["bank_account"].insert().values(id="acc-1", name="Giro", currency="EUR"))
        c.execute(old.tables["contract"].insert().values(id="con-1", kind="pension", name="Riester"))
    real = db._remove_contracts_accounts

    def crash(conn):
        real(conn)
        raise RuntimeError("power cut before the version is recorded")
    monkeypatch.setattr(db, "MIGRATIONS", [db.MIGRATIONS[0], (2, "contracts and accounts removed", crash)])
    with pytest.raises(RuntimeError):
        db.migrate(eng)
    assert db.schema_version(eng) == 1 and inspect(eng).has_table("contract") and inspect(eng).has_table("bank_account")
    monkeypatch.undo()
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    assert db.migrate(eng) == _steps()[1:] and not inspect(eng).has_table("contract") and not inspect(eng).has_table("bank_account")
    assert len(list((tmp_path / "data").glob("removed-*.json"))) == 1
    eng.dispose()


def test_a_database_without_those_rows_gets_no_file(tmp_path, monkeypatch):
    from app import db
    from app.config import settings
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    eng = _engine(tmp_path)
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS[:1])
    db.migrate(eng)
    old = _old_tables()
    old.tables["bank_account"].create(eng)
    old.tables["contract"].create(eng)
    monkeypatch.undo()
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    assert db.migrate(eng) == _steps()[1:] and not inspect(eng).has_table("contract") and not inspect(eng).has_table("bank_account")
    assert not list(tmp_path.glob("**/removed-*.json"))
    eng.dispose()


def test_the_removed_rows_go_into_the_next_backup_set(client, tmp_path, monkeypatch):
    from app import backup
    from app.config import settings
    (settings.data_dir / "removed-contracts-accounts-2026-12-12.json").write_text('{"format": "docs-removed/1", "tables": {}}', encoding="utf-8")
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    name = client.post("/api/v1/backups", json={"label": ""}).json()["name"]
    root = tmp_path / "backups" / name
    assert (root / "removed" / "removed-contracts-accounts-2026-12-12.json").is_file()
    assert "removed/removed-contracts-accounts-2026-12-12.json" in (root / "checksums.sha256").read_text()
    assert backup.verify(root) == [] and "removed-contracts-accounts" in (root / "SPEC.md").read_text()
