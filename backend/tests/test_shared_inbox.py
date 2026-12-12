"""Shared inbox of a central scanner (recipient from the address block, learned from assignments, privacy) and personal
drop folders (decision of 2026-12-11)."""
import os
from pathlib import Path

from test_core import API
from test_groups import login, titles

ANNA = "Stadtwerke Musterstadt\nHauptstr. 1, 12345 Musterstadt\n\nFrau\nAnna Schmidt\nGartenweg 3\n54321 Beispielstadt\n\nRechnung Nr. 4711\n"
FAMILY = "Versicherung AG\n\nFamilie S.\nGartenweg 3\n54321 Beispielstadt\n\nIhre Police {n}\n"
NOBODY = "Werbung GmbH\n\nAn alle Haushalte\n\nAngebot {n}\n"


def _scanner(client, tmp_path) -> tuple[str, Path]:
    folder = tmp_path / "consume" / "scanner"
    folder.mkdir(parents=True, exist_ok=True)
    src = client.post(f"{API}/sources", json={"name": "Scanner", "kind": "folder", "path": str(folder), "shared_inbox": True}).json()
    assert src["shared_inbox"] is True, src
    return src["id"], folder


def _scan(client, sid, folder, name, text):
    (folder / name).write_text(text, encoding="utf-8")
    r = client.post(f"{API}/sources/{sid}/run").json()
    assert r["documents"] == 1, r


def _inbox(client) -> list[dict]:
    sp = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    return client.get(f"{API}/documents", params={"space_id": sp}).json()["items"]


def test_sure_goes_to_the_recipient_unsure_waits_and_nobody_else_sees_it(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "a.txt", ANNA)
    _scan(client, sid, folder, "f.txt", FAMILY.format(n=1))
    # the administrator sees only the unsure one in the shared inbox, not on the own stack or in the search
    waiting = _inbox(client)
    assert [d["title"] for d in waiting] == ["f"]
    assert titles(client) == [] and client.get(f"{API}/info").json()["counts"]["shared_inbox"] == 1
    assert client.get(f"{API}/info").json()["counts"]["stack"] == 0
    # anna has hers directly
    login(client, "anna")
    assert titles(client) == ["a"]
    a = client.get(f"{API}/documents", params={"q": "4711"}).json()["items"][0]
    detail = client.get(f"{API}/documents/{a['id']}").json()
    assert detail["suggestions"]["_recipient"]["sure"] and detail["suggestions"]["_recipient"]["name"] == "Anna Schmidt"
    # bob (no administrator, default setting) never sees the unassigned document anywhere
    login(client, "bob")
    assert titles(client) == [] and "shared_inbox" not in client.get(f"{API}/info").json()["counts"]
    assert client.get(f"{API}/documents/{waiting[0]['id']}").status_code == 404
    assert client.get(f"{API}/documents/{waiting[0]['id']}/original").status_code == 404
    assert client.get(f"{API}/documents", params={"space_id": waiting[0].get("space_id") or "x"}).json()["items"] == []
    assert client.post(f"{API}/ask", json={"question": "Police Versicherung"}).json()["sources"] == []
    assert all(e["document_id"] != waiting[0]["id"] for e in client.get(f"{API}/audit").json()["items"])
    assert client.get(f"{API}/shared-inbox/recipients").status_code == 403
    assert client.post(f"{API}/shared-inbox/{waiting[0]['id']}/assign", json={"space_id": "x"}).status_code == 404
    assert all(s["kind"] != "inbox" for s in login(client, "bob")["spaces"])
    login(client, "anna")
    assert client.get(f"{API}/documents/{waiting[0]['id']}").status_code == 404


def test_assign_teaches_and_wrong_recipient_unteaches(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "f1.txt", FAMILY.format(n=1))
    doc = _inbox(client)[0]
    rec = client.get(f"{API}/documents/{doc['id']}").json()["suggestions"]["_recipient"]
    assert rec["sure"] is False
    targets = {r["name"]: r for r in client.get(f"{API}/shared-inbox/recipients").json()["items"]}
    assert {"Anna Schmidt", "Bob Meier", "Carol Weber", "Admin"} <= set(targets)
    assert client.post(f"{API}/shared-inbox/{doc['id']}/assign", json={"space_id": "nope"}).status_code == 400
    r = client.post(f"{API}/shared-inbox/{doc['id']}/assign", json={"space_id": targets["Anna Schmidt"]["space_id"]}).json()
    assert r["learned"] == ["familie s"]
    assert _inbox(client) == [] and client.get(f"{API}/documents/{doc['id']}").status_code == 404  # gone for the admin
    # one assignment makes anna the first candidate, not yet sure (H1, third review)
    _scan(client, sid, folder, "f2.txt", FAMILY.format(n=2))
    waiting = _inbox(client)
    rec = client.get(f"{API}/documents/{waiting[0]['id']}").json()["suggestions"]["_recipient"]
    assert [d["title"] for d in waiting] == ["f2"] and rec["sure"] is False and rec["name"] == "Anna Schmidt"
    client.post(f"{API}/shared-inbox/{waiting[0]['id']}/assign", json={"space_id": targets["Anna Schmidt"]["space_id"]})
    # after the second identical assignment the next letter written the same way goes to anna directly
    _scan(client, sid, folder, "f2b.txt", FAMILY.format(n=22))
    assert _inbox(client) == []
    login(client, "anna")
    assert titles(client) == ["f1", "f2", "f2b"]
    # anna: wrong recipient, back to the shared inbox; such letters are no longer sure for anna
    f2 = next(d for d in client.get(f"{API}/documents").json()["items"] if d["title"] == "f2b")
    assert client.post(f"{API}/shared-inbox/{f2['id']}/return").status_code == 200
    assert titles(client) == ["f1", "f2"]
    login(client, "bob")  # bob cannot send anna's document anywhere
    assert client.post(f"{API}/shared-inbox/{f2['id']}/return").status_code == 404
    login(client, "me")
    assert [d["title"] for d in _inbox(client)] == ["f2b"]
    _scan(client, sid, folder, "f3.txt", FAMILY.format(n=3))
    assert sorted(d["title"] for d in _inbox(client)) == ["f2b", "f3"]
    # assigning an already assigned document is refused
    login(client, "anna")
    f1 = client.get(f"{API}/documents").json()["items"][0]
    assert client.post(f"{API}/shared-inbox/{f1['id']}/assign", json={"space_id": targets["Bob Meier"]["space_id"]}).json()["code"] == "not_in_shared_inbox"


def test_inbox_for_all_members_and_agents_only_propose(client, people, tmp_path):
    from test_security import _agent_token
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "n.txt", NOBODY.format(n=1))
    assert client.get(f"{API}/scan-settings").json()["inbox_visibility"] == "admins"
    client.post(f"{API}/scan-settings", json={"inbox_visibility": "all", "personal_folders": False})
    login(client, "bob")
    assert client.get(f"{API}/scan-settings").status_code == 403
    assert client.get(f"{API}/info").json()["counts"]["shared_inbox"] == 1
    me_bob = login(client, "bob")
    inbox = next(s for s in me_bob["spaces"] if s["kind"] == "inbox")
    doc = client.get(f"{API}/documents", params={"space_id": inbox["id"]}).json()["items"][0]
    carol = next(r for r in client.get(f"{API}/shared-inbox/recipients").json()["items"] if r["name"] == "Carol Weber")
    # an agent of bob only proposes the assignment
    p = client.post(f"{API}/shared-inbox/{doc['id']}/assign", json={"space_id": carol["space_id"]}, headers=_agent_token(people["bob"])).json()
    assert p["status"] == "open"
    assert client.post(f"{API}/proposals/{p['id']}/decide", json={"accept": True}).json()["status"] == "done"
    login(client, "carol")
    assert titles(client) == ["n"]
    # sharing the inbox like a space is refused: visibility is the setting
    login(client, "me")
    assert client.post(f"{API}/spaces/{inbox['id']}/members", json={"user_id": people["bob"], "access": "read"}).json()["code"] == "shared_inbox"


# --- personal drop folders -----------------------------------------------------------------------------------------

def _run_personal():
    from app import db, routing
    with db.SessionLocal() as s:
        return routing.run_personal(s)


def test_personal_drop_folders(client, people, tmp_path):
    root = tmp_path / "consume"
    login(client, "me")
    assert login(client, "anna").get("drop_folder") is None  # off by default
    login(client, "me")
    out = client.post(f"{API}/scan-settings", json={"inbox_visibility": "admins", "personal_folders": True}).json()
    assert out["personal_folders"] and out["personal_root"] == str(root.resolve() / "personal")
    for who in ("me", "anna", "bob", "carol"):
        assert (root / "personal" / who).is_dir()
    dave = client.post(f"{API}/users", json={"name": "Dave", "login": "dave"}).json()  # new people get theirs at once
    assert (root / "personal" / "dave").is_dir()
    # a folder source can never point into the personal folders
    r = client.post(f"{API}/sources", json={"name": "X", "kind": "folder", "path": str(root / "personal" / "anna")})
    assert r.json()["code"] == "personal_folder"
    me_anna = login(client, "anna")
    assert me_anna["drop_folder"] == str((root / "personal" / "anna").resolve())
    (root / "personal" / "anna" / "Steuer").mkdir()
    (root / "personal" / "anna" / "Steuer" / "beleg.txt").write_text("Spendenquittung 2026")
    (root / "personal" / "carol" / "c.txt").write_text("Carols Brief")
    os.symlink(root / "personal" / "carol" / "c.txt", root / "personal" / "anna" / "link.txt")  # links are never followed
    # bob's folder replaced by a link to anna's: refused, nothing read twice or into the wrong space
    (root / "personal" / "bob").rmdir()
    os.symlink(root / "personal" / "anna", root / "personal" / "bob")
    login(client, "me")
    client.post(f"{API}/users", json={"id": people["carol"], "name": "Carol Weber", "login": "carol", "active": False})
    totals = _run_personal()
    assert totals["documents"] == 1
    login(client, "anna")
    docs = client.get(f"{API}/documents").json()["items"]
    assert [d["title"] for d in docs] == ["beleg"] and [t["name"] for t in docs[0]["tags"]] == ["Steuer"]
    assert (root / "personal" / "anna" / "Docs-abgelegt" / "Steuer" / "beleg.txt").is_file()
    assert (root / "personal" / "carol" / "c.txt").is_file()  # a deactivated person's folder is ignored
    login(client, "bob")
    assert titles(client) == [] and login(client, "bob")["drop_folder"] is None
    login(client, "me")
    assert titles(client) == []
    assert dave["id"]


def test_a_source_on_the_whole_consume_root_skips_personal_folders(client, people, tmp_path):
    root = tmp_path / "consume"
    login(client, "me")
    client.post(f"{API}/scan-settings", json={"inbox_visibility": "admins", "personal_folders": True})
    (root / "personal" / "anna" / "privat.txt").write_text("Annas Privates")
    (root / "oben.txt").write_text("Oben")
    src = client.post(f"{API}/sources", json={"name": "Alles", "kind": "folder", "path": str(root), "after": "keep"}).json()
    r = client.post(f"{API}/sources/{src['id']}/run").json()
    assert r["documents"] == 1 and titles(client) == ["oben"]
    assert (root / "personal" / "anna" / "privat.txt").is_file()
