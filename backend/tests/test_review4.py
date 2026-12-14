"""Fourth review: the AI-tools token (only /mcp, agent semantics), the desktop app's health proof, device tokens
(expiry, administrators removing them), own addresses waiting for another person, Microsoft's errors, the API
description during a forced password change, and the share limits on the server."""
import hashlib
import hmac
import json
from datetime import timedelta

import httpx
import pytest

from conftest import pdf_with_text
from test_core import API, upload
from test_devices import bearer, connect, login as dlogin, people  # noqa: F401  (fixture)
from test_security import _users, login

APP_TOKEN = "app-own-token-0123456789abcdef"
AI_TOKEN = "ai-tools-token-0123456789abcdef"
MCP_HEAD = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": "localhost",
            "MCP-Protocol-Version": "2025-11-25"}


@pytest.fixture()
def local(client, monkeypatch):
    """The desktop app's own Docs: DOCS_REQUIRE_TOKEN=1 with the app's token and a separate AI-tools token."""
    from app.config import settings
    client.get(f"{API}/me")
    monkeypatch.setattr(settings, "require_token", True)
    monkeypatch.setenv("DOCS_SERVICE_TOKEN", APP_TOKEN)
    monkeypatch.setenv("DOCS_AI_TOKEN", AI_TOKEN)
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver,localhost")
    client.cookies.clear()
    return client


def _mcp(client, method, params=None, token=AI_TOKEN):
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return client.post("/mcp/", headers={**MCP_HEAD, "Authorization": f"Bearer {token}"}, json=body)


def _tool(client, name, arguments, token=AI_TOKEN):
    r = _mcp(client, "tools/call", {"name": name, "arguments": arguments}, token)
    assert r.status_code == 200, r.text
    content = r.json()["result"]["content"]
    return json.loads(content[0]["text"])


# --- D5: the AI-tools token -------------------------------------------------------------------------------------------

def test_ai_tools_token_only_reaches_mcp(local):
    h = bearer(AI_TOKEN)
    for method, path in (("GET", f"{API}/documents"), ("GET", f"{API}/me"), ("POST", f"{API}/auth/local-ticket"),
                         ("GET", f"{API}/device/me"), ("GET", "/openapi.json"), ("GET", f"{API}/users")):
        r = local.request(method, path, headers=h)
        assert r.status_code in (401, 403), (path, r.status_code)
    r = local.get(f"{API}/documents", headers=h)
    assert r.status_code == 403 and r.json()["code"] == "ai_token_scope"
    assert local.post(f"{API}/documents/upload", headers=h, files={"files": ("a.txt", b"x", "text/plain")}).status_code == 403
    # the app's own token still reaches the API (the window, the queue), the AI token reaches MCP
    assert local.get(f"{API}/documents", headers=bearer(APP_TOKEN)).status_code == 200
    r = _mcp(local, "tools/list")
    assert r.status_code == 200 and any(t["name"] == "document_list" for t in r.json()["result"]["tools"])
    assert _mcp(local, "tools/list", token="wrong-token-0123456789abcdef").status_code == 401


def test_ai_tools_token_deleting_becomes_a_proposal(local):
    d = upload_with(local, "brief.pdf", pdf_with_text("Brief zum Löschen"))
    out = _tool(local, "document_delete", {"id": d["id"]})
    assert out.get("status") == "open" or "proposal" in json.dumps(out).lower(), out
    # still there: only a proposal a person confirms
    assert local.get(f"{API}/documents/{d['id']}", headers=bearer(APP_TOKEN)).status_code == 200
    props = local.get(f"{API}/proposals", headers=bearer(APP_TOKEN)).json()["items"]
    assert any(p["command"] == "document.delete" for p in props)
    # deciding is for people only, also through MCP: the tool is there (every command is) and refuses
    names = {t["name"] for t in _mcp(local, "tools/list").json()["result"]["tools"]}
    assert "proposal_decide" in names
    p = next(p for p in props if p["command"] == "document.delete")
    out = _tool(local, "proposal_decide", {"id": p["id"], "accept": True})
    assert out.get("status") == 403 and out.get("code") == "people_only", out
    assert local.get(f"{API}/documents/{d['id']}", headers=bearer(APP_TOKEN)).status_code == 200


def upload_with(client, name, data):
    r = client.post(f"{API}/documents/upload", headers=bearer(APP_TOKEN), files={"files": (name, data, "application/pdf")})
    assert r.status_code == 200 and r.json()["added"], r.text
    return r.json()["added"][0]


def test_ai_tools_token_is_nothing_without_require_token_setup(client, monkeypatch):
    """A short or missing DOCS_AI_TOKEN is never a key."""
    monkeypatch.setenv("DOCS_AI_TOKEN", "short")
    from app import auth
    assert not auth.ai_token_ok("short") and not auth.ai_token_ok(None)
    monkeypatch.delenv("DOCS_AI_TOKEN")
    assert not auth.ai_token_ok(AI_TOKEN)


# --- D1: the health proof ---------------------------------------------------------------------------------------------

def test_health_proof_needs_the_token_and_a_fresh_nonce(local):
    nonce = "a1" * 16
    r = local.get("/health/proof", params={"nonce": nonce})
    assert r.status_code == 200
    want = hmac.new(APP_TOKEN.encode(), f"docs-health:{nonce}".encode(), hashlib.sha256).hexdigest()
    assert r.json()["proof"] == want
    assert r.json()["proof"] != hmac.new(AI_TOKEN.encode(), f"docs-health:{nonce}".encode(), hashlib.sha256).hexdigest()
    for bad in ("", "short", "x" * 200, "ab-cd" * 5):
        assert local.get("/health/proof", params={"nonce": bad}).status_code == 400
    assert local.get("/health/proof", params={"nonce": nonce}, headers={"Host": "evil.example"}).status_code == 400  # host check


def test_health_proof_is_not_there_on_a_server(client):
    assert client.get("/health/proof", params={"nonce": "a1" * 16}).status_code == 404


# --- device tokens: expiry and administrators ---------------------------------------------------------------------

def test_device_token_ends_after_a_year_without_use_and_use_renews_it(client, people):  # noqa: F811
    from app import db, devices
    from app.models import now
    token, dev_id = connect(client, "p1")
    h = bearer(token)
    assert client.get(f"{API}/device/me", headers=h).status_code == 200
    dlogin(client, "p1")
    (item,) = client.get(f"{API}/devices").json()["items"]
    assert item["expires_at"]  # shown to the person
    with db.SessionLocal() as s:  # used 200 days ago: still valid, and the use renews it
        d = s.get(devices.Device, dev_id)
        d.last_used_at = now() - timedelta(days=200)
        s.commit()
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=h).status_code == 200
    with db.SessionLocal() as s:
        d = s.get(devices.Device, dev_id)
        assert (now() - _aware(d.last_used_at)).days < 1
        d.last_used_at = now() - timedelta(days=devices.TOKEN_DAYS + 1)
        s.commit()
    r = client.get(f"{API}/device/me", headers=h)
    assert r.status_code == 401 and r.json()["code"] == "device_revoked"
    dlogin(client, "p1")
    assert client.get(f"{API}/devices").json()["items"] == []


def _aware(dt):
    from app.auth import _aware as aware
    return aware(dt)


def test_admin_removes_another_persons_device_and_a_person_must_not(client, people):  # noqa: F811
    token, dev_id = connect(client, "p1", name="Büro-PC")
    # p2 may neither list nor remove other people's devices
    dlogin(client, "p2")
    assert client.get(f"{API}/admin/devices").status_code == 403
    assert client.delete(f"{API}/admin/devices/{dev_id}").status_code == 403
    assert client.delete(f"{API}/devices/{dev_id}").status_code == 404
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 200
    # a device token reaches neither
    assert client.get(f"{API}/admin/devices", headers=bearer(token)).status_code == 403
    # the administrator sees whose it is and removes it
    login(client, "me")
    items = client.get(f"{API}/admin/devices").json()["items"]
    mine = next(i for i in items if i["id"] == dev_id)
    assert mine["login"] == "p1" and mine["name"] == "Büro-PC"
    assert client.delete(f"{API}/admin/devices/{dev_id}").status_code == 200
    assert client.delete(f"{API}/admin/devices/{dev_id}").status_code == 404
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=bearer(token)).status_code == 401


def test_device_me_tells_the_upload_limit(client, people):  # noqa: F811
    from app.config import settings
    token, _ = connect(client, "p1")
    assert client.get(f"{API}/device/me", headers=bearer(token)).json()["max_upload_mb"] == settings.max_upload_mb


# --- own addresses ------------------------------------------------------------------------------------------------

def test_an_address_confirmed_for_anna_leaves_bobs_pending_list(client, monkeypatch):
    me, bob = _users(client, monkeypatch)
    login(client, "bob")
    r = client.post(f"{API}/inbox/senders", json={"own": ["shared@example.org"], "allowed": []})
    assert r.status_code == 200 and r.json()["pending"] == ["shared@example.org"]
    login(client, "me")  # the administrator's word confirms the address for herself
    r = client.post(f"{API}/inbox/senders", json={"own": ["shared@example.org"], "allowed": []})
    assert r.status_code == 200 and r.json()["own"] == ["shared@example.org"]
    cfg = client.get(f"{API}/inbox").json()
    assert bob not in cfg["pending"] and cfg["own"][me] == ["shared@example.org"]
    login(client, "bob")
    assert client.get(f"{API}/inbox").json()["pending"] == {}


# --- Microsoft's errors ------------------------------------------------------------------------------------------

def test_known_microsoft_errors_in_clear_words_and_trace_ids_only_in_details():
    from app import m365
    body = {"error": "invalid_client", "error_codes": [7000218],
            "error_description": "AADSTS7000218: The request body must contain the following parameter: 'client_assertion'. "
                                 "Trace ID: 0f0e-11 Correlation ID: 22-33 Timestamp: 2026-12-12 10:00:00Z"}
    r = httpx.Response(400, json=body)
    exc = m365._ms_error(r, "fallback", 502, "m365_signin_failed")
    assert exc.code == "m365_public_client" and "Trace ID" not in str(exc) and "AADSTS" not in str(exc)
    assert "Trace ID: 0f0e-11" in exc.extra["details"]
    unknown = httpx.Response(500, json={"error": {"code": "generalException", "message": "Boom. Trace ID: abc",
                                                  "innerError": {"request-id": "r-1", "date": "2026-12-12T10:00:00"}}})
    text = m365._error_text(unknown)
    assert "Trace ID" not in text and "r-1" not in text and text.startswith("generalException")
    exc = m365._ms_error(unknown, f"Microsoft Graph answers 500: {text}", 502, "m365_error")
    assert exc.code == "m365_error" and "r-1" in exc.extra["details"]
    from app import i18n
    assert i18n.detail("x", "m365_public_client", "de").startswith("Microsoft 365: In der App-Registrierung")


# --- the API description during a forced password change (third review, re-verified) ---------------------------------

def test_api_docs_closed_during_a_forced_password_change(client, monkeypatch):
    from conftest import settle_passwords  # noqa: F401
    me = client.get(f"{API}/me").json()
    client.post(f"{API}/users", json={"name": "Carl", "login": "carl", "password": "carl-onetime-pw"})
    client.post(f"{API}/users", json={"id": me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    login(client, "carl", "carl-onetime-pw")
    assert client.get(f"{API}/me").json()["must_change_password"]
    for path in ("/docs", "/openapi.json", "/redoc"):
        r = client.get(path)
        assert r.status_code == 403 and r.json()["code"] == "password_change_required", path
    assert client.get(f"{API}/documents").status_code == 403


# --- share limits on the server (the phone checks first, the server refuses as before) ----------------------------------

def test_server_refuses_programs_and_too_large_files_from_a_share(client, monkeypatch):
    from app.config import settings
    r = client.post("/share", files={"files": ("setup.exe", b"MZ" + b"\x00" * 64, "application/octet-stream")}, follow_redirects=False)
    assert r.status_code == 303 and "stored=1" not in r.headers["location"]
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    r = client.post(f"{API}/documents/upload", files={"files": ("big.pdf", b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10), "application/pdf")})
    assert r.status_code in (200, 413)
    body = r.json()
    assert (r.status_code == 413) or (not body["added"] and body["errors"] and body["errors"][0]["status"] == 413)
    assert client.get(f"{API}/documents").json()["items"] == []
    upload(client, "ok.pdf", pdf_with_text("klein genug"))


# --- the payment box of a Swiss invoice -------------------------------------------------------------------------------

def test_a_swiss_iban_without_currency_means_francs(client):
    text = "Rechnung Nr. 55\nMuster AG\nBahnhofstrasse 1\n8001 Zürich\nIBAN CH93 0076 2011 6238 5295 7\nZahlbar innert 30 Tagen"
    r = client.post(f"{API}/documents/upload", files={"files": ("rechnung-ch.txt", text.encode(), "text/plain")})
    d = r.json()["added"][0]
    pay = client.get(f"{API}/documents/{d['id']}/payment").json()["data"]
    assert pay["iban"] == "CH9300762011623852957" and pay["currency"] == "CHF"
    assert pay["qrbill"] and not pay["girocode"] and pay["address"]["country"] == "CH"
