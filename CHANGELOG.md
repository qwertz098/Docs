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
- **People and spaces:** personal spaces and entities (household, company) shared to read or write; an
  administration group (people, AI, backup, import, quarantine, bank codes).
- **Groups:** administrators create groups and manage their members; a group gets read or write on entities (and on a
  personal space when its owner allows it), members inherit it and the higher right counts; every rights check
  (lists, search, questions, counts, log, export, proposals, MCP, notifications) follows groups, and a removal counts
  at once. With `DOCS_AUTH_PROXY=external` a group can take its members from the sign-in service (same name); with
  `authelia` Docs writes the group names into Authelia's user file.
- **Central scanner:** a folder source can be the **shared inbox**: the recipient is read from the address block
  (people, entities, name variants learned from assignments); sure goes straight into the recipient's space, unsure
  waits in the shared inbox (administrators only by default, or all members). One-click assign with undo teaches the
  matcher; "wrong recipient" sends a document back and unteaches. **Personal drop folders**
  `/consume/personal/<login>/` for every active person, filed into the personal space, sub-folders as tags.
- **Mail-in:** per person own addresses (unique, say who forwards) and allowed senders, each kept by the person
  themselves; a shared-inbox address (`eingang@`, `inbox@`) where the letter decides the recipient; forwarding markers
  `@name` and `#tag` in the subject or the first lines (only from an own address, `@name` only into a space that
  person may write; unclear or not allowed goes to the shared inbox, never to someone else), also in IMAP mailboxes.
- **Backup:** readable backup sets (index.html, CSV, JSON, originals, checksums), scheduled full or differential and
  rolling, to a folder, WebDAV or any rclone remote; integrity check of every original before each backup; restore
  in the app or completely from the command line.
- **AI:** one service per job (suggestions, questions, text recognition, semantic search): local models in the stack,
  Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, an own OpenAI-compatible service, or a coding agent with a
  subscription (ACP). Services outside the network only after confirmation. Every function as a REST route and an
  MCP tool; agents act as the asking person and only propose.
- **Languages:** English, German, French, Spanish, Italian, Chinese, Japanese, with the help in all of them.

### Sign-in

- `DOCS_AUTH=none`: one person, no password, this machine only.
- `DOCS_AUTH=local`: login card with password (at least 10 characters, scrypt N=2^17, old hashes re-hashed at the
  next sign-in), sessions kept on the server, change password, sign out, sign out everywhere; an administrator gives
  a one-time password (when creating a person or resetting a password) that must be replaced at the next sign-in;
  emergency `python -m app.auth set-password <login>`; growing waits after wrong passwords, also across restarts. The
  first administrator comes from `DOCS_ADMIN_LOGIN` / `DOCS_ADMIN_PASSWORD`.
- `DOCS_AUTH_PROXY=authelia`: in addition Authelia in front of the public site with its second factor; Docs manages
  the people and writes Authelia's user file, so one account and one password work both ways; administrators see
  Authelia's sign-in messages when no mail is set up. `DOCS_AUTH_PROXY=external`: another service (Authentik) manages
  the people. The `Remote-*` headers count only from `DOCS_TRUSTED_PROXIES` (Caddy and NPM of the stack); every
  other site strips them.
- The built-in second factor of the prototype (passkeys, TOTP) was removed again in favour of the sign-in service.

### Security hardening (review of 0.1.0)

- Rights checked on every command (administrators, people only, shared master data); missing sessions answer 401;
  errors carry a machine-readable `code`.
- Sign-in only over https (`DOCS_INSECURE_COOKIE=1` as the exception), HttpOnly SameSite=Strict cookie, host check
  against DNS rebinding, no cross-site writes, API docs and the share target only for signed-in people.
- Files from outside: whole-file checks first (type against name, active PDF content, macros, archives), optional
  sandbox without internet and virus scanner; what cannot be checked goes to the quarantine, which administrators
  release or discard (agents may only propose).
- Outgoing requests to addresses people enter (webhooks, ntfy, IMAP, WebDAV, import APIs) refuse internal addresses
  unless an administrator lists them; the Paperless importer stays on its server.
- Intake port and mail receiver: code format check, bounded reads, rate limits, a Unix socket to Docs; folder sources
  only for administrators and inside the consume root; a changed address of a source needs the password again.
- Counts and the audit log show each person only what they may read; proposals go only to those who may decide them.
- Containers read-only as uid 10001 without capabilities, with memory, process and `/tmp` limits; AI reader and virus
  scanner without internet.
- The agent (subscription) runs in its own container (profile `agent`): no `/data`, no database, no `.env`, no
  network to Docs. Docs asks a small relay there over a Unix socket (uid 10001 only, peer checked) to start one of
  the fixed commands (run, install, sign in, sign out, status) and pipes their input and output; nothing from the
  channel becomes a command line or an environment variable. The agent reaches Docs' MCP tools only through a second
  socket that takes nothing but the short-lived agent token. Without Compose it still runs inside Docs, logged as
  less isolated and shown on Settings › AI.

### Second review (fable-review2)

- **Sign-in service:** `Remote-*` headers count only with the shared secret `DOCS_PROXY_SECRET` (`X-Docs-Proxy-Secret`,
  sent only by the forward-auth snippets of Caddy and NPM; Docs does not start without it when `DOCS_AUTH_PROXY` is
  set); the public Caddy site strips `Remote-*` before forward auth; Authelia's session times come from env (1h / 12h
  / 3d); a password reset, switching off and "sign out everywhere" end the Authelia sessions Docs has seen; the
  calendar subscription and reminder buttons (signed links) pass Authelia; examples use a cookie domain of its own;
  the installed app finds its way to Authelia's portal when the sign-in ended.
- **Sign-in:** at most two password hashes at a time, attempts counted before the hash, slow-down per login and
  address (nobody can lock someone else out), forced password change for every way in including MCP, setting a
  password for someone needs the administrator's own, mail address required with Authelia, Authelia's file written
  after the commit and retried instead of an error.
- **Devices:** waiting scans belong to their person and are sent only under that account; signing out asks about
  them and forgets the intake link and the scan in progress; after a sign-in as someone else nothing is repeated.
- **Intake:** the app's CSP allows the intake link, and the offline note says "over the intake" only after a scan
  arrived there; quarantined scans answer 202 everywhere; the intake page has a CSP and a page for invalid links that
  removes its offline copy.
- **Sources:** refused and quarantined files are remembered (path, size, time, checksum), never checked again, moved to
  `Docs-abgelehnt` with move/delete, and held in the quarantine once per space.
- **More:** MCP under the configured host names; quarantine release opens the document only when readable; calendar
  link announced weeks before it ends; outgoing requests connect to the checked address; the internal listener stops
  the start when it fails; unsaved changes ask before leaving; type check (mypy) and web unit tests (vitest); Python
  licence and notices checks in the image build and the publish workflow.

### Operation

- One `compose.yaml`, controlled by the env file: profiles `postgres`, `ai`, `ocr-ai`, `sandbox`, `clamav`,
  `intake`, `mx`, `caddy`, `npm`, `authelia`, `agent`. Caddy chooses its sites from env (home network on its own port with an
  internal CA, public intake, public app behind forward auth); Nginx Proxy Manager with ready snippets.
- Examples in `examples/`: `single.env` (one person, SQLite, local only), `team-lan.env` (login card over https in
  the home network), `team-full.env` (plus local AI, sandbox with virus scan, mail receiver, intake port),
  `exposed-caddy.env` and `exposed-npm.env` (app on the internet behind Authelia).
- Images `ghcr.io/qwertz098/docs-api:0.1.0` (amd64, arm64) and `0.1.0-agent` (the agent container: relay and
  Node.js, none of Docs' code or libraries), built by hand; `start.bat` for Windows without Docker.

### Licence

- Apache-2.0 (`LICENSE`, `NOTICE`). `THIRD_PARTY_NOTICES` lists every third-party component (Python and web packages,
  the libraries bundled in their wheels, and Debian, Python, Tesseract and rclone in the image) with licence,
  copyright line and licence texts; generated by `scripts/third_party_notices.py`, shipped in the image under
  `/usr/share/doc/docs/`. `scripts/check_licenses.py` and `npm run licenses` (part of the build) fail on any licence
  outside MIT, Apache-2.0, BSD, ISC, Zlib and the decided exceptions.
