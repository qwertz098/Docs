# Apps und das ERP

Andere Apps der Suite legen ihre Dateien in Docs ab – vor allem das ERP: Rechnungen, Lieferscheine, die Unterlagen von Artikeln und Projekten. Das ERP hält einen Verweis und eine Vorschau, Docs die Datei (Versionen, Sicherheitsprüfung, Text, Aufbewahrung).

## Dienst-Token

- Eine App erreicht Docs mit einem eigenen **Dienst-Token**. Es handelt als die App, nicht als Person: Es erreicht nur die Dokumente dieser App und keine von Ihnen, und es kann keine Personen, Einstellungen oder Rechte ändern.
- Administratoren erstellen eines unter [Einstellungen › Apps](/settings/apps): App (zum Beispiel `erp`) und eine Bezeichnung. Das Token wird **einmal** angezeigt; geben Sie es der App (zum Beispiel in die `.env` des ERP). Docs behält nur einen Fingerabdruck davon.
- **Widerrufen** beendet es sofort. Ein Token kann auch aus der Umgebung des Servers kommen (`DOCS_APP_TOKENS`); die Seite zeigt, welche Apps eines haben, nie das Token. Die Namen `docs` und `system` sind vergeben.

## Wer die Dokumente des ERP sieht

- Das ERP besitzt seine Vorgänge, deshalb speichert Docs keine Rechte darauf. Wenn Sie ein ERP-Dokument in Docs öffnen, **fragt Docs das ERP**, ob Sie diesen Vorgang lesen dürfen; ohne Antwort innerhalb von drei Sekunden lautet die Antwort nein. Antwortet das ERP nicht, fragt Docs es fünf Sekunden lang nicht erneut. Den Bereich des ERP kann niemand mit Personen oder Gruppen teilen – auch Administratoren nicht.
- Ein ERP-Dokument ist in Docs **nur lesbar**: Es wird im ERP geändert und gelöscht. Workflows, Änderungen an vielen Dokumenten und KI-Agenten lassen es in Ruhe.
- ERP-Dokumente liegen nicht auf Ihrem Stapel und nicht in Ihren Listen; Sie öffnen sie aus dem ERP. Agenten und API-Programme finden sie mit dem Listenfilter `owner_app=erp` – mit Ihren Rechten und nur die, die das ERP Sie lesen lässt.
- Ohne die Adresse des ERP (`DOCS_ERP_URL`) und seinen Schlüssel (`DOCS_ERP_TOKEN`) sieht sie niemand in Docs – auch Administratoren nicht.
- Ohne Anmeldung (`DOCS_AUTH=none`) fragt Docs das ERP nie: Die Rechte eines ERP-Kontos dürfen nicht an jeden gehen, der Docs erreicht. Dann liest nur das ERP selbst seine Dokumente; [Einstellungen › Apps](/settings/apps) zeigt das an.
- Ein Dokument, das das ERP gelöscht hat, ist auch in Docs für Sie weg, auch im Papierkorb; zurückholen kann es nur das ERP.
- Schlagworte, Korrespondenten und Typen, die das ERP setzt, sind gemeinsame Stammdaten: Jeder sieht ihre Namen, auch wenn sie nur an ERP-Dokumenten hängen (die Zahlen zählen nur, was Sie lesen dürfen). Vertrauliche Begriffe gehören im ERP nicht in Schlagworte.

## Erst die Datei, dann der Verweis

- Das ERP legt zuerst die Datei in Docs ab und dann seinen Vorgang. Hat sein eigener Schritt geklappt, **bestätigt** es die Datei in Docs.
- Eine Datei, die das ERP nicht innerhalb von 24 Stunden bestätigt (`DOCS_ERP_BIND_HOURS`), kommt in den Papierkorb, damit nichts Halbfertiges liegen bleibt. Eine späte Bestätigung holt sie zurück; eine Datei, die das ERP selbst gelöscht hat, bleibt im Papierkorb.
- Neue Versionen einer Datei kommen zum selben Dokument; ältere Versionen bleiben unverändert.
- Dateien, die die Prüfung zurückhält, kommen in die [Quarantäne](/settings/quarantine). Administratoren sehen die Dateien des ERP dort nur als „Datei des ERP“, ohne Namen und Verweis, und dürfen sie verwerfen, aber nie freigeben: Das entscheidet das ERP mit seinem Token, mit einer Begründung, die im Verlauf bleibt.
- Findet die Integritätsprüfung die Datei eines ERP-Dokuments nicht oder verändert, nennt ihr Bericht nur „ERP-Dokument“ mit der Id und der Art des Vorgangs (zum Beispiel `purchase_doc`), nie den Titel. Dasselbe gilt, wenn eine Sicherung geprüft wird.
