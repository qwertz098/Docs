"""Virtual accounts from bank statements, payments matched to invoices (always as proposals), SEPA credit transfer
files (pain.001), GiroCodes and Swiss QR-bills (Kristian 2026-12-11: "erst dateiformate, immer nur vorschlagen; ebenso
batch-überweisungsdateien generieren können"; "zusätzlich QR code pro vorgang bzw. neben der rechnung anzeigen";
"setze die Sachen, Banken, Internationalisierung und so weiter um").

Docs has no bank access: statements come as files (CAMT.053/052, MT940, CSV with a column mapping per account,
csvimport.py), transfer files go to the online banking by hand. IBANs of all IBAN countries are checked offline
(iban.py: format, check digits, national check digits, bank directory) and against the own history: a known payee
with a new IBAN, or a known IBAN under another name, is flagged ("Empfängerprüfung light"; the real Verification of
Payee is done by the bank). Accounts, bookings and invoices carry their currency (ISO 4217); SEPA files and the
GiroCode are euro only, the Swiss QR-bill takes CHF and EUR. Texts are made in the reader's language (i18n.BANK);
match reasons and warnings are kept as codes.
"""
import hashlib
import re
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func, or_, select
from sqlalchemy.orm import Mapped, mapped_column

from . import csvimport, i18n, money
from . import iban as ib
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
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
    csv_mapping: Mapped[dict | None] = mapped_column(JSON)  # the column mapping of this bank's CSV export (csvimport.py)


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


def iban_report(session, iban: str, name: str | None = None, correspondent: str | None = None, lang: str = "en",
                home: str | None = None) -> dict:
    """Formal check plus the own history: who was paid on this IBAN, and on which IBANs this payee was paid.
    home: the own country (region.py); an IBAN from elsewhere gets a note "abroad"."""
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
    names = sorted({n for (n,) in session.execute(select(Txn.name).where(Txn.iban == x, Txn.name.is_not(None))).all() if n})
    out["known_names"] = names[:10]
    who = correspondent or name
    if who:
        key = _fold(who)
        if names and not any(_similar(key, _fold(n)) for n in names):
            warn("warn_other_name", ", ".join(names[:3]), who)
        other = {i for (i, n) in session.execute(select(Txn.iban, Txn.name).where(Txn.iban.is_not(None), Txn.amount < 0)).all()
                 if n and i != x and _similar(key, _fold(n))}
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
        raise ValueError(i18n.bank("st_doctype", "en"))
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
            root = ET.fromstring(data)
            best = None
            for bal in (e for e in root.iter() if _local(e.tag) == "Bal"):
                if (_text(bal, "Tp", "CdOrPrtry", "Cd") or "") not in ("CLBD", "CLAV"):
                    continue
                amt_text = _text(bal, "Amt")
                if not amt_text:
                    continue
                amt = Decimal(amt_text)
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


def parse(data: bytes, filename: str, mapping: dict | None = None) -> tuple[str | None, list[dict], str, dict | None]:
    """(account IBAN, bookings, format, CSV mapping used). A CSV without mapping is read when its layout is recognised
    completely; otherwise ValueError csv_mapping (the person assigns the columns)."""
    low = filename.lower()
    head = data[:600].lstrip()
    if head.startswith(b"<") and (b"camt.05" in data[:2000] or b"BkToCstmr" in data[:3000]):
        acct, rows = parse_camt(data)
        return acct, rows, "camt", None
    if b":20:" in data[:400] or low.endswith((".sta", ".mt940", ".940")):
        acct, rows = parse_mt940(data)
        return acct, rows, "mt940", None
    if low.endswith((".csv", ".txt", ".tsv")) or b";" in data[:2000] or b"," in data[:2000]:
        used = csvimport.clean(mapping) if mapping else csvimport.detect(data)
        if used is None:
            raise ValueError(i18n.bank("csv_mapping", "en"))
        acct, rows = csvimport.parse(data, used)
        return acct, rows, "csv", used
    raise ValueError(i18n.bank("st_unknown", "en"))


def parse_local(data: bytes, filename: str, mapping: dict | None = None):
    """(account IBAN, rows, format, closing balance, CSV mapping used) of a statement file."""
    acct, rows, fmt, used = parse(data, filename, mapping)
    return acct, rows, fmt, closing_balance(data, fmt), used


def parse_checked(data: bytes, filename: str, mapping: dict | None = None):
    """Like parse_local, but in the sandbox when one is set up."""
    from . import sandbox
    return sandbox.statement(data, filename, mapping)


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


def encode_statement(acct, rows, fmt, bal, mapping=None) -> dict:
    return {"account": acct, "format": fmt, "rows": [{k: _enc(v) for k, v in r.items()} for r in rows],
            "balance": [_enc(bal[0]), _enc(bal[1])] if bal else None, "mapping": mapping}


def decode_statement(d: dict):
    rows = [{k: _dec_value(v) for k, v in r.items()} for r in d.get("rows") or []]
    bal = tuple(_dec_value(x) for x in d["balance"]) if d.get("balance") else None
    mapping = csvimport.clean(d["mapping"]) if d.get("mapping") else None
    return d.get("account"), rows, d.get("format"), bal, mapping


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
                        currency=money.code(r.get("currency"), acc.currency or "EUR") or acc.currency or "EUR", name=(r.get("name") or None) and r["name"][:140], iban=norm_iban(r.get("iban")) or None,
                        purpose=r.get("purpose"), reference=(r.get("reference") or None) and r["reference"][:140],
                        statement_doc_id=statement_doc_id, fingerprint=fp))
        new += 1
    session.flush()
    return new, dup


# --- matching (proposals only) ---------------------------------------------------------------------------------------

def _open_invoices(session, space_id: str | None) -> list[m.Document]:
    """Unpaid invoices (of one space); never those waiting in the shared inbox: they are nobody's to pay yet."""
    from .auth import inbox_ids
    q = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.amount.is_not(None),
                                 m.Document.tags.any(m.Tag.name == "unpaid"))
    if inbox := inbox_ids(session):
        q = q.where(m.Document.space_id.is_(None) | m.Document.space_id.not_in(inbox))
    if space_id:
        q = q.where(m.Document.space_id == space_id)
    return list(session.scalars(q).unique())


def score(t: Txn, d: m.Document) -> tuple[int, list[dict]]:
    """Points and reasons (codes with values; reason_text makes the text) for a booking paying an invoice."""
    if d.amount is None or abs(Decimal(t.amount)) != Decimal(d.amount).quantize(Decimal("0.01")):
        return 0, []
    if d.currency and t.currency and d.currency.upper() != t.currency.upper():
        return 0, []
    pts = 40
    why: list[dict] = [{"code": "amount"}]
    f = d.fields or {}
    purpose = re.sub(r"\s+", "", (t.purpose or "").lower())
    inv = str(f.get("invoice_number") or "").lower().replace(" ", "")
    if inv and len(inv) >= 3 and inv in purpose:
        pts += 40
        why.append({"code": "invoice", "args": [str(f["invoice_number"])]})
    ref = re.sub(r"\s+", "", str(f.get("payment_reference") or (f.get("payment_qr") or {}).get("reference") or "")).lower()
    if ref and len(ref) >= 5 and (ref in purpose or ref == re.sub(r"\s+", "", (t.reference or "").lower())):
        pts += 40
        why.append({"code": "reference", "args": [ref.upper()]})
    if f.get("iban") and t.iban and norm_iban(f["iban"]) == t.iban:
        pts += 30
        why.append({"code": "iban"})
    if d.correspondent and t.name and _similar(_fold(d.correspondent.name), _fold(t.name)):
        pts += 20
        why.append({"code": "name", "args": [t.name]})
    when = d.due_date or d.doc_date
    if when and -20 <= (t.booking_date - when).days <= 60:
        pts += 10
        why.append({"code": "date"})
    return pts, why


def reason_text(reasons: list, lang: str) -> list[str]:
    """Match reasons in the reader's language (older entries were stored as German text and stay as they are)."""
    out = []
    for r in reasons or []:
        if isinstance(r, dict) and ("reason_" + str(r.get("code"))) in i18n.BANK:
            out.append(i18n.bank("reason_" + r["code"], lang, *(r.get("args") or [])))
        else:
            out.append(str(r))
    return out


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
    from .documents import tag_document
    tag_document(ctx, s.TagChangeIn(id=d.id, add=["paid"], remove=["unpaid", "todo"], source="rule"))
    ctx.session.refresh(d)
    d.fields = {**(d.fields or {}), "paid_on": t.booking_date.isoformat(), "paid_by_booking": t.id}


# --- SEPA transfer file (pain.001) and GiroCode ------------------------------------------------------------------------

_SEPA_TRANSLIT: dict[str, str | int | None] = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "&": "+"}


def _sepa_text(t: str, n: int) -> str:
    """SEPA character set: letters, digits, / - ? : ( ) . , ' + and space; umlauts transliterated."""
    t = (t or "").translate(str.maketrans(_SEPA_TRANSLIT))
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
        purpose = _sepa_text(i.get("purpose") or "", 140)
        if purpose:  # Ustrd has at least one character (XSD); without a purpose there is no RmtInf
            sub(sub(tx, "RmtInf"), "Ustrd", purpose)
    ET.indent(root)
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
    return xml, msg_id


def girocode_payload(name: str, iban: str, amount: Decimal | float | None, purpose: str, bic: str | None = None) -> str:
    """EPC069-12 (GiroCode / EPC QR), version 002, UTF-8."""
    amt = f"EUR{Decimal(str(amount)):.2f}" if amount else ""
    return "\n".join(["BCD", "002", "1", "SCT", (bic or "").strip(), name.strip()[:70], norm_iban(iban), amt, "", "", purpose.strip()[:140]])


PAYEE_ADDRESS = ("payee_street", "payee_number", "payee_postal_code", "payee_town", "payee_country")


def payment_data(session, d: m.Document, lang: str = "en", home: str | None = None) -> dict:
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
           "qr_read": qr or None, "due_date": d.due_date.isoformat() if d.due_date else None, "prepared": f.get("transfer_prepared"),
           "girocode": currency == "EUR", "qrbill": currency in ("CHF", "EUR") and (iban or "")[:2] in ("CH", "LI"),
           "report": iban_report(session, iban, correspondent=name, lang=lang, home=home) if iban else None}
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


def _currency(ctx: Context, value: str | None) -> str:
    c = money.code(value)
    if c is None:
        raise CommandError(_t(ctx, "err_currency", (value or "").upper()), code="bad_currency")
    return c


class AccountIn(s.BaseModel):
    id: str | None = None
    name: str
    iban: str
    bic: str | None = None
    holder: str | None = s.Field(None, description="Account holder (debtor name in transfer files)")
    currency: str = s.Field("EUR", description="ISO 4217 currency of the account")
    space_id: str | None = None


class AccountOut(AccountIn):
    id: str
    balance: float | None = s.Field(None, description="Last known balance from a statement (None: no statement with a balance yet)")
    balance_date: date | None = None
    bookings: int
    unlinked: int
    proposals: int
    bank: dict | None = None
    csv_mapping: dict | None = s.Field(None, description="Column mapping of this bank's CSV export (remembered at the first import)")


class AccountList(s.BaseModel):
    items: list[AccountOut]
    blz_list: bool = s.Field(description="Bundesbank bank code list present (bank names, places, BIC for German IBANs)")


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
    currency: str = s.Field("EUR", description="SEPA transfers are in euro only")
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
    checked_with: list[str] = s.Field([], description="What the file was checked against before it was offered: structure (built in) "
                                                      "and the official XSD files an administrator put into DOCS_PAIN_XSD_DIR")


class TransferList(s.BaseModel):
    items: list[TransferOut]


class CandidateList(s.BaseModel):
    items: list[dict]


class MappingIn(s.BaseModel):
    id: str = s.Field(description="Account id")
    mapping: dict | None = s.Field(None, description="Column mapping (see banking.csv_presets); empty: forget it, the next CSV import asks again")


class CsvOptions(s.BaseModel):
    presets: list[dict]
    fields: list[str]
    date_formats: list[str]
    encodings: list[str]
    delimiters: list[str]


class Directory(s.BaseModel):
    source: str | None = s.Field(None, description="Where the bank directory comes from")
    iban_countries: list[str] = s.Field(description="Countries whose IBAN format (length, structure) is checked")
    bank_countries: list[str] = s.Field(description="Countries with a bank directory (bank name, BIC from the bank code)")
    national_check: list[str] = s.Field(description="Countries whose national check digits of the account number are checked")
    bundesbank_file: bool = s.Field(description="Bundesbank bank code file uploaded (wins for German IBANs, adds the place)")


def _acc(ctx: Context, account_id: str, write: bool = False) -> Account:
    from . import auth
    a = ctx.session.get(Account, account_id)
    if a is None:
        raise CommandError(_t(ctx, "err_account"), 404, code="account_not_found")
    auth.require(ctx, a.space_id, write)
    return a


def _acc_out(session, a: Account) -> AccountOut:
    from .contracts import Contract, ContractValue
    last = session.execute(select(ContractValue.value, ContractValue.at).join(Contract).where(
        Contract.account_id == a.id, ContractValue.state == "confirmed", ContractValue.label == "Kontostand").order_by(ContractValue.at.desc()).limit(1)).first()
    n = session.scalar(select(func.count()).select_from(Txn).where(Txn.account_id == a.id)) or 0
    unl = session.scalar(select(func.count()).select_from(Txn).where(Txn.account_id == a.id, Txn.status == "open")) or 0
    props = session.scalar(select(func.count()).select_from(PaymentLink).join(Txn).where(Txn.account_id == a.id, PaymentLink.state == "proposed")) or 0
    return AccountOut(id=a.id, name=a.name, iban=a.iban, bic=a.bic, holder=a.holder, currency=a.currency or "EUR", space_id=a.space_id,
                      balance=float(last[0]) if last else None, balance_date=last[1] if last else None,
                      bookings=n, unlinked=unl, proposals=props, bank=bank_of(a.iban), csv_mapping=a.csv_mapping)


@command("account.list", "Virtual bank accounts (from statements) with balance, open bookings and proposals", input=s.Empty,
         output=AccountList, method="GET", path="/accounts", tag="banking")
def list_accounts(ctx: Context, p: s.Empty) -> AccountList:
    from . import auth
    q = select(Account).order_by(Account.name)
    if ctx.user_id:
        q = q.where(Account.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    return AccountList(items=[_acc_out(ctx.session, a) for a in ctx.session.scalars(q)], blz_list=_blz_path().exists())


@command("account.save", "Create or change a virtual account (name, IBAN, BIC, holder, currency)", input=AccountIn, output=AccountOut,
         method="POST", path="/accounts", kind="write", tag="banking")
def save_account(ctx: Context, p: AccountIn) -> AccountOut:
    from . import auth
    problem = iban_problem(p.iban, ctx.lang)
    if problem:
        raise CommandError(_t(ctx, "err_iban", problem), code="bad_iban")
    currency = _currency(ctx, p.currency)
    a = _acc(ctx, p.id, write=True) if p.id else Account(space_id=auth.owned_space(ctx, p.space_id))
    a.name, a.iban, a.holder = p.name.strip()[:120], norm_iban(p.iban), (p.holder or "").strip()[:70] or None
    a.currency = currency
    a.bic = (p.bic or "").strip().upper() or ((bank_of(a.iban) or {}).get("bic"))
    ctx.session.add(a)
    ctx.session.flush()
    from . import contracts
    c = contracts.ensure_for_account(ctx.session, a)
    c.name, c.currency = a.name, a.currency
    return _acc_out(ctx.session, a)


@command("account.delete", "Delete a virtual account with its bookings (the statement files stay)", input=s.IdIn, output=s.Ok,
         method="DELETE", path="/accounts/{id}", kind="propose", tag="banking")
def delete_account(ctx: Context, p: s.IdIn) -> s.Ok:
    ctx.session.delete(_acc(ctx, p.id, write=True))
    return s.Ok()


@command("account.csv_mapping", "Set or forget the CSV column mapping of an account (empty: the next CSV import asks again)",
         input=MappingIn, output=AccountOut, method="POST", path="/accounts/{id}/csv-mapping", kind="write", tag="banking")
def set_csv_mapping(ctx: Context, p: MappingIn) -> AccountOut:
    a = _acc(ctx, p.id, write=True)
    a.csv_mapping = csvimport.clean(p.mapping) if p.mapping else None
    ctx.session.flush()
    return _acc_out(ctx.session, a)


@command("banking.csv_presets", "CSV import: presets of common European exports, fields, date formats, encodings, delimiters",
         input=s.Empty, output=CsvOptions, method="GET", path="/banking/csv-presets", tag="banking")
def csv_presets(ctx: Context, p: s.Empty) -> CsvOptions:
    return CsvOptions(presets=csvimport.presets(), fields=list(csvimport.FIELDS), date_formats=list(csvimport.DATE_FORMATS),
                      encodings=list(csvimport.ENCODINGS), delimiters=list(csvimport.DELIMITERS))


@command("banking.directory", "What the offline IBAN check knows: IBAN countries, bank directories, national check digits",
         input=s.Empty, output=Directory, method="GET", path="/banking/directory", tag="banking")
def directory(ctx: Context, p: s.Empty) -> Directory:
    return Directory(**ib.coverage())


def _txn_out(session, t: Txn, lang: str = "en") -> TxnOut:
    links = []
    for lk in session.scalars(select(PaymentLink).where(PaymentLink.txn_id == t.id, PaymentLink.state != "rejected")):
        d = session.get(m.Document, lk.document_id)
        links.append({"id": lk.id, "state": lk.state, "score": lk.score, "reasons": reason_text(lk.reasons, lang), "document_id": lk.document_id,
                      "title": d.title if d else "?", "amount": float(d.amount) if d and d.amount is not None else None,
                      "currency": (d.currency if d else None) or "EUR"})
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
    return TxnList(total=total, items=[_txn_out(ctx.session, t, ctx.lang) for t in rows])


@command("payment.decide", "Confirm or reject a proposed payment for an invoice (confirm: the invoice becomes paid)",
         input=DecideIn, output=s.Ok, method="POST", path="/payments/{id}/decide", kind="write", tag="banking")
def decide(ctx: Context, p: DecideIn) -> s.Ok:
    from .documents import _doc
    from .auditlog import audit
    lk = ctx.session.get(PaymentLink, p.id)
    if lk is None or lk.state != "proposed":
        raise CommandError(_t(ctx, "err_proposal"), 404, code="proposal_not_found")
    t = ctx.session.get(Txn, lk.txn_id)
    if t is None:
        raise CommandError(_t(ctx, "err_proposal"), 404, code="proposal_not_found")
    acc = _acc(ctx, t.account_id, write=True)
    d = _doc(ctx, lk.document_id)
    lk.state, lk.decided_by = ("confirmed" if p.accept else "rejected"), ctx.actor
    if p.accept:
        t.status = "linked"
        _mark_paid(ctx, d, t)
    audit(ctx.session, ctx.actor, "payment_" + lk.state, d.id, {"booking": t.id, "amount": str(t.amount), "date": t.booking_date.isoformat()})
    if not p.accept:
        propose(ctx.session, acc)
    return s.Ok()


@command("payment.link", "Link a booking to a document by hand (receipt, invoice); an unpaid invoice becomes paid",
         input=LinkIn, output=s.Ok, method="POST", path="/bookings/{id}/link", kind="write", tag="banking")
def link(ctx: Context, p: LinkIn) -> s.Ok:
    from .documents import _doc
    from .auditlog import audit
    t = ctx.session.get(Txn, p.id)
    if t is None:
        raise CommandError(_t(ctx, "err_booking"), 404, code="booking_not_found")
    _acc(ctx, t.account_id, write=True)
    d = _doc(ctx, p.document_id)
    for old in ctx.session.scalars(select(PaymentLink).where(PaymentLink.txn_id == t.id, PaymentLink.state == "proposed")):
        old.state = "rejected"
    ctx.session.add(PaymentLink(txn_id=t.id, document_id=d.id, state="confirmed", score=100, reasons=[{"code": "manual"}], decided_by=ctx.actor))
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
        raise CommandError(_t(ctx, "err_booking"), 404, code="booking_not_found")
    _acc(ctx, t.account_id, write=True)
    t.status = "ignored" if t.status == "open" else "open"
    return s.Ok()


class IbanReport(s.BaseModel):
    iban: str
    ok: bool
    problem: str | None = None
    problem_code: str | None = s.Field(None, description="format | country | length | check | bban | national")
    country: str | None = None
    bank: dict | None = None
    national_check: bool = s.Field(False, description="The national check digits of this country were checked too")
    known_names: list[str] = s.Field([], description="Names this IBAN was paid to or received from (own statements)")
    warnings: list[str] = []
    warning_codes: list[str] = []


@command("iban.check", "Check an IBAN offline: format and check digits of all IBAN countries, national check digits, bank "
         "(directory; Bundesbank file for DE), and the own payment history", input=IbanIn, output=IbanReport, method="POST",
         path="/iban/check", tag="banking")
def check_iban(ctx: Context, p: IbanIn) -> IbanReport:
    return IbanReport(**iban_report(ctx.session, p.iban, name=p.name, lang=ctx.lang, home=_home(ctx)))


@command("transfer.candidates", "Unpaid invoices for a transfer: payee, IBAN (checked), amount, currency, purpose", input=s.Empty,
         output=CandidateList, method="GET", path="/transfers/candidates", tag="banking")
def candidates(ctx: Context, p: s.Empty) -> CandidateList:
    from . import auth
    docs = [d for d in _open_invoices(ctx.session, None) if not ctx.user_id or d.space_id in auth.writable(ctx.session, ctx.user_id)]
    docs.sort(key=lambda d: (d.due_date is None, d.due_date or date.max))
    home = _home(ctx)
    return CandidateList(items=[payment_data(ctx.session, d, ctx.lang, home) for d in docs])


@command("transfer.create", "Create a SEPA credit transfer file (pain.001, euro only) for the online banking; nothing is sent",
         input=TransferIn, output=TransferOut, method="POST", path="/transfers", kind="write", tag="banking")
def create_transfer(ctx: Context, p: TransferIn) -> TransferOut:
    from .documents import _doc
    from .auditlog import audit
    a = _acc(ctx, p.account_id, write=True)
    if not p.items:
        raise CommandError(_t(ctx, "err_no_transfers"), code="no_transfers")
    if p.version not in ("09", "03"):
        raise CommandError(_t(ctx, "err_version"), code="bad_version")
    if (a.currency or "EUR") != "EUR":
        raise CommandError(_t(ctx, "err_sepa_account", a.name, a.currency), code="not_euro")
    warnings = []
    for i in p.items:
        cur = (i.currency or "EUR").upper()
        if cur == "EUR" and i.document_id:
            d = ctx.session.get(m.Document, i.document_id)
            cur = ((d.currency if d else None) or "EUR").upper()
        if cur != "EUR":
            raise CommandError(_t(ctx, "err_sepa_item", i.name, cur), code="not_euro")
        problem = iban_problem(i.iban, ctx.lang)
        if problem:
            raise CommandError(_t(ctx, "err_item_iban", i.name, i.iban, problem), code="bad_iban")
        if not i.name.strip():
            raise CommandError(_t(ctx, "err_payee"), code="no_payee_name")
        rep = iban_report(ctx.session, i.iban, correspondent=i.name, lang=ctx.lang)
        codes = rep.get("warning_codes") or []
        warnings += [f"{i.name}: {w}" for n, w in enumerate(rep["warnings"]) if (codes[n] if n < len(codes) else None) != "warn_foreign"]
    if warnings and not p.accept_warnings:
        raise CommandError("Please check: " + " ".join(warnings), 409, code="needs_review", needs_review=True, warnings=warnings)
    execution = p.execution_date or date.today() + timedelta(days=1)
    items = [i.model_dump() for i in p.items]
    for n, item in enumerate(items, 1):
        item["end_to_end"] = f"DOCS-{(item.get('document_id') or uuid.uuid4().hex)[:8]}-{n}"
    xml, msg_id = pain001(a, items, execution, p.version, p.batch_booking, p.instant)
    from . import pain_check
    report = pain_check.validate(xml, p.version, p.instant)
    if not report.ok:  # never offer a file the bank would refuse; this is a bug in Docs or an unusual name
        import logging
        logging.getLogger("docs.banking").warning("pain.001 check failed: %s", report.errors)
        raise CommandError(_t(ctx, "err_pain_invalid", "; ".join(report.errors[:3])), 422, code="pain_invalid", errors=report.errors[:20])
    total = sum(Decimal(str(item["amount"])) for item in items)
    b = TransferBatch(account_id=a.id, created_by=ctx.actor, execution_date=execution, version=f"pain.001.001.{p.version}",
                      items=items, total=total, filename=f"sammelueberweisung_{execution:%Y-%m-%d}_{msg_id[-6:]}.xml", xml=xml)
    ctx.session.add(b)
    ctx.session.flush()
    for item in items:
        if item.get("document_id"):
            d = _doc(ctx, item["document_id"])
            d.fields = {**(d.fields or {}), "transfer_prepared": execution.isoformat(), "transfer_file": b.filename}
    audit(ctx.session, ctx.actor, "transfer_file", None, {"file": b.filename, "count": len(items), "total": str(total), "warnings": warnings})
    return TransferOut(id=b.id, filename=b.filename, total=float(total), count=len(items), execution_date=execution, created_at=b.created_at, warnings=warnings,
                       checked_with=report.checked_with)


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


def _payment_out(ctx: Context, d: m.Document) -> PaymentOut:
    rows = []
    for lk in ctx.session.scalars(select(PaymentLink).where(PaymentLink.document_id == d.id, PaymentLink.state != "rejected")):
        t = ctx.session.get(Txn, lk.txn_id)
        if t is None:
            continue
        rows.append({"link_id": lk.id, "state": lk.state, "date": t.booking_date.isoformat(), "amount": float(t.amount), "currency": t.currency,
                     "name": t.name, "account_id": t.account_id, "reasons": reason_text(lk.reasons, ctx.lang)})
    return PaymentOut(data=payment_data(ctx.session, d, ctx.lang, _home(ctx)), bookings=rows)


@command("document.payment", "Payment data of an invoice (payee, IBAN check, amount, currency, purpose, QR-bill address) and its "
         "linked bookings", input=s.IdIn, output=PaymentOut, method="GET", path="/documents/{id}/payment", tag="banking")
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


@command("document.payee", "Payee address and payment reference of an invoice (for the Swiss QR-bill and matching)",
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
        d.amount = float(str(codes[0]["amount"]))  # the column is Numeric(14, 2), typed float like workflows._num
    if codes and not d.currency and codes[0].get("currency"):
        d.currency = codes[0]["currency"]
    ctx.session.flush()
    return _payment_out(ctx, d)
