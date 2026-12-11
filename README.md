# Docs

Document management for paper and files – for one person on a laptop, a household on a NAS, or a company. Part of
the **Werkbank** suite, and fine on its own as a replacement for Paperless-ngx or Papra.

Everything new lands on the **stack**: Docs reads the text, suggests title, date, amount, due date, correspondent, type
and tags, and you file it with one key or swipe. You find things by **search, tags and views** – there are no folders.
Originals are never changed or re-encoded; every change is in a hash-chained log.

![The stack on the desktop](docs/screenshots/stack.png)

![On the phone: the stack with the details over the document, the More menu, the intake app, and the view when Docs cannot be reached](docs/screenshots/phones.png)

**Version 0.1.0** – first prototype. English, German, French, Spanish, Italian, Chinese and Japanese.

## Contents

- [What it does](#what-it-does)
- [Quick start](#quick-start)
- [Setups](#setups)
- [How it is reached](#how-it-is-reached)
- [Sign-in and second factor](#sign-in-and-second-factor)
- [Backup, integrity, restore](#backup-integrity-restore)
- [Import from Paperless-ngx and Papra](#import-from-paperless-ngx-and-papra)
- [AI](#ai)
- [Configuration](#configuration)
- [In the Werkbank](#in-the-werkbank)
- [Development](#development)
- [Versions and images](#versions-and-images)

## What it does

**Bring documents in** – upload or drag into the window, scan with the phone (corners found, straightened, cropped,
several pages to one PDF; queued without network), mail to `tag1+tag2+person@your-domain` (typos are recognised,
unknown words only suggested), mailboxes over IMAP, scanner shares and WebDAV folders, "Share" on Android, a shortcut on
the iPhone, "Open with › Docs" on the PC, a personal **intake link** for scanning from anywhere, and imports from
Paperless-ngx and Papra.

**File** – suggestions say whether they were found in the text or need a check; tap to take, tap again or ✎ to edit.
→ file, ← later, ↑ trash, Z undo. On the phone the document fills the card and the details float over it.

| | |
|---|---|
| ![Views](docs/screenshots/documents.png) | ![A question in the search](docs/screenshots/question.png) |
| **Views** as tiles: to do, unpaid, tax this year and last year, contracts, statements, paper originals, your own. | **Ask** in the search field; the answer cites the documents it comes from. |
| ![A document with payment](docs/screenshots/document.png) | ![Large view](docs/screenshots/viewer.png) |
| **Documents** with GiroCode and a checked IBAN; drag the original to the desktop (Chrome, Edge). | **Large view** inside the app, every page, zoom, open in a new tab. |
| ![Contracts and accounts](docs/screenshots/contracts.png) | ![Pension with history](docs/screenshots/pension.png) |
| **Contracts & accounts**: account, loan, pension, insurance, savings, with their documents and deadlines. | **History** from the documents (balance, expected pension, remaining debt) – values from text are proposals. |
| ![SEPA transfer](docs/screenshots/transfer.png) | ![Workflows](docs/screenshots/workflows.png) |
| **Transfers**: tick open invoices, check, get a pain.001 file for your online banking. Docs never talks to a bank. | **Workflows** as a toolbox: when – and if – then; buttons like "Paid" on every fitting document. |

Also: reminders by e-mail, push, phone calendar, Telegram, WhatsApp, ntfy or webhook; paper originals by archive
serial number (ASN) with boxes and labels; people and spaces (personal, household, company) shared to read or write;
help in every language; every function as a REST route and an MCP tool for AI agents.

## Quick start

```sh
git clone https://github.com/qwertz098/Docs.git && cd Docs
cp examples/single.env .env
docker compose up -d          # builds the image the first time
```

Open http://127.0.0.1:8090 – one person, SQLite, no sign-in, this machine only.

On Windows without Docker: double-click `start.bat` (fetches the newest version, creates `backend\.venv`, builds the
web app, starts Docs at http://127.0.0.1:8090/ with its data in `data\`; settings in an optional `start.env`).

## Setups

Ready-made `.env` files in [`examples/`](examples/README.md); all use the same `compose.yaml`, profiles switch services on.

| Setup | What runs | Open to the internet |
|---|---|---|
| [`single.env`](examples/single.env) | Docs, SQLite, no sign-in, Tesseract | nothing (127.0.0.1 only) |
| [`team-ocr.env`](examples/team-ocr.env) | + sign-in, PostgreSQL, local AI reader for weak scans | nothing (home network; on the road over your VPN) |
| [`team-full.env`](examples/team-full.env) | + local language model and semantic search, sandbox with virus scan, own mail receiver, intake port, Caddy | 443 intake, 25 mail |

## How it is reached

```mermaid
flowchart TB
  subgraph OUT["🌍 Outside"]
    direction LR
    phone["📱 Phone / browser<br/>on the road"]
    mailer["✉️ Sender<br/>(invoices, letters)"]
    vpnc["🔐 VPN client<br/>(WireGuard, Tailscale –<br/>own setup)"]
  end
  subgraph EDGE["Open ports (each optional)"]
    direction LR
    pIn["<b>443</b> in.docs.example.com<br/>intake only: scan & upload,<br/>shows nothing"]
    pApp["<b>443</b> docs.example.com<br/>full app – only with<br/>DOCS_REQUIRE_2FA"]
    pMx["<b>25</b> MX docs.example.com<br/>mail receiver: tag+tag+person@"]
    pVpn["<b>51820/udp</b> VPN<br/>(router or host)"]
  end
  subgraph PROXY["Reverse proxy (optional)"]
    rp["Caddy <code>caddy</code> or<br/>Nginx Proxy Manager <code>npm</code><br/>TLS (Let's Encrypt), limits"]
  end
  subgraph HOST["🏠 Docker host"]
    direction LR
    intake["<b>intake</b> :8091<br/>no data, no DB"]
    mx["<b>mx</b> :2525<br/>no relay, allowed senders"]
    docs["<b>docs</b> :8090 (127.0.0.1 / home network)<br/>app · API · MCP · PWA"]
  end
  subgraph SVC["Services (internal networks)"]
    direction LR
    db[("PostgreSQL<br/><code>postgres</code><br/>or SQLite")]
    sandbox["Sandbox<br/><code>sandbox</code><br/>no internet"]
    clam["ClamAV<br/><code>clamav</code>"]
    llm["LLM · embeddings<br/><code>ai</code>"]
    ocr["AI reader<br/><code>ocr-ai</code>"]
    vols[("Volumes<br/>data · backups · import")]
  end
  subgraph CLOUD["☁️ Cloud services (opt-in)"]
    direction LR
    aiapi["AI APIs<br/>Claude, OpenAI, Mistral,<br/>Gemini, OpenRouter"]
    agent["Agent (subscription)<br/>Claude Code, Codex, OpenCode"]
    push["Reminders<br/>Web Push, Telegram,<br/>WhatsApp, ntfy, webhook"]
    store["Backup targets<br/>WebDAV, OneDrive/SharePoint,<br/>S3 (rclone crypt)"]
    imap["Mailboxes (IMAP)<br/>Paperless-ngx / Papra API"]
  end
  phone --> pIn & pApp
  vpnc --> pVpn
  mailer --> pMx
  pIn --> rp
  pApp --> rp
  rp -->|"intake network"| intake
  rp -.->|"with 2FA"| docs
  pMx --> mx
  pVpn -.->|"home network"| docs
  intake -->|"token"| docs
  mx -->|"token"| docs
  docs --> db & sandbox & llm & ocr & vols
  sandbox --> clam & ocr
  docs -.->|"opt-in"| aiapi & agent & push & store & imap
  classDef out fill:#FDF3E1,stroke:#B26A00,color:#1B2330
  classDef open fill:#FCE8E6,stroke:#C62828,color:#1B2330
  classDef proxy fill:#EDE7F6,stroke:#5E35B1,color:#1B2330
  classDef home fill:#E3F2FD,stroke:#1F6FD1,color:#1B2330
  classDef svc fill:#E8F5E9,stroke:#2E7D32,color:#1B2330
  classDef cloud fill:#F1F3F5,stroke:#5D6878,color:#1B2330,stroke-dasharray: 4 3
  class phone,mailer,vpnc out
  class pIn,pMx,pApp,pVpn open
  class rp proxy
  class intake,mx,docs home
  class db,sandbox,clam,llm,ocr,vols svc
  class aiapi,agent,push,store,imap cloud
```

Rule: **open as little as possible.** Docs itself stays on 127.0.0.1 or in the home network.

- **On the road: your VPN** (Fritzbox/router WireGuard, Tailscale, Headscale) – set up by you, nothing in Docs. The
  installed app needs **https** (Caddy with `tls internal`, or Tailscale's certificate). Without the VPN the app still
  opens, says so, and scans over the intake link.
- **Only the intake public:** profiles `intake` + `caddy` (or `npm`); `in.your-domain` → intake port 8091. It takes
  scans and files with a personal code and shows nothing. Also the target for the iPhone shortcut.
- **Mail:** profile `mx`, port 25 and an MX record; or no open port with a catch-all mailbox fetched over IMAP.
- **The whole app public:** only with `DOCS_AUTH=local` and `DOCS_REQUIRE_2FA=1`. Tunnels through other services
  (e.g. Cloudflare) are not planned: they break the encryption open.
- **Reverse proxy:** Caddy (`caddy/Caddyfile`, set `DOCS_INTAKE_HOST`) or Nginx Proxy Manager (UI on port 81). With
  either set `DOCS_INTAKE_BIND=127.0.0.1` and `DOCS_TRUSTED_PROXIES=172.16.0.0/12`.

Step by step: in the app under Help › "Reachable from outside" (with this picture), and in
[`examples/README.md`](examples/README.md).

## Sign-in and second factor

`DOCS_AUTH=none` – one person, no password (local use). `DOCS_AUTH=local` – accounts with password; the first
administrator comes from `DOCS_ADMIN_LOGIN` and `DOCS_ADMIN_PASSWORD` (used once). Forgotten password:
`docker compose exec docs python -m app.auth set-password <login>`.

A **second factor** is optional for everyone – **passkeys** (fingerprint, face, Windows Hello, security key) and
**authenticator apps** (TOTP), with one-time recovery codes. `DOCS_REQUIRE_2FA=1` makes it a must; people without one
set it up right after the password. Five wrong codes pause the second step for 15 minutes.

![Second factor: set up, recovery codes, confirm](docs/screenshots/signin.png)

Administrators see the group **Administration** in Settings: people (role, active), AI, backup, import.

## Backup, integrity, restore

A backup is a **readable folder** – `index.html` with search and tags, `index.csv`, `docs.json` (all metadata),
the originals under `files/<space>/<year>/`, a database copy (SQLite), `checksums.sha256` and `SPEC.md` for whoever
takes the data over. It opens without Docs.

| | |
|---|---|
| ![Backup settings](docs/screenshots/settings-backup.png) | ![The offline index of a backup set](docs/screenshots/backup-index.png) |

- **Scheduled:** daily, weekly or monthly; full every time, or differential with a weekly or monthly full backup;
  rolling (the newest N full backups stay); backups made by hand are never removed.
- **Targets:** the backup folder (its own Compose volume, `DOCS_BACKUP_PATH`), WebDAV (Nextcloud, NAS) or any rclone
  remote (OneDrive/SharePoint, S3, SFTP – use a `crypt` remote for other providers' clouds).
- **Integrity:** before every backup (and on its own rhythm if wanted) every original is read again and compared with
  its checksum, plus the log's hash chain and the newest backups. On findings the backup still runs, but no older set
  is removed; administrators get a message.
- **Restore:** in Settings › Backup "Restore" brings back every missing document of a set (same ids, nothing
  overwritten). Back to an older state completely: `docker compose run --rm docs python -m app.backup restore
  /backups/<set>` into an empty data volume (SQLite: database copy; PostgreSQL: rebuilt from `docs.json`).

## Import from Paperless-ngx and Papra

![Import](docs/screenshots/settings-import.png)

| Source | How |
|---|---|
| Paperless-ngx export (recommended) | `document_exporter` folder or zip, mounted via `PAPERLESS_IMPORT_DIR` → `/import/paperless` |
| Paperless-ngx API | address and API token (used for the run only) |
| Papra data folder | Papra's `app-data` (database and documents), mounted via `PAPRA_IMPORT_DIR` → `/import/papra` |
| Papra API | address and API key (`organizations:read`, `documents:read`, `tags:read`) |
| Docs backup set | a set under `/import` or in the backup folder |

Tags come with their colours and matching rules, plus correspondents, types, text, ASN, notes and custom fields. Files
stay bit for bit; what is already there is skipped, so a second run only adds what is new.

## AI

Every job – suggestions, questions, text recognition, semantic search – can use its own service: local models in the
stack (`ai`, `ocr-ai`: llama.cpp with Qwen3.5 4B, Qwen3-Embedding, OvisOCR2), Ollama, Claude, OpenAI, Mistral,
Gemini, OpenRouter, your own OpenAI-compatible service, or a **coding agent with your subscription** (Claude Code,
Codex, OpenCode over ACP, signed in right in Settings › AI). Services outside your network only run after you confirm
that document contents go there. Without AI, rules and learned matching still suggest tags.

## Configuration

Everything is in [`.env.example`](.env.example) with comments. The most used:

| Variable | Default | Meaning |
|---|---|---|
| `COMPOSE_PROFILES` | – | `postgres`, `ai`, `ocr-ai`, `sandbox`, `clamav`, `intake`, `mx`, `caddy`, `npm` |
| `DOCS_BIND` / `DOCS_PORT` | `127.0.0.1` / `8090` | where the app listens |
| `DOCS_AUTH` | `none` | `none` or `local` |
| `DOCS_ADMIN_LOGIN` / `DOCS_ADMIN_PASSWORD` | – | first administrator (`local`) |
| `DOCS_REQUIRE_2FA` | `0` | second factor for everyone |
| `DOCS_DATABASE_URL` | SQLite | `postgresql://docs:…@db:5432/docs` |
| `DOCS_OCR` / `DOCS_OCR_URL` | `auto` | Tesseract, AI reader, or off |
| `DOCS_LLM_URL` / `DOCS_EMBED_URL` | – | language model and embeddings |
| `DOCS_SANDBOX_URL` / `DOCS_SANDBOX_TOKEN` | – | check every file from outside in the sandbox |
| `DOCS_INBOX_TOKEN` / `DOCS_INBOX_DOMAIN` / `DOCS_INTAKE_URL` | – | intake port and mail receiver |
| `DOCS_BACKUP_PATH` | `./backups` | backup folder on the host |
| `PAPERLESS_IMPORT_DIR` / `PAPRA_IMPORT_DIR` | – | folders to import from (read-only) |
| `DOCS_TRUSTED_PROXIES` | `127.0.0.1` | reverse proxy address or network |
| `DOCS_PUBLIC_URL` | – | the address people use (passkeys), when not taken from the request |

## In the Werkbank

Docs is one of the Werkbank apps and later also the file service behind MiniERP: it stores the ERP's files (versions,
security check, text, preview, retention with deletion lock, access log), while the ERP stays owner of the business
record. In the suite, the apps share one PostgreSQL server, and the Hub brings sign-in for all apps (OIDC), the
address book and change notices. Docs runs alone just as well. Specification and decisions: `Docs.md` and
`docs/decisions.md` in `qwertz098/Werkbank`.

## Development

```sh
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m pytest -q                      # 64 tests
.venv/bin/uvicorn app.main:create_app --factory --port 8765
cd frontend && npm ci && npm run dev               # http://localhost:5173, proxies /api to :8765
npm run check-i18n                                 # every language against English
VITE_DEMO=1 npx vite build --outDir dist-demo      # demo without a server, data in the browser
```

Backend: Python 3.13, FastAPI, SQLAlchemy (SQLite or PostgreSQL). Frontend: React, Vite, TypeScript, PWA. Every
command is a REST route (Swagger at `/docs`) and an MCP tool at `/mcp`. Languages: one JSON file per language in
`frontend/src/locales/`, help as Markdown in `frontend/src/help/<language>/` – a new language is a new file (Help ›
Languages). Dependencies only under MIT, Apache-2.0, BSD, ISC or Zlib.

Decisions and ideas: [`docs/decisions.md`](docs/decisions.md), [`docs/ideas.md`](docs/ideas.md).

## Versions and images

[Semantic versions](CHANGELOG.md): the Git tag `v0.1.0`, the image tag `0.1.0`, the number in
`backend/app/__init__.py` and `frontend/package.json`. Images are built by hand only (Actions › Publish image),
never as `latest`:

```
ghcr.io/qwertz098/docs-api:0.1.0         # the app (API, MCP, web UI), amd64 and arm64
ghcr.io/qwertz098/docs-api:0.1.0-agent   # with Node.js for the agent (subscription)
```

Use them with `REGISTRY=ghcr.io/qwertz098` and `TAG=0.1.0` in `.env` (`docker login ghcr.io` while the package is
private); without them, `docker compose up` builds the image locally.

## Licence

Private and proprietary for now; the licence of the standalone app is still open.
