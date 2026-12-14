"""Paying from the document (payee, IBAN check against the own invoices, GiroCode, bank code file) and bank exchange
files kept as documents (camt.053/052, MT940, CSV, pain.001): recognised, searchable, taggable, shown as a table.
Docs books and matches nothing (Kristian 2026-12-12)."""
import base64
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload
from test_spaces import login, multi  # noqa: F401  (fixture)

DATA = Path(__file__).with_name("data")
OWN = "DE89370400440532013000"
DE = {"Accept-Language": "de-DE,de;q=0.9"}


def _invoice(client, name="strom.pdf", who="Stadtwerke Hannover AG", iban="DE02 1203 0000 0000 2020 51", no="SW-4711"):
    d = upload(client, name, pdf_with_text(f"{who}\nRechnung Nr. {no}\nGesamtbetrag 88,20 EUR\nzahlbar bis 15.12.2026\nIBAN {iban}"))
    client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []})
    d = client.get(f"{API}/documents/{d['id']}").json()
    assert "unpaid" in {t["name"] for t in d["tags"]}, d["tags"]
    return d


def _store(client, name: str, ctype: str = "application/xml", data: bytes | None = None, headers=None):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data if data is not None else (DATA / name).read_bytes(), ctype)},
                    headers=headers or {})
    assert r.status_code == 200 and r.json()["added"], r.text
    return client.get(f"{API}/documents/{r.json()['added'][0]['id']}").json()


def test_iban_checks():
    from app import banking
    assert banking.iban_problem("DE89 3704 0044 0532 0130 00") is None
    assert "Prüfziffer" in banking.iban_problem("DE89370400440532013001", "de")
    assert "check digits" in banking.iban_problem("DE89370400440532013001")
    assert "22 Stellen" in banking.iban_problem("DE8937040044053201300", "de")
    assert banking.iban_problem("hallo")


def test_payee_history_comes_from_the_own_invoices(client):
    inv = _invoice(client)
    assert inv["correspondent"] and inv["fields"]["iban"] == "DE02120300000000202051"
    ok = client.post(f"{API}/iban/check", json={"iban": "DE02120300000000202051", "name": "Stadtwerke Hannover"}).json()
    assert ok["ok"] and ok["known_names"] == [inv["correspondent"]] and not ok["warnings"]
    other_name = client.post(f"{API}/iban/check", json={"iban": "DE02120300000000202051", "name": "Fake Inkasso Ltd"}).json()
    assert "warn_other_name" in other_name["warning_codes"]
    new_iban = client.post(f"{API}/iban/check", json={"iban": "DE44500105175407324931", "name": "Stadtwerke Hannover"}, headers=DE).json()
    assert any("andere IBAN" in w for w in new_iban["warnings"]) and "warn_new_iban" in new_iban["warning_codes"]
    # the payment box of a second invoice with another IBAN for the same payee warns too
    second = _invoice(client, "strom2.pdf", iban="DE44 5001 0517 5407 3249 31", no="SW-4712")
    pay = client.get(f"{API}/documents/{second['id']}/payment").json()["data"]
    assert pay["report"]["ok"] and set(pay) >= {"name", "iban", "amount", "currency", "purpose", "girocode", "qrbill"}


def test_girocode_from_the_document(client):
    from app import banking
    inv = _invoice(client)
    code = client.get(f"{API}/documents/{inv['id']}/payment-code").json()
    assert code["kind"] == "girocode" and code["svg"].lstrip().startswith("<svg")
    assert code["payload"].split("\n")[5:8] == [inv["correspondent"], "DE02120300000000202051", "EUR88.20"]
    other = client.get(f"{API}/documents/{inv['id']}/payment-code", params={"amount": 10.5, "purpose": "Teilzahlung"}).json()
    assert other["payload"].split("\n")[7] == "EUR10.50" and other["payload"].endswith("Teilzahlung")
    bad = client.get(f"{API}/documents/{inv['id']}/payment-code", params={"iban": "DE89370400440532013001"})
    assert bad.status_code == 409 and bad.json()["code"] == "bad_iban"
    assert banking.girocode_payload("Stadtwerke", "DE02 1203 0000 0000 2020 51", 88.2, "Rechnung SW-4711").split("\n") == \
        ["BCD", "002", "1", "SCT", "", "Stadtwerke", "DE02120300000000202051", "EUR88.20", "", "", "Rechnung SW-4711"]


def test_blz_list(client):
    line = "37040044" + "1" + "Commerzbank".ljust(58) + "50447" + "Köln".ljust(35) + "Commerzbank Köln".ljust(27) + "13000" + "COBADEFFXXX" + "x" * 20
    content = base64.b64encode(((line + "\r\n") * 5).encode("latin-1")).decode()
    r = client.post(f"{API}/banking/blz", json={"content_base64": content})
    assert r.status_code == 200 and r.json()["banks"] == 5, r.text
    rep = client.post(f"{API}/iban/check", json={"iban": OWN}).json()
    assert rep["bank"]["name"] == "Commerzbank" and rep["bank"]["bic"] == "COBADEFFXXX"
    r = client.post(f"{API}/banking/blz", json={"content_base64": base64.b64encode(b"no bank codes").decode()}, headers=DE)
    assert r.status_code == 400 and r.json()["code"] == "not_blz" and "Bankleitzahlendatei" in r.json()["detail"]


def test_statements_and_payment_files_are_documents(client):
    camt = _store(client, "camt053.xml")
    assert camt["doc_type"] == "statement" and camt["doc_date"] == "2026-12-10"
    f = camt["fields"]
    assert f["bank_format"] == "camt" and f["account_iban"] == OWN and f["entries"] == 3 and f["period_from"] == "2026-12-01"
    assert f["period_to"] == "2026-12-10" and f["total"] == 2406.85 and f["closing_balance"] == 2380.16 and f["currency"] == "EUR"
    assert "amount" not in camt["suggestions"] and "correspondent" not in camt["suggestions"]  # no guesses from XML tags
    table = client.get(f"{API}/documents/{camt['id']}/bank-file").json()
    assert table["kind"] == "statement" and table["count"] == 3 and not table["truncated"]
    first = table["rows"][0]
    assert first == {"date": "2026-12-10", "value_date": "2026-12-10", "amount": -88.2, "currency": "EUR", "name": "Stadtwerke Hannover AG",
                     "iban": "DE02120300000000202051", "purpose": "Rechnung SW-4711 Kundennr 99", "reference": "DOCS-1"}
    assert len(client.get(f"{API}/documents/{camt['id']}/bank-file", params={"limit": 1}).json()["rows"]) == 1
    mt = _store(client, "umsaetze.sta", "text/plain")
    assert mt["doc_type"] == "statement" and mt["fields"]["bank_format"] == "mt940" and mt["fields"]["entries"] == 2
    rows = client.get(f"{API}/documents/{mt['id']}/bank-file").json()["rows"]
    assert rows[0]["name"] == "HDI Versicherung AG" and rows[0]["amount"] == -45.9
    csv = _store(client, "umsaetze.csv", "text/csv")
    assert csv["doc_type"] == "statement" and csv["fields"]["bank_format"] == "csv" and csv["fields"]["total"] == -26.69
    pain = _store(client, "pain001.xml")
    assert pain["doc_type"] == "payment_file" and pain["doc_date"] == "2026-12-14"
    assert pain["fields"]["execution_date"] == "2026-12-14" and pain["fields"]["total"] == 98.7 and pain["fields"]["entries"] == 2
    p = client.get(f"{API}/documents/{pain['id']}/bank-file").json()
    assert p["kind"] == "payment" and p["holder"] == "Kristian Muster" and [r["name"] for r in p["rows"]] == ["Stadtwerke Hannover AG", "Mueller + Soehne"]
    # searchable and taggable like any other document; nothing is booked or matched
    hits = {x["id"] for x in client.get(f"{API}/documents", params={"q": "Stadtwerke"}).json()["items"]}
    assert {camt["id"], pain["id"]} <= hits
    assert client.post(f"{API}/documents/{camt['id']}/tags", json={"add": ["Girokonto"]}).status_code == 200
    assert camt["id"] in {x["id"] for x in client.get(f"{API}/documents", params={"tag": "Girokonto"}).json()["items"]}
    statements = {x["id"] for x in client.get(f"{API}/documents", params={"doc_type": "statement"}).json()["items"]}
    assert {camt["id"], mt["id"], csv["id"]} <= statements
    # an unknown CSV layout stays an ordinary CSV document; a PDF is no bank file
    plain = _store(client, "export.csv", "text/csv", b"when|what|value\n2026-12-03|coffee|-3.50\n")
    assert "bank_format" not in plain["fields"] and plain["doc_type"] != "statement"
    r = client.get(f"{API}/documents/{plain['id']}/bank-file", headers=DE)
    assert r.status_code == 404 and r.json()["code"] == "not_bank_file" and "keine Bankdatei" in r.json()["detail"]
    # read again: the fields come back from the file
    client.patch(f"{API}/documents/{pain['id']}", json={"fields": {}})
    again = client.post(f"{API}/documents/{pain['id']}/reread").json()
    assert again["fields"]["bank_format"] == "pain001"


def test_a_broken_bank_file_is_kept_with_a_note(client):
    data = (DATA / "camt053.xml").read_bytes().replace(b"</Document>", b"")
    d = _store(client, "kaputt.xml", data=data)
    assert "bank_format" not in d["fields"] and d["fields"].get("_bank_file_note")
    assert client.get(f"{API}/documents/{d['id']}/bank-file").json()["code"] == "bank_file_unreadable"


def test_second_person_must_not(client, multi):  # noqa: F811
    login(client, "p1")
    camt = _store(client, "camt053.xml")
    inv = _invoice(client)
    login(client, "p2")
    assert client.get(f"{API}/documents/{camt['id']}/bank-file").status_code == 404
    assert client.get(f"{API}/documents/{inv['id']}/payment-code").status_code == 404
    assert client.get(f"{API}/documents/{inv['id']}/payment").status_code == 404
    # p1's invoices do not tell p2 who an IBAN belongs to
    assert client.post(f"{API}/iban/check", json={"iban": "DE02120300000000202051"}).json()["known_names"] == []
    r = client.post(f"{API}/banking/blz", json={"content_base64": ""})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
