"""Groups with rights (decision of 2026-12-11): a group gets read or write on spaces like a person, its members inherit
it, the highest right counts, and a removal counts at once everywhere rights are computed."""
import io
import zipfile

from fastapi.testclient import TestClient

from test_core import API, upload


def login(client, who):
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": who, "password": "admin-secret-pw" if who == "me" else f"{who}-secret-pw"})
    assert r.status_code == 200, r.text
    return r.json()


def titles(client, **params):
    return sorted(d["title"] for d in client.get(f"{API}/documents", params=params).json()["items"])


def _export_names(client) -> list[str]:
    r = client.get(f"{API}/export")
    assert r.status_code == 200
    return [n for n in zipfile.ZipFile(io.BytesIO(r.content)).namelist() if "vertrag" in n.lower()]


def test_group_rights_inherit_max_and_removal_counts_at_once(client, people):
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    doc = upload(client, "vertrag.txt", b"Firmenvertrag Inhalt", "text/plain")
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    g = client.post(f"{API}/groups", json={"name": "Buchhaltung", "description": "Rechnungen"}).json()
    assert client.post(f"{API}/groups", json={"name": "buchhaltung"}).status_code == 409  # unique, case does not matter
    assert client.post(f"{API}/groups", json={"name": "docs-admins"}).json()["code"] == "reserved"
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    r = client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "read"}).json()
    assert r["groups"] == [{"group_id": g["id"], "name": "Buchhaltung", "access": "read"}]
    assert [e["name"] for e in client.get(f"{API}/groups").json()["entities"]] == ["Firma"]
    full = client.get(f"{API}/groups").json()["items"][0]
    assert [m["name"] for m in full["members"]] == ["Bob Meier"] and full["spaces"][0]["access"] == "read"
    # bob reads through the group, but may not write
    me_bob = login(client, "bob")
    assert {s["name"]: s["access"] for s in me_bob["spaces"]}["Firma"] == "read" and me_bob["groups"] == ["Buchhaltung"]
    assert titles(client) == ["vertrag"]
    assert client.get(f"{API}/documents/{doc['id']}").status_code == 200
    assert client.post(f"{API}/documents/{doc['id']}/tags", json={"add": ["x"]}).status_code == 403
    assert client.post(f"{API}/ask", json={"question": "Firmenvertrag"}).json()["sources"][0]["id"] == doc["id"]
    assert client.get(f"{API}/info").json()["counts"]["documents"] == 1
    assert any(e["document_id"] == doc["id"] for e in client.get(f"{API}/audit").json()["items"])
    assert len(_export_names(client)) == 1
    # non-admins see group names only, and cannot change groups
    assert client.get(f"{API}/groups").json()["items"][0]["members"] == [] and client.get(f"{API}/groups").json()["entities"] == []
    assert client.post(f"{API}/groups", json={"name": "Neu"}).status_code == 403
    assert client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": False}).status_code == 403
    # personal read + group write: write wins (effective right = max)
    login(client, "me")
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["bob"], "access": "read"})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "write"})
    login(client, "bob")
    assert client.post(f"{API}/documents/{doc['id']}/tags", json={"add": ["x"]}).status_code == 200
    # removed from the group: only the personal read right is left, at once
    login(client, "me")
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": False})
    login(client, "bob")
    assert client.post(f"{API}/documents/{doc['id']}/tags", json={"add": ["y"]}).status_code == 403
    login(client, "me")
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["bob"], "access": "none"})
    login(client, "bob")
    assert titles(client) == [] and client.get(f"{API}/documents/{doc['id']}").status_code == 404
    assert client.post(f"{API}/ask", json={"question": "Firmenvertrag"}).json()["sources"] == []
    assert client.get(f"{API}/info").json()["counts"]["documents"] == 0
    assert all(e["document_id"] != doc["id"] for e in client.get(f"{API}/audit").json()["items"])
    assert _export_names(client) == []
    assert client.get(f"{API}/tags").json()["items"] and all(t["count"] == 0 for t in client.get(f"{API}/tags").json()["items"])


def test_deleting_a_group_and_notifications_and_proposals(client, people):
    from app import auth, db, notify
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    g = client.post(f"{API}/groups", json={"name": "Team"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["carol"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "write"})
    with db.SessionLocal() as s:
        assert people["carol"] in notify.recipients(s, firm["id"])  # a writing group's members are told about the space
        assert people["carol"] in auth.writers(s, firm["id"])
    # an agent of carol (writer through the group) may only propose sharing; carol confirms with her rights
    from test_security import _agent_token
    login(client, "carol")
    p = client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["anna"], "access": "read"}, headers=_agent_token(people["carol"])).json()
    assert p["status"] == "open" and p["space_id"] == firm["id"]
    assert [x["id"] for x in client.get(f"{API}/proposals").json()["items"]] == [p["id"]]
    # the group is deleted: carol loses the space; confirming her agent's proposal now runs with her rights and fails
    login(client, "me")
    assert client.delete(f"{API}/groups/{g['id']}").status_code == 200
    me_carol = login(client, "carol")
    assert "Firma" not in {s["name"] for s in me_carol["spaces"]} and me_carol["groups"] == []
    assert client.post(f"{API}/proposals/{p['id']}/decide", json={"accept": True}).status_code == 403
    login(client, "anna")
    assert "Firma" not in {s["name"] for s in login(client, "anna")["spaces"]}


def test_personal_space_with_a_group_only_by_its_owner(client, people):
    login(client, "me")
    g = client.post(f"{API}/groups", json={"name": "Familie"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    anna = login(client, "anna")
    own = next(s for s in anna["spaces"] if s["access"] == "owner")
    doc = upload(client, "anna.txt", b"Annas Brief", "text/plain")
    login(client, "me")  # an administrator may not open someone's personal space to a group
    r = client.post(f"{API}/spaces/{own['id']}/groups", json={"group_id": g["id"], "access": "read"})
    assert r.status_code == 403
    login(client, "bob")
    assert client.get(f"{API}/documents/{doc['id']}").status_code == 404
    login(client, "anna")  # the owner allows it
    names = [x["name"] for x in client.get(f"{API}/groups").json()["items"]]
    assert names == ["Familie"]
    assert client.post(f"{API}/spaces/{own['id']}/groups", json={"group_id": g["id"], "access": "read"}).status_code == 200
    login(client, "bob")
    assert client.get(f"{API}/documents/{doc['id']}").status_code == 200
    assert client.post(f"{API}/spaces/{own['id']}/groups", json={"group_id": g["id"], "access": "write"}).status_code == 403
    login(client, "carol")
    assert client.get(f"{API}/documents/{doc['id']}").status_code == 404


def test_group_changes_by_an_agent_are_proposals(client, people):
    from app.commands import Context, run
    from app import db
    with db.SessionLocal() as s:
        out = run(Context(s, "agent for me", "mcp", people["me"]), "group.save", {"name": "Agentengruppe"})
        assert out.status == "open" and out.command == "group.save"
    login(client, "me")
    assert client.get(f"{API}/groups").json()["items"] == []
    pid = client.get(f"{API}/proposals").json()["items"][0]["id"]
    assert client.post(f"{API}/proposals/{pid}/decide", json={"accept": True}).json()["status"] == "done"
    assert [g["name"] for g in client.get(f"{API}/groups").json()["items"]] == ["Agentengruppe"]


PROXY_SECRET = "g" * 40


def _proxied(client, monkeypatch, secret: str | None = PROXY_SECRET):
    """A client behind the proxy; the forward-auth step sends the shared secret (H2)."""
    monkeypatch.setenv("DOCS_TRUSTED_PROXIES", "172.18.0.0/16")
    monkeypatch.setenv("DOCS_PROXY_SECRET", PROXY_SECRET)
    return TestClient(client.app, client=("172.18.0.3", 41000), headers={"X-Docs-Proxy-Secret": secret} if secret else {})


def test_external_sign_in_service_sets_members_of_synced_groups(client, people, monkeypatch):
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    synced = client.post(f"{API}/groups", json={"name": "Vertrieb", "sync": True}).json()
    local = client.post(f"{API}/groups", json={"name": "Lokal"}).json()
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": synced["id"], "access": "read"})
    client.post(f"{API}/groups/{local['id']}/members", json={"user_id": people["bob"], "member": True})
    monkeypatch.setenv("DOCS_AUTH_PROXY", "external")
    inside = _proxied(client, monkeypatch)
    me = inside.get(f"{API}/me", headers={"Remote-User": "bob", "Remote-Groups": "vertrieb,lokal-nicht"}).json()
    assert me["groups"] == ["Lokal", "Vertrieb"] and "Firma" in {s["name"] for s in me["spaces"]}
    # left the group at the sign-in service: gone at the next request; the group managed in Docs stays
    me = inside.get(f"{API}/me", headers={"Remote-User": "bob", "Remote-Groups": ""}).json()
    assert me["groups"] == ["Lokal"] and "Firma" not in {s["name"] for s in me["spaces"]}


def test_header_groups_need_the_proxy_secret(client, people, monkeypatch):
    """The group sync rides on the forward-auth headers: without the shared secret (or with a wrong one) they are
    ignored, so nobody joins a group by sending Remote-Groups."""
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    synced = client.post(f"{API}/groups", json={"name": "Vertrieb", "sync": True}).json()
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": synced["id"], "access": "read"})
    monkeypatch.setenv("DOCS_AUTH_PROXY", "external")
    h = {"Remote-User": "bob", "Remote-Groups": "vertrieb"}
    for secret in (None, "x" * 40):
        assert _proxied(client, monkeypatch, secret).get(f"{API}/me", headers=h).status_code == 401
    members = {g["name"]: g for g in client.get(f"{API}/groups").json()["items"]}["Vertrieb"]
    assert people["bob"] not in {m["user_id"] for m in members["members"]}


def test_authelia_gets_the_group_names(client, people, monkeypatch, tmp_path):
    import yaml
    users_file = tmp_path / "authelia" / "users_database.yml"
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setenv("DOCS_AUTHELIA_USERS_FILE", str(users_file))
    login(client, "me")
    g = client.post(f"{API}/groups", json={"name": "Buchhaltung"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["anna"], "member": True})
    data = yaml.safe_load(users_file.read_text())["users"]
    assert data["anna"]["groups"] == ["Buchhaltung"] and data["me"]["groups"] == ["docs-admins"]
    client.post(f"{API}/groups", json={"id": g["id"], "name": "Finanzen"})
    assert yaml.safe_load(users_file.read_text())["users"]["anna"]["groups"] == ["Finanzen"]
    # with Authelia managed by Docs, the header groups change nothing (Docs is the source of truth)
    client.post(f"{API}/groups", json={"id": g["id"], "name": "Finanzen", "sync": True})
    inside = _proxied(client, monkeypatch)
    assert inside.get(f"{API}/me", headers={"Remote-User": "anna", "Remote-Groups": ""}).json()["groups"] == ["Finanzen"]
    client.delete(f"{API}/groups/{g['id']}")
    assert yaml.safe_load(users_file.read_text())["users"]["anna"]["groups"] == []


def test_backup_lists_groups(client, people):
    from app import backup, db
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    g = client.post(f"{API}/groups", json={"name": "Team"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["anna"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "write"})
    with db.SessionLocal() as s:
        data = backup.collect(s)
    assert data["groups"] == [{"id": g["id"], "name": "Team", "description": None, "sync": False, "members": [people["anna"]],
                               "spaces": [{"space_id": firm["id"], "access": "write"}]}]
