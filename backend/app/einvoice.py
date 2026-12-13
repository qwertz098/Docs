"""Electronic invoices: XRechnung and EN 16931 as UBL (Invoice, CreditNote) or UN/CEFACT CII, also embedded in a PDF/A-3
(ZUGFeRD, Factur-X). Read for `file.inspect` (op `einvoice`, ERP link of 2026-12-13): nothing is stored.

This module is an adapter: `read(data, filename, lang)` → `{result, warnings, warning_codes}` or EInvoiceError. The
owner decided (2026-12-13) that the reader becomes a small shared public library (Apache-2.0) for Docs and MiniERP;
until it exists, the reader below is the adapter's implementation, and tests/test_einvoice.py is the contract the
library has to pass when it is dropped in here.

The output has the shape of MiniERP's einvoice reader (agreed with the MiniERP session, examples of 2026-12-13; written
here on its own, no code taken over): `{result, warnings}` – numbers as floats, dates ISO 8601 – plus
`warning_codes`, a stable machine code per warning (the texts come in the reader's language, `check`).

XML is read with the same rule as bank files: no DTD, no entities (safexml.py: refused by the parser, in any encoding).
Errors are EInvoiceError with a code: no_einvoice | unsupported_format | unreadable_xml (422 in file.inspect).

Amounts, quantities and rates are decimal numbers as XML Schema writes them ("-12.50", "+3", ".5"); anything else ("nan",
"inf", "1e400", "1_00", full-width digits, "1,190.00") is no number: the value is missing, the result names the element in
`bad_amounts`, its confidence drops to 0.5 and the warning `bad_amount` says so (fable review 6b, 7).
"""
import io
import math
import re
import xml.etree.ElementTree as ET
from contextvars import ContextVar

from . import safexml

MAX_XML = 20 * 1024 * 1024
# Names of the invoice XML in a PDF (Factur-X / ZUGFeRD 2.x, ZUGFeRD 1.0, XRechnung in a PDF)
PDF_NAMES = ("factur-x.xml", "zugferd-invoice.xml", "zugferd_invoice.xml", "xrechnung.xml", "order-x.xml")


class EInvoiceError(ValueError):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code, self.detail = code, detail


# --- XML helpers -----------------------------------------------------------------------------------------------------

def _local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _kids(el, name: str) -> list:
    return [c for c in el if _local(c.tag) == name] if el is not None else []


def _find(el, *path):
    for p in path:
        if el is None:
            return None
        el = next((c for c in el if _local(c.tag) == p), None)
    return el


def _text(el, *path) -> str | None:
    x = _find(el, *path)
    t = (x.text or "").strip() if x is not None else ""
    return t or None


_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_bad: ContextVar[list[str] | None] = ContextVar("einvoice_bad_amounts", default=None)


def _num(el, *path) -> float | None:
    t = _text(el, *path)
    if t is None:
        return None
    t = t.replace(" ", "")
    v = float(t) if len(t) <= 40 and _DECIMAL.fullmatch(t) else math.nan
    if not math.isfinite(v):  # no decimal number, or one no float holds: missing, and said so
        if (bad := _bad.get()) is not None and len(bad) < 20:
            bad.append(path[-1] if path else _local(getattr(el, "tag", "")))
        return None
    return v


def _iso(t: str | None, fmt: str | None = None) -> str | None:
    """A date as ISO 8601: UBL has it already; CII uses format 102 (YYYYMMDD), sometimes 610 (YYYYMM) or 616 (YYYYWW)."""
    if not t:
        return None
    t = t.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t[:10]):
        return t[:10]
    if re.fullmatch(r"\d{8}", t) and fmt in (None, "102"):
        return f"{t[:4]}-{t[4:6]}-{t[6:8]}"
    if re.fullmatch(r"\d{6}", t) and fmt == "610":
        return f"{t[:4]}-{t[4:6]}-01"
    return t


def parse_xml(data: bytes, embedded: bool = False):
    where = "embedded XML" if embedded else "XML"
    if len(data) > MAX_XML:
        raise EInvoiceError("unreadable_xml", f"The {where} cannot be read: larger than {MAX_XML // (1024 * 1024)} MB.")
    try:
        return safexml.parse(data)  # no DTD, no entities, in any encoding (as bankfiles._xml)
    except safexml.Refused as exc:
        raise EInvoiceError("unreadable_xml", f"The {where} cannot be read: a DTD or entity declaration is not allowed.") from exc
    except ET.ParseError as exc:
        raise EInvoiceError("unreadable_xml", f"The {where} cannot be read: {exc}") from exc


# --- UBL -------------------------------------------------------------------------------------------------------------

def _ubl_party(party, seller: bool) -> dict:
    out = {"name": _text(party, "PartyLegalEntity", "RegistrationName") or _text(party, "PartyName", "Name"),
           "vat_id": None, "tax_number": None,
           "street": _text(party, "PostalAddress", "StreetName"), "zip": _text(party, "PostalAddress", "PostalZone"),
           "city": _text(party, "PostalAddress", "CityName"), "country": _text(party, "PostalAddress", "Country", "IdentificationCode"),
           "email": _text(party, "Contact", "ElectronicMail")}
    for pts in _kids(party, "PartyTaxScheme"):
        scheme = (_text(pts, "TaxScheme", "ID") or "").upper()
        if scheme == "VAT" and not out["vat_id"]:
            out["vat_id"] = _text(pts, "CompanyID")
        elif scheme != "VAT" and not out["tax_number"]:
            out["tax_number"] = _text(pts, "CompanyID")
    if seller:
        out["iban"], out["bic"] = None, None
    return out


def _ubl(root) -> dict:
    credit = _local(root.tag) == "CreditNote"
    seller = _ubl_party(_find(root, "AccountingSupplierParty", "Party"), True)
    means = _kids(root, "PaymentMeans")
    for pm in means:
        acct = _find(pm, "PayeeFinancialAccount")
        if acct is not None:
            seller["iban"] = seller["iban"] or (_text(acct, "ID") or "").replace(" ", "") or None
            seller["bic"] = seller["bic"] or _text(acct, "FinancialInstitutionBranch", "ID")
    lines = []
    for ln in _kids(root, "CreditNoteLine" if credit else "InvoiceLine"):
        qty_el = _find(ln, "CreditedQuantity" if credit else "InvoicedQuantity")
        item = _find(ln, "Item")
        lines.append({"pos": _text(ln, "ID"), "text": _text(item, "Name"), "description": _text(item, "Description"),
                      "seller_item_id": _text(item, "SellersItemIdentification", "ID"),
                      "qty": _num(ln, "CreditedQuantity" if credit else "InvoicedQuantity"),
                      "unit": qty_el.get("unitCode") if qty_el is not None else None,
                      "unit_price": _num(ln, "Price", "PriceAmount"), "net": _num(ln, "LineExtensionAmount"),
                      "tax_rate": _num(item, "ClassifiedTaxCategory", "Percent"), "tax_category": _text(item, "ClassifiedTaxCategory", "ID")})
    currency = _text(root, "DocumentCurrencyCode")
    groups, tax = [], None
    for tt in _kids(root, "TaxTotal"):
        amt = _find(tt, "TaxAmount")
        if amt is not None and (amt.get("currencyID") in (None, currency)) and tax is None:
            tax = _num(tt, "TaxAmount")
        for sub in _kids(tt, "TaxSubtotal"):
            groups.append({"rate": _num(sub, "TaxCategory", "Percent"), "basis": _num(sub, "TaxableAmount"), "tax": _num(sub, "TaxAmount"),
                           "category": _text(sub, "TaxCategory", "ID")})
    mt = _find(root, "LegalMonetaryTotal")
    due = _text(root, "DueDate") or next((_text(pm, "PaymentDueDate") for pm in means if _text(pm, "PaymentDueDate")), None)
    return {"format": "ubl", "profile": _text(root, "CustomizationID"), "number": _text(root, "ID"),
            "type_code": _text(root, "CreditNoteTypeCode" if credit else "InvoiceTypeCode") or ("381" if credit else None),
            "issue_date": _iso(_text(root, "IssueDate")), "due_date": _iso(due),
            "payment_terms": _text(root, "PaymentTerms", "Note"), "currency": currency, "seller": seller,
            "buyer": _ubl_party(_find(root, "AccountingCustomerParty", "Party"), False),
            "buyer_reference": _text(root, "BuyerReference"), "order_reference": _text(root, "OrderReference", "ID"),
            "lines": lines, "tax_groups": groups,
            "totals": {"net": _num(mt, "TaxExclusiveAmount") if _num(mt, "TaxExclusiveAmount") is not None else _num(mt, "LineExtensionAmount"),
                       "tax": tax, "gross": _num(mt, "TaxInclusiveAmount"), "due": _num(mt, "PayableAmount")}}


# --- CII -------------------------------------------------------------------------------------------------------------

def _cii_date(el, *path) -> str | None:
    x = _find(el, *path)
    if x is None:
        return None
    s = _find(x, "DateTimeString")
    if s is None or not (s.text or "").strip():
        return _iso((x.text or "").strip() or None)
    return _iso(s.text, s.get("format"))


def _cii_party(party, seller: bool) -> dict:
    out = {"name": _text(party, "Name"), "vat_id": None, "tax_number": None,
           "street": _text(party, "PostalTradeAddress", "LineOne"), "zip": _text(party, "PostalTradeAddress", "PostcodeCode"),
           "city": _text(party, "PostalTradeAddress", "CityName"), "country": _text(party, "PostalTradeAddress", "CountryID"),
           "email": _text(party, "URIUniversalCommunication", "URIID") or _text(party, "DefinedTradeContact", "EmailURIUniversalCommunication", "URIID")}
    for reg in _kids(party, "SpecifiedTaxRegistration"):
        rid = _find(reg, "ID")
        if rid is None or not (rid.text or "").strip():
            continue
        if rid.get("schemeID") == "VA" and not out["vat_id"]:
            out["vat_id"] = rid.text.strip()
        elif rid.get("schemeID") == "FC" and not out["tax_number"]:
            out["tax_number"] = rid.text.strip()
    if seller:
        out["iban"], out["bic"] = None, None
    return out


def _cii(root) -> dict:
    doc = _find(root, "ExchangedDocument")
    trade = _find(root, "SupplyChainTradeTransaction")
    agree = _find(trade, "ApplicableHeaderTradeAgreement")
    settle = _find(trade, "ApplicableHeaderTradeSettlement")
    seller = _cii_party(_find(agree, "SellerTradeParty"), True)
    for pm in _kids(settle, "SpecifiedTradeSettlementPaymentMeans"):
        seller["iban"] = seller["iban"] or (_text(pm, "PayeePartyCreditorFinancialAccount", "IBANID") or "").replace(" ", "") or None
        seller["bic"] = seller["bic"] or _text(pm, "PayeeSpecifiedCreditorFinancialInstitution", "BICID")
    currency = _text(settle, "InvoiceCurrencyCode")
    lines = []
    for li in _kids(trade, "IncludedSupplyChainTradeLineItem"):
        prod = _find(li, "SpecifiedTradeProduct")
        qty_el = _find(li, "SpecifiedLineTradeDelivery", "BilledQuantity")
        lset = _find(li, "SpecifiedLineTradeSettlement")
        lines.append({"pos": _text(li, "AssociatedDocumentLineDocument", "LineID"), "text": _text(prod, "Name"),
                      "description": _text(prod, "Description"), "seller_item_id": _text(prod, "SellerAssignedID"),
                      "qty": _num(li, "SpecifiedLineTradeDelivery", "BilledQuantity"),
                      "unit": qty_el.get("unitCode") if qty_el is not None else None,
                      "unit_price": _num(li, "SpecifiedLineTradeAgreement", "NetPriceProductTradePrice", "ChargeAmount"),
                      "net": _num(lset, "SpecifiedTradeSettlementLineMonetarySummation", "LineTotalAmount"),
                      "tax_rate": _num(lset, "ApplicableTradeTax", "RateApplicablePercent"),
                      "tax_category": _text(lset, "ApplicableTradeTax", "CategoryCode")})
    groups = [{"rate": _num(t, "RateApplicablePercent"), "basis": _num(t, "BasisAmount"), "tax": _num(t, "CalculatedAmount"),
               "category": _text(t, "CategoryCode")} for t in _kids(settle, "ApplicableTradeTax")]
    sums = _find(settle, "SpecifiedTradeSettlementHeaderMonetarySummation")
    tax = None
    for el in _kids(sums, "TaxTotalAmount"):  # one per currency; the invoice currency counts
        if el.get("currencyID") in (None, currency) and (el.text or "").strip():
            try:
                tax = float(el.text.strip())
            except ValueError:
                tax = None
            break
    terms = _find(settle, "SpecifiedTradePaymentTerms")
    return {"format": "cii", "profile": _text(root, "ExchangedDocumentContext", "GuidelineSpecifiedDocumentContextParameter", "ID"),
            "number": _text(doc, "ID"), "type_code": _text(doc, "TypeCode"), "issue_date": _cii_date(doc, "IssueDateTime"),
            "due_date": _cii_date(terms, "DueDateDateTime"), "payment_terms": _text(terms, "Description"), "currency": currency,
            "seller": seller, "buyer": _cii_party(_find(agree, "BuyerTradeParty"), False),
            "buyer_reference": _text(agree, "BuyerReference"), "order_reference": _text(agree, "BuyerOrderReferencedDocument", "IssuerAssignedID"),
            "lines": lines, "tax_groups": groups,
            "totals": {"net": _num(sums, "TaxBasisTotalAmount") if _num(sums, "TaxBasisTotalAmount") is not None else _num(sums, "LineTotalAmount"),
                       "tax": tax, "gross": _num(sums, "GrandTotalAmount"), "due": _num(sums, "DuePayableAmount")}}


# --- reading ---------------------------------------------------------------------------------------------------------

def read_xml(data: bytes, embedded: bool = False) -> dict:
    root = parse_xml(data, embedded)
    name = _local(root.tag)
    bad: list[str] = []
    token = _bad.set(bad)
    try:
        if name in ("Invoice", "CreditNote"):
            out = _ubl(root)
        elif name == "CrossIndustryInvoice":
            out = _cii(root)
        else:
            raise EInvoiceError("unsupported_format", f"The XML format \"{name[:60]}\" is not supported (expected: CII or UBL).")
    finally:
        _bad.reset(token)
    out["source"] = "pdf" if embedded else "xml"
    out["confidence"] = 0.5 if bad else 1.0
    if bad:
        out["bad_amounts"] = sorted(set(bad))
    return out


def embedded_xml(data: bytes) -> bytes | None:
    """The invoice XML a PDF carries as an attachment (ZUGFeRD, Factur-X, XRechnung in a PDF), or None."""
    from pypdf import PdfReader
    try:
        files = PdfReader(io.BytesIO(data)).attachments
    except Exception:  # noqa: BLE001  an unreadable PDF has no invoice we can read
        return None
    by_name = {str(k).lower(): v for k, v in files.items()}
    for name in (*PDF_NAMES, *sorted(n for n in by_name if n.endswith(".xml"))):
        if name in by_name and by_name[name]:
            return by_name[name][0]
    return None


def read(data: bytes, filename: str = "", lang: str = "en") -> dict:
    """The adapter: {result, warnings, warning_codes} of an XML file or a PDF with the XML embedded; EInvoiceError
    (no_einvoice | unsupported_format | unreadable_xml) when there is none or it cannot be read."""
    result = read_result(data, filename)
    warnings, codes = check(result, lang)
    return {"result": result, "warnings": warnings, "warning_codes": codes}


def read_result(data: bytes, filename: str = "") -> dict:
    """The invoice of an XML file or a PDF with the XML embedded. EInvoiceError when there is none or it cannot be read."""
    head = data[:1024].lstrip()
    if data[:5] == b"%PDF-":
        xml = embedded_xml(data)
        if xml is None:
            raise EInvoiceError("no_einvoice", "The file contains no electronic invoice (embedded XML).")
        return read_xml(xml, embedded=True)
    if head.startswith(b"<") or head.startswith(b"\xef\xbb\xbf<") or filename.lower().endswith(".xml"):
        return read_xml(data)
    raise EInvoiceError("no_einvoice", "The file contains no electronic invoice (an XML file or a PDF with embedded XML).")


# --- check -----------------------------------------------------------------------------------------------------------

LANGS = ("en", "de", "fr", "es", "it", "zh", "ja")
WARNINGS = {
    "sum_mismatch": ("Net plus tax does not give the gross amount.", "Netto plus Steuer ergibt nicht den Bruttobetrag.",
                     "Le montant HT plus la TVA ne donne pas le montant TTC.", "El neto más el impuesto no da el importe bruto.",
                     "L'imponibile più l'imposta non dà l'importo lordo.", "净额加税额不等于总额。", "税抜金額と税額の合計が税込金額と一致しません。"),
    "lines_mismatch": ("The lines do not add up to the net amount.", "Die Positionen ergeben nicht den Nettobetrag.",
                       "Les lignes ne donnent pas le montant HT.", "Las líneas no suman el importe neto.",
                       "Le righe non danno l'importo netto.", "各行合计不等于净额。", "明細の合計が税抜金額と一致しません。"),
    "no_number": ("The invoice number is missing.", "Die Rechnungsnummer fehlt.", "Le numéro de facture manque.",
                  "Falta el número de factura.", "Manca il numero della fattura.", "缺少发票号码。", "請求書番号がありません。"),
    "no_issue_date": ("The invoice date is missing.", "Das Rechnungsdatum fehlt.", "La date de facture manque.",
                      "Falta la fecha de la factura.", "Manca la data della fattura.", "缺少发票日期。", "請求日がありません。"),
    "no_seller": ("The seller's name is missing.", "Der Name des Verkäufers fehlt.", "Le nom du vendeur manque.",
                  "Falta el nombre del vendedor.", "Manca il nome del venditore.", "缺少卖方名称。", "販売者名がありません。"),
    "no_currency": ("The currency is missing.", "Die Währung fehlt.", "La devise manque.", "Falta la moneda.", "Manca la valuta.",
                    "缺少币种。", "通貨がありません。"),
    "no_gross": ("The gross amount is missing.", "Der Bruttobetrag fehlt.", "Le montant TTC manque.", "Falta el importe bruto.",
                 "Manca l'importo lordo.", "缺少总额。", "税込金額がありません。"),
    "bad_amount": ("An amount is not a number and was left out.", "Ein Betrag ist keine Zahl und wurde weggelassen.",
                   "Un montant n'est pas un nombre et a été ignoré.", "Un importe no es un número y se ha omitido.",
                   "Un importo non è un numero ed è stato tralasciato.", "某个金额不是数字，已忽略。", "数値でない金額があり、省略しました。"),
}


def lang_of(accept_language: str | None) -> str:
    """The first of the app's seven languages in an Accept-Language header, else English."""
    for part in (accept_language or "").split(","):
        tag = part.split(";")[0].strip().lower().split("-")[0]
        if tag in LANGS:
            return tag
    return "en"


def check_codes(result: dict) -> list[str]:
    """Plausibility of a read invoice, as codes (the ERP decides what to do with them)."""
    codes = []
    if result.get("bad_amounts"):
        codes.append("bad_amount")
    if not result.get("number"):
        codes.append("no_number")
    if not result.get("issue_date"):
        codes.append("no_issue_date")
    if not (result.get("seller") or {}).get("name"):
        codes.append("no_seller")
    if not result.get("currency"):
        codes.append("no_currency")
    t = result.get("totals") or {}
    net, tax, gross = t.get("net"), t.get("tax"), t.get("gross")
    if gross is None:
        codes.append("no_gross")
    elif net is not None and tax is not None and abs(net + tax - gross) > 0.01:
        codes.append("sum_mismatch")
    nets = [ln.get("net") for ln in result.get("lines") or []]
    if net is not None and nets and all(n is not None for n in nets) and abs(sum(nets) - net) > 0.01:
        codes.append("lines_mismatch")
    return codes


def check(result: dict, lang: str = "en") -> tuple[list[str], list[str]]:
    """(warnings in the reader's language, their codes)."""
    codes = check_codes(result)
    i = LANGS.index(lang) if lang in LANGS else 0
    return [WARNINGS[c][i] for c in codes], codes
