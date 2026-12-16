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

## Wie die Teile zusammenhängen

Das Bild oben, von außen nach innen:

- **Ports:** Jeder hat seine eigene Adresse in der `.env`: 443 (und 80) für die öffentlichen Seiten des Proxys, 8443 für die Heimnetz-Seite auf der LAN-Adresse, 25 für den Mail-Empfänger. Der eigene Port der App (8090) und der Einwurf-Port (8091) bleiben auf `127.0.0.1`.
- **Reverse Proxy:** Caddy oder Nginx Proxy Manager nimmt https an und reicht an Docs weiter – für die öffentliche App erst, wenn Authelia ja gesagt hat, zusammen mit dem gemeinsamen Geheimnis `DOCS_PROXY_SECRET`.
- **Docs** liefert die App, die API, MCP für KI-Werkzeuge und die Uploads der Desktop-App. Einwurf-Port und Mail-Empfänger haben kein Netz zu Docs: Sie geben Dateien über einen Unix-Socket ab, der nur Einwürfe annimmt. Der Agent-Container erreicht Docs genauso, über einen eigenen Socket und mit einem kurzlebigen Schlüssel.
- **Innen:** Sandbox, Virenscanner und KI-Leser sitzen in einem Netz ohne Internet; nur Docs erreicht die Datenbank. Dienste außerhalb deines Netzes (KI-Anbieter, Microsoft 365, WebDAV, Postfächer) werden nur benutzt, wo du sie einrichtest.
- Jeder Schalter ist eine Zeile in der `.env`; die vollständige Liste steht in `.env.example` und im README.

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

Ist Docs nicht erreichbar (VPN aus, kein Netz), öffnet die App trotzdem und fragt nach dem VPN. Scans warten auf dem Gerät; ist der Einwurf öffentlich (`DOCS_INTAKE_URL`), versucht die App sie auch über deinen persönlichen Einwurf-Link, und der Hinweis sagt erst dann, dass sie dort ankommen, wenn einer angekommen ist.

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

**Zwei Dinge schützen den Zugang:**

- `DOCS_PROXY_SECRET` (erzeugen mit `openssl rand -hex 32`): Nur der Anmeldeschritt von Caddy oder NPM schickt es an Docs, und Docs übernimmt eine Person vom Proxy nur zusammen damit. Ein Proxy-Host ohne den Authelia-Schnipsel zeigt dann die Login-Karte, statt jemandes Konto herauszugeben. Ohne das Geheimnis startet Docs in diesem Aufbau nicht.
- Eine eigene Domain für Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` mit dem Portal unter `auth.docs.example.com`. Jede Seite unter der Cookie-Domain bekommt Authelias Anmelde-Cookie – also nicht `example.com`, wenn dort noch anderes läuft.

**Wie lange eine Anmeldung gilt:** `DOCS_AUTH_INACTIVITY` (Standard 1h ohne Anfrage), `DOCS_AUTH_EXPIRATION` (höchstens 12h), `DOCS_AUTH_REMEMBER_ME` (3d mit „angemeldet bleiben“; `-1` schaltet es ab). Ist eine Anmeldung abgelaufen, geht die installierte App von selbst auf Authelias Seite und kehrt danach auf die Seite zurück, auf der sie war.

**Links mit eigenem Schlüssel:** Das Kalender-Abo (`/calendar/…`) und die Knöpfe in Erinnerungen (`/act/…`) kommen an Authelia vorbei, damit der Kalender am Telefon die Fristen auch von unterwegs abrufen kann. Docs signiert diese Links, und sie laufen ab; wer einen hat, kann ihn benutzen – den Kalender-Link unter [Einstellungen › Erinnerungen](/settings/reminders) erneuern, wenn er in falsche Hände geraten ist. Einige Wochen bevor der Kalender-Link endet, erinnert Docs daran.

## Personen mit Authelia

Niemand bearbeitet Dateien: Docs verwaltet die Personen und schreibt Authelias Benutzerliste selbst.

- **Erster Administrator:** aus der `.env` beim ersten Start.
- **Anlegen, abschalten, zum Administrator machen:** [Administration › Personen](/admin/people), wie immer. Abgeschaltet heißt: keine Anmeldung mehr, weder an der Anmeldekarte noch über Authelia; offene Sitzungen enden.
- **Passwort:** ein Passwort für beide Wege. Eine Änderung oder ein Zurücksetzen durch einen Administrator (Einmalpasswort) gilt für beide zugleich.
- **Zweiter Faktor:** jede Person richtet ihn auf Authelias Seite ein (Link unter [Einstellungen › Allgemein](/settings)). Ohne Mail finden Administratoren die Codes unter Administration › Personen › **Anmelde-Nachrichten** und geben sie persönlich weiter.
- **In Docs:** Bereiche, Entitäten, Mitgliedschaften, Administratoren. **Bei Authelia:** der zweite Faktor und die Anmeldung von außen.
- **Mail-Adresse:** für jede Person nötig, weil Authelia die Codes für den zweiten Faktor dorthin schickt.
- **Zurücksetzen, Abschalten, „Überall abmelden“:** Docs beendet auch die Authelia-Sitzungen, die es gesehen hat. Grenze: Authelia sagt Docs nicht, wann sich eine Sitzung angemeldet hat; Docs richtet sich danach, wann es sie zuerst gesehen hat. Eine Sitzung, die vorher nie bei Docs war, und ihre Nutzung bei anderen Seiten unter derselben Cookie-Domain gelten, bis Authelia sie beendet – „angemeldet bleiben“ also kurz halten.
- **Andere Dienste:** Authentik (wie in der Werkbank) mit `DOCS_AUTH_PROXY=external` und `DOCS_FORWARD_AUTH=authentik` – dann werden die Personen in Authentik verwaltet, und Docs übernimmt jede Person bei ihrem ersten Besuch. Ein Benutzerverzeichnis mit Weboberfläche wie LLDAP (eigener Container) kann hinter Authelia oder Authentik stehen.

## Nginx Proxy Manager

Profil `npm` (Vorlage `exposed-npm.env`), Verwaltung im Browser unter `http://127.0.0.1:81` auf dem Rechner (von anderswo: `ssh -L 81:127.0.0.1:81 <rechner>`). Die erste Anmeldung `admin@example.com` / `changeme` ist öffentlich bekannt – E-Mail und Passwort sofort ändern. Dann drei Proxy Hosts, jeweils mit „Request a new SSL Certificate“, „Force SSL“ und „HSTS“, und unter *Advanced* der Text der Datei aus dem Ordner `npm/`:

| Host | Weiter an | Advanced |
|---|---|---|
| App | `docs`, 8080 | `docs-advanced.conf` |
| Authelia | `authelia`, 9091 | `auth-advanced.conf` |
| Einwurf | `intake`, 8091 | `intake-advanced.conf` |

Der Konfigurator auf der Homepage gibt diese Proxy Hosts mit deinen Namen aus, den Text für *Advanced* fertig zum Kopieren.

`docs-advanced.conf` schickt auch `DOCS_PROXY_SECRET` mit (`authelia-init` schreibt es für NPM aus der `.env`). Auf jedem Proxy-Host zu `docs`, der über Authelia läuft, verwenden; ein Host ohne ihn kann keine Person nennen.

NPM bedient jeden Host auf seinem öffentlichen Port 443; ein Heimnetz-Host dort wäre also auch aus dem Internet erreichbar. Zuhause die Authelia-Adresse nutzen oder Caddy nehmen, das das Heimnetz auf einem eigenen Port bedient.

## Teilen vom Telefon

Android: die installierte App und die installierte Einwurf-App stehen im Teilen-Menü (Chrome, Edge, Samsung Internet; nicht Firefox); Geteiltes wartet auf dem Telefon, bis Docs oder der Einwurf-Port erreichbar ist. iPhone: ein Kurzbefehl, den jede Person einmal mit dem eigenen Einwurf-Link baut – er braucht nur den Einwurf-Port, kein VPN. Schritt für Schritt: [Scannen mit Telefon und PC › Teilen vom Telefon](/help/scan#teilen-vom-telefon).
