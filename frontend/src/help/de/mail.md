# Mail an Docs, Einwurf-Link

**Mail-Adressen:** Schick Dokumente an `schlagwort1+schlagwort2+name@docs.example.com`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.

- Nur Absender, die für dich eingetragen sind, werden angenommen.
- **Die Absenderprüfung ist einfach:** Docs vergleicht nur die Absenderadresse, die in der Mail steht (From), ohne SPF oder DKIM. Diese Adresse lässt sich leicht fälschen – wer deine Docs-Adresse und einen deiner erlaubten Absender kennt, kann Dokumente auf deinen Stapel legen. Sie kommen als ungeprüfte Dokumente an und ändern nie vorhandene, aber prüfe unerwartete Post, bevor du danach handelst (etwa eine Rechnung bezahlst), und gib die Adresse nicht weiter. Ein Sammelpostfach per IMAP bringt die Spam- und Fälschungsfilter deines Mail-Anbieters mit.
- **Unbekannte Person** in der Adresse (auch nach Tippfehler-Toleranz): gehört der Absender genau einer Person, geht die Mail zu ihr; bei Docs für eine Person an diese; sonst wird sie abgewiesen und protokolliert – sie landet nie bei jemand anderem.
- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*, Port 25).

**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Einwurf-Port offen ist; er braucht keine Anmeldung, der persönliche Code im Link ist der Schlüssel – gib den Link also nicht weiter. Auf dem Telefon „Zum Startbildschirm“ wählen. Einmal mit Verbindung geöffnet, öffnet sich der Link auch ohne Netz; Scans warten dann auf dem Telefon. **Neuer Link** unter [Einstellungen › Quellen](/settings/sources) erzeugt einen neuen – der alte gilt sofort nicht mehr.

## Postfächer und Ordner

- **Postfächer** (IMAP): jede Person trägt ihre eigenen unter [Einstellungen › Quellen](/settings/sources) ein. Verschlüsselung SSL/TLS (Port 993) oder STARTTLS (143); *Keine* nur im Heimnetz, weil das Passwort dann lesbar übertragen wird. Docs öffnet nur den genannten Ordner und markiert abgeholte Mails auf Wunsch mit einem Schlagwort.
- **Ein Postfach je Mailordner, mit eigenen Schlagworten:** für gesendete Mail ein zweites Postfach mit dem Ordner `Sent` (`Gesendet`, `Sent Items` – je nach Anbieter). *Schlagworte* gibt jedem Dokument aus einem Postfach feste Schlagworte, zum Beispiel `ausgehend` für Gesendet und `eingehend` für den Posteingang; Abläufe können auch nach dem Postfach fragen (*Postfach ist Gesendet*).
- **Ordner** (Administratoren): eine in den Container eingehängte Scanner-Freigabe (z. B. `/consume`) oder ein Cloud-Ordner per WebDAV. Neue Dateien landen auf dem Stapel; danach behält, verschiebt oder löscht Docs sie, wie eingestellt.
- Ändern sich Adresse oder Benutzer eines Postfachs oder Ordners, das Passwort erneut eingeben – es geht nie ungefragt an einen anderen Server.

## Microsoft 365 (OneDrive, SharePoint)

Administratoren können Dokumente aus einem Ordner in OneDrive (privat, Arbeit oder Schule) oder aus einer SharePoint-Dokumentbibliothek holen, wie aus einer Scanner-Freigabe. Docs spricht mit Microsoft Graph über **deine eigene App-Registrierung** – es gibt keine Docs-App bei Microsoft und kein Geheimnis:

1. Im Microsoft Entra Admin Center (oder unter portal.azure.com) › **App-Registrierungen** › **Neue Registrierung**: ein Name wie *Docs*, Kontotypen „Konten in allen Organisationsverzeichnissen und persönliche Microsoft-Konten“ (oder nur deine Organisation). Eine Umleitungsadresse ist nicht nötig.
2. **Authentifizierung** › **Öffentliche Clientflows zulassen**: *Ja*.
3. **API-Berechtigungen** › Microsoft Graph › delegiert: `Files.ReadWrite.All` (oder `Files.Read.All`, wenn Docs die Dateien nur liegen lassen soll), `User.Read`, `offline_access`. Bei einem Arbeitskonto muss deine Administration eventuell zustimmen.
4. Die **Anwendungs-ID (Client-ID)** kopieren und bei Arbeitskonten die **Verzeichnis-ID (Mandant)** oder deine Domain.

Dann unter [Einstellungen › Quellen](/settings/sources) › **Neue Ordnerquelle** › *Microsoft 365*: Client-ID und Mandant eintragen (`common` für beide Kontoarten, `consumers` für ein privates OneDrive, `organizations` oder dein Mandant für die Arbeit), speichern, **Anmelden**: Docs zeigt einen Code und die Seite von Microsoft – dort mit dem Konto anmelden, dessen Dateien Docs holen soll; Docs merkt das von selbst. **Ordner wählen**: Laufwerk und Ordner aussuchen oder die Adresse einer SharePoint-Bibliothek bzw. eines Ordners einfügen.

- Docs fragt Microsoft im eingestellten Abstand nur nach **Änderungen** (Delta-Abfragen); der erste Lauf holt, was schon im Ordner liegt.
- Danach wird jede Datei **behalten** (gemerkt), in den Unterordner `Docs-abgelegt` **verschoben** oder **gelöscht** (Papierkorb von OneDrive) – wie bei Ordnern. Abgelehnte Dateien kommen nach `Docs-abgelehnt`. Unterordner-Namen werden Schlagworte.
- Jede Datei durchläuft dieselben Prüfungen, Sandbox und Quarantäne wie ein Hochladen; Dateien über der Upload-Grenze werden abgelehnt, ohne sie herunterzuladen.
- **Nur deine eigenen Dateien:** Docs holt deine Dateien aus deiner eigenen Cloud in Docs. Keine Dokumentinhalte und keine Kontaktdaten gehen an Microsoft; Docs erreicht nur die Anmelde-, Graph- und Download-Adressen von Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).
- Die Anmeldung wird als verschlüsseltes Token gespeichert, wie ein Passwort. Eine neue Client-ID oder ein neuer Mandant oder der Wechsel von *behalten* zu *verschieben*/*löschen* (braucht mehr Rechte) verlangt die Anmeldung neu; **Abmelden** vergisst sie.
- Voreinstellungen für neue Quellen in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` für die Clouds der US-Regierung oder Chinas.

## Outlook-Mail (Microsoft 365)

Jede Person kann ihr **eigenes Outlook-Postfach** (Microsoft 365, Outlook.com) unter [Einstellungen › Quellen](/settings/sources) › **Outlook (Microsoft 365)** hinzufügen – wie ein IMAP-Postfach, aber mit einem Code statt eines Passworts angemeldet. Es nutzt dieselbe App-Registrierung wie oben; dazu die delegierte Berechtigung `Mail.Read` (Mails nur liegen lassen) oder `Mail.ReadWrite` (verschieben, als gelesen markieren oder eine Kategorie setzen).

- **Anmelden**, dann **Ordner wählen**: der Mailordner, den Docs liest (zum Beispiel der Posteingang oder ein Ordner *Rechnungen*). Nach dem ersten Lauf fragt Docs nur nach neuen und geänderten Mails.
- Jede Mail läuft durch dieselben Regeln wie Mail an Docs: erlaubte Absender, `@name` und `#schlagwort` im Betreff oder in den ersten Zeilen beim Weiterleiten von deiner eigenen Adresse, der gemeinsame Eingang und ein Hinweis an der Mail, wenn ein Anhang abgelehnt wurde.
- **Kategorien werden Schlagworte**; unter *Kategorien → Schlagworte* benennst du sie um (`Rechnung = Invoice`) oder ignorierst sie (`Privat =`). Eine markierte Mail bekommt *zu erledigen*. *Nur Mails mit der Kategorie* holt nur die Mails, die du kennzeichnest, zum Beispiel mit `Docs`.
- **Danach:** behalten, in einen Unterordner verschieben (`Docs-abgelegt`), als gelesen markieren oder eine Kategorie setzen (`Docs`). Eine Mail, die Docs schon hat, wird erkannt und nicht noch einmal geholt.
- **Nur deine eigene Mail:** Docs holt deine Mail aus deinem eigenen Microsoft-Konto in Docs; nichts von Docs geht an Microsoft.

## Adressen im Heimnetz

Postfächer, Cloud-Ordner, Webhooks, ntfy und Importe erreichen Adressen im Internet. Adressen im Heimnetz (NAS, eigener Mailserver) bleiben gesperrt, bis ein Administrator sie unter [Einstellungen › Quellen](/settings/sources) › **Adressen im Heimnetz** einträgt: Hostnamen, Adressen oder ganze Netze, durch Kommas getrennt (z. B. `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in der `.env` ergänzt die Liste.

## Eigene Adressen und erlaubte Absender

Unter [Einstellungen › Quellen](/settings/sources) pflegt jede Person zwei Listen (Administratoren können die aller bearbeiten):

- **Eigene Mailadressen** – die Adressen, von denen du schreibst (z. B. `anna@example.net`, `anna.schmidt@example.org`). Jede gehört nur einer Person. Eine neue zählt erst, wenn sie bestätigt ist: Docs schickt einen Link an sie (wenn Mailversand eingerichtet ist – angemeldet öffnen), sonst bestätigt sie eine Administratorin oder ein Administrator. Deine Konto-Mailadresse ist immer deine. Bis dahin steht sie als *noch nicht bestätigt* da; Docs verrät nie, wem eine Adresse gehört. Sie sagen Docs, wer eine Mail weiterleitet.
- **Erlaubte Absender** – andere, deren Mails für dich ankommen dürfen, etwa `rechnung@stadtwerke.de` oder eine ganze Domain als `@stadtwerke.de`. Mehrere Personen dürfen denselben Absender eintragen.

## Adresse des gemeinsamen Eingangs

Mails an `eingang@docs.example.com` (oder `inbox@…`; die Namen legen Administratoren fest) gehen in den [gemeinsamen Eingang](/help/scan): der Brief im Anhang bestimmt den Empfänger wie beim zentralen Scanner – sicher geht direkt zum Empfänger, unsicher wartet. Nur eingetragene Absender werden angenommen.

## Weiterleiten mit @name und #schlagwort

Wenn du eine Mail von einer **deiner eigenen Adressen** weiterleitest, schreib `@name` und `#schlagwort` in den **Betreff** oder in die **ersten Zeilen** der Mail (über dem weitergeleiteten Teil):

- Betreff `Fwd: Stromrechnung @kristian #steuer` – geht in Kristians Bereich mit dem Schlagwort *Steuer*.
- `@haushalt` – in die Entität Haushalt; `#auto #versicherung` – zwei Schlagworte.

`@name` ist ein Zugangsname, ein Name oder eine Entität (kleine Tippfehler werden verziehen) und wirkt nur für einen Bereich, in den du **schreiben** darfst (deinen eigenen, eine Entität, in der du schreibst, oder einen persönlichen Bereich, den jemand dir oder deiner Gruppe freigegeben hat). Unklar, unbekannt oder nicht erlaubt: der `@name` entscheidet nichts – die Mail geht an die Person in der Adresse, mit einem Hinweis am Dokument; nur eine Mail an die Adresse des gemeinsamen Eingangs wartet dort. Sie landet nie bei der falschen Person. Markierungen anderer Absender werden ignoriert. Docs entfernt die Markierungen aus Titel und Notiz. Sie wirken an jeder Adresse, auch in einem einfachen Postfach per IMAP oder aus Outlook (dort versieht `#schlagwort` allein die Mail im Bereich des Postfachs mit Schlagworten, und bei einem abgelehnten `@name` bleibt sie dort).

- **GMX / WEB.DE:** *Weiterleiten*, `@name #schlagwort` ans Ende des Betreffs, an deine Docs-Adresse senden.
- **Gmail:** *Weiterleiten*, `@name #schlagwort` in die erste Zeile über „---------- Forwarded message ---------“ schreiben.
- **Outlook / Apple Mail / Thunderbird:** genauso – im Betreff oder in der ersten Zeile.

**Felder setzen:** `#Name=Wert` setzt ein eigenes Feld des Bereichs (Groß- und Kleinschreibung egal), etwa `#Projekt="Neubau Nord"` (Werte mit Leerzeichen in Anführungszeichen, auch „…“), `#Jahr=2026`, `#Fällig=31.12.2026`; `#korrespondent=…` und `#dokumentart=…` (oder `#correspondent`, `#type`) setzen Korrespondent und Dokumentart. Wie `#schlagwort` gilt es für die Mail und ihre Anhänge. Was nicht passt (kein solches Feld, ein Wert, den das Feld nicht nimmt), wird nicht gesetzt; eine Notiz am Dokument sagt es. Eine neue Auswahl eines Auswahlfelds legt Docs nur für Administratoren an (oder für die einzige Person). Die Adresse `schlagwort+name@…` setzt nur Schlagworte.

## Die Mail selbst aufbewahren (#mail)

Ein Postfach bewahrt standardmäßig nur die **Anhänge** auf; der Text der Mail wird eine Notiz an ihnen. Mit *Jede Mail selbst aufbewahren* unter [Einstellungen › Quellen](/settings/sources) wird jede Mail zusätzlich als Dokument aufbewahrt. Früher eingerichtete Postfächer behalten ihre Einstellung.

- **`#mail`** im Betreff oder in den ersten Zeilen – von einer deiner eigenen Adressen, wie `@name` und `#schlagwort` – bewahrt diese eine Mail zusätzlich als Dokument auf, an deiner Docs-Adresse und in einem Postfach. Docs entfernt die Markierung; sie wird nie ein Schlagwort, auch wenn es ein Schlagwort *mail* gibt (das setzt du von Hand oder in der Adresse).
- **Ohne Anhänge:** an deiner Docs-Adresse wird die Mail selbst aufbewahrt. In einem Postfach nur, wenn sie an Docs gerichtet war (eine Mail-Adresse von Docs oder ein `@name`) oder `#mail` trägt; sonst wird nichts von ihr gespeichert.
- **Mail und Anhänge gehören zusammen:** ein Anhang zeigt *Aus der Mail* mit einem Link zur Mail (oder *die Mail selbst wurde nicht aufbewahrt*), die Mail zeigt ihre Anhänge. In der Dokumentliste wählt **Mit Mail und Anhängen** sie zu den ausgewählten Dokumenten dazu.
- **Als Anlage weiterleiten** (Outlook: *Weitere › Als Anlage weiterleiten*, Strg+Alt+F; Thunderbird: *Nachricht › Weiterleiten als › Anhang*): Docs bewahrt die **ursprüngliche Mail** mit ihrem eigenen Absender, Datum und Kopfzeilen statt deiner Weiterleitung auf, und ihre Anhänge als eigene Dokumente. Deine `@name`, `#schlagwort` und `#mail` in der Weiterleitung zählen weiter.
- **Eine Mail, die sich nicht zerlegen lässt** (ein kaputter Anhang-Kopf, sehr tief verschachtelte Mails), wird so abgelegt, wie sie kam, mit einem Hinweis, was nicht herausgenommen werden konnte. Eine Postfach-Mail, die in drei Läufen scheitert, wird übergangen: Sie bleibt im Postfach, der letzte Fehler des Postfachs und der Verlauf sagen es.
- **Ziehen und ablegen:** eine als `.eml` oder `.msg` gespeicherte Mail (aus Thunderbird oder Outlook auf den Schreibtisch ziehen oder *Speichern unter*) lässt sich hochladen oder in den überwachten Ordner der Desktop-App legen wie jede Datei; Docs zeigt sie als Mail, ihre Anhänge bleiben in ihr.

## Geheime persönliche Adresse

Absenderadressen lassen sich fälschen: eine Mail beweist nicht, wer sie geschickt hat. Unter [Einstellungen › Quellen](/settings/sources) kannst du eine **geheime persönliche Adresse** wie `anna.k7x2m9q4@docs.example.com` anlegen, die nur du kennst, und an sie weiterleiten wie an deine normale Adresse. Mit **@name und #tag nur bei Mails an diese Adresse beachten** zählen deine Markierungen nur dort; eine gefälschte Mail an deine normale Adresse kann dann nichts zuordnen. **Neu erzeugen** legt eine neue an; die alte funktioniert nicht mehr.

## Ordner-Skript

Unter [Einstellungen › Quellen](/settings/sources) beim Einwurf-Link lädt **Ordner-Skript laden** `docs-send.bat` (Windows) oder `docs-send.sh` (Linux, macOS) mit deinem Link schon eingetragen. Leg es in einen Ordner und starte es (Windows: Doppelklick; Linux/macOS: `sh docs-send.sh`): es schickt jede Datei des Ordners und seiner Unterordner an Docs, eine nach der anderen, und sagt zu jeder, ob sie angekommen ist. Es braucht nur `curl` (bei Windows 10 und 11 dabei).

- **Unterordner werden Schlagworte** für ihren Inhalt: `Rechnungen\Strom\a.pdf` bekommt *Rechnungen* und *Strom*. `-t "Steuer,2026"` gibt allen Dateien weitere Schlagworte.
- **Ordnerebenen zuordnen:** `--levels` sagt je Ebene, von oben, was der Ordnername ist: `schlagwort`, `korrespondent`, `dokumentart`, `feld:Name` (ein eigenes Feld) oder `ignorieren`; tiefere Ebenen werden Schlagworte. `--levels "korrespondent,feld:Jahr"` macht aus `Stadtwerke\2026\rechnung.pdf` den Korrespondenten *Stadtwerke* und Jahr = 2026. Ein Wert, der nicht passt (ein unbekanntes Feld, kein Datum), wird nicht gesetzt und als Hinweis gezeigt; die Datei kommt trotzdem an. Eine neue Auswahl eines Auswahlfelds legt Docs nur für Administratoren an.
- Dateien bleiben liegen – Docs erkennt doppelt Geschicktes; mit `--move` wandern gesendete in den Unterordner `gesendet`. `--dry-run` zeigt nur, was gesendet würde. Versteckte Dateien, `Thumbs.db`, `desktop.ini` und halbe Downloads werden übersprungen.
- Läuft Docs ohne Anmeldung (`DOCS_AUTH=none`), geht statt des Links auch die Adresse von Docs selbst, etwa `docs-send.bat http://localhost:8080`.
- Zertifikate werden geprüft. Bei einer eigenen Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher im System hinterlegen.
