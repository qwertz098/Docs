"""E-invoices kept as documents (Paperless-ngx comparison, item 4; owner 2026-12-14: „und alles Offene dann auch noch
umsetzen.“): when a stored file is an electronic invoice – an XRechnung or other UBL/CII XML, or a PDF/A-3 with the
invoice XML attached (ZUGFeRD, Factur-X) – its structured data fills the document's recognised fields.

- Read like every file from outside: in the sandbox, or in the reader child with its limits (op `einvoice`,
  einvoice.py, the shared library werkbank-einvoice). A PDF is only looked at when it carries an attached file.
- What was read is kept in the hidden field `_einvoice` (format, whether it came inside a PDF, type, number, dates,
  amounts, seller, IBAN, references, warning codes); the suggestions are made from it every time they are renewed.
- Structured data beats the text rules: number, issue date, due date, gross amount and currency, net and tax amount,
  seller (as correspondent: an existing one of the same name is taken), the seller's VAT ID and IBAN, buyer and order
  reference, and the document type (invoice or credit note from the type code) are suggestions with the mark `found`
  and the source `einvoice`. As every suggestion they never change a value a person set: the stack takes found
  values only where nothing is filled in.
- A pure XML invoice gets a readable text instead of its markup: the invoice's own values (seller, numbers, dates,
  references, lines, totals), no labels and not the buyer (who is the reader on every invoice). So the search finds it
  and the learning sees words that tell invoices apart, never the XML tags all e-invoices share. The suggestions from
  the e-invoice carry no learned reason: they are not counted as used or corrected learned entries.
- `document.einvoice` shows the invoice as a table (lines, taxes, totals) with its warnings in the reader's language.
"""
import logging
import re

from . import einvoice
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.einvoice")

FIELD = "_einvoice"
# UNTDID 1001 codes EN 16931 allows for a credit note (every other code is an invoice: 380 commercial invoice, 384
# corrected invoice, 389 self-billed invoice, 326 partial invoice, 386 prepayment invoice …)
CREDIT_NOTE_CODES = frozenset({"81", "83", "261", "262", "296", "308", "381", "396", "420", "458", "532"})
# Keys of the suggestions an e-invoice gives (the ones not in a column of the document go to its own fields when taken)
KEYS = ("invoice_number", "doc_date", "due_date", "amount", "currency", "net_amount", "tax_amount", "correspondent", "vat_id", "iban",
        "buyer_reference", "order_reference", "doc_type")
_XML_START = re.compile(rb"^(?:\xef\xbb\xbf)?\s*<")


def kind_of(type_code: str | None) -> str:
    """"credit_note" for a credit note's type code, else "invoice"."""
    return "credit_note" if (type_code or "").strip() in CREDIT_NOTE_CODES else "invoice"


def may_be(data: bytes, filename: str) -> bool:
    """Cheap: could the file be an e-invoice? A PDF with an attached file (the stream of an attachment is never inside an
    object stream, so its /EmbeddedFile type is in the plain bytes), or XML that names an invoice near its start."""
    if data[:1024].find(b"%PDF-") >= 0:
        return b"/EmbeddedFile" in data
    if _XML_START.match(data[:4096]) or filename.lower().endswith(".xml"):
        head = data[:65536]
        return b"CrossIndustryInvoice" in head or b"Invoice" in head or b"CreditNote" in head
    return False


def _summary(r: dict, embedded: bool) -> dict:
    """What a document keeps of its e-invoice (field `_einvoice`): enough for the suggestions and the hints."""
    seller, totals = r.get("seller") or {}, r.get("totals") or {}
    out = {"format": r.get("format"), "embedded": embedded, "profile": r.get("profile"), "type_code": r.get("type_code"),
           "kind": kind_of(r.get("type_code")), "number": r.get("number"), "issue_date": r.get("issue_date"), "due_date": r.get("due_date"),
           "currency": r.get("currency"), "net": totals.get("net"), "tax": totals.get("tax"), "gross": totals.get("gross"),
           "due": totals.get("due"), "seller": seller.get("name"), "seller_vat_id": seller.get("vat_id"), "iban": seller.get("iban"),
           "buyer_reference": r.get("buyer_reference"), "order_reference": r.get("order_reference"), "lines": len(r.get("lines") or []),
           "warnings": einvoice.check_codes(r)}
    if r.get("bad_amounts"):
        out["bad_amounts"] = [b.get("field") for b in r["bad_amounts"]][:20]
    return out


def _amount(v) -> str:
    return f"{v:.2f}" if isinstance(v, (int, float)) else ""


def readable(r: dict) -> str:
    """The text of a pure XML invoice: its own values, one group per line, no labels and not the buyer (see above)."""
    seller = r.get("seller") or {}
    city = " ".join(x for x in (seller.get("zip"), seller.get("city")) if x)
    out = [seller.get("name"), seller.get("street"), city, seller.get("country"), seller.get("vat_id"), seller.get("tax_number"),
           seller.get("email"), seller.get("iban"), seller.get("bic"), r.get("number"), r.get("issue_date"), r.get("due_date"),
           r.get("payment_terms"), r.get("buyer_reference"), r.get("order_reference")]
    for ln in r.get("lines") or []:
        qty = ln.get("qty")
        out.append(" ".join(x for x in (ln.get("pos"), ln.get("text"), ln.get("description"), ln.get("seller_item_id"),
                                        f"{qty:g}" if isinstance(qty, (int, float)) else "", _amount(ln.get("unit_price")),
                                        _amount(ln.get("net"))) if x))
    t = r.get("totals") or {}
    out.append(" ".join(x for x in (_amount(t.get("net")), _amount(t.get("tax")), _amount(t.get("gross")), r.get("currency") or "") if x))
    return "\n".join(str(x) for x in out if x)[:200_000]


def recognise(session, doc: m.Document, data: bytes, filename: str) -> str | None:
    """Called when a file is read (stored, read again, a new version): an e-invoice keeps its data in `_einvoice` (an
    earlier one's goes), a pure XML invoice gets its readable text. Returns a note when an invoice XML could not be read.
    Never stops a file from being stored."""
    fields = {k: v for k, v in (doc.fields or {}).items() if k != FIELD}
    if not may_be(data, filename):
        if FIELD in (doc.fields or {}):
            doc.fields = fields
        return None
    from . import sandbox
    try:
        got = sandbox.einvoice(data, filename)
    except Exception as exc:  # noqa: BLE001  the reader did not answer (limits, sandbox down): the document is stored without
        log.warning("e-invoice %s not read: %s: %s", filename, type(exc).__name__, str(exc)[:200])
        doc.fields = fields
        return f"The e-invoice could not be read ({type(exc).__name__})."
    if "error" in got:
        doc.fields = fields
        code = got["error"].get("code")
        return None if code in ("no_einvoice", "unsupported_format") else f"{got['error'].get('detail') or code}"[:300]
    r = got["result"]
    embedded = data[:1024].find(b"%PDF-") >= 0
    doc.fields = {**fields, FIELD: _summary(r, embedded)}
    if not embedded:
        doc.text, doc.text_source = readable(r) or None, "einvoice"
    return None


def of(doc: m.Document | None) -> dict | None:
    v = (doc.fields or {}).get(FIELD) if doc is not None else None
    return v if isinstance(v, dict) else None


def _fold(x: str) -> str:
    from .suggest import _fold as fold
    return re.sub(r"\s+", " ", fold(x)).strip()


def overlay(out: dict, inv: dict, pool: dict) -> dict:
    """The suggestions with the e-invoice's values over those of the text rules and a language model (structured data
    is exact). `pool`: the space's correspondents and types (an existing correspondent of the seller's name is taken;
    a person's own type for credit notes stands for credit_note)."""
    from .suggest import type_named

    def put(key: str, value, **extra) -> None:
        if value is not None and value != "":
            out[key] = {"value": value, "source": "einvoice", "check": "found", **extra}

    credit = inv.get("kind") == "credit_note"
    gross = inv.get("gross") if inv.get("gross") is not None else inv.get("due")
    sign = (lambda v: abs(v) if isinstance(v, (int, float)) else v) if credit else (lambda v: v)  # a credit note's amount is positive (objects count it negative)
    put("invoice_number", inv.get("number"))
    put("doc_date", inv.get("issue_date"))
    put("due_date", inv.get("due_date"))
    put("amount", sign(gross))
    put("currency", inv.get("currency"))
    put("net_amount", sign(inv.get("net")))
    put("tax_amount", sign(inv.get("tax")))
    put("vat_id", inv.get("seller_vat_id"))
    put("iban", inv.get("iban"))
    put("buyer_reference", inv.get("buyer_reference"))
    put("order_reference", inv.get("order_reference"))
    seller = (inv.get("seller") or "").strip()
    if seller:
        corrs = pool.get("correspondents") or []
        same = next((c["name"] for c in corrs if _fold(c["name"]) == _fold(seller)), None)
        got = out.get("correspondent")
        picked: dict = got if isinstance(got, dict) else {}
        # a correspondent the rules picked from the pool whose name is part of the seller's ("Muster" for "Muster GmbH")
        name = _fold(str(picked.get("value") or ""))
        inside = picked.get("value") if picked.get("source") == "rule" and len(name) >= 3 \
            and re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", _fold(seller)) else None
        put("correspondent", same or inside or seller[:120], existing=bool(same or inside))
    kind = inv.get("kind") or "invoice"
    own = type_named(kind, [(d["code"], d.get("label")) for d in pool.get("doc_types") or []]) if pool.get("doc_types") else None
    put("doc_type", own or kind)
    return out


# --- command ---------------------------------------------------------------------------------------------------------

class EInvoiceIn(s.BaseModel):
    id: str = s.Field(description="Document id")


class EInvoiceOut(s.BaseModel):
    document_id: str
    embedded: bool = s.Field(description="True: the XML is attached to a PDF (ZUGFeRD, Factur-X); false: the file is the XML")
    result: dict = s.Field(description="The invoice as werkbank-einvoice reads it (the shape of file.inspect's einvoice result: format, "
                                       "number, type_code, issue_date, due_date, currency, seller, buyer, buyer_reference, order_reference, "
                                       "lines, tax_groups, totals, source, confidence; bad_amounts when an amount is no number)")
    warnings: list[str] = s.Field(description="Plausibility warnings in the reader's language (Accept-Language)")
    warning_codes: list[str] = s.Field(description="bad_amount | lines_mismatch | sum_mismatch | no_number | no_issue_date | no_seller | "
                                                   "no_currency | no_gross")


@command("document.einvoice", "An electronic invoice kept as a document (XRechnung/UBL/CII XML, or a PDF with the invoice XML attached: "
         "ZUGFeRD, Factur-X) read as a table: seller, buyer, number, dates, references, lines, taxes, totals and plausibility warnings. "
         "Read from the stored file in the sandbox; nothing is booked", input=EInvoiceIn, output=EInvoiceOut, method="GET",
         path="/documents/{id}/einvoice")
def document_einvoice(ctx: Context, p: EInvoiceIn) -> EInvoiceOut:
    from . import documents, filing, inspection, storage
    d = documents._doc(ctx, p.id, write=False)
    f = filing.view_file(d)  # a PDF with a password: its unlocked copy, read as the text was
    data = storage.get(f.storage_key)
    if not may_be(data, f.filename):
        raise CommandError("This document is no e-invoice.", 404, code="not_einvoice")
    got = inspection._einvoice(ctx, data, f.filename)
    if "error" in got:
        err = got["error"]
        if err.get("code") in ("no_einvoice", "unsupported_format"):
            raise CommandError("This document is no e-invoice.", 404, code="not_einvoice")
        raise CommandError(err.get("detail") or "The e-invoice cannot be read.", 422, code=err.get("code") or "unreadable_xml")
    return EInvoiceOut(document_id=d.id, embedded=data[:1024].find(b"%PDF-") >= 0, **got)
