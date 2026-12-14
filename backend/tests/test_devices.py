"""Connected desktop apps (devices.py): pairing, the token's narrow rights, revoking."""
import hashlib
import secrets

import pytest

API = "/api/v1"


@pytest.fixture()
def people(client, monkeypatch):
    from app.config import settings
    admin_me = client.get(f"{API}/me").json()
    ids = {n: client.post(f"{API}/users", json={"name": n.upper(), "login": n, "password": f"{n}-secret-pw"}).json()["id"] for n in ("p1", "p2")}
    client.post(f"{API}/users", json={"id": admin_me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    from conftest import settle_passwords
    settle_passwords("p1", "p2")
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    return ids


def login(client, who):
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": who, "password": f"{who}-secret-pw"})
    assert r.status_code == 200, r.text
    return {s["name"]: s for s in r.json()["spaces"]}


def pairing():
    secret = secrets.token_urlsafe(32)
    return secret, hashlib.sha256(secret.encode()).hexdigest()


def connect(client, who, name="Laptop"):
    """Approve as `who` and fetch the token like the app does; the cookie is gone afterwards."""
    login(client, who)
    secret, key = pairing()
    r = client.post(f"{API}/devices", json={"key": key, "name": name})
    assert r.status_code == 200, r.text
    assert r.json()["code"] == f"{key[:4]}-{key[4:8]}".upper() and not r.json()["connected"]
    client.cookies.clear()
    r = client.post(f"{API}/device/claim", json={"secret": secret})
    assert r.status_code == 200, r.text
    return r.json()["token"], r.json()["device_id"]


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_pair_upload_into_own_space_only(client, people):
    sp = login(client, "p1")
    e1 = client.post(f"{API}/entities", json={"name": "E1"}).json()
    token, dev_id = connect(client, "p1")
    assert token.startswith("dsk_")
    h = bearer(token)
    me = client.get(f"{API}/device/me", headers=h).json()
    assert me["login"] == "p1" and me["device"] == "Laptop" and me["space"] == sp["P1"]["name"]
    r = client.post(f"{API}/device/upload", headers=h, files={"files": ("scan.txt", b"Rechnung vom Desktop", "text/plain")})
    assert r.status_code == 200 and not r.json()["errors"]
    doc = r.json()["added"][0]
    assert doc["space_id"] == sp["P1"]["id"] and doc["source"] == "desktop"
    # a space_id is ignored: always the person's own space, never the entity
    r = client.post(f"{API}/device/upload", headers=h, files={"files": ("b.txt", b"zweites", "text/plain")}, data={"space_id": e1["id"]})
    assert r.json()["added"][0]["space_id"] == sp["P1"]["id"]
    # the token reaches nothing else: no reading, no other upload route, no commands, no MCP
    for method, path in (("get", f"{API}/documents"), ("get", f"{API}/documents/{doc['id']}"), ("get", f"{API}/me"),
                         ("get", f"{API}/devices")):
        assert getattr(client, method)(path, headers=h).status_code == 403, path
    assert client.post(f"{API}/documents/upload", headers=h, files={"files": ("c.txt", b"x", "text/plain")}).status_code == 403
    assert client.post(f"{API}/devices", headers=h, json={"key": pairing()[1], "name": "x"}).status_code == 403
    # MCP asks auth.who with its own path: refused as well
    from starlette.requests import Request
    from app import auth, commands, db
    req = Request({"type": "http", "method": "POST", "path": "/mcp", "headers": [(b"authorization", f"Bearer {token}".encode())],
                   "query_string": b"", "client": ("127.0.0.1", 1), "server": ("testserver", 80), "scheme": "http"})
    with db.SessionLocal() as s, pytest.raises(commands.CommandError) as exc:
        auth.who(s, req)
    assert exc.value.status == 403 and exc.value.code == "device_scope"
    # the person sees the device and the documents
    login(client, "p1")
    items = client.get(f"{API}/devices").json()["items"]
    assert [(d["id"], d["name"], d["connected"]) for d in items] == [(dev_id, "Laptop", True)]
    assert {d["title"] for d in client.get(f"{API}/documents").json()["items"]} >= {"scan", "b"}


def test_claim_once_and_only_after_approval(client, people):
    secret, key = pairing()
    assert client.post(f"{API}/device/claim", json={"secret": secret}).status_code == 404  # not approved yet
    login(client, "p1")
    assert client.post(f"{API}/devices", json={"key": "nothex", "name": "x"}).status_code == 400
    assert client.post(f"{API}/devices", json={"key": key, "name": "PC\x07 1"}).json()["name"] == "PC 1"
    assert client.post(f"{API}/devices", json={"key": key, "name": "again"}).status_code == 409
    client.cookies.clear()
    assert client.post(f"{API}/device/claim", json={"secret": "wrong" + secret}).status_code == 404
    assert client.post(f"{API}/device/claim", json={"secret": secret}).status_code == 200
    assert client.post(f"{API}/device/claim", json={"secret": secret}).status_code == 404  # once only


def test_lapsed_approval(client, people, monkeypatch):
    from app import devices
    monkeypatch.setattr(devices, "PAIR_SECONDS", -1)
    login(client, "p1")
    secret, key = pairing()
    client.post(f"{API}/devices", json={"key": key, "name": "PC"})
    client.cookies.clear()
    assert client.post(f"{API}/device/claim", json={"secret": secret}).status_code == 404


def test_revoke_and_second_person_must_not(client, people):
    token, dev_id = connect(client, "p1")
    # P2 neither sees nor removes P1's device
    login(client, "p2")
    assert client.get(f"{API}/devices").json()["items"] == []
    assert client.delete(f"{API}/devices/{dev_id}").status_code == 404
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 200
    # P1 removes it: the token stops working at once
    login(client, "p1")
    assert client.delete(f"{API}/devices/{dev_id}").status_code == 200
    client.cookies.clear()
    r = client.get(f"{API}/device/me", headers=bearer(token))
    assert r.status_code == 401 and r.json()["code"] == "device_revoked"


def test_sign_out_everywhere_and_switched_off_end_devices(client, people):
    token, _ = connect(client, "p1")
    login(client, "p1")
    client.post(f"{API}/auth/logout?all=1")
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 401
    token, _ = connect(client, "p1")
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": "me", "password": "admin-secret-pw"})
    assert r.status_code == 200
    p1 = next(u for u in client.get(f"{API}/users").json()["items"] if u["login"] == "p1")
    client.post(f"{API}/users", json={"id": p1["id"], "name": p1["name"], "login": "p1", "is_admin": False, "active": False})
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 401


def test_session_and_agent_cannot_use_device_routes_or_approve(client, people):
    login(client, "p1")
    # a browser session uploads through the normal route, not the device route
    r = client.post(f"{API}/device/upload", files={"files": ("a.txt", b"x", "text/plain")})
    assert r.status_code == 401 and r.json()["code"] == "device_token_required"
    # an agent token (MCP) must not connect devices
    from app import auth, db
    with db.SessionLocal() as s:
        uid = s.scalars(auth.select(auth.User).where(auth.User.login == "p1")).one().id
        agent = auth.make_session(s, uid, kind="agent", seconds=600)
        s.commit()
    client.cookies.clear()
    r = client.post(f"{API}/devices", headers=bearer(agent), json={"key": pairing()[1], "name": "x"})
    assert r.status_code == 403


def test_without_sign_in_no_token_needed(client):
    me = client.get(f"{API}/device/me").json()
    assert me["device"] is None
    r = client.post(f"{API}/device/upload", files={"files": ("a.txt", b"single user", "text/plain")})
    assert r.status_code == 200 and r.json()["added"][0]["source"] == "desktop"
    # a malformed or unknown device token is refused, not ignored
    assert client.get(f"{API}/device/me", headers=bearer("dsk_" + "x" * 43)).status_code == 401


def test_sub_folder_names_become_tags(client):
    r = client.post(f"{API}/device/upload", files={"files": ("r.txt", b"Rechnung Strom", "text/plain")},
                    data={"tags": ["Rechnungen", "Strom", "  Strom ", ""]})
    assert r.status_code == 200, r.text
    names = sorted(t["name"] for t in r.json()["added"][0]["tags"])
    assert names == ["Rechnungen", "Strom"]


def test_app_disconnects_itself(client, people):
    token, _ = connect(client, "p1")
    other, _ = connect(client, "p2")
    client.cookies.clear()
    assert client.post(f"{API}/device/disconnect").status_code == 401  # no token: nothing to end
    assert client.post(f"{API}/device/disconnect", headers=bearer(token)).status_code == 200
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 401
    assert client.get(f"{API}/device/me", headers=bearer(other)).status_code == 200  # P2's app stays connected


def test_minimum_desktop_version(client, people, monkeypatch):
    """DOCS_DESKTOP_MIN_VERSION reaches connected apps in /device/me (owner 2026-12-14): older apps ask for an update.
    Not set, or not a version: no minimum (a typo must not lock every app out)."""
    from app.config import settings
    token, _ = connect(client, "p1")
    me = client.get(f"{API}/device/me", headers=bearer(token))
    assert me.status_code == 200 and me.json()["desktop_min_version"] is None
    for raw, shown in [("0.2.0", "0.2.0"), (" v1.4.10 ", "1.4.10"), ("1.0.0-rc.1", "1.0.0-rc.1"), ("1.0", None), ("latest", None),
                       ("1.0.0+build", None)]:
        monkeypatch.setattr(settings, "desktop_min_version", raw)
        assert client.get(f"{API}/device/me", headers=bearer(token)).json()["desktop_min_version"] == shown, raw
    # still only for a connected app: without its token there is nothing to read
    monkeypatch.setattr(settings, "desktop_min_version", "0.2.0")
    client.cookies.clear()
    assert client.get(f"{API}/device/me").status_code == 401


def test_minimum_desktop_version_without_sign_in(client, monkeypatch):
    """Docs without sign-in (DOCS_AUTH=none): the app probes /device/me without a token and sees the minimum, too."""
    from app.config import settings
    monkeypatch.setattr(settings, "desktop_min_version", "0.3.0")
    assert client.get(f"{API}/device/me").json()["desktop_min_version"] == "0.3.0"
