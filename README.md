# Docs

Document management of the **Werkbank** suite (2K technology). One program in three roles:

1. **File service of the ERP.** Runs in the stack of MiniERP like its database and holds every file of the ERP:
   storage, versions, security check (files are never re-encoded), OCR, full text, preview, retention with deletion
   lock, access log and auditor export (GoBD). The ERP stays owner of the business record and asks nothing but a
   reference of Docs; Docs asks the ERP whether a person may see a file.
2. **Company DMS.** General filing with intake by scan, mail and upload, mail archive, correspondents, labels,
   folders, full text; later documentation bundles with revisions, slots after DIN EN 61355, QR codes, offline
   package and wiki.
3. **Standalone app**, also for private users as a replacement for Paperless-ngx: one container on a NAS with SQLite
   and a folder, single user without a password, or an organisation with accounts, roles and rights on PostgreSQL;
   full import from Paperless-ngx.

Every feature is a command and also an MCP tool for AI agents. On phones Docs is a PWA with photo capture,
perspective correction and crop.

## Status

**Planning.** No code yet. The specification (German) is `Docs.md` in
[`qwertz098/Werkbank`](https://github.com/qwertz098/Werkbank) (`Docs.md`), with the decisions in its
`docs/decisions.md`. Building starts on the owner's word, in this order:

1. MiniERP: all document functions behind one interface, behaviour unchanged.
2. This repository: the core taken from MiniERP's document part (storage, check, sandbox, OCR) as an HTTP service,
   then the GoBD part (retention, WORM, integrity runs, auditor export).
3. MiniERP switches to Docs, one-time move of its files with checksums.
4. Document code removed from MiniERP.
5. Docs standalone: intake, unsorted stack, labels, folders, mail archive, mobile capture, Paperless-ngx import.
6. Bundles, slots, QR, offline package, wiki.

## Start on Windows without Docker

Double-click `start.bat`. It fetches the newest version (with Git), creates `backend\.venv`, installs the
requirements, builds the web app (with Node.js) and starts Docs at http://127.0.0.1:8090/ with its data in `data\`.
Settings go into an optional `start.env` next to it (`KEY=VALUE`, e.g. `DOCS_AUTH=local`).

## Planned stack

Python with FastAPI, SQLAlchemy and Alembic (PostgreSQL or SQLite); React, Vite and TypeScript for the UI and the PWA;
files in a folder or in S3 (SeaweedFS); ClamAV and OCR as optional containers. Images
`${REGISTRY:-local}/docs-api` and `docs-web`, for amd64 and arm64.

## Licence

Private and proprietary for now; the licence of the standalone app is still open.
