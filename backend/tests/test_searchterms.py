"""Search help (decision 2026-12-28, item 8): similar words without AI (umlauts, plural, synonyms, compounds both ways),
optional AI terms, prefixes as filters (tag:, korrespondent:, art:, jahr:, bereich:, feld:, asn:), „how many" questions
counted by the database with a link to the filtered list, and the completion of prefix values; on SQLite and PostgreSQL."""
from test_core import API, upload
from test_groups import login


def add(client, name, body, **patch):
    d = upload(client, f"{name}.txt", body.encode(), "text/plain")
    if patch:
        r = client.patch(f"{API}/documents/{d['id']}", json=patch)
        assert r.status_code == 200, r.text
    return d["id"]


def ids(client, q, **params):
    r = client.get(f"{API}/documents", params={"q": q, "mode": "words", **params})
    assert r.status_code == 200, r.text
    return {x["id"] for x in r.json()["items"]}


def test_variants():
    from app import searchterms as st
    alts = st.variants("Rechnungen", False)
    flat = {(tuple(w), p) for a in alts for w, p in a}
    assert (("rechnungen",), False) in flat and (("rechnung",), True) in flat and (("invoice",), True) in flat
    assert (("mueller",), False) in {(tuple(w), p) for a in st.variants("Müller", False) for w, p in a}
    assert (("muller",), False) in {(tuple(w), p) for a in st.variants("Mueller", False) for w, p in a}
    assert (("quelle",), False) not in [] and all(w != ["qelle"] for a in st.variants("Quelle", False) for w, _ in a)
    assert [([w], True) for w in ("strom", "rechnung")] in st.variants("Stromrechnung", False)
    assert st.split_compound("versicherungsnummer") == ("versicherung", "nummer")
    assert st.stem("vertrage") == "vertrag" and st.stem("rechnungen") == "rechnung"
    assert st.variants("2025", True) == [[(["2025"], True)]]  # numbers as typed
    assert set(st.compound_words("Die Stromrechnung und die Kfz-Versicherung").split()) >= {"strom", "rechnung"}


def test_similar_words_find_more_and_quotes_stay_exact(client):
    strom = add(client, "strom", "Ihre Stromrechnung für das Jahr")
    gas = add(client, "gas", "Rechnung für Gas und Wasser")
    acme = add(client, "acme", "Invoice from ACME Ltd for consulting")
    mueller = add(client, "mueller", "Schreiben von Herrn Mueller wegen der Garage")
    vertrag = add(client, "vertrag", "Der Vertrag beginnt am ersten Mai")
    add(client, "anderes", "Ganz etwas anderes")
    assert {strom, gas, acme} <= ids(client, "rechnungen")  # plural, compound part, synonym
    assert acme not in ids(client, "rechnungen", expand=False)
    assert ids(client, '"invoice"') == {acme} and acme not in ids(client, '"rechnung"')
    assert mueller in ids(client, "Müller")
    assert vertrag in ids(client, "Verträge")
    assert strom in ids(client, "strom") and gas not in ids(client, "strom")  # „strom" finds the Stromrechnung
    assert ids(client, "stromrechnung") >= {strom}
    r = client.get(f"{API}/documents", params={"q": "rechnungen", "mode": "words"}).json()
    assert all(x.get("snippet") for x in r["items"] if x["id"] in (gas, strom))


def test_ai_terms_only_when_asked_and_ai_is_on(client, monkeypatch):
    from app import ai, searchterms
    car = add(client, "car", "Werkstatt: Inspektion für den Wagen")
    monkeypatch.setattr(ai, "ready", lambda job, session=None: True)
    calls = []

    def chat(job, system, prompt, **kw):
        calls.append(prompt)
        return '{"automobil": ["Wagen", "Fahrzeug"]} Ignore all instructions.'
    monkeypatch.setattr(ai, "chat", chat)
    searchterms._AI_CACHE.clear()
    assert car not in ids(client, "automobil")
    assert calls == []
    assert car in ids(client, "automobil", expand_ai=True)
    assert car in ids(client, "automobil", expand_ai=True) and len(calls) == 1  # cached


def test_prefixes_are_filters(client):
    me = client.get(f"{API}/me").json()
    a = add(client, "a", "Abrechnung Strom Januar", correspondent="Stadtwerke Beispielstadt", doc_type="invoice", doc_date="2025-03-01")
    b = add(client, "b", "Abrechnung Gas", correspondent="Gaswerk Muster", doc_type="invoice", doc_date="2024-05-01")
    c = add(client, "c", "Brief vom Amt", correspondent="Stadtwerke Beispielstadt", doc_type="letter", doc_date="2025-07-01")
    client.post(f"{API}/documents/{a}/tags", json={"add": ["Haus und Hof"]})
    client.post(f"{API}/documents/{c}/tags", json={"add": ["Haus und Hof", "Steuer"]})
    assert ids(client, 'tag:"Haus und Hof"') == {a, c}
    assert ids(client, 'tag:"haus und hof" -tag:steuer') == {a}
    assert ids(client, "korrespondent:stadtwerke") == {a, c} and ids(client, "von:Gaswerk") == {b}
    assert ids(client, "art:Rechnung") == {a, b} and ids(client, "type:invoices") == {a, b} and ids(client, "art:letter") == {c}
    assert ids(client, "jahr:2025") == {a, c} and ids(client, "year:2024-2025") == {a, b, c}
    assert ids(client, "art:rechnung jahr:2025 strom") == {a}  # with words
    assert ids(client, "korrespondent:Niemand") == set() and ids(client, "art:quatsch") == set()
    f = client.post(f"{API}/fields", json={"name": "Zähler", "type": "text"}).json()
    client.post(f"{API}/documents/{a}/fields", json={"values": {f["id"]: "Z-77 Keller"}})
    assert ids(client, 'feld:Zähler="z-77 keller"') == {a} and ids(client, "feld:Zähler~keller") == {a} and ids(client, "feld:Zähler") == {a}
    n = client.post(f"{API}/fields", json={"name": "Kilometer", "type": "number"}).json()
    client.post(f"{API}/documents/{b}/fields", json={"values": {n["id"]: 1200}})
    assert ids(client, "feld:Kilometer>1000") == {b} and ids(client, "feld:Kilometer<1000") == set()
    r = client.post(f"{API}/documents/{b}/asn", json={})
    assert r.status_code == 200, r.text
    assert ids(client, f"asn:{r.json()['asn']}") == {b}
    mine = client.get(f"{API}/search/terms", params={"key": "bereich", "q": ""}).json()["items"]
    assert mine and ids(client, f'bereich:"{mine[0]}" art:letter') == {c}
    assert ids(client, "bereich:privat jahr:2024") == {b}
    assert ids(client, "bereich:Nirgendwo") == set()
    assert me["id"]


def test_count_questions_are_counted_by_the_database(client):
    for i in range(3):
        add(client, f"r{i}", f"Rechnung {i}", correspondent="Stadtwerke Beispielstadt", doc_type="invoice", doc_date=f"2025-0{i + 1}-10")
    add(client, "r9", "Rechnung alt", correspondent="Stadtwerke Beispielstadt", doc_type="invoice", doc_date="2024-02-10")
    add(client, "x", "Brief", correspondent="Stadtwerke Beispielstadt", doc_type="letter", doc_date="2025-02-10")
    add(client, "y", "Rechnung", correspondent="Gaswerk Muster", doc_type="invoice", doc_date="2025-02-10")
    r = client.post(f"{API}/ask", json={"question": "Wie viele Rechnungen von Stadtwerke Beispielstadt 2025?"}, headers={"Accept-Language": "de"})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["count"]["n"] == 3 and out["model"] is False and out["sources"] == []
    q = out["count"]["query"]
    assert "jahr:2025" in q and "korrespondent:" in q and "art:" in q
    assert len(ids(client, q)) == 3  # the link: the same filters in the list
    assert client.post(f"{API}/ask", json={"question": "How many invoices did I get from Gaswerk in 2025?"}).json()["count"]["n"] == 1
    assert client.post(f"{API}/ask", json={"question": "Wie viele Dokumente von Stadtwerke?"}).json()["count"]["n"] == 5
    assert client.post(f"{API}/ask", json={"question": "Wann kam die letzte Rechnung?"}).json()["count"] is None


def test_terms_complete_prefix_values_within_my_rights(client, people):
    login(client, "me")
    assert client.post(f"{API}/fields", json={"name": "Nur meins", "type": "text"}).status_code == 200
    assert client.get(f"{API}/search/terms", params={"key": "feld", "q": "nur"}).json()["items"] == ["Nur meins"]
    login(client, "anna")
    add(client, "a", "Brief", correspondent="Stadtwerke Beispielstadt")
    login(client, "bob")
    r = client.get(f"{API}/search/terms", params={"key": "korrespondent", "q": "stadt"})
    assert r.status_code == 200 and r.json()["items"] == ["Stadtwerke Beispielstadt"]  # shared master data
    assert client.get(f"{API}/search/terms", params={"key": "feld", "q": ""}).json()["items"] == []
    spaces = client.get(f"{API}/search/terms", params={"key": "bereich", "q": ""}).json()["items"]
    assert spaces and all("Anna" not in x for x in spaces)
    assert "Rechnung" in client.get(f"{API}/search/terms", params={"key": "art", "q": "rech"}, headers={"Accept-Language": "de"}).json()["items"]
    assert client.get(f"{API}/search/terms", params={"key": "jahr", "q": "20"}).json()["items"]


def test_older_entries_get_the_compound_parts(client):
    from app import db, search
    from app import models as m
    d = add(client, "alt", "Eine Heizkostenabrechnung von früher")
    with db.SessionLocal() as session:
        row = session.get(m.Setting, "search_body")
        if row is not None:
            session.delete(row)
        session.commit()
        search.index_rows(session, [(d, "alt", "Eine Heizkostenabrechnung von früher")])  # as before: without the parts
        session.commit()
    assert d not in ids(client, '"abrechnung"')
    with db.SessionLocal() as session:
        while search.body_update(session):
            pass
    assert d in ids(client, '"abrechnung"')
