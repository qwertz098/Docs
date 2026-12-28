# Personen, Bereiche, Administration

Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Einstellungen: [Allgemein](/settings).

## Anmeldung

- **Ohne Anmeldung** (`DOCS_AUTH=none`, Vorlage `examples/single.env`): Docs läuft für eine Person, nur auf diesem Rechner.
- **Mit Anmeldung** (`DOCS_AUTH=local`): jede Person hat Benutzername und Passwort (mindestens 10 Zeichen) und meldet sich an der Anmeldekarte von Docs an. Den ersten Administrator legen `DOCS_ADMIN_LOGIN` und `DOCS_ADMIN_PASSWORD` in der `.env` an (einmalig; danach das Passwort in Docs ändern). Angemeldet wird nur über **https** ([Von außen erreichbar](/help/reach)).
- **Aus dem Internet** (`DOCS_AUTH_PROXY=authelia`): dieselben Konten melden sich auf Authelias Seite an, mit zweitem Faktor. Mit `external` (z. B. Authentik) kommen die Personen aus diesem Dienst.
- **Mit einem Konto bei einem Anmeldedienst** (OpenID Connect, `DOCS_OIDC_ISSUER`): Ist es auf dem Server eingeschaltet, zeigt die Login-Karte zusätzlich *Mit … anmelden* (Pocket ID, Authentik, ein Firmenkonto). Verbinde dein Konto einmal unter [Einstellungen › Allgemein](/settings) › Anmeldung mit *Verbinden* und deinem Docs-Passwort; das Passwort gilt weiter. Eine solche Anmeldung hält 12 Stunden, wenn nichts anderes eingestellt ist.
- Nach einigen falschen Passwörtern für einen Benutzernamen von einer Adresse (oder vielen von einer Adresse) wartet jeder weitere Versuch von dort länger, bis zu 15 Minuten; von einer anderen Adresse geht das Konto weiter, so kann es niemand sperren. Das überdauert einen Neustart.
- **Apps und KI-Werkzeuge:** Die Desktop-App (Server-Modus) bekommt nach deiner Bestätigung einen **Geräte-Schlüssel** – sie darf nur Dateien in deinen persönlichen Bereich hochladen. KI-Werkzeuge erreichen Docs über MCP mit einem Schlüssel, der deine Rechte hat; Löschen, Verschieben, Teilen, Rechte ändern und die anderen als Vorschlag markierten Werkzeuge werden Vorschläge, die du bestätigst, andere Änderungen werden direkt ausgeführt, Werkzeuge nur für Menschen werden abgelehnt. Das eigene Docs der Desktop-App (*Nur dieser Rechner*) verlangt bei jeder Anfrage seinen Installations-Schlüssel. Siehe [Desktop-App](/help/desktop) und [KI](/help/ai).

![Wege der Anmeldung: Login-Karte, Anmeldedienst, Geräte-Schlüssel, Installations-Schlüssel, MCP-Schlüssel](/help/signin-paths.png)

## Passwort und Sitzungen

- **Neue Person:** ein Administrator legt sie unter [Administration › Personen](/admin/people) mit Name, Zugangsname und E-Mail an. Ein dort vergebenes Passwort ist ein Einmal-Passwort: die Person wählt bei der ersten Anmeldung ihr eigenes. Ohne Passwort über **Passwort zurücksetzen** ein Einmal-Passwort erzeugen.
- **Ein Passwort setzen** für jemand anderen verlangt dein eigenes Passwort. Mit Authelia braucht jede Person eine Mail-Adresse.
- **Eigenes Passwort ändern:** [Einstellungen › Allgemein](/settings) › Passwort ändern. Deine anderen Geräte werden abgemeldet.
- **Abmelden** beendet diese Sitzung; **Überall abmelden** beendet die Sitzungen auf allen deinen Geräten (z. B. nach dem Verlust eines Telefons). Über Authelia angemeldet, meldet Abmelden dich auch dort ab.
- **Abmelden mit wartenden Scans:** Docs fragt vorher – jetzt senden, für dich behalten (sie gehen erst hoch, wenn du dich wieder anmeldest, nie unter einem anderen Konto) oder löschen. Das Gerät vergisst außerdem deinen Einwurf-Link und den angefangenen Scan.
- **Vergessen:** ein Administrator wählt bei der Person unter [Administration › Personen](/admin/people) **Passwort zurücksetzen** und bestätigt mit dem eigenen Passwort. Docs zeigt einmal ein **Einmalpasswort** – persönlich weitergeben. Die Sitzungen der Person enden; bei der nächsten Anmeldung setzt sie zuerst ein neues Passwort.
- **Kein Administrator kommt mehr hinein:** auf dem Server `docker compose exec docs python -m app.auth set-password <login>`.
- Ein Zurücksetzen per Mail gibt es nicht.

## Administration

Administratoren haben einen eigenen Menüpunkt **Administration** (neben den Einstellungen, am Telefon unter *Mehr*): [Personen](/admin/people) (anlegen, Administrator, aktiv, Passwort zurücksetzen), [KI](/admin/ai), [Sicherung](/admin/backup), [Import](/admin/import), [Quarantäne](/admin/quarantine), [Apps](/admin/apps), [Bankleitzahlen](/admin/bank-codes) und [Sprachen der Texterkennung](/admin/ocr-languages). Sie bekommen die Meldungen zu Sicherung und Integrität. Mindestens ein aktiver Administrator bleibt immer.

Bei mehr als einer Person legen nur Administratoren gemeinsame **Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe** an, ändern und löschen sie; alle nutzen sie. Das Protokoll zeigt jeder Person nur Einträge zu Dokumenten und Bereichen, die sie lesen darf.

## Gruppen

Gruppen machen Zugriffe bei vielen Personen leichter zu organisieren: Unter [Administration › Personen](/admin/people) › **Gruppen** legt ein Administrator eine Gruppe an (Name, Beschreibung), nimmt Personen auf oder heraus und gibt der Gruppe **Lese-** oder **Schreibrecht** auf Entitäten. Jedes Mitglied bekommt diesen Zugriff; hat jemand zusätzlich ein eigenes Recht, zählt das höhere. Wer aus einer Gruppe genommen wird (oder wenn die Gruppe gelöscht wird), verliert den Zugriff sofort – Listen, Suche, Fragen, Zahlen, Export und der Agent folgen sofort.

- Einen **persönlichen Bereich** gibt nur sein Eigentümer für eine Gruppe frei: [Einstellungen › Allgemein](/settings) › der Bereich › *Für eine Gruppe freigeben*.
- **Anmeldedienst davor:** Mit `DOCS_AUTH_PROXY=external` (z. B. Authentik) kann eine Gruppe *Mitglieder vom Anmeldedienst übernehmen*: wer dort in der gleichnamigen Gruppe ist, ist in Docs Mitglied, geprüft bei jeder Anmeldung. Mit `authelia` ist Docs maßgeblich und schreibt die Gruppennamen in Authelias Benutzerdatei (nutzbar in Authelias Zugriffsregeln).
- **OpenID Connect:** Mit `DOCS_OIDC_ISSUER` können Gruppen ihre Mitglieder ebenso von dort übernehmen; wer in der Administratorgruppe (`docs-admins`) ist, wird Administrator. Beides wird bei jeder Anmeldung geprüft.
- **Rechte enden sofort:** eine Person aus einer Gruppe, eine Gruppe aus einem Bereich oder ein Mitglied aus einem Bereich zu nehmen wirkt sofort; *Rückgängig* gibt das Recht zurück.
- **Grenze mit Anmeldedienst davor:** Nach *Überall abmelden* oder einem Zurücksetzen des Passworts lehnt Docs die Sitzungen des Dienstes ab, die es schon gesehen hat. Eine Sitzung, die Docs nie gesehen hat (beim Dienst angemeldet, Docs noch nicht geöffnet), bleibt gültig, bis sie beim Dienst abläuft (Authelia: `session.expiration` und `inactivity`).
