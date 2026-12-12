"""The readable backup set is complete (decided for the first release): every table with user data is in data/, and
the restore from the set without a database copy (PostgreSQL) brings every table back – row counts and every value
compared per table, on SQLite and PostgreSQL. People sign in with their passwords afterwards; nothing secret is in
clear text in the set."""
import json
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import Boolean, Date, DateTime, Integer, Numeric, func, insert, select, text

from test_backup_learned import _learn_everything
from test_groups import login


def _fill_empty_tables(session) -> None:
    """Every table gets at least one row: the ones the flows above did not fill get a synthetic row (foreign keys point
    to existing rows)."""
    from app import backup_tables
    for t in backup_tables.tables():
        if session.scalar(select(func.count()).select_from(t)):
            continue
        row = {}
        for c in t.columns:
            if c.primary_key and isinstance(c.type, Integer) and c.autoincrement in (True, "auto"):
                continue
            fk = next(iter(c.foreign_keys), None)
            if fk is not None:
                row[c.name] = session.execute(select(fk.column).limit(1)).scalar()
            elif c.nullable and not c.primary_key:
                continue
            elif isinstance(c.type, Boolean):
                row[c.name] = False
            elif isinstance(c.type, Integer):
                row[c.name] = 1
            elif isinstance(c.type, Numeric):
                row[c.name] = Decimal("12.50")
            elif isinstance(c.type, DateTime):
                row[c.name] = datetime(2026, 12, 1, 8, 30, tzinfo=timezone.utc)
            elif isinstance(c.type, Date):
                row[c.name] = date(2026, 12, 1)
            elif c.type.__class__.__name__ == "JSON":
                row[c.name] = {"x": 1}
            else:
                row[c.name] = f"{t.name}-{c.name}"[: getattr(c.type, "length", None) or 60]
        session.execute(insert(t).values(**row))
    session.commit()


def _snapshot(tmp) -> dict:
    from app import backup_tables, db
    with db.SessionLocal() as s:
        backup_tables.dump(s, tmp)
    return {t.name: {backup_tables._pk(t, r): r for r in backup_tables._read(tmp, t)} for t in backup_tables.tables()}


@pytest.mark.parametrize("path", ["database_copy", "docs_json"])
def test_every_table_comes_back(client, people, tmp_path, monkeypatch, path):
    from app import backup, backup_tables, db, importer, notify
    from app.config import settings
    if path == "database_copy" and not settings.is_sqlite:
        pytest.skip("the database copy exists for SQLite only")
    state = backup_tables.RestoreState()
    _learn_everything(client, people, tmp_path, monkeypatch)
    login(client, "me")
    with db.SessionLocal() as s:
        s.add(notify.Channel(user_id=people["anna"], kind="ntfy", name="Handy", config={"url": "https://ntfy.example.org/docs", "token": "tk-very-secret-123"}))
        s.execute(text("UPDATE app_user SET must_change_password = :t WHERE login = 'carol'"), {"t": True})
        s.commit()
        _fill_empty_tables(s)
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post("/api/v1/backups", json={"label": ""}).json()["name"]
    before = {t.name: {backup_tables._pk(t, r): r for r in backup_tables._read(root / "data", t)} for t in backup_tables.tables()}  # what the set holds
    empty = [name for name, rows in before.items() if not rows]
    assert empty == [], empty  # the test covers every table
    meta = json.loads((root / "docs.json").read_text())
    assert set(meta["tables"]) == set(before), set(meta["tables"]) ^ set(before)
    assert {k: (meta["tables"][k], len(v)) for k, v in before.items() if meta["tables"][k] != len(v)} == {}
    assert set(backup_tables.EXCLUDED) & set(meta["tables"]) == set()
    set_text = "".join(p.read_text(errors="ignore") for p in root.rglob("*.json"))
    assert "tk-very-secret-123" not in set_text and "intake_codes" not in set_text  # secrets encrypted, tokens left out
    # an empty second installation
    url = settings.database_url
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    if path == "database_copy":
        monkeypatch.setattr(settings, "database_url", f"sqlite:///{other / 'docs.sqlite3'}")
        backup.restore(root)
    else:
        if settings.is_sqlite:
            url = f"sqlite:///{other / 'docs.sqlite3'}"
        else:
            from conftest import database_url
            url = database_url(tmp_path)
        monkeypatch.setattr(settings, "database_url", url)
        from app.main import create_app
        monkeypatch.setenv("DOCS_ADMIN_LOGIN", "me")  # as in .env of a new server with sign-in
        monkeypatch.setenv("DOCS_ADMIN_PASSWORD", "new-server-admin-pw")
        create_app(url, jobs=False)  # started once before the restore, as compose does: built-in rows under their own ids
        with db.SessionLocal() as s:
            source = importer.DocsBackup(root)
            res = importer.run(s, source, keep_ids=True)
            assert res.errors == [], res.errors
        state = source.state
        assert {"app_user", "space", "tag", "doc_type", "object_kind"} <= set(state.ids), state.ids  # matched, not skipped
        # rows of the set matched to the ones this installation made: compare under the id here
        by = {t.name: t for t in backup_tables.tables()}

        def here(name: str, r: dict) -> dict:
            r = backup_tables.translate(by[name], r, state)
            return {**r, "id": state.ids[name].get(r["id"], r["id"])} if name in state.ids else r
        before = {name: {backup_tables._pk(by[name], r): r for r in (here(name, r) for r in rows.values())} for name, rows in before.items()}
    after = _snapshot(tmp_path / "after")
    volatile = {"app_user": {"sessions_valid_since"}}
    kept = {(name, (here,)) for name in ("app_user", "space") for here in state.ids.get(name, {}).values()}  # stay as they are here
    for name, rows in before.items():
        got = after[name]
        if name == "audit_log":  # the restore writes its own entries after the restored ones
            assert len(got) >= len(rows), name
        else:
            assert len(got) == len(rows), (name, sorted(set(rows) ^ set(got)))
        for key, row in rows.items():
            assert key in got, (name, key)
            if (name, key) in kept:
                continue
            skip = volatile.get(name, set())
            diff = {c: (v, got[key].get(c)) for c, v in row.items() if c not in skip and got[key].get(c) != v}
            assert not diff, (name, key, diff)
    # people sign in with their own passwords; a one-time password still has to be changed
    login(client, "anna")
    assert client.get("/api/v1/documents").status_code == 200
    with db.SessionLocal() as s:
        assert s.scalar(select(func.count()).select_from(text("auth_session")).where(text("user_id IN (SELECT id FROM app_user WHERE login <> 'anna')"))) == 0
        ch = s.scalars(select(notify.Channel)).first()
        assert ch.config["token"] == "tk-very-secret-123"  # decrypted with the installation key
        assert s.execute(text("SELECT must_change_password FROM app_user WHERE login = 'carol'")).scalar()
