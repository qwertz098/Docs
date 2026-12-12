var e=Object.assign({"./de/accounts.md":`# Verträge & Konten

Unter [Verträge & Konten](/accounts) sammelt Docs, was zu einem Vertrag gehört: **Konto, Kredit, Rente, Versicherung, Sparen**.

- **Dokumente:** alles, worin die Vertragsnummer oder IBAN steht, gehört automatisch dazu; anderes lässt sich von Hand verknüpfen.
- **Verlauf:** Werte aus den Dokumenten – Kontostand je Auszug, voraussichtliche Rente je Standmitteilung, Restschuld je Jahresauszug, Rückkaufswert. Gerechnet wird nichts; Werte aus dem Text sind **Vorschläge** (hohler Punkt im Diagramm), Salden aus Auszugsdateien sind sofort bestätigt.
- **Fristen:** Kündbar-bis und Vertragsende kommen in den Telefon-Kalender und als Erinnerung.

## Konten
Konten sind Verträge der Art „Konto“. Ihr Stand ist der **letzte bekannte Kontostand** laut Auszug. Buchungen aus **Kontoauszugsdateien** (CAMT.053/052, MT940, CSV aus dem Online-Banking). Docs verbindet sich nie mit einer Bank.

- Nach dem Import schlägt Docs vor, welche Buchung zu welcher offenen Rechnung gehört (Betrag und Währung, Rechnungsnummer, Zahlungsreferenz, IBAN, Name, Datum). **Nur Vorschläge:** du bestätigst, dann ist die Rechnung bezahlt.
- „Ohne Beleg“ zeigt Buchungen, zu denen eine Quittung fehlt; verknüpfen oder als „braucht keinen Beleg“ markieren.
- **Überweisen:** offene Rechnungen anhaken, prüfen, Datei **pain.001** erzeugen und im Online-Banking hochladen. SEPA-Dateien gibt es **nur in Euro**.
- **QR-Code** neben jeder offenen Rechnung für die Banking-App: der **GiroCode** für Zahlungen in Euro, die **Schweizer QR-Rechnung** für CHF oder EUR an eine IBAN aus der Schweiz oder Liechtenstein (Adresse des Empfängers und QR- oder RF-Referenz einmal an der Rechnung eintragen). **QR-Code lesen** übernimmt eine QR-Rechnung oder einen GiroCode, der auf der gescannten Rechnung steht, in die Zahlungsbox.
- **IBAN-Prüfung** für alle IBAN-Länder, offline: Länge, Aufbau und Prüfziffern; für 13 Länder (z. B. Frankreich, Italien, Spanien, Belgien, Polen) auch die Prüfziffer der Kontonummer. Bankname und BIC kommen aus dem eingebauten Bankverzeichnis (Deutschland, Österreich, Schweiz, Frankreich, Italien, Spanien, Niederlande, Belgien, Großbritannien und weitere). Für deutsche IBANs kann ein Administrator unter [Einstellungen › Bankleitzahlen](/settings/bank-codes) die Bankleitzahlendatei der Bundesbank hochladen (TXT von bundesbank.de); sie hat Vorrang und ergänzt den Ort. Docs prüft außerdem deine Historie und warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat. Die echte Empfängerüberprüfung macht deine Bank.

## Währungen
Jedes Konto und jeder Vertrag hat eine **Währung** (EUR, CHF, GBP, …). Beträge erscheinen mit ihrer Währung im Format deiner Sprache. Buchungen behalten die Währung des Auszugs.

## CSV von jeder Bank
Jede Bank schreibt ihr CSV anders. Docs erkennt übliche Formate aus Deutschland, Österreich, der Schweiz, Frankreich, den Niederlanden, Italien und Spanien. Bei einem unbekannten Format zeigt es die ersten Zeilen und fragt einmal, welche Spalte Datum, Betrag (oder Soll und Haben), Name, IBAN, Verwendungszweck und Referenz ist, wie Datum und Betrag geschrieben sind, das Trennzeichen und die Kopfzeile. Docs **merkt sich die Spalten je Konto**; „CSV-Spalten vergessen“, wenn die Bank ihren Export ändert.

## Land und Steuerjahr
Unter [Einstellungen](/settings) › Land legst du fest, wo du deine Steuern erklärst (ohne Einstellung nimmt Docs es aus deiner Sprache). Die Ansichten „Steuer letztes Jahr“ und „Steuer dieses Jahr“ folgen seinem **Steuerjahr**: Großbritannien ab 6. April, Australien ab 1. Juli, Neuseeland, Indien und Hongkong ab 1. April, Südafrika ab 1. März, überall sonst das Kalenderjahr.
`,"./de/ai.md":`# KI und Agent (Abo)

Unter [Einstellungen › KI](/settings/ai) wählst du je Aufgabe einen Dienst: **Vorschläge, Fragen, Texterkennung, semantische Suche**.

- Lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter oder eigener Dienst.
- **Agent (Abo):** Claude Code, Codex oder OpenCode mit deinem Abo statt API-Schlüssel. Installieren und anmelden direkt in den Einstellungen (Terminal mit klickbarem Link). Der Agent bekommt keine Shell und keine Dateien; mit den Werkzeugen von Docs arbeitet er als die fragende Person, sieht nur, was sie sehen darf, und ändert nur per Vorschlag. Ein Abo ist persönlich.
- **Eigener Container:** Mit Compose läuft der Agent im Container \`agent\` (Profil \`agent\` in \`COMPOSE_PROFILES\` aufnehmen), ohne die Daten, die Datenbank und die \`.env\` von Docs. Docs startet dort nur die festen Befehle (Ausführen, Installieren, Anmelden, Abmelden, Status); mit eingeschalteten Werkzeugen erreicht der Agent Docs nur mit einem kurzlebigen Token. Ohne Compose (zum Ausprobieren, Windows) läuft er im Docs-Prozess neben dessen Daten – die Einstellungsseite sagt das.
- Dienste außerhalb deines Netzes laufen erst, wenn du bestätigst, dass Dokumentinhalte dorthin gehen.
## KI-Werkzeuge auf diesem Rechner (Desktop-App)

Das eigene Docs der Desktop-App bringt keine KI-Modelle mit: Zur Wahl stehen die äußeren Anbieter, ein eigener Dienst (ein selbst betriebenes Ollama oder LM Studio, als *eigener Dienst*) und die Agenten mit deinem Abo – die Compose-Dienste werden dort nicht angeboten.

Mit der [Desktop-App](/help/desktop) in der Betriebsart *Nur dieser Rechner* erreichen lokale KI-Werkzeuge Docs über MCP unter \`http://127.0.0.1:<Port>/mcp\` mit einem Schlüssel. Die App zeigt Adresse, Schlüssel und fertige Einstellungen für Claude Code (\`claude mcp add …\`), Claude Desktop und andere MCP-Clients unter *Dieser Rechner › KI-Werkzeuge verbinden*; **Token erneuern** sperrt den alten Schlüssel aus. Der Schlüssel öffnet jedes Dokument dieses Docs – bewahre ihn wie ein Passwort auf.

Die Agenten mit deinem Abo (Claude Code, Codex, OpenCode) laufen in dieser Betriebsart in Docs und brauchen **Node.js** auf dem Rechner; die App bringt es nicht mit. Fehlt es, sagt das [Einstellungen › KI](/settings/ai) – installiere es von [nodejs.org](https://nodejs.org/).
`,"./de/backup.md":`# Sicherung

Eine Sicherung ist ein **lesbarer Ordner**, den man auch ohne Docs öffnen kann:

\`\`\`
2026-12-11_023000_full/
├─ index.html          Suche, Schlagworte, Jahre – im Browser öffnen
├─ index.csv           eine Zeile je Dokument
├─ docs.json           alle Angaben (für Wiederherstellen und Import woanders)
├─ files/<Bereich>/<Jahr>/<Datum>_<Titel>.pdf   die Originale, bitgleich
├─ database/           Kopie der Datenbank (nur SQLite)
├─ checksums.sha256    Prüfsummen: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

Alles unter [Einstellungen › Sicherung](/settings/backup) (Administratoren).

## Geplante Sicherungen

- **Rhythmus:** täglich, wöchentlich oder monatlich zu einer Uhrzeit. Verpasste Termine (Docs war aus) werden beim nächsten Start nachgeholt.
- **Komplett oder differenziell:** Komplett enthält jede Sicherung alle Dateien. Differenziell gibt es jede Woche oder jeden Monat eine Vollsicherung, dazwischen nur, was dazukam (\`..._diff\`, verweist auf die Vollsicherung daneben).
- **Rollierend:** die neuesten N Vollsicherungen bleiben mit ihren differenziellen; ältere fallen weg. Sicherungen von Hand werden nie gelöscht.

## Wohin

- **Sicherungsordner:** in Compose ein eigenes Volume (\`DOCS_BACKUP_PATH\`), am besten auf einer anderen Platte oder einer NAS-Freigabe.
- **WebDAV:** Nextcloud, ownCloud, die meisten NAS – Adresse des Ordners, Benutzer, Passwort.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP und viele mehr. Einrichten mit \`docker compose exec docs rclone config\`, dann \`remote:ordner\` eintragen. Für fremde Clouds ein **crypt**-Remote nehmen: die Dateien werden verschlüsselt, bevor sie das Haus verlassen.
- „Ziel prüfen“ testet, ob das Ziel erreichbar und beschreibbar ist.

## Datenintegrität

Vor jeder Sicherung liest Docs jedes Original neu und vergleicht es mit der Prüfsumme, die seit dem Speichern vorliegt; dazu die Kette des Protokolls und die neuesten Sicherungen. Optional läuft das zusätzlich im eigenen Rhythmus.

- Findet die Prüfung etwas, läuft die Sicherung trotzdem (alles Intakte wird gesichert, Beschädigtes ist in \`docs.json\` vermerkt), aber **ältere Sicherungen werden nicht gelöscht**, bis alles wieder stimmt.
- Funde und fehlgeschlagene Sicherungen gehen an die Administratoren über ihre [Erinnerungs-Kanäle](/settings/reminders).

## Wiederherstellen

- **In der App:** „Wiederherstellen“ neben einem Satz holt jedes Dokument zurück, das hier fehlt – mit denselben IDs, Schlagworten, Text und Papierkorb-Stand. Nichts wird überschrieben oder gelöscht.
- **Ganz auf einen Stand zurück** (alles ersetzen): Docs stoppen, Daten-Volume leeren, dann \`docker compose run --rm docs python -m app.backup restore /backups/<satz>\`. Mit SQLite wird die Datenbankkopie genommen, mit PostgreSQL wird aus \`docs.json\` neu aufgebaut. Bei einem differenziellen Satz den differenziellen nennen; die Vollsicherung muss daneben liegen.
- **Woanders hin:** \`docs.json\` und \`SPEC.md\` beschreiben alles, was ein anderes Programm (oder eine KI) zum Übernehmen braucht.
`,"./de/desktop.md":`# Desktop-App

Die Desktop-App für **Windows, Linux und macOS** zeigt Docs im eigenen Fenster und ergänzt, was ein Browser nicht kann: einen **beobachteten Ordner**, **Senden an › Docs**, den **Scanner** und ein Symbol im **Infobereich**. Sie arbeitet in einer von zwei Betriebsarten, gewählt beim ersten Start:

- **Mit einem Docs-Server verbinden:** Docs läuft auf einem Server, einem NAS oder in deiner Firma; die App ist ein Client. Wähle das, wenn Docs schon irgendwo eingerichtet ist oder mehrere Personen es nutzen.
- **Nur dieser Rechner:** Die App startet ihr eigenes Docs im Hintergrund – kein Server, kein Docker, keine Anmeldung. Die Dokumente bleiben in deinem Benutzerordner. Wähle das zum Ausprobieren oder wenn nur du Docs auf diesem PC nutzt. Siehe [Auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).

## Profile

Jedes Benutzerkonto des Rechners hat eigene Einstellungen. Teilen sich mehrere Personen ein Konto, legt ihr je Person ein **Profil** an: jedes mit eigener Docs-Adresse, eigener Verbindung (Anmeldung) und eigenem beobachtetem Ordner. Profile wechselst du im Fenster und im Infobereich; eine Datei aus dem Ordner eines Profils geht nur in das Docs dieser Person.

## Verbinden

Bei einem Server-Profil öffnet die App Docs; melde dich wie gewohnt an. Docs fragt dann **Desktop-App verbinden?** und zeigt einen Code – die App zeigt denselben. Nach **Verbinden** bekommt die App einen eigenen Schlüssel: Sie darf **nur Dateien in deinen persönlichen Bereich legen**, sonst nichts (nicht lesen, nicht suchen). Unter [Einstellungen](/settings) › *Desktop-App* siehst du deine verbundenen Apps und entfernst eine mit **Trennen**; *Überall abmelden* und das Zurücksetzen des Passworts beenden sie ebenfalls. Der Schlüssel liegt im Schlüsselbund des Systems.

Mit einem vorgeschalteten Anmeldedienst (Authelia) kommen nur die Upload-Pfade der App ohne dessen Anmeldung durch; Docs prüft den Schlüssel selbst. Bei Authentik \`^/api/v1/device/(claim|me|upload|disconnect)$\` als Pfade ohne Anmeldung eintragen.

## Beobachteter Ordner

Jedes Profil schlägt \`Dokumente/Docs/<Name>\` vor; du kannst einen anderen wählen. Neue Dateien darin gehen zu Docs, **Unterordner werden Schlagwörter**. Danach wandert eine Datei in den Unterordner **Gesendet** (in der Sprache, die beim Anlegen galt); abgelehnte Dateien nach **Docs-abgelehnt**. Eine Datei, die noch geschrieben wird, wird erst genommen, wenn sie sich nicht mehr ändert. **Ohne Verbindung** warten die Dateien einfach und gehen später hoch. Im Infobereich pausierst du die beobachteten Ordner.

## Senden an und Öffnen mit

- **Windows:** Dateien mit rechts anklicken › **Senden an › Docs** oder *Öffnen mit › Docs*.
- **Linux:** *Öffnen mit › Docs* im Dateimanager.
- **Kommandozeile:** \`docs-desktop --send datei1.pdf datei2.jpg\`.

Die Dateien gehen an das Profil mit der Markierung *für „Senden an“ und Scanner*; die Originale bleiben, wo sie sind.

## Scanner

- **Windows:** WIA – die Scanner fast aller Hersteller. Scanner wählen, eine oder mehrere Seiten scannen (auch aus dem Einzug); sie werden **ein PDF**. TWAIN gibt es nicht: WIA deckt dieselben Geräte ab.
- **Linux, macOS:** mit dem Programm \`scanimage\` (Paket *sane-utils*, unter macOS *sane-backends* aus Homebrew) eine Seite je Klick. Ohne es ist Scannen aus.

Vorhandene PDFs werden nie verändert; ein Scan wird zu einem neuen PDF, ohne die Bilder neu zu komprimieren.

## Nur dieser Rechner

Docs läuft unter \`http://127.0.0.1:<Port>\` und antwortet nur diesem Rechner. Andere Konten und Programme des Rechners bekommen nichts ohne den Schlüssel, den die App in deinem Schlüsselbund aufbewahrt.

- **Lokaler Port:** standardmäßig 8765 (oder der nächste freie). Ändern in der App unter *Dieser Rechner*; ist der Port beim Start belegt, sagt die App das und bietet einen freien an.
- **Texterkennung:** Deutsch und Englisch kommen unter Windows mit der App; weitere Sprachen unter [Einstellungen](/settings) › Verwaltung › *Sprachen der Texterkennung*. Unter Linux und macOS Tesseract installieren (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **KI:** Die App bringt keine KI-Modelle mit. Vorschläge, Fragen, KI-Texterkennung schwieriger Scans und semantische Suche nutzen einen Anbieter, den du unter [Einstellungen › KI](/settings/ai) wählst – Claude, OpenAI, Mistral, Gemini, OpenRouter oder einen eigenen Dienst (etwa ein selbst betriebenes Ollama oder LM Studio) – oder die Agenten mit deinem Abo. Dokumentinhalte gehen erst an einen äußeren Dienst, wenn du das bestätigst. Ohne KI funktioniert alles mit Regeln und Lernen.
- **KI-Werkzeuge** auf diesem Rechner (Claude Code, Claude Desktop, andere MCP-Clients): siehe [KI](/help/ai).
- Protokolle: *Dieser Rechner › Protokolle öffnen*. Endet Docs unerwartet, startet die App es neu.

## Auf einen Server umziehen

Zwischen beiden Betriebsarten wird nichts abgeglichen. So ziehst du um:

1. Im Docs der App: [Einstellungen › Sicherung](/settings/backup) – einen Sicherungssatz erstellen.
2. Docs auf dem Server einrichten und den Sicherungssatz dort wiederherstellen ([Sicherung](/help/backup)).
3. In der App: ein Profil **Mit einem Docs-Server verbinden** hinzufügen, dann das Profil *Dieser Rechner* entfernen (seine Daten bleiben in deinem Benutzerordner, bis du sie löschst).

## Installieren

Installer für Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`, AppImage) und macOS (\`.dmg\`, Apple Silicon und Intel) gibt es auf der Release-Seite. Sie sind noch nicht signiert: Windows SmartScreen fragt einmal (*Weitere Informationen › Trotzdem ausführen*); unter macOS die App beim ersten Mal mit Rechtsklick › **Öffnen** starten (oder *Systemeinstellungen › Datenschutz & Sicherheit › Dennoch öffnen*).
`,"./de/documents.md":`# Suchen, Filtern, Fragen

[Dokumente](/documents) zeigt zuerst deine **Ansichten** als Kacheln: ab Werk *Zu erledigen, Unbezahlt, Zuletzt abgelegt, Steuer dieses Jahr, Verträge und Versicherungen, Kontoauszüge, Papier-Originale, Papierkorb* – dazu eigene.

- **Suche** oben: Wörter, Bedeutung oder beides. Klingt die Eingabe wie eine Frage, antwortet die KI über den Treffern mit Quellen [1], [2].
- **Filter** links (Telefon: Knopf „Filter“): Status, Schlagwort-Gruppen, Kommunikationspartner, Arten, Kartons. Mehrere Filter kombinieren sich.
- **Als Ansicht speichern** macht aus Suche und Filtern eine neue Kachel. Kacheln lassen sich ordnen und ausblenden („Ansichten bearbeiten“).
- **Als ZIP ausgeben** lädt die Originale aller Treffer der aktuellen Suche, Filter oder Ansicht als ZIP mit einer Liste (CSV). Über 5.000 Dokumenten (\`DOCS_EXPORT_MAX\`) enthält die Datei die ersten, und Docs sagt es.
- Lange Listen laden stückweise: **Mehr laden** am Ende.
`,"./de/filing.md":`# Schlagworte, Partner, Arten

Ordnung entsteht nur über Kennzeichnungen. Ein Dokument steht unter **jedem** seiner Schlagworte.

- **Schlagworte** mit Gruppen (z. B. *Bereich*: Haus, Auto, Versicherung) und **Status** (zu erledigen, erledigt, wichtig, unbezahlt, bezahlt, Steuer).
- **Kommunikationspartner** (HDI, Sparkasse …) und **Dokumentarten** (Rechnung, Vertrag …).
- Jede Kennzeichnung hat eine **Zuordnungsregel**: gelernt (automatisch), Wörter, exakt oder regulärer Ausdruck. Daraus kommen die Vorschläge.
- Bearbeiten, zusammenführen, löschen: [Einstellungen › Ablage](/settings/filing). Mit mehreren Personen ändern nur Administratoren gemeinsame Kennzeichnungen; alle nutzen sie.
`,"./de/import.md":`# Import aus Paperless-ngx und Papra

Unter [Einstellungen › Import](/settings/import) (Administratoren) holst du Dokumente aus Paperless-ngx, Papra oder einer Docs-Sicherung – mit Schlagworten, Partnern, Arten, Text, ASN, Notizen und eigenen Feldern. Dateien bleiben bitgleich, der vorhandene Text wird übernommen (keine zweite Texterkennung). Was schon da ist, wird übersprungen: ein zweiter Lauf holt nur Neues. Importierte Dokumente gelten als abgelegt; Abläufe laufen für sie nicht an.

Erst **Prüfen** (zählt, was drin ist), dann **Import starten**. Der Import läuft im Hintergrund und lässt sich anhalten.

## Paperless-ngx: Export (empfohlen)

1. In Paperless exportieren: \`docker compose exec webserver document_exporter ../export\` (ohne \`--passphrase\`; \`--zip\` geht auch).
2. In der \`.env\` von Docs: \`PAPERLESS_IMPORT_DIR=/pfad/zu/paperless/export\` – Docs sieht den Ordner schreibgeschützt unter \`/import/paperless\`.
3. Import › Paperless-ngx: Export, Ordner wählen, Prüfen, Starten.

Übernommen werden Titel, Inhalt, Datum, Partner, Art, Schlagworte samt Zuordnungsregel und Farbe, ASN, Notizen und eigene Felder. Dokumente mit dem Posteingangs-Schlagwort von Paperless landen auf dem Stapel. Papierkorb nur, wenn angehakt.

## Paperless-ngx: API

Adresse und API-Token (Paperless: Profil › API-Auth-Token). Das Token gilt nur für den Lauf und wird nicht gespeichert. Gut, wenn Paperless auf einem anderen Rechner läuft.

## Papra: Datenordner

Papra hat keinen eigenen Export; Docs liest seinen Datenordner direkt:

1. In der \`.env\` von Docs: \`PAPRA_IMPORT_DIR=/pfad/zu/papra/app-data\` (der Ordner mit \`db/\` und \`documents/\`).
2. Import › Papra: Datenordner, Prüfen, Starten.

Dateien, die Papra verschlüsselt ablegt, gehen nur über die API.

## Papra: API

Adresse und API-Schlüssel mit den Rechten \`organizations:read\`, \`documents:read\` und \`tags:read\` (Papra: Einstellungen › API-Schlüssel). Alle Organisationen des Kontos werden übernommen.

## Docs-Sicherung

Ein Sicherungssatz unter \`/import\` oder im Sicherungsordner – etwa beim Umzug von einer Installation in eine andere oder beim Zusammenführen.
`,"./de/install.md":`# App aufs Telefon

Docs ist eine Web-App (PWA): im Browser öffnen und **Zum Startbildschirm** wählen. Installieren geht nur über **https** – zuhause Caddys Adresse mit dessen Stammzertifikat auf dem Telefon, siehe [Von außen erreichbar](/help/reach).

- **Zuhause:** die Adresse im Heimnetz öffnen und installieren; Scans unterwegs warten auf dem Telefon.
- **Unterwegs** mit VPN, oder über Authelia, wenn die App im Internet steht: volle App überall.
- **Einwurf-App:** dein Einwurf-Link als eigene App – nur scannen und senden.
- Am Telefon: unten Stapel, Dokumente, Scannen, Aufgaben und **Mehr** (Verträge & Konten, Einstellungen, Hilfe, **Dateien hochladen** und die wartenden Scans, wenn es welche gibt).
- **Wartende Scans:** Scans, die Docs noch nicht erreicht haben, stehen mit Grund unter [Scannen](/scan); ihre Zahl steht in der Leiste an Scannen. Jeden einzeln erneut senden, als PDF sichern oder löschen.

## Auf dem Server

Der Docs-Container läuft als Benutzer 10001. Ordner des Rechners, in die er schreibt – der Scanner-Ordner (\`./consume\`) und der Sicherungsordner (\`./backups\`) – müssen diesem Benutzer gehören, sonst scheitern Sicherungen und „nach Übernahme verschieben“. Einmal, im Docs-Ordner:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Eine NAS-Freigabe mit \`uid=10001\` einhängen. Import-Ordner müssen nur lesbar sein.
## Desktop-App

Für Windows, Linux und macOS gibt es außerdem eine [Desktop-App](/help/desktop) mit beobachtetem Ordner, *Senden an › Docs*, Scanner und Symbol im Infobereich. Beim ersten Start wählst du:

- **Mit einem Docs-Server verbinden** – Docs läuft auf einem Server oder NAS (diese Seite); die App ist ein Client. Für mehrere Personen und Zugriff von überall.
- **Nur dieser Rechner** – die App startet ihr eigenes Docs, ohne Server, Docker oder Anmeldung. Zum Ausprobieren oder für eine Person an einem PC. Texterkennung mit Tesseract; KI nur über einen Anbieter deiner Wahl oder deinen Abo-Agenten – keine KI-Modelle auf dem PC. Später kannst du mit einem Sicherungssatz [auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).
`,"./de/languages.md":"# Sprachen\n\nDocs spricht Englisch, Deutsch, Französisch, Spanisch, Italienisch, Chinesisch und Japanisch. Die Sprache stellst du unter [Einstellungen › Allgemein](/settings) um; ohne Wahl folgt Docs dem Browser.\n\n## Eine Sprache hinzufügen\n\nJede Sprache ist eine Datei mit allen Texten und ein Ordner mit der Hilfe:\n\n- `frontend/src/locales/<code>.json` – `en.json` kopieren, die Werte übersetzen, die Schlüssel lassen. Fehlende Texte erscheinen auf Englisch.\n- `frontend/src/help/<code>/<thema>.md` – eine Datei je Hilfethema, die erste Zeile `# Titel` ist der Titel. Fehlende Themen erscheinen auf Englisch.\n- `npm run check-i18n` prüft Schlüssel, Platzhalter und Pluralformen; mit `--strict` sind auch fehlende Texte ein Fehler.\n\nDie neue Sprache erscheint von selbst im Menü und wird erst geladen, wenn jemand sie wählt.\n\n## Platzhalter und Mehrzahl\n\n- `{0}`, `{1}` setzt das Programm ein; sie müssen bleiben.\n- Die Mehrzahl folgt den Regeln der Sprache: `{0, plural, one {# Seite} other {# Seiten}}`. Sprachen mit mehr Formen ergänzen `few`, `many` …; Sprachen ohne Mehrzahl (Chinesisch, Japanisch) brauchen nur `other`. `#` ist die Zahl.\n- Datum, Beträge und Größen formatiert der Browser passend zur Sprache – da ist nichts zu übersetzen.\n","./de/mail.md":`# Mail an Docs, Einwurf-Link

**Mail-Adressen:** Schick Dokumente an \`schlagwort1+schlagwort2+name@docs.example.com\`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.

- Nur Absender, die für dich eingetragen sind, werden angenommen.
- **Die Absenderprüfung ist einfach:** Docs vergleicht nur die Absenderadresse, die in der Mail steht (From), ohne SPF oder DKIM. Diese Adresse lässt sich leicht fälschen – wer deine Docs-Adresse und einen deiner erlaubten Absender kennt, kann Dokumente auf deinen Stapel legen. Sie kommen als ungeprüfte Dokumente an und ändern nie vorhandene, aber prüfe unerwartete Post, bevor du danach handelst (etwa eine Rechnung bezahlst), und gib die Adresse nicht weiter. Ein Sammelpostfach per IMAP bringt die Spam- und Fälschungsfilter deines Mail-Anbieters mit.
- **Unbekannte Person** in der Adresse (auch nach Tippfehler-Toleranz): gehört der Absender genau einer Person, geht die Mail zu ihr; bei Docs für eine Person an diese; sonst wird sie abgewiesen und protokolliert – sie landet nie bei jemand anderem.
- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*, Port 25).

**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Einwurf-Port offen ist; er braucht keine Anmeldung, der persönliche Code im Link ist der Schlüssel – gib den Link also nicht weiter. Auf dem Telefon „Zum Startbildschirm“ wählen. Einmal mit Verbindung geöffnet, öffnet sich der Link auch ohne Netz; Scans warten dann auf dem Telefon. **Neuer Link** unter [Einstellungen › Quellen](/settings/sources) erzeugt einen neuen – der alte gilt sofort nicht mehr.

## Postfächer und Ordner

- **Postfächer** (IMAP): jede Person trägt ihre eigenen unter [Einstellungen › Quellen](/settings/sources) ein. Verschlüsselung SSL/TLS (Port 993) oder STARTTLS (143); *Keine* nur im Heimnetz, weil das Passwort dann lesbar übertragen wird. Docs öffnet nur den genannten Ordner und markiert abgeholte Mails auf Wunsch mit einem Schlagwort.
- **Ordner** (Administratoren): eine in den Container eingehängte Scanner-Freigabe (z. B. \`/consume\`) oder ein Cloud-Ordner per WebDAV. Neue Dateien landen auf dem Stapel; danach behält, verschiebt oder löscht Docs sie, wie eingestellt.
- Ändern sich Adresse oder Benutzer eines Postfachs oder Ordners, das Passwort erneut eingeben – es geht nie ungefragt an einen anderen Server.

## Adressen im Heimnetz

Postfächer, Cloud-Ordner, Webhooks, ntfy und Importe erreichen Adressen im Internet. Adressen im Heimnetz (NAS, eigener Mailserver) bleiben gesperrt, bis ein Administrator sie unter [Einstellungen › Quellen](/settings/sources) › **Adressen im Heimnetz** einträgt: Hostnamen, Adressen oder ganze Netze, durch Kommas getrennt (z. B. \`nas.home.arpa, 192.168.178.0/24\`). \`DOCS_ALLOW_INTERNAL_HOSTS\` in der \`.env\` ergänzt die Liste.

## Eigene Adressen und erlaubte Absender

Unter [Einstellungen › Quellen](/settings/sources) pflegt jede Person zwei Listen (Administratoren können die aller bearbeiten):

- **Eigene Mailadressen** – die Adressen, von denen du schreibst (z. B. \`anna@gmx.de\`, \`anna.schmidt@gmail.com\`). Jede gehört nur einer Person; Docs lehnt eine Adresse ab, die schon jemand anderem gehört. Sie sagen Docs, wer eine Mail weiterleitet.
- **Erlaubte Absender** – andere, deren Mails für dich ankommen dürfen, etwa \`rechnung@stadtwerke.de\` oder eine ganze Domain als \`@stadtwerke.de\`. Mehrere Personen dürfen denselben Absender eintragen.

## Adresse des gemeinsamen Eingangs

Mails an \`eingang@docs.example.com\` (oder \`inbox@…\`; die Namen legen Administratoren fest) gehen in den [gemeinsamen Eingang](/help/scan): der Brief im Anhang bestimmt den Empfänger wie beim zentralen Scanner – sicher geht direkt zum Empfänger, unsicher wartet. Nur eingetragene Absender werden angenommen.

## Weiterleiten mit @name und #schlagwort

Wenn du eine Mail von einer **deiner eigenen Adressen** weiterleitest, schreib \`@name\` und \`#schlagwort\` in den **Betreff** oder in die **ersten Zeilen** der Mail (über dem weitergeleiteten Teil):

- Betreff \`Fwd: Stromrechnung @kristian #steuer\` – geht in Kristians Bereich mit dem Schlagwort *Steuer*.
- \`@haushalt\` – in die Entität Haushalt; \`#auto #versicherung\` – zwei Schlagworte.

\`@name\` ist ein Zugangsname, ein Name oder eine Entität (kleine Tippfehler werden verziehen) und wirkt nur für einen Bereich, in den du **schreiben** darfst (deinen eigenen, eine Entität, in der du schreibst, oder einen persönlichen Bereich, den jemand dir oder deiner Gruppe freigegeben hat). Unklar, unbekannt oder nicht erlaubt: die Mail wartet im gemeinsamen Eingang (ohne ihn wird sie abgelehnt) – sie landet nie bei der falschen Person. Markierungen anderer Absender werden ignoriert. Docs entfernt die Markierungen aus Titel und Notiz. Sie wirken an jeder Adresse, auch in einem einfachen Postfach per IMAP (dort bleibt die Mail bei einem abgelehnten \`@name\` im Bereich des Postfachs).

- **GMX / WEB.DE:** *Weiterleiten*, \`@name #schlagwort\` ans Ende des Betreffs, an deine Docs-Adresse senden.
- **Gmail:** *Weiterleiten*, \`@name #schlagwort\` in die erste Zeile über „---------- Forwarded message ---------“ schreiben.
- **Outlook / Apple Mail / Thunderbird:** genauso – im Betreff oder in der ersten Zeile.
`,"./de/paper.md":`# Papier-Originale (ASN, Kartons)

Papier, das du aufhebst, bekommt eine **Archivnummer (ASN)** und liegt streng in Nummernfolge – die Ordnung nach Thema steckt in Docs.

- Etikett „ASN 00123“ vor dem Scannen auf die erste Seite: Docs liest die Nummer. Oder am Dokument **Papier aufheben** – Docs vergibt die nächste Nummer.
- **Kartons:** ein Karton (wie fileee), nach Jahren, nach Art oder eigene Regeln (z. B. Schlagwort Auto → Karton Auto).
- **Etiketten** als PDF für gängige Bögen, **Vernichtungsdatum** mit Erinnerung.
- Einstellungen: [Ablage › Papier](/settings/filing).
`,"./de/people.md":`# Personen, Bereiche, Administration

Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Einstellungen: [Allgemein](/settings).

## Anmeldung

- **Ohne Anmeldung** (\`DOCS_AUTH=none\`, Vorlage \`examples/single.env\`): Docs läuft für eine Person, nur auf diesem Rechner.
- **Mit Anmeldung** (\`DOCS_AUTH=local\`): jede Person hat Benutzername und Passwort (mindestens 10 Zeichen) und meldet sich an der Anmeldekarte von Docs an. Den ersten Administrator legen \`DOCS_ADMIN_LOGIN\` und \`DOCS_ADMIN_PASSWORD\` in der \`.env\` an (einmalig; danach das Passwort in Docs ändern). Angemeldet wird nur über **https** ([Von außen erreichbar](/help/reach)).
- **Aus dem Internet** (\`DOCS_AUTH_PROXY=authelia\`): dieselben Konten melden sich auf Authelias Seite an, mit zweitem Faktor. Mit \`external\` (z. B. Authentik) kommen die Personen aus diesem Dienst.
- Nach einigen falschen Passwörtern für einen Benutzernamen von einer Adresse (oder vielen von einer Adresse) wartet jeder weitere Versuch von dort länger, bis zu 15 Minuten; von einer anderen Adresse geht das Konto weiter, so kann es niemand sperren. Das überdauert einen Neustart.

## Passwort und Sitzungen

- **Neue Person:** ein Administrator legt sie unter [Einstellungen › Personen](/settings/people) mit Name, Zugangsname und E-Mail an. Ein dort vergebenes Passwort ist ein Einmal-Passwort: die Person wählt bei der ersten Anmeldung ihr eigenes. Ohne Passwort über **Passwort zurücksetzen** ein Einmal-Passwort erzeugen.
- **Ein Passwort setzen** für jemand anderen verlangt dein eigenes Passwort. Mit Authelia braucht jede Person eine Mail-Adresse.
- **Eigenes Passwort ändern:** [Einstellungen › Allgemein](/settings) › Passwort ändern. Deine anderen Geräte werden abgemeldet.
- **Abmelden** beendet diese Sitzung; **Überall abmelden** beendet die Sitzungen auf allen deinen Geräten (z. B. nach dem Verlust eines Telefons). Über Authelia angemeldet, meldet Abmelden dich auch dort ab.
- **Abmelden mit wartenden Scans:** Docs fragt vorher – jetzt senden, für dich behalten (sie gehen erst hoch, wenn du dich wieder anmeldest, nie unter einem anderen Konto) oder löschen. Das Gerät vergisst außerdem deinen Einwurf-Link und den angefangenen Scan.
- **Vergessen:** ein Administrator wählt bei der Person unter [Einstellungen › Personen](/settings/people) **Passwort zurücksetzen** und bestätigt mit dem eigenen Passwort. Docs zeigt einmal ein **Einmalpasswort** – persönlich weitergeben. Die Sitzungen der Person enden; bei der nächsten Anmeldung setzt sie zuerst ein neues Passwort.
- **Kein Administrator kommt mehr hinein:** auf dem Server \`docker compose exec docs python -m app.auth set-password <login>\`.
- Ein Zurücksetzen per Mail gibt es nicht.

## Administration

Administratoren sehen in den Einstellungen die Gruppe **Administration**: [Personen](/settings/people) (anlegen, Administrator, aktiv, Passwort zurücksetzen), [KI](/settings/ai), [Sicherung](/settings/backup), [Import](/settings/import), [Quarantäne](/settings/quarantine) und **Bankleitzahlen**. Sie bekommen die Meldungen zu Sicherung und Integrität. Mindestens ein aktiver Administrator bleibt immer.

Bei mehr als einer Person legen nur Administratoren gemeinsame **Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe** an, ändern und löschen sie; alle nutzen sie. Das Protokoll zeigt jeder Person nur Einträge zu Dokumenten und Bereichen, die sie lesen darf.

## Gruppen

Gruppen machen Zugriffe bei vielen Personen leichter zu organisieren: Unter [Einstellungen › Personen](/settings/people) › **Gruppen** legt ein Administrator eine Gruppe an (Name, Beschreibung), nimmt Personen auf oder heraus und gibt der Gruppe **Lese-** oder **Schreibrecht** auf Entitäten. Jedes Mitglied bekommt diesen Zugriff; hat jemand zusätzlich ein eigenes Recht, zählt das höhere. Wer aus einer Gruppe genommen wird (oder wenn die Gruppe gelöscht wird), verliert den Zugriff sofort – Listen, Suche, Fragen, Zahlen, Export und der Agent folgen sofort.

- Einen **persönlichen Bereich** gibt nur sein Eigentümer für eine Gruppe frei: [Einstellungen › Allgemein](/settings) › der Bereich › *Für eine Gruppe freigeben*.
- **Anmeldedienst davor:** Mit \`DOCS_AUTH_PROXY=external\` (z. B. Authentik) kann eine Gruppe *Mitglieder vom Anmeldedienst übernehmen*: wer dort in der gleichnamigen Gruppe ist, ist in Docs Mitglied, geprüft bei jeder Anmeldung. Mit \`authelia\` ist Docs maßgeblich und schreibt die Gruppennamen in Authelias Benutzerdatei (nutzbar in Authelias Zugriffsregeln).
`,"./de/reach.md":"# Von außen erreichbar\n\n![Zugriffswege: Ports und Adressen, Reverse Proxy, Anmeldedienst, Docs, Dienste, Cloud-Dienste](/help/architecture.png)\n\nGrundsatz: **so wenig wie möglich offen.** Jeder Port wird nur auf der Adresse veröffentlicht, die in der `.env` dafür steht. Docker geht an der Firewall des Rechners vorbei (ufw-Regeln greifen nicht), deshalb ist diese Adresse die eigentliche Grenze – für die App nie `0.0.0.0`.\n\n| Variante | Offen nach außen | Unterwegs |\n|---|---|---|\n| `single.env` | nichts | – |\n| `team-lan.env` | nichts | VPN |\n| `team-full.env` | 443 Einwurf, 25 Mail | VPN; Scans, Mail |\n| `exposed-caddy.env` | 443 App mit Authelia | überall |\n| `exposed-npm.env` | 443 App mit Authelia | überall |\n\n## Im Heimnetz (Caddy)\n\nDocs meldet nur über **https** an; über reines http zum Server antwortet es „https erforderlich“. Caddy (Profil `caddy`) gibt dem Heimnetz eine eigene Adresse:\n\n1. In der `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` und `DOCS_LAN_BIND=` die Adresse dieses Rechners im Heimnetz (`hostname -I`, z. B. `192.168.178.20`).\n2. Im DNS des Routers (oder in der hosts-Datei jedes Geräts): `docs.home.arpa` → diese Adresse.\n3. `https://docs.home.arpa:8443` öffnen. Das Zertifikat stammt von Caddys eigener Zertifizierungsstelle; ihr Stammzertifikat einmal auf jedem Gerät installieren. Holen mit `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Einstellungen › Sicherheit › Zertifikat installieren › CA-Zertifikat*; iPhone: Datei öffnen, Profil installieren, dann unter *Allgemein › Info › Zertifikatsvertrauenseinstellungen* einschalten; Windows und macOS: als vertrauenswürdige Stammzertifizierungsstelle importieren.\n\nDiese Seite hat einen eigenen Port (8443), der nur auf der LAN-Adresse veröffentlicht wird. Sie verlässt sich nicht auf die Adresse des Aufrufers: hinter rootless Docker, Docker Desktop, Podman oder IPv6 kann jede Verbindung so aussehen, als käme sie aus dem Heimnetz.\n\nNur in einem Netz, dem du ganz vertraust: `DOCS_INSECURE_COOKIE=1` erlaubt die Anmeldung über reines `http://<rechner>:8090` – Passwort und Sitzung sind dann unterwegs lesbar.\n\n## Unterwegs mit VPN\n\nDas VPN richtest du selbst ein, Docs braucht dafür nichts:\n\n- **Fritzbox / Router mit WireGuard:** in der Fritzbox „VPN (WireGuard)“, Telefon per QR-Code verbinden. Das Telefon kann das VPN automatisch einschalten, sobald es nicht im WLAN ist.\n- **Tailscale oder Headscale:** auf Telefon und Docker-Rechner. Die Heimnetz-Seite lauscht nur auf der LAN-Adresse: den Rechner das Heimnetz als Subnetz-Route anbieten lassen oder `DOCS_LAN_BIND` auf seine Tailscale-Adresse setzen.\n\nIst Docs nicht erreichbar (VPN aus, kein Netz), öffnet die App trotzdem und fragt nach dem VPN. Scans warten auf dem Gerät; ist der Einwurf öffentlich (`DOCS_INTAKE_URL`), versucht die App sie auch über deinen persönlichen Einwurf-Link, und der Hinweis sagt erst dann, dass sie dort ankommen, wenn einer angekommen ist.\n\n## Nur den Einwurf öffentlich\n\nDer Einwurf-Port nimmt Scans und Dateien mit persönlichem Code an und zeigt nichts:\n\n1. In der `.env`: Profile `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.deine-domain.de`, `DOCS_INBOX_TOKEN=` (lang, zufällig), `DOCS_INTAKE_URL=https://in.deine-domain.de`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Im DNS: `in.deine-domain.de` → deine öffentliche Adresse; im Router Ports 80 und 443 an den Docker-Rechner.\n3. Caddy holt das Zertifikat selbst. Deinen persönlichen Link findest du unter [Einstellungen › Quellen](/settings/sources).\n\nDer Einwurf-Port selbst bleibt auf `127.0.0.1` (`DOCS_INTAKE_BIND`); nur Caddy erreicht ihn. Er steht nie hinter dem Anmeldedienst – der persönliche Code ist der Schlüssel.\n\n## Die ganze App im Internet (Authelia)\n\nNur mit einem Anmeldedienst davor: **Authelia** (Profil `authelia`) verlangt Passwort **und** zweiten Faktor (Authenticator-App oder Passkey), bevor irgendetwas von Docs erreichbar ist. Zuhause bleibt die Anmeldekarte von Docs – dasselbe Konto, dasselbe Passwort.\n\n1. Ausgangspunkt `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, die Hosts `DOCS_APP_HOST` (die App) und `DOCS_AUTH_HOST` (Authelias Seite) unter einer Domain `DOCS_AUTH_DOMAIN`, dazu `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS für beide Hosts → deine öffentliche Adresse; im Router Ports 80 und 443 an den Rechner. Dann `docker compose up -d`; Authelias Schlüssel entstehen von selbst.\n3. Die Adresse der App öffnen, auf Authelias Seite als Administrator anmelden und den zweiten Faktor einrichten. Authelia schickt einen Bestätigungscode: per Mail, wenn `DOCS_AUTH_SMTP_*` gesetzt ist, sonst in eine Datei – den allerersten liest du auf dem Server mit `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nOhne Anmeldedienst (`DOCS_FORWARD_AUTH=off`) lehnt die öffentliche Seite jede Anfrage ab. Tunnel über fremde Dienste (z. B. Cloudflare) sind nicht vorgesehen: sie brechen die Verschlüsselung auf.\n\n**Zwei Dinge schützen den Zugang:**\n\n- `DOCS_PROXY_SECRET` (erzeugen mit `openssl rand -hex 32`): Nur der Anmeldeschritt von Caddy oder NPM schickt es an Docs, und Docs übernimmt eine Person vom Proxy nur zusammen damit. Ein Proxy-Host ohne den Authelia-Schnipsel zeigt dann die Login-Karte, statt jemandes Konto herauszugeben. Ohne das Geheimnis startet Docs in diesem Aufbau nicht.\n- Eine eigene Domain für Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` mit dem Portal unter `auth.docs.example.com`. Jede Seite unter der Cookie-Domain bekommt Authelias Anmelde-Cookie – also nicht `example.com`, wenn dort noch anderes läuft.\n\n**Wie lange eine Anmeldung gilt:** `DOCS_AUTH_INACTIVITY` (Standard 1h ohne Anfrage), `DOCS_AUTH_EXPIRATION` (höchstens 12h), `DOCS_AUTH_REMEMBER_ME` (3d mit „angemeldet bleiben“; `-1` schaltet es ab). Ist eine Anmeldung abgelaufen, geht die installierte App von selbst auf Authelias Seite und kehrt danach auf die Seite zurück, auf der sie war.\n\n**Links mit eigenem Schlüssel:** Das Kalender-Abo (`/calendar/…`) und die Knöpfe in Erinnerungen (`/act/…`) kommen an Authelia vorbei, damit der Kalender am Telefon die Fristen auch von unterwegs abrufen kann. Docs signiert diese Links, und sie laufen ab; wer einen hat, kann ihn benutzen – den Kalender-Link unter [Einstellungen › Erinnerungen](/settings/reminders) erneuern, wenn er in falsche Hände geraten ist. Einige Wochen bevor der Kalender-Link endet, erinnert Docs daran.\n\n## Personen mit Authelia\n\nNiemand bearbeitet Dateien: Docs verwaltet die Personen und schreibt Authelias Benutzerliste selbst.\n\n- **Erster Administrator:** aus der `.env` beim ersten Start.\n- **Anlegen, abschalten, zum Administrator machen:** [Einstellungen › Personen](/settings/people), wie immer. Abgeschaltet heißt: keine Anmeldung mehr, weder an der Anmeldekarte noch über Authelia; offene Sitzungen enden.\n- **Passwort:** ein Passwort für beide Wege. Eine Änderung oder ein Zurücksetzen durch einen Administrator (Einmalpasswort) gilt für beide zugleich.\n- **Zweiter Faktor:** jede Person richtet ihn auf Authelias Seite ein (Link unter [Einstellungen › Allgemein](/settings)). Ohne Mail finden Administratoren die Codes unter Einstellungen › Personen › **Anmelde-Nachrichten** und geben sie persönlich weiter.\n- **In Docs:** Bereiche, Entitäten, Mitgliedschaften, Administratoren. **Bei Authelia:** der zweite Faktor und die Anmeldung von außen.\n- **Mail-Adresse:** für jede Person nötig, weil Authelia die Codes für den zweiten Faktor dorthin schickt.\n- **Zurücksetzen, Abschalten, „Überall abmelden“:** Docs beendet auch die Authelia-Sitzungen, die es gesehen hat. Grenze: Authelia sagt Docs nicht, wann sich eine Sitzung angemeldet hat; Docs richtet sich danach, wann es sie zuerst gesehen hat. Eine Sitzung, die vorher nie bei Docs war, und ihre Nutzung bei anderen Seiten unter derselben Cookie-Domain gelten, bis Authelia sie beendet – „angemeldet bleiben“ also kurz halten.\n- **Andere Dienste:** Authentik (wie in der Werkbank) mit `DOCS_AUTH_PROXY=external` und `DOCS_FORWARD_AUTH=authentik` – dann werden die Personen in Authentik verwaltet, und Docs übernimmt jede Person bei ihrem ersten Besuch. Ein Benutzerverzeichnis mit Weboberfläche wie LLDAP (eigener Container) kann hinter Authelia oder Authentik stehen.\n\n## Nginx Proxy Manager\n\nProfil `npm` (Vorlage `exposed-npm.env`), Verwaltung im Browser unter `http://127.0.0.1:81` auf dem Rechner (von anderswo: `ssh -L 81:127.0.0.1:81 <rechner>`). Die erste Anmeldung `admin@example.com` / `changeme` ist öffentlich bekannt – E-Mail und Passwort sofort ändern. Dann drei Proxy Hosts, jeweils mit „Request a new SSL Certificate“, „Force SSL“ und „HSTS“, und unter *Advanced* der Text der Datei aus dem Ordner `npm/`:\n\n| Host | Weiter an | Advanced |\n|---|---|---|\n| App | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| Einwurf | `intake`, 8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` schickt auch `DOCS_PROXY_SECRET` mit (`authelia-init` schreibt es für NPM aus der `.env`). Auf jedem Proxy-Host zu `docs`, der über Authelia läuft, verwenden; ein Host ohne ihn kann keine Person nennen.\n\nNPM bedient jeden Host auf seinem öffentlichen Port 443; ein Heimnetz-Host dort wäre also auch aus dem Internet erreichbar. Zuhause die Authelia-Adresse nutzen oder Caddy nehmen, das das Heimnetz auf einem eigenen Port bedient.\n\n## Teilen vom Telefon\n\n- **Android:** die installierte App steht im Teilen-Menü; geteilte Dateien landen auf dem Stapel. Du musst angemeldet sein; sonst bittet Docs, dich anzumelden und noch einmal zu teilen.\n- **iPhone:** Apple lässt Web-Apps nicht ins Teilen-Menü. Ein Kurzbefehl hilft: in der App *Kurzbefehle* einen anlegen, „Im Share-Sheet anzeigen“ einschalten (Dateien, Bilder, PDFs), Aktion *Inhalte von URL abrufen*: URL = dein Einwurf-Link + `/capture`, Methode *POST*, Anfragetext *Formular*, Feld `pdf` vom Typ *Datei* = *Kurzbefehleingabe*. Dann steht „Docs“ im Teilen-Menü – auch ohne VPN.\n","./de/reminders.md":`# Erinnerungen

Unter [Einstellungen › Erinnerungen](/settings/reminders) legst du fest, wo dich Erinnerungen erreichen: E-Mail, Push aufs Telefon, Telegram, WhatsApp, ntfy, Webhook. Dazu ein **Kalender-Abo** für das Telefon mit allen offenen Fälligkeiten und Vertragsfristen.

- Bei Telegram, WhatsApp, ntfy und Webhook gehen Nachrichten über fremde Server; ab Werk deshalb **kurz** (ohne Titel, Betrag, Namen).
- Bei Bereichen mit mehreren Personen bekommen alle mit Schreibrecht die Erinnerung, jede über ihre Kanäle.
- Eine fehlgeschlagene geplante Sicherung erreicht auf diesem Weg auch die Administratoren.
- Die Kalender-Adresse ist der Schlüssel zu diesen Terminen: für dich behalten. Sie gilt ein Jahr (die Seite zeigt, bis wann); **Neue Kalender-Adresse** erzeugt jederzeit eine neue, die alte gilt dann sofort nicht mehr.
`,"./de/scan.md":`# Scannen mit Telefon und PC

Unter [Scannen](/scan) fotografierst du Papier; Docs erkennt die Ecken, entzerrt und schneidet zu. Den Rahmen kannst du mit der Lupe nachziehen, dazu Filter (Farbe, Grau, Schwarzweiß). Mehrere Seiten werden ein PDF.

- **Foto aufnehmen** öffnet die Kamera des Telefons (in eingebetteten Ansichten manchmal die Galerie).
- **Live-Kamera** zeigt das Kamerabild direkt in der Seite und bleibt für mehrere Seiten offen.
- **Am PC:** Fotos ins Feld ziehen oder die Webcam nutzen.
- Ohne Verbindung warten Scans auf dem Gerät und werden später hochgeladen. Lehnt Docs einen ab (zu groß, Link nicht mehr gültig …), bleibt er mit Grund unter **Wartende Scans** auf dieser Seite: erneut senden, als PDF sichern oder löschen.
- Die Originalfotos werden neben dem PDF aufbewahrt; Metadaten (EXIF) nur, wenn eingestellt.

## Zentraler Scanner: gemeinsamer Eingang

Ein Administrator markiert unter [Einstellungen › Quellen](/settings/sources) einen Quellordner als **gemeinsamen Eingang** (z. B. den Ordner, in den der Büroscanner schreibt). Docs liest den **Empfänger** aus der Anschrift jedes Briefs und vergleicht ihn mit den bekannten Personen und Entitäten und mit den Schreibweisen, die es schon gelernt hat.

- **Sicher** (ein Name passt eindeutig, kein anderer): das Dokument geht direkt in den Bereich dieser Person oder Entität; niemand sonst sieht es.
- **Unsicher:** es wartet im **[gemeinsamen Eingang](/shared-inbox)**. Ein Klick auf *An …* ordnet es zu (mit Rückgängig); Docs lernt, wie dieser Empfänger geschrieben wird (z. B. „Familie S.“), und schickt solche Briefe beim nächsten Mal selbst dorthin.
- **Falscher Empfänger:** am Dokument schickt *Falscher Empfänger* es zurück in den gemeinsamen Eingang; solche Briefe warten danach immer dort.
- Wer den gemeinsamen Eingang sieht, ist einstellbar: **nur Administratoren** (Voreinstellung) oder **alle Mitglieder**. Sonst sieht niemand seine Dokumente.

## Persönlicher Einwurf-Ordner

Mit **Persönliche Einwurf-Ordner** (Administratoren, [Einstellungen › Quellen](/settings/sources)) legt Docs \`/consume/personal/<login>/\` für jede aktive Person an. Was dort landet – z. B. von einem Scanner-Profil „Scan an Anna“ –, kommt in den persönlichen Bereich dieser Person; Unterordner werden Schlagworte (\`Steuer/2026/beleg.pdf\` bekommt *Steuer* und *2026*). Deinen Ordner zeigt [Einstellungen › Allgemein](/settings). Verknüpfungen im Ordner werden abgelehnt, der Pfad ist nicht wählbar, und der Ordner einer gesperrten Person wird nicht gelesen.
`,"./de/security.md":`# Sicherheit

## Dateien von außen

- **Prüfung beim Eingang:** der Inhalt muss zum Dateinamen passen; PDFs mit JavaScript, Aktionen beim Öffnen, eingebetteten Dateien oder Formularen, die Daten senden, Office-Dateien mit Makros und Archive mit Programmen kommen in die Quarantäne statt auf den Stapel.
- **Sandbox (optional):** prüft und liest jede Datei von außen in einem eigenen Container ohne Internet, ohne Datenbank und Speicher. Antwortet sie nicht, kommt die Datei in die Quarantäne.
- **Quarantäne:** Dateien, die gefährlich aussehen oder nicht geprüft werden konnten, werden beiseitegelegt statt abgelegt. Administratoren sehen sie unter [Einstellungen › Quarantäne](/settings/quarantine) mit Grund und Herkunft und **geben sie frei** (sie werden ein Dokument auf dem Stapel) oder **verwerfen** sie. Ein KI-Agent darf eine Freigabe nur vorschlagen; eine Person bestätigt sie unter [Aufgaben](/tasks).
- **Virenscanner (optional):** ClamAV neben der Sandbox, ohne Internet; ein eigener Helfer holt die Signaturen.
- **Mail:** erlaubte Absender werden nur an der Absenderadresse (From) erkannt, ohne SPF oder DKIM – siehe [Mail](/help/mail).

## Anmeldung und Sitzungen

- Passwörter liegen als scrypt-Hash vor; angemeldet wird nur über https; das Sitzungs-Cookie ist HttpOnly und SameSite=Strict.
- Vom vorgeschalteten Anmeldedienst (Authelia, Authentik) übernimmt Docs die Person nur bei Anfragen, die über Caddy oder Nginx Proxy Manager dieses Stacks kommen (oder von einer Adresse in \`DOCS_TRUSTED_PROXIES\`); dieselben Kopfzeilen von anderswo werden ignoriert.
- Docs übernimmt diese Person nur zusammen mit dem gemeinsamen Geheimnis \`DOCS_PROXY_SECRET\`, das nur der Anmeldeschritt von Caddy oder NPM schickt; ein Proxy-Host ohne es bekommt die Login-Karte. Nach einem Zurücksetzen des Passworts, dem Abschalten oder „Überall abmelden“ lehnt Docs auch die Sitzungen des Anmeldedienstes ab, die es vorher gesehen hat.
- Falsche Passwörter zählen je Login **und** Adresse, so kann niemand anderes ein Konto sperren; höchstens zwei Passwortprüfungen laufen gleichzeitig.
- Sitzungen liegen auf dem Server: Abmelden (oder überall abmelden) beendet sie sofort, ein Passwortwechsel beendet alle anderen Sitzungen, das Abschalten einer Person ihre.
- Falsche Passwörter bremsen: nach einigen wartet jeder weitere Versuch länger, bis zu 15 Minuten.
- Teilen an Docs (\`/share\`) und die API-Dokumentation (\`/docs\`) brauchen eine angemeldete Person.
- Mit mehreren Personen ändern nur Administratoren gemeinsame Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe; das Protokoll zeigt jeder Person nur, was sie lesen darf.
- Aus dem Internet verlangt Authelia Passwort und zweiten Faktor, bevor Docs erreichbar ist ([Von außen erreichbar](/help/reach)).

## Erreichbarkeit

- Jeder Port wird nur auf seiner eigenen Adresse veröffentlicht; Docker geht an der Firewall des Rechners vorbei, deshalb ist diese Adresse die eigentliche Grenze.
- **Heimnetz:** Caddys eigener Port auf der LAN-Adresse. **Unterwegs:** ein VPN oder die App hinter Authelia. **Nur der Einwurf:** Scans mit persönlichem Code, nichts zu sehen.

## In den Containern

- Docs, Sandbox, Einwurf-Port und Mail-Empfänger: schreibgeschütztes Dateisystem, keine zusätzlichen Rechte, Benutzer 10001, ein größenbegrenztes \`/tmp\`, Grenzen für Speicher und Prozesse.
- Caddy, Authelia, die Sprachmodelle und der KI-Leser laufen ebenfalls schreibgeschützt ohne Rechte; KI-Leser und Virenscanner haben kein Internet.
- Nginx Proxy Manager braucht root; seine erste Anmeldung ist öffentlich bekannt – sofort ändern.

Originale werden nie verändert; jede Änderung steht im Protokoll (mit Prüfsummenkette).
`,"./de/stack.md":`# Stapel und Ablegen

Der Stapel ist der Eingang: jedes neue Dokument, noch nicht abgelegt. Docs liest den Text (Textebene, sonst Texterkennung) und schlägt Titel, Datum, Betrag, Fälligkeit, Kommunikationspartner, Art und Schlagworte vor. Bei jedem Vorschlag steht, ob er **im Text gefunden** wurde oder **zu prüfen** ist.

## Entscheiden

- Wenn die Karte oder die Seite den Fokus hat (nicht beim Tippen in einem Feld): **→** oder **↵** übernimmt die Vorschläge und legt ab, **←** legt das Dokument nach hinten (später), **Entf** wirft es in den Papierkorb.
- **Z** (oder Strg/⌘+Z) macht die letzte Entscheidung rückgängig; das Dokument liegt dann wieder oben.
- Ziffern **1–9** übernehmen einzelne Schlagwort-Vorschläge.
- Beim Ablegen werden nur sicher gefundene Angaben übernommen; Vorschläge mit „bitte prüfen“ bleiben offen, bis du sie übernimmst.
- Am Telefon die Karte mit dem Finger wischen: nach rechts = ablegen, nach links = später. Der Papierkorb ist der Knopf auf der Karte; mit der Maus wird nicht gewischt.

## Angaben ändern

Ein Tippen auf eine Angabe (Betrag, Fälligkeit, Art, Partner …) übernimmt den Vorschlag; ein zweites Tippen oder der Stift ✎ öffnet sie zum Bearbeiten. ↵ oder Verlassen des Feldes speichert, Esc bricht ab. Geänderte Werte tragen „✎ von dir“.

## Große Ansicht

Ein Klick auf die Vorschau zeigt das Dokument groß in der App, mit allen Seiten und Zoom; von dort lässt es sich auch in einem neuen Tab öffnen oder herunterladen.

## Am Telefon und in schmalen Fenstern

Das Dokument füllt die Karte, die Angaben schweben durchscheinend darüber. Der Griff oben am Feld klappt sie auf Titel und Knöpfe zusammen, wenn du mehr vom Dokument sehen willst.

Unbekannte Wörter werden nie still angelegt; neue Schlagworte entstehen nur, wenn du sie übernimmst.
`,"./de/start.md":`# Erste Schritte

Docs ist deine Ablage für Papier und Dateien. Alles Neue landet zuerst auf dem **Stapel**; dort prüfst du die Vorschläge und legst ab. Gefunden wird über **Suche, Schlagworte und Ansichten** – Ordner gibt es nicht.

- **Hineinbringen:** Hochladen-Knopf, Dateien ins Fenster ziehen, scannen mit dem Telefon, Mail an deine Adresse, Postfach, Netzwerkordner oder Import aus Paperless-ngx oder Papra.
- **Ablegen:** auf dem [Stapel](/) Vorschläge übernehmen (Taste ↵) oder korrigieren.
- **Finden:** oben suchen – auch als Frage („Wann endet die Autoversicherung?“) – oder eine Ansicht unter [Dokumente](/documents) öffnen.
- **Erledigen:** [Aufgaben](/tasks) zeigt, was zu tun ist (z. B. unbezahlte Rechnungen mit Fälligkeit).
`,"./de/workflows.md":`# Abläufe und Aufgaben

Abläufe sind ein Werkzeugkasten: **Wenn** etwas passiert **und** Bedingungen passen, **dann** laufen Aktionen. Eingestellt unter [Einstellungen › Abläufe](/settings/workflows); mit mehreren Personen ändern Administratoren gemeinsame Abläufe.

- **Auslöser:** Dokument geht ein, wird abgelegt, Schlagwort gesetzt, Datum rückt näher, Rhythmus (täglich, wöchentlich, monatlich), Knopf.
- **Aktionen:** Schlagworte setzen oder entfernen, Feld setzen (z. B. heute, heute+14, Vorschlag), erinnern, ins Protokoll.
- **Knöpfe** (z. B. „Bezahlt“) erscheinen an jedem Dokument, auf das ihre Bedingungen passen – auch als Link in Erinnerungen.
- Vorlagen ab Werk: *Rechnung erkennen, Erinnern vor Fälligkeit, Bezahlt*, ausgeschaltet *Unbearbeitete Dokumente* und *Papier vernichten*.
`,"./en/accounts.md":`# Contracts & accounts

Under [Contracts & accounts](/accounts) Docs collects what belongs to a contract: **account, loan, pension, insurance, savings**.

- **Documents:** everything that mentions the contract number or IBAN belongs to it automatically; others can be linked by hand.
- **History:** values from the documents – balance per statement, expected pension per annual statement, remaining debt per annual loan statement, surrender value. Nothing is calculated; values from text are **proposals** (hollow dot in the chart), balances from statement files are confirmed at once.
- **Deadlines:** notice date and end of contract go to the phone calendar and become reminders.

## Accounts

Accounts are contracts of the kind "account". Their value is the **last known balance** from a statement. Bookings come from **statement files** (CAMT.053/052, MT940, CSV from online banking). Docs never connects to a bank.

- After an import Docs proposes which booking belongs to which open invoice (amount and currency, invoice number, payment reference, IBAN, name, date). **Only proposals:** you confirm, then the invoice is paid.
- "Without document" lists bookings that lack a receipt; link one or mark "needs no document".
- **Transfer:** tick open invoices, check them, create a **pain.001** file and upload it to your online banking. SEPA files are **euro only**.
- **QR code** next to every open invoice for the banking app: the **GiroCode** for euro payments, the **Swiss QR-bill** for CHF or EUR to a Swiss or Liechtenstein IBAN (payee address and QR or RF reference are entered once at the invoice). **Read QR code** takes a QR-bill or GiroCode printed on the scanned invoice into the payment box.
- **IBAN check** for all IBAN countries, offline: length, structure and check digits; for 13 countries (e.g. France, Italy, Spain, Belgium, Poland) also the check digit of the account number. Bank name and BIC come from the built-in bank directory (Germany, Austria, Switzerland, France, Italy, Spain, the Netherlands, Belgium, the UK and more). For German IBANs an administrator can upload the Bundesbank bank code file (TXT from bundesbank.de) under [Settings › Bank codes](/settings/bank-codes); it wins and adds the place. Docs also checks your history and warns when a known correspondent suddenly has a new IBAN. The real payee check is done by your bank.

## Currencies

Every account and contract has a **currency** (EUR, CHF, GBP, …). Amounts are shown with their currency in your language's format. Bookings keep the currency of the statement.

## CSV from any bank

Every bank writes its CSV differently. Docs recognises common layouts from Germany, Austria, Switzerland, France, the Netherlands, Italy and Spain. For an unknown layout it shows the first rows and asks once which column is the date, the amount (or debit and credit), the name, IBAN, purpose and reference, how dates and amounts are written, the delimiter and the header line. Docs **remembers the columns per account**; "Forget CSV columns" if the bank changes its export.

## Country and tax year

Under [Settings](/settings) › Country you set where you file your taxes (without a setting Docs takes it from your language). The views "Tax last year" and "Tax this year" follow its **tax year**: United Kingdom from 6 April, Australia from 1 July, New Zealand, India and Hong Kong from 1 April, South Africa from 1 March, everywhere else the calendar year.
`,"./en/ai.md":`# AI and agent (subscription)

Under [Settings › AI](/settings/ai) you choose a service per job: **suggestions, questions, text recognition, semantic search**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service.
- **Agent (subscription):** Claude Code, Codex or OpenCode with your subscription instead of an API key. Install and sign in right in the settings (terminal with a clickable link). The agent gets no shell and no files; with Docs' tools it works as the person asking, sees only what they may see, and changes are only proposals. A subscription is personal.
- **Its own container:** with Compose the agent runs in the container \`agent\` (add the profile \`agent\` to \`COMPOSE_PROFILES\`), without Docs' data, database or \`.env\`. Docs starts only the fixed commands there (run, install, sign in, sign out, status); with Docs' tools on, the agent reaches them only with a short-lived token. Without Compose (trying it out, Windows) it runs inside Docs, next to its data – the settings page says so.
- Services outside your network only run after you confirm that document contents go there.
## AI tools on this computer (desktop app)

The desktop app's own Docs brings no AI models: the choices are the outside providers, your own service (an Ollama or LM Studio you run yourself, as *own service*) and the agents with your subscription – the Compose services are not offered there.

With the [desktop app](/help/desktop) in the mode *Only this computer*, local AI tools reach Docs through MCP at \`http://127.0.0.1:<port>/mcp\` with a key. The app shows the address, the key and ready-made settings for Claude Code (\`claude mcp add …\`), Claude Desktop and other MCP clients under *This computer › Connect AI tools*; **Renew token** locks out the old key. The key opens every document of this Docs – keep it like a password.

The agents with your subscription (Claude Code, Codex, OpenCode) run inside Docs in this mode and need **Node.js** on the computer; the app does not bring it. If it is missing, [Settings › AI](/settings/ai) says so – install it from [nodejs.org](https://nodejs.org/).
`,"./en/backup.md":`# Backup

A backup is a **readable folder** that opens without Docs:

\`\`\`
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

Everything is under [Settings › Backup](/settings/backup) (administrators).

## Scheduled backups

- **Rhythm:** daily, weekly or monthly at a time. Slots missed while Docs was off run at the next start.
- **Full or differential:** with full, every backup holds every file. Differential makes a full backup every week or month and in between only what was added (\`..._diff\`, pointing to the full backup next to it).
- **Rolling:** the newest N full backups stay with their differential ones; older ones are removed. Backups made by hand are never removed.

## Where to

- **Backup folder:** its own volume in Compose (\`DOCS_BACKUP_PATH\`), best on another disk or a NAS share.
- **WebDAV:** Nextcloud, ownCloud, most NAS – the folder's address, user, password.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP and many more. Set it up with \`docker compose exec docs rclone config\`, then enter \`remote:folder\`. For other providers' clouds use a **crypt** remote: files are encrypted before they leave the house.
- "Check target" tests that the target can be reached and written.

## Data integrity

Before every backup Docs reads every original again and compares it with the checksum kept since it was stored; the audit log's chain and the newest backups are checked too. Optionally this also runs on its own rhythm.

- If the check finds something, the backup still runs (everything intact is saved, damaged files are listed in \`docs.json\`), but **older backups are not removed** until everything is fine again.
- Findings and failed backups reach the administrators over their [reminder channels](/settings/reminders).

## Restoring

- **In the app:** "Restore" next to a set brings back every document that is missing here – same ids, tags, text and trash state. Nothing is overwritten or removed.
- **Back to a state completely** (replace everything): stop Docs, empty the data volume, then \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. With SQLite the database copy is used; with PostgreSQL everything is rebuilt from \`docs.json\`. For a differential set name the differential set; its full set must lie next to it.
- **Somewhere else:** \`docs.json\` and \`SPEC.md\` describe everything another program (or an AI) needs to take the documents over.
`,"./en/desktop.md":`# Desktop app

The desktop app for **Windows, Linux and macOS** shows Docs in its own window and adds what a browser cannot: a **watched folder**, **Send to › Docs**, the **scanner** and an icon in the **tray**. It works in one of two modes, chosen at the first start:

- **Connect to a Docs server:** Docs runs on a server, a NAS or in your company; the app is a client. Choose this when Docs is already set up somewhere or several people use it.
- **Only this computer:** the app starts its own Docs in the background – no server, no Docker, no sign-in. The documents stay in your user folder. Choose this to try Docs or when only you use it on this PC. See [Move to a server](/help/desktop#move-to-a-server).

## Profiles

Every account of the computer has its own settings. On a computer shared under one account, add a **profile** per person: each has its own Docs address, its own connection (sign-in) and its own watched folder. Profiles are switched in the window and in the tray; a file of one profile's folder only ever goes to that person's Docs.

## Connecting

For a server profile the app opens Docs; sign in as usual. Docs then asks **Connect the desktop app?** and shows a code – the app shows the same one. After **Connect** the app gets its own key: it may **only put files into your personal space**, nothing else (no reading, no searching). Under [Settings](/settings) › *Desktop app* you see your connected apps and remove one with **Disconnect**; *Sign out everywhere* and a password reset end them too. The key is kept in the system's keychain.

With a sign-in service (Authelia) in front, only the app's upload paths pass it; Docs checks the key itself. With Authentik, add \`^/api/v1/device/(claim|me|upload|disconnect)$\` as unauthenticated paths.

## Watched folder

Each profile suggests \`Documents/Docs/<name>\`; you can choose another one. New files there go to Docs, **sub-folders become tags**. Afterwards a file moves to the sub-folder **Gesendet** (or *Sent*, in the language of that moment); refused files move to **Docs-abgelehnt**. A file still being written is taken only when it stopped changing. **Offline** the files simply wait and go up later. The tray pauses the watched folders.

## Send to and Open with

- **Windows:** right-click files › **Send to › Docs**, or *Open with › Docs*.
- **Linux:** *Open with › Docs* in the file manager.
- **Command line:** \`docs-desktop --send file1.pdf file2.jpg\`.

The files go to the profile marked *used for Send to and the scanner*; the originals stay where they are.

## Scanner

- **Windows:** WIA – the scanners of nearly every maker. Choose the scanner, scan one or more pages (also from the feeder); they become **one PDF**. TWAIN is not offered: WIA covers the same devices.
- **Linux, macOS:** with the program \`scanimage\` (package *sane-utils*, on macOS *sane-backends* from Homebrew) one page per click. Without it, scanning is off.

Existing PDFs are never changed; a scan is made into a new PDF without recompressing the pictures.

## Only this computer

Docs runs at \`http://127.0.0.1:<port>\` and only answers this computer. Other accounts and programs of the computer get nothing without the key the app keeps in your keychain.

- **Local port:** default 8765 (or the next free one). Change it in the app under *This computer*; if the port is taken at start, the app says so and offers a free one.
- **Text recognition:** German and English come with the app on Windows; further languages under [Settings](/settings) › Administration › *Text recognition languages*. On Linux and macOS install Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **AI:** no AI models come with the app. Suggestions, questions, AI text recognition of difficult scans and semantic search use a provider you choose under [Settings › AI](/settings/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service (for example an Ollama or LM Studio you run yourself) – or the agents with your subscription. Document contents go to an outside service only after you confirm it. Without AI everything works with rules and learning.
- **AI tools** on this computer (Claude Code, Claude Desktop, other MCP clients): see [AI](/help/ai).
- Logs: *This computer › Open logs*. If Docs stops unexpectedly, the app starts it again.

## Move to a server

There is no synchronisation between the two modes. To move:

1. In the app's Docs: [Settings › Backup](/settings/backup) – create a backup set.
2. Set up Docs on the server and restore the backup set there ([Backup](/help/backup)).
3. In the app: add a profile **Connect to a Docs server**, then remove the *This computer* profile (its data stays in your user folder until you delete it).

## Installing

Installers for Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`, AppImage) and macOS (\`.dmg\`, Apple silicon and Intel) come from the release page. They are not signed yet: Windows SmartScreen asks once (*More info › Run anyway*); on macOS open the app the first time with right-click › **Open** (or *System Settings › Privacy & Security › Open anyway*).
`,"./en/documents.md":`# Search, filter, ask

[Documents](/documents) first shows your **views** as tiles: out of the box *To do, Unpaid, Recently filed, Tax this year, Contracts and insurance, Bank statements, Paper originals, Trash* – plus your own.

- **Search** at the top: words, meaning or both. If the input sounds like a question, the AI answers above the hits with sources [1], [2].
- **Filters** on the left (phone: the "Filters" button): status, tag groups, correspondents, types, boxes. Several filters combine.
- **Save as view** turns search and filters into a new tile. Tiles can be ordered and hidden ("Edit views").
- **Export ZIP** downloads the originals of every hit of the current search, filters or view as a ZIP with a list (CSV). Above 5,000 documents (\`DOCS_EXPORT_MAX\`) the file holds the first ones and Docs says so.
- Long lists load piece by piece: **Load more** at the end.
`,"./en/filing.md":`# Tags, correspondents, types

Order comes only from labels. A document is found under **each** of its tags.

- **Tags** with groups (for example *Area*: house, car, insurance) and **status** (to do, done, important, unpaid, paid, tax).
- **Correspondents** (HDI, Sparkasse …) and **document types** (invoice, contract …).
- Every label has a **matching rule**: learned (automatic), words, exact phrase or regular expression. The suggestions come from these.
- Edit, merge, delete: [Settings › Filing](/settings/filing). With several people only administrators change shared labels; everyone uses them.
`,"./en/import.md":`# Import from Paperless-ngx and Papra

Under [Settings › Import](/settings/import) (administrators) you bring documents over from Paperless-ngx, Papra or a Docs backup – with tags, correspondents, types, text, ASN, notes and own fields. Files stay bit for bit, the existing text is taken over (no second text recognition). What is already here is skipped, so a second run only adds what is new. Imported documents count as filed; workflows do not fire for them.

First **Check** (counts what is there), then **Start import**. The import runs in the background and can be stopped.

## Paperless-ngx: export (recommended)

1. Export in Paperless: \`docker compose exec webserver document_exporter ../export\` (without \`--passphrase\`; \`--zip\` works too).
2. In Docs' \`.env\`: \`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\` – Docs sees the folder read-only as \`/import/paperless\`.
3. Import › Paperless-ngx: export, choose the folder, Check, Start.

Taken over: title, content, date, correspondent, type, tags with their matching rule and colour, ASN, notes and custom fields. Documents with Paperless' inbox tag land on the stack. The trash only when ticked.

## Paperless-ngx: API

The address and an API token (Paperless: profile › API auth token). The token is used for this run only and not stored. Good when Paperless runs on another machine.

## Papra: data folder

Papra has no export of its own; Docs reads its data folder directly:

1. In Docs' \`.env\`: \`PAPRA_IMPORT_DIR=/path/to/papra/app-data\` (the folder with \`db/\` and \`documents/\`).
2. Import › Papra: data folder, Check, Start.

Files that Papra keeps encrypted only come over the API.

## Papra: API

The address and an API key with the permissions \`organizations:read\`, \`documents:read\` and \`tags:read\` (Papra: settings › API keys). All organisations of the account are taken over.

## Docs backup

A backup set under \`/import\` or in the backup folder – for moving from one installation to another or merging two.
`,"./en/install.md":`# App on the phone

Docs is a web app (PWA): open it in the browser and choose **Add to home screen**. Installing needs **https** – at home Caddy's address with its root certificate on the phone, see [Reachable from outside](/help/reach).

- **At home:** open the address in the home network and install; scans on the road wait on the phone.
- **On the road** with a VPN, or through Authelia when the app is on the internet: the full app everywhere.
- **Intake app:** your intake link as its own app – only scan and send.
- On the phone: at the bottom Stack, Documents, Scan, Tasks and **More** (contracts & accounts, settings, help, **Upload files**, and the waiting scans when there are any).
- **Waiting scans:** scans that have not reached Docs yet are listed on [Scan](/scan) with the reason; their number shows on Scan in the bar. Try again, save as PDF or delete each one.

## On the server

The Docs container runs as user 10001. Folders of the machine that it writes into – the scanner folder (\`./consume\`) and the backup folder (\`./backups\`) – must belong to that user, or backups and "move after taking" fail. Once, in the Docs folder:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Mount a NAS share with \`uid=10001\`. Import folders only need to be readable.
## Desktop app

For Windows, Linux and macOS there is also a [desktop app](/help/desktop) with watched folder, *Send to › Docs*, scanner and tray icon. At its first start you choose:

- **Connect to a Docs server** – Docs runs on a server or NAS (this page); the app is a client. For several people and access from everywhere.
- **Only this computer** – the app starts its own Docs, without server, Docker or sign-in. For trying it out or one person on one PC. Text recognition with Tesseract; AI only through a provider you choose or your subscription agent – no AI models on the PC. Later you can [move to a server](/help/desktop#move-to-a-server) with a backup set.
`,"./en/languages.md":"# Languages\n\nDocs speaks English, German, French, Spanish, Italian, Chinese and Japanese. Change the language under [Settings › General](/settings); without a choice Docs follows the browser.\n\n## Adding a language\n\nEvery language is one file with all texts and one folder with the help:\n\n- `frontend/src/locales/<code>.json` – copy `en.json`, translate the values, keep the keys. Missing texts are shown in English.\n- `frontend/src/help/<code>/<topic>.md` – one file per help topic, the first line `# Title` is the title. Missing topics are shown in English.\n- `npm run check-i18n` checks keys, placeholders and plural forms; `--strict` also fails on missing texts.\n\nThe new language appears in the menu by itself and is loaded only when someone chooses it.\n\n## Placeholders and plurals\n\n- `{0}`, `{1}` are filled in by the program and must stay.\n- Plurals follow the rules of the language: `{0, plural, one {# page} other {# pages}}`. Languages with more forms add `few`, `many` …; languages without plural (Chinese, Japanese) only need `other`. `#` is the number.\n- Dates, amounts and sizes are formatted by the browser for the language – nothing to translate.\n","./en/mail.md":`# Mail to Docs, intake link

**Mail-in addresses:** send documents to \`tag1+tag2+name@docs.example.com\`. The parts become tags (typing errors are recognised), the last part can be a person, a part can also be a space (for example household). Unknown words are only suggested.

- Only senders registered for you are accepted.
- **The sender check is simple:** Docs compares only the sender address written in the mail (From), without SPF or DKIM. That address is easy to fake – anyone who knows your Docs address and one of your allowed senders can put documents on your stack. They arrive as unchecked documents and never change existing ones, but check unexpected mail before you act on it (paying an invoice, for example), and keep the address to yourself. A catch-all mailbox over IMAP adds your mail provider's spam and forgery filters.
- **Unknown person** in the address (even allowing for typos): if the sender belongs to exactly one person, the mail goes to them; in a one-person Docs to that person; otherwise it is refused and logged – it never lands with someone else.
- Two ways: a catch-all mailbox over IMAP – no open port – or Docs' own mail receiver (Compose profile *mx*, port 25).

**Intake link:** your personal link opens the **intake app** – scanning with straightening and uploading, nothing else. Ideal on the road when only the intake port is open; it needs no sign-in, the personal code in the link is the key, so keep the link to yourself. On the phone choose "Add to home screen". Once opened with a connection, the link also opens without network; scans then wait on the phone. **New link** under [Settings › Sources](/settings/sources) makes a new one – the old one stops working at once.

## Mailboxes and folders

- **Mailboxes** (IMAP): every person adds their own under [Settings › Sources](/settings/sources). Encryption SSL/TLS (port 993) or STARTTLS (143); *None* only in the home network, since the password then travels readable. Docs opens only the folder you name and, if you wish, tags fetched mails.
- **Folders** (administrators): a scanner share mounted into the container (for example \`/consume\`) or a cloud folder over WebDAV. New files land on the stack; afterwards Docs keeps, moves or deletes them, as set.
- If the address or the user of a mailbox or folder changes, enter the password again – it never goes to another server unasked.

## Addresses in the home network

Mailboxes, cloud folders, webhooks, ntfy and imports reach addresses on the internet. Addresses in the home network (NAS, your own mail server) are closed until an administrator lists them under [Settings › Sources](/settings/sources) › **Addresses in the home network**: host names, addresses or whole networks, separated by commas (for example \`nas.home.arpa, 192.168.178.0/24\`). \`DOCS_ALLOW_INTERNAL_HOSTS\` in \`.env\` adds to the list.

## Own addresses and allowed senders

Under [Settings › Sources](/settings/sources) every person keeps two lists (administrators can edit everyone's):

- **Own mail addresses** – the addresses you write from (for example \`anna@gmx.de\`, \`anna.schmidt@gmail.com\`). Each belongs to one person only; Docs refuses an address that is already someone else's. They tell Docs who forwards a mail.
- **Allowed senders** – others whose mail may come in for you, such as \`rechnung@stadtwerke.de\` or a whole domain as \`@stadtwerke.de\`. Several people may list the same sender.

## Shared inbox address

Mail to \`eingang@docs.example.com\` (or \`inbox@…\`; administrators set the names) goes to the [shared inbox](/help/scan): the letter in the attachment decides the recipient, like a scan from the central scanner – sure goes straight to the recipient, unsure waits. Only listed senders are accepted.

## Forwarding with @name and #tag

When you forward a mail from one of **your own addresses**, write \`@name\` and \`#tag\` into the **subject** or the **first lines** of the mail (above the forwarded part):

- Subject \`Fwd: Stromrechnung @kristian #steuer\` – goes to Kristian's space with the tag *Steuer*.
- \`@haushalt\` – into the household entity; \`#auto #versicherung\` – two tags.

\`@name\` is a login, a name or an entity (small typos are forgiven) and works only for a space you may **write** to (your own, an entity you write in, or a personal space someone opened to you or your group). Unclear, unknown or not allowed: the mail waits in the shared inbox (without one it is refused) – it never lands with the wrong person. Markers from other senders are ignored. Docs removes the markers from the title and the note. They work at every address, also in a plain mailbox fetched over IMAP (there a refused \`@name\` keeps the mail in the mailbox's space).

- **GMX / WEB.DE:** *Weiterleiten*, add \`@name #tag\` at the end of the subject, send to your Docs address.
- **Gmail:** *Forward*, write \`@name #tag\` in the first line above "---------- Forwarded message ---------".
- **Outlook / Apple Mail / Thunderbird:** the same – in the subject or the first line.
`,"./en/paper.md":`# Paper originals (ASN, boxes)

Paper you keep gets an **archive serial number (ASN)** and is kept strictly in number order – the order by topic lives in Docs.

- Put a label "ASN 00123" on the first page before scanning: Docs reads the number. Or press **Keep paper** on a document – Docs gives the next number.
- **Boxes:** one box (like fileee), by year, by type or your own rules (for example tag Car → box Car).
- **Labels** as PDF for common sheets, a **destroy date** with a reminder.
- Settings: [Filing › Paper](/settings/filing).
`,"./en/people.md":`# People, spaces, administration

Every person has a **personal space**; **entities** (household, company) have members. Each space can be shared to read or to write, and every document belongs to one space. Settings: [General](/settings).

## Sign-in

- **Without sign-in** (\`DOCS_AUTH=none\`, setup \`examples/single.env\`): Docs runs for one person, on this machine only.
- **With sign-in** (\`DOCS_AUTH=local\`): every person has a login and a password (at least 10 characters) and signs in on Docs' login card. \`DOCS_ADMIN_LOGIN\` and \`DOCS_ADMIN_PASSWORD\` in \`.env\` create the first administrator (once; change the password in Docs afterwards). Sign-in works only over **https** ([Reachable from outside](/help/reach)).
- **From the internet** (\`DOCS_AUTH_PROXY=authelia\`): the same accounts sign in on Authelia's page, with a second factor. With \`external\` (for example Authentik) the people come from that service.
- After a few wrong passwords for a login from one address (or many from one address) each further attempt there waits longer, up to 15 minutes; from another address the account still works, so nobody can lock it. This survives a restart.

## Password and sessions

- **New person:** an administrator creates them under [Settings › People](/settings/people) with name, login and e-mail. A password given there is a one-time password: the person sets their own at the first sign-in. Without one, choose **Reset password** to get a one-time password.
- **Setting a password** for someone else needs your own password. With Authelia every person needs a mail address.
- **Change your password:** [Settings › General](/settings) › Change password. Your other devices are signed out.
- **Sign out** ends this session; **Sign out everywhere** ends the sessions on all your devices (for example after losing a phone). Signed in through Authelia, signing out also signs you out there.
- **Signing out with waiting scans:** Docs asks first – send them now, keep them for you (they go up only when you sign in again, never under another account) or delete them. The device also forgets your intake link and the scan in progress.
- **Forgotten:** an administrator chooses **Reset password** at the person under [Settings › People](/settings/people) and confirms with their own password. Docs shows a **one-time password** once – pass it on in person. The person's sessions end; at the next sign-in they first set a new password.
- **No administrator can sign in any more:** on the server \`docker compose exec docs python -m app.auth set-password <login>\`.
- There is no reset by mail.

## Administration

Administrators see the group **Administration** in Settings: [People](/settings/people) (create, administrator, active, reset password), [AI](/settings/ai), [Backup](/settings/backup), [Import](/settings/import), [Quarantine](/settings/quarantine) and **Bank codes**. They get the messages about backups and integrity. At least one active administrator always stays.

With more than one person, shared **tags, correspondents, document types and workflows** are created, changed and deleted by administrators only; everyone uses them. The log shows each person only entries for documents and spaces they can read.

## Groups

Groups make access easier to organise when there are many people: under [Settings › People](/settings/people) › **Groups** an administrator creates a group (name, description), adds and removes people and gives the group **read** or **write** access to entities. Every member gets that access; if someone also has access of their own, the higher one counts. Taking a person out of a group (or deleting the group) takes the access away at once – lists, search, Ask, counts, export and the agent follow immediately.

- A **personal space** is opened to a group only by its owner: [Settings › General](/settings) › the space › *Share with a group*.
- **Sign-in service in front:** with \`DOCS_AUTH_PROXY=external\` (for example Authentik) a group can *take its members from the sign-in service*: whoever is in the group of the same name there is a member in Docs, checked at every sign-in. With \`authelia\` Docs is the source of truth and writes the group names into Authelia's user file (usable in Authelia's access rules).
`,"./en/reach.md":'# Reachable from outside\n\n![Ways in: ports and addresses, reverse proxy, sign-in service, Docs, services, cloud services](/help/architecture.png)\n\nRule: **open as little as possible.** Every port is published only on the address set for it in `.env`. Docker passes by the machine\'s firewall (ufw rules do not apply), so this address is the real limit – never `0.0.0.0` for the app.\n\n| Setup | Open to the internet | On the road |\n|---|---|---|\n| `single.env` | nothing | – |\n| `team-lan.env` | nothing | VPN |\n| `team-full.env` | 443 intake, 25 mail | VPN; scans, mail |\n| `exposed-caddy.env` | 443 app with Authelia | everywhere |\n| `exposed-npm.env` | 443 app with Authelia | everywhere |\n\n## In the home network (Caddy)\n\nDocs signs in only over **https**; over plain http to the server it answers "https required". Caddy (profile `caddy`) gives the home network its own address:\n\n1. In `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` and `DOCS_LAN_BIND=` this machine\'s address in the home network (`hostname -I`, for example `192.168.178.20`).\n2. In the router\'s DNS (or the hosts file of each device): `docs.home.arpa` → that address.\n3. Open `https://docs.home.arpa:8443`. The certificate comes from Caddy\'s own certificate authority; install its root certificate once on every device. Fetch it with `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Settings › Security › Install certificate › CA certificate*; iPhone: open the file, install the profile, then switch it on under *General › About › Certificate Trust Settings*; Windows and macOS: import it as a trusted root.\n\nThis site has its own port (8443), published only on the LAN address. It does not rely on the client address: behind rootless Docker, Docker Desktop, Podman or IPv6 every connection can look as if it came from the home network.\n\nOnly in a network you trust completely: `DOCS_INSECURE_COOKIE=1` allows sign-in over plain `http://<machine>:8090` – password and session can then be read on the way.\n\n## On the road with a VPN\n\nYou set the VPN up yourself; Docs needs nothing for it:\n\n- **Fritzbox / router with WireGuard:** in the Fritzbox "VPN (WireGuard)", connect the phone by QR code. The phone can switch the VPN on by itself whenever it is not on the home Wi-Fi.\n- **Tailscale or Headscale:** on the phone and on the Docker machine. The home-network site listens only on the LAN address: let the machine advertise the home network as a subnet route, or set `DOCS_LAN_BIND` to its Tailscale address.\n\nIf Docs cannot be reached (VPN off, no network), the app opens anyway and asks about the VPN. Scans wait on the device; when the intake is public (`DOCS_INTAKE_URL`), the app also tries them over your personal intake link, and the banner says that they arrive there only once one did.\n\n## Only the intake public\n\nThe intake port takes scans and files with a personal code and shows nothing:\n\n1. In `.env`: profiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, random), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. In DNS: `in.your-domain.com` → your public address; in the router ports 80 and 443 to the Docker machine.\n3. Caddy fetches the certificate itself. Your personal link is under [Settings › Sources](/settings/sources).\n\nThe intake port itself stays on `127.0.0.1` (`DOCS_INTAKE_BIND`); only Caddy reaches it. It is never behind the sign-in service – the personal code is the key.\n\n## The whole app on the internet (Authelia)\n\nOnly with a sign-in service in front: **Authelia** (profile `authelia`) asks for the password **and** a second factor (authenticator app or passkey) before anything of Docs can be reached. At home the login card keeps working – same account, same password.\n\n1. Start from `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, the hosts `DOCS_APP_HOST` (the app) and `DOCS_AUTH_HOST` (Authelia\'s page) under one domain `DOCS_AUTH_DOMAIN`, and `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS for both hosts → your public address; router ports 80 and 443 to the machine. Then `docker compose up -d`; Authelia\'s keys are created by themselves.\n3. Open the app\'s address, sign in on Authelia\'s page as the administrator and set up the second factor. Authelia sends a confirmation code: by mail if `DOCS_AUTH_SMTP_*` is set, otherwise into a file – read the very first one on the server with `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nWithout a sign-in service (`DOCS_FORWARD_AUTH=off`) the public site refuses every request. Tunnels through other services (e.g. Cloudflare) are not planned: they break the encryption open.\n\n**Two things protect the way in:**\n\n- `DOCS_PROXY_SECRET` (make one with `openssl rand -hex 32`): only the sign-in step of Caddy or NPM sends it to Docs, and Docs takes a person from the proxy only together with it. A proxy host that lacks the Authelia snippet then shows the login card instead of handing out someone\'s account. Without the secret Docs does not start in this setup.\n- A domain of Authelia\'s own: `DOCS_AUTH_DOMAIN=docs.example.com` with the portal at `auth.docs.example.com`. Every site under the cookie domain receives Authelia\'s sign-in cookie – so not `example.com` when other things run there.\n\n**How long a sign-in lasts:** `DOCS_AUTH_INACTIVITY` (default 1h without a request), `DOCS_AUTH_EXPIRATION` (12h at most), `DOCS_AUTH_REMEMBER_ME` (3d with "remember me"; `-1` switches it off). When a sign-in has ended, the installed app goes to Authelia\'s page by itself and comes back to the page it was on.\n\n**Links with their own key:** the calendar subscription (`/calendar/…`) and the buttons in reminders (`/act/…`) pass Authelia, so the phone calendar can fetch the due dates from outside. Docs signs these links and they expire; whoever holds one can use it – renew the calendar link under [Settings › Reminders](/settings/reminders) if it got out. Some weeks before the calendar link ends, Docs reminds you.\n\n## People with Authelia\n\nNobody edits files: Docs manages the people and writes Authelia\'s user list itself.\n\n- **First administrator:** from `.env` at the first start.\n- **Add, switch off, make administrator:** [Settings › People](/settings/people), as always. Switched off means no sign-in at all, neither on the login card nor through Authelia; open sessions end.\n- **Password:** one password for both ways in. A change, or a reset by an administrator (one-time password), applies to both at once.\n- **Second factor:** each person sets it up on Authelia\'s page (link in [Settings › General](/settings)). Without mail, administrators find the codes under Settings › People › **Sign-in messages** and pass them on in person.\n- **In Docs:** spaces, entities, memberships, administrators. **At Authelia:** the second factor and the sign-in from outside.\n- **Mail address:** needed for everyone, because Authelia sends the codes for the second factor there.\n- **Reset, switching off, "Sign out everywhere":** Docs also ends the Authelia sessions it has seen. Limit: Authelia does not tell Docs when a session signed in, so Docs goes by when it first saw it. A session that did not reach Docs before, and its use at other sites under the same cookie domain, last until Authelia ends them – keep "remember me" short.\n- **Other services:** Authentik (as in the Werkbank) with `DOCS_AUTH_PROXY=external` and `DOCS_FORWARD_AUTH=authentik` – the people are then managed in Authentik, and Docs takes each person over at their first visit. A user directory with a web page such as LLDAP (own container) can stand behind Authelia or Authentik.\n\n## Nginx Proxy Manager\n\nProfile `npm` (example `exposed-npm.env`), managed in the browser at `http://127.0.0.1:81` on the machine (from elsewhere: `ssh -L 81:127.0.0.1:81 <machine>`). Its first sign-in `admin@example.com` / `changeme` is publicly known – change e-mail and password at once. Then three proxy hosts, each with "Request a new SSL Certificate", "Force SSL" and "HSTS", and under *Advanced* the text of the file from the `npm/` folder:\n\n| Host | Forward to | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| intake | `intake`, 8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` also sends `DOCS_PROXY_SECRET` (`authelia-init` writes it from `.env` for NPM). Use it on every proxy host to `docs` that goes through Authelia; a host without it cannot name a person.\n\nNPM serves every host on its public port 443, so a home-network host there could be reached from the internet as well. At home use the Authelia address, or take Caddy, which serves the home network on its own port.\n\n## Sharing from the phone\n\n- **Android:** the installed app is in the share menu; shared files land on the stack. You must be signed in; otherwise Docs asks you to sign in and share again.\n- **iPhone:** Apple does not let web apps into the share menu. A shortcut helps: in the *Shortcuts* app create one, switch on "Show in Share Sheet" (files, images, PDFs), action *Get Contents of URL*: URL = your intake link + `/capture`, method *POST*, request body *Form*, field `pdf` of type *File* = *Shortcut Input*. Then "Docs" is in the share menu – without a VPN too.\n',"./en/reminders.md":`# Reminders

Under [Settings › Reminders](/settings/reminders) you choose where reminders reach you: e-mail, push to the phone, Telegram, WhatsApp, ntfy, webhook. There is also a **calendar subscription** for the phone with all open due dates and contract deadlines.

- Telegram, WhatsApp, ntfy and webhooks run over other people's servers; that is why messages there are **short** by default (no title, amount or names).
- In spaces with several people everyone who may write gets the reminder, each over their own channels.
- A failed scheduled backup also reaches the administrators this way.
- The calendar address is the key to these dates: keep it to yourself. It works for a year (the page shows until when); **New calendar address** makes a new one at any time, and the old one stops working at once.
`,"./en/scan.md":`# Scanning with phone and PC

Under [Scan](/scan) you photograph paper; Docs finds the corners, straightens and crops. You can adjust the frame with the magnifier and choose a filter (colour, grey, black and white). Several pages become one PDF.

- **Take photo** opens the phone's camera (in embedded views sometimes the gallery).
- **Live camera** shows the camera picture right in the page and stays open for several pages.
- **On the PC:** drag photos into the field or use the webcam.
- Without a connection scans wait on the device and go up later. If Docs refuses one (too large, link no longer valid …), it stays under **Waiting scans** on this page with the reason: try again, save as PDF or delete.
- The original photos are kept next to the PDF; their metadata (EXIF) only if you choose so.

## Central scanner: shared inbox

An administrator marks a folder source as **shared inbox** under [Settings › Sources](/settings/sources) (for example the folder the office scanner writes to). Docs reads the **addressee** in the address block of each letter and compares it with the people and entities it knows, and with the ways of writing it learned before.

- **Sure** (one name clearly fits, no other): the document goes straight into that person's or entity's space; nobody else sees it.
- **Unsure:** it waits in the **[Shared inbox](/shared-inbox)**. One click on *To …* assigns it (with undo); Docs learns how that recipient is written (for example "Familie S.") and sends such letters there by itself next time.
- **Wrong recipient:** on the document, *Wrong recipient* sends it back to the shared inbox; such letters then always wait there.
- Who sees the shared inbox is a setting: **administrators only** (default) or **all members**. Nobody else ever sees its documents.

## Personal drop folder

With **Personal drop folders** switched on (administrators, [Settings › Sources](/settings/sources)) Docs creates \`/consume/personal/<login>/\` for every active person. What lands there – for example from a scanner profile "Scan to Anna" – goes into that person's personal space; sub-folders become tags (\`Steuer/2026/beleg.pdf\` gets the tags *Steuer* and *2026*). Your folder is shown under [Settings › General](/settings). Links in the folder are refused, the path cannot be chosen, and the folder of a switched-off person is ignored.
`,"./en/security.md":`# Security

## Files from outside

- **Checked on arrival:** the content must match the file name; PDFs with JavaScript, actions on opening, embedded files or forms that send data, Office files with macros and archives with programs go to quarantine instead of onto the stack.
- **Sandbox (optional):** checks and reads every file from outside in its own container without internet, database or storage. If it does not answer, the file goes to quarantine.
- **Quarantine:** files that look dangerous or could not be checked are kept aside, not filed. Administrators see them under [Settings › Quarantine](/settings/quarantine) with reason and source and **release** them (they become a document on the stack) or **discard** them. An AI agent may only propose a release; a person confirms it under [Tasks](/tasks).
- **Virus scanner (optional):** ClamAV next to the sandbox, without internet; a separate helper fetches its signatures.
- **Mail:** allowed senders are recognised by the From address only, without SPF or DKIM – see [Mail](/help/mail).

## Sign-in and sessions

- Passwords are stored as scrypt hashes; sign-in works only over https; the session cookie is HttpOnly and SameSite=Strict.
- From the sign-in service in front (Authelia, Authentik), Docs takes the person only from requests that come through Caddy or Nginx Proxy Manager of this stack (or an address in \`DOCS_TRUSTED_PROXIES\`); the same headers from anywhere else are ignored.
- Docs takes that person only together with the shared secret \`DOCS_PROXY_SECRET\`, which only the sign-in step of Caddy or NPM sends; a proxy host without it gets the login card. After a password reset, switching off or "Sign out everywhere" Docs also refuses the sign-in service's sessions it saw before.
- Wrong passwords are counted per login **and** address, so nobody else can lock an account; at most two password checks run at the same time.
- Sessions are kept on the server: signing out (or signing out everywhere) ends them at once, a password change ends all other sessions, switching a person off ends theirs.
- Wrong passwords slow down: after a few, each further attempt waits longer, up to 15 minutes.
- Sharing to Docs (\`/share\`) and the API documentation (\`/docs\`) need a signed-in person.
- With several people only administrators change shared tags, correspondents, document types and workflows; the log shows each person only what they may read.
- From the internet, Authelia asks for password and second factor before Docs is reached ([Reachable from outside](/help/reach)).

## Reach

- Every port is published only on its own address; Docker passes by the machine's firewall, so this address is the real limit.
- **Home network:** Caddy's own port on the LAN address. **On the road:** a VPN, or the app behind Authelia. **Only the intake:** scans with the personal code, nothing to see.

## In the containers

- Docs, sandbox, intake port and mail receiver: read-only file system, no extra privileges, user 10001, a size-limited \`/tmp\`, limits for memory and processes.
- Caddy, Authelia, the language models and the AI reader also run read-only without privileges; the AI reader and the virus scanner have no internet.
- Nginx Proxy Manager needs root; its first sign-in is publicly known – change it at once.

Originals are never changed; every change is in the log (with a checksum chain).
`,"./en/stack.md":`# Stack and filing

The stack is the way in: every new document that is not filed yet. Docs reads the text (text layer, otherwise text recognition) and suggests title, date, amount, due date, correspondent, type and tags. Each suggestion says whether it was **found in the text** or should be **checked**.

## Deciding

- With the card or the page focused (not while typing in a field): **→** or **↵** takes the suggestions and files, **←** puts the document to the back (later), **Del** moves it to the trash.
- **Z** (or Ctrl/⌘+Z) undoes the last decision; the document is back on top.
- The digits **1–9** take single tag suggestions.
- Filing takes only the values found for sure; suggestions marked "please check" stay open until you take them.
- On the phone swipe the card with a finger: right = file, left = later. The trash is the button on the card; a mouse does not swipe.

## Changing values

A tap on a value (amount, due date, type, correspondent …) takes the suggestion; a second tap or the pencil ✎ opens it for editing. ↵ or leaving the field saves, Esc cancels. Changed values carry "✎ by you".

## Large view

A click on the preview shows the document large inside the app, with every page and zoom; from there it also opens in a new tab or downloads.

## On the phone and in narrow windows

The document fills the card and the details float over it, translucent. The handle at the top of the panel folds them to title and buttons when you want to see more of the document.

Unknown words are never created silently; new tags only appear when you take them.
`,"./en/start.md":`# Getting started

Docs keeps your paper and files. Everything new lands on the **stack** first; there you check the suggestions and file. You find things by **search, tags and views** – there are no folders.

- **Bring in:** the Upload button, drag files into the window, scan with the phone, mail to your address, a mailbox, a network folder, or an import from Paperless-ngx or Papra.
- **File:** on the [stack](/) take the suggestions (key ↵) or correct them.
- **Find:** search at the top – also as a question ("When does the car insurance end?") – or open a view under [Documents](/documents).
- **Do:** [Tasks](/tasks) shows what is due (for example unpaid invoices with a due date).
`,"./en/workflows.md":`# Workflows and tasks

Workflows are a toolbox: **when** something happens **and** conditions hold, **then** actions run. Set them up under [Settings › Workflows](/settings/workflows); with several people administrators change shared workflows.

- **Triggers:** a document comes in, is filed, a tag is set, a date comes near, a rhythm (daily, weekly, monthly), a button.
- **Actions:** add or remove tags, set a field (for example today, today+14, the suggestion), remind, write to the log.
- **Buttons** (for example "Paid") appear on every document their conditions fit – also as a link in reminders.
- Templates out of the box: *Detect invoice, Remind before due date, Paid*; switched off *Unprocessed documents* and *Destroy paper*.
`,"./es/accounts.md":`# Contratos y cuentas

En [Contratos y cuentas](/accounts) Docs reúne lo que pertenece a un contrato: **cuenta, préstamo, pensión, seguro, ahorro**.

- **Documentos:** todo lo que menciona el número de contrato o el IBAN le pertenece automáticamente; otros se pueden vincular a mano.
- **Historial:** valores de los documentos: saldo de cada extracto, pensión prevista de cada informe anual, deuda pendiente de cada extracto anual del préstamo, valor de rescate. No se calcula nada; los valores sacados del texto son **propuestas** (punto hueco en el gráfico), los saldos de archivos de extractos se confirman al momento.
- **Plazos:** la fecha de preaviso y el fin del contrato van al calendario del móvil y se convierten en recordatorios.

## Cuentas

Las cuentas son contratos del tipo «cuenta». Su valor es el **último saldo conocido** según un extracto. Los movimientos vienen de **ficheros de extracto** (CAMT.053/052, MT940, CSV de la banca online). Docs nunca se conecta a un banco.

- Tras una importación, Docs propone qué movimiento corresponde a qué factura abierta (importe y moneda, número de factura, referencia de pago, IBAN, nombre, fecha). **Solo propuestas:** tú confirmas y la factura queda pagada.
- «Sin justificante» muestra movimientos sin recibo; vincula uno o márcalo como «no necesita justificante».
- **Transferir:** marca facturas abiertas, revísalas, crea un fichero **pain.001** y súbelo a tu banca online. Los ficheros SEPA son **solo en euros**.
- **Código QR** junto a cada factura abierta para la app bancaria: el **GiroCode** para pagos en euros, la **QR-factura suiza** para CHF o EUR a un IBAN de Suiza o Liechtenstein (la dirección del beneficiario y la referencia QR o RF se introducen una vez en la factura). **Leer código QR** lleva al bloque de pago una QR-factura o un GiroCode impreso en la factura escaneada.
- **Comprobación del IBAN** para todos los países con IBAN, sin conexión: longitud, estructura y dígitos de control; en 13 países (p. ej. Francia, Italia, España, Bélgica, Polonia) también el dígito de control del número de cuenta. El nombre del banco y el BIC vienen del directorio bancario integrado (Alemania, Austria, Suiza, Francia, Italia, España, Países Bajos, Bélgica, Reino Unido y otros). Para IBAN alemanes, un administrador puede subir el fichero de códigos bancarios del Bundesbank (TXT de bundesbank.de) en [Ajustes › Códigos bancarios](/settings/bank-codes); prevalece y añade la localidad. Docs también revisa tu historial y avisa cuando un interlocutor conocido tiene de repente un IBAN nuevo. La verificación real del beneficiario la hace tu banco.

## Monedas

Cada cuenta y cada contrato tiene una **moneda** (EUR, CHF, GBP, …). Los importes se muestran con su moneda en el formato de tu idioma. Los movimientos conservan la moneda del extracto.

## CSV de cualquier banco

Cada banco escribe su CSV de forma distinta. Docs reconoce formatos habituales de Alemania, Austria, Suiza, Francia, Países Bajos, Italia y España. Ante un formato desconocido muestra las primeras filas y pregunta una vez qué columna es la fecha, el importe (o cargo y abono), el nombre, el IBAN, el concepto y la referencia, cómo se escriben fechas e importes, el separador y la línea de encabezado. Docs **recuerda las columnas por cuenta**; «Olvidar las columnas CSV» si el banco cambia su exportación.

## País y año fiscal

En [Ajustes](/settings) › País indicas dónde declaras tus impuestos (sin ajuste, Docs lo toma de tu idioma). Las vistas «Impuestos del año pasado» e «Impuestos de este año» siguen su **año fiscal**: Reino Unido desde el 6 de abril, Australia desde el 1 de julio, Nueva Zelanda, India y Hong Kong desde el 1 de abril, Sudáfrica desde el 1 de marzo, en el resto el año natural.
`,"./es/ai.md":`# IA y agente (suscripción)

En [Ajustes › IA](/settings/ai) eliges un servicio para cada tarea: **sugerencias, preguntas, reconocimiento de texto, búsqueda semántica**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio.
- **Agente (suscripción):** Claude Code, Codex u OpenCode con tu suscripción en lugar de una clave de API. Se instala e inicia sesión directamente en los ajustes (terminal con un enlace en el que se puede hacer clic). El agente no tiene acceso a shell ni a archivos; con las herramientas de Docs actúa como la persona que pregunta, solo ve lo que ella puede ver y solo cambia cosas mediante propuestas. Una suscripción es personal.
- **Su propio contenedor:** con Compose, el agente se ejecuta en el contenedor \`agent\` (añade el perfil \`agent\` a \`COMPOSE_PROFILES\`), sin los datos, la base de datos ni el \`.env\` de Docs. Docs solo inicia allí los comandos fijos (ejecutar, instalar, iniciar sesión, cerrar sesión, estado); con las herramientas de Docs activadas, el agente solo llega a ellas con un token de corta duración. Sin Compose (para probar, Windows) se ejecuta dentro de Docs, junto a sus datos; la página de ajustes lo indica.
- Los servicios fuera de tu red solo funcionan después de que confirmes que el contenido de los documentos se envía allí.
## Herramientas de IA en este equipo (aplicación de escritorio)

El Docs propio de la aplicación de escritorio no trae modelos de IA: se puede elegir entre los proveedores externos, un servicio propio (un Ollama o LM Studio que ejecutas tú, como *servicio propio*) y los agentes de tu suscripción; los servicios de Compose no se ofrecen allí.

Con la [aplicación de escritorio](/help/desktop) en el modo *Solo este equipo*, las herramientas de IA locales llegan a Docs por MCP en \`http://127.0.0.1:<puerto>/mcp\` con una clave. La aplicación muestra la dirección, la clave y ajustes listos para Claude Code (\`claude mcp add …\`), Claude Desktop y otros clientes MCP en *Este equipo › Conectar herramientas de IA*; **Renovar token** deja fuera la clave antigua. La clave abre todos los documentos de este Docs: guárdala como una contraseña.

Los agentes de tu suscripción (Claude Code, Codex, OpenCode) funcionan en este modo dentro de Docs y necesitan **Node.js** en el equipo; la aplicación no lo trae. Si falta, [Ajustes › IA](/settings/ai) lo indica: instálalo desde [nodejs.org](https://nodejs.org/).
`,"./es/backup.md":`# Copias de seguridad

Una copia de seguridad es una **carpeta legible** que se abre sin Docs:

\`\`\`
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

Todo está en [Ajustes › Copias de seguridad](/settings/backup) (administradores).

## Copias de seguridad programadas

- **Ritmo:** a diario, semanalmente o mensualmente a una hora. Las ejecuciones perdidas mientras Docs estaba apagado se hacen en el siguiente arranque.
- **Completa o diferencial:** con la completa, cada copia contiene todos los archivos. La diferencial hace una copia completa cada semana o cada mes y, entre medias, solo lo añadido (\`..._diff\`, que apunta a la copia completa que tiene al lado).
- **Rotación:** se conservan las N copias completas más recientes con sus diferenciales; las más antiguas se eliminan. Las copias hechas a mano nunca se eliminan.

## Destino

- **Carpeta de copias:** su propio volumen en Compose (\`DOCS_BACKUP_PATH\`), mejor en otro disco o en una carpeta compartida del NAS.
- **WebDAV:** Nextcloud, ownCloud, la mayoría de los NAS: la dirección de la carpeta, usuario y contraseña.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP y muchos más. Configúralo con \`docker compose exec docs rclone config\` e introduce después \`remote:folder\`. Para la nube de otros proveedores usa un remote **crypt**: los archivos se cifran antes de salir de casa.
- «Comprobar destino» prueba que se puede acceder al destino y escribir en él.

## Integridad de los datos

Antes de cada copia de seguridad, Docs vuelve a leer cada original y lo compara con la suma de comprobación guardada desde que se almacenó; también se comprueban la cadena del registro de auditoría y las copias más recientes. Opcionalmente, esto también se ejecuta con su propio ritmo.

- Si la comprobación encuentra algo, la copia se hace igualmente (se guarda todo lo que está intacto y los archivos dañados se listan en \`docs.json\`), pero **las copias anteriores no se eliminan** hasta que todo vuelva a estar bien.
- Los hallazgos y las copias fallidas llegan a los administradores por sus [canales de recordatorio](/settings/reminders).

## Restaurar

- **En la app:** «Restaurar» junto a un conjunto recupera todos los documentos que faltan aquí, con los mismos ids, etiquetas, texto y estado de papelera. No se sobrescribe ni se elimina nada.
- **Volver por completo a un estado** (sustituirlo todo): detén Docs, vacía el volumen de datos y ejecuta \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Con SQLite se usa la copia de la base de datos; con PostgreSQL todo se reconstruye a partir de \`docs.json\`. Para un conjunto diferencial, indica el conjunto diferencial; su conjunto completo debe estar al lado.
- **En otro sitio:** \`docs.json\` y \`SPEC.md\` describen todo lo que otro programa (o una IA) necesita para hacerse cargo de los documentos.
`,"./es/desktop.md":`# Aplicación de escritorio

La aplicación de escritorio para **Windows, Linux y macOS** muestra Docs en su propia ventana y añade lo que un navegador no puede: una **carpeta vigilada**, **Enviar a › Docs**, el **escáner** y un icono en el **área de notificación**. Funciona en uno de dos modos, elegido en el primer inicio:

- **Conectar con un servidor Docs:** Docs funciona en un servidor, un NAS o en tu empresa; la aplicación es un cliente. Elígelo si Docs ya está instalado en algún sitio o lo usan varias personas.
- **Solo este equipo:** la aplicación inicia su propio Docs en segundo plano: sin servidor, sin Docker, sin inicio de sesión. Los documentos se quedan en tu carpeta de usuario. Elígelo para probar Docs o si solo tú lo usas en este PC. Ver [Pasar a un servidor](/help/desktop#pasar-a-un-servidor).

## Perfiles

Cada cuenta del equipo tiene sus propios ajustes. Si varias personas comparten una cuenta, añadid un **perfil** por persona: cada uno con su dirección de Docs, su propia conexión y su propia carpeta vigilada. Los perfiles se cambian en la ventana y en el área de notificación; un archivo de la carpeta de un perfil solo va al Docs de esa persona.

## Conectar

En un perfil de servidor, la aplicación abre Docs; inicia sesión como siempre. Docs pregunta entonces **¿Conectar la aplicación de escritorio?** y muestra un código; la aplicación muestra el mismo. Tras **Conectar**, la aplicación recibe su propia clave: **solo puede dejar archivos en tu espacio personal**, nada más (ni leer ni buscar). En [Ajustes](/settings) › *Aplicación de escritorio* ves tus aplicaciones conectadas y quitas una con **Desconectar**; *Cerrar sesión en todas partes* y el restablecimiento de la contraseña también las terminan. La clave se guarda en el llavero del sistema.

Con un servicio de inicio de sesión delante (Authelia), solo las rutas de subida de la aplicación lo atraviesan; Docs comprueba la clave por sí mismo. Con Authentik, añade \`^/api/v1/device/(claim|me|upload|disconnect)$\` como rutas sin autenticación.

## Carpeta vigilada

Cada perfil propone \`Documentos/Docs/<nombre>\`; puedes elegir otra. Los archivos nuevos van a Docs, **las subcarpetas se convierten en etiquetas**. Después un archivo pasa a la subcarpeta **Enviado** (en el idioma del momento de crearla); los rechazados a **Docs-abgelehnt**. Un archivo que aún se está escribiendo solo se toma cuando deja de cambiar. **Sin conexión**, los archivos simplemente esperan y se suben más tarde. El área de notificación pausa las carpetas vigiladas.

## Enviar a y Abrir con

- **Windows:** clic derecho en archivos › **Enviar a › Docs**, o *Abrir con › Docs*.
- **Linux:** *Abrir con › Docs* en el gestor de archivos.
- **Línea de comandos:** \`docs-desktop --send archivo1.pdf archivo2.jpg\`.

Los archivos van al perfil marcado *usado para «Enviar a» y el escáner*; los originales se quedan donde están.

## Escáner

- **Windows:** WIA, los escáneres de casi todos los fabricantes. Elige el escáner y escanea una o varias páginas (también desde el alimentador); se convierten en **un solo PDF**. No se ofrece TWAIN: WIA cubre los mismos aparatos.
- **Linux, macOS:** con el programa \`scanimage\` (paquete *sane-utils*, en macOS *sane-backends* de Homebrew), una página por clic. Sin él, el escaneo está desactivado.

Los PDF existentes nunca se modifican; un escaneo se convierte en un PDF nuevo sin volver a comprimir las imágenes.

## Solo este equipo

Docs funciona en \`http://127.0.0.1:<puerto>\` y solo responde a este equipo. Las demás cuentas y programas del equipo no obtienen nada sin la clave que la aplicación guarda en tu llavero.

- **Puerto local:** 8765 por defecto (o el siguiente libre). Se cambia en la aplicación en *Este equipo*; si el puerto está ocupado al iniciar, la aplicación lo dice y ofrece uno libre.
- **Reconocimiento de texto:** alemán e inglés vienen con la aplicación en Windows; otros idiomas en [Ajustes](/settings) › Administración › *Idiomas del reconocimiento de texto*. En Linux y macOS instala Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **IA:** la aplicación no trae modelos de IA. Sugerencias, preguntas, reconocimiento de texto con IA de escaneos difíciles y búsqueda semántica usan un proveedor que eliges en [Ajustes › IA](/settings/ai) (Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio, por ejemplo un Ollama o LM Studio que ejecutas tú) o los agentes de tu suscripción. El contenido de los documentos solo va a un servicio externo cuando lo confirmas. Sin IA todo funciona con reglas y aprendizaje.
- **Herramientas de IA** en este equipo (Claude Code, Claude Desktop, otros clientes MCP): ver [IA](/help/ai).
- Registros: *Este equipo › Abrir registros*. Si Docs se detiene de forma inesperada, la aplicación lo vuelve a iniciar.

## Pasar a un servidor

No hay sincronización entre los dos modos. Para mudarte:

1. En el Docs de la aplicación: [Ajustes › Copia de seguridad](/settings/backup): crea un juego de copia.
2. Instala Docs en el servidor y restaura allí el juego de copia ([Copia de seguridad](/help/backup)).
3. En la aplicación: añade un perfil **Conectar con un servidor Docs** y después quita el perfil *Este equipo* (sus datos se quedan en tu carpeta de usuario hasta que los borres).

## Instalar

Los instaladores para Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`, AppImage) y macOS (\`.dmg\`, Apple silicon e Intel) están en la página de versiones. Aún no están firmados: Windows SmartScreen pregunta una vez (*Más información › Ejecutar de todas formas*); en macOS abre la aplicación la primera vez con clic derecho › **Abrir** (o *Ajustes del Sistema › Privacidad y seguridad › Abrir igualmente*).
`,"./es/documents.md":`# Buscar, filtrar, preguntar

[Documentos](/documents) muestra primero tus **vistas** como mosaicos: de serie *Pendientes, Sin pagar, Archivados recientemente, Impuestos de este año, Contratos y seguros, Extractos bancarios, Originales en papel, Papelera*, además de las tuyas.

- **Búsqueda** arriba: palabras, significado o ambos. Si lo que escribes parece una pregunta, la IA responde encima de los resultados con fuentes [1], [2].
- **Filtros** a la izquierda (en el móvil: el botón «Filtros»): estado, grupos de etiquetas, remitentes, tipos, cajas. Se pueden combinar varios filtros.
- **Guardar como vista** convierte la búsqueda y los filtros en un mosaico nuevo. Los mosaicos se pueden ordenar y ocultar («Editar vistas»).
- **Exportar ZIP** descarga los originales de todos los resultados de la búsqueda, los filtros o la vista actual como ZIP con una lista (CSV). Por encima de 5000 documentos (\`DOCS_EXPORT_MAX\`) el archivo contiene los primeros y Docs lo indica.
- Las listas largas se cargan por partes: **Cargar más** al final.
`,"./es/filing.md":`# Etiquetas, remitentes, tipos

El orden viene solo de las etiquetas. Un documento se encuentra bajo **cada una** de sus etiquetas.

- **Etiquetas** con grupos (por ejemplo *Ámbito*: casa, coche, seguro) y **estado** (pendiente, hecho, importante, sin pagar, pagado, impuestos).
- **Remitentes** (HDI, Sparkasse…) y **tipos de documento** (factura, contrato…).
- Cada etiqueta tiene una **regla de asignación**: aprendida (automática), palabras, frase exacta o expresión regular. De ahí salen las sugerencias.
- Editar, fusionar, eliminar: [Ajustes › Clasificación](/settings/filing). Con varias personas, solo los administradores cambian las etiquetas compartidas; todos las usan.
`,"./es/import.md":`# Importar desde Paperless-ngx y Papra

En [Ajustes › Importar](/settings/import) (administradores) traes documentos desde Paperless-ngx, Papra o una copia de seguridad de Docs, con etiquetas, remitentes, tipos, texto, ASN, notas y campos propios. Los archivos se conservan bit a bit y se adopta el texto existente (sin un segundo reconocimiento de texto). Lo que ya está aquí se omite, así que una segunda ejecución solo añade lo nuevo. Los documentos importados cuentan como archivados; los flujos de trabajo no se ejecutan para ellos.

Primero **Comprobar** (cuenta lo que hay) y luego **Iniciar importación**. La importación se ejecuta en segundo plano y se puede detener.

## Paperless-ngx: exportación (recomendado)

1. Exporta en Paperless: \`docker compose exec webserver document_exporter ../export\` (sin \`--passphrase\`; \`--zip\` también funciona).
2. En el \`.env\` de Docs: \`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\`; Docs ve la carpeta en solo lectura como \`/import/paperless\`.
3. Importar › Paperless-ngx: exportación, elige la carpeta, Comprobar, Iniciar.

Se adoptan: título, contenido, fecha, remitente, tipo, etiquetas con su regla de asignación y su color, ASN, notas y campos personalizados. Los documentos con la etiqueta de bandeja de entrada de Paperless van a la bandeja. La papelera, solo si está marcada.

## Paperless-ngx: API

La dirección y un token de API (Paperless: perfil › API auth token). El token solo se usa para esta ejecución y no se guarda. Útil cuando Paperless se ejecuta en otra máquina.

## Papra: carpeta de datos

Papra no tiene exportación propia; Docs lee directamente su carpeta de datos:

1. En el \`.env\` de Docs: \`PAPRA_IMPORT_DIR=/path/to/papra/app-data\` (la carpeta con \`db/\` y \`documents/\`).
2. Importar › Papra: carpeta de datos, Comprobar, Iniciar.

Los archivos que Papra guarda cifrados solo llegan a través de la API.

## Papra: API

La dirección y una clave de API con los permisos \`organizations:read\`, \`documents:read\` y \`tags:read\` (Papra: ajustes › claves de API). Se adoptan todas las organizaciones de la cuenta.

## Copia de seguridad de Docs

Un conjunto de copia de seguridad en \`/import\` o en la carpeta de copias, para pasar de una instalación a otra o para unir dos.
`,"./es/install.md":`# App en el móvil

Docs es una aplicación web (PWA): ábrela en el navegador y elige **Añadir a pantalla de inicio**. Instalarla requiere **https**: en casa, la dirección de Caddy con su certificado raíz en el móvil; ver [Accesible desde fuera](/help/reach).

- **En casa:** abre la dirección en la red doméstica e instala; fuera de casa los escaneos esperan en el móvil.
- **Fuera de casa** con VPN, o a través de Authelia cuando la app está en internet: la app completa en todas partes.
- **App de entrada:** tu enlace de entrada como app propia: solo escanear y enviar.
- En el móvil: abajo Bandeja, Documentos, Escanear, Tareas y **Más** (contratos y cuentas, ajustes, ayuda, **Subir archivos** y los escaneos en espera, si los hay).
- **Escaneos en espera:** los que aún no han llegado a Docs aparecen con el motivo en [Escanear](/scan); su número se ve en Escanear en la barra. Para cada uno: reintentar, guardar como PDF o eliminar.

## En el servidor

El contenedor de Docs funciona como el usuario 10001. Las carpetas de la máquina en las que escribe (la carpeta del escáner, \`./consume\`, y la de copias de seguridad, \`./backups\`) deben pertenecer a ese usuario; si no, las copias de seguridad y «mover tras recoger» fallan. Una vez, en la carpeta de Docs:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Monta un recurso compartido de NAS con \`uid=10001\`. Las carpetas de importación solo tienen que ser legibles.
## Aplicación de escritorio

Para Windows, Linux y macOS hay también una [aplicación de escritorio](/help/desktop) con carpeta vigilada, *Enviar a › Docs*, escáner e icono en el área de notificación. En el primer inicio eliges:

- **Conectar con un servidor Docs**: Docs funciona en un servidor o NAS (esta página); la aplicación es un cliente. Para varias personas y acceso desde cualquier lugar.
- **Solo este equipo**: la aplicación inicia su propio Docs, sin servidor, Docker ni inicio de sesión. Para probarlo o para una persona en un PC. Reconocimiento de texto con Tesseract; IA solo a través de un proveedor que elijas o tu agente de suscripción, sin modelos de IA en el PC. Más tarde puedes [pasar a un servidor](/help/desktop#pasar-a-un-servidor) con un juego de copia.
`,"./es/languages.md":"# Idiomas\n\nDocs habla inglés, alemán, francés, español, italiano, chino y japonés. Cambia el idioma en [Ajustes › General](/settings); si no eliges ninguno, Docs sigue el del navegador.\n\n## Añadir un idioma\n\nCada idioma es un archivo con todos los textos y una carpeta con la ayuda:\n\n- `frontend/src/locales/<code>.json`: copia `en.json`, traduce los valores y deja las claves. Los textos que falten se muestran en inglés.\n- `frontend/src/help/<code>/<topic>.md`: un archivo por tema de ayuda; la primera línea `# Title` es el título. Los temas que falten se muestran en inglés.\n- `npm run check-i18n` comprueba claves, marcadores y formas de plural; `--strict` también falla si faltan textos.\n\nEl nuevo idioma aparece solo en el menú y únicamente se carga cuando alguien lo elige.\n\n## Marcadores y plurales\n\n- `{0}`, `{1}` los rellena el programa y deben mantenerse.\n- Los plurales siguen las reglas del idioma: `{0, plural, one {# page} other {# pages}}`. Los idiomas con más formas añaden `few`, `many`…; los idiomas sin plural (chino, japonés) solo necesitan `other`. `#` es el número.\n- El navegador da formato a fechas, importes y tamaños según el idioma: no hay nada que traducir.\n","./es/mail.md":`# Correo a Docs, enlace de entrada

**Direcciones de entrada de correo:** envía documentos a \`tag1+tag2+name@docs.example.com\`. Las partes se convierten en etiquetas (se reconocen errores de escritura), la última parte puede ser una persona y una parte también puede ser un espacio (por ejemplo hogar). Las palabras desconocidas solo se sugieren.

- Solo se aceptan los remitentes registrados para ti.
- **La comprobación del remitente es sencilla:** Docs compara solo la dirección del remitente escrita en el correo (From), sin SPF ni DKIM. Esa dirección es fácil de falsificar: quien conozca tu dirección de Docs y uno de tus remitentes permitidos puede dejar documentos en tu bandeja. Llegan como documentos sin comprobar y nunca cambian los existentes, pero revisa el correo inesperado antes de actuar (pagar una factura, por ejemplo) y no compartas la dirección. Un buzón general por IMAP añade los filtros de spam y suplantación de tu proveedor de correo.
- **Persona desconocida** en la dirección (incluso teniendo en cuenta las erratas): si el remitente pertenece a una sola persona, el correo va a ella; en un Docs de una sola persona, a esa persona; si no, se rechaza y se registra: nunca acaba en manos de otra persona.
- Dos formas: un buzón general (catch-all) por IMAP, sin puerto abierto, o el receptor de correo propio de Docs (perfil de Compose *mx*, puerto 25).

**Enlace de entrada:** tu enlace personal abre la **app de entrada**: escanear con enderezado y subir, nada más. Ideal fuera de casa cuando solo está abierto el puerto de entrada; no necesita inicio de sesión, el código personal del enlace es la llave, así que no compartas el enlace. En el móvil elige «Añadir a pantalla de inicio». Una vez abierto con conexión, el enlace también se abre sin red; los escaneos esperan entonces en el móvil. **Nuevo enlace** en [Ajustes › Fuentes](/settings/sources) crea otro: el anterior deja de funcionar al instante.

## Buzones y carpetas

- **Buzones** (IMAP): cada persona añade los suyos en [Ajustes › Fuentes](/settings/sources). Cifrado SSL/TLS (puerto 993) o STARTTLS (143); *Ninguno* solo en la red de casa, porque la contraseña viaja entonces legible. Docs abre solo la carpeta indicada y, si quieres, marca con una etiqueta los correos recogidos.
- **Carpetas** (administradores): una carpeta compartida del escáner montada en el contenedor (por ejemplo \`/consume\`) o una carpeta en la nube por WebDAV. Los archivos nuevos llegan a la bandeja; después Docs los conserva, los mueve o los borra, según lo configurado.
- Si cambian la dirección o el usuario de un buzón o una carpeta, vuelve a introducir la contraseña: nunca va a otro servidor sin preguntar.

## Direcciones de la red de casa

Los buzones, carpetas en la nube, webhooks, ntfy e importaciones llegan a direcciones de internet. Las direcciones de la red de casa (NAS, servidor de correo propio) siguen cerradas hasta que un administrador las añade en [Ajustes › Fuentes](/settings/sources) › **Direcciones de la red de casa**: nombres de host, direcciones o redes enteras, separados por comas (por ejemplo \`nas.home.arpa, 192.168.178.0/24\`). \`DOCS_ALLOW_INTERNAL_HOSTS\` en \`.env\` completa la lista.

## Direcciones propias y remitentes permitidos

En [Ajustes › Fuentes](/settings/sources) cada persona mantiene dos listas (los administradores pueden editar las de todos):

- **Direcciones de correo propias**: las direcciones desde las que escribe (por ejemplo \`anna@gmx.de\`, \`anna.schmidt@gmail.com\`). Cada una pertenece a una sola persona; Docs rechaza una dirección que ya es de otra persona. Indican a Docs quién reenvía un correo.
- **Remitentes permitidos**: otros cuyos correos pueden llegar para usted, como \`rechnung@stadtwerke.de\` o un dominio entero \`@stadtwerke.de\`. Varias personas pueden indicar el mismo remitente.

## Dirección de la bandeja común

Los correos a \`eingang@docs.example.com\` (o \`inbox@…\`; los administradores fijan los nombres) van a la [bandeja común](/help/scan): la carta adjunta decide el destinatario, como con el escáner central; lo seguro va directo al destinatario, lo dudoso espera. Solo se aceptan remitentes registrados.

## Reenviar con @nombre y #etiqueta

Cuando reenvía un correo desde una de **sus direcciones propias**, escriba \`@nombre\` y \`#etiqueta\` en el **asunto** o en las **primeras líneas** del correo (encima de la parte reenviada):

- Asunto \`Fwd: Stromrechnung @kristian #steuer\`: va al espacio de Kristian con la etiqueta *Steuer*.
- \`@haushalt\`: a la entidad Hogar; \`#auto #versicherung\`: dos etiquetas.

\`@nombre\` es un usuario, un nombre o una entidad (se perdonan pequeñas erratas) y solo vale para un espacio en el que pueda **escribir** (el suyo, una entidad en la que escribe o un espacio personal que alguien le abrió a usted o a su grupo). Dudoso, desconocido o no permitido: el correo espera en la bandeja común (sin ella se rechaza); nunca llega a la persona equivocada. Las marcas de otros remitentes se ignoran. Docs quita las marcas del título y de la nota. Funcionan en cualquier dirección, también en un buzón normal leído por IMAP (allí un \`@nombre\` rechazado deja el correo en el espacio del buzón).

- **GMX / WEB.DE:** *Weiterleiten*, añada \`@nombre #etiqueta\` al final del asunto y envíelo a su dirección de Docs.
- **Gmail:** *Reenviar*, escriba \`@nombre #etiqueta\` en la primera línea encima de «---------- Forwarded message ---------».
- **Outlook / Apple Mail / Thunderbird:** igual, en el asunto o en la primera línea.
`,"./es/paper.md":`# Originales en papel (ASN, cajas)

El papel que conservas recibe un **número de serie de archivo (ASN)** y se guarda estrictamente por orden numérico; el orden por temas está en Docs.

- Pon una etiqueta «ASN 00123» en la primera página antes de escanear: Docs lee el número. O pulsa **Conservar el papel** en un documento: Docs asigna el siguiente número.
- **Cajas:** una caja (como en fileee), por año, por tipo o con reglas propias (por ejemplo etiqueta Coche → caja Coche).
- **Etiquetas** en PDF para las hojas habituales, una **fecha de destrucción** con recordatorio.
- Ajustes: [Clasificación › Papel](/settings/filing).
`,"./es/people.md":`# Personas, espacios, administración

Cada persona tiene un **espacio personal**; las **entidades** (hogar, empresa) tienen miembros. Cada espacio se puede compartir para leer o para escribir, y cada documento pertenece a un espacio. Ajustes: [General](/settings).

## Inicio de sesión

- **Sin inicio de sesión** (\`DOCS_AUTH=none\`, configuración \`examples/single.env\`): Docs funciona para una sola persona, solo en esta máquina.
- **Con inicio de sesión** (\`DOCS_AUTH=local\`): cada persona tiene un usuario y una contraseña (al menos 10 caracteres) e inicia sesión en la tarjeta de inicio de sesión de Docs. \`DOCS_ADMIN_LOGIN\` y \`DOCS_ADMIN_PASSWORD\` en \`.env\` crean el primer administrador (una sola vez; después cambia la contraseña en Docs). El inicio de sesión solo funciona por **https** ([Accesible desde fuera](/help/reach)).
- **Desde internet** (\`DOCS_AUTH_PROXY=authelia\`): las mismas cuentas inician sesión en la página de Authelia, con un segundo factor. Con \`external\` (por ejemplo Authentik), las personas vienen de ese servicio.
- Tras unas cuantas contraseñas erróneas para un usuario desde una dirección (o muchas desde una dirección), cada nuevo intento desde allí espera más, hasta 15 minutos; desde otra dirección la cuenta sigue funcionando, así que nadie puede bloquearla. Esto sobrevive a un reinicio.

## Contraseña y sesiones

- **Persona nueva:** un administrador la crea en [Ajustes › Personas](/settings/people) con nombre, usuario y correo. Una contraseña puesta allí es de un solo uso: la persona elige la suya al iniciar sesión por primera vez. Sin contraseña, elige **Restablecer contraseña** para obtener una de un solo uso.
- **Fijar una contraseña** a otra persona requiere tu propia contraseña. Con Authelia cada persona necesita una dirección de correo.
- **Cambiar tu contraseña:** [Ajustes › General](/settings) › Cambiar contraseña. Tus otros dispositivos cierran sesión.
- **Cerrar sesión** termina esta sesión; **Cerrar sesión en todas partes** termina las sesiones en todos tus dispositivos (por ejemplo, tras perder un móvil). Si iniciaste sesión a través de Authelia, también cierra la sesión allí.
- **Cerrar sesión con escaneos en espera:** Docs pregunta antes: enviarlos ahora, guardarlos para ti (solo se envían cuando vuelvas a iniciar sesión, nunca con otra cuenta) o eliminarlos. Además, el dispositivo olvida tu enlace de entrada y el escaneo empezado.
- **Olvidada:** un administrador elige **Restablecer contraseña** en la persona, en [Ajustes › Personas](/settings/people), y confirma con su propia contraseña. Docs muestra una sola vez una **contraseña de un solo uso**: entrégala en persona. Las sesiones de esa persona terminan; en el siguiente inicio de sesión primero define una contraseña nueva.
- **Ningún administrador puede entrar:** en el servidor \`docker compose exec docs python -m app.auth set-password <login>\`.
- No hay restablecimiento por correo.

## Administración

Los administradores ven el grupo **Administración** en los ajustes: [Personas](/settings/people) (crear, administrador, activa, restablecer contraseña), [IA](/settings/ai), [Copias de seguridad](/settings/backup), [Importar](/settings/import), [Cuarentena](/settings/quarantine) y **Códigos bancarios**. Reciben los avisos sobre copias de seguridad e integridad. Siempre queda al menos un administrador activo.

Con más de una persona, solo los administradores crean, cambian y eliminan las **etiquetas, remitentes, tipos de documento y flujos de trabajo** compartidos; todos los usan. El registro muestra a cada persona solo las entradas de documentos y espacios que puede leer.

## Grupos

Los grupos facilitan organizar los accesos cuando hay muchas personas: en [Ajustes › Personas](/settings/people) › **Grupos** un administrador crea un grupo (nombre, descripción), añade o quita personas y da al grupo derecho de **lectura** o **escritura** sobre entidades. Cada miembro recibe ese acceso; si alguien tiene además un derecho propio, cuenta el más alto. Sacar a una persona de un grupo (o eliminar el grupo) le quita el acceso al instante: listas, búsqueda, Preguntar, contadores, exportación y el agente lo siguen de inmediato.

- Un **espacio personal** solo lo abre a un grupo su propietario: [Ajustes › General](/settings) › el espacio › *Compartir con un grupo*.
- **Servicio de inicio de sesión delante:** con \`DOCS_AUTH_PROXY=external\` (por ejemplo Authentik) un grupo puede *tomar sus miembros del servicio de inicio de sesión*: quien esté allí en el grupo del mismo nombre es miembro en Docs, comprobado en cada inicio de sesión. Con \`authelia\`, Docs manda y escribe los nombres de los grupos en el archivo de usuarios de Authelia (utilizables en sus reglas de acceso).
`,"./es/reach.md":"# Accesible desde fuera\n\n![Vías de acceso: puertos y direcciones, proxy inverso, servicio de inicio de sesión, Docs, servicios, servicios en la nube](/help/architecture.png)\n\nPrincipio: **abrir lo menos posible.** Cada puerto se publica solo en la dirección indicada para él en `.env`. Docker pasa por alto el cortafuegos de la máquina (las reglas de ufw no se aplican), así que esa dirección es el límite real: nunca `0.0.0.0` para la app.\n\n| Configuración | Abierto a internet | Fuera de casa |\n|---|---|---|\n| `single.env` | nada | – |\n| `team-lan.env` | nada | VPN |\n| `team-full.env` | 443 entrada, 25 correo | VPN; entrada, correo |\n| `exposed-caddy.env` | 443 app con Authelia | en todas partes |\n| `exposed-npm.env` | 443 app con Authelia | en todas partes |\n\n## En la red doméstica (Caddy)\n\nDocs solo inicia sesión por **https**; por http simple hacia el servidor responde «se requiere https». Caddy (perfil `caddy`) da a la red doméstica su propia dirección:\n\n1. En `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` y `DOCS_LAN_BIND=` la dirección de esta máquina en la red doméstica (`hostname -I`, por ejemplo `192.168.178.20`).\n2. En el DNS del router (o en el archivo hosts de cada dispositivo): `docs.home.arpa` → esa dirección.\n3. Abre `https://docs.home.arpa:8443`. El certificado procede de la autoridad de certificación propia de Caddy; instala una vez su certificado raíz en cada dispositivo. Obtenlo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Ajustes › Seguridad › Instalar certificado › Certificado de CA*; iPhone: abre el archivo, instala el perfil y actívalo en *General › Información › Ajustes de confianza de certificados*; Windows y macOS: impórtalo como entidad raíz de confianza.\n\nEste sitio tiene su propio puerto (8443), publicado solo en la dirección de la red local. No se fía de la dirección del cliente: detrás de Docker rootless, Docker Desktop, Podman o IPv6, cualquier conexión puede parecer que viene de la red doméstica.\n\nSolo en una red en la que confíes plenamente: `DOCS_INSECURE_COOKIE=1` permite iniciar sesión por `http://<máquina>:8090` simple; la contraseña y la sesión se pueden leer entonces por el camino.\n\n## Fuera de casa con VPN\n\nLa VPN la configuras tú; Docs no necesita nada para ello:\n\n- **Fritzbox / router con WireGuard:** en la Fritzbox «VPN (WireGuard)», conecta el móvil con un código QR. El móvil puede activar la VPN por sí solo cuando no está en la wifi de casa.\n- **Tailscale o Headscale:** en el móvil y en la máquina Docker. El sitio de la red doméstica escucha solo en la dirección local: haz que la máquina anuncie la red doméstica como ruta de subred, o pon en `DOCS_LAN_BIND` su dirección de Tailscale.\n\nSi no se puede acceder a Docs (VPN desactivada, sin red), la app se abre igualmente y pregunta por la VPN. Los escaneos esperan en el dispositivo; si la entrada es pública (`DOCS_INTAKE_URL`), la app también los intenta por tu enlace de entrada personal, y el aviso solo dice que llegan allí cuando uno ya ha llegado.\n\n## Solo la entrada, pública\n\nEl puerto de entrada recibe escaneos y archivos con un código personal y no muestra nada:\n\n1. En `.env`: perfiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (largo, aleatorio), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. En el DNS: `in.your-domain.com` → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina Docker.\n3. Caddy obtiene el certificado por sí mismo. Tu enlace personal está en [Ajustes › Fuentes](/settings/sources).\n\nEl puerto de entrada en sí se queda en `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy llega a él. Nunca está detrás del servicio de inicio de sesión: el código personal es la llave.\n\n## Toda la app en internet (Authelia)\n\nSolo con un servicio de inicio de sesión delante: **Authelia** (perfil `authelia`) pide la contraseña **y** un segundo factor (app de autenticación o llave de acceso) antes de que se pueda llegar a nada de Docs. En casa sigue la tarjeta de inicio de sesión de Docs: la misma cuenta, la misma contraseña.\n\n1. Parte de `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, los hosts `DOCS_APP_HOST` (la app) y `DOCS_AUTH_HOST` (la página de Authelia) bajo un mismo dominio `DOCS_AUTH_DOMAIN`, y además `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS de ambos hosts → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina. Después `docker compose up -d`; las claves de Authelia se crean solas.\n3. Abre la dirección de la app, inicia sesión en la página de Authelia como administrador y configura el segundo factor. Authelia envía un código de confirmación: por correo si `DOCS_AUTH_SMTP_*` está definido; si no, a un archivo; el primero de todos lo lees en el servidor con `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSin servicio de inicio de sesión (`DOCS_FORWARD_AUTH=off`), el sitio público rechaza todas las peticiones. Los túneles a través de servicios ajenos (p. ej. Cloudflare) no están previstos: rompen el cifrado.\n\n**Dos cosas protegen el acceso:**\n\n- `DOCS_PROXY_SECRET` (créalo con `openssl rand -hex 32`): solo el paso de inicio de sesión de Caddy o NPM lo envía a Docs, y Docs solo acepta a una persona del proxy junto con él. Un host de proxy sin el fragmento de Authelia muestra entonces la tarjeta de inicio de sesión en lugar de entregar la cuenta de alguien. Sin el secreto, Docs no arranca en esta configuración.\n- Un dominio propio para Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con el portal en `auth.docs.example.com`. Cada sitio bajo el dominio de la cookie recibe la cookie de inicio de sesión de Authelia, así que no uses `example.com` si allí funcionan otras cosas.\n\n**Cuánto dura un inicio de sesión:** `DOCS_AUTH_INACTIVITY` (por defecto 1h sin peticiones), `DOCS_AUTH_EXPIRATION` (12h como máximo), `DOCS_AUTH_REMEMBER_ME` (3d con «recordarme»; `-1` lo desactiva). Cuando un inicio de sesión ha caducado, la app instalada va sola a la página de Authelia y después vuelve a la página en la que estaba.\n\n**Enlaces con clave propia:** la suscripción al calendario (`/calendar/…`) y los botones de los recordatorios (`/act/…`) pasan por delante de Authelia, para que el calendario del teléfono pueda obtener los vencimientos desde fuera. Docs firma estos enlaces y caducan; quien tenga uno puede usarlo: renueva el enlace del calendario en [Ajustes › Recordatorios](/settings/reminders) si ha caído en malas manos. Unas semanas antes de que caduque el enlace del calendario, Docs te lo recuerda.\n\n## Personas con Authelia\n\nNadie edita archivos: Docs gestiona las personas y escribe él mismo la lista de usuarios de Authelia.\n\n- **Primer administrador:** desde `.env` en el primer arranque.\n- **Crear, desactivar, hacer administrador:** [Ajustes › Personas](/settings/people), como siempre. Desactivada significa que ya no puede iniciar sesión, ni en la tarjeta de inicio de sesión ni a través de Authelia; las sesiones abiertas terminan.\n- **Contraseña:** una sola contraseña para ambas vías. Un cambio, o un restablecimiento por parte de un administrador (contraseña de un solo uso), vale para las dos a la vez.\n- **Segundo factor:** cada persona lo configura en la página de Authelia (enlace en [Ajustes › General](/settings)). Sin correo, los administradores encuentran los códigos en Ajustes › Personas › **Mensajes de inicio de sesión** y los entregan en persona.\n- **En Docs:** espacios, entidades, membresías, administradores. **En Authelia:** el segundo factor y el inicio de sesión desde fuera.\n- **Dirección de correo:** necesaria para cada persona, porque Authelia envía allí los códigos del segundo factor.\n- **Restablecer, desactivar, «Cerrar sesión en todas partes»:** Docs también termina las sesiones de Authelia que ha visto. Límite: Authelia no le dice a Docs cuándo inició sesión una sesión; Docs se guía por cuándo la vio por primera vez. Una sesión que antes nunca llegó a Docs, y su uso en otros sitios bajo el mismo dominio de cookie, duran hasta que Authelia las termine: mantén «recordarme» corto.\n- **Otros servicios:** Authentik (como en la Werkbank) con `DOCS_AUTH_PROXY=external` y `DOCS_FORWARD_AUTH=authentik`; las personas se gestionan entonces en Authentik y Docs incorpora a cada una en su primera visita. Un directorio de usuarios con interfaz web como LLDAP (contenedor propio) puede estar detrás de Authelia o Authentik.\n\n## Nginx Proxy Manager\n\nPerfil `npm` (plantilla `exposed-npm.env`), se gestiona en el navegador en `http://127.0.0.1:81` en la máquina (desde otro sitio: `ssh -L 81:127.0.0.1:81 <máquina>`). Su primer inicio de sesión `admin@example.com` / `changeme` es de conocimiento público: cambia enseguida correo y contraseña. Luego tres proxy hosts, cada uno con «Request a new SSL Certificate», «Force SSL» y «HSTS», y en *Advanced* el texto del archivo de la carpeta `npm/`:\n\n| Host | Reenviar a | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| entrada | `intake`, 8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` también envía `DOCS_PROXY_SECRET` (`authelia-init` lo escribe para NPM a partir del `.env`). Úsalo en cada host de proxy hacia `docs` que pase por Authelia; un host sin él no puede nombrar a ninguna persona.\n\nNPM sirve todos los hosts en su puerto público 443; un host para la red doméstica también sería accesible desde internet. En casa usa la dirección de Authelia, o elige Caddy, que sirve la red doméstica en un puerto propio.\n\n## Compartir desde el móvil\n\n- **Android:** la app instalada aparece en el menú de compartir; los archivos compartidos llegan a la bandeja. Tienes que haber iniciado sesión; si no, Docs te pide que inicies sesión y vuelvas a compartir.\n- **iPhone:** Apple no deja entrar a las aplicaciones web en el menú de compartir. Ayuda un atajo: en la app *Atajos* crea uno, activa «Mostrar en la hoja de compartir» (archivos, imágenes, PDF), acción *Obtener contenido de URL*: URL = tu enlace de entrada + `/capture`, método *POST*, cuerpo de la solicitud *Formulario*, campo `pdf` de tipo *Archivo* = *Entrada del atajo*. Así «Docs» aparece en el menú de compartir, también sin VPN.\n","./es/reminders.md":`# Recordatorios

En [Ajustes › Recordatorios](/settings/reminders) eliges dónde te llegan los recordatorios: correo electrónico, push al móvil, Telegram, WhatsApp, ntfy, webhook. También hay una **suscripción de calendario** para el móvil con todos los vencimientos pendientes y los plazos de los contratos.

- Telegram, WhatsApp, ntfy y los webhooks pasan por servidores de terceros; por eso los mensajes allí son **breves** por defecto (sin título, importe ni nombres).
- En los espacios con varias personas, el recordatorio le llega a todo el que puede escribir, cada uno por sus propios canales.
- Una copia de seguridad programada que falla también llega así a los administradores.
- La dirección del calendario es la llave de estas fechas: guárdala para ti. Vale un año (la página muestra hasta cuándo); **Nueva dirección del calendario** crea otra en cualquier momento y la anterior deja de funcionar al instante.
`,"./es/scan.md":`# Escanear con el móvil y el PC

En [Escanear](/scan) fotografías papel; Docs encuentra las esquinas, endereza y recorta. Puedes ajustar el marco con la lupa y elegir un filtro (color, grises, blanco y negro). Varias páginas forman un solo PDF.

- **Hacer foto** abre la cámara del móvil (en vistas incrustadas, a veces la galería).
- **Cámara en directo** muestra la imagen de la cámara en la propia página y sigue abierta para varias páginas.
- **En el PC:** arrastra fotos al recuadro o usa la webcam.
- Sin conexión, los escaneos esperan en el dispositivo y se suben después. Si Docs rechaza alguno (demasiado grande, enlace ya no válido…), se queda con su motivo en **Escaneos en espera** en esta página: reintentar, guardar como PDF o eliminar.
- Las fotos originales se guardan junto al PDF; sus metadatos (EXIF), solo si así lo eliges.

## Escáner central: bandeja común

Un administrador marca una carpeta de origen como **bandeja común** en [Ajustes › Fuentes](/settings/sources) (por ejemplo la carpeta donde escribe el escáner de la oficina). Docs lee el **destinatario** en el bloque de dirección de cada carta y lo compara con las personas y entidades que conoce y con las formas de escribirlo que ya aprendió.

- **Seguro** (un nombre encaja claramente y ningún otro): el documento va directamente al espacio de esa persona o entidad; nadie más lo ve.
- **Dudoso:** espera en la **[bandeja común](/shared-inbox)**. Un clic en *A …* lo asigna (con deshacer); Docs aprende cómo se escribe ese destinatario (por ejemplo «Familie S.») y la próxima vez envía esas cartas allí por sí mismo.
- **Destinatario equivocado:** en el documento, *Destinatario equivocado* lo devuelve a la bandeja común; después, esas cartas siempre esperan allí.
- Quién ve la bandeja común se ajusta: **solo administradores** (por defecto) o **todos los miembros**. Nadie más ve nunca sus documentos.

## Carpeta de entrega personal

Con **Carpetas de entrega personales** activado (administradores, [Ajustes › Fuentes](/settings/sources)) Docs crea \`/consume/personal/<login>/\` para cada persona activa. Lo que llega allí –por ejemplo desde un perfil del escáner «Escanear para Anna»– va al espacio personal de esa persona; las subcarpetas se convierten en etiquetas (\`Steuer/2026/beleg.pdf\` recibe *Steuer* y *2026*). Su carpeta se muestra en [Ajustes › General](/settings). Los enlaces en la carpeta se rechazan, la ruta no se puede elegir y la carpeta de una persona desactivada se ignora.
`,"./es/security.md":`# Seguridad

## Archivos que llegan de fuera

- **Comprobación al llegar:** el contenido debe corresponder al nombre del archivo; los PDF con JavaScript, acciones al abrirse, archivos incrustados o formularios que envían datos, los archivos de Office con macros y los archivos comprimidos con programas van a la cuarentena en lugar de a la bandeja.
- **Sandbox (opcional):** comprueba y lee cada archivo que llega de fuera en su propio contenedor, sin internet, base de datos ni almacenamiento. Si no responde, el archivo va a cuarentena.
- **Cuarentena:** los archivos que parecen peligrosos o no se pudieron comprobar se apartan en lugar de archivarse. Los administradores los ven en [Ajustes › Cuarentena](/settings/quarantine) con motivo y origen, y los **liberan** (pasan a ser un documento en la bandeja) o los **descartan**. Un agente de IA solo puede proponer una liberación; una persona la confirma en [Tareas](/tasks).
- **Antivirus (opcional):** ClamAV junto al sandbox, sin internet; un ayudante aparte obtiene las firmas.
- **Correo:** los remitentes permitidos se reconocen solo por la dirección del remitente (From), sin SPF ni DKIM; ver [Correo](/help/mail).

## Inicio de sesión y sesiones

- Las contraseñas se guardan como hash scrypt; el inicio de sesión solo funciona por https; la cookie de sesión es HttpOnly y SameSite=Strict.
- Del servicio de inicio de sesión que va delante (Authelia, Authentik), Docs toma a la persona solo en las peticiones que llegan a través de Caddy o Nginx Proxy Manager de este stack (o de una dirección de \`DOCS_TRUSTED_PROXIES\`); las mismas cabeceras desde cualquier otro sitio se ignoran.
- Docs solo acepta a esa persona junto con el secreto compartido \`DOCS_PROXY_SECRET\`, que solo envía el paso de inicio de sesión de Caddy o NPM; un host de proxy sin él recibe la tarjeta de inicio de sesión. Tras restablecer una contraseña, desactivar a alguien o «Cerrar sesión en todas partes», Docs también rechaza las sesiones del servicio de inicio de sesión que vio antes.
- Las contraseñas incorrectas se cuentan por usuario **y** dirección, así que nadie más puede bloquear una cuenta; como mucho se comprueban dos contraseñas a la vez.
- Las sesiones se guardan en el servidor: cerrar sesión (o cerrar sesión en todas partes) las termina al instante, un cambio de contraseña termina todas las demás sesiones y desactivar a una persona termina las suyas.
- Las contraseñas erróneas frenan: tras unas cuantas, cada nuevo intento espera más, hasta 15 minutos.
- Compartir con Docs (\`/share\`) y la documentación de la API (\`/docs\`) requieren una persona con sesión iniciada.
- Con varias personas, solo los administradores cambian las etiquetas, remitentes, tipos de documento y flujos de trabajo compartidos; el registro muestra a cada persona solo lo que puede leer.
- Desde internet, Authelia pide contraseña y segundo factor antes de llegar a Docs ([Accesible desde fuera](/help/reach)).

## Alcance

- Cada puerto se publica solo en su propia dirección; Docker pasa por alto el cortafuegos de la máquina, así que esa dirección es el límite real.
- **Red doméstica:** el puerto propio de Caddy en la dirección local. **Fuera de casa:** una VPN, o la app detrás de Authelia. **Solo la entrada:** escaneos con código personal, nada que ver.

## En los contenedores

- Docs, sandbox, puerto de entrada y receptor de correo: sistema de archivos de solo lectura, sin privilegios adicionales, usuario 10001, un \`/tmp\` de tamaño limitado, límites de memoria y procesos.
- Caddy, Authelia, los modelos de lenguaje y el lector de IA también funcionan en solo lectura y sin privilegios; el lector de IA y el antivirus no tienen internet.
- Nginx Proxy Manager necesita root; su primer inicio de sesión es de conocimiento público: cámbialo enseguida.

Los originales nunca se modifican; cada cambio queda en el registro (con una cadena de sumas de comprobación).
`,"./es/stack.md":`# Bandeja y archivado

La bandeja es la entrada: cada documento nuevo que aún no está archivado. Docs lee el texto (capa de texto o, si no la hay, reconocimiento de texto) y sugiere título, fecha, importe, vencimiento, remitente, tipo y etiquetas. Cada sugerencia indica si se ha **encontrado en el texto** o si hay que **revisarla**.

## Decidir

- Con el foco en la tarjeta o en la página (no mientras escribes en un campo): **→** o **↵** acepta las sugerencias y archiva, **←** pone el documento al final (más tarde), **Supr** lo mueve a la papelera.
- **Z** (o Ctrl/⌘+Z) deshace la última decisión; el documento vuelve a estar arriba.
- Las cifras **1–9** aceptan sugerencias de etiquetas sueltas.
- Al archivar solo se toman los valores encontrados con seguridad; las sugerencias «revísalo» quedan abiertas hasta que las aceptes.
- En el móvil desliza la tarjeta con el dedo: a la derecha = archivar, a la izquierda = más tarde. La papelera es el botón de la tarjeta; con el ratón no se desliza.

## Cambiar valores

Un toque en un valor (importe, vencimiento, tipo, remitente…) acepta la sugerencia; un segundo toque o el lápiz ✎ lo abre para editarlo. ↵ o salir del campo guarda, Esc cancela. Los valores cambiados llevan «✎ por ti».

## Vista grande

Un clic en la vista previa muestra el documento en grande dentro de la app, con todas las páginas y zoom; desde ahí también se abre en una pestaña nueva o se descarga.

## En el móvil y en ventanas estrechas

El documento ocupa toda la tarjeta y los detalles flotan encima, translúcidos. El asa de la parte superior del panel los pliega hasta dejar el título y los botones cuando quieres ver más del documento.

Las palabras desconocidas nunca se crean sin avisar; las etiquetas nuevas solo aparecen cuando las aceptas.
`,"./es/start.md":`# Primeros pasos

Docs guarda tus papeles y archivos. Todo lo nuevo llega primero a la **bandeja**; allí revisas las sugerencias y archivas. Encuentras las cosas con la **búsqueda, las etiquetas y las vistas**: no hay carpetas.

- **Traer:** el botón Subir, arrastrar archivos a la ventana, escanear con el móvil, un correo a tu dirección, un buzón, una carpeta de red o una importación desde Paperless-ngx o Papra.
- **Archivar:** en la [bandeja](/) acepta las sugerencias (tecla ↵) o corrígelas.
- **Encontrar:** busca arriba, también con una pregunta («¿Cuándo vence el seguro del coche?»), o abre una vista en [Documentos](/documents).
- **Hacer:** [Tareas](/tasks) muestra lo que vence (por ejemplo facturas sin pagar con fecha de vencimiento).
`,"./es/workflows.md":`# Flujos de trabajo y tareas

Los flujos de trabajo son una caja de herramientas: **cuando** ocurre algo **y** se cumplen las condiciones, **entonces** se ejecutan acciones. Configúralos en [Ajustes › Flujos de trabajo](/settings/workflows). Con varias personas, los administradores cambian los flujos compartidos.

- **Desencadenantes:** llega un documento, se archiva, se pone una etiqueta, se acerca una fecha, un ritmo (a diario, semanalmente, mensualmente), un botón.
- **Acciones:** añadir o quitar etiquetas, rellenar un campo (por ejemplo today, today+14, la sugerencia), recordar, escribir en el registro.
- Los **botones** (por ejemplo «Pagado») aparecen en cada documento al que se ajustan sus condiciones, también como enlace en los recordatorios.
- Plantillas de serie: *Detectar factura, Recordar antes del vencimiento, Pagado*; desactivadas *Documentos sin procesar* y *Destruir papel*.
`,"./fr/accounts.md":`# Contrats et comptes

Sous [Contrats et comptes](/accounts), Docs rassemble ce qui appartient à un contrat\xA0: **compte, crédit, retraite, assurance, épargne**.

- **Documents\xA0:** tout ce qui mentionne le numéro de contrat ou l’IBAN s’y rattache automatiquement\xA0; les autres documents peuvent être liés à la main.
- **Historique\xA0:** les valeurs tirées des documents – solde de chaque relevé, retraite prévue de chaque relevé annuel, capital restant dû de chaque relevé annuel de crédit, valeur de rachat. Rien n’est calculé\xA0; les valeurs tirées du texte sont des **propositions** (point creux dans le graphique), les soldes issus des fichiers de relevé sont confirmés tout de suite.
- **Échéances\xA0:** la date limite de résiliation et la fin du contrat vont dans le calendrier du téléphone et deviennent des rappels.

## Comptes

Les comptes sont des contrats de type « compte ». Leur valeur est le **dernier solde connu** d’après un relevé. Les opérations proviennent de **fichiers de relevé** (CAMT.053/052, MT940, CSV de la banque en ligne). Docs ne se connecte jamais à une banque.

- Après un import, Docs propose quelle opération correspond à quelle facture ouverte (montant et devise, numéro de facture, référence de paiement, IBAN, nom, date). **Uniquement des propositions :** vous confirmez, puis la facture est payée.
- « Sans justificatif » liste les opérations sans reçu ; liez-en un ou marquez « n’a pas besoin de justificatif ».
- **Virement :** cochez des factures ouvertes, vérifiez-les, créez un fichier **pain.001** et chargez-le dans votre banque en ligne. Les fichiers SEPA sont **uniquement en euros**.
- **Code QR** à côté de chaque facture ouverte pour l’application bancaire : le **GiroCode** pour les paiements en euros, la **QR-facture suisse** pour CHF ou EUR vers un IBAN suisse ou liechtensteinois (adresse du bénéficiaire et référence QR ou RF saisies une fois sur la facture). **Lire le code QR** reprend dans le bloc de paiement une QR-facture ou un GiroCode imprimé sur la facture scannée.
- **Vérification de l’IBAN** pour tous les pays IBAN, hors ligne : longueur, structure et chiffres de contrôle ; pour 13 pays (p. ex. France, Italie, Espagne, Belgique, Pologne) aussi la clé du numéro de compte. Le nom de la banque et le BIC proviennent de l’annuaire bancaire intégré (Allemagne, Autriche, Suisse, France, Italie, Espagne, Pays-Bas, Belgique, Royaume-Uni et d’autres). Pour les IBAN allemands, un administrateur peut charger le fichier des codes bancaires de la Bundesbank (TXT de bundesbank.de) sous [Réglages › Codes bancaires](/settings/bank-codes) ; il prime et ajoute la localité. Docs vérifie aussi votre historique et avertit quand un correspondant connu a soudain un nouvel IBAN. La vraie vérification du bénéficiaire est faite par votre banque.

## Devises

Chaque compte et chaque contrat a une **devise** (EUR, CHF, GBP, …). Les montants s’affichent avec leur devise au format de votre langue. Les opérations gardent la devise du relevé.

## CSV de n’importe quelle banque

Chaque banque écrit son CSV différemment. Docs reconnaît les formats courants d’Allemagne, d’Autriche, de Suisse, de France, des Pays-Bas, d’Italie et d’Espagne. Pour un format inconnu, il affiche les premières lignes et demande une fois quelle colonne est la date, le montant (ou débit et crédit), le nom, l’IBAN, le libellé et la référence, comment dates et montants sont écrits, le séparateur et la ligne d’en-tête. Docs **mémorise les colonnes par compte** ; « Oublier les colonnes CSV » si la banque change son export.

## Pays et année fiscale

Sous [Réglages](/settings) › Pays, vous indiquez où vous déclarez vos impôts (sans réglage, Docs le déduit de votre langue). Les vues « Impôts année dernière » et « Impôts cette année » suivent son **année fiscale** : Royaume-Uni à partir du 6 avril, Australie à partir du 1er juillet, Nouvelle-Zélande, Inde et Hong Kong à partir du 1er avril, Afrique du Sud à partir du 1er mars, partout ailleurs l’année civile.
`,"./fr/ai.md":`# IA et agent (abonnement)

Sous [Paramètres › IA](/settings/ai), vous choisissez un service pour chaque tâche\xA0: **suggestions, questions, reconnaissance de texte, recherche sémantique**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service.
- **Agent (abonnement)\xA0:** Claude Code, Codex ou OpenCode avec votre abonnement au lieu d’une clé API. Installez-le et connectez-vous directement dans les paramètres (terminal avec un lien cliquable). L’agent n’a ni shell ni fichiers\xA0; avec les outils de Docs, il agit comme la personne qui pose la question, ne voit que ce qu’elle peut voir et ne modifie que par proposition. Un abonnement est personnel.
- **Son propre conteneur :** avec Compose, l’agent tourne dans le conteneur \`agent\` (ajoutez le profil \`agent\` à \`COMPOSE_PROFILES\`), sans les données, la base de données ni le \`.env\` de Docs. Docs n’y lance que les commandes prévues (exécuter, installer, se connecter, se déconnecter, état) ; avec les outils de Docs activés, l’agent ne les atteint qu’avec un jeton de courte durée. Sans Compose (pour essayer, Windows), il tourne dans le processus de Docs, à côté de ses données – la page des paramètres l’indique.
- Les services hors de votre réseau ne fonctionnent qu’après avoir confirmé que le contenu des documents y est envoyé.
## Outils d’IA sur cet ordinateur (application de bureau)

Le Docs propre à l’application de bureau n’apporte aucun modèle d’IA : au choix, les fournisseurs extérieurs, votre propre service (un Ollama ou LM Studio que vous faites tourner vous-même, comme *service propre*) et les agents de votre abonnement – les services Compose n’y sont pas proposés.

Avec l’[application de bureau](/help/desktop) en mode *Seulement cet ordinateur*, les outils d’IA locaux atteignent Docs via MCP à l’adresse \`http://127.0.0.1:<port>/mcp\` avec une clé. L’application montre l’adresse, la clé et des réglages prêts à l’emploi pour Claude Code (\`claude mcp add …\`), Claude Desktop et d’autres clients MCP sous *Cet ordinateur › Connecter des outils d’IA* ; **Renouveler le jeton** exclut l’ancienne clé. La clé ouvre tous les documents de ce Docs – gardez-la comme un mot de passe.

Les agents de votre abonnement (Claude Code, Codex, OpenCode) tournent dans ce mode à l’intérieur de Docs et ont besoin de **Node.js** sur l’ordinateur ; l’application ne le fournit pas. S’il manque, [Réglages › IA](/settings/ai) l’indique – installez-le depuis [nodejs.org](https://nodejs.org/).
`,"./fr/backup.md":`# Sauvegarde

Une sauvegarde est un **dossier lisible** qui s’ouvre sans Docs\xA0:

\`\`\`
2026-12-11_023000_full/
├─ index.html          recherche, étiquettes, années – à ouvrir dans un navigateur
├─ index.csv           une ligne par document
├─ docs.json           toutes les métadonnées (pour restaurer et importer ailleurs)
├─ files/<espace>/<année>/<date>_<titre>.pdf   les originaux, bit pour bit
├─ database/           copie de la base de données (SQLite seulement)
├─ checksums.sha256    sommes de contrôle : sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

Tout se trouve sous [Paramètres › Sauvegardes](/settings/backup) (administrateurs).

## Sauvegardes planifiées

- **Rythme\xA0:** chaque jour, chaque semaine ou chaque mois à une heure donnée. Les créneaux manqués pendant que Docs était arrêté sont rattrapés au prochain démarrage.
- **Complète ou différentielle\xA0:** en mode complet, chaque sauvegarde contient tous les fichiers. Le mode différentiel fait une sauvegarde complète chaque semaine ou chaque mois et, entre les deux, seulement ce qui a été ajouté (\`..._diff\`, qui renvoie à la sauvegarde complète posée à côté).
- **Rotation\xA0:** les N sauvegardes complètes les plus récentes restent avec leurs différentielles\xA0; les plus anciennes sont supprimées. Les sauvegardes faites à la main ne sont jamais supprimées.

## Destination

- **Dossier de sauvegarde\xA0:** son propre volume dans Compose (\`DOCS_BACKUP_PATH\`), de préférence sur un autre disque ou un partage NAS.
- **WebDAV\xA0:** Nextcloud, ownCloud, la plupart des NAS – l’adresse du dossier, l’utilisateur, le mot de passe.
- **rclone\xA0:** OneDrive, SharePoint (Microsoft 365), S3, SFTP et bien d’autres. Configurez-le avec \`docker compose exec docs rclone config\`, puis saisissez \`remote:folder\`. Pour le cloud d’autres fournisseurs, utilisez un remote **crypt**\xA0: les fichiers sont chiffrés avant de quitter la maison.
- «\xA0Vérifier la destination\xA0» teste que la destination est joignable et accessible en écriture.

## Intégrité des données

Avant chaque sauvegarde, Docs relit chaque original et le compare à la somme de contrôle conservée depuis son enregistrement\xA0; la chaîne du journal et les sauvegardes les plus récentes sont vérifiées aussi. En option, cette vérification tourne aussi selon son propre rythme.

- Si la vérification trouve quelque chose, la sauvegarde a quand même lieu (tout ce qui est intact est sauvegardé, les fichiers endommagés sont listés dans \`docs.json\`), mais **les anciennes sauvegardes ne sont pas supprimées** tant que tout n’est pas rentré dans l’ordre.
- Les constats et les sauvegardes échouées parviennent aux administrateurs par leurs [canaux de rappel](/settings/reminders).

## Restaurer

- **Dans l’app\xA0:** «\xA0Restaurer\xA0» à côté d’un jeu ramène chaque document qui manque ici – mêmes identifiants, étiquettes, texte et état de corbeille. Rien n’est écrasé ni supprimé.
- **Revenir entièrement à un état** (tout remplacer)\xA0: arrêtez Docs, videz le volume de données, puis \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Avec SQLite, la copie de la base de données est utilisée\xA0; avec PostgreSQL, tout est reconstruit à partir de \`docs.json\`. Pour un jeu différentiel, indiquez le jeu différentiel\xA0; son jeu complet doit se trouver à côté.
- **Ailleurs\xA0:** \`docs.json\` et \`SPEC.md\` décrivent tout ce dont un autre programme (ou une IA) a besoin pour reprendre les documents.
`,"./fr/desktop.md":`# Application de bureau

L’application de bureau pour **Windows, Linux et macOS** affiche Docs dans sa propre fenêtre et ajoute ce qu’un navigateur ne sait pas faire : un **dossier surveillé**, **Envoyer vers › Docs**, le **scanner** et une icône dans la **zone de notification**. Elle fonctionne selon l’un de deux modes, choisi au premier démarrage :

- **Se connecter à un serveur Docs :** Docs tourne sur un serveur, un NAS ou dans votre entreprise ; l’application est un client. Choisissez-le si Docs est déjà installé quelque part ou si plusieurs personnes l’utilisent.
- **Seulement cet ordinateur :** l’application démarre son propre Docs en arrière-plan – pas de serveur, pas de Docker, pas de connexion. Les documents restent dans votre dossier utilisateur. Choisissez-le pour essayer Docs ou si vous êtes seul à l’utiliser sur ce PC. Voir [Passer à un serveur](/help/desktop#passer-a-un-serveur).

## Profils

Chaque compte de l’ordinateur a ses propres réglages. Si plusieurs personnes partagent un compte, ajoutez un **profil** par personne : chacun a sa propre adresse Docs, sa propre connexion et son propre dossier surveillé. Les profils se changent dans la fenêtre et dans la zone de notification ; un fichier du dossier d’un profil ne va jamais que dans le Docs de cette personne.

## Connexion

Pour un profil serveur, l’application ouvre Docs ; connectez-vous comme d’habitude. Docs demande alors **Connecter l’application de bureau ?** et affiche un code – l’application affiche le même. Après **Connecter**, l’application reçoit sa propre clé : elle peut **seulement déposer des fichiers dans votre espace personnel**, rien d’autre (ni lire, ni rechercher). Sous [Réglages](/settings) › *Application de bureau* vous voyez vos applications connectées et en retirez une avec **Déconnecter** ; *Se déconnecter partout* et la réinitialisation du mot de passe y mettent fin aussi. La clé est conservée dans le trousseau du système.

Avec un service de connexion en amont (Authelia), seuls les chemins d’envoi de l’application le traversent ; Docs vérifie lui-même la clé. Avec Authentik, ajoutez \`^/api/v1/device/(claim|me|upload|disconnect)$\` aux chemins sans authentification.

## Dossier surveillé

Chaque profil propose \`Documents/Docs/<nom>\` ; vous pouvez en choisir un autre. Les nouveaux fichiers qui y arrivent vont dans Docs, **les sous-dossiers deviennent des étiquettes**. Ensuite un fichier passe dans le sous-dossier **Envoyé** (dans la langue du moment de la création) ; les fichiers refusés dans **Docs-abgelehnt**. Un fichier encore en cours d’écriture n’est pris que lorsqu’il ne change plus. **Hors ligne**, les fichiers attendent simplement et partent plus tard. La zone de notification met les dossiers surveillés en pause.

## Envoyer vers et Ouvrir avec

- **Windows :** clic droit sur des fichiers › **Envoyer vers › Docs**, ou *Ouvrir avec › Docs*.
- **Linux :** *Ouvrir avec › Docs* dans le gestionnaire de fichiers.
- **Ligne de commande :** \`docs-desktop --send fichier1.pdf fichier2.jpg\`.

Les fichiers vont au profil marqué *utilisé pour « Envoyer vers » et le scanner* ; les originaux restent à leur place.

## Scanner

- **Windows :** WIA – les scanners de presque tous les fabricants. Choisissez le scanner, numérisez une ou plusieurs pages (aussi depuis le chargeur) ; elles deviennent **un seul PDF**. TWAIN n’est pas proposé : WIA couvre les mêmes appareils.
- **Linux, macOS :** avec le programme \`scanimage\` (paquet *sane-utils*, sur macOS *sane-backends* via Homebrew), une page par clic. Sans lui, la numérisation est désactivée.

Les PDF existants ne sont jamais modifiés ; une numérisation devient un nouveau PDF sans recompresser les images.

## Seulement cet ordinateur

Docs tourne sur \`http://127.0.0.1:<port>\` et ne répond qu’à cet ordinateur. Les autres comptes et programmes de l’ordinateur n’obtiennent rien sans la clé que l’application garde dans votre trousseau.

- **Port local :** 8765 par défaut (ou le suivant libre). À modifier dans l’application sous *Cet ordinateur* ; si le port est occupé au démarrage, l’application le dit et en propose un libre.
- **Reconnaissance de texte :** l’allemand et l’anglais sont fournis avec l’application sous Windows ; d’autres langues sous [Réglages](/settings) › Administration › *Langues de la reconnaissance de texte*. Sous Linux et macOS, installez Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\` ; macOS : \`brew install tesseract tesseract-lang\`).
- **IA :** l’application n’apporte aucun modèle d’IA. Suggestions, questions, reconnaissance de texte par IA des numérisations difficiles et recherche sémantique utilisent un fournisseur choisi sous [Réglages › IA](/settings/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service (par exemple un Ollama ou LM Studio que vous faites tourner vous-même) – ou les agents de votre abonnement. Le contenu des documents ne part vers un service extérieur qu’après votre confirmation. Sans IA, tout fonctionne avec des règles et l’apprentissage.
- **Outils d’IA** sur cet ordinateur (Claude Code, Claude Desktop, autres clients MCP) : voir [IA](/help/ai).
- Journaux : *Cet ordinateur › Ouvrir les journaux*. Si Docs s’arrête de façon inattendue, l’application le redémarre.

## Passer à un serveur

Il n’y a aucune synchronisation entre les deux modes. Pour déménager :

1. Dans le Docs de l’application : [Réglages › Sauvegarde](/settings/backup) – créez un jeu de sauvegarde.
2. Installez Docs sur le serveur et restaurez-y le jeu de sauvegarde ([Sauvegarde](/help/backup)).
3. Dans l’application : ajoutez un profil **Se connecter à un serveur Docs**, puis supprimez le profil *Cet ordinateur* (ses données restent dans votre dossier utilisateur jusqu’à ce que vous les supprimiez).

## Installation

Les programmes d’installation pour Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`, AppImage) et macOS (\`.dmg\`, Apple silicon et Intel) se trouvent sur la page des versions. Ils ne sont pas encore signés : Windows SmartScreen demande une fois (*Informations complémentaires › Exécuter quand même*) ; sur macOS, ouvrez l’application la première fois par clic droit › **Ouvrir** (ou *Réglages Système › Confidentialité et sécurité › Ouvrir quand même*).
`,"./fr/documents.md":`# Rechercher, filtrer, demander

[Documents](/documents) affiche d’abord vos **vues** sous forme de tuiles\xA0: d’origine *À faire, Impayés, Classés récemment, Impôts cette année, Contrats et assurances, Relevés de compte, Originaux papier, Corbeille* – plus les vôtres.

- **Recherche** en haut\xA0: mots, sens ou les deux. Si la saisie ressemble à une question, l’IA répond au-dessus des résultats, avec les sources [1], [2].
- **Filtres** à gauche (téléphone\xA0: le bouton «\xA0Filtres\xA0»)\xA0: statut, groupes d’étiquettes, correspondants, types, boîtes. Plusieurs filtres se combinent.
- **Enregistrer comme vue** transforme la recherche et les filtres en une nouvelle tuile. Les tuiles peuvent être réordonnées et masquées («\xA0Modifier les vues\xA0»).
- **Exporter en ZIP** télécharge les originaux de tous les résultats de la recherche, des filtres ou de la vue en cours dans un ZIP avec une liste (CSV). Au-delà de 5 000 documents (\`DOCS_EXPORT_MAX\`), le fichier contient les premiers et Docs le signale.
- Les longues listes se chargent par morceaux : **Charger plus** à la fin.
`,"./fr/filing.md":`# Étiquettes, correspondants, types

L’ordre vient uniquement des étiquettes. Un document se retrouve sous **chacune** de ses étiquettes.

- **Étiquettes** avec groupes (par exemple *Domaine*\xA0: maison, voiture, assurance) et **statut** (à faire, fait, important, impayé, payé, impôts).
- **Correspondants** (HDI, Sparkasse …) et **types de document** (facture, contrat …).
- Chaque étiquette a une **règle de correspondance**\xA0: apprise (automatique), mots, expression exacte ou expression régulière. Les suggestions en découlent.
- Modifier, fusionner, supprimer\xA0: [Paramètres › Classement](/settings/filing). Avec plusieurs personnes, seuls les administrateurs modifient les libellés communs\xA0; tout le monde les utilise.
`,"./fr/import.md":`# Importer depuis Paperless-ngx et Papra

Sous [Paramètres › Import](/settings/import) (administrateurs), vous reprenez des documents depuis Paperless-ngx, Papra ou une sauvegarde Docs – avec étiquettes, correspondants, types, texte, ASN, notes et champs personnels. Les fichiers restent identiques bit pour bit, le texte existant est repris (pas de seconde reconnaissance de texte). Ce qui est déjà ici est ignoré, si bien qu’une deuxième exécution n’ajoute que les nouveautés. Les documents importés comptent comme classés\xA0; les automatisations ne se déclenchent pas pour eux.

D’abord **Vérifier** (compte ce qui est présent), puis **Lancer l’import**. L’import tourne en arrière-plan et peut être arrêté.

## Paperless-ngx\xA0: export (recommandé)

1. Exportez dans Paperless\xA0: \`docker compose exec webserver document_exporter ../export\` (sans \`--passphrase\`\xA0; \`--zip\` fonctionne aussi).
2. Dans le \`.env\` de Docs\xA0: \`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\` – Docs voit le dossier en lecture seule sous \`/import/paperless\`.
3. Import › Paperless-ngx\xA0: export, choisissez le dossier, Vérifier, Lancer.

Sont repris\xA0: titre, contenu, date, correspondant, type, étiquettes avec leur règle de correspondance et leur couleur, ASN, notes et champs personnalisés. Les documents portant l’étiquette de boîte de réception de Paperless arrivent sur la pile. La corbeille seulement si la case est cochée.

## Paperless-ngx\xA0: API

L’adresse et un jeton API (Paperless\xA0: profil › jeton d’authentification API). Le jeton ne sert que pour cette exécution et n’est pas stocké. Pratique quand Paperless tourne sur une autre machine.

## Papra\xA0: dossier de données

Papra n’a pas d’export propre\xA0; Docs lit directement son dossier de données\xA0:

1. Dans le \`.env\` de Docs\xA0: \`PAPRA_IMPORT_DIR=/path/to/papra/app-data\` (le dossier avec \`db/\` et \`documents/\`).
2. Import › Papra\xA0: dossier de données, Vérifier, Lancer.

Les fichiers que Papra garde chiffrés ne passent que par l’API.

## Papra\xA0: API

L’adresse et une clé API avec les permissions \`organizations:read\`, \`documents:read\` et \`tags:read\` (Papra\xA0: paramètres › clés API). Toutes les organisations du compte sont reprises.

## Sauvegarde Docs

Un jeu de sauvegarde sous \`/import\` ou dans le dossier de sauvegarde – pour passer d’une installation à une autre ou en fusionner deux.
`,"./fr/install.md":`# L’app sur le téléphone

Docs est une application web (PWA)\xA0: ouvrez-la dans le navigateur et choisissez **Sur l’écran d’accueil**. L’installation exige **https** – à la maison l’adresse de Caddy, avec son certificat racine sur le téléphone, voir [Accessible de l’extérieur](/help/reach).

- **À la maison\xA0:** ouvrez l’adresse sur le réseau domestique et installez\xA0; en déplacement, les numérisations attendent sur le téléphone.
- **En déplacement** avec un VPN, ou via Authelia quand l’app est sur Internet\xA0: l’app complète, partout.
- **App de dépôt\xA0:** votre lien de dépôt comme app à part – seulement numériser et envoyer.
- Sur le téléphone\xA0: en bas Pile, Documents, Numériser, Tâches et **Plus** (contrats et comptes, paramètres, aide, **Téléverser des fichiers** et les numérisations en attente s’il y en a).
- **Numérisations en attente\xA0:** celles qui n’ont pas encore atteint Docs sont listées avec leur motif sous [Numériser](/scan)\xA0; leur nombre s’affiche sur Numériser dans la barre. Pour chacune\xA0: réessayer, enregistrer en PDF ou supprimer.

## Sur le serveur

Le conteneur Docs tourne sous l’utilisateur 10001. Les dossiers de la machine dans lesquels il écrit – le dossier du scanner (\`./consume\`) et le dossier de sauvegarde (\`./backups\`) – doivent appartenir à cet utilisateur, sinon les sauvegardes et «\xA0déplacer après reprise\xA0» échouent. Une fois, dans le dossier de Docs\xA0:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Montez un partage NAS avec \`uid=10001\`. Les dossiers d’import doivent seulement être lisibles.
## Application de bureau

Pour Windows, Linux et macOS il existe aussi une [application de bureau](/help/desktop) avec dossier surveillé, *Envoyer vers › Docs*, scanner et icône dans la zone de notification. Au premier démarrage, vous choisissez :

- **Se connecter à un serveur Docs** – Docs tourne sur un serveur ou un NAS (cette page) ; l’application est un client. Pour plusieurs personnes et un accès de partout.
- **Seulement cet ordinateur** – l’application démarre son propre Docs, sans serveur, Docker ni connexion. Pour essayer ou pour une personne sur un PC. Reconnaissance de texte avec Tesseract ; IA seulement via un fournisseur de votre choix ou votre agent d’abonnement – aucun modèle d’IA sur le PC. Plus tard, vous pouvez [passer à un serveur](/help/desktop#passer-a-un-serveur) avec un jeu de sauvegarde.
`,"./fr/languages.md":"# Langues\n\nDocs parle anglais, allemand, français, espagnol, italien, chinois et japonais. Changez la langue sous [Paramètres › Général](/settings)\xA0; sans choix, Docs suit le navigateur.\n\n## Ajouter une langue\n\nChaque langue est un fichier avec tous les textes et un dossier avec l’aide\xA0:\n\n- `frontend/src/locales/<code>.json` – copiez `en.json`, traduisez les valeurs, gardez les clés. Les textes manquants s’affichent en anglais.\n- `frontend/src/help/<code>/<topic>.md` – un fichier par sujet d’aide, la première ligne `# Title` est le titre. Les sujets manquants s’affichent en anglais.\n- `npm run check-i18n` vérifie les clés, les variables et les formes du pluriel\xA0; `--strict` échoue aussi sur les textes manquants.\n\nLa nouvelle langue apparaît d’elle-même dans le menu et n’est chargée que lorsque quelqu’un la choisit.\n\n## Variables et pluriels\n\n- `{0}`, `{1}` sont remplis par le programme et doivent rester.\n- Les pluriels suivent les règles de la langue\xA0: `{0, plural, one {# page} other {# pages}}`. Les langues qui ont plus de formes ajoutent `few`, `many` …\xA0; les langues sans pluriel (chinois, japonais) n’ont besoin que de `other`. `#` est le nombre.\n- Les dates, montants et tailles sont mis en forme par le navigateur selon la langue – rien à traduire.\n","./fr/mail.md":`# E-mail vers Docs, lien de dépôt

**Adresses de réception\xA0:** envoyez des documents à \`tag1+tag2+name@docs.example.com\`. Les parties deviennent des étiquettes (les fautes de frappe sont reconnues), la dernière partie peut être une personne, une partie peut aussi être un espace (par exemple foyer). Les mots inconnus sont seulement suggérés.

- Seuls les expéditeurs enregistrés pour vous sont acceptés.
- **Le contrôle de l’expéditeur est simple\xA0:** Docs compare uniquement l’adresse d’expédition écrite dans l’e-mail (From), sans SPF ni DKIM. Cette adresse se falsifie facilement – quiconque connaît votre adresse Docs et l’un de vos expéditeurs autorisés peut déposer des documents sur votre pile. Ils arrivent comme documents non vérifiés et ne modifient jamais les documents existants, mais vérifiez un courrier inattendu avant d’agir (payer une facture, par exemple) et gardez l’adresse pour vous. Une boîte fourre-tout via IMAP apporte les filtres anti-spam et anti-usurpation de votre fournisseur de messagerie.
- **Personne inconnue** dans l’adresse (même en tenant compte des fautes de frappe)\xA0: si l’expéditeur appartient à exactement une personne, l’e-mail va à celle-ci\xA0; dans un Docs à une seule personne, à cette personne\xA0; sinon il est refusé et consigné – il n’arrive jamais chez quelqu’un d’autre.
- Deux possibilités\xA0: une boîte mail fourre-tout via IMAP – aucun port ouvert – ou le propre serveur de réception de Docs (profil Compose *mx*, port 25).

**Lien de dépôt\xA0:** votre lien personnel ouvre l’**app de dépôt** – numériser avec redressement et envoyer, rien d’autre. Idéal en déplacement quand seul le port de dépôt est ouvert\xA0; il ne demande pas de connexion, le code personnel du lien est la clé – ne transmettez donc pas le lien. Sur le téléphone, choisissez «\xA0Sur l’écran d’accueil\xA0». Une fois ouvert avec une connexion, le lien s’ouvre aussi sans réseau ; les numérisations attendent alors sur le téléphone. **Nouveau lien** sous [Paramètres › Sources](/settings/sources) en crée un nouveau – l’ancien cesse aussitôt de fonctionner.

## Boîtes mail et dossiers

- **Boîtes mail** (IMAP) : chaque personne ajoute les siennes sous [Paramètres › Sources](/settings/sources). Chiffrement SSL/TLS (port 993) ou STARTTLS (143) ; *Aucun* uniquement dans le réseau local, car le mot de passe circule alors en clair. Docs n’ouvre que le dossier indiqué et, si vous le souhaitez, marque d’une étiquette les e-mails relevés.
- **Dossiers** (administrateurs) : un partage de scanner monté dans le conteneur (par exemple \`/consume\`) ou un dossier cloud via WebDAV. Les nouveaux fichiers arrivent sur la pile ; ensuite Docs les garde, les déplace ou les supprime, selon le réglage.
- Si l’adresse ou l’utilisateur d’une boîte mail ou d’un dossier change, saisissez à nouveau le mot de passe – il ne part jamais vers un autre serveur sans qu’on le demande.

## Adresses du réseau local

Les boîtes mail, dossiers cloud, webhooks, ntfy et imports joignent les adresses sur Internet. Les adresses du réseau local (NAS, votre propre serveur mail) restent fermées jusqu’à ce qu’un administrateur les inscrive sous [Paramètres › Sources](/settings/sources) › **Adresses du réseau local** : noms d’hôte, adresses ou réseaux entiers, séparés par des virgules (par exemple \`nas.home.arpa, 192.168.178.0/24\`). \`DOCS_ALLOW_INTERNAL_HOSTS\` dans \`.env\` complète la liste.

## Adresses personnelles et expéditeurs autorisés

Dans [Paramètres › Sources](/settings/sources), chaque personne tient deux listes (les administrateurs peuvent modifier celles de tous) :

- **Adresses mail personnelles** – les adresses depuis lesquelles vous écrivez (par exemple \`anna@gmx.de\`, \`anna.schmidt@gmail.com\`). Chacune n'appartient qu'à une personne ; Docs refuse une adresse qui est déjà celle de quelqu'un d'autre. Elles indiquent à Docs qui transfère un mail.
- **Expéditeurs autorisés** – d'autres dont les mails peuvent arriver pour vous, comme \`rechnung@stadtwerke.de\` ou un domaine entier \`@stadtwerke.de\`. Plusieurs personnes peuvent indiquer le même expéditeur.

## Adresse de la boîte commune

Les mails à \`eingang@docs.example.com\` (ou \`inbox@…\` ; les administrateurs fixent les noms) vont dans la [boîte commune](/help/scan) : la lettre en pièce jointe décide du destinataire, comme pour le scanner central – sûr va directement au destinataire, incertain attend. Seuls les expéditeurs inscrits sont acceptés.

## Transférer avec @nom et #étiquette

Quand vous transférez un mail depuis une de **vos adresses personnelles**, écrivez \`@nom\` et \`#étiquette\` dans l'**objet** ou les **premières lignes** du mail (au-dessus de la partie transférée) :

- Objet \`Fwd: Stromrechnung @kristian #steuer\` – va dans l'espace de Kristian avec l'étiquette *Steuer*.
- \`@haushalt\` – dans l'entité Foyer ; \`#auto #versicherung\` – deux étiquettes.

\`@nom\` est un identifiant, un nom ou une entité (les petites fautes de frappe sont tolérées) et ne vaut que pour un espace où vous pouvez **écrire** (le vôtre, une entité où vous écrivez, ou un espace personnel qu'on vous a ouvert, à vous ou à votre groupe). Ambigu, inconnu ou non autorisé : le mail attend dans la boîte commune (sans elle, il est refusé) – il n'arrive jamais chez la mauvaise personne. Les marques d'autres expéditeurs sont ignorées. Docs retire les marques du titre et de la note. Elles fonctionnent à toutes les adresses, y compris dans une simple boîte relevée par IMAP (là, un \`@nom\` refusé laisse le mail dans l'espace de la boîte).

- **GMX / WEB.DE :** *Weiterleiten*, ajoutez \`@nom #étiquette\` à la fin de l'objet, envoyez à votre adresse Docs.
- **Gmail :** *Transférer*, écrivez \`@nom #étiquette\` sur la première ligne au-dessus de « ---------- Forwarded message --------- ».
- **Outlook / Apple Mail / Thunderbird :** pareil – dans l'objet ou la première ligne.
`,"./fr/paper.md":`# Originaux papier (ASN, boîtes)

Le papier que vous gardez reçoit un **numéro d’archive (ASN)** et est rangé strictement dans l’ordre des numéros – le classement par thème se fait dans Docs.

- Collez une étiquette «\xA0ASN 00123\xA0» sur la première page avant de numériser\xA0: Docs lit le numéro. Ou appuyez sur **Garder le papier** dans un document – Docs attribue le numéro suivant.
- **Boîtes\xA0:** une seule boîte (comme fileee), par année, par type ou selon vos propres règles (par exemple étiquette Voiture → boîte Voiture).
- **Étiquettes** en PDF pour les planches courantes, une **date de destruction** avec rappel.
- Paramètres\xA0: [Classement › Papier](/settings/filing).
`,"./fr/people.md":`# Personnes, espaces, administration

Chaque personne a un **espace personnel**\xA0; les **entités** (foyer, entreprise) ont des membres. Chaque espace peut être partagé en lecture ou en écriture, et chaque document appartient à un espace. Paramètres\xA0: [Général](/settings).

## Connexion

- **Sans connexion** (\`DOCS_AUTH=none\`, configuration \`examples/single.env\`)\xA0: Docs fonctionne pour une seule personne, sur cette machine seulement.
- **Avec connexion** (\`DOCS_AUTH=local\`)\xA0: chaque personne a un identifiant et un mot de passe (au moins 10 caractères) et se connecte sur la carte de connexion de Docs. \`DOCS_ADMIN_LOGIN\` et \`DOCS_ADMIN_PASSWORD\` dans \`.env\` créent le premier administrateur (une seule fois\xA0; changez ensuite le mot de passe dans Docs). La connexion ne fonctionne qu’en **https** ([Accessible de l’extérieur](/help/reach)).
- **Depuis Internet** (\`DOCS_AUTH_PROXY=authelia\`)\xA0: les mêmes comptes se connectent sur la page d’Authelia, avec un second facteur. Avec \`external\` (par exemple Authentik), les personnes viennent de ce service.
- Après quelques mauvais mots de passe pour un identifiant depuis une adresse (ou beaucoup depuis une adresse), chaque nouvel essai depuis celle-ci attend plus longtemps, jusqu’à 15 minutes ; depuis une autre adresse le compte fonctionne toujours, personne ne peut donc le bloquer. Cela survit à un redémarrage.

## Mot de passe et sessions

- **Nouvelle personne :** un administrateur la crée sous [Paramètres › Personnes](/settings/people) avec nom, identifiant et e-mail. Un mot de passe donné là est un mot de passe à usage unique : la personne choisit le sien à la première connexion. Sans mot de passe, choisissez **Réinitialiser le mot de passe** pour en obtenir un à usage unique.
- **Définir un mot de passe** pour quelqu’un d’autre exige votre propre mot de passe. Avec Authelia, chaque personne a besoin d’une adresse e-mail.
- **Changer son mot de passe\xA0:** [Paramètres › Général](/settings) › Changer le mot de passe. Vos autres appareils sont déconnectés.
- **Se déconnecter** termine cette session\xA0; **Se déconnecter partout** termine les sessions sur tous vos appareils (par exemple après la perte d’un téléphone). Connecté via Authelia, la déconnexion vous déconnecte aussi là-bas.
- **Se déconnecter avec des numérisations en attente :** Docs demande d’abord – les envoyer maintenant, les garder pour vous (elles ne partent qu’à votre prochaine connexion, jamais sous un autre compte) ou les supprimer. L’appareil oublie aussi votre lien de dépôt et la numérisation en cours.
- **Oublié\xA0:** un administrateur choisit **Réinitialiser le mot de passe** chez la personne sous [Paramètres › Personnes](/settings/people) et confirme avec son propre mot de passe. Docs affiche une seule fois un **mot de passe à usage unique** – à transmettre en personne. Les sessions de la personne se terminent\xA0; à la prochaine connexion, elle définit d’abord un nouveau mot de passe.
- **Plus aucun administrateur ne peut se connecter\xA0:** sur le serveur \`docker compose exec docs python -m app.auth set-password <login>\`.
- Il n’y a pas de réinitialisation par e-mail.

## Administration

Les administrateurs voient le groupe **Administration** dans les paramètres\xA0: [Personnes](/settings/people) (créer, administrateur, actif, réinitialiser le mot de passe), [IA](/settings/ai), [Sauvegardes](/settings/backup), [Import](/settings/import), [Quarantaine](/settings/quarantine) et **Codes bancaires**. Ils reçoivent les messages sur les sauvegardes et l’intégrité. Il reste toujours au moins un administrateur actif.

Avec plus d’une personne, seuls les administrateurs créent, modifient et suppriment les **étiquettes, correspondants, types de documents et automatisations** communs\xA0; tout le monde les utilise. Le journal ne montre à chacun que les entrées des documents et espaces qu’il peut lire.

## Groupes

Les groupes facilitent l'organisation des accès quand il y a beaucoup de personnes : dans [Paramètres › Personnes](/settings/people) › **Groupes**, un administrateur crée un groupe (nom, description), y ajoute ou en retire des personnes et donne au groupe un droit de **lecture** ou d'**écriture** sur des entités. Chaque membre reçoit cet accès ; si quelqu'un a aussi un droit propre, le plus élevé compte. Retirer une personne d'un groupe (ou supprimer le groupe) lui retire l'accès immédiatement – listes, recherche, Demander, compteurs, export et l'agent suivent aussitôt.

- Un **espace personnel** n'est ouvert à un groupe que par son propriétaire : [Paramètres › Général](/settings) › l'espace › *Partager avec un groupe*.
- **Service de connexion en amont :** avec \`DOCS_AUTH_PROXY=external\` (par exemple Authentik), un groupe peut *reprendre ses membres du service de connexion* : qui est dans le groupe du même nom là-bas est membre dans Docs, vérifié à chaque connexion. Avec \`authelia\`, Docs fait foi et écrit les noms des groupes dans le fichier d'utilisateurs d'Authelia (utilisables dans ses règles d'accès).
`,"./fr/reach.md":"# Accessible de l’extérieur\n\n![Accès\xA0: ports et adresses, proxy inverse, service de connexion, Docs, services, services cloud](/help/architecture.png)\n\nPrincipe\xA0: **ouvrir le moins possible.** Chaque port n’est publié que sur l’adresse indiquée pour lui dans `.env`. Docker passe à côté du pare-feu de la machine (les règles ufw ne s’appliquent pas)\xA0: cette adresse est donc la vraie limite – jamais `0.0.0.0` pour l’app.\n\n| Configuration | Ouvert vers Internet | En déplacement |\n|---|---|---|\n| `single.env` | rien | – |\n| `team-lan.env` | rien | VPN |\n| `team-full.env` | 443 dépôt, 25 e-mail | VPN\xA0; dépôt, e-mail |\n| `exposed-caddy.env` | 443 app avec Authelia | partout |\n| `exposed-npm.env` | 443 app avec Authelia | partout |\n\n## Sur le réseau domestique (Caddy)\n\nDocs ne connecte qu’en **https**\xA0; en http simple vers le serveur, il répond «\xA0https requis\xA0». Caddy (profil `caddy`) donne au réseau domestique sa propre adresse\xA0:\n\n1. Dans `.env`\xA0: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` et `DOCS_LAN_BIND=` l’adresse de cette machine sur le réseau domestique (`hostname -I`, par exemple `192.168.178.20`).\n2. Dans le DNS du routeur (ou le fichier hosts de chaque appareil)\xA0: `docs.home.arpa` → cette adresse.\n3. Ouvrez `https://docs.home.arpa:8443`. Le certificat vient de l’autorité de certification propre à Caddy\xA0; installez une fois son certificat racine sur chaque appareil. Récupérez-le avec `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`\xA0; Android\xA0: *Paramètres › Sécurité › Installer un certificat › Certificat CA*\xA0; iPhone\xA0: ouvrez le fichier, installez le profil, puis activez-le sous *Général › Informations › Réglages des certificats*\xA0; Windows et macOS\xA0: importez-le comme autorité racine de confiance.\n\nCe site a son propre port (8443), publié uniquement sur l’adresse du réseau local. Il ne se fie pas à l’adresse du client\xA0: derrière Docker rootless, Docker Desktop, Podman ou IPv6, chaque connexion peut sembler venir du réseau domestique.\n\nSeulement sur un réseau en qui vous avez entièrement confiance\xA0: `DOCS_INSECURE_COOKIE=1` permet la connexion en simple `http://<machine>:8090` – mot de passe et session sont alors lisibles en chemin.\n\n## En déplacement avec un VPN\n\nVous configurez le VPN vous-même\xA0; Docs n’a besoin de rien pour cela\xA0:\n\n- **Fritzbox / routeur avec WireGuard\xA0:** dans la Fritzbox «\xA0VPN (WireGuard)\xA0», connectez le téléphone par QR code. Le téléphone peut activer le VPN tout seul dès qu’il n’est plus sur le Wi-Fi de la maison.\n- **Tailscale ou Headscale\xA0:** sur le téléphone et sur la machine Docker. Le site du réseau domestique n’écoute que sur l’adresse locale\xA0: faites annoncer le réseau domestique comme route de sous-réseau par la machine, ou mettez dans `DOCS_LAN_BIND` son adresse Tailscale.\n\nSi Docs est injoignable (VPN désactivé, pas de réseau), l’app s’ouvre quand même et pose la question du VPN. Les numérisations attendent sur l’appareil ; si le dépôt est public (`DOCS_INTAKE_URL`), l’app les tente aussi via votre lien de dépôt personnel, et le bandeau n’annonce qu’elles y arrivent qu’une fois qu’une y est arrivée.\n\n## Seul le dépôt public\n\nLe port de dépôt accepte numérisations et fichiers avec un code personnel et ne montre rien\xA0:\n\n1. Dans `.env`\xA0: profils `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, aléatoire), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Dans le DNS\xA0: `in.your-domain.com` → votre adresse publique\xA0; dans le routeur, ports 80 et 443 vers la machine Docker.\n3. Caddy obtient le certificat tout seul. Votre lien personnel se trouve sous [Paramètres › Sources](/settings/sources).\n\nLe port de dépôt lui-même reste sur `127.0.0.1` (`DOCS_INTAKE_BIND`)\xA0; seul Caddy l’atteint. Il n’est jamais derrière le service de connexion – le code personnel est la clé.\n\n## L’app complète sur Internet (Authelia)\n\nSeulement avec un service de connexion devant\xA0: **Authelia** (profil `authelia`) demande le mot de passe **et** un second facteur (app d’authentification ou clé d’accès) avant que quoi que ce soit de Docs soit accessible. À la maison, la carte de connexion de Docs reste – même compte, même mot de passe.\n\n1. Partez de `examples/exposed-caddy.env`\xA0: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, les hôtes `DOCS_APP_HOST` (l’app) et `DOCS_AUTH_HOST` (la page d’Authelia) sous un même domaine `DOCS_AUTH_DOMAIN`, ainsi que `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS des deux hôtes → votre adresse publique\xA0; dans le routeur, ports 80 et 443 vers la machine. Puis `docker compose up -d`\xA0; les clés d’Authelia sont créées toutes seules.\n3. Ouvrez l’adresse de l’app, connectez-vous sur la page d’Authelia comme administrateur et configurez le second facteur. Authelia envoie un code de confirmation\xA0: par e-mail si `DOCS_AUTH_SMTP_*` est défini, sinon dans un fichier – lisez le tout premier sur le serveur avec `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSans service de connexion (`DOCS_FORWARD_AUTH=off`), le site public refuse toute requête. Les tunnels via des services tiers (p. ex. Cloudflare) ne sont pas prévus\xA0: ils cassent le chiffrement.\n\n**Deux choses protègent l’accès :**\n\n- `DOCS_PROXY_SECRET` (à créer avec `openssl rand -hex 32`) : seule l’étape de connexion de Caddy ou de NPM l’envoie à Docs, et Docs n’accepte une personne venant du proxy qu’avec lui. Un hôte proxy sans l’extrait Authelia affiche alors la carte de connexion au lieu de livrer le compte de quelqu’un. Sans ce secret, Docs ne démarre pas dans cette configuration.\n- Un domaine propre à Authelia : `DOCS_AUTH_DOMAIN=docs.example.com` avec le portail sous `auth.docs.example.com`. Chaque site sous le domaine du cookie reçoit le cookie de connexion d’Authelia – donc pas `example.com` si d’autres choses y tournent.\n\n**Durée d’une connexion :** `DOCS_AUTH_INACTIVITY` (par défaut 1h sans requête), `DOCS_AUTH_EXPIRATION` (12h au plus), `DOCS_AUTH_REMEMBER_ME` (3d avec « rester connecté » ; `-1` le désactive). Quand une connexion a expiré, l’app installée va d’elle-même sur la page d’Authelia puis revient à la page où elle était.\n\n**Liens avec leur propre clé :** l’abonnement au calendrier (`/calendar/…`) et les boutons des rappels (`/act/…`) passent Authelia, pour que le calendrier du téléphone puisse récupérer les échéances de l’extérieur. Docs signe ces liens et ils expirent ; qui en détient un peut l’utiliser – renouvelez le lien du calendrier sous [Paramètres › Rappels](/settings/reminders) s’il a fuité. Quelques semaines avant la fin du lien du calendrier, Docs vous le rappelle.\n\n## Les personnes avec Authelia\n\nPersonne ne modifie de fichiers\xA0: Docs gère les personnes et écrit lui-même la liste des utilisateurs d’Authelia.\n\n- **Premier administrateur\xA0:** depuis `.env` au premier démarrage.\n- **Créer, désactiver, nommer administrateur\xA0:** [Paramètres › Personnes](/settings/people), comme toujours. Désactivé signifie plus aucune connexion, ni sur la carte de connexion ni via Authelia\xA0; les sessions ouvertes se terminent.\n- **Mot de passe\xA0:** un seul mot de passe pour les deux accès. Un changement, ou une réinitialisation par un administrateur (mot de passe à usage unique), vaut pour les deux à la fois.\n- **Second facteur\xA0:** chaque personne le configure sur la page d’Authelia (lien sous [Paramètres › Général](/settings)). Sans e-mail, les administrateurs trouvent les codes sous Paramètres › Personnes › **Messages de connexion** et les transmettent en personne.\n- **Dans Docs\xA0:** espaces, entités, adhésions, administrateurs. **Chez Authelia\xA0:** le second facteur et la connexion depuis l’extérieur.\n- **Adresse e-mail :** nécessaire pour chacun, car Authelia y envoie les codes du second facteur.\n- **Réinitialisation, désactivation, « Se déconnecter partout » :** Docs met aussi fin aux sessions Authelia qu’il a vues. Limite : Authelia n’indique pas à Docs quand une session s’est connectée ; Docs se fie au moment où il l’a vue pour la première fois. Une session jamais passée par Docs auparavant, et son usage sur d’autres sites du même domaine de cookie, durent jusqu’à ce qu’Authelia les termine – gardez « rester connecté » court.\n- **Autres services\xA0:** Authentik (comme dans la Werkbank) avec `DOCS_AUTH_PROXY=external` et `DOCS_FORWARD_AUTH=authentik` – les personnes sont alors gérées dans Authentik, et Docs reprend chaque personne lors de sa première visite. Un annuaire d’utilisateurs avec interface web comme LLDAP (conteneur à part) peut se trouver derrière Authelia ou Authentik.\n\n## Nginx Proxy Manager\n\nProfil `npm` (modèle `exposed-npm.env`), géré dans le navigateur sur `http://127.0.0.1:81` sur la machine (depuis ailleurs\xA0: `ssh -L 81:127.0.0.1:81 <machine>`). Sa première connexion `admin@example.com` / `changeme` est publiquement connue – changez tout de suite e-mail et mot de passe. Ensuite trois proxy hosts, chacun avec «\xA0Request a new SSL Certificate\xA0», «\xA0Force SSL\xA0» et «\xA0HSTS\xA0», et sous *Advanced* le texte du fichier du dossier `npm/`\xA0:\n\n| Hôte | Transférer vers | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| dépôt | `intake`, 8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` envoie aussi `DOCS_PROXY_SECRET` (`authelia-init` l’écrit pour NPM à partir du `.env`). Utilisez-le sur chaque hôte proxy vers `docs` qui passe par Authelia ; un hôte sans lui ne peut désigner personne.\n\nNPM sert chaque hôte sur son port public 443\xA0; un hôte pour le réseau domestique y serait donc aussi accessible depuis Internet. À la maison, utilisez l’adresse Authelia, ou prenez Caddy, qui sert le réseau domestique sur un port à part.\n\n## Partager depuis le téléphone\n\n- **Android\xA0:** l’app installée figure dans le menu de partage\xA0; les fichiers partagés arrivent sur la pile. Vous devez être connecté\xA0; sinon Docs vous demande de vous connecter puis de partager à nouveau.\n- **iPhone\xA0:** Apple n’admet pas les applications web dans le menu de partage. Un raccourci aide\xA0: dans l’app *Raccourcis*, créez-en un, activez «\xA0Afficher dans la feuille de partage\xA0» (fichiers, images, PDF), action *Obtenir le contenu de l’URL*\xA0: URL = votre lien de dépôt + `/capture`, méthode *POST*, corps de la requête *Formulaire*, champ `pdf` de type *Fichier* = *Entrée du raccourci*. «\xA0Docs\xA0» apparaît alors dans le menu de partage – sans VPN également.\n","./fr/reminders.md":`# Rappels

Sous [Paramètres › Rappels](/settings/reminders), vous choisissez où les rappels vous parviennent\xA0: e-mail, notification sur le téléphone, Telegram, WhatsApp, ntfy, webhook. Il y a aussi un **abonnement de calendrier** pour le téléphone, avec toutes les échéances ouvertes et les délais des contrats.

- Telegram, WhatsApp, ntfy et les webhooks passent par les serveurs d’autres sociétés\xA0; c’est pourquoi les messages y sont **courts** par défaut (sans titre, montant ni noms).
- Dans les espaces à plusieurs personnes, chaque personne qui peut écrire reçoit le rappel, chacune par ses propres canaux.
- Une sauvegarde planifiée qui échoue est aussi signalée aux administrateurs par ce biais.
- L’adresse du calendrier est la clé de ces dates : gardez-la pour vous. Elle vaut un an (la page indique jusqu’à quand) ; **Nouvelle adresse du calendrier** en crée une nouvelle à tout moment, et l’ancienne cesse aussitôt de fonctionner.
`,"./fr/scan.md":`# Numériser avec le téléphone et le PC

Sous [Numériser](/scan), vous photographiez le papier\xA0; Docs trouve les coins, redresse et recadre. Vous pouvez ajuster le cadre avec la loupe et choisir un filtre (couleur, niveaux de gris, noir et blanc). Plusieurs pages forment un seul PDF.

- **Prendre une photo** ouvre l’appareil photo du téléphone (dans les vues intégrées, parfois la galerie).
- **Caméra en direct** affiche l’image de la caméra directement dans la page et reste ouverte pour plusieurs pages.
- **Sur le PC\xA0:** faites glisser des photos dans la zone ou utilisez la webcam.
- Sans connexion, les numérisations attendent sur l’appareil et sont envoyées plus tard. Si Docs en refuse une (trop grande, lien plus valable …), elle reste avec son motif sous **Numérisations en attente** sur cette page\xA0: réessayer, enregistrer en PDF ou supprimer.
- Les photos d’origine sont conservées à côté du PDF\xA0; leurs métadonnées (EXIF) seulement si vous le choisissez.

## Scanner central : boîte commune

Un administrateur marque un dossier source comme **boîte commune** dans [Paramètres › Sources](/settings/sources) (par exemple le dossier où écrit le scanner du bureau). Docs lit le **destinataire** dans le bloc d'adresse de chaque lettre et le compare aux personnes et entités connues, ainsi qu'aux graphies apprises auparavant.

- **Sûr** (un seul nom correspond clairement) : le document va directement dans l'espace de cette personne ou entité ; personne d'autre ne le voit.
- **Incertain :** il attend dans la **[boîte commune](/shared-inbox)**. Un clic sur *À …* l'attribue (avec annulation) ; Docs apprend comment ce destinataire est écrit (par exemple « Familie S. ») et y envoie ces lettres de lui-même la fois suivante.
- **Mauvais destinataire :** sur le document, *Mauvais destinataire* le renvoie dans la boîte commune ; de telles lettres y attendent ensuite toujours.
- Qui voit la boîte commune se règle : **administrateurs seulement** (par défaut) ou **tous les membres**. Personne d'autre ne voit jamais ses documents.

## Dossier de dépôt personnel

Avec **Dossiers de dépôt personnels** activé (administrateurs, [Paramètres › Sources](/settings/sources)), Docs crée \`/consume/personal/<login>/\` pour chaque personne active. Ce qui y arrive – par exemple depuis un profil de scanner « Scan pour Anna » – va dans l'espace personnel de cette personne ; les sous-dossiers deviennent des étiquettes (\`Steuer/2026/beleg.pdf\` reçoit *Steuer* et *2026*). Votre dossier est indiqué dans [Paramètres › Général](/settings). Les liens dans le dossier sont refusés, le chemin ne peut pas être choisi et le dossier d'une personne désactivée est ignoré.
`,"./fr/security.md":`# Sécurité

## Fichiers venant de l’extérieur

- **Contrôle à l’arrivée :** le contenu doit correspondre au nom du fichier ; les PDF avec JavaScript, actions à l’ouverture, fichiers intégrés ou formulaires qui envoient des données, les fichiers Office avec macros et les archives contenant des programmes vont en quarantaine au lieu d’arriver sur la pile.
- **Bac à sable (facultatif)\xA0:** vérifie et lit chaque fichier venant de l’extérieur dans son propre conteneur, sans Internet, base de données ni stockage. S’il ne répond pas, le fichier va en quarantaine.
- **Quarantaine\xA0:** les fichiers qui semblent dangereux ou n’ont pas pu être vérifiés sont mis de côté au lieu d’être classés. Les administrateurs les voient sous [Paramètres › Quarantaine](/settings/quarantine) avec motif et provenance, et les **libèrent** (ils deviennent un document sur la pile) ou les **rejettent**. Un agent IA peut seulement proposer une libération\xA0; une personne la confirme sous [Tâches](/tasks).
- **Antivirus (facultatif)\xA0:** ClamAV à côté du bac à sable, sans Internet\xA0; un assistant à part récupère les signatures.
- **E-mail\xA0:** les expéditeurs autorisés sont reconnus uniquement à l’adresse d’expédition (From), sans SPF ni DKIM – voir [E-mail](/help/mail).

## Connexion et sessions

- Les mots de passe sont stockés sous forme de hachage scrypt\xA0; la connexion ne fonctionne qu’en https\xA0; le cookie de session est HttpOnly et SameSite=Strict.
- Du service de connexion placé devant (Authelia, Authentik), Docs ne reprend la personne que pour les requêtes qui passent par Caddy ou Nginx Proxy Manager de cette pile (ou par une adresse de \`DOCS_TRUSTED_PROXIES\`) ; les mêmes en-têtes venant d’ailleurs sont ignorés.
- Docs n’accepte cette personne qu’avec le secret partagé \`DOCS_PROXY_SECRET\`, que seule l’étape de connexion de Caddy ou de NPM envoie ; un hôte proxy sans lui obtient la carte de connexion. Après une réinitialisation du mot de passe, une désactivation ou « Se déconnecter partout », Docs refuse aussi les sessions du service de connexion qu’il a vues auparavant.
- Les mauvais mots de passe sont comptés par identifiant **et** adresse, si bien que personne d’autre ne peut bloquer un compte ; au plus deux vérifications de mot de passe tournent en même temps.
- Les sessions sont gardées sur le serveur\xA0: se déconnecter (ou se déconnecter partout) les termine aussitôt, un changement de mot de passe termine toutes les autres sessions, désactiver une personne termine les siennes.
- Les mauvais mots de passe ralentissent\xA0: après quelques-uns, chaque nouvel essai attend plus longtemps, jusqu’à 15 minutes.
- Partager vers Docs (\`/share\`) et la documentation de l’API (\`/docs\`) exigent une personne connectée.
- Avec plusieurs personnes, seuls les administrateurs modifient les étiquettes, correspondants, types de documents et automatisations communs\xA0; le journal ne montre à chacun que ce qu’il peut lire.
- Depuis Internet, Authelia demande mot de passe et second facteur avant que Docs soit accessible ([Accessible de l’extérieur](/help/reach)).

## Accès

- Chaque port n’est publié que sur sa propre adresse\xA0; Docker passe à côté du pare-feu de la machine, cette adresse est donc la vraie limite.
- **Réseau domestique\xA0:** le port propre de Caddy sur l’adresse locale. **En déplacement\xA0:** un VPN, ou l’app derrière Authelia. **Seulement le dépôt\xA0:** numérisations avec code personnel, rien à voir.

## Dans les conteneurs

- Docs, bac à sable, port de dépôt et réception d’e-mails\xA0: système de fichiers en lecture seule, aucun privilège supplémentaire, utilisateur 10001, un \`/tmp\` de taille limitée, des limites de mémoire et de processus.
- Caddy, Authelia, les modèles de langue et le lecteur IA tournent aussi en lecture seule sans privilèges\xA0; le lecteur IA et l’antivirus n’ont pas Internet.
- Nginx Proxy Manager a besoin de root\xA0; sa première connexion est publiquement connue – changez-la tout de suite.

Les originaux ne sont jamais modifiés\xA0; chaque changement figure dans le journal (avec une chaîne de sommes de contrôle).
`,"./fr/stack.md":`# Pile et classement

La pile est la porte d’entrée\xA0: chaque nouveau document qui n’est pas encore classé. Docs lit le texte (couche de texte, sinon reconnaissance de texte) et suggère titre, date, montant, échéance, correspondant, type et étiquettes. Chaque suggestion indique si elle a été **trouvée dans le texte** ou si elle est **à vérifier**.

## Décider

- Quand la carte ou la page a le focus (pas pendant la saisie dans un champ) : **→** ou **↵** prend les suggestions et classe, **←** remet le document en dessous (plus tard), **Suppr** le met à la corbeille.
- **Z** (ou Ctrl/⌘+Z) annule la dernière décision\xA0; le document revient sur le dessus.
- Les chiffres **1–9** prennent une à une les suggestions d’étiquettes.
- Le classement ne prend que les valeurs trouvées avec certitude ; les suggestions « à vérifier » restent ouvertes jusqu’à ce que vous les preniez.
- Sur le téléphone, faites glisser la carte du doigt : vers la droite = classer, vers la gauche = plus tard. La corbeille est le bouton de la carte ; la souris ne fait pas glisser.

## Modifier les valeurs

Un appui sur une valeur (montant, échéance, type, correspondant …) prend la suggestion\xA0; un second appui ou le crayon ✎ l’ouvre pour la modifier. ↵ ou quitter le champ enregistre, Échap annule. Les valeurs modifiées portent «\xA0✎ par vous\xA0».

## Grand affichage

Un clic sur l’aperçu affiche le document en grand dans l’app, avec toutes les pages et le zoom\xA0; de là, il s’ouvre aussi dans un nouvel onglet ou se télécharge.

## Sur le téléphone et dans les fenêtres étroites

Le document remplit la carte et les détails flottent par-dessus, translucides. La poignée en haut du panneau les replie sur le titre et les boutons quand vous voulez voir davantage du document.

Les mots inconnus ne sont jamais créés en silence\xA0; les nouvelles étiquettes n’apparaissent que si vous les prenez.
`,"./fr/start.md":`# Premiers pas

Docs conserve vos papiers et vos fichiers. Tout ce qui est nouveau arrive d’abord sur la **pile**\xA0; vous y vérifiez les suggestions et classez. Vous retrouvez les choses par la **recherche, les étiquettes et les vues** – il n’y a pas de dossiers.

- **Faire entrer\xA0:** le bouton Importer, glisser des fichiers dans la fenêtre, numériser avec le téléphone, un e-mail à votre adresse, une boîte mail, un dossier réseau, ou un import depuis Paperless-ngx ou Papra.
- **Classer\xA0:** sur la [pile](/), appliquez les suggestions (touche ↵) ou corrigez-les.
- **Retrouver\xA0:** recherche en haut – aussi sous forme de question («\xA0Quand se termine l’assurance auto\xA0?\xA0») – ou ouvrez une vue sous [Documents](/documents).
- **Agir\xA0:** [Tâches](/tasks) montre ce qui arrive à échéance (par exemple les factures impayées avec une date d’échéance).
`,"./fr/workflows.md":`# Automatisations et tâches

Les automatisations sont une boîte à outils\xA0: **quand** quelque chose se produit **et** que des conditions sont remplies, **alors** des actions s’exécutent. Configurez-les sous [Paramètres › Automatisations](/settings/workflows). Avec plusieurs personnes, les administrateurs modifient les automatisations communes.

- **Déclencheurs\xA0:** un document arrive, est classé, une étiquette est ajoutée, une date approche, un rythme (chaque jour, chaque semaine, chaque mois), un bouton.
- **Actions\xA0:** ajouter ou retirer des étiquettes, renseigner un champ (par exemple today, today+14, la suggestion), rappeler, noter dans le journal.
- Les **boutons** (par exemple «\xA0Payé\xA0») apparaissent sur chaque document auquel leurs conditions s’appliquent – aussi sous forme de lien dans les rappels.
- Modèles d’origine\xA0: *Reconnaître une facture, Rappeler avant l’échéance, Payé*\xA0; désactivés\xA0: *Documents non traités* et *Détruire le papier*.
`,"./it/accounts.md":`# Contratti e conti

In [Contratti e conti](/accounts) Docs raccoglie ciò che appartiene a un contratto: **conto, prestito, pensione, assicurazione, risparmio**.

- **Documenti:** tutto ciò che cita il numero di contratto o l'IBAN gli appartiene automaticamente; gli altri si possono collegare a mano.
- **Andamento:** valori dai documenti – saldo per estratto conto, pensione prevista per comunicazione annuale, debito residuo per rendiconto annuale del prestito, valore di riscatto. Nulla viene calcolato; i valori presi dal testo sono **proposte** (punto vuoto nel grafico), i saldi dai file degli estratti conto sono confermati subito.
- **Scadenze:** data di disdetta e fine del contratto vanno nel calendario del telefono e diventano promemoria.

## Conti

I conti sono contratti di tipo «conto». Il loro valore è l’**ultimo saldo noto** da un estratto. I movimenti provengono da **file di estratto conto** (CAMT.053/052, MT940, CSV dall’home banking). Docs non si collega mai a una banca.

- Dopo un’importazione Docs propone quale movimento appartiene a quale fattura aperta (importo e valuta, numero di fattura, riferimento di pagamento, IBAN, nome, data). **Solo proposte:** tu confermi, poi la fattura risulta pagata.
- «Senza documento» elenca i movimenti senza ricevuta; collegane una o segna «non serve documento».
- **Bonifico:** spunta le fatture aperte, controllale, crea un file **pain.001** e caricalo nell’home banking. I file SEPA sono **solo in euro**.
- **Codice QR** accanto a ogni fattura aperta per l’app della banca: il **GiroCode** per i pagamenti in euro, la **QR-fattura svizzera** per CHF o EUR verso un IBAN svizzero o del Liechtenstein (indirizzo del beneficiario e riferimento QR o RF si inseriscono una volta sulla fattura). **Leggi codice QR** porta nel riquadro di pagamento una QR-fattura o un GiroCode stampato sulla fattura scansionata.
- **Verifica IBAN** per tutti i paesi IBAN, offline: lunghezza, struttura e cifre di controllo; per 13 paesi (ad es. Francia, Italia, Spagna, Belgio, Polonia) anche il carattere di controllo del numero di conto. Nome della banca e BIC provengono dall’elenco bancario integrato (Germania, Austria, Svizzera, Francia, Italia, Spagna, Paesi Bassi, Belgio, Regno Unito e altri). Per gli IBAN tedeschi un amministratore può caricare il file dei codici bancari della Bundesbank (TXT da bundesbank.de) in [Impostazioni › Codici bancari](/settings/bank-codes); prevale e aggiunge la località. Docs controlla anche il tuo storico e avvisa quando un corrispondente noto ha improvvisamente un nuovo IBAN. La vera verifica del beneficiario la fa la tua banca.

## Valute

Ogni conto e ogni contratto ha una **valuta** (EUR, CHF, GBP, …). Gli importi sono mostrati con la loro valuta nel formato della tua lingua. I movimenti mantengono la valuta dell’estratto.

## CSV di qualsiasi banca

Ogni banca scrive il suo CSV in modo diverso. Docs riconosce i formati comuni di Germania, Austria, Svizzera, Francia, Paesi Bassi, Italia e Spagna. Per un formato sconosciuto mostra le prime righe e chiede una volta quale colonna è la data, l’importo (o addebito e accredito), il nome, l’IBAN, la causale e il riferimento, come sono scritti date e importi, il separatore e la riga di intestazione. Docs **ricorda le colonne per conto**; «Dimentica le colonne CSV» se la banca cambia la sua esportazione.

## Paese e anno fiscale

In [Impostazioni](/settings) › Paese indichi dove presenti la dichiarazione dei redditi (senza impostazione Docs lo ricava dalla lingua). Le viste «Tasse anno scorso» e «Tasse quest’anno» seguono il suo **anno fiscale**: Regno Unito dal 6 aprile, Australia dal 1° luglio, Nuova Zelanda, India e Hong Kong dal 1° aprile, Sudafrica dal 1° marzo, altrove l’anno solare.
`,"./it/ai.md":`# IA e agente (abbonamento)

In [Impostazioni › IA](/settings/ai) scegli un servizio per ogni compito: **suggerimenti, domande, riconoscimento del testo, ricerca semantica**.

- Locale (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio tuo.
- **Agente (abbonamento):** Claude Code, Codex o OpenCode con il tuo abbonamento invece di una chiave API. Installa e accedi direttamente dalle impostazioni (terminale con un link cliccabile). L'agente non ha né shell né file; con gli strumenti di Docs agisce come la persona che chiede, vede solo ciò che lei può vedere e modifica solo tramite proposte. Un abbonamento è personale.
- **Un proprio container:** con Compose l'agente gira nel container \`agent\` (aggiungi il profilo \`agent\` a \`COMPOSE_PROFILES\`), senza i dati, il database e il \`.env\` di Docs. Docs vi avvia solo i comandi previsti (esegui, installa, accedi, esci, stato); con gli strumenti di Docs attivi, l'agente li raggiunge solo con un token di breve durata. Senza Compose (per provare, Windows) gira nel processo di Docs, accanto ai suoi dati: la pagina delle impostazioni lo indica.
- I servizi fuori dalla tua rete funzionano solo dopo che hai confermato che il contenuto dei documenti va lì.
## Strumenti di IA su questo computer (app desktop)

Il Docs proprio dell’app desktop non porta modelli di IA: si sceglie tra i fornitori esterni, un servizio proprio (un Ollama o LM Studio che fai girare tu, come *servizio proprio*) e gli agenti del tuo abbonamento – i servizi Compose lì non sono offerti.

Con l’[app desktop](/help/desktop) nella modalità *Solo questo computer*, gli strumenti di IA locali raggiungono Docs tramite MCP su \`http://127.0.0.1:<porta>/mcp\` con una chiave. L’app mostra indirizzo, chiave e impostazioni pronte per Claude Code (\`claude mcp add …\`), Claude Desktop e altri client MCP in *Questo computer › Collegare strumenti di IA*; **Rinnova token** esclude la vecchia chiave. La chiave apre tutti i documenti di questo Docs – custodiscila come una password.

Gli agenti del tuo abbonamento (Claude Code, Codex, OpenCode) in questa modalità girano dentro Docs e richiedono **Node.js** sul computer; l’app non lo include. Se manca, [Impostazioni › IA](/settings/ai) lo segnala – installalo da [nodejs.org](https://nodejs.org/).
`,"./it/backup.md":`# Backup

Un backup è una **cartella leggibile** che si apre senza Docs:

\`\`\`
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

Tutto si trova in [Impostazioni › Backup](/settings/backup) (amministratori).

## Backup pianificati

- **Frequenza:** ogni giorno, ogni settimana o ogni mese a un orario. Gli appuntamenti persi mentre Docs era spento vengono recuperati al successivo avvio.
- **Completo o differenziale:** con il completo ogni backup contiene ogni file. Il differenziale fa un backup completo ogni settimana o ogni mese e nel frattempo salva solo ciò che è stato aggiunto (\`..._diff\`, che rimanda al backup completo accanto).
- **A rotazione:** gli N backup completi più recenti restano insieme ai loro differenziali; quelli più vecchi vengono rimossi. I backup fatti a mano non vengono mai rimossi.

## Destinazione

- **Cartella di backup:** un volume a sé in Compose (\`DOCS_BACKUP_PATH\`), meglio su un altro disco o su una condivisione del NAS.
- **WebDAV:** Nextcloud, ownCloud, la maggior parte dei NAS – indirizzo della cartella, utente, password.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP e molti altri. Configuralo con \`docker compose exec docs rclone config\`, poi inserisci \`remote:folder\`. Per il cloud di altri fornitori usa un remote **crypt**: i file vengono cifrati prima di lasciare la casa.
- "Verifica destinazione" controlla che la destinazione sia raggiungibile e scrivibile.

## Integrità dei dati

Prima di ogni backup Docs rilegge ogni originale e lo confronta con il checksum conservato da quando è stato salvato; vengono verificati anche la catena del registro e i backup più recenti. Facoltativamente la verifica gira anche con una frequenza propria.

- Se la verifica trova qualcosa, il backup viene eseguito comunque (tutto ciò che è integro viene salvato, i file danneggiati sono elencati in \`docs.json\`), ma **i backup più vecchi non vengono rimossi** finché tutto non torna a posto.
- I problemi trovati e i backup non riusciti arrivano agli amministratori tramite i loro [canali dei promemoria](/settings/reminders).

## Ripristino

- **Nell'app:** "Ripristina" accanto a un set riporta ogni documento che qui manca – con gli stessi id, tag, testo e stato del cestino. Nulla viene sovrascritto o rimosso.
- **Tornare completamente a uno stato** (sostituire tutto): ferma Docs, svuota il volume dei dati, poi \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Con SQLite viene usata la copia del database; con PostgreSQL tutto viene ricostruito da \`docs.json\`. Per un set differenziale indica il set differenziale; il suo set completo deve trovarsi accanto.
- **Altrove:** \`docs.json\` e \`SPEC.md\` descrivono tutto ciò che serve a un altro programma (o a un'IA) per prendere in carico i documenti.
`,"./it/desktop.md":`# App desktop

L’app desktop per **Windows, Linux e macOS** mostra Docs in una finestra propria e aggiunge ciò che un browser non può fare: una **cartella sorvegliata**, **Invia a › Docs**, lo **scanner** e un’icona nell’**area di notifica**. Funziona in una di due modalità, scelta al primo avvio:

- **Collegarsi a un server Docs:** Docs gira su un server, un NAS o nella tua azienda; l’app è un client. Sceglila se Docs è già installato da qualche parte o lo usano più persone.
- **Solo questo computer:** l’app avvia il proprio Docs in background – niente server, niente Docker, nessun accesso. I documenti restano nella tua cartella utente. Sceglila per provare Docs o se solo tu lo usi su questo PC. Vedi [Passare a un server](/help/desktop#passare-a-un-server).

## Profili

Ogni account del computer ha le proprie impostazioni. Se più persone condividono un account, aggiungete un **profilo** per persona: ciascuno con il proprio indirizzo di Docs, il proprio collegamento e la propria cartella sorvegliata. I profili si cambiano nella finestra e nell’area di notifica; un file della cartella di un profilo va solo nel Docs di quella persona.

## Collegare

Per un profilo server l’app apre Docs; accedi come al solito. Docs chiede allora **Collegare l’app desktop?** e mostra un codice – l’app mostra lo stesso. Dopo **Collega** l’app riceve una chiave propria: può **solo mettere file nel tuo spazio personale**, nient’altro (né leggere né cercare). In [Impostazioni](/settings) › *App desktop* vedi le app collegate e ne rimuovi una con **Scollega**; anche *Esci ovunque* e il ripristino della password le terminano. La chiave è conservata nel portachiavi del sistema.

Con un servizio di accesso davanti (Authelia) solo i percorsi di caricamento dell’app lo attraversano; Docs controlla la chiave da sé. Con Authentik aggiungi \`^/api/v1/device/(claim|me|upload|disconnect)$\` ai percorsi senza autenticazione.

## Cartella sorvegliata

Ogni profilo propone \`Documenti/Docs/<nome>\`; puoi sceglierne un’altra. I nuovi file lì vanno in Docs, **le sottocartelle diventano etichette**. Poi un file passa nella sottocartella **Inviato** (nella lingua del momento in cui è stata creata); i file rifiutati in **Docs-abgelehnt**. Un file ancora in scrittura viene preso solo quando smette di cambiare. **Offline** i file semplicemente aspettano e vengono caricati più tardi. Dall’area di notifica metti in pausa le cartelle sorvegliate.

## Invia a e Apri con

- **Windows:** clic destro sui file › **Invia a › Docs**, oppure *Apri con › Docs*.
- **Linux:** *Apri con › Docs* nel file manager.
- **Riga di comando:** \`docs-desktop --send file1.pdf file2.jpg\`.

I file vanno al profilo contrassegnato *usato per «Invia a» e lo scanner*; gli originali restano dove sono.

## Scanner

- **Windows:** WIA – gli scanner di quasi tutti i produttori. Scegli lo scanner e scansiona una o più pagine (anche dall’alimentatore); diventano **un solo PDF**. TWAIN non è offerto: WIA copre gli stessi dispositivi.
- **Linux, macOS:** con il programma \`scanimage\` (pacchetto *sane-utils*, su macOS *sane-backends* da Homebrew) una pagina per clic. Senza di esso la scansione è disattivata.

I PDF esistenti non vengono mai modificati; una scansione diventa un nuovo PDF senza ricomprimere le immagini.

## Solo questo computer

Docs gira su \`http://127.0.0.1:<porta>\` e risponde solo a questo computer. Gli altri account e programmi del computer non ottengono nulla senza la chiave che l’app conserva nel tuo portachiavi.

- **Porta locale:** 8765 per impostazione predefinita (o la successiva libera). Si cambia nell’app in *Questo computer*; se la porta è occupata all’avvio, l’app lo dice e ne propone una libera.
- **Riconoscimento del testo:** tedesco e inglese arrivano con l’app su Windows; altre lingue in [Impostazioni](/settings) › Amministrazione › *Lingue del riconoscimento del testo*. Su Linux e macOS installa Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **IA:** l’app non porta modelli di IA. Suggerimenti, domande, riconoscimento del testo con IA delle scansioni difficili e ricerca semantica usano un fornitore che scegli in [Impostazioni › IA](/settings/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio proprio (ad esempio un Ollama o LM Studio che fai girare tu) – oppure gli agenti del tuo abbonamento. Il contenuto dei documenti va a un servizio esterno solo dopo la tua conferma. Senza IA tutto funziona con regole e apprendimento.
- **Strumenti di IA** su questo computer (Claude Code, Claude Desktop, altri client MCP): vedi [IA](/help/ai).
- Log: *Questo computer › Apri i log*. Se Docs si ferma inaspettatamente, l’app lo riavvia.

## Passare a un server

Tra le due modalità non c’è sincronizzazione. Per traslocare:

1. Nel Docs dell’app: [Impostazioni › Backup](/settings/backup) – crea un set di backup.
2. Installa Docs sul server e ripristina lì il set di backup ([Backup](/help/backup)).
3. Nell’app: aggiungi un profilo **Collegarsi a un server Docs**, poi rimuovi il profilo *Questo computer* (i suoi dati restano nella tua cartella utente finché non li elimini).

## Installare

I programmi di installazione per Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`, AppImage) e macOS (\`.dmg\`, Apple silicon e Intel) sono nella pagina delle versioni. Non sono ancora firmati: Windows SmartScreen chiede una volta (*Ulteriori informazioni › Esegui comunque*); su macOS apri l’app la prima volta con clic destro › **Apri** (oppure *Impostazioni di Sistema › Privacy e sicurezza › Apri comunque*).
`,"./it/documents.md":`# Cercare, filtrare, chiedere

[Documenti](/documents) mostra prima le tue **viste** come riquadri: già pronte *Da fare, Non pagati, Archiviati di recente, Tasse di quest'anno, Contratti e assicurazioni, Estratti conto, Originali cartacei, Cestino* – più le tue.

- **Ricerca** in alto: parole, significato o entrambi. Se il testo sembra una domanda, l'IA risponde sopra i risultati con le fonti [1], [2].
- **Filtri** a sinistra (telefono: il pulsante "Filtri"): stato, gruppi di tag, corrispondenti, tipi, scatole. Più filtri si combinano.
- **Salva come vista** trasforma ricerca e filtri in un nuovo riquadro. I riquadri si possono ordinare e nascondere ("Modifica viste").
- **Esporta ZIP** scarica gli originali di tutti i risultati della ricerca, dei filtri o della vista attuale come ZIP con un elenco (CSV). Oltre 5.000 documenti (\`DOCS_EXPORT_MAX\`) il file contiene i primi e Docs lo segnala.
- Gli elenchi lunghi si caricano a pezzi: **Carica altri** in fondo.
`,"./it/filing.md":`# Tag, corrispondenti, tipi

L'ordine nasce solo dalle etichette. Un documento si trova sotto **ciascuno** dei suoi tag.

- **Tag** con gruppi (ad esempio *Area*: casa, auto, assicurazione) e **stato** (da fare, fatto, importante, non pagato, pagato, tasse).
- **Corrispondenti** (HDI, Sparkasse …) e **tipi di documento** (fattura, contratto …).
- Ogni etichetta ha una **regola di assegnazione**: appresa (automatica), parole, frase esatta o espressione regolare. Da queste nascono i suggerimenti.
- Modificare, unire, eliminare: [Impostazioni › Archiviazione](/settings/filing). Con più persone solo gli amministratori modificano le etichette comuni; tutti le usano.
`,"./it/import.md":`# Importazione da Paperless-ngx e Papra

In [Impostazioni › Importazione](/settings/import) (amministratori) trasferisci documenti da Paperless-ngx, Papra o da un backup di Docs – con tag, corrispondenti, tipi, testo, ASN, note e campi personali. I file restano bit per bit, il testo esistente viene ripreso (nessun secondo riconoscimento del testo). Ciò che è già presente viene saltato, quindi una seconda esecuzione aggiunge solo le novità. I documenti importati contano come archiviati; i flussi di lavoro non partono per loro.

Prima **Verifica** (conta ciò che c'è), poi **Avvia importazione**. L'importazione gira in background e può essere interrotta.

## Paperless-ngx: esportazione (consigliata)

1. Esporta in Paperless: \`docker compose exec webserver document_exporter ../export\` (senza \`--passphrase\`; funziona anche \`--zip\`).
2. Nel \`.env\` di Docs: \`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\` – Docs vede la cartella in sola lettura come \`/import/paperless\`.
3. Importazione › Paperless-ngx: esportazione, scegli la cartella, Verifica, Avvia.

Vengono ripresi: titolo, contenuto, data, corrispondente, tipo, tag con la loro regola di assegnazione e il loro colore, ASN, note e campi personalizzati. I documenti con il tag della posta in arrivo di Paperless finiscono nella pila. Il cestino solo se spuntato.

## Paperless-ngx: API

L'indirizzo e un token API (Paperless: profilo › API auth token). Il token viene usato solo per questa esecuzione e non viene salvato. Utile quando Paperless gira su un'altra macchina.

## Papra: cartella dati

Papra non ha un'esportazione propria; Docs legge direttamente la sua cartella dati:

1. Nel \`.env\` di Docs: \`PAPRA_IMPORT_DIR=/path/to/papra/app-data\` (la cartella con \`db/\` e \`documents/\`).
2. Importazione › Papra: cartella dati, Verifica, Avvia.

I file che Papra conserva cifrati arrivano solo tramite l'API.

## Papra: API

L'indirizzo e una chiave API con i permessi \`organizations:read\`, \`documents:read\` e \`tags:read\` (Papra: impostazioni › chiavi API). Vengono riprese tutte le organizzazioni dell'account.

## Backup di Docs

Un set di backup sotto \`/import\` o nella cartella di backup – per passare da un'installazione a un'altra o per unirne due.
`,"./it/install.md":`# App sul telefono

Docs è un'app web (PWA): aprila nel browser e scegli **Aggiungi a schermata Home**. L'installazione richiede **https** – a casa l'indirizzo di Caddy, con il suo certificato radice sul telefono, vedi [Raggiungibile da fuori](/help/reach).

- **A casa:** apri l'indirizzo nella rete di casa e installa; le scansioni fatte fuori aspettano sul telefono.
- **Fuori casa** con una VPN, o tramite Authelia quando l'app è su internet: l'app completa ovunque.
- **App di invio:** il tuo link di invio come app a sé – solo scansionare e inviare.
- Sul telefono: in basso Pila, Documenti, Scansiona, Attività e **Altro** (contratti e conti, impostazioni, aiuto, **Carica file** e le scansioni in attesa, se ce ne sono).
- **Scansioni in attesa:** quelle che non hanno ancora raggiunto Docs sono elencate con il motivo in [Scansiona](/scan); il loro numero compare su Scansiona nella barra. Per ciascuna: riprova, salva come PDF o elimina.

## Sul server

Il container di Docs gira come utente 10001. Le cartelle della macchina in cui scrive – la cartella dello scanner (\`./consume\`) e quella dei backup (\`./backups\`) – devono appartenere a questo utente, altrimenti i backup e "sposta dopo la presa in carico" falliscono. Una volta, nella cartella di Docs:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Monta una condivisione NAS con \`uid=10001\`. Le cartelle di importazione devono solo essere leggibili.
## App desktop

Per Windows, Linux e macOS c’è anche un’[app desktop](/help/desktop) con cartella sorvegliata, *Invia a › Docs*, scanner e icona nell’area di notifica. Al primo avvio scegli:

- **Collegarsi a un server Docs** – Docs gira su un server o un NAS (questa pagina); l’app è un client. Per più persone e accesso da ovunque.
- **Solo questo computer** – l’app avvia il proprio Docs, senza server, Docker né accesso. Per provarlo o per una persona su un PC. Riconoscimento del testo con Tesseract; IA solo tramite un fornitore a tua scelta o il tuo agente in abbonamento – nessun modello di IA sul PC. Più avanti puoi [passare a un server](/help/desktop#passare-a-un-server) con un set di backup.
`,"./it/languages.md":"# Lingue\n\nDocs parla inglese, tedesco, francese, spagnolo, italiano, cinese e giapponese. Cambia la lingua in [Impostazioni › Generale](/settings); senza una scelta Docs segue il browser.\n\n## Aggiungere una lingua\n\nOgni lingua è un file con tutti i testi e una cartella con l'aiuto:\n\n- `frontend/src/locales/<code>.json` – copia `en.json`, traduci i valori, lascia le chiavi. I testi mancanti vengono mostrati in inglese.\n- `frontend/src/help/<code>/<topic>.md` – un file per ogni argomento dell'aiuto, la prima riga `# Title` è il titolo. Gli argomenti mancanti vengono mostrati in inglese.\n- `npm run check-i18n` controlla chiavi, segnaposto e forme plurali; `--strict` segnala come errore anche i testi mancanti.\n\nLa nuova lingua compare da sola nel menu e viene caricata solo quando qualcuno la sceglie.\n\n## Segnaposto e plurali\n\n- `{0}`, `{1}` vengono compilati dal programma e devono restare.\n- I plurali seguono le regole della lingua: `{0, plural, one {# page} other {# pages}}`. Le lingue con più forme aggiungono `few`, `many` …; le lingue senza plurale (cinese, giapponese) hanno bisogno solo di `other`. `#` è il numero.\n- Date, importi e dimensioni vengono formattati dal browser per la lingua – niente da tradurre.\n","./it/mail.md":`# Mail a Docs, link di invio

**Indirizzi di invio mail:** invia documenti a \`tag1+tag2+name@docs.example.com\`. Le parti diventano tag (gli errori di battitura vengono riconosciuti), l'ultima parte può essere una persona, una parte può anche essere uno spazio (ad esempio famiglia). Le parole sconosciute vengono solo suggerite.

- Sono accettati solo i mittenti registrati per te.
- **Il controllo del mittente è semplice:** Docs confronta solo l'indirizzo del mittente scritto nella mail (From), senza SPF né DKIM. Questo indirizzo si falsifica facilmente – chi conosce il tuo indirizzo Docs e uno dei tuoi mittenti consentiti può mettere documenti nella tua pila. Arrivano come documenti non controllati e non modificano mai quelli esistenti, ma controlla la posta inattesa prima di agire (pagare una fattura, ad esempio) e tieni l'indirizzo per te. Una casella catch-all via IMAP aggiunge i filtri antispam e anti-falsificazione del tuo provider di posta.
- **Persona sconosciuta** nell'indirizzo (anche tenendo conto degli errori di battitura): se il mittente appartiene esattamente a una persona, la mail va a lei; in un Docs per una sola persona a quella persona; altrimenti viene rifiutata e registrata – non finisce mai da qualcun altro.
- Due modi: una casella catch-all via IMAP – nessuna porta aperta – oppure il ricevitore di posta di Docs (profilo Compose *mx*, porta 25).

**Link di invio:** il tuo link personale apre l'**app di invio** – scansione con raddrizzamento e caricamento, nient'altro. Ideale fuori casa quando è aperta solo la porta di invio; non richiede accesso, il codice personale nel link è la chiave – quindi non condividere il link. Sul telefono scegli "Aggiungi a schermata Home". Aperto una volta con la connessione, il link si apre anche senza rete; le scansioni aspettano allora sul telefono. **Nuovo link** in [Impostazioni › Fonti](/settings/sources) ne crea uno nuovo – il vecchio smette subito di funzionare.

## Caselle di posta e cartelle

- **Caselle di posta** (IMAP): ogni persona aggiunge le proprie in [Impostazioni › Fonti](/settings/sources). Cifratura SSL/TLS (porta 993) o STARTTLS (143); *Nessuna* solo nella rete di casa, perché la password viaggia allora leggibile. Docs apre solo la cartella indicata e, se vuoi, contrassegna con un tag le mail prelevate.
- **Cartelle** (amministratori): una condivisione dello scanner montata nel container (ad esempio \`/consume\`) o una cartella cloud via WebDAV. I nuovi file finiscono nella pila; poi Docs li tiene, li sposta o li elimina, come impostato.
- Se cambiano l'indirizzo o l'utente di una casella o di una cartella, inserisci di nuovo la password – non va mai a un altro server senza chiedere.

## Indirizzi della rete di casa

Caselle di posta, cartelle cloud, webhook, ntfy e importazioni raggiungono gli indirizzi su internet. Gli indirizzi della rete di casa (NAS, server di posta locale) restano chiusi finché un amministratore non li inserisce in [Impostazioni › Fonti](/settings/sources) › **Indirizzi della rete di casa**: nomi host, indirizzi o intere reti, separati da virgole (ad esempio \`nas.home.arpa, 192.168.178.0/24\`). \`DOCS_ALLOW_INTERNAL_HOSTS\` nel file \`.env\` integra l'elenco.

## Indirizzi propri e mittenti consentiti

In [Impostazioni › Fonti](/settings/sources) ogni persona tiene due elenchi (gli amministratori possono modificare quelli di tutti):

- **Indirizzi mail propri** – gli indirizzi da cui scrivi (per esempio \`anna@gmx.de\`, \`anna.schmidt@gmail.com\`). Ognuno appartiene a una sola persona; Docs rifiuta un indirizzo che è già di qualcun altro. Dicono a Docs chi inoltra una mail.
- **Mittenti consentiti** – altri le cui mail possono arrivare per te, come \`rechnung@stadtwerke.de\` o un intero dominio \`@stadtwerke.de\`. Più persone possono indicare lo stesso mittente.

## Indirizzo della posta comune

Le mail a \`eingang@docs.example.com\` (o \`inbox@…\`; i nomi li stabiliscono gli amministratori) vanno nella [posta comune](/help/scan): la lettera allegata decide il destinatario, come con lo scanner centrale – il sicuro va direttamente al destinatario, l'incerto aspetta. Sono accettati solo i mittenti registrati.

## Inoltrare con @nome e #etichetta

Quando inoltri una mail da uno dei **tuoi indirizzi propri**, scrivi \`@nome\` e \`#etichetta\` nell'**oggetto** o nelle **prime righe** della mail (sopra la parte inoltrata):

- Oggetto \`Fwd: Stromrechnung @kristian #steuer\` – va nello spazio di Kristian con l'etichetta *Steuer*.
- \`@haushalt\` – nell'entità Casa; \`#auto #versicherung\` – due etichette.

\`@nome\` è un nome utente, un nome o un'entità (i piccoli errori di battitura sono perdonati) e vale solo per uno spazio in cui puoi **scrivere** (il tuo, un'entità in cui scrivi o uno spazio personale che qualcuno ha aperto a te o al tuo gruppo). Poco chiaro, sconosciuto o non consentito: la mail aspetta nella posta comune (senza di essa viene rifiutata) – non arriva mai alla persona sbagliata. I segni di altri mittenti vengono ignorati. Docs toglie i segni dal titolo e dalla nota. Funzionano a ogni indirizzo, anche in una semplice casella letta via IMAP (lì un \`@nome\` rifiutato lascia la mail nello spazio della casella).

- **GMX / WEB.DE:** *Weiterleiten*, aggiungi \`@nome #etichetta\` alla fine dell'oggetto e invia al tuo indirizzo Docs.
- **Gmail:** *Inoltra*, scrivi \`@nome #etichetta\` nella prima riga sopra «---------- Forwarded message ---------».
- **Outlook / Apple Mail / Thunderbird:** allo stesso modo – nell'oggetto o nella prima riga.
`,"./it/paper.md":`# Originali cartacei (ASN, scatole)

I fogli che conservi ricevono un **numero di archivio (ASN)** e sono tenuti rigorosamente in ordine di numero – l'ordine per argomento sta in Docs.

- Metti un'etichetta "ASN 00123" sulla prima pagina prima della scansione: Docs legge il numero. Oppure premi **Conserva il foglio** su un documento – Docs assegna il numero successivo.
- **Scatole:** una scatola (come fileee), per anno, per tipo o regole tue (ad esempio tag Auto → scatola Auto).
- **Etichette** in PDF per i fogli più comuni, una **data di distruzione** con promemoria.
- Impostazioni: [Archiviazione › Carta](/settings/filing).
`,"./it/people.md":`# Persone, spazi, amministrazione

Ogni persona ha uno **spazio personale**; le **entità** (famiglia, azienda) hanno dei membri. Ogni spazio può essere condiviso in lettura o in scrittura, e ogni documento appartiene a un solo spazio. Impostazioni: [Generale](/settings).

## Accesso

- **Senza accesso** (\`DOCS_AUTH=none\`, configurazione \`examples/single.env\`): Docs funziona per una sola persona, solo su questa macchina.
- **Con accesso** (\`DOCS_AUTH=local\`): ogni persona ha un nome utente e una password (almeno 10 caratteri) e accede dalla scheda di accesso di Docs. \`DOCS_ADMIN_LOGIN\` e \`DOCS_ADMIN_PASSWORD\` nel \`.env\` creano il primo amministratore (una volta sola; poi cambia la password in Docs). L'accesso funziona solo via **https** ([Raggiungibile da fuori](/help/reach)).
- **Da internet** (\`DOCS_AUTH_PROXY=authelia\`): gli stessi account accedono sulla pagina di Authelia, con un secondo fattore. Con \`external\` (ad esempio Authentik) le persone vengono da quel servizio.
- Dopo alcune password sbagliate per un nome utente da un indirizzo (o molte da un indirizzo) ogni nuovo tentativo da lì attende di più, fino a 15 minuti; da un altro indirizzo l’account funziona ancora, quindi nessuno può bloccarlo. Questo resiste a un riavvio.

## Password e sessioni

- **Nuova persona:** un amministratore la crea in [Impostazioni › Persone](/settings/people) con nome, nome utente ed e-mail. Una password data lì è monouso: la persona sceglie la propria al primo accesso. Senza password, scegli **Reimposta password** per ottenerne una monouso.
- **Impostare una password** per un’altra persona richiede la tua password. Con Authelia ogni persona ha bisogno di un indirizzo e-mail.
- **Cambiare la propria password:** [Impostazioni › Generale](/settings) › Cambia password. Gli altri tuoi dispositivi vengono disconnessi.
- **Esci** chiude questa sessione; **Esci ovunque** chiude le sessioni su tutti i tuoi dispositivi (ad esempio dopo aver perso un telefono). Se hai effettuato l'accesso tramite Authelia, esci anche da lì.
- **Uscire con scansioni in attesa:** Docs chiede prima: inviarle ora, tenerle per te (partono solo al tuo prossimo accesso, mai con un altro account) o eliminarle. Il dispositivo dimentica anche il tuo link di invio e la scansione iniziata.
- **Dimenticata:** un amministratore sceglie **Reimposta password** presso la persona in [Impostazioni › Persone](/settings/people) e conferma con la propria password. Docs mostra una sola volta una **password monouso** – da consegnare di persona. Le sessioni della persona terminano; al prossimo accesso imposta prima una nuova password.
- **Nessun amministratore riesce più ad accedere:** sul server \`docker compose exec docs python -m app.auth set-password <login>\`.
- Non esiste un reset via mail.

## Amministrazione

Gli amministratori vedono il gruppo **Amministrazione** nelle Impostazioni: [Persone](/settings/people) (creare, amministratore, attivo, reimpostare la password), [IA](/settings/ai), [Backup](/settings/backup), [Importazione](/settings/import), [Quarantena](/settings/quarantine) e **Codici bancari**. Ricevono i messaggi su backup e integrità. Resta sempre almeno un amministratore attivo.

Con più di una persona solo gli amministratori creano, modificano ed eliminano **tag, corrispondenti, tipi di documento e flussi di lavoro** comuni; tutti li usano. Il registro mostra a ciascuno solo le voci di documenti e spazi che può leggere.

## Gruppi

I gruppi rendono più semplice organizzare gli accessi quando le persone sono tante: in [Impostazioni › Persone](/settings/people) › **Gruppi** un amministratore crea un gruppo (nome, descrizione), aggiunge o toglie persone e dà al gruppo il diritto di **lettura** o **scrittura** sulle entità. Ogni membro riceve quell'accesso; se qualcuno ha anche un diritto proprio, conta il più alto. Togliere una persona da un gruppo (o eliminare il gruppo) le toglie l'accesso subito: elenchi, ricerca, Chiedi, conteggi, esportazione e l'agente seguono immediatamente.

- Uno **spazio personale** lo apre a un gruppo solo il suo proprietario: [Impostazioni › Generale](/settings) › lo spazio › *Condividi con un gruppo*.
- **Servizio di accesso davanti:** con \`DOCS_AUTH_PROXY=external\` (per esempio Authentik) un gruppo può *prendere i membri dal servizio di accesso*: chi è lì nel gruppo con lo stesso nome è membro in Docs, verificato a ogni accesso. Con \`authelia\` fa fede Docs, che scrive i nomi dei gruppi nel file utenti di Authelia (utilizzabili nelle sue regole di accesso).
`,"./it/reach.md":"# Raggiungibile da fuori\n\n![Vie di accesso: porte e indirizzi, reverse proxy, servizio di accesso, Docs, servizi, servizi cloud](/help/architecture.png)\n\nPrincipio: **aprire il meno possibile.** Ogni porta viene pubblicata solo sull'indirizzo indicato per lei nel `.env`. Docker scavalca il firewall della macchina (le regole di ufw non valgono), quindi questo indirizzo è il vero limite – per l'app mai `0.0.0.0`.\n\n| Configurazione | Aperto verso internet | Fuori casa |\n|---|---|---|\n| `single.env` | niente | – |\n| `team-lan.env` | niente | VPN |\n| `team-full.env` | 443 invio, 25 mail | VPN; invio, mail |\n| `exposed-caddy.env` | 443 app con Authelia | ovunque |\n| `exposed-npm.env` | 443 app con Authelia | ovunque |\n\n## Nella rete di casa (Caddy)\n\nDocs fa accedere solo via **https**; via http semplice verso il server risponde \"https richiesto\". Caddy (profilo `caddy`) dà alla rete di casa un indirizzo proprio:\n\n1. Nel `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` e `DOCS_LAN_BIND=` l'indirizzo di questa macchina nella rete di casa (`hostname -I`, ad esempio `192.168.178.20`).\n2. Nel DNS del router (o nel file hosts di ogni dispositivo): `docs.home.arpa` → questo indirizzo.\n3. Apri `https://docs.home.arpa:8443`. Il certificato viene dall'autorità di certificazione propria di Caddy; installa una volta il suo certificato radice su ogni dispositivo. Prendilo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Impostazioni › Sicurezza › Installa certificato › Certificato CA*; iPhone: apri il file, installa il profilo, poi attivalo in *Generali › Info › Impostazioni certificati attendibili*; Windows e macOS: importalo come autorità radice attendibile.\n\nQuesto sito ha una porta propria (8443), pubblicata solo sull'indirizzo della rete locale. Non si fida dell'indirizzo del client: dietro Docker rootless, Docker Desktop, Podman o IPv6 ogni connessione può sembrare provenire dalla rete di casa.\n\nSolo in una rete di cui ti fidi completamente: `DOCS_INSECURE_COOKIE=1` permette l'accesso via semplice `http://<macchina>:8090` – password e sessione sono allora leggibili lungo il percorso.\n\n## Fuori casa con una VPN\n\nLa VPN la configuri tu; a Docs non serve nulla:\n\n- **Fritzbox / router con WireGuard:** nella Fritzbox \"VPN (WireGuard)\", collega il telefono con il codice QR. Il telefono può attivare la VPN da solo quando non è sul Wi-Fi di casa.\n- **Tailscale o Headscale:** sul telefono e sulla macchina Docker. Il sito della rete di casa ascolta solo sull'indirizzo locale: fai annunciare alla macchina la rete di casa come subnet route, oppure metti in `DOCS_LAN_BIND` il suo indirizzo Tailscale.\n\nSe Docs non è raggiungibile (VPN spenta, nessuna rete), l'app si apre comunque e chiede della VPN. Le scansioni attendono sul dispositivo; se la porta di invio è pubblica (`DOCS_INTAKE_URL`), l'app le tenta anche tramite il tuo link di invio personale, e l'avviso dice che arrivano lì solo dopo che una ci è arrivata.\n\n## Solo la porta di invio pubblica\n\nLa porta di invio accetta scansioni e file con un codice personale e non mostra nulla:\n\n1. Nel `.env`: profili `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (lungo, casuale), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Nel DNS: `in.your-domain.com` → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina Docker.\n3. Caddy ottiene il certificato da solo. Il tuo link personale è in [Impostazioni › Fonti](/settings/sources).\n\nLa porta di invio stessa resta su `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy la raggiunge. Non sta mai dietro il servizio di accesso – il codice personale è la chiave.\n\n## L'intera app su internet (Authelia)\n\nSolo con un servizio di accesso davanti: **Authelia** (profilo `authelia`) chiede la password **e** un secondo fattore (app di autenticazione o passkey) prima che si possa raggiungere qualsiasi cosa di Docs. A casa resta la scheda di accesso di Docs – stesso account, stessa password.\n\n1. Parti da `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, gli host `DOCS_APP_HOST` (l'app) e `DOCS_AUTH_HOST` (la pagina di Authelia) sotto un unico dominio `DOCS_AUTH_DOMAIN`, più `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS di entrambi gli host → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina. Poi `docker compose up -d`; le chiavi di Authelia si creano da sole.\n3. Apri l'indirizzo dell'app, accedi sulla pagina di Authelia come amministratore e configura il secondo fattore. Authelia invia un codice di conferma: per mail se `DOCS_AUTH_SMTP_*` è impostato, altrimenti in un file – il primissimo lo leggi sul server con `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSenza servizio di accesso (`DOCS_FORWARD_AUTH=off`) il sito pubblico rifiuta ogni richiesta. I tunnel tramite servizi di terzi (ad es. Cloudflare) non sono previsti: rompono la cifratura.\n\n**Due cose proteggono l’accesso:**\n\n- `DOCS_PROXY_SECRET` (crealo con `openssl rand -hex 32`): solo il passaggio di accesso di Caddy o NPM lo invia a Docs, e Docs accetta una persona dal proxy solo insieme a esso. Un host proxy senza lo snippet di Authelia mostra quindi la scheda di accesso invece di consegnare l’account di qualcuno. Senza il segreto Docs non si avvia in questa configurazione.\n- Un dominio proprio per Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con il portale su `auth.docs.example.com`. Ogni sito sotto il dominio del cookie riceve il cookie di accesso di Authelia, quindi non `example.com` se lì gira anche altro.\n\n**Quanto dura un accesso:** `DOCS_AUTH_INACTIVITY` (predefinito 1h senza richieste), `DOCS_AUTH_EXPIRATION` (al massimo 12h), `DOCS_AUTH_REMEMBER_ME` (3d con «ricordami»; `-1` lo disattiva). Quando un accesso è scaduto, l’app installata va da sola alla pagina di Authelia e poi torna alla pagina in cui era.\n\n**Link con una propria chiave:** l’abbonamento al calendario (`/calendar/…`) e i pulsanti nei promemoria (`/act/…`) passano Authelia, così il calendario del telefono può scaricare le scadenze anche da fuori. Docs firma questi link e scadono; chi ne ha uno può usarlo: rinnova il link del calendario in [Impostazioni › Promemoria](/settings/reminders) se è finito in mani sbagliate. Qualche settimana prima che il link del calendario scada, Docs te lo ricorda.\n\n## Persone con Authelia\n\nNessuno modifica file: Docs gestisce le persone e scrive da sé l'elenco utenti di Authelia.\n\n- **Primo amministratore:** dal `.env` al primo avvio.\n- **Creare, disattivare, rendere amministratore:** [Impostazioni › Persone](/settings/people), come sempre. Disattivata significa nessun accesso, né dalla scheda di accesso né tramite Authelia; le sessioni aperte terminano.\n- **Password:** una sola password per entrambe le vie. Un cambio, o un reset da parte di un amministratore (password monouso), vale per entrambe insieme.\n- **Secondo fattore:** ogni persona lo configura sulla pagina di Authelia (link in [Impostazioni › Generale](/settings)). Senza mail gli amministratori trovano i codici in Impostazioni › Persone › **Messaggi di accesso** e li consegnano di persona.\n- **In Docs:** spazi, entità, appartenenze, amministratori. **In Authelia:** il secondo fattore e l'accesso da fuori.\n- **Indirizzo e-mail:** serve per ogni persona, perché Authelia vi invia i codici del secondo fattore.\n- **Reimpostazione, disattivazione, «Esci ovunque»:** Docs chiude anche le sessioni Authelia che ha visto. Limite: Authelia non dice a Docs quando una sessione ha fatto l’accesso; Docs si basa su quando l’ha vista per la prima volta. Una sessione mai arrivata prima a Docs, e il suo uso su altri siti dello stesso dominio del cookie, durano finché Authelia non le chiude: tieni «ricordami» breve.\n- **Altri servizi:** Authentik (come nella Werkbank) con `DOCS_AUTH_PROXY=external` e `DOCS_FORWARD_AUTH=authentik` – le persone sono allora gestite in Authentik e Docs riprende ciascuna alla sua prima visita. Una directory utenti con interfaccia web come LLDAP (container a sé) può stare dietro Authelia o Authentik.\n\n## Nginx Proxy Manager\n\nProfilo `npm` (modello `exposed-npm.env`), gestito nel browser su `http://127.0.0.1:81` sulla macchina (da altrove: `ssh -L 81:127.0.0.1:81 <macchina>`). Il suo primo accesso `admin@example.com` / `changeme` è noto pubblicamente – cambia subito e-mail e password. Poi tre proxy host, ciascuno con \"Request a new SSL Certificate\", \"Force SSL\" e \"HSTS\", e in *Advanced* il testo del file della cartella `npm/`:\n\n| Host | Inoltra a | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| invio | `intake`, 8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` invia anche `DOCS_PROXY_SECRET` (`authelia-init` lo scrive per NPM dal `.env`). Usalo su ogni host proxy verso `docs` che passa da Authelia; un host senza di esso non può indicare nessuna persona.\n\nNPM serve ogni host sulla sua porta pubblica 443; un host per la rete di casa sarebbe quindi raggiungibile anche da internet. A casa usa l'indirizzo di Authelia, oppure scegli Caddy, che serve la rete di casa su una porta propria.\n\n## Condividere dal telefono\n\n- **Android:** l'app installata compare nel menu di condivisione; i file condivisi finiscono nella pila. Devi aver effettuato l'accesso; altrimenti Docs ti chiede di accedere e condividere di nuovo.\n- **iPhone:** Apple non ammette le app web nel menu di condivisione. Aiuta un comando rapido: nell'app *Comandi Rapidi* creane uno, attiva \"Mostra nel foglio di condivisione\" (file, immagini, PDF), azione *Ottieni contenuti dell'URL*: URL = il tuo link di invio + `/capture`, metodo *POST*, corpo della richiesta *Modulo*, campo `pdf` di tipo *File* = *Input comando rapido*. Allora \"Docs\" compare nel menu di condivisione – anche senza VPN.\n","./it/reminders.md":`# Promemoria

In [Impostazioni › Promemoria](/settings/reminders) scegli dove ti raggiungono i promemoria: e-mail, push sul telefono, Telegram, WhatsApp, ntfy, webhook. C'è anche un **calendario sottoscritto** per il telefono con tutte le scadenze aperte e i termini dei contratti.

- Telegram, WhatsApp, ntfy e i webhook passano da server di altri; per questo lì i messaggi sono **brevi** per impostazione predefinita (senza titolo, importo o nomi).
- Negli spazi con più persone il promemoria arriva a tutti quelli che possono scrivere, ognuno sui propri canali.
- Anche un backup pianificato non riuscito raggiunge così gli amministratori.
- L'indirizzo del calendario è la chiave di queste date: tienilo per te. Vale un anno (la pagina mostra fino a quando); **Nuovo indirizzo del calendario** ne crea uno nuovo in qualsiasi momento e il vecchio smette subito di funzionare.
`,"./it/scan.md":`# Scansionare con telefono e PC

In [Scansiona](/scan) fotografi la carta; Docs trova gli angoli, raddrizza e ritaglia. Puoi regolare la cornice con la lente e scegliere un filtro (colore, grigio, bianco e nero). Più pagine diventano un unico PDF.

- **Scatta foto** apre la fotocamera del telefono (nelle viste incorporate a volte la galleria).
- **Fotocamera dal vivo** mostra l'immagine della fotocamera direttamente nella pagina e resta aperta per più pagine.
- **Sul PC:** trascina le foto nel riquadro o usa la webcam.
- Senza connessione le scansioni aspettano sul dispositivo e vengono caricate dopo. Se Docs ne rifiuta una (troppo grande, link non più valido …), resta con il motivo in **Scansioni in attesa** su questa pagina: riprova, salva come PDF o elimina.
- Le foto originali sono conservate accanto al PDF; i loro metadati (EXIF) solo se lo scegli.

## Scanner centrale: posta comune

Un amministratore segna una cartella sorgente come **posta comune** in [Impostazioni › Fonti](/settings/sources) (per esempio la cartella in cui scrive lo scanner dell'ufficio). Docs legge il **destinatario** nel blocco dell'indirizzo di ogni lettera e lo confronta con le persone e le entità che conosce e con le grafie già imparate.

- **Sicuro** (un nome corrisponde chiaramente, nessun altro): il documento va direttamente nello spazio di quella persona o entità; nessun altro lo vede.
- **Incerto:** aspetta nella **[posta comune](/shared-inbox)**. Un clic su *A …* lo assegna (con annulla); Docs impara come è scritto quel destinatario (per esempio «Familie S.») e la volta successiva invia lì queste lettere da solo.
- **Destinatario sbagliato:** sul documento, *Destinatario sbagliato* lo rimanda nella posta comune; in seguito lettere simili aspettano sempre lì.
- Chi vede la posta comune si imposta: **solo amministratori** (predefinito) o **tutti i membri**. Nessun altro vede mai i suoi documenti.

## Cartella di consegna personale

Con **Cartelle di consegna personali** attivo (amministratori, [Impostazioni › Fonti](/settings/sources)) Docs crea \`/consume/personal/<login>/\` per ogni persona attiva. Ciò che vi arriva – per esempio da un profilo dello scanner «Scansione per Anna» – va nello spazio personale di quella persona; le sottocartelle diventano etichette (\`Steuer/2026/beleg.pdf\` riceve *Steuer* e *2026*). La tua cartella è indicata in [Impostazioni › Generale](/settings). I collegamenti nella cartella vengono rifiutati, il percorso non si può scegliere e la cartella di una persona disattivata viene ignorata.
`,"./it/security.md":`# Sicurezza

## File da fuori

- **Controllo all'arrivo:** il contenuto deve corrispondere al nome del file; i PDF con JavaScript, azioni all'apertura, file incorporati o moduli che inviano dati, i file Office con macro e gli archivi con programmi vanno in quarantena invece che nella pila.
- **Sandbox (facoltativa):** controlla e legge ogni file da fuori in un proprio container senza internet, database né archivio. Se non risponde, il file va in quarantena.
- **Quarantena:** i file che sembrano pericolosi o che non si sono potuti controllare vengono messi da parte invece di essere archiviati. Gli amministratori li vedono in [Impostazioni › Quarantena](/settings/quarantine) con motivo e provenienza e li **rilasciano** (diventano un documento nella pila) o li **scartano**. Un agente IA può solo proporre un rilascio; una persona lo conferma in [Attività](/tasks).
- **Antivirus (facoltativo):** ClamAV accanto alla sandbox, senza internet; un aiutante a parte scarica le firme.
- **Mail:** i mittenti consentiti vengono riconosciuti solo dall'indirizzo del mittente (From), senza SPF né DKIM – vedi [Mail](/help/mail).

## Accesso e sessioni

- Le password sono salvate come hash scrypt; l'accesso funziona solo via https; il cookie di sessione è HttpOnly e SameSite=Strict.
- Dal servizio di accesso davanti (Authelia, Authentik) Docs prende la persona solo per le richieste che passano da Caddy o Nginx Proxy Manager di questo stack (o da un indirizzo in \`DOCS_TRUSTED_PROXIES\`); le stesse intestazioni da altrove vengono ignorate.
- Docs accetta quella persona solo insieme al segreto condiviso \`DOCS_PROXY_SECRET\`, che invia solo il passaggio di accesso di Caddy o NPM; un host proxy senza di esso ottiene la scheda di accesso. Dopo una reimpostazione della password, una disattivazione o «Esci ovunque», Docs rifiuta anche le sessioni del servizio di accesso viste in precedenza.
- Le password sbagliate si contano per login **e** indirizzo, così nessun altro può bloccare un account; al massimo due verifiche di password girano contemporaneamente.
- Le sessioni stanno sul server: uscire (o uscire ovunque) le chiude subito, un cambio di password chiude tutte le altre sessioni, disattivare una persona chiude le sue.
- Le password sbagliate rallentano: dopo alcune, ogni nuovo tentativo attende di più, fino a 15 minuti.
- Condividere verso Docs (\`/share\`) e la documentazione dell'API (\`/docs\`) richiedono una persona che abbia effettuato l'accesso.
- Con più persone solo gli amministratori modificano tag, corrispondenti, tipi di documento e flussi di lavoro comuni; il registro mostra a ciascuno solo ciò che può leggere.
- Da internet Authelia chiede password e secondo fattore prima che Docs sia raggiungibile ([Raggiungibile da fuori](/help/reach)).

## Raggiungibilità

- Ogni porta viene pubblicata solo sul proprio indirizzo; Docker scavalca il firewall della macchina, quindi questo indirizzo è il vero limite.
- **Rete di casa:** la porta propria di Caddy sull'indirizzo locale. **Fuori casa:** una VPN, o l'app dietro Authelia. **Solo l'invio:** scansioni con codice personale, niente da vedere.

## Nei container

- Docs, sandbox, porta di invio e ricevitore di posta: file system in sola lettura, nessun privilegio aggiuntivo, utente 10001, un \`/tmp\` di dimensione limitata, limiti di memoria e processi.
- Caddy, Authelia, i modelli linguistici e il lettore IA girano anch'essi in sola lettura senza privilegi; il lettore IA e l'antivirus non hanno internet.
- Nginx Proxy Manager ha bisogno di root; il suo primo accesso è noto pubblicamente – cambialo subito.

Gli originali non vengono mai modificati; ogni modifica è nel registro (con una catena di checksum).
`,"./it/stack.md":`# Pila e archiviazione

La pila è l'ingresso: ogni nuovo documento non ancora archiviato. Docs legge il testo (livello di testo, altrimenti riconoscimento del testo) e suggerisce titolo, data, importo, scadenza, corrispondente, tipo e tag. Ogni suggerimento dice se è stato **trovato nel testo** o se va **verificato**.

## Decidere

- Con il focus sulla scheda o sulla pagina (non mentre scrivi in un campo): **→** o **↵** prende i suggerimenti e archivia, **←** mette il documento in fondo (dopo), **Canc** lo sposta nel cestino.
- **Z** (o Ctrl/⌘+Z) annulla l'ultima decisione; il documento torna in cima.
- Le cifre **1–9** prendono singoli suggerimenti di tag.
- Archiviando si prendono solo i valori trovati con certezza; i suggerimenti «da verificare» restano aperti finché non li prendi.
- Sul telefono scorri la scheda con il dito: a destra = archivia, a sinistra = dopo. Il cestino è il pulsante sulla scheda; con il mouse non si scorre.

## Modificare i valori

Un tocco su un valore (importo, scadenza, tipo, corrispondente …) prende il suggerimento; un secondo tocco o la matita ✎ lo apre per la modifica. ↵ o uscire dal campo salva, Esc annulla. I valori modificati portano "✎ da te".

## Vista grande

Un clic sull'anteprima mostra il documento in grande dentro l'app, con tutte le pagine e lo zoom; da lì si apre anche in una nuova scheda o si scarica.

## Sul telefono e nelle finestre strette

Il documento riempie la scheda e i dettagli fluttuano sopra, semitrasparenti. La maniglia in cima al pannello li comprime a titolo e pulsanti quando vuoi vedere di più del documento.

Le parole sconosciute non vengono mai create di nascosto; i nuovi tag compaiono solo quando li prendi.
`,"./it/start.md":`# Per iniziare

Docs custodisce i tuoi documenti cartacei e i tuoi file. Tutto ciò che è nuovo arriva prima nella **pila**; lì controlli i suggerimenti e archivi. Ritrovi le cose con **ricerca, tag e viste** – non ci sono cartelle.

- **Portare dentro:** il pulsante Carica, trascinare file nella finestra, scansionare con il telefono, inviare una mail al tuo indirizzo, una casella di posta, una cartella di rete o un'importazione da Paperless-ngx o Papra.
- **Archiviare:** nella [pila](/) prendi i suggerimenti (tasto ↵) o correggili.
- **Trovare:** ricerca in alto – anche come domanda ("Quando scade l'assicurazione dell'auto?") – oppure apri una vista in [Documenti](/documents).
- **Fare:** [Attività](/tasks) mostra cosa è in scadenza (ad esempio fatture non pagate con una scadenza).
`,"./it/workflows.md":`# Flussi di lavoro e attività

I flussi di lavoro sono una cassetta degli attrezzi: **quando** succede qualcosa **e** valgono delle condizioni, **allora** partono delle azioni. Configurali in [Impostazioni › Flussi di lavoro](/settings/workflows). Con più persone gli amministratori modificano i flussi comuni.

- **Eventi:** arriva un documento, viene archiviato, viene impostato un tag, si avvicina una data, un ritmo (ogni giorno, ogni settimana, ogni mese), un pulsante.
- **Azioni:** aggiungere o rimuovere tag, impostare un campo (ad esempio today, today+14, il suggerimento), ricordare, scrivere nel registro.
- **Pulsanti** (ad esempio "Pagato") compaiono su ogni documento a cui si adattano le loro condizioni – anche come link nei promemoria.
- Modelli già pronti: *Riconosci fattura, Ricorda prima della scadenza, Pagato*; disattivati *Documenti non elaborati* e *Distruggi il foglio*.
`,"./ja/accounts.md":`# 契約と口座

[契約と口座](/accounts) では、契約に関するものを Docs がまとめます: **口座、ローン、年金、保険、貯蓄**。

- **文書:** 契約番号または IBAN が記載された文書は自動的にその契約に属します。それ以外の文書は手動でリンクできます。
- **推移:** 文書から読み取った値です – 明細書ごとの残高、年次通知ごとの年金見込額、ローンの年次明細ごとの残債、解約返戻金。計算は行いません。本文から読み取った値は **提案** です（グラフでは中抜きの点）。明細書ファイルからの残高はすぐに確定されます。
- **期限:** 解約期限と契約終了日はスマートフォンのカレンダーに表示され、リマインダーになります。

## 口座

口座は種類「口座」の契約です。その値は明細書による**最後に分かっている残高**です。取引は**明細ファイル**（オンラインバンキングの CAMT.053/052、MT940、CSV）から取り込みます。Docs が銀行に接続することはありません。

- 取り込み後、Docs はどの取引がどの未払い請求書に当たるかを提案します（金額と通貨、請求書番号、支払参照番号、IBAN、名前、日付）。**提案だけです：** あなたが確認すると、請求書は支払済みになります。
- 「証憑なし」は領収書が欠けている取引を一覧します。証憑をリンクするか、「証憑不要」にします。
- **振込：** 未払いの請求書にチェックを入れて確認し、**pain.001** ファイルを作ってオンラインバンキングにアップロードします。SEPA ファイルは**ユーロのみ**です。
- 未払いの請求書ごとに銀行アプリ用の **QR コード**：ユーロの支払いには **GiroCode**、スイスまたはリヒテンシュタインの IBAN への CHF・EUR の支払いには**スイス QR 請求書**（受取人の住所と QR または RF 参照番号は請求書で一度入力）。**QR コードを読む** で、スキャンした請求書に印刷された QR 請求書や GiroCode を支払い欄に取り込めます。
- **IBAN チェック**はすべての IBAN 対応国についてオフラインで行います：長さ、構成、チェックディジット。13 か国（フランス、イタリア、スペイン、ベルギー、ポーランドなど）では口座番号のチェックディジットも検査します。銀行名と BIC は内蔵の銀行ディレクトリ（ドイツ、オーストリア、スイス、フランス、イタリア、スペイン、オランダ、ベルギー、英国ほか）から取得します。ドイツの IBAN については、管理者が[設定 › 銀行コード](/settings/bank-codes)でドイツ連邦銀行の銀行コードファイル（bundesbank.de の TXT）をアップロードできます。こちらが優先され、所在地も加わります。Docs は履歴も確認し、既知の取引先の IBAN が突然変わったときに警告します。本当の受取人確認は銀行が行います。

## 通貨

すべての口座と契約に**通貨**（EUR、CHF、GBP など）があります。金額は通貨付きで、使用言語の書式で表示されます。取引は明細書の通貨を保ちます。

## どの銀行の CSV でも

CSV の形式は銀行ごとに異なります。Docs はドイツ、オーストリア、スイス、フランス、オランダ、イタリア、スペインの一般的な形式を認識します。未知の形式では最初の行を表示し、どの列が日付、金額（または出金と入金）、名前、IBAN、摘要、参照番号か、日付と金額の書き方、区切り文字、見出し行を一度だけ尋ねます。Docs は**口座ごとに列を記憶**します。銀行が出力形式を変えたら「CSV の列を忘れる」を選んでください。

## 国と課税年度

[設定](/settings) › 国 で税金を申告する国を設定します（未設定なら言語から判断します）。ビュー「昨年の税金」「今年の税金」はその国の**課税年度**に従います：英国は 4 月 6 日から、オーストラリアは 7 月 1 日から、ニュージーランド、インド、香港は 4 月 1 日から、南アフリカは 3 月 1 日から、それ以外は暦年です。
`,"./ja/ai.md":`# AI とエージェント（サブスクリプション）

[設定 › AI](/settings/ai) では、用途ごとにサービスを選びます: **候補、質問、文字認識、意味検索**。

- ローカル（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter、または独自のサービス。
- **エージェント（サブスクリプション）:** API キーの代わりに、あなたのサブスクリプションで Claude Code、Codex または OpenCode を使います。インストールとサインインは設定画面で直接行えます（クリックできるリンク付きのターミナル）。エージェントはシェルやファイルにアクセスできません。Docs のツールを使う場合は質問した人として動き、その人が見られるものだけを見て、変更は提案としてのみ行います。サブスクリプションは個人用です。
- **専用のコンテナー:** Compose ではエージェントはコンテナー \`agent\` で動きます（\`COMPOSE_PROFILES\` にプロファイル \`agent\` を追加）。Docs のデータ、データベース、\`.env\` には触れません。Docs がそこで起動するのは決められたコマンド（実行、インストール、サインイン、サインアウト、状態）だけです。Docs のツールを有効にすると、エージェントは短期間だけ有効なトークンでのみそれらに届きます。Compose を使わない場合（お試し、Windows）は Docs のプロセス内でそのデータの隣で動き、設定画面にその旨が表示されます。
- ネットワーク外のサービスは、文書の内容がそこへ送られることをあなたが確認した後にのみ動作します。
## このコンピューターの AI ツール（デスクトップアプリ）

デスクトップアプリ自身の Docs には AI モデルは含まれていません。選べるのは外部プロバイダー、独自サービス（自分で動かしている Ollama や LM Studio を*独自サービス*として）、サブスクリプションのエージェントで、Compose のサービスはそこでは提供されません。

[デスクトップアプリ](/help/desktop) を *このコンピューターのみ* モードで使うと、ローカルの AI ツールはキーを使って MCP 経由で \`http://127.0.0.1:<ポート>/mcp\` の Docs にアクセスできます。アプリは *このコンピューター › AI ツールを接続* に、アドレス、キー、Claude Code（\`claude mcp add …\`）、Claude Desktop、その他の MCP クライアント向けのすぐ使える設定を表示します。**トークンを更新** すると古いキーは使えなくなります。このキーでこの Docs のすべての文書を開けるので、パスワードと同じように保管してください。

サブスクリプションのエージェント（Claude Code、Codex、OpenCode）はこのモードでは Docs の中で動き、コンピューターに **Node.js** が必要です。アプリには含まれていません。ない場合は [設定 › AI](/settings/ai) に表示されます。[nodejs.org](https://nodejs.org/) からインストールしてください。
`,"./ja/backup.md":`# バックアップ

バックアップは、Docs がなくても開ける **読めるフォルダー** です:

\`\`\`
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

すべての設定は [設定 › バックアップ](/settings/backup) にあります（管理者）。

## 定期バックアップ

- **頻度:** 毎日、毎週または毎月、指定した時刻に実行します。Docs が停止していた間に逃した回は、次の起動時に実行されます。
- **フルまたは差分:** フルでは、毎回のバックアップにすべてのファイルが含まれます。差分では、毎週または毎月フルバックアップを作成し、その間は追加されたものだけを保存します（\`..._diff\`、横にあるフルバックアップを参照します）。
- **ローテーション:** 最新の N 個のフルバックアップが、その差分バックアップとともに残ります。それより古いものは削除されます。手動で作成したバックアップは決して削除されません。

## 保存先

- **バックアップフォルダー:** Compose では専用のボリューム（\`DOCS_BACKUP_PATH\`）です。別のディスクまたは NAS の共有に置くのが最適です。
- **WebDAV:** Nextcloud、ownCloud、ほとんどの NAS – フォルダーのアドレス、ユーザー名、パスワードを指定します。
- **rclone:** OneDrive、SharePoint（Microsoft 365）、S3、SFTP など多数。\`docker compose exec docs rclone config\` で設定し、\`remote:folder\` を入力します。他社のクラウドには **crypt** リモートを使ってください: ファイルは家の外に出る前に暗号化されます。
- 「保存先を確認」で、保存先に接続でき書き込めるかをテストします。

## データの整合性

毎回のバックアップの前に、Docs はすべての原本を読み直し、保存時から保持しているチェックサムと比較します。監査ログのチェーンと最新のバックアップも検査します。必要に応じて、独自の頻度でも実行できます。

- 検査で問題が見つかってもバックアップは実行されます（問題のないものはすべて保存され、破損したファイルは \`docs.json\` に記載されます）。ただし、すべてが正常に戻るまで **古いバックアップは削除されません**。
- 検出結果と失敗したバックアップは、管理者の [リマインダーのチャネル](/settings/reminders) に届きます。

## 復元

- **アプリ内で:** セットの横の「元に戻す」で、ここにない文書をすべて戻します – ID、タグ、テキスト、ゴミ箱の状態も同じです。上書きや削除は行いません。
- **ある状態に完全に戻す**（すべてを置き換える）: Docs を停止し、データボリュームを空にしてから、\`docker compose run --rm docs python -m app.backup restore /backups/<set>\` を実行します。SQLite ではデータベースのコピーが使われ、PostgreSQL ではすべてが \`docs.json\` から再構築されます。差分セットの場合は差分セットを指定してください。対応するフルセットがその横にある必要があります。
- **別の場所で:** \`docs.json\` と \`SPEC.md\` には、別のプログラム（または AI）が文書を引き継ぐのに必要なすべてが記載されています。
`,"./ja/desktop.md":`# デスクトップアプリ

**Windows、Linux、macOS** 用のデスクトップアプリは、Docs を専用ウィンドウに表示し、ブラウザーではできないことを追加します: **監視フォルダー**、**送る › Docs**、**スキャナー**、**通知領域**のアイコン。最初の起動時に 2 つのモードのどちらかを選びます:

- **Docs サーバーに接続:** Docs はサーバー、NAS、または社内で動いており、アプリはクライアントです。Docs がすでにどこかに設定されている場合や、複数の人が使う場合に選びます。
- **このコンピューターのみ:** アプリが自分の Docs をバックグラウンドで起動します。サーバーも Docker もサインインも不要です。文書はあなたのユーザーフォルダーに保存されます。Docs を試すときや、この PC で自分だけが使うときに選びます。[サーバーへ移行](/help/desktop#サーバーへ移行) を参照してください。

## プロファイル

コンピューターの各ユーザーアカウントには独自の設定があります。1 つのアカウントを複数人で共有する場合は、1 人に 1 つ**プロファイル**を追加します。それぞれが独自の Docs アドレス、独自の接続（サインイン）、独自の監視フォルダーを持ちます。プロファイルはウィンドウと通知領域で切り替えます。あるプロファイルのフォルダーのファイルは、その人の Docs にだけ送られます。

## 接続

サーバープロファイルでは、アプリが Docs を開きます。いつもどおりサインインしてください。Docs は **デスクトップアプリを接続しますか？** と尋ね、コードを表示します。アプリにも同じコードが表示されます。**接続** をクリックすると、アプリは専用のキーを受け取ります。このキーでできるのは**あなたの個人スペースにファイルを置くことだけ**で、それ以外（読み取りや検索）はできません。[設定](/settings) › *デスクトップアプリ* で接続済みのアプリを確認し、**接続解除** で削除できます。*すべての場所からサインアウト* やパスワードのリセットでも終了します。キーはシステムのキーチェーンに保存されます。

前段にサインインサービス（Authelia）がある場合、アプリのアップロード用パスだけがそれを通過し、Docs 自身がキーを確認します。Authentik の場合は \`^/api/v1/device/(claim|me|upload|disconnect)$\` を認証不要のパスとして追加してください。

## 監視フォルダー

各プロファイルは \`ドキュメント/Docs/<名前>\` を提案します。別のフォルダーも選べます。そこに置いた新しいファイルは Docs に送られ、**サブフォルダー名はタグになります**。その後ファイルはサブフォルダー **送信済み**（作成時の言語）に移動し、拒否されたファイルは **Docs-abgelehnt** に移動します。書き込み中のファイルは、変化しなくなってから取り込まれます。**オフライン** のときはファイルが待機し、後でアップロードされます。通知領域から監視フォルダーを一時停止できます。

## 送るとプログラムから開く

- **Windows:** ファイルを右クリック › **送る › Docs**、または *プログラムから開く › Docs*。
- **Linux:** ファイルマネージャーで *プログラムから開く › Docs*。
- **コマンドライン:** \`docs-desktop --send ファイル1.pdf ファイル2.jpg\`。

ファイルは *「送る」とスキャナーに使用* と表示されたプロファイルに送られます。元のファイルはそのまま残ります。

## スキャナー

- **Windows:** WIA。ほぼすべてのメーカーのスキャナーに対応します。スキャナーを選び、1 ページまたは複数ページ（給紙装置も可）をスキャンすると、**1 つの PDF** になります。TWAIN は提供していません。WIA が同じ機器をカバーします。
- **Linux、macOS:** プログラム \`scanimage\`（パッケージ *sane-utils*、macOS では Homebrew の *sane-backends*）で、クリックごとに 1 ページ。これがない場合、スキャンは使えません。

既存の PDF は決して変更されません。スキャンは画像を再圧縮せずに新しい PDF になります。

## このコンピューターのみ

Docs は \`http://127.0.0.1:<ポート>\` で動き、このコンピューターにだけ応答します。アプリがあなたのキーチェーンに保存しているキーがなければ、このコンピューターの他のアカウントやプログラムは何も得られません。

- **ローカルポート:** 既定は 8765（または次の空きポート）。アプリの *このコンピューター* で変更できます。起動時にポートが使用中なら、アプリがそれを知らせ、空いているポートを提案します。
- **文字認識:** Windows ではドイツ語と英語がアプリに含まれます。他の言語は [設定](/settings) › 管理 › *文字認識の言語* でインストールします。Linux と macOS では Tesseract をインストールしてください（\`tesseract-ocr\`、\`tesseract-ocr-deu\`、macOS: \`brew install tesseract tesseract-lang\`）。
- **AI:** アプリには AI モデルは含まれていません。提案、質問、難しいスキャンの AI 文字認識、意味検索は、[設定 › AI](/settings/ai) で選んだプロバイダー（Claude、OpenAI、Mistral、Gemini、OpenRouter、または自分で動かしている Ollama や LM Studio などの独自サービス）か、サブスクリプションのエージェントを使います。文書の内容が外部サービスに送られるのは、あなたが確認した後だけです。AI がなくても、ルールと学習ですべて動きます。
- このコンピューターの **AI ツール**（Claude Code、Claude Desktop、その他の MCP クライアント）: [AI](/help/ai) を参照してください。
- ログ: *このコンピューター › ログを開く*。Docs が予期せず停止した場合、アプリが再起動します。

## サーバーへ移行

2 つのモードの間で同期は行われません。移行の手順:

1. アプリの Docs で: [設定 › バックアップ](/settings/backup) – バックアップセットを作成します。
2. サーバーに Docs を設定し、そこでバックアップセットを復元します（[バックアップ](/help/backup)）。
3. アプリで: プロファイル **Docs サーバーに接続** を追加し、*このコンピューター* のプロファイルを削除します（そのデータは削除するまでユーザーフォルダーに残ります）。

## インストール

Windows（\`.exe\`）、Linux（\`.deb\`、\`.rpm\`、AppImage）、macOS（\`.dmg\`、Apple シリコンと Intel）のインストーラーはリリースページにあります。まだ署名されていません: Windows SmartScreen は一度確認します（*詳細情報 › 実行*）。macOS では最初にアプリを右クリック › **開く** で起動してください（または *システム設定 › プライバシーとセキュリティ › このまま開く*）。
`,"./ja/documents.md":`# 検索、絞り込み、質問

[文書](/documents) では、まず **ビュー** がタイルで表示されます: 標準で *要対応、未払い、最近保管、今年の税務、契約と保険、銀行の明細書、紙の原本、ゴミ箱* – さらに独自のビューも表示されます。

- 上部の **検索**: 語句、意味、またはその両方で検索します。入力が質問のように見える場合は、AI が検索結果の上に出典 [1]、[2] 付きで回答します。
- 左側の **フィルター**（スマートフォンでは「フィルター」ボタン）: ステータス、タググループ、取引先、種類、ボックス。複数のフィルターを組み合わせられます。
- **ビューとして保存** すると、検索とフィルターが新しいタイルになります。タイルは並べ替えたり非表示にしたりできます（「ビューを編集」）。
- **ZIP でエクスポート** すると、現在の検索・フィルター・ビューのすべての結果の原本を、一覧（CSV）付きの ZIP でダウンロードできます。5,000 件（\`DOCS_EXPORT_MAX\`）を超える場合は先頭の分だけが入り、Docs がその旨を表示します。
- 長い一覧は少しずつ読み込まれます: 末尾の **さらに読み込む**。
`,"./ja/filing.md":`# タグ、取引先、種類

整理はラベルだけで行います。文書は付いている **すべての** タグから見つかります。

- グループ付きの **タグ**（例: *分野*: 家、車、保険）と **ステータス**（要対応、完了、重要、未払い、支払済み、税務用）。
- **取引先**（HDI、Sparkasse …）と **文書の種類**（請求書、契約 …）。
- すべてのラベルには **割り当てルール** があります: 学習（自動）、語句、完全一致、または正規表現。候補はこれらから作られます。
- 編集、統合、削除: [設定 › 分類](/settings/filing)。複数のユーザーがいる場合、共有のラベルを変更できるのは管理者だけで、全員がそれを使います。
`,"./ja/import.md":`# Paperless-ngx と Papra からの取り込み

[設定 › 取り込み](/settings/import)（管理者）で、Paperless-ngx、Papra または Docs のバックアップから文書を移せます – タグ、取引先、種類、テキスト、ASN、メモ、独自フィールドも一緒です。ファイルはビット単位でそのまま保持され、既存のテキストが引き継がれます（文字認識はやり直しません）。既にあるものはスキップされるため、2 回目の実行では新しいものだけが追加されます。取り込んだ文書は保管済みとして扱われ、ワークフローは実行されません。

まず **確認**（何があるかを数えます）、次に **取り込みを開始** を押します。取り込みはバックグラウンドで実行され、停止できます。

## Paperless-ngx: エクスポート（推奨）

1. Paperless でエクスポートします: \`docker compose exec webserver document_exporter ../export\`（\`--passphrase\` なし。\`--zip\` も使えます）。
2. Docs の \`.env\` に \`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\` を設定します – Docs からはこのフォルダーが \`/import/paperless\` として読み取り専用で見えます。
3. 取り込み › Paperless-ngx: エクスポート で、フォルダーを選び、確認して開始します。

引き継がれるもの: タイトル、本文、日付、取引先、種類、割り当てルールと色付きのタグ、ASN、メモ、独自フィールド。Paperless の受信トレイタグが付いた文書はスタックに入ります。ゴミ箱の文書はチェックを付けた場合だけです。

## Paperless-ngx: API

アドレスと API トークン（Paperless: プロフィール › API auth token）。トークンは今回の実行にだけ使われ、保存されません。Paperless が別のマシンで動いている場合に便利です。

## Papra: データフォルダー

Papra には独自のエクスポート機能がないため、Docs はそのデータフォルダーを直接読み取ります:

1. Docs の \`.env\` に \`PAPRA_IMPORT_DIR=/path/to/papra/app-data\`（\`db/\` と \`documents/\` を含むフォルダー）を設定します。
2. 取り込み › Papra: データフォルダー で、確認して開始します。

Papra が暗号化して保存しているファイルは、API 経由でのみ取り込めます。

## Papra: API

アドレスと、\`organizations:read\`、\`documents:read\`、\`tags:read\` の権限を持つ API キー（Papra: 設定 › API keys）。アカウントのすべての組織が引き継がれます。

## Docs のバックアップ

\`/import\` またはバックアップフォルダーにあるバックアップセット – インストール間の移行や、2 つのインストールの統合に使います。
`,"./ja/install.md":`# スマートフォンのアプリ

Docs は Web アプリ（PWA）です: ブラウザーで開き、**ホーム画面に追加** を選んでください。インストールには **https** が必要です – 自宅では Caddy のアドレスを使い、そのルート証明書をスマートフォンに入れます。[外部からのアクセス](/help/reach) を参照してください。

- **自宅で:** 自宅のネットワークでアドレスを開いてインストールします。外出先でのスキャンはスマートフォン上で待機します。
- **外出先で** VPN を使うか、アプリがインターネットに公開されていれば Authelia 経由で: どこでもすべての機能を使えます。
- **受付アプリ:** 受付リンクを独立したアプリとして使えます – スキャンと送信のみです。
- スマートフォンでは、下部にスタック、文書、スキャン、タスク、**その他**（契約と口座、設定、ヘルプ、**ファイルをアップロード**、待機中のスキャンがあればその一覧）が表示されます。
- **送信待ちのスキャン:** まだ Docs に届いていないスキャンは、理由とともに [スキャン](/scan) に一覧表示され、その数はバーのスキャンに表示されます。それぞれ再試行、PDF として保存、削除ができます。

## サーバー側

Docs のコンテナーはユーザー 10001 として動きます。コンテナーが書き込むマシン上のフォルダー – スキャナー用フォルダー（\`./consume\`）とバックアップ用フォルダー（\`./backups\`）– はこのユーザーの所有でなければなりません。そうでないと、バックアップや「取り込み後に移動」が失敗します。Docs のフォルダーで一度だけ実行します:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

NAS の共有フォルダーは \`uid=10001\` でマウントしてください。取り込み用フォルダーは読み取りできれば十分です。
## デスクトップアプリ

Windows、Linux、macOS 用に、監視フォルダー、*送る › Docs*、スキャナー、通知領域のアイコンを備えた[デスクトップアプリ](/help/desktop)もあります。最初の起動時に選びます:

- **Docs サーバーに接続** – Docs はサーバーまたは NAS で動きます（このページ）。アプリはクライアントです。複数の人やどこからでもアクセスする場合に。
- **このコンピューターのみ** – アプリが自分の Docs を起動します。サーバー、Docker、サインインは不要です。試すときや 1 台の PC を 1 人で使うときに。文字認識は Tesseract、AI は自分で選んだプロバイダーかサブスクリプションのエージェントのみで、PC に AI モデルは置きません。後でバックアップセットを使って[サーバーへ移行](/help/desktop#サーバーへ移行)できます。
`,"./ja/languages.md":"# 言語\n\nDocs は英語、ドイツ語、フランス語、スペイン語、イタリア語、中国語、日本語に対応しています。言語は [設定 › 一般](/settings) で変更できます。選択しない場合、Docs はブラウザーの言語に従います。\n\n## 言語の追加\n\n各言語は、すべてのテキストを含むファイル 1 つと、ヘルプ用のフォルダー 1 つで構成されます:\n\n- `frontend/src/locales/<code>.json` – `en.json` をコピーし、値を翻訳します。キーはそのままにしてください。翻訳されていないテキストは英語で表示されます。\n- `frontend/src/help/<code>/<topic>.md` – ヘルプのトピックごとに 1 ファイル。1 行目の `# Title` がタイトルになります。翻訳されていないトピックは英語で表示されます。\n- `npm run check-i18n` はキー、プレースホルダー、複数形をチェックします。`--strict` を付けると、翻訳されていないテキストもエラーになります。\n\n新しい言語は自動的にメニューに表示され、誰かが選んだときにだけ読み込まれます。\n\n## プレースホルダーと複数形\n\n- `{0}`、`{1}` はプログラムが値を埋め込むため、そのまま残してください。\n- 複数形はその言語の規則に従います: `{0, plural, one {# page} other {# pages}}`。形が多い言語では `few`、`many` … を追加します。複数形のない言語（中国語、日本語）では `other` だけで十分です。`#` は数値です。\n- 日付、金額、サイズはブラウザーがその言語に合わせて書式設定するため、翻訳は不要です。\n","./ja/mail.md":`# メールで Docs へ送信、受付リンク

**メール取り込みアドレス:** 文書を \`tag1+tag2+name@docs.example.com\` に送ります。各部分がタグになり（入力ミスも認識されます）、最後の部分には人を、いずれかの部分にはスペース（例: 世帯）を指定できます。不明な語は提案されるだけです。

- あなた用に登録された送信者からのメールだけが受け付けられます。
- **送信者の確認は簡易的です:** Docs はメールに書かれた送信者アドレス（From）だけを照合し、SPF や DKIM は確認しません。このアドレスは簡単に偽装できます – あなたの Docs アドレスと許可された送信者の 1 つを知っている人は、あなたのスタックに文書を置けます。届いた文書は未確認の文書として扱われ、既存の文書を変更することはありませんが、予期しないメールに基づいて行動する前（たとえば請求書の支払い）には確認し、アドレスは他人に教えないでください。IMAP 経由のキャッチオールメールボックスを使うと、メールプロバイダーの迷惑メール・なりすましフィルターも加わります。
- アドレスの **人が不明** な場合（入力ミスを考慮しても）: 送信者がちょうど 1 人のユーザーに属していれば、メールはその人に届きます。1 人用の Docs ではその人に届きます。それ以外の場合は拒否されて記録されます – 別の人のところに届くことはありません。
- 方法は 2 つあります: IMAP 経由のキャッチオールメールボックス – 開放ポート不要 – または Docs 独自のメール受信機能（Compose プロファイル *mx*、ポート 25）。

**受付リンク:** 個人用のリンクで **受付アプリ** が開きます – 補正付きのスキャンとアップロードのみができます。受付ポートだけが公開されている外出先に最適です。サインインは不要で、リンク内の個人コードが鍵になるため、リンクは他人に渡さないでください。スマートフォンでは「ホーム画面に追加」を選んでください。 一度接続がある状態で開けば、リンクはネットワークがなくても開きます。その間スキャンはスマートフォンで待機します。[設定 › 取り込み元](/settings/sources) の **新しいリンク** で新しいリンクを作ると、古いリンクはすぐに使えなくなります。

## メールボックスとフォルダー

- **メールボックス**（IMAP）: 各ユーザーが [設定 › 取り込み元](/settings/sources) で自分のものを追加します。暗号化は SSL/TLS（ポート 993）または STARTTLS（143）。*なし* はパスワードが読める形で送られるため、家庭内ネットワークでのみ使います。Docs は指定したフォルダーだけを開き、希望すれば取得したメールにタグを付けます。
- **フォルダー**（管理者）: コンテナーにマウントしたスキャナーの共有フォルダー（例: \`/consume\`）または WebDAV のクラウドフォルダー。新しいファイルはスタックに届き、その後 Docs は設定に従って保持、移動、削除します。
- メールボックスやフォルダーのアドレスまたはユーザーを変えた場合は、パスワードを再入力してください。パスワードが確認なしに別のサーバーへ送られることはありません。

## 家庭内ネットワークのアドレス

メールボックス、クラウドフォルダー、Webhook、ntfy、インポートはインターネット上のアドレスに接続できます。家庭内ネットワークのアドレス（NAS、自前のメールサーバー）は、管理者が [設定 › 取り込み元](/settings/sources) › **家庭内ネットワークのアドレス** に登録するまで閉じたままです: ホスト名、アドレス、ネットワーク全体をカンマ区切りで指定します（例: \`nas.home.arpa, 192.168.178.0/24\`）。\`.env\` の \`DOCS_ALLOW_INTERNAL_HOSTS\` でも追加できます。

## 自分のアドレスと許可された送信者

[設定 › 取り込み元](/settings/sources) で、各ユーザーは二つのリストを管理します（管理者は全員分を編集できます）：

- **自分のメールアドレス**――自分が送信に使うアドレス（例：\`anna@gmx.de\`、\`anna.schmidt@gmail.com\`）。各アドレスは一人だけのもので、すでに他の人のアドレスであれば Docs は拒否します。誰がメールを転送したかを Docs に伝えます。
- **許可された送信者**――あなた宛てにメールを送ってよい他の送信者。例：\`rechnung@stadtwerke.de\`、ドメイン全体なら \`@stadtwerke.de\`。同じ送信者を複数の人が登録できます。

## 共有受信箱のアドレス

\`eingang@docs.example.com\`（または \`inbox@…\`。名前は管理者が決めます）宛てのメールは[共有受信箱](/help/scan)に入ります。中央スキャナーと同様に添付の手紙が宛先を決め、確実なものは宛先へ直接、不確かなものは待機します。登録済みの送信者のみ受け付けます。

## @名前 と #タグ で転送

**自分のアドレス**からメールを転送するとき、メールの**件名**または**最初の数行**（転送部分より上）に \`@名前\` と \`#タグ\` を書きます：

- 件名 \`Fwd: Stromrechnung @kristian #steuer\` ――Kristian のスペースにタグ *Steuer* 付きで入ります。
- \`@haushalt\` ――組織「家庭」へ。\`#auto #versicherung\` ――タグ二つ。

\`@名前\` はログイン名、名前、または組織（小さな入力ミスは許容）で、あなたが**書き込み**できるスペース（自分のスペース、書き込み権のある組織、またはあなたかあなたのグループに公開された個人スペース）にだけ有効です。不明確、不明、または許可されていない場合、メールは共有受信箱で待ちます（共有受信箱がなければ拒否）。間違った人に届くことはありません。他の送信者からのマークは無視されます。Docs はタイトルとメモからマークを取り除きます。どのアドレスでも使え、IMAP で取得する通常のメールボックスでも有効です（そこでは拒否された \`@名前\` のメールはメールボックスのスペースに残ります）。

- **GMX / WEB.DE：** *Weiterleiten* で件名の最後に \`@名前 #タグ\` を追加し、Docs のアドレスに送信。
- **Gmail：** *転送* で「---------- Forwarded message ---------」の上の最初の行に \`@名前 #タグ\` を書きます。
- **Outlook / Apple Mail / Thunderbird：** 同様に、件名または最初の行に。
`,"./ja/paper.md":`# 紙の原本（ASN、ボックス）

保管する紙には **アーカイブ通し番号（ASN）** が付き、厳密に番号順で保管されます – テーマ別の整理は Docs の中で行います。

- スキャン前に 1 ページ目に「ASN 00123」のラベルを貼ると、Docs が番号を読み取ります。または文書で **紙を保管** を押すと、Docs が次の番号を付与します。
- **ボックス:** 1 つのボックス（fileee と同様）、年別、種類別、または独自ルール（例: タグ「車」→ ボックス「車」）。
- 一般的なシート用の **ラベル** を PDF で作成でき、リマインダー付きの **廃棄日** も設定できます。
- 設定: [分類 › 紙](/settings/filing)。
`,"./ja/people.md":`# ユーザー、スペース、管理

各ユーザーには **個人スペース** があり、**組織**（世帯、会社）にはメンバーがいます。各スペースは閲覧用または編集用に共有でき、すべての文書はいずれか 1 つのスペースに属します。設定: [一般](/settings)。

## サインイン

- **サインインなし**（\`DOCS_AUTH=none\`、構成 \`examples/single.env\`）: Docs は 1 人用として、このマシンだけで動作します。
- **サインインあり**（\`DOCS_AUTH=local\`）: 各ユーザーにログイン名とパスワード（10 文字以上）があり、Docs のサインインカードでサインインします。\`.env\` の \`DOCS_ADMIN_LOGIN\` と \`DOCS_ADMIN_PASSWORD\` で最初の管理者を作成します（1 回だけ。その後 Docs でパスワードを変更してください）。サインインは **https** でのみ行えます（[外部からのアクセス](/help/reach)）。
- **インターネットから**（\`DOCS_AUTH_PROXY=authelia\`）: 同じアカウントで Authelia のページからサインインし、2 つ目の認証要素を使います。\`external\`（例: Authentik）の場合、ユーザーはそのサービスから来ます。
- 1 つのアドレスから 1 つのログイン名でパスワードを何回か間違えると（または 1 つのアドレスから多数）、そこからの次の試行ごとに待ち時間が長くなり、最大 15 分になります。別のアドレスからはアカウントを使い続けられるため、他人がロックすることはできません。再起動後も維持されます。

## パスワードとセッション

- **新しいユーザー:** 管理者が [設定 › ユーザー](/settings/people) で名前、ログイン名、メールアドレスを入力して作成します。そこで設定したパスワードはワンタイムパスワードで、本人は最初のサインイン時に自分のパスワードを設定します。パスワードを設定しなかった場合は **パスワードをリセット** でワンタイムパスワードを発行します。
- ほかの人の **パスワードを設定** するには、あなた自身のパスワードが必要です。Authelia を使う場合、全員にメールアドレスが必要です。
- **自分のパスワードを変更:** [設定 › 一般](/settings) › パスワードを変更。ほかの端末はサインアウトされます。
- **サインアウト** はこのセッションを終了し、**すべての端末でサインアウト** はすべての端末のセッションを終了します（例: スマートフォンを紛失したとき）。Authelia 経由でサインインした場合は、Authelia からもサインアウトします。
- **待機中のスキャンがある状態でサインアウト:** Docs が先に確認します。今すぐ送信、自分用に残す（再びサインインしたときにだけ送信され、ほかのアカウントでは決して送信されません）、または削除。端末は受付リンクと作業中のスキャンも忘れます。
- **忘れた場合:** 管理者が [設定 › ユーザー](/settings/people) で対象のユーザーの **パスワードをリセット** を選び、自分のパスワードで確認します。Docs は **ワンタイムパスワード** を一度だけ表示します – 本人に直接伝えてください。その人のセッションは終了し、次回のサインインで最初に新しいパスワードを設定します。
- **管理者が誰もサインインできない場合:** サーバーで \`docker compose exec docs python -m app.auth set-password <login>\`。
- メールによるリセットはありません。

## 管理

管理者には、設定に **管理** グループが表示されます: [ユーザー](/settings/people)（作成、管理者、有効、パスワードのリセット）、[AI](/settings/ai)、[バックアップ](/settings/backup)、[取り込み](/settings/import)、[隔離](/settings/quarantine)、**銀行コード**。管理者はバックアップと整合性に関する通知を受け取ります。有効な管理者が常に 1 人以上残ります。

複数のユーザーがいる場合、共有の **タグ、取引先、文書の種類、ワークフロー** を作成、変更、削除できるのは管理者だけで、全員がそれを使います。ログには各ユーザーが閲覧できる文書とスペースの記録だけが表示されます。

## グループ

人数が多いとき、グループでアクセス権を整理しやすくなります。管理者は [設定 › ユーザー](/settings/people) › **グループ** でグループ（名前、説明）を作成し、人を追加・削除し、グループに組織への**読み取り**または**書き込み**権限を与えます。各メンバーはそのアクセス権を受け取り、本人に別の権限もある場合は高いほうが有効です。グループから外す（またはグループを削除する）とアクセス権はすぐに失われ、一覧、検索、質問、件数、エクスポート、エージェントもすぐに反映されます。

- **個人スペース**をグループに公開できるのは所有者だけです：[設定 › 一般](/settings) › そのスペース › *グループと共有*。
- **前段のサインインサービス：** \`DOCS_AUTH_PROXY=external\`（例：Authentik）では、グループは*サインインサービスからメンバーを取得*できます。そちらで同名のグループに属する人が Docs のメンバーになり、サインインのたびに確認されます。\`authelia\` では Docs が基準となり、グループ名を Authelia のユーザーファイルに書き込みます（Authelia のアクセスルールで使えます）。
`,"./ja/reach.md":"# 外部からのアクセス\n\n![アクセス経路: ポートとアドレス、リバースプロキシ、サインインサービス、Docs、サービス、クラウドサービス](/help/architecture.png)\n\n原則: **公開は最小限に。** 各ポートは `.env` で指定したアドレスにだけ公開されます。Docker はマシンのファイアウォールを素通りする（ufw のルールは効かない）ため、このアドレスが本当の境界です – アプリには決して `0.0.0.0` を使わないでください。\n\n| 構成 | インターネットに公開 | 外出先 |\n|---|---|---|\n| `single.env` | なし | – |\n| `team-lan.env` | なし | VPN |\n| `team-full.env` | 443 受付、25 メール | VPN、受付、メール |\n| `exposed-caddy.env` | 443 アプリ（Authelia） | どこでも |\n| `exposed-npm.env` | 443 アプリ（Authelia） | どこでも |\n\n## 自宅のネットワークで（Caddy）\n\nDocs のサインインは **https** でのみ行えます。サーバーへの通常の http では「https が必要」と応答します。Caddy（プロファイル `caddy`）が自宅のネットワーク用に専用のアドレスを用意します:\n\n1. `.env` に: `DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`、`DOCS_LAN_BIND=` にこのマシンの自宅ネットワーク内のアドレス（`hostname -I`、例: `192.168.178.20`）。\n2. ルーターの DNS（または各端末の hosts ファイル）に: `docs.home.arpa` → そのアドレス。\n3. `https://docs.home.arpa:8443` を開きます。証明書は Caddy 独自の認証局が発行します。そのルート証明書を各端末に一度インストールしてください。取得は `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`。Android: *設定 › セキュリティ › 証明書のインストール › CA 証明書*。iPhone: ファイルを開いてプロファイルをインストールし、*一般 › 情報 › 証明書信頼設定* でオンにします。Windows と macOS: 信頼されたルート証明機関としてインポートします。\n\nこのサイトは専用のポート（8443）を持ち、LAN のアドレスにだけ公開されます。接続元のアドレスには頼りません: rootless Docker、Docker Desktop、Podman、IPv6 の環境では、どの接続も自宅のネットワークから来たように見えることがあります。\n\n完全に信頼できるネットワークに限り: `DOCS_INSECURE_COOKIE=1` で通常の `http://<マシン>:8090` からのサインインを許可します – その場合、パスワードとセッションは途中で読み取られる可能性があります。\n\n## 外出先で VPN を使う\n\nVPN はご自身で設定します。Docs 側で必要なものはありません:\n\n- **Fritzbox / WireGuard 対応ルーター:** Fritzbox の「VPN (WireGuard)」で、QR コードを使ってスマートフォンを接続します。スマートフォンは自宅の Wi-Fi にいないときに自動で VPN をオンにできます。\n- **Tailscale または Headscale:** スマートフォンと Docker マシンに入れます。自宅ネットワーク用のサイトは LAN のアドレスでしか待ち受けません: マシンに自宅のネットワークをサブネットルートとして広告させるか、`DOCS_LAN_BIND` にその Tailscale アドレスを設定します。\n\nDocs にアクセスできない場合（VPN オフ、ネットワークなし）でもアプリは開き、VPN について尋ねます。スキャンは端末で待機します。受付が公開されている場合（`DOCS_INTAKE_URL`）は個人用の受付リンク経由での送信も試み、そこに届くという表示は実際に 1 件届いてから出ます。\n\n## 受付だけを公開\n\n受付ポートは個人コード付きのスキャンとファイルを受け取り、何も表示しません:\n\n1. `.env` に: プロファイル `intake,caddy`、`DOCS_INTAKE_SITE=on`、`DOCS_INTAKE_HOST=in.your-domain.com`、`DOCS_INBOX_TOKEN=`（長いランダムな文字列）、`DOCS_INTAKE_URL=https://in.your-domain.com`、`DOCS_PROXY_BIND=0.0.0.0`。\n2. DNS で: `in.your-domain.com` → あなたのグローバルアドレス。ルーターでポート 80 と 443 を Docker マシンへ転送します。\n3. 証明書は Caddy が自分で取得します。個人用のリンクは [設定 › 取り込み元](/settings/sources) にあります。\n\n受付ポート自体は `127.0.0.1`（`DOCS_INTAKE_BIND`）にとどまり、Caddy だけがアクセスします。サインインサービスの後ろには決して置きません – 個人コードが鍵です。\n\n## アプリ全体をインターネットに公開（Authelia）\n\n前段にサインインサービスを置く場合に限ります: **Authelia**（プロファイル `authelia`）は、Docs のどの部分にも届く前にパスワード **と** 2 つ目の認証要素（認証アプリまたはパスキー）を求めます。自宅では Docs のサインインカードがそのまま使えます – 同じアカウント、同じパスワードです。\n\n1. `examples/exposed-caddy.env` から始めます: `DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`、ホスト `DOCS_APP_HOST`（アプリ）と `DOCS_AUTH_HOST`（Authelia のページ）を 1 つのドメイン `DOCS_AUTH_DOMAIN` の下に置き、さらに `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。\n2. 両方のホストの DNS → あなたのグローバルアドレス。ルーターでポート 80 と 443 をマシンへ転送します。次に `docker compose up -d`。Authelia の鍵は自動で作成されます。\n3. アプリのアドレスを開き、Authelia のページで管理者としてサインインし、2 つ目の認証要素を設定します。Authelia は確認コードを送ります: `DOCS_AUTH_SMTP_*` が設定されていればメールで、そうでなければファイルに書き込みます – 最初のコードはサーバーで `docker compose exec docs cat /authelia/notify/notification.txt` で読みます。\n\nサインインサービスがない場合（`DOCS_FORWARD_AUTH=off`）、公開サイトはすべてのリクエストを拒否します。他社サービス経由のトンネル（例: Cloudflare）は想定していません: 暗号化が途中で解かれてしまいます。\n\n**入口を守る 2 つの仕組み:**\n\n- `DOCS_PROXY_SECRET`（`openssl rand -hex 32` で作成）: Caddy または NPM のサインイン手順だけがこれを Docs に送り、Docs はこれと一緒の場合にだけプロキシからのユーザーを受け入れます。Authelia のスニペットがないプロキシホストは、誰かのアカウントを渡す代わりにログインカードを表示します。この構成では、シークレットがないと Docs は起動しません。\n- Authelia 専用のドメイン: `DOCS_AUTH_DOMAIN=docs.example.com` とし、ポータルを `auth.docs.example.com` に置きます。Cookie ドメイン配下のすべてのサイトが Authelia のサインイン Cookie を受け取るため、ほかのものも動いている場合は `example.com` にしないでください。\n\n**サインインの有効期間:** `DOCS_AUTH_INACTIVITY`（既定はリクエストなしで 1h）、`DOCS_AUTH_EXPIRATION`（最長 12h）、`DOCS_AUTH_REMEMBER_ME`（「ログインしたままにする」で 3d、`-1` で無効）。サインインが切れると、インストールしたアプリは自動で Authelia のページへ移り、その後元のページに戻ります。\n\n**独自の鍵を持つリンク:** カレンダー購読（`/calendar/…`）とリマインダー内のボタン（`/act/…`）は Authelia を通過するため、スマートフォンのカレンダーは外出先からも期日を取得できます。Docs はこれらのリンクに署名し、期限もあります。持っている人は誰でも使えるため、漏れた場合は [設定 › リマインダー](/settings/reminders) でカレンダーリンクを更新してください。カレンダーリンクが切れる数週間前に Docs が知らせます。\n\n## Authelia を使う場合のユーザー\n\nファイルを編集する人はいません: Docs がユーザーを管理し、Authelia のユーザー一覧を自分で書き込みます。\n\n- **最初の管理者:** 初回起動時に `.env` から作成されます。\n- **作成、無効化、管理者にする:** いつもどおり [設定 › ユーザー](/settings/people) で行います。無効にすると、サインインカードからも Authelia 経由でもサインインできなくなり、開いているセッションは終了します。\n- **パスワード:** 両方の入口で 1 つのパスワードです。変更や管理者によるリセット（ワンタイムパスワード）は両方に同時に適用されます。\n- **2 つ目の認証要素:** 各ユーザーが Authelia のページで設定します（リンクは [設定 › 一般](/settings) にあります）。メールがない場合、管理者は 設定 › ユーザー › **サインインのメッセージ** でコードを確認し、本人に直接伝えます。\n- **Docs で管理:** スペース、組織、メンバーシップ、管理者。**Authelia で管理:** 2 つ目の認証要素と外部からのサインイン。\n- **メールアドレス:** Authelia が二要素認証のコードを送るため、全員に必要です。\n- **リセット、無効化、「すべての端末からサインアウト」:** Docs は自分が見た Authelia のセッションも終了させます。制限: Authelia はセッションがいつサインインしたかを Docs に伝えないため、Docs は最初に見た時刻を基準にします。それ以前に Docs に来たことのないセッションや、同じ Cookie ドメインのほかのサイトでの利用は、Authelia が終了させるまで有効です。「ログインしたままにする」は短くしてください。\n- **ほかのサービス:** Authentik（Werkbank と同じ）を `DOCS_AUTH_PROXY=external` と `DOCS_FORWARD_AUTH=authentik` で使えます – その場合ユーザーは Authentik で管理され、Docs は各ユーザーを最初の訪問時に取り込みます。LLDAP のような Web 画面付きのユーザーディレクトリ（専用コンテナー）を Authelia や Authentik の後ろに置くこともできます。\n\n## Nginx Proxy Manager\n\nプロファイル `npm`（テンプレート `exposed-npm.env`）。マシン上のブラウザーで `http://127.0.0.1:81` から管理します（別の場所から: `ssh -L 81:127.0.0.1:81 <マシン>`）。初回サインインの `admin@example.com` / `changeme` は公開されている情報です – メールアドレスとパスワードをすぐに変更してください。その後、プロキシホストを 3 つ作成し、それぞれ「Request a new SSL Certificate」「Force SSL」「HSTS」を有効にし、*Advanced* に `npm/` フォルダーのファイルの内容を入れます:\n\n| ホスト | 転送先 | Advanced |\n|---|---|---|\n| アプリ | `docs`、8080 | `docs-advanced.conf` |\n| Authelia | `authelia`、9091 | `auth-advanced.conf` |\n| 受付 | `intake`、8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` は `DOCS_PROXY_SECRET` も送ります（`authelia-init` が `.env` から NPM 用に書き出します）。Authelia を経由して `docs` へ転送するすべてのプロキシホストで使ってください。これがないホストはユーザーを名乗らせることができません。\n\nNPM はすべてのホストを公開ポート 443 で提供するため、そこに自宅ネットワーク用のホストを作るとインターネットからも届いてしまいます。自宅でも Authelia のアドレスを使うか、自宅ネットワークを専用ポートで提供する Caddy を使ってください。\n\n## スマートフォンから共有\n\n- **Android:** インストールしたアプリが共有メニューに表示され、共有したファイルはスタックに入ります。サインインしている必要があります。していない場合、Docs はサインインしてからもう一度共有するよう求めます。\n- **iPhone:** Apple は Web アプリを共有メニューに入れることを認めていません。ショートカットで対応できます: *ショートカット* アプリでショートカットを作成し、「共有シートに表示」（ファイル、画像、PDF）をオンにして、アクション *URL の内容を取得* を追加します: URL = 受付リンク + `/capture`、方法 *POST*、要求本文 *フォーム*、フィールド `pdf`（種類 *ファイル*）= *ショートカットの入力*。これで「Docs」が共有メニューに表示されます – VPN なしでも使えます。\n","./ja/reminders.md":`# リマインダー

[設定 › リマインダー](/settings/reminders) では、リマインダーの通知先を選びます: メール、スマートフォンへのプッシュ通知、Telegram、WhatsApp、ntfy、Webhook。さらに、未処理のすべての期日と契約の期限を含む、スマートフォン用の **カレンダー購読** もあります。

- Telegram、WhatsApp、ntfy、Webhook は他者のサーバーを経由します。そのため、これらのメッセージは既定で **簡潔** です（タイトル、金額、名前なし）。
- 複数のユーザーがいるスペースでは、編集権限を持つ全員が、それぞれ自分のチャネルでリマインダーを受け取ります。
- 定期バックアップが失敗した場合も、この方法で管理者に通知されます。
- カレンダーのアドレスはこれらの日付への鍵です。他人に教えないでください。有効期間は1年です（ページに期限が表示されます）。**新しいカレンダーアドレス** でいつでも新しいアドレスを作れ、古いアドレスはすぐに使えなくなります。
`,"./ja/scan.md":`# スマートフォンと PC でのスキャン

[スキャン](/scan) で紙を撮影すると、Docs が四隅を検出し、補正して切り抜きます。枠は拡大鏡で調整でき、フィルター（カラー、グレー、白黒）を選べます。複数のページは 1 つの PDF になります。

- **写真を撮る** でスマートフォンのカメラが開きます（埋め込み表示ではギャラリーが開くことがあります）。
- **ライブカメラ** はカメラの映像をページ内に直接表示し、複数ページの撮影中も開いたままです。
- **PC では:** 写真を枠内にドラッグするか、Web カメラを使います。
- 接続がない場合、スキャンは端末上で待機し、後でアップロードされます。Docs が受け付けなかったスキャン（大きすぎる、リンクが無効になった など）は、理由とともにこのページの **送信待ちのスキャン** に残ります: 再試行、PDF として保存、削除ができます。
- 元の写真は PDF と一緒に保存されます。そのメタデータ（EXIF）は、選択した場合のみ保存されます。

## 中央スキャナー：共有受信箱

管理者は [設定 › 取り込み元](/settings/sources) で取り込み元フォルダーを**共有受信箱**としてマークします（例：オフィスのスキャナーが書き込むフォルダー）。Docs は各手紙の宛名欄から**宛先**を読み取り、既知の人や組織、そして以前に学んだ書き方と照合します。

- **確実**（一つの名前だけがはっきり一致）：文書はその人または組織のスペースに直接入り、他の誰にも見えません。
- **不確か：** **[共有受信箱](/shared-inbox)** で待ちます。*… へ* をクリックすると割り当てられ（元に戻せます）、Docs はその宛先の書き方（例：「Familie S.」）を学び、次回からはそのような手紙を自動でそこへ送ります。
- **宛先違い：** 文書の *宛先違い* で共有受信箱に戻します。以後、そのような手紙は常にそこで待ちます。
- 共有受信箱を見られる人は設定できます：**管理者のみ**（既定）または**すべてのメンバー**。それ以外の人がその文書を見ることはありません。

## 個人の投入フォルダー

**個人の投入フォルダー**を有効にすると（管理者、[設定 › 取り込み元](/settings/sources)）、Docs は有効な各ユーザーに \`/consume/personal/<login>/\` を作成します。そこに置かれたもの（例：スキャナーのプロファイル「Anna へスキャン」から）はその人の個人スペースに入り、サブフォルダーはタグになります（\`Steuer/2026/beleg.pdf\` には *Steuer* と *2026* が付きます）。自分のフォルダーは [設定 › 一般](/settings) に表示されます。フォルダー内のリンクは拒否され、パスは選べず、無効化された人のフォルダーは無視されます。
`,"./ja/security.md":`# セキュリティ

## 外部からのファイル

- **受け取り時のチェック:** 内容がファイル名と一致している必要があります。JavaScript、開いたときのアクション、埋め込みファイル、データを送信するフォームを含む PDF、マクロを含む Office ファイル、プログラムを含むアーカイブは、スタックではなく隔離に入ります。
- **サンドボックス（任意）:** 外部からのすべてのファイルを、インターネット、データベース、ストレージのない専用コンテナーで検査し、読み取ります。応答がない場合、ファイルは隔離されます。
- **隔離:** 危険に見えるファイルや検査できなかったファイルは、分類されずに脇へ置かれます。管理者は [設定 › 隔離](/settings/quarantine) で理由と送信元とともに確認し、**解放**（スタック上の文書になります）または **破棄** します。AI エージェントは解放を提案することしかできず、[タスク](/tasks) で人が確認します。
- **ウイルススキャン（任意）:** ClamAV がサンドボックスの隣で、インターネットなしで動きます。シグネチャは別の補助コンテナーが取得します。
- **メール:** 許可された送信者は送信者アドレス（From）だけで判定され、SPF や DKIM は確認しません – [メール](/help/mail) を参照してください。

## サインインとセッション

- パスワードは scrypt ハッシュとして保存されます。サインインは https でのみ行え、セッション Cookie は HttpOnly かつ SameSite=Strict です。
- 前段のサインインサービス（Authelia、Authentik）からのユーザー情報は、このスタックの Caddy または Nginx Proxy Manager（または \`DOCS_TRUSTED_PROXIES\` のアドレス）を経由したリクエストでのみ受け入れます。それ以外から来た同じヘッダーは無視されます。
- Docs は共有シークレット \`DOCS_PROXY_SECRET\` と一緒の場合にだけそのユーザーを受け入れます。これを送るのは Caddy または NPM のサインイン手順だけで、これがないプロキシホストにはログインカードが表示されます。パスワードのリセット、無効化、「すべての端末からサインアウト」の後は、それ以前に見たサインインサービスのセッションも拒否します。
- 誤ったパスワードはログイン名**と**アドレスごとに数えるため、他人がアカウントをロックすることはできません。パスワード確認は同時に最大 2 件までです。
- セッションはサーバー側で管理されます: サインアウト（またはすべての端末でサインアウト）すると即座に終了し、パスワードを変更すると他のすべてのセッションが、ユーザーを無効にするとその人のセッションが終了します。
- 間違ったパスワードには待ち時間が付きます: 何回か間違えると、次の試行ごとに待ち時間が長くなり、最大 15 分になります。
- Docs への共有（\`/share\`）と API ドキュメント（\`/docs\`）にはサインインが必要です。
- 複数のユーザーがいる場合、共有のタグ、取引先、文書の種類、ワークフローを変更できるのは管理者だけです。ログには各ユーザーが閲覧できる内容だけが表示されます。
- インターネットからは、Docs に届く前に Authelia がパスワードと 2 つ目の認証要素を求めます（[外部からのアクセス](/help/reach)）。

## 公開範囲

- 各ポートは自分のアドレスにだけ公開されます。Docker はマシンのファイアウォールを素通りするため、このアドレスが本当の境界です。
- **自宅のネットワーク:** LAN のアドレス上の Caddy 専用ポート。**外出先:** VPN、または Authelia の後ろのアプリ。**受付のみ:** 個人コードでスキャンするだけで、何も見えません。

## コンテナー内

- Docs、サンドボックス、受付ポート、メール受信: 読み取り専用のファイルシステム、追加の権限なし、ユーザー 10001、サイズ制限付きの \`/tmp\`、メモリとプロセス数の上限。
- Caddy、Authelia、言語モデル、AI 読み取りも読み取り専用・権限なしで動きます。AI 読み取りとウイルススキャンはインターネットに接続しません。
- Nginx Proxy Manager は root が必要です。初回サインインの情報は公開されているので、すぐに変更してください。

原本は決して変更されません。すべての変更はログに記録されます（チェックサムチェーン付き）。
`,"./ja/stack.md":`# スタックと保管

スタックは入口です: まだ保管されていない新しい文書がすべてここにあります。Docs はテキストを読み取り（テキストレイヤー、なければ文字認識）、タイトル、日付、金額、期日、取引先、種類、タグを提案します。各候補には、**本文で検出** されたものか **要確認** かが表示されます。

## 判断する

- カードまたはページにフォーカスがあるとき（入力欄で入力中でないとき）: **→** または **↵** で候補を採用して保管、**←** で文書を後ろに回し（後で）、**Delete** でゴミ箱に移動します。
- **Z**（または Ctrl/⌘+Z）で直前の判断を元に戻します。文書は再び先頭に戻ります。
- 数字 **1–9** で個々のタグ候補を採用します。
- 保管時には確実に見つかった値だけが採用されます。「要確認」の候補は、採用するまで未決のままです。
- スマートフォンではカードを指でスワイプします: 右 = 保管、左 = 後で。ゴミ箱はカード上のボタンです。マウスではスワイプしません。

## 値を変更する

値（金額、期日、種類、取引先 …）をタップすると候補を採用します。もう一度タップするか鉛筆 ✎ を押すと編集できます。↵ を押すかフィールドを離れると保存、Esc で取り消します。変更した値には「✎ あなたが設定」と表示されます。

## 拡大表示

プレビューをクリックすると、アプリ内で文書を大きく表示します。すべてのページを表示でき、拡大・縮小もできます。そこから新しいタブで開いたり、ダウンロードしたりもできます。

## スマートフォンと狭いウィンドウ

文書がカード全体に表示され、詳細は半透明でその上に重なります。パネル上部のハンドルで、詳細をタイトルとボタンだけに折りたためるので、文書をより広く見られます。

不明な語が黙って作成されることはありません。新しいタグは、あなたが採用したときにだけ追加されます。
`,"./ja/start.md":`# はじめに

Docs はあなたの紙の書類とファイルを保管します。新しいものはすべてまず **スタック** に届き、そこで候補を確認して保管します。探すときは **検索、タグ、ビュー** を使います – フォルダーはありません。

- **取り込む:** アップロードボタン、ウィンドウへのファイルのドラッグ、スマートフォンでのスキャン、自分のアドレスへのメール、メールボックス、ネットワークフォルダー、または Paperless-ngx や Papra からのインポート。
- **保管する:** [スタック](/) で候補を採用する（↵ キー）か、修正します。
- **探す:** 上部で検索します – 質問形式でも可能です（「自動車保険はいつ終わる？」）– または [文書](/documents) でビューを開きます。
- **対応する:** [タスク](/tasks) に期日が来たものが表示されます（例: 期日のある未払いの請求書）。
`,"./ja/workflows.md":`# ワークフローとタスク

ワークフローは道具箱です: 何かが起きた **とき**、**かつ** 条件を満たすと、アクションを **実行** します。設定は [設定 › ワークフロー](/settings/workflows) で行います。複数のユーザーがいる場合、共有のワークフローは管理者が変更します。

- **トリガー:** 文書が届く、保管される、タグが付く、日付が近づく、定期的（毎日、毎週、毎月）、ボタン。
- **アクション:** タグの追加・削除、フィールドの設定（例: today、today+14、候補）、リマインド、ログへの記録。
- **ボタン**（例: 「支払済み」）は、条件に合うすべての文書に表示されます – リマインダー内のリンクとしても表示されます。
- 標準のテンプレート: *請求書を検出、期日前にリマインド、支払済み*。無効になっているもの: *未処理の文書*、*紙の廃棄*。
`,"./zh/accounts.md":`# 合同和账户

在 [合同和账户](/accounts) 下，Docs 收集属于某个合同的一切：**账户、贷款、养老金、保险、储蓄**。

- **文档：** 凡是提到合同编号或 IBAN 的内容都会自动归属于它；其他文档可以手动关联。
- **历史：** 来自文档的数值——每份对账单的余额、每份年度通知中的预期养老金、每份年度贷款对账单中的剩余债务、退保价值。不做任何计算；从文本中读到的数值是**提议**（图表中的空心点），来自对账单文件的余额会立即确认。
- **期限：** 解约截止日和合同结束日会进入手机日历并成为提醒。

## 账户

账户是类型为“账户”的合同。它的值是对账单中**最后已知的余额**。交易记录来自**对账单文件**（网上银行导出的 CAMT.053/052、MT940、CSV）。Docs 从不连接银行。

- 导入后，Docs 会提议哪笔交易对应哪张未付发票（金额和币种、发票号、付款参考号、IBAN、名称、日期）。**只是提议：**你确认后，发票才算已付。
- “无凭证”列出缺少收据的交易；可关联一张，或标记为“不需要凭证”。
- **转账：**勾选未付发票，核对后生成 **pain.001** 文件，上传到网上银行。SEPA 文件**仅支持欧元**。
- 每张未付发票旁都有供银行应用扫描的**二维码**：欧元付款用 **GiroCode**；向瑞士或列支敦士登 IBAN 支付 CHF 或 EUR 用**瑞士 QR 账单**（收款人地址和 QR 或 RF 参考号只需在发票上填写一次）。**读取二维码**可把扫描发票上印刷的 QR 账单或 GiroCode 读入付款框。
- **IBAN 检查**覆盖所有 IBAN 国家，离线进行：长度、结构和校验位；对 13 个国家（如法国、意大利、西班牙、比利时、波兰）还检查账号的校验位。银行名称和 BIC 来自内置银行目录（德国、奥地利、瑞士、法国、意大利、西班牙、荷兰、比利时、英国等）。对德国 IBAN，管理员可在[设置 › 银行代码](/settings/bank-codes)上传德国联邦银行的银行代码文件（来自 bundesbank.de 的 TXT）；它优先并补充所在地。Docs 还会检查你的历史记录，当熟悉的往来方突然换了新 IBAN 时发出警告。真正的收款人核验由你的银行完成。

## 币种

每个账户和合同都有**币种**（EUR、CHF、GBP……）。金额按你所用语言的格式连同币种显示。交易保留对账单中的币种。

## 任意银行的 CSV

每家银行的 CSV 都不一样。Docs 能识别德国、奥地利、瑞士、法国、荷兰、意大利和西班牙的常见格式。遇到未知格式时，它会显示前几行，并询问一次：哪一列是日期、金额（或借方和贷方）、名称、IBAN、用途和参考号，日期和金额的写法，分隔符和表头行。Docs **按账户记住这些列**；银行更改导出格式时，选择“忘记 CSV 列”。

## 国家和纳税年度

在[设置](/settings) › 国家中设定你报税的国家（未设置时，Docs 根据你的语言推断）。“去年税务”和“今年税务”视图遵循该国的**纳税年度**：英国从 4 月 6 日起，澳大利亚从 7 月 1 日起，新西兰、印度和香港从 4 月 1 日起，南非从 3 月 1 日起，其他地方均为日历年。
`,"./zh/ai.md":`# AI 和代理（订阅）

在 [设置 › AI](/settings/ai) 中，你可以为每项任务选择一个服务：**建议、提问、文字识别、语义搜索**。

- 本地（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务。
- **代理（订阅）：** 用你的订阅使用 Claude Code、Codex 或 OpenCode，而不是 API 密钥。可直接在设置中安装和登录（终端中有可点击的链接）。代理不能使用 shell，也不能访问文件；使用 Docs 的工具时，它以提问者的身份工作，只能看到此人可见的内容，并且只能以提议的方式做出更改。订阅是个人的。
- **独立容器：** 使用 Compose 时，代理在容器 \`agent\` 中运行（在 \`COMPOSE_PROFILES\` 中加入配置文件 \`agent\`），接触不到 Docs 的数据、数据库和 \`.env\`。Docs 在那里只启动固定的命令（运行、安装、登录、退出登录、状态）；开启 Docs 的工具后，代理只能用短期令牌访问它们。不使用 Compose 时（试用、Windows），代理在 Docs 进程内与其数据一起运行，设置页面会注明这一点。
- 网络之外的服务只有在你确认文档内容会发送到那里之后才会运行。
## 本机上的 AI 工具（桌面应用）

桌面应用自己的 Docs 不附带 AI 模型：可选择外部服务商、你自己的服务（你自己运行的 Ollama 或 LM Studio，作为*自有服务*）以及你订阅中的代理——那里不提供 Compose 服务。

当[桌面应用](/help/desktop)处于 *仅此计算机* 模式时，本地 AI 工具可通过 MCP 使用密钥访问 \`http://127.0.0.1:<端口>/mcp\` 上的 Docs。应用在 *本机 › 连接 AI 工具* 中显示地址、密钥，以及适用于 Claude Code（\`claude mcp add …\`）、Claude Desktop 和其他 MCP 客户端的现成设置；**更新令牌**会使旧密钥失效。该密钥可打开此 Docs 的所有文档——请像密码一样保管。

你订阅中的代理（Claude Code、Codex、OpenCode）在此模式下运行于 Docs 内部，需要计算机上安装 **Node.js**；应用不附带它。如果缺少，[设置 › AI](/settings/ai) 会提示——请从 [nodejs.org](https://nodejs.org/) 安装。
`,"./zh/backup.md":`# 备份

备份是一个**可直接阅读的文件夹**，无需 Docs 即可打开：

\`\`\`
2026-12-11_023000_full/
├─ index.html          搜索、标签、年份——用浏览器打开
├─ index.csv           每个文档一行
├─ docs.json           全部元数据（用于恢复和导入到其他地方）
├─ files/<space>/<year>/<date>_<title>.pdf   原件，逐位保持原样
├─ database/           数据库副本（仅限 SQLite）
├─ checksums.sha256    校验和：sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
\`\`\`

所有设置都在 [设置 › 备份](/settings/backup) 中（管理员）。

## 计划备份

- **周期：** 每天、每周或每月，在指定时间运行。Docs 关闭期间错过的时间点会在下次启动时补上。
- **完整或差异：** 完整备份时，每次备份都包含所有文件。差异备份每周或每月做一次完整备份，其间只备份新增的内容（\`..._diff\`，指向旁边的完整备份）。
- **滚动保留：** 保留最新的 N 个完整备份及其差异备份；更早的会被删除。手动创建的备份永远不会被删除。

## 保存到

- **备份文件夹：** 在 Compose 中是独立的卷（\`DOCS_BACKUP_PATH\`），最好放在另一块磁盘或 NAS 共享上。
- **WebDAV：** Nextcloud、ownCloud、大多数 NAS——填写文件夹地址、用户名和密码。
- **rclone：** OneDrive、SharePoint（Microsoft 365）、S3、SFTP 等等。用 \`docker compose exec docs rclone config\` 设置，然后输入 \`remote:folder\`。对于其他服务商的云，请使用 **crypt** 远程：文件在离开家之前就已加密。
- “检查目标”会测试目标能否访问和写入。

## 数据完整性

每次备份前，Docs 都会重新读取每个原件，并与存储时保存的校验和比对；审计日志的链和最新的备份也会被检查。也可以选择让这项检查按自己的周期运行。

- 如果检查发现问题，备份仍会运行（所有完好的内容都会保存，损坏的文件列在 \`docs.json\` 中），但在一切恢复正常之前，**不会删除较旧的备份**。
- 发现的问题和失败的备份会通过管理员的[提醒渠道](/settings/reminders)通知他们。

## 恢复

- **在应用中：** 备份集旁的“恢复”会找回此处缺失的所有文档——ID、标签、文本和回收站状态都保持不变。不会覆盖或删除任何内容。
- **完全回到某个状态**（替换全部内容）：停止 Docs，清空数据卷，然后运行 \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`。使用 SQLite 时会用数据库副本；使用 PostgreSQL 时会根据 \`docs.json\` 重建全部内容。对于差异备份集，请指定该差异备份集；它的完整备份集必须位于旁边。
- **迁移到别处：** \`docs.json\` 和 \`SPEC.md\` 描述了其他程序（或 AI）接管这些文档所需的一切。
`,"./zh/desktop.md":`# 桌面应用

适用于 **Windows、Linux 和 macOS** 的桌面应用在自己的窗口中显示 Docs，并补充浏览器做不到的功能：**监视文件夹**、**发送到 › Docs**、**扫描仪**以及**通知区域**图标。它在首次启动时选择两种模式之一：

- **连接到 Docs 服务器：** Docs 运行在服务器、NAS 或你的公司中；本应用是客户端。如果 Docs 已在某处部署或有多人使用，请选择此项。
- **仅此计算机：** 应用在后台启动自己的 Docs——无需服务器、无需 Docker、无需登录。文档保存在你的用户文件夹中。适合试用 Docs，或只有你在这台电脑上使用。参见[迁移到服务器](/help/desktop#迁移到服务器)。

## 配置

计算机的每个用户账户都有自己的设置。如果多人共用一个账户，请为每人添加一个**配置**：各有自己的 Docs 地址、自己的连接（登录）和自己的监视文件夹。可在窗口和通知区域切换配置；某个配置文件夹中的文件只会进入该人的 Docs。

## 连接

对于服务器配置，应用会打开 Docs；照常登录即可。随后 Docs 会询问**连接桌面应用？**并显示一个代码——应用会显示相同的代码。点击**连接**后，应用获得自己的密钥：它**只能把文件放入你的个人空间**，别无其他（不能读取，也不能搜索）。在 [设置](/settings) › *桌面应用* 中可以看到已连接的应用，并用**断开**移除；*在所有地方退出登录*和重置密码也会结束连接。密钥保存在系统钥匙串中。

如果前面有登录服务（Authelia），只有应用的上传路径可以绕过它；Docs 自己检查密钥。使用 Authentik 时，请把 \`^/api/v1/device/(claim|me|upload|disconnect)$\` 添加为免认证路径。

## 监视文件夹

每个配置会建议 \`文档/Docs/<名称>\`；你也可以选择其他文件夹。其中的新文件会进入 Docs，**子文件夹会成为标签**。之后文件移入子文件夹 **已发送**（使用创建时的语言）；被拒绝的文件移入 **Docs-abgelehnt**。仍在写入的文件要等它不再变化后才会被处理。**离线**时文件只是等待，稍后上传。可在通知区域暂停监视文件夹。

## 发送到和打开方式

- **Windows：** 右键单击文件 › **发送到 › Docs**，或 *打开方式 › Docs*。
- **Linux：** 在文件管理器中使用 *打开方式 › Docs*。
- **命令行：** \`docs-desktop --send 文件1.pdf 文件2.jpg\`。

文件会发送到标记为 *用于“发送到”和扫描仪* 的配置；原文件保持原位。

## 扫描仪

- **Windows：** WIA——几乎所有厂商的扫描仪。选择扫描仪，扫描一页或多页（也可使用进纸器）；它们会合成**一个 PDF**。不提供 TWAIN：WIA 覆盖相同的设备。
- **Linux、macOS：** 使用程序 \`scanimage\`（软件包 *sane-utils*，macOS 上为 Homebrew 的 *sane-backends*），每次点击扫描一页。没有它则扫描不可用。

已有的 PDF 绝不会被修改；扫描结果会生成新的 PDF，且不会重新压缩图片。

## 仅此计算机

Docs 运行在 \`http://127.0.0.1:<端口>\`，只响应本机。没有应用保存在你钥匙串中的密钥，本机的其他账户和程序无法获取任何内容。

- **本地端口：** 默认 8765（或下一个空闲端口）。可在应用的 *本机* 中更改；如果启动时端口被占用，应用会提示并提供一个空闲端口。
- **文字识别：** Windows 上应用自带德语和英语；其他语言在 [设置](/settings) › 管理 › *文字识别语言* 中安装。Linux 和 macOS 上请安装 Tesseract（\`tesseract-ocr\`、\`tesseract-ocr-deu\`；macOS：\`brew install tesseract tesseract-lang\`）。
- **AI：** 应用不附带任何 AI 模型。建议、提问、难以识别的扫描件的 AI 文字识别以及语义搜索，使用你在 [设置 › AI](/settings/ai) 中选择的服务商——Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务（例如你自己运行的 Ollama 或 LM Studio）——或你订阅中的代理。只有在你确认后，文档内容才会发送到外部服务。没有 AI 时，一切都通过规则和学习运行。
- 本机上的 **AI 工具**（Claude Code、Claude Desktop、其他 MCP 客户端）：参见 [AI](/help/ai)。
- 日志：*本机 › 打开日志*。如果 Docs 意外停止，应用会重新启动它。

## 迁移到服务器

两种模式之间不会同步。迁移步骤：

1. 在应用的 Docs 中：[设置 › 备份](/settings/backup)——创建备份集。
2. 在服务器上部署 Docs 并在那里恢复备份集（[备份](/help/backup)）。
3. 在应用中：添加“连接到 Docs 服务器”配置，然后移除 *本机* 配置（其数据会保留在你的用户文件夹中，直到你删除）。

## 安装

Windows（\`.exe\`）、Linux（\`.deb\`、\`.rpm\`、AppImage）和 macOS（\`.dmg\`，Apple 芯片和 Intel）的安装程序在发布页面提供。它们尚未签名：Windows SmartScreen 会询问一次（*更多信息 › 仍要运行*）；在 macOS 上首次请右键单击应用 › **打开**（或 *系统设置 › 隐私与安全性 › 仍要打开*）。
`,"./zh/documents.md":`# 搜索、筛选、提问

[文档](/documents) 首先以磁贴形式显示你的**视图**：默认有 *待办、未付款、最近归档、今年报税、合同和保险、银行对账单、纸质原件、回收站*——外加你自己的视图。

- 顶部的**搜索**：按字词、含义或两者兼用。如果输入像一个问题，AI 会在结果上方作答，并附上来源 [1]、[2]。
- 左侧的**筛选**（手机上：“筛选”按钮）：状态、标签分组、往来方、类型、档案盒。多个筛选条件可以组合。
- **保存为视图**会把搜索和筛选变成一个新磁贴。磁贴可以排序和隐藏（“编辑视图”）。
- **导出 ZIP** 会将当前搜索、筛选或视图的全部结果的原件连同清单（CSV）打包为 ZIP 下载。超过 5000 份文档（\`DOCS_EXPORT_MAX\`）时，文件只包含前面的部分，Docs 会提示。
- 长列表分批加载：在末尾点 **加载更多**。
`,"./zh/filing.md":`# 标签、往来方、类型

秩序只来自标记。一个文档可以在它的**每个**标签下找到。

- **标签**可以分组（例如 *领域*：房屋、汽车、保险），还有**状态**（待办、已完成、重要、未付款、已付款、报税）。
- **往来方**（HDI、Sparkasse …）和**文档类型**（发票、合同 …）。
- 每个标记都有一条**匹配规则**：学习（自动）、字词、精确短语或正则表达式。建议就来自这些规则。
- 编辑、合并、删除：[设置 › 归档](/settings/filing)。有多人时，只有管理员可以修改共享的标记；所有人都可以使用。
`,"./zh/import.md":`# 从 Paperless-ngx 和 Papra 导入

在 [设置 › 导入](/settings/import)（管理员）中，你可以从 Paperless-ngx、Papra 或 Docs 备份迁入文档——连同标签、往来方、类型、文本、ASN、备注和自定义字段。文件逐位保持原样，已有的文本会直接沿用（不再进行第二次文字识别）。已有的内容会被跳过，因此再次运行只会添加新内容。导入的文档视为已归档；工作流不会因它们触发。

先点**检查**（统计现有内容），再点**开始导入**。导入在后台运行，可以随时停止。

## Paperless-ngx：导出（推荐）

1. 在 Paperless 中导出：\`docker compose exec webserver document_exporter ../export\`（不加 \`--passphrase\`；\`--zip\` 也可以）。
2. 在 Docs 的 \`.env\` 中：\`PAPERLESS_IMPORT_DIR=/path/to/paperless/export\`——Docs 以只读方式将该文件夹视为 \`/import/paperless\`。
3. 导入 › Paperless-ngx：导出，选择文件夹，检查，开始。

会沿用：标题、内容、日期、往来方、类型、标签及其匹配规则和颜色、ASN、备注和自定义字段。带有 Paperless 收件箱标签的文档会进入待归档。回收站中的文档只有在勾选时才会导入。

## Paperless-ngx：API

填写地址和 API 令牌（Paperless：个人资料 › API auth token）。令牌仅用于本次运行，不会保存。适合 Paperless 运行在另一台机器上的情况。

## Papra：数据文件夹

Papra 没有自己的导出功能；Docs 直接读取它的数据文件夹：

1. 在 Docs 的 \`.env\` 中：\`PAPRA_IMPORT_DIR=/path/to/papra/app-data\`（包含 \`db/\` 和 \`documents/\` 的文件夹）。
2. 导入 › Papra：数据文件夹，检查，开始。

Papra 加密保存的文件只能通过 API 导入。

## Papra：API

填写地址和具有 \`organizations:read\`、\`documents:read\` 和 \`tags:read\` 权限的 API 密钥（Papra：设置 › API keys）。该账户的所有组织都会被导入。

## Docs 备份

\`/import\` 下或备份文件夹中的备份集——用于从一个安装迁移到另一个安装，或合并两个安装。
`,"./zh/install.md":`# 手机上的应用

Docs 是一个网页应用（PWA）：在浏览器中打开，然后选择**添加到主屏幕**。安装需要 **https**——在家时使用 Caddy 的地址，并在手机上安装它的根证书，参见 [从外部访问](/help/reach)。

- **在家：** 在家庭网络中打开地址并安装；外出时的扫描件会在手机上等待。
- **外出时** 通过 VPN，或在应用开放到互联网时通过 Authelia：随处使用完整应用。
- **投递应用：** 将你的投递链接作为独立应用——只能扫描和发送。
- 在手机上：底部有 待归档、文档、扫描、任务 和**更多**（合同和账户、设置、帮助、**上传文件**，以及有等待中的扫描件时的等待列表）。
- **等待中的扫描：** 尚未送达 Docs 的扫描件会连同原因列在 [扫描](/scan) 中；其数量显示在底栏的“扫描”上。可对每一个重试、保存为 PDF 或删除。

## 在服务器上

Docs 容器以用户 10001 运行。它要写入的本机文件夹——扫描仪文件夹（\`./consume\`）和备份文件夹（\`./backups\`）——必须属于这个用户，否则备份和“接收后移动”会失败。在 Docs 文件夹中执行一次：

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

NAS 共享请用 \`uid=10001\` 挂载。导入文件夹只需可读。
## 桌面应用

适用于 Windows、Linux 和 macOS 的[桌面应用](/help/desktop)提供监视文件夹、*发送到 › Docs*、扫描仪和通知区域图标。首次启动时选择：

- **连接到 Docs 服务器**——Docs 运行在服务器或 NAS 上（本页）；应用是客户端。适合多人使用和随处访问。
- **仅此计算机**——应用启动自己的 Docs，无需服务器、Docker 或登录。适合试用或一人一台电脑。文字识别使用 Tesseract；AI 只能通过你选择的服务商或订阅代理——电脑上没有 AI 模型。以后可以用备份集[迁移到服务器](/help/desktop#迁移到服务器)。
`,"./zh/languages.md":"# 语言\n\nDocs 支持英语、德语、法语、西班牙语、意大利语、中文和日语。可在 [设置 › 常规](/settings) 中更改语言；未选择时，Docs 跟随浏览器语言。\n\n## 添加语言\n\n每种语言是一个包含所有文本的文件和一个存放帮助的文件夹：\n\n- `frontend/src/locales/<code>.json`——复制 `en.json`，翻译值，保留键。缺少的文本以英语显示。\n- `frontend/src/help/<code>/<topic>.md`——每个帮助主题一个文件，第一行 `# Title` 是标题。缺少的主题以英语显示。\n- `npm run check-i18n` 检查键、占位符和复数形式；`--strict` 还会在缺少文本时报错。\n\n新语言会自动出现在菜单中，只有在有人选择它时才会加载。\n\n## 占位符和复数\n\n- `{0}`、`{1}` 由程序填入，必须保留。\n- 复数遵循该语言的规则：`{0, plural, one {# page} other {# pages}}`。复数形式更多的语言会添加 `few`、`many` …；没有复数的语言（中文、日语）只需要 `other`。`#` 是数字。\n- 日期、金额和大小由浏览器按语言格式化——无需翻译。\n","./zh/mail.md":`# 邮件发送到 Docs、投递链接

**邮件投递地址：** 将文档发送到 \`tag1+tag2+name@docs.example.com\`。各部分会变成标签（能识别输入错误），最后一部分可以是一个人，某一部分也可以是一个空间（例如家庭）。未知的词只作为建议。

- 只接受为你登记过的发件人。
- **发件人检查很简单：** Docs 只比较邮件中写的发件地址（From），不检查 SPF 或 DKIM。这个地址很容易伪造——知道你的 Docs 地址和你的某个允许发件人的人，就能把文档放到你的待归档中。它们以未经检查的文档形式到达，绝不会改动已有文档；但在根据意外来信采取行动（例如付款）之前请先核实，并且不要把地址告诉别人。通过 IMAP 的全收邮箱会额外带上你的邮件服务商的垃圾邮件和伪造过滤。
- 地址中的**未知人员**（即使考虑了输入错误）：如果发件人只属于一个人，邮件就交给此人；在单人使用的 Docs 中交给这个人；否则拒收并记录——绝不会落到别人手里。
- 两种方式：通过 IMAP 的全收邮箱——无需开放端口——或 Docs 自带的邮件接收服务（Compose 配置 *mx*，端口 25）。

**投递链接：** 你的个人链接会打开**投递应用**——只能扫描（带校正）和上传，别无其他。非常适合外出时只开放了投递端口的情况；它不需要登录，链接中的个人代码就是钥匙——所以不要把链接给别人。在手机上选择“添加到主屏幕”。只要在有网络时打开过一次，该链接在没有网络时也能打开；扫描件会在手机上等待。在 [设置 › 来源](/settings/sources) 中点 **新链接** 可生成新链接——旧链接立即失效。

## 邮箱和文件夹

- **邮箱**（IMAP）：每个人在 [设置 › 来源](/settings/sources) 中添加自己的邮箱。加密方式 SSL/TLS（端口 993）或 STARTTLS（143）；*无* 仅限家庭网络，因为此时密码以明文传输。Docs 只打开你指定的文件夹，并可按需给已取回的邮件打上标签。
- **文件夹**（管理员）：挂载到容器中的扫描仪共享（例如 \`/consume\`）或通过 WebDAV 的云文件夹。新文件进入待归档；之后 Docs 按设置保留、移动或删除它们。
- 如果邮箱或文件夹的地址或用户发生变化，需要重新输入密码——密码绝不会在未经确认的情况下发往其他服务器。

## 家庭网络中的地址

邮箱、云文件夹、Webhook、ntfy 和导入可以访问互联网上的地址。家庭网络中的地址（NAS、自建邮件服务器）默认禁止，直到管理员在 [设置 › 来源](/settings/sources) › **家庭网络中的地址** 中登记：主机名、地址或整个网段，用逗号分隔（例如 \`nas.home.arpa, 192.168.178.0/24\`）。\`.env\` 中的 \`DOCS_ALLOW_INTERNAL_HOSTS\` 会补充此列表。

## 自己的地址和允许的发件人

在 [设置 › 来源](/settings/sources) 中，每个人维护两个列表（管理员可以编辑所有人的）：

- **自己的邮件地址**——你用来写信的地址（例如 \`anna@gmx.de\`、\`anna.schmidt@gmail.com\`）。每个地址只属于一个人；如果地址已属于他人，Docs 会拒绝。它们告诉 Docs 是谁转发了邮件。
- **允许的发件人**——可以为你发来邮件的其他人，例如 \`rechnung@stadtwerke.de\`，或整个域名 \`@stadtwerke.de\`。多个人可以填写同一个发件人。

## 共享收件箱地址

发往 \`eingang@docs.example.com\`（或 \`inbox@…\`；名称由管理员设定）的邮件进入[共享收件箱](/help/scan)：与中央扫描仪一样，由附件中的信件决定收件人——确定的直接交给收件人，不确定的等待。只接受已登记的发件人。

## 用 @名称 和 #标签 转发

从**你自己的地址**转发邮件时，在邮件的**主题**或**前几行**（转发内容之上）写上 \`@名称\` 和 \`#标签\`：

- 主题 \`Fwd: Stromrechnung @kristian #steuer\`——进入 Kristian 的空间并带上标签 *Steuer*。
- \`@haushalt\`——进入“家庭”团体；\`#auto #versicherung\`——两个标签。

\`@名称\` 可以是登录名、姓名或团体（小的拼写错误会被容忍），并且只对你有**写入**权限的空间有效（你自己的空间、你可写入的团体，或别人向你或你的群组开放的个人空间）。不明确、未知或不被允许：邮件在共享收件箱中等待（没有共享收件箱则被拒绝）——绝不会落到错误的人手里。其他发件人的标记会被忽略。Docs 会从标题和备注中去掉这些标记。它们适用于每个地址，也适用于通过 IMAP 收取的普通邮箱（在那里被拒绝的 \`@名称\` 会让邮件留在该邮箱的空间）。

- **GMX / WEB.DE：** *Weiterleiten*，在主题末尾加上 \`@名称 #标签\`，发送到你的 Docs 地址。
- **Gmail：** *转发*，在“---------- Forwarded message ---------”上方的第一行写 \`@名称 #标签\`。
- **Outlook / Apple Mail / Thunderbird：** 同样——写在主题或第一行。
`,"./zh/paper.md":`# 纸质原件（ASN、档案盒）

你保留的纸质件会获得一个**档案序号（ASN）**，并严格按编号顺序存放——按主题的整理在 Docs 中完成。

- 扫描前在第一页贴上“ASN 00123”标签：Docs 会读取编号。或者在文档上点**保留纸质件**——Docs 分配下一个编号。
- **档案盒：** 一个档案盒（类似 fileee）、按年份、按类型或自定义规则（例如标签 汽车 → 档案盒 汽车）。
- 适用于常见标签纸的 PDF **标签**，以及带提醒的**销毁日期**。
- 设置：[归档 › 纸质件](/settings/filing)。
`,"./zh/people.md":`# 人员、空间、管理

每个人都有一个**个人空间**；**团体**（家庭、公司）有成员。每个空间都可共享为只读或可写，每个文档属于一个空间。设置：[常规](/settings)。

## 登录

- **无需登录**（\`DOCS_AUTH=none\`，配置 \`examples/single.env\`）：Docs 供一人使用，仅限本机。
- **需要登录**（\`DOCS_AUTH=local\`）：每个人都有用户名和密码（至少 10 个字符），并在 Docs 的登录卡片上登录。\`.env\` 中的 \`DOCS_ADMIN_LOGIN\` 和 \`DOCS_ADMIN_PASSWORD\` 会创建第一个管理员（只创建一次；之后请在 Docs 中修改密码）。只能通过 **https** 登录（[从外部访问](/help/reach)）。
- **从互联网**（\`DOCS_AUTH_PROXY=authelia\`）：同样的账户在 Authelia 页面上登录，并使用第二验证因素。使用 \`external\`（例如 Authentik）时，人员来自该服务。
- 某个用户名从同一地址输错几次密码后（或同一地址输错很多次），从该地址的每次再尝试都要等待更久，最多 15 分钟；从其他地址账户仍可使用，因此没人能锁定它。重启后依然有效。

## 密码和会话

- **新成员：** 管理员在 [设置 › 人员](/settings/people) 中填写姓名、登录名和电子邮件来创建。在那里设置的密码是一次性密码：此人在首次登录时设置自己的密码。若未设置密码，可用 **重置密码** 生成一次性密码。
- **为他人设置密码** 需要输入你自己的密码。使用 Authelia 时，每个人都需要邮箱地址。
- **修改自己的密码：** [设置 › 常规](/settings) › 修改密码。你的其他设备会被退出登录。
- **退出登录** 结束当前会话；**在所有设备上退出** 结束你所有设备上的会话（例如手机丢失后）。如果是通过 Authelia 登录的，退出登录也会在那里退出。
- **有待发送扫描件时退出登录：** Docs 会先询问——立即发送、为你保留（只有你再次登录时才会发送，绝不会以其他账户发送）或删除。设备还会忘记你的投递链接和正在进行的扫描。
- **忘记密码：** 管理员在 [设置 › 人员](/settings/people) 中该人员处选择**重置密码**，并用自己的密码确认。Docs 只显示一次**一次性密码**——请当面转交。该人员的会话会结束；下次登录时需先设置新密码。
- **没有管理员能再登录：** 在服务器上运行 \`docker compose exec docs python -m app.auth set-password <login>\`。
- 不提供通过邮件重置密码。

## 管理

管理员会在设置中看到**管理**分组：[人员](/settings/people)（创建、管理员、启用、重置密码）、[AI](/settings/ai)、[备份](/settings/backup)、[导入](/settings/import)、[隔离区](/settings/quarantine) 和**银行代码**。他们会收到有关备份和完整性的消息。始终至少保留一名启用的管理员。

有多于一人时，只有管理员可以创建、修改和删除共享的**标签、往来方、文档类型和工作流**；所有人都可以使用它们。日志只向每个人显示其有权阅读的文档和空间的条目。

## 群组

人员较多时，群组让访问权限更易于组织：管理员在 [设置 › 人员](/settings/people) › **群组** 中创建群组（名称、说明），添加或移除人员，并给群组对团体的**读**或**写**权限。每个成员都获得该权限；如果某人另有自己的权限，以较高者为准。把某人移出群组（或删除群组）会立即收回权限——列表、搜索、提问、计数、导出和智能代理都会立刻随之改变。

- **个人空间**只能由其所有者向群组开放：[设置 › 常规](/settings) › 该空间 › *与群组共享*。
- **前置登录服务：** 使用 \`DOCS_AUTH_PROXY=external\`（例如 Authentik）时，群组可以*从登录服务获取成员*：在那里属于同名群组的人在 Docs 中就是成员，每次登录时检查。使用 \`authelia\` 时以 Docs 为准，Docs 会把群组名称写入 Authelia 的用户文件（可用于其访问规则）。
`,"./zh/reach.md":"# 从外部访问\n\n![访问途径：端口和地址、反向代理、登录服务、Docs、服务、云服务](/help/architecture.png)\n\n原则：**尽量少开放。** 每个端口只发布在 `.env` 中为它指定的地址上。Docker 会绕过本机防火墙（ufw 规则不起作用），所以这个地址才是真正的边界——应用绝不要用 `0.0.0.0`。\n\n| 配置 | 对互联网开放 | 外出时 |\n|---|---|---|\n| `single.env` | 无 | – |\n| `team-lan.env` | 无 | VPN |\n| `team-full.env` | 443 投递，25 邮件 | VPN；投递、邮件 |\n| `exposed-caddy.env` | 443 应用（Authelia） | 随处 |\n| `exposed-npm.env` | 443 应用（Authelia） | 随处 |\n\n## 在家庭网络中（Caddy）\n\nDocs 只通过 **https** 登录；通过普通 http 访问服务器时会回答“需要 https”。Caddy（配置 `caddy`）为家庭网络提供一个独立地址：\n\n1. 在 `.env` 中：`DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`，以及 `DOCS_LAN_BIND=` 本机在家庭网络中的地址（`hostname -I`，例如 `192.168.178.20`）。\n2. 在路由器的 DNS 中（或每台设备的 hosts 文件中）：`docs.home.arpa` → 这个地址。\n3. 打开 `https://docs.home.arpa:8443`。证书来自 Caddy 自己的证书颁发机构；在每台设备上安装一次它的根证书。用 `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt` 获取；Android：*设置 › 安全 › 安装证书 › CA 证书*；iPhone：打开文件、安装描述文件，然后在 *通用 › 关于本机 › 证书信任设置* 中开启；Windows 和 macOS：作为受信任的根证书导入。\n\n这个站点有自己的端口（8443），只发布在局域网地址上。它不依赖访问者的地址：在 rootless Docker、Docker Desktop、Podman 或 IPv6 下，任何连接都可能看起来来自家庭网络。\n\n仅限于你完全信任的网络：`DOCS_INSECURE_COOKIE=1` 允许通过普通的 `http://<机器>:8090` 登录——此时密码和会话在传输途中可被读取。\n\n## 外出时使用 VPN\n\nVPN 由你自己设置，Docs 不需要为此做任何事：\n\n- **Fritzbox / 带 WireGuard 的路由器：** 在 Fritzbox 中打开“VPN (WireGuard)”，用二维码连接手机。手机不在家庭 Wi-Fi 时可以自动开启 VPN。\n- **Tailscale 或 Headscale：** 安装在手机和 Docker 主机上。家庭网络站点只监听局域网地址：让主机把家庭网络作为子网路由发布，或把 `DOCS_LAN_BIND` 设为它的 Tailscale 地址。\n\n如果无法访问 Docs（VPN 关闭、没有网络），应用仍会打开并询问 VPN。扫描件在设备上等待；如果投递地址是公开的（`DOCS_INTAKE_URL`），应用还会尝试通过你的个人投递链接发送，只有确实有一份送达后，提示才会说扫描件经由那里送达。\n\n## 只公开投递功能\n\n投递端口接收带个人代码的扫描件和文件，不显示任何内容：\n\n1. 在 `.env` 中：配置 `intake,caddy`，`DOCS_INTAKE_SITE=on`，`DOCS_INTAKE_HOST=in.your-domain.com`，`DOCS_INBOX_TOKEN=`（长、随机），`DOCS_INTAKE_URL=https://in.your-domain.com`，`DOCS_PROXY_BIND=0.0.0.0`。\n2. 在 DNS 中：`in.your-domain.com` → 你的公网地址；在路由器中把 80 和 443 端口转发到 Docker 主机。\n3. Caddy 会自己获取证书。你的个人链接在 [设置 › 来源](/settings/sources) 中。\n\n投递端口本身留在 `127.0.0.1`（`DOCS_INTAKE_BIND`）上，只有 Caddy 能访问它。它从不位于登录服务之后——个人代码就是钥匙。\n\n## 在互联网上开放整个应用（Authelia）\n\n只能在前面加一个登录服务：**Authelia**（配置 `authelia`）在访问 Docs 的任何内容之前，要求输入密码**和**第二验证因素（验证器应用或通行密钥）。在家里仍使用 Docs 的登录卡片——同一个账户，同一个密码。\n\n1. 以 `examples/exposed-caddy.env` 为起点：`DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`，主机 `DOCS_APP_HOST`（应用）和 `DOCS_AUTH_HOST`（Authelia 页面）位于同一个域名 `DOCS_AUTH_DOMAIN` 下，另外还有 `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。\n2. 两个主机的 DNS → 你的公网地址；在路由器中把 80 和 443 端口转发到这台机器。然后运行 `docker compose up -d`；Authelia 的密钥会自动生成。\n3. 打开应用地址，以管理员身份在 Authelia 页面登录并设置第二验证因素。Authelia 会发送确认码：如果设置了 `DOCS_AUTH_SMTP_*` 就通过邮件，否则写入一个文件——第一个确认码请在服务器上用 `docker compose exec docs cat /authelia/notify/notification.txt` 读取。\n\n没有登录服务时（`DOCS_FORWARD_AUTH=off`），公开站点会拒绝所有请求。不打算使用经由第三方服务的隧道（例如 Cloudflare）：它们会破坏加密。\n\n**两项措施保护访问入口：**\n\n- `DOCS_PROXY_SECRET`（用 `openssl rand -hex 32` 生成）：只有 Caddy 或 NPM 的登录步骤会把它发给 Docs，Docs 只在带有它时才接受来自代理的人员。缺少 Authelia 片段的代理主机因此只会显示登录卡片，而不会交出别人的账户。在这种部署中，没有该密钥 Docs 不会启动。\n- 为 Authelia 使用独立域名：`DOCS_AUTH_DOMAIN=docs.example.com`，门户位于 `auth.docs.example.com`。Cookie 域名下的每个网站都会收到 Authelia 的登录 Cookie——如果 `example.com` 下还运行着别的服务，就不要用它。\n\n**登录有效多久：** `DOCS_AUTH_INACTIVITY`（默认无请求 1h）、`DOCS_AUTH_EXPIRATION`（最长 12h）、`DOCS_AUTH_REMEMBER_ME`（勾选“记住我”时 3d；`-1` 关闭）。登录失效后，已安装的应用会自动转到 Authelia 的页面，之后回到原来的页面。\n\n**自带密钥的链接：** 日历订阅（`/calendar/…`）和提醒中的按钮（`/act/…`）会绕过 Authelia，这样手机日历在外面也能获取到期日。Docs 会对这些链接签名，并且它们会过期；拿到链接的人都能使用——如果日历链接外泄，请在 [设置 › 提醒](/settings/reminders) 中更新。日历链接到期前几周，Docs 会提醒你。\n\n## 使用 Authelia 时的人员\n\n无需任何人编辑文件：Docs 管理人员，并自行写入 Authelia 的用户列表。\n\n- **第一个管理员：** 首次启动时来自 `.env`。\n- **创建、停用、设为管理员：** 和往常一样在 [设置 › 人员](/settings/people) 中进行。停用意味着不能再登录，无论是登录卡片还是通过 Authelia；已打开的会话会结束。\n- **密码：** 两种方式共用一个密码。修改密码，或由管理员重置（一次性密码），会同时对两者生效。\n- **第二验证因素：** 每个人在 Authelia 页面上自行设置（链接在 [设置 › 常规](/settings) 中）。没有邮件时，管理员可在 设置 › 人员 › **登录消息** 中找到确认码，并当面转交。\n- **在 Docs 中：** 空间、团体、成员关系、管理员。**在 Authelia 中：** 第二验证因素和从外部登录。\n- **邮箱地址：** 每个人都需要，因为 Authelia 会把第二因素的验证码发到那里。\n- **重置、停用、“在所有设备上退出”：** Docs 也会结束它见过的 Authelia 会话。限制：Authelia 不会告诉 Docs 会话何时登录，Docs 以首次见到它的时间为准。此前从未到达 Docs 的会话，以及它在同一 Cookie 域名下其他网站的使用，会一直有效直到 Authelia 结束它们——所以请把“记住我”设得短一些。\n- **其他服务：** Authentik（与 Werkbank 中相同），使用 `DOCS_AUTH_PROXY=external` 和 `DOCS_FORWARD_AUTH=authentik`——此时人员在 Authentik 中管理，Docs 会在每个人第一次访问时接管。像 LLDAP 这样带网页界面的用户目录（独立容器）可以放在 Authelia 或 Authentik 后面。\n\n## Nginx Proxy Manager\n\n配置 `npm`（模板 `exposed-npm.env`），在本机浏览器中通过 `http://127.0.0.1:81` 管理（从其他地方：`ssh -L 81:127.0.0.1:81 <机器>`）。它的首次登录 `admin@example.com` / `changeme` 是公开的——请立即修改邮箱和密码。然后创建三个代理主机，每个都启用 “Request a new SSL Certificate”、“Force SSL” 和 “HSTS”，并在 *Advanced* 中填入 `npm/` 文件夹中对应文件的内容：\n\n| 主机 | 转发到 | Advanced |\n|---|---|---|\n| 应用 | `docs`，8080 | `docs-advanced.conf` |\n| Authelia | `authelia`，9091 | `auth-advanced.conf` |\n| 投递 | `intake`，8091 | `intake-advanced.conf` |\n\n`docs-advanced.conf` 也会发送 `DOCS_PROXY_SECRET`（`authelia-init` 会根据 `.env` 为 NPM 写入它）。在每个经由 Authelia 转发到 `docs` 的代理主机上使用它；没有它的主机无法指明任何人员。\n\nNPM 在其公开的 443 端口上提供所有主机，因此在那里为家庭网络设置的主机也能从互联网访问。在家里请使用 Authelia 地址，或者使用 Caddy，它在独立端口上为家庭网络提供服务。\n\n## 从手机分享\n\n- **Android：** 已安装的应用会出现在分享菜单中；分享的文件进入待归档。你必须已登录；否则 Docs 会请你先登录，再分享一次。\n- **iPhone：** Apple 不允许网页应用进入分享菜单。可以借助一个快捷指令：在*快捷指令* App 中新建一个，打开“在共享表单中显示”（文件、图像、PDF），操作选*获取 URL 内容*：URL = 你的投递链接 + `/capture`，方法 *POST*，请求体 *表单*，字段 `pdf`，类型 *文件* = *快捷指令输入*。之后“Docs”就会出现在分享菜单中——无需 VPN 也可用。\n","./zh/reminders.md":`# 提醒

在 [设置 › 提醒](/settings/reminders) 中选择提醒送达你的方式：电子邮件、推送到手机、Telegram、WhatsApp、ntfy、Webhook。另外还有供手机使用的**日历订阅**，包含所有未完成的到期日和合同期限。

- Telegram、WhatsApp、ntfy 和 Webhook 经由他人的服务器；因此那里的消息默认是**简短**的（不含标题、金额或姓名）。
- 在多人空间中，每个有写权限的人都会通过各自的渠道收到提醒。
- 计划备份失败时，也会通过这种方式通知管理员。
- 日历地址就是访问这些日期的钥匙：请勿外传。它有效期为一年（页面会显示到期日）；**新的日历地址** 可随时生成新地址，旧地址会立即失效。
`,"./zh/scan.md":`# 用手机和电脑扫描

在 [扫描](/scan) 中拍摄纸张；Docs 会找到四角，自动校正和裁剪。你可以用放大镜调整边框，并选择滤镜（彩色、灰度、黑白）。多页合成一个 PDF。

- **拍照**会打开手机相机（在嵌入视图中有时会打开相册）。
- **实时相机**直接在页面中显示相机画面，并可保持打开以拍摄多页。
- **在电脑上：** 将照片拖到区域中，或使用摄像头。
- 没有网络时，扫描件会在设备上等待，稍后再上传。如果 Docs 拒收某个扫描件（太大、链接已失效……），它会连同原因留在本页的**等待中的扫描**中：可重试、保存为 PDF 或删除。
- 原始照片与 PDF 一起保存；只有在你选择时才保留其元数据（EXIF）。

## 中央扫描仪：共享收件箱

管理员在 [设置 › 来源](/settings/sources) 中把一个来源文件夹标记为**共享收件箱**（例如办公室扫描仪写入的文件夹）。Docs 从每封信的地址栏读取**收件人**，并与已知的人员和团体以及之前学到的写法进行比较。

- **确定**（只有一个名称明确匹配）：文档直接进入该人员或团体的空间；其他人看不到。
- **不确定：** 它在 **[共享收件箱](/shared-inbox)** 中等待。点击 *给 …* 即可分配（可撤销）；Docs 会学习该收件人的写法（例如“Familie S.”），下次自动把此类信件送到那里。
- **收件人错误：** 在文档上点击 *收件人错误* 会把它退回共享收件箱；此后此类信件总是在那里等待。
- 谁能看到共享收件箱可以设置：**仅管理员**（默认）或**所有成员**。其他人永远看不到其中的文档。

## 个人投递文件夹

开启**个人投递文件夹**后（管理员，[设置 › 来源](/settings/sources)），Docs 会为每个活跃人员创建 \`/consume/personal/<login>/\`。放入其中的文件——例如来自扫描仪配置“扫描给 Anna”——会进入该人员的个人空间；子文件夹会成为标签（\`Steuer/2026/beleg.pdf\` 会得到 *Steuer* 和 *2026*）。你的文件夹显示在 [设置 › 常规](/settings) 中。文件夹中的链接会被拒绝，路径不能自选，已停用人员的文件夹会被忽略。
`,"./zh/security.md":`# 安全

## 来自外部的文件

- **到达时检查：** 内容必须与文件名相符；含 JavaScript、打开时执行的动作、嵌入文件或会发送数据的表单的 PDF，含宏的 Office 文件以及含程序的压缩包，会进入隔离区，而不是待归档。
- **沙箱（可选）：** 在独立的容器中检查和读取每个来自外部的文件，该容器没有互联网、数据库或存储。如果它没有响应，文件会进入隔离区。
- **隔离区：** 看起来危险或无法检查的文件会被放到一边，而不是归档。管理员可在 [设置 › 隔离区](/settings/quarantine) 中看到它们及其原因和来源，并可**放行**（成为待归档中的文档）或**丢弃**。AI 代理只能提议放行；由人员在 [任务](/tasks) 中确认。
- **病毒扫描（可选）：** ClamAV 位于沙箱旁边，没有互联网；由一个单独的助手获取病毒特征库。
- **邮件：** 允许的发件人只按发件地址（From）识别，不检查 SPF 或 DKIM——参见 [邮件](/help/mail)。

## 登录和会话

- 密码以 scrypt 哈希保存；只能通过 https 登录；会话 Cookie 为 HttpOnly 和 SameSite=Strict。
- 对于前置的登录服务（Authelia、Authentik），Docs 只接受经由本套件的 Caddy 或 Nginx Proxy Manager（或 \`DOCS_TRUSTED_PROXIES\` 中的地址）转来的请求所携带的身份；来自其他地方的同样请求头会被忽略。
- Docs 只在带有共享密钥 \`DOCS_PROXY_SECRET\` 时才接受该人员，而只有 Caddy 或 NPM 的登录步骤会发送它；没有它的代理主机只会得到登录卡片。重置密码、停用或“在所有设备上退出”后，Docs 也会拒绝它此前见过的登录服务会话。
- 错误密码按登录名**和**地址计数，因此别人无法锁定某个账户；同一时间最多进行两次密码校验。
- 会话保存在服务器上：退出登录（或在所有设备上退出）会立即结束会话，修改密码会结束所有其他会话，停用某人会结束其会话。
- 错误的密码会被减速：错几次之后，每次再尝试都要等待更久，最多 15 分钟。
- 分享到 Docs（\`/share\`）和 API 文档（\`/docs\`）需要已登录的人员。
- 有多人时，只有管理员可以修改共享的标签、往来方、文档类型和工作流；日志只向每个人显示其有权阅读的内容。
- 从互联网访问时，Authelia 会在到达 Docs 之前要求密码和第二验证因素（[从外部访问](/help/reach)）。

## 访问范围

- 每个端口只发布在它自己的地址上；Docker 会绕过本机防火墙，所以这个地址才是真正的边界。
- **家庭网络：** Caddy 在局域网地址上的独立端口。**外出时：** VPN，或位于 Authelia 之后的应用。**只开放投递：** 凭个人代码扫描，看不到任何内容。

## 容器中

- Docs、沙箱、投递端口和邮件接收服务：只读文件系统，无额外权限，用户 10001，有大小限制的 \`/tmp\`，内存和进程数受限。
- Caddy、Authelia、语言模型和 AI 识别器也以只读、无权限方式运行；AI 识别器和病毒扫描没有互联网。
- Nginx Proxy Manager 需要 root；它的首次登录是公开的——请立即修改。

原件从不被修改；每次更改都记录在日志中（带校验和链）。
`,"./zh/stack.md":`# 待归档和归档

待归档是入口：所有尚未归档的新文档都在这里。Docs 读取文本（文本层，否则用文字识别），并建议标题、日期、金额、到期日、往来方、类型和标签。每条建议都会注明是**在文本中找到**的，还是需要**核对**。

## 决定

- 当卡片或页面处于焦点时（不在输入框中输入时）：**→** 或 **↵** 采用建议并归档，**←** 将文档放到最后（稍后），**Del** 将其移到回收站。
- **Z**（或 Ctrl/⌘+Z）撤销上一个决定；文档会回到最上面。
- 数字 **1–9** 采用单个标签建议。
- 归档时只采用确定找到的值；标为“请核对”的建议保持未采用，直到你采用它们。
- 在手机上用手指滑动卡片：向右 = 归档，向左 = 稍后。回收站是卡片上的按钮；鼠标不能滑动。

## 修改值

点一下某个值（金额、到期日、类型、往来方 …）即采用该建议；再点一下或点铅笔 ✎ 即可编辑。按 ↵ 或离开该字段即保存，按 Esc 取消。修改过的值会标有“✎ 由你”。

## 大图查看

点击预览会在应用内放大显示文档，包含所有页面并可缩放；在那里也可以在新标签页中打开或下载。

## 在手机上和窄窗口中

文档占满卡片，详细信息以半透明方式浮在上面。想多看一些文档时，用面板顶部的把手将其收起，只留标题和按钮。

未知的词绝不会被悄悄创建；新标签只有在你采用时才会出现。
`,"./zh/start.md":`# 入门

Docs 保管你的纸质件和文件。所有新内容都会先进入**待归档**；你在那里核对建议并归档。你通过**搜索、标签和视图**查找内容——没有文件夹。

- **导入：** 上传按钮、将文件拖入窗口、用手机扫描、发邮件到你的地址、邮箱、网络文件夹，或从 Paperless-ngx 或 Papra 导入。
- **归档：** 在 [待归档](/) 中采用建议（按键 ↵）或进行更正。
- **查找：** 在顶部搜索——也可以用问题（“车险什么时候到期？”）——或在 [文档](/documents) 下打开一个视图。
- **处理：** [任务](/tasks) 显示到期事项（例如有到期日的未付发票）。
`,"./zh/workflows.md":`# 工作流和任务

工作流是一个工具箱：**当**某件事发生**且**条件满足时，**则**执行操作。在 [设置 › 工作流](/settings/workflows) 中设置。有多人时，由管理员修改共享的工作流。

- **触发条件：** 有文档进来、被归档、设置了标签、日期临近、按周期（每天、每周、每月）、按钮。
- **操作：** 添加或移除标签、设置字段（例如 today、today+14、建议值）、提醒、写入日志。
- **按钮**（例如“已付款”）会出现在符合其条件的每个文档上——也会作为链接出现在提醒中。
- 内置模板：*识别发票、到期前提醒、已付款*；默认关闭的有 *未处理的文档* 和 *销毁纸质件*。
`});export{e as default};