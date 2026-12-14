# App on the phone

Docs is a web app (PWA): open it in the browser and choose **Add to home screen**. Installing needs **https** – at home Caddy's address with its root certificate on the phone, see [Reachable from outside](/help/reach).

- **At home:** open the address in the home network and install; scans on the road wait on the phone.
- **On the road** with a VPN, or through Authelia when the app is on the internet: the full app everywhere.
- **Intake app:** your intake link as its own app – only scan and send.
- On the phone: at the bottom Stack, Documents, Scan, Tasks and **More** (objects, settings, help, **Upload files**, and the waiting scans when there are any).
- **Waiting scans:** scans that have not reached Docs yet are listed on [Scan](/scan) with the reason; their number shows on Scan in the bar. Try again, save as PDF or delete each one.

## On the server

The Docs container runs as user 10001. Folders of the machine that it writes into – the scanner folder (`./consume`) and the backup folder (`./backups`) – must belong to that user, or backups and "move after taking" fail. Once, in the Docs folder:

```
mkdir -p consume backups && sudo chown -R 10001 consume backups
```

Mount a NAS share with `uid=10001`. Import folders only need to be readable.

**Web pages and Office files as PDF (optional):** add the profile `render` to `COMPOSE_PROFILES` and set `DOCS_RENDER_URL=http://gotenberg:3000` in `.env`. Gotenberg then runs in its own container without internet; *Status* in the side bar shows whether it is reachable.

## Desktop app

For Windows, Linux and macOS there is also a [desktop app](/help/desktop) with watched folder, *Send to › Docs*, scanner and tray icon. At its first start you choose:

- **Connect to a Docs server** – Docs runs on a server or NAS (this page); the app is a client. For several people and access from everywhere.
- **Only this computer** – the app starts its own Docs, without server, Docker or sign-in. For trying it out or one person on one PC. Text recognition with Tesseract; AI only through a provider you choose or your subscription agent – no AI models on the PC. Later you can [move to a server](/help/desktop#move-to-a-server) with a backup set.
