# Verträge & Konten

Unter [Verträge & Konten](/accounts) sammelt Docs, was zu einem Vertrag gehört: **Konto, Kredit, Rente, Versicherung, Sparen**.

- **Dokumente:** alles, worin die Vertragsnummer oder IBAN steht, gehört automatisch dazu; anderes lässt sich von Hand verknüpfen.
- **Verlauf:** Werte aus den Dokumenten – Kontostand je Auszug, voraussichtliche Rente je Standmitteilung, Restschuld je Jahresauszug, Rückkaufswert. Gerechnet wird nichts; Werte aus dem Text sind **Vorschläge** (hohler Punkt im Diagramm), Salden aus Auszugsdateien sind sofort bestätigt.
- **Fristen:** Kündbar-bis und Vertragsende kommen in den Telefon-Kalender und als Erinnerung.

## Konten
Konten sind Verträge der Art „Konto“. Ihr Stand ist der **letzte bekannte Kontostand** laut Auszug. Buchungen aus **Kontoauszugsdateien** (CAMT.053/052, MT940, CSV aus dem Online-Banking). Docs verbindet sich nie mit einer Bank.

- Nach dem Import schlägt Docs vor, welche Buchung zu welcher offenen Rechnung gehört (Betrag und Währung, Rechnungsnummer, Zahlungsreferenz, IBAN, Name, Datum). **Nur Vorschläge:** du bestätigst, dann ist die Rechnung bezahlt.
- „Ohne Beleg“ zeigt Buchungen, zu denen eine Quittung fehlt; verknüpfen oder als „braucht keinen Beleg“ markieren.
- **Überweisen:** offene Rechnungen anhaken, prüfen, Datei **pain.001** erzeugen und im Online-Banking hochladen. SEPA-Dateien gibt es **nur in Euro**.
- **Geprüft, bevor Sie sie bekommen:** jede pain.001-Datei (Version 09 oder 03, Einzel- oder Sammelbuchung, Echtzeit) wird gegen die Regeln des ISO-20022-Schemas und die SEPA-Regeln des EPC und der Deutschen Kreditwirtschaft geprüft – Reihenfolge der Elemente, IBAN- und BIC-Format, Beträge, Textlängen, SEPA-Zeichensatz, Euro, Summen. Eine Datei, die durchfällt, wird nicht angeboten. Die offiziellen XSD-Dateien dürfen nicht mit Docs weitergegeben werden; ein Administrator kann sie in den Ordner `DOCS_PAIN_XSD_DIR` legen (Standard `xsd` im Datenordner), dann prüft Docs auch dagegen. Ein Test mit einer echten Bank steht noch aus – prüfen Sie die erste Datei im Online-Banking, bevor Sie sie absenden.
- **Offizielle Schemas** (selbst herunterladen, dann nach `DOCS_PAIN_XSD_DIR`): der [ISO-20022-Nachrichtenkatalog](https://www.iso20022.org/iso-20022-message-definitions) für pain.001.001.09, das [ISO-20022-Nachrichtenarchiv](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive) für pain.001.001.03, die [Richtlinien für SEPA-Überweisungen](https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook) (EPC132-08) und für [SEPA-Echtzeitüberweisungen](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp) (EPC122-16) des EPC und die [Anlage 3 des DFÜ-Abkommens](https://www.ebics.de/de/datenformate) der Deutschen Kreditwirtschaft. [Einstellungen › Bankleitzahlen](/settings/bank-codes) zeigt dieselben Links und welche Schemadateien Docs gefunden hat.
- **QR-Code** neben jeder offenen Rechnung für die Banking-App: der **GiroCode** für Zahlungen in Euro, die **Schweizer QR-Rechnung** für CHF oder EUR an eine IBAN aus der Schweiz oder Liechtenstein (Adresse des Empfängers und QR- oder RF-Referenz einmal an der Rechnung eintragen). **QR-Code lesen** übernimmt eine QR-Rechnung oder einen GiroCode, der auf der gescannten Rechnung steht, in die Zahlungsbox.
- **IBAN-Prüfung** für alle IBAN-Länder, offline: Länge, Aufbau und Prüfziffern; für 13 Länder (z. B. Frankreich, Italien, Spanien, Belgien, Polen) auch die Prüfziffer der Kontonummer. Bankname und BIC kommen aus dem eingebauten Bankverzeichnis (Deutschland, Österreich, Schweiz, Frankreich, Italien, Spanien, Niederlande, Belgien, Großbritannien und weitere). Für deutsche IBANs kann ein Administrator unter [Einstellungen › Bankleitzahlen](/settings/bank-codes) die Bankleitzahlendatei der Bundesbank hochladen (TXT von bundesbank.de); sie hat Vorrang und ergänzt den Ort. Docs prüft außerdem deine Historie und warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat. Die echte Empfängerüberprüfung macht deine Bank.

## Währungen
Jedes Konto und jeder Vertrag hat eine **Währung** (EUR, CHF, GBP, …). Beträge erscheinen mit ihrer Währung im Format deiner Sprache. Buchungen behalten die Währung des Auszugs.

## CSV von jeder Bank
Jede Bank schreibt ihr CSV anders. Docs erkennt übliche Formate aus Deutschland, Österreich, der Schweiz, Frankreich, den Niederlanden, Italien und Spanien. Bei einem unbekannten Format zeigt es die ersten Zeilen und fragt einmal, welche Spalte Datum, Betrag (oder Soll und Haben), Name, IBAN, Verwendungszweck und Referenz ist, wie Datum und Betrag geschrieben sind, das Trennzeichen und die Kopfzeile. Docs **merkt sich die Spalten je Konto**; „CSV-Spalten vergessen“, wenn die Bank ihren Export ändert.

## Land und Steuerjahr
Unter [Einstellungen](/settings) › Land legst du fest, wo du deine Steuern erklärst (ohne Einstellung nimmt Docs es aus deiner Sprache). Die Ansichten „Steuer letztes Jahr“ und „Steuer dieses Jahr“ folgen seinem **Steuerjahr**: Großbritannien ab 6. April, Australien ab 1. Juli, Neuseeland, Indien und Hongkong ab 1. April, Südafrika ab 1. März, überall sonst das Kalenderjahr.

## Dezimalzeichen und Datumsformat

Docs liest Dezimalzeichen und Datumsformat aus den Daten, auch bei einem unbekannten Format, und trägt sie ein. Ein Betrag muss zum Dezimalzeichen passen: das andere Zeichen darf nur Tausender in Dreiergruppen trennen (`1.044,70` mit Dezimalkomma, `1,044.70` mit Dezimalpunkt); alles andere wird abgelehnt, damit eine falsche Einstellung nie einen falschen Betrag speichert. Werte, die sich zweifach lesen lassen (`1.044` allein), und Daten, die zu zwei Formaten passen (`01/02/2026`), sind in der Vorschau markiert; der Import wartet, bis du Dezimalzeichen oder Datumsformat bestätigst. Eine Länder-Vorlage entscheidet sie.
