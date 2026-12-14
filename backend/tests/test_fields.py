"""Paperless-ngx comparison, item 10: typed custom fields per space, better filters in document.list (also for batches,
saved views and workflows), several ASN number ranges. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import io
import json
from datetime import date, timedelta

import pytest
from pypdf import PdfReader
from sqlalchemy import inspect, text

from conftest import database_url, pdf_with_text
from test_core import API, upload
from test_groups import login


def _space(client) -> str:
    return next(s["id"] for s in client.get(f"{API}/me").json()["spaces"] if s["kind"] == "personal")


def _field(client, name, type_, **kw):
    r = client.post(f"{API}/fields", json={"name": name, "type": type_, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def _set(client, doc_id, **values):
    return client.post(f"{API}/documents/{doc_id}/fields", json={"values": values})


def _ids(client, **params) -> list[str]:
    r = client.get(f"{API}/documents", params=params)
    assert r.status_code == 200, r.text
    return [d["id"] for d in r.json()["items"]]


def _post_list(client, **query) -> list[str]:
    """document.list with field conditions as the UI sends them: one JSON text per condition in the URL."""
    params = {k: v for k, v in query.items() if k != "field_filters"}
    params["field_filters"] = [json.dumps(c) for c in query.get("field_filters", [])]
    return _ids(client, **params)


# --- definitions and values -------------------------------------------------------------------------------------------

def test_every_type_is_checked_and_shown(client):
    space = _space(client)
    f = {n: _field(client, n, t, **kw) for n, t, kw in [
        ("Vertragsnummer", "text", {}), ("Kilometer", "number", {}), ("Beitrag", "money", {"currency": "eur"}),
        ("Vertragsende", "date", {}), ("Gekündigt", "boolean", {}), ("Sparte", "select", {"options": ["Kfz", "Haus", "Leben"]}),
        ("Portal", "url", {}), ("Vorvertrag", "document", {})]}
    assert f["Beitrag"]["currency"] == "EUR" and f["Sparte"]["options"] == ["Kfz", "Haus", "Leben"]
    assert all(x["space_id"] == space for x in f.values())
    # definitions: names unique per space (any case), money needs its currency, a choice needs options
    assert client.post(f"{API}/fields", json={"name": "vertragsnummer", "type": "text"}).json()["code"] == "name_taken"
    assert client.post(f"{API}/fields", json={"name": "Preis", "type": "money"}).json()["code"] == "bad_currency"
    assert client.post(f"{API}/fields", json={"name": "Preis", "type": "money", "currency": "€"}).json()["code"] == "bad_currency"
    assert client.post(f"{API}/fields", json={"name": "Wahl", "type": "select"}).json()["code"] == "options_required"
    assert client.post(f"{API}/fields", json={"name": "X", "type": "color"}).json()["code"] == "bad_type"
    a = upload(client, "a.pdf", pdf_with_text("Versicherung A"))
    b = upload(client, "b.pdf", pdf_with_text("Versicherung B"))
    r = _set(client, a["id"], Vertragsnummer=" K-123 ", Kilometer="12,5", Beitrag={"amount": 486.2, "currency": "chf"},
             Vertragsende="2027-03-31", **{"Gekündigt": "ja"}, Sparte="kfz", Portal="https://kunde.example.org/login",
             Vorvertrag=b["id"])
    assert r.status_code == 200, r.text
    got = {c["name"]: c for c in r.json()["custom_fields"]}
    assert [c["name"] for c in r.json()["custom_fields"]] == list(f)  # every field of the space, in order
    assert got["Vertragsnummer"]["value"] == "K-123" and got["Kilometer"]["value"] == 12.5
    assert got["Beitrag"]["value"] == {"amount": 486.2, "currency": "CHF"} and got["Vertragsende"]["value"] == "2027-03-31"
    assert got["Gekündigt"]["value"] is True and got["Sparte"]["value"] == "Kfz" and got["Portal"]["value"].startswith("https://")
    assert got["Vorvertrag"]["value"] == b["id"] and got["Vorvertrag"]["link_title"] == b["title"]
    # a plain number is in the field's currency; NaN, Infinity and amounts beyond the column are refused
    assert {c["name"]: c["value"] for c in _set(client, b["id"], Beitrag=10).json()["custom_fields"]}["Beitrag"] == {"amount": 10.0, "currency": "EUR"}
    for value, code in [("NaN", "bad_amount"), ("Infinity", "bad_amount"), (10 ** 13, "bad_amount"), ({"amount": 1, "currency": "Euro"}, "bad_currency")]:
        assert _set(client, b["id"], Beitrag=value).json()["code"] == code, value
    for name, value, code in [("Kilometer", "viel", "bad_number"), ("Kilometer", "inf", "bad_number"), ("Vertragsende", "31.03.2027", "bad_date"),
                              ("Sparte", "Rechtsschutz", "bad_option"), ("Portal", "javascript:alert(1)", "bad_url"),
                              ("Portal", "ftp://x.example.org", "bad_url"), ("Gekündigt", "vielleicht", "bad_boolean"),
                              ("Vorvertrag", b["id"], "bad_link"), ("Vorvertrag", "nope", "bad_link"), ("Unbekannt", "x", "unknown_field")]:
        r = _set(client, b["id"], **{name: value})
        assert r.status_code == 400 and r.json()["code"] == code, (name, value, r.text)
    # in lists only the values that are set; clearing with null
    item = next(d for d in client.get(f"{API}/documents").json()["items"] if d["id"] == b["id"])
    assert [c["name"] for c in item["custom_fields"]] == ["Beitrag"]
    assert all(c["value"] is None for c in _set(client, b["id"], Beitrag=None).json()["custom_fields"])
    # the history names the change; the type of a field with values stays, an option in use stays
    assert any(e["action"] == "fields" for e in client.get(f"{API}/audit", params={"document_id": a["id"]}).json()["items"])
    r = client.post(f"{API}/fields", json={"id": f["Kilometer"]["id"], "name": "Kilometer", "type": "text"})
    assert r.status_code == 409 and r.json()["code"] == "type_in_use"
    r = client.post(f"{API}/fields", json={"id": f["Sparte"]["id"], "name": "Sparte", "type": "select", "options": ["Haus", "Leben"]})
    assert r.status_code == 409 and r.json()["code"] == "option_in_use"
    listed = {x["name"]: x for x in client.get(f"{API}/fields").json()["items"]}
    assert listed["Sparte"]["used"] == 1 and listed["Beitrag"]["used"] == 1 and listed["Kilometer"]["used"] == 1
    # deleting a field removes its values
    assert client.delete(f"{API}/fields/{f['Portal']['id']}").status_code == 200
    assert "Portal" not in {c["name"] for c in client.get(f"{API}/documents/{a['id']}").json()["custom_fields"]}


def test_filters_conditions_sort_and_the_same_filter_everywhere(client):
    ende = _field(client, "Vertragsende", "date")
    beitrag = _field(client, "Beitrag", "money", currency="EUR")
    _field(client, "Nummer", "text")
    _field(client, "Aktiv", "boolean")
    d = [upload(client, f"v{i}.pdf", pdf_with_text(f"Vertrag {i}")) for i in range(4)]
    _set(client, d[0]["id"], Vertragsende="2027-01-31", Beitrag=100, Nummer="KFZ-1", Aktiv=True)
    _set(client, d[1]["id"], Vertragsende="2026-06-30", Beitrag={"amount": 300, "currency": "CHF"}, Nummer="Haus-7", Aktiv=False)
    _set(client, d[2]["id"], Vertragsende="2028-12-31", Beitrag=250, Nummer="kfz-2")
    ids = [x["id"] for x in d]
    q = lambda *conds, **kw: _post_list(client, field_filters=list(conds), **kw)  # noqa: E731
    assert set(q({"field": "Vertragsende", "op": "lt", "value": "2027-06-01"})) == {ids[0], ids[1]}
    assert set(q({"field": ende["id"], "op": "gt", "value": "2027-06-01"})) == {ids[2]}
    assert set(q({"field": "Vertragsende", "op": "empty"})) == {ids[3]}
    assert set(q({"field": "Vertragsende", "op": "not_empty"})) == set(ids[:3])
    assert set(q({"field": "nummer", "op": "contains", "value": "KFZ"})) == {ids[0], ids[2]}
    assert set(q({"field": "Nummer", "op": "eq", "value": "haus-7"})) == {ids[1]}
    assert set(q({"field": "Nummer", "op": "ne", "value": "haus-7"})) == {ids[0], ids[2], ids[3]}
    assert set(q({"field": "Aktiv", "op": "eq", "value": False})) == {ids[1]}
    # money: compared within one currency only (the field's, or the one named)
    assert set(q({"field": "Beitrag", "op": "gt", "value": 150})) == {ids[2]}
    assert set(q({"field": "Beitrag", "op": "gt", "value": 150, "currency": "CHF"})) == {ids[1]}
    assert set(q({"field": "Beitrag", "op": "eq", "value": {"amount": 100, "currency": "EUR"}})) == {ids[0]}
    # relative dates, two conditions (all hold), a field nobody has matches nothing
    assert set(q({"field": "Vertragsende", "op": "gt", "value": "today+365"})) == {ids[2]} | ({ids[0]} if date.today() + timedelta(days=365) < date(2027, 1, 31) else set())
    assert q({"field": "Nummer", "op": "contains", "value": "kfz"}, {"field": "Beitrag", "op": "lt", "value": 200}) == [ids[0]]
    assert q({"field": "Gibtsnicht", "op": "eq", "value": "x"}) == []
    assert client.get(f"{API}/documents", params={"field_filters": [json.dumps({"field": "Nummer", "op": "like"})]}).json()["code"] == "bad_op"
    # sorting by a field, empty ones last
    assert _ids(client, sort=f"field:{ende['id']}")[:3] == [ids[1], ids[0], ids[2]] and _ids(client, sort="field:Vertragsende")[3] == ids[3]
    assert _ids(client, sort="field:Vertragsende:desc")[:3] == [ids[2], ids[0], ids[1]]
    assert _ids(client, sort=f"field:{beitrag['id']}")[0] == ids[1]  # CHF before EUR: money sorts within its currency
    # the same filter object in a saved view, in a batch and in a workflow applied to existing documents
    view = client.post(f"{API}/views", json={"name": "Läuft bald aus", "query": {"field_filters": [{"field": "Vertragsende", "op": "lt", "value": "2027-06-01"}],
                                                                                "sort": "field:Vertragsende"}}).json()
    assert view["count"] == 2 and view["query"]["field_filters"][0]["field"] == "Vertragsende"
    flt = {"field_filters": [{"field": "Nummer", "op": "contains", "value": "kfz"}]}
    pre = client.post(f"{API}/documents/batch", json={"filter": flt, "actions": [{"type": "tag", "add": ["Kfz"]}], "dry_run": True}).json()
    assert pre["total"] == 2 and {x["id"] for x in pre["items"]} == {ids[0], ids[2]}
    wf = client.post(f"{API}/workflows", json={"name": "Kfz markieren", "trigger": {"type": "button"}, "conditions": [],
                                                "actions": [{"type": "add_tags", "tags": ["Auto"]}]}).json()
    pre = client.post(f"{API}/workflows/{wf['id']}/apply", json={"dry_run": True, "filter": flt}).json()
    assert {x["id"] for x in pre["items"]} == {ids[0], ids[2]}
    # the export takes the same URL
    r = client.get(f"{API}/export", params={"field_filters": [json.dumps(flt["field_filters"][0])]})
    assert r.status_code == 200


def test_more_filters_dates_amount_tags_correspondents_spaces(client):
    a = upload(client, "a.pdf", pdf_with_text("Stadtwerke\nRechnung\nDatum 03.02.2024\nGesamtbetrag 10,00 EUR"))
    b = upload(client, "b.pdf", pdf_with_text("HDI\nRechnung\nDatum 05.06.2025"))
    c = upload(client, "c.pdf", pdf_with_text("Telekom\nRechnung\nDatum 01.01.2026"))
    for d, day, amount, cur, corr, tags in [(a, "2024-02-03", 10, "EUR", "Stadtwerke", ["Haus", "Strom"]), (b, "2025-06-05", 486.2, "EUR", "HDI", ["Auto"]),
                                            (c, "2026-01-01", 40, "CHF", "Telekom", ["Haus"])]:
        client.patch(f"{API}/documents/{d['id']}", json={"doc_date": day, "amount": amount, "currency": cur, "correspondent": corr})
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": tags})
    A, B, C = a["id"], b["id"], c["id"]
    assert set(_ids(client, date_from="2025-01-01")) == {B, C} and set(_ids(client, date_to="2025-06-05")) == {A, B}
    assert set(_ids(client, date_from="2025-01-01", date_to="2025-12-31")) == {B}
    today = date.today().isoformat()
    assert set(_ids(client, added_from=today, added_to=today)) == {A, B, C} and _ids(client, added_to="2020-01-01") == []
    # an amount range names its currency: amounts in different currencies are never compared
    assert client.get(f"{API}/documents", params={"amount_min": 20}).json()["code"] == "currency_required"
    assert client.get(f"{API}/documents", params={"amount_min": 20, "currency": "€"}).json()["code"] == "bad_currency"
    assert client.get(f"{API}/documents", params={"amount_min": "NaN", "currency": "EUR"}).json()["code"] == "bad_amount"
    assert set(_ids(client, amount_min=20, currency="eur")) == {B} and set(_ids(client, amount_max=100, currency="CHF")) == {C}
    assert set(_ids(client, currency="EUR")) == {A, B}
    # tags: all (tags), any (tags_any), none (tags_not)
    assert set(_ids(client, tags=["Haus", "Strom"])) == {A} and set(_ids(client, tags_any=["Strom", "Auto"])) == {A, B}
    assert set(_ids(client, tags_not=["Haus"])) == {B} and set(_ids(client, tags_any=["Haus"], tags_not=["strom"])) == {C}
    assert set(_ids(client, correspondents=["hdi", "Telekom"])) == {B, C}
    assert set(_ids(client, doc_types=["invoice"], tags_not=["Auto"])) <= {A, C}
    me = client.get(f"{API}/me").json()
    assert set(_ids(client, owner_id=me["id"])) == {A, B, C} and set(_ids(client, space_ids=[_space(client)])) == {A, B, C}
    assert _ids(client, owner_id="nobody") == []


def test_rights_people_agents_and_spaces(client, people):
    from test_security import _agent_token
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["anna"], "access": "write"})
    nr = _field(client, "Kundennummer", "text", space_id=firm["id"])
    anna_space = next(s["id"] for s in login(client, "anna")["spaces"] if s["kind"] == "personal")
    # with several people, only administrators define fields; people (and their agents) set values
    r = client.post(f"{API}/fields", json={"name": "Eigenes", "type": "text", "space_id": anna_space})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    doc = upload(client, "f.pdf", pdf_with_text("Firmenbrief"))
    client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": firm["id"]})
    agent = _agent_token(people["anna"])
    r = client.post(f"{API}/documents/{doc['id']}/fields", json={"values": {"Kundennummer": "4711"}}, headers=agent)
    assert r.status_code == 200 and r.json()["custom_fields"][0]["value"] == "4711"
    # bob sees neither the field nor the document; the name of a field in a space he cannot read finds nothing
    login(client, "bob")
    assert client.get(f"{API}/fields").json()["items"] == []
    assert _post_list(client, field_filters=[{"field": "Kundennummer", "op": "not_empty"}]) == []
    assert _post_list(client, field_filters=[{"field": nr["id"], "op": "eq", "value": "4711"}]) == []
    assert client.post(f"{API}/documents/{doc['id']}/fields", json={"values": {"Kundennummer": "1"}}).status_code == 404
    # an agent of an administrator proposes a definition; the administrator confirms it
    login(client, "me")
    agent = _agent_token(people["me"])
    r = client.post(f"{API}/fields", json={"name": "Kostenstelle", "type": "select", "options": ["A", "B"], "space_id": firm["id"]}, headers=agent)
    assert r.status_code == 202 and r.json()["command"] == "field.save"
    assert "Kostenstelle" not in {x["name"] for x in client.get(f"{API}/fields").json()["items"]}
    client.post(f"{API}/proposals/{r.json()['id']}/decide", json={"accept": True})
    assert "Kostenstelle" in {x["name"] for x in client.get(f"{API}/fields").json()["items"]}
    # moving a document takes its values to the field of the same name and type in the target space
    client.post(f"{API}/fields", json={"name": "Kundennummer", "type": "text", "space_id": anna_space})
    login(client, "anna")
    moved = client.post(f"{API}/documents/{doc['id']}/move", json={"space_id": anna_space}).json()
    assert {c["name"]: c["value"] for c in moved["custom_fields"]} == {"Kundennummer": "4711"}
    # the shared inbox and an app's space have no fields
    login(client, "me")
    from app import auth, db
    with db.SessionLocal() as s:
        inbox = s.query(auth.Space).filter(auth.Space.kind == "inbox").first()
        inbox_id = inbox.id if inbox else None
    if inbox_id:
        assert client.post(f"{API}/fields", json={"name": "X", "type": "text", "space_id": inbox_id}).json()["code"] == "inbox_space"


def test_batch_sets_a_field_and_the_undo_takes_it_back(client):
    _field(client, "Status", "select", options=["offen", "erledigt"])
    _field(client, "Betrag", "money", currency="EUR")
    docs = [upload(client, f"b{i}.pdf", pdf_with_text(f"Brief {i}")) for i in range(3)]
    ids = [d["id"] for d in docs]
    _set(client, ids[0], Status="erledigt")
    pre = client.post(f"{API}/documents/batch", json={"ids": ids, "actions": [{"type": "field", "field": "Status", "field_value": "erledigt"}],
                                                       "dry_run": True}).json()
    assert pre["change"] == 2 and pre["same"] == 1
    bad = client.post(f"{API}/documents/batch", json={"ids": ids, "actions": [{"type": "field", "field": "Betrag", "field_value": "NaN"}],
                                                       "dry_run": True}).json()
    assert bad["skip"] == 3 and bad["reasons"] == {"bad_amount": 3}
    assert client.post(f"{API}/documents/batch", json={"ids": ids, "actions": [{"type": "field", "field": "Nope", "field_value": 1}]}).json()["code"] == "unknown_field"
    run = client.post(f"{API}/documents/batch", json={"preview_id": pre["id"]}).json()
    assert run["change"] == 2
    assert all({c["name"]: c["value"] for c in client.get(f"{API}/documents/{i}").json()["custom_fields"]}["Status"] == "erledigt" for i in ids)
    undo = client.post(f"{API}/batches/{run['id']}/undo", json={}).json()
    assert undo["change"] == 2
    assert [{c["name"]: c["value"] for c in client.get(f"{API}/documents/{i}").json()["custom_fields"]}["Status"] for i in ids] == ["erledigt", None, None]


def test_workflows_read_and_set_custom_fields(client):
    _field(client, "Kündigung bis", "date")
    _field(client, "Prüfen", "boolean")
    wf = client.post(f"{API}/workflows", json={"name": "Kündigungsfrist", "trigger": {"type": "button"},
                                                "conditions": [{"field": "custom.Prüfen", "op": "is", "value": "True"}],
                                                "actions": [{"type": "set_field", "field": "custom.Kündigung bis", "value": "today+30"},
                                                            {"type": "set_field", "field": "custom.Prüfen", "value": "vielleicht"}]}).json()
    d = upload(client, "k.pdf", pdf_with_text("Vertrag"))
    assert client.get(f"{API}/documents/{d['id']}/buttons").json()["items"] == []
    _set(client, d["id"], **{"Prüfen": True})
    assert [b["name"] for b in client.get(f"{API}/documents/{d['id']}/buttons").json()["items"]] == ["Kündigungsfrist"]
    out = client.post(f"{API}/documents/{d['id']}/press", json={"workflow_id": wf["id"]}).json()
    vals = {c["name"]: c["value"] for c in out["custom_fields"]}
    assert vals["Kündigung bis"] == (date.today() + timedelta(days=30)).isoformat() and vals["Prüfen"] is True  # a bad value is left
    # a date trigger on a custom field finds it
    wf2 = client.post(f"{API}/workflows", json={"name": "Frist", "trigger": {"type": "date", "field": "custom.Kündigung bis", "days": 40, "hour": 0},
                                                 "conditions": [], "actions": [{"type": "add_tags", "tags": ["Frist"]}]}).json()
    from app import db, workflows
    with db.SessionLocal() as session:
        workflows.daily(session)
    assert "Frist" in {t["name"] for t in client.get(f"{API}/documents/{d['id']}").json()["tags"]}
    assert wf2["trigger"]["field"] == "custom.Kündigung bis"


def test_erp_documents_stay_read_only_and_hidden(client, monkeypatch):
    """Field values are a change: a person never sets them on another app's document (409 app_owned), and lists stay
    filtered by the app's answer."""
    from app import db, models as m
    _field(client, "Notiz", "text")
    d = upload(client, "e.pdf", pdf_with_text("ERP"))
    with db.SessionLocal() as s:
        s.get(m.Document, d["id"]).owner_app = "erp"
        s.commit()
    assert client.post(f"{API}/documents/{d['id']}/fields", json={"values": {"Notiz": "x"}}).status_code == 404  # no ERP link: nobody reads it
    assert d["id"] not in _post_list(client, field_filters=[{"field": "Notiz", "op": "empty"}])


# --- ASN number ranges --------------------------------------------------------------------------------------------------

def test_ranges_per_space_and_box_never_reuse_numbers(client, people):
    login(client, "me")
    me_space = next(s["id"] for s in client.get(f"{API}/me").json()["spaces"] if s["kind"] == "personal")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    paper = client.get(f"{API}/paper").json()
    default = next(r for r in paper["ranges"] if r["default"])
    assert default["prefix"] == "ASN" and default["example"] == "ASN 00001"
    f = client.post(f"{API}/paper/ranges", json={"name": "Firma", "prefix": "F", "separator": "-", "digits": 5, "space_id": firm["id"]}).json()
    assert f["example"] == "F-00001" and f["next_number"] == 1
    assert client.post(f"{API}/paper/ranges", json={"name": "Zwei", "prefix": "f"}).json()["code"] == "prefix_taken"
    assert client.post(f"{API}/paper/ranges", json={"name": "X", "prefix": "1A"}).json()["code"] == "bad_prefix"
    assert client.post(f"{API}/paper/ranges", json={"name": "X", "prefix": "X", "separator": "_"}).json()["code"] == "bad_separator"
    priv = upload(client, "p.pdf", pdf_with_text("Privat"))
    work = [upload(client, f"w{i}.pdf", pdf_with_text(f"Firma {i}")) for i in range(3)]
    for w in work:
        client.post(f"{API}/documents/{w['id']}/move", json={"space_id": firm["id"]})
    p1 = client.post(f"{API}/documents/{priv['id']}/asn", json={}).json()
    w1 = client.post(f"{API}/documents/{work[0]['id']}/asn", json={}).json()
    w2 = client.post(f"{API}/documents/{work[1]['id']}/asn", json={}).json()
    assert (p1["asn"], p1["asn_label"]) == (1, "ASN 00001") and (w1["asn"], w1["asn_label"]) == (1, "F-00001") and w2["asn_label"] == "F-00002"
    assert w1["paper_location"] == "Firma / Ordner 1" and p1["paper_location"] == "Ordner 1"
    # the same number in two ranges, never twice in one; a range of another space is refused
    assert client.post(f"{API}/documents/{work[2]['id']}/asn", json={"asn": 1}).json()["code"] == "asn_taken"
    assert client.post(f"{API}/documents/{priv['id']}/asn", json={"range_id": f["id"]}).json()["code"] == "range_other_space"
    assert client.patch(f"{API}/documents/{work[2]['id']}", json={"asn": 2}).json()["code"] == "asn_taken"
    # a deleted document's number is not given again
    client.delete(f"{API}/documents/{work[1]['id']}")
    from app import db, documents
    from app.config import settings
    with db.SessionLocal() as s:
        from app import models as m
        s.get(m.Document, work[1]["id"]).deleted_at = s.get(m.Document, work[1]["id"]).created_at - timedelta(days=settings.trash_days + 1)
        s.commit()
        documents.purge_trash(s)
    w3 = client.post(f"{API}/documents/{work[2]['id']}/asn", json={}).json()
    assert w3["asn_label"] == "F-00003"
    assert client.post(f"{API}/paper/ranges", json={**f, "next_number": 2}).json()["code"] == "number_used"
    assert client.post(f"{API}/paper/ranges", json={**f, "next_number": 10}).json()["next_number"] == 10
    assert client.post(f"{API}/paper/ranges", json={**f, "prefix": "G"}).json()["code"] == "range_in_use"
    # search by label, filter by range, boxes per range, labels with the range's prefix
    assert _ids(client, q="F-00001") == [work[0]["id"]] and _ids(client, q="ASN 1") == [priv["id"]] and _ids(client, q="f 3") == [work[2]["id"]]
    assert set(_ids(client, asn_range_id=f["id"])) == {work[0]["id"], work[2]["id"]}
    boxes = client.get(f"{API}/paper/boxes").json()["items"]
    assert {(b["place"], b["first_label"], b["last_label"]) for b in boxes} == {("Ordner 1", "ASN 00001", "ASN 00001"), ("Firma / Ordner 1", "F-00001", "F-00003")}
    pdf = client.get(f"{API}/paper/labels.pdf", params={"range_id": f["id"], "count": 3})
    assert pdf.status_code == 200 and "F-00010" in PdfReader(io.BytesIO(pdf.content)).pages[0].extract_text()
    assert "f-00010-00012.pdf" in pdf.headers["content-disposition"]
    # a range in use stays; the default range stays; an unused one goes
    assert client.delete(f"{API}/paper/ranges/{f['id']}").json()["code"] == "range_in_use"
    assert client.delete(f"{API}/paper/ranges/{default['id']}").json()["code"] == "default_range"
    box = client.post(f"{API}/paper/ranges", json={"name": "Keller", "prefix": "K", "box": "Karton Keller"}).json()
    assert client.delete(f"{API}/paper/ranges/{box['id']}").status_code == 200
    # a label on the scan with the range's prefix files the document under its number (a two-letter prefix needs all digits)
    scan = upload(client, "s.pdf", pdf_with_text("Firma intern"))
    client.post(f"{API}/documents/{scan['id']}/move", json={"space_id": firm["id"]})
    from app import paper
    with db.SessionLocal() as s:
        d = s.get(m.Document, scan["id"])
        d.text = "F-00020\nRechnung"
        assert paper.take_asn_from_text(s, d) == "F-00020 read from the page."
        s.commit()
        assert d.asn == 20
        d2 = s.get(m.Document, priv["id"])
        d2.asn, d2.text = None, "Fax F 12 an Herrn"
        assert paper.take_asn_from_text(s, d2) is None
        s.rollback()
    assert me_space != firm["id"]


def test_box_range_in_box_mode_and_default_format_follows_the_settings(client):
    base = {"prefix": "AR", "digits": 4, "per_folder": 2, "location": "Ordner {n}", "layout": "avery-l4731", "keep_years": 0}
    client.post(f"{API}/paper", json={**base, "mode": "year"})
    default = next(r for r in client.get(f"{API}/paper/ranges").json()["items"] if r["default"])
    assert (default["prefix"], default["digits"], default["example"]) == ("AR", 4, "AR 0001")
    y = client.post(f"{API}/paper/ranges", json={"name": "2024", "prefix": "J", "separator": "/", "digits": 3, "box": "Karton 2024"}).json()
    a = upload(client, "a.pdf", pdf_with_text("Brief"))
    client.patch(f"{API}/documents/{a['id']}", json={"doc_date": "2024-05-01"})
    b = upload(client, "b.pdf", pdf_with_text("Zweiter Brief"))
    client.patch(f"{API}/documents/{b['id']}", json={"doc_date": "2025-05-01"})
    a = client.post(f"{API}/documents/{a['id']}/asn", json={}).json()
    b = client.post(f"{API}/documents/{b['id']}/asn", json={}).json()
    assert (a["asn_label"], a["paper_location"], a["asn_range_id"]) == ("J/001", "Karton 2024", y["id"])
    assert (b["asn_label"], b["paper_location"]) == ("AR 0001", "Karton 2025")


# --- migration step 4 and backup -------------------------------------------------------------------------------------------

def test_step_4_moves_the_single_range_into_the_default_range(tmp_path, monkeypatch):
    """A database from before step 4: the ASN unique across all documents (SQLite: a column constraint, PostgreSQL: a
    constraint). After the step the numbers are in the default range made from the paper settings, the next number
    follows the highest, and the same number may live in another range."""
    from app import db, fields, models as m  # noqa: F401
    eng = db.make_engine(database_url(tmp_path))
    steps = [v for v, _, _ in db.MIGRATIONS]
    four = steps.index(4)
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS[:four])
    db.migrate(eng)
    with eng.begin() as c:  # the document table as it was: asn UNIQUE, no index on (range, asn), no range yet
        c.execute(text("DROP INDEX IF EXISTS uq_document_asn"))
        if eng.dialect.name == "sqlite":
            sql = c.execute(text("SELECT sql FROM sqlite_master WHERE name = 'document'")).scalar()
            c.exec_driver_sql("PRAGMA foreign_keys=OFF")
            c.execute(text("ALTER TABLE document RENAME TO document_x"))
            c.execute(text(sql.rstrip().rstrip(")") + ", UNIQUE (asn))"))
            c.execute(text("DROP TABLE document_x"))
        else:
            c.execute(text("ALTER TABLE document ADD CONSTRAINT document_asn_key UNIQUE (asn)"))
        c.execute(text("INSERT INTO setting (key, value, active) VALUES ('paper', :v, :t)"),
                  {"v": json.dumps({"prefix": "AR", "digits": 4}), "t": True})
        for i, n in enumerate((3, 17, None)):
            c.execute(text("INSERT INTO document (id, title, status, owner_app, source, created_by, created_at, updated_at, asn, fields, suggestions) "
                           "VALUES (:id, :t, 'filed', 'docs', 'upload', 'me', :now, :now, :asn, '{}', '{}')"),
                      {"id": f"d{i}", "t": f"Doc {i}", "now": "2026-12-01T00:00:00+00:00", "asn": n})
        with pytest.raises(Exception):
            with c.begin_nested():
                c.execute(text("UPDATE document SET asn = 3 WHERE id = 'd1'"))
    monkeypatch.undo()
    assert db.migrate(eng) == [v for v in steps if v >= 4]
    with eng.begin() as c:
        rid, prefix, digits, nxt = c.execute(text("SELECT id, prefix, digits, next_number FROM asn_range WHERE builtin = 'default'")).one()
        assert (prefix, digits, nxt) == ("AR", 4, 18)
        rows = dict(c.execute(text("SELECT id, asn_range_id FROM document")).all())
        assert rows == {"d0": rid, "d1": rid, "d2": None}
        assert dict(c.execute(text("SELECT id, asn FROM document")).all()) == {"d0": 3, "d1": 17, "d2": None}
        c.execute(text("INSERT INTO asn_range (id, name, prefix, separator, digits, next_number, created_at) "
                       "VALUES ('r2', 'Firma', 'F', '-', 5, 1, :now)"), {"now": "2026-12-01T00:00:00+00:00"})
        c.execute(text("UPDATE document SET asn = 3, asn_range_id = 'r2' WHERE id = 'd2'"))  # the same number in another range
        with pytest.raises(Exception):
            with c.begin_nested():
                c.execute(text("UPDATE document SET asn = 3 WHERE id = 'd1'"))  # never twice in one range
    assert "uq_document_asn" in {i["name"] for i in inspect(eng).get_indexes("document")}
    assert db.migrate(eng) == []
    eng.dispose()


def test_fields_and_ranges_are_in_the_backup_set(client, tmp_path, monkeypatch):
    from app import backup_tables
    f = _field(client, "Beitrag", "money", currency="EUR")
    d = upload(client, "a.pdf", pdf_with_text("Brief"))
    _set(client, d["id"], Beitrag={"amount": 12.5, "currency": "CHF"})
    client.post(f"{API}/paper/ranges", json={"name": "Firma", "prefix": "F", "separator": "-"})
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    names = {t.name for t in backup_tables.tables()}
    assert {"field_def", "field_value", "asn_range"} <= names
    vals = json.loads((root / "data" / "field_value.json").read_text())
    assert vals["rows"] and f["id"] in json.dumps(vals["rows"])
    docs = json.loads((root / "docs.json").read_text())["documents"]
    assert docs[0]["custom_fields"] == [{"name": "Beitrag", "type": "money", "value": {"amount": 12.5, "currency": "CHF"}}]
    assert "F" in {r[vals_cols.index("prefix")] for vals_cols in [json.loads((root / "data" / "asn_range.json").read_text())["columns"]]
                   for r in json.loads((root / "data" / "asn_range.json").read_text())["rows"]}
