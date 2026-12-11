# Reachable from outside

![Ways in: ports and addresses, reverse proxy, Docs, services, cloud services](/help/architecture.png)

Rule: **open as little as possible.** Docs itself stays in the home network; only what you need goes outside.

| Setup | Open to the internet | Docs on the road |
|---|---|---|
| `single.env` | nothing | – (this machine only) |
| `team-ocr.env` | nothing | over your VPN |
| `team-full.env` | 443 intake, 25 mail | over your VPN; scanning and mail also without |
| + `DOCS_REQUIRE_2FA=1` | 443 the whole app | everywhere, with passkey or code |

## On the road with a VPN (recommended)

You set the VPN up yourself; Docs needs nothing for it:

- **Fritzbox / router with WireGuard:** in the Fritzbox "VPN (WireGuard)", connect the phone by QR code. The phone can switch the VPN on by itself whenever it is not on the home Wi-Fi.
- **Tailscale or Headscale:** no open port; the app on the phone and on the Docker machine, done.

The app installs only over **https** (the live camera needs it too). At home that works with Caddy (`tls internal`, profile `caddy`) or with Tailscale's own certificate.

If Docs cannot be reached (VPN off, no network), the app opens anyway, asks about the VPN and scans over the intake.

## Only the intake public

The intake port takes scans and files and shows nothing – it is the only thing that has to be open without a VPN:

1. In `.env`: profiles `intake,caddy` (or `intake,npm`), `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INTAKE_BIND=127.0.0.1`, `DOCS_TRUSTED_PROXIES=172.16.0.0/12`, `DOCS_INBOX_TOKEN=` (long, random), `DOCS_INTAKE_URL=https://in.your-domain.com`.
2. In DNS: `in.your-domain.com` → your public address; in the router ports 80 and 443 to the Docker machine.
3. Caddy fetches the certificate itself. Your personal link is under [Settings › Sources](/settings/sources).

## Caddy

Profile `caddy`, rules in `caddy/Caddyfile`: the intake public, the app (`DOCS_LAN_HOST`) only for home-network addresses. Nothing to set but the two addresses in `.env`.

## Nginx Proxy Manager

Profile `npm`, managed in the browser at `http://<machine>:81` (first sign-in `admin@example.com` / `changeme`, change it at once):

1. *Hosts › Proxy Hosts › Add*: domain `in.your-domain.com`, forward `http`, host `intake`, port `8091`.
2. *SSL*: "Request a new SSL Certificate", "Force SSL", "HTTP/2".
3. *Advanced*: `client_max_body_size 100m;`
4. For the app in the home network a second proxy host → `docs`, port `8080`, with an *Access List* that allows only the home network.

## The whole app public

Only with a second factor: `DOCS_AUTH=local` and `DOCS_REQUIRE_2FA=1`. Then every sign-in needs the password **and** a passkey or code (see [People](/help/people)). In the proxy, publish the app like the intake (without the home-network limit). Tunnels through other services (e.g. Cloudflare) are not planned: they break the encryption open.

## Sharing from the phone

- **Android:** the installed app is in the share menu; shared files land on the stack.
- **iPhone:** Apple does not let web apps into the share menu. A shortcut helps: in the *Shortcuts* app create one, switch on "Show in Share Sheet" (files, images, PDFs), action *Get Contents of URL*: URL = your intake link + `/capture`, method *POST*, request body *Form*, field `pdf` of type *File* = *Shortcut Input*. Then "Docs" is in the share menu – without a VPN too.
