"""Text of Office files without Tika or Gotenberg (top-10 #5 of the Paperless comparison, owner 2026-12-13): Office Open
XML (docx, xlsx, pptx) and OpenDocument (odt, ods, odp), read with `zipfile` and the standard library's XML parser.

Safe for files from outside (and run where those are read, the sandbox if set up): an XML part that declares a DTD or
entities is not read (safexml.py: no entity expansion, nothing fetched, in any encoding), every part is read with a size
limit whatever the archive says about it and all parts of a file share a budget, the number of parts, elements, sheets,
slides and the text are capped, a part named twice (20 sheets on one part) is read once, and repeated empty rows and
cells of a spreadsheet are not expanded. Spreadsheets give one line per row with tabs between the cells; numbers as stored in the file.
"""
import io
import posixpath
import re
import zipfile
from xml.etree import ElementTree

from . import safexml

# Limits for files from outside (fable review 6b, 2c: 64 MB of "<w:p/>" from a 70 kB file took 740 MB as a tree)
MAX_PART = 16 * 1024 * 1024  # one XML part, unpacked
MAX_TOTAL = 48 * 1024 * 1024  # all parts of one file, unpacked
MAX_ELEMENTS = 1_500_000  # elements of one part (some 100 bytes of memory each)
MAX_SHEETS = 500  # sheets of a workbook, slides of a presentation
MAX_PARTS = 2000
MAX_TEXT = 500_000
MAX_ROWS = 50_000
MAX_REPEAT = 1000  # a cell or row repeated more often than this is shown once

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
DRAW = "{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}"
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"

KINDS = {"docx": "word/document.xml", "xlsx": "xl/workbook.xml", "pptx": "ppt/presentation.xml"}
ODF = {"application/vnd.oasis.opendocument.text": "odt", "application/vnd.oasis.opendocument.spreadsheet": "ods",
       "application/vnd.oasis.opendocument.presentation": "odp"}
EXTENSIONS = ("docx", "xlsx", "pptx", "odt", "ods", "odp")


class Unsafe(ValueError):
    pass


class _Zip:
    def __init__(self, data: bytes):
        self.z = zipfile.ZipFile(io.BytesIO(data))
        infos = self.z.infolist()
        if len(infos) > MAX_PARTS:
            raise Unsafe(f"more than {MAX_PARTS} parts")
        self.names = {i.filename for i in infos}
        self.left = MAX_TOTAL  # unpacked bytes this file may still use

    def raw(self, name: str) -> bytes | None:
        if name not in self.names:
            return None
        with self.z.open(name) as f:
            out = f.read(min(MAX_PART, self.left) + 1)  # the real size, not the one the archive claims
        if len(out) > MAX_PART:
            raise Unsafe(f"{name} is larger than {MAX_PART // 2**20} MB unpacked")
        if len(out) > self.left:
            raise Unsafe(f"the parts are larger than {MAX_TOTAL // 2**20} MB unpacked together")
        self.left -= len(out)
        return out

    def xml(self, name: str) -> ElementTree.Element | None:
        raw = self.raw(name)
        if raw is None:
            return None
        return parse(raw)


def parse(raw: bytes) -> ElementTree.Element:
    """XML without a DTD (safexml.parse): a part that declares one (or an entity), in any encoding, is refused, as is a
    part with more than MAX_ELEMENTS elements."""
    try:
        return safexml.parse(raw, MAX_ELEMENTS)
    except safexml.Refused as exc:
        raise Unsafe(str(exc)) from exc


def kind_of(data: bytes, filename: str) -> str | None:
    """docx, xlsx, pptx, odt, ods or odp – from the content (the archive's own type), else the file name; None for
    anything else."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if data[:4] != b"PK\x03\x04":
        return None
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        if "mimetype" in names:
            with z.open("mimetype") as f:
                odf = ODF.get(f.read(200).decode("ascii", errors="replace").strip())
            if odf:
                return odf
        for kind, part in KINDS.items():
            if part in names:
                return kind
    except (zipfile.BadZipFile, OSError, ValueError, KeyError):
        return None
    return ext if ext in EXTENSIONS else None


def _cap(lines: list[str], notes: list[str]) -> str:
    text = "\n".join(lines).strip()
    if len(text) > MAX_TEXT:
        notes.append(f"Only the first {MAX_TEXT:,} characters were kept.")
        text = text[:MAX_TEXT]
    return text


# --- Office Open XML ----------------------------------------------------------------------------------------------

def _rels(z: _Zip, part: str) -> dict[str, str]:
    """Relationship id -> target part of a part ("xl/workbook.xml" -> {"rId1": "xl/worksheets/sheet1.xml"})."""
    folder, name = posixpath.split(part)
    root = z.xml(posixpath.join(folder, "_rels", name + ".rels"))
    if root is None:
        return {}
    out = {}
    for rel in root.iter(f"{PR}Relationship"):
        target = rel.get("Target") or ""
        if rel.get("TargetMode") == "External":
            continue
        out[rel.get("Id") or ""] = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join(folder, target))
    return out


def _docx(z: _Zip, notes: list[str]) -> str:
    root = z.xml("word/document.xml")
    lines = []
    if root is not None:
        for p in root.iter(f"{W}p"):
            t = "".join(x.text or ("\t" if x.tag == f"{W}tab" else "") for x in p.iter() if x.tag in (f"{W}t", f"{W}tab")).strip()
            if t:
                lines.append(t)
    return _cap(lines, notes)


def _shared_strings(z: _Zip) -> list[str]:
    root = z.xml("xl/sharedStrings.xml")
    if root is None:
        return []
    out = []
    for si in root.iter(f"{S}si"):
        reading = {id(x) for ph in si.iter(f"{S}rPh") for x in ph.iter()}  # Japanese phonetic guides are no text of their own
        out.append("".join(t.text or "" for t in si.iter(f"{S}t") if id(t) not in reading))
    return out


def _xlsx(z: _Zip, notes: list[str]) -> str:
    strings = _shared_strings(z)
    book = z.xml("xl/workbook.xml")
    rels = _rels(z, "xl/workbook.xml")
    sheets = [(s.get("name") or "", rels.get(s.get(f"{R}id") or "", "")) for s in (book.iter(f"{S}sheet") if book is not None else [])]
    if len(sheets) > MAX_SHEETS:
        notes.append(f"Only the first {MAX_SHEETS} sheets were read.")
    lines: list[str] = []
    rows = 0
    seen: set[str] = set()
    for name, part in sheets[:MAX_SHEETS]:
        if part in seen:  # two sheets on one part: read once
            continue
        seen.add(part)
        root = z.xml(part) if part else None
        if root is None:
            continue
        lines.append(f"# {name}")
        for row in root.iter(f"{S}row"):
            cells = []
            for c in row.iter(f"{S}c"):
                kind, v = c.get("t"), c.find(f"{S}v")
                if kind == "s" and v is not None and (v.text or "").isdigit():
                    i = int(v.text or "0")
                    cells.append(strings[i] if i < len(strings) else "")
                elif kind == "inlineStr":
                    cells.append("".join(t.text or "" for t in c.iter(f"{S}t")))
                elif kind == "b" and v is not None:
                    cells.append("TRUE" if v.text == "1" else "FALSE")
                else:
                    cells.append(v.text or "" if v is not None else "")
            line = "\t".join(cells).rstrip("\t")
            if line:
                lines.append(line)
                rows += 1
            if rows >= MAX_ROWS:
                notes.append(f"Only the first {MAX_ROWS:,} rows were read.")
                return _cap(lines, notes)
    return _cap(lines, notes)


def _slide_number(part: str) -> int:
    m = re.search(r"(?<!\d)(\d{1,9})\.xml$", part)  # one start per digit run: linear on a long name
    return int(m.group(1)) if m else 0


def _pptx(z: _Zip, notes: list[str]) -> str:
    pres = z.xml("ppt/presentation.xml")
    rels = _rels(z, "ppt/presentation.xml")
    order = [rels.get(s.get(f"{R}id") or "", "") for s in (pres.iter(f"{P}sldId") if pres is not None else [])]
    slides = [x for x in order if x] or sorted((n for n in z.names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=_slide_number)
    slides = list(dict.fromkeys(slides))  # a slide part named twice is read once
    if len(slides) > MAX_SHEETS:
        notes.append(f"Only the first {MAX_SHEETS} slides were read.")
        slides = slides[:MAX_SHEETS]
    lines: list[str] = []
    for i, part in enumerate(slides, 1):
        root = z.xml(part)
        if root is None:
            continue
        lines.append(f"# {i}")
        for p in root.iter(f"{A}p"):
            t = "".join(r.text or "" for r in p.iter(f"{A}t")).strip()
            if t:
                lines.append(t)
        note_part = next((t for t in _rels(z, part).values() if "notesSlide" in t), None)
        note = z.xml(note_part) if note_part else None
        if note is not None:
            said = [t for t in ("".join(r.text or "" for r in p.iter(f"{A}t")).strip() for p in note.iter(f"{A}p")) if t and not t.isdigit()]
            lines += said
    return _cap(lines, notes)


# --- OpenDocument -------------------------------------------------------------------------------------------------

def _odf_text(el: ElementTree.Element) -> str:
    """The text of a paragraph or heading: spaces (text:s), tabs and line breaks included."""
    out = [el.text or ""]
    for child in el:
        if child.tag == f"{TEXT}s":
            out.append(" " * min(int(child.get(f"{TEXT}c") or "1"), 100))
        elif child.tag == f"{TEXT}tab":
            out.append("\t")
        elif child.tag == f"{TEXT}line-break":
            out.append("\n")
        elif child.tag not in (f"{OFFICE}annotation", f"{TEXT}note"):
            out.append(_odf_text(child))
        out.append(child.tail or "")
    return "".join(out)


def _odf_paragraphs(el: ElementTree.Element) -> list[str]:
    """The paragraphs and headings below an element, in order; comments (office:annotation) and notes left out."""
    out = []
    for child in el:
        if child.tag in (f"{OFFICE}annotation", f"{TEXT}note"):
            continue
        if child.tag in (f"{TEXT}p", f"{TEXT}h"):
            t = _odf_text(child).strip()
            if t:
                out.append(t)
        else:
            out += _odf_paragraphs(child)
    return out


def _repeat(el: ElementTree.Element, attr: str) -> int:
    try:
        return max(1, int(el.get(f"{TABLE}{attr}") or "1"))
    except ValueError:
        return 1


def _ods(root: ElementTree.Element, notes: list[str]) -> str:
    lines: list[str] = []
    rows = 0
    for table in root.iter(f"{TABLE}table"):
        lines.append(f"# {table.get(f'{TABLE}name') or ''}")
        for row in table.iter(f"{TABLE}table-row"):
            cells: list[str] = []
            for cell in row:
                if cell.tag not in (f"{TABLE}table-cell", f"{TABLE}covered-table-cell"):
                    continue
                value = " ".join(_odf_paragraphs(cell))
                n = _repeat(cell, "number-columns-repeated")
                cells += [value] * (n if value and n <= MAX_REPEAT else 1)
            line = "\t".join(cells).rstrip("\t")
            if not line:
                continue
            n = _repeat(row, "number-rows-repeated")
            for _ in range(n if n <= MAX_REPEAT else 1):
                lines.append(line)
                rows += 1
            if rows >= MAX_ROWS:
                notes.append(f"Only the first {MAX_ROWS:,} rows were read.")
                return _cap(lines, notes)
    return _cap(lines, notes)


def _odp(root: ElementTree.Element, notes: list[str]) -> str:
    lines: list[str] = []
    for i, page in enumerate(root.iter(f"{DRAW}page"), 1):
        lines.append(f"# {page.get(f'{DRAW}name') or i}")
        lines += _odf_paragraphs(page)
    return _cap(lines, notes)


def read(data: bytes, filename: str) -> dict:
    """Text of an Office file as reading.read gives it (source "office"). ValueError: not one of these files;
    Unsafe: refused (DTD, too large)."""
    kind = kind_of(data, filename)
    if kind is None:
        raise ValueError("not an Office file")
    z = _Zip(data)
    notes: list[str] = []
    if kind == "docx":
        text = _docx(z, notes)
    elif kind == "xlsx":
        text = _xlsx(z, notes)
    elif kind == "pptx":
        text = _pptx(z, notes)
    else:
        root = z.xml("content.xml")
        if root is None:
            raise ValueError("no content.xml")
        body = root.find(f"{OFFICE}body")
        body = body if body is not None else root
        text = _ods(body, notes) if kind == "ods" else _odp(body, notes) if kind == "odp" else _cap(_odf_paragraphs(body), notes)
    return {"text": text, "source": "office" if kind != "docx" else "docx", "pages": None, "notes": notes}
