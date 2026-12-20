# Apps

Andere Apps der Suite legen ihre Dateien in Docs ab – vor allem MiniERP (Rechnungen, Lieferscheine, die Unterlagen von Artikeln und Projekten), aber auch Vereinsheim oder eine Vermieter-App. Die App hält einen Verweis und eine Vorschau, Docs die Datei (Versionen, Sicherheitsprüfung, Text, Aufbewahrung). Jede App wird gleich angebunden und bleibt Besitzerin ihrer Vorgänge.

## Dienst-Token

- Eine App erreicht Docs mit einem eigenen **Dienst-Token**. Es handelt als die App, nicht als Person: Es erreicht nur die Dokumente dieser App und keine von Ihnen, und es kann keine Personen, Einstellungen oder Rechte ändern.
- Administratoren erstellen eines unter [Administration › Apps](/admin/apps): App (zum Beispiel `erp` oder `vereinsheim`) und eine Bezeichnung. Das Token wird **einmal** angezeigt; geben Sie es der App (zum Beispiel in ihre `.env`). Docs behält nur einen Fingerabdruck davon.
- **Widerrufen** beendet es sofort. Ein Token kann auch aus der Umgebung des Servers kommen (`DOCS_APP_TOKENS`); die Seite zeigt, welche Apps eines haben, nie das Token. Die Namen `docs` und `system` sind vergeben.

## Eine App anbinden

- Wer die Dokumente einer App lesen darf, entscheidet die App. Docs fragt sie über ihre **Anbindung**: die Adresse der App und ein Token für die Leserechte-Abfrage, das die App für Docs vergibt. Docs schickt jeder App nur ihr eigenes Token und fragt sie nur nach ihren eigenen Dokumenten.
- Die Anbindung setzen Sie unter [Administration › Apps](/admin/apps): App-Name, Adresse (zum Beispiel `http://minierp:8000`) und das Token. Das Token wird verschlüsselt gespeichert und nie wieder angezeigt. Wer die Adresse ändert, gibt das Token erneut ein.
- Der Server kann sie auch in seiner Umgebung setzen: `DOCS_APP_ERP_URL` und `DOCS_APP_ERP_CAN_READ_TOKEN` für die App `erp`, für jede andere ebenso mit dem App-Namen in Großbuchstaben (`DOCS_APP_VEREINSHEIM_URL` …). So eine Anbindung zeigt die Seite an, geändert wird sie nur auf dem Server. Die älteren Namen `DOCS_ERP_URL` und `DOCS_ERP_TOKEN` gelten für das ERP weiter.
- **Anbindung entfernen** beendet das Fragen sofort: Niemand sieht die Dokumente der App in Docs, bis die Anbindung wieder gesetzt ist.
- Mit einer Anbindung an das ERP ist Docs der Dateidienst des ERP: Mails kommen über das ERP, Docs hat keine eigenen Postfächer. Anbindungen anderer Apps lassen die Mail von Docs unberührt.
- Personen, Gruppen und Anmeldung werden nicht über Docs geteilt: Ein gemeinsamer Anmeldedienst (etwa Authentik) gibt jedem ein Konto für alle Apps, und jede App behält ihre eigenen Rechte.

## Wer die Dokumente einer App sieht

- Die App besitzt ihre Vorgänge, deshalb speichert Docs keine Rechte darauf. Wenn Sie ein Dokument einer App in Docs öffnen, **fragt Docs die App**, ob Sie diesen Vorgang lesen dürfen; ohne Antwort innerhalb von drei Sekunden lautet die Antwort nein. Antwortet die App nicht, fragt Docs sie fünf Sekunden lang nicht erneut – andere Apps werden weiter gefragt. Den Bereich einer App kann niemand mit Personen oder Gruppen teilen – auch Administratoren nicht.
- Ein Dokument einer App ist in Docs **nur lesbar**: Es wird in der App geändert und gelöscht. Workflows, Änderungen an vielen Dokumenten und KI-Agenten lassen es in Ruhe.
- Dokumente der Apps liegen nicht auf Ihrem Stapel und nicht in Ihren Listen; Sie öffnen sie aus der App. Agenten und API-Programme finden sie mit dem Listenfilter `owner_app` (zum Beispiel `owner_app=erp`) – mit Ihren Rechten und nur die, die die App Sie lesen lässt.
- Ohne Anbindung (Adresse und Token) sieht niemand die Dokumente einer App in Docs – auch Administratoren nicht.
- Ohne Anmeldung (`DOCS_AUTH=none`) fragt Docs keine App: Die Rechte eines Kontos der App dürfen nicht an jeden gehen, der Docs erreicht. Dann liest nur die App selbst ihre Dokumente; [Administration › Apps](/admin/apps) zeigt das an.
- Ein Dokument, das die App gelöscht hat, ist auch in Docs für Sie weg, auch im Papierkorb; zurückholen kann es nur die App.
- Schlagworte, Korrespondenten und Typen, die eine App setzt, sind gemeinsame Stammdaten: Jeder sieht ihre Namen, auch wenn sie nur an Dokumenten der App hängen (die Zahlen zählen nur, was Sie lesen dürfen). Vertrauliche Begriffe gehören in einer App nicht in Schlagworte.

## Erst die Datei, dann der Verweis

- Die App legt zuerst die Datei in Docs ab und dann ihren Vorgang. Hat ihr eigener Schritt geklappt, **bestätigt** sie die Datei in Docs.
- Eine Datei, die die App nicht innerhalb von 24 Stunden bestätigt (`DOCS_APP_BIND_HOURS`, für alle Apps gleich), kommt in den Papierkorb, damit nichts Halbfertiges liegen bleibt. Eine späte Bestätigung holt sie zurück; eine Datei, die die App selbst gelöscht hat, bleibt im Papierkorb.
- Neue Versionen einer Datei kommen zum selben Dokument; ältere Versionen bleiben unverändert.
- Dateien, die die Prüfung zurückhält, kommen in die [Quarantäne](/admin/quarantine). Administratoren sehen die Dateien einer App dort nur als „Datei der App“ (zum Beispiel „Datei des ERP“), ohne Namen und Verweis, und dürfen sie verwerfen, aber nie freigeben: Das entscheidet die App mit ihrem Token, mit einer Begründung, die im Verlauf bleibt.
- Findet die Integritätsprüfung die Datei eines Dokuments einer App nicht oder verändert, nennt ihr Bericht nur das Dokument der App (zum Beispiel „ERP-Dokument“) mit der Id und der Art des Vorgangs (zum Beispiel `purchase_doc`), nie den Titel. Dasselbe gilt, wenn eine Sicherung geprüft wird.
