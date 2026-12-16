"""Searchable archive copy of a document (export, owner 2026-12-15: „export wie bei paperless?“ – „ich möchte alles“).

A PDF of the document as Docs shows it: the original pages copied as they are (content and image streams are never
decoded or encoded again), turned as shown, and on every page that has no text of its own an invisible text layer from
Tesseract (`textonly_pdf`: text in render mode 3 with the GlyphLessFont), laid over the page. It is a machine-made copy
for finding things outside Docs (an export folder, a PDF viewer's search); the original stays as it is. No OCRmyPDF
(MPL-2.0 and Ghostscript): only pypdf, PDFium and the Tesseract program Docs already uses.

Runs in the reader child process (sandbox_server `archive`): the file came from outside. Text recognition is asked back
from Docs there (reading.ask_parent), as for reading; in the sandbox container it runs Tesseract itself.

Also the working version (working.py, owner 2026-12-16): the whole PDF is taken over (attachments such as the invoice
XML of a ZUGFeRD PDF, the form, bookmarks, links), only active content is left out (JavaScript, actions that run on
opening or on a field, launching programs, sending forms), so that the browser's PDF viewer can show it safely.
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


def archive_pdf(data: bytes, content_type: str, turns: dict[str, int], langs: list[str] | None) -> dict:
    """{"pdf": bytes, "pages": n, "layered": [pages that got a text layer], "turned": [pages turned], "stripped": [active
    content left out]}. ArchiveError/ValueError: not possible."""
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
    w = PdfWriter(clone_from=r)  # everything of the PDF; streams are copied as they are
    stripped = strip_active(w)
    layered, turned = [], []
    for i in range(n):
        page = w.pages[i]
        turn = int(turns.get(str(i + 1), 0)) % 360
        if turn:
            page.rotate(turn)
            turned.append(i + 1)
        if langs is None or (i < len(texts) and texts[i].strip()):  # None: no text recognition here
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
    w.add_metadata({"/Producer": "Docs", "/Creator": "Docs – working version: the original pages, turned as shown, with an invisible text layer where "
                                                    "they had no text; machine-made, the original is kept unchanged"})
    out = io.BytesIO()
    w.write(out)
    return {"pdf": out.getvalue(), "pages": n, "layered": layered, "turned": turned, "stripped": stripped}


# Actions that do something beyond showing the document: they are left out of the copy (links, GoTo and named
# actions stay).
ACTIVE = {"/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/ResetForm", "/Rendition", "/Movie", "/Sound", "/RichMediaExecute",
          "/GoToE", "/Hide", "/SetOCGState", "/Trans", "/GoTo3DView"}


def strip_active(w) -> list[str]:
    """Leave out what runs code or acts on its own: document JavaScript, open and close actions (/OpenAction, /AA), the
    additional actions of pages, annotations and form fields, and active link actions. Returns what was found."""
    found: set[str] = set()
    root = w.root_object
    if "/OpenAction" in root:
        act = root["/OpenAction"].get_object()
        if not isinstance(act, list) and getattr(act, "get", None) is not None and _active(act):  # a view to open at stays
            del root["/OpenAction"]
            found.add("open action")
    if "/AA" in root:
        del root["/AA"]
        found.add("document actions")
    names = root.get("/Names")
    if names is not None and "/JavaScript" in names.get_object():
        del names.get_object()["/JavaScript"]
        found.add("JavaScript")
    form = root.get("/AcroForm")
    if form is not None and "/XFA" in form.get_object():  # XFA forms run their own scripts; the AcroForm fields stay
        del form.get_object()["/XFA"]
        found.add("XFA form")
    seen: set[int] = set()

    def clean(obj) -> None:
        obj = obj.get_object()
        if id(obj) in seen or getattr(obj, "get", None) is None:
            return
        seen.add(id(obj))
        if "/AA" in obj:
            del obj["/AA"]
            found.add("field or page actions")
        act = obj.get("/A")
        if act is not None and getattr(act.get_object(), "get", None) is not None and _active(act.get_object()):
            del obj["/A"]
            found.add("active links")
        for kid in obj.get("/Kids") or []:
            clean(kid)
        if obj.get("/Parent") is not None:  # a widget's field (and its parents), also when /Fields does not list it
            clean(obj["/Parent"])

    def outline(item, depth: int = 0) -> None:  # bookmarks: each can carry an action
        while item is not None and depth < 10000:
            it = item.get_object()
            if id(it) in seen:
                return
            clean(it)
            if it.get("/First") is not None:
                outline(it["/First"], depth + 1)
            item = it.get("/Next")
            depth += 1

    for page in w.pages:
        clean(page)
        for a in page.get("/Annots") or []:
            clean(a)
    if form is not None:
        for f in form.get_object().get("/Fields") or []:
            clean(f)
    if root.get("/Outlines") is not None and root["/Outlines"].get_object().get("/First") is not None:
        outline(root["/Outlines"].get_object()["/First"])
    return sorted(found)


def _active(act, depth: int = 0) -> bool:
    """Whether an action (or one chained after it in /Next) is active."""
    if depth > 20:
        return True
    if act.get("/S") in ACTIVE:
        return True
    if act.get("/S") == "/URI":  # only web and mail links; javascript:, file: and the like are active
        uri = str(act.get("/URI") or "").strip().lower()
        if not uri.startswith(("http://", "https://", "mailto:")):
            return True
    nxt = act.get("/Next")
    if nxt is None:
        return False
    nxt = nxt.get_object()
    items = nxt if isinstance(nxt, list) else [nxt]
    return any(_active(x.get_object(), depth + 1) for x in items if getattr(x.get_object(), "get", None) is not None)


def _visual_width(page) -> float:
    """Width in points of the page as shown (its own /Rotate and the display turn)."""
    total = (int(page.get("/Rotate", 0) or 0)) % 360  # page.rotate() above already added the display turn
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    return h if total in (90, 270) else w
