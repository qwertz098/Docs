"""Review fixes: sign-in and sessions (S7, S8, B), rights (S1, S2, S10, S13, R3), the agent (S4), share target (S3),
intake and mail-in (S5, S15, S16, N4), SSRF (S14), half documents (S17), and the smaller items."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import pdf_with_text, settle_passwords
from test_core import API, upload


def _users(client, monkeypatch, auth="local"):
    """Admin 'me' and 'bob' with passwords; then sign-in switched on."""
    from app.config import settings
    me = client.get(f"{API}/me").json()
    bob = client.post(f"{API}/users", json={"name": "Bob", "login": "bob", "password": "bob-secret-pw"}).json()
    client.post(f"{API}/users", json={"id": me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    assert bob["must_change_password"]  # set by an administrator: a one-time password
    settle_passwords("bob")
    monkeypatch.setattr(settings, "auth", auth)
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    return me["id"], bob["id"]


def login(client, who, pw=None):
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": who, "password": pw or ("admin-secret-pw" if who == "me" else f"{who}-secret-pw")})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def two(client, monkeypatch):
    return _users(client, monkeypatch)


def _agent_token(user_id):
    from app import auth, db
    with db.SessionLocal() as s:
        tok = auth.make_session(s, user_id, kind="agent", seconds=600)
        s.commit()
    return {"Authorization": f"Bearer {tok}"}


# --- S7, S8, B: sessions, throttling, passwords ------------------------------------------------------------------

def test_sessions_are_server_side_and_revocable(client, two):
    login(client, "bob")
    old = client.cookies.get("docs_session")
    assert client.get(f"{API}/me").json()["via"] == "session"
    client.post(f"{API}/auth/logout")
    client.cookies.set("docs_session", old)
    r = client.get(f"{API}/documents")
    assert r.status_code == 401 and r.json()["code"] == "unauthenticated"  # S8: the old cookie is dead
    login(client, "bob")
    a = client.cookies.get("docs_session")
    login(client, "bob")
    client.post(f"{API}/auth/logout", params={"all": 1})
    client.cookies.set("docs_session", a)
    assert client.get(f"{API}/me").status_code == 401
    from app import auth, db, tokens
    with db.SessionLocal() as s:  # odd values (not ASCII) are refused before any comparison: no 500
        assert auth.find_session(s, "ä" * 40) is None and tokens.verify("calendar", "ä.b.1.x", 2) is None
    assert not tokens.ascii_equal("ä", "a") and tokens.ascii_equal("abc", "abc")


def test_login_throttle_is_persistent_and_unknown_logins_count(client, two):
    from app import auth, db
    client.cookies.clear()
    for _ in range(3):
        assert client.post(f"{API}/auth/login", json={"login": "bob", "password": "wrong-wrong"}).json()["code"] == "bad_login"
    r = client.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"})
    assert r.status_code == 429 and r.json()["code"] == "too_many_attempts" and int(r.headers["Retry-After"]) >= 1
    with db.SessionLocal() as s:
        assert s.get(auth.LoginThrottle, "pair:bob|testclient").failures == 3  # in the database: survives a restart
        s.query(auth.LoginThrottle).delete()
        s.commit()
    assert client.post(f"{API}/auth/login", json={"login": "nobody", "password": "x" * 12}).status_code == 401
    with db.SessionLocal() as s:
        assert s.get(auth.LoginThrottle, "pair:nobody|testclient").failures == 1


def test_password_change_reset_and_forced_change(client, two):
    me, bob = two
    login(client, "bob")
    other = TestClient(client.app)
    other.cookies.set("docs_session", client.cookies.get("docs_session"))
    login(client, "bob")
    assert client.post(f"{API}/account/password", json={"current": "falsch-falsch", "new": "neues-passwort-1"}).json()["code"] == "bad_password"
    assert client.post(f"{API}/account/password", json={"current": "bob-secret-pw", "new": "kurz"}).json()["code"] == "weak_password"
    assert client.post(f"{API}/account/password", json={"current": "bob-secret-pw", "new": "neues-passwort-1"}).status_code == 204
    assert client.get(f"{API}/me").status_code == 200 and other.get(f"{API}/me").status_code == 401  # other sessions end
    login(client, "bob", "neues-passwort-1")
    bob_cookie = client.cookies.get("docs_session")
    login(client, "me")
    assert client.post(f"{API}/users/{bob}/password-reset", json={"admin_password": "wrong-pw-123"}).json()["code"] == "bad_password"
    otp = client.post(f"{API}/users/{bob}/password-reset", json={"admin_password": "admin-secret-pw"}).json()["one_time_password"]
    client.cookies.clear()
    client.cookies.set("docs_session", bob_cookie)
    assert client.get(f"{API}/me").status_code == 401  # reset ends that person's sessions
    me_bob = login(client, "bob", otp)
    assert me_bob["must_change_password"]
    r = client.get(f"{API}/documents")
    assert r.status_code == 403 and r.json()["code"] == "password_change_required"
    assert client.get(f"{API}/me").status_code == 200
    assert client.post(f"{API}/account/password", json={"current": otp, "new": "bobs-eigenes-1"}).status_code == 204
    assert client.get(f"{API}/documents").status_code == 200
    login(client, "me")
    assert client.post(f"{API}/users/{bob}/password-reset", json={"admin_password": "admin-secret-pw"}).status_code == 200
    client.cookies.clear()
    assert client.post(f"{API}/auth/login", json={"login": "bob", "password": "bobs-eigenes-1"}).status_code == 401  # replaced


def test_login_needs_https_outside_localhost(client, two, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_insecure_cookie", False)
    r = client.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"})
    assert r.status_code == 400 and r.json()["code"] == "https_required"
    local = TestClient(client.app, base_url="http://localhost")
    assert local.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"}).status_code == 200
    secure = TestClient(client.app, base_url="https://docs.example.org")
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver,docs.example.org")
    assert secure.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"}).status_code == 200


def test_scrypt_cost_and_rehash_of_old_hashes(client, monkeypatch):
    import base64
    import hashlib
    from app import auth, db
    monkeypatch.setattr(auth, "SCRYPT_N", 2 ** 17)
    h = auth.hash_password("ein-passwort-1")
    assert h.startswith("scrypt$131072,8,1$") and auth.check_password("ein-passwort-1", h) and not auth.needs_rehash(h)
    salt = os.urandom(16)
    old = "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(
        hashlib.scrypt(b"altes-passwort-1", salt=salt, n=2 ** 14, r=8, p=1, dklen=32)).decode()
    with db.SessionLocal() as s:
        u = auth.first_admin(s)
        u.password_hash = old
        s.commit()
        assert auth.login(s, auth.LoginIn(login=u.login, password="altes-passwort-1")).password_hash.startswith("scrypt$131072,8,1$")


def test_cli_set_password(client, monkeypatch, tmp_path):
    from app import auth, db
    from app.config import settings
    monkeypatch.setattr(settings, "database_url", str(db.engine.url.render_as_string(hide_password=False)))
    answers = iter(["cli-passwort-123", "cli-passwort-123"])
    with db.SessionLocal() as s:
        login_name = auth.first_admin(s).login
        tok = auth.make_session(s, auth.first_admin(s).id)
        s.commit()
    auth.set_password_cli(["set-password", login_name], read=lambda prompt: next(answers))
    with db.SessionLocal() as s:
        assert auth.check_password("cli-passwort-123", auth.first_admin(s).password_hash)
        assert auth.find_session(s, tok) is None  # every session ended
    with pytest.raises(SystemExit):
        auth.set_password_cli(["set-password", "niemand"], read=lambda prompt: "cli-passwort-123")


# --- C/E/H: forward-auth headers next to the login card ---------------------------------------------------------

PROXY_SECRET = "s" * 40


def _proxied(client, monkeypatch, peer, secret=PROXY_SECRET):
    """A client behind the proxy; the forward-auth step sends the shared secret (H2)."""
    monkeypatch.setenv("DOCS_TRUSTED_PROXIES", "172.18.0.0/16")
    monkeypatch.setenv("DOCS_PROXY_SECRET", PROXY_SECRET)
    return TestClient(client.app, client=peer, headers={"X-Docs-Proxy-Secret": secret} if secret else {})


def test_proxy_headers_only_from_trusted_proxies(client, two, monkeypatch):
    monkeypatch.setenv("DOCS_AUTH_PROXY", "external")
    h = {"Remote-User": "carol", "Remote-Name": "Carol C", "Remote-Email": "carol@example.org", "Remote-Groups": "staff|docs-admins"}
    outside = _proxied(client, monkeypatch, ("192.0.2.7", 51000))
    assert outside.get(f"{API}/me", headers=h).status_code == 401  # header ignored from a non-trusted address
    inside = _proxied(client, monkeypatch, ("172.18.0.3", 41000))
    me = inside.get(f"{API}/me", headers=h).json()
    assert me["login"] == "carol" and me["name"] == "Carol C" and me["is_admin"] and me["via"] == "proxy"  # "|" separated groups
    # removed from the admin group: no longer admin (sync on every request, both ways)
    assert not inside.get(f"{API}/me", headers={**h, "Remote-Groups": "staff"}).json()["is_admin"]
    # the login card still works next to it
    assert login(client, "bob")["via"] == "session"
    r = inside.post(f"{API}/auth/logout", headers=h)
    assert r.json()["redirect"] is None
    monkeypatch.setenv("DOCS_AUTH_LOGOUT_URL", "https://auth.example.org/logout")
    assert inside.post(f"{API}/auth/logout", headers=h).json()["redirect"] == "https://auth.example.org/logout"


def test_proxy_never_demotes_the_last_admin(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "proxy")  # alias: only the service in front, external
    monkeypatch.setenv("DOCS_AUTH_ADMIN_GROUP", "docs-admins")
    inside = _proxied(client, monkeypatch, ("172.18.0.9", 0))  # port 0: forwarded by a trusted proxy (uvicorn)
    first = inside.get(f"{API}/me", headers={"Remote-User": "me", "Remote-Groups": ""}).json()
    assert first["is_admin"] and first["auth"] == "proxy" and first["auth_provider"] == "external"
    r = inside.post(f"{API}/users", headers={"Remote-User": "me"}, json={"name": "X", "login": "x", "password": "pw-pw-pw-pw-pw"})
    assert r.status_code == 409 and r.json()["code"] == "proxy_auth"  # people come from the service
    assert inside.post(f"{API}/auth/login", json={"login": "me", "password": "egal-egal-egal"}).json()["code"] == "proxy_auth"


def _authelia_bin() -> str | None:
    for c in (os.environ.get("DOCS_TEST_AUTHELIA"), shutil.which("authelia"), "/tmp/claude-0/s/403043716500/scratchpad/authelia/x/app/authelia"):
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    return None


def test_authelia_managed_users_file_and_same_password(client, two, monkeypatch, tmp_path):
    import yaml
    from app import authelia, db, auth
    me, bob = two
    users_file, notes = tmp_path / "authelia" / "users_database.yml", tmp_path / "authelia" / "notification.txt"
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setenv("DOCS_AUTHELIA_USERS_FILE", str(users_file))
    monkeypatch.setenv("DOCS_AUTHELIA_NOTIFICATIONS_FILE", str(notes))
    monkeypatch.setenv("DOCS_AUTH_PORTAL_URL", "https://auth.example.org")
    login(client, "me")
    client.post(f"{API}/users", json={"id": bob, "name": "Bob B", "login": "bob", "email": "bob@example.org", "password": "gleiches-pw-123",
                                      "admin_password": "admin-secret-pw"})
    data = yaml.safe_load(users_file.read_text())["users"]
    assert data["bob"]["email"] == "bob@example.org" and data["bob"]["groups"] == [] and data["bob"]["disabled"] is False
    assert data["me"]["groups"] == ["docs-admins"] and data["bob"]["password"].startswith("$pbkdf2-sha512$310000$")
    # the same password works on the login card and in Authelia's digest
    me_bob = login(client, "bob", "gleiches-pw-123")
    assert me_bob["auth_provider"] == "authelia" and me_bob["auth_portal_url"] == "https://auth.example.org"
    exe = _authelia_bin()
    if exe:
        ok = subprocess.run([exe, "crypto", "hash", "validate", "--password", "gleiches-pw-123", "--", data["bob"]["password"]],
                            capture_output=True, text=True, timeout=60)
        assert ok.returncode == 0 and "match" in (ok.stdout + ok.stderr).lower() and "not" not in (ok.stdout + ok.stderr).lower(), ok.stdout + ok.stderr
        bad = subprocess.run([exe, "crypto", "hash", "validate", "--password", "anderes-pw-123", "--", data["bob"]["password"]],
                             capture_output=True, text=True, timeout=60)
        assert "not" in (bad.stdout + bad.stderr).lower() or bad.returncode != 0
    # in managed mode the headers do not change the admin flag; Docs is the source of truth
    inside = _proxied(client, monkeypatch, ("172.18.0.3", 41000))
    assert not inside.get(f"{API}/me", headers={"Remote-User": "bob", "Remote-Groups": "docs-admins"}).json()["is_admin"]
    assert inside.get(f"{API}/me", headers={"Remote-User": "fremd"}).json()["code"] == "unknown_user"
    # switched off: disabled in the file and the Docs sessions end
    login(client, "me")
    client.post(f"{API}/users", json={"id": bob, "name": "Bob B", "login": "bob", "active": False})
    assert yaml.safe_load(users_file.read_text())["users"]["bob"]["disabled"] is True
    notes.write_text("Date: 2026-12-11 10:00:00 +0000 UTC\nRecipient: { Bob bob@example.org }\nSubject: Confirm your identity\n"
                     "Body: Your code is 123456\n\nDate: 2026-12-11 11:00:00 +0000 UTC\nRecipient: { Me me@x }\nSubject: Second\nBody: 654321\n")
    got = client.get(f"{API}/auth/notifications").json()
    assert got[0]["subject"] == "Second" and "123456" in got[1]["body"] and got[1]["recipient"].startswith("{ Bob")
    with db.SessionLocal() as s:
        assert authelia.render(s).startswith("# Written by Docs") and auth.first_admin(s).authelia_digest


def test_authelia_digest_format():
    from app import authelia
    d = authelia.digest("geheim-12345", salt=bytes(range(16)), rounds=1000)
    assert d.startswith("$pbkdf2-sha512$1000$AAECAwQFBgcICQoLDA0ODw$") and "+" not in d and "=" not in d


# --- S1: sources and mailboxes -----------------------------------------------------------------------------------

def test_sources_admin_only_inside_consume_root(client, two, tmp_path):
    from app.config import settings
    me, bob = two
    login(client, "bob")
    r = client.post(f"{API}/sources", json={"name": "x", "kind": "folder", "path": str(settings.storage_dir)})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    assert client.get(f"{API}/sources").status_code == 403
    login(client, "me")
    for bad in (str(settings.storage_dir), str(tmp_path), "../files", "/etc"):
        r = client.post(f"{API}/sources", json={"name": "x", "kind": "folder", "path": bad})
        assert r.status_code == 400 and r.json()["code"] == "outside_consume_root", bad
    root = tmp_path / "consume"
    root.mkdir(exist_ok=True)
    (root / "link").symlink_to(settings.data_dir)
    assert client.post(f"{API}/sources", json={"name": "x", "kind": "folder", "path": str(root / "link")}).json()["code"] in ("symlink", "outside_consume_root")
    (root / "ok").mkdir()
    (settings.data_dir / "decoy.key").write_text("geheim")
    (root / "ok" / "secret").symlink_to(settings.data_dir / "decoy.key")
    (root / "ok" / "a.txt").write_bytes(b"Brief")
    src = client.post(f"{API}/sources", json={"name": "ok", "kind": "folder", "path": str(root / "ok")}).json()
    out = client.post(f"{API}/sources/{src['id']}/run").json()
    assert out["found"] == 1 and out["documents"] == 1  # the symbolic link is not followed
    assert (settings.data_dir / "decoy.key").exists() and len(client.get(f"{API}/documents").json()["items"]) == 1


def test_webdav_address_change_needs_password_and_hrefs_stay_inside(client, monkeypatch):
    from app import webdav
    monkeypatch.setenv("DOCS_ALLOW_INTERNAL_HOSTS", "dav.example.org")
    monkeypatch.setattr("socket.getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 0))])
    src = client.post(f"{API}/sources", json={"name": "d", "kind": "webdav", "path": "https://dav.example.org/remote/scan/",
                                              "username": "u", "password": "pw"}).json()
    r = client.post(f"{API}/sources", json={"id": src["id"], "name": "d", "kind": "webdav", "path": "https://evil.example.net/x/", "username": "u"})
    assert r.status_code == 400 and r.json()["code"] == "password_required"
    c = webdav.Client("https://dav.example.org/remote/scan/")
    assert c.inside("https://dav.example.org/remote/scan/a.pdf") and not c.inside("https://evil.example.net/remote/scan/a.pdf")
    assert not c.inside("https://dav.example.org/remote/other.pdf") and not c.inside("https://dav.example.org/remote/scan/../x")
    assert not c.inside("http://dav.example.org/remote/scan/a.pdf")


def test_mailbox_of_another_space_cannot_be_changed(client, two, monkeypatch):
    me, bob = two
    monkeypatch.setattr("socket.getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 0))])
    login(client, "me")
    box = client.post(f"{API}/mailboxes", json={"name": "m", "host": "imap.example.org", "password": "geheim"}).json()
    r = client.post(f"{API}/mailboxes", json={"id": box["id"], "name": "m", "host": "imap.example.org", "port": 993})
    assert r.status_code == 200
    r = client.post(f"{API}/mailboxes", json={"id": box["id"], "name": "m", "host": "imap.evil.example"})
    assert r.json()["code"] == "password_required"
    login(client, "bob")
    assert client.post(f"{API}/mailboxes", json={"id": box["id"], "name": "m", "host": "imap.example.org", "password": "x"}).status_code == 403
    assert client.delete(f"{API}/mailboxes/{box['id']}").status_code == 403


# --- S2, S13: proposals ------------------------------------------------------------------------------------------

def test_agent_proposals_respect_rights_and_run_as_the_decider(client, two):
    me, bob = two
    login(client, "me")
    admin_doc = upload(client, "admin.txt", b"Admin Brief", "text/plain")
    login(client, "bob")
    bob_doc = upload(client, "bob.txt", b"Bobs Brief", "text/plain")
    agent = _agent_token(bob)
    r = client.delete(f"{API}/documents/{admin_doc['id']}", headers=agent)
    assert r.status_code == 404  # S2: the agent may not even see it
    p = client.delete(f"{API}/documents/{bob_doc['id']}", headers=agent).json()
    assert p["document_id"] == bob_doc["id"] and p["document_title"] == "bob" and p["status"] == "open"
    assert client.get(f"{API}/documents/{bob_doc['id']}").status_code == 200  # only proposed
    # the agent token cannot decide (REST counts as agent too) and cannot do admin things
    assert client.post(f"{API}/proposals/{p['id']}/decide", json={"accept": True}, headers=agent).json()["code"] == "people_only"
    login(client, "me")
    assert all(x["id"] != p["id"] for x in client.get(f"{API}/proposals").json()["items"])  # not the admin's space
    assert client.post(f"{API}/proposals/{p['id']}/decide", json={"accept": True}).status_code == 404
    login(client, "bob")
    assert [x["id"] for x in client.get(f"{API}/proposals").json()["items"]] == [p["id"]]
    assert client.post(f"{API}/proposals/{p['id']}/decide", json={"accept": True}).json()["status"] == "done"
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 1


def test_agents_only_propose_moves_channels_backups_and_cannot_import(client):
    from app import auth, db
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
    agent = _agent_token(uid)
    d = upload(client, "a.txt", b"Text", "text/plain")
    sp = client.post(f"{API}/entities", json={"name": "Verein"}).json()
    assert client.post(f"{API}/documents/{d['id']}/move", json={"space_id": sp["id"]}, headers=agent).json()["status"] == "open"
    assert client.post(f"{API}/notify/channels", json={"kind": "mail", "config": {"address": "a@b.de"}}, headers=agent).json()["status"] == "open"
    assert client.post(f"{API}/backups", json={"label": "x"}, headers=agent).json()["status"] == "open"
    assert client.post(f"{API}/import", json={"kind": "paperless_api", "url": "https://p.example", "token": "t"}, headers=agent).json()["code"] == "people_only"
    assert client.post(f"{API}/quarantine/x/discard", headers=agent).json()["code"] == "people_only"
    assert client.get(f"{API}/documents/{d['id']}").json()["space_id"] != sp["id"]


# --- S3: share target ------------------------------------------------------------------------------------------

def test_share_needs_a_session(client, two):
    client.cookies.clear()
    r = client.post("/share", files={"files": ("x.txt", b"geteilt ohne Anmeldung", "text/plain")}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/?share=login"
    login(client, "bob")
    assert client.get(f"{API}/documents").json()["total"] == 0
    r = client.post("/share", files={"files": ("x.txt", b"geteilt mit Anmeldung", "text/plain")}, follow_redirects=False)
    assert r.headers["location"] == "/?stored=1" and client.get(f"{API}/documents").json()["total"] == 1


# --- S4: the agent ---------------------------------------------------------------------------------------------

def test_agent_gets_tools_only_for_a_person_with_a_short_lived_token(client, monkeypatch):
    import sys
    from app import agent, auth, db
    from test_agent import FAKE
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    agent._proc.update(acp=None, key=None)
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": True, "agent_mcp": True})
    agent.ask("", "Hallo", user_id=None)
    assert json.loads((agent.home() / "home" / "last_session.json").read_text())["mcpServers"] == []  # no person, no tools
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
    agent.ask("", "Hallo", user_id=uid)
    servers = json.loads((agent.home() / "home" / "last_session.json").read_text())["mcpServers"]
    tok = servers[0]["headers"][0]["value"].removeprefix("Bearer ")
    with db.SessionLocal() as s:
        assert auth.find_session(s, tok) is None  # revoked after the answer
    agent._proc["acp"].close()
    assert agent.docs_tool({"title": "mcp__docs__document_list"}) and agent.docs_tool({"title": "docs.document_get"})
    assert not agent.docs_tool({"title": "mcp__evil__document_list"}) and not agent.docs_tool({"title": "Bash", "rawInput": {"cmd": "docs"}})
    assert not agent.docs_tool({"title": "mcp__docs__rm_rf"})
    assert all("@" in p.split("/")[-1] for a in agent.AGENTS.values() for p in a["packages"])  # versioned packages


# --- S5, S16, S15, N4: intake and mail-in -------------------------------------------------------------------------

def test_intake_code_is_checked_before_anything_is_forwarded(client, monkeypatch):
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    called = []
    monkeypatch.setattr(intake_server, "_client", lambda timeout: called.append(1))
    ic = TestClient(intake_server.app)
    assert ic.post("/i/%2e%2e/capture", content=b"x").status_code == 404
    assert ic.post("/i/abc%23x/capture", content=b"x").status_code == 404
    assert not called
    with pytest.raises(Exception):
        intake_server._path("a" * 22 + "?x")
    assert intake_server._path("A" * 24) == "/api/v1/intake/" + "A" * 24
    r = ic.post("/i/" + "A" * 24 + "/capture", content=b"x", headers={"Content-Length": str(10 ** 12)})
    assert r.status_code == 413 and not called  # S16: refused before the body is read


def test_intake_service_worker_is_scoped_to_the_link():
    """W10: the intake app opens offline; its service worker covers only its own link and asks nothing of Docs."""
    from app import intake_server
    ic = TestClient(intake_server.app)
    code = "B" * 24
    r = ic.get(f"/i/{code}/sw.js")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/javascript")
    assert r.headers["service-worker-allowed"] == f"/i/{code}" and "method !== 'GET'" in r.text
    assert ic.get("/i/a%2F..%2Fb/sw.js").status_code == 404


def test_intake_rate_counters_are_cleaned(monkeypatch):
    from app import intake_server
    intake_server._hits.clear()
    for i in range(50):
        intake_server._limit(f"10.0.0.{i}")
    intake_server._swept[0] = -1000
    monkeypatch.setattr(intake_server.time, "monotonic", lambda: 10 ** 9)
    intake_server._limit("10.9.9.9")
    assert list(intake_server._hits) == ["10.9.9.9"]


def test_mx_limits_messages_per_address():
    from app import mx_server
    mx_server._seen.clear()
    assert all(mx_server.allow("198.51.100.1", now=1000 + i) for i in range(10))
    assert not mx_server.allow("198.51.100.1", now=1011)
    assert mx_server.allow("198.51.100.2", now=1011) and mx_server.allow("198.51.100.1", now=1100)


def test_internal_listener_serves_only_intake_routes(tmp_path, monkeypatch):
    import httpx
    from app.config import settings
    sock = Path("/tmp") / f"docs-test-{os.getpid()}.sock"
    monkeypatch.setenv("DOCS_INTERNAL_SOCKET", str(sock))
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver")
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "files")
    monkeypatch.setattr(settings, "secret_key", "test-secret")
    from conftest import database_url
    from app.main import create_app
    app = create_app(database_url(tmp_path), jobs=False)
    with TestClient(app) as c:
        code = c.get(f"{API}/intake-link").json()["code"]
        assert c.get(f"{API}/intake/{code}", headers={"X-Docs-Intake-Token": "secret"}).status_code == 404  # not on the main port
        with httpx.Client(transport=httpx.HTTPTransport(uds=str(sock)), base_url="http://docs") as inner:
            assert inner.get(f"/api/v1/intake/{code}", headers={"X-Docs-Intake-Token": "secret"}).json()["name"]
            assert inner.get("/api/v1/documents").status_code == 404 and inner.get("/docs").status_code == 404
            assert inner.get(f"/api/v1/intake/{code}").status_code == 401
        assert oct(os.stat(sock).st_mode & 0o777) == "0o660"


# --- S10, S11, S12 ------------------------------------------------------------------------------------------------

def test_master_data_audit_views_and_asn_between_people(client, two):
    me, bob = two
    login(client, "me")
    d = upload(client, "geheim.txt", b"Admin Geheimnis", "text/plain")
    client.patch(f"{API}/documents/{d['id']}", json={"asn": 7})
    view = client.post(f"{API}/views", json={"name": "Meine", "query": {"tag": "x"}}).json()
    login(client, "bob")
    r = client.post(f"{API}/tags", json={"name": "Neu"})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    assert client.post(f"{API}/correspondents", json={"name": "HDI"}).json()["code"] == "admin_required"
    assert client.post(f"{API}/doc-types", json={"name": "Neu"}).json()["code"] == "admin_required"
    wf = client.get(f"{API}/workflows").json()["items"][0]
    assert client.post(f"{API}/workflows", json={**wf, "enabled": False}).json()["code"] == "admin_required"
    assert client.delete(f"{API}/views/{view['id']}").status_code == 404
    entries = client.get(f"{API}/audit").json()["items"]
    assert all(e["document_id"] != d["id"] for e in entries) and all(e["actor"] in ("bob",) for e in entries if not e["document_id"])
    assert client.get(f"{API}/audit", params={"document_id": d["id"]}).status_code == 404
    mine = upload(client, "b.txt", b"Bob", "text/plain")
    r = client.patch(f"{API}/documents/{mine['id']}", json={"asn": 7})
    assert r.status_code == 409 and "geheim" not in r.json()["detail"]
    login(client, "me")
    assert client.post(f"{API}/tags", json={"name": "Neu"}).status_code == 200


def test_counts_only_cover_what_the_person_may_read(client, two, monkeypatch):
    """Tag, correspondent and type counts and the quarantine count do not tell about other people's documents."""
    from app import filecheck, sandbox
    login(client, "me")
    d = upload(client, "r.pdf", pdf_with_text("Stadtwerke Musterstadt GmbH\nRechnung Nr. 4711\nBetrag: 123,45 EUR"))
    tag = client.post(f"{API}/tags", json={"name": "Geheim"}).json()
    corr = client.post(f"{API}/correspondents", json={"name": "Stadtwerke"}).json()
    client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Stadtwerke"})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Geheim"]})
    real = sandbox.check

    def suspicious(data, name, ctype):
        res = real(data, name, ctype)
        res.raise_to(filecheck.SUSPICIOUS, "Test finding.")
        return res
    monkeypatch.setattr(sandbox, "check", suspicious)
    client.post(f"{API}/documents/upload", files={"files": ("v.txt", b"held", "text/plain")})
    monkeypatch.setattr(sandbox, "check", real)
    count = lambda items, id_: next(x["count"] for x in items if x["id"] == id_)  # noqa: E731
    assert count(client.get(f"{API}/tags").json()["items"], tag["id"]) == 1
    assert count(client.get(f"{API}/correspondents").json()["items"], corr["id"]) == 1
    assert client.get(f"{API}/info").json()["counts"]["quarantine"] == 1
    login(client, "bob")
    assert count(client.get(f"{API}/tags").json()["items"], tag["id"]) == 0
    assert count(client.get(f"{API}/correspondents").json()["items"], corr["id"]) == 0
    assert all(x["count"] == 0 for x in client.get(f"{API}/doc-types").json()["items"])
    assert client.get(f"{API}/info").json()["counts"]["quarantine"] == 0


def test_actor_header_needs_the_service_token(client):
    d = upload(client, "a.txt", b"Text", "text/plain")
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["x"]}, headers={"X-Docs-Actor": "admin-spoof"})
    actors = {e["actor"] for e in client.get(f"{API}/audit").json()["items"]}
    assert "admin-spoof" not in actors


def test_hosts_and_cross_site_writes_without_sign_in(client, monkeypatch):
    monkeypatch.delenv("DOCS_ALLOWED_HOSTS")
    evil = TestClient(client.app, base_url="http://rebind.evil.example")
    assert evil.get(f"{API}/documents").json()["code"] == "bad_host"
    assert TestClient(client.app, base_url="http://192.168.1.20:8090").get(f"{API}/me").status_code == 200
    local = TestClient(client.app, base_url="http://localhost:8090")
    r = local.post("/share", files={"files": ("x.txt", b"csrf", "text/plain")}, headers={"Origin": "https://evil.example"}, follow_redirects=False)
    assert r.status_code == 403 and r.json()["code"] == "foreign_origin"
    assert local.post(f"{API}/tags", json={"name": "x"}, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert local.post(f"{API}/tags", json={"name": "y"}, headers={"Origin": "http://localhost:8090"}).status_code == 200


# --- S14: internal addresses ------------------------------------------------------------------------------------

def test_internal_addresses_need_an_allowlist(client):
    from app import net
    r = client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": "http://127.0.0.1:8080/api"}})
    assert r.status_code == 400 and r.json()["code"] == "internal_address"
    for url in ("http://134744073/", "http://0x7f000001/", "http://[::1]/", "http://10.1.2.3/", "http://localhost/"):
        r = client.post(f"{API}/notify/channels", json={"kind": "ntfy", "config": {"url": url}})
        assert r.json().get("code") == "internal_address" or url == "http://134744073/", url
    assert str(net.parse_ip("134744072")) == "8.8.8.8" and str(net.parse_ip("127.1")) == "127.0.0.1"
    assert client.post(f"{API}/network", json={"allow_internal": ["10.1.2.0/24"]}).status_code == 200
    assert client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": "http://10.1.2.3/hook"}}).status_code == 200
    r = client.post(f"{API}/import/check", json={"kind": "paperless_api", "url": "http://127.0.0.1:8000", "token": "t"}).json()
    assert not r["ok"] and "internal" in r["message"]
    from app import ai
    assert ai.is_external("http://134744072/") and not ai.is_external("http://llm:8080")


def test_paperless_next_page_must_stay_on_the_same_server(monkeypatch):
    from app import importer
    monkeypatch.setattr("socket.getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 0))])
    src = importer.PaperlessApi("https://paperless.example.org", "tok")
    pages = {"tags/": {"results": [{"id": 1}], "next": "https://evil.example/api/tags/?page=2"}}
    monkeypatch.setattr(src, "_get", lambda path, **p: pages.get(path) or {"results": []})
    with pytest.raises(Exception) as e:
        list(src._all("tags/"))
    assert "another server" in str(e.value)


# --- S17, W5: checks before anything is created; the quarantine ---------------------------------------------------

def test_refused_camera_image_leaves_no_half_document(client):
    r = client.post(f"{API}/capture", files=[("pdf", ("s.pdf", pdf_with_text("Scan"), "application/pdf")),
                                             ("images", ("p1.jpg", b"MZ\x90\x00" + b"\x00" * 100, "image/jpeg"))])
    assert r.status_code == 422 and r.json()["code"] == "rejected"
    assert client.get(f"{API}/documents").json()["total"] == 0
    assert any(e["action"] == "reject" for e in client.get(f"{API}/audit").json()["items"])


def test_quarantine_list_release_discard(client, monkeypatch):
    from app import filecheck, sandbox
    real = sandbox.check

    def suspicious(data, name, ctype):
        res = real(data, name, ctype)
        if b"VERDACHT" in data:
            res.raise_to(filecheck.SUSPICIOUS, "Test finding.")
        return res
    monkeypatch.setattr(sandbox, "check", suspicious)
    for n in (1, 2):
        r = client.post(f"{API}/documents/upload", files={"files": (f"v{n}.txt", f"VERDACHT {n}".encode(), "text/plain")}).json()
        assert r["errors"][0]["status"] == 202 and r["errors"][0]["code"] == "quarantined"
    held = client.get(f"{API}/quarantine").json()["items"]
    assert len(held) == 2 and held[0]["reason"] == "Test finding." and held[0]["size"] and held[0]["user"] == "me"
    doc = client.post(f"{API}/quarantine/{held[0]['id']}/release").json()["document_id"]
    assert "quarantine" in client.get(f"{API}/documents/{doc}").json()["note"]
    assert client.post(f"{API}/quarantine/{held[1]['id']}/discard").status_code == 204
    assert client.get(f"{API}/quarantine").json()["items"] == []
    assert client.get(f"{API}/info").json()["counts"]["quarantine"] == 0


# --- S6, S18, W6, W7, W11, B9, P1, P2, P3, N7 and the smaller items ------------------------------------------------

def test_contract_reminder_recorded_once_with_long_names(client, monkeypatch):
    from datetime import date, timedelta
    from app import contracts, db, notify
    sent = []
    monkeypatch.setattr(notify, "send", lambda *a, **k: sent.append(a) or [])
    client.post(f"{API}/contracts", json={"name": "Lebensversicherung " + "x" * 120, "kind": "insurance",
                                          "notice_until": (date.today() + timedelta(days=10)).isoformat()})
    with db.SessionLocal() as s:
        assert contracts.daily(s) == 1 and contracts.daily(s) == 0
    assert len(sent) == 1


def test_backup_readme_names_what_the_database_copy_holds(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "b"))
    r = client.post(f"{API}/backups", json={"label": ""}).json()
    text = (tmp_path / "b" / r["name"] / "README.txt").read_text()
    assert "password hashes" in text and "No passwords or keys are included." not in text


def test_folder_source_keep_does_not_read_seen_files_again(client, tmp_path, monkeypatch):
    from app import sources
    share = tmp_path / "consume" / "keep"
    share.mkdir(parents=True)
    for i in range(3):
        (share / f"f{i}.txt").write_bytes(f"Datei {i}".encode())
    src = client.post(f"{API}/sources", json={"name": "k", "kind": "folder", "path": str(share), "after": "keep"}).json()
    reads = []
    real = sources._take
    monkeypatch.setattr(sources, "_take", lambda x, ref: reads.append(ref) or real(x, ref))
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 3
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 0
    assert len(reads) == 3  # the second run reads nothing
    (share / "f9.txt").write_bytes(b"neu")
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 1


def test_mail_in_names_dropped_attachments_and_keeps_the_text(client, monkeypatch):
    from email.message import EmailMessage
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    me = client.get(f"{API}/me").json()
    client.post(f"{API}/inbox", json={"domain": "docs.example.com", "senders": {me["id"]: ["k@example.org"]}})
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "k@example.org", "me@docs.example.com", "Rechnung"
    msg.set_content("Hallo, anbei die Rechnung.")
    msg.add_attachment(pdf_with_text("Rechnung 1"), maintype="application", subtype="pdf", filename="r.pdf")
    msg.add_attachment(b"MZ\x90\x00" + b"\x00" * 100, maintype="application", subtype="octet-stream", filename="tool.exe")
    r = client.post(f"{API}/inbox/receive", content=bytes(msg), headers={"X-Docs-Intake-Token": "secret", "X-Envelope-From": "k@example.org",
                                                                         "X-Envelope-To": "me@docs.example.com"})
    doc = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert "1 attachment(s) not taken: tool.exe" in doc["note"] and "anbei die Rechnung" in doc["note"]


def test_export_takes_all_filters_and_says_when_truncated(client, monkeypatch):
    for n in range(3):
        upload(client, f"brief{n}.txt", f"Brief {n} Inhalt".encode(), "text/plain")
    r = client.get(f"{API}/export", params={"status": "inbox", "q": "Inhalt"})
    assert r.status_code == 200 and "X-Docs-Truncated" not in r.headers
    monkeypatch.setenv("DOCS_EXPORT_MAX", "2")
    r = client.get(f"{API}/export", params={"q": "請求書 Inhalt"})
    assert r.headers.get("X-Docs-Truncated") is None or r.headers["X-Docs-Truncated"] == "1"
    assert "filename*=UTF-8''" in r.headers["content-disposition"] and "%E8%AB%8B" in r.headers["content-disposition"]
    assert client.get(f"{API}/export").headers["X-Docs-Truncated"] == "1"
    assert client.get(f"{API}/documents", params={"limit": 1, "offset": 2}).json()["total"] == 3


def test_errors_follow_accept_language_and_carry_codes(client):
    r = client.get(f"{API}/documents/nope", headers={"Accept-Language": "de-DE,de;q=0.9"})
    assert r.status_code == 404 and r.json()["detail"] == "Dokument nicht gefunden."
    assert client.get(f"{API}/documents/nope").json()["detail"] == "Document not found."
    from app import i18n
    assert i18n.detail("Please check: IBAN x", "needs_review", "de") == "Bitte prüfen: IBAN x"


def test_transfer_warnings_are_machine_readable(client, monkeypatch):
    from app import banking
    monkeypatch.setattr(banking, "iban_report", lambda *a, **k: {"warnings": ["Neue IBAN für diesen Empfänger."]})
    acc = client.post(f"{API}/accounts", json={"name": "Giro", "iban": "DE89370400440532013000"}).json()
    r = client.post(f"{API}/transfers", json={"account_id": acc["id"], "items": [{"name": "Stadtwerke", "iban": "DE02120300000000202051",
                                                                                     "amount": 10, "purpose": "R1"}]})
    assert r.status_code == 409 and r.json()["needs_review"] is True and r.json()["code"] == "needs_review"


def test_upload_routes_do_not_block_the_event_loop():
    import inspect
    from app import api_banking, api_documents, api_intake
    for fn in (api_documents.upload, api_documents.capture, api_banking.import_statement, api_intake.intake_upload, api_intake.intake_capture):
        assert not inspect.iscoroutinefunction(fn), fn.__name__  # run in the thread pool (P1)


def test_suggestion_pool_is_per_space(client):
    from app import auth, db, masterdata
    sp = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    for n in (1, 2):
        x = upload(client, f"f{n}.txt", f"Zulieferer Kontrakt Lagerhalle Spedition {n}".encode(), "text/plain")
        client.patch(f"{API}/documents/{x['id']}", json={"correspondent": "Spedition Meier"})
    with db.SessionLocal() as s:
        mine = auth.personal_space(s, auth.first_admin(s)).id
        learned = {c["name"]: c.get("learned") for c in masterdata.pool(s, mine)["correspondents"]}
        other = {c["name"]: c.get("learned") for c in masterdata.pool(s, sp["id"])["correspondents"]}
    assert learned["Spedition Meier"] and not other["Spedition Meier"]


def test_date_workflows_run_once_a_day(client, monkeypatch):
    from datetime import date, datetime, time, timedelta
    from app import db, workflows
    calls = []
    monkeypatch.setattr(workflows, "run_actions", lambda ctx, wf, d: calls.append(d.id) or [])
    d = upload(client, "r.txt", b"Rechnung", "text/plain")
    client.patch(f"{API}/documents/{d['id']}", json={"due_date": (date.today() + timedelta(days=1)).isoformat()})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["unpaid"]})
    with db.SessionLocal() as s:
        workflows.daily(s, datetime.combine(date.today(), time(9)))
        workflows.daily(s, datetime.combine(date.today(), time(9, 5)))
    assert calls == [d["id"]]


def test_unwritable_folders_are_named_at_start(monkeypatch, caplog):
    from app import main
    monkeypatch.setattr(main.os if hasattr(main, "os") else os, "access", lambda p, m: False)
    problems = main.check_folders()
    assert problems and "not writable" in problems[0] and "chown" in problems[0]


def test_calendar_link_renews_and_api_docs_need_sign_in(client, two):
    login(client, "bob")
    old = client.get(f"{API}/notify/channels").json()
    path = "/calendar/" + old["calendar_url"].rsplit("/calendar/", 1)[1]
    assert client.get(path).status_code == 200 and old["calendar_expires"]
    new = client.post(f"{API}/notify/calendar/renew").json()
    assert client.get(path).status_code == 404 and new["calendar_url"] != old["calendar_url"]
    assert client.get("/calendar/x.y.z.ä.ics").status_code == 404
    assert client.get("/openapi.json").status_code == 200
    client.cookies.clear()
    assert client.get("/openapi.json").status_code == 401 and client.get("/docs").status_code == 401


def test_app_shell_gets_security_headers(client):
    r = client.get("/health")
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"] and r.headers["referrer-policy"] == "same-origin"
    assert "content-security-policy" not in client.get(f"{API}/me").headers


def test_sandbox_needs_its_token(monkeypatch):
    from app import sandbox_server
    sc = TestClient(sandbox_server.app)
    monkeypatch.delenv("DOCS_SANDBOX_TOKEN", raising=False)
    assert sc.post("/v1/check", content=b"x").status_code == 503
    monkeypatch.setenv("DOCS_SANDBOX_TOKEN", "a-long-sandbox-token")
    assert sc.post("/v1/check", content=b"x", headers={"X-Sandbox-Token": "wrong"}).status_code == 401


def test_admin_commands_refuse_other_people(client, two):
    from app.commands import REGISTRY
    login(client, "bob")
    for name, cmd in REGISTRY.items():
        if not cmd.admin or "{" in cmd.path:
            continue
        r = client.request(cmd.method, f"{API}{cmd.path}", json={} if cmd.method not in ("GET", "DELETE") else None)
        assert r.status_code in (403, 422), (name, r.status_code)
        if r.status_code == 403:
            assert r.json()["code"] == "admin_required", name


def test_regex_rules_are_limited(client):
    r = client.post(f"{API}/tags", json={"name": "Böse", "matching": "regex", "match": "(a+)+$"})
    assert r.status_code == 400 and r.json()["code"] == "bad_regex"
    assert client.post(f"{API}/tags", json={"name": "Gut", "matching": "regex", "match": r"rechnung\s+nr"}).status_code == 200


def _pdf(objects: list[bytes]) -> bytes:
    """A PDF from numbered object bodies (1 = catalog) with a correct cross-reference table."""
    out, offsets = b"%PDF-1.7\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)


def test_pdf_check_ignores_names_inside_binary_streams_but_finds_real_actions():
    """A phone scan's JPEG data can contain the bytes '/JS' by chance: that is no JavaScript (found in the integration
    run: every such scan went to quarantine). Real actions are still found, also behind a fake stream in a string."""
    from app import filecheck
    page = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] /Resources << /XObject << /Im 4 0 R >> >> >>"]
    jpeg = b"\xff\xd8\xff\xe0" + b"\x14=\xcd/JS\x1dY\x87/Launch\x00/XFA\x93" * 50 + b"\xff\xd9"
    image = b"<< /Type /XObject /Subtype /Image /Width 1 /Height 1 /BitsPerComponent 8 /ColorSpace /DeviceRGB " \
            b"/Filter /DCTDecode /Length %d >>\nstream\n" % len(jpeg) + jpeg + b"\nendstream"
    assert filecheck.check(_pdf(page + [image]), "scan.pdf", "application/pdf").status == filecheck.CLEAN
    js = [b"<< /Type /Catalog /Pages 2 0 R /OpenAction 5 0 R >>", *page[1:], b"(fake <</Length 5>> stream\n)",
          b"<< /S /JavaScript /JS (app.alert(1)) >>", b"(endstream)"]
    r = filecheck.check(_pdf(js), "x.pdf", "application/pdf")
    assert r.status == filecheck.SUSPICIOUS and "PDF contains JavaScript." in r.reasons
