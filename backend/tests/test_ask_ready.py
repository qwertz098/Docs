"""The AI symbol in the search field (2026-12-14): GET /me says `ask_ready` exactly when the command `ask` would answer
the asking person with the language model, without a network call."""
from test_core import API


def _ready_and_answered(client) -> tuple[bool, bool]:
    """(what /me promises, whether `ask` really answered with the model)."""
    return client.get(f"{API}/me").json()["ask_ready"], client.post(f"{API}/ask", json={"question": "Wann endet der Vertrag?"}).json()["model"]


def test_ask_ready_follows_the_settings_of_the_ask_job(client, monkeypatch):
    import httpx
    monkeypatch.setattr(httpx, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no network call")))
    assert _ready_and_answered(client) == (False, False)  # nothing set up
    # a service in the own network (Compose): ready
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "openai", "url": "http://llm:8080/v1", "model": "local"})
    assert _ready_and_answered(client) == (True, True)  # questions follow the suggestions
    # questions on their own, outside the own network: only once confirmed
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "openai", "url": "https://api.example.com/v1", "model": "x"})
    assert _ready_and_answered(client) == (False, False)
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "openai", "url": "https://api.example.com/v1", "model": "x", "external_ok": True})
    assert _ready_and_answered(client)[0] is True
    # the agent (subscription) always talks to its provider: confirmed or not
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "agent", "agent": "claude", "external_ok": False})
    assert _ready_and_answered(client) == (False, False)
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "agent", "agent": "claude", "external_ok": True})
    assert client.get(f"{API}/me").json()["ask_ready"] is True
    # explicitly off
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "openai", "url": ""})
    assert _ready_and_answered(client) == (False, False)


def test_ask_ready_per_person(client, people):
    client.cookies.clear()
    client.post(f"{API}/auth/login", json={"login": "me", "password": "admin-secret-pw"})
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "openai", "url": "http://llm:8080/v1", "model": "local"})
    client.post(f"{API}/users", json={"name": "Dora", "login": "dora", "password": "dora-one-time-pw",
                                       "admin_password": "admin-secret-pw"})  # a one-time password
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": "anna", "password": "anna-secret-pw"})
    assert r.json()["ask_ready"] is True  # the answer of the sign-in carries it too
    assert client.get(f"{API}/me").json()["ask_ready"] is True
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": "dora", "password": "dora-one-time-pw"})
    assert r.json()["must_change_password"] and r.json()["ask_ready"] is False  # nothing but a new password first
    assert client.get(f"{API}/me").json()["ask_ready"] is False
    assert client.post(f"{API}/ask", json={"question": "Wann endet der Vertrag?"}).status_code == 403
