"""Pages, part two (owner 2026-12-15: „Seiten per Ziehen umsortieren. Einzelne Seiten löschen. Seiten aus mehreren
Dokumenten frei mischen.“ – „A4 QR CODE ASN blätter? Zweiseitig? Leerseitenerkennung und verwerfen?“): a new document
of chosen pages in any order (the original unchanged), ASN sheets (a separator sheet that numbers the next document)
and blank pages left out of copied pages."""
import io

from conftest import pdf_with_text
from test_pages import API, original, upload

PDF = "application/pdf"


def _pages(data: bytes) -> int:
    from pypdf import PdfReader
    return len(PdfReader(io.BytesIO(data)).pages)


def _join(*parts: bytes) -> bytes:
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    for part in parts:
        for p in PdfReader(io.BytesIO(part)).pages:
            w.add_page(p)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def blank_page() -> bytes:
    """An empty scanned page (the back of a sheet): a white picture, no text layer."""
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (620, 877), "white").save(buf, "PDF", resolution=75)
    return buf.getvalue()


def _text(client, d) -> str:
    return client.get(f"{API}/documents/{d['id']}").json()["text"] or ""


# --- the plan of a batch scan --------------------------------------------------------------------------------------

def test_batch_parts_sheets_asn_and_blank_pages():
    from app.pages import SEPARATOR, batch_parts
    sep, asn = [SEPARATOR], [f"{SEPARATOR}:ASN00007"]
    # letter, sheet (both sides), letter: as before
    b = batch_parts([[], [], sep, sep, []])
    assert b is not None and (b.parts, b.sheets, b.asn, b.blank) == ([[1, 2], [5]], [3, 4], [None, None], [])
    # an ASN sheet printed on one side: its blank back is left out, the letter after it gets the number
    b = batch_parts([[], asn, [], [], []], blanks={3})
    assert b is not None and (b.parts, b.asn, b.blank) == ([[1], [4, 5]], [None, "ASN00007"], [3])
    # a blank page inside a letter stays unless asked; a run of blank pages only is never a document
    b = batch_parts([[], [], [], sep, [], []], blanks={2, 5, 6})
    assert b is not None and (b.parts, b.blank) == ([[1, 2, 3]], [5, 6])
    b = batch_parts([[], [], [], sep, [], []], blanks={2, 5, 6}, drop_blank=True)
    assert b is not None and (b.parts, b.blank) == ([[1, 3]], [2, 5, 6])
    # only blank pages to leave out, no sheet
    b = batch_parts([], blanks={2, 4}, drop_blank=True, count=4)
    assert b is not None and (b.parts, b.sheets, b.blank) == ([[1, 3]], [], [2, 4])
    assert batch_parts([[], []]) is None and batch_parts([], blanks={1}, count=2) is None


# --- ASN sheets ----------------------------------------------------------------------------------------------------

def test_asn_sheets_carry_their_number_on_both_sides_and_count_as_printed(client):
    from app import pages
    r = client.get(f"{API}/paper/asn-sheets.pdf", params={"count": 2, "lang": "de"})
    assert r.status_code == 200 and r.headers["content-type"] == PDF and "asn-sheets-00001-00002" in r.headers["content-disposition"]
    assert pages.read_codes(r.content, PDF, 4, 1.5)["pages"] == [[f"{pages.ASN_SHEET}ASN00001"]] * 2 + [[f"{pages.ASN_SHEET}ASN00002"]] * 2
    d = upload(client, "vertrag.pdf", pdf_with_text("Kaufvertrag"))
    assert client.post(f"{API}/documents/{d['id']}/asn", json={"asn": 7}).json()["asn"] == 7
    client.patch(f"{API}/documents/{d['id']}", json={"clear": ["asn"]})
    rng = next(x for x in client.get(f"{API}/paper/ranges").json()["items"] if x["default"])
    body = {k: rng[k] for k in ("id", "name", "prefix", "separator", "digits")}
    r = client.post(f"{API}/paper/ranges", json={**body, "next_number": 1})
    assert r.status_code == 409 and r.json()["next_number"] == 3  # like printed labels: 1 and 2 are on paper, never given again
    for lang in pages.SHEET_LANGS:  # every language makes a sheet (zh, ja in English without the Noto font)
        assert client.get(f"{API}/paper/asn-sheets.pdf", params={"count": 1, "lang": lang}).content.startswith(b"%PDF")


def test_an_asn_sheet_in_front_of_a_document_gives_it_the_number(client):
    from app import pages
    sheet = pages.asn_sheets_pdf("de", [("ASN 00005", "")])[0]
    d = upload(client, "vertrag.pdf", _join(sheet, pdf_with_text("Mietvertrag Wohnung")))
    assert d["asn"] == 5  # read from the first page, as a label's QR code


def test_a_source_splits_at_asn_sheets_and_leaves_out_their_blank_back(client, tmp_path):
    from app import pages
    share = tmp_path / "consume" / "scanner"
    share.mkdir(parents=True)
    sheet = pages.asn_sheets_pdf("de", [("ASN 00009", "")])[0]
    front = _join(*[sheet][:1])
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    w.add_page(PdfReader(io.BytesIO(front)).pages[0])  # printed on one side: the front only, then its blank back
    buf = io.BytesIO()
    w.write(buf)
    data = _join(pdf_with_text("Brief der Stadtwerke"), buf.getvalue(), blank_page(), pdf_with_text("Kaufvertrag Auto Seite 1"),
                 pdf_with_text("Kaufvertrag Auto Seite 2"))
    (share / "stapel.pdf").write_bytes(data)
    src = client.post(f"{API}/sources", json={"name": "Zentral", "kind": "folder", "path": str(share), "separator_sheets": True,
                                              "tags": ["Scanner"]}).json()
    assert client.post(f"{API}/sources/{src['id']}/run").json()["failed"] == 0
    docs = client.get(f"{API}/documents", params={"tag": "Scanner"}).json()["items"]
    assert len(docs) == 2
    car = next(x for x in docs if "Kaufvertrag" in _text(client, x))
    other = next(x for x in docs if x["id"] != car["id"])
    assert car["asn"] == 9 and other["asn"] is None
    assert _pages(original(client, client.get(f"{API}/documents/{car['id']}").json())) == 2  # neither the sheet nor its back


def test_a_source_leaves_out_blank_pages_only_when_asked(client, tmp_path):
    share = tmp_path / "consume" / "scanner"
    share.mkdir(parents=True)
    data = _join(pdf_with_text("Rechnung Seite 1"), blank_page(), pdf_with_text("Rechnung Seite 2"), blank_page())
    (share / "duplex.pdf").write_bytes(data)
    src = client.post(f"{API}/sources", json={"name": "Duplex", "kind": "folder", "path": str(share), "after": "keep",
                                              "drop_blank_pages": True, "tags": ["Duplex"]}).json()
    assert src["drop_blank_pages"] is True and src["separator_sheets"] is False
    assert client.post(f"{API}/sources/{src['id']}/run").json()["failed"] == 0
    docs = client.get(f"{API}/documents", params={"tag": "Duplex"}).json()["items"]
    assert len(docs) == 1
    new = client.get(f"{API}/documents/{docs[0]['id']}").json()
    assert _pages(original(client, new)) == 2 and next(f for f in new["files"] if f["role"] == "main")["derived"]["how"] == "blank"
    scan = [x for x in client.get(f"{API}/documents", params={"status": "filed"}).json()["items"] if x["title"].startswith("duplex")]
    assert len(scan) == 1 and original(client, client.get(f"{API}/documents/{scan[0]['id']}").json()) == data  # unchanged


def test_the_document_says_which_pages_are_blank(client):
    d = upload(client, "duplex.pdf", _join(pdf_with_text("Brief Seite 1"), blank_page(), pdf_with_text("Brief Seite 2")))
    assert client.get(f"{API}/documents/{d['id']}").json()["blank_pages"] == [2]


# --- a new document of chosen pages --------------------------------------------------------------------------------

def test_pages_of_one_document_in_another_order_or_left_out(client):
    data = _join(*(pdf_with_text(f"Seite {w}") for w in ("eins", "zwei", "drei")))
    d = upload(client, "brief.pdf", data)
    client.patch(f"{API}/documents/{d['id']}", json={"note": "wichtig"})
    pick = lambda *ns: [{"id": d["id"], "page": n} for n in ns]  # noqa: E731
    assert client.post(f"{API}/documents/merge", json={"ids": [d["id"]], "pages": pick(1, 2, 3)}).json()["code"] == "nothing_to_split"
    new = client.post(f"{API}/documents/merge", json={"ids": [d["id"]], "pages": pick(3, 1)}).json()
    assert new["id"] and new["note"] == "wichtig"  # a copy that keeps what the document had
    text = _text(client, new)
    assert text.index("Seite drei") < text.index("Seite eins") and "Seite zwei" not in text
    assert _pages(original(client, new)) == 2
    assert original(client, client.get(f"{API}/documents/{d['id']}").json()) == data  # the original is unchanged


def test_pages_of_several_documents_mixed(client):
    a = upload(client, "a.pdf", _join(pdf_with_text("Anna eins"), pdf_with_text("Anna zwei")))
    b = upload(client, "b.pdf", _join(pdf_with_text("Bernd eins"), pdf_with_text("Bernd zwei")))
    pages = [{"id": b["id"], "page": 2}, {"id": a["id"], "page": 1}, {"id": b["id"], "page": 1}]
    new = client.post(f"{API}/documents/merge", json={"ids": [a["id"], b["id"]], "pages": pages}).json()
    text = _text(client, new)
    assert text.index("Bernd zwei") < text.index("Anna eins") < text.index("Bernd eins") and "Anna zwei" not in text


# --- several originals in one document (owner 2026-12-15: „ja ein dikument kann mehrer originale haben“) -------------

def test_merge_takes_the_originals_into_one_document_and_undo_separates_them(client):
    import hashlib
    datas = [pdf_with_text(f"Teil {w}") for w in ("eins", "zwei", "drei")]
    docs = [upload(client, f"{n}.pdf", x) for n, x in enumerate(datas)]
    ids = [d["id"] for d in docs]
    m = client.post(f"{API}/documents/merge", json={"ids": ids, "take_originals": True}).json()
    assert m["state"] == "done" and m["absorbed"] == ids and m["trashed"] == []
    # one document remains: not in the list, not in the trash, not to be restored
    listed = [x["id"] for x in client.get(f"{API}/documents").json()["items"]]
    assert listed == [m["id"]]
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 0
    r = client.post(f"{API}/documents/{ids[0]}/restore")
    assert r.status_code == 409 and r.json()["code"] == "absorbed"
    # the originals are in it, bit for bit
    new = client.get(f"{API}/documents/{m['id']}").json()
    orig = [f for f in new["files"] if f["role"] == "original"]
    assert sorted(f["sha256"] for f in orig) == sorted(hashlib.sha256(x).hexdigest() for x in datas)
    assert sorted(client.get(f"{API}/files/{f['id']}").content for f in orig) == sorted(datas)
    # uploading one of them again is a duplicate of the document that holds it
    again = client.post(f"{API}/documents/upload", files={"files": ("1.pdf", datas[1], PDF)}).json()
    assert not again["added"]
    # undo: three documents with their own originals again
    back = client.post(f"{API}/documents/merge", json={"ids": [], "undo": m["id"]}).json()
    assert back["state"] == "undone"
    for d, x in zip(docs, datas):
        got = client.get(f"{API}/documents/{d['id']}").json()
        assert got["deleted_at"] is None and original(client, got) == x
    assert not [f for f in client.get(f"{API}/documents/{m['id']}").json()["files"] if f["role"] == "original"]


def test_originals_of_a_merged_document_survive_backup_and_restore(client, tmp_path, monkeypatch):
    import shutil
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    datas = [pdf_with_text("Blatt A"), pdf_with_text("Blatt B")]
    ids = [upload(client, f"{n}.pdf", x)["id"] for n, x in enumerate(datas)]
    m = client.post(f"{API}/documents/merge", json={"ids": ids, "take_originals": True}).json()
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    shutil.rmtree(root / "database", ignore_errors=True)
    sums = [x for x in (root / "checksums.sha256").read_text().splitlines() if "database/" not in x]
    (root / "checksums.sha256").write_text("\n".join(sums) + "\n")
    from app import auth, db, importer, masterdata
    from app import models as mm
    from app.config import settings
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    db.init(f"sqlite:///{other / 'docs.sqlite3'}")
    with db.SessionLocal() as s:
        masterdata.seed(s)
        auth.seed(s)
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert (res.new, res.errors) == (1, [])
        doc = s.get(mm.Document, m["id"])
        orig = [f for f in doc.files if f.role == "original"]
        assert len(orig) == 2 and {(f.check_detail or {})["original_of"]["document_id"] for f in orig} == set(ids)


def test_an_agent_proposes_taking_the_originals(client):
    from app import db
    from app.commands import Context, run
    a = upload(client, "a.pdf", pdf_with_text("Brief A"))
    b = upload(client, "b.pdf", pdf_with_text("Brief B"))
    with db.SessionLocal() as s:
        out = run(Context(s, "agent", "mcp"), "document.merge", {"ids": [a["id"], b["id"]], "take_originals": True})
        assert out.status == "open"
    assert len(client.get(f"{API}/documents").json()["items"]) == 2
    prop = client.get(f"{API}/proposals").json()["items"][0]
    assert client.post(f"{API}/proposals/{prop['id']}/decide", json={"accept": True}).json()["status"] == "done"
    assert len(client.get(f"{API}/documents").json()["items"]) == 1


# --- download as shown (owner 2026-12-15: „download gibt dann immer das … seiten gedrehte PDF, richtig?“ – „ok“) -----

def test_download_as_shown_turns_the_pages_and_leaves_the_original(client):
    from pypdf import PdfReader
    data = _join(pdf_with_text("Seite eins"), pdf_with_text("Seite zwei"))
    d = upload(client, "brief.pdf", data)
    client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 180}})
    r = client.get(f"{API}/documents/{d['id']}/as-shown.pdf")
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and "as shown" in r.headers["content-disposition"]
    got = PdfReader(io.BytesIO(r.content))
    assert [p.rotation for p in got.pages] == [0, 180] and "Docs" in (got.metadata.creator or "")
    assert original(client, client.get(f"{API}/documents/{d['id']}").json()) == data
    assert client.get(f"{API}/documents/nope/as-shown.pdf").status_code == 404


def _arrange(client, doc_id: str, pages: list[int]) -> dict:
    out = client.post(f"{API}/documents/merge", json={"ids": [doc_id], "pages": [{"id": doc_id, "page": k} for k in pages],
                                                      "take_originals": True})
    assert out.status_code == 200, out.text
    return out.json()


def test_arranged_twice_the_true_original_moves_on_and_undo_takes_both_steps_back(client):
    """Fable review 2026-12-15 (1, 2): the second document takes the first original, not the first copy; undo marks
    nothing wrongly as made by Docs and each step can be taken back."""
    import hashlib
    data = _join(pdf_with_text("Seite eins"), pdf_with_text("Seite zwei"))
    d0 = upload(client, "brief.pdf", data)
    n1 = _arrange(client, d0["id"], [2, 1])
    n2 = _arrange(client, n1["id"], [1])
    got = client.get(f"{API}/documents/{n2['id']}").json()
    orig = [f for f in got["files"] if f["role"] == "original"]
    assert [f["sha256"] for f in orig] == [hashlib.sha256(data).hexdigest()]
    assert orig[0]["original_of"]["document_id"] == d0["id"]
    # the backup set holds it (its document is the one that remains)
    listed = [x["id"] for x in client.get(f"{API}/documents").json()["items"]]
    assert listed == [n2["id"]]
    # undo the second step: the first arranged document is back, with the original still in it
    assert client.post(f"{API}/documents/merge", json={"ids": [], "undo": n2["id"]}).json()["state"] == "undone"
    back1 = client.get(f"{API}/documents/{n1['id']}").json()
    assert back1["deleted_at"] is None
    assert [f["sha256"] for f in back1["files"] if f["role"] == "original"] == [hashlib.sha256(data).hexdigest()]
    # and the first step too: the letter as it came, its file not marked as made by Docs
    assert client.post(f"{API}/documents/merge", json={"ids": [], "undo": n1["id"]}).json()["state"] == "undone"
    back0 = client.get(f"{API}/documents/{d0['id']}").json()
    assert back0["deleted_at"] is None and original(client, back0) == data
    assert all(not f.get("derived") for f in back0["files"] if f["role"] == "main")


def test_a_merge_can_be_taken_back_after_a_new_version(client):
    """Fable review 2026-12-15 (3): the merge's record is found on its first version."""
    import base64
    ids = [upload(client, f"{n}.pdf", pdf_with_text(f"Blatt {n}"))["id"] for n in range(2)]
    m = client.post(f"{API}/documents/merge", json={"ids": ids, "take_originals": True}).json()
    r = client.post(f"{API}/documents/{m['id']}/versions-base64",
                    json={"id": m["id"], "filename": "neu.pdf", "content_base64": base64.b64encode(pdf_with_text("Neue Fassung")).decode()})
    assert r.status_code == 200, r.text
    assert client.post(f"{API}/documents/merge", json={"ids": [], "undo": m["id"]}).json()["state"] == "undone"
    assert all(client.get(f"{API}/documents/{i}").json()["deleted_at"] is None for i in ids)


def test_arranging_a_filed_document_keeps_its_place_and_what_points_at_it(client):
    """Owner 2026-12-16 („alle drei bauen“): arranged into one document, a filed document stays filed with its date,
    its confirmed cost, its OpenTodo task and its history; Undo gives them back."""
    from datetime import datetime, timezone
    from app import auth, db
    from app import models as mm
    from app.todos import TodoLink
    kinds = {k["code"]: k for k in client.get(f"{API}/object-kinds").json()["items"]}
    d0 = upload(client, "versicherung.pdf", _join(pdf_with_text("Wohngebaeudeversicherung\nBeitrag 2026\nBetrag 350,00 EUR"),
                                                    pdf_with_text("Anlage")))
    client.post(f"{API}/documents/{d0['id']}/tags", json={"add": ["Ferienhaus"]})
    house = client.post(f"{API}/objects", json={"name": "Ahorn", "kind_id": kinds["property"]["id"], "tag": "ferienhaus"}).json()
    cost = next(c for c in house["costs"] if c["document_id"] == d0["id"])
    assert client.post(f"{API}/object-costs/{cost['id']}", json={"state": "confirmed"}).json()["state"] == "confirmed"
    assert client.post(f"{API}/documents/{d0['id']}/file").status_code == 200
    with db.SessionLocal() as s:
        uid = s.scalars(auth.select(auth.User.id)).first()
        s.add(TodoLink(id="todo-1", document_id=d0["id"], user_id=uid, kind="task", remote_id="7", remote_url="https://todo.example/7"))
        old = s.get(mm.Document, d0["id"])
        old.created_at = datetime(2025, 3, 1, tzinfo=timezone.utc)
        s.commit()
    n1 = _arrange(client, d0["id"], [2, 1])
    got = client.get(f"{API}/documents/{n1['id']}").json()
    assert got["status"] == "filed" and got["created_at"].startswith("2025-03-01")
    obj = client.get(f"{API}/objects/{house['id']}").json()
    assert [(c["document_id"], c["state"]) for c in obj["costs"]] == [(n1["id"], "confirmed")]
    with db.SessionLocal() as s:
        assert s.get(TodoLink, "todo-1").document_id == n1["id"]
    history = {(x["document_id"], x["action"]) for x in client.get(f"{API}/audit", params={"document_id": n1["id"]}).json()["items"]}
    assert (d0["id"], "upload") in history or any(doc == d0["id"] for doc, _ in history)
    # Separate again: all of it back where it was
    assert client.post(f"{API}/documents/merge", json={"ids": [], "undo": n1["id"]}).json()["state"] == "undone"
    obj = client.get(f"{API}/objects/{house['id']}").json()
    assert [(c["document_id"], c["state"]) for c in obj["costs"]] == [(d0["id"], "confirmed")]
    with db.SessionLocal() as s:
        assert s.get(TodoLink, "todo-1").document_id == d0["id"]
    assert client.get(f"{API}/documents/{d0['id']}").json()["status"] == "filed"
