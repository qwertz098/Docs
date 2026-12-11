"""Virtual accounts: statements (CAMT, MT940, CSV), proposals, confirmation, IBAN checks, transfer file, GiroCode."""
import xml.etree.ElementTree as ET
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload

DATA = Path(__file__).with_name("data")
OWN = "DE89370400440532013000"
DE = {"Accept-Language": "de-DE,de;q=0.9"}


def _account(client):
    r = client.post(f"{API}/accounts", json={"name": "Girokonto", "iban": "DE89 3704 0044 0532 0130 00", "holder": "Kristian Muster"})
    assert r.status_code == 200, r.text
    return r.json()


def _invoice(client):
    d = upload(client, "strom.pdf", pdf_with_text("Stadtwerke Hannover AG\nRechnung Nr. SW-4711\nGesamtbetrag 88,20 EUR\n"
                                                   "zahlbar bis 15.12.2026\nIBAN DE02 1203 0000 0000 2020 51"))
    client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []})
    d = client.get(f"{API}/documents/{d['id']}").json()
    assert "unpaid" in {t["name"] for t in d["tags"]}, d["tags"]
    return d


def test_iban_checks():
    from app import banking
    assert banking.iban_problem("DE89 3704 0044 0532 0130 00") is None
    assert "Prüfziffer" in banking.iban_problem("DE89370400440532013001", "de")
    assert "check digits" in banking.iban_problem("DE89370400440532013001")
    assert "22 Stellen" in banking.iban_problem("DE8937040044053201300", "de")
    assert banking.iban_problem("hallo")


def test_camt_import_proposal_and_confirm(client):
    acc = _account(client)
    inv = _invoice(client)
    r = client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("auszug.xml", (DATA / "camt053.xml").read_bytes(), "application/xml")})
    assert r.status_code == 200, r.text
    assert r.json()["format"] == "camt" and r.json()["new"] == 3 and r.json()["proposals"] == 1
    again = client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("auszug2.xml", (DATA / "camt053.xml").read_bytes(), "application/xml")}).json()
    assert again["new"] == 0 and again["duplicates"] == 3
    accs = client.get(f"{API}/accounts").json()["items"]
    assert accs[0]["balance"] == 2380.16 and accs[0]["balance_date"] == "2026-12-10" and accs[0]["proposals"] == 1
    prop = client.get(f"{API}/accounts/{acc['id']}/bookings", params={"filter": "proposed"}, headers=DE).json()["items"][0]
    link = prop["links"][0]
    assert link["document_id"] == inv["id"] and "Rechnungsnummer SW-4711 im Verwendungszweck" in link["reasons"]
    en = client.get(f"{API}/accounts/{acc['id']}/bookings", params={"filter": "proposed"}).json()["items"][0]["links"][0]
    assert "Invoice number SW-4711 in the purpose" in en["reasons"] and "Same amount" in en["reasons"]
    # proposals only: nothing paid yet
    assert "unpaid" in {t["name"] for t in client.get(f"{API}/documents/{inv['id']}").json()["tags"]}
    assert client.post(f"{API}/payments/{link['id']}/decide", json={"accept": True}).status_code == 200
    d = client.get(f"{API}/documents/{inv['id']}").json()
    assert "paid" in {t["name"] for t in d["tags"]} and d["fields"]["paid_on"] == "2026-12-10"
    unl = client.get(f"{API}/accounts/{acc['id']}/bookings", params={"filter": "unlinked"}).json()
    assert unl["total"] == 2
    wrong = client.post(f"{API}/accounts", json={"name": "Anderes", "iban": "DE75512108001245126199"}).json()
    assert client.post(f"{API}/accounts/{wrong['id']}/import", files={"file": ("a.xml", (DATA / "camt053.xml").read_bytes(), "application/xml")}).status_code == 409


def test_mt940_and_csv(client):
    acc = _account(client)
    r = client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("umsaetze.sta", (DATA / "umsaetze.sta").read_bytes(), "text/plain")}).json()
    assert r["format"] == "mt940" and r["new"] == 2
    items = client.get(f"{API}/accounts/{acc['id']}/bookings").json()["items"]
    hdi = next(x for x in items if x["amount"] < 0)
    assert hdi["name"] == "HDI Versicherung AG" and hdi["amount"] == -45.90 and "KFZ" in hdi["purpose"] and hdi["iban"] == "DE44500105175407324931"
    r = client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("umsaetze.csv", (DATA / "umsaetze.csv").read_bytes(), "text/csv")}).json()
    assert r["format"] == "csv" and r["new"] == 2
    items = client.get(f"{API}/accounts/{acc['id']}/bookings", params={"q": "Bäckerei"}).json()["items"]
    assert items[0]["amount"] == -3.20


def test_payee_history_warns_about_new_iban(client):
    acc = _account(client)
    client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("auszug.xml", (DATA / "camt053.xml").read_bytes(), "application/xml")})
    ok = client.post(f"{API}/iban/check", json={"iban": "DE02120300000000202051", "name": "Stadtwerke Hannover"}).json()
    assert ok["ok"] and ok["known_names"] == ["Stadtwerke Hannover AG"] and not ok["warnings"]
    other_name = client.post(f"{API}/iban/check", json={"iban": "DE02120300000000202051", "name": "Fake Inkasso Ltd"}).json()
    assert other_name["warnings"]
    new_iban = client.post(f"{API}/iban/check", json={"iban": "DE44500105175407324931", "name": "Stadtwerke Hannover"}, headers=DE).json()
    assert any("andere IBAN" in w for w in new_iban["warnings"]) and "warn_new_iban" in new_iban["warning_codes"]
    new_en = client.post(f"{API}/iban/check", json={"iban": "DE44500105175407324931", "name": "Stadtwerke Hannover"}).json()
    assert any("another IBAN" in w for w in new_en["warnings"])


def test_transfer_file_and_girocode(client):
    from app import banking
    acc = _account(client)
    inv = _invoice(client)
    cands = client.get(f"{API}/transfers/candidates", headers=DE).json()["items"]
    c = next(x for x in cands if x["document_id"] == inv["id"])
    assert c["iban"] == "DE02120300000000202051" and c["amount"] == 88.20 and c["purpose"] == "Rechnung SW-4711" and c["report"]["ok"]
    body = {"account_id": acc["id"], "execution_date": "2026-12-14", "items": [{**{k: c[k] for k in ("document_id", "name", "iban", "amount", "purpose")}},
            {"name": "Müller & Söhne", "iban": "DE75512108001245126199", "amount": 10.5, "purpose": "Kaution"}]}
    assert client.post(f"{API}/transfers", json={**body, "items": [{**body["items"][1], "iban": "DE75512108001245126198"}]}).status_code == 400
    r = client.post(f"{API}/transfers", json=body)
    assert r.status_code == 200, r.text
    t = r.json()
    assert t["count"] == 2 and t["total"] == 98.70
    xml = client.get(f"{API}/transfers/{t['id']}/file")
    root = ET.fromstring(xml.content)
    ns = {"p": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"}
    assert root.find("p:CstmrCdtTrfInitn/p:GrpHdr/p:CtrlSum", ns).text == "98.70"
    assert root.find("p:CstmrCdtTrfInitn/p:PmtInf/p:DbtrAcct/p:Id/p:IBAN", ns).text == OWN
    assert root.find("p:CstmrCdtTrfInitn/p:PmtInf/p:ReqdExctnDt/p:Dt", ns).text == "2026-12-14"
    names = [e.text for e in root.iter("{urn:iso:std:iso:20022:tech:xsd:pain.001.001.09}Nm")]
    assert "Mueller + Soehne" in names
    assert client.get(f"{API}/documents/{inv['id']}").json()["fields"]["transfer_prepared"] == "2026-12-14"
    v03 = client.post(f"{API}/transfers", json={**body, "version": "03", "items": body["items"][1:]}).json()
    assert b"pain.001.001.03" in client.get(f"{API}/transfers/{v03['id']}/file").content
    svg = client.get(f"{API}/documents/{inv['id']}/girocode.svg")
    assert svg.status_code == 200 and svg.text.lstrip().startswith("<svg")
    assert banking.girocode_payload("Stadtwerke", "DE02 1203 0000 0000 2020 51", 88.2, "Rechnung SW-4711").split("\n") == \
        ["BCD", "002", "1", "SCT", "", "Stadtwerke", "DE02120300000000202051", "EUR88.20", "", "", "Rechnung SW-4711"]


def test_blz_list(client):
    line = "37040044" + "1" + "Commerzbank".ljust(58) + "50447" + "Köln".ljust(35) + "Commerzbank Köln".ljust(27) + "13000" + "COBADEFFXXX" + "x" * 20
    r = client.post(f"{API}/banking/blz", files={"file": ("blz.txt", ((line + "\r\n") * 5).encode("latin-1"), "text/plain")})
    assert r.status_code == 200, r.text
    rep = client.post(f"{API}/iban/check", json={"iban": OWN}).json()
    assert rep["bank"]["name"] == "Commerzbank" and rep["bank"]["bic"] == "COBADEFFXXX"
