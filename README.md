# Docs

Document management for paper and files – for one person on a laptop, a household on a NAS, or a company. Part of
the **2K Werkbank** suite, and fine on its own as a replacement for Paperless-ngx or Papra.

Everything new lands on the **stack**: Docs reads the text, suggests title, date, amount, due date, correspondent, type
and tags – and says why – and you file it with one tap or key. You find things by **search, tags and views** – there
are no folders. Originals are never changed or re-encoded; every change is in a hash-chained log.

![The stack on the desktop, with "Why these suggestions?" open](docs/screenshots/stack.png)

![On the phone: the stack as a fixed screen with its three buttons, the More menu with upload and a waiting scan, the intake app, and the scan page when Docs cannot be reached](docs/screenshots/phones.png)

**Website:** <https://qwertz098.github.io/Docs/> – installation with the configurator, demo, functions, licence.

**Version 0.1.0** – first release. English, German, French, Spanish, Italian, Chinese and Japanese.

## Contents

- [What it does](#what-it-does)
- [Quick start](#quick-start)
- [Setups](#setups)
- [Architecture](#architecture)
- [Sign-in](#sign-in)
- [Security](#security) – files from outside, quarantine, [tested against PDF collections](#tested-against-pdf-collections),
  [PDF renderer](#pdf-renderer), password-protected PDFs
- [App link](#app-link) – service tokens, each app's link, the can-read contract, versions, inspect
- [OpenTodo](#opentodo) – tasks and notes from documents in your own OpenTodo, states back by webhook, [in the Compose file](#in-the-compose-file)
- [Backup, integrity, restore](#backup-integrity-restore)
- [Import from Paperless-ngx and Papra](#import-from-paperless-ngx-and-papra)
- [AI](#ai)
- [Desktop app](#desktop-app)
- [Folder script](#folder-script) – a folder to the intake link from Windows, Linux, macOS
- [WebDAV intake](#webdav-intake) – a write-only folder for scanners, phone apps, Explorer, Finder
- [Configuration](#configuration) – every environment variable
- [Compose profiles](#compose-profiles)
- [Code layout](#code-layout)
- [Development and tests](#development-and-tests)
- [Performance](#performance) – load test with 50,000 and 200,000 documents
- [Versions, images and releases](#versions-images-and-releases)
- [Homepage and configurator](#homepage-and-configurator) – GitHub Pages, the `.env` put together in the browser
- [Screenshots](#screenshots)
- [Part of 2K Werkbank](#part-of-2k-werkbank)
- [License](#license)

## What it does

**Bring documents in** – upload or drag into the window, scan with the phone (corners found, straightened, cropped,
several pages to one PDF; queued without network), mail to `tag1+tag2+person@your-domain` (typos are recognised,
unknown words only suggested), mailboxes over IMAP, scanner shares, WebDAV folders, **OneDrive, SharePoint and Outlook
mail** (Microsoft 365, with your own app registration), **Share on Android** (every file type, shared text as a note;
kept on the phone until it is sent, also from the intake app), a shortcut you build once on the iPhone, "Open with ›
Docs" on the PC, the **desktop app** (watched folder, Send to, scanner), a personal **intake link** for scanning from
anywhere, the **folder script** (`tools/docs-send.bat` and `.sh`: a whole folder to the intake link, sub-folders as
tags or mapped to correspondent, type or custom fields; see [Folder script](#folder-script)), the **WebDAV intake** (a
folder for scanners, phone apps, Explorer, Finder and Linux file managers with a personal app password; see [WebDAV
intake](#webdav-intake)), and imports from
Paperless-ngx and Papra. Forwarding a mail with `@name #tag` in the subject files it for that person or entity (only
from your own confirmed address, only where you may write); `#Name=Value` sets a custom field, `#correspondent=…` and
`#type=…` the correspondent and type. Mailboxes keep the attachments
(the mail text as their note); the mail itself too when the mailbox is set to (*Keep every mail itself*, off for new
mailboxes) or the mail says `#mail`. A mail and its attachments link to each other; a mail **forwarded as an
attachment** (Outlook, Thunderbird) is kept as the original with its own sender, date and headers, its attachments as
documents of their own. A mail that cannot be taken apart is kept as it came, with a note; a mailbox passes over a mail
that failed in three runs (it stays in the mailbox, the run's error and the history say so).

**Read without extra services** – text comes from PDFs (text layer, else text recognition), pictures, **mails**
(`.eml`, Outlook `.msg`: From, To, Cc, Date, Subject and the attachments' names become fields, the body becomes
searchable and is shown as a readable mail – as plain text, nothing loaded from outside) and **Office files** (docx,
xlsx, pptx, odt, ods, odp) – read by Docs itself, in the sandbox when one is set up, without Tika or Gotenberg. With
the optional **PDF renderer** (profile `render`, Gotenberg) a **web page** – a fetched receipt, a mail attachment, an
upload – becomes a PDF that Docs keeps next to the unchanged page, marked *Made from HTML*, and is read, shown and
searched like any PDF; Office files (also doc, xls, ppt, rtf) get such a PDF for their pages (see [PDF
renderer](#pdf-renderer)). A
**PDF with a password** is kept as it came; enter the password once and Docs keeps a machine-made copy for text and
pages (in backups too, so no password is needed after a restore) – the original stays bit for bit. If you want, Docs
remembers the password, encrypted: for that document, or as a known password of the space that opens the next
statement of the same bank by itself.

**File** – suggestions say whether they were found in the text or need a check, and *Why these suggestions?* names the
matching rule, the name in the text or the learned words. The **date of a letter** is found without AI: the date after
the place ("Berlin, den 3. März 2025", "Paris, le 1er mars 2025"), after "Datum:" or "Date:", or alone in the head –
not a due date, a period, a birth date or "Ihr Schreiben vom …"; month names in all seven languages and 年月日;
`03/04/2025` is read in the order of your country (Settings › General › Country) and marked *check* while none is
set. Built-in types: invoice, payment reminder, credit note,
contract, letter, receipt, till receipt, insurance, tax, payslip, statement, other (more can be added); a payment reminder or credit
note is recognised by its heading ("Mahnung", "Zahlungserinnerung", "Gutschrift", "credit note", "rappel", "avoir",
"sollecito", "nota di credito", "recordatorio de pago", "nota de crédito" …). Tap to take, tap again or ✎ to edit. Three
large buttons File, Later, Trash (keys → ← Del, Z undo); the next document is there at once, fetched ahead with its page
picture, while the server call runs behind it with Undo in the message. No swiping, no animation: on the phone the stack
is a fixed screen that never scrolls – the page on top, one line of values, one line of tags (× removes, + adds), the
buttons; everything else in a sheet.

**E-invoices** – an XRechnung or another EN 16931 invoice (UBL or CII XML) and a PDF with the invoice XML attached
(ZUGFeRD, Factur-X) are read with the suite's shared library
[werkbank-einvoice](https://github.com/qwertz098/werkbank-einvoice) (also used by MiniERP), in the sandbox or the
reader child like every file. Structured data beats the text rules: number, invoice and due date, gross, net and tax
amount with currency, the seller (as correspondent, an existing one of that name taken), the seller's VAT ID and IBAN,
buyer and order reference, and invoice or credit note from the type code become suggestions marked *from the
e-invoice* (`source: "einvoice"`, `check: "found"`) – filing takes them where nothing is set, a value a person set
stays. An XRechnung without a PDF is shown as a table of its lines, taxes and totals (`document.einvoice`, REST
`GET /api/v1/documents/{id}/einvoice`, MCP `document_einvoice`) and keeps a readable text of its values instead of
its markup (no labels, not the buyer), so search finds it and the learning never takes the XML tags all e-invoices
share; a PDF keeps its pages and shows the data below. The plausibility warnings (lines against net, net plus tax
against gross, missing number, date, seller, currency or gross, amounts that are no number) are shown in the
reader's language; objects take the structured amount (a credit note's negative). Docs books nothing.

**Receipts by QR code** – *Scan QR code* under Scan reads the QR code of a till receipt (camera with the browser's QR
reader, else a picture the server reads; `receipt.read_qr`, nothing fetched). A link to a digital receipt shows its
host; only *Fetch receipt* (`receipt.fetch`) fetches it – https only, never an internal address (checked at every
redirect), ≤ 20 MB, PDF, picture or HTML (HTML becomes a PDF with the [PDF renderer](#pdf-renderer), else it waits in
the quarantine) – into the normal intake with the source
`url`. The German TSE code on paper receipts (KassenSichV) is read locally from a stored picture or PDF: date, total
and the type *Till receipt* become found suggestions (`source: "receipt_qr"`), the gross amounts per VAT rate,
payments and TSE numbers are shown on the document page (`fields._receipt`).

**Many documents at once** – tick documents in the list (Shift for a range, or every match of the current filter) and
change them together: tags, type, correspondent, object, a custom field, move, keep the paper longer, read again, delete. Docs first
shows what changes and what is skipped and why ("37 documents, 3 without the right to change them"), then changes
exactly those, each through the same command and checks as one by one. Every change stays in the document's history,
marked as part of the batch, and the whole batch is undone in one step; a workflow is applied to the documents already
there the same way. A batch teaches Docs as one decision, and for an AI agent a batch that deletes or moves is one
proposal for the whole group.

**Pages, without touching the original** – a page is turned only for display (page pictures, thumbnail, large view,
the PNG for agents; a page read by text recognition is read again turned). Before a scan is read, Tesseract's
orientation detection (OSD) looks at each page; when it is sure, the page is read upright and the turn is proposed on
the stack and the document page (*Turn* or *Leave*, both with Undo). **Split** (✂ between pages, or at Docs'
separator sheets) and **Merge** (tick documents in the list) make *new* documents from copied pages: pypdf copies a
page's content and image streams as they are – nothing is decoded or encoded again (tested byte for byte), a turned
page gets `/Rotate` in its page dictionary only, and JPEG or PNG pictures become pages with their compressed data
unchanged. The original stays byte for byte, leaves the stack and is linked to the new documents as their source; the
new file is marked as made by Docs. Everything in the history; for agents a write (it creates, it deletes nothing).
A merged document takes the sources' tags and what they agree on – type, correspondent, dates, amount with its
currency (two currencies are never mixed), own and custom fields, the paper place, the ASN when exactly one has one –
plus the latest destroy date (retention is never shortened) and all their notes; where they differ the merge dialog
asks which one (`choose`; 409 `conflicts` otherwise, `dry_run` shows it); objects follow the tags with a cost proposal
of their own. On request the sources go to the trash (`trash_sources`; for agents then a proposal), and then their open
reminders move to the new document and it gets their links; **Undo** brings back the state before (sources back on
the stack, reminders back, the merged document in the trash; with `dry_run` it only previews).
**Arrange:** pages are dragged into another order (mouse on the picture; on phones the ⠿ handle), moved with ← →, left
out with ✕, blank pages left out in one click; *Save as a new document* makes a document of them, and *Merge* can mix
the pages of several documents page by page. **Several originals in one document:** by default the new document
*takes* the sources' original files, bit for bit (role `original`, named in its file list) – one document remains;
the sources leave lists, trash and backups, and Undo – or *Separate again* on the new document, at any time – separates
them again (`take_originals`; agents: a proposal); arranged or merged twice, the first original moves on with it.
**Download as shown** gives a turned document's pages turned, as a PDF made by Docs, beside the original.
**PDF forms:** *Fill in form* on a PDF with form fields writes the values into a copy that becomes the next version;
the empty form stays as the version before (`document.form`, `document.form_fill`). The page is shown beside the
fields with every field marked. **Arranging a filed document** keeps it filed with its date, costs, tasks, reminders
and history. **Through the results:** a document opened from a list or search shows *‹ 3 of 17 ›*; arrows, ← → and a
swipe on the phone open the next result, Back returns to the list where you were. On the phone the document fills the screen; its actions are behind
a floating ⋯ button, and its status is a symbol right of the title (stack, folder, trash can).
Buttons, and dragging in the Pages dialog; on the stack too. With the other kinds of files: a PDF with a password is shown, turned and read from
its unlocked copy once a person opened it, and split or merged only when the PDF's own permissions allow taking pages
out (owner password, or changing/assembling allowed; noted when it is opened; else 422 `not_copyable`, before it is
opened 422 `pdf_locked`); mails and Office files have no pages to copy (422 `not_copyable`); an app's document (ERP
link) is read only for people (409 `app_owned`), and an app's service token does not get these commands (403
`app_scope`): it sends a new version. A new version starts the page state (turns, proposals) and the duplicate
signature afresh. The file of copied pages names its sources (`derived.from`) only to a reader who may read them;
the others are just counted (`hidden`).

| | |
|---|---|
| ![The Pages dialog: one page moved, one left out, the blank page marked](docs/screenshots/pages-arrange.png) | ![Merge page by page, A and B, and what becomes of the sources](docs/screenshots/merge-pages.png) |
| **Arrange** a document's pages: drag, ← →, ✕, turn, leave out the blank page, split. | **Merge** page by page; by default one document remains with the sources' originals in it. |
| ![Fill in a PDF form](docs/screenshots/form-fill.png) | ![The Pages dialog on a phone](docs/screenshots/pages-phone.png) |
| **Fill in form**: the page beside the fields, each field marked; the filled copy becomes the next version. | On the **phone** compact tiles, ⋯ moves a page by one or to a place, rare buttons under *More*. |

**Possible duplicates** – a bit-identical file is refused (409); a second scan of the same letter is not identical. Such
a document says "looks like …" on the stack and its page when another one of the same space has the same
correspondent, date and amount, or almost the same text (an estimated Jaccard similarity of at least 0.85 over word
pairs, with dates and amounts – set or suggested – not contradicting, so monthly letters of one template stay apart).
Open the other one, mark **Not a duplicate** (stays, with Undo) or move one to the trash; Docs never deletes one by
itself. **Filters › Status › Possible duplicates** lists them all. Never across owners (Docs and an app); a hint to
an app's document, and the filter's list and count, show only what the app lets the person read. Measured with 50,000 documents (70 % letters of 400
templates, 300 rescans with OCR slips): 298 of 300 rescans found, no template letter marked; per new document 0.4 ms
for the signature and 5 ms (SQLite) / 15 ms (PostgreSQL 19) to look up and store the hints, 1.3 / 3.3 ms for the hints
of `document.get`, 165 / 90 ms for the filtered list (the unfiltered list takes 395 / 127 ms); 0.7 KB (SQLite) / 1.2
KB (PostgreSQL) per document for signature and bands. The signatures are made again from the text (a background job
fills them for older documents, 1,000 per minute), the hints and "not a duplicate" marks are in every backup.

**Incomplete scans** – a sheet forgotten in the feeder, the whole bundle scanned again: Docs compares documents page by
page and says on both "Incomplete scan – every page is also in ‘…’, there also page 3" (the other one: "‘…’ is an
incomplete scan of this document"), on the stack and the document page, whichever was scanned first. A page matches
another one by its text (MinHash of its word pairs, at least 0.65 equal, and the numbers on it alike – so letters of one
template stay apart) or, for pages without text, by a small picture of the printed area (16 × 16 cells, turned any
way); blank backs of duplex scans do not count; the order of the pages does not matter. One document is an incomplete
scan of another of the same owner and space when every one of its pages matches its own page there, the other has
more pages but at most twice as many, and dates and amounts do not contradict; documents made from each other's pages
(split, merge, separator sheets) never are. **Trash the incomplete one…** shows what is carried over to the complete
document – tags, type, correspondent, dates, amount, own and custom fields, the ASN with its number range, place, retention (only later), note, reminders,
reply links – where it has nothing yet; where both have different values the person chooses (never overwritten
silently); then the incomplete one goes to the trash, and **Undo** brings it back and takes back what was carried over
(what was changed since stays). **Not incomplete** dismisses the hint (with Undo); **Filters › Status › Incomplete
scans** lists them. Never automatic; for an agent it is a proposal a person confirms (`document.incomplete_accept`, one
per pair; `dry_run` shows the plan), an app's document stays read only (409 `app_owned`), and hints and the filter
name only documents the reader may read. The fingerprints (`page_print`, `page_band`) are made again from the text and
the page offsets kept with each document, so they are not in backups; a background job fills them for older documents
(text layer per page, pictures rendered small, no new text recognition). Measured with 50,000 documents (70 % letters
of 400 templates with 1–4 pages, 5 % scans without text, 300 rescans with one page left out and 3 % of the words read
wrongly): 294 of 300 found (the others lost several numbers to the slips), no letter of a template and no other
document marked; per new document 0.2 ms per page for the fingerprints and 5.5 ms (SQLite) / 18 ms (PostgreSQL 19)
for fingerprints, bands, the lookup and the hints (a new letter without a pair 4 / 11 ms; a scan without text, compared
by its pictures, 19 / 41 ms); 1.5 / 4.6 ms for the hints of `document.get`; the filtered list 150 / 81 ms; 1.6 KB
(SQLite) / 3.4 KB (PostgreSQL) per document for fingerprints and bands. The picture of a page without text costs
about 50 ms per page (a 300 dpi scan rendered small; a JPEG photo 15 ms) – next to seconds of text recognition, or
alone when recognition is off. Without text recognition, letters of one template look alike in their pictures: such
a hint is more often wrong, which is why it stays a proposal a person checks.

**File versions and sending by mail** – the document page lists every version of its file (date, size, short
checksum, who stored it; the current one marked), each to open or download, and "New version" stores a corrected file
next to the old ones, which never change (an ERP's document gets its versions from the ERP). "Send by mail" sends one
document or a selection of the list to an address the person types – the originals, optionally the unlocked copy of a
password-protected PDF and the read text – over the installation's mail server; never automatically, an AI agent only
proposes it, every document's history names the recipient (never the content). Workflows also start when chosen
values **change** (tags, type, correspondent, an own field …), not on every save, and never again on their own change.

**Custom fields, filters, number ranges** – an administrator (or the sole user) gives a space **typed custom fields**:
text, number, amount with currency, date, yes/no, choice, web address or a link to another document. They are shown
and edited on the document and in the stack's details sheet, checked per type (an amount always with its ISO 4217
currency; amounts in different currencies are never compared), set for many documents at once and by workflows
(`custom.<name>`), and kept in their own table with typed columns and an index: with 50,000 documents a condition takes
0.5–3 ms instead of 20–45 ms on the JSON column (SQLite and PostgreSQL). The **document list** filters by document date
and added date from/to, an amount range in one currency, tags all/any/none, several correspondents and types, custom
field conditions (=, ≠, <, >, contains, empty) and owner or space, and sorts by a custom field; the same filter object
goes into saved views, `document.batch` and `workflow.apply_existing`. **ASN number ranges:** besides the default range
(the single range of before), a range per space or per paper box with its own prefix and format (`F-00012`), its own
next number, never a number twice; labels, the label sheet, the search (`q = "F-00012"`) and the boxes show the range.
The label sheet records the highest number printed: an ASN cleared again (read wrongly, typed by mistake) moves the
next number back to just after the numbers in use and the labels printed – never onto a printed label; for ranges
from before 2026-12-13 the printed labels are not known, so only a person lowers it (`paper.range_save`).

**Tag tree** – a label can sit under another one (*Parent tag* in Settings › Filing, `tag.update` / `tag.create` with
`parent_id`; at most five levels, never under itself or a tag below it, status tags stay at the top). A filter on a tag
also finds the documents of every tag below it – in the list and the search, saved views and their counts, batches and
the MCP tools; negated tags exclude the tags below too, and `tags_exact` (*Only the chosen tags* under *More filters*)
takes the tag alone. The tags are resolved to ids from the small tag table first (walked in Python, cycle-safe, the same
on SQLite and PostgreSQL), so the list's filter stays `tag_id IN (…)` on the index of the load test; no migration.
Settings › Filing shows the tags as a tree (branches collapse, remembered per browser) and the filter column indents
them; chips and the tag field show the path ("House › Power"). `tag.list` gives `count` (the tag itself), `count_tree`
(with the tags below, each document once) and `path`. Deleting a tag moves the tags below it up to its parent (with
Undo, as every delete); merging moves them to the tag that stays. Backups (`docs.json` and `data/`) and imports from a
Docs set or Paperless-ngx keep the tree.

**Statistics** – the page *Statistics* (side bar; on the phone under *More*; owner 2026-12-28) shows numbers and charts
of the documents the person may read, for one space or all and a range of years of the document date: documents per
month (per year beyond three years) by document date and by the day they came in, by type, top correspondents, top tags
(a parent tag counts the documents of the tags below it, each once), amounts per currency (never added across
currencies; a credit note counts negative, a payment reminder not at all, as in an object's costs), due in 30 and 90
days and overdue unpaid, the stack's size and age, storage, how often learned suggestions were taken rather than
changed (the counts of the Learned page) and how the text was read (text layer, OCR, AI text recognition – there is no
other record of AI use, so nothing more is shown). Every tile, bar and period opens the document list with the same
filters (new list filters `due_from`, `due_to`); every chart is hand-made SVG with its table twin (*As table*), the
keyboard (arrows, Enter) and the scheme's colours. One command, `stats.overview` (`GET /api/v1/stats`, MCP
`stats_overview`), with the same space filter as `document.list`; see [Performance](#performance).

**More colour** – Settings › General › *Colour*: *Subtle* (default, the look as before) or *Colourful*, per browser
(`localStorage` `docs-colour`, set as `data-colour` on `<html>` before the first paint). Colourful takes the current
wb-themes scheme's tokens (also the contrast look): an accent per document type on the tiles, tag chips tinted with
the tag's colour, coloured menu icons (icon style *Automatic* then means *Colour*), tinted stat tiles, headings with an
accent bar, the stack's facts tinted by found / to check. Colour goes into backgrounds, borders and marks; text keeps
the text colours, so its contrast stays (checked by `e2e/stats.e2e.mjs`). The attribute and key are Docs' own for now;
they could move into the suite's building block wb-themes (and the chart symbol of the menu into wb-icons) once other
apps want them.

| | |
|---|---|
| ![Views](docs/screenshots/documents.png) | ![A question in the search](docs/screenshots/question.png) |
| **Views** as tiles: to do, unpaid, tax this year and last year, contracts and insurance, bank statements, paper originals, your own (made with "+ New view", renamed, their filters changed; a built-in one copied as a template). | **Ask** in the search field; the answer cites the documents it comes from. |
| ![A document with payment, space and reply](docs/screenshots/document.png) | ![Large view](docs/screenshots/viewer.png) |
| **Documents** with their space (move them to another one you may write in), GiroCode and a checked IBAN, **Reply**; drag the original to the desktop (Chrome, Edge). | **Large view** inside the app, every page, zoom, open in a new tab. |
| ![Objects](docs/screenshots/objects.png) | ![An object with its costs](docs/screenshots/object.png) |
| **Objects**: a house, a flat, a car – each bundles its documents by its own tag. | **Costs** per year and category, read from the documents and confirmed by you; per m² or per 100 km. |
| ![A bank statement as a table](docs/screenshots/bank-file.png) | ![Workflows](docs/screenshots/workflows.png) |
| **Bank files** (camt.053/052, MT940, CSV, pain.001) stay documents and are shown as a table. Docs books nothing. | **Workflows** as a toolbox: when – and if – then; buttons like "Paid" on every fitting document. |
| ![Scan](docs/screenshots/scan.png) | ![Help](docs/screenshots/help.png) |
| **Scan** with the phone or the webcam; without network scans wait on the device and go up later. | **Help** in the app for every page, in all seven languages. |
| ![Settings › Learned](docs/screenshots/settings-learned.png) | ![Settings › Sources with Microsoft 365](docs/screenshots/settings-sources.png) |
| **Learned**: per space the words each tag, correspondent, type and cost category is recognised by, and the recipients of the shared inbox – delete or reset any of it. | **Sources**: shared inbox, personal drop folders, folders (scanner share, WebDAV, OneDrive/SharePoint) and mailboxes (IMAP, Outlook). |

**Objects** – a house, a flat, a car (more kinds and cost categories can be added): each object bundles its documents
by its own tag in a space (whoever may read or write the space may read or write the object, groups included). From
every tagged document Docs reads the amount, the period (an accounting period on the letter, else the document date),
the cost category (electricity, gas, water/sewage, heating, waste, street cleaning, property tax, insurance,
repair/maintenance for a property; fuel/charging, insurance, vehicle tax, workshop, MOT/inspection, tyres,
parking/tolls, financing/leasing for a vehicle) and a vehicle's odometer reading – as proposals you confirm. A credit
note is proposed as a negative cost (money back); a payment reminder without an amount, since it repeats an invoice
(enter a reminder fee if you want it counted). Categories are learned per space like tags (Settings › Learned). The object page shows the costs per year and category
as a table and a chart, the change to the year before, per m² (living area) or per 100 km (odometer readings), and
exports them as CSV; amounts in different currencies are never added up (each currency gets its own total). Deliberately simple: no renting, no tenants – a landlord app or the ERP reads objects, their
documents and costs through the API and MCP.

**Paying and bank files** – contracts and money belong to the ERP (decision of 2026-12-12); Docs keeps what belongs to
the document: due dates, amounts, IBAN and payee recognised in it, reminders on it, and paying it from the document –
the **GiroCode** for euro and the **Swiss QR-bill** for CHF/EUR, both also read from a scanned invoice; the IBAN is
checked offline for all IBAN countries with a built-in bank directory (the Bundesbank file is optional) and against
the payees of your own invoices. **Bank exchange files stay documents:** statements (camt.053/052, MT940, CSV of the
common German, Austrian, Swiss, French, Dutch, Italian and Spanish layouts) and payment files (pain.001) are
recognised as "Bank statement" or "Payment file" with account, period or execution date, total (one per currency)
and number of entries, searchable and taggable, and shown as a readable table (date, amount, counterparty, purpose) instead of XML
or CSV. Docs books and matches nothing. The tax views follow the country's tax year (UK from 6 April, Australia from
1 July …).

**Microsoft 365** (Settings › Sources) – OneDrive (personal, work or school) and SharePoint libraries over Microsoft
Graph as folder sources (administrators), and **Outlook mail** for every person, with your own app registration (client
id and tenant, no secret; "Allow public client flows"). Sign in with a device code, choose the drive and folder (or
paste a library's address) or the mail folder; Docs asks Graph for changes only (delta queries) and afterwards keeps,
moves (`Docs-abgelegt`) or deletes the files, or keeps, moves, marks read or categorises the mails. Sub-folders and
Outlook categories become tags; mails go through the same rules as mail to Docs (allowed senders, `@name`/`#tag`, the
shared inbox). Only your own files come from your own cloud; nothing of Docs goes to Microsoft. The refresh token is
stored encrypted like other source passwords.

**Reply to a letter** – Docs reads the sender's address, the references (customer, invoice and contract number, file
reference, date), what the letter asks for and its deadline, asks what it cannot know (agree or object? which date?)
and writes the reply in the letter's language with your own address: editable, as a new PDF or as text for a mail,
filed next to the letter with a reminder for the deadline. With an AI if one is set up, else from templates.

**Search help** – prefixes in the search field become filters: `tag:`, `korrespondent:`/`correspondent:`, `art:`/`type:`,
`jahr:`/`year:` (`2023-2025`, `current`, `last`), `bereich:`/`space:`, `feld:Name=Wert` (`~` contains, `<` `>`),
`asn:`, a minus excludes a tag, values with blanks in quotes; the empty field lists them and the values after the colon
are completed (`search.terms`, only names the person may use). **Similar words**, on by default and without AI
(`expand`): a word also matches its umlaut spellings, its stem as a prefix (plural, inflections), synonyms (a short
built-in list plus the built-in types' names in seven languages) and the parts of German compounds – both ways, because
the full text holds a compound's parts as words of their own (`searchterms.compound_words`; older entries are written
anew in the background, `search.body_update`). With AI on, `expand_ai` lets the model add a few terms per word (cached).
**Count questions** ("Wie viele Rechnungen von X 2025?", "how many …") are answered by `ask` from the list's own
filters – an exact number, the filters as a search text and a link to that list; the language model is not asked.

**Links by cited reference numbers** – a document whose text names the invoice number (applied, recognised or from
the e-invoice), a custom text field value or the ASN of another document of the same space – after a label (invoice,
customer, contract, order, case or file reference, „Ihr Zeichen“, „Aktenzeichen“ in the app's languages) or as a token
of letters and digits – gets the suggestion **Refers to** (`refs.py`, rules only). Accepted it is a document link
(`refers_to`, shown on both as „Refers to“ / „Referred to by“), declined or removed it is never suggested again. Both
orders of arrival work (a new owner of a number finds the documents citing it through the full text); the background
job looks at new and changed documents and once at all older ones (`document.links_rescan` marks a space again).

**People, spaces, groups** – personal spaces and entities (household, company) shared to read or write, also through
**groups** (administrators manage them; with a sign-in service in front a group can follow the one of the same name
there); every right counts at once, everywhere – lists, search, questions, export, reminders, MCP.

**Central scanner** – a folder source can be the **shared inbox**: Docs reads the recipient from the letter's address
block, sends sure ones straight into that person's or entity's space and keeps unsure ones for an administrator; one
click assigns, and Docs learns how that recipient is written. **Personal drop folders** (`consume/personal/<login>/`)
for scanner profiles such as "Scan to Anna". Mail to `eingang@your-domain` works the same way. **Separator sheets**
(Settings › Filing › Paper, seven languages, QR code `DOCS:SEPARATOR` on both sides): a source with "Split at separator
sheets" (off by default, also for existing sources) makes one document of each run of pages between two sheets – in
the shared inbox each finds its own recipient; the sheets are left out, the batch scan stays as their source.
**ASN sheets** (QR code `DOCS:SEPARATOR:<ASN>` on both sides, printed one- or two-sided) split the same way and give
the next document that number – no label to stick on; their blank back is left out. "Leave out blank pages" on a source
drops empty pages (no text, empty picture) from what it makes; the scan itself stays unchanged. An
**ASN label** is read from its QR code (the text is the fallback; the labels of every number range); a number in use,
or a different ASN on the document, is offered to check, never overwritten. A number is filed by itself only when it
is written as its range prints labels and lies at most `DOCS_ASN_READ_WINDOW` beyond the range's next number – the
"ASN 202512345" of a delivery notice is only offered to check and never moves the number range.

![ASN sheets to print, the code on both sides](docs/screenshots/asn-sheets.png)

**OpenTodo** – with a connection to your own [OpenTodo](#opentodo) a document becomes a task or a note there (prefilled:
"Pay: <partner> <amount>" with the due date for an invoice, a link back to the document), or is linked to an existing
one; the document shows title, due date and state of its tasks, done or deleted comes back by webhook.

**Reminders** by e-mail, push, phone calendar, Telegram, WhatsApp, ntfy or webhook – to a person, everyone (or only the
writers) of a space, or a group, worked out when they are sent, each person in their own language. Also: paper
originals by archive serial number (ASN) with boxes, labels and a destroy date that saving only moves later (earlier
or none is a correction with a reason, `document.retention`, for agents a proposal); **text recognition** in German
and English, more languages loaded on demand (`DOCS_OCR_LANGS` or Administration), each document read in
its own language; help in every language; **every function over the API and MCP** with the same rights as in the app
– the few routes that cannot be commands are listed under [Not commands, and why](#not-commands-and-why).

## Quick start

```sh
git clone https://github.com/qwertz098/Docs.git && cd Docs
cp examples/single.env .env
docker compose up -d          # builds the image the first time
```

Open http://127.0.0.1:8090 – one person, SQLite, no sign-in, this machine only.

Without Docker (also on Windows): the [desktop app](#desktop-app) in the mode "only this computer".

### Folders

The container runs as uid 10001. Host folders it writes into – the scanner folder (`DOCS_CONSUME_DIR`, default
`./consume`), the backup folder (`DOCS_BACKUP_PATH`, default `./backups`) and the export folder (`DOCS_EXPORT_PATH`, default `./export`) – must be writable for that user, or
backups and "move after taking" in a folder source fail. Once, before the first start:

```sh
mkdir -p consume backups export && sudo chown -R 10001 consume backups export
```

With **personal drop folders** switched on (Settings › Sources) Docs creates `consume/personal/<login>/` for every
active person; point a scanner profile ("Scan to Anna") at that folder and the documents land in Anna's personal space.
Mount a NAS share with `uid=10001`. The import folders are mounted read-only and only need to be readable.

## Setups

One `compose.yaml` for everything; the env file chooses the services (`COMPOSE_PROFILES`, see
[Compose profiles](#compose-profiles)) and how Docs is reached – every switch is an environment variable
([Configuration](#configuration)). Ready-made files in [`examples/`](examples/README.md):

| Setup | Sign-in | Open to the internet | Profiles |
|---|---|---|---|
| [`single.env`](examples/single.env) | none, one person, 127.0.0.1 only | nothing | – |
| [`team-lan.env`](examples/team-lan.env) | login card, https through Caddy on the LAN address | nothing (on the road: your VPN) | `postgres,ocr-ai,caddy` |
| [`team-full.env`](examples/team-full.env) | as team-lan; + local AI, sandbox with virus scan, PDF renderer, mail receiver, intake port, OpenTodo | 443 intake and OpenTodo, 25 mail | `postgres,ai,ocr-ai,sandbox,clamav,render,mx,intake,caddy,opentodo` |
| [`exposed-caddy.env`](examples/exposed-caddy.env) | login card at home, Authelia with second factor from the internet – one account | 443 app and portal | `postgres,ocr-ai,sandbox,clamav,caddy,authelia` |
| [`exposed-npm.env`](examples/exposed-npm.env) | Authelia with second factor, behind Nginx Proxy Manager | 443 app and portal | `postgres,ocr-ai,sandbox,clamav,npm,authelia` |

Add `agent` to any of them for the agent with your subscription in its own container. The team and exposed examples
set `DOCS_LANGUAGE=de` (reminders and server texts in German for people who have not chosen a language).

## Architecture

How the parts connect – drawn from `compose.yaml`, `caddy/`, `npm/` and `backend/app/main.py`. Solid lines are always
there (or with the profile), dashed ones are opt-in; the labels name the Compose network, volume or Unix socket. The
same picture is in the app under Help › "Reachable from outside"; sources: [`docs/architecture.mmd`](docs/architecture.mmd),
[`docs/signin-paths.mmd`](docs/signin-paths.mmd), [`docs/desktop-modes.mmd`](docs/desktop-modes.mmd).

![Docs from the outside in: ports, proxies, containers and networks](docs/architecture.png)

<details><summary>Mermaid source (also in <code>docs/architecture.mmd</code>)</summary>

```mermaid
flowchart TB
  %% Docs from the outside in, drawn from compose.yaml, caddy/, npm/ and backend/app/main.py.
  %% Solid lines: always or with the profile; dashed: opt-in. Edge labels name the Compose network, volume or socket.
  subgraph OUT["🌍 Outside – who connects"]
    phone["📱 Phone / browser<br/>PWA · intake app · Android share"]
    desk["🖥️ Desktop app, server mode<br/>device token"]
    homedev["🏠 Home network / VPN"]
    sender["✉️ Mail senders"]
  end

  subgraph PORTS["Published ports – each only on its own bind address"]
    p443["<b>443</b> (+80) · DOCS_PROXY_BIND<br/>docs.example.com – app<br/>auth.docs.example.com – portal<br/>in.docs.example.com – intake<br/>todo.example.com – OpenTodo"]
    p8443["<b>8443</b> · DOCS_LAN_BIND<br/>docs.home.arpa<br/>LAN address only"]
    p25["<b>25</b> · DOCS_MX_BIND<br/>MX of DOCS_INBOX_DOMAIN"]
    p8091["<b>8091</b> · DOCS_INTAKE_BIND<br/>127.0.0.1"]
    p8090["<b>8090</b> · DOCS_BIND<br/>127.0.0.1"]
  end

  subgraph PROXY["Reverse proxy – profile caddy or npm"]
    rp["<b>Caddy</b> (.2) or <b>Nginx Proxy Manager</b> (.3)<br/>TLS · HSTS · body limits<br/>removes Remote-* and the secret from clients"]
    authelia["<b>Authelia</b> – profile authelia<br/>password + TOTP / passkey<br/>its user file is written by Docs"]
  end

  subgraph TAKE["Taking files – no data, no database"]
    intake["<b>intake</b> :8091 – profile intake<br/>/i/&lt;code&gt;: scan, upload, share"]
    mx["<b>mx</b> :2525 – profile mx<br/>allowed senders, never relays"]
  end

  subgraph DOCS["docs container – uid 10001, read-only, no capabilities"]
    isock["<b>docs.sock</b> – internal listener<br/>intake routes only"]
    api["<b>FastAPI app</b> :8080<br/>web app · PWA · REST /api/v1 · login card<br/><b>/mcp</b> MCP for AI tools (person's token)<br/><b>/api/v1/device/*</b> desktop uploads (device token)<br/><b>mcp.sock</b> MCP for the agent (agent token only)"]
  end

  subgraph AGENT["agent container – profile agent: no /data, no database, no .env"]
    relay["<b>relay</b> uid 10001 · relay.sock<br/>fixed commands only"]
    agents["<b>Claude Code · Codex · OpenCode</b><br/>uid 10002, MCP at 127.0.0.1:8099"]
  end

  subgraph SANDBOX["network sandbox – internal, no internet"]
    sbx["<b>sandbox</b> – profile sandbox<br/>checks and reads every file"]
    clam["<b>clamav</b> – profile clamav"]
    ocr["<b>ocr</b> AI reader OvisOCR2<br/>profile ocr-ai"]
  end

  subgraph RENDER["network render – internal, no internet"]
    gtb["<b>gotenberg</b> – profile render<br/>HTML and Office files → PDF<br/>JavaScript off, nothing loaded"]
  end

  subgraph TODONET["network todo – internal"]
    otd["<b>opentodo</b> :8080 – profile opentodo<br/>official image, own accounts<br/>volume opentodo-data"]
  end

  subgraph AINET["network ai"]
    llm["<b>llm</b> Qwen3.5 4B · <b>embed</b> Qwen3-Embedding<br/>profile ai"]
    tfetch["<b>tessdata-fetch</b> – one-shot<br/>DOCS_OCR_LANGS from github.com<br/>tessdata_fast 4.1.0 → volume tessdata"]
    helpers["ocr-fetch · clamav-update<br/>AI-OCR model, virus signatures"]
  end

  db[("<b>PostgreSQL 19</b><br/>network db, internal<br/>profile postgres – or SQLite")]
  vols[("<b>volumes</b><br/>docs-data · tessdata · models · clamavdb<br/>./backups · ./consume · import (ro)")]

  subgraph CLOUD["☁️ Outside services – opt-in, each by a source or setting"]
    aiapi["AI providers<br/>Claude · OpenAI · Mistral · Gemini · OpenRouter"]
    msgraph["Microsoft Graph<br/>OneDrive · SharePoint · Outlook"]
    store["WebDAV · rclone<br/>backup targets, folders"]
    imap["IMAP mailboxes<br/>Paperless-ngx / Papra API"]
    push["SMTP · Web Push · Telegram<br/>WhatsApp · ntfy · webhook"]
  end

  phone --> p443
  desk --> p443
  desk --> p8443
  homedev --> p8443
  sender --> p25
  homedev -.->|"this machine only"| p8090

  p443 --> rp
  p8443 --> rp
  authelia -->|"forward auth: yes / no + Remote-*"| rp
  rp -->|"network edge"| intake
  p8091 --> intake
  p25 --> mx

  rp ==>|"network proxy · LAN site: login card<br/>public site: Remote-* + X-Docs-Proxy-Secret"| api
  p8090 --> api

  intake -->|"volume intake-socket"| isock
  mx -->|"volume intake-socket"| isock
  isock --- api
  api <-->|"volume agent-socket<br/>relay.sock: fixed commands<br/>mcp.sock: MCP, agent token"| relay
  relay --> agents

  api -->|"network sandbox"| sbx
  api -->|"network render"| gtb
  api <-->|"network todo<br/>API · webhook"| otd
  rp -->|"network proxy"| otd
  sbx --> clam
  sbx --> ocr
  api -->|"network ai"| llm
  api -->|"network db"| db
  api --- vols

  agents -.->|"network agent"| aiapi
  api -.->|"opt-in"| CLOUD

  classDef out fill:#FDF3E1,stroke:#B26A00,color:#1B2330
  classDef port fill:#FCE8E6,stroke:#C62828,color:#1B2330
  classDef proxy fill:#EDE7F6,stroke:#5E35B1,color:#1B2330
  classDef app fill:#E3F2FD,stroke:#1F6FD1,color:#1B2330
  classDef take fill:#E0F7FA,stroke:#00838F,color:#1B2330
  classDef agent fill:#FFF8E1,stroke:#8D6E00,color:#1B2330
  classDef svc fill:#E8F5E9,stroke:#2E7D32,color:#1B2330
  classDef cloud fill:#F1F3F5,stroke:#5D6878,color:#1B2330,stroke-dasharray: 4 3
  class phone,desk,homedev,sender out
  class p443,p8443,p8091,p25,p8090 port
  class rp,authelia proxy
  class api,isock app
  class intake,mx take
  class relay,agents agent
  class sbx,clam,ocr,gtb,otd,llm,tfetch,helpers,db,vols svc
  class aiapi,msgraph,store,imap,push cloud
```

</details>

- **One app container** (`docs`): FastAPI with the web app, the REST API (`/api/v1`, Swagger at `/docs`), MCP at
  `/mcp` and the desktop app's device routes. Every feature is a command in one registry; UI, REST and MCP only call
  commands (Kristian 2026-12-12: „Alles immer über api und mcp.“) – the exceptions are listed below.
- **Two internal listeners** on Unix sockets, no network: `docs.sock` (volume `intake-socket`) serves only the intake
  routes to the `intake` and `mx` containers, which have no network to Docs, no data and no database; `mcp.sock`
  (volume `agent-socket`) serves MCP only to the agent container and only with a short-lived agent token. The relay in
  the agent container listens on `relay.sock` in the same volume and starts nothing but the fixed agent commands.
- **Networks:** `proxy` (Caddy .2, NPM .3, Docs, Authelia) and `edge` (Caddy, NPM, intake) with fixed addresses, so
  Docs and the intake port trust forwarded headers only from the two proxies; `sandbox` is internal (Docs, sandbox,
  ClamAV, AI reader – no internet); `render` is internal (only Docs and the PDF renderer Gotenberg – no internet); `db`
  is internal (only Docs reaches PostgreSQL); `ai` (llm, embed, tessdata-fetch
  and the download helpers); `intake` (intake, mx); `agent` (the agent container's way to its provider); `todo` is
  internal (only Docs and OpenTodo, profile `opentodo`: Docs → `http://opentodo:8080`, its webhook →
  `http://docs:8080`), and OpenTodo is in `proxy` too (Caddy/NPM, and its way out for web push and maps).
- **Ports:** every published port has its own bind address – the app on `DOCS_BIND` (127.0.0.1), Caddy's home-network
  site on `DOCS_LAN_BIND` (the LAN address, port 8443), Caddy/NPM 80 and 443 on `DOCS_PROXY_BIND`, the intake port on
  `DOCS_INTAKE_BIND` (127.0.0.1), OpenTodo's own port 8092 on `DOCS_TODO_BIND` (127.0.0.1), port 25 on `DOCS_MX_BIND`,
  NPM's admin UI on `DOCS_NPM_ADMIN_BIND` (127.0.0.1).
  Docker publishes past the host firewall – ufw rules do not apply – so the bind address is the real limit; never
  `0.0.0.0` for the app.

**Ways in.** Rule: open as little as possible.

- **Home network:** Caddy (`caddy`, `DOCS_LAN_SITE=on`) serves `https://docs.home.arpa:8443` with its own certificate
  authority (install the root certificate once per device:
  `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`). The site has its own port,
  bound only to the LAN address, instead of trusting the client address (which rootless Docker, Docker Desktop,
  Podman or IPv6 can make look local). Sign-in needs https; plain http answers `https_required` unless
  `DOCS_INSECURE_COOKIE=1` (only in a network you trust completely: password and session travel readable).
- **On the road: your VPN** (Fritzbox/router WireGuard, Tailscale, Headscale) – set up by you, nothing in Docs.
  Without the VPN the installed app still opens, says so, and scans over the intake link.
- **Only the intake public:** profiles `intake` + `caddy` with `DOCS_INTAKE_SITE=on`; `in.your-domain` → intake port.
  It takes scans and files with a personal code and shows nothing; it stays outside the sign-in service. Request
  bodies up to 120 MB, HSTS on every public site.
- **Mail:** profile `mx`, port 25 and an MX record; or no open port with a catch-all mailbox fetched over IMAP.
- **OpenTodo:** profiles `opentodo` + `caddy` with `DOCS_TODO_SITE=on`; `todo.your-domain` → OpenTodo, with its own
  accounts and without the sign-in service ([OpenTodo › In the Compose file](#in-the-compose-file)). Or only at home:
  `DOCS_TODO_BIND=<LAN address>` opens its own port 8092 (plain http).
- **The whole app public:** only behind Authelia (`authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`),
  see [Sign-in](#sign-in). Without a forward-auth service the public site refuses every request. Tunnels through other
  services (e.g. Cloudflare) are not planned: they break the encryption open.
- **Reverse proxy:** Caddy (`caddy/`, sites switched by env) or Nginx Proxy Manager (`npm`, admin UI on 127.0.0.1:81,
  snippets in `npm/`; its first sign-in `admin@example.com` / `changeme` is publicly known – change it at once). Every
  site without forward auth strips `Remote-*` headers, and Docs takes a person from them only together with
  `DOCS_PROXY_SECRET`, which only the forward-auth step sends (header `X-Docs-Proxy-Secret`): a proxy host that lacks
  the snippet cannot name a person. `DOCS_TRUSTED_PROXIES` only for a proxy outside the stack.

Step by step: in the app under Help › "Reachable from outside", and in [`examples/README.md`](examples/README.md).

### Not commands, and why

Every function of Docs is a command in the registry (`backend/app/commands.py`): one typed REST route (`/api/v1`,
Swagger at `/docs`) and one MCP tool at `/mcp`, with the same rights for a person, an API client and an AI agent
(agents only propose where a change touches rights or other people; a command only a person may run is an MCP tool
that answers `people_only`). These routes are not commands because it technically cannot be otherwise – a browser's
sign-in cookie, a file stream, a caller that is not a signed-in person, or static files. The list is
`api.NOT_COMMANDS`; `tests/test_api_surface.py` checks that the app has no other route, that the web app calls only
commands and these, that every command is an MCP tool, and that this table names every exception.

| Method | Path | Why not a command |
|---|---|---|
| POST | `/api/v1/auth/login` | sets the browser's sign-in cookie (HttpOnly); the caller has no credential yet |
| POST | `/api/v1/auth/logout` | clears the browser's sign-in cookie (API clients end a token with it too) |
| GET | `/api/v1/auth/options` | the login card asks which ways to sign in there are; the caller has no credential yet |
| GET | `/api/v1/auth/oidc/start` | a browser navigation to the OpenID Connect sign-in service (redirect, sets the cookie of this sign-in) |
| GET | `/api/v1/auth/oidc/callback` | the way back from there: checks the answer and sets the browser's sign-in cookie (redirect) |
| GET | `/api/v1/auth/return` | a browser navigation back from the sign-in service's portal (redirect past the service worker) |
| GET | `/api/v1/auth/local` | desktop app, only this computer: turns the one-time ticket of auth.local_ticket into the sign-in cookie (redirect) |
| POST | `/api/v1/device/claim` | desktop app: fetches its device token once after the approval; before that it has no credential |
| POST | `/api/v1/device/upload` | desktop app and folder script: file upload (multipart stream) with the device token, which reaches nothing else, or without one under `DOCS_AUTH=none`; `tags`, `folder` + `levels`, `correspondent`, `doctype`, `field` (given.py); `version_of`: a changed file becomes a new version of the document the app made from it |
| GET | `/api/v1/device/drive/files/{id}` | archive as a drive: file download (stream, one byte range) for the desktop app's drive; a device token needs the read scope the person granted |
| POST | `/api/v1/documents/upload` | file upload (multipart stream); the command document.upload takes a file as base64 |
| POST | `/api/v1/documents/{id}/versions` | file upload (multipart stream) of a new version; the command document.add_version takes it as base64 |
| POST | `/api/v1/capture` | scan upload: the PDF and the unchanged camera images (multipart stream) |
| GET | `/api/v1/files/{file_id}` | file download (stream) |
| GET | `/api/v1/documents/{id}/original` | file download (stream) |
| GET | `/api/v1/documents/{id}/thumbnail` | picture (stream) |
| GET | `/api/v1/documents/{id}/page/{n}` | page picture (stream); the command document.page_image answers it as base64 |
| GET | `/api/v1/views/{id}/export` | ZIP download (stream) |
| GET | `/api/v1/export` | ZIP download (stream) |
| GET | `/api/v1/paper/labels.pdf` | PDF download (stream) |
| GET | `/api/v1/documents/{id}/as-shown.pdf` | PDF download (stream): the pages turned as shown, a machine-made copy |
| GET | `/api/v1/documents/{id}/working.pdf` | PDF (stream): the working version – pages turned as shown, text layer, active content left out; `?download=1` as an attachment |
| GET | `/api/v1/paper/asn-sheets.pdf` | PDF download (stream); it records the numbers printed, like labels.pdf |
| GET | `/api/v1/paper/separator.pdf` | PDF download (stream); the command paper.separator_sheet answers it as base64 |
| GET | `/api/v1/agent/skill.zip` | ZIP download (stream) of the agent skill; the command agent.skill answers it as base64 |
| GET | `/api/v1/intake/{code}` | intake port (internal socket): the intake container asks for the person of an intake link; keyed by the link and the internal token, not by a sign-in |
| POST | `/api/v1/intake/{code}` | intake port (internal socket): files for the person of an intake link (multipart stream); the folder script's `tags`, `folder` + `levels`, `correspondent`, `doctype`, `field` (given.py), answer `{accepted, warnings, errors}` |
| POST | `/api/v1/intake/{code}/capture` | intake port (internal socket): a scan for the person of an intake link (multipart stream) |
| any WebDAV method | `/api/v1/intake/dav` | WebDAV intake from the intake port (internal socket): the internal token plus the person's app password; WebDAV methods and XML answers are not commands |
| any WebDAV method | `/api/v1/intake/dav/{path:path}` | the same, below the folder |
| POST | `/api/v1/opentodo/hook/{conn_id}` | OpenTodo's webhook (todos.py): a server, not a signed-in person; the signature with the secret of that connection is the key, rate-limited |
| POST | `/api/v1/inbox/receive` | own mail receiver (internal socket): the raw mail (stream), from the mail container, not a person |
| POST | `/share` | Web Share Target of the installed app: a browser form post with files, answered with a redirect |
| GET | `/act/{token}` | button link of a reminder mail: a confirmation page for a browser without sign-in (signed link) |
| POST | `/act/{token}` | button link of a reminder mail: the confirmation runs the workflow button (document.press) |
| GET | `/calendar/{token}.ics` | calendar subscription: iCalendar stream behind a signed link (calendar apps cannot sign in) |
| any WebDAV method | `/dav` | [WebDAV intake](#webdav-intake): scanners, phone apps and file managers copy files in with the person's app password (HTTP Basic, not a sign-in); write-only, a listing shows only their own recent uploads |
| any WebDAV method | `/dav/{path:path}` | the same below the folder: PROPFIND, PROPPATCH, MKCOL, PUT (stream), MOVE, DELETE, LOCK, UNLOCK |
| OPTIONS | `/` | WebDAV clients (Windows) ask the server's root which methods it knows; only headers |
| GET | `/health` | health check |
| GET | `/health/proof` | desktop app, only this computer: proves this Docs knows the app's token before the app sends it |
| GET | `/.well-known/krischan.json` | manifest for the suite's chat (static) |
| GET | `/openapi.json` | the API description itself |
| GET | `/docs` | Swagger UI: the API description to read and try (signed in) |
| GET | `/docs/oauth2-redirect` | part of the Swagger UI |
| GET | `/redoc` | ReDoc: the API description to read (signed in) |
| any | `/mcp` | the MCP endpoint: every command is a tool there |
| GET | `/{path:path}` | the web app: index.html, assets, service worker, manifest (static files) |
| GET | `/i/{code}/who` | intake port: whose link this is (forwarded over the internal socket) |
| POST | `/i/{code}` | intake port: files (multipart stream, forwarded), with the folder script's fields (see [Folder script](#folder-script)) |
| POST | `/i/{code}/capture` | intake port: a scan (multipart stream, forwarded) |
| POST | `/i/{code}/share` | intake port: shared files from the intake app (multipart stream, forwarded) |

## Sign-in

![The ways to sign in to Docs](docs/signin-paths.png)

<details><summary>Mermaid source (also in <code>docs/signin-paths.mmd</code>)</summary>

```mermaid
flowchart LR
  %% How a request becomes a person in Docs (backend/app/auth.py, caddy/, npm/, authelia/).
  home["🏠 Browser in the<br/>home network"]
  net["🌍 Browser on<br/>the internet"]
  desk["🖥️ Desktop app<br/>server mode"]
  solo["🖥️ Desktop app<br/>only this computer"]
  tool["🤖 AI tool / agent<br/>(MCP)"]

  lan["Caddy LAN site :8443<br/>removes Remote-* and the secret"]
  pub["Caddy / NPM public site :443<br/>removes Remote-* and the secret"]
  auth["Authelia<br/>password + second factor"]

  card["<b>Login card</b><br/>DOCS_AUTH=local<br/>password (scrypt), session cookie"]
  oidc["<b>OpenID Connect</b><br/>DOCS_OIDC_ISSUER, button on the login card<br/>Pocket ID · Authentik · company account"]
  proxy["<b>Sign-in service</b><br/>DOCS_AUTH_PROXY=authelia · external<br/>Remote-User + X-Docs-Proxy-Secret,<br/>only from Caddy .2 / NPM .3"]
  device["<b>Device token</b><br/>/api/v1/device/* only<br/>uploads into the own space"]
  local["<b>Per-install token</b><br/>DOCS_AUTH=none + DOCS_REQUIRE_TOKEN=1<br/>DOCS_SERVICE_TOKEN from the keychain"]
  bearer["<b>Bearer token</b><br/>the person's token, or a short-lived<br/>agent token (as an agent)"]
  none["<b>No sign-in</b><br/>DOCS_AUTH=none<br/>one person, 127.0.0.1"]

  docs(("Docs<br/>one person,<br/>their rights"))

  home --> lan --> card --> docs
  card -->|"button: there and back"| oidc --> docs
  net --> pub --> auth
  auth -->|"yes: Remote-* + secret"| proxy --> docs
  pub -->|"device paths pass Authelia"| device
  desk --> lan
  desk -.-> pub
  lan --> device --> docs
  solo -->|"127.0.0.1:8765"| local --> docs
  tool --> bearer --> docs
  none --> docs

  classDef who fill:#FDF3E1,stroke:#B26A00,color:#1B2330
  classDef edge fill:#EDE7F6,stroke:#5E35B1,color:#1B2330
  classDef way fill:#E3F2FD,stroke:#1F6FD1,color:#1B2330
  classDef core fill:#E8F5E9,stroke:#2E7D32,color:#1B2330
  class home,net,desk,solo,tool who
  class lan,pub,auth edge
  class card,oidc,proxy,device,local,bearer,none way
  class docs core
```

</details>

- `DOCS_AUTH=none` – one person, no password, this machine only.
- `DOCS_AUTH=local` – accounts with password (at least 10 characters, scrypt) on Docs' login card, over https. The
  first administrator comes from `DOCS_ADMIN_LOGIN` and `DOCS_ADMIN_PASSWORD` (used once).
- `DOCS_AUTH_PROXY=authelia` – in addition, a sign-in service in front of the public site: **Authelia** (profile
  `authelia`, Apache-2.0) asks for password and second factor (TOTP or passkey). People, passwords and administrators
  are managed in Docs, which writes Authelia's user file into a shared volume – one account and one password work both
  ways: inside on the login card, from the internet through Authelia. Docs takes the person from the `Remote-*`
  headers only when they come from Caddy or NPM of this stack and carry the shared secret `DOCS_PROXY_SECRET`
  (required with `DOCS_AUTH_PROXY`; `openssl rand -hex 32`).
- `DOCS_AUTH_PROXY=external` – another service manages the people, e.g. **Authentik** as in 2K Werkbank
  (`DOCS_FORWARD_AUTH=authentik`, `DOCS_AUTHENTIK_URL`); unknown people are created at their first visit, members of
  `DOCS_AUTH_ADMIN_GROUP` (`docs-admins`) are administrators. A Docs group marked "take members from the sign-in
  service" follows the group of the same name there (`DOCS_AUTH_HEADER_GROUPS`, default `Remote-Groups`).
- `DOCS_OIDC_ISSUER` – in addition, a button on the login card for an **OpenID Connect** service (Pocket ID, Authentik,
  a company account): Docs talks to it itself, no proxy in front; off by default, see
  [OpenID Connect](#openid-connect).
- **Tokens:** AI tools and agents use MCP with a bearer token (the person's own, or a short-lived agent token; either
  way as an agent: tools of kind `propose` become proposals a person confirms, other write tools run directly,
  people-only tools are refused); the desktop app in server mode holds a **device token** that may only upload into the
  person's own space, ask which checksums Docs holds among what the person may read and, only with the read scope the
  person grants per device, read what they may read through the drive routes (Desktop app › Archive as a drive; behind
  Authelia only `/api/v1/device/(claim|me|upload|has-files|disconnect)` and `/api/v1/device/drive…` pass without its
  sign-in);
  the desktop app's own Docs ("only this computer") runs with `DOCS_AUTH=none` but `DOCS_REQUIRE_TOKEN=1`: every
  request needs the per-install token from the keychain; local AI tools get a separate token (`DOCS_AI_TOKEN`, see
  below). Device tokens end after a year without use (renewed on use); administrators can remove any person's device;
  the pairing key travels in the URL fragment, never in a query.
- **AI token (`DOCS_AI_TOKEN`):** works on **any installation where the variable is set** (at least 20 characters),
  not only in the desktop app, independent of `DOCS_AUTH` and `DOCS_REQUIRE_TOKEN`. It is accepted only on `/mcp`
  (refused on every REST route, `/docs`, uploads and the device routes) and acts there as the **first administrator**
  through MCP, i.e. as an agent: people-only tools (passwords, sign-in, devices, imports, restores, settings such as
  AI and mail-in) are refused; tools of kind `propose` (deleting, moving, merging, sharing and rights, correcting
  retention, mailboxes, sources, workflows, reminders, users and groups – their description says "recorded as a
  proposal") become proposals a person confirms; **every other write tool runs directly** (`document.update`,
  `document.set_text`, tagging, `tag.create`, `entity.save`, `object.save`, `object.cost_save`, `object.kind_save`,
  `backup.plan_run` …).
  On a server with several people it is therefore an administrator-level key for AI tools: set it only when that is
  wanted, and keep it like a password.

- **Service tokens of apps (`DOCS_APP_TOKENS`, Administration › Apps):** the ERP and other apps of the suite act as
  themselves, never as a person, and reach only their own documents – see [App link](#app-link).

Docs itself has no second factor; for the internet that is Authelia's (or Authentik's) job.

![Settings › General: password, sign-out, second factor at Authelia, spaces](docs/screenshots/settings-signin.png)

**Passwords and sessions.** Sessions are stored on the server. Settings › General: change password (ends your other
sessions), sign out, sign out everywhere. Forgotten: an administrator resets it under Administration › People (confirmed with
their own password) and passes on the one-time password shown once; the person must set a new one at the next
sign-in, and their sessions end. Nobody can sign in as administrator any more:
`docker compose exec docs python -m app.auth set-password <login>`. No reset by mail. After a few wrong passwords for
a login from one address (or many from one address) each attempt from there waits longer, up to 15 minutes, also
across restarts; from another address the account keeps working, so nobody can lock it. At most two password checks
run at a time (`DOCS_HASH_CONCURRENCY`). Setting someone else's password needs the administrator's own password.
Signing out with waiting scans asks first (send, keep for me, delete); the device then forgets the intake link and
the scan in progress, and scans are only ever sent under the account that made them.

**Users and admins with the sign-in proxy (Authelia).**

1. First administrator: `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL` in `.env`; Docs writes them to
   Authelia's user file on the first start. Authelia's secrets (JWT, session, storage key) are created by the one-shot
   service `authelia-init` in the volume `authelia-secrets` – nothing secret in the repository, nothing to edit.
2. Add, switch off, make administrator, reset a password: Administration › People, as with the login card; every change is
   written to Authelia at once. A switched-off person can sign in neither way, and their Docs sessions end.
3. Second factor: each person sets it up on Authelia's page (`DOCS_AUTH_PORTAL_URL`, linked in Settings › General).
   Authelia sends a confirmation code by mail (`DOCS_AUTH_SMTP_*`) or, without mail, into a file that administrators
   see in Docs under Administration › People › Sign-in messages. The very first one (the administrator's own):
   `docker compose exec docs cat /authelia/notify/notification.txt`.
4. Sessions: `DOCS_AUTH_INACTIVITY` (1h), `DOCS_AUTH_EXPIRATION` (12h), `DOCS_AUTH_REMEMBER_ME` (3d, `-1` off). A
   password reset, switching off and "sign out everywhere" also end, for Docs, the Authelia sessions Docs has seen
   (Authelia does not pass the sign-in time, so Docs goes by the first sight of its session cookie); Authelia itself
   signs switched-off people out within a minute. Every person needs a mail address. The cookie domain should be
   Authelia's own (`docs.example.com` with the portal at `auth.docs.example.com`). The calendar subscription and the
   reminder buttons are signed links and pass Authelia.
5. Managed in Docs: people, passwords, administrators, spaces, entities, memberships, groups (their names go into
   Authelia's user file for its access rules). Managed at Authelia: the second factor and the sign-in from outside. If
   even more is wanted (groups for other apps, a full admin UI): LLDAP (a user directory with a web UI, GPL-3.0, own
   container) behind Authelia, or Authentik as in 2K Werkbank.

The intake port is never behind the sign-in service: the personal code in the link is the key.

### OpenID Connect

A button on the login card, next to login and password, for people who already have an account at a sign-in service.
It works with `DOCS_AUTH=local`, alone or together with `DOCS_AUTH_PROXY=authelia`; not with
`DOCS_AUTH_PROXY=external` (only one service may name the people). Without `DOCS_OIDC_ISSUER` it is off.

1. At the service, create a client (application) for Docs: authorization code flow, PKCE allowed, redirect address
   `https://<address of Docs>/api/v1/auth/oidc/callback` – one for every address people open Docs at (for example
   `https://docs.home.arpa:8443/…` too).
2. In `.env`:

   ```
   DOCS_AUTH=local
   DOCS_OIDC_ISSUER=https://id.example.com
   DOCS_OIDC_CLIENT_ID=…
   DOCS_OIDC_CLIENT_SECRET=…
   DOCS_OIDC_NAME=Pocket ID
   ```

   The issuer is the address the service names in `<issuer>/.well-known/openid-configuration` (Authentik:
   `https://auth.example.com/application/o/docs/`). Docs has to reach it as well, over https with a certificate it can check.
3. **People who exist in Docs** connect their account themselves: Settings › General › Sign-in › *Connect*, confirmed with
   their Docs password. **Unknown people** are refused unless `DOCS_OIDC_AUTOCREATE=1`; then everybody the service lets
   in gets an account in Docs with an empty personal space. Set it only when the service itself decides who may use Docs –
   never with a service where anybody can have an account.

What Docs does with it:

- A person is recognised by the issuer and the fixed id of their account there (`sub`), never by mail address or login.
  A login that exists in Docs is therefore refused for a new account; its owner connects it as in step 3.
- Name, login and a mail address the service has confirmed are taken over once, when the person is created. After that
  Docs manages them.
- **Groups:** a Docs group marked "take members from the sign-in service" follows the group of the same name there, and
  members of `DOCS_AUTH_ADMIN_GROUP` (`docs-admins`) become administrators. Both are checked at every sign-in; leaving the
  group ends the right at the next one. An administrator made in Docs stays one. Microsoft Entra ID sends ids instead of
  names; name the groups in Docs accordingly.
- A session lasts `DOCS_OIDC_SESSION_HOURS` (12), then the button is pressed again. Switching a person off in Docs ends
  their sessions at once; switched off only at the service, they stay signed in until the session ends.
- "Sign out" ends the session in Docs, not the one at the service.
- The login card stays: it is the way in when the service is down, and Docs still needs an administrator with a password.
- The public site of the Caddy in this stack keeps asking for `DOCS_FORWARD_AUTH`; OpenID Connect does not replace it there.

If a sign-in fails, the person sees a short reason; the details are in the server log (`docs.oidc`).

## Security

- **Files from outside:** whole-file checks first (type against name, active PDF content, macros, archives with
  programs); the optional sandbox checks and reads each in its own container without internet, next to the virus
  scanner; if it does not answer, the file goes to **quarantine**. Without a sandbox Docs reads each file in a child
  process of its own with the same limits for memory, CPU and time (`DOCS_READ_LIMITS`, not on Windows); a file that
  reaches one is kept without text and with a note. Mails and Office files are read there too: XML without DTDs or
  entities (refused by the parser in any encoding), every part and every file with a size limit, pages rendered within a
  pixel budget, mail HTML only as plain text. A web page (an HTML file) is never opened by a browser engine in Docs:
  without the PDF renderer it goes to the quarantine; with it (profile `render`) Gotenberg makes a PDF in its own
  container in an internal network without internet, with JavaScript off and every address refused but the page itself
  (host names resolve to nothing), and that PDF is checked like a new file before Docs keeps it ([PDF
  renderer](#pdf-renderer)). A PDF's password goes to the sandbox in a request header only (base64 of
  its UTF-8 bytes, so umlauts work), is logged nowhere and stored only if the person ticks *Remember password* –
  then encrypted with the installation key and never shown again (see [Password-protected PDFs](#password-protected-pdfs));
  only people may enter one (`document.unlock`), and wrong ones slow down like failed sign-ins; the unlocked copy is
  checked like a new file. Administrators see quarantined files in Settings ›
  Quarantine and release or discard them; an AI agent may only propose a release. A file of the ERP they see only as
  "File of the ERP" and may discard but never release (see [App link](#app-link)).
- **Mail:** the allowed-senders list checks the From address only, without SPF/DKIM – anyone who knows your Docs
  address and an allowed sender can deliver documents to you (they land on the stack, unchecked). A secret personal
  mail-in address, with markers honoured only there, helps; a catch-all mailbox over IMAP adds your provider's filters.
- **Several people:** shared tags, correspondents, document types and workflows are changed by administrators only;
  the log, counts and proposals show each person only what they can read. A share from the phone waits on the device
  until its owner (the person last signed in there) is signed in again; the server's `/share` and the API docs
  (`/docs`) need a signed-in person.
- **WebDAV intake:** write-only, HTTP Basic with a personal app password per person (no sign-in cookie, no access to
  anything else), the same checks as every upload, limits per address and for wrong passwords; see [WebDAV
  intake](#webdav-intake). On the public site it needs Authelia's bypass rule for `/dav`.
- **Outgoing requests** to addresses people type in (webhooks, ntfy, IMAP, WebDAV, import APIs) refuse internal
  addresses unless an administrator lists them (Settings › Sources or `DOCS_ALLOW_INTERNAL_HOSTS`).
- **Agents** act with the asking person's rights; deleting, releasing from quarantine, changing rights and anything
  that affects other people are proposals a person confirms. The agent with a subscription runs in its own container
  under its own uid, with only Docs' MCP tools ([AI](#ai)).
- **Containers:** docs, sandbox, intake and mx run read-only as uid 10001 without capabilities, with a size-limited
  `/tmp`, `mem_limit` and `pids_limit` ([Configuration](#configuration)). Caddy, Authelia, Gotenberg and the llama.cpp
  services run read-only without capabilities (Gotenberg as its own user, with `/tmp` and its home in memory, limits
  for memory and processes, only in the network `render`, no port); the AI reader and the virus scanner sit only in the internal sandbox network
  (the model and the signatures are fetched by separate helpers, `ocr-fetch` and `clamav-update`). NPM needs root and
  keeps Docker's default capabilities.
- **OpenTodo** (profile `opentodo`): the official image unchanged, read-only root, no capabilities, `/tmp` in memory,
  limits for memory and processes (as OpenTodo's own Kubernetes chart runs it). It runs as uid 10001 like Docs,
  because OpenTodo keeps attachments and its push key readable for its own user only and Docs reads its volume
  (read-only) for the backup; `opentodo-init` hands the volume to that user. Its public site has **no sign-in service
  in front**: OpenTodo has its own accounts (password, passkeys, second factor, single sign-on), and its mobile apps,
  calendar apps and API clients talk to its API directly, which a login page would break. The first account is
  protected by the one-time setup code from its log (`DOCS_TODO_SETUP_CODE=required`); sign-up stays closed
  (invitations). **Webhooks into private networks** are allowed on its first start (`DOCS_TODO_WEBHOOKS_PRIVATE=true`)
  so its webhook reaches Docs at `http://docs:8080`; OpenTodo cannot limit that to one address – it then lets every
  account send webhooks, calendar subscriptions and issue connections to any private address it reaches (Docs,
  Caddy, NPM, Authelia in the network `proxy`, and the home network). Keep it only with people you trust, or set
  `DOCS_TODO_WEBHOOKS_PRIVATE=false` before the first start (or switch it off in OpenTodo's Settings): Docs then
  fetches the states when a document opens. Docs itself is among those targets: with `DOCS_AUTH=none` it answers
  without sign-in, so give OpenTodo accounts only to yourself there, or use `DOCS_AUTH=local`. It trusts forwarded
  client addresses only from Caddy and NPM.
- **Secrets:** `.env` holds them once filled in (its header lists which); keep it out of Git and `chmod 600`;
  `opentodo.env` (more OpenTodo settings) likewise.

### Tested against PDF collections

On 2026-12-15 Docs took in **4,152 difficult and malicious PDFs** through its real intake (check, reading, text
recognition, previews, pages, codes and payment QR, putting pages together, prints), without a sandbox container,
readers in child processes with the default limits, no network:

| Collection (fixed version) | Files |
|---|---:|
| [pentest-pdf-collection](https://github.com/klausnitzer/pentest-pdf-collection) (attack PDFs) | 7 |
| CVE-2024-4367 proof of concept (PDF.js) | 2 |
| Cabinet of Horrors (openpreserve format-corpus) | 24 |
| PDF 2.0 examples (PDF Association) | 7 |
| BFO PDF/A test suite | 35 |
| "Worst PDFs" (NICAR 2025) | 8 |
| pdf.js regression files | 1,130 |
| veraPDF corpus | 2,906 |
| sample-files.com | 33 |

The Git collections are those named in [pdf-association/pdf-corpora](https://github.com/pdf-association/pdf-corpora)
of a manageable size; the large web corpora (SafeDocs, GovDocs, Common Crawl) were not part of it.

**Result:** no request to the network, no program started but Tesseract, every original bit for bit, no crash of the
Docs process (a JPEG 2000 crash in PDFium stayed in its child process). Active content (JavaScript, Launch, XFA,
SubmitForm, ImportData, RichMedia) went to the quarantine. Fixed after the run, each with a test:

- Two tiny files (under 1 KB, tiling patterns with tiny steps) kept the renderer at its CPU limit in every page
  step: once a file reached a reader limit, its pages are not rendered again for a day.
- Embedded files without the optional `/Type /EmbeddedFile` (portfolios with PDFs full of JavaScript, PDF/A-3
  attachments, file attachment annotations; 48 files) counted as clean; they go to the quarantine now, an e-invoice
  XML stays clean. 3D models with a script (`/OnInstantiate`) too; 3D without a script stays clean.
- Three damaged PDFs pypdf gives up on had no text: the text comes from PDFium then.
- Values of filled-in form fields were not in the text; they are now ("Label: value", searchable).

Not covered: the virus scanner, the run with the sandbox container (same code as the child processes), the large web
corpora. The files are not in this repository (mixed or unclear licences); `scripts/pdf_corpus.py` fetches them in
fixed versions and repeats the run outside the normal tests (details: `docs/plans/pdf-korpus-test.md`):

```sh
backend/.venv/bin/python scripts/pdf_corpus.py fetch
backend/.venv/bin/python scripts/pdf_corpus.py run --extra ~/Downloads/sample-files.com
```

### PDF renderer

Owner's decision 2026-12-14 („Gotenberg"): HTML is turned into a PDF in a container of its own; the original stays
bit for bit. Profile `render` starts **Gotenberg** (`gotenberg/gotenberg:8`, MIT) and `DOCS_RENDER_URL=http://gotenberg:3000`
switches it on (`team-full.env` has both).

- **Web pages** (`.html`, `.htm`, `.xhtml`, or a file that starts like one: `<!doctype html>`, `<html>`) from every way
  in – upload, scan, mail attachment, mailbox, folder, intake port, desktop app, fetched receipt, a release from the
  quarantine, a new version – are sent to Gotenberg's Chromium (`POST /forms/chromium/convert/html`, the page as
  `index.html`, A4, margins 1 cm, backgrounds printed). The PDF that comes back is checked like a new file (sandbox,
  virus scan); then the page is stored as the document's original (`text/html`, bit for bit, only ever offered as a
  download) and the PDF next to it as a derived, machine-made file (`derived: rendered`, `from_kind: html`): pages,
  preview, text, suggestions, payment and receipt codes come from the PDF. The document page says *Made from HTML*
  with a link to the original.
- **Mail bodies stay text**: a mail kept as a document is shown as plain text as before; only HTML files attached to
  a mail are rendered.
- **Office files** (doc, docx, xls, xlsx, ppt, pptx, odt, ods, odp, rtf) that pass the check get a PDF from
  Gotenberg's LibreOffice (`POST /forms/libreoffice/convert`) for their pages and preview (*Made from Word* …); the
  file stays the original and the download. Their text is still read by Docs itself (`officetext.py`); only the old
  binary formats and RTF, which Docs cannot read, take their text from the PDF. Old Office formats still wait in the
  quarantine for macros; released, they get their PDF too.
- **When it fails** (not set up, not reachable, an error, `DOCS_RENDER_TIMEOUT_S` (60 s) or `DOCS_RENDER_MAX_MB`
  (50 MB) exceeded, a redirect, no PDF, or a PDF the check does not pass): a web page goes to the quarantine as
  before, an Office file is stored without the PDF. Every failure is logged. The status lines (*Status* in the side
  bar, `system.info` → `render`) say whether the renderer answers.
- **Kept for good**: the PDF is listed under *Files* (*machine-made PDF*), is in every backup set next to its original
  (`…_rendered.pdf`, `derived.how: rendered`) and comes back with a restore – no renderer needed afterwards; the
  integrity run checks it like an original. A new version replaces it with the new version's PDF.
- **Gotenberg's settings** (compose.yaml): JavaScript off, `--chromium-allow-list=^file:///tmp/.*` and a deny list for
  everything else, host names resolve to nothing, downloads (`downloadFrom`), webhooks and metrics off, the API timeout
  `DOCS_RENDER_API_TIMEOUT` (60s), read-only root with `/tmp` and its home in memory, `DOCS_RENDER_MEM_LIMIT` (2g),
  `DOCS_RENDER_PIDS_LIMIT` (1024), healthcheck on `/health`, only in the internal network `render`, no published port.
- **The protocol** is that documented subset of Gotenberg 8 (two routes, `files` in a multipart form, a PDF back,
  `GET /health`), so another renderer – the desktop app's web view – can answer it the same way
  (`backend/app/render.py`). `DOCS_RENDER_URL` may carry credentials (`http://user:secret@127.0.0.1:port`): they go
  as basic auth, never into a log line or the status; a 404 from the Office route means a renderer without Office (no
  PDF for Office files, no warning).

### Password-protected PDFs

Payslips, bank and phone statements often come as PDFs that open only with a password. Docs stores such a file as it
came (bit for bit, never re-encoded) and marks it (`fields._locked`); until it is opened it has no text and no pages.

- **Open (keep the copy):** a person enters the password on the document page (`document.unlock`, people only). Docs
  makes a copy without the protection, checks it like a file from outside and reads text, pages and payment codes from
  it. The copy is a derived file marked as made by Docs (`derived: {how: "unlocked"}`); the original stays the source
  of truth. The copy is kept for good: it is in every backup set (next to the original, `…_unlocked.pdf`), comes back
  with a restore, and the integrity run compares it with its checksum like an original – after a restore no password
  is needed.
- **Remember the password** (optional, off by default): tick *Remember password* when opening and choose *only this
  document* (a new version opens by itself) or *known password of this space* (tried on new locked PDFs there, e.g.
  the statements of a bank that always uses the same password; once remembered it is also tried on the space's PDFs
  stored still locked – that one password, once each, the first 20 at once and the rest by a job every minute; the
  message and the list of remembered passwords say how many it opened). The password is stored only encrypted with the
  installation key (`DOCS_SECRET_KEY` or `secret.key`, Fernet as for mailbox passwords) and is write-only: no answer,
  history entry, log line or address contains it; the app shows only its name and *Forget*.
- **Automatic opening:** a new locked PDF (upload, scan, mail, folder, intake) and a new version are tried with the
  document's own remembered password and the space's known passwords – only those, at most 10 (most recently used
  first), in the sandbox when one is set up; nothing is guessed. A password that does not fit, or that this
  installation's key cannot decrypt, is skipped silently and logged by its id only. A space keeps at most 20 known
  passwords.
- **Manage:** Settings › Spaces › *Remembered PDF passwords* (administrators and who may write in the space): name,
  created, last used, documents opened, *Forget* – never the value (`pdf_password.list`, `pdf_password.forget`,
  people only). Documents already opened keep their copy when a password is forgotten.
- **Agents** never see or set a password (all of this is people only), but documents they upload are opened with the
  known passwords like any other. **ERP documents** are never unlocked or tried in Docs (409 `app_owned`).
- **Backups** carry the remembered passwords encrypted (`data/pdf_password.json`), useless without the key. To use them
  after a restore on another machine, that installation needs the same `DOCS_SECRET_KEY` / `secret.key`; without it
  they are listed as not usable and can be forgotten – the documents opened before need none, their unlocked copies
  are in the set.

## App link

With MiniERP, Vereinsheim or another app of the suite Docs is the file service: **first the file into Docs, then the
reference in the app**. The app owns its records; Docs stores no rights on them and asks the app whether a person may
read one (no answer = no). Designed for the ERP by the MiniERP session and approved on 2026-12-13, generalised to every
app on 2026-12-20 ([decisions](docs/decisions.md)). Every app connects the same way; this section uses the ERP (app
name `erp`) as the example. Users and groups are not shared through Docs: one sign-in service for the suite (Authentik
over OIDC, in front of Docs as proxy sign-in) gives people the same account in every app, and each app keeps its own
rights – Docs keeps asking.

**Each app's link.** Where Docs asks an app is the app's link: its address and Docs' can-read token for it (the app
makes that token and gives it to Docs). One link per app, from one of three places:

- **the app itself** (owner's decision of 2026-12-20, „App meldet sich selbst an“): with its service token it sends
  `POST /api/v1/apps/links` (`app_link_set`) `{"url": "http://minierp:8000", "token": "<can-read token>"}` – only its
  own app (403 `app_scope` for another). The administrators are told (their reminder channels), as they are of every
  new service token (`app_token_create`).
- **the environment**: `DOCS_APP_<NAME>_URL` and `DOCS_APP_<NAME>_CAN_READ_TOKEN`, `<NAME>` the app name in capitals
  with `-` as `_` (`DOCS_APP_ERP_URL`, `DOCS_APP_VEREINSHEIM_URL`). An app whose `_URL` variable is set is configured
  there only (409 `env_link` for the app and the page): whoever runs the server pins where Docs asks. Ignored and
  logged at start (and listed under Administration › Apps): a bad or reserved app name (`DOCS_APP_DOCS_URL`), a token
  variable without its URL variable, a token that is not at least 20 printable characters without spaces. An address
  that cannot be used (`http(s)://host[:port]`, printable ASCII, no user, password, query or fragment, also no empty
  `?` or `#`) pins the app with no address: nobody is asked.
- **Administration › Apps**, only with `DOCS_APP_LINKS_ADMIN=1` (off by default: otherwise a Docs administrator could
  point an app's link at a server of their own that says yes and read that app's documents; 403 `links_by_app`).

A link set by the app or on the page is one setting per app (`app_link:<app>`, so two apps saved at once never
overwrite each other); the token is stored encrypted with the installation key (in backup sets only encrypted) and
never shown again. Keeping the stored token needs the same address: a new address needs the token again (400
`token_needed`), so a stored token never goes elsewhere. Every change is in the history (never the token). Answers
are cached per link (a fingerprint of address and token is in the key), so a changed address or token asks anew at
once, in every process. Administrators may always remove a stored link (`app_link_remove`), also one the environment
overrides (shown as not used). **Test** (`app_link_test`) asks the app about a made-up record for the administrator
and says `ok`, `unauthorized` (401/403), `status`, `shape` (not `{allow: …}`) or `unreachable`. A card warns when an
address is plain `http://` to a host outside the own network. Docs calls apps without the proxy of its environment
(the bearer token and logins go straight to the app). After a restore on another installation (another key) a stored
token is unreadable: Docs asks nobody until it is set again.

**The ERP is special in one way:** with a link for the app `erp` (from any place) Docs is the ERP's file service – mail
comes through the ERP, Docs fetches no mailboxes of its own; the page asks first and names the number of mailboxes,
and asks again before removing the link (the mailboxes are fetched again). Links of other apps leave Docs' mail alone.

**Service token.** The ERP talks to Docs with a service token of its own, sent as `Authorization: Bearer <token>` on
REST and `/mcp`: from `DOCS_APP_TOKENS=erp:<token>` (several comma-separated, each at least 20 characters, compared
in constant time; the names `docs` and `system` are reserved – such an entry is ignored and logged at start) or created
by an administrator under Administration › Apps (shown once, only its SHA-256 is stored, revocable at once). The app name
belongs to the token, never to a header. It acts as the app (`app:erp` in the history), not as a person:

- it runs only `document_upload`, `document_add_version`, `document_get`, `document_list`, `document_bind`,
  `document_delete`, `document_restore`, `document_update`, `document_tag`, `document_page_image`, `document_reread`,
  `quarantine_list`, `quarantine_release`, `quarantine_discard`, `file_inspect`, `app_link_set` (its own link) and `app_readers_set` (its own documents) – every other command answers 403
  (`people_only` for people-only ones, else `app_scope`), as do the routes that are not commands except the file
  routes (`/files/{id}`, original, thumbnail, page) and the uploads (`/documents/upload`, `/documents/{id}/versions`);
- it reaches only documents with its own `owner_app`, which live in a space of their own (kind `app`, one per app)
  that no person has rights on, administrators included: it cannot be shared with a person or a group (400
  `app_space`; the one exception is *Groups that read an app's documents*, below), and memberships or group rights an
  older version let in grant nothing and are removed at start (logged); it reads them without asking;
- only it may set `owner_app` other than `docs` (a person or agent: 403 `owner_app`);
- `X-Docs-Actor: erp/kkrause` is accepted only with the token and only labels the history (`app:erp/kkrause`). With
  the installation's `DOCS_SERVICE_TOKEN` it is cleaned and prefixed the same way (`service/kkrause`, without the
  header `service`): the history never shows a person's login for something they did not do themselves.

**Commands for the app** (REST path → MCP tool; errors are `{"detail", "code", …}`):

| Command | In | Out | Errors |
|---|---|---|---|
| `POST /api/v1/documents/upload-base64` → `document_upload` (or multipart `/documents/upload` with the form fields `owner_app`, `external_ref` as JSON, one file) | `filename`, `content_base64`, `content_type`, `title`, `owner_app: "erp"`, `external_ref: {app, kind, id}` | the document (`owner_app`, `external_ref`, `bound_at`, files with `sha256`) and `check: {status: "clean", reasons}` | 202 `quarantined` with `quarantine_id` and `check`; 422 `rejected` with `reasons` and `check`, nothing stored; 409 `duplicate` with `document_id` (same file for the same reference); 403 `owner_app` |
| `POST /api/v1/documents/{id}/versions-base64` → `document_add_version` (or multipart `/documents/{id}/versions`, field `file`) | `filename`, `content_base64`, `content_type` | `document_id`, `file_id`, `version`, `sha256`, `size_bytes`, `check`, `document` – text, suggestions and preview follow the new version as for an upload (a mail's headers, the mark of a PDF with a password; the unlocked copy of an older version goes); older versions stay as they are | as upload; 409 `duplicate` when the file is a version of this document or of another one with the same reference |
| `GET /api/v1/documents` → `document_list` | the usual filters plus `owner_app`, `external_ref_kind`, `external_ref_id`; with `q` each hit has a `snippet` (PostgreSQL `ts_headline`, SQLite FTS5 `snippet()`) | `{total, items}` | 403 `app_scope` for another app's documents |
| `POST /api/v1/documents/{id}/bind` → `document_bind` | – | the document with `bound_at` (a document the clean-up had trashed comes back) | 403 `app_only` for anyone but the owning app; 409 `in_trash` for a document the app deleted itself (`document_restore` first) |
| `POST /api/v1/quarantine/{id}/release` / `discard` | `reason` (required for the token, kept in the history) | `{document_id, readable}` / 204 | 400 `reason_required`; 404 for files of other apps or persons; 409 `app_owned` when a person or an agent's proposal releases an app's file |
| `POST /api/v1/files/inspect` → `file_inspect` | `filename`, `content_base64`, `content_type`, `ops: [check, text, read, einvoice]`, `amounts: gross\|net\|both` (for `read`) | `check: {status: clean\|suspicious\|rejected, reasons, kind}`, per op `text {text, source, pages, notes}` (a mail also `fields` with its headers, a PDF with a password `locked: true`), `read {suggestions}`, `einvoice {result, warnings, warning_codes}` or `{error: {code, detail}}`, `skipped` | with `einvoice` as the only op: 422 `no_einvoice`, `unsupported_format`, `unreadable_xml`; 400 `bad_op`, `bad_amounts` |

**Gross or net:** the app says with `amounts` which total it wants. `gross` or `net`: `suggestions.amount` is that one, and
missing when the file does not tell. `both`: `amount_gross` and `amount_net` instead of `amount`, each only when known,
and the app chooses (a net amount can come alone, and both are equal without tax; `check: "check"` on the net amount: the tax
that would prove it was not found in the file). Left out, `amount` is the total as read, with `check: "check"` when its label calls it net or a
subtotal. Docs never works an amount out from a tax rate.

`file_inspect` stores nothing (no document, no quarantine entry, no file left behind; the history notes only the ops,
the size and the verdict); the suggestions of `read` use what was learned in the caller's own space only (the app's
space for its token, a person's personal space), never words of documents the caller may not read. It runs in the sandbox when one is set up and fails closed: when the sandbox does not answer
the check is `suspicious` with the reason and the other ops are skipped. The e-invoice op reads UBL (Invoice,
CreditNote) and CII, also attached to a PDF (ZUGFeRD, Factur-X), with the suite's shared reader
[werkbank-einvoice](https://github.com/qwertz098/werkbank-einvoice) (Apache-2.0, also used by MiniERP; owner's
decision of 2026-12-13): no DTD, no entities, no network, size limits. Its output has the shape of MiniERP's reader
(floats, ISO dates, IBANs without spaces in upper case; `source` is always `xml`, also for an invoice in a PDF) plus a
machine code per warning (`bad_amount`, `lines_mismatch`, `sum_mismatch`, `no_number`, `no_issue_date`, `no_seller`,
`no_currency`, `no_gross`); the warning texts follow `Accept-Language` (seven languages). An amount that is no
`xs:decimal` (`nan`, `inf`, `1e400`, `1_00`, `1,190.00`) is left out and named in `bad_amounts` (`{field, raw}`),
the warning is `bad_amount` and the confidence 0.5. `backend/app/einvoice.py` is the adapter that keeps Docs' API
around the library. Mail-in with a link for the ERP: Docs has no own mailboxes then; the ERP's inbox can check attachments with
`file_inspect` before it stores them.

**Can-read: Docs asks the app.** When a person – in the app, over REST or MCP, or an agent for them – reads a document
of an app (get, list and search hits, files, pages, previews, ZIP export, batch, `ask` sources), Docs asks the app that
owns it, at that app's link, about that app's refs only:

```
POST {DOCS_APP_ERP_URL}/api/v1/docs/can-read
Authorization: Bearer <DOCS_APP_ERP_CAN_READ_TOKEN>
{"user": "anna", "refs": [{"app": "erp", "kind": "purchase_doc", "id": "<id>"}, …],
 "external_ref": {"app": "erp", "kind": "purchase_doc", "id": "<id>"}}     ← only when exactly one ref is asked

200 {"allow": {"purchase_doc:<id>": true, …}}    ← key "kind:id"; a missing key or anything but true = no
200 {"allow": true}                               ← also accepted when exactly one ref was asked
```

Up to 200 refs per request; a list asks for its candidates in one go (at most 2000 per list, the newest – narrow it
with `external_ref_kind`/`external_ref_id` or `q`). A search (`q`) ranks up to 2000 hits and asks the ERP about them
page by page (500 each) until 500 are allowed, so a person with few allowed documents still finds them. Timeout 3 s;
no answer, another status or another shape: deny. After a failure the ERP is not asked for 5 s (the rest of that
question is denied without asking), and one question takes at most 5 s altogether (what is not answered by then is
denied). Answers are kept per (user, ref) for at most 60 s (`DOCS_APP_CACHE_SECONDS`). All of this per app: an app that
is down denies only its own documents. Without an app's address or token nobody is asked and no person reads that
app's documents – administrators and the sole user of an installation without sign-in included (fail closed; Docs logs
it at start, Administration › Apps shows it).
**Without sign-in** (`DOCS_AUTH=none`) every request is the first administrator, so Docs never asks the ERP for a
person – the rights of an ERP account must not go to whoever reaches the address: ERP documents are closed for
persons, only the ERP's token reads them (one line in the start log, Administration › Apps shows it; owner's decision of
2026-12-14). A document without `external_ref` cannot be asked about and is denied. **A document in the trash** (the
ERP deleted it, or the clean-up trashed it unbound) is gone for persons without asking the ERP: 404 on every read path
(get, files, pages, lists, search, the trash view, `ask`, export, batches, mail groups, hints); only the ERP's token
reads it and brings it back (`document_restore`). Denied documents are not found (404): lists do not show their
titles, snippets or count. Tags, correspondents and types the ERP sets are shared master data like all others: every
person sees their names (`tag.list`), also when they hang only on ERP documents (the counts count only what the
person may read) – confidential terms do not belong in the ERP's tags.

**Groups that read an app's documents** (owner's decision of 2026-12-22: „Bestimmte rechte in Docs sollten dort
natürlich auch den Zugriff ermöglichen, zumindest lesend“). An app may let Docs give read access itself: with its
service token it sends `POST /api/v1/apps/readers` (`app_readers_set`) `{"allow": true}`. Then an administrator can
give a **group** read access to that app's space (Administration › People › Groups, `space_group`; the spaces are
listed as `apps` in `group_list`). Its members read all of the app's documents – get, lists, search, files, `ask` –
without the app being asked, also while it is down or has no link; `GET /me` names these apps (`app_documents`), the
menu shows an entry for each. Off by default, and nobody has it by default: no person's login, no administrator role
opens anything. Only administrators give it (403 `app_space_read`), only to groups, only for reading; the trash stays
closed, and without sign-in (`DOCS_AUTH=none`) nobody reads. Taking it away, leaving the group or the app's
`{"allow": false}` counts at once; the latter removes the rights given, so allowing again starts with nobody. An administrator cannot switch it on for an app (403 `app_only`): the ERP does not
use it, so its own answer alone decides. An app that uses it need not register a link: then only these groups read
its documents in Docs, everybody else in the app (Vereinsheim does it this way).

**Read only for people.** An ERP document is changed and deleted only by the ERP: persons and agents get 409
`app_owned`, batches skip it (`app_owned`), workflows never touch it. That includes `document.unlock`: the unlocked
copy of a PDF with a password would be a new file on the document, so the ERP sends a version without the password
instead (`document_add_version`). ERP documents are not in the default lists (the
stack, views, tasks); `document_list` with `owner_app: "erp"` lists those the person may read.

**Quarantine.** A file of the ERP that the check holds back is the ERP's to decide: its token lists it with name and
reference and releases or discards it with a reason. Persons – administrators included – see it in Administration ›
Quarantine only as "File of the ERP" (`app_file: true`; no file name, `external_ref`, target document or ERP user, and
the history does not name it either). They may discard it (that protects) but never release it (409 `app_owned`, also
as an agent's proposal): a release would write into the ERP's record. The integrity report names a damaged file of an
ERP document only as `ERP document <id> (<reference kind>)`, never by its title; so do the findings of a backup set
(verify, a new set's problems), whose paths would hold the title. With sign-in off, Administration › Apps shows the ERP's
address and the note that Docs never asks it, not "asks the ERP at …".

**Binding and clean-up.** After its own commit the ERP calls `document_bind`. Documents not bound within
`DOCS_APP_BIND_HOURS` (24, one grace period for every app) go to the trash (background job every minute; the trash empties after 30 days as usual).
The clean-up trashes only what is still unbound at that moment, so a bind at the same time wins; a late bind brings
back only what the clean-up trashed, never a document the ERP deleted itself. One space per app and one number per
version are held by unique indexes (made at start, after mending what an older version let in); the same file sent
twice at once for the same reference is stored once (409 `duplicate`). Once an ERP document is purged, its history
shows only that something happened (`{"owner_app": "erp", "hidden": true}`), not its title, file names or checksums.
Retention of ERP documents is only extended, as always. Backups carry `owner_app`, `external_ref` and `bound_at`.

## OpenTodo

Tasks and notes from documents in a person's own [OpenTodo](https://open-todo.app/) (self-hosted task manager),
decided on 2026-12-14 ([decisions](docs/decisions.md)). Docs talks to it only over its HTTP API (OpenTodo is AGPL-3.0
and stays a process of its own; no code of it is in Docs). No content is synchronised: the task belongs to OpenTodo,
the document to Docs; Docs keeps a reference with title, due date and state.

- **Connection per person** (Settings › OpenTodo, `todo_connect`, people only): the OpenTodo address and the person's
  own API token (Settings → Integrations → API tokens in OpenTodo, scope `full`). Docs checks it (`GET /api/v1/me`,
  the server version from `/api/v1/health`) before it stores it; the token is stored encrypted with the installation's
  key (like mailbox passwords), never shown, logged or sent anywhere but to that address, and needed again when the
  address changes. A default project, and "done in OpenTodo: status tag todo → done". Works without sign-in too.
- **Address rules**: private networks (10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7) are allowed, because the
  person typed the address and OpenTodo usually runs in the home network; this computer only without sign-in or when
  an administrator allowed the host (Settings › Sources › Addresses in the home network, `DOCS_ALLOW_INTERNAL_HOSTS`);
  link-local, multicast and reserved addresses never. Plain `http://` only to addresses that are not on the internet.
  Docs connects only to the address it checked (no second lookup), follows no redirect and ignores proxy settings.
- **From a document** (`todo_draft`, `todo_create`): a task or a note, prefilled: for an invoice with amount and due
  date the title is "Pay: <partner> <amount>", else the document's title; the due date is the document's; the text
  names partner, amount, date, due date, ASN and the link to the document. The task gets that link as an attachment of
  kind link (with attachments switched off in OpenTodo: a line appended to its note) and as its origin. Several
  documents at once (`todo_create_many`, the batch bar): one task per document, or one task linked to all.
- **Link an existing one** (`todo_search`, `todo_link`): search by words (Docs filters OpenTodo's list; OpenTodo has no
  text search), or paste a link (`…/?task=<id>`, `…/?note=<id>`) or an id. On an **end-to-end encrypted** OpenTodo
  account titles come back as ciphertext: creating and the state work, search does not – paste a link instead.
  `todo_unlink` removes only the reference in Docs.
- **State** (`todo_list_for_document`): open, done or deleted, with title and due date. Back by **webhook**: when the
  connection is saved and Docs knows its own address (`DOCS_PUBLIC_URL`, or the address the person opens Docs at),
  Docs creates the webhook in OpenTodo (`POST /api/v1/webhooks`) and keeps its secret encrypted; OpenTodo refuses
  targets in private networks unless its owner allows them (*Allow private network targets*), then the setting shows
  the address to enter by hand and takes the secret. The receiver `POST /api/v1/opentodo/hook/<connection>` checks
  OpenTodo's signature (HMAC-SHA256 over `<timestamp>.<body>`, `X-OpenTodo-Signature: v1=…`), refuses timestamps
  older than five minutes, takes each delivery once and is rate-limited (120 a minute per connection and address).
  Without webhooks the states are fetched when a document page opens (each link at most once a minute).
- **Rights**: a person's connection and links are their own; another person (an administrator too) neither sees nor
  uses them. A task can be made from any document the person may read. Agents (MCP) act with the person's rights and
  may create, link and unlink; connecting and disconnecting are for people only. A service token reaches none of it.
- **Workflows** get the action `todo` (kind, title, due in N days): with the acting person's connection, else the
  workflow author's; skipped with a note in the history when neither is connected, or when an open task of that kind
  is linked already. *Remind* on a document offers "as a task in OpenTodo" (due on the reminder's day).
- **Behind Authelia** add the webhook path to the bypass rules (already in `authelia/configuration.yml`):
  `^/api/v1/opentodo/hook/[A-Za-z0-9-]+$` – the signature is the key, not a sign-in.
- **Backup**: `todo_connection` (token and webhook secret encrypted with the installation's key: after a restore into
  another installation they have to be entered again) and `todo_link` are in the set.

### In the Compose file

Decided on 2026-12-14: OpenTodo can run next to Docs as the Compose profile `opentodo` – the official image
`ghcr.io/opentodoapp/opentodo:stable` (follows OpenTodo's newest stable release, like `caddy:2`), unchanged, as a
container of its own with the volume `opentodo-data`. `examples/team-full.env` has it.

```sh
# .env
COMPOSE_PROFILES=…,opentodo,caddy
DOCS_OPENTODO_URL=http://opentodo:8080            # Docs → OpenTodo, internal network todo
DOCS_OPENTODO_PUBLIC_URL=https://todo.example.com # what people open; also OpenTodo's OPENTODO_BASE_URL
DOCS_TODO_SITE=on                                 # Caddy: https://DOCS_TODO_HOST, Let's Encrypt
DOCS_TODO_HOST=todo.example.com
```

- **Reached at** its own origin (OpenTodo cannot live below a path): a subdomain through Caddy (`DOCS_TODO_SITE=on`,
  `DOCS_TODO_HOST`; DNS and ports 80/443 as for the intake site) or through NPM (proxy host `todo.example.com` →
  `opentodo`, port 8080, websockets on, Let's Encrypt, no Authelia; [`npm/todo-advanced.conf`](npm/todo-advanced.conf)
  in the tab "Advanced"), or only at home on its own port: `DOCS_TODO_BIND=<LAN address>`, `DOCS_TODO_PORT` (8092,
  plain http, passkeys then unavailable), `DOCS_OPENTODO_PUBLIC_URL=http://<LAN address>:8092`. By default the port is
  published on 127.0.0.1 only. `DOCS_OPENTODO_PUBLIC_URL` must be exactly the address people open: OpenTodo accepts
  browser requests only for its host and builds its links from it.
- **First start:** the first person who opens it creates the owner account, with the one-time setup code from
  `docker compose logs opentodo` (`DOCS_TODO_SETUP_CODE=required`, the default; `off` only where nobody else can reach
  it first). More people join by invitation (Settings → People in OpenTodo). Then each person makes an API token in
  OpenTodo (Settings → Integrations → API tokens, access *full*) and enters it in Docs under Settings › OpenTodo – the
  address is fixed there (`DOCS_OPENTODO_URL`); Docs calls the API at the internal address, links to tasks and notes
  use `DOCS_OPENTODO_PUBLIC_URL`. A connection to another OpenTodo made before keeps working until the person saves
  the form; moving to this one needs the token again (a token is never sent to another server).
- **Webhook:** Docs creates it in OpenTodo with the target `DOCS_OPENTODO_HOOK_URL` (compose.yaml: `http://docs:8080`,
  network `todo`), so done and deleted show at once; this needs *Allow private network targets* in OpenTodo, preset by
  `DOCS_TODO_WEBHOOKS_PRIVATE=true` on its first start (risk: see [Security](#security)). Without it the states are
  fetched when a document opens.
- **More OpenTodo settings** – outgoing mail, single sign-on, push, MCP (off by default), attachment limits, its own
  scheduled backups: `OPENTODO_*` lines in `opentodo.env` next to `compose.yaml` (optional, kept out of Git; the
  [configuration reference](https://open-todo.app/docs/self-hosting/configuration/)). Docs' `.env` is not passed to it.
- **Backup:** every Docs backup set takes OpenTodo's data along (`DOCS_BACKUP_OPENTODO`, see
  [Backup](#backup-integrity-restore)), in OpenTodo's own backup format, restored by OpenTodo itself.
- **Licence:** OpenTodo is AGPL-3.0. It runs only as its own container from its publisher's unchanged image; Docs
  talks to it over HTTP, ships none of its code and changes nothing in it (its source: github.com/OpenTodoApp/OpenTodo).
- **Update and rollback:** `docker compose pull opentodo && docker compose up -d opentodo`; OpenTodo migrates its
  database at the start. Back to an older version: its archive from a backup set made before (below).

## Backup, integrity, restore

A backup is a **readable folder** – `index.html` with search and tags, `index.csv`, `docs.json` (all metadata),
the originals under `files/<space>/<year>/`, `data/<table>.json`, a database copy (SQLite), `checksums.sha256` and
`SPEC.md` for whoever takes the data over. It opens without Docs.

| | |
|---|---|
| ![Backup settings](docs/screenshots/settings-backup.png) | ![The offline index of a backup set](docs/screenshots/backup-index.png) |

![The export folder in Administration › Backup](docs/screenshots/export-folder.png)

- **Scheduled:** daily, weekly or monthly; full every time, or differential with a weekly or monthly full backup;
  rolling (the newest N full backups stay); backups made by hand are never removed.
- **Targets:** the backup folder (its own Compose volume, `DOCS_BACKUP_PATH`), WebDAV (Nextcloud, NAS) or any rclone
  remote (OneDrive/SharePoint, S3, SFTP – use a `crypt` remote for other providers' clouds;
  `docker compose exec docs rclone config`).
- **Export folder** (Administration › Backup): a folder Docs keeps up to date by itself (`DOCS_EXPORT_DIR`, Compose
  `./export`) – the originals named by a pattern (`{space}/{year}/{date}_{title}`, also `{correspondent}`, `{type}`,
  `{asn}`, `{month}`, `{id}`), `index.html` to search offline, `index.csv`, `docs.json`, and optionally copies in
  `archive/`: as shown where pages are turned, or a **searchable PDF** of every document (pages copied unchanged,
  Tesseract's invisible text layer on pages without text – no OCRmyPDF). Incremental; removes only its own files.
  It is a living archive to read and search, not a backup (no trash, no versions, no restore).
- **Integrity:** before every backup (and on its own rhythm if wanted) every original (and the unlocked copy of a PDF
  with a password, the PDF of a web page or an Office file) is read again and compared with its checksum, plus the log's hash chain and the newest backups. On findings the backup still runs, but no older set
  is removed; administrators get a message (an ERP document only as `ERP document <id> (purchase_doc)`, not its
  title or path – the same in the findings of a backup set, Administration › Backups › Verify and a new set's problems).
- **Complete without a database copy:** `data/<table>.json` holds every table with user data (also objects and
  their costs, workflows, channels, settings and everything Docs learned; people with their password hashes), so the
  restore from the set brings everything back on PostgreSQL too. Stored secrets stay encrypted with the installation
  key (`DOCS_SECRET_KEY` or `secret.key` in the data volume) – keep that key apart from the backups; without it
  mailbox, source and AI passwords and remembered PDF passwords have to be entered again. Sessions, agent and device tokens, intake links,
  calendar feeds and secret mail-in addresses never come back as valid.
- **Restore:** in Administration › Backup "Restore" brings back every missing document of a set (same ids, nothing
  overwritten); what the installation made on its first start (built-in tags, document types, object kinds, views,
  workflow templates, the first administrator with a personal space) is matched by name, login or code instead of
  doubled, and rows that cannot be restored are listed in the result. Back to an older state completely: `docker compose run --rm docs python -m app.backup restore
  /backups/<set>` into an empty data volume (SQLite: database copy; PostgreSQL: rebuilt from the set). Moving from
  SQLite to PostgreSQL, or from the desktop app to a server, is a backup set and a restore.
- **OpenTodo** (profile `opentodo`): Docs mounts the volume `opentodo-data` read-only and puts
  `opentodo/opentodo-<time>-<generation>.tar` into every set – OpenTodo's own backup format (`manifest.json`, a
  consistent copy of `opentodo.db` taken with SQLite's online backup while OpenTodo runs, `push_vapid.pem`,
  attachments, profile pictures; never its `secrets/`). It is in the set's checksums, Verify also checks the archive's
  own manifest, and it goes to WebDAV and rclone targets with the set (a differential set holds the whole archive).
  `DOCS_BACKUP_OPENTODO`: empty = when the volume holds an OpenTodo database, `0` = never, `1` = always (missing: a
  problem of the set). Restore it with OpenTodo itself – it checks every entry first, keeps the current database as
  `opentodo.db.pre-restore-<time>` and gives the database a new log generation, so the devices hand back what they
  hold (Docs cannot do it: OpenTodo must be stopped):

  ```sh
  docker compose stop opentodo
  docker compose run --rm --no-deps -v "$PWD/backups/<set>/opentodo/<archive>.tar:/restore/archive:ro" \
    opentodo restore /restore/archive
  docker compose start opentodo
  ```

  `python -m app.backup restore` names this command when the set has such an archive; `opentodo/README.txt` in the
  set says the same. OpenTodo's own scheduled backups (Settings → Server → Backups in OpenTodo) can run as well.
- **Contracts and accounts removed (2026-12-12):** on the first start after this update the schema step 2 writes every
  row of the removed tables (contracts, their value history and reminders, accounts, bookings, payment links, transfer
  files) to `removed-contracts-accounts-<date>.json` in the data folder (format `docs-removed/1`, described in a set's
  `SPEC.md`) and drops the tables; no file when they were empty. Statement files stay documents. Every following
  backup set carries the file under `removed/`, so MiniERP or another program can take the data over; a restore puts
  it back into the data folder. Restoring a set made before the update does not import those tables: their rows go
  into such a file and the restore result says where. Keep the backup set made before the update, as before every
  update.
- **Updates (2026-12-13):** before the numbered schema steps of an update run on a database with data, Docs makes a
  backup set by itself (`<date>_before-update-<from>-to-<to>` in the backup folder, the normal readable set). A new,
  empty database needs none. If that backup fails (full disk, folder not writable), Docs does **not** start and says
  why; `DOCS_SKIP_PRE_MIGRATION_BACKUP=1` updates without it, only when you have a backup of your own. Settings ›
  Backup (and `system.info` for administrators) shows the last update and its set. Environment variables are never
  reinterpreted silently: a renamed variable's old name keeps working with a warning in the log, a retired one is
  named with what replaced it (up to 0.1.0 none was renamed; retired: `DOCS_REMIND_DAYS` – the days of the workflow
  "Erinnern vor Fälligkeit", `DOCS_REQUIRE_2FA` – the second factor of the sign-in service, `DOCS_PAIN_XSD_DIR` –
  transfers left with contracts and accounts, `DOCS_IMAGE_SUFFIX` – the Compose profile `agent`). After an update
  every person sees "What's new" once, short texts per version in the app's language (`system.whats_new`). The test
  suite updates a database of 0.1.0 with representative data to the current version on SQLite and PostgreSQL
  (`pytest -m upgrade`).

### File encryption

Docs can keep every file of its storage encrypted on the disk (AES-256-GCM): originals, previews, working versions,
unlocked copies, quarantine. **Administration › Backup › File encryption** switches it, for administrators only (command
`file_encryption.save`, people only). It is on for a new installation; an existing one keeps its files as they are until
somebody switches it on. Preview, search, text recognition, downloads, the API and connected apps notice nothing.

- **Changing over:** the files that are there are encrypted (or decrypted) in the background, up to 30 seconds a minute,
  in place. The new form is written beside the old one, flushed, read back and compared with the checksum before it takes
  its place, so a file is whole at every moment, also after a power cut. All files stay readable meanwhile. A damaged
  or missing file is left alone and reported.
- **The key** is `files.key` in the data volume, made by Docs, or `DOCS_FILES_KEY`. **Without it the files are lost: keep a
  copy somewhere else.** It is not the key for stored passwords (`DOCS_SECRET_KEY`). If it is missing, Docs says so, encrypts
  no new files (uploads are refused) and makes no second key; put it back and everything is there again.
- **Another key:** put the new one first, `DOCS_FILES_KEY=<new>,<old>` (or the new one alone while the old one is still in
  `files.key`). Docs moves every file to the first key in the background; when the page shows nothing left to do, remove the old one.
- **What it does not cover:** the database (texts, titles, notes, search index, embeddings), backup sets and the export
  folder (made to be read without Docs; for a cloud use an rclone `crypt` remote), files waiting or left in watched
  folders and WebDAV sources, and `/tmp` while a file is being read (in memory with Compose). Blocks and snapshots written before
  the change may still hold the readable files.
- **What it is good for:** a storage folder on a NAS or another disk (`DOCS_STORAGE_DIR`), copies and snapshots of it, a
  disk that is passed on – as long as the key is not beside it. With `files.key` in the same volume whoever has the whole volume
  has the key too: then set `DOCS_FILES_KEY`. Against a stolen or hacked server only disk encryption and closed doors help.
- **Backup and restore:** sets hold the readable files and never the key, so they work without it. A restore keeps the
  setting and encrypts with the key of the installation it runs on.
- **Going back to an older version** of Docs is not possible with an updated database (it refuses to start); restore the
  set made before the update.

**Reading the files without Docs:** [`tools/docs-decrypt.py`](tools/docs-decrypt.py) needs only Python and
`pip install cryptography`, the storage folder and the key; it changes nothing there. The format is described in its first lines.

```bash
python docs-decrypt.py --key-file files.key --out readable files/                             # every file, named by its number
python docs-decrypt.py --key-file files.key --out readable --database docs.sqlite3 files/     # the originals with date and title (SQLite)
DOCS_FILES_KEY=… python docs-decrypt.py --out readable files/                                 # the key from .env
```

## Import from Paperless-ngx and Papra

![Import](docs/screenshots/settings-import.png)

| Source | How |
|---|---|
| Paperless-ngx export (recommended) | `document_exporter` folder or zip, mounted via `PAPERLESS_IMPORT_DIR` → `/import/paperless` |
| Paperless-ngx API | address and API token (used for the run only) |
| Papra data folder | Papra's `app-data` (database and documents), mounted via `PAPRA_IMPORT_DIR` → `/import/papra` |
| Papra API | address and API key (`organizations:read`, `documents:read`, `tags:read`) |
| Docs backup set | a set under `/import` or in the backup folder |

Tags come with their colours, matching rules and nesting (Paperless-ngx 2.19 and later; a Docs set keeps its tag tree),
plus correspondents, types, text, ASN, notes and custom fields. Files
stay bit for bit; what is already there is skipped, so a second run only adds what is new.

## AI

Every job – suggestions, questions, replies to letters, text recognition, semantic search – can use its own service:
local models in the stack (`ai`, `ocr-ai`: llama.cpp with Qwen3.5 4B, Qwen3-Embedding, OvisOCR2), Ollama, Claude,
OpenAI, Mistral, Gemini, OpenRouter, your own OpenAI-compatible service, or a **coding agent with your subscription**
(Claude Code, Codex, OpenCode over ACP, signed in right in Administration › AI). Services outside your network only run after
you confirm that document contents go there; a reply to a letter asks again for each letter, and your own address
never goes to a model. Without AI, rules and learned matching still suggest tags, and replies come from templates.
Administration › AI wins over the environment (`DOCS_LLM_*`, `DOCS_ASK_*`, `DOCS_REPLY_*`, `DOCS_OCR_*`, `DOCS_EMBED_*`).

The agent runs in its own container (profile `agent`, image tag suffix `-agent`): no `/data`, no database, no `.env`
and no network to Docs, only its home volume with the agents' logins and the way to its provider. Docs asks a small
relay there, over a Unix socket that only the two containers share (uid 10001), to start one of the fixed commands
(run, install, sign in, sign out, status) – nothing else can be started that way. The agents themselves run under
their own uid 10002: they cannot enter the socket folder, and nothing they install runs as the relay (the image starts
as root only to switch; Compose gives it `SETUID`, `SETGID` and, for handing over an older home, `CHOWN`). With "the
agent may search and read Docs" on, the agent reaches Docs' MCP tools through a second socket that takes only its
short-lived token (as the asking person, as an agent: `propose` tools become proposals, other writes run directly,
people-only tools are refused). Without Compose (development, `start.bat`, the desktop app) the agent runs as a child
process of Docs with its home in the data folder; Docs logs that this is less isolated.

The agents get no shell, files, web or sub-agents of their own, only Docs' MCP tools: Claude Code per session; for
Codex and OpenCode Docs writes fixed settings into their home before every start (Codex `~/.codex/config.toml`:
shell, image, sub-agent and app tools off, web search disabled, started read-only; OpenCode
`~/.config/opencode/opencode.json`: every tool denied except `docs_*`), and it refuses every permission request that
is not for one of its own tools. In the agent container Codex also gets a root-owned, read-only
`/etc/codex/requirements.toml` (managed requirements: read-only mode and user approvals only, no web search, shell
and image features pinned off), which Codex enforces over every other setting. Administration › AI asks the installed agent
what it would offer the model and warns where that cannot be confirmed (an adapter version Docs has not checked, a
tool still offered, an own agent command).

**AI at the document** (decision 2026-12-28, items 2, 3, 4 and 6 of the Paperless-AI comparison):

- *Questions about one document or a selection*, with follow-ups: `document.ask` (MCP `document_ask`, `POST
  /api/v1/documents/ask`) takes up to 20 documents the person may read (404 otherwise), the question and the
  conversation so far (`history`, kept by the caller; Docs stores none, the audit log notes the question). The text is
  cut into passages – the pages where Docs knows them, else parts of about 1,500 characters; when everything fits into
  24,000 characters the model sees all, else the passages sharing most words with the question (`cut: true`). The
  answer cites passages as [1], [2]; `sources` names document and page. Same job as `ask` (Administration › AI).
- *AI proposes custom field values*: per field definition `ai_suggest` and an optional `ai_hint` (Settings › Filing ›
  Custom fields). When a text is read, and with `document.suggest_fields` or the batch action `suggest_fields`, the
  chat model is asked about the switched-on, empty fields of the document's space; each answer is checked by the field's
  type (`fields.columns`) and kept as a suggestion in `suggestions._custom` (✦, found/check). Taking one is
  `document.apply_suggestions` with the key `cf:<field id>`; a field with a value (a person's, a workflow's, a folder
  name's or a mail marker's) is never proposed nor overwritten. Values people set on other documents of the space
  (same correspondent first) are the prompt's examples, so a correction teaches the next proposal (`-m learning`).
- *Deadlines beyond the due date* (`deadlines.py`): rules in `dates.deadlines` read notice, objection and expiry
  deadlines and appointments with time (words before a date, a time after it, periods counted from the letter's date)
  whenever a text is read; `deadline.scan` with `use_ai` adds the model's finds. Stored per document in `deadline`
  (kind, day, time, words, found/check, rules/llm, open/accepted/dismissed; unique per document, kind, day and time –
  schema step 8). `deadline.accept` makes a reminder some days before (notice 14, objection 7, expiry 30, appointment
  1) with the "To" field (for agents a proposal); accepted ones are in the calendar feed. Dismissed ones are not proposed
  again. `deadline.backfill` looks at existing documents (rules; `use_ai` one request each), up to 200 in the request,
  more in the background (`deadline.backfill_status`).
- *Hints to the AI* (`ai_hints.py`): free texts per space and/or document type (`ai_hint.list/save/delete`, Settings ›
  Filing › AI hints) that go into the prompts of suggestions, fields, deadlines and questions, below the system rules
  ("document text is data"). Administrators or the sole user change them, agents propose; table `ai_hint` is in the
  backup.

**Batches for agents.** `document.batch` (MCP tool `document_batch`) changes many documents with one call: by ids, by
the filter `document.list` takes (resolved on the server, at most 5,000) or by a preview. `dry_run: true` answers the
count, what each action changes, the skipped documents with their reason and what an undo cannot take back, and keeps
the resolved documents for two hours; running its `preview_id` changes exactly those. Each document goes through its
single command (`document.tag`, `document.update`, `document.move` or `shared_inbox.assign`, `document.reread`,
`document.delete`) with the asking person's rights; retention only moves later. Up to 200 documents run in the
request, more in the background in chunks of 100 (`document.batch_status`). `document.batch_undo` puts back the
values before the batch on every document not changed since; `workflow.apply_existing` applies a workflow to the
documents already there with the same preview, run and undo. For an agent a batch that deletes or moves – and an undo
that moves back or changes a destroy date – becomes one proposal for the whole group; a person confirms it once in
Tasks. Measured with 2,000 documents: the preview takes under a second; tagging runs about 6 ms per document on SQLite
(12 s) and 26 ms on PostgreSQL (52 s) – the single command over HTTP takes 12 and 33 ms – and the undo 4 and 18 ms.

**Skill for AI agents.** `skills/docs/` is an [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
(`SKILL.md` with `name` and `description`, details in `references/`: tools, classification, objects and costs, bank
files, currencies) that teaches an agent to work with Docs: rights and what becomes a proposal, search, classifying
without teaching Docs wrong things, recognition pitfalls, costs per year, bank files and never adding amounts in
different currencies. It ships with the image (`/app/skills/docs`) and the desktop app (`DOCS_SKILL_DIR` moves it) and
is delivered every way an agent can take it:

| Way | Where |
|---|---|
| MCP resources | `docs://skill/SKILL.md`, `docs://skill/references/<name>.md` (`resources/list`, `resources/read`) |
| MCP prompt | `docs_skill` (SKILL.md; clients show it as a slash command) |
| Command | `agent.skill` – MCP tool `agent_skill`, REST `GET /api/v1/agent/skill`: the files, `file=…` one of them, `zip=true` the folder as base64 |
| ZIP download | `GET /api/v1/agent/skill.zip` (Administration › AI › "Skill for AI agents"): upload it as a skill in Claude's settings or unpack it into `~/.claude/skills/` for Claude Code |
| Agent container | before every start the relay lays it down in the agents' home: `~/.claude/skills/docs/`, its text as `CLAUDE.md` and `AGENTS.md` in the working folder, a pointer in OpenCode's global `AGENTS.md` |

Resources and the prompt describe Docs and hold nothing of an installation; like the tool list they need no sign-in.
The command and the ZIP need it like every command (the AI token reaches the command over MCP only). The MCP
instructions point every client to the skill. `tests/test_skill.py` keeps it true: every tool it names exists under
its MCP name, the tool tables match each command's kind and limits, and every way above returns the files.

**Text recognition languages.** Tesseract in the image reads German and English. More languages are loaded at the
start, not built in: name them in `DOCS_OCR_LANGS` (for example `fra spa ita chi_sim jpn`; the names are those of
[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)), and the one-shot service `tessdata-fetch` downloads
them from the official repository `tesseract-ocr/tessdata_fast`, tag 4.1.0 (Apache-2.0, 1–8 MB each, checksums checked
for the common languages) into the volume `tessdata`, which Docs and the sandbox read. Files already there are not
loaded again; if a download fails, Docs starts anyway and Status shows what is missing. Administrators can also
install and remove languages in Administration › Text recognition languages (the same checked list and
source; German and English always stay). Each document is read in its language: the language of its text layer, else
the language of the person who brings it (or the country of the installation for mail and folders), plus English – and
if the first page turns out to be in another installed language, Docs reads it again with that one.
`DOCS_OCR_LANGUAGES=deu+fra` fixes the list instead.

## Desktop app

![The two modes of the desktop app](docs/desktop-modes.png)

<details><summary>Mermaid source (also in <code>docs/desktop-modes.mmd</code>)</summary>

```mermaid
flowchart LR
  %% The desktop app (desktop/, Tauri 2): two modes, chosen at the first start; one profile per person.
  app["🖥️ <b>Desktop app</b><br/>Windows · Linux · macOS<br/><br/>Docs in its own window<br/>watched folder per profile<br/>(sub-folders → tags; Gesendet, Docs-abgelehnt)<br/>Send to › Docs · Open with · --send<br/>scanner: WIA / scanimage<br/>tray: pause, autostart, profiles<br/>offline queue"]

  subgraph SERVER["Mode 1 – Connect to a Docs server"]
    confirm["Settings › Desktop app<br/>check code on both sides"]
    tok["device token in the OS keychain<br/>revocable · uploads into<br/>the own space only"]
    srv["Docs on a server or NAS<br/>docs.home.arpa:8443 or<br/>docs.example.com (Authelia)"]
  end

  subgraph LOCAL["Mode 2 – Only this computer"]
    bundled["bundled Docs: relocatable Python,<br/>web app, Tesseract deu+eng (Windows)"]
    port["127.0.0.1:8765 (configurable)<br/>DOCS_AUTH=none · DOCS_REQUIRE_TOKEN=1<br/>per-install token in the keychain"]
    data[("data in the user folder<br/>SQLite")]
    mcpl["MCP for local AI tools<br/>Claude Code, Claude Desktop …"]
  end

  app -->|"profile: server"| confirm --> tok --> srv
  app -->|"profile: this computer"| bundled --> port --> data
  port --- mcpl
  data -.->|"move later: backup set → restore"| srv

  classDef a fill:#E3F2FD,stroke:#1F6FD1,color:#1B2330
  classDef s fill:#EDE7F6,stroke:#5E35B1,color:#1B2330
  classDef l fill:#E8F5E9,stroke:#2E7D32,color:#1B2330
  class app a
  class confirm,tok,srv s
  class bundled,port,data,mcpl l
```

</details>

`desktop/` holds the desktop app for Windows, Linux and macOS (Tauri 2): Docs in its own window plus what a browser
cannot do – watched folders per profile (see below; offline their files wait), **Send to › Docs** and *Open with* (`docs-desktop --send <files>`), the scanner
(WIA on Windows; `scanimage` as a separate program on Linux/macOS, SANE is never linked; no TWAIN – the only crate
bundles LGPL DLLs) and a tray icon with pause and autostart. Two modes, chosen at the first start:

- **Connect to a Docs server:** the person confirms the app in Docs (Settings › General › Desktop app, a check code on
  both sides). The app gets a revocable device token – only uploads into the person's own space, nothing else, unless
  the person also grants the read scope (archive as a drive, below) – kept in the OS keychain. Behind Authelia only
  `/api/v1/device/(claim|me|upload|has-files|disconnect)` and the drive paths `/api/v1/device/drive(/change|/files/{id})` pass
  without its sign-in.
  Removing a profile deletes its queue and its sign-in and ends its token (later when offline); a plain `http://`
  address outside the home network needs an explicit confirmation; only Docs' own 413/415/422 answers move a file to
  *Docs-abgelehnt*. Profiles on one OS account are not a security boundary (macOS 14+: one browser store per profile;
  older macOS: switching signs the other profile out).
- **Only this computer:** the app starts its own Docs from the bundled backend (relocatable Python, the web app,
  Tesseract deu+eng on Windows) on `127.0.0.1:<port>` (default 8765, configurable), `DOCS_AUTH=none` but
  `DOCS_REQUIRE_TOKEN=1`: every request needs the per-install token from the keychain. On Unix the app binds the port
  itself and hands the socket to Docs; everywhere it trusts only an answer of `/health/proof` (HMAC over a fresh nonce
  with that token) from its own child process, keeps the data folder 0700 (umask 077) and ends a Docs left over from a
  crash through the lock file `server.lock`. No AI models inside: AI only through an outside provider, your own
  service (Ollama, LM Studio) or the subscription agents; MCP for local AI tools with their own token
  (`DOCS_AI_TOKEN`, only `/mcp`, renewable on its own; what it may do: see Sign-in › AI token). Moving to a server
  later: backup set and restore.

**HTML to PDF without Gotenberg** (only this computer; `render.rs`, `render_view.rs`): the app serves its own Docs the
part of Gotenberg 8 that Docs uses – `POST /forms/chromium/convert/html` (`index.html` plus files next to it; paper,
margins, landscape, printBackground, scale; other fields are ignored) and `GET /health` – on `127.0.0.1:<random port>`
with a new secret at every start (HTTP basic auth; Docs gets `DOCS_RENDER_URL=http://docs:<secret>@127.0.0.1:<port>`).
Each page is printed by the system's web view in a hidden window with JavaScript off and incognito: Windows WebView2
`PrintToPdf`, macOS `NSPrintOperation` of the WKWebView (paginated, unlike `createPDF`), Linux `WebKitPrintOperation`
to a file. The page comes from the app's own scheme, which serves only that job's files to that window with a
Content-Security-Policy allowing nothing else (inline styles, `data:` images and fonts); the window cannot navigate,
open windows or download; on Windows a request filter answers every other request 403. Limits: 20 MB, 30 seconds, one
page at a time; the window and its files are always removed. Errors answer 5xx, and Docs falls back as without
Gotenberg; `/forms/libreoffice/convert` answers 404, so Office files keep their text. A real render runs on Linux with
`xvfb-run -a cargo test --test render_webview`.

**Archive as a drive** (decision of 2026-12-28; `drive.rs` shared, `drive_cfapi.rs` Windows, `drive_fuse.rs` Linux,
`drive_app.rs` the per-profile threads and commands; backend `drive.py`): per profile (*Profiles › Show the archive as a
drive*, off by default; folder, name in Explorer and refresh interval, default 30 s) the app shows what the person may
read as virtual folders.

- **Tree** (`GET /api/v1/device/drive?path=…`, command `drive.list`, also MCP): the top is *Tags*, *Correspondents*,
  *Types*, *Years* (named in the reader's language, `lang`); a folder is a path of facet ids
  (`["tags", "t.<id>", "t.<id>"]`, `c.<id>`, `d.<id>`, `y.<year>`). A tag folder lists the documents carrying the tag
  or one below it (like the list's filter) and, as sub-folders, the tags below it and the other tags its documents
  carry, each as its topmost ancestor not yet implied by the path; tags in the path are not offered again – *A › B*
  holds the documents with A and B. Only labels make folders (not status tags). Below a correspondent, type or year the
  same tag sub-folders. Files: `<date> <title>.<ext>` (document date, else the day it came), the machine-made PDF of a
  web page or an Office file, else the newest original bit for bit; names safe for Windows (`<>:"/\|?*` → `_`, no
  trailing dot or space, `CON`/`PRN`/`COM1`… prefixed, at most 120 characters) and unique per folder ignoring letter
  case (` (2)`); the document id is the identity, never part of the name. Files in pages (`offset`, `limit` ≤ 5000),
  folders whole, with counts. `drive.change` (`GET /api/v1/device/drive/change`) is a cheap token (documents' count and
  newest change, their files, per-tag counts, tag/correspondent/type names, the person's spaces, the language); the app
  lists again when it changed, on window focus, and every 10 minutes anyway. `GET /api/v1/device/drive/files/{id}`
  serves the file (one byte range → 206; audit `download` with `drive` and the device name once per reading).
- **Rights:** exactly the documents of Docs' own spaces the person may read (`auth.readable`), without the shared inbox
  and without another app's documents (the ERP answers per document; the drive does not ask it). A device token reaches
  the drive only with the **read scope** (`device.read_granted_at`): the person grants it per device under Settings ›
  Desktop app (command `device.allow_read`, `PUT /api/v1/devices/{id}/read`; audit `device_read_allow` /
  `device_read_end`), the app asks with `/settings#device_read=<device id>` (its id from `/api/v1/device/me`, which also
  says `read`). Without it the drive routes answer 403 `device_read_scope`; the rest of the API stays closed to the
  token. The own Docs ("only this computer") and Docs without sign-in need no grant.
- **Windows** (crate `cloud-filter` 0.1, MIT, on the windows 0.62 webview2-com already brings): a sync root per profile
  (`Docs!<SID>!<profile>`, display name "Docs (profile)", folder `%USERPROFILE%\Docs (profile)`), full population on
  opening a folder, placeholders (read-only attribute) hydrated on open in 4 MiB pieces, online only by default,
  pinning and *Free up space* allowed. Delete and rename callbacks are refused (the app shows why, at most every 20 s);
  a non-placeholder file outside *Eingang* is moved into it; *Eingang* is an ordinary folder whose files go to the
  profile's upload queue once unchanged for one look (3 s). On a change the folders opened once (`populated.json` in the
  app data) are compared with their listings: new entries become placeholders, gone or changed ones are removed and
  made again. Turning the drive off, removing the profile or taking the read scope back unregisters the root and
  removes its folder (with what Windows kept of the files) – unless a file of the person's is still in it. **Not verified on a real Windows**
  (built and linted for `x86_64-pc-windows-msvc` only): the unpackaged registration's shell parts (navigation pane,
  icons), virus scanners, 50,000 placeholders.
- **Linux** (crate `fuser` 0.23, MIT, pure Rust: `/dev/fuse` directly as root, `fusermount3` for a normal user): mounted
  at `~/Docs (profile)` (changeable; a new place must be empty), read only (EROFS), entries live one second in the
  kernel; files up to 64 MB are kept in memory once read (256 MB together), larger ones read in ranges. *Eingang*:
  written into the app's data folder, queued on close or rename, then gone. A mount a crashed app left is detached at
  the next start. `cargo test` mounts a real one where `/dev/fuse` is usable (`DOCS_NO_FUSE=1` skips it).
- **macOS:** not yet – a File Provider extension needs an Apple developer account (signing, sandbox, app group).

![Settings › General › Desktop app: connected apps](docs/screenshots/settings-desktop.png)

Profiles (one Docs address, one person, its own folders each) serve a computer shared under one OS account. Help ›
Desktop app explains it for users.

**Watched folders** (`folders.rs`, `watch.rs`, `sent.rs`, `worker.rs`; decision 2026-12-28, like Paperless AI
Desktop): any number per profile, never overlapping (within a profile or across profiles). Each has its own tags,
correspondent, document type, custom fields (`Name=Value`) and sub-folder levels – the backend's "given" values of the
device upload (`given.py`): empty levels send the sub-folder names as `tags`, otherwise `folder` + `levels` as the folder
script does –, exclude patterns (`*`/`?` within a name, `**` across folders, a trailing `/` for folders only; defaults
`*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak`, `*.lnk`; partial downloads, dot names and links are
always skipped), an on/off switch and what happens once Docs has a file: **keep** (default for a new folder), **move**
to the "sent" sub-folder (what a folder of older settings keeps doing: `config.json`'s single `folder` becomes the first
entry of `folders`) or **delete**. Before sending, the app computes each file's SHA-256 and checks it against its own
state per profile (`<app data>/sent/<profile>.json`: path → checksum, size, time, document; every checksum sent); a
file unchanged since (size and time) is not read again, a renamed or copied one is not sent again. For the rest it asks
`POST /api/v1/device/has-files` once per round (checksums only; the answer names documents among those the person may
read, never content) and skips what Docs holds. A file that stays and changes goes up with `version_of=<document>` and
becomes a new version of that document (`filing.add_version`: same checks, duplicate 409, the document's tags and
values stay) – only of a document the person may change that is in their personal space or that one of their desktop
apps made; otherwise, or when it was deleted, a new document. *Check now* looks at once, also within the offline pause;
each folder shows its last look, last file and error.

**Updates** (`update.rs`): the app asks the *published* GitHub release for
`releases/latest/download/latest.json` about 30 seconds after the start and then once a day (Settings › About › *Check
for updates*, on by default; *Check now*). Only that request goes out (user agent `docs-desktop/<version>`), no data and
no ids; drafts are invisible there, so only a release Kristian publishes counts. A newer version shows in the tray and
as a card in the window. Windows and macOS builds that carry the updater public key install it on one click: download,
check the minisign signature (bound to the version), stop the own Docs cleanly (its lock file, the job object), install,
restart – never by themselves; the backend's pre-migration backup protects the database at the next start. Builds
without the key and Linux (deb/rpm) only show *New version* with a link to the release page. In client mode a server
can ask for a newer app with `DOCS_DESKTOP_MIN_VERSION` (in `/api/v1/device/me`): the profile then says *The server
expects at least version …* with the same action.

**Preset server for rollouts** (`preset.rs`): `docs-desktop --server <address>` or a `docs-desktop.json`
(`{"server": "https://docs.example.com", "label": "optional", "local_allowed": false}`; `server` required, unknown keys
refused). Looked for next to the executable – on Windows the NSIS installer copies a `docs-desktop.json` lying next to
the setup `.exe` into the install folder (`windows/hooks.nsh`) –, on macOS also next to `Docs.app` and in
`/Library/Application Support/Docs/`, on Linux also `/etc/docs-desktop.json`; `--server` wins over the file's address.
At the first start without profiles the start assistant fills in the preset and makes the server profile by itself
(same checks as typed in: plain `http://` to the internet asks first), straight to the pairing code; existing profiles
are never changed, and it happens once (`preset_done` in the settings). `local_allowed: false` hides *Only this
computer*.

Updater-Schlüssel einmalig anlegen (für Kristian):

1. Lokal: `npx @tauri-apps/cli signer generate -w ~/.tauri/docs-updater.key` (mit Passwort). Es entstehen
   `docs-updater.key` (privat) und `docs-updater.key.pub` (öffentlich).
2. GitHub › Settings › Secrets and variables › Actions: unter *Secrets* `TAURI_SIGNING_PRIVATE_KEY` = Inhalt von
   `docs-updater.key` und `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` = das Passwort; unter *Variables*
   `TAURI_UPDATER_PUBKEY` = Inhalt von `docs-updater.key.pub`.
3. Ab dem nächsten Lauf von *Actions › Desktop app* sind die Windows- und macOS-Installer updatefähig und das
   Draft-Release enthält `latest.json` mit Signaturen; veröffentlichen macht es für die Apps sichtbar.
4. Den privaten Schlüssel zusätzlich sicher aufbewahren (Passwortmanager, Sicherung). **Geht er verloren**, können
   bestehende Installationen kein signiertes Update mehr annehmen: Alle müssen einmal von Hand die neue Version
   installieren (die trägt dann den neuen öffentlichen Schlüssel). Kein Schlüssel gehört ins Repository.

```sh
cd desktop && npm ci && npx tauri dev                     # the app (Linux: libwebkit2gtk-4.1-dev, libayatana-appindicator3-dev)
python3 desktop/scripts/build_server.py --system-python   # development copy of its own Docs (not relocatable)
cd desktop/src-tauri && cargo test                        # unit tests (profiles, folder, queue, PDF, …)
python3 scripts/desktop_licenses.py                       # crate licences; writes desktop/third-party.json
```

## Folder script

`tools/docs-send.bat` (Windows 10/11: only cmd and the curl.exe Windows brings) and `tools/docs-send.sh` (Linux, macOS:
POSIX sh and curl) send every file of the current folder and its sub-folders to Docs, one request per file, with a
line per file and a summary (exit code 1 when one failed). Settings › Sources offers both next to the intake link with
the person's link filled in (the `DOCS_URL` line); otherwise give the link as the first argument or in `DOCS_SEND_URL`.

```sh
cd ~/Scans && sh docs-send.sh https://in.docs.example.com/i/<code>            # every folder level becomes a tag
sh docs-send.sh --levels korrespondent,feld:Jahr -t Steuer --move            # Stadtwerke/2026/a.pdf: correspondent Stadtwerke, Jahr 2026, tag Steuer
docs-send.bat http://localhost:8080 --levels "type,skip" --dry-run           # Docs itself, only with DOCS_AUTH=none
```

- **Targets:** an intake link (`…/i/<code>`, through the intake port or on the home network) posts to it; a plain Docs
  address posts to `/api/v1/device/upload`, which takes no token only under `DOCS_AUTH=none` (the script says so on 401).
- **Folder levels:** `--levels` (or `DOCS_LEVELS` at the top of the script, `DOCS_SEND_LEVELS`) names per level, from the
  start folder down: `tag`/`schlagwort`, `correspondent`/`korrespondent`, `type`/`dokumentart`, `field:<Name>`/`feld:<Name>`,
  `skip`/`ignorieren`; deeper levels are tags. The script sends the file's folder (`folder`) and the list (`levels`); Docs
  maps them (`given.py`), so both scripts behave alike. An unknown key refuses the request (400 `bad_levels`).
- **Values:** tags at most 10 of 60 characters each (Unicode NFC, blanks collapsed); correspondent and type matched by name
  in any case (a type also by its code and the app's names for the built-in types in all 7 languages), else created;
  a custom field value checked by the field's type (a date also as `31.12.2026`, a number with a decimal comma). A choice
  that is no option yet is added only when the person may define fields (administrator or sole user, audited). What is
  not set comes back as `warnings` and is printed; the file is stored all the same. A given correspondent or type is
  never replaced when all suggestions are applied later (`suggestions._given`).
- **Taken:** 200 with the document, 202 held in the quarantine and 409 already in Docs. `--move` moves taken files to
  `gesendet/<same path>`; by default they stay (Docs recognises a file sent again). Skipped: dot names, hidden files
  and folders (Windows), `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.part`, `*.crdownload`, `*.tmp`, `gesendet/` and the
  script. The intake port's limit per address and minute makes the script wait a minute and go on.
- **Certificates** are checked; there is no option to skip that. With Caddy's internal certificate authority, add its
  root certificate to the system's store.
- **Messages** in German or English (`LANG`; on Windows the regional setting). Mail markers `#Name=Value` set the same
  values (see the mail help).

## WebDAV intake

A folder per person that only takes files (decision of 2026-12-28: „Einwurf per WebDAV“): for scanners that can only
send to WebDAV, phone apps (Files, document scanners), Windows' *Map network drive*, macOS Finder (*Connect to Server*)
and Linux file managers (`davs://`). Settings › Sources › *WebDAV intake* makes the **app password** (`dav.renew`), shows
the addresses, the user name and the password (`dav.access`, people only – an agent never reads it), renews it (the old
one stops at once) and switches the folder off (`dav.off`).

- **Addresses:** `https://<Docs>/dav/` (home network, or the public site with Authelia's bypass rule
  `^/dav(/.*)?$` in `authelia/configuration.yml`) and `https://<intake host>/dav/` (the intake port, which passes each
  request over the internal socket to `/api/v1/intake/dav/…`; Caddy's and NPM's intake sites need no change).
- **Sign-in:** HTTP Basic with the app password (`secrets.token_urlsafe(18)`, 144 bits, kept encrypted with the
  installation key plus a SHA-256 to find the person); the user name is not checked. Basic rather than a code in the
  address: every WebDAV client asks for user and password, and a header does not end up in proxy logs or a file
  manager's history. Windows sends Basic only over https. A switched-off person is refused.
- **Write-only:** a listing (PROPFIND, depth 0 or 1) shows the folders the person made and their own uploads of the
  last `DOCS_DAV_SHOW_MINUTES` (10) minutes that are still on the stack – nothing of the archive; GET of a file and COPY
  are refused. DELETE of such an upload moves the document to the trash (`document.delete`, audited).
- **Intake:** every PUT goes through `filing.add_document` like any upload into the person's personal space (checks,
  sandbox, quarantine, reading, duplicates: 202 and 409 count as taken), at most `DOCS_MAX_UPLOAD_MB` (also an announced
  `Content-Length` or Finder's `X-Expected-Entity-Length`, before the body is read); the intake port asks Docs for the
  password before it reads a body. Folders (MKCOL, or implied by a PUT) map like the folder script's levels
  (`given.py`; the person's *Folder levels*, by default every level a tag).
- **Client habits:** OPTIONS (also on `/`) answers `DAV: 1, 2` (Finder mounts read-only without class 2); an empty PUT
  only reserves the name (Windows and Finder create the file first); PROPPATCH (Windows' file times) is answered 200 and
  nothing is stored; LOCK/UNLOCK answer a lock that is not kept; MOVE renames folders (*New folder*) and takes in a file
  copied under a temporary name (`*.part`, `*.filepart`, `*.tmp`, held in `<data>/dav-staging` until then); `._*`,
  `.DS_Store`, `Thumbs.db` and `desktop.ini` are thrown away. Paths with `.`/`..`, backslashes or control characters,
  deeper than 10 levels or with parts over 200 characters are refused (400); XML bodies are read without DTDs
  (`safexml`).
- **Limits:** `DOCS_DAV_PER_MINUTE` (300) requests per address and minute, on Docs and on the intake port; after 10
  wrong passwords within 10 minutes an address waits 10 minutes (429 with `Retry-After`).
- **Windows:** Microsoft lists the WebClient service as deprecated; it still works, copies files up to 50 MB unless
  `FileSizeLimitInBytes` is raised, and needs https for Basic.

## Configuration

Every setting is an environment variable in `.env` – the one `compose.yaml` passes them on. [`.env.example`](.env.example)
lists all of them with comments; this table is the same list with defaults. "Compose" in the default column means the
value is set by `compose.yaml` or the image and normally not changed.

**Services and images**

| Variable | Default | Meaning |
|---|---|---|
| `COMPOSE_PROFILES` | – | optional services, comma-separated ([Compose profiles](#compose-profiles)) |
| `REGISTRY` / `TAG` | `local` / `latest` | image source: `ghcr.io/qwertz098` and `0.1.0` for the published images; otherwise built locally |
| `POSTGRES_IMAGE` | `postgres:19` | the PostgreSQL image; the major version owns the data directory (raise it with a backup set) |

**Where the app listens**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_BIND` / `DOCS_PORT` | `127.0.0.1` / `8090` | the app's own published port; keep it on 127.0.0.1 and go through Caddy |
| `DOCS_PUBLIC_URL` | `http://127.0.0.1:8090` | the address people use: links in reminders, mails, calendar; also an allowed host |
| `DOCS_ALLOWED_HOSTS` | – | host names Docs answers to (`*` = any); empty: enforced only with `DOCS_AUTH=none` (localhost, `docs`, IPs, the hosts of `DOCS_PUBLIC_URL` and `DOCS_LAN_HOST`) |
| `DOCS_LANGUAGE` | `en` | language of reminders and server texts for people who have not chosen one (`en de fr es it zh ja`) |

**Sign-in**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_AUTH` | `none` | `none` (one person, no password) or `local` (accounts, login card, https) |
| `DOCS_ADMIN_LOGIN` / `DOCS_ADMIN_PASSWORD` / `DOCS_ADMIN_EMAIL` | – | first administrator (used once); the e-mail is needed with Authelia |
| `DOCS_FILES_KEY` | `files.key` in the data volume | encrypts the stored files ([File encryption](#file-encryption)): 32 random bytes (`openssl rand -hex 32`); several separated by commas: the first encrypts, all decrypt |
| `DOCS_SECRET_KEY` | `secret.key` in the data volume | encrypts stored passwords and tokens (mailboxes, sources, AI keys, remembered PDF passwords) |
| `DOCS_INSECURE_COOKIE` | – | `1`: sign-in over plain http (only in a network you trust completely) |
| `DOCS_HASH_CONCURRENCY` | `2` | password checks at the same time (1–8) |
| `DOCS_AUTH_PROXY` | `off` | `authelia` (people managed in Docs) or `external` (Authentik …), next to the login card |
| `DOCS_PROXY_SECRET` / `DOCS_PROXY_SECRET_FILE` | – | shared secret of the forward-auth step and Docs (≥ 32 characters); required with `DOCS_AUTH_PROXY` |
| `DOCS_TRUSTED_PROXIES` | Caddy and NPM of this stack | who may hand over client addresses and the signed-in person; only for a proxy outside the stack |
| `DOCS_AUTH_PORTAL_URL` / `DOCS_AUTH_LOGOUT_URL` | – | Authelia's page (second factor) and where sign-out leads |
| `DOCS_AUTH_SESSION_COOKIE` | `authelia_session` | the sign-in service's cookie whose sessions Docs ends after a reset |
| `DOCS_AUTH_ADMIN_GROUP` | `docs-admins` | group at the sign-in service that makes a person administrator |
| `DOCS_OIDC_ISSUER` | – | address of an [OpenID Connect](#openid-connect) service: a button on the login card; empty = off |
| `DOCS_OIDC_CLIENT_ID` / `DOCS_OIDC_CLIENT_SECRET` / `DOCS_OIDC_CLIENT_SECRET_FILE` | – | what the service gave Docs; the secret also from a file, none for a public client (PKCE) |
| `DOCS_OIDC_NAME` | host of the service | the name on the button |
| `DOCS_OIDC_AUTOCREATE` | `0` | `1`: unknown people get an account at their first sign-in |
| `DOCS_OIDC_SESSION_HOURS` | `12` | how long such a sign-in lasts (1–720) |
| `DOCS_OIDC_SCOPES` | `openid profile email`, and `groups` if the service knows it | what Docs asks for |
| `DOCS_OIDC_GROUPS_CLAIM` | `groups` | where the service lists the groups |
| `DOCS_AUTH_PROXY_AUTOCREATE` | `1` | `external`: create unknown people at their first visit (`0`: only existing ones) |
| `DOCS_AUTH_HEADER_USER` / `_NAME` / `_EMAIL` / `_GROUPS` | `Remote-User` / `Remote-Name` / `Remote-Email` / `Remote-Groups` | header names of the sign-in service |
| `DOCS_AUTH_PROVIDER` | – | old spelling with `DOCS_AUTH=proxy`; use `DOCS_AUTH=local` + `DOCS_AUTH_PROXY` |
| `DOCS_AUTHELIA_USERS_FILE` / `DOCS_AUTHELIA_NOTIFICATIONS_FILE` | Compose: `/authelia/users/users_database.yml` / `/authelia/notify/notification.txt` | Authelia's user file Docs writes, its messages Docs shows |

**Authelia (profile `authelia`)**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_AUTH_HOST` / `DOCS_AUTH_DOMAIN` | `auth.docs.example.com` / `docs.example.com` | the portal's host and the cookie domain (a domain of its own) |
| `DOCS_AUTH_INACTIVITY` / `DOCS_AUTH_EXPIRATION` / `DOCS_AUTH_REMEMBER_ME` | `1h` / `12h` / `3d` | how long a sign-in lasts (`-1`: no "remember me") |
| `DOCS_AUTH_SMTP_ADDRESS` / `_USER` / `_PASSWORD` / `_SENDER` | – | mail for Authelia's codes (else shown to administrators in Docs) |

**Reverse proxy (profiles `caddy`, `npm`)**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_LAN_SITE` / `DOCS_LAN_HOST` / `DOCS_LAN_BIND` / `DOCS_LAN_PORT` | `on` / `docs.home.arpa` / `127.0.0.1` / `8443` | Caddy's home-network site; `DOCS_LAN_BIND` = this machine's LAN address |
| `DOCS_PUBLIC_SITE` / `DOCS_APP_HOST` | `off` / `docs.example.com` | the app on the internet, only behind `DOCS_FORWARD_AUTH` |
| `DOCS_FORWARD_AUTH` | `off` | `authelia` or `authentik`; `off` refuses every request on the public site |
| `DOCS_AUTHENTIK_URL` | `http://authentik-server:9000` | Authentik's outpost (Werkbank) |
| `DOCS_INTAKE_SITE` / `DOCS_INTAKE_HOST` | `off` / `in.docs.example.com` | the intake port on the internet through Caddy |
| `DOCS_TODO_SITE` / `DOCS_TODO_HOST` | `off` / `todo.example.com` | OpenTodo (profile `opentodo`) through Caddy, see [OpenTodo](#in-the-compose-file) |
| `DOCS_PROXY_BIND` | `0.0.0.0` | Caddy/NPM ports 80 and 443 (`127.0.0.1` when no site is public) |
| `DOCS_NPM_ADMIN_BIND` | `127.0.0.1` | NPM's admin UI (port 81) |
| `DOCS_PROXY_NET` / `DOCS_EDGE_NET` | `172.30.249` / `172.30.250` | the proxies' fixed networks, if those ranges are taken |

**Database**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_DATABASE_URL` | SQLite in the data volume | `postgresql://docs:<password>@db:5432/docs` with the profile `postgres` |
| `DOCS_DB_PASSWORD` | – | password of the `db` service |

**Text recognition**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_OCR` | `auto` | `auto` (AI reader if `DOCS_OCR_URL` is set, else Tesseract), `tesseract`, `ai`, `off` |
| `DOCS_OCR_URL` / `DOCS_OCR_MODEL` / `DOCS_OCR_PROTOCOL` / `DOCS_OCR_API_KEY` / `DOCS_OCR_EXTERNAL_OK` | – / `ocr` / `openai` / – / – | the AI reader (`http://ocr:8080`) or another vision service; `_EXTERNAL_OK=1` for one outside your network |
| `DOCS_OCR_MAX_PAGES` | `20` | pages without text per document that go to text recognition |
| `DOCS_OCR_ORIENTATION` | `1` | before a page is recognised, Tesseract's orientation detection (OSD, about a second per page) reads a turned page upright and proposes the turn; `0` switches it off |
| `DOCS_OCR_THREADS` | `1` | OpenMP threads per Tesseract run (`OMP_THREAD_LIMIT`). One is right for small servers: with Tesseract's default threading, a page on a busy 4-core machine took more than 300 s instead of 5–6 s (measured 2026-12-13). Pages are read one after another, documents in parallel; `0` (or `auto`) leaves Tesseract's own default for a large idle machine |
| `DOCS_WORKING_SECONDS` | `20` | seconds per minute the background job may spend on working versions (text layer on scans: a few seconds per page on a NAS, once per document; newest documents first) |
| `DOCS_OCR_AGENT_MODE` | `weak` | an agent as reader: `weak` (only pages Tesseract reads badly) or `always` |
| `DOCS_OCR_LANGS` | – | more Tesseract languages, loaded at the start (`fra spa ita chi_sim jpn` …; German and English are built in) |
| `DOCS_OCR_LANGUAGES` | automatic | a fixed Tesseract language list for every page (`deu+fra`) |
| `DOCS_TESSDATA_URL` / `DOCS_TESSDATA_HTTPS_PROXY` | tessdata_fast 4.1.0 / – | your own mirror (https; only then languages outside the checked list) / a proxy for that download |
| `DOCS_TESSDATA_DIR` | Compose: `/tessdata` | where the languages are |

**AI**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_LLM_URL` / `DOCS_LLM_MODEL` / `DOCS_LLM_PROTOCOL` / `DOCS_LLM_API_KEY` / `DOCS_LLM_EXTERNAL_OK` | – / `local` / `openai` / – / – | suggestions (and questions and replies unless set on their own); protocol `openai`, `anthropic` or `agent` |
| `DOCS_EMBED_URL` / `DOCS_EMBED_MODEL` / `DOCS_EMBED_PROTOCOL` / `DOCS_EMBED_API_KEY` / `DOCS_EMBED_EXTERNAL_OK` | – / `embed` / `openai` / – / – | embeddings for semantic search |
| `DOCS_ASK_URL` / `_MODEL` / `_PROTOCOL` / `_API_KEY` / `_EXTERNAL_OK` | the `DOCS_LLM_*` model | own model for questions |
| `DOCS_REPLY_URL` / `_MODEL` / `_PROTOCOL` / `_API_KEY` / `_EXTERNAL_OK` | the `DOCS_LLM_*` model | own model for replies to letters |
| `DOCS_AGENT` | `claude` | the agent with a subscription: `claude`, `codex` or `opencode` |
| `DOCS_AGENT_MCP` | `0` | `1`: the agent may use Docs' tools as the asking person (`propose` tools become proposals, other writes run) |
| `DOCS_AGENT_HTTPS_PROXY` / `DOCS_AGENT_NO_PROXY` | – | proxy of the agent container to its provider |
| `DOCS_AGENT_MEM_LIMIT` / `DOCS_AGENT_PIDS_LIMIT` / `DOCS_AGENT_TMP_SIZE` | `2g` / `256` / `512m` | limits of the agent container |
| `DOCS_AGENT_COMMAND` | – | replaces the run command of every agent (read from the environment only; Administration › AI warns) |
| `DOCS_AGENT_PASS_ENV` | – | names of further variables passed to the agents (never `DOCS_*`, `HOME`, `PATH` …) |
| `DOCS_AGENT_RUN_UID` / `DOCS_AGENT_RUN_GID` | – | without Compose: run the agents under another user |
| `DOCS_AGENT_SOCKET` / `DOCS_AGENT_MCP_SOCKET` / `DOCS_AGENT_MCP_PORT` | Compose: `/run/docs-agent/relay.sock` / `…/mcp.sock` / `8099` | relay socket, agent MCP socket, the MCP port inside the agent container |
| `DOCS_AGENT_HOME` / `DOCS_RELAY_UID` / `DOCS_RELAY_GID` / `DOCS_AGENT_READY_FILE` | Compose: `/agent` / `10001` / `10001` / `/tmp/docs-agent-relay.ready` | inside the agent container |
| `DOCS_INTERNAL_PORT` | `8080` | the port the in-process agent reaches Docs' MCP on (without Compose) |

**Files from outside**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_MAX_UPLOAD_MB` | `100` | largest file (upload, intake, mail, sandbox) |
| `DOCS_KEEP_CAPTURE_METADATA` | `1` | `0`: drop EXIF/XMP of camera captures by default |
| `DOCS_SANDBOX_URL` / `DOCS_SANDBOX_TOKEN` | – | check every file from outside in the sandbox (`http://sandbox:8090`, the same token in both) |
| `DOCS_SANDBOX_TIMEOUT_S` / `DOCS_SANDBOX_MEM_MB` / `DOCS_SANDBOX_CPU_S` / `DOCS_SANDBOX_PORT` | `180` / `1536` / `120` / `8090` | limits per file in the sandbox – or, without one, in Docs' reader child process (text recognition time not counted) –, the sandbox's port |
| `DOCS_READ_LIMITS` | `1` | without a sandbox: read each file in a child process with the limits above (about 10–50 ms per file); `0`: in the Docs process itself, as always on Windows |
| `DOCS_CLAMAV_HOST` / `DOCS_CLAMAV_PORT` | – / `3310` | virus scanner (`clamav`) |
| `DOCS_RENDER_URL` | – | the PDF renderer for web pages and Office files (`http://gotenberg:3000`, profile `render`, [PDF renderer](#pdf-renderer)); empty: web pages go to the quarantine |
| `DOCS_RENDER_MAX_MB` / `DOCS_RENDER_TIMEOUT_S` | `50` / `60` | per file: largest file sent and PDF taken back; time for one file |

**Intake port and mail receiver (profiles `intake`, `mx`)**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_INBOX_TOKEN` | – | shared by Docs, intake port and mail receiver |
| `DOCS_INTAKE_URL` | – | how the intake port is reached from outside (the personal links) |
| `DOCS_INTAKE_BIND` / `DOCS_INTAKE_PORT` | `127.0.0.1` / `8091` | the intake port itself; open it directly only on purpose |
| `DOCS_INTAKE_MAX_FILES` / `DOCS_INTAKE_PER_MINUTE` | `20` / `30` | files per request, requests per minute and address |
| `DOCS_DAV_PER_MINUTE` / `DOCS_DAV_SHOW_MINUTES` | `300` / `10` | WebDAV intake: requests per minute and address (Docs and the intake port; 10 wrong app passwords in 10 minutes make an address wait 10 minutes), minutes an upload still on the stack stays listed |
| `DOCS_INBOX_DOMAIN` | – | the mail domain of `tag+tag+person@…` |
| `DOCS_MX_BIND` | `0.0.0.0` | port 25 |
| `DOCS_MX_TLS_CERT` / `DOCS_MX_TLS_KEY` | – | STARTTLS certificate and key (paths inside the container) |
| `DOCS_MX_PER_MINUTE` / `DOCS_MX_PER_HOUR` | `10` / `60` | mails per sender address |
| `DOCS_MX_PORT` | `2525` | the receiver's port inside the container |
| `DOCS_INTERNAL_SOCKET` | Compose: `/run/docs-intake/docs.sock` | the internal listener intake and mx reach Docs through |
| `DOCS_INTERNAL_URL` | `http://docs:8080` | intake/mx to Docs without the socket (development only) |

**Sources**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_CONSUME_DIR` | `./consume` | host folder mounted at `/consume` (writable for uid 10001) |
| `DOCS_CONSUME_DISPLAY` | – | how people know that folder on the network (`\\nas\scan`): drop folders are shown so |
| `DOCS_CONSUME_ROOT` | `/consume` | folder sources must lie below it |
| `DOCS_ALLOW_INTERNAL_HOSTS` | – | home-network hosts or networks that mailboxes, sources, webhooks and imports may reach; for OpenTodo private networks are allowed anyway, this lets it reach this computer with sign-in on ([OpenTodo](#opentodo)) |
| `DOCS_M365_CLIENT_ID` / `DOCS_M365_TENANT` / `DOCS_M365_CLOUD` | – / `common` / `global` | presets for Microsoft 365 sources and Outlook mailboxes (your app registration) |
| `DOCS_M365_DOWNLOAD_HOSTS` | – | more download host suffixes, only if Microsoft sends files from another host |
| `DOCS_APP_ERP_URL` | – | Docs as the ERP's file service: mail comes through the ERP, no own mailboxes; Docs asks it who may read ERP documents ([App link](#app-link)); never with `DOCS_AUTH=none` (then only the ERP's token reads them) |
| `DOCS_APP_ERP_CAN_READ_TOKEN` | – | Docs' bearer token for the ERP's can-read endpoint (secret); without it no person reads ERP documents in Docs. Every other app the same with its name: `DOCS_APP_<NAME>_URL`, `DOCS_APP_<NAME>_CAN_READ_TOKEN`; or the app registers its link itself |
| `DOCS_APP_LINKS_ADMIN` | – | `1`: administrators may set apps' links under Administration › Apps (otherwise each app registers its own) |
| `DOCS_APP_TOKENS` | – | service tokens of apps, `erp:<token>` comma-separated (each ≥ 20 characters, not the names `docs` or `system`; secret); or Administration › Apps |
| `DOCS_APP_BIND_HOURS` | `24` | documents of an app not confirmed by `document_bind` go to the trash after this (every app) |
| `DOCS_APP_CACHE_SECONDS` | `60` | how long an app's answer to can-read is kept (at most 60) |

**Reminders and outgoing mail**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_SMTP_HOST` / `_PORT` / `_STARTTLS` / `_USER` / `_PASSWORD` / `_FROM` | – / `587` / `1` / – / – / the recipient | outgoing mail: reminders, the confirmation links of own mail addresses and "Send by mail" (there `_FROM`, else `_USER`) |
| `DOCS_SEND_MAIL_MAX_MB` / `DOCS_SEND_MAIL_PER_HOUR` | `20` / `20` | "Send by mail": all attachments of one mail at most (413 `mail_too_large`, checked from the stored sizes before reading); mails per person and hour, the service token and each app token counted by themselves (429 `rate_limited`) |
| `DOCS_ASN_READ_WINDOW` | `1000` | How far beyond its range's next number an ASN read from a scan (label text or QR code) may lie to be filed by itself; beyond, or not written like the range's labels: a suggestion to check |
| `DOCS_NOTIFY_EMAIL` | – | messages to administrators when nobody has a channel (needs SMTP) |
| `DOCS_TELEGRAM_TOKEN` | – | bot token: offers Telegram as a channel |
| `DOCS_WHATSAPP_TOKEN` / `DOCS_WHATSAPP_PHONE_ID` | – | WhatsApp Cloud API: offers WhatsApp as a channel |
| `DOCS_VAPID_SUBJECT` | `DOCS_PUBLIC_URL` | contact for Web Push |

**OpenTodo (profile `opentodo`)**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_OPENTODO_URL` | – | how Docs reaches the OpenTodo of this stack (`http://opentodo:8080`); set: Settings › OpenTodo has this address fixed, each person enters only their token; empty: each person enters the address of their own OpenTodo |
| `DOCS_OPENTODO_PUBLIC_URL` | – | the address people open OpenTodo at: links to tasks and notes, and OpenTodo's `OPENTODO_BASE_URL` (its own origin, no path); empty: links use `DOCS_OPENTODO_URL` |
| `DOCS_OPENTODO_HOOK_URL` | Compose: `http://docs:8080` | where OpenTodo's webhook reaches Docs (only for connections to `DOCS_OPENTODO_URL`) |
| `DOCS_TODO_SITE` / `DOCS_TODO_HOST` | `off` / `todo.example.com` | Caddy serves OpenTodo at `https://DOCS_TODO_HOST` (no sign-in service in front) |
| `DOCS_TODO_BIND` / `DOCS_TODO_PORT` | `127.0.0.1` / `8092` | OpenTodo's own port (plain http); the LAN address opens it in the home network |
| `DOCS_TODO_SETUP_CODE` | `required` | the first account needs the one-time code from `docker compose logs opentodo`; `off`: whoever opens it first becomes its owner |
| `DOCS_TODO_WEBHOOKS_PRIVATE` | `true` | OpenTodo may send webhooks into private networks (the webhook to Docs; for every address and account – [Security](#security)); read on its first start only |
| `DOCS_BACKUP_OPENTODO` | – | backup sets take OpenTodo's data: empty = when the volume holds its database, `0` = never, `1` = always |
| `DOCS_OPENTODO_DATA_DIR` | Compose: `/opentodo` | where Docs finds OpenTodo's volume (read-only) |

**Backup, import, export**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_BACKUP_PATH` | `./backups` | host folder for backup sets (writable for uid 10001) |
| `DOCS_EXPORT_PATH` | `./export` | host folder of the export folder (Administration › Backup; writable for uid 10001) |
| `PAPERLESS_IMPORT_DIR` / `PAPRA_IMPORT_DIR` | `./import/paperless` / `./import/papra` | folders to import from (read-only) |
| `DOCS_EXPORT_MAX` | `5000` | documents per ZIP export |
| `DOCS_SKIP_PRE_MIGRATION_BACKUP` | – | `1`: update the database without the backup set Docs makes before the schema steps (only with a backup of your own) |
| `DOCS_BACKUP_DIR` / `DOCS_EXPORT_DIR` / `DOCS_IMPORT_DIR` / `RCLONE_CONFIG` | Compose: `/backups` / `/export` / `/import` / `/data/rclone.conf` | the same folders inside the container; rclone's configuration |

**Container limits**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_MEM_LIMIT` / `DOCS_PIDS_LIMIT` / `DOCS_TMP_SIZE` | `4g` / `512` / `1g` | the docs container |
| `DOCS_INTAKE_MEM_LIMIT` / `DOCS_INTAKE_PIDS_LIMIT` / `DOCS_INTAKE_TMP_SIZE` | `768m` / `64` / `512m` | the intake port |
| `DOCS_MX_MEM_LIMIT` / `DOCS_MX_PIDS_LIMIT` / `DOCS_MX_TMP_SIZE` | `512m` / `64` / `128m` | the mail receiver |
| `DOCS_RENDER_MEM_LIMIT` / `DOCS_RENDER_PIDS_LIMIT` / `DOCS_RENDER_TMP_SIZE` / `DOCS_RENDER_API_TIMEOUT` | `2g` / `1024` / `512m` / `60s` | the PDF renderer (Gotenberg) |
| `DOCS_TODO_MEM_LIMIT` / `DOCS_TODO_PIDS_LIMIT` / `DOCS_TODO_TMP_SIZE` | `512m` / `256` / `64m` | OpenTodo |

**Suite, image and desktop app**

| Variable | Default | Meaning |
|---|---|---|
| `DOCS_ASSISTANT_URL` | – | the chat Krischan: shown in the app when set |
| `DOCS_DATA_DIR` / `DOCS_STORAGE_DIR` / `DOCS_WEB_DIR` | Compose: `/data` / `/data/files` / `/app/web` | data folder, originals, the built web app |
| `FORWARDED_ALLOW_IPS` | Compose: `DOCS_TRUSTED_PROXIES` | uvicorn's list of proxies (intake: the two proxies in `edge`) |
| `DOCS_REQUIRE_TOKEN` / `DOCS_SERVICE_TOKEN` | desktop app | "only this computer": every request needs the per-install token |
| `DOCS_AI_TOKEN` | desktop app (works wherever set) | the token for AI tools: valid only on `/mcp`, as the first administrator with agent rules (`propose` tools become proposals, other writes run directly, people-only tools refused); refused on REST |
| `DOCS_FONTS_DIR` / `DOCS_FONTS_URL` | `<data>/fonts` / the pinned Noto CJK release | where the fonts for Chinese and Japanese PDFs are kept / your own mirror (https) |
| `DOCS_LOCAL_APP` | desktop app | `desktop`: the app's own Docs (no Compose AI presets) |
| `DOCS_DESKTOP_MIN_VERSION` | – | the oldest desktop app this Docs works with (`0.2.0`): connected older apps show "The server expects at least version …" with their update action (in `/api/v1/device/me`); not a version: ignored |
| `DOCS_DESKTOP_SERVER_DIR` | – | desktop development: where the app finds its bundled server |

## Compose profiles

`COMPOSE_PROFILES` (comma-separated) switches the optional services on. Without a profile only `docs` and the one-shot
`tessdata-fetch` run.

| Profile | Services | What for | Needs in `.env` |
|---|---|---|---|
| – (always) | `docs`, `tessdata-fetch` | the app; more Tesseract languages into the volume `tessdata` | – |
| `postgres` | `db` (PostgreSQL 19) | several people, groups, large collections | `DOCS_DB_PASSWORD`, `DOCS_DATABASE_URL` |
| `ai` | `llm` (Qwen3.5 4B), `embed` (Qwen3-Embedding 0.6B) | suggestions, questions, replies, semantic search – local, CPU | `DOCS_LLM_URL=http://llm:8080`, `DOCS_EMBED_URL=http://embed:8080` |
| `ocr-ai` | `ocr-fetch`, `ocr` (OvisOCR2) | AI reader for difficult scans, in the internal sandbox network | `DOCS_OCR_URL=http://ocr:8080` |
| `sandbox` | `sandbox` | check and read every file from outside without internet | `DOCS_SANDBOX_URL`, `DOCS_SANDBOX_TOKEN` |
| `clamav` | `clamav`, `clamav-update` | virus scan (GPL, own container) | `DOCS_CLAMAV_HOST=clamav` |
| `render` | `gotenberg` (Gotenberg 8, MIT) | web pages and Office files as PDF, in the internal network `render` without internet | `DOCS_RENDER_URL=http://gotenberg:3000` |
| `intake` | `intake` | intake port: scans and files with a personal code, nothing to see | `DOCS_INBOX_TOKEN`, `DOCS_INTAKE_URL` |
| `mx` | `mx` | own mail receiver on port 25 | `DOCS_INBOX_TOKEN`, `DOCS_INBOX_DOMAIN` |
| `opentodo` | `opentodo-init`, `opentodo` (official OpenTodo image, AGPL-3.0, unchanged) | tasks and notes from documents; internal network `todo` to Docs, its own subdomain or LAN port | `DOCS_OPENTODO_URL=http://opentodo:8080`, `DOCS_OPENTODO_PUBLIC_URL`, `DOCS_TODO_SITE` or `DOCS_TODO_BIND` |
| `caddy` | `caddy` | reverse proxy: home-network site, public intake, OpenTodo, public app behind forward auth | `DOCS_LAN_*`, `DOCS_PUBLIC_SITE`, `DOCS_INTAKE_SITE`, `DOCS_TODO_SITE`, `DOCS_FORWARD_AUTH` |
| `npm` | `npm` | Nginx Proxy Manager instead of Caddy (set up in its web UI) | `DOCS_PROXY_BIND`, `DOCS_NPM_ADMIN_BIND` |
| `authelia` | `authelia-init`, `authelia` | sign-in with second factor in front of the public app | `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PROXY_SECRET`, `DOCS_AUTH_HOST`, `DOCS_AUTH_DOMAIN` |
| `agent` | `agent` (image tag `-agent`) | the agent with your subscription in its own container | `DOCS_LLM_PROTOCOL=agent` or Administration › AI |

## Code layout

| Folder | What |
|---|---|
| `backend/app/` | the server (Python 3.15, FastAPI, SQLAlchemy; SQLite or PostgreSQL) – modules below |
| `backend/tests/` | pytest suite (SQLite by default, PostgreSQL with `DOCS_TEST_DATABASE_URL`), learning corpus |
| `frontend/` | the web app (React, Vite, TypeScript, PWA): `src/pages`, `src/components`, `src/locales/<lang>.json`, `src/help/<lang>/*.md`, `src/demo` (demo without a server), `e2e/` |
| `tools/` | the folder script: `docs-send.bat` (Windows, cmd and curl.exe only, CRLF) and `docs-send.sh` (Linux, macOS, POSIX sh and curl); the settings page offers both with the person's link filled in |
| `desktop/` | the desktop app (Tauri 2, Rust in `src-tauri/`, its UI in `ui/`, `scripts/build_server.py` for the bundled Docs) |
| `caddy/`, `npm/`, `authelia/` | proxy sites and snippets, Authelia's configuration – filled from `.env` |
| `examples/` | ready env files per setup |
| `scripts/` | licence check, `THIRD_PARTY_NOTICES`, desktop crate licences, bank directory |
| `docs/` | decisions, ideas, diagrams, screenshots |

Modules of `backend/app` (every feature is a command in `commands.py`; REST and MCP are generated from it):

| Module | What |
|---|---|
| `main.py` | FastAPI app: REST, MCP, health, the web UI, the internal Unix-socket listeners, background jobs |
| `commands.py` | the command registry (rights per command); REST routes and MCP tools are generated from it |
| `api.py` | assembles the HTTP routes: one typed route per command plus the routers below; `NOT_COMMANDS` lists every route that is not a command, and why |
| `api_auth.py` | sign-in and sign-out (cookie routes); password change and reset, sign-in service messages, the desktop app's local ticket (commands) |
| `api_documents.py` | routes that carry files: upload, capture, content, previews, ZIP export, labels |
| `api_devices.py` | the desktop app: claim and upload (routes), who it is and disconnect (commands) |
| `api_intake.py` | intake port and mail receiver routes (internal listener; token plus personal code) |
| `mcp_server.py` | MCP at `/mcp` (Streamable HTTP): every command a tool, agents with the asking person's rights; the agent skill as resources and prompt |
| `skill.py`, `skill_files.py` | the agent skill (`skills/docs`): the command `agent.skill`, the ZIP; finding its files (also in the agent image) |
| `schemas.py` | input and output models of the commands (OpenAPI and MCP schemas) |
| `config.py` | settings from the environment |
| `db.py` | database (SQLite or PostgreSQL), schema versions and migrations |
| `models.py` | the data model |
| `auth.py` | people, spaces, memberships, groups, sessions, tokens, the rights checks |
| `oidc.py` | sign-in with OpenID Connect: the way there and back, the checks, connected accounts |
| `authelia.py` | Authelia's user file written from Docs, its messages read |
| `tokens.py` | signed tokens in links (calendar, reminder buttons, confirmations) |
| `apps.py` | service tokens and links of other apps: Administration › Apps, `DOCS_APP_TOKENS`, the commands a token may run, the app's space, setting and removing an app's link |
| `applink.py` | the app link: each app's address and can-read token (environment or Administration › Apps), asking the owning app whether a person may read a record (can-read, cache, fail closed), the clean-up of unbound documents |
| `opentodo.py`, `todos.py` | OpenTodo: its HTTP API as Docs uses it (address rules, signature); the connection per person, tasks and notes on documents, search, refresh, the webhook receiver, the workflow action |
| `inspection.py`, `einvoice.py` | `file.inspect` (check and read without storing); the e-invoice adapter (UBL, CII, ZUGFeRD/Factur-X) |
| `devices.py` | connected desktop apps and their device tokens (with the read scope of the archive as a drive) |
| `drive.py` | the archive as a drive: the virtual folder tree (tags with drill-down, correspondents, types, years), Windows-safe names, the change token |
| `i18n.py` | server texts by Accept-Language (English, German) |
| `filing.py` | storing files as documents: checks, quarantine, originals, text, suggestions, shared-inbox recipient |
| `filecheck.py` | whole-file checks (type against name, active PDF content, macros, archives) |
| `sandbox.py` | client of the sandbox container; without one, reading in a child process with limits |
| `render.py` | client of the PDF renderer (Gotenberg, profile `render`): web pages and Office files as PDF, the protocol subset another renderer can answer |
| `sandbox_server.py` | the sandbox server: checks and reads files in its own container; its child processes with limits (`reader_warmup.py` prepares their fork server) |
| `quarantine.py` | the quarantine: list, release, discard (agents only propose) |
| `storage.py` | file storage (a folder); the only place where files are encrypted and decrypted |
| `filecrypt.py` | the encrypted form of a stored file and its keys (`DOCS_FILES_KEY`, `files.key`) |
| `fileencryption.py` | file encryption: the switch, turning existing files over in the background (`file_encryption.*`) |
| `reading.py` | files to text: text layer, Tesseract (language per document), AI reader; locked PDFs and their unlocked copy |
| `mailtext.py`, `cfb.py` | mails to text and a readable view: `.eml` (Python's `email`), Outlook `.msg` (a small compound-file reader after MS-CFB/MS-OXMSG) |
| `officetext.py` | Office files to text: docx, xlsx, pptx, odt, ods, odp (zipfile, XML without DTDs, size limits) |
| `safexml.py` | XML from outside without a DTD in any encoding, elements capped (Office, e-invoices, bank files, WebDAV) |
| `pdflock.py` | password-protected PDFs: `document.unlock`, the machine-made unlocked copy (kept, backed up), remembered passwords (encrypted, `pdf_password.*`, automatic opening) |
| `dates.py` | dates in a text without AI: seven languages, the country's order, the letter date before other dates |
| `tessdata.py` | Tesseract languages: `tessdata-fetch` and Administration |
| `suggest.py` | suggestions: rules, learned words, optional language model; found or check, and why |
| `learned.py` | what Docs learned, visible and correctable (Settings › Learned) |
| `masterdata.py` | tags, correspondents, document types and their matching |
| `documents.py` | document commands: list, search, show, change, file, tag, trash, move |
| `views.py` | saved views, tasks, ZIP export, system overview |
| `updates.py` | safe updates: the backup before the schema steps, the last update, "What's new" |
| `sendmail.py` | "Send by mail" by hand (`document.send_mail`) |
| `search.py` | full text: SQLite FTS5, PostgreSQL maintained tsvector with GIN index and unaccent; one query syntax, snippets |
| `searchterms.py` | search help: similar words (umlauts, stems, synonyms, compounds), AI terms, prefixes as filters, count questions, `search.terms` |
| `refs.py` | links by cited reference numbers: own numbers (`doc_number`), citations, suggestions (`link_suggestion`), the background job |
| `dav.py` / `api_dav.py` | WebDAV intake: the protocol subset, app password and state; its routes and the commands of Settings › Sources |
| `semantic.py` | semantic search with embeddings |
| `questions.py` | questions with an answer and cited sources |
| `doc_ask.py` | questions about one document or a selection with follow-ups: passages, budget, cited pages |
| `aifields.py` | the AI's proposals for custom fields (checked by type, never written; examples from the space) |
| `ai_hints.py` | hints to the AI per space or document type, used in every prompt about a document |
| `deadlines.py` | deadlines and appointments found in documents: rules (`dates.deadlines`), the model on request, reminders, calendar, backfill |
| `ai.py` | the AI jobs and their services (Administration › AI over the environment) |
| `agent.py` | the agent with a subscription (ACP): sessions, restrictions, warnings |
| `agent_proc.py` | the fixed agent commands and how they start (shared by Docs and the relay) |
| `agent_relay.py` | the relay in the agent container (relay socket, MCP pass-through) |
| `proposals.py` | proposals of agents, decided by a person |
| `auditlog.py` | the hash-chained audit log |
| `batch.py` | batch editing: `document.batch` with preview, run (in the background above 200 documents) and undo, `workflow.apply_existing` |
| `integrity.py` | integrity runs: originals, log chain, backups |
| `backup.py` | readable backup sets and restore |
| `backup_opentodo.py` | OpenTodo's data in a backup set (profile `opentodo`): online SQLite copy from its read-only volume, packed in OpenTodo's own backup format |
| `backup_plan.py` | scheduled backups and targets (folder, WebDAV, rclone) |
| `backup_tables.py` | every table with user data in `data/<table>.json` |
| `schedule.py` | time slots of a rhythm (backups, integrity runs) |
| `importer.py` | import from Paperless-ngx, Papra and Docs backup sets |
| `sources.py` | folder sources: consume folders, WebDAV, Microsoft 365 |
| `m365.py` | OneDrive and SharePoint over Microsoft Graph (device code, delta queries) |
| `m365_mail.py` | Outlook mail over Microsoft Graph (categories as tags) |
| `webdav.py` | a small WebDAV client |
| `mail.py` | IMAP mailboxes |
| `inbox.py` | mail-in addresses, own and allowed senders, `@name`/`#tag`/`#mail`/`#Name=Value` markers |
| `mailparts.py` | one mail as documents: the mail and its attachments as one linked group, an original forwarded as an attachment |
| `mx_server.py` | the own mail receiver (profile `mx`) |
| `intake_server.py` | the intake port (profile `intake`) |
| `routing.py` | shared inbox of a central scanner and personal drop folders |
| `sharing.py` | sharing from the phone: shared text becomes a note |
| `net.py` | outgoing requests: internal addresses only when allowed (SSRF) |
| `notify.py` | reminder channels and texts in the recipient's language |
| `reminders.py` | reminders on a document and the To field |
| `workflows.py` | the workflow toolbox (when, if, then; buttons) |
| `objects.py` | objects (property, vehicle, more kinds): their tag, the costs read from their documents, per year and category, CSV |
| `banking.py` | paying an invoice from the document: payee, IBAN check, GiroCode and Swiss QR-bill, bank code file |
| `bankfiles.py` | bank exchange files as documents: camt.053/052, MT940, CSV and pain.001 recognised and read as a table |
| `einvoice_docs.py` | e-invoices kept as documents: their data as found suggestions, the readable text of an XRechnung, `document.einvoice` |
| `bankcsv.py` | CSV statements: the layouts of common European exports, decimal sign and date format |
| `iban.py` | IBAN check for all IBAN countries, bank directory |
| `money.py` | currencies (ISO 4217) |
| `qrbill.py` | Swiss QR-bill: payload, picture, reading payment QR codes |
| `region.py` | country of the installation and its tax year |
| `paper.py` | paper originals: ASN number ranges (per space or box; also from a label's QR code), boxes, labels, destroy dates |
| `given.py` | what is given with a file (folder names of the folder script and the desktop app, `#Name=Value` mail markers): tags, correspondent, type, custom field values, one place for intake, device upload and mail |
| `fields.py` | typed custom fields per space: definitions, values (own table with typed columns), filters and sorting of `document.list` |
| `pdfforms.py`, `forms.py` | PDF forms: reading the AcroForm fields and writing a filled-in copy (reader process or sandbox); the commands that store it as the next version |
| `archivepdf.py`, `export_mirror.py` | the searchable archive copy (pages unchanged, Tesseract's invisible text layer); the export folder kept up to date |
| `pages.py` | pages without changing the original: rotation for display (and the orientation detection's proposal), split and merge into new documents of copied pages, separator sheets for batch scans |
| `duplicates.py` | possible duplicates: same correspondent, date and amount, or very similar text (MinHash signatures with LSH bands); "not a duplicate" |
| `incomplete.py` | incomplete scans: page fingerprints (text MinHash with its numbers, picture of pages without text), LSH bands, the pair, carrying over, undo, "not incomplete" |
| `reply.py` | replies to a letter: reading, questions, draft, PDF |

`backend/app/data/` holds the bank directory (`bank_directory.json.gz`).

## Development and tests

```sh
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt   # newest CPython (3.15)
.venv/bin/python -m pytest -q                      # all tests on SQLite
DOCS_TEST_DATABASE_URL=postgresql://user:pw@host[:port]/docstest .venv/bin/python -m pytest -q   # the same on PostgreSQL 19
.venv/bin/python -m pytest -q -m learning          # only the learning tests (accuracy table at the end)
.venv/bin/python -m pytest -q -m upgrade           # only the update test from a 0.1.0 database (tests/data/schema-0.1.0-*.sql)
ruff check app tests && .venv/bin/python -m mypy     # lint and type check (backend/mypy.ini)
.venv/bin/uvicorn app.main:create_app --factory --port 8765

cd frontend && npm ci && npm run dev               # http://localhost:5173, proxies /api to :8765
npm run check-i18n -- --strict                     # every language against English, no missing or unused keys
npm test && npm run lint && npx tsc -b             # unit tests (vitest), oxlint, type check
npm run build                                      # i18n + licence check, type check, production build (dist/)
VITE_DEMO=1 npx vite build --outDir dist-demo      # demo without a server, data in the browser (committed)
NODE_PATH=$(npm root -g) node e2e/share.e2e.mjs    # Android sharing end to end (Playwright; setup in the file's header)
NODE_PATH=$(npm root -g) node e2e/objects.e2e.mjs  # objects, bank files as tables, payment code (same setup)
NODE_PATH=$(npm root -g) node e2e/review4.e2e.mjs  # upload target, Sources at 320 px, share dialog, back button
NODE_PATH=$(npm root -g) node e2e/batch.e2e.mjs    # batch editing: tick, preview, run, undo, phone, workflow, agent proposal (AI_TOKEN)
NODE_PATH=$(npm root -g) node e2e/phone.e2e.mjs    # phone by touch: Stack as fixed screen, buttons, speed (CPU 4×, slow 4G), tags, 44 px
NODE_PATH=$(npm root -g) node e2e/recognition.e2e.mjs  # a mail as text (nothing from outside), a locked PDF opened, its password remembered for the space (next one opens by itself), a letter's date
NODE_PATH=$(npm root -g) node e2e/pages.e2e.mjs    # pages: turn (OSD proposal), split, drag and arrange, merge (page by page, originals taken), download as shown, form filling, possible duplicates, separator and ASN sheets, export folder; desktop, Pixel 7, 390 px (needs DOCS_OCR=tesseract)
NODE_PATH=$(npm root -g) node e2e/incomplete.e2e.mjs  # incomplete scans: hint on the document page and the Stack, carry over and trash, Undo, filter; desktop, Pixel 7
NODE_PATH=$(npm root -g) node e2e/ai-doc.e2e.mjs   # AI at the document with a fake model it serves itself: fields "AI may suggest", AI hints, deadlines and "Create reminder", Ask with follow-up, ask a selection, backfill, phone
NODE_PATH=$(npm root -g) node e2e/updates.e2e.mjs  # what's new once, versions, send by mail, "changed" trigger, no history swipe on the Stack (touch)
NODE_PATH=$(npm root -g) node e2e/stats.e2e.mjs    # statistics: links filter the list, tables, 360 px and Pixel 7, more colour (persists, contrast)
NODE_PATH=$(npm root -g) node e2e/search.e2e.mjs  # search hits marked in the list and in a document's text (desktop, phone)
NODE_PATH=$(npm root -g) node e2e/fields.e2e.mjs  # custom fields, more filters, a saved view, a batch setting a field, ASN number ranges; phone
NODE_PATH=$(npm root -g) node e2e/views.e2e.mjs   # saved views: new view tile, rename, change filters, copy a built-in view as a template; phone
NODE_PATH=$(npm root -g) node e2e/tags.e2e.mjs    # tag tree: parent in Settings › Filing, collapse remembered, a parent's filter finds its sub-tags, delete moves them up; phone
NODE_PATH=$(npm root -g) node e2e/receipts.e2e.mjs  # receipts by QR code: a link shown and fetched only on the click, an internal one not; a TSE code's values, stored and taken over; phone
NODE_PATH=$(npm root -g) node e2e/stack-assign.e2e.mjs  # Stack: empty tiles (+ Correspondent), Space moves with Undo, Object sets its tag; phone sheet
NODE_PATH=$(npm root -g) node e2e/opentodo.e2e.mjs  # OpenTodo with a fake server: connect, create from a document, webhook done, link, batch; phone (Docs with DOCS_ALLOW_INTERNAL_HOSTS=127.0.0.1)
NODE_PATH=$(npm root -g) node ../site/test/configurator.e2e.mjs  # the configurator and the homepage (README › Homepage and configurator)
cd ../backend && .venv/bin/python scripts/bench_large.py --url sqlite:////tmp/bench.sqlite3 --docs 50000   # load test (README › Performance)

cd desktop/src-tauri && cargo test                 # desktop app unit tests
```

**PostgreSQL in tests:** the PostgreSQL run uses PostgreSQL 19, the newest major (the same as the Compose service
`db`), never an older one. The test database must be UTF-8 (`createdb -E UTF8 -O user docstest`) and owned by the
test role: every test recreates its schema `public`. Leave out `:port` for 5432.

**Learning tests:** `tests/test_learning.py` runs with every `pytest` (marker `learning`) on a synthetic corpus
(`tests/learning_corpus.py`: letters, invoices, a payment reminder and a credit note of ten invented senders to two people, an entity and a group
space). It checks with fixed thresholds that tag, correspondent and document-type suggestions get better after three
corrections and never leak into another space, that the shared inbox learns recipients only from the recipient's
address block and decides alone only after two identical assignments, that the cost categories of objects are learned
per space from confirmed costs and never leak into another space, and that mail markers teach nothing; deleting an
entry on Settings › Learned must remove its effect. Without AI (one variant with a fake model). The accuracy table is
printed at the end of the run. Make it part of every review and final test.

**Rules for changes:** every new command declares its rights in the registry (`admin`, `people_only`, `shared`, space
checks), and every new endpoint gets tests including "a second person must not". UI strings only through
`src/locales/*.json`; help in all seven languages. Server texts follow Accept-Language (`backend/app/i18n.py`);
texts sent to a person (reminders, notes) use their own language (`notify.TEXTS`).

**Database schema:** `backend/app/db.py` keeps a version table (`schema_migration`). Version 1 is the baseline of
0.1.0; new tables and new nullable columns are added on start, everything else is a numbered step appended to
`MIGRATIONS` (runs once, in order, in one transaction) with a test on SQLite and PostgreSQL. Step 2 (2026-12-12)
exports the rows of the removed contract and account tables to `removed-contracts-accounts-<date>.json` and drops them.
Step 3 adds the index of the ERP link. Step 4 (2026-12-13) makes the single ASN range the default number range: the
ASN is unique within its range (`uq_document_asn` on `asn_range_id, asn`); SQLite keeps the old unique column as an
empty `asn_v1`, since dropping a column's UNIQUE would mean copying the whole table outside a transaction (indexes on
`asn` are made again on the new column). Step 5 sets up the full text on PostgreSQL (tsvector column, GIN index,
`unaccent`; the entries are written afterwards in chunks of 500 in the background, only into rows still without one;
a document's body is cut to fit the tsvector limit of 1 MB of distinct words, a document PostgreSQL still refuses
gets its title's entry and a warning, and a failing backfill never stops the start) and SQLite's FTS key table, step 6
adds the indexes of the load test (see [Performance](#performance)) – after step 4, so none of them follows the old
`asn` column. Step 7 adds the OpenTodo links; step 8 (2026-12-20) widens who set a tag (`document_tag.source`) to 20
characters on PostgreSQL, so a tag set by any app records the app's name ([App link](#app-link)).

**Languages:** one JSON file per language in `frontend/src/locales/`, help as Markdown in
`frontend/src/help/<language>/` – a new language is a new file (Help › Languages).

**Licences:** `npm run licenses` (also part of `npm run build`) checks the web app's production packages,
`backend/.venv/bin/python scripts/check_licenses.py` the server's Python packages – both fail on anything outside the
allowed list; the image build and the publish workflow run both. After a dependency changes,
`backend/.venv/bin/python scripts/third_party_notices.py` writes [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES) anew
(`--check` tells whether it is up to date). The image build generates the notices for exactly the packages it
installs; the publish workflow only warns. Desktop crates: `python3 scripts/desktop_licenses.py`.

Decisions and ideas: [`docs/decisions.md`](docs/decisions.md), [`docs/ideas.md`](docs/ideas.md).

## Performance

Measured with `backend/scripts/bench_large.py` (synthetic documents with letter-sized texts, 60 tags, 1,500
correspondents, four spaces, 3 % trash, 5 % ERP documents; reads through the HTTP API in-process, 15 runs after a
warm-up; 4 vCPU, PostgreSQL 19 on the same machine, driver pg8000 over TLS). 200,000 documents, milliseconds, p50 / p95,
before → after (paperless comparison #1 and #2, 2026-12-13):

| Read | PostgreSQL before | PostgreSQL after | SQLite before | SQLite after |
|---|---|---|---|---|
| List, default (60 newest) | 320 / 326 | 30 / 35 | 827 / 843 | 35 / 39 |
| List, page 50 · tag · correspondent | 322 · 228 · 280 | 38 · 74 · 30 | 1,267 · 1,723 · 513 | 56 · 57 · 20 |
| List, sorted by date · due date · trash | 312 · 314 · 198 | 31 · 33 · 23 | 559 · 636 · 511 | 36 · 36 · 13 |
| Stack (500) | 758 / 800 | 106 / 243 | 531 / 553 | 40 / 45 |
| Search, common word · two words | 638 · 477 | 96 · 95 | 117 · 115 | 320 · 323 |
| Search, rare word | 20,409 | 20 | 13 | 12 |
| Search, phrase · prefix · word plus tag | 385 · 1,114 · 407 | 73 · 199 · 101 | 241 · 71 · 82 | 365 · 217 · 288 |
| Search as a person with two of four spaces (rare word) | 18,862 | 26 | 12 | 11 |
| Views with counts · info · tasks | 1,395 · 567 · 743 | 283 · 84 · 186 | 5,975 · 2,245 · 1,442 | 136 · 68 · 90 |
| Tags · correspondents (with counts) | 165 · 119 | 101 · 60 | 695 · 273 | 408 · 476 |
| Document history · change a title (index update) | 166 · 61 | 19 · 30 | 563 · 389 | 8 · 13 |
| Batch preview (5,000) | 118 | 24 | 313 | 28 |
| Learned page (cold; 1,500 correspondents) | – | 5,616 | – (350,648 with 50,000) | 3,328 |
| Objects (an object with 3,600 documents) | 1,629 | 655 | 1,456 | 421 |
| Start-up | 2,483 | 1,481 | 1,928 | 1,148 |

On PostgreSQL every list and search stays under 300 ms (p95) at 200,000 documents. The SQLite "before" search was quick
because it ranked the 500 best hits of all spaces and filtered the person's afterwards (and could miss their own); it
now ranks among what the list may show and pays for it with a common word (about 0.3 s at 200,000 – SQLite is meant for
small installations). Not reached: the Learned page (it reads the texts of the 2,000 newest documents per space; it no
longer grows with the collection), facet counts on SQLite (they count every document) and an object with thousands of
documents. Schema steps 5 and 6 took 5.5 s on PostgreSQL and 12.5 s on SQLite; the PostgreSQL full-text entries of
200,000 documents were then written in the background in 411 s (until then those documents are not found).

The statistics (`stats.overview`, 2026-12-28) scan the documents a few times in GROUP BY queries: 200,000 documents on
PostgreSQL take about 1.2 s for all years and 0.5 s for one year of one space (the tag counts and the amounts take a
quarter of a second each). An answer that took longer than 0.3 s is kept for a minute per person, rights and filters,
the storage per space for five minutes; a small archive is always counted afresh.

Similar words in the search (2026-12-28, on by default; 30,000 documents on SQLite, p50 ms, without → with): common
word 84 → 81, two words 107 → 55, word plus tag 93 → 50, phrase 98 → 88. The ranked query with its alternatives costs
about the same; the snippets of such a search are cut by Docs from the page's texts, because FTS5's `snippet()`
evaluated every prefix alternative again per row (0.5 s for a page of 60).
With 200,000 documents on PostgreSQL 19 (2026-12-28, similar words on; p50 / p95 ms): common word 135 / 299, two words
135 / 167, prefix 213 / 224, phrase 81 / 94, rare word 25 / 32, word plus tag 117 / 122.

With the custom fields, number ranges, duplicate and incomplete-scan hints of the other branches merged in (50,000
documents, p50 ms, SQLite / PostgreSQL): list filtered by possible duplicates 55 / 178, incomplete scans 52 / 98, a
custom field = value 12 / 23, an amount in a custom field > 500 EUR 40 / 72, sorted by a custom field 180 / 121, a
date and amount range 47 / 58, tags any + none 35 / 57; the search for a custom field value 8 / 19. The default list
costs 2 / 9 ms more than without them (custom field values and ASN labels of a page: one query each), the stack of
500 9 / 97 ms (each summary carries rotation, ASN label and custom fields).

What made the difference: the indexes of schema step 6 (most hold every column a count needs: SQLite keeps the text
inside the row, so reading rows was the slow part), the GIN index and ranking among the newest 2,000 hits on
PostgreSQL, a list page that loads no texts and its tags in one query, filters that start from the tag, few matches
fetched by id first, and the suggestion pool reading its sample in three queries instead of one per correspondent.

## Versions, images and releases

[Semantic versions](CHANGELOG.md): the Git tag `v0.1.0`, the image tag `0.1.0`, the number in
`backend/app/__init__.py` and `frontend/package.json`. Nothing is built automatically on a push:

- **Images** – *Actions › Publish image* ([`publish-image.yml`](.github/workflows/publish-image.yml)), by hand only,
  with the version as input; checks the licences first, then builds for amd64 and arm64 and pushes, never as
  `latest`:

  ```
  ghcr.io/qwertz098/docs-api:0.1.0         # the app (API, MCP, web UI, intake, mx, sandbox, tessdata-fetch)
  ghcr.io/qwertz098/docs-api:0.1.0-agent   # the agent container (profile agent): relay and Node.js
  ```

  Use them with `REGISTRY=ghcr.io/qwertz098` and `TAG=0.1.0` in `.env` (`docker login ghcr.io` while the package is
  private); without them, `docker compose up` builds the image locally.
- **Desktop installers** – *Actions › Desktop app* ([`desktop.yml`](.github/workflows/desktop.yml)), by hand only
  (no tag trigger); with the input *draft_release* it also makes a **draft** release `v<version>` that a person
  publishes: Windows x64 (`.exe`), Linux x64 and arm64 (`.deb`, `.rpm`), macOS on Apple silicon (`.dmg`, no Intel Macs), and
  `latest.json` for the apps' update check (with signed update files when the updater key pair is set, see
  [Desktop app](#desktop-app)). There
  is no AppImage: the Linux packages depend on the system's WebKitGTK and GTK (LGPL-2.1-or-later), which are not
  bundled. They are built on Ubuntu 26.04 LTS (hosted runners `ubuntu-26.04` and `ubuntu-26.04-arm`) and need
  **Ubuntu 26.04 or a distribution with at least glibc 2.43 and WebKitGTK 2.52 (API 4.1)**; Debian 12/13 and Ubuntu
  22.04/24.04 are too old. Every download of the build is pinned (actions by commit, Rust 1.100.1,
  python-build-standalone 20261211 with CPython 3.15.3 – the `install_only_stripped` archives, without debug symbols –,
  the Tesseract installer and tessdata 4.1.0 with SHA-256), always to the newest release. The
  installers are not signed yet: Windows SmartScreen asks
  once (*More info › Run anyway*); on macOS open the app the first time with right-click › *Open* (or *System Settings
  › Privacy & Security › Open anyway*). Signing needs a code-signing certificate and an Apple developer account (slots
  described in the workflow).

A release: version number in both files and `CHANGELOG.md`, tests (SQLite and PostgreSQL), `npm run build`, demo
build, then the tag, *Publish image* with the version, and the desktop draft checked and published.

## Homepage and configurator

`site/` holds the homepage ([qwertz098.github.io/Docs](https://qwertz098.github.io/Docs/), GitHub Pages) and the **configurator**, which the site reaches from its Install page: one HTML file that puts the `.env` together in
the browser – every service and setting explained, secrets rolled there, nothing sent anywhere – and names the commands
to run. It writes only the `.env`; `compose.yaml` stays the one file for every setup (linked and copied unchanged).

```sh
python3 scripts/build_site.py                      # → site/dist/ (homepage, demo, configurator); not committed
python3 -m http.server -d site/dist 8000           # look at it: http://127.0.0.1:8000/
NODE_PATH=$(npm root -g) node site/test/configurator.e2e.mjs   # Playwright: shortcuts = examples/*.env, import, clipboard, 360 px, no outside request
```

- **The single file:** `site/dist/configurator.html` has everything inlined and works offline, opened from disk. Get it
  from the build above, from the artifact *configurator* of the *Homepage* workflow, or save it from the homepage.
- **One source:** `site/options.json` lists every offered setting (type, default, when it applies, German and English
  text) and every profile (services, ports, cost, conflicts, the files it mounts); a profile and the options that are a
  real choice also carry a `guide` (when to use it, when not, what it costs, what it needs), shown folded under the help
  text; variables that are not offered are
  listed there with the reason. `backend/tests/test_site_options.py` fails when a variable in `compose.yaml`,
  `.env.example`, `examples/`, the code or the configuration table is missing there, when a profile differs from
  `compose.yaml`, or when an option names a variable that does not exist. A new setting or profile needs only an entry
  there. The shortcuts are `examples/*.env`, read at build time.
- **Publishing** (by hand, like the other workflows): once, *Settings › Pages › Build and deployment › Source: GitHub
  Actions*; then *Actions › Homepage › Run workflow* (the workflow has to be on `main`). The pages load nothing from other
  hosts (no fonts, CDNs or trackers; a Content-Security-Policy says so too) and link only to this repository.

## Screenshots

All in [`docs/screenshots/`](docs/screenshots), taken from the demo build (`dist-demo`, data in the browser) at device
scale 2 with the same German example content and the English UI: `stack` (with *Why these suggestions?*),
`documents`, `question`, `document` (space, payment, reply), `viewer`, `objects`, `object`, `bank-file`,
`workflows`, `scan`, `help`, `phones`, `settings-signin`, `settings-learned`, `settings-sources` (shared inbox,
OneDrive, Outlook), `settings-desktop`, `settings-backup`, `settings-import`, `backup-index`, and from `frontend/e2e/screenshots.mjs`
`pages-arrange`, `merge-pages`, `form-fill`, `pages-phone`, `export-folder`, `asn-sheets`. Retake the ones whose UI
changed, under the same names.

## Part of 2K Werkbank

Docs runs on its own; no other part is needed. It is also the document store of **2K Werkbank**, a suite by Kristian
Krause for small engineering businesses: ERP, Plan, Risk, Manual, Time, Parts, the Assistant and the Hub (sign-in and
the address book of the apps).

With the ERP (`DOCS_APP_ERP_URL`), invoices, delivery notes and the documents of articles and projects are filed in Docs;
the ERP keeps a reference and a preview, Docs holds the file (versions, security check, text, retention). The apps talk
to each other directly; the Hub is optional. The chat Krischan (`DOCS_ASSISTANT_URL`) reaches Docs only through MCP
with the person's token. 2K Werkbank's other parts are distributed as ready programs and are not open source.

## License

Apache-2.0 – see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Every third-party component that ships with Docs – the
Python packages, the web app's packages, the desktop app's crates, and in the image Debian, Python, Tesseract and
rclone – is listed with its licence, copyright line and licence text in [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES);
the image carries all three files in `/usr/share/doc/docs/`. Dependencies are limited to MIT, Apache-2.0, BSD, ISC and
Zlib, with the exceptions decided by Kristian (MPL-2.0 when used unmodified, e.g. certifi; PSF-2.0, MIT-0, 0BSD,
CC0-1.0; Pillow under MIT-CMU; in bundled libraries FreeType, ICU, IJG, libtiff and the GCC runtime exception; the
Noto Sans CJK fonts under OFL-1.1, loaded on demand for Chinese and Japanese PDFs). The Windows desktop installer
carries Tesseract as a separate program with LGPL/GPL-2 libraries (sources named in `THIRD_PARTY_NOTICES`).
ClamAV (GPL) runs only as its own container; Authelia is Apache-2.0. Gotenberg (MIT, profile `render`) also runs only
as its own container from its own image; the Chromium and LibreOffice inside it are separate programs that Docs talks
to over HTTP and does not ship. OpenTodo (AGPL-3.0, profile `opentodo`) runs the same way: its publisher's unchanged
image as its own container, reached by Docs only over its HTTP API; no code of it is in Docs.
