# Docs tools by area

Every command of Docs is an MCP tool with this name (the REST operation id has a dot instead of the first
underscore: `document_list` is `document.list`, `GET /api/v1/documents`). The tool's own description and input schema
(from `tools/list`) are authoritative; this list adds the grouping, the kind and the limits.

- **Kind** – `read`: runs. `write`: runs directly with the asking person's rights (also for agents). `propose`: over
  MCP only recorded as a proposal a person confirms in Docs (answer with `status: "open"`).
- **Limits** – `people only`: refused for agents (403 `people_only`). `admins`: administrators only (403
  `admin_required`). `shared`: changes master data every space shares; with several people only administrators.
- Object rights come on top: a document, object or reminder of a space you may not read answers 404, one you may
  read but not write answers 403 `forbidden`.

The tables are kept true by a test (`backend/tests/test_skill.py`): every tool appears once with its kind and limits.

## Orientation

| Tool | Kind | Limits | What |
|---|---|---|---|
| `me` | read | – | The asking person and the spaces they may read or write |
| `system_info` | read | – | Version, database, text recognition, chat, counts (stack, tasks, trash); administrators: `last_update` (schema versions, the backup set made before the update) |
| `system_whats_new` | read | – | What changed since the version the person last saw: per version keys of short texts (`wn_<key>` in the app's languages); `show` once after an update |
| `system_whats_new_seen` | write | – | Dismiss "What's new" for the person until the next update (leave this to the person) |
| `region_get` | read | – | Country of the installation and its tax year (used by the tax views) |
| `group_list` | read | – | Groups; administrators also see members and spaces (others: names, to share their own spaces) |
| `reminder_targets` | read | – | Whom I can remind: people, spaces (everyone who may read, or only writers) and groups |
| `audit_list` | read | – | Audit log: entries of documents I can read and my own actions |

## Finding and reading

| Tool | Kind | Limits | What |
|---|---|---|---|
| `document_list` | read | – | List and search documents (stack, filed, trash, filters, full text); filters below |
| `document_get` | read | – | One document with text, files, suggestions. A file of role `derived` with `derived.how: rendered` is the PDF Docs had made of a web page or an Office file (`derived.source`: html, word, excel, powerpoint, opendocument); the original (role `main`, e.g. `text/html`) stays unchanged, pages and preview come from the PDF, the text from the PDF for a web page |
| `document_page_image` | read | – | One page as PNG (base64), e.g. for an external OCR or agent |
| `document_mail` | read | – | A mail kept as a document (.eml or Outlook .msg) as a readable view: From, To, Cc, Date, Subject, the body as plain text and the attachments' names |
| `document_links` | read | – | Documents linked to this one: the letter a reply answers and its replies; the source of split or merged pages and the documents made from them; `refers_to` / `referred_by` (a cited invoice, order, customer or file number, or an ASN) and in `suggested` the proposed ones with `ref` (the number as cited) and `what` (`invoice_number`, `asn`, `field:<name>`) |
| `document_link_decide` | write | – | Accept (`accept: true`: a `refers_to` link on both documents) or decline a suggested link; declined ones are never proposed again. Only when the person decided it |
| `document_unlink` | write | – | Remove a `refers_to` link (it is not proposed again) |
| `document_links_rescan` | write | – | Mark the documents of a space (default: every space I may write in) to be looked at again for cited numbers; the background job proposes links (about 500 documents a minute) |
| `ask` | read | – | Ask a question about the documents: search, then answer with references (language model, local by default). A „how many …?“ question („Wie viele Rechnungen von X 2025?“) is counted by the database instead: `count` holds `n`, `query` (the filters as a search text with prefixes, for `document_list` `q`) and `filters`; trust that number, the model is not asked |
| `document_ask` | read | – | Ask about one document or a selection (`ids`, at most 20, each readable), with follow-ups: send the conversation so far in `history` (`[{role: user or assistant, text}]`, kept by you, Docs stores none); the answer cites passages as [1], [2], `sources` name document and `page`, `cut: true` when only the passages that fit the question were shown |
| `search_terms` | read | – | Values for a search prefix (`key`: tag, korrespondent/correspondent, art/type, bereich/space, feld/field, jahr/year; `q`: what is typed): names I may use |
| `task_list` | read | – | My tasks: documents with the status tag 'todo', due first |
| `stats_overview` | read | – | Statistics of the documents I may read, for one `space_id` or all and a range of years of the document date (`year_from`, `year_to`): documents per month or year (added and by document date), types, top correspondents, top tags (a parent tag counts the documents of the tags below it, each once), amounts per currency (never added across currencies; credit notes negative, payment reminders left out), due in 30/90 days and overdue unpaid, stack size and age, storage, how often learned suggestions were taken, how the text was read. Each number matches a `document_list` filter (`doc_types`, `correspondents`, `tags`, `date_from`/`date_to`, `added_from`/`added_to`, `due_from`/`due_to`, `currency`) |
| `view_list` | read | – | Saved views (own ones and those that come with Docs) with counts; `query` holds the filters |
| `view_create` | write | – | Save a view: any `document_list` filter (tags all/any/none, correspondents, types, spaces, date and amount ranges, `field_filters`, `duplicates`, `incomplete`, `year`, `sort` …); an unknown filter or a value the list refuses is refused (400 `bad_filter`, `bad_op`, `currency_required`) |
| `view_update` | write | – | Rename an own view (`name`, 1–200 characters), replace its filters (`query`), hide or move a view; views that come with Docs keep name and filters (409 `builtin_view`: copy them) |
| `view_copy` | write | – | Copy a view as an own view to adapt (also one that comes with Docs, e.g. the tax views); the original stays |
| `view_delete` | write | – | Delete an own saved view (the documents stay; views that come with Docs are hidden) |

### Filters of `document_list`

The same filter object works in `view_create`, in `document_batch` (`filter`) and in `workflow_apply_existing`
(`filter`). Every filter narrows the list (all must hold); rights stay as they are (an ERP document only when the ERP
says yes).

| Filter | What |
|---|---|
| `q`, `mode` | Full text (`words`), meaning or both; `q` = an ASN label (`ASN 123`, `F-00012`) finds that paper. Prefixes in `q` become filters: `tag:`, `-tag:` (without), `korrespondent:`/`correspondent:`, `art:`/`type:`, `jahr:`/`year:` (`2025`, `2023-2025`, `current`, `last`), `bereich:`/`space:` (`privat`: the personal one), `feld:Name=Wert` (`~` contains, `<`, `>`, `!=`; `feld:Name`: has a value), `asn:`; values with blanks in quotes; a name nobody has gives an empty list |
| `expand`, `expand_ai` | `expand` (default `true`): a word also matches its umlaut spellings, plural and inflected forms, synonyms and the parts of compounds (no AI); a word in quotes only as written; `false`: exactly the words. `expand_ai`: the language model adds a few terms per word (only when AI answers questions) |
| `tags` / `tags_any` / `tags_not` | Carries all / at least one / none of these tag names; a tag stands for itself and every tag below it (`Haus` also finds `Haus › Strom`) |
| `tags_exact` | `true`: the tag filters take only the named tags themselves, not the tags below them |
| `correspondents`, `doc_types` | Any of these correspondent names / document type codes (`correspondent`, `doc_type`: one) |
| `date_from`, `date_to` | Document date in this range (days included) |
| `added_from`, `added_to` | Added in this range (days included); `since_days`: the last N days |
| `due_from`, `due_to` | Due date in this range (days included) |
| `amount_min`, `amount_max`, `currency` | Amount range **in one currency**: without `currency` 400 `currency_required`; `currency` alone: only that currency |
| `space_id`, `space_ids`, `owner_id` | One space, several, or the personal space of this person (the owner of a document is its space) |
| `field_filters` | Conditions on custom fields: `[{"field": "<id or name>", "op": "eq|ne|lt|gt|contains|empty|not_empty", "value": …, "currency": "EUR"}]`; by name the field of that name in every space you may read; money compares only within its currency; dates also `today`, `today+30`; in a URL each condition is one JSON text |
| `asn`, `asn_range_id`, `has_asn`, `place` | Paper originals: number, number range, kept at all, box or folder |
| `sort` | `new`, `date`, `due`, `asn`, `field:<id or name>` (ascending, empty last), `field:<id or name>:desc` |

## Changing a document

| Tool | Kind | Limits | What |
|---|---|---|---|
| `document_update` | write | – | Change title, type, correspondent, dates, amount, currency, ASN, note, own fields; the destroy date only later |
| `document_apply_suggestions` | write | – | Apply suggestions (all or chosen keys) to the document |
| `document_suggest` | write | – | Renew the suggestions from the stored text (rules and language model) |
| `document_reread` | write | – | Read the text again (text layer, OCR or AI-OCR) and renew the suggestions |
| `document_unlock` | write | people only | Open a password-protected PDF with its password: a machine-made unlocked copy (kept, also in backups) for text, pictures and payment codes; the original stays; optionally remembers the password encrypted for the document or the space (never shown again) |
| `pdf_password_list` | read | people only | Remembered passwords of locked PDFs in a space (name, created, last used, documents opened; never the value): admins and space writers |
| `pdf_password_forget` | write | people only | Forget a remembered PDF password (opened documents keep their copy): admins and space writers |
| `document_set_text` | write | – | Store recognised text delivered from outside (agent, other OCR) and renew suggestions |
| `document_tag` | write | – | Add or remove tags (labels and status such as todo, done, paid, tax) |
| `document_file` | write | – | Take a document off the unsorted stack (mark as filed) |
| `document_unfile` | write | – | Put a document back on the unsorted stack |
| `document_upload` | write | – | Store a file (base64) as a new document on the unsorted stack (`owner_app`/`external_ref`: only an app's service token) |
| `document_add_version` | write | – | A new version of a document's file (base64); older versions stay; 409 `duplicate` if the file is already there; an app's document: 409 `app_owned`. `document_get` lists every version in `files` (role `main`, `version`, `created_at`, `created_by`; the highest is current) |
| `document_bind` | write | – | An app confirms its document after its own commit (service token only; agents and persons: 403 `app_only`; a document the app deleted itself: 409 `in_trash`) |
| `file_inspect` | read | – | Check and read a file without storing anything: `ops` `check`, `text`, `read` (suggestions learned in the caller's own space only), `einvoice`; `amounts` `gross`, `net` or `both` for the total of `read` |
| `receipt_read_qr` | read | – | What a QR code holds (`text`, or a picture/PDF as `content_base64`, checked first, nothing stored): an https link to a digital receipt (`host`; nothing fetched) or the TSE code of a German receipt (`receipt`: date, time, amounts per VAT rate, total, payments, TSE serial, transaction) |
| `receipt_fetch` | write | – | Fetch a digital receipt from its https link **only when the person asked for it** (a request to the outside): public hosts only, every redirect checked, ≤ 20 MB, PDF/picture/HTML (HTML becomes a PDF when the renderer is set up, else it waits in the quarantine); stored with `source` `url` and `fields.source_url` |
| `document_assign_asn` | write | – | Keep the paper: the next free ASN of the document's number range (or a given `asn` or `range_id`) and its place; 409 `asn_taken`, `range_other_space` |
| `document_set_fields` | write | – | Set or clear custom field values (`values`: field id or name → value, `null` clears); checked per type, see Custom fields below |
| `document_buttons` | read | – | Button workflows that apply to a document (e.g. Paid) |
| `document_press` | write | – | Press a button workflow on a document |
| `document_send_mail` | propose | – | Send documents (`ids`, at most 50) by mail to addresses the person gave (`to`, at most 5): the originals, optionally `unlocked` copies and the `text`; a person confirms address and documents. 409 `no_smtp`, 413 `mail_too_large`, 429 `rate_limited`. Never on your own initiative |
| `document_delete` | propose | – | Move a document to the trash |
| `document_restore` | write | – | Restore a document from the trash |
| `document_move` | propose | – | Move a document to another space (needs write access to both; agents: proposal only); an unfiled document's suggestions are made anew for the new space |
| `document_rotate` | write | – | Turn pages for display (the original stays unchanged); take or dismiss the rotation the orientation detection proposes |
| `document_split` | write | – | Split into new documents of copied pages (not encoded again; at most 100 per call), also at separator sheets; the original stays, linked |
| `document_merge` | write | – | Merge pages of several documents of one space (at most 100 documents, 500 pages) into a new document; the originals stay, linked; it takes their tags, agreed values and paper place, the latest destroy date and their notes (`dry_run`, `choose`); with `take_originals` (one document remains: the sources' original files move into it, bit for bit; undo separates them), `trash_sources` (also their reminders and links) or `undo` a proposal; `undo` with `dry_run` changes nothing |
| `document_form` | read | – | The fields of a document's PDF form (name, label, type, value, choices, read-only) |
| `document_form_fill` | write | – | Fill in a document's PDF form: a copy with the values becomes the next version (marked as made by Docs); the empty form stays as the version before; 422 `form_value` for a value that does not fit |
| `document_working` | read | – | The working version: the PDF people view, download and send (pages turned as shown, text layer on scans, active content left out; the original stays unchanged); state ready, original, pending or none; the file at GET /api/v1/documents/{id}/working.pdf |
| `document_working_make` | write | – | Make the working version now instead of waiting for the background (text recognition: seconds per scanned page) |
| `document_not_duplicate` | write | – | Mark two documents that look alike as not a duplicate (the hint stays away); `undo` takes it back |
| `document_incomplete_accept` | write | – | An incomplete scan (`incomplete` in `document_get`): `dry_run` shows what is carried over to the complete document and where both differ; running it is a proposal for agents (one per pair) – carry over, then the incomplete one to the trash; `undo` takes it back |
| `document_not_incomplete` | write | – | Mark a pair as no incomplete scan (the hint stays away); `undo` takes it back |

## Many documents at once

One command for a group instead of a loop: the same checks and rights per document, one group in the history, one
undo, one proposal for an agent's batch that deletes or moves, and it teaches Docs as one decision.

| Tool | Kind | Limits | What |
|---|---|---|---|
| `document_batch` | write | – | Tags, type, correspondent, object, custom field (`{"type": "field", "field": "<id or name>", "field_value": …}`), move, retention (only later), read again, delete for many documents by `ids`, a `document_list` `filter` or a `preview_id`; `dry_run` first. With `delete` or `move`: one proposal for the whole group |
| `document_batch_status` | read | – | One batch: progress (`done` of `total`, large batches run in the background) and the result per document |
| `document_batch_list` | read | – | My recent batches, newest first |
| `document_batch_undo` | write | – | Undo a batch on every document not changed since (`dry_run` first); undoing a move or a destroy date is a proposal for agents |

## Hints to the AI

Free texts per space and/or document type that Docs adds to every prompt about such a document (suggestions, custom
fields, deadlines, questions). Suggest one when a person keeps correcting the same thing; they decide.

| Tool | Kind | Limits | What |
|---|---|---|---|
| `ai_hint_list` | read | – | The hints that hold for the spaces I may read (`space_id`, `doc_type`, `text`) |
| `ai_hint_save` | propose | shared | Add or change a hint (`text`, optional `space_id`, `doc_type`) |
| `ai_hint_delete` | propose | shared | Remove a hint |

## Master data (tags, correspondents, document types)

| Tool | Kind | Limits | What |
|---|---|---|---|
| `tag_list` | read | – | All tags (labels and status) with `parent_id`, `path` ("Haus › Strom"), `count` (the tag itself) and `count_tree` (with the tags below, each document once) |
| `tag_create` | write | shared | Create a label or status tag; `parent_id` puts a label under another one |
| `tag_update` | write | shared | Rename or recolour a tag, change group or matching; `parent_id` puts it under another label (`""`: top level). Refused: under itself (`tag_parent_self`), under a tag below it (`tag_cycle`), more than 5 levels (`tag_too_deep`), status tags (`tag_parent_status`), a second tag of that name under the parent (409 `tag_exists`) |
| `tag_merge` | propose | shared | Merge two tags (documents carry the one that stays, the tags below move to it) |
| `tag_delete` | propose | shared | Delete a tag (documents keep everything else); the tags below it move up to its parent |
| `correspondent_list` | read | – | All correspondents with document counts |
| `correspondent_create` | write | shared | Create a correspondent (company, authority, person) with optional matching |
| `correspondent_update` | write | shared | Rename a correspondent or set its matching (words, regex, auto) |
| `correspondent_merge` | propose | shared | Merge two correspondents (documents move to the one that stays) |
| `correspondent_delete` | propose | shared | Delete a correspondent (documents stay, without correspondent) |
| `doc_type_list` | read | – | All document types with document counts |
| `doc_type_create` | write | shared | Create a document type (e.g. Kontoauszug) with optional matching |
| `doc_type_update` | write | shared | Rename a document type or set its matching (the code stays: workflows and the ERP use it) |
| `doc_type_merge` | propose | shared | Merge two document types |
| `doc_type_delete` | propose | shared | Delete a document type (documents stay, without type) |

## Custom fields

Typed fields per space, defined by administrators (or the sole user); values are set by people and agents on the
documents of that space. `document_get` lists every field of the document's space (`custom_fields`, value `null` when
empty); lists show only the set ones.

| Tool | Kind | Limits | What |
|---|---|---|---|
| `field_list` | read | – | Custom fields of the spaces I may read (or of one `space_id`), with how many documents have a value |
| `field_save` | propose | shared | Define a field for a space or change one: `name`, `type`, `currency` (money), `options` (select), `position`; for agents a proposal |
| `field_delete` | propose | shared | Delete a field with all its values |
| `document_suggest_fields` | write | – | Ask the AI now for the empty fields with `ai_suggest` (409 `no_ai_fields`, `ai_off`); the values become suggestions in `suggestions._custom` (`{field id: {value, name, type, source: "llm", check}}`), taken one by one with `document_apply_suggestions` and the key `cf:<field id>` – never over a value that is set. Also the batch action `suggest_fields` |

`field_save` also takes `ai_suggest` (the AI may propose values of this field) and `ai_hint` (what to look for).

Types and values (`document_set_fields`, batch `field_value`, workflow `custom.<name>`):

| Type | Value | Refused with |
|---|---|---|
| `text` | a string (1–1000 characters) | `bad_text` |
| `number` | a number (finite, below 10^15; "12,5" is read) | `bad_number` |
| `money` | `{"amount": 486.2, "currency": "CHF"}`, or a number in the field's currency | `bad_amount` (NaN, Infinity, ≥ 10^12), `bad_currency` (no ISO 4217 code) |
| `date` | `"YYYY-MM-DD"` (also `today`, `today+30`) | `bad_date` |
| `boolean` | `true` / `false` | `bad_boolean` |
| `select` | one of the field's options (any case) | `bad_option` |
| `url` | `https://…` or `http://…` | `bad_url` |
| `document` | the id of another document you may read | `bad_link` |

A field the document's space does not have: 400 `unknown_field`. Moving a document to another space takes its values
to the fields of the same name and type there.

## Shared inbox and learning

| Tool | Kind | Limits | What |
|---|---|---|---|
| `shared_inbox_list` | read | – | The documents waiting in the shared inbox with their recipient suggestions, in one answer; for those who see the shar… |
| `shared_inbox_recipients` | read | – | Who a shared-inbox document can be assigned to (people and entities); for those who see the shared inbox |
| `shared_inbox_assign` | propose | – | Assign a document of the shared inbox to its recipient (a person or an entity); Docs learns the way the recipient was… |
| `shared_inbox_return` | propose | – | Wrong recipient: send a document that came from the shared inbox back there (Docs unlearns the match) |
| `shared_inbox_variants` | read | – | Learned ways of writing recipients on letters (from assignments in the shared inbox); administrators see all, others … |
| `shared_inbox_variant_delete` | propose | – | Forget a learned way of writing a recipient (letters written so are no longer assigned by it) |
| `learned_list` | read | – | What Docs has learned for the spaces I may write: suggestion words, shared-inbox recipient variants, cost categories … |
| `learned_forget` | propose | – | Delete a learned suggestion entry of a space (its current words are no longer learned) |
| `learned_reset` | propose | – | Reset what was learned for a space: suggestions, shared-inbox recipient variants or cost categories of objects |

## Reminders and replies

| Tool | Kind | Limits | What |
|---|---|---|---|
| `reminder_list` | read | – | Reminders on documents I may read (one document, or all; optionally only open ones) |
| `reminder_save` | propose | – | Set or change a reminder on a document, with whom to remind |
| `reminder_delete` | propose | – | Remove a reminder |
| `deadline_list` | read | – | Deadlines and appointments found in documents (`kind`: notice, objection, expiry, appointment, other; `day`, `time`, the words in `text`, `check`, `source` rules or llm, `status` open, accepted or dismissed, `remind_on`); also in `document_get` as `deadlines` |
| `deadline_scan` | write | – | Look for them in a document again (rules; `use_ai` also the language model, 409 `ai_off` without one) |
| `deadline_accept` | propose | – | Make a reminder of one (some days before: `remind_on`, or `day`; `to` as in `reminder_save`); accepted ones are in the calendar feed |
| `deadline_dismiss` | write | – | Dismiss one; it is not proposed again. An accepted one: 403 `deadline_accepted` for agents (remove its reminder with `reminder_delete`) |
| `deadline_backfill` | write | shared | Look for deadlines in the existing documents (rules; `use_ai` one model request per document); 409 `job_running` |
| `deadline_backfill_status` | read | – | Progress of that search (`status`, `done` of `total`, `found`) |
| `reply_prepare` | read | – | Read a letter for a reply: sender, references, request, deadline, language and the questions to ask |
| `reply_draft` | read | – | Write the draft of a reply in the letter's language (own address, date, subject with references, body, closing) |
| `reply_render` | read | – | The reply as PDF (base64; Latin script, Chinese and Japanese with the Noto font) and as text for a mail, without fili… |
| `reply_save` | propose | – | File the reply as a new document linked to the letter, tagged reply, with an optional reminder |
| `space_letterhead` | read | – | The address a space signs letters with (replies) |
| `space_letterhead_save` | propose | – | Set the address a space signs letters with: one's personal space, or an entity one may write in |

## Objects and costs

| Tool | Kind | Limits | What |
|---|---|---|---|
| `object_kinds` | read | – | Object kinds (property, vehicle, more added by administrators) with their cost categories |
| `object_kind_save` | write | shared | Add an object kind or change one: name, reference size, cost categories (a built-in kind keeps its own categories; mo… |
| `object_list` | read | – | Objects (properties, vehicles …) of the spaces I may read, with their tag, documents, costs to confirm and the costs … |
| `object_get` | read | – | One object with its documents, the costs read from them (proposed, confirmed, not a cost) and its costs per year and … |
| `object_save` | write | – | Create an object (its tag is created with it) or change it: name, address or plate, living area, note |
| `object_delete` | propose | – | Delete an object with the costs read for it (its documents and its tag stay) |
| `object_cost_save` | write | – | Confirm, correct or set aside a cost read from a document of an object: amount, currency, period, category, odometer;… |
| `object_export` | read | – | Costs of an object as CSV in the asking person's language: the table (category × year, totals, per m² or per 100 km) or every cost with its document |

## Bank files and paying

| Tool | Kind | Limits | What |
|---|---|---|---|
| `document_bank_file` | read | – | A bank exchange file kept as a document (statement: camt.053/052, MT940, CSV; payment file: pain.001) read as a table… |
| `document_einvoice` | read | – | An electronic invoice kept as a document (XRechnung/UBL/CII XML, or a PDF with the invoice XML attached: ZUGFeRD, F… |
| `document_payment` | read | – | Payment data of an invoice (payee, IBAN check, amount, currency, purpose, QR-bill address) |
| `document_payee` | write | – | Payee address and payment reference of an invoice (for the Swiss QR-bill) |
| `document_payment_qr` | write | – | Read a payment QR code (Swiss QR-bill, GiroCode) from the scanned invoice and keep it with the invoice's payment data |
| `document_payment_code` | read | – | The payment code of an invoice for the banking app: GiroCode (EPC QR, euro only) or Swiss QR-bill (with the Swiss cro… |
| `iban_check` | read | – | Check an IBAN offline: format and check digits of all IBAN countries, national check digits, bank (directory; Bundesb… |
| `banking_directory` | read | – | What the offline IBAN check knows: IBAN countries, bank directories, national check digits |

## Proposals

| Tool | Kind | Limits | What |
|---|---|---|---|
| `proposal_list` | read | – | Open proposals from AI agents that I may confirm |
| `proposal_decide` | write | people only | Confirm or reject a proposal; it runs with my rights |

## Paper originals

| Tool | Kind | Limits | What |
|---|---|---|---|
| `paper_settings` | read | – | Paper originals: ASN format, folders, label sheet, next free number, number ranges |
| `paper_save_settings` | write | shared | Change the ASN format (of the default range), folder size, place pattern, label sheet; another range's prefix: 409 `prefix_taken` |
| `paper_boxes` | read | – | Boxes and folders with the number of papers and their ASN range (one entry per box and number range, with labels) |
| `paper_ranges` | read | – | ASN number ranges: the default range and those of a space or a box, with prefix, separator, digits, next number, example label |
| `paper_range_save` | write | shared | Add a number range or change one; `next_number` later, or earlier only down to just after the numbers in use and the labels printed (409 `number_used` names it; moving it earlier is a proposal for agents), the prefix of a range with labels stays (409 `range_in_use`) |
| `paper_range_delete` | propose | shared | Delete a number range nobody used (the default range stays) |
| `paper_separator_sheet` | read | – | The separator sheet for batch scans as a PDF (base64) to print, in seven languages |
| `document_retention` | propose | – | Correct the destroy date of a paper original: earlier or none, with a `reason` kept in the history |

## Workflows

| Tool | Kind | Limits | What |
|---|---|---|---|
| `workflow_list` | read | – | Workflows (trigger, conditions, actions); triggers `added`, `filed`, `tagged`, `changed` (`fields`: the values whose real change starts it, e.g. `tag`, `doc_type`, `correspondent`, `fields.<name>`), `date`, `schedule`, `button` |
| `workflow_save` | propose | – | Create or change a workflow |
| `workflow_delete` | propose | – | Delete a workflow |
| `workflow_apply_existing` | write | – | Apply a workflow to the documents already there that meet its conditions (and an optional `document_list` `filter`): `dry_run`, then `preview_id`; undo with `document_batch_undo`; notify steps only set their task tag |

Workflow conditions and `set_field` steps reach custom fields as `custom.<name>` (the field of that name in the
document's space; a value its type does not take leaves the document as it was).

## OpenTodo (tasks and notes in the person's own OpenTodo, see `opentodo.md`)

| Tool | Kind | Limits | What |
|---|---|---|---|
| `todo_connection` | read | – | My OpenTodo connection: address, account, default project, webhook (never the token); `connected: false` without one |
| `todo_connect` | write | people only | Connect or change the connection (address, token, default project, done tag, webhook secret) |
| `todo_disconnect` | write | people only | Remove the connection |
| `todo_check` | read | – | Check the connection now: account, server version, end-to-end encryption, projects |
| `todo_projects` | read | – | The projects of the person's OpenTodo |
| `todo_draft` | read | – | What a task or note from a document would hold (title, due date, text with partner, amount, date, ASN, link) |
| `todo_create` | write | – | Create a task or note from a document (prefilled like the draft), with a link to the document on it |
| `todo_create_many` | write | – | For up to 50 documents: one task each (`mode: each`) or one for all, linked to each (`mode: one`) |
| `todo_search` | read | – | Find tasks and notes by words, or by a pasted link or id (encrypted accounts: only by link or id) |
| `todo_link` | write | – | Link a document to an existing task or note (link or id) |
| `todo_unlink` | write | – | Remove a link from the document (the task stays in OpenTodo) |
| `todo_list_for_document` | read | – | The person's tasks and notes linked to a document: title, due date, state (`refresh: true` asks OpenTodo, at most once a minute per link) |

## This skill

| Tool | Kind | Limits | What |
|---|---|---|---|
| `agent_skill` | read | – | The skill for AI agents working with Docs (Agent Skills format): how to find, read and classify documents, costs of o… |

## Administration and setup

Mostly for administrators and people, rarely needed by an agent. Listed so you know they exist.

| Tool | Kind | Limits | What |
|---|---|---|---|
| `agent_status` | read | people only, admins | Agent (subscription): installed, version, terminal output |
| `agent_terminal` | read | people only, admins | Output of the agent command running in the page's terminal |
| `agent_action` | write | people only, admins | Run a fixed agent command (install, sign in, sign out, status) in the page's terminal |
| `agent_input` | write | people only, admins | Type into the running agent command (e.g. the login code) |
| `ai_settings` | read | – | Language models for tagging/questions, AI text recognition and semantic search |
| `ai_save` | write | people only, admins | Set the model service of one job (admin; not for agents) |
| `ai_test` | write | people only, admins | Try the model service of one job with a tiny request |
| `banking_blz_upload` | write | people only, admins | Administrators: upload the Bundesbank bank code file (Bankleitzahlendatei, fixed-width TXT) for bank names, places an… |
| `fonts_list` | read | – | Fonts for Chinese and Japanese PDFs (Noto Sans CJK, OFL-1.1): loaded or not |
| `fonts_install` | write | people only, admins | Load a font for Chinese (zh) or Japanese (ja) PDFs from the pinned Noto release |
| `device_list` | read | people only | Your connected desktop apps |
| `device_approve` | write | people only | Connect a desktop app: it may then put files into your personal space (nothing else) |
| `device_revoke` | write | people only | Disconnect one of your desktop apps (its token stops working at once) |
| `device_allow_read` | write | people only | Allow one of your desktop apps to read your archive (archive as a drive: only what you may read), or take it back (uploads stay) |
| `device_admin_list` | read | people only, admins | Every person's connected desktop apps |
| `device_admin_remove` | write | people only, admins | Disconnect any person's desktop app |
| `inbox_settings` | read | – | Mail-in addresses: domain, shared-inbox address, own addresses and allowed senders per person |
| `inbox_save` | write | people only, admins | Set the mail-in domain, the shared-inbox address and everyone's lists (administration) |
| `inbox_senders_save` | write | people only | My own mail addresses and allowed senders |
| `inbox_own_confirm` | write | people only | Confirm an own mail address with the link Docs sent to it (signed in as the person who added it) |
| `inbox_own_approve` | write | people only, admins | Confirm or drop a person's pending own mail address (administration) |
| `inbox_secret` | read | – | My secret personal mail-in address (S15 mitigation) |
| `inbox_secret_save` | write | people only | Make, renew or drop my secret personal mail-in address; optionally honour @name/#tag markers only on mails to it |
| `inbox_try` | read | – | Show how an address is read: person, space, tags, typos, unknown words |
| `intake_my_link` | read | – | My personal intake link (upload only) and mail-in domain |
| `intake_rotate` | write | people only | Make a new intake link (the old one stops working) |
| `dav_access` | read | people only | My WebDAV intake: addresses, user name, app password, folder levels (the password is the person's: never ask for it) |
| `dav_renew` | write | people only | Make a new app password for the WebDAV intake (the old one stops at once) |
| `dav_settings` | write | people only | What each folder level of the WebDAV intake becomes (as the folder script's levels) |
| `dav_off` | write | people only | Switch the WebDAV intake off |
| `account_language` | write | – | Store my app language, so reminders and notifications reach me in it |
| `user_list` | read | admins | People |
| `user_save` | propose | admins | Create or change a person; each person gets a personal space. A password set here for someone else is a one-time pass… |
| `entity_save` | write | – | Create or rename an entity (household, company, club); the creator becomes a writing member |
| `space_member` | propose | – | Give a person read or write access to a space (an entity or a personal space), or remove it |
| `group_save` | propose | admins | Create or change a group (name, description, members from the sign-in service); administrators |
| `group_delete` | propose | admins | Delete a group; its members lose what they had only through it at once; administrators |
| `group_member` | propose | admins | Add a person to a group or remove them (removal takes effect at once); administrators |
| `space_group` | propose | – | Give a group read or write access to a space (an entity, or one's own personal space), or remove it |
| `import_found` | read | admins | Folders ready to import: mounts under /import (paperless, papra) and backup sets |
| `import_check` | read | admins | Check an import source and count what it holds (nothing is imported) |
| `import_start` | write | people only, admins | Start an import in the background (one at a time); see import.status |
| `import_status` | read | admins | Progress of the running or last import |
| `import_stop` | write | admins | Stop the running import after the current document |
| `backup_create` | propose | admins | Make a backup set now (readable folder with originals, index.html, SPEC.md, checksums) |
| `backup_list` | read | admins | Backup sets |
| `backup_verify` | read | admins | Check a backup set (every checksum and every document file) |
| `backup_restore` | write | people only, admins | Bring back every document of a set that is missing here (same ids, tags, text); nothing is overwritten or removed. Ru… |
| `file_encryption_get` | read | admins | Whether Docs keeps its files encrypted on the disk, and how many are still to be turned over |
| `file_encryption_save` | write | people only, admins | Switch the encryption of the stored files on or off |
| `integrity_get` | read | admins | Integrity runs: settings and the last result |
| `integrity_save` | write | people only, admins | Set when integrity runs happen (before every backup, own rhythm) |
| `integrity_run` | write | admins | Check every original against its checksum, the audit chain and the newest backups now |
| `backup_plan` | read | admins | Scheduled backups: rhythm, full or differential, retention, target, last result |
| `backup_plan_save` | write | people only, admins | Set the scheduled backups |
| `backup_plan_test` | read | admins | Check that the backup target is reachable and writable |
| `backup_plan_run` | write | admins | Run the scheduled backup now (integrity check, set, upload, retention) |
| `export_settings` | read | admins | The live export folder: on or off, file name pattern, machine-made copies, last result |
| `export_settings_save` | write | people only, admins | Set the export folder (pattern, copies: none, turned, all) |
| `export_run` | write | admins | Bring the export folder up to date now (originals by the pattern, copies, index.html, docs.json) |
| `mailbox_list` | read | – | Mailboxes (standalone Docs) |
| `mailbox_save` | propose | – | Create or change a mailbox (password write only) |
| `mailbox_delete` | propose | – | Delete a mailbox (stored documents stay) |
| `mailbox_test` | read | – | Test the connection: open only the configured folder, count matching mails |
| `mailbox_fetch` | write | – | Fetch new mails of the folder now (by UID; the read state stays) |
| `source_list` | read | admins | Folder sources (scanner shares, cloud folders); administrators |
| `source_save` | propose | admins | Create or change a folder source (password write only; a new address needs the password again) |
| `source_delete` | propose | admins | Delete a folder source (stored documents stay) |
| `source_run` | write | admins | Take new files from a folder source now |
| `source_m365_signin` | write | people only, admins | Microsoft 365 source: start the sign-in (device code); administrators, people only |
| `source_m365_poll` | write | people only, admins | Microsoft 365 source: has the sign-in been completed? |
| `source_m365_signout` | write | people only, admins | Microsoft 365 source: forget the sign-in (the stored token) |
| `source_m365_browse` | read | admins | Microsoft 365 source: the drives, the folders in a folder, or the folder behind a SharePoint address |
| `source_m365_folder` | propose | admins | Microsoft 365 source: take new files from this folder |
| `mailbox_m365_save` | propose | – | Create or change an Outlook mailbox over Microsoft Graph (Microsoft 365) |
| `mailbox_m365_signin` | write | people only | Outlook mailbox: start the Microsoft sign-in (device code); people only |
| `mailbox_m365_poll` | write | people only | Outlook mailbox: has the sign-in been completed? |
| `mailbox_m365_signout` | write | people only | Outlook mailbox: forget the sign-in (the stored token) |
| `mailbox_m365_folders` | read | – | Outlook mailbox: the mail folders (top level, or the sub-folders of one) |
| `mailbox_m365_folder` | propose | – | Outlook mailbox: take new mails from this folder |
| `network_settings` | read | admins | Internal hosts Docs may reach (webhooks, ntfy, IMAP, WebDAV, import) |
| `network_save` | write | people only, admins | Set the internal hosts Docs may reach |
| `notify_channels` | read | – | My reminder channels, calendar feed address and push key |
| `notify_calendar_renew` | write | people only | A new calendar link (the old one stops working; each link is valid for a year) |
| `notify_save_channel` | propose | – | Add or change one of my reminder channels |
| `notify_delete_channel` | write | – | Remove one of my reminder channels |
| `notify_test` | write | – | Send a test reminder to one of my channels |
| `quarantine_list` | read | admins | Files held in the quarantine |
| `quarantine_release` | propose | admins | Release a file from the quarantine: it becomes a document on the stack (never a file of the ERP: only its token releases it) |
| `quarantine_discard` | write | people only, admins | Delete a file from the quarantine for good |
| `app_status` | read | people only, admins | Administration › Apps: service tokens of other apps, each app's link (where Docs asks it who may read its documents) and its documents |
| `app_token_create` | write | people only, admins | Create a service token for an app (shown once) |
| `app_token_revoke` | write | people only, admins | Revoke a service token (it stops working at once) |
| `app_link_set` | write | people only, admins | Set an app's address and Docs' can-read token for it (stored encrypted, never shown; a new address needs the token again). Normally the app sets its own with its service token; administrators only with DOCS_APP_LINKS_ADMIN=1; links from the environment are changed only there |
| `app_readers_set` | write | – | Only an app's service token: whether Docs' administrators may give groups read access to all of this app's documents (off by default) |
| `app_link_remove` | write | people only, admins | Remove an app's stored link: nobody reads its documents in Docs until it is set again (or remove a stored link the environment overrides) |
| `app_link_test` | write | people only, admins | Ask an app about a made-up record and say whether it answered as agreed (ok, unauthorized, status, shape, unreachable) |
| `region_save` | write | people only, shared | Set the country (tax year of the tax views; IBANs abroad); empty: from the locale |
| `scan_settings` | read | admins | Shared inbox (who sees it) and personal drop folders; administrators |
| `scan_settings_save` | propose | admins | Who sees the shared inbox (admins | all) and personal drop folders on or off; administrators |
| `ocr_languages` | read | admins | Text recognition languages: built in, installed, available (with size), the running download |
| `ocr_languages_install` | write | people only, admins | Download Tesseract languages from the official tessdata_fast 4.1.0 (checksum checked) as a background job; administra… |
| `ocr_languages_remove` | write | people only, admins | Remove downloaded Tesseract languages (the built-in German, English and osd stay); administrators, people only |
| `account_password` | write | people only | Change my password (needs the current one); ends all my other sessions |
| `account_oidc_link` | write | people only | Connect my account at the sign-in service (OpenID Connect), so it signs me in: answers the address to open. Needs my Doc… |
| `account_oidc_unlink` | write | people only | Disconnect my account at the sign-in service: it no longer signs me in. Needs my Docs password, which stays the way in |
| `user_password_reset` | write | people only, admins | Administrators: a one-time password for a person (who then chooses their own); ends their sessions |
| `auth_notifications` | read | people only, admins | Administrators, DOCS_AUTH_PROVIDER=authelia: the newest messages of Authelia's file notifier (confirmation codes to p… |
| `auth_local_ticket` | write | – | Desktop app, only this computer (DOCS_REQUIRE_TOKEN=1): a one-time sign-in ticket for the app's window, for the beare… |
| `device_me` | read | – | Desktop app: who the device token belongs to and where uploads go |
| `device_has_files` | read | – | Desktop app: which of these files (SHA-256) Docs has already, among the documents the person can see; the app then sk… |
| `device_disconnect` | write | – | Desktop app: end its own device token (the profile was removed in the app) |
| `drive_list` | read | – | Archive as a drive: the folders and files of one folder of the virtual tree (tags drill down to the tags their documents also carry, correspondents, types, years); what the person may read |
| `drive_change` | read | – | Archive as a drive: the change token (list again only when it changed) |
