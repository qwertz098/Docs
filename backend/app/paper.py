"""Paper originals: archive serial number (ASN), place, destroy date and labels (Kristian 2026-12-11:
"Wie lege ich die originale physisch ab?" … "ja, ASN-Ablage danach bauen").

The paper is kept strictly in ASN order (folder 1: ASN 1–500, folder 2: 501–1000, …); order by topic lives only in
Docs. A label "ASN 00123" (text and QR code) goes on the first page before scanning; Docs reads the number from the
page text and files it. Without a label, "ASN vergeben" gives the next free number, and the label sheet prints it.
"""
import io
import os
import re
from typing import Any
from datetime import date

from sqlalchemy import func, select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

DEFAULTS = {"prefix": "ASN", "digits": 5, "per_folder": 500, "location": "Ordner {n}", "layout": "avery-l4731", "keep_years": 0,
            # boxes (Kristian 2026-12-11: "wie fileee ablage …, jedoch optional mit mehreren kartons (Jahre, Typen, Freie zuordnung)")
            "mode": "single", "box_year": "Karton {year}", "box_type": "Karton {type}", "rules": [], "fallback": "Sammelkarton"}
MODES = ("single", "year", "type", "rules")

# Label sheets (A4, mm): label width/height, columns, rows, left/top margin, horizontal/vertical pitch.
LAYOUTS: dict[str, dict[str, Any]] = {
    "avery-l4731": {"label": "Avery L4731REV, 25,4 × 10 mm, 189 je Bogen", "w": 25.4, "h": 10.0, "cols": 7, "rows": 27, "left": 8.6, "top": 13.5, "dx": 27.9, "dy": 10.0},
    "avery-l7651": {"label": "Avery L7651, 38,1 × 21,2 mm, 65 je Bogen", "w": 38.1, "h": 21.2, "cols": 5, "rows": 13, "left": 4.75, "top": 10.7, "dx": 40.6, "dy": 21.2},
    "a4-70x37": {"label": "70 × 37 mm, 24 je Bogen (randlos)", "w": 70.0, "h": 37.125, "cols": 3, "rows": 8, "left": 0.0, "top": 0.0, "dx": 70.0, "dy": 37.125},
}
MM = 72 / 25.4


def settings_of(session) -> dict:
    row = session.get(m.Setting, "paper")
    return {**DEFAULTS, **(row.value if row is not None and row.value else {})}


def label_text(cfg: dict, asn: int) -> str:
    return f"{cfg['prefix']} {asn:0{int(cfg['digits'])}d}"


# --- number ranges (Paperless-ngx comparison, item 10) ---------------------------------------------------------------
# The default range is the single range of before (made by migration step 4 from the paper settings, whose prefix and
# digits it keeps in step with); more ranges belong to a space or a paper box, each with its own prefix and format.

SEPARATORS = (" ", "-", "/", ".", "")


def default_range(session) -> m.AsnRange:
    r = session.scalars(select(m.AsnRange).where(m.AsnRange.builtin == "default")).first()
    if r is None:
        cfg = settings_of(session)
        top = session.scalar(select(func.max(m.Document.asn)).where(m.Document.asn_range_id.is_(None))) or 0
        r = m.AsnRange(name="Standard", prefix=cfg["prefix"], separator=" ", digits=int(cfg["digits"]), next_number=top + 1, builtin="default",
                       printed_to=0 if not top else None)
        session.add(r)
        session.flush()
    return r


def all_ranges(session) -> list[m.AsnRange]:
    default_range(session)
    return list(session.scalars(select(m.AsnRange).order_by(m.AsnRange.builtin.is_(None), m.AsnRange.name)))


def fmt(r: m.AsnRange, n: int) -> str:
    """The ASN as the label shows it: 'ASN 00012', 'F-00012'."""
    return f"{r.prefix}{r.separator or ''}{n:0{int(r.digits or 1)}d}"


def label_of(session, d: m.Document) -> str | None:
    if d.asn is None:
        return None
    r = session.get(m.AsnRange, d.asn_range_id) if d.asn_range_id else None
    return fmt(r, d.asn) if r is not None else f"{d.asn}"


def next_in(session, r: m.AsnRange) -> int:
    """The next number of a range: never one given before (also not the number of a deleted document)."""
    top = session.scalar(select(func.max(m.Document.asn)).where(m.Document.asn_range_id == r.id)) or 0
    return max(int(r.next_number or 1), top + 1)


def top_used(session, r: m.AsnRange) -> int:
    """The highest number of a range on any document, also one in the trash."""
    return session.scalar(select(func.max(m.Document.asn)).where(m.Document.asn_range_id == r.id)) or 0


def floor_of(session, r: m.AsnRange) -> int:
    """The lowest next number a range may have: after every number in use and every label printed. Labels printed
    before 2026-12-13 are not known (`printed_to` None): then the next number stays where it is unless a person lowers
    it (paper.range_save, vouching that no label beyond was printed)."""
    return max(top_used(session, r), int(r.printed_to or 0)) + 1


def release(session, range_id: str | None) -> None:
    """After a document's ASN was cleared or changed: the range's next number moves back to just after the highest number
    in use and the highest label printed, so a number read wrongly from a letter or typed by mistake does not stay
    burnt – but only when the printed labels are known; a printed label is never handed out again."""
    r = session.get(m.AsnRange, range_id) if range_id else None
    if r is None or r.printed_to is None:
        return
    session.flush()
    r.next_number = min(int(r.next_number or 1), floor_of(session, r))


def printed(session, r: m.AsnRange, last: int) -> None:
    """A label sheet up to `last` was made: those numbers are never handed out again once their documents are gone."""
    r.printed_to = max(int(r.printed_to or 0), last)


def next_asn(session) -> int:
    return next_in(session, default_range(session))


def taken(session, r: m.AsnRange, n: int, doc_id: str | None = None) -> m.Document | None:
    return session.scalars(select(m.Document).where(m.Document.asn_range_id == r.id, m.Document.asn == n,
                                                    m.Document.id != (doc_id or ""))).first()


def range_for(session, cfg: dict, doc: m.Document, wanted: str | None = None) -> m.AsnRange:
    """The range a document's ASN comes from: the one asked for (it must not belong to another space), else the range of
    the document's box and space, of its box, of its space, else the default range."""
    if wanted:
        r = session.get(m.AsnRange, wanted)
        if r is None:
            raise CommandError("Number range not found.", 404, code="not_found")
        if r.space_id and r.space_id != doc.space_id:
            raise CommandError(f"The number range „{r.name}“ belongs to another space.", 409, code="range_other_space")
        return r
    box = box_for(cfg, doc)
    best, score = None, 0
    for r in session.scalars(select(m.AsnRange).where(m.AsnRange.builtin.is_(None)).order_by(m.AsnRange.created_at, m.AsnRange.name)):
        if (r.box and r.box != box) or (r.space_id and r.space_id != doc.space_id) or not (r.box or r.space_id):
            continue
        sc = (2 if r.box else 0) + (1 if r.space_id else 0)
        if sc > score:
            best, score = r, sc
    return best or default_range(session)


def location_for(cfg: dict, asn: int, r: m.AsnRange | None = None) -> str | None:
    per = int(cfg.get("per_folder") or 0)
    pattern = (r.location if r is not None and r.location else None) or cfg.get("location")
    if not per or not pattern:
        return None
    if r is not None and not r.location and r.builtin is None:  # another range's folders are its own: "Firma / Ordner 1"
        pattern = f"{r.name} / {pattern}"
    n = (asn - 1) // per + 1
    return pattern.replace("{n}", str(n)).replace("{from}", str((n - 1) * per + 1)).replace("{to}", str(n * per))


MAX_ASN = 999_999_999  # nine digits: the number column (a 32-bit integer) and the labels


def read_window() -> int:
    """How far beyond its range's next number a label read on a scan may lie and still be filed by itself
    (DOCS_ASN_READ_WINDOW, default 1000): labels are printed ahead (a sheet holds up to 189), but "ASN 202512345" in a
    delivery notice ("advance shipping notice") is no label of this installation and must not move the next number."""
    try:
        return max(0, int(os.environ.get("DOCS_ASN_READ_WINDOW", "").strip() or 1000))
    except ValueError:
        return 1000


def _pattern(r: m.AsnRange) -> re.Pattern:
    """The label on a scan: the prefix, then the number; a prefix of one or two characters only with the full number of
    digits (an "F 12" in a letter is no label)."""
    digits = r"(\d{1,10})" if len(r.prefix) >= 3 else rf"(\d{{{max(1, int(r.digits or 1))},10}})"
    return re.compile(rf"\b{re.escape(r.prefix)}[\s:#/.-]*{digits}\b", re.IGNORECASE)


def plausible(session, r: m.AsnRange, raw: str) -> bool:
    """A number read from a scan (text or QR code) is taken by itself only when it looks like this range's label – as
    many digits as the range prints (leading zeros) – and lies at most `read_window` beyond the range's next number.
    Anything else becomes a suggestion a person checks; it never moves the next number."""
    n = int(raw)
    return 1 <= n <= MAX_ASN and len(raw) == max(int(r.digits or 1), len(str(n))) and n <= next_in(session, r) + read_window()


def named(other: m.Document, ctx: Context | None = None, doc: m.Document | None = None) -> str:
    """How a message names the document that has a number already: its title only for a reader who may read it
    (`ctx`: space rights or the owning app's answer; a service token only its app's documents), and in a note kept with
    `doc` (its history, read by everybody who reads `doc`) only when both are of one space and owner."""
    if ctx is not None:
        from . import applink
        seen = applink.can_read(ctx, other)
    else:
        seen = doc is not None and other.space_id == doc.space_id and other.owner_app == doc.owner_app
    return f"„{other.title}“" if seen else "another document"


def _suggest(doc: m.Document, r: m.AsnRange, n: int, source: str, conflict: str) -> None:
    doc.suggestions = {**(doc.suggestions or {}), "asn": {"value": n, "label": fmt(r, n), "range_id": r.id, "source": source,
                                                          "check": "check", "conflict": conflict}}


def parse_label(session, text: str, space_id: str | None = None) -> tuple[m.AsnRange, int] | None:
    """A search for one ASN ('ASN 123', 'F-00012'): its range and number."""
    t = (text or "").strip()
    for r in sorted(all_ranges(session), key=lambda x: -len(x.prefix)):
        if space_id is not None and r.space_id and r.space_id != space_id:
            continue
        hit = re.fullmatch(rf"{re.escape(r.prefix)}\s*[\s:#/.-]?\s*0*(\d{{1,9}})", t, re.IGNORECASE)
        if hit:
            return r, int(hit.group(1))
    return None


def _ranges_for(session, doc: m.Document) -> list[m.AsnRange]:
    """The ranges whose labels may be on a document's scan: those of no space and of its space, longest prefix first."""
    return [r for r in sorted(all_ranges(session), key=lambda x: -len(x.prefix)) if not r.space_id or r.space_id == doc.space_id]


def take_asn_from_text(session, doc: m.Document) -> str | None:
    """A label read on the scan ("ASN 00123", "F-00012") files the document under that number of its range, if free and
    `plausible`; a number that does not look like a label of the range becomes a suggestion to check."""
    if doc.asn is not None or not doc.text:
        return None
    cfg = settings_of(session)
    head = doc.text[:4000]
    doubt: tuple[m.AsnRange, int] | None = None
    for r in _ranges_for(session, doc):
        for hit in _pattern(r).finditer(head):
            raw = hit.group(1)
            n = int(raw)
            if not plausible(session, r, raw):
                if doubt is None and 1 <= n <= MAX_ASN:
                    doubt = (r, n)
                continue
            other = taken(session, r, n, doc.id)
            if other is not None:
                return f"{fmt(r, n)} on the page is already used by {named(other, doc=doc)}; not taken."
            _set(cfg, doc, n, session, r)
            return f"{fmt(r, n)} read from the page."
    if doubt is not None:
        r, n = doubt
        _suggest(doc, r, n, "text", "asn_unlikely")
        return (f"{fmt(r, n)} on the page does not look like a label of the range „{r.name}“ (its format, or far beyond its next "
                f"number {fmt(r, next_in(session, r))}); suggested to check, not taken.")
    return None


def label_of_codes(session, doc: m.Document, codes: list[str]) -> tuple[m.AsnRange, str] | None:
    """The range and the digits of an ASN label's QR code ("ASN00123", "F-00012": a range's prefix and number) among the
    codes of a page."""
    from .pages import ASN_SHEET
    ranges = _ranges_for(session, doc)
    for c in codes:
        c = c.strip()
        c = c[len(ASN_SHEET):] if c.startswith(ASN_SHEET) else c  # an ASN sheet (pages.asn_sheets_pdf) carries the label after it
        for r in ranges:
            hit = re.fullmatch(rf"{re.escape(r.prefix)}[\s:#/.-]*(\d{{1,10}})", c.strip(), re.IGNORECASE)
            if hit and int(hit.group(1)) > 0:
                return r, hit.group(1)
    return None


QR_SCALE = 3.0  # 216 dpi: a label's QR code (8 mm, 21 modules) has more than 3 pixels per module


def first_page_codes(data: bytes, content_type: str) -> list[str] | None:
    """The QR codes of the first page (ASN label, the TSE code of a receipt); None when the file has no pages or no QR
    reader is there."""
    from . import pages, sandbox
    if content_type not in pages.PAGED:
        return None
    try:
        found = sandbox.codes(data, content_type, 1, scale=QR_SCALE)
    except (ImportError, ValueError):
        return None
    return list((found.get("pages") or [[]])[0]) if found.get("pages") else []


def take_asn_from_qr(session, doc: m.Document, data: bytes, content_type: str) -> str | None:
    """The QR code of an ASN label on the first page (surer than the label's text): sets the ASN when the document has
    none and the number is free. A different ASN on the document, or a number another document has, is never
    overwritten: the number becomes a suggestion to check (`asn`). None: no label found (the page text is tried then)."""
    return take_asn_from_codes(session, doc, first_page_codes(data, content_type))


def take_asn_from_codes(session, doc: m.Document, found: list[str] | None) -> str | None:
    """take_asn_from_qr with the first page's QR codes read already (first_page_codes; None: none read)."""
    if found is None:
        return None
    cfg = settings_of(session)
    found_label = label_of_codes(session, doc, found)
    if found_label is None:
        return None
    r, raw = found_label
    n = int(raw)
    if doc.asn == n and doc.asn_range_id in (r.id, None):
        return ""
    other = taken(session, r, n, doc.id)  # within the label's range: F-00042 and ASN 00042 are two numbers
    if doc.asn is not None or other is not None or not plausible(session, r, raw):
        conflict = "asn_taken" if other is not None else "asn_differs" if doc.asn is not None else "asn_unlikely"
        if n <= MAX_ASN:
            _suggest(doc, r, n, "qr", conflict)
        if other is not None:
            return f"{fmt(r, n)} in the QR code is already used by {named(other, doc=doc)}; please check."
        if doc.asn is not None:
            return f"{fmt(r, n)} in the QR code differs from {label_of(session, doc)}; please check."
        return (f"{fmt(r, n)} in the QR code does not look like a label of the range „{r.name}“ (its format, or far beyond its next "
                f"number {fmt(r, next_in(session, r))}); please check.")
    _set(cfg, doc, n, session, r)
    return f"{fmt(r, n)} read from the QR code."


def box_for(cfg: dict, doc: m.Document) -> str | None:
    """The box the paper goes into; None in single mode (place from the number alone)."""
    mode = cfg.get("mode", "single")
    if mode == "year":
        return cfg["box_year"].replace("{year}", str((doc.doc_date or date.today()).year))
    if mode == "type":
        return cfg["box_type"].replace("{type}", doc.doc_type.name if doc.doc_type else "Sonstiges")
    if mode == "rules":
        from .workflows import holds
        for r in cfg.get("rules") or []:
            if r.get("box") and r.get("conditions") and all(holds(doc, c) for c in r["conditions"]):
                return r["box"]
        return cfg.get("fallback") or "Sammelkarton"
    return None


def place_for(session, cfg: dict, doc: m.Document, n: int, r: m.AsnRange | None = None) -> str | None:
    box = box_for(cfg, doc) or (r.box if r is not None else None)
    if box is None:
        return location_for(cfg, n, r)
    per = int(cfg.get("per_folder") or 0)
    if not per:
        return box
    inside = session.scalar(select(func.count()).select_from(m.Document).where(
        m.Document.deleted_at.is_(None), m.Document.id != doc.id, m.Document.asn.is_not(None),
        (m.Document.paper_location == box) | m.Document.paper_location.like(f"{box} / %"))) or 0
    part = inside // per + 1
    return box if part == 1 else f"{box} / {part}"


def _set(cfg: dict, doc: m.Document, n: int, session, r: m.AsnRange | None = None) -> None:
    r = r or default_range(session)
    doc.asn, doc.asn_range_id = n, r.id
    r.next_number = max(int(r.next_number or 1), n + 1)  # never given again
    if not doc.paper_location:
        doc.paper_location = place_for(session, cfg, doc, n, r)
    if not doc.destroy_after and int(cfg.get("keep_years") or 0):
        base = doc.doc_date or date.today()
        try:
            doc.destroy_after = base.replace(year=base.year + int(cfg["keep_years"] + 1), month=1, day=1)  # end of the year + N years
        except ValueError:
            doc.destroy_after = None


# --- label sheet (PDF without extra libraries; QR codes from segno, BSD) ------------------------------------------

def _esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _qr_ops(text: str, x: float, y: float, size: float) -> list[str]:
    import segno
    qr = segno.make_qr(text, error="m")
    rows = [list(r) for r in qr.matrix]
    mod = size / len(rows)
    ops = []
    for i, row in enumerate(rows):
        j = 0
        while j < len(row):
            if row[j]:
                k = j
                while k < len(row) and row[k]:
                    k += 1
                ops.append(f"{x + j * mod:.2f} {y + size - (i + 1) * mod:.2f} {(k - j) * mod:.2f} {mod:.2f} re")
                j = k
            else:
                j += 1
    return ops + ["f"]


def labels_pdf(cfg: dict, start: int, count: int, layout: str, skip: int = 0, with_location: bool = True, r: m.AsnRange | None = None) -> bytes:
    lay = LAYOUTS.get(layout) or LAYOUTS["avery-l4731"]
    per_page = lay["cols"] * lay["rows"]
    slots = list(range(skip, skip + count))
    pages: list[list[str]] = []
    for idx, slot in enumerate(slots):
        page, pos = divmod(slot, per_page)
        while len(pages) <= page:
            pages.append([])
        row, col = divmod(pos, lay["cols"])
        x = (lay["left"] + col * lay["dx"]) * MM
        y_top = (297 - lay["top"] - row * lay["dy"]) * MM
        w, h = lay["w"] * MM, lay["h"] * MM
        n = start + idx
        pad = min(w, h) * 0.08
        q = h - 2 * pad
        text = fmt(r, n) if r is not None else label_text(cfg, n)
        ops = pages[page]
        ops += _qr_ops(text.replace(" ", ""), x + pad, y_top - h + pad, q)
        tx = x + 2 * pad + q
        room = w - (tx - x) - pad
        size = max(4.0, min(h * 0.42, room / (len(text) * 0.6)))
        loc = location_for(cfg, n, r) if with_location and cfg.get("mode", "single") == "single" and not (r is not None and r.box) else None
        ty = y_top - h / 2 - size * 0.35 + (size * 0.45 if loc and h > 14 * MM else 0)
        ops.append(f"BT /F1 {size:.1f} Tf {tx:.2f} {ty:.2f} Td ({_esc(text)}) Tj ET")
        if loc and h > 14 * MM:
            ops.append(f"BT /F2 {size * 0.55:.1f} Tf {tx:.2f} {ty - size * 0.95:.2f} Td ({_esc(loc)}) Tj ET")
    return _pdf([("\n".join(ops)).encode("latin-1", "replace") for ops in pages])


def _pdf(streams: list[bytes]) -> bytes:
    objs: list[bytes] = []
    n_pages = len(streams)
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(n_pages))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode())
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, st in enumerate(streams):
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Contents {6 + 2 * i} 0 R "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>".encode())
        objs.append(b"<< /Length %d >>\nstream\n" % len(st) + st + b"\nendstream")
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


# --- commands -----------------------------------------------------------------------------------------------------

class PaperSettings(s.BaseModel):
    prefix: str = "ASN"
    digits: int = s.Field(5, ge=1, le=9)
    per_folder: int = s.Field(500, ge=0, description="Papers per folder; 0 = no automatic place")
    location: str = s.Field("Ordner {n}", description="Place from the number: {n} folder number, {from}/{to} its range")
    layout: str = "avery-l4731"
    keep_years: int = s.Field(0, ge=0, le=30, description="Destroy date = end of the document's year + N years; 0 = none")
    mode: str = s.Field("single", description="single (one box, place from the number) | year | type | rules")
    box_year: str = s.Field("Karton {year}", description="Box name by year")
    box_type: str = s.Field("Karton {type}", description="Box name by document type")
    rules: list[dict] = s.Field([], description='Free assignment, first match wins: [{"box": "Karton Auto", "conditions": [{"field": "tag", "op": "has", "value": "Auto"}]}]')
    fallback: str = s.Field("Sammelkarton", description="Box when no rule fits")


class RangeIn(s.BaseModel):
    id: str | None = s.Field(None, description="Empty: a new range; else the range to change")
    name: str = s.Field(min_length=1, max_length=80)
    prefix: str = s.Field(description="1–8 letters or digits, starting with a letter: ASN, F, PRIV")
    separator: str = s.Field(" ", description="Between prefix and number: ' ', '-', '/', '.' or '' (F-00012)")
    digits: int = s.Field(5, ge=1, le=9)
    next_number: int | None = s.Field(None, ge=1, le=MAX_ASN, description="The next number: later, or earlier down to just after the "
                                                                       "highest number in use and the highest label printed (409 "
                                                                       "number_used names it); never a number given twice")
    space_id: str | None = s.Field(None, description="The range of this space's documents")
    box: str | None = s.Field(None, max_length=120, description="The range of the papers of this box (paper settings: box by year, "
                                                                "type or rules; in single mode the papers of this range go into it)")
    location: str | None = s.Field(None, max_length=120, description="Place pattern ({n} folder, {from}/{to}); empty: the paper settings'")


class RangeOut(s.BaseModel):
    id: str
    name: str
    prefix: str
    separator: str
    digits: int
    next_number: int
    space_id: str | None = None
    box: str | None = None
    location: str | None = None
    default: bool = False
    papers: int = s.Field(0, description="Documents with an ASN of this range (also in the trash)")
    example: str = s.Field(description="The next label, e.g. F-00012")


class RangeList(s.BaseModel):
    items: list[RangeOut]


class PaperOut(PaperSettings):
    next_asn: int
    layouts: dict
    papers: int
    ranges: list[RangeOut] = []


class AssignIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    asn: int | None = s.Field(None, ge=1, le=MAX_ASN, description="Number; empty = the next free one of the range")
    range_id: str | None = s.Field(None, description="The number range; empty = the document's range (box and space, else the default)")


def _range_out(session, r: m.AsnRange) -> RangeOut:
    papers = session.scalar(select(func.count()).select_from(m.Document).where(m.Document.asn_range_id == r.id)) or 0
    nxt = next_in(session, r)
    return RangeOut(id=r.id, name=r.name, prefix=r.prefix, separator=r.separator or "", digits=int(r.digits or 1), next_number=nxt,
                    space_id=r.space_id, box=r.box, location=r.location, default=r.builtin == "default", papers=papers, example=fmt(r, nxt))


@command("paper.settings", "Paper originals: ASN format, folders, label sheet, next free number, number ranges", input=s.Empty, output=PaperOut,
         method="GET", path="/paper")
def paper_settings(ctx: Context, p: s.Empty) -> PaperOut:
    cfg = settings_of(ctx.session)
    papers = ctx.session.scalar(select(func.count()).select_from(m.Document).where(m.Document.asn.is_not(None), m.Document.deleted_at.is_(None))) or 0
    return PaperOut(**{k: cfg[k] for k in DEFAULTS}, next_asn=next_asn(ctx.session), layouts={k: v["label"] for k, v in LAYOUTS.items()}, papers=papers,
                    ranges=[_range_out(ctx.session, r) for r in all_ranges(ctx.session)])


@command("paper.save_settings", "Change the ASN format, folder size, place pattern, label sheet (with several people: administrators; "
         "the prefix must not be another range's)", input=PaperSettings, output=PaperOut, method="POST", path="/paper", kind="write",
         shared=True)
def paper_save(ctx: Context, p: PaperSettings) -> PaperOut:
    if p.layout not in LAYOUTS:
        raise CommandError(f"layout: {', '.join(LAYOUTS)}")
    if p.mode not in MODES:
        raise CommandError(f"mode: {', '.join(MODES)}")
    from .workflows import OPS
    for r in p.rules:
        if not str(r.get("box", "")).strip() or any(c.get("op") not in OPS for c in r.get("conditions", [])):
            raise CommandError("Every rule needs a box and conditions with a known operator.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,7}", p.prefix):
        raise CommandError("prefix: 1–8 letters or digits, starting with a letter, e.g. ASN")
    dr = default_range(ctx.session)
    clash = ctx.session.scalars(select(m.AsnRange).where(func.lower(m.AsnRange.prefix) == p.prefix.lower(), m.AsnRange.id != dr.id)).first()
    if clash is not None:  # two ranges with one prefix: a label would not say which number it is
        raise CommandError(f"The prefix {p.prefix} belongs to the range „{clash.name}“.", 409, code="prefix_taken")
    row = ctx.session.get(m.Setting, "paper")
    if row is None:
        ctx.session.add(m.Setting(key="paper", value=p.model_dump()))
    else:
        row.value = p.model_dump()
    dr.prefix, dr.digits = p.prefix, p.digits  # the default range keeps the paper settings' format
    ctx.session.flush()
    return paper_settings(ctx, s.Empty())


@command("paper.ranges", "ASN number ranges: the default range and those of a space or a box, with prefix, format, next number",
         input=s.Empty, output=RangeList, method="GET", path="/paper/ranges")
def list_ranges(ctx: Context, p: s.Empty) -> RangeList:
    from . import auth
    mine = set(auth.readable(ctx.session, ctx.user_id)) if ctx.user_id and not auth.is_admin(ctx.session, ctx.user_id) else None
    return RangeList(items=[_range_out(ctx.session, r) for r in all_ranges(ctx.session) if mine is None or not r.space_id or r.space_id in mine])


@command("paper.range_save", "Add an ASN number range (for a space or a box) or change one: name, prefix, separator, digits, next number "
         "(later; earlier only down to just after the numbers in use and the labels printed – numbers are never given twice; agents: "
         "moving it earlier is a proposal)", input=RangeIn, output=RangeOut, method="POST", path="/paper/ranges", kind="write",
         shared=True)
def save_range(ctx: Context, p: RangeIn) -> RangeOut:
    from . import auth
    from .auditlog import audit
    r = ctx.session.get(m.AsnRange, p.id) if p.id else None
    if p.id and r is None:
        raise CommandError("Number range not found.", 404, code="not_found")
    prefix = p.prefix.strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,7}", prefix):
        raise CommandError("prefix: 1–8 letters or digits, starting with a letter, e.g. F", 400, code="bad_prefix")
    if p.separator not in SEPARATORS:
        raise CommandError("separator: ' ', '-', '/', '.' or none", 400, code="bad_separator")
    clash = ctx.session.scalars(select(m.AsnRange).where(func.lower(m.AsnRange.prefix) == prefix.lower(), m.AsnRange.id != (r.id if r else ""))).first()
    if clash is not None:
        raise CommandError(f"The prefix {prefix} belongs to the range „{clash.name}“.", 409, code="prefix_taken")
    if p.space_id:
        sp = ctx.session.get(auth.Space, p.space_id)
        if sp is None or sp.kind in ("inbox", "app"):
            raise CommandError("A range belongs to a person's or an entity's space.", 400, code="bad_space")
        if ctx.user_id is not None and not auth.is_admin(ctx.session, ctx.user_id):
            auth.require(ctx, p.space_id, write=True)
    is_default = r is not None and r.builtin == "default"
    if is_default and (p.space_id or (p.box or "").strip()):
        raise CommandError("The default range takes every document no other range takes; it has no space or box.", 400, code="default_range")
    if r is None:
        r = m.AsnRange(builtin=None, next_number=1, printed_to=0)
        ctx.session.add(r)
    elif r.prefix != prefix and ctx.session.scalars(select(m.Document.id).where(m.Document.asn_range_id == r.id)).first() is not None \
            and not is_default:
        raise CommandError("The prefix of a range with labels cannot change (the labels on the paper carry it).", 409, code="range_in_use")
    current = next_in(ctx.session, r) if r.id else 1
    lower = p.next_number is not None and p.next_number < current
    if lower and ctx.via == "mcp":  # moving numbers back is a person's word that no label beyond was printed
        from . import proposals
        from .commands import REGISTRY
        return proposals.make_proposal(ctx, REGISTRY["paper.range_save"], p)  # type: ignore[return-value]
    if lower:  # back to just after the numbers in use and the labels printed; never a number on a document or a printed label
        floor = (max(top_used(ctx.session, r), int(r.printed_to or 0)) + 1) if r.id else 1
        if (p.next_number or 0) < floor:
            raise CommandError(f"The next number can only move back to {floor}: lower numbers are on documents or on printed labels "
                               "(numbers are never given twice).", 409, code="number_used", next_number=floor)
    r.name, r.prefix, r.separator, r.digits = " ".join(p.name.split())[:80], prefix, p.separator, p.digits
    r.space_id, r.box, r.location = p.space_id or None, (p.box or "").strip() or None, (p.location or "").strip() or None
    r.next_number = p.next_number if lower and p.next_number is not None else max(current, p.next_number or 0)
    if lower:  # the person vouches that no label beyond was printed: from now on the printed labels are known
        r.printed_to = int(r.next_number) - 1
    if is_default:  # the paper settings' prefix and digits follow
        row = ctx.session.get(m.Setting, "paper")
        cfg = {**settings_of(ctx.session), "prefix": prefix, "digits": p.digits}
        if row is None:
            ctx.session.add(m.Setting(key="paper", value=cfg))
        else:
            row.value = cfg
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "asn_range_save", None, {"range": r.id, "name": r.name, "prefix": prefix, "next": r.next_number})
    return _range_out(ctx.session, r)


@command("paper.range_delete", "Delete an ASN number range nobody used (the default range stays)", input=s.IdIn, output=s.Ok,
         method="DELETE", path="/paper/ranges/{id}", kind="propose", shared=True)
def delete_range(ctx: Context, p: s.IdIn) -> s.Ok:
    from .auditlog import audit
    r = ctx.session.get(m.AsnRange, p.id)
    if r is None:
        raise CommandError("Number range not found.", 404, code="not_found")
    if r.builtin == "default":
        raise CommandError("The default range stays.", 409, code="default_range")
    if ctx.session.scalars(select(m.Document.id).where(m.Document.asn_range_id == r.id)).first() is not None:
        raise CommandError("Documents carry numbers of this range; it stays (its numbers are never given again).", 409, code="range_in_use")
    ctx.session.delete(r)
    audit(ctx.session, ctx.actor, "asn_range_delete", None, {"range": r.id, "name": r.name})
    return s.Ok()


@command("document.assign_asn", "Keep the paper: give the document the next free ASN of its number range (or a given number or range) "
         "and its place", input=AssignIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/asn", kind="write")
def assign_asn(ctx: Context, p: AssignIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    from .auditlog import audit
    d = _doc(ctx, p.id)
    cfg = settings_of(ctx.session)
    keep = d.asn_range_id if d.asn is not None and not p.range_id else None
    r = range_for(ctx.session, cfg, d, p.range_id or keep)
    n = p.asn or (d.asn if d.asn is not None and d.asn_range_id == r.id else next_in(ctx.session, r))
    other = taken(ctx.session, r, n, d.id)
    if other is not None:  # the title only for a reader who may read that document (review 6c, 5)
        raise CommandError(f"{fmt(r, n)} is already used by {named(other, ctx)}.", 409, code="asn_taken")
    before = d.asn_range_id if d.asn is not None and (d.asn, d.asn_range_id) != (n, r.id) else None
    d.paper_location = None if (d.asn, d.asn_range_id) != (n, r.id) else d.paper_location
    _set(cfg, d, n, ctx.session, r)
    if before:
        release(ctx.session, before)
    audit(ctx.session, ctx.actor, "asn", d.id, {"asn": n, "range": r.id, "label": fmt(r, n), "place": d.paper_location})
    return detail(d)


class Box(s.BaseModel):
    place: str
    papers: int
    first_asn: int
    last_asn: int
    range_id: str | None = s.Field(None, description="The number range of these papers")
    first_label: str | None = s.Field(None, description="e.g. F-00001")
    last_label: str | None = None


class BoxList(s.BaseModel):
    items: list[Box]


@command("paper.boxes", "Boxes and folders with the number of papers and their ASN range (one entry per box and number range)",
         input=s.Empty, output=BoxList, method="GET", path="/paper/boxes")
def boxes(ctx: Context, p: s.Empty) -> BoxList:
    from . import auth
    q = select(m.Document.paper_location, m.Document.asn_range_id, func.count(), func.min(m.Document.asn), func.max(m.Document.asn)).where(
        m.Document.asn.is_not(None), m.Document.deleted_at.is_(None))
    if ctx.user_id:
        q = q.where(m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    rows = ctx.session.execute(q.group_by(m.Document.paper_location, m.Document.asn_range_id)).all()
    ranges = {r.id: r for r in all_ranges(ctx.session)}
    out = []
    for place, rid, n, lo, hi in rows:
        r = ranges.get(rid) if rid else None
        out.append(Box(place=place or "—", papers=n, first_asn=lo, last_asn=hi, range_id=rid, first_label=fmt(r, lo) if r and lo is not None else str(lo),
                       last_label=fmt(r, hi) if r and hi is not None else str(hi)))
    return BoxList(items=sorted(out, key=lambda b: (b.place, b.first_label or "")))
