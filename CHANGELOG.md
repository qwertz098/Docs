# Changelog

Semantic versions: `MAJOR.MINOR.PATCH`; Git tag `vX.Y.Z`, image tag `X.Y.Z` (never `latest`).

## 0.1.0 – 2026-12-11

First release.

### Features

- **Intake:** upload and drag & drop, "Open with › Docs" on the PC, Android share target, iPhone shortcut; phone scan
  with corner detection, straightening, filters and several pages to one PDF; scans that cannot be sent wait on the
  device (waiting scans: retry, save as PDF, delete); mail-in addresses `tag1+tag2+person@domain` (typos recognised,
  unknown words only suggested) with an own mail receiver; IMAP mailboxes (SSL/TLS, STARTTLS); scanner and WebDAV
  folders; a personal intake link with its own small app, which also opens without network; import from
  Paperless-ngx (export, zip, API), Papra (data folder, API) and Docs backup sets. The scan's pixel work (corner
  detection, straightening, filters) runs in a Web Worker, so the page stays responsive; browsers without
  OffscreenCanvas run the same code on the main thread and get the same pages.
- **Sharing from the phone:** on Android (Chrome, Edge, Samsung Internet; Firefox cannot be a share target) the
  installed app takes every file type Docs stores (the list comes from the server's file check) plus shared text or
  links, which become a note. The service worker keeps each share in the waiting queue on the phone first, so nothing
  is lost without network or with an expired sign-in; nothing is sent before the person says so: a short dialog asks
  for title, tags and space ("Send", "Send as it is"), closing it leaves the share unsent under "Waiting scans" with
  Send and Delete; the share goes the normal upload path and only under the account of the person last signed in on
  the device – a share made while nobody was known is offered to the next person who signs in. The installed intake
  app is a share target of its own (queue in the intake app, also when only the intake port is open; its dialog names
  the files with Send and Delete); without a service
  worker both servers take the share themselves (`/share`, `/i/<code>/share`, same limits and checks). The upload
  takes an optional title and tags. iPhone: a step-by-step guide in the help to build one's own shortcut with the
  personal intake link (no ready-made shortcut). Names Docs gives (a note without a usable title, a file without a
  name) are in the person's own language.
- **Stack:** suggestions for title, date, amount, due date, correspondent, type and tags, each marked "found in the
  text" or "please check"; filing takes only sure values; editable on the card; keys (→/↵ file, ← later, Del trash,
  Z undo, 1–9 tags) with the card or page focused; swipe left/right with a finger; on narrow screens the details
  float over the document.
- **Order and search:** tags with groups and matching rules, correspondents, document types; views as tiles (to do,
  unpaid, tax this and last year, contracts, statements, paper originals, own views); word and semantic search,
  questions with cited sources; paging; export of all hits as ZIP with a list; large in-app viewer; drag out to the
  desktop.
- **Contracts & accounts:** account, loan, pension, insurance, savings with documents, deadlines and value history
  (values from text are proposals); statement files (CAMT.053/052, MT940, CSV); payment matching as proposals; SEPA
  transfer files (pain.001); GiroCode; offline IBAN check with the own history.
- **European banking:** IBAN check for all 127 IBAN countries (length, structure, check digits; national check digits
  of the account number for 13 countries) with a built-in bank directory for 46 countries (bank name, BIC; data of the
  schwifty project, MIT); the Bundesbank bank code file stays optional and wins for German IBANs. CSV statements of
  any bank: a column mapping per account (dates, amount or debit/credit or a debit/credit mark, currency, name, IBAN,
  purpose, reference; date and number format, encoding, delimiter, header line), presets for German, Austrian, Swiss,
  French, Dutch, Italian and Spanish exports, an unknown layout asks once with a preview and is remembered.
  Currencies (ISO 4217) for accounts, bookings and contracts, amounts shown with their currency; pain.001 and the
  GiroCode refuse other currencies than euro. Swiss QR-bill per invoice (CHF/EUR, QR and creditor references, the
  code with the Swiss cross); payment QR codes (QR-bill, GiroCode) read from a scanned invoice (zxing-cpp,
  Apache-2.0). Country setting (default from the language) with the tax year of the tax views (UK from 6 April,
  Australia from 1 July, New Zealand, India and Hong Kong from 1 April, South Africa from 1 March). IBAN problems,
  warnings and match reasons in English or German by the reader's language.
- **Paper:** archive serial numbers, boxes, labels, destroy dates. **Workflows** as a toolbox (when – if – then,
  buttons). **Reminders** by e-mail, push, phone calendar (address valid for a year, renewable), Telegram, WhatsApp,
  ntfy, webhook.
- **Reminders to people, spaces and groups:** reminders on a document, the "Remind" step of workflows and contract
  deadlines have a **To** field: a person, everyone who may read a space or only its writers, a group, or (workflows)
  the people of the document's space; empty means the person who set it up (workflows that come with Docs and
  contract deadlines without To keep going to the space's writers). Recipients are worked out when the reminder is
  sent (who left a group in between gets nothing), each person once over their own channels, and only people who may
  read the document hear about it. Reminding others needs write access; agents only propose.
- **Reminders in the recipient's language:** every reminder and notification (reminders, workflows, contract
  deadlines, calendar link, failed backup, integrity findings, test message) is written in the language the person
  uses the app in, stored per person when chosen (`POST /account/language`); otherwise the installation's language
  (`DOCS_LANGUAGE`, default English). Names and messages of the shipped workflows are translated, own texts stay.
- **Reply to a letter:** on a letter, "Reply" reads the sender's address, references (customer, invoice and contract
  number, file reference, date), the request, a deadline and the language; asks what is missing (agree or object and
  why, which date, confirmation of receipt); writes the draft in the letter's language (seven languages) with the own
  address of the space (new setting per space), place and date, subject with references, body, closing. Editable;
  as a newly made PDF (Latin script; Chinese and Japanese as text) or as text for a mail; filed as a new document
  linked to the letter ("Reply to" / "Replies"), status tag `reply`, optional reminder for the deadline. The AI job
  "Replies to letters" (own settings or those of suggestions) is optional: without it rules and templates. An AI
  outside the network needs the confirmation in Settings › AI and a yes for each letter; the own address never goes to
  a model. Only people who may read the letter and write in its space can reply; agents prepare and draft, filing is
  a proposal.
- **People and spaces:** personal spaces and entities (household, company) shared to read or write; an
  administration group (people, AI, backup, import, quarantine, bank codes).
- **Groups:** administrators create groups and manage their members; a group gets read or write on entities (and on a
  personal space when its owner allows it), members inherit it and the higher right counts; every rights check
  (lists, search, questions, counts, log, export, proposals, MCP, notifications) follows groups, and a removal counts
  at once. With `DOCS_AUTH_PROXY=external` a group can take its members from the sign-in service (same name); with
  `authelia` Docs writes the group names into Authelia's user file.
- **Central scanner:** a folder source can be the **shared inbox**: the recipient is read from the recipient's
  address block only (the lines above the recipient's postcode line – never the sender's letterhead or return line,
  never the body; a name in the text makes a candidate at most), matched against people, entities and name variants
  learned from assignments; sure goes straight into the recipient's space, unsure waits in the shared inbox
  (administrators only by default, or all members – the setting says that then everyone may assign anything). One-click
  assign with undo teaches the matcher; a learned variant decides alone only after two identical assignments; "wrong
  recipient" sends a document back and unteaches. The shared inbox loads in one request. **Personal drop folders**
  `/consume/personal/<login>/` for every active person, filed into the personal space, sub-folders as tags;
  `DOCS_CONSUME_DISPLAY` shows them as the scanner share people know (`\\nas\scan`).
- **Mail-in:** per person own addresses and allowed senders, each kept by the person themselves; a new own address
  counts only once confirmed (a link sent to it when outgoing mail is set up, else an administrator), the account
  e-mail is always the person's, and no answer reveals whose an address is. Optional **secret personal mail-in
  address** (`anna.k7x2m9q4@…`), and markers honoured only on mails to it (forged senders, S15). A shared-inbox address
  (`eingang@`, `inbox@`) where the letter decides the recipient; forwarding markers `@name` and `#tag` in the subject
  or the first lines (only from a confirmed own address, `@name` only into a space that person may write; unclear or
  not allowed decides nothing – the person in the address keeps the mail with a note; only mail to the shared-inbox
  address waits there), also in IMAP mailboxes.
- **Learned, visible and correctable:** Settings › Learned lists per space what Docs learned – the words tags,
  correspondents and document types are recognised by (with the documents they come from, uses, last use and
  corrections), shared-inbox recipient variants and CSV column mappings; every entry deletable, every section
  resettable per space, with undo; administrators also see every recipient variant. Document types learn like tags.
  "Why these suggestions?" on the stack card names the rule, the name or the learned words with a link to the entry.
- **Spaces in the web app:** the document page shows the space and moves the document to another space the person
  may write in; readers get a locked page; uploads, scans and shared files go to the space chosen under "Store new
  documents in"; documents filter by space.
- **CSV statements without wrong amounts:** the decimal sign and the date format are inferred from the data (also for
  unknown layouts); an amount must fit the decimal sign (the other sign only groups thousands in threes); values that
  read two ways and dates that fit two formats block the import until the person confirms (or a country preset
  settles them).
- **Backup:** readable backup sets (index.html, CSV, JSON, originals, checksums), scheduled full or differential and
  rolling, to a folder, WebDAV or any rclone remote; integrity check of every original before each backup; restore
  in the app or completely from the command line.
- **AI:** one service per job (suggestions, questions, replies to letters, text recognition, semantic search): local models in the stack,
  Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, an own OpenAI-compatible service, or a coding agent with a
  subscription (ACP). Services outside the network only after confirmation. Every function as a REST route and an
  MCP tool; agents act as the asking person and only propose.
- **Languages:** English, German, French, Spanish, Italian, Chinese, Japanese, with the help in all of them.
- **Microsoft 365 as a source:** OneDrive (personal, work or school) and SharePoint libraries over Microsoft Graph
  with the owner's own app registration (client id and tenant, no secret; presets `DOCS_M365_*`); device-code
  sign-in, refresh token stored encrypted and rotated; drive and folder picker or a library's address; delta queries
  (paged across runs, a fresh start when the link expires); keep, move to `Docs-abgelegt` (refused files to
  `Docs-abgelehnt`) or delete; sub-folders as tags; files above the upload limit refused before download; only
  Microsoft's sign-in, Graph and download hosts, the access token never sent to a download host. Administrators only;
  sign-in people only.
- **Outlook mail over Microsoft Graph:** every person can add their own Outlook mailbox (kind `m365-mail`) into a
  space they may write to, like an IMAP mailbox: the same device-code sign-in (`Mail.Read` to keep, `Mail.ReadWrite`
  to move, mark read or set a category), a chosen mail folder read with delta queries, each mail taken by the same
  mail-in path as IMAP (allowed senders, `@name`/`#tag`, shared-inbox address, notes for refused attachments),
  Outlook categories as tags (editable mapping, flagged = todo, optional only-category), afterwards keep, move to
  `Docs-abgelegt`, mark read or set the category `Docs`; mails already stored are recognised before download.
- **pain.001 checked before it is offered:** a built-in check of the ISO 20022 schema rules (09 and 03) plus the
  EPC/DK SEPA rules and the sums; official XSDs placed in `DOCS_PAIN_XSD_DIR` are validated as well (xmlschema, MIT)
  – they are not shipped (ISO: redistribution only with SWIFT's agreement; EPC/DK: no licence for it). Every variant
  (batch/single, instant, with and without BIC) passes the official ISO, EPC and DK schemas in the tests. Fixed: a
  transfer without a purpose wrote an empty `<Ustrd/>`, which every schema refuses. Settings › Bank codes and the help
  link the official download pages (ISO 20022 catalogue and archive, EPC SCT and SCT Inst guidelines, DK Anlage 3)
  and list the schema files Docs found. A test with a real bank is still pending.
- **Text recognition languages:** the image keeps German and English; `DOCS_OCR_LANGS` (e.g. `fra spa ita chi_sim
  jpn`) loads more at the start (service `tessdata-fetch`) from the official `tesseract-ocr/tessdata_fast` 4.1.0
  (Apache-2.0, checksums pinned; languages outside that list only from an own mirror, `DOCS_TESSDATA_URL`) into the
  volume `tessdata`; administrators install and remove them in Settings ›
  Administration (commands `ocr.languages`, `ocr.languages_install`, `ocr.languages_remove`, also for the desktop
  app). Each document is read in its own language (text layer, else the reader's language or the installation's
  country, plus English; a first page in another installed language is read again); Status lists the languages.
- **Desktop app** (Windows, Linux, macOS; Tauri 2): Docs in its own window with profiles per person, a watched folder
  per profile (sub-folders become tags, offline queue), Send to › Docs, scanner (WIA; `scanimage` on Linux/macOS),
  tray and autostart; as a client of a Docs server (revocable device token, only uploads into the own space,
  confirmed under Settings › Desktop app) or "only this computer" with its own bundled Docs on 127.0.0.1 behind a
  per-install token (MCP address and snippets for local AI tools, configurable port). Installers from the manual
  workflow `desktop.yml`; licences of the crates in THIRD_PARTY_NOTICES, section Desktop app. Its "Text recognition
  languages" button opens Settings › Administration › Text recognition languages; connected desktop apps are not in
  backups and never come back from a restore.

### Sign-in

- `DOCS_AUTH=none`: one person, no password, this machine only.
- `DOCS_AUTH=local`: login card with password (at least 10 characters, scrypt N=2^17, old hashes re-hashed at the
  next sign-in), sessions kept on the server, change password, sign out, sign out everywhere; an administrator gives
  a one-time password (when creating a person or resetting a password, confirmed with the administrator's own
  password) that must be replaced at the next sign-in, on every way in including MCP; emergency
  `python -m app.auth set-password <login>`; slow-down per login and address after wrong passwords, also across
  restarts, without letting anyone lock someone else out. The first administrator comes from `DOCS_ADMIN_LOGIN` /
  `DOCS_ADMIN_PASSWORD`.
- `DOCS_AUTH_PROXY=authelia`: in addition Authelia in front of the public site with its second factor; Docs manages
  the people and writes Authelia's user file (after the commit, retried), so one account and one password work both
  ways; every person needs a mail address; session times from env (1h / 12h / 3d); a password reset, switching off
  and "sign out everywhere" also end the Authelia sessions Docs has seen; administrators see Authelia's sign-in
  messages when no mail is set up; signed links (calendar, reminder buttons) pass Authelia, and the installed app
  finds its way to the portal when the sign-in ended. `DOCS_AUTH_PROXY=external`: another service (Authentik)
  manages the people.
- The `Remote-*` headers (and the group sync) count only from `DOCS_TRUSTED_PROXIES` (Caddy and NPM of the stack)
  together with the shared secret `DOCS_PROXY_SECRET`, which only their forward-auth step sends; Docs does not start
  without it when `DOCS_AUTH_PROXY` is set, and the public Caddy site strips the headers.
- The built-in second factor of the prototype (passkeys, TOTP) was removed again in favour of the sign-in service.
- Shared devices: waiting scans belong to their person and are sent only under that account; signing out asks what
  to do with them (send, keep for me, delete) and forgets the intake link and the scan in progress.

### Security

Three reviews of the prototype were worked through before the release; in short:

- Rights checked on every command (administrators, people only, shared master data, the object's space, groups);
  missing sessions answer 401; errors carry a machine-readable `code` and a text in the reader's language (English or
  German, from Accept-Language).
- Sign-in only over https (`DOCS_INSECURE_COOKIE=1` as the exception), HttpOnly SameSite=Strict cookie, host check
  against DNS rebinding (also for MCP, under the configured host names), no cross-site writes, API docs and the share
  target only for signed-in people.
- Files from outside: whole-file checks first (type against name, active PDF content, macros, archives), optional
  sandbox without internet and virus scanner; what cannot be checked goes to the quarantine (once per space), which
  administrators release or discard (agents may only propose). Folder sources remember refused files (path, size,
  time, checksum), never check them again and move them to `Docs-abgelehnt`.
- Outgoing requests to addresses people enter (webhooks, ntfy, IMAP, WebDAV, import APIs) refuse internal addresses
  unless an administrator lists them, and connect to the address that was checked (no second name lookup, IMAP
  included); the Paperless importer stays on its server.
- Intake port and mail receiver: code format check, bounded reads, rate limits, a Unix socket to Docs (the start
  stops when it fails); the intake page has its own CSP. Folder sources only inside the consume root; a changed
  address of a source needs the password again.
- Counts, the audit log and proposals show each person only what they may read or decide; letters waiting in the
  shared inbox stay out of banking and contracts until they are assigned.
- Third review: the shared inbox never learns the sender as recipient; own mail addresses are confirmed before they
  count; CSV/spreadsheet formulas in `index.csv` (export and backup set) are neutralised; `/docs` and `/openapi.json`
  wait for a forced password change like the API; removing a right takes effect at once (undo gives it back);
  notification clicks open pages of this Docs only; signing out asks before an unfinished scan is deleted; a scan
  whose Web Worker stays silent continues on the main thread. Known limit: a session of the sign-in service that Docs
  never saw before a reset stays valid until it expires there (help: People).
- Containers read-only as uid 10001 without capabilities, with memory, process and `/tmp` limits; AI reader and virus
  scanner without internet.
- The agent (subscription) runs in its own container (profile `agent`): no `/data`, no database, no `.env`, no
  network to Docs. Docs asks a small relay there over a Unix socket (uid 10001 only, peer checked) to start one of
  the fixed commands (run, install, sign in, sign out, status) and pipes their input and output; nothing from the
  channel becomes a command line or an environment variable. The agent reaches Docs' MCP tools only through a second
  socket that takes nothing but the short-lived agent token, with the rights of the asking person (groups included).
  Without Compose it still runs inside Docs, logged as less isolated and shown on Settings › AI.
- Codex and OpenCode are restricted like Claude Code: no shell, files, web or sub-agents of their own, only Docs' MCP
  tools. Docs writes their fixed settings before every start (relay included, never from the channel), starts Codex
  read-only and checks its session mode, refuses every permission request not for Docs' own tools (also when a title
  imitates one), and Settings › AI warns where it cannot confirm the restriction (version, tools offered, own command).
- In the agent container the agents run under their own uid 10002, the relay as 10001 (like Docs) with only
  CAP_SETUID/CAP_SETGID: an agent can neither talk to the relay nor replace its socket, and nothing it installs runs
  as the relay; an existing agent home is handed over on the first start. The agent image also carries Codex's
  managed requirements (`/etc/codex/requirements.toml`, root-owned, read-only: read-only mode only, no web search,
  shell features pinned off); Settings › AI warns when that file is missing or changed. Without the container, Settings › AI shows
  the in-process agent as a warning.

### Operation

- One `compose.yaml`, controlled by the env file: profiles `postgres`, `ai`, `ocr-ai`, `sandbox`, `clamav`,
  `intake`, `mx`, `caddy`, `npm`, `authelia`, `agent`. Caddy chooses its sites from env (home network on its own port with an
  internal CA, public intake, public app behind forward auth); Nginx Proxy Manager with ready snippets.
- Examples in `examples/`: `single.env` (one person, SQLite, local only), `team-lan.env` (login card over https in
  the home network), `team-full.env` (plus local AI, sandbox with virus scan, mail receiver, intake port),
  `exposed-caddy.env` and `exposed-npm.env` (app on the internet behind Authelia).
- Images `ghcr.io/qwertz098/docs-api:0.1.0` (amd64, arm64) and `0.1.0-agent` (the agent container: relay and
  Node.js, none of Docs' code or libraries), built by hand; `start.bat` for Windows without Docker.
- Schema versions: a small own migration table (`schema_migration`) with the baseline of 0.1.0; prototype databases
  made by create_all are brought to it on the first start. Later changes come as numbered steps (each once, in its
  own transaction); a database newer than the program is refused.
- The readable backup set is complete: `data/<table>.json` holds every table with user data (people with their
  password hashes, spaces and groups, accounts, bookings, payment decisions, transfers, contracts with value history
  and reminders, workflows, views, notification channels, mailboxes, sources, proposals, quarantine records with
  their held files, the audit log, all settings incl. what Docs learned), so the restore without a database copy
  (PostgreSQL) brings everything back with the same ids; people sign in with their passwords afterwards. Stored
  secrets stay encrypted with the installation key (not in the set). Sessions, agent and device tokens, intake
  links, calendar feeds and secret mail-in addresses never come back as valid; embeddings and derived files are made
  again. SPEC.md lists every table and what is left out.
- The image build generates `THIRD_PARTY_NOTICES` for the packages it installs (the licence check still stops it);
  the publish workflow only warns when the committed file differs.

### Development

- Backend tests (pytest) on SQLite and PostgreSQL, ruff, and a type check (mypy) over every module; web unit tests
  (vitest) and oxlint. A learning test suite (marker `learning`, part of every run) measures on a synthetic corpus how
  suggestions, shared-inbox recipients, CSV inference and mail markers learn, and prints an accuracy table. The backend's core is split by area (filing, documents, master data, views, proposals, audit
  log, questions; the HTTP routes per area), with one command registry behind REST and MCP.

### Licence

- Apache-2.0 (`LICENSE`, `NOTICE`). `THIRD_PARTY_NOTICES` lists every third-party component (Python and web packages,
  the libraries bundled in their wheels, and Debian, Python, Tesseract and rclone in the image) with licence,
  copyright line and licence texts; generated by `scripts/third_party_notices.py`, shipped in the image under
  `/usr/share/doc/docs/`. `scripts/check_licenses.py` and `npm run licenses` (part of the build) fail on any licence
  outside MIT, Apache-2.0, BSD, ISC, Zlib and the decided exceptions; the Python checks also run in the image build
  and the publish workflow.
