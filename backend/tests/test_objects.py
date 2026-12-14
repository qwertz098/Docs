"""Objects (Kristian 2026-12-12: „Mach Objekte draus. Autos wäre z.B. auch ein Thema“): a property or a vehicle bundles
its documents by its tag and keeps its costs roughly – per year and category, per m² and per 100 km, as CSV."""
import csv
import io

from conftest import pdf_with_text
from test_core import API, upload
from test_spaces import login, multi  # noqa: F401  (fixture)

DE = {"Accept-Language": "de-DE,de;q=0.9"}


def _kinds(client) -> dict:
    return {k["code"]: k for k in client.get(f"{API}/object-kinds").json()["items"]}


def _doc(client, name: str, text: str, tag: str, when: str | None = None, amount: float | None = None) -> dict:
    d = upload(client, name, pdf_with_text(text))
    body = {k: v for k, v in (("doc_date", when), ("amount", amount)) if v is not None}
    if body:
        client.patch(f"{API}/documents/{d['id']}", json=body)
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": [tag]})
    return d


def _cost(obj: dict, doc_id: str) -> dict:
    return next(c for c in obj["costs"] if c["document_id"] == doc_id)


def test_kinds_come_with_their_cost_categories(client):
    k = _kinds(client)
    assert [c["key"] for c in k["property"]["categories"]] == ["electricity", "gas", "water", "heating", "waste", "street_cleaning",
                                                               "property_tax", "insurance", "repair"]
    assert [c["key"] for c in k["vehicle"]["categories"]] == ["fuel", "insurance", "vehicle_tax", "workshop", "inspection", "tyres",
                                                              "parking", "financing"]
    assert k["property"]["reference"] == "area" and k["vehicle"]["reference"] == "odometer" and k["property"]["builtin"]
    # more categories for a built-in kind; its own stay
    more = client.post(f"{API}/object-kinds", json={"id": k["property"]["id"], "name": "x", "categories": [{"name": "Internet", "match": "dsl glasfaser"}]}).json()
    assert [c["key"] for c in more["categories"]][-1] == "internet" and len(more["categories"]) == 10 and more["name"] == "Property"
    # a new kind
    boat = client.post(f"{API}/object-kinds", json={"name": "Boot", "categories": [{"name": "Liegeplatz"}, {"name": "Versicherung"}]}).json()
    assert boat["code"] == "boot" and [c["key"] for c in boat["categories"]] == ["liegeplatz", "versicherung"] and not boat["builtin"]
    assert client.post(f"{API}/object-kinds", json={"name": "Leer", "categories": []}).json()["code"] == "categories_required"


def test_a_property_bundles_its_documents_and_costs(client):
    k = _kinds(client)
    house = client.post(f"{API}/objects", json={"name": "Haus Gartenweg", "kind_id": k["property"]["id"], "address": "Gartenweg 3, Beispielstadt",
                                                "area": 120}).json()
    assert house["tag"] == "Haus Gartenweg" and house["kind"] == "property" and house["area"] == 120 and house["writable"]
    tags = {t["name"]: t for t in client.get(f"{API}/tags").json()["items"]}
    assert house["tag"] in tags
    strom = _doc(client, "strom.pdf", "Stadtwerke\nStromrechnung\nAbrechnungszeitraum 01.07.2025 - 30.06.2026\nGesamtbetrag 1.200,00 EUR",
                 house["tag"], "2026-07-10", 1200)
    steuer = _doc(client, "grundsteuer.pdf", "Stadt Beispielstadt\nGrundsteuerbescheid für das Jahr 2026\nBetrag 480,00 EUR", house["tag"],
                  "2026-01-20", 480)
    other = upload(client, "privat.pdf", pdf_with_text("Brief ohne Objekt"))
    got = client.get(f"{API}/objects/{house['id']}").json()
    assert {d["id"] for d in got["documents_list"]} == {strom["id"], steuer["id"]} and other["id"] not in {d["id"] for d in got["documents_list"]}
    c1, c2 = _cost(got, strom["id"]), _cost(got, steuer["id"])
    assert c1["state"] == "proposed" and c1["category"] == "electricity" and c1["amount"] == 1200 and c1["suggested"]["category"]["by"] == "rule"
    assert (c1["period_from"], c1["period_to"]) == ("2025-07-01", "2026-06-30") and c1["suggested"]["period"] == "letter"
    assert c2["category"] == "property_tax" and (c2["period_from"], c2["period_to"]) == ("2026-01-01", "2026-12-31")
    assert got["proposed"] == 2 and got["table"]["years"] == []  # only confirmed costs count
    for c in (c1, c2):
        assert client.post(f"{API}/object-costs/{c['id']}", json={"state": "confirmed"}).json()["state"] == "confirmed"
    t = client.get(f"{API}/objects/{house['id']}").json()["table"]
    # the electricity bill of July 2025 to June 2026 is split by days between the years
    assert t["years"] == [2026, 2025] and t["categories"] == ["electricity", "property_tax"]
    assert t["values"]["2025"]["electricity"] + t["values"]["2026"]["electricity"] == 1200
    assert t["values"]["2025"]["electricity"] == round(1200 * 184 / 365, 2) and t["values"]["2026"]["property_tax"] == 480
    assert t["totals"]["2026"] == round(480 + 1200 - t["values"]["2025"]["electricity"], 2)
    assert t["per_unit"]["2026"] == round(t["totals"]["2026"] / 120, 2) and t["currency"] == "EUR"
    # a person corrects: not a cost, back again, another category, a period
    r = client.post(f"{API}/object-costs/{c2['id']}", json={"state": "ignored"}).json()
    assert r["state"] == "ignored" and client.get(f"{API}/objects/{house['id']}").json()["table"]["categories"] == ["electricity"]
    r = client.post(f"{API}/object-costs/{c2['id']}", json={"category": "insurance", "period_from": "2026-01-01", "period_to": "2026-03-31",
                                                            "state": "confirmed", "amount": 120.5})
    assert r.json()["category"] == "insurance" and r.json()["amount"] == 120.5
    bad = client.post(f"{API}/object-costs/{c2['id']}", json={"category": "fuel"}, headers=DE).json()
    assert bad["code"] == "bad_category" and "Kostenart" in bad["detail"]
    assert client.post(f"{API}/object-costs/{c2['id']}", json={"period_from": "2026-05-01"}).json()["code"] == "bad_period"
    assert client.post(f"{API}/object-costs/{c2['id']}", json={"clear": ["amount"]}).json()["code"] == "cost_incomplete"
    # the tag taken off: the document no longer belongs to the object
    client.post(f"{API}/documents/{steuer['id']}/tags", json={"remove": [house["tag"]]})
    got = client.get(f"{API}/objects/{house['id']}").json()
    assert [c["document_id"] for c in got["costs"]] == [strom["id"]]
    # a trashed document does not count, a restored one comes back with its cost
    client.delete(f"{API}/documents/{strom['id']}")
    assert client.get(f"{API}/objects/{house['id']}").json()["table"]["years"] == []
    client.post(f"{API}/documents/{strom['id']}/restore")
    assert _cost(client.get(f"{API}/objects/{house['id']}").json(), strom["id"])["state"] == "confirmed"
    # the list
    items = client.get(f"{API}/objects").json()["items"]
    assert [o["name"] for o in items] == ["Haus Gartenweg"] and items[0]["documents"] == 1


def test_a_vehicle_with_odometer_readings_and_the_csv_export(client):
    k = _kinds(client)
    car = client.post(f"{API}/objects", json={"name": "Golf", "kind_id": k["vehicle"]["id"], "plate": "h-xy 42"}).json()
    assert car["plate"] == "H-XY 42" and car["reference"] == "odometer"
    texts = [("w1.pdf", "Autohaus Meier Werkstatt\nInspektion\nKilometerstand: 40.000 km\nGesamtbetrag 300,00 EUR", "2025-03-01", 300),
             ("w2.pdf", "Autohaus Meier Werkstatt\nÖlwechsel\nKm-Stand 52.500\nGesamtbetrag 150,00 EUR", "2025-11-20", 150),
             ("t1.pdf", "Aral Tankstelle\nSuper E10 45,2 l\nBetrag 80,00 EUR", "2025-06-01", 80),
             ("w3.pdf", "Autohaus Meier Werkstatt\nReifenwechsel Winterreifen\nKilometerstand 61.000\nBetrag 90,00 EUR", "2026-10-15", 90)]
    docs = [_doc(client, n, t, car["tag"], when, amount) for n, t, when, amount in texts]
    got = client.get(f"{API}/objects/{car['id']}").json()
    costs = [_cost(got, d["id"]) for d in docs]
    assert [c["odometer"] for c in costs] == [40000, 52500, None, 61000]
    assert [c["category"] for c in costs] == ["workshop", "workshop", "fuel", "tyres"]
    for c in costs:
        client.post(f"{API}/object-costs/{c['id']}", json={"state": "confirmed"})
    t = client.get(f"{API}/objects/{car['id']}").json()["table"]
    assert t["km"] == {"2025": 12500, "2026": 8500}
    assert t["per_unit"]["2025"] == round(530 / 12500 * 100, 2) and t["per_unit"]["2026"] == round(90 / 8500 * 100, 2)
    table = client.get(f"{API}/objects/{car['id']}/export").json()
    rows = list(csv.reader(io.StringIO(table["csv"]), delimiter=";"))
    assert table["filename"].startswith("Golf_table_") and rows[0] == ["Cost category", "2026", "2025"]
    assert ["Total", "90.0", "530.0"] in rows and rows[-1] == ["Kilometres driven", "8500", "12500"]
    detail = client.get(f"{API}/objects/{car['id']}/export", params={"detail": True}).json()
    rows = list(csv.DictReader(io.StringIO(detail["csv"]), delimiter=";"))
    assert len(rows) == 4 and {r["Cost category"] for r in rows} == {"Workshop / maintenance", "Fuel / charging", "Tyres"}


def test_an_object_takes_over_an_existing_tag_and_its_documents(client):
    k = _kinds(client)
    d = upload(client, "alt.pdf", pdf_with_text("Wohngebäudeversicherung\nBeitrag 2026\nBetrag 350,00 EUR"))
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Ferienhaus"]})
    house = client.post(f"{API}/objects", json={"name": "Ferienhaus Ahorn", "kind_id": k["property"]["id"], "tag": "ferienhaus"}).json()
    assert house["tag"] == "Ferienhaus" and house["documents"] == 1
    assert _cost(house, d["id"])["category"] == "insurance"
    # renamed: the tag stays; deleted: the documents and the tag stay
    assert client.post(f"{API}/objects", json={"id": house["id"], "name": "Ahorn", "kind_id": house["kind_id"]}).json()["tag"] == "Ferienhaus"
    assert client.delete(f"{API}/objects/{house['id']}").status_code == 200
    assert client.get(f"{API}/objects/{house['id']}").status_code == 404
    assert "Ferienhaus" in {t["name"] for t in client.get(f"{API}/documents/{d['id']}").json()["tags"]}


def test_agents_reach_objects_and_only_propose_deleting(client):
    from test_security import _agent_token
    me = client.get(f"{API}/me").json()
    k = _kinds(client)
    house = client.post(f"{API}/objects", json={"name": "Haus", "kind_id": k["property"]["id"]}).json()
    token = _agent_token(me["id"])
    assert [o["name"] for o in client.get(f"{API}/objects", headers=token).json()["items"]] == ["Haus"]
    r = client.delete(f"{API}/objects/{house['id']}", headers=token)
    assert r.status_code == 202 and r.json()["command"] == "object.delete"
    assert client.get(f"{API}/objects/{house['id']}").status_code == 200


def test_second_person_must_not(client, multi):  # noqa: F811
    login(client, "p1")
    k = _kinds(client)
    house = client.post(f"{API}/objects", json={"name": "P1 Haus", "kind_id": k["property"]["id"]}).json()
    d = _doc(client, "strom.pdf", "Stromrechnung\nBetrag 50,00 EUR", house["tag"])
    cost = _cost(client.get(f"{API}/objects/{house['id']}").json(), d["id"])
    login(client, "p2")
    assert client.get(f"{API}/objects").json()["items"] == []
    for r in (client.get(f"{API}/objects/{house['id']}"), client.get(f"{API}/objects/{house['id']}/export"),
              client.post(f"{API}/objects", json={"id": house["id"], "name": "X", "kind_id": house["kind_id"]}),
              client.delete(f"{API}/objects/{house['id']}"),
              client.post(f"{API}/object-costs/{cost['id']}", json={"state": "confirmed"})):
        assert r.status_code == 404 and r.json()["code"] == "object_not_found", r.text
    # an object in someone else's space cannot be made
    assert client.post(f"{API}/objects", json={"name": "Y", "kind_id": house["kind_id"], "space_id": house["space_id"]}).status_code == 403
    # kinds are shared master data: with several people only administrators change them
    r = client.post(f"{API}/object-kinds", json={"name": "Boot", "categories": [{"name": "Liegeplatz"}]})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    login(client, "me")
    assert client.post(f"{API}/object-kinds", json={"name": "Boot", "categories": [{"name": "Liegeplatz"}]}).status_code == 200
