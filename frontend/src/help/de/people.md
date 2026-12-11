# Personen, Bereiche, Administration

Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Einstellungen: [Allgemein](/settings).

## Anmeldung

- **Ohne Anmeldung** (`DOCS_AUTH=none`, Vorlage `examples/single.env`): Docs läuft für eine Person, nur auf diesem Rechner.
- **Mit Anmeldung** (`DOCS_AUTH=local`): jede Person hat Benutzername und Passwort. Den ersten Administrator legen `DOCS_ADMIN_LOGIN` und `DOCS_ADMIN_PASSWORD` in der `.env` an (einmalig; danach das Passwort in Docs ändern). Ohne sie startet Docs mit Anmeldung nicht.
- Passwort vergessen: `docker compose exec docs python -m app.auth set-password <login>`.

## Administration

Administratoren sehen in den Einstellungen die Gruppe **Administration**: [Personen](/settings/people) (anlegen, Rolle, aktiv), [KI](/settings/ai), [Sicherung](/settings/backup) und [Import](/settings/import). Sie bekommen die Meldungen zu Sicherung und Integrität. Mindestens ein aktiver Administrator bleibt immer.
