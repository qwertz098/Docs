"""Page pictures rendered at the same time: PDFium is not thread-safe, so the server must not render two pages at once
(a phone fetching the next documents of the Stack ahead crashed the whole process before)."""
from concurrent.futures import ThreadPoolExecutor

from conftest import pdf_with_text
from test_core import API

from app import reading


def test_page_pictures_in_parallel_threads():
    pdfs = [pdf_with_text(f"Rechnung {i}\nBetrag 486,20 EUR") for i in range(6)]
    jobs = [(p, w) for p in pdfs for w in (480, 720, 960, 1200)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        out = list(pool.map(lambda j: reading.page_webp(j[0], "application/pdf", 1, j[1]), jobs))
        thumbs = list(pool.map(lambda p: reading.thumbnail(p, "application/pdf"), pdfs))
        counts = list(pool.map(reading.page_count, pdfs))
    assert all(x.startswith(b"RIFF") for x in out)
    assert all(x and x.startswith(b"RIFF") for x in thumbs)
    assert counts == [1] * len(pdfs)


def test_page_that_does_not_exist_is_a_value_error():
    import pytest
    for n in (0, 2):
        with pytest.raises(ValueError):
            reading.page_webp(pdf_with_text("Eine Seite"), "application/pdf", n, 600)


def test_page_preview_requests_at_once(client):
    ids = [client.post(f"{API}/documents/upload", files={"files": (f"p{i}.pdf", pdf_with_text(f"Seite {i}"), "application/pdf")}).json()["added"][0]["id"]
           for i in range(4)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda j: client.get(f"{API}/documents/{j[0]}/page/1?w={j[1]}").status_code, [(i, w) for i in ids for w in (480, 960)]))
    assert codes == [200] * 8
