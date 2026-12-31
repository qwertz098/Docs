# Changelog

Semantic versions: `MAJOR.MINOR.PATCH`; Git tag `vX.Y.Z`, image tag `X.Y.Z` (never `latest`).

## Unreleased – after 0.1.0

- **Sign-in with OpenID Connect**, off by default (`DOCS_OIDC_ISSUER`): a button on the login card for Pocket ID,
  Authentik or a company account, without a proxy in front; login card and Authelia keep working. People connect their
  account in Settings › General with their Docs password; unknown people get an account only with
  `DOCS_OIDC_AUTOCREATE=1`. Recognised by issuer and `sub`, never by mail address or login. Groups and administrators as
  with `DOCS_AUTH_PROXY=external`, checked at every sign-in; such a session lasts 12 hours (`DOCS_OIDC_SESSION_HOURS`).

## 0.1.0 – not tagged yet

First release: everything planned up to 0.2 is in it (owner, 2026-12-11: „Nein wir machen kein Release bevor nicht
alles umgesetzt ist. Alles umsetzen bitte“). Native phone apps come later.

### Found by walking through Docs like a person (owner, 2026-12-28: „alles testen, Layout prüfen, keine Überlappungen“)

- Only the newest note shows, on the stack over the page picture: filing quickly had piled them up over the values.
- **One layout for the whole app** (owner, 2026-12-30: „Übles layout“; „konsequent Layouts optimieren“, app-wide): on
  phone and tablet the buttons of a row are equally wide, short fields share a line, long ones take it, × stays beside its
  field; the title, the page's main action and the help stand in one line everywhere. Settings › General is a list with
  the choices on one edge; long rows (tags, correspondents, custom fields) are one line each and open with ✎; saved views
  are two in a row; the document's main action comes first and the bin last; bars in the statistics carry their name
  above them. Mended on the way: the hint in *Pages* squeezed to a strip on the phone, the bin on a wide stack card
  without its symbol, the age of the stack drawn in a box of its own.
- A notice period whose word comes after the date is found („nicht bis zum 31.01.2027 kündigen“, „widersprechen“), and an
  IBAN that text recognition read with O for 0 (its check digits decide), so the payment code works.
- A file Docs already has is said by name with *Open*, not as an error with an id; *Ask AI* without an AI service says so.
- Tablet upright: the form no longer lies over the page. Values on the stack are read in full, the tag list is not cut off,
  the open settings tab is in view on the phone, *Upload* is on the empty stack, long task titles keep their room.
- Search field: the caret stays where you type after taking a suggestion. Statistics on a slow machine no longer say „no
  documents yet“ for a minute after the first upload. Two devices signing in at the same moment both get in.
- Desktop app: its own Docs starts on Windows; no build for Intel Macs any more (owner: „Intel Macs weglassen“).

### Bringing documents in

- **Photos of paper** (owner, 2026-12-28: „Blatt ein- oder zweimal gefaltet“, „Schatten rausgenommen, Kontrast erhöht und
  oder nachgeschärft“, „Die Ecken können ja ab gewisser Unsicherheit zur Korrektur durch user vorgeschlagen werden“): the
  sheet is found under hard shadows, on light tables and at any angle; folded and curled sheets are pulled flat along
  their edges; shadows and creases are taken out, print is sharpened, the page gets its true ratio back. Not sure of
  the edge: *Check corners* on that page. No sheet found: the whole picture, nothing cut off (before: 5 % all round).
  Several pages in one go (owner: „Multiple einfach handhaben inkl manuelle Korrektur“): each shows as soon as it is
  done, one button leads from one unclear page to the next, ‹ › through all, turning and ordering included.
  All on the device, no new dependency. On 48 computed photos 98.7 % of the words are readable (before: 54.9 %).
  After real photos (owner, 2026-12-30): the sheet is found by colour as well as by brightness, so a fold or glare on wood
  no longer passes for its edge; a full-page picture keeps its light and colours; print at a magazine's spine stays whole.
  All pages get one paper white, whatever the light of each photo (owner: „gleichen Farbton … um es konsistent zu
  halten“). A corner outside the photo is no obstacle: the frame reaches beyond the picture, what is missing stays white.
  Cut off, blurred or too dark: the page says so and *Retake photo* puts a new one in its place.
  Corners and camera use the whole screen, the controls are thin bars at its edge.
  The frame shows how a creased sheet bends; the points on its sides can be moved, added and removed by hand.
- **Series** (owner, 2026-12-30: „einfach hintereinander wegknipsen und automatisch nachbearbeiten und ablegen. Nur bei
  Problemen melden“): the camera takes a sheet by itself once it lies still and clear in sight; pages are worked on in the
  background and belong to one document until *Next document*, which files it. Only a page that is cut off, blurred, dark
  or unclear speaks up and holds its document back until it is taken again or kept.
- **Stack on the phone:** a button at the top right of the page switches between full width and full height (owner,
  2026-12-30); the choice is kept on the device.
- **Messages** (owner, 2026-12-30): *Undo* is an arrow symbol; on the phone they lie at the bottom within reach of the
  thumb, over the bottom bar and never over a page's own buttons, and let a little shine through. *Later* on the
  stack says nothing any more (Z still takes it back); quick clicking through the stack is not held up.
- **Swiping through the stack on the phone** (owner, 2026-12-30): left the next document, right the one before, from the
  first one the last one scanned; it decides nothing. **Series:** *Automatic* is in colour with a tick while on, plain when off.
- **Intake app:** it had lost the colour scheme (no borders, no dark mode, a see-through share dialog); it is back, also
  without network. A locked PDF on the stack says so and leads to its password field. AI hints fit on one line on the phone.
- **Scan page, tidied** (owner, 2026-12-30, on the phone: „Übles layout“): two large tiles, *Take photo* and *Series*, the
  other ways in equal tiles below; no drop field and no *Live camera* where one holds the camera in the hand.
- **WebDAV intake** (owner, 2026-12-28: „Einwurf per WebDAV“): a write-only folder per person for scanners, phone apps,
  Windows' *Map network drive*, macOS Finder and Linux file managers, at `/dav/` on Docs and on the intake port. HTTP
  Basic with a personal app password (Settings › Sources: make, show, renew, switch off; never readable by an agent);
  every file goes through the normal intake into the personal space, folders become tags or what the person's folder
  levels say (as the folder script). The listing shows only the person's own uploads of the last 10 minutes still on
  the stack; deleting one there moves it to the trash. Windows' and Finder's habits work (empty PUT first, PROPPATCH,
  LOCK, `._` files, *New folder* renamed, temporary names renamed when complete); size limit as every upload, requests
  and wrong passwords limited per address (`DOCS_DAV_PER_MINUTE`, `DOCS_DAV_SHOW_MINUTES`); Authelia's bypass rule for
  `/dav`. A minimal subset of RFC 4918 in FastAPI, no new dependency.
- **Tags per mailbox, condition "mailbox"** (owner, 2026-12-16: „z.b. gesendet vs. posteingang“): every IMAP and
  Outlook mailbox can give its documents fixed tags (Sent → outgoing); workflows can ask "mailbox is …". Workflows on
  "document comes in" run for mail once mailbox, tags and route are set.
- **Upload and scan:** upload and drag & drop, "Open with › Docs" on the PC; phone scan with corner detection,
  straightening, filters and several pages to one PDF, the pixel work in a Web Worker (browsers without
  OffscreenCanvas run the same code on the main thread). Scans that cannot be sent wait on the device (retry, save as
  PDF, delete). The upload takes an optional title and tags.
- **Intake link:** a personal link with its own small app (scan and send, nothing else), also without network; the
  intake port is the only part that has to face the internet and holds no data.
- **Folder script:** `tools/docs-send.bat` (Windows, only cmd and curl.exe) and `tools/docs-send.sh` (Linux, macOS)
  send the current folder to the personal intake link (home network or internet), or to Docs itself without sign-in;
  Settings › Sources offers both with the link filled in. Sub-folders become tags; `--levels` maps each folder level to
  a tag, the correspondent, the document type or a custom field (`--levels korrespondent,feld:Jahr`:
  `Stadtwerke/2026/rechnung.pdf` gets the correspondent Stadtwerke and Jahr 2026), deeper levels are tags; `-t` adds tags,
  `--move` moves sent files to `gesendet`, `--dry-run` only lists. Values that do not fit are not set and are reported
  per file; a new choice of a choice field is added only for administrators or the sole user. Given correspondents and
  types stay when all suggestions are applied later. One server-side place (`given.py`) applies what comes with a file
  for the intake link, the device upload and mail.
- **Sharing from the phone:** on Android (Chrome, Edge, Samsung Internet; Firefox cannot be a share target) the
  installed app takes every file type Docs stores plus shared text or links, which become a note. Each share waits on
  the phone first, so nothing is lost without network or with an expired sign-in; a short dialog asks for title, tags
  and space ("Send", "Send as it is"), closing it leaves the share unsent with Send and Delete; it is sent only under
  the account of the person last signed in, and a share made while nobody was known is offered to the next person who
  signs in. The installed intake app is a share target of its own; without a service worker both servers take the
  share themselves (`/share`, `/i/<code>/share`). iPhone: a step-by-step guide to build one's own shortcut with the
  personal intake link. Names Docs gives (a note without a usable title, a file without a name) are in the person's
  language.
- **Mail:** mail-in addresses `tag1+tag2+person@domain` (typos recognised, unknown words only suggested) with an own
  mail receiver (profile `mx`); IMAP mailboxes (SSL/TLS, STARTTLS). Per person own addresses and allowed senders, kept
  by the person themselves; a new own address counts once confirmed (a link, else an administrator), and no answer
  reveals whose an address is. Optional secret personal mail-in address with markers honoured only there. A
  shared-inbox address (`eingang@`, `inbox@`) where the letter decides the recipient. Forwarding markers `@name` and
  `#tag` in the subject or the first lines (only from a confirmed own address, `@name` only into a space that person
  may write; unclear or not allowed decides nothing – the person in the address keeps the mail with a note in the
  reader's language), also in IMAP and Outlook mailboxes. The marker `#mail` (same sender rule, removed from title and
  note, never a tag) keeps the mail itself as a document besides its attachments. Mailboxes keep only the attachments
  by default (new mailboxes; existing ones keep their setting; saving without the field leaves it unchanged), the mail
  text as their note; a mail without attachments is kept when it was addressed to Docs (mail-in address, `@name`) or
  says `#mail`. The mail and its attachments are linked as one group (`mail_group` in `document.get`: the mail, the
  other attachments, only those the reader may read, the rest counted; "mail not kept"), with "With mail and
  attachments" in the document list's selection. A mail forwarded as an attachment (message/rfc822 part, `.eml` or
  `.msg` file) is kept as the original with its own sender, date and headers instead of the forwarding mail, its own
  attachments extracted one level deep (an Outlook file's in the sandbox), the forwarder's markers applied to all; an
  attached message part used to be dropped. A file starting with the compound-file signature is recognised as such
  before the loose PDF search (a small PDF in an Outlook message no longer makes it a PDF).
  In a plain IMAP or Outlook mailbox `#tag` from a confirmed own address now counts without a deciding `@name` (the
  mail stays in the mailbox's space; known tags set, other words only suggested).
- **Mail markers for fields:** `#Name=Wert` next to `#tag` (subject or first lines, from one's own address; value up to
  the next blank or quoted, also „…“ and “…”) sets a custom field of the target space; `#korrespondent=…`/`#correspondent=…`
  and `#dokumentart=…`/`#type=…` set correspondent and type – at the own receiver, the intake mail address, IMAP and
  Outlook mailboxes, on the mail and its attachments. What does not fit is not set and named in a note on the document.
- **Folders:** scanner shares and WebDAV folders; refused files remembered and moved to `Docs-abgelehnt`.
- **Microsoft 365:** OneDrive (personal, work or school) and SharePoint libraries as folder sources (administrators),
  and Outlook mail for every person, over Microsoft Graph with the owner's own app registration (client id and tenant,
  no secret; presets `DOCS_M365_*`): device-code sign-in, refresh token stored encrypted and rotated, drive and folder
  picker or a library's address, delta queries; files kept, moved to `Docs-abgelegt` or deleted, sub-folders as tags;
  mails through the same mail-in path (allowed senders, markers, shared inbox), Outlook categories as tags (editable
  mapping, flagged = todo), afterwards kept, moved, marked read or categorised. Only Microsoft's sign-in, Graph and
  download hosts; the access token never goes to a download host.
- **Central scanner:** a folder source can be the **shared inbox**: the recipient is read from the recipient's
  address block only (never the sender's letterhead, return line or the body), matched against people, entities and
  learned name variants; sure goes straight into the recipient's space, unsure waits (administrators only by default,
  or all members). One-click assign with undo teaches; a learned variant decides alone only after two identical
  assignments; "wrong recipient" sends back and unteaches. **Personal drop folders** `/consume/personal/<login>/`,
  sub-folders as tags, shown as people know the share (`DOCS_CONSUME_DISPLAY`).
- **Separator sheets for batch scans** (owner, 2026-12-13: „und alles Offene dann auch noch umsetzen.“): a sheet to
  print (Settings › Filing › Paper, `paper.separator_sheet`, seven languages – Chinese and Japanese with the Noto font,
  else English; QR code `DOCS:SEPARATOR` on both sides). A source with "Split at separator sheets" (off by default,
  also for existing sources; folder, WebDAV, Microsoft 365) makes one document of each run of pages between two
  sheets, from copied pages, the sheets left out; in the shared inbox each finds its own recipient. The batch scan
  stays as the source document (filed, not read) and is linked to them. `document.split` with `separators` does the
  same for a document already stored.
- **ASN sheets and blank pages** (owner, 2026-12-15: „A4 QR CODE ASN blätter? Zweiseitig? Leerseitenerkennung und
  verwerfen?“): ASN sheets (Settings › Filing › Paper, `/paper/asn-sheets.pdf`, a range and count, QR code
  `DOCS:SEPARATOR:<ASN>` on both sides) split a batch scan like a separator sheet and give the next document that ASN;
  printing counts the numbers as printed. The blank back of a one-sided sheet is left out. "Leave out blank pages" on a
  source drops pages without text and with an empty picture (`drop_blank_pages`, off by default); the scan stays
  unchanged as the source document; `blank_pages` on the document.
- **ASN from the label's QR code:** the QR code of Docs' ASN label on the first page sets the ASN (the page text is the
  fallback); a number another document has, or a different ASN on the document, is never overwritten but suggested to
  check (`asn`, `conflict`), shown on the document's paper part with "Apply".
- **Import** from Paperless-ngx (export, zip, API), Papra (data folder, API) and Docs backup sets, with tags, matching
  rules, correspondents, types, text, ASN, notes and custom fields.

### Filing and finding

- **Phone:** the icon in the round scan button is readable in every colour scheme, icon style and with *Colourful* (it was
  blue on blue).
- **Document list:** with two filters set in a row a late first answer could replace the second one, so the list showed
  documents that did not match the filters chosen; only the newest request counts now.
- **Stack on a phone:** a very long tag no longer hides all the others behind "+N" (it is cut with an ellipsis), and a
  document's tags always come in the same order (by name).
- **Search: similar words, count questions, prefixes** (owner, 2026-12-28: „Suche: Begriffe erweitern, Zählfragen,
  Präfixe“): without AI a word also finds its umlaut spellings, plural and inflected forms, synonyms (built-in list and
  the types' names in seven languages) and the parts of compounds, both ways (*Stromrechnung* ↔ *Rechnung*); a word in
  quotes only as written, *Similar words* can be unticked; with AI on, *AI terms* lets the model add a few words.
  „Wie viele Rechnungen von X 2025?“ is counted by the database with the list's filters and links that list.
  `tag:`, `korrespondent:`, `art:`, `jahr:`, `bereich:`, `feld:Name=Wert`, `asn:` (and English names) become filters,
  `-tag:` excludes; the search field lists them when empty and completes their values. Snippets of such searches are
  cut by Docs itself (FTS5 re-read every prefix term per row: 0.5 s for a page); the full text of older documents gets
  the compound parts in the background.
- **Links by cited reference numbers** (owner, 2026-12-28: „Verknüpfen über zitierte Bezugsnummern“): a document that
  names the invoice number, a custom text field value or the ASN of another document of its space (after a label such
  as „Rechnungsnummer“, „Ihr Zeichen“, „Aktenzeichen“, „Bestellnummer“, or as a token of letters and digits) gets the
  suggestion „Refers to“; *Accept* makes it a document link on both, *Not related* and removing it stop it for good.
  Rules only, both orders of arrival, a background job for new, changed and all older documents.
- **Documents of several pages** (owner, 2026-12-17: „Seitenzahl + Blättern“; on the phone left/right stays for the
  results, up/down for the pages): the stack shows "2 / 3" with ‹ › under the page picture, Page Up / Page Down flip,
  the next pages are fetched ahead; the document page shows the page in sight over the pages while they scroll.
- **Less frame** (owner: „da reichen doch ein paar pixel“, „hier auch viel leere drum herum“): the document page's
  pages and the large view have a few pixels of margin; list tiles show the top of the page filling the picture; below
  a window width of 1100 px the list's filters go behind "Filters" so the list keeps the width.
  The stack and the document page sit a few pixels from the window's edges with a slim title row (owner: „ich meine
  diese bereiche“).
- **XRechnung as a readable PDF** (owner, 2026-12-17: choice „Ja, als Arbeitsversion“): an e-invoice kept as pure XML
  (XRechnung, UBL, CII) gets a working version that Docs lays out itself from the invoice's data (`einvoice_pdf.py`:
  seller, recipient, number, dates, references, lines, taxes, totals, payment, the check's hints; labels after the
  seller's country). No XSLT and no Saxon. Every page says it was made by Docs from the XML; the XML stays the original
  and is what *Original* downloads. View, download and send take the PDF; viewed before the background job ran, it is
  laid out at once.
- **Icons of the suite** (owner, 2026-12-17: choice „In wb-icons aufnehmen“): menu, actions and the document status are
  drawn from the Konventionen building block `wb-icons` (1 px lines, new drawings for stack, inbox, tasks, mail and the
  document actions). Settings › General › *Icons*: Automatic (Fine with Werkbank, Colour otherwise) or Fine, Accent,
  Grey, Colour, Solid, per browser.
- **Colour schemes of the Werkbank suite** (owner, 2026-12-17: „die themes kompatibel mit werkbank bauen“, choice „Alle
  der Suite“): Settings › General › "Colour scheme": Automatic (Werkbank light or dark like the system, the default),
  Werkbank, Solarized, SolidCraft, each light or dark, and "Look" Normal or Contrast, per browser. From the building
  block `bausteine/wb-themes` of the Konventionen (values of SolveCraft `ui/theme.py`), loaded before the app so no
  page shows the wrong scheme first; the system fonts stay (IBM Plex is OFL).
- **Large view at window height** (owner, 2026-12-16: „detailansicht sollte (fast) volle fensterhöhe nutzen“): 100 %
  is the whole page in the window; a pure XML e-invoice shows its readable table there (owner: „warum nicht größer?“).
- **No white space around the page** (owner, 2026-12-16: „warum soviel whitespace um das PDF?“): on the stack and the
  document page the picture fills its column, which is as wide as the page. The sheet has a visible edge on a grey ground (owner:
  „das weiß um das blatt finde ich irritierend. hätte amliebsten einen sichtbaren rand“).
- **Stack: larger, sharp page; e-invoice as a table** (owner, 2026-12-16: „irgendwie rendert das nicht scharf“, „finde
  zuviel rand“): the page column grows to the page at full height (the fields keep 420 px); a pure XML e-invoice shows
  its readable table instead of an enlarged preview.
- **Stack:** suggestions for title, date, amount, due date, correspondent, type and tags, each "found in the text" or
  "please check"; filing takes only sure values; editable on the card. "Why these suggestions?" names the rule, the
  name or the learned words, with a link to the entry. Operated with three large buttons – File, Later, Trash – and
  keys (→/↵ file, ← later, Del trash, Z undo, 1–9 tags); no swiping and no animation anywhere (owner, 2026-12-12: „Die
  Animation ist das Problem.“). The next document is shown at once (fetched ahead with its page picture at the width
  the screen needs), the server call runs behind it with Undo in the message and puts the document back if it fails;
  a double tap decides once; the buttons never move. On the phone the stack is a fixed screen that never scrolls or
  bounces (also in landscape and as installed app with safe areas): the page, one line of values, one line of tags,
  the buttons; everything else in a sheet. A short hint on first use. In desktop Chrome on a touch screen a sideways
  swipe on the Stack no longer goes back in the browser history (the Stack takes no sideways pan).
- **Tags on the compact Stack card** (owner, 2026-12-14: „am desktop ist doch platz: warum sind die schlagworte nicht
  sichtbar“): the document's tags (× removes) and the suggested tags (dashed "+ Name", one tap takes it, with Undo)
  stand as chips on the card, as many as the measured width holds (ResizeObserver) – one row on a phone, up to two in
  a wider window when the height allows; only the rest goes behind "+N". The values line shows as many values as fit
  (correspondent, date, amount, type, due date …) in the normal font instead of a monospace one, on the wide card too.
- **Assign on the Stack card** (owner, 2026-12-14: „wie kommunuationspartner / Objekt / Bereich zuweisen in der
  stapelansicht“; „ok“): correspondent, type, date and amount always have a tile – without a suggestion an empty dashed
  one ("+ Correspondent") that opens the field with the existing names and types (a new name is created; an amount may
  carry its currency, "120 CHF"). Above the tiles **Space** (only for people who may write in more than one) moves the
  document, and the server renews the suggestions of an unfiled document for the new space (`document.move`); **Object**
  sets the tag of an object of the document's space (house, car …) or takes it off. Both with Undo; on the phone in
  the Details sheet, the card stays as compact as before. Filing still takes only values found for sure.
- **Tags, the same everywhere:** a tag's name does nothing when tapped; × (44 px on touch screens) removes it with
  Undo, the field or "+ Tag" adds one; long names end in "…" instead of wrapping out of the chip.
- **Phone:** content and the batch bar stay clear of the scan button in the bottom bar, messages never cover the
  stack's buttons, no sideways scrolling (a long tag widened the document page), tick boxes and other targets 44 px,
  a pressed state on everything one taps, no double-tap zoom on controls; the bars include the installed app's safe
  areas. Checked by touch in `e2e/phone.e2e.mjs`.
- **Learned, visible and correctable:** Settings › Learned lists per space the words tags, correspondents and document
  types are recognised by (documents, uses, last use, corrections), shared-inbox recipient variants and the cost
  categories of objects; every entry deletable, every section resettable, with undo. Learned words never cross spaces.
- **Order and search:** tags with groups and matching rules, correspondents, document types; views as tiles (to do,
  unpaid, tax this and last year, contracts and insurance, bank statements, paper originals, own views); word and
  semantic search, questions with cited sources; paging; ZIP export of all hits with a list; large in-app viewer; drag
  out to the desktop. The document page shows its space and moves it to another one the person may write in; readers
  get a locked page; new documents go to the space chosen under "Store new documents in".
- **Full text done right on PostgreSQL** (paperless comparison #1): a maintained `tsvector` column with a GIN index
  (schema step 5; existing documents are indexed afterwards in chunks of 500 in the background), configuration
  `docs_search` = `simple` plus `unaccent` when the extension can be created (else Docs removes the accents itself),
  ranking with `ts_rank_cd`, `ts_headline` snippets. SQLite and PostgreSQL search the same body (title, text, note,
  correspondent, tags, own fields and custom field values) by the same rules: every word, the last one also as a prefix, `"phrases"` in
  order, accents, case and punctuation ignored (`2025` finds "RE-2025-001"), the title counts more (bm25 /
  ts_rank_cd). Hits are ranked only among the documents the list shows, so the best hits of other spaces no longer
  push a person's own out of the 500; snippets are plain text and made only for the page. SQLite's FTS rows get a key
  table: changing a document no longer reads the whole FTS table. PostgreSQL now also searches the trash.
- **Search hits marked** in titles and snippets of the list and in the text of a document opened from a search
  (count, "Next hit", ✕), as text nodes only.
- **Large collections** (paperless comparison #2): a load test (`backend/scripts/bench_large.py`, 50,000 and 200,000
  documents, SQLite and PostgreSQL) and what it asked for: indexes for lists, trash, stack, dates, tags,
  correspondents, types, files and history (schema step 6); tag, correspondent and type filters that start from the
  tag; a list page loads no texts and its tags' sources in one query; the suggestion pool (and with it the Learned
  page and every intake) reads tags, correspondents and types of its sample in three queries instead of one per entry;
  lists with few matches fetch them by id first; a document's history checks rights per entry. With 200,000 documents
  on PostgreSQL every list and search answers under 300 ms (p95; a rare word took 21 s before). Timings in the README
  (Performance).
- **Payment reminders and credit notes** (owner, 2026-12-12: „Belegaeten ok“): built-in types `reminder` and
  `credit_note`, named in all seven languages; added at the start of an existing installation unless a person made
  such a type already (by code, or by a name such as "Mahnung", "Gutschrift", "Avoir"), which is then kept as it is
  and used for suggestions and for the codes; a restore matches them by code and drops the unused built-in one next to
  the set's own "Mahnung"; a Paperless-ngx "Mahnung" or "Gutschrift" gets the built-in type. The rules know them from
  their heading in German, English, French, Italian, Spanish, Chinese and Japanese (start of a line in the first 1500
  characters; a bare "Reminder" or "Rappel" only with an ordinal; a credit note not after an invoice heading or in a
  bank statement; a "Rechnungskorrektur" only when it credits), and such a heading beats words learned from the
  sender's invoices. A credit note's amount is what it credits (positive); objects propose it as a negative cost and a
  reminder without an amount (it repeats an invoice), and an open proposal follows when a person sets the type or the
  amount. A reminder with an amount shows the payment box like an invoice. The learning corpus has a reminder and a
  credit note sender (document types after training 9/10, before 7/8).
- **Paper:** archive serial numbers, boxes, labels, destroy dates. **Workflows** as a toolbox (when – if – then,
  buttons).
- **Batch editing** (owner, 2026-12-12: „Ja, Stapelbearbeitung so bauen“): tick documents in the list (Shift for a
  range, the keyboard too, or every match of the filter) and set or remove tags, type, correspondent, object, move
  them, keep the paper longer, read them again or delete them, from a bar that also fits a phone. One command,
  `document.batch`, for the app, REST and MCP: a preview first (count, changes per action, skipped documents and why,
  what cannot be undone), then exactly the previewed documents, each through its single command and rights; large
  batches run in the background with progress. Every change is in the history with the batch's id; "Undo" in the
  message or "Undo batch" in a document's history puts back every document not changed since (from the trash too,
  letters back into the shared inbox). "Apply to existing documents" on a workflow uses the same preview, run and
  undo (no messages for old documents). For an agent a batch that deletes or moves is one proposal, shown on Tasks
  with its count and documents and confirmed once. A batch teaches Docs as one decision: only its first document per
  space teaches a tag, type or correspondent, and a recipient's way of writing counts once (one batch never makes it
  sure).
- **Pages without touching the original** (owner, 2026-12-13): `document.rotate` turns pages for display (page
  pictures, thumbnail, large view, the PNG for agents; a page recognised at another angle is read again); Tesseract's
  orientation detection (`--psm 0`, `DOCS_OCR_ORIENTATION`) reads a turned scan upright and proposes the turn, taken or
  left on the stack and the document page with Undo. `document.split` and `document.merge` make new documents from
  copied pages (pypdf copies content and image streams as they are; a turn is `/Rotate` in the page dictionary; JPEG
  and PNG pictures become pages without decoding; other types 422 `not_copyable`); the originals stay byte for byte,
  leave the stack and are linked (`document.links`: `split_from`/`split_into`, `merged_from`/`merged_into`); the new
  file is marked as made by Docs. A merge (owner, 2026-12-13: „Ja, beides ergänzen“) takes the sources' tags and the
  values they agree on (type, correspondent, dates, amount with its currency, custom fields, the ASN when one source
  has one); differing values are chosen (`choose`, 409 `conflicts`, `dry_run`); `trash_sources` moves the sources to
  the trash (agents: a proposal) and `undo` restores the state before. "Pages" dialog on the document page and the stack (buttons only), "Merge" in the
  list's bar. Together with the ERP link and locked PDFs: an app's document is read only for people (409
  `app_owned`; the service token gets 403 `app_scope`); a locked PDF's pages come from its unlocked copy, split and
  merge only where the PDF's permissions allow it (`not_copyable`, before opening `pdf_locked`); mails and Office files
  have no pages to copy; a new version resets turns and the duplicate signature; `derived` names a source only to whoever
  may read it. Tesseract runs with one OpenMP thread (`DOCS_OCR_THREADS`, default 1): on a busy small server the
  default threading took minutes per page.
- **Arranging pages** (owner, 2026-12-15: „Seiten per Ziehen umsortieren. Einzelne Seiten löschen. Seiten aus mehreren
  Dokumenten frei mischen.“): in the Pages dialog pages are dragged (mouse on the picture, touch and pen on the ⠿
  handle) or moved with ← →, left out with ✕ (↩ back), blank pages offered to leave out; "Save as a new document" makes
  a document of the pages in that order (`document.merge` with `pages`, one or several documents). "Merge" can arrange
  page by page and mix the pages of all its documents (badges A, B …). On phones the tiles are compact (caption on the
  picture) and ⋯ on a page opens a sheet: one place earlier or later, to a place by number, turn, split; the rarely
  needed buttons are under "⋯ More" (owner, 2026-12-16: „alle drei bauen“). Arranging a filed document keeps it
  filed with its date, and its object costs, task links, reminders, mail links and history move to the new document
  (`take_references`; "Separate again" gives them back).
- **Several originals in one document** (owner, 2026-12-15: „ja ein dikument kann mehrer originale haben“): a merge
  takes the sources' original files into the new document by default (`take_originals`; role `original`,
  `original_of` names the document it was), bit for bit; the sources leave lists, trash and backup sets
  (`absorbed_into`) and cannot be restored on their own (409 `absorbed`); Undo in the message, or "Separate again" on the
  merged document at any time (also after a new version), separates them again; an agent's request is a proposal.
  Backups and restores keep them (`_original-N`). Arranging the pages of one document does the same ("One document"),
  or keeps both ("Two documents"). Arranged or merged twice, the first original moves on to the newest document (Docs'
  copy in between stays with the hidden one), and each step can be separated again. Uploading one of the originals
  again is a duplicate of the document that holds it. Dialogs with unsaved arranging or form values ask before closing.
- **Download as shown** (owner, 2026-12-15: „ok“): with a turned page the document page offers "Download as shown"
  (`/documents/{id}/as-shown.pdf`: pages copied with their turn in `/Rotate`, nothing encoded again, made by Docs)
  beside "Original". Since 2026-12-16 the working version (below) took its place; the address stays.
- **Stack: drag the line between page and fields** (owner, 2026-12-16: „das flexibel … kann der user selber
  bestimmen“): on the wide card the page column's width is set by dragging (← → by keyboard), a double-click gives back
  the automatic width; remembered per browser. The fields keep at least 360 px; the value tiles take as many columns as fit.
- **Sharp pages on any screen** (owner, 2026-12-16: „auch am 8K bildschirm?“): every page picture is fetched at the
  width it is shown times the pixel ratio (up to 4), in steps up to 4000 px (`reading.PAGE_MAX_WIDTH`, PDFium up to
  7×); `pagePx()` in `lib/stack.ts`. Long words break everywhere, headings too; `e2e/overflow.e2e.mjs` checks that no
  text runs out of its box (German and English; desktop, narrow window, phone).
- **Working version** (owner, 2026-12-16: „eine abschliessende Arbeitsversion wo (offline?) alle dinge eingearbeitet
  werden und dann nur noch mit dieser hantiert wird (ansicht, download, sharing) und das original voll im hintergrund
  bleibt“): one PDF per document, made in the background (`working.py`, job "working versions", at most
  `DOCS_WORKING_SECONDS` = 20 s a minute): the newest original (a filled-in form is its version, an unlocked or rendered
  copy where there is one), pages turned as shown, an invisible Tesseract text layer on pages without text, the whole
  PDF taken over (attachments, form, bookmarks), active content left out (JavaScript, open and field actions, launch,
  submit). Stored as a derived file marked machine-made; made again when a version, a turn or a copy changes. Where
  nothing is to be added the original is the working version (no copy stored); e-invoices and signed PDFs always stay
  the original. "Download" and "Send by mail" take it ("Original" beside it; "Send the originals instead"); the export
  folder's searchable copies reuse it instead of a second text recognition. `document.working`,
  `document.working_make`, `/documents/{id}/working.pdf`. After the review: a result made while a version, a turn or a
  field changed is dropped and made again; the key carries how it is made (`VERSION`) and whether text recognition is
  there, so an improved way makes every one again; JavaScript is also looked for in bookmarks, widget parents, XFA
  forms and `javascript:` links; "signed" means a signature field that holds a signature (or `/Perms`); only a working
  version with active content left out is shown in the app's frame (`viewable`; otherwise 409 `not_viewable`, page
  pictures); a password-protected PDF is downloaded and sent as the original unless the unlocked copy is asked for
  (`protected`); the document page asks every 15 s while it is being made; mailbox tags no longer go back to the mail
  server as keywords; spaces: Enter on an empty search grants nothing, access switches read ↔ write with one click.
- **Browser's PDF viewer at the desktop** (owner, 2026-12-16: „Dann umschaltbar am desktop“, „in einstelung viewer
  wählbar“): Settings › General › "Show documents at the desktop": page pictures (default) or the browser's PDF viewer
  with the working version – zoom, move, search and select text in the document; the document page gives it most of
  the width and the full height, the large view the whole window. Phones keep the page pictures. Per browser.
- **PDF forms** (owner, 2026-12-15: „dann pdf formular“): "Fill in form" on a PDF with AcroForm fields (text, box,
  radio, choice; read-only and signature fields shown only); `document.form`, `document.form_fill` write the values
  into a copy in the reader process or sandbox, stored as the next version (`derived` `form`); the empty form stays as
  the version before, bit for bit. Reading counts fillable fields (`form_fields`); page pictures draw form fields.
  The dialog shows the page beside the fields with every field marked (`boxes`: page and place as shares of the page
  as shown, `/Rotate` applied); a click on a mark goes to its field, the focused field lights up.
- **Through the results** (owner, 2026-12-16: „suchergebnisse auf telefon: durch-swipen?“ – „add the swiping before the
  push“): a document opened from the list shows "‹ 3 of 17 ›"; the arrows, the ← → keys and a sideways swipe on phones
  (not from the screen edge, not on what scrolls sideways itself) open the next or previous result, loading more of the
  list when needed; a changed form asks first. The steps replace the history entry: Back returns to the list, which
  shows as many results as before and scrolls to the document last looked at. Kept per tab (sessionStorage).
- **Document page on phones** (owner, 2026-12-16: „ganz schön viele knöppe: lieber hinter ein menü? schwebender
  halbtransparenter button, dass viel dokument sichtbar ist“, „der rahmen ums pdf ist ja auch irgendwie platz
  verschwendung“, „viel whitespace im kopf“): the actions sit in a sheet behind a floating, see-through ⋯ button, the
  pages go edge to edge without a frame, the head is one row of paging and the title. The status is a symbol right of
  the title in muted colours – stack, folder, trash can („stapel / ordner / mülleimer?“, „würde ich rechts neben den
  titel machen, mit gedeckten farben“); the actions carry line icons from the menu's set (`components/Icon.tsx`).
- **No highlight frame is cut off** (owner, 2026-12-16: „check mal alle highlight rahmen, dass sie nicht
  verschwinden“): scrolling boxes leave room for focus rings, boxes that must clip draw them inside, and a focused
  element keeps a margin when scrolled into view. `e2e/focus-rings.e2e.mjs` tabs through every screen and dialog at
  desktop and phone size and fails on any cut frame or mark.
- **Possible duplicates:** "looks like …" on the stack and the document page for documents of one space with the same
  correspondent, date and amount, or almost the same text (MinHash signature of word pairs, LSH bands, threshold
  0.85, dates and amounts not contradicting); filter "Possible duplicates" (`duplicates` in `document.list`); "Not a
  duplicate" (`document.not_duplicate`, with Undo); never deleted automatically; documents made from each other's
  pages are never marked, nor documents of different owners (Docs, an app); a hint to an app's document shows only
  where the app lets the person read it. A background job signs older documents. Measured with 50,000 documents (README).
- **Incomplete scans** (owner, 2026-12-13: „Fliegt das dann auch auf? … das Unvollständige dann zum Löschen
  vorschlägt.“ – „Ok, so bauen“): a bundle scanned again because a sheet was missing is found page by page, whichever
  was scanned first – page fingerprints from the text (MinHash of word pairs with the numbers on the page) or, without
  text, a small picture of the page; blank backs left out, order free; documents of one template, of other owners or
  spaces, and documents made from each other's pages are never marked. Both documents say "Incomplete scan – every
  page is also in ‘…’, there also page 3" (stack, document page, seven languages); filter "Incomplete scans"
  (`incomplete` in `document.list`); `document.incomplete_accept` carries over tags, type, correspondent, dates,
  amount, own and custom fields, the ASN with its range, place, retention, note, reminders and reply links where the complete one has nothing (a
  choice where both differ, 409 `conflicts` otherwise), trashes the incomplete one, and `undo` takes it back; agents:
  one proposal per pair, accepted on the Tasks page with the same check and choice (`proposal.decide` takes `input`:
  `choose`; a proposal shows what it `asks`); `document.not_incomplete` dismisses (with undo). Fingerprints rebuilt from the text, not
  backed up; a background job fills older documents. Measured with 50,000 documents (README).
- **Text recognition:** Tesseract with German and English in the image; more languages loaded on demand
  (`DOCS_OCR_LANGS` at the start through the one-shot service `tessdata-fetch`, or Administration › Text
  recognition languages, also for the desktop app) from the official `tesseract-ocr/tessdata_fast` 4.1.0 with pinned
  checksums (other languages only from an own mirror, `DOCS_TESSDATA_URL`). Each document is read in its own language
  (text layer, else the reader's language or the installation's country, plus English; a first page in another
  installed language is read again); optional AI reader (OvisOCR2) for difficult scans.
- **Dates without AI** (owner, 2026-12-13: „und alles Offene dann auch noch umsetzen."): month names, full and short,
  in all seven languages and 年月日 (Chinese numerals, Japanese eras), dots, slashes, dashes and spaces, two-digit
  years. Slashes follow the country (Settings › General › Country; month first in the USA, year first in East Asia);
  without one a date whose day and month could be swapped is "please check". The letter's date (after the place,
  "Datum:"/"Date:", alone in the head) wins over due dates, periods, birth dates, "gültig bis", order and delivery
  dates and "Ihr Schreiben vom …"; nothing more than 14 days ahead is a letter date. Due dates in all seven languages.
- **Text from mails and Office files** without Tika or Gotenberg: `.eml` and Outlook `.msg` (an own compound-file
  reader after the open specification; plain, HTML and compressed RTF bodies) give their headers as fields
  (`mail_from`, `mail_to`, `mail_cc`, `mail_date`, `mail_subject`, `mail_attachments`), the subject as title and a
  searchable text; the document page shows a mail as a mail, as plain text only (`document.mail`). xlsx, pptx, odt,
  ods and odp give their text like docx; everything is read in the sandbox when one is set up.
- **Web pages and Office files as PDF** (owner, 2026-12-14: „Gotenberg“): with the Compose profile `render`
  (Gotenberg 8, MIT, its own container in the internal network `render` without internet, JavaScript off, every
  address refused but the page itself) and `DOCS_RENDER_URL`, every HTML file from outside – upload, mail attachment,
  mailbox, folder, intake port, desktop app, fetched receipt, a release from the quarantine, a new version – becomes a
  PDF that is checked like a new file and kept next to the unchanged page as a machine-made file (`derived: rendered`);
  pages, preview, text, suggestions and codes come from it. Office files (also doc, xls, ppt, rtf) get such a PDF for
  their pages; their text is still read by Docs itself. The document page says *Made from HTML* / *Made from Word* …
  with the original to download; the PDF is in backups and comes back without a renderer; the status lines say whether
  the renderer answers. Without it, or when it fails: as before (a web page waits in the quarantine). Mail bodies stay
  plain text. The protocol is a small documented Gotenberg subset (`render.py`), so another renderer can answer it.
- **PDFs with a password** are stored as they came; a person enters the password (`document.unlock`, people only)
  and Docs keeps a machine-made unlocked copy for text, pages and payment codes. The original stays bit for bit and
  the source of truth; wrong passwords slow down. The copy is kept for good (owner, 2026-12-13: „Gesperrte PDFs.
  Passwort mit ablegen und oder entsperren“): it is in every backup set next to its original, comes back with a
  restore (no password needed afterwards), and the integrity run checks it. **Remember password** (off by default):
  for this document (its new versions open by themselves) or as a known password of the space, tried on new locked
  PDFs there and, once when it is remembered, on the space's PDFs stored still locked (owner: „2 ja“; only that
  password, once each, in chunks of 20 – the first right away, the rest by a job; the message and the list say how
  many it opened) – only the stored ones, at most 10, in the sandbox; wrong ones are skipped silently and logged by id
  only. Stored encrypted with the installation key, write-only (never in an answer, the history or a log); listed by
  name, last use and documents opened under Settings › Spaces and forgotten there or on the document
  (`pdf_password.list`, `pdf_password.forget`, people only, administrators and space writers). Backups carry them
  encrypted; agents never see or set one but profit from the automatic opening; ERP documents stay untouched.
- **File versions on the document page** (owner, 2026-12-13: „und alles Offene dann auch noch umsetzen."): every
  version of the file with date, size, short SHA-256 and who stored it (`created_by` on each file), each to open and
  download, the current one marked; "New version" stores another one on the person's own documents (an app's: 409
  `app_owned`). A backup set restored without the database copy now brings back the whole version chain (before, only
  the first version came back), and `index.csv`/`index.html` point to the current version.
- **Send by mail, by hand** (`document.send_mail`): one document or a selection of the list (up to 50) to addresses
  the person types, the originals and optionally the unlocked copy and the read text, over the installation's SMTP
  server; limits `DOCS_SEND_MAIL_MAX_MB` (413 `mail_too_large`) and `DOCS_SEND_MAIL_PER_HOUR` (429 `rate_limited`);
  each document's history names the recipients and checksums, never the content. Never automatic – no workflow
  action sends documents; an AI agent's call becomes a proposal a person confirms.
- **Workflow trigger "changed":** runs when chosen values of a document really change (tags, type, correspondent,
  dates, amount, title, status, note, own fields `fields.<name>`, custom fields `custom.<name>`), not on every save; a workflow's own change never
  starts it again, each workflow runs at most once per document per command, changes of changes are followed three
  rounds deep; in a batch and `workflow.apply_existing` its notify steps only set their task tag, and undoing a batch
  starts nothing.
- **Custom fields** (owner, 2026-12-13: „und alles Offene dann auch noch umsetzen."): typed fields per space – text,
  number, amount with currency, date, yes/no, choice, web address, link to another document – defined by
  administrators (or the sole user; `field.save`/`field.delete`, for agents proposals) under Settings › Filing ›
  Custom fields, shown and edited on the document page and in the stack's details sheet (`document.set_fields`, agents
  may set values), checked per type (`bad_amount`, `bad_currency`, `bad_option`, `bad_date`, `bad_url`, `bad_link` …),
  in the backup set (`field_def`, `field_value`, and per document in `docs.json`), set many at once (batch action
  `field`, with undo) and by workflows (`custom.<name>` in conditions and `set_field`). Values live in their own table
  with typed columns and an index (measured with 50,000 documents: 0.5–3 ms per condition instead of 20–45 ms on the
  JSON column). A document moved to another space takes its values to the fields of the same name and type there.
- **Better filters in `document.list`** (also in saved views, the export, `document.batch` and
  `workflow.apply_existing`, which now takes a `filter`): document date and added date from/to, amount range in one
  currency (`currency_required` without it), tags all/any/none (`tags`, `tags_any`, `tags_not`), several
  correspondents, owner (`owner_id`) and spaces (`space_ids`), conditions on custom fields (`field_filters`: eq, ne,
  lt, gt, contains, empty, not_empty) and sorting by a custom field (`sort: field:<name>[:desc]`). The document list
  gets "More filters", several correspondents and types at once, and the order.
- **Saved views edited in place** (owner, 2026-12-14: „ja“): a tile "+ New view" at the end of the overview opens the
  list with the filters open (phone: the filter sheet) and the hint to save them; "Rename" on own views in "Edit
  views"; "Change filters" on an opened own view puts its filters into the normal filter UI with a banner (view name,
  "Update view", "Save as new view", "Cancel"); views that come with Docs stay as they are and are copied with "Copy
  as template" (`view.copy`). `view.update` takes `query`; every `document.list` filter is stored and comes back
  unchanged (also year, last N days, to do, paper originals, ASN, spaces, app and reference, shown as chips; a year
  choice in "More filters"); dates in a view's filters no longer fail to save; an unknown filter or a value the list
  refuses is refused (`bad_filter`, `bad_op`, `currency_required`), an empty or too long name too (`name_required`,
  `name_too_long`), a change of a built-in view's name or filters with 409 `builtin_view`. Agents create, change, copy
  and delete their person's own views at once (`view.delete` is a write, no longer a proposal).
- **ASN number ranges:** the single ASN range becomes the default range (migration step 4: from the paper settings'
  prefix and digits, the next number after the highest; the ASN is unique within its range); more ranges per space or
  per paper box with their own prefix, separator (`F-00012`), digits and next number, which only grows – a number is
  never given twice, also not after a document was deleted (`paper.ranges`, `paper.range_save`,
  `paper.range_delete`, `range_id` in `document.assign_asn` and the label sheet). Labels, boxes, the search
  (`q = "F-00012"`) and labels read from a scan know the range.
- **Tag tree** (owner, 2026-12-14: „… der Tag-Hierarchie“): a label sits under another one (`parent_id` in
  `tag.create` and `tag.update`, `""` back to the top; *Parent tag* in Settings › Filing). Refused: under itself
  (`tag_parent_self`), under a tag below it (`tag_cycle`), more than five levels (`tag_too_deep`), status tags
  (`tag_parent_status`), a second tag of the name under one parent (409 `tag_exists`). A filter on a tag also finds the
  documents of the tags below it – list, search, saved views and their counts, batches, workflows over existing
  documents, MCP; `tags_not` excludes them too; `tags_exact` (*Only the chosen tags*) takes the tag alone. Names become
  tag ids before the query (cycle-safe, SQLite and PostgreSQL alike), so the filter stays on the `document_tag` index;
  no migration. `tag.list` adds `count_tree` (with the tags below, each document once) and `path`. Settings › Filing
  shows a tree (branches collapse, remembered per browser), the filter column indents, chips and the tag field show
  "Parent › Child". Deleting a tag moves the tags below it up to its parent (top level when the name is taken there);
  merging moves them to the tag that stays, also when that one was below. `docs.json` carries `parent_id`; restoring a
  set without `data/` and importing Paperless-ngx (2.19 and later) nested tags put the tags back under their parents.
  The demo has a small tag tree.
- **Statistics** (owner, 2026-12-28: „Mir gefällt auch das Statistik-Dashboard.“): a page *Statistics* in the side
  bar (phone: *More*) with tiles and hand-made charts of the documents the person may read – per month or year (added
  and by document date), types, correspondents, tags (parent tags count the tags below), amounts per currency (credit
  notes negative, reminders left out, currencies never mixed), due dates, stack, storage, recognition and how the text
  was read; for one space or all and a range of years; every number opens the filtered list, every chart has a table.
  Command `stats.overview` (REST and MCP); new list filters `due_from` / `due_to`; a chip for a currency filter alone.
- **More colour** (owner, 2026-12-28: „Und ein bisschen mehr Farbe in der Oberfläche. Optional zumindest.“): Settings ›
  General › *Colour* *Subtle* (default) or *Colourful*, per browser: type accents, tinted tag chips, coloured menu
  icons, tinted tiles, heading bars and stack facts, from the current scheme's colours; text contrast unchanged.

### Objects, paying and bank files

- **Objects** (owner, 2026-12-12: „Mach Objekte draus. Autos wäre z.B. auch ein Thema“): kinds with preset cost
  categories – property (electricity, gas, water/sewage, heating, waste, street cleaning, property tax, insurance,
  repair/maintenance) and vehicle (fuel/charging, insurance, vehicle tax, workshop/maintenance, MOT/inspection, tyres,
  parking/tolls, financing/leasing); administrators add kinds and categories. An object has a name, an address or a
  plate, an optional living area, and its own tag (created with it, or an existing label taken over) in a space whose
  rights it shares, groups included. From every tagged document Docs reads amount, period (accounting period on the
  letter, else the document date), cost category and a vehicle's odometer reading as proposals to confirm; categories
  are learned per space like tags (Settings › Learned). Page "Objects": costs per year and category as a table and a
  chart, change to the year before, per m² or per 100 km, CSV export of the table or of every cost. No renting, no
  tenants. Objects are in every backup set; the learning tests cover cost categories per space.
- **Contracts and accounts left Docs** (owner, 2026-12-12: contracts and money belong to the ERP; a document belongs
  to a contract by a tag): no contracts, value history, contract deadlines, accounts, bookings, statement import,
  CSV column mapping, payment matching, transfer files (pain.001) or payment runs any more. The schema step 2 writes
  their rows to `removed-contracts-accounts-<date>.json` in the data folder (carried by every following backup set
  under `removed/`) and drops the tables.
- **Paying from the document:** due date, amount, IBAN and payee recognised in it; GiroCode for euro and the Swiss
  QR-bill for CHF/EUR (command `document.payment_code`), both also read from a scanned invoice (zxing-cpp); IBAN check
  for all IBAN countries (national check digits for 13 countries) with a built-in bank directory (data of the
  schwifty project, MIT) and the optional Bundesbank file (now uploaded through a command); the payee check compares
  with the payees of the own invoices. Currencies (ISO 4217) per invoice. Country setting with the tax year of the tax
  views (UK, Australia, New Zealand, India, Hong Kong, South Africa).
- **Bank files stay documents** (owner, 2026-12-12: „Man kann ja die Austauschdateien von und für die Bank im Docs
  lassen.“): camt.053/052, MT940, CSV statements of the common European layouts and pain.001 files are recognised as
  "Bank statement" or "Payment file" with account IBAN, period or execution date, total and number of entries (read in
  the sandbox), searchable and taggable; the document page and the large view show them as a table (date, amount,
  counterparty, purpose; command `document.bank_file`). Docs books and matches nothing.
- **E-invoices kept as documents** (Paperless-ngx comparison, item 4; owner, 2026-12-14: „und alles Offene dann auch
  noch umsetzen.“): an XRechnung or other UBL/CII invoice and a PDF with the invoice XML attached (ZUGFeRD,
  Factur-X) bring their data as suggestions *from the e-invoice* (`source: "einvoice"`, found) that beat the text
  rules: number, invoice and due date, gross, net and tax amount with currency, seller as correspondent (an existing
  one of that name taken), the seller's VAT ID and IBAN, buyer and order reference, invoice or credit note from the
  type code. Filing takes them where nothing is set; the document page offers *Take over* for what is still empty; a
  value a person set always stays. An XRechnung without a PDF is shown as a table of its lines, taxes and totals
  (command `document.einvoice`), a PDF keeps its pages with the data below; the warnings are in the reader's language.
  A pure XML invoice keeps a readable text of its values instead of the markup, so the learning never takes the XML
  tags every e-invoice shares (a learning test shows a seller's tag no longer spilling over to another seller's
  XRechnung). Objects take the structured amount.
- **Receipts by QR code** (Paperless-ngx-3 ideas; owner, 2026-12-14: „Kassenbons per QR …“): *Scan QR code* under
  Scan reads a receipt's QR code with the camera where the browser has a QR reader (BarcodeDetector), otherwise from
  a chosen picture or PDF the server reads (`receipt.read_qr`; checked first, nothing stored, nothing fetched). A link
  to a digital receipt shows its host and *Fetch receipt*; only that click – or an agent acting for the person –
  fetches it (`receipt.fetch`): https only, every hop's host resolved and refused when internal (loopback, private,
  link-local …; no allowlist, also after a redirect, connections pinned to checked addresses), at most 5 redirects,
  20 MB, timeouts, PDF, pictures and HTML; the file goes through the normal intake with the source `url` and the link
  in the field `source_url` (a web page waits in the quarantine like every HTML file). The German TSE code on paper
  receipts (KassenSichV, `V0;…`, DSFinV-K) is read locally when a picture or PDF is stored or read again: the local
  date and time of the transaction's end, the gross amounts per VAT category (19 %, 7 %, 10.7 %, 5.5 %, 0 %), total,
  cash and non-cash payments, the till's serial, the TSE serial (SHA-256 of its public key), transaction number and
  signature counter go into `fields._receipt`; date, total, EUR and the new built-in type *Till receipt* (Kassenbon,
  `till_receipt`; a person's own "Kassenbon" type stands for it) become suggestions *from the receipt's QR code*
  (`source: "receipt_qr"`, found), never over a value a person set; the document page shows the receipt with *Take
  over*. Malformed codes never raise; the signature is not checked. The text rule says *Till receipt* for
  "Kassenbon", "Kassenzettel", "KassenSichV".

### Replies and reminders

- **Reply to a letter:** reads the sender's address, references, the request, a deadline and the language; asks what
  is missing; writes the draft in the letter's language (seven languages) with the space's own address; editable,
  as a new PDF (Chinese and Japanese with the Noto Sans CJK font, OFL-1.1, loaded once by an administrator or by
  itself in the desktop app's own Docs, pinned by checksum, only the used glyphs embedded; without it a text file) or
  text for a mail; filed linked to the letter with the status tag
  `reply` and an optional reminder. The AI job "Replies to letters" is optional (else templates); an AI outside the
  network needs the confirmation in Administration › AI and a yes for each letter; the own address never goes to a model.
- **Reminders** by e-mail, push, phone calendar (address valid for a year, renewable), Telegram, WhatsApp, ntfy,
  webhook. A **To** field on reminders and the "Remind" step of workflows: a person, everyone who
  may read a space or only its writers, a group, or the document's space; worked out when sent, each person once, only
  people who may read the document. Every reminder and notification is written in the person's language (else
  `DOCS_LANGUAGE`); the shipped workflows' names and messages are translated.

### People, spaces and groups

- **Sharing a space by search** (owner, 2026-12-16: „was wenn viele user?“): people and groups as one row of chips
  (folded after 8), *+ Share* opens one search field for people and groups with reads/writes next to it; replaces
  the selects that listed every person twice.
- Personal spaces and entities (household, company) shared to read or write.
- **Administration** as its own menu entry and page next to Settings, for administrators only (owner, 2026-12-14:
  „mach mal administration einen eigenen punkt hier und damit eine eigene seite“): people, AI, backup, import,
  quarantine, apps, bank codes, text recognition languages at `/admin/<tab>`, tabs in one left-aligned row; Settings
  keeps the personal tabs. The quarantine count sits on the Administration entry; on the phone it is in *More*.
  Old addresses `/settings/<tab>` of these tabs lead there (help, notifications, the desktop app, bookmarks);
  notifications about failed backups and the integrity check link to Administration › Backup.
- **Groups** with read or write on entities (and on a personal space when its owner allows it); every rights check
  follows groups, and a removal counts at once. With `DOCS_AUTH_PROXY=external` a group can take its members from the
  sign-in service; with `authelia` Docs writes the group names into Authelia's user file.

### App link

- **Every app of the suite connects the same way** (owner, 2026-12-20): MiniERP (app `erp`), Vereinsheim, a landlord
  app … Each app has its own link – address and Docs' can-read token. **The app registers its own link** with its
  service token (`app.link_set`, own app only); administrators set links under Administration › Apps only with
  `DOCS_APP_LINKS_ADMIN=1`, and the other administrators are told of every new link and service token. The server can
  pin a link in the environment (`DOCS_APP_<NAME>_URL`, `DOCS_APP_<NAME>_CAN_READ_TOKEN`). Tokens are stored
  encrypted, never shown, needed again for a new address. **Test** asks an app about a made-up record. Docs asks the
  app that owns a document, at that app's link, about that app's refs only; an app that is down denies only its own
  documents; a changed link asks anew at once. A link for `erp` makes Docs the ERP's file service (no own mailboxes;
  the page asks first and names the mailboxes). Tags an app sets show the app's name.
- **Groups that read an app's documents** (owner, 2026-12-22): when the app allows it (`app.readers_set`, its service
  token only; the ERP does not), administrators give a group read access to all of its documents under Administration ›
  People › Groups. Its members open and search them in Docs without the app being asked; nobody has this by default.
- **Service tokens per app** (Administration › Apps or `DOCS_APP_TOKENS=erp:<token>`): stored hashed, shown once, revocable;
  the token acts as the app (`app:erp`), runs only the app's commands and reaches only its own documents, on REST and
  `/mcp`. `X-Docs-Actor` only labels the history and only with the token (an actor text starting with "erp" no longer
  makes a tag's source "erp").
- **`owner_app` and `external_ref`** {app, kind, id} on `document.upload` (only the app's token sets them), shown in
  `document.get`/`document.list`; the list filters by `owner_app`, `external_ref_kind`, `external_ref_id`, and with `q`
  each hit has a snippet. App documents live in a space no person has rights on.
- **`document.add_version`** (base64; multipart `/documents/{id}/versions`): a new version in the version chain with
  the same checks as an upload; text, suggestions and preview follow it; 409 `duplicate` with the document id.
- **Check result** in every upload answer (`check: {status, reasons, quarantine_id}`); 422 `rejected` with reasons,
  202 `quarantined` with the quarantine id. The app releases or discards its own quarantined files with a reason.
- **Docs asks the app** (`POST {address}/api/v1/docs/can-read` with the app's can-read token, batch form, 3 s, ≤ 60 s
  cache) before a person or agent reads its document – get, lists, search, files, pages, previews, ZIP, batch, `ask`.
  No answer means no; without the app's link nobody reads them. For people they are read only (409 `app_owned`).
- **`document.bind`** after the app's commit; unbound app documents go to the trash after `DOCS_APP_BIND_HOURS` (24).
- **Gross or net:** an app says in `file.inspect` (`amounts`) whether it wants the gross total, the net total or both.
  "Netto" on the line below a total no longer marks that total as unsure, nor do "net à payer" and "netto ohne Abzug".
- **`file.inspect`**: check, text, read and e-invoice (UBL, CII, ZUGFeRD/Factur-X in a PDF) without storing anything,
  in the sandbox, fail closed; output like MiniERP's reader, warnings in seven languages with codes. E-invoices are
  read with the suite's shared library **werkbank-einvoice** (Apache-2.0, with MiniERP; owner, 2026-12-13: „Eine
  kleine gemeinsame Bibliothek.“), installed from its git URL without a version pin; `backend/app/einvoice.py` keeps
  Docs' API around it. Changed with it: `source` is always `xml` (also inside a PDF), IBANs are upper case without
  spaces, the tolerances are the library's (lines 0.05, sums 0.02) and `lines_mismatch` names both amounts, one
  `no_einvoice` text, unknown date formats are empty, a UBL invoice without type code is `380`, and `bad_amounts`
  lists `{field, raw}`. The Docker build stage installs git for it; the desktop build makes a wheel of it first. The op `text`
  reads mails and Office files like an upload (a mail's headers as `fields`) and answers `locked` for a PDF with a
  password.
- New versions are read like uploads: a mail gets its headers, a PDF with a password its mark, and the unlocked copy
  of an older version goes. A person does not unlock an ERP document (409 `app_owned`: the copy would be a change);
  the ERP sends a version without the password.
- Help topic "Apps and the ERP" in seven languages; the agent skill explains ERP documents.
- **Owner's decisions of 2026-12-14** (design questions of review 6a, „Passt“): persons, administrators included, see
  the ERP's files in the quarantine only as "File of the ERP" (no file name, reference, target document or ERP user,
  also not in the history) and may discard but never release them (409 `app_owned`, also as an agent's proposal);
  without sign-in (`DOCS_AUTH=none`) Docs never asks the ERP for a person, so only the ERP's token reads its documents
  (one line in the start log, Administration › Apps says so); the integrity report names an ERP document only as
  `ERP document <id> (<reference kind>)`, and so do backup findings (verify, a new set's problems) instead of paths
  with the title; with sign-in off Administration › Apps shows only the ERP's address and that note; `X-Docs-Actor` with `DOCS_SERVICE_TOKEN` is cleaned and prefixed
  (`service/<name>`), never a person's login; an ERP document in the trash is 404 for persons on every read path, only
  the ERP's token reads and restores it. Tags, correspondents and types the ERP sets stay shared master data
  (documented in README and help).

### OpenTodo

- **Connection per person** (Settings › OpenTodo, decision of 2026-12-14): the address of one's own OpenTodo and one's
  own API token, checked before it is stored (account and server version shown), stored encrypted with the
  installation's key and sent only to that address; a default project; "done in OpenTodo: tag to do → done";
  disconnect. Private networks are allowed for this address, this computer only without sign-in or when an
  administrator allowed it; plain http only inside the home network. Only HTTP API calls – no OpenTodo code in Docs.
- **Tasks and notes from documents:** on the document page ("Tasks in OpenTodo": create task, create note, link…), on
  a Stack card (*Task* in the details) and for many documents from the batch bar (one each or one for all). Prefilled
  by the server (`todo.draft`): "Pay: <partner> <amount>" with the due date for an invoice, else the title; the text
  names partner, amount, date, ASN and the link to the document, which is also put on the task as a link attachment.
  *Remind* can create a task due on the reminder's day; workflows get the action "create task in OpenTodo".
- **Linking and states:** search by words, a pasted link or id (end-to-end encrypted accounts: link or id only);
  unlink with Undo. Done and deleted come back by OpenTodo's signed webhook (made in OpenTodo automatically when it
  can, else set up by hand with the secret pasted in Docs; timestamps older than five minutes and repeated
  deliveries refused; rate-limited; bypassed in Authelia) and, without webhooks, when a document opens (each link at
  most once a minute). Commands `todo.*` over REST and MCP with the person's rights; agents may create, link and
  unlink. New tables `todo_connection`, `todo_link` (schema step 7), in the backup.
- **OpenTodo in the Compose file** (profile `opentodo`, decision of 2026-12-14): the official image
  `ghcr.io/opentodoapp/opentodo:stable` (AGPL-3.0, unchanged, its own container; read-only root, no capabilities,
  limits, healthcheck) with the volume `opentodo-data`, the internal network `todo` to Docs and the network `proxy`
  for Caddy/NPM. Its own subdomain through Caddy (`DOCS_TODO_SITE`, `DOCS_TODO_HOST`; no sign-in service in front, it
  has its own accounts) or NPM (`npm/todo-advanced.conf`), or its own port (`DOCS_TODO_BIND`, `DOCS_TODO_PORT`, 8092,
  127.0.0.1 by default). With `DOCS_OPENTODO_URL` the address in Settings › OpenTodo is fixed and each person enters
  only their token; the API is called at the internal address, links use `DOCS_OPENTODO_PUBLIC_URL` (also OpenTodo's
  base address), the webhook goes to `DOCS_OPENTODO_HOOK_URL` (`http://docs:8080`), allowed in OpenTodo on its first
  start (`DOCS_TODO_WEBHOOKS_PRIVATE`). The first account needs OpenTodo's setup code (`DOCS_TODO_SETUP_CODE`). More
  OpenTodo settings in `opentodo.env`. Backup sets take OpenTodo's data along (`DOCS_BACKUP_OPENTODO`): a consistent
  copy of its database while it runs plus attachments and push key, in OpenTodo's own backup format, restored with
  `opentodo restore`. In `examples/team-full.env`.

### Desktop app

- **Archive as a drive** (owner, 2026-12-28: „das Laufwerk wäre mir lieber, aber dann dort diese virtuellen Ordner mit
  Schlagworten … sodass ich mich nach und nach zu dem einzelnen Dokument durchklicken kann“): per profile the app shows
  what the person may read as virtual folders – Tags (drill-down: in A the tags below A and the tags A's documents also
  carry, A › B › document), Correspondents, Types, Years (with tag sub-folders). Windows: a Cloud Files sync root
  ("Docs (profile)" in Explorer's navigation pane, placeholders loaded on open, online only by default, free up space;
  crate `cloud-filter`, MIT); Linux: FUSE (crate `fuser`, MIT, no libfuse); macOS not yet. Read only: delete, rename
  and move are refused with a note; files dropped into "Eingang" go to the upload queue; originals are never written.
  Reading needs a new **read scope** on the device token that the person grants per device under Settings › Desktop
  app (off by default, revocable on its own, logged; the app asks with `/settings#device_read=<id>`). Commands
  `drive.list` and `drive.change` (REST `/api/v1/device/drive`, MCP), the file route `/api/v1/device/drive/files/{id}`
  (one byte range), `device.allow_read`; names safe for Windows and unique per folder; a cheap change token the app
  polls (every 30 s by default and on window focus).
- Windows, Linux, macOS (Tauri 2): Docs in its own window with profiles per person, a watched folder per profile
  (sub-folders become tags, offline queue), Send to › Docs, scanner (WIA; `scanimage` on Linux/macOS), tray and
  autostart. Two modes: client of a Docs server (revocable device token, only uploads into the own space, confirmed
  under Settings › Desktop app; behind Authelia only the device paths pass) or "only this computer" with its own
  bundled Docs on 127.0.0.1 behind a per-install token (MCP address and snippets for local AI tools, configurable
  port; AI only through an outside provider or the subscription agents). Connected apps are not in backups. Installers
  from the manual workflow `desktop.yml` (unsigned; Windows `.exe`, Linux `.deb`/`.rpm` using the system's WebKitGTK,
  no AppImage; macOS `.dmg`); crate licences in `THIRD_PARTY_NOTICES`.
- Owner, 2026-12-12 („26.04“): the Linux packages are built on Ubuntu 26.04 LTS (hosted runners `ubuntu-26.04`,
  `ubuntu-26.04-arm`) and need Ubuntu 26.04 or a distribution with at least glibc 2.43 and WebKitGTK 2.52 (Debian
  12/13 and Ubuntu 22.04/24.04 no longer).
- Owner, 2026-12-12 („Python kleiner“): the bundled Python is python-build-standalone's `install_only_stripped` (the
  same files without debug symbols, Windows without `.pdb`): the Linux x64 server bundle shrinks from 477 MB to 327 MB
  (xz-compressed 91 to 71 MB); the licence audit finds the same libraries.
- Fourth review: the own Docs gets the app's socket (Unix) and must prove it knows the token before it gets anything;
  data folder 0700 and umask 077; a lock file ends a Docs left over from a crash. AI tools get their own token, valid
  only for `/mcp` (changes become proposals). Only Docs itself refuses a file (413/415/422); unreadable files are
  skipped, a file Docs has is never sent twice, a file changed while sending stays; uploads stream with a size check.
  Profiles: a browser store per profile on macOS 14+, removal deletes queue and sign-in and ends the device token
  (later when offline), reconnecting ends the old one; plain `http://` outside the home network needs a confirmation;
  the window stays on its Docs; keychain errors and a damaged `config.json` are shown, never silently replaced.
  Device tokens end after a year without use; administrators remove any person's desktop app.
- Owner, 2026-12-14 („1. ok“): **updates.** The app reads `latest.json` of the published GitHub release shortly after
  the start and once a day (Settings › About: *Check for updates*, on by default, *Check now*; only that request goes
  out). A newer version shows in the tray and as a card; Windows and macOS builds with the updater key install it on
  one click (signature bound to the version, the own Docs stopped cleanly first, then restart), never by themselves;
  builds without the key and Linux show *New version* with a link. The workflow writes `latest.json` into the draft
  release and, with the repository variable `TAURI_UPDATER_PUBKEY` and the secret `TAURI_SIGNING_PRIVATE_KEY`, the
  signed update files. `DOCS_DESKTOP_MIN_VERSION` (in `/api/v1/device/me`) lets a server ask connected apps for a
  newer version.
- Owner, 2026-12-14 („2. ja“): **preset server for rollouts** – `docs-desktop --server <address>` or a
  `docs-desktop.json` (`server`, optional `label`, `local_allowed: false` hides "only this computer"; the Windows
  installer copies one lying next to the setup `.exe`): the first start without profiles makes that server profile and
  goes straight to the pairing code, with the same checks as typed in; existing profiles are never changed.
- Owner, 2026-12-14 („Ja“): **HTML to PDF in "only this computer"** with the system's web view (WebView2, WKWebView,
  WebKitGTK), no browser shipped: the app offers its own Docs Gotenberg 8's `POST /forms/chromium/convert/html` and
  `GET /health` on 127.0.0.1 (random port, a new secret per start as basic auth, handed over as `DOCS_RENDER_URL`); a
  hidden window per page, JavaScript off, private, nothing loaded from elsewhere (own scheme with a
  Content-Security-Policy, no navigation; on Windows every other request answered 403), A4 by default, 20 MB, 30
  seconds, one page at a time. The LibreOffice route answers 404, so Office files keep their text. *This computer*
  shows *HTML view: on*.
- Owner, 2026-12-28 (from the comparison with Paperless AI Desktop, item 1): **several watched folders per profile**,
  each with its own tags, correspondent, document type, custom fields and sub-folder levels (as the folder script),
  exclude patterns (defaults `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak`, `*.lnk`), an on/off
  switch and a choice for sent files: *leave them* (default for a new folder), *move to a sub-folder* (the folder of
  older settings keeps this) or *delete*. The app remembers each file's SHA-256 per profile and asks Docs once per
  round which new files it holds already (`device.has_files`, only among the documents the person can see): renamed
  and copied files are not sent again, a file changed in place becomes a new version of its document (`version_of`
  on the device upload; only the person's own documents, else a new document). Each folder shows its last look, last
  file and errors; *Check now*.

### AI

- One service per job (suggestions, questions, replies to letters, text recognition, semantic search): local models
  in the stack, Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, an own OpenAI-compatible service, or a coding
  agent with a subscription (Claude Code, Codex, OpenCode over ACP). Services outside the network only after
  confirmation. Every function as a REST route and an MCP tool; agents act as the asking person and only propose.
- **Skill for AI agents** (owner, 2026-12-12: „… ein Skill für einen Agenten, dass der dann passend mit unserem Tool
  interagieren kann und liefer das dann über MCP mit aus.“): `skills/docs/` in the Agent Skills format teaches an
  agent rights and proposals, search, classifying without teaching Docs wrong things, the recognition pitfalls,
  objects and costs, bank files and currencies (never adding amounts in different currencies). Delivered as MCP
  resources `docs://skill/…`, the MCP prompt `docs_skill`, the command `agent.skill` (REST and MCP tool, also as ZIP),
  the download `/api/v1/agent/skill.zip` (Administration › AI) and in the agent container's home (Claude Code's skill
  folder, `CLAUDE.md`, `AGENTS.md`); the MCP instructions point to it. A test keeps every tool name and kind in it true.
- **AI symbol in the search field** (owner, 2026-12-14: „zeig mir im Schfeld rchts ein AI/KI symbol an, wenn AI
  vorhanden ist unf fragen in der suchleiste beantworten kann“): *✦ KI* / *✦ AI* at the right inside the search field
  when a question would get an AI answer for the signed-in person – `ask_ready` on `GET /me`, by the rules of the command
  `ask` (job set up, confirmed when outside the own network, the agent included; the person's rights and the forced
  password change), read from the settings without a network call. Hover or focus explains it; a click asks the text
  as a question (`/documents?q=…&ask=1`), also when it does not sound like one. Hidden otherwise; in the demo shown.

- **AI at the document** (owner, 2026-12-28, from the Paperless-AI comparison: „Der Rest finde ich praktisch“; „Dass
  wir Fristen finden, extrahieren, zugänglich machen, habe ich gedacht, ist schon“):
  - *Ask* on a document and *Ask about these documents* for up to 20 ticked ones: a conversation with follow-up
    questions (kept in the browser tab only), answers citing passages and pages as [1], [2]; only documents the person
    may read; long texts cut to the passages that fit the question. Command `document.ask` (REST and MCP).
  - *AI may suggest* per custom field (with a hint): the model proposes values for empty fields when a text is read,
    with *Suggest fields* and as a batch action; checked by the field's type, shown as ✦ suggestions, taken with one
    click, never over a value that is set (person, workflow, folder name, mail marker); values people set in the space
    are the examples.
  - *Deadlines and appointments* beyond the due date: notice, objection and expiry deadlines and appointments with
    time, found by rules when a text is read (the model on request), on the document page and in the stack's details;
    *Create reminder* (with "To") puts them into reminders and the calendar feed; dismissed ones stay dismissed; a
    search in existing documents runs in the background (Settings › Reminders). Schema step 8.
  - *AI hints* per space or document type (Settings › Filing): used in the prompts of suggestions, fields, deadlines
    and questions; administrators or the sole user edit them, agents propose; in the backup.

### Sign-in

- `DOCS_AUTH=none`: one person, no password, this machine only.
- `DOCS_AUTH=local`: login card with password (at least 10 characters, scrypt), sessions on the server, change
  password, sign out, sign out everywhere; one-time passwords from an administrator (confirmed with their own
  password) to be replaced at the next sign-in; emergency `python -m app.auth set-password <login>`; slow-down per
  login and address after wrong passwords, without letting anyone lock someone else out. First administrator from
  `DOCS_ADMIN_LOGIN` / `DOCS_ADMIN_PASSWORD`.
- `DOCS_AUTH_PROXY=authelia`: in addition Authelia in front of the public site with its second factor; Docs manages
  the people and writes Authelia's user file, so one account and one password work both ways; session times from env;
  a reset, switching off and "sign out everywhere" also end the Authelia sessions Docs has seen; administrators see
  Authelia's messages when no mail is set up; signed links (calendar, reminder buttons) pass Authelia.
  `DOCS_AUTH_PROXY=external`: another service (Authentik) manages the people.
- The `Remote-*` headers count only from Caddy and NPM of the stack (`DOCS_TRUSTED_PROXIES`) together with
  `DOCS_PROXY_SECRET`, which only their forward-auth step sends; Docs does not start without it.
- The built-in second factor of the prototype (passkeys, TOTP) was removed in favour of the sign-in service.
- Shared devices: waiting scans belong to their person; signing out asks what to do with them and forgets the intake
  link and the scan in progress.

### Security

Six reviews of the prototype (and a seventh in three parts: 6a ERP link and sign-in, 6b parsers and mail, 6c pages and
search) were worked through before the release; in short:

- **File encryption** (owner, 2026-12-22, chose encryption „In beiden“, Vereinsheim and Docs): originals, previews, copies
  and quarantine can lie encrypted on the disk (AES-256-GCM); Administration › Backup › File encryption. On for new
  installations, a switch for existing ones; the files that are there are changed over in place in the background, both
  ways, and stay readable. Key `DOCS_FILES_KEY` or `<data>/files.key`, a new one takes over by being put first. Backup sets stay
  readable; `tools/docs-decrypt.py` reads the storage without Docs. The database (texts, titles, search index) is not
  encrypted. An older version no longer starts on an updated database.
- Rights checked on every command (administrators, people only, shared master data, the object's space, groups);
  errors carry a machine-readable `code` and a text in the reader's language.
- Sign-in only over https (`DOCS_INSECURE_COOKIE=1` as the exception), HttpOnly SameSite=Strict cookie, host check
  against DNS rebinding (also for MCP), no cross-site writes, API docs and the share target only for signed-in people.
- Files from outside: whole-file checks first, optional sandbox without internet and virus scanner; what cannot be
  checked goes to the quarantine, which administrators release or discard (agents may only propose).
- Mails and Office files are parsed in the sandbox too: XML without DTDs or entities, every part read with a size
  limit, repeated empty spreadsheet rows not expanded, a mail's HTML only as plain text. A PDF's password reaches the
  sandbox only in a request header and is stored only when remembered, encrypted; the unlocked copy is checked like a
  new file.
- HTML is never opened by a browser engine in Docs: only the optional renderer (profile `render`) turns it into a PDF,
  in its own read-only container without internet, with JavaScript off, host names resolving to nothing and limits
  for size, time, memory and processes; the PDF is checked like a new file.
- Outgoing requests to addresses people enter refuse internal addresses unless an administrator lists them, and
  connect to the address that was checked.
- Intake port and mail receiver: code format check, bounded reads, rate limits, a Unix socket to Docs; the intake page
  has its own CSP. Folder sources only inside the consume root.
- Counts, the audit log and proposals show each person only what they may read or decide; letters waiting in the
  shared inbox stay out of objects and payment checks until they are assigned. The shared inbox never learns the sender
  as recipient; CSV formulas in `index.csv` are neutralised; removing a right takes effect at once.
- Containers read-only as uid 10001 without capabilities, with memory, process and `/tmp` limits; AI reader and virus
  scanner without internet.
- The agent (subscription) runs in its own container (profile `agent`): no `/data`, no database, no `.env`, no
  network to Docs. Docs asks a relay there over a Unix socket to start one of the fixed commands; the agent reaches
  Docs' MCP tools only through a second socket with a short-lived agent token. The agents run under their own uid
  10002, the relay as 10001 with only CAP_SETUID/CAP_SETGID. Codex and OpenCode are restricted like Claude Code (no
  shell, files, web or sub-agents, only Docs' MCP tools; fixed settings written before every start, Codex read-only
  with managed requirements in the image); Administration › AI warns where Docs cannot confirm the restriction. Without the
  container the agent runs inside Docs, shown as a warning.
- Web app (fourth review): the upload target is named at every upload button, on the drop zone and in the toast, lasts
  one session and resets on sign-out; only a navigation from the share menu is a share, the dialog names the app it
  came from, files Docs would not take (type, size) are marked and never sent, and a share made after signing out
  stays the last person's; the browser's back button asks before leaving unsaved changes; the desktop pairing key
  travels in the URL fragment; known Microsoft 365 errors in clear words with the trace ids under "Details".
- Build: the desktop workflow runs by hand only (a draft release only on request), with every download pinned (actions
  by commit, Rust, python-build-standalone, Tesseract and tessdata by SHA-256).
- Fifth review: a set restored into an installation that was started once keeps its objects and costs (built-in
  tags, types, object kinds, views, workflow templates and the first administrator are matched by login, name or code,
  references rewritten; rows that cannot be restored are listed); the database-copy restore removes connected desktop
  apps; the export of the removed contract and account tables comes back with a restore; a bank-looking file never
  stops a document from being stored (non-finite and absurd amounts refused, a corrected type or date kept on
  re-reading); amounts NaN, Infinity and beyond the column are refused; object costs in different currencies get a
  total each; the period of a bill is its accounting period ("Vorjahr 2023" is no year of the bill); a migration step
  is one transaction on SQLite too; the texts say exactly what the AI token may do.
- Sixth review: the texts say what an agent's short-lived token does (propose tools propose, other writes run, people
  only refused); a document's and a cost's currency is an ISO 4217 code (`bad_currency`; an empty cost currency is the
  object's main one); a bank file has one total per currency (`total_others`); the rules read English, Swiss and
  French amounts, know EUR, CHF, USD and GBP on word boundaries, and no longer call reminders and credit notes
  invoices or tax and insurance letters plain letters; an object's confirmed cost is set aside, never deleted, when its
  document loses the tag, and comes back with it, and reading objects writes nothing; retention is only extended by
  saving (`retention_shorten`), earlier or none is the correction `document.retention` with a reason (for agents a
  proposal); the objects CSV and a restore's notes are in the reader's language.
- Review 6a (ERP link and sign-in): an app's space cannot be shared with a person or a group, administrators included
  (400 `app_space`), stray memberships and group rights there grant nothing and are removed at start (logged), and no
  other path (reminders, PDF passwords, imports) treats anyone as its reader; `file.inspect` suggests only from what
  was learned in the caller's own space; the history of a purged ERP document shows only that something happened; the
  clean-up of unbound documents trashes only what is still unbound at that moment, and a late bind brings back only
  the clean-up's trash (409 `in_trash` for a document the app deleted itself; the purge keeps a bound one an older
  version trashed); `DOCS_APP_TOKENS` refuses the names `docs` and `system` (logged at start) and compares tokens in
  constant time; after a failed can-read the ERP is not asked for 5 s and one question takes at most 5 s; a search in
  the ERP's documents asks the ERP page by page until 500 hits are allowed; one space per app and one number per
  version are unique indexes (mended at start), and the same file sent twice at once for the same reference is stored
  once.
- Review 6b (parsers, mail, locked PDFs): the date and invoice-number rules are linear (100 kB of digits followed by
  blanks took hours, now well under a second; a sweep over every pattern also bounded the mail quote-line check, the
  date labels and typed addresses); without a sandbox files are read in a child process with the sandbox's
  limits (`DOCS_READ_LIMITS`, not on Windows; text recognition is asked back from Docs and not counted); pages are
  rendered within 25 megapixels, a compound file's FAT cannot outgrow the file, Office files have per-part, per-file,
  element and sheet limits, HTML mail bodies become text in linear time; whatever a mail contains it is stored (a part
  that cannot be taken out is named, the mail kept as it came) and a mailbox passes over a mail after three failed runs;
  the sandbox serves `msg_parts` and takes PDF passwords with umlauts (base64), a sandbox that does not answer counts no
  wrong attempt and logs nothing of the password; an Outlook item's attachments get at most its size; e-invoice
  amounts that are no decimal numbers are left out with the warning `bad_amount`; XML from outside is refused with a
  DTD in any encoding (UTF-16 slipped past).
- Review 6c (pages, custom fields, search, updates): a dry run never changes anything (a merge or incomplete-scan
  undo with `dry_run` only previews; a real undo by an agent stays a proposal); a long Chinese or Japanese text no
  longer breaks PostgreSQL's full text, its backfill or the start (body cut by the bytes of distinct words, a refused
  document indexed by its title, backfills never overwrite a newer entry or page state); an ASN read from a scan is
  filed only when it looks like a label of its range and lies within `DOCS_ASN_READ_WINDOW` of the next number (else a
  suggestion to check), QR labels of every range are read and checked within their range, and a cleared ASN moves the
  next number back, never onto a printed label (`printed_to`); merging with the sources to the trash keeps the latest
  destroy date, the paper place, notes, own fields, reminders and links (undo takes them back); ASN conflicts, intake
  notes and linked-document titles name another document only to a reader who may read it (service tokens: their
  app's only); send by mail counts the hourly limit per person and per token, checks the size before reading and
  turns line separators in subject and file names into spaces; amounts are never compared across currencies in
  duplicate facts and workflow money conditions; NUL characters, out-of-range ASNs and years and odd currency types
  answer 400/422 instead of 500; upper bounds for split parts, merge documents and list filters; the paper settings'
  prefix must not be another range's.
- **PDF test collections** (2026-12-15, `scripts/pdf_corpus.py`; 4,152 files from pentest PDFs, sample-files.com, the
  PDF Association's examples and corpora it lists: veraPDF, BFO, Cabinet of Horrors, pdf.js regression files, "worst
  PDFs", a CVE proof of concept): no network request, no program started, every original bit for bit, no reader crash
  outside its child process. Fixed: a file that took a reader to its limit is not rendered again for each page step
  (a tiling pattern of 688 bytes kept Docs busy for about 6 minutes per upload and 2 minutes per page view); embedded
  files are found by their file specification, the document's list of them or a portfolio, not only by the optional
  `/Type /EmbeddedFile` (a portfolio of PDFs with JavaScript and PDF/A-3 attachments were stored as clean); a 3D model
  with a script (`/OnInstantiate`) goes to the quarantine, 3D without one does not; a PDF that pypdf cannot open but
  PDFium repairs keeps its text; what was entered in a form's fields is read with the text (search finds it).

### Operation

- **Export folder** (owner, 2026-12-15: „export wie bei paperless?“ – „ich möchte alles“ – „export ist quasi ein
  lebendes backup das ich als html archiv nutzen kann?“): Administration › Backup › Export folder keeps
  `DOCS_EXPORT_DIR` (Compose `./export`) up to date: originals bit for bit named by a pattern (`{space}/{year}/{date}_{title}`
  and more), `index.html` to search offline, `index.csv`, `docs.json`; optional machine-made copies in `archive/`, as
  shown where pages are turned or a searchable PDF of every document (`archivepdf.py`: pages copied unchanged,
  Tesseract's `textonly_pdf` layer on pages without text; no OCRmyPDF). Incremental (`.docs-export.json`), only its own
  files are removed; a file that fails is tried again hourly, not on every run; searchable copies are offered only with
  Tesseract installed (400 `no_ocr`); commands `export.settings`, `export.settings_save`, `export.run`; in the
  configurator as `DOCS_EXPORT_PATH`.
- One `compose.yaml`, everything controlled by the env file: profiles `postgres`, `ai`, `ocr-ai`, `sandbox`,
  `clamav`, `intake`, `mx`, `caddy`, `npm`, `authelia`, `agent`. Caddy chooses its sites from env (home network on
  its own port with an internal CA, public intake, public app behind forward auth); Nginx Proxy Manager with ready
  snippets. Every variable in `.env.example` and in the README's configuration table.
- Examples in `examples/`: `single.env`, `team-lan.env`, `team-full.env`, `exposed-caddy.env`, `exposed-npm.env`
  (the team and exposed ones with `DOCS_LANGUAGE=de`).
- Images `ghcr.io/qwertz098/docs-api:0.1.0` (amd64, arm64) and `0.1.0-agent`, built by hand (*Publish image*);
  `start.bat` for Windows without Docker.
- Page pictures are rendered one at a time: PDFium is not thread-safe, and two at once (the stack fetching ahead, a
  document's pages loading side by side) crashed the server process when no sandbox is set up.
- SQLite: a database connection goes back to the pool without a query still open on it. A result not read to the end
  and kept alive past its request held the connection on the database as it was then (the pool's rollback does not end
  it), so every fifth request missed newer rows – a fresh sign-in answered 401 – until a restart.
- Schema versions: an own migration table (`schema_migration`) with the baseline of 0.1.0; later changes come as
  numbered steps (step 2: contracts and accounts exported and dropped); a database newer than the program is refused.
  New tables, nullable columns and indexes on existing tables are added at every start.
- **Safe updates** (Paperless comparison no. 9): before the numbered steps run on a database with data, a backup set
  `<date>_before-update-<from>-to-<to>` is made with the normal backup (not for a new, empty database); if it fails
  Docs does not start and says why, `DOCS_SKIP_PRE_MIGRATION_BACKUP=1` skips it. The last update is shown in
  Administration › Backup and `system.info`. Old environment variable names keep working with a warning (none renamed so
  far); retired ones (`DOCS_REMIND_DAYS`, `DOCS_REQUIRE_2FA`, `DOCS_PAIN_XSD_DIR`, `DOCS_IMAGE_SUFFIX`) are named at
  startup with what replaced them. "What's new" once per person after an update (`system.whats_new`, short texts per
  CHANGELOG section in seven languages).
- Example addresses in the help and the mail-in form use `example.net`/`example.org` instead of real mail providers.
- Backup: readable backup sets (index.html, CSV, JSON, originals, checksums, `SPEC.md`), scheduled full or
  differential and rolling, to a folder, WebDAV or any rclone remote; integrity check of every original before each
  backup; restore in the app or completely from the command line. `data/<table>.json` holds every table with user
  data, so the restore without a database copy (PostgreSQL) brings everything back with the same ids; stored secrets
  stay encrypted with the installation key; sessions, agent and device tokens, intake links, calendar feeds and secret
  mail-in addresses never come back as valid.
- Documentation: README with the architecture, sign-in and desktop diagrams (Mermaid, also as pictures in the help),
  help in seven languages for every page.

### Homepage and configurator

- **Nginx Proxy Manager in the configurator** (owner, 2026-12-16: „der konfigurator soll mir im falle von nginx proxy
  manager auch dessen konfiguration ausgeben“): every proxy host with its name, target, switches and the text for
  *Advanced* to copy; the intake and OpenTodo hosts are asked for with NPM too.
- **Configurator** (owner, 2026-12-14: „eine all in one html die mir die compose bzw. Env zusammenstellt“): one
  self-contained HTML file, German and English, that puts together the `.env` for `compose.yaml` – every service
  (Compose profile) and setting with a short explanation, shown only where its service or switch is on, checked as you
  type, with warnings (ports open past the firewall, http on the internet, Authelia without a proxy, example domains
  …) and the commands to run. Opens on the defaults; the five setups of `examples/` are shortcuts (with Undo), an
  existing `.env` can be imported. Secrets are rolled in the browser (`crypto.getRandomValues`) and kept only if asked;
  the page makes no request at all. `compose.yaml` itself stays one unchanged file: the page links it at the version it
  was built from and copies it to the clipboard, with the files it mounts (`caddy/`, `npm/`, `authelia/`).
  `site/options.json` is the one list of settings; `backend/tests/test_site_options.py` keeps it in step with
  `compose.yaml`, `.env.example`, `examples/`, the code and the README.
- **Homepage** for GitHub Pages (`site/`, built by `scripts/build_site.py`, published by hand with *Actions › Homepage*):
  what Docs does with the screenshots, the demo, installation, the configurator, licence; German and English, no
  trackers, no fonts or scripts from other hosts.
- **Install is the one way in** (owner, 2026-12-15): the homepage has one *Install* button (no button of its own for
  the configurator); the configurator is the first step on the Install page and keeps its own entry in the navigation
  (and is still downloadable as a single file). The README names the website at the top.
  The website no longer names `start.bat` as a way to install: Docker Compose and the desktop app remain, the desktop
  app's mode "only this computer" being the way without Docker (the file `start.bat` itself is unchanged).
- **Configurator explains the choices:** every profile and the options that are a real choice carry a folded *When,
  when not?* with when to use it, when not, what it costs (memory, containers, upkeep) and what it needs (`guide` in
  `site/options.json`, facts from README, `.env.example` and `compose.yaml`). Texts of the site and the configurator
  reworded plainer, same content.
- **Configurator, folders and follow-up fields** (owner, 2026-12-15: „ja, Konfigurator-Erklärung ergänzen“): the
  Paperless import folder is the folder `document_exporter` writes (with `manifest.json`), neither *data* nor *media*,
  with the command to make it; the Papra import folder is the app-data folder itself (`db/db.sqlite`, `documents/`),
  or the API when Papra encrypts its files. Telegram and WhatsApp say that the chat id or phone number is set per
  person in Docs (Settings › Reminders) and how to get it. A field that shows further fields once filled says which
  (mail server: port, STARTTLS, user, password, sender).

### Development

- `scripts/pdf_corpus.py`: robustness run against public PDF test collections at pinned commits, in a cache outside
  the repository (licences mixed, never committed); not part of the test suite.
- Backend tests (pytest) on SQLite and PostgreSQL, ruff, mypy; web unit tests (vitest), oxlint; end-to-end checks
  (Playwright) of Android sharing, objects and bank files, the fourth review's fixes, batch editing, the phone by
  touch, mails, locked PDFs and letter dates, pages (turn with the orientation detection, split, merge, possible
  duplicates, separator sheet; desktop, Pixel 7 and 390 px), and of updates, versions, sending by mail, the "changed"
  trigger and the Stack under a sideways touch swipe in desktop Chrome; desktop unit tests (cargo). An update test
  (marker `upgrade`) fills a database at the schema of 0.1.0 (`tests/data/schema-0.1.0-*.sql`, made from that
  version's code) and updates it on SQLite and PostgreSQL. A learning test suite (marker `learning`, part of every
  run) measures on a synthetic corpus how suggestions, shared-inbox recipients, cost categories and mail markers
  learn, and prints an accuracy table. The backend is split by area with one command registry behind REST and MCP.
- **Everything over API and MCP** (owner, 2026-12-12: „Alles immer über api und mcp.“): every function is a command
  (REST and MCP with the same rights); password change and reset, the sign-in service's messages, the desktop app's
  sign-in ticket, its "who am I" and "disconnect", the bank code file and the payment codes became commands, and every
  command is an MCP tool (those only a person may run answer `people_only`). The routes that cannot be commands
  (browser sign-in cookie, file streams, the intake port, static files, health) are listed with the reason in
  `api.NOT_COMMANDS` and the README; a test checks the app's routes, every API path the web app calls, the MCP tools
  and the README list.

### Licence

- Apache-2.0 (`LICENSE`, `NOTICE`). `THIRD_PARTY_NOTICES` lists every third-party component (Python and web packages,
  the libraries bundled in their wheels, the desktop crates, and Debian, Python, Tesseract and rclone in the image)
  with licence, copyright line and licence texts; shipped in the image under `/usr/share/doc/docs/`.
  `scripts/check_licenses.py` and `npm run licenses` fail on any licence outside MIT, Apache-2.0, BSD, ISC, Zlib and
  the decided exceptions (MPL-2.0 when used unmodified, PSF-2.0, MIT-0, 0BSD, CC0-1.0, MIT-CMU for Pillow; the Noto
  CJK fonts under OFL-1.1 loaded on demand; Tesseract with its LGPL/GPL-2 libraries as a separate program in the
  Windows desktop installer). Gotenberg (MIT, profile `render`), like ClamAV (GPL), runs only as its own container
  from its own image; Docs ships none of its parts.
