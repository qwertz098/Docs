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


def code(value: str | None, default: str = "EUR") -> str | None:
    """The ISO 4217 code in capitals, the default when empty, None when unknown."""
    v = (value or "").strip().upper()
    if not v:
        return default
    return v if v in CURRENCIES else None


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
