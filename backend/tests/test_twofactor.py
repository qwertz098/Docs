"""Second factor: TOTP (RFC 6238), recovery codes, two-step sign-in, DOCS_REQUIRE_2FA."""
import pytest

from test_core import API


def test_totp_rfc6238_vector():
    import base64
    from app import twofactor
    secret = base64.b32encode(b"12345678901234567890").decode().rstrip("=")
    assert twofactor._totp_at(secret, 59 // 30) == "287082"          # RFC 6238 SHA-1 at T=59 (94287082, 6 digits)
    assert twofactor._totp_at(secret, 1111111109 // 30) == "081804"  # 07081804
    assert twofactor.totp_ok(secret, "287082", now=59) == 1
    assert twofactor.totp_ok(secret, "287082", last_step=1, now=59) is None  # each step once


@pytest.fixture()
def local(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    from app import auth, db
    with db.SessionLocal() as s:
        u = s.query(auth.User).filter_by(is_admin=True).first()
        u.password_hash = auth.hash_password("passwort-123")
        s.commit()
        login = u.login
    return login


def _code(client, monkeypatch):
    from app import twofactor
    secret = client.post(f"{API}/account/2fa/totp/start").json()["secret"]
    return secret, twofactor._totp_at(secret, int(__import__("time").time() // 30))


def test_two_step_sign_in_with_totp_and_recovery(client, local, monkeypatch):
    r = client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    assert r.status_code == 200 and "id" in r.json()  # no second factor yet: signed in at once
    secret, code = _code(client, monkeypatch)
    codes = client.post(f"{API}/account/2fa/totp", json={"code": code}).json()["recovery_codes"]
    assert len(codes) == 10
    assert client.get(f"{API}/account/2fa").json()["items"][0]["kind"] == "totp"
    client.post(f"{API}/auth/logout")
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    assert r.json()["second_factor"] == {"passkey": False, "code": True}
    assert client.get(f"{API}/me").status_code == 401  # the password alone is not a session
    assert client.post(f"{API}/auth/2fa/code", json={"code": "000000"}).status_code == 401
    assert client.post(f"{API}/auth/2fa/code", json={"code": codes[0]}).status_code == 200  # recovery code
    assert client.get(f"{API}/me").json()["has_2fa"]
    client.post(f"{API}/auth/logout")
    client.cookies.clear()
    client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    assert client.post(f"{API}/auth/2fa/code", json={"code": codes[0]}).status_code == 401  # used up


def test_lock_after_wrong_codes(client, local, monkeypatch):
    from app import twofactor
    monkeypatch.setattr(twofactor.time, "sleep", lambda s: None)
    client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    _, code = _code(client, monkeypatch)
    client.post(f"{API}/account/2fa/totp", json={"code": code})
    client.post(f"{API}/auth/logout")
    client.cookies.clear()
    client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    for _ in range(5):
        client.post(f"{API}/auth/2fa/code", json={"code": "111111"})
    assert client.post(f"{API}/auth/2fa/code", json={"code": "222222"}).status_code == 429
    twofactor._fails.clear()


def test_required_for_everyone(client, local, monkeypatch):
    monkeypatch.setenv("DOCS_REQUIRE_2FA", "1")
    r = client.post(f"{API}/auth/login", json={"login": local, "password": "passwort-123"})
    assert r.json()["setup_required"] is True
    assert client.get(f"{API}/me").status_code == 401  # nothing else until a second factor is set up
    assert "options" not in client.get(f"{API}/account/2fa").json()  # but the setup is reachable
    opts = client.post(f"{API}/account/2fa/passkey/options", headers={"Origin": "https://docs.example.org"}).json()
    assert opts["rp"]["id"] == "docs.example.org" and opts["challenge"]
    _, code = _code(client, monkeypatch)
    r = client.post(f"{API}/account/2fa/totp", json={"code": code})
    assert r.status_code == 200 and len(r.json()["recovery_codes"]) == 10
    me = client.get(f"{API}/me").json()
    assert me["has_2fa"] and me["require_2fa"]
    fid = client.get(f"{API}/account/2fa").json()["items"][0]["id"]
    assert client.delete(f"{API}/account/2fa/{fid}").status_code == 409  # the last one stays while required
