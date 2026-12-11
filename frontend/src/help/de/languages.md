# Sprachen

Docs spricht Englisch, Deutsch, Französisch, Spanisch, Italienisch, Chinesisch und Japanisch. Die Sprache stellst du unter [Einstellungen › Allgemein](/settings) um; ohne Wahl folgt Docs dem Browser.

## Eine Sprache hinzufügen

Jede Sprache ist eine Datei mit allen Texten und ein Ordner mit der Hilfe:

- `frontend/src/locales/<code>.json` – `en.json` kopieren, die Werte übersetzen, die Schlüssel lassen. Fehlende Texte erscheinen auf Englisch.
- `frontend/src/help/<code>/<thema>.md` – eine Datei je Hilfethema, die erste Zeile `# Titel` ist der Titel. Fehlende Themen erscheinen auf Englisch.
- `npm run check-i18n` prüft Schlüssel, Platzhalter und Pluralformen; mit `--strict` sind auch fehlende Texte ein Fehler.

Die neue Sprache erscheint von selbst im Menü und wird erst geladen, wenn jemand sie wählt.

## Platzhalter und Mehrzahl

- `{0}`, `{1}` setzt das Programm ein; sie müssen bleiben.
- Die Mehrzahl folgt den Regeln der Sprache: `{0, plural, one {# Seite} other {# Seiten}}`. Sprachen mit mehr Formen ergänzen `few`, `many` …; Sprachen ohne Mehrzahl (Chinesisch, Japanisch) brauchen nur `other`. `#` ist die Zahl.
- Datum, Beträge und Größen formatiert der Browser passend zur Sprache – da ist nichts zu übersetzen.
