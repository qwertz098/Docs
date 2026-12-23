"""Docs' own sign-in with OpenID Connect (oidc.py) against a small sign-in service in this file: real keys and signed ID
tokens, only the network is replaced. Covers the way there and back, what must be refused, connecting an account, groups
and administrators, the setup checks and the backup."""
import base64
import hashlib
import json
import time
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from sqlalchemy import select

from conftest import settle_passwords

ISS = "https://id.example.org"
PW = "correct horse battery"
CALLBACK = "/api/v1/auth/oidc/callback"


class Service:
    """The sign-in service: discovery, keys, token and userinfo; `account` is who signs in there next."""

    def __init__(self):
        self.key, self.kid = rsa.generate_private_key(public_exponent=65537, key_size=2048), "k1"
        self.account = {"sub": "s-1", "preferred_username": "Carla", "name": "Carla C.", "email": "carla@example.org", "email_verified": True}
        self.userinfo: dict | None = None
        self.token_claims: dict = {}
        self.headers: dict = {}
        self.sign_with = None
        self.alg = "RS256"
        self.meta: dict = {"issuer": ISS, "authorization_endpoint": f"{ISS}/authorize", "token_endpoint": f"{ISS}/token", "jwks_uri": f"{ISS}/jwks",
                           "userinfo_endpoint": f"{ISS}/userinfo", "scopes_supported": ["openid", "profile", "email", "groups"]}
        self.codes: dict[str, dict] = {}
        self.calls: list[str] = []
        self.token_request: dict = {}

    def request(self, method, url, **kw):
        from app import oidc
        path = urlparse(url).path
        self.calls.append(path)
        if path.endswith("/openid-configuration"):
            return self.meta
        if path == "/jwks":
            return {"keys": [{**json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key())), "kid": self.kid, "use": "sig"}]}
        if path == "/token":
            self.token_request = kw
            asked = self.codes.pop(kw["data"]["code"], None)
            challenge = base64.urlsafe_b64encode(hashlib.sha256(kw["data"]["code_verifier"].encode()).digest()).decode().rstrip("=")
            if asked is None or asked["code_challenge"] != challenge or asked["redirect_uri"] != kw["data"]["redirect_uri"]:
                raise oidc._failed("invalid_grant")
            claims = {"iss": self.meta["issuer"], "aud": "docs", "iat": int(time.time()), "exp": int(time.time()) + 300, "nonce": asked["nonce"],
                      **self.account, **self.token_claims}
            claims = {k: v for k, v in claims.items() if v is not None}
            return {"access_token": "at", "id_token": jwt.encode(claims, self.key if self.sign_with is None else self.sign_with, algorithm=self.alg, headers={"kid": self.kid, **self.headers})}
        assert path == "/userinfo" and kw["headers"]["Authorization"] == "Bearer at"
        return self.userinfo if self.userinfo is not None else {"sub": self.account["sub"]}

    def approve(self, address: str) -> dict:
        """The person says yes there: the query of the way back."""
        q = {k: v[0] for k, v in parse_qs(urlparse(address).query).items()}
        code = f"code-{len(self.calls)}"
        self.codes[code] = q
        return {"code": code, "state": q["state"]}


@pytest.fixture()
def two(client, monkeypatch):
    """Kristian (administrator) and Bob, with passwords; the login card and the service side by side."""
    from app import auth, db, oidc
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    with db.SessionLocal() as s:
        me = auth.first_admin(s)
        me.name, me.login = "Kristian", "kristian"
        auth.set_password(s, me, PW)
        bob = auth.User(name="Bob", login="bob", email="bob@example.org")
        auth.set_password(s, bob, PW)
        s.add(bob)
        s.flush()
        auth.personal_space(s, bob)
        s.commit()
    for k, v in {"DOCS_OIDC_ISSUER": ISS, "DOCS_OIDC_CLIENT_ID": "docs", "DOCS_OIDC_CLIENT_SECRET": "s&cret", "DOCS_OIDC_NAME": "Pocket ID"}.items():
        monkeypatch.setenv(k, v)
    service = Service()
    monkeypatch.setattr(oidc, "_request", service.request)
    oidc._cache.clear()
    client.follow_redirects = False
    yield service
    oidc._cache.clear()


def sign_in(client, service, to="/", **answer):
    r = client.get("/api/v1/auth/oidc/start", params={"to": to})
    assert r.status_code == 303, r.text
    return client.get(CALLBACK, params={**service.approve(r.headers["location"]), **answer})


def problem(r) -> str:
    assert r.status_code == 303 and "docs_session" not in r.headers.get("set-cookie", ""), r.headers
    return parse_qs(urlparse(r.headers["location"]).query)["signin_error"][0]


def password_sign_in(client, login):
    client.cookies.clear()
    assert client.post("/api/v1/auth/login", json={"login": login, "password": PW}).status_code == 200


def connect(client, service, login):
    password_sign_in(client, login)
    r = client.post("/api/v1/account/oidc-link", json={"password": PW})
    assert r.status_code == 200, r.text
    r = client.get(r.json()["url"])
    return client.get(CALLBACK, params=service.approve(r.headers["location"]))


def user(login):
    from app import auth, db
    with db.SessionLocal() as s:
        return s.scalars(select(auth.User).where(auth.User.login == login)).first()


# --- off, options, the way there ----------------------------------------------------------------------------------

def test_off_by_default(two, client, monkeypatch):
    monkeypatch.delenv("DOCS_OIDC_ISSUER")
    assert client.get("/api/v1/auth/options").json() == {"password": True, "oidc": None}
    assert client.get("/api/v1/auth/oidc/start").status_code == 404 and client.get(CALLBACK).status_code == 404
    password_sign_in(client, "bob")
    assert client.get("/api/v1/me").json()["oidc"] is None
    assert client.post("/api/v1/account/oidc-link", json={"password": PW}).json()["code"] == "oidc_off"
    assert two.calls == []


def test_the_way_there(two, client):
    assert client.get("/api/v1/auth/options").json() == {"password": True, "oidc": {"name": "Pocket ID"}}
    r = client.get("/api/v1/auth/oidc/start")
    q = {k: v[0] for k, v in parse_qs(urlparse(r.headers["location"]).query).items()}
    assert r.headers["location"].startswith(f"{ISS}/authorize?")
    assert q["scope"] == "openid profile email groups" and q["code_challenge_method"] == "S256" and q["response_type"] == "code"
    assert q["redirect_uri"] == "http://testserver" + CALLBACK
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/api/v1/auth/oidc" in cookie
    assert q["state"] not in r.headers["set-cookie"]  # encrypted
    two.meta = {**two.meta, "scopes_supported": ["openid"]}
    from app import oidc
    oidc._cache.clear()
    assert "groups" not in client.get("/api/v1/auth/oidc/start").headers["location"].split("scope=")[1].split("&")[0]


def test_needs_https(two, client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth_insecure_cookie", False)
    assert problem(client.get("/api/v1/auth/oidc/start")) == "https_required" and two.calls == []


# --- who comes in --------------------------------------------------------------------------------------------------

def test_unknown_people_are_refused_unless_allowed(two, client, monkeypatch):
    assert problem(sign_in(client, two)) == "oidc_unknown" and user("carla") is None
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    r = sign_in(client, two, to="/documents?q=x")
    assert r.headers["location"] == "/documents?q=x"
    session_cookie = next(c for c in r.headers.get_list("set-cookie") if c.startswith("docs_session=")).lower()
    assert "samesite=strict" in session_cookie and "httponly" in session_cookie and "max-age=43200" in session_cookie
    me = client.get("/api/v1/me").json()
    assert (me["login"], me["name"], me["is_admin"], me["has_password"], me["via"]) == ("carla", "Carla C.", False, False, "session")
    assert me["oidc"] == {"name": "Pocket ID", "linked": True} and [s["kind"] for s in me["spaces"]] == ["personal"]
    assert user("carla").email == "carla@example.org"
    # the same account again: the same person, also under another name and address there
    two.account |= {"preferred_username": "bob", "email": "bob@example.org"}
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["login"] == "carla"


def test_a_login_or_address_never_hands_over_an_account(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    two.account |= {"preferred_username": "KRISTIAN"}
    assert problem(sign_in(client, two)) == "oidc_login_taken"
    two.account |= {"preferred_username": "eve", "email": "BOB@example.org"}  # Bob's address: mail to Docs is assigned by it
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["login"] == "eve" and user("eve").email is None
    two.account = {"sub": "s-2", "preferred_username": "mallory", "email": "new@example.org", "email_verified": False}
    sign_in(client, two)
    assert user("mallory").email is None  # not confirmed there


def test_switched_off_people_stay_out(two, client):
    assert connect(client, two, "bob").headers["location"] == "/settings"
    from app import auth, db
    with db.SessionLocal() as s:
        s.scalars(select(auth.User).where(auth.User.login == "bob")).one().active = False
        s.commit()
    client.cookies.clear()
    assert problem(sign_in(client, two)) == "inactive"


# --- answers that must be refused -----------------------------------------------------------------------------------

@pytest.mark.parametrize("claims", [{"nonce": "other"}, {"nonce": None}, {"aud": "another-app"}, {"iss": "https://evil.example"}, {"exp": 1}, {"exp": None},
                                    {"azp": "another-app"}, {"sub": None}, {"sub": ""}])
def test_an_id_token_that_is_not_for_this_sign_in(two, client, monkeypatch, claims):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    two.token_claims = claims
    assert problem(sign_in(client, two)) == "oidc_failed" and user("carla") is None


def test_signatures(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    two.sign_with = rsa.generate_private_key(public_exponent=65537, key_size=2048)  # not the service's key
    assert problem(sign_in(client, two)) == "oidc_failed"
    two.sign_with, two.alg = "s&cret" * 8, "HS256"  # signed with a shared secret
    assert problem(sign_in(client, two)) == "oidc_failed"
    two.sign_with, two.alg = "", "none"
    assert problem(sign_in(client, two)) == "oidc_failed"
    two.sign_with, two.alg = ec.generate_private_key(ec.SECP256R1()), "ES256"  # another kind of key under a known id
    assert problem(sign_in(client, two)) == "oidc_failed"
    assert user("carla") is None


def test_a_new_key_at_the_service_is_fetched_once_more(two, client, monkeypatch):
    from app import oidc
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    sign_in(client, two)
    two.key, two.kid = rsa.generate_private_key(public_exponent=65537, key_size=2048), "k2"
    oidc._cache[f"{ISS}/jwks"] = (oidc._cache[f"{ISS}/jwks"][0] - 60, oidc._cache[f"{ISS}/jwks"][1])  # fetched a minute ago
    client.cookies.clear()
    assert sign_in(client, two).headers["location"] == "/" and two.calls.count("/jwks") == 2


def test_state_cookie_and_service_must_match(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    assert problem(sign_in(client, two, state="other")) == "oidc_expired"
    assert problem(client.get(CALLBACK, params={"code": "x", "state": "y"})) == "oidc_expired"  # no cookie: another browser
    assert problem(sign_in(client, two, iss="https://evil.example")) == "oidc_failed"
    assert problem(sign_in(client, two, error="access_denied")) == "oidc_cancelled"
    answer = two.approve(client.get("/api/v1/auth/oidc/start").headers["location"])
    client.cookies.clear()
    client.cookies.set("docs_oidc", "nonsense")
    assert problem(client.get(CALLBACK, params=answer)) == "oidc_expired"


def test_userinfo_of_another_account(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    two.userinfo = {"sub": "s-99"}
    assert problem(sign_in(client, two)) == "oidc_failed"


def test_the_service_has_to_be_the_configured_one(two, client):
    from app import oidc
    two.meta = {**two.meta, "issuer": "https://evil.example"}
    assert problem(client.get("/api/v1/auth/oidc/start")) == "oidc_failed"
    two.meta = {**two.meta, "issuer": ISS + "/"}  # Authentik's issuers end with a slash
    oidc._cache.clear()
    assert client.get("/api/v1/auth/oidc/start").headers["location"].startswith(ISS)


@pytest.mark.parametrize("to", ["https://evil.example", "//evil.example", "/\\evil.example", "/api/v1/me", "/docs", "/x\r\nSet-Cookie: a=b"])
def test_only_pages_of_the_app_afterwards(two, client, monkeypatch, to):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    assert sign_in(client, two, to=to).headers["location"] == "/"


def test_client_authentication(two, client, monkeypatch):
    from app import oidc
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    sign_in(client, two)
    assert two.token_request["auth"] == ("docs", "s%26cret") and "client_secret" not in two.token_request["data"]
    two.meta = {**two.meta, "token_endpoint_auth_methods_supported": ["client_secret_post"]}
    oidc._cache.clear()
    sign_in(client, two)
    assert "auth" not in two.token_request and two.token_request["data"]["client_secret"] == "s&cret"
    monkeypatch.delenv("DOCS_OIDC_CLIENT_SECRET")  # a public client: PKCE alone
    sign_in(client, two)
    assert "auth" not in two.token_request and "client_secret" not in two.token_request["data"] and two.token_request["data"]["client_id"] == "docs"


# --- connecting an account ------------------------------------------------------------------------------------------

def test_connect_and_disconnect(two, client):
    password_sign_in(client, "bob")
    assert client.get("/api/v1/me").json()["oidc"] == {"name": "Pocket ID", "linked": False}
    assert client.post("/api/v1/account/oidc-link", json={"password": "wrong password"}).json()["code"] == "bad_password"
    assert connect(client, two, "bob").headers["location"] == "/settings"
    assert client.get("/api/v1/me").json()["oidc"]["linked"] is True
    client.cookies.clear()
    sign_in(client, two)
    me = client.get("/api/v1/me").json()
    assert me["login"] == "bob" and me["name"] == "Bob" and me["has_password"] is True  # Docs manages name and mail
    assert problem(connect(client, two, "kristian")) == "oidc_linked_elsewhere"
    password_sign_in(client, "bob")
    assert client.post("/api/v1/account/oidc-unlink", json={"password": PW}).status_code in (200, 204)
    client.cookies.clear()
    assert problem(sign_in(client, two)) == "oidc_unknown"


def test_connecting_another_account_replaces_the_first(two, client):
    connect(client, two, "bob")
    two.account["sub"] = "s-new"  # the service was set up anew
    connect(client, two, "bob")
    client.cookies.clear()
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["login"] == "bob"
    two.account["sub"] = "s-1"
    client.cookies.clear()
    assert problem(sign_in(client, two)) == "oidc_unknown"


def test_a_link_for_someone_else_connects_nothing(two, client):
    password_sign_in(client, "bob")
    url = client.post("/api/v1/account/oidc-link", json={"password": PW}).json()["url"]
    client.cookies.clear()
    assert problem(client.get(url)) == "oidc_expired"
    password_sign_in(client, "kristian")
    assert problem(client.get(url)) == "oidc_expired"
    assert problem(client.get("/api/v1/auth/oidc/start", params={"link": "x.1.y"})) == "oidc_expired"


def test_sign_out_everywhere_ends_a_running_connection(two, client):
    password_sign_in(client, "bob")
    r = client.get(client.post("/api/v1/account/oidc-link", json={"password": PW}).json()["url"])
    client.post("/api/v1/auth/logout?all=1")
    assert problem(client.get(CALLBACK, params=two.approve(r.headers["location"]))) == "oidc_expired"


def test_people_without_a_password(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    sign_in(client, two)
    for path in ("oidc-unlink", "oidc-link"):
        assert client.post(f"/api/v1/account/{path}", json={"password": ""}).json()["code"] == "no_password"
    assert client.post("/api/v1/auth/login", json={"login": "carla", "password": ""}).status_code == 401
    password_sign_in(client, "kristian")  # an administrator gives one
    assert client.post(f"/api/v1/users/{user('carla').id}/password-reset", json={"admin_password": PW}).status_code == 200
    settle_passwords("carla")
    client.cookies.clear()
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["has_password"] is True


# --- groups and administrators ----------------------------------------------------------------------------------------

def test_groups_and_administrators_follow_the_service(two, client, monkeypatch):
    monkeypatch.setenv("DOCS_OIDC_AUTOCREATE", "1")
    password_sign_in(client, "kristian")
    for name, sync in (("Family", True), ("Club", False)):
        assert client.post("/api/v1/groups", json={"name": name, "sync": sync}).status_code == 200
    two.userinfo = {"sub": "s-1", "groups": ["family", "club", "docs-admins"]}  # some services tell groups only here
    sign_in(client, two)
    me = client.get("/api/v1/me").json()
    assert me["groups"] == ["Family"] and me["is_admin"] is True
    two.userinfo = {"sub": "s-1"}  # in no group any more: the claim is missing
    sign_in(client, two)
    me = client.get("/api/v1/me").json()
    assert me["groups"] == [] and me["is_admin"] is False


def test_an_administrator_made_in_docs_stays_one(two, client):
    connect(client, two, "kristian")
    client.cookies.clear()
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["is_admin"] is True


def test_the_last_administrator_stays(two, client, monkeypatch):
    from app import auth, db
    two.account["groups"] = ["docs-admins"]
    connect(client, two, "bob")
    with db.SessionLocal() as s:
        s.scalars(select(auth.User).where(auth.User.login == "kristian")).one().is_admin = False
        s.commit()
    two.account["groups"] = []
    client.cookies.clear()
    sign_in(client, two)
    assert client.get("/api/v1/me").json()["is_admin"] is True


# --- setup and backup --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("auth, env, ok", [
    ("local", {}, True),
    ("local", {"DOCS_OIDC_ISSUER": ""}, True),
    ("local", {"DOCS_OIDC_ISSUER": "http://localhost:1411"}, True),
    ("local", {"DOCS_AUTH_PROXY": "authelia"}, True),
    ("none", {}, False),
    ("local", {"DOCS_OIDC_ISSUER": "http://id.example.org"}, False),
    ("local", {"DOCS_OIDC_CLIENT_ID": ""}, False),
    ("local", {"DOCS_AUTH_PROXY": "external"}, False)])
def test_setup_is_checked_at_start(monkeypatch, auth, env, ok):
    from app import oidc
    from app.config import settings
    monkeypatch.setattr(settings, "auth", auth)
    for k, v in {"DOCS_OIDC_ISSUER": ISS, "DOCS_OIDC_CLIENT_ID": "docs", **env}.items():
        monkeypatch.setenv(k, v)
    if ok:
        oidc.check_setup()
    else:
        with pytest.raises(SystemExit):
            oidc.check_setup()


def test_client_secret_from_a_file(monkeypatch, tmp_path):
    from app import oidc
    (tmp_path / "secret").write_text("from-file\n")
    monkeypatch.setenv("DOCS_OIDC_CLIENT_SECRET_FILE", str(tmp_path / "secret"))
    assert oidc._client_secret() == "from-file"
    monkeypatch.setenv("DOCS_OIDC_CLIENT_SECRET", "from-env")
    assert oidc._client_secret() == "from-env"


def test_connected_accounts_are_in_the_readable_backup(two, client, tmp_path):
    from app import backup_tables, db
    connect(client, two, "bob")
    with db.SessionLocal() as s:
        assert backup_tables.dump(s, tmp_path / "data")["oidc_identity"] == 1
    got = json.loads((tmp_path / "data/oidc_identity.json").read_text())
    row = dict(zip(got["columns"], got["rows"][0]))
    assert (row["issuer"], row["subject"], row["user_id"]) == (ISS, "s-1", user("bob").id)
