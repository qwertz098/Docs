# Bezahlen und Bankdateien

Verträge und Geld sind Sache des ERP: Docs ist die Ablage für die Papiere. Ein Dokument gehört über ein **Schlagwort** zu einem Vertrag (zum Beispiel „Riester“ oder „Kfz-Versicherung“); eigene Verträge, Konten oder Buchungen führt Docs nicht. Was am Dokument hängt, bleibt in Docs.

## Eine Rechnung bezahlen

- **Im Dokument erkannt:** Fälligkeit, Betrag, IBAN und Empfänger werden gelesen und auf dem Stapel als Vorschläge angeboten; Fristen können zu [Erinnerungen](/help/reminders) werden.
- **QR-Code für die Banking-App** neben jeder offenen Rechnung: der **GiroCode** für Zahlungen in Euro, die **Schweizer QR-Rechnung** für CHF oder EUR an eine IBAN aus der Schweiz oder Liechtenstein (Empfängeradresse und QR- oder RF-Referenz trägst du einmal an der Rechnung ein). Empfänger, IBAN, Betrag und Verwendungszweck lassen sich im Kasten ändern; der Code folgt sofort. **QR-Code lesen** übernimmt eine auf der gescannten Rechnung gedruckte QR-Rechnung oder einen GiroCode in den Kasten.
- **IBAN-Prüfung** für alle IBAN-Länder, offline: Länge, Aufbau und Prüfziffern; für 13 Länder (z. B. Frankreich, Italien, Spanien, Belgien, Polen) auch die Prüfziffer der Kontonummer. Bankname und BIC kommen aus dem eingebauten Bankverzeichnis (Deutschland, Österreich, Schweiz, Frankreich, Italien, Spanien, Niederlande, Belgien, Vereinigtes Königreich und weitere). Für deutsche IBANs kann ein Administrator unter [Einstellungen › Bankleitzahlen](/settings/bank-codes) die Bankleitzahlendatei der Bundesbank (TXT von bundesbank.de) hochladen; sie hat Vorrang und ergänzt den Ort.
- **Empfängerprüfung light:** Docs vergleicht mit den Empfängern deiner eigenen Rechnungen und warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat oder eine bekannte IBAN einen anderen Namen. Die echte Empfängerprüfung macht deine Bank.

Docs zahlt nichts und bucht nichts: Du bezahlst in deiner Banking-App, und das Schlagwort „bezahlt“ (oder der Workflow-Knopf „Bezahlt“) markiert die Rechnung.

## Bankdateien sind Dokumente

Kontoauszüge und Zahlungsdateien von und für die Bank bleiben als Dokumente in Docs:

- **Kontoauszug:** camt.053 und camt.052 (XML), MT940 (`.sta`) und CSV aus dem Online-Banking (die üblichen Formate deutscher, österreichischer, Schweizer, französischer, niederländischer, italienischer und spanischer Banken).
- **Zahlungsdatei:** pain.001 (SEPA-Überweisungen), zum Beispiel aus dem ERP.

Docs erkennt sie beim Ablegen und setzt die Dokumentart mit **Konto (IBAN)**, **Zeitraum** oder **Ausführungsdatum**, **Summe** (je Währung eine, nie zusammengezählt) und **Anzahl der Einträge** – such- und verschlagwortbar wie jedes andere Dokument. Geöffnet zeigen sie sich als **Tabelle** (Datum, Betrag, Gegenseite, Verwendungszweck) statt als XML oder CSV; die Originaldatei bleibt einen Klick entfernt. Eine CSV-Datei in einem Format, das Docs nicht kennt, bleibt ein gewöhnliches CSV-Dokument. Docs bucht nichts und gleicht nichts ab.

## Währungen

Jede Rechnung behält ihre **Währung** (EUR, CHF, GBP, …); Beträge erscheinen damit im Format deiner Sprache. Der GiroCode gilt nur für Euro, die Schweizer QR-Rechnung für CHF und EUR.

## Land und Steuerjahr

Unter [Einstellungen](/settings) › Land stellst du ein, wo du deine Steuern erklärst (ohne Einstellung nimmt Docs es aus deiner Sprache). Die Ansichten „Steuer letztes Jahr“ und „Steuer dieses Jahr“ folgen seinem **Steuerjahr**: Vereinigtes Königreich ab 6. April, Australien ab 1. Juli, Neuseeland, Indien und Hongkong ab 1. April, Südafrika ab 1. März, überall sonst das Kalenderjahr. Eine IBAN aus einem anderen Land bekommt den Hinweis „Konto im Ausland“.
