# Backup

A backup is a **readable folder** that opens without Docs:

```
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

Everything is under [Administration › Backup](/admin/backup) (administrators).

## Scheduled backups

- **Rhythm:** daily, weekly or monthly at a time. Slots missed while Docs was off run at the next start.
- **Full or differential:** with full, every backup holds every file. Differential makes a full backup every week or month and in between only what was added (`..._diff`, pointing to the full backup next to it).
- **Rolling:** the newest N full backups stay with their differential ones; older ones are removed. Backups made by hand are never removed.

## Where to

- **Backup folder:** its own volume in Compose (`DOCS_BACKUP_PATH`), best on another disk or a NAS share.
- **WebDAV:** Nextcloud, ownCloud, most NAS – the folder's address, user, password.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP and many more. Set it up with `docker compose exec docs rclone config`, then enter `remote:folder`. For other providers' clouds use a **crypt** remote: files are encrypted before they leave the house.
- "Check target" tests that the target can be reached and written.

## Data integrity

Before every backup Docs reads every original again and compares it with the checksum kept since it was stored; the audit log's chain and the newest backups are checked too. Optionally this also runs on its own rhythm.

- If the check finds something, the backup still runs (everything intact is saved, damaged files are listed in `docs.json`), but **older backups are not removed** until everything is fine again.
- Findings and failed backups reach the administrators over their [reminder channels](/settings/reminders).

## File encryption

Docs can keep its stored files encrypted on the disk: originals, previews, copies and the quarantine. Everything works as before. New installations have it on; in an existing one an administrator switches it on here. The files that are there are changed over in the background and stay readable meanwhile; switching it off decrypts them again.

- **The key** is `files.key` in the data folder, or `DOCS_FILES_KEY` in `.env`. **Keep a copy somewhere else: without it the files are lost.** Backups do not need it.
- **Not encrypted:** texts, titles and the search index in the database, backups, the export folder, and files waiting in watched folders.
- **It protects** the storage folder on a NAS or another disk, and copies of it, as long as the key is not beside it. Against a stolen computer only an encrypted disk helps.
- **Without Docs** the script `tools/docs-decrypt.py` reads the files with the key.

## Export folder

![The export folder in Administration › Backup](/help/export-folder.png)

Besides the backups, Docs can keep an **export folder** up to date by itself (Administration › Backup › Export folder): the originals bit for bit (of each document its newest version: a filled-in form as filled in), named by a pattern such as `{space}/{year}/{date}_{title}`, an `index.html` to search them offline in any browser, `index.csv` and `docs.json`. Optional copies in `archive/`: documents with turned pages as shown, or a **searchable PDF** of every document – turned as shown, with an invisible text layer on scanned pages (the page pictures stay as they are). It runs every few minutes when something changed and writes only what changed; documents moved to the trash or merged into another one leave it, files you put there yourself stay (except `index.html`, `index.csv` and `docs.json`, which Docs writes). It holds the documents of every space: share it only with people who may see everything. It is no backup: no trash, no past versions, no restore. The folder is set by whoever runs Docs (`DOCS_EXPORT_DIR`, in Compose `./export`).

## Restoring

- **In the app:** "Restore" next to a set brings back every document that is missing here – same ids, tags, text and trash state. Nothing is overwritten or removed. What a newly started installation already has (built-in tags, document types and object kinds, the first administrator) is matched by name instead of doubled; rows that cannot be restored are listed after the restore.
- **Back to a state completely** (replace everything): stop Docs, empty the data volume, then `docker compose run --rm docs python -m app.backup restore /backups/<set>`. With SQLite the database copy is used; with PostgreSQL everything is rebuilt from `docs.json`. For a differential set name the differential set; its full set must lie next to it.
- **Somewhere else:** `docs.json` and `SPEC.md` describe everything another program (or an AI) needs to take the documents over.

## What else a set holds

Besides the documents a set holds what Docs learned ([Settings › Learned](/settings/learned): suggestion words per space, shared-inbox recipients, cost categories of objects) and the mail-in lists, so suggestions and the shared inbox work as before after a restore. Sign-ins, agent and device tokens, intake links, calendar feeds and secret mail-in addresses are never restored as valid: everyone signs in again and makes new links. The set is complete also without the database copy (PostgreSQL): every table is in `data/`, people sign in with their passwords. Stored passwords of mailboxes, sources and AI stay encrypted with the installation key, which is not in the set – keep it apart; without it they have to be entered again. Documents opened with a password come back with their unlocked copy (no password needed); remembered PDF passwords are in the set only encrypted and work after a restore on another machine only with the same installation key. Web pages and Office files come back with the PDF the renderer made of them, so no renderer is needed after a restore.

## Contracts and accounts removed

Contracts and accounts left Docs (they belong to the ERP). On the first start after that update Docs wrote every contract, value, account, booking, payment link and transfer file it had into `removed-contracts-accounts-<date>.json` in its data folder and removed them from the database; statement files stayed documents. Every backup set made since carries that file under `removed/`, so the data can be taken over by MiniERP or another program. A restore puts the file back into the data folder, so later sets carry it again; restoring a set made before the update does not import its contracts and accounts but writes their rows into such a file and says so.

## Updates

Before an update changes the database, Docs makes a backup set by itself (`…_before-update-<from>-to-<to>`); a new, empty installation needs none. If that backup fails – a full disk, a folder Docs may not write – Docs does not start and says why in its log; an administrator frees space or fixes the folder (or, only with a backup of their own, starts once with `DOCS_SKIP_PRE_MIGRATION_BACKUP=1`). This page shows the last update and its set. Old names of settings in `.env` keep working with a warning in the log. After an update everyone sees **What's new** once.
