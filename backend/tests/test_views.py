"""Saved views (Kristian 2026-12-14: „ja“ to new view tile, rename, change filters, copy a built-in view as a template):
every document.list filter is stored and comes back unchanged, wrong filters are refused, views that come with Docs keep
their name and filters, a person changes only their own views, agents may write their person's views."""
import pytest

from conftest import pdf_with_text
from test_core import API, upload
from test_security import _agent_token, _users, login

EVERY = {  # every filter the document list has in its UI and the rest of document.list
    "q": "Strom", "mode": "words", "status": "filed", "tags": ["Haus"], "tags_any": ["unpaid", "todo"], "tags_not": ["paid"], "tags_exact": True,
    "correspondents": ["Stadtwerke"], "doc_types": ["invoice", "contract"], "space_id": "s1", "space_ids": ["s1", "s2"],
    "date_from": "2026-01-01", "date_to": "2026-12-31", "added_from": "2026-02-01", "added_to": "2026-11-30",
    "amount_min": 10.5, "amount_max": 99.0, "currency": "EUR", "duplicates": True, "incomplete": True, "has_asn": True,
    "field_filters": [{"field": "Zähler", "op": "contains", "value": "42"}], "place": "Ordner 1", "since_days": 30,
    "year": "current", "todo": True, "trash": True, "sort": "field:Zähler:desc", "asn": 12, "tag": "tax", "doc_type": "invoice",
    "correspondent": "HUK",
}


def _views(client):
    return client.get(f"{API}/views").json()["items"]


def test_every_list_filter_round_trips_and_defaults_are_dropped(client):
    client.post(f"{API}/fields", json={"name": "Zähler", "type": "text"})
    v = client.post(f"{API}/views", json={"name": "Alles", "query": {**EVERY, "limit": 7, "offset": 3, "status": "filed"}}).json()
    assert v["query"] == {**EVERY, "field_filters": [{"field": "Zähler", "op": "contains", "value": "42"}]}, v["query"]
    again = next(x for x in _views(client) if x["id"] == v["id"])
    assert again["query"] == v["query"]
    # empty values and defaults are not kept: the view opens with exactly what was chosen
    v = client.post(f"{API}/views", json={"name": "Leer", "query": {"q": "", "mode": "hybrid", "tags": [], "trash": False, "sort": "new",
                                                                    "status": "", "place": None, "date_from": "2026-03-04"}}).json()
    assert v["query"] == {"date_from": "2026-03-04"}


@pytest.mark.parametrize(("query", "code"), [
    ({"colour": "red"}, "bad_filter"),
    ({"year": "soon"}, "bad_filter"),
    ({"date_from": "yesterday"}, "bad_filter"),
    ({"since_days": 0}, "bad_filter"),
    ({"amount_min": 5}, "currency_required"),
    ({"field_filters": [{"field": "Zähler", "op": "like", "value": "x"}]}, "bad_op"),
])
def test_invalid_filters_are_refused_on_create_and_update(client, query, code):
    client.post(f"{API}/fields", json={"name": "Zähler", "type": "text"})
    r = client.post(f"{API}/views", json={"name": "Falsch", "query": query})
    assert r.status_code == 400 and r.json()["code"] == code, r.text
    v = client.post(f"{API}/views", json={"name": "Gut", "query": {"tags": ["Haus"]}}).json()
    r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "query": query})
    assert r.status_code == 400 and r.json()["code"] == code
    assert next(x for x in _views(client) if x["id"] == v["id"])["query"] == {"tags": ["Haus"]}  # nothing stored half
    assert [x["name"] for x in _views(client)].count("Falsch") == 0


def test_rename_and_change_filters_of_an_own_view(client):
    a = upload(client, "strom.pdf", pdf_with_text("Stadtwerke Strom"))
    b = upload(client, "gas.pdf", pdf_with_text("Stadtwerke Gas"))
    client.post(f"{API}/documents/{a['id']}/tags", json={"add": ["Haus"]})
    client.post(f"{API}/documents/{b['id']}/tags", json={"add": ["Haus", "paid"]})
    v = client.post(f"{API}/views", json={"name": "Haus", "query": {"tags": ["Haus"]}}).json()
    assert v["count"] == 2
    r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "name": "  Haus offen  ", "query": {"tags": ["Haus"], "tags_not": ["paid"]}})
    assert r.status_code == 200 and r.json()["name"] == "Haus offen" and r.json()["count"] == 1 and r.json()["previews"] == [a["id"]]
    assert r.json()["query"] == {"tags": ["Haus"], "tags_not": ["paid"]}
    # a name is needed and has at most 200 characters; hiding or moving leaves name and filters alone
    for name, code in (("   ", "name_required"), ("x" * 201, "name_too_long")):
        r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "name": name})
        assert r.status_code == 400 and r.json()["code"] == code
    assert client.post(f"{API}/views", json={"name": "", "query": {}}).json()["code"] == "name_required"
    r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "hidden": True}).json()
    assert r["name"] == "Haus offen" and r["hidden"] and r["query"]["tags_not"] == ["paid"]
    # German error texts
    r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "query": {"colour": "red"}}, headers={"Accept-Language": "de"})
    assert r.json()["detail"].startswith("Unbekannter Filter: colour")
    kinds = [e["action"] for e in client.get(f"{API}/audit").json()["items"]]
    assert "view_update" in kinds


def test_builtin_views_stay_and_are_copied_as_a_template(client):
    tax = next(v for v in _views(client) if v["builtin"] == "tax")
    for change in ({"name": "Meine Steuer"}, {"query": {"tag": "tax", "year": "2025"}}):
        r = client.patch(f"{API}/views/{tax['id']}", json={"id": tax["id"], **change})
        assert r.status_code == 409 and r.json()["code"] == "builtin_view"
    copy = client.post(f"{API}/views/{tax['id']}/copy", json={"id": tax["id"], "name": "Steuer 2026 – sammeln (Kopie)"}).json()
    assert copy["builtin"] is None and copy["name"] == "Steuer 2026 – sammeln (Kopie)" and copy["query"] == {"tag": "tax", "year": "current"}
    assert copy["period"] == tax["period"]
    r = client.patch(f"{API}/views/{copy['id']}", json={"id": copy["id"], "query": {**copy["query"], "doc_types": ["invoice"]}})
    assert r.status_code == 200 and r.json()["query"]["doc_types"] == ["invoice"]
    still = next(v for v in _views(client) if v["id"] == tax["id"])
    assert still["query"] == {"tag": "tax", "year": "current"} and still["builtin"] == "tax"
    # without a name the copy is called after the original; deleting the copy deletes it, the original is only hidden
    plain = client.post(f"{API}/views/{tax['id']}/copy", json={"id": tax["id"]}).json()
    assert plain["name"].endswith("(copy)")
    assert client.delete(f"{API}/views/{plain['id']}").status_code == 200
    assert all(v["id"] != plain["id"] for v in _views(client))
    assert client.post(f"{API}/views/nope/copy", json={"id": "nope"}).status_code == 404


def test_rights_own_views_only_and_agents_write_their_persons_views(client, monkeypatch):
    me, bob = _users(client, monkeypatch)
    login(client, "me")
    mine = client.post(f"{API}/views", json={"name": "Meine", "query": {"tags": ["x"]}}).json()
    tax = next(v for v in _views(client) if v["builtin"] == "tax")
    login(client, "bob")
    assert all(v["id"] != mine["id"] for v in _views(client))
    for r in (client.patch(f"{API}/views/{mine['id']}", json={"id": mine["id"], "name": "Bobs"}),
              client.patch(f"{API}/views/{mine['id']}", json={"id": mine["id"], "query": {}}),
              client.post(f"{API}/views/{mine['id']}/copy", json={"id": mine["id"]}),
              client.delete(f"{API}/views/{mine['id']}")):
        assert r.status_code == 404 and r.json()["code"] == "not_found"
    # Bob copies the built-in view for himself; the copy is his
    bobs = client.post(f"{API}/views/{tax['id']}/copy", json={"id": tax["id"], "name": "Bobs Steuer"}).json()
    login(client, "me")
    assert all(v["id"] != bobs["id"] for v in _views(client))
    # an agent acts with its person's rights: creates, renames, changes and deletes that person's views at once (write)
    agent = _agent_token(bob)
    client.cookies.clear()
    v = client.post(f"{API}/views", json={"name": "Vom Agenten", "query": {"tags_any": ["a", "b"]}}, headers=agent)
    assert v.status_code == 200, v.text
    v = v.json()
    r = client.patch(f"{API}/views/{v['id']}", json={"id": v["id"], "name": "Umbenannt", "query": {"tags_not": ["c"]}}, headers=agent)
    assert r.status_code == 200 and r.json()["query"] == {"tags_not": ["c"]}
    assert client.post(f"{API}/views/{tax['id']}/copy", json={"id": tax["id"]}, headers=agent).status_code == 200
    assert client.delete(f"{API}/views/{v['id']}", headers=agent).status_code == 200
    assert client.patch(f"{API}/views/{mine['id']}", json={"id": mine["id"], "name": "x"}, headers=agent).status_code == 404
    login(client, "bob")
    names = {x["name"] for x in _views(client)}
    assert "Bobs Steuer" in names and "Umbenannt" not in names


def test_view_tools_are_write_tools():
    from app import main  # noqa: F401
    from app.commands import REGISTRY
    assert {n: REGISTRY[n].kind for n in ("view.create", "view.update", "view.copy", "view.delete")} == dict.fromkeys(
        ("view.create", "view.update", "view.copy", "view.delete"), "write")
