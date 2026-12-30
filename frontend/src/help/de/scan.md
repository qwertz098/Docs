# Scannen mit Telefon und PC

Unter [Scannen](/scan) fotografierst du Papier; Docs erkennt die Ecken, entzerrt und schneidet zu. Den Rahmen kannst du mit der Lupe nachziehen, dazu Filter (Farbe, Grau, Schwarzweiß). Mehrere Seiten werden ein PDF. Schatten rechnet Docs heraus, gefaltete und gewellte Blätter zieht es glatt. Ist der Blattrand nicht eindeutig, steht an der Seite **Ecken prüfen**: antippen und die Ecken bei Bedarf verschieben. Dein Foto bleibt immer dabei. Bei mehreren Seiten führt **Entzerren, weiter** gleich zur nächsten unklaren; mit ‹ › blätterst du durch alle. Alle Seiten bekommen denselben Weißton. Ist ein Blatt am Bildrand abgeschnitten, das Foto unscharf oder zu dunkel, bittet Docs um ein neues: **Neu aufnehmen** ersetzt genau diese Seite. Du kannst sie auch so lassen; was fehlt, bleibt weiß. **Serie** ist für viele Blätter: Kamera darüber halten, Docs löst aus, sobald ein Blatt ruhig und klar im Bild liegt, und arbeitet im Hintergrund weiter. Alle Seiten gehören zu einem Dokument, bis du **Nächstes Dokument** tippst; dann wird es abgelegt. Nur eine Seite mit einem Problem meldet sich. Bei geknickten Blättern zeigt der Rahmen den Knick; kleine weiße Punkte am Rand lassen sich genauso verschieben, ein Doppeltipp entfernt einen.

- **Foto aufnehmen** öffnet die Kamera des Telefons (in eingebetteten Ansichten manchmal die Galerie).
- **Live-Kamera** (am PC) zeigt das Kamerabild direkt in der Seite und bleibt für mehrere Seiten offen.
- **Am PC:** Fotos ins Feld ziehen oder die Webcam nutzen.
- Ohne Verbindung warten Scans auf dem Gerät und werden später hochgeladen. Lehnt Docs einen ab (zu groß, Link nicht mehr gültig …), bleibt er mit Grund unter **Wartende Scans** auf dieser Seite: erneut senden, als PDF sichern oder löschen.
- Die Originalfotos werden neben dem PDF aufbewahrt; Metadaten (EXIF) nur, wenn eingestellt.

## QR-Code eines Kassenbons

**QR-Code scannen** unter [Scannen](/scan) liest den QR-Code eines Kassenbons – mit der Kamera, wo der Browser das kann, sonst aus einem Bild, das du wählst.

- **Ein Link zum digitalen Bon:** Docs zeigt die Adresse (Host) und **Bon abrufen**. Erst dieser Klick holt den Bon – eine Anfrage nach außen, nur über https, nie an eine Adresse im eigenen Netz (auch nicht nach einer Weiterleitung), höchstens 20 MB. Ein PDF oder Bild landet wie ein Upload auf deinem Stapel (mit dem Link als Quelle); eine Webseite wird zu einem PDF, wenn der Administrator die PDF-Umwandlung eingerichtet hat (die Seite selbst bleibt als Original), sonst wartet sie wie jede HTML-Datei in der Quarantäne.
- **Der TSE-Code eines deutschen Kassenbons** (KassenSichV, auf Papierbons gedruckt): Docs liest ihn ohne jede Anfrage: Datum und Uhrzeit, Bruttobeträge je Steuersatz, Summe, bar oder unbar und die Nummern der TSE. Ein gescannter oder hochgeladener Bon mit diesem Code bekommt Datum, Summe und die Art *Kassenbon* als gefundene Vorschläge; ein Wert, den du gesetzt hast, bleibt. Die Signatur des Codes wird nicht geprüft.

## Teilen vom Telefon

### Android

Das installierte Docs (und die installierte Einwurf-App) stehen im Teilen-Menü anderer Apps: in der Galerie, im Dateimanager, in der Mail-App, in einem PDF-Betrachter. Das geht in **Chrome**, **Edge** und **Samsung Internet**: die App dort installieren (*App installieren* oder *Zum Startbildschirm hinzufügen*) und einmal mit Verbindung öffnen. **Firefox für Android kann das nicht** – er unterstützt Web-Apps nicht als Teilen-Ziel (Web Share Target); dafür Docs mit einem der anderen Browser installieren, auch wenn du sonst Firefox nutzt.

Docs nimmt jede Dateiart, die es ablegt: PDF, Bilder (auch HEIC), Office- und OpenDocument-Dateien, Text, CSV, Mails (`.eml`, `.msg`), ZIP und CAD-Dateien. Programme und Skripte werden nicht angeboten. Jede Datei wird ein eigenes Dokument und durchläuft dieselben Prüfungen wie beim Hochladen (Virenscan, Sandbox, Quarantäne). Den Text von PDFs, Bildern, Mails und Office-Dateien liest Docs selbst; ein PDF mit Passwort wartet, bis du es einmal öffnest (siehe [Suchen, Filtern, Fragen](/help/documents)).

**Volle App (*Teilen › Docs*):**

- Die geteilten Dateien werden zuerst auf dem Telefon festgehalten, dann öffnet sich Docs mit einem kurzen Dialog: **Titel** (bei einer einzelnen Datei), **Schlagworte**, **Bereich** (Voreinstellung: der Stapel deines persönlichen Bereichs). *Senden* schickt mit diesen Angaben, *So senden* ohne sie. **Schließen des Dialogs (oder *Später*) sendet nichts:** das Geteilte bleibt unter **Wartende Scans** als „Geteilt – noch nicht gesendet“, mit *Senden* und *Löschen*.
- **Ohne Verbindung** (VPN aus, kein Netz): das Geteilte wartet unter **Wartende Scans** auf der Seite [Scannen](/scan) und geht hoch, sobald Docs wieder erreichbar ist. Nichts geht verloren.
- **Abgemeldet oder Anmeldung abgelaufen:** das Geteilte wartet ebenso und geht nach der Anmeldung hoch – nur unter dem Konto der Person, die zuletzt auf diesem Telefon angemeldet war, nie unter einem fremden. War niemand angemeldet, wird die nächste Person, die sich anmeldet, gefragt, ob die geteilten Dateien ihre sind: *Ja, meine*, *Nein, nicht meine* (sie bleiben für die nächste Person) oder *Löschen*.
- **Geteilter Text oder ein Link** ohne Datei (z. B. über *Teilen* im Browser) wird eine **Notiz**: ein kleines Textdokument mit Text und Link, durchsuchbar wie jedes Dokument. Text, der mit Dateien mitkommt (z. B. ein Mail-Betreff), wird nicht abgelegt; gib dem Dokument stattdessen im Dialog einen Titel.

**Einwurf-App (*Teilen › Docs Einwurf*):** der installierte persönliche Einwurf-Link ist ein eigenes Teilen-Ziel – praktisch unterwegs, wenn nur der Einwurf-Port offen ist. Ein kurzer Dialog nennt die Dateien: *Senden* schickt sie in deinen persönlichen Bereich (sobald Verbindung besteht; keine Schlagworte, kein Bereich), *Löschen* entfernt sie vom Telefon; Schließen sendet nichts – sie bleiben unter **Wartende Scans**, noch nicht gesendet, mit *Senden* und *Löschen*. Geteilter Text wird auch hier eine Notiz.

**Sicherheit:** Angenommen wird nur, was über das Teilen-Menü kommt (ein Formular einer fremden Webseite nicht), und der Dialog nennt die App, aus der die Dateien kommen – oder dass eine App oder Seite das nicht sagt; sende nur, was du gerade selbst geteilt hast. Dateien, die Docs nicht annimmt (ein Typ, den es nicht ablegt, oder größer als seine Grenze), sind im Dialog markiert und werden nie gesendet; für sie gibt es nur *Löschen*. Was du nach dem Abmelden teilst, bleibt deins: es wird nie der nächsten Person angeboten, die sich auf diesem Telefon anmeldet.

### iPhone und iPad: dein eigener Kurzbefehl

Apple lässt Web-Apps nicht ins Teilen-Menü (Safari-Web-Apps können kein Teilen-Ziel sein). Stattdessen baut sich jede Person einmal einen **Kurzbefehl** in Apples App *Kurzbefehle* – mit dem eigenen Einwurf-Link darin; deshalb gibt es keinen fertigen Kurzbefehl zum Herunterladen. Der Link ist der Schlüssel zu deinem Stapel: Kurzbefehl und Link nie weitergeben.

Die Namen der Aktionen stehen auf Deutsch, wo sie bekannt sind, sonst englisch in Anführungszeichen; man findet sie auch in der Aktionssuche von *Kurzbefehle*.

**Was der Kurzbefehl sendet:** `POST` an deinen Einwurf-Link `https://<Einwurf-Adresse>/i/<dein Code>` (genau der Link, ohne Zusatz), Anfragetext *Formular* (multipart), Feld `files` vom Typ *Datei*. Docs antwortet mit `{"accepted": 1, "errors": []}`; eine nicht angenommene Datei steht unter `errors` mit `status` und `message` (`202` = in der Quarantäne festgehalten, `409` = schon abgelegt, `422` = abgelehnt, z. B. ein Programm). Je Anfrage höchstens 20 Dateien und 100 MB je Datei (vom Administrator einstellbar: `DOCS_INTAKE_MAX_FILES`, `DOCS_MAX_UPLOAD_MB`), etwa 30 Anfragen pro Minute (`DOCS_INTAKE_PER_MINUTE`).

1. In Docs [Einstellungen › Quellen](/settings/sources) öffnen und deinen **Einwurf-Link** kopieren (Feld *Einwurf-Link*). Gibt es keinen Link, hat der Administrator den Einwurf-Port nicht öffentlich gemacht (`DOCS_INTAKE_URL`, siehe [Von außen erreichbar](/help/reach)).
2. Die App *Kurzbefehle* öffnen, Reiter *Kurzbefehle*, **+** tippen (neuer Kurzbefehl) und ihn „An Docs senden“ nennen.
3. Unten das **ⓘ** (Details) tippen und **„Im Share-Sheet anzeigen“** einschalten. Oben beginnt der Kurzbefehl jetzt mit dem Eingabe-Block (englisch "Receive … input from Share Sheet"): die Arten antippen und nur **Bilder**, **PDFs** und **Dateien** eingeschaltet lassen. Für den Fall ohne Eingabe (englisch "If there's no input") **Stoppen** wählen ("Stop and Respond").
4. Die Aktion **„Text“** hinzufügen und deinen Einwurf-Link hineinkopieren, z. B. `https://in.example.com/i/AbCdEf…`.
5. Die Aktion **„Mit jedem wiederholen“** ("Repeat with Each") hinzufügen und als Eingabe **Kurzbefehleingabe** wählen. So geht jede geteilte Datei in einer eigenen Anfrage – eine Datei und viele funktionieren gleich.
6. Innerhalb der Wiederholung **„Inhalte von URL abrufen“** ("Get Contents of URL") hinzufügen: als URL die Variable **Text** (aus Schritt 4) wählen. Den Pfeil tippen (mehr anzeigen): **Methode** *POST*, **Anfragetext** ("Request Body") *Formular* ("Form"), neues Feld hinzufügen › **Datei** ("File"), Schlüssel `files`, Wert die Variable **Wiederholungsobjekt** ("Repeat Item").
7. Wahlweise nach der Wiederholung: **„Mitteilung anzeigen“** ("Show Notification") mit der Variable **Wiederholungsergebnisse** ("Repeat Results") – sie zeigt die Antwort von Docs zu jeder Datei (`"accepted":1` = angekommen).
8. **Ausprobieren:** in der App *Dateien* ein kleines PDF teilen › *An Docs senden*. Die Mitteilung zeigt `"accepted":1`, und das Dokument liegt auf deinem [Stapel](/). Beim ersten Mal fragt iOS, ob der Kurzbefehl deine Einwurf-Adresse erreichen darf: erlauben.

- **Mehrere Dateien auf einmal:** auswählen, einmal teilen; die Wiederholung sendet eine nach der anderen. Mehr als etwa 30 Dateien in einer Minute: einige werden mit „Too many requests“ abgewiesen – diese eine Minute später noch einmal teilen.
- **Ohne Verbindung** schlägt der Kurzbefehl fehl („Inhalte von URL abrufen“ meldet einen Fehler) und **nichts wartet** – anders als die Apps hat ein Kurzbefehl keine Warteschlange. Später noch einmal teilen, oder den Einwurf-Link in Safari öffnen: die Einwurf-App hält Scans und Dateien ohne Netz fest und sendet sie später.
- **Neuer Einwurf-Link** (unter [Einstellungen › Quellen](/settings/sources), z. B. weil der alte bekannt wurde): der alte Link geht sofort nicht mehr; im Kurzbefehl in der Aktion *Text* ersetzen.
- **Fotos:** iOS teilt HEIC-Fotos wie sie sind; Docs legt sie ab. Einen mit der Kamera erfassten Brief teilst du am besten als PDF (in der App *Dateien*: *Dokumente scannen*).

## Zentraler Scanner: gemeinsamer Eingang

Ein Administrator markiert unter [Einstellungen › Quellen](/settings/sources) einen Quellordner als **gemeinsamen Eingang** (z. B. den Ordner, in den der Büroscanner schreibt). Docs liest den **Empfänger** aus der Anschrift jedes Briefs und vergleicht ihn mit den bekannten Personen und Entitäten und mit den Schreibweisen, die es schon gelernt hat.

- **Sicher** (ein Name passt eindeutig, kein anderer): das Dokument geht direkt in den Bereich dieser Person oder Entität; niemand sonst sieht es.
- **Unsicher:** es wartet im **[gemeinsamen Eingang](/shared-inbox)**. Ein Klick auf *An …* ordnet es zu (mit Rückgängig); Docs lernt, wie dieser Empfänger im Anschriftfeld geschrieben wird (z. B. „Familie S.“) – nie die Zeilen des Absenders – und schickt solche Briefe nach zwei gleichen Zuordnungen selbst dorthin.
- **Falscher Empfänger:** am Dokument schickt *Falscher Empfänger* es zurück in den gemeinsamen Eingang; solche Briefe warten danach immer dort.
- Wer den gemeinsamen Eingang sieht, ist einstellbar: **nur Administratoren** (Voreinstellung) oder **alle Mitglieder**. Sonst sieht niemand seine Dokumente.

## Stapelscans: Trennblätter

Das **Trennblatt** unter [Einstellungen › Ablage › Papier](/settings/filing) drucken (sieben Sprachen; beide Seiten tragen den Code) und zwischen die Dokumente in den Einzug des Scanners legen. Mit **An Trennblättern teilen** an einer Quelle ([Einstellungen › Quellen](/settings/sources); aus als Voreinstellung, auch bei bestehenden Quellen) wird jede Folge von Seiten zwischen zwei Blättern ein eigenes Dokument – mit dem gemeinsamen Eingang findet jedes seinen eigenen Empfänger. Die Blätter fallen weg; der Stapelscan bleibt als Quelldokument (abgelegt) und ist mit den neuen Dokumenten verknüpft. Ein ASN-Etikett auf der ersten Seite eines Dokuments wird aus seinem QR-Code gelesen.

- **ASN-Blätter** ([Einstellungen › Ablage › Papier](/settings/filing)) sind Trennblätter, die zusätzlich eine Nummer tragen: Vor ein Dokument gelegt, trennt eine Quelle mit *An Trennblättern teilen* (oder **An Trennblättern** im Seiten-Dialog) es dort ab und gibt ihm diese ASN – ohne Etikett zum Aufkleben. Ohne Teilen bekommt das Dokument die Nummer, und das Blatt bleibt als erste Seite(n) darin. Jedes Blatt hat seine Nummer auf beiden Seiten; ein- oder zweiseitig drucken, die leere Rückseite eines einseitigen Blatts fällt weg.
- **Leere Seiten weglassen** an einer Quelle lässt Seiten ohne Text und mit leerem Bild weg (die Rückseiten eines Duplex-Scans); der Scan selbst bleibt unverändert als Quelldokument. Eine leere Seite mitten in einem Brief lässt sich auch von Hand unter **Seiten** weglassen.

## Persönlicher Einwurf-Ordner

Mit **Persönliche Einwurf-Ordner** (Administratoren, [Einstellungen › Quellen](/settings/sources)) legt Docs `/consume/personal/<login>/` für jede aktive Person an. Was dort landet – z. B. von einem Scanner-Profil „Scan an Anna“ –, kommt in den persönlichen Bereich dieser Person; Unterordner werden Schlagworte (`Steuer/2026/beleg.pdf` bekommt *Steuer* und *2026*). Deinen Ordner zeigt [Einstellungen › Allgemein](/settings). Verknüpfungen im Ordner werden abgelehnt, der Pfad ist nicht wählbar, und der Ordner einer gesperrten Person wird nicht gelesen.

## Wie Docs den Empfänger liest

- Es zählt nur das **Anschriftfeld des Empfängers**: die Zeilen direkt über seiner Postleitzahl-Zeile (das Adressfenster). Briefkopf und Rücksendezeile des Absenders und der Brieftext entscheiden nie.
- Ein Name im Text („Ihr Hausarzt Bob Meier wird informiert“) macht diese Person höchstens zum Kandidaten.
- Eine gelernte Schreibweise entscheidet erst nach **zwei gleichen Zuordnungen** allein; vorher ist sie der erste Vorschlag. *Falscher Empfänger* verlernt sie.
- Alles Gelernte steht unter [Einstellungen › Gelerntes](/settings/learned) und lässt sich dort löschen.
- Sehen **alle Mitglieder** den gemeinsamen Eingang, kann jede Person jedes Dokument dort jedem zuordnen, auch sich selbst – nur wählen, wo das in Ordnung ist.
- `DOCS_CONSUME_DISPLAY` (z. B. `\\nas\scan`) zeigt die persönlichen Einwurf-Ordner so, wie man sie im Netz kennt.

## Einwurf per WebDAV

Ein Ordner für Scanner, die nur WebDAV können, Telefon-Apps und Dateimanager: Einschalten unter [Einstellungen › Quellen](/settings/sources) (*App-Passwort erstellen*); dort stehen die Adresse, dein Benutzername und das App-Passwort.

- **Windows:** Explorer › Dieser PC › *Netzlaufwerk verbinden* › die Adresse (`https://…/dav/`, nur https). Windows kopiert Dateien bis 50 MB, sofern die Grenze seines WebClient-Dienstes nicht angehoben ist; Microsoft entwickelt diesen Dienst nicht mehr weiter.
- **macOS:** Finder › Gehe zu › *Mit Server verbinden* (⌘K) › die Adresse. **Linux:** Dateien › *Andere Orte* › `davs://…/dav/`. **Scanner und Telefon-Apps:** WebDAV mit Adresse, Benutzername und App-Passwort.
- Jede kopierte Datei geht durch den normalen Einwurf in deinen persönlichen Bereich: geprüft, verdächtige in die Quarantäne, gelesen; Unterordner werden Schlagworte, oder was *Ordnerebenen* sagt (wie beim Ordner-Skript: `korrespondent,feld:Jahr`).
- Der Ordner zeigt nie dein Archiv: nur die Ordner, die du angelegt hast, und was du in den letzten 10 Minuten hineinkopiert hast und noch auf dem Stapel liegt. Löschst du so eine Datei dort, kommt das Dokument in den Papierkorb; öffnen oder herauskopieren lässt sich nichts.
- **Neues App-Passwort** beendet das alte sofort; *Ausschalten* beendet den Ordner. Nach 10 falschen Passwörtern wartet eine Adresse 10 Minuten.
