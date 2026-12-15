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
