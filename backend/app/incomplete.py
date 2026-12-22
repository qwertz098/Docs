"""Incomplete scans (the owner on 2026-12-13: „oft passiert es ja beim Scannen, dass ein Blatt vergessen wurde und dann
das ganze Bündel nochmal gescannt wird. Fliegt das dann auch auf? Und ja, so dass man das dann … das Unvollständige dann
zum Löschen vorschlägt.“ – „Ok, so bauen“). A bundle scanned twice, once without a sheet, is no possible duplicate: the
two texts differ by a page. Docs compares the documents page by page instead.

- **Page fingerprints:** every page of a PDF or picture gets a MinHash signature of its word pairs (64 values of
  16 bits, 128 bytes; a page with few words: of its words), the numbers printed on it (dates, amounts, invoice numbers – a bottom-16
  sketch) and, for a page without a text layer, a picture fingerprint (reading.page_hash: the printed area shrunk to 16 x
  16 cells, 32 bytes; "blank" for the empty back of a sheet). Blank pages are left out on both sides. The fingerprints
  of a document are one row (`page_print`, packed) with locality sensitive bands (`page_band`); both are made again from
  the document's text and its page state (`page_state["prints"]`: where each page's text starts, the picture
  fingerprints – backed up with the document), so they are left out of backups. Documents read before this existed are
  filled by a background job, which reads each page's text layer and renders pages without one small (no text
  recognition again).
- **Two pages match** when both have text: at least 0.65 of the signature equal (a rescan's OCR slips change a few word
  pairs) and the numbers on them alike (Jaccard ≥ 0.6 – a letter of the same template differs exactly there); else,
  when both have picture fingerprints: at most 24 of 256 cells differ, turned any of four ways.
- **Document A is an incomplete scan of B** when they are of the same owner and space, neither in the trash, not made
  from each other's pages (split, merge, separator sheets), every page of A matches its own page of B (in any order),
  B has more pages, A has at least half of B's pages (a forgotten sheet, not a single page that also lies in a big
  bundle) and their dates and amounts – set, or else suggested – do not contradict each other. The pages B has in
  addition are named. It works both ways round: whichever is scanned first, the one with fewer pages is incomplete.
- **Hint and proposal:** both documents say so on the stack and their page, with "move the incomplete one to the
  trash"; nothing happens by itself. Accepting (`document.incomplete_accept`) first carries over what was set on the
  incomplete one – tags, type, correspondent, dates, amount, own fields, ASN, paper location, retention, note, reminders,
  links to replies – where the complete one has nothing; where both have different values the person chooses (409
  `conflicts` until then; never overwritten silently); then the incomplete one goes to the trash. `undo` brings it back
  and takes back what was carried over (what was changed since stays). Agents: a proposal a person confirms, one per
  pair. "Not incomplete" (`document.not_incomplete`) dismisses the hint for good (with undo).
- **Rights:** never across owners (Docs, an app; ERP link); a hint names the other document only to a reader who may
  read it, and the filter "incomplete scans" counts only those; accepting needs write access to both (an app's
  document: 409 `app_owned`).
Measured with 50,000 documents: README "Incomplete scans"."""
import functools
import hashlib
import math
import re
import struct
import zlib
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import NamedTuple

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, Integer, LargeBinary, String, and_, delete, exists, func, insert, or_, select
from sqlalchemy.orm import Mapped, aliased, mapped_column

from . import models as m
from . import schemas as s
from .auditlog import audit
from .commands import REGISTRY, CommandError, Context, command
from .db import Base

PERMS, BANDS, ROWS = 64, 10, 6  # 64 values of 16 bits (128 bytes per page); 10 bands of 6 values
PAGE_THRESHOLD = 0.65  # share of equal signature values for two pages with text
SHORT_THRESHOLD = 0.85  # pages with few words: compared by their words, more strictly
MIN_WORDS = 12  # fewer words: a "short" page (signature of words, not word pairs)
MIN_SHORT_WORDS = 3  # fewer: no text signature at all (the picture decides, if there is one)
NUMS = 16  # numbers kept per page (the smallest hashes: a bottom-k sketch)
NUMS_THRESHOLD = 0.6
IMG_MAX = 24  # cells of 256 that may differ between two pictures of the same page
MAX_PAGES = 300  # pages fingerprinted per document
MAX_CANDIDATES = 300  # documents compared per check (those sharing the most bands)
VERSION = 1
GRID = 16
_MASK = 0xFFFFFFFF
_MASK16 = 0xFFFF
_EMPTY = 1 << 60
_NUM = re.compile(r"\d(?:[\d.,/:-]*\d)?")
_WORD = re.compile(r"\w+")

# flags of one page in the packed row
_TEXT, _SHORT, _IMG, _BLANK = 1, 2, 4, 8


class PagePrint(Base):
    """The page fingerprints of one document, packed (derived: made again from the text and the page state). `pages`:
    the pages that are not blank. A row without pages marks a document without pages (a mail, an Office file)."""
    __tablename__ = "page_print"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), unique=True)
    pages: Mapped[int] = mapped_column(Integer, default=0)
    prints: Mapped[bytes | None] = mapped_column(LargeBinary)
    version: Mapped[int] = mapped_column(Integer, default=VERSION)


class PageBand(Base):
    """One band of one page (locality sensitive hashing): documents sharing a band are compared page by page."""
    __tablename__ = "page_band"
    band: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    print_id: Mapped[int] = mapped_column(ForeignKey("page_print.id", ondelete="CASCADE"), primary_key=True, index=True)
    __table_args__ = {"sqlite_with_rowid": False}


class IncompleteScan(Base):
    """A hint "incomplete scan": `document_id` has every page also in `other_id`, which has `extra` pages more.
    `dismissed_at`: a person said "not incomplete"; `accepted_at`: the person took it (what was carried over is in
    `carried`, for the undo). Kept and backed up like the duplicate hints."""
    __tablename__ = "incomplete_scan"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    other_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True, index=True)
    extra: Mapped[list] = mapped_column(JSON, default=list)  # page numbers of other_id that document_id lacks
    pages: Mapped[int] = mapped_column(Integer, default=0)  # pages of other_id (not blank)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    dismissed_by: Mapped[str | None] = mapped_column(String(160))
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_by: Mapped[str | None] = mapped_column(String(160))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    carried: Mapped[list | None] = mapped_column(JSON)


# --- fingerprints of pages -----------------------------------------------------------------------------------------

class Page(NamedTuple):
    sig: tuple[int, ...] | None  # MinHash values
    short: bool  # signature of words (few words on the page), not word pairs
    nums: frozenset[int]
    img: int | None  # the picture fingerprint (256 bits; turned by `turns`)
    blank: bool


def keep_prints(text: str | None, prints: dict) -> dict:
    """What reading found about the pages, as kept in the page state: a checksum of the text the offsets belong to,
    where each page's text starts (-1: no text, -2: not known), the picture fingerprints."""
    starts = [int(x) for x in (prints.get("starts") or [])][:MAX_PAGES]
    img = {str(k): str(v) for k, v in (prints.get("img") or {}).items() if str(k).isdigit() and re.fullmatch(r"blank|[0-9a-f]{64}", str(v))}
    return {"crc": zlib.crc32((text or "").encode()), "starts": starts, "img": img}


def page_texts(text: str | None, prints: dict) -> list[str | None]:
    """The text of each page (None: not known) from the document's text and the kept offsets; when the text changed
    since (another text delivered from outside), no page's text is known."""
    starts = [int(x) for x in prints.get("starts") or []]
    text = text or ""
    if prints.get("crc") != zlib.crc32(text.encode()):
        return [None] * len(starts)
    out: list[str | None] = []
    for i, st in enumerate(starts):
        if st == -1:
            out.append("")
        elif st < 0 or st > len(text):
            out.append(None)
        else:
            nxt = next((x for x in starts[i + 1:] if x >= 0), None)
            out.append(text[st:nxt - 2] if nxt is not None and nxt - 2 >= st else text[st:])
    return out


def _h(s_: str) -> int:
    """A 64-bit hash of a word or word pair: CRC-32 spread by a multiplication (several times quicker than blake2b, and
    good enough for MinHash bins; stable across processes, as stored fingerprints need)."""
    return (zlib.crc32(s_.encode()) * 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF


def _minhash(items: set[int]) -> bytes:
    """64 MinHash values by one-permutation hashing (like duplicates.signature), 16 bits each: two different pages
    share a value by chance once in 65,536, which does not matter at these thresholds and halves the size."""
    bins = [_EMPTY] * PERMS
    for x in items:
        i, v = x & (PERMS - 1), x >> 6
        if v < bins[i]:
            bins[i] = v
    out = []
    for i in range(PERMS):
        for step in range(PERMS):
            v = bins[(i + step) % PERMS]
            if v != _EMPTY:
                out.append(((v + step * 0x9E3779B1) >> 7) & _MASK16)
                break
    return struct.pack(f">{PERMS}H", *out)


def text_print(text: str) -> tuple[bytes | None, bool, list[int]]:
    """(signature or None, short, numbers) of one page's text."""
    words = _WORD.findall(text.lower())[:5000]
    nums = sorted({_h(n) & _MASK for n in _NUM.findall(text) if len(n) >= 2})[:NUMS]
    if len(words) >= MIN_WORDS:
        return _minhash({_h(f"{words[i]} {words[i + 1]}") for i in range(len(words) - 1)}), False, nums
    if len(words) >= MIN_SHORT_WORDS:
        return _minhash({_h(w) for w in words}), True, nums
    return None, False, nums


def pack(texts: list[str | None], img: dict[str, str]) -> tuple[bytes, int]:
    """The packed fingerprints of a document's pages and the number of pages that are not blank. Per page: a flag byte,
    the signature (64 x 16 bits) and its numbers (count byte, 4 bytes each) when it has text, the picture (32 bytes)."""
    out = bytearray([VERSION])
    pages = 0
    for i, text in enumerate(texts[:MAX_PAGES]):
        sig, short, nums = text_print(text) if text else (None, False, [])
        pic = img.get(str(i + 1))
        flags = 0
        if pic == "blank" and sig is None:
            flags = _BLANK
        else:
            pages += 1
            if sig is not None:
                flags |= _TEXT | (_SHORT if short else 0)
            if pic and pic != "blank":
                flags |= _IMG
        out.append(flags)
        if flags & _TEXT:
            out += (sig or b"") + bytes([len(nums)]) + b"".join(struct.pack(">I", n) for n in nums)
        if flags & _IMG:
            out += bytes.fromhex(pic or "")
    return bytes(out), pages


@functools.lru_cache(maxsize=8192)
def turns(img: int) -> tuple[int, int, int, int]:
    """A picture fingerprint turned 0, 90, 180 and 270 degrees (only made when pictures are compared)."""
    import numpy as np
    grid = np.unpackbits(np.frombuffer(img.to_bytes(32, "big"), dtype=np.uint8)).reshape(GRID, GRID)
    return tuple(int.from_bytes(np.packbits(np.rot90(grid, k)).tobytes(), "big") for k in range(4))  # type: ignore[return-value]


def unpack(blob: bytes | None) -> list[Page]:
    if not blob or blob[0] != VERSION:
        return []
    out, pos = [], 1
    while pos < len(blob):
        flags = blob[pos]
        pos += 1
        sig, img = None, None
        nums: frozenset[int] = frozenset()
        if flags & _TEXT:
            sig = struct.unpack(f">{PERMS}H", blob[pos:pos + PERMS * 2])
            pos += PERMS * 2
            n = blob[pos]
            nums = frozenset(struct.unpack(f">{n}I", blob[pos + 1:pos + 1 + 4 * n]))
            pos += 1 + 4 * n
        if flags & _IMG:
            img = int.from_bytes(blob[pos:pos + 32], "big")
            pos += 32
        out.append(Page(sig, bool(flags & _SHORT), nums, img, bool(flags & _BLANK)))
    return out


def _nums_alike(a: frozenset[int], b: frozenset[int]) -> bool:
    if not a and not b:
        return True
    if len(a) >= NUMS or len(b) >= NUMS:  # sketches: compare within the smallest values of both
        cut = min(max(a, default=0), max(b, default=0))
        a, b = frozenset(x for x in a if x <= cut), frozenset(x for x in b if x <= cut)
        if not a and not b:
            return True
    return len(a & b) / len(a | b) >= NUMS_THRESHOLD


_NEED = {False: math.ceil(PAGE_THRESHOLD * PERMS - 1e-9), True: math.ceil(SHORT_THRESHOLD * PERMS - 1e-9)}  # equal values needed


def page_match(p: Page, q: Page) -> bool:
    """Two pages are the same page scanned twice: by their text when both have one, else by their pictures."""
    if p.sig is not None and q.sig is not None and p.short == q.short:
        return sum(1 for x, y in zip(p.sig, q.sig) if x == y) >= _NEED[p.short] and _nums_alike(p.nums, q.nums)
    if p.img is not None and q.img is not None:
        if (p.img ^ q.img).bit_count() <= IMG_MAX:
            return True
        return min((p.img ^ t).bit_count() for t in turns(q.img)[1:]) <= IMG_MAX
    return False


def bands(pages: list[Page], query: bool = False) -> list[int]:
    """The bands of a document's pages: per page with text 10 bands of 6 signature values; per picture each pair of
    neighbouring rows of cells that is neither nearly empty nor nearly full (`query`: of the picture turned four ways,
    as stored pictures are banded upright only)."""
    out: dict[int, None] = {}
    for p in pages:
        if p.blank:
            continue
        if p.sig is not None:
            raw = struct.pack(f">{PERMS}H", *p.sig)
            kind = b"s" if p.short else b"t"
            for b in range(BANDS):
                out[int.from_bytes(hashlib.blake2b(kind + bytes([b]) + raw[b * ROWS * 2:(b + 1) * ROWS * 2], digest_size=8).digest(), "big") >> 1] = None
        if p.img is not None:
            for turned in (turns(p.img) if query else (p.img,)):
                raw = turned.to_bytes(32, "big")
                for r in range(GRID - 1):
                    rows = raw[r * 2:r * 2 + 4]  # two neighbouring rows: as sure to be found again, a third as many strangers
                    if 8 <= int.from_bytes(rows, "big").bit_count() <= 24:
                        out[int.from_bytes(hashlib.blake2b(b"i" + bytes([r]) + rows, digest_size=8).digest(), "big") >> 1] = None
    return list(out)


def covered(small: list[Page], big: list[Page]) -> list[int] | None:
    """When every page of `small` matches its own page of `big` (a matching found by augmenting paths), the 0-based
    pages of `big` left over; None otherwise. Stops at the first page of `small` without any match."""
    adj: list[list[int]] = []
    for p in small:
        cand = [j for j, q in enumerate(big) if page_match(p, q)]
        if not cand:
            return None
        adj.append(cand)
    owner: dict[int, int] = {}

    def place(i: int, seen: set[int]) -> bool:
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or place(owner[j], seen):
                owner[j] = i
                return True
        return False
    for i in range(len(small)):
        if not place(i, set()):
            return None
    return [j for j in range(len(big)) if j not in owner]


def incomplete_of(mine: list[Page], theirs: list[Page]) -> tuple[str, list[int]] | None:
    """("mine" | "theirs", the extra 1-based page numbers of the other one) when one of the two documents is an
    incomplete scan of the other; None otherwise. Blank pages are left out; page numbers count every page."""
    a = [(i, p) for i, p in enumerate(mine) if not p.blank]
    b = [(i, p) for i, p in enumerate(theirs) if not p.blank]
    if not a or not b or len(a) == len(b):
        return None
    which, (small, big) = ("mine", (a, b)) if len(a) < len(b) else ("theirs", (b, a))
    if 2 * len(small) < len(big):
        return None
    left = covered([p for _, p in small], [p for _, p in big])
    if left is None:
        return None
    return which, [big[j][0] + 1 for j in left]


# --- the stored fingerprints ---------------------------------------------------------------------------------------

def _row(session, doc_id: str) -> PagePrint | None:
    return session.scalars(select(PagePrint).where(PagePrint.document_id == doc_id)).first()


def _pageable(doc: m.Document) -> bool:
    from .filing import main_file
    from .pages import pageable
    try:
        return pageable(main_file(doc))
    except CommandError:  # no file
        return False


def source_of(doc: m.Document) -> tuple[list[str | None], dict[str, str]] | None:
    """The texts of the pages and their picture fingerprints, from the page state; None when they are not known yet
    (the background job reads them from the file)."""
    pr = (doc.page_state or {}).get("prints")
    if isinstance(pr, dict) and pr.get("starts") is not None:
        return page_texts(doc.text, pr), dict(pr.get("img") or {})
    return None


def store(session, doc: m.Document, row: PagePrint | None = None) -> list[Page] | None:
    """Make the fingerprints of a document again; None when its pages are not known yet (nothing stored then)."""
    src = source_of(doc)
    if src is None and _pageable(doc):
        return None
    blob, count = pack(*src) if src is not None else (b"", 0)
    pages = unpack(blob)
    row = row or _row(session, doc.id)
    if row is None:
        row = PagePrint(document_id=doc.id, pages=count, prints=blob or None, version=VERSION)
        session.add(row)
        session.flush()
    else:
        if row.prints == (blob or None) and row.version == VERSION:
            return pages
        row.pages, row.prints, row.version = count, blob or None, VERSION
        session.execute(delete(PageBand).where(PageBand.print_id == row.id))
    rows = [{"band": b, "print_id": row.id} for b in bands(pages)]
    if rows and session.get_bind().dialect.name == "sqlite":
        session.execute(insert(PageBand), rows)  # executemany: quickest in process
    elif rows:  # one statement with many rows: an executemany would be one round trip per row with pg8000
        session.execute(insert(PageBand).values(rows))
    return pages


# --- finding incomplete scans ----------------------------------------------------------------------------------------

def find(session, doc: m.Document, pages: list[Page]) -> dict[tuple[str, str], tuple[list[int], int]]:
    """{(incomplete id, complete id): (extra page numbers, pages of the complete one)} for pairs with this document."""
    from .duplicates import _contradict, _facts, _linked
    if doc.deleted_at is not None or not any(not p.blank for p in pages):
        return {}
    qb = bands(pages, query=True)
    if not qb:
        return {}
    # The documents sharing the most bands, among those whose page count allows a pair (fewer pages but at least half,
    # or more but at most twice as many), without those whose set date or amount contradicts; then the fingerprints of
    # the rest only. Space and owner are checked here, not in SQL (they would lead the plan).
    n = sum(1 for p in pages if not p.blank)
    hits = select(PageBand.print_id.label("pid"), func.count().label("n")).where(PageBand.band.in_(qb)).group_by(PageBand.print_id).subquery()
    D = m.Document
    mine_facts = _facts(doc.doc_date, doc.amount, doc.suggestions, doc.currency)
    cand = {r[2]: r[3] for r in session.execute(
        select(D.space_id, D.owner_app, PagePrint.id, D.id, D.doc_date, D.amount, D.currency)
        .select_from(hits).join(PagePrint, PagePrint.id == hits.c.pid).join(D, D.id == PagePrint.document_id)
        .where(PagePrint.pages >= (n + 1) // 2, PagePrint.pages <= 2 * n, PagePrint.pages != n, D.deleted_at.is_(None), D.id != doc.id)
        .order_by(hits.c.n.desc()).limit(MAX_CANDIDATES)).all()
        if r[0] == doc.space_id and r[1] == doc.owner_app and not _contradict(mine_facts, _facts(r[4], r[5], None, r[6]))}  # set dates differ: next
    if not cand:
        return {}
    linked: set[str] | None = None
    found = {}
    rows = session.execute(select(PagePrint.id, D.doc_date, D.amount, D.suggestions, PagePrint.prints, D.currency).join(D, D.id == PagePrint.document_id)
                           .where(PagePrint.id.in_(list(cand)))).all()  # the fingerprints only of those left (letters of one template are not)
    for pid, odate, oamount, osug, blob, ocur in rows:
        oid = cand[pid]
        if _contradict(mine_facts, _facts(odate, oamount, osug, ocur)):
            continue  # suggested dates or amounts differ
        theirs = unpack(blob)
        got = incomplete_of(pages, theirs)
        if got is None:
            continue
        if linked is None:
            linked = _linked(session, doc.id)  # asked only when there is a pair
        if oid in linked:
            continue
        which, extra = got
        if which == "mine":
            found[(doc.id, oid)] = (extra, sum(1 for p in theirs if not p.blank))
        else:
            found[(oid, doc.id)] = (extra, sum(1 for p in pages if not p.blank))
    return found


def refresh(session, doc: m.Document, text_changed: bool = True) -> None:
    """Look again which documents this one is an incomplete scan of, or which are incomplete scans of it (after its
    text, date, amount or space changed, or it was linked to its source by split or merge). Pairs a person dismissed or
    accepted stay as they are."""
    row = None if text_changed else _row(session, doc.id)
    if row is not None and row.version == VERSION:
        pages = unpack(row.prints)
    else:
        got = store(session, doc, row)
        if got is None:
            return
        pages = got
    have = list(session.scalars(select(IncompleteScan).where(or_(IncompleteScan.document_id == doc.id, IncompleteScan.other_id == doc.id))))
    found = find(session, doc, pages)
    keyed = {(r.document_id, r.other_id): r for r in have}
    for key, r in keyed.items():
        if key not in found and r.dismissed_at is None and r.accepted_at is None:
            session.delete(r)
    for (a, b), (extra, count) in found.items():
        r = keyed.get((a, b))
        reverse = keyed.get((b, a))
        if reverse is not None and reverse.dismissed_at is None and reverse.accepted_at is None:
            session.delete(reverse)
        if r is None:
            session.add(IncompleteScan(document_id=a, other_id=b, extra=extra, pages=count))
        elif r.dismissed_at is None and r.accepted_at is None:
            r.extra, r.pages = extra, count
    session.flush()


def recover(texts: list[str], text: str | None) -> list[int]:
    """Where each page's text starts in a document read before page offsets were kept, from the text layer of its pages:
    pages of the text layer are found in the text; a single page between two of them (or at either end) that was read
    by text recognition takes the text in between; for runs of several such pages it is not known (-2)."""
    from .reading import MIN_CHARS_PER_PAGE, starts_of
    text = text or ""
    if "\n\n".join(t for t in texts if t) == text:
        return starts_of(texts)
    out: list[int] = []
    cursor = 0
    run: list[str] = []

    def close(gap_end: int) -> None:
        gap = text[cursor:gap_end] if gap_end > cursor else ""
        if len(run) == 1:
            out.append(cursor if gap.strip() else -1)
        else:
            out.extend([-1 if not gap.strip() else -2] * len(run))
    for t in texts:
        if len(t) < MIN_CHARS_PER_PAGE:
            run.append(t)
            continue
        pos = text.find(t, cursor)
        if pos < 0:
            return [-2] * len(texts)
        close(pos)
        out.append(pos)
        cursor, run = pos + len(t) + 2, []
    close(len(text))
    return out


def _set_prints(session, doc_id: str, prints: dict) -> None:
    """Write only the `prints` key of a document's page state, in one statement: a rotation or a reading committed while
    the pages were rendered (seconds for a large PDF) stays as it is."""
    import json
    from sqlalchemy import text
    if session.get_bind().dialect.name == "sqlite":
        sql = ("UPDATE document SET page_state = json_set(CASE WHEN json_valid(page_state) AND json_type(page_state) = 'object' "
               "THEN page_state ELSE '{}' END, '$.prints', json(:p)) WHERE id = :id")
    else:
        sql = ("UPDATE document SET page_state = CAST(jsonb_set(CASE WHEN page_state IS NOT NULL AND json_typeof(page_state) = 'object' "
               "THEN CAST(page_state AS jsonb) ELSE CAST('{}' AS jsonb) END, '{prints}', CAST(:p AS jsonb)) AS json) WHERE id = :id")
    session.execute(text(sql), {"p": json.dumps(prints), "id": doc_id})


def backfill(session, limit: int = 300) -> int:
    """Background job: page fingerprints and hints for documents that have none yet (read before they existed, a
    restore). Pages not known from the page state are read from the file: the text layer, pictures rendered small (no
    text recognition). Commits every 20 documents."""
    from . import sandbox, storage
    from .filing import view_file
    D = m.Document
    ids = list(session.scalars(select(D.id).where(D.deleted_at.is_(None), ~exists().where(PagePrint.document_id == D.id))
                               .order_by(D.created_at).limit(limit)))
    for n, doc_id in enumerate(ids, 1):
        d = session.get(D, doc_id)
        if d is None:
            continue
        if source_of(d) is None and _pageable(d):
            prints: dict = {"starts": [], "img": {}}
            try:
                f = view_file(d)
                got = sandbox.page_prints(storage.get(f.storage_key), f.content_type)
                prints = {"starts": recover(got["texts"], d.text), "img": got.get("img") or {}}
            except (ValueError, OSError, KeyError):
                pass
            _set_prints(session, d.id, keep_prints(d.text, prints))  # not a change of the document
            session.refresh(d, ["page_state"])
        refresh(session, d)
        if n % 20 == 0:
            session.commit()
    session.commit()
    return len(ids)


# --- reading the hints -----------------------------------------------------------------------------------------------

def _open():
    return and_(IncompleteScan.dismissed_at.is_(None), IncompleteScan.accepted_at.is_(None))


def has_hint():
    """For document.list: the document is an incomplete scan of another one of its owner and space that is not in the
    trash (the hint not dismissed). Readers of an app's documents: `readable_hinted` as well."""
    O = aliased(m.Document)
    return exists().where(IncompleteScan.document_id == m.Document.id, _open(), IncompleteScan.other_id == O.id, O.deleted_at.is_(None),
                          O.owner_app == m.Document.owner_app, O.space_id.is_not_distinct_from(m.Document.space_id))


def readable_hinted(ctx: Context, owner: str) -> set[str]:
    """Of an app's documents, those that are incomplete scans of another document the person may read (asked of the
    app; at most applink.CHECK_MAX pairs): the filter and its count tell nothing about documents the person may not see."""
    from . import applink
    O = aliased(m.Document)
    pairs = ctx.session.execute(select(IncompleteScan.document_id, O.id, O.owner_app, O.ext_app, O.ext_kind, O.ext_id)
                                .join(O, O.id == IncompleteScan.other_id)
                                .where(_open(), O.deleted_at.is_(None), O.owner_app == owner)
                                .order_by(O.created_at.desc()).limit(applink.CHECK_MAX)).all()
    if not pairs or ctx.user_id is None:
        return set()
    ok = applink.allowed(ctx.session, ctx.user_id, list({r[1]: r[1:] for r in pairs}.values()))
    return {r[0] for r in pairs if r[1] in ok}


def open_pairs(session, doc_id: str) -> set[str]:
    """The documents this one forms an open incomplete-scan pair with (their duplicate hint is left out: one hint)."""
    rows = session.execute(select(IncompleteScan.document_id, IncompleteScan.other_id)
                           .where(_open(), or_(IncompleteScan.document_id == doc_id, IncompleteScan.other_id == doc_id))).all()
    return {b if a == doc_id else a for a, b in rows}


def hints(doc: m.Document, limit: int = 5) -> list[s.IncompleteOut]:
    from sqlalchemy.orm import object_session
    session = object_session(doc)
    if session is None or doc.deleted_at is not None:
        return []
    pairs = list(session.scalars(select(IncompleteScan).where(_open(), or_(IncompleteScan.document_id == doc.id, IncompleteScan.other_id == doc.id))
                                 .limit(limit * 4)))  # both keys are indexed; usually nothing, and that is one query
    if not pairs:
        return []
    others = {o.id: o for o in session.scalars(select(m.Document).where(m.Document.id.in_({r.other_id if r.document_id == doc.id else r.document_id
                                                                                          for r in pairs}), m.Document.deleted_at.is_(None)))}
    rows = [(others[oid], r) for r in pairs if (oid := r.other_id if r.document_id == doc.id else r.document_id) in others]
    rows = [r for r in rows if r[0].space_id == doc.space_id and r[0].owner_app == doc.owner_app]
    rows.sort(key=lambda x: x[0].created_at)
    from . import applink
    from .commands import READER
    ok = applink.readable_ids(READER.get(), [o for o, _ in rows])  # another app's document: only when the reader may read it
    return [s.IncompleteOut(id=o.id, title=o.title, role="incomplete" if r.document_id == doc.id else "complete", extra_pages=list(r.extra or []),
                          pages=r.pages, doc_date=o.doc_date, created_at=o.created_at)
            for o, r in rows if o.id in ok][:limit]


# --- carrying over and accepting -------------------------------------------------------------------------------------

_VALUES = ("doc_type", "correspondent", "doc_date", "amount", "due_date", "paper_location", "destroy_after", "asn")


class CarryItem(s.BaseModel):
    key: str = s.Field(description="tag:<name> | doc_type | correspondent | doc_date | amount | due_date | paper_location | "
                                   "destroy_after | asn (with its number range) | field:<name> | custom:<custom field name> | note | "
                                   "reminder:<id> | link:<kind>:<document id>")
    value: str | None = s.Field(None, description="What the complete document gets (as text)")


class CarryConflict(s.BaseModel):
    key: str
    incomplete: str | None = s.Field(None, description="The value on the incomplete scan")
    complete: str | None = s.Field(None, description="The value on the complete document")


class AcceptIn(s.BaseModel):
    id: str = s.Field(description="The incomplete scan (it goes to the trash)")
    other_id: str = s.Field(description="The complete document (it gets what was set on the incomplete one)")
    dry_run: bool = s.Field(False, description="Only show what would be carried over and where both have different values")
    choose: dict[str, str] = s.Field({}, description="Per conflicting key: incomplete (take its value) or complete (keep the complete "
                                                    "one's); every conflict needs a choice")
    undo: bool = s.Field(False, description="Take an accepted pair back: the incomplete scan comes back from the trash, what was "
                                            "carried over is taken back where it was not changed since")


class AcceptOut(s.BaseModel):
    id: str
    other_id: str
    status: str = s.Field(description="preview | done | undone | undo_preview (undo with dry_run: nothing changed)")
    carry: list[CarryItem] = []
    conflicts: list[CarryConflict] = []
    document: s.DocumentDetail | None = s.Field(None, description="The complete document afterwards")


class NotIncompleteIn(s.BaseModel):
    id: str = s.Field(description="Document id (either of the two)")
    other_id: str = s.Field(description="The other document of the pair")
    undo: bool = s.Field(False, description="Take the mark back: the hint shows again")


def _text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, Decimal | float):
        return f"{float(v):.2f}"
    if isinstance(v, date):
        return v.isoformat()
    return str(v)


def _value(d: m.Document, key: str):
    if key == "doc_type":
        return d.doc_type.code if d.doc_type else None
    if key == "correspondent":
        return d.correspondent.name if d.correspondent else None
    if key == "amount":
        return None if d.amount is None else f"{float(d.amount):.2f}" + (f" {d.currency}" if d.currency else "")
    if key == "asn":  # the number with its range (F-00012 and ASN 00012 differ)
        from sqlalchemy.orm import object_session
        from .paper import label_of
        session = object_session(d)
        return label_of(session, d) if session is not None else _text(d.asn)
    return _text(getattr(d, key))


def _customs(session, d: m.Document) -> dict[str, tuple]:
    """The custom field values (fields.py) of a document in its space: {field name: (field, value row)}."""
    from .fields import FieldDef, FieldValue
    rows = session.execute(select(FieldDef, FieldValue).join(FieldValue, FieldValue.field_id == FieldDef.id)
                           .where(FieldValue.document_id == d.id, FieldDef.space_id == d.space_id)).all()
    return {f.name: (f, v) for f, v in rows}


def _custom_text(f, v) -> str | None:
    from .fields import plain
    out = plain(f, v)
    if isinstance(out, dict):  # money
        return f"{out['amount']:.2f} {out['currency']}"
    return None if out is None else _text(out)


def _same(a, b) -> bool:
    return _text(a) == _text(b)


def plan(session, a: m.Document, b: m.Document) -> tuple[list[CarryItem], list[CarryConflict]]:
    """What accepting carries from the incomplete scan `a` to the complete document `b`, and where both differ."""
    from .reminders import Reminder
    from .reply import DocLink
    items: list[CarryItem] = []
    conflicts: list[CarryConflict] = []
    have = {t.id for t in b.tags}
    items += [CarryItem(key=f"tag:{t.name}", value=t.name) for t in a.tags if t.id not in have]
    for key in _VALUES:
        av, bv = _value(a, key), _value(b, key)
        if av is None or av == bv:
            continue
        if key == "destroy_after" and b.destroy_after is not None and a.destroy_after is not None and a.destroy_after < b.destroy_after:
            continue  # retention is only extended: the later date stays
        if bv is None:
            items.append(CarryItem(key=key, value=av))
        else:
            conflicts.append(CarryConflict(key=key, incomplete=av, complete=bv))
    for k, v in (a.fields or {}).items():
        if k.startswith("_") or v in (None, ""):
            continue
        bv = (b.fields or {}).get(k)
        if bv in (None, ""):
            items.append(CarryItem(key=f"field:{k}", value=_text(v)))
        elif not _same(v, bv):
            conflicts.append(CarryConflict(key=f"field:{k}", incomplete=_text(v), complete=_text(bv)))
    theirs = _customs(session, b) if a.space_id == b.space_id else {}
    for name, (f, v) in (_customs(session, a) if a.space_id == b.space_id else {}).items():  # typed custom fields of the space
        av = _custom_text(f, v)
        if av is None:
            continue
        bv = _custom_text(*theirs[name]) if name in theirs else None
        if bv is None:
            items.append(CarryItem(key=f"custom:{name}", value=av))
        elif av != bv:
            conflicts.append(CarryConflict(key=f"custom:{name}", incomplete=av, complete=bv))
    if (a.note or "").strip() and (a.note or "").strip() not in (b.note or ""):
        items.append(CarryItem(key="note", value=a.note))
    for r in session.scalars(select(Reminder).where(Reminder.document_id == a.id, Reminder.sent_at.is_(None))):
        items.append(CarryItem(key=f"reminder:{r.id}", value=f"{r.day.isoformat()} {r.message or ''}".strip()))
    for link in session.scalars(select(DocLink).where(or_(DocLink.document_id == a.id, DocLink.target_id == a.id),
                                                      DocLink.kind.not_in(("split_from", "merged_from")))):
        other = link.target_id if link.document_id == a.id else link.document_id
        if other != b.id:
            items.append(CarryItem(key=f"link:{link.kind}:{other}", value=link.kind))
    return items, conflicts


def _set_value(session, d: m.Document, key: str, src: m.Document | None, raw) -> None:
    """Set one value on `d`: from the document `src`, or the stored value `raw` (undo)."""
    if key in ("doc_type", "correspondent"):
        setattr(d, f"{key}_id", getattr(src, f"{key}_id") if src is not None else raw)
    elif key == "amount":
        d.amount, d.currency = (src.amount, src.currency) if src is not None else ((raw or {}).get("amount"), (raw or {}).get("currency"))
    elif key in ("doc_date", "due_date", "destroy_after"):
        setattr(d, key, getattr(src, key) if src is not None else (date.fromisoformat(raw) if raw else None))
    else:
        setattr(d, key, getattr(src, key) if src is not None else raw)


def _raw(d: m.Document, key: str):
    """A value as stored for the undo."""
    if key == "asn":
        return {"asn": d.asn, "range": d.asn_range_id}
    if key in ("doc_type", "correspondent"):
        return getattr(d, f"{key}_id")
    if key == "amount":
        return {"amount": None if d.amount is None else float(d.amount), "currency": d.currency}
    v = getattr(d, key)
    return v.isoformat() if isinstance(v, date) else v


def _apply(ctx: Context, a: m.Document, b: m.Document, items: list[CarryItem], conflicts: list[CarryConflict], choose: dict[str, str]) -> list[dict]:
    """Carry over; returns what was done, with the values before (for the undo)."""
    from .reminders import Reminder
    from .reply import DocLink
    done: list[dict] = []
    keys = [i.key for i in items] + [c.key for c in conflicts if choose.get(c.key) == "incomplete"]
    tags = {t.name: t for t in a.tags}
    for key in keys:
        if key.startswith("tag:"):
            t = tags.get(key[4:])
            src = ctx.session.scalar(select(m.DocumentTag.source).where(m.DocumentTag.document_id == a.id, m.DocumentTag.tag_id == t.id)) if t else None
            if t is not None and t not in b.tags:
                ctx.session.add(m.DocumentTag(document_id=b.id, tag_id=t.id, source=src or "user"))
                done.append({"key": key, "tag_id": t.id})
        elif key in _VALUES:
            before = _raw(b, key)
            if key == "asn":  # the number moves with its range; never two documents with the same number in a range
                taken = (a.asn, a.asn_range_id)
                a.asn, a.asn_range_id = None, None
                ctx.session.flush()
                b.asn, b.asn_range_id = taken
            else:
                _set_value(ctx.session, b, key, a, None)
            ctx.session.flush()
            done.append({"key": key, "before": before, "after": _raw(b, key)})
        elif key.startswith("field:"):
            k = key[6:]
            before = (b.fields or {}).get(k)
            b.fields = {**(b.fields or {}), k: (a.fields or {}).get(k)}
            done.append({"key": key, "before": before, "after": b.fields[k]})
        elif key.startswith("custom:"):
            from .fields import FieldValue, snapshot_of
            mine = _customs(ctx.session, a).get(key[7:])
            if mine is None:
                continue
            f, v = mine
            vrow = ctx.session.get(FieldValue, (b.id, f.id))
            before_c = snapshot_of(vrow) if vrow is not None else None
            if vrow is None:
                vrow = FieldValue(document_id=b.id, field_id=f.id)
                ctx.session.add(vrow)
            vrow.v_text, vrow.v_num, vrow.v_date, vrow.v_bool, vrow.currency = v.v_text, v.v_num, v.v_date, v.v_bool, v.currency
            ctx.session.flush()
            done.append({"key": key, "field_id": f.id, "before": before_c, "after": snapshot_of(vrow)})
        elif key == "note":
            before = b.note
            b.note = f"{(b.note or '').rstrip()}\n\n{(a.note or '').strip()}" if (b.note or "").strip() else a.note
            done.append({"key": key, "before": before, "after": b.note})
        elif key.startswith("reminder:"):
            r = ctx.session.get(Reminder, key[9:])
            if r is not None and r.document_id == a.id:
                r.document_id = b.id
                done.append({"key": key})
        elif key.startswith("link:"):
            _, kind, other = key.split(":", 2)
            for link in list(ctx.session.scalars(select(DocLink).where(DocLink.kind == kind, or_(and_(DocLink.document_id == a.id, DocLink.target_id == other),
                                                                                                 and_(DocLink.document_id == other, DocLink.target_id == a.id))))):
                outgoing = link.document_id == a.id
                pair = (b.id, other) if outgoing else (other, b.id)
                ctx.session.delete(link)
                ctx.session.flush()
                if ctx.session.get(DocLink, (*pair, kind)) is None:
                    ctx.session.add(DocLink(document_id=pair[0], target_id=pair[1], kind=kind))
                    done.append({"key": key, "outgoing": outgoing, "added": True})
                else:
                    done.append({"key": key, "outgoing": outgoing, "added": False})
    ctx.session.flush()
    ctx.session.expire(b, ["tags"])
    return done


def _take_back(ctx: Context, a: m.Document, b: m.Document, carried: list[dict]) -> list[str]:
    """Undo what `_apply` did, where it was not changed since; returns the keys taken back."""
    from .reminders import Reminder
    from .reply import DocLink
    back = []
    for c in reversed(carried):
        key = c["key"]
        if key.startswith("tag:"):
            row = ctx.session.get(m.DocumentTag, (b.id, c["tag_id"]))
            if row is not None:
                ctx.session.delete(row)
                back.append(key)
        elif key in _VALUES:
            if _raw(b, key) != c["after"]:
                continue  # changed since: stays
            if key == "asn":  # carried before number ranges: plain numbers of the default range
                before = c["before"] if isinstance(c["before"], dict) else {"asn": c["before"], "range": b.asn_range_id}
                after = c["after"] if isinstance(c["after"], dict) else {"asn": c["after"], "range": b.asn_range_id}
                b.asn, b.asn_range_id = before["asn"], before["range"] if before["asn"] is not None else None
                ctx.session.flush()
                if after["asn"] is not None and ctx.session.scalar(select(m.Document.id).where(
                        m.Document.asn == after["asn"], m.Document.asn_range_id == after["range"])) is None:
                    a.asn, a.asn_range_id = after["asn"], after["range"]
            else:
                _set_value(ctx.session, b, key, None, c["before"])
            back.append(key)
        elif key.startswith("custom:"):
            from datetime import date as _date
            from .fields import FieldValue, snapshot_of
            crow = ctx.session.get(FieldValue, (b.id, c.get("field_id")))
            if crow is None or snapshot_of(crow) != c["after"]:
                continue  # changed since: stays
            old = c.get("before")
            if old is None:
                ctx.session.delete(crow)
            else:
                crow.v_text, crow.v_num, crow.v_date, crow.v_bool, crow.currency = (old.get("t"), Decimal(old["n"]) if old.get("n") is not None else None,
                                                                               _date.fromisoformat(old["d"]) if old.get("d") else None, old.get("b"), old.get("c"))
            back.append(key)
        elif key.startswith("field:"):
            k = key[6:]
            if (b.fields or {}).get(k) == c["after"]:
                fields = dict(b.fields or {})
                if c["before"] is None:
                    fields.pop(k, None)
                else:
                    fields[k] = c["before"]
                b.fields = fields
                back.append(key)
        elif key == "note":
            if b.note == c["after"]:
                b.note = c["before"]
                back.append(key)
        elif key.startswith("reminder:"):
            r = ctx.session.get(Reminder, key[9:])
            if r is not None and r.document_id == b.id:
                r.document_id = a.id
                back.append(key)
        elif key.startswith("link:"):
            _, kind, other = key.split(":", 2)
            pair = (b.id, other) if c.get("outgoing") else (other, b.id)
            old = (a.id, other) if c.get("outgoing") else (other, a.id)
            link = ctx.session.get(DocLink, (*pair, kind))
            if link is not None and c.get("added"):
                ctx.session.delete(link)
            ctx.session.flush()
            if ctx.session.get(DocLink, (*old, kind)) is None:
                ctx.session.add(DocLink(document_id=old[0], target_id=old[1], kind=kind))
            back.append(key)
        ctx.session.flush()
    ctx.session.expire(b, ["tags"])
    return back


def _pair(ctx: Context, a_id: str, b_id: str) -> IncompleteScan:
    r = ctx.session.get(IncompleteScan, (a_id, b_id))
    if r is None or r.dismissed_at is not None:
        raise CommandError("These documents are not marked as an incomplete scan and its complete one.", 404, code="not_found")
    return r


def _after(ctx: Context, b: m.Document, keys: list[str]) -> None:
    """What follows a change of the complete document: search, objects (by tags), duplicates (sender, date, amount)."""
    from . import duplicates, objects, search
    from .masterdata import forget_pool
    ctx.session.flush()
    ctx.session.refresh(b)
    if any(k.startswith("tag:") for k in keys):
        objects.sync_document(ctx.session, b)
    if {"doc_type", "correspondent"} & set(keys) or any(k.startswith("tag:") for k in keys):
        forget_pool(b.space_id)
    if {"correspondent", "doc_date", "amount"} & set(keys):
        duplicates.refresh(ctx.session, b, text_changed=False, recheck_text=True)
    search.index(ctx.session, b)


@command("document.incomplete_accept", "Take an incomplete scan's hint: carry over what was set on the incomplete scan to the complete "
         "document (tags, type, correspondent, dates, amount, own fields, ASN, paper location, retention, note, reminders, links; "
         "different values only by choice, 409 conflicts otherwise), then move the incomplete scan to the trash. dry_run shows what "
         "would be carried over; undo takes it back (agents too). Agents: a proposal a person confirms (one per pair)",
         input=AcceptIn, output=AcceptOut, method="POST", path="/documents/{id}/incomplete-accept", kind="write")
def incomplete_accept(ctx: Context, p: AcceptIn) -> AcceptOut | s.ProposalOut:
    from .documents import _doc, detail
    a = _doc(ctx, p.id, deleted=None if p.undo else False)  # an app's document: 409 app_owned (people read it only)
    b = _doc(ctx, p.other_id)
    row = _pair(ctx, a.id, b.id)
    if p.undo:
        if row.accepted_at is None:
            raise CommandError("This pair was not accepted.", 409, code="not_accepted")
        if p.dry_run:  # a dry run changes nothing, also for an undo: what was carried over (taken back where unchanged since)
            return AcceptOut(id=a.id, other_id=b.id, status="undo_preview", document=detail(b),
                             carry=[CarryItem(key=c["key"], value=None) for c in row.carried or [] if c.get("key")])
        back = _take_back(ctx, a, b, list(row.carried or []))
        a.deleted_at = None
        row.accepted_at = row.accepted_by = None
        row.carried = None
        audit(ctx.session, ctx.actor, "restore", a.id, {"reason": "incomplete_undo", "complete": b.id, "via": ctx.via})
        audit(ctx.session, ctx.actor, "incomplete_undo", b.id, {"incomplete": a.id, "taken_back": back, "via": ctx.via})
        _after(ctx, b, back)
        return AcceptOut(id=a.id, other_id=b.id, status="undone", document=detail(b))
    if row.accepted_at is not None:
        raise CommandError("This incomplete scan was accepted already.", 409, code="already_accepted")
    items, conflicts = plan(ctx.session, a, b)
    if p.dry_run:
        return AcceptOut(id=a.id, other_id=b.id, status="preview", carry=items, conflicts=conflicts)
    if ctx.via == "mcp":
        return _propose(ctx, p)
    bad = [c.key for c in conflicts if p.choose.get(c.key) not in ("incomplete", "complete")]
    if bad:
        raise CommandError("Both documents have different values here; choose for each which one stays (choose: incomplete | complete).",
                           409, code="conflicts", conflicts=[c.model_dump() for c in conflicts], keys=bad)
    if any(c.key == "destroy_after" and p.choose.get(c.key) == "incomplete" and a.destroy_after is not None
           and b.destroy_after is not None and a.destroy_after < b.destroy_after for c in conflicts):
        raise CommandError("Retention is only extended.", 409, code="retention_shorten")
    done = _apply(ctx, a, b, items, conflicts, p.choose)
    a.deleted_at = datetime.now(timezone.utc)
    row.accepted_at, row.accepted_by, row.carried = a.deleted_at, ctx.actor[:160], done
    keys = [c["key"] for c in done]
    audit(ctx.session, ctx.actor, "trash", a.id, {"reason": "incomplete_scan", "complete": b.id, "carried": keys, "via": ctx.via})
    audit(ctx.session, ctx.actor, "incomplete_carried", b.id, {"incomplete": a.id, "carried": keys, "choose": p.choose, "via": ctx.via})
    _after(ctx, b, keys)
    return AcceptOut(id=a.id, other_id=b.id, status="done", carry=items, conflicts=conflicts, document=detail(b))


def _propose(ctx: Context, p: AcceptIn) -> s.ProposalOut:
    """One open proposal per pair. (Undoing is a restore and runs at once, for agents too, like a batch's undo.)"""
    from . import proposals
    for prop in ctx.session.scalars(select(m.Proposal).where(m.Proposal.command == "document.incomplete_accept", m.Proposal.status == "open",
                                                             m.Proposal.document_id == p.id)):
        if (prop.payload or {}).get("other_id") == p.other_id:
            return proposals._proposal(ctx, prop)
    return proposals.make_proposal(ctx, REGISTRY["document.incomplete_accept"], AcceptIn(id=p.id, other_id=p.other_id, choose=p.choose))


@command("document.not_incomplete", "Mark two documents as no incomplete scan and its complete one (the hint goes away and stays "
         "away); undo takes the mark back", input=NotIncompleteIn, output=s.DocumentDetail, method="POST",
         path="/documents/{id}/not-incomplete", kind="write")
def not_incomplete(ctx: Context, p: NotIncompleteIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    d = _doc(ctx, p.id)
    _doc(ctx, p.other_id, deleted=None, write=False)
    rows = list(ctx.session.scalars(select(IncompleteScan).where(or_(and_(IncompleteScan.document_id == d.id, IncompleteScan.other_id == p.other_id),
                                                                     and_(IncompleteScan.document_id == p.other_id, IncompleteScan.other_id == d.id)),
                                                                 IncompleteScan.accepted_at.is_(None))))
    if not rows:
        raise CommandError("These documents are not marked as an incomplete scan and its complete one.", 404, code="not_found")
    for r in rows:
        r.dismissed_at, r.dismissed_by = (None, None) if p.undo else (datetime.now(timezone.utc), ctx.actor[:160])
    audit(ctx.session, ctx.actor, "not_incomplete", d.id, {"other": p.other_id, "undo": p.undo, "via": ctx.via})
    ctx.session.flush()
    return detail(d)
