"""Paper originals: ASN from the label on the scan, next free number, place, destroy date, label sheet, search."""
import io

from pypdf import PdfReader

from conftest import pdf_with_text
from test_core import API, upload


def test_asn_from_label_assign_place_and_search(client):
    r = client.post(f"{API}/paper", json={"prefix": "ASN", "digits": 5, "per_folder": 2, "location": "Ordner {n} ({from}-{to})",
                                          "layout": "avery-l4731", "keep_years": 10})
    assert r.status_code == 200 and r.json()["next_asn"] == 1
    a = upload(client, "kfz.pdf", pdf_with_text("ASN 00003\nZulassungsbescheinigung Teil II\nDatum 01.03.2020"))
    a = client.get(f"{API}/documents/{a['id']}").json()
    assert a["asn"] == 3 and a["paper_location"] == "Ordner 2 (3-4)"
    b = upload(client, "police.pdf", pdf_with_text("Versicherungspolice HDI"))
    b = client.post(f"{API}/documents/{b['id']}/asn", json={}).json()
    assert b["asn"] == 4 and b["paper_location"] == "Ordner 2 (3-4)" and b["destroy_after"].endswith("-01-01")
    c = upload(client, "copy.pdf", pdf_with_text("ASN 00003\nKopie"))
    assert client.get(f"{API}/documents/{c['id']}").json()["asn"] is None  # number taken: not used twice
    assert client.post(f"{API}/documents/{c['id']}/asn", json={"asn": 4}).status_code == 409
    hits = client.get(f"{API}/documents", params={"q": "ASN 4"}).json()
    assert [x["id"] for x in hits["items"]] == [b["id"]]
    assert client.get(f"{API}/paper").json()["papers"] == 2


def test_label_sheet_pdf(client):
    r = client.get(f"{API}/paper/labels.pdf", params={"start": 1, "count": 200, "skip": 3})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    pdf = PdfReader(io.BytesIO(r.content))
    assert len(pdf.pages) == 2  # 189 per sheet, 3 skipped
    text = pdf.pages[0].extract_text()
    assert "ASN 00001" in text and "ASN 00186" in text
    big = client.get(f"{API}/paper/labels.pdf", params={"start": 7, "count": 5, "layout": "a4-70x37"})
    assert "Ordner 1" in PdfReader(io.BytesIO(big.content)).pages[0].extract_text()


def test_destroy_template_is_there_but_off(client):
    wf = {w["name"]: w for w in client.get(f"{API}/workflows").json()["items"]}
    assert "Papier vernichten" in wf and not wf["Papier vernichten"]["enabled"]
    client.delete(f"{API}/workflows/{wf['Papier vernichten']['id']}")
    from app import db, workflows
    with db.SessionLocal() as session:
        workflows.seed(session)  # a deleted template does not come back
    assert "Papier vernichten" not in {w["name"] for w in client.get(f"{API}/workflows").json()["items"]}


def test_boxes_by_year_type_and_rules(client):
    def doc(name, text):
        d = upload(client, name, pdf_with_text(text))
        client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []})
        return client.post(f"{API}/documents/{d['id']}/asn", json={}).json()
    base = {"prefix": "ASN", "digits": 5, "per_folder": 2, "location": "Ordner {n}", "layout": "avery-l4731", "keep_years": 0}
    client.post(f"{API}/paper", json={**base, "mode": "year"})
    a = doc("a.pdf", "Stadtwerke\nRechnung Nr. 1\nDatum 03.02.2024\nGesamtbetrag 10,00 EUR")
    assert a["paper_location"] == "Karton 2024"
    client.post(f"{API}/paper", json={**base, "mode": "type"})
    b = doc("b.pdf", "HDI\nVersicherungsschein Police 123\nDatum 03.02.2025")
    assert b["paper_location"].startswith("Karton "), b["paper_location"]
    rules = [{"box": "Karton Auto", "conditions": [{"field": "text", "op": "contains", "value": "Fahrzeug"}]}]
    assert client.post(f"{API}/paper", json={**base, "mode": "rules", "rules": [{"box": "", "conditions": []}]}).status_code == 400
    client.post(f"{API}/paper", json={**base, "mode": "rules", "rules": rules, "fallback": "Sammelkarton"})
    c1 = doc("c1.pdf", "Zulassung Fahrzeug A\nDatum 01.01.2026")
    c2 = doc("c2.pdf", "Fahrzeug B Werkstattrechnung\nDatum 02.01.2026")
    c3 = doc("c3.pdf", "Fahrzeug C TÜV\nDatum 03.01.2026")
    other = doc("x.pdf", "Brief von Oma\nDatum 04.01.2026")
    assert [c1["paper_location"], c2["paper_location"], c3["paper_location"]] == ["Karton Auto", "Karton Auto", "Karton Auto / 2"]
    assert other["paper_location"] == "Sammelkarton"
    boxes = {b["place"]: b for b in client.get(f"{API}/paper/boxes").json()["items"]}
    assert boxes["Karton Auto"]["papers"] == 2 and boxes["Karton 2024"]["first_asn"] == 1
    assert client.get(f"{API}/documents", params={"place": "Sammelkarton"}).json()["total"] == 1
