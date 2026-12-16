"""Pages of a document, without ever changing its original (Top 10 of the Paperless-ngx comparison, #6 and #8; the owner
on 2026-12-13: „und alles Offene dann auch noch umsetzen.“). Paperless edits the original file for this; Docs never does.

- **Rotation** is a display attribute per page (`Document.page_state["rotation"]`, {"1": 180}, clockwise): page
  pictures, the thumbnail, the large view and the PNG for agents are turned, the original stays as it was. Before a page
  is recognised, Tesseract's orientation detection (OSD, `--psm 0`) looks at it (reading.py); when it is sure, the page
  is read upright and the turn is *proposed* (`page_state["proposed"]`), shown on the stack and the document page to
  take or leave (`document.rotate` with `proposal`), and undone the same way. Turning a page that was recognised at
  another angle reads the document again, so the text follows the page.
- **Split and merge** make *new* documents from copied pages: a new PDF is assembled with pypdf, which copies a page's
  objects (content and image streams) as they are – nothing is decoded or encoded again; a turned page gets `/Rotate`
  in its page dictionary only. JPEG and PNG pictures become PDF pages the same way (their compressed data is embedded
  unchanged). The original stays byte for byte and is linked as the source (`document_link` kinds `split_from`,
  `merged_from`); the new file is marked as made by Docs (`check_detail.derived`, PDF producer "Docs").
- **Separator sheets** (#8): a sheet Docs prints (`paper.separator_sheet`, seven languages) carries the QR code
  `DOCS:SEPARATOR`. A source (folder, scanner share, cloud folder) with "separator sheets" on splits a batch scan at
  these sheets: each run of pages between two sheets becomes its own document (copied pages, the sheets left out), the
  batch scan itself stays as the source document (filed, not read again). Off by default, also for existing sources.
  An **ASN sheet** (`paper.asn_sheets`, owner 2026-12-15) is a separator sheet that carries an ASN in its code
  (`DOCS:SEPARATOR:ASN00123`): the document after it gets that number, the sheet stays with the paper original.
- **Blank pages:** a page without text whose picture is empty (reading.page_hash) right after a sheet is the back of
  that sheet and never becomes a document; a source with "leave out blank pages" on leaves out every blank page of a
  scan – in copied pages, the scan itself stays as the source document, unchanged.

Splitting and merging create documents and so are `write` for people and agents alike; nothing here deletes anything.
With the other kinds of files:
- a **password-protected PDF** (pdflock.py) shows, turns and reads the pages of its unlocked copy, once a person made
  one; split and merge copy that copy's pages only when the PDF's own permissions allow taking pages out (assembling,
  noted when it was opened; 422 `not_copyable` otherwise), and before it was opened they answer 422 `pdf_locked`;
- a **mail or an Office file** has no pages to copy (422 `not_copyable`);
- a document **another app owns** (ERP link) is read-only for people: turning, splitting, merging and "not a duplicate"
  answer 409 `app_owned` (documents._doc); an app's service token cannot run these commands at all (403 `app_scope`,
  apps.APP_COMMANDS) – the app keeps its file as it sent it and sends a new version instead.
Files from outside are parsed in the sandbox when one is set up (ops `codes` and `assemble`, sandbox_server.py)."""
import base64
import io
import json
import struct
import zipfile
from datetime import datetime, timezone
from pathlib import PurePath

from sqlalchemy import select

from . import models as m
from . import schemas as s
from . import storage
from .auditlog import audit
from .commands import REGISTRY, CommandError, Context, command

ANGLES = (0, 90, 180, 270)
SEPARATOR = "DOCS:SEPARATOR"
ASN_SHEET = SEPARATOR + ":"  # + the label of an ASN ("DOCS:SEPARATOR:ASN00123"): a separator sheet that numbers the next document
MAX_PAGES = 500  # pages read for separator sheets, and pages of one new document
MAX_PARTS = 100  # new documents of one split
MAX_MERGE = 100  # documents of one merge
PAGED = ("application/pdf", "image/png", "image/jpeg", "image/webp", "image/tiff", "image/gif", "image/bmp")


# --- the page state of a document --------------------------------------------------------------------------------

def state(doc: m.Document) -> dict:
    """The page state with its three parts always there; other parts (`prints`: where each page's text starts and the
    picture fingerprints of pages without text, incomplete.py) are kept as they are."""
    st = doc.page_state or {}
    return {**st, "rotation": dict(st.get("rotation") or {}), "proposed": dict(st.get("proposed") or {}), "read": dict(st.get("read") or {})}


def rotation(doc: m.Document) -> dict[str, int]:
    return {k: int(v) for k, v in ((doc.page_state or {}).get("rotation") or {}).items() if int(v) in ANGLES and int(v)}


def angle_of(doc: m.Document, page: int) -> int:
    return rotation(doc).get(str(page), 0)


def open_proposals(doc: m.Document) -> dict[str, dict]:
    """Proposed rotations not taken and not dismissed: {page: {angle, confidence}}."""
    rot = rotation(doc)
    return {k: {"angle": int(v["angle"]), "confidence": v.get("confidence")} for k, v in ((doc.page_state or {}).get("proposed") or {}).items()
            if not v.get("dismissed") and int(v.get("angle") or 0) != rot.get(k, 0)}


def after_reading(doc: m.Document, result: dict) -> None:
    """Keep what reading found about the pages: the angle each recognised page was read at, and OSD's sure findings as
    proposals (a dismissed proposal of the same angle stays dismissed; pages turned by a person are not proposed)."""
    from .reading import OSD_MIN_CONFIDENCE
    st = state(doc)
    st["read"] = {str(k): int(v) for k, v in (result.get("read") or {}).items()}
    old = st["proposed"]
    new = {}
    for k, v in (result.get("osd") or {}).items():
        if k in st["rotation"] or not v.get("angle") or float(v.get("confidence") or 0) < OSD_MIN_CONFIDENCE:
            continue
        keep = old.get(k) or {}
        new[k] = {"angle": int(v["angle"]), "confidence": v.get("confidence"),
                  **({"dismissed": True} if keep.get("dismissed") and int(keep.get("angle") or 0) == int(v["angle"]) else {})}
    for k, v in old.items():  # pages not read now (a person turned them, or no OCR this time) keep their proposal
        if k not in (result.get("osd") or {}) and k not in new:
            new[k] = v
    st["proposed"] = new
    st.pop("prints", None)
    if isinstance(result.get("prints"), dict):  # the page fingerprints of incomplete scans are made from these (incomplete.py)
        from .incomplete import keep_prints
        st["prints"] = keep_prints(doc.text, result["prints"])
    doc.page_state = st if any(st.values()) else None


def pageable(f: m.StoredFile) -> bool:
    return f.content_type in PAGED


# --- PDFs assembled from copied pages (pure functions; in the sandbox when one is set up) ---------------------------

class NotCopyable(ValueError):
    """A page that cannot be copied without encoding it again (an image type Docs cannot embed as it is, an encrypted PDF)."""


def _one_page_pdf(width: int, height: int, xobject: bytes, stream: bytes, dpi: tuple[float, float] | None, turn: int) -> bytes:
    """A PDF with one page that shows one image XObject; the page size follows the image's resolution (or A4 width)."""
    if dpi and 50 <= dpi[0] <= 2400 and 50 <= dpi[1] <= 2400:
        w_pt, h_pt = width * 72 / dpi[0], height * 72 / dpi[1]
    else:
        w_pt = 595.28 if width <= height else 841.89
        h_pt = w_pt * height / width
    content = f"q {w_pt:.2f} 0 0 {h_pt:.2f} 0 0 cm /Im0 Do Q".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] /Contents 4 0 R "
             f"/Resources << /XObject << /Im0 5 0 R >> >>" + (f" /Rotate {turn}" if turn else "") + " >>").encode(),
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            xobject[:-2] + b" /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"]
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


_EXIF_TURN = {3: 180, 6: 90, 8: 270}  # EXIF orientation → clockwise turn (mirrored ones are rare and left as they are)


def jpeg_pdf(data: bytes) -> bytes:
    """A JPEG as a one-page PDF: the JPEG bytes are the image stream (DCTDecode), not decoded."""
    from PIL import Image
    img = Image.open(io.BytesIO(data))  # reads the header only
    space = {"L": "/DeviceGray", "RGB": "/DeviceRGB", "CMYK": "/DeviceCMYK"}.get(img.mode)
    if space is None or img.format != "JPEG":
        raise NotCopyable(f"JPEG in mode {img.mode}")
    decode = " /Decode [1 0 1 0 1 0 1 0]" if img.mode == "CMYK" and "adobe" in img.info else ""
    try:
        turn = _EXIF_TURN.get(img.getexif().get(0x0112) or 1, 0)
    except Exception:  # noqa: BLE001  broken EXIF: no turn
        turn = 0
    x = (f"<< /Type /XObject /Subtype /Image /Width {img.width} /Height {img.height} /ColorSpace {space} "
         f"/BitsPerComponent 8 /Filter /DCTDecode{decode} >>").encode()
    return _one_page_pdf(img.width, img.height, x, data, img.info.get("dpi"), turn)


def png_pdf(data: bytes) -> bytes:
    """A PNG as a one-page PDF: its compressed image data (IDAT) is the image stream (FlateDecode with the PNG predictor),
    not decoded. Grey, RGB and palette images without transparency channel and without interlacing."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise NotCopyable("not a PNG")
    pos, idat, plte, ihdr, dpi = 8, bytearray(), b"", None, None
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = body
        elif kind == b"IDAT":
            idat += body
        elif kind == b"pHYs" and len(body) == 9 and body[8] == 1:  # pixels per metre
            px, py = struct.unpack(">II", body[:8])
            dpi = (px * 0.0254, py * 0.0254)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if ihdr is None or not idat:
        raise NotCopyable("PNG without image data")
    width, height, depth, colour, _, _, interlace = ihdr
    if interlace or colour not in (0, 2, 3) or depth not in (1, 2, 4, 8, 16) or (colour == 2 and depth not in (8, 16)) or (colour == 3 and depth == 16):
        raise NotCopyable("PNG with transparency, interlacing or an unusual depth")
    colors = {0: 1, 2: 3, 3: 1}[colour]
    if colour == 3:
        space = f"[/Indexed /DeviceRGB {len(plte) // 3 - 1} <{plte.hex()}>]"
    else:
        space = "/DeviceGray" if colour == 0 else "/DeviceRGB"
    x = (f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} /ColorSpace {space} /BitsPerComponent {depth} "
         f"/Filter /FlateDecode /DecodeParms << /Predictor 15 /Colors {colors} /BitsPerComponent {depth} /Columns {width} >> >>").encode()
    return _one_page_pdf(width, height, x, bytes(idat), dpi, 0)


def as_pdf(data: bytes, content_type: str) -> bytes:
    if content_type == "application/pdf":
        return data
    if content_type == "image/jpeg":
        return jpeg_pdf(data)
    if content_type == "image/png":
        return png_pdf(data)
    raise NotCopyable(f"{content_type} pages cannot be copied without encoding them again (PDF, JPEG and PNG can)")


def assemble(sources: list[tuple[bytes, str]], outputs: list[list[tuple[int, int, int]]], producer: str = "Docs") -> list[bytes]:
    """New PDFs from copied pages: `outputs` holds per new PDF its pages as (source index, 0-based page, clockwise turn).
    ValueError: a page that does not exist; NotCopyable: see above."""
    from pypdf import PdfReader, PdfWriter
    readers: dict[int, PdfReader] = {}

    def reader(i: int) -> PdfReader:
        if i not in readers:
            data, ctype = sources[i]
            r = PdfReader(io.BytesIO(as_pdf(data, ctype)))
            if r.is_encrypted and not r.decrypt(""):
                raise NotCopyable("the PDF is encrypted")
            readers[i] = r
        return readers[i]

    out = []
    for pages in outputs:
        if not pages or len(pages) > MAX_PAGES:
            raise ValueError(f"A new document needs 1 to {MAX_PAGES} pages.")
        w = PdfWriter()
        for src, index, turn in pages:
            r = reader(src)
            if not 0 <= index < len(r.pages):
                raise ValueError(f"No such page: {index + 1} (the document has {len(r.pages)}).")
            page = w.add_page(r.pages[index])
            if turn % 360:
                page.rotate(turn % 360)  # /Rotate in the page dictionary; the content stays as it is
        w.add_metadata({"/Producer": producer, "/Creator": "Docs – pages copied from the original, not encoded again"})
        buf = io.BytesIO()
        w.write(buf)
        out.append(buf.getvalue())
    return out


def pack(sources: list[tuple[bytes, str]], outputs: list[list[tuple[int, int, int]]]) -> tuple[bytes, str]:
    """The sources (stored, uncompressed) and the plan as one body for the sandbox's `assemble`."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for i, (data, _) in enumerate(sources):
            z.writestr(str(i), data)
    return buf.getvalue(), json.dumps({"types": [c for _, c in sources], "outputs": outputs}, separators=(",", ":"))


def unpack(body: bytes, plan: str) -> tuple[list[tuple[bytes, str]], list[list[tuple[int, int, int]]]]:
    spec = json.loads(plan)
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        sources = [(z.read(str(i)), str(t)) for i, t in enumerate(spec["types"])]
    return sources, [[(int(a), int(b), int(c)) for a, b, c in o] for o in spec["outputs"]]


# --- QR codes on pages (separator sheets, ASN labels) -----------------------------------------------------------

def read_codes(data: bytes, content_type: str, max_pages: int = 1, scale: float = 4.0) -> dict:
    """{"count": pages, "pages": [[QR texts of page 1], …]} for the first `max_pages` pages (0: only the count).
    ImportError without zxing-cpp."""
    from PIL import Image, ImageOps

    from . import reading
    count = reading.page_count(data) if content_type == "application/pdf" else 1
    pages: list[list[str]] = []
    if max_pages <= 0:
        return {"count": count, "pages": pages}
    import zxingcpp
    for i in range(min(count, max_pages)):
        if content_type == "application/pdf":
            img = reading._pdf_render(data, i, scale=scale)
        else:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        found = zxingcpp.read_barcodes(img.convert("L"), formats=zxingcpp.BarcodeFormat.QRCode)  # type: ignore[arg-type]
        pages.append([r.text for r in found if r.text])
    return {"count": count, "pages": pages}


def sheet_mark(codes: list[str]) -> str | None:
    """None: the page is no sheet of Docs; "": a separator sheet; else the ASN label an ASN sheet carries."""
    for c in codes:
        c = c.strip()
        if c == SEPARATOR:
            return ""
        if c.startswith(ASN_SHEET) and 0 < len(c) - len(ASN_SHEET) <= 40:
            return c[len(ASN_SHEET):]
    return None


class Batch(s.BaseModel):
    parts: list[list[int]] = []
    sheets: list[int] = []
    asn: list[str | None] = []  # per part: the label of the ASN sheet before it
    blank: list[int] = []  # blank pages left out


def batch_parts(pages: list[list[str]], blanks: set[int] | frozenset[int] = frozenset(), drop_blank: bool = False,
                count: int | None = None) -> Batch | None:
    """The runs of pages (1-based) between Docs' sheets, the sheets, each run's ASN (from an ASN sheet before it) and the
    blank pages left out: blank pages right after a sheet (its back, printed on one side only) always, every blank page
    with `drop_blank`; a run of blank pages only is no document. `pages`: the QR codes of each page (empty lists when
    only blank pages are looked for; `count` pages). None when there is nothing to split or leave out."""
    n = max(len(pages), count or 0)
    out = Batch()
    run: list[int] = []
    asn: str | None = None
    pending: str | None = None
    after_sheet = False

    def close() -> None:
        nonlocal run
        if run:
            out.parts.append(run)
            out.asn.append(asn)
        run = []
    for i in range(1, n + 1):
        mark = sheet_mark(pages[i - 1]) if i <= len(pages) else None
        if mark is not None:
            close()
            out.sheets.append(i)
            pending = mark or pending
            after_sheet = True
            continue
        if i in blanks and (drop_blank or after_sheet):
            out.blank.append(i)
            continue
        after_sheet = False
        if not run:
            asn, pending = pending, None
        run.append(i)
    close()
    if out.sheets or drop_blank:  # a part of blank pages only (and nothing else) is no document
        keep = [(p, a) for p, a in zip(out.parts, out.asn) if any(x not in blanks for x in p)]
        out.blank += [x for p in out.parts if all(x in blanks for x in p) for x in p]
        out.parts, out.asn = [p for p, _ in keep], [a for _, a in keep]
    out.blank.sort()
    if not out.sheets and not out.blank:
        return None
    return out


def separator_parts(pages: list[list[str]]) -> tuple[list[list[int]], list[int]] | None:
    """The runs of pages (1-based) between separator sheets, and the sheets' pages; None when there is no sheet."""
    b = batch_parts(pages)
    return (b.parts, b.sheets) if b is not None and b.sheets else None


def blank_pages(doc: m.Document) -> list[int]:
    """The pages reading found blank (no text, also none recognised, and an empty picture), 1-based."""
    prints = (doc.page_state or {}).get("prints") or {}
    starts = [int(x) for x in prints.get("starts") or []]
    img = prints.get("img") or {}
    return sorted(int(k) for k, v in img.items() if v == "blank" and str(k).isdigit() and 0 < int(k) <= len(starts)
                  and starts[int(k) - 1] == -1)


# --- the separator sheet ---------------------------------------------------------------------------------------------

SHEET_LANGS = ("de", "en", "fr", "es", "it", "zh", "ja")
SHEET_TEXT: dict[str, tuple[str, str, str, str]] = {
    "de": ("TRENNBLATT", "Zwischen zwei Dokumente in den Einzug des Scanners legen.",
           "Docs teilt den Stapelscan hier in einzelne Dokumente; dieses Blatt wird nicht übernommen.",
           "Beide Seiten tragen den Code: ein Blatt reicht auch beim beidseitigen Scannen."),
    "en": ("SEPARATOR SHEET", "Put this sheet between two documents in the scanner's feeder.",
           "Docs splits the batch scan here into separate documents; this sheet is not kept.",
           "Both sides carry the code: one sheet is enough for double-sided scanning too."),
    "fr": ("FEUILLE DE SÉPARATION", "Placez cette feuille entre deux documents dans le chargeur du scanner.",
           "Docs divise ici la numérisation par lots en documents séparés ; cette feuille n'est pas conservée.",
           "Le code figure des deux côtés : une feuille suffit aussi en recto verso."),
    "es": ("HOJA SEPARADORA", "Coloque esta hoja entre dos documentos en el alimentador del escáner.",
           "Docs divide aquí el escaneo por lotes en documentos separados; esta hoja no se conserva.",
           "Ambas caras llevan el código: una hoja basta también para escanear a doble cara."),
    "it": ("FOGLIO SEPARATORE", "Inserire questo foglio tra due documenti nell'alimentatore dello scanner.",
           "Docs divide qui la scansione in blocco in documenti separati; questo foglio non viene conservato.",
           "Il codice è su entrambi i lati: basta un foglio anche per la scansione fronte/retro."),
    "zh": ("分隔页", "将此页放在扫描仪进纸器中的两份文件之间。", "Docs 会在此处将批量扫描拆分为单独的文件；此页不会保留。",
           "两面都印有此码：双面扫描时一页也足够。"),
    "ja": ("区切りシート", "スキャナーの給紙トレイで、2つの書類の間にこのシートを入れてください。",
           "Docs はここで一括スキャンを個別の書類に分けます。このシートは保存されません。",
           "両面にコードがあるので、両面スキャンでも1枚で足ります。"),
}


ASN_SHEET_TEXT: dict[str, tuple[str, str, str, str]] = {
    "de": ("ASN-BLATT", "Vor das Dokument legen und mit dem Papier aufbewahren.",
           "Docs gibt dem folgenden Dokument diese Nummer; beim Teilen an Trennblättern fällt das Blatt im Scan weg.",
           "Beide Seiten tragen den Code: beidseitig gedruckt reicht ein Blatt auch beim beidseitigen Scannen."),
    "en": ("ASN SHEET", "Put this sheet in front of the document and keep it with the paper.",
           "Docs gives the document after it this number; when the scan is split at separator sheets, the sheet is left out.",
           "Both sides carry the code: printed double-sided, one sheet is enough for double-sided scanning too."),
    "fr": ("FEUILLE ASN", "Placez cette feuille devant le document et conservez-la avec le papier.",
           "Docs attribue ce numéro au document qui suit ; si la numérisation est divisée aux feuilles de séparation, la feuille est retirée.",
           "Le code figure des deux côtés : imprimée en recto verso, une feuille suffit aussi en numérisation recto verso."),
    "es": ("HOJA ASN", "Coloque esta hoja delante del documento y guárdela con el papel.",
           "Docs asigna este número al documento siguiente; si el escaneo se divide en las hojas separadoras, la hoja se omite.",
           "Ambas caras llevan el código: impresa a doble cara, una hoja basta también para escanear a doble cara."),
    "it": ("FOGLIO ASN", "Mettere questo foglio davanti al documento e conservarlo con la carta.",
           "Docs assegna questo numero al documento che segue; se la scansione viene divisa ai fogli separatori, il foglio viene tolto.",
           "Il codice è su entrambi i lati: stampato fronte/retro, basta un foglio anche per la scansione fronte/retro."),
    "zh": ("ASN 页", "将此页放在文件前面，并与纸质文件一起保存。", "Docs 会将此编号分配给其后的文件；在分隔页处拆分扫描时，此页会被去掉。",
           "两面都印有此码：双面打印时，双面扫描也只需一页。"),
    "ja": ("ASN シート", "このシートを書類の前に置き、紙の原本と一緒に保管してください。",
           "Docs は後に続く書類にこの番号を付けます。区切りシートで分けるとき、このシートは除かれます。",
           "両面にコードがあります。両面印刷すれば、両面スキャンでも1枚で足ります。"),
}


def _sheets_pdf(lang: str, texts: dict[str, tuple[str, str, str, str]], sheets: list[tuple[str, str, str]]) -> tuple[bytes, str]:
    """Printable A4 sheets of Docs, two pages each (front and back carry the same code): per sheet its QR code, the big
    line under it (the code itself, or the ASN) and a small one (the paper place); with the sheet's title and how to use
    it. Chinese and Japanese need the Noto font (cjk.py); without it the sheets are in English."""
    from . import cjk
    from .paper import _esc, _pdf, _qr_ops
    from .reply import MM, PAGE_H, PAGE_W, text_width, wrap
    lang = lang if lang in texts else "en"
    title, *lines = texts[lang]
    font = None
    if lang in ("zh", "ja"):
        every = title + "".join(lines) + "".join(b + c for _, b, c in sheets)
        _, path = cjk.font_for(every, lang, load=False)
        if path is None:
            lang, (title, *lines) = "en", texts["en"]
        else:
            font = cjk.embed(path, every + " ")

    def width(t: str, size: float, bold: bool = False) -> float:
        return font.width(t, size) if font is not None and not t.isascii() else text_width(t, size, bold)

    def put(ops: list[bytes], x: float, y: float, text: str, size: float, bold: bool = False) -> None:
        if font is not None and not text.isascii():
            ops.append(b"BT /F3 %.1f Tf %.2f %.2f Td " % (size, x, y) + font.encode(text) + b" Tj ET")
        else:
            ops.append(f"BT /F{1 if bold else 2} {size:.1f} Tf {x:.2f} {y:.2f} Td ({_esc(text)}) Tj ET".encode("cp1252", "replace"))

    def fit(text: str, size: float, bold: bool, room: float) -> float:
        while size > 10 and width(text, size, bold) > room:
            size -= 1
        return size

    pages: list[bytes] = []
    for code, big, small in sheets:
        ops: list[bytes] = [b"0 0 0 rg", f"0 {PAGE_H - 18 * MM:.2f} {PAGE_W:.2f} {18 * MM:.2f} re f".encode(),  # a band to find it in a pile
                            f"0 0 {PAGE_W:.2f} {10 * MM:.2f} re f".encode()]
        size = fit(title, 34.0, True, PAGE_W - 40 * MM)
        put(ops, (PAGE_W - width(title, size, True)) / 2, PAGE_H - 45 * MM, title, size, True)
        q = 95 * MM
        ops.append(" ".join(_qr_ops(code, (PAGE_W - q) / 2, PAGE_H - 60 * MM - q, q)).encode())
        bold = big != code
        size = fit(big, 40.0 if bold else 11.0, bold, PAGE_W - 40 * MM)
        y = PAGE_H - 67 * MM - q - (size - 11)
        put(ops, (PAGE_W - width(big, size, bold)) / 2, y, big, size, bold)
        if small:
            y -= 22
            put(ops, (PAGE_W - width(small, 14)) / 2, y, small, 14)
        y = min(y - 18 * MM, PAGE_H - 85 * MM - q)
        for line in lines:
            for part in wrap(line, 13, PAGE_W - 50 * MM, False, width):
                put(ops, (PAGE_W - width(part, 13)) / 2, y, part, 13)
                y -= 18
            y -= 8
        page = b"\n".join(ops)
        pages += [page, page]
    if font is not None:
        return cjk.pdf(pages, font), lang
    return _pdf(pages), lang


def separator_pdf(lang: str) -> tuple[bytes, str]:
    """The printable separator sheet (A4, two pages: front and back carry the same code) and the language it is in."""
    return _sheets_pdf(lang, SHEET_TEXT, [(SEPARATOR, SEPARATOR, "")])


def asn_sheets_pdf(lang: str, labels: list[tuple[str, str]]) -> tuple[bytes, str]:
    """ASN sheets (owner 2026-12-15): per ASN an A4 sheet of two pages with the code DOCS:SEPARATOR:<label> (the label
    without blanks, as on a label's QR code), the ASN big and the paper place under it. `labels`: (ASN, place)."""
    return _sheets_pdf(lang, ASN_SHEET_TEXT, [(ASN_SHEET + a.replace(" ", ""), a, place) for a, place in labels])


# --- making documents from pages ----------------------------------------------------------------------------------

def _label(pages: list[int]) -> str:
    """1, 2, 3, 5 → "1–3, 5" (for file names of new documents)."""
    out: list[str] = []
    i = 0
    while i < len(pages):
        j = i
        while j + 1 < len(pages) and pages[j + 1] == pages[j] + 1:
            j += 1
        out.append(str(pages[i]) if i == j else f"{pages[i]}–{pages[j]}")
        i = j + 1
    return ", ".join(out)


def _make(session, sources: list[tuple[bytes, str]], outputs: list[list[tuple[int, int, int]]]) -> list[bytes]:
    from . import sandbox
    try:
        return sandbox.assemble(sources, outputs)
    except NotCopyable as exc:
        raise CommandError(f"The pages cannot be copied without encoding them again: {exc}", 422, code="not_copyable") from exc
    except ValueError as exc:
        raise CommandError(str(exc), 400, code="no_page") from exc


def _derived(session, new: m.Document, how: str, origin: list[dict]) -> None:
    """Mark the new document's file as made by Docs from pages of others (it is not an original)."""
    from .filing import main_file
    f = main_file(new)
    f.check_detail = {**(f.check_detail or {}), "derived": {"how": how, "from": origin}}


def _origin(d: m.Document, f: m.StoredFile, pages: list[int]) -> dict:
    """Where copied pages came from; `unlocked`: from the unlocked copy of a password-protected PDF; `rendered`: from the
    machine-made PDF of a web page or an Office file (render.py)."""
    how = (f.check_detail or {}).get("derived") if f.role == "derived" else None
    return {"document_id": d.id, "file_id": f.id, "sha256": f.sha256, "pages": pages,
            **({"unlocked": True} if how == "unlocked" else {}), **({"rendered": True} if how == "rendered" else {})}


def _link(session, new_id: str, source_id: str, kind: str) -> None:
    from .reply import DocLink
    if session.get(DocLink, (new_id, source_id, kind)) is None:
        session.add(DocLink(document_id=new_id, target_id=source_id, kind=kind))


def _route_of(session, doc: m.Document) -> bool:
    from .auth import Space
    sp = session.get(Space, doc.space_id) if doc.space_id else None
    return sp is not None and sp.kind == "inbox"


def split_into(ctx: Context, d: m.Document, parts: list[list[int]], how: str = "split", titles: list[str] | None = None,
               source: str | None = None, data: bytes | None = None, f: m.StoredFile | None = None) -> list[m.Document]:
    """New documents from runs of pages of `d` (1-based page numbers): each a PDF of copied pages, turned as the pages
    are shown, linked to `d` (split_from), in `d`'s space (from the shared inbox: each part goes to its own recipient)."""
    from . import duplicates
    from .filing import add_document, main_file
    f = f or main_file(d)
    data = storage.get(f.storage_key) if data is None else data
    pdfs = _make(ctx.session, [(data, f.content_type)], [[(0, p - 1, angle_of(d, p)) for p in part] for part in parts])
    stem = PurePath(f.filename).stem[:150] or "document"
    route = _route_of(ctx.session, d)
    made = []
    for i, (part, pdf) in enumerate(zip(parts, pdfs)):
        title = ((titles or [])[i] if i < len(titles or []) else "") or None
        new = add_document(ctx.session, pdf, f"{stem} ({_label(part)}).pdf", "application/pdf", ctx.actor, source=source or how,
                           title=title, space_id=d.space_id, route=route)
        _derived(ctx.session, new, how, [_origin(d, f, part)])
        _link(ctx.session, new.id, d.id, "split_from")
        duplicates.refresh(ctx.session, new, text_changed=False, recheck_text=False)  # made from the source's pages: not its duplicate
        audit(ctx.session, ctx.actor, "split_from", new.id, {"source": d.id, "pages": part, "how": how})
        made.append(new)
    ctx.session.flush()
    return made


def _count(f: m.StoredFile) -> int:
    if f.pages:
        return f.pages
    if f.content_type != "application/pdf":
        return 1
    from . import sandbox
    try:
        return int(sandbox.codes(storage.get(f.storage_key), f.content_type, 0)["count"])
    except (ValueError, ImportError):
        return 0


def _paged_file(d: m.Document, copy: bool = False) -> m.StoredFile:
    """The file whose pages are shown, turned and (`copy`: split, merge) copied: the original, the unlocked copy of a
    password-protected PDF, or the machine-made PDF of a web page or an Office file (see the module's docstring for what
    is refused)."""
    from . import reading
    from .filing import main_file, rendered_file, unlocked_file
    f = main_file(d)
    if not pageable(f) and (r := rendered_file(d)) is not None:
        return r
    if not pageable(f):
        mail = f.content_type in reading.MAIL_TYPES or d.text_source == "mail"
        office = d.text_source in ("office", "docx") or f.filename.lower().rsplit(".", 1)[-1] in ("docx", "xlsx", "pptx", "odt", "ods", "odp")
        if copy and (mail or office):
            raise CommandError(f"{'A mail' if mail else 'An Office file'} has no pages that could be copied; only PDFs and pictures "
                               "can be split or merged.", 422, code="not_copyable")
        raise CommandError("This file type has no pages.", 400, code="no_pages")
    if f.content_type == "application/pdf" and (d.fields or {}).get("_locked") is True:
        u = unlocked_file(d)
        if u is None:
            raise CommandError("The PDF is protected by a password: open it once with its password first.", 422, code="pdf_locked")
        if copy and not (u.check_detail or {}).get("pages_copyable"):
            raise CommandError("The PDF's protection does not allow taking its pages out; only the owner of the PDF can allow it "
                               "(the readable copy is for text and pictures).", 422, code="not_copyable")
        return u
    return f


def turned(d: m.Document) -> bool:
    """Whether a person (or an accepted proposal) turned any page: then "as shown" differs from the original."""
    return bool(rotation(d))


def as_shown(d: m.Document) -> tuple[bytes, str]:
    """The document as Docs shows it, as a PDF: its pages copied with their turn in /Rotate, nothing encoded again (a
    machine-made copy; the original stays as it is). Returns (pdf, file name). CommandError: no pages, or pages that may
    not be copied (a protected PDF whose owner does not allow it)."""
    from . import sandbox
    from .reading import page_count
    f = _paged_file(d, copy=True)
    data = storage.get(f.storage_key)
    try:
        n = page_count(as_pdf(data, f.content_type))
        if not 0 < n <= MAX_PAGES * 4:
            raise ValueError(f"{n} pages")
        out = sandbox.assemble([(data, f.content_type)], [[(0, i, angle_of(d, i + 1)) for i in range(n)]])[0]
    except NotCopyable as exc:
        raise CommandError(f"The pages cannot be copied: {exc}", 422, code="not_copyable") from exc
    except ValueError as exc:
        raise CommandError(f"The document cannot be shown as a PDF: {exc}", 422, code="not_copyable") from exc
    stem = (d.title or f.filename.rsplit(".", 1)[0] or "document").strip()[:120]
    return out, f"{stem} (as shown).pdf"


def _thumb(session, d: m.Document, data: bytes, f: m.StoredFile) -> None:
    """Make the preview picture again, turned like the first page (a derived file: replaced, never an original)."""
    from . import sandbox
    from .filing import _store_file
    thumb = sandbox.thumbnail(data, f.content_type, angle_of(d, 1))
    from .filing import preview
    for old in [x for x in d.files if preview(x)]:  # the preview only
        storage.remove(old.storage_key)
        d.files.remove(old)
        session.delete(old)
    if thumb:
        _store_file(session, d, thumb, "thumbnail.webp", "image/webp", "derived", 1, None)


# --- commands -------------------------------------------------------------------------------------------------

class RotateIn(s.BaseModel):
    id: str
    pages: dict[int, int] = s.Field({}, description="Page (1-based) → clockwise angle 0, 90, 180 or 270, as the page shall be shown; "
                                                   "other pages keep theirs. The original file is never changed")
    proposal: str | None = s.Field(None, description="accept: take the proposed rotations (orientation detection) | dismiss: leave the "
                                                     "pages as they are and drop the proposal | restore: show a dismissed proposal again")


@command("document.rotate", "Turn pages for display (the original stays unchanged); take or dismiss the rotation proposed by the "
         "orientation detection. A page recognised at another angle is read again", input=RotateIn, output=s.DocumentDetail,
         method="POST", path="/documents/{id}/rotate", kind="write")
def rotate(ctx: Context, p: RotateIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    d = _doc(ctx, p.id)
    f = _paged_file(d)
    if p.proposal not in (None, "accept", "dismiss", "restore"):
        raise CommandError("proposal: accept, dismiss or restore", 400, code="bad_proposal")
    count = _count(f)
    st = state(d)
    before = dict(st["rotation"])
    changes: dict[str, int] = {}
    for page, angle in p.pages.items():
        if angle % 360 not in ANGLES:
            raise CommandError("An angle is 0, 90, 180 or 270.", 400, code="bad_angle")
        if page < 1 or (count and page > count):
            raise CommandError(f"No such page: {page} (the document has {count}).", 400, code="no_page")
        changes[str(page)] = angle % 360
    for k, v in st["proposed"].items():
        if p.proposal == "accept" and not v.get("dismissed"):
            changes.setdefault(k, int(v["angle"]))
        elif p.proposal == "dismiss" and not v.get("dismissed") and int(v["angle"]) != st["rotation"].get(k, 0):
            st["proposed"][k] = {**v, "dismissed": True}
        elif p.proposal == "restore" and v.get("dismissed"):
            st["proposed"][k] = {kk: vv for kk, vv in v.items() if kk != "dismissed"}
    for k, v in changes.items():
        if v:
            st["rotation"][k] = v
        else:
            st["rotation"].pop(k, None)
    d.page_state = st if any(st.values()) else None
    from . import working
    working.stale(d)
    data = storage.get(f.storage_key)
    again = [k for k in changes if k in st["read"] and st["read"][k] != st["rotation"].get(k, 0)]
    notes: list[str] = []
    if again:  # the text was recognised at another angle: read it again, turned as now shown
        from . import duplicates, search, semantic
        from .filing import process_text
        notes = process_text(ctx.session, d, data, f.filename, f.content_type)
        search.index(ctx.session, d)
        semantic.index_document(ctx.session, d)
        duplicates.refresh(ctx.session, d)
    if "1" in changes and before.get("1", 0) != st["rotation"].get("1", 0):
        _thumb(ctx.session, d, data, f)
    audit(ctx.session, ctx.actor, "rotate", d.id, {"before": before, "after": st["rotation"], "proposal": p.proposal,
                                                  "read_again": again, "notes": notes, "via": ctx.via})
    ctx.session.flush()
    ctx.session.refresh(d)
    return detail(d)


class SplitIn(s.BaseModel):
    id: str
    parts: list[list[int]] = s.Field([], max_length=MAX_PARTS, description="Pages (1-based) of each new document, e.g. [[1, 2], [3], [4, "
                                                                        "5]]; pages left out are not copied (the original keeps them); "
                                                                        "at most 100 new documents per call")
    separators: bool = s.Field(False, description="Split at Docs' separator sheets (QR code DOCS:SEPARATOR) instead of `parts`; the "
                                                  "sheets and their blank backs are left out; the part after an ASN sheet "
                                                  "(DOCS:SEPARATOR:<ASN>) gets that number")
    drop_blank: bool = s.Field(False, description="With separators: also leave out every other blank page reading found")
    titles: list[str] = s.Field([], max_length=MAX_PARTS, description="Titles of the new documents in the order of the parts; empty: from "
                                                                     "their text")
    file_source: bool = s.Field(True, description="Take the source document off the unsorted stack (it stays, linked as the source)")


class SplitOut(s.BaseModel):
    source_id: str
    documents: list[s.DocumentSummary]
    separator_pages: list[int] = s.Field([], description="Pages that were separator sheets (left out)")
    blank_pages: list[int] = s.Field([], description="Blank pages left out")
    notes: list[str] = s.Field([], description="An ASN of an ASN sheet that was not taken (in use, or not like the range's labels): "
                                               "offered to check on that document")


@command("document.split", "Split a document into new documents made of copied pages (not encoded again); the original stays "
         "unchanged and linked as their source", input=SplitIn, output=SplitOut, method="POST", path="/documents/{id}/split", kind="write")
def split(ctx: Context, p: SplitIn) -> SplitOut:
    from .documents import _doc, summary
    d = _doc(ctx, p.id)  # an app's document: 409 app_owned (people read it only)
    f = _paged_file(d, copy=True)
    data = storage.get(f.storage_key)
    sheets: list[int] = []
    blank: list[int] = []
    asns: list[str | None] = []
    if p.separators:
        from . import sandbox
        try:
            codes = sandbox.codes(data, f.content_type, MAX_PAGES, scale=1.5)
        except ImportError as exc:
            raise CommandError("No QR code reader is installed.", 501, code="no_reader") from exc
        found = batch_parts(codes["pages"], set(blank_pages(d)), p.drop_blank)
        if found is None or not found.sheets:
            raise CommandError("No separator sheet was found in this document.", 400, code="no_separators")
        parts, sheets, blank, asns = found.parts, found.sheets, found.blank, found.asn
    else:
        parts = [list(x) for x in p.parts if x]
        if not parts:
            raise CommandError("Name the pages of at least one new document.", 400, code="no_parts")
        count = _count(f)
        for part in parts:
            if any(x < 1 or (count and x > count) for x in part):
                raise CommandError(f"No such page (the document has {count}).", 400, code="no_page")
        if len(parts) == 1 and count and parts[0] == list(range(1, count + 1)):
            raise CommandError("That would copy the whole document unchanged.", 400, code="nothing_to_split")
    if not parts:
        raise CommandError("There are no pages between the separator sheets.", 400, code="no_parts")
    made = split_into(ctx, d, parts, titles=p.titles, data=data, f=f)
    held = (d.asn, d.asn_range_id) if d.asn is not None and any(asns) else None
    if held:  # the batch took a sheet's number when it came in: that number belongs to the part after the sheet
        d.asn, d.asn_range_id = None, None
        ctx.session.flush()
    notes = number_parts(ctx.session, made, asns)
    if held and not any(x.asn == held[0] and x.asn_range_id == held[1] for x in made):
        d.asn, d.asn_range_id = held  # no part took it: it stays where it was
    if p.file_source and d.status == "inbox":
        d.status = "filed"
    audit(ctx.session, ctx.actor, "split", d.id, {"documents": [x.id for x in made], "parts": parts, "separator_pages": sheets,
                                                  "blank_pages": blank, "via": ctx.via})
    return SplitOut(source_id=d.id, documents=[summary(x) for x in made], separator_pages=sheets, blank_pages=blank, notes=notes)


def number_parts(session, made: list[m.Document], asns: list[str | None]) -> list[str]:
    """The ASN of an ASN sheet to the document after it – as a label's QR code is taken: never over another number or
    one in use (then a suggestion to check, and a note)."""
    from .paper import take_asn_from_codes
    notes = []
    for doc, label in zip(made, asns):
        if label:
            note = take_asn_from_codes(session, doc, [label])
            if note:
                notes.append(note)
    session.flush()
    return notes


class PageRef(s.BaseModel):
    id: str = s.Field(description="Document id (one of `ids`)")
    page: int = s.Field(ge=1, description="1-based page")


class MergeIn(s.BaseModel):
    ids: list[str] = s.Field([], max_length=MAX_MERGE, description="Documents to merge, in this order (all in one space; at most 100); "
                                                                  "empty only with `undo`")
    pages: list[PageRef] = s.Field([], max_length=MAX_PAGES, description="Optional: exactly these pages in this order; empty: every page of "
                                                                         "each document")
    title: str | None = s.Field(None, description="Title of the new document; empty: the titles joined")
    file_sources: bool = s.Field(True, description="Take the source documents off the unsorted stack (they stay, linked as sources)")
    dry_run: bool = s.Field(False, description="Make nothing: the answer is a preview of the new document (id empty) with what would "
                                               "be carried over (`carry`) and where the sources differ (`conflicts`)")
    choose: dict[str, str] = s.Field({}, description="Per conflicting key: the id of the source whose value the new document takes, or "
                                                    "\"none\" for no value; every conflict needs a choice (else 409 conflicts)")
    take_originals: bool = s.Field(False, description="Take the sources' original files into the new document, bit for bit, as its "
                                                      "originals (role original); the sources are then gone from lists and the trash – "
                                                      "one document remains. Undo makes them separate documents again. Agents: a "
                                                      "proposal a person confirms")
    trash_sources: bool = s.Field(False, description="Move the sources to the trash after merging (undo brings them back). Agents: "
                                                     "a proposal a person confirms")
    undo: str | None = s.Field(None, description="Take a merge back: the merged document's id. The sources come back from the trash "
                                                 "and onto the stack where they were, the merged document goes to the trash. With "
                                                 "dry_run nothing changes (state undo_preview, `restored`); agents: a proposal")


class MergeOption(s.BaseModel):
    document_id: str
    value: str | None = s.Field(None, description="This source's value (as text)")


class MergeConflict(s.BaseModel):
    key: str = s.Field(description="doc_type | correspondent | doc_date | due_date | amount (with its currency) | paper_location | "
                                   "field:<own field> | custom:<name>")
    options: list[MergeOption] = s.Field(description="The sources that have a value, each with it")


class MergeCarry(s.BaseModel):
    key: str = s.Field(description="tag:<name> | doc_type | correspondent | doc_date | due_date | amount | asn | paper_location | "
                                   "destroy_after (the latest of the sources) | note (the sources' notes, joined) | field:<own field> | "
                                   "custom:<name> | with trash_sources also reminder:<id> (moved) and link:<kind>:<document id>")
    value: str | None = None


class MergeOut(s.DocumentDetail):
    state: str = s.Field("done", description="preview (nothing made; id empty) | done | undone | undo_preview (undo with dry_run: "
                                              "nothing changed)")
    carry: list[MergeCarry] = s.Field([], description="What the new document takes from the sources (all agree, or only one has it)")
    conflicts: list[MergeConflict] = s.Field([], description="Where the sources differ: choose one (`choose`)")
    trashed: list[str] = s.Field([], description="Sources moved to the trash (trash_sources)")
    absorbed: list[str] = s.Field([], description="Sources whose original files the new document took (take_originals)")
    restored: list[str] = s.Field([], description="undo: the sources that come back from the trash (with dry_run: that would)")


_MERGE_VALUES = ("doc_type", "correspondent", "doc_date", "due_date", "amount")


def _merge_value(d: m.Document, key: str) -> str | None:
    if key == "doc_type":
        return d.doc_type.code if d.doc_type else None
    if key == "correspondent":
        return d.correspondent.name if d.correspondent else None
    if key == "amount":  # never without its currency: two currencies are two different values, never added
        return None if d.amount is None else f"{float(d.amount):.2f} {d.currency or ''}".strip()
    v = getattr(d, key)
    return v.isoformat() if v is not None else None


def _own_fields(d: m.Document) -> dict:
    return {k: v for k, v in (d.fields or {}).items() if not k.startswith("_") and v not in (None, "")}


def _source_value(session, d: m.Document, key: str):
    """A source's value of a carried key (None: it has none)."""
    from .incomplete import _customs
    if key.startswith("custom:"):
        return _customs(session, d).get(key[7:])
    if key.startswith("field:"):
        return _own_fields(d).get(key[6:])
    if key == "paper_location":
        return d.paper_location or None
    return _merge_value(d, key)


def _links_of(session, d: m.Document) -> list:
    from .reply import DocLink
    from sqlalchemy import or_
    return list(session.scalars(select(DocLink).where(or_(DocLink.document_id == d.id, DocLink.target_id == d.id),
                                                      DocLink.kind.not_in(("split_from", "merged_from")))))


def merge_plan(session, docs: list[m.Document], moving: bool = False) -> tuple[list[MergeCarry], list[MergeConflict]]:
    """What a document merged from `docs` takes over: tags (all of them), type, correspondent, dates, amount with its
    currency, paper place, own and custom field values where every source that has one agrees (or only one has it), the
    ASN when exactly one source has one, the latest destroy date (retention is never shortened), the sources' notes
    joined; where they differ, a conflict with each source's value. `moving` (the sources go to the trash): also their
    open reminders (moved) and links to other documents (the new document gets them too) – nothing the sources had is
    left behind in the trash."""
    from .incomplete import _custom_text, _customs, _text
    carry: list[MergeCarry] = []
    conflicts: list[MergeConflict] = []
    seen: set[str] = set()
    for d in docs:
        for t in d.tags:
            if t.name not in seen:
                seen.add(t.name)
                carry.append(MergeCarry(key=f"tag:{t.name}", value=t.name))

    def decide(key: str, values: list[tuple[str, str | None]]) -> None:
        have = [(i, v) for i, v in values if v is not None]
        if not have:
            return
        if len({v for _, v in have}) == 1:
            carry.append(MergeCarry(key=key, value=have[0][1]))
        else:
            conflicts.append(MergeConflict(key=key, options=[MergeOption(document_id=i, value=v) for i, v in have]))
    for key in _MERGE_VALUES:
        decide(key, [(d.id, _merge_value(d, key)) for d in docs])
    decide("paper_location", [(d.id, d.paper_location or None) for d in docs])
    for k in dict.fromkeys(k for d in docs for k in _own_fields(d)):
        decide(f"field:{k}", [(d.id, _text(_own_fields(d)[k]) if k in _own_fields(d) else None) for d in docs])
    customs = [(d, _customs(session, d)) for d in docs]
    for name in dict.fromkeys(n for _, c in customs for n in c):
        decide(f"custom:{name}", [(d.id, _custom_text(*c[name]) if name in c else None) for d, c in customs])
    with_asn = [d for d in docs if d.asn is not None]
    if len(with_asn) == 1:
        from .paper import label_of
        carry.append(MergeCarry(key="asn", value=label_of(session, with_asn[0])))
    dates = [d.destroy_after for d in docs if d.destroy_after is not None]
    if dates:
        carry.append(MergeCarry(key="destroy_after", value=max(dates).isoformat()))
    notes = list(dict.fromkeys(n for d in docs if (n := (d.note or "").strip())))
    if notes:
        carry.append(MergeCarry(key="note", value="\n\n".join(notes)))
    if moving:
        from .reminders import Reminder
        ids = [d.id for d in docs]
        for r in session.scalars(select(Reminder).where(Reminder.document_id.in_(ids), Reminder.sent_at.is_(None)).order_by(Reminder.day)):
            carry.append(MergeCarry(key=f"reminder:{r.id}", value=f"{r.day.isoformat()} {r.message or ''}".strip()))
        seen_links: set[str] = set()
        for d in docs:
            for link in _links_of(session, d):
                other = link.target_id if link.document_id == d.id else link.document_id
                key = f"link:{link.kind}:{other}"
                if other not in ids and key not in seen_links:
                    seen_links.add(key)
                    carry.append(MergeCarry(key=key, value=link.kind))
    return carry, conflicts


def _merge_apply(ctx: Context, docs: list[m.Document], new: m.Document, carry: list[MergeCarry], conflicts: list[MergeConflict],
                 choose: dict[str, str]) -> dict:
    """Set what was carried over (and chosen) on the new document; returns what the undo needs (the ASN moved)."""
    from .fields import FieldValue
    from .incomplete import _customs
    by_id = {d.id: d for d in docs}
    src_of: dict[str, m.Document | None] = {}
    for c in carry:
        if c.key in _MERGE_VALUES or c.key.startswith(("custom:", "field:")) or c.key == "paper_location":
            src_of[c.key] = next((d for d in docs if _source_value(ctx.session, d, c.key) is not None), None)
    for k in conflicts:
        pick = choose.get(k.key)
        src_of[k.key] = by_id.get(pick) if pick and pick != "none" else None
    have = {t.id for t in new.tags}
    for d in docs:
        for t in d.tags:
            if t.id not in have:
                have.add(t.id)
                how = ctx.session.scalar(select(m.DocumentTag.source).where(m.DocumentTag.document_id == d.id, m.DocumentTag.tag_id == t.id))
                ctx.session.add(m.DocumentTag(document_id=new.id, tag_id=t.id, source=how or "user"))
    for key, src in src_of.items():
        if src is None:
            continue
        if key in ("doc_type", "correspondent"):
            setattr(new, f"{key}_id", getattr(src, f"{key}_id"))
        elif key == "amount":
            new.amount, new.currency = src.amount, src.currency
        elif key in ("doc_date", "due_date"):
            setattr(new, key, getattr(src, key))
        elif key.startswith("custom:"):
            got = _customs(ctx.session, src).get(key[7:])
            if got is not None:
                f, v = got
                row = ctx.session.get(FieldValue, (new.id, f.id)) or FieldValue(document_id=new.id, field_id=f.id)
                row.v_text, row.v_num, row.v_date, row.v_bool, row.currency = v.v_text, v.v_num, v.v_date, v.v_bool, v.currency
                ctx.session.add(row)
        elif key.startswith("field:"):
            new.fields = {**(new.fields or {}), key[6:]: _own_fields(src).get(key[6:])}
        elif key == "paper_location":
            new.paper_location = src.paper_location
    from datetime import date as _date
    from .reminders import Reminder
    from .reply import DocLink
    moved_reminders, added_links = [], []
    for c in carry:
        if c.key == "destroy_after" and c.value:
            new.destroy_after = _date.fromisoformat(c.value)  # the latest of the sources: retention is only extended
        elif c.key == "note":
            new.note = c.value
        elif c.key.startswith("reminder:"):
            r = ctx.session.get(Reminder, c.key[9:])
            if r is not None and r.document_id in by_id and r.sent_at is None:
                moved_reminders.append([r.id, r.document_id])
                r.document_id = new.id
        elif c.key.startswith("link:"):
            _, kind, other = c.key.split(":", 2)
            for d in docs:
                for link in _links_of(ctx.session, d):
                    if link.kind != kind or other not in (link.document_id, link.target_id):
                        continue
                    pair = (new.id, other) if link.document_id == d.id else (other, new.id)
                    if ctx.session.get(DocLink, (*pair, kind)) is None:
                        ctx.session.add(DocLink(document_id=pair[0], target_id=pair[1], kind=kind))
                        ctx.session.flush()
                        added_links.append([pair[0], pair[1], kind])
    moved = None
    if any(c.key == "asn" for c in carry):  # the paper original's number goes to the new document (its record now)
        owner = next(d for d in docs if d.asn is not None)
        number, rng = owner.asn, owner.asn_range_id
        moved = {"document_id": owner.id, "asn": number, "range": rng}
        owner.asn, owner.asn_range_id = None, None
        ctx.session.flush()
        new.asn, new.asn_range_id = number, rng
    ctx.session.flush()
    ctx.session.expire(new, ["tags"])
    return {"asn": moved, "reminders": moved_reminders, "links": added_links}


def _merge_undo(ctx: Context, new_id: str, dry: bool = False) -> MergeOut:
    """Take a merge back; `dry`: only say what would happen (nothing changes, for agents too)."""
    from .documents import _doc, detail
    new = _doc(ctx, new_id, deleted=None)
    mf = merge_file(new)  # taken now: the files moved back below must not be mistaken for it
    info = ((mf.check_detail or {}).get("derived") or {}) if mf is not None else {}
    state = info.get("merge") if info.get("how") == "merge" else None
    if mf is None or not state or state.get("undone") or new.deleted_at is not None:
        raise CommandError("This merge cannot be taken back (not a merged document, or taken back already).", 409, code="not_undoable")
    sources = [_doc(ctx, i, deleted=None) for i in state.get("sources") or []]
    absorbed = {a["document"]: a for a in state.get("absorbed") or []}
    back = [d.id for d in sources if (d.id in (state.get("trashed") or []) or d.id in absorbed) and d.deleted_at is not None]
    if dry:
        return MergeOut(**detail(new).model_dump(), state="undo_preview", restored=back)
    now = datetime.now(timezone.utc)
    for d in sources:
        if d.id in absorbed and d.absorbed_into == new.id:  # its original files go back to it
            for fid, role in absorbed[d.id]["files"]:
                f = ctx.session.get(m.StoredFile, fid)
                if f is not None and f.document_id == new.id and f.role == "original":
                    f.document_id, f.role = d.id, role
                    if role != "original":  # an earlier document's original keeps its name
                        f.check_detail = {k: v for k, v in (f.check_detail or {}).items() if k != "original_of"} or None
            give_references_back(ctx.session, absorbed[d.id].get("refs") or {}, d, new)
            d.absorbed_into, d.deleted_at = None, None
            ctx.session.flush()
            ctx.session.expire(d, ["files"])
            audit(ctx.session, ctx.actor, "restore", d.id, {"reason": "merge_undo", "merged": new.id, "via": ctx.via})
        if d.id in (state.get("trashed") or []) and d.deleted_at is not None:
            d.deleted_at = None
            audit(ctx.session, ctx.actor, "restore", d.id, {"reason": "merge_undo", "merged": new.id, "via": ctx.via})
        if d.id in (state.get("filed") or []) and d.status == "filed":
            d.status = "inbox"
    from .reminders import Reminder
    from .reply import DocLink
    for rid, src_id in state.get("reminders") or []:  # reminders moved over go back to their source
        r = ctx.session.get(Reminder, rid)
        if r is not None and r.document_id == new.id:
            r.document_id = src_id
    for a, b, kind in state.get("links") or []:  # links the merged document got go with it
        link = ctx.session.get(DocLink, (a, b, kind))
        if link is not None:
            ctx.session.delete(link)
    asn = state.get("asn")
    if asn and new.asn == asn["asn"]:  # the number back to its source
        new.asn, new.asn_range_id = None, None
        ctx.session.flush()
        src = next((d for d in sources if d.id == asn["document_id"]), None)
        if src is not None and src.asn is None:
            src.asn, src.asn_range_id = asn["asn"], asn["range"]
    new.deleted_at = now
    mf.check_detail = {**(mf.check_detail or {}), "derived": {**info, "merge": {**state, "undone": now.isoformat(timespec="seconds")}}}
    audit(ctx.session, ctx.actor, "trash", new.id, {"reason": "merge_undo", "sources": [d.id for d in sources], "via": ctx.via})
    for d in sources:
        audit(ctx.session, ctx.actor, "merge_undone", d.id, {"merged": new.id, "via": ctx.via})
    ctx.session.flush()
    return MergeOut(**detail(new).model_dump(), state="undone", restored=back)


@command("document.merge", "Merge pages of several documents into a new document (pages copied, not encoded again); the originals "
         "stay unchanged and linked as its sources. The new document takes the sources' tags and the values they agree on (type, "
         "correspondent, dates, amount with its currency, custom fields; the ASN when one source has one); where they differ the "
         "person chooses (`choose`, else 409 conflicts; dry_run shows it). trash_sources moves the sources to the trash (agents: "
         "a proposal); undo takes a merge back", input=MergeIn, output=MergeOut, method="POST", path="/documents/merge", kind="write")
def merge(ctx: Context, p: MergeIn) -> MergeOut | s.ProposalOut:
    from .documents import _doc, detail
    from .filing import add_document
    if p.undo:  # a dry run changes nothing, for agents too; a real undo moves the merged document to the trash: a person confirms
        if p.dry_run:
            return _merge_undo(ctx, p.undo, dry=True)
        if ctx.via == "mcp":
            from . import proposals
            return proposals.make_proposal(ctx, REGISTRY["document.merge"], p)
        return _merge_undo(ctx, p.undo)
    ids = list(dict.fromkeys(i for i in p.ids if i))
    if not ids:
        raise CommandError("Name the documents to merge.", 400, code="no_parts")
    docs = [_doc(ctx, i) for i in ids]  # an app's document: 409 app_owned (its pages stay with the app)
    if len({x.space_id for x in docs}) > 1:
        raise CommandError("The documents are in different spaces; move them into one space first.", 400, code="spaces_differ")
    if ctx.via == "mcp" and (p.trash_sources or p.take_originals) and not p.dry_run:  # the sources go away: a person confirms
        from . import proposals
        return proposals.make_proposal(ctx, REGISTRY["document.merge"], p.model_copy(update={"ids": ids}))
    files = [_paged_file(x, copy=True) for x in docs]
    index = {x.id: i for i, x in enumerate(docs)}
    if p.pages:
        if any(r.id not in index for r in p.pages):
            raise CommandError("A page belongs to a document that is not in `ids`.", 400, code="no_page")
        plan = [(index[r.id], r.page) for r in p.pages]
        if len(docs) == 1 and [k for _, k in plan] == list(range(1, (_count(files[0]) or -1) + 1)):
            raise CommandError("That would copy the whole document unchanged.", 400, code="nothing_to_split")
    else:
        if len(docs) < 2:
            raise CommandError("Merging needs at least two documents (or chosen pages).", 400, code="no_parts")
        plan = []
        for i, f in enumerate(files):
            n = _count(f)
            if not n:
                raise CommandError(f"The pages of „{docs[i].title}“ cannot be counted.", 422, code="not_copyable")
            plan += [(i, k) for k in range(1, n + 1)]
    used = [x for n, x in enumerate(docs) if any(i == n for i, _ in plan)]  # only sources whose pages go in
    carry, conflicts = merge_plan(ctx.session, used, moving=p.trash_sources or p.take_originals)
    title = (p.title or "").strip()[:300] or " + ".join(x.title for x in docs)[:300]
    if p.dry_run:
        return MergeOut(id="", title=title, status="inbox", space_id=docs[0].space_id, created_at=datetime.now(timezone.utc), source="merge",
                        state="preview", carry=carry, conflicts=conflicts)
    bad = [c.key for c in conflicts if not p.choose.get(c.key) or (p.choose[c.key] != "none" and p.choose[c.key] not in {o.document_id for o in c.options})]
    if bad:
        raise CommandError("The documents have different values here; choose for each which one the new document takes (choose: a "
                           "source's id, or none).", 409, code="conflicts", conflicts=[c.model_dump() for c in conflicts], keys=bad)
    if len(plan) > MAX_PAGES:  # before any file is read
        raise CommandError(f"A new document holds at most {MAX_PAGES} pages ({len(plan)} chosen).", 400, code="too_many_pages")
    datas = [storage.get(f.storage_key) for f in files]
    pdf = _make(ctx.session, [(dd, f.content_type) for dd, f in zip(datas, files)], [[(i, k - 1, angle_of(docs[i], k)) for i, k in plan]])[0]
    stem = PurePath(files[0].filename).stem[:120] or "document"
    new = add_document(ctx.session, pdf, f"{stem} (+{len(docs) - 1}).pdf" if len(docs) > 1 else f"{stem} ({_label([k for _, k in plan])}).pdf",
                       "application/pdf", ctx.actor, source="merge", title=title, space_id=docs[0].space_id, route=_route_of(ctx.session, docs[0]))
    origin = [_origin(x, f, [k for i, k in plan if i == n]) for n, (x, f) in enumerate(zip(docs, files))]
    undo_info = _merge_apply(ctx, used, new, carry, conflicts, p.choose)
    filed, trashed = [], []
    absorbed: list[dict] = []
    now = datetime.now(timezone.utc)
    was_filed = all(x.status == "filed" for n, x in enumerate(docs) if origin[n]["pages"])
    for n, x in enumerate(docs):
        if not origin[n]["pages"]:
            continue
        _link(ctx.session, new.id, x.id, "merged_from")
        if (p.file_sources or p.trash_sources) and x.status == "inbox":
            x.status = "filed"
            filed.append(x.id)
        audit(ctx.session, ctx.actor, "merged_into", x.id, {"document": new.id, "pages": origin[n]["pages"], "via": ctx.via})
        if p.take_originals:
            absorbed.append({"document": x.id, "files": take_originals(x, new), "refs": take_references(ctx.session, x, new)})
            x.deleted_at, x.absorbed_into = now, new.id
            audit(ctx.session, ctx.actor, "absorbed", x.id, {"into": new.id, "files": [f for f, _ in absorbed[-1]["files"]], "via": ctx.via})
        elif p.trash_sources:
            x.deleted_at = now
            trashed.append(x.id)
            audit(ctx.session, ctx.actor, "trash", x.id, {"reason": "merged", "into": new.id, "via": ctx.via})
    if absorbed:  # one document remains in their place: filed ones stay filed, and it keeps the date they came in
        if was_filed:
            new.status = "filed"
        new.created_at = min(x.created_at for x in docs if any(a["document"] == x.id for a in absorbed))
    _derived(ctx.session, new, "merge", [o for o in origin if o["pages"]])
    from .filing import main_file
    mf = main_file(new)  # what the undo needs, kept with the merged file
    mf.check_detail = {**(mf.check_detail or {}), "derived": {**(mf.check_detail or {}).get("derived", {}), "merge": {
        "sources": [x.id for n, x in enumerate(docs) if origin[n]["pages"]], "filed": filed, "trashed": trashed, "absorbed": absorbed, "asn": undo_info["asn"],
        "reminders": undo_info["reminders"], "links": undo_info["links"]}}}
    audit(ctx.session, ctx.actor, "merged_from", new.id, {"sources": [o["document_id"] for o in origin if o["pages"]],
                                                          "carried": [c.key for c in carry], "choose": p.choose, "trashed": trashed,
                                                          "absorbed": [a["document"] for a in absorbed], "via": ctx.via})
    from . import duplicates, objects, search
    ctx.session.flush()
    ctx.session.refresh(new)
    objects.sync_document(ctx.session, new)  # objects by tag: a cost proposal of its own; the sources' costs stay as they are
    search.index(ctx.session, new)
    duplicates.refresh(ctx.session, new, text_changed=False, recheck_text=False)  # made from the sources' pages: not their duplicate
    ctx.session.flush()
    ctx.session.refresh(new)
    return MergeOut(**detail(new).model_dump(), carry=carry, conflicts=conflicts, trashed=trashed, absorbed=[a["document"] for a in absorbed])


def take_originals(src: m.Document, new: m.Document) -> list[list[str]]:
    """The original files of `src` (every version, camera images) become originals of `new`, bit for bit: the same
    stored files, only their document changes. Returns [file id, role it had] for the undo."""
    out = []
    chained = any(f.role == "original" for f in src.files)  # src took originals itself (arranged or merged before)
    for f in list(src.files):
        if f.role == "original":  # an earlier document's original moves on, still named after where it came from
            out.append([f.id, f.role])
            f.document_id = new.id
            continue
        if f.role not in ("main", "source"):
            continue
        if chained and f.role == "main" and (f.check_detail or {}).get("derived"):
            continue  # src's own pages were made by Docs from those originals: they stay with src (Undo gives them back)
        out.append([f.id, f.role])
        f.check_detail = {**(f.check_detail or {}), "original_of": {"document_id": src.id, "title": src.title, "role": f.role,
                                                                     "version": f.version}}
        f.document_id, f.role = new.id, "original"
    return out


def take_references(session, src: m.Document, new: m.Document) -> dict:
    """What points at `src` follows it into `new` (it goes out of sight): decided object costs, OpenTodo tasks, the mail
    it came from, its sent reminders (open ones move with the merge's carry). Returns what moved, for the undo."""
    from .objects import ObjectCost
    from .reminders import Reminder
    from .todos import TodoLink
    out: dict[str, list] = {"costs": [], "todos": [], "reminders": [], "mail": []}
    have = set(session.scalars(select(ObjectCost.object_id).where(ObjectCost.document_id == new.id)))
    for c in session.scalars(select(ObjectCost).where(ObjectCost.document_id == src.id)):
        if c.object_id not in have:  # one cost per object and document: a second source's one for the same object stays
            c.document_id = new.id
            have.add(c.object_id)
            out["costs"].append(c.id)
    for t in session.scalars(select(TodoLink).where(TodoLink.document_id == src.id)):
        t.document_id = new.id
        out["todos"].append(t.id)
    for r in session.scalars(select(Reminder).where(Reminder.document_id == src.id)):
        r.document_id = new.id
        out["reminders"].append(r.id)
    ref = session.get(m.MailRef, src.id)
    if ref is not None and session.get(m.MailRef, new.id) is None:  # tags are still written back to the mail
        data = {k: getattr(ref, k) for k in ("mailbox_id", "uid", "uid_validity", "message_id", "part")}
        session.delete(ref)
        session.flush()
        session.add(m.MailRef(document_id=new.id, **data))
        out["mail"].append(src.id)
    session.flush()
    return out


def give_references_back(session, refs: dict, src: m.Document, new: m.Document) -> None:
    from .objects import ObjectCost
    from .reminders import Reminder
    from .todos import TodoLink
    for model, key in ((ObjectCost, "costs"), (TodoLink, "todos"), (Reminder, "reminders")):
        for rid in refs.get(key) or []:
            x = session.get(model, rid)
            if x is not None and x.document_id == new.id:
                x.document_id = src.id
    if refs.get("mail"):
        ref = session.get(m.MailRef, new.id)
        if ref is not None and session.get(m.MailRef, src.id) is None:
            data = {k: getattr(ref, k) for k in ("mailbox_id", "uid", "uid_validity", "message_id", "part")}
            session.delete(ref)
            session.flush()
            session.add(m.MailRef(document_id=src.id, **data))
    session.flush()


def merge_file(doc: m.Document) -> m.StoredFile | None:
    """The file that holds a merge's record (its first version: a filled form or a new version comes after it)."""
    mains = sorted((f for f in doc.files if f.role == "main"), key=lambda f: f.version)
    return next((f for f in mains if ((f.check_detail or {}).get("derived") or {}).get("how") == "merge"), None)


class SheetIn(s.BaseModel):
    lang: str | None = s.Field(None, description="Language of the sheet: de, en, fr, es, it, zh, ja (zh/ja need the Noto font, else "
                                                 "English); default the caller's language")


class SheetOut(s.BaseModel):
    filename: str
    language: str
    pdf_base64: str


def sheet_lang(ctx: Context, wanted: str | None) -> str:
    return wanted if wanted in SHEET_LANGS else (ctx.lang if ctx.lang in SHEET_LANGS else "en")


@command("paper.separator_sheet", "The separator sheet as a PDF (base64) to print: put it between documents of a batch scan; a "
         "source with separator sheets on splits the scan there", input=SheetIn, output=SheetOut, method="GET", path="/paper/separator-sheet")
def separator_sheet(ctx: Context, p: SheetIn) -> SheetOut:
    data, used = separator_pdf(sheet_lang(ctx, p.lang))
    return SheetOut(filename=f"docs-separator-{used}.pdf", language=used, pdf_base64=base64.b64encode(data).decode())


# --- batch scans from a source -------------------------------------------------------------------------------------

def scan_blanks(data: bytes, ctype: str) -> tuple[set[int], int]:
    """The blank pages of a scan (no text layer, an empty picture) and its page count; nothing when it cannot be read."""
    from . import sandbox
    try:
        got = sandbox.page_prints(data, ctype)
    except ValueError:
        return set(), 0
    texts = got.get("texts") or []
    blank = {int(k) for k, v in (got.get("img") or {}).items() if v == "blank" and str(k).isdigit()
             and 0 < int(k) <= len(texts) and not (texts[int(k) - 1] or "").strip()}
    return blank, len(texts)


def add_separated(ctx: Context, data: bytes, filename: str, actor: str, source: str, space_id: str | None,
                  separators: bool = True, drop_blank: bool = False):
    """A batch scan of a source with separator sheets (or "leave out blank pages") on: when it holds a sheet (or a blank
    page to leave out), the scan is stored as the source document (filed, not read) and each run of pages between sheets
    becomes its own document of copied pages – the sheets, their blank backs and (drop_blank) every blank page left out,
    the part after an ASN sheet numbered. Returns (documents or None when there is nothing to split or leave out, the
    check of the file to hand on to filing.add_document)."""
    from . import sandbox
    from .filing import add_document, check_file
    res, ctype = check_file(ctx.session, data, filename, "", actor, source, space_id)
    if ctype != "application/pdf":
        return None, (res, ctype)
    codes: list[list[str]] = []
    if separators:
        try:
            codes = sandbox.codes(data, ctype, MAX_PAGES, scale=1.5)["pages"]
        except (ValueError, ImportError):
            codes = []
        if not drop_blank and not any(sheet_mark(c) is not None for c in codes):
            return None, (res, ctype)  # no sheet: no need to look for blank pages
    blanks, count = scan_blanks(data, ctype)
    found = batch_parts(codes, blanks, drop_blank, count=min(count, MAX_PAGES))
    if found is None or not found.parts:
        return None, (res, ctype)
    batch = add_document(ctx.session, data, filename, ctype, actor, source=source, space_id=space_id, text="", text_source="none",
                         quiet=True, precheck=(res, ctype))
    batch.status = "filed"
    how = "separator" if found.sheets else "blank"
    made = split_into(ctx, batch, found.parts, how=how, source=source, data=data)  # from the shared inbox: each part to its recipient
    number_parts(ctx.session, made, found.asn)
    audit(ctx.session, actor, "split", batch.id, {"documents": [x.id for x in made], "parts": found.parts, "separator_pages": found.sheets,
                                                  "blank_pages": found.blank, "how": how})
    return made, (res, ctype)

