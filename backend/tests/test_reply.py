"""Replies to a letter: reading it (rules, a fake language model), the questions, the draft in the letter's language
with the own address, PDF and mail text, filing it linked to the letter with a reminder; rights (a second person must
not), agents only propose, and a model outside the own network only after a person's yes."""
import base64
import io
import json
from datetime import date, timedelta

from test_core import API, upload
from test_groups import login

LETTER_DE = """Stadtwerke Musterstadt GmbH · Hauptstraße 5 · 10115 Berlin

Kristian Krause
Lindenweg 3
12345 Musterstadt

Kundennummer: 4711-22
Rechnungsnummer: RE-2026-77
Aktenzeichen: AZ 4/26
Berlin, 03.12.2026

Mahnung

Sehr geehrter Herr Krause,
leider haben wir für die Rechnung RE-2026-77 noch keine Zahlung erhalten.
Bitte überweisen Sie den offenen Betrag von 88,20 EUR bis zum 15.01.2027 auf unser Konto.
Mit freundlichen Grüßen
Ihre Stadtwerke
"""

LETTER_EN = """Northwind Insurance Ltd · 12 High Street · London SW1A 1AA

Dear Mr Krause,
thank you for your claim. Please send us the repair invoice and your policy number within 14 days.
We would also like to arrange an appointment with our assessor.
Your reference: CL-99812
Yours sincerely
Northwind Insurance
"""

LETTER_JA = "株式会社サンプル 東京都千代田区1-2-3\n\nクラウゼ様\n\nお客様番号 77-123\n2026年12月1日\n\n書類を2027年1月10日までにご返送ください。よろしくお願いいたします。\n"


def _letter(client, text=LETTER_DE, name="mahnung.txt"):
    return upload(client, name, text.encode(), "text/plain")


def _own_space(client):
    return next(s for s in client.get(f"{API}/me").json()["spaces"] if s["access"] == "owner")["id"]


def _address(client, space_id, **kw):
    body = {"name": "Kristian Krause", "street": "Lindenweg 3", "postal_code": "12345", "city": "Musterstadt", "email": "k@example.org", **kw}
    r = client.post(f"{API}/spaces/{space_id}/letterhead", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_reply_without_a_model_reads_drafts_renders_and_files(client):
    from pypdf import PdfReader
    space = _own_space(client)
    assert client.get(f"{API}/spaces/{space}/letterhead").json()["stored"] is False
    head = _address(client, space)
    assert head["stored"] and head["may_edit"] and head["city"] == "Musterstadt"
    d = _letter(client)
    prep = client.post(f"{API}/documents/{d['id']}/reply/prepare", json={"ui_lang": "de"}).json()
    assert prep["ai"] == "off" and prep["language"] == "de" and not prep["own_address_missing"]
    assert prep["recipient"] == ["Stadtwerke Musterstadt GmbH", "Hauptstraße 5", "10115 Berlin"]  # never the own address
    assert prep["references"] == {"customer_number": "4711-22", "invoice_number": "RE-2026-77", "file_reference": "AZ 4/26"}
    assert prep["letter_date"] == "2026-12-03" and prep["deadline"] == "2027-01-15"
    assert "überweisen" in prep["request"] and prep["sender"][0] == "Kristian Krause"
    keys = [q["key"] for q in prep["questions"]]
    assert keys[0] == "stance" and "reason" in keys and "confirm_receipt" in keys
    body = {k: prep[k] for k in ("language", "recipient", "references", "letter_date", "request", "deadline")}
    dr = client.post(f"{API}/documents/{d['id']}/reply/draft", json={**body, "answers": {"stance": "object", "reason": "Die Rechnung ist bezahlt.",
                                                                                            "date": "2027-01-20", "confirm_receipt": True}}).json()
    assert dr["ai"] == "off" and dr["pdf_ok"] and dr["salutation"] == "Sehr geehrte Damen und Herren,"
    assert dr["subject"] == "Ihr Schreiben vom 03.12.2026" and "Kundennummer: 4711-22" in dr["references"]
    assert "widerspreche" in dr["body"] and "Begründung: Die Rechnung ist bezahlt." in dr["body"] and "20.01.2027" in dr["body"]
    assert dr["place_date"].startswith("Musterstadt, ") and dr["closing"] == "Mit freundlichen Grüßen" and dr["signature"] == "Kristian Krause"
    assert dr["mail_subject"].startswith("Ihr Schreiben vom 03.12.2026 – Kundennummer") and "Lindenweg 3" not in dr["mail_body"]
    draft = {k: dr[k] for k in ("language", "sender", "recipient", "place_date", "subject", "references", "salutation", "body", "closing", "signature")}
    draft["body"] += "\n\nIch habe am 01.12.2026 überwiesen."  # edited in the app
    out = client.post(f"{API}/documents/{d['id']}/reply/render", json={"draft": draft}).json()
    pdf = base64.b64decode(out["pdf_base64"])
    assert pdf.startswith(b"%PDF") and out["filename"].endswith(".pdf")
    text = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "widerspreche" in text and "01.12.2026" in text and "Stadtwerke Musterstadt GmbH" in text
    due = (date.today() + timedelta(days=30)).isoformat()
    r = client.post(f"{API}/documents/{d['id']}/reply", json={"draft": draft, "remind_on": due, "remind_message": "Frist Stadtwerke"})
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["status"] == "filed" and rep["title"].startswith("Reply: ") and rep["doc_type"] == "letter" and rep["source"] == "reply"
    assert {t["name"] for t in rep["tags"]} == {"reply"} and rep["files"][0]["content_type"] == "application/pdf"
    assert rep["fields"]["_reply_draft"]["body"].endswith("überwiesen.") and "widerspreche" in rep["text"]
    assert client.get(f"{API}/documents/{d['id']}/links").json()["items"] == [{"kind": "reply", "id": rep["id"], "title": rep["title"], "doc_date": date.today().isoformat()}]
    assert client.get(f"{API}/documents/{rep['id']}/links").json()["items"][0]["kind"] == "reply_to"
    rems = client.get(f"{API}/reminders", params={"document_id": rep["id"]}).json()["items"]
    assert len(rems) == 1 and rems[0]["day"] == due and rems[0]["message"] == "Frist Stadtwerke" and rems[0]["to"] == []
    assert client.get(f"{API}/documents", params={"q": "widerspreche"}).json()["total"] == 1
    # the letter itself is unchanged; an empty reply is refused
    assert client.get(f"{API}/documents/{d['id']}").json()["files"][0]["sha256"] == d["files"][0]["sha256"]
    assert client.post(f"{API}/documents/{d['id']}/reply", json={"draft": {**draft, "body": " "}}).json()["code"] == "reply_empty"


def test_languages_and_scripts(client):
    en = _letter(client, LETTER_EN, "claim.txt")
    prep = client.post(f"{API}/documents/{en['id']}/reply/prepare", json={}).json()
    assert prep["language"] == "en" and prep["recipient"][0] == "Northwind Insurance Ltd" and prep["references"]["file_reference"] == "CL-99812"
    assert prep["deadline"] == (date.today() + timedelta(days=14)).isoformat()  # "within 14 days" (no letter date)
    assert "date" in [q["key"] for q in prep["questions"]] and prep["own_address_missing"]
    dr = client.post(f"{API}/documents/{en['id']}/reply/draft", json={"language": "en", "recipient": prep["recipient"], "references": prep["references"],
                                                                       "answers": {"stance": "agree"}}).json()
    assert dr["salutation"] == "Dear Sir or Madam," and dr["closing"] == "Yours faithfully" and "I hereby confirm" in dr["body"]
    ja = _letter(client, LETTER_JA, "ja.txt")
    prep = client.post(f"{API}/documents/{ja['id']}/reply/prepare", json={}).json()
    assert prep["language"] == "ja" and prep["deadline"] == "2027-01-10" and prep["references"]["customer_number"] == "77-123"
    dr = client.post(f"{API}/documents/{ja['id']}/reply/draft", json={**{k: prep[k] for k in ("language", "recipient", "references", "letter_date")},
                                                                       "answers": {"stance": "ack"}}).json()
    assert dr["closing"] == "敬具" and not dr["pdf_ok"] and "2026年12月1日" in dr["body"]
    draft = {k: dr[k] for k in ("language", "sender", "recipient", "place_date", "subject", "references", "salutation", "body", "closing", "signature")}
    out = client.post(f"{API}/documents/{ja['id']}/reply/render", json={"draft": draft}).json()
    assert out["pdf_base64"] is None and out["filename"].endswith(".txt") and "敬具" in out["text"]
    rep = client.post(f"{API}/documents/{ja['id']}/reply", json={"draft": draft}).json()
    assert rep["files"][0]["content_type"].startswith("text/plain")
    for lang in ("fr", "es", "it", "zh"):
        r = client.post(f"{API}/documents/{en['id']}/reply/draft", json={"language": lang, "letter_date": "2026-12-03", "answers": {"stance": "object"}}).json()
        assert r["language"] == lang and r["body"] and r["closing"] and r["subject"] != "Your letter of 3 December 2026"


def _fake_model(calls):
    def chat(job, system, text, image_png=None, max_tokens=900, temperature=0.0, user_id=None):
        calls.append((job, system[:20], text))
        if "You read one letter" in system:
            return "```json\n" + json.dumps({"language": "de", "sender": ["Stadtwerke Musterstadt GmbH", "Postfach 1", "10115 Berlin"],
                                             "customer_number": "4711-22", "deadline": "2027-01-15", "request": "Zahlung von 88,20 EUR.",
                                             "questions": ["Haben Sie schon bezahlt?"]}) + "\n```"
        return "vielen Dank für Ihre Mahnung. Den Betrag habe ich am 01.12.2026 überwiesen."
    return chat


def test_reply_with_a_fake_model_and_the_external_confirmation(client, monkeypatch):
    from app import ai
    calls: list = []
    monkeypatch.setattr(ai, "chat", _fake_model(calls))
    _address(client, _own_space(client))
    d = _letter(client)
    # a model in the own network: used at once
    assert client.post(f"{API}/ai", json={"job": "reply", "protocol": "openai", "url": "http://llm:8080/v1", "model": "local"}).status_code == 200
    prep = client.post(f"{API}/documents/{d['id']}/reply/prepare", json={"ui_lang": "de"}).json()
    assert prep["ai"] == "used" and prep["recipient"][1] == "Postfach 1" and prep["request"] == "Zahlung von 88,20 EUR."
    assert [q["text"] for q in prep["questions"] if q["key"].startswith("ai_")] == ["Haben Sie schon bezahlt?"]
    assert calls[-1][0] == "reply" and "Lindenweg" in calls[-1][2]  # the letter, which names the addressee
    dr = client.post(f"{API}/documents/{d['id']}/reply/draft", json={"language": "de", "letter_date": "2026-12-03", "request": prep["request"],
                                                                      "answers": {"stance": "object", "ai_1": "ja, am 01.12."}}).json()
    assert dr["ai"] == "used" and dr["body"].startswith("vielen Dank für Ihre Mahnung") and "ai_1: ja, am 01.12." in calls[-1][2]
    assert "Lindenweg 3, 12345" not in calls[-1][2].split("The letter:")[0]  # the own address block never goes to the model
    # without a model: the template
    off = client.post(f"{API}/documents/{d['id']}/reply/draft", json={"language": "de", "use_ai": False, "answers": {"stance": "agree"}}).json()
    assert off["ai"] == "off" and "Einverständnis" in off["body"]
    # a model outside the own network, not confirmed in Settings › AI: not used at all
    n = len(calls)
    client.post(f"{API}/ai", json={"job": "reply", "protocol": "openai", "url": "https://api.example.com/v1", "model": "x", "api_key": "k"})
    prep = client.post(f"{API}/documents/{d['id']}/reply/prepare", json={"allow_external": True}).json()
    assert prep["ai"] == "not_confirmed" and len(calls) == n and prep["references"]["customer_number"] == "4711-22"
    # confirmed there: each letter still needs the person's yes in the dialog
    client.post(f"{API}/ai", json={"job": "reply", "protocol": "openai", "url": "https://api.example.com/v1", "model": "x", "external_ok": True})
    prep = client.post(f"{API}/documents/{d['id']}/reply/prepare", json={}).json()
    assert prep["ai"] == "confirm" and "api.example.com" in prep["ai_model"] and len(calls) == n
    dr = client.post(f"{API}/documents/{d['id']}/reply/draft", json={"language": "de", "answers": {"stance": "agree"}}).json()
    assert dr["ai"] == "confirm" and len(calls) == n and "Einverständnis" in dr["body"]
    assert client.post(f"{API}/documents/{d['id']}/reply/prepare", json={"allow_external": True}).json()["ai"] == "used" and len(calls) == n + 1
    # a failing model: the template remains and the reason is shown
    def broken(*a, **k):
        raise ai.AiError("down")
    monkeypatch.setattr(ai, "chat", broken)
    dr = client.post(f"{API}/documents/{d['id']}/reply/draft", json={"language": "de", "allow_external": True, "answers": {"stance": "agree"}}).json()
    assert dr["ai"] == "error" and dr["ai_note"] == "down" and "Einverständnis" in dr["body"]


def test_second_person_must_not_and_agents_only_propose(client, people, monkeypatch):
    from app import ai
    from app.commands import Context, run
    from app import db
    from test_security import _agent_token
    login(client, "me")
    d = _letter(client)
    me_space = _own_space(client)
    draft = {"language": "de", "recipient": ["Stadtwerke"], "subject": "Ihr Schreiben", "salutation": "Hallo,", "body": "Text", "closing": "Gruß"}
    login(client, "anna")  # cannot even see the letter
    for path, body in (("reply/prepare", {}), ("reply/draft", {}), ("reply/render", {"draft": draft}), ("reply", {"draft": draft})):
        assert client.post(f"{API}/documents/{d['id']}/{path}", json=body).status_code == 404
    assert client.get(f"{API}/documents/{d['id']}/links").status_code == 404
    assert client.get(f"{API}/spaces/{me_space}/letterhead").status_code == 404
    assert client.post(f"{API}/spaces/{me_space}/letterhead", json={"name": "Anna"}).status_code == 404
    login(client, "me")
    client.post(f"{API}/spaces/{me_space}/members", json={"user_id": people["anna"], "access": "read"})
    login(client, "anna")  # reads the letter, but may not write in its space: no reply
    assert client.get(f"{API}/documents/{d['id']}").status_code == 200
    for path, body in (("reply/prepare", {}), ("reply/draft", {}), ("reply/render", {"draft": draft}), ("reply", {"draft": draft})):
        assert client.post(f"{API}/documents/{d['id']}/{path}", json=body).status_code == 403
    assert client.post(f"{API}/spaces/{me_space}/letterhead", json={"name": "Anna"}).status_code == 403  # not her personal space
    login(client, "me")
    client.post(f"{API}/spaces/{me_space}/members", json={"user_id": people["anna"], "access": "write"})
    login(client, "anna")
    assert client.post(f"{API}/documents/{d['id']}/reply/prepare", json={}).status_code == 200
    assert client.post(f"{API}/spaces/{me_space}/letterhead", json={"name": "Anna"}).status_code == 403  # still only its owner
    # an agent of anna: prepares and drafts, but filing is a proposal; it never says yes to an outside model
    agent = _agent_token(people["anna"])
    assert client.post(f"{API}/documents/{d['id']}/reply/draft", json={"answers": {"stance": "agree"}}, headers=agent).status_code == 200
    assert client.post(f"{API}/documents/{d['id']}/reply/prepare", json={"allow_external": True}, headers=agent).json()["code"] == "people_only"
    p = client.post(f"{API}/documents/{d['id']}/reply", json={"draft": draft}, headers=agent)
    assert p.status_code == 202 and p.json()["status"] == "open" and p.json()["document_id"] == d["id"]
    assert client.get(f"{API}/documents/{d['id']}/links").json()["items"] == []
    with db.SessionLocal() as s:
        out = run(Context(s, "agent for anna", "mcp", people["anna"]), "space.letterhead_save", {"id": me_space, "name": "X"})
        assert out.status == "open"
    login(client, "anna")
    pid = next(x["id"] for x in client.get(f"{API}/proposals").json()["items"] if x["command"] == "reply.save")
    assert client.post(f"{API}/proposals/{pid}/decide", json={"accept": True}).json()["status"] == "done"
    assert client.get(f"{API}/documents/{d['id']}/links").json()["items"][0]["kind"] == "reply"
    monkeypatch.setattr(ai, "chat", lambda *a, **k: "never")
    assert client.get(f"{API}/ai").status_code == 200


def _channels(client, people, monkeypatch):
    """A webhook channel for each person; returns the list the fake sender writes the receivers into."""
    from app import notify
    got: list = []
    monkeypatch.setitem(notify.SENDERS, "webhook", lambda ch, note: got.append((ch.user_id, note)))
    for who in ("me", "anna", "bob", "carol"):
        login(client, who)
        assert client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": f"https://hook.example/{who}"}}).status_code == 200
    return got


def test_reminder_to_a_group_counts_membership_when_it_is_sent(client, people, monkeypatch):
    from datetime import datetime
    from app import db, reminders
    got = _channels(client, people, monkeypatch)
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    team = client.post(f"{API}/groups", json={"name": "Team"}).json()
    for who in ("bob", "carol"):
        client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people[who], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": team["id"], "access": "read"})
    doc = _letter(client)
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    targets = client.get(f"{API}/reminders/targets").json()
    assert {g["name"] for g in targets["groups"]} == {"Team"} and "Firma" in {s["name"] for s in targets["spaces"]}
    assert targets["people"][0]["id"] == people["me"]
    today = date.today().isoformat()
    # group plus one of its members: bob is told once; anna cannot read the document, so she cannot be addressed
    r = client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": today, "hour": 0, "message": "Bitte ansehen",
                                              "to": [{"type": "group", "id": team["id"]}, {"type": "person", "id": people["bob"]}]})
    assert r.status_code == 200, r.text
    assert r.json()["to_labels"] == ["Team", "Bob Meier"]
    bad = client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": today, "to": [{"type": "person", "id": people["anna"]}]})
    assert bad.status_code == 400 and bad.json()["code"] == "remind_cannot_read"
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": today, "to": [{"type": "robot"}]}).json()["code"] == "bad_target"
    # carol leaves the group before the reminder fires
    client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people["carol"], "member": False})
    with db.SessionLocal() as s:
        assert reminders.due(s, datetime.combine(date.today(), datetime.min.time())) == 1
        assert reminders.due(s) == 0  # sent once
    assert [u for u, _ in got] == [people["bob"]]
    assert got[0][1].subject == "Reminder" and "Bitte ansehen" in got[0][1].lines and got[0][1].url.endswith(doc["id"])
    sent = client.get(f"{API}/reminders", params={"document_id": doc["id"]}).json()["items"][0]
    assert sent["sent_at"] and sent["told"] == 1


def test_reminder_to_a_space_default_and_rights(client, people, monkeypatch):
    from datetime import datetime
    from app import db, reminders
    got = _channels(client, people, monkeypatch)
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["bob"], "access": "read"})
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["carol"], "access": "write"})
    doc = _letter(client)
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    space_write = {"type": "space", "id": firm["id"], "who": "write"}
    for to in ([], [space_write], [{**space_write, "who": "read"}]):
        assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow, "to": to}).status_code == 200
    with db.SessionLocal() as s:
        assert reminders.due(s) == 0  # not yet
        assert reminders.due(s, datetime.combine(date.today() + timedelta(days=1), datetime.min.time()).replace(hour=9)) == 3
    told = sorted(u for u, _ in got)
    # default: only the person who set it; writers: me and carol; everyone who reads: me, bob, carol
    assert told == sorted([people["me"]] * 3 + [people["carol"]] * 2 + [people["bob"]])
    # bob reads the space: he may remind himself, but not others; nor a group he is not in
    login(client, "bob")
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow}).status_code == 200
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow, "to": [space_write]}).status_code == 403
    login(client, "me")
    g = client.post(f"{API}/groups", json={"name": "Nur Admin"}).json()
    login(client, "carol")
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow, "to": [{"type": "group", "id": g["id"]}]}).json()["code"] == "remind_group"
    mine = client.get(f"{API}/reminders", params={"document_id": doc["id"], "open": True}).json()["items"]
    assert len(mine) == 1 and mine[0]["created_by_name"] == "Bob Meier"
    assert client.delete(f"{API}/reminders/{mine[0]['id']}").status_code == 200  # carol writes in the space
    # anna, without access, sees and changes nothing
    login(client, "anna")
    assert client.get(f"{API}/reminders", params={"document_id": doc["id"]}).json()["items"] == []
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow}).status_code == 404
    rid = None
    login(client, "me")
    rid = client.get(f"{API}/reminders", params={"document_id": doc["id"]}).json()["items"][0]["id"]
    login(client, "anna")
    assert client.delete(f"{API}/reminders/{rid}").status_code == 404
    # an agent only proposes reminders
    from test_security import _agent_token
    login(client, "carol")
    p = client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": tomorrow}, headers=_agent_token(people["carol"]))
    assert p.status_code == 202 and p.json()["space_id"] == firm["id"]


def test_workflow_and_contract_reminders_with_to(client, people, monkeypatch):
    from datetime import datetime
    from app import db, workflows, contracts
    got = _channels(client, people, monkeypatch)
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    team = client.post(f"{API}/groups", json={"name": "Team"}).json()
    client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people["bob"], "member": True})
    client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people["anna"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": team["id"], "access": "read"})
    # a new workflow without "to" reminds its creator; one addressed to the group reaches its members who may read
    base = {"enabled": True, "trigger": {"type": "date", "field": "due_date", "days": 3, "hour": 0}, "conditions": [], "space_id": firm["id"]}
    w1 = client.post(f"{API}/workflows", json={**base, "name": "Selbst", "actions": [{"type": "notify", "task_tag": ""}]}).json()
    assert w1["created_by"] == people["me"]
    w2 = client.post(f"{API}/workflows", json={**base, "name": "Team", "actions": [{"type": "notify", "task_tag": "", "to": [{"type": "group", "id": team["id"]}]}]})
    assert w2.status_code == 200, w2.text
    bad = client.post(f"{API}/workflows", json={**base, "name": "X", "actions": [{"type": "notify", "to": [{"type": "person", "id": people["carol"]}]}]})
    assert bad.json()["code"] == "remind_cannot_read"
    doc = _letter(client)
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    client.patch(f"{API}/documents/{doc['id']}", json={"due_date": (date.today() + timedelta(days=1)).isoformat()})
    client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people["anna"], "member": False})  # anna leaves first
    with db.SessionLocal() as s:
        workflows.daily(s, datetime.combine(date.today(), datetime.min.time()).replace(hour=1))
    assert sorted(u for u, _ in got) == sorted([people["me"], people["bob"]])
    # contracts: deadline reminders to the group instead of the writers
    got.clear()
    c = client.post(f"{API}/contracts", json={"name": "Wartung", "space_id": firm["id"], "notice_until": (date.today() + timedelta(days=10)).isoformat(),
                                              "remind_to": [{"type": "group", "id": team["id"]}]}).json()
    assert c["remind_to"] == [{"type": "group", "id": team["id"]}]
    with db.SessionLocal() as s:
        assert contracts.daily(s) == 1
    assert [u for u, _ in got] == [people["bob"]]


def test_reminders_reach_each_person_in_their_own_language(client, people, monkeypatch):
    """Subject and text in the recipient's app language; without one the installation's (DOCS_LANGUAGE)."""
    from datetime import datetime
    from app import db, reminders, workflows, contracts
    got = _channels(client, people, monkeypatch)
    monkeypatch.setenv("DOCS_LANGUAGE", "it")
    for who, lang in (("bob", "de"), ("carol", "fr")):
        login(client, who)
        assert client.post(f"{API}/account/language", json={"lang": lang}).json()["lang"] == lang
        assert client.get(f"{API}/me").json()["lang"] == lang
    assert client.post(f"{API}/account/language", json={"lang": "xx"}).json()["code"] == "bad_lang"
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    for who in ("bob", "carol", "anna"):
        client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people[who], "access": "write"})
    doc = _letter(client)
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    client.patch(f"{API}/documents/{doc['id']}", json={"due_date": "2027-01-15", "amount": 88.2})
    everyone = [{"type": "space", "id": firm["id"], "who": "write"}]
    client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": date.today().isoformat(), "hour": 0, "to": everyone})
    with db.SessionLocal() as s:
        assert reminders.due(s, datetime.combine(date.today(), datetime.min.time())) == 1
    by = {u: n for u, n in got}
    assert by[people["bob"]].subject == "Erinnerung" and "fällig 15.01.2027" in by[people["bob"]].lines
    assert by[people["carol"]].subject == "Rappel" and "échéance 15 janvier 2027" in by[people["carol"]].lines
    assert by[people["anna"]].subject == "Promemoria" and by[people["me"]].subject == "Promemoria"  # never chose: installation language
    # the shipped workflow: its name and message in each language, amounts in its format
    got.clear()
    wf = next(w for w in client.get(f"{API}/workflows").json()["items"] if w["name"] == "Erinnern vor Fälligkeit")
    client.post(f"{API}/documents/{doc['id']}/tags", json={"add": ["unpaid"]})
    client.patch(f"{API}/documents/{doc['id']}", json={"due_date": (date.today() + timedelta(days=1)).isoformat()})
    assert wf["created_by"] is None
    with db.SessionLocal() as s:
        workflows.daily(s, datetime.combine(date.today(), datetime.min.time()).replace(hour=9))
    by = {u: n for u, n in got}
    assert by[people["carol"]].subject == "Rappeler avant l’échéance" and by[people["carol"]].lines[0] == "Cette facture arrive bientôt à échéance ou est en retard."
    assert by[people["bob"]].subject == "Erinnern vor Fälligkeit" and any("88,20 EUR" in x for x in by[people["bob"]].lines)
    assert by[people["anna"]].subject == "Ricorda prima della scadenza"
    # contract deadlines too
    got.clear()
    client.post(f"{API}/contracts", json={"name": "Wartung", "space_id": firm["id"], "notice_until": (date.today() + timedelta(days=10)).isoformat()})
    with db.SessionLocal() as s:
        assert contracts.daily(s) == 1
    by = {u: n for u, n in got}
    assert by[people["bob"]].subject == "Vertrag: Kündigungsfrist" and by[people["carol"]].subject.startswith("Contrat : ")
