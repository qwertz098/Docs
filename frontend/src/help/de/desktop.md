# Desktop-App

Die Desktop-App für **Windows, Linux und macOS** zeigt Docs im eigenen Fenster und ergänzt, was ein Browser nicht kann: **beobachtete Ordner**, **Senden an › Docs**, den **Scanner** und ein Symbol im **Infobereich**. Sie arbeitet in einer von zwei Betriebsarten, gewählt beim ersten Start:

- **Mit einem Docs-Server verbinden:** Docs läuft auf einem Server, einem NAS oder in deiner Firma; die App ist ein Client. Wähle das, wenn Docs schon irgendwo eingerichtet ist oder mehrere Personen es nutzen.
- **Nur dieser Rechner:** Die App startet ihr eigenes Docs im Hintergrund – kein Server, kein Docker, keine Anmeldung. Die Dokumente bleiben in deinem Benutzerordner. Wähle das zum Ausprobieren oder wenn nur du Docs auf diesem PC nutzt. Siehe [Auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).

![Die zwei Betriebsarten der Desktop-App: mit einem Docs-Server verbunden oder nur dieser Rechner](/help/desktop-modes.png)

## Profile

Jedes Benutzerkonto des Rechners hat eigene Einstellungen. Teilen sich mehrere Personen ein Konto, legt ihr je Person ein **Profil** an: jedes mit eigener Docs-Adresse, eigener Verbindung (Anmeldung) und eigenen beobachteten Ordnern. Profile wechselst du im Fenster und im Infobereich; eine Datei aus dem Ordner eines Profils geht nur in das Docs dieser Person.

Profile halten Anmeldungen und Ordner auseinander, sind aber **keine Sicherheitsgrenze**: Wer dieses Benutzerkonto des Rechners nutzt, kann jedes Profil öffnen; wo es darauf ankommt, bekommt jede Person ihr eigenes Konto. Unter macOS 14 und neuer hat jedes Profil seinen eigenen Browser-Speicher; auf älterem macOS teilen sich alle einen, daher meldet der Wechsel des Profils das andere in seinem Fenster ab. **Ein Profil entfernen** löscht seine Dateien, die noch in der App warten (Senden an, noch nicht gesendete Scans), und seine Anmeldung im Fenster und beendet seinen Schlüssel in Docs – später, sobald Docs erreichbar ist, wenn das gerade nicht geht.

## Verbinden

Bei einem Server-Profil öffnet die App Docs; melde dich wie gewohnt an. Docs fragt dann **Desktop-App verbinden?** und zeigt einen Code – die App zeigt denselben. Nach **Verbinden** bekommt die App einen eigenen Schlüssel: Sie darf **nur Dateien in deinen persönlichen Bereich legen** und fragen, welche ihrer Dateien Docs schon hat, sonst nichts (nicht suchen; lesen erst, wenn du *Archiv als Laufwerk* erlaubst, siehe unten). Unter [Einstellungen](/settings) › *Desktop-App* siehst du deine verbundenen Apps und entfernst eine mit **Trennen**; *Überall abmelden* und das Zurücksetzen des Passworts beenden sie ebenfalls. Der Schlüssel liegt im Schlüsselbund des Systems.

Mit einem vorgeschalteten Anmeldedienst (Authelia) kommen nur die Upload-Pfade der App ohne dessen Anmeldung durch; Docs prüft den Schlüssel selbst. Bei Authentik `^/api/v1/device/(claim|me|upload|has-files|disconnect)$` und `^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$` als Pfade ohne Anmeldung eintragen.

Ein Schlüssel, der ein Jahr lang nicht benutzt wird, endet von selbst; jedes Hochladen verlängert ihn. Administratoren sehen dort die Desktop-Apps aller Personen und können jede trennen. Ein erneut verbundenes Profil beendet seinen alten Schlüssel. Eine Adresse mit `http://` außerhalb dieses Rechners und deines Heimnetzes wird nur nach einer deutlichen Warnung angenommen: Dokumente und Schlüssel gingen unverschlüsselt durchs Netz – nimm `https://`.

## Beobachtete Ordner

Ein Profil beobachtet beliebig viele Ordner; es schlägt `Dokumente/Docs/<Name>` vor, **Ordner hinzufügen…** nimmt weitere dazu. Neue Dateien darin gehen zu Docs. Jeder Ordner hat eigene **Einstellungen**: Schlagwörter für jede Datei, einen Korrespondenten, eine Dokumentart, eigene Felder (`Name=Wert`) und die **Unterordner-Ebenen** – leer wird jeder Unterordnername ein Schlagwort; sonst wie beim Ordner-Skript, z. B. macht `korrespondent,feld:Jahr` aus `Stadtwerke/2026/rechnung.pdf` ein Dokument des Korrespondenten *Stadtwerke* mit dem Feld *Jahr* = 2026.

- **Dateien liegen lassen** (Vorgabe für einen neuen Ordner): Die App merkt sich die Prüfsumme (SHA-256) jeder Datei. Eine umbenannte oder kopierte Datei wird nicht noch einmal gesendet; eine an ihrem Platz geänderte wird eine **neue Version** ihres Dokuments (Schlagwörter und Werte bleiben).
- **In einen Unterordner verschieben:** Eine gesendete Datei wandert nach **Gesendet** (in der Sprache, die beim Anlegen galt), ihre Unterordner bleiben; abgelehnte Dateien nach **Docs-abgelehnt**. Ein Ordner aus einer älteren Version der App macht das weiter so.
- **Löschen:** Eine gesendete Datei wird gelöscht; abgelehnte Dateien wandern nach **Docs-abgelehnt**.

**Ausschließen** nimmt Muster, eins je Zeile: `*` und `?` innerhalb eines Namens, `**` über Ordner hinweg; ohne `/` gilt ein Muster für Datei- und Ordnernamen (`Thumbs.db`, `Entwürfe`), mit `/` für den Pfad im Ordner (`Archiv/*.pdf`). Ein neuer Ordner beginnt mit `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak` und `*.lnk`; Teildownloads und Namen mit einem Punkt am Anfang werden immer übersprungen.

Eine Datei, die noch geschrieben wird, wird erst genommen, wenn sie sich nicht mehr ändert. **Ohne Verbindung** warten die Dateien einfach und gehen später hoch. Im Infobereich pausierst du alle beobachteten Ordner, in den Einstellungen eines Ordners schaltest du ihn allein ab. Jeder Ordner zeigt, wann er zuletzt geprüft wurde, die zuletzt gesendete Datei und was schiefging; **Jetzt prüfen** schaut sofort nach, auch während der Pause, nachdem Docs nicht geantwortet hat.

Vor dem Senden fragt die App Docs, welche der neuen Dateien es schon hat – nur unter den Dokumenten, die du sehen darfst, nur per Prüfsumme – und lässt diese aus. Nach **Docs-abgelehnt** kommt eine Datei nur, wenn Docs selbst sie ablehnt (ein Typ, den es nicht annimmt, zu groß); ein Fehler eines vorgeschalteten Proxys oder eine falsche Adresse lässt die Datei warten. Eine Datei, die sich nicht lesen lässt (von einem anderen Programm geöffnet), wird übersprungen und angezeigt, die anderen gehen weiter. Eine Datei, die sich beim Senden geändert hat, bleibt und geht erneut hoch, sobald sie stillsteht; eine Datei, die Docs schon hat, wird nie zweimal gesendet.

## Senden an und Öffnen mit

- **Windows:** Dateien mit rechts anklicken › **Senden an › Docs** oder *Öffnen mit › Docs*.
- **Linux:** *Öffnen mit › Docs* im Dateimanager.
- **Kommandozeile:** `docs-desktop --send datei1.pdf datei2.jpg`.

Die Dateien gehen an das Profil mit der Markierung *für „Senden an“ und Scanner*; die Originale bleiben, wo sie sind.

## Scanner

- **Windows:** WIA – die Scanner fast aller Hersteller. Scanner wählen, eine oder mehrere Seiten scannen (auch aus dem Einzug); sie werden **ein PDF**. TWAIN gibt es nicht: WIA deckt dieselben Geräte ab.
- **Linux, macOS:** mit dem Programm `scanimage` (Paket *sane-utils*, unter macOS *sane-backends* aus Homebrew) eine Seite je Klick. Ohne es ist Scannen aus.

Vorhandene PDFs werden nie verändert; ein Scan wird zu einem neuen PDF, ohne die Bilder neu zu komprimieren.

## Archiv als Laufwerk

Unter *Profile* zeigt **Archiv als Laufwerk zeigen**, was du in Docs lesen darfst, als Ordner im Explorer (Windows) oder Dateimanager (Linux): **Schlagworte**, **Korrespondenten**, **Arten**, **Jahre**. In einem Schlagwort-Ordner liegen seine Dokumente und als Unterordner die Schlagworte darunter und die, die seine Dokumente zusätzlich tragen – *Schlagworte › A › B* enthält die Dokumente mit A und B, und so weiter bis zum einzelnen Dokument. Eine Datei heißt `<Datum> <Titel>.<Endung>`; Webseiten und Office-Dateien kommen als ihr PDF, alles andere als Original.

- **Zuerst erlauben:** Die App liest erst, wenn du es in Docs unter [Einstellungen](/settings) › *Desktop-App* › **Archiv als Laufwerk** erlaubst (die App öffnet die Seite mit **In Docs erlauben**). Dort nimmst du es jederzeit zurück; hochladen geht weiter. Das Laufwerk zeigt genau das, was du in Docs lesen darfst.
- **Windows:** Das Laufwerk erscheint als **Docs (<Profil>)** im Navigationsbereich des Explorers, wie OneDrive. Eine Datei wird erst beim Öffnen geladen (*nur online*); *Immer auf diesem Gerät behalten* und *Speicherplatz freigeben* gehen wie gewohnt.
- **Linux:** Das Laufwerk wird mit FUSE unter `~/Docs (<Profil>)` eingebunden (änderbar); ein normaler Benutzer braucht `fusermount3` (Paket *fuse3*).
- **Nur lesend:** Löschen, Umbenennen und Verschieben werden abgelehnt – das geht in Docs; die App sagt, warum. Dateien im Ordner **Eingang** ganz oben werden wie die des beobachteten Ordners hochgeladen und verlassen ihn danach; unter Windows wird eine anderswo abgelegte Datei nach *Eingang* verschoben.
- Änderungen in Docs erscheinen nach wenigen Sekunden (*Nach Änderungen schauen alle … Sekunden*, Vorgabe 30, und sobald ein Fenster der App den Fokus bekommt). macOS geht noch nicht: Es braucht einen File Provider und ein Apple-Entwicklerkonto.

## Nur dieser Rechner

Docs läuft unter `http://127.0.0.1:<Port>` und antwortet nur diesem Rechner. Andere Konten und Programme des Rechners bekommen nichts ohne den Schlüssel, den die App in deinem Schlüsselbund aufbewahrt.

- **Lokaler Port:** standardmäßig 8765 (oder der nächste freie). Ändern in der App unter *Dieser Rechner*; ist der Port beim Start belegt, sagt die App das und bietet einen freien an.
- **Texterkennung:** Deutsch und Englisch kommen unter Windows mit der App; weitere Sprachen unter [Administration](/admin/ocr-languages) › *Sprachen der Texterkennung*. Unter Linux und macOS Tesseract installieren (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **KI:** Die App bringt keine KI-Modelle mit. Vorschläge, Fragen, KI-Texterkennung schwieriger Scans und semantische Suche nutzen einen Anbieter, den du unter [Administration › KI](/admin/ai) wählst – Claude, OpenAI, Mistral, Gemini, OpenRouter oder einen eigenen Dienst (etwa ein selbst betriebenes Ollama oder LM Studio) – oder die Agenten mit deinem Abo. Dokumentinhalte gehen erst an einen äußeren Dienst, wenn du das bestätigst. Ohne KI funktioniert alles mit Regeln und Lernen.
- **KI-Werkzeuge** auf diesem Rechner (Claude Code, Claude Desktop, andere MCP-Clients): siehe [KI](/help/ai).
- Protokolle: *Dieser Rechner › Protokolle öffnen*. Endet Docs unerwartet, startet die App es neu.
- **HTML-Dateien** (etwa gespeicherte E-Mails oder Rechnungen) macht die App mit der Web-Ansicht des Systems zu PDFs – WebView2 unter Windows, WebKit unter macOS und Linux –, so wie Gotenberg auf einem Server. Unsichtbar, ohne JavaScript und ohne etwas aus dem Internet nachzuladen: Bilder und Schriften von außen fehlen dann im PDF. *Dieser Rechner* zeigt **HTML-Darstellung: an**. Office-Dateien bleiben hier beim Text.

- **Sicherheit:** Die App spricht nur mit ihrem eigenen Docs – sie prüft einen Nachweis, bevor sie ihren Schlüssel oder eine Datei übergibt – und hält den Datenordner nur für dein Benutzerkonto lesbar. Ein Docs, das nach einem Absturz der App weiterläuft, wird beim nächsten Start beendet; zwei arbeiten nie mit denselben Daten.

## Auf einen Server umziehen

Zwischen beiden Betriebsarten wird nichts abgeglichen. So ziehst du um:

1. Im Docs der App: [Administration › Sicherung](/admin/backup) – einen Sicherungssatz erstellen.
2. Docs auf dem Server einrichten und den Sicherungssatz dort wiederherstellen ([Sicherung](/help/backup)).
3. In der App: ein Profil **Mit einem Docs-Server verbinden** hinzufügen, dann das Profil *Dieser Rechner* entfernen (seine Daten bleiben in deinem Benutzerordner, bis du sie löschst).

## Installieren

Installer für Windows (`.exe`), Linux (`.deb`, `.rpm`; sie nutzen WebKitGTK und GTK des Systems, kein AppImage; ab Ubuntu 26.04 oder einer Distribution mit mindestens glibc 2.43 und WebKitGTK 2.52 – Debian 12/13 und Ubuntu 22.04/24.04 reichen nicht) und macOS (`.dmg`, nur Apple Silicon, keine Intel-Macs) gibt es auf der Release-Seite. Sie sind noch nicht signiert: Windows SmartScreen fragt einmal (*Weitere Informationen › Trotzdem ausführen*); unter macOS die App beim ersten Mal mit Rechtsklick › **Öffnen** starten (oder *Systemeinstellungen › Datenschutz & Sicherheit › Dennoch öffnen*).

## Updates

Die App sucht beim Start und einmal täglich nach einer neuen Version (*Über › Nach Updates suchen*, standardmäßig an; **Jetzt suchen** sucht sofort). Dabei geht nur die Frage nach der neuesten Versionsnummer an GitHub – keine Dokumente, keine Einstellungen, keine Kennungen. Gibt es eine, zeigen der Infobereich und das Fenster **Update auf <Version> verfügbar**.

Unter Windows und macOS installiert **Installieren und neu starten** sie mit einem Klick: Die App lädt das Update, prüft seine Signatur, beendet *Nur dieser Rechner* sauber, installiert und startet neu. Ohne deinen Klick wird nie etwas installiert. Vor einer Änderung der Datenbank legt Docs beim nächsten Start selbst einen Sicherungssatz an. Unter Linux und in einer Ausgabe ohne Signatur zeigt die App nur **Neue Version <Version>** mit einem Link zur Release-Seite; dort das neue Paket oder den neuen Installer holen.

Erwartet dein Docs-Server eine neuere App, steht am Profil **Der Server erwartet mindestens Version <Version>** mit derselben Aktion.

## Für Administratoren: Server vorgeben

Für die Verteilung lässt sich die Docs-Adresse vorgeben, mit `docs-desktop --server https://docs.example.com` oder einer Datei `docs-desktop.json`:

```json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
```

- **Windows:** die Datei neben die Setup-`.exe` legen; der Installer kopiert sie in den Installationsordner neben `docs-desktop.exe`.
- **macOS:** neben `Docs.app` oder als `/Library/Application Support/Docs/docs-desktop.json`.
- **Linux:** `/etc/docs-desktop.json` (oder neben das Programm).

Beim ersten Start ohne Profil legt die App damit das Server-Profil an und zeigt gleich den Code zum Verbinden; bestehende Profile ändert sie nie. `label` benennt das Profil (leer: Name des Rechners und Kontos), `local_allowed: false` blendet *Nur dieser Rechner* aus. Eine `http://`-Adresse im Internet fragt wie beim Eintippen erst nach.
