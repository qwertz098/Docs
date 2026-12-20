"""Possible duplicates (Top 10 of the Paperless-ngx comparison, #7; the owner on 2026-12-13: „und alles Offene dann auch
noch umsetzen.“). Docs already refuses a bit-identical file in the same space (409); a second scan of the same letter is
not identical. Such a document gets the hint "looks like …" on the stack and its page, and the list has the filter
"possible duplicates". Nothing is ever deleted automatically: a person moves one to the trash, or marks the pair "not a
duplicate" (`document.not_duplicate`, undone the same way), which stays.

Two documents of the same space look alike when
- **facts**: correspondent, document date and amount are set on both and equal, or
- **text**: their texts are very similar – an estimated Jaccard similarity of their word pairs (2-shingles) of at least
  0.85 – and their dates and amounts (set, or else suggested) do not contradict each other: letters of one template
  (monthly invoices of one sender) share most of their text but differ in date and amount.

The text similarity is a MinHash signature per document (64 values by one-permutation hashing, 256 bytes, table
`doc_signature`) with locality
sensitive hashing: 8 bands of 8 values (`doc_band`); only documents sharing a band are compared. Both are made
again from the text (left out of backups); a background job fills them for documents that have none (older documents,
a restore). The hints themselves (`near_duplicate`, both directions, with the "not a duplicate" mark) are kept and
backed up. Documents made from each other's pages (split, merge, separator sheets) are never hints, nor two documents of
different owners (Docs and an app, ERP link); a hint to an app's document is shown only to a reader the app lets read it.
Measured with 50,000 documents: see README "Possible duplicates"."""
import hashlib
import re
import struct
from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, String, and_, delete, exists, or_, select, true
from sqlalchemy.orm import Mapped, aliased, mapped_column

from . import models as m
from . import schemas as s
from .auditlog import audit
from .commands import CommandError, Context, command
from .db import Base

PERMS, BANDS = 64, 8
ROWS = PERMS // BANDS
SHINGLE = 2  # words per shingle: an OCR slip changes two shingles, a changed number in a template letter two as well
THRESHOLD = 0.85
MIN_TOKENS = 25  # shorter texts say too little for a text comparison (facts still count)
MAX_TOKENS = 5000
MAX_CANDIDATES = 2000
VERSION = 1
_MASK = 0xFFFFFFFF


class DocSignature(Base):
    """The MinHash signature of a document's text (derived, made again from the text; None: too little text). The
    integer key keeps the bands small (8 per document)."""
    __tablename__ = "doc_signature"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), unique=True)
    sig: Mapped[bytes | None] = mapped_column(LargeBinary)
    version: Mapped[int] = mapped_column(Integer, default=VERSION)


class DocBand(Base):
    """One band of a signature (locality sensitive hashing): documents sharing a band are compared."""
    __tablename__ = "doc_band"
    band: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sig_id: Mapped[int] = mapped_column(ForeignKey("doc_signature.id", ondelete="CASCADE"), primary_key=True, index=True)
    __table_args__ = {"sqlite_with_rowid": False}


class NearDuplicate(Base):
    """A hint "looks like": stored in both directions; `dismissed_at`: a person said "not a duplicate"."""
    __tablename__ = "near_duplicate"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    other_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True, index=True)
    reason: Mapped[str] = mapped_column(String(20))  # facts | text | facts+text
    score: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    dismissed_by: Mapped[str | None] = mapped_column(String(160))
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# "same correspondent, date and amount" is looked up by these
Index("ix_document_facts", m.Document.correspondent_id, m.Document.doc_date)


# --- signatures ------------------------------------------------------------------------------------------------

def _shingles(text: str) -> set[int]:
    words = re.findall(r"\w+", (text or "").lower())[:MAX_TOKENS]
    if len(words) < MIN_TOKENS:
        return set()
    return {int.from_bytes(hashlib.blake2b(" ".join(words[i:i + SHINGLE]).encode(), digest_size=8).digest(), "big")
            for i in range(len(words) - SHINGLE + 1)}


def signature(text: str) -> bytes | None:
    """64 MinHash values (32 bit each) of the text's word pairs, by one-permutation hashing: every shingle is hashed
    once, its lowest 6 bits pick one of 64 bins, each bin keeps its smallest value; an empty bin takes the value of the
    next filled one (with an offset per step), so a short text still has 64 comparable values. None for too few words."""
    sh = _shingles(text)
    if not sh:
        return None
    empty = 1 << 58
    bins = [empty] * PERMS
    for x in sh:
        i, v = x & (PERMS - 1), x >> 6
        if v < bins[i]:
            bins[i] = v
    out = []
    for i in range(PERMS):
        for step in range(PERMS):
            v = bins[(i + step) % PERMS]
            if v != empty:
                out.append((v + step * 0x9E3779B1) & _MASK)
                break
    return struct.pack(f">{PERMS}I", *out)


def bands(sig: bytes) -> list[int]:
    size = ROWS * 4
    return [int.from_bytes(hashlib.blake2b(bytes([i]) + sig[i * size:(i + 1) * size], digest_size=8).digest(), "big") >> 1
            for i in range(BANDS)]


def similarity(a: bytes, b: bytes) -> float:
    va, vb = struct.unpack(f">{PERMS}I", a), struct.unpack(f">{PERMS}I", b)
    return sum(1 for x, y in zip(va, vb) if x == y) / PERMS


def _signature_row(session, doc_id: str) -> DocSignature | None:
    return session.scalars(select(DocSignature).where(DocSignature.document_id == doc_id)).first()


def _store_signature(session, doc: m.Document) -> bytes | None:
    sig = signature(doc.text or "") if doc.text else None
    row = _signature_row(session, doc.id)
    if row is None:
        row = DocSignature(document_id=doc.id, sig=sig, version=VERSION)
        session.add(row)
        session.flush()
    else:
        if row.sig == sig:
            return sig
        row.sig, row.version = sig, VERSION
        session.execute(delete(DocBand).where(DocBand.sig_id == row.id))
    if sig:
        session.add_all([DocBand(band=b, sig_id=row.id) for b in dict.fromkeys(bands(sig))])
    return sig


# --- finding the documents a document looks like ------------------------------------------------------------------

def _linked(session, doc_id: str) -> set[str]:
    """Documents made from this one's pages or the other way round (they are alike on purpose)."""
    from .reply import DocLink
    kinds = ("split_from", "merged_from")
    rows = session.execute(select(DocLink.document_id, DocLink.target_id).where(
        DocLink.kind.in_(kinds), or_(DocLink.document_id == doc_id, DocLink.target_id == doc_id))).all()
    out = {a if b == doc_id else b for a, b in rows}
    sources = [b for a, b in rows if a == doc_id]
    if sources:  # parts of the same source are not each other's duplicates either
        out |= set(session.scalars(select(DocLink.document_id).where(DocLink.kind.in_(kinds), DocLink.target_id.in_(sources))))
    out.discard(doc_id)
    return out


def _facts(doc_date, amount, suggestions: dict | None, currency: str | None = None) -> tuple[str | None, float | None, str | None]:
    """Date, amount and the amount's currency as set, else as suggested (a document on the stack has suggestions only).
    Amounts in two currencies are two different amounts (never compared across currencies)."""
    from .money import of_text
    sug = suggestions or {}

    def suggested(key: str):
        v = sug.get(key)
        return v.get("value") if isinstance(v, dict) else None
    day = doc_date.isoformat() if doc_date is not None else suggested("doc_date")
    if amount is not None:
        raw, cur = amount, currency
    else:
        raw, cur = suggested("amount"), suggested("currency")
    try:
        value = round(float(raw), 2) if raw is not None else None
    except (TypeError, ValueError):
        value = None
    return (str(day)[:10] if day else None), value, (of_text(cur) if value is not None and cur else None)


def _contradict(a: tuple, b: tuple) -> bool:
    return any(x is not None and y is not None and x != y for x, y in zip(a, b))


def find(session, doc: m.Document, sig: bytes | None, keep_text: dict | None = None) -> dict[str, tuple[str, float | None]]:
    """{other id: (reason, score)} for a document (same space, not in the trash). `keep_text`: the text pairs found
    before, when neither the text nor date, amount or space changed (only the facts are looked up again then)."""
    if doc.deleted_at is not None:
        return {}
    D = m.Document
    alive = and_(D.deleted_at.is_(None), D.id != doc.id, D.owner_app == doc.owner_app,  # never across owners (ERP link)
                 D.space_id.is_(None) if doc.space_id is None else D.space_id == doc.space_id)
    found: dict[str, tuple[str, float | None]] = {}
    if doc.correspondent_id and doc.doc_date and doc.amount is not None:
        same_money = or_(D.currency.is_(None), D.currency == doc.currency) if doc.currency else true()  # 100 EUR is not 100 USD
        for (oid,) in session.execute(select(D.id).where(alive, D.correspondent_id == doc.correspondent_id, D.doc_date == doc.doc_date,
                                                           D.amount == doc.amount, same_money).limit(50)):
            found[oid] = ("facts", None)
    if keep_text is not None:
        for oid, score in keep_text.items():
            found[oid] = ("facts+text" if oid in found else "text", score)
    elif sig:
        mine = _facts(doc.doc_date, doc.amount, doc.suggestions, doc.currency)
        # two steps, so the bands' key leads (a planner without statistics would start from the space's documents)
        ids = list(dict.fromkeys(session.scalars(select(DocBand.sig_id).where(DocBand.band.in_(bands(sig))).limit(MAX_CANDIDATES * 2))))
        rows = []
        for i in range(0, min(len(ids), MAX_CANDIDATES), 500):  # the space is checked here, not in SQL (it would lead the plan)
            rows += [r[2:] for r in session.execute(select(D.space_id, D.owner_app, D.id, D.doc_date, D.amount, D.suggestions, DocSignature.sig,
                                                           D.currency)
                                                    .join(D, D.id == DocSignature.document_id)
                                                    .where(DocSignature.id.in_(ids[i:i + 500]), D.deleted_at.is_(None), D.id != doc.id)).all()
                     if r[0] == doc.space_id and r[1] == doc.owner_app]
        for oid, odate, oamount, osug, osig, ocur in rows:
            if oid in found and found[oid][0] != "facts":
                continue  # shares more than one band: compared once
            score = similarity(sig, osig) if osig else 0.0
            if score >= THRESHOLD and not _contradict(mine, _facts(odate, oamount, osug, ocur)):
                found[oid] = ("facts+text" if oid in found else "text", round(score, 3))
    for oid in _linked(session, doc.id) & set(found):
        found.pop(oid)
    return found


def refresh(session, doc: m.Document, text_changed: bool = True, recheck_text: bool = True) -> None:
    """Look again which documents this one looks like (after its text, sender, date, amount or space changed); pairs a
    person marked "not a duplicate" stay as they are. `recheck_text` False: only the sender changed (the text pairs
    cannot change then)."""
    session.flush()
    row = None if text_changed else _signature_row(session, doc.id)
    sig = _store_signature(session, doc) if row is None else row.sig
    have = {r.other_id: r for r in session.scalars(select(NearDuplicate).where(NearDuplicate.document_id == doc.id))}
    keep = None if recheck_text or row is None else {oid: r.score for oid, r in have.items() if "text" in r.reason and r.dismissed_at is None}
    found = find(session, doc, sig, keep)
    gone = [oid for oid, r in have.items() if r.dismissed_at is None and oid not in found]
    if gone:
        session.execute(delete(NearDuplicate).where(or_(and_(NearDuplicate.document_id == doc.id, NearDuplicate.other_id.in_(gone)),
                                                        and_(NearDuplicate.other_id == doc.id, NearDuplicate.document_id.in_(gone)))))
    for oid, (reason, score) in found.items():
        for a, b in ((doc.id, oid), (oid, doc.id)):
            row = have.get(oid) if a == doc.id else session.get(NearDuplicate, (a, b))
            if row is None:
                session.add(NearDuplicate(document_id=a, other_id=b, reason=reason, score=score))
            elif row.dismissed_at is None:
                row.reason, row.score = reason, score
    session.flush()
    from . import incomplete
    incomplete.refresh(session, doc, text_changed)  # a bundle scanned again with the missing sheet (also after a link from split or merge)


def backfill(session, limit: int = 1000) -> int:
    """Background job: signatures and hints for documents that have none yet (older documents, after a restore). Commits
    every 50 documents, so an upload never waits long for the database (SQLite has one writer)."""
    D = m.Document
    ids = list(session.scalars(select(D.id).where(D.deleted_at.is_(None), ~exists().where(DocSignature.document_id == D.id))
                               .order_by(D.created_at).limit(limit)))
    for n, doc_id in enumerate(ids, 1):
        d = session.get(D, doc_id)
        if d is not None:
            refresh(session, d)
        if n % 50 == 0:
            session.commit()
    session.commit()
    return len(ids)


# --- reading the hints -------------------------------------------------------------------------------------------

def has_hint():
    """For document.list: the document looks like another document of its owner and space that is not in the trash
    (and not dismissed). Whether a person may read the other one: `readable_hinted` for an app's documents (Docs'
    own: the same space, so the same rights)."""
    from .incomplete import IncompleteScan
    O = aliased(m.Document)
    pair = or_(and_(IncompleteScan.document_id == NearDuplicate.document_id, IncompleteScan.other_id == NearDuplicate.other_id),
               and_(IncompleteScan.document_id == NearDuplicate.other_id, IncompleteScan.other_id == NearDuplicate.document_id))
    return exists().where(NearDuplicate.document_id == m.Document.id, NearDuplicate.dismissed_at.is_(None),
                          NearDuplicate.other_id == O.id, O.deleted_at.is_(None), O.owner_app == m.Document.owner_app,
                          O.space_id.is_not_distinct_from(m.Document.space_id),
                          ~exists().where(pair, IncompleteScan.dismissed_at.is_(None), IncompleteScan.accepted_at.is_(None)))  # one hint: incomplete


def readable_hinted(ctx: Context, owner: str) -> set[str]:
    """Of an app's documents (ERP link), those with a hint to another document the person may read (asked of the app
    like the list itself; at most applink.CHECK_MAX pairs, the newest first): the filter "possible duplicates" and its
    count never tell about a document the person may not see."""
    from . import applink
    O = aliased(m.Document)
    pairs = ctx.session.execute(select(NearDuplicate.document_id, O.id, O.owner_app, O.ext_app, O.ext_kind, O.ext_id)
                                .join(O, O.id == NearDuplicate.other_id)
                                .where(NearDuplicate.dismissed_at.is_(None), O.deleted_at.is_(None), O.owner_app == owner)
                                .order_by(O.created_at.desc()).limit(applink.CHECK_MAX)).all()
    if not pairs or ctx.user_id is None:
        return set()
    ok = applink.allowed(ctx.session, ctx.user_id, list({r[1]: r[1:] for r in pairs}.values()))
    return {r[0] for r in pairs if r[1] in ok}


def hints(doc: m.Document, limit: int = 5) -> list[s.DuplicateOut]:
    from sqlalchemy.orm import object_session
    session = object_session(doc)
    if session is None or doc.deleted_at is not None:
        return []
    rows = session.execute(select(m.Document, NearDuplicate.reason, NearDuplicate.score).join(NearDuplicate, NearDuplicate.other_id == m.Document.id)
                           .where(NearDuplicate.document_id == doc.id, NearDuplicate.dismissed_at.is_(None), m.Document.deleted_at.is_(None))
                           .order_by(NearDuplicate.score.desc().nulls_first(), m.Document.created_at).limit(limit * 4)).all()
    rows = [r for r in rows if r[0].space_id == doc.space_id and r[0].owner_app == doc.owner_app]  # here: in SQL it would lead the plan
    if rows:
        from .incomplete import open_pairs
        pairs = open_pairs(session, doc.id)  # an incomplete scan and its complete one: that hint, not this one
        rows = [r for r in rows if r[0].id not in pairs]
    from . import applink
    from .commands import READER
    ok = applink.readable_ids(READER.get(), [o for o, _, _ in rows])  # another document of an app: only when the reader may read it
    return [s.DuplicateOut(id=o.id, title=o.title, reason=reason, score=score, doc_date=o.doc_date, created_at=o.created_at)
            for o, reason, score in rows if o.id in ok][:limit]


# --- command ------------------------------------------------------------------------------------------------------

class NotDuplicateIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    other_id: str = s.Field(description="The document it looks like")
    undo: bool = s.Field(False, description="Take the mark back: the pair is a possible duplicate again")


@command("document.not_duplicate", "Mark two documents that look alike as not a duplicate (the hint goes away and stays away); "
         "undo takes the mark back", input=NotDuplicateIn, output=s.DocumentDetail, method="POST", path="/documents/{id}/not-duplicate",
         kind="write")
def not_duplicate(ctx: Context, p: NotDuplicateIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    d = _doc(ctx, p.id)
    _doc(ctx, p.other_id, deleted=None, write=False)
    rows = list(ctx.session.scalars(select(NearDuplicate).where(or_(and_(NearDuplicate.document_id == d.id, NearDuplicate.other_id == p.other_id),
                                                                    and_(NearDuplicate.document_id == p.other_id, NearDuplicate.other_id == d.id)))))
    if not rows:
        raise CommandError("These documents are not marked as looking alike.", 404, code="not_found")
    for r in rows:
        r.dismissed_at, r.dismissed_by = (None, None) if p.undo else (datetime.now(timezone.utc), ctx.actor[:160])
    audit(ctx.session, ctx.actor, "not_duplicate", d.id, {"other": p.other_id, "undo": p.undo, "via": ctx.via})
    ctx.session.flush()
    return detail(d)
