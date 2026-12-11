# Mail an Docs, Einwurf-Link

**Mail-Adressen:** Schick Dokumente an `schlagwort1+schlagwort2+name@docs.example.com`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.

- Nur Absender, die für dich eingetragen sind, werden angenommen.
- **Die Absenderprüfung ist einfach:** Docs vergleicht nur die Absenderadresse, die in der Mail steht (From), ohne SPF oder DKIM. Diese Adresse lässt sich leicht fälschen – wer deine Docs-Adresse und einen deiner erlaubten Absender kennt, kann Dokumente auf deinen Stapel legen. Sie kommen als ungeprüfte Dokumente an und ändern nie vorhandene, aber prüfe unerwartete Post, bevor du danach handelst (etwa eine Rechnung bezahlst), und gib die Adresse nicht weiter. Ein Sammelpostfach per IMAP bringt die Spam- und Fälschungsfilter deines Mail-Anbieters mit.
- **Unbekannte Person** in der Adresse (auch nach Tippfehler-Toleranz): gehört der Absender genau einer Person, geht die Mail zu ihr; bei Docs für eine Person an diese; sonst wird sie abgewiesen und protokolliert – sie landet nie bei jemand anderem.
- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*, Port 25).

**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Einwurf-Port offen ist; er braucht keine Anmeldung, der persönliche Code im Link ist der Schlüssel – gib den Link also nicht weiter. Auf dem Telefon „Zum Startbildschirm“ wählen.
