# Plan: Docs gegen PDF-Testsammlungen prüfen

Stand: 2026-12-14 · Status: **geplant, nicht begonnen** · Kristian: „Lege als Plan so ab“

## Sammlungen

| Sammlung | Inhalt |
|---|---|
| [klausnitzer/pentest-pdf-collection](https://github.com/klausnitzer/pentest-pdf-collection) | PDFs mit Angriffen: JavaScript, eingebettete Dateien, Formular-Aktionen, Abrufe nach außen, Leser-Abstürze |
| [sample-files.com › PDF](https://sample-files.com/documents/pdf/) | gewöhnliche Beispiel-PDFs in vielen Größen und Varianten |
| [pdf-association/pdf-corpora](https://github.com/pdf-association/pdf-corpora) | offizielle Testkorpora der PDF Association: kaputte, exotische und normgerechte Dateien |

## Ablauf

1. **Laden:** alle Dateien in einen abgeschotteten Ordner außerhalb des Repos (Scratchpad bzw. Cache). Nichts davon kommt ins Repo: Lizenzen gemischt oder unklar, wir geben nichts weiter.
2. **Durchschicken:** jede Datei durch die echte Aufnahme von Docs – Prüfung, Sandbox, Texterkennung, Vorschau, Seiten, E-Rechnung, Kassenbon-QR.
3. **Auswerten:**
   - Absturz, Hänger, Speicher- oder Zeitgrenze überschritten?
   - Anfrage nach außen?
   - Wird etwas ausgeführt, das nicht ausgeführt werden darf?
   - Gefährliches in der Quarantäne?
   - Original bitgleich erhalten?
   - Text gelesen, wo er lesbar ist?
4. **Bericht und Behebung:** jeder Befund wird behoben, jeweils mit Test; danach pushen.
5. **Wiederholbar:** Skript `scripts/pdf_corpus.py` lädt die Sammlungen in fester Version (Commit bzw. Prüfsumme) und wiederholt den Lauf jederzeit. Es läuft nicht in der normalen Testsuite (Dateien groß, nicht im Repo).
