"""Everything learned is in every backup set and comes back on restore (Kristian 2026-12-11: „Mit ins Backup.“): the
SQLite database copy and the importer-based restore from docs.json; sessions and tokens never come back as valid."""
import hashlib
import json
import os
import secrets

import pytest

from test_core import API, upload
from test_groups import login
from test_review3 import SENDER_BLOCK, _teach
from test_shared_inbox import _inbox, _scan, _scanner

LETTER_B = SENDER_BLOCK.format(to="Familie B", n=99)
LETTER_AHORN = SENDER_BLOCK.format(to="Familie Ahorn", n=98)
BANK_TEXT = "Kontoauszug Girokonto Saldo Buchungen Dezember"


def _learn_everything(client, people, tmp_path, monkeypatch) -> dict:
    from test_learning import cost_letter
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    login(client, "me")
    client.post(f"{API}/inbox", json={"domain": "docs.example.com"})
    client.post(f"{API}/inbox/senders", json={"user_id": people["anna"], "own": ["anna@example.org"], "allowed": ["@stadtwerke.de"]})
    sid, folder = _scanner(client, tmp_path)
    targets = {r["name"]: r["space_id"] for r in client.get(f"{API}/shared-inbox/recipients").json()["items"]}
    for n in (1, 2):  # two assignments: "familie b" is sure for bob
        _scan(client, sid, folder, f"b{n}.txt", SENDER_BLOCK.format(to="Familie B", n=n))
        client.post(f"{API}/shared-inbox/{_inbox(client)[0]['id']}/assign", json={"space_id": targets["Bob Meier"]})
    for n in (3, 4):  # anna twice, then she sends one back: "familie ahorn" is "not anna"
        _scan(client, sid, folder, f"a{n}.txt", SENDER_BLOCK.format(to="Familie Ahorn", n=n))
        client.post(f"{API}/shared-inbox/{_inbox(client)[0]['id']}/assign", json={"space_id": targets["Anna Schmidt"]})
    login(client, "anna")
    a4 = next(d for d in client.get(f"{API}/documents").json()["items"] if d["title"] == "a4")
    assert client.post(f"{API}/shared-inbox/{a4['id']}/return").status_code == 200
    _teach(client)  # anna's space learns "Hausbank"
    for i in range(3):  # and a tag she then deletes on the Learned page
        d = upload(client, f"kfz{i}.txt", f"Autohaus Inspektion Werkstatt Bremsen Rechnung {i}".encode(), "text/plain")
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Werkstatt-Kosten"]})
    me = login(client, "anna")
    space = next(sp["id"] for sp in me["spaces"] if sp["access"] == "owner")
    entry = next(e for sp in client.get(f"{API}/learned").json()["spaces"] for e in sp["suggestions"] if e["name"] == "Werkstatt-Kosten")
    client.post(f"{API}/learned/forget", json={"space_id": space, "key": entry["key"]})
    kind = next(k["id"] for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    flat = client.post(f"{API}/objects", json={"name": "Ferienwohnung", "kind_id": kind}).json()
    for n in (1, 2, 3):  # a cost category learned from confirmed costs
        d = upload(client, f"wasser{n}.txt", cost_letter("kreiswerke", n).encode(), "text/plain")
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": [flat["tag"]]})
        cost = next(c for c in client.get(f"{API}/objects/{flat['id']}").json()["costs"] if c["document_id"] == d["id"])
        assert client.post(f"{API}/object-costs/{cost['id']}", json={"category": "water", "state": "confirmed"}).status_code == 200
    client.post(f"{API}/inbox/secret", json={"enabled": True})
    client.get(f"{API}/intake-link")
    secret = secrets.token_urlsafe(32)  # a connected desktop app: its token must not come back as valid
    assert client.post(f"{API}/devices", json={"key": hashlib.sha256(secret.encode()).hexdigest(), "name": "PC"}).status_code == 200
    assert client.post(f"{API}/device/claim", json={"secret": secret}).status_code == 200
    return {"space": space, "object": flat["id"]}


def _behaviour(space: str) -> dict:
    """How Docs decides now: recipients of letters, suggestions in anna's space, what is stored as learned."""
    from sqlalchemy import select
    from app import db, inbox, learned, masterdata, routing, suggest
    masterdata._pools.clear()
    with db.SessionLocal() as s:
        dec = {k: {x: routing.decide(s, t)[x] for x in ("name", "sure")} for k, t in (("b", LETTER_B), ("ahorn", LETTER_AHORN))}
        sug = suggest.suggest(BANK_TEXT, masterdata.pool(s, space))
        kfz = suggest.suggest("Autohaus Inspektion Werkstatt Bremsen Rechnung 9", masterdata.pool(s, space))
        cfg = inbox.settings_of(s)
        return {"decide": dec, "correspondent": (sug.get("correspondent") or {}).get("value"),
                "tags": sorted(t["name"] for t in kfz.get("tags") or []),
                "variants": sorted((v.variant, v.space_id, v.count) for v in s.scalars(select(routing.RecipientVariant))),
                "forgot": sorted(learned.forgotten(s, space).values()),  # tag ids may change; the words stay
                "own": cfg["own"], "allowed": cfg["allowed"],
                "costs": masterdata.pool(s, space)["costs"]}


def _secrets(kept: tuple[str, ...] = ()) -> dict:
    """`kept`: people the restoring installation had already (matched by login, they stay as they are there)."""
    from sqlalchemy import select
    from app import auth, db, devices, inbox, models as m
    with db.SessionLocal() as s:
        return {"sessions": len(list(s.scalars(select(auth.AuthSession)))), "intake": s.get(m.Setting, "intake_codes") is not None,
                "secret": bool(inbox.settings_of(s).get("secret")), "devices": len(list(s.scalars(select(devices.Device)))),
                "since": all(u.sessions_valid_since is not None for u in s.scalars(select(auth.User)) if u.login not in kept)}


@pytest.mark.parametrize("path", ["database_copy", "docs_json"])
def test_backup_restore_round_trip_keeps_what_was_learned(client, people, tmp_path, monkeypatch, path):
    from app import backup, db, importer
    from app.config import settings
    if path == "database_copy" and not settings.is_sqlite:
        pytest.skip("the database copy exists for SQLite only; PostgreSQL restores from docs.json")
    ids = _learn_everything(client, people, tmp_path, monkeypatch)
    before = _behaviour(ids["space"])
    assert before["decide"]["b"] == {"name": "Bob Meier", "sure": True} and before["decide"]["ahorn"]["sure"] is False
    assert before["correspondent"] == "Hausbank" and "Werkstatt-Kosten" not in before["tags"] and before["forgot"]
    assert any(c < 0 for _, _, c in before["variants"]) and before["costs"]["property"]["water"] and _secrets()["sessions"] > 0
    assert _secrets()["devices"] == 1
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    login(client, "me")
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    data = json.loads((root / "docs.json").read_text())
    assert data["learned"]["recipient_variants"] and f"learned:{ids['space']}" in data["learned"]["settings"]
    assert data["tables"]["object_cost"] == 3 and data["tables"]["docs_object"] == 1
    assert "secret" not in data["learned"]["settings"]["inbox"] and "intake_codes" not in data["learned"]["settings"]
    assert "Learned" in (root / "SPEC.md").read_text() and "learned" in (root / "README.txt").read_text()
    # an empty second installation
    url = settings.database_url
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    if path == "database_copy":
        monkeypatch.setattr(settings, "database_url", f"sqlite:///{other / 'docs.sqlite3'}")
        assert backup.restore(root) == "database and files restored"
    else:
        if settings.is_sqlite:
            url = f"sqlite:///{other / 'docs.sqlite3'}"
        else:
            from conftest import database_url
            url = database_url(tmp_path)  # PostgreSQL: the same database, wiped
        monkeypatch.setattr(settings, "database_url", url)
        from app.main import create_app
        monkeypatch.setenv("DOCS_ADMIN_LOGIN", "me")  # a new server with sign-in, started once before the restore
        monkeypatch.setenv("DOCS_ADMIN_PASSWORD", "new-server-admin-pw")
        create_app(url, jobs=False)
        with db.SessionLocal() as s:
            res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
            assert res.errors == [] and res.new == len(data["documents"]), res
    after = _behaviour(ids["space"])
    assert after == before
    sec = _secrets(kept=("me",) if path == "docs_json" else ())
    assert sec["sessions"] == 0 and not sec["intake"] and not sec["secret"] and sec["since"] and sec["devices"] == 0, sec
    assert os.path.isdir(other / "files")


def test_learned_words_do_not_depend_on_the_order_of_the_documents():
    """A restore into PostgreSQL returns the documents in another order; ties between equally frequent words must not
    decide differently then (they once made the docs.json round trip differ on PostgreSQL)."""
    from collections import Counter
    from app.masterdata import ranked
    letters = [["wasser", "postfach", "grundpreis"], ["zähler", "grundpreis", "postfach", "wasser"]]
    forward, backward = Counter(), Counter()
    for words in letters:
        forward.update(words)
    for words in reversed(letters):
        backward.update(words)
    assert forward.most_common() != backward.most_common()  # the order Counter alone would give
    assert ranked(forward) == ranked(backward) == [("grundpreis", 2), ("postfach", 2), ("wasser", 2), ("zähler", 1)]
