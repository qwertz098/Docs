"""Turn files into text, cheapest way first (order as in MiniERP `readers.py`):

1. PDF with a text layer: text per page, exact, no model.
2. Pages without a text layer and images: text recognition, if set up:
   - `ai`: AI-OCR over an OpenAI-compatible vision endpoint (llama.cpp with OvisOCR2, the default in MiniERP; PaddleOCR-VL
     works with OCR_PROMPT "OCR:"). Code as MiniERP `ocr.py`, including the guard against repeating output.
   - `tesseract`: classic OCR with the Tesseract command line program (Apache-2.0), light enough for a NAS.
   - `auto`: `ai` when DOCS_OCR_URL is set, else `tesseract` when installed, else none.
3. docx, CSV and plain text: read directly.
An external agent can also deliver text over MCP or the API (`document.page_image`, `document.set_text`, source `external`).
The source is stored with the text, so the UI knows whether it is exact (text layer) or a proposal (OCR).
"""
import base64
import io
import re
import shutil
import subprocess
import zipfile
from xml.etree import ElementTree


from .config import settings

MIN_CHARS_PER_PAGE = 30
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
IMAGE_TYPES = ("image/png", "image/jpeg", "image/webp", "image/tiff", "image/gif", "image/bmp")


class OcrError(Exception):
    pass


def engine() -> str:
    mode = (settings.ocr or "auto").lower()
    from . import ai
    if mode == "auto":
        if ai.ready("ocr"):
            return "ai"
        return "tesseract" if shutil.which("tesseract") else "off"
    if mode == "ai" and not ai.ready("ocr"):
        return "off"
    if mode == "tesseract" and not shutil.which("tesseract"):
        return "off"
    return mode if mode in ("ai", "tesseract") else "off"


def status() -> dict:
    from . import ai
    return {"engine": engine(), "mode": settings.ocr, "ai_url": ai.ready("ocr"),
            "tesseract": bool(shutil.which("tesseract")), "llm": ai.ready("chat"),
            "embeddings": ai.ready("embed"), "mail": not settings.erp_url,
            "llm_name": ai.describe("chat"), "embed_name": ai.describe("embed"), "ocr_ai_name": ai.describe("ocr")}


# --- page images ---------------------------------------------------------------------------------

def page_count(pdf: bytes) -> int:
    import pypdfium2 as pdfium
    return len(pdfium.PdfDocument(pdf))


def render_page(pdf: bytes, index: int, scale: float = 2.0) -> bytes:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf)
    img = doc[index].render(scale=scale).to_pil().convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def thumbnail(data: bytes, content_type: str, width: int = 360) -> bytes | None:
    """Preview image (derived, for display only)."""
    from PIL import Image, ImageOps
    try:
        if content_type == "application/pdf":
            import pypdfium2 as pdfium
            page = pdfium.PdfDocument(data)[0]
            img = page.render(scale=width / max(page.get_width(), 1)).to_pil()
        elif content_type in IMAGE_TYPES:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        else:
            return None
        img = img.convert("RGB")
        img.thumbnail((width, width * 2))
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=80)
        return buf.getvalue()
    except Exception:
        return None


def page_webp(data: bytes, content_type: str, n: int, w: int = 1200) -> bytes:
    """One page as a webp picture for display (PDFs and images). ValueError if there is no such page."""
    from PIL import Image, ImageOps
    if content_type == "application/pdf":
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(data)
        if not 1 <= n <= len(doc):
            raise ValueError("No such page.")
        page = doc[n - 1]
        img = page.render(scale=min(4.0, max(200, min(w, 2400)) / max(page.get_width(), 1))).to_pil()
    elif content_type in IMAGE_TYPES and n == 1:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        img.thumbnail((min(w, 2400), min(w, 2400) * 2))
    else:
        raise ValueError("No picture for this file type.")
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="WEBP", quality=82)
    return buf.getvalue()


# --- recognition ---------------------------------------------------------------------------------

def _degenerate(text: str) -> bool:
    """Small models loop on noisy scans; such output is dropped instead of offered as text (MiniERP ocr.py)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return len(lines) >= 30 and len(set(lines)) < len(lines) * 0.3


def recognize_ai(png: bytes) -> str:
    from . import ai
    try:
        text = ai.chat("ocr", "", settings.ocr_prompt, image_png=png, max_tokens=3000)
    except ai.AiError as exc:
        raise OcrError(f"Text recognition: {exc}") from exc
    if _degenerate(text):
        raise OcrError("The page could not be read (the model repeats itself); please check by hand.")
    return text


def recognize_tesseract(image: bytes) -> str:
    try:
        out = subprocess.run(["tesseract", "stdin", "stdout", "-l", settings.ocr_languages], input=image,
                             capture_output=True, timeout=300, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise OcrError(f"Tesseract failed: {exc}")
    if out.returncode != 0:
        raise OcrError(f"Tesseract failed: {out.stderr.decode(errors='replace')[:200]}")
    return out.stdout.decode("utf-8", errors="replace").strip()


def weak(text: str) -> bool:
    """Tesseract read the page badly: little text, or mostly fragments instead of words."""
    tokens = text.split()
    if len(text.strip()) < 40 or not tokens:
        return True
    words = sum(1 for x in tokens if re.fullmatch(r"[\wÄÖÜäöüß.,:;€%()/-]{2,}", x) and re.search(r"[A-Za-zÄÖÜäöüß]{3,}|\d{2,}", x))
    return words / len(tokens) < 0.55


def _agent_ocr_mode() -> str | None:
    from . import ai
    c = ai.config("ocr")
    return c.get("agent_ocr", "weak") if c["protocol"] == "agent" else None


def recognize_image(image: bytes) -> str:
    eng = engine()
    if eng == "ai":
        mode = _agent_ocr_mode()
        if mode == "weak" and shutil.which("tesseract"):  # agent (subscription): spend it only where Tesseract fails
            png = image
            try:
                first = recognize_tesseract(png)
            except OcrError:
                first = ""
            if not weak(first):
                return first
        return recognize_ai(image)
    if eng == "tesseract":
        return recognize_tesseract(image)
    raise OcrError("Text recognition is not set up.")


# --- reading ---------------------------------------------------------------------------------------

def _pdf(data: bytes) -> dict:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "").replace("\x00", "").strip() for p in reader.pages]
    empty = [i for i, t in enumerate(pages) if len(t) < MIN_CHARS_PER_PAGE]
    notes, source = [], "textlayer"
    if empty:
        eng = engine()
        if eng != "off":
            todo = empty[:settings.ocr_max_pages]
            for i in todo:
                try:
                    pages[i] = recognize_image(render_page(data, i))
                except OcrError as exc:
                    notes.append(f"Page {i + 1}: {exc}")
            source = ("ai_ocr" if eng == "ai" else "ocr") if len(empty) == len(pages) else "mixed"
            if len(empty) > len(todo):
                notes.append(f"{len(empty) - len(todo)} page(s) without a text layer were not recognised (limit {len(todo)}).")
        elif len(empty) == len(pages):
            source = "none"
            notes.append("The PDF is a scan without a text layer; text recognition is not set up.")
        else:
            notes.append(f"{len(empty)} page(s) without a text layer; text recognition is not set up.")
    return {"text": "\n\n".join(t for t in pages if t), "source": source, "pages": len(pages), "notes": notes}


def _docx(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        raw = z.read("word/document.xml")
    if b"<!DOCTYPE" in raw[:2000] or b"<!ENTITY" in raw[:2000]:
        return {"text": "", "source": "none", "pages": None, "notes": ["Word file with a DTD was not read."]}
    root = ElementTree.fromstring(raw)
    out = []
    for p in root.iter(f"{W}p"):
        t = "".join(x.text or "" for x in p.iter(f"{W}t")).strip()
        if t:
            out.append(t)
    return {"text": "\n".join(out), "source": "docx", "pages": None, "notes": []}


def read(data: bytes, filename: str, content_type: str) -> dict:
    name = filename.lower()
    try:
        if content_type == "application/pdf" or name.endswith(".pdf"):
            return _pdf(data)
        if content_type in IMAGE_TYPES:
            eng = engine()
            if eng == "off":
                return {"text": "", "source": "none", "pages": 1, "notes": ["Image without text recognition (not set up)."]}
            png = data
            if eng == "ai" and content_type != "image/png":
                from PIL import Image
                buf = io.BytesIO()
                Image.open(io.BytesIO(data)).convert("RGB").save(buf, format="PNG")
                png = buf.getvalue()
            try:
                return {"text": recognize_image(png), "source": "ai_ocr" if eng == "ai" else "ocr", "pages": 1, "notes": []}
            except OcrError as exc:
                return {"text": "", "source": "none", "pages": 1, "notes": [str(exc)]}
        if name.endswith(".docx"):
            return _docx(data)
        if content_type.startswith("text/") or name.endswith((".txt", ".md", ".csv")):
            return {"text": data.decode("utf-8-sig", errors="replace")[:500_000], "source": "text", "pages": None, "notes": []}
    except Exception as exc:  # broken file: store it, but without text
        return {"text": "", "source": "none", "pages": None, "notes": [f"{filename} cannot be read: {exc}"]}
    return {"text": "", "source": "none", "pages": None, "notes": []}
