"""Schema versions (third review R5): baseline on new and on prototype databases, numbered steps run once, a newer
database is refused. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import pytest
from sqlalchemy import inspect, text

from conftest import database_url


def _engine(tmp_path):
    from app import db
    return db.make_engine(database_url(tmp_path))


def test_new_database_gets_the_baseline(tmp_path):
    from app import auth, db, models, routing, sources  # noqa: F401
    eng = _engine(tmp_path)
    assert db.migrate(eng) == [1]
    assert db.schema_version(eng) == 1 and db.migrate(eng) == []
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
    assert db.migrate(eng) == [1]
    assert "destroy_after" in {x["name"] for x in inspect(eng).get_columns("document")}
    with eng.connect() as c:
        assert c.execute(text("SELECT key FROM setting")).scalar() == "kept"  # data stays
    eng.dispose()


def test_numbered_steps_run_once_in_order_and_a_newer_database_is_refused(tmp_path, monkeypatch):
    from app import db
    eng = _engine(tmp_path)
    db.migrate(eng)
    calls = []

    def step2(conn):
        calls.append(2)
        conn.execute(text("UPDATE setting SET active = :f WHERE key = 'x'"), {"f": False})

    def step3(conn):
        calls.append(3)
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, (3, "three", step3), (2, "two", step2)])
    assert db.migrate(eng) == [2, 3] and calls == [2, 3]
    assert db.migrate(eng) == [] and calls == [2, 3]
    assert db.schema_version(eng) == 3
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS[:1])  # an older Docs on this database
    with pytest.raises(RuntimeError, match="schema version 3"):
        db.migrate(eng)
    eng.dispose()


def test_a_failing_step_changes_nothing(tmp_path, monkeypatch):
    from app import db
    eng = _engine(tmp_path)
    db.migrate(eng)

    def broken(conn):
        conn.execute(text("INSERT INTO setting (key, value, active) VALUES ('half', '{}', :t)"), {"t": True})
        raise ValueError("step failed")
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, (2, "broken", broken)])
    with pytest.raises(ValueError):
        db.migrate(eng)
    assert db.schema_version(eng) == 1
    with eng.connect() as c:
        assert c.execute(text("SELECT COUNT(*) FROM setting WHERE key = 'half'")).scalar() == 0
    eng.dispose()
