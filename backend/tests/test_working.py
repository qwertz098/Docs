"""The working version (working.py, owner 2026-12-16): one PDF with everything Docs knows about the pages, for viewing,
downloading and sending; the original stays bit for bit."""
import io

from conftest import pdf_with_text
from test_extras import smtp  # noqa: F401  (fixture)
from test_pages import API, scan_pdf, upload


def _backfill():
    from app import db, working
    with db.SessionLocal() as s:
        return working.backfill(s, seconds=120)


def _get(client, doc_id):
    return client.get(f"{API}/documents/{doc_id}").json()["working"]


def test_a_scan_gets_a_working_version_with_a_text_layer_over_unchanged_pages(client):
    from pypdf import PdfReader
    data = scan_pdf(1, "Stromrechnung Stadtwerke")
    d = upload(client, "scan.pdf", data)
    assert _get(client, d["id"])["state"] == "pending"
    assert _backfill() >= 1
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["pages_with_text_layer"] == [1], w
    r = client.get(f"{API}/documents/{d['id']}/working.pdf")
    assert r.status_code == 200 and r.headers["x-docs-working"] == "ready"
    assert r.headers["content-disposition"].startswith("inline") and "frame-ancestors 'self'" in r.headers["content-security-policy"]
    copy = PdfReader(io.BytesIO(r.content))
    assert "Stadtwerke" in copy.pages[0].extract_text()
    assert [x.data for x in copy.pages[0].images] == [x.data for x in PdfReader(io.BytesIO(data)).pages[0].images]  # not encoded again
    assert "machine-made" in (copy.metadata.creator or "")
    assert client.get(f"{API}/documents/{d['id']}/original").content == data  # the original stays as it is
    # the working version is no file of its own in the list (it is made again), the command says what it holds
    assert all(f["derived"] is None or f["derived"]["how"] != "working" for f in client.get(f"{API}/documents/{d['id']}").json()["files"])
    assert client.get(f"{API}/documents/{d['id']}/working").json()["state"] == "ready"
    other = upload(client, "scan2.pdf", scan_pdf(1, "Wasserrechnung"))
    assert client.post(f"{API}/documents/{other['id']}/working").json()["state"] == "ready"  # made now, at once in the answer
    r = client.get(f"{API}/documents/{d['id']}/working.pdf", params={"download": 1})
    assert r.headers["content-disposition"].startswith("attachment")
    hist = client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]
    assert any(h["action"] == "download" and (h["detail"] or {}).get("working") for h in hist)


def test_a_pdf_with_text_is_its_own_working_version(client):
    data = pdf_with_text("Rechnung 4711")
    d = upload(client, "rechnung.pdf", data)
    _backfill()
    assert _get(client, d["id"])["state"] == "original"
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").content == data  # no copy stored: the original is it


def test_turning_a_page_makes_the_working_version_again(client):
    from pypdf import PdfReader
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    _backfill()
    assert _get(client, d["id"])["state"] == "original"
    assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 90}}).status_code == 200
    assert _get(client, d["id"])["state"] == "pending"
    r = client.get(f"{API}/documents/{d['id']}/working.pdf")  # meanwhile: the pages as shown
    assert r.headers["x-docs-working"] == "pending" and PdfReader(io.BytesIO(r.content)).pages[0].rotation == 90
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["turned"] == [1]
    assert PdfReader(io.BytesIO(client.get(f"{API}/documents/{d['id']}/working.pdf").content)).pages[0].rotation == 90


def _pdf_with(js: bool = False, attachment: bool = False, signed: bool = False) -> bytes:
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf_with_text("Formular Bestellung"))))
    if js:  # document JavaScript (name tree) and an open action that runs it
        act = w._add_object(DictionaryObject({NameObject("/S"): NameObject("/JavaScript"), NameObject("/JS"): TextStringObject("app.alert(1);")}))
        w.root_object[NameObject("/Names")] = DictionaryObject({NameObject("/JavaScript"): DictionaryObject(
            {NameObject("/Names"): ArrayObject([TextStringObject("hallo"), act])})})
        w.root_object[NameObject("/OpenAction")] = act
    if attachment:
        w.add_attachment("factur-x.xml", b"<rsm:CrossIndustryInvoice/>")
    if signed:
        sig = DictionaryObject({NameObject("/Type"): NameObject("/Sig"),
                                NameObject("/ByteRange"): ArrayObject([NumberObject(0), NumberObject(1), NumberObject(2), NumberObject(3)])})
        w.root_object[NameObject("/DocsTestSig")] = w._add_object(sig)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _released(client, name, data):
    """A PDF with JavaScript goes to the quarantine first; a person releases it."""
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, "application/pdf")}).json()
    if r["added"]:
        return r["added"][0]
    qid = next(q["id"] for q in client.get(f"{API}/quarantine").json()["items"] if q["filename"] == name)
    out = client.post(f"{API}/quarantine/{qid}/release", json={"reason": "test"})
    assert out.status_code == 200, out.text
    return {"id": out.json()["document_id"]}


def test_active_content_is_left_out_and_attachments_stay(client):
    from pypdf import PdfReader
    data = _pdf_with(js=True, attachment=True)
    d = _released(client, "bestellung.pdf", data)
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "ready" and "JavaScript" in w["left_out"], w
    copy = PdfReader(io.BytesIO(client.get(f"{API}/documents/{d['id']}/working.pdf").content))
    assert "/JavaScript" not in (copy.trailer["/Root"].get("/Names") or {})
    assert copy.attachments.get("factur-x.xml") == [b"<rsm:CrossIndustryInvoice/>"]
    assert client.get(f"{API}/documents/{d['id']}/original").content == data


def test_a_signed_pdf_stays_as_it_is(client):
    data = _pdf_with(js=True, signed=True)
    d = _released(client, "vertrag.pdf", data)
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "original" and w["kept_as_is"] == "signed", w
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").content == data


def test_a_file_without_pages_has_none(client):
    d = upload(client, "notiz.txt", b"nur Text", "text/plain")
    assert _get(client, d["id"])["state"] == "none"  # at once, not "pending" until the job ran
    _backfill()
    assert _get(client, d["id"])["state"] == "none"
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").json()["code"] == "no_working"


def test_sending_takes_the_working_version_or_the_original_when_asked(client, smtp):  # noqa: F811
    from pypdf import PdfReader
    data = scan_pdf(1, "Lieferschein Nordwerk")
    d = upload(client, "lieferschein.pdf", data)
    _backfill()
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"]}).status_code == 200
    part = next(p for p in smtp.sent[-1].walk() if p.get_filename())
    assert part.get_filename() == "lieferschein.pdf"
    assert "Nordwerk" in PdfReader(io.BytesIO(part.get_payload(decode=True))).pages[0].extract_text()
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"], "original": True}).status_code == 200
    assert next(p for p in smtp.sent[-1].walk() if p.get_filename()).get_payload(decode=True) == data
