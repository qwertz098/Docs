"""Searchable archive copy of a document (export, owner 2026-12-15: „export wie bei paperless?“ – „ich möchte alles“).

A PDF of the document as Docs shows it: the original pages copied as they are (content and image streams are never
decoded or encoded again), turned as shown, and on every page that has no text of its own an invisible text layer from
Tesseract (`textonly_pdf`: text in render mode 3 with the GlyphLessFont), laid over the page. It is a machine-made copy
for finding things outside Docs (an export folder, a PDF viewer's search); the original stays as it is. No OCRmyPDF
(MPL-2.0 and Ghostscript): only pypdf, PDFium and the Tesseract program Docs already uses.

Runs in the reader child process (sandbox_server `archive`): the file came from outside. Text recognition is asked back
from Docs there (reading.ask_parent), as for reading; in the sandbox container it runs Tesseract itself.
"""
import io
import subprocess

DPI = 200  # pages rendered for the text layer: enough for Tesseract, quick on a NAS
MAX_PAGES = 2000


class ArchiveError(ValueError):
    pass


def text_layer(png: bytes, langs: list[str], dpi: int = DPI) -> bytes:
    """A one-page PDF with only the invisible text of the picture (Tesseract `textonly_pdf`), page size = picture at `dpi`."""
    from . import reading
    if reading._ask is not None:
        got = reading._ask({"op": "text_layer", "image": png, "langs": langs, "dpi": dpi})
        if "pdf" not in got:
            raise ArchiveError(str(got.get("error") or "Text recognition failed."))
        return bytes(got["pdf"])
    return tesseract_text_layer(png, langs, dpi)


def tesseract_text_layer(png: bytes, langs: list[str], dpi: int = DPI) -> bytes:
    from . import reading
    args = reading._tess_args(langs or reading.languages())
    try:
        out = subprocess.run(["tesseract", "stdin", "stdout", "--dpi", str(int(dpi)), *args, "-c", "textonly_pdf=1", "pdf"],
                             input=png, capture_output=True, timeout=300, check=False, env=reading.tess_env())
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ArchiveError(f"Tesseract failed: {exc}") from exc
    if out.returncode != 0 or not out.stdout.startswith(b"%PDF"):
        raise ArchiveError(f"Tesseract failed: {out.stderr.decode(errors='replace')[:200]}")
    return out.stdout


def archive_pdf(data: bytes, content_type: str, turns: dict[str, int], langs: list[str]) -> dict:
    """{"pdf": bytes, "pages": n, "layered": [pages that got a text layer]}. ArchiveError/ValueError: not possible."""
    from pypdf import PdfReader, PdfWriter, Transformation

    from . import pages as pg
    from . import reading
    pdf = pg.as_pdf(data, content_type)
    r = PdfReader(io.BytesIO(pdf))
    if r.is_encrypted and not r.decrypt(""):
        raise ArchiveError("the PDF is encrypted")
    n = len(r.pages)
    if not 0 < n <= MAX_PAGES:
        raise ArchiveError(f"{n} pages")
    texts = reading._pdfium_text(pdf)  # the page's own text: such a page needs no layer
    w = PdfWriter()
    layered = []
    for i in range(n):
        page = w.add_page(r.pages[i])
        turn = int(turns.get(str(i + 1), 0)) % 360
        if turn:
            page.rotate(turn)
        if i < len(texts) and texts[i].strip():
            continue
        img = reading._pdf_render(pdf, i, scale=DPI / 72, angle=0)  # as PDFium shows it: its own /Rotate applied
        if turn:
            img = reading.turned(img, turn)
        buf = io.BytesIO()
        img.convert("L").save(buf, "PNG")
        dpi = round(img.width * 72 / max(_visual_width(page), 1))  # the scale PDFium used (it lowers it for huge pages)
        layer = PdfReader(io.BytesIO(text_layer(buf.getvalue(), langs, max(dpi, 10))))
        lp = layer.pages[0]
        if not (lp.extract_text() or "").strip():
            continue
        # The layer is drawn in the page's visual box: its own turn moves into a transformation of the page's
        # content, so that the visual box is the page box (nothing of the content is encoded again).
        page.transfer_rotation_to_content()
        box = page.mediabox
        sx = float(box.width) / float(lp.mediabox.width)
        sy = float(box.height) / float(lp.mediabox.height)
        page.merge_transformed_page(lp, Transformation().scale(sx, sy).translate(float(box.left), float(box.bottom)), over=True)
        layered.append(i + 1)
    w.add_metadata({"/Producer": "Docs", "/Creator": "Docs – archive copy: the original pages with an invisible text layer, machine-made"})
    out = io.BytesIO()
    w.write(out)
    return {"pdf": out.getvalue(), "pages": n, "layered": layered}


def _visual_width(page) -> float:
    """Width in points of the page as shown (its own /Rotate and the display turn)."""
    total = (int(page.get("/Rotate", 0) or 0)) % 360  # page.rotate() above already added the display turn
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    return h if total in (90, 270) else w
