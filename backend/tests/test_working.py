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
    r = client.get(f"{API}/documents/{d['id']}/working.pdf", params={"download": 1})  # meanwhile: the pages as shown
    assert r.headers["x-docs-working"] == "pending" and PdfReader(io.BytesIO(r.content)).pages[0].rotation == 90
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["turned"] == [1]
    assert PdfReader(io.BytesIO(client.get(f"{API}/documents/{d['id']}/working.pdf").content)).pages[0].rotation == 90


def _pdf_with(js: bool = False, attachment: bool = False, signed: bool | str = False, extra=None) -> bytes:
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
    if signed is not False:  # a signature field; "empty": not signed yet (only the /ByteRange of a prepared field)
        sig = DictionaryObject({NameObject("/Type"): NameObject("/Sig"),
                                NameObject("/ByteRange"): ArrayObject([NumberObject(0), NumberObject(1), NumberObject(2), NumberObject(3)])})
        field = DictionaryObject({NameObject("/FT"): NameObject("/Sig"), NameObject("/T"): TextStringObject("Unterschrift")})
        if signed is True:
            field[NameObject("/V")] = w._add_object(sig)
        else:
            field[NameObject("/DocsPrepared")] = w._add_object(sig)
        w.root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([w._add_object(field)])})
    if extra is not None:
        extra(w)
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
    assert w["state"] == "original" and w["kept_as_is"] == "signed" and not w["viewable"], w
    # kept with its JavaScript: downloaded as it is, never shown in the app's frame
    assert client.get(f"{API}/documents/{d['id']}/working.pdf", params={"download": 1}).content == data
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").json()["code"] == "not_viewable"


def test_an_empty_signature_field_is_no_signature(client):
    d = _released(client, "antrag.pdf", _pdf_with(js=True, signed="empty"))
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["kept_as_is"] is None and w["viewable"] and "JavaScript" in w["left_out"], w


def test_strip_active_finds_actions_in_bookmarks_links_and_xfa():
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

    from app.archivepdf import strip_active

    def add(w):
        js = DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("javascript:alert(1)")})
        web = DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("https://example.org")})
        mark = w._add_object(DictionaryObject({NameObject("/Title"): TextStringObject("Start"), NameObject("/A"): js}))
        w.root_object[NameObject("/Outlines")] = w._add_object(DictionaryObject({NameObject("/First"): mark, NameObject("/Last"): mark}))
        link = DictionaryObject({NameObject("/Subtype"): NameObject("/Link"), NameObject("/A"): web})
        w.pages[0][NameObject("/Annots")] = ArrayObject([w._add_object(link)])
        w.root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([]),
                                                                    NameObject("/XFA"): TextStringObject("<xdp/>")})
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(_pdf_with(extra=add))))
    found = strip_active(w)
    assert "XFA form" in found and "active links" in found, found
    out = io.BytesIO()
    w.write(out)
    r = PdfReader(out)
    assert "/XFA" not in r.trailer["/Root"]["/AcroForm"]
    assert "/A" not in r.trailer["/Root"]["/Outlines"]["/First"].get_object()  # the bookmark stays, its script goes
    assert r.pages[0]["/Annots"][0].get_object()["/A"]["/URI"] == "https://example.org"  # web links stay


def test_a_result_made_from_an_older_state_is_not_kept(client, monkeypatch):
    """A new version or a turn while the working version is made: the result is dropped, the next run makes it again."""
    from app import db, sandbox, working
    from app import models as m
    d = upload(client, "scan.pdf", scan_pdf(1, "Mahnung"))
    real = sandbox.archive

    def meanwhile(*a, **kw):
        out = real(*a, **kw)
        assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 180}}).status_code == 200
        return out
    monkeypatch.setattr(sandbox, "archive", meanwhile)
    with db.SessionLocal() as s:
        assert working.build(s, s.get(m.Document, d["id"])).state == "pending"
        s.commit()
    monkeypatch.setattr(sandbox, "archive", real)
    assert _get(client, d["id"])["state"] == "pending"
    _backfill()
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["turned"] == [1], w


def test_an_older_way_of_making_it_is_made_again(client, monkeypatch):
    from app import working
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    _backfill()
    assert _get(client, d["id"])["state"] == "original"
    monkeypatch.setattr(working, "VERSION", working.VERSION + 1)
    assert _get(client, d["id"])["state"] == "pending"
    assert _backfill() >= 1
    assert _get(client, d["id"])["state"] == "original"


def test_pending_is_not_shown_inline_but_downloads(client):
    d = upload(client, "scan.pdf", scan_pdf(1, "Angebot"))
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").json()["code"] == "not_viewable"
    r = client.get(f"{API}/documents/{d['id']}/working.pdf", params={"download": 1})
    assert r.status_code == 200 and r.headers["x-docs-working"] == "pending"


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


def test_a_password_protected_pdf_goes_out_as_the_original_unless_asked(client, smtp):  # noqa: F811
    """Its working version holds the unlocked pages: mails take the original, the unlocked pages only when the person
    sends the unlocked copy too."""
    from test_pdflock import PASSWORD, locked_pdf
    data = locked_pdf("Lohnabrechnung Mai")
    d = upload(client, "lohn.pdf", data)
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).status_code == 200
    _backfill()
    w = _get(client, d["id"])
    assert w["protected"] and w["state"] in ("ready", "original"), w
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"]}).status_code == 200
    parts = [p for p in smtp.sent[-1].walk() if p.get_filename()]
    assert [p.get_payload(decode=True) for p in parts] == [data]
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"], "unlocked": True}).status_code == 200
    first = next(p for p in smtp.sent[-1].walk() if p.get_filename()).get_payload(decode=True)
    assert first != data and b"/Encrypt" not in first


def test_an_xml_einvoice_gets_a_readable_pdf_as_its_working_version(client, smtp):  # noqa: F811
    """Owner 2026-12-17 („Ja, als Arbeitsversion“): an XRechnung kept as XML is viewed, downloaded and sent as a PDF Docs
    lays out from the invoice's data; the XML stays the original, bit for bit."""
    from pypdf import PdfReader
    from test_einvoice import CII
    d = upload(client, "xrechnung.xml", CII, "application/xml")
    assert _get(client, d["id"])["state"] == "pending"  # not "none": it will get one
    assert _backfill() >= 1
    w = _get(client, d["id"])
    assert w["state"] == "ready" and w["from_einvoice"] and w["viewable"], w
    r = client.get(f"{API}/documents/{d['id']}/working.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    pdf = PdfReader(io.BytesIO(r.content))
    text = pdf.pages[0].extract_text()
    for want in ("Rechnung", "RE-2026-0815", "Muster Armaturen GmbH", "Kugelventil DN25", "119,00", "DE02 1203 0000 0000 2020 51",
                 "Maßgeblich ist die XML-Datei", "maschinell von Docs"):
        assert want in text, want
    assert "machine-made" in (pdf.metadata.creator or "")
    assert client.get(f"{API}/documents/{d['id']}/original").content == CII  # the XML stays as it is
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"]}).status_code == 200
    part = next(p for p in smtp.sent[-1].walk() if p.get_filename())
    assert part.get_filename().endswith(".pdf") and "RE-2026-0815" in PdfReader(io.BytesIO(part.get_payload(decode=True))).pages[0].extract_text()
    assert client.post(f"{API}/documents/send-mail", json={"ids": [d["id"]], "to": ["buero@example.net"], "original": True}).status_code == 200
    assert next(p for p in smtp.sent[-1].walk() if p.get_filename()).get_payload(decode=True) == CII


def test_an_xml_einvoice_is_laid_out_at_once_when_viewed_before_the_job(client):
    from test_einvoice import UBL
    d = upload(client, "ubl.xml", UBL, "application/xml")
    r = client.get(f"{API}/documents/{d['id']}/working.pdf")
    assert r.status_code == 200 and r.headers["x-docs-working"] == "ready" and r.content.startswith(b"%PDF-")
    assert _get(client, d["id"])["from_einvoice"]


def test_the_invoice_layout_pages_labels_and_credit_notes():
    import copy

    from pypdf import PdfReader
    from test_einvoice import CII

    import werkbank_einvoice as lib
    from app import einvoice_pdf
    r = lib.read(CII, "x.xml")
    long = copy.deepcopy(r)
    long["lines"] = [dict(r["lines"][0], pos=str(i), text=f"Position {i} mit einer langen Bezeichnung, die umbricht, und noch mehr Text")
                     for i in range(1, 80)]
    pdf = PdfReader(io.BytesIO(einvoice_pdf.render(long)))
    assert len(pdf.pages) > 1 and "Seite 1 von" in pdf.pages[0].extract_text() and "Position 79" in pdf.pages[-1].extract_text()
    assert "Maßgeblich ist die XML-Datei" in pdf.pages[-1].extract_text()  # every page says what it is
    fr = copy.deepcopy(r)
    fr["seller"]["country"] = "FR"
    fr["type_code"] = "381"
    text = PdfReader(io.BytesIO(einvoice_pdf.render(fr))).pages[0].extract_text()
    assert "Avoir" in text and "Le fichier XML fait foi" in text
    assert "Invoice" in PdfReader(io.BytesIO(einvoice_pdf.render(r, lang="en"))).pages[0].extract_text()
