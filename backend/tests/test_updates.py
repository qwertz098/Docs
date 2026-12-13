"""Safe updates (Paperless comparison no. 9), the parts besides the update test itself (test_upgrade.py): old variable
names, a brand-new database needs no backup, "What's new" once per person, and the table of short texts in step with
CHANGELOG and the seven languages."""
import json
import re
from pathlib import Path

from sqlalchemy import text

from conftest import database_url
from test_groups import login

API = "/api/v1"
ROOT = Path(__file__).resolve().parents[2]


def test_old_variable_names_warn_and_keep_working(monkeypatch):
    from app import config
    monkeypatch.setattr(config, "RENAMED", {"DOCS_OLD_NAME": "DOCS_NEW_NAME"})
    env = {"DOCS_OLD_NAME": "42", "DOCS_REMIND_DAYS": "5", "DOCS_REQUIRE_2FA": "1"}
    out = config.legacy_env(env)
    assert env["DOCS_NEW_NAME"] == "42"  # still works under the new name
    assert any("DOCS_OLD_NAME is the old name of DOCS_NEW_NAME; it still works" in w for w in out)
    assert any(w.startswith("DOCS_REMIND_DAYS is no longer read") and "Erinnern vor Fälligkeit" in w for w in out)
    assert any(w.startswith("DOCS_REQUIRE_2FA is no longer read") and "Authelia" in w for w in out)
    both = {"DOCS_OLD_NAME": "1", "DOCS_NEW_NAME": "2"}
    assert "both are set, DOCS_OLD_NAME is ignored" in config.legacy_env(both)[0] and both["DOCS_NEW_NAME"] == "2"
    assert config.legacy_env({"DOCS_DATA_DIR": "/data"}) == []


def test_old_names_are_logged_at_startup(client, monkeypatch, caplog):
    import logging
    from app import config, main
    monkeypatch.setattr(config, "ENV_WARNINGS", ["DOCS_REMIND_DAYS is no longer read: x. Remove it from .env."])
    with caplog.at_level(logging.WARNING):
        main.create_app(jobs=False)
    assert "DOCS_REMIND_DAYS is no longer read" in caplog.text


def test_a_new_database_needs_no_backup_and_tables_without_rows_count_as_new(tmp_path, monkeypatch):
    from app import db, updates
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    eng = db.make_engine(database_url(tmp_path))
    assert updates.has_data(eng) is False
    db.Base.metadata.create_all(eng)
    assert updates.has_data(eng) is False  # a first start that stopped early
    with eng.begin() as c:
        c.execute(text("INSERT INTO setting (key, value, active) VALUES ('x', '{}', :t)"), {"t": True})
    assert updates.has_data(eng) is True
    eng.dispose()


def test_whats_new_once_per_person_after_an_update(client, people, monkeypatch):
    from app import db, models as m, updates
    login(client, "anna")
    wn = client.get(f"{API}/whats-new").json()
    assert wn["show"] is False and wn["entries"] == []  # a new installation: nothing to tell
    # the installation ran 0.1.0 before; now 0.2.0 runs with a new entry
    monkeypatch.setattr(updates, "__version__", "0.2.0")
    monkeypatch.setattr(updates, "WHATS_NEW", {**updates.WHATS_NEW, "0.2.0": ["versions"], "0.3.0": ["changed"]})
    wn = client.get(f"{API}/whats-new").json()
    assert wn["show"] is True and [e["version"] for e in wn["entries"]] == ["0.2.0"] and wn["entries"][0]["keys"] == ["versions"]
    assert client.post(f"{API}/whats-new/seen").status_code == 200
    assert client.get(f"{API}/whats-new").json()["show"] is False
    login(client, "bob")  # each person once
    assert client.get(f"{API}/whats-new").json()["show"] is True
    # two updates at once: both versions, newest first
    monkeypatch.setattr(updates, "__version__", "0.3.0")
    assert [e["version"] for e in client.get(f"{API}/whats-new").json()["entries"]] == ["0.3.0", "0.2.0"]
    login(client, "anna")
    assert [e["version"] for e in client.get(f"{API}/whats-new").json()["entries"]] == ["0.3.0"]
    with db.SessionLocal() as s:
        assert s.get(m.Setting, "versions").value["first"] == "0.1.0"


def test_agents_get_whats_new_too_but_never_change_it(client):
    from app.commands import REGISTRY
    assert REGISTRY["system.whats_new"].kind == "read" and REGISTRY["system.whats_new_seen"].kind == "write"


def test_whats_new_follows_the_changelog_and_every_language():
    from app import updates
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    versions = re.findall(r"^## (\d+\.\d+\.\d+)\b", changelog, re.M)
    assert versions and set(versions) == set(updates.WHATS_NEW), "every CHANGELOG section has its short texts in updates.WHATS_NEW"
    keys = {f"wn_{k}" for ks in updates.WHATS_NEW.values() for k in ks}
    for lang in ("en", "de", "fr", "it", "es", "ja", "zh"):
        texts = json.loads((ROOT / "frontend" / "src" / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
        assert keys <= set(texts), (lang, keys - set(texts))
        assert not {k for k in texts if k.startswith("wn_")} - keys, (lang, "texts nobody shows")
