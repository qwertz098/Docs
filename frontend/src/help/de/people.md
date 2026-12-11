# Personen, Bereiche, Administration

Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Einstellungen: [Allgemein](/settings).

## Anmeldung

- **Ohne Anmeldung** (`DOCS_AUTH=none`, Vorlage `examples/single.env`): Docs läuft für eine Person, nur auf diesem Rechner.
- **Mit Anmeldung** (`DOCS_AUTH=local`): jede Person hat Benutzername und Passwort (mindestens 10 Zeichen) und meldet sich an der Anmeldekarte von Docs an. Den ersten Administrator legen `DOCS_ADMIN_LOGIN` und `DOCS_ADMIN_PASSWORD` in der `.env` an (einmalig; danach das Passwort in Docs ändern). Angemeldet wird nur über **https** ([Von außen erreichbar](/help/reach)).
- **Aus dem Internet** (`DOCS_AUTH_PROXY=authelia`): dieselben Konten melden sich auf Authelias Seite an, mit zweitem Faktor. Mit `external` (z. B. Authentik) kommen die Personen aus diesem Dienst.
- Nach einigen falschen Passwörtern für einen Benutzernamen von einer Adresse (oder vielen von einer Adresse) wartet jeder weitere Versuch von dort länger, bis zu 15 Minuten; von einer anderen Adresse geht das Konto weiter, so kann es niemand sperren. Das überdauert einen Neustart.

## Passwort und Sitzungen

- **Neue Person:** ein Administrator legt sie unter [Einstellungen › Personen](/settings/people) mit Name, Zugangsname und E-Mail an. Ein dort vergebenes Passwort ist ein Einmal-Passwort: die Person wählt bei der ersten Anmeldung ihr eigenes. Ohne Passwort über **Passwort zurücksetzen** ein Einmal-Passwort erzeugen.
- **Ein Passwort setzen** für jemand anderen verlangt dein eigenes Passwort. Mit Authelia braucht jede Person eine Mail-Adresse.
- **Eigenes Passwort ändern:** [Einstellungen › Allgemein](/settings) › Passwort ändern. Deine anderen Geräte werden abgemeldet.
- **Abmelden** beendet diese Sitzung; **Überall abmelden** beendet die Sitzungen auf allen deinen Geräten (z. B. nach dem Verlust eines Telefons). Über Authelia angemeldet, meldet Abmelden dich auch dort ab.
- **Abmelden mit wartenden Scans:** Docs fragt vorher – jetzt senden, für dich behalten (sie gehen erst hoch, wenn du dich wieder anmeldest, nie unter einem anderen Konto) oder löschen. Das Gerät vergisst außerdem deinen Einwurf-Link und den angefangenen Scan.
- **Vergessen:** ein Administrator wählt bei der Person unter [Einstellungen › Personen](/settings/people) **Passwort zurücksetzen** und bestätigt mit dem eigenen Passwort. Docs zeigt einmal ein **Einmalpasswort** – persönlich weitergeben. Die Sitzungen der Person enden; bei der nächsten Anmeldung setzt sie zuerst ein neues Passwort.
- **Kein Administrator kommt mehr hinein:** auf dem Server `docker compose exec docs python -m app.auth set-password <login>`.
- Ein Zurücksetzen per Mail gibt es nicht.

## Administration

Administratoren sehen in den Einstellungen die Gruppe **Administration**: [Personen](/settings/people) (anlegen, Administrator, aktiv, Passwort zurücksetzen), [KI](/settings/ai), [Sicherung](/settings/backup), [Import](/settings/import), [Quarantäne](/settings/quarantine) und **Bankleitzahlen**. Sie bekommen die Meldungen zu Sicherung und Integrität. Mindestens ein aktiver Administrator bleibt immer.

Bei mehr als einer Person legen nur Administratoren gemeinsame **Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe** an, ändern und löschen sie; alle nutzen sie. Das Protokoll zeigt jeder Person nur Einträge zu Dokumenten und Bereichen, die sie lesen darf.
