"""Open points of the Paperless comparison (owner 2026-12-13: „und alles Offene dann auch noch umsetzen."): file versions
with author and their way through a backup, sending documents by mail by hand, and the workflow trigger "changed".
Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import base64
import email

import pytest

from conftest import pdf_with_text
from test_groups import login

API = "/api/v1"


def upload(client, name, data, ctype="text/plain"):
    r = client.post(f"{API}/documents/upload", files=[("files", (name, data, ctype))])
    assert r.status_code == 200, r.text
    return r.json()["added"][0]


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


# --- file versions --------------------------------------------------------------------------------------------------

def test_versions_carry_their_author_and_come_back_from_a_backup(client, people, tmp_path, monkeypatch):
    login(client, "anna")
    d = upload(client, "brief.txt", b"Brief Fassung eins")
    r = client.post(f"{API}/documents/{d['id']}/versions", files={"file": ("brief-2.txt", b"Brief Fassung zwei", "text/plain")})
    assert r.status_code == 200 and r.json()["version"] == 2
    doc = client.get(f"{API}/documents/{d['id']}").json()
    mains = sorted((f for f in doc["files"] if f["role"] == "main"), key=lambda f: f["version"])
    assert [(f["version"], f["filename"], f["created_by"]) for f in mains] == [(1, "brief.txt", "anna"), (2, "brief-2.txt", "anna")]
    assert all(f["created_at"] for f in mains) and doc["text"].startswith("Brief Fassung zwei")
    assert client.get(f"{API}/files/{mains[0]['id']}", params={"download": "true"}).content == b"Brief Fassung eins"
    # the same file again is refused, someone without write access cannot add one
    assert client.post(f"{API}/documents/{d['id']}/versions", files={"file": ("x.txt", b"Brief Fassung zwei", "text/plain")}).json()["code"] == "duplicate"
    login(client, "bob")
    assert client.post(f"{API}/documents/{d['id']}/versions", files={"file": ("y.txt", b"Fremd", "text/plain")}).status_code == 404
    # a backup set restored without the database copy (as on PostgreSQL) keeps the whole chain, bit for bit
    from app import backup, db, importer, models as m, storage
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "sets"))
    with db.SessionLocal() as s:
        root = backup.create(s)
    with db.SessionLocal() as s:
        s.delete(s.get(m.Document, d["id"]))
        s.commit()
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert res.new >= 1, res.errors
        back = s.get(m.Document, d["id"])
        chain = sorted((f for f in back.files if f.role == "main"), key=lambda f: f.version)
        assert [(f.version, f.filename, f.created_by) for f in chain] == [(1, "brief.txt", "anna"), (2, "brief-2.txt", "anna")]
        assert [storage.get(f.storage_key) for f in chain] == [b"Brief Fassung eins", b"Brief Fassung zwei"]
        assert back.text.startswith("Brief Fassung zwei")


# --- send by mail ---------------------------------------------------------------------------------------------------

class FakeSMTP:
    sent: list = []

    def __init__(self, host, port, timeout=None):
        self.host = host

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, user, pw):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append(email.message_from_bytes(msg.as_bytes()))


@pytest.fixture()
def smtp(monkeypatch):
    from app import sendmail
    FakeSMTP.sent = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.net")
    monkeypatch.setenv("DOCS_SMTP_FROM", "docs@example.net")
    monkeypatch.setattr(sendmail.smtplib, "SMTP", FakeSMTP)
    return FakeSMTP


def test_send_documents_by_mail(client, people, smtp, monkeypatch):
    from app import auth, db
    with db.SessionLocal() as s:
        s.get(auth.User, people["anna"]).email = "anna@example.org"
        s.commit()
    login(client, "anna")
    a = upload(client, "rechnung.pdf", pdf_with_text("Rechnung 4711 Musterfirma"), "application/pdf")
    b = upload(client, "vertrag.txt", b"Vertrag Seite eins")
    r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"], b["id"]], "to": ["steuer@example.net"], "message": "Hallo,\nanbei die Belege.",
                                                       "text": True})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["sent"] == 2 and out["attachments"] == 4 and out["to"] == ["steuer@example.net"]
    msg = smtp.sent[0]
    assert msg["To"] == "steuer@example.net" and msg["From"] == "docs@example.net" and msg["Subject"] == "rechnung (+1)"
    names = [p.get_filename() for p in msg.walk() if p.get_filename()]
    assert names == ["rechnung.pdf", "rechnung.txt", "vertrag.txt", "vertrag (2).txt"]
    original = next(p for p in msg.walk() if p.get_filename() == "rechnung.pdf").get_payload(decode=True)
    assert original == client.get(f"{API}/documents/{a['id']}/original").content  # bit for bit
    body = next(p for p in msg.walk() if p.get_content_type() == "text/plain" and not p.get_filename()).get_payload(decode=True).decode()
    assert "anbei die Belege" in body and "- rechnung" in body
    # the history names the recipient and the checksums, never the content or the message
    hist = client.get(f"{API}/audit", params={"document_id": a["id"]}).json()["items"]
    entry = next(h for h in hist if h["action"] == "send_mail")
    assert entry["detail"]["to"] == ["steuer@example.net"] and "Belege" not in str(entry) and "4711" not in str(entry)
    # wrong addresses, a document the person may not read, too large, too many, no mail server
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["kein-mail"]}).json()["code"] == "bad_address"
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net\nBcc: y@example.net"]}).json()["code"] == "bad_address"
    login(client, "bob")
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]}).status_code == 404
    login(client, "anna")
    monkeypatch.setenv("DOCS_SEND_MAIL_MAX_MB", "0.0001")
    r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]})
    assert r.status_code == 413 and r.json()["code"] == "mail_too_large" and r.json()["limit_bytes"] == 104
    monkeypatch.setenv("DOCS_SEND_MAIL_MAX_MB", "20")
    monkeypatch.setenv("DOCS_SEND_MAIL_PER_HOUR", "2")
    assert client.post(f"{API}/documents/send-mail", json={"ids": [b["id"]], "to": ["x@example.net"]}).status_code == 200
    r = client.post(f"{API}/documents/send-mail", json={"ids": [b["id"]], "to": ["x@example.net"]})
    assert r.status_code == 429 and r.json()["code"] == "rate_limited"
    monkeypatch.delenv("DOCS_SMTP_HOST")
    assert client.post(f"{API}/documents/send-mail", json={"ids": [b["id"]], "to": ["x@example.net"]}).json()["code"] == "no_smtp"
    assert len(smtp.sent) == 2


def test_an_agent_only_proposes_sending(client, people, smtp):
    """Sending outside is a proposal (CLAUDE.md): the agent's call stores it, the person sees address and documents and
    confirms; then it is sent with the person's rights."""
    from app import commands, db
    from app.commands import Context
    login(client, "anna")
    d = upload(client, "beleg.txt", b"Beleg 1")
    with db.SessionLocal() as s:
        out = commands.run(Context(s, "agent for anna", "mcp", people["anna"], "agent"), "document.send_mail",
                           {"ids": [d["id"]], "to": ["steuer@example.net"]})
        assert out.command == "document.send_mail" and out.document_id == d["id"]
    assert smtp.sent == []
    props = client.get(f"{API}/proposals").json()["items"]
    assert props[0]["payload"]["to"] == ["steuer@example.net"] and props[0]["document_title"] == "beleg"
    assert client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True}).status_code == 200
    assert len(smtp.sent) == 1 and smtp.sent[0]["To"] == "steuer@example.net"


def test_no_workflow_sends_documents(client):
    """Never automatic: a workflow has no action that sends a document out."""
    from app import workflows
    assert "send_mail" not in workflows.ACTIONS
    r = client.post(f"{API}/workflows", json={"name": "raus", "trigger": {"type": "added"}, "actions": [{"type": "send_mail", "to": "x@example.net"}]})
    assert r.status_code == 400


# --- workflow trigger "changed" -------------------------------------------------------------------------------------

def _wf(client, name, fields, actions, conditions=None):
    r = client.post(f"{API}/workflows", json={"name": name, "trigger": {"type": "changed", "fields": fields}, "conditions": conditions or [],
                                              "actions": actions})
    assert r.status_code == 200, r.text
    return r.json()


def _tags(client, doc_id):
    return sorted(t["name"] for t in client.get(f"{API}/documents/{doc_id}").json()["tags"])


def test_changed_fires_on_real_changes_of_chosen_values(client):
    d = upload(client, "brief.txt", b"Brief der Stadtwerke")
    _wf(client, "Typ geaendert", ["doc_type", "correspondent"], [{"type": "add_tags", "tags": ["pruefen"]}])
    _wf(client, "Feld", ["fields.vertrag"], [{"type": "set_field", "field": "note", "value": "Vertrag geändert"}])
    client.patch(f"{API}/documents/{d['id']}", json={"title": "Neuer Titel"})  # not watched
    assert "pruefen" not in _tags(client, d["id"])
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "invoice"})
    assert "pruefen" in _tags(client, d["id"])
    client.post(f"{API}/documents/{d['id']}/tags", json={"remove": ["pruefen"]})
    # saving the same values again is no change
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "invoice", "title": "Neuer Titel"})
    assert "pruefen" not in _tags(client, d["id"])
    client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Stadtwerke"})
    assert "pruefen" in _tags(client, d["id"])
    # an own field: only the named one
    client.patch(f"{API}/documents/{d['id']}", json={"fields": {"kunde": "42"}})
    assert client.get(f"{API}/documents/{d['id']}").json()["note"] in (None, "")
    client.patch(f"{API}/documents/{d['id']}", json={"fields": {"vertrag": "V-1"}})
    assert client.get(f"{API}/documents/{d['id']}").json()["note"] == "Vertrag geändert"
    # a new document is the trigger "added"'s business, not "changed"
    e = upload(client, "neu.txt", b"Ganz neu")
    assert "pruefen" not in _tags(client, e["id"])


def test_changed_has_loop_protection(client):
    d = upload(client, "brief.txt", b"Brief")
    # A reacts to tags and adds a tag (its own change must not start it again); B reacts to tags too and changes the
    # type; C reacts to the type and adds a tag – which would start A and B again without the protection
    a = _wf(client, "A", ["tag"], [{"type": "add_tags", "tags": ["a"]}, {"type": "log", "text": "A"}])
    _wf(client, "B", ["tag"], [{"type": "set_field", "field": "title", "value": "B war da"}])
    _wf(client, "C", ["title"], [{"type": "add_tags", "tags": ["c"]}])
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["start"]})
    assert _tags(client, d["id"]) == ["a", "c", "start"]
    hist = [h for h in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"] if h["action"] == "workflow"]
    assert sorted(h["detail"]["workflow"] for h in hist) == ["A", "B", "C"]  # each once
    # its own change alone never starts it: applied to existing documents, A adds its tag and stops there
    e = upload(client, "zwei.txt", b"Zwei")
    r = client.post(f"{API}/workflows/{a['id']}/apply", json={}).json()
    assert r["status"] == "done" and r["change"] >= 1
    assert "a" in _tags(client, e["id"])
    runs = [h for h in client.get(f"{API}/audit", params={"document_id": e["id"]}).json()["items"] if h["action"] == "workflow"]
    assert [h["detail"]["workflow"] for h in runs].count("A") == 1


def test_changed_in_a_batch_sends_no_messages_and_undo_takes_it_back(client, monkeypatch):
    from app import workflows
    sent = []
    monkeypatch.setattr(workflows, "notify", lambda *a, **k: sent.append(a) or "sent")
    d1, d2 = upload(client, "a.txt", b"Eins"), upload(client, "b.txt", b"Zwei")
    _wf(client, "Steuer", ["tag"], [{"type": "notify", "task_tag": "todo", "message": "Steuer"}],
        conditions=[{"field": "tag", "op": "has", "value": "Steuer"}])
    r = client.post(f"{API}/documents/batch", json={"ids": [d1["id"], d2["id"]], "actions": [{"type": "tag", "add": ["Steuer"]}]}).json()
    assert r["status"] == "done" and r["change"] == 2
    assert sent == [] and all("todo" in _tags(client, x["id"]) for x in (d1, d2))  # the task tag only
    client.post(f"{API}/batches/{r['id']}/undo", json={})
    assert all(_tags(client, x["id"]) == [] for x in (d1, d2))
    # one document by hand: the message goes out
    client.post(f"{API}/documents/{d1['id']}/tags", json={"add": ["Steuer"]})
    assert len(sent) == 1


def test_changed_needs_fields(client):
    r = client.post(f"{API}/workflows", json={"name": "x", "trigger": {"type": "changed"}, "actions": []})
    assert r.status_code == 400 and r.json()["code"] == "bad_trigger"
    r = client.post(f"{API}/workflows", json={"name": "x", "trigger": {"type": "changed", "fields": ["colour"]}, "actions": []})
    assert r.status_code == 400
