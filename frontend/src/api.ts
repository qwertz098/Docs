// Typed calls to the Docs API (/api/v1, see /docs for Swagger). All of them go through the one client in lib/http.
import { http, send } from './lib/http'

export { ApiError, NetworkError } from './lib/http'

/** parent_id: the tag above (a filter on it also finds this tag's documents); count: documents carrying the tag itself,
 *  count_tree: with the tags below it (each document once); path: "Parent › Child" (tag.list). */
export type Tag = { id: string; name: string; kind: 'label' | 'status'; color: string; group?: string | null; match?: string | null; matching?: string; source?: string | null; source_app?: boolean; count?: number | null
  parent_id?: string | null; count_tree?: number | null; path?: string | null }
export type Source = { id: string; name: string; kind: string; path: string; username?: string | null; has_password: boolean; recursive: boolean; subfolder_tags: boolean; tags: string[]; after: string; interval_min: number; enabled: boolean; last_run_at?: string | null; last_error?: string | null; shared_inbox?: boolean; m365?: M365 | null; separator_sheets?: boolean; drop_blank_pages?: boolean }
export type M365 = { client_id: string; tenant: string; cloud: string; signed_in: boolean; account?: string | null; drive_id?: string | null; item_id?: string | null; signin_pending: boolean; writes: boolean }
export type M365Browse = { drives: { id: string; name: string; kind: string; owner?: string | null }[]; drive_id?: string | null; item_id?: string | null; path?: string | null; parent_id?: string | null; folders: { id: string; name: string; children?: number | null }[] }
export type OcrLang = { lang: string; size: number; builtin: boolean; installed: boolean }
export type OcrLanguages = { builtin: string[]; installed: OcrLang[]; available: OcrLang[]; folder: string; writable: boolean; source: string
  job: { state: string; langs: string[]; current?: string | null; done_bytes: number; total_bytes: number; fetched: string[]; failed: Record<string, string> } }
export type FileInfo = { id: string; role: string; version: number; filename: string; content_type: string; size_bytes: number; sha256: string; pages?: number | null; check_result?: string | null; created_at?: string; created_by?: string | null
  /** A file Docs made, not an original: copied pages (split, merge, separator sheets), the unlocked copy of a locked PDF
   *  or the PDF the renderer made of a web page or an Office file ('rendered', `source`: html, word, excel, powerpoint, opendocument). */
  /** role 'original': the original file of a document merged into this one (bit for bit), and which document it was. */
  original_of?: { document_id: string; title: string; role: string; version: number } | null
  derived?: { how: 'split' | 'merge' | 'separator' | 'unlocked' | 'rendered' | string; source?: string | null; from?: { document_id: string; file_id: string; sha256: string; pages: number[]; unlocked?: boolean }[]; hidden?: number } | null }
/** "Looks like …": a possible duplicate in the same space (never deleted automatically). */
export type Duplicate = { id: string; title: string; reason: 'facts' | 'text' | 'facts+text' | string; score?: number | null; doc_date?: string | null; created_at?: string | null }
/** An incomplete scan: every page of one document is also in the other one, which has more (role: what this document is). */
export type Incomplete = { id: string; title: string; role: 'incomplete' | 'complete'; extra_pages: number[]; pages: number; doc_date?: string | null; created_at?: string | null }
/** A PDF form (document.form): its fields to fill in; filling in stores a copy as the next version. */
export type FormField = { name: string; label: string; type: 'text' | 'checkbox' | 'radio' | 'choice' | 'signature'; value: string; options: string[]
  readonly: boolean; multiline: boolean; max_len?: number | null; combo: boolean; page?: number | null
  /** choice: what each entry shows, when it differs from the value written */
  option_labels?: string[]; signed?: boolean
  /** where it is on its page(s): [left, top, width, height] as shares of the page as shown */
  boxes?: { page: number; rect: [number, number, number, number]; state?: string | null }[] }
export type PdfForm = { document_id: string; version: number; fields: FormField[]; xfa: boolean }
/** document.merge: the new document (a preview with an empty id for dry_run), what it took from the sources, where they
 *  differ (a choice of one source's value, or none), and the sources moved to the trash. */
export type MergeOut = DocDetail & { state: 'preview' | 'done' | 'undone' | 'undo_preview'; carry: { key: string; value?: string | null }[]
  conflicts: { key: string; options: { document_id: string; value?: string | null }[] }[]; trashed: string[]; absorbed?: string[]; restored?: string[] }
/** What accepting an incomplete scan carries over to the complete document, and where both have different values. */
export type IncompleteAccept = { id: string; other_id: string; status: 'preview' | 'done' | 'undone' | 'undo_preview'; carry: { key: string; value?: string | null }[]
  conflicts: { key: string; incomplete?: string | null; complete?: string | null }[]; document?: DocDetail | null }
/** Why a suggestion was made: a matching rule, the name occurring, or words learned in this space (Settings › Learned). */
export type Why = { kind: 'tag' | 'correspondent' | 'doc_type'; id: string; name: string; by: 'rule' | 'name' | 'learned'; words?: string[] }
export type Suggestion = { value: unknown; source: string; check: 'found' | 'check'; existing?: boolean; why?: Why }
export type TagSug = { name: string; group?: string | null; existing: boolean; source: string; why?: Why }
export type DocSummary = {
  id: string; space_id?: string | null; title: string; status: 'inbox' | 'filed'; doc_type?: string | null; correspondent?: string | null; doc_date?: string | null
  amount?: number | null; currency?: string | null; due_date?: string | null; asn?: number | null; paper_location?: string | null; destroy_after?: string | null; tags: Tag[]
  /** The ASN's number range and the label as printed ("ASN 00012", "F-00012"). */
  asn_range_id?: string | null; asn_label?: string | null
  /** Custom fields: in lists the ones with a value, in one document every field of its space (value null when empty). */
  custom_fields?: CustomValue[]
  snippet?: string | null; created_at: string; deleted_at?: string | null
  // ERP link: a document another app owns (read only here; the app decides who may read it)
  owner_app?: string; external_ref?: { app?: string | null; kind: string; id: string } | null; bound_at?: string | null
  /** Display rotation per page, clockwise ({"1": 180}); the original is unchanged. */
  rotation?: Record<string, number>
}
export type DocDetail = DocSummary & {
  text?: string | null; text_source?: string | null; note?: string | null; fields: Record<string, unknown>
  suggestions: Record<string, Suggestion | TagSug[] | string[]>; source: string; files: FileInfo[]
  /** Rotations the orientation detection proposes, not taken yet. */
  rotation_proposed?: Record<string, { angle: number; confidence?: number | null }>
  /** Pages reading found blank (no text, an empty picture) */
  blank_pages?: number[]
  /** Fields of the PDF's form a person can fill in (document.form); 0: no form. */
  form_fields?: number
  duplicates?: Duplicate[]
  incomplete?: Incomplete[]
  /** Came with a mail: the mail itself and its other attachments, as far as I may open them (the rest only counted). */
  mail_group?: MailGroup | null
  /** A locked PDF: the remembered password that belongs to it or opened it (name and scope only, never the value). */
  pdf_password?: { id: string; scope: 'document' | 'space'; label: string } | null
  /** The working version (document.working): the PDF to view, download and send; the original stays as it is. */
  working?: Working | null
  /** Deadlines and appointments found in the text (open: a proposal; accepted: a reminder was made). */
  deadlines?: Deadline[]
}
export type Working = {
  /** ready: stored · original: the original is it · pending: being made in the background · none: no pages */
  state: 'ready' | 'original' | 'pending' | 'none'
  pages_with_text_layer: number[]; turned: number[]; left_out: string[]
  kept_as_is?: 'e-invoice' | 'signed' | null; reason?: string | null; made_at?: string | null
  /** Made from the unlocked copy of a password-protected PDF: downloads take the original. */
  protected?: boolean
  /** Active content was looked for and left out: it may be shown in the browser's PDF viewer. */
  viewable?: boolean
  /** A readable PDF Docs laid out from an XML e-invoice's data (the XML is the original). */
  from_einvoice?: boolean
}
export type MailGroup = {
  subject: string; part: 'mail' | 'attachment'; mail?: { id: string; title: string } | null; mail_kept: boolean
  attachments: { id: string; title: string }[]; hidden: number
}
/** A remembered password of locked PDFs in a space's settings; the value is never sent. */
export type PdfPassword = { id: string; scope: 'document' | 'space'; label: string; document_id?: string | null; document_title?: string | null
  created_at: string; created_by: string; last_used_at?: string | null; opened_count: number; usable: boolean
  /** A known password of the space: stored locked documents it opened when remembered, and whether it is still at it. */
  stored_opened?: number; stored_pending?: boolean }
/** A deadline found in a document (deadlines.py): notice, objection, expiry, appointment or other. */
export type Deadline = { id: string; document_id: string; document_title: string; kind: 'notice' | 'objection' | 'expiry' | 'appointment' | 'other'
  day: string; time?: string | null; text?: string | null; check: 'found' | 'check'; source: 'rules' | 'llm'; status: 'open' | 'accepted' | 'dismissed'
  reminder_id?: string | null; remind_on: string }
/** The AI's proposal for a custom field (suggestions._custom, aifields.py). */
export type FieldProposal = { value: unknown; name: string; type: FieldType; source: string; check: 'found' | 'check' }
/** One turn of a conversation about documents (document.ask; kept in the browser tab, not on the server). */
export type AskTurn = { role: 'user' | 'assistant'; text: string }
export type DocAskSource = { n: number; id: string; title: string; page?: number | null; snippet: string }
export type DocAskOut = { answer?: string | null; sources: DocAskSource[]; model: boolean; model_name: string; cut: boolean }
/** A hint to the AI for a space and/or document type (ai_hints.py). */
export type AiHint = { id: string; space_id?: string | null; space_name?: string | null; doc_type?: string | null; doc_type_name?: string | null; text: string; updated_by?: string | null; updated_at?: string | null }
export type DeadlineJob = { status: 'idle' | 'running' | 'done' | 'failed'; total: number; done: number; found: number; use_ai: boolean; errors: number; started_at?: string | null; finished_at?: string | null }
export type UnlockOpts = { remember?: boolean; remember_for?: 'document' | 'space'; label?: string }
export type LinkKind = 'reply' | 'reply_to' | 'split_from' | 'split_into' | 'merged_from' | 'merged_into' | 'refers_to' | 'referred_by'
/** Typed custom fields per space (Settings › Filing › Fields). */
export type FieldType = 'text' | 'number' | 'money' | 'date' | 'boolean' | 'select' | 'url' | 'document'
export type FieldDef = { id: string; space_id: string; name: string; type: FieldType; currency?: string | null; options: string[]; position: number; used: number
  /** The AI may propose values (as suggestions), with an optional hint what to look for. */
  ai_suggest?: boolean; ai_hint?: string }
export type Money = { amount: number; currency: string }
export type CustomValue = { field_id: string; name: string; type: FieldType; value: string | number | boolean | Money | null; link_title?: string | null }
/** A condition on a custom field in document.list (field_filters). */
export type FieldCond = { field: string; op: 'eq' | 'ne' | 'lt' | 'gt' | 'contains' | 'empty' | 'not_empty'; value?: unknown; currency?: string }
/** An ASN number range: the default one and those of a space or a box. */
export type AsnRange = { id: string; name: string; prefix: string; separator: string; digits: number; next_number: number; space_id?: string | null; box?: string | null
  location?: string | null; default: boolean; papers: number; example: string }
export type View = { id: string; name: string; query: Record<string, unknown>; count: number; builtin?: string | null; hidden?: boolean; position?: number | null; previews?: string[]; period?: string | null }
export type Info = { version: string; database: string; ocr: { engine: string; llm: boolean; embeddings: boolean; mail: boolean; llm_name?: string; embed_name?: string; ocr_ai_name?: string; ocr_languages?: string[]; ocr_languages_missing?: string[] }; assistant: boolean; keep_capture_metadata: boolean; counts: Record<string, number>
  /** The PDF renderer for web pages and Office files (profile render): reachable is null without one. */
  render?: { configured: boolean; reachable: boolean | null }
  /** The last database update (administrators): schema versions, the backup set made before it. */
  last_update?: { from: number; to: number; at: string; backup?: string | null; skipped: boolean; docs_version?: string } | null }
/** "What's new" after an update: per version the keys of its short texts (locales wn_<key>). */
export type WhatsNew = { version: string; show: boolean; entries: { version: string; keys: string[] }[] }
export type Proposal = { id: string; command: string; payload: Record<string, unknown>; actor: string; created_at: string; document_id?: string | number | null; document_title?: string | null
  /** What the person may add when accepting (proposal.decide `input`): `choose` for an incomplete scan's differing values. */
  asks?: string[]
  /** document.batch / document.batch_undo: one proposal for a whole group of documents. */
  batch?: { count: number; actions: BatchAction[]; titles: string[]; undo: boolean } | null
  /** After deciding a batch: the batch that ran. */
  result?: { batch_id: string; status: string; change: number; skip: number } | null }
/** One action of a batch (document.batch); the server checks each document as one by one. */
export type BatchAction = { type: 'tag' | 'doc_type' | 'correspondent' | 'object' | 'move' | 'retention' | 'reread' | 'delete' | 'field' | 'workflow' | string
  add?: string[]; remove?: string[]; value?: string; object_id?: string; space_id?: string; destroy_after?: string; workflow_id?: string
  /** field: the custom field (id or name) and its value (null clears). */
  field?: string; field_value?: unknown }
export type BatchDoc = { id: string; title?: string | null; outcome: string; reason?: string | null; changes: string[] }
/** A batch: its preview, its run (with progress while it runs in the background) or its undo. */
export type BatchOut = { id: string; command: string; status: 'preview' | 'running' | 'done' | 'failed' | 'undoing' | 'undone' | 'undo_preview' | string
  actions: BatchAction[]; workflow_id?: string | null; total: number; done: number; change: number; same: number; skip: number; reasons: Record<string, number>
  per_action: { type: string; change: number; same: number; skip: number }[]; items: BatchDoc[]; truncated: boolean; not_undoable: string[]; for_agents: string
  undo?: { undone: number; same: number; left: number; reasons: Record<string, number> } | null; message?: string | null }
export type Mailbox = {
  id: string; name: string; host: string; port: number | null; security: 'ssl' | 'starttls' | 'none' | string; username?: string | null; has_password: boolean; folder: string
  only_keyword?: string | null; interval_min: number; read_only: boolean; sync_tags: boolean; store_mail: boolean; mark_filed: boolean
  filed_keyword: string; enabled: boolean; last_run_at?: string | null; last_error?: string | null
  kind?: string; m365?: M365Mail | null
  tags?: string[]  // every document from this mailbox gets them, e.g. Sent: outgoing
}
export type M365Mail = { client_id: string; tenant: string; cloud: string; signed_in: boolean; account?: string | null; signin_pending: boolean; writes: boolean
  folder_id?: string | null; after: string; move_to: string; category: string; only_category?: string | null; categories: Record<string, string>; seen_categories: string[] }
export type MailFolders = { folder_id?: string | null; path?: string | null; parent_id?: string | null; folders: { id: string; name: string; children: number; total?: number | null; unread?: number | null }[] }
export type Named = { id: string; name: string; code?: string | null; match?: string | null; matching: string; count?: number | null }
export type Cond = { field: string; op: string; value?: unknown }
export type Action = { type: string; [k: string]: unknown }
export type Workflow = { id?: string; name: string; enabled: boolean; position: number; trigger: Record<string, unknown>; conditions: Cond[]; actions: Action[]; space_id?: string | null; created_by?: string | null }
export type Channel = { id: string; kind: string; name: string; config: Record<string, unknown>; minimal: boolean; enabled: boolean; external: boolean }
export type Held = { id: string; filename: string; size: number; reason: string; source: string; created_at: string; user?: string | null
  /** an app's file (ERP link): name and reference hidden; only the app releases it, a person may discard it */
  owner_app?: string | null; app_file?: boolean }
export type User = { id: string; name: string; login: string; email?: string | null; is_admin: boolean; active: boolean; has_password: boolean; must_change_password?: boolean }
/** Access group: read or write on spaces, inherited by its members (members and spaces only for administrators). */
export type Group = { id: string; name: string; description?: string | null; sync: boolean; members: { user_id: string; name: string; login: string; active: boolean }[]; spaces: { space_id: string; name: string; kind: string; access: string }[] }
/** Where a shared-inbox document should go: from the address block of the letter, or set by hand. */
export type Recipient = { space_id: string | null; name: string | null; kind: string | null; score: number; sure: boolean; held?: boolean; candidates: { space_id: string; name: string; kind: string; score: number }[] }
export type ScanSettings = { inbox_visibility: 'admins' | 'all'; personal_folders: boolean; shared_inbox_space_id?: string | null; personal_root?: string }
/** Whom a reminder or a workflow's notify step reaches ("To"); empty: the person who set it. */
export type Target = { type: 'person' | 'space' | 'group' | 'doc_space'; id?: string; who?: 'read' | 'write' }
export type Targets = { me: string; people: { id: string; name: string }[]; spaces: { id: string; name: string; kind: string }[]; groups: { id: string; name: string }[] }
export type Reminder = { id: string; document_id: string; document_title: string; day: string; hour: number; message: string; to: Target[]; to_labels: string[]; created_by?: string | null; created_by_name?: string | null; sent_at?: string | null; told?: number | null }
/** What Docs read in a letter for a reply. */
export type Letter = { language: string; recipient: string[]; references: Record<string, string>; letter_date?: string | null; request: string; deadline?: string | null }
export type ReplyQuestion = { key: string; kind: 'choice' | 'date' | 'text' | 'bool'; text?: string | null; options: string[]; when?: Record<string, string[]> | null; optional?: boolean }
export type ReplyAi = 'off' | 'not_confirmed' | 'confirm' | 'used' | 'error'
export type ReplyPrep = Letter & { questions: ReplyQuestion[]; sender: string[]; own_address_missing: boolean; space_id?: string | null; ai: ReplyAi; ai_model: string; ai_note?: string | null }
export type Draft = { language: string; sender: string[]; recipient: string[]; place_date: string; subject: string; references: string; salutation: string; body: string; closing: string; signature: string }
export type DraftOut = Draft & { ai: ReplyAi; ai_model: string; ai_note?: string | null; text: string; mail_subject: string; mail_body: string; pdf_ok: boolean
  /** zh or ja: the font a PDF needs and that is not loaded yet (an administrator loads it: installFont). */
  font_needed?: string | null }
export type Letterhead = { id: string; name: string; street: string; postal_code: string; city: string; country: string; email: string; phone: string; signature: string; stored: boolean; may_edit: boolean }
/** A connected desktop app (Settings › Desktop app); `code` while the approval waits for the app. */
// Administration › Apps: service tokens of other apps and the app links (where Docs asks each app who may read its documents)
export type AppToken = { id: string; app: string; name: string; created_at: string; created_by?: string | null; last_used_at?: string | null }
/** `source` env: set in the server's environment (env_url / env_token), changed only there; settings: set on the page. */
export type AppLink = { app: string; url?: string | null; token: boolean; asks: boolean; source: 'env' | 'settings'; env_url: string; env_token: string
  by?: string | null; at?: string | null; plain_external?: boolean; shadowed?: boolean }
export type AppLinkTest = { app: string; result: 'ok' | 'no_link' | 'unauthorized' | 'status' | 'shape' | 'unreachable' }
/** `admin_form`: DOCS_APP_LINKS_ADMIN=1 lets administrators set links; otherwise each app registers its own. */
export type AppStatus = { tokens: AppToken[]; env_apps: string[]; env_problems: string[]; links: AppLink[]; link_problems: string[]; erp_attached: boolean
  mailboxes: number; admin_form: boolean; no_sign_in?: boolean; bind_hours: number; documents: Record<string, number>; unbound: Record<string, number>
  readers?: Record<string, string[]> }  // apps that let groups read their documents, and the groups that may
export type Device = { id: string; name: string; connected: boolean; code?: string | null; created_at: string; last_used_at?: string | null
  expires_at?: string | null; login?: string | null; person?: string | null; read?: boolean; read_since?: string | null }
export type Variant = { id: number; variant: string; space_id: string; name: string; count: number; sure: boolean }
export type LearnedEntry = { key: string; kind: 'tag' | 'correspondent' | 'doc_type'; id: string; name: string; words: string[]; documents: number; used: number; last_used?: string | null; corrected: number; forgotten: number }
export type CostEntry = { key: string; kind: string; kind_name: string; category: string; name: string; words: string[]; documents: number; corrected: number; forgotten: number }
export type LearnedSpace = { space_id: string; name: string; kind: string; suggestions: LearnedEntry[]; variants: Variant[]; costs: CostEntry[] }
export type Learned = { spaces: LearnedSpace[]; all_variants?: Variant[] | null; filing_rules: string[] }
export type Senders = { user_id: string; own: string[]; allowed: string[]; pending: string[]; confirm_by: 'mail' | 'admin' }
export type Secret = { local?: string | null; address?: string | null; only: boolean }
/** An object kind (property, vehicle, …) with its cost categories; built-in categories are translated by key. */
export type ObjCategory = { key: string; name: string; match?: string | null; builtin: boolean }
export type ObjKind = { id: string; code: string; name: string; reference?: 'area' | 'odometer' | null; builtin: boolean; categories: ObjCategory[] }
export type Obj = { id: string; name: string; kind_id: string; kind: string; kind_name: string; reference?: 'area' | 'odometer' | null; space_id: string
  address?: string | null; plate?: string | null; area?: number | null; note?: string | null; tag_id?: string | null; tag?: string | null
  documents: number; proposed: number; writable: boolean
  /** this_year, last_year and the table's totals are in `currency`; costs in other currencies are never added to them. */
  currency?: string | null; this_year?: number | null; last_year?: number | null
  this_year_others?: Record<string, number>; last_year_others?: Record<string, number> }
export type CostWhy = { key: string; by: 'learned' | 'rule' | 'name'; words: string[] }
export type Cost = { id: string; document_id: string; title: string; doc_date?: string | null; amount?: number | null; currency?: string | null
  period_from?: string | null; period_to?: string | null; category?: string | null; odometer?: number | null; state: 'proposed' | 'confirmed' | 'ignored'
  suggested?: { category?: CostWhy | null; period?: string; doc_type?: 'reminder' | 'credit_note' | null } | null }
export type CostTable = { years: number[]; categories: string[]; values: Record<string, Record<string, number>>; totals: Record<string, number>
  per_unit: Record<string, number>; km: Record<string, number>; currency?: string | null
  /** Costs in other currencies than `currency`: totals per currency and year. */
  others?: Record<string, Record<string, number>> }
export type ObjDetail = Obj & { costs: Cost[]; documents_list: DocSummary[]; table: CostTable }
/** A bank exchange file kept as a document, read as a table (statement or payment file). */
export type BankRow = { date?: string | null; value_date?: string | null; amount?: number | null; currency?: string | null; name?: string | null; iban?: string | null; purpose?: string | null; reference?: string | null }
export type BankFile = { document_id: string; kind: 'statement' | 'payment'; format: string; account_iban?: string | null; holder?: string | null; currency?: string | null
  period_from?: string | null; period_to?: string | null; execution_date?: string | null; total?: number | null; total_others?: Record<string, number>; count: number
  closing_balance?: number | null; closing_date?: string | null; rows: BankRow[]; truncated: boolean }
/** The TSE code of a German receipt (KassenSichV), read locally by the server (field `_receipt`, receipt.read_qr).
 *  `amounts`: gross per VAT category (normal 19 %, reduced 7 %, average_24_1_3 10.7 %, average_24_1_2 5.5 %, zero). */
export type ReceiptData = { kind?: string | null; process_type?: string | null; date?: string; time?: string; amounts?: Record<string, number>
  total?: number; currency?: string; payments?: { type: 'cash' | 'non_cash' | 'other'; name: string; amount: number; currency: string }[]
  client_serial?: string | null; tse_serial?: string; transaction?: string | null; signature_counter?: string | null; warnings: string[] }
/** What a QR code holds: a link (an https one can be fetched on request), a receipt's TSE code, or other text. */
export type QrCode = { text: string; kind: 'url' | 'receipt' | 'text'; url?: string | null; host?: string | null; fetchable: boolean
  problem?: 'https_only' | 'bad_url' | 'private_address' | null; receipt?: ReceiptData | null }
/** An e-invoice kept as a document (XRechnung XML, or a PDF with the invoice XML attached), read by werkbank-einvoice. */
export type EInvoiceParty = { name?: string | null; vat_id?: string | null; tax_number?: string | null; street?: string | null; zip?: string | null; city?: string | null
  country?: string | null; email?: string | null; iban?: string | null; bic?: string | null }
export type EInvoiceLine = { pos?: string | null; text?: string | null; description?: string | null; seller_item_id?: string | null; qty?: number | null; unit?: string | null
  unit_price?: number | null; net?: number | null; tax_rate?: number | null; tax_category?: string | null }
export type EInvoice = { document_id: string; embedded: boolean; warnings: string[]; warning_codes: string[]
  result: { format: 'cii' | 'ubl' | string; profile?: string | null; number?: string | null; type_code?: string | null; issue_date?: string | null; due_date?: string | null
    payment_terms?: string | null; currency?: string | null; seller: EInvoiceParty; buyer: EInvoiceParty; buyer_reference?: string | null; order_reference?: string | null
    lines: EInvoiceLine[]; tax_groups: { rate?: number | null; basis?: number | null; tax?: number | null; category?: string | null }[]
    totals: { net?: number | null; tax?: number | null; gross?: number | null; due?: number | null }; confidence: number } }
/** A mail kept as a document (.eml, .msg) as the server reads it: headers, the body as plain text, the attachments' names. */
export type MailView = { document_id: string; format: 'eml' | 'msg' | string; subject?: string | null; sender?: string | null; to?: string | null; cc?: string | null
  date?: string | null; body: string; body_kind: 'plain' | 'html' | 'rtf' | string; attachments: { name: string; content_type: string; size: number }[]; notes: string[] }
export type BankDirectory = { iban_countries: string[]; bank_countries: string[]; national_check: string[]; source?: string | null; bundesbank_file: boolean }
/** stats.overview: numbers of the documents the person may read (space, range of years of the document date). */
export type StatsAmount = { period: string; total: number; credits: number; count: number }
export type Stats = {
  total: number; undated: number; year_from: number; year_to: number; years: number[]; period: 'month' | 'year'
  per_period: { period: string; added: number; dated: number }[]
  types: { id: string; name: string; code?: string | null; count: number }[]; untyped: number
  correspondents: { id: string; name: string; count: number }[]; no_correspondent: number
  /** count: with the tags below it (each document once); own: the tag itself; below: how many tags are under it */
  tags: { id: string; name: string; path: string; color: string; count: number; own: number; below: number }[]
  amounts: { currency: string; total: number; count: number; periods: StatsAmount[]; years: StatsAmount[] }[]
  due: { next30: number; next90: number; overdue_unpaid: number }
  stack: { size: number; oldest_days?: number | null; ages: Record<'week' | 'month' | 'quarter' | 'older', number> }
  storage: { bytes: number; files: number; documents: number }
  recognition: { used: number; corrected: number; accepted_share?: number | null }
  text_sources: Record<string, number>; computed_at: string
}
export type UploadResult = { added: DocDetail[]; errors: { filename: string; message: string; status?: number; code?: string; document_id?: string }[] }

export const api = {
  info: () => http.get<Info>('/info'),
  stats: (q: { space_id?: string; year_from?: number; year_to?: number; top?: number }) => http.get<Stats>('/stats', q),
  whatsNew: () => http.get<WhatsNew>('/whats-new'),
  whatsNewSeen: () => http.post<{ ok: boolean }>('/whats-new/seen', {}),
  list: (q: Record<string, unknown>) => http.get<{ total: number; items: DocSummary[] }>('/documents', q),
  get: (id: string) => http.get<DocDetail>(`/documents/${id}`),
  update: (id: string, body: Record<string, unknown>) => http.patch<DocDetail>(`/documents/${id}`, body),
  retention: (id: string, destroy_after: string | null, reason: string) => http.post<DocDetail>(`/documents/${id}/retention`, { destroy_after, reason }),
  apply: (id: string, keys: string[] = []) => http.post<DocDetail>(`/documents/${id}/apply-suggestions`, { keys }),
  file: (id: string) => http.post<DocDetail>(`/documents/${id}/file`),
  unfile: (id: string) => http.post<DocDetail>(`/documents/${id}/unfile`),
  tag: (id: string, add: string[], remove: string[] = [], group?: string | null) => http.post<DocDetail>(`/documents/${id}/tags`, { add, remove, group }),
  createTag: (b: Record<string, unknown>) => http.post<Tag>('/tags', b),
  updateTag: (id: string, b: Record<string, unknown>) => http.patch<Tag>(`/tags/${id}`, b),
  correspondents: () => http.get<{ items: Named[] }>('/correspondents'),
  docTypes: () => http.get<{ items: Named[] }>('/doc-types'),
  /** kind: correspondents | doc-types | tags */
  createNamed: (kind: string, b: Record<string, unknown>) => http.post<Named>(`/${kind}`, b),
  updateNamed: (kind: string, id: string, b: Record<string, unknown>) => http.patch<Named>(`/${kind}/${id}`, { id, ...b }),
  deleteNamed: (kind: string, id: string) => http.del(`/${kind}/${id}`),
  mergeNamed: (kind: string, id: string, into: string) => http.post(`/${kind}/${id}/merge`, { id, into }),
  assignAsn: (id: string, asn?: number, range_id?: string) => http.post<DocDetail>(`/documents/${id}/asn`, { ...(asn ? { asn } : {}), ...(range_id ? { range_id } : {}) }),
  fields: (space_id?: string) => http.get<{ items: FieldDef[] }>('/fields', space_id ? { space_id } : undefined),
  saveField: (b: Partial<FieldDef>) => http.post<FieldDef>('/fields', b),
  deleteField: (id: string) => http.del(`/fields/${id}`),
  setFields: (id: string, values: Record<string, unknown>) => http.post<DocDetail>(`/documents/${id}/fields`, { values }),
  ranges: () => http.get<{ items: AsnRange[] }>('/paper/ranges'),
  saveRange: (b: Partial<AsnRange>) => http.post<AsnRange>('/paper/ranges', b),
  deleteRange: (id: string) => http.del(`/paper/ranges/${id}`),
  buttons: (id: string) => http.get<{ items: { id: string; name: string }[] }>(`/documents/${id}/buttons`),
  press: (id: string, workflow_id: string) => http.post<DocDetail>(`/documents/${id}/press`, { workflow_id }),
  workflows: () => http.get<{ items: Workflow[] }>('/workflows'),
  saveWorkflow: (w: Workflow) => http.post<Workflow>('/workflows', w),
  deleteWorkflow: (id: string) => http.del(`/workflows/${id}`),
  channels: () => http.get<{ items: Channel[]; calendar_url: string; calendar_expires?: string | null; vapid_public_key: string; available: string[] }>('/notify/channels'),
  renewCalendar: () => http.post<{ calendar_url?: string }>('/notify/calendar/renew'),
  saveChannel: (c: Partial<Channel>) => http.post<Channel>('/notify/channels', c),
  deleteChannel: (id: string) => http.del(`/notify/channels/${id}`),
  testChannel: (id: string) => http.post<{ notes: string[] }>(`/notify/channels/${id}/test`),
  trash: (id: string) => http.del(`/documents/${id}`),
  restore: (id: string) => http.post<DocDetail>(`/documents/${id}/restore`),
  reread: (id: string) => http.post<DocDetail>(`/documents/${id}/reread`),
  working: (id: string) => http.get<Working>(`/documents/${id}/working`),
  tags: () => http.get<{ items: Tag[] }>('/tags'),
  views: () => http.get<{ items: View[] }>('/views'),
  createView: (name: string, query: Record<string, unknown>) => http.post<View>('/views', { name, query }),
  deleteView: (id: string) => http.del(`/views/${id}`),
  updateView: (id: string, b: { name?: string; query?: Record<string, unknown>; hidden?: boolean; position?: number }) => http.patch<View>(`/views/${id}`, { id, ...b }),
  /** An own copy of a view (also one that comes with Docs) to adapt; the original stays. */
  copyView: (id: string, name: string) => http.post<View>(`/views/${id}/copy`, { id, name }),
  sources: () => http.get<{ items: Source[]; m365_defaults?: { client_id: string; tenant: string; cloud: string } }>('/sources'),
  m365SignOut: (id: string) => http.post<Source>(`/sources/${id}/m365/signout`),
  m365Browse: (id: string, b: { drive_id?: string | null; item_id?: string | null; url?: string | null }) => http.post<M365Browse>(`/sources/${id}/m365/browse`, { id, ...b }),
  m365Folder: (id: string, drive_id: string, item_id: string) => http.post<Source>(`/sources/${id}/m365/folder`, { id, drive_id, item_id }),
  ocrLanguages: () => http.get<OcrLanguages>('/ocr/languages'),
  ocrInstall: (langs: string[]) => http.post<OcrLanguages>('/ocr/languages', { langs }),
  ocrRemove: (langs: string[]) => http.post<OcrLanguages>('/ocr/languages/remove', { langs }),
  saveSource: (b: Record<string, unknown>) => http.post<Source>('/sources', b),
  deleteSource: (id: string) => http.del(`/sources/${id}`),
  runSource: (id: string) => http.post<{ found: number; documents: number; failed: number; errors: string[] }>(`/sources/${id}/run`),
  tasks: () => http.get<{ total: number; items: DocSummary[] }>('/tasks'),
  proposals: () => http.get<{ items: Proposal[] }>('/proposals'),
  decide: (id: string, accept: boolean, input?: Record<string, unknown>) => http.post<Proposal>(`/proposals/${id}/decide`, { id, accept, ...(input ? { input } : {}) }),
  /** Questions about one document or a selection, with the conversation so far. */
  askDocs: (ids: string[], question: string, history: AskTurn[]) => http.post<DocAskOut>('/documents/ask', { ids, question, history }),
  suggestFields: (id: string) => http.post<DocDetail>(`/documents/${id}/suggest-fields`),
  deadlines: (q: { document_id?: string; status?: string } = {}) => http.get<{ items: Deadline[] }>('/deadlines', q),
  scanDeadlines: (id: string, use_ai = false) => http.post<{ items: Deadline[] }>(`/documents/${id}/deadlines/scan`, { id, use_ai }),
  acceptDeadline: (id: string, b: { to?: Target[]; day?: string; hour?: number; message?: string } = {}) => http.post<Deadline>(`/deadlines/${id}/accept`, { id, ...b }),
  dismissDeadline: (id: string) => http.post(`/deadlines/${id}/dismiss`),
  deadlineBackfill: (use_ai: boolean) => http.post<DeadlineJob>('/deadlines/backfill', { use_ai }),
  deadlineBackfillStatus: () => http.get<DeadlineJob>('/deadlines/backfill'),
  aiHints: () => http.get<{ items: AiHint[] }>('/ai/hints'),
  saveAiHint: (b: { id?: string; space_id?: string | null; doc_type?: string | null; text: string }) => http.post<AiHint>('/ai/hints', b),
  deleteAiHint: (id: string) => http.del(`/ai/hints/${id}`),
  ask: (question: string) => http.post<{ answer?: string | null; model: boolean; sources: { n: number; id: string; title: string; snippet?: string | null }[];
    count?: { n: number; capped: boolean; query: string } | null }>('/ask', { question }),
  audit: (document_id: string) => http.get<{ items: { id: number; at: string; actor: string; action: string; detail?: { batch?: string; undo?: boolean } }[]; chain_ok: boolean }>('/audit', { document_id }),
  /** Many documents at once: `dry_run` previews, `preview_id` runs exactly that preview. */
  batch: (b: { ids?: string[]; filter?: Record<string, unknown>; preview_id?: string; actions?: BatchAction[]; dry_run?: boolean }) => http.post<BatchOut>('/documents/batch', b),
  batchStatus: (id: string) => http.get<BatchOut>(`/batches/${id}`),
  batchUndo: (id: string, dry_run = false) => http.post<BatchOut>(`/batches/${id}/undo`, { id, dry_run }),
  applyWorkflow: (id: string, b: { dry_run?: boolean; preview_id?: string }) => http.post<BatchOut>(`/workflows/${id}/apply`, { id, ...b }),
  mailboxes: () => http.get<{ items: Mailbox[]; m365_defaults?: { client_id: string; tenant: string; cloud: string } }>('/mailboxes'),
  saveM365Mailbox: (b: Record<string, unknown>) => http.post<Mailbox>('/mailboxes/m365', b),
  m365MailFolders: (id: string, folder_id?: string | null) => http.post<MailFolders>(`/mailboxes/${id}/m365/folders`, { id, folder_id: folder_id ?? null }),
  m365MailFolder: (id: string, folder_id: string) => http.post<Mailbox>(`/mailboxes/${id}/m365/folder`, { id, folder_id }),
  m365MailSignOut: (id: string) => http.post<Mailbox>(`/mailboxes/${id}/m365/signout`),
  saveMailbox: (b: Record<string, unknown>) => http.post<Mailbox>('/mailboxes', b),
  deleteMailbox: (id: string) => http.del(`/mailboxes/${id}`),
  testMailbox: (id: string) => http.post<{ messages: number; matching: number; keywords_allowed: boolean }>(`/mailboxes/${id}/test`),
  fetchMailbox: (id: string) => http.post<{ new: number; documents: number; failed: number; errors: string[] }>(`/mailboxes/${id}/fetch`),
  quarantine: async () => { const r = await http.get<Held[] | { items: Held[] }>('/quarantine'); return Array.isArray(r) ? r : r.items },
  release: (id: string) => http.post<{ document_id: string; readable?: boolean; space_name?: string | null }>(`/quarantine/${id}/release`),
  discard: (id: string) => http.post(`/quarantine/${id}/discard`),
  users: () => http.get<{ items: User[] }>('/users'),
  saveUser: (b: Record<string, unknown>) => http.post<User>('/users', b),
  resetPassword: (id: string, admin_password: string) => http.post<{ one_time_password: string }>(`/users/${id}/password-reset`, { admin_password }),
  groups: () => http.get<{ items: Group[]; entities?: { id: string; name: string }[]; apps?: { id: string; name: string }[] }>('/groups'),
  saveGroup: (b: { id?: string; name: string; description?: string | null; sync?: boolean }) => http.post<Group>('/groups', b),
  deleteGroup: (id: string) => http.del(`/groups/${id}`),
  groupMember: (id: string, user_id: string, member: boolean) => http.post<Group>(`/groups/${id}/members`, { user_id, member }),
  apps: () => http.get<AppStatus>('/apps'),
  createAppToken: (app: string, name: string) => http.post<AppToken & { token: string }>('/apps/tokens', { app, name }),
  revokeAppToken: (id: string) => http.post(`/apps/tokens/${id}/revoke`),
  /** token: empty keeps the stored one, only while the address stays the same (else 400 token_needed). */
  setAppLink: (app: string, url: string, token: string) => http.post<AppLink>('/apps/links', { app, url, token: token || null }),
  removeAppLink: (app: string) => http.post(`/apps/links/${encodeURIComponent(app)}/remove`),
  testAppLink: (app: string) => http.post<AppLinkTest>(`/apps/links/${encodeURIComponent(app)}/test`),
  devices: () => http.get<{ items: Device[] }>('/devices'),
  approveDevice: (key: string, name: string) => http.post<Device>('/devices', { key, name }),
  removeDevice: (id: string) => http.del(`/devices/${id}`),
  allowDeviceRead: (id: string, read: boolean) => http.put<Device>(`/devices/${id}/read`, { read }),
  installFont: (lang: string) => http.post<{ fonts: { lang: string; installed: boolean }[] }>(`/fonts/${lang}`),
  allDevices: () => http.get<{ items: Device[] }>('/admin/devices'),
  removeAnyDevice: (id: string) => http.del(`/admin/devices/${id}`),
  spaceGroup: (space: string, group_id: string, access: 'read' | 'write' | 'none') => http.post(`/spaces/${space}/groups`, { group_id, access }),
  scanSettings: () => http.get<ScanSettings>('/scan-settings'),
  saveScanSettings: (b: { inbox_visibility: string; personal_folders: boolean }) => http.post<ScanSettings>('/scan-settings', b),
  recipients: () => http.get<{ items: { space_id: string; name: string; kind: string }[] }>('/shared-inbox/recipients'),
  assign: (id: string, space_id: string) => http.post<{ id: string; space_id: string; learned: string[] }>(`/shared-inbox/${id}/assign`, { space_id }),
  move: (id: string, space_id: string) => http.post<DocDetail>(`/documents/${id}/move`, { space_id }),
  sendBack: (id: string) => http.post<{ id: string; space_id: string }>(`/shared-inbox/${id}/return`),
  saveSenders: (b: { user_id?: string; own: string[]; allowed: string[] }) => http.post<Senders>('/inbox/senders', b),
  confirmOwn: (token: string) => http.post<Senders>('/inbox/own/confirm', { token }),
  approveOwn: (user_id: string, address: string, accept: boolean) => http.post<Senders>('/inbox/own/approve', { user_id, address, accept }),
  secret: () => http.get<Secret>('/inbox/secret'),
  saveSecret: (b: { enabled: boolean; only: boolean; rotate?: boolean }) => http.post<Secret>('/inbox/secret', b),
  sharedInbox: () => http.get<{ items: (DocSummary & { recipient?: Recipient | null })[] }>('/shared-inbox'),
  learned: () => http.get<Learned>('/learned'),
  forgetLearned: (space_id: string, key: string) => http.post('/learned/forget', { space_id, key }),
  resetLearned: (space_id: string, section: 'suggestions' | 'variants' | 'costs') => http.post('/learned/reset', { space_id, section }),
  forgetVariant: (id: number) => http.del(`/shared-inbox/variants/${id}`),
  reminders: (q: { document_id?: string; open?: boolean }) => http.get<{ items: Reminder[] }>('/reminders', q),
  saveReminder: (b: { id?: string; document_id: string; day: string; hour?: number; message?: string; to: Target[] }) => http.post<Reminder>('/reminders', b),
  deleteReminder: (id: string) => http.del(`/reminders/${id}`),
  reminderTargets: (space_id?: string | null) => http.get<Targets>('/reminders/targets', space_id ? { space_id } : {}),
  links: (id: string) => http.get<{ items: { kind: LinkKind; id: string; title: string; doc_date?: string | null }[];
    suggested?: { kind: 'refers_to' | 'referred_by'; id: string; title: string; doc_date?: string | null; ref: string; what: string }[] }>(`/documents/${id}/links`),
  decideLink: (id: string, other_id: string, accept: boolean) => http.post<{ ok: boolean }>(`/documents/${id}/link-suggestions`, { other_id, accept }),
  unlink: (id: string, other_id: string) => http.post<{ ok: boolean }>(`/documents/${id}/unlink`, { other_id }),
  /** Turn pages for display (absolute clockwise angles), or take / dismiss / restore the proposed rotation. */
  rotate: (id: string, b: { pages?: Record<string, number>; proposal?: 'accept' | 'dismiss' | 'restore' }) => http.post<DocDetail>(`/documents/${id}/rotate`, b),
  form: (id: string) => http.get<PdfForm>(`/documents/${id}/form`),
  formFill: (id: string, values: Record<string, string | boolean>) => http.post<DocDetail>(`/documents/${id}/form`, { values }),
  split: (id: string, b: { parts?: number[][]; separators?: boolean; titles?: string[]; file_source?: boolean }) => http.post<{ source_id: string; documents: DocSummary[]; separator_pages: number[]; blank_pages?: number[]; notes?: string[] }>(`/documents/${id}/split`, b),
  merge: (b: { ids?: string[]; pages?: { id: string; page: number }[]; title?: string | null; file_sources?: boolean; dry_run?: boolean
    choose?: Record<string, string>; trash_sources?: boolean; take_originals?: boolean; undo?: string }) => http.post<MergeOut>('/documents/merge', b),
  notDuplicate: (id: string, other_id: string, undo = false) => http.post<DocDetail>(`/documents/${id}/not-duplicate`, { other_id, undo }),
  /** An incomplete scan `id` of `other_id`: preview (dry_run), carry over and trash it (choose per conflict), or undo. */
  incompleteAccept: (id: string, b: { other_id: string; dry_run?: boolean; choose?: Record<string, 'incomplete' | 'complete'>; undo?: boolean }) =>
    http.post<IncompleteAccept>(`/documents/${id}/incomplete-accept`, b),
  notIncomplete: (id: string, other_id: string, undo = false) => http.post<DocDetail>(`/documents/${id}/not-incomplete`, { other_id, undo }),
  replyPrepare: (id: string, b: { use_ai?: boolean; allow_external?: boolean; ui_lang?: string }) => http.post<ReplyPrep>(`/documents/${id}/reply/prepare`, b),
  replyDraft: (id: string, b: Letter & { answers: Record<string, unknown>; use_ai?: boolean; allow_external?: boolean }) => http.post<DraftOut>(`/documents/${id}/reply/draft`, b),
  replyRender: (id: string, draft: Draft) => http.post<{ filename: string; pdf_base64?: string | null; text: string; mail_subject: string; mail_body: string }>(`/documents/${id}/reply/render`, { draft }),
  replySave: (id: string, b: { draft: Draft; title?: string; remind_on?: string | null; remind_hour?: number; remind_message?: string; remind_to?: Target[] }) => http.post<DocDetail>(`/documents/${id}/reply`, b),
  letterhead: (space: string) => http.get<Letterhead>(`/spaces/${space}/letterhead`),
  saveLetterhead: (b: Omit<Letterhead, 'stored' | 'may_edit'>) => http.post<Letterhead>(`/spaces/${b.id}/letterhead`, b),
  changePassword: (current: string, next: string) => http.post('/account/password', { current, new: next }),
  signInMessages: () => http.get<{ items: { time: string; recipient: string; subject: string; body: string }[] }>('/auth/notifications'),
  objectKinds: () => http.get<{ items: ObjKind[] }>('/object-kinds'),
  saveObjectKind: (b: { id?: string; name: string; reference?: string | null; categories: { key?: string; name: string; match?: string | null }[] }) => http.post<ObjKind>('/object-kinds', b),
  objects: () => http.get<{ items: Obj[] }>('/objects'),
  object: (id: string) => http.get<ObjDetail>(`/objects/${id}`),
  saveObject: (b: { id?: string; name: string; kind_id: string; space_id?: string | null; address?: string | null; plate?: string | null; area?: number | null; note?: string | null; tag?: string | null }) => http.post<ObjDetail>('/objects', b),
  deleteObject: (id: string) => http.del(`/objects/${id}`),
  saveCost: (id: string, b: { state?: string; amount?: number | null; currency?: string; period_from?: string; period_to?: string; category?: string; odometer?: number | null; clear?: string[] }) => http.post<Cost>(`/object-costs/${id}`, b),
  exportObject: (id: string, detail: boolean) => http.get<{ filename: string; csv: string }>(`/objects/${id}/export`, { detail }),
  bankFile: (id: string, limit = 500) => http.get<BankFile>(`/documents/${id}/bank-file`, { limit }),
  einvoice: (id: string) => http.get<EInvoice>(`/documents/${id}/einvoice`),
  mail: (id: string) => http.get<MailView>(`/documents/${id}/mail`),
  /** What a QR code holds (its text from the device, or a picture the server reads); nothing is fetched. */
  readQr: (b: { text: string } | { filename: string; content_base64: string; content_type?: string }) => http.post<{ codes: QrCode[]; pages?: number | null }>('/receipts/read-qr', b),
  /** Fetch a digital receipt from its https link – only on the person's click (a request to the outside). A web page
   *  waits in the quarantine like every HTML file (answer 202 with `quarantined`). */
  fetchReceipt: (url: string, space_id?: string) => http.post<DocDetail | { ok: false; quarantined: true; message: string }>('/receipts/fetch', { url, space_id }),
  /** Opens a password-protected PDF once; the password is sent in the body and stored nowhere. */
  unlock: (id: string, password: string, opts: UnlockOpts = {}) => http.post<DocDetail & { stored?: { opened: number; pending: boolean } | null }>(`/documents/${id}/unlock`, { password, ...opts }),
  pdfPasswords: (space: string) => http.get<{ items: PdfPassword[] }>(`/spaces/${space}/pdf-passwords`).then(r => r.items),
  forgetPdfPassword: (id: string) => http.del(`/pdf-passwords/${id}`),
  bankDirectory: () => http.get<BankDirectory>('/banking/directory'),
  uploadBankCodes: (content_base64: string) => http.post<{ banks: number }>('/banking/blz', { content_base64 }),
  /** Send documents by mail by hand (people; an agent's call becomes a proposal). */
  sendMail: (body: { ids: string[]; to: string[]; subject?: string; message?: string; unlocked?: boolean; text?: boolean; original?: boolean }) =>
    http.post<{ sent: number; to: string[]; attachments: number; size_bytes: number; left_this_hour: number }>('/documents/send-mail', body),
  /** A new version of a document's file (multipart; the older versions stay). */
  addVersion(id: string, file: File) {
    const form = new FormData()
    form.append('file', file, file.name)
    return http.form<{ document: DocDetail; version: number }>(`/documents/${id}/versions`, form)
  },
  upload(files: File[], space_id?: string) {
    const form = new FormData()
    files.forEach(f => form.append('files', f, f.name))
    if (space_id) form.append('space_id', space_id)
    return http.form<UploadResult>('/documents/upload', form)
  },
  /** The export as a file: the same filters as the list; `truncated` when the server capped it. */
  async exportZip(query: Record<string, unknown>, viewId?: string) {
    const r = await send('GET', viewId ? `/views/${viewId}/export` : '/export', { query: viewId ? undefined : query })
    return { blob: await r.blob(), truncated: r.headers.get('X-Docs-Truncated') === '1', response: r }
  },
}

/** In demo mode (no server) pictures and files are answered in the browser. */
const media = (path: string) => (window as unknown as { __docsDemo?: { url: (p: string) => string } }).__docsDemo?.url(path) ?? path
export const fileUrl = (id: string, download = false) => media(`/api/v1/files/${id}${download ? '?download=true' : ''}`)
export const originalUrl = (docId: string) => media(`/api/v1/documents/${docId}/original`)
/** The document as shown: its pages turned as on screen (a machine-made PDF; the original stays as it is). */
export const asShownUrl = (docId: string) => media(`/api/v1/documents/${docId}/as-shown.pdf`)
/** The working version (pages turned as shown, text layer on scans, active content left out); not made yet: the pages
 * as shown. `download`: as an attachment, else shown inline (the browser's PDF viewer). */
export const workingUrl = (docId: string, download = false) => media(`/api/v1/documents/${docId}/working.pdf${download ? '?download=1' : ''}`)
/** `r`: the page's display rotation; it keeps the browser's cached pictures apart per rotation (the server turns them). */
export const thumbUrl = (id: string, r = 0) => media(`/api/v1/documents/${id}/thumbnail${r ? `?r=${r}` : ''}`)
export const pageUrl = (id: string, n: number, w = 1200, r = 0) => media(`/api/v1/documents/${id}/page/${n}?w=${w}${r ? `&r=${r}` : ''}`)
export const separatorUrl = (lang: string) => `/api/v1/paper/separator.pdf?lang=${encodeURIComponent(lang)}`
