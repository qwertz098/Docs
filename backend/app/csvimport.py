"""CSV statements: every bank exports its own layout. A column mapping says which column is the booking date, value
date, amount (or debit and credit, or an amount with a debit/credit mark), currency, name, IBAN, purpose and
reference, and how dates and amounts are written, the encoding, the delimiter and the header line. It is remembered
per account. Presets describe the conventions of common European exports (column names, date and number format);
a layout they do not resolve is shown to the person with a preview of the first rows, who assigns the columns once.

Runs where statements are parsed (in the sandbox when one is set up); nothing here touches the database.
"""
import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

FIELDS = ("booking_date", "value_date", "amount", "debit", "credit", "sign", "currency", "name", "iban", "purpose", "reference", "account")
DATE_FORMATS = {"DD.MM.YYYY": "%d.%m.%Y", "DD.MM.YY": "%d.%m.%y", "DD/MM/YYYY": "%d/%m/%Y", "DD/MM/YY": "%d/%m/%y",
                "DD-MM-YYYY": "%d-%m-%Y", "YYYY-MM-DD": "%Y-%m-%d", "YYYYMMDD": "%Y%m%d", "MM/DD/YYYY": "%m/%d/%Y",
                "YYYY/MM/DD": "%Y/%m/%d", "DD.MM.YYYY hh:mm": "%d.%m.%Y %H:%M"}
ENCODINGS = ("auto", "utf-8", "cp1252", "latin-1", "utf-16")
DELIMITERS = (";", ",", "\t", "|")
DEBIT_MARKS = ["af", "d", "s", "db", "dbit", "debit", "soll", "lastschrift", "-"]

# Column names per field. A preset lists its own names first; every other preset's names are tried after them.
_DE = {
    "booking_date": ["Buchungstag", "Buchungsdatum", "Buchung", "Datum"],
    "value_date": ["Valutadatum", "Valuta", "Wertstellung", "Wertstellungsdatum", "Wertstellungstag"],
    "amount": ["Betrag", "Betrag (EUR)", "Betrag (€)", "Umsatz", "Umsatz in EUR", "Betrag in EUR"],
    "debit": ["Soll", "Belastung", "Ausgang"],
    "credit": ["Haben", "Gutschrift", "Eingang"],
    "currency": ["Waehrung", "Währung"],
    "name": ["Beguenstigter/Zahlungspflichtiger", "Begünstigter/Zahlungspflichtiger", "Name Zahlungsbeteiligter", "Zahlungsempfänger*in",
             "Zahlungspflichtige*r", "Auftraggeber/Empfänger", "Auftraggeber / Begünstigter", "Empfänger", "Auftraggeber", "Name"],
    "iban": ["Kontonummer/IBAN", "IBAN Zahlungsbeteiligter", "IBAN", "Kontonummer", "Gegenkonto"],
    "purpose": ["Verwendungszweck"],
    "reference": ["Kundenreferenz (End-to-End)", "Kundenreferenz", "End-to-End-Referenz"],
    "account": ["Auftragskonto", "IBAN Auftragskonto"],
}
PRESETS: dict[str, dict] = {
    "de": {"label": "Deutschland (Sparkasse CSV-CAMT, Volks- und Raiffeisenbanken, ING, DKB, comdirect …)", "delimiter": ";", "decimal": ",",
           "date_format": "DD.MM.YYYY", "encoding": "auto", "columns": _DE},
    "at": {"label": "Österreich (George, ELBA, Bank Austria …)", "delimiter": ";", "decimal": ",", "date_format": "DD.MM.YYYY", "encoding": "auto",
           "columns": {"booking_date": ["Buchungsdatum", "Buchungstag", "Datum"], "value_date": ["Valutadatum", "Valuta"],
                       "amount": ["Betrag"], "currency": ["Währung", "Waehrung"],
                       "name": ["Partnername", "Auftraggeber/Empfänger", "Name"], "iban": ["Partner IBAN", "IBAN"],
                       "purpose": ["Verwendungszweck", "Buchungstext", "Buchungsdetails"], "reference": ["Zahlungsreferenz", "Auftraggeberreferenz"]}},
    "ch": {"label": "Schweiz / Suisse (Belastung/Gutschrift, Débit/Crédit)", "delimiter": ";", "decimal": ".", "date_format": "DD.MM.YYYY",
           "encoding": "auto",
           "columns": {"booking_date": ["Buchungsdatum", "Abschlussdatum", "Datum", "Date de comptabilisation", "Date"],
                       "value_date": ["Valuta", "Valutadatum", "Date de valeur"], "amount": ["Betrag", "Montant"],
                       "debit": ["Belastung", "Lastschrift", "Débit"], "credit": ["Gutschrift", "Crédit"], "currency": ["Währung", "Monnaie", "Devise"],
                       "purpose": ["Buchungstext", "Mitteilungen", "Beschreibung", "Texte", "Libellé"]}},
    "fr": {"label": "France (Débit/Crédit ou Montant)", "delimiter": ";", "decimal": ",", "date_format": "DD/MM/YYYY", "encoding": "auto",
           "columns": {"booking_date": ["Date", "Date opération", "Date d'opération", "Date comptable", "Date de comptabilisation"],
                       "value_date": ["Date de valeur", "Date valeur"], "amount": ["Montant", "Montant (EUR)", "Montant(EUROS)"],
                       "debit": ["Débit", "Debit", "Débit euros"], "credit": ["Crédit", "Credit", "Crédit euros"], "currency": ["Devise"],
                       "name": ["Bénéficiaire", "Tiers"], "purpose": ["Libellé", "Libelle", "Libellé opération", "Détail", "Détails"],
                       "reference": ["Référence"]}},
    "nl": {"label": "Nederland (ING, Rabobank, ABN AMRO …)", "delimiter": ",", "decimal": ",", "date_format": "YYYYMMDD", "encoding": "auto",
           "columns": {"booking_date": ["Datum", "Transactiedatum", "Boekdatum"], "value_date": ["Rentedatum"],
                       "amount": ["Bedrag (EUR)", "Bedrag", "Transactiebedrag"], "sign": ["Af Bij", "Af/Bij"], "currency": ["Munt", "Muntsoort"],
                       "name": ["Naam / Omschrijving", "Naam tegenpartij"], "iban": ["Tegenrekening", "Tegenrekening IBAN/BBAN"],
                       "purpose": ["Mededelingen", "Omschrijving-1", "Omschrijving-2", "Omschrijving-3", "Omschrijving"],
                       "account": ["Rekening", "IBAN/BBAN", "Rekeningnummer"]}},
    "it": {"label": "Italia (Addebiti/Accrediti o Importo)", "delimiter": ";", "decimal": ",", "date_format": "DD/MM/YYYY", "encoding": "auto",
           "columns": {"booking_date": ["Data contabile", "Data operazione", "Data"], "value_date": ["Data valuta", "Valuta"],
                       "amount": ["Importo"], "debit": ["Addebiti", "Uscite", "Dare"], "credit": ["Accrediti", "Entrate", "Avere"],
                       "currency": ["Divisa"], "name": ["Beneficiario", "Ordinante"], "purpose": ["Descrizione", "Causale", "Descrizione operazione"]}},
    "es": {"label": "España (Fecha, Concepto, Importe)", "delimiter": ";", "decimal": ",", "date_format": "DD/MM/YYYY", "encoding": "auto",
           "columns": {"booking_date": ["Fecha", "Fecha operación", "Fecha contable", "F. Operación"], "value_date": ["Fecha valor", "F. Valor"],
                       "amount": ["Importe"], "currency": ["Divisa", "Moneda"], "name": ["Beneficiario", "Ordenante"],
                       "purpose": ["Concepto", "Descripción", "Movimiento"]}},
    "generic": {"label": "Generic (Date, Amount, Description – ISO dates, decimal point)", "delimiter": ",", "decimal": ".",
                "date_format": "YYYY-MM-DD", "encoding": "auto",
                "columns": {"booking_date": ["Date", "Booking date", "Transaction date", "Posted date", "Completed Date"],
                            "value_date": ["Value date"], "amount": ["Amount", "Transaction amount"],
                            "debit": ["Debit", "Money out", "Paid out", "Withdrawals"], "credit": ["Credit", "Money in", "Paid in", "Deposits"],
                            "currency": ["Currency"], "name": ["Payee", "Counterparty", "Name", "Beneficiary"],
                            "iban": ["Counterparty IBAN", "IBAN"], "purpose": ["Description", "Purpose", "Details", "Memo"],
                            "reference": ["Reference", "End-to-end reference"], "account": ["Account", "Account IBAN"]}},
}
DATE_FIELDS = ("booking_date", "value_date")


def _fold(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().strip('"').lower())


def decode(data: bytes, encoding: str = "auto") -> tuple[str, str]:
    """The text and the encoding used."""
    if encoding == "auto":
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return data.decode("utf-16"), "utf-16"
        try:
            return data.decode("utf-8-sig"), "utf-8"
        except UnicodeDecodeError:
            try:
                return data.decode("cp1252"), "cp1252"
            except UnicodeDecodeError:
                return data.decode("latin-1"), "latin-1"
    enc = encoding if encoding in ENCODINGS else "utf-8"
    return data.decode("utf-8-sig" if enc == "utf-8" else enc, errors="replace"), enc


def _rows(text: str, delimiter: str) -> list[list[str]]:
    return [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter=delimiter)]


def _sniff_delimiter(text: str) -> str:
    lines = [x for x in text.splitlines()[:40] if x.strip()]
    best, score = ";", -1
    for d in DELIMITERS:
        counts = [len(r) for r in _rows("\n".join(lines), d)]
        if not counts:
            continue
        common = max(set(counts), key=counts.count)
        s = counts.count(common) * (common - 1)
        if common > 1 and s > score:
            best, score = d, s
    return best


def _aliases(preset: str, field: str) -> list[str]:
    own = PRESETS.get(preset, PRESETS["generic"])["columns"].get(field, [])
    rest = [n for k, p in PRESETS.items() if k != preset for n in p["columns"].get(field, [])]
    return [_fold(x) for x in own + rest]


def _resolve(header: list[str], preset: str) -> dict:
    """Columns by name for the fields the header has; every column at most once (purpose may take several)."""
    folded = [_fold(h) for h in header]
    used: set[int] = set()
    cols: dict = {}
    for field in FIELDS:
        hits = []
        for name in _aliases(preset, field):
            for i, h in enumerate(folded):
                if h == name and i not in used and i not in hits:
                    hits.append(i)
            if hits and field != "purpose":
                break
        if hits:
            hits = hits if field == "purpose" else hits[:1]
            used.update(hits)
            cols[field] = [header[i] for i in hits] if field == "purpose" else header[hits[0]]
    return cols


def _find_header(rows: list[list[str]], preset: str) -> int | None:
    dates = set(_aliases(preset, "booking_date"))
    money = set(_aliases(preset, "amount") + _aliases(preset, "debit") + _aliases(preset, "credit"))
    for i, r in enumerate(rows[:40]):
        f = {_fold(c) for c in r}
        if f & dates and f & money:
            return i
    return None


def _column(header: list[str], ref) -> int | None:
    if ref is None or ref == "":
        return None
    ref = str(ref)
    folded = [_fold(h) for h in header]
    if _fold(ref) in folded:
        return folded.index(_fold(ref))
    if re.fullmatch(r"#\d+", ref):
        return int(ref[1:]) - 1
    return None


_GROUPED = {",": re.compile(r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?"), ".": re.compile(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")}


def _digits(text: str) -> str:
    return re.sub(r"[^\d.,]", "", text or "")


def amount(text: str, decimal: str) -> Decimal:
    """An amount written with this decimal sign; the other sign only groups thousands in threes ("1.044,70" with ",",
    "1,044.70" with "."). Anything else is refused, so a wrong decimal sign never stores a wrong amount (third review
    H2: "-55,10" read with "." was -5510.00)."""
    t = (text or "").strip()
    neg = t.startswith(("-", "−")) or t.endswith(("-", "−")) or (t.startswith("(") and t.endswith(")"))
    t = _digits(t)
    if not t or not any(c.isdigit() for c in t):
        raise ValueError(f"“{text}” is not an amount.")
    dec = "," if decimal == "," else "."
    if not _GROUPED[dec].fullmatch(t):
        raise ValueError(f"“{text}” is not an amount with the decimal sign “{dec}”.")
    t = t.replace("." if dec == "," else ",", "").replace(",", ".")
    try:
        v = Decimal(t)
    except InvalidOperation as exc:
        raise ValueError(f"“{text}” is not an amount.") from exc
    return -v if neg else v


def decimal_of(text: str) -> str | None:
    """The decimal sign an amount shows by itself, or None when it can be read both ways ("1.044", "2,500") or has none."""
    t = _digits(text)
    if "," in t and "." in t:
        return "," if t.rfind(",") > t.rfind(".") else "."
    for sep, other in ((",", "."), (".", ",")):
        n = t.count(sep)
        if n > 1:
            return other  # repeated: it groups thousands
        if n == 1:
            whole, frac = t.split(sep)
            if len(frac) != 3 or not whole or len(whole) > 3 or whole.startswith("0"):
                return sep  # 1, 2 or 4+ digits after it, or a whole part that cannot be a thousands group
    return None


def parse_date(text: str, fmt: str) -> date:
    t = (text or "").strip()
    try:
        pattern = DATE_FORMATS[fmt]
        return datetime.strptime(t if " " in pattern else t.split(" ")[0], pattern).date()
    except (KeyError, ValueError) as exc:
        raise ValueError(f"“{text}” is not a date ({fmt}).") from exc


def date_formats_fitting(samples: list[str]) -> list[str]:
    """Every date format that reads all samples."""
    out = []
    for fmt in DATE_FORMATS:
        try:
            for x in samples:
                parse_date(x, fmt)
        except ValueError:
            continue
        out.append(fmt)
    return out if samples else []


def _guess_date(samples: list[str], default: str) -> str:
    fits = date_formats_fitting(samples)
    return default if default in fits or not fits else fits[0]


def _guess_decimal(samples: list[str], default: str) -> str:
    votes = [decimal_of(x) for x in samples]
    comma, point = votes.count(","), votes.count(".")
    if comma > point:
        return ","
    if point > comma:
        return "."
    return default


_AMOUNTISH = re.compile(r"[-+−(]?\s*[\d.,' ]*\d[\d.,' ]*\s*\)?\s*-?\s*(?:[A-Z]{3}|[€$£])?")
_DATEISH = re.compile(r"\d{1,4}[./-]\d{1,2}[./-]\d{1,4}(?: \d{1,2}:\d{2})?|\d{8}")


def _cells(body: list[list[str]], pattern: re.Pattern, need: str = "") -> list[str]:
    return [c for r in body for c in r if c and pattern.fullmatch(c) and (not need or re.search(need, c))]


def issues(mapping: dict, amounts: list[str], dates: list[str]) -> list[str]:
    """What keeps a CSV from being imported safely although every row can be read: amounts whose decimal sign speaks
    against the mapping, amounts that can be read two ways while nothing in the file decides, more than two decimal
    places, dates that fit several formats. A preset (a country's convention) or the person's confirmation
    (`confirmed`: "decimal", "date_format") settles the ambiguous cases, never a contradiction."""
    out: list[str] = []
    dec = "," if mapping.get("decimal") == "," else "."
    confirmed = set(mapping.get("confirmed") or [])
    votes = [(x, decimal_of(x)) for x in amounts]
    against = [x for x, v in votes if v is not None and v != dec]
    if against:
        out.append(f"CSV: amounts like “{against[0]}” use “{decimal_of(against[0])}” as decimal sign; please check the decimal sign.")
    elif not any(v for _, v in votes) and "decimal" not in confirmed and not mapping.get("preset"):
        unclear = [x for x in amounts if re.search(r"[.,]", _digits(x))]
        if unclear:
            out.append(f"CSV: amounts like “{unclear[0]}” can be read two ways; please choose the decimal sign and confirm it.")
    if not out and "decimal" not in confirmed:
        many = [x for x in amounts if re.search(r"[" + re.escape(dec) + r"]\d{3,}$", _digits(x))]
        if many:
            out.append(f"CSV: “{many[0]}” would have more than two decimal places; please check the decimal sign.")
    fits = date_formats_fitting(dates)
    if len(fits) > 1 and "date_format" not in confirmed and not mapping.get("preset"):
        readings = {fmt: [parse_date(x, fmt) for x in dates] for fmt in fits}
        if len({tuple(v) for v in readings.values()}) > 1:
            out.append(f"CSV: dates like “{dates[0]}” fit {' and '.join(fits)}; please choose the date format and confirm it.")
    return out


def suggest(data: bytes, preset: str | None = None) -> dict:
    """A mapping guessed from the file: encoding, delimiter, header line, columns, date and number format. Among the
    presets the one whose column names, date format and decimal sign fit the file best."""
    text, enc = decode(data)
    delimiter = _sniff_delimiter(text)
    rows = _rows(text, delimiter)
    best: tuple | None = None
    key: str | None
    for key in ([preset] if preset in PRESETS else list(PRESETS)):
        p = PRESETS[key]
        h = _find_header(rows, key)
        cols = _resolve(rows[h], key) if h is not None else {}
        own = sum(1 for f, v in cols.items() for n in ([v] if isinstance(v, str) else v)
                  if _fold(n) in {_fold(x) for x in p["columns"].get(f, [])})
        fmt, dec = p["date_format"], p["decimal"]
        if h is not None:
            body = [r for r in rows[h + 1:h + 41] if any(r)]

            def samples(field, header=rows[h], body=body, cols=cols):
                i = _column(header, cols.get(field))
                return [r[i] for r in body if i is not None and i < len(r) and r[i].strip()]
            fmt = _guess_date(samples("booking_date")[:20], p["date_format"])
            dec = _guess_decimal((samples("amount") + samples("debit") + samples("credit"))[:40], p["decimal"])
        fits = (fmt == p["date_format"]) + (dec == p["decimal"])
        cand = (own, len(cols), fits, key, h, cols, fmt, dec)
        if best is None or cand[:3] > best[:3]:
            best = cand
    assert best is not None  # PRESETS is never empty
    _, _, _, key, h, cols, fmt, dec = best
    if not cols:  # nothing known: no preset; decimal sign and date format guessed from the cells that look like them
        key = None
        body = [r for r in rows[1:41] if any(r)]
        fmt = _guess_date(_cells(body, _DATEISH)[:20], PRESETS["generic"]["date_format"])
        dec = _guess_decimal(_cells(body, _AMOUNTISH, r"[.,]")[:40], PRESETS["generic"]["decimal"])
    return {"preset": key, "encoding": enc, "delimiter": delimiter, "header_row": (h + 1) if h is not None else 1,
            "decimal": dec, "date_format": fmt, "columns": cols, "debit_marks": list(DEBIT_MARKS)}


def _table(data: bytes, mapping: dict) -> tuple[list[str], list[list[str]], int]:
    text, _ = decode(data, mapping.get("encoding") or "auto")
    rows = _rows(text, mapping.get("delimiter") or ";")
    h = int(mapping.get("header_row") or 0)
    if h > 0:
        header = rows[h - 1] if h - 1 < len(rows) else []
        return header, rows[h:], h
    width = max((len(r) for r in rows[:50]), default=0)
    return [f"#{i + 1}" for i in range(width)], rows, 0


def _row(r: list[str], idx: dict, mapping: dict) -> dict | None:
    def get(field):
        i = idx.get(field)
        return r[i].strip() if i is not None and i < len(r) and r[i].strip() else None

    raw_amount, raw_debit, raw_credit = get("amount"), get("debit"), get("credit")
    if not (raw_amount or raw_debit or raw_credit):
        return None
    dec = mapping.get("decimal") or ","
    if raw_amount:
        value = amount(raw_amount, dec)
        mark = (get("sign") or "").lower()
        if mark and mark in [m.lower() for m in mapping.get("debit_marks") or DEBIT_MARKS]:
            value = -abs(value)
    else:
        value = (abs(amount(raw_credit, dec)) if raw_credit else Decimal(0)) - (abs(amount(raw_debit, dec)) if raw_debit else Decimal(0))
    raw_date = get("booking_date")
    if not raw_date:
        return None
    fmt = mapping.get("date_format") or "DD.MM.YYYY"
    vd = get("value_date")
    purposes = [r[i].strip() for i in idx.get("purpose_all", []) if i < len(r) and r[i].strip()]
    from .iban import norm
    return {"booking_date": parse_date(raw_date, fmt), "value_date": parse_date(vd, fmt) if vd else None, "amount": value,
            "currency": (get("currency") or "").upper()[:3] or None, "name": get("name"), "iban": norm(get("iban")) or None,
            "purpose": " ".join(purposes) or None, "reference": get("reference"), "account": get("account")}


def _index(header: list[str], mapping: dict) -> dict:
    cols = mapping.get("columns") or {}
    idx: dict[str, int | None | list[int]] = {f: _column(header, cols.get(f)) for f in FIELDS if f != "purpose"}
    purpose = cols.get("purpose") or []
    idx["purpose_all"] = [i for i in (_column(header, x) for x in ([purpose] if isinstance(purpose, str) else purpose)) if i is not None]
    return idx


def complete(mapping: dict, header: list[str]) -> bool:
    idx = _index(header, mapping)
    return idx.get("booking_date") is not None and any(idx.get(f) is not None for f in ("amount", "debit", "credit"))


def parse(data: bytes, mapping: dict) -> tuple[str | None, list[dict]]:
    """(account IBAN if the file names it, bookings). ValueError with the line on the first row that cannot be read."""
    from .iban import issue, norm
    header, body, h = _table(data, mapping)
    if not complete(mapping, header):
        raise ValueError("CSV: the columns for date and amount were not found – please assign the columns.")
    idx = _index(header, mapping)
    acct: str | None = None
    out: list[dict] = []
    amounts: list[str] = []
    dates: list[str] = []
    for n, r in enumerate(body, h + 1):
        if not any(c.strip() for c in r):
            continue
        try:
            row = _row(r, idx, mapping)
        except ValueError as exc:
            if out and _is_footer(r, idx):
                continue  # a summary line after the bookings ("Kontostand", "Saldo")
            raise ValueError(f"CSV line {n}: {exc}") from exc
        if row is None:
            continue
        a = row.pop("account")
        if a and not acct and issue(a) is None:
            acct = norm(a)
        out.append(row)
        amounts += _raw(r, idx, ("amount", "debit", "credit"))
        dates += _raw(r, idx, DATE_FIELDS)
    if not out:
        raise ValueError("CSV: no bookings found.")
    problems = issues(mapping, amounts, dates)
    if problems:
        raise ValueError(problems[0])
    return acct, out


def _raw(r: list[str], idx: dict, fields) -> list[str]:
    return [r[i].strip() for f in fields if (i := idx.get(f)) is not None and i < len(r) and r[i].strip()]


def _is_footer(r: list[str], idx: dict) -> bool:
    i = idx.get("booking_date")
    cell = r[i] if i is not None and i < len(r) else ""
    return not re.search(r"\d{1,4}[./-]\d{1,2}", cell or "")


def preview(data: bytes, mapping: dict | None = None, preset: str | None = None, limit: int = 8) -> dict:
    """What the import page shows: the mapping (given or guessed), the header, the first rows raw and as read."""
    m = dict(mapping) if mapping else suggest(data, preset)
    header, body, _ = _table(data, m)
    idx = _index(header, m)
    ok = complete(m, header)
    parsed: list[dict | None] = []
    errors = 0
    first_error: str | None = None
    filled = [x for x in body if any(c.strip() for c in x)]
    amounts = [c for r in filled for c in _raw(r, idx, ("amount", "debit", "credit"))]
    dates = [c for r in filled for c in _raw(r, idx, DATE_FIELDS)]
    problems = issues(m, amounts, dates) if ok else []
    for r in filled[:limit]:
        try:
            row = _row(r, idx, m) if ok else None
            out = {k: (str(v) if isinstance(v, Decimal | date) else v) for k, v in row.items()} if row else None
            flag = issues(m, _raw(r, idx, ("amount", "debit", "credit")), _raw(r, idx, DATE_FIELDS)) if out is not None and problems else []
            if out is not None and flag:
                out["flag"] = flag[0]  # this row shows the problem the whole file has
            parsed.append(out)
        except ValueError as exc:
            errors += 1
            parsed.append({"error": str(exc)})
    if ok:
        try:
            parse(data, m)
        except ValueError as exc:
            ok, first_error = False, str(exc)
    else:
        first_error = "CSV: the columns for date and amount were not found – please assign the columns."
    guess = {"decimal": _guess_decimal(amounts[:200], m.get("decimal") or "."),
             "date_format": _guess_date(dates[:200], m.get("date_format") or "DD.MM.YYYY")}
    return {"mapping": m, "header": header, "rows": filled[:limit], "parsed": parsed, "complete": ok, "error": first_error,
            "issues": problems, "guess": guess}


def detect(data: bytes) -> dict | None:
    """A mapping that reads every row of the file, or None (then the person assigns the columns)."""
    m = suggest(data)
    header, _, _ = _table(data, m)
    if not complete(m, header):
        return None
    try:
        parse(data, m)
    except ValueError:
        return None
    return m


def clean(mapping: dict) -> dict:
    """A mapping from outside, limited to known keys and values."""
    m = mapping or {}
    cols = {}
    for f, v in (m.get("columns") or {}).items():
        if f not in FIELDS or v in (None, "", []):
            continue
        cols[f] = [str(x)[:120] for x in v][:6] if isinstance(v, list) else str(v)[:120]
    return {"preset": m.get("preset") if m.get("preset") in PRESETS else None,
            "encoding": m.get("encoding") if m.get("encoding") in ENCODINGS else "auto",
            "delimiter": m.get("delimiter") if m.get("delimiter") in DELIMITERS else ";",
            "header_row": max(0, min(int(m.get("header_row") or 0), 100)),
            "decimal": "," if m.get("decimal") == "," else ".",
            "date_format": m.get("date_format") if m.get("date_format") in DATE_FORMATS else "DD.MM.YYYY",
            "columns": cols,
            "debit_marks": [str(x)[:20] for x in (m.get("debit_marks") or DEBIT_MARKS)][:12],
            "confirmed": sorted({x for x in (m.get("confirmed") or []) if x in ("decimal", "date_format")})}


def cell(value):
    """A value for a CSV file people open in a spreadsheet: text that starts like a formula (= + - @, tab, carriage
    return) gets a leading apostrophe so it is never run (CSV/formula injection). Numbers stay numbers."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def presets() -> list[dict]:
    return [{"key": k, "label": p["label"], "delimiter": p["delimiter"], "decimal": p["decimal"], "date_format": p["date_format"]}
            for k, p in PRESETS.items()]
