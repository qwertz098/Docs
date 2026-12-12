"""Second review (fable-review2.md): H1, H2, M1–M7, M9 and the smaller items."""
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import settle_passwords
from test_core import API
from test_security import PROXY_SECRET, _proxied, login, two  # noqa: F401  (fixture)


# --- H1: CSP and the intake fallback --------------------------------------------------------------------------------

def test_csp_allows_the_intake_origin(client, monkeypatch):
    assert "connect-src 'self';" in client.get("/").headers["content-security-policy"]
    monkeypatch.setenv("DOCS_INTAKE_URL", "https://in.docs.example.com/")
    csp = client.get("/").headers["content-security-policy"]
    assert "connect-src 'self' https://in.docs.example.com;" in csp
    monkeypatch.setenv("DOCS_INTAKE_URL", "javascript:alert(1)")
    assert "connect-src 'self';" in client.get("/").headers["content-security-policy"]


# --- H2: proxy headers need the shared secret --------------------------------------------------------------------------

def test_proxy_headers_need_the_shared_secret(client, two, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DOCS_AUTH_PROXY", "external")
    h = {"Remote-User": "me", "Remote-Groups": "docs-admins"}
    # a proxy host without the forward-auth snippet: trusted address, but no or a wrong secret
    assert _proxied(client, monkeypatch, ("172.18.0.3", 41000), secret=None).get(f"{API}/me", headers=h).status_code == 401
    assert _proxied(client, monkeypatch, ("172.18.0.3", 41000), secret="x" * 40).get(f"{API}/me", headers=h).status_code == 401
    inside = _proxied(client, monkeypatch, ("172.18.0.3", 41000))
    assert inside.get(f"{API}/me", headers=h).json()["via"] == "proxy"
    # the right secret from an address that is not trusted is still ignored
    assert _proxied(client, monkeypatch, ("192.0.2.9", 41000)).get(f"{API}/me", headers=h).status_code == 401
    # a short secret counts as none
    monkeypatch.setenv("DOCS_PROXY_SECRET", "short")
    assert inside.get(f"{API}/me", headers={**h, "X-Docs-Proxy-Secret": "short"}).status_code == 401


def test_start_refuses_a_proxy_without_secret(monkeypatch, tmp_path):
    from app import auth
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setattr(auth.settings, "auth", "local")
    monkeypatch.delenv("DOCS_PROXY_SECRET", raising=False)
    with pytest.raises(SystemExit):
        auth.check_proxy_setup()
    f = tmp_path / "secret"
    f.write_text("y" * 64)
    monkeypatch.setenv("DOCS_PROXY_SECRET_FILE", str(f))
    auth.check_proxy_setup()
    assert auth.proxy_secret() == "y" * 64


# --- M6: sessions of the sign-in service end with a reset ----------------------------------------------------------

def test_sign_in_service_sessions_end_after_a_reset(client, two, monkeypatch):  # noqa: F811
    me, bob = two
    monkeypatch.setenv("DOCS_AUTH_PROXY", "external")
    monkeypatch.setenv("DOCS_AUTH_PORTAL_URL", "https://auth.example.org")
    inside = _proxied(client, monkeypatch, ("172.18.0.3", 41000))
    h = {"Remote-User": "bob"}
    inside.cookies.set("authelia_session", "old-session-of-bob")
    assert inside.get(f"{API}/me", headers=h).status_code == 200
    login(client, "me")
    assert client.post(f"{API}/users/{bob}/password-reset", json={"admin_password": "admin-secret-pw"}).status_code == 200
    r = inside.get(f"{API}/me", headers=h)
    assert r.status_code == 401 and r.json()["code"] == "session_revoked" and r.json()["redirect"] == "https://auth.example.org/logout"
    inside.cookies.set("authelia_session", "new-session-after-sign-in")  # Authelia issues a new session at sign-in
    assert inside.get(f"{API}/me", headers=h).json()["login"] == "bob"
    # "sign out everywhere" through the service ends the service sessions for Docs as well
    settle_passwords("bob")
    inside.post(f"{API}/auth/logout?all=1", headers=h)
    assert inside.get(f"{API}/me", headers=h).json()["code"] == "session_revoked"


def test_own_password_change_keeps_the_current_service_session(client, two, monkeypatch, tmp_path):  # noqa: F811
    me, bob = two
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setenv("DOCS_AUTHELIA_USERS_FILE", str(tmp_path / "users.yml"))
    inside = _proxied(client, monkeypatch, ("172.18.0.3", 41000))
    inside.cookies.set("authelia_session", "this-device")
    h = {"Remote-User": "bob"}
    other = _proxied(client, monkeypatch, ("172.18.0.3", 41001))
    other.cookies.set("authelia_session", "stolen-elsewhere")
    assert inside.get(f"{API}/me", headers=h).status_code == 200 and other.get(f"{API}/me", headers=h).status_code == 200
    r = inside.post(f"{API}/account/password", headers=h, json={"current": "bob-secret-pw", "new": "ganz-neues-pw-1"})
    assert r.status_code == 204, r.text
    assert inside.get(f"{API}/me", headers=h).status_code == 200
    assert other.get(f"{API}/me", headers=h).json()["code"] == "session_revoked"


# --- M1: folder sources remember refused files ----------------------------------------------------------------------

def _suspicious(monkeypatch):
    from app import filecheck, sandbox
    real = sandbox.check

    def check(data, name, ctype):
        res = real(data, name, ctype)
        if b"VERDACHT" in data:
            res.raise_to(filecheck.SUSPICIOUS, "Test finding.")
        if b"KAPUTT" in data:
            res.raise_to(filecheck.REJECTED, "Test refusal.")
        return res
    monkeypatch.setattr(sandbox, "check", check)


def test_folder_source_quarantines_once_and_moves_refused_files(client, tmp_path, monkeypatch):
    from app import sources
    _suspicious(monkeypatch)
    share = tmp_path / "consume" / "scanner"
    share.mkdir(parents=True)
    (share / "a-verdacht.txt").write_bytes(b"VERDACHT 1")
    (share / "b-kaputt.txt").write_bytes(b"KAPUTT 1")
    (share / "c-gut.txt").write_bytes(b"gut")
    src = client.post(f"{API}/sources", json={"name": "s", "kind": "folder", "path": str(share), "after": "move"}).json()
    r = client.post(f"{API}/sources/{src['id']}/run").json()
    assert r["documents"] == 1 and r["failed"] == 2
    assert (share / sources.REJECTED_DIR / "a-verdacht.txt").exists() and (share / sources.REJECTED_DIR / "b-kaputt.txt").exists()
    assert (share / sources.DONE_DIR / "c-gut.txt").exists()
    # the same content again under another name: not checked again, no second quarantine entry
    (share / "d-wieder.txt").write_bytes(b"VERDACHT 1")
    assert client.post(f"{API}/sources/{src['id']}/run").json()["failed"] == 0
    assert len(client.get(f"{API}/quarantine").json()["items"]) == 1
    assert (share / sources.REJECTED_DIR / "d-wieder.txt").exists()


def test_folder_source_keep_remembers_refused_files_and_does_not_block_the_window(client, tmp_path, monkeypatch):
    from app import sources
    _suspicious(monkeypatch)
    share = tmp_path / "consume" / "keep"
    share.mkdir(parents=True)
    for i in range(3):
        (share / f"a{i}.txt").write_bytes(f"VERDACHT {i}".encode())
    src = client.post(f"{API}/sources", json={"name": "k", "kind": "folder", "path": str(share), "after": "keep"}).json()
    with __import__("app.db", fromlist=["SessionLocal"]).SessionLocal() as s:
        from app.commands import Context
        x = s.get(sources.Source, src["id"])
        assert sources.run(Context(s, "t", "ui"), x, limit=3).failed == 3
    (share / "z-gut.txt").write_bytes(b"gut")
    reads = []
    real = sources._take
    monkeypatch.setattr(sources, "_take", lambda x, ref: reads.append(ref) or real(x, ref))
    with __import__("app.db", fromlist=["SessionLocal"]).SessionLocal() as s:
        x = s.get(sources.Source, src["id"])
        out = sources.run(Context(s, "t", "ui"), x, limit=3)
    assert out.documents == 1 and out.failed == 0 and [Path(r).name for r in reads] == ["z-gut.txt"]
    assert len(client.get(f"{API}/quarantine").json()["items"]) == 3  # each once


# --- M2: MCP under the real host names ------------------------------------------------------------------------------

def test_mcp_answers_under_the_configured_host_names(client, monkeypatch):
    monkeypatch.setenv("DOCS_PUBLIC_URL", "https://docs.example.com")
    monkeypatch.setenv("DOCS_LAN_HOST", "docs.home.arpa")
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    head = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25"}
    for host in ("docs.example.com", "docs.home.arpa:8443", "docs:8080", "localhost", "192.168.1.5:8090"):
        assert client.post("/mcp/", json=body, headers={**head, "Host": host}).status_code != 421, host
    # the intake host passes the app's host list (its pages), but /mcp does not answer there
    monkeypatch.setenv("DOCS_INTAKE_URL", "https://in.docs.example.com")
    assert client.post("/mcp/", json=body, headers={**head, "Host": "in.docs.example.com"}).status_code == 421
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "*")
    from app import main
    assert main.mcp_hosts() is None


# --- M4: password hashing is limited, attempts are counted before the hash ------------------------------------------

def test_password_hashing_runs_at_most_two_at_a_time(monkeypatch):
    from app import auth
    running, peak = [0], [0]
    lock = threading.Lock()
    real = auth.hashlib.scrypt

    def slow(*a, **k):
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        time.sleep(0.05)
        with lock:
            running[0] -= 1
        return real(*a, **k)
    monkeypatch.setattr(auth.hashlib, "scrypt", slow)
    stored = auth.hash_password("x" * 12)
    threads = [threading.Thread(target=auth.check_password, args=("x" * 12, stored)) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert 1 <= peak[0] <= 2


def test_attempt_is_counted_before_the_hash(client, two, monkeypatch):  # noqa: F811
    from app import auth, db
    seen = []
    real = auth.check_password

    def spy(pw, stored):
        with db.SessionLocal() as s:
            row = s.get(auth.LoginThrottle, "pair:bob|testclient")
            seen.append(row.failures if row else 0)
        return real(pw, stored)
    monkeypatch.setattr(auth, "check_password", spy)
    client.cookies.clear()
    assert client.post(f"{API}/auth/login", json={"login": "bob", "password": "wrong-wrong"}).status_code == 401
    assert seen == [1]
    assert client.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"}).status_code == 200
    with db.SessionLocal() as s:
        assert s.get(auth.LoginThrottle, "pair:bob|testclient") is None  # a success starts over


def test_nobody_else_can_lock_an_account(client, two, monkeypatch):  # noqa: F811
    client.cookies.clear()
    attacker = TestClient(client.app, client=("198.51.100.66", 40000))
    for _ in range(5):
        attacker.post(f"{API}/auth/login", json={"login": "bob", "password": "wrong-wrong"})
    assert attacker.post(f"{API}/auth/login", json={"login": "bob", "password": "bob-secret-pw"}).status_code == 429
    assert login(client, "bob")["login"] == "bob"  # from bob's own address the account still works
    r = attacker.post(f"{API}/auth/login", json={"login": "me", "password": "wrong-wrong"})
    assert r.status_code == 401  # the address alone is slowed down only after 10 failures


def test_wait_message_uses_the_singular(client):
    from app import i18n
    assert i18n.detail("Too many failed sign-ins; try again in 1 second.", "too_many_attempts", "de").endswith("in 1 Sekunde erneut versuchen.")
    assert i18n.detail("Too many failed sign-ins; try again in 5 seconds.", "too_many_attempts", "de").endswith("in 5 Sekunden erneut versuchen.")


# --- M7: release from the quarantine says where the document went ---------------------------------------------------

def test_release_says_whether_the_admin_can_open_the_document(client, two, monkeypatch):  # noqa: F811
    me, bob = two
    _suspicious(monkeypatch)
    login(client, "bob")
    assert client.post(f"{API}/documents/upload", files={"files": ("v.txt", b"VERDACHT bob", "text/plain")}).json()["errors"][0]["status"] == 202
    login(client, "me")
    held = client.get(f"{API}/quarantine").json()["items"][0]
    out = client.post(f"{API}/quarantine/{held['id']}/release").json()
    assert out["readable"] is False and out["space_name"] == "Bob"
    assert client.get(f"{API}/documents/{out['document_id']}").status_code == 404
    login(client, "bob")
    assert client.post(f"{API}/quarantine/{held['id']}/release").status_code == 403  # the second person must not


# --- forced password change everywhere, setting passwords, mail addresses --------------------------------------------

def test_forced_password_change_also_holds_for_agents(client, two):  # noqa: F811
    from app import auth, commands, db
    me, bob = two
    with db.SessionLocal() as s:
        s.get(auth.User, bob).must_change_password = True
        s.commit()
        ctx = commands.Context(s, "agent for bob", "mcp", bob)
        with pytest.raises(commands.CommandError) as e:
            commands.run(ctx, "document.list", {})
        assert e.value.code == "password_change_required"
        assert commands.run(ctx, "me", {}).login == "bob"  # who am I still works


def test_setting_a_password_needs_the_admins_own(client, two):  # noqa: F811
    me, bob = two
    login(client, "me")
    r = client.post(f"{API}/users", json={"name": "Carol", "login": "carol", "password": "carol-secret-pw"})
    assert r.status_code == 403 and r.json()["code"] == "bad_password"
    r = client.post(f"{API}/users", json={"name": "Carol", "login": "carol", "password": "carol-secret-pw", "admin_password": "admin-secret-pw"})
    assert r.status_code == 200 and r.json()["must_change_password"]
    login(client, "bob")
    r = client.post(f"{API}/users", json={"name": "Dan", "login": "dan", "password": "dan-secret-pw-1", "admin_password": "bob-secret-pw"})
    assert r.status_code == 403  # the second person must not


def test_agents_cannot_propose_passwords(client, two):  # noqa: F811
    from app import commands, db
    me, bob = two
    with db.SessionLocal() as s:
        with pytest.raises(commands.CommandError) as e:
            commands.run(commands.Context(s, "agent for me", "mcp", me), "user.save", {"name": "X", "login": "x", "password": "pw-pw-pw-pw-pw"})
        assert e.value.code == "people_only"


def test_same_password_has_its_own_code(client, two):  # noqa: F811
    login(client, "bob")
    r = client.post(f"{API}/account/password", json={"current": "bob-secret-pw", "new": "bob-secret-pw"})
    assert r.status_code == 400 and r.json()["code"] == "same_password"


def test_authelia_needs_mail_addresses_and_writes_after_the_commit(client, two, monkeypatch, tmp_path):  # noqa: F811
    import yaml
    from app import authelia
    me, bob = two
    users_file = tmp_path / "authelia" / "users_database.yml"
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setenv("DOCS_AUTHELIA_USERS_FILE", str(users_file))
    login(client, "me")
    r = client.post(f"{API}/users", json={"name": "Carol", "login": "carol"})
    assert r.status_code == 400 and r.json()["code"] == "email_required"
    assert client.post(f"{API}/users", json={"name": "Carol", "login": "carol", "email": "carol@example.org"}).status_code == 200
    assert "carol" in yaml.safe_load(users_file.read_text())["users"]
    # a failing commit leaves the file as it was
    calls = []
    monkeypatch.setattr(authelia, "write_users", lambda s: calls.append(1))
    r = client.post(f"{API}/users", json={"name": "Dup", "login": "carol", "email": "d@example.org"})
    assert r.status_code == 409 and calls == []
    # a file that cannot be written: the change is saved, no 500, and it is written again later
    monkeypatch.undo()
    monkeypatch.setenv("DOCS_AUTH_PROXY", "authelia")
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver")
    monkeypatch.setenv("DOCS_AUTHELIA_USERS_FILE", str(users_file))
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    real = authelia.write_users

    def broken(s):
        raise OSError("disk full")
    monkeypatch.setattr(authelia, "write_users", broken)
    r = client.post(f"{API}/users", json={"name": "Eve", "login": "eve", "email": "eve@example.org"})
    assert r.status_code == 200 and authelia._pending[0]
    monkeypatch.setattr(authelia, "write_users", real)
    authelia.retry_pending()
    assert "eve" in yaml.safe_load(users_file.read_text())["users"] and not authelia._pending[0]


# --- M3: back to the page past the service worker ------------------------------------------------------------------

def test_auth_return_only_goes_to_own_pages(client):
    assert client.get(f"{API}/auth/return?to=/documents?q=x", follow_redirects=False).headers["location"] == "/documents?q=x"
    for bad in ("//evil.example/", "https://evil.example/", "/\\evil.example"):
        assert client.get(f"{API}/auth/return", params={"to": bad}, follow_redirects=False).headers["location"] == "/"


# --- intake: quarantine is 202, security headers, invalid links ------------------------------------------------------

def test_quarantined_scan_answers_202(client, monkeypatch):
    from conftest import pdf_with_text
    from app import filecheck, sandbox
    real = sandbox.check

    def check(data, name, ctype):
        res = real(data, name, ctype)
        res.raise_to(filecheck.SUSPICIOUS, "Test finding.")
        return res
    monkeypatch.setattr(sandbox, "check", check)
    r = client.post(f"{API}/capture", files={"pdf": ("scan.pdf", pdf_with_text("Scan"), "application/pdf")})
    assert r.status_code == 202 and r.json()["code"] == "quarantined"
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    code = client.get(f"{API}/intake-link").json()["code"]
    r = client.post(f"{API}/intake/{code}/capture", headers={"X-Docs-Intake-Token": "secret"},
                    files={"pdf": ("scan2.pdf", pdf_with_text("Scan zwei"), "application/pdf")})
    assert r.status_code == 202 and r.json()["quarantined"]


def test_intake_page_headers_and_invalid_link(monkeypatch):
    import httpx
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")

    class Fake:
        def __init__(self, status):
            self.status = status

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, path, headers=None):
            return httpx.Response(self.status, json={"name": "Bob"})

        def post(self, path, **kw):
            return httpx.Response(202, json={"ok": False, "quarantined": True, "code": "quarantined", "message": "held"})
    monkeypatch.setattr(intake_server, "_web", lambda: None)
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Fake(200))
    ic = TestClient(intake_server.app)
    r = ic.get("/i/" + "A" * 24)
    assert r.status_code == 200 and "script-src 'nonce-" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff" and "frame-ancestors 'none'" in r.headers["content-security-policy"]
    nonce = r.headers["content-security-policy"].split("'nonce-")[1].split("'")[0]
    assert f'<script nonce="{nonce}">' in r.text
    r = ic.post("/i/" + "A" * 24 + "/capture", content=b"x", headers={"Content-Type": "multipart/form-data; boundary=x"})
    assert r.status_code == 202 and r.json()["quarantined"] and r.headers["access-control-allow-origin"] == "*"
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Fake(404))
    r = ic.get("/i/" + "B" * 24, headers={"Accept-Language": "de"})
    assert r.status_code == 404 and r.headers["content-type"].startswith("text/html") and "gilt nicht" in r.text
    assert "unregister" in r.text and r.headers["x-content-type-options"] == "nosniff"
    assert ic.get("/i/" + "B" * 24 + "/manifest.webmanifest", headers={"Accept-Language": "en"}).json()["short_name"] == "Intake"


def test_internal_listener_failure_stops_the_start(tmp_path, monkeypatch):
    from app.config import settings
    monkeypatch.setenv("DOCS_INTERNAL_SOCKET", str(tmp_path / "missing" / "dir" / "docs.sock"))
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "files")
    monkeypatch.setattr(settings, "secret_key", "test-secret")
    from conftest import database_url
    from app.main import create_app
    app = create_app(database_url(tmp_path), jobs=False)
    with pytest.raises(RuntimeError, match="internal listener"):
        with TestClient(app):
            pass


# --- calendar link: announced before it ends -----------------------------------------------------------------------

def test_calendar_link_end_is_announced_once(client, monkeypatch):
    from app import db, notify
    from app import models as m
    sent = []
    monkeypatch.setattr(notify, "send", lambda session, ids, note, only=None: sent.append((ids, (note("de") if callable(note) else note).subject)) or [])
    url = client.get(f"{API}/notify/channels").json()["calendar_url"]
    with db.SessionLocal() as s:
        assert notify.calendar_reminders(s) == 0  # never fetched: nothing to announce
    assert client.get(url.split("127.0.0.1:8090")[-1]).status_code == 200
    with db.SessionLocal() as s:
        row = next(iter(s.query(m.Setting).filter(m.Setting.key.like("calendar:%"))))
        row.value = {**row.value, "at": int(time.time()) - (notify.FEED_DAYS - 10) * 86400}
        s.commit()
        assert notify.calendar_reminders(s) == 1 and notify.calendar_reminders(s) == 0
    assert len(sent) == 1 and "Kalender" in sent[0][1]


# --- S14: the checked address is the one connected to ---------------------------------------------------------------

def test_outgoing_requests_connect_to_the_checked_address(monkeypatch):
    import socket
    import httpcore
    from app import net
    from app.commands import CommandError
    answers = iter([[(socket.AF_INET, 0, 0, "", ("93.184.216.34", 0))], [(socket.AF_INET, 0, 0, "", ("127.0.0.1", 0))]])
    monkeypatch.setattr(net.socket, "getaddrinfo", lambda host, port, *a, **k: next(answers))
    net.check_host("rebind.example")  # first lookup: public
    connected = []
    monkeypatch.setattr(httpcore.SyncBackend, "connect_tcp", lambda self, host, port, *a, **k: connected.append(host) or (_ for _ in ()).throw(httpcore.ConnectError("stop")))
    with pytest.raises(CommandError) as e:  # second lookup: internal, refused before connecting
        net.request("POST", "http://rebind.example/hook", json={})
    assert e.value.code == "internal_address" and connected == []
    monkeypatch.setattr(net.socket, "getaddrinfo", lambda host, port, *a, **k: [(socket.AF_INET, 0, 0, "", ("93.184.216.34", 0))])
    with pytest.raises(Exception):
        net.request("GET", "https://public.example/x")
    assert connected == ["93.184.216.34"]  # the address, not the name: no second lookup
