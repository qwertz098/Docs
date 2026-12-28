"""AI at the document (Paperless-AI comparison items 2, 3, 4 and 6, 2026-12-28): questions about one document or a
selection with follow-ups, the AI proposing custom field values, deadlines beyond the due date (rules, the model on
request, reminders, the calendar feed, the backfill) and the hints to the AI per space or type. A fake model stands in
for every backend (ai.chat); the rights are the asking person's."""
import json
from datetime import date, timedelta

import pytest

from test_core import API, upload
from test_groups import login

LETTER = """Stadtwerke Musterstadt GmbH
Musterstadt, den 3. März 2027
Ihr Stromvertrag, Zählernummer 12345678
Der Vertrag ist gültig bis 31.12.2030. Kündigungsfrist: bis zum 30.09.2030 schriftlich.
Termin zur Zählerablesung am 15.04.2030 um 10:30 Uhr.
Gesamtbetrag 88,20 EUR, zahlbar bis 20.03.2030.
"""


def _model(client, calls: list, answers: dict | None = None, job: str = "chat"):
    """A model in the own network for `job`, answered by a fake that records (job, system, text)."""
    assert client.post(f"{API}/ai", json={"job": job, "protocol": "openai", "url": "http://llm:8080/v1", "model": "local"}).status_code == 200
    answers = answers or {}

    def chat(job, system, text, image_png=None, max_tokens=900, temperature=0.0, user_id=None):
        calls.append({"job": job, "system": system, "text": text, "user_id": user_id})
        if "fill the custom fields" in system:
            return "```json\n" + json.dumps(answers.get("fields", {})) + "\n```"
        if "list its deadlines" in system:
            return json.dumps({"deadlines": answers.get("deadlines", [])})
        if "numbered passages" in system:
            return answers.get("ask", "Der Vertrag endet am 31.12.2030 [1].")
        return json.dumps({"title": "Stromvertrag"})
    return chat


@pytest.fixture()
def fake(client, monkeypatch):
    import app.ai as ai
    calls: list = []
    state: dict = {}

    def setup(answers: dict | None = None, job: str = "chat"):
        state["chat"] = _model(client, calls, answers, job)
        monkeypatch.setattr(ai, "chat", state["chat"])
        return calls
    return setup


def _text_doc(client, name: str, text: str) -> dict:
    return client.get(f"{API}/documents/{upload(client, name, text.encode(), 'text/plain')['id']}").json()


# --- (2) questions about documents -----------------------------------------------------------------------------------

def test_ask_documents_with_follow_up_questions(client, fake):
    a = _text_doc(client, "vertrag.txt", LETTER)
    b = _text_doc(client, "kfz.txt", "Kfz-Versicherung Beispiel AG\nPolice 4711\nBeitrag 312,00 EUR jährlich\n")
    off = client.post(f"{API}/documents/ask", json={"ids": [a["id"]], "question": "Wann endet der Vertrag?"}).json()
    assert off["answer"] is None and off["model"] is False and off["sources"][0]["id"] == a["id"]  # no model: passages only
    calls = fake({"ask": "Am 31.12.2030 [1]."}, job="ask")
    out = client.post(f"{API}/documents/ask", json={"ids": [a["id"], b["id"]], "question": "Wann endet der Vertrag?"}).json()
    assert out["answer"] == "Am 31.12.2030 [1]." and out["model"] is True and not out["cut"]
    assert {x["id"] for x in out["sources"]} == {a["id"], b["id"]} and [x["n"] for x in out["sources"]] == [1, 2]
    asked = calls[-1]
    assert asked["job"] == "ask" and "[1] " in asked["text"] and "Police 4711" in asked["text"] and "Conversation so far" not in asked["text"]
    # a follow-up: the conversation so far goes along, the passages stay the source
    hist = [{"role": "user", "text": "Wann endet der Vertrag?"}, {"role": "assistant", "text": out["answer"]}]
    client.post(f"{API}/documents/ask", json={"ids": [a["id"]], "question": "Und bis wann kündigen?", "history": hist})
    assert "Conversation so far:\nQuestion: Wann endet der Vertrag?\nAnswer: Am 31.12.2030 [1]." in calls[-1]["text"]
    assert "Question: Und bis wann kündigen?" in calls[-1]["text"]
    # too long for the model: the passages that fit the question, and the answer says so
    long = "\n\n".join(f"Abschnitt {i}. " + "Allgemeine Bedingungen ohne Bezug. " * 40 for i in range(60)) + "\n\nDie Selbstbeteiligung beträgt 150 Euro."
    c = _text_doc(client, "bedingungen.txt", long)
    out = client.post(f"{API}/documents/ask", json={"ids": [c["id"]], "question": "Wie hoch ist die Selbstbeteiligung?"}).json()
    assert out["cut"] is True and "Selbstbeteiligung beträgt 150" in calls[-1]["text"] and len(calls[-1]["text"]) < 30_000
    # limits and errors
    assert client.post(f"{API}/documents/ask", json={"ids": [], "question": "x"}).status_code == 422
    assert client.post(f"{API}/documents/ask", json={"ids": ["nope"], "question": "x"}).status_code == 404
    assert client.post(f"{API}/documents/ask", json={"ids": [a["id"]] * 21, "question": "x"}).status_code == 422


def test_ask_documents_only_what_the_person_may_read_and_external_needs_confirmation(client, people, fake):
    login(client, "me")
    calls = fake(job="ask")
    login(client, "anna")
    mine = _text_doc(client, "anna.txt", "Annas Mietvertrag, Miete 900 EUR")
    login(client, "bob")
    assert client.post(f"{API}/documents/ask", json={"ids": [mine["id"]], "question": "Miete?"}).status_code == 404
    assert not calls
    login(client, "me")
    # a service outside the own network, not confirmed in Administration › AI: no model at all
    client.post(f"{API}/ai", json={"job": "ask", "protocol": "openai", "url": "https://api.example.com/v1", "model": "x", "api_key": "k"})
    login(client, "anna")
    out = client.post(f"{API}/documents/ask", json={"ids": [mine["id"]], "question": "Miete?"}).json()
    assert out["model"] is False and out["answer"] is None and not calls


def test_ask_documents_is_an_mcp_tool_with_the_persons_rights(client, fake):
    from app import db, mcp_server
    from app.commands import Context, REGISTRY, run
    assert "document_ask" in {mcp_server.tool_name(n) for n in REGISTRY}
    a = _text_doc(client, "vertrag.txt", LETTER)
    calls = fake(job="ask")
    me = client.get(f"{API}/me").json()["id"]
    with db.SessionLocal() as session:
        out = run(Context(session, "agent", "mcp", user_id=me, how="agent"), "document.ask", {"ids": [a["id"]], "question": "Ende?"})
    assert out.model and calls[-1]["user_id"] == me


# --- (3) the AI proposes custom field values ------------------------------------------------------------------------

def _fields(client) -> dict:
    meter = client.post(f"{API}/fields", json={"name": "Zählernummer", "type": "text", "ai_suggest": True, "ai_hint": "8 digits"}).json()
    kind = client.post(f"{API}/fields", json={"name": "Sparte", "type": "select", "options": ["Strom", "Gas"], "ai_suggest": True}).json()
    end = client.post(f"{API}/fields", json={"name": "Vertragsende", "type": "date", "ai_suggest": True}).json()
    fee = client.post(f"{API}/fields", json={"name": "Abschlag", "type": "money", "currency": "EUR", "ai_suggest": True}).json()
    note = client.post(f"{API}/fields", json={"name": "Notiz", "type": "text"}).json()
    assert meter["ai_suggest"] and meter["ai_hint"] == "8 digits" and not note["ai_suggest"]
    return {"meter": meter, "kind": kind, "end": end, "fee": fee, "note": note}


def test_ai_proposes_custom_fields_checked_by_type_never_written(client, fake):
    f = _fields(client)
    calls = fake({"fields": {"Zählernummer": "12345678", "Sparte": "Wasser", "Vertragsende": "2030-12-31", "Abschlag": 88.2,
                             "Notiz": "nicht gefragt", "Unbekannt": "x"}})
    d = _text_doc(client, "vertrag.txt", LETTER)
    asked = next(c for c in calls if "fill the custom fields" in c["system"])
    assert "Zählernummer (text): 8 digits" in asked["system"] and "options: Strom | Gas" in asked["system"] and "Notiz" not in asked["system"]
    sug = d["suggestions"]["_custom"]
    assert sug[f["meter"]["id"]] == {"value": "12345678", "name": "Zählernummer", "type": "text", "source": "llm", "check": "found"}
    assert sug[f["end"]["id"]]["value"] == "2030-12-31" and sug[f["end"]["id"]]["check"] == "found"
    assert sug[f["fee"]["id"]]["value"] == {"amount": 88.2, "currency": "EUR"} and sug[f["fee"]["id"]]["check"] == "found"
    assert f["kind"]["id"] not in sug and f["note"]["id"] not in sug  # no such option; not switched on
    assert all(c["value"] is None for c in d["custom_fields"])  # nothing written
    # applying all suggestions leaves the fields alone; naming one takes it
    d = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []}).json()
    assert all(c["value"] is None for c in d["custom_fields"])
    d = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": [f"cf:{f['meter']['id']}"]}).json()
    assert {c["name"]: c["value"] for c in d["custom_fields"]}["Zählernummer"] == "12345678"
    assert f["meter"]["id"] not in d["suggestions"]["_custom"] and f["end"]["id"] in d["suggestions"]["_custom"]
    # a person's value is never replaced, nor asked about again
    d = client.post(f"{API}/documents/{d['id']}/fields", json={"values": {"Vertragsende": "2031-01-31"}}).json()
    assert f["end"]["id"] not in d["suggestions"]["_custom"]
    d = client.post(f"{API}/documents/{d['id']}/suggest-fields").json()
    asked = calls[-1]["system"]
    assert "Zählernummer" not in asked.split("Fields:")[1] and "Vertragsende" not in asked.split("Fields:")[1]
    assert {c["name"]: c["value"] for c in d["custom_fields"]}["Vertragsende"] == "2031-01-31"
    # a taken-over value can no longer be overwritten by an old proposal
    from app import db, models as m
    with db.SessionLocal() as s:
        row = s.get(m.Document, d["id"])
        row.suggestions = {**row.suggestions, "_custom": {f["end"]["id"]: {"value": "2029-01-01", "source": "llm", "check": "check"}}}
        s.commit()
    d = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": [f"cf:{f['end']['id']}"]}).json()
    assert {c["name"]: c["value"] for c in d["custom_fields"]}["Vertragsende"] == "2031-01-31"


def test_suggest_fields_button_and_batch_need_a_model_and_switched_on_fields(client, fake, monkeypatch):
    d = _text_doc(client, "vertrag.txt", LETTER)
    r = client.post(f"{API}/documents/{d['id']}/suggest-fields")
    assert r.status_code == 409 and r.json()["code"] == "no_ai_fields"
    f = _fields(client)
    r = client.post(f"{API}/documents/{d['id']}/suggest-fields")
    assert r.status_code == 409 and r.json()["code"] == "ai_off"
    assert client.get(f"{API}/me").json()["suggest_ready"] is False
    fake({"fields": {"Zählernummer": "12345678"}})
    assert client.get(f"{API}/me").json()["suggest_ready"] is True
    e = _text_doc(client, "zweiter.txt", "Stadtwerke Musterstadt\nZählernummer 87654321\nStrom")
    from app import db, models as m
    with db.SessionLocal() as s:  # as if read before the fields allowed it
        for i in (d["id"], e["id"]):
            row = s.get(m.Document, i)
            row.suggestions = {k: v for k, v in row.suggestions.items() if k != "_custom"}
        s.commit()
    out = client.post(f"{API}/documents/batch", json={"ids": [d["id"], e["id"]], "actions": [{"type": "suggest_fields"}]}).json()
    assert out["status"] == "done" and out["change"] == 2, out
    assert out["not_undoable"] == ["suggest_fields"]
    got = client.get(f"{API}/documents/{e['id']}").json()["suggestions"]["_custom"][f["meter"]["id"]]
    assert got["value"] == "12345678" and got["check"] == "check"  # the fake's value is not in this text


@pytest.mark.learning
def test_field_proposals_learn_from_the_values_people_set_in_the_space_only(client, people, fake):
    """Learning (marker `learning`): values people set on other documents of the space are the examples of the next
    prompt (the same correspondent first); nothing of another space is shown."""
    own = {who: next(sp["id"] for sp in login(client, who)["spaces"] if sp["access"] == "owner") for who in ("anna", "bob")}
    login(client, "me")
    calls = fake({"fields": {"Zählernummer": "12345678"}})
    meter = {who: client.post(f"{API}/fields", json={"name": "Zählernummer", "type": "text", "ai_suggest": True, "space_id": sp}).json()
             for who, sp in own.items()}
    login(client, "anna")
    d = _text_doc(client, "a.txt", LETTER)
    d = client.post(f"{API}/documents/{d['id']}/fields", json={"values": {meter["anna"]["id"]: "ZN-12345678"}}).json()  # corrected
    _text_doc(client, "b.txt", LETTER.replace("12345678", "11112222"))
    assert 'examples: "ZN-12345678"' in calls[-1]["system"]
    login(client, "bob")
    _text_doc(client, "c.txt", LETTER)
    assert "ZN-12345678" not in calls[-1]["system"] and "– examples:" not in calls[-1]["system"]


# --- (4) deadlines ----------------------------------------------------------------------------------------------------

def test_deadlines_rules_reminder_calendar_and_dismiss(client, fake):
    d = _text_doc(client, "vertrag.txt", LETTER)
    kinds = {(x["kind"], x["day"], x["time"], x["check"]) for x in d["deadlines"]}
    assert ("notice", "2030-09-30", None, "found") in kinds and ("expiry", "2030-12-31", None, "found") in kinds
    assert ("appointment", "2030-04-15", "10:30", "found") in kinds
    assert not any(x["day"] == "2030-03-20" for x in d["deadlines"])  # the due date stays the due date
    notice = next(x for x in d["deadlines"] if x["kind"] == "notice")
    assert notice["remind_on"] == "2030-09-16" and notice["source"] == "rules" and "Kündigungsfrist" in notice["text"]
    me = client.get(f"{API}/me").json()["id"]
    acc = client.post(f"{API}/deadlines/{notice['id']}/accept", json={"id": notice["id"], "to": [{"type": "person", "id": me}]}).json()
    assert acc["status"] == "accepted" and acc["reminder_id"]
    rem = client.get(f"{API}/reminders", params={"document_id": d["id"]}).json()["items"]
    assert len(rem) == 1 and rem[0]["day"] == "2030-09-16" and rem[0]["to"] == [{"type": "person", "id": me}]
    assert rem[0]["message"].startswith("Notice deadline") or rem[0]["message"].startswith("Kündigungsfrist")
    # accepting twice makes no second reminder
    client.post(f"{API}/deadlines/{notice['id']}/accept", json={"id": notice["id"]})
    assert len(client.get(f"{API}/reminders", params={"document_id": d["id"]}).json()["items"]) == 1
    # the calendar feed holds the accepted one (all day) and not the open ones
    feed = client.get(f"{API}/notify/channels").json()["calendar_url"].split("/calendar/", 1)[1]
    ics = client.get("/calendar/" + feed).text
    assert f"UID:{notice['id']}@docs-deadline" in ics and "DTSTART;VALUE=DATE:20300930" in ics and "TRIGGER:-P14D" in ics
    appt = next(x for x in d["deadlines"] if x["kind"] == "appointment")
    assert f"UID:{appt['id']}@docs-deadline" not in ics
    client.post(f"{API}/deadlines/{appt['id']}/accept", json={"id": appt["id"]})
    assert "DTSTART:20300415T103000" in client.get("/calendar/" + feed).text
    # dismissed: not proposed again when the text is read again; accepted ones stay accepted
    expiry = next(x for x in d["deadlines"] if x["kind"] == "expiry")
    assert client.post(f"{API}/deadlines/{expiry['id']}/dismiss").status_code == 200
    d = client.post(f"{API}/documents/{d['id']}/suggest").json()
    assert {x["kind"]: x["status"] for x in d["deadlines"]} == {"notice": "accepted", "appointment": "accepted"}
    assert client.get(f"{API}/deadlines", params={"status": "dismissed"}).json()["items"][0]["id"] == expiry["id"]
    # dismissing an accepted one removes its reminder (not sent yet)
    client.post(f"{API}/deadlines/{notice['id']}/dismiss")
    assert all(r["id"] != acc["reminder_id"] for r in client.get(f"{API}/reminders", params={"document_id": d["id"]}).json()["items"])


def test_deadline_relative_periods_ai_extra_and_agents(client, fake):
    letter = (date.today() - timedelta(days=2)).strftime("%d.%m.%Y")
    d = _text_doc(client, "bescheid.txt", f"Finanzamt Musterstadt\nMusterstadt, den {letter}\nBescheid über Einkommensteuer\n"
                                          "Gegen diesen Bescheid kann innerhalb eines Monats nach Bekanntgabe Einspruch eingelegt werden.\n")
    obj = [x for x in d["deadlines"] if x["kind"] == "objection"]
    assert len(obj) == 1 and obj[0]["check"] == "check"
    r = client.post(f"{API}/documents/{d['id']}/deadlines/scan", json={"id": d["id"], "use_ai": True})
    assert r.status_code == 409 and r.json()["code"] == "ai_off"
    calls = fake({"deadlines": [{"kind": "appointment", "date": "2031-02-03", "time": "9:15", "text": "Vorsprache am 03.02.2031"},
                                {"kind": "expiry", "date": "not a date"}, {"kind": "weird", "date": "2031-05-05", "text": "x"},
                                {"kind": "expiry", "date": "2001-01-01"}]})
    out = client.post(f"{API}/documents/{d['id']}/deadlines/scan", json={"id": d["id"], "use_ai": True}).json()["items"]
    llm = [x for x in out if x["source"] == "llm"]
    assert {(x["kind"], x["day"], x["time"]) for x in llm} == {("appointment", "2031-02-03", "09:15"), ("other", "2031-05-05", None)}
    assert all(x["check"] == "check" for x in llm)  # not written in the text
    assert "list its deadlines" in calls[-1]["system"]
    # an agent's accept is a proposal; the reminder comes when a person confirms it
    from app import db
    from app.commands import Context, run
    me = client.get(f"{API}/me").json()["id"]
    with db.SessionLocal() as session:
        prop = run(Context(session, "agent", "mcp", user_id=me, how="agent"), "deadline.accept", {"id": obj[0]["id"]})
        assert prop.status == "open" and prop.document_id == d["id"]
        with pytest.raises(Exception):
            run(Context(session, "agent", "mcp", user_id=me, how="agent"), "deadline.dismiss", {"id": "nope"})
    assert client.get(f"{API}/reminders", params={"document_id": d["id"]}).json()["items"] == []


def test_deadline_backfill_for_existing_documents(client, fake):
    d = _text_doc(client, "vertrag.txt", LETTER)
    from app import db
    from app.deadlines import Deadline
    from sqlalchemy import delete
    with db.SessionLocal() as s:  # a document from before deadlines were recognised
        s.execute(delete(Deadline))
        s.commit()
    assert client.get(f"{API}/deadlines").json()["items"] == []
    assert client.get(f"{API}/deadlines/backfill").json()["status"] == "idle"
    out = client.post(f"{API}/deadlines/backfill", json={}).json()
    assert out["status"] == "done" and out["total"] == 1 and out["done"] == 1 and out["found"] >= 3 and not out["use_ai"]
    assert {x["kind"] for x in client.get(f"{API}/deadlines", params={"document_id": d["id"]}).json()["items"]} >= {"notice", "expiry", "appointment"}
    r = client.post(f"{API}/deadlines/backfill", json={"use_ai": True})
    assert r.status_code == 409 and r.json()["code"] == "ai_off"
    calls = fake({"deadlines": [{"kind": "other", "date": "2032-01-01", "text": "x"}]})
    out = client.post(f"{API}/deadlines/backfill", json={"use_ai": True}).json()
    assert out["use_ai"] and out["status"] == "done" and any("list its deadlines" in c["system"] for c in calls)
    assert client.get(f"{API}/deadlines/backfill").json()["status"] == "done"


def test_deadline_migration_step_and_unique_key(client):
    from sqlalchemy import inspect
    from app import db
    assert 8 in {v for v, _, _ in db.MIGRATIONS} and db.schema_version() >= 8
    names = {ix["name"] for ix in inspect(db.engine).get_indexes("deadline")}
    assert "uq_deadline_key" in names


def test_dates_deadlines_rules_in_several_languages():
    from app.dates import deadlines
    today = date(2027, 3, 4)
    en = deadlines("ACME Insurance Ltd\n12 March 2027\nYour policy is valid until 31 December 2028. Notice period: cancel by 30 September 2028.\n"
                   "Your appointment on 15 April 2027 at 2:30 pm with Dr. Example.\nPassport\nExpiry date\n12.06.2031\n", today=today)
    got = {(x["kind"], x["day"].isoformat(), x["time"]) for x in en}
    assert got == {("expiry", "2028-12-31", None), ("notice", "2028-09-30", None), ("appointment", "2027-04-15", "14:30"),
                   ("expiry", "2031-06-12", None)}
    assert next(x for x in en if x["day"] == date(2031, 6, 12))["text"] == "Expiry date 12.06.2031"
    fr = deadlines("Rendez-vous le 12 mai 2027 à 14h30 au cabinet.\nGarantie valable jusqu'au 01.02.2029.", today=today)
    assert {(x["kind"], x["day"].isoformat(), x["time"]) for x in fr} == {("appointment", "2027-05-12", "14:30"), ("expiry", "2029-02-01", None)}
    assert deadlines("Geboren am 01.01.2030\nZahlbar bis 01.05.2027", today=today) == []  # birth dates and due dates are none
    assert deadlines("Kündigungsfrist bis 01.01.2020", today=today) == []  # past


# --- (6) hints to the AI ----------------------------------------------------------------------------------------------

def test_ai_hints_in_prompts_settings_rights_and_backup(client, people, fake, tmp_path):
    login(client, "me")
    me = client.get(f"{API}/me").json()
    own = next(sp["id"] for sp in me["spaces"] if sp["access"] == "owner")
    h1 = client.post(f"{API}/ai/hints", json={"text": "Rechnungen der Stadtwerke Musterstadt sind immer Strom."}).json()
    h2 = client.post(f"{API}/ai/hints", json={"text": "Verträge haben drei Monate Kündigungsfrist.", "doc_type": "contract", "space_id": own}).json()
    assert h2["doc_type"] == "contract" and h2["space_name"] and h1["space_id"] is None
    assert client.post(f"{API}/ai/hints", json={"text": "x", "doc_type": "nope"}).status_code == 404
    calls = fake()
    d = _text_doc(client, "vertrag.txt", LETTER)
    filing = next(c for c in calls if "for a document management system" in c["system"] and "JSON object only" in c["system"])
    assert "immer Strom" in filing["system"] and "(documents of type contract" in filing["system"]
    fake(job="ask")
    client.post(f"{API}/documents/ask", json={"ids": [d["id"]], "question": "Wann endet der Vertrag?"})
    assert "immer Strom" in calls[-1]["system"] and "drei Monate" not in calls[-1]["system"]  # the document is no contract yet
    # with several people only administrators change them; everyone sees those of their spaces
    login(client, "anna")
    assert client.post(f"{API}/ai/hints", json={"text": "Mein Hinweis"}).status_code == 403
    assert [h["id"] for h in client.get(f"{API}/ai/hints").json()["items"]] == [h1["id"]]  # not the hint of my space only for me
    # an agent proposes
    from app import db
    from app.commands import Context, run
    with db.SessionLocal() as session:
        prop = run(Context(session, "agent", "mcp", user_id=me["id"], how="agent"), "ai_hint.save", {"text": "Neu"})
        assert prop.command == "ai_hint.save" and prop.status == "open"
    login(client, "me")
    assert len(client.get(f"{API}/ai/hints").json()["items"]) == 2
    # in the readable backup set
    from app import backup_tables
    with db.SessionLocal() as s:
        backup_tables.dump(s, tmp_path / "set")
    rows = json.loads((tmp_path / "set" / "ai_hint.json").read_text())["rows"]
    assert len(rows) == 2
    assert client.delete(f"{API}/ai/hints/{h1['id']}").status_code == 200
