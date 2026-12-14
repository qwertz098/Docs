"""The five branches of 2026-12-13 together (updates and extras, mail marker, PDF passwords, custom fields, search):
what only shows when they meet – custom field values in the full text, incomplete scans carrying custom fields and the
ASN with its range, a backup set with every new table, sending the unlocked copy, proposals that need a choice. Runs on
SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
from conftest import pdf_with_text
from test_erp_link import erp  # noqa: F401  (fixture)
from test_extras import smtp  # noqa: F401  (fixture)
from test_core import API, upload


def _field(client, name, type_, **kw):
    r = client.post(f"{API}/fields", json={"name": name, "type": type_, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def _hits(client, q) -> list[str]:
    r = client.get(f"{API}/documents", params={"q": q, "mode": "words"})
    assert r.status_code == 200, r.text
    return [d["id"] for d in r.json()["items"]]


def test_custom_field_values_are_searched(client):
    nr = _field(client, "Vertragsnummer", "text")
    _field(client, "Beitrag", "money", currency="EUR")
    _field(client, "Ende", "date")
    a = upload(client, "a.pdf", pdf_with_text("Versicherung Kfz"))
    b = upload(client, "b.pdf", pdf_with_text("Versicherung Haus"))
    assert _hits(client, "KV-778812") == []
    r = client.post(f"{API}/documents/{a['id']}/fields", json={"values": {"Vertragsnummer": "KV-778812", "Beitrag": {"amount": 431.5, "currency": "EUR"},
                                                                         "Ende": "2027-03-31"}})
    assert r.status_code == 200, r.text
    assert _hits(client, "KV-778812") == [a["id"]] and _hits(client, "778812") == [a["id"]]
    assert _hits(client, "431.50") == [a["id"]] and _hits(client, "2027-03-31") == [a["id"]]
    # a batch sets it on the other one, a change replaces the old words
    r = client.post(f"{API}/documents/batch", json={"ids": [b["id"]], "actions": [{"type": "field", "field": "Vertragsnummer", "field_value": "HV-1001"}]})
    assert r.status_code == 200, r.text
    assert _hits(client, "HV-1001") == [b["id"]]
    client.post(f"{API}/documents/{a['id']}/fields", json={"values": {"Vertragsnummer": "KV-999"}})
    assert _hits(client, "KV-778812") == [] and _hits(client, "KV-999") == [a["id"]]
    # a workflow step `custom.<name>` too
    r = client.post(f"{API}/workflows", json={"name": "Nummer", "trigger": {"type": "button"}, "conditions": [],
                                             "actions": [{"type": "set_field", "field": "custom.Vertragsnummer", "value": "WF-4242"}]})
    assert r.status_code == 200, r.text
    assert client.post(f"{API}/documents/{b['id']}/press", json={"workflow_id": r.json()["id"]}).status_code == 200
    assert _hits(client, "WF-4242") == [b["id"]]
    # the field deleted: its values are no longer found
    assert client.delete(f"{API}/fields/{nr['id']}").status_code == 200
    assert _hits(client, "KV-999") == [] and _hits(client, "WF-4242") == []
    assert _hits(client, "431.50") == [a["id"]]


def test_incomplete_scan_carries_custom_fields_and_the_asn_with_its_range(client):
    from test_incomplete import BUNDLE, bundle_pdf, get, rescan
    from test_incomplete import upload as up
    _field(client, "Vertragsnummer", "text")
    _field(client, "Beitrag", "money", currency="EUR")
    rng = client.post(f"{API}/paper/ranges", json={"name": "Wohnung", "prefix": "W", "separator": "-"})
    assert rng.status_code == 200, rng.text
    full = up(client, "komplett.pdf", bundle_pdf(BUNDLE))
    part = up(client, "teil.pdf", rescan([1, 2, 4, 5]))
    pid, fid = part["id"], full["id"]
    assert client.post(f"{API}/documents/{pid}/asn", json={"asn": 7, "range_id": rng.json()["id"]}).status_code == 200
    client.post(f"{API}/documents/{pid}/fields", json={"values": {"Vertragsnummer": "MV-2001", "Beitrag": {"amount": 12.5, "currency": "EUR"}}})
    client.post(f"{API}/documents/{fid}/fields", json={"values": {"Beitrag": {"amount": 14, "currency": "EUR"}}})
    pre = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "dry_run": True}).json()
    carry = {x["key"]: x["value"] for x in pre["carry"]}
    assert carry["custom:Vertragsnummer"] == "MV-2001" and carry["asn"] == "W-00007"
    assert pre["conflicts"] == [{"key": "custom:Beitrag", "incomplete": "12.50 EUR", "complete": "14.00 EUR"}]
    done = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "choose": {"custom:Beitrag": "incomplete"}}).json()
    assert done["status"] == "done", done
    b = done["document"]
    assert (b["asn"], b["asn_label"], b["asn_range_id"]) == (7, "W-00007", rng.json()["id"])
    assert {c["name"]: c["value"] for c in b["custom_fields"]} == {"Vertragsnummer": "MV-2001", "Beitrag": {"amount": 12.5, "currency": "EUR"}}
    assert get(client, pid)["asn"] is None
    assert _hits(client, "MV-2001") == [fid]  # the complete one's full text has the value now
    # changed since on the complete one: stays; the rest goes back, the ASN with its range to the incomplete one
    client.post(f"{API}/documents/{fid}/fields", json={"values": {"Vertragsnummer": "MV-2001-geprueft"}})
    back = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "undo": True}).json()
    assert back["status"] == "undone"
    assert {c["name"]: c["value"] for c in back["document"]["custom_fields"]} == {"Vertragsnummer": "MV-2001-geprueft",
                                                                                   "Beitrag": {"amount": 14.0, "currency": "EUR"}}
    a = get(client, pid)
    assert (a["asn"], a["asn_label"]) == (7, "W-00007") and back["document"]["asn"] is None


def test_an_agents_incomplete_scan_proposal_with_conflicts_is_decided_with_the_persons_choice(client, people):
    from test_groups import login
    from test_incomplete import BUNDLE, bundle_pdf, get, rescan
    from test_incomplete import upload as up
    from test_security import _agent_token
    login(client, "anna")
    full = up(client, "a.pdf", bundle_pdf(BUNDLE))
    part = up(client, "b.pdf", rescan([1, 2, 4, 5]))
    client.patch(f"{API}/documents/{part['id']}", json={"correspondent": "Hausverwaltung Meier"})
    client.patch(f"{API}/documents/{full['id']}", json={"correspondent": "Meier Hausverwaltung"})
    agent = _agent_token(people["anna"])
    r = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}, headers=agent)
    assert r.status_code == 202
    prop = client.get(f"{API}/proposals").json()["items"][0]
    assert prop["asks"] == ["choose"]
    # accepted as it is: the command needs a choice; the proposal stays open and nothing changed
    r = client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": True})
    assert r.status_code == 409 and r.json()["code"] == "conflicts" and r.json()["keys"] == ["correspondent"]
    assert client.get(f"{API}/proposals").json()["items"][0]["status"] == "open" and get(client, part["id"])["deleted_at"] is None
    # input only where the command takes it, and only when accepting
    assert client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": True, "input": {"other_id": "x"}}).json()["code"] == "bad_input"
    assert client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": False, "input": {"choose": {}}}).json()["code"] == "bad_input"
    done = client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": True, "input": {"choose": {"correspondent": "incomplete"}}})
    assert done.status_code == 200 and done.json()["status"] == "done" and done.json()["payload"]["choose"] == {"correspondent": "incomplete"}
    assert get(client, full["id"])["correspondent"] == "Hausverwaltung Meier" and get(client, part["id"])["deleted_at"] is not None


def test_a_backup_set_brings_every_new_table_back_and_sends_the_unlocked_copy(client, tmp_path, monkeypatch):
    """One set with what the five branches added – versions with their author, a remembered PDF password and the
    unlocked copy, custom fields and values, an ASN number range, a mail group, a page turned – restored into a new installation without the database copy; the full text is made again there (the search
    vectors are not in the set) and finds text and custom field values; sending with the unlocked copy works there."""
    import json
    from app import db, models as m
    from test_extras import FakeSMTP
    from test_pdflock import PASSWORD, _restore_elsewhere, _unlock, locked_pdf
    from app import sendmail
    _field(client, "Vertragsnummer", "text")
    rng = client.post(f"{API}/paper/ranges", json={"name": "Firma", "prefix": "F", "separator": "-"}).json()
    a = upload(client, "lohn.pdf", locked_pdf())
    assert _unlock(client, a["id"], remember=True).status_code == 200
    b = upload(client, "vertrag.pdf", pdf_with_text("Mietvertrag Wohnung Lindenstrasse"))
    c = upload(client, "anhang.pdf", pdf_with_text("Hausordnung Lindenstrasse"))
    client.post(f"{API}/documents/{b['id']}/fields", json={"values": {"Vertragsnummer": "MV-31337"}})
    assert client.post(f"{API}/documents/{b['id']}/asn", json={"asn": 12, "range_id": rng["id"]}).status_code == 200
    assert client.post(f"{API}/documents/{b['id']}/rotate", json={"pages": {"1": 90}}).status_code == 200
    assert client.post(f"{API}/documents/{c['id']}/versions", files={"file": ("anhang-2.pdf", pdf_with_text("Hausordnung 2027"), "application/pdf")}).status_code == 200
    with db.SessionLocal() as s:  # the mail and its attachment (as mailparts.py records them)
        s.add_all([m.MailPart(document_id=b["id"], group_id="g-1", part="mail", subject="Mietvertrag"),
                   m.MailPart(document_id=c["id"], group_id="g-1", part="attachment", subject="Mietvertrag")])
        s.commit()
    root = _restore_elsewhere(client, tmp_path, monkeypatch, "test-secret")
    data = root / "data"
    for table in ("mail_part", "pdf_password", "field_def", "field_value", "asn_range"):
        assert json.loads((data / f"{table}.json").read_text())["rows"], table
    assert not (data / "page_print.json").exists() and not (data / "doc_signature.json").exists()  # made again
    assert "search_vector" not in json.loads((data / "document.json").read_text())["columns"]
    # after the restore
    got = client.get(f"{API}/documents/{b['id']}").json()
    assert (got["asn_label"], got["rotation"]) == ("F-00012", {"1": 90})
    assert [x["value"] for x in got["custom_fields"]] == ["MV-31337"]
    assert got["mail_group"]["attachments"] == [{"id": c["id"], "title": client.get(f"{API}/documents/{c['id']}").json()["title"]}]
    vers = sorted((f for f in client.get(f"{API}/documents/{c['id']}").json()["files"] if f["role"] == "main"), key=lambda f: f["version"])
    assert [f["version"] for f in vers] == [1, 2] and vers[1]["created_by"]
    assert client.get(f"{API}/documents/{a['id']}").json()["pdf_password"]["scope"] == "document"
    from app import search
    search.backfill_for(5.0)
    assert _hits(client, "MV-31337") == [b["id"]] and _hits(client, "Lindenstrasse") and _hits(client, "Entgeltabrechnung") == [a["id"]]
    # sending the restored unlocked copy (no password needed)
    FakeSMTP.sent = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.net")
    monkeypatch.setenv("DOCS_SMTP_FROM", "docs@example.net")
    monkeypatch.setattr(sendmail.smtplib, "SMTP", FakeSMTP)
    r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["steuer@example.net"], "unlocked": True})
    assert r.status_code == 200 and r.json()["attachments"] == 2, r.text
    names = [p.get_filename() for p in FakeSMTP.sent[0].walk() if p.get_filename()]
    assert names[0] == "lohn.pdf" and "unlocked" in names[1]
    assert PASSWORD not in FakeSMTP.sent[0].as_string()
    db.engine.dispose()


def test_send_mail_of_an_erp_document_follows_the_read_rule(client, erp, smtp):  # noqa: F811
    """An ERP document is read only for people, but sending a copy changes nothing: who may read it may send it (the
    ERP is asked as for a download); one the ERP does not let the person read is not found, and nothing is sent."""
    from test_erp_link import app_upload
    from test_groups import login
    a = app_upload(client, "a.txt", b"Lieferschein Kugelventil Projekt Alpha", ref="PD-A").json()
    b = app_upload(client, "b.txt", b"Lieferschein Kugelventil Projekt Beta geheim", ref="PD-B").json()
    erp.allow.add(("anna", "purchase_doc:PD-A"))
    login(client, "anna")
    r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["einkauf@example.net"]})
    assert r.status_code == 200 and r.json()["sent"] == 1, r.text
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"], b["id"]], "to": ["einkauf@example.net"]}).status_code == 404
    assert len(smtp.sent) == 1
    assert client.patch(f"{API}/documents/{a['id']}", json={"title": "x"}).json()["code"] == "app_owned"  # still read only


def test_the_changed_trigger_watches_custom_fields(client):
    from test_extras import _wf
    _field(client, "Vertragsnummer", "text")
    _wf(client, "geprueft", ["custom.Vertragsnummer"], [{"type": "add_tags", "tags": ["pruefen"]}])
    d = upload(client, "a.pdf", pdf_with_text("Versicherung"))
    tags = lambda: {t["name"] for t in client.get(f"{API}/documents/{d['id']}").json()["tags"]}  # noqa: E731
    assert "pruefen" not in tags()
    client.post(f"{API}/documents/{d['id']}/fields", json={"values": {"Vertragsnummer": "KV-1"}})
    assert "pruefen" in tags()
    client.post(f"{API}/documents/{d['id']}/tags", json={"remove": ["pruefen"]})
    client.post(f"{API}/documents/{d['id']}/fields", json={"values": {"Vertragsnummer": "KV-1"}})  # the same value: no change
    assert "pruefen" not in tags()
    client.post(f"{API}/documents/{d['id']}/fields", json={"values": {"Vertragsnummer": None}})  # cleared: a change
    assert "pruefen" in tags()
    assert client.post(f"{API}/workflows", json={"name": "x", "trigger": {"type": "changed", "fields": ["custom."]}, "actions": []}).json()["code"] == "bad_trigger"
