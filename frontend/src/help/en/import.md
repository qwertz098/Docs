# Import from Paperless-ngx and Papra

Under [Administration › Import](/admin/import) (administrators) you bring documents over from Paperless-ngx, Papra or a Docs backup – with tags, correspondents, types, text, ASN, notes and own fields. Files stay bit for bit, the existing text is taken over (no second text recognition). What is already here is skipped, so a second run only adds what is new. Imported documents count as filed; workflows do not fire for them.

First **Check** (counts what is there), then **Start import**. The import runs in the background and can be stopped.

## Paperless-ngx: export (recommended)

1. Export in Paperless: `docker compose exec webserver document_exporter ../export` (without `--passphrase`; `--zip` works too).
2. In Docs' `.env`: `PAPERLESS_IMPORT_DIR=/path/to/paperless/export` – Docs sees the folder read-only as `/import/paperless`.
3. Import › Paperless-ngx: export, choose the folder, Check, Start.

Taken over: title, content, date, correspondent, type, tags with their matching rule and colour, ASN, notes and custom fields. Documents with Paperless' inbox tag land on the stack. The trash only when ticked.

## Paperless-ngx: API

The address and an API token (Paperless: profile › API auth token). The token is used for this run only and not stored. Good when Paperless runs on another machine.

## Papra: data folder

Papra has no export of its own; Docs reads its data folder directly:

1. In Docs' `.env`: `PAPRA_IMPORT_DIR=/path/to/papra/app-data` (the folder with `db/` and `documents/`).
2. Import › Papra: data folder, Check, Start.

Files that Papra keeps encrypted only come over the API.

## Papra: API

The address and an API key with the permissions `organizations:read`, `documents:read` and `tags:read` (Papra: settings › API keys). All organisations of the account are taken over.

## Docs backup

A backup set under `/import` or in the backup folder – for moving from one installation to another or merging two.
