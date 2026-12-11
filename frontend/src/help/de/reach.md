# Von außen erreichbar

![Zugriffswege: Ports und Adressen, Reverse Proxy, Anmeldedienst, Docs, Dienste, Cloud-Dienste](/help/architecture.png)

Grundsatz: **so wenig wie möglich offen.** Jeder Port wird nur auf der Adresse veröffentlicht, die in der `.env` dafür steht. Docker geht an der Firewall des Rechners vorbei (ufw-Regeln greifen nicht), deshalb ist diese Adresse die eigentliche Grenze – für die App nie `0.0.0.0`.

| Variante | Offen nach außen | Unterwegs |
|---|---|---|
| `single.env` | nichts | – |
| `team-lan.env` | nichts | VPN |
| `team-full.env` | 443 Einwurf, 25 Mail | VPN; Scans, Mail |
| `exposed-caddy.env` | 443 App mit Authelia | überall |
| `exposed-npm.env` | 443 App mit Authelia | überall |

## Im Heimnetz (Caddy)

Docs meldet nur über **https** an; über reines http zum Server antwortet es „https erforderlich“. Caddy (Profil `caddy`) gibt dem Heimnetz eine eigene Adresse:

1. In der `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` und `DOCS_LAN_BIND=` die Adresse dieses Rechners im Heimnetz (`hostname -I`, z. B. `192.168.178.20`).
2. Im DNS des Routers (oder in der hosts-Datei jedes Geräts): `docs.home.arpa` → diese Adresse.
3. `https://docs.home.arpa:8443` öffnen. Das Zertifikat stammt von Caddys eigener Zertifizierungsstelle; ihr Stammzertifikat einmal auf jedem Gerät installieren. Holen mit `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Einstellungen › Sicherheit › Zertifikat installieren › CA-Zertifikat*; iPhone: Datei öffnen, Profil installieren, dann unter *Allgemein › Info › Zertifikatsvertrauenseinstellungen* einschalten; Windows und macOS: als vertrauenswürdige Stammzertifizierungsstelle importieren.

Diese Seite hat einen eigenen Port (8443), der nur auf der LAN-Adresse veröffentlicht wird. Sie verlässt sich nicht auf die Adresse des Aufrufers: hinter rootless Docker, Docker Desktop, Podman oder IPv6 kann jede Verbindung so aussehen, als käme sie aus dem Heimnetz.

Nur in einem Netz, dem du ganz vertraust: `DOCS_INSECURE_COOKIE=1` erlaubt die Anmeldung über reines `http://<rechner>:8090` – Passwort und Sitzung sind dann unterwegs lesbar.

## Unterwegs mit VPN

Das VPN richtest du selbst ein, Docs braucht dafür nichts:

- **Fritzbox / Router mit WireGuard:** in der Fritzbox „VPN (WireGuard)“, Telefon per QR-Code verbinden. Das Telefon kann das VPN automatisch einschalten, sobald es nicht im WLAN ist.
- **Tailscale oder Headscale:** auf Telefon und Docker-Rechner. Die Heimnetz-Seite lauscht nur auf der LAN-Adresse: den Rechner das Heimnetz als Subnetz-Route anbieten lassen oder `DOCS_LAN_BIND` auf seine Tailscale-Adresse setzen.

Ist Docs nicht erreichbar (VPN aus, kein Netz), öffnet die App trotzdem, fragt nach dem VPN und scannt über den Einwurf.

## Nur den Einwurf öffentlich

Der Einwurf-Port nimmt Scans und Dateien mit persönlichem Code an und zeigt nichts:

1. In der `.env`: Profile `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.deine-domain.de`, `DOCS_INBOX_TOKEN=` (lang, zufällig), `DOCS_INTAKE_URL=https://in.deine-domain.de`, `DOCS_PROXY_BIND=0.0.0.0`.
2. Im DNS: `in.deine-domain.de` → deine öffentliche Adresse; im Router Ports 80 und 443 an den Docker-Rechner.
3. Caddy holt das Zertifikat selbst. Deinen persönlichen Link findest du unter [Einstellungen › Quellen](/settings/sources).

Der Einwurf-Port selbst bleibt auf `127.0.0.1` (`DOCS_INTAKE_BIND`); nur Caddy erreicht ihn. Er steht nie hinter dem Anmeldedienst – der persönliche Code ist der Schlüssel.

## Die ganze App im Internet (Authelia)

Nur mit einem Anmeldedienst davor: **Authelia** (Profil `authelia`) verlangt Passwort **und** zweiten Faktor (Authenticator-App oder Passkey), bevor irgendetwas von Docs erreichbar ist. Zuhause bleibt die Anmeldekarte von Docs – dasselbe Konto, dasselbe Passwort.

1. Ausgangspunkt `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, die Hosts `DOCS_APP_HOST` (die App) und `DOCS_AUTH_HOST` (Authelias Seite) unter einer Domain `DOCS_AUTH_DOMAIN`, dazu `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.
2. DNS für beide Hosts → deine öffentliche Adresse; im Router Ports 80 und 443 an den Rechner. Dann `docker compose up -d`; Authelias Schlüssel entstehen von selbst.
3. Die Adresse der App öffnen, auf Authelias Seite als Administrator anmelden und den zweiten Faktor einrichten. Authelia schickt einen Bestätigungscode: per Mail, wenn `DOCS_AUTH_SMTP_*` gesetzt ist, sonst in eine Datei – den allerersten liest du auf dem Server mit `docker compose exec docs cat /authelia/notify/notification.txt`.

Ohne Anmeldedienst (`DOCS_FORWARD_AUTH=off`) lehnt die öffentliche Seite jede Anfrage ab. Tunnel über fremde Dienste (z. B. Cloudflare) sind nicht vorgesehen: sie brechen die Verschlüsselung auf.

## Personen mit Authelia

Niemand bearbeitet Dateien: Docs verwaltet die Personen und schreibt Authelias Benutzerliste selbst.

- **Erster Administrator:** aus der `.env` beim ersten Start.
- **Anlegen, abschalten, zum Administrator machen:** [Einstellungen › Personen](/settings/people), wie immer. Abgeschaltet heißt: keine Anmeldung mehr, weder an der Anmeldekarte noch über Authelia; offene Sitzungen enden.
- **Passwort:** ein Passwort für beide Wege. Eine Änderung oder ein Zurücksetzen durch einen Administrator (Einmalpasswort) gilt für beide zugleich.
- **Zweiter Faktor:** jede Person richtet ihn auf Authelias Seite ein (Link unter [Einstellungen › Allgemein](/settings)). Ohne Mail finden Administratoren die Codes unter Einstellungen › Personen › **Anmelde-Nachrichten** und geben sie persönlich weiter.
- **In Docs:** Bereiche, Entitäten, Mitgliedschaften, Administratoren. **Bei Authelia:** der zweite Faktor und die Anmeldung von außen.
- **Andere Dienste:** Authentik (wie in der Werkbank) mit `DOCS_AUTH_PROXY=external` und `DOCS_FORWARD_AUTH=authentik` – dann werden die Personen in Authentik verwaltet, und Docs übernimmt jede Person bei ihrem ersten Besuch. Ein Benutzerverzeichnis mit Weboberfläche wie LLDAP (eigener Container) kann hinter Authelia oder Authentik stehen.

## Nginx Proxy Manager

Profil `npm` (Vorlage `exposed-npm.env`), Verwaltung im Browser unter `http://127.0.0.1:81` auf dem Rechner (von anderswo: `ssh -L 81:127.0.0.1:81 <rechner>`). Die erste Anmeldung `admin@example.com` / `changeme` ist öffentlich bekannt – E-Mail und Passwort sofort ändern. Dann drei Proxy Hosts, jeweils mit „Request a new SSL Certificate“, „Force SSL“ und „HSTS“, und unter *Advanced* der Text der Datei aus dem Ordner `npm/`:

| Host | Weiter an | Advanced |
|---|---|---|
| App | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| Einwurf | `intake`, 8091 | `intake-advanced.conf` |

NPM bedient jeden Host auf seinem öffentlichen Port 443; ein Heimnetz-Host dort wäre also auch aus dem Internet erreichbar. Zuhause die Authelia-Adresse nutzen oder Caddy nehmen, das das Heimnetz auf einem eigenen Port bedient.

## Teilen vom Telefon

- **Android:** die installierte App steht im Teilen-Menü; geteilte Dateien landen auf dem Stapel. Du musst angemeldet sein; sonst bittet Docs, dich anzumelden und noch einmal zu teilen.
- **iPhone:** Apple lässt Web-Apps nicht ins Teilen-Menü. Ein Kurzbefehl hilft: in der App *Kurzbefehle* einen anlegen, „Im Share-Sheet anzeigen“ einschalten (Dateien, Bilder, PDFs), Aktion *Inhalte von URL abrufen*: URL = dein Einwurf-Link + `/capture`, Methode *POST*, Anfragetext *Formular*, Feld `pdf` vom Typ *Datei* = *Kurzbefehleingabe*. Dann steht „Docs“ im Teilen-Menü – auch ohne VPN.
