# Mail an Docs, Einwurf-Link

**Mail-Adressen:** Schick Dokumente an `schlagwort1+schlagwort2+name@docs.example.com`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.

- Nur Absender, die für dich eingetragen sind, werden angenommen.
- **Die Absenderprüfung ist einfach:** Docs vergleicht nur die Absenderadresse, die in der Mail steht (From), ohne SPF oder DKIM. Diese Adresse lässt sich leicht fälschen – wer deine Docs-Adresse und einen deiner erlaubten Absender kennt, kann Dokumente auf deinen Stapel legen. Sie kommen als ungeprüfte Dokumente an und ändern nie vorhandene, aber prüfe unerwartete Post, bevor du danach handelst (etwa eine Rechnung bezahlst), und gib die Adresse nicht weiter. Ein Sammelpostfach per IMAP bringt die Spam- und Fälschungsfilter deines Mail-Anbieters mit.
- **Unbekannte Person** in der Adresse (auch nach Tippfehler-Toleranz): gehört der Absender genau einer Person, geht die Mail zu ihr; bei Docs für eine Person an diese; sonst wird sie abgewiesen und protokolliert – sie landet nie bei jemand anderem.
- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*, Port 25).

**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Einwurf-Port offen ist; er braucht keine Anmeldung, der persönliche Code im Link ist der Schlüssel – gib den Link also nicht weiter. Auf dem Telefon „Zum Startbildschirm“ wählen. Einmal mit Verbindung geöffnet, öffnet sich der Link auch ohne Netz; Scans warten dann auf dem Telefon. **Neuer Link** unter [Einstellungen › Quellen](/settings/sources) erzeugt einen neuen – der alte gilt sofort nicht mehr.

## Postfächer und Ordner

- **Postfächer** (IMAP): jede Person trägt ihre eigenen unter [Einstellungen › Quellen](/settings/sources) ein. Verschlüsselung SSL/TLS (Port 993) oder STARTTLS (143); *Keine* nur im Heimnetz, weil das Passwort dann lesbar übertragen wird. Docs öffnet nur den genannten Ordner und markiert abgeholte Mails auf Wunsch mit einem Schlagwort.
- **Ordner** (Administratoren): eine in den Container eingehängte Scanner-Freigabe (z. B. `/consume`) oder ein Cloud-Ordner per WebDAV. Neue Dateien landen auf dem Stapel; danach behält, verschiebt oder löscht Docs sie, wie eingestellt.
- Ändern sich Adresse oder Benutzer eines Postfachs oder Ordners, das Passwort erneut eingeben – es geht nie ungefragt an einen anderen Server.

## Adressen im Heimnetz

Postfächer, Cloud-Ordner, Webhooks, ntfy und Importe erreichen Adressen im Internet. Adressen im Heimnetz (NAS, eigener Mailserver) bleiben gesperrt, bis ein Administrator sie unter [Einstellungen › Quellen](/settings/sources) › **Adressen im Heimnetz** einträgt: Hostnamen, Adressen oder ganze Netze, durch Kommas getrennt (z. B. `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in der `.env` ergänzt die Liste.

## Eigene Adressen und erlaubte Absender

Unter [Einstellungen › Quellen](/settings/sources) pflegt jede Person zwei Listen (Administratoren können die aller bearbeiten):

- **Eigene Mailadressen** – die Adressen, von denen du schreibst (z. B. `anna@gmx.de`, `anna.schmidt@gmail.com`). Jede gehört nur einer Person. Eine neue zählt erst, wenn sie bestätigt ist: Docs schickt einen Link an sie (wenn Mailversand eingerichtet ist – angemeldet öffnen), sonst bestätigt sie eine Administratorin oder ein Administrator. Deine Konto-Mailadresse ist immer deine. Bis dahin steht sie als *noch nicht bestätigt* da; Docs verrät nie, wem eine Adresse gehört. Sie sagen Docs, wer eine Mail weiterleitet.
- **Erlaubte Absender** – andere, deren Mails für dich ankommen dürfen, etwa `rechnung@stadtwerke.de` oder eine ganze Domain als `@stadtwerke.de`. Mehrere Personen dürfen denselben Absender eintragen.

## Adresse des gemeinsamen Eingangs

Mails an `eingang@docs.example.com` (oder `inbox@…`; die Namen legen Administratoren fest) gehen in den [gemeinsamen Eingang](/help/scan): der Brief im Anhang bestimmt den Empfänger wie beim zentralen Scanner – sicher geht direkt zum Empfänger, unsicher wartet. Nur eingetragene Absender werden angenommen.

## Weiterleiten mit @name und #schlagwort

Wenn du eine Mail von einer **deiner eigenen Adressen** weiterleitest, schreib `@name` und `#schlagwort` in den **Betreff** oder in die **ersten Zeilen** der Mail (über dem weitergeleiteten Teil):

- Betreff `Fwd: Stromrechnung @kristian #steuer` – geht in Kristians Bereich mit dem Schlagwort *Steuer*.
- `@haushalt` – in die Entität Haushalt; `#auto #versicherung` – zwei Schlagworte.

`@name` ist ein Zugangsname, ein Name oder eine Entität (kleine Tippfehler werden verziehen) und wirkt nur für einen Bereich, in den du **schreiben** darfst (deinen eigenen, eine Entität, in der du schreibst, oder einen persönlichen Bereich, den jemand dir oder deiner Gruppe freigegeben hat). Unklar, unbekannt oder nicht erlaubt: der `@name` entscheidet nichts – die Mail geht an die Person in der Adresse, mit einem Hinweis am Dokument; nur eine Mail an die Adresse des gemeinsamen Eingangs wartet dort. Sie landet nie bei der falschen Person. Markierungen anderer Absender werden ignoriert. Docs entfernt die Markierungen aus Titel und Notiz. Sie wirken an jeder Adresse, auch in einem einfachen Postfach per IMAP (dort bleibt die Mail bei einem abgelehnten `@name` im Bereich des Postfachs).

- **GMX / WEB.DE:** *Weiterleiten*, `@name #schlagwort` ans Ende des Betreffs, an deine Docs-Adresse senden.
- **Gmail:** *Weiterleiten*, `@name #schlagwort` in die erste Zeile über „---------- Forwarded message ---------“ schreiben.
- **Outlook / Apple Mail / Thunderbird:** genauso – im Betreff oder in der ersten Zeile.

## Geheime persönliche Adresse

Absenderadressen lassen sich fälschen: eine Mail beweist nicht, wer sie geschickt hat. Unter [Einstellungen › Quellen](/settings/sources) kannst du eine **geheime persönliche Adresse** wie `anna.k7x2m9q4@docs.example.com` anlegen, die nur du kennst, und an sie weiterleiten wie an deine normale Adresse. Mit **@name und #tag nur bei Mails an diese Adresse beachten** zählen deine Markierungen nur dort; eine gefälschte Mail an deine normale Adresse kann dann nichts zuordnen. **Neu erzeugen** legt eine neue an; die alte funktioniert nicht mehr.
