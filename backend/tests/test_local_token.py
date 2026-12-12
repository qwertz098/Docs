"""Desktop app, "only this computer" (DOCS_REQUIRE_TOKEN=1): Docs runs without sign-in on 127.0.0.1, but every other OS
user and program of the PC reaches 127.0.0.1 too, so nothing works without the per-install token."""
import pytest

API = "/api/v1"
TOKEN = "local-install-token-0123456789abcdef"


@pytest.fixture()
def local(client, monkeypatch):
    from app.config import settings
    client.get(f"{API}/me")  # the first admin exists
    monkeypatch.setattr(settings, "require_token", True)
    monkeypatch.setenv("DOCS_SERVICE_TOKEN", TOKEN)
    client.cookies.clear()
    return client


def bearer(t=TOKEN):
    return {"Authorization": f"Bearer {t}"}


def test_nothing_without_the_token(local):
    for path in (f"{API}/me", f"{API}/documents", "/openapi.json", f"{API}/device/me"):
        assert local.get(path).status_code == 401, path
    assert local.get(f"{API}/documents", headers=bearer("wrong-token-0123456789abcdef")).status_code == 401
    assert local.post(f"{API}/documents/upload", files={"files": ("a.txt", b"x", "text/plain")}).status_code == 401
    assert local.post(f"{API}/auth/local-ticket").status_code == 401
    assert local.get(f"{API}/auth/local", params={"ticket": "x"}, follow_redirects=False).status_code == 401
    mcp = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": "localhost"}
    assert local.post("/mcp/", headers=mcp, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401


def test_token_for_api_and_the_app_window(local):
    assert local.get(f"{API}/documents", headers=bearer()).status_code == 200
    # the desktop app's queue uploads with the token
    r = local.post(f"{API}/device/upload", headers=bearer(), files={"files": ("a.txt", b"local upload", "text/plain")})
    assert r.status_code == 200 and r.json()["added"][0]["source"] == "desktop"
    # the window: one-time ticket -> session cookie
    ticket = local.post(f"{API}/auth/local-ticket", headers=bearer()).json()["ticket"]
    r = local.get(f"{API}/auth/local", params={"ticket": ticket}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert "httponly" in r.headers["set-cookie"].lower() and "samesite=strict" in r.headers["set-cookie"].lower()
    me = local.get(f"{API}/me").json()
    assert me["is_admin"] and me["auth"] == "none"
    assert local.get(f"{API}/documents").status_code == 200
    # a page to land on (only paths of this Docs)
    for to, where in (("/settings/backup", "/settings/backup"), ("//evil.example", "/"), ("https://evil.example", "/")):
        t2 = local.post(f"{API}/auth/local-ticket", headers=bearer()).json()["ticket"]
        assert local.get(f"{API}/auth/local", params={"ticket": t2, "to": to}, follow_redirects=False).headers["location"] == where
    # the ticket works once
    other = local.__class__(local.app)
    assert other.get(f"{API}/auth/local", params={"ticket": ticket}, follow_redirects=False).status_code == 401
    assert other.get(f"{API}/documents").status_code == 401


def test_without_require_token_nothing_changes(client):
    assert client.get(f"{API}/documents").status_code == 200
    assert client.post(f"{API}/auth/local-ticket").status_code == 404


def test_desktop_app_offers_no_compose_ai(local, monkeypatch):
    """Only this computer: Tesseract plus external providers or the subscription agents – no Compose AI services."""
    monkeypatch.setenv("DOCS_LOCAL_APP", "desktop")
    presets = local.get(f"{API}/ai", headers=bearer()).json()["presets"]
    assert "local" not in presets and "ollama" not in presets
    assert {"anthropic", "openai", "custom", "agent", "off"} <= set(presets)
    r = local.post(f"{API}/ai", headers=bearer(), json={"job": "chat", "preset": "local", "protocol": "openai", "url": "http://llm:8080/v1", "model": "local"})
    assert r.status_code == 400 and r.json()["code"] == "no_compose"
    # the same for the jobs of replies and questions (feat/reply): no Compose service there either
    jobs = {j["job"] for j in local.get(f"{API}/ai", headers=bearer()).json()["jobs"]}
    assert {"reply", "ask"} <= jobs
    for job in ("reply", "ask"):
        r = local.post(f"{API}/ai", headers=bearer(), json={"job": job, "preset": "ollama", "protocol": "openai", "url": "http://ollama:11434/v1", "model": "x"})
        assert r.status_code == 400 and r.json()["code"] == "no_compose", job
