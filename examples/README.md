# Setups

One `compose.yaml` for all of them; the env file decides what runs (`COMPOSE_PROFILES`) and how it is reached.
Copy one to `.env`, fill in every `CHANGE_ME`, then start. Every variable is listed in [`.env.example`](../.env.example)
and in the README's [configuration table](../README.md#configuration); the profiles are explained under
[Compose profiles](../README.md#compose-profiles).

| Setup | Sign-in | Reached at | Open to the internet | Profiles |
|---|---|---|---|---|
| [`single.env`](single.env) | none – one person | http://127.0.0.1:8090 | nothing | – |
| [`team-lan.env`](team-lan.env) | login card | https://docs.home.arpa:8443 (Caddy, LAN address only) | nothing | postgres, ocr-ai, caddy |
| [`team-full.env`](team-full.env) | login card | as team-lan; + sandbox, virus scan, PDF renderer, local AI, mail receiver, intake port, OpenTodo (https://todo.example.com) | 443 intake and OpenTodo, 25 mail | postgres, ai, ocr-ai, sandbox, clamav, render, mx, intake, caddy, opentodo |
| [`exposed-caddy.env`](exposed-caddy.env) | login card at home, Authelia with second factor outside | home: as team-lan; outside: https://docs.example.com | 443 app (Authelia), portal | postgres, ocr-ai, sandbox, clamav, caddy, authelia |
| [`exposed-npm.env`](exposed-npm.env) | Authelia with second factor | https://docs.example.com (Nginx Proxy Manager) | 443 app (Authelia), portal | postgres, ocr-ai, sandbox, clamav, npm, authelia |

Before the first start, once (the container runs as uid 10001 and must be able to write these folders):

```sh
mkdir -p consume backups && sudo chown -R 10001 consume backups
docker compose up -d
```

## Things to know

- **The LAN address, not 0.0.0.0.** `DOCS_LAN_BIND` is this machine's address in the home network (`hostname -I`).
  Docker publishes ports past the host firewall – ufw rules do not apply – so the bind address is the real limit.
  The example address `192.0.2.10` makes the start fail until you put in yours.
- **https at home.** Sign-in works only over https; over plain http Docs answers `https_required`. Caddy's site for the
  home network uses its own certificate authority: install its root certificate once on every device
  (`docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`). The home DNS or the hosts file
  must resolve `docs.home.arpa` to the LAN address. Only in a network you trust completely:
  `DOCS_INSECURE_COOKIE=1` allows sign-in over plain http (password and session readable on the way).
- **On the internet only behind Authelia.** The public site (`DOCS_PUBLIC_SITE=on`) refuses every request unless
  `DOCS_FORWARD_AUTH` names the sign-in service. People are managed in Docs, which writes Authelia's user file; the
  first administrator comes from `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD` and `DOCS_ADMIN_EMAIL`. Set
  `DOCS_PROXY_SECRET` (`openssl rand -hex 32`): only the sign-in step of Caddy or NPM sends it, and without it Docs
  does not start. Give Authelia a cookie domain of its own (`docs.example.com`, portal `auth.docs.example.com`). Authentik (as in
  the Werkbank) works the same way with `DOCS_FORWARD_AUTH=authentik` and `DOCS_AUTH_PROXY=external`.
- **Language.** The team and exposed examples set `DOCS_LANGUAGE=de`: reminders and server texts are German for
  people who have not chosen a language in the app (each person's own choice under Settings › General wins). Use
  `en`, `fr`, `es`, `it`, `zh` or `ja` instead as fits.
- **More text recognition languages.** German and English are built in; `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`
  loads more at the start (or Administration › Text recognition languages).
- **The intake port stays outside the sign-in service**: the personal code in the link is the key.
- **Web pages and Office files as PDF** – profile `render` (in `team-full.env`; add it to any other) with
  `DOCS_RENDER_URL=http://gotenberg:3000`: Gotenberg (MIT, its own container in an internal network without internet,
  JavaScript off, nothing loaded from outside) turns an HTML file – a fetched receipt, a mail attachment, an upload –
  into a PDF that Docs keeps next to the unchanged page, marked as made by Docs; without it a web page waits in the
  quarantine. Office files get such a PDF for their pages; their text is still read by Docs itself.
- **OpenTodo** – profile `opentodo` (in `team-full.env`; add it to any other): the official OpenTodo image
  (AGPL-3.0, unchanged, its own container) next to Docs. Docs reaches it at `DOCS_OPENTODO_URL=http://opentodo:8080`
  in an internal network, people at `DOCS_OPENTODO_PUBLIC_URL` – its own subdomain through Caddy (`DOCS_TODO_SITE=on`,
  `DOCS_TODO_HOST`) or NPM, or its own port in the LAN (`DOCS_TODO_BIND`, `DOCS_TODO_PORT`). Each person enters only
  their API token in Settings › OpenTodo. The first person to open it becomes its owner, with the setup code from
  `docker compose logs opentodo`. Backup sets take its data along (`DOCS_BACKUP_OPENTODO=0` switches that off).
- **Agent (subscription)** – Claude Code, Codex or OpenCode with your own login: add `agent` to `COMPOSE_PROFILES`.
  It runs in its own container without Docs' data, database or `.env` and reaches Docs only through a Unix socket
  (fixed commands) and the MCP tools with a short-lived token; install and sign in under Administration › AI.
- **Nginx Proxy Manager** instead of Caddy: its admin UI is on 127.0.0.1:81, and its first sign-in
  (`admin@example.com` / `changeme`) is publicly known – change it before anything else. The snippets for the proxy
  hosts are in [`npm/`](../npm).

The **desktop app** connects to any of these setups (Settings › Desktop app; behind Authelia only its upload paths
pass without the sign-in), or runs its own Docs on the PC without any of them ("only this computer").

Changing setup later: from one person to a team, set `DOCS_AUTH=local` with `DOCS_ADMIN_LOGIN`/`DOCS_ADMIN_PASSWORD`.
From SQLite to PostgreSQL: make a backup set, switch, and restore it (Administration › Backup › Restore) – the documents keep
their ids. Step by step: Help › "Reachable from outside".
