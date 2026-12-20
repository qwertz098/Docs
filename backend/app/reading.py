"""Turn files into text, cheapest way first (order as in MiniERP `readers.py`):

1. PDF with a text layer: text per page, exact, no model.
2. Pages without a text layer and images: text recognition, if set up:
   - `ai`: AI-OCR over an OpenAI-compatible vision endpoint (llama.cpp with OvisOCR2, the default in MiniERP; PaddleOCR-VL
     works with OCR_PROMPT "OCR:"). Code as MiniERP `ocr.py`, including the guard against repeating output.
   - `tesseract`: classic OCR with the Tesseract command line program (Apache-2.0), light enough for a NAS.
   - `auto`: `ai` when DOCS_OCR_URL is set, else `tesseract` when installed, else none.
3. Office files (docx, xlsx, pptx, odt, ods, odp; officetext.py), mails (.eml, .msg; mailtext.py), CSV and plain
   text: read directly, no external service.
A PDF with a password (one that does not open without it) gives no text and `locked`; a person can enter the password
once (pdflock.py), and `unlock_pdf` makes a copy without the protection for text and pictures.
An external agent can also deliver text over MCP or the API (`document.page_image`, `document.set_text`, source `external`).
The source is stored with the text, so the UI knows whether it is exact (text layer) or a proposal (OCR).

Tesseract languages: the image has German and English; DOCS_OCR_LANGS loads more at run time (tessdata.py, folder
DOCS_TESSDATA_DIR). The languages of a page follow the document: the language of its text layer, else the reading
person's language (Accept-Language) or the installation's country, plus English – only those installed. When the
first recognised page turns out to be in another installed language, the page is read again with it.
DOCS_OCR_LANGUAGES (e.g. `deu+fra`) fixes the list instead.
"""
import io
import re
import shutil
import subprocess
import threading
from contextvars import ContextVar
from pathlib import Path
from typing import Callable


from .config import settings

MIN_CHARS_PER_PAGE = 30
MAIL_TYPES = ("message/rfc822", "application/vnd.ms-outlook")
IMAGE_TYPES = ("image/png", "image/jpeg", "image/webp", "image/tiff", "image/gif", "image/bmp")


class OcrError(Exception):
    pass


# In a reader child process (sandbox_server.run_isolated with `ask`): the engine Docs chose, and how to ask Docs for
# text recognition and page orientation – the engines and their settings live there (Administration › AI, the agent).
_parent_engine: str | None = None
_ask: Callable[[dict], dict] | None = None


def ask_parent(engine_name: str, ask: Callable[[dict], dict]) -> None:
    global _parent_engine, _ask
    _parent_engine, _ask = engine_name, ask


def answer_child(req: dict) -> dict:
    """In Docs: one request of a reader child process (`ask_parent`)."""
    if req.get("op") == "ocr":
        try:
            return {"text": recognize_image(req["image"], req.get("langs"))}
        except OcrError as exc:
            return {"error": str(exc)}
    if req.get("op") == "text_layer":  # the archive copy (archivepdf.py): Tesseract's invisible text as a PDF page
        from .archivepdf import ArchiveError, tesseract_text_layer
        try:
            return {"pdf": tesseract_text_layer(req["image"], req.get("langs") or languages(), int(req.get("dpi") or 200))}
        except ArchiveError as exc:
            return {"error": str(exc)}
    if req.get("op") == "osd":
        return {"found": orientation(req["image"])}
    return {"error": "unknown request"}


def engine() -> str:
    if _parent_engine is not None:
        return _parent_engine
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


def status(session=None) -> dict:
    from . import ai, applink, tessdata
    have = installed() if shutil.which("tesseract") else {}
    return {"engine": engine(), "mode": settings.ocr, "ai_url": ai.ready("ocr"),
            "tesseract": bool(shutil.which("tesseract")),
            "ocr_languages": sorted(x for x in have if x != "osd"),
            "ocr_languages_missing": [x for x in tessdata.requested() if x not in have and x != "osd"] if have else [],
            "ocr_languages_fixed": settings.ocr_languages or None,
            "llm": ai.ready("chat"),
            "embeddings": ai.ready("embed"), "mail": not applink.erp_attached(session),
            "llm_name": ai.describe("chat"), "embed_name": ai.describe("embed"), "ocr_ai_name": ai.describe("ocr")}


# --- page images ---------------------------------------------------------------------------------

# PDFium is not thread-safe: two pages rendered at once (a phone fetching the next documents' pictures ahead, a
# document's pages loading side by side) crashed the whole server process. Every PDFium call holds this lock; a
# document is closed before the lock is let go, so no finaliser touches PDFium outside it.
_PDFIUM = threading.Lock()
# Pixels of one rendered page at most (an A4 page at scale 4 has 16 million). The scale asked for is lowered to fit: a
# 595-byte PDF whose page is 5 m by 5 m asked for a 43,200 x 43,200 bitmap and took 5.4 GB (fable review 6b, 2a).
MAX_PIXELS = 25_000_000
# Widest page picture for display: an A4 page at full height on an 8K screen (owner 2026-12-16: „auch am 8K bildschirm?“);
# 4000 × 5657 stays under MAX_PIXELS. The UI asks only for what it shows (frontend lib/pages.ts).
PAGE_MAX_WIDTH = 4000


def fit_scale(width: float, height: float, scale: float) -> float:
    """`scale`, lowered so that a page of width x height points stays within MAX_PIXELS."""
    area = max(width, 1.0) * max(height, 1.0)
    return min(scale, (MAX_PIXELS / area) ** 0.5)


def _pdf_render(pdf: bytes, index: int, scale: float | None = None, width: int | None = None, angle: int = 0):
    """One page as a PIL image, at `scale` or at `width` pixels (at most 7× the page size), turned clockwise by `angle`
    (the page's display rotation, pages.py), never more than MAX_PIXELS; ValueError: no such page."""
    import pypdfium2 as pdfium
    with _PDFIUM:
        doc = pdfium.PdfDocument(pdf)
        try:
            if not 0 <= index < len(doc):
                raise ValueError("No such page.")
            try:
                doc.init_forms()  # form fields are drawn with what is filled in (pdfforms.py), as a PDF viewer shows them
            except Exception:  # noqa: BLE001  a broken form: the page without its fields
                pass
            page = doc[index]
            if scale is None:
                across = page.get_height() if angle in (90, 270) else page.get_width()
                scale = min(7.0, (width or 1200) / max(across, 1))  # up to PAGE_MAX_WIDTH for A4; MAX_PIXELS still holds
            scale = fit_scale(page.get_width(), page.get_height(), scale)
            img = page.render(scale=scale, rotation=angle if angle in (90, 180, 270) else 0, may_draw_forms=True).to_pil()
            page.close()
            return img
        finally:
            doc.close()


def page_count(pdf: bytes) -> int:
    import pypdfium2 as pdfium
    with _PDFIUM:
        doc = pdfium.PdfDocument(pdf)
        try:
            return len(doc)
        finally:
            doc.close()


def render_page(pdf: bytes, index: int, scale: float = 2.0, angle: int = 0) -> bytes:
    img = _pdf_render(pdf, index, scale=scale, angle=angle).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def turned(img, angle: int):
    """A PIL image turned clockwise by 90, 180 or 270 degrees (PIL turns counter-clockwise)."""
    from PIL import Image
    ops = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}
    return img.transpose(ops[angle]) if angle in ops else img


def image_png(data: bytes, angle: int = 0) -> bytes:
    """A picture (any type Pillow reads) as PNG, upright after its EXIF orientation and turned by `angle`."""
    from PIL import Image, ImageOps
    img = turned(ImageOps.exif_transpose(Image.open(io.BytesIO(data))), angle)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def thumbnail(data: bytes, content_type: str, width: int = 360, angle: int = 0) -> bytes | None:
    """Preview image (derived, for display only), turned like the first page (`angle`)."""
    from PIL import Image, ImageOps
    try:
        if content_type == "application/pdf":
            img = _pdf_render(data, 0, scale=None, width=width, angle=angle)
        elif content_type in IMAGE_TYPES:
            img = turned(ImageOps.exif_transpose(Image.open(io.BytesIO(data))), angle)
        else:
            return None
        img = img.convert("RGB")
        img.thumbnail((width, width * 2))
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=80)
        return buf.getvalue()
    except Exception:
        return None


def page_webp(data: bytes, content_type: str, n: int, w: int = 1200, angle: int = 0) -> bytes:
    """One page as a webp picture for display (PDFs and images), turned clockwise by `angle`. ValueError if there is no
    such page."""
    from PIL import Image, ImageOps
    if content_type == "application/pdf":
        img = _pdf_render(data, n - 1, width=max(200, min(w, PAGE_MAX_WIDTH)), angle=angle)
    elif content_type in IMAGE_TYPES and n == 1:
        img = turned(ImageOps.exif_transpose(Image.open(io.BytesIO(data))), angle)
        img.thumbnail((min(w, PAGE_MAX_WIDTH), min(w, PAGE_MAX_WIDTH) * 2))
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


# --- Tesseract languages ----------------------------------------------------------------------------------

# The language of the person a document is read for (set per request in api._ctx; None for background jobs)
reader_lang: ContextVar[str | None] = ContextVar("reader_lang", default=None)

UI_TESS = {"de": "deu", "en": "eng", "fr": "fra", "es": "spa", "it": "ita", "zh": "chi_sim", "ja": "jpn", "nl": "nld",
           "pt": "por", "pl": "pol", "cs": "ces", "da": "dan", "sv": "swe", "fi": "fin", "nb": "nor", "no": "nor", "ru": "rus",
           "uk": "ukr", "tr": "tur", "el": "ell", "hu": "hun", "ro": "ron", "ko": "kor", "ca": "cat"}
COUNTRY_TESS = {"DE": "deu", "AT": "deu", "CH": "deu", "LI": "deu", "LU": "deu", "FR": "fra", "BE": "fra", "MC": "fra",
                "ES": "spa", "MX": "spa", "AR": "spa", "IT": "ita", "SM": "ita", "CN": "chi_sim", "SG": "chi_sim",
                "TW": "chi_tra", "HK": "chi_tra", "JP": "jpn", "NL": "nld", "PT": "por", "BR": "por", "PL": "pol",
                "CZ": "ces", "DK": "dan", "SE": "swe", "FI": "fin", "NO": "nor", "KR": "kor", "GR": "ell", "HU": "hun",
                "RO": "ron", "TR": "tur", "UA": "ukr"}
MAX_OCR_LANGS = 3  # each extra language makes Tesseract slower and a little less sure
_STOP = {
    "deu": "der die das und ist nicht mit den von zu ein eine für auf sie bitte ihre wir sehr",
    "eng": "the and of to is for you your with this that are we please be on from",
    "fra": "le la les et des est pour une vous dans du au pas sur nous votre avec",
    "spa": "el la los las y de que en por para con una usted su del se es",
    "ita": "il la di che e per una con del della sono non gli alla le si",
    "nld": "de het een en van is dat voor met niet op zijn uw wij",
    "por": "o a os as e de que para com uma não do da em por",
}
_STOPSETS = {k: set(v.split()) for k, v in _STOP.items()}


def detect(text: str) -> str | None:
    """The language of a text, as a Tesseract name, when it is clear: script for Chinese, Japanese, Korean, Greek and
    Cyrillic, frequent words for the Latin languages. None when unsure."""
    t = text or ""
    kana = len(re.findall(r"[\u3040-\u30ff]", t))
    han = len(re.findall(r"[\u4e00-\u9fff]", t))
    if kana >= 5:
        return "jpn"
    if han >= 10:
        return "chi_sim"
    if len(re.findall(r"[\uac00-\ud7af]", t)) >= 10:
        return "kor"
    if len(re.findall(r"[\u0400-\u04ff]", t)) >= 20:
        return "rus"
    if len(re.findall(r"[\u0370-\u03ff]", t)) >= 20:
        return "ell"
    words = re.findall(r"[a-zà-ÿßœæ]+", t.lower())[:3000]
    if len(words) < 8:
        return None
    hits = sorted(((sum(1 for w in words if w in stop), lang) for lang, stop in _STOPSETS.items()), reverse=True)
    (best, lang), (second, _) = hits[0], hits[1]
    return lang if best >= 3 and best >= 1.5 * max(second, 1) else None


def _dirs() -> list[Path]:
    """Folders with traineddata files: the downloaded ones first (they include copies of the built-in ones)."""
    from . import tessdata
    out = [tessdata.target_dir()]
    b = tessdata.builtin_dir()
    if b is not None:
        out.append(b)
    return out


def installed() -> dict[str, Path]:
    """Installed Tesseract languages and the folder each is in."""
    out: dict[str, Path] = {}
    for d in reversed(_dirs()):  # the downloaded folder wins (it holds every language in one place)
        try:
            for f in d.glob("*.traineddata"):
                out[f.stem] = d
        except OSError:
            continue
    return out


def languages(hint: str | None = None, sample: str = "") -> list[str]:
    """Tesseract languages for one document: DOCS_OCR_LANGUAGES when set, else the document's language (from `sample`),
    the reader's or installation's language (`hint`, a UI language like "fr" or a Tesseract name), English – each only
    when installed. Never empty: German and English are always in the image."""
    have = installed()
    if settings.ocr_languages:
        fixed = [x for x in re.split(r"[+\s,]+", settings.ocr_languages) if x and (x in have or not have)]
        if fixed:
            return fixed
    hint = (hint or "").lower()
    hint = UI_TESS.get(hint, hint if re.fullmatch(r"[a-z]{3}(_[a-z]{3,4})?(_vert)?", hint) else None)
    want = [detect(sample) if sample else None, hint, "eng", "deu"]
    out = [x for x in dict.fromkeys(w for w in want if w) if not have or x in have]
    return out[:MAX_OCR_LANGS] or ["deu", "eng"]


def hint_for(session) -> str | None:
    """The language to read for: the person's (request) language, else the installation's country language."""
    lang = reader_lang.get()
    if lang:
        return lang
    from . import region
    return COUNTRY_TESS.get(region.stored(session) or "")


def _tess_args(langs: list[str]) -> list[str]:
    """Tesseract reads from one folder per call: the one that has most of the wanted languages (the downloaded
    folder normally has all, built-in ones included)."""
    have = installed()
    folders = {have[x] for x in langs if x in have}
    if not folders:
        return ["-l", "+".join(langs)]
    best = max(sorted(folders), key=lambda d: sum(1 for x in langs if (d / f"{x}.traineddata").is_file()))
    use = [x for x in langs if (best / f"{x}.traineddata").is_file()]
    return ["-l", "+".join(use), "--tessdata-dir", str(best)]


def tess_env() -> dict[str, str]:
    """The environment of a Tesseract run: OpenMP threads limited to DOCS_OCR_THREADS (default 1; 0 or "auto" leaves
    Tesseract's own default). Tesseract's threads spin while they wait for each other: on a small server under load a
    page took minutes instead of seconds (measured 2026-12-13 on 4 cores at load 7–10: one thread 5–6 s a page, the
    default more than 300 s). Pages are read one after another anyway; several documents run in parallel."""
    import os
    env = dict(os.environ)
    want = os.environ.get("DOCS_OCR_THREADS", "1").strip().lower()
    if want not in ("0", "auto", ""):
        env["OMP_THREAD_LIMIT"] = want if want.isdigit() else "1"
    return env


def recognize_tesseract(image: bytes, langs: list[str] | None = None) -> str:
    try:
        out = subprocess.run(["tesseract", "stdin", "stdout", *_tess_args(langs or languages())], input=image,
                             capture_output=True, timeout=300, check=False, env=tess_env())
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise OcrError(f"Tesseract failed: {exc}")
    if out.returncode != 0:
        raise OcrError(f"Tesseract failed: {out.stderr.decode(errors='replace')[:200]}")
    return out.stdout.decode("utf-8", errors="replace").strip()


# --- page orientation (Tesseract OSD) --------------------------------------------------------------------------

OSD_MIN_CONFIDENCE = 5.0  # below this Tesseract's "Orientation confidence" is a guess: nothing is turned or proposed


def osd_ready() -> bool:
    return settings.ocr_orientation and bool(shutil.which("tesseract")) and "osd" in installed()


def orientation(image: bytes) -> tuple[int, float] | None:
    """How far a page picture has to be turned clockwise to stand upright, and Tesseract's confidence, from its
    orientation and script detection (`--psm 0`); None when it cannot tell (too little text, no OSD data)."""
    if _ask is not None:
        found = _ask({"op": "osd", "image": image}).get("found")
        return (int(found[0]), float(found[1])) if found else None
    folder = installed().get("osd")
    args = ["tesseract", "stdin", "stdout", "--psm", "0"] + (["--tessdata-dir", str(folder)] if folder else [])
    try:
        out = subprocess.run(args, input=image, capture_output=True, timeout=120, check=False, env=tess_env())
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = out.stdout.decode("utf-8", errors="replace")
    turn, conf = re.search(r"^Rotate:\s*(\d+)", text, re.M), re.search(r"^Orientation confidence:\s*([\d.]+)", text, re.M)
    if out.returncode != 0 or not turn or not conf:
        return None
    angle = int(turn.group(1)) % 360
    return (angle, float(conf.group(1))) if angle in (0, 90, 180, 270) else None


class _Turn:
    """The angle each recognised page is read at: the page's display rotation when a person set one, else what OSD
    says when it is sure. Collects OSD's findings (`osd`) and the angles used (`read`) for the document's page state."""

    def __init__(self, rotation: dict | None):
        self.rotation = {str(k): int(v) for k, v in (rotation or {}).items()}
        self.osd: dict[str, dict] = {}
        self.read: dict[str, int] = {}
        self.ready = osd_ready() if engine() != "off" else False

    def angle(self, page: int, picture) -> int:
        """`picture()` renders the page upright as stored (only called for OSD)."""
        key = str(page)
        if key in self.rotation:
            angle = self.rotation[key]
        else:
            angle = 0
            found = orientation(picture()) if self.ready else None
            if found is not None:
                self.osd[key] = {"angle": found[0], "confidence": round(found[1], 2)}
                if found[1] >= OSD_MIN_CONFIDENCE:
                    angle = found[0]
        self.read[key] = angle
        return angle

    def result(self) -> dict:
        return {"osd": self.osd, "read": self.read}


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


def _tesseract(image: bytes, langs: list[str] | None) -> str:
    return recognize_tesseract(image) if langs is None else recognize_tesseract(image, langs)


def recognize_image(image: bytes, langs: list[str] | None = None) -> str:
    if _ask is not None:
        got = _ask({"op": "ocr", "image": image, "langs": langs})
        if "text" not in got:
            raise OcrError(str(got.get("error") or "Text recognition failed."))
        return str(got["text"])
    eng = engine()
    if eng == "ai":
        mode = _agent_ocr_mode()
        if mode == "weak" and shutil.which("tesseract"):  # agent (subscription): spend it only where Tesseract fails
            png = image
            try:
                first = _tesseract(png, langs)
            except OcrError:
                first = ""
            if not weak(first):
                return first
        return recognize_ai(image)
    if eng == "tesseract":
        return _tesseract(image, langs)
    raise OcrError("Text recognition is not set up.")


class _Langs:
    """The languages of one document; after the first recognised page they follow what the page says."""

    def __init__(self, hint: str | None, sample: str = ""):
        self.hint = hint
        self.langs = languages(hint, sample)
        self.settled = bool(settings.ocr_languages) or (bool(sample) and detect(sample) is not None)

    def read(self, image: bytes) -> str:
        text = recognize_image(image, self.langs)
        if self.settled or engine() != "tesseract":
            return text
        self.settled = True
        found = detect(text)
        if found and found not in self.langs and found in installed():
            self.langs = languages(self.hint, text)
            return recognize_image(image, self.langs)
        return text


# --- reading ---------------------------------------------------------------------------------------

LOCKED_NOTE = "The PDF is protected by a password; a person can enter it once to make a readable copy (the original stays as it is)."


def _pdfium_text(data: bytes) -> list[str]:
    """The text layer of every page as PDFium reads it: for a PDF pypdf cannot open (a damaged cross-reference table, no
    startxref) but PDFium repairs; pdf.js test issue19800.pdf was stored without its text (PDF corpus run 2026-12-15)."""
    import pypdfium2 as pdfium
    with _PDFIUM:
        doc = pdfium.PdfDocument(data)
        try:
            out = []
            for i in range(len(doc)):
                page = doc[i]
                textpage = page.get_textpage()
                out.append(textpage.get_text_range().replace("\r\n", "\n").replace("\r", "\n"))
                textpage.close()
                page.close()
            return out
        finally:
            doc.close()


FORM_FIELDS_MAX = 2000
FORM_TEXT_MAX = 50_000


def form_values(reader) -> str:
    """What was entered in the PDF's form fields, one "Name: value" per line (the field's description where it has one,
    else its name): the page text has the empty form only, so a filled form was not found by what was written into it
    (owner 2026-12-15: "Feldwerte mitlesen ja"). Empty fields and unticked boxes are left out; a ticked box gives its
    name. Read only, the original stays as it is."""
    try:
        fields = reader.get_fields() or {}
    except Exception:  # noqa: BLE001  a broken form: the page text still counts
        return ""
    lines: list[str] = []
    for name, f in list(fields.items())[:FORM_FIELDS_MAX]:
        value = f.get("/V")
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        value = str(value if value is not None else "").replace("\x00", "").strip()
        if not value or value == "/Off":
            continue
        label = str(f.get("/TU") or name or "").replace("\x00", "").strip()
        if f.get("/FT") == "/Btn" and value.startswith("/"):
            value = value[1:]  # the state of a box or radio button: "Yes", "Choice2"
        lines.append(f"{label}: {value}" if label else value)
    return "\n".join(lines)[:FORM_TEXT_MAX]


def _pdf(data: bytes, lang: str | None = None, rotation: dict | None = None) -> dict:
    from pypdf import PdfReader
    form, fillable = "", 0
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):  # an owner password alone (print or copy limits) opens with ""
            return {"text": "", "source": "none", "pages": None, "notes": [LOCKED_NOTE], "locked": True}
        raw = [p.extract_text() or "" for p in reader.pages]
        form = form_values(reader)
        from .pdfforms import count
        fillable = count(reader) if reader.get_fields() else 0
    except Exception:  # noqa: BLE001  whatever pypdf runs into; PDFium errors (it cannot open the file either) end in read()
        raw = _pdfium_text(data)
    pages = [t.replace("\x00", "").strip() for t in raw]
    empty = [i for i, t in enumerate(pages) if len(t) < MIN_CHARS_PER_PAGE]
    notes, source = [], "textlayer"
    turn = _Turn(rotation)
    if empty:
        eng = engine()
        if eng != "off":
            todo = empty[:settings.ocr_max_pages]
            ls = _Langs(lang, "\n".join(t for t in pages if len(t) >= MIN_CHARS_PER_PAGE)[:20000])
            for i in todo:
                try:
                    seen: dict[int, bytes] = {}  # the upright picture OSD looked at, used again when it stays upright
                    angle = turn.angle(i + 1, lambda i=i, seen=seen: seen.setdefault(0, render_page(data, i)))
                    pages[i] = ls.read(seen[0] if 0 in seen and not angle else render_page(data, i, angle=angle))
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
    # the form's values after the pages, so where each page's text starts (prints) stays as it was
    text = "\n\n".join([*(t for t in pages if t), *([form] if form else [])])
    return {"text": text, "source": source, "pages": len(pages), "notes": notes, **turn.result(), **({"form_fields": fillable} if fillable else {}),
            "prints": {"starts": starts_of(pages), "img": _hashes(data, empty)}}


# --- what incomplete scans are compared by (incomplete.py) -------------------------------------------------------

HASH_GRID = 16  # 16 x 16 cells: 256 bits, 32 bytes per page
HASH_SCALE = 0.4  # pages are rendered this small for the picture hash (about 240 x 340 pixels for A4)


def starts_of(pages: list[str]) -> list[int]:
    """Where each page's text starts in the document's text (the non-empty pages joined by a blank line); -1: a page
    without text. Kept with the document (pages.after_reading), so the page fingerprints can be made again from it."""
    out, pos, first = [], 0, True
    for t in pages:
        if not t:
            out.append(-1)
            continue
        if not first:
            pos += 2
        out.append(pos)
        pos += len(t)
        first = False
    return out


def page_hash(img) -> str:
    """A small picture fingerprint of a page for pages without a text layer: the page cropped to what is printed on it
    (so a scan shifted or scaled a little gives the same picture), shrunk to 16 x 16 cells, each cell one bit (darker than
    the middle cell or not), as 64 hex digits; "blank" for an empty page (the back of a sheet). Compared turned four ways
    (incomplete.py), so an upside-down scan matches too."""
    import numpy as np
    from PIL import Image
    g = img.convert("L")
    if g.width > 400:
        g = g.resize((400, max(1, round(g.height * 400 / g.width))), Image.Resampling.BOX)
    a = np.asarray(g, dtype=np.int16)
    dark = a < min(160, int(np.median(a)) - 60)
    rows, cols = dark.sum(axis=1), dark.sum(axis=0)
    rr, cc = np.nonzero(rows > max(1, a.shape[1] // 200))[0], np.nonzero(cols > max(1, a.shape[0] // 200))[0]
    if dark.mean() < 0.002 or len(rr) < 2 or len(cc) < 2:
        return "blank"
    crop = g.crop((int(cc[0]), int(rr[0]), int(cc[-1]) + 1, int(rr[-1]) + 1))
    cells = np.asarray(crop.resize((HASH_GRID, HASH_GRID), Image.Resampling.BOX), dtype=np.float32)
    bits = (cells < np.median(cells)).flatten()
    return np.packbits(bits).tobytes().hex()


def _hashes(data: bytes, pages: list[int]) -> dict[str, str]:
    """{page (1-based): picture fingerprint} of these pages (0-based), rendered small; a page that cannot be rendered is
    left out."""
    out = {}
    for i in pages[:settings.ocr_max_pages]:
        try:
            out[str(i + 1)] = page_hash(_pdf_render(data, i, scale=HASH_SCALE))
        except Exception:  # noqa: BLE001  a broken page: no fingerprint
            continue
    return out


def image_hash(data: bytes) -> str | None:
    """The picture fingerprint of an image file (JPEG decoded at a reduced size: quick)."""
    from PIL import Image, ImageOps
    try:
        img = Image.open(io.BytesIO(data))
        if img.format == "JPEG":
            img.draft("L", (img.width // 4 or 1, img.height // 4 or 1))
        return page_hash(ImageOps.exif_transpose(img))
    except Exception:  # noqa: BLE001  unreadable picture: no fingerprint
        return None


def page_prints(data: bytes, content_type: str) -> dict:
    """For documents read before page fingerprints existed (incomplete.backfill): the text layer of each page and the
    picture fingerprint of every page without one. No text recognition."""
    if content_type in IMAGE_TYPES:
        h = image_hash(data)
        return {"texts": [""], "img": {"1": h} if h else {}}
    if content_type != "application/pdf":
        return {"texts": [], "img": {}}
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(""):
        return {"texts": [], "img": {}}
    texts = [(p.extract_text() or "").replace("\x00", "").strip() for p in reader.pages]
    return {"texts": texts, "img": _hashes(data, [i for i, t in enumerate(texts) if len(t) < MIN_CHARS_PER_PAGE])}


def unlock_pdf(data: bytes, password: str) -> tuple[bytes, bool] | None:
    """The PDF without its password protection, as a new file (a machine-made copy for text and pictures; the original
    is never changed), and whether the PDF's permissions allow taking its pages out (the owner password, or the
    permission to assemble or change it: pages.py copies pages of the copy only then). None: the password is wrong.
    ValueError: no PDF with a password. The password is used here only and goes nowhere else."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import PdfReadError
    try:
        reader = PdfReader(io.BytesIO(data))
        if not reader.is_encrypted:
            raise ValueError("The PDF has no password.")
        how = reader.decrypt(password)
        if not how:
            return None
        copyable = _pages_copyable(reader, int(how))
        out = io.BytesIO()
        PdfWriter(clone_from=reader).write(out)
    except (PdfReadError, NotImplementedError, KeyError) as exc:
        raise ValueError(f"The PDF cannot be opened: {exc}"[:200]) from exc
    return out.getvalue(), copyable


def _pages_copyable(reader, how: int) -> bool:
    """The owner password opens everything; with the user password the permissions count: changing the document (bit 4)
    or, from revision 3 on, assembling it (bit 11: insert, rotate, delete pages)."""
    from pypdf.constants import UserAccessPermissions as U
    if how == 2:  # PasswordType.OWNER_PASSWORD
        return True
    try:
        perm = int(reader.user_access_permissions or 0)
        rev = int(reader.trailer["/Encrypt"].get_object().get("/R", 2))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False
    return bool(perm & U.MODIFY) or (rev >= 3 and bool(perm & U.ASSEMBLE_DOC))


def read(data: bytes, filename: str, content_type: str, lang: str | None = None, rotation: dict | None = None) -> dict:
    """`lang`: the language to expect when the file itself does not say (UI language or Tesseract name). `rotation`:
    the display rotation a person set per page ({"1": 90}); those pages are read turned so, the others as OSD says
    when it is sure. The result has `osd` (what OSD found per page) and `read` (the angle each recognised page was read at)."""
    name = filename.lower()
    try:
        if content_type == "application/pdf" or name.endswith(".pdf"):
            return _pdf(data, lang, rotation)
        if content_type in IMAGE_TYPES:
            eng = engine()
            prints = {"starts": [-1], "img": {"1": h} if (h := image_hash(data)) else {}}
            if eng == "off":
                return {"text": "", "source": "none", "pages": 1, "notes": ["Image without text recognition (not set up)."], "prints": prints}
            turn = _Turn(rotation)
            angle = turn.angle(1, lambda: data)
            png = data
            if angle or (eng == "ai" and content_type != "image/png"):
                png = image_png(data, angle)
            try:
                text = _Langs(lang).read(png)
                prints["starts"] = [0 if text else -1]
                return {"text": text, "source": "ai_ocr" if eng == "ai" else "ocr", "pages": 1, "notes": [], **turn.result(), "prints": prints}
            except OcrError as exc:
                return {"text": "", "source": "none", "pages": 1, "notes": [str(exc)], **turn.result(), "prints": prints}
        from . import mailtext, officetext
        if name.endswith((".eml", ".msg")) or content_type in MAIL_TYPES or (content_type.startswith("text/") and mailtext.looks_like_mail(data)):
            try:
                return mailtext.read(data, filename)
            except (ValueError, KeyError, IndexError) as exc:
                return {"text": "", "source": "none", "pages": None, "notes": [f"{filename} cannot be read as a mail: {exc}"]}
        if name.endswith(officetext.EXTENSIONS) or (data[:4] == b"PK\x03\x04" and officetext.kind_of(data, filename)):
            try:
                return officetext.read(data, filename)
            except officetext.Unsafe as exc:
                return {"text": "", "source": "none", "pages": None, "notes": [f"{filename} was not read: {exc}."]}
        if content_type.startswith("text/") or name.endswith((".txt", ".md", ".csv")):
            return {"text": data.decode("utf-8-sig", errors="replace")[:500_000], "source": "text", "pages": None, "notes": []}
    except Exception as exc:  # broken file: store it, but without text
        return {"text": "", "source": "none", "pages": None, "notes": [f"{filename} cannot be read: {exc}"]}
    return {"text": "", "source": "none", "pages": None, "notes": []}
