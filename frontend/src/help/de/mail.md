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
