# Scannen mit Telefon und PC

Unter [Scannen](/scan) fotografierst du Papier; Docs erkennt die Ecken, entzerrt und schneidet zu. Den Rahmen kannst du mit der Lupe nachziehen, dazu Filter (Farbe, Grau, Schwarzweiß). Mehrere Seiten werden ein PDF.

- **Foto aufnehmen** öffnet die Kamera des Telefons (in eingebetteten Ansichten manchmal die Galerie).
- **Live-Kamera** zeigt das Kamerabild direkt in der Seite und bleibt für mehrere Seiten offen.
- **Am PC:** Fotos ins Feld ziehen oder die Webcam nutzen.
- Ohne Verbindung warten Scans auf dem Gerät und werden später hochgeladen. Lehnt Docs einen ab (zu groß, Link nicht mehr gültig …), bleibt er mit Grund unter **Wartende Scans** auf dieser Seite: erneut senden, als PDF sichern oder löschen.
- Die Originalfotos werden neben dem PDF aufbewahrt; Metadaten (EXIF) nur, wenn eingestellt.

## Zentraler Scanner: gemeinsamer Eingang

Ein Administrator markiert unter [Einstellungen › Quellen](/settings/sources) einen Quellordner als **gemeinsamen Eingang** (z. B. den Ordner, in den der Büroscanner schreibt). Docs liest den **Empfänger** aus der Anschrift jedes Briefs und vergleicht ihn mit den bekannten Personen und Entitäten und mit den Schreibweisen, die es schon gelernt hat.

- **Sicher** (ein Name passt eindeutig, kein anderer): das Dokument geht direkt in den Bereich dieser Person oder Entität; niemand sonst sieht es.
- **Unsicher:** es wartet im **[gemeinsamen Eingang](/shared-inbox)**. Ein Klick auf *An …* ordnet es zu (mit Rückgängig); Docs lernt, wie dieser Empfänger geschrieben wird (z. B. „Familie S.“), und schickt solche Briefe beim nächsten Mal selbst dorthin.
- **Falscher Empfänger:** am Dokument schickt *Falscher Empfänger* es zurück in den gemeinsamen Eingang; solche Briefe warten danach immer dort.
- Wer den gemeinsamen Eingang sieht, ist einstellbar: **nur Administratoren** (Voreinstellung) oder **alle Mitglieder**. Sonst sieht niemand seine Dokumente.

## Persönlicher Einwurf-Ordner

Mit **Persönliche Einwurf-Ordner** (Administratoren, [Einstellungen › Quellen](/settings/sources)) legt Docs `/consume/personal/<login>/` für jede aktive Person an. Was dort landet – z. B. von einem Scanner-Profil „Scan an Anna“ –, kommt in den persönlichen Bereich dieser Person; Unterordner werden Schlagworte (`Steuer/2026/beleg.pdf` bekommt *Steuer* und *2026*). Deinen Ordner zeigt [Einstellungen › Allgemein](/settings). Verknüpfungen im Ordner werden abgelehnt, der Pfad ist nicht wählbar, und der Ordner einer gesperrten Person wird nicht gelesen.
