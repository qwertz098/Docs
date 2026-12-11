# Von außen erreichbar

![Zugriffswege: Ports und Adressen, Reverse Proxy, Docs, Dienste, Cloud-Dienste](/help/architecture.png)

Grundsatz: **so wenig wie möglich offen.** Docs selbst bleibt im Heimnetz; nach außen geht nur, was du brauchst.

| Variante | Offen nach außen | Docs unterwegs |
|---|---|---|
| `single.env` | nichts | – (nur dieser Rechner) |
| `team-ocr.env` | nichts | über dein VPN |
| `team-full.env` | 443 Einwurf, 25 Mail | über dein VPN; Scannen und Mail auch ohne |
| + `DOCS_REQUIRE_2FA=1` | 443 die ganze App | überall, mit Passkey oder Code |

## Unterwegs mit VPN (empfohlen)

Das VPN richtest du selbst ein, Docs braucht dafür nichts:

- **Fritzbox / Router mit WireGuard:** in der Fritzbox „VPN (WireGuard)“, Telefon per QR-Code verbinden. Das Telefon kann das VPN automatisch einschalten, sobald es nicht im WLAN ist.
- **Tailscale oder Headscale:** kein offener Port; die App auf Telefon und Docker-Rechner, fertig.

Die App installiert sich nur über **https** (auch die Live-Kamera braucht es). Im Heimnetz geht das mit Caddy (`tls internal`, Profil `caddy`) oder mit Tailscales eigenem Zertifikat.

Ist Docs nicht erreichbar (VPN aus, kein Netz), öffnet sich die App trotzdem, fragt nach dem VPN und scannt über den Einwurf.

## Nur der Einwurf öffentlich

Der Einwurf-Port nimmt Scans und Dateien an und zeigt nichts – er ist das einzige, was ohne VPN offen sein muss:

1. In der `.env`: Profile `intake,caddy` (oder `intake,npm`), `DOCS_INTAKE_HOST=in.deine-domain.de`, `DOCS_INTAKE_BIND=127.0.0.1`, `DOCS_TRUSTED_PROXIES=172.16.0.0/12`, `DOCS_INBOX_TOKEN=` (lang, zufällig), `DOCS_INTAKE_URL=https://in.deine-domain.de`.
2. Im DNS: `in.deine-domain.de` → deine öffentliche Adresse; im Router Port 80 und 443 an den Docker-Rechner.
3. Caddy holt das Zertifikat selbst. Dein persönlicher Link steht unter [Einstellungen › Quellen](/settings/sources).

## Caddy

Profil `caddy`, Regeln in `caddy/Caddyfile`: der Einwurf öffentlich, die App (`DOCS_LAN_HOST`) nur für Adressen aus dem Heimnetz. Nichts weiter einzustellen als die beiden Adressen in der `.env`.

## Nginx Proxy Manager

Profil `npm`, Verwaltung im Browser auf `http://<rechner>:81` (erste Anmeldung `admin@example.com` / `changeme`, sofort ändern):

1. *Hosts › Proxy Hosts › Add*: Domain `in.deine-domain.de`, Forward `http`, Host `intake`, Port `8091`.
2. *SSL*: „Request a new SSL Certificate“, „Force SSL“, „HTTP/2“.
3. *Advanced*: `client_max_body_size 100m;`
4. Für die App im Heimnetz ein zweiter Proxy Host → `docs`, Port `8080`, mit einer *Access List*, die nur das Heimnetz erlaubt.

## Die ganze App öffentlich

Nur mit zweitem Faktor: `DOCS_AUTH=local` und `DOCS_REQUIRE_2FA=1`. Dann braucht jede Anmeldung Passwort **und** Passkey oder Code (siehe [Personen](/help/people)). Im Proxy die App wie den Einwurf freigeben (ohne Heimnetz-Beschränkung). Tunnel über fremde Dienste (z. B. Cloudflare) sind nicht vorgesehen: dort wird die Verschlüsselung aufgebrochen.

## Teilen vom Telefon

- **Android:** die installierte App steht im Teilen-Menü; geteilte Dateien landen auf dem Stapel.
- **iPhone:** Apple lässt Web-Apps nicht ins Teilen-Menü. Ein Kurzbefehl hilft: in der App *Kurzbefehle* einen neuen anlegen, „Im Share-Sheet anzeigen“ einschalten (Dateien, Bilder, PDFs), Aktion *Inhalte von URL abrufen*: URL = dein Einwurf-Link + `/capture`, Methode *POST*, Hauptteil *Formular*, Feld `pdf` vom Typ *Datei* = *Kurzbefehleingabe*. Danach steht „Docs“ im Teilen-Menü – auch ohne VPN.
