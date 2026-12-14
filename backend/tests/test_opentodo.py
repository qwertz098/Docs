"""OpenTodo on documents (decision of 2026-12-14): the connection per person, tasks and notes from documents (draft,
create, batch), linking existing ones, search (also on end-to-end encrypted accounts), unlinking, the state by webhook
(signature, replay, old timestamps) and by refresh, the workflow action, the rights of other people and agents, the
address rules, the migration and the backup. OpenTodo is a fake behind httpx.MockTransport (its HTTP API as published
in its OpenAPI description); invented data only. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import ipaddress
import json
import time
from datetime import date

import httpx
import pytest

from test_groups import login

API = "/api/v1"
BASE = "https://todo.example.test"
TOKEN = "ot_test_token_0123456789abcdefghijklmnop"
CIPHER = "enc:v1:QUJDREVGR0hJSktMTU5PUA"


class FakeOpenTodo:
    """The routes of OpenTodo's REST API Docs uses, in memory."""

    def __init__(self):
        self.tasks: dict[str, dict] = {}
        self.notes: dict[str, dict] = {}
        self.attachments: list[dict] = []
        self.appends: list[dict] = []
        self.webhooks: dict[str, dict] = {}
        self.calls: list[tuple[str, str, dict | None, dict]] = []
        self.encrypted = False
        self.attachments_on = True
        self.private_target = False
        self.n = 0

    def _id(self) -> str:
        self.n += 1
        return f"00000000-0000-4000-8000-{self.n:012d}"

    def handler(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        path, method = request.url.path, request.method
        self.calls.append((method, path, body, dict(request.headers)))
        if request.headers.get("authorization") != f"Bearer {TOKEN}":
            return httpx.Response(401, json={"error": {"code": "unauthorized", "message": "no"}})
        if path == "/api/v1/me":
            return httpx.Response(200, json={"user": {"id": "u1", "name": "Erika Muster", "email": "erika@example.test", "role": "owner"},
                                             "encryption": {"enabled": self.encrypted, "keyVersion": 1 if self.encrypted else 0},
                                             "auth": {"method": "token", "scope": "full"}})
        if path == "/api/v1/health":
            return httpx.Response(200, json={"status": "ok", "version": "1.20.0"})
        if path == "/api/v1/projects":
            return httpx.Response(200, json={"projects": [{"id": "p-home", "name": CIPHER if self.encrypted else "Haushalt", "archived": False},
                                                          {"id": "p-old", "name": "Alt", "archived": True}]})
        if path == "/api/v1/webhooks" and method == "POST":
            if self.private_target:
                return httpx.Response(400, json={"error": {"code": "private_target", "message": "private"}})
            hid = self._id()
            self.webhooks[hid] = {**body, "id": hid, "secret": f"whsec_{hid}"}
            return httpx.Response(201, json={"webhook": self.webhooks[hid]})
        if path.startswith("/api/v1/webhooks/") and method == "DELETE":
            self.webhooks.pop(path.rsplit("/", 1)[1], None)
            return httpx.Response(204)
        for coll, store in (("tasks", self.tasks), ("notes", self.notes)):
            pre = f"/api/v1/{coll}"
            if path == pre and method == "POST":
                iid = self._id()
                item = {"id": iid, "title": body.get("title", ""), "description": body.get("description", ""), "project_id": body.get("project_id"),
                        "due": body.get("due"), "origin": body.get("origin"), "completed_at": None, "deleted_at": None}
                if self.encrypted:  # what a device makes of it later; the server answers with what it stored
                    item = {**item, "title": CIPHER}
                store[iid] = item
                return httpx.Response(201, json=item)
            if path == pre and method == "GET":
                return httpx.Response(200, json={coll: [x for x in store.values() if not x.get("deleted_at")]})
            if path.startswith(pre + "/"):
                rest = path[len(pre) + 1:].split("/")
                item = store.get(rest[0])
                if item is None:
                    return httpx.Response(404, json={"error": {"code": "not_found", "message": "no"}})
                if len(rest) == 1 and method == "GET":
                    return httpx.Response(200, json=item)
                if rest[1:] == ["attachments"] and method == "POST":
                    if not self.attachments_on:
                        return httpx.Response(403, json={"error": {"code": "attachments_disabled", "message": "off"}})
                    self.attachments.append({"item": rest[0], **body})
                    return httpx.Response(201, json={"id": self._id(), "uploaded": False})
                if rest[1:] in (["note", "append"], ["append"]) and method == "POST":
                    self.appends.append({"item": rest[0], **body})
                    return httpx.Response(201, json={"append_id": "a1"})
        return httpx.Response(404, json={"error": {"code": "not_found", "message": path}})


@pytest.fixture()
def fake(monkeypatch):
    from app import opentodo
    f = FakeOpenTodo()
    monkeypatch.setattr(opentodo, "transport_factory", lambda: httpx.MockTransport(f.handler))
    monkeypatch.delenv("DOCS_PUBLIC_URL", raising=False)
    return f


def upload(client, name="Rechnung.txt", text="Rechnung Stadtwerke Kundennummer 4711"):
    r = client.post(f"{API}/documents/upload", files={"files": (name, text.encode(), "text/plain")})
    assert r.status_code == 200, r.text
    return r.json()["added"][0]


def invoice(client):
    d = upload(client)
    r = client.patch(f"{API}/documents/{d['id']}", json={"title": "Stromrechnung Dezember", "correspondent": "Stadtwerke Musterstadt", "doc_type": "invoice",
                                                         "amount": 120.5, "currency": "EUR", "doc_date": "2026-12-01", "due_date": "2026-12-20"})
    assert r.status_code == 200, r.text
    return r.json()


def connect(client, **extra):
    r = client.post(f"{API}/todo/connection", json={"base_url": BASE + "/api/v1/", "token": TOKEN, "docs_url": "https://docs.example.test", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def sign(secret: str, body: bytes, ts: int | None = None) -> dict:
    from app import opentodo
    ts = int(time.time()) if ts is None else ts
    return {"X-OpenTodo-Timestamp": str(ts), "X-OpenTodo-Signature": opentodo.sign(secret, str(ts), body), "Content-Type": "application/json"}


# --- the connection ---------------------------------------------------------------------------------------------------

def test_connect_check_and_disconnect(client, fake):
    from app import db
    from app.todos import TodoConnection
    assert client.get(f"{API}/todo/connection").json()["connected"] is False
    assert client.post(f"{API}/todo/connection", json={"base_url": BASE}).json()["code"] == "todo_token_missing"
    bad = client.post(f"{API}/todo/connection", json={"base_url": BASE, "token": "ot_wrong_token_xxxxxxxxxxxxxxxx"})
    assert bad.status_code == 502 and bad.json()["code"] == "todo_unauthorized"
    assert client.get(f"{API}/todo/connection").json()["connected"] is False  # nothing stored after a failed check
    c = connect(client, default_project_id="p-home", default_project_name="Haushalt", done_tag=True)
    assert c["connected"] and c["base_url"] == BASE and c["account"] == "Erika Muster" and c["server_version"] == "1.20.0"
    assert c["encrypted"] is False and c["default_project_id"] == "p-home" and c["done_tag"] is True
    # the webhook back to Docs was made in OpenTodo, at Docs' address
    assert c["hook"] == "auto" and c["hook_url"].startswith("https://docs.example.test/api/v1/opentodo/hook/")
    hook = next(iter(fake.webhooks.values()))
    assert hook["url"] == c["hook_url"] and "task.completed" in hook["events"] and "task.deleted" in hook["events"]
    # the token is never in an answer, the audit log or the database in clear text
    assert TOKEN not in json.dumps(c) and TOKEN not in client.get(f"{API}/audit").text
    with db.SessionLocal() as s:
        row = s.query(TodoConnection).one()
        assert TOKEN not in row.token_enc and hook["secret"] not in (row.hook_secret_enc or "")
    chk = client.get(f"{API}/todo/check").json()
    assert chk["account"] == "Erika Muster" and chk["projects"] == [{"id": "p-home", "name": "Haushalt"}]  # archived left out
    assert client.get(f"{API}/todo/projects").json()["items"] == [{"id": "p-home", "name": "Haushalt"}]
    # changing settings keeps the token; another address needs it again (never sent to another server)
    assert client.post(f"{API}/todo/connection", json={"base_url": BASE, "done_tag": False}).json()["done_tag"] is False
    moved = client.post(f"{API}/todo/connection", json={"base_url": "https://other.example.test"})
    assert moved.json()["code"] == "todo_token_missing"
    assert client.delete(f"{API}/todo/connection").status_code == 200
    assert fake.webhooks == {}  # the webhook Docs made is removed again
    assert client.get(f"{API}/todo/connection").json()["connected"] is False


def test_webhook_setup_falls_back_to_manual(client, fake):
    fake.private_target = True
    c = connect(client)
    assert c["hook"] == "off" and c["hook_note"] == "todo_hook_private"
    c = client.post(f"{API}/todo/connection", json={"base_url": BASE, "hook_secret": "whsec_typed_by_hand"}).json()
    assert c["hook"] == "manual" and c["hook_note"] is None
    # without an address of Docs the automatic setup is not tried
    client.delete(f"{API}/todo/connection")
    fake.private_target = False
    c = client.post(f"{API}/todo/connection", json={"base_url": BASE, "token": TOKEN}).json()
    assert c["hook"] == "off" and c["hook_note"] == "todo_hook_no_url" and fake.webhooks == {}


def test_address_rules(client, monkeypatch):
    from app import net, opentodo
    from app.commands import CommandError
    from app.config import settings
    answers = {"todo.lan": ["192.168.1.20"], "tail.lan": ["100.100.1.2"], "todo.example.test": ["93.184.216.34"], "me.local": ["127.0.0.1"],
               "meta.lan": ["169.254.169.254"], "v6.lan": ["fd00::5"]}
    monkeypatch.setattr(net, "_resolve", lambda h: [ipaddress.ip_address(x) for x in answers.get(h, [h] if net.parse_ip(h) else [])])

    def code(url):
        try:
            opentodo.check_address(opentodo.clean_base(url))
            return "ok"
        except CommandError as exc:
            return exc.code
    assert code("http://todo.lan:8080") == "ok"  # the home network, also over plain http
    assert code("http://tail.lan") == "ok" and code("http://v6.lan") == "ok"
    assert code("https://todo.example.test") == "ok"
    assert code("http://todo.example.test") == "todo_https"  # the internet only over https
    assert code("http://meta.lan") == "todo_address"  # link-local / cloud metadata: never
    monkeypatch.setattr(settings, "auth", "local")
    assert code("http://me.local:3000") == "todo_address"  # this computer: not with several people
    monkeypatch.setenv("DOCS_ALLOW_INTERNAL_HOSTS", "me.local")
    assert code("http://me.local:3000") == "ok"  # … unless an administrator allowed it
    monkeypatch.delenv("DOCS_ALLOW_INTERNAL_HOSTS")
    monkeypatch.setattr(settings, "auth", "none")
    assert code("http://me.local:3000") == "ok"  # the sole user next to their own OpenTodo
    assert code("ftp://todo.lan") == "todo_address" and code("https://user:pw@todo.lan") == "todo_address"
    assert opentodo.clean_base("HTTPS://Todo.Example.Test/sub/api/v1/") == "https://todo.example.test/sub"
    assert opentodo.parse_ref("https://todo.example.test/?task=abc-1", "https://todo.example.test") == ("task", "abc-1")
    assert opentodo.parse_ref("https://evil.example.test/?task=abc-1", "https://todo.example.test") is None
    assert opentodo.parse_ref("abc_2", BASE) == (None, "abc_2") and opentodo.parse_ref("a b", BASE) is None


# --- the OpenTodo of this stack (Compose profile opentodo) ----------------------------------------------------------------

INTERNAL = "http://opentodo:8080"
PUBLIC = "https://todo.example.com"


@pytest.fixture()
def stack(monkeypatch, fake):
    """DOCS_OPENTODO_URL / _PUBLIC_URL / _HOOK_URL as compose.yaml sets them."""
    monkeypatch.setenv("DOCS_OPENTODO_URL", INTERNAL + "/")
    monkeypatch.setenv("DOCS_OPENTODO_PUBLIC_URL", PUBLIC)
    monkeypatch.setenv("DOCS_OPENTODO_HOOK_URL", "http://docs:8080/")
    return fake


def test_stack_connection_is_prefilled_and_split(client, stack):
    from app import db
    from app.todos import TodoConnection
    c = client.get(f"{API}/todo/connection").json()
    assert c["connected"] is False and c["base_url_fixed"] is True and c["base_url"] == PUBLIC  # shown, not to be typed
    # only the token: any address sent along is ignored, the API is called at the internal address
    c = client.post(f"{API}/todo/connection", json={"base_url": "https://elsewhere.example.test", "token": TOKEN}).json()
    assert c["connected"] and c["base_url_fixed"] and c["base_url"] == PUBLIC
    assert {x[3]["host"] for x in stack.calls} == {"opentodo:8080"}
    with db.SessionLocal() as s:
        assert s.query(TodoConnection).one().base_url == INTERNAL
    # the webhook goes to Docs inside the stack, made automatically without DOCS_PUBLIC_URL or a typed address of Docs
    assert c["hook"] == "auto" and c["hook_url"].startswith("http://docs:8080/api/v1/opentodo/hook/")
    assert next(iter(stack.webhooks.values()))["url"] == c["hook_url"]
    # links people click use the public address; the document link in the task still uses Docs' own address
    d = invoice(client)
    x = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task"}).json()
    assert x["url"] == f"{PUBLIC}/?task={x['remote_id']}"
    assert {x[3]["host"] for x in stack.calls} == {"opentodo:8080"}
    # a pasted link with the public address (or the internal one) is this server's
    other = upload(client, "Brief.txt", "Brief der Hausverwaltung Musterweg 3")
    for ref in (f"{PUBLIC}/?task={x['remote_id']}", f"{INTERNAL}/?task={x['remote_id']}"):
        r = client.post(f"{API}/documents/{other['id']}/todos/link", json={"id": other["id"], "ref": ref})
        assert r.status_code == 200 and r.json()["url"] == f"{PUBLIC}/?task={x['remote_id']}", r.text
    hits = client.get(f"{API}/todo/search", params={"q": "Stadtwerke"}).json()["items"]
    assert hits and all(h["url"].startswith(PUBLIC + "/?task=") for h in hits)
    assert client.post(f"{API}/documents/{other['id']}/todos/link",
                       json={"id": other["id"], "ref": f"https://evil.example.test/?task={x['remote_id']}"}).json()["code"] == "todo_bad_ref"
    # the webhook from OpenTodo reaches Docs at the internal address (host "docs") and is taken
    hook = next(iter(stack.webhooks.values()))
    body = json.dumps({"version": 1, "id": "d-stack", "event": "task.completed",
                       "data": {"task": {**stack.tasks[x["remote_id"]], "completed_at": 1760000000000}}}).encode()
    r = client.post(c["hook_url"].removeprefix("http://docs:8080"), content=body, headers={**sign(hook["secret"], body), "Host": "docs:8080"})
    assert r.status_code == 200 and r.json()["links"] >= 1, r.text


def test_stack_without_public_url_and_older_connection(client, stack, monkeypatch):
    monkeypatch.delenv("DOCS_OPENTODO_PUBLIC_URL")
    monkeypatch.delenv("DOCS_OPENTODO_URL")
    connect(client)  # a person's own OpenTodo, connected before the administrator added the stack's
    monkeypatch.setenv("DOCS_OPENTODO_URL", INTERNAL)
    c = client.get(f"{API}/todo/connection").json()
    assert c["base_url_fixed"] and c["base_url"] == BASE  # it keeps working where it is
    assert c["hook_url"].startswith("https://docs.example.test/")  # not the stack's internal Docs address
    # moving to the stack's OpenTodo needs the token again: a token is never sent to another server
    assert client.post(f"{API}/todo/connection", json={}).json()["code"] == "todo_token_missing"
    c = client.post(f"{API}/todo/connection", json={"token": TOKEN}).json()
    assert c["base_url"] == INTERNAL  # without DOCS_OPENTODO_PUBLIC_URL the links use the internal address


def test_stack_address_passes_the_check(monkeypatch):
    from app import net, opentodo
    from app.config import settings
    answers = {"opentodo": ["172.18.0.5"], "todo.host": ["127.0.0.1"]}
    monkeypatch.setattr(net, "_resolve", lambda h: [ipaddress.ip_address(x) for x in answers.get(h, [])])
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.delenv("DOCS_OPENTODO_URL", raising=False)
    opentodo.check_address(opentodo.clean_base(INTERNAL))  # a Compose service: a private address, plain http
    with pytest.raises(opentodo.TodoError):
        opentodo.check_address("http://todo.host:8080")  # this computer with several people …
    monkeypatch.setenv("DOCS_OPENTODO_URL", "http://todo.host:8080")
    opentodo.check_address("http://todo.host:8080")  # … unless it is the administrator's DOCS_OPENTODO_URL
    monkeypatch.setenv("DOCS_OPENTODO_HOOK_URL", "ftp://docs")
    with pytest.raises(opentodo.TodoError):
        opentodo.hook_base()


# --- tasks and notes from documents ------------------------------------------------------------------------------------

def test_draft_create_note_and_list(client, fake):
    connect(client, default_project_id="p-home")
    d = invoice(client)
    client.post(f"{API}/account/language", json={"lang": "de"})
    dr = client.get(f"{API}/documents/{d['id']}/todo-draft", params={"kind": "task"}).json()
    assert dr["title"] == "Bezahlen: Stadtwerke Musterstadt 120,50 EUR" and dr["due"] == "2026-12-20" and dr["project_id"] == "p-home"
    assert "Partner: Stadtwerke Musterstadt" in dr["description"] and "Betrag: 120,50 EUR" in dr["description"]
    assert dr["link"] == f"https://docs.example.test/documents/{d['id']}" and dr["link"] in dr["description"]
    assert client.get(f"{API}/documents/{d['id']}/todo-draft", params={"kind": "note"}).json()["title"] == "Stromrechnung Dezember"
    t = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task"}).json()
    assert t["kind"] == "task" and t["state"] == "open" and t["due"] == "2026-12-20" and t["title"].startswith("Bezahlen:")
    assert t["url"] == f"{BASE}/?task={t['remote_id']}" and t["attached"] == "attachment"
    sent = fake.tasks[t["remote_id"]]
    assert sent["project_id"] == "p-home" and sent["due"] == {"date": "2026-12-20"} and sent["origin"]["url"] == dr["link"]
    assert fake.attachments == [{"item": t["remote_id"], "url": dr["link"], "name": "Docs: Stromrechnung Dezember"}]
    assert any("idempotency-key" in h for m_, p, _, h in fake.calls if m_ == "POST" and p == "/api/v1/tasks")
    # a note, with attachments switched off in OpenTodo: the link is appended to its text
    fake.attachments_on = False
    n = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "note", "title": "Zählerstand notieren", "project_id": "inbox"}).json()
    assert n["kind"] == "note" and n["due"] is None and n["attached"] == "text" and fake.notes[n["remote_id"]]["project_id"] is None
    assert fake.appends[-1]["text"] == f"[Docs: Stromrechnung Dezember]({dr['link']})"
    got = client.get(f"{API}/documents/{d['id']}/todos").json()
    assert got["connected"] and [x["kind"] for x in got["items"]] == ["task", "note"]
    assert client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "event"}).json()["code"] == "bad_kind"
    hist = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]]
    assert hist.count("todo_create") == 2


def test_batch_each_and_one(client, fake):
    connect(client)
    a, b = invoice(client), upload(client, "Brief.txt", "Ein Brief")
    out = client.post(f"{API}/todos/batch", json={"ids": [a["id"], b["id"], "missing"], "mode": "each"}).json()
    assert len(out["items"]) == 2 and out["skipped"] == [{"id": "missing", "code": "not_found"}] and len(fake.tasks) == 2
    one = client.post(f"{API}/todos/batch", json={"ids": [a["id"], b["id"]], "mode": "one"}).json()
    assert len(one["items"]) == 2 and len({x["remote_id"] for x in one["items"]}) == 1 and len(fake.tasks) == 3
    task = fake.tasks[one["items"][0]["remote_id"]]
    assert task["title"] == "2 documents" and task["due"] == {"date": "2026-12-20"} and f"/documents/{b['id']}" in task["description"]
    assert len([x for x in fake.attachments if x["item"] == task["id"]]) == 2
    assert client.post(f"{API}/todos/batch", json={"ids": [], "mode": "one"}).json()["code"] == "too_many"


def test_search_link_and_unlink(client, fake):
    connect(client)
    d = upload(client)
    fake.tasks["t-gas"] = {"id": "t-gas", "title": "Gasvertrag kündigen", "description": "bis Ende Januar", "due": {"date": "2027-01-31"},
                           "completed_at": None, "deleted_at": None}
    fake.tasks["t-old"] = {"id": "t-old", "title": "Gas ablesen", "description": "", "due": None, "completed_at": 1760000000000, "deleted_at": None}
    fake.notes["n-1"] = {"id": "n-1", "title": "Notiz zum Gasvertrag", "description": "", "deleted_at": None}
    found = client.get(f"{API}/todo/search", params={"q": "gas", "document_id": d["id"]}).json()
    assert found["encrypted"] is False and [x["id"] for x in found["items"]] == ["t-gas", "n-1", "t-old"]  # open first, then done
    assert [x["id"] for x in client.get(f"{API}/todo/search", params={"q": "vertrag", "kind": "note"}).json()["items"]] == ["n-1"]
    by_link = client.get(f"{API}/todo/search", params={"q": f"{BASE}/?task=t-gas"}).json()["items"]
    assert [x["id"] for x in by_link] == ["t-gas"]
    x = client.post(f"{API}/documents/{d['id']}/todos/link", json={"ref": f"{BASE}/?note=n-1"}).json()
    assert x["kind"] == "note" and x["title"] == "Notiz zum Gasvertrag" and x["attached"] == "attachment"
    y = client.post(f"{API}/documents/{d['id']}/todos/link", json={"ref": "t-gas"}).json()  # a bare id: tried as task first
    assert y["kind"] == "task" and y["due"] == "2027-01-31"
    again = client.post(f"{API}/documents/{d['id']}/todos/link", json={"ref": "t-gas"}).json()
    assert again["id"] == y["id"] and len(fake.attachments) == 2  # linked once, the attachment not put twice
    assert client.get(f"{API}/todo/search", params={"q": "gas", "document_id": d["id"]}).json()["items"][0]["linked"] is True
    assert client.post(f"{API}/documents/{d['id']}/todos/link", json={"ref": "https://elsewhere.example.test/?task=t-gas"}).json()["code"] == "todo_bad_ref"
    assert client.post(f"{API}/documents/{d['id']}/todos/link", json={"ref": "t-none-0000"}).json()["code"] == "todo_not_found"
    assert client.delete(f"{API}/documents/{d['id']}/todos/{y['id']}").status_code == 200
    assert [i["id"] for i in client.get(f"{API}/documents/{d['id']}/todos").json()["items"]] == [x["id"]]
    assert "t-gas" in fake.tasks  # unlinking never touches OpenTodo
    assert client.delete(f"{API}/documents/{d['id']}/todos/{y['id']}").status_code == 404


def test_encrypted_account(client, fake):
    fake.encrypted = True
    c = connect(client)
    assert c["encrypted"] is True
    assert client.get(f"{API}/todo/projects").json()["items"] == [{"id": "p-home", "name": None}]  # ciphertext is never shown
    d = invoice(client)
    t = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task", "title": "Strom bezahlen"}).json()
    assert t["title"] == "Strom bezahlen"  # what Docs wrote (in plain text), not the ciphertext OpenTodo answers
    s = client.get(f"{API}/todo/search", params={"q": "strom"}).json()
    assert s == {"encrypted": True, "items": []}  # OpenTodo cannot search, Docs cannot read the titles
    by_link = client.get(f"{API}/todo/search", params={"q": t["url"]}).json()["items"]
    assert by_link[0]["id"] == t["remote_id"] and by_link[0]["title"] is None and by_link[0]["state"] == "open"
    # a refresh keeps the plain snapshot, but takes the state (plain on encrypted accounts too)
    fake.tasks[t["remote_id"]]["completed_at"] = 1760000000000
    _age_links()
    got = client.get(f"{API}/documents/{d['id']}/todos", params={"refresh": True}).json()["items"][0]
    assert got["state"] == "done" and got["title"] == "Strom bezahlen"


def _age_links():
    from datetime import datetime, timezone
    from sqlalchemy import update
    from app import db
    from app.todos import TodoLink
    with db.SessionLocal() as s:
        s.execute(update(TodoLink).values(checked_at=datetime(2026, 1, 1, tzinfo=timezone.utc)))
        s.commit()


def test_refresh_at_most_once_a_minute(client, fake):
    connect(client)
    d = upload(client)
    t = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task", "title": "Anrufen"}).json()
    fake.tasks[t["remote_id"]].update(title="Zurückrufen", due={"date": "2027-02-01"})
    gets = lambda: len([c for c in fake.calls if c[0] == "GET" and c[1].startswith("/api/v1/tasks/")])  # noqa: E731
    before = gets()
    got = client.get(f"{API}/documents/{d['id']}/todos", params={"refresh": True}).json()["items"][0]
    assert gets() == before and got["title"] == "Anrufen"  # checked just now (created): not asked again
    _age_links()
    got = client.get(f"{API}/documents/{d['id']}/todos", params={"refresh": True}).json()["items"][0]
    assert gets() == before + 1 and got["title"] == "Zurückrufen" and got["due"] == "2027-02-01"
    del fake.tasks[t["remote_id"]]  # purged in OpenTodo
    _age_links()
    assert client.get(f"{API}/documents/{d['id']}/todos", params={"refresh": True}).json()["items"][0]["state"] == "deleted"
    # OpenTodo down: the last states, marked stale
    from app import opentodo

    def down(request):
        raise httpx.ConnectError("down")
    opentodo.transport_factory = lambda: httpx.MockTransport(down)
    _age_links()
    out = client.get(f"{API}/documents/{d['id']}/todos", params={"refresh": True}).json()
    assert out["stale"] is True and out["items"][0]["state"] == "deleted"


# --- the webhook ---------------------------------------------------------------------------------------------------------

def test_webhook_signature_replay_and_done_tag(client, fake):
    from app import opentodo, todos
    c = connect(client, done_tag=True)
    secret = next(iter(fake.webhooks.values()))["secret"]
    hook = c["hook_url"].replace("https://docs.example.test", "")
    d = upload(client)
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["todo"]})
    t = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task", "title": "Bezahlen"}).json()

    def event(name, **task):
        return json.dumps({"version": 1, "id": f"dlv-{name}-{time.time_ns()}", "event": name, "time": 1, "source": "device",
                           "data": {"task": {"id": t["remote_id"], "title": "Bezahlt!", "completed_at": None, "deleted_at": None, **task}},
                           "changes": {}}).encode()
    body = event("task.completed", completed_at=1760000000000)
    assert client.post(hook, content=body, headers={**sign("whsec_wrong", body)}).status_code == 401
    assert client.post(hook, content=body, headers={**sign(secret, body, int(time.time()) - 600)}).status_code == 401  # too old
    assert client.post(hook, content=body + b" ", headers=sign(secret, body)).status_code == 401  # changed body
    assert client.post(hook.replace(c["hook_url"].rsplit("/", 1)[1], "nope"), content=body, headers=sign(secret, body)).status_code == 404
    assert client.get(f"{API}/documents/{d['id']}/todos").json()["items"][0]["state"] == "open"
    ok = client.post(hook, content=body, headers={**sign(secret, body), "X-OpenTodo-Delivery": "dlv-1"})
    assert ok.status_code == 200 and ok.json() == {"ok": True, "links": 1}
    got = client.get(f"{API}/documents/{d['id']}/todos").json()
    assert got["items"][0]["state"] == "done" and got["items"][0]["title"] == "Bezahlt!"
    assert {x["name"] for x in client.get(f"{API}/documents/{d['id']}").json()["tags"]} == {"done"}  # todo → done
    # the same delivery again (a replay within the window): nothing happens
    again = client.post(hook, content=body, headers={**sign(secret, body), "X-OpenTodo-Delivery": "dlv-1"})
    assert again.json() == {"ok": True, "duplicate": True}
    reopen = event("task.reopened")
    client.post(hook, content=reopen, headers=sign(secret, reopen))
    assert client.get(f"{API}/documents/{d['id']}/todos").json()["items"][0]["state"] == "open"
    gone = event("task.deleted", deleted_at=1760000000000)
    client.post(hook, content=gone, headers=sign(secret, gone))
    assert client.get(f"{API}/documents/{d['id']}/todos").json()["items"][0]["state"] == "deleted"
    ping = json.dumps({"version": 1, "id": "p", "event": "ping", "data": {}}).encode()
    assert client.post(hook, content=ping, headers=sign(secret, ping)).json() == {"ok": True, "links": 0}
    # OpenTodo's published test vector
    vec = (b'{"version":1,"id":"7d3c1f0e-0000-4000-8000-000000000001","event":"ping","time":1760060001000,"webhook_id":'
           b'"0b9a2e4c-0000-4000-8000-000000000002","source":"server","data":{},"changes":{}}')
    assert opentodo.sign("whsec_opentodo-test-vector-secret-do-not-use", "1760060001", vec) == \
        "v1=a049099332920d6f2b44a294b46fc5260f87dfc36294f77069b5ab0058589b98"
    assert opentodo.signature_ok("whsec_opentodo-test-vector-secret-do-not-use", "1760060001", vec,
                                 "v1=a049099332920d6f2b44a294b46fc5260f87dfc36294f77069b5ab0058589b98", now=1760060001 + 10)
    # rate limit
    todos._hits.clear()
    codes = [client.post(hook, content=b"{}", headers=sign("x", b"{}")).status_code for _ in range(todos.HOOK_PER_MINUTE + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {401}
    todos._hits.clear()


def test_webhook_without_secret_and_large_body(client, fake):
    fake.private_target = True
    c = connect(client)
    hook = c["hook_url"].replace("https://docs.example.test", "")
    assert client.post(hook, content=b"{}", headers=sign("anything", b"{}")).status_code == 404  # no secret yet: nothing to check with
    big = b"x" * (300 * 1024)
    assert client.post(hook, content=big, headers=sign("anything", big)).status_code == 413


# --- workflows, reminders' path, people and agents -----------------------------------------------------------------------

def test_workflow_action(client, fake):
    r = client.post(f"{API}/workflows", json={"name": "Rechnung als Aufgabe", "trigger": {"type": "tagged", "tag": "unpaid"},
                                              "actions": [{"type": "todo", "kind": "task", "days": 3}]})
    assert r.status_code == 200, r.text
    d = upload(client)
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["unpaid"]})
    assert client.get(f"{API}/documents/{d['id']}/todos").json() == {"connected": False, "encrypted": False, "stale": False, "items": []}
    notes = [e["detail"] for e in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"] if e["action"] == "workflow"]
    assert any("OpenTodo: not connected (skipped)" in json.dumps(n) for n in notes)
    connect(client)
    e = upload(client, "Zweite.txt", "Zweite Rechnung")
    client.post(f"{API}/documents/{e['id']}/tags", json={"add": ["unpaid"]})
    items = client.get(f"{API}/documents/{e['id']}/todos").json()["items"]
    assert len(items) == 1 and items[0]["kind"] == "task"
    assert fake.tasks[items[0]["remote_id"]]["due"] == {"date": (date.fromordinal(date.today().toordinal() + 3)).isoformat()}
    # the workflow does not make a second open task for the same document
    client.post(f"{API}/documents/{e['id']}/tags", json={"remove": ["unpaid"]})
    client.post(f"{API}/documents/{e['id']}/tags", json={"add": ["unpaid"]})
    assert len(client.get(f"{API}/documents/{e['id']}/todos").json()["items"]) == 1


def test_other_people_and_agents(client, people, fake):
    from app import commands, db
    from app.commands import CommandError, Context
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["bob"], "access": "write"})
    d = upload(client)
    client.post(f"{API}/documents/{d['id']}/move", json={"space_id": firm["id"]})
    connect(client)
    mine = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task", "title": "Meins"}).json()
    login(client, "bob")
    assert client.get(f"{API}/todo/connection").json()["connected"] is False  # my connection is mine
    assert client.get(f"{API}/documents/{d['id']}/todos").json()["items"] == []  # and so are my links
    assert client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task"}).json()["code"] == "todo_not_connected"
    assert client.get(f"{API}/todo/search", params={"q": "x"}).json()["code"] == "todo_not_connected"
    assert client.delete(f"{API}/documents/{d['id']}/todos/{mine['id']}").status_code == 404
    login(client, "carol")  # may not read the document at all
    assert client.get(f"{API}/documents/{d['id']}/todo-draft").status_code == 404
    # an agent acts with my rights: it may create and link, but not connect or disconnect
    with db.SessionLocal() as s:
        me_id = people["me"]
        ctx = Context(session=s, actor="agent for me", via="mcp", user_id=me_id, how="agent")
        out = commands.run(ctx, "todo.create", {"id": d["id"], "kind": "note", "title": "Vom Agenten"})
        assert out.kind == "note"  # type: ignore[attr-defined]
        for name, payload in (("todo.connect", {"base_url": BASE, "token": TOKEN}), ("todo.disconnect", {})):
            with pytest.raises(CommandError) as e:
                commands.run(Context(session=s, actor="agent for me", via="mcp", user_id=me_id, how="agent"), name, payload)
            assert e.value.code == "people_only"


def test_mcp_lists_the_tools(client, monkeypatch):
    from app import mcp_server
    from app.commands import REGISTRY
    names = {mcp_server.tool_name(c) for c in REGISTRY if c.startswith("todo.")}
    assert {"todo_create", "todo_draft", "todo_search", "todo_link", "todo_unlink", "todo_list_for_document", "todo_create_many"} <= names


# --- schema and backup -----------------------------------------------------------------------------------------------------

def test_migration_and_unique_link(client, fake):
    from sqlalchemy import inspect
    from sqlalchemy.exc import IntegrityError
    from app import db
    from app.todos import TodoLink
    assert 7 in db._versions(db.engine)
    names = {ix["name"] for ix in inspect(db.engine).get_indexes("todo_link")}
    assert {"uq_todo_link", "ix_todo_link_remote"} <= names
    connect(client)
    d = upload(client)
    x = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task"}).json()
    with db.SessionLocal() as s:
        row = s.get(TodoLink, x["id"])
        s.add(TodoLink(document_id=d["id"], user_id=row.user_id, kind="task", remote_id=row.remote_id, remote_url="x"))
        with pytest.raises(IntegrityError):
            s.commit()


def test_backup_round_trip_keeps_links_and_no_token_in_clear(client, fake, tmp_path):
    from app import backup_tables, db
    connect(client)
    d = upload(client)
    x = client.post(f"{API}/documents/{d['id']}/todos", json={"kind": "task", "title": "Sichern"}).json()
    with db.SessionLocal() as s:
        counts = backup_tables.dump(s, tmp_path / "set")
    assert counts["todo_connection"] == 1 and counts["todo_link"] == 1
    raw = (tmp_path / "set" / "todo_connection.json").read_text()
    assert TOKEN not in raw and "Erika Muster" in raw
    link = json.loads((tmp_path / "set" / "todo_link.json").read_text())
    assert x["remote_id"] in json.dumps(link["rows"])
    # the restore of every table (also these two) is checked by test_backup_complete
