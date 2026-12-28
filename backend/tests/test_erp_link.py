"""The ERP link (decision of 2026-12-13, design by the MiniERP session): service tokens of apps, owner_app and
external_ref, new versions, the check result, quarantine for the app, Docs asking the ERP whether a person may read a
record (with a fake ERP server), file.inspect, binding and the clean-up of unbound documents, full text for the app,
and the backup round trip. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import base64
import io
import json
import threading
import time
import zipfile
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from conftest import pdf_with_text
from test_groups import login
from test_review2 import _suspicious

API = "/api/v1"
ERP_TOKEN = "erp-env-service-token-0123456789"
APP_H = {"Authorization": f"Bearer {ERP_TOKEN}"}
DOCS_TO_ERP = "docs-to-erp-token-0123456789abcdef"
MCP_HEAD = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": "localhost",
            "MCP-Protocol-Version": "2025-11-25"}


# --- a fake ERP: POST /api/v1/docs/can-read ---------------------------------------------------------------------------

class FakeErp:
    """An app's can-read endpoint (the ERP's or, with another token, any other app's)."""

    def __init__(self, token: str = DOCS_TO_ERP):
        self.token = token
        self.allow: set[tuple[str, str]] = set()  # (login, "kind:id")
        self.mode = "ok"  # ok | single | 500 | garbage | slow | partial
        self.calls: list[dict] = []
        self.headers: list[dict] = []
        erp = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):  # noqa: N802
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                erp.calls.append(body)
                erp.headers.append(dict(self.headers))
                if self.path != "/api/v1/docs/can-read" or self.headers.get("Authorization") != f"Bearer {erp.token}":
                    return self._send(401, b'{"detail": "no"}')
                if erp.mode == "500":
                    return self._send(500, b"oops")
                if erp.mode == "garbage":
                    return self._send(200, b'{"allow": "yes please"}')
                if erp.mode == "slow":
                    time.sleep(1.5)
                keys = [f"{r['kind']}:{r['id']}" for r in body.get("refs", [])]
                if erp.mode == "single":
                    return self._send(200, json.dumps({"allow": (body["user"], keys[0]) in erp.allow}).encode())
                return self._send(200, json.dumps({"allow": {k: (body["user"], k) in erp.allow for k in keys}}).encode())

            def _send(self, status, data):
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    self.wfile.write(data)
                except OSError:
                    pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture()
def erp(client, people, monkeypatch):
    """Sign-in on, the ERP's service token in DOCS_APP_TOKENS, DOCS_APP_ERP_URL at the fake ERP."""
    from app import applink as erp_mod
    fake = FakeErp()
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN}")
    monkeypatch.setenv("DOCS_APP_ERP_CAN_READ_TOKEN", DOCS_TO_ERP)
    monkeypatch.setenv("DOCS_APP_ERP_URL", fake.url)
    erp_mod.clear_cache()
    yield fake
    erp_mod.clear_cache()
    fake.close()


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def app_upload(client, name, data, kind="purchase_doc", ref="PD-1", ctype="text/plain", headers=None, **extra):
    body = {"filename": name, "content_base64": b64(data), "content_type": ctype, "owner_app": "erp",
            "external_ref": {"app": "erp", "kind": kind, "id": ref}, **extra}
    return client.post(f"{API}/documents/upload-base64", json=body, headers=headers or APP_H)


def two_docs(client):
    a = app_upload(client, "a.txt", b"Lieferschein Kugelventil Projekt Alpha", ref="PD-A").json()
    b = app_upload(client, "b.txt", b"Lieferschein Kugelventil Projekt Beta geheim", ref="PD-B").json()
    return a, b


# --- service token, owner_app, external_ref --------------------------------------------------------------------------

def test_app_token_stores_reads_lists_and_binds_its_documents(client, erp):
    r = app_upload(client, "lieferschein.txt", b"Lieferschein 4711 Kugelventil", headers={**APP_H, "X-Docs-Actor": "erp/kkrause"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["owner_app"] == "erp" and d["external_ref"] == {"app": "erp", "kind": "purchase_doc", "id": "PD-1"}
    assert d["check"] == {"status": "clean", "reasons": [], "quarantine_id": None} and d["status"] == "filed" and d["bound_at"] is None
    assert d["files"][0]["sha256"]
    got = client.get(f"{API}/documents/{d['id']}", headers=APP_H).json()
    assert got["external_ref"]["id"] == "PD-1" and got["text"].startswith("Lieferschein")
    app_upload(client, "other.txt", b"Rechnung zu anderem Vorgang", kind="sales_doc", ref="SD-9")
    lst = client.get(f"{API}/documents", params={"external_ref_kind": "purchase_doc", "external_ref_id": "PD-1"}, headers=APP_H).json()
    assert lst["total"] == 1 and lst["items"][0]["id"] == d["id"] and lst["items"][0]["owner_app"] == "erp"
    assert client.get(f"{API}/documents", headers=APP_H).json()["total"] == 2  # its own app's documents by default
    assert client.get(f"{API}/documents", params={"owner_app": "docs"}, headers=APP_H).json()["code"] == "app_scope"
    b = client.post(f"{API}/documents/{d['id']}/bind", headers=APP_H).json()
    assert b["bound_at"]
    from app import db, models as m
    from sqlalchemy import select
    with db.SessionLocal() as s:
        actors = set(s.scalars(select(m.AuditLog.actor).where(m.AuditLog.document_id == d["id"])))
        assert "app:erp/kkrause" in actors and "app:erp" in actors
        doc = s.get(m.Document, d["id"])
        from app import auth
        assert s.get(auth.Space, doc.space_id).kind == "app"  # no person has rights on the app's space
    # a person cannot bind
    login(client, "me")
    assert client.post(f"{API}/documents/{d['id']}/bind").json()["code"] == "app_only"


def test_a_person_may_not_set_owner_app_or_external_ref(client, erp):
    login(client, "anna")
    body = {"filename": "x.txt", "content_base64": b64(b"Text"), "content_type": "text/plain"}
    r = client.post(f"{API}/documents/upload-base64", json={**body, "owner_app": "erp"})
    assert r.status_code == 403 and r.json()["code"] == "owner_app"
    r = client.post(f"{API}/documents/upload-base64", json={**body, "external_ref": {"kind": "purchase_doc", "id": "1"}})
    assert r.status_code == 403 and r.json()["code"] == "owner_app"
    r = client.post(f"{API}/documents/upload", files={"files": ("y.txt", b"Text 2", "text/plain")}, data={"owner_app": "erp"})
    assert r.status_code == 403 and r.json()["code"] == "owner_app"
    # the app may not store for another app either
    r = app_upload(client, "z.txt", b"Text 3", owner_app="plan")
    assert r.status_code == 403 and r.json()["code"] == "owner_app"


def test_app_token_is_refused_on_people_only_and_other_commands(client, erp):
    login(client, "me")
    mine = client.post(f"{API}/documents/upload-base64", json={"filename": "p.txt", "content_base64": b64(b"Privat Brief"),
                                                                 "content_type": "text/plain"}).json()
    client.cookies.clear()
    for method, path, body, code in (("GET", f"{API}/apps", None, "people_only"), ("POST", f"{API}/account/password", {"current": "a", "new": "b"}, "people_only"),
                                     ("POST", f"{API}/tags", {"name": "x"}, "app_scope"), ("GET", f"{API}/users", None, "app_scope"),
                                     ("POST", f"{API}/ask", {"question": "Brief?"}, "app_scope"), ("GET", f"{API}/me", None, "app_scope")):
        r = client.request(method, path, json=body, headers=APP_H)
        assert r.status_code == 403, (path, r.status_code, r.text)
        if code:
            assert r.json()["code"] == code, path
    assert client.get(f"{API}/documents/{mine['id']}", headers=APP_H).status_code == 404  # not its document
    assert client.get(f"{API}/files/{mine['files'][0]['id']}", headers=APP_H).status_code == 404
    assert client.post(f"{API}/capture", files={"pdf": ("c.pdf", pdf_with_text("Scan"), "application/pdf")}, headers=APP_H).status_code == 403
    assert client.get("/openapi.json", headers=APP_H).json()["code"] == "app_scope"  # the API description: people
    assert client.get(f"{API}/agent/skill.zip", headers=APP_H).json()["code"] == "app_scope"
    bad = {"Authorization": "Bearer app_" + "x" * 43}
    assert client.get(f"{API}/documents", headers=bad).status_code == 401  # unknown token
    # MCP with the app token: the same commands, the same limits
    from test_review4 import _tool
    client.cookies.clear()
    out = _tool(client, "document_list", {}, token=ERP_TOKEN)
    assert out["total"] == 0
    assert _tool(client, "app_status", {}, token=ERP_TOKEN)["code"] == "people_only"
    assert _tool(client, "tag_list", {}, token=ERP_TOKEN)["code"] == "app_scope"


def test_actor_header_without_service_token_grants_nothing(client, erp):
    login(client, "anna")
    d = client.post(f"{API}/documents/upload-base64", json={"filename": "n.txt", "content_base64": b64(b"Notiz"), "content_type": "text/plain"}).json()
    r = client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Lieferschein"]}, headers={"X-Docs-Actor": "erp"}).json()
    assert [t["source"] for t in r["tags"]] == ["user"]
    r = client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Vorgang"], "source": "erp"})
    assert r.status_code == 400 and r.json()["code"] == "bad_source"
    r = client.post(f"{API}/documents/upload-base64", json={"filename": "m.txt", "content_base64": b64(b"Mehr"), "owner_app": "erp"},
                    headers={"X-Docs-Actor": "erp/system"})
    assert r.status_code == 403
    # with the service token the app's tags carry its name
    a = app_upload(client, "t.txt", b"Text fuer Tags").json()
    client.cookies.clear()
    t = client.post(f"{API}/documents/{a['id']}/tags", json={"add": ["Bestellung"], "group": "ERP"}, headers=APP_H).json()
    assert [(x["name"], x["source"]) for x in t["tags"]] == [("Bestellung", "erp")]


def test_settings_apps_tokens(client, erp):
    login(client, "me")
    st = client.get(f"{API}/apps").json()
    assert st["env_apps"] == ["erp"] and st["bind_hours"] == 24 and st["erp_attached"] is True
    assert st["links"] == [{"app": "erp", "url": erp.url, "token": True, "asks": True, "source": "env", "env_url": "DOCS_APP_ERP_URL",
                            "env_token": "DOCS_APP_ERP_CAN_READ_TOKEN", "by": None, "at": None, "plain_external": False, "shadowed": False}]
    made = client.post(f"{API}/apps/tokens", json={"app": "erp", "name": "MiniERP test"}).json()
    tok = made["token"]
    assert tok.startswith("app_") and "token" not in client.get(f"{API}/apps").json()["tokens"][0]
    from app import apps, db
    with db.SessionLocal() as s:
        assert s.query(apps.AppToken).one().token_hash != tok  # only its hash is stored
    client.cookies.clear()
    h = {"Authorization": f"Bearer {tok}"}
    assert app_upload(client, "s.txt", b"Gespeichert mit Token", headers=h).status_code == 200
    assert client.get(f"{API}/documents", headers=h).json()["total"] == 1
    login(client, "me")
    assert client.post(f"{API}/apps/tokens", json={"app": "docs", "name": "x"}).json()["code"] == "bad_app"
    login(client, "anna")
    assert client.get(f"{API}/apps").status_code == 403  # administrators only
    login(client, "me")
    assert client.post(f"{API}/apps/tokens/{made['id']}/revoke").status_code == 204
    client.cookies.clear()
    assert client.get(f"{API}/documents", headers=h).status_code == 401


# --- Docs asks the ERP --------------------------------------------------------------------------------------------------

def test_persons_read_erp_documents_only_when_the_erp_says_yes(client, erp):
    a, b = two_docs(client)
    erp.allow = {("anna", "purchase_doc:PD-A")}
    login(client, "anna")
    r = client.get(f"{API}/documents/{a['id']}")
    assert r.status_code == 200 and r.json()["external_ref"]["id"] == "PD-A"
    assert client.get(f"{API}/documents/{b['id']}").status_code == 404
    head = erp.headers[-1]
    assert head["Authorization"] == f"Bearer {DOCS_TO_ERP}"
    assert erp.calls[0]["user"] == "anna" and erp.calls[0]["refs"] == [{"app": "erp", "kind": "purchase_doc", "id": "PD-A"}]
    assert erp.calls[0]["external_ref"] == erp.calls[0]["refs"][0]  # the single form along with the batch form
    # not in the default list (Docs' own documents), but with owner_app=erp – only the allowed one, and the count says 1
    assert client.get(f"{API}/documents").json()["total"] == 0
    lst = client.get(f"{API}/documents", params={"owner_app": "erp"}).json()
    assert lst["total"] == 1 and [x["id"] for x in lst["items"]] == [a["id"]]
    # full text: a snippet for the allowed one, nothing of the denied one (title, snippet, count)
    hits = client.get(f"{API}/documents", params={"owner_app": "erp", "q": "Kugelventil"}).json()
    assert hits["total"] == 1 and hits["items"][0]["id"] == a["id"] and "Kugelventil" in (hits["items"][0]["snippet"] or "")
    hidden = client.get(f"{API}/documents", params={"owner_app": "erp", "q": "geheim"}).json()
    assert hidden == {"total": 0, "items": []}
    # files, pages, thumbnails
    fa, fb = a["files"][0]["id"], b["files"][0]["id"]
    assert client.get(f"{API}/files/{fa}").status_code == 200
    for path in (f"{API}/files/{fb}", f"{API}/documents/{b['id']}/original", f"{API}/documents/{b['id']}/thumbnail",
                 f"{API}/documents/{b['id']}/page/1", f"{API}/documents/{b['id']}/page-image"):
        assert client.get(path).status_code == 404, path
    # read only for persons: changing or deleting is the ERP's business
    r = client.patch(f"{API}/documents/{a['id']}", json={"title": "Neu"})
    assert r.status_code == 409 and r.json()["code"] == "app_owned"
    r = client.delete(f"{API}/documents/{a['id']}")
    assert r.status_code == 409 and r.json()["code"] == "app_owned"
    assert client.delete(f"{API}/documents/{b['id']}").status_code == 404  # denied: not even its existence
    # ZIP export of a search: only the allowed one
    z = zipfile.ZipFile(io.BytesIO(client.get(f"{API}/export", params={"owner_app": "erp"}).content))
    index = z.read("index.csv").decode()
    assert a["id"] in index and b["id"] not in index and len(z.namelist()) == 2
    # batch: by ids – skipped (app_owned for the readable one, not_found for the other); by filter – only the allowed one
    pre = client.post(f"{API}/documents/batch", json={"ids": [a["id"], b["id"]], "actions": [{"type": "delete"}], "dry_run": True}).json()
    assert pre["reasons"] == {"app_owned": 1, "not_found": 1} and pre["change"] == 0
    pre = client.post(f"{API}/documents/batch", json={"filter": {"owner_app": "erp"}, "actions": [{"type": "tag", "add": ["x"]}],
                                                       "dry_run": True}).json()
    assert pre["total"] == 1 and pre["change"] == 0
    # ask: only allowed documents are sources (no AI configured: the sources are the answer's basis)
    out = client.post(f"{API}/ask", json={"question": "Kugelventil Lieferschein"}).json()
    assert {x["id"] for x in out["sources"]} <= {a["id"]} and b["id"] not in json.dumps(out)
    # bob is allowed nothing
    login(client, "bob")
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json() == {"total": 0, "items": []}
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404
    # the ERP itself reads without asking
    n = len(erp.calls)
    client.cookies.clear()
    assert client.get(f"{API}/documents/{b['id']}", headers=APP_H).status_code == 200 and len(erp.calls) == n


def test_agents_over_mcp_get_the_same_answer(client, erp):
    a, b = two_docs(client)
    erp.allow = {("me", "purchase_doc:PD-B")}
    from test_review4 import _tool
    from test_security import _agent_token
    from app import auth, db
    with db.SessionLocal() as s:
        uid = s.query(auth.User).filter_by(login="me").one().id
    tok = _agent_token(uid)["Authorization"].removeprefix("Bearer ")
    client.cookies.clear()
    assert _tool(client, "document_get", {"id": a["id"]}, token=tok)["status"] == 404
    assert _tool(client, "document_get", {"id": b["id"]}, token=tok)["id"] == b["id"]
    lst = _tool(client, "document_list", {"owner_app": "erp"}, token=tok)
    assert [x["id"] for x in lst["items"]] == [b["id"]]
    r = _tool(client, "document_delete", {"id": b["id"]}, token=tok)  # an agent's delete: not even a proposal for an ERP document
    assert r.get("code") == "app_owned" and _tool(client, "document_get", {"id": b["id"]}, token=tok)["deleted_at"] is None


@pytest.mark.parametrize("mode", ["500", "garbage", "slow", "down"])
def test_no_valid_answer_means_deny(client, erp, monkeypatch, mode):
    from app import applink as erp_mod
    a, _ = two_docs(client)
    erp.allow = {("anna", "purchase_doc:PD-A")}
    monkeypatch.setattr(erp_mod, "TIMEOUT_S", 0.5)
    erp.mode = mode
    if mode == "down":
        monkeypatch.setenv("DOCS_APP_ERP_URL", "http://127.0.0.1:9")
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json()["total"] == 0


def test_single_form_answer_and_wrong_shapes(client, erp):
    from app import applink as erp_mod
    refs = [("erp", "purchase_doc", "A"), ("erp", "purchase_doc", "B")]
    assert erp_mod._parse({"allow": True}, refs[:1]) == {refs[0]: True}
    assert erp_mod._parse({"allow": True}, refs) is None  # a bool for several refs is not an answer
    assert erp_mod._parse({"allow": {"purchase_doc:A": True, "purchase_doc:B": "true"}}, refs) == {refs[0]: True, refs[1]: False}
    assert erp_mod._parse([True], refs) is None and erp_mod._parse({"allowed": True}, refs[:1]) is None
    a, _ = two_docs(client)
    erp.mode, erp.allow = "single", {("anna", "purchase_doc:PD-A")}
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200


def test_answers_are_cached_at_most_a_minute(client, erp, monkeypatch):
    from app import applink as erp_mod
    a, _ = two_docs(client)
    erp.allow = {("anna", "purchase_doc:PD-A")}
    clock = [1000.0]
    monkeypatch.setattr(erp_mod, "_now", lambda: clock[0])
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200
    n = len(erp.calls)
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200 and len(erp.calls) == n  # cached
    erp.allow = set()  # the ERP takes the right away
    clock[0] += 59
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200 and len(erp.calls) == n
    clock[0] += 2  # older than 60 s: asked again
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404 and len(erp.calls) == n + 1
    monkeypatch.setenv("DOCS_APP_CACHE_SECONDS", "600")  # never longer than a minute
    assert erp_mod.ttl() == 60


def test_lists_batch_the_question(client, erp):
    for i in range(5):
        app_upload(client, f"d{i}.txt", f"Lieferschein Nummer {i} Vorgang".encode(), ref=f"PD-{i}")
    erp.allow = {("anna", "purchase_doc:PD-1"), ("anna", "purchase_doc:PD-3")}
    login(client, "anna")
    lst = client.get(f"{API}/documents", params={"owner_app": "erp", "limit": 1}).json()
    assert lst["total"] == 2 and len(lst["items"]) == 1
    assert len(erp.calls) == 1 and len(erp.calls[0]["refs"]) == 5 and "external_ref" not in erp.calls[0]


def test_without_an_erp_link_nobody_reads_erp_documents(client, monkeypatch):
    """A sole user without DOCS_APP_ERP_URL: fail closed – also the administrator does not see the ERP's documents."""
    from app import applink as erp_mod
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN}")
    erp_mod.clear_cache()
    a = app_upload(client, "a.txt", b"Lieferschein ohne ERP-Adresse").json()
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404  # DOCS_AUTH=none: the sole user, an administrator
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json()["total"] == 0
    monkeypatch.setenv("DOCS_APP_ERP_URL", "http://127.0.0.1:9")  # an address but no can-read token: nobody is asked
    assert erp_mod.endpoint("erp") is None
    monkeypatch.setenv("DOCS_APP_ERP_CAN_READ_TOKEN", "CHANGE_ME")
    assert erp_mod.endpoint("erp") is None
    assert client.get(f"{API}/documents/{a['id']}", headers=APP_H).status_code == 200


# --- new versions, duplicates, the check result, quarantine ----------------------------------------------------------

def test_add_version_and_duplicates(client, erp):
    d = app_upload(client, "rechnung.txt", b"Rechnung Version eins Altbetrag", ref="PD-7").json()
    v = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "rechnung-v2.txt", "content_base64": b64(b"Rechnung Version zwei Neubetrag"), "content_type": "text/plain"})
    assert v.status_code == 200, v.text
    out = v.json()
    assert out["version"] == 2 and len(out["sha256"]) == 64 and out["check"]["status"] == "clean"
    doc = out["document"]
    assert [f["version"] for f in doc["files"]] == [1, 2] and "Neubetrag" in doc["text"]  # text follows, version 1 stays
    hits = client.get(f"{API}/documents", params={"q": "Neubetrag"}, headers=APP_H).json()
    assert [x["id"] for x in hits["items"]] == [d["id"]]
    # the same file again: in this document, or for the same reference
    r = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "again.txt", "content_base64": b64(b"Rechnung Version eins Altbetrag"), "content_type": "text/plain"})
    assert r.status_code == 409 and r.json()["code"] == "duplicate" and r.json()["document_id"] == d["id"]
    r = app_upload(client, "copy.txt", b"Rechnung Version zwei Neubetrag", ref="PD-7")
    assert r.status_code == 409 and r.json()["code"] == "duplicate" and r.json()["document_id"] == d["id"]
    assert app_upload(client, "copy.txt", b"Rechnung Version zwei Neubetrag", ref="PD-8").status_code == 200  # another record
    # multipart, like the upload
    r = client.post(f"{API}/documents/{d['id']}/versions", headers=APP_H, files={"file": ("v3.txt", b"Rechnung Version drei", "text/plain")})
    assert r.status_code == 200 and r.json()["version"] == 3
    from app import db, models as m, storage
    with db.SessionLocal() as s:
        first = s.query(m.StoredFile).filter_by(document_id=d["id"], version=1, role="main").one()
        assert storage.get(first.storage_key) == b"Rechnung Version eins Altbetrag"  # never changed
    # a person may not add a version to an ERP document; to their own, yes
    login(client, "me")
    mine = client.post(f"{API}/documents/upload-base64", json={"filename": "e.txt", "content_base64": b64(b"Eigener Brief"),
                                                                 "content_type": "text/plain"}).json()
    r = client.post(f"{API}/documents/{mine['id']}/versions-base64", json={"filename": "e2.txt", "content_base64": b64(b"Eigener Brief 2")})
    assert r.status_code == 200 and r.json()["version"] == 2
    erp.allow = {("me", "purchase_doc:PD-7")}
    r = client.post(f"{API}/documents/{d['id']}/versions-base64", json={"filename": "x.txt", "content_base64": b64(b"Fremd")})
    assert r.status_code == 409 and r.json()["code"] == "app_owned"


def test_check_result_rejected_and_quarantined(client, erp, monkeypatch):
    from app import db, models as m
    _suspicious(monkeypatch)
    with db.SessionLocal() as s:
        before = s.query(m.Document).count()
    r = app_upload(client, "bad.txt", b"KAPUTT Datei")
    assert r.status_code == 422 and r.json()["code"] == "rejected" and r.json()["reasons"] == ["Test refusal."]
    assert r.json()["check"] == {"status": "rejected", "reasons": ["Test refusal."]}
    r = app_upload(client, "odd.txt", b"VERDACHT Lieferschein", ref="PD-Q")
    assert r.status_code == 202, r.text
    body = r.json()
    assert body["code"] == "quarantined" and body["check"]["status"] == "quarantined" and body["check"]["quarantine_id"] == body["quarantine_id"]
    with db.SessionLocal() as s:
        assert s.query(m.Document).count() == before  # nothing stored as a document
    # the app sees and decides its own quarantined files, with a reason
    login(client, "me")
    client.post(f"{API}/documents/upload-base64", json={"filename": "p.txt", "content_base64": b64(b"VERDACHT privat"), "content_type": "text/plain"})
    client.cookies.clear()
    held = client.get(f"{API}/quarantine", headers=APP_H).json()["items"]
    assert [h["id"] for h in held] == [body["quarantine_id"]] and held[0]["external_ref"]["id"] == "PD-Q"
    r = client.post(f"{API}/quarantine/{body['quarantine_id']}/release", headers=APP_H, json={})
    assert r.status_code == 400 and r.json()["code"] == "reason_required"
    r = client.post(f"{API}/quarantine/{body['quarantine_id']}/release", headers=APP_H, json={"reason": "Lieferant bestaetigt, Datei ok"})
    assert r.status_code == 200, r.text
    doc = client.get(f"{API}/documents/{r.json()['document_id']}", headers=APP_H).json()
    assert doc["owner_app"] == "erp" and doc["external_ref"]["id"] == "PD-Q" and r.json()["readable"] is True
    with db.SessionLocal() as s:
        entry = s.query(m.AuditLog).filter_by(action="quarantine_release").one()
        assert entry.detail["reason"] == "Lieferant bestaetigt, Datei ok" and entry.actor == "app:erp"
    # a quarantined new version is added to its document when released; discard with a reason
    v = client.post(f"{API}/documents/{doc['id']}/versions-base64", headers=APP_H,
                    json={"filename": "v2.txt", "content_base64": b64(b"VERDACHT Version zwei"), "content_type": "text/plain"})
    assert v.status_code == 202 and v.json()["check"]["status"] == "quarantined"
    rel = client.post(f"{API}/quarantine/{v.json()['quarantine_id']}/release", headers=APP_H, json={"reason": "geprueft"}).json()
    assert rel["document_id"] == doc["id"]
    assert [f["version"] for f in client.get(f"{API}/documents/{doc['id']}", headers=APP_H).json()["files"]] == [1, 2]
    q = app_upload(client, "odd2.txt", b"VERDACHT noch eins", ref="PD-R").json()["quarantine_id"]
    assert client.post(f"{API}/quarantine/{q}/discard", headers=APP_H, json={"reason": "Spam"}).status_code == 204
    others = [h for h in client.get(f"{API}/quarantine", headers=APP_H).json()["items"]]
    assert others == []  # the person's file is not the app's business
    login(client, "me")
    assert len(client.get(f"{API}/quarantine").json()["items"]) == 1  # administrators keep their rules
    held = client.get(f"{API}/quarantine").json()["items"][0]
    assert client.post(f"{API}/quarantine/{held['id']}/release").status_code == 200  # no body, no reason needed for a person


# --- binding, clean-up, protection ---------------------------------------------------------------------------------------

def test_unbound_documents_go_to_the_trash_bound_ones_are_protected(client, erp, monkeypatch):
    from app import db, applink as erp_mod, models as m
    loose = app_upload(client, "loose.txt", b"Ohne Bestaetigung", ref="PD-L").json()
    kept = app_upload(client, "kept.txt", b"Mit Bestaetigung", ref="PD-K").json()
    client.post(f"{API}/documents/{kept['id']}/bind", headers=APP_H)
    with db.SessionLocal() as s:
        assert erp_mod.trash_unbound(s) == 0  # younger than 24 h
        for i in (loose["id"], kept["id"]):
            s.get(m.Document, i).created_at = datetime.now(timezone.utc) - timedelta(hours=25)
        s.commit()
        assert erp_mod.trash_unbound(s) == 1
        assert s.get(m.Document, loose["id"]).deleted_at is not None and s.get(m.Document, kept["id"]).deleted_at is None
    monkeypatch.setenv("DOCS_APP_BIND_HOURS", "2")
    late = app_upload(client, "late.txt", b"Spaet gebunden", ref="PD-S").json()
    with db.SessionLocal() as s:
        s.get(m.Document, late["id"]).created_at = datetime.now(timezone.utc) - timedelta(hours=3)
        s.commit()
        assert erp_mod.trash_unbound(s) == 1
    # binding after the clean-up brings it back (it was the ERP's commit)
    assert client.post(f"{API}/documents/{late['id']}/bind", headers=APP_H).json()["deleted_at"] is None
    # workflows and a person's batch never trash it; persons get a clear error; the ERP may
    login(client, "me")
    wf = client.post(f"{API}/workflows", json={"name": "Alles", "trigger": {"type": "button"},
                                               "actions": [{"type": "add_tags", "tags": ["wf"]}]}).json()
    pre = client.post(f"{API}/workflows/{wf['id']}/apply", json={"dry_run": True}).json()
    assert kept["id"] not in json.dumps(pre)  # a workflow never reaches an app's document
    erp.allow = {("me", "purchase_doc:PD-K")}
    assert client.delete(f"{API}/documents/{kept['id']}").json()["code"] == "app_owned"
    r = client.post(f"{API}/documents/batch", json={"ids": [kept["id"]], "actions": [{"type": "delete"}]}).json()
    assert r["change"] == 0
    with db.SessionLocal() as s:
        d = s.get(m.Document, kept["id"])
        assert d.deleted_at is None and [t.name for t in d.tags] == []
    client.cookies.clear()
    assert client.delete(f"{API}/documents/{kept['id']}", headers=APP_H).json()["ok"] is True


# --- file.inspect -------------------------------------------------------------------------------------------------------

def _files(root):
    return sorted(str(p) for p in root.rglob("*") if p.is_file()) if root.exists() else []


def test_inspect_stores_nothing(client, erp, tmp_path, monkeypatch):
    import tempfile
    from app import db, models as m
    from app.config import settings
    from test_einvoice import CII
    with db.SessionLocal() as s:
        docs, held, audits = s.query(m.Document).count(), s.query(m.Quarantine).count(), s.query(m.AuditLog).count()
    scratch = tmp_path / "tmp"  # an empty temp folder of its own: whatever the readers write there must be gone afterwards
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setenv("TMPDIR", str(scratch))
    stored = _files(settings.storage_dir)
    r = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": "rechnung.xml", "content_base64": b64(CII),
                                                                   "ops": ["check", "text", "read", "einvoice"]})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["check"]["status"] == "clean" and out["skipped"] == []
    assert out["einvoice"]["result"]["number"] == "RE-2026-0815" and out["einvoice"]["warnings"] == []
    assert "Kugelventil" in out["text"]["text"] and "suggestions" in out["read"]
    pdf = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": "brief.pdf", "content_base64": b64(pdf_with_text("Rechnung 42 Betrag 19,00 EUR")),
                                                                     "ops": ["text"]}).json()
    assert "Rechnung 42" in pdf["text"]["text"]
    with db.SessionLocal() as s:
        assert (s.query(m.Document).count(), s.query(m.Quarantine).count()) == (docs, held)
        notes = s.query(m.AuditLog).filter(m.AuditLog.id > audits).all()
        assert [n.action for n in notes] == ["inspect", "inspect"]
        assert "rechnung" not in json.dumps(notes[0].detail).lower() and "Kugelventil" not in json.dumps(notes[0].detail)
    assert _files(settings.storage_dir) == stored
    assert _files(scratch) == []
    # only the invoice asked and none in it: 422 with its code
    r = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": "x.pdf", "content_base64": b64(pdf_with_text("Brief")), "ops": ["einvoice"]})
    assert r.status_code == 422 and r.json()["code"] == "no_einvoice"
    r = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": "x.txt", "content_base64": b64(b"x"), "ops": ["magic"]})
    assert r.status_code == 400 and r.json()["code"] == "bad_op"
    # persons may inspect too (nothing is stored)
    login(client, "anna")
    assert client.post(f"{API}/files/inspect", json={"filename": "a.txt", "content_base64": b64(b"Hallo")}).json()["check"]["status"] == "clean"


def test_inspect_fails_closed_without_sandbox(client, erp, monkeypatch):
    from test_einvoice import CII
    monkeypatch.setenv("DOCS_SANDBOX_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("DOCS_SANDBOX_TOKEN", "sandbox-token-0123456789")
    out = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": "r.xml", "content_base64": b64(CII),
                                                                     "ops": ["check", "text", "einvoice"]}).json()
    assert out["check"]["status"] == "suspicious" and "sandbox" in out["check"]["reasons"][0]
    assert out["skipped"] == ["text", "einvoice"] and out["text"] is None and out["einvoice"] is None


def test_inspect_warnings_in_the_readers_language(client, erp):
    from test_einvoice import UBL
    out = client.post(f"{API}/files/inspect", headers={**APP_H, "Accept-Language": "fr-FR,fr;q=0.9"},
                      json={"filename": "u.xml", "content_base64": b64(UBL), "ops": ["einvoice"]}).json()
    assert out["einvoice"]["warning_codes"] == ["sum_mismatch"]
    assert out["einvoice"]["warnings"] == ["Le montant HT plus la TVA ne donne pas le montant TTC."]


# --- backup and restore -----------------------------------------------------------------------------------------------

def test_backup_restore_round_trip_keeps_owner_and_reference(client, erp, tmp_path, monkeypatch):
    from app import db, importer, models as m
    from app.config import settings
    d = app_upload(client, "r.txt", b"Rechnung fuer die Sicherung", ref="PD-BK").json()
    client.post(f"{API}/documents/{d['id']}/bind", headers=APP_H)
    login(client, "me")
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    with db.SessionLocal() as s:
        before = s.get(m.Document, d["id"])
        want = (before.owner_app, before.ext_app, before.ext_kind, before.ext_id, before.bound_at is not None, before.space_id)
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    if settings.is_sqlite:
        url = f"sqlite:///{other / 'docs.sqlite3'}"
    else:
        from conftest import database_url
        url = database_url(tmp_path)
    monkeypatch.setattr(settings, "database_url", url)
    from app.main import create_app
    monkeypatch.setenv("DOCS_ADMIN_LOGIN", "me")
    monkeypatch.setenv("DOCS_ADMIN_PASSWORD", "new-server-admin-pw")
    create_app(url, jobs=False)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert res.errors == [], res.errors
    with db.SessionLocal() as s:
        after = s.get(m.Document, d["id"])
        assert (after.owner_app, after.ext_app, after.ext_kind, after.ext_id, after.bound_at is not None, after.space_id) == want
        from app import auth
        assert s.get(auth.Space, after.space_id).kind == "app"


# --- the owner's decisions of 2026-12-14 („Passt“, design questions of review 6a) --------------------------------------

def test_admins_see_erp_files_in_the_quarantine_only_as_file_of_the_erp(client, erp, monkeypatch):
    """1: no file name, reference, target or ERP user for persons; administrators may discard but never release; the
    ERP's token releases (also an agent's proposal is refused)."""
    from app import db, models as m
    _suspicious(monkeypatch)
    qid = app_upload(client, "geheim-lieferant.txt", b"VERDACHT Lieferschein", ref="PD-SECRET",
                     headers={**APP_H, "X-Docs-Actor": "erp/kkrause"}).json()["quarantine_id"]
    doc = app_upload(client, "ok.txt", b"Lieferschein ohne Befund", ref="PD-V").json()
    vid = client.post(f"{API}/documents/{doc['id']}/versions-base64", headers=APP_H,
                      json={"filename": "version-geheim.txt", "content_base64": b64(b"VERDACHT Version"), "content_type": "text/plain"}).json()["quarantine_id"]
    login(client, "me")
    r = client.get(f"{API}/quarantine")
    items = {h["id"]: h for h in r.json()["items"]}
    assert set(items) == {qid, vid}
    for h in items.values():
        assert h["filename"] == "File of the ERP" and h["app_file"] is True and h["owner_app"] == "erp"
        assert h["external_ref"] is None and h["document_id"] is None and h["user"] == "app:erp"
    for secret in ("geheim-lieferant", "version-geheim", "PD-SECRET", "PD-V", "kkrause", doc["id"]):
        assert secret not in r.text, secret
    # never released by a person: not directly, not as an agent's proposal
    for q in (qid, vid):
        r = client.post(f"{API}/quarantine/{q}/release", json={})
        assert r.status_code == 409 and r.json()["code"] == "app_owned", r.text
    from test_review4 import _tool
    from test_security import _agent_token
    uid = client.get(f"{API}/me").json()["id"]
    tok = _agent_token(uid)["Authorization"].removeprefix("Bearer ")
    assert _tool(client, "quarantine_release", {"id": qid}, token=tok).get("code") == "app_owned"
    with db.SessionLocal() as s:
        assert s.query(m.Proposal).count() == 0 and s.get(m.Quarantine, qid).status == "held"
        assert [f.version for f in s.get(m.Document, doc["id"]).files if f.role == "main"] == [1]
    # discarding protects: allowed, and the history does not name the file either
    assert client.post(f"{API}/quarantine/{qid}/discard", json={}).status_code == 204
    audit = client.get(f"{API}/audit", params={"limit": 200})
    assert "geheim-lieferant" not in audit.text and "kkrause" not in audit.text and "PD-SECRET" not in audit.text
    held = [e for e in audit.json()["items"] if e["action"] in ("quarantine", "quarantine_discard")]
    assert held and all(e["detail"].get("hidden") and e["detail"]["owner_app"] == "erp" for e in held)
    # the ERP's token still sees everything of its own files and releases them
    client.cookies.clear()
    mine = client.get(f"{API}/quarantine", headers=APP_H).json()["items"]
    assert [(h["id"], h["filename"], h["document_id"], h["app_file"]) for h in mine] == [(vid, "version-geheim.txt", doc["id"], False)]
    r = client.post(f"{API}/quarantine/{vid}/release", headers=APP_H, json={"reason": "Lieferant bestaetigt"})
    assert r.status_code == 200 and r.json()["document_id"] == doc["id"]


def test_without_sign_in_docs_never_asks_the_erp_for_a_person(client, erp, monkeypatch, caplog, tmp_path):
    """2: DOCS_AUTH=none with the ERP link – ERP documents are closed for persons (only the token reads them), the ERP is
    never asked, Administration › Apps says so and the start logs one line."""
    from app.config import settings
    a = app_upload(client, "a.txt", b"Lieferschein Kugelventil ohne Anmeldung", ref="PD-N").json()
    erp.allow = {("me", "purchase_doc:PD-N")}
    login(client, "me")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200 and erp.calls  # with sign-in: the ERP decides
    from app import applink as erp_mod
    erp_mod.clear_cache()
    n = len(erp.calls)
    client.cookies.clear()
    monkeypatch.setattr(settings, "auth", "none")
    assert client.get(f"{API}/me").json()["login"] == "me"  # every request is the first administrator
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404
    assert client.get(f"{API}/files/{a['files'][0]['id']}").status_code == 404
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json() == {"total": 0, "items": []}
    assert client.get(f"{API}/documents", params={"owner_app": "erp", "q": "Kugelventil"}).json() == {"total": 0, "items": []}
    out = client.post(f"{API}/ask", json={"question": "Kugelventil Lieferschein"}).json()
    assert a["id"] not in json.dumps(out)
    assert len(erp.calls) == n  # never asked
    st = client.get(f"{API}/apps").json()
    assert st["no_sign_in"] is True and st["links"][0]["token"] is True and st["links"][0]["asks"] is False
    assert client.get(f"{API}/documents/{a['id']}", headers=APP_H).status_code == 200  # the ERP's token reads
    # one line at start
    from conftest import database_url
    from app.main import create_app
    monkeypatch.setattr(settings, "data_dir", tmp_path / "start")
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "start" / "files")
    import logging
    with caplog.at_level(logging.WARNING, logger="docs"):
        create_app(database_url(tmp_path), jobs=False)
    lines = [r.getMessage() for r in caplog.records if "never asks an app for a person" in r.getMessage()]
    assert len(lines) == 1 and "DOCS_AUTH=none" in lines[0]


def test_integrity_report_names_erp_documents_only_by_id_and_kind(client, erp, monkeypatch):
    """3: a missing or changed file of an ERP document: "ERP document <id> (purchase_doc)", never its title."""
    from app import db, integrity, models as m, notify, storage
    d = app_upload(client, "x.txt", b"Vertrauliche Bestellung", ref="PD-I", title="Geheime Bestellung Firma X").json()
    login(client, "me")
    own = client.post(f"{API}/documents/upload-base64", json={"filename": "o.txt", "content_base64": b64(b"Eigene Notiz"),
                                                              "content_type": "text/plain", "title": "Eigene Notiz"}).json()
    sent = []
    monkeypatch.setattr(notify, "send", lambda session, users, note, only=None: sent.append(note("en")) or [])
    with db.SessionLocal() as s:
        for doc_id in (d["id"], own["id"]):
            f = next(f for f in s.get(m.Document, doc_id).files if f.role == "main")
            storage._path(f.storage_key).write_bytes(b"changed behind Docs' back")
        v2 = app_upload(client, "y.txt", b"Noch eine vertrauliche Bestellung", ref="PD-J", title="Geheim zwei").json()
        storage.remove(next(f for f in s.get(m.Document, v2["id"]).files if f.role == "main").storage_key)  # missing
        res = integrity.check(s, backups=False)
        s.commit()
    text = " ".join(res["problems"])
    assert f"changed: ERP document {d['id']} (purchase_doc)" in text and f"missing: ERP document {v2['id']} (purchase_doc)" in text
    assert "Geheim" not in text and "PD-I" not in text and "PD-J" not in text
    assert "Eigene Notiz" in text  # Docs' own documents keep their title
    assert sent and "Geheime Bestellung" not in " ".join(sent[0].lines)
    assert "Geheime Bestellung" not in client.get(f"{API}/integrity").text


def test_service_token_actor_header_is_cleaned_and_prefixed(client, monkeypatch):
    """5: with DOCS_SERVICE_TOKEN, X-Docs-Actor never writes a person's login as the actor: `service/<name>`."""
    from app import db, models as m
    monkeypatch.setenv("DOCS_SERVICE_TOKEN", "svc-token-0123456789abcdef")
    d = client.post(f"{API}/documents/upload-base64", json={"filename": "n.txt", "content_base64": b64(b"Notiz"), "content_type": "text/plain"}).json()
    h = {"Authorization": "Bearer svc-token-0123456789abcdef"}
    for i, (header, want) in enumerate((("me", "service/me"), ("service/backup job", "service/backupjob"),
                                        ("<script>anna</script>", "service/scriptanna/script"), (None, "service"))):
        r = client.post(f"{API}/documents/{d['id']}/tags", json={"add": [f"t{i}"]}, headers={**h, **({"X-Docs-Actor": header} if header else {})})
        assert r.status_code == 200, r.text
        with db.SessionLocal() as s:
            last = s.query(m.AuditLog).filter(m.AuditLog.document_id == d["id"]).order_by(m.AuditLog.id.desc()).first()
            assert last.actor == want, (header, last.actor)


def test_erp_documents_in_the_trash_are_gone_for_persons(client, erp):
    """6: a document the ERP deleted answers 404 for persons on every read path, even when the ERP allowed it; only the
    ERP's token reads and restores it."""
    a, b = two_docs(client)
    erp.allow = {("anna", "purchase_doc:PD-A"), ("anna", "purchase_doc:PD-B")}
    assert client.delete(f"{API}/documents/{a['id']}", headers=APP_H).json()["ok"] is True
    login(client, "anna")
    assert client.get(f"{API}/documents/{b['id']}").status_code == 200  # the live one: the ERP decides
    n = len(erp.calls)
    fa = a["files"][0]["id"]
    for path in (f"{API}/documents/{a['id']}", f"{API}/files/{fa}", f"{API}/documents/{a['id']}/original",
                 f"{API}/documents/{a['id']}/thumbnail", f"{API}/documents/{a['id']}/page/1", f"{API}/documents/{a['id']}/page-image"):
        assert client.get(path).status_code == 404, path
    assert client.get(f"{API}/audit", params={"document_id": a["id"]}).status_code == 404
    for params in ({"owner_app": "erp", "trash": True}, {"owner_app": "erp", "trash": True, "q": "Alpha"}):
        assert client.get(f"{API}/documents", params=params).json() == {"total": 0, "items": []}, params
    lst = client.get(f"{API}/documents", params={"owner_app": "erp"}).json()
    assert [x["id"] for x in lst["items"]] == [b["id"]]
    z = zipfile.ZipFile(io.BytesIO(client.get(f"{API}/export", params={"owner_app": "erp", "trash": True}).content))
    assert a["id"] not in z.read("index.csv").decode()
    out = client.post(f"{API}/ask", json={"question": "Kugelventil Projekt Alpha"}).json()
    assert a["id"] not in json.dumps(out)
    r = client.post(f"{API}/documents/{a['id']}/restore")
    assert r.status_code == 404
    pre = client.post(f"{API}/documents/batch", json={"ids": [a["id"]], "actions": [{"type": "tag", "add": ["x"]}], "dry_run": True}).json()
    assert pre["reasons"] == {"not_found": 1}
    assert all(c["refs"] != [{"app": "erp", "kind": "purchase_doc", "id": "PD-A"}] for c in erp.calls[n:])  # not even asked
    # the ERP reads and restores it; then the ERP decides again
    client.cookies.clear()
    assert client.get(f"{API}/documents/{a['id']}", headers=APP_H).status_code == 200
    assert client.post(f"{API}/documents/{a['id']}/restore", headers=APP_H).status_code == 200
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200


def test_backup_findings_name_erp_documents_only_by_id_and_kind(client, erp, tmp_path, monkeypatch):
    """Decision 3 also for backup sets: a damaged or missing file of an ERP document is named `ERP document <id>
    (<kind>)` in verify (Administration › Backups, the integrity run) and in a new set's problems, never by its path."""
    from app import db, integrity, models as m, storage
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    d = app_upload(client, "x.txt", b"Vertrauliche Bestellung", ref="PD-BV", title="Geheime Bestellung Firma Y").json()
    login(client, "me")
    own = client.post(f"{API}/documents/upload-base64", json={"filename": "o.txt", "content_base64": b64(b"Eigene Notiz"),
                                                              "content_type": "text/plain", "title": "Eigene Notiz"}).json()
    name = client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    root = tmp_path / "backups" / name
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    paths = {doc["id"]: doc["files"][0]["backup_path"] for doc in data["documents"]}
    assert "Geheime Bestellung" in paths[d["id"]]  # the set itself keeps the readable path (administrators' copy)
    for doc_id in (d["id"], own["id"]):
        (root / paths[doc_id]).write_bytes(b"changed in the set")
    out = client.post(f"{API}/backups/{name}/verify").json()
    text = " ".join(out["problems"])
    assert out["ok"] is False and f"changed: ERP document {d['id']} (purchase_doc)" in text
    assert f"document file wrong: ERP document {d['id']} (purchase_doc)" in text
    assert "Geheime Bestellung" not in text and "Eigene Notiz" in text  # Docs' own documents keep their path
    with db.SessionLocal() as s:
        res = integrity.check(s, backups=True)
        s.commit()
    assert "Geheime Bestellung" not in " ".join(res["problems"]) and any(f"ERP document {d['id']}" in p for p in res["problems"])
    # an older set without data/document.json: the app's space still tells
    (root / "data" / "document.json").unlink()
    text = " ".join(client.post(f"{API}/backups/{name}/verify").json()["problems"])
    assert f"ERP document {d['id']}" in text and "Geheime Bestellung" not in text
    # a file missing in storage when a set is made: the set's problems do not name it either
    with db.SessionLocal() as s:
        storage.remove(next(f for f in s.get(m.Document, d["id"]).files if f.role == "main").storage_key)
    second = client.post(f"{API}/backups", json={"label": "b"}).json()
    listed = next(b for b in client.get(f"{API}/backups").json()["items"] if b["name"] == second["name"])
    assert f"missing: ERP document {d['id']} (purchase_doc)" in listed["problems"] and "Geheime" not in json.dumps(listed)
