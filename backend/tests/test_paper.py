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
