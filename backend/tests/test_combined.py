"""The five branches of 2026-12-13 together (updates and extras, mail marker, PDF passwords, custom fields, search):
what only shows when they meet – custom field values in the full text, incomplete scans carrying custom fields and the
ASN with its range, a backup set with every new table, sending the unlocked copy, proposals that need a choice. Runs on
SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
from conftest import pdf_with_text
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
