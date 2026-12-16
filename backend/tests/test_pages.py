"""Pages without changing the original (owner 2026-12-13: „und alles Offene dann auch noch umsetzen.“): rotation as a
display attribute (with the orientation detection's proposal), split and merge into new documents of copied pages (image
streams byte for byte), separator sheets for batch scans of a source, and the ASN from a label's QR code."""
import base64
import hashlib
import io

import pytest
from conftest import pdf_with_text, stand_in
from test_erp_link import erp  # noqa: F401  (fixture)

API = "/api/v1"


def upload(client, name, data, ctype="application/pdf"):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)}).json()
    assert r["added"], r
    return r["added"][0]


def scan_pdf(n: int = 3, words: str = "Seite") -> bytes:
    """A scan as scanners make it: one JPEG picture per page, no text layer."""
    from PIL import Image, ImageDraw
    imgs = []
    for i in range(n):
        im = Image.new("RGB", (620, 877), "white")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 60, 60), fill="black")  # a mark in the top left corner: shows how a page is turned
        d.text((80, 100 + 30 * i), f"{words} {i + 1}", fill="black")
        imgs.append(im)
    buf = io.BytesIO()
    imgs[0].save(buf, "PDF", save_all=True, append_images=imgs[1:], resolution=75)
    return buf.getvalue()


def image_streams(pdf: bytes) -> list[str]:
    """SHA-256 of every image stream's encoded bytes, page by page."""
    from pypdf import PdfReader
    out = []
    for p in PdfReader(io.BytesIO(pdf)).pages:
        for x in p["/Resources"]["/XObject"].values():
            out.append(hashlib.sha256(x.get_object()._data).hexdigest())
    return out


def original(client, d) -> bytes:
    main = next(f for f in d["files"] if f["role"] == "main")
    return client.get(f"{API}/files/{main['id']}").content


def dark_corner(webp: bytes) -> str:
    from PIL import Image
    im = Image.open(io.BytesIO(webp)).convert("L")
    w, h = im.size
    spots = {"tl": (3, 3), "tr": (w - 4, 3), "br": (w - 4, h - 4), "bl": (3, h - 4)}
    return next(k for k, xy in spots.items() if im.getpixel(xy) < 100)


# --- rotation ---------------------------------------------------------------------------------------------------

def test_rotation_turns_pictures_not_the_original(client):
    d = upload(client, "scan.pdf", scan_pdf(2))
    before = original(client, d)
    assert dark_corner(client.get(f"{API}/documents/{d['id']}/page/2?w=300").content) == "tl"
    r = client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 90, "1": 180}})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["rotation"] == {"2": 90, "1": 180}
    assert dark_corner(client.get(f"{API}/documents/{d['id']}/page/2?w=300&r=90").content) == "tr"
    assert dark_corner(client.get(f"{API}/documents/{d['id']}/page/1?w=300&r=180").content) == "br"
    assert dark_corner(client.get(f"{API}/documents/{d['id']}/thumbnail?r=180").content) == "br"  # made again for page 1
    png = base64.b64decode(client.get(f"{API}/documents/{d['id']}/page-image", params={"page": 2}).json()["png_base64"])
    from PIL import Image
    assert Image.open(io.BytesIO(png)).size[0] > Image.open(io.BytesIO(png)).size[1]  # turned for agents too
    assert original(client, x) == before  # the original, byte for byte
    assert client.get(f"{API}/documents", params={"status": "inbox"}).json()["items"][0]["rotation"] == {"2": 90, "1": 180}
    # back (what Undo does), bad input
    x = client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 0, "1": 0}}).json()
    assert x["rotation"] == {} and dark_corner(client.get(f"{API}/documents/{d['id']}/thumbnail").content) == "tl"
    assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 45}}).json()["code"] == "bad_angle"
    assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"9": 90}}).json()["code"] == "no_page"
    acts = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]]
    assert acts.count("rotate") == 2
    t = upload(client, "a.txt", b"nur Text", "text/plain")
    assert client.post(f"{API}/documents/{t['id']}/rotate", json={"pages": {"1": 90}}).json()["code"] == "no_pages"


@pytest.fixture()
def ocr(monkeypatch):
    """Tesseract as a stand-in: OSD says the page is upside down (sure), recognition answers per angle read."""
    from app import reading
    monkeypatch.setattr(reading.settings, "ocr", "tesseract")
    monkeypatch.setattr(reading, "engine", lambda: "tesseract")
    monkeypatch.setattr(reading, "osd_ready", lambda: True)
    seen = {"osd": 0, "ocr": []}
    found = {"turn": (180, 12.5)}

    def osd(png):
        seen["osd"] += 1
        return found["turn"]

    def recognize(png, langs=None):
        seen["ocr"].append(png)
        return "Stadtwerke Musterstadt Rechnung Nr. 4711 Gesamtbetrag 88,20 EUR zahlbar bis 15.01.2027 Kundennummer 12345"
    monkeypatch.setattr(reading, "orientation", stand_in(reading.orientation, osd))
    monkeypatch.setattr(reading, "recognize_image", stand_in(reading.recognize_image, recognize))
    return seen, found


def test_orientation_is_proposed_read_upright_and_taken_or_dismissed(client, ocr):
    seen, found = ocr
    d = upload(client, "kopfstand.pdf", scan_pdf(1))
    assert seen["osd"] == 1 and len(seen["ocr"]) == 1
    assert d["rotation_proposed"] == {"1": {"angle": 180, "confidence": 12.5}} and d["rotation"] == {}
    # taken: shown turned; the text was read upright already, so it is not read again
    x = client.post(f"{API}/documents/{d['id']}/rotate", json={"proposal": "accept"}).json()
    assert x["rotation"] == {"1": 180} and x["rotation_proposed"] == {} and len(seen["ocr"]) == 1
    # undo: the proposal is open again
    x = client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 0}}).json()
    assert x["rotation"] == {} and x["rotation_proposed"]["1"]["angle"] == 180
    assert len(seen["ocr"]) == 2  # turned away from the angle it was read at: read again (as now shown)
    x = client.post(f"{API}/documents/{d['id']}/rotate", json={"proposal": "dismiss"}).json()
    assert x["rotation_proposed"] == {} and x["rotation"] == {}
    x = client.post(f"{API}/documents/{d['id']}/rotate", json={"proposal": "restore"}).json()
    assert x["rotation_proposed"]["1"]["angle"] == 180
    # unsure: neither turned for reading nor proposed
    found["turn"] = (90, 1.2)
    y = upload(client, "schief.pdf", scan_pdf(1, "anders"))
    assert y["rotation_proposed"] == {}
    found["turn"] = None
    z = upload(client, "leer.pdf", scan_pdf(1, "leer"))
    assert z["rotation_proposed"] == {}


def test_osd_output_is_parsed(monkeypatch):
    from app import reading

    class Out:
        returncode = 0
        stdout = b"Page number: 0\nOrientation in degrees: 180\nRotate: 180\nOrientation confidence: 12.18\nScript: Latin\n"
    monkeypatch.setattr(reading.subprocess, "run", lambda *a, **k: Out())
    assert reading.orientation(b"png") == (180, 12.18)
    Out.returncode = 1
    assert reading.orientation(b"png") is None


# --- split and merge --------------------------------------------------------------------------------------------

def test_split_copies_pages_without_encoding_and_links_the_source(client):
    src = scan_pdf(3)
    d = upload(client, "stapel.pdf", src)
    client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"3": 270}})
    r = client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1, 2], [3]], "titles": ["Brief A"]})
    assert r.status_code == 200, r.text
    out = r.json()
    assert len(out["documents"]) == 2 and out["documents"][0]["title"] == "Brief A"
    a, b = (client.get(f"{API}/documents/{x['id']}").json() for x in out["documents"])
    pa, pb = original(client, a), original(client, b)
    assert image_streams(pa) + image_streams(pb) == image_streams(src)  # every image stream byte for byte
    from pypdf import PdfReader
    assert len(PdfReader(io.BytesIO(pa)).pages) == 2 and PdfReader(io.BytesIO(pb)).pages[0].get("/Rotate") == 270
    assert b["rotation"] == {}  # the turn is in the new file's page dictionary
    main = next(f for f in a["files"] if f["role"] == "main")
    assert main["derived"] == {"how": "split", "from": [{"document_id": d["id"], "file_id": next(f["id"] for f in d["files"] if f["role"] == "main"),
                                                         "sha256": hashlib.sha256(src).hexdigest(), "pages": [1, 2]}]}
    assert original(client, client.get(f"{API}/documents/{d['id']}").json()) == src
    assert client.get(f"{API}/documents/{d['id']}").json()["status"] == "filed" and a["status"] == "inbox" and a["source"] == "split"
    links = client.get(f"{API}/documents/{d['id']}/links").json()["items"]
    assert sorted(x["kind"] for x in links) == ["split_into", "split_into"]
    assert client.get(f"{API}/documents/{a['id']}/links").json()["items"][0]["kind"] == "split_from"
    acts = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]]
    assert "split" in acts
    bad = client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1, 2, 3]]}).json()
    assert bad["code"] == "nothing_to_split"
    assert client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[4]]}).json()["code"] == "no_page"
    assert client.post(f"{API}/documents/{d['id']}/split", json={"parts": []}).json()["code"] == "no_parts"


def jpeg(color="white", size=(300, 400)) -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG", dpi=(150, 150))
    return buf.getvalue()


def png(mode="RGB") -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new(mode, (200, 100), "white" if mode != "P" else 3).save(buf, "PNG")
    return buf.getvalue()


def test_merge_pdf_jpeg_png_into_a_new_document(client):
    pdf = scan_pdf(2)
    j, p = jpeg(), png()
    a = upload(client, "a.pdf", pdf)
    b = upload(client, "b.jpg", j, "image/jpeg")
    c = upload(client, "c.png", p, "image/png")
    r = client.post(f"{API}/documents/merge", json={"ids": [a["id"], b["id"], c["id"]], "title": "Alles zusammen"})
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["title"] == "Alles zusammen" and m["source"] == "merge"
    data = original(client, m)
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    assert len(reader.pages) == 4
    streams = image_streams(data)
    assert streams[:2] == image_streams(pdf) and streams[2] == hashlib.sha256(j).hexdigest()  # the JPEG itself is the stream
    for x in (a, b, c):
        assert original(client, client.get(f"{API}/documents/{x['id']}").json()) == original(client, x)
        assert client.get(f"{API}/documents/{x['id']}").json()["status"] == "filed"
    assert sorted(x["kind"] for x in client.get(f"{API}/documents/{m['id']}/links").json()["items"]) == ["merged_from"] * 3
    # chosen pages in a chosen order
    r = client.post(f"{API}/documents/merge", json={"ids": [a["id"], b["id"]], "pages": [{"id": b["id"], "page": 1}, {"id": a["id"], "page": 2}],
                                                    "file_sources": False}).json()
    assert len(PdfReader(io.BytesIO(original(client, r))).pages) == 2
    assert client.post(f"{API}/documents/merge", json={"ids": [a["id"]]}).json()["code"] == "no_parts"


def test_pages_that_cannot_be_copied_as_they_are(client):
    from app import pages
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(buf, "PNG")
    with pytest.raises(pages.NotCopyable):
        pages.png_pdf(buf.getvalue())
    pages.png_pdf(png("L"))
    pages.png_pdf(png("P"))
    g = io.BytesIO()
    Image.new("RGB", (10, 10)).save(g, "GIF")
    a = upload(client, "a.pdf", scan_pdf(1))
    b = upload(client, "b.gif", g.getvalue(), "image/gif")
    r = client.post(f"{API}/documents/merge", json={"ids": [a["id"], b["id"]]})
    assert r.status_code == 422 and r.json()["code"] == "not_copyable"


def test_assemble_in_the_sandbox_and_back():
    """The sandbox op gets the sources as one ZIP and the plan as JSON; the result is the same as in-process."""
    from app import pages, sandbox_server
    src = scan_pdf(2)
    body, plan = pages.pack([(src, "application/pdf"), (jpeg(), "image/jpeg")], [[(1, 0, 90), (0, 1, 0)]])
    out = sandbox_server.work("assemble", body, "", "application/zip", opt=plan)
    pdf = base64.b64decode(out["pdfs"][0])
    assert image_streams(pdf)[1] == image_streams(src)[1]
    codes = sandbox_server.work("codes", pages.separator_pdf("en")[0], "", "application/pdf", opt='{"max": 5, "scale": 1.5}')
    assert codes["codes"]["pages"] == [[pages.SEPARATOR], [pages.SEPARATOR]]


# --- separator sheets ---------------------------------------------------------------------------------------------

def batch_scan() -> bytes:
    """Letter A (2 pages), a separator sheet (front and back), letter B (1 page)."""
    from pypdf import PdfReader, PdfWriter
    from app import pages
    w = PdfWriter()
    for part in (pdf_with_text("Brief A Seite eins\nStadtwerke"), pdf_with_text("Brief A Seite zwei"), pages.separator_pdf("de")[0],
                 pdf_with_text("Brief B von der Versicherung")):
        for p in PdfReader(io.BytesIO(part)).pages:
            w.add_page(p)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_separator_sheet_pdf_in_seven_languages(client):
    from app import pages
    for lang in pages.SHEET_LANGS:
        r = client.get(f"{API}/paper/separator.pdf", params={"lang": lang})
        assert r.status_code == 200 and r.content.startswith(b"%PDF") and r.headers["content-type"] == "application/pdf"
        assert pages.read_codes(r.content, "application/pdf", 2, 1.5)["pages"] == [[pages.SEPARATOR]] * 2
    out = client.get(f"{API}/paper/separator-sheet", params={"lang": "zh"}).json()
    assert out["language"] == "en"  # without the Noto font the sheet is in English
    assert client.get(f"{API}/paper/separator-sheet", params={"lang": "fr"}).json()["filename"] == "docs-separator-fr.pdf"


def test_source_splits_batch_scans_only_when_switched_on(client, tmp_path):
    share = tmp_path / "consume" / "scanner"
    share.mkdir(parents=True)
    data = batch_scan()
    (share / "stapel.pdf").write_bytes(data)
    off = client.post(f"{API}/sources", json={"name": "Alt", "kind": "folder", "path": str(share), "after": "keep"}).json()
    assert off["separator_sheets"] is False
    assert client.post(f"{API}/sources/{off['id']}/run").json()["documents"] == 1  # off by default: one document
    client.delete(f"{API}/sources/{off['id']}")
    for d in client.get(f"{API}/documents").json()["items"]:
        client.delete(f"{API}/documents/{d['id']}")
    (share / "stapel2.pdf").write_bytes(data + b"\n%")  # another file (the first is stored already)
    (share / "stapel.pdf").unlink()
    on = client.post(f"{API}/sources", json={"name": "Zentral", "kind": "folder", "path": str(share), "separator_sheets": True,
                                             "tags": ["Scanner"]}).json()
    assert on["separator_sheets"] is True
    r = client.post(f"{API}/sources/{on['id']}/run").json()
    assert r["documents"] == 1 and r["failed"] == 0, r
    docs = client.get(f"{API}/documents", params={"tag": "Scanner"}).json()["items"]
    assert len(docs) == 2  # the two letters carry the source's tags; the batch scan is their source
    texts = sorted(client.get(f"{API}/documents/{x['id']}").json()["text"] or "" for x in docs)
    assert "Brief A Seite eins" in texts[0] and "Brief A Seite zwei" in texts[0] and "Brief B" in texts[1]
    from pypdf import PdfReader
    counts = sorted(len(PdfReader(io.BytesIO(original(client, client.get(f"{API}/documents/{x['id']}").json()))).pages) for x in docs)
    assert counts == [1, 2]  # the separator pages are not in them
    batch = [x for x in client.get(f"{API}/documents", params={"status": "filed"}).json()["items"] if x["title"].startswith("stapel2")]
    assert len(batch) == 1
    full = client.get(f"{API}/documents/{batch[0]['id']}").json()
    assert original(client, full) == data + b"\n%" and full["text"] is None
    assert [x["kind"] for x in client.get(f"{API}/documents/{batch[0]['id']}/links").json()["items"]] == ["split_into"] * 2
    assert all(next(f for f in client.get(f"{API}/documents/{x['id']}").json()["files"] if f["role"] == "main")["derived"]["how"] == "separator"
               for x in docs)


def test_split_at_separator_sheets_by_hand(client):
    d = upload(client, "stapel.pdf", batch_scan())
    out = client.post(f"{API}/documents/{d['id']}/split", json={"separators": True}).json()
    assert out["separator_pages"] == [3, 4] and len(out["documents"]) == 2
    plain = upload(client, "brief.pdf", scan_pdf(2))
    assert client.post(f"{API}/documents/{plain['id']}/split", json={"separators": True}).json()["code"] == "no_separators"


# --- ASN from the label's QR code -----------------------------------------------------------------------------------

def labelled(asn: int, words: str) -> bytes:
    """A page with an ASN label (the label sheet's QR code) and some text."""
    from pypdf import PdfReader, PdfWriter
    from app import paper
    label = PdfReader(io.BytesIO(paper.labels_pdf(paper.DEFAULTS, asn, 1, "avery-l4731"))).pages[0]
    w = PdfWriter()
    page = w.add_page(PdfReader(io.BytesIO(pdf_with_text(words))).pages[0])
    page.mediabox = label.mediabox  # A4, like the label sheet (the label sits at its top)
    page.merge_page(label)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_asn_from_the_qr_code_never_overwrites(client):
    d = upload(client, "a.pdf", labelled(42, "Kaufvertrag Auto"))
    assert d["asn"] == 42 and d["paper_location"]
    notes = [e["detail"].get("notes") for e in client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"] if e["action"] == "create"]
    assert any("QR code" in n for n in notes[0])
    # the same number on another document: a suggestion to check, not taken
    e = upload(client, "b.pdf", labelled(42, "Ein anderer Brief"))
    sug = e["suggestions"]["asn"]
    assert e["asn"] is None and {k: sug[k] for k in ("value", "source", "check", "conflict", "label")} == {
        "value": 42, "source": "qr", "check": "check", "conflict": "asn_taken", "label": "ASN 00042"}
    assert client.post(f"{API}/documents/{e['id']}/apply-suggestions", json={"keys": ["asn"]}).json()["code"] == "asn_taken"
    # a document with another ASN keeps it
    f = upload(client, "c.pdf", labelled(43, "Dritter Brief"))
    client.patch(f"{API}/documents/{f['id']}", json={"asn": 7})
    x = client.post(f"{API}/documents/{f['id']}/reread").json()
    assert x["asn"] == 7 and x["suggestions"]["asn"]["conflict"] == "asn_differs"
    x = client.post(f"{API}/documents/{f['id']}/apply-suggestions", json={"keys": ["asn"]}).json()
    assert x["asn"] == 43


def test_agents_split_merge_and_turn_directly_and_delete_nothing(client):
    """For an agent (MCP) split, merge and turn are writes that run (they create, they delete nothing); the originals
    stay; trashing one of them is still a proposal."""
    from app import db
    from app.commands import Context, run
    a = upload(client, "a.pdf", scan_pdf(2))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief"))
    with db.SessionLocal() as session:
        ctx = Context(session, "agent for me", "mcp")
        out = run(ctx, "document.split", {"id": a["id"], "parts": [[1], [2]]})
        assert len(out.documents) == 2
        merged = run(ctx, "document.merge", {"ids": [a["id"], b["id"]], "title": "Agent merge"})
        assert merged.title == "Agent merge"
        assert run(ctx, "document.rotate", {"id": b["id"], "pages": {1: 90}}).rotation == {"1": 90}
        assert run(ctx, "document.delete", {"id": a["id"]}).status == "open"  # still a proposal
    assert client.get(f"{API}/documents/{a['id']}").json()["deleted_at"] is None
    assert original(client, client.get(f"{API}/documents/{a['id']}").json()) == original(client, a)
    actors = {e["actor"] for e in client.get(f"{API}/audit", params={"document_id": a["id"]}).json()["items"] if e["action"] in ("split", "merged_into")}
    assert actors == {"agent for me"}


def test_central_scanner_batch_goes_to_each_recipient(client, people, tmp_path):
    """Shared inbox with separator sheets: each letter of the batch finds its own recipient; the batch scan stays in the
    shared inbox as their source (filed), out of every person's stack."""
    from pypdf import PdfReader, PdfWriter
    from app import pages
    from test_groups import login, titles
    from test_shared_inbox import ANNA, FAMILY
    login(client, "me")
    folder = tmp_path / "consume" / "scanner"
    folder.mkdir(parents=True)
    src = client.post(f"{API}/sources", json={"name": "Scanner", "kind": "folder", "path": str(folder), "shared_inbox": True,
                                              "separator_sheets": True}).json()
    w = PdfWriter()
    for part in (pdf_with_text(ANNA), pages.separator_pdf("de")[0], pdf_with_text(FAMILY.format(n=7))):
        for p in PdfReader(io.BytesIO(part)).pages:
            w.add_page(p)
    buf = io.BytesIO()
    w.write(buf)
    (folder / "stapel.pdf").write_bytes(buf.getvalue())
    r = client.post(f"{API}/sources/{src['id']}/run").json()
    assert r["documents"] == 1 and r["failed"] == 0, r
    sp = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    waiting = client.get(f"{API}/documents", params={"space_id": sp}).json()["items"]
    assert sorted(d["status"] for d in waiting) == ["filed", "inbox"]  # the batch (filed) and the unsure letter
    assert titles(client) == []
    login(client, "anna")
    mine = client.get(f"{API}/documents").json()["items"]
    assert len(mine) == 1 and "4711" in (client.get(f"{API}/documents/{mine[0]['id']}").json()["text"] or "")
    assert next(f for f in client.get(f"{API}/documents/{mine[0]['id']}").json()["files"] if f["role"] == "main")["derived"]["how"] == "separator"


# --- merge: values carried over, conflicts, sources to the trash and undo (owner 2026-12-13: „Ja, beides ergänzen") ---

def _merge(client, ids, **kw):
    return client.post(f"{API}/documents/merge", json={"ids": ids, **kw})


def test_merge_carries_what_the_sources_agree_on_and_asks_where_they_differ(client):
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    client.post(f"{API}/fields", json={"name": "Vertragsnummer", "type": "text"})
    client.patch(f"{API}/documents/{a['id']}", json={"doc_type": "invoice", "correspondent": "Stadtwerke", "doc_date": "2026-12-01",
                                                     "amount": 84.2, "currency": "EUR", "asn": 17})
    client.patch(f"{API}/documents/{b['id']}", json={"doc_type": "invoice", "correspondent": "Stadtwerke Musterstadt", "amount": 12, "currency": "CHF"})
    client.post(f"{API}/documents/{a['id']}/tags", json={"add": ["Strom"]})
    client.post(f"{API}/documents/{b['id']}/tags", json={"add": ["Haus", "Strom"]})
    client.post(f"{API}/documents/{b['id']}/fields", json={"values": {"Vertragsnummer": "KV-1"}})
    pre = _merge(client, [a["id"], b["id"]], dry_run=True).json()
    assert pre["state"] == "preview" and pre["id"] == ""
    carry = {c["key"]: c["value"] for c in pre["carry"]}
    assert carry == {"tag:Strom": "Strom", "tag:Haus": "Haus", "doc_type": "invoice", "doc_date": "2026-12-01", "custom:Vertragsnummer": "KV-1",
                     "asn": "ASN 00017"}
    conf = {c["key"]: c["options"] for c in pre["conflicts"]}
    assert set(conf) == {"correspondent", "amount"}  # two currencies are two values: never added, never mixed
    assert [o["value"] for o in conf["amount"]] == ["84.20 EUR", "12.00 CHF"]
    assert client.get(f"{API}/documents/{a['id']}").json()["asn"] == 17  # a preview changes nothing
    r = _merge(client, [a["id"], b["id"]], choose={"correspondent": b["id"]})
    assert r.status_code == 409 and r.json()["code"] == "conflicts" and r.json()["keys"] == ["amount"]
    assert _merge(client, [a["id"], b["id"]], choose={"correspondent": b["id"], "amount": "x"}).json()["code"] == "conflicts"
    m = _merge(client, [a["id"], b["id"]], choose={"correspondent": b["id"], "amount": a["id"]}).json()
    assert m["state"] == "done" and (m["doc_type"], m["correspondent"], m["amount"], m["currency"]) == ("invoice", "Stadtwerke Musterstadt", 84.2, "EUR")
    assert m["doc_date"] == "2026-12-01" and {t["name"] for t in m["tags"]} >= {"Strom", "Haus"} and m["asn"] == 17
    assert [c["value"] for c in m["custom_fields"] if c["name"] == "Vertragsnummer"] == ["KV-1"]
    assert client.get(f"{API}/documents/{a['id']}").json()["asn"] is None  # the paper's number went to the new document
    m2 = _merge(client, [b["id"], a["id"]], choose={"correspondent": "none", "amount": "none"}).json()  # another order: another file
    assert m2["correspondent"] is None and m2["amount"] is None and m2["asn"] is None  # nobody has an ASN any more


def test_merge_with_the_sources_to_the_trash_and_undo(client):
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    client.patch(f"{API}/documents/{a['id']}", json={"asn": 5})
    assert client.get(f"{API}/documents/{a['id']}").json()["status"] == "inbox"
    m = _merge(client, [a["id"], b["id"]], trash_sources=True).json()
    assert m["trashed"] == [a["id"], b["id"]] and m["asn"] == 5
    for x in (a, b):
        assert client.get(f"{API}/documents/{x['id']}").json()["deleted_at"] is not None
    hist = [h["action"] for h in client.get(f"{API}/audit", params={"document_id": a["id"]}).json()["items"]]
    assert "trash" in hist and "merged_into" in hist
    back = _merge(client, [], undo=m["id"])
    assert back.status_code == 200 and back.json()["state"] == "undone" and back.json()["deleted_at"] is not None
    for x in (a, b):
        d = client.get(f"{API}/documents/{x['id']}").json()
        assert d["deleted_at"] is None and d["status"] == "inbox"
    assert client.get(f"{API}/documents/{a['id']}").json()["asn"] == 5
    assert _merge(client, [], undo=m["id"]).json()["code"] == "not_undoable"
    assert "merge_undone" in [h["action"] for h in client.get(f"{API}/audit", params={"document_id": b["id"]}).json()["items"]]


def test_an_agent_merges_directly_but_trashing_the_sources_is_a_proposal(client):
    from app import db
    from app.commands import Context, run
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    with db.SessionLocal() as s:
        ctx = Context(s, "agent", "mcp")
        out = run(ctx, "document.merge", {"ids": [a["id"], b["id"]], "trash_sources": True})
        assert out.command == "document.merge" and out.status == "open"
    for x in (a, b):
        assert client.get(f"{API}/documents/{x['id']}").json()["deleted_at"] is None
    prop = client.get(f"{API}/proposals").json()["items"][0]
    done = client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": True}).json()
    assert done["status"] == "done" and client.get(f"{API}/documents/{a['id']}").json()["deleted_at"] is not None


def test_merge_of_an_erp_document_stays_refused(client, erp):  # noqa: F811
    from test_erp_link import app_upload
    from test_groups import login
    a = app_upload(client, "a.pdf", scan_pdf(1, "ERP A"), ref="PD-A", ctype="application/pdf").json()
    erp.allow.add(("anna", "purchase_doc:PD-A"))
    login(client, "anna")
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    for kw in ({}, {"dry_run": True}, {"trash_sources": True}):
        assert _merge(client, [a["id"], b["id"]], **kw).json()["code"] == "app_owned"
    assert client.get(f"{API}/documents/{a['id']}").json()["deleted_at"] is None


def test_merge_follows_the_objects_by_tag_and_leaves_confirmed_costs_alone(client):
    from test_objects import _cost, _doc, _kinds
    house = client.post(f"{API}/objects", json={"name": "Haus Gartenweg", "kind_id": _kinds(client)["property"]["id"]}).json()
    a = _doc(client, "strom-1.pdf", "Stadtwerke\nStromrechnung Seite 1\nGesamtbetrag 1.200,00 EUR", house["tag"], "2026-07-10", 1200)
    b = upload(client, "strom-2.pdf", scan_pdf(1, "Seite 2"))
    c = _cost(client.get(f"{API}/objects/{house['id']}").json(), a["id"])
    assert client.post(f"{API}/object-costs/{c['id']}", json={"state": "confirmed"}).json()["state"] == "confirmed"
    m = _merge(client, [a["id"], b["id"]]).json()
    assert house["tag"] in {t["name"] for t in m["tags"]} and m["amount"] == 1200
    got = client.get(f"{API}/objects/{house['id']}").json()
    assert _cost(got, m["id"])["state"] == "proposed" and _cost(got, a["id"])["state"] == "confirmed"


def test_page_picture_as_wide_as_an_8k_screen_needs():
    """A page at full height on an 8K screen needs about 4000 px across (owner 2026-12-16: „auch am 8K bildschirm?“);
    the server renders up to PAGE_MAX_WIDTH and never more."""
    from PIL import Image
    from app import reading
    pdf = pdf_with_text("Scharf auf jedem Bildschirm")
    for asked, want in ((1200, 1200), (4000, reading.PAGE_MAX_WIDTH), (9000, reading.PAGE_MAX_WIDTH)):
        w = Image.open(io.BytesIO(reading.page_webp(pdf, "application/pdf", 1, asked))).width
        assert abs(w - want) <= 2, (asked, w)
