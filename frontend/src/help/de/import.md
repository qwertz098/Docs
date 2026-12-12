# Import aus Paperless-ngx und Papra

Unter [Einstellungen › Import](/settings/import) (Administratoren) holst du Dokumente aus Paperless-ngx, Papra oder einer Docs-Sicherung – mit Schlagworten, Partnern, Arten, Text, ASN, Notizen und eigenen Feldern. Dateien bleiben bitgleich, der vorhandene Text wird übernommen (keine zweite Texterkennung). Was schon da ist, wird übersprungen: ein zweiter Lauf holt nur Neues. Importierte Dokumente gelten als abgelegt; Abläufe laufen für sie nicht an.

Erst **Prüfen** (zählt, was drin ist), dann **Import starten**. Der Import läuft im Hintergrund und lässt sich anhalten.

## Paperless-ngx: Export (empfohlen)

1. In Paperless exportieren: `docker compose exec webserver document_exporter ../export` (ohne `--passphrase`; `--zip` geht auch).
2. In der `.env` von Docs: `PAPERLESS_IMPORT_DIR=/pfad/zu/paperless/export` – Docs sieht den Ordner schreibgeschützt unter `/import/paperless`.
3. Import › Paperless-ngx: Export, Ordner wählen, Prüfen, Starten.

Übernommen werden Titel, Inhalt, Datum, Partner, Art, Schlagworte samt Zuordnungsregel und Farbe, ASN, Notizen und eigene Felder. Dokumente mit dem Posteingangs-Schlagwort von Paperless landen auf dem Stapel. Papierkorb nur, wenn angehakt.

## Paperless-ngx: API

Adresse und API-Token (Paperless: Profil › API-Auth-Token). Das Token gilt nur für den Lauf und wird nicht gespeichert. Gut, wenn Paperless auf einem anderen Rechner läuft.

## Papra: Datenordner

Papra hat keinen eigenen Export; Docs liest seinen Datenordner direkt:

1. In der `.env` von Docs: `PAPRA_IMPORT_DIR=/pfad/zu/papra/app-data` (der Ordner mit `db/` und `documents/`).
2. Import › Papra: Datenordner, Prüfen, Starten.

Dateien, die Papra verschlüsselt ablegt, gehen nur über die API.

## Papra: API

Adresse und API-Schlüssel mit den Rechten `organizations:read`, `documents:read` und `tags:read` (Papra: Einstellungen › API-Schlüssel). Alle Organisationen des Kontos werden übernommen.

## Docs-Sicherung

Ein Sicherungssatz unter `/import` oder im Sicherungsordner – etwa beim Umzug von einer Installation in eine andere oder beim Zusammenführen.
