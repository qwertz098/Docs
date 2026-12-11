"""People and spaces, Kristian's example (2026-12-11): P1, P2, P3 each with a personal space; P1 + P2 write in E1;
P3 writes in E2, P1 reads E2; P2 reads P1's personal space; P1 reads and writes P3's personal space."""
import pytest

API = "/api/v1"


@pytest.fixture()
def multi(client, monkeypatch):
    from app.config import settings
    admin_me = client.get(f"{API}/me").json()  # still without sign-in: the first admin
    ids = {}
    for n in ("p1", "p2", "p3"):
        ids[n] = client.post(f"{API}/users", json={"name": n.upper(), "login": n, "password": f"{n}-secret-pw"}).json()["id"]
    client.post(f"{API}/users", json={"id": admin_me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    from conftest import settle_passwords
    settle_passwords("p1", "p2", "p3")
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    return ids


def login(client, who):
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": who, "password": f"{who}-secret-pw" if who != "me" else "admin-secret-pw"})
    assert r.status_code == 200, r.text
    return {s["name"]: s for s in r.json()["spaces"]}


def up(client, name, space_id=None):
    data = {"space_id": space_id} if space_id else {}
    r = client.post(f"{API}/documents/upload", files={"files": (name, f"Inhalt {name}".encode(), "text/plain")}, data=data).json()
    assert not r["errors"], r["errors"]
    return r["added"][0]["id"]


def titles(client):
    return sorted(d["title"] for d in client.get(f"{API}/documents").json()["items"])


def test_kristians_example(client, multi):
    ids = multi
    assert client.get(f"{API}/documents").status_code == 401
    # P1 creates E1 and lets P2 write; P1 lets P2 read the personal space; P1 stores in both
    sp = login(client, "p1")
    e1 = client.post(f"{API}/entities", json={"name": "E1"}).json()
    client.post(f"{API}/spaces/{e1['id']}/members", json={"user_id": ids["p2"], "access": "write"})
    client.post(f"{API}/spaces/{sp['P1']['id']}/members", json={"user_id": ids["p2"], "access": "read"})
    up(client, "p1-privat.txt"); up(client, "e1-haushalt.txt", e1["id"])
    # P3 creates E2: P1 reads it; P3 lets P1 read and write the personal space
    sp3 = login(client, "p3")
    e2 = client.post(f"{API}/entities", json={"name": "E2"}).json()
    client.post(f"{API}/spaces/{e2['id']}/members", json={"user_id": ids["p1"], "access": "read"})
    client.post(f"{API}/spaces/{sp3['P3']['id']}/members", json={"user_id": ids["p1"], "access": "write"})
    up(client, "e2-verein.txt", e2["id"]); up(client, "p3-privat.txt")
    # P2: own + E1 + reads P1
    sp2 = login(client, "p2")
    assert {k: v["access"] for k, v in sp2.items()} == {"P2": "owner", "E1": "write", "P1": "read"}
    assert titles(client) == ["e1-haushalt", "p1-privat"]
    p1doc = [d for d in client.get(f"{API}/documents").json()["items"] if d["title"] == "p1-privat"][0]
    assert client.post(f"{API}/documents/{p1doc['id']}/tags", json={"add": ["x"]}).status_code == 403  # read only
    assert client.post(f"{API}/documents/upload", files={"files": ("n.txt", b"x", "text/plain")}, data={"space_id": sp["P1"]["id"]}).status_code == 403
    # P1: own, E1, E2 (read), P3 (write)
    sp1 = login(client, "p1")
    assert {k: v["access"] for k, v in sp1.items()} == {"P1": "owner", "E1": "write", "E2": "read", "P3": "write"}
    assert titles(client) == ["e1-haushalt", "e2-verein", "p1-privat", "p3-privat"]
    e2doc = [d for d in client.get(f"{API}/documents").json()["items"] if d["title"] == "e2-verein"][0]
    assert client.post(f"{API}/documents/{e2doc['id']}/file").status_code == 403
    up(client, "von-p1-fuer-p3.txt", sp3["P3"]["id"])
    # P3 sees nothing of P1 or E1
    login(client, "p3")
    assert titles(client) == ["e2-verein", "p3-privat", "von-p1-fuer-p3"]
    file_id = None
    login(client, "p1")
    for d in client.get(f"{API}/documents").json()["items"]:
        if d["title"] == "p1-privat":
            file_id = client.get(f"{API}/documents/{d['id']}").json()["files"][0]["id"]
    login(client, "p3")
    assert client.get(f"{API}/files/{file_id}").status_code == 404
    ask = client.post(f"{API}/ask", json={"question": "Inhalt privat"}).json()
    assert all(s["title"] != "p1-privat" for s in ask["sources"])
