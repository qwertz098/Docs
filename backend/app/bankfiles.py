"""Bank exchange files kept as documents (Kristian 2026-12-12: „Man kann ja die Austauschdateien von und für die Bank
im Docs lassen.“). Statements (camt.053/052, MT940, CSV of a recognised layout, bankcsv.py) and payment files
(pain.001) are recognised when they are stored or read again: their document type is set ("statement",
"payment_file") and the fields `bank_format`, `account_iban`, `period_from`/`period_to` (statements) or
`execution_date` (payment files), `total`, `currency` and `entries` are kept with the document, so they can be
searched, tagged and read through the API like any other value. The viewer shows the entries as a table (date,
amount, counterparty, purpose), read again from the stored file (`document.bank_file`).

Docs books nothing and matches nothing: accounts, bookings and payments belong to the ERP (decision of 2026-12-12).
The files are read where every file from outside is read: in the sandbox when one is set up (sandbox.bank_file).
"""
import csv
import logging
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import bankcsv, i18n, safexml
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.bankfiles")
DOC_TYPE = {"statement": "statement", "payment": "payment_file"}
FIELDS = ("bank_format", "account_iban", "period_from", "period_to", "execution_date", "total", "total_others", "currency",
          "entries", "closing_balance", "closing_date")
MAX_ROWS = 5000
MAX_AMOUNT = Decimal("1e12")  # beyond what any account books (and what Numeric(14, 2) holds): not an amount


# --- reading ----------------------------------------------------------------------------------------------------

def amount_of(text: str) -> Decimal:
    """An amount as written in a camt or pain file (`<Amt>12.50</Amt>`): a finite number below MAX_AMOUNT, else
    ValueError ("NaN", "Infinity", "1E+999999" are not amounts)."""
    try:
        v = Decimal((text or "").strip())
    except InvalidOperation as exc:
        raise ValueError(f"no amount: {text}") from exc
    return checked(v, text)


def checked(v: Decimal, text: str = "") -> Decimal:
    if not v.is_finite() or abs(v) >= MAX_AMOUNT:
        raise ValueError(f"no amount: {text or v}")
    return v


def _dec(text: str) -> Decimal:
    t = text.strip().replace(" ", "").replace("€", "").replace("EUR", "")
    neg = t.startswith("-") or t.endswith("-")
    t = t.strip("+-")
    if "," in t and (t.rfind(",") > t.rfind(".")):
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        v = Decimal(t)
    except InvalidOperation as exc:
        raise ValueError(f"no amount: {text}") from exc
    return checked(-v if neg else v, text)


def _date(text: str) -> date | None:
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d.%m.%y", "%Y%m%d", "%y%m%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text[:10] if "-" in text[:10] else text, fmt).date()
        except ValueError:
            continue
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el, *path):
    for p in path:
        if el is None:
            return None
        el = next((c for c in el if _local(c.tag) == p), None)
    return el


def _text(el, *path) -> str | None:
    x = _find(el, *path)
    return x.text.strip() if x is not None and x.text else None


def _xml(data: bytes):
    """No DTD, no entities, in any encoding (safexml.py; a UTF-16 file passed the byte check before, fable review 6b, 8)."""
    try:
        return safexml.parse(data)
    except safexml.Refused as exc:
        raise ValueError(i18n.bank("st_doctype", "en")) from exc


def parse_camt(data: bytes) -> tuple[str | None, list[dict], tuple[date | None, date | None]]:
    """(account IBAN, entries, (from, to) of the statement period)."""
    root = _xml(data)
    out, acct = [], None
    start = end = None
    for st in (e for e in root.iter() if _local(e.tag) in ("Stmt", "Rpt")):
        acct = acct or _text(st, "Acct", "Id", "IBAN")
        f, t = _date(_text(st, "FrToDt", "FrDtTm") or ""), _date(_text(st, "FrToDt", "ToDtTm") or "")
        start = min(x for x in (start, f) if x) if f else start
        end = max(x for x in (end, t) if x) if t else end
        for ntry in (e for e in st if _local(e.tag) == "Ntry"):
            amt_el = _find(ntry, "Amt")
            if amt_el is None or not amt_el.text:
                continue
            amount = amount_of(amt_el.text)
            if _text(ntry, "CdtDbtInd") == "DBIT":
                amount = -amount
            if _text(ntry, "RvslInd") == "true":
                amount = -amount
            tx = _find(ntry, "NtryDtls", "TxDtls")
            party = "Cdtr" if amount < 0 else "Dbtr"
            name = _text(tx, "RltdPties", party, "Nm") or _text(tx, "RltdPties", party, "Pty", "Nm")
            iban = _text(tx, "RltdPties", party + "Acct", "Id", "IBAN")
            purpose = " ".join(e.text.strip() for e in (tx.iter() if tx is not None else []) if _local(e.tag) == "Ustrd" and e.text)
            out.append({"booking_date": _date(_text(ntry, "BookgDt", "Dt") or _text(ntry, "BookgDt", "DtTm") or ""),
                        "value_date": _date(_text(ntry, "ValDt", "Dt") or ""), "amount": amount,
                        "currency": amt_el.get("Ccy", "EUR"), "name": name, "iban": iban,
                        "purpose": purpose or _text(ntry, "AddtlNtryInf"),
                        "reference": _text(tx, "Refs", "EndToEndId") or _text(ntry, "AcctSvcrRef")})
    return acct, out, (start, end)


def parse_mt940(data: bytes) -> tuple[str | None, list[dict]]:
    text = data.decode("latin-1").replace("\r\n", "\n")
    acct = None
    if (mm := re.search(r":25:([^\n]+)", text)):
        raw = mm.group(1).strip()
        acct = raw if re.match(r"[A-Z]{2}\d{2}", raw) else None
    cur = re.search(r":60[FM]:[CD]\d{6}([A-Z]{3})", text)
    currency = cur.group(1) if cur else "EUR"
    out = []
    for block in re.split(r"\n(?=:61:)", text)[1:]:
        line = re.match(r":61:(\d{6})(\d{4})?(R?[CD])[A-Z]?([\d,]+)", block)
        if not line:
            continue
        booked = datetime.strptime(line.group(1), "%y%m%d").date()
        amount = _dec(line.group(4))
        if line.group(3) in ("D", "RC"):
            amount = -amount
        info = re.search(r":86:(.*?)(?=\n:6[0-9]|\n:62|\Z)", block, re.S)
        raw = (info.group(1) if info else "").replace("\n", "")
        fields = dict(re.findall(r"\?(\d{2})([^?]*)", raw))
        purpose = "".join(fields.get(f"{i}", "") for i in range(20, 30)) + "".join(fields.get(f"{i}", "") for i in range(60, 64))
        out.append({"booking_date": booked, "value_date": booked, "amount": amount, "currency": currency,
                    "name": ((fields.get("32", "") + fields.get("33", "")).strip() or None), "iban": (fields.get("31") or None),
                    "purpose": purpose.strip() or raw[:300] or None, "reference": None})
    return acct, out


def closing_balance(data: bytes, fmt: str) -> tuple[date, Decimal] | None:
    """The last closing balance of a statement file (CAMT: CLBD, MT940: :62F:/:62M:), or None (CSV has none)."""
    try:
        if fmt == "camt":
            root = _xml(data)
            best = None
            for bal in (e for e in root.iter() if _local(e.tag) == "Bal"):
                if (_text(bal, "Tp", "CdOrPrtry", "Cd") or "") not in ("CLBD", "CLAV"):
                    continue
                amt_text = _text(bal, "Amt")
                if not amt_text:
                    continue
                amt = amount_of(amt_text)
                if _text(bal, "CdtDbtInd") == "DBIT":
                    amt = -amt
                when = _date(_text(bal, "Dt", "Dt") or _text(bal, "Dt", "DtTm") or "")
                if when and (best is None or when >= best[0]):
                    best = (when, amt)
            return best
        if fmt == "mt940":
            hits = re.findall(r":62[FM]:([CD])(\d{6})[A-Z]{3}([\d,]+)", data.decode("latin-1"))
            if hits:
                sign, d6, amt = hits[-1]
                v = _dec(amt)
                return datetime.strptime(d6, "%y%m%d").date(), (-v if sign == "D" else v)
    except (ET.ParseError, InvalidOperation, ValueError, TypeError):
        return None
    return None


def parse_pain001(data: bytes) -> dict:
    """A SEPA credit transfer file: the debtor account, the execution date, every transfer (creditor, IBAN, amount,
    purpose) and the control sum."""
    root = _xml(data)
    acct = holder = None
    execution: date | None = None
    rows: list[dict] = []
    for pmt in (e for e in root.iter() if _local(e.tag) == "PmtInf"):
        acct = acct or _text(pmt, "DbtrAcct", "Id", "IBAN")
        holder = holder or _text(pmt, "Dbtr", "Nm")
        when = _date(_text(pmt, "ReqdExctnDt", "Dt") or _text(pmt, "ReqdExctnDt") or "")
        execution = min(x for x in (execution, when) if x) if when else execution
        for tx in (e for e in pmt if _local(e.tag) == "CdtTrfTxInf"):
            amt_el = _find(tx, "Amt", "InstdAmt")
            if amt_el is None or not amt_el.text:
                continue
            purpose = " ".join(e.text.strip() for e in tx.iter() if _local(e.tag) == "Ustrd" and e.text)
            rows.append({"booking_date": when, "value_date": None, "amount": amount_of(amt_el.text),
                         "currency": amt_el.get("Ccy", "EUR"), "name": _text(tx, "Cdtr", "Nm"),
                         "iban": _text(tx, "CdtrAcct", "Id", "IBAN"), "purpose": purpose or None,
                         "reference": _text(tx, "PmtId", "EndToEndId")})
    ctrl = _text(root, "CstmrCdtTrfInitn", "GrpHdr", "CtrlSum")
    try:
        total = amount_of(ctrl) if ctrl else sum((r["amount"] for r in rows), Decimal(0))
    except ValueError:  # a control sum that is no amount: the sum of the transfers
        total = sum((r["amount"] for r in rows), Decimal(0))
    return {"account": acct, "holder": holder, "execution": execution, "rows": rows, "total": total}


def sniff(data: bytes, filename: str) -> str | None:
    """The bank file format this file seems to have (camt, mt940, csv, pain001), or None. Cheap: only the first bytes
    and the name; `read` decides."""
    head = data[:4000].lstrip(b"\xef\xbb\xbf \t\r\n")
    low = (filename or "").lower()
    if head.startswith(b"<"):
        if b"pain.001" in head or b"CstmrCdtTrfInitn" in head:
            return "pain001"
        if b"camt.05" in head or b"BkToCstmr" in head:
            return "camt"
        return None
    if (b":20:" in data[:400] and b":61:" in data) or low.endswith((".sta", ".mt940", ".940")):
        return "mt940"
    if low.endswith((".csv", ".tsv")) or (low.endswith(".txt") and (b";" in head or b"\t" in head)):
        return "csv"
    return None


def _num(v: Decimal | None) -> float | None:
    return float(v.quantize(Decimal("0.01"))) if v is not None else None


def totals(rows: list[dict], control: Decimal | None = None) -> tuple[str | None, Decimal, dict[str, Decimal]]:
    """(currency, total, others): amounts in different currencies are never added up (sixth review, 4; as objects).
    `currency` is the one most entries are in (ties: alphabetical); `total` sums the entries in it and those without a
    currency; `others` holds the total of every other currency. `control`: a payment file's control sum, taken as
    the total when all entries are in one currency (in a file with several it adds different currencies up)."""
    by: dict[str, Decimal] = {}
    n: Counter = Counter()
    for r in rows:
        cur = (r.get("currency") or "").upper()[:3]
        by[cur] = by.get(cur, Decimal(0)) + r["amount"]
        if cur:
            n[cur] += 1
    main = sorted(n.items(), key=lambda cn: (-cn[1], cn[0]))[0][0] if n else None
    others = {c: v for c, v in sorted(by.items()) if c and c != main}
    if control is not None and not others:
        return main, control, {}
    return main, by.get(main or "", Decimal(0)) + (by.get("", Decimal(0)) if main else Decimal(0)), others


def _row(r: dict) -> dict:
    return {"date": r["booking_date"].isoformat() if r.get("booking_date") else None,
            "value_date": r["value_date"].isoformat() if r.get("value_date") else None,
            "amount": _num(r["amount"]), "currency": (r.get("currency") or "").upper()[:3] or None,
            "name": (r.get("name") or None) and str(r["name"])[:140], "iban": (r.get("iban") or None) and re.sub(r"\s", "", r["iban"]).upper(),
            "purpose": (r.get("purpose") or None) and str(r["purpose"])[:500], "reference": (r.get("reference") or None) and str(r["reference"])[:140]}


def read(data: bytes, filename: str) -> dict | None:
    """The file as a bank file: {kind: statement|payment, format, account_iban, holder, currency, period_from,
    period_to, execution_date, total, total_others, count, closing_balance, closing_date, rows}; JSON-safe (dates ISO
    8601, amounts as numbers with two decimals). `total` is in `currency`, `total_others` the totals of the other
    currencies ({currency: amount}; never part of `total`). None: not a bank file (a CSV whose layout no preset
    recognises included). ValueError: it looked like one and could not be read."""
    fmt = sniff(data, filename)
    if fmt is None:
        return None
    period: tuple[date | None, date | None] = (None, None)
    bal = None
    holder = None
    execution = None
    try:
        if fmt == "csv":
            mapping = bankcsv.detect(data)
            if mapping is None:
                return None
            acct, rows = bankcsv.parse(data, mapping)
            kind, total = "statement", None
        elif fmt == "camt":
            acct, rows, period = parse_camt(data)
            kind, total, bal = "statement", None, closing_balance(data, fmt)
        elif fmt == "mt940":
            acct, rows = parse_mt940(data)
            if not rows and b":20:" not in data[:400]:
                return None
            kind, total, bal = "statement", None, closing_balance(data, fmt)
        else:
            p = parse_pain001(data)
            acct, rows, total, holder, execution = p["account"], p["rows"], p["total"], p["holder"], p["execution"]
            kind = "payment"
        currency, total, others = totals(rows, total)
        dates = sorted(r["booking_date"] for r in rows if r.get("booking_date"))
        start = period[0] or (dates[0] if dates else None)
        end = period[1] or (dates[-1] if dates else None)
        from .iban import norm
        return {"kind": kind, "format": fmt, "account_iban": norm(acct) or None, "holder": holder, "currency": currency,
                "period_from": start.isoformat() if kind == "statement" and start else None,
                "period_to": end.isoformat() if kind == "statement" and end else None,
                "execution_date": execution.isoformat() if execution else None,
                "total": _num(checked(total)), "total_others": {c: _num(checked(v)) for c, v in others.items()}, "count": len(rows),
                "closing_balance": _num(bal[1]) if bal else None, "closing_date": bal[0].isoformat() if bal else None,
                "rows": [_row(r) for r in rows[:MAX_ROWS]]}
    except ET.ParseError as exc:
        raise ValueError(f"not readable XML: {exc}") from exc
    except (ArithmeticError, KeyError, TypeError, csv.Error) as exc:
        raise ValueError(f"not readable: {exc}") from exc


# --- with a document ---------------------------------------------------------------------------------------------

def recognise(session, doc, data: bytes, filename: str) -> bool:
    """Called when a file is read (stored, read again): a bank file gets its document type and fields. True when it
    was one. Values read from such a file are exact, so they are set, not suggested; the rules' guesses from the raw
    file (an "amount" or a "correspondent" from XML tags) are dropped. A document type, date or currency the document
    has already (a person corrected it) stays. Never stops a file from being stored: a file that cannot be read as a
    bank file gets a note and stays an ordinary document (fifth review, 3)."""
    try:
        if sniff(data, filename) is None:
            return False
        from . import sandbox
        info = sandbox.bank_file(data, filename)
    except Exception as exc:  # noqa: BLE001  whatever the reader runs into, the document is stored
        if not isinstance(exc, ValueError):
            log.warning("bank file %s not readable: %s: %s", filename, type(exc).__name__, str(exc)[:200])
        doc.fields = {**(doc.fields or {}), "_bank_file_note": f"{exc}"[:300] or type(exc).__name__}
        return False
    if not info:
        return False
    from .masterdata import _doc_type
    if doc.doc_type_id is None:
        doc.doc_type_id = _doc_type(session, DOC_TYPE[info["kind"]]).id
    values = {"bank_format": info["format"], "account_iban": info["account_iban"], "period_from": info["period_from"],
              "period_to": info["period_to"], "execution_date": info["execution_date"], "total": info["total"],
              "total_others": info.get("total_others") or None,
              "currency": info["currency"], "entries": info["count"], "closing_balance": info["closing_balance"],
              "closing_date": info["closing_date"]}
    kept = {k: v for k, v in (doc.fields or {}).items() if k not in FIELDS and k != "_bank_file_note"}
    doc.fields = {**kept, **{k: v for k, v in values.items() if v is not None}}
    when = info["period_to"] or info["execution_date"]
    if when and doc.doc_date is None:
        doc.doc_date = date.fromisoformat(when)
    if info["currency"] and not doc.currency:
        doc.currency = info["currency"]
    doc.suggestions = {k: v for k, v in (doc.suggestions or {}).items() if k in ("tags", "title", "_recipient", "_notes", "_given")}
    return True


class BankFileIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    limit: int = s.Field(500, ge=1, le=MAX_ROWS, description="Entries to return")
    offset: int = s.Field(0, ge=0)


class BankRow(s.BaseModel):
    date: str | None = None
    value_date: str | None = None
    amount: float | None = None
    currency: str | None = None
    name: str | None = s.Field(None, description="The other side (payee or payer; in a payment file the creditor)")
    iban: str | None = None
    purpose: str | None = None
    reference: str | None = None


class BankFileOut(s.BaseModel):
    document_id: str
    kind: str = s.Field(description="statement | payment")
    format: str = s.Field(description="camt | mt940 | csv | pain001")
    account_iban: str | None = None
    holder: str | None = s.Field(None, description="Account holder (payment files: the debtor)")
    currency: str | None = None
    period_from: str | None = None
    period_to: str | None = None
    execution_date: str | None = None
    total: float | None = s.Field(None, description="In `currency`: statements the sum of its entries (and of those without a "
                                                    "currency), payment files the control sum (with entries in one currency)")
    total_others: dict[str, float] = s.Field({}, description="The total of every other currency, {currency: amount}; never part "
                                                             "of `total` (amounts in different currencies are not added up)")
    count: int
    closing_balance: float | None = None
    closing_date: str | None = None
    rows: list[BankRow]
    truncated: bool = False


@command("document.bank_file", "A bank exchange file kept as a document (statement: camt.053/052, MT940, CSV; payment file: "
         "pain.001) read as a table: account, period or execution date, total and the entries (date, amount, counterparty, "
         "purpose). Docs books and matches nothing", input=BankFileIn, output=BankFileOut, method="GET",
         path="/documents/{id}/bank-file")
def bank_file(ctx: Context, p: BankFileIn) -> BankFileOut:
    from . import documents, filing, sandbox, storage
    d = documents._doc(ctx, p.id, write=False)
    f = filing.main_file(d)
    try:
        info = sandbox.bank_file(storage.get(f.storage_key), f.filename)
    except ValueError as exc:
        raise CommandError(i18n.bank("err_statement", ctx.lang, i18n.bank_from_en(str(exc), ctx.lang)), 422, code="bank_file_unreadable") from exc
    if not info:
        raise CommandError(i18n.bank("err_not_bank_file", ctx.lang), 404, code="not_bank_file")
    rows = info.pop("rows")
    return BankFileOut(document_id=d.id, **info, rows=[BankRow(**r) for r in rows[p.offset:p.offset + p.limit]],
                       truncated=p.offset + p.limit < len(rows) or info["count"] > len(rows))
