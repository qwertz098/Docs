"""Contracts and accounts (Kristian 2026-12-11: "verträge danach bauen"; accounts "so vereinfachen und in verträge
überführen"; "jedoch den verlauf lassen. gerade bei versicherungskonten (Rente) sinnvoll").

A contract gathers what belongs to it: its documents (found by contract number or IBAN in the text, or linked by
hand), a history of values taken from those documents (balance per statement, expected pension per pension
statement, remaining debt per annual loan statement, surrender value …) and its dates (end, notice). Nothing is
computed: every value comes from a document. Values read from document text are proposals a person confirms;
closing balances from statement files (CAMT, MT940) are exact and confirmed at once.

A bank account is a contract of kind "account"; its bookings (banking.py) serve only to match payments to receipts.
"""
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

KINDS = ("account", "loan", "pension", "insurance", "savings", "other")
LABELS = {  # what a value means, per kind; the first is the default
    "account": ["Kontostand"],
    "loan": ["Restschuld"],
    "pension": ["Voraussichtliche Rente", "Bisherige Anwartschaft", "Rückkaufswert"],
    "insurance": ["Rückkaufswert", "Beitrag"],
    "savings": ["Guthaben", "Depotwert"],
    "other": ["Wert"],
}
PATTERNS = [  # label, words before the amount (German statements)
    ("Kontostand", r"(?:neuer\s+)?(?:konto)?(?:stand|saldo)(?:\s+(?:per|zum|am)\s+[\d.]+)?"),
    ("Restschuld", r"(?:rest(?:schuld|darlehen|kapital)|darlehens(?:stand|saldo)|offene[rs]?\s+(?:darlehen|betrag))"),
    ("Voraussichtliche Rente", r"(?:voraussichtliche|zu\s+erwartende|garantierte)\s+(?:monatliche\s+)?(?:alters|regelalters|gesamt)?rente"),
    ("Bisherige Anwartschaft", r"(?:bisher\s+erreichte|derzeitige|aktuelle)\s+(?:rente|rentenanwartschaft|anwartschaft)|rente\s+wegen\s+voller\s+erwerbsminderung"),
    ("Rückkaufswert", r"r(?:ü|ue|u)ckkaufswert"),
    ("Guthaben", r"(?:vertrags)?guthaben|depotwert|kurswert\s+gesamt"),
]
_AMOUNT = r"[^\d\-\n]{0,40}?(-?\d{1,3}(?:\.\d{3})*,\d{2}|-?\d+,\d{2})\s*(?:€|eur)?"
_DATE = re.compile(r"(?:stand|per|zum|am|stichtag)\s*:?\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", re.IGNORECASE)


def _uuid() -> str:
    return str(uuid.uuid4())


class Contract(Base):
    __tablename__ = "contract"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str | None] = mapped_column(String(36), index=True)
    kind: Mapped[str] = mapped_column(String(12), default="other")
    name: Mapped[str] = mapped_column(String(160))
    provider: Mapped[str | None] = mapped_column(String(160))  # insurer, bank, pension fund
    number: Mapped[str | None] = mapped_column(String(80))  # contract, policy or account number
    iban: Mapped[str | None] = mapped_column(String(34))
    account_id: Mapped[str | None] = mapped_column(ForeignKey("bank_account.id", ondelete="SET NULL"))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # premium or rate
    currency: Mapped[str | None] = mapped_column(String(3))  # ISO 4217 of amount and values; empty: EUR
    interval: Mapped[str | None] = mapped_column(String(10))  # monthly | quarterly | yearly | once
    start: Mapped[date | None] = mapped_column(Date)
    end: Mapped[date | None] = mapped_column(Date)
    notice_until: Mapped[date | None] = mapped_column(Date)  # last day to give notice
    note: Mapped[str | None] = mapped_column(Text)
    remind_to: Mapped[list | None] = mapped_column(JSON)  # whom the deadline reminders reach (reminders.py); empty: the writers


class ContractValue(Base):
    __tablename__ = "contract_value"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    contract_id: Mapped[str] = mapped_column(ForeignKey("contract.id", ondelete="CASCADE"), index=True)
    at: Mapped[date] = mapped_column(Date)
    label: Mapped[str] = mapped_column(String(60))
    value: Mapped[Decimal] = mapped_column(Numeric(16, 2))
    document_id: Mapped[str | None] = mapped_column(String(36))
    state: Mapped[str] = mapped_column(String(10), default="proposed")  # proposed | confirmed | rejected
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    __table_args__ = (UniqueConstraint("contract_id", "at", "label", "document_id", name="uq_contract_value"),)


class ContractDoc(Base):
    """A document linked by hand (found ones need no row)."""
    __tablename__ = "contract_doc"
    contract_id: Mapped[str] = mapped_column(ForeignKey("contract.id", ondelete="CASCADE"), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)


# --- finding documents and values ------------------------------------------------------------------------------

def _keys(c: Contract) -> list[str]:
    keys = []
    if c.number and len(re.sub(r"\W", "", c.number)) >= 4:
        keys.append(re.sub(r"\W", "", c.number).lower())
    if c.iban:
        keys.append(c.iban.lower())
    return keys


def _squash(text: str) -> str:
    return re.sub(r"[\s\-./]", "", (text or "").lower())


def mentions(c: Contract, d: m.Document) -> bool:
    keys = _keys(c)
    if not keys:
        return False
    flat = _squash(d.text or "") + _squash(" ".join(str(v) for v in (d.fields or {}).values()))
    return any(k in flat for k in keys)


def documents_of(session, c: Contract) -> list[m.Document]:
    linked = {x for (x,) in session.execute(select(ContractDoc.document_id).where(ContractDoc.contract_id == c.id)).all()}
    if c.account_id:
        from .banking import PaymentLink, Txn
        linked |= {x for (x,) in session.execute(select(Txn.statement_doc_id).where(Txn.account_id == c.account_id, Txn.statement_doc_id.is_not(None))).all()}
        linked |= {x for (x,) in session.execute(select(PaymentLink.document_id).join(Txn).where(Txn.account_id == c.account_id, PaymentLink.state == "confirmed")).all()}
    from .auth import inbox_ids
    q = select(m.Document).where(m.Document.deleted_at.is_(None))
    if c.space_id:
        q = q.where(m.Document.space_id == c.space_id)
    if inbox := inbox_ids(session):  # letters in the shared inbox belong to nobody yet
        q = q.where(m.Document.space_id.is_(None) | m.Document.space_id.not_in(inbox))
    out = [d for d in session.scalars(q.order_by(m.Document.doc_date.desc().nulls_last(), m.Document.created_at.desc()))
           if d.id in linked or mentions(c, d)]
    return out


def _dec(t: str) -> Decimal:
    return Decimal(t.replace(".", "").replace(",", "."))


def values_in(c: Contract, d: m.Document) -> list[tuple[date, str, Decimal]]:
    """Values a statement of this contract shows; the date from "Stand/per/zum …" or the document date."""
    text = d.text or ""
    low = text.lower()
    when = None
    if (hit := _DATE.search(text)):
        try:
            when = date(int(hit.group(3)), int(hit.group(2)), int(hit.group(1)))
        except ValueError:
            when = None
    when = when or d.doc_date
    if when is None:
        return []
    wanted = LABELS.get(c.kind, LABELS["other"])
    out = []
    for label, words in PATTERNS:
        if label not in wanted:
            continue
        hit = re.search(words + _AMOUNT, low)
        if hit:
            out.append((when, label, _dec(hit.group(1))))
    return out


def propose_from(session, d: m.Document) -> int:
    """Called when a document is added or filed: values for every contract it mentions, as proposals."""
    n = 0
    from .auth import inbox_ids
    if d.space_id and d.space_id in inbox_ids(session):  # waits for its recipient; proposed once it is assigned
        return 0
    for c in session.scalars(select(Contract).where(Contract.space_id == d.space_id) if d.space_id else select(Contract)):
        if not mentions(c, d):
            continue
        for at, label, value in values_in(c, d):
            exists = session.scalar(select(ContractValue.id).where(ContractValue.contract_id == c.id, ContractValue.at == at, ContractValue.label == label))
            if exists is None:
                session.add(ContractValue(contract_id=c.id, at=at, label=label, value=value, document_id=d.id))
                n += 1
    session.flush()
    return n


def record_balance(session, account_id: str, at: date, value: Decimal, document_id: str | None) -> None:
    """A closing balance from a statement file: exact, so confirmed at once."""
    c = session.scalars(select(Contract).where(Contract.account_id == account_id)).first()
    if c is None:
        return
    row = session.scalars(select(ContractValue).where(ContractValue.contract_id == c.id, ContractValue.at == at, ContractValue.label == "Kontostand")).first()
    if row is None:
        session.add(ContractValue(contract_id=c.id, at=at, label="Kontostand", value=value, document_id=document_id, state="confirmed"))
    else:
        row.value, row.state = value, "confirmed"
    session.flush()


def ensure_for_account(session, acc) -> "Contract":
    c = session.scalars(select(Contract).where(Contract.account_id == acc.id)).first()
    if c is None:
        c = Contract(kind="account", name=acc.name, iban=acc.iban, account_id=acc.id, space_id=acc.space_id, currency=acc.currency or "EUR")
        session.add(c)
        session.flush()
    return c


def deadlines(session, today: date | None = None) -> list[tuple["Contract", str, date]]:
    today = today or date.today()
    out = []
    for c in session.scalars(select(Contract)):
        if c.notice_until and today <= c.notice_until <= today + timedelta(days=42):
            out.append((c, "Kündigungsfrist", c.notice_until))
        if c.end and today <= c.end <= today + timedelta(days=90):
            out.append((c, "Ende", c.end))
    return out


def daily(session) -> int:
    """Remind once per contract and date: notice period ending (6 weeks before) or contract ending (3 months before).
    The reminder is recorded (own table, S6) and committed before it is sent, so a failure never sends it twice."""
    from . import notify
    n = 0
    for c, what, when in deadlines(session):
        if session.get(m.ContractReminder, (c.id, what, when)) is not None:
            continue
        session.add(m.ContractReminder(contract_id=c.id, what=what, day=when, sent_at=datetime.now(timezone.utc)))
        session.commit()
        from .reminders import resolve
        people = resolve(session, c.remind_to, None, c.space_id) if c.remind_to else notify.recipients(session, c.space_id)
        key = "notice" if what == "Kündigungsfrist" else "end"  # the stored keys stay German (contract_reminder rows)

        def make(lang: str, c=c, key=key, when=when) -> "notify.Note":
            label = notify.text(key, lang)
            return notify.Note(subject=notify.text("contract", lang, label), url=f"{notify.base_url()}/accounts?contract={c.id}", lang=lang,
                               lines=[notify.text("contract_line", lang, c.name, c.provider or "", label, notify.fmt_date(when, lang))])
        notify.send(session, people, make)
        n += 1
    session.commit()
    return n


# --- commands -----------------------------------------------------------------------------------------------------

class ContractIn(s.BaseModel):
    id: str | None = None
    kind: str = s.Field("other", description="account | loan | pension | insurance | savings | other")
    name: str
    provider: str | None = None
    number: str | None = s.Field(None, description="Contract, policy or account number: documents mentioning it belong to the contract")
    iban: str | None = None
    amount: float | None = s.Field(None, description="Premium or rate")
    currency: str = s.Field("EUR", description="ISO 4217 currency of the premium and the values (an account: the account's currency)")
    interval: str | None = s.Field(None, description="monthly | quarterly | yearly | once")
    start: date | None = None
    end: date | None = None
    notice_until: date | None = s.Field(None, description="Last day to give notice")
    note: str | None = None
    space_id: str | None = None
    remind_to: list[dict] | None = s.Field(None, description='Whom the deadline reminders reach, as the "to" of a reminder; empty: '
                                                             'the people who may write in the space')


class ValueOut(s.BaseModel):
    id: str
    at: date
    label: str
    value: float
    state: str
    document_id: str | None = None


class ContractOut(ContractIn):
    id: str
    account_id: str | None = None
    latest: ValueOut | None = None
    history: list[ValueOut] = []
    proposals: int = 0
    documents: int = 0


class ContractList(s.BaseModel):
    items: list[ContractOut]
    labels: dict


class ContractDetail(ContractOut):
    docs: list[s.DocumentSummary] = []


class ValueDecideIn(s.BaseModel):
    id: str
    accept: bool


class ValueAddIn(s.BaseModel):
    id: str = s.Field(description="Contract id")
    at: date
    label: str
    value: float
    document_id: str | None = None


class LinkDocIn(s.BaseModel):
    id: str = s.Field(description="Contract id")
    document_id: str
    unlink: bool = False


def _get(ctx: Context, cid: str, write: bool = False) -> Contract:
    from . import auth
    c = ctx.session.get(Contract, cid)
    if c is None:
        raise CommandError("Contract not found.", 404)
    auth.require(ctx, c.space_id, write)
    return c


def _vout(v: ContractValue) -> ValueOut:
    return ValueOut(id=v.id, at=v.at, label=v.label, value=float(v.value), state=v.state, document_id=v.document_id)


def _out(session, c: Contract, with_docs: bool = False):
    vals = list(session.scalars(select(ContractValue).where(ContractValue.contract_id == c.id, ContractValue.state != "rejected").order_by(ContractValue.at)))
    confirmed = [v for v in vals if v.state == "confirmed"]
    docs = documents_of(session, c)
    base = dict(id=c.id, kind=c.kind, name=c.name, provider=c.provider, number=c.number, iban=c.iban, account_id=c.account_id,
                amount=float(c.amount) if c.amount is not None else None, currency=c.currency or "EUR", interval=c.interval, start=c.start, end=c.end,
                notice_until=c.notice_until, note=c.note, space_id=c.space_id, remind_to=c.remind_to or None, latest=_vout(confirmed[-1]) if confirmed else None,
                history=[_vout(v) for v in vals], proposals=sum(1 for v in vals if v.state == "proposed"), documents=len(docs))
    if with_docs:
        from .documents import summary
        return ContractDetail(**base, docs=[summary(d) for d in docs[:200]])
    return ContractOut(**base)


@command("contract.list", "Contracts and accounts with their latest value, history, proposals and documents", input=s.Empty,
         output=ContractList, method="GET", path="/contracts", tag="contracts")
def list_contracts(ctx: Context, p: s.Empty) -> ContractList:
    from . import auth
    from .banking import Account
    for acc in ctx.session.scalars(select(Account)):  # accounts became contracts
        ensure_for_account(ctx.session, acc)
    q = select(Contract).order_by(Contract.kind, Contract.name)
    if ctx.user_id:
        q = q.where(Contract.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    return ContractList(items=[_out(ctx.session, c) for c in ctx.session.scalars(q)], labels=LABELS)


@command("contract.get", "One contract with its history and documents", input=s.IdIn, output=ContractDetail, method="GET",
         path="/contracts/{id}", tag="contracts")
def get_contract(ctx: Context, p: s.IdIn) -> ContractDetail:
    return _out(ctx.session, _get(ctx, p.id), with_docs=True)


@command("contract.save", "Create or change a contract (kind, provider, number, IBAN, premium, dates)", input=ContractIn,
         output=ContractOut, method="POST", path="/contracts", kind="write", tag="contracts")
def save_contract(ctx: Context, p: ContractIn) -> ContractOut:
    from . import auth
    from . import i18n, money
    from .banking import iban_problem, norm_iban
    if p.kind not in KINDS:
        raise CommandError(f"kind: {', '.join(KINDS)}")
    if p.iban and iban_problem(p.iban):
        raise CommandError(i18n.bank("err_iban", ctx.lang, iban_problem(p.iban, ctx.lang)), code="bad_iban")
    currency = money.code(p.currency)
    if currency is None:
        raise CommandError(i18n.bank("err_currency", ctx.lang, p.currency.upper()), code="bad_currency")
    c = _get(ctx, p.id, write=True) if p.id else Contract(space_id=auth.owned_space(ctx, p.space_id))
    for k in ("kind", "name", "provider", "number", "interval", "start", "end", "notice_until", "note"):
        setattr(c, k, getattr(p, k) if not isinstance(getattr(p, k), str) else (getattr(p, k).strip() or None))
    c.name = (p.name or "").strip()[:160] or "Vertrag"
    c.iban = norm_iban(p.iban) or None
    c.amount = Decimal(str(p.amount)) if p.amount is not None else None
    if "currency" in p.model_fields_set or not c.currency:
        c.currency = currency
    if "remind_to" in p.model_fields_set:
        from .reminders import check_targets, normalize
        targets = normalize(p.remind_to)
        check_targets(ctx, targets, c.space_id)
        c.remind_to = targets or None
    ctx.session.add(c)
    ctx.session.flush()
    for d in documents_of(ctx.session, c)[:300]:  # values in documents that are already there
        propose_from(ctx.session, d)
    return _out(ctx.session, c)


@command("contract.delete", "Delete a contract (its documents stay)", input=s.IdIn, output=s.Ok, method="DELETE",
         path="/contracts/{id}", kind="propose", tag="contracts")
def delete_contract(ctx: Context, p: s.IdIn) -> s.Ok:
    ctx.session.delete(_get(ctx, p.id, write=True))
    return s.Ok()


@command("contract.value_decide", "Confirm or reject a value read from a document", input=ValueDecideIn, output=s.Ok,
         method="POST", path="/contract-values/{id}/decide", kind="write", tag="contracts")
def decide_value(ctx: Context, p: ValueDecideIn) -> s.Ok:
    v = ctx.session.get(ContractValue, p.id)
    if v is None:
        raise CommandError("Value not found.", 404)
    _get(ctx, v.contract_id, write=True)
    v.state = "confirmed" if p.accept else "rejected"
    return s.Ok()


@command("contract.value_add", "Add a value by hand (e.g. from a letter without text)", input=ValueAddIn, output=s.Ok,
         method="POST", path="/contracts/{id}/values", kind="write", tag="contracts")
def add_value(ctx: Context, p: ValueAddIn) -> s.Ok:
    _get(ctx, p.id, write=True)
    ctx.session.add(ContractValue(contract_id=p.id, at=p.at, label=p.label.strip()[:60] or "Wert", value=Decimal(str(p.value)),
                                  document_id=p.document_id, state="confirmed"))
    return s.Ok()


@command("contract.link", "Link a document to a contract by hand (or unlink)", input=LinkDocIn, output=s.Ok, method="POST",
         path="/contracts/{id}/documents", kind="write", tag="contracts")
def link_doc(ctx: Context, p: LinkDocIn) -> s.Ok:
    from .documents import _doc
    c = _get(ctx, p.id, write=True)
    d = _doc(ctx, p.document_id, write=False)
    row = ctx.session.get(ContractDoc, (c.id, d.id))
    if p.unlink and row is not None:
        ctx.session.delete(row)
    elif not p.unlink and row is None:
        ctx.session.add(ContractDoc(contract_id=c.id, document_id=d.id))
        ctx.session.flush()
        propose_from(ctx.session, d)
    return s.Ok()
