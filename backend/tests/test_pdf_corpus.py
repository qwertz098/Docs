"""Findings of the robustness run against PDF test collections (scripts/pdf_corpus.py, docs/plans/pdf-korpus-test.md).
The collections' files are not in the repository; each finding is rebuilt here from a file of its own."""
import io

import pytest
from conftest import pdf_with_text


def _without_trailer(pdf: bytes) -> bytes:
    """The same PDF without cross-reference table, trailer and startxref: pypdf gives up ("startxref not found"),
    PDFium repairs it (as pdf.js test issue19800.pdf)."""
    return pdf[: pdf.rindex(b"xref\n")]


def test_a_pdf_pypdf_cannot_open_is_read_with_pdfium(monkeypatch):
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    from app import reading
    damaged = _without_trailer(pdf_with_text("Stadtwerke Rechnung 4711\nGesamtbetrag 88,20 EUR"))
    with pytest.raises(PdfReadError):
        PdfReader(io.BytesIO(damaged))
    monkeypatch.setattr(reading, "engine", lambda: "off")
    r = reading.read(damaged, "rechnung.pdf", "application/pdf")
    assert "Rechnung 4711" in r["text"] and r["source"] == "textlayer" and r["pages"] == 1, r


def test_a_damaged_pdf_is_stored_with_its_text(client):
    from test_core import API, upload
    d = upload(client, "rechnung.pdf", _without_trailer(pdf_with_text("Stadtwerke Rechnung 4711")))
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert "Rechnung 4711" in (full["text"] or "")


def test_a_file_pdfium_cannot_open_either_is_stored_without_text(monkeypatch):
    from app import reading
    monkeypatch.setattr(reading, "engine", lambda: "off")
    r = reading.read(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog", "kaputt.pdf", "application/pdf")
    assert r["text"] == "" and r["source"] == "none" and "cannot be read" in r["notes"][0]


def _pdf(objs: list[bytes]) -> bytes:
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.7\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets))
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


def filled_form() -> bytes:
    """A form with a text field filled in, a ticked box, an unticked one and an empty field; the page itself carries the
    printed form only."""
    content = b"BT /F1 12 Tf 72 740 Td (Antrag auf Erstattung - Name:) Tj ET"
    return _pdf([
        b"<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [6 0 R 7 0 R 8 0 R 9 0 R] >> >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> "
        b"/Annots [6 0 R 7 0 R 8 0 R 9 0 R] >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (kunde) /TU (Name des Antragstellers) /V (Erika Mustermann) "
        b"/Rect [72 700 300 720] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Btn /T (bezahlt) /V /Yes /AS /Yes /Rect [72 670 84 682] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Btn /T (storniert) /V /Off /AS /Off /Rect [72 650 84 662] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (bemerkung) /Rect [72 620 300 640] /P 3 0 R >>",
    ])


def test_the_values_of_a_filled_form_are_read_with_the_text(monkeypatch):
    from app import reading
    monkeypatch.setattr(reading, "engine", lambda: "off")
    r = reading.read(filled_form(), "antrag.pdf", "application/pdf")
    assert "Antrag auf Erstattung" in r["text"], r
    assert "Name des Antragstellers: Erika Mustermann" in r["text"] and "bezahlt: Yes" in r["text"], r["text"]
    assert "storniert" not in r["text"] and "bemerkung" not in r["text"]
    assert r["text"].index("Antrag") < r["text"].index("Erika")  # after the pages: where each page starts stays the same
    assert r["prints"]["starts"] == [0]


def test_a_filled_form_is_found_by_what_was_entered_and_stays_bit_for_bit(client):
    import hashlib

    from test_core import API, upload
    data = filled_form()
    d = upload(client, "antrag.pdf", data)
    found = client.get(f"{API}/documents", params={"q": "Mustermann"}).json()
    assert d["id"] in [x["id"] for x in found.get("items", found if isinstance(found, list) else [])]
    assert hashlib.sha256(client.get(f"{API}/documents/{d['id']}/original").content).hexdigest() == hashlib.sha256(data).hexdigest()


def _page_doc(catalog_extra: bytes = b"", page_extra: bytes = b"", more: list[bytes] | None = None) -> bytes:
    """A one-page PDF; `more` are objects 5, 6, … (4 is the page's content)."""
    content = b"BT /F1 12 Tf 72 740 Td (Bericht) Tj ET"
    return _pdf([b"<< /Type /Catalog /Pages 2 0 R " + catalog_extra + b">>",
                 b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                 b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R " + page_extra + b">>",
                 b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream", *(more or [])])


def _file_stream(body: bytes) -> bytes:
    # an embedded file stream without /Type /EmbeddedFile (the key is optional)
    return b"<< /Subtype /application#2Fpdf /Length %d >>\nstream\n" % len(body) + body + b"\nendstream"


def test_an_embedded_file_without_its_type_key_goes_to_the_quarantine():
    from app import filecheck
    inner = b"%PDF-1.4 << /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >>"
    portfolio = _page_doc(b"/Collection << /Type /Collection >> /Names << /EmbeddedFiles << /Names [(a.pdf) 5 0 R] >> >> ",
                          more=[b"<< /Type /Filespec /F (a.pdf) /EF << /F 6 0 R >> >>", _file_stream(inner)])
    r = filecheck.check(portfolio, "mappe.pdf", "application/pdf")
    assert r.status == filecheck.SUSPICIOUS and "PDF contains embedded files." in r.reasons, r.as_dict()
    # a file attachment on a page: only /EF says there is a file
    annot = _page_doc(page_extra=b"/Annots [5 0 R] ",
                      more=[b"<< /Type /Annot /Subtype /FileAttachment /Rect [0 0 10 10] /FS << /F (x.exe) /EF << /F 6 0 R >> >> >>",
                            _file_stream(b"MZ")])
    assert filecheck.check(annot, "anhang.pdf", "application/pdf").status == filecheck.SUSPICIOUS


def test_an_einvoice_xml_and_the_usage_rights_of_a_form_stay_clean():
    from app import filecheck
    xml = b"<rsm:CrossIndustryInvoice/>"
    einvoice = _page_doc(b"/Names << /EmbeddedFiles << /Names [(factur-x.xml) 5 0 R] >> >> /AF [5 0 R] ",
                         more=[b"<< /Type /Filespec /F (factur-x.xml) /UF (factur-x.xml) /AFRelationship /Data /EF << /F 6 0 R >> >>",
                               b"<< /Type /EmbeddedFile /Subtype /text#2Fxml /Length %d >>\nstream\n" % len(xml) + xml + b"\nendstream"])
    r = filecheck.check(einvoice, "rechnung.pdf", "application/pdf")
    assert r.status == filecheck.CLEAN and any("electronic invoice" in f for f in r.findings), r.as_dict()
    # a Reader-enabled form names /EF among its usage rights: no file is embedded
    rights = _page_doc(b"/Perms << /UR3 << /Type /Sig /Reference [<< /TransformParams << /Form [/Add /Delete] "
                       b"/EF [/Create /Delete /Import /Modify] >> >>] >> >> ")
    assert filecheck.check(rights, "formular.pdf", "application/pdf").status == filecheck.CLEAN


def test_a_3d_model_goes_to_the_quarantine_only_with_a_script():
    from app import filecheck
    model = b"PRC"
    plain = _page_doc(page_extra=b"/Annots [5 0 R] ",
                      more=[b"<< /Type /Annot /Subtype /3D /Rect [0 0 100 100] /3DD 6 0 R >>",
                            b"<< /Type /3D /Subtype /PRC /Length %d >>\nstream\n" % len(model) + model + b"\nendstream"])
    assert filecheck.check(plain, "teil.pdf", "application/pdf").status == filecheck.CLEAN  # PDF/A-4e allows 3D
    scripted = _page_doc(page_extra=b"/Annots [5 0 R] ",
                         more=[b"<< /Type /Annot /Subtype /3D /Rect [0 0 100 100] /3DD 6 0 R >>",
                               b"<< /Type /3D /Subtype /U3D /OnInstantiate 7 0 R /Length %d >>\nstream\n" % len(model) + model + b"\nendstream",
                               b"<< /Length 4 >>\nstream\nx=1;\nendstream"])
    r = filecheck.check(scripted, "teil.pdf", "application/pdf")
    assert r.status == filecheck.SUSPICIOUS and "PDF contains a 3D model with a script." in r.reasons
