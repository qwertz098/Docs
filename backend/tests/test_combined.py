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
