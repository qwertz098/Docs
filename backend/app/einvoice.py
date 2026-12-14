"""Electronic invoices: XRechnung and EN 16931 as UBL (Invoice, CreditNote) or UN/CEFACT CII, also attached to a PDF/A-3
(ZUGFeRD, Factur-X). Read for `file.inspect` (op `einvoice`, ERP link of 2026-12-13) and for stored documents (their
recognised fields and the view `document.einvoice`).

This module is an adapter around the shared library werkbank-einvoice (Apache-2.0, also used by MiniERP; owner
2026-12-13: „Ja, sehe ich auch so. Eine kleine gemeinsame Bibliothek.“). It keeps Docs' own API:
`read(data, filename, lang)` → `{result, warnings, warning_codes}`, `read_result` → the library's dict, `check(result,
lang)` → (texts in the reader's language, codes), and EInvoiceError with `code` and `detail` (no_einvoice |
unsupported_format | unreadable_xml; 422 in file.inspect). The library parses safely on its own (no DTD, no entities,
no network, size limits, pypdf limits against decompression bombs); here it still runs in the sandbox or in the reader
child with its limits, like every reader (op `einvoice` of sandbox_server).

Amounts, quantities and rates are read as xs:decimal only; one that is no decimal number is missing, named in
`bad_amounts` ({field, raw}), the confidence drops to 0.5 and the warning `bad_amount` comes first (fable review 6b, 7;
in the library since 0.1.1).
"""
import werkbank_einvoice as lib

LANGS: tuple[str, ...] = lib.LANGUAGES
WARNING_CODES: tuple[str, ...] = lib.WARNING_CODES


class EInvoiceError(ValueError):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code, self.detail = code, detail


def read_result(data: bytes, filename: str = "") -> dict:
    """The invoice of an XML file or a PDF with the invoice XML attached (the library's dict: numbers as floats, dates
    ISO 8601, `source` "xml"). EInvoiceError when there is none or it cannot be read."""
    try:
        return lib.read(data, filename or None)
    except lib.EInvoiceError as exc:
        raise EInvoiceError(exc.code, exc.message) from exc


def check_codes(result: dict) -> list[str]:
    """Plausibility of a read invoice, as codes (the ERP decides what to do with them)."""
    return [w.code for w in lib.check(result)]


def check(result: dict, lang: str = "en") -> tuple[list[str], list[str]]:
    """(warnings in the reader's language, their codes)."""
    warnings = lib.check(result)
    return [w.text(lang) for w in warnings], [w.code for w in warnings]


def read(data: bytes, filename: str = "", lang: str = "en") -> dict:
    """{result, warnings, warning_codes} of an XML file or a PDF with the XML attached; EInvoiceError (no_einvoice |
    unsupported_format | unreadable_xml) when there is none or it cannot be read."""
    result = read_result(data, filename)
    warnings, codes = check(result, lang)
    return {"result": result, "warnings": warnings, "warning_codes": codes}


def lang_of(accept_language: str | None) -> str:
    """The first of the app's seven languages in an Accept-Language header, else English."""
    for part in (accept_language or "").split(","):
        tag = part.split(";")[0].strip().lower().split("-")[0]
        if tag in LANGS:
            return tag
    return "en"
