"""Swiss QR-bill (QR-Rechnung): the payload of the Swiss QR Code after SIX "Swiss Implementation Guidelines for the
QR-bill" (version 2.3, data structure version 0200, structured addresses only), its picture with the Swiss cross, and
reading payment QR codes (QR-bill and GiroCode/EPC) from a scanned invoice.

The library `qrbill` is not used: it needs python-stdnum (LGPL). The picture is made with segno (as the GiroCode);
reading uses zxing-cpp (Apache-2.0) where it is installed.
"""
import re
import unicodedata
from decimal import Decimal

from .iban import norm

QRR_TABLE = (0, 9, 4, 6, 8, 2, 7, 1, 3, 5)


class QrBillError(ValueError):
    def __init__(self, key: str, *args):
        super().__init__(key)
        self.key, self.args_ = key, args


def is_qr_iban(iban: str) -> bool:
    x = norm(iban)
    return x[:2] in ("CH", "LI") and len(x) == 21 and x[4:9].isdigit() and 30000 <= int(x[4:9]) <= 31999


def qrr_check(digits: str) -> int:
    carry = 0
    for d in digits:
        carry = QRR_TABLE[(carry + int(d)) % 10]
    return (10 - carry) % 10


def qrr_valid(ref: str) -> bool:
    r = re.sub(r"\s", "", ref or "")
    return bool(re.fullmatch(r"\d{27}", r)) and qrr_check(r[:26]) == int(r[26])


def scor_valid(ref: str) -> bool:
    """ISO 11649 creditor reference: RF, two check digits, 1 to 21 letters or digits."""
    r = re.sub(r"\s", "", ref or "").upper()
    if not re.fullmatch(r"RF\d{2}[A-Z0-9]{1,21}", r):
        return False
    return int("".join(str(int(c, 36)) for c in r[4:] + r[:4])) % 97 == 1


def reference_type(ref: str | None) -> str:
    r = re.sub(r"\s", "", ref or "")
    if not r:
        return "NON"
    if qrr_valid(r):
        return "QRR"
    if scor_valid(r):
        return "SCOR"
    return "?"


def _latin(text: str | None, n: int) -> str:
    """The QR-bill character set is Latin; other letters lose their accents, the rest becomes a full stop."""
    out = []
    for c in (text or "").replace("\r", " ").replace("\n", " "):
        if 0x20 <= ord(c) <= 0x7E or 0xA0 <= ord(c) <= 0x17F or c in "ȘșȚț€":
            out.append(c)
        else:
            base = unicodedata.normalize("NFKD", c)[0]
            out.append(base if 0x20 <= ord(base) <= 0x7E else ".")
    return "".join(out).strip()[:n]


def payload(*, iban: str, name: str, street: str | None, number: str | None, postal_code: str, town: str, country: str,
            amount: Decimal | float | None, currency: str, reference: str | None = None, message: str | None = None,
            debtor: dict | None = None) -> str:
    """The text of the Swiss QR Code. QrBillError(key) when the data does not make a valid QR-bill."""
    x = norm(iban)
    if currency not in ("CHF", "EUR"):
        raise QrBillError("err_qr_currency", currency)
    if x[:2] not in ("CH", "LI") or len(x) != 21:
        raise QrBillError("err_qr_iban")
    if not (name or "").strip() or not (postal_code or "").strip() or not (town or "").strip() or not re.fullmatch(r"[A-Za-z]{2}", country or ""):
        raise QrBillError("err_qr_address")
    ref = re.sub(r"\s", "", reference or "").upper()
    kind = reference_type(ref)
    if kind == "?":
        raise QrBillError("err_qr_reference", reference)
    if is_qr_iban(x) and kind != "QRR":
        raise QrBillError("err_qr_needs_qrr")
    if not is_qr_iban(x) and kind == "QRR":
        raise QrBillError("err_qr_no_qrr")
    amt = ""
    if amount not in (None, ""):
        a = Decimal(str(amount)).quantize(Decimal("0.01"))
        if not Decimal("0.01") <= a <= Decimal("999999999.99"):
            raise QrBillError("err_qr_amount")
        amt = f"{a:.2f}"
    d = debtor or {}
    has_debtor = bool((d.get("name") or "").strip() and (d.get("town") or "").strip() and re.fullmatch(r"[A-Za-z]{2}", d.get("country") or ""))
    debtor_lines = (["S", _latin(d.get("name"), 70), _latin(d.get("street"), 70), _latin(d.get("number"), 16), _latin(d.get("postal_code"), 16),
                     _latin(d.get("town"), 35), d["country"].upper()] if has_debtor else [""] * 7)
    lines = ["SPC", "0200", "1", x,
             "S", _latin(name, 70), _latin(street, 70), _latin(number, 16), _latin(postal_code, 16), _latin(town, 35), country.upper(),
             *[""] * 7,  # ultimate creditor: reserved
             amt, currency, *debtor_lines,
             kind, ref if kind != "NON" else "", _latin(message, 140), "EPD"]
    return "\n".join(lines)


def svg(text: str, size_mm: int = 46) -> bytes:
    """The Swiss QR Code as SVG: error correction M, the Swiss cross (7 x 7 mm on 46 x 46 mm) in the middle."""
    import segno
    qr = segno.make_qr(text, error="m", encoding="utf-8", boost_error=False)
    matrix = qr.matrix
    n = len(matrix)
    border = 2
    total = n + 2 * border
    path = []
    for y, row in enumerate(matrix):
        x = 0
        while x < n:
            if row[x]:
                start = x
                while x < n and row[x]:
                    x += 1
                path.append(f"M{start + border} {y + border}h{x - start}v1h-{x - start}z")
            else:
                x += 1
    c = total / 2
    s = n * 7 / 46  # the cross logo, with its white margin
    k = s * 0.84  # the black square
    arm, length = k * 6 / 32, k * 20 / 32
    cross = (f'<rect x="{c - s / 2:.3f}" y="{c - s / 2:.3f}" width="{s:.3f}" height="{s:.3f}" fill="#fff"/>'
             f'<rect x="{c - k / 2:.3f}" y="{c - k / 2:.3f}" width="{k:.3f}" height="{k:.3f}" fill="#000"/>'
             f'<rect x="{c - arm / 2:.3f}" y="{c - length / 2:.3f}" width="{arm:.3f}" height="{length:.3f}" fill="#fff"/>'
             f'<rect x="{c - length / 2:.3f}" y="{c - arm / 2:.3f}" width="{length:.3f}" height="{arm:.3f}" fill="#fff"/>')
    mm = size_mm * total / n
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" width="{mm:.1f}mm" height="{mm:.1f}mm" '
            f'shape-rendering="crispEdges"><rect width="{total}" height="{total}" fill="#fff"/>'
            f'<path fill="#000" d="{"".join(path)}"/>{cross}</svg>').encode()


# --- reading payment QR codes -----------------------------------------------------------------------------------------

def parse_qrbill(text: str) -> dict | None:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if len(lines) < 31 or lines[0] != "SPC" or not lines[1].startswith("02"):
        return None
    adr = lines[4:11]
    if adr[0] == "K":  # combined address (older bills): line 1 street, line 2 postal code and town
        hit = re.match(r"(\S+)\s+(.*)", adr[3] or "")
        street, number, postal, town = adr[2], "", hit.group(1) if hit else "", hit.group(2) if hit else adr[3]
    else:
        street, number, postal, town = adr[2], adr[3], adr[4], adr[5]
    amount = lines[18].strip()
    return {"kind": "qrbill", "iban": norm(lines[3]), "name": adr[1], "street": street, "number": number, "postal_code": postal,
            "town": town, "country": adr[6], "amount": float(amount) if re.fullmatch(r"\d+(\.\d{1,2})?", amount) else None,
            "currency": lines[19].strip() or None, "reference_type": lines[27].strip(), "reference": lines[28].strip() or None,
            "message": lines[29].strip() or None}


def parse_girocode(text: str) -> dict | None:
    lines = text.replace("\r\n", "\n").split("\n")
    if len(lines) < 7 or lines[0] != "BCD" or lines[3] != "SCT":
        return None
    amount = (lines[7] if len(lines) > 7 else "").strip()
    hit = re.fullmatch(r"([A-Z]{3})(\d+(?:\.\d{1,2})?)", amount)
    ref = lines[9].strip() if len(lines) > 9 else ""
    text_ = lines[10].strip() if len(lines) > 10 else ""
    return {"kind": "girocode", "iban": norm(lines[6]), "bic": lines[4].strip() or None, "name": lines[5].strip(),
            "amount": float(hit.group(2)) if hit else None, "currency": hit.group(1) if hit else "EUR",
            "reference": ref or None, "message": text_ or None}


def read_codes(pages: list[bytes]) -> list[dict]:
    """Payment QR codes (QR-bill, GiroCode) on page pictures (PNG/JPEG bytes). ImportError without zxing-cpp."""
    import io

    import zxingcpp
    from PIL import Image
    found = []
    for png in pages:
        img = Image.open(io.BytesIO(png))
        img.load()
        for r in zxingcpp.read_barcodes(img.convert("L"), formats=zxingcpp.BarcodeFormat.QRCode):  # type: ignore[arg-type]  # one format: zxing-cpp 2 and 3
            hit = parse_qrbill(r.text) or parse_girocode(r.text)
            if hit and hit not in found:
                found.append(hit)
    return found


def read_document(data: bytes, content_type: str) -> list[dict]:
    """Payment QR codes of a PDF (first two and last two pages, rendered at 288 dpi) or a picture."""
    from . import reading
    if content_type == "application/pdf":
        n = reading.page_count(data)
        idx = sorted({i for i in (0, 1, n - 2, n - 1) if 0 <= i < n})
        return read_codes([reading.render_page(data, i, scale=4.0) for i in idx])
    if content_type.startswith("image/"):
        return read_codes([data])
    return []
