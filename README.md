# Docs

Document management for paper and files – for one person on a laptop, a household on a NAS, or a company. Part of
the **2K Werkbank** suite, and fine on its own as a replacement for Paperless-ngx or Papra.

Everything new lands on the **stack**: Docs reads the text, suggests title, date, amount, due date, correspondent, type
and tags, and you file it with one key or swipe. You find things by **search, tags and views** – there are no folders.
Originals are never changed or re-encoded; every change is in a hash-chained log.

![The stack on the desktop](docs/screenshots/stack.png)

![On the phone: the stack with the details over the document, the More menu with upload and a waiting scan, the intake app, and the scan page when Docs cannot be reached](docs/screenshots/phones.png)

**Version 0.1.0** – first prototype. English, German, French, Spanish, Italian, Chinese and Japanese.

## Contents

- [What it does](#what-it-does)
- [Quick start](#quick-start)
- [Setups](#setups)
- [How it is reached](#how-it-is-reached)
- [Sign-in](#sign-in)
- [Security](#security)
- [Backup, integrity, restore](#backup-integrity-restore)
- [Import from Paperless-ngx and Papra](#import-from-paperless-ngx-and-papra)
- [AI](#ai)
- [Desktop app](#desktop-app)
- [Configuration](#configuration)
- [Development](#development)
- [Versions and images](#versions-and-images)
- [Part of 2K Werkbank](#part-of-2k-werkbank)
- [License](#license)

## What it does

**Bring documents in** – upload or drag into the window, scan with the phone (corners found, straightened, cropped,
several pages to one PDF; queued without network), mail to `tag1+tag2+person@your-domain` (typos are recognised,
unknown words only suggested), mailboxes over IMAP, scanner shares, WebDAV folders, OneDrive, SharePoint and Outlook mail
(Microsoft 365, with your own app registration), "Share" on Android (every file type, shared text as a note; kept on
the phone until it is sent, also from the intake app), a shortcut you build once on
the iPhone, "Open with › Docs" on the PC, a personal **intake link** for scanning from anywhere, and imports from
Paperless-ngx and Papra. Forwarding a mail with `@name #tag` in the subject files it for that person or entity
(only from your own address, only where you may write).

**File** – suggestions say whether they were found in the text or need a check; tap to take, tap again or ✎ to edit.
→ file, ← later, Del trash, Z undo; on the phone swipe right to file, left for later. There the document fills the card and the details float over it.

| | |
|---|---|
| ![Views](docs/screenshots/documents.png) | ![A question in the search](docs/screenshots/question.png) |
| **Views** as tiles: to do, unpaid, tax this year and last year, contracts, statements, paper originals, your own. | **Ask** in the search field; the answer cites the documents it comes from. |
| ![A document with payment](docs/screenshots/document.png) | ![Large view](docs/screenshots/viewer.png) |
| **Documents** with GiroCode and a checked IBAN; drag the original to the desktop (Chrome, Edge). | **Large view** inside the app, every page, zoom, open in a new tab. |
| ![Contracts and accounts](docs/screenshots/contracts.png) | ![Pension with history](docs/screenshots/pension.png) |
| **Contracts & accounts**: account, loan, pension, insurance, savings, with their documents and deadlines. | **History** from the documents (balance, expected pension, remaining debt) – values from text are proposals. |
| ![SEPA transfer](docs/screenshots/transfer.png) | ![Workflows](docs/screenshots/workflows.png) |
| **Transfers**: tick open invoices, check, get a pain.001 file for your online banking – checked against the schema before it is offered. Docs never talks to a bank. Swiss invoices get a QR-bill code; CSV statements of any European bank (columns assigned once per account); IBANs of all IBAN countries checked offline. | **Workflows** as a toolbox: when – and if – then; buttons like "Paid" on every fitting document. |
| ![Scan](docs/screenshots/scan.png) | ![Help](docs/screenshots/help.png) |
| **Scan** with the phone or the webcam; without network scans wait on the device and go up later. | **Help** in the app for every page, in all seven languages. |

Banking across Europe: statements as CAMT.053/052, MT940 or CSV in any bank's layout (presets for German,
Austrian, Swiss, French, Dutch, Italian and Spanish exports; an unknown layout is assigned once and remembered);
accounts, bookings and contracts in their own currency; GiroCode for euro and the Swiss QR-bill for CHF/EUR, both
also read from a scanned invoice; IBAN check for all IBAN countries with a built-in bank directory (the Bundesbank
file is optional); the tax views follow the country's tax year (UK from 6 April, Australia from 1 July …). Every
pain.001 file (09 and 03, batch or single, instant) passes a built-in check of the ISO 20022 schema rules plus the
EPC/DK SEPA rules before it is offered; the official XSD files are not shipped (ISO: redistribution only with SWIFT's
agreement; EPC and DK give no licence for it) – download them from the official pages listed in Settings › Bank codes
(iso20022.org, europeanpaymentscouncil.eu, ebics.de), put them into `DOCS_PAIN_XSD_DIR`, and Docs validates against
them too.
A test with a real bank is still pending.

**Microsoft 365 as a source** (Settings › Sources, administrators): OneDrive (personal, work or school) and SharePoint
libraries over Microsoft Graph, with your own app registration (client id and tenant, no secret; "Allow public client
flows"). Sign in with a device code, choose the drive and folder (or paste a library's address), and Docs asks Graph
for changes only (delta queries); afterwards it keeps, moves (`Docs-abgelegt`) or deletes the files, sub-folders become
tags, everything goes through the same checks and quarantine. Only your own files come from your own cloud; nothing of
Docs goes to Microsoft. The refresh token is stored encrypted like other source passwords.
**Outlook mail** works the same way for every person (Settings › Sources › Outlook (Microsoft 365)): sign in with a
code, choose a mail folder; mails go through the same rules as mail to Docs (allowed senders, `@name`/`#tag`, the
shared inbox), Outlook categories become tags (mapping editable, flagged = todo), and afterwards Docs keeps the mail,
moves it to `Docs-abgelegt`, marks it read or sets the category `Docs`.

**Reply to a letter** – Docs reads the sender's address, the references (customer, invoice and contract number, file
reference, date), what the letter asks for and its deadline, asks what it cannot know (agree or object? which date?)
and writes the reply in the letter's language with your own address: editable, as a new PDF or as text for a mail,
filed next to the letter with a reminder for the deadline. With an AI if one is set up, else from templates.

Also: reminders by e-mail, push, phone calendar, Telegram, WhatsApp, ntfy or webhook – to a person, everyone (or only
the writers) of a space, or a group, worked out when they are sent; paper originals by archive
serial number (ASN) with boxes and labels; people and spaces (personal, household, company) shared to read or write,
also through **groups**; a **shared inbox** for a central scanner that hands each letter to the person or entity in its
address (unsure ones wait for an administrator) and personal drop folders; help in every language; every function as a
REST route and an MCP tool for AI agents.

## Quick start

```sh
git clone https://github.com/qwertz098/Docs.git && cd Docs
cp examples/single.env .env
docker compose up -d          # builds the image the first time
```

Open http://127.0.0.1:8090 – one person, SQLite, no sign-in, this machine only.

On Windows without Docker: double-click `start.bat` (fetches the newest version, creates `backend\.venv`, builds the
web app, starts Docs at http://127.0.0.1:8090/ with its data in `data\`; settings in an optional `start.env`).

### Folders

The container runs as uid 10001. Host folders it writes into – the scanner folder (`DOCS_CONSUME_DIR`, default
`./consume`) and the backup folder (`DOCS_BACKUP_PATH`, default `./backups`) – must be writable for that user, or
backups and "move after taking" in a folder source fail. Once, before the first start:

```sh
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

With **personal drop folders** switched on (Settings › Sources) Docs creates `consume/personal/<login>/` for every
active person; point a scanner profile ("Scan to Anna") at that folder and the documents land in Anna's personal space.

Mount a NAS share with `uid=10001`. The import folders are mounted read-only and only need to be readable.

## Setups

One `compose.yaml` for everything; the env file chooses the services (`COMPOSE_PROFILES`) and how Docs is reached.
Ready-made files in [`examples/`](examples/README.md):

| Setup | Sign-in | Open to the internet |
|---|---|---|
| [`single.env`](examples/single.env) | none, one person, 127.0.0.1 only | nothing |
| [`team-lan.env`](examples/team-lan.env) | login card, https through Caddy on the LAN address | nothing (on the road: your VPN) |
| [`team-full.env`](examples/team-full.env) | as team-lan; + local AI, sandbox with virus scan, mail receiver, intake port | 443 intake, 25 mail |
| [`exposed-caddy.env`](examples/exposed-caddy.env) | login card at home, Authelia with second factor from the internet – one account | 443 app and portal |
| [`exposed-npm.env`](examples/exposed-npm.env) | Authelia with second factor, behind Nginx Proxy Manager | 443 app and portal |

## How it is reached

```mermaid
flowchart TB
  subgraph OUT["🌍 Outside"]
    direction LR
    phone["📱 Phone / browser<br/>on the road"]
    mailer["✉️ Sender<br/>(invoices, letters)"]
    vpnc["🔐 VPN client<br/>(WireGuard, Tailscale –<br/>own setup)"]
  end
  subgraph LAN["🏠 Home network"]
    homedev["💻 📱 Devices at home"]
  end
  subgraph EDGE["Open ports (each optional)"]
    direction LR
    pIn["<b>443</b> in.docs.example.com<br/>intake only: scan & upload,<br/>shows nothing"]
    pApp["<b>443</b> docs.example.com<br/>full app – only behind<br/>Authelia (2nd factor)"]
    pMx["<b>25</b> MX docs.example.com<br/>mail receiver: tag+tag+person@"]
    pVpn["<b>51820/udp</b> VPN<br/>(router or host)"]
  end
  subgraph PROXY["Reverse proxy (optional)"]
    rp["Caddy <code>caddy</code> or<br/>Nginx Proxy Manager <code>npm</code><br/>TLS, HSTS, limits"]
    lan["Caddy home site<br/><b>LAN address:8443</b><br/>tls internal, login card"]
    auth["Authelia <code>authelia</code><br/>password + TOTP / passkey"]
  end
  subgraph HOST["Docker host"]
    direction LR
    intake["<b>intake</b> :8091 (127.0.0.1)<br/>no data, no DB"]
    mx["<b>mx</b> :2525<br/>no relay, allowed senders"]
    docs["<b>docs</b> :8090 (127.0.0.1)<br/>app · API · MCP · PWA"]
  end
  subgraph SVC["Services (internal networks)"]
    direction LR
    db[("PostgreSQL<br/><code>postgres</code><br/>or SQLite")]
    sandbox["Sandbox<br/><code>sandbox</code><br/>no internet"]
    clam["ClamAV<br/><code>clamav</code>"]
    llm["LLM · embeddings<br/><code>ai</code>"]
    ocr["AI reader<br/><code>ocr-ai</code>"]
    agentbox["Agent container<br/><code>agent</code><br/>no data, no DB"]
    vols[("Volumes<br/>data · backups · import")]
  end
  subgraph CLOUD["☁️ Cloud services (opt-in)"]
    direction LR
    aiapi["AI APIs<br/>Claude, OpenAI, Mistral,<br/>Gemini, OpenRouter"]
    agent["Agent (subscription)<br/>Claude Code, Codex, OpenCode"]
    push["Reminders<br/>Web Push, Telegram,<br/>WhatsApp, ntfy, webhook"]
    store["Backup targets<br/>WebDAV, OneDrive/SharePoint,<br/>S3 (rclone crypt)"]
    imap["Mailboxes (IMAP)<br/>Paperless-ngx / Papra API<br/>OneDrive, SharePoint (Graph)"]
  end
  phone --> pIn & pApp
  vpnc --> pVpn
  mailer --> pMx
  homedev --> lan
  pVpn -.->|"into the home network"| lan
  pIn --> rp
  pApp --> rp
  rp -->|"edge network"| intake
  rp -->|"forward auth"| auth
  rp -->|"Remote-User …"| docs
  lan -->|"proxy network"| docs
  auth -.->|"user file written by Docs"| docs
  pMx --> mx
  intake -->|"token"| docs
  mx -->|"token"| docs
  docs --> db & sandbox & llm & ocr & vols
  sandbox --> clam & ocr
  docs -.->|"opt-in"| aiapi & push & store & imap
  docs -->|"socket: fixed commands · MCP"| agentbox
  agentbox -.->|"opt-in"| agent
  classDef out fill:#FDF3E1,stroke:#B26A00,color:#1B2330
  classDef open fill:#FCE8E6,stroke:#C62828,color:#1B2330
  classDef proxy fill:#EDE7F6,stroke:#5E35B1,color:#1B2330
  classDef home fill:#E3F2FD,stroke:#1F6FD1,color:#1B2330
  classDef svc fill:#E8F5E9,stroke:#2E7D32,color:#1B2330
  classDef cloud fill:#F1F3F5,stroke:#5D6878,color:#1B2330,stroke-dasharray: 4 3
  class phone,mailer,vpnc,homedev out
  class pIn,pMx,pApp,pVpn open
  class rp,lan,auth proxy
  class intake,mx,docs home
  class db,sandbox,clam,llm,ocr,agentbox,vols svc
  class aiapi,agent,push,store,imap cloud
```

Rule: **open as little as possible.** Every port is published only on the address set for it: the app's own port
on `DOCS_BIND` (127.0.0.1), Caddy's home-network site on `DOCS_LAN_BIND` (this machine's LAN address, own port 8443),
the intake port on 127.0.0.1 behind the proxy. Docker publishes past the host firewall – ufw rules do not apply – so
the bind address is the real limit; never `0.0.0.0` for the app.

- **Home network:** Caddy (`caddy`, `DOCS_LAN_SITE=on`) serves `https://docs.home.arpa:8443` with its own
  certificate authority (install the root certificate once per device:
  `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`). The site has its own port,
  bound only to the LAN address, instead of trusting the client address (which rootless Docker, Docker Desktop,
  Podman or IPv6 can make look local). Sign-in needs https; plain http answers `https_required` unless
  `DOCS_INSECURE_COOKIE=1` (only in a network you trust completely: password and session travel readable).
- **On the road: your VPN** (Fritzbox/router WireGuard, Tailscale, Headscale) – set up by you, nothing in Docs.
  Without the VPN the installed app still opens, says so, and scans over the intake link.
- **Only the intake public:** profiles `intake` + `caddy` with `DOCS_INTAKE_SITE=on`; `in.your-domain` → intake
  port. It takes scans and files with a personal code and shows nothing; it stays outside the sign-in service. Request
  bodies up to 120 MB, HSTS on every public site.
- **Mail:** profile `mx`, port 25 and an MX record; or no open port with a catch-all mailbox fetched over IMAP.
- **The whole app public:** only behind Authelia (`authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`),
  see [Sign-in](#sign-in). Without a forward-auth service the public site refuses every request. Tunnels through other
  services (e.g. Cloudflare) are not planned: they break the encryption open.
- **Reverse proxy:** Caddy (`caddy/`, sites switched by env) or Nginx Proxy Manager (`npm`, admin UI on 127.0.0.1:81,
  snippets in `npm/`; its first sign-in `admin@example.com` / `changeme` is publicly known – change it at once). Both
  have fixed addresses in the Compose networks `proxy` (172.30.249.0/24: Caddy .2, NPM .3) and `edge`
  (172.30.250.0/24); Docs and the intake port trust forwarded headers only from those two addresses, nothing else is
  needed (`DOCS_TRUSTED_PROXIES` only for a proxy outside the stack). Every site without forward auth strips
  `Remote-*` headers, and Docs takes a person from them only together with `DOCS_PROXY_SECRET`, which only the
  forward-auth step sends (header `X-Docs-Proxy-Secret`): a proxy host that lacks the snippet cannot name a person.

Step by step: in the app under Help › "Reachable from outside" (with this picture), and in
[`examples/README.md`](examples/README.md).

## Sign-in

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
  `DOCS_AUTH_ADMIN_GROUP` (`docs-admins`) are administrators. A Docs group marked "take members from the sign-in service" follows
  the group of the same name there (`DOCS_AUTH_HEADER_GROUPS`, default `Remote-Groups`).

Docs itself has no second factor any more; for the internet that is Authelia's (or Authentik's) job.

![Settings › General: password, sign-out, second factor at Authelia, spaces](docs/screenshots/settings-signin.png)

**Passwords and sessions.** Sessions are stored on the server. Settings › General: change password (ends your other
sessions), sign out, sign out everywhere. Forgotten: an administrator resets it under Settings › People (confirmed with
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
2. Add, switch off, make administrator, reset a password: Settings › People, as with the login card; every change is
   written to Authelia at once. A switched-off person can sign in neither way, and their Docs sessions end.
3. Second factor: each person sets it up on Authelia's page (`DOCS_AUTH_PORTAL_URL`, linked in Settings › General).
   Authelia sends a confirmation code by mail (`DOCS_AUTH_SMTP_*`) or, without mail, into a file that administrators
   see in Docs under Settings › People › Sign-in messages. The very first one (the administrator's own):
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

## Security

- **Files from outside:** the optional sandbox checks and reads each in its own container without internet; if it
  does not answer, the file goes to **quarantine**. Administrators see quarantined files in Settings › Quarantine and
  release or discard them; an AI agent may only propose a release.
- **Mail:** the allowed-senders list checks the From address only, without SPF/DKIM – anyone who knows your Docs
  address and an allowed sender can deliver documents to you (they land on the stack, unchecked). A catch-all mailbox
  over IMAP adds your provider's filters.
- **Several people:** shared tags, correspondents, document types and workflows are changed by administrators only;
  the log shows each person only what they can read. A share from the phone waits on the device until its owner (the
  person last signed in there) is signed in again; the server's `/share` and the API docs (`/docs`) need a signed-in
  person.
- **Containers:** docs, sandbox, intake and mx run read-only as uid 10001 without capabilities, with a size-limited
  `/tmp`, `mem_limit` and `pids_limit` (`DOCS_MEM_LIMIT`, `DOCS_TMP_SIZE`, … in `.env.example`). Caddy, Authelia and
  the llama.cpp services run read-only without capabilities; the AI reader and the virus scanner sit only in the
  internal sandbox network (the model and the signatures are fetched by separate helpers, `ocr-fetch` and
  `clamav-update`). NPM needs root and keeps Docker's default capabilities.
- **Secrets:** `.env` holds them once filled in (its header lists which); keep it out of Git and `chmod 600`.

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
- **Complete without a database copy:** `data/<table>.json` holds every table with user data (also bookings,
  contracts, workflows, channels, settings and everything Docs learned; people with their password hashes), so the
  restore from the set brings everything back on PostgreSQL too. Stored secrets stay encrypted with the installation
  key (`DOCS_SECRET_KEY` or `secret.key` in the data volume) – keep that key apart from the backups; without it
  mailbox, source and AI passwords have to be entered again. Sessions, agent and device tokens, intake links,
  calendar feeds and secret mail-in addresses never come back as valid.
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

Every job – suggestions, questions, replies to letters, text recognition, semantic search – can use its own service: local models in the
stack (`ai`, `ocr-ai`: llama.cpp with Qwen3.5 4B, Qwen3-Embedding, OvisOCR2), Ollama, Claude, OpenAI, Mistral,
Gemini, OpenRouter, your own OpenAI-compatible service, or a **coding agent with your subscription** (Claude Code,
Codex, OpenCode over ACP, signed in right in Settings › AI). Services outside your network only run after you confirm
that document contents go there; a reply to a letter asks again for each letter, and your own address never goes to a
model. Without AI, rules and learned matching still suggest tags, and replies come from templates.

The agent runs in its own container (profile `agent`, image tag suffix `-agent`): no `/data`, no database, no `.env`
and no network to Docs, only its home volume with the agents' logins and the way to its provider. Docs asks a small
relay there, over a Unix socket that only the two containers share (uid 10001), to start one of the fixed commands
(run, install, sign in, sign out, status) – nothing else can be started that way. The agents themselves run under
their own uid 10002: they cannot enter the socket folder, and nothing they install runs as the relay (the image
starts as root only to switch; Compose gives it `SETUID`, `SETGID` and, for handing over an older home, `CHOWN`). With "the agent may search and read
Docs" on, the agent reaches Docs' MCP tools through a second socket that takes only its short-lived token (as the
asking person, changes only as proposals). Without Compose (development, `start.bat`) the agent runs as a child
process of Docs with its home in the data folder; Docs logs that this is less isolated.

The agents get no shell, files, web or sub-agents of their own, only Docs' MCP tools: Claude Code per session; for
Codex and OpenCode Docs writes fixed settings into their home before every start (Codex `~/.codex/config.toml`:
shell, image, sub-agent and app tools off, web search disabled, started read-only; OpenCode
`~/.config/opencode/opencode.json`: every tool denied except `docs_*`), and it refuses every permission request that
is not for one of its own tools. In the agent container Codex also gets a root-owned, read-only
`/etc/codex/requirements.toml` (managed requirements: read-only mode and user approvals only, no web search, shell
and image features pinned off), which Codex enforces over every other setting; Codex 0.176 has no way to move that
file, so without the container Codex relies on the settings above and Docs' refusals. Settings › AI asks the installed agent what it would offer the model and warns where
that cannot be confirmed (an adapter version Docs has not checked, a tool still offered, an own agent command).

**Text recognition languages.** Tesseract in the image reads German and English. More languages are loaded at the
start, not built in: name them in `DOCS_OCR_LANGS` (for example `fra spa ita chi_sim jpn`; the names are those of
[tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)), and the one-shot service `tessdata-fetch` downloads
them from the official repository `tesseract-ocr/tessdata_fast`, tag 4.1.0 (Apache-2.0; the fast models Debian ships
for German and English too, 1–8 MB each, quick on small machines; checksums checked for the common languages) into
the volume `tessdata`, which Docs and the sandbox read. Files already there are not loaded again; if a download fails,
Docs starts anyway and Status shows what is missing. Administrators can also install and remove languages in
Settings › Administration › Text recognition languages (the same checked list and source, as a background download;
German and English always stay). Each document is read in its language: the language of its text
layer, else the language of the person who brings it (or the country of the installation for mail and folders), plus
English – and if the first page turns out to be in another installed language, Docs reads it again with that one.
`DOCS_OCR_LANGUAGES=deu+fra` fixes the list instead. Status shows the installed languages.

## Desktop app

`desktop/` holds the desktop app for Windows, Linux and macOS (Tauri 2): Docs in its own window plus what a browser
cannot do – a watched folder per person (sub-folders become tags; sent files move to *Gesendet*, refused ones to
*Docs-abgelehnt*; offline they wait), **Send to › Docs** and *Open with* (`docs-desktop --send <files>`), the scanner
(WIA on Windows; `scanimage` as a separate program on Linux/macOS, SANE is never linked; no TWAIN – the only crate
bundles LGPL DLLs) and a tray icon with pause and autostart. Two modes, chosen at the first start:

- **Connect to a Docs server:** the person confirms the app in Docs (Settings › Desktop app, a check code on both
  sides). The app gets a revocable device token – only uploads into the person's own space, nothing else – kept in
  the OS keychain. Behind Authelia only `/api/v1/device/(claim|me|upload|disconnect)` pass without its sign-in.
- **Only this computer:** the app starts its own Docs from the bundled backend (relocatable Python, the web app,
  Tesseract deu+eng on Windows) on `127.0.0.1:<port>` (default 8765, configurable), `DOCS_AUTH=none` but
  `DOCS_REQUIRE_TOKEN=1`: every request, MCP included, needs the per-install token from the keychain. No AI models
  inside: AI only through an outside provider or the subscription agents; MCP for local AI tools. Moving to a server
  later: backup set and restore.

Profiles (one Docs address, one person, one folder each) serve a computer shared under one OS account. Help ›
Desktop app explains it for users.

```
cd desktop && npm ci && npx tauri dev                     # the app (Linux: libwebkit2gtk-4.1-dev, libayatana-appindicator3-dev)
python3 desktop/scripts/build_server.py --system-python   # development copy of its own Docs (not relocatable)
cd desktop/src-tauri && cargo test                        # unit tests (profiles, folder, queue, PDF, …)
python3 scripts/desktop_licenses.py                       # crate licences; writes desktop/third-party.json
```

Installers come from *Actions › Desktop app* (see [Versions and images](#versions-and-images)).

## Configuration

Everything is in [`.env.example`](.env.example) with comments. The most used:

| Variable | Default | Meaning |
|---|---|---|
| `COMPOSE_PROFILES` | – | `postgres`, `ai`, `ocr-ai`, `sandbox`, `clamav`, `intake`, `mx`, `caddy`, `npm`, `authelia`, `agent` |
| `DOCS_BIND` / `DOCS_PORT` | `127.0.0.1` / `8090` | the app's own port; keep it on 127.0.0.1 and go through Caddy |
| `DOCS_AUTH` | `none` | `none` or `local` |
| `DOCS_ADMIN_LOGIN` / `DOCS_ADMIN_PASSWORD` / `DOCS_ADMIN_EMAIL` | – | first administrator |
| `DOCS_INSECURE_COOKIE` | – | `1`: sign-in over plain http (exception for a fully trusted network) |
| `DOCS_AUTH_PROXY` | `off` | `authelia` (people managed in Docs) or `external` (Authentik …) |
| `DOCS_AUTH_PORTAL_URL` / `DOCS_AUTH_LOGOUT_URL` | – | Authelia's page; where sign-out leads |
| `DOCS_AUTH_HOST` / `DOCS_AUTH_DOMAIN` | `auth.docs.example.com` / `docs.example.com` | Authelia's host and cookie domain (a domain of its own) |
| `DOCS_PROXY_SECRET` | – | shared secret of the forward-auth step and Docs; required with `DOCS_AUTH_PROXY` (or `DOCS_PROXY_SECRET_FILE`) |
| `DOCS_AUTH_INACTIVITY` / `DOCS_AUTH_EXPIRATION` / `DOCS_AUTH_REMEMBER_ME` | `1h` / `12h` / `3d` | how long an Authelia sign-in lasts (`-1`: no "remember me") |
| `DOCS_AUTH_SMTP_ADDRESS` / `_USER` / `_PASSWORD` / `_SENDER` | – | mail for Authelia's codes (else shown to admins in Docs) |
| `DOCS_AUTH_ADMIN_GROUP` | `docs-admins` | group that makes a person administrator |
| `DOCS_LAN_SITE` / `DOCS_LAN_HOST` / `DOCS_LAN_BIND` / `DOCS_LAN_PORT` | `on` / `docs.home.arpa` / `127.0.0.1` / `8443` | Caddy's home-network site; `DOCS_LAN_BIND` = this machine's LAN address |
| `DOCS_PUBLIC_SITE` / `DOCS_APP_HOST` / `DOCS_FORWARD_AUTH` | `off` / – / `off` | the app on the internet, behind `authelia` or `authentik` |
| `DOCS_INTAKE_SITE` / `DOCS_INTAKE_HOST` | `off` / – | the intake port on the internet through Caddy |
| `DOCS_PROXY_BIND` | `0.0.0.0` | Caddy/NPM ports 80 and 443 (`127.0.0.1` when no site is public) |
| `DOCS_INTAKE_BIND` | `127.0.0.1` | the intake port itself; open it directly only on purpose |
| `DOCS_DATABASE_URL` | SQLite | `postgresql://docs:…@db:5432/docs` |
| `DOCS_OCR` / `DOCS_OCR_URL` | `auto` | Tesseract, AI reader, or off |
| `DOCS_M365_CLIENT_ID` / `DOCS_M365_TENANT` / `DOCS_M365_CLOUD` | – / `common` / `global` | presets for Microsoft 365 sources (your app registration) |
| `DOCS_PAIN_XSD_DIR` | `<data>/xsd` | official pain.001 XSD files to check transfer files against (not shipped) |
| `DOCS_OCR_LANGS` | – | more Tesseract languages, loaded at the start (`fra spa ita chi_sim jpn` …; German and English are built in) |
| `DOCS_OCR_LANGUAGES` | automatic | a fixed Tesseract language list for every page (`deu+fra`) |
| `DOCS_TESSDATA_URL` / `DOCS_TESSDATA_HTTPS_PROXY` | tessdata_fast 4.1.0 | your own mirror (https; only then languages outside the checked list) / a proxy for that download |
| `DOCS_LLM_URL` / `DOCS_EMBED_URL` | – | language model and embeddings |
| `DOCS_ASK_URL` / `DOCS_REPLY_URL` (`_MODEL`, `_PROTOCOL`, `_API_KEY`, `_EXTERNAL_OK`) | – | own model for questions / replies to letters (else the one of `DOCS_LLM_URL`) |
| `DOCS_SANDBOX_URL` / `DOCS_SANDBOX_TOKEN` | – | check every file from outside in the sandbox |
| `DOCS_INBOX_TOKEN` / `DOCS_INBOX_DOMAIN` / `DOCS_INTAKE_URL` | – | intake port and mail receiver |
| `DOCS_BACKUP_PATH` / `DOCS_CONSUME_DIR` | `./backups` / `./consume` | host folders, writable for uid 10001 |
| `DOCS_CONSUME_DISPLAY` | – | how people know the consume folder on the network (`\\nas\scan`, `smb://nas/scan`): drop folders are shown so |
| `DOCS_SMTP_HOST` (`_PORT`, `_USER`, `_PASSWORD`, `_FROM`) | – | outgoing mail: reminders and the confirmation links of own mail addresses |
| `PAPERLESS_IMPORT_DIR` / `PAPRA_IMPORT_DIR` | – | folders to import from (read-only) |
| `DOCS_MEM_LIMIT` / `DOCS_PIDS_LIMIT` / `DOCS_TMP_SIZE` | `4g` / `512` / `1g` | limits of the docs container (intake and mx have their own) |
| `DOCS_TRUSTED_PROXIES` | Caddy and NPM of this stack | only for a reverse proxy outside the stack |
| `DOCS_PROXY_NET` / `DOCS_EDGE_NET` | `172.30.249` / `172.30.250` | the proxies' fixed networks, if those ranges are taken |
| `DOCS_PUBLIC_URL` | – | the address people use (links in reminders) |
| `DOCS_LANGUAGE` | `en` | language of reminders for people who have not chosen one in the app |

## Development

```sh
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m pytest -q                      # all tests (DOCS_TEST_DATABASE_URL=postgresql://… for PostgreSQL;
                                                   #  DOCS_TEST_PAIN_XSD_DIR=<official XSDs> for the 16 schema comparisons)
.venv/bin/python -m pytest -q -m learning          # only the learning tests (accuracy table at the end)
ruff check app tests && .venv/bin/python -m mypy   # lint and type check (backend/mypy.ini)
.venv/bin/uvicorn app.main:create_app --factory --port 8765
cd frontend && npm ci && npm run dev               # http://localhost:5173, proxies /api to :8765
npm run check-i18n                                 # every language against English
npm test && npm run lint                           # unit tests (vitest) and lint
VITE_DEMO=1 npx vite build --outDir dist-demo      # demo without a server, data in the browser
```

Licences: `npm run licenses` (also part of `npm run build`) checks the web app's production packages,
`backend/.venv/bin/python scripts/check_licenses.py` the server's Python packages – both fail on anything outside the
allowed list; the image build and the publish workflow run both. After a dependency changes, `backend/.venv/bin/python scripts/third_party_notices.py` writes
[`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES) anew (`--check` tells whether it is up to date). The image build does
not compare it: it generates the notices for exactly the packages it installs; the publish workflow only warns.

**Learning tests:** `tests/test_learning.py` runs with every `pytest` (marker `learning`) on a synthetic corpus
(`tests/learning_corpus.py`: letters and invoices of eight invented senders to two people, an entity and a group
space). It checks with fixed thresholds that tag, correspondent and document-type suggestions get better after three
corrections and never leak into another space, that the shared inbox learns recipients only from the recipient's
address block and decides alone only after two identical assignments, that CSV mappings are remembered per account
and decimal sign and date format are inferred, and that mail markers teach nothing; deleting an entry on Settings ›
Learned must remove its effect. Without AI (one variant with a fake model). The accuracy table is printed at the end
of the run. Make it part of every review and final test.

**Database schema:** `backend/app/db.py` keeps a version table (`schema_migration`). Version 1 is the baseline of
0.1.0; new tables and new nullable columns are added on start, everything else is a numbered step appended to
`MIGRATIONS` (runs once, in order, in one transaction) with a test on SQLite and PostgreSQL.

Backend: Python 3.13, FastAPI, SQLAlchemy (SQLite or PostgreSQL). Frontend: React, Vite, TypeScript, PWA. Every
command is a REST route (Swagger at `/docs`, for signed-in people) and an MCP tool at `/mcp`. Languages: one JSON file per language in
`frontend/src/locales/`, help as Markdown in `frontend/src/help/<language>/` – a new language is a new file (Help ›
Languages). Dependencies only under MIT, Apache-2.0, BSD, ISC or Zlib (exceptions: [License](#license)).

Decisions and ideas: [`docs/decisions.md`](docs/decisions.md), [`docs/ideas.md`](docs/ideas.md).

## Versions and images

[Semantic versions](CHANGELOG.md): the Git tag `v0.1.0`, the image tag `0.1.0`, the number in
`backend/app/__init__.py` and `frontend/package.json`. Images are built by hand only (Actions › Publish image),
never as `latest`:

```
ghcr.io/qwertz098/docs-api:0.1.0         # the app (API, MCP, web UI), amd64 and arm64
ghcr.io/qwertz098/docs-api:0.1.0-agent   # the agent container (profile agent): relay and Node.js
```

Use them with `REGISTRY=ghcr.io/qwertz098` and `TAG=0.1.0` in `.env` (`docker login ghcr.io` while the package is
private); without them, `docker compose up` builds the image locally.

Releases: the image comes from *Actions › Publish image*
([`publish-image.yml`](.github/workflows/publish-image.yml)), the desktop installers from *Actions › Desktop app*
([`desktop.yml`](.github/workflows/desktop.yml), by hand or on a tag `v*`; a tag only makes a **draft** release):
Windows x64 (`.exe`), Linux x64 and arm64 (`.deb`, `.rpm`, AppImage), macOS Apple silicon and Intel (`.dmg`). They
are not signed yet: Windows SmartScreen asks once (*More info › Run anyway*); on macOS open the app the first time
with right-click › *Open* (or *System Settings › Privacy & Security › Open anyway*). Signing needs a code-signing
certificate and an Apple developer account (slots described in the workflow).

## Part of 2K Werkbank

Docs runs on its own; no other part is needed. It is also the document store of **2K Werkbank**, a suite by Kristian
Krause for small engineering businesses: ERP, Plan, Risk, Manual, Time, Parts, the Assistant and the Hub (sign-in and
the address book of the apps).

With the ERP, invoices, delivery notes and the documents of articles and projects are filed in Docs; the ERP keeps a
reference and a preview, Docs holds the file (versions, security check, text, retention). The apps talk to each other
directly; the Hub is optional. 2K Werkbank's other parts are distributed as ready programs and are not open source.

## License

Apache-2.0 – see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Every third-party component that ships with Docs – the
Python packages, the web app's packages, and in the image Debian, Python, Tesseract and rclone – is listed with its
licence, copyright line and licence text in [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES); the image carries all three
files in `/usr/share/doc/docs/`. Dependencies are limited to MIT, Apache-2.0, BSD, ISC and Zlib, with the exceptions
decided case by case (certifi under MPL-2.0, used unmodified; PSF-2.0, MIT-0, 0BSD, CC0-1.0; Pillow under MIT-CMU).
