"""Virtual accounts from bank statements, payments matched to invoices (always as proposals), SEPA credit transfer
files (pain.001) and GiroCodes (Kristian 2026-12-11: "erst dateiformate, immer nur vorschlagen; ebenso
batch-überweisungsdateien generieren können"; "zusätzlich QR code pro vorgang bzw. neben der rechnung anzeigen").

Docs has no bank access: statements come as files (CAMT.053/052, MT940, CSV), transfer files go to the online banking
by hand. IBANs are checked offline (check digits, length, Bundesbank bank code list) and against the own history:
a known payee with a new IBAN, or a known IBAN under another name, is flagged ("Empfängerprüfung light"; the real
Verification of Payee is done by the bank).
"""
import csv
import hashlib
import io
import re
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func, or_, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Account(Base):
    __tablename__ = "bank_account"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str | None] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(120))
    iban: Mapped[str] = mapped_column(String(34), index=True)
    bic: Mapped[str | None] = mapped_column(String(11))
    holder: Mapped[str | None] = mapped_column(String(70))  # account holder: debtor name in transfer files
    currency: Mapped[str] = mapped_column(String(3), default="EUR")


class Txn(Base):
    """One booking. amount < 0: money went out."""
    __tablename__ = "bank_txn"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    account_id: Mapped[str] = mapped_column(ForeignKey("bank_account.id", ondelete="CASCADE"), index=True)
    booking_date: Mapped[date] = mapped_column(Date)
    value_date: Mapped[date | None] = mapped_column(Date)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    name: Mapped[str | None] = mapped_column(String(140))  # the other side
    iban: Mapped[str | None] = mapped_column(String(34))
    purpose: Mapped[str | None] = mapped_column(Text)
    reference: Mapped[str | None] = mapped_column(String(140))  # end-to-end id or bank reference
    statement_doc_id: Mapped[str | None] = mapped_column(String(36))  # the statement file in Docs
    status: Mapped[str] = mapped_column(String(10), default="open")  # open | linked | ignored
    fingerprint: Mapped[str] = mapped_column(String(64))
    __table_args__ = (UniqueConstraint("account_id", "fingerprint", name="uq_txn_fingerprint"),)


class PaymentLink(Base):
    """A booking and a document. Created as a proposal; a person confirms or rejects it."""
    __tablename__ = "payment_link"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    txn_id: Mapped[str] = mapped_column(ForeignKey("bank_txn.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    state: Mapped[str] = mapped_column(String(10), default="proposed")  # proposed | confirmed | rejected
    score: Mapped[int] = mapped_column(Integer, default=0)
    reasons: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    decided_by: Mapped[str | None] = mapped_column(String(120))


class TransferBatch(Base):
    __tablename__ = "transfer_batch"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    account_id: Mapped[str] = mapped_column(ForeignKey("bank_account.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    created_by: Mapped[str] = mapped_column(String(120))
    execution_date: Mapped[date] = mapped_column(Date)
    version: Mapped[str] = mapped_column(String(20))
    items: Mapped[list] = mapped_column(JSON, default=list)
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    filename: Mapped[str] = mapped_column(String(120))
    xml: Mapped[str] = mapped_column(Text)


# --- IBAN -------------------------------------------------------------------------------------------------------

IBAN_LENGTH = {"AD": 24, "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20, "ES": 24,
               "FI": 18, "FR": 27, "GB": 22, "GI": 23, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26, "IT": 27, "LI": 21,
               "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MT": 31, "NL": 18, "NO": 15, "PL": 28, "PT": 25, "RO": 24, "SE": 24,
               "SI": 19, "SK": 24, "SM": 27, "VA": 22}


def norm_iban(iban: str | None) -> str:
    return re.sub(r"\s+", "", (iban or "")).upper()


def iban_problem(iban: str | None) -> str | None:
    """None if the IBAN is formally right; otherwise what is wrong."""
    x = norm_iban(iban)
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{8,30}", x):
        return "Keine IBAN (zwei Buchstaben, zwei Prüfziffern, dann die Kontonummer)."
    if x[:2] in IBAN_LENGTH and len(x) != IBAN_LENGTH[x[:2]]:
        return f"Eine IBAN aus {x[:2]} hat {IBAN_LENGTH[x[:2]]} Stellen, diese hat {len(x)}."
    num = "".join(str(int(c, 36)) for c in x[4:] + x[:4])
    if int(num) % 97 != 1:
        return "Die Prüfziffer stimmt nicht (Tipp- oder Lesefehler)."
    return None


def _blz_path():
    return settings.data_dir / "blz.txt"


_blz_cache: dict = {"mtime": None, "data": {}}


def bank_of(iban: str) -> dict | None:
    """German IBANs: bank name, place and BIC from the Bundesbank bank code file (data/blz.txt), if present."""
    x = norm_iban(iban)
    if not x.startswith("DE") or len(x) != 22:
        return None
    path = _blz_path()
    if not path.exists():
        return None
    mt = path.stat().st_mtime
    if _blz_cache["mtime"] != mt:
        data = {}
        for line in path.read_bytes().decode("latin-1").splitlines():
            if len(line) >= 150 and line[8] == "1":  # main entry of the bank code
                data[line[0:8]] = {"name": line[9:67].strip(), "place": line[72:107].strip(), "bic": line[139:150].strip() or None}
        _blz_cache.update(mtime=mt, data=data)
    return _blz_cache["data"].get(x[4:12])


def iban_report(session, iban: str, name: str | None = None, correspondent: str | None = None) -> dict:
    """Formal check plus the own history: who was paid on this IBAN, and on which IBANs this payee was paid."""
    x = norm_iban(iban)
    out = {"iban": x, "ok": iban_problem(x) is None, "problem": iban_problem(x), "bank": bank_of(x), "known_names": [], "warnings": []}
    if not out["ok"]:
        return out
    names = sorted({n for (n,) in session.execute(select(Txn.name).where(Txn.iban == x, Txn.name.is_not(None))).all() if n})
    out["known_names"] = names[:10]
    who = correspondent or name
    if who:
        key = _fold(who)
        if names and not any(_similar(key, _fold(n)) for n in names):
            out["warnings"].append(f"Diese IBAN gehörte bisher zu: {', '.join(names[:3])} – nicht zu „{who}“.")
        other = {i for (i, n) in session.execute(select(Txn.iban, Txn.name).where(Txn.iban.is_not(None), Txn.amount < 0)).all()
                 if n and i != x and _similar(key, _fold(n))}
        if other and not names:
            out["warnings"].append(f"„{who}“ wurde bisher auf eine andere IBAN bezahlt ({', '.join(sorted(other)[:2])}). Neue Bankverbindung? Beim Partner auf bekanntem Weg nachfragen.")
    if out["bank"] is None and x[:2] != "DE":
        out["warnings"].append(f"Ausländisches Konto ({x[:2]}).")
    return out


def _fold(t: str) -> str:
    t = t.lower().translate(str.maketrans("äöüß", "aous"))
    t = re.sub(r"\b(gmbh|ag|kg|se|eg|ug|mbh|e\.?v\.?|gbr|ohg|co|kgaa|und|&)\b", " ", t)
    return " ".join(re.findall(r"[a-z0-9]+", t))


def _similar(a: str, b: str) -> bool:
    wa, wb = set(a.split()), set(b.split())
    return bool(wa and wb) and (len(wa & wb) / min(len(wa), len(wb)) >= 0.5)


# --- statements ----------------------------------------------------------------------------------------------------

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
    return -v if neg else v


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


def parse_camt(data: bytes) -> tuple[str | None, list[dict]]:
    head = data[:2000].lower()
    if b"<!doctype" in head or b"<!entity" in data.lower():
        raise ValueError("XML with a DOCTYPE is not read.")
    root = ET.fromstring(data)
    out, acct = [], None
    stmts = [e for e in root.iter() if _local(e.tag) in ("Stmt", "Rpt")]
    for st in stmts:
        acct = acct or _text(st, "Acct", "Id", "IBAN")
        for ntry in (e for e in st if _local(e.tag) == "Ntry"):
            amt_el = _find(ntry, "Amt")
            amount = Decimal(amt_el.text.strip())
            if _text(ntry, "CdtDbtInd") == "DBIT":
                amount = -amount
            if _text(ntry, "RvslInd") == "true":
                amount = -amount
            tx = _find(ntry, "NtryDtls", "TxDtls")
            debit = amount < 0
            party = "Cdtr" if debit else "Dbtr"
            name = _text(tx, "RltdPties", party, "Nm") or _text(tx, "RltdPties", party, "Pty", "Nm")
            iban = _text(tx, "RltdPties", party + "Acct", "Id", "IBAN")
            purpose = " ".join(e.text.strip() for e in (tx.iter() if tx is not None else []) if _local(e.tag) == "Ustrd" and e.text)
            out.append({"booking_date": _date(_text(ntry, "BookgDt", "Dt") or _text(ntry, "BookgDt", "DtTm") or ""),
                        "value_date": _date(_text(ntry, "ValDt", "Dt") or ""), "amount": amount,
                        "currency": amt_el.get("Ccy", "EUR"), "name": name, "iban": iban,
                        "purpose": purpose or _text(ntry, "AddtlNtryInf"),
                        "reference": _text(tx, "Refs", "EndToEndId") or _text(ntry, "AcctSvcrRef")})
    return acct, out


def parse_mt940(data: bytes) -> tuple[str | None, list[dict]]:
    text = data.decode("latin-1").replace("\r\n", "\n")
    acct = None
    if (mm := re.search(r":25:([^\n]+)", text)):
        raw = mm.group(1).strip()
        acct = raw if re.match(r"[A-Z]{2}\d{2}", raw) else None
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
        out.append({"booking_date": booked, "value_date": booked, "amount": amount, "currency": "EUR",
                    "name": ((fields.get("32", "") + fields.get("33", "")).strip() or None), "iban": (fields.get("31") or None),
                    "purpose": purpose.strip() or raw[:300] or None, "reference": None})
    return acct, out


CSV_COLUMNS = {
    "booking_date": ["buchungstag", "buchungsdatum", "datum", "booking date", "date"],
    "value_date": ["valutadatum", "valuta", "wertstellung", "value date"],
    "amount": ["betrag", "umsatz", "betrag (eur)", "amount", "betrag (€)"],
    "currency": ["waehrung", "währung", "currency"],
    "name": ["beguenstigter/zahlungspflichtiger", "begünstigter/zahlungspflichtiger", "name zahlungsbeteiligter", "zahlungsempfänger*in",
             "empfänger", "auftraggeber / begünstigter", "auftraggeber/empfänger", "zahlungspflichtige*r", "name", "payee", "counterparty"],
    "iban": ["kontonummer/iban", "iban zahlungsbeteiligter", "iban", "kontonummer", "counterparty iban"],
    "purpose": ["verwendungszweck", "buchungstext verwendungszweck", "purpose", "reference", "description"],
    "account": ["auftragskonto", "iban auftragskonto", "konto"],
}


def parse_csv(data: bytes) -> tuple[str | None, list[dict]]:
    text = data.decode("utf-8-sig", errors="replace")
    if text.count("�") > 3:
        text = data.decode("latin-1")
    lines = text.splitlines()
    head_i = next((i for i, line in enumerate(lines[:30]) if any(w in line.lower() for w in ("betrag", "amount", "umsatz"))), 0)
    body = "\n".join(lines[head_i:])
    dialect = csv.Sniffer().sniff(body[:2000], delimiters=";,\t")
    rows = list(csv.reader(io.StringIO(body), dialect))
    header = [h.strip().lower() for h in rows[0]]
    col = {k: next((header.index(n) for n in names if n in header), None) for k, names in CSV_COLUMNS.items()}
    if col["booking_date"] is None or col["amount"] is None:
        raise ValueError("CSV: columns for date and amount not found.")
    acct, out = None, []
    for r in rows[1:]:
        if len(r) <= max(i for i in col.values() if i is not None) or not r[col["amount"]].strip():
            continue
        get = lambda k: r[col[k]].strip() if col[k] is not None and r[col[k]].strip() else None  # noqa: E731
        acct = acct or (norm_iban(get("account")) if get("account") and iban_problem(get("account")) is None else None)
        out.append({"booking_date": _date(get("booking_date") or ""), "value_date": _date(get("value_date") or ""), "amount": _dec(get("amount")),
                    "currency": get("currency") or "EUR", "name": get("name"), "iban": norm_iban(get("iban")) or None, "purpose": get("purpose"), "reference": None})
    return acct, out


def closing_balance(data: bytes, fmt: str) -> tuple[date, Decimal] | None:
    """The last closing balance of a statement file (CAMT: CLBD, MT940: :62F:/:62M:), or None (CSV has none)."""
    try:
        if fmt == "camt":
            root = ET.fromstring(data)
            best = None
            for bal in (e for e in root.iter() if _local(e.tag) == "Bal"):
                if (_text(bal, "Tp", "CdOrPrtry", "Cd") or "") not in ("CLBD", "CLAV"):
                    continue
                amt = Decimal(_text(bal, "Amt"))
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


def parse(data: bytes, filename: str) -> tuple[str | None, list[dict], str]:
    low = filename.lower()
    head = data[:600].lstrip()
    if head.startswith(b"<") and (b"camt.05" in data[:2000] or b"BkToCstmr" in data[:3000]):
        acct, rows = parse_camt(data)
        return acct, rows, "camt"
    if b":20:" in data[:400] or low.endswith((".sta", ".mt940", ".940")):
        acct, rows = parse_mt940(data)
        return acct, rows, "mt940"
    if low.endswith((".csv", ".txt")) or b";" in data[:2000]:
        acct, rows = parse_csv(data)
        return acct, rows, "csv"
    raise ValueError("Unknown statement format (CAMT.053/052, MT940 or CSV).")


def parse_local(data: bytes, filename: str):
    """(account IBAN, rows, format, closing balance) of a statement file."""
    acct, rows, fmt = parse(data, filename)
    return acct, rows, fmt, closing_balance(data, fmt)


def parse_checked(data: bytes, filename: str):
    """Like parse_local, but in the sandbox when one is set up."""
    from . import sandbox
    return sandbox.statement(data, filename)


def _enc(v):
    if isinstance(v, Decimal):
        return {"$dec": str(v)}
    if isinstance(v, date):
        return {"$date": v.isoformat()}
    return v


def _dec_value(v):
    if isinstance(v, dict) and "$dec" in v:
        return Decimal(v["$dec"])
    if isinstance(v, dict) and "$date" in v:
        return date.fromisoformat(v["$date"])
    return v


def encode_statement(acct, rows, fmt, bal) -> dict:
    return {"account": acct, "format": fmt, "rows": [{k: _enc(v) for k, v in r.items()} for r in rows],
            "balance": [_enc(bal[0]), _enc(bal[1])] if bal else None}


def decode_statement(d: dict):
    rows = [{k: _dec_value(v) for k, v in r.items()} for r in d.get("rows") or []]
    bal = tuple(_dec_value(x) for x in d["balance"]) if d.get("balance") else None
    return d.get("account"), rows, d.get("format"), bal


def _fingerprint(account_id: str, r: dict, n: int) -> str:
    key = "|".join(str(x) for x in (r["booking_date"], r["amount"], norm_iban(r.get("iban")), (r.get("purpose") or "")[:140],
                                     r.get("reference") or "", n))
    return hashlib.sha256(f"{account_id}|{key}".encode()).hexdigest()


def import_rows(session, acc: Account, rows: list[dict], statement_doc_id: str | None) -> tuple[int, int]:
    new = dup = 0
    seen: dict[str, int] = {}
    for r in rows:
        if r["booking_date"] is None:
            continue
        base = _fingerprint(acc.id, r, 0)
        seen[base] = seen.get(base, 0) + 1  # the same booking twice on one statement stays twice
        fp = _fingerprint(acc.id, r, seen[base] - 1)
        if session.scalar(select(Txn.id).where(Txn.account_id == acc.id, Txn.fingerprint == fp)):
            dup += 1
            continue
        session.add(Txn(account_id=acc.id, booking_date=r["booking_date"], value_date=r.get("value_date"), amount=r["amount"],
                        currency=r.get("currency") or "EUR", name=(r.get("name") or None) and r["name"][:140], iban=norm_iban(r.get("iban")) or None,
                        purpose=r.get("purpose"), reference=(r.get("reference") or None) and r["reference"][:140],
                        statement_doc_id=statement_doc_id, fingerprint=fp))
        new += 1
    session.flush()
    return new, dup


# --- matching (proposals only) ---------------------------------------------------------------------------------------

def _open_invoices(session, space_id: str | None) -> list[m.Document]:
    q = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.amount.is_not(None),
                                 m.Document.tags.any(m.Tag.name == "unpaid"))
    if space_id:
        q = q.where(m.Document.space_id == space_id)
    return list(session.scalars(q).unique())


def score(t: Txn, d: m.Document) -> tuple[int, list[str]]:
    if abs(Decimal(t.amount)) != Decimal(d.amount).quantize(Decimal("0.01")):
        return 0, []
    pts, why = 40, ["Betrag gleich"]
    f = d.fields or {}
    purpose = re.sub(r"\s+", "", (t.purpose or "").lower())
    inv = str(f.get("invoice_number") or "").lower().replace(" ", "")
    if inv and len(inv) >= 3 and inv in purpose:
        pts += 40
        why.append(f"Rechnungsnummer {f['invoice_number']} im Verwendungszweck")
    if f.get("iban") and t.iban and norm_iban(f["iban"]) == t.iban:
        pts += 30
        why.append("IBAN wie auf der Rechnung")
    if d.correspondent and t.name and _similar(_fold(d.correspondent.name), _fold(t.name)):
        pts += 20
        why.append(f"Name passt ({t.name})")
    ref = d.due_date or d.doc_date
    if ref and -20 <= (t.booking_date - ref).days <= 60:
        pts += 10
        why.append("Datum passt")
    return pts, why


def propose(session, acc: Account) -> int:
    """Proposals for open bookings: invoice with the same amount and at least one more hint."""
    taken = {x for (x,) in session.execute(select(PaymentLink.document_id).where(PaymentLink.state != "rejected")).all()}
    rejected = set(session.execute(select(PaymentLink.txn_id, PaymentLink.document_id).where(PaymentLink.state == "rejected")).all())
    docs = [d for d in _open_invoices(session, acc.space_id) if d.id not in taken]
    n = 0
    for t in session.scalars(select(Txn).where(Txn.account_id == acc.id, Txn.status == "open", Txn.amount < 0)):
        if session.scalar(select(PaymentLink.id).where(PaymentLink.txn_id == t.id, PaymentLink.state != "rejected")):
            continue
        best = max(((score(t, d), d) for d in docs if (t.id, d.id) not in rejected), key=lambda x: x[0][0], default=None)
        if best and best[0][0] >= 50:
            session.add(PaymentLink(txn_id=t.id, document_id=best[1].id, score=best[0][0], reasons=best[0][1]))
            docs.remove(best[1])
            n += 1
    session.flush()
    return n


def _mark_paid(ctx: Context, d: m.Document, t: Txn) -> None:
    from .service import tag_document
    tag_document(ctx, s.TagChangeIn(id=d.id, add=["paid"], remove=["unpaid", "todo"], source="rule"))
    ctx.session.refresh(d)
    d.fields = {**(d.fields or {}), "paid_on": t.booking_date.isoformat(), "paid_by_booking": t.id}


# --- SEPA transfer file (pain.001) and GiroCode ------------------------------------------------------------------------

def _sepa_text(t: str, n: int) -> str:
    """SEPA character set: letters, digits, / - ? : ( ) . , ' + and space; umlauts transliterated."""
    t = (t or "").translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "&": "+"}))
    return re.sub(r"[^A-Za-z0-9/\-?:().,'+ ]", " ", t)[:n].strip()


def pain001(acc: Account, items: list[dict], execution: date, version: str = "09", batch: bool = True, instant: bool = False) -> tuple[str, str]:
    ns = {"09": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.09", "03": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"}[version]
    msg_id = "DOCS" + datetime.now().strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:6].upper()
    total = sum(Decimal(str(i["amount"])) for i in items)
    E = ET.Element
    root = E("Document", {"xmlns": ns, "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance"})
    cst = ET.SubElement(root, "CstmrCdtTrfInitn")

    def sub(parent, tag, text=None, **attrs):
        el = ET.SubElement(parent, tag, attrs)
        if text is not None:
            el.text = str(text)
        return el

    hdr = sub(cst, "GrpHdr")
    sub(hdr, "MsgId", msg_id)
    sub(hdr, "CreDtTm", datetime.now().replace(microsecond=0).isoformat())
    sub(hdr, "NbOfTxs", len(items))
    sub(hdr, "CtrlSum", f"{total:.2f}")
    sub(sub(hdr, "InitgPty"), "Nm", _sepa_text(acc.holder or acc.name, 70))
    pmt = sub(cst, "PmtInf")
    sub(pmt, "PmtInfId", msg_id + "-1")
    sub(pmt, "PmtMtd", "TRF")
    sub(pmt, "BtchBookg", "true" if batch else "false")
    sub(pmt, "NbOfTxs", len(items))
    sub(pmt, "CtrlSum", f"{total:.2f}")
    tp = sub(pmt, "PmtTpInf")
    sub(sub(tp, "SvcLvl"), "Cd", "SEPA")
    if instant:
        sub(sub(tp, "LclInstrm"), "Cd", "INST")
    if version == "09":
        sub(sub(pmt, "ReqdExctnDt"), "Dt", execution.isoformat())
    else:
        sub(pmt, "ReqdExctnDt", execution.isoformat())
    sub(sub(pmt, "Dbtr"), "Nm", _sepa_text(acc.holder or acc.name, 70))
    sub(sub(sub(pmt, "DbtrAcct"), "Id"), "IBAN", acc.iban)
    agt = sub(sub(pmt, "DbtrAgt"), "FinInstnId")
    if acc.bic:
        sub(agt, "BICFI" if version == "09" else "BIC", acc.bic)
    else:
        sub(sub(agt, "Othr"), "Id", "NOTPROVIDED")
    sub(pmt, "ChrgBr", "SLEV")
    for n, i in enumerate(items, 1):
        tx = sub(pmt, "CdtTrfTxInf")
        sub(sub(tx, "PmtId"), "EndToEndId", _sepa_text(i.get("end_to_end") or f"DOCS-{n}", 35) or f"DOCS-{n}")
        sub(sub(tx, "Amt"), "InstdAmt", f"{Decimal(str(i['amount'])):.2f}", Ccy="EUR")
        if i.get("bic"):
            sub(sub(sub(tx, "CdtrAgt"), "FinInstnId"), "BICFI" if version == "09" else "BIC", i["bic"])
        sub(sub(tx, "Cdtr"), "Nm", _sepa_text(i["name"], 70))
        sub(sub(sub(tx, "CdtrAcct"), "Id"), "IBAN", norm_iban(i["iban"]))
        sub(sub(tx, "RmtInf"), "Ustrd", _sepa_text(i.get("purpose") or "", 140))
    ET.indent(root)
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
    return xml, msg_id


def girocode_payload(name: str, iban: str, amount: Decimal | float | None, purpose: str, bic: str | None = None) -> str:
    """EPC069-12 (GiroCode / EPC QR), version 002, UTF-8."""
    amt = f"EUR{Decimal(str(amount)):.2f}" if amount else ""
    return "\n".join(["BCD", "002", "1", "SCT", (bic or "").strip(), name.strip()[:70], norm_iban(iban), amt, "", "", purpose.strip()[:140]])


def payment_data(session, d: m.Document) -> dict:
    """Payee, IBAN, amount and purpose from the invoice (fields first, then suggestions); with the IBAN report."""
    f, sug = d.fields or {}, d.suggestions or {}

    def pick(k: str):
        if f.get(k):
            return f[k]
        v = sug.get(k)
        return v.get("value") if isinstance(v, dict) else None

    iban = norm_iban(pick("iban"))
    inv = pick("invoice_number")
    name = d.correspondent.name if d.correspondent else ""
    out = {"document_id": d.id, "title": d.title, "name": name, "iban": iban or None, "bic": f.get("bic"),
           "amount": float(d.amount) if d.amount is not None else None, "purpose": (f"Rechnung {inv}" if inv else d.title)[:140],
           "due_date": d.due_date.isoformat() if d.due_date else None, "prepared": f.get("transfer_prepared"),
           "report": iban_report(session, iban, correspondent=name) if iban else None}
    if out["report"] and out["report"].get("bank") and not out["bic"]:
        out["bic"] = out["report"]["bank"]["bic"]
    return out


# --- commands -----------------------------------------------------------------------------------------------------------

class AccountIn(s.BaseModel):
    id: str | None = None
    name: str
    iban: str
    bic: str | None = None
    holder: str | None = s.Field(None, description="Account holder (debtor name in transfer files)")
    space_id: str | None = None


class AccountOut(AccountIn):
    id: str
    balance: float | None = s.Field(None, description="Last known balance from a statement (None: no statement with a balance yet)")
    balance_date: date | None = None
    bookings: int
    unlinked: int
    proposals: int
    bank: dict | None = None


class AccountList(s.BaseModel):
    items: list[AccountOut]
    blz_list: bool = s.Field(description="Bundesbank bank code list present (bank names, BIC)")


class TxnOut(s.BaseModel):
    id: str
    booking_date: date
    amount: float
    currency: str
    name: str | None = None
    iban: str | None = None
    purpose: str | None = None
    status: str
    links: list[dict] = []


class TxnList(s.BaseModel):
    total: int
    items: list[TxnOut]


class TxnQuery(s.BaseModel):
    id: str = s.Field(description="Account id")
    filter: str = s.Field("all", description="all | unlinked (no document) | proposed | out | in")
    q: str | None = None
    limit: int = s.Field(200, ge=1, le=1000)
    offset: int = s.Field(0, ge=0)


class DecideIn(s.BaseModel):
    id: str = s.Field(description="Payment link id")
    accept: bool


class LinkIn(s.BaseModel):
    id: str = s.Field(description="Booking id")
    document_id: str


class IbanIn(s.BaseModel):
    iban: str
    name: str | None = None


class TransferItem(s.BaseModel):
    document_id: str | None = None
    name: str
    iban: str
    bic: str | None = None
    amount: float = s.Field(gt=0, le=999999999)
    purpose: str = ""


class TransferIn(s.BaseModel):
    account_id: str
    execution_date: date | None = None
    version: str = s.Field("09", description="09 (pain.001.001.09, current) | 03 (older software)")
    batch_booking: bool = True
    instant: bool = False
    items: list[TransferItem]
    accept_warnings: bool = s.Field(False, description="Create although an IBAN has warnings (new IBAN of a known payee, …)")


class TransferOut(s.BaseModel):
    id: str
    filename: str
    total: float
    count: int
    execution_date: date
    created_at: datetime
    warnings: list[str] = []


class TransferList(s.BaseModel):
    items: list[TransferOut]


class CandidateList(s.BaseModel):
    items: list[dict]


def _acc(ctx: Context, account_id: str, write: bool = False) -> Account:
    from . import auth
    a = ctx.session.get(Account, account_id)
    if a is None:
        raise CommandError("Account not found.", 404)
    auth.require(ctx, a.space_id, write)
    return a


def _acc_out(session, a: Account) -> AccountOut:
    from .contracts import Contract, ContractValue
    last = session.execute(select(ContractValue.value, ContractValue.at).join(Contract).where(
        Contract.account_id == a.id, ContractValue.state == "confirmed", ContractValue.label == "Kontostand").order_by(ContractValue.at.desc()).limit(1)).first()
    n = session.scalar(select(func.count()).select_from(Txn).where(Txn.account_id == a.id)) or 0
    unl = session.scalar(select(func.count()).select_from(Txn).where(Txn.account_id == a.id, Txn.status == "open")) or 0
    props = session.scalar(select(func.count()).select_from(PaymentLink).join(Txn).where(Txn.account_id == a.id, PaymentLink.state == "proposed")) or 0
    return AccountOut(id=a.id, name=a.name, iban=a.iban, bic=a.bic, holder=a.holder, space_id=a.space_id,
                      balance=float(last[0]) if last else None, balance_date=last[1] if last else None,
                      bookings=n, unlinked=unl, proposals=props, bank=bank_of(a.iban))


@command("account.list", "Virtual bank accounts (from statements) with balance, open bookings and proposals", input=s.Empty,
         output=AccountList, method="GET", path="/accounts", tag="banking")
def list_accounts(ctx: Context, p: s.Empty) -> AccountList:
    from . import auth
    q = select(Account).order_by(Account.name)
    if ctx.user_id:
        q = q.where(Account.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    return AccountList(items=[_acc_out(ctx.session, a) for a in ctx.session.scalars(q)], blz_list=_blz_path().exists())


@command("account.save", "Create or change a virtual account (name, IBAN, BIC, holder)", input=AccountIn, output=AccountOut,
         method="POST", path="/accounts", kind="write", tag="banking")
def save_account(ctx: Context, p: AccountIn) -> AccountOut:
    from . import auth
    problem = iban_problem(p.iban)
    if problem:
        raise CommandError(f"IBAN: {problem}")
    a = _acc(ctx, p.id, write=True) if p.id else Account(space_id=auth.default_space(ctx, p.space_id))
    a.name, a.iban, a.holder = p.name.strip()[:120], norm_iban(p.iban), (p.holder or "").strip()[:70] or None
    a.bic = (p.bic or "").strip().upper() or ((bank_of(a.iban) or {}).get("bic"))
    ctx.session.add(a)
    ctx.session.flush()
    from . import contracts
    contracts.ensure_for_account(ctx.session, a).name = a.name
    return _acc_out(ctx.session, a)


@command("account.delete", "Delete a virtual account with its bookings (the statement files stay)", input=s.IdIn, output=s.Ok,
         method="DELETE", path="/accounts/{id}", kind="propose", tag="banking")
def delete_account(ctx: Context, p: s.IdIn) -> s.Ok:
    ctx.session.delete(_acc(ctx, p.id, write=True))
    return s.Ok()


def _txn_out(session, t: Txn) -> TxnOut:
    links = []
    for lk in session.scalars(select(PaymentLink).where(PaymentLink.txn_id == t.id, PaymentLink.state != "rejected")):
        d = session.get(m.Document, lk.document_id)
        links.append({"id": lk.id, "state": lk.state, "score": lk.score, "reasons": lk.reasons, "document_id": lk.document_id,
                      "title": d.title if d else "?", "amount": float(d.amount) if d and d.amount is not None else None})
    return TxnOut(id=t.id, booking_date=t.booking_date, amount=float(t.amount), currency=t.currency, name=t.name, iban=t.iban,
                  purpose=t.purpose, status=t.status, links=links)


@command("account.bookings", "Bookings of an account: all, without document, with proposals, out, in", input=TxnQuery, output=TxnList,
         method="GET", path="/accounts/{id}/bookings", tag="banking")
def bookings(ctx: Context, p: TxnQuery) -> TxnList:
    a = _acc(ctx, p.id)
    q = select(Txn).where(Txn.account_id == a.id)
    if p.filter == "unlinked":
        q = q.where(Txn.status == "open")
    elif p.filter == "proposed":
        q = q.where(Txn.id.in_(select(PaymentLink.txn_id).where(PaymentLink.state == "proposed")))
    elif p.filter == "out":
        q = q.where(Txn.amount < 0)
    elif p.filter == "in":
        q = q.where(Txn.amount > 0)
    if p.q:
        like = f"%{p.q.strip()}%"
        q = q.where(or_(Txn.name.ilike(like), Txn.purpose.ilike(like), Txn.iban.ilike(like)))
    total = ctx.session.scalar(select(func.count()).select_from(q.subquery()))
    rows = ctx.session.scalars(q.order_by(Txn.booking_date.desc(), Txn.id).offset(p.offset).limit(p.limit))
    return TxnList(total=total, items=[_txn_out(ctx.session, t) for t in rows])


@command("payment.decide", "Confirm or reject a proposed payment for an invoice (confirm: the invoice becomes paid)",
         input=DecideIn, output=s.Ok, method="POST", path="/payments/{id}/decide", kind="write", tag="banking")
def decide(ctx: Context, p: DecideIn) -> s.Ok:
    from .service import _doc, audit
    lk = ctx.session.get(PaymentLink, p.id)
    if lk is None or lk.state != "proposed":
        raise CommandError("Proposal not found.", 404)
    t = ctx.session.get(Txn, lk.txn_id)
    _acc(ctx, t.account_id, write=True)
    d = _doc(ctx, lk.document_id)
    lk.state, lk.decided_by = ("confirmed" if p.accept else "rejected"), ctx.actor
    if p.accept:
        t.status = "linked"
        _mark_paid(ctx, d, t)
    audit(ctx.session, ctx.actor, "payment_" + lk.state, d.id, {"booking": t.id, "amount": str(t.amount), "date": t.booking_date.isoformat()})
    if not p.accept:
        propose(ctx.session, ctx.session.get(Account, t.account_id))
    return s.Ok()


@command("payment.link", "Link a booking to a document by hand (receipt, invoice); an unpaid invoice becomes paid",
         input=LinkIn, output=s.Ok, method="POST", path="/bookings/{id}/link", kind="write", tag="banking")
def link(ctx: Context, p: LinkIn) -> s.Ok:
    from .service import _doc, audit
    t = ctx.session.get(Txn, p.id)
    if t is None:
        raise CommandError("Booking not found.", 404)
    _acc(ctx, t.account_id, write=True)
    d = _doc(ctx, p.document_id)
    for old in ctx.session.scalars(select(PaymentLink).where(PaymentLink.txn_id == t.id, PaymentLink.state == "proposed")):
        old.state = "rejected"
    ctx.session.add(PaymentLink(txn_id=t.id, document_id=d.id, state="confirmed", score=100, reasons=["von Hand"], decided_by=ctx.actor))
    t.status = "linked"
    if any(x.name == "unpaid" for x in d.tags) and t.amount < 0:
        _mark_paid(ctx, d, t)
    audit(ctx.session, ctx.actor, "payment_link", d.id, {"booking": t.id})
    return s.Ok()


@command("booking.ignore", "Mark a booking as needing no document (fees, transfers between own accounts)", input=s.IdIn,
         output=s.Ok, method="POST", path="/bookings/{id}/ignore", kind="write", tag="banking")
def ignore(ctx: Context, p: s.IdIn) -> s.Ok:
    t = ctx.session.get(Txn, p.id)
    if t is None:
        raise CommandError("Booking not found.", 404)
    _acc(ctx, t.account_id, write=True)
    t.status = "ignored" if t.status == "open" else "open"
    return s.Ok()


class IbanReport(s.BaseModel):
    iban: str
    ok: bool
    problem: str | None = None
    bank: dict | None = None
    known_names: list[str] = s.Field([], description="Names this IBAN was paid to or received from (own statements)")
    warnings: list[str] = []


@command("iban.check", "Check an IBAN offline: check digits, length, bank (Bundesbank list), and the own payment history",
         input=IbanIn, output=IbanReport, method="POST", path="/iban/check", tag="banking")
def check_iban(ctx: Context, p: IbanIn) -> IbanReport:
    return IbanReport(**iban_report(ctx.session, p.iban, name=p.name))


@command("transfer.candidates", "Unpaid invoices for a transfer: payee, IBAN (checked), amount, purpose", input=s.Empty,
         output=CandidateList, method="GET", path="/transfers/candidates", tag="banking")
def candidates(ctx: Context, p: s.Empty) -> CandidateList:
    from . import auth
    docs = [d for d in _open_invoices(ctx.session, None) if not ctx.user_id or d.space_id in auth.writable(ctx.session, ctx.user_id)]
    docs.sort(key=lambda d: (d.due_date is None, d.due_date or date.max))
    return CandidateList(items=[payment_data(ctx.session, d) for d in docs])


@command("transfer.create", "Create a SEPA credit transfer file (pain.001) for the online banking; nothing is sent",
         input=TransferIn, output=TransferOut, method="POST", path="/transfers", kind="write", tag="banking")
def create_transfer(ctx: Context, p: TransferIn) -> TransferOut:
    from .service import _doc, audit
    a = _acc(ctx, p.account_id, write=True)
    if not p.items:
        raise CommandError("No transfers.")
    if p.version not in ("09", "03"):
        raise CommandError("version: 09 or 03")
    warnings = []
    for i in p.items:
        problem = iban_problem(i.iban)
        if problem:
            raise CommandError(f"{i.name}: IBAN {i.iban}: {problem}")
        if not i.name.strip():
            raise CommandError("Every transfer needs a payee name.")
        warnings += [f"{i.name}: {w}" for w in iban_report(ctx.session, i.iban, correspondent=i.name)["warnings"] if "Ausländisches" not in w]
    if warnings and not p.accept_warnings:
        raise CommandError("Please check: " + " ".join(warnings), 409, code="needs_review", needs_review=True, warnings=warnings)
    execution = p.execution_date or date.today() + timedelta(days=1)
    items = [i.model_dump() for i in p.items]
    for n, i in enumerate(items, 1):
        i["end_to_end"] = f"DOCS-{(i.get('document_id') or uuid.uuid4().hex)[:8]}-{n}"
    xml, msg_id = pain001(a, items, execution, p.version, p.batch_booking, p.instant)
    total = sum(Decimal(str(i["amount"])) for i in items)
    b = TransferBatch(account_id=a.id, created_by=ctx.actor, execution_date=execution, version=f"pain.001.001.{p.version}",
                      items=items, total=total, filename=f"sammelueberweisung_{execution:%Y-%m-%d}_{msg_id[-6:]}.xml", xml=xml)
    ctx.session.add(b)
    ctx.session.flush()
    for i in items:
        if i.get("document_id"):
            d = _doc(ctx, i["document_id"])
            d.fields = {**(d.fields or {}), "transfer_prepared": execution.isoformat(), "transfer_file": b.filename}
    audit(ctx.session, ctx.actor, "transfer_file", None, {"file": b.filename, "count": len(items), "total": str(total), "warnings": warnings})
    return TransferOut(id=b.id, filename=b.filename, total=float(total), count=len(items), execution_date=execution, created_at=b.created_at, warnings=warnings)


@command("transfer.list", "Transfer files created so far", input=s.Empty, output=TransferList, method="GET", path="/transfers", tag="banking")
def list_transfers(ctx: Context, p: s.Empty) -> TransferList:
    rows = ctx.session.scalars(select(TransferBatch).order_by(TransferBatch.created_at.desc()).limit(50))
    return TransferList(items=[TransferOut(id=b.id, filename=b.filename, total=float(b.total), count=len(b.items), execution_date=b.execution_date,
                                           created_at=b.created_at) for b in rows if _visible(ctx, b.account_id)])


def _visible(ctx: Context, account_id: str) -> bool:
    try:
        _acc(ctx, account_id)
        return True
    except CommandError:
        return False


class PaymentOut(s.BaseModel):
    data: dict
    bookings: list[dict] = []


@command("document.payment", "Payment data of an invoice (payee, IBAN check, amount, purpose) and its linked bookings",
         input=s.IdIn, output=PaymentOut, method="GET", path="/documents/{id}/payment", tag="banking")
def document_payment(ctx: Context, p: s.IdIn) -> PaymentOut:
    from .service import _doc
    d = _doc(ctx, p.id, write=False)
    rows = []
    for lk in ctx.session.scalars(select(PaymentLink).where(PaymentLink.document_id == d.id, PaymentLink.state != "rejected")):
        t = ctx.session.get(Txn, lk.txn_id)
        rows.append({"link_id": lk.id, "state": lk.state, "date": t.booking_date.isoformat(), "amount": float(t.amount), "name": t.name,
                     "account_id": t.account_id, "reasons": lk.reasons})
    return PaymentOut(data=payment_data(ctx.session, d), bookings=rows)
