# Verträge & Konten

Unter [Verträge & Konten](/accounts) sammelt Docs, was zu einem Vertrag gehört: **Konto, Kredit, Rente, Versicherung, Sparen**.

- **Dokumente:** alles, worin die Vertragsnummer oder IBAN steht, gehört automatisch dazu; anderes lässt sich von Hand verknüpfen.
- **Verlauf:** Werte aus den Dokumenten – Kontostand je Auszug, voraussichtliche Rente je Standmitteilung, Restschuld je Jahresauszug, Rückkaufswert. Gerechnet wird nichts; Werte aus dem Text sind **Vorschläge** (hohler Punkt im Diagramm), Salden aus Auszugsdateien sind sofort bestätigt.
- **Fristen:** Kündbar-bis und Vertragsende kommen in den Telefon-Kalender und als Erinnerung.

## Konten
Konten sind Verträge der Art „Konto“. Ihr Stand ist der **letzte bekannte Kontostand** laut Auszug. Buchungen aus **Kontoauszugsdateien** (CAMT.053/052, MT940, CSV aus dem Online-Banking). Docs verbindet sich nie mit einer Bank.

- Nach dem Import schlägt Docs vor, welche Buchung zu welcher offenen Rechnung gehört (Betrag, Rechnungsnummer, IBAN, Name, Datum). **Nur Vorschläge:** du bestätigst, dann ist die Rechnung bezahlt.
- „Ohne Beleg“ zeigt Buchungen, zu denen eine Quittung fehlt; verknüpfen oder als „braucht keinen Beleg“ markieren.
- **Überweisen:** offene Rechnungen anhaken, prüfen, Datei **pain.001** erzeugen und im Online-Banking hochladen.
- **GiroCode:** neben jeder offenen Rechnung ein QR-Code für die Banking-App.
- **IBAN-Prüfung:** Prüfziffer, Länge, Bank (bei deutschen IBANs aus der Bankleitzahlendatei der Bundesbank – die TXT-Datei von bundesbank.de, die ein Administrator unter [Einstellungen › Bankleitzahlen](/settings/bank-codes) hochlädt; ohne sie werden IBANs trotzdem geprüft, nur Bankname und BIC fehlen) und deine Historie – Docs warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat. Die echte Empfängerüberprüfung macht deine Bank.
