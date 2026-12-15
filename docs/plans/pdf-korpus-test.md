# Plan: Docs gegen PDF-Testsammlungen prüfen

Stand: 2026-12-15 · Status: **erster Lauf gemacht, Befunde behoben** · Kristian: „Lege als Plan so ab“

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

## Ergebnis 2026-12-15

Lauf mit `scripts/pdf_corpus.py` (Docs ohne Sandbox, Leser in Kindprozessen mit den Standardgrenzen, Tesseract, ohne
Netz, 4 Worker). **4.152 Dateien:** pentest-pdf-collection 7, CVE-2024-4367 (PoC) 2, Cabinet of Horrors 24,
PDF-2.0-Beispiele 7, BFO PDF/A 35, „Worst PDFs“ (NICAR 2025) 8, pdf.js-Regressionsdateien 1.130, veraPDF 2.906,
sample-files.com 33 (von Kristian geladen; die Seite lässt automatische Abrufe nicht zu).
pdf-association/pdf-corpora ist ein Verzeichnis von Korpora; genommen sind die dort genannten Git-Sammlungen
handhabbarer Größe. Die großen Web-Korpora (SafeDocs, GovDocs, Common Crawl) sind nicht dabei.

| Frage | Ergebnis |
|---|---|
| Absturz, Hänger, Grenze überschritten? | Kein Absturz des Docs-Prozesses. Zwei Dateien von 688 bzw. 710 Byte (Kachelmuster mit winzigen Schritten) hielten PDFium in **jedem** Seitenschritt bis zur CPU-Grenze beschäftigt: rund 6 Minuten pro Aufnahme, 2 Minuten pro Seitenansicht. **Behoben:** nach einer Grenze werden die Seiten derselben Datei nicht erneut gerendert. Ein JPEG-2000-Absturz in PDFium (`jpx_numcomps.pdf`) blieb im Kindprozess. |
| Anfrage nach außen? | Keine (Audit-Hook in jedem Python-Prozess, eigener Netz-Namensraum). |
| Etwas ausgeführt, das nicht darf? | Nein; gestartet wurde nur Tesseract. |
| Gefährliches in der Quarantäne? | JavaScript, Launch, XFA, SubmitForm, ImportData, RichMedia: ja (144 Dateien). **Lücke behoben:** eingebettete Dateien ohne den optionalen Eintrag `/Type /EmbeddedFile` (Portfolio mit PDFs voller JavaScript, PDF/A-3-Anhänge, Dateianhang-Anmerkungen, Videos – 48 Dateien) galten als sauber. 3D-Modelle mit Skript (`/OnInstantiate`) jetzt ebenfalls; 3D ohne Skript nicht (PDF/A-4e erlaubt 3D). |
| Original bitgleich? | Ja, alle (Download und Datei auf der Platte). |
| Text gelesen, wo lesbar? | Drei Dateien ohne Text trotz Textebene: pypdf gibt auf, PDFium repariert sie. **Behoben:** Text dann über PDFium. Dazu: **ausgefüllte Formularfelder** standen nicht im Text – werden jetzt mitgelesen. |

Zeiten der Aufnahme: Median 0,8 s, 95 % 1,4 s; die langsamsten sind große Scans mit Texterkennung (bis 83 s,
16 MB). Die Sicherheitsprüfung (ohne Sandbox im Docs-Prozess) braucht höchstens 6 s und 334 MB.

**Offen / nicht geprüft:** Virenscan (ClamAV braucht Signaturen aus dem Netz), der Betrieb mit Sandbox-Container
(gleicher Code wie die Kindprozesse, aber nicht eigens gelaufen), die großen Web-Korpora. Nicht Teil von Docs, aber
gesehen: Docs liefert nur saubere PDFs zur Anzeige im Browser aus; Dateien in der Quarantäne werden nicht angezeigt.

Wiederholen:

```sh
backend/.venv/bin/python scripts/pdf_corpus.py fetch
backend/.venv/bin/python scripts/pdf_corpus.py run --extra ~/Downloads/sample-files.com
```
