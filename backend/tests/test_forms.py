"""Filling in PDF forms (owner 2026-12-15: „ausfüllen schon umgesetzt?“ – „dann pdf formular“): the filled copy is the
document's next version, the empty form stays as the version before, bit for bit."""
import hashlib
import io

from test_pages import API, upload
from test_pdf_corpus import _pdf


def empty_form() -> bytes:
    """A form to fill in: a text field, a box with its appearances, a drop-down, a read-only field and a signature."""
    content = b"BT /F1 12 Tf 72 740 Td (Antrag auf Erstattung) Tj ET"
    box = b"<< /Length 0 >>\nstream\n\nendstream"
    return _pdf([
        b"<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [6 0 R 7 0 R 8 0 R 9 0 R 12 0 R] /DA (/Helv 0 Tf 0 g) "
        b"/DR << /Font << /Helv 5 0 R >> >> >> >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> "
        b"/Annots [6 0 R 7 0 R 8 0 R 9 0 R 12 0 R] >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (name) /TU (Name) /DA (/Helv 10 Tf 0 g) /MaxLen 40 /Rect [72 700 300 720] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Btn /T (konto) /TU (Konto vorhanden) /V /Off /AS /Off "
        b"/AP << /N << /Ja 10 0 R /Off 11 0 R >> >> /Rect [72 670 84 682] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Ch /Ff 131072 /T (art) /TU (Art) /Opt [(Brille) (Zahn) (Kur)] /DA (/Helv 10 Tf 0 g) "
        b"/Rect [72 640 300 660] /P 3 0 R >>",
        b"<< /Type /Annot /Subtype /Widget /FT /Tx /Ff 1 /T (nummer) /V (A-17) /Rect [72 610 300 630] /P 3 0 R >>",
        box,
        box,
        b"<< /Type /Annot /Subtype /Widget /FT /Sig /T (unterschrift) /Rect [72 560 300 600] /P 3 0 R >>",
    ])


def test_the_form_lists_its_fields(client):
    d = upload(client, "antrag.pdf", empty_form())
    assert client.get(f"{API}/documents/{d['id']}").json()["form_fields"] == 3  # name, box, drop-down
    f = client.get(f"{API}/documents/{d['id']}/form").json()
    by = {x["name"]: x for x in f["fields"]}
    assert set(by) == {"name", "konto", "art", "nummer", "unterschrift"} and f["version"] == 1
    assert by["name"]["type"] == "text" and by["name"]["max_len"] == 40 and by["name"]["label"] == "Name"
    assert by["konto"]["type"] == "checkbox" and by["konto"]["options"] == ["Ja"] and by["konto"]["value"] == ""
    assert by["art"]["type"] == "choice" and by["art"]["options"] == ["Brille", "Zahn", "Kur"] and by["art"]["combo"]
    assert by["nummer"]["readonly"] and by["nummer"]["value"] == "A-17" and by["unterschrift"]["readonly"]


def test_filling_in_makes_a_new_version_and_keeps_the_empty_form(client):
    from pypdf import PdfReader
    data = empty_form()
    d = upload(client, "antrag.pdf", data)
    out = client.post(f"{API}/documents/{d['id']}/form", json={"values": {"name": "Erika Mustermann", "konto": True, "art": "Zahn"}})
    assert out.status_code == 200, out.text
    doc = out.json()
    mains = sorted((f for f in doc["files"] if f["role"] == "main"), key=lambda f: f["version"])
    assert [f["version"] for f in mains] == [1, 2] and mains[1]["derived"]["how"] == "form"
    assert mains[1]["filename"] == "antrag (filled in).pdf"
    assert client.get(f"{API}/files/{mains[0]['id']}").content == data  # the empty form, bit for bit
    assert hashlib.sha256(data).hexdigest() == mains[0]["sha256"]
    filled = PdfReader(io.BytesIO(client.get(f"{API}/files/{mains[1]['id']}").content))
    vals = {k: v.get("/V") for k, v in filled.get_fields().items()}
    assert vals["name"] == "Erika Mustermann" and vals["konto"] == "/Ja" and vals["art"] == "Zahn"
    assert "Erika Mustermann" in (doc["text"] or "")  # found by what was entered
    again = client.get(f"{API}/documents/{d['id']}/form").json()
    assert again["version"] == 2 and {x["name"]: x["value"] for x in again["fields"]}["konto"] == "Ja"
    hist = [h["action"] for h in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]]
    assert "form_filled" in hist


def test_values_that_do_not_fit_are_refused(client):
    d = upload(client, "antrag.pdf", empty_form())
    for values, word in (({"nummer": "B-1"}, "read-only"), ({"name": "x" * 41}, "at most 40"), ({"nope": "1"}, "No such field"),
                         ({"konto": "Vielleicht"}, "no such choice")):
        r = client.post(f"{API}/documents/{d['id']}/form", json={"values": values})
        assert r.status_code == 422 and r.json()["code"] == "form_value" and word in r.json()["detail"], (values, r.json())
    assert client.post(f"{API}/documents/{d['id']}/form", json={"values": {}}).json()["code"] == "nothing_filled"
    other = upload(client, "a.png", _png(), "image/png")
    assert client.get(f"{API}/documents/{other['id']}/form").json()["code"] == "no_form"


def _png() -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(buf, "PNG")
    return buf.getvalue()


def test_a_drop_down_writes_its_export_value_and_shows_its_label(client):
    """Fable review 2026-12-15 (9): /Opt [[(AT) (Oesterreich)]] offers Oesterreich and writes AT."""
    from app import pdfforms
    pdf = empty_form().replace(b"/Opt [(Brille) (Zahn) (Kur)]", b"/Opt [[(AT) (Oesterreich)] [(DE) (Deutschland)]] /V (DE)")
    f = next(x for x in pdfforms.fields_of(pdf)["fields"] if x["name"] == "art")
    assert f["options"] == ["AT", "DE"] and f["option_labels"] == ["Oesterreich", "Deutschland"] and f["value"] == "DE"
    out = pdfforms.fields_of(pdfforms.fill(pdf, {"art": "AT"}))
    assert next(x for x in out["fields"] if x["name"] == "art")["value"] == "AT"


def test_each_field_says_where_it_is_on_the_page_as_shown():
    """Owner 2026-12-16 („alle drei bauen“): the form dialog marks the fields on the page picture."""
    from app import pdfforms
    f = {x["name"]: x for x in pdfforms.fields_of(empty_form())["fields"]}
    assert f["name"]["boxes"] == [{"page": 1, "rect": [0.1176, 0.0909, 0.3725, 0.0253], "state": None}]
    assert f["konto"]["boxes"][0]["state"] == "Ja"
    # a page shown turned by 90°: the mark turns with it (left edge of the field → top of the picture)
    turned = empty_form().replace(b"/MediaBox [0 0 612 792]", b"/MediaBox [0 0 612 792] /Rotate 90")
    left, top, width, height = {x["name"]: x for x in pdfforms.fields_of(turned)["fields"]}["name"]["boxes"][0]["rect"]
    assert abs(top - 0.1176) < 0.001 and abs(height - 0.3725) < 0.001 and width < height
