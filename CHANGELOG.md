# Changelog

Semantic versions: `MAJOR.MINOR.PATCH`; Git tag `vX.Y.Z`, image tag `X.Y.Z` (never `latest`).

## 0.1.0 – 2026-12-11

First prototype.

- **Intake:** upload and drag & drop, phone scan with perspective correction and offline queue, intake link and
  intake app, mail-in addresses with tags and an own mail receiver, IMAP mailboxes, scanner and WebDAV folders,
  Android share target, "Open with" on the PC, import from Paperless-ngx (export, zip, API) and Papra (data folder,
  API).
- **Stack:** suggestions with source, editable on the card, keys and swipes, undo; on narrow screens the details float
  over the document.
- **Order and search:** tags with groups and matching rules, correspondents, types, views as tiles, questions in the
  search with sources, large in-app viewer, drag out to the desktop.
- **Contracts & accounts:** value history from documents, statement files (CAMT, MT940, CSV), payment matching as
  proposals, SEPA transfer files, GiroCode, offline IBAN check.
- **Paper:** ASN, boxes, labels, destroy dates. **Workflows** as a toolbox; **reminders** over e-mail, push, phone
  calendar and chat channels.
- **Operation:** setups `single`, `team-ocr`, `team-full`; PostgreSQL, sandbox, virus scan, intake port, Caddy and
  Nginx Proxy Manager as Compose profiles; app that still scans over the intake when Docs cannot be reached.
- **Security:** sign-in with optional second factor (passkeys, TOTP, recovery codes; required with
  `DOCS_REQUIRE_2FA`), administration group, hash-chained log, originals never re-encoded.
- **Backup:** readable backup sets, scheduled full/differential and rolling, local, WebDAV or rclone targets,
  integrity runs before every backup, restore in the app or completely from the command line.
- **AI:** per job local models, Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, or a coding agent with a
  subscription (ACP).
- **Languages:** English, German, French, Spanish, Italian, Chinese, Japanese; help in all of them.
