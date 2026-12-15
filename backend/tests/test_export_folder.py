"""Live export folder and searchable archive copies (owner 2026-12-15: „export wie bei paperless?“ – „ich möchte
alles“ – „export ist quasi ein lebendes backup das ich als html archiv nutzen kann?“)."""
import hashlib
import io
import json
import shutil

import pytest
from conftest import pdf_with_text
from test_pages import API, scan_pdf, upload


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_EXPORT_DIR", str(tmp_path / "export"))
    return tmp_path / "export"


def _files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and not p.name.startswith("."))


def test_the_folder_mirrors_documents_by_the_pattern_and_follows_changes(client, folder):
    data = pdf_with_text("Rechnung Stadtwerke")
    d = upload(client, "a.pdf", data)
    client.patch(f"{API}/documents/{d['id']}", json={"title": "Strom", "doc_date": "2026-11-03"})
    r = client.put(f"{API}/export-folder", json={"enabled": True, "pattern": "{year}/{date}_{title}", "copies": "turned"}).json()
    assert r["example"].startswith("originals/2026/2026-11-03_Strom")
    out = client.post(f"{API}/export-folder/run").json()
    assert out["counts"]["written"] == 1 and out["last_error"] is None
    assert _files(folder) == ["docs.json", "index.csv", "index.html", "originals/2026/2026-11-03_Strom.pdf"]
    assert (folder / "originals/2026/2026-11-03_Strom.pdf").read_bytes() == data  # bit for bit
    html = (folder / "index.html").read_text()
    assert "Docs – export" in html and "Strom" in html
    assert json.loads((folder / "docs.json").read_text())["documents"][0]["document_id"] == d["id"]
    # nothing changed: nothing written
    assert client.post(f"{API}/export-folder/run").json()["counts"] == {"written": 0, "removed": 0, "kept": 1, "failed": 0, "pending": 0}
    # a page turned: the copy as shown in archive/
    client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 90}})
    client.post(f"{API}/export-folder/run")
    from pypdf import PdfReader
    shown = PdfReader(folder / "archive/2026/2026-11-03_Strom.pdf")
    assert shown.pages[0].rotation == 90
    # renamed: the old name goes, the new one comes; a file of someone else's stays
    (folder / "originals/notes.txt").write_text("mine")
    client.patch(f"{API}/documents/{d['id']}", json={"title": "Strom 2026"})
    client.post(f"{API}/export-folder/run")
    assert "originals/2026/2026-11-03_Strom 2026.pdf" in _files(folder) and "originals/2026/2026-11-03_Strom.pdf" not in _files(folder)
    assert (folder / "originals/notes.txt").read_text() == "mine"
    # to the trash: gone from the folder
    client.delete(f"{API}/documents/{d['id']}")
    client.post(f"{API}/export-folder/run")
    assert _files(folder) == ["docs.json", "index.csv", "index.html", "originals/notes.txt"]


def test_a_merged_document_exports_its_originals(client, folder):
    a, b = pdf_with_text("Blatt A"), pdf_with_text("Blatt B")
    ids = [upload(client, n, x)["id"] for n, x in (("a.pdf", a), ("b.pdf", b))]
    m = client.post(f"{API}/documents/merge", json={"ids": ids, "take_originals": True, "title": "Akte"}).json()
    client.put(f"{API}/export-folder", json={"enabled": True, "pattern": "{title}", "copies": "none"})
    client.post(f"{API}/export-folder/run")
    files = _files(folder)
    assert "originals/Akte.pdf" in files and "originals/Akte_original-1.pdf" in files and "originals/Akte_original-2.pdf" in files
    got = {hashlib.sha256((folder / f).read_bytes()).hexdigest() for f in files if "_original-" in f}
    assert got == {hashlib.sha256(x).hexdigest() for x in (a, b)} and m["id"]


def test_bad_patterns_are_refused(client, folder):
    for bad in ("", "{year}", "{title}/../x", "{nope}_{title}", "a//{title}", "{title"):
        r = client.put(f"{API}/export-folder", json={"enabled": True, "pattern": bad})
        assert r.status_code == 400 and r.json()["code"] == "bad_pattern", bad


@pytest.mark.skipif(not shutil.which("tesseract"), reason="needs Tesseract")
def test_searchable_copies_get_an_invisible_text_layer_over_unchanged_pages(client, folder):
    from pypdf import PdfReader
    data = scan_pdf(1, "Stromrechnung Stadtwerke")
    d = upload(client, "scan.pdf", data)
    client.put(f"{API}/export-folder", json={"enabled": True, "pattern": "{id}", "copies": "all"})
    out = client.post(f"{API}/export-folder/run").json()
    assert out["counts"]["failed"] == 0, out
    copy = PdfReader(folder / f"archive/{d['id']}.pdf")
    assert "Stadtwerke" in copy.pages[0].extract_text()
    src = PdfReader(io.BytesIO(data))
    assert [x.data for x in copy.pages[0].images] == [x.data for x in src.pages[0].images]  # the picture is not encoded again
    assert "archive copy" in (copy.metadata.creator or "")
    assert (folder / f"originals/{d['id']}.pdf").read_bytes() == data
