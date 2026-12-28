"""Links by cited reference numbers (decision 2026-12-28, item 7: „Verknüpfen über zitierte Bezugsnummern"): a payment
reminder names the invoice number of an invoice, a reply names „Ihr Zeichen" of a letter, a note names an ASN. When a
document's text cites a number that another document of the same space has as its own number, Docs proposes the link
„refers to" (a DocLink of kind `refers_to`, shown on both documents; reply.links). A person accepts or declines it;
a declined pair is never proposed again. No AI: rules only.

A document's own numbers (`own_numbers`): its invoice number (applied, or recognised and still a suggestion, or from
the electronic invoice), the values of the custom fields of type text of its space, and its ASN. Each is kept
normalised (letters and digits only, case folded) in `doc_number`, derived data rebuilt from the documents.

What a text cites (`cited`): a number after a label – invoice, customer, contract, order, case or file reference
(„Ihr Zeichen", „Aktenzeichen", „Kundennummer", „Bestellnummer" and the same in the app's other languages) – and
an ASN in the form of a label of one of the number ranges („ASN 00123"). Without a label only a token with both letters
and digits of at least MIN_FREE characters counts („RE-2025-0042"), never a plain number (dates, postal codes, amounts).

Both directions: a new citing document finds the owner through `doc_number`; a new owner finds the documents citing
its number through the full text (search.ranked, a phrase) and a check of the label. Documents whose text, fields or
ASN changed are marked (`dirty`, called by search.index) and looked at again by the background job `backfill`, which
also does every document once after an update (no row in `ref_scan`).
"""
import re
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, delete, exists, or_, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

KIND = "refers_to"  # DocLink kind: the citing document refers to the owner of the number
MIN_LABELED, MIN_FREE = 4, 6  # normalised length of a cited number after a label, and without one
MAX_TEXT = 200_000  # characters of a text looked at
MAX_NUMBERS = 30  # own numbers of a document
MAX_LINKS = 10  # suggestions from one document
MAX_VALUE = 80


def _now() -> datetime:
    return datetime.now(timezone.utc)


class DocNumber(Base):
    """A document's own number, normalised (`norm`), for the look-up of cited numbers within a space."""
    __tablename__ = "doc_number"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    value: Mapped[str] = mapped_column(String(MAX_VALUE), primary_key=True)
    space_id: Mapped[str | None] = mapped_column(String(36))
    what: Mapped[str] = mapped_column(String(100))  # invoice_number | asn | field:<name>
    shown: Mapped[str] = mapped_column(String(MAX_VALUE))  # as written on the document
    weak: Mapped[bool | None] = mapped_column(Boolean)  # only recognised, not applied: a reminder's text names it too
    __table_args__ = (Index("ix_doc_number_value", "space_id", "value"),)


class RefScan(Base):
    """A document whose numbers and citations were looked at (no row: to do; search.index removes it on a change)."""
    __tablename__ = "ref_scan"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class LinkSuggestion(Base):
    """A proposed „refers to" link: `document_id` cites `ref`, the own number (`what`) of `target_id`. Declined ones stay
    (status `declined`), so the pair is not proposed again; accepted ones become a DocLink and go."""
    __tablename__ = "link_suggestion"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    target_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True, index=True)
    ref: Mapped[str] = mapped_column(String(MAX_VALUE))
    what: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(10), default="open")  # open | declined
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    decided_by: Mapped[str | None] = mapped_column(String(160))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --- numbers -------------------------------------------------------------------------------------------------------

def norm(value: str) -> str:
    """Letters and digits only, case folded: „RE-2025/0042", „re 2025 0042" and „RE20250042" are the same number."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKC", str(value or "")).casefold() if c.isalnum())[:MAX_VALUE]


def _asn_key(range_id: str | None, n: int) -> str:
    return f"asn{(range_id or '')[:36]}n{n}"[:MAX_VALUE]


def own_numbers(session, d: m.Document) -> dict[str, tuple[str, str, bool]]:
    """norm → (what, as written, weak): the document's invoice number, its custom text field values and its ASN. An
    invoice number that is only a recognition's suggestion is weak unless the document is (or is suggested as) an invoice
    or credit note: a payment reminder's text names „Rechnungsnummer …“ too, so it neither stops that document from
    citing the number nor competes with a document that has it."""
    from . import einvoice_docs
    from .fields import FieldDef, FieldValue
    out: dict[str, tuple[str, str, bool]] = {}

    def put(what: str, value, weak: bool = False) -> None:
        shown = " ".join(str(value or "").split())[:MAX_VALUE]
        n = norm(shown)
        if len(n) >= MIN_LABELED and any(c.isdigit() for c in n) and len(out) < MAX_NUMBERS:
            out.setdefault(n, (what, shown, weak))
    put("invoice_number", (d.fields or {}).get("invoice_number"))
    put("invoice_number", (einvoice_docs.of(d) or {}).get("number"))
    sug = (d.suggestions or {}).get("invoice_number")
    typ = (d.suggestions or {}).get("doc_type")
    code = d.doc_type.code if d.doc_type is not None else (typ.get("value") if isinstance(typ, dict) else None)
    put("invoice_number", sug.get("value") if isinstance(sug, dict) else None, weak=code not in ("invoice", "credit_note"))
    rows = session.execute(select(FieldDef.name, FieldValue.v_text).join(FieldDef, FieldDef.id == FieldValue.field_id)
                           .where(FieldValue.document_id == d.id, FieldDef.type == "text", FieldDef.space_id == d.space_id)).all()
    for name, v in rows:
        put(f"field:{name}"[:100], v)
    if d.asn is not None:
        from . import paper
        out[_asn_key(d.asn_range_id, d.asn)] = ("asn", paper.label_of(session, d) or str(d.asn), False)
    return out


# a number after a label (with a digit; dots, slashes and dashes inside, digit groups after a blank: „RE 2025 0042"), and the labels
_NUMBER = r"\s*+(?:[:#]|n[°º]\.?|no\.?|nr\.?)?\s*+((?:[A-Za-z]{1,5} (?=\d))?(?=[\w\-/.]{0,12}\d)[A-Za-z0-9][A-Za-z0-9\-/.]{1,38}[A-Za-z0-9](?: \d{2,12}){0,4})"
LABELS = {
    "invoice_number": r"rechnungs?[- ]?(?:nr\.?|nummer)|re\.?[- ]?nr\.?|beleg[- ]?(?:nr\.?|nummer)|invoice\s*+(?:no\.?|number|#)?|"
                      r"(?:n[°º]|num[ée]ro)\s*+(?:de\s+)?facture|facture|n[úu]mero\s+de\s+factura|factura|(?:numero\s+)?fattura|发票(?:号码|编号)|請求書番号",
    "customer_number": r"kunden[- ]?(?:nummer|nr\.?)|kd\.?[- ]?nr\.?|customer\s+(?:no\.?|number|id)|account\s+(?:no\.?|number)|"
                       r"(?:n[°º]|num[ée]ro)\s+(?:de\s+)?client|n[úu]mero\s+de\s+cliente|codice\s+cliente|客户(?:编号|号)|お客様番号|顧客番号",
    "contract_number": r"vertrags[- ]?(?:nummer|nr\.?)|versicherungs(?:schein)?[- ]?(?:nummer|nr\.?)|polic(?:en|y)[- ]?(?:nummer|nr\.?|no\.?|number)|"
                       r"contract\s+(?:no\.?|number)|num[ée]ro\s+de\s+contrat|n[úu]mero\s+de\s+(?:contrato|p[óo]liza)|numero\s+(?:di\s+)?(?:contratto|polizza)|合同编号|契約番号",
    "order_number": r"bestell[- ]?(?:nummer|nr\.?)|auftrags?[- ]?(?:nummer|nr\.?)|order\s+(?:no\.?|number|#)|purchase\s+order|po\s+(?:no\.?|number)|"
                    r"(?:n[°º]|num[ée]ro)\s+de\s+commande|n[úu]mero\s+de\s+pedido|numero\s+(?:d['’]\s*)?ordine|订单(?:号|编号)|注文番号",
    "case_number": r"aktenzeichen|az\.|gesch(?:ä|ae)ftszeichen|ihr(?:e)?\s+zeichen|unser(?:e)?\s+zeichen|ihre?\s+nachricht\s+vom|"
                   r"vorgangs[- ]?(?:nummer|nr\.?)|fall[- ]?(?:nummer|nr\.?)|ticket[- ]?(?:nummer|nr\.?|no\.?)?|schaden[- ]?(?:nummer|nr\.?)|"
                   r"our\s+ref(?:erence)?\.?|your\s+ref(?:erence)?\.?|reference|ref\.|case\s+(?:no\.?|number)|r[ée]f[ée]rence|v/r[ée]f\.?|"
                   r"n/r[ée]f\.?|referencia|riferimento|rif\.|档案编号|整理番号",
}
_LABELED = re.compile(r"(?<!\w)(?:" + "|".join(f"(?P<{k}>{v})" for k, v in LABELS.items()) + ")" + _NUMBER, re.I)
_FREE = re.compile(r"(?<![\w\-/.])((?=[A-Za-z0-9\-/.]*[A-Za-z])(?=[A-Za-z0-9\-/.]*\d)[A-Za-z0-9][A-Za-z0-9\-/.]{4,38}[A-Za-z0-9])(?![\w])")
_DATEISH = re.compile(r"^\d{1,4}[./-]\d{1,2}[./-]\d{1,4}$")


def cited(session, text: str, space_id: str | None) -> dict[str, tuple[str, str]]:
    """norm → (label kind or "free" or "asn", as written) of the numbers the text names."""
    t = (text or "")[:MAX_TEXT]
    out: dict[str, tuple[str, str]] = {}
    for mm in _LABELED.finditer(t):
        raw = mm.group(len(LABELS) + 1).rstrip("./-")
        kind = next((k for k in LABELS if mm.group(k)), "reference")
        for one in dict.fromkeys([raw, raw.split(" ", 1)[-1]]):  # „AZ 12/345": with and without the letters before
            n = norm(one)
            if len(n) >= MIN_LABELED and not _DATEISH.match(one):
                out.setdefault(n, (kind, one))
    for mm in _FREE.finditer(t):
        raw = mm.group(1).rstrip("./-")
        n = norm(raw)
        if len(n) >= MIN_FREE and not _DATEISH.match(raw):
            out.setdefault(n, ("free", raw))
    from . import paper
    for r in paper.all_ranges(session):
        if r.space_id and space_id and r.space_id != space_id or not r.prefix:
            continue
        for mm in re.finditer(rf"(?<!\w){re.escape(r.prefix)}\s*[:#/.-]?\s*0*(\d{{1,9}})(?!\d)", t, re.I):
            out.setdefault(_asn_key(r.id, int(mm.group(1))), ("asn", mm.group(0)))
    return out


# --- finding and proposing -----------------------------------------------------------------------------------------

def _linked(session, a: str, b: str) -> bool:
    from .reply import DocLink
    return bool(session.scalar(select(exists().where(or_((DocLink.document_id == a) & (DocLink.target_id == b),
                                                         (DocLink.document_id == b) & (DocLink.target_id == a))))))


def _propose(session, citing: m.Document, target_id: str, ref: str, what: str) -> bool:
    if target_id == citing.id or _linked(session, citing.id, target_id):
        return False
    if session.get(LinkSuggestion, (citing.id, target_id)) is not None or session.get(LinkSuggestion, (target_id, citing.id)) is not None:
        return False
    session.add(LinkSuggestion(document_id=citing.id, target_id=target_id, ref=ref[:MAX_VALUE], what=what[:100]))
    return True


def refresh(session, d: m.Document) -> int:
    """Look at one document again: its own numbers (kept in doc_number), the documents it cites and – for numbers it
    did not have before – the documents that cite it. Returns how many links were proposed."""
    from . import search
    if d.deleted_at is not None or d.owner_app != "docs":
        session.execute(delete(DocNumber).where(DocNumber.document_id == d.id))
        _done(session, d.id)
        return 0
    mine = own_numbers(session, d)
    before = {r.value for r in session.scalars(select(DocNumber).where(DocNumber.document_id == d.id))}
    session.execute(delete(DocNumber).where(DocNumber.document_id == d.id))
    for value, (what, shown, weak) in mine.items():
        session.add(DocNumber(document_id=d.id, value=value, space_id=d.space_id, what=what, shown=shown, weak=weak or None))
    session.flush()
    made = 0
    strong = {k for k, v in mine.items() if not v[2]}
    names = {k: v for k, v in cited(session, d.text or "", d.space_id).items() if k not in strong}
    if names:
        O = m.Document
        hits = session.execute(select(DocNumber.document_id, DocNumber.value, DocNumber.what, DocNumber.weak)
                               .join(O, O.id == DocNumber.document_id)
                               .where(DocNumber.value.in_(list(names)[:500]), DocNumber.document_id != d.id,
                                      DocNumber.space_id.is_not_distinct_from(d.space_id), O.deleted_at.is_(None))).all()
        firm = {value for _, value, _, weak in hits if not weak}
        for target, value, what, weak in hits:
            if made >= MAX_LINKS:
                break
            kind, raw = names[value]
            if (kind == "free" and what == "asn") or (weak and (value in firm or value in mine)):
                continue  # a recognised number only where no document has it set, and not one the citing text has too
            made += _propose(session, d, target, raw, what)
    for value in [v for v in mine if v not in before and not v.startswith("asn")]:
        what, shown, weak = mine[value]
        base = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.id != d.id, m.Document.owner_app == "docs",
                                        m.Document.space_id.is_not_distinct_from(d.space_id))
        phrase = '"' + " ".join(re.findall(r"[^\W_]+", shown)) + '"'
        for other_id in search.ranked(session, base, phrase, 20):
            other = session.get(m.Document, other_id)
            if other is None or value not in cited(session, other.text or "", other.space_id):
                continue
            theirs = own_numbers(session, other).get(value)
            if theirs is not None and (not theirs[2] or weak):
                continue  # the other document has the number as its own (both only recognised: neither cites the other)
            made += _propose(session, other, d.id, shown, what)
    _done(session, d.id)
    session.flush()
    return made


def _done(session, doc_id: str) -> None:
    if session.get(RefScan, doc_id) is None:
        session.add(RefScan(document_id=doc_id))


def dirty(session, ids: list[str]) -> None:
    """These documents changed (search.index): their numbers and citations are looked at again by the job."""
    if ids:
        session.execute(delete(RefScan).where(RefScan.document_id.in_(ids)))


def backfill(session, limit: int = 500, seconds: float = 20.0) -> int:
    """Background job: every document without a ref_scan row (new, changed, or all after the update that brought this),
    oldest first, at most `limit` or about `seconds`; commits every 50."""
    import time
    end = time.monotonic() + seconds
    D = m.Document
    ids = list(session.scalars(select(D.id).where(~exists().where(RefScan.document_id == D.id)).order_by(D.created_at, D.id).limit(limit)))
    for n, doc_id in enumerate(ids, 1):
        d = session.get(D, doc_id)
        if d is not None:
            refresh(session, d)
        if n % 50 == 0:
            session.commit()
            if time.monotonic() > end:
                return n
    session.commit()
    return len(ids)


# --- reading and deciding ------------------------------------------------------------------------------------------

def suggested(ctx: Context, d: m.Document, readable) -> list[dict]:
    """The open suggestions of a document, both ways, with documents the reader may read."""
    rows = ctx.session.scalars(select(LinkSuggestion).where(LinkSuggestion.status == "open",
                                                            or_(LinkSuggestion.document_id == d.id, LinkSuggestion.target_id == d.id)))
    out = []
    for r in rows:
        other_id = r.target_id if r.document_id == d.id else r.document_id
        o = ctx.session.get(m.Document, other_id)
        if o is None or o.deleted_at is not None or not readable(o):
            continue
        out.append({"kind": KIND if r.document_id == d.id else "referred_by", "id": o.id, "title": o.title,
                    "doc_date": o.doc_date.isoformat() if o.doc_date else None, "ref": r.ref, "what": r.what})
    return out


class DecideIn(s.BaseModel):
    id: str = s.Field(description="The document")
    other_id: str = s.Field(description="The other document of the suggestion (either side)")
    accept: bool = s.Field(description="True: link them („refers to“); False: decline, it is not proposed again")


@command("document.link_decide", "Accept or decline a suggested „refers to“ link (a cited invoice, order, customer or file number, "
         "or an ASN, of another document of the same space)", input=DecideIn, output=s.Ok, method="POST",
         path="/documents/{id}/link-suggestions", kind="write")
def decide(ctx: Context, p: DecideIn) -> s.Ok:
    from .auditlog import audit
    from .documents import _doc
    from .reply import DocLink
    d = _doc(ctx, p.id)
    _doc(ctx, p.other_id, write=False)
    row = ctx.session.get(LinkSuggestion, (d.id, p.other_id)) or ctx.session.get(LinkSuggestion, (p.other_id, d.id))
    if row is None or row.status != "open":
        raise CommandError("There is no such suggestion (any more).", 404, code="not_found")
    if p.accept:
        if not _linked(ctx.session, row.document_id, row.target_id):
            ctx.session.add(DocLink(document_id=row.document_id, target_id=row.target_id, kind=KIND))
        ctx.session.delete(row)
    else:
        row.status, row.decided_by, row.decided_at = "declined", ctx.actor[:160], _now()
    audit(ctx.session, ctx.actor, "link_accept" if p.accept else "link_decline", row.document_id,
          {"target": row.target_id, "ref": row.ref, "via": ctx.via})
    ctx.session.flush()
    return s.Ok()


class UnlinkIn(s.BaseModel):
    id: str = s.Field(description="The document")
    other_id: str = s.Field(description="The document it refers to, or that refers to it")


@command("document.unlink", "Remove a „refers to“ link between two documents (it is not proposed again)", input=UnlinkIn, output=s.Ok,
         method="POST", path="/documents/{id}/unlink", kind="write")
def unlink(ctx: Context, p: UnlinkIn) -> s.Ok:
    from .auditlog import audit
    from .documents import _doc
    from .reply import DocLink
    d = _doc(ctx, p.id)
    _doc(ctx, p.other_id, write=False)
    gone = 0
    for a, b in ((d.id, p.other_id), (p.other_id, d.id)):
        link = ctx.session.get(DocLink, (a, b, KIND))
        if link is not None:
            ctx.session.delete(link)
            if ctx.session.get(LinkSuggestion, (a, b)) is None:
                ctx.session.add(LinkSuggestion(document_id=a, target_id=b, ref="", what="", status="declined",
                                               decided_by=ctx.actor[:160], decided_at=_now()))
            gone += 1
    if not gone:
        raise CommandError("These documents are not linked that way.", 404, code="not_found")
    audit(ctx.session, ctx.actor, "unlink", d.id, {"other": p.other_id, "via": ctx.via})
    return s.Ok()


class ScanIn(s.BaseModel):
    space_id: str | None = s.Field(None, description="Only this space; default: every space I may write in")


class ScanOut(s.BaseModel):
    queued: int = s.Field(description="Documents marked to be looked at again by the background job (about 500 a minute)")


@command("document.links_rescan", "Look again for cited reference numbers in all documents (the background job proposes links)",
         input=ScanIn, output=ScanOut, method="POST", path="/link-suggestions/rescan", kind="write")
def rescan(ctx: Context, p: ScanIn) -> ScanOut:
    from . import auth
    spaces = auth.writable(ctx.session, ctx.user_id) if ctx.user_id else None
    if p.space_id is not None:
        if spaces is not None and p.space_id not in spaces:
            raise CommandError("No write access to this space.", 403, code="forbidden")
        spaces = [p.space_id]
    q = select(RefScan.document_id).join(m.Document, m.Document.id == RefScan.document_id)
    if spaces is not None:
        q = q.where(m.Document.space_id.in_(spaces or [""]))
    ids = list(ctx.session.scalars(q))
    for i in range(0, len(ids), 500):
        dirty(ctx.session, ids[i:i + 500])
    return ScanOut(queued=len(ids))
