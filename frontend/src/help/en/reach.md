# Reachable from outside

![Ways in: ports and addresses, reverse proxy, sign-in service, Docs, services, cloud services](/help/architecture.png)

Rule: **open as little as possible.** Every port is published only on the address set for it in `.env`. Docker passes by the machine's firewall (ufw rules do not apply), so this address is the real limit – never `0.0.0.0` for the app.

| Setup | Open to the internet | On the road |
|---|---|---|
| `single.env` | nothing | – |
| `team-lan.env` | nothing | VPN |
| `team-full.env` | 443 intake, 25 mail | VPN; scans, mail |
| `exposed-caddy.env` | 443 app with Authelia | everywhere |
| `exposed-npm.env` | 443 app with Authelia | everywhere |

## How the parts connect

The picture above, from the outside in:

- **Ports:** each has its own address in `.env`: 443 (and 80) for the proxy's public sites, 8443 for the home-network site on the LAN address, 25 for the mail receiver. The app's own port 8090 and the intake port 8091 stay on `127.0.0.1`.
- **Reverse proxy:** Caddy or Nginx Proxy Manager takes https and passes on to Docs – for the public app only after Authelia said yes, together with the shared secret `DOCS_PROXY_SECRET`.
- **Docs** serves the app, the API, MCP for AI tools and the desktop app's uploads. The intake port and the mail receiver have no network to Docs: they hand over files through a Unix socket that only takes intake. The agent container reaches Docs the same way, through its own socket and with a short-lived key.
- **Inside:** the sandbox, the virus scanner and the AI reader sit in a network without internet; only Docs reaches the database. Services outside your network (AI providers, Microsoft 365, WebDAV, mailboxes) are used only where you set them up.
- Every switch is a line in `.env`; the full list is in `.env.example` and in the README.

## In the home network (Caddy)

Docs signs in only over **https**; over plain http to the server it answers "https required". Caddy (profile `caddy`) gives the home network its own address:

1. In `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` and `DOCS_LAN_BIND=` this machine's address in the home network (`hostname -I`, for example `192.168.178.20`).
2. In the router's DNS (or the hosts file of each device): `docs.home.arpa` → that address.
3. Open `https://docs.home.arpa:8443`. The certificate comes from Caddy's own certificate authority; install its root certificate once on every device. Fetch it with `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Settings › Security › Install certificate › CA certificate*; iPhone: open the file, install the profile, then switch it on under *General › About › Certificate Trust Settings*; Windows and macOS: import it as a trusted root.

This site has its own port (8443), published only on the LAN address. It does not rely on the client address: behind rootless Docker, Docker Desktop, Podman or IPv6 every connection can look as if it came from the home network.

Only in a network you trust completely: `DOCS_INSECURE_COOKIE=1` allows sign-in over plain `http://<machine>:8090` – password and session can then be read on the way.

## On the road with a VPN

You set the VPN up yourself; Docs needs nothing for it:

- **Fritzbox / router with WireGuard:** in the Fritzbox "VPN (WireGuard)", connect the phone by QR code. The phone can switch the VPN on by itself whenever it is not on the home Wi-Fi.
- **Tailscale or Headscale:** on the phone and on the Docker machine. The home-network site listens only on the LAN address: let the machine advertise the home network as a subnet route, or set `DOCS_LAN_BIND` to its Tailscale address.

If Docs cannot be reached (VPN off, no network), the app opens anyway and asks about the VPN. Scans wait on the device; when the intake is public (`DOCS_INTAKE_URL`), the app also tries them over your personal intake link, and the banner says that they arrive there only once one did.

## Only the intake public

The intake port takes scans and files with a personal code and shows nothing:

1. In `.env`: profiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, random), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.
2. In DNS: `in.your-domain.com` → your public address; in the router ports 80 and 443 to the Docker machine.
3. Caddy fetches the certificate itself. Your personal link is under [Settings › Sources](/settings/sources).

The intake port itself stays on `127.0.0.1` (`DOCS_INTAKE_BIND`); only Caddy reaches it. It is never behind the sign-in service – the personal code is the key.

## The whole app on the internet (Authelia)

Only with a sign-in service in front: **Authelia** (profile `authelia`) asks for the password **and** a second factor (authenticator app or passkey) before anything of Docs can be reached. At home the login card keeps working – same account, same password.

1. Start from `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, the hosts `DOCS_APP_HOST` (the app) and `DOCS_AUTH_HOST` (Authelia's page) under one domain `DOCS_AUTH_DOMAIN`, and `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.
2. DNS for both hosts → your public address; router ports 80 and 443 to the machine. Then `docker compose up -d`; Authelia's keys are created by themselves.
3. Open the app's address, sign in on Authelia's page as the administrator and set up the second factor. Authelia sends a confirmation code: by mail if `DOCS_AUTH_SMTP_*` is set, otherwise into a file – read the very first one on the server with `docker compose exec docs cat /authelia/notify/notification.txt`.

Without a sign-in service (`DOCS_FORWARD_AUTH=off`) the public site refuses every request. Tunnels through other services (e.g. Cloudflare) are not planned: they break the encryption open.

**Two things protect the way in:**

- `DOCS_PROXY_SECRET` (make one with `openssl rand -hex 32`): only the sign-in step of Caddy or NPM sends it to Docs, and Docs takes a person from the proxy only together with it. A proxy host that lacks the Authelia snippet then shows the login card instead of handing out someone's account. Without the secret Docs does not start in this setup.
- A domain of Authelia's own: `DOCS_AUTH_DOMAIN=docs.example.com` with the portal at `auth.docs.example.com`. Every site under the cookie domain receives Authelia's sign-in cookie – so not `example.com` when other things run there.

**How long a sign-in lasts:** `DOCS_AUTH_INACTIVITY` (default 1h without a request), `DOCS_AUTH_EXPIRATION` (12h at most), `DOCS_AUTH_REMEMBER_ME` (3d with "remember me"; `-1` switches it off). When a sign-in has ended, the installed app goes to Authelia's page by itself and comes back to the page it was on.

**Links with their own key:** the calendar subscription (`/calendar/…`) and the buttons in reminders (`/act/…`) pass Authelia, so the phone calendar can fetch the due dates from outside. Docs signs these links and they expire; whoever holds one can use it – renew the calendar link under [Settings › Reminders](/settings/reminders) if it got out. Some weeks before the calendar link ends, Docs reminds you.

## People with Authelia

Nobody edits files: Docs manages the people and writes Authelia's user list itself.

- **First administrator:** from `.env` at the first start.
- **Add, switch off, make administrator:** [Administration › People](/admin/people), as always. Switched off means no sign-in at all, neither on the login card nor through Authelia; open sessions end.
- **Password:** one password for both ways in. A change, or a reset by an administrator (one-time password), applies to both at once.
- **Second factor:** each person sets it up on Authelia's page (link in [Settings › General](/settings)). Without mail, administrators find the codes under Administration › People › **Sign-in messages** and pass them on in person.
- **In Docs:** spaces, entities, memberships, administrators. **At Authelia:** the second factor and the sign-in from outside.
- **Mail address:** needed for everyone, because Authelia sends the codes for the second factor there.
- **Reset, switching off, "Sign out everywhere":** Docs also ends the Authelia sessions it has seen. Limit: Authelia does not tell Docs when a session signed in, so Docs goes by when it first saw it. A session that did not reach Docs before, and its use at other sites under the same cookie domain, last until Authelia ends them – keep "remember me" short.
- **Other services:** Authentik (as in the Werkbank) with `DOCS_AUTH_PROXY=external` and `DOCS_FORWARD_AUTH=authentik` – the people are then managed in Authentik, and Docs takes each person over at their first visit. A user directory with a web page such as LLDAP (own container) can stand behind Authelia or Authentik.

## Nginx Proxy Manager

Profile `npm` (example `exposed-npm.env`), managed in the browser at `http://127.0.0.1:81` on the machine (from elsewhere: `ssh -L 81:127.0.0.1:81 <machine>`). Its first sign-in `admin@example.com` / `changeme` is publicly known – change e-mail and password at once. Then three proxy hosts, each with "Request a new SSL Certificate", "Force SSL" and "HSTS", and under *Advanced* the text of the file from the `npm/` folder:

| Host | Forward to | Advanced |
|---|---|---|
| app | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| intake | `intake`, 8091 | `intake-advanced.conf` |

The configurator on the homepage lists these proxy hosts filled in with your names, the text for *Advanced* ready to copy.

`docs-advanced.conf` also sends `DOCS_PROXY_SECRET` (`authelia-init` writes it from `.env` for NPM). Use it on every proxy host to `docs` that goes through Authelia; a host without it cannot name a person.

NPM serves every host on its public port 443, so a home-network host there could be reached from the internet as well. At home use the Authelia address, or take Caddy, which serves the home network on its own port.

## Sharing from the phone

Android: the installed app and the installed intake app are in the share menu (Chrome, Edge, Samsung Internet; not Firefox); shared files wait on the phone until Docs or the intake port can be reached. iPhone: a shortcut every person builds once with their own intake link – it only needs the intake port, no VPN. Step by step: [Scanning with phone and PC › Sharing from the phone](/help/scan#sharing-from-the-phone).
