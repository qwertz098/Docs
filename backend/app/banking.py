"""Paying an invoice from the document: payee, IBAN check, GiroCode and Swiss QR-bill (Kristian 2026-12-11:
"zusätzlich QR code pro vorgang bzw. neben der rechnung anzeigen"; 2026-12-12: Docs keeps what belongs to the
document – recognised deadlines, amounts, IBAN and partner, "GiroCode/QR-Rechnung zum Bezahlen aus dem Dokument").

Accounts, bookings, payment matching and transfer files are not Docs' business any more: contracts and money belong
to the ERP (decision of 2026-12-12). Bank exchange files are kept as documents (bankfiles.py).

IBANs of all IBAN countries are checked offline (iban.py: format, check digits, national check digits, bank
directory, the Bundesbank file an administrator may upload) and against the own documents: a known payee with a new
IBAN, or a known IBAN under another name, is flagged ("Empfängerprüfung light"; the real Verification of Payee is
done by the bank). Invoices carry their currency (ISO 4217); the GiroCode is euro only, the Swiss QR-bill takes CHF
and EUR. Texts are made in the reader's language (i18n.BANK).
"""
import base64
import re
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import String, cast, select

from . import i18n
from . import iban as ib
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings


# --- IBAN -------------------------------------------------------------------------------------------------------

def norm_iban(iban: str | None) -> str:
    return ib.norm(iban)


def iban_problem(iban: str | None, lang: str = "en") -> str | None:
    """None if the IBAN is right as far as can be checked offline; otherwise what is wrong, in the reader's language."""
    hit = ib.issue(iban)
    return i18n.bank("iban_" + hit[0], lang, *hit[1]) if hit else None


def bank_of(iban: str) -> dict | None:
    return ib.bank_of(iban)


def _blz_path():
    return ib._blz_path()


def _known(session, spaces: list[str] | None) -> list[tuple[str, str]]:
    """(IBAN, payee) pairs from the own invoices: documents with an IBAN field and a correspondent."""
    q = (select(m.Document.fields, m.Correspondent.name).join(m.Correspondent, m.Document.correspondent_id == m.Correspondent.id)
         .where(m.Document.deleted_at.is_(None), cast(m.Document.fields, String).like('%"iban"%')))
    if spaces is not None:
        q = q.where(m.Document.space_id.in_(spaces or [""]))
    out = []
    for fields, name in session.execute(q.limit(5000)).all():
        x = norm_iban((fields or {}).get("iban"))
        if x and name:
            out.append((x, name))
    return out


def iban_report(session, iban: str, name: str | None = None, correspondent: str | None = None, lang: str = "en",
                home: str | None = None, spaces: list[str] | None = None) -> dict:
    """Formal check plus the own documents: which payee this IBAN was on so far, and which IBANs this payee had.
    home: the own country (region.py); an IBAN from elsewhere gets a note "abroad". spaces: the documents looked at
    (the reader's; None: all)."""
    x = norm_iban(iban)
    hit = ib.issue(x)
    out: dict[str, Any] = {"iban": x, "ok": hit is None, "problem": iban_problem(x, lang), "problem_code": hit[0] if hit else None, "country": x[:2] or None,
           "bank": bank_of(x) if hit is None else None, "national_check": ib.has_national_check(x[:2]), "known_names": [],
           "warnings": [], "warning_codes": []}
    if hit:
        return out

    def warn(code: str, *args):
        out["warnings"].append(i18n.bank(code, lang, *args))
        out["warning_codes"].append(code)
    known = _known(session, spaces)
    names = sorted({n for i, n in known if i == x})
    out["known_names"] = names[:10]
    who = correspondent or name
    if who:
        key = _fold(who)
        if names and not any(_similar(key, _fold(n)) for n in names):
            warn("warn_other_name", ", ".join(names[:3]), who)
        other = {i for i, n in known if i != x and _similar(key, _fold(n))}
        if other and not names:
            warn("warn_new_iban", who, ", ".join(sorted(other)[:2]))
    if home and x[:2] != home.upper():
        warn("warn_foreign", x[:2])
    return out


def _fold(t: str) -> str:
    t = t.lower().translate(str.maketrans("äöüß", "aous"))
    t = re.sub(r"\b(gmbh|ag|kg|se|eg|ug|mbh|e\.?v\.?|gbr|ohg|co|kgaa|und|&)\b", " ", t)
    return " ".join(re.findall(r"[a-z0-9]+", t))


def _similar(a: str, b: str) -> bool:
    wa, wb = set(a.split()), set(b.split())
    return bool(wa and wb) and (len(wa & wb) / min(len(wa), len(wb)) >= 0.5)


def girocode_payload(name: str, iban: str, amount: Decimal | float | None, purpose: str, bic: str | None = None) -> str:
    """EPC069-12 (GiroCode / EPC QR), version 002, UTF-8."""
    amt = f"EUR{Decimal(str(amount)):.2f}" if amount else ""
    return "\n".join(["BCD", "002", "1", "SCT", (bic or "").strip(), name.strip()[:70], norm_iban(iban), amt, "", "", purpose.strip()[:140]])


PAYEE_ADDRESS = ("payee_street", "payee_number", "payee_postal_code", "payee_town", "payee_country")


def payment_data(session, d: m.Document, lang: str = "en", home: str | None = None, spaces: list[str] | None = None) -> dict:
    """Payee, IBAN, amount, currency, purpose and (for QR-bills) address and reference from the invoice: fields first,
    then a payment QR code read from the scan, then suggestions; with the IBAN report."""
    f, sug = d.fields or {}, d.suggestions or {}
    qr = f.get("payment_qr") or {}

    def pick(k: str, qr_key: str | None = None):
        if f.get(k):
            return f[k]
        if qr_key and qr.get(qr_key):
            return qr[qr_key]
        v = sug.get(k)
        return v.get("value") if isinstance(v, dict) else None

    iban = norm_iban(pick("iban", "iban"))
    inv = pick("invoice_number")
    name = (d.correspondent.name if d.correspondent else "") or qr.get("name") or ""
    # without a currency on the invoice, a Swiss or Liechtenstein IBAN means francs (fourth review: the payment box of a
    # CH invoice showed EUR and could not offer the right QR-bill)
    currency = (d.currency or qr.get("currency") or ("CHF" if (iban or "")[:2] in ("CH", "LI") else "EUR")).upper()
    amount = float(d.amount) if d.amount is not None else qr.get("amount")
    purpose = qr.get("message") or ((i18n.bank("purpose_invoice", lang, inv) if inv else d.title) or "")
    out: dict[str, Any] = {"document_id": d.id, "title": d.title, "name": name, "iban": iban or None, "bic": f.get("bic") or qr.get("bic"),
           "amount": amount, "currency": currency, "purpose": purpose[:140],
           "reference": f.get("payment_reference") or qr.get("reference"),
           "address": {k.removeprefix("payee_"): f.get(k) or qr.get(k.removeprefix("payee_")) for k in PAYEE_ADDRESS},
           "qr_read": qr or None, "due_date": d.due_date.isoformat() if d.due_date else None,
           "girocode": currency == "EUR", "qrbill": currency in ("CHF", "EUR") and (iban or "")[:2] in ("CH", "LI"),
           "report": iban_report(session, iban, correspondent=name, lang=lang, home=home, spaces=spaces) if iban else None}
    if not out["address"]["country"] and (iban or "")[:2] in ("CH", "LI"):
        out["address"]["country"] = iban[:2]
    if out["report"] and out["report"].get("bank") and not out["bic"]:
        out["bic"] = out["report"]["bank"]["bic"]
    return out


# --- commands -----------------------------------------------------------------------------------------------------------

def _t(ctx: Context, key: str, *args) -> str:
    return i18n.bank(key, ctx.lang, *args)


def _home(ctx: Context) -> str | None:
    from . import region
    return region.country(ctx.session, ctx.locale)


def _spaces(ctx: Context) -> list[str] | None:
    from . import auth
    return auth.readable(ctx.session, ctx.user_id) if ctx.user_id else None


class IbanIn(s.BaseModel):
    iban: str
    name: str | None = None


class Directory(s.BaseModel):
    source: str | None = s.Field(None, description="Where the bank directory comes from")
    iban_countries: list[str] = s.Field(description="Countries whose IBAN format (length, structure) is checked")
    bank_countries: list[str] = s.Field(description="Countries with a bank directory (bank name, BIC from the bank code)")
    national_check: list[str] = s.Field(description="Countries whose national check digits of the account number are checked")
    bundesbank_file: bool = s.Field(description="Bundesbank bank code file uploaded (wins for German IBANs, adds the place)")


@command("banking.directory", "What the offline IBAN check knows: IBAN countries, bank directories, national check digits",
         input=s.Empty, output=Directory, method="GET", path="/banking/directory", tag="banking")
def directory(ctx: Context, p: s.Empty) -> Directory:
    return Directory(**ib.coverage())


class IbanReport(s.BaseModel):
    iban: str
    ok: bool
    problem: str | None = None
    problem_code: str | None = s.Field(None, description="format | country | length | check | bban | national")
    country: str | None = None
    bank: dict | None = None
    national_check: bool = s.Field(False, description="The national check digits of this country were checked too")
    known_names: list[str] = s.Field([], description="Payees this IBAN belongs to on the own invoices (documents the reader may read)")
    warnings: list[str] = []
    warning_codes: list[str] = []


@command("iban.check", "Check an IBAN offline: format and check digits of all IBAN countries, national check digits, bank "
         "(directory; Bundesbank file for DE), and the own invoices (a known payee with another IBAN)", input=IbanIn, output=IbanReport, method="POST",
         path="/iban/check", tag="banking")
def check_iban(ctx: Context, p: IbanIn) -> IbanReport:
    return IbanReport(**iban_report(ctx.session, p.iban, name=p.name, lang=ctx.lang, home=_home(ctx), spaces=_spaces(ctx)))


class PaymentOut(s.BaseModel):
    data: dict = s.Field(description="Payee, IBAN with its check, amount, currency, purpose, reference, QR-bill address, which codes fit")


def _payment_out(ctx: Context, d: m.Document) -> PaymentOut:
    return PaymentOut(data=payment_data(ctx.session, d, ctx.lang, _home(ctx), _spaces(ctx)))


@command("document.payment", "Payment data of an invoice (payee, IBAN check, amount, currency, purpose, QR-bill address)", input=s.IdIn, output=PaymentOut, method="GET", path="/documents/{id}/payment", tag="banking")
def document_payment(ctx: Context, p: s.IdIn) -> PaymentOut:
    from .documents import _doc
    return _payment_out(ctx, _doc(ctx, p.id, write=False))


class PayeeIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    street: str | None = None
    number: str | None = None
    postal_code: str | None = None
    town: str | None = None
    country: str | None = None
    reference: str | None = s.Field(None, description="QR reference (27 digits) or creditor reference (RF…) of the invoice")


@command("document.payee", "Payee address and payment reference of an invoice (for the Swiss QR-bill)",
         input=PayeeIn, output=PaymentOut, method="POST", path="/documents/{id}/payee", kind="write", tag="banking")
def save_payee(ctx: Context, p: PayeeIn) -> PaymentOut:
    from .documents import _doc
    d = _doc(ctx, p.id)
    f = dict(d.fields or {})
    for k in ("street", "number", "postal_code", "town", "country"):
        v = (getattr(p, k) or "").strip()[:70]
        f["payee_" + k] = (v.upper()[:2] if k == "country" else v) or None
    ref = re.sub(r"\s", "", p.reference or "").upper()
    f["payment_reference"] = ref or None
    d.fields = {k: v for k, v in f.items() if v is not None}
    ctx.session.flush()
    return _payment_out(ctx, d)


@command("document.payment_qr", "Read a payment QR code (Swiss QR-bill, GiroCode) from the scanned invoice and keep it with the "
         "invoice's payment data", input=s.IdIn, output=PaymentOut, method="POST", path="/documents/{id}/payment-qr", kind="write", tag="banking")
def read_payment_qr(ctx: Context, p: s.IdIn) -> PaymentOut:
    from . import documents, filing, sandbox, storage
    d = documents._doc(ctx, p.id)
    f = filing.main_file(d)
    try:
        codes = sandbox.payment_qr(storage.get(f.storage_key), f.content_type)
    except ImportError as exc:
        raise CommandError(_t(ctx, "err_qr_read"), 501, code="qr_reader_missing") from exc
    except (ValueError, OSError) as exc:
        raise CommandError(_t(ctx, "err_qr_page"), 422, code="no_page") from exc
    fields = dict(d.fields or {})
    if codes:
        fields["payment_qr"] = codes[0]
    else:
        fields.pop("payment_qr", None)
    fields["payment_qr_read"] = date.today().isoformat()
    d.fields = fields
    if codes and d.amount is None and codes[0].get("amount"):
        from .money import amount_or_none
        v = amount_or_none(codes[0]["amount"])
        d.amount = float(v) if v is not None else None  # the column is Numeric(14, 2), typed float like workflows._num
    if codes and not d.currency and codes[0].get("currency"):
        d.currency = codes[0]["currency"]
    ctx.session.flush()
    return _payment_out(ctx, d)


class CodeIn(s.BaseModel):
    id: str = s.Field(description="Document id (the invoice)")
    kind: str = s.Field("auto", description="girocode (EPC QR, euro only) | qrbill (Swiss QR-bill, CHF or EUR to a Swiss or "
                                            "Liechtenstein IBAN) | auto (the one that fits the invoice)")
    name: str | None = None
    iban: str | None = None
    amount: float | None = None
    currency: str | None = None
    purpose: str | None = s.Field(None, description="Purpose (GiroCode) or message (QR-bill)")
    bic: str | None = None
    street: str | None = None
    number: str | None = None
    postal_code: str | None = None
    town: str | None = None
    country: str | None = None
    reference: str | None = None


class CodeOut(s.BaseModel):
    kind: str = s.Field(description="girocode | qrbill")
    payload: str = s.Field(description="The text in the code (what the banking app reads)")
    svg: str = s.Field(description="The code as an SVG picture")


def _payee(ctx: Context, d: m.Document, name: str | None, iban: str | None):
    pd = payment_data(ctx.session, d, ctx.lang, _home(ctx), _spaces(ctx))
    iban = iban or pd["iban"]
    name = name or pd["name"]
    if not iban:
        raise CommandError(_t(ctx, "err_no_iban"), 409, code="no_iban")
    problem = iban_problem(iban, ctx.lang)
    if problem:
        raise CommandError(problem, 409, code="bad_iban")
    if not name:
        raise CommandError(_t(ctx, "err_no_payee"), 409, code="no_payee")
    return pd, iban, name


@command("document.payment_code", "The payment code of an invoice for the banking app: GiroCode (EPC QR, euro only) or Swiss "
         "QR-bill (with the Swiss cross, CHF or EUR); payee, IBAN, amount, currency, purpose, address and reference can be "
         "overridden. Answers the code's text and the picture (SVG)", input=CodeIn, output=CodeOut, method="GET",
         path="/documents/{id}/payment-code", tag="banking")
def payment_code(ctx: Context, p: CodeIn) -> CodeOut:
    import io
    from . import documents, qrbill
    d = documents._doc(ctx, p.id, write=False)
    pd, iban, name = _payee(ctx, d, p.name, p.iban)
    currency = (p.currency or pd["currency"] or "EUR").upper()
    swiss = norm_iban(iban)[:2] in ("CH", "LI") and currency in ("CHF", "EUR")
    kind = p.kind if p.kind in ("girocode", "qrbill") else ("qrbill" if swiss else "girocode")
    if kind == "girocode":
        cur = (p.currency or pd["currency"] or "EUR").upper()
        if cur != "EUR":
            raise CommandError(_t(ctx, "err_girocode_chf" if cur == "CHF" else "err_girocode_currency", cur), 409, code="not_euro")
        import segno
        text = girocode_payload(name, iban, p.amount if p.amount is not None else pd["amount"], p.purpose or pd["purpose"], p.bic or pd["bic"])
        buf = io.BytesIO()
        segno.make_qr(text, error="m", encoding="utf-8").save(buf, kind="svg", scale=6, border=2, xmldecl=False)
        return CodeOut(kind=kind, payload=text, svg=buf.getvalue().decode())
    adr = pd["address"]
    try:
        text = qrbill.payload(iban=iban, name=name, street=p.street if p.street is not None else adr["street"],
                              number=p.number if p.number is not None else adr["number"],
                              postal_code=p.postal_code if p.postal_code is not None else (adr["postal_code"] or ""),
                              town=p.town if p.town is not None else (adr["town"] or ""), country=(p.country or adr["country"] or "").upper(),
                              amount=p.amount if p.amount is not None else pd["amount"], currency=(p.currency or pd["currency"] or "CHF").upper(),
                              reference=p.reference if p.reference is not None else pd["reference"],
                              message=p.purpose if p.purpose is not None else pd["purpose"])
    except qrbill.QrBillError as exc:
        raise CommandError(i18n.bank(exc.key, ctx.lang, *exc.args_), 409, code="qrbill_invalid") from exc
    return CodeOut(kind=kind, payload=text, svg=qrbill.svg(text))


class BlzIn(s.BaseModel):
    content_base64: str = s.Field(description="The Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT), base64")


class BlzOut(s.BaseModel):
    banks: int = s.Field(description="Banks in the file (main offices)")


@command("banking.blz_upload", "Administrators: upload the Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT) for "
         "bank names, places and BIC of German IBANs", input=BlzIn, output=BlzOut, method="POST", path="/banking/blz",
         kind="write", tag="banking", admin=True, people_only=True)
def blz_upload(ctx: Context, p: BlzIn) -> BlzOut:
    import binascii
    try:
        data = base64.b64decode(p.content_base64, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise CommandError("content_base64: not base64.", 400, code="bad_base64") from exc
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise CommandError(f"The file is larger than {settings.max_upload_mb} MB.", 413, code="too_large")
    lines = data.decode("latin-1", errors="replace").splitlines()
    if not lines or not all(len(x) >= 150 and x[:8].isdigit() for x in lines[:5]):
        raise CommandError("This is not the Bundesbank bank code file (fixed-width text, one bank code per line).", 400, code="not_blz")
    (settings.data_dir / "blz.txt").write_bytes(data)
    return BlzOut(banks=sum(1 for x in lines if len(x) >= 150 and x[8] == "1"))
