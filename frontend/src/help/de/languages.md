# Sprachen

Docs spricht Englisch, Deutsch, Französisch, Spanisch, Italienisch, Chinesisch und Japanisch. Die Sprache stellst du unter [Einstellungen › Allgemein](/settings) um; ohne Wahl folgt Docs dem Browser.

**Farbschema** (Einstellungen › Allgemein, je Browser): *Automatisch* (Werkbank-Look, hell oder dunkel wie das System) oder Werkbank, Solarized und SolidCraft, jeweils hell oder dunkel – dieselben Schemata wie in den anderen Programmen der Werkbank-Suite. **Darstellung** *Kontrast* macht Schrift und Linien dunkler, für Sonnenlicht und schwache Bildschirme. **Icons**: *Automatisch* (beim Werkbank-Schema *Fein*, sonst *Farbig*) oder einer der fünf Stile der Suite: Fein, Akzent, Grau, Farbig, Gefüllt.

**Farbe** (je Browser): *Dezent* (ab Werk) oder *Farbig* – Dokumentarten, Schlagworte, Menü-Icons, Kacheln und Überschriften in den Farben des gewählten Schemas, der Text bleibt in der Schriftfarbe (mehr unter [Statistik › Mehr Farbe](/help/stats)).

## Sprachen der Texterkennung

Tesseract, die eingebaute Texterkennung, liest **Deutsch und Englisch**. Weitere Sprachen sind optional: ein Administrator installiert sie unter [Administration › Sprachen der Texterkennung](/admin/ocr-languages) – Französisch, Spanisch, Italienisch, Chinesisch, Japanisch und rund 25 weitere, je 1–8 MB, geladen aus dem offiziellen `tesseract-ocr/tessdata_fast` (Version 4.1.0, Prüfsumme geprüft) – oder nennt sie in der `.env` als `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; dann werden sie beim Start geladen. Deutsch und Englisch bleiben immer.

Jedes Dokument wird in **seiner** Sprache gelesen: der Sprache seiner Textebene, wenn es eine hat, sonst der Sprache der Person, die es bringt (bei Mail und Ordnern: das Land der Installation), dazu Englisch – nur installierte Sprachen. Stellt sich die erste Seite als eine andere installierte Sprache heraus, liest Docs sie damit noch einmal. Chinesische und japanische Scans werden am besten erkannt, wenn die Person, die sie bringt, Docs auf Chinesisch oder Japanisch nutzt. Der Status (ⓘ in der Seitenleiste) zeigt die installierten Sprachen. `DOCS_OCR_LANGUAGES=deu+fra` legt stattdessen eine feste Liste für jede Seite fest.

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
