"""Input and output models of the commands (they make the Swagger/OpenAPI description and the MCP tool schemas)."""
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class Empty(BaseModel):
    pass


class IdIn(BaseModel):
    id: str = Field(description="Document id")


class NoContent(BaseModel):
    """Output of commands that answer HTTP 204 (nothing in the body)."""


class Ok(BaseModel):
    ok: bool = True
    message: str | None = None


class TagOut(BaseModel):
    id: str
    name: str
    kind: str
    color: str
    parent_id: str | None = Field(None, description="The tag this one sits under (a filter on the parent also finds this one's documents)")
    group: str | None = Field(None, description="Tag group, e.g. Bereich (Haus, Auto), ERP (Lieferschein)")
    match: str | None = None
    matching: str = Field("auto", description="none | any | all | exact | regex | auto")
    source: str | None = Field(None, description="On a document: who set it (user, ai, rule, mail, or the name of the app whose "
                               "service token set it, e.g. erp)")
    source_app: bool = Field(False, description="On a document: `source` is the name of an app (set with its service token)")
    count: int | None = Field(None, description="In tag.list: documents carrying the tag itself")
    count_tree: int | None = Field(None, description="In tag.list: documents carrying the tag or a tag below it (each once) – what a "
                                                     "filter on the tag finds")
    path: str | None = Field(None, description="In tag.list: the names from the top, e.g. 'Haus › Strom'")


class ViewOut(BaseModel):
    id: str
    name: str
    query: dict
    count: int = 0
    builtin: str | None = Field(None, description="Key of a view that comes with Docs (the UI shows it in its language)")
    hidden: bool = False
    position: int | None = None
    previews: list[str] = Field([], description="Ids of the first documents, for thumbnails")
    period: str | None = Field(None, description="Views of a tax year (year current/last): '2026', or '2026/27' where the tax year "
                                                 "does not start on 1 January (country setting)")


class FileOut(BaseModel):
    id: str
    role: str = Field(description="main (the document), source (camera image behind a capture), derived (the machine-made unlocked "
                                  "copy of a password-protected PDF), original (the original file of a document merged into this one)")
    version: int
    filename: str
    content_type: str
    size_bytes: int
    sha256: str
    pages: int | None = None
    check_result: str | None = None
    created_at: datetime
    derived: dict | None = Field(None, description="A file Docs made, not an original: from pages of other documents (split, merge, "
                                                   "separator sheets: {how, from: [{document_id, file_id, sha256, pages}], hidden}) or the "
                                                   "unlocked copy of a password-protected PDF ({how: unlocked}). `from` names only sources "
                                                   "the reader may read; `hidden` counts the others")
    original_of: dict | None = Field(None, description="role original: the document it was ({document_id, title, role, version})")
    created_by: str | None = Field(None, description="Who stored this file (a version's author); files from before 2026-12-13: the "
                                                    "document's creator for version 1, else empty")


class DuplicateOut(BaseModel):
    id: str = Field(description="The other document")
    title: str
    reason: str = Field(description="facts (same correspondent, date and amount) | text (very similar text) | facts+text")
    score: float | None = Field(None, description="Estimated share of equal text (0–1), for text")
    doc_date: date | None = None
    created_at: datetime | None = None


class IncompleteOut(BaseModel):
    id: str = Field(description="The other document")
    title: str
    role: str = Field(description="incomplete: this document is an incomplete scan of the other one (every page is also there) | "
                                    "complete: the other one is an incomplete scan of this one")
    extra_pages: list[int] = Field(description="Pages (1-based) of the complete one that the incomplete one lacks")
    pages: int = Field(description="Pages of the complete one (blank pages not counted)")
    doc_date: date | None = None
    created_at: datetime | None = None


class ExternalRef(BaseModel):
    """The one reference of a document to a business record of the app that owns it (app link)."""
    app: str | None = Field(None, pattern=r"^[a-z][a-z0-9-]{1,19}$", description="The app (default: the app of the service token)")
    kind: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_.-]{0,39}$", description="Kind of record, e.g. purchase_doc")
    id: str = Field(pattern=r"^[A-Za-z0-9._:-]{1,100}$", description="Id of the record in the app")


class CheckOut(BaseModel):
    """The file check of an upload or a new version (the same answer for every caller)."""
    status: str = Field(description="clean | quarantined | rejected")
    reasons: list[str] = []
    quarantine_id: str | None = None


class MailGroupItem(BaseModel):
    id: str
    title: str


class MailGroupOut(BaseModel):
    subject: str = Field(description="The mail's subject")
    part: str = Field(description="This document: mail (the mail itself) | attachment")
    mail: MailGroupItem | None = Field(None, description="The mail itself, when it is a document I may read")
    mail_kept: bool = Field(description="False: only the attachments were kept, not the mail itself")
    attachments: list[MailGroupItem] = Field([], description="The other attachments of the mail I may read")
    hidden: int = Field(0, description="Documents of the mail I may not read (only counted)")


class CustomValue(BaseModel):
    """A custom field of the document's space and its value (fields.py)."""
    field_id: str
    name: str
    type: str = Field(description="text | number | money | date | boolean | select | url | document")
    value: Any = Field(None, description='text/select/url: string; number: number; money: {"amount", "currency"}; date: "YYYY-MM-DD"; '
                                         'boolean: true/false; document: the linked document\'s id; null: empty')
    link_title: str | None = Field(None, description="document: the linked document's title (when the reader may read it)")


class FieldCond(BaseModel):
    """A condition on a custom field (document.list `field_filters`)."""
    field: str = Field(description="Field id, or its name (then the fields of that name in every space I may read)")
    op: str = Field("eq", description="eq | ne | lt | gt | contains | empty | not_empty")
    value: Any = Field(None, description='As the field takes it; date also "today", "today+30", "today-7"; money: a number with '
                                         '`currency` (or {"amount", "currency"}) – amounts are only compared within one currency')
    currency: str | None = Field(None, description="money: the currency compared (default: the field's currency)")


class DocumentSummary(BaseModel):
    id: str
    space_id: str | None = Field(None, description="Personal space or entity the document belongs to")
    title: str
    status: str = Field(description="inbox = unsorted stack, filed = sorted")
    doc_type: str | None = None
    correspondent: str | None = None
    doc_date: date | None = None
    amount: float | None = None
    currency: str | None = None
    due_date: date | None = None
    asn: int | None = None
    asn_range_id: str | None = Field(None, description="The ASN's number range (paper.ranges)")
    asn_label: str | None = Field(None, description="The ASN as the label shows it, with the range's prefix: 'ASN 00012', 'F-00012'")
    paper_location: str | None = None
    destroy_after: date | None = None
    tags: list[TagOut] = []
    custom_fields: list[CustomValue] = Field([], description="Custom fields: in lists the ones with a value, in document.get every field "
                                                             "of the document's space (value null when empty)")
    snippet: str | None = None
    created_at: datetime
    deleted_at: datetime | None = None
    owner_app: str = Field("docs", description="Who owns the document: docs, or another app (erp) that stored it with its service token")
    external_ref: ExternalRef | None = Field(None, description="The owning app's record this document belongs to (at most one)")
    bound_at: datetime | None = Field(None, description="When the owning app confirmed it (document.bind); unbound app documents go "
                                                        "to the trash after DOCS_APP_BIND_HOURS")
    rotation: dict[str, int] = Field({}, description="Display rotation per page, clockwise ({\"1\": 180}); the original is unchanged")


class PdfPasswordRef(BaseModel):
    id: str
    scope: str = Field(description="document | space")
    label: str


class DocumentDetail(DocumentSummary):
    text: str | None = None
    text_source: str | None = None
    note: str | None = None
    fields: dict = {}
    suggestions: dict = {}
    source: str
    files: list[FileOut] = []
    check: CheckOut | None = Field(None, description="Only in the answer of document.upload: the file check")
    rotation_proposed: dict[str, dict] = Field({}, description="Rotations the orientation detection proposes, not taken yet: "
                                                               "{page: {angle, confidence}} (document.rotate with proposal accept/dismiss)")
    form_fields: int = Field(0, description="Fields of the PDF's form a person can fill in (document.form, document.form_fill); 0: "
                                            "no form, or not read since forms are known (read again)")
    blank_pages: list[int] = Field([], description="Pages reading found blank (no text, an empty picture); document.merge with "
                                                   "`pages` makes a copy without them, the original stays")
    duplicates: list[DuplicateOut] = Field([], description="Documents of the same space this one looks like (possible duplicates, "
                                                          "never deleted automatically; document.not_duplicate marks a pair as none)")
    incomplete: list[IncompleteOut] = Field([], description="Incomplete scans: this document's pages are all in another one that has more "
                                                           "(role incomplete), or another one's pages are all in this one (role complete); "
                                                           "document.incomplete_accept carries over and moves the incomplete one to the trash, "
                                                           "document.not_incomplete dismisses the hint")
    mail_group: MailGroupOut | None = Field(None, description="Came with a mail: the mail and its other attachments (forwarded as an "
                                                               "attachment: the original mail), as far as I may read them")
    working: dict | None = Field(None, description="The working version (document.working): the PDF to view, download and send; "
                                                   "state ready | original | pending | none")
    pdf_password: PdfPasswordRef | None = Field(None, description="A password-protected PDF: the remembered password that belongs to it "
                                                                  "or opened it (name and scope only, never the password; pdf_password.forget)")
    deadlines: list[dict] = Field([], description="Deadlines and appointments found in the text (notice, objection, expiry, appointment; "
                                                  "deadline_list), open ones as proposals: deadline_accept makes a reminder")


class DocumentList(BaseModel):
    total: int
    items: list[DocumentSummary]


class ListIn(BaseModel):
    q: str | None = Field(None, description="Full text search; prefixes become filters: tag:, korrespondent:/correspondent:, art:/type:, "
                                            "jahr:/year: (2025, 2023-2025, current, last), bereich:/space:, feld:Name=Wert (also ~ < > !=), "
                                            "asn:; -tag: excludes; values with blanks in quotes")
    mode: str = Field("hybrid", description="Search mode: words | meaning | hybrid (words and meaning; meaning needs DOCS_EMBED_URL)")
    expand: bool = Field(True, description="Words also match similar words: umlaut spellings, plural and inflected forms, synonyms, "
                                           "parts of compounds (no AI); a word in quotes only as written")
    expand_ai: bool = Field(False, description="The language model adds more terms per word (only when AI answers questions, job ask)")
    status: str | None = Field(None, description="inbox | filed")
    tag: str | None = Field(None, description="Tag name (also finds the documents of the tags below it, see tags_exact)")
    tags: list[str] = Field([], max_length=100, description="Several tag names; a document must carry all of them")
    tags_any: list[str] = Field([], max_length=100, description="Tag names; a document must carry at least one of them")
    tags_not: list[str] = Field([], max_length=100, description="Tag names; a document must carry none of them")
    tags_exact: bool = Field(False, description="Tag filters (tag, tags, tags_any, tags_not) match only the named tags themselves; by "
                                                "default a tag also stands for every tag below it (Haus finds Haus › Strom)")
    correspondent: str | None = None
    correspondents: list[str] = Field([], max_length=100, description="Several correspondent names; a document may have any of them")
    doc_type: str | None = None
    todo: bool | None = Field(None, description="Only documents with the status tag 'todo'")
    trash: bool = Field(False, description="Show the trash instead")
    space_id: str | None = Field(None, description="Only this space")
    space_ids: list[str] = Field([], max_length=100, description="Only these spaces")
    owner_id: str | None = Field(None, description="Only documents in this person's personal space (the owner of a document is its space)")
    date_from: date | None = Field(None, description="Document date on or after this day")
    date_to: date | None = Field(None, description="Document date on or before this day")
    added_from: date | None = Field(None, description="Added on or after this day")
    added_to: date | None = Field(None, description="Added on or before this day")
    due_from: date | None = Field(None, description="Due date on or after this day")
    due_to: date | None = Field(None, description="Due date on or before this day")
    amount_min: float | None = Field(None, description="Amount at least this (needs `currency`: amounts are only compared within one currency)")
    amount_max: float | None = Field(None, description="Amount at most this (needs `currency`)")
    currency: str | None = Field(None, description="Only documents in this currency (ISO 4217); required with amount_min/amount_max")
    field_filters: list[FieldCond] = Field([], max_length=25, description="Conditions on custom fields; all must hold (at most 25)")
    asn: int | None = Field(None, ge=1, le=999_999_999, description="Archive serial number of the paper original (also found by q = 'ASN 123' "
                                                                  "or 'F-00012')")
    asn_range_id: str | None = Field(None, description="Only ASNs of this number range (paper.ranges)")
    place: str | None = Field(None, description="Paper originals in this box or folder")
    doc_types: list[str] = Field([], max_length=100, description="Several document type codes; a document may have any of them")
    has_asn: bool | None = Field(None, description="Only documents whose paper original is kept (with an ASN)")
    duplicates: bool | None = Field(None, description="Only possible duplicates: documents that look like another one of their space "
                                                      "(same correspondent, date and amount, or very similar text), not marked 'not a duplicate'")
    incomplete: bool | None = Field(None, description="Only incomplete scans: documents whose every page is also in another document of "
                                                      "their space that has more pages (not dismissed)")
    since_days: int | None = Field(None, ge=1, le=3650, description="Only documents added in the last N days")
    year: str | None = Field(None, description="Year of the document date: a calendar year, or 'current' / 'last' = this / last tax year of the country (region.py; UK from 6 April, AU from 1 July …)")
    owner_app: str | None = Field(None, description="docs (default for people) or an app such as erp: its documents, those the app lets "
                                                    "the person read (a service token lists only its own app's documents)")
    external_ref_kind: str | None = Field(None, description="Only documents whose external_ref has this kind (app documents)")
    external_ref_id: str | None = Field(None, description="Only documents whose external_ref has this id (app documents)")
    sort: str = Field("new", description="new (added) | due (due date first) | date (document date) | asn | field:<field id or name> "
                                         "(ascending, empty last) | field:<id or name>:desc")
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)

    @field_validator("year")
    @classmethod
    def _year(cls, v):
        """current, last or a calendar year 1–9999."""
        if v is None or v in ("current", "last") or (v.isdigit() and 1 <= int(v) <= 9999):
            return v
        raise ValueError("year: current, last or a year from 1 to 9999")

    @field_validator("field_filters", mode="before")
    @classmethod
    def _json_conditions(cls, v):
        """In a URL (GET /api/v1/documents) each condition is a JSON object as text: field_filters={"field": …}."""
        import json
        if isinstance(v, str | dict):
            v = [v]
        out = []
        for x in v or []:
            if isinstance(x, str):
                try:
                    x = json.loads(x)
                except ValueError as exc:
                    raise ValueError("field_filters: a JSON object per condition") from exc
            out.append(x)
        return out


class RetentionIn(BaseModel):
    id: str
    destroy_after: date | None = Field(None, description="The new destroy date of the paper original; empty: none (keep the paper)")
    reason: str = Field(min_length=3, max_length=500, description="Why the retention is corrected (kept in the history)")


class UpdateIn(BaseModel):
    id: str
    title: str | None = None
    doc_type: str | None = Field(None, description="Code of the document type, '' to clear")
    correspondent: str | None = Field(None, description="Name, created if new, '' to clear")
    doc_date: date | None = None
    amount: float | None = None
    currency: str | None = Field(None, description="ISO 4217 code (EUR, CHF, USD …; any case); anything else: 400 bad_currency")
    due_date: date | None = None
    asn: int | None = Field(None, ge=1, le=999_999_999, description="ASN in the document's number range (its range, else the range document.assign_asn "
                                              "would choose); 409 asn_taken when used")
    paper_location: str | None = None
    destroy_after: date | None = Field(None, description="Destroy date of the paper original: set where there is none, or move "
                                                         "it later; earlier or clearing: 409 retention_shorten (use document.retention)")
    note: str | None = None
    fields: dict | None = None
    clear: list[str] = Field([], description="Fields to clear: doc_date, amount, currency, due_date, asn, paper_location, note "
                                             "(destroy_after only while there is none)")


class ApplyIn(BaseModel):
    id: str
    keys: list[str] = Field([], description="Suggestion keys to apply; empty = all")


class TagChangeIn(BaseModel):
    id: str
    add: list[str] = Field([], description="Tag names to add (created as labels if new)")
    remove: list[str] = []
    group: str | None = Field(None, description="Group for tags that are created new")
    source: str | None = Field(None, description="user | ai | rule | mail (an app's name only with its service token); default from "
                               "the caller")


class MoveIn(BaseModel):
    id: str
    space_id: str


class UploadIn(BaseModel):
    space_id: str | None = Field(None, description="Target space; default the personal space")
    filename: str
    content_base64: str = Field(description="File content, base64")
    content_type: str | None = None
    title: str | None = None
    owner_app: str | None = Field(None, description="docs (default), or the app of the service token (erp); anything else than docs "
                                                    "needs that app's service token (403 owner_app)")
    external_ref: ExternalRef | None = Field(None, description="The app's record this document belongs to (service token only)")


class VersionIn(BaseModel):
    id: str = Field(description="Document id")
    filename: str
    content_base64: str = Field(description="File content, base64")
    content_type: str | None = None


class VersionOut(BaseModel):
    document_id: str
    file_id: str
    version: int
    filename: str
    content_type: str
    size_bytes: int
    sha256: str
    check: CheckOut
    document: DocumentDetail


class PageIn(BaseModel):
    id: str
    page: int = Field(1, ge=1, description="1-based page")


class PageOut(BaseModel):
    document_id: str
    page: int
    pages: int
    png_base64: str


class SetTextIn(BaseModel):
    id: str
    text: str
    source: str = Field("external", description="external (agent or other OCR), ocr, ai_ocr")


class TagIn(BaseModel):
    name: str
    kind: str = Field("label", description="label | status")
    color: str = "#5D6878"
    parent_id: str | None = Field(None, description="Put the new label under this label (at most 5 levels; status tags stay at the top)")
    group: str | None = None
    match: str | None = None
    matching: str = "auto"


class TagUpdateIn(BaseModel):
    id: str
    name: str | None = None
    color: str | None = None
    parent_id: str | None = Field(None, description="Put the tag under this label; \"\" moves it to the top level; left out: stays where "
                                                    "it is. Not under itself or a tag below it (400 tag_cycle), at most 5 levels "
                                                    "(tag_too_deep), status tags stay at the top (tag_parent_status)")
    group: str | None = None
    match: str | None = None
    matching: str | None = None


class TagList(BaseModel):
    items: list[TagOut]


class ViewIn(BaseModel):
    name: str = Field(description="1–200 characters")
    query: dict = Field(description="The filters of document.list (q, mode, tags, tags_any, tags_not, status, correspondents, doc_types, "
                                    "date_from/date_to, added_from/added_to, amount_min/amount_max with currency, field_filters, space_id, "
                                    "space_ids, owner_id, duplicates, incomplete, year, since_days, has_asn, sort …); an unknown filter or "
                                    "a value document.list refuses is refused (400 bad_filter or the list's code)")


class ViewIdIn(BaseModel):
    id: str


class ViewUpdateIn(BaseModel):
    id: str
    name: str | None = Field(None, description="New name (own views; 1–200 characters)")
    query: dict | None = Field(None, description="New filters, replacing the old ones (same keys as in view.create); views that come "
                                                 "with Docs keep theirs: copy them first (view.copy)")
    hidden: bool | None = None
    position: int | None = None


class ViewCopyIn(BaseModel):
    id: str
    name: str | None = Field(None, description="Name of the copy (default: the view's name with '(copy)')")


class ViewList(BaseModel):
    items: list[ViewOut]


class NamedOut(BaseModel):
    id: str
    name: str
    code: str | None = None
    match: str | None = None
    matching: str = "auto"
    count: int | None = Field(None, description="Documents (not in the trash)")


class NamedIn(BaseModel):
    name: str
    code: str | None = Field(None, description="Document types: short code, e.g. invoice (default: from the name)")
    match: str | None = None
    matching: str = Field("auto", description="none | any | all | exact | regex | auto")


class MergeIn(BaseModel):
    id: str = Field(description="The one that goes away")
    into: str = Field(description="The one that stays; documents move there")


class MatchIn(BaseModel):
    id: str
    name: str | None = None
    code: str | None = None
    match: str | None = None
    matching: str | None = Field(None, description="none | any | all | exact | regex | auto")


class NamedList(BaseModel):
    items: list[NamedOut]


class InfoOut(BaseModel):
    name: str = "Docs"
    version: str
    database: str
    storage: str
    ocr: dict
    assistant: bool
    keep_capture_metadata: bool
    counts: dict
    render: dict = Field(default_factory=dict, description="The PDF renderer for web pages and Office files (Compose profile "
                         "`render`, DOCS_RENDER_URL): {configured, reachable} – reachable is null without one, else whether it "
                         "answered its health check (kept for a minute)")
    last_update: dict | None = Field(None, description="The last database update: schema versions from/to, when, the backup set made "
                                                        "before it (or skipped: DOCS_SKIP_PRE_MIGRATION_BACKUP=1); administrators only")


class ProposalOut(BaseModel):
    id: str
    command: str
    payload: dict
    actor: str
    status: str
    created_at: datetime
    document_id: str | None = None
    document_title: str | None = None
    space_id: str | None = None
    batch: dict | None = Field(None, description="document.batch / document.batch_undo: count, actions, titles of the documents (the first 50 "
                                                 "the reader may read)")
    result: dict | None = Field(None, description="proposal.decide of a batch: the batch it ran (batch_id, status, change, skip)")
    asks: list[str] = Field([], description="Input the person may give when accepting (proposal.decide `input`), e.g. choose")
    message: str = "Proposal recorded; a person confirms it in Docs."


class ProposalList(BaseModel):
    items: list[ProposalOut]


class DecideIn(BaseModel):
    id: str
    accept: bool
    input: dict | None = Field(None, description="What the person adds when accepting a proposal that needs a choice; only the keys "
                                                 "its command takes here (document.incomplete_accept: {\"choose\": {key: incomplete | "
                                                 "complete}} for the values both documents have differently – a proposal without them "
                                                 "answers 409 conflicts with the list)")


class AuditOut(BaseModel):
    id: int
    at: datetime
    actor: str
    action: str
    document_id: str | None
    detail: dict
    hash: str


class AuditList(BaseModel):
    items: list[AuditOut]
    chain_ok: bool = Field(description="Result of the last integrity run (the chain is checked there, not on every list)")
    chain_checked_at: str | None = None


class AuditIn(BaseModel):
    document_id: str | None = None
    limit: int = Field(100, ge=1, le=1000)


class AskIn(BaseModel):
    question: str = Field(description="Question about the stored documents")
    limit: int = Field(5, ge=1, le=10, description="How many documents to read for the answer")


class AskSource(BaseModel):
    n: int
    id: str
    title: str
    snippet: str | None = None


class CountOut(BaseModel):
    n: int = Field(description="How many documents match (exact; with words to search: at most the search's limit)")
    capped: bool = Field(False, description="More documents may match: the full-text search answers at most its limit")
    query: str = Field(description="The search text with prefixes for the filtered list (/documents?q=…)")
    filters: dict = Field(description="The list's filters it counted with (document.list)")


class AskOut(BaseModel):
    answer: str | None = Field(None, description="Answer of the language model with [n] references; empty without a model. A count "
                                                 "question: the count from the database")
    sources: list[AskSource]
    model: bool
    count: CountOut | None = Field(None, description="A „how many“ question: counted by the database with the list's filters, never by "
                                                     "the language model")
