# Setups

| Setup | How | What runs |
|---|---|---|
| **One person, local** | `cp examples/single.env .env`, `docker compose up -d` | Docs on http://127.0.0.1:8090, SQLite, no sign-in, Tesseract built in, nothing else. Only this machine can reach it. |
| **Team with text recognition** | `cp examples/team-ocr.env .env`, fill in `CHANGE_ME`, `docker compose up -d` | + sign-in, PostgreSQL, the local AI reader for weak scans; home network on port 8090 |
| **Team with everything** | `cp examples/team-full.env .env`, fill in `CHANGE_ME` and the domain, `docker compose up -d` | + local language model and semantic search, sandbox with virus scan, own mail receiver (port 25), intake port (8091) |

All three use the same `compose.yaml`; the profiles in `COMPOSE_PROFILES` switch services on. Every value is explained
in `.env.example`. Backups go to `./backups` (Settings › Backup), imports read from `./import` (Settings › Import).

Changing setup later: from one person to a team, set `DOCS_AUTH=local` with `DOCS_ADMIN_LOGIN`/`DOCS_ADMIN_PASSWORD`.
From SQLite to PostgreSQL: make a backup set, switch, and restore it (Settings › Backup › Restore) – the documents keep
their ids.

## Behind a reverse proxy

Only the **intake port** (scans and files in, nothing to see) belongs on the internet; the app stays in the home
network or behind a VPN. Both proxies are profiles in `compose.yaml`; add one to `COMPOSE_PROFILES`:

- **Caddy** (`caddy`): edit nothing but `.env` – `DOCS_INTAKE_HOST=in.docs.example.com`, optionally
  `DOCS_LAN_HOST=docs.home.arpa`. Certificates come by themselves; the rules are in `caddy/Caddyfile`.
- **Nginx Proxy Manager** (`npm`): set up in the browser on port 81 – a proxy host for the intake address → `intake`,
  port 8091, Let's Encrypt, "Force SSL", and `client_max_body_size 100m;` under Advanced.

With either, set `DOCS_INTAKE_BIND=127.0.0.1` and `DOCS_TRUSTED_PROXIES=172.16.0.0/12`. Help › "Reachable from
outside" has the steps.
