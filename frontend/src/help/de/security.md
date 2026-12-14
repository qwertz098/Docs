# Sicherheit

## Dateien von außen

- **Prüfung beim Eingang:** der Inhalt muss zum Dateinamen passen; PDFs mit JavaScript, Aktionen beim Öffnen, eingebetteten Dateien oder Formularen, die Daten senden, Office-Dateien mit Makros und Archive mit Programmen kommen in die Quarantäne statt auf den Stapel.
- **Sandbox (optional):** prüft und liest jede Datei von außen in einem eigenen Container ohne Internet, ohne Datenbank und Speicher. Antwortet sie nicht, kommt die Datei in die Quarantäne.
- **Webseiten (optionale PDF-Umwandlung):** Docs öffnet eine HTML-Datei nie selbst in einem Browser. Mit der Umwandlung (Gotenberg, eigener Container ohne Internet) wird die Seite ohne JavaScript und ohne Nachladen von außen zu einem PDF; das PDF wird wie eine neue Datei geprüft. Ohne sie, oder wenn sie scheitert, kommt die Seite in die Quarantäne.
- **Ohne Sandbox:** Docs liest jede Datei in einem eigenen Kindprozess mit den Grenzen der Sandbox für Speicher und Zeit; eine Datei, die an eine Grenze stößt, wird ohne Text und mit einem Hinweis abgelegt. Nur unter Windows liest Docs im eigenen Prozess.
- **Quarantäne:** Dateien, die gefährlich aussehen oder nicht geprüft werden konnten, werden beiseitegelegt statt abgelegt. Administratoren sehen sie unter [Administration › Quarantäne](/admin/quarantine) mit Grund und Herkunft und **geben sie frei** (sie werden ein Dokument auf dem Stapel) oder **verwerfen** sie. Ein KI-Agent darf eine Freigabe nur vorschlagen; eine Person bestätigt sie unter [Aufgaben](/tasks). Dateien des ERP erscheinen dort nur als „Datei des ERP“: Administratoren dürfen sie verwerfen, freigeben kann sie nur das ERP.
- **Virenscanner (optional):** ClamAV neben der Sandbox, ohne Internet; ein eigener Helfer holt die Signaturen.
- **Mail:** erlaubte Absender werden nur an der Absenderadresse (From) erkannt, ohne SPF oder DKIM – siehe [Mail](/help/mail).

## Anmeldung und Sitzungen

- Passwörter liegen als scrypt-Hash vor; angemeldet wird nur über https; das Sitzungs-Cookie ist HttpOnly und SameSite=Strict.
- Vom vorgeschalteten Anmeldedienst (Authelia, Authentik) übernimmt Docs die Person nur bei Anfragen, die über Caddy oder Nginx Proxy Manager dieses Stacks kommen (oder von einer Adresse in `DOCS_TRUSTED_PROXIES`); dieselben Kopfzeilen von anderswo werden ignoriert.
- Docs übernimmt diese Person nur zusammen mit dem gemeinsamen Geheimnis `DOCS_PROXY_SECRET`, das nur der Anmeldeschritt von Caddy oder NPM schickt; ein Proxy-Host ohne es bekommt die Login-Karte. Nach einem Zurücksetzen des Passworts, dem Abschalten oder „Überall abmelden“ lehnt Docs auch die Sitzungen des Anmeldedienstes ab, die es vorher gesehen hat.
- Falsche Passwörter zählen je Login **und** Adresse, so kann niemand anderes ein Konto sperren; höchstens zwei Passwortprüfungen laufen gleichzeitig.
- Sitzungen liegen auf dem Server: Abmelden (oder überall abmelden) beendet sie sofort, ein Passwortwechsel beendet alle anderen Sitzungen, das Abschalten einer Person ihre.
- Falsche Passwörter bremsen: nach einigen wartet jeder weitere Versuch länger, bis zu 15 Minuten.
- Teilen an Docs (`/share`) und die API-Dokumentation (`/docs`) brauchen eine angemeldete Person.
- Mit mehreren Personen ändern nur Administratoren gemeinsame Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe; das Protokoll zeigt jeder Person nur, was sie lesen darf.
- Aus dem Internet verlangt Authelia Passwort und zweiten Faktor, bevor Docs erreichbar ist ([Von außen erreichbar](/help/reach)).

## Erreichbarkeit

- Jeder Port wird nur auf seiner eigenen Adresse veröffentlicht; Docker geht an der Firewall des Rechners vorbei, deshalb ist diese Adresse die eigentliche Grenze.
- **Heimnetz:** Caddys eigener Port auf der LAN-Adresse. **Unterwegs:** ein VPN oder die App hinter Authelia. **Nur der Einwurf:** Scans mit persönlichem Code, nichts zu sehen.

## In den Containern

- Docs, Sandbox, Einwurf-Port und Mail-Empfänger: schreibgeschütztes Dateisystem, keine zusätzlichen Rechte, Benutzer 10001, ein größenbegrenztes `/tmp`, Grenzen für Speicher und Prozesse.
- Caddy, Authelia, die Sprachmodelle und der KI-Leser laufen ebenfalls schreibgeschützt ohne Rechte; KI-Leser und Virenscanner haben kein Internet.
- Nginx Proxy Manager braucht root; seine erste Anmeldung ist öffentlich bekannt – sofort ändern.

Originale werden nie verändert; jede Änderung steht im Protokoll (mit Prüfsummenkette).
