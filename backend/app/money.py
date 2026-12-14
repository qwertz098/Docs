"""Currencies: the active ISO 4217 codes (plus a few recently replaced ones that old statements still carry). Amounts
are stored with their currency; the web app shows them in the reader's locale. Funds, metals and test codes are left out."""
CURRENCIES = frozenset("""
AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN BZD CAD CDF CHF CLP CNY
COP CRC CUP CVE CZK DJF DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GNF GTQ GYD HKD HNL HRK HTG HUF IDR ILS
INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD MAD MDL MGA MKD MMK MNT MOP MRU
MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR RON RSD RUB RWF SAR SBD SCR SDG SEK
SGD SHP SLE SLL SOS SRD SSP STN SVC SYP SZL THB TJS TMT TND TOP TRY TTD TWD TZS UAH UGX USD UYU UZS VED VES VND VUV WST
XAF XCD XCG XOF XPF YER ZAR ZMW ZWG
""".split())


def code(value: str | None, default: str | None = "EUR") -> str | None:
    """The ISO 4217 code in capitals, the default when empty, None when unknown."""
    v = (value if isinstance(value, str) else "" if value is None else str(value)).strip().upper()  # a number from JSON: no code
    if not v:
        return default
    return v if v in CURRENCIES else None


def required(value: str | None, field: str = "currency") -> str:
    """A currency a caller sets (document.update, object.cost_save): an ISO 4217 code of CURRENCIES, in any case
    ("chf" becomes "CHF"); anything else – a symbol, a name, an unknown or empty code – is refused with 400
    `bad_currency` instead of being stored as written."""
    from .commands import CommandError
    v = code(value, default=None)
    if v is None:
        raise CommandError(f"{field}: an ISO 4217 currency code such as EUR, CHF, USD or GBP, not „{str(value or '')[:20]}“.",
                           400, code="bad_currency")
    return v


# How currencies are written in letters and by language models, beyond their code: symbols and names.
_WRITTEN = {"€": "EUR", "EURO": "EUR", "EUROS": "EUR", "$": "USD", "US$": "USD", "USD$": "USD", "DOLLAR": "USD", "£": "GBP",
            "GBP£": "GBP", "PFUND": "GBP", "POUND": "GBP", "FR.": "CHF", "FR": "CHF", "SFR.": "CHF", "SFR": "CHF", "FRANKEN": "CHF",
            "CHF.": "CHF"}


def of_text(value) -> str | None:
    """A currency as a suggestion may carry it ("€", "Fr.", "eur", "Euro") as an ISO 4217 code, or None."""
    v = str(value or "").strip().upper()
    return v if v in CURRENCIES else _WRITTEN.get(v)


# Amounts are stored as Numeric(14, 2): below a trillion, two decimals. NaN, Infinity and larger numbers are no amounts.
MAX_AMOUNT = 10 ** 12


def amount(value, field: str = "amount"):
    """The amount as a Decimal with two decimals; CommandError (400, bad_amount) for NaN, Infinity, text that is no
    number and amounts beyond what the database column holds (fifth review, 6)."""
    from decimal import Decimal, InvalidOperation
    from .commands import CommandError
    try:
        v = Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise CommandError(f"{field}: not an amount.", 400, code="bad_amount") from exc
    if not v.is_finite() or abs(v) >= MAX_AMOUNT:
        raise CommandError(f"{field}: an amount must be a number below {MAX_AMOUNT:,}.", 400, code="bad_amount")
    return v.quantize(Decimal("0.01"))


def amount_or_none(value):
    """As `amount`, but None for what is no amount (values read from a letter, a workflow step, a QR code)."""
    from .commands import CommandError
    if value is None or value == "":
        return None
    try:
        return amount(value)
    except CommandError:
        return None
