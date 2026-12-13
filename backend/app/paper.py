"""Paper originals: archive serial number (ASN), place, destroy date and labels (Kristian 2026-12-11:
"Wie lege ich die originale physisch ab?" … "ja, ASN-Ablage danach bauen").

The paper is kept strictly in ASN order (folder 1: ASN 1–500, folder 2: 501–1000, …); order by topic lives only in
Docs. A label "ASN 00123" (text and QR code) goes on the first page before scanning; Docs reads the number from the
page text and files it. Without a label, "ASN vergeben" gives the next free number, and the label sheet prints it.
"""
import io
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


def location_for(cfg: dict, asn: int) -> str | None:
    per = int(cfg.get("per_folder") or 0)
    if not per or not cfg.get("location"):
        return None
    n = (asn - 1) // per + 1
    return cfg["location"].replace("{n}", str(n)).replace("{from}", str((n - 1) * per + 1)).replace("{to}", str(n * per))


def next_asn(session) -> int:
    return (session.scalar(select(func.max(m.Document.asn))) or 0) + 1


def _pattern(cfg: dict) -> re.Pattern:
    return re.compile(rf"\b{re.escape(cfg['prefix'])}[\s:#-]*0*(\d{{1,9}})\b", re.IGNORECASE)


def take_asn_from_text(session, doc: m.Document) -> str | None:
    """A label read on the scan ("ASN 00123") files the document under that number, if it is free."""
    if doc.asn is not None or not doc.text:
        return None
    cfg = settings_of(session)
    hit = _pattern(cfg).search(doc.text[:4000])
    if not hit:
        return None
    n = int(hit.group(1))
    other = session.scalars(select(m.Document).where(m.Document.asn == n, m.Document.id != doc.id)).first()
    if other is not None:
        return f"{label_text(cfg, n)} on the page is already used by „{other.title}“; not taken."
    _set(cfg, doc, n, session)
    return f"{label_text(cfg, n)} read from the page."


def asn_of_codes(cfg: dict, codes: list[str]) -> int | None:
    """The number of an ASN label's QR code ("ASN00123", the configured prefix) among the codes of a page."""
    pat = re.compile(rf"{re.escape(cfg['prefix'])}[\s:#-]*0*(\d{{1,9}})", re.IGNORECASE)
    for c in codes:
        hit = pat.fullmatch(c.strip())
        if hit and int(hit.group(1)) > 0:
            return int(hit.group(1))
    return None


QR_SCALE = 3.0  # 216 dpi: a label's QR code (8 mm, 21 modules) has more than 3 pixels per module


def take_asn_from_qr(session, doc: m.Document, data: bytes, content_type: str) -> str | None:
    """The QR code of an ASN label on the first page (surer than the label's text): sets the ASN when the document has
    none and the number is free. A different ASN on the document, or a number another document has, is never
    overwritten: the number becomes a suggestion to check (`asn`). None: no label found (the page text is tried then)."""
    from . import pages, sandbox
    if content_type not in pages.PAGED:
        return None
    try:
        found = sandbox.codes(data, content_type, 1, scale=QR_SCALE)
    except (ImportError, ValueError):
        return None
    cfg = settings_of(session)
    n = asn_of_codes(cfg, (found.get("pages") or [[]])[0] if found.get("pages") else [])
    if n is None:
        return None
    if doc.asn == n:
        return ""
    other = session.scalars(select(m.Document).where(m.Document.asn == n, m.Document.id != doc.id)).first()
    if doc.asn is not None or other is not None:
        doc.suggestions = {**(doc.suggestions or {}), "asn": {"value": n, "source": "qr", "check": "check",
                                                              "conflict": "asn_taken" if other is not None else "asn_differs"}}
        if other is not None:
            return f"{label_text(cfg, n)} in the QR code is already used by „{other.title}“; please check."
        return f"{label_text(cfg, n)} in the QR code differs from {label_text(cfg, doc.asn or 0)}; please check."
    _set(cfg, doc, n, session)
    return f"{label_text(cfg, n)} read from the QR code."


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


def place_for(session, cfg: dict, doc: m.Document, n: int) -> str | None:
    box = box_for(cfg, doc)
    if box is None:
        return location_for(cfg, n)
    per = int(cfg.get("per_folder") or 0)
    if not per:
        return box
    inside = session.scalar(select(func.count()).select_from(m.Document).where(
        m.Document.deleted_at.is_(None), m.Document.id != doc.id, m.Document.asn.is_not(None),
        (m.Document.paper_location == box) | m.Document.paper_location.like(f"{box} / %"))) or 0
    part = inside // per + 1
    return box if part == 1 else f"{box} / {part}"


def _set(cfg: dict, doc: m.Document, n: int, session=None) -> None:
    doc.asn = n
    if not doc.paper_location:
        doc.paper_location = place_for(session, cfg, doc, n) if session is not None else location_for(cfg, n)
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


def labels_pdf(cfg: dict, start: int, count: int, layout: str, skip: int = 0, with_location: bool = True) -> bytes:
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
        text = label_text(cfg, n)
        ops = pages[page]
        ops += _qr_ops(f"{cfg['prefix']}{n:0{int(cfg['digits'])}d}", x + pad, y_top - h + pad, q)
        tx = x + 2 * pad + q
        room = w - (tx - x) - pad
        size = max(4.0, min(h * 0.42, room / (len(text) * 0.6)))
        loc = location_for(cfg, n) if with_location and cfg.get("mode", "single") == "single" else None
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


class PaperOut(PaperSettings):
    next_asn: int
    layouts: dict
    papers: int


class AssignIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    asn: int | None = s.Field(None, description="Number; empty = the next free one")


@command("paper.settings", "Paper originals: ASN format, folders, label sheet, next free number", input=s.Empty, output=PaperOut,
         method="GET", path="/paper")
def paper_settings(ctx: Context, p: s.Empty) -> PaperOut:
    cfg = settings_of(ctx.session)
    papers = ctx.session.scalar(select(func.count()).select_from(m.Document).where(m.Document.asn.is_not(None), m.Document.deleted_at.is_(None))) or 0
    return PaperOut(**{k: cfg[k] for k in DEFAULTS}, next_asn=next_asn(ctx.session), layouts={k: v["label"] for k, v in LAYOUTS.items()}, papers=papers)


@command("paper.save_settings", "Change the ASN format, folder size, place pattern, label sheet", input=PaperSettings, output=PaperOut,
         method="POST", path="/paper", kind="write")
def paper_save(ctx: Context, p: PaperSettings) -> PaperOut:
    if p.layout not in LAYOUTS:
        raise CommandError(f"layout: {', '.join(LAYOUTS)}")
    if p.mode not in MODES:
        raise CommandError(f"mode: {', '.join(MODES)}")
    from .workflows import OPS
    for r in p.rules:
        if not str(r.get("box", "")).strip() or any(c.get("op") not in OPS for c in r.get("conditions", [])):
            raise CommandError("Every rule needs a box and conditions with a known operator.")
    if not re.fullmatch(r"[A-Za-z]{1,8}", p.prefix):
        raise CommandError("prefix: 1–8 letters, e.g. ASN")
    row = ctx.session.get(m.Setting, "paper")
    if row is None:
        ctx.session.add(m.Setting(key="paper", value=p.model_dump()))
    else:
        row.value = p.model_dump()
    ctx.session.flush()
    return paper_settings(ctx, s.Empty())


@command("document.assign_asn", "Keep the paper: give the document the next free ASN (or a given one) and its place",
         input=AssignIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/asn", kind="write")
def assign_asn(ctx: Context, p: AssignIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    from .auditlog import audit
    d = _doc(ctx, p.id)
    cfg = settings_of(ctx.session)
    n = p.asn or next_asn(ctx.session)
    other = ctx.session.scalars(select(m.Document).where(m.Document.asn == n, m.Document.id != d.id)).first()
    if other is not None:
        raise CommandError(f"{label_text(cfg, n)} is already used by „{other.title}“.", 409)
    d.paper_location = None if d.asn != n else d.paper_location
    _set(cfg, d, n, ctx.session)
    audit(ctx.session, ctx.actor, "asn", d.id, {"asn": n, "place": d.paper_location})
    return detail(d)


class Box(s.BaseModel):
    place: str
    papers: int
    first_asn: int
    last_asn: int


class BoxList(s.BaseModel):
    items: list[Box]


@command("paper.boxes", "Boxes and folders with the number of papers and their ASN range", input=s.Empty, output=BoxList,
         method="GET", path="/paper/boxes")
def boxes(ctx: Context, p: s.Empty) -> BoxList:
    from . import auth
    q = select(m.Document.paper_location, func.count(), func.min(m.Document.asn), func.max(m.Document.asn)).where(
        m.Document.asn.is_not(None), m.Document.deleted_at.is_(None))
    if ctx.user_id:
        q = q.where(m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    rows = ctx.session.execute(q.group_by(m.Document.paper_location)).all()
    return BoxList(items=sorted((Box(place=r[0] or "—", papers=r[1], first_asn=r[2], last_asn=r[3]) for r in rows), key=lambda b: b.place))
