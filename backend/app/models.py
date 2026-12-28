"""Data model (Docs.md, section 4, prototype subset). Same tables on SQLite and PostgreSQL."""
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, LargeBinary, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.now(timezone.utc)


class Correspondent(Base):
    __tablename__ = "correspondent"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    match: Mapped[str | None] = mapped_column(Text)  # words or e-mail domains that point to it
    matching: Mapped[str] = mapped_column(String(10), default="auto")  # none | any | all | exact | regex | auto


class DocType(Base):
    __tablename__ = "doc_type"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    match: Mapped[str | None] = mapped_column(Text)
    matching: Mapped[str] = mapped_column(String(10), default="auto")


class Tag(Base):
    """Label (colour, nested) or status (todo, done, important, paid, tax)."""
    __tablename__ = "tag"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(10), default="label")  # label | status
    color: Mapped[str] = mapped_column(String(9), default="#5D6878")
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("tag.id", ondelete="SET NULL"))
    group: Mapped[str | None] = mapped_column(String(60))  # e.g. Bereich (Haus, Auto, Versicherung), ERP (Lieferschein, Vertrag)
    match: Mapped[str | None] = mapped_column(Text)  # words, phrase or regular expression (Paperless-ngx style)
    matching: Mapped[str] = mapped_column(String(10), default="auto")  # none | any | all | exact | regex | auto (learned from tagged documents)
    __table_args__ = (UniqueConstraint("name", "kind", "parent_id", name="uq_tag_name"),)


class View(Base):
    """Saved view: a search with tag filters. There are no folders to put documents in; a document is found under
    every tag it carries (Kristian 2026-12-11)."""
    __tablename__ = "saved_view"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200))
    query: Mapped[dict] = mapped_column(JSON, default=dict)
    owner_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    builtin: Mapped[str | None] = mapped_column(String(20))  # views that come with Docs (todo, unpaid, …); hidden, not deleted
    position: Mapped[int | None] = mapped_column(Integer)
    hidden: Mapped[bool | None] = mapped_column(Boolean)


class DocumentTag(Base):
    __tablename__ = "document_tag"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tag.id", ondelete="CASCADE"), primary_key=True)
    # user | ai | rule | mail | the name of the app whose service token set it (erp, vereinsheim …: up to 20 characters)
    source: Mapped[str] = mapped_column(String(20), default="user")


class Document(Base):
    """Unterlage. Status `inbox` is the unsorted stack, `filed` is sorted; `deleted_at` is the trash.
    Every document belongs to one space (a person's personal space or an entity)."""
    __tablename__ = "document"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str | None] = mapped_column(ForeignKey("space.id", ondelete="RESTRICT"), index=True)
    owner_app: Mapped[str] = mapped_column(String(20), default="docs")
    title: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(10), default="inbox")
    doc_type_id: Mapped[str | None] = mapped_column(ForeignKey("doc_type.id", ondelete="SET NULL"))
    correspondent_id: Mapped[str | None] = mapped_column(ForeignKey("correspondent.id", ondelete="SET NULL"))
    doc_date: Mapped[date | None] = mapped_column(Date)
    amount: Mapped[float | None] = mapped_column(Numeric(14, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    due_date: Mapped[date | None] = mapped_column(Date)
    asn: Mapped[int | None] = mapped_column(Integer)  # archive serial number of the paper original, unique within its range
    asn_range_id: Mapped[str | None] = mapped_column(ForeignKey("asn_range.id", ondelete="RESTRICT"))  # the number range of `asn`
    paper_location: Mapped[str | None] = mapped_column(String(120))  # where the paper is: "Ordner 3", "Karton Keller"
    destroy_after: Mapped[date | None] = mapped_column(Date)  # the paper may be destroyed after this day
    fields: Mapped[dict] = mapped_column(JSON, default=dict)  # own fields (IBAN, invoice number, ...)
    suggestions: Mapped[dict] = mapped_column(JSON, default=dict)  # from rules and language model, never applied silently
    text: Mapped[str | None] = mapped_column(Text)
    text_source: Mapped[str | None] = mapped_column(String(20))  # textlayer | ocr | ai_ocr | mixed | external | none
    note: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10), default="upload")  # upload | capture | mail | import | api
    created_by: Mapped[str] = mapped_column(String(120), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Merged with its originals taken along (pages.py, owner 2026-12-15: „ein Dokument kann mehrere Originale haben“):
    # the document whose originals this one's files now are. Hidden everywhere (deleted_at is set too), not in the
    # trash and never purged on its own; undoing the merge brings it back with its files.
    absorbed_into: Mapped[str | None] = mapped_column(String(36))
    # Pages (pages.py): display rotation per page {"rotation": {"1": 180}}, rotations proposed by the orientation
    # detection {"proposed": {"1": {"angle": 180, "confidence": 12.2}}}, the angle each recognised page was read at
    # {"read": {"1": 180}}. The original file is never changed.
    page_state: Mapped[dict | None] = mapped_column(JSON)
    working_key: Mapped[str | None] = mapped_column(String(64))  # working.py: what the working version was made from; None: (re)make it
    # The ERP link (decision of 2026-12-13): a document another app owns (owner_app, set only with that app's service
    # token) carries at most one reference to the app's business record. Docs stores no rights on it: a person reads
    # it only when the app says yes (applink.py). bound_at: the app confirmed it after its own commit (document.bind);
    # unbound ones go to the trash after DOCS_APP_BIND_HOURS; `unbound_trashed_at` is the moment that clean-up put it
    # there (equal to deleted_at while it is still that trash): only such a document comes back with a late bind, never
    # one the app deleted itself (review 6a).
    ext_app: Mapped[str | None] = mapped_column(String(20))
    ext_kind: Mapped[str | None] = mapped_column(String(40))
    ext_id: Mapped[str | None] = mapped_column(String(100))
    bound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    unbound_trashed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (Index("ix_document_owner_ref", "owner_app", "ext_kind", "ext_id"),
                      Index("uq_document_asn", "asn_range_id", "asn", unique=True))

    files: Mapped[list["StoredFile"]] = relationship(back_populates="document", cascade="all, delete-orphan", order_by="StoredFile.created_at")
    tags: Mapped[list[Tag]] = relationship(secondary="document_tag", lazy="selectin", order_by="Tag.name")  # the same order on every load
    doc_type: Mapped[DocType | None] = relationship(lazy="joined")
    correspondent: Mapped[Correspondent | None] = relationship(lazy="joined")


class AsnRange(Base):
    """A number range for the ASN of paper originals (Paperless-ngx comparison, item 10): the default range (the single
    range of before, `builtin = "default"`) and more for a space or a paper box, each with its prefix and format. Numbers
    are never given twice: `next_number` grows with every number given or set by a person; it moves back only to just
    after the highest number in use and the highest label printed (`printed_to`, paper.release) – a printed label is
    never handed out again."""
    __tablename__ = "asn_range"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(80))
    prefix: Mapped[str] = mapped_column(String(8), default="ASN")
    separator: Mapped[str] = mapped_column(String(1), default=" ")  # between prefix and number: " ", "-", "/", "." or none
    digits: Mapped[int] = mapped_column(Integer, default=5)
    next_number: Mapped[int] = mapped_column(Integer, default=1)
    printed_to: Mapped[int | None] = mapped_column(Integer)  # highest number printed on a label sheet; None: not known (before 2026-12-13)
    space_id: Mapped[str | None] = mapped_column(ForeignKey("space.id", ondelete="SET NULL"))  # the range of this space
    box: Mapped[str | None] = mapped_column(String(120))  # or of this paper box (paper.box_for)
    location: Mapped[str | None] = mapped_column(String(120))  # place pattern ({n}, {from}, {to}); empty: the paper settings'
    builtin: Mapped[str | None] = mapped_column(String(10))  # "default": the range of documents no other range takes
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class StoredFile(Base):
    """A file of a document. role: main (version chain), source (camera image behind a capture), derived (thumbnail),
    original (the original file of a document merged into this one with its originals; check_detail["original_of"]).
    Content, hash and key never change after insert."""
    __tablename__ = "stored_file"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(10), default="main")
    version: Mapped[int] = mapped_column(Integer, default=1)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(300))
    check_result: Mapped[str | None] = mapped_column(String(10))
    check_detail: Mapped[dict | None] = mapped_column(JSON)
    pages: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    # how the file lies in the storage (fileencryption.py): the id of its key, "kept:<id>" or None for a plain file; only a
    # hint for the job that turns files over, the file says it itself
    sealed: Mapped[str | None] = mapped_column(String(30))
    created_by: Mapped[str | None] = mapped_column(String(120))  # who stored it (a version's "who"); older rows: the document's
    document: Mapped[Document] = relationship(back_populates="files")


class PdfPassword(Base):
    """A remembered password of password-protected PDFs (pdflock.py): for one document (`document_id`) or a known password
    of a space (`space_id`), tried on new locked PDFs there. Only encrypted with the installation's key (`secret_enc`,
    Fernet as mailbox passwords); never shown, logged or put into an answer."""
    __tablename__ = "pdf_password"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    space_id: Mapped[str | None] = mapped_column(ForeignKey("space.id", ondelete="CASCADE"), index=True)  # a known password of the space
    document_id: Mapped[str | None] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)  # for this document only
    label: Mapped[str] = mapped_column(String(120))
    secret_enc: Mapped[str] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(String(160))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opened_count: Mapped[int] = mapped_column(Integer, default=0)  # documents it opened
    # a known password of a space, newly remembered: tried once on the space's documents stored still locked
    # (pdflock.try_stored; owner 2026-12-13 „2 ja“): pending | done, where it stands (document id), what it opened
    stored_state: Mapped[str | None] = mapped_column(String(10))
    stored_cursor: Mapped[str | None] = mapped_column(String(36))
    stored_opened: Mapped[int | None] = mapped_column(Integer)


class Quarantine(Base):
    __tablename__ = "quarantine"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(120))
    sha256: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str] = mapped_column(String(300))
    findings: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(10), default="held")  # held | released | discarded
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    source: Mapped[str | None] = mapped_column(String(20))  # upload | capture | mail | intake | import | api
    actor: Mapped[str | None] = mapped_column(String(160))
    space_id: Mapped[str | None] = mapped_column(String(36))  # where it would have gone
    # A file an app sent (app link): {owner_app, external_ref, title, document_id (a new version of that document)},
    # so a release stores it the way it was meant.
    meta: Mapped[dict | None] = mapped_column(JSON)
    sealed: Mapped[str | None] = mapped_column(String(30))  # as StoredFile.sealed


class AuditLog(Base):
    """Append only, hash chain: every entry carries the hash of the one before."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    actor: Mapped[str] = mapped_column(String(160))
    action: Mapped[str] = mapped_column(String(40))
    document_id: Mapped[str | None] = mapped_column(String(36))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    prev_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64))


class Setting(Base):
    __tablename__ = "setting"
    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Proposal(Base):
    """A change an AI agent asked for that only a person may confirm (delete, restore, ...)."""
    __tablename__ = "proposal"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    command: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict] = mapped_column(JSON)
    actor: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(10), default="open")  # open | done | rejected | failed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user_id: Mapped[str | None] = mapped_column(String(36))  # the person whose agent proposed it
    space_id: Mapped[str | None] = mapped_column(String(36))  # the space it touches (a document's), if any
    document_id: Mapped[str | None] = mapped_column(String(36))
    decided_by: Mapped[str | None] = mapped_column(String(120))


class Mailbox(Base):
    """IMAP mailbox (standalone Docs, as MiniERP's InboxMailbox). Docs opens only `folder`, never lists or touches others.
    The password is stored encrypted and can be overwritten, never read back."""
    __tablename__ = "mailbox"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(80))
    space_id: Mapped[str | None] = mapped_column(String(36))  # where its documents go
    host: Mapped[str] = mapped_column(String(200))
    port: Mapped[int] = mapped_column(Integer, default=993)
    security: Mapped[str] = mapped_column(String(10), default="ssl")
    username: Mapped[str | None] = mapped_column(String(200))
    password_enc: Mapped[str | None] = mapped_column(Text)
    folder: Mapped[str] = mapped_column(String(200), default="INBOX")
    interval_min: Mapped[int] = mapped_column(Integer, default=15)
    read_only: Mapped[bool] = mapped_column(Boolean, default=True)  # true: never write flags or keywords
    sync_tags: Mapped[bool] = mapped_column(Boolean, default=True)  # IMAP keywords <-> tags, \\Flagged <-> todo
    store_mail: Mapped[bool] = mapped_column(Boolean, default=False)  # keep every mail itself (.eml) as a document, else attachments only (#mail per mail)
    only_keyword: Mapped[str | None] = mapped_column(String(80))  # optional: only mails carrying this IMAP keyword (tag), e.g. "Docs"
    mark_filed: Mapped[bool] = mapped_column(Boolean, default=True)  # tag the mail on the server once it is stored in Docs
    filed_keyword: Mapped[str] = mapped_column(String(80), default="DocsFiled")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    uid_validity: Mapped[int | None] = mapped_column(Integer)
    last_uid: Mapped[int] = mapped_column(Integer, default=0)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(300))
    kind: Mapped[str | None] = mapped_column(String(10))  # None/imap | m365-mail (Outlook over Microsoft Graph, m365_mail.py)
    m365: Mapped[dict | None] = mapped_column(JSON)  # m365-mail: client id, tenant, folder, after-action, categories, delta state
    tags: Mapped[list | None] = mapped_column(JSON)  # tags for every document from this mailbox, e.g. Sent -> "outgoing"


class MailRef(Base):
    """Where a document came from: mailbox and IMAP UID, so tags can be written back."""
    __tablename__ = "mail_ref"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey("mailbox.id", ondelete="CASCADE"))
    uid: Mapped[int] = mapped_column(Integer)
    uid_validity: Mapped[int | None] = mapped_column(Integer)
    message_id: Mapped[str | None] = mapped_column(String(300))
    part: Mapped[str] = mapped_column(String(10), default="mail")  # mail | attachment


class MailPart(Base):
    """Documents that came in with the same mail (mailboxes and the own receiver): the mail and its attachments show
    each other (document.get `mail_group`). One group per mail; a mail forwarded as an attachment is a group of its
    own (mailparts.py). A group without a `mail` row: the mail itself was not kept, only its attachments."""
    __tablename__ = "mail_part"
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), primary_key=True)
    group_id: Mapped[str] = mapped_column(String(36), index=True)
    part: Mapped[str] = mapped_column(String(10), default="attachment")  # mail | attachment
    subject: Mapped[str] = mapped_column(String(300), default="")


class Chunk(Base):
    """A piece of a document's text with its embedding (semantic search). Vector stored as float32 bytes."""
    __tablename__ = "chunk"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    n: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    vector: Mapped[bytes] = mapped_column(LargeBinary)
    model: Mapped[str] = mapped_column(String(120))
