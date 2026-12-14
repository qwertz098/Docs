"""Receipts (Kassenbons) by QR code (Paperless-ngx-3 ideas, owner 2026-12-14: „Kassenbons per QR …“).

Two kinds of QR code are on receipts:

1. **A link to a digital receipt** (a vendor's e-receipt page). `receipt.read_qr` only says what a code holds (the host
   of the link); nothing is fetched then, nor while a document is recognised. Only `receipt.fetch` – a person's explicit
   click on "Fetch receipt", or an agent acting for the person – fetches it, as an outward request: https only, every
   hop's host must be public (resolved and checked; loopback, private, link-local and other non-global addresses are
   refused, also when a redirect leads there, and no administrator's allowlist applies: the link came from a third
   party), at most 5 redirects, a size limit and timeouts, PDF, pictures and HTML only. The file then goes through the
   normal intake (check, quarantine – a web page becomes a PDF when a renderer is set up, render.py, else it is held
   there like every HTML file –, text, suggestions) with the
   source `url`; the link is kept in the field `source_url`.
2. **The KassenSichV / TSE code on a paper receipt** (§ 146a AO). It is read locally, never over the network: when a
   stored picture or PDF carries it, its date, amounts and payments become suggestions marked `found` with the source
   `receipt_qr`, the way an e-invoice's data does (einvoice_docs.py); like every suggestion they never change a value a
   person set. What was read is kept in the hidden field `_receipt` (also for the receipt card on the document page).

Format of the TSE code (source: DSFinV-K, Anhang I "QR-Code für Kassenbelege", as specified by the DFKA for receipts
under § 146a AO and BSI TR-03153; twelve fields separated by ";"):

    V0;<kassen-seriennummer>;<processType>;<processData>;<transaktions-nummer>;<signatur-zaehler>;<start-zeit>;
    <log-time>;<sig-alg>;<log-time-format>;<signatur>;<public-key>

- `processType` "Kassenbeleg-V1": `processData` is `<Vorgangstyp>^<Brutto-Steuerumsätze>^<Zahlungen>`.
  Vorgangstyp: Beleg (a sale), AVTransfer, AVBestellung, AVTraining, AVBelegstorno, AVBelegabbruch, AVSachbezug,
  AVSonstige, AVRechnung.
- Brutto-Steuerumsätze: five gross amounts (two decimals, "." as decimal point) joined by "_", in the order of the
  DSFinV-K's VAT keys 1–5: allgemeiner Steuersatz (19 %), ermäßigter Steuersatz (7 %), Durchschnittsatz § 24 Abs. 1
  Nr. 3 UStG (10.7 %), Durchschnittsatz § 24 Abs. 1 Nr. 2 UStG (5.5 %), nicht steuerbar / 0 %. They are categories:
  the percentages are the usual ones, not part of the code (in the second half of 2020 the first two were 16 % and 5 %).
- Zahlungen: `<amount>:<Bar|Unbar>[:<currency>]` joined by "_" (cash or not cash; ISO 4217 currency, default EUR).
- start-zeit and log-time (the end of the transaction, the time on the receipt): ISO 8601 in UTC; Docs shows the local
  German time (CET/CEST). The TSE's serial number is the SHA-256 of its public key (BSI TR-03153).
- The signature is not checked here (it needs the TSE's log message, which the code does not carry in full).

Malformed codes never raise: `parse` answers None (not a TSE code) or what it could read, with warning codes.
"""
import base64
import hashlib
import logging
import re
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from email.message import Message
from pathlib import PurePosixPath
from urllib.parse import urljoin, urlsplit

import httpx

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.receipts")

FIELD = "_receipt"
SOURCE = "receipt_qr"  # the `source` of the suggestions a TSE code gives
# VAT categories of the five gross amounts, in the code's order, with the usual rate of each (DSFinV-K VAT keys 1–5)
RATES: tuple[tuple[str, float], ...] = (("normal", 19.0), ("reduced", 7.0), ("average_24_1_3", 10.7), ("average_24_1_2", 5.5), ("zero", 0.0))
PAYMENT_KINDS = {"bar": "cash", "unbar": "non_cash"}
MAX_CODE = 4000  # a TSE code is some 300–400 characters; anything far longer is no receipt code
_AMOUNT = re.compile(r"-?\d{1,12}(?:\.\d{1,2})?")
_CURRENCY = re.compile(r"[A-Z]{3}")
_PLAIN = re.compile(r"[^\x20-\x7e -￿]")  # control characters out of what is kept and shown


def _clean(v: str, limit: int = 100) -> str:
    return _PLAIN.sub("", v or "").strip()[:limit]


def _amount(v: str) -> Decimal | None:
    v = (v or "").strip()
    if not _AMOUNT.fullmatch(v):
        return None
    try:
        return Decimal(v)
    except InvalidOperation:
        return None


def _last_sunday(year: int, month: int) -> int:
    d = datetime(year, month + 1, 1) - timedelta(days=1) if month < 12 else datetime(year, 12, 31)
    return d.day - (d.weekday() + 1) % 7


def german_time(utc: datetime) -> datetime:
    """The local German time (CET, CEST from the last Sunday of March to the last Sunday of October, 01:00 UTC each) of
    a UTC time, without a time zone database (not every installation has one)."""
    y = utc.year
    start = datetime(y, 3, _last_sunday(y, 3), 1, tzinfo=UTC)
    end = datetime(y, 10, _last_sunday(y, 10), 1, tzinfo=UTC)
    return (utc + timedelta(hours=2 if start <= utc < end else 1)).replace(tzinfo=None)


def _time(v: str) -> datetime | None:
    """A time of the code in UTC: ISO 8601 (with Z, an offset, or none: UTC), or seconds since 1970 (unixTime)."""
    v = (v or "").strip()
    if not v or len(v) > 40:
        return None
    try:
        if re.fullmatch(r"\d{9,11}", v):
            got = datetime.fromtimestamp(int(v), UTC)
        else:
            got = datetime.fromisoformat(v.replace("z", "Z"))
            got = got.replace(tzinfo=UTC) if got.tzinfo is None else got.astimezone(UTC)
    except (ValueError, OverflowError, OSError):
        return None
    return got if 2000 <= got.year <= 2100 else None


def _process(data: str, out: dict) -> None:
    """processData of Kassenbeleg-V1 into `out`: kind, amounts per VAT category, total, payments."""
    bits = data.split("^")
    out["kind"] = _clean(bits[0], 40) or None
    if len(bits) < 2:
        out["warnings"].append("no_amounts")
        return
    raw = bits[1].split("_")
    values = [_amount(x) for x in raw]
    if len(raw) > len(RATES) or any(v is None for v in values):
        out["warnings"].append("bad_amounts")
        return
    if len(raw) < len(RATES):
        out["warnings"].append("few_amounts")
    amounts = {key: values[i] if i < len(values) else Decimal("0") for i, (key, _) in enumerate(RATES)}
    total = sum((v for v in amounts.values() if v is not None), Decimal("0"))
    if abs(total) >= Decimal(10) ** 12:
        out["warnings"].append("bad_amounts")
        return
    out["amounts"] = {k: float(v) for k, v in amounts.items() if v is not None}
    out["total"] = float(total)
    payments: list[dict] = []
    for part in (bits[2].split("_") if len(bits) > 2 and bits[2] else []):
        p = part.split(":")
        amount = _amount(p[0])
        if amount is None or len(p) < 2 or len(p) > 3 or abs(amount) >= Decimal(10) ** 12:
            out["warnings"].append("bad_payments")
            payments = []
            break
        cur = p[2].strip().upper() if len(p) == 3 else "EUR"
        if not _CURRENCY.fullmatch(cur):
            out["warnings"].append("bad_payments")
            payments = []
            break
        name = _clean(p[1], 20)
        payments.append({"type": PAYMENT_KINDS.get(name.lower(), "other"), "name": name, "amount": float(amount), "currency": cur})
    out["payments"] = payments[:20]
    euro = [Decimal(str(p["amount"])) for p in payments if p["currency"] == "EUR"]
    if payments and len(euro) == len(payments) and sum(euro, Decimal("0")) != total:
        out["warnings"].append("payments_mismatch")  # change given back is not in the code; a mismatch is worth a look


def parse(text) -> dict | None:
    """The TSE code of a German receipt (format above), or None when `text` is no such code. Never raises."""
    try:
        return _parse(text)
    except Exception:  # noqa: BLE001  garbage from a picture: no receipt code
        log.debug("TSE code not read", exc_info=True)
        return None


def _parse(text) -> dict | None:
    if not isinstance(text, str):
        return None
    code = text.strip()
    if not code.startswith("V0;") or len(code) > MAX_CODE:
        return None
    parts = code.split(";")
    if len(parts) < 8:
        return None
    parts += [""] * (12 - len(parts))
    _, serial, process_type, process_data, tx, counter, start, log_time, sig_alg, time_format, signature, public_key = parts[:12]
    out: dict = {"version": "V0", "client_serial": _clean(serial) or None, "process_type": _clean(process_type, 40) or None,
                 "transaction": _clean(tx, 40) or None, "signature_counter": _clean(counter, 40) or None,
                 "sig_alg": _clean(sig_alg, 60) or None, "time_format": _clean(time_format, 40) or None, "warnings": []}
    if len(parts) > 12:
        out["warnings"].append("extra_fields")
    if out["process_type"] == "Kassenbeleg-V1":
        _process(process_data, out)
    else:
        out["kind"] = None
    started, ended = _time(start), _time(log_time)
    when = ended or started
    if when is None:
        out["warnings"].append("bad_time")
    else:
        local = german_time(when)
        out["date"], out["time"] = local.date().isoformat(), local.strftime("%H:%M:%S")
        out["end"] = when.isoformat().replace("+00:00", "Z")
        if started is not None:
            out["start"] = started.isoformat().replace("+00:00", "Z")
    key = re.sub(r"\s+", "", public_key)
    if key:
        try:
            out["tse_serial"] = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()
        except ValueError:
            out["warnings"].append("bad_public_key")
    out["signed"] = bool(signature.strip())
    if "date" not in out and "amounts" not in out:
        return None  # neither a time nor amounts: whatever it is, nothing of a receipt can be read from it
    if "amounts" in out:
        out["currency"] = "EUR"  # the gross amounts are in the till's base currency, the euro (DSFinV-K)
    return out


def first(codes) -> dict | None:
    """The first TSE code among QR texts that could be read."""
    for c in codes or []:
        got = parse(c)
        if got is not None:
            return got
    return None


# --- recognition of stored documents ---------------------------------------------------------------------------------

_HINT = re.compile(r"(?<![a-z])tse(?![a-z])|kassensichv|signaturz[äa]hler|transaktions?[- ]?(?:nr|nummer)|seriennummer\s+(?:der\s+)?kasse|"
                   r"kassen-?seriennummer|(?<![a-z])tss(?![a-z])", re.I)
HINT_PAGES = 3  # a long receipt scanned on several pages has its code at the end
HINT_SCALE = 4.0  # 288 dpi: a TSE code (some 70 modules on 2–3 cm) needs more pixels than an ASN label


def may_hold(text: str | None) -> bool:
    """Does a document's text speak of a TSE (the words printed next to the code)? Then the pages are read once more,
    sharper, when the first look found no code."""
    return text is not None and _HINT.search(text[:200_000]) is not None


def recognise(session, doc: m.Document, data: bytes, content_type: str, codes: list[str] | None) -> None:
    """Called when a file is read (stored, read again, a new version): `codes` are the QR codes of the first page (None:
    not looked at). A TSE code keeps its data in `_receipt` (an earlier one's goes). Never stops a file from being
    stored."""
    fields = {k: v for k, v in (doc.fields or {}).items() if k != FIELD}
    found = first(codes)
    if found is None and codes is not None and may_hold(doc.text):
        from . import sandbox
        try:
            more = sandbox.codes(data, content_type, HINT_PAGES, scale=HINT_SCALE)
            found = first([c for page in more.get("pages") or [] for c in page])
        except (ImportError, ValueError) as exc:
            log.info("receipt codes of %s not read: %s", doc.id, str(exc)[:200])
    doc.fields = {**fields, FIELD: found} if found is not None else fields


def of(doc: m.Document | None) -> dict | None:
    v = (doc.fields or {}).get(FIELD) if doc is not None else None
    return v if isinstance(v, dict) else None


def overlay(out: dict, rec: dict, pool: dict) -> dict:
    """The suggestions with the TSE code's values over those of the text rules and a language model: the date always;
    amount, currency and the type Kassenbon (till_receipt, or a person's own type of that name) for a sale (Vorgangstyp
    Beleg) only – a training receipt or a cancellation is no purchase."""
    from .suggest import type_named

    def put(key: str, value) -> None:
        if value is not None and value != "":
            out[key] = {"value": value, "source": SOURCE, "check": "found"}

    put("doc_date", rec.get("date"))
    if rec.get("kind") == "Beleg" and isinstance(rec.get("total"), (int, float)):
        put("amount", rec["total"])
        put("currency", rec.get("currency") or "EUR")
        own = type_named("till_receipt", [(d["code"], d.get("label")) for d in pool.get("doc_types") or []]) if pool.get("doc_types") else None
        put("doc_type", own or "till_receipt")
    return out


# --- reading a QR code (nothing is fetched) --------------------------------------------------------------------------

class QrIn(s.BaseModel):
    text: str | None = s.Field(None, max_length=MAX_CODE * 2, description="The text of a QR code the device read itself (BarcodeDetector)")
    filename: str | None = s.Field(None, max_length=255, description="With content_base64: the picture's or PDF's name")
    content_base64: str | None = s.Field(None, description="A picture (or PDF) with the QR code, base64; checked first, nothing is stored")
    content_type: str | None = None


class QrCode(s.BaseModel):
    text: str = s.Field(description="The code's text (at most 4000 characters)")
    kind: str = s.Field(description="url (a link: https ones can be fetched with receipt_fetch) | receipt (the TSE code of a German "
                                    "receipt, read in `receipt`) | text (anything else)")
    url: str | None = None
    host: str | None = s.Field(None, description="The link's host: show it before anything is fetched")
    fetchable: bool = s.Field(False, description="An https link Docs would try to fetch (whether its host is public is checked when fetched)")
    problem: str | None = s.Field(None, description="Why a link is not fetchable: https_only | bad_url | private_address")
    receipt: dict | None = s.Field(None, description="kind receipt: kind (Vorgangstyp: Beleg = sale), date and time (German local time "
                                                     "of the end of the transaction), amounts (gross per VAT category: normal 19 %, "
                                                     "reduced 7 %, average_24_1_3 10.7 %, average_24_1_2 5.5 %, zero), total, "
                                                     "currency, payments [{type cash|non_cash|other, amount, currency}], client_serial, "
                                                     "tse_serial, transaction, signature_counter, warnings")


class QrOut(s.BaseModel):
    codes: list[QrCode] = s.Field(description="Every QR code found (an empty list: none)")
    pages: int | None = s.Field(None, description="Pages looked at (a picture: 1)")


def _hostname_problem(host: str) -> str | None:
    """private_address for a host that is plainly internal by its spelling (an internal IP literal, localhost, a name
    without a dot or under a local-only domain); the name lookup comes when it is fetched."""
    from . import net
    h = (host or "").strip().strip("[]").lower().rstrip(".")
    if not h:
        return "bad_url"
    ip = net.parse_ip(h)
    if ip is not None:
        return "private_address" if net.internal_ip(ip) else None
    if "." not in h or h == "localhost" or h.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".home.arpa", ".corp",
                                                      ".intranet", ".private", ".localdomain")):
        return "private_address"
    return None


def classify(text: str) -> QrCode:
    text = (text or "")[:MAX_CODE]
    rec = parse(text)
    if rec is not None:
        return QrCode(text=text, kind="receipt", receipt=rec)
    stripped = text.strip()
    if re.match(r"(?i)https?://", stripped) and not re.search(r"\s", stripped):
        u = urlsplit(stripped)
        try:
            host = u.hostname
        except ValueError:
            host = None
        problem = "bad_url" if not host or u.username or u.password else ("https_only" if u.scheme.lower() != "https" else _hostname_problem(host))
        return QrCode(text=text, kind="url", url=stripped[:2048], host=(host or "")[:255] or None, fetchable=problem is None and len(stripped) <= 2048,
                      problem=problem or (None if len(stripped) <= 2048 else "bad_url"))
    return QrCode(text=text, kind="text")


@command("receipt.read_qr", "What a QR code holds – read from a picture or PDF (checked first, nothing stored) or given as text: an https "
         "link to a digital receipt (its host; nothing is fetched – receipt_fetch does that on a person's request) or the TSE code of a "
         "German receipt (KassenSichV), read locally: date and time, gross amounts per VAT rate, total, payments, TSE serial and "
         "transaction number", input=QrIn, output=QrOut, method="POST", path="/receipts/read-qr")
def read_qr(ctx: Context, p: QrIn) -> QrOut:
    if p.text is not None and p.text.strip():
        return QrOut(codes=[classify(p.text)], pages=None)
    if not p.content_base64:
        raise CommandError("Give the code's text or a picture with it.", 400, code="nothing_to_read")
    try:
        data = base64.b64decode(p.content_base64, validate=True)
    except ValueError:
        raise CommandError("content_base64 is not valid base64.", 400, code="bad_base64")
    if not data:
        raise CommandError("The file is empty.", 400, code="empty")
    from .config import settings
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise CommandError(f"The file is larger than {settings.max_upload_mb} MB.", 413, code="too_large")
    from . import filecheck, pages, sandbox
    from .filing import _safe_name, stored_type
    name = _safe_name(p.filename or "qr.jpg")
    res = sandbox.check(data, name, p.content_type)  # fail closed: a file the check does not call clean is not read
    if res.status != filecheck.CLEAN:
        raise CommandError("The picture was not read: " + " ".join(res.reasons), 422, code="not_clean", reasons=list(res.reasons))
    ctype = stored_type(res.kind, name, p.content_type)
    if ctype not in pages.PAGED:
        raise CommandError("A QR code is read from a picture or a PDF.", 422, code="no_picture")
    try:
        got = sandbox.codes(data, ctype, HINT_PAGES, scale=HINT_SCALE)
    except ImportError:
        raise CommandError("No QR code reader is installed.", 503, code="no_qr_reader")
    except ValueError:
        raise CommandError("The picture cannot be read.", 422, code="unreadable")
    texts = list(dict.fromkeys(c for page in got.get("pages") or [] for c in page))[:20]
    return QrOut(codes=[classify(t) for t in texts], pages=len(got.get("pages") or []) or None)


# --- fetching a digital receipt (only on request) --------------------------------------------------------------------

MAX_MB = 20
MAX_HOPS = 5
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
DEADLINE = 60.0  # seconds for the whole fetch, redirects included
ACCEPT = "application/pdf, image/*;q=0.9, text/html;q=0.8"
USER_AGENT = "Docs (document management; receipt link opened by its user)"
_TYPES = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp", "image/tiff": "tif",
          "text/html": "html", "application/xhtml+xml": "html"}
_transport: httpx.BaseTransport | None = None  # tests stand in a transport here (no network)


def _max_bytes() -> int:
    from .config import settings
    return min(MAX_MB, settings.max_upload_mb) * 1024 * 1024


def _public(host: str) -> None:
    """Refuse a host that is internal by its spelling or resolves to any internal address (no allowlist: the link came
    from a QR code, not from an administrator). A name that cannot be resolved here passes: a direct connection then
    fails on its own (the connection is pinned to checked addresses), a proxy from the environment resolves it."""
    from . import net
    problem = _hostname_problem(host)
    if problem == "private_address" or (problem is None and any(net.internal_ip(ip) for ip in net._resolve(host.strip("[]")))):
        raise CommandError(f"{host} is an internal address; Docs fetches receipts only from public addresses.", 400, code="private_address",
                           host=host)
    if problem:
        raise CommandError("This is no web address Docs can fetch.", 400, code="bad_url")


def _checked(url: str) -> str:
    u = urlsplit(url)
    if u.scheme.lower() != "https":
        raise CommandError("Docs fetches receipts only over https.", 400, code="https_only")
    try:
        host = u.hostname
        u.port  # noqa: B018  a port that is no number raises here
    except ValueError:
        raise CommandError("This is no web address Docs can fetch.", 400, code="bad_url")
    if not host or u.username or u.password or len(url) > 2048 or re.search(r"[\s\x00-\x1f\x7f]", url):
        raise CommandError("This is no web address Docs can fetch.", 400, code="bad_url")
    _public(host)
    return host


def _client() -> httpx.Client:
    """A client that connects only to public addresses (every address of a name is checked at connect time, so a
    second lookup cannot answer differently), follows no redirect by itself and keeps nothing between fetches."""
    headers = {"User-Agent": USER_AGENT, "Accept": ACCEPT}
    if _transport is not None:
        return httpx.Client(transport=_transport, trust_env=False, follow_redirects=False, timeout=TIMEOUT, headers=headers)
    import httpcore

    from . import net
    t = httpx.HTTPTransport()
    pool = getattr(t, "_pool", None)
    if isinstance(pool, httpcore.ConnectionPool):
        pool._network_backend = net._PinnedBackend([])  # no allowlist
    return httpx.Client(transport=t, follow_redirects=False, timeout=TIMEOUT, headers=headers)


def _kind(declared: str, head: bytes) -> str | None:
    """The file's media type: the declared one when it is one Docs takes for a receipt; an unnamed one by its first bytes."""
    if declared in _TYPES:
        return declared
    if declared in ("", "application/octet-stream", "binary/octet-stream", "application/force-download"):
        if head.startswith(b"%PDF-"):
            return "application/pdf"
        if head.startswith(b"\x89PNG"):
            return "image/png"
        if head.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if re.match(rb"\s*(?:<!doctype html|<html)", head[:512], re.I):
            return "text/html"
    return None


def _filename(resp: httpx.Response, url: str, ctype: str, host: str) -> str:
    ext = _TYPES[ctype]
    msg = Message()
    msg["content-disposition"] = resp.headers.get("content-disposition", "")
    name = msg.get_filename() or PurePosixPath(urlsplit(url).path).name or ""
    name = re.sub(r"[^\w.\- ]", "_", name).strip(" ._")[:120]
    if not name:
        name = f"receipt-{host}"
    exts = {"jpg": (".jpg", ".jpeg"), "tif": (".tif", ".tiff"), "html": (".html", ".htm")}.get(ext, (f".{ext}",))
    return name if name.lower().endswith(exts) else f"{name}.{ext}"


def fetch(url: str) -> tuple[bytes, str, str, str]:
    """(content, media type, file name, final address) of a receipt link. CommandError for everything refused."""
    limit = _max_bytes()
    deadline = time.monotonic() + DEADLINE
    with _client() as c:
        for _hop in range(MAX_HOPS + 1):
            host = _checked(url)
            try:
                with c.stream("GET", url) as r:
                    if r.is_redirect:
                        url = urljoin(url, r.headers.get("location", ""))
                        continue
                    if r.status_code != 200:
                        raise CommandError(f"{host} answered HTTP {r.status_code}.", 502, code="fetch_failed", http_status=r.status_code, host=host)
                    size = r.headers.get("content-length", "")
                    if size.isdigit() and int(size) > limit:
                        raise CommandError(f"The receipt is larger than {limit // 1024 // 1024} MB.", 413, code="too_large")
                    buf = bytearray()
                    for chunk in r.iter_bytes():
                        buf += chunk
                        if len(buf) > limit:
                            raise CommandError(f"The receipt is larger than {limit // 1024 // 1024} MB.", 413, code="too_large")
                        if time.monotonic() > deadline:
                            raise CommandError(f"{host} took too long.", 504, code="fetch_timeout", host=host)
                    data = bytes(buf)
                    declared = r.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    ctype = _kind(declared, data[:1024])
                    if ctype is None:
                        raise CommandError(f"{host} sent no PDF, picture or web page ({declared or 'no type'}).", 422, code="unsupported_type",
                                           content_type=declared[:100])
                    if not data:
                        raise CommandError("The receipt is empty.", 502, code="fetch_failed", host=host)
                    return data, ctype, _filename(r, url, ctype, host), url
            except CommandError as exc:
                if exc.code == "internal_address":  # the pinned connection refused an address (net._PinnedBackend)
                    raise CommandError(f"{host} is an internal address; Docs fetches receipts only from public addresses.", 400,
                                       code="private_address", host=host) from None
                raise
            except httpx.TimeoutException:
                raise CommandError(f"{host} took too long.", 504, code="fetch_timeout", host=host)
            except httpx.HTTPError:
                raise CommandError(f"{host} could not be reached.", 502, code="fetch_failed", host=host)
            if time.monotonic() > deadline:
                raise CommandError(f"{host} took too long.", 504, code="fetch_timeout", host=host)
    raise CommandError("Too many redirects.", 502, code="too_many_redirects")


class FetchIn(s.BaseModel):
    url: str = s.Field(max_length=2048, description="The https link of a digital receipt (from receipt_read_qr)")
    space_id: str | None = s.Field(None, description="Target space; default the personal space")
    title: str | None = s.Field(None, max_length=300)


@command("receipt.fetch", "Fetch a digital receipt from its https link (a request to the outside, only on a person's request): public "
         "hosts only (every redirect checked), at most 20 MB, PDF, pictures or HTML; stored like an upload (check, quarantine – a web "
         "page becomes a PDF next to the page when the PDF renderer is set up, else it is held there like every HTML file –, text, "
         "suggestions) with the source url and the link in the field source_url",
         input=FetchIn, output=s.DocumentDetail, method="POST", path="/receipts/fetch", kind="write")
def fetch_receipt(ctx: Context, p: FetchIn) -> s.DocumentDetail:
    from . import auth, documents, search
    from .auditlog import audit_now
    from .filing import add_document
    url = p.url.strip()
    space = auth.default_space(ctx, p.space_id)  # the right to store there first: nothing is fetched for a space one may not write
    try:
        data, ctype, name, final = fetch(url)
    except CommandError as exc:
        audit_now(ctx.session, ctx.actor, "receipt_fetch", None, {"host": (urlsplit(url).hostname or "")[:255], "refused": exc.code})
        raise
    meta = {"host": urlsplit(final).hostname, "bytes": len(data), "type": ctype, "via": ctx.via}
    d = add_document(ctx.session, data, name, ctype, ctx.actor, source="url", title=(p.title or "").strip()[:300] or None, space_id=space)
    d.fields = {**(d.fields or {}), "source_url": url}
    search.index(ctx.session, d)
    from .auditlog import audit
    audit(ctx.session, ctx.actor, "receipt_fetch", d.id, {**meta, "url": url[:500]})
    return documents.with_check(d)
