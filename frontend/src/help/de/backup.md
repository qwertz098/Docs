# Sicherung

Eine Sicherung ist ein **lesbarer Ordner**, den man auch ohne Docs öffnen kann:

```
2026-12-11_023000_full/
├─ index.html          Suche, Schlagworte, Jahre – im Browser öffnen
├─ index.csv           eine Zeile je Dokument
├─ docs.json           alle Angaben (für Wiederherstellen und Import woanders)
├─ files/<Bereich>/<Jahr>/<Datum>_<Titel>.pdf   die Originale, bitgleich
├─ database/           Kopie der Datenbank (nur SQLite)
├─ checksums.sha256    Prüfsummen: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

Alles unter [Administration › Sicherung](/admin/backup) (Administratoren).

## Geplante Sicherungen

- **Rhythmus:** täglich, wöchentlich oder monatlich zu einer Uhrzeit. Verpasste Termine (Docs war aus) werden beim nächsten Start nachgeholt.
- **Komplett oder differenziell:** Komplett enthält jede Sicherung alle Dateien. Differenziell gibt es jede Woche oder jeden Monat eine Vollsicherung, dazwischen nur, was dazukam (`..._diff`, verweist auf die Vollsicherung daneben).
- **Rollierend:** die neuesten N Vollsicherungen bleiben mit ihren differenziellen; ältere fallen weg. Sicherungen von Hand werden nie gelöscht.

## Wohin

- **Sicherungsordner:** in Compose ein eigenes Volume (`DOCS_BACKUP_PATH`), am besten auf einer anderen Platte oder einer NAS-Freigabe.
- **WebDAV:** Nextcloud, ownCloud, die meisten NAS – Adresse des Ordners, Benutzer, Passwort.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP und viele mehr. Einrichten mit `docker compose exec docs rclone config`, dann `remote:ordner` eintragen. Für fremde Clouds ein **crypt**-Remote nehmen: die Dateien werden verschlüsselt, bevor sie das Haus verlassen.
- „Ziel prüfen“ testet, ob das Ziel erreichbar und beschreibbar ist.

## Datenintegrität

Vor jeder Sicherung liest Docs jedes Original neu und vergleicht es mit der Prüfsumme, die seit dem Speichern vorliegt; dazu die Kette des Protokolls und die neuesten Sicherungen. Optional läuft das zusätzlich im eigenen Rhythmus.

- Findet die Prüfung etwas, läuft die Sicherung trotzdem (alles Intakte wird gesichert, Beschädigtes ist in `docs.json` vermerkt), aber **ältere Sicherungen werden nicht gelöscht**, bis alles wieder stimmt.
- Funde und fehlgeschlagene Sicherungen gehen an die Administratoren über ihre [Erinnerungs-Kanäle](/settings/reminders).

## Verschlüsselung der Dateien

Docs kann abgelegte Dateien verschlüsselt auf der Festplatte speichern: Originale, Vorschaubilder, Kopien und die Quarantäne. Alles funktioniert wie bisher. Bei neuen Installationen ist das an; bei einer bestehenden schaltet es ein Administrator hier ein. Vorhandene Dateien werden im Hintergrund umgestellt und bleiben dabei lesbar; Ausschalten entschlüsselt sie wieder.

- **Der Schlüssel** ist `files.key` im Datenordner oder `DOCS_FILES_KEY` in der `.env`. **Bewahre eine Kopie woanders auf: Ohne ihn sind die Dateien verloren.** Sicherungen brauchen ihn nicht.
- **Nicht verschlüsselt:** Texte, Titel und Suchindex in der Datenbank, Sicherungen, der Export-Ordner und Dateien, die in überwachten Ordnern warten.
- **Es schützt** den Dateiordner auf einem NAS oder einer anderen Festplatte und Kopien davon, solange der Schlüssel nicht danebenliegt. Gegen einen gestohlenen Rechner hilft nur eine verschlüsselte Festplatte.
- **Ohne Docs** liest das Skript `tools/docs-decrypt.py` die Dateien mit dem Schlüssel.

## Export-Ordner

![Der Export-Ordner unter Administration › Sicherung](/help/export-folder.png)

Neben den Sicherungen kann Docs einen **Export-Ordner** selbst aktuell halten (Administration › Sicherung › Export-Ordner): die Originale bitgleich (je Dokument seine neueste Version: ein ausgefülltes Formular ausgefüllt), benannt nach einem Muster wie `{space}/{year}/{date}_{title}`, eine `index.html` zum Suchen ohne Docs in jedem Browser, `index.csv` und `docs.json`. Auf Wunsch Kopien in `archive/`: Dokumente mit gedrehten Seiten wie angezeigt, oder ein **durchsuchbares PDF** jedes Dokuments – gedreht wie angezeigt, mit unsichtbarer Textebene auf gescannten Seiten (die Seitenbilder bleiben, wie sie sind). Er läuft alle paar Minuten, wenn sich etwas geändert hat, und schreibt nur, was sich geändert hat; Dokumente im Papierkorb oder in ein anderes übernommene verlassen ihn, selbst abgelegte Dateien bleiben (außer `index.html`, `index.csv` und `docs.json`, die Docs schreibt). Er enthält die Dokumente aller Bereiche: nur für Leute freigeben, die alles sehen dürfen. Er ist kein Backup: kein Papierkorb, keine alten Versionen, keine Wiederherstellung. Den Ordner legt fest, wer Docs betreibt (`DOCS_EXPORT_DIR`, in Compose `./export`).

## Wiederherstellen

- **In der App:** „Wiederherstellen“ neben einem Satz holt jedes Dokument zurück, das hier fehlt – mit denselben IDs, Schlagworten, Text und Papierkorb-Stand. Nichts wird überschrieben oder gelöscht. Was eine neu gestartete Installation schon hat (eingebaute Schlagworte, Dokumenttypen und Objektarten, der erste Administrator), wird über den Namen zugeordnet statt verdoppelt; Zeilen, die sich nicht wiederherstellen lassen, stehen nach der Wiederherstellung in einer Liste.
- **Ganz auf einen Stand zurück** (alles ersetzen): Docs stoppen, Daten-Volume leeren, dann `docker compose run --rm docs python -m app.backup restore /backups/<satz>`. Mit SQLite wird die Datenbankkopie genommen, mit PostgreSQL wird aus `docs.json` neu aufgebaut. Bei einem differenziellen Satz den differenziellen nennen; die Vollsicherung muss daneben liegen.
- **Woanders hin:** `docs.json` und `SPEC.md` beschreiben alles, was ein anderes Programm (oder eine KI) zum Übernehmen braucht.

## Was ein Satz noch enthält

Neben den Dokumenten enthält ein Satz, was Docs gelernt hat ([Einstellungen › Gelerntes](/settings/learned): Vorschlagswörter je Bereich, Empfänger des gemeinsamen Eingangs, Kostenarten der Objekte), und die Mail-Listen – nach einer Wiederherstellung arbeiten Vorschläge und gemeinsamer Eingang wie vorher. Anmeldungen, Agent- und Geräteschlüssel, Einwurf-Links, Kalender-Feeds und geheime Mail-Adressen werden nie gültig wiederhergestellt: alle melden sich neu an und erzeugen neue Links. Der Satz ist auch ohne Datenbankkopie vollständig (PostgreSQL): jede Tabelle liegt in `data/`, Personen melden sich mit ihrem Passwort an. Gespeicherte Passwörter von Postfächern, Quellen und KI bleiben mit dem Schlüssel der Installation verschlüsselt, der nicht im Satz ist – getrennt aufbewahren; ohne ihn müssen sie neu eingegeben werden. Mit Passwort geöffnete Dokumente kommen mit ihrer geöffneten Kopie zurück (kein Passwort nötig); gemerkte PDF-Passwörter sind nur verschlüsselt im Satz und funktionieren nach einer Wiederherstellung auf einem anderen Rechner nur mit demselben Installationsschlüssel. Webseiten und Office-Dateien kommen mit dem PDF zurück, das die Umwandlung aus ihnen gemacht hat – nach einer Wiederherstellung ist keine Umwandlung nötig.

## Verträge und Konten entfernt

Verträge und Konten sind aus Docs herausgenommen (sie gehören ins ERP). Beim ersten Start nach diesem Update hat Docs alle Verträge, Werte, Konten, Buchungen, Zahlungszuordnungen und Überweisungsdateien in `removed-contracts-accounts-<datum>.json` im Datenordner geschrieben und aus der Datenbank entfernt; Kontoauszugsdateien sind Dokumente geblieben. Jeder seitdem erstellte Sicherungssatz enthält diese Datei unter `removed/`, damit MiniERP oder ein anderes Programm die Daten übernehmen kann. Eine Wiederherstellung legt die Datei wieder in den Datenordner, damit spätere Sätze sie weiter enthalten; ein Satz von vor dem Update spielt seine Verträge und Konten nicht ein, sondern schreibt ihre Zeilen in eine solche Datei und meldet das.

## Updates

Bevor ein Update die Datenbank ändert, legt Docs selbst einen Sicherungssatz an (`…_before-update-<von>-to-<bis>`); eine neue, leere Installation braucht keinen. Scheitert diese Sicherung – volle Platte, ein Ordner, in den Docs nicht schreiben darf –, startet Docs nicht und sagt im Protokoll, warum; eine Administratorin oder ein Administrator schafft Platz oder repariert den Ordner (oder startet, nur mit einer eigenen Sicherung, einmal mit `DOCS_SKIP_PRE_MIGRATION_BACKUP=1`). Diese Seite zeigt das letzte Update und seinen Satz. Alte Namen von Einstellungen in `.env` gelten mit einer Warnung im Protokoll weiter. Nach einem Update sieht jede Person einmal **Neu in Docs**.
