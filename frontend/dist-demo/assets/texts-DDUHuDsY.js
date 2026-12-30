var e=Object.assign({"./de/ai.md":`# KI und Agent (Abo)

Unter [Administration › KI](/admin/ai) wählst du je Aufgabe einen Dienst: **Vorschläge, Fragen, Antworten auf Schreiben, Texterkennung, semantische Suche**.

- Lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter oder eigener Dienst.
- **Agent (Abo):** Claude Code, Codex oder OpenCode mit deinem Abo statt API-Schlüssel. Installieren und anmelden direkt in den Einstellungen (Terminal mit klickbarem Link). Der Agent bekommt keine Shell und keine Dateien; mit den Werkzeugen von Docs arbeitet er als die fragende Person und sieht nur, was sie sehen darf. Löschen, Verschieben, Teilen, Rechte ändern und die anderen Werkzeuge, deren Beschreibung „recorded as a proposal“ sagt, werden Vorschläge, die ein Mensch bestätigt; andere Änderungen – Felder, Text und Schlagworte eines Dokuments, Objekte und ihre Kosten – führt er direkt aus; Werkzeuge nur für Menschen werden abgelehnt. Ein Abo ist persönlich.
- **Was der Agent darf und was nicht:** Er darf antworten, Seitenbilder für die Texterkennung lesen und – mit eingeschalteten Werkzeugen von Docs – Docs als die fragende Person durchsuchen, lesen und ändern (manches nur als Vorschlag, siehe oben). Er darf keine Befehle ausführen, keine Dateien lesen, schreiben oder ändern, nichts aus dem Web abrufen oder dort suchen und keine eigenen Unteragenten starten. Claude Code bekommt das für jede Sitzung mit; für Codex und OpenCode schreibt Docs vor jedem Start feste Einstellungen in ihr Home-Verzeichnis (Änderungen dort werden überschrieben), hält Codex schreibgeschützt und lehnt jede Berechtigungsanfrage ab, die nicht den eigenen Werkzeugen von Docs gilt. Im Agent-Container hat Codex zusätzlich eine geschützte Richtliniendatei, die nur den schreibgeschützten Modus erlaubt. Codex zeigt dem Modell sein Werkzeug zum Bearbeiten von Dateien weiterhin, aber jede Änderung braucht eine Berechtigung, die Docs ablehnt. Wo Docs die Einschränkung nicht bestätigen kann – eine nicht geprüfte Version, ein noch angebotenes Werkzeug, ein eigener Agent-Befehl –, zeigt Administration › KI eine Warnung.
- **Eigener Container:** Mit Compose läuft der Agent im Container \`agent\` (Profil \`agent\` in \`COMPOSE_PROFILES\` aufnehmen), ohne die Daten, die Datenbank und die \`.env\` von Docs. Docs startet dort nur die festen Befehle (Ausführen, Installieren, Anmelden, Abmelden, Status); mit eingeschalteten Werkzeugen erreicht der Agent Docs nur mit einem kurzlebigen Token. Ohne Compose (zum Ausprobieren, Windows) läuft er im Docs-Prozess neben dessen Daten – die Einstellungsseite sagt das.
- Dienste außerhalb deines Netzes laufen erst, wenn du bestätigst, dass Dokumentinhalte dorthin gehen.

## KI-Werkzeuge auf diesem Rechner (Desktop-App)

Das eigene Docs der Desktop-App bringt keine KI-Modelle mit: Zur Wahl stehen die äußeren Anbieter, ein eigener Dienst (ein selbst betriebenes Ollama oder LM Studio, als *eigener Dienst*) und die Agenten mit deinem Abo – die Compose-Dienste werden dort nicht angeboten.

Mit der [Desktop-App](/help/desktop) in der Betriebsart *Nur dieser Rechner* erreichen lokale KI-Werkzeuge Docs über MCP unter \`http://127.0.0.1:<Port>/mcp\` mit einem Schlüssel. Die App zeigt Adresse, Schlüssel und fertige Einstellungen für Claude Code (\`claude mcp add …\`), Claude Desktop und andere MCP-Clients unter *Dieser Rechner › KI-Werkzeuge verbinden*; **Token erneuern** sperrt den alten Schlüssel aus. Dieser Schlüssel gilt **nur für KI-Werkzeuge (MCP)** und handelt als erster Administrator (in der App: du) mit denselben Rechten. Werkzeuge nur für Menschen (Passwörter und Anmeldung, Geräte, Importe und Wiederherstellungen, Einstellungen wie KI, Mail-Eingang und Integritätsprüfung) werden abgelehnt. Löschen, Verschieben, Zusammenführen, Teilen, Rechte ändern und die anderen Werkzeuge, deren Beschreibung „recorded as a proposal“ sagt, werden Vorschläge, die du in Docs bestätigst; jede andere Änderung – Felder, Text und Schlagworte eines Dokuments, neue Schlagworte und Namen, Objekte und ihre Kosten – wird direkt ausgeführt. Auf einem Server nimmt Docs einen solchen Schlüssel ebenfalls an, wenn ein Administrator \`DOCS_AI_TOKEN\` setzt (mindestens 20 Zeichen). Sonst öffnet er nichts von Docs (die App hat für das Fenster und die Uploads ihren eigenen Schlüssel). Bewahre ihn wie ein Passwort auf.

Die Agenten mit deinem Abo (Claude Code, Codex, OpenCode) laufen in dieser Betriebsart in Docs und brauchen **Node.js** auf dem Rechner; die App bringt es nicht mit. Fehlt es, sagt das [Administration › KI](/admin/ai) – installiere es von [nodejs.org](https://nodejs.org/).

## Alles über Schnittstelle und MCP

Jede Funktion von Docs ist über die Schnittstelle (REST, \`/api/v1\`, beschrieben unter \`/docs\`) und über MCP (\`/mcp\`) erreichbar – mit denselben Rechten wie in der App. KI-Werkzeuge handeln als die Person, für die sie arbeiten; Löschen und Änderungen, die Rechte oder andere Menschen betreffen, bleiben Vorschläge. Nur wenige Adressen können keine eigene Funktion sein (Anmeldung mit dem Browser-Cookie, Dateien herunter- und hochladen als Datenstrom, der Einwurf-Port); die README nennt sie.

## Skill für KI-Agenten

Docs bringt einen Skill mit, der KI-Agenten den richtigen Umgang mit Docs beibringt: was sie dürfen und was ein Vorschlag wird, wie sie suchen, wie sie Dokumente einordnen, ohne Docs Falsches beizubringen, Kosten von Objekten, Bankdateien – und dass Beträge in verschiedenen Währungen nie zusammengezählt werden. MCP-Clients holen ihn aus Docs selbst – als Ressourcen \`docs://skill/…\`, als Prompt \`docs_skill\` (in vielen Clients ein Slash-Befehl) oder mit dem Werkzeug \`agent_skill\`; der Agent mit deinem Abo hat ihn schon. Für Claude oder Claude Code lädst du ihn unter [Administration › KI](/admin/ai) herunter (*Skill herunterladen*) und fügst die ZIP-Datei als Skill hinzu.

## KI am Dokument

- **Fragen:** Auf einem Dokument öffnet **Fragen** ein Gespräch mit der KI darüber; in der Dokumentliste markierst du bis zu 20 Dokumente und wählst **Fragen zu diesen Dokumenten**. Rückfragen behalten den Zusammenhang. Die Antwort nennt die Stellen, auf die sie sich stützt, als [1], [2] (mit Seite, wo Docs sie kennt); ein Klick öffnet das Dokument. Nur Dokumente, die du lesen darfst, gehen an das Modell; lange Dokumente werden auf die Stellen gekürzt, die am besten zur Frage passen (die Antwort sagt das). Das Gespräch bleibt in deinem Browser-Tab, Docs speichert nichts davon.
- **Eigene Felder:** Unter [Einstellungen › Ablage](/settings/filing) › Eigene Felder setzt du bei einem Feld **KI darf vorschlagen** und gibst auf Wunsch einen Hinweis, wonach sie suchen soll. Beim Lesen eines Dokuments schlägt die KI Werte für die leeren Felder seines Bereichs vor, geprüft nach Typ (eine Auswahl muss eine ihrer Optionen sein, ein Datum ein Datum). Sie stehen als ✦-Vorschläge unter dem Feld: ein Klick übernimmt einen. Einen Wert von dir, einem Workflow, einem Ordnernamen oder einer Mail-Markierung ersetzt sie nie. **Felder vorschlagen** am Dokument oder als Stapelaktion für viele Dokumente fragt erneut; Werte, die du bei anderen Dokumenten des Bereichs gesetzt hast, dienen als Beispiele, so lernt der nächste Vorschlag aus einer Korrektur.
- **Fristen:** siehe [Erinnerungen](/help/reminders); dort fragt **mit KI** auch das Modell.
- **Hinweise an die KI:** Unter [Einstellungen › Ablage](/settings/filing) › KI-Hinweise kurze Texte je Bereich und/oder Dokumentart, z. B. „Rechnungen der Stadtwerke X sind immer Strom“. Sie gehen in jede Anfrage zu einem solchen Dokument (Vorschläge, Felder, Fristen, Fragen). Mit mehreren Personen ändern sie nur Administratoren; Agenten dürfen eine Änderung nur vorschlagen. Sie sind Teil der Sicherung.
- Es gelten dieselben Regeln wie überall: Ein Dienst außerhalb deines Netzes bekommt Dokumente erst, wenn das unter [Administration › KI](/admin/ai) bestätigt ist, und ein Agent handelt mit den Rechten der fragenden Person.
`,"./de/apps.md":`# Apps

Andere Apps der Suite legen ihre Dateien in Docs ab – vor allem MiniERP (Rechnungen, Lieferscheine, die Unterlagen von Artikeln und Projekten), aber auch Vereinsheim oder eine Vermieter-App. Die App hält einen Verweis und eine Vorschau, Docs die Datei (Versionen, Sicherheitsprüfung, Text, Aufbewahrung). Jede App wird gleich angebunden und bleibt Besitzerin ihrer Vorgänge.

## Dienst-Token

- Eine App erreicht Docs mit einem eigenen **Dienst-Token**. Es handelt als die App, nicht als Person: Es erreicht nur die Dokumente dieser App und keine von Ihnen, und es kann keine Personen, Einstellungen oder Rechte ändern.
- Administratoren erstellen eines unter [Administration › Apps](/admin/apps): App (zum Beispiel \`erp\` oder \`vereinsheim\`) und eine Bezeichnung. Das Token wird **einmal** angezeigt; geben Sie es der App (zum Beispiel in ihre \`.env\`). Docs behält nur einen Fingerabdruck davon.
- **Widerrufen** beendet es sofort. Ein Token kann auch aus der Umgebung des Servers kommen (\`DOCS_APP_TOKENS\`); die Seite zeigt, welche Apps eines haben, nie das Token. Die Namen \`docs\` und \`system\` sind vergeben.

## Eine App anbinden

- Wer die Dokumente einer App lesen darf, entscheidet die App. Docs fragt sie über ihre **Anbindung**: die Adresse der App und ein Token für die Leserechte-Abfrage, das die App für Docs vergibt. Docs schickt jeder App nur ihr eigenes Token und fragt sie nur nach ihren eigenen Dokumenten.
- **Die App meldet ihre Anbindung selbst an**, mit ihrem Dienst-Token: Sie schickt Docs ihre Adresse und das Token (\`POST /api/v1/apps/links\`), und die Administratoren werden benachrichtigt. So kann kein Administrator von Docs die Anbindung einer App auf einen eigenen Server lenken. Das Token wird verschlüsselt gespeichert und nie wieder angezeigt; eine neue Adresse braucht das Token erneut. Nur wenn der Server \`DOCS_APP_LINKS_ADMIN=1\` setzt, dürfen Administratoren Anbindungen unter [Administration › Apps](/admin/apps) selbst setzen.
- Der Server kann sie auch in seiner Umgebung setzen: \`DOCS_APP_ERP_URL\` und \`DOCS_APP_ERP_CAN_READ_TOKEN\` für die App \`erp\`, für jede andere ebenso mit dem App-Namen in Großbuchstaben (\`DOCS_APP_VEREINSHEIM_URL\` …). So eine Anbindung zeigt die Seite an, geändert wird sie nur auf dem Server.
- **Testen** auf der Karte einer App fragt die App nach einem erfundenen Vorgang und sagt, ob sie wie vereinbart geantwortet, das Token abgelehnt hat oder nicht erreichbar ist.
- **Anbindung entfernen** beendet das Fragen sofort: Niemand sieht die Dokumente der App in Docs, bis die Anbindung wieder gesetzt ist.
- Mit einer Anbindung an das ERP ist Docs der Dateidienst des ERP: Mails kommen über das ERP, und Docs ruft seine eigenen Postfächer nicht mehr ab. Wer so eine Anbindung auf der Seite setzt, wird vorher gefragt und sieht die Zahl der Postfächer; nach dem Entfernen werden sie wieder abgerufen. Anbindungen anderer Apps lassen die Mail von Docs unberührt.
- Personen, Gruppen und Anmeldung werden nicht über Docs geteilt: Ein gemeinsamer Anmeldedienst (etwa Authentik) gibt jedem ein Konto für alle Apps, und jede App behält ihre eigenen Rechte.

## Wer die Dokumente einer App sieht

- Die App besitzt ihre Vorgänge, deshalb speichert Docs keine Rechte darauf. Wenn Sie ein Dokument einer App in Docs öffnen, **fragt Docs die App**, ob Sie diesen Vorgang lesen dürfen; ohne Antwort innerhalb von drei Sekunden lautet die Antwort nein. Antwortet die App nicht, fragt Docs sie fünf Sekunden lang nicht erneut – andere Apps werden weiter gefragt. Sonst kann niemand den Bereich einer App mit Personen oder Gruppen teilen, auch Administratoren nicht; die einzige Ausnahme steht im nächsten Punkt.
- Eine App kann erlauben, dass Docs **Leserechte über Gruppen** vergibt (Vereinsheim tut das, das ERP nicht). Dann öffnet ein Administrator unter [Administration › Personen](/admin/people) einer Gruppe die Unterlagen dieser App: Ihre Mitglieder lesen **alle** Dokumente der App direkt in Docs, ohne dass die App gefragt wird, und finden sie links unter „Unterlagen“. Von selbst hat niemand dieses Recht, auch Administratoren nicht; ändern und löschen kann es nichts. Entzogen gilt es sofort nicht mehr.
- Ein Dokument einer App ist in Docs **nur lesbar**: Es wird in der App geändert und gelöscht. Workflows, Änderungen an vielen Dokumenten und KI-Agenten lassen es in Ruhe.
- Dokumente der Apps liegen nicht auf Ihrem Stapel und nicht in Ihren Listen; Sie öffnen sie aus der App. Agenten und API-Programme finden sie mit dem Listenfilter \`owner_app\` (zum Beispiel \`owner_app=erp\`) – mit Ihren Rechten und nur die, die die App Sie lesen lässt.
- Ohne Anbindung (Adresse und Token) sieht niemand die Dokumente einer App in Docs, auch Administratoren nicht, außer über eine Gruppe wie oben.
- Ohne Anmeldung (\`DOCS_AUTH=none\`) fragt Docs keine App: Die Rechte eines Kontos der App dürfen nicht an jeden gehen, der Docs erreicht. Dann liest nur die App selbst ihre Dokumente; [Administration › Apps](/admin/apps) zeigt das an.
- Ein Dokument, das die App gelöscht hat, ist auch in Docs für Sie weg, auch im Papierkorb; zurückholen kann es nur die App.
- Schlagworte, Korrespondenten und Typen, die eine App setzt, sind gemeinsame Stammdaten: Jeder sieht ihre Namen, auch wenn sie nur an Dokumenten der App hängen (die Zahlen zählen nur, was Sie lesen dürfen). Vertrauliche Begriffe gehören in einer App nicht in Schlagworte.

## Erst die Datei, dann der Verweis

- Die App legt zuerst die Datei in Docs ab und dann ihren Vorgang. Hat ihr eigener Schritt geklappt, **bestätigt** sie die Datei in Docs.
- Eine Datei, die die App nicht innerhalb von 24 Stunden bestätigt (\`DOCS_APP_BIND_HOURS\`, für alle Apps gleich), kommt in den Papierkorb, damit nichts Halbfertiges liegen bleibt. Eine späte Bestätigung holt sie zurück; eine Datei, die die App selbst gelöscht hat, bleibt im Papierkorb.
- Neue Versionen einer Datei kommen zum selben Dokument; ältere Versionen bleiben unverändert.
- Dateien, die die Prüfung zurückhält, kommen in die [Quarantäne](/admin/quarantine). Administratoren sehen die Dateien einer App dort nur als „Datei der App“ (zum Beispiel „Datei des ERP“), ohne Namen und Verweis, und dürfen sie verwerfen, aber nie freigeben: Das entscheidet die App mit ihrem Token, mit einer Begründung, die im Verlauf bleibt.
- Findet die Integritätsprüfung die Datei eines Dokuments einer App nicht oder verändert, nennt ihr Bericht nur das Dokument der App (zum Beispiel „ERP-Dokument“) mit der Id und der Art des Vorgangs (zum Beispiel \`purchase_doc\`), nie den Titel. Dasselbe gilt, wenn eine Sicherung geprüft wird.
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

Alles unter [Administration › Sicherung](/admin/backup) (Administratoren).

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

## Verschlüsselung der Dateien

Docs kann abgelegte Dateien verschlüsselt auf der Festplatte speichern: Originale, Vorschaubilder, Kopien und die Quarantäne. Alles funktioniert wie bisher. Bei neuen Installationen ist das an; bei einer bestehenden schaltet es ein Administrator hier ein. Vorhandene Dateien werden im Hintergrund umgestellt und bleiben dabei lesbar; Ausschalten entschlüsselt sie wieder.

- **Der Schlüssel** ist \`files.key\` im Datenordner oder \`DOCS_FILES_KEY\` in der \`.env\`. **Bewahre eine Kopie woanders auf: Ohne ihn sind die Dateien verloren.** Sicherungen brauchen ihn nicht.
- **Nicht verschlüsselt:** Texte, Titel und Suchindex in der Datenbank, Sicherungen, der Export-Ordner und Dateien, die in überwachten Ordnern warten.
- **Es schützt** den Dateiordner auf einem NAS oder einer anderen Festplatte und Kopien davon, solange der Schlüssel nicht danebenliegt. Gegen einen gestohlenen Rechner hilft nur eine verschlüsselte Festplatte.
- **Ohne Docs** liest das Skript \`tools/docs-decrypt.py\` die Dateien mit dem Schlüssel.

## Export-Ordner

![Der Export-Ordner unter Administration › Sicherung](/help/export-folder.png)

Neben den Sicherungen kann Docs einen **Export-Ordner** selbst aktuell halten (Administration › Sicherung › Export-Ordner): die Originale bitgleich (je Dokument seine neueste Version: ein ausgefülltes Formular ausgefüllt), benannt nach einem Muster wie \`{space}/{year}/{date}_{title}\`, eine \`index.html\` zum Suchen ohne Docs in jedem Browser, \`index.csv\` und \`docs.json\`. Auf Wunsch Kopien in \`archive/\`: Dokumente mit gedrehten Seiten wie angezeigt, oder ein **durchsuchbares PDF** jedes Dokuments – gedreht wie angezeigt, mit unsichtbarer Textebene auf gescannten Seiten (die Seitenbilder bleiben, wie sie sind). Er läuft alle paar Minuten, wenn sich etwas geändert hat, und schreibt nur, was sich geändert hat; Dokumente im Papierkorb oder in ein anderes übernommene verlassen ihn, selbst abgelegte Dateien bleiben (außer \`index.html\`, \`index.csv\` und \`docs.json\`, die Docs schreibt). Er enthält die Dokumente aller Bereiche: nur für Leute freigeben, die alles sehen dürfen. Er ist kein Backup: kein Papierkorb, keine alten Versionen, keine Wiederherstellung. Den Ordner legt fest, wer Docs betreibt (\`DOCS_EXPORT_DIR\`, in Compose \`./export\`).

## Wiederherstellen

- **In der App:** „Wiederherstellen“ neben einem Satz holt jedes Dokument zurück, das hier fehlt – mit denselben IDs, Schlagworten, Text und Papierkorb-Stand. Nichts wird überschrieben oder gelöscht. Was eine neu gestartete Installation schon hat (eingebaute Schlagworte, Dokumenttypen und Objektarten, der erste Administrator), wird über den Namen zugeordnet statt verdoppelt; Zeilen, die sich nicht wiederherstellen lassen, stehen nach der Wiederherstellung in einer Liste.
- **Ganz auf einen Stand zurück** (alles ersetzen): Docs stoppen, Daten-Volume leeren, dann \`docker compose run --rm docs python -m app.backup restore /backups/<satz>\`. Mit SQLite wird die Datenbankkopie genommen, mit PostgreSQL wird aus \`docs.json\` neu aufgebaut. Bei einem differenziellen Satz den differenziellen nennen; die Vollsicherung muss daneben liegen.
- **Woanders hin:** \`docs.json\` und \`SPEC.md\` beschreiben alles, was ein anderes Programm (oder eine KI) zum Übernehmen braucht.

## Was ein Satz noch enthält

Neben den Dokumenten enthält ein Satz, was Docs gelernt hat ([Einstellungen › Gelerntes](/settings/learned): Vorschlagswörter je Bereich, Empfänger des gemeinsamen Eingangs, Kostenarten der Objekte), und die Mail-Listen – nach einer Wiederherstellung arbeiten Vorschläge und gemeinsamer Eingang wie vorher. Anmeldungen, Agent- und Geräteschlüssel, Einwurf-Links, Kalender-Feeds und geheime Mail-Adressen werden nie gültig wiederhergestellt: alle melden sich neu an und erzeugen neue Links. Der Satz ist auch ohne Datenbankkopie vollständig (PostgreSQL): jede Tabelle liegt in \`data/\`, Personen melden sich mit ihrem Passwort an. Gespeicherte Passwörter von Postfächern, Quellen und KI bleiben mit dem Schlüssel der Installation verschlüsselt, der nicht im Satz ist – getrennt aufbewahren; ohne ihn müssen sie neu eingegeben werden. Mit Passwort geöffnete Dokumente kommen mit ihrer geöffneten Kopie zurück (kein Passwort nötig); gemerkte PDF-Passwörter sind nur verschlüsselt im Satz und funktionieren nach einer Wiederherstellung auf einem anderen Rechner nur mit demselben Installationsschlüssel. Webseiten und Office-Dateien kommen mit dem PDF zurück, das die Umwandlung aus ihnen gemacht hat – nach einer Wiederherstellung ist keine Umwandlung nötig.

## Verträge und Konten entfernt

Verträge und Konten sind aus Docs herausgenommen (sie gehören ins ERP). Beim ersten Start nach diesem Update hat Docs alle Verträge, Werte, Konten, Buchungen, Zahlungszuordnungen und Überweisungsdateien in \`removed-contracts-accounts-<datum>.json\` im Datenordner geschrieben und aus der Datenbank entfernt; Kontoauszugsdateien sind Dokumente geblieben. Jeder seitdem erstellte Sicherungssatz enthält diese Datei unter \`removed/\`, damit MiniERP oder ein anderes Programm die Daten übernehmen kann. Eine Wiederherstellung legt die Datei wieder in den Datenordner, damit spätere Sätze sie weiter enthalten; ein Satz von vor dem Update spielt seine Verträge und Konten nicht ein, sondern schreibt ihre Zeilen in eine solche Datei und meldet das.

## Updates

Bevor ein Update die Datenbank ändert, legt Docs selbst einen Sicherungssatz an (\`…_before-update-<von>-to-<bis>\`); eine neue, leere Installation braucht keinen. Scheitert diese Sicherung – volle Platte, ein Ordner, in den Docs nicht schreiben darf –, startet Docs nicht und sagt im Protokoll, warum; eine Administratorin oder ein Administrator schafft Platz oder repariert den Ordner (oder startet, nur mit einer eigenen Sicherung, einmal mit \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\`). Diese Seite zeigt das letzte Update und seinen Satz. Alte Namen von Einstellungen in \`.env\` gelten mit einer Warnung im Protokoll weiter. Nach einem Update sieht jede Person einmal **Neu in Docs**.
`,"./de/desktop.md":`# Desktop-App

Die Desktop-App für **Windows, Linux und macOS** zeigt Docs im eigenen Fenster und ergänzt, was ein Browser nicht kann: **beobachtete Ordner**, **Senden an › Docs**, den **Scanner** und ein Symbol im **Infobereich**. Sie arbeitet in einer von zwei Betriebsarten, gewählt beim ersten Start:

- **Mit einem Docs-Server verbinden:** Docs läuft auf einem Server, einem NAS oder in deiner Firma; die App ist ein Client. Wähle das, wenn Docs schon irgendwo eingerichtet ist oder mehrere Personen es nutzen.
- **Nur dieser Rechner:** Die App startet ihr eigenes Docs im Hintergrund – kein Server, kein Docker, keine Anmeldung. Die Dokumente bleiben in deinem Benutzerordner. Wähle das zum Ausprobieren oder wenn nur du Docs auf diesem PC nutzt. Siehe [Auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).

![Die zwei Betriebsarten der Desktop-App: mit einem Docs-Server verbunden oder nur dieser Rechner](/help/desktop-modes.png)

## Profile

Jedes Benutzerkonto des Rechners hat eigene Einstellungen. Teilen sich mehrere Personen ein Konto, legt ihr je Person ein **Profil** an: jedes mit eigener Docs-Adresse, eigener Verbindung (Anmeldung) und eigenen beobachteten Ordnern. Profile wechselst du im Fenster und im Infobereich; eine Datei aus dem Ordner eines Profils geht nur in das Docs dieser Person.

Profile halten Anmeldungen und Ordner auseinander, sind aber **keine Sicherheitsgrenze**: Wer dieses Benutzerkonto des Rechners nutzt, kann jedes Profil öffnen; wo es darauf ankommt, bekommt jede Person ihr eigenes Konto. Unter macOS 14 und neuer hat jedes Profil seinen eigenen Browser-Speicher; auf älterem macOS teilen sich alle einen, daher meldet der Wechsel des Profils das andere in seinem Fenster ab. **Ein Profil entfernen** löscht seine Dateien, die noch in der App warten (Senden an, noch nicht gesendete Scans), und seine Anmeldung im Fenster und beendet seinen Schlüssel in Docs – später, sobald Docs erreichbar ist, wenn das gerade nicht geht.

## Verbinden

Bei einem Server-Profil öffnet die App Docs; melde dich wie gewohnt an. Docs fragt dann **Desktop-App verbinden?** und zeigt einen Code – die App zeigt denselben. Nach **Verbinden** bekommt die App einen eigenen Schlüssel: Sie darf **nur Dateien in deinen persönlichen Bereich legen** und fragen, welche ihrer Dateien Docs schon hat, sonst nichts (nicht suchen; lesen erst, wenn du *Archiv als Laufwerk* erlaubst, siehe unten). Unter [Einstellungen](/settings) › *Desktop-App* siehst du deine verbundenen Apps und entfernst eine mit **Trennen**; *Überall abmelden* und das Zurücksetzen des Passworts beenden sie ebenfalls. Der Schlüssel liegt im Schlüsselbund des Systems.

Mit einem vorgeschalteten Anmeldedienst (Authelia) kommen nur die Upload-Pfade der App ohne dessen Anmeldung durch; Docs prüft den Schlüssel selbst. Bei Authentik \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\` und \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` als Pfade ohne Anmeldung eintragen.

Ein Schlüssel, der ein Jahr lang nicht benutzt wird, endet von selbst; jedes Hochladen verlängert ihn. Administratoren sehen dort die Desktop-Apps aller Personen und können jede trennen. Ein erneut verbundenes Profil beendet seinen alten Schlüssel. Eine Adresse mit \`http://\` außerhalb dieses Rechners und deines Heimnetzes wird nur nach einer deutlichen Warnung angenommen: Dokumente und Schlüssel gingen unverschlüsselt durchs Netz – nimm \`https://\`.

## Beobachtete Ordner

Ein Profil beobachtet beliebig viele Ordner; es schlägt \`Dokumente/Docs/<Name>\` vor, **Ordner hinzufügen…** nimmt weitere dazu. Neue Dateien darin gehen zu Docs. Jeder Ordner hat eigene **Einstellungen**: Schlagwörter für jede Datei, einen Korrespondenten, eine Dokumentart, eigene Felder (\`Name=Wert\`) und die **Unterordner-Ebenen** – leer wird jeder Unterordnername ein Schlagwort; sonst wie beim Ordner-Skript, z. B. macht \`korrespondent,feld:Jahr\` aus \`Stadtwerke/2026/rechnung.pdf\` ein Dokument des Korrespondenten *Stadtwerke* mit dem Feld *Jahr* = 2026.

- **Dateien liegen lassen** (Vorgabe für einen neuen Ordner): Die App merkt sich die Prüfsumme (SHA-256) jeder Datei. Eine umbenannte oder kopierte Datei wird nicht noch einmal gesendet; eine an ihrem Platz geänderte wird eine **neue Version** ihres Dokuments (Schlagwörter und Werte bleiben).
- **In einen Unterordner verschieben:** Eine gesendete Datei wandert nach **Gesendet** (in der Sprache, die beim Anlegen galt), ihre Unterordner bleiben; abgelehnte Dateien nach **Docs-abgelehnt**. Ein Ordner aus einer älteren Version der App macht das weiter so.
- **Löschen:** Eine gesendete Datei wird gelöscht; abgelehnte Dateien wandern nach **Docs-abgelehnt**.

**Ausschließen** nimmt Muster, eins je Zeile: \`*\` und \`?\` innerhalb eines Namens, \`**\` über Ordner hinweg; ohne \`/\` gilt ein Muster für Datei- und Ordnernamen (\`Thumbs.db\`, \`Entwürfe\`), mit \`/\` für den Pfad im Ordner (\`Archiv/*.pdf\`). Ein neuer Ordner beginnt mit \`*.tmp\`, \`~$*\`, \`Thumbs.db\`, \`desktop.ini\`, \`.DS_Store\`, \`*.bak\` und \`*.lnk\`; Teildownloads und Namen mit einem Punkt am Anfang werden immer übersprungen.

Eine Datei, die noch geschrieben wird, wird erst genommen, wenn sie sich nicht mehr ändert. **Ohne Verbindung** warten die Dateien einfach und gehen später hoch. Im Infobereich pausierst du alle beobachteten Ordner, in den Einstellungen eines Ordners schaltest du ihn allein ab. Jeder Ordner zeigt, wann er zuletzt geprüft wurde, die zuletzt gesendete Datei und was schiefging; **Jetzt prüfen** schaut sofort nach, auch während der Pause, nachdem Docs nicht geantwortet hat.

Vor dem Senden fragt die App Docs, welche der neuen Dateien es schon hat – nur unter den Dokumenten, die du sehen darfst, nur per Prüfsumme – und lässt diese aus. Nach **Docs-abgelehnt** kommt eine Datei nur, wenn Docs selbst sie ablehnt (ein Typ, den es nicht annimmt, zu groß); ein Fehler eines vorgeschalteten Proxys oder eine falsche Adresse lässt die Datei warten. Eine Datei, die sich nicht lesen lässt (von einem anderen Programm geöffnet), wird übersprungen und angezeigt, die anderen gehen weiter. Eine Datei, die sich beim Senden geändert hat, bleibt und geht erneut hoch, sobald sie stillsteht; eine Datei, die Docs schon hat, wird nie zweimal gesendet.

## Senden an und Öffnen mit

- **Windows:** Dateien mit rechts anklicken › **Senden an › Docs** oder *Öffnen mit › Docs*.
- **Linux:** *Öffnen mit › Docs* im Dateimanager.
- **Kommandozeile:** \`docs-desktop --send datei1.pdf datei2.jpg\`.

Die Dateien gehen an das Profil mit der Markierung *für „Senden an“ und Scanner*; die Originale bleiben, wo sie sind.

## Scanner

- **Windows:** WIA – die Scanner fast aller Hersteller. Scanner wählen, eine oder mehrere Seiten scannen (auch aus dem Einzug); sie werden **ein PDF**. TWAIN gibt es nicht: WIA deckt dieselben Geräte ab.
- **Linux, macOS:** mit dem Programm \`scanimage\` (Paket *sane-utils*, unter macOS *sane-backends* aus Homebrew) eine Seite je Klick. Ohne es ist Scannen aus.

Vorhandene PDFs werden nie verändert; ein Scan wird zu einem neuen PDF, ohne die Bilder neu zu komprimieren.

## Archiv als Laufwerk

Unter *Profile* zeigt **Archiv als Laufwerk zeigen**, was du in Docs lesen darfst, als Ordner im Explorer (Windows) oder Dateimanager (Linux): **Schlagworte**, **Korrespondenten**, **Arten**, **Jahre**. In einem Schlagwort-Ordner liegen seine Dokumente und als Unterordner die Schlagworte darunter und die, die seine Dokumente zusätzlich tragen – *Schlagworte › A › B* enthält die Dokumente mit A und B, und so weiter bis zum einzelnen Dokument. Eine Datei heißt \`<Datum> <Titel>.<Endung>\`; Webseiten und Office-Dateien kommen als ihr PDF, alles andere als Original.

- **Zuerst erlauben:** Die App liest erst, wenn du es in Docs unter [Einstellungen](/settings) › *Desktop-App* › **Archiv als Laufwerk** erlaubst (die App öffnet die Seite mit **In Docs erlauben**). Dort nimmst du es jederzeit zurück; hochladen geht weiter. Das Laufwerk zeigt genau das, was du in Docs lesen darfst.
- **Windows:** Das Laufwerk erscheint als **Docs (<Profil>)** im Navigationsbereich des Explorers, wie OneDrive. Eine Datei wird erst beim Öffnen geladen (*nur online*); *Immer auf diesem Gerät behalten* und *Speicherplatz freigeben* gehen wie gewohnt.
- **Linux:** Das Laufwerk wird mit FUSE unter \`~/Docs (<Profil>)\` eingebunden (änderbar); ein normaler Benutzer braucht \`fusermount3\` (Paket *fuse3*).
- **Nur lesend:** Löschen, Umbenennen und Verschieben werden abgelehnt – das geht in Docs; die App sagt, warum. Dateien im Ordner **Eingang** ganz oben werden wie die des beobachteten Ordners hochgeladen und verlassen ihn danach; unter Windows wird eine anderswo abgelegte Datei nach *Eingang* verschoben.
- Änderungen in Docs erscheinen nach wenigen Sekunden (*Nach Änderungen schauen alle … Sekunden*, Vorgabe 30, und sobald ein Fenster der App den Fokus bekommt). macOS geht noch nicht: Es braucht einen File Provider und ein Apple-Entwicklerkonto.

## Nur dieser Rechner

Docs läuft unter \`http://127.0.0.1:<Port>\` und antwortet nur diesem Rechner. Andere Konten und Programme des Rechners bekommen nichts ohne den Schlüssel, den die App in deinem Schlüsselbund aufbewahrt.

- **Lokaler Port:** standardmäßig 8765 (oder der nächste freie). Ändern in der App unter *Dieser Rechner*; ist der Port beim Start belegt, sagt die App das und bietet einen freien an.
- **Texterkennung:** Deutsch und Englisch kommen unter Windows mit der App; weitere Sprachen unter [Administration](/admin/ocr-languages) › *Sprachen der Texterkennung*. Unter Linux und macOS Tesseract installieren (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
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

Installer für Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`; sie nutzen WebKitGTK und GTK des Systems, kein AppImage; ab Ubuntu 26.04 oder einer Distribution mit mindestens glibc 2.43 und WebKitGTK 2.52 – Debian 12/13 und Ubuntu 22.04/24.04 reichen nicht) und macOS (\`.dmg\`, nur Apple Silicon, keine Intel-Macs) gibt es auf der Release-Seite. Sie sind noch nicht signiert: Windows SmartScreen fragt einmal (*Weitere Informationen › Trotzdem ausführen*); unter macOS die App beim ersten Mal mit Rechtsklick › **Öffnen** starten (oder *Systemeinstellungen › Datenschutz & Sicherheit › Dennoch öffnen*).

## Updates

Die App sucht beim Start und einmal täglich nach einer neuen Version (*Über › Nach Updates suchen*, standardmäßig an; **Jetzt suchen** sucht sofort). Dabei geht nur die Frage nach der neuesten Versionsnummer an GitHub – keine Dokumente, keine Einstellungen, keine Kennungen. Gibt es eine, zeigen der Infobereich und das Fenster **Update auf <Version> verfügbar**.

Unter Windows und macOS installiert **Installieren und neu starten** sie mit einem Klick: Die App lädt das Update, prüft seine Signatur, beendet *Nur dieser Rechner* sauber, installiert und startet neu. Ohne deinen Klick wird nie etwas installiert. Vor einer Änderung der Datenbank legt Docs beim nächsten Start selbst einen Sicherungssatz an. Unter Linux und in einer Ausgabe ohne Signatur zeigt die App nur **Neue Version <Version>** mit einem Link zur Release-Seite; dort das neue Paket oder den neuen Installer holen.

Erwartet dein Docs-Server eine neuere App, steht am Profil **Der Server erwartet mindestens Version <Version>** mit derselben Aktion.

## Für Administratoren: Server vorgeben

Für die Verteilung lässt sich die Docs-Adresse vorgeben, mit \`docs-desktop --server https://docs.example.com\` oder einer Datei \`docs-desktop.json\`:

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows:** die Datei neben die Setup-\`.exe\` legen; der Installer kopiert sie in den Installationsordner neben \`docs-desktop.exe\`.
- **macOS:** neben \`Docs.app\` oder als \`/Library/Application Support/Docs/docs-desktop.json\`.
- **Linux:** \`/etc/docs-desktop.json\` (oder neben das Programm).

Beim ersten Start ohne Profil legt die App damit das Server-Profil an und zeigt gleich den Code zum Verbinden; bestehende Profile ändert sie nie. \`label\` benennt das Profil (leer: Name des Rechners und Kontos), \`local_allowed: false\` blendet *Nur dieser Rechner* aus. Eine \`http://\`-Adresse im Internet fragt wie beim Eintippen erst nach.
`,"./de/documents.md":`# Suchen, Filtern, Fragen

[Dokumente](/documents) zeigt zuerst deine **Ansichten** als Kacheln: ab Werk *Zu erledigen, Unbezahlt, Zuletzt abgelegt, Steuer dieses Jahr, Verträge und Versicherungen, Kontoauszüge, Papier-Originale, Papierkorb* – dazu eigene.

- **Suche** oben: Wörter, Bedeutung oder beides. Klingt die Eingabe wie eine Frage, antwortet die KI über den Treffern mit Quellen [1], [2]. Das Symbol **✦ KI** rechts im Suchfeld zeigt, dass die KI Fragen beantworten kann; ein Klick darauf stellt den Text als Frage, auch wenn er nicht wie eine klingt.
- **Wörter:** Jedes Wort muss vorkommen, das letzte auch als Wortanfang (*rech* findet *Rechnung*), „Wörter in Anführungszeichen“ genau in dieser Reihenfolge; Groß- und Kleinschreibung und Akzente sind egal. Die besten Treffer stehen oben, und die Treffer sind in Titeln und Ausschnitten markiert. Ein Dokument, das du aus den Treffern öffnest, zeigt sie markiert in seinem Text: **Nächster Treffer** springt weiter, ✕ entfernt die Markierungen.
- **Filter** links (Telefon: Knopf „Filter“): Status, Schlagwort-Gruppen, Kommunikationspartner, Arten, Kartons. Mehrere Filter kombinieren sich.
- **Weitere Filter** (am Ende der Filter): Dokumentdatum und Hinzufügedatum von/bis, ein Betragsbereich in einer Währung, Schlagworte, die ein Dokument nicht trägt, *eines* statt *alle* der gewählten Schlagworte, Bedingungen auf eigene Felder (ist, ist nicht, vor/unter, nach/über, enthält, leer, gesetzt) und die Reihenfolge – auch nach einem eigenen Feld. Mehrere Partner oder Arten lassen sich wählen. Gespeicherte Ansichten, der Export und *Alle N Treffer auswählen* nehmen dieselben Filter.
- **Als Ansicht speichern** (erscheint, sobald eine Suche oder ein Filter gewählt ist) macht aus Suche und Filtern eine neue Kachel; die Kachel **+ Neue Ansicht** am Ende der Übersicht öffnet die Liste mit offenen Filtern (am Telefon das Filterblatt). Eine Ansicht behält jeden Filter der Liste: Schlagworte (alle, eines davon, keines), Partner, Arten, Bereiche, Datums- und Betragsbereiche, eigene Felder, mögliche Duplikate, unvollständige Scans, (Steuer-)Jahr und Reihenfolge.
- **Filter ändern** an einer eigenen Ansicht stellt ihre Filter in die normale Filterauswahl; oben steht, welche Ansicht du bearbeitest. **Ansicht aktualisieren** speichert die Filter in die Ansicht, **Als neue Ansicht speichern** macht eine Kopie, **Abbrechen** lässt alles, wie es war. Ansichten, die Docs mitbringt (etwa *Steuer 2026 – sammeln*), bleiben unverändert: **Als Vorlage kopieren** macht eine eigene Kopie zum Anpassen. Unter „Ansichten bearbeiten“ lassen sich Kacheln ordnen und ausblenden, eigene **umbenennen** und mit × löschen.
- **Als ZIP ausgeben** lädt die Originale aller Treffer der aktuellen Suche, Filter oder Ansicht als ZIP mit einer Liste (CSV). Über 5.000 Dokumenten (\`DOCS_EXPORT_MAX\`) enthält die Datei die ersten, und Docs sagt es.
- Lange Listen laden stückweise: **Mehr laden** am Ende.
- **Durch die Ergebnisse:** Ein aus der Liste geöffnetes Dokument zeigt darüber **‹ 3 von 17 ›**: die Pfeile, die Tasten ← → (nicht beim Tippen) und auf dem Telefon ein Wischen nach links oder rechts (nicht vom Bildschirmrand) öffnen das nächste oder vorige Ergebnis, mit den Suchmarkierungen. Ein geändertes Formular fragt vorher. **← Ergebnisse** oder Zurück führt zur Liste, beim zuletzt angesehenen Dokument.
- **Die Dokumentseite** zeigt den Status als Symbol rechts neben dem Titel: ein Stapel (noch nicht abgelegt), ein Ordner (abgelegt), ein Mülleimer (im Papierkorb). **Auf dem Telefon** füllt das Dokument den Bildschirm bis zum Rand; seine Aktionen (ablegen, herunterladen, antworten, Seiten, Formular, Papierkorb …) liegen hinter dem schwebenden Knopf **⋯** unten rechts.

## Auf ein Schreiben antworten

An einem Schreiben schreibt **Antworten** einen Entwurf für dich.

1. Docs liest das Schreiben: wer es geschickt hat (Anschrift), die Bezüge (Kundennummer, Rechnungsnummer, Vertragsnummer, Zeichen bzw. Aktenzeichen, Datum des Schreibens), worum es bittet, eine Frist und die Sprache. Alles lässt sich korrigieren.
2. Docs fragt, was es nicht wissen kann: zustimmen oder widersprechen (und warum), welcher Termin, sonst noch etwas, ob um Eingangsbestätigung gebeten werden soll.
3. **Entwurf schreiben** verfasst die Antwort in der Sprache des Schreibens (Deutsch, Englisch, Französisch, Spanisch, Italienisch, Chinesisch, Japanisch): eigene Anschrift, Ort und Datum, Betreff mit den Bezügen, Anrede, Text, Grußformel, Name. Jeder Teil bleibt bearbeitbar.
4. **PDF** lädt den Brief als neues PDF herunter (Briefe auf Chinesisch oder Japanisch mit der freien Schrift Noto Sans: eine Administratorin oder ein Administrator lädt sie einmal am Brief – 8 MB für Chinesisch, 4,5 MB für Japanisch, geholt wird nur die Schriftdatei; im eigenen Docs der Desktop-App lädt sie sich selbst; eingebettet werden nur die verwendeten Zeichen; ohne sie eine Textdatei); **Für eine Mail kopieren** und **In Mail-Programm öffnen** liefern Betreff und Text für eine E-Mail.
5. **Antwort ablegen** speichert sie als neues Dokument im Bereich des Schreibens, mit ihm verknüpft („Antwort auf“ / „Antworten“ an beiden), mit dem Status-Schlagwort *Antwort* und auf Wunsch einer Erinnerung an die Frist mit Feld **An**.

Die eigene Anschrift für Briefe steht je Bereich unter [Einstellungen › Allgemein](/settings): im persönlichen Bereich oder in einer Entität mit Schreibrecht. Sie geht nie an eine KI.

- **KI:** Docs nutzt die KI der Aufgabe *Antworten auf Schreiben* (Administration › KI; ohne eigene Einstellung die für Vorschläge). Ohne KI entsteht der Entwurf aus Vorlagen mit den gefundenen Angaben.
- Eine KI **außerhalb des eigenen Netzes** wird nur genutzt, wenn ein Administrator sie unter Administration › KI bestätigt hat, und dann fragt Docs bei jedem Schreiben noch einmal, bevor dessen Text dorthin geht.
- Antworten kann nur, wer das Schreiben lesen **und** in seinem Bereich schreiben darf. Agenten dürfen Antworten vorbereiten und entwerfen; das Ablegen ist ein Vorschlag, den eine Person bestätigt.

## Bereiche

Jedes Dokument liegt in einem Bereich. Die Dokumentseite zeigt ihn; darfst du in mehreren Bereichen schreiben, wählst du dort einen anderen und verschiebst das Dokument. **Neue Dokumente ablegen in** (Dokumente und Scannen) legt fest, wohin Hochgeladenes, Scans und Geteiltes gehen; jeder Knopf zum Hochladen, die Ablagefläche und die Meldung danach nennen ihn; die Wahl gilt nur für diese Sitzung und springt beim Abmelden auf deinen eigenen Bereich zurück. **Filter › Bereiche** zeigt die Dokumente eines Bereichs. Mit nur Leserecht zeigt die Seite das Dokument ohne Formular und ohne die Knöpfe, die es ändern.

## Viele Dokumente auf einmal

Dokumente in der Liste anhaken (das Kästchen in der Ecke einer Kachel; **Umschalt** hakt alles bis zum letzten Haken an, auch mit Umschalt+Leertaste; Esc hebt die Auswahl auf). Sind alle angezeigten angehakt, nimmt **Alle N Treffer auswählen** jeden Treffer der Suche oder des Filters, auch noch nicht geladene.

- Die Leiste unten ändert sie gemeinsam: **Schlagworte** (hinzufügen oder entfernen), **Belegart**, **Korrespondent**, **Objekt** (nur Dokumente aus dem Bereich des Objekts bekommen sein Schlagwort), **Verschieben**, **Aufbewahrung verlängern** (nur später), **Erneut erkennen**, **Löschen** (in den Papierkorb).
- **Feld** in der Leiste setzt ein eigenes Feld an allen angehakten Dokumenten (oder leert es); nach Namen ist es das gleichnamige Feld im Bereich jedes Dokuments, Dokumente eines Bereichs ohne dieses Feld werden übersprungen.
- Zuerst zeigt Docs, was sich ändert: wie viele Dokumente sich ändern, welche schon so sind, welche übersprungen werden und warum (kein Recht, würde die Aufbewahrung verkürzen, …). Dann ändert **N Dokumente ändern** genau diese.
- Jede Änderung steht im Verlauf ihres Dokuments, markiert als *Stapel*. **Rückgängig** in der Meldung oder **Stapel rückgängig** im Verlauf eines Dokuments setzt jedes Dokument des Stapels zurück, das seitdem nicht geändert wurde; das erneute Erkennen bleibt. Große Stapel laufen im Hintergrund mit Fortschritt.
- Ein Stapel ist für das Lernen eine Entscheidung: 40 Briefe auf einmal verschlagworten lehrt wie ein Brief, nicht wie 40.
- Ein KI-Agent nutzt denselben Befehl; Löschen oder Verschieben wird ein Vorschlag für die ganze Gruppe unter [Aufgaben](/tasks).

## Mails, Office-Dateien, PDFs mit Passwort

- **Mails** (\`.eml\`, Outlook \`.msg\`) erscheinen als Mail: Von, An, Kopie, Datum, Betreff, der Text und die Namen der Anhänge. Der Text wird als reiner Text gezeigt – keine Bilder, nichts von außen geladen, keine Skripte. Die Kopfangaben stehen auch unter *Eigene Felder*, und alles ist durchsuchbar. Anhänge stehen nur in der Liste; ein Postfach ([Mail](/help/mail)) legt sie als eigene Dokumente ab.
- **Office-Dateien** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) bekommen ihren Text ohne zusätzliche Dienste: Tabellen eine Zeile je Reihe, Präsentationen Folie für Folie mit den Notizen.
- **Webseiten und Office-Dateien als PDF** (wenn der Administrator die PDF-Umwandlung eingerichtet hat): eine HTML-Datei – ein abgerufener Bon, ein Mailanhang, ein Upload – wird zu einem PDF, das Docs anzeigt, liest und durchsucht; die Seite selbst bleibt unverändert als Original. Office-Dateien (auch doc, xls, ppt, rtf) bekommen so ein PDF für ihre Seiten; ihr Text wird weiter aus der Datei gelesen. Das Dokument zeigt *Aus HTML erzeugt* (oder *Word*, *Excel* …) mit **Original herunterladen** und **PDF herunterladen**; unter *Dateien* steht das PDF als *maschinell erzeugtes PDF*, dauerhaft und in jeder Sicherung. Ohne die Umwandlung wartet eine Webseite in der Quarantäne. Der Text einer Mail selbst bleibt immer reiner Text.
- **PDFs mit Passwort** (Lohnabrechnungen, Kontoauszüge, manche Rechnungen) werden so abgelegt, wie sie kamen. Am Dokument das Passwort eingeben und **Öffnen** wählen: Docs macht eine maschinell erstellte Kopie für Text und Seiten; sie steht unter *Dateien* als *geöffnete Kopie*, bleibt dauerhaft und ist in jeder Sicherung – nach einer Wiederherstellung braucht es kein Passwort. Das Original bleibt unverändert. Das kann nur ein Mensch, kein KI-Agent; nach mehreren falschen Passwörtern wartet Docs eine Weile.
- **Passwort merken** (nur wenn du es ankreuzt): *Nur für dieses Dokument* öffnet seine neuen Fassungen von selbst; *Bekanntes Passwort dieses Bereichs* wird bei jedem neuen gesperrten PDF dort ausprobiert – praktisch für eine Bank oder einen Telefonanbieter mit immer demselben Passwort. Docs speichert es verschlüsselt, zeigt es nie wieder und probiert nur gespeicherte Passwörter (nichts wird geraten); KI-Agenten sehen nie eines, ihre Uploads werden aber auch geöffnet. Am Dokument steht *Passwort gemerkt* mit **Passwort vergessen**; alle eines Bereichs stehen unter [Einstellungen](/settings) › *Bereiche* › *Gemerkte PDF-Passwörter* (Administratoren und wer dort schreiben darf) mit Name, letzter Nutzung und geöffneten Dokumenten. Ein neu gemerktes Bereichspasswort wird außerdem einmal an den schon gespeicherten, noch gesperrten PDFs des Bereichs versucht; die Meldung und die Liste sagen, wie viele es geöffnet hat.

## Seiten: ordnen, drehen, teilen, zusammenfügen

![Der Seiten-Dialog: eine Seite verschoben, eine weggelassen, die Leerseite markiert](/help/pages-arrange.png)

- **Seiten** an einem Dokument zeigt alle Seiten: ↺ ↻ drehen eine Seite für die Anzeige (Bilder, Vorschau, große Ansicht; eine per Texterkennung gelesene Seite wird neu gelesen), ✂ zwischen zwei Seiten markiert eine Teilung, **In N teilen** macht neue Dokumente aus Kopien der Seiten. **An Trennblättern** teilt einen Stapelscan an den Trennblättern von Docs.
- **Ordnen:** Eine Seite an eine andere Stelle ziehen (mit der Maus am Bild, am Telefon am Griff ⠿) oder mit ← → verschieben; ✕ lässt eine Seite weg (↩ holt sie zurück), **N leere Seiten weglassen** entfernt die Seiten, die beim Lesen leer waren. **Als neues Dokument speichern** macht ein Dokument aus den Seiten in dieser Reihenfolge; darunter wählst du, was bleibt: **Ein Dokument** (ab Werk: das neue, mit der Originaldatei darin) oder **Zwei Dokumente** (das alte bleibt, wie es ist). **Wieder trennen** am neuen Dokument holt das alte jederzeit zurück. Wer den Dialog mit Änderungen schließt, wird vorher gefragt.
- **Auf dem Telefon** sind die Kacheln kompakt: ⋯ an einer Seite öffnet **Eine Stelle früher / später**, **An Stelle (1–N)**, Drehen und Teilen; selten gebrauchte Knöpfe stehen unter **⋯ Mehr**. **Ein abgelegtes Dokument ordnen** lässt es abgelegt mit seinem Datum und gibt seine Kosten, Aufgaben, Erinnerungen, Mail-Verknüpfungen und seinen Verlauf an das neue Dokument weiter (**Wieder trennen** gibt sie zurück).
- **Zusammenfügen:** In der Liste zwei oder mehr Dokumente ankreuzen und in der Leiste **Zusammenfügen** wählen; mit ↑ ↓ ordnen oder **Seiten einzeln anordnen**, um ihre Seiten frei zu mischen (jede Seite mit A, B … ihres Dokuments markiert) – ein neues Dokument entsteht aus Kopien ihrer Seiten (alle aus einem Bereich). Das neue Dokument übernimmt alle Schlagworte und was die Originale gemeinsam haben (Typ, Absender, Datum, Betrag mit Währung, eigene Felder, die ASN, wenn nur eines eine hat, den Ablageort), das späteste Vernichtungsdatum und alle Notizen; wo sie sich unterscheiden, wählst du. Was aus den zusammengefügten Dokumenten wird: Ab Werk **übernimmt das neue Dokument ihre Originale**, bitgleich – es bleibt ein Dokument, seine Dateiliste zeigt jedes als *Original von …*; oder als eigene Dokumente behalten oder in den Papierkorb legen. **Rückgängig** in der Meldung stellt den Zustand davor wieder her; **Wieder trennen** am zusammengefügten Dokument tut das jederzeit.
- **Arbeitsversion:** Docs erstellt im Hintergrund je Dokument ein PDF mit allem, was es über die Seiten weiß: gedreht wie angezeigt, eine unsichtbare Textschicht auf gescannten Seiten (Texterkennung: einmalig wenige Sekunden je Seite), Anhänge und Formular bleiben, aktive Inhalte wie JavaScript werden entfernt. **Herunterladen** gibt die Arbeitsversion, **Original** die Datei, wie sie kam – bitgleich, sie bleibt im Hintergrund. Wo nichts hinzukommt (ein PDF mit Text, nichts gedreht), ist das Original die Arbeitsversion; E-Rechnungen und digital signierte PDFs bleiben immer, wie sie kamen. Unter *Dateien* steht, was die Arbeitsversion enthält. **Einstellungen › Dokumente am Desktop zeigen**: *als Seitenbilder* (Vorgabe) oder *im PDF-Viewer des Browsers* – dann zeigt die Dokumentseite die Arbeitsversion mit Zoom, Verschieben, Suche und Textauswahl des Browsers; am Telefon bleiben es immer Seitenbilder. Ein PDF mit Passwort wird als Original heruntergeladen und gesendet; die entsperrten Seiten gehen nur hinaus, wenn du die entsperrte Kopie wählst. Im PDF-Viewer des Browsers erscheint nur eine Arbeitsversion ohne aktive Inhalte; E-Rechnungen und signierte PDFs, die bleiben, wie sie kamen, zeigen Seitenbilder. Eine XRechnung ohne PDF bekommt als Arbeitsversion ein lesbares PDF, das Docs aus den Rechnungsdaten setzt (siehe *Bezahlen*).
- Die Originale werden nie verändert: Sie bleiben, wie sie sind, verlassen den Stapel und sind mit den neuen Dokumenten verknüpft (*Geteilt in*, *Seiten aus*, *Zusammengefügt aus*). Kopierte Seiten werden nicht neu kodiert; kopieren lassen sich Seiten von PDFs, JPEG- und PNG-Bildern.
- Nicht geteilt oder zusammengefügt werden **Mails und Office-Dateien** (sie haben keine Seiten zum Kopieren) und **PDFs mit Passwort**, solange sie nicht geöffnet sind – danach nur, wenn der Schutz des PDFs das Herausnehmen von Seiten erlaubt; drehen geht nach dem Öffnen immer. Dokumente einer **anderen App** (ERP) sind hier nur zum Lesen: Seiten ändert die App.
- **Filter › Status › Mögliche Duplikate** listet Dokumente, die einem anderen ihres Bereichs ähneln (gleicher Absender, Datum und Betrag oder fast gleicher Text). Nichts wird von selbst gelöscht; **Kein Duplikat** am Dokument nimmt den Hinweis weg.
- **Filter › Status › Unvollständige Scans** listet Dokumente, deren Seiten alle auch in einem anderen Dokument ihres Bereichs mit mehr Seiten stehen (ein Bündel, noch einmal mit dem fehlenden Blatt gescannt). Der Hinweis am Dokument übernimmt das Eingetragene und legt das unvollständige in den Papierkorb; nie von selbst. Schlägt ein KI-Agent das vor, zeigt **Annehmen…** unter [Aufgaben](/tasks) dieselbe Prüfung und fragt, wo beide verschiedene Werte haben.

![Seitenweise zusammenführen: Seiten zweier Dokumente, A und B, und was aus ihnen wird](/help/merge-pages.png)

## Formulare

![Formular ausfüllen: die Seite neben den Feldern, das IBAN-Feld markiert](/help/form-fill.png)

Ein PDF mit Formularfeldern zeigt am Dokument **Formular ausfüllen**: ein Eingabefeld je Feld (Text, Kästchen, Auswahl, Optionsfelder; schreibgeschützte Felder und Unterschriftsfelder werden gezeigt, aber nicht ausgefüllt). **Speichern** schreibt die Werte in eine Kopie des PDFs, die die nächste Version des Dokuments wird; das leere Formular bleibt unverändert als Version davor, und das Eingetragene findet die Suche. Ausgefüllt eingehende Formulare werden mit ihren Werten gelesen. Ältere Dokumente zeigen den Knopf nach **Neu lesen**. Die Seite steht neben den Feldern, jedes Feld ist darauf markiert: Ein Klick auf eine Markierung springt zu ihrem Feld, und das Feld, in dem Sie sind, leuchtet auf der Seite auf (ein Formular mit mehreren Seiten: ‹ › über dem Bild).

## Dateiversionen und per Mail senden

- **Versionen:** Unter *Dateiversionen* zeigt die Dokumentseite jede Version ihrer Datei – Datum, Größe, den Anfang der Prüfsumme und wer sie abgelegt hat; die aktuelle ist markiert, jede lässt sich öffnen oder herunterladen. **Neue Version** legt eine korrigierte oder neuere Datei ab; die älteren Versionen bleiben unverändert, Text, Seiten und Vorschläge folgen der neuen. Dokumente einer anderen App (des ERP) bekommen ihre Versionen von dieser App.
- **Per Mail senden:** Auf einem Dokument oder für in der Liste angehakte Dokumente (bis zu 50) schickt **Per Mail senden** die Dokumente an die Adresse, die du eingibst – auf Wunsch auch die entsperrte Kopie eines PDFs mit Passwort und den gelesenen Text – über den Mailserver dieser Installation. Docs verschickt nie etwas von selbst; ein KI-Agent kann es nur vorschlagen ([Aufgaben](/tasks)). Der Verlauf jedes Dokuments nennt den Empfänger, nie den Inhalt. Eine Mail nimmt bis zu 20 MB, eine Person schickt bis zu 20 Mails pro Stunde (beides kann ein Administrator ändern). Gesendet wird die Arbeitsversion (siehe *Seiten*); **Originale statt der Arbeitsversionen senden** schickt die Dateien, wie sie kamen.

## Suchpräfixe, ähnliche Wörter, Zählen

Im Suchfeld werden einige Präfixe zu Filtern; der Rest wird als Wörter gesucht. Das leere Suchfeld listet sie auf, und nach dem Doppelpunkt bietet es die Namen an, die du verwenden darfst.

- \`tag:Steuer\`, \`korrespondent:"Stadtwerke Beispielstadt"\` (oder \`correspondent:\`, \`von:\`), \`art:Rechnung\` (oder \`type:invoice\`), \`jahr:2025\` (auch \`2023-2025\`, \`current\`, \`last\`), \`bereich:privat\` (oder \`space:\` mit dem Namen eines Bereichs), \`feld:Zähler=Z-77\` (\`~\` enthält, \`<\` und \`>\` vergleichen, \`feld:Name\` allein: hat einen Wert), \`asn:123\`.
- Werte mit Leerzeichen stehen in Anführungszeichen; ein Minus schließt ein Schlagwort aus (\`-tag:bezahlt\`). Namen zählen in jeder Schreibweise, sonst als Teil eines Namens (\`korrespondent:stadtwerke\`).
- **Ähnliche Wörter** (Vorgabe an, ohne KI): Ein Wort findet auch seine Mehrzahl und gebeugte Formen (*Rechnungen* → *Rechnung*), Schreibweisen mit ae/oe/ue und ss (*Müller* ↔ *Mueller*), Synonyme und die Namen der Dokumentarten in den Sprachen der App (*Rechnung* ↔ *invoice*) und die Teile zusammengesetzter Wörter (*Stromrechnung* ↔ *Strom* und *Rechnung*, in beide Richtungen). Ein Wort in Anführungszeichen zählt nur wie geschrieben. Wer genau suchen will, nimmt über den Treffern den Haken bei *Ähnliche Wörter* heraus.
- **KI-Begriffe** (nur wenn die KI Fragen beantwortet): Das Sprachmodell ergänzt je Wort einige weitere, etwa Übersetzungen – ein KI-Aufruf mehr je Suche.
- **Zählen:** „Wie viele Rechnungen von Stadtwerke 2025?“ oder „How many invoices from X 2025?“ beantwortet die Datenbank, genau, nie von der KI geschätzt: Die Antwortkarte zeigt die Zahl, die Filter, mit denen gezählt wurde, und *Liste zeigen*.

## Verknüpft über Bezugsnummern

Nennt ein Dokument die Rechnungsnummer, den Wert eines eigenen Textfelds (Aktenzeichen, Vertrags- oder Kundennummer) oder die ASN eines anderen Dokuments im selben Bereich – nach einer Angabe wie *Rechnungsnummer*, *Ihr Zeichen*, *Aktenzeichen*, *Bestellnummer*, *Kundennummer* oder als Nummer aus Buchstaben und Ziffern –, schlägt die Dokumentseite die Verknüpfung **Bezieht sich auf** vor (eine Mahnung zu ihrer Rechnung, eine Antwort zu ihrem Schreiben). *Übernehmen* behält sie an beiden Dokumenten, *Gehört nicht dazu* schlägt sie nie wieder vor; × löst eine Verknüpfung. Docs sieht neue und geänderte Dokumente binnen einer Minute an und alle älteren einmal im Hintergrund; reine Zahlen ohne Angabe (Datum, Postleitzahl, Betrag) gelten nie als Bezug.
`,"./de/filing.md":`# Schlagworte, Partner, Arten

Ordnung entsteht nur über Kennzeichnungen. Ein Dokument steht unter **jedem** seiner Schlagworte.

- **Schlagworte** mit Gruppen (z. B. *Bereich*: Haus, Auto, Versicherung) und **Status** (zu erledigen, erledigt, wichtig, unbezahlt, bezahlt, Steuer).
- **Schlagwort-Baum:** Ein Schlagwort kann unter einem anderen stehen (*Übergeordnet* in [Einstellungen › Ablage](/settings/filing), höchstens fünf Ebenen; Status-Schlagworte bleiben oben). Ein Filter auf ein Schlagwort findet auch die Dokumente der untergeordneten – *Haus* findet auch *Haus › Strom*; unter *Weitere Filter* nimmt *Nur die gewählten Schlagworte* das Schlagwort allein. Einstellungen › Ablage und die Filterspalte zeigen die Schlagworte als Baum (▸/▾ öffnet und schließt einen Zweig, in diesem Browser gemerkt); die Zahlen zählen die untergeordneten mit (jedes Dokument einmal). Wer ein Schlagwort löscht, rückt die untergeordneten eine Ebene nach oben.
- **Kommunikationspartner** (HDI, Sparkasse …) und **Dokumentarten** (Rechnung, Mahnung, Gutschrift, Vertrag …). Eine Mahnung oder Gutschrift erkennt Docs an ihrer Überschrift („Mahnung“, „2. Mahnung“, „Zahlungserinnerung“, „Gutschrift“).
- Jede Kennzeichnung hat eine **Zuordnungsregel**: gelernt (automatisch), Wörter, exakt oder regulärer Ausdruck. Daraus kommen die Vorschläge.
- **Am Dokument:** × neben einem Schlagwort entfernt es (mit Rückgängig in der Meldung), das Feld *Schlagwort…* (auf dem Stapel **+ Schlagwort**) fügt eines hinzu; der Name eines Schlagworts tut beim Antippen nichts.
- **Eigene Felder** ([Einstellungen › Ablage › Eigene Felder](/settings/filing)): Felder mit fester Art für die Dokumente eines Bereichs – Text, Zahl, Betrag mit Währung, Datum, Ja/Nein, Auswahl, Webadresse oder Verweis auf ein anderes Dokument. Sie stehen am Dokument und in den Angaben des Stapels (**Angaben**), lassen sich in der Dokumentenliste filtern und sortieren, für viele Dokumente auf einmal setzen (**Feld** in der Leiste) und von Abläufen füllen (\`custom.<Name>\`). Administratoren legen sie an (allein: du); ausfüllen darf, wer im Bereich schreiben darf. Ein Betrag nennt immer seine Währung.
- Bearbeiten, zusammenführen, löschen: [Einstellungen › Ablage](/settings/filing). Mit mehreren Personen ändern nur Administratoren gemeinsame Kennzeichnungen; alle nutzen sie.
`,"./de/import.md":`# Import aus Paperless-ngx und Papra

Unter [Administration › Import](/admin/import) (Administratoren) holst du Dokumente aus Paperless-ngx, Papra oder einer Docs-Sicherung – mit Schlagworten, Partnern, Arten, Text, ASN, Notizen und eigenen Feldern. Dateien bleiben bitgleich, der vorhandene Text wird übernommen (keine zweite Texterkennung). Was schon da ist, wird übersprungen: ein zweiter Lauf holt nur Neues. Importierte Dokumente gelten als abgelegt; Abläufe laufen für sie nicht an.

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
- Am Telefon: unten Stapel, Dokumente, Scannen, Aufgaben und **Mehr** (Objekte, Einstellungen, Hilfe, **Dateien hochladen** und die wartenden Scans, wenn es welche gibt).
- **Wartende Scans:** Scans, die Docs noch nicht erreicht haben, stehen mit Grund unter [Scannen](/scan); ihre Zahl steht in der Leiste an Scannen. Jeden einzeln erneut senden, als PDF sichern oder löschen.

## Auf dem Server

Der Docs-Container läuft als Benutzer 10001. Ordner des Rechners, in die er schreibt – der Scanner-Ordner (\`./consume\`) und der Sicherungsordner (\`./backups\`) – müssen diesem Benutzer gehören, sonst scheitern Sicherungen und „nach Übernahme verschieben“. Einmal, im Docs-Ordner:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Eine NAS-Freigabe mit \`uid=10001\` einhängen. Import-Ordner müssen nur lesbar sein.

**Webseiten und Office-Dateien als PDF (optional):** das Profil \`render\` zu \`COMPOSE_PROFILES\` hinzufügen und \`DOCS_RENDER_URL=http://gotenberg:3000\` in \`.env\` setzen. Gotenberg läuft dann in einem eigenen Container ohne Internet; *Status* in der Seitenleiste zeigt, ob es erreichbar ist.

## Desktop-App

Für Windows, Linux und macOS gibt es außerdem eine [Desktop-App](/help/desktop) mit beobachtetem Ordner, *Senden an › Docs*, Scanner und Symbol im Infobereich. Beim ersten Start wählst du:

- **Mit einem Docs-Server verbinden** – Docs läuft auf einem Server oder NAS (diese Seite); die App ist ein Client. Für mehrere Personen und Zugriff von überall.
- **Nur dieser Rechner** – die App startet ihr eigenes Docs, ohne Server, Docker oder Anmeldung. Zum Ausprobieren oder für eine Person an einem PC. Texterkennung mit Tesseract; KI nur über einen Anbieter deiner Wahl oder deinen Abo-Agenten – keine KI-Modelle auf dem PC. Später kannst du mit einem Sicherungssatz [auf einen Server umziehen](/help/desktop#auf-einen-server-umziehen).
`,"./de/languages.md":"# Sprachen\n\nDocs spricht Englisch, Deutsch, Französisch, Spanisch, Italienisch, Chinesisch und Japanisch. Die Sprache stellst du unter [Einstellungen › Allgemein](/settings) um; ohne Wahl folgt Docs dem Browser.\n\n**Farbschema** (Einstellungen › Allgemein, je Browser): *Automatisch* (Werkbank-Look, hell oder dunkel wie das System) oder Werkbank, Solarized und SolidCraft, jeweils hell oder dunkel – dieselben Schemata wie in den anderen Programmen der Werkbank-Suite. **Darstellung** *Kontrast* macht Schrift und Linien dunkler, für Sonnenlicht und schwache Bildschirme. **Icons**: *Automatisch* (beim Werkbank-Schema *Fein*, sonst *Farbig*) oder einer der fünf Stile der Suite: Fein, Akzent, Grau, Farbig, Gefüllt.\n\n**Farbe** (je Browser): *Dezent* (ab Werk) oder *Farbig* – Dokumentarten, Schlagworte, Menü-Icons, Kacheln und Überschriften in den Farben des gewählten Schemas, der Text bleibt in der Schriftfarbe (mehr unter [Statistik › Mehr Farbe](/help/stats)).\n\n## Sprachen der Texterkennung\n\nTesseract, die eingebaute Texterkennung, liest **Deutsch und Englisch**. Weitere Sprachen sind optional: ein Administrator installiert sie unter [Administration › Sprachen der Texterkennung](/admin/ocr-languages) – Französisch, Spanisch, Italienisch, Chinesisch, Japanisch und rund 25 weitere, je 1–8 MB, geladen aus dem offiziellen `tesseract-ocr/tessdata_fast` (Version 4.1.0, Prüfsumme geprüft) – oder nennt sie in der `.env` als `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; dann werden sie beim Start geladen. Deutsch und Englisch bleiben immer.\n\nJedes Dokument wird in **seiner** Sprache gelesen: der Sprache seiner Textebene, wenn es eine hat, sonst der Sprache der Person, die es bringt (bei Mail und Ordnern: das Land der Installation), dazu Englisch – nur installierte Sprachen. Stellt sich die erste Seite als eine andere installierte Sprache heraus, liest Docs sie damit noch einmal. Chinesische und japanische Scans werden am besten erkannt, wenn die Person, die sie bringt, Docs auf Chinesisch oder Japanisch nutzt. Der Status (ⓘ in der Seitenleiste) zeigt die installierten Sprachen. `DOCS_OCR_LANGUAGES=deu+fra` legt stattdessen eine feste Liste für jede Seite fest.\n\n## Eine Sprache hinzufügen\n\nJede Sprache ist eine Datei mit allen Texten und ein Ordner mit der Hilfe:\n\n- `frontend/src/locales/<code>.json` – `en.json` kopieren, die Werte übersetzen, die Schlüssel lassen. Fehlende Texte erscheinen auf Englisch.\n- `frontend/src/help/<code>/<thema>.md` – eine Datei je Hilfethema, die erste Zeile `# Titel` ist der Titel. Fehlende Themen erscheinen auf Englisch.\n- `npm run check-i18n` prüft Schlüssel, Platzhalter und Pluralformen; mit `--strict` sind auch fehlende Texte ein Fehler.\n\nDie neue Sprache erscheint von selbst im Menü und wird erst geladen, wenn jemand sie wählt.\n\n## Platzhalter und Mehrzahl\n\n- `{0}`, `{1}` setzt das Programm ein; sie müssen bleiben.\n- Die Mehrzahl folgt den Regeln der Sprache: `{0, plural, one {# Seite} other {# Seiten}}`. Sprachen mit mehr Formen ergänzen `few`, `many` …; Sprachen ohne Mehrzahl (Chinesisch, Japanisch) brauchen nur `other`. `#` ist die Zahl.\n- Datum, Beträge und Größen formatiert der Browser passend zur Sprache – da ist nichts zu übersetzen.\n","./de/learned.md":`# Was Docs gelernt hat

Unter [Einstellungen › Gelerntes](/settings/learned) siehst du alles, was Docs für die Bereiche gelernt hat, in die du schreiben darfst, und kannst es korrigieren. Nichts dort zeigt Text eines Bereichs, den du nicht lesen darfst.

## Vorschläge

Für jedes Schlagwort, jeden Korrespondenten und jeden Dokumenttyp lernt Docs die Wörter, an denen es ihn erkennt – aus den Dokumenten desselben Bereichs, die ihn tragen. Die Seite zeigt diese Wörter, aus wie vielen Dokumenten sie stammen (von Menschen bestätigt), wie oft sie für einen Vorschlag genutzt wurden, wann zuletzt, und wie oft jemand einen solchen Vorschlag korrigiert hat. **×** löscht einen Eintrag: er lernt nicht mehr aus den Dokumenten, aus denen er bisher gelernt hat (später verschlagwortete Dokumente lehren ihn neu). **Zurücksetzen** macht das für den ganzen Bereich. Gelernte Wörter wechseln nie den Bereich.

## Warum dieser Vorschlag?

Auf der Stapelkarte nennt *Warum diese Vorschläge?* zu jedem Vorschlag seine Zuordnungsregel, seinen Namen im Text oder die gelernten Wörter – mit einem Link zum Eintrag.

## Empfänger im gemeinsamen Eingang

Die Schreibweisen von Empfängern auf Briefen, gelernt aus Zuordnungen im [gemeinsamen Eingang](/help/scan): wie oft zugeordnet oder zurückgeschickt und ob die Schreibweise allein entscheidet (nach zwei gleichen Zuordnungen). Administratoren sehen zusätzlich alle.

## Kostenarten der Objekte

Die Wörter, an denen jede Kostenart eines [Objekts](/help/objects) in diesem Bereich erkannt wird – gelernt aus den Kosten, die Menschen bestätigt haben (zum Beispiel der Name des Versorgers und „Kubikmeter“ für Wasser). **×** löscht einen Eintrag: Er lernt nicht mehr aus den Kosten, aus denen er bisher gelernt hat; **Zurücksetzen** tut das für alle Kostenarten des Bereichs.

## Ablageregeln

Ablageregeln lernt Docs nicht: Zuordnungsregeln legt eine Person unter [Einstellungen › Ablage](/settings/filing) fest.

Jeder Schritt lässt sich einige Sekunden lang rückgängig machen. Alles Gelernte steckt in jeder [Sicherung](/help/backup).
`,"./de/mail.md":'# Mail an Docs, Einwurf-Link\n\n**Mail-Adressen:** Schick Dokumente an `schlagwort1+schlagwort2+name@docs.example.com`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.\n\n- Nur Absender, die für dich eingetragen sind, werden angenommen.\n- **Die Absenderprüfung ist einfach:** Docs vergleicht nur die Absenderadresse, die in der Mail steht (From), ohne SPF oder DKIM. Diese Adresse lässt sich leicht fälschen – wer deine Docs-Adresse und einen deiner erlaubten Absender kennt, kann Dokumente auf deinen Stapel legen. Sie kommen als ungeprüfte Dokumente an und ändern nie vorhandene, aber prüfe unerwartete Post, bevor du danach handelst (etwa eine Rechnung bezahlst), und gib die Adresse nicht weiter. Ein Sammelpostfach per IMAP bringt die Spam- und Fälschungsfilter deines Mail-Anbieters mit.\n- **Unbekannte Person** in der Adresse (auch nach Tippfehler-Toleranz): gehört der Absender genau einer Person, geht die Mail zu ihr; bei Docs für eine Person an diese; sonst wird sie abgewiesen und protokolliert – sie landet nie bei jemand anderem.\n- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*, Port 25).\n\n**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Einwurf-Port offen ist; er braucht keine Anmeldung, der persönliche Code im Link ist der Schlüssel – gib den Link also nicht weiter. Auf dem Telefon „Zum Startbildschirm“ wählen. Einmal mit Verbindung geöffnet, öffnet sich der Link auch ohne Netz; Scans warten dann auf dem Telefon. **Neuer Link** unter [Einstellungen › Quellen](/settings/sources) erzeugt einen neuen – der alte gilt sofort nicht mehr.\n\n## Postfächer und Ordner\n\n- **Postfächer** (IMAP): jede Person trägt ihre eigenen unter [Einstellungen › Quellen](/settings/sources) ein. Verschlüsselung SSL/TLS (Port 993) oder STARTTLS (143); *Keine* nur im Heimnetz, weil das Passwort dann lesbar übertragen wird. Docs öffnet nur den genannten Ordner und markiert abgeholte Mails auf Wunsch mit einem Schlagwort.\n- **Ein Postfach je Mailordner, mit eigenen Schlagworten:** für gesendete Mail ein zweites Postfach mit dem Ordner `Sent` (`Gesendet`, `Sent Items` – je nach Anbieter). *Schlagworte* gibt jedem Dokument aus einem Postfach feste Schlagworte, zum Beispiel `ausgehend` für Gesendet und `eingehend` für den Posteingang; Abläufe können auch nach dem Postfach fragen (*Postfach ist Gesendet*).\n- **Ordner** (Administratoren): eine in den Container eingehängte Scanner-Freigabe (z. B. `/consume`) oder ein Cloud-Ordner per WebDAV. Neue Dateien landen auf dem Stapel; danach behält, verschiebt oder löscht Docs sie, wie eingestellt.\n- Ändern sich Adresse oder Benutzer eines Postfachs oder Ordners, das Passwort erneut eingeben – es geht nie ungefragt an einen anderen Server.\n\n## Microsoft 365 (OneDrive, SharePoint)\n\nAdministratoren können Dokumente aus einem Ordner in OneDrive (privat, Arbeit oder Schule) oder aus einer SharePoint-Dokumentbibliothek holen, wie aus einer Scanner-Freigabe. Docs spricht mit Microsoft Graph über **deine eigene App-Registrierung** – es gibt keine Docs-App bei Microsoft und kein Geheimnis:\n\n1. Im Microsoft Entra Admin Center (oder unter portal.azure.com) › **App-Registrierungen** › **Neue Registrierung**: ein Name wie *Docs*, Kontotypen „Konten in allen Organisationsverzeichnissen und persönliche Microsoft-Konten“ (oder nur deine Organisation). Eine Umleitungsadresse ist nicht nötig.\n2. **Authentifizierung** › **Öffentliche Clientflows zulassen**: *Ja*.\n3. **API-Berechtigungen** › Microsoft Graph › delegiert: `Files.ReadWrite.All` (oder `Files.Read.All`, wenn Docs die Dateien nur liegen lassen soll), `User.Read`, `offline_access`. Bei einem Arbeitskonto muss deine Administration eventuell zustimmen.\n4. Die **Anwendungs-ID (Client-ID)** kopieren und bei Arbeitskonten die **Verzeichnis-ID (Mandant)** oder deine Domain.\n\nDann unter [Einstellungen › Quellen](/settings/sources) › **Neue Ordnerquelle** › *Microsoft 365*: Client-ID und Mandant eintragen (`common` für beide Kontoarten, `consumers` für ein privates OneDrive, `organizations` oder dein Mandant für die Arbeit), speichern, **Anmelden**: Docs zeigt einen Code und die Seite von Microsoft – dort mit dem Konto anmelden, dessen Dateien Docs holen soll; Docs merkt das von selbst. **Ordner wählen**: Laufwerk und Ordner aussuchen oder die Adresse einer SharePoint-Bibliothek bzw. eines Ordners einfügen.\n\n- Docs fragt Microsoft im eingestellten Abstand nur nach **Änderungen** (Delta-Abfragen); der erste Lauf holt, was schon im Ordner liegt.\n- Danach wird jede Datei **behalten** (gemerkt), in den Unterordner `Docs-abgelegt` **verschoben** oder **gelöscht** (Papierkorb von OneDrive) – wie bei Ordnern. Abgelehnte Dateien kommen nach `Docs-abgelehnt`. Unterordner-Namen werden Schlagworte.\n- Jede Datei durchläuft dieselben Prüfungen, Sandbox und Quarantäne wie ein Hochladen; Dateien über der Upload-Grenze werden abgelehnt, ohne sie herunterzuladen.\n- **Nur deine eigenen Dateien:** Docs holt deine Dateien aus deiner eigenen Cloud in Docs. Keine Dokumentinhalte und keine Kontaktdaten gehen an Microsoft; Docs erreicht nur die Anmelde-, Graph- und Download-Adressen von Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).\n- Die Anmeldung wird als verschlüsseltes Token gespeichert, wie ein Passwort. Eine neue Client-ID oder ein neuer Mandant oder der Wechsel von *behalten* zu *verschieben*/*löschen* (braucht mehr Rechte) verlangt die Anmeldung neu; **Abmelden** vergisst sie.\n- Voreinstellungen für neue Quellen in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` für die Clouds der US-Regierung oder Chinas.\n\n## Outlook-Mail (Microsoft 365)\n\nJede Person kann ihr **eigenes Outlook-Postfach** (Microsoft 365, Outlook.com) unter [Einstellungen › Quellen](/settings/sources) › **Outlook (Microsoft 365)** hinzufügen – wie ein IMAP-Postfach, aber mit einem Code statt eines Passworts angemeldet. Es nutzt dieselbe App-Registrierung wie oben; dazu die delegierte Berechtigung `Mail.Read` (Mails nur liegen lassen) oder `Mail.ReadWrite` (verschieben, als gelesen markieren oder eine Kategorie setzen).\n\n- **Anmelden**, dann **Ordner wählen**: der Mailordner, den Docs liest (zum Beispiel der Posteingang oder ein Ordner *Rechnungen*). Nach dem ersten Lauf fragt Docs nur nach neuen und geänderten Mails.\n- Jede Mail läuft durch dieselben Regeln wie Mail an Docs: erlaubte Absender, `@name` und `#schlagwort` im Betreff oder in den ersten Zeilen beim Weiterleiten von deiner eigenen Adresse, der gemeinsame Eingang und ein Hinweis an der Mail, wenn ein Anhang abgelehnt wurde.\n- **Kategorien werden Schlagworte**; unter *Kategorien → Schlagworte* benennst du sie um (`Rechnung = Invoice`) oder ignorierst sie (`Privat =`). Eine markierte Mail bekommt *zu erledigen*. *Nur Mails mit der Kategorie* holt nur die Mails, die du kennzeichnest, zum Beispiel mit `Docs`.\n- **Danach:** behalten, in einen Unterordner verschieben (`Docs-abgelegt`), als gelesen markieren oder eine Kategorie setzen (`Docs`). Eine Mail, die Docs schon hat, wird erkannt und nicht noch einmal geholt.\n- **Nur deine eigene Mail:** Docs holt deine Mail aus deinem eigenen Microsoft-Konto in Docs; nichts von Docs geht an Microsoft.\n\n## Adressen im Heimnetz\n\nPostfächer, Cloud-Ordner, Webhooks, ntfy und Importe erreichen Adressen im Internet. Adressen im Heimnetz (NAS, eigener Mailserver) bleiben gesperrt, bis ein Administrator sie unter [Einstellungen › Quellen](/settings/sources) › **Adressen im Heimnetz** einträgt: Hostnamen, Adressen oder ganze Netze, durch Kommas getrennt (z. B. `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in der `.env` ergänzt die Liste.\n\n## Eigene Adressen und erlaubte Absender\n\nUnter [Einstellungen › Quellen](/settings/sources) pflegt jede Person zwei Listen (Administratoren können die aller bearbeiten):\n\n- **Eigene Mailadressen** – die Adressen, von denen du schreibst (z. B. `anna@example.net`, `anna.schmidt@example.org`). Jede gehört nur einer Person. Eine neue zählt erst, wenn sie bestätigt ist: Docs schickt einen Link an sie (wenn Mailversand eingerichtet ist – angemeldet öffnen), sonst bestätigt sie eine Administratorin oder ein Administrator. Deine Konto-Mailadresse ist immer deine. Bis dahin steht sie als *noch nicht bestätigt* da; Docs verrät nie, wem eine Adresse gehört. Sie sagen Docs, wer eine Mail weiterleitet.\n- **Erlaubte Absender** – andere, deren Mails für dich ankommen dürfen, etwa `rechnung@stadtwerke.de` oder eine ganze Domain als `@stadtwerke.de`. Mehrere Personen dürfen denselben Absender eintragen.\n\n## Adresse des gemeinsamen Eingangs\n\nMails an `eingang@docs.example.com` (oder `inbox@…`; die Namen legen Administratoren fest) gehen in den [gemeinsamen Eingang](/help/scan): der Brief im Anhang bestimmt den Empfänger wie beim zentralen Scanner – sicher geht direkt zum Empfänger, unsicher wartet. Nur eingetragene Absender werden angenommen.\n\n## Weiterleiten mit @name und #schlagwort\n\nWenn du eine Mail von einer **deiner eigenen Adressen** weiterleitest, schreib `@name` und `#schlagwort` in den **Betreff** oder in die **ersten Zeilen** der Mail (über dem weitergeleiteten Teil):\n\n- Betreff `Fwd: Stromrechnung @kristian #steuer` – geht in Kristians Bereich mit dem Schlagwort *Steuer*.\n- `@haushalt` – in die Entität Haushalt; `#auto #versicherung` – zwei Schlagworte.\n\n`@name` ist ein Zugangsname, ein Name oder eine Entität (kleine Tippfehler werden verziehen) und wirkt nur für einen Bereich, in den du **schreiben** darfst (deinen eigenen, eine Entität, in der du schreibst, oder einen persönlichen Bereich, den jemand dir oder deiner Gruppe freigegeben hat). Unklar, unbekannt oder nicht erlaubt: der `@name` entscheidet nichts – die Mail geht an die Person in der Adresse, mit einem Hinweis am Dokument; nur eine Mail an die Adresse des gemeinsamen Eingangs wartet dort. Sie landet nie bei der falschen Person. Markierungen anderer Absender werden ignoriert. Docs entfernt die Markierungen aus Titel und Notiz. Sie wirken an jeder Adresse, auch in einem einfachen Postfach per IMAP oder aus Outlook (dort versieht `#schlagwort` allein die Mail im Bereich des Postfachs mit Schlagworten, und bei einem abgelehnten `@name` bleibt sie dort).\n\n- **GMX / WEB.DE:** *Weiterleiten*, `@name #schlagwort` ans Ende des Betreffs, an deine Docs-Adresse senden.\n- **Gmail:** *Weiterleiten*, `@name #schlagwort` in die erste Zeile über „---------- Forwarded message ---------“ schreiben.\n- **Outlook / Apple Mail / Thunderbird:** genauso – im Betreff oder in der ersten Zeile.\n\n**Felder setzen:** `#Name=Wert` setzt ein eigenes Feld des Bereichs (Groß- und Kleinschreibung egal), etwa `#Projekt="Neubau Nord"` (Werte mit Leerzeichen in Anführungszeichen, auch „…“), `#Jahr=2026`, `#Fällig=31.12.2026`; `#korrespondent=…` und `#dokumentart=…` (oder `#correspondent`, `#type`) setzen Korrespondent und Dokumentart. Wie `#schlagwort` gilt es für die Mail und ihre Anhänge. Was nicht passt (kein solches Feld, ein Wert, den das Feld nicht nimmt), wird nicht gesetzt; eine Notiz am Dokument sagt es. Eine neue Auswahl eines Auswahlfelds legt Docs nur für Administratoren an (oder für die einzige Person). Die Adresse `schlagwort+name@…` setzt nur Schlagworte.\n\n## Die Mail selbst aufbewahren (#mail)\n\nEin Postfach bewahrt standardmäßig nur die **Anhänge** auf; der Text der Mail wird eine Notiz an ihnen. Mit *Jede Mail selbst aufbewahren* unter [Einstellungen › Quellen](/settings/sources) wird jede Mail zusätzlich als Dokument aufbewahrt. Früher eingerichtete Postfächer behalten ihre Einstellung.\n\n- **`#mail`** im Betreff oder in den ersten Zeilen – von einer deiner eigenen Adressen, wie `@name` und `#schlagwort` – bewahrt diese eine Mail zusätzlich als Dokument auf, an deiner Docs-Adresse und in einem Postfach. Docs entfernt die Markierung; sie wird nie ein Schlagwort, auch wenn es ein Schlagwort *mail* gibt (das setzt du von Hand oder in der Adresse).\n- **Ohne Anhänge:** an deiner Docs-Adresse wird die Mail selbst aufbewahrt. In einem Postfach nur, wenn sie an Docs gerichtet war (eine Mail-Adresse von Docs oder ein `@name`) oder `#mail` trägt; sonst wird nichts von ihr gespeichert.\n- **Mail und Anhänge gehören zusammen:** ein Anhang zeigt *Aus der Mail* mit einem Link zur Mail (oder *die Mail selbst wurde nicht aufbewahrt*), die Mail zeigt ihre Anhänge. In der Dokumentliste wählt **Mit Mail und Anhängen** sie zu den ausgewählten Dokumenten dazu.\n- **Als Anlage weiterleiten** (Outlook: *Weitere › Als Anlage weiterleiten*, Strg+Alt+F; Thunderbird: *Nachricht › Weiterleiten als › Anhang*): Docs bewahrt die **ursprüngliche Mail** mit ihrem eigenen Absender, Datum und Kopfzeilen statt deiner Weiterleitung auf, und ihre Anhänge als eigene Dokumente. Deine `@name`, `#schlagwort` und `#mail` in der Weiterleitung zählen weiter.\n- **Eine Mail, die sich nicht zerlegen lässt** (ein kaputter Anhang-Kopf, sehr tief verschachtelte Mails), wird so abgelegt, wie sie kam, mit einem Hinweis, was nicht herausgenommen werden konnte. Eine Postfach-Mail, die in drei Läufen scheitert, wird übergangen: Sie bleibt im Postfach, der letzte Fehler des Postfachs und der Verlauf sagen es.\n- **Ziehen und ablegen:** eine als `.eml` oder `.msg` gespeicherte Mail (aus Thunderbird oder Outlook auf den Schreibtisch ziehen oder *Speichern unter*) lässt sich hochladen oder in den überwachten Ordner der Desktop-App legen wie jede Datei; Docs zeigt sie als Mail, ihre Anhänge bleiben in ihr.\n\n## Geheime persönliche Adresse\n\nAbsenderadressen lassen sich fälschen: eine Mail beweist nicht, wer sie geschickt hat. Unter [Einstellungen › Quellen](/settings/sources) kannst du eine **geheime persönliche Adresse** wie `anna.k7x2m9q4@docs.example.com` anlegen, die nur du kennst, und an sie weiterleiten wie an deine normale Adresse. Mit **@name und #tag nur bei Mails an diese Adresse beachten** zählen deine Markierungen nur dort; eine gefälschte Mail an deine normale Adresse kann dann nichts zuordnen. **Neu erzeugen** legt eine neue an; die alte funktioniert nicht mehr.\n\n## Ordner-Skript\n\nUnter [Einstellungen › Quellen](/settings/sources) beim Einwurf-Link lädt **Ordner-Skript laden** `docs-send.bat` (Windows) oder `docs-send.sh` (Linux, macOS) mit deinem Link schon eingetragen. Leg es in einen Ordner und starte es (Windows: Doppelklick; Linux/macOS: `sh docs-send.sh`): es schickt jede Datei des Ordners und seiner Unterordner an Docs, eine nach der anderen, und sagt zu jeder, ob sie angekommen ist. Es braucht nur `curl` (bei Windows 10 und 11 dabei).\n\n- **Unterordner werden Schlagworte** für ihren Inhalt: `Rechnungen\\Strom\\a.pdf` bekommt *Rechnungen* und *Strom*. `-t "Steuer,2026"` gibt allen Dateien weitere Schlagworte.\n- **Ordnerebenen zuordnen:** `--levels` sagt je Ebene, von oben, was der Ordnername ist: `schlagwort`, `korrespondent`, `dokumentart`, `feld:Name` (ein eigenes Feld) oder `ignorieren`; tiefere Ebenen werden Schlagworte. `--levels "korrespondent,feld:Jahr"` macht aus `Stadtwerke\\2026\\rechnung.pdf` den Korrespondenten *Stadtwerke* und Jahr = 2026. Ein Wert, der nicht passt (ein unbekanntes Feld, kein Datum), wird nicht gesetzt und als Hinweis gezeigt; die Datei kommt trotzdem an. Eine neue Auswahl eines Auswahlfelds legt Docs nur für Administratoren an.\n- Dateien bleiben liegen – Docs erkennt doppelt Geschicktes; mit `--move` wandern gesendete in den Unterordner `gesendet`. `--dry-run` zeigt nur, was gesendet würde. Versteckte Dateien, `Thumbs.db`, `desktop.ini` und halbe Downloads werden übersprungen.\n- Läuft Docs ohne Anmeldung (`DOCS_AUTH=none`), geht statt des Links auch die Adresse von Docs selbst, etwa `docs-send.bat http://localhost:8080`.\n- Zertifikate werden geprüft. Bei einer eigenen Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher im System hinterlegen.\n',"./de/objects.md":`# Objekte

Ein **Objekt** ist etwas, dessen Papiere und Kosten zusammengehören: ein Haus, eine Wohnung, ein Auto. Unter [Objekte](/objects) bündelt jedes Objekt seine Dokumente über ein **eigenes Schlagwort** und führt grob seine Kosten – bewusst einfach: keine Vermietung, keine Bewohner, keine Buchhaltung.

## Ein Objekt anlegen

**Neues Objekt:** die Art wählen (**Immobilie** oder **Fahrzeug**; ein Administrator kann weitere anlegen), einen Namen, den Bereich, zu dem es gehört, die Adresse (Immobilie) oder das Kennzeichen (Fahrzeug) und bei einer Immobilie die Wohnfläche in m². Docs legt das Schlagwort mit an (oder nimmt ein vorhandenes Schlagwort dieses Namens). Wer den Bereich lesen oder schreiben darf, darf das Objekt lesen oder ändern – Gruppen eingeschlossen.

Jedes Dokument dieses Bereichs mit dem Schlagwort gehört zum Objekt: auf dem Stapel verschlagworten, per [Ablageregel](/help/filing), per [Workflow](/help/workflows) oder mit \`#schlagwort\` in einer weitergeleiteten Mail.

## Kosten

Aus jedem verschlagworteten Dokument liest Docs:

- den **Betrag**,
- den **Zeitraum** – einen Abrechnungszeitraum im Schreiben („Abrechnungszeitraum 01.07.2025 – 30.06.2026“, „für das Jahr 2026“), sonst das Dokumentdatum,
- die **Kostenart** – Immobilie: Strom, Gas, Wasser/Abwasser, Heizung, Müll, Straßenreinigung, Grundsteuer, Versicherung, Reparatur/Wartung; Fahrzeug: Kraftstoff/Laden, Versicherung, Kfz-Steuer, Werkstatt/Wartung, TÜV/HU, Reifen, Parken/Maut, Finanzierung/Leasing,
- bei einem Fahrzeug den **Kilometerstand** (Werkstattrechnungen nennen ihn meist).

Das sind **Vorschläge**: unter *Kostenpositionen zu bestätigen* prüfen, Falsches korrigieren und **Bestätigen** – oder ein Dokument als **Keine Kosten** markieren (ein Vertrag, ein Brief). Nur bestätigte Kosten zählen. Nimmst du einem Dokument den Tag ab (oder verschiebst es in einen anderen Bereich), wird seine bestätigte Kostenposition beiseitegelegt – nicht gezählt, nicht gezeigt –, und mit dem Tag kommt sie unverändert zurück; eine noch nicht bestätigte wird dann einfach neu gelesen. Eine Gutschrift wird als negative Kosten vorgeschlagen (Geld zurück), eine Mahnung ohne Betrag, weil sie eine Rechnung wiederholt – trag eine Mahngebühr ein, wenn sie zählen soll.

## Kosten je Jahr

Die Seite des Objekts zeigt die Kosten **je Jahr und Kostenart** als Tabelle und Diagramm, die Veränderung zum Vorjahr und – wo die Bezugsgröße bekannt ist – die Kosten **je m²** (Wohnfläche) oder **je 100 km** (im Jahr gefahrene Kilometer aus den Kilometerständen). Kosten, deren Zeitraum über zwei Jahre reicht, werden nach Tagen auf beide verteilt. **CSV (Tabelle)** und **CSV (alle Kosten)** laden die Zahlen für eine Tabellenkalkulation herunter, in deiner Sprache. Beträge in verschiedenen Währungen werden nie zusammengezählt: Summen, je m² und je 100 km stehen in der Währung, in der die meisten Kosten sind; Kosten in einer anderen Währung bekommen eine eigene Summe (auch in der Objektliste und im CSV).

## Kostenarten lernen

Docs erkennt eine Kostenart an ihren Stichwörtern und lernt aus dem, was du bestätigst, dazu – je Bereich, wie bei Schlagworten: Nach ein paar bestätigten Wasserrechnungen desselben Versorgers wird die nächste als Wasser vorgeschlagen, auch wenn das Wort darin nicht vorkommt. Das Gelernte steht unter [Einstellungen › Gelerntes](/settings/learned) (*Kostenarten der Objekte*), wo du es löschen kannst. Was in einem Bereich gelernt wurde, zeigt sich in keinem anderen.

## Für andere Programme

Objekte, ihre Dokumente und die gelesenen Kosten sind über die Schnittstelle (REST) und MCP mit denselben Rechten erreichbar. Eine Vermieter-App oder das ERP kann mehr (Mieter, Mieten, Nebenkostenabrechnung) und Docs als Ablage für die Papiere nutzen.
`,"./de/opentodo.md":`# OpenTodo

Wenn Sie [OpenTodo](https://open-todo.app/) nutzen (eine selbst betriebene Aufgabenverwaltung), wird ein Dokument dort zur Aufgabe oder Notiz, oder es wird mit einer vorhandenen verknüpft. Die Aufgabe gehört OpenTodo, das Dokument Docs: Docs behält nur einen Verweis und zeigt Titel, Fälligkeit und Stand.

## Verbinden

- Unter [Einstellungen › OpenTodo](/settings/opentodo) die Adresse Ihres OpenTodo und Ihr eigenes **API-Token** eintragen (in OpenTodo: Einstellungen → Integrationen → API-Tokens, Zugriff *voll*). Docs prüft es vor dem Speichern; das Token wird verschlüsselt gespeichert und nur an diese Adresse gesendet.
- **Verbindung prüfen** zeigt Konto und Serverversion und lädt Ihre Projekte; wählen Sie eines für neue Aufgaben, oder den Eingang.
- *Erledigt in OpenTodo: Schlagwort „zu erledigen“ wird „erledigt“* tauscht das Status-Schlagwort eines Dokuments, sobald seine letzte offene Aufgabe erledigt ist.
- Ihre Verbindung und Ihre Verknüpfungen gehören nur Ihnen: Niemand sonst sieht oder nutzt sie. **Trennen** löscht das Token; die Verknüpfungen bleiben für eine spätere Verbindung.

## Aufgaben und Notizen aus einem Dokument

- Am Dokument bietet der Kasten **Aufgaben in OpenTodo** **Aufgabe anlegen**, **Notiz anlegen** und **Verknüpfen…**. Eine Aufgabe ist vorausgefüllt: Aus einer Rechnung mit Betrag und Fälligkeit wird „Bezahlen: Partner Betrag“, fällig zu ihrer Fälligkeit; der Text nennt Partner, Betrag, Datum und ASN und enthält einen Link zurück zum Dokument.
- Auf dem Stapel steht **Aufgabe** bei den Angaben (am Telefon im Blatt *Angaben*).
- In der Dokumentliste Dokumente ankreuzen und in der Leiste **Aufgabe** wählen: eine Aufgabe je Dokument, oder eine für alle (höchstens 50).
- **Erinnern** an einem Dokument kann stattdessen eine Aufgabe anlegen, fällig am gewählten Tag.
- In Abläufen legt der Schritt **Aufgabe in OpenTodo anlegen** eine an, mit der Verbindung der handelnden Person, sonst der des Ablauf-Erstellers; er wird übersprungen, wenn keiner verbunden ist oder schon eine offene Aufgabe verknüpft ist.

## Eine vorhandene Aufgabe verknüpfen

**Verknüpfen…** sucht Ihre Aufgaben und Notizen nach Wörtern, oder nimmt einen in OpenTodo kopierten Link (oder die Id). **×** entfernt nur die Verknüpfung in Docs (mit Rückgängig); die Aufgabe bleibt in OpenTodo.

## Erledigt, gelöscht, verschlüsselt

- Erledigt oder gelöscht kommt per **Webhook** zurück. Docs richtet ihn in OpenTodo ein, wenn es kann; ins Heimnetz sendet OpenTodo nur, wenn sein Besitzer es erlaubt (*Ziele im privaten Netz erlauben*). Sonst zeigen die Einstellungen die Adresse zum Eintragen in OpenTodo und nehmen sein Geheimnis an. Ohne Webhook wird der Stand geholt, wenn ein Dokument geöffnet wird.
- Bei einem **Ende-zu-Ende-verschlüsselten** OpenTodo-Konto gehen Anlegen und der Stand, aber Docs kann Titel nicht lesen und nicht suchen: Fügen Sie stattdessen den Link der Aufgabe ein.
- Agenten (MCP) arbeiten mit Ihren Rechten: Sie dürfen anlegen und verknüpfen, verbinden oder trennen können nur Sie.

## Für Administratoren: OpenTodo neben Docs

Mit dem Compose-Profil \`opentodo\` läuft das offizielle OpenTodo-Image als eigener Container neben Docs (README › OpenTodo › In the Compose file). Setzen Sie \`DOCS_OPENTODO_URL=http://opentodo:8080\` und \`DOCS_OPENTODO_PUBLIC_URL\` (die Adresse, die Menschen öffnen, über Caddy mit \`DOCS_TODO_SITE=on\` oder ein eigener Port im Heimnetz): Die Adresse unter Einstellungen › OpenTodo ist dann fest, jede Person trägt nur ihren Token ein, und der Webhook zurück zu Docs wird von selbst eingerichtet. Das erste Konto braucht den Einrichtungscode aus \`docker compose logs opentodo\`. Sicherungen nehmen die Daten von OpenTodo mit; zurückgespielt werden sie mit \`opentodo restore\`, während OpenTodo gestoppt ist (\`opentodo/README.txt\` in der Sicherung).
`,"./de/paper.md":`# Papier-Originale (ASN, Kartons)

Papier, das du aufhebst, bekommt eine **Archivnummer (ASN)** und liegt streng in Nummernfolge – die Ordnung nach Thema steckt in Docs.

- Etikett „ASN 00123“ vor dem Scannen auf die erste Seite: Docs liest die Nummer aus dem QR-Code des Etiketts (oder aus seinem Text). Eine Nummer, die ein anderes Dokument hat, oder eine andere ASN am Dokument wird nie überschrieben – Docs bietet sie zum Prüfen an. Selbst ablegen tut Docs sie nur, wenn sie wie ein Etikett ihres Kreises geschrieben ist und nicht weit hinter dessen nächster Nummer liegt; alles andere – die „ASN 202512345“ eines Lieferavis – bietet es zum Prüfen an. Oder am Dokument **Papier aufheben** – Docs vergibt die nächste Nummer.
- **Kartons:** ein Karton (wie fileee), nach Jahren, nach Art oder eigene Regeln (z. B. Schlagwort Auto → Karton Auto).
- **Etiketten** als PDF für gängige Bögen, **Vernichtungsdatum** mit Erinnerung. Das Vernichtungsdatum lässt sich jederzeit nach hinten schieben; es vorzuziehen oder zu entfernen ist eine Korrektur mit Begründung (bleibt im Verlauf), die ein KI-Agent nur vorschlagen kann.
- **Trennblatt** für Stapelscans eines zentralen Scanners: gedruckt unter [Ablage › Papier](/settings/filing), siehe [Scannen](/help/scan).
- **Nummernkreise:** neben dem Standardkreis ein Kreis je Bereich oder je Karton mit eigenem Präfix und Format – \`F-00012\` für die Firma, \`PRIV 0007\` zu Hause. Jeder Kreis zählt für sich; eine Nummer wird nie zweimal vergeben, auch nicht nach dem Löschen eines Dokuments. Wird eine falsch gelesene oder getippte ASN wieder entfernt, rückt die nächste Nummer zurück – nie auf ein schon gedrucktes Etikett. Etiketten und *Papier aufheben* nehmen den Kreis des Dokuments; der Etikettenbogen druckt den gewählten Kreis.
- **ASN-Blätter** statt Etiketten: ein Blatt mit dem QR-Code der Nummer auf beiden Seiten, vor dem Scannen vor das Dokument gelegt (siehe [Scannen](/help/scan)). Gedruckt zählen ihre Nummern als gedruckt, wie bei Etiketten.
- Einstellungen: [Ablage › Papier](/settings/filing).
`,"./de/pay.md":`# Bezahlen und Bankdateien

Verträge und Geld sind Sache des ERP: Docs ist die Ablage für die Papiere. Ein Dokument gehört über ein **Schlagwort** zu einem Vertrag (zum Beispiel „Riester“ oder „Kfz-Versicherung“); eigene Verträge, Konten oder Buchungen führt Docs nicht. Was am Dokument hängt, bleibt in Docs.

## Eine Rechnung bezahlen

- **Im Dokument erkannt:** Fälligkeit, Betrag, IBAN und Empfänger werden gelesen und auf dem Stapel als Vorschläge angeboten; Fristen können zu [Erinnerungen](/help/reminders) werden.
- **QR-Code für die Banking-App** neben jeder offenen Rechnung: der **GiroCode** für Zahlungen in Euro, die **Schweizer QR-Rechnung** für CHF oder EUR an eine IBAN aus der Schweiz oder Liechtenstein (Empfängeradresse und QR- oder RF-Referenz trägst du einmal an der Rechnung ein). Empfänger, IBAN, Betrag und Verwendungszweck lassen sich im Kasten ändern; der Code folgt sofort. **QR-Code lesen** übernimmt eine auf der gescannten Rechnung gedruckte QR-Rechnung oder einen GiroCode in den Kasten.
- **IBAN-Prüfung** für alle IBAN-Länder, offline: Länge, Aufbau und Prüfziffern; für 13 Länder (z. B. Frankreich, Italien, Spanien, Belgien, Polen) auch die Prüfziffer der Kontonummer. Bankname und BIC kommen aus dem eingebauten Bankverzeichnis (Deutschland, Österreich, Schweiz, Frankreich, Italien, Spanien, Niederlande, Belgien, Vereinigtes Königreich und weitere). Für deutsche IBANs kann ein Administrator unter [Administration › Bankleitzahlen](/admin/bank-codes) die Bankleitzahlendatei der Bundesbank (TXT von bundesbank.de) hochladen; sie hat Vorrang und ergänzt den Ort.
- **Empfängerprüfung light:** Docs vergleicht mit den Empfängern deiner eigenen Rechnungen und warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat oder eine bekannte IBAN einen anderen Namen. Die echte Empfängerprüfung macht deine Bank.

Docs zahlt nichts und bucht nichts: Du bezahlst in deiner Banking-App, und das Schlagwort „bezahlt“ (oder der Workflow-Knopf „Bezahlt“) markiert die Rechnung.

## Bankdateien sind Dokumente

Kontoauszüge und Zahlungsdateien von und für die Bank bleiben als Dokumente in Docs:

- **Kontoauszug:** camt.053 und camt.052 (XML), MT940 (\`.sta\`) und CSV aus dem Online-Banking (die üblichen Formate deutscher, österreichischer, Schweizer, französischer, niederländischer, italienischer und spanischer Banken).
- **Zahlungsdatei:** pain.001 (SEPA-Überweisungen), zum Beispiel aus dem ERP.

Docs erkennt sie beim Ablegen und setzt die Dokumentart mit **Konto (IBAN)**, **Zeitraum** oder **Ausführungsdatum**, **Summe** (je Währung eine, nie zusammengezählt) und **Anzahl der Einträge** – such- und verschlagwortbar wie jedes andere Dokument. Geöffnet zeigen sie sich als **Tabelle** (Datum, Betrag, Gegenseite, Verwendungszweck) statt als XML oder CSV; die Originaldatei bleibt einen Klick entfernt. Eine CSV-Datei in einem Format, das Docs nicht kennt, bleibt ein gewöhnliches CSV-Dokument. Docs bucht nichts und gleicht nichts ab.

## E-Rechnungen

Eine **E-Rechnung** – eine XRechnung (XML) oder ein PDF mit angehängten Rechnungsdaten (ZUGFeRD, Factur-X) – bringt ihre Werte mit: Nummer, Rechnungsdatum, Fälligkeit, Brutto-, Netto- und Steuerbetrag mit Währung, den Verkäufer mit USt-IdNr. und IBAN, Käufer- und Bestellreferenz und ob es eine Rechnung oder eine Gutschrift ist. Docs bietet sie als Werte **aus der E-Rechnung** an, vor dem, was es im Text liest: Ablegen auf dem Stapel übernimmt sie, und am Dokument füllt **Übernehmen** aus, was noch leer ist – einen Wert, den du selbst gesetzt hast, behält Docs immer. Eine XRechnung ohne PDF erscheint als **Tabelle** ihrer Positionen, Steuern und Summen; ein PDF behält seine Seiten und zeigt die E-Rechnungsdaten darunter. Hinweise wie „Netto plus Steuer ergibt nicht den Bruttobetrag“ stehen am Dokument, in deiner Sprache. Docs bucht nichts. Zum Ansehen, Herunterladen und Senden setzt Docs eine XRechnung ohne PDF als lesbares **PDF** – Verkäufer, Empfänger, Positionen, Steuern, Summen, Zahlung und die Hinweise. Jede Seite sagt, dass Docs sie aus dem XML erstellt hat; die XML-Datei bleibt das Original und ist die maßgebliche Rechnung (**Original** lädt sie herunter).

## Währungen

Jede Rechnung behält ihre **Währung** (EUR, CHF, GBP, …); Beträge erscheinen damit im Format deiner Sprache. Der GiroCode gilt nur für Euro, die Schweizer QR-Rechnung für CHF und EUR.

## Land und Steuerjahr

Unter [Einstellungen](/settings) › Land stellst du ein, wo du deine Steuern erklärst (ohne Einstellung nimmt Docs es aus deiner Sprache). Die Ansichten „Steuer letztes Jahr“ und „Steuer dieses Jahr“ folgen seinem **Steuerjahr**: Vereinigtes Königreich ab 6. April, Australien ab 1. Juli, Neuseeland, Indien und Hongkong ab 1. April, Südafrika ab 1. März, überall sonst das Kalenderjahr. Eine IBAN aus einem anderen Land bekommt den Hinweis „Konto im Ausland“.
`,"./de/people.md":`# Personen, Bereiche, Administration

Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Einstellungen: [Allgemein](/settings).

## Anmeldung

- **Ohne Anmeldung** (\`DOCS_AUTH=none\`, Vorlage \`examples/single.env\`): Docs läuft für eine Person, nur auf diesem Rechner.
- **Mit Anmeldung** (\`DOCS_AUTH=local\`): jede Person hat Benutzername und Passwort (mindestens 10 Zeichen) und meldet sich an der Anmeldekarte von Docs an. Den ersten Administrator legen \`DOCS_ADMIN_LOGIN\` und \`DOCS_ADMIN_PASSWORD\` in der \`.env\` an (einmalig; danach das Passwort in Docs ändern). Angemeldet wird nur über **https** ([Von außen erreichbar](/help/reach)).
- **Aus dem Internet** (\`DOCS_AUTH_PROXY=authelia\`): dieselben Konten melden sich auf Authelias Seite an, mit zweitem Faktor. Mit \`external\` (z. B. Authentik) kommen die Personen aus diesem Dienst.
- **Mit einem Konto bei einem Anmeldedienst** (OpenID Connect, \`DOCS_OIDC_ISSUER\`): Ist es auf dem Server eingeschaltet, zeigt die Login-Karte zusätzlich *Mit … anmelden* (Pocket ID, Authentik, ein Firmenkonto). Verbinde dein Konto einmal unter [Einstellungen › Allgemein](/settings) › Anmeldung mit *Verbinden* und deinem Docs-Passwort; das Passwort gilt weiter. Eine solche Anmeldung hält 12 Stunden, wenn nichts anderes eingestellt ist.
- Nach einigen falschen Passwörtern für einen Benutzernamen von einer Adresse (oder vielen von einer Adresse) wartet jeder weitere Versuch von dort länger, bis zu 15 Minuten; von einer anderen Adresse geht das Konto weiter, so kann es niemand sperren. Das überdauert einen Neustart.
- **Apps und KI-Werkzeuge:** Die Desktop-App (Server-Modus) bekommt nach deiner Bestätigung einen **Geräte-Schlüssel** – sie darf nur Dateien in deinen persönlichen Bereich hochladen. KI-Werkzeuge erreichen Docs über MCP mit einem Schlüssel, der deine Rechte hat; Löschen, Verschieben, Teilen, Rechte ändern und die anderen als Vorschlag markierten Werkzeuge werden Vorschläge, die du bestätigst, andere Änderungen werden direkt ausgeführt, Werkzeuge nur für Menschen werden abgelehnt. Das eigene Docs der Desktop-App (*Nur dieser Rechner*) verlangt bei jeder Anfrage seinen Installations-Schlüssel. Siehe [Desktop-App](/help/desktop) und [KI](/help/ai).

![Wege der Anmeldung: Login-Karte, Anmeldedienst, Geräte-Schlüssel, Installations-Schlüssel, MCP-Schlüssel](/help/signin-paths.png)

## Passwort und Sitzungen

- **Neue Person:** ein Administrator legt sie unter [Administration › Personen](/admin/people) mit Name, Zugangsname und E-Mail an. Ein dort vergebenes Passwort ist ein Einmal-Passwort: die Person wählt bei der ersten Anmeldung ihr eigenes. Ohne Passwort über **Passwort zurücksetzen** ein Einmal-Passwort erzeugen.
- **Ein Passwort setzen** für jemand anderen verlangt dein eigenes Passwort. Mit Authelia braucht jede Person eine Mail-Adresse.
- **Eigenes Passwort ändern:** [Einstellungen › Allgemein](/settings) › Passwort ändern. Deine anderen Geräte werden abgemeldet.
- **Abmelden** beendet diese Sitzung; **Überall abmelden** beendet die Sitzungen auf allen deinen Geräten (z. B. nach dem Verlust eines Telefons). Über Authelia angemeldet, meldet Abmelden dich auch dort ab.
- **Abmelden mit wartenden Scans:** Docs fragt vorher – jetzt senden, für dich behalten (sie gehen erst hoch, wenn du dich wieder anmeldest, nie unter einem anderen Konto) oder löschen. Das Gerät vergisst außerdem deinen Einwurf-Link und den angefangenen Scan.
- **Vergessen:** ein Administrator wählt bei der Person unter [Administration › Personen](/admin/people) **Passwort zurücksetzen** und bestätigt mit dem eigenen Passwort. Docs zeigt einmal ein **Einmalpasswort** – persönlich weitergeben. Die Sitzungen der Person enden; bei der nächsten Anmeldung setzt sie zuerst ein neues Passwort.
- **Kein Administrator kommt mehr hinein:** auf dem Server \`docker compose exec docs python -m app.auth set-password <login>\`.
- Ein Zurücksetzen per Mail gibt es nicht.

## Administration

Administratoren haben einen eigenen Menüpunkt **Administration** (neben den Einstellungen, am Telefon unter *Mehr*): [Personen](/admin/people) (anlegen, Administrator, aktiv, Passwort zurücksetzen), [KI](/admin/ai), [Sicherung](/admin/backup), [Import](/admin/import), [Quarantäne](/admin/quarantine), [Apps](/admin/apps), [Bankleitzahlen](/admin/bank-codes) und [Sprachen der Texterkennung](/admin/ocr-languages). Sie bekommen die Meldungen zu Sicherung und Integrität. Mindestens ein aktiver Administrator bleibt immer.

Bei mehr als einer Person legen nur Administratoren gemeinsame **Schlagworte, Kommunikationspartner, Dokumentarten und Abläufe** an, ändern und löschen sie; alle nutzen sie. Das Protokoll zeigt jeder Person nur Einträge zu Dokumenten und Bereichen, die sie lesen darf.

## Gruppen

Gruppen machen Zugriffe bei vielen Personen leichter zu organisieren: Unter [Administration › Personen](/admin/people) › **Gruppen** legt ein Administrator eine Gruppe an (Name, Beschreibung), nimmt Personen auf oder heraus und gibt der Gruppe **Lese-** oder **Schreibrecht** auf Entitäten. Jedes Mitglied bekommt diesen Zugriff; hat jemand zusätzlich ein eigenes Recht, zählt das höhere. Wer aus einer Gruppe genommen wird (oder wenn die Gruppe gelöscht wird), verliert den Zugriff sofort – Listen, Suche, Fragen, Zahlen, Export und der Agent folgen sofort.

- Einen **persönlichen Bereich** gibt nur sein Eigentümer für eine Gruppe frei: [Einstellungen › Allgemein](/settings) › der Bereich › *Für eine Gruppe freigeben*.
- **Anmeldedienst davor:** Mit \`DOCS_AUTH_PROXY=external\` (z. B. Authentik) kann eine Gruppe *Mitglieder vom Anmeldedienst übernehmen*: wer dort in der gleichnamigen Gruppe ist, ist in Docs Mitglied, geprüft bei jeder Anmeldung. Mit \`authelia\` ist Docs maßgeblich und schreibt die Gruppennamen in Authelias Benutzerdatei (nutzbar in Authelias Zugriffsregeln).
- **OpenID Connect:** Mit \`DOCS_OIDC_ISSUER\` können Gruppen ihre Mitglieder ebenso von dort übernehmen; wer in der Administratorgruppe (\`docs-admins\`) ist, wird Administrator. Beides wird bei jeder Anmeldung geprüft.
- **Rechte enden sofort:** eine Person aus einer Gruppe, eine Gruppe aus einem Bereich oder ein Mitglied aus einem Bereich zu nehmen wirkt sofort; *Rückgängig* gibt das Recht zurück.
- **Grenze mit Anmeldedienst davor:** Nach *Überall abmelden* oder einem Zurücksetzen des Passworts lehnt Docs die Sitzungen des Dienstes ab, die es schon gesehen hat. Eine Sitzung, die Docs nie gesehen hat (beim Dienst angemeldet, Docs noch nicht geöffnet), bleibt gültig, bis sie beim Dienst abläuft (Authelia: \`session.expiration\` und \`inactivity\`).
`,"./de/reach.md":"# Von außen erreichbar\n\n![Zugriffswege: Ports und Adressen, Reverse Proxy, Anmeldedienst, Docs, Dienste, Cloud-Dienste](/help/architecture.png)\n\nGrundsatz: **so wenig wie möglich offen.** Jeder Port wird nur auf der Adresse veröffentlicht, die in der `.env` dafür steht. Docker geht an der Firewall des Rechners vorbei (ufw-Regeln greifen nicht), deshalb ist diese Adresse die eigentliche Grenze – für die App nie `0.0.0.0`.\n\n| Variante | Offen nach außen | Unterwegs |\n|---|---|---|\n| `single.env` | nichts | – |\n| `team-lan.env` | nichts | VPN |\n| `team-full.env` | 443 Einwurf, 25 Mail | VPN; Scans, Mail |\n| `exposed-caddy.env` | 443 App mit Authelia | überall |\n| `exposed-npm.env` | 443 App mit Authelia | überall |\n\n## Wie die Teile zusammenhängen\n\nDas Bild oben, von außen nach innen:\n\n- **Ports:** Jeder hat seine eigene Adresse in der `.env`: 443 (und 80) für die öffentlichen Seiten des Proxys, 8443 für die Heimnetz-Seite auf der LAN-Adresse, 25 für den Mail-Empfänger. Der eigene Port der App (8090) und der Einwurf-Port (8091) bleiben auf `127.0.0.1`.\n- **Reverse Proxy:** Caddy oder Nginx Proxy Manager nimmt https an und reicht an Docs weiter – für die öffentliche App erst, wenn Authelia ja gesagt hat, zusammen mit dem gemeinsamen Geheimnis `DOCS_PROXY_SECRET`.\n- **Docs** liefert die App, die API, MCP für KI-Werkzeuge und die Uploads der Desktop-App. Einwurf-Port und Mail-Empfänger haben kein Netz zu Docs: Sie geben Dateien über einen Unix-Socket ab, der nur Einwürfe annimmt. Der Agent-Container erreicht Docs genauso, über einen eigenen Socket und mit einem kurzlebigen Schlüssel.\n- **Innen:** Sandbox, Virenscanner und KI-Leser sitzen in einem Netz ohne Internet; nur Docs erreicht die Datenbank. Dienste außerhalb deines Netzes (KI-Anbieter, Microsoft 365, WebDAV, Postfächer) werden nur benutzt, wo du sie einrichtest.\n- Jeder Schalter ist eine Zeile in der `.env`; die vollständige Liste steht in `.env.example` und im README.\n\n## Im Heimnetz (Caddy)\n\nDocs meldet nur über **https** an; über reines http zum Server antwortet es „https erforderlich“. Caddy (Profil `caddy`) gibt dem Heimnetz eine eigene Adresse:\n\n1. In der `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` und `DOCS_LAN_BIND=` die Adresse dieses Rechners im Heimnetz (`hostname -I`, z. B. `192.168.178.20`).\n2. Im DNS des Routers (oder in der hosts-Datei jedes Geräts): `docs.home.arpa` → diese Adresse.\n3. `https://docs.home.arpa:8443` öffnen. Das Zertifikat stammt von Caddys eigener Zertifizierungsstelle; ihr Stammzertifikat einmal auf jedem Gerät installieren. Holen mit `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Einstellungen › Sicherheit › Zertifikat installieren › CA-Zertifikat*; iPhone: Datei öffnen, Profil installieren, dann unter *Allgemein › Info › Zertifikatsvertrauenseinstellungen* einschalten; Windows und macOS: als vertrauenswürdige Stammzertifizierungsstelle importieren.\n\nDiese Seite hat einen eigenen Port (8443), der nur auf der LAN-Adresse veröffentlicht wird. Sie verlässt sich nicht auf die Adresse des Aufrufers: hinter rootless Docker, Docker Desktop, Podman oder IPv6 kann jede Verbindung so aussehen, als käme sie aus dem Heimnetz.\n\nNur in einem Netz, dem du ganz vertraust: `DOCS_INSECURE_COOKIE=1` erlaubt die Anmeldung über reines `http://<rechner>:8090` – Passwort und Sitzung sind dann unterwegs lesbar.\n\n## Unterwegs mit VPN\n\nDas VPN richtest du selbst ein, Docs braucht dafür nichts:\n\n- **Fritzbox / Router mit WireGuard:** in der Fritzbox „VPN (WireGuard)“, Telefon per QR-Code verbinden. Das Telefon kann das VPN automatisch einschalten, sobald es nicht im WLAN ist.\n- **Tailscale oder Headscale:** auf Telefon und Docker-Rechner. Die Heimnetz-Seite lauscht nur auf der LAN-Adresse: den Rechner das Heimnetz als Subnetz-Route anbieten lassen oder `DOCS_LAN_BIND` auf seine Tailscale-Adresse setzen.\n\nIst Docs nicht erreichbar (VPN aus, kein Netz), öffnet die App trotzdem und fragt nach dem VPN. Scans warten auf dem Gerät; ist der Einwurf öffentlich (`DOCS_INTAKE_URL`), versucht die App sie auch über deinen persönlichen Einwurf-Link, und der Hinweis sagt erst dann, dass sie dort ankommen, wenn einer angekommen ist.\n\n## Nur den Einwurf öffentlich\n\nDer Einwurf-Port nimmt Scans und Dateien mit persönlichem Code an und zeigt nichts:\n\n1. In der `.env`: Profile `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.deine-domain.de`, `DOCS_INBOX_TOKEN=` (lang, zufällig), `DOCS_INTAKE_URL=https://in.deine-domain.de`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Im DNS: `in.deine-domain.de` → deine öffentliche Adresse; im Router Ports 80 und 443 an den Docker-Rechner.\n3. Caddy holt das Zertifikat selbst. Deinen persönlichen Link findest du unter [Einstellungen › Quellen](/settings/sources).\n\nDer Einwurf-Port selbst bleibt auf `127.0.0.1` (`DOCS_INTAKE_BIND`); nur Caddy erreicht ihn. Er steht nie hinter dem Anmeldedienst – der persönliche Code ist der Schlüssel.\n\n## Die ganze App im Internet (Authelia)\n\nNur mit einem Anmeldedienst davor: **Authelia** (Profil `authelia`) verlangt Passwort **und** zweiten Faktor (Authenticator-App oder Passkey), bevor irgendetwas von Docs erreichbar ist. Zuhause bleibt die Anmeldekarte von Docs – dasselbe Konto, dasselbe Passwort.\n\n1. Ausgangspunkt `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, die Hosts `DOCS_APP_HOST` (die App) und `DOCS_AUTH_HOST` (Authelias Seite) unter einer Domain `DOCS_AUTH_DOMAIN`, dazu `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS für beide Hosts → deine öffentliche Adresse; im Router Ports 80 und 443 an den Rechner. Dann `docker compose up -d`; Authelias Schlüssel entstehen von selbst.\n3. Die Adresse der App öffnen, auf Authelias Seite als Administrator anmelden und den zweiten Faktor einrichten. Authelia schickt einen Bestätigungscode: per Mail, wenn `DOCS_AUTH_SMTP_*` gesetzt ist, sonst in eine Datei – den allerersten liest du auf dem Server mit `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nOhne Anmeldedienst (`DOCS_FORWARD_AUTH=off`) lehnt die öffentliche Seite jede Anfrage ab. Tunnel über fremde Dienste (z. B. Cloudflare) sind nicht vorgesehen: sie brechen die Verschlüsselung auf.\n\n**Zwei Dinge schützen den Zugang:**\n\n- `DOCS_PROXY_SECRET` (erzeugen mit `openssl rand -hex 32`): Nur der Anmeldeschritt von Caddy oder NPM schickt es an Docs, und Docs übernimmt eine Person vom Proxy nur zusammen damit. Ein Proxy-Host ohne den Authelia-Schnipsel zeigt dann die Login-Karte, statt jemandes Konto herauszugeben. Ohne das Geheimnis startet Docs in diesem Aufbau nicht.\n- Eine eigene Domain für Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` mit dem Portal unter `auth.docs.example.com`. Jede Seite unter der Cookie-Domain bekommt Authelias Anmelde-Cookie – also nicht `example.com`, wenn dort noch anderes läuft.\n\n**Wie lange eine Anmeldung gilt:** `DOCS_AUTH_INACTIVITY` (Standard 1h ohne Anfrage), `DOCS_AUTH_EXPIRATION` (höchstens 12h), `DOCS_AUTH_REMEMBER_ME` (3d mit „angemeldet bleiben“; `-1` schaltet es ab). Ist eine Anmeldung abgelaufen, geht die installierte App von selbst auf Authelias Seite und kehrt danach auf die Seite zurück, auf der sie war.\n\n**Links mit eigenem Schlüssel:** Das Kalender-Abo (`/calendar/…`) und die Knöpfe in Erinnerungen (`/act/…`) kommen an Authelia vorbei, damit der Kalender am Telefon die Fristen auch von unterwegs abrufen kann. Docs signiert diese Links, und sie laufen ab; wer einen hat, kann ihn benutzen – den Kalender-Link unter [Einstellungen › Erinnerungen](/settings/reminders) erneuern, wenn er in falsche Hände geraten ist. Einige Wochen bevor der Kalender-Link endet, erinnert Docs daran.\n\n## Personen mit Authelia\n\nNiemand bearbeitet Dateien: Docs verwaltet die Personen und schreibt Authelias Benutzerliste selbst.\n\n- **Erster Administrator:** aus der `.env` beim ersten Start.\n- **Anlegen, abschalten, zum Administrator machen:** [Administration › Personen](/admin/people), wie immer. Abgeschaltet heißt: keine Anmeldung mehr, weder an der Anmeldekarte noch über Authelia; offene Sitzungen enden.\n- **Passwort:** ein Passwort für beide Wege. Eine Änderung oder ein Zurücksetzen durch einen Administrator (Einmalpasswort) gilt für beide zugleich.\n- **Zweiter Faktor:** jede Person richtet ihn auf Authelias Seite ein (Link unter [Einstellungen › Allgemein](/settings)). Ohne Mail finden Administratoren die Codes unter Administration › Personen › **Anmelde-Nachrichten** und geben sie persönlich weiter.\n- **In Docs:** Bereiche, Entitäten, Mitgliedschaften, Administratoren. **Bei Authelia:** der zweite Faktor und die Anmeldung von außen.\n- **Mail-Adresse:** für jede Person nötig, weil Authelia die Codes für den zweiten Faktor dorthin schickt.\n- **Zurücksetzen, Abschalten, „Überall abmelden“:** Docs beendet auch die Authelia-Sitzungen, die es gesehen hat. Grenze: Authelia sagt Docs nicht, wann sich eine Sitzung angemeldet hat; Docs richtet sich danach, wann es sie zuerst gesehen hat. Eine Sitzung, die vorher nie bei Docs war, und ihre Nutzung bei anderen Seiten unter derselben Cookie-Domain gelten, bis Authelia sie beendet – „angemeldet bleiben“ also kurz halten.\n- **Andere Dienste:** Authentik (wie in der Werkbank) mit `DOCS_AUTH_PROXY=external` und `DOCS_FORWARD_AUTH=authentik` – dann werden die Personen in Authentik verwaltet, und Docs übernimmt jede Person bei ihrem ersten Besuch. Ein Benutzerverzeichnis mit Weboberfläche wie LLDAP (eigener Container) kann hinter Authelia oder Authentik stehen.\n\n## Nginx Proxy Manager\n\nProfil `npm` (Vorlage `exposed-npm.env`), Verwaltung im Browser unter `http://127.0.0.1:81` auf dem Rechner (von anderswo: `ssh -L 81:127.0.0.1:81 <rechner>`). Die erste Anmeldung `admin@example.com` / `changeme` ist öffentlich bekannt – E-Mail und Passwort sofort ändern. Dann drei Proxy Hosts, jeweils mit „Request a new SSL Certificate“, „Force SSL“ und „HSTS“, und unter *Advanced* der Text der Datei aus dem Ordner `npm/`:\n\n| Host | Weiter an | Advanced |\n|---|---|---|\n| App | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| Einwurf | `intake`, 8091 | `intake-advanced.conf` |\n\nDer Konfigurator auf der Homepage gibt diese Proxy Hosts mit deinen Namen aus, den Text für *Advanced* fertig zum Kopieren.\n\n`docs-advanced.conf` schickt auch `DOCS_PROXY_SECRET` mit (`authelia-init` schreibt es für NPM aus der `.env`). Auf jedem Proxy-Host zu `docs`, der über Authelia läuft, verwenden; ein Host ohne ihn kann keine Person nennen.\n\nNPM bedient jeden Host auf seinem öffentlichen Port 443; ein Heimnetz-Host dort wäre also auch aus dem Internet erreichbar. Zuhause die Authelia-Adresse nutzen oder Caddy nehmen, das das Heimnetz auf einem eigenen Port bedient.\n\n## Teilen vom Telefon\n\nAndroid: die installierte App und die installierte Einwurf-App stehen im Teilen-Menü (Chrome, Edge, Samsung Internet; nicht Firefox); Geteiltes wartet auf dem Telefon, bis Docs oder der Einwurf-Port erreichbar ist. iPhone: ein Kurzbefehl, den jede Person einmal mit dem eigenen Einwurf-Link baut – er braucht nur den Einwurf-Port, kein VPN. Schritt für Schritt: [Scannen mit Telefon und PC › Teilen vom Telefon](/help/scan#teilen-vom-telefon).\n","./de/reminders.md":`# Erinnerungen

Unter [Einstellungen › Erinnerungen](/settings/reminders) legst du fest, wo dich Erinnerungen erreichen: E-Mail, Push aufs Telefon, Telegram, WhatsApp, ntfy, Webhook. Dazu ein **Kalender-Abo** für das Telefon mit allen offenen Fälligkeiten.

- Bei Telegram, WhatsApp, ntfy und Webhook gehen Nachrichten über fremde Server; ab Werk deshalb **kurz** (ohne Titel, Betrag, Namen).
- Wer eine Erinnerung bekommt, steht in ihrem Feld **An** (siehe unten); jede Person bekommt sie über ihre eigenen Kanäle, in der Sprache, in der sie Docs nutzt (unter Einstellungen › Allgemein gewählt; bis dahin die Sprache der Installation, \`DOCS_LANGUAGE\`).
- Eine fehlgeschlagene geplante Sicherung erreicht auf diesem Weg auch die Administratoren.
- Die Kalender-Adresse ist der Schlüssel zu diesen Terminen: für dich behalten. Sie gilt ein Jahr (die Seite zeigt, bis wann); **Neue Kalender-Adresse** erzeugt jederzeit eine neue, die alte gilt dann sofort nicht mehr.

## Telegram: deine Chat-ID

Telegram steht zur Wahl, sobald die Administration einen Bot angelegt (in Telegram mit [@BotFather](https://t.me/BotFather)) und sein Token als \`DOCS_TELEGRAM_TOKEN\` gesetzt hat. Die **Chat-ID** sagt dem Bot, wem er schreibt:

1. Öffne den Bot in Telegram (seinen Namen nennt dir die Administration) und schick ihm **/start**. Ein Bot darf nur Menschen schreiben, die ihm zuerst geschrieben haben.
2. Finde deine Chat-ID, eine Zahl wie \`123456789\`. Die Administration sieht sie nach deinem /start unter \`https://api.telegram.org/bot<token>/getUpdates\` (\`"chat":{"id":…}\`). Alternativ antwortet ein Bot wie @userinfobot damit – das ist ein fremder Dienst, er erfährt also dein Telegram-Konto.
3. Trag die Zahl unter [Einstellungen › Erinnerungen](/settings/reminders) › Telegram ein und drück **Testen**.

Für eine Gruppe: Füge den Bot der Gruppe hinzu, schreib dort etwas und nimm die ID der Gruppe (sie beginnt mit einem Minus, z. B. \`-100123456789\`).

## Erinnerungen an einem Dokument

An jedem Dokument setzt **Erinnern** eine Erinnerung für einen Tag: mit einer kurzen Nachricht und dem Feld **An**. Docs schickt sie an diesem Tag ab 8 Uhr. Eine Antwort auf ein Schreiben kann ihre eigene Erinnerung an die Frist mitbringen.

## An: wen eine Erinnerung erreicht

Das Feld **An** gibt es bei Erinnerungen an einem Dokument und beim Schritt „Erinnern“ in Abläufen.

- **Personen:** du und die Personen, mit denen du einen Bereich teilst (Administratoren: alle).
- **Ein Bereich:** entweder *alle mit Leserecht* oder *nur mit Schreibrecht*.
- **Eine Gruppe:** ihre Mitglieder.
- **Bereich des Dokuments** (Abläufe): die Personen des Bereichs, in dem das Dokument liegt.
- Leer: wer es angelegt hat. Mitgelieferte Abläufe gehen wie bisher an alle mit Schreibrecht im Bereich.

Docs ermittelt erst beim Senden, wer das ist: Wer bis dahin eine Gruppe oder einen Bereich verlassen hat, bekommt nichts, wer dazugekommen ist, bekommt sie. Wer doppelt genannt ist (direkt und über eine Gruppe), bekommt sie einmal. Über ein Dokument erfahren nur Personen, die es lesen dürfen; eine Person ohne Leserecht wird schon beim Speichern abgelehnt. Andere erinnern darf, wer im Bereich des Dokuments schreiben darf; sich selbst erinnern genügt Leserecht. Agenten schlagen Erinnerungen nur vor.

## Fristen und Termine aus dem Text

Neben der Fälligkeit liest Docs **Kündigungsfristen**, **Widerspruchsfristen**, **Ablaufdaten** (Ausweis, Garantie, Vertragsende) und **Termine** mit Uhrzeit aus dem Text eines Dokuments, nach Regeln („gültig bis“, „Kündigungsfrist: bis zum“, „Termin am … um 10:30 Uhr“, „innerhalb eines Monats nach Bekanntgabe“ vom Datum des Schreibens an gerechnet). Sie stehen auf der Dokumentseite und in den Details des Stapels mit ✓ gefunden oder ? prüfen.

- **Erinnerung anlegen** legt eine Erinnerung einige Tage vorher an (zwei Wochen vor einer Kündigungsfrist, einen Monat vor einem Ablauf, eine Woche vor einer Widerspruchsfrist, einen Tag vor einem Termin), an die Personen unter **An**; dann steht sie auch im Kalender-Abo. × verwirft einen Eintrag; er kommt beim erneuten Lesen nicht wieder.
- **Neu suchen** liest den Text noch einmal; **mit KI** fragt auch das Sprachmodell (seine Funde sind mit ✦ markiert und meist zu prüfen).
- Vorhandene Dokumente: **Jetzt suchen** unter [Einstellungen › Erinnerungen](/settings/reminders) sieht alle im Hintergrund durch, nach Regeln, auf Wunsch auch mit KI (eine Anfrage je Dokument).
`,"./de/scan.md":`# Scannen mit Telefon und PC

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

Docs nimmt jede Dateiart, die es ablegt: PDF, Bilder (auch HEIC), Office- und OpenDocument-Dateien, Text, CSV, Mails (\`.eml\`, \`.msg\`), ZIP und CAD-Dateien. Programme und Skripte werden nicht angeboten. Jede Datei wird ein eigenes Dokument und durchläuft dieselben Prüfungen wie beim Hochladen (Virenscan, Sandbox, Quarantäne). Den Text von PDFs, Bildern, Mails und Office-Dateien liest Docs selbst; ein PDF mit Passwort wartet, bis du es einmal öffnest (siehe [Suchen, Filtern, Fragen](/help/documents)).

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

**Was der Kurzbefehl sendet:** \`POST\` an deinen Einwurf-Link \`https://<Einwurf-Adresse>/i/<dein Code>\` (genau der Link, ohne Zusatz), Anfragetext *Formular* (multipart), Feld \`files\` vom Typ *Datei*. Docs antwortet mit \`{"accepted": 1, "errors": []}\`; eine nicht angenommene Datei steht unter \`errors\` mit \`status\` und \`message\` (\`202\` = in der Quarantäne festgehalten, \`409\` = schon abgelegt, \`422\` = abgelehnt, z. B. ein Programm). Je Anfrage höchstens 20 Dateien und 100 MB je Datei (vom Administrator einstellbar: \`DOCS_INTAKE_MAX_FILES\`, \`DOCS_MAX_UPLOAD_MB\`), etwa 30 Anfragen pro Minute (\`DOCS_INTAKE_PER_MINUTE\`).

1. In Docs [Einstellungen › Quellen](/settings/sources) öffnen und deinen **Einwurf-Link** kopieren (Feld *Einwurf-Link*). Gibt es keinen Link, hat der Administrator den Einwurf-Port nicht öffentlich gemacht (\`DOCS_INTAKE_URL\`, siehe [Von außen erreichbar](/help/reach)).
2. Die App *Kurzbefehle* öffnen, Reiter *Kurzbefehle*, **+** tippen (neuer Kurzbefehl) und ihn „An Docs senden“ nennen.
3. Unten das **ⓘ** (Details) tippen und **„Im Share-Sheet anzeigen“** einschalten. Oben beginnt der Kurzbefehl jetzt mit dem Eingabe-Block (englisch "Receive … input from Share Sheet"): die Arten antippen und nur **Bilder**, **PDFs** und **Dateien** eingeschaltet lassen. Für den Fall ohne Eingabe (englisch "If there's no input") **Stoppen** wählen ("Stop and Respond").
4. Die Aktion **„Text“** hinzufügen und deinen Einwurf-Link hineinkopieren, z. B. \`https://in.example.com/i/AbCdEf…\`.
5. Die Aktion **„Mit jedem wiederholen“** ("Repeat with Each") hinzufügen und als Eingabe **Kurzbefehleingabe** wählen. So geht jede geteilte Datei in einer eigenen Anfrage – eine Datei und viele funktionieren gleich.
6. Innerhalb der Wiederholung **„Inhalte von URL abrufen“** ("Get Contents of URL") hinzufügen: als URL die Variable **Text** (aus Schritt 4) wählen. Den Pfeil tippen (mehr anzeigen): **Methode** *POST*, **Anfragetext** ("Request Body") *Formular* ("Form"), neues Feld hinzufügen › **Datei** ("File"), Schlüssel \`files\`, Wert die Variable **Wiederholungsobjekt** ("Repeat Item").
7. Wahlweise nach der Wiederholung: **„Mitteilung anzeigen“** ("Show Notification") mit der Variable **Wiederholungsergebnisse** ("Repeat Results") – sie zeigt die Antwort von Docs zu jeder Datei (\`"accepted":1\` = angekommen).
8. **Ausprobieren:** in der App *Dateien* ein kleines PDF teilen › *An Docs senden*. Die Mitteilung zeigt \`"accepted":1\`, und das Dokument liegt auf deinem [Stapel](/). Beim ersten Mal fragt iOS, ob der Kurzbefehl deine Einwurf-Adresse erreichen darf: erlauben.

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

Mit **Persönliche Einwurf-Ordner** (Administratoren, [Einstellungen › Quellen](/settings/sources)) legt Docs \`/consume/personal/<login>/\` für jede aktive Person an. Was dort landet – z. B. von einem Scanner-Profil „Scan an Anna“ –, kommt in den persönlichen Bereich dieser Person; Unterordner werden Schlagworte (\`Steuer/2026/beleg.pdf\` bekommt *Steuer* und *2026*). Deinen Ordner zeigt [Einstellungen › Allgemein](/settings). Verknüpfungen im Ordner werden abgelehnt, der Pfad ist nicht wählbar, und der Ordner einer gesperrten Person wird nicht gelesen.

## Wie Docs den Empfänger liest

- Es zählt nur das **Anschriftfeld des Empfängers**: die Zeilen direkt über seiner Postleitzahl-Zeile (das Adressfenster). Briefkopf und Rücksendezeile des Absenders und der Brieftext entscheiden nie.
- Ein Name im Text („Ihr Hausarzt Bob Meier wird informiert“) macht diese Person höchstens zum Kandidaten.
- Eine gelernte Schreibweise entscheidet erst nach **zwei gleichen Zuordnungen** allein; vorher ist sie der erste Vorschlag. *Falscher Empfänger* verlernt sie.
- Alles Gelernte steht unter [Einstellungen › Gelerntes](/settings/learned) und lässt sich dort löschen.
- Sehen **alle Mitglieder** den gemeinsamen Eingang, kann jede Person jedes Dokument dort jedem zuordnen, auch sich selbst – nur wählen, wo das in Ordnung ist.
- \`DOCS_CONSUME_DISPLAY\` (z. B. \`\\\\nas\\scan\`) zeigt die persönlichen Einwurf-Ordner so, wie man sie im Netz kennt.

## Einwurf per WebDAV

Ein Ordner für Scanner, die nur WebDAV können, Telefon-Apps und Dateimanager: Einschalten unter [Einstellungen › Quellen](/settings/sources) (*App-Passwort erstellen*); dort stehen die Adresse, dein Benutzername und das App-Passwort.

- **Windows:** Explorer › Dieser PC › *Netzlaufwerk verbinden* › die Adresse (\`https://…/dav/\`, nur https). Windows kopiert Dateien bis 50 MB, sofern die Grenze seines WebClient-Dienstes nicht angehoben ist; Microsoft entwickelt diesen Dienst nicht mehr weiter.
- **macOS:** Finder › Gehe zu › *Mit Server verbinden* (⌘K) › die Adresse. **Linux:** Dateien › *Andere Orte* › \`davs://…/dav/\`. **Scanner und Telefon-Apps:** WebDAV mit Adresse, Benutzername und App-Passwort.
- Jede kopierte Datei geht durch den normalen Einwurf in deinen persönlichen Bereich: geprüft, verdächtige in die Quarantäne, gelesen; Unterordner werden Schlagworte, oder was *Ordnerebenen* sagt (wie beim Ordner-Skript: \`korrespondent,feld:Jahr\`).
- Der Ordner zeigt nie dein Archiv: nur die Ordner, die du angelegt hast, und was du in den letzten 10 Minuten hineinkopiert hast und noch auf dem Stapel liegt. Löschst du so eine Datei dort, kommt das Dokument in den Papierkorb; öffnen oder herauskopieren lässt sich nichts.
- **Neues App-Passwort** beendet das alte sofort; *Ausschalten* beendet den Ordner. Nach 10 falschen Passwörtern wartet eine Adresse 10 Minuten.
`,"./de/security.md":`# Sicherheit

## Dateien von außen

- **Prüfung beim Eingang:** der Inhalt muss zum Dateinamen passen; PDFs mit JavaScript, Aktionen beim Öffnen, eingebetteten Dateien oder Formularen, die Daten senden, Office-Dateien mit Makros und Archive mit Programmen kommen in die Quarantäne statt auf den Stapel.
- **Sandbox (optional):** prüft und liest jede Datei von außen in einem eigenen Container ohne Internet, ohne Datenbank und Speicher. Antwortet sie nicht, kommt die Datei in die Quarantäne.
- **Webseiten (optionale PDF-Umwandlung):** Docs öffnet eine HTML-Datei nie selbst in einem Browser. Mit der Umwandlung (Gotenberg, eigener Container ohne Internet) wird die Seite ohne JavaScript und ohne Nachladen von außen zu einem PDF; das PDF wird wie eine neue Datei geprüft. Ohne sie, oder wenn sie scheitert, kommt die Seite in die Quarantäne.
- **Ohne Sandbox:** Docs liest jede Datei in einem eigenen Kindprozess mit den Grenzen der Sandbox für Speicher und Zeit; eine Datei, die an eine Grenze stößt, wird ohne Text und mit einem Hinweis abgelegt. Nur unter Windows liest Docs im eigenen Prozess.
- **Quarantäne:** Dateien, die gefährlich aussehen oder nicht geprüft werden konnten, werden beiseitegelegt statt abgelegt. Administratoren sehen sie unter [Administration › Quarantäne](/admin/quarantine) mit Grund und Herkunft und **geben sie frei** (sie werden ein Dokument auf dem Stapel) oder **verwerfen** sie. Ein KI-Agent darf eine Freigabe nur vorschlagen; eine Person bestätigt sie unter [Aufgaben](/tasks). Dateien des ERP erscheinen dort nur als „Datei des ERP“: Administratoren dürfen sie verwerfen, freigeben kann sie nur das ERP.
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

- Drei große Knöpfe unter dem Dokument: **Ablegen** übernimmt die sicher gefundenen Vorschläge und legt ab, **Später** legt das Dokument nach hinten, **Papierkorb** wirft es in den Papierkorb. Das nächste Dokument ist sofort da.
- Jede Entscheidung lässt sich rückgängig machen: der Pfeil **Rückgängig** in der Meldung, **Z** oder Strg/⌘+Z; das Dokument liegt dann wieder oben. **Später** ändert nichts am Dokument und meldet sich deshalb nicht.
- Beim Ablegen werden nur sicher gefundene Angaben übernommen; Vorschläge mit „bitte prüfen“ bleiben offen, bis du sie übernimmst.
- **Datum:** Das Datum des Briefs ist das nach dem Ort („Berlin, den 3. März 2025“), nach „Datum:“ oder allein im Kopf – nicht eine Fälligkeit, ein Zeitraum, ein Geburtsdatum oder „Ihr Schreiben vom …“. Monatsnamen werden in allen sieben Sprachen gelesen, chinesische und japanische Daten auch. Ein Datum wie 03/04/2025 wird in der Reihenfolge deines Landes gelesen ([Einstellungen › Allgemein](/settings) › Land: in den USA der Monat zuerst, in den meisten Ländern Europas der Tag); solange dort kein Land gewählt ist, steht bei einem solchen Datum „bitte prüfen“.
- **Wischen am Handy** blättert durch den Stapel und entscheidet nichts: nach links kommt das nächste Dokument, nach rechts das vorige, vom ersten aus das zuletzt gescannte. Eine Animation gibt es nicht: Die Karte bewegt sich nicht unter dem Finger, und der Bildschirm scrollt nicht. Beim ersten Mal sagt ein kurzer Hinweis über den Knöpfen, was zu tun ist (× schließt ihn).
- Mit der Tastatur (Karte oder Seite hat den Fokus, nicht beim Tippen in einem Feld): **→** oder **↵** legt ab, **←** später, **Entf** Papierkorb, die Ziffern **1–9** übernehmen einzelne Schlagwort-Vorschläge.

## Warum diese Vorschläge?

Unter den Vorschlägen nennt *Warum diese Vorschläge?* für jeden, woher er kommt: seine **Zuordnungsregel**, sein **Name** im Text oder die **Wörter, die Docs in diesem Bereich gelernt hat** – mit *Anzeigen*, das den Eintrag unter [Einstellungen › Gelerntes](/settings/learned) öffnet, wo du ihn löschen kannst. Siehe [Was Docs gelernt hat](/help/learned).

## Angaben und Schlagworte ändern

Ein Tippen auf eine Angabe (Betrag, Fälligkeit, Art, Partner …) übernimmt den Vorschlag; ein zweites Tippen oder der Stift ✎ öffnet sie zum Bearbeiten. ↵ oder Verlassen des Feldes speichert, Esc bricht ab. Geänderte Werte tragen „✎ von dir“. Der Name eines Schlagworts tut beim Antippen nichts: **×** daneben entfernt es (mit Rückgängig), **+ Schlagwort** oder das Feld *Schlagwort…* fügt eines hinzu.

**Immer eine Kachel:** Kommunikationspartner, Art, Datum und Betrag haben immer eine; ohne Vorschlag ist sie leer und gestrichelt (**+ Partner**), ein Tippen öffnet das Feld – Partner und Art bieten die vorhandenen an, ein neuer Name wird angelegt. Ein Betrag darf seine Währung tragen („120 CHF“). Über den Kacheln verschiebt **Bereich** das Dokument in einen anderen Bereich, in dem du schreiben darfst (nur sichtbar, wenn es mehrere gibt; die Vorschläge werden für diesen Bereich neu berechnet), und **Objekt** ordnet ihm ein Objekt seines Bereichs zu – ein Haus, ein Auto –, indem es das Schlagwort des Objekts setzt (**Kein Objekt** nimmt es wieder ab). Beides mit Rückgängig. Am Telefon steht das im Blatt *Angaben*.

## Große Ansicht

Ein Tippen auf die Seite zeigt das Dokument groß in der App, mit allen Seiten und Zoom; von dort lässt es sich auch in einem neuen Tab öffnen oder herunterladen. Am Handy schaltet der Knopf oben rechts auf der Seite zwischen voller Breite (die Seite lässt sich dann nach oben und unten schieben) und voller Höhe um.

## Gedrehte Seiten und Ähnliches

- **Seite scheint gedreht:** Bevor Docs einen Scan liest, prüft es die Ausrichtung; ist es sicher, liest es die Seite aufrecht und fragt *Drehen* oder *Lassen* (eine Zeile auf der Karte, beides mit Rückgängig). **Seiten** (in den Details) dreht jede Seite von Hand oder teilt das Dokument – die Originaldatei wird nie verändert.
- **Sieht aus wie …:** Ein Dokument, das einem anderen des Bereichs ähnelt (gleicher Absender, Datum und Betrag oder fast gleicher Text), sagt das. *Prüfen* zeigt es: das andere öffnen, **Kein Duplikat** markieren oder dieses in den Papierkorb legen. Docs löscht ein Duplikat nie von selbst.
- **Unvollständiger Scan:** Wurde ein Bündel noch einmal gescannt, weil ein Blatt fehlte, vergleicht Docs die Seiten (Text mit seinen Zahlen, ohne Text das Seitenbild) und sagt es an beiden: „alle Seiten sind auch in … enthalten, dort zusätzlich Seite 3“. *Unvollständigen löschen…* zeigt, was in das vollständige übernommen wird (Tags, Typ, Absender, Felder, ASN, Notiz, Erinnerungen), und fragt, wo beide verschiedene Werte haben; dann kommt das unvollständige in den Papierkorb, mit Rückgängig. **Nicht unvollständig** nimmt den Hinweis weg. Von selbst passiert nichts.

## Am Telefon und in schmalen Fenstern

Die Seite füllt den oberen Teil der Karte; darunter stehen der Titel, eine Zeile mit den Angaben, die hineinpassen (Kommunikationspartner, Datum, Betrag, Typ …), die Schlagworte und die vorgeschlagenen Schlagworte als Chips und die drei Knöpfe. Die Chips füllen die Breite – am Telefon eine Reihe, in einem breiteren Fenster bis zu zwei; **×** entfernt ein Schlagwort, ein Tippen auf einen Vorschlag (**+ Name**, gestrichelt) übernimmt ihn, beides mit Rückgängig; was nicht passt, steht hinter **+N**. Ein Tippen auf die Angaben (**Angaben**), auf **+N** oder auf **+ Schlagwort** öffnet alles in einem Blatt: alle Angaben, alle Schlagworte, die Schlagwort-Vorschläge und warum sie kamen. Lange Titel und Schlagworte enden mit „…“.

Unbekannte Wörter werden nie still angelegt; neue Schlagworte entstehen nur, wenn du sie übernimmst.

**Breite der Seite auf der breiten Karte:** Die Linie zwischen Seite und Feldern ziehen, um die Seite breiter oder schmaler zu machen (← →, wenn die Linie den Fokus hat); ein Doppelklick stellt die automatische Breite wieder her. Der Browser merkt sie sich.
`,"./de/start.md":`# Erste Schritte

Docs ist deine Ablage für Papier und Dateien. Alles Neue landet zuerst auf dem **Stapel**; dort prüfst du die Vorschläge und legst ab. Gefunden wird über **Suche, Schlagworte und Ansichten** – Ordner gibt es nicht.

- **Hineinbringen:** Hochladen-Knopf, Dateien ins Fenster ziehen, scannen mit dem Telefon, Mail an deine Adresse, Postfach, Netzwerkordner oder Import aus Paperless-ngx oder Papra.
- **Ablegen:** auf dem [Stapel](/) Vorschläge übernehmen (Taste ↵) oder korrigieren.
- **Finden:** oben suchen – auch als Frage („Wann endet die Autoversicherung?“) – oder eine Ansicht unter [Dokumente](/documents) öffnen.
- **Erledigen:** [Aufgaben](/tasks) zeigt, was zu tun ist (z. B. unbezahlte Rechnungen mit Fälligkeit).
`,"./de/stats.md":`# Statistik

Die Seite [Statistik](/stats) (Seitenleiste, am Telefon unter *Mehr*) zeigt Zahlen und Diagramme aus deinem Archiv – nur aus den Dokumenten, die du lesen darfst. Jede Kachel, jeder Balken und jeder Monat öffnet die Dokumentliste mit genau diesen Dokumenten.

## Was die Seite zeigt

- **Kacheln:** Dokumente im Zeitraum, fällig in 30 (und 90) Tagen, überfällig und noch *unpaid*, der Stapel mit dem ältesten Dokument, der Speicher der Originale.
- **Dokumente je Monat:** nach Dokumentdatum und nach dem Tag, an dem sie zu Docs kamen; bei mehr als drei Jahren je Jahr. Mit der Maus oder den Pfeiltasten siehst du die Zahlen eines Monats, ein Klick oder die Eingabetaste öffnet seine Dokumente.
- **Nach Art, häufigste Kommunikationspartner, häufigste Schlagworte:** als Balken, der Länge nach geordnet.
- **Beträge je Währung:** Summe je Monat oder Jahr, mit den Gutschriften.
- **Stapel:** wie lange die Dokumente dort schon liegen.
- **Erkennung:** wie oft ein gelernter Vorschlag übernommen statt geändert wurde (siehe [Gelerntes](/help/learned)), und woher der Text kam – Textebene, Texterkennung oder KI-Texterkennung.
- **Als Tabelle:** jedes Diagramm gibt es auch als Tabelle mit Links, für Bildschirmleser und zum Abschreiben.

## Zeitraum und Bereich

Oben wählst du einen **Bereich** (oder alle) und die **Jahre** nach Dokumentdatum; ab Werk das letzte und das laufende Jahr, *Alle Jahre* nimmt alles. Dokumente ohne Datum fallen mit einem Zeitraum heraus, wie im Datumsfilter der Liste. Stapel, Fälligkeiten, Speicher und Erkennung zeigen den Stand von jetzt und hängen nur vom Bereich ab.

## Wie gezählt wird

- Ein übergeordnetes Schlagwort zählt die Dokumente seiner Unterschlagworte mit, jedes Dokument einmal – so wie der Schlagwortfilter der Liste.
- Beträge werden nie über Währungen hinweg addiert. Eine **Gutschrift** zählt negativ, eine **Mahnung** gar nicht (sie wiederholt eine Rechnung), wie bei den Kosten eines Objekts.
- Der Papierkorb und der gemeinsame Eingang zählen nicht mit.
- Bei sehr großen Archiven merkt sich Docs die Zahlen bis zu einer Minute; ein kleines Archiv wird immer frisch gezählt.

## Mehr Farbe

Unter [Einstellungen › Allgemein](/settings) stellst du **Farbe** auf *Farbig* (ab Werk *Dezent*, je Browser): Dokumentarten bekommen eine Farbe, Schlagworte färben ihre Chips, die Icons im Menü werden farbig, Kacheln und Überschriften bekommen einen Farbstreifen, auf dem Stapel sind gefundene Werte grün und zu prüfende gelb hinterlegt. Die Farben kommen aus dem gewählten Farbschema; Text bleibt in der Schriftfarbe, damit er gut lesbar bleibt.
`,"./de/workflows.md":`# Abläufe und Aufgaben

Abläufe sind ein Werkzeugkasten: **Wenn** etwas passiert **und** Bedingungen passen, **dann** laufen Aktionen. Eingestellt unter [Einstellungen › Abläufe](/settings/workflows); mit mehreren Personen ändern Administratoren gemeinsame Abläufe.

- **Auslöser:** Dokument geht ein, wird abgelegt, Schlagwort gesetzt, Datum rückt näher, Rhythmus (täglich, wöchentlich, monatlich), Knopf, ein **Wert ändert sich** (wählbar: Schlagworte, Typ, Korrespondent, Betrag, ein Datum, ein eigenes Feld …; dieselben Werte noch einmal speichern ist keine Änderung, und die eigene Änderung eines Workflows startet ihn nie wieder).
- **Bedingungen:** Typ, Schlagworte, Korrespondent, Betrag, Fälligkeit, Status, Eingangsweg (*Quelle*), **Postfach** (der Name des Postfachs, aus dem eine Mail kam, z. B. *Gesendet*), Text und eigene Felder. Bei *Dokument geht ein* ist der Typ oft nur vorgeschlagen – für „Postfach ist Gesendet und Typ ist Rechnung“ den Auslöser *wird abgelegt* nehmen.
- **Aktionen:** Schlagworte setzen oder entfernen, Feld setzen (z. B. heute, heute+14, Vorschlag), erinnern (mit Feld **An**: Personen, ein Bereich, eine Gruppe oder der Bereich des Dokuments, siehe [Erinnerungen](/help/reminders)), ins Protokoll.
- **Knöpfe** (z. B. „Bezahlt“) erscheinen an jedem Dokument, auf das ihre Bedingungen passen – auch als Link in Erinnerungen.
- Vorlagen ab Werk: *Rechnung erkennen, Erinnern vor Fälligkeit, Bezahlt*, ausgeschaltet *Unbearbeitete Dokumente* und *Papier vernichten*.
- **Auf vorhandene Dokumente anwenden** (an einem gespeicherten Ablauf) führt seine Aktionen an den schon vorhandenen Dokumenten aus, die seine Bedingungen erfüllen: erst eine Vorschau, dann ein Stapel, der sich rückgängig machen lässt; für alte Dokumente gehen keine Nachrichten raus, ein Erinnern-Schritt setzt nur sein Aufgaben-Schlagwort.
`,"./en/ai.md":`# AI and agent (subscription)

Under [Administration › AI](/admin/ai) you choose a service per job: **suggestions, questions, replies to letters, text recognition, semantic search**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service.
- **Agent (subscription):** Claude Code, Codex or OpenCode with your subscription instead of an API key. Install and sign in right in the settings (terminal with a clickable link). The agent gets no shell and no files; with Docs' tools it works as the person asking and sees only what they may see. Deleting, moving, sharing, changing rights and the other tools whose description says “recorded as a proposal” become proposals a person confirms; other changes – a document's fields, text and tags, objects and their costs – are made directly; tools only for people are refused. A subscription is personal.
- **What the agent may and may not do:** it may answer, read page images for text recognition and – with Docs' tools on – search, read and change Docs as the person asking (some changes only as proposals, see above). It may not run commands, read, write or edit files, fetch or search the web, or start sub-agents of its own. Claude Code gets this for every session; for Codex and OpenCode Docs writes fixed settings into their home before every start (changes there are overwritten), keeps Codex read-only and refuses every permission request that is not for Docs' own tools. In the agent container Codex also has a protected policy file that allows nothing but read-only mode. Codex still shows the model its file-edit tool, but every edit needs a permission, which Docs refuses. Where Docs cannot confirm the restriction – a version it has not checked, a tool still offered, an own agent command – Administration › AI shows a warning.
- **Its own container:** with Compose the agent runs in the container \`agent\` (add the profile \`agent\` to \`COMPOSE_PROFILES\`), without Docs' data, database or \`.env\`. Docs starts only the fixed commands there (run, install, sign in, sign out, status); with Docs' tools on, the agent reaches them only with a short-lived token. Without Compose (trying it out, Windows) it runs inside Docs, next to its data – the settings page says so.
- Services outside your network only run after you confirm that document contents go there.

## AI tools on this computer (desktop app)

The desktop app's own Docs brings no AI models: the choices are the outside providers, your own service (an Ollama or LM Studio you run yourself, as *own service*) and the agents with your subscription – the Compose services are not offered there.

With the [desktop app](/help/desktop) in the mode *Only this computer*, local AI tools reach Docs through MCP at \`http://127.0.0.1:<port>/mcp\` with a key. The app shows the address, the key and ready-made settings for Claude Code (\`claude mcp add …\`), Claude Desktop and other MCP clients under *This computer › Connect AI tools*; **Renew token** locks out the old key. This key works **only for AI tools (MCP)** and acts as the first administrator (in the app: you) with the same rights. Tools only for people (passwords and sign-in, devices, imports and restores, settings such as AI, mail-in and the integrity check) are refused. Deleting, moving, merging, sharing, changing rights and the other tools whose description says “recorded as a proposal” become proposals you confirm in Docs; every other change – a document’s fields, text and tags, new tags and names, objects and their costs – is made directly. On a server Docs accepts such a key too when an administrator sets \`DOCS_AI_TOKEN\` (at least 20 characters). It opens nothing else of Docs (the app keeps its own key for the window and the uploads). Keep it like a password.

The agents with your subscription (Claude Code, Codex, OpenCode) run inside Docs in this mode and need **Node.js** on the computer; the app does not bring it. If it is missing, [Administration › AI](/admin/ai) says so – install it from [nodejs.org](https://nodejs.org/).

## Everything over the API and MCP

Every function of Docs is reachable through the API (REST, \`/api/v1\`, described at \`/docs\`) and through MCP (\`/mcp\`) – with the same rights as in the app. AI tools act as the person they work for; deleting and changes that touch rights or other people stay proposals. Only a handful of routes cannot be functions of their own (signing in with the browser cookie, file downloads and uploads as streams, the intake port); the README lists them.

## Skill for AI agents

Docs brings a skill that teaches AI agents to work with it correctly: what they may do and what becomes a proposal, how to search, how to sort documents without teaching Docs wrong things, the costs of objects, bank files, and never adding amounts in different currencies. MCP clients take it from Docs itself – as resources \`docs://skill/…\`, as the prompt \`docs_skill\` (a slash command in many clients) or with the tool \`agent_skill\`; the agent with your subscription has it already. For Claude or Claude Code, download it under [Administration › AI](/admin/ai) (*Download skill*) and add the ZIP as a skill.

## AI at the document

- **Ask:** on a document, **Ask** opens a conversation with the AI about it; in the document list, tick up to 20 documents and choose **Ask about these documents**. Follow-up questions keep the context. The answer cites the passages it uses as [1], [2] (with the page where Docs knows it); a click opens the document. Only documents you may read go to the model; long documents are cut to the passages that fit the question best (the answer says so). The conversation stays in your browser tab, Docs stores none of it.
- **Custom fields:** under [Settings › Filing](/settings/filing) › Custom fields, tick **AI may suggest** on a field and add a hint what to look for if you like. When a document is read, the AI proposes values for the empty fields of its space, checked by type (a choice must be one of its options, a date a date). They show as ✦ suggestions under the field: one click takes one. A value set by you, a workflow, a folder name or a mail marker is never replaced. **Suggest fields** on the document, or as a batch action for many documents, asks again; values you set on other documents of the space serve as examples, so a correction teaches the next proposal.
- **Deadlines:** see [Reminders](/help/reminders); there, **with AI** asks the model too.
- **Hints to the AI:** under [Settings › Filing](/settings/filing) › AI hints, short texts per space and/or document type, e.g. “Invoices of Stadtwerke X are always electricity”. They go into every prompt about such a document (suggestions, fields, deadlines, questions). With several people only administrators change them; agents may only propose a change. They are part of the backup.
- The same rules as everywhere apply: a service outside your network only gets documents once confirmed under [Administration › AI](/admin/ai), and an agent acts with the rights of the person asking.
`,"./en/apps.md":`# Apps

Other apps of the suite store their files in Docs – MiniERP above all (invoices, delivery notes, the documents of articles and projects), and also Vereinsheim or a landlord app. The app keeps a reference and a preview, Docs holds the file (versions, security check, text, retention). Every app connects the same way and stays the owner of its records.

## Service tokens

- An app reaches Docs with a **service token** of its own. It acts as the app, not as a person: it reaches only that app's documents and none of yours, and it cannot change people, settings or rights.
- Administrators create one under [Administration › Apps](/admin/apps): app (for example \`erp\` or \`vereinsheim\`) and a label. The token is shown **once**; give it to the app (for example in its \`.env\`). Docs keeps only a fingerprint of it.
- **Revoke** ends it at once. A token can also come from the server's environment (\`DOCS_APP_TOKENS\`); the page shows which apps have one, never the token. The names \`docs\` and \`system\` are reserved.

## Linking an app

- Who may read an app's documents, the app decides. Docs asks it at its **link**: the app's address and a can-read token the app gives for Docs. Docs sends each app only its own token and asks it only about its own documents.
- **The app registers its link itself**, with its service token: it sends its address and the token to Docs (\`POST /api/v1/apps/links\`), and the administrators are told. That way no Docs administrator can point an app's link at a server of their own. The token is stored encrypted and never shown again; a new address needs the token again. Only when the server sets \`DOCS_APP_LINKS_ADMIN=1\` may administrators set links under [Administration › Apps](/admin/apps) themselves.
- The server can also set it in its environment: \`DOCS_APP_ERP_URL\` and \`DOCS_APP_ERP_CAN_READ_TOKEN\` for the app \`erp\`, the same with the app's name in capitals for any other (\`DOCS_APP_VEREINSHEIM_URL\` …). Such a link is shown on the page but changed only on the server.
- **Test** on an app's card asks the app about a made-up record and says whether it answered as agreed, refused the token or cannot be reached.
- **Remove link** stops asking the app at once: nobody sees its documents in Docs until the link is set again.
- With a link for the ERP, Docs is the ERP's file service: mail comes through the ERP and Docs no longer fetches its own mailboxes. Setting such a link on the page asks first and names the mailboxes; removing it fetches them again. Links of other apps leave Docs' mail alone.
- People, groups and sign-in are not shared through Docs: a common sign-in service (such as Authentik) gives everyone one account for all apps, and each app keeps its own rights.

## Who sees an app's documents

- The app owns its records, so Docs stores no rights on them. When you open an app's document in Docs, **Docs asks the app** whether you may read that record; without an answer within three seconds the answer is no. If the app does not answer, Docs does not ask it again for five seconds – other apps are asked as usual. Otherwise nobody can share an app's space with people or groups, administrators included; the next point is the only exception.
- An app can let Docs give **read access through groups** (Vereinsheim does, the ERP does not). An administrator then opens that app's documents to a group under [Administration › People](/admin/people): its members read **all** documents of the app directly in Docs, without the app being asked, and find them on the left under “Documents: …”. Nobody has this right by default, administrators included; it never changes or deletes anything. Taken away, it ends at once.
- An app's document is **read only** in Docs: it is changed and deleted in the app. Workflows, changes to many documents and AI agents leave it alone.
- App documents are not on your stack or in your lists; you open them from the app. Agents and API clients find them with the list filter \`owner_app\` (for example \`owner_app=erp\`) – with your rights, and only those the app lets you read.
- Without a link (address and token) nobody sees an app's documents in Docs, administrators included, except through a group as above.
- Without sign-in (\`DOCS_AUTH=none\`) Docs never asks an app: the rights of an app's account must not go to whoever reaches Docs. Then only the app itself reads its documents; [Administration › Apps](/admin/apps) says so.
- A document the app deleted is gone for you in Docs too, also in the trash; only the app brings it back.
- Tags, correspondents and types an app sets are shared master data: everyone sees their names, even when they are only on the app's documents (the numbers count only what you may read). Confidential terms do not belong in an app's tags.

## First the file, then the reference

- The app stores the file in Docs first and then its record. When its own step has worked, it **confirms** the file in Docs.
- A file the app does not confirm within 24 hours (\`DOCS_APP_BIND_HOURS\`, the same for every app) goes to the trash, so nothing half-done is left behind. A late confirmation brings it back; a file the app deleted itself stays in the trash.
- New versions of a file are added to the same document; older versions stay unchanged.
- Files the check holds back go to the [quarantine](/admin/quarantine). Administrators see an app's files there only as “file of the app” (for example “file of the ERP”), without name or reference, and may discard them but never release them: the app decides with its token, with a reason that is kept in the history.
- When the integrity check finds the file of an app's document missing or changed, its report names only the app's document (for example “ERP document”) with the id and the kind of record (for example \`purchase_doc\`), never the title. The same holds when a backup set is checked.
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

Everything is under [Administration › Backup](/admin/backup) (administrators).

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

## File encryption

Docs can keep its stored files encrypted on the disk: originals, previews, copies and the quarantine. Everything works as before. New installations have it on; in an existing one an administrator switches it on here. The files that are there are changed over in the background and stay readable meanwhile; switching it off decrypts them again.

- **The key** is \`files.key\` in the data folder, or \`DOCS_FILES_KEY\` in \`.env\`. **Keep a copy somewhere else: without it the files are lost.** Backups do not need it.
- **Not encrypted:** texts, titles and the search index in the database, backups, the export folder, and files waiting in watched folders.
- **It protects** the storage folder on a NAS or another disk, and copies of it, as long as the key is not beside it. Against a stolen computer only an encrypted disk helps.
- **Without Docs** the script \`tools/docs-decrypt.py\` reads the files with the key.

## Export folder

![The export folder in Administration › Backup](/help/export-folder.png)

Besides the backups, Docs can keep an **export folder** up to date by itself (Administration › Backup › Export folder): the originals bit for bit (of each document its newest version: a filled-in form as filled in), named by a pattern such as \`{space}/{year}/{date}_{title}\`, an \`index.html\` to search them offline in any browser, \`index.csv\` and \`docs.json\`. Optional copies in \`archive/\`: documents with turned pages as shown, or a **searchable PDF** of every document – turned as shown, with an invisible text layer on scanned pages (the page pictures stay as they are). It runs every few minutes when something changed and writes only what changed; documents moved to the trash or merged into another one leave it, files you put there yourself stay (except \`index.html\`, \`index.csv\` and \`docs.json\`, which Docs writes). It holds the documents of every space: share it only with people who may see everything. It is no backup: no trash, no past versions, no restore. The folder is set by whoever runs Docs (\`DOCS_EXPORT_DIR\`, in Compose \`./export\`).

## Restoring

- **In the app:** "Restore" next to a set brings back every document that is missing here – same ids, tags, text and trash state. Nothing is overwritten or removed. What a newly started installation already has (built-in tags, document types and object kinds, the first administrator) is matched by name instead of doubled; rows that cannot be restored are listed after the restore.
- **Back to a state completely** (replace everything): stop Docs, empty the data volume, then \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. With SQLite the database copy is used; with PostgreSQL everything is rebuilt from \`docs.json\`. For a differential set name the differential set; its full set must lie next to it.
- **Somewhere else:** \`docs.json\` and \`SPEC.md\` describe everything another program (or an AI) needs to take the documents over.

## What else a set holds

Besides the documents a set holds what Docs learned ([Settings › Learned](/settings/learned): suggestion words per space, shared-inbox recipients, cost categories of objects) and the mail-in lists, so suggestions and the shared inbox work as before after a restore. Sign-ins, agent and device tokens, intake links, calendar feeds and secret mail-in addresses are never restored as valid: everyone signs in again and makes new links. The set is complete also without the database copy (PostgreSQL): every table is in \`data/\`, people sign in with their passwords. Stored passwords of mailboxes, sources and AI stay encrypted with the installation key, which is not in the set – keep it apart; without it they have to be entered again. Documents opened with a password come back with their unlocked copy (no password needed); remembered PDF passwords are in the set only encrypted and work after a restore on another machine only with the same installation key. Web pages and Office files come back with the PDF the renderer made of them, so no renderer is needed after a restore.

## Contracts and accounts removed

Contracts and accounts left Docs (they belong to the ERP). On the first start after that update Docs wrote every contract, value, account, booking, payment link and transfer file it had into \`removed-contracts-accounts-<date>.json\` in its data folder and removed them from the database; statement files stayed documents. Every backup set made since carries that file under \`removed/\`, so the data can be taken over by MiniERP or another program. A restore puts the file back into the data folder, so later sets carry it again; restoring a set made before the update does not import its contracts and accounts but writes their rows into such a file and says so.

## Updates

Before an update changes the database, Docs makes a backup set by itself (\`…_before-update-<from>-to-<to>\`); a new, empty installation needs none. If that backup fails – a full disk, a folder Docs may not write – Docs does not start and says why in its log; an administrator frees space or fixes the folder (or, only with a backup of their own, starts once with \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\`). This page shows the last update and its set. Old names of settings in \`.env\` keep working with a warning in the log. After an update everyone sees **What's new** once.
`,"./en/desktop.md":`# Desktop app

The desktop app for **Windows, Linux and macOS** shows Docs in its own window and adds what a browser cannot: **watched folders**, **Send to › Docs**, the **scanner** and an icon in the **tray**. It works in one of two modes, chosen at the first start:

- **Connect to a Docs server:** Docs runs on a server, a NAS or in your company; the app is a client. Choose this when Docs is already set up somewhere or several people use it.
- **Only this computer:** the app starts its own Docs in the background – no server, no Docker, no sign-in. The documents stay in your user folder. Choose this to try Docs or when only you use it on this PC. See [Move to a server](/help/desktop#move-to-a-server).

![The two modes of the desktop app: connected to a Docs server, or only this computer](/help/desktop-modes.png)

## Profiles

Every account of the computer has its own settings. On a computer shared under one account, add a **profile** per person: each has its own Docs address, its own connection (sign-in) and its own watched folders. Profiles are switched in the window and in the tray; a file of one profile's folder only ever goes to that person's Docs.

Profiles keep sign-ins and folders apart, but they are **not a security boundary**: anyone using this account of the computer can open every profile; give each person their own account where that matters. On macOS 14 and later each profile has its own browser store; on older macOS all profiles share one, so switching the profile signs the other one out in its window. **Removing a profile** deletes its files still waiting in the app (Send to, scans not sent yet) and its sign-in in the window, and ends its key in Docs – later, as soon as Docs can be reached, if it cannot be now.

## Connecting

For a server profile the app opens Docs; sign in as usual. Docs then asks **Connect the desktop app?** and shows a code – the app shows the same one. After **Connect** the app gets its own key: it may **only put files into your personal space** and ask which of its files Docs has already, nothing else (no searching; reading only once you allow *Archive as a drive*, see below). Under [Settings](/settings) › *Desktop app* you see your connected apps and remove one with **Disconnect**; *Sign out everywhere* and a password reset end them too. The key is kept in the system's keychain.

With a sign-in service (Authelia) in front, only the app's upload paths pass it; Docs checks the key itself. With Authentik, add \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\` and \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` as unauthenticated paths.

A key that is not used for a year ends by itself; every upload renews it. Administrators see the desktop apps of every person there and can disconnect any of them. Connecting a profile again ends its old key. An address with \`http://\` outside this computer and your home network is only accepted after a clear warning: documents and the key would cross the network unencrypted – use \`https://\`.

## Watched folders

A profile watches as many folders as you like; it suggests \`Documents/Docs/<name>\`, **Add folder…** adds more. New files in them go to Docs. Each folder has its own **settings**: tags every file gets, a correspondent, a document type, custom fields (\`Name=Value\`) and the **sub-folder levels** – empty, every sub-folder name becomes a tag; otherwise, as with the folder script, e.g. \`korrespondent,feld:Jahr\` makes \`Stadtwerke/2026/invoice.pdf\` a document of the correspondent *Stadtwerke* with the field *Jahr* = 2026.

- **Leave files where they are** (the default for a new folder): the app remembers each file's checksum (SHA-256). A renamed or copied file is not sent again; a file changed in place becomes a **new version** of its document (its tags and values stay).
- **Move to a sub-folder:** a sent file moves to **Gesendet** (or *Sent*, in the language of that moment), keeping its sub-folders; refused files move to **Docs-abgelehnt**. A folder from an older version of the app keeps doing this.
- **Delete:** a sent file is deleted; refused files move to **Docs-abgelehnt**.

**Exclude** takes patterns, one per line: \`*\` and \`?\` within a name, \`**\` across folders; without \`/\` a pattern applies to file and folder names (\`Thumbs.db\`, \`Entwürfe\`), with \`/\` to the path inside the folder (\`Archiv/*.pdf\`). A new folder starts with \`*.tmp\`, \`~$*\`, \`Thumbs.db\`, \`desktop.ini\`, \`.DS_Store\`, \`*.bak\` and \`*.lnk\`; partial downloads and names starting with a dot are always skipped.

A file still being written is taken only when it stopped changing. **Offline** the files simply wait and go up later. The tray pauses all watched folders, a folder's settings switch it off alone. Each folder shows when it was checked last, the last file sent and what went wrong; **Check now** looks at once, also within the pause after Docs did not answer.

Before sending, the app asks Docs which of the new files it has already – only among the documents you can see, only by checksum – and skips those. Only Docs itself moves a file to **Docs-abgelehnt** (a type it does not take, too large); an error of a proxy in front or a wrong address keeps the file waiting. A file that cannot be read (opened by another program) is skipped and shown, the others go on. A file that changed while it was being sent stays and goes up again once it is stable; a file Docs already has is never sent twice.

## Send to and Open with

- **Windows:** right-click files › **Send to › Docs**, or *Open with › Docs*.
- **Linux:** *Open with › Docs* in the file manager.
- **Command line:** \`docs-desktop --send file1.pdf file2.jpg\`.

The files go to the profile marked *used for Send to and the scanner*; the originals stay where they are.

## Scanner

- **Windows:** WIA – the scanners of nearly every maker. Choose the scanner, scan one or more pages (also from the feeder); they become **one PDF**. TWAIN is not offered: WIA covers the same devices.
- **Linux, macOS:** with the program \`scanimage\` (package *sane-utils*, on macOS *sane-backends* from Homebrew) one page per click. Without it, scanning is off.

Existing PDFs are never changed; a scan is made into a new PDF without recompressing the pictures.

## Archive as a drive

Under *Profiles*, **Show the archive as a drive** shows what you may read in Docs as folders in Explorer (Windows) or the file manager (Linux): **Tags**, **Correspondents**, **Types**, **Years**. A tag folder holds its documents and, as sub-folders, the tags below it and the tags its documents also carry – *Tags › A › B* holds the documents with A and B, and so on down to the single document. A file is named \`<date> <title>.<ext>\`; web pages and Office files come as their PDF, everything else as the original.

- **Allow it first:** the app reads only once you allow it in Docs under [Settings](/settings) › *Desktop app* › **Archive as a drive** (the app opens that page with **Allow in Docs**). You can take it back there at any time; uploads keep working. The drive shows exactly what you may read in Docs.
- **Windows:** the drive appears as **Docs (<profile>)** in Explorer's navigation pane, like OneDrive. A file is loaded only when you open it (*online only*); *Always keep on this device* and *Free up space* work as usual.
- **Linux:** the drive is mounted with FUSE at \`~/Docs (<profile>)\` (changeable); a normal user needs \`fusermount3\` (package *fuse3*).
- **Read only:** deleting, renaming and moving are refused – do that in Docs; the app says why. Files dropped into the folder **Eingang** at the top are uploaded like those of the watched folder and then leave it; on Windows a file put anywhere else is moved to *Eingang*.
- Changes in Docs show after a few seconds (*Look for changes every … seconds*, default 30, and whenever a window of the app gets the focus). macOS is not supported yet: it needs a File Provider and an Apple developer account.

## Only this computer

Docs runs at \`http://127.0.0.1:<port>\` and only answers this computer. Other accounts and programs of the computer get nothing without the key the app keeps in your keychain.

- **Local port:** default 8765 (or the next free one). Change it in the app under *This computer*; if the port is taken at start, the app says so and offers a free one.
- **Text recognition:** German and English come with the app on Windows; further languages under [Administration](/admin/ocr-languages) › *Text recognition languages*. On Linux and macOS install Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **AI:** no AI models come with the app. Suggestions, questions, AI text recognition of difficult scans and semantic search use a provider you choose under [Administration › AI](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service (for example an Ollama or LM Studio you run yourself) – or the agents with your subscription. Document contents go to an outside service only after you confirm it. Without AI everything works with rules and learning.
- **AI tools** on this computer (Claude Code, Claude Desktop, other MCP clients): see [AI](/help/ai).
- Logs: *This computer › Open logs*. If Docs stops unexpectedly, the app starts it again.
- **HTML files** (for example saved e-mails or invoices) are turned into PDFs by the app with the system's web view – WebView2 on Windows, WebKit on macOS and Linux –, like Gotenberg on a server. Invisibly, without JavaScript and without loading anything from the internet: images and fonts from elsewhere are then missing in the PDF. *This computer* shows **HTML view: on**. Office files stay with their text here.

- **Safety:** the app only talks to its own Docs – it checks a proof before it hands over its key or any file – and keeps the data folder readable only for your account. A Docs left running after the app crashed is ended at the next start, so two never use the same data.

## Move to a server

There is no synchronisation between the two modes. To move:

1. In the app's Docs: [Administration › Backup](/admin/backup) – create a backup set.
2. Set up Docs on the server and restore the backup set there ([Backup](/help/backup)).
3. In the app: add a profile **Connect to a Docs server**, then remove the *This computer* profile (its data stays in your user folder until you delete it).

## Installing

Installers for Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`; they use the system's WebKitGTK and GTK, no AppImage; Ubuntu 26.04 or a distribution with at least glibc 2.43 and WebKitGTK 2.52 – Debian 12/13 and Ubuntu 22.04/24.04 are too old) and macOS (\`.dmg\`, Apple silicon only, no Intel Macs) come from the release page. They are not signed yet: Windows SmartScreen asks once (*More info › Run anyway*); on macOS open the app the first time with right-click › **Open** (or *System Settings › Privacy & Security › Open anyway*).

## Updates

The app looks for a new version at the start and once a day (*About › Check for updates*, on by default; **Check now** looks at once). Only the question for the latest version number goes to GitHub – no documents, no settings, no ids. When there is one, the tray and the window show **Update to <version> available**.

On Windows and macOS, **Install and restart** installs it with one click: the app downloads the update, checks its signature, stops *Only this computer* cleanly, installs and restarts. Nothing is ever installed without your click. Before the database changes, Docs makes a backup set by itself at the next start. On Linux and in a build without a signature, the app only shows **New version <version>** with a link to the release page; get the new package or installer there.

When your Docs server expects a newer app, the profile shows **The server expects at least version <version>** with the same action.

## For administrators: preset a server

For a rollout, the Docs address can be preset, with \`docs-desktop --server https://docs.example.com\` or a file \`docs-desktop.json\`:

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows:** put the file next to the setup \`.exe\`; the installer copies it into the install folder next to \`docs-desktop.exe\`.
- **macOS:** next to \`Docs.app\` or as \`/Library/Application Support/Docs/docs-desktop.json\`.
- **Linux:** \`/etc/docs-desktop.json\` (or next to the program).

At the first start without a profile, the app then makes the server profile and goes straight to the code for connecting; it never changes existing profiles. \`label\` names the profile (empty: the computer and account name), \`local_allowed: false\` hides *Only this computer*. An \`http://\` address on the internet asks first, as when typed in.
`,"./en/documents.md":`# Search, filter, ask

[Documents](/documents) first shows your **views** as tiles: out of the box *To do, Unpaid, Recently filed, Tax this year, Contracts and insurance, Bank statements, Paper originals, Trash* – plus your own.

- **Search** at the top: words, meaning or both. If the input sounds like a question, the AI answers above the hits with sources [1], [2]. The **✦ AI** symbol at the right of the search field shows that the AI can answer questions; clicking it asks the text as a question, even when it does not sound like one.
- **Words:** every word must occur; the last one also as the beginning of a word (*rech* finds *Rechnung*), "words in quotes" in exactly this order; capitals and accents do not matter. The best hits come first, and the hits are marked in titles and snippets. A document opened from the hits shows them marked in its text: **Next hit** steps through them, ✕ removes the marks.
- **Filters** on the left (phone: the "Filters" button): status, tag groups, correspondents, types, boxes. Several filters combine.
- **More filters** (at the end of the filters): document date and added date from/to, an amount range in one currency, tags none of which a document carries, *any* instead of *all* chosen tags, conditions on custom fields (is, is not, before/below, after/above, contains, empty, set) and the order – also by a custom field. Several correspondents or types may be chosen. Saved views, the export and *Select all N matches* take the same filters.
- **Save as view** (shown once a search or filter is chosen) turns search and filters into a new tile; the tile **+ New view** at the end of the overview opens the list with the filters open (on the phone the filter sheet). A view keeps every filter of the list: tags (all, any of them, none), correspondents, types, spaces, date and amount ranges, custom fields, possible duplicates, incomplete scans, (tax) year and order.
- **Change filters** on an own view puts its filters into the normal filter choice; a banner says which view you are editing. **Update view** saves the filters into the view, **Save as new view** makes a copy, **Cancel** leaves everything as it was. Views that come with Docs (such as *Tax 2026 – collecting*) stay unchanged: **Copy as template** makes an own copy to adapt. In "Edit views" tiles can be ordered and hidden, own ones **renamed** and deleted with ×.
- **Export ZIP** downloads the originals of every hit of the current search, filters or view as a ZIP with a list (CSV). Above 5,000 documents (\`DOCS_EXPORT_MAX\`) the file holds the first ones and Docs says so.
- Long lists load piece by piece: **Load more** at the end.
- **Through the results:** a document opened from the list shows **‹ 3 of 17 ›** above it: the arrows, the ← → keys (not while typing) and, on the phone, a swipe to the left or right (not from the screen edge) open the next or previous result, with the search marks. A changed form asks first. **← Results** or the back button returns to the list, at the document you looked at last.
- **The document page** shows the status as a symbol right of the title: a stack (not filed yet), a folder (filed), a trash can (in the trash). **On the phone** the document fills the screen, edge to edge; its actions (file, download, reply, pages, form, trash …) are behind the floating **⋯** button at the bottom right.

## Reply to a letter

On a letter, **Reply** writes a draft answer for you.

1. Docs reads the letter: who sent it (their address), the references (customer number, invoice number, contract number, their reference, the letter's date), what the letter asks for, a deadline and the language. Everything can be corrected.
2. It asks what it cannot know: agree or object (and why), which date you propose, anything else, whether to ask for a confirmation of receipt.
3. **Write draft** makes the reply in the letter's language (English, German, French, Spanish, Italian, Chinese, Japanese): your address, place and date, subject with the references, salutation, text, closing, your name. Every part stays editable.
4. **PDF** downloads the letter as a new PDF (letters in Chinese or Japanese with the free Noto Sans font: an administrator loads it once from the letter – 8 MB for Chinese, 4.5 MB for Japanese, only the font file is fetched; in the desktop app's own Docs it loads by itself; only the characters used are embedded; without it a text file); **Copy for a mail** and **Open in mail app** give subject and text for an e-mail.
5. **File reply** stores it as a new document in the letter's space, linked to the letter ("Reply to" / "Replies" on both), with the status tag *reply* and, if you like, a reminder for the deadline with a **To** field.

Your address for letters is set per space under [Settings › General](/settings): your personal space, or an entity you may write in. It never goes to an AI.

- **AI:** Docs uses the AI of the job *Replies to letters* (Administration › AI; without settings of its own the one for suggestions). Without AI the draft comes from templates with the values Docs found.
- An AI **outside your own network** is used only when an administrator confirmed it under Administration › AI, and then Docs asks again for each letter before its text goes there.
- Only people who may read the letter **and** write in its space can reply. Agents may prepare and draft replies; filing one is a proposal a person confirms.

## Spaces

Every document lies in one space. The document page shows it; if you may write in more than one space, choose another one there to move the document. **Store new documents in** (Documents and Scan) sets where uploads, scans and shared files go; every upload button, the drop zone and the message after an upload name it; the choice lasts only for this session and goes back to your own space when you sign out. **Filters › Spaces** shows the documents of one space. With read access only, the page shows the document without the form and without the buttons that change it.

## Many documents at once

Tick documents in the list (the box in a tile's corner; **Shift** ticks everything up to the last tick, also with Shift+Space; Esc clears). With everything shown ticked, **Select all N matches** takes every hit of the search or filter, also those not loaded yet.

- The bar at the bottom changes them together: **Tags** (add or remove), **Type**, **Correspondent**, **Object** (only documents of the object's space get its tag), **Move**, **Keep paper longer** (only later), **Read again**, **Delete** (into the trash).
- **Field** in the bar sets one custom field on all ticked documents (or clears it); by name it is the field of that name in each document's space, documents of a space without it are skipped.
- First Docs shows what changes: how many documents change, which are already so, which are skipped and why (no right, would shorten the retention, …). Then **Change N documents** changes exactly those.
- Each change is in the history of its document, marked *batch*. **Undo** in the message, or **Undo batch** in a document's history, puts back every document of the batch that was not changed since; reading the text again stays. Large batches run in the background with progress.
- A batch is one decision for what Docs learns: tagging 40 letters at once teaches like one letter, not like 40.
- An AI agent uses the same command; deleting or moving becomes one proposal for the whole group under [Tasks](/tasks).

## Mails, Office files, PDFs with a password

- **Mails** (\`.eml\`, Outlook \`.msg\`) show as a mail: from, to, copy, date, subject, the text and the names of the attachments. The text is shown as plain text – no pictures, nothing loaded from outside, no scripts. The header values are also under *Own fields*, and everything is searchable. Attachments are only listed; a mailbox ([Mail](/help/mail)) stores them as documents of their own.
- **Office files** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) get their text without extra services: spreadsheets one line per row, presentations slide by slide with the speaker notes.
- **Web pages and Office files as PDF** (when the administrator set up the PDF renderer): an HTML file – a fetched receipt, a mail attachment, an upload – becomes a PDF that Docs shows, reads and searches; the page itself stays unchanged as the original. Office files (also doc, xls, ppt, rtf) get such a PDF for their pages; their text is still read from the file. The document says *Made from HTML* (or *Word*, *Excel* …) with **Download original** and **Download PDF**; under *Files* the PDF is the *machine-made PDF*, kept for good and in every backup. Without the renderer a web page waits in the quarantine. A mail's own text always stays plain text.
- **PDFs with a password** (payslips, bank statements, some invoices) are stored as they came. On the document, enter the password and choose **Open**: Docs makes a machine-made copy for text and pages; it appears under *Files* as *unlocked copy*, is kept for good and is in every backup, so no password is needed after a restore. The original stays unchanged. Only people can do this, not AI agents; after several wrong passwords Docs waits a while.
- **Remember password** (off unless you tick it): *Only for this document* opens its new versions by itself; *Known password of this space* is tried on every new locked PDF there – handy for a bank or phone company that always uses the same password. Docs stores it encrypted, never shows it again and only tries stored passwords (nothing is guessed); AI agents never see one, but their uploads are opened too. The document shows *Password remembered* with **Forget password**; all of a space's are under [Settings](/settings) › *Spaces* › *Remembered PDF passwords* (administrators and who may write there) with name, last use and documents opened. A newly remembered known password is also tried once on the PDFs of the space stored still locked; the message and the list say how many it opened.

## Pages: arrange, turn, split, merge

![The Pages dialog: one page moved, one left out, the blank page marked](/help/pages-arrange.png)

- **Pages** on a document shows every page: ↺ ↻ turn a page for display (pictures, preview, large view; a page read by text recognition is read again), ✂ between two pages marks a split, **Split into N** makes new documents from copies of the pages. **At separator sheets** splits a batch scan at Docs' separator sheets.
- **Arrange:** drag a page to another place (with the mouse on its picture; on the phone by the ⠿ handle), or move it with ← →; ✕ leaves a page out (↩ takes it back), **Leave out N blank pages** removes the pages reading found empty. **Save as a new document** makes a document of the pages in this order; below it you choose what remains: **One document** (the default: the new one, with the original file kept inside it) or **Two documents** (the old one stays as it is). **Separate again** on the new document brings the old one back, at any time. Closing the dialog with changes asks first.
- **On the phone** the tiles are compact: ⋯ on a page opens **One place earlier / later**, **To place (1–N)**, turn and split; the rarely needed buttons are under **⋯ More**. **Arranging a filed document** keeps it filed with its date, and moves its costs, tasks, reminders, mail links and history to the new document (**Separate again** gives them back).
- **Merge:** tick two or more documents in the list and choose **Merge** in the bar; put them in order with ↑ ↓, or **Arrange page by page** to mix their pages freely (each page marked A, B … by its document) – a new document is made from copies of their pages (all from one space). The new document takes every tag and what the originals have in common (type, correspondent, dates, amount with its currency, custom fields, the ASN when only one has one, the paper place), the latest destroy date and all their notes; where they differ, you choose. What becomes of the documents you merge: by default the new document **takes their originals**, bit for bit – one document remains, its file list shows each one as *Original of …*; or keep them as documents of their own, or move them to the trash. **Undo** in the message brings back the state before; **Separate again** on the merged document does the same at any time.
- **Working version:** Docs makes one PDF per document in the background with everything it knows about the pages: turned as shown, an invisible text layer on scanned pages (text recognition: a few seconds per page, once), attachments and form kept, active content such as JavaScript left out. **Download** gives the working version, **Original** the file as it came – bit for bit, it stays in the background. Where nothing is to be added (a PDF with text, nothing turned) the original is the working version; e-invoices and digitally signed PDFs always stay as they came. Under *Files* the document says what the working version holds. **Settings › Show documents at the desktop**: *as page pictures* (the default) or *in the browser's PDF viewer* – then the document page shows the working version with the browser's zoom, scrolling, search and text selection; phones always get the page pictures. A password-protected PDF is downloaded and sent as the original; its unlocked pages only go out when you choose the unlocked copy. Only a working version with active content left out is shown in the browser's PDF viewer; e-invoices and signed PDFs kept as they came show page pictures. An XRechnung without a PDF gets a readable PDF as its working version, laid out by Docs from the invoice's data (see *Paying*).
- The originals are never changed: they stay as they are, leave the stack and are linked to the new documents (*Split into*, *Pages of*, *Merged from*). Copied pages are not encoded again; pages of PDFs, JPEG and PNG pictures can be copied.
- **Mails and Office files** cannot be split or merged (they have no pages to copy), nor can **PDFs with a password** until they are opened – then only if the PDF's protection allows taking pages out; turning always works once opened. Documents of **another app** (ERP) are read only here: the app changes their pages.
- **Filters › Status › Possible duplicates** lists documents that look like another one of their space (same correspondent, date and amount, or almost the same text). Nothing is ever deleted by itself; **Not a duplicate** on the document removes the hint.
- **Filters › Status › Incomplete scans** lists documents whose every page is also in another document of their space that has more pages (a bundle scanned again with the missing sheet). The hint on the document carries over what was set and trashes the incomplete one; never by itself. When an AI agent proposes it, **Accept…** under [Tasks](/tasks) shows the same check and asks where both have different values.

![Merge page by page: pages of two documents, A and B, and what becomes of them](/help/merge-pages.png)

## Forms

![Fill in the form: the page beside the fields, the IBAN field marked](/help/form-fill.png)

A PDF with form fields shows **Fill in form** on the document page: one input per field (text, box, choice, radio buttons; read-only and signature fields are shown but not filled). **Save** writes the values into a copy of the PDF that becomes the document's next version; the empty form stays unchanged as the version before, and what you entered is found by the search. Forms that come in filled are read with their values. Older documents show the button after **Read again**. The page is shown beside the fields with every field marked: a click on a mark goes to its field, and the field you are in lights up on the page (a form with several pages: ‹ › above the picture).

## File versions and sending by mail

- **Versions:** under *File versions* the document page lists every version of its file – date, size, the start of its checksum and who stored it; the current one is marked, each opens or downloads. **New version** stores a corrected or newer file; the older versions stay unchanged, and text, pages and suggestions follow the new one. Documents of another app (the ERP) get their versions from that app.
- **Send by mail:** on a document, or for documents ticked in the list (up to 50), **Send by mail** sends the documents to the address you type – optionally the unlocked copy of a PDF with a password and the read text – over the mail server of this installation. Docs never sends anything by itself; an AI agent can only propose it ([Tasks](/tasks)). The history of each document names the recipient, never the content. A mail takes up to 20 MB, a person sends up to 20 mails an hour (an administrator can change both). The working version is sent (see *Pages*); **Send the originals instead** sends the files as they came.

## Search prefixes, similar words, counting

Typed into the search field, a few prefixes become filters; the rest is searched as words. The empty search field lists them, and after the colon it offers the names you may use.

- \`tag:Steuer\`, \`korrespondent:"Stadtwerke Beispielstadt"\` (or \`correspondent:\`, \`von:\`), \`art:Rechnung\` (or \`type:invoice\`), \`jahr:2025\` (also \`2023-2025\`, \`current\`, \`last\`), \`bereich:privat\` (or \`space:\` with a space's name), \`feld:Zähler=Z-77\` (\`~\` contains, \`<\` and \`>\` compare, \`feld:Name\` alone: has a value), \`asn:123\`.
- Values with blanks go in quotes; a minus excludes a tag (\`-tag:paid\`). Names count in any case, otherwise as part of a name (\`korrespondent:stadtwerke\`).
- **Similar words** (on by default, without AI): a word also finds its plural and inflected forms (*Rechnungen* → *Rechnung*), spellings with ae/oe/ue and ss (*Müller* ↔ *Mueller*), synonyms and the names of document types in the app's languages (*Rechnung* ↔ *invoice*) and the parts of compound words (*Stromrechnung* ↔ *Strom* and *Rechnung*, both ways). A word in quotes counts only as written. Untick *Similar words* above the hits to search exactly.
- **AI terms** (only when the AI answers questions): the language model adds a few more words per word, such as translations – one more AI call per search.
- **Counting:** "How many invoices from Stadtwerke 2025?" or "Wie viele Rechnungen von X 2025?" is answered from the database, exactly, never guessed by the AI: the answer card shows the number, the filters it counted with and *Show the list*.

## Linked by reference numbers

If a document names the invoice number, a custom text field value (file reference, contract or customer number) or the ASN of another document of the same space – after a label such as *Rechnungsnummer*, *Ihr Zeichen*, *Aktenzeichen*, *Bestellnummer*, *Kundennummer*, or as a number with letters and digits –, the document page suggests the link **Refers to** (a reminder to its invoice, a reply to its letter). *Accept* keeps it on both documents, *Not related* never suggests it again; × removes a link. Docs looks at new and changed documents within a minute and at all older ones once in the background; plain numbers without a label (dates, postcodes, amounts) are never taken as a reference.
`,"./en/filing.md":`# Tags, correspondents, types

Order comes only from labels. A document is found under **each** of its tags.

- **Tags** with groups (for example *Area*: house, car, insurance) and **status** (to do, done, important, unpaid, paid, tax).
- **Tag tree:** a tag can sit under another one (*Parent tag* in [Settings › Filing](/settings/filing), at most five levels; status tags stay at the top). A filter on a tag also finds the documents of the tags below it – *House* finds *House › Power* too; under *More filters*, *Only the chosen tags* takes the tag alone. Settings › Filing and the filter column show the tags as a tree (▸/▾ opens and closes a branch, remembered on this browser); the counts include the tags below (each document once). Deleting a tag moves the tags below it up one level.
- **Correspondents** (HDI, Sparkasse …) and **document types** (invoice, payment reminder, credit note, contract …). Docs recognises a payment reminder or credit note by its heading ("Payment reminder", "Final reminder", "Mahnung", "Credit note", "Gutschrift").
- Every label has a **matching rule**: learned (automatic), words, exact phrase or regular expression. The suggestions come from these.
- **On a document:** × next to a tag removes it (with Undo in the message), the field *Add tag…* (on the stack **+ Tag**) adds one; a tag's name does nothing when tapped.
- **Custom fields** ([Settings › Filing › Custom fields](/settings/filing)): fields with a type for the documents of a space – text, number, amount with currency, date, yes/no, choice, web address or a link to another document. They appear on the document and in the stack's details (**Details**), can be filtered and sorted in the document list, set for many documents at once (**Field** in the bar) and filled by workflows (\`custom.<name>\`). Administrators define them (alone: you); everyone who may write in the space fills them in. An amount always names its currency.
- Edit, merge, delete: [Settings › Filing](/settings/filing). With several people only administrators change shared labels; everyone uses them.
`,"./en/import.md":`# Import from Paperless-ngx and Papra

Under [Administration › Import](/admin/import) (administrators) you bring documents over from Paperless-ngx, Papra or a Docs backup – with tags, correspondents, types, text, ASN, notes and own fields. Files stay bit for bit, the existing text is taken over (no second text recognition). What is already here is skipped, so a second run only adds what is new. Imported documents count as filed; workflows do not fire for them.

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
- On the phone: at the bottom Stack, Documents, Scan, Tasks and **More** (objects, settings, help, **Upload files**, and the waiting scans when there are any).
- **Waiting scans:** scans that have not reached Docs yet are listed on [Scan](/scan) with the reason; their number shows on Scan in the bar. Try again, save as PDF or delete each one.

## On the server

The Docs container runs as user 10001. Folders of the machine that it writes into – the scanner folder (\`./consume\`) and the backup folder (\`./backups\`) – must belong to that user, or backups and "move after taking" fail. Once, in the Docs folder:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Mount a NAS share with \`uid=10001\`. Import folders only need to be readable.

**Web pages and Office files as PDF (optional):** add the profile \`render\` to \`COMPOSE_PROFILES\` and set \`DOCS_RENDER_URL=http://gotenberg:3000\` in \`.env\`. Gotenberg then runs in its own container without internet; *Status* in the side bar shows whether it is reachable.

## Desktop app

For Windows, Linux and macOS there is also a [desktop app](/help/desktop) with watched folder, *Send to › Docs*, scanner and tray icon. At its first start you choose:

- **Connect to a Docs server** – Docs runs on a server or NAS (this page); the app is a client. For several people and access from everywhere.
- **Only this computer** – the app starts its own Docs, without server, Docker or sign-in. For trying it out or one person on one PC. Text recognition with Tesseract; AI only through a provider you choose or your subscription agent – no AI models on the PC. Later you can [move to a server](/help/desktop#move-to-a-server) with a backup set.
`,"./en/languages.md":"# Languages\n\nDocs speaks English, German, French, Spanish, Italian, Chinese and Japanese. Change the language under [Settings › General](/settings); without a choice Docs follows the browser.\n\n**Colour scheme** (Settings › General, per browser): *Automatic* (the Werkbank look, light or dark like the system) or Werkbank, Solarized and SolidCraft, each light or dark – the same schemes as in the other apps of the Werkbank suite. **Look** *Contrast* darkens text and lines for sunlight and weak screens. **Icons**: *Automatic* (*Fine* with the Werkbank scheme, *Colour* with the others) or one of the suite's five styles: Fine, Accent, Grey, Colour, Solid.\n\n**Colour** (per browser): *Subtle* (default) or *Colourful* – document types, tags, menu icons, tiles and headings in the colours of the chosen scheme, text keeps the text colour (more under [Statistics › More colour](/help/stats)).\n\n## Text recognition languages\n\nTesseract, the built-in text recognition, reads **German and English**. More languages are optional: an administrator installs them under [Administration › Text recognition languages](/admin/ocr-languages) – French, Spanish, Italian, Chinese, Japanese and about 25 more, each 1–8 MB, downloaded from the official `tesseract-ocr/tessdata_fast` (version 4.1.0, checksum checked) – or names them in `.env` as `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`, then they are loaded at the start. German and English always stay.\n\nEach document is read in **its** language: the language of its text layer if it has one, else the language of the person who brings it (for mail and folders: the country of the installation), plus English – only installed languages. If the first page turns out to be in another installed language, Docs reads it again with that one. Chinese and Japanese scans are recognised best when the person bringing them uses Docs in Chinese or Japanese. The status (ⓘ in the sidebar) shows the installed languages. `DOCS_OCR_LANGUAGES=deu+fra` fixes one list for every page instead.\n\n## Adding a language\n\nEvery language is one file with all texts and one folder with the help:\n\n- `frontend/src/locales/<code>.json` – copy `en.json`, translate the values, keep the keys. Missing texts are shown in English.\n- `frontend/src/help/<code>/<topic>.md` – one file per help topic, the first line `# Title` is the title. Missing topics are shown in English.\n- `npm run check-i18n` checks keys, placeholders and plural forms; `--strict` also fails on missing texts.\n\nThe new language appears in the menu by itself and is loaded only when someone chooses it.\n\n## Placeholders and plurals\n\n- `{0}`, `{1}` are filled in by the program and must stay.\n- Plurals follow the rules of the language: `{0, plural, one {# page} other {# pages}}`. Languages with more forms add `few`, `many` …; languages without plural (Chinese, Japanese) only need `other`. `#` is the number.\n- Dates, amounts and sizes are formatted by the browser for the language – nothing to translate.\n","./en/learned.md":`# What Docs learned

Under [Settings › Learned](/settings/learned) you see everything Docs learned for the spaces you may write in, and you can correct it. Nothing there shows text of a space you cannot read.

## Suggestions

For every tag, correspondent and document type Docs learns the words it is recognised by – from the documents of the same space that carry it. The page shows these words, how many documents they come from (confirmed by people), how often they were used for a suggestion, when last, and how often someone corrected such a suggestion. **×** deletes an entry: it no longer learns from the documents it learned from so far (documents you tag later teach it anew). **Reset** does this for the whole space. Learned words never cross spaces.

## Why this suggestion?

On the stack card, *Why these suggestions?* names for each suggestion its matching rule, its name in the text, or the learned words – with a link to the entry.

## Recipients in the shared inbox

The ways recipients are written on letters, learned from assignments in the [shared inbox](/help/scan): how often assigned or sent back, and whether the way decides alone (after two identical assignments). Administrators also see all of them.

## Cost categories of objects

The words each cost category of an [object](/help/objects) is recognised by in this space, learned from the costs people confirmed (for example the supplier's name and "cubic metres" for water). **×** deletes an entry: it no longer learns from the costs it learned from so far; **Reset** does this for all categories of the space.

## Filing rules

Docs does not learn filing rules: matching rules are set by a person under [Settings › Filing](/settings/filing).

Every step can be undone for a few seconds. Everything learned is in every [backup](/help/backup).
`,"./en/mail.md":'# Mail to Docs, intake link\n\n**Mail-in addresses:** send documents to `tag1+tag2+name@docs.example.com`. The parts become tags (typing errors are recognised), the last part can be a person, a part can also be a space (for example household). Unknown words are only suggested.\n\n- Only senders registered for you are accepted.\n- **The sender check is simple:** Docs compares only the sender address written in the mail (From), without SPF or DKIM. That address is easy to fake – anyone who knows your Docs address and one of your allowed senders can put documents on your stack. They arrive as unchecked documents and never change existing ones, but check unexpected mail before you act on it (paying an invoice, for example), and keep the address to yourself. A catch-all mailbox over IMAP adds your mail provider\'s spam and forgery filters.\n- **Unknown person** in the address (even allowing for typos): if the sender belongs to exactly one person, the mail goes to them; in a one-person Docs to that person; otherwise it is refused and logged – it never lands with someone else.\n- Two ways: a catch-all mailbox over IMAP – no open port – or Docs\' own mail receiver (Compose profile *mx*, port 25).\n\n**Intake link:** your personal link opens the **intake app** – scanning with straightening and uploading, nothing else. Ideal on the road when only the intake port is open; it needs no sign-in, the personal code in the link is the key, so keep the link to yourself. On the phone choose "Add to home screen". Once opened with a connection, the link also opens without network; scans then wait on the phone. **New link** under [Settings › Sources](/settings/sources) makes a new one – the old one stops working at once.\n\n## Mailboxes and folders\n\n- **Mailboxes** (IMAP): every person adds their own under [Settings › Sources](/settings/sources). Encryption SSL/TLS (port 993) or STARTTLS (143); *None* only in the home network, since the password then travels readable. Docs opens only the folder you name and, if you wish, tags fetched mails.\n- **One mailbox per mail folder, with its own tags:** for sent mail add a second mailbox with the folder `Sent` (`Gesendet`, `Sent Items` – it depends on the provider). *Tags* gives every document from a mailbox fixed tags, for example `outgoing` for Sent and `incoming` for the inbox; workflows can ask for the mailbox too (*Mailbox is Sent*).\n- **Folders** (administrators): a scanner share mounted into the container (for example `/consume`) or a cloud folder over WebDAV. New files land on the stack; afterwards Docs keeps, moves or deletes them, as set.\n- If the address or the user of a mailbox or folder changes, enter the password again – it never goes to another server unasked.\n\n## Microsoft 365 (OneDrive, SharePoint)\n\nAdministrators can take documents from a folder in OneDrive (personal, work or school) or a SharePoint document library, like from a scanner share. Docs talks to Microsoft Graph with **your own app registration** – there is no Docs app at Microsoft and no secret:\n\n1. In the Microsoft Entra admin center (or at portal.azure.com) › **App registrations** › **New registration**: a name such as *Docs*, account types "any organizational directory and personal Microsoft accounts" (or only your organisation). No redirect address is needed.\n2. **Authentication** › **Allow public client flows**: *Yes*.\n3. **API permissions** › Microsoft Graph › delegated: `Files.ReadWrite.All` (or `Files.Read.All` if Docs should only keep the files), `User.Read`, `offline_access`. For a work account your administrator may have to grant consent.\n4. Copy the **Application (client) ID** and, for work accounts, the **Directory (tenant) ID** or your domain.\n\nThen under [Settings › Sources](/settings/sources) › **New folder source** › *Microsoft 365*: enter the client ID and the tenant (`common` for both kinds of account, `consumers` for a personal OneDrive, `organizations` or your tenant for work), save, **Sign in**: Docs shows a code and Microsoft\'s page – sign in there with the account whose files Docs should take, and Docs notices it by itself. **Choose folder**: pick the drive and folder, or paste the address of a SharePoint library or folder.\n\n- Docs asks Microsoft only for **changes** (delta queries) at the interval you set; the first run takes what is already in the folder.\n- Afterwards each file is **kept** (remembered), **moved** to the sub-folder `Docs-abgelegt` or **deleted** (OneDrive\'s recycle bin) – as with folders. Refused files go to `Docs-abgelehnt`. Sub-folder names become tags.\n- Every file goes through the same checks, sandbox and quarantine as an upload; files above the upload limit are refused without downloading them.\n- **Your own files only:** Docs fetches your files from your own cloud into Docs. No document content and no contact data goes to Microsoft; Docs reaches only Microsoft\'s sign-in, Graph and download addresses (`login.microsoftonline.com`, `graph.microsoft.com`).\n- The sign-in is kept as an encrypted token, like a password. A new client ID or tenant, or switching from *keep* to *move*/*delete* (needs more rights), asks for the sign-in again; **Sign out** forgets it.\n- Presets for new sources in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` for the US government or China clouds.\n\n## Outlook mail (Microsoft 365)\n\nEvery person can add their **own Outlook mailbox** (Microsoft 365, Outlook.com) under [Settings › Sources](/settings/sources) › **Outlook (Microsoft 365)** – like an IMAP mailbox, but signed in with a code instead of a password. It uses the same app registration as above; add the delegated permission `Mail.Read` (only keeping mails) or `Mail.ReadWrite` (to move them, mark them read or set a category).\n\n- **Sign in**, then **Choose folder**: the mail folder Docs reads (for example the inbox or a folder *Rechnungen*). After the first run Docs asks only for new and changed mails.\n- Each mail goes through the same rules as mail to Docs: allowed senders, `@name` and `#tag` in the subject or the first lines when you forward from your own address, the shared inbox, and a note on the mail when an attachment was refused.\n- **Categories become tags**; in *Categories → tags* you rename them (`Rechnung = Invoice`) or ignore them (`Privat =`). A flagged mail gets *todo*. *Only mails with the category* takes just the mails you mark, for example with `Docs`.\n- **Afterwards:** keep, move to a sub-folder (`Docs-abgelegt`), mark read, or set a category (`Docs`). A mail Docs already has is recognised and not fetched again.\n- **Your own mail only:** Docs fetches your mail from your own Microsoft account into Docs; nothing of Docs goes to Microsoft.\n\n## Addresses in the home network\n\nMailboxes, cloud folders, webhooks, ntfy and imports reach addresses on the internet. Addresses in the home network (NAS, your own mail server) are closed until an administrator lists them under [Settings › Sources](/settings/sources) › **Addresses in the home network**: host names, addresses or whole networks, separated by commas (for example `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in `.env` adds to the list.\n\n## Own addresses and allowed senders\n\nUnder [Settings › Sources](/settings/sources) every person keeps two lists (administrators can edit everyone\'s):\n\n- **Own mail addresses** – the addresses you write from (for example `anna@example.net`, `anna.schmidt@example.org`). Each belongs to one person only. A new one counts only once it is confirmed: Docs sends a link to it (when outgoing mail is set up – open it while signed in), otherwise an administrator confirms it. Your account e-mail is always yours. Until then it shows as *not confirmed yet*; Docs never says whose an address is. They tell Docs who forwards a mail.\n- **Allowed senders** – others whose mail may come in for you, such as `rechnung@stadtwerke.de` or a whole domain as `@stadtwerke.de`. Several people may list the same sender.\n\n## Shared inbox address\n\nMail to `eingang@docs.example.com` (or `inbox@…`; administrators set the names) goes to the [shared inbox](/help/scan): the letter in the attachment decides the recipient, like a scan from the central scanner – sure goes straight to the recipient, unsure waits. Only listed senders are accepted.\n\n## Forwarding with @name and #tag\n\nWhen you forward a mail from one of **your own addresses**, write `@name` and `#tag` into the **subject** or the **first lines** of the mail (above the forwarded part):\n\n- Subject `Fwd: Stromrechnung @kristian #steuer` – goes to Kristian\'s space with the tag *Steuer*.\n- `@haushalt` – into the household entity; `#auto #versicherung` – two tags.\n\n`@name` is a login, a name or an entity (small typos are forgiven) and works only for a space you may **write** to (your own, an entity you write in, or a personal space someone opened to you or your group). Unclear, unknown or not allowed: the `@name` decides nothing – the mail goes to the person in the address, with a note on the document; only a mail sent to the shared-inbox address waits in the shared inbox. It never lands with the wrong person. Markers from other senders are ignored. Docs removes the markers from the title and the note. They work at every address, also in a plain mailbox fetched over IMAP or from Outlook (there `#tag` alone tags the mail in the mailbox\'s space, and a refused `@name` keeps it there).\n\n- **GMX / WEB.DE:** *Weiterleiten*, add `@name #tag` at the end of the subject, send to your Docs address.\n- **Gmail:** *Forward*, write `@name #tag` in the first line above "---------- Forwarded message ---------".\n- **Outlook / Apple Mail / Thunderbird:** the same – in the subject or the first line.\n\n**Setting fields:** `#Name=Value` sets a custom field of the space (the name in any case), e.g. `#Project="New North"` (a value with spaces in quotes, also “…”), `#Year=2026`, `#Due=2026-12-31`; `#correspondent=…` and `#type=…` (or `#korrespondent`, `#dokumentart`) set the correspondent and document type. Like `#tag` it counts for the mail and its attachments. What does not fit (no such field, a value the field does not take) is not set, and a note on the document says so. A new choice of a choice field is added only for administrators (or the sole user). The address `tag+name@…` sets tags only.\n\n## Keeping the mail itself (#mail)\n\nA mailbox keeps only the **attachments** by default; the mail\'s text becomes a note on them. With *Keep every mail itself* under [Settings › Sources](/settings/sources) each mail is kept as a document too. Mailboxes set up earlier keep their setting.\n\n- **`#mail`** in the subject or the first lines – from one of your own addresses, like `@name` and `#tag` – keeps this one mail as a document as well, at your Docs address and in a mailbox. Docs removes the marker; it never becomes a tag, also when a tag *mail* exists (set that one by hand or in the address).\n- **Without attachments:** at your Docs address the mail itself is kept. In a mailbox it is kept when it was addressed to Docs (a mail-in address or an `@name`) or carries `#mail`; otherwise nothing of it is stored.\n- **Mail and attachments belong together:** an attachment shows *From the mail* with a link to the mail (or *the mail itself was not kept*), the mail lists its attachments. In the document list **With mail and attachments** ticks them along with the ticked documents.\n- **Forward as attachment** (Outlook: *More › Forward as attachment*, Ctrl+Alt+F; Thunderbird: *Message › Forward As › Attachment*): Docs keeps the **original mail** with its own sender, date and headers instead of your forwarding mail, and its attachments as documents of their own. Your `@name`, `#tag` and `#mail` in the forwarding mail still count.\n- **A mail that cannot be taken apart** (a broken attachment header, mails nested very deeply) is kept as it came, with a note naming what could not be taken out. A mailbox mail that fails in three runs is passed over: it stays in the mailbox, and the mailbox\'s last error and the history say so.\n- **Drag and drop:** a mail saved as `.eml` or `.msg` (drag it from Thunderbird or Outlook onto the desktop, or *Save as*) can be uploaded or put into the desktop app\'s watched folder like any file; Docs shows it as a mail, its attachments stay inside it.\n\n## Secret personal address\n\nSender addresses can be forged: a mail does not prove who sent it. Under [Settings › Sources](/settings/sources) you can make a **secret personal address** such as `anna.k7x2m9q4@docs.example.com` that only you know, and forward to it like to your normal address. With **Honour @name and #tag only on mails to this address** your markers count only there, so a forged mail to your normal address cannot route anything. **Renew** makes a new one; the old one stops working.\n\n## Folder script\n\nIn [Settings › Sources](/settings/sources), next to the intake link, **Folder script** downloads `docs-send.bat` (Windows) or `docs-send.sh` (Linux, macOS) with your link already filled in. Put it into a folder and start it (Windows: double-click; Linux/macOS: `sh docs-send.sh`): it sends every file of the folder and its sub-folders to Docs, one after the other, and says for each whether it arrived. It needs only `curl` (part of Windows 10 and 11).\n\n- **Sub-folders become tags** of what is in them: `Bills\\Power\\a.pdf` gets *Bills* and *Power*. `-t "Tax,2026"` gives all files more tags.\n- **Mapping folder levels:** `--levels` says per level, from the top, what the folder name is: `tag`, `correspondent`, `type`, `field:Name` (a custom field) or `skip`; deeper levels become tags. `--levels "correspondent,field:Year"` turns `Utility\\2026\\bill.pdf` into the correspondent *Utility* and Year = 2026. A value that does not fit (an unknown field, no date) is not set and shown as a note; the file arrives all the same. A new choice of a choice field is added only for administrators.\n- Files stay where they are – Docs recognises files sent twice; with `--move` sent ones go to the sub-folder `gesendet`. `--dry-run` only shows what would be sent. Hidden files, `Thumbs.db`, `desktop.ini` and partial downloads are skipped.\n- When Docs runs without sign-in (`DOCS_AUTH=none`), the address of Docs itself works instead of the link, e.g. `docs-send.bat http://localhost:8080`.\n- Certificates are checked. With an own certificate authority (Caddy in the home network), add its root certificate to the system first.\n',"./en/objects.md":`# Objects

An **object** is something whose papers and costs belong together: a house, a flat, a car. Under [Objects](/objects) each object bundles its documents by its **own tag** and keeps its costs roughly – deliberately simple: no renting, no tenants, no bookkeeping.

## Making an object

**New object:** choose the kind (**Property** or **Vehicle**; an administrator can add more), a name, the space it belongs to, the address (property) or number plate (vehicle) and for a property the living area in m². Docs creates the tag with it (or takes an existing tag of that name). Whoever may read or write the space may read or write the object – groups included.

Every document of that space that carries the tag belongs to the object: tag it on the stack, by a [filing rule](/help/filing), a [workflow](/help/workflows) or \`#tag\` in a forwarded mail.

## Costs

From every tagged document Docs reads:

- the **amount**,
- the **period** – an accounting period on the letter ("Abrechnungszeitraum 01.07.2025 – 30.06.2026", "for the year 2026"), else the document date,
- the **cost category** – property: electricity, gas, water/sewage, heating, waste, street cleaning, property tax, insurance, repair/maintenance; vehicle: fuel/charging, insurance, vehicle tax, workshop/maintenance, MOT/inspection, tyres, parking/tolls, financing/leasing,
- for a vehicle the **odometer reading** (workshop bills usually show it).

These are **proposals**: check them under *Costs to confirm*, correct what is wrong and **Confirm** – or mark a document **Not a cost** (a contract, a letter). Only confirmed costs count. Taking the tag off a document (or moving it to another space) sets its confirmed cost aside – not counted, not shown – and setting the tag again brings it back unchanged; a cost nobody confirmed yet is simply read again. A credit note is proposed as a negative cost (money back), a payment reminder without an amount because it repeats an invoice – enter a reminder fee if it should count.

## Costs per year

The object page shows the costs **per year and category** as a table and a chart, the change to the year before, and – where the reference is known – the costs **per m²** (living area) or **per 100 km** (kilometres driven in the year, from the odometer readings). A cost whose period spans two years is split between them by days. **CSV (table)** and **CSV (all costs)** download the figures for a spreadsheet, in your language. Amounts in different currencies are never added up: the totals, per m² and per 100 km are in the currency most costs are in, and costs in another currency get a total of their own (also on the objects list and in the CSV).

## Learning the categories

Docs recognises a category by its words and learns more from what you confirm – per space, like tags: after a few confirmed water bills from the same supplier the next one is suggested as water even if the word does not occur. What was learned is under [Settings › Learned](/settings/learned) (*Cost categories of objects*), where you can delete it. Nothing learned in one space shows in another.

## For other programs

Objects, their documents and the costs Docs read are reachable through the API and MCP with the same rights. A landlord app or the ERP can do more (tenants, rent, service charge statements) and use Docs for the papers.
`,"./en/opentodo.md":`# OpenTodo

If you use [OpenTodo](https://open-todo.app/) (a task manager you host yourself), a document can become a task or a note there, or be linked to an existing one. The task belongs to OpenTodo, the document to Docs: Docs only keeps a reference and shows its title, due date and state.

## Connect

- Under [Settings › OpenTodo](/settings/opentodo) enter the address of your OpenTodo and your own **API token** (in OpenTodo: Settings → Integrations → API tokens, access *full*). Docs checks it before saving; the token is stored encrypted and sent only to that address.
- **Check connection** shows the account and the server version and loads your projects; choose one for new tasks, or the Inbox.
- *Done in OpenTodo: tag “to do” becomes “done”* swaps the status tag of a document once its last open task is done.
- Your connection and your links are yours alone: nobody else sees or uses them. **Disconnect** deletes the token; the links stay for a later connection.

## Tasks and notes from a document

- On a document, the box **Tasks in OpenTodo** offers **Create task**, **Create note** and **Link…**. A task is prefilled: an invoice with amount and due date becomes “Pay: partner amount”, due on its due date; the text names partner, amount, date and ASN and carries a link back to the document.
- On the stack, **Task** sits in the details (on the phone in the *Details* sheet).
- In the document list, tick documents and choose **Task** in the bar: one task per document, or one task for all of them (at most 50).
- **Remind** on a document can create a task instead, due on the chosen day.
- In workflows, the step **create task in OpenTodo** creates one with the connection of the person who acted, else of the workflow's author; it is skipped when neither is connected or an open task is linked already.

## Link an existing task

**Link…** searches your tasks and notes by words, or takes a link copied in OpenTodo (or its id). **×** removes only the link in Docs (with Undo); the task stays in OpenTodo.

## Done, deleted, encrypted

- Done or deleted comes back by **webhook**. Docs sets it up in OpenTodo when it can; OpenTodo sends into the home network only when its owner allows it (*Allow private network targets*). Otherwise the settings show the address to enter in OpenTodo and take its secret. Without a webhook the state is fetched when a document opens.
- With an **end-to-end encrypted** OpenTodo account, creating and the state work, but Docs cannot read titles and cannot search: paste the task's link instead.
- Agents (MCP) work with your rights: they may create and link, but only you connect or disconnect.

## For administrators: OpenTodo next to Docs

With the Compose profile \`opentodo\` the official OpenTodo image runs as its own container next to Docs (README › OpenTodo › In the Compose file). Set \`DOCS_OPENTODO_URL=http://opentodo:8080\` and \`DOCS_OPENTODO_PUBLIC_URL\` (the address people open, through Caddy with \`DOCS_TODO_SITE=on\` or its own port in the home network): the address in Settings › OpenTodo is then fixed, everyone enters only their token, and the webhook back to Docs is set up by itself. The first account needs the setup code from \`docker compose logs opentodo\`. Backup sets take OpenTodo's data along; restore it with \`opentodo restore\` while OpenTodo is stopped (\`opentodo/README.txt\` in the set).
`,"./en/paper.md":`# Paper originals (ASN, boxes)

Paper you keep gets an **archive serial number (ASN)** and is kept strictly in number order – the order by topic lives in Docs.

- Put a label "ASN 00123" on the first page before scanning: Docs reads the number from the label's QR code (or its text). A number another document has, or a different ASN on the document, is never overwritten – Docs offers it to check. Docs files it by itself only when it is written like a label of its range and not far beyond the range's next number; anything else – the "ASN 202512345" of a delivery notice – it offers to check. Or press **Keep paper** on a document – Docs gives the next number.
- **Boxes:** one box (like fileee), by year, by type or your own rules (for example tag Car → box Car).
- **Labels** as PDF for common sheets, a **destroy date** with a reminder. The destroy date can always be moved later; setting it earlier or removing it is a correction with a reason (kept in the history), which an AI agent can only propose.
- **Separator sheet** for batch scans of a central scanner: printed from [Filing › Paper](/settings/filing), see [Scanning](/help/scan).
- **Number ranges:** besides the default range, a range per space or per box with its own prefix and format – \`F-00012\` for the company, \`PRIV 0007\` at home. Each range counts on its own; a number is never given twice, also not after a document was deleted. A wrongly read or typed ASN cleared again lets the next number move back – never onto a label already printed. Labels and *Keep paper* use the document's range; the label sheet prints the range you choose.
- **ASN sheets** instead of labels: a sheet with the number's QR code on both sides, put in front of the document before scanning (see [Scan](/help/scan)). Printing them counts their numbers as printed, like labels.
- Settings: [Filing › Paper](/settings/filing).
`,"./en/pay.md":`# Paying and bank files

Contracts and money are the ERP's business: Docs is the place where the papers are. A document belongs to a contract by a **tag** (for example "Riester" or "Car insurance"); Docs keeps no contracts, accounts or bookings of its own. What belongs to the document stays in Docs.

## Paying an invoice

- **Recognised in the document:** due date, amount, IBAN and payee are read and offered as suggestions on the stack; deadlines can become [reminders](/help/reminders).
- **QR code for the banking app** next to every open invoice: the **GiroCode** for euro payments, the **Swiss QR-bill** for CHF or EUR to a Swiss or Liechtenstein IBAN (payee address and QR or RF reference are entered once at the invoice). Payee, IBAN, amount and purpose can be changed in the box; the code follows at once. **Read QR code** takes a QR-bill or GiroCode printed on the scanned invoice into the box.
- **IBAN check** for all IBAN countries, offline: length, structure and check digits; for 13 countries (e.g. France, Italy, Spain, Belgium, Poland) also the check digit of the account number. Bank name and BIC come from the built-in bank directory (Germany, Austria, Switzerland, France, Italy, Spain, the Netherlands, Belgium, the UK and more). For German IBANs an administrator can upload the Bundesbank bank code file (TXT from bundesbank.de) under [Administration › Bank codes](/admin/bank-codes); it wins and adds the place.
- **Payee check light:** Docs compares with the payees of your own invoices and warns when a known correspondent suddenly has a new IBAN, or a known IBAN another name. The real payee check is done by your bank.

Docs pays nothing and books nothing: you pay in your banking app, and the tag "paid" (or the workflow button "Paid") marks the invoice.

## Bank files are documents

Statements and payment files from and for the bank stay in Docs as documents:

- **Bank statement:** camt.053 and camt.052 (XML), MT940 (\`.sta\`) and CSV from online banking (the common layouts of German, Austrian, Swiss, French, Dutch, Italian and Spanish banks).
- **Payment file:** pain.001 (SEPA credit transfers), for example made by the ERP.

Docs recognises them when they are stored and sets the document type with the **account (IBAN)**, the **period** or the **execution date**, the **total** (one per currency, never added up) and the **number of entries** – searchable and taggable like any other document. Opened, they show as a **table** (date, amount, counterparty, purpose) instead of XML or CSV; the original file stays one click away. A CSV whose layout Docs does not know stays an ordinary CSV document. Docs books nothing and matches nothing.

## E-invoices

An **e-invoice** – an XRechnung (XML) or a PDF with the invoice data attached (ZUGFeRD, Factur-X) – brings its values along: number, invoice date, due date, gross, net and tax amount with currency, the seller with VAT ID and IBAN, buyer and order reference, and whether it is an invoice or a credit note. Docs offers them as values **from the e-invoice**, ahead of what it reads in the text: filing on the stack takes them, and on the document **Take over** fills in what is still empty – a value you set yourself always stays. An XRechnung without a PDF shows as a **table** of its lines, taxes and totals; a PDF keeps its pages and shows the e-invoice data below. Hints such as "net plus tax does not give the gross amount" show on the document, in your language. Docs books nothing. For viewing, downloading and sending, Docs lays an XRechnung without a PDF out as a readable **PDF** – seller, recipient, lines, taxes, totals, payment and the hints. Every page says that Docs made it from the XML; the XML file stays the original and is the invoice that counts (**Original** downloads it).

## Currencies

Every invoice keeps its **currency** (EUR, CHF, GBP, …); amounts are shown with it in your language's format. The GiroCode is euro only; the Swiss QR-bill takes CHF and EUR.

## Country and tax year

Under [Settings](/settings) › Country you set where you file your taxes (without a setting Docs takes it from your language). The views "Tax last year" and "Tax this year" follow its **tax year**: United Kingdom from 6 April, Australia from 1 July, New Zealand, India and Hong Kong from 1 April, South Africa from 1 March, everywhere else the calendar year. An IBAN from another country gets the note "account abroad".
`,"./en/people.md":`# People, spaces, administration

Every person has a **personal space**; **entities** (household, company) have members. Each space can be shared to read or to write, and every document belongs to one space. Settings: [General](/settings).

## Sign-in

- **Without sign-in** (\`DOCS_AUTH=none\`, setup \`examples/single.env\`): Docs runs for one person, on this machine only.
- **With sign-in** (\`DOCS_AUTH=local\`): every person has a login and a password (at least 10 characters) and signs in on Docs' login card. \`DOCS_ADMIN_LOGIN\` and \`DOCS_ADMIN_PASSWORD\` in \`.env\` create the first administrator (once; change the password in Docs afterwards). Sign-in works only over **https** ([Reachable from outside](/help/reach)).
- **From the internet** (\`DOCS_AUTH_PROXY=authelia\`): the same accounts sign in on Authelia's page, with a second factor. With \`external\` (for example Authentik) the people come from that service.
- **With an account at a sign-in service** (OpenID Connect, \`DOCS_OIDC_ISSUER\`): if the server has it switched on, the login card also shows *Sign in with …* (Pocket ID, Authentik, a company account). Connect your account once under [Settings › General](/settings) › Sign-in with *Connect* and your Docs password; the password keeps working. Such a sign-in lasts 12 hours unless set otherwise.
- After a few wrong passwords for a login from one address (or many from one address) each further attempt there waits longer, up to 15 minutes; from another address the account still works, so nobody can lock it. This survives a restart.
- **Apps and AI tools:** the desktop app (server mode) gets a **device token** once you confirm it – it may only upload into your personal space. AI tools reach Docs over MCP with a token that has your rights; deleting, moving, sharing, changing rights and the other tools marked as proposals become proposals you confirm, other changes are made directly, tools only for people are refused. The desktop app's own Docs (*only this computer*) needs its per-install key for every request. See [Desktop app](/help/desktop) and [AI](/help/ai).

![Ways to sign in: login card, sign-in service, device token, per-install key, MCP token](/help/signin-paths.png)

## Password and sessions

- **New person:** an administrator creates them under [Administration › People](/admin/people) with name, login and e-mail. A password given there is a one-time password: the person sets their own at the first sign-in. Without one, choose **Reset password** to get a one-time password.
- **Setting a password** for someone else needs your own password. With Authelia every person needs a mail address.
- **Change your password:** [Settings › General](/settings) › Change password. Your other devices are signed out.
- **Sign out** ends this session; **Sign out everywhere** ends the sessions on all your devices (for example after losing a phone). Signed in through Authelia, signing out also signs you out there.
- **Signing out with waiting scans:** Docs asks first – send them now, keep them for you (they go up only when you sign in again, never under another account) or delete them. The device also forgets your intake link and the scan in progress.
- **Forgotten:** an administrator chooses **Reset password** at the person under [Administration › People](/admin/people) and confirms with their own password. Docs shows a **one-time password** once – pass it on in person. The person's sessions end; at the next sign-in they first set a new password.
- **No administrator can sign in any more:** on the server \`docker compose exec docs python -m app.auth set-password <login>\`.
- There is no reset by mail.

## Administration

Administrators have their own menu entry **Administration** (next to Settings, also in the phone's *More* menu): [People](/admin/people) (create, administrator, active, reset password), [AI](/admin/ai), [Backup](/admin/backup), [Import](/admin/import), [Quarantine](/admin/quarantine), [Apps](/admin/apps), [Bank codes](/admin/bank-codes) and [Text recognition languages](/admin/ocr-languages). They get the messages about backups and integrity. At least one active administrator always stays.

With more than one person, shared **tags, correspondents, document types and workflows** are created, changed and deleted by administrators only; everyone uses them. The log shows each person only entries for documents and spaces they can read.

## Groups

Groups make access easier to organise when there are many people: under [Administration › People](/admin/people) › **Groups** an administrator creates a group (name, description), adds and removes people and gives the group **read** or **write** access to entities. Every member gets that access; if someone also has access of their own, the higher one counts. Taking a person out of a group (or deleting the group) takes the access away at once – lists, search, Ask, counts, export and the agent follow immediately.

- A **personal space** is opened to a group only by its owner: [Settings › General](/settings) › the space › *Share with a group*.
- **Sign-in service in front:** with \`DOCS_AUTH_PROXY=external\` (for example Authentik) a group can *take its members from the sign-in service*: whoever is in the group of the same name there is a member in Docs, checked at every sign-in. With \`authelia\` Docs is the source of truth and writes the group names into Authelia's user file (usable in Authelia's access rules).
- **OpenID Connect:** with \`DOCS_OIDC_ISSUER\` groups can take their members from there in the same way; members of the administrator group (\`docs-admins\`) become administrators. Both are checked at every sign-in.
- **Rights end at once:** removing a person from a group, a group from a space or a member from a space takes effect immediately; *Undo* gives the right back.
- **Limit with a sign-in service in front:** after *Sign out everywhere* or a password reset Docs refuses the service's sessions it has seen before. A session Docs has never seen (signed in at the service, Docs not opened yet) stays valid until it expires at the service (Authelia: \`session.expiration\` and \`inactivity\`).
`,"./en/reach.md":"# Reachable from outside\n\n![Ways in: ports and addresses, reverse proxy, sign-in service, Docs, services, cloud services](/help/architecture.png)\n\nRule: **open as little as possible.** Every port is published only on the address set for it in `.env`. Docker passes by the machine's firewall (ufw rules do not apply), so this address is the real limit – never `0.0.0.0` for the app.\n\n| Setup | Open to the internet | On the road |\n|---|---|---|\n| `single.env` | nothing | – |\n| `team-lan.env` | nothing | VPN |\n| `team-full.env` | 443 intake, 25 mail | VPN; scans, mail |\n| `exposed-caddy.env` | 443 app with Authelia | everywhere |\n| `exposed-npm.env` | 443 app with Authelia | everywhere |\n\n## How the parts connect\n\nThe picture above, from the outside in:\n\n- **Ports:** each has its own address in `.env`: 443 (and 80) for the proxy's public sites, 8443 for the home-network site on the LAN address, 25 for the mail receiver. The app's own port 8090 and the intake port 8091 stay on `127.0.0.1`.\n- **Reverse proxy:** Caddy or Nginx Proxy Manager takes https and passes on to Docs – for the public app only after Authelia said yes, together with the shared secret `DOCS_PROXY_SECRET`.\n- **Docs** serves the app, the API, MCP for AI tools and the desktop app's uploads. The intake port and the mail receiver have no network to Docs: they hand over files through a Unix socket that only takes intake. The agent container reaches Docs the same way, through its own socket and with a short-lived key.\n- **Inside:** the sandbox, the virus scanner and the AI reader sit in a network without internet; only Docs reaches the database. Services outside your network (AI providers, Microsoft 365, WebDAV, mailboxes) are used only where you set them up.\n- Every switch is a line in `.env`; the full list is in `.env.example` and in the README.\n\n## In the home network (Caddy)\n\nDocs signs in only over **https**; over plain http to the server it answers \"https required\". Caddy (profile `caddy`) gives the home network its own address:\n\n1. In `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` and `DOCS_LAN_BIND=` this machine's address in the home network (`hostname -I`, for example `192.168.178.20`).\n2. In the router's DNS (or the hosts file of each device): `docs.home.arpa` → that address.\n3. Open `https://docs.home.arpa:8443`. The certificate comes from Caddy's own certificate authority; install its root certificate once on every device. Fetch it with `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Settings › Security › Install certificate › CA certificate*; iPhone: open the file, install the profile, then switch it on under *General › About › Certificate Trust Settings*; Windows and macOS: import it as a trusted root.\n\nThis site has its own port (8443), published only on the LAN address. It does not rely on the client address: behind rootless Docker, Docker Desktop, Podman or IPv6 every connection can look as if it came from the home network.\n\nOnly in a network you trust completely: `DOCS_INSECURE_COOKIE=1` allows sign-in over plain `http://<machine>:8090` – password and session can then be read on the way.\n\n## On the road with a VPN\n\nYou set the VPN up yourself; Docs needs nothing for it:\n\n- **Fritzbox / router with WireGuard:** in the Fritzbox \"VPN (WireGuard)\", connect the phone by QR code. The phone can switch the VPN on by itself whenever it is not on the home Wi-Fi.\n- **Tailscale or Headscale:** on the phone and on the Docker machine. The home-network site listens only on the LAN address: let the machine advertise the home network as a subnet route, or set `DOCS_LAN_BIND` to its Tailscale address.\n\nIf Docs cannot be reached (VPN off, no network), the app opens anyway and asks about the VPN. Scans wait on the device; when the intake is public (`DOCS_INTAKE_URL`), the app also tries them over your personal intake link, and the banner says that they arrive there only once one did.\n\n## Only the intake public\n\nThe intake port takes scans and files with a personal code and shows nothing:\n\n1. In `.env`: profiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, random), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. In DNS: `in.your-domain.com` → your public address; in the router ports 80 and 443 to the Docker machine.\n3. Caddy fetches the certificate itself. Your personal link is under [Settings › Sources](/settings/sources).\n\nThe intake port itself stays on `127.0.0.1` (`DOCS_INTAKE_BIND`); only Caddy reaches it. It is never behind the sign-in service – the personal code is the key.\n\n## The whole app on the internet (Authelia)\n\nOnly with a sign-in service in front: **Authelia** (profile `authelia`) asks for the password **and** a second factor (authenticator app or passkey) before anything of Docs can be reached. At home the login card keeps working – same account, same password.\n\n1. Start from `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, the hosts `DOCS_APP_HOST` (the app) and `DOCS_AUTH_HOST` (Authelia's page) under one domain `DOCS_AUTH_DOMAIN`, and `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS for both hosts → your public address; router ports 80 and 443 to the machine. Then `docker compose up -d`; Authelia's keys are created by themselves.\n3. Open the app's address, sign in on Authelia's page as the administrator and set up the second factor. Authelia sends a confirmation code: by mail if `DOCS_AUTH_SMTP_*` is set, otherwise into a file – read the very first one on the server with `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nWithout a sign-in service (`DOCS_FORWARD_AUTH=off`) the public site refuses every request. Tunnels through other services (e.g. Cloudflare) are not planned: they break the encryption open.\n\n**Two things protect the way in:**\n\n- `DOCS_PROXY_SECRET` (make one with `openssl rand -hex 32`): only the sign-in step of Caddy or NPM sends it to Docs, and Docs takes a person from the proxy only together with it. A proxy host that lacks the Authelia snippet then shows the login card instead of handing out someone's account. Without the secret Docs does not start in this setup.\n- A domain of Authelia's own: `DOCS_AUTH_DOMAIN=docs.example.com` with the portal at `auth.docs.example.com`. Every site under the cookie domain receives Authelia's sign-in cookie – so not `example.com` when other things run there.\n\n**How long a sign-in lasts:** `DOCS_AUTH_INACTIVITY` (default 1h without a request), `DOCS_AUTH_EXPIRATION` (12h at most), `DOCS_AUTH_REMEMBER_ME` (3d with \"remember me\"; `-1` switches it off). When a sign-in has ended, the installed app goes to Authelia's page by itself and comes back to the page it was on.\n\n**Links with their own key:** the calendar subscription (`/calendar/…`) and the buttons in reminders (`/act/…`) pass Authelia, so the phone calendar can fetch the due dates from outside. Docs signs these links and they expire; whoever holds one can use it – renew the calendar link under [Settings › Reminders](/settings/reminders) if it got out. Some weeks before the calendar link ends, Docs reminds you.\n\n## People with Authelia\n\nNobody edits files: Docs manages the people and writes Authelia's user list itself.\n\n- **First administrator:** from `.env` at the first start.\n- **Add, switch off, make administrator:** [Administration › People](/admin/people), as always. Switched off means no sign-in at all, neither on the login card nor through Authelia; open sessions end.\n- **Password:** one password for both ways in. A change, or a reset by an administrator (one-time password), applies to both at once.\n- **Second factor:** each person sets it up on Authelia's page (link in [Settings › General](/settings)). Without mail, administrators find the codes under Administration › People › **Sign-in messages** and pass them on in person.\n- **In Docs:** spaces, entities, memberships, administrators. **At Authelia:** the second factor and the sign-in from outside.\n- **Mail address:** needed for everyone, because Authelia sends the codes for the second factor there.\n- **Reset, switching off, \"Sign out everywhere\":** Docs also ends the Authelia sessions it has seen. Limit: Authelia does not tell Docs when a session signed in, so Docs goes by when it first saw it. A session that did not reach Docs before, and its use at other sites under the same cookie domain, last until Authelia ends them – keep \"remember me\" short.\n- **Other services:** Authentik (as in the Werkbank) with `DOCS_AUTH_PROXY=external` and `DOCS_FORWARD_AUTH=authentik` – the people are then managed in Authentik, and Docs takes each person over at their first visit. A user directory with a web page such as LLDAP (own container) can stand behind Authelia or Authentik.\n\n## Nginx Proxy Manager\n\nProfile `npm` (example `exposed-npm.env`), managed in the browser at `http://127.0.0.1:81` on the machine (from elsewhere: `ssh -L 81:127.0.0.1:81 <machine>`). Its first sign-in `admin@example.com` / `changeme` is publicly known – change e-mail and password at once. Then three proxy hosts, each with \"Request a new SSL Certificate\", \"Force SSL\" and \"HSTS\", and under *Advanced* the text of the file from the `npm/` folder:\n\n| Host | Forward to | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| intake | `intake`, 8091 | `intake-advanced.conf` |\n\nThe configurator on the homepage lists these proxy hosts filled in with your names, the text for *Advanced* ready to copy.\n\n`docs-advanced.conf` also sends `DOCS_PROXY_SECRET` (`authelia-init` writes it from `.env` for NPM). Use it on every proxy host to `docs` that goes through Authelia; a host without it cannot name a person.\n\nNPM serves every host on its public port 443, so a home-network host there could be reached from the internet as well. At home use the Authelia address, or take Caddy, which serves the home network on its own port.\n\n## Sharing from the phone\n\nAndroid: the installed app and the installed intake app are in the share menu (Chrome, Edge, Samsung Internet; not Firefox); shared files wait on the phone until Docs or the intake port can be reached. iPhone: a shortcut every person builds once with their own intake link – it only needs the intake port, no VPN. Step by step: [Scanning with phone and PC › Sharing from the phone](/help/scan#sharing-from-the-phone).\n","./en/reminders.md":`# Reminders

Under [Settings › Reminders](/settings/reminders) you choose where reminders reach you: e-mail, push to the phone, Telegram, WhatsApp, ntfy, webhook. There is also a **calendar subscription** for the phone with all open due dates.

- Telegram, WhatsApp, ntfy and webhooks run over other people's servers; that is why messages there are **short** by default (no title, amount or names).
- Who gets a reminder is set in its **To** field (see below); each person gets it over their own channels, in the language they use Docs in (chosen under Settings › General; until then the installation's language, \`DOCS_LANGUAGE\`).
- A failed scheduled backup also reaches the administrators this way.
- The calendar address is the key to these dates: keep it to yourself. It works for a year (the page shows until when); **New calendar address** makes a new one at any time, and the old one stops working at once.

## Telegram: your chat ID

Telegram is offered once the administrator has created a bot (with [@BotFather](https://t.me/BotFather) in Telegram) and set its token as \`DOCS_TELEGRAM_TOKEN\`. The **chat ID** tells the bot whom to write to:

1. Open the bot in Telegram (the administrator tells you its name) and send it **/start**. A bot may only write to people who wrote to it first.
2. Find your chat ID, a number such as \`123456789\`. The administrator sees it in \`https://api.telegram.org/bot<token>/getUpdates\` after your /start (\`"chat":{"id":…}\`). Alternatively a bot such as @userinfobot answers with it – that is another service, so it learns your Telegram account.
3. Enter the number under [Settings › Reminders](/settings/reminders) › Telegram and press **Test**.

For a group: add the bot to the group, write something there, and use the group's ID (it starts with a minus, e.g. \`-100123456789\`).

## Reminders on a document

On every document, **Remind** sets a reminder for a day: with a short message and the **To** field. Docs sends it from 8 o'clock that day. A reply to a letter can bring its own reminder for the deadline.

## To: whom a reminder reaches

The **To** field exists for reminders on a document and for the "Remind" step of workflows.

- **People:** you and the people you share a space with (administrators: everyone).
- **A space:** either *everyone who may read* it, or *only who may write* in it.
- **A group:** its members.
- **The document's space** (workflows): the people of the space the document is in.
- Empty: the person who set it up. Workflows that come with Docs go to everyone who may write in the space, as before.

Docs works out who that is when it sends the reminder: whoever has left a group or a space by then gets nothing, whoever has joined gets it. A person named twice (in person and through a group) gets it once. Only people who may read the document are told about it; a person who may not is refused when the reminder is saved. To remind others you need write access to the document's space; reminding yourself only needs read access. Agents only propose reminders.

## Deadlines and appointments from the text

Besides the due date, Docs reads **notice deadlines**, **objection deadlines**, **expiry dates** (ID card, warranty, contract end) and **appointments** with their time from a document's text, by rules (“valid until”, “notice period: cancel by”, “appointment on … at 10:30”, “within one month of notification” counted from the letter's date). They show on the document page and in the stack's details with ✓ found or ? check.

- **Create reminder** makes a reminder some days before (two weeks for a notice deadline, a month for an expiry, one week for an objection, a day for an appointment) to the people in **To**; it then also appears in the calendar subscription. × dismisses one; it does not come back when the document is read again.
- **Search again** reads the text once more; **with AI** also asks the language model (its finds are marked ✦ and mostly to check).
- Documents you already have: **Search now** under [Settings › Reminders](/settings/reminders) looks at all of them in the background, by rules, optionally also with AI (one request per document).
`,"./en/scan.md":`# Scanning with phone and PC

Under [Scan](/scan) you photograph paper; Docs finds the corners, straightens and crops. You can adjust the frame with the magnifier and choose a filter (colour, grey, black and white). Several pages become one PDF. Docs takes shadows out and pulls folded and curled sheets flat. Where the edge of the sheet is not clear, the page says **Check corners**: tap it and move the corners if needed. Your photo is always kept too. With several pages **Straighten, next** leads straight to the next unclear one; ‹ › goes through all of them. All pages get the same white. If a sheet is cut off at the edge of the photo, or the photo is blurred or too dark, Docs asks for a new one: **Retake photo** replaces just that page. You can also leave it; what is missing stays white. **Series** is for many sheets: hold the camera over them, Docs takes the picture as soon as a sheet lies still and clear in sight, and works on in the background. All pages belong to one document until you tap **Next document**, which files it. Only a page with a problem says something. With creased sheets the frame shows the crease; the small white points on its sides can be moved too, a double tap removes one.

- **Take photo** opens the phone's camera (in embedded views sometimes the gallery).
- **Live camera** (on a PC) shows the camera picture right in the page and stays open for several pages.
- **On the PC:** drag photos into the field or use the webcam.
- Without a connection scans wait on the device and go up later. If Docs refuses one (too large, link no longer valid …), it stays under **Waiting scans** on this page with the reason: try again, save as PDF or delete.
- The original photos are kept next to the PDF; their metadata (EXIF) only if you choose so.

## QR code of a receipt

**Scan QR code** under [Scan](/scan) reads the QR code of a till receipt – with the camera where the browser can, otherwise from a picture you choose.

- **A link to a digital receipt:** Docs shows the address (host) and **Fetch receipt**. Only that click fetches the receipt – a request to the outside, only over https, never to an address in your own network (also not after a redirect), at most 20 MB. A PDF or picture lands on your stack like an upload (with the link as its source); a web page becomes a PDF when the administrator set up the PDF renderer (the page itself is kept as the original), otherwise it waits in the quarantine like every HTML file.
- **The TSE code of a German receipt** (KassenSichV, printed on paper receipts): Docs reads it without any request: date and time, gross amounts per VAT rate, total, cash or card, and the TSE's numbers. A scanned or uploaded receipt with this code gets date, total and the type *Till receipt* as found suggestions; a value you set stays. The code's signature is not checked.

## Sharing from the phone

### Android

Installed Docs (and the installed intake app) appear in the share menu of other apps: in the photo gallery, the file manager, the mail app, a PDF viewer. This works in **Chrome**, **Edge** and **Samsung Internet**: install the app there (*Install app* or *Add to home screen*) and open it once with a connection. **Firefox for Android cannot** – it does not support web apps as share targets (Web Share Target); install Docs with one of the other browsers for this, even if you otherwise use Firefox.

Docs accepts every file type it stores: PDF, images (also HEIC), Office and OpenDocument files, text, CSV, mails (\`.eml\`, \`.msg\`), ZIP and CAD files. Programs and scripts are not offered. Each file becomes a document of its own and goes through the same checks as an upload (virus scan, sandbox, quarantine). Docs reads the text of PDFs, pictures, mails and Office files itself; a PDF with a password waits for you to open it once (see [Search, filter, ask](/help/documents)).

**Full app (*Share › Docs*):**

- The shared files are first kept on the phone, then Docs opens with a short dialog: **title** (for a single file), **tags**, **space** (default: the stack of your personal space). *Send* sends with these details, *Send as it is* without them. **Closing the dialog (or *Later*) sends nothing:** the share stays under **Waiting scans** as "Shared – not sent yet", with *Send* and *Delete*.
- **Without a connection** (VPN off, no network): the share waits under **Waiting scans** on the [Scan](/scan) page and goes up as soon as Docs can be reached again. Nothing is lost.
- **Signed out or the sign-in has expired:** the share waits as well and goes up after you sign in – only under the account of the person last signed in on this phone, never under someone else's. If nobody was signed in, the next person who signs in is asked whether the shared files are theirs: *Yes, mine*, *No, not mine* (they stay for the next person) or *Delete*.
- **Shared text or a link** without a file (for example from the browser's *Share*) becomes a **note**: a small text document with the text and the link, searchable like any document. Text that comes along with files (for example a mail subject) is not stored; give the document a title in the dialog instead.

**Intake app (*Share › Docs intake*):** the installed personal intake link is a share target of its own – useful on the road when only the intake port is open. A short dialog names the files: *Send* sends them into your personal space (as soon as there is a connection; no tags, no space), *Delete* removes them from the phone; closing sends nothing – they stay under **Waiting scans**, not sent yet, with *Send* and *Delete*. Shared text becomes a note here too.

**Safety:** only a share from the share menu is taken (a form of another web site is not), and the dialog says which app the files came from – or that an app or page did not say; send only what you just shared yourself. Files Docs would not take (a type it does not store, or larger than its limit) are marked in the dialog and never sent; only *Delete* is offered for them. A share made after you signed out stays yours: it is never offered to the next person who signs in on this phone.

### iPhone and iPad: your own shortcut

Apple does not let web apps into the share menu (Safari web apps cannot be share targets). Instead every person builds a **shortcut** in Apple's *Shortcuts* app once – with their own intake link inside, which is why there is no ready-made shortcut to download. The link is the key to your stack: never share the shortcut or the link with anyone.

The action names are given as they appear on an iPhone set to English; they can also be found in the action search of *Shortcuts*.

**What the shortcut sends:** \`POST\` to your intake link \`https://<intake address>/i/<your code>\` (exactly the link, no addition), request body *Form* (multipart), field \`files\` of type *File*. Docs answers with \`{"accepted": 1, "errors": []}\`; a file not taken is listed under \`errors\` with \`status\` and \`message\` (\`202\` = held in the quarantine, \`409\` = already stored, \`422\` = refused, for example a program). Per request at most 20 files and 100 MB per file (set by the administrator: \`DOCS_INTAKE_MAX_FILES\`, \`DOCS_MAX_UPLOAD_MB\`), about 30 requests per minute (\`DOCS_INTAKE_PER_MINUTE\`).

1. In Docs, open [Settings › Sources](/settings/sources) and copy your **intake link** (field *Intake link*). If there is no link, the administrator has not made the intake port public (\`DOCS_INTAKE_URL\`, see [Reachable from outside](/help/reach)).
2. Open the *Shortcuts* app, tab *Shortcuts*, tap **+** (new shortcut) and name it "Send to Docs".
3. Tap the **ⓘ** (details) at the bottom and switch on **"Show in Share Sheet"**. At the top the shortcut now starts with **"Receive … input from Share Sheet"**: tap the types and leave only **Images**, **PDFs** and **Files** on. For *If there's no input* choose **Stop and Respond** (or "Stop").
4. Add the action **"Text"** and paste your intake link into it, for example \`https://in.example.com/i/AbCdEf…\`.
5. Add the action **"Repeat with Each"** and choose **Shortcut Input** as what to repeat with. This sends each shared file in its own request – one file or many work the same way.
6. Inside the repeat, add **"Get Contents of URL"**: as URL choose the variable **Text** (from step 4). Tap the arrow (*Show More*): **Method** *POST*, **Request Body** *Form*, *Add new field* › **File**, key \`files\`, value the variable **Repeat Item**.
7. Optional, after the repeat: **"Show Notification"** with the variable **Repeat Results** – it shows Docs' answer for every file (\`"accepted":1\` = arrived).
8. **Test:** in the *Files* app, share a small PDF › *Send to Docs*. The notification shows \`"accepted":1\`, and the document is on your [stack](/). The first time, iOS asks whether the shortcut may connect to your intake address: allow it.

- **Several files at once:** select them, share once; the repeat sends one after the other. More than about 30 files within a minute: some are refused with "Too many requests" – share those again a minute later.
- **Without a connection** the shortcut fails (*Get Contents of URL* reports an error) and **nothing waits** – unlike the apps, a shortcut has no queue. Share again later, or open the intake link in Safari: the intake app keeps scans and files without network and sends them later.
- **New intake link** (made under [Settings › Sources](/settings/sources), for example because the old one got out): the old link stops working at once; replace it in the *Text* action of the shortcut.
- **Photos:** iOS shares HEIC photos as they are; Docs stores them. Sharing a scan made with the camera works best as a PDF (in the *Files* app: *Scan documents*).

## Central scanner: shared inbox

An administrator marks a folder source as **shared inbox** under [Settings › Sources](/settings/sources) (for example the folder the office scanner writes to). Docs reads the **addressee** in the address block of each letter and compares it with the people and entities it knows, and with the ways of writing it learned before.

- **Sure** (one name clearly fits, no other): the document goes straight into that person's or entity's space; nobody else sees it.
- **Unsure:** it waits in the **[Shared inbox](/shared-inbox)**. One click on *To …* assigns it (with undo); Docs learns how that recipient is written in the address block (for example "Familie S.") – never the sender's lines – and after two identical assignments sends such letters there by itself.
- **Wrong recipient:** on the document, *Wrong recipient* sends it back to the shared inbox; such letters then always wait there.
- Who sees the shared inbox is a setting: **administrators only** (default) or **all members**. Nobody else ever sees its documents.

## Batch scans: separator sheets

Print the **separator sheet** under [Settings › Filing › Paper](/settings/filing) (seven languages; both sides carry the code) and put it between the documents in the scanner's feeder. With **Split at separator sheets** on a source ([Settings › Sources](/settings/sources); off by default, also for existing sources) each run of pages between two sheets becomes its own document – with the shared inbox each one finds its own recipient. The sheets are left out; the batch scan stays as the source document (filed) and is linked to the new documents. An ASN label on a document's first page is read from its QR code.

- **ASN sheets** ([Settings › Filing › Paper](/settings/filing)) are separator sheets that also carry a number: put one in front of a document, and a source with *Split at separator sheets* on (or **At separator sheets** in the Pages dialog) splits it off there and gives it that ASN – no label to stick on. Without splitting, the document takes the number and the sheet stays in it as its first page(s). Each sheet has its number on both sides; print one-sided or two-sided, the empty back of a one-sided sheet is left out.
- **Leave out blank pages** on a source drops pages without text and with an empty picture (the backs of a duplex scan); the scan itself stays unchanged as the source document. A blank page inside a letter can also be left out by hand under **Pages**.

## Personal drop folder

With **Personal drop folders** switched on (administrators, [Settings › Sources](/settings/sources)) Docs creates \`/consume/personal/<login>/\` for every active person. What lands there – for example from a scanner profile "Scan to Anna" – goes into that person's personal space; sub-folders become tags (\`Steuer/2026/beleg.pdf\` gets the tags *Steuer* and *2026*). Your folder is shown under [Settings › General](/settings). Links in the folder are refused, the path cannot be chosen, and the folder of a switched-off person is ignored.

## How Docs reads the recipient

- Only the **recipient's address block** counts: the lines right above the recipient's postcode line (the address window). The sender's letterhead, its one-line return address and the text of the letter never decide.
- A name in the text ("your doctor Bob Meier will be informed") makes that person a candidate at most.
- A learned way of writing decides alone only after **two identical assignments**; before that it is the first suggestion. *Wrong recipient* unlearns it.
- Everything learned is listed under [Settings › Learned](/settings/learned) and can be deleted there.
- With **all members** seeing the shared inbox, everyone can assign every document there to anyone, also to themselves – choose it only where that is fine.
- \`DOCS_CONSUME_DISPLAY\` (for example \`\\\\nas\\scan\`) shows the personal drop folders as people know them on the network.

## WebDAV intake

A folder for scanners that only know WebDAV, phone apps and file managers: switch it on under [Settings › Sources](/settings/sources) (*Make an app password*); there are the address, your user name and the app password.

- **Windows:** Explorer › This PC › *Map network drive* › the address (\`https://…/dav/\`, https only). Windows copies files up to 50 MB unless its WebClient limit is raised; Microsoft no longer develops this client.
- **macOS:** Finder › Go › *Connect to Server* (⌘K) › the address. **Linux:** Files › *Other Locations* › \`davs://…/dav/\`. **Scanners and phone apps:** WebDAV with the address, the user name and the app password.
- Every copied file goes through the normal intake into your personal space: checked, the quarantine for suspicious files, read; sub-folders become tags, or what *Folder levels* says (as the folder script: \`korrespondent,feld:Jahr\`).
- The folder never shows your archive: only the folders you made and what you copied in the last 10 minutes and that is still on the stack. Deleting such a file there moves the document to the trash; nothing can be opened or copied out.
- **New app password** ends the old one at once; *Switch off* ends the folder. After 10 wrong passwords an address waits 10 minutes.
`,"./en/security.md":`# Security

## Files from outside

- **Checked on arrival:** the content must match the file name; PDFs with JavaScript, actions on opening, embedded files or forms that send data, Office files with macros and archives with programs go to quarantine instead of onto the stack.
- **Sandbox (optional):** checks and reads every file from outside in its own container without internet, database or storage. If it does not answer, the file goes to quarantine.
- **Web pages (optional PDF renderer):** Docs never opens an HTML file in a browser itself. With the renderer (Gotenberg, its own container without internet) the page becomes a PDF with JavaScript off and nothing loaded from outside; the PDF is checked like a new file. Without it, or when it fails, the page goes to quarantine.
- **Without a sandbox:** Docs reads each file in a child process of its own with the sandbox's limits for memory and time; a file that reaches a limit is kept without text and with a note. Only on Windows does Docs read in its own process.
- **Quarantine:** files that look dangerous or could not be checked are kept aside, not filed. Administrators see them under [Administration › Quarantine](/admin/quarantine) with reason and source and **release** them (they become a document on the stack) or **discard** them. An AI agent may only propose a release; a person confirms it under [Tasks](/tasks). Files of the ERP appear there only as “file of the ERP”: administrators may discard them, only the ERP releases them.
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

- Three large buttons under the document: **File** takes the suggestions found for sure and files, **Later** puts the document at the back, **Trash** moves it to the trash. The next document is there at once.
- Every decision can be undone: the arrow **Undo** in the message, **Z** or Ctrl/⌘+Z; the document is back on top. **Later** changes nothing about the document, so it shows no message.
- Filing takes only the values found for sure; suggestions marked "please check" stay open until you take them.
- **Dates:** the date of the letter is the one after the place ("Berlin, 3 March 2025"), after "Date:" or alone in the head – not a due date, a period, a birth date or "your letter of …". Month names are read in all seven languages, Chinese and Japanese dates too. A date like 03/04/2025 is read in the order of your country ([Settings › General](/settings) › Country: month first in the USA, day first in most of Europe); until a country is set there, such a date is marked "please check".
- **Swiping on the phone** leafs through the stack and decides nothing: to the left comes the next document, to the right the one before, from the first one the last one scanned. There is no animation: the card does not move under your finger, and the screen does not scroll. On first use a short hint above the buttons says what to do (× closes it).
- With a keyboard (the card or the page focused, not while typing in a field): **→** or **↵** files, **←** later, **Del** trash, the digits **1–9** take single tag suggestions.

## Why these suggestions?

Below the suggestions, *Why these suggestions?* names for each one where it comes from: its **matching rule**, its **name** in the text, or the **words Docs learned** in this space – with *Show*, which opens the entry under [Settings › Learned](/settings/learned), where you can delete it. See [What Docs learned](/help/learned).

## Changing values and tags

A tap on a value (amount, due date, type, correspondent …) takes the suggestion; a second tap or the pencil ✎ opens it for editing. ↵ or leaving the field saves, Esc cancels. Changed values carry "✎ by you". A tag's name does nothing when tapped: **×** next to it removes the tag (with Undo), **+ Tag** or the field *Add tag…* adds one.

**Always a tile:** correspondent, type, date and amount always have one; without a suggestion it is empty and dashed (**+ Correspondent**), and a tap opens the field – correspondent and type offer the existing ones, a new name is created. An amount may carry its currency (“120 CHF”). Above the tiles, **Space** moves the document to another space you may write in (shown only when there are several; the suggestions are made anew for that space), and **Object** gives it an object of its space – a house, a car – by setting the object's tag (**No object** takes it off). Both with Undo. On a phone this is in the *Details* sheet.

## Large view

A tap on the page shows the document large inside the app, with every page and zoom; from there it also opens in a new tab or downloads. On the phone the button at the top right of the page switches between full width (the page can then be moved up and down) and full height.

## Turned pages and look-alikes

- **Page seems turned:** before Docs reads a scan it checks the orientation; when it is sure, it reads the page upright and asks *Turn* or *Leave* (one line on the card, both with Undo). **Pages** (in the details) turns any page by hand or splits the document – the original file is never changed.
- **Looks like …:** a document that looks like another one of the space (same correspondent, date and amount, or almost the same text) says so. *Check* shows it: open the other one, mark **Not a duplicate**, or move this one to the trash. Docs never deletes a duplicate by itself.
- **Incomplete scan:** when a bundle was scanned again because a sheet was missing, Docs compares the pages (their text and numbers, or the page picture when there is no text) and says so on both: “every page is also in …, there also page 3”. *Trash the incomplete one…* shows what is carried over to the complete one (tags, type, correspondent, fields, ASN, note, reminders) and asks where both have different values; then the incomplete one goes to the trash, with Undo. **Not incomplete** removes the hint. Nothing happens by itself.

## On the phone and in narrow windows

The page fills the top of the card; below it the title, one line with the values that fit (correspondent, date, amount, type …), the tags and the suggested tags as chips and the three buttons. The chips fill the width – one row on a phone, up to two in a wider window; **×** removes a tag, a tap on a suggestion (**+ Name**, dashed) takes it, both with Undo; what does not fit is behind **+N**. A tap on the values (**Details**), on **+N** or on **+ Tag** opens everything in a sheet: all values, all tags, the tag suggestions and why they were made. Long titles and tag names end in "…".

Unknown words are never created silently; new tags only appear when you take them.

**Page width on a wide card:** drag the line between the page and the fields to make the page wider or narrower (← → with the line focused); a double-click gives back the automatic width. The browser remembers it.
`,"./en/start.md":`# Getting started

Docs keeps your paper and files. Everything new lands on the **stack** first; there you check the suggestions and file. You find things by **search, tags and views** – there are no folders.

- **Bring in:** the Upload button, drag files into the window, scan with the phone, mail to your address, a mailbox, a network folder, or an import from Paperless-ngx or Papra.
- **File:** on the [stack](/) take the suggestions (key ↵) or correct them.
- **Find:** search at the top – also as a question ("When does the car insurance end?") – or open a view under [Documents](/documents).
- **Do:** [Tasks](/tasks) shows what is due (for example unpaid invoices with a due date).
`,"./en/stats.md":`# Statistics

The page [Statistics](/stats) (side bar, on the phone under *More*) shows numbers and charts of your archive – only of the documents you may read. Every tile, every bar and every month opens the document list with exactly those documents.

## What the page shows

- **Tiles:** documents in the period, due in 30 (and 90) days, overdue and still *unpaid*, the stack with its oldest document, the storage of the originals.
- **Documents per month:** by document date and by the day they came to Docs; per year for more than three years. With the mouse or the arrow keys you see a month's numbers, a click or Enter opens its documents.
- **By type, top correspondents, top tags:** as bars, longest first.
- **Amounts per currency:** the sum per month or year, with the credit notes.
- **Stack:** how long the documents have been waiting there.
- **Recognition:** how often a learned suggestion was taken rather than changed (see [Learned](/help/learned)), and where the text came from – text layer, text recognition or AI text recognition.
- **As table:** every chart also comes as a table with links, for screen readers and for copying.

## Period and space

At the top you choose a **space** (or all) and the **years** of the document date; by default last year and this year, *All years* takes everything. With a period, documents without a date drop out, as in the list's date filter. Stack, due dates, storage and recognition show how things are now and depend on the space only.

## How it counts

- A parent tag also counts the documents of the tags below it, each document once – as the list's tag filter does.
- Amounts are never added across currencies. A **credit note** counts negative, a **payment reminder** not at all (it repeats an invoice), as in an object's costs.
- The trash and the shared inbox do not count.
- For very large archives Docs keeps the numbers for up to a minute; a small archive is always counted afresh.

## More colour

Under [Settings › General](/settings) set **Colour** to *Colourful* (default *Subtle*, per browser): document types get a colour, tags tint their chips, the menu icons turn colourful, tiles and headings get a colour bar, and on the stack found values are tinted green and those to check yellow. The colours come from the chosen colour scheme; text keeps the text colour so it stays easy to read.
`,"./en/workflows.md":`# Workflows and tasks

Workflows are a toolbox: **when** something happens **and** conditions hold, **then** actions run. Set them up under [Settings › Workflows](/settings/workflows); with several people administrators change shared workflows.

- **Triggers:** a document comes in, is filed, a tag is set, a date comes near, a rhythm (daily, weekly, monthly), a button, a **value changes** (choose which: tags, type, correspondent, amount, a date, an own field …; saving the same values is no change, and a workflow's own change never starts it again).
- **Conditions:** type, tags, correspondent, amount, due date, status, way in (*source*), **mailbox** (the name of the mailbox a mail came from, e.g. *Sent*), text and your own fields. On *document comes in* the type is often only suggested – for "mailbox is Sent and type is invoice" use *is filed*.
- **Actions:** add or remove tags, set a field (for example today, today+14, the suggestion), remind (with a **To** field: people, a space, a group or the document's space, see [Reminders](/help/reminders)), write to the log.
- **Buttons** (for example "Paid") appear on every document their conditions fit – also as a link in reminders.
- Templates out of the box: *Detect invoice, Remind before due date, Paid*; switched off *Unprocessed documents* and *Destroy paper*.
- **Apply to existing documents** (on a saved workflow) runs its actions on the documents already there that meet its conditions: first a preview, then one batch that can be undone; no messages go out for old documents, a remind step only sets its task tag.
`,"./es/ai.md":`# IA y agente (suscripción)

En [Administración › IA](/admin/ai) eliges un servicio para cada tarea: **sugerencias, preguntas, respuestas a cartas, reconocimiento de texto, búsqueda semántica**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio.
- **Agente (suscripción):** Claude Code, Codex u OpenCode con tu suscripción en lugar de una clave de API. Se instala e inicia sesión directamente en los ajustes (terminal con un enlace en el que se puede hacer clic). El agente no tiene acceso a shell ni a archivos; con las herramientas de Docs actúa como la persona que pregunta y solo ve lo que ella puede ver. Borrar, mover, compartir, cambiar derechos y las demás herramientas cuya descripción dice «recorded as a proposal» se convierten en propuestas que confirma una persona; los demás cambios – campos, texto y etiquetas de un documento, objetos y sus costes – se hacen directamente; las herramientas solo para personas se rechazan. Una suscripción es personal.
- **Qué puede hacer el agente y qué no:** puede responder, leer imágenes de páginas para el reconocimiento de texto y, con las herramientas de Docs activadas, buscar, leer y cambiar en Docs como la persona que pregunta (algunos cambios solo como propuestas, ver arriba). No puede ejecutar comandos, leer, escribir ni modificar archivos, consultar la web ni buscar en ella, ni iniciar subagentes propios. Claude Code lo recibe en cada sesión; para Codex y OpenCode, Docs escribe ajustes fijos en su carpeta personal antes de cada inicio (los cambios allí se sobrescriben), mantiene Codex en solo lectura y rechaza cualquier solicitud de permiso que no sea para las herramientas de Docs. En el contenedor del agente, Codex tiene además un archivo de directivas protegido que solo permite el modo de solo lectura. Codex sigue mostrando al modelo su herramienta para editar archivos, pero cada cambio necesita un permiso, que Docs rechaza. Donde Docs no puede confirmar la restricción (una versión no comprobada, una herramienta que aún se ofrece, un comando de agente propio), Administración › IA muestra un aviso.
- **Su propio contenedor:** con Compose, el agente se ejecuta en el contenedor \`agent\` (añade el perfil \`agent\` a \`COMPOSE_PROFILES\`), sin los datos, la base de datos ni el \`.env\` de Docs. Docs solo inicia allí los comandos fijos (ejecutar, instalar, iniciar sesión, cerrar sesión, estado); con las herramientas de Docs activadas, el agente solo llega a ellas con un token de corta duración. Sin Compose (para probar, Windows) se ejecuta dentro de Docs, junto a sus datos; la página de ajustes lo indica.
- Los servicios fuera de tu red solo funcionan después de que confirmes que el contenido de los documentos se envía allí.

## Herramientas de IA en este equipo (aplicación de escritorio)

El Docs propio de la aplicación de escritorio no trae modelos de IA: se puede elegir entre los proveedores externos, un servicio propio (un Ollama o LM Studio que ejecutas tú, como *servicio propio*) y los agentes de tu suscripción; los servicios de Compose no se ofrecen allí.

Con la [aplicación de escritorio](/help/desktop) en el modo *Solo este equipo*, las herramientas de IA locales llegan a Docs por MCP en \`http://127.0.0.1:<puerto>/mcp\` con una clave. La aplicación muestra la dirección, la clave y ajustes listos para Claude Code (\`claude mcp add …\`), Claude Desktop y otros clientes MCP en *Este equipo › Conectar herramientas de IA*; **Renovar token** deja fuera la clave antigua. Esta clave sirve **solo para herramientas de IA (MCP)** y actúa como el primer administrador (en la aplicación: tú) con los mismos derechos. Las herramientas solo para personas (contraseñas e inicio de sesión, dispositivos, importaciones y restauraciones, ajustes como la IA, la recepción de correo y la comprobación de integridad) se rechazan. Borrar, mover, fusionar, compartir, cambiar derechos y las demás herramientas cuya descripción dice «recorded as a proposal» se convierten en propuestas que confirmas en Docs; cualquier otro cambio – campos, texto y etiquetas de un documento, etiquetas y nombres nuevos, objetos y sus costes – se hace directamente. En un servidor Docs también acepta una clave así cuando un administrador define \`DOCS_AI_TOKEN\` (al menos 20 caracteres). No abre nada más de Docs (la aplicación tiene su propia clave para la ventana y las subidas). Guárdala como una contraseña.

Los agentes de tu suscripción (Claude Code, Codex, OpenCode) funcionan en este modo dentro de Docs y necesitan **Node.js** en el equipo; la aplicación no lo trae. Si falta, [Administración › IA](/admin/ai) lo indica: instálalo desde [nodejs.org](https://nodejs.org/).

## Todo por la API y MCP

Cada función de Docs es accesible por la API (REST, \`/api/v1\`, descrita en \`/docs\`) y por MCP (\`/mcp\`), con los mismos permisos que en la app. Las herramientas de IA actúan como la persona para la que trabajan; eliminar y los cambios que afectan a permisos o a otras personas quedan como propuestas. Solo unas pocas rutas no pueden ser funciones propias (el inicio de sesión con la cookie del navegador, las descargas y subidas de archivos como flujo, el puerto de entrega); el README las enumera.

## Skill para agentes de IA

Docs incluye un skill que enseña a los agentes de IA a trabajar bien con él: qué pueden hacer y qué se convierte en una propuesta, cómo buscar, cómo clasificar documentos sin enseñar a Docs reglas erróneas, los costes de los objetos, los ficheros bancarios – y no sumar nunca importes en monedas distintas. Los clientes MCP lo obtienen del propio Docs: como recursos \`docs://skill/…\`, como prompt \`docs_skill\` (un comando de barra en muchos clientes) o con la herramienta \`agent_skill\`; el agente de tu suscripción ya lo tiene. Para Claude o Claude Code, descárgalo en [Administración › IA](/admin/ai) (*Descargar skill*) y añade el ZIP como skill.

## IA en el documento

- **Preguntar:** en un documento, **Preguntar** abre una conversación con la IA sobre él; en la lista de documentos, marca hasta 20 documentos y elige **Preguntar sobre estos documentos**. Las preguntas de seguimiento mantienen el contexto. La respuesta cita los pasajes que usa como [1], [2] (con la página cuando Docs la conoce); un clic abre el documento. Solo van al modelo los documentos que puedes leer; los documentos largos se reducen a los pasajes que mejor encajan con la pregunta (la respuesta lo indica). La conversación se queda en tu pestaña del navegador; Docs no guarda nada de ella.
- **Campos propios:** en [Ajustes › Clasificación](/settings/filing) › Campos propios, marca **La IA puede sugerir** en un campo y añade, si quieres, una indicación de qué buscar. Al leer un documento, la IA propone valores para los campos vacíos de su espacio, comprobados según el tipo (una selección debe ser una de sus opciones, una fecha una fecha). Aparecen como sugerencias ✦ bajo el campo: un clic acepta una. Un valor puesto por ti, un flujo de trabajo, un nombre de carpeta o una marca de correo nunca se sustituye. **Sugerir campos** en el documento, o como acción por lotes para muchos documentos, vuelve a preguntar; los valores que pusiste en otros documentos del espacio sirven de ejemplo, así una corrección enseña a la siguiente sugerencia.
- **Plazos:** consulta [Recordatorios](/help/reminders); allí, **con IA** pregunta también al modelo.
- **Indicaciones para la IA:** en [Ajustes › Clasificación](/settings/filing) › Indicaciones IA, textos breves por espacio y/o tipo de documento, p. ej. «Las facturas de Stadtwerke X son siempre de electricidad». Entran en cada consulta sobre un documento así (sugerencias, campos, plazos, preguntas). Con varias personas solo las cambian los administradores; los agentes solo pueden proponer un cambio. Forman parte de la copia de seguridad.
- Se aplican las reglas de siempre: un servicio fuera de tu red solo recibe documentos tras confirmarlo en [Administración › IA](/admin/ai), y un agente actúa con los derechos de quien pregunta.
`,"./es/apps.md":`# Aplicaciones

Otras aplicaciones de la suite guardan sus archivos en Docs – sobre todo MiniERP (facturas, albaranes, los documentos de artículos y proyectos), y también Vereinsheim o una aplicación de alquileres. La aplicación guarda una referencia y una vista previa, Docs guarda el archivo (versiones, control de seguridad, texto, conservación). Todas las aplicaciones se conectan igual y siguen siendo dueñas de sus registros.

## Tokens de servicio

- Una aplicación accede a Docs con un **token de servicio** propio. Actúa como la aplicación, no como una persona: solo alcanza los documentos de esa aplicación y ninguno suyo, y no puede cambiar personas, ajustes ni permisos.
- Los administradores crean uno en [Administración › Aplicaciones](/admin/apps): aplicación (por ejemplo \`erp\` o \`vereinsheim\`) y una etiqueta. El token se muestra **una sola vez**; déselo a la aplicación (por ejemplo en su \`.env\`). Docs solo guarda una huella.
- **Revocar** lo anula de inmediato. Un token también puede venir del entorno del servidor (\`DOCS_APP_TOKENS\`); la página muestra qué aplicaciones tienen uno, nunca el token. Los nombres \`docs\` y \`system\` están reservados.

## Conectar una aplicación

- Quién puede leer los documentos de una aplicación lo decide la aplicación. Docs le pregunta a través de su **enlace**: la dirección de la aplicación y un token de permiso de lectura que la aplicación da para Docs. Docs envía a cada aplicación solo su propio token y solo le pregunta por sus propios documentos.
- **La aplicación registra su enlace ella misma**, con su token de servicio: envía a Docs su dirección y el token (\`POST /api/v1/apps/links\`), y se avisa a los administradores. Así ningún administrador de Docs puede dirigir el enlace de una aplicación a un servidor propio. El token se guarda cifrado y no se vuelve a mostrar; una dirección nueva requiere de nuevo el token. Solo si el servidor define \`DOCS_APP_LINKS_ADMIN=1\` pueden los administradores definir enlaces ellos mismos en [Administración › Aplicaciones](/admin/apps).
- El servidor también puede definirlo en su entorno: \`DOCS_APP_ERP_URL\` y \`DOCS_APP_ERP_CAN_READ_TOKEN\` para la aplicación \`erp\`, y lo mismo con el nombre de la aplicación en mayúsculas para cualquier otra (\`DOCS_APP_VEREINSHEIM_URL\` …). Ese enlace se muestra en la página, pero solo se cambia en el servidor.
- **Probar** en la tarjeta de una aplicación le pregunta por un registro inventado e indica si respondió como se acordó, rechazó el token o no es accesible.
- **Quitar enlace** deja de preguntar a la aplicación al instante: nadie ve sus documentos en Docs hasta que se vuelva a definir el enlace.
- Con un enlace al ERP, Docs es el servicio de archivos del ERP: el correo llega a través del ERP y Docs deja de recoger sus propios buzones. Definir ese enlace en la página pide confirmación antes e indica el número de buzones; al quitarlo se vuelven a recoger. Los enlaces de otras aplicaciones no afectan al correo de Docs.
- Personas, grupos e inicio de sesión no se comparten a través de Docs: un servicio de inicio de sesión común (como Authentik) da a cada uno una cuenta para todas las aplicaciones, y cada aplicación conserva sus propios permisos.

## Quién ve los documentos de una aplicación

- La aplicación es dueña de sus registros, así que Docs no guarda permisos sobre ellos. Cuando abre un documento de una aplicación en Docs, **Docs pregunta a la aplicación** si puede leer ese registro; sin respuesta en tres segundos, la respuesta es no. Si la aplicación no responde, Docs no vuelve a preguntarle durante cinco segundos – a las demás aplicaciones se les pregunta como siempre. Por lo demás, nadie puede compartir el espacio de una aplicación con personas o grupos, tampoco los administradores; la única excepción es el punto siguiente.
- Una aplicación puede permitir que Docs conceda **la lectura mediante grupos** (Vereinsheim lo hace, el ERP no). Entonces un administrador abre los documentos de esa aplicación a un grupo en [Administración › Personas](/admin/people): sus miembros leen **todos** los documentos de la aplicación directamente en Docs, sin preguntar a la aplicación, y los encuentran a la izquierda en «Documentos: …». Nadie tiene este derecho de entrada, tampoco los administradores; no permite modificar ni borrar. Si se retira, termina al instante.
- Un documento de una aplicación es **de solo lectura** en Docs: se modifica y se borra en la aplicación. Los flujos de trabajo, los cambios en muchos documentos y los agentes de IA no lo tocan.
- Los documentos de las aplicaciones no están en su pila ni en sus listas; los abre desde la aplicación. Los agentes y clientes de la API los encuentran con el filtro de lista \`owner_app\` (por ejemplo \`owner_app=erp\`) – con sus permisos, y solo los que la aplicación le deja leer.
- Sin enlace (dirección y token) nadie ve los documentos de una aplicación en Docs, tampoco los administradores, salvo mediante un grupo como se indica arriba.
- Sin inicio de sesión (\`DOCS_AUTH=none\`) Docs nunca pregunta a una aplicación: los permisos de una cuenta de la aplicación no deben ir a cualquiera que llegue a Docs. Entonces solo la propia aplicación lee sus documentos; [Administración › Aplicaciones](/admin/apps) lo indica.
- Un documento que la aplicación ha borrado también desaparece para usted en Docs, incluida la papelera; solo la aplicación puede recuperarlo.
- Las etiquetas, corresponsales y tipos que pone una aplicación son datos maestros compartidos: todos ven sus nombres, aunque solo estén en documentos de la aplicación (los números solo cuentan lo que usted puede leer). Los términos confidenciales no deben ir en las etiquetas de una aplicación.

## Primero el archivo, después la referencia

- La aplicación guarda primero el archivo en Docs y después su registro. Cuando su propio paso ha funcionado, **confirma** el archivo en Docs.
- Un archivo que la aplicación no confirma en 24 horas (\`DOCS_APP_BIND_HOURS\`, igual para todas las aplicaciones) va a la papelera, para que no quede nada a medias. Una confirmación tardía lo recupera; un archivo que la propia aplicación borró se queda en la papelera.
- Las nuevas versiones de un archivo se añaden al mismo documento; las versiones anteriores no cambian.
- Los archivos que retiene el control van a la [cuarentena](/admin/quarantine). Los administradores solo ven allí los archivos de una aplicación como «archivo de la aplicación» (por ejemplo «archivo del ERP»), sin nombre ni referencia, y pueden descartarlos pero nunca liberarlos: lo decide la aplicación con su token, con un motivo que queda en el historial.
- Cuando la comprobación de integridad encuentra que falta o ha cambiado el archivo de un documento de una aplicación, su informe solo nombra el documento de la aplicación (por ejemplo «documento ERP») con el id y el tipo de registro (por ejemplo \`purchase_doc\`), nunca el título. Lo mismo vale al comprobar una copia de seguridad.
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

Todo está en [Administración › Copias de seguridad](/admin/backup) (administradores).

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

## Cifrado de archivos

Docs puede guardar sus archivos cifrados en el disco: originales, vistas previas, copias y cuarentena. Todo funciona como antes. En instalaciones nuevas está activado; en una existente lo activa aquí un administrador. Los archivos presentes se convierten en segundo plano y siguen siendo legibles; al desactivarlo se descifran de nuevo.

- **La clave** es \`files.key\` en la carpeta de datos, o \`DOCS_FILES_KEY\` en \`.env\`. **Guarda una copia en otro lugar: sin ella los archivos se pierden.** Las copias de seguridad no la necesitan.
- **Sin cifrar:** los textos, los títulos y el índice de búsqueda en la base de datos, las copias de seguridad, la carpeta de exportación y los archivos que esperan en carpetas vigiladas.
- **Protege** la carpeta de archivos en un NAS u otro disco, y sus copias, mientras la clave no esté al lado. Contra el robo del equipo solo protege un disco cifrado.
- **Sin Docs**, el script \`tools/docs-decrypt.py\` lee los archivos con la clave.

## Carpeta de exportación

![La carpeta de exportación en Administración › Copia de seguridad](/help/export-folder.png)

Además de las copias de seguridad, Docs puede mantener al día por sí mismo una **carpeta de exportación** (Administración › Copias de seguridad › Carpeta de exportación): los originales bit a bit (de cada documento su versión más reciente: un formulario rellenado, tal como se rellenó), nombrados según un patrón como \`{space}/{year}/{date}_{title}\`, un \`index.html\` para buscarlos sin conexión en cualquier navegador, \`index.csv\` y \`docs.json\`. Si quieres, copias en \`archive/\`: los documentos con páginas giradas tal como se muestran, o un **PDF con búsqueda** de cada documento, girado como se muestra y con una capa de texto invisible en las páginas escaneadas (las imágenes de las páginas quedan como están). Se ejecuta cada pocos minutos cuando algo ha cambiado y solo escribe lo que ha cambiado; los documentos movidos a la papelera o unidos a otro salen de ella, y los archivos que pongas tú allí se quedan (salvo \`index.html\`, \`index.csv\` y \`docs.json\`, que escribe Docs). Contiene los documentos de todos los espacios: compártela solo con personas que puedan verlo todo. No es una copia de seguridad: sin papelera, sin versiones anteriores, sin restauración. La carpeta la fija quien gestiona Docs (\`DOCS_EXPORT_DIR\`, en Compose \`./export\`).

## Restaurar

- **En la app:** «Restaurar» junto a un conjunto recupera todos los documentos que faltan aquí, con los mismos ids, etiquetas, texto y estado de papelera. No se sobrescribe ni se elimina nada. Lo que una instalación recién iniciada ya tiene (etiquetas, tipos de documento y tipos de objeto integrados, el primer administrador) se asocia por su nombre en lugar de duplicarse; las filas que no se pueden restaurar se enumeran después de la restauración.
- **Volver por completo a un estado** (sustituirlo todo): detén Docs, vacía el volumen de datos y ejecuta \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Con SQLite se usa la copia de la base de datos; con PostgreSQL todo se reconstruye a partir de \`docs.json\`. Para un conjunto diferencial, indica el conjunto diferencial; su conjunto completo debe estar al lado.
- **En otro sitio:** \`docs.json\` y \`SPEC.md\` describen todo lo que otro programa (o una IA) necesita para hacerse cargo de los documentos.

## Qué más contiene un conjunto

Además de los documentos, un conjunto contiene lo que Docs aprendió ([Ajustes › Aprendido](/settings/learned): palabras de sugerencia por espacio, destinatarios de la bandeja común, categorías de coste de los objetos) y las listas de correo entrante; tras una restauración, las sugerencias y la bandeja común funcionan como antes. Los inicios de sesión, las claves de agente y de dispositivo, los enlaces de entrega, los calendarios suscritos y las direcciones de correo secretas nunca se restauran como válidos: todos vuelven a iniciar sesión y crean enlaces nuevos. El conjunto está completo también sin la copia de la base de datos (PostgreSQL): cada tabla está en \`data/\` y las personas inician sesión con su contraseña. Las contraseñas guardadas de buzones, orígenes e IA siguen cifradas con la clave de la instalación, que no está en el conjunto: guárdela aparte; sin ella hay que volver a introducirlas. Los documentos abiertos con contraseña vuelven con su copia desbloqueada (sin contraseña); las contraseñas de PDF recordadas están en el conjunto solo cifradas y, tras restaurar en otra máquina, solo funcionan con la misma clave de instalación. Las páginas web y los archivos de Office vuelven con el PDF que la conversión hizo de ellos; tras una restauración no hace falta la conversión.

## Contratos y cuentas retirados

Los contratos y las cuentas han salido de Docs (corresponden al ERP). En el primer arranque tras esa actualización, Docs escribió todos los contratos, valores, cuentas, apuntes, vínculos de pago y ficheros de transferencia en \`removed-contracts-accounts-<fecha>.json\` en su carpeta de datos y los quitó de la base de datos; los ficheros de extractos siguieron siendo documentos. Cada copia de seguridad creada desde entonces lleva ese fichero en \`removed/\`, para que MiniERP u otro programa pueda hacerse cargo de los datos. Una restauración vuelve a poner el fichero en la carpeta de datos, para que las copias siguientes lo sigan llevando; una copia anterior a la actualización no importa sus contratos y cuentas, sino que escribe sus filas en un fichero así y lo indica.

## Actualizaciones

Antes de que una actualización cambie la base de datos, Docs crea por sí mismo una copia de seguridad (\`…_before-update-<de>-to-<a>\`); una instalación nueva y vacía no la necesita. Si esa copia falla – disco lleno, una carpeta en la que Docs no puede escribir –, Docs no arranca y explica el motivo en su registro; un administrador libera espacio o repara la carpeta (o, solo con una copia propia, arranca una vez con \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\`). Esta página muestra la última actualización y su copia. Los nombres antiguos de ajustes en \`.env\` siguen valiendo con un aviso en el registro. Tras una actualización, cada persona ve una vez las **Novedades**.
`,"./es/desktop.md":`# Aplicación de escritorio

La aplicación de escritorio para **Windows, Linux y macOS** muestra Docs en su propia ventana y añade lo que un navegador no puede: **carpetas vigiladas**, **Enviar a › Docs**, el **escáner** y un icono en el **área de notificación**. Funciona en uno de dos modos, elegido en el primer inicio:

- **Conectar con un servidor Docs:** Docs funciona en un servidor, un NAS o en tu empresa; la aplicación es un cliente. Elígelo si Docs ya está instalado en algún sitio o lo usan varias personas.
- **Solo este equipo:** la aplicación inicia su propio Docs en segundo plano: sin servidor, sin Docker, sin inicio de sesión. Los documentos se quedan en tu carpeta de usuario. Elígelo para probar Docs o si solo tú lo usas en este PC. Ver [Pasar a un servidor](/help/desktop#pasar-a-un-servidor).

![Los dos modos de la aplicación de escritorio: conectada a un servidor Docs o solo este equipo](/help/desktop-modes.png)

## Perfiles

Cada cuenta del equipo tiene sus propios ajustes. Si varias personas comparten una cuenta, añadid un **perfil** por persona: cada uno con su dirección de Docs, su propia conexión y sus propias carpetas vigiladas. Los perfiles se cambian en la ventana y en el área de notificación; un archivo de la carpeta de un perfil solo va al Docs de esa persona.

Los perfiles separan sesiones y carpetas, pero **no son una barrera de seguridad**: quien use esta cuenta del ordenador puede abrir todos los perfiles; donde importe, da a cada persona su propia cuenta. En macOS 14 y posteriores cada perfil tiene su propio almacén del navegador; en macOS anteriores todos comparten uno, así que cambiar de perfil cierra la sesión del otro en su ventana. **Quitar un perfil** borra sus archivos que aún esperan en la aplicación (Enviar a, escaneos aún no enviados) y su sesión en la ventana, y termina su clave en Docs – más tarde, en cuanto Docs esté accesible, si ahora no se puede.

## Conectar

En un perfil de servidor, la aplicación abre Docs; inicia sesión como siempre. Docs pregunta entonces **¿Conectar la aplicación de escritorio?** y muestra un código; la aplicación muestra el mismo. Tras **Conectar**, la aplicación recibe su propia clave: **solo puede dejar archivos en tu espacio personal** y preguntar cuáles de sus archivos tiene ya Docs, nada más (no busca; lee solo si permites *Archivo como unidad*, ver abajo). En [Ajustes](/settings) › *Aplicación de escritorio* ves tus aplicaciones conectadas y quitas una con **Desconectar**; *Cerrar sesión en todas partes* y el restablecimiento de la contraseña también las terminan. La clave se guarda en el llavero del sistema.

Con un servicio de inicio de sesión delante (Authelia), solo las rutas de subida de la aplicación lo atraviesan; Docs comprueba la clave por sí mismo. Con Authentik, añade \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\` y \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` como rutas sin autenticación.

Una clave que no se usa durante un año termina sola; cada subida la renueva. Los administradores ven allí las aplicaciones de escritorio de todas las personas y pueden desconectar cualquiera. Volver a conectar un perfil termina su clave antigua. Una dirección con \`http://\` fuera de este ordenador y de tu red doméstica solo se acepta tras una advertencia clara: documentos y clave cruzarían la red sin cifrar – usa \`https://\`.

## Carpetas vigiladas

Un perfil vigila tantas carpetas como quieras; propone \`Documentos/Docs/<nombre>\`, **Añadir carpeta…** añade más. Los archivos nuevos que contienen van a Docs. Cada carpeta tiene sus propios **ajustes**: etiquetas para cada archivo, un corresponsal, un tipo de documento, campos propios (\`Nombre=Valor\`) y los **niveles de subcarpetas**: vacío, cada nombre de subcarpeta se convierte en etiqueta; si no, como en el script de carpetas, p. ej. \`korrespondent,feld:Jahr\` convierte \`Stadtwerke/2026/factura.pdf\` en un documento del corresponsal *Stadtwerke* con el campo *Jahr* = 2026.

- **Dejar los archivos donde están** (lo predeterminado para una carpeta nueva): la aplicación recuerda la suma de comprobación (SHA-256) de cada archivo. Un archivo renombrado o copiado no se envía de nuevo; uno modificado en su sitio se convierte en una **nueva versión** de su documento (sus etiquetas y valores se mantienen).
- **Mover a una subcarpeta:** un archivo enviado pasa a **Gesendet** (o *Enviado*, en el idioma de ese momento), con sus subcarpetas; los rechazados pasan a **Docs-abgelehnt**. Una carpeta de una versión anterior de la aplicación sigue así.
- **Eliminar:** un archivo enviado se elimina; los rechazados pasan a **Docs-abgelehnt**.

**Excluir** admite patrones, uno por línea: \`*\` y \`?\` dentro de un nombre, \`**\` a través de carpetas; sin \`/\`, un patrón se aplica a nombres de archivos y carpetas (\`Thumbs.db\`, \`Borradores\`), con \`/\` a la ruta dentro de la carpeta (\`Archivo/*.pdf\`). Una carpeta nueva empieza con \`*.tmp\`, \`~$*\`, \`Thumbs.db\`, \`desktop.ini\`, \`.DS_Store\`, \`*.bak\` y \`*.lnk\`; las descargas parciales y los nombres que empiezan por un punto se omiten siempre.

Un archivo que aún se está escribiendo solo se toma cuando deja de cambiar. **Sin conexión**, los archivos simplemente esperan y se suben más tarde. El área de notificación pausa todas las carpetas vigiladas; los ajustes de una carpeta la desactivan sola. Cada carpeta muestra cuándo se comprobó por última vez, el último archivo enviado y qué falló; **Comprobar ahora** mira enseguida, también durante la pausa tras no responder Docs.

Antes de enviar, la aplicación pregunta a Docs cuáles de los archivos nuevos ya tiene –solo entre los documentos que puedes ver, solo por suma de comprobación– y los omite. Solo Docs mueve un archivo a **Docs-abgelehnt** (un tipo que no acepta, demasiado grande); un error de un proxy delante o una dirección equivocada deja el archivo esperando. Un archivo que no se puede leer (abierto por otro programa) se omite y se muestra; los demás siguen. Un archivo que cambió mientras se enviaba se queda y se vuelve a subir cuando está estable; un archivo que Docs ya tiene nunca se envía dos veces.

## Enviar a y Abrir con

- **Windows:** clic derecho en archivos › **Enviar a › Docs**, o *Abrir con › Docs*.
- **Linux:** *Abrir con › Docs* en el gestor de archivos.
- **Línea de comandos:** \`docs-desktop --send archivo1.pdf archivo2.jpg\`.

Los archivos van al perfil marcado *usado para «Enviar a» y el escáner*; los originales se quedan donde están.

## Escáner

- **Windows:** WIA, los escáneres de casi todos los fabricantes. Elige el escáner y escanea una o varias páginas (también desde el alimentador); se convierten en **un solo PDF**. No se ofrece TWAIN: WIA cubre los mismos aparatos.
- **Linux, macOS:** con el programa \`scanimage\` (paquete *sane-utils*, en macOS *sane-backends* de Homebrew), una página por clic. Sin él, el escaneo está desactivado.

Los PDF existentes nunca se modifican; un escaneo se convierte en un PDF nuevo sin volver a comprimir las imágenes.

## Archivo como unidad

En *Perfiles*, **Mostrar el archivo como unidad** muestra lo que puedes leer en Docs como carpetas en el Explorador (Windows) o el gestor de archivos (Linux): **Etiquetas**, **Corresponsales**, **Tipos**, **Años**. Una carpeta de etiqueta contiene sus documentos y, como subcarpetas, las etiquetas que tiene debajo y las que sus documentos llevan además: *Etiquetas › A › B* contiene los documentos con A y B, y así hasta el documento suelto. Un archivo se llama \`<fecha> <título>.<extensión>\`; las páginas web y los archivos de Office llegan como su PDF, todo lo demás como original.

- **Primero permitirlo:** la aplicación solo lee cuando lo permites en Docs en [Ajustes](/settings) › *Aplicación de escritorio* › **Archivo como unidad** (la aplicación abre esa página con **Permitir en Docs**). Puedes retirarlo allí en cualquier momento; la subida sigue funcionando. La unidad muestra exactamente lo que puedes leer en Docs.
- **Windows:** la unidad aparece como **Docs (<perfil>)** en el panel de navegación del Explorador, como OneDrive. Un archivo solo se carga al abrirlo (*solo en línea*); *Mantener siempre en este dispositivo* y *Liberar espacio* funcionan como siempre.
- **Linux:** la unidad se monta con FUSE en \`~/Docs (<perfil>)\` (se puede cambiar); un usuario normal necesita \`fusermount3\` (paquete *fuse3*).
- **Solo lectura:** borrar, renombrar y mover se rechazan; hazlo en Docs y la aplicación dice por qué. Los archivos que dejes en la carpeta **Eingang** de arriba se suben como los de la carpeta vigilada y luego salen de ella; en Windows, un archivo dejado en otro sitio se mueve a *Eingang*.
- Los cambios en Docs aparecen tras unos segundos (*Buscar cambios cada … segundos*, 30 por defecto, y cuando una ventana de la aplicación recibe el foco). macOS aún no es compatible: necesita un File Provider y una cuenta de desarrollador de Apple.

## Solo este equipo

Docs funciona en \`http://127.0.0.1:<puerto>\` y solo responde a este equipo. Las demás cuentas y programas del equipo no obtienen nada sin la clave que la aplicación guarda en tu llavero.

- **Puerto local:** 8765 por defecto (o el siguiente libre). Se cambia en la aplicación en *Este equipo*; si el puerto está ocupado al iniciar, la aplicación lo dice y ofrece uno libre.
- **Reconocimiento de texto:** alemán e inglés vienen con la aplicación en Windows; otros idiomas en [Administración](/admin/ocr-languages) › *Idiomas del reconocimiento de texto*. En Linux y macOS instala Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **IA:** la aplicación no trae modelos de IA. Sugerencias, preguntas, reconocimiento de texto con IA de escaneos difíciles y búsqueda semántica usan un proveedor que eliges en [Administración › IA](/admin/ai) (Claude, OpenAI, Mistral, Gemini, OpenRouter o un servicio propio, por ejemplo un Ollama o LM Studio que ejecutas tú) o los agentes de tu suscripción. El contenido de los documentos solo va a un servicio externo cuando lo confirmas. Sin IA todo funciona con reglas y aprendizaje.
- **Herramientas de IA** en este equipo (Claude Code, Claude Desktop, otros clientes MCP): ver [IA](/help/ai).
- Registros: *Este equipo › Abrir registros*. Si Docs se detiene de forma inesperada, la aplicación lo vuelve a iniciar.
- **Archivos HTML** (por ejemplo correos o facturas guardados): la aplicación los convierte en PDF con la vista web del sistema – WebView2 en Windows, WebKit en macOS y Linux –, como Gotenberg en un servidor. De forma invisible, sin JavaScript y sin cargar nada de internet: las imágenes y fuentes externas faltan entonces en el PDF. *Este equipo* muestra **Vista HTML: activada**. Los archivos de Office se quedan aquí en el texto.

- **Seguridad:** la aplicación solo habla con su propio Docs – comprueba una prueba antes de entregar su clave o un archivo – y mantiene la carpeta de datos legible solo para tu cuenta. Un Docs que siguió en marcha tras un cierre inesperado de la aplicación se termina en el siguiente inicio; nunca trabajan dos con los mismos datos.

## Pasar a un servidor

No hay sincronización entre los dos modos. Para mudarte:

1. En el Docs de la aplicación: [Administración › Copia de seguridad](/admin/backup): crea un juego de copia.
2. Instala Docs en el servidor y restaura allí el juego de copia ([Copia de seguridad](/help/backup)).
3. En la aplicación: añade un perfil **Conectar con un servidor Docs** y después quita el perfil *Este equipo* (sus datos se quedan en tu carpeta de usuario hasta que los borres).

## Instalar

Los instaladores para Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`; usan WebKitGTK y GTK del sistema, sin AppImage; Ubuntu 26.04 o una distribución con al menos glibc 2.43 y WebKitGTK 2.52: Debian 12/13 y Ubuntu 22.04/24.04 son demasiado antiguos) y macOS (\`.dmg\`, solo Apple silicon, no los Mac con Intel) están en la página de versiones. Aún no están firmados: Windows SmartScreen pregunta una vez (*Más información › Ejecutar de todas formas*); en macOS abre la aplicación la primera vez con clic derecho › **Abrir** (o *Ajustes del Sistema › Privacidad y seguridad › Abrir igualmente*).

## Actualizaciones

La aplicación busca una nueva versión al iniciar y una vez al día (*Acerca de › Buscar actualizaciones*, activado por defecto; **Buscar ahora** busca de inmediato). Solo la consulta del número de versión más reciente va a GitHub: ni documentos, ni ajustes, ni identificadores. Si hay una, el área de notificación y la ventana muestran **Actualización a <versión> disponible**.

En Windows y macOS, **Instalar y reiniciar** la instala con un clic: la aplicación descarga la actualización, comprueba su firma, detiene *Solo este equipo* de forma ordenada, instala y se reinicia. Nunca se instala nada sin tu clic. Antes de cambiar la base de datos, Docs crea por sí mismo un conjunto de copia de seguridad en el siguiente inicio. En Linux y en una compilación sin firma, la aplicación solo muestra **Nueva versión <versión>** con un enlace a la página de la versión; descarga allí el nuevo paquete o instalador.

Si tu servidor Docs espera una aplicación más reciente, el perfil muestra **El servidor espera al menos la versión <versión>** con la misma acción.

## Para administradores: predefinir un servidor

Para una distribución se puede predefinir la dirección de Docs, con \`docs-desktop --server https://docs.example.com\` o un archivo \`docs-desktop.json\`:

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows:** coloca el archivo junto al \`.exe\` de instalación; el instalador lo copia a la carpeta de instalación, junto a \`docs-desktop.exe\`.
- **macOS:** junto a \`Docs.app\` o como \`/Library/Application Support/Docs/docs-desktop.json\`.
- **Linux:** \`/etc/docs-desktop.json\` (o junto al programa).

En el primer inicio sin perfil, la aplicación crea entonces el perfil de servidor y pasa directamente al código para conectar; nunca cambia los perfiles existentes. \`label\` da nombre al perfil (vacío: nombre del equipo y de la cuenta), \`local_allowed: false\` oculta *Solo este equipo*. Una dirección \`http://\` en internet pregunta primero, como al escribirla.
`,"./es/documents.md":`# Buscar, filtrar, preguntar

[Documentos](/documents) muestra primero tus **vistas** como mosaicos: de serie *Pendientes, Sin pagar, Archivados recientemente, Impuestos de este año, Contratos y seguros, Extractos bancarios, Originales en papel, Papelera*, además de las tuyas.

- **Búsqueda** arriba: palabras, significado o ambos. Si lo que escribes parece una pregunta, la IA responde encima de los resultados con fuentes [1], [2]. El símbolo **✦ IA** a la derecha del campo de búsqueda indica que la IA puede responder preguntas; al pulsarlo, el texto se envía como pregunta, aunque no lo parezca.
- **Palabras:** cada palabra debe aparecer, la última también como comienzo de palabra (*fact* encuentra *factura*), las "palabras entre comillas" exactamente en ese orden; mayúsculas y acentos dan igual. Los mejores resultados salen primero y las coincidencias se resaltan en títulos y fragmentos. Un documento abierto desde los resultados las muestra resaltadas en su texto: **Siguiente coincidencia** avanza, ✕ quita el resaltado.
- **Filtros** a la izquierda (en el móvil: el botón «Filtros»): estado, grupos de etiquetas, remitentes, tipos, cajas. Se pueden combinar varios filtros.
- **Más filtros** (al final de los filtros): fecha del documento y fecha de alta desde/hasta, un rango de importes en una moneda, etiquetas que un documento no lleva, *alguna* en lugar de *todas* las etiquetas elegidas, condiciones sobre campos propios (es, no es, antes/menor, después/mayor, contiene, vacío, rellenado) y el orden – también por un campo propio. Se pueden elegir varios interlocutores o tipos. Las vistas guardadas, la exportación y *Seleccionar los N resultados* usan los mismos filtros.
- **Guardar como vista** (aparece en cuanto hay una búsqueda o un filtro) convierte la búsqueda y los filtros en un mosaico nuevo; el mosaico **+ Nueva vista** al final de la vista general abre la lista con los filtros abiertos (en el teléfono, la hoja de filtros). Una vista guarda todos los filtros de la lista: etiquetas (todas, alguna, ninguna), interlocutores, tipos, espacios, rangos de fechas e importes, campos propios, posibles duplicados, escaneos incompletos, año (fiscal) y orden.
- **Cambiar filtros** en una vista propia pone sus filtros en la selección de filtros normal; un aviso indica qué vista estás editando. **Actualizar vista** guarda los filtros en la vista, **Guardar como vista nueva** hace una copia, **Cancelar** lo deja todo como estaba. Las vistas que trae Docs (como *Impuestos 2026: recopilando*) no cambian: **Copiar como plantilla** crea una copia propia para adaptarla. En «Editar vistas» los mosaicos se pueden ordenar y ocultar, y los propios **renombrar** y eliminar con ×.
- **Exportar ZIP** descarga los originales de todos los resultados de la búsqueda, los filtros o la vista actual como ZIP con una lista (CSV). Por encima de 5000 documentos (\`DOCS_EXPORT_MAX\`) el archivo contiene los primeros y Docs lo indica.
- Las listas largas se cargan por partes: **Cargar más** al final.
- **Recorrer los resultados:** un documento abierto desde la lista muestra **‹ 3 de 17 ›** encima: las flechas, las teclas ← → (no mientras se escribe) y, en el teléfono, deslizar a la izquierda o a la derecha (no desde el borde de la pantalla) abren el resultado siguiente o anterior, con las marcas de búsqueda. Un formulario cambiado pregunta antes. **← Resultados** o el botón atrás vuelve a la lista, en el último documento visto.
- **La página del documento** muestra el estado con un símbolo a la derecha del título: una pila (sin archivar), una carpeta (archivado), una papelera (en la papelera). **En el teléfono** el documento llena la pantalla hasta el borde; sus acciones (archivar, descargar, responder, páginas, formulario, papelera …) están tras el botón flotante **⋯** abajo a la derecha.

## Responder a una carta

En una carta, **Responder** redacta un borrador de respuesta.

1. Docs lee la carta: quién la envió (su dirección), las referencias (número de cliente, número de factura, número de contrato, su referencia, fecha de la carta), lo que pide la carta, un plazo y el idioma. Todo se puede corregir.
2. Pregunta lo que no puede saber: de acuerdo u oposición (y por qué), qué fecha propone, algo más, si pedir confirmación de recepción.
3. **Redactar borrador** escribe la respuesta en el idioma de la carta (inglés, alemán, francés, español, italiano, chino, japonés): su dirección, lugar y fecha, asunto con las referencias, saludo, texto, despedida, su nombre. Cada parte se puede editar.
4. **PDF** descarga la carta como PDF nuevo (las cartas en chino o japonés con la fuente libre Noto Sans: un administrador la carga una vez desde la carta – 8 MB para chino, 4,5 MB para japonés, solo se descarga el archivo de la fuente; en el Docs propio de la aplicación de escritorio se carga sola; solo se incrustan los caracteres usados; sin ella, un archivo de texto); **Copiar para un correo** y **Abrir en el correo** dan el asunto y el texto de un correo electrónico.
5. **Archivar respuesta** la guarda como documento nuevo en el espacio de la carta, vinculada a ella («Respuesta a» / «Respuestas» en ambas), con la etiqueta de estado *respuesta* y, si quiere, un recordatorio del plazo con un campo **Para**.

Su dirección para cartas se indica por espacio en [Ajustes › General](/settings): su espacio personal o una entidad en la que puede escribir. Nunca se envía a una IA.

- **IA:** Docs usa la IA de la tarea *Respuestas a cartas* (Administración › IA; sin ajustes propios, la de las sugerencias). Sin IA, el borrador sale de plantillas con los datos encontrados.
- Una IA **fuera de su red** solo se usa si un administrador la confirmó en Administración › IA, y entonces Docs vuelve a preguntar en cada carta antes de enviar su texto.
- Solo pueden responder quienes pueden leer la carta **y** escribir en su espacio. Los agentes pueden preparar y redactar respuestas; archivarlas es una propuesta que confirma una persona.

## Espacios

Cada documento está en un espacio. La página del documento lo muestra; si puede escribir en más de un espacio, elija otro allí para mover el documento. **Guardar documentos nuevos en** (Documentos y Escanear) fija adónde van las subidas, los escaneos y lo compartido; cada botón de subida, la zona para soltar y el mensaje posterior lo nombran; la elección vale solo para esta sesión y vuelve a su propio espacio al cerrar sesión. **Filtros › Espacios** muestra los documentos de un espacio. Con acceso de solo lectura, la página muestra el documento sin formulario y sin los botones que lo cambian.

## Muchos documentos a la vez

Marca documentos en la lista (la casilla en la esquina de una tarjeta; **Mayús** marca todo hasta la última marca, también con Mayús+Espacio; Esc quita la selección). Con todo lo mostrado marcado, **Seleccionar los N resultados** toma cada resultado de la búsqueda o del filtro, también los aún no cargados.

- La barra de abajo los cambia juntos: **Etiquetas** (añadir o quitar), **Tipo**, **Remitente**, **Objeto** (solo los documentos del espacio del objeto reciben su etiqueta), **Mover**, **Conservar más tiempo** (solo más tarde), **Leer de nuevo**, **Eliminar** (a la papelera).
- **Campo** en la barra rellena un campo propio en todos los documentos marcados (o lo vacía); por nombre es el campo con ese nombre en el espacio de cada documento, los documentos de un espacio sin ese campo se omiten.
- Primero Docs muestra qué cambia: cuántos documentos cambian, cuáles ya están así, cuáles se omiten y por qué (sin derecho, acortaría la conservación, …). Después **Cambiar N documentos** cambia exactamente esos.
- Cada cambio queda en el historial de su documento, marcado como *lote*. **Deshacer** en el mensaje, o **Deshacer el lote** en el historial de un documento, restablece cada documento del lote que no se cambió desde entonces; la nueva lectura del texto se queda. Los lotes grandes se ejecutan en segundo plano con su avance.
- Un lote es una sola decisión para lo que aprende Docs: etiquetar 40 cartas a la vez enseña como una carta, no como 40.
- Un agente de IA usa el mismo comando; eliminar o mover se convierte en una sola propuesta para todo el grupo en [Tareas](/tasks).

## Correos, archivos de Office, PDF con contraseña

- Los **correos** (\`.eml\`, Outlook \`.msg\`) se muestran como correo: de, para, copia, fecha, asunto, el texto y los nombres de los adjuntos. El texto se muestra como texto sin formato – sin imágenes, nada cargado desde fuera, sin scripts. Los datos de la cabecera están también en *Campos propios*, y todo se puede buscar. Los adjuntos solo se listan; un buzón ([Correo](/help/mail)) los guarda como documentos propios.
- Los **archivos de Office** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) obtienen su texto sin servicios adicionales: las hojas de cálculo una línea por fila, las presentaciones diapositiva a diapositiva con las notas.
- **Páginas web y archivos de Office como PDF** (si el administrador configuró la conversión a PDF): un archivo HTML – un tique obtenido, un adjunto de correo, una subida – se convierte en un PDF que Docs muestra, lee y busca; la página misma queda sin cambios como original. Los archivos de Office (también doc, xls, ppt, rtf) reciben un PDF así para sus páginas; su texto se sigue leyendo del archivo. El documento indica *Creado a partir de HTML* (o *Word*, *Excel* …) con **Descargar original** y **Descargar PDF**; en *Archivos* el PDF aparece como *PDF creado por la máquina*, guardado para siempre y en cada copia de seguridad. Sin la conversión, una página web espera en cuarentena. El texto propio de un correo siempre queda como texto plano.
- Los **PDF con contraseña** (nóminas, extractos bancarios, algunas facturas) se guardan tal como llegaron. En el documento, introduce la contraseña y elige **Abrir**: Docs crea una copia generada automáticamente para el texto y las páginas; aparece en *Archivos* como *copia desbloqueada*, se conserva para siempre y está en cada copia de seguridad, así que tras una restauración no hace falta contraseña. El original no cambia. Solo una persona puede hacerlo, no un agente de IA; tras varias contraseñas erróneas, Docs espera un rato.
- **Recordar contraseña** (solo si lo marcas): *Solo para este documento* abre sus nuevas versiones por sí solo; *Contraseña conocida de este espacio* se prueba con cada nuevo PDF bloqueado allí, práctico para un banco o una operadora que siempre usa la misma contraseña. Docs la guarda cifrada, no la vuelve a mostrar y solo prueba contraseñas guardadas (no adivina nada); los agentes de IA nunca ven ninguna, pero sus subidas también se abren. El documento muestra *Contraseña recordada* con **Olvidar contraseña**; todas las de un espacio están en [Ajustes](/settings) › *Espacios* › *Contraseñas de PDF recordadas* (administradores y quien puede escribir allí) con nombre, último uso y documentos abiertos. Una contraseña del espacio recién recordada también se prueba una vez en los PDF del espacio ya guardados y aún bloqueados; el mensaje y la lista indican cuántos abrió.

## Páginas: ordenar, girar, dividir, unir

![El diálogo Páginas: una página movida, una omitida, la página en blanco marcada](/help/pages-arrange.png)

- **Páginas** en un documento muestra todas las páginas: ↺ ↻ giran una página para la vista (imágenes, vista previa, vista grande; una página leída con reconocimiento de texto se vuelve a leer), ✂ entre dos páginas marca una división, **Dividir en N** crea documentos nuevos a partir de copias de las páginas. **En las hojas separadoras** divide un escaneo por lotes en las hojas separadoras de Docs.
- **Ordenar:** arrastra una página a otro lugar (con el ratón sobre su imagen; en el teléfono por el asa ⠿) o muévela con ← →; ✕ omite una página (↩ la recupera), **Omitir N páginas vacías** quita las páginas que la lectura encontró vacías. **Guardar como documento nuevo** crea un documento con las páginas en este orden; debajo eliges qué queda: **Un documento** (por defecto: el nuevo, con el archivo original guardado dentro) o **Dos documentos** (el antiguo se queda como está). **Volver a separar** en el documento nuevo recupera el antiguo en cualquier momento. Si cierras el diálogo con cambios, antes te pregunta.
- **En el teléfono** las miniaturas son compactas: ⋯ en una página abre **Un puesto antes / después**, **Al puesto (1–N)**, girar y dividir; los botones poco usados están en **⋯ Más**. **Ordenar un documento archivado** lo deja archivado con su fecha y pasa sus costes, tareas, recordatorios, enlaces de correo e historial al nuevo documento (**Separar de nuevo** los devuelve).
- **Unir:** marca dos o más documentos en la lista y elige **Unir** en la barra; ordénalos con ↑ ↓ u **Ordenar página por página** para mezclar sus páginas libremente (cada página marcada con A, B … según su documento): se crea un documento nuevo a partir de copias de sus páginas (todos del mismo espacio). El nuevo documento toma todas las etiquetas y lo que los originales tienen en común (tipo, remitente, fechas, importe con su moneda, campos propios, el ASN si solo uno lo tiene, el lugar del papel), la fecha de destrucción más tardía y todas sus notas; donde difieren, eliges tú. Qué pasa con los documentos que unes: por defecto, el nuevo documento **incluye sus originales**, bit a bit; queda un solo documento y su lista de archivos muestra cada uno como *Original de …*; o bien consérvalos como documentos propios o muévelos a la papelera. **Deshacer** en el mensaje devuelve el estado anterior; **Volver a separar** en el documento unido lo hace en cualquier momento.
- **Versión de trabajo:** Docs crea en segundo plano un PDF por documento con todo lo que sabe de sus páginas: giradas como se muestran, una capa de texto invisible en las páginas escaneadas (reconocimiento de texto: unos segundos por página, una sola vez), adjuntos y formulario conservados, contenido activo como JavaScript eliminado. **Descargar** da la versión de trabajo, **Original** el archivo tal como llegó – bit a bit, queda en segundo plano. Donde no hay nada que añadir (un PDF con texto, nada girado) el original es la versión de trabajo; las facturas electrónicas y los PDF firmados digitalmente quedan siempre como llegaron. En *Archivos* el documento indica qué contiene la versión de trabajo. **Ajustes › Mostrar documentos en el escritorio**: *como imágenes de página* (por defecto) o *en el visor de PDF del navegador* – entonces la página del documento muestra la versión de trabajo con el zoom, desplazamiento, búsqueda y selección de texto del navegador; en el teléfono siempre se ven imágenes de página. Un PDF con contraseña se descarga y se envía como original; sus páginas desbloqueadas solo salen si eliges la copia desbloqueada. En el visor de PDF del navegador solo aparece una versión de trabajo sin contenido activo; las facturas electrónicas y los PDF firmados que quedan como llegaron muestran imágenes de página. Una XRechnung sin PDF recibe como versión de trabajo un PDF legible que Docs compone a partir de los datos de la factura (ver *Pagar*).
- Los originales nunca se modifican: quedan como están, salen de la pila y quedan enlazados con los documentos nuevos (*Dividido en*, *Páginas de*, *Unido a partir de*). Las páginas copiadas no se vuelven a codificar; se pueden copiar páginas de PDF y de imágenes JPEG y PNG.
- **Los correos y los archivos de Office** no se pueden dividir ni fusionar (no tienen páginas que copiar), ni tampoco los **PDF con contraseña** mientras no se abran; después, solo si la protección del PDF permite sacar páginas. Girar siempre funciona una vez abierto. Los documentos de **otra aplicación** (ERP) aquí son solo de lectura: sus páginas las cambia esa aplicación.
- **Filtros › Estado › Posibles duplicados** muestra los documentos que se parecen a otro de su espacio (mismo remitente, fecha e importe, o casi el mismo texto). Nada se borra por sí solo; **No es un duplicado** en el documento quita el aviso.
- **Filtros › Estado › Escaneos incompletos** muestra los documentos cuyas páginas están todas también en otro documento de su espacio con más páginas (un lote escaneado de nuevo con la hoja que faltaba). El aviso en el documento traspasa lo indicado y lleva el incompleto a la papelera; nunca por sí solo. Si un agente de IA lo propone, **Aceptar…** en [Tareas](/tasks) muestra la misma comprobación y pregunta dónde ambos tienen valores distintos.

![Combinar página a página: páginas de dos documentos, A y B, y qué pasa con ellos](/help/merge-pages.png)

## Formularios

![Rellenar el formulario: la página junto a los campos, el campo IBAN marcado](/help/form-fill.png)

Un PDF con campos de formulario muestra **Rellenar formulario** en la página del documento: una entrada por campo (texto, casilla, selección, botones de opción; los campos de solo lectura y de firma se muestran, pero no se rellenan). **Guardar** escribe los valores en una copia del PDF que pasa a ser la siguiente versión del documento; el formulario vacío queda sin cambios como la versión anterior, y la búsqueda encuentra lo que escribiste. Los formularios que llegan rellenados se leen con sus valores. Los documentos más antiguos muestran el botón después de **Volver a leer**. La página se muestra junto a los campos con cada campo marcado: un clic en una marca lleva a su campo, y el campo en el que está se ilumina en la página (formulario de varias páginas: ‹ › sobre la imagen).

## Versiones del archivo y envío por correo

- **Versiones:** en *Versiones del archivo* la página del documento muestra cada versión de su archivo – fecha, tamaño, el comienzo de su suma de comprobación y quién la guardó; la actual está marcada, cada una se abre o se descarga. **Nueva versión** guarda un archivo corregido o más reciente; las versiones anteriores quedan sin cambios, el texto, las páginas y las sugerencias siguen a la nueva. Los documentos de otra aplicación (el ERP) reciben sus versiones de esa aplicación.
- **Enviar por correo:** en un documento, o para documentos marcados en la lista (hasta 50), **Enviar por correo** envía los documentos a la dirección que escribas – si quieres, también la copia desbloqueada de un PDF con contraseña y el texto leído – mediante el servidor de correo de esta instalación. Docs nunca envía nada por sí mismo; un agente de IA solo puede proponerlo ([Tareas](/tasks)). El historial de cada documento nombra el destinatario, nunca el contenido. Un correo lleva hasta 20 MB, una persona envía hasta 20 correos por hora (un administrador puede cambiar ambos). Se envía la versión de trabajo (ver *Páginas*); **Enviar los originales en lugar de las versiones de trabajo** envía los archivos tal como llegaron.

## Prefijos de búsqueda, palabras parecidas, recuentos

Escritos en el campo de búsqueda, algunos prefijos se convierten en filtros; el resto se busca como palabras. El campo vacío los muestra y, tras los dos puntos, ofrece los nombres que puedes usar.

- \`tag:Steuer\`, \`korrespondent:"Stadtwerke Beispielstadt"\` (o \`correspondent:\`, \`von:\`), \`art:Rechnung\` (o \`type:invoice\`), \`jahr:2025\` (también \`2023-2025\`, \`current\`, \`last\`), \`bereich:privat\` (o \`space:\` con el nombre de un espacio), \`feld:Zähler=Z-77\` (\`~\` contiene, \`<\` y \`>\` comparan, \`feld:Nombre\` solo: tiene valor), \`asn:123\`.
- Los valores con espacios van entre comillas; un signo menos excluye una etiqueta (\`-tag:paid\`). Los nombres valen en mayúsculas o minúsculas y, si no, como parte de un nombre (\`korrespondent:stadtwerke\`).
- **Palabras parecidas** (activado por defecto, sin IA): una palabra también encuentra su plural y sus formas flexionadas (*Rechnungen* → *Rechnung*), grafías con ae/oe/ue y ss (*Müller* ↔ *Mueller*), sinónimos y los nombres de los tipos de documento en los idiomas de la aplicación (*Rechnung* ↔ *factura*) y las partes de palabras compuestas (*Stromrechnung* ↔ *Strom* y *Rechnung*, en ambos sentidos). Una palabra entre comillas solo cuenta tal cual. Desmarca *Palabras parecidas* sobre los resultados para buscar de forma exacta.
- **Términos IA** (solo si la IA responde preguntas): el modelo de lenguaje añade algunas palabras por palabra, por ejemplo traducciones; una llamada de IA más por búsqueda.
- **Contar:** «¿Cuántas facturas de Stadtwerke en 2025?» o «How many invoices from X 2025?» lo responde la base de datos, con exactitud, nunca estimado por la IA: la tarjeta de respuesta muestra el número, los filtros con los que contó y *Mostrar la lista*.

## Vinculados por números de referencia

Si un documento menciona el número de factura, el valor de un campo de texto propio (referencia de expediente, número de contrato o de cliente) o el ASN de otro documento del mismo espacio –tras una indicación como *Rechnungsnummer*, *Ihr Zeichen*, *número de factura*, *referencia*, *número de pedido*, o como número de letras y cifras–, la página del documento propone el vínculo **Se refiere a** (un recordatorio a su factura, una respuesta a su carta). *Aceptar* lo mantiene en ambos documentos, *No tiene relación* no lo vuelve a proponer; × quita un vínculo. Docs revisa los documentos nuevos y modificados en un minuto y todos los anteriores una vez en segundo plano; los números sin indicación (fechas, códigos postales, importes) nunca cuentan como referencia.
`,"./es/filing.md":`# Etiquetas, remitentes, tipos

El orden viene solo de las etiquetas. Un documento se encuentra bajo **cada una** de sus etiquetas.

- **Etiquetas** con grupos (por ejemplo *Ámbito*: casa, coche, seguro) y **estado** (pendiente, hecho, importante, sin pagar, pagado, impuestos).
- **Árbol de etiquetas:** una etiqueta puede estar bajo otra (*Etiqueta superior* en [Ajustes › Clasificación](/settings/filing), cinco niveles como máximo; las etiquetas de estado se quedan arriba). Un filtro por una etiqueta también encuentra los documentos de sus subetiquetas – *Casa* también encuentra *Casa › Luz*; en *Más filtros*, *Solo las etiquetas elegidas* toma la etiqueta sola. Los ajustes y la columna de filtros muestran las etiquetas como árbol (▸/▾ abre y cierra una rama, se recuerda en este navegador); los números incluyen las subetiquetas (cada documento una vez). Al borrar una etiqueta, sus subetiquetas suben un nivel.
- **Remitentes** (HDI, Sparkasse…) y **tipos de documento** (factura, recordatorio de pago, nota de crédito, contrato…). Docs reconoce un recordatorio de pago o una nota de crédito por su encabezado («Recordatorio de pago», «Nota de crédito», «Mahnung», «Gutschrift»).
- Cada etiqueta tiene una **regla de asignación**: aprendida (automática), palabras, frase exacta o expresión regular. De ahí salen las sugerencias.
- **En un documento:** × junto a una etiqueta la quita (con Deshacer en el mensaje), el campo *Añadir etiqueta…* (en la pila **+ Etiqueta**) añade una; el nombre de una etiqueta no hace nada al tocarlo.
- **Campos propios** ([Ajustes › Archivo › Campos propios](/settings/filing)): campos con tipo para los documentos de un espacio – texto, número, importe con moneda, fecha, sí/no, selección, dirección web o enlace a otro documento. Aparecen en el documento y en los detalles de la pila (**Detalles**), se filtran y ordenan en la lista, se rellenan para muchos documentos a la vez (**Campo** en la barra) y desde los flujos (\`custom.<nombre>\`). Los definen los administradores (si estás solo: tú); los rellena quien puede escribir en el espacio. Un importe siempre indica su moneda.
- Editar, fusionar, eliminar: [Ajustes › Clasificación](/settings/filing). Con varias personas, solo los administradores cambian las etiquetas compartidas; todos las usan.
`,"./es/import.md":`# Importar desde Paperless-ngx y Papra

En [Administración › Importar](/admin/import) (administradores) traes documentos desde Paperless-ngx, Papra o una copia de seguridad de Docs, con etiquetas, remitentes, tipos, texto, ASN, notas y campos propios. Los archivos se conservan bit a bit y se adopta el texto existente (sin un segundo reconocimiento de texto). Lo que ya está aquí se omite, así que una segunda ejecución solo añade lo nuevo. Los documentos importados cuentan como archivados; los flujos de trabajo no se ejecutan para ellos.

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
- En el móvil: abajo Bandeja, Documentos, Escanear, Tareas y **Más** (objetos, ajustes, ayuda, **Subir archivos** y los escaneos en espera, si los hay).
- **Escaneos en espera:** los que aún no han llegado a Docs aparecen con el motivo en [Escanear](/scan); su número se ve en Escanear en la barra. Para cada uno: reintentar, guardar como PDF o eliminar.

## En el servidor

El contenedor de Docs funciona como el usuario 10001. Las carpetas de la máquina en las que escribe (la carpeta del escáner, \`./consume\`, y la de copias de seguridad, \`./backups\`) deben pertenecer a ese usuario; si no, las copias de seguridad y «mover tras recoger» fallan. Una vez, en la carpeta de Docs:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Monta un recurso compartido de NAS con \`uid=10001\`. Las carpetas de importación solo tienen que ser legibles.

**Páginas web y archivos de Office como PDF (opcional):** añade el perfil \`render\` a \`COMPOSE_PROFILES\` y pon \`DOCS_RENDER_URL=http://gotenberg:3000\` en \`.env\`. Gotenberg se ejecuta entonces en su propio contenedor sin internet; *Estado* en la barra lateral muestra si es accesible.

## Aplicación de escritorio

Para Windows, Linux y macOS hay también una [aplicación de escritorio](/help/desktop) con carpeta vigilada, *Enviar a › Docs*, escáner e icono en el área de notificación. En el primer inicio eliges:

- **Conectar con un servidor Docs**: Docs funciona en un servidor o NAS (esta página); la aplicación es un cliente. Para varias personas y acceso desde cualquier lugar.
- **Solo este equipo**: la aplicación inicia su propio Docs, sin servidor, Docker ni inicio de sesión. Para probarlo o para una persona en un PC. Reconocimiento de texto con Tesseract; IA solo a través de un proveedor que elijas o tu agente de suscripción, sin modelos de IA en el PC. Más tarde puedes [pasar a un servidor](/help/desktop#pasar-a-un-servidor) con un juego de copia.
`,"./es/languages.md":"# Idiomas\n\nDocs habla inglés, alemán, francés, español, italiano, chino y japonés. Cambia el idioma en [Ajustes › General](/settings); si no eliges ninguno, Docs sigue el del navegador.\n\n**Esquema de colores** (Ajustes › General, por navegador): *Automático* (el aspecto Werkbank, claro u oscuro como el sistema) o Werkbank, Solarized y SolidCraft, cada uno claro u oscuro – los mismos esquemas que en las demás aplicaciones de la suite Werkbank. **Aspecto** *Contraste* oscurece el texto y las líneas para la luz del sol y las pantallas débiles. **Iconos**: *Automático* (*Fino* con el esquema Werkbank, *Color* con los demás) o uno de los cinco estilos de la suite: Fino, Acento, Gris, Color, Relleno.\n\n**Color** (por navegador): *Discreto* (predeterminado) o *Colorido*: tipos de documento, etiquetas, iconos del menú, mosaicos y títulos en los colores del esquema elegido; el texto mantiene su color (más en [Estadísticas › Más color](/help/stats)).\n\n## Idiomas del reconocimiento de texto\n\nTesseract, el reconocimiento de texto integrado, lee **alemán e inglés**. Los demás idiomas son opcionales: un administrador los instala en [Administración › Idiomas del reconocimiento de texto](/admin/ocr-languages) –francés, español, italiano, chino, japonés y unos 25 más, de 1 a 8 MB cada uno, descargados del repositorio oficial `tesseract-ocr/tessdata_fast` (versión 4.1.0, suma de comprobación verificada)– o los indica en `.env` como `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; entonces se cargan al arrancar. El alemán y el inglés siempre se quedan.\n\nCada documento se lee en **su** idioma: el de su capa de texto si la tiene; si no, el de la persona que lo trae (para correo y carpetas: el país de la instalación), más inglés, siempre que estén instalados. Si la primera página resulta estar en otro idioma instalado, Docs la vuelve a leer con ese. Los escaneos en chino y japonés se reconocen mejor cuando la persona que los trae usa Docs en chino o japonés. El estado (ⓘ en la barra lateral) muestra los idiomas instalados. `DOCS_OCR_LANGUAGES=deu+fra` fija en su lugar una lista para todas las páginas.\n\n## Añadir un idioma\n\nCada idioma es un archivo con todos los textos y una carpeta con la ayuda:\n\n- `frontend/src/locales/<code>.json`: copia `en.json`, traduce los valores y deja las claves. Los textos que falten se muestran en inglés.\n- `frontend/src/help/<code>/<topic>.md`: un archivo por tema de ayuda; la primera línea `# Title` es el título. Los temas que falten se muestran en inglés.\n- `npm run check-i18n` comprueba claves, marcadores y formas de plural; `--strict` también falla si faltan textos.\n\nEl nuevo idioma aparece solo en el menú y únicamente se carga cuando alguien lo elige.\n\n## Marcadores y plurales\n\n- `{0}`, `{1}` los rellena el programa y deben mantenerse.\n- Los plurales siguen las reglas del idioma: `{0, plural, one {# page} other {# pages}}`. Los idiomas con más formas añaden `few`, `many`…; los idiomas sin plural (chino, japonés) solo necesitan `other`. `#` es el número.\n- El navegador da formato a fechas, importes y tamaños según el idioma: no hay nada que traducir.\n","./es/learned.md":`# Lo que Docs aprendió

En [Ajustes › Aprendido](/settings/learned) ve todo lo que Docs aprendió para los espacios en los que puede escribir, y puede corregirlo. Nada allí muestra texto de un espacio que no puede leer.

## Sugerencias

Para cada etiqueta, remitente y tipo de documento, Docs aprende las palabras por las que lo reconoce, a partir de los documentos del mismo espacio que lo llevan. La página muestra esas palabras, de cuántos documentos proceden (confirmados por personas), cuántas veces se usaron para una sugerencia, cuándo por última vez y cuántas veces alguien corrigió una sugerencia así. **×** elimina una entrada: deja de aprender de los documentos de los que aprendió hasta ahora (los documentos que etiquete más tarde le enseñan de nuevo). **Restablecer** hace lo mismo para todo el espacio. Las palabras aprendidas nunca pasan de un espacio a otro.

## ¿Por qué esta sugerencia?

En la tarjeta de la pila, *¿Por qué estas sugerencias?* indica para cada sugerencia su regla de asignación, su nombre en el texto o las palabras aprendidas, con un enlace a la entrada.

## Destinatarios en la bandeja común

Las formas de escribir a los destinatarios en las cartas, aprendidas de las asignaciones en la [bandeja común](/help/scan): cuántas veces se asignaron o devolvieron y si la forma decide sola (tras dos asignaciones iguales). Los administradores ven además todas.

## Categorías de coste de los objetos

Las palabras por las que se reconoce cada categoría de coste de un [objeto](/help/objects) en este espacio, aprendidas de los costes que las personas confirmaron (por ejemplo el nombre del proveedor y «metros cúbicos» para el agua). **×** elimina una entrada: deja de aprender de los costes de los que había aprendido; **Restablecer** lo hace para todas las categorías del espacio.

## Reglas de archivo

Docs no aprende reglas de archivo: las reglas de asignación las define una persona en [Ajustes › Clasificación](/settings/filing).

Cada paso se puede deshacer durante unos segundos. Todo lo aprendido está en cada [copia de seguridad](/help/backup).
`,"./es/mail.md":'# Correo a Docs, enlace de entrada\n\n**Direcciones de entrada de correo:** envía documentos a `tag1+tag2+name@docs.example.com`. Las partes se convierten en etiquetas (se reconocen errores de escritura), la última parte puede ser una persona y una parte también puede ser un espacio (por ejemplo hogar). Las palabras desconocidas solo se sugieren.\n\n- Solo se aceptan los remitentes registrados para ti.\n- **La comprobación del remitente es sencilla:** Docs compara solo la dirección del remitente escrita en el correo (From), sin SPF ni DKIM. Esa dirección es fácil de falsificar: quien conozca tu dirección de Docs y uno de tus remitentes permitidos puede dejar documentos en tu bandeja. Llegan como documentos sin comprobar y nunca cambian los existentes, pero revisa el correo inesperado antes de actuar (pagar una factura, por ejemplo) y no compartas la dirección. Un buzón general por IMAP añade los filtros de spam y suplantación de tu proveedor de correo.\n- **Persona desconocida** en la dirección (incluso teniendo en cuenta las erratas): si el remitente pertenece a una sola persona, el correo va a ella; en un Docs de una sola persona, a esa persona; si no, se rechaza y se registra: nunca acaba en manos de otra persona.\n- Dos formas: un buzón general (catch-all) por IMAP, sin puerto abierto, o el receptor de correo propio de Docs (perfil de Compose *mx*, puerto 25).\n\n**Enlace de entrada:** tu enlace personal abre la **app de entrada**: escanear con enderezado y subir, nada más. Ideal fuera de casa cuando solo está abierto el puerto de entrada; no necesita inicio de sesión, el código personal del enlace es la llave, así que no compartas el enlace. En el móvil elige «Añadir a pantalla de inicio». Una vez abierto con conexión, el enlace también se abre sin red; los escaneos esperan entonces en el móvil. **Nuevo enlace** en [Ajustes › Fuentes](/settings/sources) crea otro: el anterior deja de funcionar al instante.\n\n## Buzones y carpetas\n\n- **Buzones** (IMAP): cada persona añade los suyos en [Ajustes › Fuentes](/settings/sources). Cifrado SSL/TLS (puerto 993) o STARTTLS (143); *Ninguno* solo en la red de casa, porque la contraseña viaja entonces legible. Docs abre solo la carpeta indicada y, si quieres, marca con una etiqueta los correos recogidos.\n- **Un buzón por carpeta de correo, con sus propias etiquetas:** para el correo enviado añade un segundo buzón con la carpeta `Sent` (`Enviados`, `Sent Items` – según el proveedor). *Etiquetas* da a cada documento de un buzón etiquetas fijas, por ejemplo `saliente` para Enviados y `entrante` para la bandeja de entrada; los flujos de trabajo también pueden preguntar por el buzón (*Buzón es Enviados*).\n- **Carpetas** (administradores): una carpeta compartida del escáner montada en el contenedor (por ejemplo `/consume`) o una carpeta en la nube por WebDAV. Los archivos nuevos llegan a la bandeja; después Docs los conserva, los mueve o los borra, según lo configurado.\n- Si cambian la dirección o el usuario de un buzón o una carpeta, vuelve a introducir la contraseña: nunca va a otro servidor sin preguntar.\n\n## Microsoft 365 (OneDrive, SharePoint)\n\nLos administradores pueden tomar documentos de una carpeta de OneDrive (personal, del trabajo o del centro educativo) o de una biblioteca de documentos de SharePoint, como de una carpeta compartida del escáner. Docs habla con Microsoft Graph mediante **tu propio registro de aplicación**: no hay ninguna aplicación de Docs en Microsoft ni secreto:\n\n1. En el centro de administración de Microsoft Entra (o en portal.azure.com) › **Registros de aplicaciones** › **Nuevo registro**: un nombre como *Docs*, tipos de cuenta «cualquier directorio organizativo y cuentas personales de Microsoft» (o solo tu organización). No hace falta dirección de redirección.\n2. **Autenticación** › **Permitir flujos de clientes públicos**: *Sí*.\n3. **Permisos de API** › Microsoft Graph › delegados: `Files.ReadWrite.All` (o `Files.Read.All` si Docs solo debe dejar los archivos), `User.Read`, `offline_access`. Con una cuenta del trabajo puede que tu administrador tenga que dar su consentimiento.\n4. Copia el **Id. de aplicación (cliente)** y, en cuentas del trabajo, el **Id. de directorio (inquilino)** o tu dominio.\n\nDespués, en [Ajustes › Fuentes](/settings/sources) › **Nueva carpeta de origen** › *Microsoft 365*: introduce el id. de cliente y el inquilino (`common` para ambos tipos de cuenta, `consumers` para un OneDrive personal, `organizations` o tu inquilino para el trabajo), guarda, **Iniciar sesión**: Docs muestra un código y la página de Microsoft; inicia sesión allí con la cuenta cuyos archivos debe tomar Docs, y Docs lo nota por sí solo. **Elegir carpeta**: elige la unidad y la carpeta, o pega la dirección de una biblioteca o carpeta de SharePoint.\n\n- Docs solo pide a Microsoft los **cambios** (consultas delta), con el intervalo que fijes; la primera ejecución toma lo que ya está en la carpeta.\n- Después, cada archivo se **conserva** (se recuerda), se **mueve** a la subcarpeta `Docs-abgelegt` o se **borra** (papelera de OneDrive), como con las carpetas. Los archivos rechazados van a `Docs-abgelehnt`. Los nombres de las subcarpetas se convierten en etiquetas.\n- Cada archivo pasa por las mismas comprobaciones, sandbox y cuarentena que una subida; los archivos por encima del límite de subida se rechazan sin descargarlos.\n- **Solo tus propios archivos:** Docs trae tus archivos de tu propia nube a Docs. Ningún contenido de documentos ni dato de contacto va a Microsoft; Docs solo llega a las direcciones de inicio de sesión, Graph y descarga de Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).\n- El inicio de sesión se guarda como token cifrado, como una contraseña. Un nuevo id. de cliente o inquilino, o pasar de *conservar* a *mover*/*borrar* (requiere más derechos), pide iniciar sesión de nuevo; **Cerrar sesión** lo olvida.\n- Valores por defecto para orígenes nuevos en `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` para las nubes del gobierno de EE. UU. o de China.\n\n## Correo de Outlook (Microsoft 365)\n\nCada persona puede añadir su **propio buzón de Outlook** (Microsoft 365, Outlook.com) en [Ajustes › Fuentes](/settings/sources) › **Outlook (Microsoft 365)**, como un buzón IMAP pero con un código en lugar de una contraseña. Usa el mismo registro de aplicación que arriba; añade el permiso delegado `Mail.Read` (solo conservar) o `Mail.ReadWrite` (mover, marcar como leído o asignar una categoría).\n\n- **Iniciar sesión** y luego **Elegir carpeta**: la carpeta de correo que lee Docs (por ejemplo la bandeja de entrada o una carpeta *Rechnungen*). Tras la primera ejecución, Docs solo pide los correos nuevos y modificados.\n- Cada correo sigue las mismas reglas que el correo a Docs: remitentes permitidos, `@nombre` y `#etiqueta` en el asunto o las primeras líneas cuando reenvías desde tu propia dirección, la bandeja común y una nota en el correo cuando se rechazó un adjunto.\n- **Las categorías se convierten en etiquetas**; en *Categorías → etiquetas* las renombras (`Rechnung = Factura`) o las ignoras (`Privat =`). Un correo marcado recibe *pendiente*. *Solo correos con la categoría* toma solo los que marques, por ejemplo con `Docs`.\n- **Después:** conservar, mover a una subcarpeta (`Docs-abgelegt`), marcar como leído o asignar una categoría (`Docs`). Un correo que Docs ya tiene se reconoce y no se vuelve a descargar.\n- **Solo tu propio correo:** Docs trae tu correo de tu propia cuenta de Microsoft a Docs; nada de Docs va a Microsoft.\n\n## Direcciones de la red de casa\n\nLos buzones, carpetas en la nube, webhooks, ntfy e importaciones llegan a direcciones de internet. Las direcciones de la red de casa (NAS, servidor de correo propio) siguen cerradas hasta que un administrador las añade en [Ajustes › Fuentes](/settings/sources) › **Direcciones de la red de casa**: nombres de host, direcciones o redes enteras, separados por comas (por ejemplo `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` en `.env` completa la lista.\n\n## Direcciones propias y remitentes permitidos\n\nEn [Ajustes › Fuentes](/settings/sources) cada persona mantiene dos listas (los administradores pueden editar las de todos):\n\n- **Direcciones de correo propias**: las direcciones desde las que escribe (por ejemplo `anna@example.net`, `anna.schmidt@example.org`). Cada una pertenece a una sola persona. Una nueva solo cuenta cuando está confirmada: Docs le envía un enlace (si el envío de correo está configurado; ábralo con la sesión iniciada); si no, la confirma un administrador. El correo de su cuenta siempre es suyo. Hasta entonces aparece como *aún sin confirmar*; Docs nunca dice de quién es una dirección. Indican a Docs quién reenvía un correo.\n- **Remitentes permitidos**: otros cuyos correos pueden llegar para usted, como `rechnung@stadtwerke.de` o un dominio entero `@stadtwerke.de`. Varias personas pueden indicar el mismo remitente.\n\n## Dirección de la bandeja común\n\nLos correos a `eingang@docs.example.com` (o `inbox@…`; los administradores fijan los nombres) van a la [bandeja común](/help/scan): la carta adjunta decide el destinatario, como con el escáner central; lo seguro va directo al destinatario, lo dudoso espera. Solo se aceptan remitentes registrados.\n\n## Reenviar con @nombre y #etiqueta\n\nCuando reenvía un correo desde una de **sus direcciones propias**, escriba `@nombre` y `#etiqueta` en el **asunto** o en las **primeras líneas** del correo (encima de la parte reenviada):\n\n- Asunto `Fwd: Stromrechnung @kristian #steuer`: va al espacio de Kristian con la etiqueta *Steuer*.\n- `@haushalt`: a la entidad Hogar; `#auto #versicherung`: dos etiquetas.\n\n`@nombre` es un usuario, un nombre o una entidad (se perdonan pequeñas erratas) y solo vale para un espacio en el que pueda **escribir** (el suyo, una entidad en la que escribe o un espacio personal que alguien le abrió a usted o a su grupo). Dudoso, desconocido o no permitido: el `@nombre` no decide nada; el correo va a la persona de la dirección, con una nota en el documento; solo un correo enviado a la dirección de la bandeja común espera allí. Nunca llega a la persona equivocada. Las marcas de otros remitentes se ignoran. Docs quita las marcas del título y de la nota. Funcionan en cualquier dirección, también en un buzón normal leído por IMAP o desde Outlook (allí `#etiqueta` sola etiqueta el correo en el espacio del buzón, y un `@nombre` rechazado lo deja allí).\n\n- **GMX / WEB.DE:** *Weiterleiten*, añada `@nombre #etiqueta` al final del asunto y envíelo a su dirección de Docs.\n- **Gmail:** *Reenviar*, escriba `@nombre #etiqueta` en la primera línea encima de «---------- Forwarded message ---------».\n- **Outlook / Apple Mail / Thunderbird:** igual, en el asunto o en la primera línea.\n\n**Rellenar campos:** `#Nombre=Valor` rellena un campo propio del espacio (sin importar mayúsculas), p. ej. `#Proyecto="Norte nuevo"` (un valor con espacios entre comillas, también “…”), `#Año=2026`, `#Vence=31.12.2026`; `#correspondent=…` y `#type=…` (o `#korrespondent`, `#dokumentart`) fijan el remitente y el tipo de documento. Como `#etiqueta`, vale para el correo y sus adjuntos. Lo que no encaja (no existe el campo, un valor que el campo no admite) no se aplica, y una nota en el documento lo indica. Una opción nueva de un campo de selección solo se añade para administradores (o la única persona). La dirección `etiqueta+nombre@…` solo pone etiquetas.\n\n## Guardar el correo en sí (#mail)\n\nUn buzón guarda por defecto solo los **adjuntos**; el texto del correo pasa a ser una nota en ellos. Con *Guardar cada correo también* en [Ajustes › Fuentes](/settings/sources) cada correo se guarda además como documento. Los buzones configurados antes mantienen su ajuste.\n\n- **`#mail`** en el asunto o en las primeras líneas – desde una de tus propias direcciones, como `@nombre` y `#etiqueta` – guarda además este correo como documento, en tu dirección de Docs y en un buzón. Docs quita la marca; nunca se convierte en etiqueta, aunque exista una etiqueta *mail* (esa se pone a mano o en la dirección).\n- **Sin adjuntos:** en tu dirección de Docs se guarda el correo en sí. En un buzón solo si iba dirigido a Docs (una dirección de entrada de correo o un `@nombre`) o lleva `#mail`; si no, no se guarda nada de él.\n- **Correo y adjuntos van juntos:** un adjunto muestra *Del correo* con un enlace al correo (o *el correo en sí no se guardó*), el correo muestra sus adjuntos. En la lista de documentos **Con correo y adjuntos** los selecciona junto con los documentos marcados.\n- **Reenviar como adjunto** (Outlook: *Más › Reenviar como datos adjuntos*, Ctrl+Alt+F; Thunderbird: *Mensaje › Reenviar como › Adjunto*): Docs guarda el **correo original** con su propio remitente, fecha y encabezados en lugar de tu reenvío, y sus adjuntos como documentos propios. Tus `@nombre`, `#etiqueta` y `#mail` en el reenvío siguen contando.\n- **Un correo que no se puede descomponer** (una cabecera de adjunto rota, correos anidados a mucha profundidad) se guarda tal como llegó, con una nota que dice qué no se pudo sacar. Un correo de un buzón que falla en tres pasadas se omite: se queda en el buzón, y el último error del buzón y el historial lo indican.\n- **Arrastrar y soltar:** un correo guardado como `.eml` o `.msg` (arrástralo desde Thunderbird u Outlook al escritorio, o *Guardar como*) se puede subir o dejar en la carpeta vigilada de la app de escritorio como cualquier archivo; Docs lo muestra como correo, sus adjuntos quedan dentro.\n\n## Dirección personal secreta\n\nLas direcciones de remitente se pueden falsificar: un correo no demuestra quién lo envió. En [Ajustes › Fuentes](/settings/sources) puede crear una **dirección personal secreta** como `anna.k7x2m9q4@docs.example.com` que solo usted conoce, y reenviar a ella como a su dirección normal. Con **Tener en cuenta @nombre y #etiqueta solo en correos a esta dirección**, sus marcas solo cuentan allí; un correo falsificado a su dirección normal no puede asignar nada. **Renovar** crea una nueva; la anterior deja de funcionar.\n\n## Script de carpeta\n\nEn [Ajustes › Fuentes](/settings/sources), junto al enlace de entrada, **Script de carpeta** descarga `docs-send.bat` (Windows) o `docs-send.sh` (Linux, macOS) con su enlace ya puesto. Póngalo en una carpeta y ejecútelo (Windows: doble clic; Linux/macOS: `sh docs-send.sh`): envía cada archivo de la carpeta y sus subcarpetas a Docs, uno tras otro, y dice de cada uno si llegó. Solo necesita `curl` (incluido en Windows 10 y 11).\n\n- **Las subcarpetas pasan a ser etiquetas** de su contenido: `Facturas\\Luz\\a.pdf` recibe *Facturas* y *Luz*. `-t "Impuestos,2026"` da más etiquetas a todos los archivos.\n- **Asignar niveles de carpeta:** `--levels` dice por nivel, desde arriba, qué es el nombre de la carpeta: `tag`, `correspondent`, `type`, `field:Nombre` (un campo propio) o `skip`; los niveles más profundos son etiquetas. `--levels "correspondent,field:Año"` convierte `Compañía\\2026\\factura.pdf` en el remitente *Compañía* y Año = 2026. Un valor que no encaja (un campo desconocido, no es una fecha) no se aplica y se muestra como aviso; el archivo llega igualmente. Una opción nueva de un campo de selección solo se añade para administradores.\n- Los archivos se quedan donde están: Docs reconoce los envíos repetidos; con `--move` los enviados pasan a la subcarpeta `gesendet`. `--dry-run` solo muestra lo que se enviaría. Se omiten archivos ocultos, `Thumbs.db`, `desktop.ini` y descargas a medias.\n- Si Docs funciona sin inicio de sesión (`DOCS_AUTH=none`), en lugar del enlace sirve también la dirección de Docs, p. ej. `docs-send.bat http://localhost:8080`.\n- Los certificados se comprueban. Con una autoridad de certificación propia (Caddy en la red local), añada antes su certificado raíz al sistema.\n',"./es/objects.md":`# Objetos

Un **objeto** es algo cuyos papeles y costes van juntos: una casa, un piso, un coche. En [Objetos](/objects) cada objeto agrupa sus documentos con su **propia etiqueta** y lleva sus costes a grandes rasgos; a propósito sencillo: sin alquileres, sin inquilinos, sin contabilidad.

## Crear un objeto

**Nuevo objeto:** elige el tipo (**Inmueble** o **Vehículo**; un administrador puede añadir más), un nombre, el espacio al que pertenece, la dirección (inmueble) o la matrícula (vehículo) y, para un inmueble, la superficie en m². Docs crea la etiqueta a la vez (o usa una etiqueta existente con ese nombre). Quien puede leer o escribir en el espacio puede leer o modificar el objeto, grupos incluidos.

Todo documento de ese espacio con la etiqueta pertenece al objeto: etiquétalo en la bandeja, con una [regla de archivo](/help/filing), un [flujo de trabajo](/help/workflows) o \`#etiqueta\` en un correo reenviado.

## Costes

De cada documento etiquetado Docs lee:

- el **importe**,
- el **periodo**: un periodo de facturación en la carta («periodo del 01.07.2025 al 30.06.2026», «del año 2026»); si no, la fecha del documento,
- la **categoría de coste**: inmueble: electricidad, gas, agua/alcantarillado, calefacción, basuras, limpieza viaria, IBI, seguro, reparación/mantenimiento; vehículo: combustible/carga, seguro, impuesto de circulación, taller/mantenimiento, ITV, neumáticos, aparcamiento/peajes, financiación/leasing,
- en un vehículo, el **kilometraje** (las facturas del taller suelen indicarlo).

Son **propuestas**: revísalas en *Costes por confirmar*, corrige lo que esté mal y **Confirma**, o marca un documento como **No es un coste** (un contrato, una carta). Solo cuentan los costes confirmados. Quitar la etiqueta a un documento (o moverlo a otro espacio) aparta su coste confirmado – no se cuenta ni se muestra – y volver a ponerla lo trae de vuelta sin cambios; un coste que nadie ha confirmado todavía simplemente se vuelve a leer. Una nota de crédito se propone como coste negativo (dinero devuelto) y un recordatorio de pago sin importe, porque repite una factura; introduce el recargo si debe contar.

## Costes por año

La página del objeto muestra los costes **por año y categoría** como tabla y gráfico, el cambio respecto al año anterior y, cuando se conoce la referencia, los costes **por m²** (superficie) o **por 100 km** (kilómetros recorridos en el año según las lecturas del cuentakilómetros). Un coste cuyo periodo abarca dos años se reparte entre ellos por días. **CSV (tabla)** y **CSV (todos los costes)** descargan las cifras para una hoja de cálculo, en tu idioma. Los importes en monedas distintas nunca se suman: los totales, por m² y por 100 km están en la moneda de la mayoría de los costes, y los costes en otra moneda tienen su propio total (también en la lista de objetos y en el CSV).

## Aprender las categorías

Docs reconoce una categoría por sus palabras clave y aprende de lo que confirmas, por espacio, igual que con las etiquetas: tras unas cuantas facturas de agua confirmadas del mismo proveedor, la siguiente se propone como agua aunque la palabra no aparezca. Lo aprendido está en [Ajustes › Aprendido](/settings/learned) (*Categorías de coste de los objetos*), donde puedes eliminarlo. Nada de lo aprendido en un espacio aparece en otro.

## Para otros programas

Los objetos, sus documentos y los costes leídos están disponibles por la API y MCP con los mismos permisos. Una app de alquileres o el ERP puede hacer más (inquilinos, rentas, liquidación de gastos) y usar Docs para los papeles.
`,"./es/opentodo.md":`# OpenTodo

Si usa [OpenTodo](https://open-todo.app/) (un gestor de tareas que aloja usted mismo), un documento puede convertirse allí en tarea o nota, o vincularse a una existente. La tarea pertenece a OpenTodo y el documento a Docs: Docs solo guarda una referencia y muestra su título, vencimiento y estado.

## Conectar

- En [Ajustes › OpenTodo](/settings/opentodo) introduzca la dirección de su OpenTodo y su propio **token de API** (en OpenTodo: Ajustes → Integraciones → Tokens de API, acceso *completo*). Docs lo comprueba antes de guardarlo; el token se guarda cifrado y solo se envía a esa dirección.
- **Comprobar conexión** muestra la cuenta y la versión del servidor y carga sus proyectos; elija uno para las tareas nuevas, o la bandeja de entrada.
- *Hecha en OpenTodo: la etiqueta «pendiente» pasa a «hecho»* cambia la etiqueta de estado de un documento cuando su última tarea abierta está hecha.
- Su conexión y sus vínculos son solo suyos: nadie más los ve ni los usa. **Desconectar** elimina el token; los vínculos se conservan para una conexión posterior.

## Tareas y notas a partir de un documento

- En un documento, el recuadro **Tareas en OpenTodo** ofrece **Crear tarea**, **Crear nota** y **Vincular…**. Una tarea viene rellenada: una factura con importe y vencimiento pasa a «Pagar: interlocutor importe», con vencimiento en su fecha; el texto indica interlocutor, importe, fecha y ASN y lleva un enlace al documento.
- En la pila, **Tarea** está en los detalles (en el teléfono, en la hoja *Detalles*).
- En la lista de documentos, marque documentos y elija **Tarea** en la barra: una tarea por documento, o una para todos (como máximo 50).
- **Recordar** en un documento puede crear una tarea en su lugar, con vencimiento el día elegido.
- En los flujos de trabajo, el paso **crear tarea en OpenTodo** crea una con la conexión de la persona que actuó, si no con la del autor del flujo; se omite si ninguno está conectado o ya hay una tarea abierta vinculada.

## Vincular una tarea existente

**Vincular…** busca sus tareas y notas por palabras, o toma un enlace copiado en OpenTodo (o su id). **×** solo quita el vínculo en Docs (con Deshacer); la tarea sigue en OpenTodo.

## Hecha, eliminada, cifrada

- Hecha o eliminada vuelve por **webhook**. Docs lo configura en OpenTodo cuando puede; OpenTodo solo envía a la red doméstica si su propietario lo permite (*Permitir destinos de red privada*). Si no, los ajustes muestran la dirección para introducir en OpenTodo y aceptan su secreto. Sin webhook, el estado se consulta al abrir un documento.
- Con una cuenta de OpenTodo **cifrada de extremo a extremo**, crear y el estado funcionan, pero Docs no puede leer los títulos ni buscar: pegue el enlace de la tarea.
- Los agentes (MCP) actúan con sus derechos: pueden crear y vincular, pero solo usted conecta o desconecta.

## Para administradores: OpenTodo junto a Docs

Con el perfil de Compose \`opentodo\`, la imagen oficial de OpenTodo funciona en su propio contenedor junto a Docs (README › OpenTodo › In the Compose file). Defina \`DOCS_OPENTODO_URL=http://opentodo:8080\` y \`DOCS_OPENTODO_PUBLIC_URL\` (la dirección que abren las personas, a través de Caddy con \`DOCS_TODO_SITE=on\` o su propio puerto en la red doméstica): la dirección en Ajustes › OpenTodo queda fija, cada persona introduce solo su token y el webhook de vuelta a Docs se configura solo. La primera cuenta necesita el código de configuración de \`docker compose logs opentodo\`. Las copias de seguridad incluyen los datos de OpenTodo; restáurelos con \`opentodo restore\` con OpenTodo detenido (\`opentodo/README.txt\` en la copia).
`,"./es/paper.md":`# Originales en papel (ASN, cajas)

El papel que conservas recibe un **número de serie de archivo (ASN)** y se guarda estrictamente por orden numérico; el orden por temas está en Docs.

- Pon una etiqueta «ASN 00123» en la primera página antes de escanear: Docs lee el número del código QR de la etiqueta (o de su texto). Un número que ya tiene otro documento, o un ASN distinto en el documento, nunca se sobrescribe: Docs lo ofrece para revisar. Docs solo lo archiva por sí mismo si está escrito como una etiqueta de su serie y no muy por encima del siguiente número de esta; todo lo demás – el «ASN 202512345» de un aviso de envío – lo ofrece para revisar. O pulsa **Conservar el papel** en un documento: Docs asigna el siguiente número.
- **Cajas:** una caja (como en fileee), por año, por tipo o con reglas propias (por ejemplo etiqueta Coche → caja Coche).
- **Etiquetas** en PDF para las hojas habituales, una **fecha de destrucción** con recordatorio. La fecha de destrucción siempre se puede retrasar; adelantarla o quitarla es una corrección con un motivo (queda en el historial), que un agente de IA solo puede proponer.
- **Hoja separadora** para escaneos por lotes de un escáner central: se imprime en [Clasificación › Papel](/settings/filing), ver [Escanear](/help/scan).
- **Series de números:** además de la serie predeterminada, una serie por espacio o por caja con su propio prefijo y formato – \`F-00012\` para la empresa, \`PRIV 0007\` en casa. Cada serie cuenta por sí misma; un número nunca se da dos veces, tampoco después de eliminar un documento. Si se borra un ASN mal leído o mal escrito, el siguiente número retrocede, pero nunca a una etiqueta ya impresa. Las etiquetas y *Conservar el papel* usan la serie del documento; la hoja de etiquetas imprime la serie elegida.
- **Hojas ASN** en lugar de etiquetas: una hoja con el código QR del número en ambas caras, que se coloca delante del documento antes de escanear (ver [Escanear](/help/scan)). Al imprimirlas, sus números cuentan como impresos, igual que con las etiquetas.
- Ajustes: [Clasificación › Papel](/settings/filing).
`,"./es/pay.md":`# Pagar y ficheros bancarios

Los contratos y el dinero son cosa del ERP: Docs es el lugar donde están los papeles. Un documento se vincula a un contrato con una **etiqueta** (por ejemplo «Seguro del coche»); Docs no lleva contratos, cuentas ni apuntes propios. Lo que pertenece al documento se queda en Docs.

## Pagar una factura

- **Reconocido en el documento:** vencimiento, importe, IBAN y beneficiario se leen y se ofrecen como sugerencias en la bandeja; los plazos pueden convertirse en [recordatorios](/help/reminders).
- **Código QR para la app del banco** junto a cada factura pendiente: el **GiroCode** para pagos en euros y la **factura QR suiza** para CHF o EUR a un IBAN de Suiza o Liechtenstein (la dirección del beneficiario y la referencia QR o RF se introducen una vez en la factura). Beneficiario, IBAN, importe y concepto se pueden cambiar en el recuadro; el código se actualiza al momento. **Leer código QR** pasa al recuadro una factura QR o un GiroCode impreso en la factura escaneada.
- **Comprobación del IBAN** para todos los países IBAN, sin conexión: longitud, estructura y dígitos de control; para 13 países (p. ej. Francia, Italia, España, Bélgica, Polonia) también el dígito de control del número de cuenta. El nombre del banco y el BIC salen del directorio bancario integrado (Alemania, Austria, Suiza, Francia, Italia, España, Países Bajos, Bélgica, Reino Unido y más). Para IBAN alemanes, un administrador puede subir el fichero de códigos bancarios del Bundesbank (TXT de bundesbank.de) en [Administración › Códigos bancarios](/admin/bank-codes); tiene prioridad y añade la localidad.
- **Comprobación ligera del beneficiario:** Docs compara con los beneficiarios de tus propias facturas y avisa si un interlocutor conocido tiene de pronto un IBAN nuevo, o un IBAN conocido otro nombre. La comprobación real del beneficiario la hace tu banco.

Docs no paga ni contabiliza nada: pagas en la app de tu banco y la etiqueta «pagado» (o el botón de flujo de trabajo «Pagado») marca la factura.

## Los ficheros bancarios son documentos

Los extractos y ficheros de pagos que vienen del banco o van a él se quedan en Docs como documentos:

- **Extracto bancario:** camt.053 y camt.052 (XML), MT940 (\`.sta\`) y CSV de la banca online (los formatos habituales de bancos alemanes, austriacos, suizos, franceses, neerlandeses, italianos y españoles).
- **Fichero de pagos:** pain.001 (transferencias SEPA), por ejemplo generado por el ERP.

Docs los reconoce al guardarlos y fija el tipo de documento con la **cuenta (IBAN)**, el **periodo** o la **fecha de ejecución**, el **total** (uno por moneda, nunca sumados) y el **número de movimientos**: se pueden buscar y etiquetar como cualquier otro documento. Al abrirlos se muestran como **tabla** (fecha, importe, contraparte, concepto) en vez de XML o CSV; el fichero original queda a un clic. Un CSV con un formato que Docs no conoce sigue siendo un documento CSV normal. Docs no contabiliza ni concilia nada.

## Facturas electrónicas

Una **factura electrónica** – una XRechnung (XML) o un PDF con los datos de la factura adjuntos (ZUGFeRD, Factur-X) – trae sus valores: número, fecha de la factura, vencimiento, importes bruto, neto y del impuesto con la moneda, el vendedor con su NIF-IVA e IBAN, las referencias del comprador y del pedido, y si es una factura o una nota de crédito. Docs los ofrece como valores **de la factura electrónica**, por delante de lo que lee en el texto: archivar en la pila los aplica, y en el documento **Aplicar** rellena lo que aún está vacío; un valor que hayas puesto tú siempre se queda. Una XRechnung sin PDF se muestra como **tabla** de sus líneas, impuestos y totales; un PDF conserva sus páginas y muestra debajo los datos de la factura electrónica. Avisos como «El neto más el impuesto no da el importe bruto» aparecen en el documento, en tu idioma. Docs no contabiliza nada. Para ver, descargar y enviar, Docs compone una XRechnung sin PDF como un **PDF** legible: vendedor, destinatario, líneas, impuestos, totales, pago y las observaciones. Cada página indica que Docs la creó a partir del XML; el archivo XML sigue siendo el original y es la factura que vale (**Original** lo descarga).

## Monedas

Cada factura conserva su **moneda** (EUR, CHF, GBP, …); los importes se muestran con ella en el formato de tu idioma. El GiroCode es solo para euros; la factura QR suiza admite CHF y EUR.

## País y año fiscal

En [Ajustes](/settings) › País indicas dónde declaras tus impuestos (sin ajuste, Docs lo deduce de tu idioma). Las vistas «Impuestos del año pasado» e «Impuestos de este año» siguen su **año fiscal**: Reino Unido desde el 6 de abril, Australia desde el 1 de julio, Nueva Zelanda, India y Hong Kong desde el 1 de abril, Sudáfrica desde el 1 de marzo, en el resto el año natural. Un IBAN de otro país recibe la nota «cuenta en el extranjero».
`,"./es/people.md":`# Personas, espacios, administración

Cada persona tiene un **espacio personal**; las **entidades** (hogar, empresa) tienen miembros. Cada espacio se puede compartir para leer o para escribir, y cada documento pertenece a un espacio. Ajustes: [General](/settings).

## Inicio de sesión

- **Sin inicio de sesión** (\`DOCS_AUTH=none\`, configuración \`examples/single.env\`): Docs funciona para una sola persona, solo en esta máquina.
- **Con inicio de sesión** (\`DOCS_AUTH=local\`): cada persona tiene un usuario y una contraseña (al menos 10 caracteres) e inicia sesión en la tarjeta de inicio de sesión de Docs. \`DOCS_ADMIN_LOGIN\` y \`DOCS_ADMIN_PASSWORD\` en \`.env\` crean el primer administrador (una sola vez; después cambia la contraseña en Docs). El inicio de sesión solo funciona por **https** ([Accesible desde fuera](/help/reach)).
- **Desde internet** (\`DOCS_AUTH_PROXY=authelia\`): las mismas cuentas inician sesión en la página de Authelia, con un segundo factor. Con \`external\` (por ejemplo Authentik), las personas vienen de ese servicio.
- **Con una cuenta de un servicio de inicio de sesión** (OpenID Connect, \`DOCS_OIDC_ISSUER\`): si está activado en el servidor, la tarjeta de inicio muestra también *Iniciar sesión con …* (Pocket ID, Authentik, una cuenta de empresa). Conecta tu cuenta una vez en [Ajustes › General](/settings) › Inicio de sesión con *Conectar* y tu contraseña de Docs; la contraseña sigue siendo válida. Este inicio de sesión dura 12 horas si no se configura otra cosa.
- Tras unas cuantas contraseñas erróneas para un usuario desde una dirección (o muchas desde una dirección), cada nuevo intento desde allí espera más, hasta 15 minutos; desde otra dirección la cuenta sigue funcionando, así que nadie puede bloquearla. Esto sobrevive a un reinicio.
- **Aplicaciones y herramientas de IA:** la aplicación de escritorio (modo servidor) recibe una **clave de dispositivo** cuando la confirmas – solo puede subir archivos a tu espacio personal. Las herramientas de IA llegan a Docs por MCP con una clave que tiene tus permisos; borrar, mover, compartir, cambiar derechos y las demás herramientas marcadas como propuestas se convierten en propuestas que confirmas, los demás cambios se hacen directamente, las herramientas solo para personas se rechazan. El Docs propio de la aplicación de escritorio (*Solo este equipo*) exige su clave de instalación en cada petición. Consulta [Aplicación de escritorio](/help/desktop) e [IA](/help/ai).

![Formas de iniciar sesión: tarjeta de inicio, servicio de inicio de sesión, clave de dispositivo, clave de instalación, clave MCP](/help/signin-paths.png)

## Contraseña y sesiones

- **Persona nueva:** un administrador la crea en [Administración › Personas](/admin/people) con nombre, usuario y correo. Una contraseña puesta allí es de un solo uso: la persona elige la suya al iniciar sesión por primera vez. Sin contraseña, elige **Restablecer contraseña** para obtener una de un solo uso.
- **Fijar una contraseña** a otra persona requiere tu propia contraseña. Con Authelia cada persona necesita una dirección de correo.
- **Cambiar tu contraseña:** [Ajustes › General](/settings) › Cambiar contraseña. Tus otros dispositivos cierran sesión.
- **Cerrar sesión** termina esta sesión; **Cerrar sesión en todas partes** termina las sesiones en todos tus dispositivos (por ejemplo, tras perder un móvil). Si iniciaste sesión a través de Authelia, también cierra la sesión allí.
- **Cerrar sesión con escaneos en espera:** Docs pregunta antes: enviarlos ahora, guardarlos para ti (solo se envían cuando vuelvas a iniciar sesión, nunca con otra cuenta) o eliminarlos. Además, el dispositivo olvida tu enlace de entrada y el escaneo empezado.
- **Olvidada:** un administrador elige **Restablecer contraseña** en la persona, en [Administración › Personas](/admin/people), y confirma con su propia contraseña. Docs muestra una sola vez una **contraseña de un solo uso**: entrégala en persona. Las sesiones de esa persona terminan; en el siguiente inicio de sesión primero define una contraseña nueva.
- **Ningún administrador puede entrar:** en el servidor \`docker compose exec docs python -m app.auth set-password <login>\`.
- No hay restablecimiento por correo.

## Administración

Los administradores tienen su propia entrada de menú **Administración** (junto a los ajustes; en el teléfono, en *Más*): [Personas](/admin/people) (crear, administrador, activa, restablecer contraseña), [IA](/admin/ai), [Copias de seguridad](/admin/backup), [Importar](/admin/import), [Cuarentena](/admin/quarantine), [Aplicaciones](/admin/apps), [Códigos bancarios](/admin/bank-codes) e [Idiomas del reconocimiento de texto](/admin/ocr-languages). Reciben los avisos sobre copias de seguridad e integridad. Siempre queda al menos un administrador activo.

Con más de una persona, solo los administradores crean, cambian y eliminan las **etiquetas, remitentes, tipos de documento y flujos de trabajo** compartidos; todos los usan. El registro muestra a cada persona solo las entradas de documentos y espacios que puede leer.

## Grupos

Los grupos facilitan organizar los accesos cuando hay muchas personas: en [Administración › Personas](/admin/people) › **Grupos** un administrador crea un grupo (nombre, descripción), añade o quita personas y da al grupo derecho de **lectura** o **escritura** sobre entidades. Cada miembro recibe ese acceso; si alguien tiene además un derecho propio, cuenta el más alto. Sacar a una persona de un grupo (o eliminar el grupo) le quita el acceso al instante: listas, búsqueda, Preguntar, contadores, exportación y el agente lo siguen de inmediato.

- Un **espacio personal** solo lo abre a un grupo su propietario: [Ajustes › General](/settings) › el espacio › *Compartir con un grupo*.
- **Servicio de inicio de sesión delante:** con \`DOCS_AUTH_PROXY=external\` (por ejemplo Authentik) un grupo puede *tomar sus miembros del servicio de inicio de sesión*: quien esté allí en el grupo del mismo nombre es miembro en Docs, comprobado en cada inicio de sesión. Con \`authelia\`, Docs manda y escribe los nombres de los grupos en el archivo de usuarios de Authelia (utilizables en sus reglas de acceso).
- **OpenID Connect:** con \`DOCS_OIDC_ISSUER\` los grupos también pueden tomar sus miembros de ese servicio; quien esté en el grupo de administradores (\`docs-admins\`) pasa a ser administrador. Ambas cosas se comprueban en cada inicio de sesión.
- **Los derechos terminan al instante:** quitar a una persona de un grupo, un grupo de un espacio o un miembro de un espacio surte efecto de inmediato; *Deshacer* devuelve el derecho.
- **Límite con un servicio de inicio de sesión delante:** tras *Cerrar sesión en todas partes* o un restablecimiento de contraseña, Docs rechaza las sesiones del servicio que ya vio. Una sesión que Docs nunca vio (iniciada en el servicio, Docs aún no abierto) sigue siendo válida hasta que caduca en el servicio (Authelia: \`session.expiration\` e \`inactivity\`).
`,"./es/reach.md":"# Accesible desde fuera\n\n![Vías de acceso: puertos y direcciones, proxy inverso, servicio de inicio de sesión, Docs, servicios, servicios en la nube](/help/architecture.png)\n\nPrincipio: **abrir lo menos posible.** Cada puerto se publica solo en la dirección indicada para él en `.env`. Docker pasa por alto el cortafuegos de la máquina (las reglas de ufw no se aplican), así que esa dirección es el límite real: nunca `0.0.0.0` para la app.\n\n| Configuración | Abierto a internet | Fuera de casa |\n|---|---|---|\n| `single.env` | nada | – |\n| `team-lan.env` | nada | VPN |\n| `team-full.env` | 443 entrada, 25 correo | VPN; entrada, correo |\n| `exposed-caddy.env` | 443 app con Authelia | en todas partes |\n| `exposed-npm.env` | 443 app con Authelia | en todas partes |\n\n## Cómo encajan las piezas\n\nLa imagen de arriba, de fuera hacia dentro:\n\n- **Puertos:** cada uno tiene su propia dirección en `.env`: 443 (y 80) para los sitios públicos del proxy, 8443 para el sitio de la red doméstica en la dirección LAN, 25 para el receptor de correo. El puerto propio de la app (8090) y el puerto de entrada (8091) se quedan en `127.0.0.1`.\n- **Proxy inverso:** Caddy o Nginx Proxy Manager recibe el https y lo pasa a Docs – para la app pública solo después de que Authelia dijo que sí, junto con el secreto compartido `DOCS_PROXY_SECRET`.\n- **Docs** sirve la app, la API, MCP para las herramientas de IA y las subidas de la aplicación de escritorio. El puerto de entrada y el receptor de correo no tienen red hacia Docs: entregan los archivos por un socket Unix que solo acepta entradas. El contenedor del agente llega a Docs del mismo modo, por su propio socket y con una clave de corta duración.\n- **Dentro:** el sandbox, el antivirus y el lector de IA están en una red sin internet; solo Docs llega a la base de datos. Los servicios fuera de tu red (proveedores de IA, Microsoft 365, WebDAV, buzones) solo se usan donde los configuras.\n- Cada ajuste es una línea en `.env`; la lista completa está en `.env.example` y en el README.\n\n## En la red doméstica (Caddy)\n\nDocs solo inicia sesión por **https**; por http simple hacia el servidor responde «se requiere https». Caddy (perfil `caddy`) da a la red doméstica su propia dirección:\n\n1. En `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` y `DOCS_LAN_BIND=` la dirección de esta máquina en la red doméstica (`hostname -I`, por ejemplo `192.168.178.20`).\n2. En el DNS del router (o en el archivo hosts de cada dispositivo): `docs.home.arpa` → esa dirección.\n3. Abre `https://docs.home.arpa:8443`. El certificado procede de la autoridad de certificación propia de Caddy; instala una vez su certificado raíz en cada dispositivo. Obtenlo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Ajustes › Seguridad › Instalar certificado › Certificado de CA*; iPhone: abre el archivo, instala el perfil y actívalo en *General › Información › Ajustes de confianza de certificados*; Windows y macOS: impórtalo como entidad raíz de confianza.\n\nEste sitio tiene su propio puerto (8443), publicado solo en la dirección de la red local. No se fía de la dirección del cliente: detrás de Docker rootless, Docker Desktop, Podman o IPv6, cualquier conexión puede parecer que viene de la red doméstica.\n\nSolo en una red en la que confíes plenamente: `DOCS_INSECURE_COOKIE=1` permite iniciar sesión por `http://<máquina>:8090` simple; la contraseña y la sesión se pueden leer entonces por el camino.\n\n## Fuera de casa con VPN\n\nLa VPN la configuras tú; Docs no necesita nada para ello:\n\n- **Fritzbox / router con WireGuard:** en la Fritzbox «VPN (WireGuard)», conecta el móvil con un código QR. El móvil puede activar la VPN por sí solo cuando no está en la wifi de casa.\n- **Tailscale o Headscale:** en el móvil y en la máquina Docker. El sitio de la red doméstica escucha solo en la dirección local: haz que la máquina anuncie la red doméstica como ruta de subred, o pon en `DOCS_LAN_BIND` su dirección de Tailscale.\n\nSi no se puede acceder a Docs (VPN desactivada, sin red), la app se abre igualmente y pregunta por la VPN. Los escaneos esperan en el dispositivo; si la entrada es pública (`DOCS_INTAKE_URL`), la app también los intenta por tu enlace de entrada personal, y el aviso solo dice que llegan allí cuando uno ya ha llegado.\n\n## Solo la entrada, pública\n\nEl puerto de entrada recibe escaneos y archivos con un código personal y no muestra nada:\n\n1. En `.env`: perfiles `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (largo, aleatorio), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. En el DNS: `in.your-domain.com` → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina Docker.\n3. Caddy obtiene el certificado por sí mismo. Tu enlace personal está en [Ajustes › Fuentes](/settings/sources).\n\nEl puerto de entrada en sí se queda en `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy llega a él. Nunca está detrás del servicio de inicio de sesión: el código personal es la llave.\n\n## Toda la app en internet (Authelia)\n\nSolo con un servicio de inicio de sesión delante: **Authelia** (perfil `authelia`) pide la contraseña **y** un segundo factor (app de autenticación o llave de acceso) antes de que se pueda llegar a nada de Docs. En casa sigue la tarjeta de inicio de sesión de Docs: la misma cuenta, la misma contraseña.\n\n1. Parte de `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, los hosts `DOCS_APP_HOST` (la app) y `DOCS_AUTH_HOST` (la página de Authelia) bajo un mismo dominio `DOCS_AUTH_DOMAIN`, y además `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS de ambos hosts → tu dirección pública; en el router, los puertos 80 y 443 hacia la máquina. Después `docker compose up -d`; las claves de Authelia se crean solas.\n3. Abre la dirección de la app, inicia sesión en la página de Authelia como administrador y configura el segundo factor. Authelia envía un código de confirmación: por correo si `DOCS_AUTH_SMTP_*` está definido; si no, a un archivo; el primero de todos lo lees en el servidor con `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSin servicio de inicio de sesión (`DOCS_FORWARD_AUTH=off`), el sitio público rechaza todas las peticiones. Los túneles a través de servicios ajenos (p. ej. Cloudflare) no están previstos: rompen el cifrado.\n\n**Dos cosas protegen el acceso:**\n\n- `DOCS_PROXY_SECRET` (créalo con `openssl rand -hex 32`): solo el paso de inicio de sesión de Caddy o NPM lo envía a Docs, y Docs solo acepta a una persona del proxy junto con él. Un host de proxy sin el fragmento de Authelia muestra entonces la tarjeta de inicio de sesión en lugar de entregar la cuenta de alguien. Sin el secreto, Docs no arranca en esta configuración.\n- Un dominio propio para Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con el portal en `auth.docs.example.com`. Cada sitio bajo el dominio de la cookie recibe la cookie de inicio de sesión de Authelia, así que no uses `example.com` si allí funcionan otras cosas.\n\n**Cuánto dura un inicio de sesión:** `DOCS_AUTH_INACTIVITY` (por defecto 1h sin peticiones), `DOCS_AUTH_EXPIRATION` (12h como máximo), `DOCS_AUTH_REMEMBER_ME` (3d con «recordarme»; `-1` lo desactiva). Cuando un inicio de sesión ha caducado, la app instalada va sola a la página de Authelia y después vuelve a la página en la que estaba.\n\n**Enlaces con clave propia:** la suscripción al calendario (`/calendar/…`) y los botones de los recordatorios (`/act/…`) pasan por delante de Authelia, para que el calendario del teléfono pueda obtener los vencimientos desde fuera. Docs firma estos enlaces y caducan; quien tenga uno puede usarlo: renueva el enlace del calendario en [Ajustes › Recordatorios](/settings/reminders) si ha caído en malas manos. Unas semanas antes de que caduque el enlace del calendario, Docs te lo recuerda.\n\n## Personas con Authelia\n\nNadie edita archivos: Docs gestiona las personas y escribe él mismo la lista de usuarios de Authelia.\n\n- **Primer administrador:** desde `.env` en el primer arranque.\n- **Crear, desactivar, hacer administrador:** [Administración › Personas](/admin/people), como siempre. Desactivada significa que ya no puede iniciar sesión, ni en la tarjeta de inicio de sesión ni a través de Authelia; las sesiones abiertas terminan.\n- **Contraseña:** una sola contraseña para ambas vías. Un cambio, o un restablecimiento por parte de un administrador (contraseña de un solo uso), vale para las dos a la vez.\n- **Segundo factor:** cada persona lo configura en la página de Authelia (enlace en [Ajustes › General](/settings)). Sin correo, los administradores encuentran los códigos en Administración › Personas › **Mensajes de inicio de sesión** y los entregan en persona.\n- **En Docs:** espacios, entidades, membresías, administradores. **En Authelia:** el segundo factor y el inicio de sesión desde fuera.\n- **Dirección de correo:** necesaria para cada persona, porque Authelia envía allí los códigos del segundo factor.\n- **Restablecer, desactivar, «Cerrar sesión en todas partes»:** Docs también termina las sesiones de Authelia que ha visto. Límite: Authelia no le dice a Docs cuándo inició sesión una sesión; Docs se guía por cuándo la vio por primera vez. Una sesión que antes nunca llegó a Docs, y su uso en otros sitios bajo el mismo dominio de cookie, duran hasta que Authelia las termine: mantén «recordarme» corto.\n- **Otros servicios:** Authentik (como en la Werkbank) con `DOCS_AUTH_PROXY=external` y `DOCS_FORWARD_AUTH=authentik`; las personas se gestionan entonces en Authentik y Docs incorpora a cada una en su primera visita. Un directorio de usuarios con interfaz web como LLDAP (contenedor propio) puede estar detrás de Authelia o Authentik.\n\n## Nginx Proxy Manager\n\nPerfil `npm` (plantilla `exposed-npm.env`), se gestiona en el navegador en `http://127.0.0.1:81` en la máquina (desde otro sitio: `ssh -L 81:127.0.0.1:81 <máquina>`). Su primer inicio de sesión `admin@example.com` / `changeme` es de conocimiento público: cambia enseguida correo y contraseña. Luego tres proxy hosts, cada uno con «Request a new SSL Certificate», «Force SSL» y «HSTS», y en *Advanced* el texto del archivo de la carpeta `npm/`:\n\n| Host | Reenviar a | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| entrada | `intake`, 8091 | `intake-advanced.conf` |\n\nEl configurador de la página de inicio muestra estos proxy hosts con tus nombres y el texto de *Advanced* listo para copiar.\n\n`docs-advanced.conf` también envía `DOCS_PROXY_SECRET` (`authelia-init` lo escribe para NPM a partir del `.env`). Úsalo en cada host de proxy hacia `docs` que pase por Authelia; un host sin él no puede nombrar a ninguna persona.\n\nNPM sirve todos los hosts en su puerto público 443; un host para la red doméstica también sería accesible desde internet. En casa usa la dirección de Authelia, o elige Caddy, que sirve la red doméstica en un puerto propio.\n\n## Compartir desde el móvil\n\nAndroid: la app instalada y la app de entrada instalada aparecen en el menú de compartir (Chrome, Edge, Samsung Internet; no Firefox); lo compartido espera en el móvil hasta que Docs o el puerto de entrada estén accesibles. iPhone: un atajo que cada persona crea una vez con su propio enlace de entrada; solo necesita el puerto de entrada, sin VPN. Paso a paso: [Escanear con el móvil y el PC › Compartir desde el móvil](/help/scan#compartir-desde-el-movil).\n","./es/reminders.md":`# Recordatorios

En [Ajustes › Recordatorios](/settings/reminders) eliges dónde te llegan los recordatorios: correo electrónico, push al móvil, Telegram, WhatsApp, ntfy, webhook. También hay una **suscripción de calendario** para el móvil con todos los vencimientos pendientes.

- Telegram, WhatsApp, ntfy y los webhooks pasan por servidores de terceros; por eso los mensajes allí son **breves** por defecto (sin título, importe ni nombres).
- Quién recibe un recordatorio se indica en su campo **Para** (ver abajo); cada persona lo recibe por sus propios canales, en el idioma en que usa Docs (elegido en Ajustes › General; mientras tanto, el idioma de la instalación, \`DOCS_LANGUAGE\`).
- Una copia de seguridad programada que falla también llega así a los administradores.
- La dirección del calendario es la llave de estas fechas: guárdala para ti. Vale un año (la página muestra hasta cuándo); **Nueva dirección del calendario** crea otra en cualquier momento y la anterior deja de funcionar al instante.

## Telegram: tu ID de chat

Telegram se ofrece en cuanto la administración ha creado un bot (en Telegram con [@BotFather](https://t.me/BotFather)) y ha puesto su token como \`DOCS_TELEGRAM_TOKEN\`. El **ID de chat** le dice al bot a quién escribir:

1. Abre el bot en Telegram (la administración te dice su nombre) y envíale **/start**. Un bot solo puede escribir a quien le escribió primero.
2. Busca tu ID de chat, un número como \`123456789\`. La administración lo ve tras tu /start en \`https://api.telegram.org/bot<token>/getUpdates\` (\`"chat":{"id":…}\`). Si no, un bot como @userinfobot te lo responde – es otro servicio, que conoce así tu cuenta de Telegram.
3. Escribe el número en [Ajustes › Recordatorios](/settings/reminders) › Telegram y pulsa **Probar**.

Para un grupo: añade el bot al grupo, escribe algo allí y usa el ID del grupo (empieza con un menos, p. ej. \`-100123456789\`).

## Recordatorios en un documento

En cada documento, **Recordar** programa un recordatorio para un día: con un mensaje breve y el campo **Para**. Docs lo envía ese día a partir de las 8. Una respuesta a una carta puede traer su propio recordatorio del plazo.

## Para: a quién llega un recordatorio

El campo **Para** existe en los recordatorios de un documento y en el paso «Recordar» de los flujos de trabajo.

- **Personas:** usted y las personas con las que comparte un espacio (administradores: todas).
- **Un espacio:** o bien *todos los que pueden leer*, o bien *solo quienes pueden escribir*.
- **Un grupo:** sus miembros.
- **El espacio del documento** (flujos de trabajo): las personas del espacio en el que está el documento.
- Vacío: quien lo creó. Los flujos que trae Docs llegan, como antes, a todos los que pueden escribir en el espacio.

Docs determina los destinatarios al enviar: quien haya dejado un grupo o un espacio para entonces no recibe nada; quien se haya unido, sí. Quien aparece dos veces (directamente y por un grupo) lo recibe una sola vez. Solo se informa a las personas que pueden leer el documento; una persona sin derecho de lectura se rechaza ya al guardar. Para recordar a otros hace falta derecho de escritura en el espacio del documento; para recordarse a uno mismo basta el de lectura. Los agentes solo proponen recordatorios.

## Plazos y citas del texto

Además del vencimiento, Docs lee del texto de un documento los **plazos de cancelación**, los **plazos de recurso**, las **fechas de vencimiento** (documento de identidad, garantía, fin de contrato) y las **citas** con su hora, mediante reglas («válido hasta», «plazo de cancelación: antes del», «cita el … a las 10:30», «en el plazo de un mes» contado desde la fecha de la carta). Aparecen en la página del documento y en los detalles de la pila con ✓ encontrado o ? revisar.

- **Crear recordatorio** crea un recordatorio unos días antes (dos semanas antes de un plazo de cancelación, un mes antes de un vencimiento, una semana antes de un plazo de recurso, un día antes de una cita) para las personas de **Para**; entonces aparece también en la suscripción de calendario. × descarta una entrada; no vuelve al leer de nuevo el documento.
- **Buscar de nuevo** vuelve a leer el texto; **con IA** pregunta también al modelo de lenguaje (sus hallazgos llevan ✦ y casi siempre hay que revisarlos).
- Documentos existentes: **Buscar ahora** en [Ajustes › Recordatorios](/settings/reminders) los revisa todos en segundo plano, por reglas, y si quieres también con IA (una solicitud por documento).
`,"./es/scan.md":`# Escanear con el móvil y el PC

En [Escanear](/scan) fotografías papel; Docs encuentra las esquinas, endereza y recorta. Puedes ajustar el marco con la lupa y elegir un filtro (color, grises, blanco y negro). Varias páginas forman un solo PDF. Docs elimina las sombras y alisa hojas dobladas u onduladas. Si el borde de la hoja no está claro, la página muestra **Revisar esquinas**: tócalo y mueve las esquinas si hace falta. Tu foto siempre se conserva. Con varias páginas, **Enderezar y seguir** lleva a la siguiente dudosa; con ‹ › las recorres todas. Todas las páginas reciben el mismo blanco. Si la hoja está cortada en el borde de la foto, o la foto está borrosa o demasiado oscura, Docs pide otra: **Repetir foto** sustituye solo esa página. También puedes dejarla; lo que falta queda en blanco. **Serie** es para muchas hojas: sostén la cámara encima; Docs dispara en cuanto una hoja está quieta y clara en la imagen y sigue trabajando en segundo plano. Todas las páginas forman un documento hasta que tocas **Documento siguiente**, que lo archiva. Solo avisa una página con un problema. En hojas dobladas el marco muestra el pliegue; los pequeños puntos blancos de los lados también se mueven, y un doble toque quita uno.

- **Hacer foto** abre la cámara del móvil (en vistas incrustadas, a veces la galería).
- **Cámara en directo** (en el PC) muestra la imagen de la cámara en la propia página y sigue abierta para varias páginas.
- **En el PC:** arrastra fotos al recuadro o usa la webcam.
- Sin conexión, los escaneos esperan en el dispositivo y se suben después. Si Docs rechaza alguno (demasiado grande, enlace ya no válido…), se queda con su motivo en **Escaneos en espera** en esta página: reintentar, guardar como PDF o eliminar.
- Las fotos originales se guardan junto al PDF; sus metadatos (EXIF), solo si así lo eliges.

## Código QR de un tique de caja

**Escanear código QR** en [Escanear](/scan) lee el código QR de un tique de caja: con la cámara si el navegador puede, si no, desde una imagen que elijas.

- **Un enlace a un tique digital:** Docs muestra la dirección (el host) y **Obtener tique**. Solo ese clic obtiene el tique: una solicitud al exterior, solo por https, nunca a una dirección de tu propia red (tampoco tras una redirección), 20 MB como máximo. Un PDF o una imagen llega a tu pila como una subida (con el enlace como origen); una página web se convierte en PDF si el administrador configuró la conversión a PDF (la página misma se guarda como original); si no, espera en cuarentena como cualquier archivo HTML.
- **El código TSE de un tique alemán** (KassenSichV, impreso en los tiques de papel): Docs lo lee sin ninguna solicitud: fecha y hora, importes brutos por tipo de IVA, total, efectivo o tarjeta y los números de la TSE. Un tique escaneado o subido con este código recibe fecha, total y el tipo *Tique de caja* como sugerencias encontradas; un valor que hayas puesto se mantiene. La firma del código no se comprueba.

## Compartir desde el móvil

### Android

Docs instalado (y la app de entrada instalada) aparecen en el menú de compartir de otras apps: galería, gestor de archivos, app de correo, visor de PDF. Funciona en **Chrome**, **Edge** y **Samsung Internet**: instala la app en ese navegador (*Instalar aplicación* o *Añadir a pantalla de inicio*) y ábrela una vez con conexión. **Firefox para Android no puede**: no admite aplicaciones web como destino de compartir (Web Share Target); para esto instala Docs con uno de los otros navegadores, aunque uses Firefox para lo demás.

Docs acepta todos los tipos de archivo que guarda: PDF, imágenes (también HEIC), archivos de Office y OpenDocument, texto, CSV, correos (\`.eml\`, \`.msg\`), ZIP y archivos CAD. Los programas y scripts no se ofrecen. Cada archivo se convierte en un documento propio y pasa las mismas comprobaciones que una subida (antivirus, sandbox, cuarentena). Docs lee por sí mismo el texto de PDF, imágenes, correos y archivos de Office; un PDF con contraseña espera a que lo abras una vez (ver [Buscar, filtrar, preguntar](/help/documents)).

**App completa (*Compartir › Docs*):**

- Los archivos compartidos se guardan primero en el móvil y luego Docs se abre con un breve diálogo: **título** (para un solo archivo), **etiquetas**, **espacio** (por defecto: la bandeja de tu espacio personal). *Enviar* envía con estos datos; *Enviar tal cual*, sin ellos. **Cerrar el diálogo (o *Más tarde*) no envía nada:** lo compartido se queda en **Escaneos en espera** como «Compartido – aún no enviado», con *Enviar* y *Eliminar*.
- **Sin conexión** (VPN apagada, sin red): lo compartido espera en **Escaneos en espera** en la página [Escanear](/scan) y se sube en cuanto Docs vuelve a estar accesible. No se pierde nada.
- **Sesión cerrada o caducada:** lo compartido también espera y se sube tras iniciar sesión, solo con la cuenta de la última persona que inició sesión en este móvil, nunca con otra. Si nadie había iniciado sesión, a la siguiente persona que lo haga se le pregunta si los archivos son suyos: *Sí, mío*, *No, no es mío* (se quedan para la siguiente persona) o *Eliminar*.
- **Un texto o un enlace compartido** sin archivo (por ejemplo con *Compartir* del navegador) se convierte en una **nota**: un pequeño documento de texto con el texto y el enlace, que se puede buscar como cualquier documento. El texto que acompaña a archivos (por ejemplo el asunto de un correo) no se guarda; pon un título al documento en el diálogo.

**App de entrada (*Compartir › Docs intake*):** el enlace de entrada personal instalado es un destino propio de compartir, útil fuera de casa cuando solo está abierto el puerto de entrada. Un breve diálogo nombra los archivos: *Enviar* los sube a tu espacio personal (en cuanto hay conexión; sin etiquetas ni espacio), *Eliminar* los quita del móvil; cerrar no envía nada: se quedan en **Escaneos en espera**, aún sin enviar, con *Enviar* y *Eliminar*. El texto compartido también se convierte en una nota.

**Seguridad:** solo se acepta lo que llega por el menú de compartir (no el formulario de otro sitio web), y el diálogo dice de qué aplicación vienen los archivos – o que una aplicación o página no lo dice; envía solo lo que acabas de compartir tú. Los archivos que Docs no aceptaría (un tipo que no guarda, o más grandes que su límite) se marcan en el diálogo y nunca se envían; para ellos solo se ofrece *Eliminar*. Lo que compartes tras cerrar sesión sigue siendo tuyo: nunca se ofrece a la siguiente persona que inicia sesión en este teléfono.

### iPhone y iPad: tu propio atajo

Apple no deja entrar a las aplicaciones web en el menú de compartir (las apps web de Safari no pueden ser destino de compartir). En su lugar, cada persona crea una vez un **atajo** en la app *Atajos* de Apple, con su propio enlace de entrada dentro; por eso no hay un atajo ya hecho para descargar. El enlace es la llave de tu bandeja: no compartas nunca el atajo ni el enlace.

Los nombres de las acciones van en español cuando se conocen y, si no, en inglés entre comillas; también se encuentran en la búsqueda de acciones de *Atajos*.

**Qué envía el atajo:** \`POST\` a tu enlace de entrada \`https://<dirección de entrada>/i/<tu código>\` (exactamente el enlace, sin añadidos), cuerpo de la solicitud *Formulario* (multipart), campo \`files\` de tipo *Archivo*. Docs responde \`{"accepted": 1, "errors": []}\`; un archivo no aceptado aparece en \`errors\` con \`status\` y \`message\` (\`202\` = retenido en cuarentena, \`409\` = ya guardado, \`422\` = rechazado, por ejemplo un programa). Por solicitud como máximo 20 archivos y 100 MB por archivo (lo ajusta el administrador: \`DOCS_INTAKE_MAX_FILES\`, \`DOCS_MAX_UPLOAD_MB\`), unas 30 solicitudes por minuto (\`DOCS_INTAKE_PER_MINUTE\`).

1. En Docs abre [Ajustes › Fuentes](/settings/sources) y copia tu **enlace de entrada**. Si no hay enlace, el administrador no ha hecho público el puerto de entrada (\`DOCS_INTAKE_URL\`, ver [Accesible desde fuera](/help/reach)).
2. Abre la app *Atajos*, pestaña *Atajos*, toca **+** (nuevo atajo) y llámalo «Enviar a Docs».
3. Toca la **ⓘ** (detalles) abajo y activa **«Mostrar en la hoja de compartir»** ("Show in Share Sheet"). Arriba el atajo empieza ahora con el bloque de entrada ("Receive … input from Share Sheet"): toca los tipos y deja activados solo **Imágenes**, **PDF** y **Archivos**. Para el caso sin entrada ("If there's no input") elige "Stop and Respond" (detener).
4. Añade la acción **"Text"** y pega tu enlace de entrada, por ejemplo \`https://in.example.com/i/AbCdEf…\`.
5. Añade la acción **"Repeat with Each"** (repetir con cada elemento) y elige **"Shortcut Input"** (la entrada del atajo). Así cada archivo compartido va en su propia solicitud: uno o muchos funcionan igual.
6. Dentro de la repetición añade **«Obtener contenido de URL»** ("Get Contents of URL"): como URL, la variable **Text** (del paso 4). Toca la flecha (mostrar más): **método** *POST*, **cuerpo de la solicitud** ("Request Body") *Formulario* ("Form"), añadir campo › **Archivo** ("File"), clave \`files\`, valor la variable **"Repeat Item"** (el elemento de la repetición).
7. Opcional, tras la repetición: **"Show Notification"** (mostrar notificación) con la variable **"Repeat Results"** (resultados de la repetición): muestra la respuesta de Docs para cada archivo (\`"accepted":1\` = llegó).
8. **Prueba:** en la app *Archivos* comparte un PDF pequeño › *Enviar a Docs*. La notificación muestra \`"accepted":1\` y el documento está en tu [bandeja](/). La primera vez iOS pregunta si el atajo puede conectarse a tu dirección de entrada: permítelo.

- **Varios archivos a la vez:** selecciónalos y comparte una vez; la repetición los envía uno tras otro. Más de unos 30 archivos en un minuto: algunos se rechazan con «Too many requests»; compártelos de nuevo un minuto después.
- **Sin conexión** el atajo falla («Obtener contenido de URL» da un error) y **nada queda en espera**: a diferencia de las apps, un atajo no tiene cola. Comparte más tarde o abre el enlace de entrada en Safari: la app de entrada guarda escaneos y archivos sin red y los envía después.
- **Nuevo enlace de entrada** (en [Ajustes › Fuentes](/settings/sources), por ejemplo porque el anterior se filtró): el enlace anterior deja de funcionar al instante; cámbialo en la acción *Text* del atajo.
- **Fotos:** iOS comparte las fotos HEIC tal cual; Docs las guarda. Una carta captada con la cámara se comparte mejor como PDF (en la app *Archivos*: *Escanear documentos*).

## Escáner central: bandeja común

Un administrador marca una carpeta de origen como **bandeja común** en [Ajustes › Fuentes](/settings/sources) (por ejemplo la carpeta donde escribe el escáner de la oficina). Docs lee el **destinatario** en el bloque de dirección de cada carta y lo compara con las personas y entidades que conoce y con las formas de escribirlo que ya aprendió.

- **Seguro** (un nombre encaja claramente y ningún otro): el documento va directamente al espacio de esa persona o entidad; nadie más lo ve.
- **Dudoso:** espera en la **[bandeja común](/shared-inbox)**. Un clic en *A …* lo asigna (con deshacer); Docs aprende cómo se escribe ese destinatario en el bloque de dirección (por ejemplo «Familie S.») –nunca las líneas del remitente– y, tras dos asignaciones iguales, envía esas cartas allí por sí mismo.
- **Destinatario equivocado:** en el documento, *Destinatario equivocado* lo devuelve a la bandeja común; después, esas cartas siempre esperan allí.
- Quién ve la bandeja común se ajusta: **solo administradores** (por defecto) o **todos los miembros**. Nadie más ve nunca sus documentos.

## Escaneos por lotes: hojas separadoras

Imprime la **hoja separadora** en [Ajustes › Clasificación › Papel](/settings/filing) (siete idiomas; ambas caras llevan el código) y colócala entre los documentos en el alimentador del escáner. Con **Dividir en hojas separadoras** en una fuente ([Ajustes › Fuentes](/settings/sources); desactivado por defecto, también en las fuentes existentes), cada serie de páginas entre dos hojas se convierte en un documento; con la bandeja compartida, cada uno encuentra su propio destinatario. Las hojas se quitan; el escaneo por lotes queda como documento fuente (archivado) y enlazado con los documentos nuevos. Una etiqueta ASN en la primera página de un documento se lee de su código QR.

- **Hojas ASN** ([Ajustes › Clasificación › Papel](/settings/filing)): hojas separadoras que además llevan un número; coloca una delante de un documento y una fuente con *Dividir en hojas separadoras* activado (o **En las hojas separadoras** en el diálogo Páginas) lo separa ahí y le da ese ASN, sin etiqueta que pegar. Sin dividir, el documento recibe el número y la hoja queda dentro como primera(s) página(s). Cada hoja lleva su número en ambas caras; imprime a una o a dos caras: el reverso vacío de una hoja impresa a una cara se omite.
- **Omitir páginas vacías** en una fuente quita las páginas sin texto y con la imagen vacía (los reversos de un escaneo dúplex); el escaneo en sí queda sin cambios como documento fuente. Una página vacía en medio de una carta también se puede omitir a mano en **Páginas**.

## Carpeta de entrega personal

Con **Carpetas de entrega personales** activado (administradores, [Ajustes › Fuentes](/settings/sources)) Docs crea \`/consume/personal/<login>/\` para cada persona activa. Lo que llega allí –por ejemplo desde un perfil del escáner «Escanear para Anna»– va al espacio personal de esa persona; las subcarpetas se convierten en etiquetas (\`Steuer/2026/beleg.pdf\` recibe *Steuer* y *2026*). Su carpeta se muestra en [Ajustes › General](/settings). Los enlaces en la carpeta se rechazan, la ruta no se puede elegir y la carpeta de una persona desactivada se ignora.

## Cómo lee Docs el destinatario

- Solo cuenta el **bloque de dirección del destinatario**: las líneas justo encima de su línea de código postal (la ventana de dirección). El membrete del remitente, su línea de remite y el texto de la carta nunca deciden.
- Un nombre en el texto («su médico Bob Meier será informado») convierte a esa persona como mucho en candidata.
- Una forma de escribir aprendida solo decide sola tras **dos asignaciones iguales**; antes es la primera sugerencia. *Destinatario equivocado* la desaprende.
- Todo lo aprendido aparece en [Ajustes › Aprendido](/settings/learned) y se puede eliminar allí.
- Si **todos los miembros** ven la bandeja común, cualquiera puede asignar allí cada documento a cualquiera, también a sí mismo; elíjalo solo donde eso esté bien.
- \`DOCS_CONSUME_DISPLAY\` (por ejemplo \`\\\\nas\\scan\`) muestra las carpetas de entrega personales como se conocen en la red.

## Entrada por WebDAV

Una carpeta para escáneres que solo saben WebDAV, apps de teléfono y gestores de archivos: actívala en [Ajustes › Fuentes](/settings/sources) (*Crear una contraseña de aplicación*); allí están la dirección, tu usuario y la contraseña de aplicación.

- **Windows:** Explorador › Este equipo › *Conectar unidad de red* › la dirección (\`https://…/dav/\`, solo https). Windows copia archivos de hasta 50 MB salvo que se suba el límite de su servicio WebClient; Microsoft ya no desarrolla este cliente.
- **macOS:** Finder › Ir › *Conectarse al servidor* (⌘K) › la dirección. **Linux:** Archivos › *Otras ubicaciones* › \`davs://…/dav/\`. **Escáneres y apps:** WebDAV con la dirección, el usuario y la contraseña de aplicación.
- Cada archivo copiado pasa por la entrada normal a tu espacio personal: revisado, la cuarentena para los sospechosos, leído; las subcarpetas se convierten en etiquetas, o en lo que digan los *Niveles de carpeta* (como el script de carpetas: \`korrespondent,feld:Jahr\`).
- La carpeta nunca muestra tu archivo: solo las carpetas que creaste y lo que copiaste en los últimos 10 minutos y sigue en la pila. Borrar allí ese archivo lleva el documento a la papelera; no se puede abrir ni copiar nada hacia fuera.
- **Nueva contraseña** anula la anterior enseguida; *Desactivar* cierra la carpeta. Tras 10 contraseñas erróneas, una dirección espera 10 minutos.
`,"./es/security.md":`# Seguridad

## Archivos que llegan de fuera

- **Comprobación al llegar:** el contenido debe corresponder al nombre del archivo; los PDF con JavaScript, acciones al abrirse, archivos incrustados o formularios que envían datos, los archivos de Office con macros y los archivos comprimidos con programas van a la cuarentena en lugar de a la bandeja.
- **Sandbox (opcional):** comprueba y lee cada archivo que llega de fuera en su propio contenedor, sin internet, base de datos ni almacenamiento. Si no responde, el archivo va a cuarentena.
- **Páginas web (conversión a PDF opcional):** Docs nunca abre un archivo HTML en un navegador por sí mismo. Con la conversión (Gotenberg, su propio contenedor sin internet) la página se convierte en PDF sin JavaScript y sin cargar nada del exterior; el PDF se comprueba como un archivo nuevo. Sin ella, o si falla, la página va a cuarentena.
- **Sin sandbox:** Docs lee cada archivo en un proceso hijo propio con los límites de memoria y tiempo de la sandbox; un archivo que alcanza un límite se guarda sin texto y con una nota. Solo en Windows Docs lee en su propio proceso.
- **Cuarentena:** los archivos que parecen peligrosos o no se pudieron comprobar se apartan en lugar de archivarse. Los administradores los ven en [Administración › Cuarentena](/admin/quarantine) con motivo y origen, y los **liberan** (pasan a ser un documento en la bandeja) o los **descartan**. Un agente de IA solo puede proponer una liberación; una persona la confirma en [Tareas](/tasks). Los archivos del ERP aparecen allí solo como «archivo del ERP»: los administradores pueden descartarlos, solo el ERP los libera.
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

- Tres botones grandes bajo el documento: **Archivar** toma las sugerencias seguras y archiva, **Más tarde** pone el documento al final, **Papelera** lo mueve a la papelera. El siguiente documento aparece al instante.
- Cada decisión se puede deshacer: **Deshacer** en el mensaje, **Z** o Ctrl/⌘+Z; el documento vuelve arriba. **Más tarde** no cambia nada en el documento, por eso no muestra mensaje.
- Al archivar solo se toman los valores encontrados con seguridad; las sugerencias «por revisar» quedan abiertas hasta que las tomes.
- **Fechas:** la fecha de la carta es la que sigue al lugar («Madrid, 3 de marzo de 2025»), la que sigue a «Fecha:» o la que está sola en el encabezado – no un vencimiento, un periodo, una fecha de nacimiento ni «su carta del …». Los nombres de los meses se leen en los siete idiomas, también las fechas chinas y japonesas. Una fecha como 03/04/2025 se lee en el orden de tu país ([Ajustes › General](/settings) › País: primero el mes en EE. UU., primero el día en la mayor parte de Europa); mientras no se elija un país allí, esa fecha queda marcada «revisar».
- **Deslizar en el móvil** recorre la pila y no decide nada: hacia la izquierda, el documento siguiente; hacia la derecha, el anterior, y desde el primero, el último escaneado. No hay animaciones: la tarjeta no se mueve bajo el dedo y la pantalla no se desplaza. La primera vez, una breve indicación sobre los botones dice qué hacer (× la cierra).
- Con teclado (la tarjeta o la página tiene el foco, no mientras escribes en un campo): **→** o **↵** archiva, **←** más tarde, **Supr** papelera, los dígitos **1–9** toman sugerencias de etiquetas.

## ¿Por qué estas sugerencias?

Debajo de las sugerencias, *¿Por qué estas sugerencias?* indica para cada una de dónde viene: su **regla de asignación**, su **nombre** en el texto o las **palabras que Docs aprendió** en este espacio – con *Mostrar*, que abre la entrada en [Ajustes › Aprendido](/settings/learned), donde puedes borrarla. Consulta [Lo que Docs aprendió](/help/learned).

## Cambiar valores y etiquetas

Un toque en un valor (importe, vencimiento, tipo, interlocutor …) toma la sugerencia; un segundo toque o el lápiz ✎ lo abre para editar. ↵ o salir del campo guarda, Esc cancela. Los valores cambiados llevan «✎ por ti». El nombre de una etiqueta no hace nada al tocarlo: **×** a su lado la quita (con Deshacer), **+ Etiqueta** o el campo *Añadir etiqueta…* añade una.

**Siempre un recuadro:** remitente, tipo, fecha e importe tienen siempre uno; sin sugerencia está vacío y con borde discontinuo (**+ Remitente**), y un toque abre el campo – remitente y tipo ofrecen los existentes, un nombre nuevo se crea. Un importe puede llevar su moneda («120 CHF»). Encima de los recuadros, **Espacio** mueve el documento a otro espacio en el que puedes escribir (solo se muestra si hay varios; las sugerencias se calculan de nuevo para ese espacio), y **Objeto** le asigna un objeto de su espacio – una casa, un coche – poniendo la etiqueta del objeto (**Sin objeto** la quita). Ambos con Deshacer. En el teléfono, todo esto está en la hoja *Detalles*.

## Vista grande

Un toque en la página muestra el documento en grande dentro de la app, con todas las páginas y zoom; desde ahí también se abre en una pestaña nueva o se descarga. En el móvil, el botón de arriba a la derecha de la página cambia entre todo el ancho (la página se puede mover arriba y abajo) y toda la altura.

## Páginas giradas y documentos parecidos

- **La página parece girada:** antes de leer un escaneo, Docs comprueba la orientación; si está seguro, lee la página derecha y pregunta *Girar* o *Dejar* (una línea en la tarjeta, ambas con Deshacer). **Páginas** (en los detalles) gira cualquier página a mano o divide el documento: el archivo original nunca se modifica.
- **Se parece a …:** un documento que se parece a otro del espacio (mismo remitente, fecha e importe, o casi el mismo texto) lo indica. *Revisar* lo muestra: abre el otro, marca **No es un duplicado** o mueve este a la papelera. Docs nunca borra un duplicado por sí solo.
- **Escaneo incompleto:** si un lote se escaneó de nuevo porque faltaba una hoja, Docs compara las páginas (su texto y sus cifras, o la imagen de la página si no hay texto) y lo indica en ambos: «todas las páginas están también en …, allí además la página 3». *Eliminar el incompleto…* muestra lo que se traspasa al completo (etiquetas, tipo, remitente, campos, ASN, nota, recordatorios) y pregunta donde ambos tienen valores distintos; después el incompleto va a la papelera, con Deshacer. **No incompleto** quita el aviso. Nada ocurre por sí solo.

## En el móvil y en ventanas estrechas

La página ocupa la parte superior de la tarjeta; debajo están el título, una línea con los valores que caben (remitente, fecha, importe, tipo …), las etiquetas y las etiquetas sugeridas como fichas, y los tres botones. Las fichas llenan el ancho – una fila en el teléfono, hasta dos en una ventana más ancha; **×** quita una etiqueta, un toque en una sugerencia (**+ Nombre**, discontinua) la toma, ambas cosas con Deshacer; lo que no cabe queda tras **+N**. Un toque en los valores (**Detalles**), en **+N** o en **+ Etiqueta** lo abre todo en una hoja: todos los valores, todas las etiquetas, las sugerencias de etiquetas y su motivo. Los títulos y nombres de etiqueta largos terminan en «…».

Las palabras desconocidas nunca se crean sin avisar; las etiquetas nuevas solo aparecen cuando las aceptas.

**Ancho de la página en la tarjeta ancha:** arrastra la línea entre la página y los campos para ensanchar o estrechar la página (← → con la línea enfocada); un doble clic vuelve al ancho automático. El navegador lo recuerda.
`,"./es/start.md":`# Primeros pasos

Docs guarda tus papeles y archivos. Todo lo nuevo llega primero a la **bandeja**; allí revisas las sugerencias y archivas. Encuentras las cosas con la **búsqueda, las etiquetas y las vistas**: no hay carpetas.

- **Traer:** el botón Subir, arrastrar archivos a la ventana, escanear con el móvil, un correo a tu dirección, un buzón, una carpeta de red o una importación desde Paperless-ngx o Papra.
- **Archivar:** en la [bandeja](/) acepta las sugerencias (tecla ↵) o corrígelas.
- **Encontrar:** busca arriba, también con una pregunta («¿Cuándo vence el seguro del coche?»), o abre una vista en [Documentos](/documents).
- **Hacer:** [Tareas](/tasks) muestra lo que vence (por ejemplo facturas sin pagar con fecha de vencimiento).
`,"./es/stats.md":`# Estadísticas

La página [Estadísticas](/stats) (barra lateral; en el teléfono, en *Más*) muestra cifras y gráficos de tu archivo, solo de los documentos que puedes leer. Cada mosaico, cada barra y cada mes abre la lista de documentos con exactamente esos documentos.

## Qué muestra la página

- **Mosaicos:** documentos del periodo, vencimientos en 30 (y 90) días, vencidos y aún *unpaid*, la bandeja con su documento más antiguo, el almacenamiento de los originales.
- **Documentos por mes:** por fecha del documento y por el día en que llegaron a Docs; por año si son más de tres años. Con el ratón o las flechas ves las cifras de un mes; un clic o Intro abre sus documentos.
- **Por tipo, remitentes y etiquetas más frecuentes:** en barras, la más larga primero.
- **Importes por moneda:** la suma por mes o por año, con las notas de crédito.
- **Bandeja:** cuánto tiempo llevan allí los documentos.
- **Reconocimiento:** cuántas veces se aceptó una sugerencia aprendida en lugar de cambiarla (ver [Aprendido](/help/learned)) y de dónde vino el texto: capa de texto, reconocimiento de texto o reconocimiento con IA.
- **Como tabla:** cada gráfico existe también como tabla con enlaces, para lectores de pantalla y para copiar.

## Periodo y espacio

Arriba eliges un **espacio** (o todos) y los **años** de la fecha del documento; de forma predeterminada el año pasado y el actual, *Todos los años* lo incluye todo. Con un periodo, los documentos sin fecha quedan fuera, como en el filtro de fecha de la lista. Bandeja, vencimientos, almacenamiento y reconocimiento muestran el estado actual y solo dependen del espacio.

## Cómo se cuenta

- Una etiqueta superior cuenta también los documentos de las etiquetas que tiene debajo, cada documento una vez, como el filtro de etiquetas de la lista.
- Los importes nunca se suman entre monedas. Una **nota de crédito** cuenta en negativo, un **recordatorio de pago** no cuenta (repite una factura), como en los costes de un objeto.
- La papelera y la bandeja de entrada compartida no cuentan.
- En archivos muy grandes, Docs guarda las cifras hasta un minuto; un archivo pequeño siempre se cuenta de nuevo.

## Más color

En [Ajustes › General](/settings) pon **Color** en *Colorido* (predeterminado *Discreto*, por navegador): los tipos de documento reciben un color, las etiquetas tiñen sus fichas, los iconos del menú se vuelven de color, mosaicos y títulos llevan una barra de color, y en la bandeja los valores encontrados se tiñen de verde y los que hay que revisar de amarillo. Los colores vienen del esquema de colores elegido; el texto mantiene su color para que se lea bien.
`,"./es/workflows.md":`# Flujos de trabajo y tareas

Los flujos de trabajo son una caja de herramientas: **cuando** ocurre algo **y** se cumplen las condiciones, **entonces** se ejecutan acciones. Configúralos en [Ajustes › Flujos de trabajo](/settings/workflows). Con varias personas, los administradores cambian los flujos compartidos.

- **Desencadenantes:** llega un documento, se archiva, se pone una etiqueta, se acerca una fecha, un ritmo (a diario, semanalmente, mensualmente), un botón, un **valor cambia** (a elegir: etiquetas, tipo, remitente, importe, una fecha, un campo propio…; guardar los mismos valores no es un cambio, y el propio cambio de un flujo nunca lo vuelve a iniciar).
- **Condiciones:** tipo, etiquetas, interlocutor, importe, vencimiento, estado, vía de entrada (*fuente*), **buzón** (el nombre del buzón del que vino un correo, p. ej. *Enviados*), texto y campos propios. Al *entrar un documento* el tipo a menudo solo está sugerido: para «buzón es Enviados y tipo es factura» usa *se archiva*.
- **Acciones:** añadir o quitar etiquetas, rellenar un campo (por ejemplo today, today+14, la sugerencia), recordar (con un campo **Para**: personas, un espacio, un grupo o el espacio del documento, ver [Recordatorios](/help/reminders)), escribir en el registro.
- Los **botones** (por ejemplo «Pagado») aparecen en cada documento al que se ajustan sus condiciones, también como enlace en los recordatorios.
- Plantillas de serie: *Detectar factura, Recordar antes del vencimiento, Pagado*; desactivadas *Documentos sin procesar* y *Destruir papel*.
- **Aplicar a los documentos existentes** (en un flujo guardado) ejecuta sus acciones en los documentos ya presentes que cumplen sus condiciones: primero una vista previa, luego un lote que se puede deshacer; no se envían mensajes por documentos antiguos, un paso de recordatorio solo pone su etiqueta de tarea.
`,"./fr/ai.md":`# IA et agent (abonnement)

Sous [Administration › IA](/admin/ai), vous choisissez un service pour chaque tâche\xA0: **suggestions, questions, réponses aux courriers, reconnaissance de texte, recherche sémantique**.

- Local (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service.
- **Agent (abonnement)\xA0:** Claude Code, Codex ou OpenCode avec votre abonnement au lieu d’une clé API. Installez-le et connectez-vous directement dans les paramètres (terminal avec un lien cliquable). L’agent n’a ni shell ni fichiers\xA0; avec les outils de Docs, il agit comme la personne qui pose la question et ne voit que ce qu’elle peut voir. Supprimer, déplacer, partager, modifier les droits et les autres outils dont la description dit « recorded as a proposal » deviennent des propositions qu’une personne confirme ; les autres changements – champs, texte et étiquettes d’un document, objets et leurs coûts – sont faits directement ; les outils réservés aux personnes sont refusés. Un abonnement est personnel.
- **Ce que l’agent peut faire ou non\xA0:** il peut répondre, lire des images de pages pour la reconnaissance de texte et – avec les outils de Docs activés – chercher, lire et modifier dans Docs en tant que la personne qui pose la question (certains changements seulement comme propositions, voir plus haut). Il ne peut pas exécuter de commandes, lire, écrire ou modifier des fichiers, consulter le web ou y chercher, ni lancer ses propres sous-agents. Claude Code le reçoit pour chaque session\xA0; pour Codex et OpenCode, Docs écrit des réglages fixes dans leur dossier personnel avant chaque démarrage (les modifications y sont écrasées), garde Codex en lecture seule et refuse toute demande d’autorisation qui ne concerne pas les outils de Docs. Dans le conteneur de l’agent, Codex a en plus un fichier de règles protégé qui n’autorise que le mode lecture seule. Codex montre encore au modèle son outil de modification de fichiers, mais chaque modification demande une autorisation, que Docs refuse. Lorsque Docs ne peut pas confirmer la restriction – une version non vérifiée, un outil encore proposé, une commande d’agent propre –, Administration › IA affiche un avertissement.
- **Son propre conteneur :** avec Compose, l’agent tourne dans le conteneur \`agent\` (ajoutez le profil \`agent\` à \`COMPOSE_PROFILES\`), sans les données, la base de données ni le \`.env\` de Docs. Docs n’y lance que les commandes prévues (exécuter, installer, se connecter, se déconnecter, état) ; avec les outils de Docs activés, l’agent ne les atteint qu’avec un jeton de courte durée. Sans Compose (pour essayer, Windows), il tourne dans le processus de Docs, à côté de ses données – la page des paramètres l’indique.
- Les services hors de votre réseau ne fonctionnent qu’après avoir confirmé que le contenu des documents y est envoyé.

## Outils d’IA sur cet ordinateur (application de bureau)

Le Docs propre à l’application de bureau n’apporte aucun modèle d’IA : au choix, les fournisseurs extérieurs, votre propre service (un Ollama ou LM Studio que vous faites tourner vous-même, comme *service propre*) et les agents de votre abonnement – les services Compose n’y sont pas proposés.

Avec l’[application de bureau](/help/desktop) en mode *Seulement cet ordinateur*, les outils d’IA locaux atteignent Docs via MCP à l’adresse \`http://127.0.0.1:<port>/mcp\` avec une clé. L’application montre l’adresse, la clé et des réglages prêts à l’emploi pour Claude Code (\`claude mcp add …\`), Claude Desktop et d’autres clients MCP sous *Cet ordinateur › Connecter des outils d’IA* ; **Renouveler le jeton** exclut l’ancienne clé. Cette clé ne vaut **que pour les outils d’IA (MCP)** et agit en tant que premier administrateur (dans l’application : vous) avec les mêmes droits. Les outils réservés aux personnes (mots de passe et connexion, appareils, importations et restaurations, réglages comme l’IA, la réception de courrier et le contrôle d’intégrité) sont refusés. Supprimer, déplacer, fusionner, partager, modifier les droits et les autres outils dont la description dit « recorded as a proposal » deviennent des propositions que vous confirmez dans Docs ; tout autre changement – champs, texte et étiquettes d’un document, nouvelles étiquettes et noms, objets et leurs coûts – est fait directement. Sur un serveur, Docs accepte aussi une telle clé quand un administrateur définit \`DOCS_AI_TOKEN\` (au moins 20 caractères). Elle n’ouvre rien d’autre de Docs (l’application garde sa propre clé pour la fenêtre et les envois). Gardez-la comme un mot de passe.

Les agents de votre abonnement (Claude Code, Codex, OpenCode) tournent dans ce mode à l’intérieur de Docs et ont besoin de **Node.js** sur l’ordinateur ; l’application ne le fournit pas. S’il manque, [Administration › IA](/admin/ai) l’indique – installez-le depuis [nodejs.org](https://nodejs.org/).

## Tout par l'API et MCP

Chaque fonction de Docs est accessible par l'API (REST, \`/api/v1\`, décrite sous \`/docs\`) et par MCP (\`/mcp\`) – avec les mêmes droits que dans l'application. Les outils d'IA agissent au nom de la personne pour qui ils travaillent ; la suppression et les changements qui touchent aux droits ou à d'autres personnes restent des propositions. Seules quelques routes ne peuvent pas être des fonctions à part entière (la connexion avec le cookie du navigateur, les téléchargements et envois de fichiers en flux, le port de dépôt) ; le README les énumère.

## Skill pour agents IA

Docs fournit un skill qui apprend aux agents IA à bien travailler avec lui : ce qu’ils peuvent faire et ce qui devient une proposition, comment chercher, comment classer les documents sans apprendre de fausses règles à Docs, les coûts des objets, les fichiers bancaires – et ne jamais additionner des montants en devises différentes. Les clients MCP l’obtiennent de Docs même – en ressources \`docs://skill/…\`, en prompt \`docs_skill\` (une commande slash dans beaucoup de clients) ou avec l’outil \`agent_skill\` ; l’agent de votre abonnement l’a déjà. Pour Claude ou Claude Code, téléchargez-le sous [Administration › IA](/admin/ai) (*Télécharger le skill*) et ajoutez le ZIP comme skill.

## L’IA sur le document

- **Demander :** sur un document, **Demander** ouvre une conversation avec l’IA à son sujet ; dans la liste des documents, cochez jusqu’à 20 documents et choisissez **Questions sur ces documents**. Les questions de suivi gardent le contexte. La réponse cite les passages utilisés comme [1], [2] (avec la page quand Docs la connaît) ; un clic ouvre le document. Seuls les documents que vous pouvez lire vont au modèle ; les longs documents sont réduits aux passages les plus proches de la question (la réponse le signale). La conversation reste dans votre onglet, Docs n’en conserve rien.
- **Champs personnalisés :** dans [Paramètres › Classement](/settings/filing) › Champs personnalisés, cochez **L’IA peut proposer** sur un champ et ajoutez si vous voulez une indication de ce qu’il faut chercher. À la lecture d’un document, l’IA propose des valeurs pour les champs vides de son espace, vérifiées selon le type (un choix doit être une de ses options, une date une date). Elles apparaissent comme propositions ✦ sous le champ : un clic en reprend une. Une valeur posée par vous, un workflow, un nom de dossier ou un marqueur de mail n’est jamais remplacée. **Proposer les champs** sur le document, ou comme action groupée pour plusieurs documents, redemande ; les valeurs posées sur d’autres documents de l’espace servent d’exemples, ainsi une correction instruit la proposition suivante.
- **Délais :** voir [Rappels](/help/reminders) ; là, **avec l’IA** interroge aussi le modèle.
- **Indications pour l’IA :** dans [Paramètres › Classement](/settings/filing) › Indications IA, de courts textes par espace et/ou type de document, p. ex. « Les factures de Stadtwerke X sont toujours de l’électricité ». Ils entrent dans chaque requête sur un tel document (propositions, champs, délais, questions). À plusieurs, seuls les administrateurs les modifient ; les agents ne peuvent que proposer une modification. Ils font partie de la sauvegarde.
- Les règles habituelles s’appliquent : un service hors de votre réseau ne reçoit des documents qu’après confirmation dans [Administration › IA](/admin/ai), et un agent agit avec les droits de la personne qui demande.
`,"./fr/apps.md":`# Applications

D'autres applications de la suite déposent leurs fichiers dans Docs – MiniERP avant tout (factures, bons de livraison, documents d'articles et de projets), mais aussi Vereinsheim ou une application de gestion locative. L'application garde une référence et un aperçu, Docs conserve le fichier (versions, contrôle de sécurité, texte, conservation). Chaque application se connecte de la même façon et reste propriétaire de ses dossiers.

## Jetons de service

- Une application accède à Docs avec son propre **jeton de service**. Il agit comme l'application, pas comme une personne : il n'atteint que les documents de cette application et aucun des vôtres, et ne peut modifier ni personnes, ni réglages, ni droits.
- Les administrateurs en créent un sous [Administration › Applications](/admin/apps) : application (par exemple \`erp\` ou \`vereinsheim\`) et un libellé. Le jeton n'est affiché **qu'une fois** ; donnez-le à l'application (par exemple dans son \`.env\`). Docs n'en garde qu'une empreinte.
- **Révoquer** le met hors service immédiatement. Un jeton peut aussi venir de l'environnement du serveur (\`DOCS_APP_TOKENS\`) ; la page indique quelles applications en ont un, jamais le jeton. Les noms \`docs\` et \`system\` sont réservés.

## Connecter une application

- Qui peut lire les documents d'une application, c'est l'application qui le décide. Docs la consulte via son **lien** : l'adresse de l'application et un jeton de droit de lecture que l'application donne pour Docs. Docs envoie à chaque application uniquement son propre jeton et ne l'interroge que sur ses propres documents.
- **L'application enregistre elle-même son lien**, avec son jeton de service : elle envoie son adresse et le jeton à Docs (\`POST /api/v1/apps/links\`), et les administrateurs en sont informés. Ainsi, aucun administrateur de Docs ne peut diriger le lien d'une application vers son propre serveur. Le jeton est stocké chiffré et n'est plus jamais affiché ; une nouvelle adresse demande à nouveau le jeton. Ce n'est que si le serveur définit \`DOCS_APP_LINKS_ADMIN=1\` que les administrateurs peuvent définir eux-mêmes des liens sous [Administration › Applications](/admin/apps).
- Le serveur peut aussi le définir dans son environnement : \`DOCS_APP_ERP_URL\` et \`DOCS_APP_ERP_CAN_READ_TOKEN\` pour l'application \`erp\`, de même avec le nom de l'application en majuscules pour toute autre (\`DOCS_APP_VEREINSHEIM_URL\` …). Un tel lien est affiché sur la page mais ne se modifie que sur le serveur.
- **Tester** sur la carte d'une application l'interroge sur un dossier fictif et indique si elle a répondu comme convenu, refusé le jeton ou n'est pas joignable.
- **Supprimer le lien** arrête aussitôt de consulter l'application : personne ne voit ses documents dans Docs tant que le lien n'est pas redéfini.
- Avec un lien vers l'ERP, Docs est le service de fichiers de l'ERP : le courrier passe par l'ERP et Docs ne relève plus ses propres boîtes aux lettres. Définir un tel lien sur la page demande d'abord confirmation et indique le nombre de boîtes ; après sa suppression, elles sont de nouveau relevées. Les liens d'autres applications ne touchent pas au courrier de Docs.
- Personnes, groupes et connexion ne sont pas partagés par Docs : un service de connexion commun (comme Authentik) donne à chacun un compte pour toutes les applications, et chaque application garde ses propres droits.

## Qui voit les documents d'une application

- L'application possède ses dossiers, Docs n'y enregistre donc aucun droit. Quand vous ouvrez un document d'une application dans Docs, **Docs consulte l'application** pour savoir si vous pouvez lire ce dossier ; sans réponse en trois secondes, la réponse est non. Si l'application ne répond pas, Docs ne la consulte plus pendant cinq secondes – les autres applications sont consultées normalement. Sinon, personne ne peut partager l'espace d'une application avec des personnes ou des groupes, pas même les administrateurs ; le point suivant est la seule exception.
- Une application peut permettre à Docs d'accorder **la lecture par des groupes** (Vereinsheim le fait, l'ERP non). Un administrateur ouvre alors les documents de cette application à un groupe sous [Administration › Personnes](/admin/people) : ses membres lisent **tous** les documents de l'application directement dans Docs, sans que l'application soit consultée, et les trouvent à gauche sous « Documents : … ». Personne n'a ce droit d'office, pas même les administrateurs ; il ne permet ni modification ni suppression. Retiré, il cesse aussitôt.
- Un document d'une application est **en lecture seule** dans Docs : il est modifié et supprimé dans l'application. Les workflows, les modifications de nombreux documents et les agents IA n'y touchent pas.
- Les documents des applications ne sont ni sur votre pile ni dans vos listes ; vous les ouvrez depuis l'application. Les agents et clients API les trouvent avec le filtre de liste \`owner_app\` (par exemple \`owner_app=erp\`) – avec vos droits, et seulement ceux que l'application vous laisse lire.
- Sans lien (adresse et jeton), personne ne voit les documents d'une application dans Docs, pas même les administrateurs, sauf par un groupe comme ci-dessus.
- Sans connexion (\`DOCS_AUTH=none\`), Docs ne consulte jamais une application : les droits d'un compte de l'application ne doivent pas aller à quiconque atteint Docs. Seule l'application lit alors ses documents ; [Administration › Applications](/admin/apps) l'indique.
- Un document que l'application a supprimé disparaît aussi pour vous dans Docs, corbeille comprise ; seule l'application peut le récupérer.
- Les étiquettes, correspondants et types qu'une application définit sont des données de base communes : tout le monde voit leurs noms, même s'ils ne figurent que sur des documents de l'application (les nombres ne comptent que ce que vous pouvez lire). Les termes confidentiels n'ont pas leur place dans les étiquettes d'une application.

## D'abord le fichier, ensuite la référence

- L'application dépose d'abord le fichier dans Docs, puis son dossier. Quand sa propre étape a réussi, elle **confirme** le fichier dans Docs.
- Un fichier que l'application ne confirme pas dans les 24 heures (\`DOCS_APP_BIND_HOURS\`, le même pour toutes les applications) va à la corbeille, pour qu'il ne reste rien d'inachevé. Une confirmation tardive le fait revenir ; un fichier que l'application a supprimé elle-même reste dans la corbeille.
- Les nouvelles versions d'un fichier s'ajoutent au même document ; les versions antérieures restent inchangées.
- Les fichiers retenus par le contrôle vont en [quarantaine](/admin/quarantine). Les administrateurs n'y voient les fichiers d'une application que comme « fichier de l'application » (par exemple « fichier de l'ERP »), sans nom ni référence, et peuvent les écarter mais jamais les libérer : l'application décide avec son jeton, avec une justification conservée dans l'historique.
- Quand le contrôle d'intégrité trouve le fichier d'un document d'une application manquant ou modifié, son rapport ne nomme que le document de l'application (par exemple « document ERP ») avec l'identifiant et le type de dossier (par exemple \`purchase_doc\`), jamais le titre. Il en va de même lors du contrôle d'une sauvegarde.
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

Tout se trouve sous [Administration › Sauvegardes](/admin/backup) (administrateurs).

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

## Chiffrement des fichiers

Docs peut conserver ses fichiers chiffrés sur le disque : originaux, aperçus, copies et quarantaine. Tout fonctionne comme avant. C'est activé dans les nouvelles installations ; dans une installation existante, un administrateur l'active ici. Les fichiers présents sont convertis en arrière-plan et restent lisibles pendant ce temps ; désactiver l'option les déchiffre.

- **La clé** est \`files.key\` dans le dossier de données, ou \`DOCS_FILES_KEY\` dans \`.env\`. **Gardez-en une copie ailleurs : sans elle, les fichiers sont perdus.** Les sauvegardes n'en ont pas besoin.
- **Non chiffrés :** les textes, les titres et l'index de recherche dans la base, les sauvegardes, le dossier d'export et les fichiers en attente dans les dossiers surveillés.
- **Protège** le dossier des fichiers sur un NAS ou un autre disque, et ses copies, tant que la clé n'est pas à côté. Contre le vol de l'ordinateur, seul un disque chiffré protège.
- **Sans Docs**, le script \`tools/docs-decrypt.py\` lit les fichiers avec la clé.

## Dossier d’export

![Le dossier d’export dans Administration › Sauvegarde](/help/export-folder.png)

Outre les sauvegardes, Docs peut tenir à jour lui-même un **dossier d’export** (Administration › Sauvegardes › Dossier d’export) : les originaux bit pour bit (de chaque document sa version la plus récente : un formulaire rempli tel que rempli), nommés selon un modèle comme \`{space}/{year}/{date}_{title}\`, un \`index.html\` pour les chercher hors ligne dans tout navigateur, \`index.csv\` et \`docs.json\`. En option, des copies dans \`archive/\` : les documents aux pages tournées tels qu’affichés, ou un **PDF consultable** de chaque document – tourné comme affiché, avec une couche de texte invisible sur les pages numérisées (les images des pages restent telles quelles). Il s’exécute toutes les quelques minutes quand quelque chose a changé et n’écrit que ce qui a changé ; les documents mis à la corbeille ou fusionnés dans un autre le quittent, les fichiers que vous y avez mis vous-même restent (sauf \`index.html\`, \`index.csv\` et \`docs.json\`, que Docs écrit). Il contient les documents de tous les espaces : ne le partagez qu’avec des personnes qui peuvent tout voir. Ce n’est pas une sauvegarde : ni corbeille, ni anciennes versions, ni restauration. Le dossier est fixé par la personne qui exploite Docs (\`DOCS_EXPORT_DIR\`, dans Compose \`./export\`).

## Restaurer

- **Dans l’app\xA0:** «\xA0Restaurer\xA0» à côté d’un jeu ramène chaque document qui manque ici – mêmes identifiants, étiquettes, texte et état de corbeille. Rien n’est écrasé ni supprimé. Ce qu’une installation tout juste démarrée possède déjà (étiquettes, types de documents et types d’objets intégrés, le premier administrateur) est rattaché par son nom au lieu d’être doublé ; les lignes qui ne peuvent pas être restaurées sont listées après la restauration.
- **Revenir entièrement à un état** (tout remplacer)\xA0: arrêtez Docs, videz le volume de données, puis \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Avec SQLite, la copie de la base de données est utilisée\xA0; avec PostgreSQL, tout est reconstruit à partir de \`docs.json\`. Pour un jeu différentiel, indiquez le jeu différentiel\xA0; son jeu complet doit se trouver à côté.
- **Ailleurs\xA0:** \`docs.json\` et \`SPEC.md\` décrivent tout ce dont un autre programme (ou une IA) a besoin pour reprendre les documents.

## Ce qu'un jeu contient encore

Outre les documents, un jeu contient ce que Docs a appris ([Paramètres › Appris](/settings/learned) : mots de suggestion par espace, destinataires de la boîte commune, catégories de coût des objets) et les listes de réception par mail ; après une restauration, les suggestions et la boîte commune fonctionnent comme avant. Les connexions, les jetons d'agent et d'appareil, les liens de dépôt, les flux de calendrier et les adresses mail secrètes ne sont jamais restaurés comme valides : chacun se reconnecte et crée de nouveaux liens. Le jeu est complet aussi sans copie de la base (PostgreSQL) : chaque table est dans \`data/\`, les personnes se connectent avec leur mot de passe. Les mots de passe enregistrés des boîtes mail, des sources et de l'IA restent chiffrés avec la clé de l'installation, qui n'est pas dans le jeu – conservez-la à part ; sans elle, il faut les saisir à nouveau. Les documents ouverts avec un mot de passe reviennent avec leur copie déverrouillée (aucun mot de passe nécessaire) ; les mots de passe PDF mémorisés ne sont dans le jeu que chiffrés et ne fonctionnent après une restauration sur une autre machine qu’avec la même clé d’installation. Les pages web et les fichiers Office reviennent avec le PDF que la conversion en a fait ; aucune conversion n’est nécessaire après une restauration.

## Contrats et comptes retirés

Les contrats et les comptes ont quitté Docs (ils relèvent de l'ERP). Au premier démarrage après cette mise à jour, Docs a écrit tous les contrats, valeurs, comptes, écritures, rapprochements de paiement et fichiers de virement dans \`removed-contracts-accounts-<date>.json\` dans son dossier de données et les a retirés de la base ; les fichiers de relevé sont restés des documents. Chaque jeu de sauvegarde créé depuis contient ce fichier sous \`removed/\`, afin que MiniERP ou un autre programme puisse reprendre les données. Une restauration remet le fichier dans le dossier de données, afin que les jeux suivants le contiennent encore ; un jeu antérieur à la mise à jour n’importe pas ses contrats et comptes, mais écrit leurs lignes dans un tel fichier et le signale.

## Mises à jour

Avant qu’une mise à jour ne modifie la base de données, Docs crée lui-même une sauvegarde (\`…_before-update-<de>-to-<à>\`) ; une installation neuve et vide n’en a pas besoin. Si cette sauvegarde échoue – disque plein, dossier où Docs ne peut pas écrire –, Docs ne démarre pas et en donne la raison dans son journal ; un administrateur libère de la place ou répare le dossier (ou, seulement avec sa propre sauvegarde, démarre une fois avec \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\`). Cette page montre la dernière mise à jour et sa sauvegarde. Les anciens noms de réglages dans \`.env\` restent valables avec un avertissement dans le journal. Après une mise à jour, chacun voit une fois les **Nouveautés**.
`,"./fr/desktop.md":`# Application de bureau

L’application de bureau pour **Windows, Linux et macOS** affiche Docs dans sa propre fenêtre et ajoute ce qu’un navigateur ne sait pas faire : des **dossiers surveillés**, **Envoyer vers › Docs**, le **scanner** et une icône dans la **zone de notification**. Elle fonctionne selon l’un de deux modes, choisi au premier démarrage :

- **Se connecter à un serveur Docs :** Docs tourne sur un serveur, un NAS ou dans votre entreprise ; l’application est un client. Choisissez-le si Docs est déjà installé quelque part ou si plusieurs personnes l’utilisent.
- **Seulement cet ordinateur :** l’application démarre son propre Docs en arrière-plan – pas de serveur, pas de Docker, pas de connexion. Les documents restent dans votre dossier utilisateur. Choisissez-le pour essayer Docs ou si vous êtes seul à l’utiliser sur ce PC. Voir [Passer à un serveur](/help/desktop#passer-a-un-serveur).

![Les deux modes de l’application de bureau : connectée à un serveur Docs, ou seulement cet ordinateur](/help/desktop-modes.png)

## Profils

Chaque compte de l’ordinateur a ses propres réglages. Si plusieurs personnes partagent un compte, ajoutez un **profil** par personne : chacun a sa propre adresse Docs, sa propre connexion et ses propres dossiers surveillés. Les profils se changent dans la fenêtre et dans la zone de notification ; un fichier du dossier d’un profil ne va jamais que dans le Docs de cette personne.

Les profils séparent connexions et dossiers, mais ne sont **pas une frontière de sécurité** : quiconque utilise ce compte de l’ordinateur peut ouvrir chaque profil ; là où c’est important, donnez à chaque personne son propre compte. Sous macOS 14 et plus récent, chaque profil a son propre stockage du navigateur ; sur un macOS plus ancien, tous en partagent un, donc changer de profil déconnecte l’autre dans sa fenêtre. **Supprimer un profil** efface ses fichiers qui attendent encore dans l’application (Envoyer vers, numérisations pas encore envoyées) et sa connexion dans la fenêtre, et met fin à sa clé dans Docs – plus tard, dès que Docs est joignable, si ce n’est pas possible tout de suite.

## Connexion

Pour un profil serveur, l’application ouvre Docs ; connectez-vous comme d’habitude. Docs demande alors **Connecter l’application de bureau ?** et affiche un code – l’application affiche le même. Après **Connecter**, l’application reçoit sa propre clé : elle peut **seulement déposer des fichiers dans votre espace personnel** et demander lesquels de ses fichiers Docs a déjà, rien d’autre (pas de recherche ; la lecture seulement si vous autorisez *Archive comme lecteur*, voir plus bas). Sous [Réglages](/settings) › *Application de bureau* vous voyez vos applications connectées et en retirez une avec **Déconnecter** ; *Se déconnecter partout* et la réinitialisation du mot de passe y mettent fin aussi. La clé est conservée dans le trousseau du système.

Avec un service de connexion en amont (Authelia), seuls les chemins d’envoi de l’application le traversent ; Docs vérifie lui-même la clé. Avec Authentik, ajoutez \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\` et \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` aux chemins sans authentification.

Une clé inutilisée pendant un an prend fin d’elle-même ; chaque envoi la prolonge. Les administrateurs y voient les applications de bureau de chaque personne et peuvent déconnecter n’importe laquelle. Reconnecter un profil met fin à son ancienne clé. Une adresse en \`http://\` hors de cet ordinateur et de votre réseau domestique n’est acceptée qu’après un avertissement clair : documents et clé passeraient en clair sur le réseau – utilisez \`https://\`.

## Dossiers surveillés

Un profil surveille autant de dossiers que vous voulez ; il propose \`Documents/Docs/<nom>\`, **Ajouter un dossier…** en ajoute d’autres. Les nouveaux fichiers qu’ils contiennent vont dans Docs. Chaque dossier a ses propres **réglages** : des étiquettes pour chaque fichier, un correspondant, un type de document, des champs personnalisés (\`Nom=Valeur\`) et les **niveaux de sous-dossiers** – vide, chaque nom de sous-dossier devient une étiquette ; sinon comme pour le script de dossier, par ex. \`korrespondent,feld:Jahr\` fait de \`Stadtwerke/2026/facture.pdf\` un document du correspondant *Stadtwerke* avec le champ *Jahr* = 2026.

- **Laisser les fichiers en place** (par défaut pour un nouveau dossier) : l’application mémorise la somme de contrôle (SHA-256) de chaque fichier. Un fichier renommé ou copié n’est pas renvoyé ; un fichier modifié sur place devient une **nouvelle version** de son document (ses étiquettes et valeurs restent).
- **Déplacer dans un sous-dossier :** un fichier envoyé va dans **Gesendet** (ou *Envoyé*, dans la langue de ce moment), avec ses sous-dossiers ; les fichiers refusés vont dans **Docs-abgelehnt**. Un dossier d’une version plus ancienne de l’application continue ainsi.
- **Supprimer :** un fichier envoyé est supprimé ; les fichiers refusés vont dans **Docs-abgelehnt**.

**Exclure** accepte des motifs, un par ligne : \`*\` et \`?\` dans un nom, \`**\` à travers les dossiers ; sans \`/\`, un motif s’applique aux noms de fichiers et de dossiers (\`Thumbs.db\`, \`Brouillons\`), avec \`/\` au chemin dans le dossier (\`Archives/*.pdf\`). Un nouveau dossier commence avec \`*.tmp\`, \`~$*\`, \`Thumbs.db\`, \`desktop.ini\`, \`.DS_Store\`, \`*.bak\` et \`*.lnk\` ; les téléchargements partiels et les noms commençant par un point sont toujours ignorés.

Un fichier encore en cours d’écriture n’est pris que lorsqu’il ne change plus. **Hors connexion**, les fichiers attendent simplement et partent plus tard. La zone de notification met en pause tous les dossiers surveillés, les réglages d’un dossier le désactivent seul. Chaque dossier indique sa dernière vérification, le dernier fichier envoyé et ce qui a échoué ; **Vérifier maintenant** regarde tout de suite, même pendant la pause après une absence de réponse de Docs.

Avant l’envoi, l’application demande à Docs lesquels des nouveaux fichiers il a déjà – seulement parmi les documents que vous pouvez voir, seulement par somme de contrôle – et les saute. Seul Docs lui-même place un fichier dans **Docs-abgelehnt** (un type qu’il n’accepte pas, trop volumineux) ; une erreur d’un proxy en amont ou une mauvaise adresse laisse le fichier en attente. Un fichier illisible (ouvert par un autre programme) est ignoré et signalé, les autres continuent. Un fichier modifié pendant son envoi reste et repart dès qu’il est stable ; un fichier que Docs a déjà n’est jamais envoyé deux fois.

## Envoyer vers et Ouvrir avec

- **Windows :** clic droit sur des fichiers › **Envoyer vers › Docs**, ou *Ouvrir avec › Docs*.
- **Linux :** *Ouvrir avec › Docs* dans le gestionnaire de fichiers.
- **Ligne de commande :** \`docs-desktop --send fichier1.pdf fichier2.jpg\`.

Les fichiers vont au profil marqué *utilisé pour « Envoyer vers » et le scanner* ; les originaux restent à leur place.

## Scanner

- **Windows :** WIA – les scanners de presque tous les fabricants. Choisissez le scanner, numérisez une ou plusieurs pages (aussi depuis le chargeur) ; elles deviennent **un seul PDF**. TWAIN n’est pas proposé : WIA couvre les mêmes appareils.
- **Linux, macOS :** avec le programme \`scanimage\` (paquet *sane-utils*, sur macOS *sane-backends* via Homebrew), une page par clic. Sans lui, la numérisation est désactivée.

Les PDF existants ne sont jamais modifiés ; une numérisation devient un nouveau PDF sans recompresser les images.

## Archive comme lecteur

Sous *Profils*, **Afficher l’archive comme lecteur** affiche ce que vous pouvez lire dans Docs sous forme de dossiers dans l’Explorateur (Windows) ou le gestionnaire de fichiers (Linux) : **Étiquettes**, **Correspondants**, **Types**, **Années**. Un dossier d’étiquette contient ses documents et, en sous-dossiers, les étiquettes en dessous et celles que ses documents portent aussi – *Étiquettes › A › B* contient les documents avec A et B, et ainsi de suite jusqu’au document seul. Un fichier s’appelle \`<date> <titre>.<extension>\` ; les pages web et fichiers Office viennent en PDF, tout le reste en original.

- **D’abord autoriser :** l’application ne lit qu’une fois que vous l’autorisez dans Docs sous [Réglages](/settings) › *Application de bureau* › **Archive comme lecteur** (l’application ouvre cette page avec **Autoriser dans Docs**). Vous pouvez le retirer là à tout moment ; l’envoi continue. Le lecteur montre exactement ce que vous pouvez lire dans Docs.
- **Windows :** le lecteur apparaît comme **Docs (<profil>)** dans le volet de navigation de l’Explorateur, comme OneDrive. Un fichier n’est chargé qu’à l’ouverture (*en ligne uniquement*) ; *Toujours conserver sur cet appareil* et *Libérer de l’espace* fonctionnent comme d’habitude.
- **Linux :** le lecteur est monté avec FUSE sur \`~/Docs (<profil>)\` (modifiable) ; un utilisateur normal a besoin de \`fusermount3\` (paquet *fuse3*).
- **Lecture seule :** supprimer, renommer et déplacer sont refusés – faites-le dans Docs ; l’application dit pourquoi. Les fichiers déposés dans le dossier **Eingang** tout en haut sont envoyés comme ceux du dossier surveillé, puis le quittent ; sous Windows, un fichier déposé ailleurs est déplacé dans *Eingang*.
- Les changements dans Docs apparaissent après quelques secondes (*Chercher des changements toutes les … secondes*, 30 par défaut, et dès qu’une fenêtre de l’application reçoit le focus). macOS n’est pas encore pris en charge : il faut un File Provider et un compte développeur Apple.

## Seulement cet ordinateur

Docs tourne sur \`http://127.0.0.1:<port>\` et ne répond qu’à cet ordinateur. Les autres comptes et programmes de l’ordinateur n’obtiennent rien sans la clé que l’application garde dans votre trousseau.

- **Port local :** 8765 par défaut (ou le suivant libre). À modifier dans l’application sous *Cet ordinateur* ; si le port est occupé au démarrage, l’application le dit et en propose un libre.
- **Reconnaissance de texte :** l’allemand et l’anglais sont fournis avec l’application sous Windows ; d’autres langues sous [Administration](/admin/ocr-languages) › *Langues de la reconnaissance de texte*. Sous Linux et macOS, installez Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\` ; macOS : \`brew install tesseract tesseract-lang\`).
- **IA :** l’application n’apporte aucun modèle d’IA. Suggestions, questions, reconnaissance de texte par IA des numérisations difficiles et recherche sémantique utilisent un fournisseur choisi sous [Administration › IA](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter ou votre propre service (par exemple un Ollama ou LM Studio que vous faites tourner vous-même) – ou les agents de votre abonnement. Le contenu des documents ne part vers un service extérieur qu’après votre confirmation. Sans IA, tout fonctionne avec des règles et l’apprentissage.
- **Outils d’IA** sur cet ordinateur (Claude Code, Claude Desktop, autres clients MCP) : voir [IA](/help/ai).
- Journaux : *Cet ordinateur › Ouvrir les journaux*. Si Docs s’arrête de façon inattendue, l’application le redémarre.
- **Fichiers HTML** (par exemple des e-mails ou factures enregistrés) : l’application les transforme en PDF avec l’affichage web du système – WebView2 sous Windows, WebKit sous macOS et Linux –, comme Gotenberg sur un serveur. De façon invisible, sans JavaScript et sans rien charger depuis Internet : les images et polices externes manquent alors dans le PDF. *Cet ordinateur* affiche **Affichage HTML : activé**. Les fichiers Office restent ici au texte.

- **Sécurité :** l’application ne parle qu’à son propre Docs – elle vérifie une preuve avant de remettre sa clé ou un fichier – et garde le dossier des données lisible uniquement par votre compte. Un Docs resté actif après un plantage de l’application est arrêté au démarrage suivant ; deux ne travaillent jamais sur les mêmes données.

## Passer à un serveur

Il n’y a aucune synchronisation entre les deux modes. Pour déménager :

1. Dans le Docs de l’application : [Administration › Sauvegarde](/admin/backup) – créez un jeu de sauvegarde.
2. Installez Docs sur le serveur et restaurez-y le jeu de sauvegarde ([Sauvegarde](/help/backup)).
3. Dans l’application : ajoutez un profil **Se connecter à un serveur Docs**, puis supprimez le profil *Cet ordinateur* (ses données restent dans votre dossier utilisateur jusqu’à ce que vous les supprimiez).

## Installation

Les programmes d’installation pour Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\` ; ils utilisent WebKitGTK et GTK du système, pas d’AppImage ; Ubuntu 26.04 ou une distribution avec au moins glibc 2.43 et WebKitGTK 2.52 – Debian 12/13 et Ubuntu 22.04/24.04 sont trop anciens) et macOS (\`.dmg\`, Apple silicon uniquement, pas les Mac Intel) se trouvent sur la page des versions. Ils ne sont pas encore signés : Windows SmartScreen demande une fois (*Informations complémentaires › Exécuter quand même*) ; sur macOS, ouvrez l’application la première fois par clic droit › **Ouvrir** (ou *Réglages Système › Confidentialité et sécurité › Ouvrir quand même*).

## Mises à jour

L’application cherche une nouvelle version au démarrage et une fois par jour (*À propos › Rechercher des mises à jour*, activé par défaut ; **Rechercher maintenant** cherche tout de suite). Seule la demande du dernier numéro de version part vers GitHub – aucun document, aucun réglage, aucun identifiant. S’il y en a une, la zone de notification et la fenêtre affichent **Mise à jour vers <version> disponible**.

Sous Windows et macOS, **Installer et redémarrer** l’installe en un clic : l’application télécharge la mise à jour, vérifie sa signature, arrête proprement *Seulement cet ordinateur*, installe et redémarre. Rien n’est jamais installé sans ton clic. Avant toute modification de la base de données, Docs crée lui-même un jeu de sauvegarde au démarrage suivant. Sous Linux et dans une version sans signature, l’application affiche seulement **Nouvelle version <version>** avec un lien vers la page de la version ; y récupérer le nouveau paquet ou programme d’installation.

Si ton serveur Docs attend une application plus récente, le profil affiche **Le serveur attend au moins la version <version>** avec la même action.

## Pour les administrateurs : prédéfinir un serveur

Pour un déploiement, l’adresse de Docs peut être prédéfinie, avec \`docs-desktop --server https://docs.example.com\` ou un fichier \`docs-desktop.json\` :

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows :** placer le fichier à côté du \`.exe\` d’installation ; l’installateur le copie dans le dossier d’installation, à côté de \`docs-desktop.exe\`.
- **macOS :** à côté de \`Docs.app\` ou en \`/Library/Application Support/Docs/docs-desktop.json\`.
- **Linux :** \`/etc/docs-desktop.json\` (ou à côté du programme).

Au premier démarrage sans profil, l’application crée alors le profil serveur et affiche directement le code de connexion ; elle ne modifie jamais les profils existants. \`label\` nomme le profil (vide : nom de l’ordinateur et du compte), \`local_allowed: false\` masque *Seulement cet ordinateur*. Une adresse \`http://\` sur Internet demande d’abord confirmation, comme à la saisie.
`,"./fr/documents.md":`# Rechercher, filtrer, demander

[Documents](/documents) affiche d’abord vos **vues** sous forme de tuiles\xA0: d’origine *À faire, Impayés, Classés récemment, Impôts cette année, Contrats et assurances, Relevés de compte, Originaux papier, Corbeille* – plus les vôtres.

- **Recherche** en haut\xA0: mots, sens ou les deux. Si la saisie ressemble à une question, l’IA répond au-dessus des résultats, avec les sources [1], [2]. Le symbole **✦ IA** à droite du champ de recherche indique que l’IA peut répondre aux questions ; un clic dessus pose le texte comme question, même s’il n’en a pas l’air.
- **Mots :** chaque mot doit figurer, le dernier aussi comme début de mot (*fact* trouve *facture*), les « mots entre guillemets » exactement dans cet ordre ; majuscules et accents n’importent pas. Les meilleurs résultats viennent en premier et sont surlignés dans les titres et les extraits. Un document ouvert depuis les résultats les montre surlignés dans son texte : **Résultat suivant** passe au suivant, ✕ retire le surlignage.
- **Filtres** à gauche (téléphone\xA0: le bouton «\xA0Filtres\xA0»)\xA0: statut, groupes d’étiquettes, correspondants, types, boîtes. Plusieurs filtres se combinent.
- **Plus de filtres** (à la fin des filtres) : date du document et date d’ajout du/au, une fourchette de montants dans une devise, des étiquettes qu’un document ne porte pas, *une* au lieu de *toutes* les étiquettes choisies, des conditions sur les champs personnalisés (est, n’est pas, avant/sous, après/au-dessus, contient, vide, rempli) et l’ordre – aussi selon un champ personnalisé. Plusieurs correspondants ou types peuvent être choisis. Les vues enregistrées, l’export et *Sélectionner les N résultats* prennent les mêmes filtres.
- **Enregistrer comme vue** (affiché dès qu’une recherche ou un filtre est choisi) transforme la recherche et les filtres en une nouvelle tuile ; la tuile **+ Nouvelle vue** à la fin de l’aperçu ouvre la liste avec les filtres ouverts (sur le téléphone, le panneau de filtres). Une vue garde tous les filtres de la liste : étiquettes (toutes, l’une d’elles, aucune), correspondants, types, espaces, plages de dates et de montants, champs personnalisés, doublons possibles, numérisations incomplètes, année (fiscale) et ordre.
- **Modifier les filtres** sur une vue personnelle place ses filtres dans le choix de filtres habituel ; un bandeau indique quelle vue vous modifiez. **Mettre à jour la vue** enregistre les filtres dans la vue, **Enregistrer comme nouvelle vue** en fait une copie, **Annuler** laisse tout tel quel. Les vues fournies avec Docs (comme *Impôts 2026 – collecte*) restent inchangées : **Copier comme modèle** crée une copie personnelle à adapter. Dans « Modifier les vues », les tuiles peuvent être réordonnées et masquées, les vôtres **renommées** et supprimées avec ×.
- **Exporter en ZIP** télécharge les originaux de tous les résultats de la recherche, des filtres ou de la vue en cours dans un ZIP avec une liste (CSV). Au-delà de 5 000 documents (\`DOCS_EXPORT_MAX\`), le fichier contient les premiers et Docs le signale.
- Les longues listes se chargent par morceaux : **Charger plus** à la fin.
- **Parcourir les résultats :** un document ouvert depuis la liste affiche **‹ 3 sur 17 ›** au-dessus : les flèches, les touches ← → (pas pendant la saisie) et, sur le téléphone, un glissement vers la gauche ou la droite (pas depuis le bord de l'écran) ouvrent le résultat suivant ou précédent, avec les marques de recherche. Un formulaire modifié demande d'abord. **← Résultats** ou le bouton retour ramène à la liste, au document vu en dernier.
- **La page du document** montre le statut par un symbole à droite du titre : une pile (pas encore classé), un dossier (classé), une corbeille (dans la corbeille). **Sur le téléphone**, le document remplit l'écran jusqu'au bord ; ses actions (classer, télécharger, répondre, pages, formulaire, corbeille …) sont derrière le bouton flottant **⋯** en bas à droite.

## Répondre à un courrier

Sur un courrier, **Répondre** rédige un brouillon de réponse.

1. Docs lit le courrier : qui l'a envoyé (son adresse), les références (numéro client, numéro de facture, numéro de contrat, leur référence, date du courrier), ce que le courrier demande, un délai et la langue. Tout peut être corrigé.
2. Docs demande ce qu'il ne peut pas savoir : accord ou contestation (et pourquoi), quelle date vous proposez, autre chose, s'il faut demander un accusé de réception.
3. **Rédiger le brouillon** écrit la réponse dans la langue du courrier (anglais, allemand, français, espagnol, italien, chinois, japonais) : votre adresse, lieu et date, objet avec les références, formule d'appel, texte, formule de politesse, votre nom. Chaque partie reste modifiable.
4. **PDF** télécharge la lettre en nouveau PDF (les lettres en chinois ou en japonais avec la police libre Noto Sans : un administrateur la charge une fois depuis la lettre – 8 Mo pour le chinois, 4,5 Mo pour le japonais, seul le fichier de police est récupéré ; dans le Docs propre de l’application de bureau, elle se charge toute seule ; seuls les caractères utilisés sont intégrés ; sans elle, un fichier texte) ; **Copier pour un e-mail** et **Ouvrir dans la messagerie** donnent l'objet et le texte d'un e-mail.
5. **Classer la réponse** l'enregistre comme nouveau document dans l'espace du courrier, liée à celui-ci (« Réponse à » / « Réponses » sur les deux), avec l'étiquette d'état *réponse* et, si vous le souhaitez, un rappel du délai avec un champ **À**.

Votre adresse pour les courriers se règle par espace dans [Paramètres › Général](/settings) : votre espace personnel, ou une entité où vous pouvez écrire. Elle n'est jamais envoyée à une IA.

- **IA :** Docs utilise l'IA de la tâche *Réponses aux courriers* (Administration › IA ; sans réglage propre, celle des suggestions). Sans IA, le brouillon vient de modèles avec les valeurs trouvées.
- Une IA **hors de votre réseau** n'est utilisée que si un administrateur l'a confirmée dans Administration › IA, et Docs redemande alors pour chaque courrier avant d'y envoyer son texte.
- Seules les personnes qui peuvent lire le courrier **et** écrire dans son espace peuvent répondre. Les agents peuvent préparer et rédiger des réponses ; le classement est une proposition qu'une personne confirme.

## Espaces

Chaque document se trouve dans un espace. La page du document l'affiche ; si vous pouvez écrire dans plusieurs espaces, choisissez-en un autre pour y déplacer le document. **Ranger les nouveaux documents dans** (Documents et Numériser) définit où vont les envois, les numérisations et les partages ; chaque bouton d’envoi, la zone de dépôt et le message après l’envoi l’indiquent ; le choix ne vaut que pour cette session et revient à votre propre espace à la déconnexion. **Filtres › Espaces** montre les documents d'un espace. Avec un accès en lecture seule, la page affiche le document sans formulaire et sans les boutons qui le modifient.

## Plusieurs documents à la fois

Cochez des documents dans la liste (la case dans le coin d’une vignette ; **Maj** coche tout jusqu’à la dernière case cochée, aussi avec Maj+Espace ; Échap annule). Quand tout l’affichage est coché, **Sélectionner les N résultats** prend chaque résultat de la recherche ou du filtre, même ceux pas encore chargés.

- La barre en bas les modifie ensemble : **Étiquettes** (ajouter ou retirer), **Type**, **Correspondant**, **Bien** (seuls les documents de l’espace du bien reçoivent son étiquette), **Déplacer**, **Prolonger la conservation** (seulement plus tard), **Relire**, **Supprimer** (dans la corbeille).
- **Champ** dans la barre remplit un champ personnalisé sur tous les documents cochés (ou le vide) ; par nom, c’est le champ de ce nom dans l’espace de chaque document, les documents d’un espace sans ce champ sont ignorés.
- D’abord Docs montre ce qui change : combien de documents changent, lesquels sont déjà ainsi, lesquels sont ignorés et pourquoi (pas le droit, raccourcirait la conservation, …). Puis **Modifier N documents** modifie exactement ceux-là.
- Chaque modification figure dans l’historique de son document, marquée *lot*. **Annuler** dans le message, ou **Annuler le lot** dans l’historique d’un document, rétablit chaque document du lot qui n’a pas été modifié depuis ; la nouvelle lecture du texte reste. Les grands lots tournent en arrière-plan avec leur avancement.
- Un lot compte comme une seule décision pour l’apprentissage : étiqueter 40 lettres d’un coup apprend comme une lettre, pas comme 40.
- Un agent IA utilise la même commande ; supprimer ou déplacer devient une seule proposition pour tout le groupe sous [Tâches](/tasks).

## Courriels, fichiers Office, PDF avec mot de passe

- Les **courriels** (\`.eml\`, Outlook \`.msg\`) s’affichent comme un courriel : de, à, copie, date, objet, le texte et les noms des pièces jointes. Le texte est affiché en texte brut – pas d’images, rien n’est chargé de l’extérieur, aucun script. Les valeurs de l’en-tête figurent aussi sous *Champs personnels*, et tout est consultable par la recherche. Les pièces jointes sont seulement listées ; une boîte mail ([Courrier](/help/mail)) les enregistre comme documents à part.
- Les **fichiers Office** (Word, Excel, PowerPoint, LibreOffice : docx, xlsx, pptx, odt, ods, odp) obtiennent leur texte sans service supplémentaire : les tableurs une ligne par rangée, les présentations diapositive par diapositive avec les notes.
- **Pages web et fichiers Office en PDF** (si l'administrateur a configuré la conversion PDF) : un fichier HTML – un ticket récupéré, une pièce jointe, un envoi – devient un PDF que Docs affiche, lit et indexe ; la page elle-même reste inchangée comme original. Les fichiers Office (aussi doc, xls, ppt, rtf) reçoivent un tel PDF pour leurs pages ; leur texte reste lu dans le fichier. Le document indique *Créé à partir de HTML* (ou *Word*, *Excel* …) avec **Télécharger l’original** et **Télécharger le PDF** ; sous *Fichiers*, le PDF figure comme *PDF créé par la machine*, conservé durablement et dans chaque sauvegarde. Sans la conversion, une page web attend en quarantaine. Le texte d’un e-mail lui-même reste toujours du texte brut.
- Les **PDF avec mot de passe** (fiches de paie, relevés bancaires, certaines factures) sont rangés tels qu’ils sont arrivés. Sur le document, saisissez le mot de passe et choisissez **Ouvrir** : Docs crée une copie générée par machine pour le texte et les pages ; elle apparaît sous *Fichiers* comme *copie déverrouillée*, est conservée durablement et figure dans chaque sauvegarde, si bien qu’après une restauration aucun mot de passe n’est nécessaire. L’original reste inchangé. Seule une personne peut le faire, pas un agent IA ; après plusieurs mots de passe erronés, Docs attend un moment.
- **Mémoriser le mot de passe** (seulement si vous cochez) : *Pour ce document uniquement* ouvre ses nouvelles versions tout seul ; *Mot de passe connu de cet espace* est essayé sur chaque nouveau PDF verrouillé de l’espace – pratique pour une banque ou un opérateur qui utilise toujours le même mot de passe. Docs l’enregistre chiffré, ne l’affiche plus jamais et n’essaie que des mots de passe enregistrés (rien n’est deviné) ; les agents IA n’en voient jamais, mais leurs envois sont aussi ouverts. Le document affiche *Mot de passe mémorisé* avec **Oublier le mot de passe** ; tous ceux d’un espace sont sous [Paramètres](/settings) › *Espaces* › *Mots de passe PDF mémorisés* (administrateurs et personnes pouvant y écrire) avec nom, dernière utilisation et documents ouverts. Un mot de passe de l’espace nouvellement mémorisé est aussi essayé une fois sur les PDF de l’espace déjà enregistrés et encore verrouillés ; le message et la liste indiquent combien il en a ouvert.

## Pages : arranger, pivoter, diviser, fusionner

![La fenêtre Pages : une page déplacée, une laissée de côté, la page blanche signalée](/help/pages-arrange.png)

- **Pages** sur un document affiche toutes les pages : ↺ ↻ font pivoter une page à l'affichage (images, aperçu, grande vue ; une page lue par reconnaissance de texte est relue), ✂ entre deux pages marque une division, **Diviser en N** crée de nouveaux documents à partir de copies des pages. **Aux feuilles de séparation** divise une numérisation par lots aux feuilles de séparation de Docs.
- **Arranger :** faites glisser une page à un autre endroit (avec la souris sur son image ; sur le téléphone par la poignée ⠿), ou déplacez-la avec ← → ; ✕ retire une page (↩ la reprend), **Retirer N pages vides** enlève les pages que la lecture a trouvées vides. **Enregistrer comme nouveau document** crée un document des pages dans cet ordre ; en dessous, vous choisissez ce qui reste : **Un seul document** (par défaut : le nouveau, avec le fichier original conservé à l’intérieur) ou **Deux documents** (l’ancien reste tel quel). **Séparer à nouveau** sur le nouveau document ramène l’ancien, à tout moment. Fermer la boîte de dialogue avec des modifications demande d’abord confirmation.
- **Sur le téléphone**, les vignettes sont compactes : ⋯ sur une page ouvre **Une place plus tôt / plus tard**, **À la place (1–N)**, tourner et diviser ; les boutons rarement utilisés sont sous **⋯ Plus**. **Arranger un document classé** le laisse classé avec sa date et transmet ses coûts, tâches, rappels, liens de mail et son historique au nouveau document (**Séparer à nouveau** les rend).
- **Fusionner :** cochez deux documents ou plus dans la liste et choisissez **Fusionner** dans la barre ; ordonnez-les avec ↑ ↓, ou **Arranger page par page** pour mélanger librement leurs pages (chaque page marquée A, B … selon son document) – un nouveau document est créé à partir de copies de leurs pages (tous du même espace). Le nouveau document reprend toutes les étiquettes et ce que les originaux ont en commun (type, correspondant, dates, montant avec sa devise, champs personnalisés, l’ASN si un seul en a un, l’emplacement du papier), la date de destruction la plus tardive et toutes leurs notes ; là où ils diffèrent, vous choisissez. Ce que deviennent les documents fusionnés : par défaut, le nouveau document **reprend leurs originaux**, bit pour bit – il reste un seul document, sa liste de fichiers montre chacun comme *Original de …* ; ou bien gardez-les comme documents séparés, ou mettez-les à la corbeille. **Annuler** dans le message rétablit l’état d’avant ; **Séparer à nouveau** sur le document fusionné fait de même à tout moment.
- **Version de travail :** Docs crée en arrière-plan un PDF par document avec tout ce qu’il sait de ses pages : pivotées comme affichées, une couche de texte invisible sur les pages numérisées (reconnaissance de texte : quelques secondes par page, une seule fois), pièces jointes et formulaire conservés, contenu actif comme JavaScript retiré. **Télécharger** donne la version de travail, **Original** le fichier tel qu’il est arrivé – bit pour bit, il reste en arrière-plan. Là où rien n’est à ajouter (un PDF avec du texte, rien de pivoté) l’original est la version de travail ; les factures électroniques et les PDF signés numériquement restent toujours tels qu’ils sont arrivés. Sous *Fichiers*, le document indique ce que contient la version de travail. **Paramètres › Afficher les documents sur ordinateur** : *en images de pages* (par défaut) ou *dans la visionneuse PDF du navigateur* – la page du document montre alors la version de travail avec le zoom, le défilement, la recherche et la sélection de texte du navigateur ; sur le téléphone, toujours des images de pages. Un PDF protégé par mot de passe est téléchargé et envoyé comme original ; ses pages déverrouillées ne partent que si vous choisissez la copie déverrouillée. Seule une version de travail sans contenu actif s’affiche dans la visionneuse PDF du navigateur ; les factures électroniques et les PDF signés conservés tels quels montrent des images de page. Une XRechnung sans PDF reçoit comme version de travail un PDF lisible que Docs met en page à partir des données de la facture (voir *Payer*).
- Les originaux ne sont jamais modifiés : ils restent tels quels, quittent la pile et sont liés aux nouveaux documents (*Divisé en*, *Pages de*, *Fusionné à partir de*). Les pages copiées ne sont pas réencodées ; les pages de PDF et d'images JPEG et PNG peuvent être copiées.
- **Les e-mails et les fichiers Office** ne peuvent être ni divisés ni fusionnés (ils n'ont pas de pages à copier), pas plus que les **PDF protégés par mot de passe** tant qu'ils ne sont pas ouverts – ensuite seulement si la protection du PDF permet d'en extraire des pages ; la rotation fonctionne toujours une fois ouvert. Les documents d'**une autre application** (ERP) sont ici en lecture seule : c'est l'application qui modifie leurs pages.
- **Filtres › Statut › Doublons possibles** liste les documents qui ressemblent à un autre de leur espace (même expéditeur, date et montant, ou texte presque identique). Rien n'est jamais supprimé de soi-même ; **Pas un doublon** sur le document retire l'indication.
- **Filtres › Statut › Numérisations incomplètes** liste les documents dont toutes les pages figurent aussi dans un autre document de leur espace qui en a plus (une liasse numérisée à nouveau avec la feuille manquante). L'indication sur le document reprend ce qui était saisi et met l'incomplète à la corbeille ; jamais de soi-même. Quand un agent IA le propose, **Accepter…** sous [Tâches](/tasks) montre la même vérification et demande où les deux ont des valeurs différentes.

![Fusionner page par page : les pages de deux documents, A et B, et ce qu’ils deviennent](/help/merge-pages.png)

## Formulaires

![Remplir le formulaire : la page à côté des champs, le champ IBAN marqué](/help/form-fill.png)

Un PDF avec des champs de formulaire affiche **Remplir le formulaire** sur la page du document : une saisie par champ (texte, case, choix, boutons radio ; les champs en lecture seule et les champs de signature sont affichés mais pas remplis). **Enregistrer** écrit les valeurs dans une copie du PDF qui devient la version suivante du document ; le formulaire vide reste inchangé comme version précédente, et la recherche trouve ce que vous avez saisi. Les formulaires qui arrivent remplis sont lus avec leurs valeurs. Les documents plus anciens affichent le bouton après **Relire**. La page s'affiche à côté des champs, chaque champ y est marqué : un clic sur une marque mène à son champ, et le champ où vous êtes s'éclaire sur la page (formulaire de plusieurs pages : ‹ › au-dessus de l'image).

## Versions du fichier et envoi par e-mail

- **Versions :** sous *Versions du fichier*, la page du document liste chaque version de son fichier – date, taille, le début de sa somme de contrôle et qui l’a enregistrée ; l’actuelle est marquée, chacune s’ouvre ou se télécharge. **Nouvelle version** enregistre un fichier corrigé ou plus récent ; les anciennes versions restent inchangées, le texte, les pages et les suggestions suivent la nouvelle. Les documents d’une autre application (l’ERP) reçoivent leurs versions de cette application.
- **Envoyer par e-mail :** sur un document, ou pour des documents cochés dans la liste (jusqu’à 50), **Envoyer par e-mail** envoie les documents à l’adresse que vous saisissez – au choix aussi la copie déverrouillée d’un PDF protégé et le texte lu – via le serveur de messagerie de cette installation. Docs n’envoie jamais rien de lui-même ; un agent IA peut seulement le proposer ([Tâches](/tasks)). L’historique de chaque document nomme le destinataire, jamais le contenu. Un e-mail prend jusqu’à 20 Mo, une personne envoie jusqu’à 20 e-mails par heure (un administrateur peut modifier les deux). C’est la version de travail qui est envoyée (voir *Pages*) ; **Envoyer les originaux au lieu des versions de travail** envoie les fichiers tels qu’ils sont arrivés.

## Préfixes de recherche, mots proches, comptage

Saisis dans le champ de recherche, quelques préfixes deviennent des filtres ; le reste est cherché comme mots. Le champ vide les liste, et après les deux-points il propose les noms que vous pouvez utiliser.

- \`tag:Steuer\`, \`korrespondent:"Stadtwerke Beispielstadt"\` (ou \`correspondent:\`, \`von:\`), \`art:Rechnung\` (ou \`type:invoice\`), \`jahr:2025\` (aussi \`2023-2025\`, \`current\`, \`last\`), \`bereich:privat\` (ou \`space:\` avec le nom d'un espace), \`feld:Zähler=Z-77\` (\`~\` contient, \`<\` et \`>\` comparent, \`feld:Nom\` seul : a une valeur), \`asn:123\`.
- Les valeurs avec des espaces vont entre guillemets ; un moins exclut une étiquette (\`-tag:paid\`). Les noms comptent quelle que soit la casse, sinon comme partie d'un nom (\`korrespondent:stadtwerke\`).
- **Mots proches** (activé par défaut, sans IA) : un mot trouve aussi son pluriel et ses formes fléchies (*Rechnungen* → *Rechnung*), les graphies avec ae/oe/ue et ss (*Müller* ↔ *Mueller*), les synonymes et les noms des types de document dans les langues de l'application (*Rechnung* ↔ *facture*) et les parties des mots composés (*Stromrechnung* ↔ *Strom* et *Rechnung*, dans les deux sens). Un mot entre guillemets ne compte que tel quel. Décochez *Mots proches* au-dessus des résultats pour chercher exactement.
- **Termes IA** (seulement si l'IA répond aux questions) : le modèle de langue ajoute quelques mots par mot, par exemple des traductions – un appel IA de plus par recherche.
- **Compter :** « Combien de factures de Stadtwerke en 2025 ? » ou « How many invoices from X 2025? » est répondu par la base de données, exactement, jamais estimé par l'IA : la carte de réponse montre le nombre, les filtres utilisés pour compter et *Afficher la liste*.

## Liés par des numéros de référence

Si un document cite le numéro de facture, la valeur d'un champ texte personnalisé (référence de dossier, numéro de contrat ou de client) ou l'ASN d'un autre document du même espace – après une mention comme *Rechnungsnummer*, *Ihr Zeichen*, *numéro de facture*, *référence*, *numéro de commande*, ou comme numéro fait de lettres et de chiffres –, la page du document propose le lien **Se rapporte à** (un rappel à sa facture, une réponse à son courrier). *Accepter* le garde sur les deux documents, *Sans rapport* ne le propose plus jamais ; × retire un lien. Docs examine les documents nouveaux et modifiés en une minute et tous les anciens une fois en arrière-plan ; les nombres seuls sans mention (dates, codes postaux, montants) ne comptent jamais comme référence.
`,"./fr/filing.md":`# Étiquettes, correspondants, types

L’ordre vient uniquement des étiquettes. Un document se retrouve sous **chacune** de ses étiquettes.

- **Étiquettes** avec groupes (par exemple *Domaine*\xA0: maison, voiture, assurance) et **statut** (à faire, fait, important, impayé, payé, impôts).
- **Arborescence d’étiquettes :** une étiquette peut se trouver sous une autre (*Étiquette parente* dans [Paramètres › Classement](/settings/filing), cinq niveaux au plus ; les étiquettes de statut restent en haut). Un filtre sur une étiquette trouve aussi les documents de ses sous-étiquettes – *Maison* trouve aussi *Maison › Électricité* ; sous *Plus de filtres*, *Seulement les étiquettes choisies* prend l’étiquette seule. Les paramètres et la colonne des filtres montrent les étiquettes en arbre (▸/▾ ouvre et ferme une branche, mémorisé dans ce navigateur) ; les nombres incluent les sous-étiquettes (chaque document une fois). Supprimer une étiquette remonte ses sous-étiquettes d’un niveau.
- **Correspondants** (HDI, Sparkasse …) et **types de document** (facture, rappel de paiement, avoir, contrat …). Docs reconnaît un rappel ou un avoir à son intitulé (« Rappel de paiement », « 1er rappel », « Relance », « Avoir », « Note de crédit »).
- Chaque étiquette a une **règle de correspondance**\xA0: apprise (automatique), mots, expression exacte ou expression régulière. Les suggestions en découlent.
- **Sur un document :** × à côté d’une étiquette la retire (avec Annuler dans le message), le champ *Ajouter une étiquette…* (sur la pile **+ Étiquette**) en ajoute une ; le nom d’une étiquette ne fait rien au toucher.
- **Champs personnalisés** ([Réglages › Classement › Champs personnalisés](/settings/filing)) : des champs typés pour les documents d’un espace – texte, nombre, montant avec devise, date, oui/non, choix, adresse web ou lien vers un autre document. Ils apparaissent sur le document et dans les détails de la pile (**Détails**), se filtrent et se trient dans la liste, se remplissent pour plusieurs documents à la fois (**Champ** dans la barre) et par les flux (\`custom.<nom>\`). Les administrateurs les définissent (seul : vous) ; quiconque peut écrire dans l’espace les remplit. Un montant indique toujours sa devise.
- Modifier, fusionner, supprimer\xA0: [Paramètres › Classement](/settings/filing). Avec plusieurs personnes, seuls les administrateurs modifient les libellés communs\xA0; tout le monde les utilise.
`,"./fr/import.md":`# Importer depuis Paperless-ngx et Papra

Sous [Administration › Import](/admin/import) (administrateurs), vous reprenez des documents depuis Paperless-ngx, Papra ou une sauvegarde Docs – avec étiquettes, correspondants, types, texte, ASN, notes et champs personnels. Les fichiers restent identiques bit pour bit, le texte existant est repris (pas de seconde reconnaissance de texte). Ce qui est déjà ici est ignoré, si bien qu’une deuxième exécution n’ajoute que les nouveautés. Les documents importés comptent comme classés\xA0; les automatisations ne se déclenchent pas pour eux.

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
- Sur le téléphone\xA0: en bas Pile, Documents, Numériser, Tâches et **Plus** (objets, paramètres, aide, **Téléverser des fichiers** et les numérisations en attente s’il y en a).
- **Numérisations en attente\xA0:** celles qui n’ont pas encore atteint Docs sont listées avec leur motif sous [Numériser](/scan)\xA0; leur nombre s’affiche sur Numériser dans la barre. Pour chacune\xA0: réessayer, enregistrer en PDF ou supprimer.

## Sur le serveur

Le conteneur Docs tourne sous l’utilisateur 10001. Les dossiers de la machine dans lesquels il écrit – le dossier du scanner (\`./consume\`) et le dossier de sauvegarde (\`./backups\`) – doivent appartenir à cet utilisateur, sinon les sauvegardes et «\xA0déplacer après reprise\xA0» échouent. Une fois, dans le dossier de Docs\xA0:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Montez un partage NAS avec \`uid=10001\`. Les dossiers d’import doivent seulement être lisibles.

**Pages web et fichiers Office en PDF (facultatif) :** ajoutez le profil \`render\` à \`COMPOSE_PROFILES\` et mettez \`DOCS_RENDER_URL=http://gotenberg:3000\` dans \`.env\`. Gotenberg tourne alors dans son propre conteneur sans internet ; *Statut* dans la barre latérale indique s’il est joignable.

## Application de bureau

Pour Windows, Linux et macOS il existe aussi une [application de bureau](/help/desktop) avec dossier surveillé, *Envoyer vers › Docs*, scanner et icône dans la zone de notification. Au premier démarrage, vous choisissez :

- **Se connecter à un serveur Docs** – Docs tourne sur un serveur ou un NAS (cette page) ; l’application est un client. Pour plusieurs personnes et un accès de partout.
- **Seulement cet ordinateur** – l’application démarre son propre Docs, sans serveur, Docker ni connexion. Pour essayer ou pour une personne sur un PC. Reconnaissance de texte avec Tesseract ; IA seulement via un fournisseur de votre choix ou votre agent d’abonnement – aucun modèle d’IA sur le PC. Plus tard, vous pouvez [passer à un serveur](/help/desktop#passer-a-un-serveur) avec un jeu de sauvegarde.
`,"./fr/languages.md":"# Langues\n\nDocs parle anglais, allemand, français, espagnol, italien, chinois et japonais. Changez la langue sous [Paramètres › Général](/settings)\xA0; sans choix, Docs suit le navigateur.\n\n**Jeu de couleurs** (Paramètres › Général, par navigateur) : *Automatique* (l’apparence Werkbank, claire ou sombre comme le système) ou Werkbank, Solarized et SolidCraft, chacun clair ou sombre – les mêmes jeux que dans les autres applications de la suite Werkbank. **Apparence** *Contraste* fonce le texte et les lignes pour le plein soleil et les écrans faibles. **Icônes** : *Automatique* (*Fin* avec le jeu Werkbank, *Couleur* avec les autres) ou l’un des cinq styles de la suite : Fin, Accent, Gris, Couleur, Plein.\n\n**Couleur** (par navigateur) : *Discret* (par défaut) ou *Coloré* – types de documents, étiquettes, icônes du menu, tuiles et titres aux couleurs du jeu choisi, le texte garde sa couleur (plus sous [Statistiques › Plus de couleur](/help/stats)).\n\n## Langues de la reconnaissance de texte\n\nTesseract, la reconnaissance de texte intégrée, lit **l’allemand et l’anglais**. D’autres langues sont facultatives : un administrateur les installe dans [Administration › Langues de la reconnaissance de texte](/admin/ocr-languages) – français, espagnol, italien, chinois, japonais et environ 25 autres, de 1 à 8 Mo chacune, téléchargées depuis le dépôt officiel `tesseract-ocr/tessdata_fast` (version 4.1.0, somme de contrôle vérifiée) – ou les indique dans `.env` sous la forme `DOCS_OCR_LANGS=fra spa ita chi_sim jpn` ; elles sont alors chargées au démarrage. L’allemand et l’anglais restent toujours.\n\nChaque document est lu dans **sa** langue : celle de sa couche texte s’il en a une, sinon celle de la personne qui l’apporte (pour les e-mails et les dossiers : le pays de l’installation), plus l’anglais – uniquement des langues installées. Si la première page s’avère être dans une autre langue installée, Docs la relit avec celle-ci. Les numérisations chinoises et japonaises sont le mieux reconnues lorsque la personne qui les apporte utilise Docs en chinois ou en japonais. L’état (ⓘ dans la barre latérale) affiche les langues installées. `DOCS_OCR_LANGUAGES=deu+fra` fixe à la place une liste pour chaque page.\n\n## Ajouter une langue\n\nChaque langue est un fichier avec tous les textes et un dossier avec l’aide\xA0:\n\n- `frontend/src/locales/<code>.json` – copiez `en.json`, traduisez les valeurs, gardez les clés. Les textes manquants s’affichent en anglais.\n- `frontend/src/help/<code>/<topic>.md` – un fichier par sujet d’aide, la première ligne `# Title` est le titre. Les sujets manquants s’affichent en anglais.\n- `npm run check-i18n` vérifie les clés, les variables et les formes du pluriel\xA0; `--strict` échoue aussi sur les textes manquants.\n\nLa nouvelle langue apparaît d’elle-même dans le menu et n’est chargée que lorsque quelqu’un la choisit.\n\n## Variables et pluriels\n\n- `{0}`, `{1}` sont remplis par le programme et doivent rester.\n- Les pluriels suivent les règles de la langue\xA0: `{0, plural, one {# page} other {# pages}}`. Les langues qui ont plus de formes ajoutent `few`, `many` …\xA0; les langues sans pluriel (chinois, japonais) n’ont besoin que de `other`. `#` est le nombre.\n- Les dates, montants et tailles sont mis en forme par le navigateur selon la langue – rien à traduire.\n","./fr/learned.md":`# Ce que Docs a appris

Sous [Paramètres › Appris](/settings/learned), vous voyez tout ce que Docs a appris pour les espaces où vous pouvez écrire, et vous pouvez le corriger. Rien n'y montre le texte d'un espace que vous ne pouvez pas lire.

## Suggestions

Pour chaque étiquette, correspondant et type de document, Docs apprend les mots auxquels il le reconnaît – à partir des documents du même espace qui le portent. La page montre ces mots, de combien de documents ils proviennent (confirmés par des personnes), combien de fois ils ont servi à une suggestion, quand pour la dernière fois, et combien de fois quelqu'un a corrigé une telle suggestion. **×** supprime une entrée : elle n'apprend plus des documents dont elle a appris jusqu'ici (les documents étiquetés plus tard lui apprennent à nouveau). **Réinitialiser** fait de même pour tout l'espace. Les mots appris ne passent jamais d'un espace à l'autre.

## Pourquoi cette suggestion ?

Sur la carte de la pile, *Pourquoi ces suggestions ?* indique pour chaque suggestion sa règle d'attribution, son nom dans le texte ou les mots appris – avec un lien vers l'entrée.

## Destinataires dans la boîte commune

Les façons d'écrire les destinataires sur les lettres, apprises lors des attributions dans la [boîte commune](/help/scan) : combien de fois attribuées ou renvoyées, et si la façon décide seule (après deux attributions identiques). Les administrateurs les voient toutes en plus.

## Catégories de coût des objets

Les mots par lesquels chaque catégorie de coût d'un [objet](/help/objects) est reconnue dans cet espace, appris des coûts confirmés par des personnes (par exemple le nom du fournisseur et « mètres cubes » pour l'eau). **×** supprime une entrée : elle n'apprend plus des coûts dont elle avait appris jusque-là ; **Réinitialiser** le fait pour toutes les catégories de l'espace.

## Règles de classement

Docs n'apprend pas de règles de classement : les règles d'attribution sont définies par une personne sous [Paramètres › Classement](/settings/filing).

Chaque étape peut être annulée pendant quelques secondes. Tout ce qui a été appris figure dans chaque [sauvegarde](/help/backup).
`,"./fr/mail.md":"# E-mail vers Docs, lien de dépôt\n\n**Adresses de réception\xA0:** envoyez des documents à `tag1+tag2+name@docs.example.com`. Les parties deviennent des étiquettes (les fautes de frappe sont reconnues), la dernière partie peut être une personne, une partie peut aussi être un espace (par exemple foyer). Les mots inconnus sont seulement suggérés.\n\n- Seuls les expéditeurs enregistrés pour vous sont acceptés.\n- **Le contrôle de l’expéditeur est simple\xA0:** Docs compare uniquement l’adresse d’expédition écrite dans l’e-mail (From), sans SPF ni DKIM. Cette adresse se falsifie facilement – quiconque connaît votre adresse Docs et l’un de vos expéditeurs autorisés peut déposer des documents sur votre pile. Ils arrivent comme documents non vérifiés et ne modifient jamais les documents existants, mais vérifiez un courrier inattendu avant d’agir (payer une facture, par exemple) et gardez l’adresse pour vous. Une boîte fourre-tout via IMAP apporte les filtres anti-spam et anti-usurpation de votre fournisseur de messagerie.\n- **Personne inconnue** dans l’adresse (même en tenant compte des fautes de frappe)\xA0: si l’expéditeur appartient à exactement une personne, l’e-mail va à celle-ci\xA0; dans un Docs à une seule personne, à cette personne\xA0; sinon il est refusé et consigné – il n’arrive jamais chez quelqu’un d’autre.\n- Deux possibilités\xA0: une boîte mail fourre-tout via IMAP – aucun port ouvert – ou le propre serveur de réception de Docs (profil Compose *mx*, port 25).\n\n**Lien de dépôt\xA0:** votre lien personnel ouvre l’**app de dépôt** – numériser avec redressement et envoyer, rien d’autre. Idéal en déplacement quand seul le port de dépôt est ouvert\xA0; il ne demande pas de connexion, le code personnel du lien est la clé – ne transmettez donc pas le lien. Sur le téléphone, choisissez «\xA0Sur l’écran d’accueil\xA0». Une fois ouvert avec une connexion, le lien s’ouvre aussi sans réseau ; les numérisations attendent alors sur le téléphone. **Nouveau lien** sous [Paramètres › Sources](/settings/sources) en crée un nouveau – l’ancien cesse aussitôt de fonctionner.\n\n## Boîtes mail et dossiers\n\n- **Boîtes mail** (IMAP) : chaque personne ajoute les siennes sous [Paramètres › Sources](/settings/sources). Chiffrement SSL/TLS (port 993) ou STARTTLS (143) ; *Aucun* uniquement dans le réseau local, car le mot de passe circule alors en clair. Docs n’ouvre que le dossier indiqué et, si vous le souhaitez, marque d’une étiquette les e-mails relevés.\n- **Une boîte mail par dossier, avec ses propres étiquettes :** pour le courrier envoyé, ajoutez une deuxième boîte avec le dossier `Sent` (`Envoyés`, `Sent Items` – selon le fournisseur). *Étiquettes* donne à chaque document d’une boîte des étiquettes fixes, par exemple `sortant` pour Envoyés et `entrant` pour la réception ; les automatisations peuvent aussi tester la boîte (*Boîte mail est Envoyés*).\n- **Dossiers** (administrateurs) : un partage de scanner monté dans le conteneur (par exemple `/consume`) ou un dossier cloud via WebDAV. Les nouveaux fichiers arrivent sur la pile ; ensuite Docs les garde, les déplace ou les supprime, selon le réglage.\n- Si l’adresse ou l’utilisateur d’une boîte mail ou d’un dossier change, saisissez à nouveau le mot de passe – il ne part jamais vers un autre serveur sans qu’on le demande.\n\n## Microsoft 365 (OneDrive, SharePoint)\n\nLes administrateurs peuvent prendre des documents dans un dossier OneDrive (personnel, professionnel ou scolaire) ou une bibliothèque de documents SharePoint, comme dans un partage de scanner. Docs dialogue avec Microsoft Graph via **votre propre inscription d’application** – il n’y a pas d’application Docs chez Microsoft ni de secret :\n\n1. Dans le centre d’administration Microsoft Entra (ou sur portal.azure.com) › **Inscriptions d’applications** › **Nouvelle inscription** : un nom comme *Docs*, types de comptes « tout annuaire organisationnel et comptes Microsoft personnels » (ou seulement votre organisation). Aucune adresse de redirection n’est nécessaire.\n2. **Authentification** › **Autoriser les flux de clients publics** : *Oui*.\n3. **Autorisations d’API** › Microsoft Graph › déléguées : `Files.ReadWrite.All` (ou `Files.Read.All` si Docs doit seulement laisser les fichiers), `User.Read`, `offline_access`. Pour un compte professionnel, votre administrateur doit parfois donner son consentement.\n4. Copiez l’**ID d’application (client)** et, pour les comptes professionnels, l’**ID de l’annuaire (locataire)** ou votre domaine.\n\nEnsuite, dans [Paramètres › Sources](/settings/sources) › **Nouvelle source dossier** › *Microsoft 365* : saisissez l’ID client et le locataire (`common` pour les deux types de compte, `consumers` pour un OneDrive personnel, `organizations` ou votre locataire pour le travail), enregistrez, **Se connecter** : Docs affiche un code et la page de Microsoft – connectez-vous-y avec le compte dont Docs doit prendre les fichiers ; Docs s’en aperçoit tout seul. **Choisir le dossier** : choisissez le lecteur et le dossier, ou collez l’adresse d’une bibliothèque ou d’un dossier SharePoint.\n\n- Docs ne demande à Microsoft que les **modifications** (requêtes delta), à l’intervalle choisi ; la première exécution prend ce qui se trouve déjà dans le dossier.\n- Ensuite, chaque fichier est **conservé** (mémorisé), **déplacé** dans le sous-dossier `Docs-abgelegt` ou **supprimé** (corbeille de OneDrive) – comme pour les dossiers. Les fichiers refusés vont dans `Docs-abgelehnt`. Les noms des sous-dossiers deviennent des étiquettes.\n- Chaque fichier passe par les mêmes contrôles, le bac à sable et la quarantaine qu’un envoi ; les fichiers au-dessus de la limite d’envoi sont refusés sans être téléchargés.\n- **Uniquement vos propres fichiers :** Docs récupère vos fichiers depuis votre propre cloud vers Docs. Aucun contenu de document ni aucune donnée de contact ne part chez Microsoft ; Docs n’atteint que les adresses de connexion, de Graph et de téléchargement de Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).\n- La connexion est conservée sous forme de jeton chiffré, comme un mot de passe. Un nouvel ID client ou locataire, ou le passage de *conserver* à *déplacer*/*supprimer* (plus de droits), demande une nouvelle connexion ; **Se déconnecter** l’oublie.\n- Préréglages pour les nouvelles sources dans `.env` : `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT` ; `DOCS_M365_CLOUD` pour les clouds du gouvernement américain ou de la Chine.\n\n## E-mails Outlook (Microsoft 365)\n\nChaque personne peut ajouter sa **propre boîte Outlook** (Microsoft 365, Outlook.com) dans [Paramètres › Sources](/settings/sources) › **Outlook (Microsoft 365)** – comme une boîte IMAP, mais connectée avec un code au lieu d’un mot de passe. Elle utilise la même inscription d’application que ci-dessus ; ajoutez l’autorisation déléguée `Mail.Read` (conserver seulement) ou `Mail.ReadWrite` (déplacer, marquer comme lu ou attribuer une catégorie).\n\n- **Se connecter**, puis **Choisir le dossier** : le dossier de messagerie que Docs lit (par exemple la boîte de réception ou un dossier *Rechnungen*). Après la première exécution, Docs ne demande que les e-mails nouveaux et modifiés.\n- Chaque e-mail suit les mêmes règles que les e-mails vers Docs : expéditeurs autorisés, `@nom` et `#étiquette` dans l’objet ou les premières lignes quand vous transférez depuis votre propre adresse, la boîte commune, et une note sur l’e-mail lorsqu’une pièce jointe a été refusée.\n- **Les catégories deviennent des étiquettes** ; dans *Catégories → étiquettes*, vous les renommez (`Rechnung = Facture`) ou les ignorez (`Privat =`). Un e-mail avec indicateur reçoit *à faire*. *Uniquement les e-mails avec la catégorie* ne prend que ceux que vous marquez, par exemple avec `Docs`.\n- **Ensuite :** conserver, déplacer dans un sous-dossier (`Docs-abgelegt`), marquer comme lu ou attribuer une catégorie (`Docs`). Un e-mail que Docs possède déjà est reconnu et n’est pas récupéré à nouveau.\n- **Uniquement vos propres e-mails :** Docs récupère vos e-mails depuis votre propre compte Microsoft vers Docs ; rien de Docs ne part chez Microsoft.\n\n## Adresses du réseau local\n\nLes boîtes mail, dossiers cloud, webhooks, ntfy et imports joignent les adresses sur Internet. Les adresses du réseau local (NAS, votre propre serveur mail) restent fermées jusqu’à ce qu’un administrateur les inscrive sous [Paramètres › Sources](/settings/sources) › **Adresses du réseau local** : noms d’hôte, adresses ou réseaux entiers, séparés par des virgules (par exemple `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` dans `.env` complète la liste.\n\n## Adresses personnelles et expéditeurs autorisés\n\nDans [Paramètres › Sources](/settings/sources), chaque personne tient deux listes (les administrateurs peuvent modifier celles de tous) :\n\n- **Adresses mail personnelles** – les adresses depuis lesquelles vous écrivez (par exemple `anna@example.net`, `anna.schmidt@example.org`). Chacune n'appartient qu'à une personne. Une nouvelle adresse ne compte qu'une fois confirmée : Docs y envoie un lien (si l'envoi de mails est configuré – à ouvrir en étant connecté), sinon un administrateur la confirme. L'adresse mail de votre compte est toujours la vôtre. D'ici là, elle apparaît comme *pas encore confirmée* ; Docs ne dit jamais à qui appartient une adresse. Elles indiquent à Docs qui transfère un mail.\n- **Expéditeurs autorisés** – d'autres dont les mails peuvent arriver pour vous, comme `rechnung@stadtwerke.de` ou un domaine entier `@stadtwerke.de`. Plusieurs personnes peuvent indiquer le même expéditeur.\n\n## Adresse de la boîte commune\n\nLes mails à `eingang@docs.example.com` (ou `inbox@…` ; les administrateurs fixent les noms) vont dans la [boîte commune](/help/scan) : la lettre en pièce jointe décide du destinataire, comme pour le scanner central – sûr va directement au destinataire, incertain attend. Seuls les expéditeurs inscrits sont acceptés.\n\n## Transférer avec @nom et #étiquette\n\nQuand vous transférez un mail depuis une de **vos adresses personnelles**, écrivez `@nom` et `#étiquette` dans l'**objet** ou les **premières lignes** du mail (au-dessus de la partie transférée) :\n\n- Objet `Fwd: Stromrechnung @kristian #steuer` – va dans l'espace de Kristian avec l'étiquette *Steuer*.\n- `@haushalt` – dans l'entité Foyer ; `#auto #versicherung` – deux étiquettes.\n\n`@nom` est un identifiant, un nom ou une entité (les petites fautes de frappe sont tolérées) et ne vaut que pour un espace où vous pouvez **écrire** (le vôtre, une entité où vous écrivez, ou un espace personnel qu'on vous a ouvert, à vous ou à votre groupe). Ambigu, inconnu ou non autorisé : le `@nom` ne décide rien – le mail va à la personne de l'adresse, avec une note sur le document ; seul un mail envoyé à l'adresse de la boîte commune y attend. Il n'arrive jamais chez la mauvaise personne. Les marques d'autres expéditeurs sont ignorées. Docs retire les marques du titre et de la note. Elles fonctionnent à toutes les adresses, y compris dans une simple boîte relevée par IMAP ou depuis Outlook (là, `#étiquette` seule étiquette le mail dans l'espace de la boîte, et un `@nom` refusé l'y laisse).\n\n- **GMX / WEB.DE :** *Weiterleiten*, ajoutez `@nom #étiquette` à la fin de l'objet, envoyez à votre adresse Docs.\n- **Gmail :** *Transférer*, écrivez `@nom #étiquette` sur la première ligne au-dessus de « ---------- Forwarded message --------- ».\n- **Outlook / Apple Mail / Thunderbird :** pareil – dans l'objet ou la première ligne.\n\n**Remplir des champs :** `#Nom=Valeur` remplit un champ personnalisé de l'espace (majuscules indifférentes), par ex. `#Projet=\"Nord neuf\"` (une valeur avec espaces entre guillemets, aussi “…”), `#Année=2026`, `#Échéance=31.12.2026` ; `#correspondent=…` et `#type=…` (ou `#korrespondent`, `#dokumentart`) fixent le correspondant et le type de document. Comme `#étiquette`, cela vaut pour le courriel et ses pièces jointes. Ce qui ne convient pas (champ inconnu, valeur refusée par le champ) n'est pas repris, et une note sur le document le dit. Un nouveau choix d'un champ à choix n'est ajouté que pour les administrateurs (ou l'unique utilisateur). L'adresse `étiquette+nom@…` ne met que des étiquettes.\n\n## Conserver l’e-mail lui-même (#mail)\n\nUne boîte aux lettres ne conserve par défaut que les **pièces jointes** ; le texte de l’e-mail devient une note sur elles. Avec *Conserver chaque e-mail lui-même* sous [Paramètres › Sources](/settings/sources), chaque e-mail est aussi conservé comme document. Les boîtes configurées auparavant gardent leur réglage.\n\n- **`#mail`** dans l’objet ou les premières lignes – depuis une de vos propres adresses, comme `@nom` et `#étiquette` – conserve aussi cet e-mail comme document, à votre adresse Docs et dans une boîte aux lettres. Docs retire le marqueur ; il ne devient jamais une étiquette, même si une étiquette *mail* existe (celle-ci se pose à la main ou dans l’adresse).\n- **Sans pièce jointe :** à votre adresse Docs, l’e-mail lui-même est conservé. Dans une boîte aux lettres seulement s’il était adressé à Docs (une adresse de réception Docs ou un `@nom`) ou porte `#mail` ; sinon rien n’en est enregistré.\n- **E-mail et pièces jointes vont ensemble :** une pièce jointe affiche *De l’e-mail* avec un lien vers l’e-mail (ou *l’e-mail lui-même n’a pas été conservé*), l’e-mail affiche ses pièces jointes. Dans la liste des documents, **Avec e-mail et pièces jointes** les sélectionne avec les documents cochés.\n- **Transférer en pièce jointe** (Outlook : *Plus › Transférer en tant que pièce jointe*, Ctrl+Alt+F ; Thunderbird : *Message › Transférer en tant que › Pièce jointe*) : Docs conserve l’**e-mail d’origine** avec son propre expéditeur, sa date et ses en-têtes au lieu de votre transfert, et ses pièces jointes comme documents à part. Vos `@nom`, `#étiquette` et `#mail` dans le transfert comptent toujours.\n- **Un e-mail qui ne peut pas être décomposé** (un en-tête de pièce jointe cassé, des e-mails imbriqués très profondément) est conservé tel qu’il est arrivé, avec une remarque indiquant ce qui n’a pas pu en être extrait. Un e-mail d’une boîte qui échoue lors de trois passages est ignoré : il reste dans la boîte, et la dernière erreur de la boîte ainsi que l’historique l’indiquent.\n- **Glisser-déposer :** un e-mail enregistré en `.eml` ou `.msg` (glissez-le de Thunderbird ou Outlook sur le bureau, ou *Enregistrer sous*) peut être téléversé ou déposé dans le dossier surveillé de l’application de bureau comme tout fichier ; Docs l’affiche comme e-mail, ses pièces jointes restent dedans.\n\n## Adresse personnelle secrète\n\nLes adresses d'expéditeur peuvent être falsifiées : un mail ne prouve pas qui l'a envoyé. Sous [Paramètres › Sources](/settings/sources), vous pouvez créer une **adresse personnelle secrète** comme `anna.k7x2m9q4@docs.example.com` que vous seul connaissez, et y transférer comme à votre adresse habituelle. Avec **Ne tenir compte de @nom et #tag que pour les mails à cette adresse**, vos marques ne comptent que là ; un mail falsifié envoyé à votre adresse habituelle ne peut alors rien attribuer. **Renouveler** en crée une nouvelle ; l'ancienne ne fonctionne plus.\n\n## Script de dossier\n\nDans [Paramètres › Sources](/settings/sources), à côté du lien de dépôt, **Script de dossier** télécharge `docs-send.bat` (Windows) ou `docs-send.sh` (Linux, macOS) avec votre lien déjà inscrit. Placez-le dans un dossier et lancez-le (Windows : double-clic ; Linux/macOS : `sh docs-send.sh`) : il envoie chaque fichier du dossier et de ses sous-dossiers à Docs, l'un après l'autre, et dit pour chacun s'il est arrivé. Il ne lui faut que `curl` (fourni avec Windows 10 et 11).\n\n- **Les sous-dossiers deviennent des étiquettes** de leur contenu : `Factures\\Électricité\\a.pdf` reçoit *Factures* et *Électricité*. `-t \"Impôts,2026\"` donne d'autres étiquettes à tous les fichiers.\n- **Attribuer les niveaux :** `--levels` indique pour chaque niveau, depuis le haut, ce qu'est le nom du dossier : `tag`, `correspondent`, `type`, `field:Nom` (un champ personnalisé) ou `skip` ; les niveaux plus profonds deviennent des étiquettes. `--levels \"correspondent,field:Année\"` fait de `Fournisseur\\2026\\facture.pdf` le correspondant *Fournisseur* et Année = 2026. Une valeur qui ne convient pas (champ inconnu, pas une date) n'est pas reprise et s'affiche comme remarque ; le fichier arrive quand même. Un nouveau choix d'un champ à choix n'est ajouté que pour les administrateurs.\n- Les fichiers restent en place – Docs reconnaît les envois en double ; avec `--move`, ceux envoyés vont dans le sous-dossier `gesendet`. `--dry-run` montre seulement ce qui serait envoyé. Les fichiers cachés, `Thumbs.db`, `desktop.ini` et les téléchargements partiels sont ignorés.\n- Si Docs fonctionne sans connexion (`DOCS_AUTH=none`), l'adresse de Docs lui-même fonctionne à la place du lien, par ex. `docs-send.bat http://localhost:8080`.\n- Les certificats sont vérifiés. Avec votre propre autorité de certification (Caddy dans le réseau local), ajoutez d'abord son certificat racine au système.\n","./fr/objects.md":`# Objets

Un **objet** est quelque chose dont les papiers et les coûts vont ensemble : une maison, un appartement, une voiture. Sous [Objets](/objects), chaque objet regroupe ses documents par sa **propre étiquette** et suit ses coûts dans les grandes lignes – volontairement simple : pas de location, pas de locataires, pas de comptabilité.

## Créer un objet

**Nouvel objet :** choisissez le type (**Bien immobilier** ou **Véhicule** ; un administrateur peut en ajouter d’autres), un nom, l’espace auquel il appartient, l’adresse (bien) ou l’immatriculation (véhicule) et, pour un bien, la surface habitable en m². Docs crée l’étiquette en même temps (ou reprend une étiquette existante de ce nom). Qui peut lire ou écrire dans l’espace peut lire ou modifier l’objet – groupes compris.

Tout document de cet espace portant l’étiquette appartient à l’objet : étiquetez-le sur la pile, par une [règle de classement](/help/filing), un [workflow](/help/workflows) ou \`#étiquette\` dans un e-mail transféré.

## Coûts

De chaque document étiqueté, Docs lit :

- le **montant**,
- la **période** – une période de facturation dans le courrier (« période du 01.07.2025 au 30.06.2026 », « pour l’année 2026 »), sinon la date du document,
- la **catégorie de coût** – bien : électricité, gaz, eau/assainissement, chauffage, ordures ménagères, nettoyage des rues, taxe foncière, assurance, réparation/entretien ; véhicule : carburant/recharge, assurance, taxe sur les véhicules, garage/entretien, contrôle technique, pneus, stationnement/péages, financement/leasing,
- pour un véhicule, le **kilométrage** (les factures de garage l’indiquent souvent).

Ce sont des **propositions** : vérifiez-les sous *Coûts à confirmer*, corrigez ce qui est faux et **Confirmez** – ou indiquez qu’un document n’est **Pas un coût** (un contrat, une lettre). Seuls les coûts confirmés comptent. Retirer l’étiquette d’un document (ou le déplacer dans un autre espace) met son coût confirmé de côté – ni compté ni affiché – et remettre l’étiquette le fait revenir tel quel ; un coût que personne n’a encore confirmé est simplement relu. Un avoir est proposé comme coût négatif (argent remboursé), un rappel de paiement sans montant, car il reprend une facture – saisissez les frais de rappel s’ils doivent compter.

## Coûts par année

La page de l’objet affiche les coûts **par année et par catégorie** sous forme de tableau et de graphique, l’évolution par rapport à l’année précédente et – lorsque la référence est connue – les coûts **par m²** (surface habitable) ou **aux 100 km** (kilomètres parcourus dans l’année d’après les relevés). Un coût dont la période couvre deux années est réparti entre elles au prorata des jours. **CSV (tableau)** et **CSV (tous les coûts)** téléchargent les chiffres pour un tableur, dans votre langue. Les montants dans des devises différentes ne sont jamais additionnés : les totaux, par m² et par 100 km sont dans la devise de la plupart des coûts, et les coûts dans une autre devise ont leur propre total (aussi dans la liste des objets et dans le CSV).

## Apprendre les catégories

Docs reconnaît une catégorie à ses mots-clés et apprend de ce que vous confirmez – par espace, comme pour les étiquettes : après quelques factures d’eau confirmées du même fournisseur, la suivante est proposée comme eau même si le mot n’y figure pas. Ce qui a été appris figure sous [Paramètres › Appris](/settings/learned) (*Catégories de coût des objets*), où vous pouvez le supprimer. Rien de ce qui est appris dans un espace n’apparaît dans un autre.

## Pour d’autres programmes

Les objets, leurs documents et les coûts lus sont accessibles par l’API et MCP avec les mêmes droits. Une application de gestion locative ou l’ERP peut faire davantage (locataires, loyers, décompte de charges) et utiliser Docs pour les papiers.
`,"./fr/opentodo.md":`# OpenTodo

Si vous utilisez [OpenTodo](https://open-todo.app/) (un gestionnaire de tâches que vous hébergez vous-même), un document peut y devenir une tâche ou une note, ou être lié à une existante. La tâche appartient à OpenTodo, le document à Docs : Docs ne garde qu’une référence et affiche son titre, son échéance et son état.

## Connecter

- Sous [Paramètres › OpenTodo](/settings/opentodo), saisissez l’adresse de votre OpenTodo et votre propre **jeton d’API** (dans OpenTodo : Paramètres → Intégrations → Jetons d’API, accès *complet*). Docs le vérifie avant d’enregistrer ; le jeton est stocké chiffré et envoyé uniquement à cette adresse.
- **Vérifier la connexion** affiche le compte et la version du serveur et charge vos projets ; choisissez-en un pour les nouvelles tâches, ou la boîte de réception.
- *Terminée dans OpenTodo : l’étiquette « à faire » devient « fait »* change l’étiquette de statut d’un document dès que sa dernière tâche ouverte est terminée.
- Votre connexion et vos liens n’appartiennent qu’à vous : personne d’autre ne les voit ni ne les utilise. **Déconnecter** supprime le jeton ; les liens restent pour une connexion ultérieure.

## Tâches et notes à partir d’un document

- Sur un document, l’encadré **Tâches dans OpenTodo** propose **Créer une tâche**, **Créer une note** et **Lier…**. Une tâche est préremplie : une facture avec montant et échéance devient « Payer : partenaire montant », à son échéance ; le texte indique partenaire, montant, date et ASN et contient un lien vers le document.
- Sur la pile, **Tâche** se trouve dans les détails (sur le téléphone dans la feuille *Détails*).
- Dans la liste des documents, cochez des documents et choisissez **Tâche** dans la barre : une tâche par document, ou une pour tous (50 au plus).
- **Rappeler** sur un document peut créer une tâche à la place, à échéance du jour choisi.
- Dans les automatisations, l’étape **créer une tâche dans OpenTodo** en crée une avec la connexion de la personne qui a agi, sinon celle de l’auteur ; elle est ignorée si aucun n’est connecté ou si une tâche ouverte est déjà liée.

## Lier une tâche existante

**Lier…** cherche vos tâches et notes par mots, ou prend un lien copié dans OpenTodo (ou son identifiant). **×** supprime seulement le lien dans Docs (avec Annuler) ; la tâche reste dans OpenTodo.

## Terminée, supprimée, chiffrée

- Terminée ou supprimée revient par **webhook**. Docs le configure dans OpenTodo quand il le peut ; OpenTodo n’envoie vers le réseau local que si son propriétaire l’autorise (*Autoriser les cibles du réseau privé*). Sinon, les paramètres affichent l’adresse à saisir dans OpenTodo et acceptent son secret. Sans webhook, l’état est récupéré à l’ouverture d’un document.
- Avec un compte OpenTodo **chiffré de bout en bout**, la création et l’état fonctionnent, mais Docs ne peut ni lire les titres ni chercher : collez plutôt le lien de la tâche.
- Les agents (MCP) agissent avec vos droits : ils peuvent créer et lier, mais vous seul connectez ou déconnectez.

## Pour les administrateurs : OpenTodo à côté de Docs

Avec le profil Compose \`opentodo\`, l’image officielle d’OpenTodo tourne dans son propre conteneur à côté de Docs (README › OpenTodo › In the Compose file). Définissez \`DOCS_OPENTODO_URL=http://opentodo:8080\` et \`DOCS_OPENTODO_PUBLIC_URL\` (l’adresse que les personnes ouvrent, via Caddy avec \`DOCS_TODO_SITE=on\` ou son propre port dans le réseau domestique) : l’adresse dans Paramètres › OpenTodo est alors fixe, chacun saisit seulement son jeton et le webhook vers Docs se configure tout seul. Le premier compte demande le code de configuration de \`docker compose logs opentodo\`. Les sauvegardes emportent les données d’OpenTodo ; restaurez-les avec \`opentodo restore\` pendant qu’OpenTodo est arrêté (\`opentodo/README.txt\` dans la sauvegarde).
`,"./fr/paper.md":`# Originaux papier (ASN, boîtes)

Le papier que vous gardez reçoit un **numéro d’archive (ASN)** et est rangé strictement dans l’ordre des numéros – le classement par thème se fait dans Docs.

- Collez une étiquette « ASN 00123 » sur la première page avant de numériser : Docs lit le numéro dans le code QR de l'étiquette (ou dans son texte). Un numéro qu'un autre document porte déjà, ou un autre ASN sur le document, n'est jamais écrasé – Docs le propose à vérifier. Docs ne le classe de lui-même que s'il est écrit comme une étiquette de sa série et pas loin après le prochain numéro de celle-ci ; tout le reste – l'« ASN 202512345 » d'un avis d'expédition – il le propose à vérifier. Ou appuyez sur **Garder le papier** dans un document – Docs attribue le numéro suivant.
- **Boîtes\xA0:** une seule boîte (comme fileee), par année, par type ou selon vos propres règles (par exemple étiquette Voiture → boîte Voiture).
- **Étiquettes** en PDF pour les planches courantes, une **date de destruction** avec rappel. La date de destruction peut toujours être reportée ; l’avancer ou la supprimer est une correction avec un motif (gardé dans l’historique), qu’un agent d’IA peut seulement proposer.
- **Feuille de séparation** pour les numérisations par lots d'un scanner central : à imprimer sous [Classement › Papier](/settings/filing), voir [Numériser](/help/scan).
- **Séries de numéros :** outre la série par défaut, une série par espace ou par carton avec son préfixe et son format – \`F-00012\` pour la société, \`PRIV 0007\` à la maison. Chaque série compte pour elle-même ; un numéro n’est jamais donné deux fois, même après la suppression d’un document. Un ASN mal lu ou mal saisi puis effacé fait reculer le prochain numéro – jamais sur une étiquette déjà imprimée. Les étiquettes et *Garder le papier* utilisent la série du document ; la planche imprime la série choisie.
- **Feuilles ASN** au lieu d’étiquettes : une feuille avec le code QR du numéro des deux côtés, placée devant le document avant la numérisation (voir [Numériser](/help/scan)). Une fois imprimées, leurs numéros comptent comme imprimés, comme pour les étiquettes.
- Paramètres\xA0: [Classement › Papier](/settings/filing).
`,"./fr/pay.md":`# Payer et fichiers bancaires

Les contrats et l’argent relèvent de l’ERP : Docs est l’endroit où se trouvent les papiers. Un document est rattaché à un contrat par une **étiquette** (par exemple « Assurance auto ») ; Docs ne tient ni contrats, ni comptes, ni écritures. Ce qui appartient au document reste dans Docs.

## Payer une facture

- **Reconnu dans le document :** échéance, montant, IBAN et bénéficiaire sont lus et proposés comme suggestions sur la pile ; les délais peuvent devenir des [rappels](/help/reminders).
- **Code QR pour l’application bancaire** à côté de chaque facture ouverte : le **GiroCode** pour les paiements en euros, la **QR-facture suisse** pour CHF ou EUR vers un IBAN suisse ou liechtensteinois (l’adresse du bénéficiaire et la référence QR ou RF se saisissent une fois sur la facture). Bénéficiaire, IBAN, montant et motif se modifient dans l’encadré ; le code suit aussitôt. **Lire le code QR** reprend dans l’encadré une QR-facture ou un GiroCode imprimé sur la facture numérisée.
- **Contrôle de l’IBAN** pour tous les pays IBAN, hors ligne : longueur, structure et chiffres de contrôle ; pour 13 pays (p. ex. France, Italie, Espagne, Belgique, Pologne) aussi la clé du numéro de compte. Le nom de la banque et le BIC viennent de l’annuaire bancaire intégré (Allemagne, Autriche, Suisse, France, Italie, Espagne, Pays-Bas, Belgique, Royaume-Uni et d’autres). Pour les IBAN allemands, un administrateur peut charger le fichier des codes bancaires de la Bundesbank (TXT de bundesbank.de) sous [Administration › Codes bancaires](/admin/bank-codes) ; il prime et ajoute la ville.
- **Vérification légère du bénéficiaire :** Docs compare avec les bénéficiaires de vos propres factures et avertit quand un correspondant connu a soudain un nouvel IBAN, ou un IBAN connu un autre nom. La vraie vérification du bénéficiaire est faite par votre banque.

Docs ne paie rien et ne comptabilise rien : vous payez dans votre application bancaire, et l’étiquette « payé » (ou le bouton de workflow « Payé ») marque la facture.

## Les fichiers bancaires sont des documents

Les relevés et fichiers de paiement en provenance ou à destination de la banque restent dans Docs comme documents :

- **Relevé de compte :** camt.053 et camt.052 (XML), MT940 (\`.sta\`) et CSV de la banque en ligne (les formats courants des banques allemandes, autrichiennes, suisses, françaises, néerlandaises, italiennes et espagnoles).
- **Fichier de paiement :** pain.001 (virements SEPA), par exemple produit par l’ERP.

Docs les reconnaît à l’enregistrement et fixe le type de document avec le **compte (IBAN)**, la **période** ou la **date d’exécution**, le **total** (un par devise, jamais additionnés) et le **nombre d’opérations** – recherchables et étiquetables comme tout autre document. Ouverts, ils s’affichent sous forme de **tableau** (date, montant, contrepartie, libellé) au lieu de XML ou de CSV ; le fichier d’origine reste à un clic. Un CSV dont Docs ne connaît pas le format reste un document CSV ordinaire. Docs ne comptabilise rien et ne rapproche rien.

## Factures électroniques

Une **facture électronique** – une XRechnung (XML) ou un PDF auquel les données de la facture sont jointes (ZUGFeRD, Factur-X) – apporte ses valeurs : numéro, date de facture, échéance, montants TTC, HT et de TVA avec la devise, le vendeur avec son n° TVA et son IBAN, les références acheteur et commande, et s'il s'agit d'une facture ou d'un avoir. Docs les propose comme valeurs **de la facture électronique**, avant ce qu'il lit dans le texte : le classement sur la pile les reprend, et sur le document **Reprendre** remplit ce qui est encore vide – une valeur que vous avez saisie vous-même reste toujours. Une XRechnung sans PDF s'affiche sous forme de **tableau** de ses lignes, taxes et totaux ; un PDF garde ses pages et affiche les données de la facture électronique en dessous. Des remarques comme « Le montant HT plus la TVA ne donne pas le montant TTC » apparaissent sur le document, dans votre langue. Docs ne comptabilise rien. Pour l’affichage, le téléchargement et l’envoi, Docs met en page une XRechnung sans PDF sous forme de **PDF** lisible : vendeur, destinataire, lignes, taxes, totaux, paiement et remarques. Chaque page indique que Docs l’a créée à partir du XML ; le fichier XML reste l’original et c’est la facture qui fait foi (**Original** le télécharge).

## Devises

Chaque facture garde sa **devise** (EUR, CHF, GBP, …) ; les montants s’affichent avec elle au format de votre langue. Le GiroCode est réservé à l’euro ; la QR-facture suisse accepte CHF et EUR.

## Pays et année fiscale

Sous [Paramètres](/settings) › Pays, vous indiquez où vous déclarez vos impôts (sans réglage, Docs le déduit de votre langue). Les vues « Impôts année dernière » et « Impôts cette année » suivent son **année fiscale** : Royaume-Uni à partir du 6 avril, Australie à partir du 1er juillet, Nouvelle-Zélande, Inde et Hong Kong à partir du 1er avril, Afrique du Sud à partir du 1er mars, partout ailleurs l’année civile. Un IBAN d’un autre pays reçoit la mention « compte à l’étranger ».
`,"./fr/people.md":`# Personnes, espaces, administration

Chaque personne a un **espace personnel**\xA0; les **entités** (foyer, entreprise) ont des membres. Chaque espace peut être partagé en lecture ou en écriture, et chaque document appartient à un espace. Paramètres\xA0: [Général](/settings).

## Connexion

- **Sans connexion** (\`DOCS_AUTH=none\`, configuration \`examples/single.env\`)\xA0: Docs fonctionne pour une seule personne, sur cette machine seulement.
- **Avec connexion** (\`DOCS_AUTH=local\`)\xA0: chaque personne a un identifiant et un mot de passe (au moins 10 caractères) et se connecte sur la carte de connexion de Docs. \`DOCS_ADMIN_LOGIN\` et \`DOCS_ADMIN_PASSWORD\` dans \`.env\` créent le premier administrateur (une seule fois\xA0; changez ensuite le mot de passe dans Docs). La connexion ne fonctionne qu’en **https** ([Accessible de l’extérieur](/help/reach)).
- **Depuis Internet** (\`DOCS_AUTH_PROXY=authelia\`)\xA0: les mêmes comptes se connectent sur la page d’Authelia, avec un second facteur. Avec \`external\` (par exemple Authentik), les personnes viennent de ce service.
- **Avec un compte auprès d’un service de connexion** (OpenID Connect, \`DOCS_OIDC_ISSUER\`) : si le serveur l’a activé, la carte de connexion affiche aussi *Se connecter avec …* (Pocket ID, Authentik, un compte d’entreprise). Associez votre compte une fois sous [Paramètres › Général](/settings) › Connexion avec *Associer* et votre mot de passe Docs ; le mot de passe reste valable. Une telle connexion dure 12 heures, sauf réglage contraire.
- Après quelques mauvais mots de passe pour un identifiant depuis une adresse (ou beaucoup depuis une adresse), chaque nouvel essai depuis celle-ci attend plus longtemps, jusqu’à 15 minutes ; depuis une autre adresse le compte fonctionne toujours, personne ne peut donc le bloquer. Cela survit à un redémarrage.
- **Applications et outils d’IA :** l’application de bureau (mode serveur) reçoit une **clé d’appareil** une fois que vous l’avez confirmée – elle peut seulement déposer des fichiers dans votre espace personnel. Les outils d’IA accèdent à Docs via MCP avec une clé qui a vos droits ; supprimer, déplacer, partager, modifier les droits et les autres outils marqués comme propositions deviennent des propositions que vous confirmez, les autres changements sont faits directement, les outils réservés aux personnes sont refusés. Le Docs propre à l’application de bureau (*Seulement cet ordinateur*) exige sa clé d’installation à chaque requête. Voir [Application de bureau](/help/desktop) et [IA](/help/ai).

![Voies de connexion : carte de connexion, service de connexion, clé d’appareil, clé d’installation, clé MCP](/help/signin-paths.png)

## Mot de passe et sessions

- **Nouvelle personne :** un administrateur la crée sous [Administration › Personnes](/admin/people) avec nom, identifiant et e-mail. Un mot de passe donné là est un mot de passe à usage unique : la personne choisit le sien à la première connexion. Sans mot de passe, choisissez **Réinitialiser le mot de passe** pour en obtenir un à usage unique.
- **Définir un mot de passe** pour quelqu’un d’autre exige votre propre mot de passe. Avec Authelia, chaque personne a besoin d’une adresse e-mail.
- **Changer son mot de passe\xA0:** [Paramètres › Général](/settings) › Changer le mot de passe. Vos autres appareils sont déconnectés.
- **Se déconnecter** termine cette session\xA0; **Se déconnecter partout** termine les sessions sur tous vos appareils (par exemple après la perte d’un téléphone). Connecté via Authelia, la déconnexion vous déconnecte aussi là-bas.
- **Se déconnecter avec des numérisations en attente :** Docs demande d’abord – les envoyer maintenant, les garder pour vous (elles ne partent qu’à votre prochaine connexion, jamais sous un autre compte) ou les supprimer. L’appareil oublie aussi votre lien de dépôt et la numérisation en cours.
- **Oublié\xA0:** un administrateur choisit **Réinitialiser le mot de passe** chez la personne sous [Administration › Personnes](/admin/people) et confirme avec son propre mot de passe. Docs affiche une seule fois un **mot de passe à usage unique** – à transmettre en personne. Les sessions de la personne se terminent\xA0; à la prochaine connexion, elle définit d’abord un nouveau mot de passe.
- **Plus aucun administrateur ne peut se connecter\xA0:** sur le serveur \`docker compose exec docs python -m app.auth set-password <login>\`.
- Il n’y a pas de réinitialisation par e-mail.

## Administration

Les administrateurs ont leur propre entrée de menu **Administration** (à côté des paramètres, sur le téléphone sous *Plus*)\xA0: [Personnes](/admin/people) (créer, administrateur, actif, réinitialiser le mot de passe), [IA](/admin/ai), [Sauvegardes](/admin/backup), [Import](/admin/import), [Quarantaine](/admin/quarantine), [Applications](/admin/apps), [Codes bancaires](/admin/bank-codes) et [Langues de la reconnaissance de texte](/admin/ocr-languages). Ils reçoivent les messages sur les sauvegardes et l’intégrité. Il reste toujours au moins un administrateur actif.

Avec plus d’une personne, seuls les administrateurs créent, modifient et suppriment les **étiquettes, correspondants, types de documents et automatisations** communs\xA0; tout le monde les utilise. Le journal ne montre à chacun que les entrées des documents et espaces qu’il peut lire.

## Groupes

Les groupes facilitent l'organisation des accès quand il y a beaucoup de personnes : dans [Administration › Personnes](/admin/people) › **Groupes**, un administrateur crée un groupe (nom, description), y ajoute ou en retire des personnes et donne au groupe un droit de **lecture** ou d'**écriture** sur des entités. Chaque membre reçoit cet accès ; si quelqu'un a aussi un droit propre, le plus élevé compte. Retirer une personne d'un groupe (ou supprimer le groupe) lui retire l'accès immédiatement – listes, recherche, Demander, compteurs, export et l'agent suivent aussitôt.

- Un **espace personnel** n'est ouvert à un groupe que par son propriétaire : [Paramètres › Général](/settings) › l'espace › *Partager avec un groupe*.
- **Service de connexion en amont :** avec \`DOCS_AUTH_PROXY=external\` (par exemple Authentik), un groupe peut *reprendre ses membres du service de connexion* : qui est dans le groupe du même nom là-bas est membre dans Docs, vérifié à chaque connexion. Avec \`authelia\`, Docs fait foi et écrit les noms des groupes dans le fichier d'utilisateurs d'Authelia (utilisables dans ses règles d'accès).
- **OpenID Connect :** avec \`DOCS_OIDC_ISSUER\`, les groupes peuvent de la même façon reprendre leurs membres de ce service ; les membres du groupe d’administrateurs (\`docs-admins\`) deviennent administrateurs. Les deux sont vérifiés à chaque connexion.
- **Les droits cessent immédiatement :** retirer une personne d'un groupe, un groupe d'un espace ou un membre d'un espace prend effet tout de suite ; *Annuler* rend le droit.
- **Limite avec un service de connexion en amont :** après *Se déconnecter partout* ou une réinitialisation du mot de passe, Docs refuse les sessions du service qu'il a déjà vues. Une session que Docs n'a jamais vue (connecté au service, Docs pas encore ouvert) reste valable jusqu'à son expiration au service (Authelia : \`session.expiration\` et \`inactivity\`).
`,"./fr/reach.md":"# Accessible de l’extérieur\n\n![Accès\xA0: ports et adresses, proxy inverse, service de connexion, Docs, services, services cloud](/help/architecture.png)\n\nPrincipe\xA0: **ouvrir le moins possible.** Chaque port n’est publié que sur l’adresse indiquée pour lui dans `.env`. Docker passe à côté du pare-feu de la machine (les règles ufw ne s’appliquent pas)\xA0: cette adresse est donc la vraie limite – jamais `0.0.0.0` pour l’app.\n\n| Configuration | Ouvert vers Internet | En déplacement |\n|---|---|---|\n| `single.env` | rien | – |\n| `team-lan.env` | rien | VPN |\n| `team-full.env` | 443 dépôt, 25 e-mail | VPN\xA0; dépôt, e-mail |\n| `exposed-caddy.env` | 443 app avec Authelia | partout |\n| `exposed-npm.env` | 443 app avec Authelia | partout |\n\n## Comment les éléments s’assemblent\n\nL’image ci-dessus, de l’extérieur vers l’intérieur :\n\n- **Ports :** chacun a sa propre adresse dans `.env` : 443 (et 80) pour les sites publics du proxy, 8443 pour le site du réseau domestique sur l’adresse LAN, 25 pour le récepteur de mails. Le port propre de l’app (8090) et le port de dépôt (8091) restent sur `127.0.0.1`.\n- **Proxy inverse :** Caddy ou Nginx Proxy Manager reçoit le https et transmet à Docs – pour l’app publique seulement après le oui d’Authelia, avec le secret partagé `DOCS_PROXY_SECRET`.\n- **Docs** sert l’app, l’API, MCP pour les outils d’IA et les envois de l’application de bureau. Le port de dépôt et le récepteur de mails n’ont pas de réseau vers Docs : ils remettent les fichiers par un socket Unix qui n’accepte que les dépôts. Le conteneur de l’agent atteint Docs de la même façon, par son propre socket et avec une clé de courte durée.\n- **À l’intérieur :** le bac à sable, l’antivirus et le lecteur IA sont dans un réseau sans internet ; seul Docs atteint la base de données. Les services hors de votre réseau (fournisseurs d’IA, Microsoft 365, WebDAV, boîtes mail) ne sont utilisés que là où vous les configurez.\n- Chaque réglage est une ligne dans `.env` ; la liste complète se trouve dans `.env.example` et dans le README.\n\n## Sur le réseau domestique (Caddy)\n\nDocs ne connecte qu’en **https**\xA0; en http simple vers le serveur, il répond «\xA0https requis\xA0». Caddy (profil `caddy`) donne au réseau domestique sa propre adresse\xA0:\n\n1. Dans `.env`\xA0: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` et `DOCS_LAN_BIND=` l’adresse de cette machine sur le réseau domestique (`hostname -I`, par exemple `192.168.178.20`).\n2. Dans le DNS du routeur (ou le fichier hosts de chaque appareil)\xA0: `docs.home.arpa` → cette adresse.\n3. Ouvrez `https://docs.home.arpa:8443`. Le certificat vient de l’autorité de certification propre à Caddy\xA0; installez une fois son certificat racine sur chaque appareil. Récupérez-le avec `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`\xA0; Android\xA0: *Paramètres › Sécurité › Installer un certificat › Certificat CA*\xA0; iPhone\xA0: ouvrez le fichier, installez le profil, puis activez-le sous *Général › Informations › Réglages des certificats*\xA0; Windows et macOS\xA0: importez-le comme autorité racine de confiance.\n\nCe site a son propre port (8443), publié uniquement sur l’adresse du réseau local. Il ne se fie pas à l’adresse du client\xA0: derrière Docker rootless, Docker Desktop, Podman ou IPv6, chaque connexion peut sembler venir du réseau domestique.\n\nSeulement sur un réseau en qui vous avez entièrement confiance\xA0: `DOCS_INSECURE_COOKIE=1` permet la connexion en simple `http://<machine>:8090` – mot de passe et session sont alors lisibles en chemin.\n\n## En déplacement avec un VPN\n\nVous configurez le VPN vous-même\xA0; Docs n’a besoin de rien pour cela\xA0:\n\n- **Fritzbox / routeur avec WireGuard\xA0:** dans la Fritzbox «\xA0VPN (WireGuard)\xA0», connectez le téléphone par QR code. Le téléphone peut activer le VPN tout seul dès qu’il n’est plus sur le Wi-Fi de la maison.\n- **Tailscale ou Headscale\xA0:** sur le téléphone et sur la machine Docker. Le site du réseau domestique n’écoute que sur l’adresse locale\xA0: faites annoncer le réseau domestique comme route de sous-réseau par la machine, ou mettez dans `DOCS_LAN_BIND` son adresse Tailscale.\n\nSi Docs est injoignable (VPN désactivé, pas de réseau), l’app s’ouvre quand même et pose la question du VPN. Les numérisations attendent sur l’appareil ; si le dépôt est public (`DOCS_INTAKE_URL`), l’app les tente aussi via votre lien de dépôt personnel, et le bandeau n’annonce qu’elles y arrivent qu’une fois qu’une y est arrivée.\n\n## Seul le dépôt public\n\nLe port de dépôt accepte numérisations et fichiers avec un code personnel et ne montre rien\xA0:\n\n1. Dans `.env`\xA0: profils `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (long, aléatoire), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Dans le DNS\xA0: `in.your-domain.com` → votre adresse publique\xA0; dans le routeur, ports 80 et 443 vers la machine Docker.\n3. Caddy obtient le certificat tout seul. Votre lien personnel se trouve sous [Paramètres › Sources](/settings/sources).\n\nLe port de dépôt lui-même reste sur `127.0.0.1` (`DOCS_INTAKE_BIND`)\xA0; seul Caddy l’atteint. Il n’est jamais derrière le service de connexion – le code personnel est la clé.\n\n## L’app complète sur Internet (Authelia)\n\nSeulement avec un service de connexion devant\xA0: **Authelia** (profil `authelia`) demande le mot de passe **et** un second facteur (app d’authentification ou clé d’accès) avant que quoi que ce soit de Docs soit accessible. À la maison, la carte de connexion de Docs reste – même compte, même mot de passe.\n\n1. Partez de `examples/exposed-caddy.env`\xA0: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, les hôtes `DOCS_APP_HOST` (l’app) et `DOCS_AUTH_HOST` (la page d’Authelia) sous un même domaine `DOCS_AUTH_DOMAIN`, ainsi que `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS des deux hôtes → votre adresse publique\xA0; dans le routeur, ports 80 et 443 vers la machine. Puis `docker compose up -d`\xA0; les clés d’Authelia sont créées toutes seules.\n3. Ouvrez l’adresse de l’app, connectez-vous sur la page d’Authelia comme administrateur et configurez le second facteur. Authelia envoie un code de confirmation\xA0: par e-mail si `DOCS_AUTH_SMTP_*` est défini, sinon dans un fichier – lisez le tout premier sur le serveur avec `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSans service de connexion (`DOCS_FORWARD_AUTH=off`), le site public refuse toute requête. Les tunnels via des services tiers (p. ex. Cloudflare) ne sont pas prévus\xA0: ils cassent le chiffrement.\n\n**Deux choses protègent l’accès :**\n\n- `DOCS_PROXY_SECRET` (à créer avec `openssl rand -hex 32`) : seule l’étape de connexion de Caddy ou de NPM l’envoie à Docs, et Docs n’accepte une personne venant du proxy qu’avec lui. Un hôte proxy sans l’extrait Authelia affiche alors la carte de connexion au lieu de livrer le compte de quelqu’un. Sans ce secret, Docs ne démarre pas dans cette configuration.\n- Un domaine propre à Authelia : `DOCS_AUTH_DOMAIN=docs.example.com` avec le portail sous `auth.docs.example.com`. Chaque site sous le domaine du cookie reçoit le cookie de connexion d’Authelia – donc pas `example.com` si d’autres choses y tournent.\n\n**Durée d’une connexion :** `DOCS_AUTH_INACTIVITY` (par défaut 1h sans requête), `DOCS_AUTH_EXPIRATION` (12h au plus), `DOCS_AUTH_REMEMBER_ME` (3d avec « rester connecté » ; `-1` le désactive). Quand une connexion a expiré, l’app installée va d’elle-même sur la page d’Authelia puis revient à la page où elle était.\n\n**Liens avec leur propre clé :** l’abonnement au calendrier (`/calendar/…`) et les boutons des rappels (`/act/…`) passent Authelia, pour que le calendrier du téléphone puisse récupérer les échéances de l’extérieur. Docs signe ces liens et ils expirent ; qui en détient un peut l’utiliser – renouvelez le lien du calendrier sous [Paramètres › Rappels](/settings/reminders) s’il a fuité. Quelques semaines avant la fin du lien du calendrier, Docs vous le rappelle.\n\n## Les personnes avec Authelia\n\nPersonne ne modifie de fichiers\xA0: Docs gère les personnes et écrit lui-même la liste des utilisateurs d’Authelia.\n\n- **Premier administrateur\xA0:** depuis `.env` au premier démarrage.\n- **Créer, désactiver, nommer administrateur\xA0:** [Administration › Personnes](/admin/people), comme toujours. Désactivé signifie plus aucune connexion, ni sur la carte de connexion ni via Authelia\xA0; les sessions ouvertes se terminent.\n- **Mot de passe\xA0:** un seul mot de passe pour les deux accès. Un changement, ou une réinitialisation par un administrateur (mot de passe à usage unique), vaut pour les deux à la fois.\n- **Second facteur\xA0:** chaque personne le configure sur la page d’Authelia (lien sous [Paramètres › Général](/settings)). Sans e-mail, les administrateurs trouvent les codes sous Administration › Personnes › **Messages de connexion** et les transmettent en personne.\n- **Dans Docs\xA0:** espaces, entités, adhésions, administrateurs. **Chez Authelia\xA0:** le second facteur et la connexion depuis l’extérieur.\n- **Adresse e-mail :** nécessaire pour chacun, car Authelia y envoie les codes du second facteur.\n- **Réinitialisation, désactivation, « Se déconnecter partout » :** Docs met aussi fin aux sessions Authelia qu’il a vues. Limite : Authelia n’indique pas à Docs quand une session s’est connectée ; Docs se fie au moment où il l’a vue pour la première fois. Une session jamais passée par Docs auparavant, et son usage sur d’autres sites du même domaine de cookie, durent jusqu’à ce qu’Authelia les termine – gardez « rester connecté » court.\n- **Autres services\xA0:** Authentik (comme dans la Werkbank) avec `DOCS_AUTH_PROXY=external` et `DOCS_FORWARD_AUTH=authentik` – les personnes sont alors gérées dans Authentik, et Docs reprend chaque personne lors de sa première visite. Un annuaire d’utilisateurs avec interface web comme LLDAP (conteneur à part) peut se trouver derrière Authelia ou Authentik.\n\n## Nginx Proxy Manager\n\nProfil `npm` (modèle `exposed-npm.env`), géré dans le navigateur sur `http://127.0.0.1:81` sur la machine (depuis ailleurs\xA0: `ssh -L 81:127.0.0.1:81 <machine>`). Sa première connexion `admin@example.com` / `changeme` est publiquement connue – changez tout de suite e-mail et mot de passe. Ensuite trois proxy hosts, chacun avec «\xA0Request a new SSL Certificate\xA0», «\xA0Force SSL\xA0» et «\xA0HSTS\xA0», et sous *Advanced* le texte du fichier du dossier `npm/`\xA0:\n\n| Hôte | Transférer vers | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| dépôt | `intake`, 8091 | `intake-advanced.conf` |\n\nLe configurateur de la page d’accueil affiche ces proxy hosts avec vos noms, le texte pour *Advanced* prêt à copier.\n\n`docs-advanced.conf` envoie aussi `DOCS_PROXY_SECRET` (`authelia-init` l’écrit pour NPM à partir du `.env`). Utilisez-le sur chaque hôte proxy vers `docs` qui passe par Authelia ; un hôte sans lui ne peut désigner personne.\n\nNPM sert chaque hôte sur son port public 443\xA0; un hôte pour le réseau domestique y serait donc aussi accessible depuis Internet. À la maison, utilisez l’adresse Authelia, ou prenez Caddy, qui sert le réseau domestique sur un port à part.\n\n## Partager depuis le téléphone\n\nAndroid : l’app installée et l’app de dépôt installée figurent dans le menu de partage (Chrome, Edge, Samsung Internet ; pas Firefox) ; ce qui est partagé attend sur le téléphone jusqu’à ce que Docs ou le port de dépôt soit joignable. iPhone : un raccourci que chaque personne crée une fois avec son propre lien de dépôt – il n’a besoin que du port de dépôt, sans VPN. Pas à pas : [Numériser avec le téléphone et le PC › Partager depuis le téléphone](/help/scan#partager-depuis-le-telephone).\n","./fr/reminders.md":`# Rappels

Sous [Paramètres › Rappels](/settings/reminders), vous choisissez où les rappels vous parviennent\xA0: e-mail, notification sur le téléphone, Telegram, WhatsApp, ntfy, webhook. Il y a aussi un **abonnement de calendrier** pour le téléphone, avec toutes les échéances ouvertes.

- Telegram, WhatsApp, ntfy et les webhooks passent par les serveurs d’autres sociétés\xA0; c’est pourquoi les messages y sont **courts** par défaut (sans titre, montant ni noms).
- Qui reçoit un rappel est indiqué dans son champ **À** (voir ci-dessous) ; chaque personne le reçoit par ses propres canaux, dans la langue où elle utilise Docs (choisie dans Paramètres › Général ; sinon la langue de l'installation, \`DOCS_LANGUAGE\`).
- Une sauvegarde planifiée qui échoue est aussi signalée aux administrateurs par ce biais.
- L’adresse du calendrier est la clé de ces dates : gardez-la pour vous. Elle vaut un an (la page indique jusqu’à quand) ; **Nouvelle adresse du calendrier** en crée une nouvelle à tout moment, et l’ancienne cesse aussitôt de fonctionner.

## Telegram : votre identifiant de chat

Telegram est proposé dès que l’administration a créé un bot (dans Telegram avec [@BotFather](https://t.me/BotFather)) et défini son jeton comme \`DOCS_TELEGRAM_TOKEN\`. L’**identifiant de chat** indique au bot à qui écrire :

1. Ouvrez le bot dans Telegram (l’administration vous donne son nom) et envoyez-lui **/start**. Un bot ne peut écrire qu’aux personnes qui lui ont écrit d’abord.
2. Trouvez votre identifiant de chat, un nombre comme \`123456789\`. L’administration le voit après votre /start dans \`https://api.telegram.org/bot<token>/getUpdates\` (\`"chat":{"id":…}\`). Sinon, un bot comme @userinfobot vous le donne – c’est un autre service, qui apprend donc votre compte Telegram.
3. Saisissez ce nombre dans [Paramètres › Rappels](/settings/reminders) › Telegram et appuyez sur **Tester**.

Pour un groupe : ajoutez le bot au groupe, écrivez-y quelque chose et utilisez l’identifiant du groupe (il commence par un moins, p. ex. \`-100123456789\`).

## Rappels sur un document

Sur chaque document, **Rappeler** programme un rappel pour un jour : avec un court message et le champ **À**. Docs l'envoie ce jour-là à partir de 8 heures. Une réponse à un courrier peut apporter son propre rappel pour le délai.

## À : qui reçoit un rappel

Le champ **À** existe pour les rappels sur un document et pour l'étape « Rappeler » des automatisations.

- **Personnes :** vous et les personnes avec qui vous partagez un espace (administrateurs : tout le monde).
- **Un espace :** soit *tous ceux qui peuvent lire*, soit *seulement ceux qui peuvent écrire*.
- **Un groupe :** ses membres.
- **L'espace du document** (automatisations) : les personnes de l'espace où se trouve le document.
- Vide : la personne qui l'a créé. Les automatisations fournies avec Docs vont, comme avant, à tous ceux qui peuvent écrire dans l'espace.

Docs détermine les destinataires au moment de l'envoi : qui a quitté un groupe ou un espace entre-temps ne reçoit rien, qui l'a rejoint le reçoit. Une personne nommée deux fois (directement et par un groupe) le reçoit une seule fois. Seules les personnes qui peuvent lire le document en sont informées ; une personne sans droit de lecture est refusée dès l'enregistrement. Pour rappeler d'autres personnes, il faut le droit d'écriture dans l'espace du document ; pour se rappeler soi-même, le droit de lecture suffit. Les agents ne font que proposer des rappels.

## Délais et rendez-vous tirés du texte

En plus de l’échéance, Docs lit dans le texte d’un document les **délais de résiliation**, les **délais de recours**, les **dates d’expiration** (pièce d’identité, garantie, fin de contrat) et les **rendez-vous** avec leur heure, par des règles (« valable jusqu’au », « délai de résiliation : avant le », « rendez-vous le … à 10h30 », « dans un délai d’un mois » compté depuis la date du courrier). Ils apparaissent sur la page du document et dans les détails de la pile avec ✓ trouvé ou ? à vérifier.

- **Créer un rappel** crée un rappel quelques jours avant (deux semaines avant un délai de résiliation, un mois avant une expiration, une semaine avant un délai de recours, un jour avant un rendez-vous) pour les personnes de **À** ; il figure alors aussi dans l’abonnement au calendrier. × écarte une entrée ; elle ne revient pas à la relecture du document.
- **Rechercher à nouveau** relit le texte ; **avec l’IA** interroge aussi le modèle de langage (ses trouvailles sont marquées ✦ et le plus souvent à vérifier).
- Documents existants : **Rechercher maintenant** dans [Paramètres › Rappels](/settings/reminders) les parcourt tous en arrière-plan, par règles, et sur demande aussi avec l’IA (une requête par document).
`,"./fr/scan.md":`# Numériser avec le téléphone et le PC

Sous [Numériser](/scan), vous photographiez le papier\xA0; Docs trouve les coins, redresse et recadre. Vous pouvez ajuster le cadre avec la loupe et choisir un filtre (couleur, niveaux de gris, noir et blanc). Plusieurs pages forment un seul PDF. Docs retire les ombres et aplatit les feuilles pliées ou ondulées. Si le bord de la feuille n’est pas net, la page indique **Vérifier les coins** : touchez et déplacez les coins si besoin. Votre photo est toujours conservée. Avec plusieurs pages, **Redresser, suivante** mène à la prochaine page douteuse ; ‹ › les parcourt toutes. Toutes les pages reçoivent le même blanc. Si la feuille est coupée au bord de la photo, ou si la photo est floue ou trop sombre, Docs en demande une autre : **Reprendre la photo** ne remplace que cette page. Vous pouvez aussi la laisser ; ce qui manque reste blanc. **Série** convient à de nombreuses feuilles : tenez l’appareil au-dessus ; Docs déclenche dès qu’une feuille est immobile et nette à l’image et continue en arrière-plan. Toutes les pages forment un document jusqu’à ce que vous touchiez **Document suivant**, qui le classe. Seule une page avec un problème se signale. Pour une feuille pliée, le cadre montre le pli ; les petits points blancs des côtés se déplacent aussi, un double appui en retire un.

- **Prendre une photo** ouvre l’appareil photo du téléphone (dans les vues intégrées, parfois la galerie).
- **Caméra en direct** (sur PC) affiche l’image de la caméra directement dans la page et reste ouverte pour plusieurs pages.
- **Sur le PC\xA0:** faites glisser des photos dans la zone ou utilisez la webcam.
- Sans connexion, les numérisations attendent sur l’appareil et sont envoyées plus tard. Si Docs en refuse une (trop grande, lien plus valable …), elle reste avec son motif sous **Numérisations en attente** sur cette page\xA0: réessayer, enregistrer en PDF ou supprimer.
- Les photos d’origine sont conservées à côté du PDF\xA0; leurs métadonnées (EXIF) seulement si vous le choisissez.

## Code QR d'un ticket de caisse

**Scanner un code QR** sous [Scanner](/scan) lit le code QR d'un ticket de caisse – avec la caméra quand le navigateur le permet, sinon à partir d'une image que vous choisissez.

- **Un lien vers un ticket numérique :** Docs affiche l'adresse (l'hôte) et **Récupérer le ticket**. Seul ce clic récupère le ticket – une requête vers l'extérieur, uniquement en https, jamais vers une adresse de votre propre réseau (pas non plus après une redirection), 20 Mo au plus. Un PDF ou une image arrive sur votre pile comme un envoi (avec le lien comme source) ; une page web devient un PDF si l’administrateur a configuré la conversion PDF (la page elle-même est gardée comme original), sinon elle attend en quarantaine comme tout fichier HTML.
- **Le code TSE d'un ticket allemand** (KassenSichV, imprimé sur les tickets papier) : Docs le lit sans aucune requête : date et heure, montants TTC par taux de TVA, total, espèces ou carte, et les numéros de la TSE. Un ticket scanné ou envoyé avec ce code reçoit la date, le total et le type *Ticket de caisse* comme suggestions trouvées ; une valeur que vous avez saisie reste. La signature du code n'est pas vérifiée.

## Partager depuis le téléphone

### Android

Docs installé (et l’app de dépôt installée) apparaissent dans le menu de partage des autres apps : galerie, gestionnaire de fichiers, app de mail, lecteur PDF. Cela fonctionne dans **Chrome**, **Edge** et **Samsung Internet** : installez l’app dans ce navigateur (*Installer l’application* ou *Ajouter à l’écran d’accueil*) et ouvrez-la une fois avec une connexion. **Firefox pour Android ne le peut pas** – il ne prend pas en charge les applications web comme cible de partage (Web Share Target) ; installez Docs pour cela avec un des autres navigateurs, même si vous utilisez Firefox par ailleurs.

Docs accepte tous les types de fichiers qu’il range : PDF, images (aussi HEIC), fichiers Office et OpenDocument, texte, CSV, mails (\`.eml\`, \`.msg\`), ZIP et fichiers CAO. Les programmes et scripts ne sont pas proposés. Chaque fichier devient un document à part et passe les mêmes contrôles qu’un envoi de fichier (antivirus, bac à sable, quarantaine). Docs lit lui-même le texte des PDF, des images, des courriels et des fichiers Office ; un PDF avec mot de passe attend que vous l’ouvriez une fois (voir [Rechercher, filtrer, demander](/help/documents)).

**App complète (*Partager › Docs*) :**

- Les fichiers partagés sont d’abord gardés sur le téléphone, puis Docs s’ouvre avec une courte boîte de dialogue : **titre** (pour un seul fichier), **étiquettes**, **espace** (par défaut : la pile de votre espace personnel). *Envoyer* envoie avec ces indications, *Envoyer tel quel* sans elles. **Fermer la boîte de dialogue (ou *Plus tard*) n’envoie rien :** le partage reste sous **Numérisations en attente** comme « Partagé – pas encore envoyé », avec *Envoyer* et *Supprimer*.
- **Sans connexion** (VPN coupé, pas de réseau) : le partage attend sous **Numérisations en attente** sur la page [Numériser](/scan) et part dès que Docs est de nouveau joignable. Rien n’est perdu.
- **Déconnecté ou connexion expirée :** le partage attend aussi et part après la connexion – uniquement sous le compte de la dernière personne connectée sur ce téléphone, jamais sous un autre. Si personne n’était connecté, la prochaine personne qui se connecte est interrogée : *Oui, à moi*, *Non, pas à moi* (ils restent pour la personne suivante) ou *Supprimer*.
- **Un texte ou un lien partagé** sans fichier (par exemple via *Partager* du navigateur) devient une **note** : un petit document texte avec le texte et le lien, consultable dans la recherche comme tout document. Le texte qui accompagne des fichiers (par exemple l’objet d’un mail) n’est pas rangé ; donnez plutôt un titre au document dans la boîte de dialogue.

**App de dépôt (*Partager › Docs intake*) :** le lien de dépôt personnel installé est une cible de partage à part – pratique en déplacement quand seul le port de dépôt est ouvert. Une courte boîte de dialogue nomme les fichiers : *Envoyer* les envoie dans votre espace personnel (dès qu’il y a une connexion ; ni étiquettes, ni espace), *Supprimer* les retire du téléphone ; fermer n’envoie rien – ils restent sous **Numérisations en attente**, pas encore envoyés, avec *Envoyer* et *Supprimer*. Un texte partagé y devient aussi une note.

**Sécurité :** seul un partage venant du menu de partage est accepté (pas le formulaire d’un autre site web), et la boîte de dialogue indique l’application d’où viennent les fichiers – ou qu’une application ou une page ne l’a pas dit ; n’envoyez que ce que vous venez de partager vous-même. Les fichiers que Docs n’accepterait pas (un type qu’il ne conserve pas, ou plus gros que sa limite) sont signalés dans la boîte de dialogue et jamais envoyés ; seul *Supprimer* est proposé pour eux. Un partage fait après votre déconnexion reste le vôtre : il n’est jamais proposé à la personne suivante qui se connecte sur ce téléphone.

### iPhone et iPad : votre propre raccourci

Apple n’admet pas les applications web dans le menu de partage (les applications web de Safari ne peuvent pas être une cible de partage). À la place, chaque personne crée une fois un **raccourci** dans l’app *Raccourcis* d’Apple – avec son propre lien de dépôt dedans ; c’est pourquoi il n’existe pas de raccourci tout fait à télécharger. Le lien est la clé de votre pile : ne partagez jamais le raccourci ni le lien.

Les noms des actions sont indiqués en français quand ils sont connus, sinon en anglais entre guillemets ; ils figurent aussi dans la recherche d’actions des *Raccourcis*.

**Ce que le raccourci envoie :** \`POST\` vers votre lien de dépôt \`https://<adresse de dépôt>/i/<votre code>\` (exactement le lien, sans ajout), corps de la requête *Formulaire* (multipart), champ \`files\` de type *Fichier*. Docs répond \`{"accepted": 1, "errors": []}\` ; un fichier non pris figure sous \`errors\` avec \`status\` et \`message\` (\`202\` = retenu en quarantaine, \`409\` = déjà rangé, \`422\` = refusé, par exemple un programme). Par requête au plus 20 fichiers et 100 Mo par fichier (réglable par l’administrateur : \`DOCS_INTAKE_MAX_FILES\`, \`DOCS_MAX_UPLOAD_MB\`), environ 30 requêtes par minute (\`DOCS_INTAKE_PER_MINUTE\`).

1. Dans Docs, ouvrez [Paramètres › Sources](/settings/sources) et copiez votre **lien de dépôt**. S’il n’y a pas de lien, l’administrateur n’a pas rendu public le port de dépôt (\`DOCS_INTAKE_URL\`, voir [Accessible de l’extérieur](/help/reach)).
2. Ouvrez l’app *Raccourcis*, onglet *Raccourcis*, touchez **+** (nouveau raccourci) et nommez-le « Envoyer à Docs ».
3. Touchez le **ⓘ** (détails) en bas et activez **« Afficher dans la feuille de partage »** ("Show in Share Sheet"). En haut, le raccourci commence alors par le bloc d’entrée ("Receive … input from Share Sheet") : touchez les types et ne laissez activés que **Images**, **PDF** et **Fichiers**. Pour le cas sans entrée ("If there's no input"), choisissez "Stop and Respond" (arrêter).
4. Ajoutez l’action **"Text"** et collez-y votre lien de dépôt, par exemple \`https://in.example.com/i/AbCdEf…\`.
5. Ajoutez l’action **"Repeat with Each"** (répéter avec chaque élément) et choisissez **"Shortcut Input"** (l’entrée du raccourci). Chaque fichier partagé part ainsi dans sa propre requête – un fichier ou plusieurs, cela marche pareil.
6. Dans la répétition, ajoutez **« Obtenir le contenu de l’URL »** ("Get Contents of URL") : comme URL, la variable **Text** (de l’étape 4). Touchez la flèche (afficher plus) : **méthode** *POST*, **corps de la requête** ("Request Body") *Formulaire* ("Form"), ajouter un champ › **Fichier** ("File"), clé \`files\`, valeur la variable **"Repeat Item"** (l’élément de la répétition).
7. Facultatif, après la répétition : **"Show Notification"** (afficher une notification) avec la variable **"Repeat Results"** (résultats de la répétition) – elle montre la réponse de Docs pour chaque fichier (\`"accepted":1\` = arrivé).
8. **Essai :** dans l’app *Fichiers*, partagez un petit PDF › *Envoyer à Docs*. La notification montre \`"accepted":1\`, et le document est sur votre [pile](/). La première fois, iOS demande si le raccourci peut joindre votre adresse de dépôt : autorisez-le.

- **Plusieurs fichiers à la fois :** sélectionnez-les, partagez une fois ; la répétition les envoie l’un après l’autre. Plus d’environ 30 fichiers en une minute : certains sont refusés avec « Too many requests » – partagez-les de nouveau une minute plus tard.
- **Sans connexion**, le raccourci échoue (« Obtenir le contenu de l’URL » signale une erreur) et **rien n’attend** – contrairement aux apps, un raccourci n’a pas de file d’attente. Partagez plus tard, ou ouvrez le lien de dépôt dans Safari : l’app de dépôt garde numérisations et fichiers sans réseau et les envoie plus tard.
- **Nouveau lien de dépôt** (sous [Paramètres › Sources](/settings/sources), par exemple parce que l’ancien a été divulgué) : l’ancien lien cesse aussitôt de fonctionner ; remplacez-le dans l’action *Text* du raccourci.
- **Photos :** iOS partage les photos HEIC telles quelles ; Docs les range. Un courrier pris avec l’appareil photo se partage au mieux en PDF (dans l’app *Fichiers* : *Scanner des documents*).

## Scanner central : boîte commune

Un administrateur marque un dossier source comme **boîte commune** dans [Paramètres › Sources](/settings/sources) (par exemple le dossier où écrit le scanner du bureau). Docs lit le **destinataire** dans le bloc d'adresse de chaque lettre et le compare aux personnes et entités connues, ainsi qu'aux graphies apprises auparavant.

- **Sûr** (un seul nom correspond clairement) : le document va directement dans l'espace de cette personne ou entité ; personne d'autre ne le voit.
- **Incertain :** il attend dans la **[boîte commune](/shared-inbox)**. Un clic sur *À …* l'attribue (avec annulation) ; Docs apprend comment ce destinataire est écrit dans le bloc d'adresse (par exemple « Familie S. ») – jamais les lignes de l'expéditeur – et, après deux attributions identiques, y envoie ces lettres de lui-même.
- **Mauvais destinataire :** sur le document, *Mauvais destinataire* le renvoie dans la boîte commune ; de telles lettres y attendent ensuite toujours.
- Qui voit la boîte commune se règle : **administrateurs seulement** (par défaut) ou **tous les membres**. Personne d'autre ne voit jamais ses documents.

## Numérisations par lots : feuilles de séparation

Imprimez la **feuille de séparation** sous [Paramètres › Classement › Papier](/settings/filing) (sept langues ; le code figure des deux côtés) et placez-la entre les documents dans le chargeur du scanner. Avec **Diviser aux feuilles de séparation** sur une source ([Paramètres › Sources](/settings/sources) ; désactivé par défaut, aussi pour les sources existantes), chaque suite de pages entre deux feuilles devient un document – avec l'entrée commune, chacun trouve son propre destinataire. Les feuilles sont retirées ; la numérisation par lots reste comme document source (classé) et est liée aux nouveaux documents. Une étiquette ASN sur la première page d'un document est lue dans son code QR.

- **Feuilles ASN** ([Paramètres › Classement › Papier](/settings/filing)) : des feuilles de séparation qui portent aussi un numéro – placée devant un document, une source avec *Diviser aux feuilles de séparation* activé (ou **Aux feuilles de séparation** dans la boîte de dialogue Pages) le sépare à cet endroit et lui donne cet ASN, sans étiquette à coller. Sans division, le document reçoit le numéro et la feuille y reste comme première(s) page(s). Chaque feuille porte son numéro des deux côtés ; imprimez en recto seul ou en recto verso, le verso vide d’une feuille imprimée d’un seul côté est retiré.
- **Retirer les pages vides** sur une source retire les pages sans texte et à l’image vide (les versos d’une numérisation recto verso) ; la numérisation elle-même reste inchangée comme document source. Une page vide au milieu d’une lettre peut aussi être retirée à la main sous **Pages**.

## Dossier de dépôt personnel

Avec **Dossiers de dépôt personnels** activé (administrateurs, [Paramètres › Sources](/settings/sources)), Docs crée \`/consume/personal/<login>/\` pour chaque personne active. Ce qui y arrive – par exemple depuis un profil de scanner « Scan pour Anna » – va dans l'espace personnel de cette personne ; les sous-dossiers deviennent des étiquettes (\`Steuer/2026/beleg.pdf\` reçoit *Steuer* et *2026*). Votre dossier est indiqué dans [Paramètres › Général](/settings). Les liens dans le dossier sont refusés, le chemin ne peut pas être choisi et le dossier d'une personne désactivée est ignoré.

## Comment Docs lit le destinataire

- Seul le **bloc d'adresse du destinataire** compte : les lignes juste au-dessus de sa ligne de code postal (la fenêtre d'adresse). L'en-tête de l'expéditeur, sa ligne d'adresse de retour et le texte de la lettre ne décident jamais.
- Un nom dans le texte (« votre médecin Bob Meier sera informé ») fait au plus de cette personne une candidate.
- Une façon d'écrire apprise ne décide seule qu'après **deux attributions identiques** ; avant, elle est la première suggestion. *Mauvais destinataire* la désapprend.
- Tout ce qui a été appris figure sous [Paramètres › Appris](/settings/learned) et peut y être supprimé.
- Si **tous les membres** voient la boîte commune, chacun peut y attribuer chaque document à n'importe qui, y compris à soi-même – ne choisissez cela que là où c'est acceptable.
- \`DOCS_CONSUME_DISPLAY\` (par exemple \`\\\\nas\\scan\`) affiche les dossiers de dépôt personnels tels qu'on les connaît sur le réseau.

## Dépôt WebDAV

Un dossier pour les scanners qui ne connaissent que WebDAV, les applications de téléphone et les gestionnaires de fichiers : activez-le sous [Paramètres › Sources](/settings/sources) (*Créer un mot de passe d'application*) ; vous y trouvez l'adresse, votre nom d'utilisateur et le mot de passe d'application.

- **Windows :** Explorateur › Ce PC › *Connecter un lecteur réseau* › l'adresse (\`https://…/dav/\`, https uniquement). Windows copie des fichiers jusqu'à 50 Mo sauf si la limite de son service WebClient est relevée ; Microsoft ne développe plus ce client.
- **macOS :** Finder › Aller › *Se connecter au serveur* (⌘K) › l'adresse. **Linux :** Fichiers › *Autres emplacements* › \`davs://…/dav/\`. **Scanners et applications :** WebDAV avec l'adresse, le nom d'utilisateur et le mot de passe d'application.
- Chaque fichier copié passe par le dépôt normal vers votre espace personnel : vérifié, la quarantaine pour les fichiers suspects, lu ; les sous-dossiers deviennent des étiquettes, ou ce que disent les *Niveaux de dossier* (comme le script de dossier : \`korrespondent,feld:Jahr\`).
- Le dossier ne montre jamais votre archive : seulement les dossiers que vous avez créés et ce que vous avez copié dans les 10 dernières minutes et qui est encore sur la pile. Supprimer un tel fichier envoie le document à la corbeille ; rien ne peut être ouvert ni copié vers l'extérieur.
- **Nouveau mot de passe** met fin à l'ancien aussitôt ; *Désactiver* met fin au dossier. Après 10 mots de passe erronés, une adresse attend 10 minutes.
`,"./fr/security.md":`# Sécurité

## Fichiers venant de l’extérieur

- **Contrôle à l’arrivée :** le contenu doit correspondre au nom du fichier ; les PDF avec JavaScript, actions à l’ouverture, fichiers intégrés ou formulaires qui envoient des données, les fichiers Office avec macros et les archives contenant des programmes vont en quarantaine au lieu d’arriver sur la pile.
- **Bac à sable (facultatif)\xA0:** vérifie et lit chaque fichier venant de l’extérieur dans son propre conteneur, sans Internet, base de données ni stockage. S’il ne répond pas, le fichier va en quarantaine.
- **Pages web (conversion PDF facultative) :** Docs n’ouvre jamais lui-même un fichier HTML dans un navigateur. Avec la conversion (Gotenberg, son propre conteneur sans internet), la page devient un PDF sans JavaScript et sans rien charger de l’extérieur ; le PDF est vérifié comme un nouveau fichier. Sans elle, ou en cas d’échec, la page va en quarantaine.
- **Sans bac à sable :** Docs lit chaque fichier dans un processus enfant à part, avec les limites de mémoire et de temps du bac à sable ; un fichier qui atteint une limite est conservé sans texte, avec une remarque. Sous Windows seulement, Docs lit dans son propre processus.
- **Quarantaine\xA0:** les fichiers qui semblent dangereux ou n’ont pas pu être vérifiés sont mis de côté au lieu d’être classés. Les administrateurs les voient sous [Administration › Quarantaine](/admin/quarantine) avec motif et provenance, et les **libèrent** (ils deviennent un document sur la pile) ou les **rejettent**. Un agent IA peut seulement proposer une libération\xA0; une personne la confirme sous [Tâches](/tasks). Les fichiers de l'ERP n'y apparaissent que comme « fichier de l'ERP » : les administrateurs peuvent les supprimer, seul l'ERP les libère.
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

- Trois grands boutons sous le document : **Classer** reprend les suggestions sûres et classe, **Plus tard** met le document à la fin, **Corbeille** le met à la corbeille. Le document suivant est là aussitôt.
- Chaque décision peut être annulée : **Annuler** dans le message, **Z** ou Ctrl/⌘+Z ; le document revient en haut. **Plus tard** ne change rien au document, donc aucun message ne s’affiche.
- Le classement ne reprend que les valeurs trouvées avec certitude ; les suggestions « à vérifier » restent ouvertes jusqu’à ce que vous les preniez.
- **Dates :** la date du courrier est celle qui suit le lieu (« Paris, le 3 mars 2025 »), qui suit « Date : » ou qui est seule dans l’en-tête – pas une échéance, une période, une date de naissance ni « votre lettre du … ». Les noms de mois sont lus dans les sept langues, les dates chinoises et japonaises aussi. Une date comme 03/04/2025 est lue dans l’ordre de votre pays ([Paramètres › Général](/settings) › Pays : le mois d’abord aux États-Unis, le jour d’abord dans la plupart des pays d’Europe) ; tant qu’aucun pays n’y est choisi, une telle date est marquée « à vérifier ».
- **Balayer sur le téléphone** feuillette la pile et ne décide rien : vers la gauche le document suivant, vers la droite le précédent, et depuis le premier le dernier numérisé. Il n’y a pas d’animation : la carte ne bouge pas sous le doigt et l’écran ne défile pas. La première fois, une courte indication au-dessus des boutons dit quoi faire (× la ferme).
- Au clavier (la carte ou la page a le focus, pas pendant la saisie dans un champ) : **→** ou **↵** classe, **←** plus tard, **Suppr** corbeille, les chiffres **1–9** prennent une suggestion d’étiquette.

## Pourquoi ces suggestions ?

Sous les suggestions, *Pourquoi ces suggestions ?* indique pour chacune son origine : sa **règle de correspondance**, son **nom** dans le texte ou les **mots que Docs a appris** dans cet espace – avec *Afficher*, qui ouvre l’entrée dans [Paramètres › Appris](/settings/learned), où vous pouvez la supprimer. Voir [Ce que Docs a appris](/help/learned).

## Modifier les valeurs et les étiquettes

Un toucher sur une valeur (montant, échéance, type, correspondant …) reprend la suggestion ; un second toucher ou le crayon ✎ l’ouvre pour la modifier. ↵ ou quitter le champ enregistre, Échap annule. Les valeurs modifiées portent « ✎ par vous ». Le nom d’une étiquette ne fait rien au toucher : **×** à côté la retire (avec Annuler), **+ Étiquette** ou le champ *Ajouter une étiquette…* en ajoute une.

**Toujours une tuile :** correspondant, type, date et montant en ont toujours une ; sans suggestion elle est vide et en pointillés (**+ Correspondant**), et un toucher ouvre le champ – correspondant et type proposent ceux qui existent, un nouveau nom est créé. Un montant peut porter sa devise (« 120 CHF »). Au-dessus des tuiles, **Espace** déplace le document vers un autre espace où vous pouvez écrire (affiché seulement s'il y en a plusieurs ; les suggestions sont refaites pour cet espace), et **Objet** lui attribue un objet de son espace – une maison, une voiture – en posant l'étiquette de l'objet (**Aucun objet** la retire). Les deux avec Annuler. Sur un téléphone, tout cela se trouve dans la feuille *Détails*.

## Grand affichage

Un toucher sur la page affiche le document en grand dans l’application, avec toutes les pages et le zoom ; de là, il s’ouvre aussi dans un nouvel onglet ou se télécharge. Sur le téléphone, le bouton en haut à droite de la page alterne entre pleine largeur (la page se déplace alors vers le haut et le bas) et pleine hauteur.

## Pages pivotées et documents semblables

- **La page semble pivotée :** avant de lire un scan, Docs vérifie l'orientation ; s'il est sûr, il lit la page à l'endroit et demande *Pivoter* ou *Laisser* (une ligne sur la carte, les deux avec Annuler). **Pages** (dans les détails) fait pivoter n'importe quelle page à la main ou divise le document – le fichier original n'est jamais modifié.
- **Ressemble à … :** un document qui ressemble à un autre de l'espace (même expéditeur, date et montant, ou texte presque identique) le signale. *Vérifier* l'affiche : ouvrez l'autre, marquez **Pas un doublon** ou mettez celui-ci à la corbeille. Docs ne supprime jamais un doublon de lui-même.
- **Numérisation incomplète :** quand une liasse a été numérisée à nouveau parce qu'il manquait une feuille, Docs compare les pages (leur texte et leurs chiffres, ou l'image de la page sans texte) et le signale sur les deux : « toutes les pages figurent aussi dans …, là-bas en plus la page 3 ». *Supprimer l'incomplète…* montre ce qui est repris dans la complète (étiquettes, type, expéditeur, champs, ASN, note, rappels) et demande où les deux ont des valeurs différentes ; ensuite l'incomplète va à la corbeille, avec Annuler. **Pas incomplète** retire l'indication. Rien ne se fait de soi-même.

## Sur le téléphone et dans les fenêtres étroites

La page remplit le haut de la carte ; en dessous viennent le titre, une ligne avec les valeurs qui y tiennent (correspondant, date, montant, type …), les étiquettes et les étiquettes suggérées en puces, et les trois boutons. Les puces remplissent la largeur – une rangée sur le téléphone, jusqu’à deux dans une fenêtre plus large ; **×** retire une étiquette, un toucher sur une suggestion (**+ Nom**, en pointillés) la prend, les deux avec Annuler ; ce qui ne tient pas est derrière **+N**. Un toucher sur les valeurs (**Détails**), sur **+N** ou sur **+ Étiquette** ouvre tout dans un panneau : toutes les valeurs, toutes les étiquettes, les suggestions d’étiquettes et leur raison. Les titres et noms d’étiquettes longs finissent par « … ».

Les mots inconnus ne sont jamais créés en silence\xA0; les nouvelles étiquettes n’apparaissent que si vous les prenez.

**Largeur de la page sur la carte large :** faites glisser la ligne entre la page et les champs pour élargir ou rétrécir la page (← → quand la ligne a le focus) ; un double-clic rétablit la largeur automatique. Le navigateur la retient.
`,"./fr/start.md":`# Premiers pas

Docs conserve vos papiers et vos fichiers. Tout ce qui est nouveau arrive d’abord sur la **pile**\xA0; vous y vérifiez les suggestions et classez. Vous retrouvez les choses par la **recherche, les étiquettes et les vues** – il n’y a pas de dossiers.

- **Faire entrer\xA0:** le bouton Importer, glisser des fichiers dans la fenêtre, numériser avec le téléphone, un e-mail à votre adresse, une boîte mail, un dossier réseau, ou un import depuis Paperless-ngx ou Papra.
- **Classer\xA0:** sur la [pile](/), appliquez les suggestions (touche ↵) ou corrigez-les.
- **Retrouver\xA0:** recherche en haut – aussi sous forme de question («\xA0Quand se termine l’assurance auto\xA0?\xA0») – ou ouvrez une vue sous [Documents](/documents).
- **Agir\xA0:** [Tâches](/tasks) montre ce qui arrive à échéance (par exemple les factures impayées avec une date d’échéance).
`,"./fr/stats.md":`# Statistiques

La page [Statistiques](/stats) (barre latérale, sur le téléphone sous *Plus*) montre des chiffres et des graphiques de vos archives – uniquement des documents que vous pouvez lire. Chaque tuile, chaque barre et chaque mois ouvre la liste des documents avec exactement ces documents.

## Ce que montre la page

- **Tuiles :** documents de la période, échéance sous 30 (et 90) jours, en retard et encore *unpaid*, la pile avec son plus ancien document, le stockage des originaux.
- **Documents par mois :** par date du document et par jour d’arrivée dans Docs ; par an au-delà de trois ans. Avec la souris ou les flèches, vous voyez les chiffres d’un mois, un clic ou Entrée ouvre ses documents.
- **Par type, correspondants et étiquettes les plus fréquents :** en barres, la plus longue d’abord.
- **Montants par devise :** la somme par mois ou par an, avec les avoirs.
- **Pile :** depuis combien de temps les documents y attendent.
- **Reconnaissance :** combien de fois une suggestion apprise a été reprise plutôt que modifiée (voir [Appris](/help/learned)), et d’où vient le texte – couche de texte, reconnaissance de texte ou reconnaissance par IA.
- **En tableau :** chaque graphique existe aussi en tableau avec des liens, pour les lecteurs d’écran et pour recopier.

## Période et espace

En haut, vous choisissez un **espace** (ou tous) et les **années** de la date du document ; par défaut l’année dernière et l’année en cours, *Toutes les années* prend tout. Avec une période, les documents sans date sont exclus, comme dans le filtre de date de la liste. Pile, échéances, stockage et reconnaissance montrent l’état actuel et ne dépendent que de l’espace.

## Comment on compte

- Une étiquette parente compte aussi les documents des étiquettes en dessous, chaque document une fois – comme le filtre d’étiquettes de la liste.
- Les montants ne sont jamais additionnés entre devises. Un **avoir** compte en négatif, un **rappel de paiement** pas du tout (il répète une facture), comme dans les coûts d’un objet.
- La corbeille et la boîte de réception commune ne comptent pas.
- Pour les très grandes archives, Docs garde les chiffres jusqu’à une minute ; une petite archive est toujours recomptée.

## Plus de couleur

Sous [Paramètres › Général](/settings), réglez **Couleur** sur *Coloré* (par défaut *Discret*, par navigateur) : les types de documents prennent une couleur, les étiquettes teintent leurs puces, les icônes du menu deviennent colorées, tuiles et titres reçoivent une barre de couleur, et sur la pile les valeurs trouvées sont teintées de vert, celles à vérifier de jaune. Les couleurs viennent du jeu de couleurs choisi ; le texte garde sa couleur pour rester bien lisible.
`,"./fr/workflows.md":`# Automatisations et tâches

Les automatisations sont une boîte à outils\xA0: **quand** quelque chose se produit **et** que des conditions sont remplies, **alors** des actions s’exécutent. Configurez-les sous [Paramètres › Automatisations](/settings/workflows). Avec plusieurs personnes, les administrateurs modifient les automatisations communes.

- **Déclencheurs\xA0:** un document arrive, est classé, une étiquette est ajoutée, une date approche, un rythme (chaque jour, chaque semaine, chaque mois), un bouton, une **valeur change** (au choix : étiquettes, type, correspondant, montant, une date, un champ propre… ; réenregistrer les mêmes valeurs n’est pas un changement, et le propre changement d’un flux ne le relance jamais).
- **Conditions :** type, étiquettes, correspondant, montant, échéance, statut, voie d’entrée (*source*), **boîte mail** (le nom de la boîte d’où vient un courriel, p. ex. *Envoyés*), texte et champs propres. À l’*arrivée d’un document*, le type n’est souvent que suggéré – pour « boîte mail est Envoyés et type est facture », prenez *est classé*.
- **Actions\xA0:** ajouter ou retirer des étiquettes, renseigner un champ (par exemple today, today+14, la suggestion), rappeler (avec un champ **À** : personnes, un espace, un groupe ou l'espace du document, voir [Rappels](/help/reminders)), noter dans le journal.
- Les **boutons** (par exemple «\xA0Payé\xA0») apparaissent sur chaque document auquel leurs conditions s’appliquent – aussi sous forme de lien dans les rappels.
- Modèles d’origine\xA0: *Reconnaître une facture, Rappeler avant l’échéance, Payé*\xA0; désactivés\xA0: *Documents non traités* et *Détruire le papier*.
- **Appliquer aux documents existants** (sur un flux enregistré) exécute ses actions sur les documents déjà présents qui remplissent ses conditions : d’abord un aperçu, puis un lot que l’on peut annuler ; aucun message n’est envoyé pour les anciens documents, une étape de rappel pose seulement son étiquette de tâche.
`,"./it/ai.md":`# IA e agente (abbonamento)

In [Amministrazione › IA](/admin/ai) scegli un servizio per ogni compito: **suggerimenti, domande, risposte alle lettere, riconoscimento del testo, ricerca semantica**.

- Locale (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio tuo.
- **Agente (abbonamento):** Claude Code, Codex o OpenCode con il tuo abbonamento invece di una chiave API. Installa e accedi direttamente dalle impostazioni (terminale con un link cliccabile). L'agente non ha né shell né file; con gli strumenti di Docs agisce come la persona che chiede e vede solo ciò che lei può vedere. Eliminare, spostare, condividere, cambiare i diritti e gli altri strumenti la cui descrizione dice «recorded as a proposal» diventano proposte che una persona conferma; le altre modifiche – campi, testo e tag di un documento, oggetti e i loro costi – vengono eseguite direttamente; gli strumenti solo per persone vengono rifiutati. Un abbonamento è personale.
- **Cosa può fare l'agente e cosa no:** può rispondere, leggere immagini delle pagine per il riconoscimento del testo e, con gli strumenti di Docs attivi, cercare, leggere e modificare in Docs come la persona che chiede (alcune modifiche solo come proposte, vedi sopra). Non può eseguire comandi, leggere, scrivere o modificare file, consultare il web o cercarvi, né avviare propri sottoagenti. Claude Code lo riceve per ogni sessione; per Codex e OpenCode Docs scrive impostazioni fisse nella loro cartella home prima di ogni avvio (le modifiche lì vengono sovrascritte), tiene Codex in sola lettura e rifiuta ogni richiesta di autorizzazione che non riguardi gli strumenti di Docs. Nel container dell'agente Codex ha inoltre un file di criteri protetto che consente solo la modalità di sola lettura. Codex mostra ancora al modello il suo strumento per modificare i file, ma ogni modifica richiede un'autorizzazione, che Docs rifiuta. Dove Docs non può confermare la limitazione (una versione non verificata, uno strumento ancora offerto, un comando agente proprio), Amministrazione › IA mostra un avviso.
- **Un proprio container:** con Compose l'agente gira nel container \`agent\` (aggiungi il profilo \`agent\` a \`COMPOSE_PROFILES\`), senza i dati, il database e il \`.env\` di Docs. Docs vi avvia solo i comandi previsti (esegui, installa, accedi, esci, stato); con gli strumenti di Docs attivi, l'agente li raggiunge solo con un token di breve durata. Senza Compose (per provare, Windows) gira nel processo di Docs, accanto ai suoi dati: la pagina delle impostazioni lo indica.
- I servizi fuori dalla tua rete funzionano solo dopo che hai confermato che il contenuto dei documenti va lì.

## Strumenti di IA su questo computer (app desktop)

Il Docs proprio dell’app desktop non porta modelli di IA: si sceglie tra i fornitori esterni, un servizio proprio (un Ollama o LM Studio che fai girare tu, come *servizio proprio*) e gli agenti del tuo abbonamento – i servizi Compose lì non sono offerti.

Con l’[app desktop](/help/desktop) nella modalità *Solo questo computer*, gli strumenti di IA locali raggiungono Docs tramite MCP su \`http://127.0.0.1:<porta>/mcp\` con una chiave. L’app mostra indirizzo, chiave e impostazioni pronte per Claude Code (\`claude mcp add …\`), Claude Desktop e altri client MCP in *Questo computer › Collegare strumenti di IA*; **Rinnova token** esclude la vecchia chiave. Questa chiave vale **solo per gli strumenti di IA (MCP)** e agisce come primo amministratore (nell’app: tu) con gli stessi diritti. Gli strumenti solo per persone (password e accesso, dispositivi, importazioni e ripristini, impostazioni come IA, ricezione della posta e controllo di integrità) vengono rifiutati. Eliminare, spostare, unire, condividere, cambiare i diritti e gli altri strumenti la cui descrizione dice «recorded as a proposal» diventano proposte che confermi in Docs; ogni altra modifica – campi, testo e tag di un documento, nuovi tag e nomi, oggetti e i loro costi – viene eseguita direttamente. Su un server Docs accetta una chiave così anche quando un amministratore imposta \`DOCS_AI_TOKEN\` (almeno 20 caratteri). Non apre nient’altro di Docs (l’app ha una propria chiave per la finestra e i caricamenti). Custodiscila come una password.

Gli agenti del tuo abbonamento (Claude Code, Codex, OpenCode) in questa modalità girano dentro Docs e richiedono **Node.js** sul computer; l’app non lo include. Se manca, [Amministrazione › IA](/admin/ai) lo segnala – installalo da [nodejs.org](https://nodejs.org/).

## Tutto tramite API e MCP

Ogni funzione di Docs è raggiungibile tramite l'API (REST, \`/api/v1\`, descritta in \`/docs\`) e tramite MCP (\`/mcp\`), con gli stessi permessi dell'app. Gli strumenti di IA agiscono come la persona per cui lavorano; eliminare e le modifiche che riguardano permessi o altre persone restano proposte. Solo poche rotte non possono essere funzioni a sé (l'accesso con il cookie del browser, download e caricamenti di file come flusso, la porta di consegna); il README le elenca.

## Skill per agenti IA

Docs include uno skill che insegna agli agenti IA a lavorare correttamente con Docs: cosa possono fare e cosa diventa una proposta, come cercare, come classificare i documenti senza insegnare a Docs regole sbagliate, i costi degli oggetti, i file bancari – e a non sommare mai importi in valute diverse. I client MCP lo ricevono da Docs stesso: come risorse \`docs://skill/…\`, come prompt \`docs_skill\` (un comando slash in molti client) o con lo strumento \`agent_skill\`; l’agente del tuo abbonamento lo ha già. Per Claude o Claude Code, scaricalo in [Amministrazione › IA](/admin/ai) (*Scarica skill*) e aggiungi lo ZIP come skill.

## IA sul documento

- **Chiedi:** su un documento, **Chiedi** apre una conversazione con l’IA su di esso; nell’elenco dei documenti seleziona fino a 20 documenti e scegli **Domande su questi documenti**. Le domande successive mantengono il contesto. La risposta cita i passi che usa come [1], [2] (con la pagina quando Docs la conosce); un clic apre il documento. Al modello vanno solo i documenti che puoi leggere; i documenti lunghi vengono ridotti ai passi più adatti alla domanda (la risposta lo dice). La conversazione resta nella tua scheda del browser, Docs non ne conserva nulla.
- **Campi personalizzati:** in [Impostazioni › Archiviazione](/settings/filing) › Campi personalizzati, spunta **L’IA può proporre** su un campo e aggiungi, se vuoi, un’indicazione su cosa cercare. Alla lettura di un documento l’IA propone valori per i campi vuoti del suo spazio, controllati secondo il tipo (una scelta deve essere una delle sue opzioni, una data una data). Compaiono come proposte ✦ sotto il campo: un clic ne accetta una. Un valore impostato da te, da un workflow, da un nome di cartella o da un marcatore di mail non viene mai sostituito. **Proponi campi** sul documento, o come azione in blocco per molti documenti, chiede di nuovo; i valori impostati su altri documenti dello spazio fanno da esempio, così una correzione insegna alla proposta successiva.
- **Scadenze:** vedi [Promemoria](/help/reminders); lì, **con IA** interroga anche il modello.
- **Indicazioni per l’IA:** in [Impostazioni › Archiviazione](/settings/filing) › Indicazioni IA, brevi testi per spazio e/o tipo di documento, ad es. «Le fatture di Stadtwerke X sono sempre elettricità». Entrano in ogni richiesta su un tale documento (proposte, campi, scadenze, domande). Con più persone le cambiano solo gli amministratori; gli agenti possono solo proporre una modifica. Fanno parte del backup.
- Valgono le regole di sempre: un servizio fuori dalla tua rete riceve documenti solo dopo la conferma in [Amministrazione › IA](/admin/ai), e un agente agisce con i diritti della persona che chiede.
`,"./it/apps.md":`# App

Altre app della suite archiviano i loro file in Docs – soprattutto MiniERP (fatture, bolle di consegna, i documenti di articoli e progetti), ma anche Vereinsheim o un'app per affitti. L'app tiene un riferimento e un'anteprima, Docs conserva il file (versioni, controllo di sicurezza, testo, conservazione). Ogni app si collega allo stesso modo e resta proprietaria dei suoi record.

## Token di servizio

- Un'app raggiunge Docs con un proprio **token di servizio**. Agisce come l'app, non come una persona: raggiunge solo i documenti di quell'app e nessuno dei tuoi, e non può modificare persone, impostazioni o permessi.
- Gli amministratori ne creano uno in [Amministrazione › App](/admin/apps): app (ad esempio \`erp\` o \`vereinsheim\`) e un'etichetta. Il token viene mostrato **una sola volta**; dallo all'app (ad esempio nel suo \`.env\`). Docs ne conserva solo un'impronta.
- **Revoca** lo disattiva subito. Un token può anche venire dall'ambiente del server (\`DOCS_APP_TOKENS\`); la pagina mostra quali app ne hanno uno, mai il token. I nomi \`docs\` e \`system\` sono riservati.

## Collegare un'app

- Chi può leggere i documenti di un'app lo decide l'app. Docs glielo chiede tramite il suo **collegamento**: l'indirizzo dell'app e un token per il permesso di lettura che l'app dà per Docs. Docs manda a ogni app solo il suo token e le chiede solo dei suoi documenti.
- **L'app registra da sé il suo collegamento**, con il suo token di servizio: invia a Docs il suo indirizzo e il token (\`POST /api/v1/apps/links\`), e gli amministratori vengono avvisati. Così nessun amministratore di Docs può indirizzare il collegamento di un'app verso un proprio server. Il token viene salvato cifrato e non viene più mostrato; un nuovo indirizzo richiede di nuovo il token. Solo se il server imposta \`DOCS_APP_LINKS_ADMIN=1\` gli amministratori possono impostare collegamenti da sé in [Amministrazione › App](/admin/apps).
- Il server può impostarlo anche nel suo ambiente: \`DOCS_APP_ERP_URL\` e \`DOCS_APP_ERP_CAN_READ_TOKEN\` per l'app \`erp\`, allo stesso modo con il nome dell'app in maiuscolo per qualsiasi altra (\`DOCS_APP_VEREINSHEIM_URL\` …). Un collegamento così viene mostrato nella pagina ma si modifica solo sul server.
- **Prova** sulla scheda di un'app le chiede di un record inventato e dice se ha risposto come concordato, ha rifiutato il token o non è raggiungibile.
- **Rimuovi collegamento** smette subito di chiedere all'app: nessuno vede i suoi documenti in Docs finché il collegamento non viene reimpostato.
- Con un collegamento all'ERP, Docs è il servizio file dell'ERP: la posta arriva tramite l'ERP e Docs non scarica più le proprie caselle. Impostare un tale collegamento nella pagina chiede prima conferma e indica il numero di caselle; rimuovendolo vengono scaricate di nuovo. I collegamenti di altre app non toccano la posta di Docs.
- Persone, gruppi e accesso non vengono condivisi tramite Docs: un servizio di accesso comune (come Authentik) dà a ciascuno un account per tutte le app, e ogni app mantiene i propri permessi.

## Chi vede i documenti di un'app

- L'app possiede i suoi record, quindi Docs non vi salva permessi. Quando apri in Docs un documento di un'app, **Docs chiede all'app** se puoi leggere quel record; senza risposta entro tre secondi la risposta è no. Se l'app non risponde, Docs non le chiede di nuovo per cinque secondi – alle altre app chiede come sempre. Per il resto nessuno può condividere lo spazio di un'app con persone o gruppi, nemmeno gli amministratori; l'unica eccezione è il punto seguente.
- Un'app può permettere a Docs di concedere **la lettura tramite gruppi** (Vereinsheim lo fa, l'ERP no). Un amministratore apre allora i documenti di quell'app a un gruppo in [Amministrazione › Persone](/admin/people): i suoi membri leggono **tutti** i documenti dell'app direttamente in Docs, senza che l'app venga interpellata, e li trovano a sinistra sotto «Documenti: …». Nessuno ha questo permesso in partenza, nemmeno gli amministratori; non consente modifiche né eliminazioni. Se revocato, termina subito.
- Un documento di un'app in Docs è **di sola lettura**: viene modificato ed eliminato nell'app. Workflow, modifiche a molti documenti e agenti IA lo lasciano stare.
- I documenti delle app non sono nella tua pila né nei tuoi elenchi; li apri dall'app. Agenti e client API li trovano con il filtro elenco \`owner_app\` (ad esempio \`owner_app=erp\`) – con i tuoi permessi, e solo quelli che l'app ti lascia leggere.
- Senza collegamento (indirizzo e token) nessuno vede i documenti di un'app in Docs, nemmeno gli amministratori, se non tramite un gruppo come sopra.
- Senza accesso (\`DOCS_AUTH=none\`) Docs non chiede mai a un'app: i permessi di un account dell'app non devono andare a chiunque raggiunga Docs. Allora solo l'app stessa legge i suoi documenti; [Amministrazione › App](/admin/apps) lo segnala.
- Un documento che l'app ha eliminato sparisce anche per te in Docs, cestino compreso; solo l'app può recuperarlo.
- Etichette, corrispondenti e tipi che un'app imposta sono dati anagrafici comuni: tutti vedono i loro nomi, anche se sono solo su documenti dell'app (i numeri contano solo ciò che puoi leggere). I termini riservati non vanno nelle etichette di un'app.

## Prima il file, poi il riferimento

- L'app archivia prima il file in Docs e poi il suo record. Quando il suo passaggio è riuscito, **conferma** il file in Docs.
- Un file che l'app non conferma entro 24 ore (\`DOCS_APP_BIND_HOURS\`, uguale per tutte le app) finisce nel cestino, così non resta nulla a metà. Una conferma tardiva lo riporta indietro; un file che l'app ha eliminato da sé resta nel cestino.
- Le nuove versioni di un file si aggiungono allo stesso documento; le versioni precedenti restano invariate.
- I file trattenuti dal controllo vanno in [quarantena](/admin/quarantine). Gli amministratori vi vedono i file di un'app solo come «file dell'app» (ad esempio «file dell'ERP»), senza nome né riferimento, e possono scartarli ma mai rilasciarli: decide l'app con il suo token, con una motivazione che resta nella cronologia.
- Quando il controllo di integrità trova mancante o modificato il file di un documento di un'app, il suo rapporto nomina solo il documento dell'app (ad esempio «documento ERP») con l'id e il tipo di record (ad esempio \`purchase_doc\`), mai il titolo. Lo stesso vale quando si controlla un backup.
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

Tutto si trova in [Amministrazione › Backup](/admin/backup) (amministratori).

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

## Cifratura dei file

Docs può conservare i suoi file cifrati sul disco: originali, anteprime, copie e quarantena. Tutto funziona come prima. Nelle nuove installazioni è attiva; in una esistente la attiva qui un amministratore. I file presenti vengono convertiti in background e restano leggibili; disattivandola vengono decifrati di nuovo.

- **La chiave** è \`files.key\` nella cartella dei dati, oppure \`DOCS_FILES_KEY\` in \`.env\`. **Conservane una copia altrove: senza di essa i file sono persi.** I backup non ne hanno bisogno.
- **Non cifrati:** testi, titoli e indice di ricerca nel database, i backup, la cartella di esportazione e i file in attesa nelle cartelle sorvegliate.
- **Protegge** la cartella dei file su un NAS o un altro disco, e le sue copie, finché la chiave non è accanto. Contro il furto del computer protegge solo un disco cifrato.
- **Senza Docs**, lo script \`tools/docs-decrypt.py\` legge i file con la chiave.

## Cartella di esportazione

![La cartella di esportazione in Amministrazione › Backup](/help/export-folder.png)

Oltre ai backup, Docs può tenere aggiornata da sé una **cartella di esportazione** (Amministrazione › Backup › Cartella di esportazione): gli originali bit per bit (di ogni documento la versione più recente: un modulo compilato così come compilato), nominati secondo uno schema come \`{space}/{year}/{date}_{title}\`, un \`index.html\` per cercarli offline in qualsiasi browser, \`index.csv\` e \`docs.json\`. A scelta, copie in \`archive/\`: i documenti con pagine ruotate come mostrati, oppure un **PDF ricercabile** di ogni documento – ruotato come mostrato, con un livello di testo invisibile sulle pagine scansionate (le immagini delle pagine restano come sono). Si aggiorna ogni pochi minuti, se qualcosa è cambiato, e scrive solo ciò che è cambiato; i documenti spostati nel cestino o uniti a un altro ne escono, i file che vi metti tu restano (tranne \`index.html\`, \`index.csv\` e \`docs.json\`, che scrive Docs). Contiene i documenti di tutti gli spazi: condividila solo con persone che possono vedere tutto. Non è un backup: niente cestino, niente versioni precedenti, niente ripristino. La cartella la stabilisce chi gestisce Docs (\`DOCS_EXPORT_DIR\`, in Compose \`./export\`).

## Ripristino

- **Nell'app:** "Ripristina" accanto a un set riporta ogni documento che qui manca – con gli stessi id, tag, testo e stato del cestino. Nulla viene sovrascritto o rimosso. Ciò che un’installazione appena avviata ha già (tag, tipi di documento e tipi di oggetto integrati, il primo amministratore) viene abbinato per nome invece di essere duplicato; le righe che non si possono ripristinare vengono elencate dopo il ripristino.
- **Tornare completamente a uno stato** (sostituire tutto): ferma Docs, svuota il volume dei dati, poi \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`. Con SQLite viene usata la copia del database; con PostgreSQL tutto viene ricostruito da \`docs.json\`. Per un set differenziale indica il set differenziale; il suo set completo deve trovarsi accanto.
- **Altrove:** \`docs.json\` e \`SPEC.md\` descrivono tutto ciò che serve a un altro programma (o a un'IA) per prendere in carico i documenti.

## Cos'altro contiene un set

Oltre ai documenti, un set contiene ciò che Docs ha appreso ([Impostazioni › Appreso](/settings/learned): parole dei suggerimenti per spazio, destinatari della posta comune, categorie di costo degli oggetti) e gli elenchi della posta in arrivo; dopo un ripristino suggerimenti e posta comune funzionano come prima. Accessi, chiavi di agente e dispositivo, link di consegna, feed del calendario e indirizzi mail segreti non vengono mai ripristinati come validi: tutti accedono di nuovo e creano nuovi link. Il set è completo anche senza la copia del database (PostgreSQL): ogni tabella è in \`data/\`, le persone accedono con la propria password. Le password salvate di caselle, fonti e IA restano cifrate con la chiave dell'installazione, che non è nel set – conservala a parte; senza di essa vanno reinserite. I documenti aperti con password tornano con la loro copia sbloccata (nessuna password necessaria); le password PDF ricordate sono nel set solo cifrate e, dopo un ripristino su un’altra macchina, funzionano solo con la stessa chiave di installazione. Le pagine web e i file Office tornano con il PDF che la conversione ne ha fatto; dopo un ripristino la conversione non serve.

## Contratti e conti rimossi

Contratti e conti sono usciti da Docs (appartengono all'ERP). Al primo avvio dopo questo aggiornamento Docs ha scritto tutti i contratti, valori, conti, movimenti, collegamenti di pagamento e file di bonifico in \`removed-contracts-accounts-<data>.json\` nella sua cartella dati e li ha rimossi dal database; i file degli estratti conto sono rimasti documenti. Ogni set di backup creato da allora contiene quel file in \`removed/\`, così che MiniERP o un altro programma possa riprendere i dati. Un ripristino rimette il file nella cartella dati, così i set successivi lo contengono ancora; un set precedente all’aggiornamento non importa i suoi contratti e conti, ma ne scrive le righe in un file del genere e lo segnala.

## Aggiornamenti

Prima che un aggiornamento modifichi il database, Docs crea da solo un backup (\`…_before-update-<da>-to-<a>\`); un’installazione nuova e vuota non ne ha bisogno. Se questo backup fallisce – disco pieno, una cartella in cui Docs non può scrivere –, Docs non si avvia e ne indica il motivo nel registro; un amministratore libera spazio o ripara la cartella (oppure, solo con un proprio backup, avvia una volta con \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\`). Questa pagina mostra l’ultimo aggiornamento e il suo backup. I vecchi nomi delle impostazioni in \`.env\` continuano a valere con un avviso nel registro. Dopo un aggiornamento ognuno vede una volta le **Novità**.
`,"./it/desktop.md":`# App desktop

L’app desktop per **Windows, Linux e macOS** mostra Docs in una finestra propria e aggiunge ciò che un browser non può fare: **cartelle sorvegliate**, **Invia a › Docs**, lo **scanner** e un’icona nell’**area di notifica**. Funziona in una di due modalità, scelta al primo avvio:

- **Collegarsi a un server Docs:** Docs gira su un server, un NAS o nella tua azienda; l’app è un client. Sceglila se Docs è già installato da qualche parte o lo usano più persone.
- **Solo questo computer:** l’app avvia il proprio Docs in background – niente server, niente Docker, nessun accesso. I documenti restano nella tua cartella utente. Sceglila per provare Docs o se solo tu lo usi su questo PC. Vedi [Passare a un server](/help/desktop#passare-a-un-server).

![Le due modalità dell’app desktop: collegata a un server Docs o solo questo computer](/help/desktop-modes.png)

## Profili

Ogni account del computer ha le proprie impostazioni. Se più persone condividono un account, aggiungete un **profilo** per persona: ciascuno con il proprio indirizzo di Docs, il proprio collegamento e le proprie cartelle sorvegliate. I profili si cambiano nella finestra e nell’area di notifica; un file della cartella di un profilo va solo nel Docs di quella persona.

I profili tengono separati accessi e cartelle, ma **non sono un confine di sicurezza**: chi usa questo account del computer può aprire ogni profilo; dove conta, dai a ogni persona il proprio account. Su macOS 14 e successivi ogni profilo ha il proprio archivio del browser; sui macOS precedenti tutti ne condividono uno, quindi cambiando profilo l’altro viene disconnesso nella sua finestra. **Rimuovere un profilo** elimina i suoi file ancora in attesa nell’app (Invia a, scansioni non ancora inviate) e il suo accesso nella finestra, e chiude la sua chiave in Docs – più tardi, appena Docs è raggiungibile, se ora non è possibile.

## Collegare

Per un profilo server l’app apre Docs; accedi come al solito. Docs chiede allora **Collegare l’app desktop?** e mostra un codice – l’app mostra lo stesso. Dopo **Collega** l’app riceve una chiave propria: può **solo mettere file nel tuo spazio personale** e chiedere quali dei suoi file Docs ha già, nient’altro (non cerca; legge solo se consenti *Archivio come unità*, vedi sotto). In [Impostazioni](/settings) › *App desktop* vedi le app collegate e ne rimuovi una con **Scollega**; anche *Esci ovunque* e il ripristino della password le terminano. La chiave è conservata nel portachiavi del sistema.

Con un servizio di accesso davanti (Authelia) solo i percorsi di caricamento dell’app lo attraversano; Docs controlla la chiave da sé. Con Authentik aggiungi \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\` e \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` ai percorsi senza autenticazione.

Una chiave non usata per un anno scade da sola; ogni caricamento la rinnova. Gli amministratori vedono lì le app desktop di ogni persona e possono scollegarne qualsiasi. Ricollegare un profilo chiude la sua vecchia chiave. Un indirizzo con \`http://\` fuori da questo computer e dalla rete di casa viene accettato solo dopo un chiaro avviso: documenti e chiave attraverserebbero la rete senza cifratura – usa \`https://\`.

## Cartelle sorvegliate

Un profilo sorveglia quante cartelle vuoi; propone \`Documenti/Docs/<nome>\`, **Aggiungi cartella…** ne aggiunge altre. I nuovi file al loro interno vanno in Docs. Ogni cartella ha le proprie **impostazioni**: etichette per ogni file, un corrispondente, un tipo di documento, campi personalizzati (\`Nome=Valore\`) e i **livelli delle sottocartelle** – vuoto, ogni nome di sottocartella diventa un’etichetta; altrimenti come nello script delle cartelle, ad es. \`korrespondent,feld:Jahr\` fa di \`Stadtwerke/2026/fattura.pdf\` un documento del corrispondente *Stadtwerke* con il campo *Jahr* = 2026.

- **Lascia i file dove sono** (predefinito per una nuova cartella): l’app ricorda il checksum (SHA-256) di ogni file. Un file rinominato o copiato non viene inviato di nuovo; uno modificato sul posto diventa una **nuova versione** del suo documento (etichette e valori restano).
- **Sposta in una sottocartella:** un file inviato va in **Gesendet** (o *Inviato*, nella lingua di quel momento), con le sue sottocartelle; i file rifiutati vanno in **Docs-abgelehnt**. Una cartella di una versione precedente dell’app continua così.
- **Elimina:** un file inviato viene eliminato; i file rifiutati vanno in **Docs-abgelehnt**.

**Escludi** accetta modelli, uno per riga: \`*\` e \`?\` all’interno di un nome, \`**\` attraverso le cartelle; senza \`/\` un modello vale per i nomi di file e cartelle (\`Thumbs.db\`, \`Bozze\`), con \`/\` per il percorso nella cartella (\`Archivio/*.pdf\`). Una nuova cartella parte con \`*.tmp\`, \`~$*\`, \`Thumbs.db\`, \`desktop.ini\`, \`.DS_Store\`, \`*.bak\` e \`*.lnk\`; i download parziali e i nomi che iniziano con un punto vengono sempre saltati.

Un file ancora in scrittura viene preso solo quando smette di cambiare. **Offline** i file semplicemente aspettano e vengono caricati più tardi. L’area di notifica mette in pausa tutte le cartelle sorvegliate, le impostazioni di una cartella la disattivano da sola. Ogni cartella mostra quando è stata controllata l’ultima volta, l’ultimo file inviato e cosa non è andato; **Controlla ora** guarda subito, anche durante la pausa dopo che Docs non ha risposto.

Prima di inviare, l’app chiede a Docs quali dei nuovi file ha già – solo tra i documenti che puoi vedere, solo per checksum – e li salta. Solo Docs stesso sposta un file in **Docs-abgelehnt** (un tipo che non accetta, troppo grande); un errore di un proxy davanti o un indirizzo sbagliato lascia il file in attesa. Un file che non si può leggere (aperto da un altro programma) viene saltato e mostrato, gli altri proseguono. Un file cambiato durante l’invio resta e viene ricaricato appena è stabile; un file che Docs ha già non viene mai inviato due volte.

## Invia a e Apri con

- **Windows:** clic destro sui file › **Invia a › Docs**, oppure *Apri con › Docs*.
- **Linux:** *Apri con › Docs* nel file manager.
- **Riga di comando:** \`docs-desktop --send file1.pdf file2.jpg\`.

I file vanno al profilo contrassegnato *usato per «Invia a» e lo scanner*; gli originali restano dove sono.

## Scanner

- **Windows:** WIA – gli scanner di quasi tutti i produttori. Scegli lo scanner e scansiona una o più pagine (anche dall’alimentatore); diventano **un solo PDF**. TWAIN non è offerto: WIA copre gli stessi dispositivi.
- **Linux, macOS:** con il programma \`scanimage\` (pacchetto *sane-utils*, su macOS *sane-backends* da Homebrew) una pagina per clic. Senza di esso la scansione è disattivata.

I PDF esistenti non vengono mai modificati; una scansione diventa un nuovo PDF senza ricomprimere le immagini.

## Archivio come unità

In *Profili*, **Mostra l’archivio come unità** mostra ciò che puoi leggere in Docs come cartelle in Esplora file (Windows) o nel file manager (Linux): **Etichette**, **Corrispondenti**, **Tipi**, **Anni**. Una cartella di etichetta contiene i suoi documenti e, come sottocartelle, le etichette sotto di essa e quelle che i suoi documenti portano in più – *Etichette › A › B* contiene i documenti con A e B, e così via fino al singolo documento. Un file si chiama \`<data> <titolo>.<estensione>\`; pagine web e file Office arrivano come il loro PDF, tutto il resto come originale.

- **Prima consentirlo:** l’app legge solo dopo che lo consenti in Docs in [Impostazioni](/settings) › *App desktop* › **Archivio come unità** (l’app apre quella pagina con **Consenti in Docs**). Lì puoi revocarlo in qualsiasi momento; il caricamento continua. L’unità mostra esattamente ciò che puoi leggere in Docs.
- **Windows:** l’unità compare come **Docs (<profilo>)** nel riquadro di spostamento di Esplora file, come OneDrive. Un file viene caricato solo quando lo apri (*solo online*); *Mantieni sempre su questo dispositivo* e *Libera spazio* funzionano come al solito.
- **Linux:** l’unità viene montata con FUSE in \`~/Docs (<profilo>)\` (modificabile); un utente normale ha bisogno di \`fusermount3\` (pacchetto *fuse3*).
- **Sola lettura:** eliminare, rinominare e spostare vengono rifiutati – fallo in Docs; l’app dice perché. I file messi nella cartella **Eingang** in alto vengono caricati come quelli della cartella sorvegliata e poi la lasciano; su Windows un file messo altrove viene spostato in *Eingang*.
- Le modifiche in Docs compaiono dopo pochi secondi (*Cerca modifiche ogni … secondi*, 30 di default, e quando una finestra dell’app riceve il focus). macOS non è ancora supportato: servono un File Provider e un account sviluppatore Apple.

## Solo questo computer

Docs gira su \`http://127.0.0.1:<porta>\` e risponde solo a questo computer. Gli altri account e programmi del computer non ottengono nulla senza la chiave che l’app conserva nel tuo portachiavi.

- **Porta locale:** 8765 per impostazione predefinita (o la successiva libera). Si cambia nell’app in *Questo computer*; se la porta è occupata all’avvio, l’app lo dice e ne propone una libera.
- **Riconoscimento del testo:** tedesco e inglese arrivano con l’app su Windows; altre lingue in [Amministrazione](/admin/ocr-languages) › *Lingue del riconoscimento del testo*. Su Linux e macOS installa Tesseract (\`tesseract-ocr\`, \`tesseract-ocr-deu\`; macOS: \`brew install tesseract tesseract-lang\`).
- **IA:** l’app non porta modelli di IA. Suggerimenti, domande, riconoscimento del testo con IA delle scansioni difficili e ricerca semantica usano un fornitore che scegli in [Amministrazione › IA](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio proprio (ad esempio un Ollama o LM Studio che fai girare tu) – oppure gli agenti del tuo abbonamento. Il contenuto dei documenti va a un servizio esterno solo dopo la tua conferma. Senza IA tutto funziona con regole e apprendimento.
- **Strumenti di IA** su questo computer (Claude Code, Claude Desktop, altri client MCP): vedi [IA](/help/ai).
- Log: *Questo computer › Apri i log*. Se Docs si ferma inaspettatamente, l’app lo riavvia.
- **File HTML** (ad esempio e-mail o fatture salvate): l’app li trasforma in PDF con la vista web del sistema – WebView2 su Windows, WebKit su macOS e Linux –, come Gotenberg su un server. In modo invisibile, senza JavaScript e senza caricare nulla da internet: immagini e caratteri esterni mancano quindi nel PDF. *Questo computer* mostra **Visualizzazione HTML: attiva**. I file Office restano qui al testo.

- **Sicurezza:** l’app parla solo con il proprio Docs – verifica una prova prima di consegnare la sua chiave o un file – e tiene la cartella dei dati leggibile solo dal tuo account. Un Docs rimasto in esecuzione dopo un arresto anomalo dell’app viene chiuso all’avvio successivo; due non lavorano mai sugli stessi dati.

## Passare a un server

Tra le due modalità non c’è sincronizzazione. Per traslocare:

1. Nel Docs dell’app: [Amministrazione › Backup](/admin/backup) – crea un set di backup.
2. Installa Docs sul server e ripristina lì il set di backup ([Backup](/help/backup)).
3. Nell’app: aggiungi un profilo **Collegarsi a un server Docs**, poi rimuovi il profilo *Questo computer* (i suoi dati restano nella tua cartella utente finché non li elimini).

## Installare

I programmi di installazione per Windows (\`.exe\`), Linux (\`.deb\`, \`.rpm\`; usano WebKitGTK e GTK del sistema, nessun AppImage; Ubuntu 26.04 o una distribuzione con almeno glibc 2.43 e WebKitGTK 2.52 – Debian 12/13 e Ubuntu 22.04/24.04 sono troppo vecchi) e macOS (\`.dmg\`, solo Apple silicon, non i Mac Intel) sono nella pagina delle versioni. Non sono ancora firmati: Windows SmartScreen chiede una volta (*Ulteriori informazioni › Esegui comunque*); su macOS apri l’app la prima volta con clic destro › **Apri** (oppure *Impostazioni di Sistema › Privacy e sicurezza › Apri comunque*).

## Aggiornamenti

L’app cerca una nuova versione all’avvio e una volta al giorno (*Informazioni › Cerca aggiornamenti*, attivo per impostazione predefinita; **Cerca ora** cerca subito). A GitHub va solo la richiesta del numero di versione più recente – nessun documento, nessuna impostazione, nessun identificativo. Se ce n’è una, l’area di notifica e la finestra mostrano **Aggiornamento a <versione> disponibile**.

Su Windows e macOS, **Installa e riavvia** la installa con un clic: l’app scarica l’aggiornamento, ne verifica la firma, ferma in modo pulito *Solo questo computer*, installa e si riavvia. Senza il tuo clic non viene mai installato nulla. Prima di modificare il database, Docs crea da sé un set di backup all’avvio successivo. Su Linux e in una build senza firma, l’app mostra solo **Nuova versione <versione>** con un link alla pagina della versione; lì si prende il nuovo pacchetto o programma di installazione.

Se il tuo server Docs richiede un’app più recente, il profilo mostra **Il server richiede almeno la versione <versione>** con la stessa azione.

## Per gli amministratori: preimpostare un server

Per una distribuzione si può preimpostare l’indirizzo di Docs, con \`docs-desktop --server https://docs.example.com\` o un file \`docs-desktop.json\`:

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows:** mettere il file accanto al \`.exe\` di installazione; il programma di installazione lo copia nella cartella di installazione, accanto a \`docs-desktop.exe\`.
- **macOS:** accanto a \`Docs.app\` o come \`/Library/Application Support/Docs/docs-desktop.json\`.
- **Linux:** \`/etc/docs-desktop.json\` (o accanto al programma).

Al primo avvio senza profilo, l’app crea così il profilo server e passa subito al codice per collegarsi; non modifica mai i profili esistenti. \`label\` dà il nome al profilo (vuoto: nome del computer e dell’account), \`local_allowed: false\` nasconde *Solo questo computer*. Un indirizzo \`http://\` su internet chiede prima conferma, come quando lo si digita.
`,"./it/documents.md":`# Cercare, filtrare, chiedere

[Documenti](/documents) mostra prima le tue **viste** come riquadri: già pronte *Da fare, Non pagati, Archiviati di recente, Tasse di quest'anno, Contratti e assicurazioni, Estratti conto, Originali cartacei, Cestino* – più le tue.

- **Ricerca** in alto: parole, significato o entrambi. Se il testo sembra una domanda, l'IA risponde sopra i risultati con le fonti [1], [2]. Il simbolo **✦ IA** a destra nel campo di ricerca indica che l'IA può rispondere alle domande; un clic invia il testo come domanda, anche se non sembra una.
- **Parole:** ogni parola deve comparire, l'ultima anche come inizio di parola (*fatt* trova *fattura*), le "parole tra virgolette" esattamente in quest'ordine; maiuscole e accenti non contano. I risultati migliori vengono prima e le corrispondenze sono evidenziate nei titoli e negli estratti. Un documento aperto dai risultati le mostra evidenziate nel testo: **Risultato successivo** va avanti, ✕ toglie l'evidenziazione.
- **Filtri** a sinistra (telefono: il pulsante "Filtri"): stato, gruppi di tag, corrispondenti, tipi, scatole. Più filtri si combinano.
- **Altri filtri** (alla fine dei filtri): data del documento e data di aggiunta dal/al, un intervallo di importi in una valuta, tag che un documento non ha, *uno* invece di *tutti* i tag scelti, condizioni sui campi personalizzati (è, non è, prima/sotto, dopo/sopra, contiene, vuoto, compilato) e l’ordine – anche per un campo personalizzato. Si possono scegliere più corrispondenti o tipi. Le viste salvate, l’esportazione e *Seleziona tutti gli N risultati* usano gli stessi filtri.
- **Salva come vista** (compare appena c’è una ricerca o un filtro) trasforma ricerca e filtri in un nuovo riquadro; il riquadro **+ Nuova vista** in fondo alla panoramica apre l’elenco con i filtri aperti (sul telefono il pannello dei filtri). Una vista conserva ogni filtro dell’elenco: tag (tutti, uno tra, nessuno), corrispondenti, tipi, spazi, intervalli di date e importi, campi personalizzati, possibili duplicati, scansioni incomplete, anno (fiscale) e ordine.
- **Modifica filtri** su una vista propria mette i suoi filtri nella normale scelta dei filtri; un avviso indica quale vista stai modificando. **Aggiorna vista** salva i filtri nella vista, **Salva come nuova vista** ne fa una copia, **Annulla** lascia tutto com’era. Le viste fornite con Docs (come *Tasse 2026 – raccolta*) restano invariate: **Copia come modello** crea una copia propria da adattare. In "Modifica viste" i riquadri si possono ordinare e nascondere, quelli propri **rinominare** ed eliminare con ×.
- **Esporta ZIP** scarica gli originali di tutti i risultati della ricerca, dei filtri o della vista attuale come ZIP con un elenco (CSV). Oltre 5.000 documenti (\`DOCS_EXPORT_MAX\`) il file contiene i primi e Docs lo segnala.
- Gli elenchi lunghi si caricano a pezzi: **Carica altri** in fondo.
- **Scorrere i risultati:** un documento aperto dall'elenco mostra **‹ 3 di 17 ›** sopra: le frecce, i tasti ← → (non mentre si scrive) e, sul telefono, uno scorrimento a sinistra o a destra (non dal bordo dello schermo) aprono il risultato successivo o precedente, con i segni della ricerca. Un modulo modificato chiede prima. **← Risultati** o il tasto indietro torna all'elenco, al documento visto per ultimo.
- **La pagina del documento** mostra lo stato con un simbolo a destra del titolo: una pila (non ancora archiviato), una cartella (archiviato), un cestino (nel cestino). **Sul telefono** il documento riempie lo schermo fino al bordo; le sue azioni (archiviare, scaricare, rispondere, pagine, modulo, cestino …) sono dietro il pulsante mobile **⋯** in basso a destra.

## Rispondere a una lettera

Su una lettera, **Rispondi** scrive una bozza di risposta.

1. Docs legge la lettera: chi l'ha inviata (il suo indirizzo), i riferimenti (codice cliente, numero fattura, numero di contratto, loro riferimento, data della lettera), cosa chiede la lettera, una scadenza e la lingua. Tutto si può correggere.
2. Chiede ciò che non può sapere: d'accordo o in disaccordo (e perché), quale data proponi, altro da aggiungere, se chiedere conferma di ricezione.
3. **Scrivi bozza** redige la risposta nella lingua della lettera (inglese, tedesco, francese, spagnolo, italiano, cinese, giapponese): il tuo indirizzo, luogo e data, oggetto con i riferimenti, saluto iniziale, testo, saluto finale, il tuo nome. Ogni parte resta modificabile.
4. **PDF** scarica la lettera come nuovo PDF (le lettere in cinese o giapponese con il carattere libero Noto Sans: un amministratore lo carica una volta dalla lettera – 8 MB per il cinese, 4,5 MB per il giapponese, viene scaricato solo il file del carattere; nel Docs proprio dell’app desktop si carica da solo; vengono incorporati solo i caratteri usati; senza, un file di testo); **Copia per una mail** e **Apri nel programma di posta** forniscono oggetto e testo per un'e-mail.
5. **Archivia risposta** la salva come nuovo documento nello spazio della lettera, collegata a essa («Risposta a» / «Risposte» su entrambe), con il tag di stato *risposta* e, se vuoi, un promemoria per la scadenza con un campo **A**.

Il proprio indirizzo per le lettere si imposta per spazio in [Impostazioni › Generale](/settings): il tuo spazio personale o un'entità in cui puoi scrivere. Non viene mai inviato a un'IA.

- **IA:** Docs usa l'IA dell'attività *Risposte alle lettere* (Amministrazione › IA; senza impostazioni proprie, quella dei suggerimenti). Senza IA la bozza nasce da modelli con i dati trovati.
- Un'IA **fuori dalla propria rete** viene usata solo se un amministratore l'ha confermata in Amministrazione › IA, e Docs chiede di nuovo per ogni lettera prima di inviarne il testo.
- Può rispondere solo chi può leggere la lettera **e** scrivere nel suo spazio. Gli agenti possono preparare e redigere risposte; l'archiviazione è una proposta che una persona conferma.

## Spazi

Ogni documento si trova in uno spazio. La pagina del documento lo mostra; se puoi scrivere in più spazi, scegline un altro lì per spostare il documento. **Archiviare i nuovi documenti in** (Documenti e Scansione) stabilisce dove vanno caricamenti, scansioni e condivisioni; ogni pulsante di caricamento, l’area di rilascio e il messaggio successivo lo indicano; la scelta vale solo per questa sessione e torna al tuo spazio quando esci. **Filtri › Spazi** mostra i documenti di uno spazio. Con il solo diritto di lettura la pagina mostra il documento senza modulo e senza i pulsanti che lo modificano.

## Molti documenti insieme

Spunta i documenti nell’elenco (la casella nell’angolo di una scheda; **Maiusc** spunta tutto fino all’ultima spunta, anche con Maiusc+Spazio; Esc annulla). Con tutti quelli mostrati spuntati, **Seleziona tutti gli N risultati** prende ogni risultato della ricerca o del filtro, anche quelli non ancora caricati.

- La barra in basso li modifica insieme: **Etichette** (aggiungere o rimuovere), **Tipo**, **Corrispondente**, **Bene** (solo i documenti dello spazio del bene ricevono la sua etichetta), **Sposta**, **Prolunga la conservazione** (solo più tardi), **Rileggi**, **Elimina** (nel cestino).
- **Campo** nella barra imposta un campo personalizzato su tutti i documenti spuntati (o lo svuota); per nome è il campo con quel nome nello spazio di ogni documento, i documenti di uno spazio senza quel campo vengono saltati.
- Prima Docs mostra cosa cambia: quanti documenti cambiano, quali sono già così, quali vengono saltati e perché (nessun diritto, accorcerebbe la conservazione, …). Poi **Modifica N documenti** modifica esattamente quelli.
- Ogni modifica è nella cronologia del suo documento, segnata come *lotto*. **Annulla** nel messaggio, o **Annulla il lotto** nella cronologia di un documento, ripristina ogni documento del lotto non modificato nel frattempo; la nuova lettura del testo resta. I lotti grandi girano in background con il loro avanzamento.
- Un lotto è una sola decisione per ciò che Docs impara: etichettare 40 lettere insieme insegna come una lettera, non come 40.
- Un agente IA usa lo stesso comando; eliminare o spostare diventa una sola proposta per tutto il gruppo in [Attività](/tasks).

## Email, file Office, PDF con password

- Le **email** (\`.eml\`, Outlook \`.msg\`) appaiono come email: da, a, copia, data, oggetto, il testo e i nomi degli allegati. Il testo è mostrato come testo semplice – niente immagini, nulla caricato dall’esterno, nessuno script. I dati dell’intestazione sono anche sotto *Campi personali*, e tutto è ricercabile. Gli allegati sono solo elencati; una casella di posta ([Posta](/help/mail)) li salva come documenti a sé.
- I **file Office** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) ottengono il loro testo senza servizi aggiuntivi: i fogli di calcolo una riga per riga, le presentazioni diapositiva per diapositiva con le note.
- **Pagine web e file Office come PDF** (se l'amministratore ha configurato la conversione PDF): un file HTML – uno scontrino scaricato, un allegato di posta, un caricamento – diventa un PDF che Docs mostra, legge e cerca; la pagina stessa resta invariata come originale. I file Office (anche doc, xls, ppt, rtf) ricevono un PDF così per le loro pagine; il loro testo viene ancora letto dal file. Il documento indica *Creato da HTML* (o *Word*, *Excel* …) con **Scarica originale** e **Scarica PDF**; sotto *File* il PDF compare come *PDF creato dalla macchina*, conservato per sempre e in ogni backup. Senza la conversione una pagina web attende in quarantena. Il testo di una mail resta sempre testo semplice.
- I **PDF con password** (buste paga, estratti conto, alcune fatture) vengono archiviati come sono arrivati. Sul documento inserisci la password e scegli **Apri**: Docs crea una copia generata automaticamente per testo e pagine; compare sotto *File* come *copia sbloccata*, resta per sempre ed è in ogni backup, quindi dopo un ripristino non serve la password. L’originale resta invariato. Può farlo solo una persona, non un agente IA; dopo diverse password errate Docs attende un po’.
- **Ricorda password** (solo se la selezioni): *Solo per questo documento* apre da sé le sue nuove versioni; *Password nota di questo spazio* viene provata su ogni nuovo PDF bloccato lì – comodo per una banca o un gestore telefonico che usa sempre la stessa password. Docs la salva cifrata, non la mostra mai più e prova solo password salvate (nulla viene indovinato); gli agenti IA non ne vedono mai una, ma anche i loro caricamenti vengono aperti. Il documento mostra *Password ricordata* con **Dimentica password**; tutte quelle di uno spazio sono in [Impostazioni](/settings) › *Spazi* › *Password PDF ricordate* (amministratori e chi può scrivervi) con nome, ultimo uso e documenti aperti. Una password dello spazio appena memorizzata viene provata anche una volta sui PDF dello spazio già archiviati e ancora bloccati; il messaggio e l’elenco dicono quanti ne ha aperti.

## Pagine: ordinare, ruotare, dividere, unire

![La finestra Pagine: una pagina spostata, una tralasciata, la pagina bianca segnata](/help/pages-arrange.png)

- **Pagine** su un documento mostra tutte le pagine: ↺ ↻ ruotano una pagina per la visualizzazione (immagini, anteprima, vista grande; una pagina letta con il riconoscimento del testo viene riletta), ✂ tra due pagine segna una divisione, **Dividere in N** crea nuovi documenti da copie delle pagine. **Ai fogli separatori** divide una scansione in blocco ai fogli separatori di Docs.
- **Ordinare:** trascina una pagina in un altro punto (con il mouse sulla sua immagine; sul telefono dalla maniglia ⠿) o spostala con ← →; ✕ toglie una pagina (↩ la riporta), **Togliere N pagine vuote** rimuove le pagine che la lettura ha trovato vuote. **Salva come nuovo documento** crea un documento dalle pagine in questo ordine; sotto scegli che cosa resta: **Un documento** (di base: il nuovo, con il file originale conservato al suo interno) o **Due documenti** (il vecchio resta com'è). **Separa di nuovo** sul nuovo documento riporta indietro il vecchio, in qualsiasi momento. Chiudendo la finestra con modifiche in sospeso, prima viene chiesta conferma.
- **Sul telefono** le miniature sono compatte: ⋯ su una pagina apre **Un posto prima / dopo**, **Al posto (1–N)**, ruotare e dividere; i pulsanti usati di rado sono sotto **⋯ Altro**. **Ordinare un documento archiviato** lo lascia archiviato con la sua data e passa costi, attività, promemoria, collegamenti mail e cronologia al nuovo documento (**Separa di nuovo** li restituisce).
- **Unire:** spunta due o più documenti nell'elenco e scegli **Unire** nella barra; ordinali con ↑ ↓, oppure **Ordinare pagina per pagina** per mescolare liberamente le loro pagine (ogni pagina segnata A, B … secondo il suo documento) – un nuovo documento viene creato da copie delle loro pagine (tutti dello stesso spazio). Il nuovo documento riprende tutte le etichette e ciò che gli originali hanno in comune (tipo, corrispondente, date, importo con la valuta, campi personalizzati, l’ASN se solo uno ne ha uno, il luogo del foglio), la data di distruzione più lontana e tutte le loro note; dove differiscono, scegli tu. Che cosa succede ai documenti uniti: di base il nuovo documento **porta con sé i loro originali**, bit per bit – resta un solo documento, e il suo elenco dei file mostra ciascuno come *Originale di …*; oppure li tieni come documenti a sé, o li sposti nel cestino. **Annulla** nel messaggio ripristina lo stato precedente; **Separa di nuovo** sul documento unito lo fa in qualsiasi momento.
- **Versione di lavoro:** Docs crea in background un PDF per documento con tutto ciò che sa delle pagine: ruotate come mostrate, un livello di testo invisibile sulle pagine scansionate (riconoscimento del testo: pochi secondi per pagina, una volta sola), allegati e modulo conservati, contenuto attivo come JavaScript rimosso. **Scarica** dà la versione di lavoro, **Originale** il file così come è arrivato – bit per bit, resta in background. Dove non c’è nulla da aggiungere (un PDF con testo, nulla ruotato) l’originale è la versione di lavoro; le fatture elettroniche e i PDF firmati digitalmente restano sempre come sono arrivati. Sotto *File* il documento indica cosa contiene la versione di lavoro. **Impostazioni › Mostrare i documenti sul desktop**: *come immagini di pagina* (predefinito) o *nel visualizzatore PDF del browser* – allora la pagina del documento mostra la versione di lavoro con zoom, scorrimento, ricerca e selezione del testo del browser; sul telefono sempre immagini di pagina. Un PDF protetto da password viene scaricato e inviato come originale; le sue pagine sbloccate partono solo se scegli la copia sbloccata. Nel visualizzatore PDF del browser compare solo una versione di lavoro senza contenuti attivi; le fatture elettroniche e i PDF firmati lasciati come sono arrivati mostrano immagini di pagina. Una XRechnung senza PDF riceve come versione di lavoro un PDF leggibile che Docs impagina dai dati della fattura (vedi *Pagare*).
- Gli originali non vengono mai modificati: restano come sono, escono dalla pila e sono collegati ai nuovi documenti (*Diviso in*, *Pagine di*, *Unito da*). Le pagine copiate non vengono ricodificate; si possono copiare pagine di PDF e di immagini JPEG e PNG.
- **Le e-mail e i file Office** non si possono dividere né unire (non hanno pagine da copiare), e nemmeno i **PDF con password** finché non sono aperti – dopo solo se la protezione del PDF consente di estrarre pagine; la rotazione funziona sempre una volta aperto. I documenti di **un'altra app** (ERP) qui sono di sola lettura: le loro pagine le modifica l'app.
- **Filtri › Stato › Possibili duplicati** elenca i documenti simili a un altro del loro spazio (stesso mittente, data e importo, o testo quasi uguale). Nulla viene mai eliminato da solo; **Non è un duplicato** sul documento toglie l'avviso.
- **Filtri › Stato › Scansioni incomplete** elenca i documenti le cui pagine sono tutte anche in un altro documento del loro spazio con più pagine (un fascicolo scansionato di nuovo con il foglio mancante). L'avviso sul documento riprende quanto inserito e mette quella incompleta nel cestino; mai da solo. Se lo propone un agente IA, **Accetta…** in [Attività](/tasks) mostra lo stesso controllo e chiede dove i due hanno valori diversi.

![Unire pagina per pagina: le pagine di due documenti, A e B, e cosa ne sarà](/help/merge-pages.png)

## Moduli

![Compilare il modulo: la pagina accanto ai campi, il campo IBAN segnato](/help/form-fill.png)

Un PDF con campi modulo mostra **Compila modulo** sulla pagina del documento: un campo di inserimento per ogni campo (testo, casella, scelta, pulsanti di opzione; i campi di sola lettura e di firma vengono mostrati ma non compilati). **Salva** scrive i valori in una copia del PDF che diventa la versione successiva del documento; il modulo vuoto resta invariato come versione precedente, e la ricerca trova ciò che hai inserito. I moduli che arrivano già compilati vengono letti con i loro valori. I documenti più vecchi mostrano il pulsante dopo **Rileggi**. La pagina è mostrata accanto ai campi con ogni campo segnato: un clic su un segno porta al suo campo, e il campo in cui si trova si illumina sulla pagina (modulo di più pagine: ‹ › sopra l'immagine).

## Versioni del file e invio per e-mail

- **Versioni:** sotto *Versioni del file* la pagina del documento elenca ogni versione del suo file – data, dimensione, l’inizio del checksum e chi l’ha salvata; quella attuale è evidenziata, ognuna si apre o si scarica. **Nuova versione** salva un file corretto o più recente; le versioni precedenti restano invariate, testo, pagine e suggerimenti seguono la nuova. I documenti di un’altra app (l’ERP) ricevono le loro versioni da quell’app.
- **Invia per e-mail:** su un documento, o per i documenti spuntati nell’elenco (fino a 50), **Invia per e-mail** invia i documenti all’indirizzo che inserisci – a scelta anche la copia sbloccata di un PDF protetto e il testo letto – tramite il server di posta di questa installazione. Docs non invia mai nulla da solo; un agente IA può solo proporlo ([Attività](/tasks)). La cronologia di ogni documento indica il destinatario, mai il contenuto. Una e-mail porta fino a 20 MB, una persona invia fino a 20 e-mail all’ora (un amministratore può cambiare entrambi). Viene inviata la versione di lavoro (vedi *Pagine*); **Inviare gli originali invece delle versioni di lavoro** invia i file così come sono arrivati.

## Prefissi di ricerca, parole simili, conteggi

Scritti nel campo di ricerca, alcuni prefissi diventano filtri; il resto viene cercato come parole. Il campo vuoto li elenca e, dopo i due punti, propone i nomi che puoi usare.

- \`tag:Steuer\`, \`korrespondent:"Stadtwerke Beispielstadt"\` (o \`correspondent:\`, \`von:\`), \`art:Rechnung\` (o \`type:invoice\`), \`jahr:2025\` (anche \`2023-2025\`, \`current\`, \`last\`), \`bereich:privat\` (o \`space:\` con il nome di un'area), \`feld:Zähler=Z-77\` (\`~\` contiene, \`<\` e \`>\` confrontano, \`feld:Nome\` da solo: ha un valore), \`asn:123\`.
- I valori con spazi vanno tra virgolette; un meno esclude un'etichetta (\`-tag:paid\`). I nomi valgono senza badare alle maiuscole, altrimenti come parte di un nome (\`korrespondent:stadtwerke\`).
- **Parole simili** (attivo di default, senza IA): una parola trova anche il plurale e le forme flesse (*Rechnungen* → *Rechnung*), le grafie con ae/oe/ue e ss (*Müller* ↔ *Mueller*), i sinonimi e i nomi dei tipi di documento nelle lingue dell'app (*Rechnung* ↔ *fattura*) e le parti delle parole composte (*Stromrechnung* ↔ *Strom* e *Rechnung*, in entrambi i sensi). Una parola tra virgolette conta solo come scritta. Togli la spunta a *Parole simili* sopra i risultati per cercare in modo esatto.
- **Termini IA** (solo se l'IA risponde alle domande): il modello linguistico aggiunge alcune parole per ogni parola, ad esempio traduzioni – una chiamata IA in più per ricerca.
- **Contare:** «Quante fatture da Stadtwerke nel 2025?» o «How many invoices from X 2025?» lo risponde il database, esattamente, mai stimato dall'IA: la scheda di risposta mostra il numero, i filtri usati per contare e *Mostra l'elenco*.

## Collegati da numeri di riferimento

Se un documento cita il numero di fattura, il valore di un campo di testo personalizzato (riferimento di pratica, numero di contratto o cliente) o l'ASN di un altro documento della stessa area – dopo un'indicazione come *Rechnungsnummer*, *Ihr Zeichen*, *numero fattura*, *riferimento*, *numero d'ordine*, o come numero di lettere e cifre –, la pagina del documento propone il collegamento **Si riferisce a** (un sollecito alla sua fattura, una risposta alla sua lettera). *Accetta* lo mantiene su entrambi i documenti, *Non correlato* non lo propone più; × rimuove un collegamento. Docs esamina i documenti nuovi e modificati entro un minuto e tutti quelli più vecchi una volta in background; i numeri senza indicazione (date, CAP, importi) non valgono mai come riferimento.
`,"./it/filing.md":`# Tag, corrispondenti, tipi

L'ordine nasce solo dalle etichette. Un documento si trova sotto **ciascuno** dei suoi tag.

- **Tag** con gruppi (ad esempio *Area*: casa, auto, assicurazione) e **stato** (da fare, fatto, importante, non pagato, pagato, tasse).
- **Albero dei tag:** un tag può stare sotto un altro (*Tag superiore* in [Impostazioni › Archiviazione](/settings/filing), al massimo cinque livelli; i tag di stato restano in alto). Un filtro su un tag trova anche i documenti dei suoi sotto-tag – *Casa* trova anche *Casa › Luce*; in *Altri filtri*, *Solo i tag scelti* prende il tag da solo. Le impostazioni e la colonna dei filtri mostrano i tag come albero (▸/▾ apre e chiude un ramo, ricordato in questo browser); i numeri includono i sotto-tag (ogni documento una volta). Eliminando un tag, i suoi sotto-tag salgono di un livello.
- **Corrispondenti** (HDI, Sparkasse …) e **tipi di documento** (fattura, sollecito di pagamento, nota di credito, contratto …). Docs riconosce un sollecito o una nota di credito dalla sua intestazione («Sollecito», «Sollecito di pagamento», «Nota di credito»).
- Ogni etichetta ha una **regola di assegnazione**: appresa (automatica), parole, frase esatta o espressione regolare. Da queste nascono i suggerimenti.
- **Su un documento:** × accanto a un tag lo rimuove (con Annulla nel messaggio), il campo *Aggiungi tag…* (sulla pila **+ Tag**) ne aggiunge uno; il nome di un tag non fa nulla se toccato.
- **Campi personalizzati** ([Impostazioni › Archiviazione › Campi personalizzati](/settings/filing)): campi con un tipo per i documenti di uno spazio – testo, numero, importo con valuta, data, sì/no, scelta, indirizzo web o collegamento a un altro documento. Compaiono sul documento e nei dettagli della pila (**Dettagli**), si filtrano e ordinano nell’elenco, si impostano per molti documenti insieme (**Campo** nella barra) e si compilano dai flussi (\`custom.<nome>\`). Li definiscono gli amministratori (da soli: tu); li compila chi può scrivere nello spazio. Un importo indica sempre la sua valuta.
- Modificare, unire, eliminare: [Impostazioni › Archiviazione](/settings/filing). Con più persone solo gli amministratori modificano le etichette comuni; tutti le usano.
`,"./it/import.md":`# Importazione da Paperless-ngx e Papra

In [Amministrazione › Importazione](/admin/import) (amministratori) trasferisci documenti da Paperless-ngx, Papra o da un backup di Docs – con tag, corrispondenti, tipi, testo, ASN, note e campi personali. I file restano bit per bit, il testo esistente viene ripreso (nessun secondo riconoscimento del testo). Ciò che è già presente viene saltato, quindi una seconda esecuzione aggiunge solo le novità. I documenti importati contano come archiviati; i flussi di lavoro non partono per loro.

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
- Sul telefono: in basso Pila, Documenti, Scansiona, Attività e **Altro** (oggetti, impostazioni, aiuto, **Carica file** e le scansioni in attesa, se ce ne sono).
- **Scansioni in attesa:** quelle che non hanno ancora raggiunto Docs sono elencate con il motivo in [Scansiona](/scan); il loro numero compare su Scansiona nella barra. Per ciascuna: riprova, salva come PDF o elimina.

## Sul server

Il container di Docs gira come utente 10001. Le cartelle della macchina in cui scrive – la cartella dello scanner (\`./consume\`) e quella dei backup (\`./backups\`) – devono appartenere a questo utente, altrimenti i backup e "sposta dopo la presa in carico" falliscono. Una volta, nella cartella di Docs:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

Monta una condivisione NAS con \`uid=10001\`. Le cartelle di importazione devono solo essere leggibili.

**Pagine web e file Office come PDF (facoltativo):** aggiungi il profilo \`render\` a \`COMPOSE_PROFILES\` e imposta \`DOCS_RENDER_URL=http://gotenberg:3000\` in \`.env\`. Gotenberg gira allora in un proprio container senza internet; *Stato* nella barra laterale mostra se è raggiungibile.

## App desktop

Per Windows, Linux e macOS c’è anche un’[app desktop](/help/desktop) con cartella sorvegliata, *Invia a › Docs*, scanner e icona nell’area di notifica. Al primo avvio scegli:

- **Collegarsi a un server Docs** – Docs gira su un server o un NAS (questa pagina); l’app è un client. Per più persone e accesso da ovunque.
- **Solo questo computer** – l’app avvia il proprio Docs, senza server, Docker né accesso. Per provarlo o per una persona su un PC. Riconoscimento del testo con Tesseract; IA solo tramite un fornitore a tua scelta o il tuo agente in abbonamento – nessun modello di IA sul PC. Più avanti puoi [passare a un server](/help/desktop#passare-a-un-server) con un set di backup.
`,"./it/languages.md":"# Lingue\n\nDocs parla inglese, tedesco, francese, spagnolo, italiano, cinese e giapponese. Cambia la lingua in [Impostazioni › Generale](/settings); senza una scelta Docs segue il browser.\n\n**Schema di colori** (Impostazioni › Generale, per browser): *Automatico* (l’aspetto Werkbank, chiaro o scuro come il sistema) oppure Werkbank, Solarized e SolidCraft, ciascuno chiaro o scuro – gli stessi schemi delle altre applicazioni della suite Werkbank. **Aspetto** *Contrasto* scurisce testo e linee per la luce del sole e gli schermi deboli. **Icone**: *Automatico* (*Sottile* con lo schema Werkbank, *Colore* con gli altri) oppure uno dei cinque stili della suite: Sottile, Accento, Grigio, Colore, Pieno.\n\n**Colore** (per browser): *Discreto* (predefinito) o *Colorato* – tipi di documento, tag, icone del menu, riquadri e titoli nei colori dello schema scelto, il testo mantiene il suo colore (di più in [Statistiche › Più colore](/help/stats)).\n\n## Lingue del riconoscimento testo\n\nTesseract, il riconoscimento testo integrato, legge **tedesco e inglese**. Le altre lingue sono facoltative: un amministratore le installa in [Amministrazione › Lingue del riconoscimento testo](/admin/ocr-languages) – francese, spagnolo, italiano, cinese, giapponese e circa altre 25, da 1 a 8 MB ciascuna, scaricate dal repository ufficiale `tesseract-ocr/tessdata_fast` (versione 4.1.0, checksum verificato) – oppure le indica nel file `.env` come `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; in tal caso vengono caricate all’avvio. Tedesco e inglese restano sempre.\n\nOgni documento viene letto nella **sua** lingua: quella del suo livello di testo, se ne ha uno, altrimenti quella della persona che lo porta (per posta e cartelle: il paese dell’installazione), più l’inglese, solo tra le lingue installate. Se la prima pagina risulta in un’altra lingua installata, Docs la rilegge con quella. Le scansioni in cinese e giapponese vengono riconosciute meglio se chi le porta usa Docs in cinese o giapponese. Lo stato (ⓘ nella barra laterale) mostra le lingue installate. `DOCS_OCR_LANGUAGES=deu+fra` fissa invece un elenco per ogni pagina.\n\n## Aggiungere una lingua\n\nOgni lingua è un file con tutti i testi e una cartella con l'aiuto:\n\n- `frontend/src/locales/<code>.json` – copia `en.json`, traduci i valori, lascia le chiavi. I testi mancanti vengono mostrati in inglese.\n- `frontend/src/help/<code>/<topic>.md` – un file per ogni argomento dell'aiuto, la prima riga `# Title` è il titolo. Gli argomenti mancanti vengono mostrati in inglese.\n- `npm run check-i18n` controlla chiavi, segnaposto e forme plurali; `--strict` segnala come errore anche i testi mancanti.\n\nLa nuova lingua compare da sola nel menu e viene caricata solo quando qualcuno la sceglie.\n\n## Segnaposto e plurali\n\n- `{0}`, `{1}` vengono compilati dal programma e devono restare.\n- I plurali seguono le regole della lingua: `{0, plural, one {# page} other {# pages}}`. Le lingue con più forme aggiungono `few`, `many` …; le lingue senza plurale (cinese, giapponese) hanno bisogno solo di `other`. `#` è il numero.\n- Date, importi e dimensioni vengono formattati dal browser per la lingua – niente da tradurre.\n","./it/learned.md":`# Ciò che Docs ha appreso

In [Impostazioni › Appreso](/settings/learned) vedi tutto ciò che Docs ha appreso per gli spazi in cui puoi scrivere, e puoi correggerlo. Nulla lì mostra testo di uno spazio che non puoi leggere.

## Suggerimenti

Per ogni etichetta, corrispondente e tipo di documento Docs impara le parole da cui lo riconosce – dai documenti dello stesso spazio che lo portano. La pagina mostra queste parole, da quanti documenti provengono (confermati da persone), quante volte sono state usate per un suggerimento, quando l'ultima volta e quante volte qualcuno ha corretto un tale suggerimento. **×** elimina una voce: non impara più dai documenti da cui ha imparato finora (i documenti etichettati in seguito le insegnano di nuovo). **Reimposta** fa lo stesso per tutto lo spazio. Le parole apprese non passano mai da uno spazio all'altro.

## Perché questo suggerimento?

Sulla scheda della pila, *Perché questi suggerimenti?* indica per ogni suggerimento la sua regola di assegnazione, il suo nome nel testo o le parole apprese – con un link alla voce.

## Destinatari nella posta comune

I modi di scrivere i destinatari sulle lettere, appresi dalle assegnazioni nella [posta comune](/help/scan): quante volte assegnati o rimandati e se il modo decide da solo (dopo due assegnazioni uguali). Gli amministratori li vedono inoltre tutti.

## Categorie di costo degli oggetti

Le parole con cui ogni categoria di costo di un [oggetto](/help/objects) viene riconosciuta in questo spazio, apprese dai costi confermati dalle persone (ad esempio il nome del fornitore e «metri cubi» per l'acqua). **×** elimina una voce: non impara più dai costi da cui aveva imparato finora; **Reimposta** lo fa per tutte le categorie dello spazio.

## Regole di archiviazione

Docs non apprende regole di archiviazione: le regole di assegnazione le imposta una persona in [Impostazioni › Archiviazione](/settings/filing).

Ogni passo si può annullare per alcuni secondi. Tutto ciò che è stato appreso è in ogni [backup](/help/backup).
`,"./it/mail.md":"# Mail a Docs, link di invio\n\n**Indirizzi di invio mail:** invia documenti a `tag1+tag2+name@docs.example.com`. Le parti diventano tag (gli errori di battitura vengono riconosciuti), l'ultima parte può essere una persona, una parte può anche essere uno spazio (ad esempio famiglia). Le parole sconosciute vengono solo suggerite.\n\n- Sono accettati solo i mittenti registrati per te.\n- **Il controllo del mittente è semplice:** Docs confronta solo l'indirizzo del mittente scritto nella mail (From), senza SPF né DKIM. Questo indirizzo si falsifica facilmente – chi conosce il tuo indirizzo Docs e uno dei tuoi mittenti consentiti può mettere documenti nella tua pila. Arrivano come documenti non controllati e non modificano mai quelli esistenti, ma controlla la posta inattesa prima di agire (pagare una fattura, ad esempio) e tieni l'indirizzo per te. Una casella catch-all via IMAP aggiunge i filtri antispam e anti-falsificazione del tuo provider di posta.\n- **Persona sconosciuta** nell'indirizzo (anche tenendo conto degli errori di battitura): se il mittente appartiene esattamente a una persona, la mail va a lei; in un Docs per una sola persona a quella persona; altrimenti viene rifiutata e registrata – non finisce mai da qualcun altro.\n- Due modi: una casella catch-all via IMAP – nessuna porta aperta – oppure il ricevitore di posta di Docs (profilo Compose *mx*, porta 25).\n\n**Link di invio:** il tuo link personale apre l'**app di invio** – scansione con raddrizzamento e caricamento, nient'altro. Ideale fuori casa quando è aperta solo la porta di invio; non richiede accesso, il codice personale nel link è la chiave – quindi non condividere il link. Sul telefono scegli \"Aggiungi a schermata Home\". Aperto una volta con la connessione, il link si apre anche senza rete; le scansioni aspettano allora sul telefono. **Nuovo link** in [Impostazioni › Fonti](/settings/sources) ne crea uno nuovo – il vecchio smette subito di funzionare.\n\n## Caselle di posta e cartelle\n\n- **Caselle di posta** (IMAP): ogni persona aggiunge le proprie in [Impostazioni › Fonti](/settings/sources). Cifratura SSL/TLS (porta 993) o STARTTLS (143); *Nessuna* solo nella rete di casa, perché la password viaggia allora leggibile. Docs apre solo la cartella indicata e, se vuoi, contrassegna con un tag le mail prelevate.\n- **Una casella per cartella di posta, con le proprie etichette:** per la posta inviata aggiungi una seconda casella con la cartella `Sent` (`Inviati`, `Sent Items` – dipende dal provider). *Etichette* dà a ogni documento di una casella etichette fisse, ad esempio `in uscita` per Inviati e `in entrata` per la posta in arrivo; i flussi di lavoro possono anche chiedere la casella (*Casella è Inviati*).\n- **Cartelle** (amministratori): una condivisione dello scanner montata nel container (ad esempio `/consume`) o una cartella cloud via WebDAV. I nuovi file finiscono nella pila; poi Docs li tiene, li sposta o li elimina, come impostato.\n- Se cambiano l'indirizzo o l'utente di una casella o di una cartella, inserisci di nuovo la password – non va mai a un altro server senza chiedere.\n\n## Microsoft 365 (OneDrive, SharePoint)\n\nGli amministratori possono prendere documenti da una cartella di OneDrive (personale, di lavoro o della scuola) o da una raccolta documenti di SharePoint, come da una condivisione dello scanner. Docs parla con Microsoft Graph tramite **la tua registrazione dell’app**: non esiste un’app Docs presso Microsoft e non serve alcun segreto:\n\n1. Nell’interfaccia di amministrazione di Microsoft Entra (o su portal.azure.com) › **Registrazioni app** › **Nuova registrazione**: un nome come *Docs*, tipi di account «qualsiasi directory organizzativa e account Microsoft personali» (o solo la tua organizzazione). Non serve alcun indirizzo di reindirizzamento.\n2. **Autenticazione** › **Consenti flussi client pubblici**: *Sì*.\n3. **Autorizzazioni API** › Microsoft Graph › delegate: `Files.ReadWrite.All` (o `Files.Read.All` se Docs deve solo lasciare i file), `User.Read`, `offline_access`. Con un account di lavoro può servire il consenso dell’amministratore.\n4. Copia l’**ID applicazione (client)** e, per gli account di lavoro, l’**ID directory (tenant)** o il tuo dominio.\n\nPoi in [Impostazioni › Fonti](/settings/sources) › **Nuova cartella sorgente** › *Microsoft 365*: inserisci l’ID client e il tenant (`common` per entrambi i tipi di account, `consumers` per un OneDrive personale, `organizations` o il tuo tenant per il lavoro), salva, **Accedi**: Docs mostra un codice e la pagina di Microsoft; accedi lì con l’account i cui file Docs deve prendere, e Docs se ne accorge da solo. **Scegli cartella**: scegli l’unità e la cartella, oppure incolla l’indirizzo di una raccolta o cartella SharePoint.\n\n- Docs chiede a Microsoft solo le **modifiche** (query delta), all’intervallo impostato; la prima esecuzione prende ciò che è già nella cartella.\n- Poi ogni file viene **mantenuto** (ricordato), **spostato** nella sottocartella `Docs-abgelegt` o **eliminato** (cestino di OneDrive), come per le cartelle. I file rifiutati finiscono in `Docs-abgelehnt`. I nomi delle sottocartelle diventano tag.\n- Ogni file passa per gli stessi controlli, sandbox e quarantena di un caricamento; i file oltre il limite di caricamento vengono rifiutati senza scaricarli.\n- **Solo i tuoi file:** Docs porta i tuoi file dal tuo cloud in Docs. Nessun contenuto dei documenti e nessun dato di contatto va a Microsoft; Docs raggiunge solo gli indirizzi di accesso, di Graph e di download di Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).\n- L’accesso viene conservato come token cifrato, come una password. Un nuovo ID client o tenant, o il passaggio da *mantieni* a *sposta*/*elimina* (servono più diritti), richiede un nuovo accesso; **Esci** lo dimentica.\n- Valori predefiniti per le nuove fonti in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` per i cloud del governo statunitense o della Cina.\n\n## Posta di Outlook (Microsoft 365)\n\nOgni persona può aggiungere la **propria casella di Outlook** (Microsoft 365, Outlook.com) in [Impostazioni › Fonti](/settings/sources) › **Outlook (Microsoft 365)**, come una casella IMAP ma con un codice invece di una password. Usa la stessa registrazione dell’app vista sopra; aggiungi l’autorizzazione delegata `Mail.Read` (solo mantenere) o `Mail.ReadWrite` (spostare, segnare come letto o impostare una categoria).\n\n- **Accedi**, poi **Scegli cartella**: la cartella di posta che Docs legge (ad esempio la posta in arrivo o una cartella *Rechnungen*). Dopo la prima esecuzione Docs chiede solo i messaggi nuovi e modificati.\n- Ogni messaggio segue le stesse regole della posta verso Docs: mittenti consentiti, `@nome` e `#tag` nell’oggetto o nelle prime righe quando inoltri dal tuo indirizzo, la casella comune e una nota sul messaggio quando un allegato è stato rifiutato.\n- **Le categorie diventano tag**; in *Categorie → tag* le rinomini (`Rechnung = Fattura`) o le ignori (`Privat =`). Un messaggio contrassegnato riceve *da fare*. *Solo messaggi con la categoria* prende solo quelli che contrassegni, ad esempio con `Docs`.\n- **Dopo:** mantieni, sposta in una sottocartella (`Docs-abgelegt`), segna come letto o imposta una categoria (`Docs`). Un messaggio che Docs ha già viene riconosciuto e non viene scaricato di nuovo.\n- **Solo la tua posta:** Docs porta la tua posta dal tuo account Microsoft in Docs; niente di Docs va a Microsoft.\n\n## Indirizzi della rete di casa\n\nCaselle di posta, cartelle cloud, webhook, ntfy e importazioni raggiungono gli indirizzi su internet. Gli indirizzi della rete di casa (NAS, server di posta locale) restano chiusi finché un amministratore non li inserisce in [Impostazioni › Fonti](/settings/sources) › **Indirizzi della rete di casa**: nomi host, indirizzi o intere reti, separati da virgole (ad esempio `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` nel file `.env` integra l'elenco.\n\n## Indirizzi propri e mittenti consentiti\n\nIn [Impostazioni › Fonti](/settings/sources) ogni persona tiene due elenchi (gli amministratori possono modificare quelli di tutti):\n\n- **Indirizzi mail propri** – gli indirizzi da cui scrivi (per esempio `anna@example.net`, `anna.schmidt@example.org`). Ognuno appartiene a una sola persona. Uno nuovo vale solo quando è confermato: Docs gli invia un link (se l'invio di mail è configurato – aprilo con l'accesso effettuato), altrimenti lo conferma un amministratore. L'indirizzo mail del tuo account è sempre tuo. Fino ad allora appare come *non ancora confermato*; Docs non dice mai di chi è un indirizzo. Dicono a Docs chi inoltra una mail.\n- **Mittenti consentiti** – altri le cui mail possono arrivare per te, come `rechnung@stadtwerke.de` o un intero dominio `@stadtwerke.de`. Più persone possono indicare lo stesso mittente.\n\n## Indirizzo della posta comune\n\nLe mail a `eingang@docs.example.com` (o `inbox@…`; i nomi li stabiliscono gli amministratori) vanno nella [posta comune](/help/scan): la lettera allegata decide il destinatario, come con lo scanner centrale – il sicuro va direttamente al destinatario, l'incerto aspetta. Sono accettati solo i mittenti registrati.\n\n## Inoltrare con @nome e #etichetta\n\nQuando inoltri una mail da uno dei **tuoi indirizzi propri**, scrivi `@nome` e `#etichetta` nell'**oggetto** o nelle **prime righe** della mail (sopra la parte inoltrata):\n\n- Oggetto `Fwd: Stromrechnung @kristian #steuer` – va nello spazio di Kristian con l'etichetta *Steuer*.\n- `@haushalt` – nell'entità Casa; `#auto #versicherung` – due etichette.\n\n`@nome` è un nome utente, un nome o un'entità (i piccoli errori di battitura sono perdonati) e vale solo per uno spazio in cui puoi **scrivere** (il tuo, un'entità in cui scrivi o uno spazio personale che qualcuno ha aperto a te o al tuo gruppo). Poco chiaro, sconosciuto o non consentito: il `@nome` non decide nulla – la mail va alla persona dell'indirizzo, con una nota sul documento; solo una mail inviata all'indirizzo della posta comune aspetta lì. Non arriva mai alla persona sbagliata. I segni di altri mittenti vengono ignorati. Docs toglie i segni dal titolo e dalla nota. Funzionano a ogni indirizzo, anche in una semplice casella letta via IMAP o da Outlook (lì `#etichetta` da sola etichetta la mail nello spazio della casella, e un `@nome` rifiutato la lascia lì).\n\n- **GMX / WEB.DE:** *Weiterleiten*, aggiungi `@nome #etichetta` alla fine dell'oggetto e invia al tuo indirizzo Docs.\n- **Gmail:** *Inoltra*, scrivi `@nome #etichetta` nella prima riga sopra «---------- Forwarded message ---------».\n- **Outlook / Apple Mail / Thunderbird:** allo stesso modo – nell'oggetto o nella prima riga.\n\n**Impostare campi:** `#Nome=Valore` imposta un campo personalizzato dello spazio (maiuscole indifferenti), ad es. `#Progetto=\"Nord nuovo\"` (un valore con spazi tra virgolette, anche “…”), `#Anno=2026`, `#Scadenza=31.12.2026`; `#correspondent=…` e `#type=…` (o `#korrespondent`, `#dokumentart`) impostano corrispondente e tipo di documento. Come `#etichetta`, vale per la mail e i suoi allegati. Ciò che non va (campo inesistente, valore che il campo non accetta) non viene impostato e una nota sul documento lo dice. Una nuova scelta di un campo a scelta viene aggiunta solo per gli amministratori (o l'unica persona). L'indirizzo `etichetta+nome@…` imposta solo etichette.\n\n## Conservare la mail stessa (#mail)\n\nUna casella di posta conserva per impostazione predefinita solo gli **allegati**; il testo della mail diventa una nota su di essi. Con *Conserva anche ogni mail* in [Impostazioni › Fonti](/settings/sources) ogni mail viene conservata anche come documento. Le caselle configurate prima mantengono la loro impostazione.\n\n- **`#mail`** nell’oggetto o nelle prime righe – da uno dei tuoi indirizzi, come `@nome` e `#etichetta` – conserva anche questa mail come documento, al tuo indirizzo Docs e in una casella. Docs rimuove il marcatore; non diventa mai un’etichetta, anche se esiste un’etichetta *mail* (quella si mette a mano o nell’indirizzo).\n- **Senza allegati:** al tuo indirizzo Docs la mail stessa viene conservata. In una casella solo se era indirizzata a Docs (un indirizzo di invio mail o un `@nome`) o porta `#mail`; altrimenti non se ne salva nulla.\n- **Mail e allegati vanno insieme:** un allegato mostra *Dalla mail* con un link alla mail (o *la mail stessa non è stata conservata*), la mail mostra i suoi allegati. Nell’elenco dei documenti **Con mail e allegati** li seleziona insieme ai documenti spuntati.\n- **Inoltra come allegato** (Outlook: *Altro › Inoltra come allegato*, Ctrl+Alt+F; Thunderbird: *Messaggio › Inoltra come › Allegato*): Docs conserva la **mail originale** con il suo mittente, la data e le intestazioni al posto del tuo inoltro, e i suoi allegati come documenti propri. I tuoi `@nome`, `#etichetta` e `#mail` nell’inoltro continuano a valere.\n- **Una mail che non si può scomporre** (un'intestazione di allegato rotta, mail annidate molto in profondità) viene conservata così com'è arrivata, con una nota su ciò che non è stato possibile estrarre. Una mail di una casella che fallisce in tre passaggi viene saltata: resta nella casella, e l'ultimo errore della casella e la cronologia lo indicano.\n- **Trascinare e rilasciare:** una mail salvata come `.eml` o `.msg` (trascinala da Thunderbird o Outlook sul desktop, o *Salva con nome*) si può caricare o mettere nella cartella controllata dell’app desktop come ogni file; Docs la mostra come mail, i suoi allegati restano al suo interno.\n\n## Indirizzo personale segreto\n\nGli indirizzi del mittente si possono falsificare: una mail non prova chi l'ha inviata. In [Impostazioni › Fonti](/settings/sources) puoi creare un **indirizzo personale segreto** come `anna.k7x2m9q4@docs.example.com` che conosci solo tu, e inoltrare a esso come al tuo indirizzo normale. Con **Considerare @nome e #tag solo nelle mail a questo indirizzo** i tuoi segni valgono solo lì; una mail falsificata al tuo indirizzo normale non può assegnare nulla. **Rinnova** ne crea uno nuovo; il vecchio smette di funzionare.\n\n## Script della cartella\n\nIn [Impostazioni › Fonti](/settings/sources), accanto al link di invio, **Script della cartella** scarica `docs-send.bat` (Windows) o `docs-send.sh` (Linux, macOS) con il tuo link già inserito. Mettilo in una cartella e avvialo (Windows: doppio clic; Linux/macOS: `sh docs-send.sh`): invia a Docs ogni file della cartella e delle sottocartelle, uno dopo l'altro, e dice per ciascuno se è arrivato. Serve solo `curl` (incluso in Windows 10 e 11).\n\n- **Le sottocartelle diventano etichette** del loro contenuto: `Fatture\\Luce\\a.pdf` riceve *Fatture* e *Luce*. `-t \"Tasse,2026\"` dà altre etichette a tutti i file.\n- **Assegnare i livelli:** `--levels` dice per ogni livello, dall'alto, cos'è il nome della cartella: `tag`, `correspondent`, `type`, `field:Nome` (un campo personalizzato) o `skip`; i livelli più profondi diventano etichette. `--levels \"correspondent,field:Anno\"` trasforma `Fornitore\\2026\\fattura.pdf` nel corrispondente *Fornitore* e Anno = 2026. Un valore che non va (campo sconosciuto, non una data) non viene impostato e appare come avviso; il file arriva comunque. Una nuova scelta di un campo a scelta viene aggiunta solo per gli amministratori.\n- I file restano dove sono – Docs riconosce gli invii doppi; con `--move` quelli inviati vanno nella sottocartella `gesendet`. `--dry-run` mostra solo cosa verrebbe inviato. File nascosti, `Thumbs.db`, `desktop.ini` e download parziali vengono saltati.\n- Se Docs funziona senza accesso (`DOCS_AUTH=none`), al posto del link va bene anche l'indirizzo di Docs, ad es. `docs-send.bat http://localhost:8080`.\n- I certificati vengono verificati. Con un'autorità di certificazione propria (Caddy nella rete di casa), aggiungi prima il suo certificato radice al sistema.\n","./it/objects.md":`# Oggetti

Un **oggetto** è qualcosa i cui documenti e costi vanno insieme: una casa, un appartamento, un’auto. In [Oggetti](/objects) ogni oggetto raggruppa i suoi documenti con un **proprio tag** e tiene traccia dei costi a grandi linee – volutamente semplice: niente affitti, niente inquilini, niente contabilità.

## Creare un oggetto

**Nuovo oggetto:** scegli il tipo (**Immobile** o **Veicolo**; un amministratore può aggiungerne altri), un nome, lo spazio a cui appartiene, l’indirizzo (immobile) o la targa (veicolo) e per un immobile la superficie abitabile in m². Docs crea insieme il tag (o usa un tag esistente con quel nome). Chi può leggere o scrivere nello spazio può leggere o modificare l’oggetto – gruppi compresi.

Ogni documento di quello spazio con il tag appartiene all’oggetto: taggalo nella pila, con una [regola di archiviazione](/help/filing), un [workflow](/help/workflows) o \`#tag\` in una mail inoltrata.

## Costi

Da ogni documento taggato Docs legge:

- l’**importo**,
- il **periodo** – un periodo di fatturazione nella lettera («periodo dal 01.07.2025 al 30.06.2026», «per l’anno 2026»), altrimenti la data del documento,
- la **categoria di costo** – immobile: elettricità, gas, acqua/fognatura, riscaldamento, rifiuti, pulizia strade, IMU, assicurazione, riparazione/manutenzione; veicolo: carburante/ricarica, assicurazione, bollo auto, officina/manutenzione, revisione, pneumatici, parcheggio/pedaggi, finanziamento/leasing,
- per un veicolo il **chilometraggio** (le fatture dell’officina di solito lo riportano).

Sono **proposte**: controllale in *Costi da confermare*, correggi ciò che è sbagliato e **Conferma** – oppure segna un documento come **Non è un costo** (un contratto, una lettera). Contano solo i costi confermati. Togliere il tag a un documento (o spostarlo in un altro spazio) mette da parte il suo costo confermato – non contato, non mostrato – e rimettere il tag lo riporta invariato; un costo che nessuno ha ancora confermato viene semplicemente riletto. Una nota di credito viene proposta come costo negativo (denaro restituito), un sollecito di pagamento senza importo perché ripete una fattura – inserisci la spesa di sollecito se deve contare.

## Costi per anno

La pagina dell’oggetto mostra i costi **per anno e categoria** in tabella e grafico, la variazione rispetto all’anno prima e – dove il riferimento è noto – i costi **per m²** (superficie abitabile) o **per 100 km** (chilometri percorsi nell’anno dalle letture del contachilometri). Un costo il cui periodo copre due anni viene ripartito tra essi in base ai giorni. **CSV (tabella)** e **CSV (tutti i costi)** scaricano le cifre per un foglio di calcolo, nella tua lingua. Importi in valute diverse non vengono mai sommati: i totali, per m² e per 100 km sono nella valuta della maggior parte dei costi, e i costi in un’altra valuta hanno un proprio totale (anche nell’elenco degli oggetti e nel CSV).

## Imparare le categorie

Docs riconosce una categoria dalle sue parole chiave e impara da ciò che confermi – per spazio, come per i tag: dopo alcune bollette dell’acqua confermate dello stesso fornitore, la successiva viene proposta come acqua anche se la parola non compare. Ciò che è stato appreso si trova in [Impostazioni › Appreso](/settings/learned) (*Categorie di costo degli oggetti*), dove puoi eliminarlo. Nulla di quanto appreso in uno spazio compare in un altro.

## Per altri programmi

Gli oggetti, i loro documenti e i costi letti sono raggiungibili tramite API e MCP con gli stessi permessi. Un’app per affitti o l’ERP può fare di più (inquilini, canoni, rendiconto delle spese) e usare Docs per i documenti.
`,"./it/opentodo.md":`# OpenTodo

Se usi [OpenTodo](https://open-todo.app/) (un gestore di attività che ospiti tu stesso), un documento può diventare lì un’attività o una nota, oppure essere collegato a una esistente. L’attività appartiene a OpenTodo, il documento a Docs: Docs conserva solo un riferimento e mostra titolo, scadenza e stato.

## Collegare

- In [Impostazioni › OpenTodo](/settings/opentodo) inserisci l’indirizzo del tuo OpenTodo e il tuo **token API** (in OpenTodo: Impostazioni → Integrazioni → Token API, accesso *completo*). Docs lo verifica prima di salvarlo; il token viene salvato cifrato e inviato solo a quell’indirizzo.
- **Verifica connessione** mostra l’account e la versione del server e carica i tuoi progetti; scegline uno per le nuove attività, oppure In arrivo.
- *Fatta in OpenTodo: il tag «da fare» diventa «fatto»* cambia il tag di stato di un documento quando la sua ultima attività aperta è fatta.
- La tua connessione e i tuoi collegamenti sono solo tuoi: nessun altro li vede o li usa. **Scollega** elimina il token; i collegamenti restano per una connessione successiva.

## Attività e note da un documento

- Su un documento, il riquadro **Attività in OpenTodo** offre **Crea attività**, **Crea nota** e **Collega…**. Un’attività è precompilata: una fattura con importo e scadenza diventa «Pagare: interlocutore importo», con la sua scadenza; il testo riporta interlocutore, importo, data e ASN e contiene un link al documento.
- Nella pila, **Attività** si trova nei dettagli (sul telefono nel foglio *Dettagli*).
- Nell’elenco dei documenti, spunta i documenti e scegli **Attività** nella barra: un’attività per documento, oppure una per tutti (al massimo 50).
- **Ricorda** su un documento può creare invece un’attività, con scadenza nel giorno scelto.
- Nei flussi di lavoro, il passo **crea attività in OpenTodo** ne crea una con la connessione della persona che ha agito, altrimenti con quella dell’autore del flusso; viene saltato se nessuno dei due è collegato o se è già collegata un’attività aperta.

## Collegare un’attività esistente

**Collega…** cerca le tue attività e note per parole, oppure accetta un link copiato in OpenTodo (o il suo id). **×** rimuove solo il collegamento in Docs (con Annulla); l’attività resta in OpenTodo.

## Fatta, eliminata, cifrata

- Fatta o eliminata torna tramite **webhook**. Docs lo configura in OpenTodo quando può; OpenTodo invia nella rete domestica solo se il proprietario lo consente (*Consenti destinazioni di rete privata*). Altrimenti le impostazioni mostrano l’indirizzo da inserire in OpenTodo e accettano il suo segreto. Senza webhook lo stato viene letto all’apertura di un documento.
- Con un account OpenTodo **cifrato end-to-end**, la creazione e lo stato funzionano, ma Docs non può leggere i titoli né cercare: incolla invece il link dell’attività.
- Gli agenti (MCP) agiscono con i tuoi diritti: possono creare e collegare, ma solo tu colleghi o scolleghi.

## Per gli amministratori: OpenTodo accanto a Docs

Con il profilo Compose \`opentodo\` l’immagine ufficiale di OpenTodo gira in un proprio container accanto a Docs (README › OpenTodo › In the Compose file). Imposta \`DOCS_OPENTODO_URL=http://opentodo:8080\` e \`DOCS_OPENTODO_PUBLIC_URL\` (l’indirizzo che le persone aprono, tramite Caddy con \`DOCS_TODO_SITE=on\` o una propria porta nella rete di casa): l’indirizzo in Impostazioni › OpenTodo è allora fisso, ognuno inserisce solo il proprio token e il webhook verso Docs si configura da solo. Il primo account richiede il codice di configurazione da \`docker compose logs opentodo\`. I backup includono i dati di OpenTodo; ripristinali con \`opentodo restore\` mentre OpenTodo è fermo (\`opentodo/README.txt\` nel backup).
`,"./it/paper.md":`# Originali cartacei (ASN, scatole)

I fogli che conservi ricevono un **numero di archivio (ASN)** e sono tenuti rigorosamente in ordine di numero – l'ordine per argomento sta in Docs.

- Metti un'etichetta "ASN 00123" sulla prima pagina prima della scansione: Docs legge il numero dal codice QR dell'etichetta (o dal suo testo). Un numero che ha già un altro documento, o un ASN diverso sul documento, non viene mai sovrascritto – Docs lo propone da controllare. Docs lo archivia da solo solo se è scritto come un'etichetta della sua serie e non molto oltre il numero successivo di questa; tutto il resto – l'"ASN 202512345" di un avviso di spedizione – lo propone da controllare. Oppure premi **Conserva il foglio** su un documento – Docs assegna il numero successivo.
- **Scatole:** una scatola (come fileee), per anno, per tipo o regole tue (ad esempio tag Auto → scatola Auto).
- **Etichette** in PDF per i fogli più comuni, una **data di distruzione** con promemoria. La data di distruzione si può sempre spostare più avanti; anticiparla o toglierla è una correzione con un motivo (resta nella cronologia), che un agente di IA può solo proporre.
- **Foglio separatore** per le scansioni in blocco di uno scanner centrale: si stampa da [Archiviazione › Carta](/settings/filing), vedi [Scansione](/help/scan).
- **Serie di numeri:** oltre alla serie predefinita, una serie per spazio o per scatolone con prefisso e formato propri – \`F-00012\` per l’azienda, \`PRIV 0007\` a casa. Ogni serie conta per conto suo; un numero non viene mai dato due volte, nemmeno dopo l’eliminazione di un documento. Un ASN letto o digitato male e poi tolto fa tornare indietro il numero successivo – mai su un'etichetta già stampata. Le etichette e *Conserva il foglio* usano la serie del documento; il foglio di etichette stampa la serie scelta.
- **Fogli ASN** invece delle etichette: un foglio con il codice QR del numero su entrambi i lati, messo davanti al documento prima della scansione (vedi [Scansione](/help/scan)). Stamparli fa contare i loro numeri come stampati, come per le etichette.
- Impostazioni: [Archiviazione › Carta](/settings/filing).
`,"./it/pay.md":`# Pagare e file bancari

Contratti e denaro sono compito dell’ERP: Docs è il luogo dove stanno i documenti. Un documento si collega a un contratto con un **tag** (ad esempio «Assicurazione auto»); Docs non tiene contratti, conti o registrazioni propri. Ciò che appartiene al documento resta in Docs.

## Pagare una fattura

- **Riconosciuto nel documento:** scadenza, importo, IBAN e beneficiario vengono letti e proposti come suggerimenti nella pila; le scadenze possono diventare [promemoria](/help/reminders).
- **Codice QR per l’app della banca** accanto a ogni fattura aperta: il **GiroCode** per i pagamenti in euro, la **QR-fattura svizzera** per CHF o EUR verso un IBAN svizzero o del Liechtenstein (indirizzo del beneficiario e riferimento QR o RF si inseriscono una volta sulla fattura). Beneficiario, IBAN, importo e causale si possono cambiare nel riquadro; il codice si aggiorna subito. **Leggi codice QR** porta nel riquadro una QR-fattura o un GiroCode stampato sulla fattura scansionata.
- **Controllo dell’IBAN** per tutti i paesi IBAN, offline: lunghezza, struttura e cifre di controllo; per 13 paesi (ad es. Francia, Italia, Spagna, Belgio, Polonia) anche il carattere di controllo del numero di conto. Nome della banca e BIC vengono dall’elenco bancario integrato (Germania, Austria, Svizzera, Francia, Italia, Spagna, Paesi Bassi, Belgio, Regno Unito e altri). Per gli IBAN tedeschi un amministratore può caricare il file dei codici bancari della Bundesbank (TXT da bundesbank.de) in [Amministrazione › Codici bancari](/admin/bank-codes); ha la precedenza e aggiunge la località.
- **Verifica leggera del beneficiario:** Docs confronta con i beneficiari delle tue fatture e avvisa quando un interlocutore noto ha all’improvviso un nuovo IBAN, o un IBAN noto un altro nome. La vera verifica del beneficiario la fa la tua banca.

Docs non paga e non registra nulla: paghi nell’app della banca, e il tag «pagato» (o il pulsante del workflow «Pagato») segna la fattura.

## I file bancari sono documenti

Estratti conto e file di pagamento da e per la banca restano in Docs come documenti:

- **Estratto conto:** camt.053 e camt.052 (XML), MT940 (\`.sta\`) e CSV dell’home banking (i formati comuni delle banche tedesche, austriache, svizzere, francesi, olandesi, italiane e spagnole).
- **File di pagamento:** pain.001 (bonifici SEPA), ad esempio prodotto dall’ERP.

Docs li riconosce al salvataggio e imposta il tipo di documento con **conto (IBAN)**, **periodo** o **data di esecuzione**, **totale** (uno per valuta, mai sommati) e **numero di movimenti**: si cercano e si taggano come qualsiasi altro documento. Aperti, si mostrano come **tabella** (data, importo, controparte, causale) invece che come XML o CSV; il file originale resta a un clic. Un CSV in un formato che Docs non conosce resta un normale documento CSV. Docs non registra e non riconcilia nulla.

## Fatture elettroniche

Una **fattura elettronica** – una XRechnung (XML) o un PDF con i dati della fattura allegati (ZUGFeRD, Factur-X) – porta con sé i suoi valori: numero, data della fattura, scadenza, importi lordo, netto e IVA con la valuta, il venditore con partita IVA e IBAN, i riferimenti dell'acquirente e dell'ordine, e se si tratta di una fattura o di una nota di credito. Docs li propone come valori **dalla fattura elettronica**, prima di ciò che legge nel testo: archiviare dalla pila li riprende, e sul documento **Riprendi** compila ciò che è ancora vuoto – un valore che hai impostato tu resta sempre. Una XRechnung senza PDF appare come **tabella** delle sue righe, imposte e totali; un PDF mantiene le sue pagine e mostra sotto i dati della fattura elettronica. Avvisi come «L'imponibile più l'imposta non dà l'importo lordo» compaiono sul documento, nella tua lingua. Docs non registra nulla. Per visualizzare, scaricare e inviare, Docs impagina una XRechnung senza PDF come **PDF** leggibile: venditore, destinatario, righe, imposte, totali, pagamento e note. Ogni pagina dice che Docs l’ha creata dall’XML; il file XML resta l’originale ed è la fattura che fa fede (**Originale** lo scarica).

## Valute

Ogni fattura conserva la sua **valuta** (EUR, CHF, GBP, …); gli importi compaiono con essa nel formato della tua lingua. Il GiroCode è solo per l’euro; la QR-fattura svizzera accetta CHF ed EUR.

## Paese e anno fiscale

In [Impostazioni](/settings) › Paese indichi dove presenti la dichiarazione dei redditi (senza impostazione Docs lo ricava dalla lingua). Le viste «Tasse anno scorso» e «Tasse quest’anno» seguono il suo **anno fiscale**: Regno Unito dal 6 aprile, Australia dal 1° luglio, Nuova Zelanda, India e Hong Kong dal 1° aprile, Sudafrica dal 1° marzo, altrove l’anno solare. Un IBAN di un altro paese riceve la nota «conto all’estero».
`,"./it/people.md":`# Persone, spazi, amministrazione

Ogni persona ha uno **spazio personale**; le **entità** (famiglia, azienda) hanno dei membri. Ogni spazio può essere condiviso in lettura o in scrittura, e ogni documento appartiene a un solo spazio. Impostazioni: [Generale](/settings).

## Accesso

- **Senza accesso** (\`DOCS_AUTH=none\`, configurazione \`examples/single.env\`): Docs funziona per una sola persona, solo su questa macchina.
- **Con accesso** (\`DOCS_AUTH=local\`): ogni persona ha un nome utente e una password (almeno 10 caratteri) e accede dalla scheda di accesso di Docs. \`DOCS_ADMIN_LOGIN\` e \`DOCS_ADMIN_PASSWORD\` nel \`.env\` creano il primo amministratore (una volta sola; poi cambia la password in Docs). L'accesso funziona solo via **https** ([Raggiungibile da fuori](/help/reach)).
- **Da internet** (\`DOCS_AUTH_PROXY=authelia\`): gli stessi account accedono sulla pagina di Authelia, con un secondo fattore. Con \`external\` (ad esempio Authentik) le persone vengono da quel servizio.
- **Con un account presso un servizio di accesso** (OpenID Connect, \`DOCS_OIDC_ISSUER\`): se è attivo sul server, la scheda di accesso mostra anche *Accedi con …* (Pocket ID, Authentik, un account aziendale). Collega il tuo account una volta in [Impostazioni › Generale](/settings) › Accesso con *Collega* e la tua password di Docs; la password resta valida. Un accesso di questo tipo dura 12 ore, salvo diversa impostazione.
- Dopo alcune password sbagliate per un nome utente da un indirizzo (o molte da un indirizzo) ogni nuovo tentativo da lì attende di più, fino a 15 minuti; da un altro indirizzo l’account funziona ancora, quindi nessuno può bloccarlo. Questo resiste a un riavvio.
- **App e strumenti di IA:** l’app desktop (modalità server) riceve una **chiave del dispositivo** dopo la tua conferma – può solo caricare file nel tuo spazio personale. Gli strumenti di IA raggiungono Docs tramite MCP con una chiave che ha i tuoi permessi; eliminare, spostare, condividere, cambiare i diritti e gli altri strumenti segnati come proposte diventano proposte che confermi, le altre modifiche vengono eseguite direttamente, gli strumenti solo per persone vengono rifiutati. Il Docs proprio dell’app desktop (*Solo questo computer*) richiede la sua chiave di installazione a ogni richiesta. Vedi [App desktop](/help/desktop) e [IA](/help/ai).

![Modi di accesso: scheda di accesso, servizio di accesso, chiave del dispositivo, chiave di installazione, chiave MCP](/help/signin-paths.png)

## Password e sessioni

- **Nuova persona:** un amministratore la crea in [Amministrazione › Persone](/admin/people) con nome, nome utente ed e-mail. Una password data lì è monouso: la persona sceglie la propria al primo accesso. Senza password, scegli **Reimposta password** per ottenerne una monouso.
- **Impostare una password** per un’altra persona richiede la tua password. Con Authelia ogni persona ha bisogno di un indirizzo e-mail.
- **Cambiare la propria password:** [Impostazioni › Generale](/settings) › Cambia password. Gli altri tuoi dispositivi vengono disconnessi.
- **Esci** chiude questa sessione; **Esci ovunque** chiude le sessioni su tutti i tuoi dispositivi (ad esempio dopo aver perso un telefono). Se hai effettuato l'accesso tramite Authelia, esci anche da lì.
- **Uscire con scansioni in attesa:** Docs chiede prima: inviarle ora, tenerle per te (partono solo al tuo prossimo accesso, mai con un altro account) o eliminarle. Il dispositivo dimentica anche il tuo link di invio e la scansione iniziata.
- **Dimenticata:** un amministratore sceglie **Reimposta password** presso la persona in [Amministrazione › Persone](/admin/people) e conferma con la propria password. Docs mostra una sola volta una **password monouso** – da consegnare di persona. Le sessioni della persona terminano; al prossimo accesso imposta prima una nuova password.
- **Nessun amministratore riesce più ad accedere:** sul server \`docker compose exec docs python -m app.auth set-password <login>\`.
- Non esiste un reset via mail.

## Amministrazione

Gli amministratori hanno una propria voce di menu **Amministrazione** (accanto alle Impostazioni, sul telefono in *Altro*): [Persone](/admin/people) (creare, amministratore, attivo, reimpostare la password), [IA](/admin/ai), [Backup](/admin/backup), [Importazione](/admin/import), [Quarantena](/admin/quarantine), [App](/admin/apps), [Codici bancari](/admin/bank-codes) e [Lingue del riconoscimento testo](/admin/ocr-languages). Ricevono i messaggi su backup e integrità. Resta sempre almeno un amministratore attivo.

Con più di una persona solo gli amministratori creano, modificano ed eliminano **tag, corrispondenti, tipi di documento e flussi di lavoro** comuni; tutti li usano. Il registro mostra a ciascuno solo le voci di documenti e spazi che può leggere.

## Gruppi

I gruppi rendono più semplice organizzare gli accessi quando le persone sono tante: in [Amministrazione › Persone](/admin/people) › **Gruppi** un amministratore crea un gruppo (nome, descrizione), aggiunge o toglie persone e dà al gruppo il diritto di **lettura** o **scrittura** sulle entità. Ogni membro riceve quell'accesso; se qualcuno ha anche un diritto proprio, conta il più alto. Togliere una persona da un gruppo (o eliminare il gruppo) le toglie l'accesso subito: elenchi, ricerca, Chiedi, conteggi, esportazione e l'agente seguono immediatamente.

- Uno **spazio personale** lo apre a un gruppo solo il suo proprietario: [Impostazioni › Generale](/settings) › lo spazio › *Condividi con un gruppo*.
- **Servizio di accesso davanti:** con \`DOCS_AUTH_PROXY=external\` (per esempio Authentik) un gruppo può *prendere i membri dal servizio di accesso*: chi è lì nel gruppo con lo stesso nome è membro in Docs, verificato a ogni accesso. Con \`authelia\` fa fede Docs, che scrive i nomi dei gruppi nel file utenti di Authelia (utilizzabili nelle sue regole di accesso).
- **OpenID Connect:** con \`DOCS_OIDC_ISSUER\` i gruppi possono prendere i membri anche da quel servizio; chi è nel gruppo degli amministratori (\`docs-admins\`) diventa amministratore. Entrambe le cose vengono verificate a ogni accesso.
- **I diritti finiscono subito:** togliere una persona da un gruppo, un gruppo da uno spazio o un membro da uno spazio ha effetto immediato; *Annulla* restituisce il diritto.
- **Limite con un servizio di accesso davanti:** dopo *Esci ovunque* o un ripristino della password Docs rifiuta le sessioni del servizio che ha già visto. Una sessione che Docs non ha mai visto (accesso fatto al servizio, Docs non ancora aperto) resta valida finché non scade presso il servizio (Authelia: \`session.expiration\` e \`inactivity\`).
`,"./it/reach.md":"# Raggiungibile da fuori\n\n![Vie di accesso: porte e indirizzi, reverse proxy, servizio di accesso, Docs, servizi, servizi cloud](/help/architecture.png)\n\nPrincipio: **aprire il meno possibile.** Ogni porta viene pubblicata solo sull'indirizzo indicato per lei nel `.env`. Docker scavalca il firewall della macchina (le regole di ufw non valgono), quindi questo indirizzo è il vero limite – per l'app mai `0.0.0.0`.\n\n| Configurazione | Aperto verso internet | Fuori casa |\n|---|---|---|\n| `single.env` | niente | – |\n| `team-lan.env` | niente | VPN |\n| `team-full.env` | 443 invio, 25 mail | VPN; invio, mail |\n| `exposed-caddy.env` | 443 app con Authelia | ovunque |\n| `exposed-npm.env` | 443 app con Authelia | ovunque |\n\n## Come si collegano le parti\n\nL’immagine qui sopra, dall’esterno verso l’interno:\n\n- **Porte:** ognuna ha il suo indirizzo in `.env`: 443 (e 80) per i siti pubblici del proxy, 8443 per il sito della rete di casa sull’indirizzo LAN, 25 per il ricevitore di posta. La porta propria dell’app (8090) e la porta di invio (8091) restano su `127.0.0.1`.\n- **Reverse proxy:** Caddy o Nginx Proxy Manager riceve l’https e lo passa a Docs – per l’app pubblica solo dopo il sì di Authelia, insieme al segreto condiviso `DOCS_PROXY_SECRET`.\n- **Docs** serve l’app, l’API, MCP per gli strumenti di IA e i caricamenti dell’app desktop. La porta di invio e il ricevitore di posta non hanno rete verso Docs: consegnano i file tramite un socket Unix che accetta solo invii. Il container dell’agente raggiunge Docs allo stesso modo, tramite un proprio socket e con una chiave di breve durata.\n- **All’interno:** la sandbox, l’antivirus e il lettore IA stanno in una rete senza internet; solo Docs raggiunge il database. I servizi fuori dalla tua rete (fornitori di IA, Microsoft 365, WebDAV, caselle di posta) vengono usati solo dove li configuri.\n- Ogni impostazione è una riga in `.env`; l’elenco completo è in `.env.example` e nel README.\n\n## Nella rete di casa (Caddy)\n\nDocs fa accedere solo via **https**; via http semplice verso il server risponde \"https richiesto\". Caddy (profilo `caddy`) dà alla rete di casa un indirizzo proprio:\n\n1. Nel `.env`: `DOCS_LAN_SITE=on`, `DOCS_LAN_HOST=docs.home.arpa` e `DOCS_LAN_BIND=` l'indirizzo di questa macchina nella rete di casa (`hostname -I`, ad esempio `192.168.178.20`).\n2. Nel DNS del router (o nel file hosts di ogni dispositivo): `docs.home.arpa` → questo indirizzo.\n3. Apri `https://docs.home.arpa:8443`. Il certificato viene dall'autorità di certificazione propria di Caddy; installa una volta il suo certificato radice su ogni dispositivo. Prendilo con `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`; Android: *Impostazioni › Sicurezza › Installa certificato › Certificato CA*; iPhone: apri il file, installa il profilo, poi attivalo in *Generali › Info › Impostazioni certificati attendibili*; Windows e macOS: importalo come autorità radice attendibile.\n\nQuesto sito ha una porta propria (8443), pubblicata solo sull'indirizzo della rete locale. Non si fida dell'indirizzo del client: dietro Docker rootless, Docker Desktop, Podman o IPv6 ogni connessione può sembrare provenire dalla rete di casa.\n\nSolo in una rete di cui ti fidi completamente: `DOCS_INSECURE_COOKIE=1` permette l'accesso via semplice `http://<macchina>:8090` – password e sessione sono allora leggibili lungo il percorso.\n\n## Fuori casa con una VPN\n\nLa VPN la configuri tu; a Docs non serve nulla:\n\n- **Fritzbox / router con WireGuard:** nella Fritzbox \"VPN (WireGuard)\", collega il telefono con il codice QR. Il telefono può attivare la VPN da solo quando non è sul Wi-Fi di casa.\n- **Tailscale o Headscale:** sul telefono e sulla macchina Docker. Il sito della rete di casa ascolta solo sull'indirizzo locale: fai annunciare alla macchina la rete di casa come subnet route, oppure metti in `DOCS_LAN_BIND` il suo indirizzo Tailscale.\n\nSe Docs non è raggiungibile (VPN spenta, nessuna rete), l'app si apre comunque e chiede della VPN. Le scansioni attendono sul dispositivo; se la porta di invio è pubblica (`DOCS_INTAKE_URL`), l'app le tenta anche tramite il tuo link di invio personale, e l'avviso dice che arrivano lì solo dopo che una ci è arrivata.\n\n## Solo la porta di invio pubblica\n\nLa porta di invio accetta scansioni e file con un codice personale e non mostra nulla:\n\n1. Nel `.env`: profili `intake,caddy`, `DOCS_INTAKE_SITE=on`, `DOCS_INTAKE_HOST=in.your-domain.com`, `DOCS_INBOX_TOKEN=` (lungo, casuale), `DOCS_INTAKE_URL=https://in.your-domain.com`, `DOCS_PROXY_BIND=0.0.0.0`.\n2. Nel DNS: `in.your-domain.com` → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina Docker.\n3. Caddy ottiene il certificato da solo. Il tuo link personale è in [Impostazioni › Fonti](/settings/sources).\n\nLa porta di invio stessa resta su `127.0.0.1` (`DOCS_INTAKE_BIND`); solo Caddy la raggiunge. Non sta mai dietro il servizio di accesso – il codice personale è la chiave.\n\n## L'intera app su internet (Authelia)\n\nSolo con un servizio di accesso davanti: **Authelia** (profilo `authelia`) chiede la password **e** un secondo fattore (app di autenticazione o passkey) prima che si possa raggiungere qualsiasi cosa di Docs. A casa resta la scheda di accesso di Docs – stesso account, stessa password.\n\n1. Parti da `examples/exposed-caddy.env`: `DOCS_AUTH=local`, `DOCS_AUTH_PROXY=authelia`, `DOCS_PUBLIC_SITE=on`, `DOCS_FORWARD_AUTH=authelia`, gli host `DOCS_APP_HOST` (l'app) e `DOCS_AUTH_HOST` (la pagina di Authelia) sotto un unico dominio `DOCS_AUTH_DOMAIN`, più `DOCS_ADMIN_LOGIN`, `DOCS_ADMIN_PASSWORD`, `DOCS_ADMIN_EMAIL`.\n2. DNS di entrambi gli host → il tuo indirizzo pubblico; nel router le porte 80 e 443 verso la macchina. Poi `docker compose up -d`; le chiavi di Authelia si creano da sole.\n3. Apri l'indirizzo dell'app, accedi sulla pagina di Authelia come amministratore e configura il secondo fattore. Authelia invia un codice di conferma: per mail se `DOCS_AUTH_SMTP_*` è impostato, altrimenti in un file – il primissimo lo leggi sul server con `docker compose exec docs cat /authelia/notify/notification.txt`.\n\nSenza servizio di accesso (`DOCS_FORWARD_AUTH=off`) il sito pubblico rifiuta ogni richiesta. I tunnel tramite servizi di terzi (ad es. Cloudflare) non sono previsti: rompono la cifratura.\n\n**Due cose proteggono l’accesso:**\n\n- `DOCS_PROXY_SECRET` (crealo con `openssl rand -hex 32`): solo il passaggio di accesso di Caddy o NPM lo invia a Docs, e Docs accetta una persona dal proxy solo insieme a esso. Un host proxy senza lo snippet di Authelia mostra quindi la scheda di accesso invece di consegnare l’account di qualcuno. Senza il segreto Docs non si avvia in questa configurazione.\n- Un dominio proprio per Authelia: `DOCS_AUTH_DOMAIN=docs.example.com` con il portale su `auth.docs.example.com`. Ogni sito sotto il dominio del cookie riceve il cookie di accesso di Authelia, quindi non `example.com` se lì gira anche altro.\n\n**Quanto dura un accesso:** `DOCS_AUTH_INACTIVITY` (predefinito 1h senza richieste), `DOCS_AUTH_EXPIRATION` (al massimo 12h), `DOCS_AUTH_REMEMBER_ME` (3d con «ricordami»; `-1` lo disattiva). Quando un accesso è scaduto, l’app installata va da sola alla pagina di Authelia e poi torna alla pagina in cui era.\n\n**Link con una propria chiave:** l’abbonamento al calendario (`/calendar/…`) e i pulsanti nei promemoria (`/act/…`) passano Authelia, così il calendario del telefono può scaricare le scadenze anche da fuori. Docs firma questi link e scadono; chi ne ha uno può usarlo: rinnova il link del calendario in [Impostazioni › Promemoria](/settings/reminders) se è finito in mani sbagliate. Qualche settimana prima che il link del calendario scada, Docs te lo ricorda.\n\n## Persone con Authelia\n\nNessuno modifica file: Docs gestisce le persone e scrive da sé l'elenco utenti di Authelia.\n\n- **Primo amministratore:** dal `.env` al primo avvio.\n- **Creare, disattivare, rendere amministratore:** [Amministrazione › Persone](/admin/people), come sempre. Disattivata significa nessun accesso, né dalla scheda di accesso né tramite Authelia; le sessioni aperte terminano.\n- **Password:** una sola password per entrambe le vie. Un cambio, o un reset da parte di un amministratore (password monouso), vale per entrambe insieme.\n- **Secondo fattore:** ogni persona lo configura sulla pagina di Authelia (link in [Impostazioni › Generale](/settings)). Senza mail gli amministratori trovano i codici in Amministrazione › Persone › **Messaggi di accesso** e li consegnano di persona.\n- **In Docs:** spazi, entità, appartenenze, amministratori. **In Authelia:** il secondo fattore e l'accesso da fuori.\n- **Indirizzo e-mail:** serve per ogni persona, perché Authelia vi invia i codici del secondo fattore.\n- **Reimpostazione, disattivazione, «Esci ovunque»:** Docs chiude anche le sessioni Authelia che ha visto. Limite: Authelia non dice a Docs quando una sessione ha fatto l’accesso; Docs si basa su quando l’ha vista per la prima volta. Una sessione mai arrivata prima a Docs, e il suo uso su altri siti dello stesso dominio del cookie, durano finché Authelia non le chiude: tieni «ricordami» breve.\n- **Altri servizi:** Authentik (come nella Werkbank) con `DOCS_AUTH_PROXY=external` e `DOCS_FORWARD_AUTH=authentik` – le persone sono allora gestite in Authentik e Docs riprende ciascuna alla sua prima visita. Una directory utenti con interfaccia web come LLDAP (container a sé) può stare dietro Authelia o Authentik.\n\n## Nginx Proxy Manager\n\nProfilo `npm` (modello `exposed-npm.env`), gestito nel browser su `http://127.0.0.1:81` sulla macchina (da altrove: `ssh -L 81:127.0.0.1:81 <macchina>`). Il suo primo accesso `admin@example.com` / `changeme` è noto pubblicamente – cambia subito e-mail e password. Poi tre proxy host, ciascuno con \"Request a new SSL Certificate\", \"Force SSL\" e \"HSTS\", e in *Advanced* il testo del file della cartella `npm/`:\n\n| Host | Inoltra a | Advanced |\n|---|---|---|\n| app | `docs`, 8080 | `docs-advanced.conf` |\n| Authelia | `authelia`, 9091 | `auth-advanced.conf` |\n| invio | `intake`, 8091 | `intake-advanced.conf` |\n\nIl configuratore della homepage elenca questi proxy host con i tuoi nomi, il testo per *Advanced* pronto da copiare.\n\n`docs-advanced.conf` invia anche `DOCS_PROXY_SECRET` (`authelia-init` lo scrive per NPM dal `.env`). Usalo su ogni host proxy verso `docs` che passa da Authelia; un host senza di esso non può indicare nessuna persona.\n\nNPM serve ogni host sulla sua porta pubblica 443; un host per la rete di casa sarebbe quindi raggiungibile anche da internet. A casa usa l'indirizzo di Authelia, oppure scegli Caddy, che serve la rete di casa su una porta propria.\n\n## Condividere dal telefono\n\nAndroid: l'app installata e l'app di invio installata compaiono nel menu di condivisione (Chrome, Edge, Samsung Internet; non Firefox); ciò che è condiviso attende sul telefono finché Docs o la porta di invio sono raggiungibili. iPhone: un comando rapido che ogni persona crea una volta con il proprio link di invio; serve solo la porta di invio, nessuna VPN. Passo per passo: [Scansionare con telefono e PC › Condividere dal telefono](/help/scan#condividere-dal-telefono).\n","./it/reminders.md":`# Promemoria

In [Impostazioni › Promemoria](/settings/reminders) scegli dove ti raggiungono i promemoria: e-mail, push sul telefono, Telegram, WhatsApp, ntfy, webhook. C'è anche un **calendario sottoscritto** per il telefono con tutte le scadenze aperte.

- Telegram, WhatsApp, ntfy e i webhook passano da server di altri; per questo lì i messaggi sono **brevi** per impostazione predefinita (senza titolo, importo o nomi).
- Chi riceve un promemoria è indicato nel campo **A** (vedi sotto); ognuno lo riceve sui propri canali, nella lingua in cui usa Docs (scelta in Impostazioni › Generale; fino ad allora la lingua dell'installazione, \`DOCS_LANGUAGE\`).
- Anche un backup pianificato non riuscito raggiunge così gli amministratori.
- L'indirizzo del calendario è la chiave di queste date: tienilo per te. Vale un anno (la pagina mostra fino a quando); **Nuovo indirizzo del calendario** ne crea uno nuovo in qualsiasi momento e il vecchio smette subito di funzionare.

## Telegram: il tuo ID chat

Telegram è disponibile quando l’amministrazione ha creato un bot (in Telegram con [@BotFather](https://t.me/BotFather)) e impostato il suo token come \`DOCS_TELEGRAM_TOKEN\`. L’**ID chat** dice al bot a chi scrivere:

1. Apri il bot in Telegram (il nome te lo dice l’amministrazione) e mandagli **/start**. Un bot può scrivere solo a chi gli ha scritto per primo.
2. Trova il tuo ID chat, un numero come \`123456789\`. L’amministrazione lo vede dopo il tuo /start in \`https://api.telegram.org/bot<token>/getUpdates\` (\`"chat":{"id":…}\`). In alternativa un bot come @userinfobot te lo risponde – è un altro servizio, che quindi conosce il tuo account Telegram.
3. Inserisci il numero in [Impostazioni › Promemoria](/settings/reminders) › Telegram e premi **Prova**.

Per un gruppo: aggiungi il bot al gruppo, scrivi qualcosa e usa l’ID del gruppo (inizia con un meno, ad es. \`-100123456789\`).

## Promemoria su un documento

Su ogni documento, **Ricorda** imposta un promemoria per un giorno: con un breve messaggio e il campo **A**. Docs lo invia quel giorno a partire dalle 8. Una risposta a una lettera può portare il proprio promemoria per la scadenza.

## A: chi riceve un promemoria

Il campo **A** esiste per i promemoria su un documento e per il passo «Ricorda» dei flussi di lavoro.

- **Persone:** tu e le persone con cui condividi uno spazio (amministratori: tutti).
- **Uno spazio:** *tutti con diritto di lettura* oppure *solo chi può scrivere*.
- **Un gruppo:** i suoi membri.
- **Lo spazio del documento** (flussi di lavoro): le persone dello spazio in cui si trova il documento.
- Vuoto: chi l'ha creato. I flussi forniti con Docs vanno, come prima, a tutti quelli che possono scrivere nello spazio.

Docs stabilisce i destinatari al momento dell'invio: chi nel frattempo ha lasciato un gruppo o uno spazio non riceve nulla, chi si è aggiunto lo riceve. Chi è indicato due volte (direttamente e tramite un gruppo) lo riceve una volta sola. Del documento vengono informate solo le persone che possono leggerlo; una persona senza diritto di lettura viene rifiutata già al salvataggio. Per ricordare ad altri serve il diritto di scrittura nello spazio del documento; per sé stessi basta quello di lettura. Gli agenti propongono soltanto i promemoria.

## Scadenze e appuntamenti dal testo

Oltre alla scadenza di pagamento, Docs legge dal testo di un documento i **termini di disdetta**, i **termini di ricorso**, le **date di scadenza** (documento d’identità, garanzia, fine contratto) e gli **appuntamenti** con l’ora, secondo regole («valido fino al», «termine di disdetta: entro il», «appuntamento il … alle 10:30», «entro un mese» contato dalla data della lettera). Compaiono sulla pagina del documento e nei dettagli della pila con ✓ trovato o ? da verificare.

- **Crea promemoria** crea un promemoria alcuni giorni prima (due settimane prima di un termine di disdetta, un mese prima di una scadenza, una settimana prima di un termine di ricorso, un giorno prima di un appuntamento) per le persone in **A**; poi compare anche nell’abbonamento al calendario. × scarta una voce; non torna quando il documento viene riletto.
- **Cerca di nuovo** rilegge il testo; **con IA** interroga anche il modello linguistico (ciò che trova è segnato con ✦ e di solito va verificato).
- Documenti esistenti: **Cerca ora** in [Impostazioni › Promemoria](/settings/reminders) li esamina tutti in background, secondo regole, e se vuoi anche con IA (una richiesta per documento).
`,"./it/scan.md":`# Scansionare con telefono e PC

In [Scansiona](/scan) fotografi la carta; Docs trova gli angoli, raddrizza e ritaglia. Puoi regolare la cornice con la lente e scegliere un filtro (colore, grigio, bianco e nero). Più pagine diventano un unico PDF. Docs toglie le ombre e distende i fogli piegati o ondulati. Se il bordo del foglio non è chiaro, sulla pagina compare **Controlla angoli**: toccalo e sposta gli angoli se serve. La tua foto resta sempre conservata. Con più pagine **Raddrizza, avanti** porta alla prossima dubbia; con ‹ › le scorri tutte. Tutte le pagine ricevono lo stesso bianco. Se il foglio è tagliato al bordo della foto, o la foto è sfocata o troppo scura, Docs ne chiede un’altra: **Rifai la foto** sostituisce solo quella pagina. Puoi anche lasciarla; ciò che manca resta bianco. **Serie** è per molti fogli: tieni la fotocamera sopra; Docs scatta appena un foglio è fermo e chiaro nell’immagine e continua in sottofondo. Tutte le pagine formano un documento finché tocchi **Documento successivo**, che lo archivia. Solo una pagina con un problema si fa sentire. Con i fogli piegati la cornice mostra la piega; anche i piccoli punti bianchi sui lati si spostano, un doppio tocco ne toglie uno.

- **Scatta foto** apre la fotocamera del telefono (nelle viste incorporate a volte la galleria).
- **Fotocamera dal vivo** (al PC) mostra l'immagine della fotocamera direttamente nella pagina e resta aperta per più pagine.
- **Sul PC:** trascina le foto nel riquadro o usa la webcam.
- Senza connessione le scansioni aspettano sul dispositivo e vengono caricate dopo. Se Docs ne rifiuta una (troppo grande, link non più valido …), resta con il motivo in **Scansioni in attesa** su questa pagina: riprova, salva come PDF o elimina.
- Le foto originali sono conservate accanto al PDF; i loro metadati (EXIF) solo se lo scegli.

## Codice QR di uno scontrino

**Scansiona codice QR** in [Scansiona](/scan) legge il codice QR di uno scontrino: con la fotocamera dove il browser lo consente, altrimenti da un'immagine che scegli.

- **Un link a uno scontrino digitale:** Docs mostra l'indirizzo (l'host) e **Scarica scontrino**. Solo quel clic scarica lo scontrino: una richiesta verso l'esterno, solo via https, mai verso un indirizzo della tua rete (nemmeno dopo un reindirizzamento), al massimo 20 MB. Un PDF o un'immagine arriva nella tua pila come un caricamento (con il link come origine); una pagina web diventa un PDF se l’amministratore ha configurato la conversione PDF (la pagina stessa resta come originale), altrimenti attende in quarantena come ogni file HTML.
- **Il codice TSE di uno scontrino tedesco** (KassenSichV, stampato sugli scontrini cartacei): Docs lo legge senza alcuna richiesta: data e ora, importi lordi per aliquota IVA, totale, contanti o carta e i numeri della TSE. Uno scontrino scansionato o caricato con questo codice riceve data, totale e il tipo *Scontrino* come suggerimenti trovati; un valore che hai impostato resta. La firma del codice non viene verificata.

## Condividere dal telefono

### Android

Docs installato (e l'app di invio installata) compaiono nel menu di condivisione delle altre app: galleria, gestore file, app di posta, visualizzatore PDF. Funziona in **Chrome**, **Edge** e **Samsung Internet**: installa l'app in quel browser (*Installa app* o *Aggiungi a schermata Home*) e aprila una volta con la connessione. **Firefox per Android non può**: non supporta le app web come destinazione di condivisione (Web Share Target); per questo installa Docs con uno degli altri browser, anche se per il resto usi Firefox.

Docs accetta tutti i tipi di file che archivia: PDF, immagini (anche HEIC), file Office e OpenDocument, testo, CSV, email (\`.eml\`, \`.msg\`), ZIP e file CAD. Programmi e script non vengono offerti. Ogni file diventa un documento a sé e passa gli stessi controlli di un caricamento (antivirus, sandbox, quarantena). Docs legge da sé il testo di PDF, immagini, email e file Office; un PDF con password aspetta che tu lo apra una volta (vedi [Cercare, filtrare, chiedere](/help/documents)).

**App completa (*Condividi › Docs*):**

- I file condivisi vengono prima trattenuti sul telefono, poi Docs si apre con una breve finestra: **titolo** (per un solo file), **etichette**, **spazio** (predefinito: la pila del tuo spazio personale). *Invia* invia con questi dati, *Invia così* senza. **Chiudere la finestra (o *Più tardi*) non invia nulla:** la condivisione resta in **Scansioni in attesa** come "Condiviso – non ancora inviato", con *Invia* ed *Elimina*.
- **Senza connessione** (VPN spenta, nessuna rete): la condivisione attende in **Scansioni in attesa** nella pagina [Scansiona](/scan) e viene caricata appena Docs è di nuovo raggiungibile. Non si perde nulla.
- **Disconnesso o accesso scaduto:** la condivisione attende anch'essa e viene caricata dopo l'accesso, solo con l'account dell'ultima persona che ha effettuato l'accesso su questo telefono, mai con quello di altri. Se nessuno aveva effettuato l'accesso, alla prossima persona che accede viene chiesto se i file sono suoi: *Sì, mio*, *No, non è mio* (restano per la persona successiva) o *Elimina*.
- **Un testo o un link condiviso** senza file (per esempio con *Condividi* del browser) diventa una **nota**: un piccolo documento di testo con il testo e il link, ricercabile come ogni documento. Il testo che accompagna dei file (per esempio l'oggetto di una email) non viene archiviato; dai piuttosto un titolo al documento nella finestra.

**App di invio (*Condividi › Docs intake*):** il link di invio personale installato è una destinazione di condivisione a sé, utile fuori casa quando è aperta solo la porta di invio. Una breve finestra nomina i file: *Invia* li manda nel tuo spazio personale (appena c'è connessione; né etichette né spazio), *Elimina* li toglie dal telefono; chiudere non invia nulla – restano in **Scansioni in attesa**, non ancora inviati, con *Invia* ed *Elimina*. Anche qui il testo condiviso diventa una nota.

**Sicurezza:** viene accettato solo ciò che arriva dal menu di condivisione (non il modulo di un altro sito web), e la finestra indica da quale app vengono i file – oppure che un’app o una pagina non lo dice; invia solo ciò che hai appena condiviso tu. I file che Docs non accetterebbe (un tipo che non archivia, o più grandi del suo limite) sono segnalati nella finestra e non vengono mai inviati; per loro c’è solo *Elimina*. Ciò che condividi dopo essere uscito resta tuo: non viene mai offerto alla persona successiva che accede su questo telefono.

### iPhone e iPad: il tuo comando rapido

Apple non ammette le app web nel menu di condivisione (le app web di Safari non possono essere destinazione di condivisione). Ogni persona crea invece una volta un **comando rapido** nell'app *Comandi Rapidi* di Apple, con dentro il proprio link di invio; per questo non c'è un comando rapido già pronto da scaricare. Il link è la chiave della tua pila: non condividere mai il comando rapido né il link.

I nomi delle azioni sono indicati in inglese tra virgolette, con una descrizione; li trovi così anche nella ricerca delle azioni di *Comandi Rapidi* se l'iPhone è in inglese, altrimenti cerca la funzione descritta.

**Cosa invia il comando rapido:** \`POST\` al tuo link di invio \`https://<indirizzo di invio>/i/<il tuo codice>\` (esattamente il link, senza aggiunte), corpo della richiesta *Modulo* (multipart), campo \`files\` di tipo *File*. Docs risponde \`{"accepted": 1, "errors": []}\`; un file non accettato compare in \`errors\` con \`status\` e \`message\` (\`202\` = trattenuto in quarantena, \`409\` = già archiviato, \`422\` = rifiutato, per esempio un programma). Per richiesta al massimo 20 file e 100 MB per file (impostabile dall'amministratore: \`DOCS_INTAKE_MAX_FILES\`, \`DOCS_MAX_UPLOAD_MB\`), circa 30 richieste al minuto (\`DOCS_INTAKE_PER_MINUTE\`).

1. In Docs apri [Impostazioni › Fonti](/settings/sources) e copia il tuo **link di invio**. Se non c'è un link, l'amministratore non ha reso pubblica la porta di invio (\`DOCS_INTAKE_URL\`, vedi [Raggiungibile da fuori](/help/reach)).
2. Apri l'app *Comandi Rapidi*, scheda *Comandi rapidi*, tocca **+** (nuovo comando rapido) e chiamalo "Invia a Docs".
3. Tocca la **ⓘ** (dettagli) in basso e attiva **"Show in Share Sheet"** (mostra nel foglio di condivisione). In alto il comando rapido ora inizia con il blocco di input ("Receive … input from Share Sheet"): tocca i tipi e lascia attivi solo **immagini**, **PDF** e **file** ("Images", "PDFs", "Files"). Per il caso senza input ("If there's no input") scegli "Stop and Respond" (fermati).
4. Aggiungi l'azione **"Text"** (testo) e incolla il tuo link di invio, per esempio \`https://in.example.com/i/AbCdEf…\`.
5. Aggiungi l'azione **"Repeat with Each"** (ripeti per ogni elemento) e scegli **"Shortcut Input"** (l'input del comando rapido). Così ogni file condiviso va in una richiesta propria: uno o molti funzionano allo stesso modo.
6. Dentro la ripetizione aggiungi **"Get Contents of URL"** (ottieni i contenuti di un URL): come URL la variabile **"Text"** (del passo 4). Tocca la freccia (mostra altro): **metodo** *POST*, **corpo della richiesta** ("Request Body") *"Form"* (modulo), aggiungi campo › **"File"**, chiave \`files\`, valore la variabile **"Repeat Item"** (l'elemento della ripetizione).
7. Facoltativo, dopo la ripetizione: **"Show Notification"** (mostra notifica) con la variabile **"Repeat Results"** (risultati della ripetizione): mostra la risposta di Docs per ogni file (\`"accepted":1\` = arrivato).
8. **Prova:** nell'app *File* condividi un piccolo PDF › *Invia a Docs*. La notifica mostra \`"accepted":1\` e il documento è nella tua [pila](/). La prima volta iOS chiede se il comando rapido può collegarsi al tuo indirizzo di invio: consenti.

- **Più file insieme:** selezionali e condividi una volta; la ripetizione li invia uno dopo l'altro. Più di circa 30 file in un minuto: alcuni vengono respinti con "Too many requests"; condividili di nuovo un minuto dopo.
- **Senza connessione** il comando rapido fallisce ("Get Contents of URL" segnala un errore) e **non resta nulla in attesa**: a differenza delle app, un comando rapido non ha coda. Condividi più tardi, oppure apri il link di invio in Safari: l'app di invio trattiene scansioni e file senza rete e li invia dopo.
- **Nuovo link di invio** (in [Impostazioni › Fonti](/settings/sources), per esempio perché il vecchio è stato divulgato): il vecchio link smette subito di funzionare; sostituiscilo nell'azione "Text" del comando rapido.
- **Foto:** iOS condivide le foto HEIC così come sono; Docs le archivia. Una lettera ripresa con la fotocamera si condivide meglio come PDF (nell'app *File*: *Scansiona documenti*).

## Scanner centrale: posta comune

Un amministratore segna una cartella sorgente come **posta comune** in [Impostazioni › Fonti](/settings/sources) (per esempio la cartella in cui scrive lo scanner dell'ufficio). Docs legge il **destinatario** nel blocco dell'indirizzo di ogni lettera e lo confronta con le persone e le entità che conosce e con le grafie già imparate.

- **Sicuro** (un nome corrisponde chiaramente, nessun altro): il documento va direttamente nello spazio di quella persona o entità; nessun altro lo vede.
- **Incerto:** aspetta nella **[posta comune](/shared-inbox)**. Un clic su *A …* lo assegna (con annulla); Docs impara come è scritto quel destinatario nel blocco dell'indirizzo (per esempio «Familie S.») – mai le righe del mittente – e dopo due assegnazioni uguali invia lì queste lettere da solo.
- **Destinatario sbagliato:** sul documento, *Destinatario sbagliato* lo rimanda nella posta comune; in seguito lettere simili aspettano sempre lì.
- Chi vede la posta comune si imposta: **solo amministratori** (predefinito) o **tutti i membri**. Nessun altro vede mai i suoi documenti.

## Scansioni in blocco: fogli separatori

Stampa il **foglio separatore** da [Impostazioni › Archiviazione › Carta](/settings/filing) (sette lingue; il codice è su entrambi i lati) e inseriscilo tra i documenti nell'alimentatore dello scanner. Con **Dividi ai fogli separatori** su una fonte ([Impostazioni › Fonti](/settings/sources); disattivato di base, anche per le fonti esistenti) ogni serie di pagine tra due fogli diventa un documento – con l'ingresso comune ognuno trova il proprio destinatario. I fogli vengono tolti; la scansione in blocco resta come documento sorgente (archiviato) ed è collegata ai nuovi documenti. Un'etichetta ASN sulla prima pagina di un documento viene letta dal suo codice QR.

- **Fogli ASN** ([Impostazioni › Archiviazione › Carta](/settings/filing)): fogli separatori che portano anche un numero; messo un foglio davanti a un documento, una fonte con *Dividi ai fogli separatori* attivo (o **Ai fogli separatori** nella finestra Pagine) lo separa lì e gli dà quell’ASN – senza etichetta da incollare. Senza divisione, il documento riceve il numero e il foglio resta al suo interno come prima(e) pagina(e). Ogni foglio ha il suo numero su entrambi i lati; stampa solo fronte o fronte-retro, il retro vuoto di un foglio stampato solo fronte viene tolto.
- **Togliere le pagine vuote** su una fonte toglie le pagine senza testo e con immagine vuota (i retri di una scansione fronte-retro); la scansione stessa resta invariata come documento sorgente. Una pagina vuota in mezzo a una lettera si può togliere anche a mano in **Pagine**.

## Cartella di consegna personale

Con **Cartelle di consegna personali** attivo (amministratori, [Impostazioni › Fonti](/settings/sources)) Docs crea \`/consume/personal/<login>/\` per ogni persona attiva. Ciò che vi arriva – per esempio da un profilo dello scanner «Scansione per Anna» – va nello spazio personale di quella persona; le sottocartelle diventano etichette (\`Steuer/2026/beleg.pdf\` riceve *Steuer* e *2026*). La tua cartella è indicata in [Impostazioni › Generale](/settings). I collegamenti nella cartella vengono rifiutati, il percorso non si può scegliere e la cartella di una persona disattivata viene ignorata.

## Come Docs legge il destinatario

- Conta solo il **blocco dell'indirizzo del destinatario**: le righe subito sopra la sua riga del codice postale (la finestra dell'indirizzo). L'intestazione del mittente, la sua riga di ritorno e il testo della lettera non decidono mai.
- Un nome nel testo («il tuo medico Bob Meier sarà informato») rende quella persona al massimo una candidata.
- Un modo di scrivere appreso decide da solo solo dopo **due assegnazioni uguali**; prima è il primo suggerimento. *Destinatario sbagliato* lo disimpara.
- Tutto ciò che è stato appreso è elencato in [Impostazioni › Appreso](/settings/learned) e lì si può eliminare.
- Se **tutti i membri** vedono la posta comune, ognuno può assegnare lì ogni documento a chiunque, anche a sé stesso – sceglilo solo dove va bene.
- \`DOCS_CONSUME_DISPLAY\` (per esempio \`\\\\nas\\scan\`) mostra le cartelle personali di deposito come le si conosce in rete.

## Ingresso via WebDAV

Una cartella per scanner che conoscono solo WebDAV, app del telefono e file manager: attivala in [Impostazioni › Fonti](/settings/sources) (*Crea una password per app*); lì trovi l'indirizzo, il tuo nome utente e la password per app.

- **Windows:** Esplora file › Questo PC › *Connetti unità di rete* › l'indirizzo (\`https://…/dav/\`, solo https). Windows copia file fino a 50 MB se il limite del suo servizio WebClient non è stato alzato; Microsoft non sviluppa più questo client.
- **macOS:** Finder › Vai › *Connessione al server* (⌘K) › l'indirizzo. **Linux:** File › *Altre posizioni* › \`davs://…/dav/\`. **Scanner e app:** WebDAV con indirizzo, nome utente e password per app.
- Ogni file copiato passa dall'ingresso normale alla tua area personale: controllato, la quarantena per quelli sospetti, letto; le sottocartelle diventano etichette, o ciò che dicono i *Livelli di cartella* (come lo script delle cartelle: \`korrespondent,feld:Jahr\`).
- La cartella non mostra mai il tuo archivio: solo le cartelle che hai creato e ciò che hai copiato negli ultimi 10 minuti ed è ancora nella pila. Eliminare lì un file simile sposta il documento nel cestino; non si può aprire né copiare fuori nulla.
- **Nuova password** annulla subito la vecchia; *Disattiva* chiude la cartella. Dopo 10 password errate un indirizzo attende 10 minuti.
`,"./it/security.md":`# Sicurezza

## File da fuori

- **Controllo all'arrivo:** il contenuto deve corrispondere al nome del file; i PDF con JavaScript, azioni all'apertura, file incorporati o moduli che inviano dati, i file Office con macro e gli archivi con programmi vanno in quarantena invece che nella pila.
- **Sandbox (facoltativa):** controlla e legge ogni file da fuori in un proprio container senza internet, database né archivio. Se non risponde, il file va in quarantena.
- **Pagine web (conversione PDF facoltativa):** Docs non apre mai da sé un file HTML in un browser. Con la conversione (Gotenberg, un proprio container senza internet) la pagina diventa un PDF senza JavaScript e senza caricare nulla dall’esterno; il PDF viene controllato come un nuovo file. Senza, o se fallisce, la pagina va in quarantena.
- **Senza sandbox:** Docs legge ogni file in un proprio processo figlio con i limiti di memoria e di tempo della sandbox; un file che raggiunge un limite viene conservato senza testo e con una nota. Solo su Windows Docs legge nel proprio processo.
- **Quarantena:** i file che sembrano pericolosi o che non si sono potuti controllare vengono messi da parte invece di essere archiviati. Gli amministratori li vedono in [Amministrazione › Quarantena](/admin/quarantine) con motivo e provenienza e li **rilasciano** (diventano un documento nella pila) o li **scartano**. Un agente IA può solo proporre un rilascio; una persona lo conferma in [Attività](/tasks). I file dell'ERP vi compaiono solo come «file dell'ERP»: gli amministratori possono scartarli, solo l'ERP li rilascia.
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

- Tre grandi pulsanti sotto il documento: **Archivia** prende i suggerimenti sicuri e archivia, **Dopo** mette il documento in fondo, **Cestino** lo sposta nel cestino. Il documento successivo è subito lì.
- Ogni decisione si può annullare: **Annulla** nel messaggio, **Z** o Ctrl/⌘+Z; il documento torna in cima. **Dopo** non cambia nulla nel documento, quindi non mostra messaggi.
- Archiviando si prendono solo i valori trovati con certezza; i suggerimenti «da verificare» restano aperti finché non li prendi.
- **Date:** la data della lettera è quella dopo il luogo («Roma, 3 marzo 2025»), dopo «Data:» o da sola nell’intestazione – non una scadenza, un periodo, una data di nascita o «la sua lettera del …». I nomi dei mesi vengono letti in tutte e sette le lingue, anche le date cinesi e giapponesi. Una data come 03/04/2025 viene letta nell’ordine del tuo paese ([Impostazioni › Generale](/settings) › Paese: prima il mese negli USA, prima il giorno nella maggior parte d’Europa); finché lì non è scelto un paese, una data così è segnata «da verificare».
- **Scorrere col dito sul telefono** sfoglia la pila e non decide nulla: verso sinistra il documento successivo, verso destra il precedente, e dal primo l’ultimo scansionato. Non ci sono animazioni: la scheda non si muove sotto il dito e lo schermo non scorre. La prima volta un breve suggerimento sopra i pulsanti dice cosa fare (× lo chiude).
- Con la tastiera (la scheda o la pagina ha il focus, non mentre scrivi in un campo): **→** o **↵** archivia, **←** dopo, **Canc** cestino, le cifre **1–9** prendono singoli suggerimenti di tag.

## Perché questi suggerimenti?

Sotto i suggerimenti, *Perché questi suggerimenti?* indica per ciascuno da dove viene: la sua **regola di assegnazione**, il suo **nome** nel testo o le **parole che Docs ha appreso** in questo spazio – con *Mostra*, che apre la voce in [Impostazioni › Appreso](/settings/learned), dove puoi eliminarla. Vedi [Ciò che Docs ha appreso](/help/learned).

## Modificare valori e tag

Un tocco su un valore (importo, scadenza, tipo, corrispondente …) prende il suggerimento; un secondo tocco o la matita ✎ lo apre per modificarlo. ↵ o uscire dal campo salva, Esc annulla. I valori cambiati portano «✎ da te». Il nome di un tag non fa nulla se toccato: **×** accanto lo rimuove (con Annulla), **+ Tag** o il campo *Aggiungi tag…* ne aggiunge uno.

**Sempre un riquadro:** corrispondente, tipo, data e importo ne hanno sempre uno; senza suggerimento è vuoto e tratteggiato (**+ Corrispondente**), e un tocco apre il campo – corrispondente e tipo offrono quelli esistenti, un nome nuovo viene creato. Un importo può avere la sua valuta («120 CHF»). Sopra i riquadri, **Spazio** sposta il documento in un altro spazio in cui puoi scrivere (mostrato solo se ce ne sono più di uno; i suggerimenti vengono ricalcolati per quello spazio), e **Oggetto** gli assegna un oggetto del suo spazio – una casa, un'auto – mettendo il tag dell'oggetto (**Nessun oggetto** lo toglie). Entrambi con Annulla. Sul telefono tutto questo è nel foglio *Dettagli*.

## Vista grande

Un tocco sulla pagina mostra il documento in grande nell’app, con tutte le pagine e lo zoom; da lì si apre anche in una nuova scheda o si scarica. Sul telefono il pulsante in alto a destra della pagina passa da tutta larghezza (la pagina si può muovere su e giù) a tutta altezza.

## Pagine ruotate e documenti simili

- **La pagina sembra ruotata:** prima di leggere una scansione Docs controlla l'orientamento; se è sicuro, legge la pagina diritta e chiede *Ruotare* o *Lasciare* (una riga sulla scheda, entrambe con Annulla). **Pagine** (nei dettagli) ruota qualsiasi pagina a mano o divide il documento – il file originale non viene mai modificato.
- **Sembra …:** un documento simile a un altro dello spazio (stesso mittente, data e importo, o testo quasi uguale) lo segnala. *Controllare* lo mostra: apri l'altro, segna **Non è un duplicato** o sposta questo nel cestino. Docs non elimina mai un duplicato da solo.
- **Scansione incompleta:** se un fascicolo è stato scansionato di nuovo perché mancava un foglio, Docs confronta le pagine (testo e numeri, o l'immagine della pagina senza testo) e lo segnala su entrambi: «tutte le pagine sono anche in …, là in più la pagina 3». *Elimina quella incompleta…* mostra cosa passa a quella completa (etichette, tipo, mittente, campi, ASN, nota, promemoria) e chiede dove i due hanno valori diversi; poi quella incompleta va nel cestino, con Annulla. **Non incompleta** toglie l'avviso. Nulla succede da solo.

## Sul telefono e nelle finestre strette

La pagina riempie la parte alta della scheda; sotto ci sono il titolo, una riga con i valori che ci stanno (corrispondente, data, importo, tipo …), i tag e i tag suggeriti come chip, e i tre pulsanti. I chip riempiono la larghezza – una riga sul telefono, fino a due in una finestra più larga; **×** toglie un tag, un tocco su un suggerimento (**+ Nome**, tratteggiato) lo prende, entrambi con Annulla; ciò che non ci sta è dietro **+N**. Un tocco sui valori (**Dettagli**), su **+N** o su **+ Tag** apre tutto in un pannello: tutti i valori, tutti i tag, i suggerimenti di tag e il loro motivo. Titoli e nomi di tag lunghi finiscono con «…».

Le parole sconosciute non vengono mai create di nascosto; i nuovi tag compaiono solo quando li prendi.

**Larghezza della pagina sulla scheda larga:** trascina la linea tra pagina e campi per allargare o restringere la pagina (← → con la linea attiva); un doppio clic ripristina la larghezza automatica. Il browser la ricorda.
`,"./it/start.md":`# Per iniziare

Docs custodisce i tuoi documenti cartacei e i tuoi file. Tutto ciò che è nuovo arriva prima nella **pila**; lì controlli i suggerimenti e archivi. Ritrovi le cose con **ricerca, tag e viste** – non ci sono cartelle.

- **Portare dentro:** il pulsante Carica, trascinare file nella finestra, scansionare con il telefono, inviare una mail al tuo indirizzo, una casella di posta, una cartella di rete o un'importazione da Paperless-ngx o Papra.
- **Archiviare:** nella [pila](/) prendi i suggerimenti (tasto ↵) o correggili.
- **Trovare:** ricerca in alto – anche come domanda ("Quando scade l'assicurazione dell'auto?") – oppure apri una vista in [Documenti](/documents).
- **Fare:** [Attività](/tasks) mostra cosa è in scadenza (ad esempio fatture non pagate con una scadenza).
`,"./it/stats.md":`# Statistiche

La pagina [Statistiche](/stats) (barra laterale, sul telefono sotto *Altro*) mostra numeri e grafici del tuo archivio, solo dei documenti che puoi leggere. Ogni riquadro, ogni barra e ogni mese apre l’elenco dei documenti con esattamente quei documenti.

## Cosa mostra la pagina

- **Riquadri:** documenti del periodo, in scadenza entro 30 (e 90) giorni, scaduti e ancora *unpaid*, la pila con il documento più vecchio, lo spazio occupato dagli originali.
- **Documenti al mese:** per data del documento e per il giorno in cui sono arrivati in Docs; all’anno oltre tre anni. Con il mouse o le frecce vedi i numeri di un mese, un clic o Invio ne apre i documenti.
- **Per tipo, corrispondenti e tag più frequenti:** come barre, la più lunga prima.
- **Importi per valuta:** la somma per mese o per anno, con le note di credito.
- **Pila:** da quanto tempo i documenti vi aspettano.
- **Riconoscimento:** quante volte un suggerimento appreso è stato accettato anziché modificato (vedi [Appreso](/help/learned)) e da dove è venuto il testo: livello di testo, riconoscimento del testo o riconoscimento con IA.
- **Come tabella:** ogni grafico c’è anche come tabella con link, per i lettori di schermo e per ricopiare.

## Periodo e spazio

In alto scegli uno **spazio** (o tutti) e gli **anni** della data del documento; di default l’anno scorso e quello in corso, *Tutti gli anni* prende tutto. Con un periodo i documenti senza data restano fuori, come nel filtro per data dell’elenco. Pila, scadenze, spazio occupato e riconoscimento mostrano lo stato attuale e dipendono solo dallo spazio.

## Come si conta

- Un tag superiore conta anche i documenti dei tag sotto di esso, ogni documento una volta, come il filtro per tag dell’elenco.
- Gli importi non vengono mai sommati tra valute diverse. Una **nota di credito** conta in negativo, un **sollecito** per niente (ripete una fattura), come nei costi di un oggetto.
- Il cestino e la posta in arrivo comune non contano.
- Per archivi molto grandi Docs conserva i numeri fino a un minuto; un archivio piccolo viene sempre ricontato.

## Più colore

In [Impostazioni › Generale](/settings) imposta **Colore** su *Colorato* (di default *Discreto*, per browser): i tipi di documento ricevono un colore, i tag colorano i loro chip, le icone del menu diventano colorate, riquadri e titoli hanno una barra di colore e nella pila i valori trovati sono tinti di verde, quelli da controllare di giallo. I colori vengono dallo schema di colori scelto; il testo mantiene il suo colore per restare ben leggibile.
`,"./it/workflows.md":`# Flussi di lavoro e attività

I flussi di lavoro sono una cassetta degli attrezzi: **quando** succede qualcosa **e** valgono delle condizioni, **allora** partono delle azioni. Configurali in [Impostazioni › Flussi di lavoro](/settings/workflows). Con più persone gli amministratori modificano i flussi comuni.

- **Eventi:** arriva un documento, viene archiviato, viene impostato un tag, si avvicina una data, un ritmo (ogni giorno, ogni settimana, ogni mese), un pulsante, un **valore cambia** (a scelta: tag, tipo, corrispondente, importo, una data, un campo proprio…; salvare di nuovo gli stessi valori non è una modifica, e la modifica di un flusso non lo riavvia mai).
- **Condizioni:** tipo, etichette, corrispondente, importo, scadenza, stato, via d'ingresso (*fonte*), **casella** (il nome della casella da cui è arrivata una mail, es. *Inviati*), testo e campi propri. All'*arrivo di un documento* il tipo spesso è solo suggerito – per «casella è Inviati e tipo è fattura» usa *viene archiviato*.
- **Azioni:** aggiungere o rimuovere tag, impostare un campo (ad esempio today, today+14, il suggerimento), ricordare (con un campo **A**: persone, uno spazio, un gruppo o lo spazio del documento, vedi [Promemoria](/help/reminders)), scrivere nel registro.
- **Pulsanti** (ad esempio "Pagato") compaiono su ogni documento a cui si adattano le loro condizioni – anche come link nei promemoria.
- Modelli già pronti: *Riconosci fattura, Ricorda prima della scadenza, Pagato*; disattivati *Documenti non elaborati* e *Distruggi il foglio*.
- **Applica ai documenti esistenti** (su un flusso salvato) esegue le sue azioni sui documenti già presenti che soddisfano le sue condizioni: prima un’anteprima, poi un lotto che si può annullare; per i documenti vecchi non partono messaggi, un passo di promemoria imposta solo la sua etichetta di attività.
`,"./ja/ai.md":`# AI とエージェント（サブスクリプション）

[管理 › AI](/admin/ai) では、用途ごとにサービスを選びます: **候補、質問、手紙への返信、文字認識、意味検索**。

- ローカル（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter、または独自のサービス。
- **エージェント（サブスクリプション）:** API キーの代わりに、あなたのサブスクリプションで Claude Code、Codex または OpenCode を使います。インストールとサインインは設定画面で直接行えます（クリックできるリンク付きのターミナル）。エージェントはシェルやファイルにアクセスできません。Docs のツールを使う場合は質問した人として動き、その人が見られるものだけを見ます。削除・移動・共有・権限の変更、および説明に「recorded as a proposal」とあるその他のツールは提案になり、人が確認します。それ以外の変更（文書の項目・テキスト・タグ、オブジェクトとその費用）はそのまま実行され、人だけが使えるツールは拒否されます。サブスクリプションは個人用です。
- **エージェントにできること・できないこと:** 回答すること、文字認識のためにページ画像を読むこと、Docs のツールが有効なら質問した人として Docs を検索・閲覧・変更することができます（一部の変更は提案のみ、上記参照）。コマンドの実行、ファイルの読み取り・書き込み・編集、Web の取得や検索、独自のサブエージェントの起動はできません。Claude Code にはセッションごとにこの制限が渡されます。Codex と OpenCode については、Docs が起動のたびに固定の設定をそのホームに書き込み（そこでの変更は上書きされます）、Codex を読み取り専用に保ち、Docs 自身のツール以外への権限リクエストをすべて拒否します。エージェントコンテナーでは、Codex に読み取り専用モードだけを許可する保護されたポリシーファイルも用意されます。Codex はファイル編集ツールをまだモデルに見せますが、編集には毎回権限が必要で、Docs はそれを拒否します。Docs が制限を確認できない場合（未確認のバージョン、まだ提供されているツール、独自のエージェントコマンド）は、管理 › AI に警告が表示されます。
- **専用のコンテナー:** Compose ではエージェントはコンテナー \`agent\` で動きます（\`COMPOSE_PROFILES\` にプロファイル \`agent\` を追加）。Docs のデータ、データベース、\`.env\` には触れません。Docs がそこで起動するのは決められたコマンド（実行、インストール、サインイン、サインアウト、状態）だけです。Docs のツールを有効にすると、エージェントは短期間だけ有効なトークンでのみそれらに届きます。Compose を使わない場合（お試し、Windows）は Docs のプロセス内でそのデータの隣で動き、設定画面にその旨が表示されます。
- ネットワーク外のサービスは、文書の内容がそこへ送られることをあなたが確認した後にのみ動作します。

## このコンピューターの AI ツール（デスクトップアプリ）

デスクトップアプリ自身の Docs には AI モデルは含まれていません。選べるのは外部プロバイダー、独自サービス（自分で動かしている Ollama や LM Studio を*独自サービス*として）、サブスクリプションのエージェントで、Compose のサービスはそこでは提供されません。

[デスクトップアプリ](/help/desktop) を *このコンピューターのみ* モードで使うと、ローカルの AI ツールはキーを使って MCP 経由で \`http://127.0.0.1:<ポート>/mcp\` の Docs にアクセスできます。アプリは *このコンピューター › AI ツールを接続* に、アドレス、キー、Claude Code（\`claude mcp add …\`）、Claude Desktop、その他の MCP クライアント向けのすぐ使える設定を表示します。**トークンを更新** すると古いキーは使えなくなります。このキーは **AI ツール（MCP）専用** で、最初の管理者（アプリでは: あなた）として同じ権限で動作します。人だけが使えるツール（パスワードとサインイン、デバイス、インポートと復元、AI・メール受信・整合性チェックなどの設定）は拒否されます。削除・移動・統合・共有・権限の変更、および説明に「recorded as a proposal」とあるその他のツールは提案になり、Docs であなたが確認します。それ以外の変更（文書の項目・テキスト・タグ、新しいタグや名前、オブジェクトとその費用）はそのまま実行されます。サーバーでも、管理者が \`DOCS_AI_TOKEN\`（20 文字以上）を設定すれば Docs はこのようなキーを受け付けます。それ以外の Docs には使えません（アプリはウィンドウとアップロード用に自分のキーを持っています）。パスワードと同じように保管してください。

サブスクリプションのエージェント（Claude Code、Codex、OpenCode）はこのモードでは Docs の中で動き、コンピューターに **Node.js** が必要です。アプリには含まれていません。ない場合は [管理 › AI](/admin/ai) に表示されます。[nodejs.org](https://nodejs.org/) からインストールしてください。

## すべて API と MCP で

Docs のすべての機能は API（REST、\`/api/v1\`、説明は \`/docs\`）と MCP（\`/mcp\`）から、アプリと同じ権限で利用できます。AI ツールは依頼した人として動作し、削除や権限・他の人に関わる変更は提案のままです。独立した機能にできない経路はごくわずか（ブラウザーの Cookie によるサインイン、ストリームでのファイルのダウンロードとアップロード、投入ポート）で、README に一覧があります。

## AI エージェント用スキル

Docs には、AI エージェントに Docs の正しい使い方を教えるスキルが付属しています：直接実行できることと提案になること、検索の仕方、Docs に誤ったことを学習させない文書の分類、オブジェクトの費用、銀行ファイル、そして異なる通貨の金額を決して合計しないこと。MCP クライアントは Docs から直接取得できます――リソース \`docs://skill/…\`、プロンプト \`docs_skill\`（多くのクライアントでスラッシュコマンド）、またはツール \`agent_skill\`。サブスクリプションのエージェントには組み込み済みです。Claude または Claude Code では、[管理 › AI](/admin/ai) でダウンロードし（*スキルをダウンロード*）、ZIP をスキルとして追加してください。

## 文書での AI

- **質問：** 文書の画面で**質問**を押すと、その文書について AI と会話できます。文書一覧では最大 20 件にチェックを入れて**これらの文書について質問**を選びます。続けて質問しても文脈は保たれます。回答は根拠の箇所を [1]、[2] で示し（Docs がページを知っていればページも）、クリックで文書が開きます。モデルに送られるのは読む権限のある文書だけです。長い文書は質問に最も合う箇所に絞られます（回答にその旨が出ます）。会話はブラウザのタブにだけ残り、Docs には保存されません。
- **カスタムフィールド：** [設定 › 分類](/settings/filing) › カスタム項目で、フィールドに **AI が提案可** を付け、必要なら何を探すかのヒントを書きます。文書の読み取り時に AI はそのスペースの空のフィールドに値を提案し、種類ごとに検査します（選択肢はその選択肢のどれか、日付は日付）。提案はフィールドの下に ✦ 付きで表示され、クリックで採用できます。あなた、ワークフロー、フォルダー名、メールのマーカーが設定した値が置き換えられることはありません。文書の**フィールドを提案**、または多数の文書への一括操作で改めて尋ねます。同じスペースの他の文書であなたが設定した値が例として使われるため、修正が次の提案に生かされます。
- **期限：** [リマインダー](/help/reminders)を参照。そこでは **AI で** を押すとモデルにも尋ねます。
- **AI へのヒント：** [設定 › 分類](/settings/filing) › AI へのヒントで、スペースや文書の種類ごとに短い文を登録します（例：「X 社の請求書は常に電気代」）。そのような文書についてのすべての要求（提案、フィールド、期限、質問）に加えられます。複数人で使う場合は管理者だけが変更でき、エージェントは変更を提案するだけです。バックアップにも含まれます。
- ほかと同じ規則が適用されます：ネットワーク外のサービスには、[管理 › AI](/admin/ai) で確認するまで文書は送られません。エージェントは質問した人の権限で動きます。
`,"./ja/apps.md":`# アプリ

スイートの他のアプリはファイルを Docs に保存します。主に MiniERP（請求書、納品書、品目やプロジェクトの文書）ですが、Vereinsheim や賃貸管理アプリもあります。アプリは参照とプレビューを持ち、Docs はファイル（版、セキュリティ検査、テキスト、保存期間）を保持します。どのアプリも同じ方法で連携し、自分の業務記録の所有者であり続けます。

## サービストークン

- アプリは専用の**サービストークン**で Docs にアクセスします。トークンは人ではなくアプリとして動作します。そのアプリの文書にのみアクセスでき、あなたの文書にはアクセスできず、人、設定、権限も変更できません。
- 管理者は [管理 › アプリ](/admin/apps) で作成します。アプリ（例: \`erp\` や \`vereinsheim\`）とラベルを指定します。トークンは**一度だけ**表示されます。アプリに渡してください（例: アプリの \`.env\`）。Docs はその指紋だけを保持します。
- **無効化**すると直ちに使えなくなります。トークンはサーバーの環境（\`DOCS_APP_TOKENS\`）から来ることもあります。画面にはどのアプリが持っているかが表示され、トークン自体は表示されません。\`docs\` と \`system\` は予約名です。

## アプリを連携する

- アプリの文書を誰が読めるかはアプリが決めます。Docs はアプリの**連携**を通じて問い合わせます。連携とは、アプリのアドレスと、アプリが Docs 用に発行する閲覧権限照会のトークンです。Docs は各アプリにそのアプリ自身のトークンだけを送り、そのアプリ自身の文書についてだけ問い合わせます。
- **アプリは自分のサービストークンで連携を自ら登録します**。アドレスとトークンを Docs に送り（\`POST /api/v1/apps/links\`）、管理者に通知されます。これにより、Docs の管理者がアプリの連携を自分のサーバーに向けることはできません。トークンは暗号化して保存され、二度と表示されません。アドレスを変えるとトークンが再び必要です。サーバーで \`DOCS_APP_LINKS_ADMIN=1\` が設定されている場合に限り、管理者が [管理 › アプリ](/admin/apps) で連携を設定できます。
- サーバーの環境で設定することもできます。アプリ \`erp\` には \`DOCS_APP_ERP_URL\` と \`DOCS_APP_ERP_CAN_READ_TOKEN\`、他のアプリも同様にアプリ名を大文字にして使います（\`DOCS_APP_VEREINSHEIM_URL\` …）。このような連携は画面に表示されますが、変更はサーバーでのみ行います。
- アプリのカードの**テスト**は、架空の記録についてアプリに問い合わせ、取り決めどおりに応答したか、トークンを拒否したか、接続できないかを表示します。
- **連携を削除**すると直ちに問い合わせをやめます。連携を設定し直すまで、誰も Docs でそのアプリの文書を見られません。
- ERP と連携すると、Docs は ERP のファイルサービスになります。メールは ERP 経由で届き、Docs は自分のメールボックスを取得しなくなります。画面でこの連携を設定するときは、メールボックスの数を示して事前に確認します。削除すると再び取得します。他のアプリの連携は Docs のメールに影響しません。
- 人、グループ、サインインは Docs を通じて共有しません。共通のサインインサービス（Authentik など）で全員がすべてのアプリに一つのアカウントを使い、各アプリは独自の権限を保ちます。

## 誰がアプリの文書を見られるか

- 業務記録はアプリのものなので、Docs はそれに権限を保存しません。Docs でアプリの文書を開くと、**Docs はアプリに**その記録をあなたが読めるかを問い合わせます。3 秒以内に回答がなければ答えは「いいえ」です。アプリが応答しない場合、Docs は 5 秒間そのアプリに再度問い合わせません（他のアプリには通常どおり問い合わせます）。それ以外に、アプリのスペースを人やグループと共有することは管理者を含め誰にもできません。唯一の例外は次の項目です。
- アプリは、Docs が**グループを通じて閲覧権限**を与えることを許可できます（Vereinsheim は許可し、ERP は許可しません）。その場合、管理者は [管理 › ユーザー](/admin/people) でそのアプリの文書をグループに公開します。メンバーはアプリへの問い合わせなしに、そのアプリの**すべて**の文書を Docs で直接読め、左側の「文書: …」から開けます。最初からこの権限を持つ人は管理者を含めて誰もいません。変更や削除はできません。取り消すとすぐに無効になります。
- アプリの文書は Docs では**読み取り専用**です。変更と削除はアプリで行います。ワークフロー、多数の文書の一括変更、AI エージェントは触れません。
- アプリの文書はあなたのスタックやリストには表示されません。アプリから開きます。エージェントや API クライアントはリストのフィルター \`owner_app\`（例: \`owner_app=erp\`）で見つけられます。あなたの権限で、アプリが読むことを許可したものだけです。
- 連携（アドレスとトークン）がなければ、上記のグループを通じる場合を除き、管理者を含め誰も Docs でアプリの文書を見られません。
- サインインなし（\`DOCS_AUTH=none\`）では、Docs はアプリに問い合わせません。アプリのアカウントの権限を、Docs にアクセスできる誰にでも与えるわけにはいかないからです。その場合、アプリの文書を読めるのはアプリ自身だけで、[管理 › アプリ](/admin/apps) にその旨が表示されます。
- アプリが削除した文書は、ごみ箱を含め Docs でもあなたには見えなくなります。元に戻せるのはアプリだけです。
- アプリが設定するタグ、取引先、種類は共有のマスターデータです。アプリの文書にしか付いていなくても全員がその名前を見られます（件数はあなたが読めるものだけを数えます）。機密性のある語はアプリのタグに入れないでください。

## まずファイル、次に参照

- アプリはまずファイルを Docs に保存し、その後で自分の業務記録を保存します。自分の処理が成功したら、Docs でファイルを**確認**します。
- アプリが 24 時間以内（\`DOCS_APP_BIND_HOURS\`、全アプリ共通）に確認しないファイルはごみ箱に移り、中途半端なものは残りません。遅れて確認されると元に戻ります。アプリ自身が削除したファイルはごみ箱に残ります。
- ファイルの新しい版は同じ文書に追加され、古い版は変わりません。
- 検査で保留されたファイルは[隔離](/admin/quarantine)に入ります。管理者にはアプリのファイルが「アプリのファイル」（例:「ERP のファイル」）としてのみ表示され、名前や参照は見えません。破棄はできますが、解放はできません。アプリが自分のトークンで、履歴に残る理由を付けて判断します。
- 整合性チェックでアプリの文書のファイルが見つからないか変更されていた場合、報告にはアプリの文書（例:「ERP 文書」）として ID と記録の種類（例: \`purchase_doc\`）だけが記され、タイトルは記されません。バックアップを検査する場合も同様です。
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

すべての設定は [管理 › バックアップ](/admin/backup) にあります（管理者）。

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

## ファイルの暗号化

Docs は保存したファイル（原本、プレビュー、コピー、隔離中のファイル）をディスク上で暗号化できます。使い方はこれまでと変わりません。新規インストールでは有効です。既存の環境では管理者がここで有効にします。既存のファイルはバックグラウンドで変換され、その間も読めます。無効にすると復号されます。

- **鍵**はデータフォルダーの \`files.key\`、または \`.env\` の \`DOCS_FILES_KEY\` です。**別の場所にも控えを保管してください。鍵がないとファイルは失われます。**バックアップに鍵は不要です。
- **暗号化されないもの：**データベース内の本文・タイトル・検索インデックス、バックアップ、エクスポートフォルダー、監視フォルダーで待機中のファイル。
- **守れるもの：**NAS や別のディスクにあるファイルフォルダーとそのコピー（鍵が隣にない場合）。パソコンの盗難にはディスク全体の暗号化だけが有効です。
- **Docs なしでも**、スクリプト \`tools/docs-decrypt.py\` で鍵を使ってファイルを読めます。

## エクスポートフォルダー

![管理 › バックアップ のエクスポートフォルダー](/help/export-folder.png)

バックアップとは別に、Docs は **エクスポートフォルダー** を自動で最新に保てます（管理 › バックアップ › エクスポートフォルダー）。中身は、\`{space}/{year}/{date}_{title}\` のようなパターンで名前を付けたビット単位でそのままの原本（各書類の最新版：記入済みのフォームは記入したまま）、どのブラウザーでもオフラインで検索できる \`index.html\`、\`index.csv\` と \`docs.json\` です。必要なら \`archive/\` にコピーも作れます：ページを回転した文書を表示どおりに、またはすべての文書の **検索可能な PDF**（表示どおりに回転し、スキャンしたページには見えないテキスト層を付けたもの。ページの画像はそのまま）。何か変更があると数分ごとに実行され、変更された分だけを書き込みます。ごみ箱へ移した文書や別の文書に結合された文書はフォルダーから消え、自分で置いたファイルは残ります（Docs が書き込む \`index.html\`、\`index.csv\`、\`docs.json\` を除く）。すべてのスペースの文書が入っているので、すべてを見てよい人とだけ共有してください。これはバックアップではありません：ごみ箱も、過去のバージョンも、復元もありません。フォルダーは Docs を運用する人が設定します（\`DOCS_EXPORT_DIR\`、Compose では \`./export\`）。

## 復元

- **アプリ内で:** セットの横の「元に戻す」で、ここにない文書をすべて戻します – ID、タグ、テキスト、ゴミ箱の状態も同じです。上書きや削除は行いません。新しく起動したインストールに既にあるもの（組み込みのタグ、文書の種類、オブジェクトの種類、最初の管理者）は重複させず名前で対応付けます。戻せなかった行は復元後に一覧表示されます。
- **ある状態に完全に戻す**（すべてを置き換える）: Docs を停止し、データボリュームを空にしてから、\`docker compose run --rm docs python -m app.backup restore /backups/<set>\` を実行します。SQLite ではデータベースのコピーが使われ、PostgreSQL ではすべてが \`docs.json\` から再構築されます。差分セットの場合は差分セットを指定してください。対応するフルセットがその横にある必要があります。
- **別の場所で:** \`docs.json\` と \`SPEC.md\` には、別のプログラム（または AI）が文書を引き継ぐのに必要なすべてが記載されています。

## セットに含まれるその他のもの

文書のほか、セットには Docs が学習した内容（[設定 › 学習内容](/settings/learned)：スペースごとの提案語、共有受信箱の宛先、オブジェクトの費用区分）とメール受信のリストが含まれ、復元後も提案と共有受信箱は以前と同じように動きます。サインイン、エージェントと端末のキー、投入リンク、カレンダーフィード、秘密のメールアドレスが有効な状態で復元されることはありません。全員がもう一度サインインし、新しいリンクを作ります。データベースのコピーがなくても（PostgreSQL）セットは完全です。すべての表が \`data/\` にあり、人は自分のパスワードでサインインできます。メールボックス、取り込み元、AI の保存済みパスワードはインストールの鍵で暗号化されたままで、その鍵はセットに含まれません。別に保管してください。鍵がなければ再入力が必要です。 パスワードで開いた文書は解除済みコピーとともに戻ります（パスワード不要）。記憶した PDF パスワードはセットに暗号化された形でのみ含まれ、別のマシンで復元した後は同じインストールキーがある場合にのみ使えます。ウェブページと Office ファイルは変換で作成された PDF と一緒に戻るため、復元後に変換は不要です。

## 契約と口座の削除

契約と口座は Docs から外れました（ERP の役割です）。この更新後の最初の起動で、Docs はすべての契約、値、口座、記帳、支払いの紐付け、振込ファイルをデータフォルダーの \`removed-contracts-accounts-<日付>.json\` に書き出し、データベースから削除しました。明細ファイルは文書のまま残っています。それ以降に作成したバックアップセットには、このファイルが \`removed/\` に含まれ、MiniERP や他のプログラムがデータを引き継げます。復元するとこのファイルはデータフォルダーに戻され、以後のセットにも引き続き含まれます。更新前のセットを復元すると、契約と口座は取り込まず、その行をこの形式のファイルに書き出して知らせます。

## 更新

更新でデータベースが変わる前に、Docs は自動でバックアップを作成します（\`…_before-update-<旧>-to-<新>\`）。新しい空のインストールでは不要です。このバックアップに失敗すると（ディスクがいっぱい、Docs が書き込めないフォルダーなど）、Docs は起動せず、理由をログに記録します。管理者が空き容量を作るかフォルダーを直します（自前のバックアップがある場合に限り、\`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\` で一度起動することもできます）。このページに最後の更新とそのバックアップが表示されます。\`.env\` の古い設定名は、ログに警告を出しつつ引き続き有効です。更新後、各人に一度だけ **新機能** が表示されます。
`,"./ja/desktop.md":`# デスクトップアプリ

**Windows、Linux、macOS** 用のデスクトップアプリは、Docs を専用ウィンドウに表示し、ブラウザーではできないことを追加します: **監視フォルダー**、**送る › Docs**、**スキャナー**、**通知領域**のアイコン。最初の起動時に 2 つのモードのどちらかを選びます:

- **Docs サーバーに接続:** Docs はサーバー、NAS、または社内で動いており、アプリはクライアントです。Docs がすでにどこかに設定されている場合や、複数の人が使う場合に選びます。
- **このコンピューターのみ:** アプリが自分の Docs をバックグラウンドで起動します。サーバーも Docker もサインインも不要です。文書はあなたのユーザーフォルダーに保存されます。Docs を試すときや、この PC で自分だけが使うときに選びます。[サーバーへ移行](/help/desktop#サーバーへ移行) を参照してください。

![デスクトップアプリの 2 つのモード: Docs サーバーに接続、またはこのコンピューターのみ](/help/desktop-modes.png)

## プロファイル

コンピューターの各ユーザーアカウントには独自の設定があります。1 つのアカウントを複数人で共有する場合は、1 人に 1 つ**プロファイル**を追加します。それぞれが独自の Docs アドレス、独自の接続（サインイン）、独自の監視フォルダー（複数可）を持ちます。プロファイルはウィンドウと通知領域で切り替えます。あるプロファイルのフォルダーのファイルは、その人の Docs にだけ送られます。

プロファイルはサインインとフォルダーを分けますが、**セキュリティ境界ではありません**。このコンピューターのこのアカウントを使う人は誰でもすべてのプロファイルを開けます。重要な場合は各自に専用のアカウントを用意してください。macOS 14 以降では各プロファイルが独自のブラウザー保存領域を持ちます。古い macOS ではすべてが 1 つを共有するため、プロファイルを切り替えるともう一方はそのウィンドウでサインアウトされます。**プロファイルを削除** すると、アプリでまだ待っているファイル（送る、未送信のスキャン）とウィンドウのサインインが削除され、Docs のキーも終了します（今つながらない場合は、Docs に接続でき次第）。

## 接続

サーバープロファイルでは、アプリが Docs を開きます。いつもどおりサインインしてください。Docs は **デスクトップアプリを接続しますか？** と尋ね、コードを表示します。アプリにも同じコードが表示されます。**接続** をクリックすると、アプリは専用のキーを受け取ります。このキーでできるのは**あなたの個人スペースにファイルを置くことと、そのファイルのうちどれを Docs がすでに持っているかを問い合わせることだけ**で、それ以外（検索）はできません。読み取りは *アーカイブをドライブとして* を許可した場合だけです（下記参照）。[設定](/settings) › *デスクトップアプリ* で接続済みのアプリを確認し、**接続解除** で削除できます。*すべての場所からサインアウト* やパスワードのリセットでも終了します。キーはシステムのキーチェーンに保存されます。

前段にサインインサービス（Authelia）がある場合、アプリのアップロード用パスだけがそれを通過し、Docs 自身がキーを確認します。Authentik の場合は \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\`と \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` を認証不要のパスとして追加してください。

1 年間使われないキーは自動的に失効し、アップロードのたびに延長されます。管理者はそこで全員のデスクトップアプリを確認し、どれでも接続を解除できます。プロファイルを接続し直すと古いキーは終了します。このコンピューターと自宅ネットワーク以外の \`http://\` アドレスは、はっきりした警告の後にだけ受け付けます。文書とキーが暗号化されずにネットワークを通るためです – \`https://\` を使ってください。

## 監視フォルダー

1 つのプロファイルでいくつでもフォルダーを監視できます。\`ドキュメント/Docs/<名前>\` が提案され、**フォルダーを追加…** でさらに追加できます。その中の新しいファイルは Docs に送られます。フォルダーごとに独自の**設定**があります: すべてのファイルに付けるタグ、取引先、文書の種類、カスタムフィールド（\`名前=値\`）、**サブフォルダーの階層**。空欄ならサブフォルダー名はすべてタグになり、指定する場合はフォルダースクリプトと同じで、たとえば \`korrespondent,feld:Jahr\` は \`Stadtwerke/2026/請求書.pdf\` を取引先 *Stadtwerke*、フィールド *Jahr* = 2026 の文書にします。

- **ファイルをそのまま残す**（新しいフォルダーの既定）: アプリは各ファイルのチェックサム（SHA-256）を記録します。名前を変えたりコピーしたりしたファイルは再送されず、その場で変更したファイルは文書の**新しいバージョン**になります（タグと値はそのまま）。
- **サブフォルダーへ移動:** 送信済みのファイルはサブフォルダーを保ったまま **Gesendet**（またはその時点の言語で *送信済み*）へ移動し、拒否されたファイルは **Docs-abgelehnt** へ移動します。古いバージョンのアプリのフォルダーは引き続きこの動作です。
- **削除:** 送信済みのファイルは削除され、拒否されたファイルは **Docs-abgelehnt** へ移動します。

**除外** には 1 行に 1 つパターンを書きます: \`*\` と \`?\` は名前の中、\`**\` はフォルダーをまたいで一致します。\`/\` を含まないパターンはファイル名とフォルダー名（\`Thumbs.db\`、\`下書き\`）に、\`/\` を含むパターンはフォルダー内のパス（\`保管/*.pdf\`）に適用されます。新しいフォルダーは \`*.tmp\`、\`~$*\`、\`Thumbs.db\`、\`desktop.ini\`、\`.DS_Store\`、\`*.bak\`、\`*.lnk\` で始まります。ダウンロード途中のファイルとドットで始まる名前は常にスキップされます。

書き込み中のファイルは、変化しなくなってから取り込まれます。**オフライン**のときはファイルが待機し、後でアップロードされます。通知領域ではすべての監視フォルダーを一時停止でき、フォルダーの設定ではそのフォルダーだけをオフにできます。各フォルダーには最終確認日時、最後に送信したファイル、問題の内容が表示されます。**今すぐ確認** はすぐに確認します。Docs が応答しなかった後の待機中でも同じです。

送信の前に、アプリは新しいファイルのうちどれを Docs がすでに持っているかを問い合わせ（あなたが見られる文書の中だけ、チェックサムだけで）、それらをスキップします。**Docs-abgelehnt** へ移すのは Docs 自身が拒否したとき（受け付けない種類、大きすぎる）だけです。前段のプロキシのエラーや誤ったアドレスでは、ファイルは待機したままです。読み取れないファイル（他のプログラムが開いている）はスキップして表示し、他のファイルは続行します。送信中に変化したファイルは残り、安定してから再度アップロードされます。Docs がすでに持っているファイルが 2 回送られることはありません。

## 送るとプログラムから開く

- **Windows:** ファイルを右クリック › **送る › Docs**、または *プログラムから開く › Docs*。
- **Linux:** ファイルマネージャーで *プログラムから開く › Docs*。
- **コマンドライン:** \`docs-desktop --send ファイル1.pdf ファイル2.jpg\`。

ファイルは *「送る」とスキャナーに使用* と表示されたプロファイルに送られます。元のファイルはそのまま残ります。

## スキャナー

- **Windows:** WIA。ほぼすべてのメーカーのスキャナーに対応します。スキャナーを選び、1 ページまたは複数ページ（給紙装置も可）をスキャンすると、**1 つの PDF** になります。TWAIN は提供していません。WIA が同じ機器をカバーします。
- **Linux、macOS:** プログラム \`scanimage\`（パッケージ *sane-utils*、macOS では Homebrew の *sane-backends*）で、クリックごとに 1 ページ。これがない場合、スキャンは使えません。

既存の PDF は決して変更されません。スキャンは画像を再圧縮せずに新しい PDF になります。

## アーカイブをドライブとして

*プロファイル* の **アーカイブをドライブとして表示** で、Docs で読み取れる内容をエクスプローラー（Windows）やファイルマネージャー（Linux）のフォルダーとして表示します：**タグ**、**取引先**、**種類**、**年**。タグのフォルダーにはその文書と、サブフォルダーとして下位のタグと文書がさらに持つタグが入ります。*タグ › A › B* には A と B を持つ文書が入り、こうして 1 つの文書まで辿れます。ファイル名は \`<日付> <タイトル>.<拡張子>\` です。Web ページと Office ファイルはその PDF、それ以外は原本です。

- **まず許可：** Docs の [設定](/settings) › *デスクトップアプリ* › **アーカイブをドライブとして** で許可してはじめて、アプリは読み取ります（アプリは **Docs で許可** でそのページを開きます）。そこでいつでも取り消せます。アップロードはそのまま使えます。ドライブに表示されるのは、Docs であなたが読み取れるものだけです。
- **Windows：** ドライブは OneDrive と同じように、エクスプローラーのナビゲーションウィンドウに **Docs (<プロファイル>)** として表示されます。ファイルは開いたときに読み込まれます（*オンラインのみ*）。*このデバイス上で常に保持する* と *空き容量を増やす* も通常どおり使えます。
- **Linux：** ドライブは FUSE で \`~/Docs (<プロファイル>)\`（変更可）にマウントされます。一般ユーザーには \`fusermount3\`（パッケージ *fuse3*）が必要です。
- **読み取り専用：** 削除・名前変更・移動は拒否されます。Docs で行ってください。アプリが理由を表示します。最上位の **Eingang** フォルダーに置いたファイルは監視フォルダーと同様にアップロードされ、その後フォルダーから消えます。Windows では、ほかの場所に置いたファイルは *Eingang* へ移動します。
- Docs での変更は数秒後に表示されます（*変更を確認する間隔（秒）*、既定 30。アプリのウィンドウにフォーカスが移ったときも確認します）。macOS はまだ対応していません。File Provider と Apple 開発者アカウントが必要です。

## このコンピューターのみ

Docs は \`http://127.0.0.1:<ポート>\` で動き、このコンピューターにだけ応答します。アプリがあなたのキーチェーンに保存しているキーがなければ、このコンピューターの他のアカウントやプログラムは何も得られません。

- **ローカルポート:** 既定は 8765（または次の空きポート）。アプリの *このコンピューター* で変更できます。起動時にポートが使用中なら、アプリがそれを知らせ、空いているポートを提案します。
- **文字認識:** Windows ではドイツ語と英語がアプリに含まれます。他の言語は [管理](/admin/ocr-languages) › *文字認識の言語* でインストールします。Linux と macOS では Tesseract をインストールしてください（\`tesseract-ocr\`、\`tesseract-ocr-deu\`、macOS: \`brew install tesseract tesseract-lang\`）。
- **AI:** アプリには AI モデルは含まれていません。提案、質問、難しいスキャンの AI 文字認識、意味検索は、[管理 › AI](/admin/ai) で選んだプロバイダー（Claude、OpenAI、Mistral、Gemini、OpenRouter、または自分で動かしている Ollama や LM Studio などの独自サービス）か、サブスクリプションのエージェントを使います。文書の内容が外部サービスに送られるのは、あなたが確認した後だけです。AI がなくても、ルールと学習ですべて動きます。
- このコンピューターの **AI ツール**（Claude Code、Claude Desktop、その他の MCP クライアント）: [AI](/help/ai) を参照してください。
- ログ: *このコンピューター › ログを開く*。Docs が予期せず停止した場合、アプリが再起動します。
- **HTML ファイル**（保存したメールや請求書など）は、アプリがシステムの Web ビュー（Windows では WebView2、macOS と Linux では WebKit）で PDF にします。サーバーの Gotenberg と同じです。表示されず、JavaScript なしで、インターネットから何も読み込みません。そのため外部の画像やフォントは PDF に含まれません。*このコンピューター* に **HTML 表示：オン** と表示されます。Office ファイルはここではテキストのままです。

- **安全性:** アプリは自分の Docs とだけ通信します。キーやファイルを渡す前に証明を確認し、データフォルダーはあなたのアカウントだけが読めるようにします。アプリのクラッシュ後に動き続けた Docs は次回起動時に終了されるので、2 つが同じデータを使うことはありません。

## サーバーへ移行

2 つのモードの間で同期は行われません。移行の手順:

1. アプリの Docs で: [管理 › バックアップ](/admin/backup) – バックアップセットを作成します。
2. サーバーに Docs を設定し、そこでバックアップセットを復元します（[バックアップ](/help/backup)）。
3. アプリで: プロファイル **Docs サーバーに接続** を追加し、*このコンピューター* のプロファイルを削除します（そのデータは削除するまでユーザーフォルダーに残ります）。

## インストール

Windows（\`.exe\`）、Linux（\`.deb\`、\`.rpm\`。システムの WebKitGTK と GTK を使います。AppImage はありません。Ubuntu 26.04、または glibc 2.43 と WebKitGTK 2.52 以上のディストリビューションが必要です。Debian 12/13 と Ubuntu 22.04/24.04 は古すぎます）、macOS（\`.dmg\`、Apple シリコンのみ、Intel Mac は対象外）のインストーラーはリリースページにあります。まだ署名されていません: Windows SmartScreen は一度確認します（*詳細情報 › 実行*）。macOS では最初にアプリを右クリック › **開く** で起動してください（または *システム設定 › プライバシーとセキュリティ › このまま開く*）。

## アップデート

アプリは起動時と 1 日 1 回、新しいバージョンを探します（*情報 › アップデートを確認*、既定でオン。**今すぐ確認** ですぐに探します）。GitHub に送られるのは最新バージョン番号の問い合わせだけで、文書、設定、識別子は送られません。新しいバージョンがあると、通知領域とウィンドウに **<バージョン> へのアップデートがあります** と表示されます。

Windows と macOS では **インストールして再起動** でワンクリックでインストールできます。アプリはアップデートをダウンロードし、署名を確認し、*このコンピューターのみ* を正常に停止し、インストールして再起動します。クリックしない限り何もインストールされません。データベースを変更する前に、Docs は次回の起動時に自分でバックアップセットを作成します。Linux と署名のないビルドでは、アプリは **新しいバージョン <バージョン>** とリリースページへのリンクだけを表示します。新しいパッケージやインストーラーはそこから入手してください。

Docs サーバーがより新しいアプリを求めている場合、プロファイルに **サーバーはバージョン <バージョン> 以上を求めています** と同じ操作が表示されます。

## 管理者向け：サーバーの事前設定

配布の際は Docs のアドレスを事前に設定できます。\`docs-desktop --server https://docs.example.com\` またはファイル \`docs-desktop.json\` を使います：

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows：** ファイルをセットアップ \`.exe\` の隣に置きます。インストーラーがインストールフォルダーの \`docs-desktop.exe\` の隣にコピーします。
- **macOS：** \`Docs.app\` の隣、または \`/Library/Application Support/Docs/docs-desktop.json\` として置きます。
- **Linux：** \`/etc/docs-desktop.json\`（またはプログラムの隣）。

プロファイルのない最初の起動で、アプリはこれをもとにサーバープロファイルを作成し、すぐに接続用のコードを表示します。既存のプロファイルは決して変更しません。\`label\` はプロファイル名（空欄：コンピューター名とアカウント名）、\`local_allowed: false\` は *このコンピューターのみ* を非表示にします。インターネット上の \`http://\` アドレスは、手入力のときと同じく先に確認します。
`,"./ja/documents.md":`# 検索、絞り込み、質問

[文書](/documents) では、まず **ビュー** がタイルで表示されます: 標準で *要対応、未払い、最近保管、今年の税務、契約と保険、銀行の明細書、紙の原本、ゴミ箱* – さらに独自のビューも表示されます。

- 上部の **検索**: 語句、意味、またはその両方で検索します。入力が質問のように見える場合は、AI が検索結果の上に出典 [1]、[2] 付きで回答します。検索欄の右にある **✦ AI** の記号は、AI が質問に答えられることを示します。クリックすると、質問らしく見えない文でも質問として送ります。
- **語句:** すべての語句が含まれている必要があり、最後の語句は語頭としても一致します（*rech* で *Rechnung* が見つかります）。「引用符で囲んだ語句」はその順序どおりに一致します。大文字・小文字やアクセントは区別しません。よく一致したものから順に表示され、タイトルと抜粋の一致箇所はハイライトされます。検索結果から開いた文書は本文の一致箇所もハイライトされます。**次の一致** で移動し、✕ でハイライトを消します。
- 左側の **フィルター**（スマートフォンでは「フィルター」ボタン）: ステータス、タググループ、取引先、種類、ボックス。複数のフィルターを組み合わせられます。
- **その他の絞り込み**（フィルターの最後）：文書の日付と追加日の期間、1つの通貨での金額範囲、文書に付いていないタグ、選んだタグの *すべて* ではなく *いずれか*、カスタム項目の条件（＝、≠、より前・未満、より後・超、を含む、空、設定済み）、並び順（カスタム項目でも可）。取引先や種類は複数選べます。保存したビュー、エクスポート、*N 件すべて選択* も同じ絞り込みを使います。
- **ビューとして保存**（検索やフィルターを選ぶと表示）すると、検索とフィルターが新しいタイルになります。一覧の最後にある **+ 新しいビュー** のタイルは、フィルターを開いた状態で一覧を開きます（スマートフォンではフィルターシート）。ビューは一覧のすべてのフィルターを保持します：タグ（すべて・いずれか・含まない）、取引先、種類、スペース、日付と金額の範囲、カスタムフィールド、重複の可能性、不完全なスキャン、（課税）年度、並び順。
- 自分のビューで **フィルターを変更** すると、そのフィルターが通常のフィルター選択に入り、どのビューを編集中かが上部に表示されます。**ビューを更新** でフィルターをビューに保存し、**新しいビューとして保存** でコピーを作り、**キャンセル** で元のままにします。Docs に最初からあるビュー（例：*2026 年の税務 – 収集中*）は変わりません：**テンプレートとしてコピー** で自分用のコピーを作って調整します。「ビューを編集」ではタイルの並べ替えと非表示、自分のビューの **名前を変更** と × での削除ができます。
- **ZIP でエクスポート** すると、現在の検索・フィルター・ビューのすべての結果の原本を、一覧（CSV）付きの ZIP でダウンロードできます。5,000 件（\`DOCS_EXPORT_MAX\`）を超える場合は先頭の分だけが入り、Docs がその旨を表示します。
- 長い一覧は少しずつ読み込まれます: 末尾の **さらに読み込む**。
- **結果を順に見る：**一覧から開いた文書の上に **‹ 17 件中 3 件目 ›** が表示されます。矢印、← → キー（入力中を除く）、スマートフォンでは左右へのスワイプ（画面の端からは除く）で次または前の結果が検索マーク付きで開きます。変更したフォームがあると先に確認します。**← 結果** または戻るボタンで一覧に戻り、最後に見た文書の位置が表示されます。
- **文書ページ**ではタイトルの右に状態を記号で表示します：束（未整理）、フォルダー（整理済み）、ごみ箱（ごみ箱内）。**スマートフォンでは**文書が画面の端まで表示され、操作（整理、ダウンロード、返信、ページ、フォーム、ごみ箱 …）は右下に浮かぶ **⋯** ボタンの中にあります。

## 手紙に返信する

手紙の画面で **返信** を押すと、返信の下書きを作成します。

1. Docs が手紙を読み取ります：差出人（住所）、参照番号（お客様番号、請求書番号、契約番号、先方の整理番号、手紙の日付）、依頼内容、期限、言語。すべて修正できます。
2. Docs にはわからないことを質問します：同意か異議か（とその理由）、提案する日付、その他、受領確認を依頼するか。
3. **下書きを作成** で、手紙の言語（英語、ドイツ語、フランス語、スペイン語、イタリア語、中国語、日本語）で返信を作成します：自分の住所、場所と日付、参照番号付きの件名、頭語、本文、結語、氏名。すべて編集できます。
4. **PDF** で新しい PDF としてダウンロードします（中国語・日本語の手紙は無料フォント Noto Sans を使用：管理者が手紙の画面から一度読み込みます – 中国語 8 MB、日本語 4.5 MB、取得するのはフォントファイルだけです。デスクトップアプリ自身の Docs では自動で読み込みます。使った文字だけを埋め込みます。ない場合はテキストファイル）。**メール用にコピー** と **メールアプリで開く** でメールの件名と本文を取得できます。
5. **返信を保管** で、手紙と同じ領域に新しい文書として保存し、手紙にひも付けます（両方に「返信先」/「返信」と表示）。ステータスタグ *返信* が付き、必要なら **宛先** 欄付きの期限リマインダーも設定できます。

手紙用の住所は領域ごとに [設定 › 一般](/settings) で設定します：個人の領域、または書き込みできるエンティティ。この住所が AI に送られることはありません。

- **AI:** Docs はタスク *手紙への返信* の AI を使います（管理 › AI。個別の設定がなければ提案用の AI）。AI がない場合は、見つかった値とテンプレートから下書きを作ります。
- **自分のネットワークの外** の AI は、管理者が「管理 › AI」で確認した場合にのみ使われ、さらに手紙ごとに本文を送る前に Docs が確認します。
- 返信できるのは、手紙を閲覧でき **かつ** その領域に書き込みできる人だけです。エージェントは返信の準備と下書きができますが、保管は人が確認する提案になります。

## スペース

どの文書も 1 つのスペースにあります。文書ページにそれが表示されます。複数のスペースに書き込める場合は、そこで別のスペースを選ぶと文書を移動できます。**新しい文書の保存先**（文書とスキャン）で、アップロード、スキャン、共有したファイルの行き先を決めます。すべてのアップロードボタン、ドロップ領域、アップロード後のメッセージにその名前が表示されます。選択はこのセッションの間だけ有効で、サインアウトすると自分のスペースに戻ります。**フィルター › スペース** で 1 つのスペースの文書を表示します。読み取り権限だけの場合、ページはフォームと変更用のボタンなしで文書を表示します。

## 複数の文書をまとめて

一覧で文書にチェックを付けます（タイルの角のボックス。**Shift** を押すと前回のチェックまでをまとめて選択、キーボードでは Shift+Space。Esc で解除）。表示中をすべてチェックすると、**該当する N 件をすべて選択** で、まだ読み込んでいないものも含め検索やフィルターの結果すべてを選べます。

- 下のバーでまとめて変更します：**タグ**（追加または削除）、**種類**、**取引先**、**対象物**（対象物と同じスペースの文書だけにタグが付きます）、**移動**、**保管を延長**（後の日付のみ）、**再認識**、**削除**（ごみ箱へ）。
- バーの **項目** は、チェックしたすべての文書にカスタム項目を1つ設定（または空に）します。名前で指定した場合は各文書のスペースにある同名の項目で、その項目がないスペースの文書はスキップされます。
- まず Docs が変更内容を表示します：何件が変わり、どれが変更不要で、どれがなぜスキップされるか（権限なし、保管期間が短くなる …）。その後 **N 件の文書を変更** で、まさにその文書だけを変更します。
- 各変更はその文書の履歴に *一括* として記録されます。メッセージの **元に戻す**、または文書の履歴の **一括変更を元に戻す** で、その後変更されていない文書をすべて元に戻します。テキストの再認識はそのまま残ります。大きな一括変更は進捗を表示しながらバックグラウンドで実行されます。
- Docs の学習では、一括変更は一つの判断として数えます：40 通の手紙にまとめてタグを付けても、学習は 1 通分で、40 通分ではありません。
- AI エージェントも同じコマンドを使います。削除や移動はグループ全体で一つの提案となり、[タスク](/tasks) に表示されます。

## メール、Office ファイル、パスワード付き PDF

- **メール**（\`.eml\`、Outlook \`.msg\`）はメールとして表示されます。差出人、宛先、CC、日付、件名、本文、添付ファイル名です。本文はプレーンテキストで表示し、画像は表示せず、外部から何も読み込まず、スクリプトも実行しません。ヘッダーの値は「独自フィールド」にも入り、すべて検索できます。添付ファイルは一覧のみで、メールボックス（[メール](/help/mail)）からは別の文書として保存されます。
- **Office ファイル**（Word、Excel、PowerPoint、LibreOffice: docx、xlsx、pptx、odt、ods、odp）は追加のサービスなしでテキストを取り出します。表計算は行ごとに一行、プレゼンテーションはスライドごとにノートも含めて読み取ります。
- **ウェブページと Office ファイルを PDF に**（管理者が PDF 変換を設定した場合）：HTML ファイル（取得したレシート、メールの添付、アップロード）は、Docs が表示・読み取り・検索する PDF になります。ページ自体は原本として変更されずに残ります。Office ファイル（doc、xls、ppt、rtf も）もページ表示用にこの PDF を得ます。テキストは引き続きファイル自体から読み取ります。文書には *HTML から作成*（または *Word*、*Excel* …）と **原本をダウンロード**、**PDF をダウンロード** が表示されます。*ファイル* では PDF は *機械で作成した PDF* として表示され、永久に保持され、すべてのバックアップに含まれます。変換がない場合、ウェブページは隔離で待機します。メール本文自体は常にプレーンテキストのままです。
- **パスワード付き PDF**（給与明細、銀行の明細書、一部の請求書）は届いたまま保存されます。文書でパスワードを入力して「開く」を選ぶと、Docs がテキストとページ用に機械生成のコピーを作り、「ファイル」に「解除済みコピー」として表示されます。コピーはずっと保持され、すべてのバックアップに含まれるので、復元後もパスワードは不要です。原本は変わりません。これができるのは人だけで、AI エージェントにはできません。何度もパスワードを間違えると、Docs はしばらく待ちます。
- **パスワードを記憶**（チェックした場合のみ）：「この文書のみ」は新しい版を自動で開きます。「このスペースの既知のパスワード」はそこに届く新しいロック付き PDF すべてで試されます。いつも同じパスワードを使う銀行や通信会社に便利です。Docs は暗号化して保存し、二度と表示せず、保存したパスワードだけを試します（推測はしません）。AI エージェントがパスワードを見ることはありませんが、そのアップロードも開かれます。文書には「パスワードを記憶しています」と「パスワードを削除」が表示されます。スペースのすべては [設定](/settings) › 「スペース」 › 「記憶した PDF パスワード」（管理者とそこに書き込める人）に、名前・最終使用・開いた文書数とともに表示されます。 新しく記憶したスペースのパスワードは、保存済みでまだロックされているスペースの PDF にも一度だけ試され、開いた件数がメッセージと一覧に表示されます。

## ページ：並べ替え、回転、分割、結合

![ページ画面：1ページを移動、1ページを除外、白紙ページに印](/help/pages-arrange.png)

- 書類の **ページ** はすべてのページを表示します。↺ ↻ でページの表示を回転し（画像、プレビュー、拡大表示。文字認識で読んだページは読み直されます）、2 ページの間の ✂ で分割位置を指定し、**N 件に分割** でページのコピーから新しい書類を作ります。**区切りシートで** は一括スキャンを Docs の区切りシートで分割します。
- **並べ替え：** ページを別の位置へドラッグするか（マウスではページの画像を、スマートフォンでは ⠿ のつまみを使います）、← → で移動します。✕ でページを除き（↩ で戻せます）、**空白ページ N 枚を除く** で読み取り時に空白だったページを取り除きます。**新しい書類として保存** で、この順序のページから書類を作ります。その下で残すものを選びます：**1つの文書**（既定：新しい文書に元のファイルを含めて保管）または **2つの文書**（元の文書はそのまま残す）。新しい書類の **分け直す** で、いつでも元の書類を戻せます。変更したままダイアログを閉じようとすると、先に確認されます。
- **スマートフォンでは**ページのタイルがコンパクトになります。ページの ⋯ で **1つ前へ / 1つ後ろへ**、**位置へ（1–N）**、回転、分割を開きます。あまり使わないボタンは **⋯ その他** にあります。**整理済みの文書を並べ替える**と、整理済みの状態と日付はそのままで、費用、タスク、リマインダー、メールのリンク、履歴が新しい文書に移ります（**再び分ける** で戻ります）。
- **結合：** 一覧で 2 件以上の書類にチェックを入れ、バーで **結合** を選びます。↑ ↓ で並べるか、**ページごとに並べる** でページを自由に混ぜると（各ページには書類ごとに A、B … の印が付きます）、それらのページのコピーから新しい書類が作られます（すべて同じスペースのもの）。 新しい文書にはすべてのタグと、元の文書に共通する値（種類、差出人、日付、通貨付き金額、カスタムフィールド、1 件だけにある ASN、紙の保管場所）、最も遅い廃棄日、すべてのメモが引き継がれ、異なる値はあなたが選びます。結合した書類の扱い：既定では新しい書類が **元のファイルを取り込み**（ビット単位でそのまま）、書類は 1 件だけ残ります。そのファイル一覧には、それぞれが *「…」の原本* と表示されます。個別の書類として残すことも、ごみ箱へ移すこともできます。メッセージの **元に戻す** で結合前の状態に戻ります。結合した書類の **分け直す** なら、いつでも同じことができます。
- **作業版：** Docs は文書ごとに、ページについて分かっていることをすべて含む PDF をバックグラウンドで作成します。表示どおりに回転し、スキャンしたページには見えないテキスト層（文字認識：1 ページ数秒、1 回だけ）、添付ファイルとフォームはそのまま、JavaScript などのアクティブな内容は除去します。**ダウンロード** は作業版、**原本** は受け取ったままのファイルです（ビット単位でそのまま、バックグラウンドに残ります）。追加するものがない場合（テキスト付きの PDF、回転なし）は原本が作業版です。電子請求書とデジタル署名付き PDF は常に受け取ったままです。*ファイル* に作業版の内容が表示されます。**設定 › デスクトップでの文書の表示**：*ページ画像で*（既定）または *ブラウザーの PDF ビューアーで* – その場合、文書ページはブラウザーのズーム・スクロール・検索・テキスト選択付きで作業版を表示します。電話では常にページ画像です。パスワード付きPDFは原本としてダウンロード・送信されます。ロック解除したページは、ロック解除したコピーを選んだときだけ送られます。ブラウザーのPDFビューアーには、アクティブコンテンツを取り除いた作業版だけが表示されます。受け取ったままの電子請求書や署名付きPDFはページ画像で表示されます。PDF のない XRechnung には、Docs が請求データから組んだ読みやすい PDF が作業版として作られます（*支払い*を参照）。
- 原本は決して変更されません。そのまま残り、スタックから外れ、新しい書類とリンクされます（*分割先*、*ページの元*、*結合元*）。コピーしたページは再エンコードされません。PDF と JPEG・PNG 画像のページをコピーできます。
- **メールと Office ファイル**は分割・結合できません（コピーするページがありません）。**パスワード付き PDF** も開くまではできず、開いた後も PDF の保護がページの取り出しを許す場合だけです。回転は開いた後ならいつでもできます。**別のアプリ**（ERP）の書類はここでは閲覧のみで、ページはそのアプリが変更します。
- **フィルター › 状態 › 重複の可能性** は、同じスペースの別の書類と似ている書類（同じ差出人・日付・金額、またはほぼ同じテキスト）を一覧にします。自動で削除されることはありません。書類で **重複ではない** を押すと表示が消えます。
- **フィルター › 状態 › 不完全なスキャン** は、すべてのページが同じスペースのページ数の多い別の書類にも含まれている書類を一覧にします（抜けていた1枚を加えてもう一度スキャンした束）。書類の表示から入力済みの内容を引き継ぎ、不完全な方をごみ箱に移します。自動では行いません。 AI エージェントが提案した場合は、[タスク](/tasks) の **承認…** で同じ確認が表示され、両方の値が異なる箇所を尋ねます。

![ページ単位で結合：文書 A と B のページと、元の文書の扱い](/help/merge-pages.png)

## フォーム

![フォームに記入：項目の横のページ、IBAN 項目に印](/help/form-fill.png)

フォームフィールドのある PDF では、書類ページに **フォームに入力** が表示されます。フィールドごとに入力欄が 1 つあります（テキスト、チェックボックス、選択肢、ラジオボタン。読み取り専用フィールドと署名フィールドは表示されますが、入力はされません）。**保存** すると値が PDF のコピーに書き込まれ、それが書類の次のバージョンになります。空のフォームは前のバージョンとして変更されずに残り、入力した内容は検索で見つかります。記入済みで届いたフォームは、その値とともに読み取られます。古い書類では、**再読み取り** の後にボタンが表示されます。 ページが項目の横に表示され、各項目がページ上に示されます。印をクリックするとその項目に移り、入力中の項目がページ上で強調されます（複数ページのフォーム：画像の上に ‹ ›）。

## ファイルのバージョンとメール送信

- **バージョン：** 文書ページの *ファイルのバージョン* に、ファイルの各バージョン（日付、サイズ、チェックサムの先頭、保存した人）が並びます。現在のものに印が付き、どれも開く・ダウンロードできます。**新しいバージョン** で修正版や新しいファイルを保存できます。以前のバージョンは変わらず、テキスト・ページ・候補は新しいバージョンに従います。別のアプリ（ERP）の文書は、そのアプリからバージョンを受け取ります。
- **メールで送信：** 文書で、または一覧でチェックした文書（最大 50 件）について **メールで送信** を選ぶと、入力したアドレスへ文書を送ります。必要ならパスワード付き PDF のロック解除コピーと読み取ったテキストも、このインストールのメールサーバー経由で送ります。Docs が自分から送ることはありません。AI エージェントは提案しかできません（[タスク](/tasks)）。各文書の履歴には宛先が記録され、内容は記録されません。1 通は最大 20 MB、1 人が送れるのは 1 時間に 20 通までです（どちらも管理者が変更できます）。 送信されるのは作業版です（*ページ* を参照）。**作業版ではなく原本を送信** を選ぶと受け取ったままのファイルを送ります。

## 検索プレフィックス、類似語、件数

検索欄に入力したいくつかのプレフィックスは絞り込みになり、残りは語として検索されます。空の検索欄はそれらを一覧し、コロンの後では使える名前を候補に出します。

- \`tag:Steuer\`、\`korrespondent:"Stadtwerke Beispielstadt"\`（または \`correspondent:\`、\`von:\`）、\`art:Rechnung\`（または \`type:invoice\`）、\`jahr:2025\`（\`2023-2025\`、\`current\`、\`last\` も可）、\`bereich:privat\`（またはスペース名付きの \`space:\`）、\`feld:Zähler=Z-77\`（\`~\` は含む、\`<\` と \`>\` は比較、\`feld:名前\` だけなら値あり）、\`asn:123\`。
- 空白を含む値は引用符で囲みます。マイナスはタグを除外します（\`-tag:paid\`）。名前は大文字小文字を問わず、なければ名前の一部として一致します（\`korrespondent:stadtwerke\`）。
- **類似語**（既定でオン、AI なし）：語はその複数形や語形変化（*Rechnungen* → *Rechnung*）、ae/oe/ue と ss の綴り（*Müller* ↔ *Mueller*）、同義語やアプリの各言語での文書の種類の名前（*Rechnung* ↔ *請求書*）、複合語の構成要素（*Stromrechnung* ↔ *Strom* と *Rechnung*、双方向）も見つけます。引用符で囲んだ語はそのままだけ一致します。正確に検索するには結果の上の *類似語* のチェックを外します。
- **AI の語句**（AI が質問に答える場合のみ）：言語モデルが語ごとに翻訳などいくつか語を追加します――検索ごとに AI 呼び出しが 1 回増えます。
- **件数：**「How many invoices from Stadtwerke 2025?」や「Wie viele Rechnungen von X 2025?」はデータベースが正確に答え、AI が推測することはありません。回答カードに件数、数えた絞り込み、*一覧を表示* が出ます。

## 参照番号によるリンク

ある文書が同じスペースの別の文書の請求書番号、カスタムテキスト項目の値（整理番号、契約番号、顧客番号）または ASN を記載している場合――*Rechnungsnummer*、*Ihr Zeichen*、*請求書番号*、*注文番号* などの表示の後、または英字と数字からなる番号として――文書ページはリンク **参照先** を提案します（督促状をその請求書へ、返信を元の手紙へ）。*採用* で両方の文書に残り、*関係なし* で二度と提案されません。× でリンクを解除します。Docs は新しい文書と変更された文書を 1 分以内に、古い文書はすべてバックグラウンドで一度確認します。表示のない単なる数字（日付、郵便番号、金額）は参照とみなしません。
`,"./ja/filing.md":`# タグ、取引先、種類

整理はラベルだけで行います。文書は付いている **すべての** タグから見つかります。

- グループ付きの **タグ**（例: *分野*: 家、車、保険）と **ステータス**（要対応、完了、重要、未払い、支払済み、税務用）。
- **タグツリー:** タグは別のタグの下に置けます（[設定 › 分類](/settings/filing) の *親タグ*、最大 5 階層。ステータスタグは最上位のまま）。タグで絞り込むと、その下位タグの文書も見つかります – *家* で *家 › 電気* も見つかります。*その他の絞り込み* の *選んだタグのみ* はそのタグだけで絞り込みます。設定とフィルター欄はタグをツリーで表示します（▸/▾ で枝を開閉、このブラウザーに記憶）。件数には下位タグも含まれます（各文書は 1 回）。タグを削除すると、下位タグは 1 階層上に移ります。
- **取引先**（HDI、Sparkasse …）と **文書の種類**（請求書、督促状、クレジットノート、契約 …）。督促状やクレジットノートは見出し（「督促状」「Payment reminder」「Mahnung」「Credit note」「Gutschrift」）で認識されます。
- すべてのラベルには **割り当てルール** があります: 学習（自動）、語句、完全一致、または正規表現。候補はこれらから作られます。
- **文書上で：** タグの横の × で外し（メッセージで元に戻せます）、*タグを追加…* 欄（スタックでは **+ タグ**）で追加します。タグ名はタップしても何も起きません。
- **カスタム項目**（[設定 › 整理 › カスタム項目](/settings/filing)）：スペースの文書に型付きの項目を追加します ― テキスト、数値、通貨付き金額、日付、はい/いいえ、選択肢、Webアドレス、他の文書へのリンク。文書とスタックの詳細（**詳細**）に表示され、文書一覧で絞り込み・並べ替えができ、まとめて設定（バーの **項目**）したり、ワークフローで入力（\`custom.<名前>\`）したりできます。定義するのは管理者（一人で使う場合はあなた）、入力するのはそのスペースに書き込めるすべての人です。金額には必ず通貨を付けます。
- 編集、統合、削除: [設定 › 分類](/settings/filing)。複数のユーザーがいる場合、共有のラベルを変更できるのは管理者だけで、全員がそれを使います。
`,"./ja/import.md":`# Paperless-ngx と Papra からの取り込み

[管理 › 取り込み](/admin/import)（管理者）で、Paperless-ngx、Papra または Docs のバックアップから文書を移せます – タグ、取引先、種類、テキスト、ASN、メモ、独自フィールドも一緒です。ファイルはビット単位でそのまま保持され、既存のテキストが引き継がれます（文字認識はやり直しません）。既にあるものはスキップされるため、2 回目の実行では新しいものだけが追加されます。取り込んだ文書は保管済みとして扱われ、ワークフローは実行されません。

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
- スマートフォンでは、下部にスタック、文書、スキャン、タスク、**その他**（オブジェクト、設定、ヘルプ、**ファイルをアップロード**、待機中のスキャンがあればその一覧）が表示されます。
- **送信待ちのスキャン:** まだ Docs に届いていないスキャンは、理由とともに [スキャン](/scan) に一覧表示され、その数はバーのスキャンに表示されます。それぞれ再試行、PDF として保存、削除ができます。

## サーバー側

Docs のコンテナーはユーザー 10001 として動きます。コンテナーが書き込むマシン上のフォルダー – スキャナー用フォルダー（\`./consume\`）とバックアップ用フォルダー（\`./backups\`）– はこのユーザーの所有でなければなりません。そうでないと、バックアップや「取り込み後に移動」が失敗します。Docs のフォルダーで一度だけ実行します:

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

NAS の共有フォルダーは \`uid=10001\` でマウントしてください。取り込み用フォルダーは読み取りできれば十分です。

**ウェブページと Office ファイルを PDF に（任意）:** \`COMPOSE_PROFILES\` にプロファイル \`render\` を追加し、\`.env\` に \`DOCS_RENDER_URL=http://gotenberg:3000\` を設定します。Gotenberg はインターネットのない専用コンテナーで動作し、サイドバーの *ステータス* で接続可能かどうかを確認できます。

## デスクトップアプリ

Windows、Linux、macOS 用に、監視フォルダー、*送る › Docs*、スキャナー、通知領域のアイコンを備えた[デスクトップアプリ](/help/desktop)もあります。最初の起動時に選びます:

- **Docs サーバーに接続** – Docs はサーバーまたは NAS で動きます（このページ）。アプリはクライアントです。複数の人やどこからでもアクセスする場合に。
- **このコンピューターのみ** – アプリが自分の Docs を起動します。サーバー、Docker、サインインは不要です。試すときや 1 台の PC を 1 人で使うときに。文字認識は Tesseract、AI は自分で選んだプロバイダーかサブスクリプションのエージェントのみで、PC に AI モデルは置きません。後でバックアップセットを使って[サーバーへ移行](/help/desktop#サーバーへ移行)できます。
`,"./ja/languages.md":"# 言語\n\nDocs は英語、ドイツ語、フランス語、スペイン語、イタリア語、中国語、日本語に対応しています。言語は [設定 › 一般](/settings) で変更できます。選択しない場合、Docs はブラウザーの言語に従います。\n\n**配色**（設定 › 一般、ブラウザーごと）：*自動*（Werkbank の外観、システムに合わせてライトまたはダーク）、または Werkbank・Solarized・SolidCraft のそれぞれライト／ダーク。Werkbank スイートの他のアプリと同じ配色です。**表示**の*コントラスト*は、日光の下や暗い画面向けに文字と線を濃くします。**アイコン**：*自動*（Werkbank の配色では*細線*、それ以外では*カラー*）、またはスイートの5つのスタイル（細線・アクセント・グレー・カラー・塗り）のいずれか。\n\n**色づかい**（ブラウザごと）：*控えめ*（初期設定）または *カラフル*。文書の種類・タグ・メニューのアイコン・タイル・見出しを選んだ配色の色で表示し、文字は文字色のままです（詳しくは[統計 › もっと色を](/help/stats)）。\n\n## 文字認識の言語\n\n組み込みの文字認識 Tesseract は**ドイツ語と英語**を読み取ります。その他の言語は任意です。管理者が [管理 › 文字認識の言語](/admin/ocr-languages) でインストールするか（フランス語、スペイン語、イタリア語、中国語、日本語のほか約 25 言語、各 1～8 MB。公式の `tesseract-ocr/tessdata_fast`（バージョン 4.1.0、チェックサム確認済み）からダウンロード）、`.env` に `DOCS_OCR_LANGS=fra spa ita chi_sim jpn` のように書くと起動時に読み込まれます。ドイツ語と英語は常に残ります。\n\n各文書は**その文書の**言語で読み取られます。テキスト層があればその言語、なければ文書を持ち込んだ人の言語（メールとフォルダーの場合はインストールの国）、それに英語を加えたもので、インストール済みの言語に限られます。1 ページ目が別のインストール済み言語だと分かった場合、Docs はその言語で読み直します。中国語や日本語のスキャンは、持ち込む人が Docs を中国語または日本語で使っていると最もよく認識されます。ステータス（サイドバーの ⓘ）にインストール済みの言語が表示されます。`DOCS_OCR_LANGUAGES=deu+fra` を設定すると、すべてのページで固定のリストを使います。\n\n## 言語の追加\n\n各言語は、すべてのテキストを含むファイル 1 つと、ヘルプ用のフォルダー 1 つで構成されます:\n\n- `frontend/src/locales/<code>.json` – `en.json` をコピーし、値を翻訳します。キーはそのままにしてください。翻訳されていないテキストは英語で表示されます。\n- `frontend/src/help/<code>/<topic>.md` – ヘルプのトピックごとに 1 ファイル。1 行目の `# Title` がタイトルになります。翻訳されていないトピックは英語で表示されます。\n- `npm run check-i18n` はキー、プレースホルダー、複数形をチェックします。`--strict` を付けると、翻訳されていないテキストもエラーになります。\n\n新しい言語は自動的にメニューに表示され、誰かが選んだときにだけ読み込まれます。\n\n## プレースホルダーと複数形\n\n- `{0}`、`{1}` はプログラムが値を埋め込むため、そのまま残してください。\n- 複数形はその言語の規則に従います: `{0, plural, one {# page} other {# pages}}`。形が多い言語では `few`、`many` … を追加します。複数形のない言語（中国語、日本語）では `other` だけで十分です。`#` は数値です。\n- 日付、金額、サイズはブラウザーがその言語に合わせて書式設定するため、翻訳は不要です。\n","./ja/learned.md":`# Docs が学習した内容

[設定 › 学習内容](/settings/learned) では、書き込み権限のあるスペースについて Docs が学習したすべての内容を確認し、修正できます。読み取れないスペースのテキストがそこに表示されることはありません。

## 提案

Docs はタグ、差出人、文書の種類ごとに、それを見分ける語を、同じスペースでそれが付いた文書から学習します。ページには、その語、元になった文書の数（人が確認したもの）、提案に使われた回数と最終日時、そのような提案を誰かが修正した回数が表示されます。**×** で項目を削除すると、それまで学習に使った文書からは学習しなくなります（後でタグを付けた文書から改めて学習します）。**リセット** はスペース全体に対して同じことをします。学習した語がスペースをまたぐことはありません。

## なぜこの提案？

スタックのカードでは、*なぜこの提案？* が提案ごとに割り当てルール、本文中の名前、または学習した語を示し、項目へのリンクを表示します。

## 共有受信箱の宛先

[共有受信箱](/help/scan) での割り当てから学習した、手紙上の宛先の書き方です。割り当てや差し戻しの回数と、その書き方が単独で決めるかどうか（同じ割り当てが 2 回あった後）を表示します。管理者はさらにすべてを確認できます。

## オブジェクトの費用区分

このスペースで[オブジェクト](/help/objects)の各費用区分を認識するための語句です。人が確認した費用から学習します（例：水道なら事業者名や「立方メートル」）。**×** で項目を削除すると、それまで学習に使った費用からは学習しなくなります。**リセット** はスペースのすべての区分に対して同じことを行います。

## 整理ルール

Docs は整理ルールを学習しません。割り当てルールは人が [設定 › 分類](/settings/filing) で設定します。

どの操作も数秒間は元に戻せます。学習した内容はすべて、どの [バックアップ](/help/backup) にも含まれます。
`,"./ja/mail.md":'# メールで Docs へ送信、受付リンク\n\n**メール取り込みアドレス:** 文書を `tag1+tag2+name@docs.example.com` に送ります。各部分がタグになり（入力ミスも認識されます）、最後の部分には人を、いずれかの部分にはスペース（例: 世帯）を指定できます。不明な語は提案されるだけです。\n\n- あなた用に登録された送信者からのメールだけが受け付けられます。\n- **送信者の確認は簡易的です:** Docs はメールに書かれた送信者アドレス（From）だけを照合し、SPF や DKIM は確認しません。このアドレスは簡単に偽装できます – あなたの Docs アドレスと許可された送信者の 1 つを知っている人は、あなたのスタックに文書を置けます。届いた文書は未確認の文書として扱われ、既存の文書を変更することはありませんが、予期しないメールに基づいて行動する前（たとえば請求書の支払い）には確認し、アドレスは他人に教えないでください。IMAP 経由のキャッチオールメールボックスを使うと、メールプロバイダーの迷惑メール・なりすましフィルターも加わります。\n- アドレスの **人が不明** な場合（入力ミスを考慮しても）: 送信者がちょうど 1 人のユーザーに属していれば、メールはその人に届きます。1 人用の Docs ではその人に届きます。それ以外の場合は拒否されて記録されます – 別の人のところに届くことはありません。\n- 方法は 2 つあります: IMAP 経由のキャッチオールメールボックス – 開放ポート不要 – または Docs 独自のメール受信機能（Compose プロファイル *mx*、ポート 25）。\n\n**受付リンク:** 個人用のリンクで **受付アプリ** が開きます – 補正付きのスキャンとアップロードのみができます。受付ポートだけが公開されている外出先に最適です。サインインは不要で、リンク内の個人コードが鍵になるため、リンクは他人に渡さないでください。スマートフォンでは「ホーム画面に追加」を選んでください。 一度接続がある状態で開けば、リンクはネットワークがなくても開きます。その間スキャンはスマートフォンで待機します。[設定 › 取り込み元](/settings/sources) の **新しいリンク** で新しいリンクを作ると、古いリンクはすぐに使えなくなります。\n\n## メールボックスとフォルダー\n\n- **メールボックス**（IMAP）: 各ユーザーが [設定 › 取り込み元](/settings/sources) で自分のものを追加します。暗号化は SSL/TLS（ポート 993）または STARTTLS（143）。*なし* はパスワードが読める形で送られるため、家庭内ネットワークでのみ使います。Docs は指定したフォルダーだけを開き、希望すれば取得したメールにタグを付けます。\n- **メールフォルダーごとに 1 つのメールボックス、専用のタグ付き:** 送信済みメールには、フォルダー `Sent`（`送信済み`、`Sent Items` – プロバイダーによる）で 2 つ目のメールボックスを追加します。*タグ* で、そのメールボックスから来るすべての文書に固定のタグを付けます（例: 送信済みに `送信`、受信トレイに `受信`）。ワークフローでもメールボックスを条件にできます（*メールボックスが 送信済み*）。\n- **フォルダー**（管理者）: コンテナーにマウントしたスキャナーの共有フォルダー（例: `/consume`）または WebDAV のクラウドフォルダー。新しいファイルはスタックに届き、その後 Docs は設定に従って保持、移動、削除します。\n- メールボックスやフォルダーのアドレスまたはユーザーを変えた場合は、パスワードを再入力してください。パスワードが確認なしに別のサーバーへ送られることはありません。\n\n## Microsoft 365（OneDrive、SharePoint）\n\n管理者は、スキャナーの共有フォルダーと同じように、OneDrive（個人用、職場または学校）のフォルダーや SharePoint のドキュメント ライブラリから文書を取り込めます。Docs は**ご自身のアプリ登録**を使って Microsoft Graph と通信します。Microsoft 側に Docs のアプリはなく、シークレットも不要です。\n\n1. Microsoft Entra 管理センター（または portal.azure.com）› **アプリの登録** › **新規登録**: 名前は *Docs* など、アカウントの種類は「任意の組織ディレクトリ内のアカウントと個人用 Microsoft アカウント」（または自組織のみ）。リダイレクト URI は不要です。\n2. **認証** › **パブリック クライアント フローを許可する**: *はい*。\n3. **API のアクセス許可** › Microsoft Graph › 委任: `Files.ReadWrite.All`（Docs がファイルを残すだけなら `Files.Read.All`）、`User.Read`、`offline_access`。職場アカウントでは管理者の同意が必要な場合があります。\n4. **アプリケーション（クライアント）ID** と、職場アカウントの場合は**ディレクトリ（テナント）ID** またはドメインをコピーします。\n\n次に [設定 › 取り込み元](/settings/sources) › **新しいフォルダー取り込み元** › *Microsoft 365* で、クライアント ID とテナント（両方の種類のアカウントなら `common`、個人用 OneDrive なら `consumers`、職場なら `organizations` またはご自身のテナント）を入力して保存し、**サインイン** を押します。Docs がコードと Microsoft のページを表示するので、Docs に取り込ませたいファイルのアカウントでそこにサインインしてください。Docs は自動で検知します。**フォルダーを選択** でドライブとフォルダーを選ぶか、SharePoint ライブラリやフォルダーのアドレスを貼り付けます。\n\n- Docs は設定した間隔で Microsoft に**変更分**だけを問い合わせます（デルタ クエリ）。初回はフォルダーにすでにあるものを取り込みます。\n- その後、各ファイルは**残す**（記憶）、サブフォルダー `Docs-abgelegt` へ**移動**、または**削除**（OneDrive のごみ箱）のいずれかになります。フォルダーの取り込み元と同じです。拒否されたファイルは `Docs-abgelehnt` へ移ります。サブフォルダー名はタグになります。\n- すべてのファイルは、アップロードと同じチェック、サンドボックス、隔離を通ります。アップロード上限を超えるファイルはダウンロードせずに拒否されます。\n- **ご自身のファイルだけ:** Docs はご自身のクラウドにあるご自身のファイルを Docs に取り込みます。文書の内容や連絡先データが Microsoft に送られることはありません。Docs が接続するのは Microsoft のサインイン、Graph、ダウンロードのアドレス（`login.microsoftonline.com`、`graph.microsoft.com`）だけです。\n- サインインはパスワードと同様に暗号化されたトークンとして保存されます。クライアント ID やテナントを変えたとき、または*残す*から*移動*/*削除*に変えたとき（より多くの権限が必要）は再度サインインが必要です。**サインアウト** で破棄されます。\n- 新しい取り込み元の既定値は `.env` で設定できます: `DOCS_M365_CLIENT_ID`、`DOCS_M365_TENANT`。米国政府クラウドや中国のクラウドには `DOCS_M365_CLOUD`。\n\n## Outlook メール（Microsoft 365）\n\n各自が [設定 › 取り込み元](/settings/sources) › **Outlook（Microsoft 365）** で**ご自身の Outlook メールボックス**（Microsoft 365、Outlook.com）を追加できます。IMAP メールボックスと同様ですが、パスワードの代わりにコードでサインインします。上と同じアプリ登録を使い、委任のアクセス許可 `Mail.Read`（メールを残すだけの場合）または `Mail.ReadWrite`（移動、既読、分類項目の設定を行う場合）を追加してください。\n\n- **サインイン** してから **フォルダーを選択**: Docs が読むメール フォルダーです（受信トレイやフォルダー *Rechnungen* など）。初回の後は、新しいメールと変更されたメールだけを問い合わせます。\n- 各メールは Docs 宛てメールと同じ規則で処理されます: 許可された差出人、ご自身のアドレスから転送するときの件名や冒頭の `@名前` と `#タグ`、共有受信箱、添付ファイルが拒否されたときのメールへの注記。\n- **分類項目はタグになります**。*分類項目 → タグ* で名前を変えたり（`Rechnung = 請求書`）、無視したり（`Privat =`）できます。フラグ付きのメールには *要対応* が付きます。*この分類項目のメールのみ* を使うと、たとえば `Docs` を付けたメールだけを取り込みます。\n- **その後:** 残す、サブフォルダー（`Docs-abgelegt`）へ移動、既読にする、または分類項目（`Docs`）を設定します。Docs がすでに持っているメールは認識され、再取得されません。\n- **ご自身のメールだけ:** Docs はご自身の Microsoft アカウントからメールを Docs に取り込みます。Docs の内容が Microsoft に送られることはありません。\n\n## 家庭内ネットワークのアドレス\n\nメールボックス、クラウドフォルダー、Webhook、ntfy、インポートはインターネット上のアドレスに接続できます。家庭内ネットワークのアドレス（NAS、自前のメールサーバー）は、管理者が [設定 › 取り込み元](/settings/sources) › **家庭内ネットワークのアドレス** に登録するまで閉じたままです: ホスト名、アドレス、ネットワーク全体をカンマ区切りで指定します（例: `nas.home.arpa, 192.168.178.0/24`）。`.env` の `DOCS_ALLOW_INTERNAL_HOSTS` でも追加できます。\n\n## 自分のアドレスと許可された送信者\n\n[設定 › 取り込み元](/settings/sources) で、各ユーザーは二つのリストを管理します（管理者は全員分を編集できます）：\n\n- **自分のメールアドレス**――自分が送信に使うアドレス（例：`anna@example.net`、`anna.schmidt@example.org`）。各アドレスは一人だけのものです。新しいアドレスは確認されて初めて有効になります。Docs がそのアドレスにリンクを送り（メール送信が設定されている場合。サインインした状態で開きます）、そうでなければ管理者が確認します。アカウントのメールアドレスは常にあなたのものです。それまでは*未確認*と表示され、Docs はアドレスが誰のものかを決して明かしません。誰がメールを転送したかを Docs に伝えます。\n- **許可された送信者**――あなた宛てにメールを送ってよい他の送信者。例：`rechnung@stadtwerke.de`、ドメイン全体なら `@stadtwerke.de`。同じ送信者を複数の人が登録できます。\n\n## 共有受信箱のアドレス\n\n`eingang@docs.example.com`（または `inbox@…`。名前は管理者が決めます）宛てのメールは[共有受信箱](/help/scan)に入ります。中央スキャナーと同様に添付の手紙が宛先を決め、確実なものは宛先へ直接、不確かなものは待機します。登録済みの送信者のみ受け付けます。\n\n## @名前 と #タグ で転送\n\n**自分のアドレス**からメールを転送するとき、メールの**件名**または**最初の数行**（転送部分より上）に `@名前` と `#タグ` を書きます：\n\n- 件名 `Fwd: Stromrechnung @kristian #steuer` ――Kristian のスペースにタグ *Steuer* 付きで入ります。\n- `@haushalt` ――組織「家庭」へ。`#auto #versicherung` ――タグ二つ。\n\n`@名前` はログイン名、名前、または組織（小さな入力ミスは許容）で、あなたが**書き込み**できるスペース（自分のスペース、書き込み権のある組織、またはあなたかあなたのグループに公開された個人スペース）にだけ有効です。不明確、不明、または許可されていない場合、`@名前` は何も決めません。メールはアドレスの人に届き、文書にその旨のメモが付きます。共有受信箱のアドレス宛てのメールだけが共有受信箱で待ちます。間違った人に届くことはありません。他の送信者からのマークは無視されます。Docs はタイトルとメモからマークを取り除きます。どのアドレスでも使え、IMAP や Outlook から取得する通常のメールボックスでも有効です（そこでは `#タグ` だけでメールボックスのスペースのままタグが付き、拒否された `@名前` のメールもそこに残ります）。\n\n- **GMX / WEB.DE：** *Weiterleiten* で件名の最後に `@名前 #タグ` を追加し、Docs のアドレスに送信。\n- **Gmail：** *転送* で「---------- Forwarded message ---------」の上の最初の行に `@名前 #タグ` を書きます。\n- **Outlook / Apple Mail / Thunderbird：** 同様に、件名または最初の行に。\n\n**項目の設定：** `#名前=値` はスペースのカスタム項目を設定します（名前の大文字・小文字は区別しません）。例：`#プロジェクト="北区新築"`（空白を含む値は引用符で、“…” も可）、`#年=2026`、`#期限=2026-12-31`。`#correspondent=…` と `#type=…`（または `#korrespondent`、`#dokumentart`）は取引先と文書の種類を設定します。`#タグ` と同じく、メールとその添付ファイルに適用されます。合わないもの（その項目がない、項目が受け付けない値）は設定されず、文書のメモにそう書かれます。選択項目の新しい選択肢は管理者（または唯一の利用者）の場合だけ追加されます。アドレス `タグ+名前@…` はタグだけを設定します。\n\n## メール本体を保存する（#mail）\n\nメールボックスは既定では**添付ファイル**だけを保存し、メールの本文はそれらのメモになります。[設定 › 取り込み元](/settings/sources) の *すべてのメール本体も保存* をオンにすると、各メールも文書として保存されます。以前に設定したメールボックスは設定がそのまま残ります。\n\n- 件名または最初の数行に **`#mail`** と書くと（`@名前` や `#タグ` と同じく自分のアドレスから）、そのメールも文書として保存されます。Docs のアドレスでもメールボックスでも同じです。Docs はこのマークを取り除き、タグ *mail* があってもタグにはなりません（そのタグは手動かアドレスで付けます）。\n- **添付ファイルがない場合：** Docs のアドレスではメール本体が保存されます。メールボックスでは Docs 宛て（メール取り込みアドレスか `@名前`）か `#mail` 付きのときだけ保存され、それ以外は何も保存されません。\n- **メールと添付ファイルはつながっています：** 添付ファイルには *元のメール* とメールへのリンク（または *メール本体は保存されていません*）、メールには添付ファイルの一覧が表示されます。文書一覧の **メールと添付ファイルも** で、選択した文書と一緒に選択できます。\n- **添付ファイルとして転送**（Outlook：*その他 › 添付ファイルとして転送*、Ctrl+Alt+F／Thunderbird：*メッセージ › 形式を指定して転送 › 添付ファイル*）：Docs は転送メールの代わりに、差出人・日付・ヘッダーをそのまま持つ**元のメール**を保存し、その添付ファイルも個別の文書にします。転送メールの `@名前`・`#タグ`・`#mail` はそのまま有効です。\n- **分解できないメール**（壊れた添付ファイルのヘッダー、非常に深く入れ子になったメール）は、届いたままの形で、取り出せなかったものを示す注記を付けて保存されます。メールボックスのメールが 3 回の処理で失敗した場合は、スキップされます。メールはメールボックスに残り、メールボックスの最新のエラーと履歴にその旨が表示されます。\n- **ドラッグ＆ドロップ：** `.eml` や `.msg` として保存したメール（Thunderbird や Outlook からデスクトップへドラッグ、または *名前を付けて保存*）は、ほかのファイルと同じようにアップロードしたり、デスクトップアプリの監視フォルダーに置いたりできます。Docs はメールとして表示し、添付ファイルはその中に残ります。\n\n## 秘密の個人アドレス\n\n差出人アドレスは偽装できます。メールは誰が送ったかを証明しません。[設定 › 取り込み元](/settings/sources) で、自分だけが知る**秘密の個人アドレス**（例：`anna.k7x2m9q4@docs.example.com`）を作成し、通常のアドレスと同じように転送できます。**@名前 と #タグ はこのアドレス宛てのメールでのみ有効** にすると、マークはそこでだけ有効になり、通常のアドレスへの偽装メールでは何も割り当てられません。**再生成** で新しいアドレスを作ると、古いものは使えなくなります。\n\n## フォルダースクリプト\n\n[設定 › 取り込み元](/settings/sources) の受付リンクの横にある **フォルダースクリプト** で、あなたのリンクを記入済みの `docs-send.bat`（Windows）または `docs-send.sh`（Linux、macOS）をダウンロードできます。フォルダーに置いて実行すると（Windows：ダブルクリック、Linux/macOS：`sh docs-send.sh`）、フォルダーとサブフォルダーのすべてのファイルを 1 つずつ Docs に送り、それぞれ届いたかどうかを表示します。必要なのは `curl` だけです（Windows 10 と 11 に付属）。\n\n- **サブフォルダーは中身のタグになります**：`請求書\\電気\\a.pdf` には *請求書* と *電気* が付きます。`-t "税金,2026"` ですべてのファイルにタグを追加します。\n- **フォルダー階層の割り当て：** `--levels` で上から階層ごとにフォルダー名の意味を指定します：`tag`、`correspondent`、`type`、`field:名前`（カスタム項目）または `skip`。それより深い階層はタグになります。`--levels "correspondent,field:年"` なら `電力会社\\2026\\請求書.pdf` は取引先 *電力会社*、年 = 2026 になります。合わない値（不明な項目、日付でない）は設定されず、注意として表示されます。ファイルはそれでも届きます。選択項目の新しい選択肢は管理者の場合だけ追加されます。\n- ファイルはそのまま残ります（Docs は二重送信を見分けます）。`--move` を付けると送信済みのファイルはサブフォルダー `gesendet` に移ります。`--dry-run` は送信内容を表示するだけです。隠しファイル、`Thumbs.db`、`desktop.ini`、ダウンロード途中のファイルは飛ばします。\n- Docs がサインインなし（`DOCS_AUTH=none`）で動いている場合は、リンクの代わりに Docs 自体のアドレスも使えます（例：`docs-send.bat http://localhost:8080`）。\n- 証明書は検証されます。独自の認証局（家庭内ネットワークの Caddy）を使う場合は、先にそのルート証明書をシステムに追加してください。\n',"./ja/objects.md":`# オブジェクト

**オブジェクト** とは、書類と費用がひとまとまりになるもの――家、マンション、車などです。[オブジェクト](/objects) では、各オブジェクトが **専用のタグ** で文書をまとめ、費用をおおまかに記録します。あえてシンプルにしています：賃貸も入居者も記帳もありません。

## オブジェクトを作る

**新しいオブジェクト：** 種類（**不動産** または **車両**。管理者は種類を追加できます）、名前、属するスペース、住所（不動産）またはナンバー（車両）、不動産なら居住面積（m²）を選びます。Docs はタグも一緒に作成します（同じ名前の既存タグがあればそれを使います）。スペースを読み書きできる人は、オブジェクトも読み書きできます（グループ経由も含む）。

そのスペースでタグが付いた文書はすべてオブジェクトに属します。スタックでタグを付ける、[整理ルール](/help/filing)、[ワークフロー](/help/workflows)、または転送メールの \`#タグ\` で付けられます。

## 費用

タグ付きの各文書から Docs は次を読み取ります：

- **金額**
- **期間** ― 書面に記載の精算期間（「精算期間 01.07.2025 – 30.06.2026」「2026 年分」など）、なければ文書の日付
- **費用区分** ― 不動産：電気、ガス、上下水道、暖房、ごみ、道路清掃、固定資産税、保険、修理・メンテナンス。車両：燃料・充電、保険、自動車税、整備工場・メンテナンス、車検、タイヤ、駐車場・通行料、ローン・リース
- 車両の **走行距離**（整備工場の請求書に記載されていることが多い）

これらは **提案** です。*確認待ちの費用* で確認し、誤りを直して **確認** するか、文書を **費用ではない**（契約書、手紙など）と指定します。数えられるのは確認済みの費用だけです。文書からタグを外す（または別のスペースに移動する）と、確認済みの費用は脇に置かれ（集計も表示もされません）、タグを付け直すとそのまま戻ります。まだ誰も確認していない費用は読み直されるだけです。クレジットノートはマイナスの費用（返金）として、督促状は請求書の繰り返しなので金額なしで提案されます。督促手数料を計上する場合は入力してください。

## 年ごとの費用

オブジェクトのページには、**年・区分ごと** の費用が表とグラフで表示され、前年比と、基準がわかる場合は **m² あたり**（居住面積）または **100 km あたり**（走行距離の記録から求めたその年の走行距離）の費用も表示されます。期間が 2 年にまたがる費用は日数で按分されます。**CSV（表）** と **CSV（すべての費用）** で表計算ソフト用に数値をあなたの言語でダウンロードできます。異なる通貨の金額は決して合算しません。合計、m² あたり、100 km あたりは費用の大半が使う通貨で示し、別の通貨の費用には独自の合計を出します（オブジェクト一覧と CSV でも同じ）。

## 区分を学習する

Docs は区分をそのキーワードで認識し、あなたが確認した内容からさらに学習します（タグと同じくスペースごと）。同じ事業者の水道料金を何通か確認すると、その単語が含まれていなくても次の請求書が水道として提案されます。学習内容は [設定 › 学習内容](/settings/learned)（*オブジェクトの費用区分*）にあり、そこで削除できます。あるスペースで学習したことが別のスペースに現れることはありません。

## 他のプログラムから

オブジェクト、その文書、読み取った費用は、同じ権限で API と MCP から利用できます。賃貸管理アプリや ERP はさらに多くのこと（入居者、家賃、共益費の精算）を行い、書類の保管に Docs を使えます。
`,"./ja/opentodo.md":`# OpenTodo

[OpenTodo](https://open-todo.app/)（自分でホストするタスク管理ツール）を使っている場合、文書をそこでタスクやメモにしたり、既存のものにリンクしたりできます。タスクは OpenTodo のもの、文書は Docs のものです。Docs は参照だけを保持し、タイトル、期限、状態を表示します。

## 接続

- [設定 › OpenTodo](/settings/opentodo) で OpenTodo のアドレスとご自身の **API トークン** を入力します（OpenTodo：設定 → 連携 → API トークン、アクセス *フル*）。Docs は保存前に確認し、トークンは暗号化して保存され、そのアドレスにのみ送信されます。
- **接続を確認** はアカウントとサーバーのバージョンを表示し、プロジェクトを読み込みます。新しいタスクのプロジェクトを選ぶか、受信箱を選びます。
- *OpenTodo で完了：タグ「要対応」を「完了」に* は、文書の最後の未完了タスクが完了したときに状態タグを入れ替えます。
- 接続とリンクはあなただけのものです。他の人は見ることも使うこともできません。**切断** するとトークンは削除され、リンクは次の接続のために残ります。

## 文書からタスクとメモを作成

- 文書の **OpenTodo のタスク** 欄に **タスクを作成**、**メモを作成**、**リンク…** があります。タスクは自動入力されます。金額と期限のある請求書は「支払い：取引先 金額」となり、その期限日が期限になります。本文には取引先、金額、日付、ASN と文書へのリンクが入ります。
- スタックでは **タスク** が詳細にあります（スマートフォンでは *詳細* シート内）。
- 文書一覧で文書にチェックを入れ、バーで **タスク** を選びます。文書ごとに 1 件、またはまとめて 1 件（最大 50 件）。
- 文書の **リマインド** で、代わりにタスクを作成することもできます。期限は選んだ日です。
- ワークフローでは、ステップ **OpenTodo にタスクを作成** が、操作した人の接続で、なければワークフロー作成者の接続でタスクを作成します。どちらも未接続の場合や、未完了のタスクがすでにリンクされている場合はスキップされます。

## 既存のタスクにリンク

**リンク…** は語句でタスクとメモを検索するか、OpenTodo でコピーしたリンク（または ID）を受け付けます。**×** は Docs 内のリンクだけを解除します（元に戻せます）。タスクは OpenTodo に残ります。

## 完了、削除、暗号化

- 完了や削除は **Webhook** で戻ってきます。Docs は可能なら OpenTodo に自動で設定します。OpenTodo は所有者が許可した場合（*プライベートネットワークの宛先を許可*）にのみホームネットワークへ送信します。そうでない場合、設定画面に OpenTodo に入力するアドレスが表示され、そのシークレットを受け付けます。Webhook がなければ、文書を開いたときに状態を取得します。
- **エンドツーエンド暗号化** された OpenTodo アカウントでは、作成と状態の表示はできますが、Docs はタイトルを読めず検索もできません。代わりにタスクのリンクを貼り付けてください。
- エージェント（MCP）はあなたの権限で動作します。作成とリンクはできますが、接続と切断はあなただけが行えます。

## 管理者向け：Docs の隣で OpenTodo を動かす

Compose プロファイル \`opentodo\` を使うと、公式の OpenTodo イメージが Docs の隣で独立したコンテナとして動きます（README › OpenTodo › In the Compose file）。\`DOCS_OPENTODO_URL=http://opentodo:8080\` と \`DOCS_OPENTODO_PUBLIC_URL\`（人が開くアドレス。Caddy で \`DOCS_TODO_SITE=on\`、またはホームネットワーク内の専用ポート）を設定すると、設定 › OpenTodo のアドレスは固定になり、各自はトークンだけを入力し、Docs へ戻る Webhook は自動で設定されます。最初のアカウントには \`docker compose logs opentodo\` のセットアップコードが必要です。バックアップには OpenTodo のデータも含まれます。復元は OpenTodo を停止した状態で \`opentodo restore\` を使います（バックアップ内の \`opentodo/README.txt\`）。
`,"./ja/paper.md":`# 紙の原本（ASN、ボックス）

保管する紙には **アーカイブ通し番号（ASN）** が付き、厳密に番号順で保管されます – テーマ別の整理は Docs の中で行います。

- スキャン前に 1 ページ目に「ASN 00123」のラベルを貼ると、Docs がラベルの QR コード（またはその文字）から番号を読み取ります。別の書類が持つ番号や、書類に付いている別の ASN が上書きされることはなく、Docs は確認用に提案します。Docs が自動で登録するのは、その範囲のラベルの書式どおりで、範囲の次の番号から大きく離れていない番号だけです。それ以外（出荷通知の「ASN 202512345」など）は確認用に提案します。または文書で **紙を保管** を押すと、Docs が次の番号を付与します。
- **ボックス:** 1 つのボックス（fileee と同様）、年別、種類別、または独自ルール（例: タグ「車」→ ボックス「車」）。
- 一般的なシート用の **ラベル** を PDF で作成でき、リマインダー付きの **廃棄日** も設定できます。廃棄日はいつでも後ろにずらせます。前倒しや削除は理由を添えた訂正（履歴に残ります）で、AI エージェントは提案しかできません。
- 中央スキャナーの一括スキャン用 **区切りシート**：[分類 › 紙](/settings/filing) で印刷します。[スキャン](/help/scan) を参照してください。
- **番号範囲：** 既定の範囲のほかに、スペースごと・箱ごとに独自の接頭辞と形式を持つ範囲を作れます ― 会社用は \`F-00012\`、家庭用は \`PRIV 0007\`。範囲ごとに個別に数え、文書を削除した後でも同じ番号が二度使われることはありません。誤って読み取った・入力した ASN を消すと次の番号は戻りますが、印刷済みのラベルの番号には戻りません。ラベルと *紙を保管* は文書の範囲を使い、ラベルシートは選んだ範囲を印刷します。
- ラベルの代わりに **ASN シート**：番号の QR コードを両面に印刷した用紙で、スキャンの前に書類の前に置きます（[スキャン](/help/scan) を参照してください）。印刷すると、ラベルと同様にその番号は印刷済みとして扱われます。
- 設定: [分類 › 紙](/settings/filing)。
`,"./ja/pay.md":`# 支払いと銀行ファイル

契約とお金は ERP の役割です。Docs は書類を置く場所です。文書は **タグ** によって契約に結び付けます（例：「自動車保険」）。Docs は独自に契約・口座・記帳を持ちません。文書に属するものは Docs に残ります。

## 請求書を支払う

- **文書から認識：** 期日、金額、IBAN、受取人が読み取られ、スタックで候補として示されます。期限は[リマインダー](/help/reminders)にできます。
- **銀行アプリ用の QR コード** を各未払い請求書の横に表示：ユーロの支払いには **GiroCode**、スイスまたはリヒテンシュタインの IBAN への CHF・EUR の支払いには **スイス QR 請求書**（受取人の住所と QR または RF 参照番号は請求書で一度入力します）。受取人、IBAN、金額、摘要はボックス内で変更でき、コードはすぐに追従します。**QR コードを読む** で、スキャンした請求書に印刷された QR 請求書や GiroCode をボックスに取り込みます。
- **IBAN チェック** はすべての IBAN 国に対してオフラインで行います：長さ、構造、チェックディジット。13 か国（フランス、イタリア、スペイン、ベルギー、ポーランドなど）では口座番号自体のチェックディジットも確認します。銀行名と BIC は内蔵の銀行一覧（ドイツ、オーストリア、スイス、フランス、イタリア、スペイン、オランダ、ベルギー、英国など）から得ます。ドイツの IBAN については、管理者が[管理 › 銀行コード](/admin/bank-codes)でドイツ連邦銀行の銀行コードファイル（bundesbank.de の TXT）をアップロードでき、それが優先され所在地も加わります。
- **簡易受取人確認：** Docs は自分の請求書の受取人と比較し、既知の取引先が急に新しい IBAN になったとき、または既知の IBAN が別の名前になったときに警告します。本当の受取人確認は銀行が行います。

Docs は支払いも記帳もしません。支払いは銀行アプリで行い、タグ「支払済み」（またはワークフローボタン「支払済み」）で請求書に印を付けます。

## 銀行ファイルも文書

銀行から届く、または銀行に送る明細と支払ファイルは、文書として Docs に残ります：

- **銀行取引明細：** camt.053 と camt.052（XML）、MT940（\`.sta\`）、オンラインバンキングの CSV（ドイツ、オーストリア、スイス、フランス、オランダ、イタリア、スペインの銀行の一般的な形式）。
- **支払ファイル：** pain.001（SEPA 振込）。たとえば ERP が作成したもの。

Docs は保存時にこれらを認識し、文書種別と **口座（IBAN）**、**期間** または **実行日**、**合計**（通貨ごとに一つ、合算しない）、**件数** を設定します。ほかの文書と同じように検索・タグ付けできます。開くと XML や CSV ではなく **表**（日付、金額、相手方、摘要）で表示され、元のファイルはワンクリックで開けます。Docs が知らない形式の CSV は通常の CSV 文書のままです。Docs は記帳も照合も行いません。

## 電子請求書

**電子請求書**――XRechnung（XML）または請求データを添付した PDF（ZUGFeRD、Factur-X）――は、その値を持っています：番号、請求日、支払期日、税込・税抜・税額と通貨、VAT 番号と IBAN 付きの販売者、購入者参照と注文参照、そして請求書かクレジットノートか。Docs はそれらを**電子請求書から**の値として、本文から読み取った値より優先して提案します：スタックで保管すると反映され、文書ページの**反映**はまだ空の項目を埋めます――自分で設定した値は常にそのまま残ります。PDF のない XRechnung は明細・税・合計の**表**として表示され、PDF はページをそのまま表示し、その下に電子請求書のデータを示します。「税抜金額と税額の合計が税込金額と一致しません」のような注意は、あなたの言語で文書に表示されます。Docs は記帳しません。表示・ダウンロード・送信用に、Docs は PDF のない XRechnung を読みやすい **PDF**（販売者、宛先、明細、税、合計、支払、注意）に組みます。各ページに Docs が XML から作成したことが記され、XML ファイルが原本であり正式な請求書です（**オリジナル**でダウンロード）。

## 通貨

各請求書は **通貨**（EUR、CHF、GBP など）を保持し、金額は言語に合った形式で通貨と一緒に表示されます。GiroCode はユーロ専用、スイス QR 請求書は CHF と EUR に対応します。

## 国と課税年度

[設定](/settings) › 国 で税金を申告する国を設定します（未設定なら言語から判断します）。ビュー「昨年の税金」と「今年の税金」はその **課税年度** に従います：英国は 4 月 6 日から、オーストラリアは 7 月 1 日から、ニュージーランド、インド、香港は 4 月 1 日から、南アフリカは 3 月 1 日から、それ以外は暦年です。他国の IBAN には「海外の口座」と表示されます。
`,"./ja/people.md":`# ユーザー、スペース、管理

各ユーザーには **個人スペース** があり、**組織**（世帯、会社）にはメンバーがいます。各スペースは閲覧用または編集用に共有でき、すべての文書はいずれか 1 つのスペースに属します。設定: [一般](/settings)。

## サインイン

- **サインインなし**（\`DOCS_AUTH=none\`、構成 \`examples/single.env\`）: Docs は 1 人用として、このマシンだけで動作します。
- **サインインあり**（\`DOCS_AUTH=local\`）: 各ユーザーにログイン名とパスワード（10 文字以上）があり、Docs のサインインカードでサインインします。\`.env\` の \`DOCS_ADMIN_LOGIN\` と \`DOCS_ADMIN_PASSWORD\` で最初の管理者を作成します（1 回だけ。その後 Docs でパスワードを変更してください）。サインインは **https** でのみ行えます（[外部からのアクセス](/help/reach)）。
- **インターネットから**（\`DOCS_AUTH_PROXY=authelia\`）: 同じアカウントで Authelia のページからサインインし、2 つ目の認証要素を使います。\`external\`（例: Authentik）の場合、ユーザーはそのサービスから来ます。
- **サインインサービスのアカウントで**（OpenID Connect、\`DOCS_OIDC_ISSUER\`）: サーバーで有効な場合、ログインカードに*… でサインイン*も表示されます（Pocket ID、Authentik、会社のアカウント）。[設定 › 一般](/settings) › サインインで*接続*を選び、Docs のパスワードを入力して一度だけアカウントを接続します。パスワードは引き続き使えます。別の設定がなければ、このサインインは 12 時間有効です。
- 1 つのアドレスから 1 つのログイン名でパスワードを何回か間違えると（または 1 つのアドレスから多数）、そこからの次の試行ごとに待ち時間が長くなり、最大 15 分になります。別のアドレスからはアカウントを使い続けられるため、他人がロックすることはできません。再起動後も維持されます。
- **アプリと AI ツール:** デスクトップアプリ（サーバーモード）は、あなたが確認すると**デバイスキー**を受け取ります。できるのは個人スペースへのアップロードだけです。AI ツールはあなたの権限を持つキーで MCP 経由で Docs にアクセスし、削除・移動・共有・権限の変更、および提案と記されたその他のツールはあなたが確認する提案になり、それ以外の変更はそのまま実行され、人だけが使えるツールは拒否されます。デスクトップアプリ自身の Docs（*このコンピューターのみ*）は、すべてのリクエストでインストールごとのキーを求めます。[デスクトップアプリ](/help/desktop) と [AI](/help/ai) を参照してください。

![サインインの経路: ログインカード、サインインサービス、デバイスキー、インストールごとのキー、MCP キー](/help/signin-paths.png)

## パスワードとセッション

- **新しいユーザー:** 管理者が [管理 › ユーザー](/admin/people) で名前、ログイン名、メールアドレスを入力して作成します。そこで設定したパスワードはワンタイムパスワードで、本人は最初のサインイン時に自分のパスワードを設定します。パスワードを設定しなかった場合は **パスワードをリセット** でワンタイムパスワードを発行します。
- ほかの人の **パスワードを設定** するには、あなた自身のパスワードが必要です。Authelia を使う場合、全員にメールアドレスが必要です。
- **自分のパスワードを変更:** [設定 › 一般](/settings) › パスワードを変更。ほかの端末はサインアウトされます。
- **サインアウト** はこのセッションを終了し、**すべての端末でサインアウト** はすべての端末のセッションを終了します（例: スマートフォンを紛失したとき）。Authelia 経由でサインインした場合は、Authelia からもサインアウトします。
- **待機中のスキャンがある状態でサインアウト:** Docs が先に確認します。今すぐ送信、自分用に残す（再びサインインしたときにだけ送信され、ほかのアカウントでは決して送信されません）、または削除。端末は受付リンクと作業中のスキャンも忘れます。
- **忘れた場合:** 管理者が [管理 › ユーザー](/admin/people) で対象のユーザーの **パスワードをリセット** を選び、自分のパスワードで確認します。Docs は **ワンタイムパスワード** を一度だけ表示します – 本人に直接伝えてください。その人のセッションは終了し、次回のサインインで最初に新しいパスワードを設定します。
- **管理者が誰もサインインできない場合:** サーバーで \`docker compose exec docs python -m app.auth set-password <login>\`。
- メールによるリセットはありません。

## 管理

管理者には専用のメニュー項目 **管理** があります（設定の隣、スマートフォンでは *その他* の中）: [ユーザー](/admin/people)（作成、管理者、有効、パスワードのリセット）、[AI](/admin/ai)、[バックアップ](/admin/backup)、[取り込み](/admin/import)、[隔離](/admin/quarantine)、[アプリ](/admin/apps)、[銀行コード](/admin/bank-codes)、[文字認識の言語](/admin/ocr-languages)。管理者はバックアップと整合性に関する通知を受け取ります。有効な管理者が常に 1 人以上残ります。

複数のユーザーがいる場合、共有の **タグ、取引先、文書の種類、ワークフロー** を作成、変更、削除できるのは管理者だけで、全員がそれを使います。ログには各ユーザーが閲覧できる文書とスペースの記録だけが表示されます。

## グループ

人数が多いとき、グループでアクセス権を整理しやすくなります。管理者は [管理 › ユーザー](/admin/people) › **グループ** でグループ（名前、説明）を作成し、人を追加・削除し、グループに組織への**読み取り**または**書き込み**権限を与えます。各メンバーはそのアクセス権を受け取り、本人に別の権限もある場合は高いほうが有効です。グループから外す（またはグループを削除する）とアクセス権はすぐに失われ、一覧、検索、質問、件数、エクスポート、エージェントもすぐに反映されます。

- **個人スペース**をグループに公開できるのは所有者だけです：[設定 › 一般](/settings) › そのスペース › *グループと共有*。
- **前段のサインインサービス：** \`DOCS_AUTH_PROXY=external\`（例：Authentik）では、グループは*サインインサービスからメンバーを取得*できます。そちらで同名のグループに属する人が Docs のメンバーになり、サインインのたびに確認されます。\`authelia\` では Docs が基準となり、グループ名を Authelia のユーザーファイルに書き込みます（Authelia のアクセスルールで使えます）。
- **OpenID Connect：** \`DOCS_OIDC_ISSUER\` を使うと、グループは同じようにそのサービスからメンバーを取得できます。管理者グループ（\`docs-admins\`）のメンバーは管理者になります。どちらもサインインのたびに確認されます。
- **権限はすぐに終わります：** グループから人を、スペースからグループやメンバーを外すと即座に有効になります。*元に戻す* で権限が戻ります。
- **前段のサインインサービスがある場合の制限：** *すべての端末からサインアウト* やパスワードのリセットの後、Docs はすでに見たサービスのセッションを拒否します。Docs が一度も見ていないセッション（サービスにはサインイン済みで Docs をまだ開いていないもの）は、サービス側で期限切れになるまで有効です（Authelia：\`session.expiration\` と \`inactivity\`）。
`,"./ja/reach.md":"# 外部からのアクセス\n\n![アクセス経路: ポートとアドレス、リバースプロキシ、サインインサービス、Docs、サービス、クラウドサービス](/help/architecture.png)\n\n原則: **公開は最小限に。** 各ポートは `.env` で指定したアドレスにだけ公開されます。Docker はマシンのファイアウォールを素通りする（ufw のルールは効かない）ため、このアドレスが本当の境界です – アプリには決して `0.0.0.0` を使わないでください。\n\n| 構成 | インターネットに公開 | 外出先 |\n|---|---|---|\n| `single.env` | なし | – |\n| `team-lan.env` | なし | VPN |\n| `team-full.env` | 443 受付、25 メール | VPN、受付、メール |\n| `exposed-caddy.env` | 443 アプリ（Authelia） | どこでも |\n| `exposed-npm.env` | 443 アプリ（Authelia） | どこでも |\n\n## 各部分のつながり\n\n上の図を外側から内側へ:\n\n- **ポート:** それぞれ `.env` で自分のアドレスを持ちます。443（と 80）はプロキシの公開サイト、8443 は LAN アドレス上のホームネットワーク用サイト、25 はメール受信用です。アプリ自身のポート（8090）と投入ポート（8091）は `127.0.0.1` のままです。\n- **リバースプロキシ:** Caddy または Nginx Proxy Manager が https を受けて Docs へ渡します。公開アプリでは Authelia が許可した後だけで、共有シークレット `DOCS_PROXY_SECRET` を添えます。\n- **Docs** はアプリ、API、AI ツール向けの MCP、デスクトップアプリのアップロードを提供します。投入ポートとメール受信には Docs へのネットワークがなく、投入だけを受け付ける Unix ソケットでファイルを渡します。エージェントのコンテナーも同じように、専用のソケットと短期間のキーで Docs に届きます。\n- **内部:** サンドボックス、ウイルススキャナー、AI 読み取りはインターネットのないネットワークにあり、データベースに届くのは Docs だけです。ネットワーク外のサービス（AI プロバイダー、Microsoft 365、WebDAV、メールボックス）は、設定した場合にだけ使われます。\n- すべての切り替えは `.env` の 1 行です。完全な一覧は `.env.example` と README にあります。\n\n## 自宅のネットワークで（Caddy）\n\nDocs のサインインは **https** でのみ行えます。サーバーへの通常の http では「https が必要」と応答します。Caddy（プロファイル `caddy`）が自宅のネットワーク用に専用のアドレスを用意します:\n\n1. `.env` に: `DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`、`DOCS_LAN_BIND=` にこのマシンの自宅ネットワーク内のアドレス（`hostname -I`、例: `192.168.178.20`）。\n2. ルーターの DNS（または各端末の hosts ファイル）に: `docs.home.arpa` → そのアドレス。\n3. `https://docs.home.arpa:8443` を開きます。証明書は Caddy 独自の認証局が発行します。そのルート証明書を各端末に一度インストールしてください。取得は `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt`。Android: *設定 › セキュリティ › 証明書のインストール › CA 証明書*。iPhone: ファイルを開いてプロファイルをインストールし、*一般 › 情報 › 証明書信頼設定* でオンにします。Windows と macOS: 信頼されたルート証明機関としてインポートします。\n\nこのサイトは専用のポート（8443）を持ち、LAN のアドレスにだけ公開されます。接続元のアドレスには頼りません: rootless Docker、Docker Desktop、Podman、IPv6 の環境では、どの接続も自宅のネットワークから来たように見えることがあります。\n\n完全に信頼できるネットワークに限り: `DOCS_INSECURE_COOKIE=1` で通常の `http://<マシン>:8090` からのサインインを許可します – その場合、パスワードとセッションは途中で読み取られる可能性があります。\n\n## 外出先で VPN を使う\n\nVPN はご自身で設定します。Docs 側で必要なものはありません:\n\n- **Fritzbox / WireGuard 対応ルーター:** Fritzbox の「VPN (WireGuard)」で、QR コードを使ってスマートフォンを接続します。スマートフォンは自宅の Wi-Fi にいないときに自動で VPN をオンにできます。\n- **Tailscale または Headscale:** スマートフォンと Docker マシンに入れます。自宅ネットワーク用のサイトは LAN のアドレスでしか待ち受けません: マシンに自宅のネットワークをサブネットルートとして広告させるか、`DOCS_LAN_BIND` にその Tailscale アドレスを設定します。\n\nDocs にアクセスできない場合（VPN オフ、ネットワークなし）でもアプリは開き、VPN について尋ねます。スキャンは端末で待機します。受付が公開されている場合（`DOCS_INTAKE_URL`）は個人用の受付リンク経由での送信も試み、そこに届くという表示は実際に 1 件届いてから出ます。\n\n## 受付だけを公開\n\n受付ポートは個人コード付きのスキャンとファイルを受け取り、何も表示しません:\n\n1. `.env` に: プロファイル `intake,caddy`、`DOCS_INTAKE_SITE=on`、`DOCS_INTAKE_HOST=in.your-domain.com`、`DOCS_INBOX_TOKEN=`（長いランダムな文字列）、`DOCS_INTAKE_URL=https://in.your-domain.com`、`DOCS_PROXY_BIND=0.0.0.0`。\n2. DNS で: `in.your-domain.com` → あなたのグローバルアドレス。ルーターでポート 80 と 443 を Docker マシンへ転送します。\n3. 証明書は Caddy が自分で取得します。個人用のリンクは [設定 › 取り込み元](/settings/sources) にあります。\n\n受付ポート自体は `127.0.0.1`（`DOCS_INTAKE_BIND`）にとどまり、Caddy だけがアクセスします。サインインサービスの後ろには決して置きません – 個人コードが鍵です。\n\n## アプリ全体をインターネットに公開（Authelia）\n\n前段にサインインサービスを置く場合に限ります: **Authelia**（プロファイル `authelia`）は、Docs のどの部分にも届く前にパスワード **と** 2 つ目の認証要素（認証アプリまたはパスキー）を求めます。自宅では Docs のサインインカードがそのまま使えます – 同じアカウント、同じパスワードです。\n\n1. `examples/exposed-caddy.env` から始めます: `DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`、ホスト `DOCS_APP_HOST`（アプリ）と `DOCS_AUTH_HOST`（Authelia のページ）を 1 つのドメイン `DOCS_AUTH_DOMAIN` の下に置き、さらに `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。\n2. 両方のホストの DNS → あなたのグローバルアドレス。ルーターでポート 80 と 443 をマシンへ転送します。次に `docker compose up -d`。Authelia の鍵は自動で作成されます。\n3. アプリのアドレスを開き、Authelia のページで管理者としてサインインし、2 つ目の認証要素を設定します。Authelia は確認コードを送ります: `DOCS_AUTH_SMTP_*` が設定されていればメールで、そうでなければファイルに書き込みます – 最初のコードはサーバーで `docker compose exec docs cat /authelia/notify/notification.txt` で読みます。\n\nサインインサービスがない場合（`DOCS_FORWARD_AUTH=off`）、公開サイトはすべてのリクエストを拒否します。他社サービス経由のトンネル（例: Cloudflare）は想定していません: 暗号化が途中で解かれてしまいます。\n\n**入口を守る 2 つの仕組み:**\n\n- `DOCS_PROXY_SECRET`（`openssl rand -hex 32` で作成）: Caddy または NPM のサインイン手順だけがこれを Docs に送り、Docs はこれと一緒の場合にだけプロキシからのユーザーを受け入れます。Authelia のスニペットがないプロキシホストは、誰かのアカウントを渡す代わりにログインカードを表示します。この構成では、シークレットがないと Docs は起動しません。\n- Authelia 専用のドメイン: `DOCS_AUTH_DOMAIN=docs.example.com` とし、ポータルを `auth.docs.example.com` に置きます。Cookie ドメイン配下のすべてのサイトが Authelia のサインイン Cookie を受け取るため、ほかのものも動いている場合は `example.com` にしないでください。\n\n**サインインの有効期間:** `DOCS_AUTH_INACTIVITY`（既定はリクエストなしで 1h）、`DOCS_AUTH_EXPIRATION`（最長 12h）、`DOCS_AUTH_REMEMBER_ME`（「ログインしたままにする」で 3d、`-1` で無効）。サインインが切れると、インストールしたアプリは自動で Authelia のページへ移り、その後元のページに戻ります。\n\n**独自の鍵を持つリンク:** カレンダー購読（`/calendar/…`）とリマインダー内のボタン（`/act/…`）は Authelia を通過するため、スマートフォンのカレンダーは外出先からも期日を取得できます。Docs はこれらのリンクに署名し、期限もあります。持っている人は誰でも使えるため、漏れた場合は [設定 › リマインダー](/settings/reminders) でカレンダーリンクを更新してください。カレンダーリンクが切れる数週間前に Docs が知らせます。\n\n## Authelia を使う場合のユーザー\n\nファイルを編集する人はいません: Docs がユーザーを管理し、Authelia のユーザー一覧を自分で書き込みます。\n\n- **最初の管理者:** 初回起動時に `.env` から作成されます。\n- **作成、無効化、管理者にする:** いつもどおり [管理 › ユーザー](/admin/people) で行います。無効にすると、サインインカードからも Authelia 経由でもサインインできなくなり、開いているセッションは終了します。\n- **パスワード:** 両方の入口で 1 つのパスワードです。変更や管理者によるリセット（ワンタイムパスワード）は両方に同時に適用されます。\n- **2 つ目の認証要素:** 各ユーザーが Authelia のページで設定します（リンクは [設定 › 一般](/settings) にあります）。メールがない場合、管理者は 管理 › ユーザー › **サインインのメッセージ** でコードを確認し、本人に直接伝えます。\n- **Docs で管理:** スペース、組織、メンバーシップ、管理者。**Authelia で管理:** 2 つ目の認証要素と外部からのサインイン。\n- **メールアドレス:** Authelia が二要素認証のコードを送るため、全員に必要です。\n- **リセット、無効化、「すべての端末からサインアウト」:** Docs は自分が見た Authelia のセッションも終了させます。制限: Authelia はセッションがいつサインインしたかを Docs に伝えないため、Docs は最初に見た時刻を基準にします。それ以前に Docs に来たことのないセッションや、同じ Cookie ドメインのほかのサイトでの利用は、Authelia が終了させるまで有効です。「ログインしたままにする」は短くしてください。\n- **ほかのサービス:** Authentik（Werkbank と同じ）を `DOCS_AUTH_PROXY=external` と `DOCS_FORWARD_AUTH=authentik` で使えます – その場合ユーザーは Authentik で管理され、Docs は各ユーザーを最初の訪問時に取り込みます。LLDAP のような Web 画面付きのユーザーディレクトリ（専用コンテナー）を Authelia や Authentik の後ろに置くこともできます。\n\n## Nginx Proxy Manager\n\nプロファイル `npm`（テンプレート `exposed-npm.env`）。マシン上のブラウザーで `http://127.0.0.1:81` から管理します（別の場所から: `ssh -L 81:127.0.0.1:81 <マシン>`）。初回サインインの `admin@example.com` / `changeme` は公開されている情報です – メールアドレスとパスワードをすぐに変更してください。その後、プロキシホストを 3 つ作成し、それぞれ「Request a new SSL Certificate」「Force SSL」「HSTS」を有効にし、*Advanced* に `npm/` フォルダーのファイルの内容を入れます:\n\n| ホスト | 転送先 | Advanced |\n|---|---|---|\n| アプリ | `docs`、8080 | `docs-advanced.conf` |\n| Authelia | `authelia`、9091 | `auth-advanced.conf` |\n| 受付 | `intake`、8091 | `intake-advanced.conf` |\n\nホームページの構成ツールは、これらのプロキシホストをあなたのホスト名で出力し、*Advanced* 用のテキストもそのままコピーできます。\n\n`docs-advanced.conf` は `DOCS_PROXY_SECRET` も送ります（`authelia-init` が `.env` から NPM 用に書き出します）。Authelia を経由して `docs` へ転送するすべてのプロキシホストで使ってください。これがないホストはユーザーを名乗らせることができません。\n\nNPM はすべてのホストを公開ポート 443 で提供するため、そこに自宅ネットワーク用のホストを作るとインターネットからも届いてしまいます。自宅でも Authelia のアドレスを使うか、自宅ネットワークを専用ポートで提供する Caddy を使ってください。\n\n## スマートフォンから共有\n\nAndroid: インストールしたアプリとインストールした受付アプリが共有メニューに表示されます（Chrome、Edge、Samsung Internet。Firefox は不可）。共有したものは、Docs または受付ポートに接続できるまでスマートフォンで待機します。iPhone: 各自が自分の受付リンクで一度作るショートカット – 受付ポートだけで使え、VPN は不要です。手順: [スマートフォンと PC でのスキャン › スマートフォンから共有](/help/scan#スマートフォンから共有)。\n","./ja/reminders.md":`# リマインダー

[設定 › リマインダー](/settings/reminders) では、リマインダーの通知先を選びます: メール、スマートフォンへのプッシュ通知、Telegram、WhatsApp、ntfy、Webhook。さらに、未処理のすべての期日を含む、スマートフォン用の **カレンダー購読** もあります。

- Telegram、WhatsApp、ntfy、Webhook は他者のサーバーを経由します。そのため、これらのメッセージは既定で **簡潔** です（タイトル、金額、名前なし）。
- リマインダーを受け取る人は **宛先** 欄で決まります（下記参照）。各自が自分のチャネルで、Docs を使っている言語で受け取ります（「設定 › 一般」で選択。未選択の間はインストールの言語 \`DOCS_LANGUAGE\`）。
- 定期バックアップが失敗した場合も、この方法で管理者に通知されます。
- カレンダーのアドレスはこれらの日付への鍵です。他人に教えないでください。有効期間は1年です（ページに期限が表示されます）。**新しいカレンダーアドレス** でいつでも新しいアドレスを作れ、古いアドレスはすぐに使えなくなります。

## Telegram：チャット ID

管理者が Telegram の [@BotFather](https://t.me/BotFather) でボットを作成し、そのトークンを \`DOCS_TELEGRAM_TOKEN\` に設定すると Telegram を選べます。**チャット ID** はボットに送信先を伝えます：

1. Telegram でボットを開き（名前は管理者に聞いてください）、**/start** を送ります。ボットは先にメッセージをくれた人にしか送信できません。
2. \`123456789\` のような数字のチャット ID を調べます。/start の後、管理者は \`https://api.telegram.org/bot<token>/getUpdates\` で確認できます（\`"chat":{"id":…}\`）。または @userinfobot などのボットが教えてくれます――これは別のサービスなので、あなたの Telegram アカウントを知ることになります。
3. その数字を[設定 › リマインダー](/settings/reminders) › Telegram に入力し、**テスト**を押します。

グループの場合：ボットをグループに追加し、そこで何か書き込んで、グループの ID（マイナスで始まります。例：\`-100123456789\`）を使います。

## 文書のリマインダー

各文書で **リマインド** を使うと、日付を指定してリマインダーを設定できます。短いメッセージと **宛先** 欄を付けます。Docs は当日 8 時以降に送信します。手紙への返信には、期限のリマインダーを付けることもできます。

## 宛先：リマインダーが届く相手

**宛先** 欄は、文書のリマインダーとワークフローの「リマインド」ステップで使えます。

- **人:** 自分と、領域を共有している人（管理者：全員）。
- **領域:** *閲覧できる全員* または *書き込みできる人のみ*。
- **グループ:** そのメンバー。
- **文書の領域**（ワークフロー）：文書がある領域の人。
- 空欄：作成した人。Docs に付属のワークフローは、これまでどおり領域に書き込みできる全員に届きます。

Docs は送信時に宛先を決めます。その時点でグループや領域を離れた人には届かず、新たに加わった人には届きます。二重に指定された人（直接とグループ経由）には 1 回だけ届きます。文書について知らされるのは、その文書を閲覧できる人だけです。閲覧権限のない人は保存時に拒否されます。他の人へのリマインドには文書の領域への書き込み権限が必要で、自分へのリマインドは閲覧権限で足ります。エージェントはリマインダーを提案するだけです。

## 本文から読み取る期限と予定

支払期限のほかに、Docs は文書の本文からルールに従って**解約期限**、**異議申立期限**、**有効期限**（身分証、保証、契約終了）と時刻付きの**予定**を読み取ります（「有効期限」「解約期限：…まで」「…10:30 にご予約」「通知から 1 か月以内」は書面の日付から計算）。文書の画面と未整理の詳細に ✓ 見つかった、または ? 要確認 として表示されます。

- **リマインダーを作成** は数日前（解約期限の 2 週間前、有効期限の 1 か月前、異議申立期限の 1 週間前、予定の 1 日前）に**宛先**の人へリマインダーを作り、カレンダー購読にも載せます。× でその項目を却下すると、文書を読み直しても再表示されません。
- **再検索** は本文をもう一度読み、**AI で** は言語モデルにも尋ねます（その結果は ✦ 付きで、多くは要確認です）。
- 既存の文書：[設定 › リマインダー](/settings/reminders)の**今すぐ検索**で、すべての文書をバックグラウンドでルールにより調べます。必要なら AI も使えます（文書ごとに 1 回の要求）。
`,"./ja/scan.md":`# スマートフォンと PC でのスキャン

[スキャン](/scan) で紙を撮影すると、Docs が四隅を検出し、補正して切り抜きます。枠は拡大鏡で調整でき、フィルター（カラー、グレー、白黒）を選べます。複数のページは 1 つの PDF になります。 影は取り除かれ、折り目や反りのある紙は平らに補正されます。用紙の端がはっきりしないときは、そのページに**四隅を確認**と表示されます。タップして、必要なら四隅を動かしてください。元の写真も必ず残ります。 複数ページのときは**補正して次へ**で次の要確認ページへ進み、‹ › で全ページを見られます。すべてのページの白さは同じにそろいます。用紙が写真の端で切れている、ぼやけている、暗すぎるときは、撮り直しをおすすめします。**撮り直す**でそのページだけが置き換わります。そのままでもかまいません。欠けた部分は白くなります。枚数が多いときは**連続撮影**：カメラをかざすと、用紙が静止してはっきり写った時点で Docs が自動で撮影し、裏で処理を続けます。**次の文書**をタップするまでのページが 1 つの文書になり、タップすると保存されます。問題のあるページだけ知らせます。折り目のある用紙では枠が折れ目に沿います。辺の小さな白い点も動かせ、ダブルタップで消えます。

- **写真を撮る** でスマートフォンのカメラが開きます（埋め込み表示ではギャラリーが開くことがあります）。
- **ライブカメラ**（PC） はカメラの映像をページ内に直接表示し、複数ページの撮影中も開いたままです。
- **PC では:** 写真を枠内にドラッグするか、Web カメラを使います。
- 接続がない場合、スキャンは端末上で待機し、後でアップロードされます。Docs が受け付けなかったスキャン（大きすぎる、リンクが無効になった など）は、理由とともにこのページの **送信待ちのスキャン** に残ります: 再試行、PDF として保存、削除ができます。
- 元の写真は PDF と一緒に保存されます。そのメタデータ（EXIF）は、選択した場合のみ保存されます。

## レシートのQRコード

[スキャン](/scan) の **QRコードを読み取る** は、レシートのQRコードを読み取ります。ブラウザが対応していればカメラで、そうでなければ選んだ画像から読み取ります。

- **電子レシートへのリンク：** Docs はアドレス（ホスト）と **レシートを取得** を表示します。このクリックで初めてレシートを取得します。外部へのリクエストで、https のみ、自分のネットワーク内のアドレスには決してアクセスしません（リダイレクト後も同様）、最大 20 MB です。PDF や画像はアップロードと同じようにスタックに入ります（リンクを取得元として記録）。管理者が PDF 変換を設定していればウェブページは PDF になり（ページ自体は原本として保持）、そうでなければ他の HTML ファイルと同様に隔離で待機します。
- **ドイツのレシートのTSEコード**（KassenSichV、紙のレシートに印刷）：Docs はリクエストなしで読み取ります。日付と時刻、税率ごとの税込金額、合計、現金かカードか、TSEの番号です。このコードを含むスキャンまたはアップロードしたレシートには、日付・合計・種類 *レシート* が「見つかった」提案として付きます。あなたが設定した値はそのままです。コードの署名は検証しません。

## スマートフォンから共有

### Android

インストールした Docs（とインストールした受付アプリ）は、ほかのアプリの共有メニューに表示されます: ギャラリー、ファイルマネージャー、メールアプリ、PDF ビューアー。これは **Chrome**、**Edge**、**Samsung Internet** で使えます: そのブラウザーでアプリをインストール（*アプリをインストール* または *ホーム画面に追加*）し、接続がある状態で一度開いてください。**Android 版 Firefox ではできません** – Web アプリを共有先（Web Share Target）としてサポートしていないためです。普段 Firefox を使っていても、このためにはほかのブラウザーで Docs をインストールしてください。

Docs は、保管するすべての種類のファイルを受け付けます: PDF、画像（HEIC も）、Office と OpenDocument のファイル、テキスト、CSV、メール（\`.eml\`、\`.msg\`）、ZIP、CAD ファイル。プログラムとスクリプトは候補に出ません。各ファイルはそれぞれ独立した文書になり、アップロードと同じ検査（ウイルススキャン、サンドボックス、隔離）を通ります。PDF、画像、メール、Office ファイルのテキストは Docs 自身が読み取ります。パスワード付き PDF は、一度開くまで待ちます（[検索、絞り込み、質問](/help/documents) を参照）。

**フルアプリ（*共有 › Docs*）:**

- 共有したファイルはまずスマートフォンに保持され、その後 Docs が短いダイアログ付きで開きます: **タイトル**（ファイルが 1 つのとき）、**タグ**、**スペース**（既定: 個人スペースのスタック）。*送信* はこれらの情報付きで送り、*そのまま送信* は情報なしで送ります。**ダイアログを閉じても（または *後で*）何も送信されません:** 共有したものは「共有済み – まだ送信していません」として **待機中のスキャン** に残り、*送信* と *削除* が使えます。
- **接続がないとき**（VPN オフ、ネットワークなし）: 共有したものは [スキャン](/scan) ページの **待機中のスキャン** で待ち、Docs に再び接続でき次第アップロードされます。何も失われません。
- **サインアウト中またはサインインの期限切れ:** 共有したものはやはり待機し、サインイン後にアップロードされます – このスマートフォンで最後にサインインした人のアカウントでのみ、ほかの人のアカウントでは決して送りません。誰もサインインしていなかった場合は、次にサインインした人に、共有されたファイルが自分のものか尋ねます: *はい、自分のもの*、*いいえ、自分のものではない*（次の人のために残ります）、または *削除*。
- ファイルなしで **共有したテキストやリンク**（例: ブラウザーの *共有*）は **メモ** になります: テキストとリンクを含む小さなテキスト文書で、ほかの文書と同じように検索できます。ファイルと一緒に来たテキスト（例: メールの件名）は保存されません。代わりにダイアログで文書にタイトルを付けてください。

**受付アプリ（*共有 › Docs intake*）:** インストールした個人の受付リンクは、独立した共有先です – 外出先で受付ポートだけが開いているときに便利です。短いダイアログにファイル名が表示されます: *送信* で個人スペースに送り（接続でき次第。タグもスペースもなし）、*削除* でスマートフォンから削除します。閉じても何も送信されません – **待機中のスキャン** に未送信のまま残り、*送信* と *削除* が使えます。共有したテキストはここでもメモになります。

**安全性:** 受け付けるのは共有メニューからの共有だけです（他のウェブサイトのフォームは受け付けません）。ダイアログにはファイルがどのアプリから来たか、またはアプリやページが名乗らなかったことが表示されます。今ご自身で共有したものだけを送信してください。Docs が受け付けないファイル（保存しない種類、または上限より大きいもの）はダイアログで印が付き、送信されることはありません。それらには *削除* だけが表示されます。サインアウト後に共有したものはあなたのものです。この電話で次にサインインする人に提示されることはありません。

### iPhone と iPad: 自分のショートカット

Apple は Web アプリを共有メニューに入れることを認めていません（Safari の Web アプリは共有先になれません）。その代わり、各自が Apple の *ショートカット* アプリで一度 **ショートカット** を作ります – 中に自分の受付リンクを入れるので、ダウンロードできる既製のショートカットはありません。このリンクはあなたのスタックの鍵です: ショートカットもリンクも決して人に渡さないでください。

アクション名は英語で引用符付きで示し、説明を添えています。iPhone が英語表示でない場合は、*ショートカット* のアクション検索で説明の機能を探してください。

**ショートカットが送るもの:** 受付リンク \`https://<受付アドレス>/i/<あなたのコード>\`（リンクそのまま、何も付け足さない）へ \`POST\`、要求本文は *フォーム*（multipart）、フィールド \`files\`、種類は *ファイル*。Docs は \`{"accepted": 1, "errors": []}\` と答えます。受け付けられなかったファイルは \`errors\` に \`status\` と \`message\` 付きで載ります（\`202\` = 隔離に保留、\`409\` = すでに保管済み、\`422\` = 拒否、例: プログラム）。1 回の要求で最大 20 ファイル、1 ファイル 100 MB まで（管理者が設定: \`DOCS_INTAKE_MAX_FILES\`、\`DOCS_MAX_UPLOAD_MB\`）、1 分あたり約 30 回の要求（\`DOCS_INTAKE_PER_MINUTE\`）。

1. Docs で [設定 › 取り込み元](/settings/sources) を開き、自分の **受付リンク** をコピーします。リンクがない場合、管理者が受付ポートを公開していません（\`DOCS_INTAKE_URL\`、[外部からのアクセス](/help/reach) を参照）。
2. *ショートカット* アプリを開き、*ショートカット* タブで **+**（新規ショートカット）をタップし、「Docs に送る」と名前を付けます。
3. 下部の **ⓘ**（詳細）をタップし、**"Show in Share Sheet"**（共有シートに表示）をオンにします。ショートカットの先頭が入力ブロック（"Receive … input from Share Sheet"）になります: 種類をタップし、**画像**、**PDF**、**ファイル**（"Images"、"PDFs"、"Files"）だけをオンにします。入力がない場合（"If there's no input"）は "Stop and Respond"（停止）を選びます。
4. アクション **"Text"**（テキスト）を追加し、受付リンクを貼り付けます。例: \`https://in.example.com/i/AbCdEf…\`。
5. アクション **"Repeat with Each"**（各項目を繰り返す）を追加し、**"Shortcut Input"**（ショートカットの入力）を選びます。これで共有した各ファイルが別々の要求で送られます – 1 ファイルでも複数でも同じです。
6. 繰り返しの中に **"Get Contents of URL"**（URL の内容を取得）を追加します: URL には変数 **"Text"**（手順 4 のもの）を選びます。矢印（詳細を表示）をタップ: **方法** *POST*、**要求本文**（"Request Body"）は *"Form"*（フォーム）、新しいフィールドを追加 › **"File"**（ファイル）、キー \`files\`、値は変数 **"Repeat Item"**（繰り返し項目）。
7. 任意で、繰り返しの後に: **"Show Notification"**（通知を表示）を変数 **"Repeat Results"**（繰り返しの結果）で追加 – 各ファイルへの Docs の返答を表示します（\`"accepted":1\` = 届いた）。
8. **テスト:** *ファイル* アプリで小さな PDF を共有 › *Docs に送る*。通知に \`"accepted":1\` と表示され、文書があなたの [スタック](/) に入ります。初回は、ショートカットが受付アドレスに接続してよいか iOS が尋ねるので、許可してください。

- **複数ファイルを一度に:** 選択して一度共有すれば、繰り返しが順番に送ります。1 分以内に約 30 ファイルを超えると、一部が "Too many requests" で拒否されます – それらは 1 分後にもう一度共有してください。
- **接続がないと** ショートカットは失敗し（"Get Contents of URL" がエラーを出す）、**何も待機しません** – アプリと違い、ショートカットには待機キューがありません。後でもう一度共有するか、Safari で受付リンクを開いてください: 受付アプリはネットワークがなくてもスキャンとファイルを保持し、後で送信します。
- **新しい受付リンク**（[設定 › 取り込み元](/settings/sources) で作成、例: 古いリンクが漏れたとき）: 古いリンクはすぐに使えなくなります。ショートカットの "Text" アクションで置き換えてください。
- **写真:** iOS は HEIC の写真をそのまま共有し、Docs はそれを保管します。カメラで撮った手紙は PDF として共有するのが最適です（*ファイル* アプリ: *書類をスキャン*）。

## 中央スキャナー：共有受信箱

管理者は [設定 › 取り込み元](/settings/sources) で取り込み元フォルダーを**共有受信箱**としてマークします（例：オフィスのスキャナーが書き込むフォルダー）。Docs は各手紙の宛名欄から**宛先**を読み取り、既知の人や組織、そして以前に学んだ書き方と照合します。

- **確実**（一つの名前だけがはっきり一致）：文書はその人または組織のスペースに直接入り、他の誰にも見えません。
- **不確か：** **[共有受信箱](/shared-inbox)** で待ちます。*… へ* をクリックすると割り当てられ（元に戻せます）、Docs は宛名欄でのその宛先の書き方（例：「Familie S.」）を学び（差出人の行は決して学びません）、同じ割り当てが 2 回あった後はそのような手紙を自動でそこへ送ります。
- **宛先違い：** 文書の *宛先違い* で共有受信箱に戻します。以後、そのような手紙は常にそこで待ちます。
- 共有受信箱を見られる人は設定できます：**管理者のみ**（既定）または**すべてのメンバー**。それ以外の人がその文書を見ることはありません。

## 一括スキャン：区切りシート

**区切りシート** を [設定 › 分類 › 紙](/settings/filing) で印刷し（7 言語、両面にコードがあります）、スキャナーの給紙トレイで書類の間に入れます。取り込み元で **区切りシートで分割** を有効にすると（[設定 › 取り込み元](/settings/sources)。既定はオフで、既存の取り込み元も同様）、2 枚のシートの間のページがそれぞれ 1 件の書類になります。共有受信箱では、それぞれが自分の宛先に届きます。シートは除かれ、一括スキャンは元の書類として残り（整理済み）、新しい書類とリンクされます。書類の 1 ページ目の ASN ラベルは QR コードから読み取られます。

- **ASN シート**（[設定 › 分類 › 紙](/settings/filing)）は、番号も入った区切りシートです。書類の前に置くと、*区切りシートで分割* をオンにした取り込み元（またはページダイアログの **区切りシートで**）がそこで書類を分割し、その ASN を付けます。貼るラベルは要りません。分割しない場合は、書類にその番号が付き、シートは先頭ページとして書類の中に残ります。各シートの両面に番号があり、片面でも両面でも印刷できます。片面印刷したシートの空白の裏面は除かれます。
- 取り込み元の **空白ページを除く** は、テキストがなく画像も空白のページ（両面スキャンの裏面）を除きます。スキャン自体は元の書類として変更されずに残ります。手紙の途中の空白ページも **ページ** で手動で除けます。

## 個人の投入フォルダー

**個人の投入フォルダー**を有効にすると（管理者、[設定 › 取り込み元](/settings/sources)）、Docs は有効な各ユーザーに \`/consume/personal/<login>/\` を作成します。そこに置かれたもの（例：スキャナーのプロファイル「Anna へスキャン」から）はその人の個人スペースに入り、サブフォルダーはタグになります（\`Steuer/2026/beleg.pdf\` には *Steuer* と *2026* が付きます）。自分のフォルダーは [設定 › 一般](/settings) に表示されます。フォルダー内のリンクは拒否され、パスは選べず、無効化された人のフォルダーは無視されます。

## Docs が宛先を読み取る方法

- 数えるのは**宛先の宛名欄**だけです。宛先の郵便番号の行のすぐ上の行（宛名窓）です。差出人のレターヘッド、1 行の差出人住所、手紙の本文は決して決め手になりません。
- 本文中の名前（「かかりつけ医の Bob Meier に通知されます」）は、その人をせいぜい候補にするだけです。
- 学習した書き方は、**同じ割り当てが 2 回** あって初めて単独で決めます。それまでは最初の提案です。*宛先違い* で学習が取り消されます。
- 学習した内容はすべて [設定 › 学習内容](/settings/learned) に一覧があり、そこで削除できます。
- **全メンバー** が共有受信箱を見られる設定では、誰でもそこにあるどの文書も誰にでも（自分にも）割り当てられます。それで問題ない場合だけ選んでください。
- \`DOCS_CONSUME_DISPLAY\`（例：\`\\\\nas\\scan\`）は、個人の投入フォルダーをネットワーク上で知られている形で表示します。

## WebDAV による投入

WebDAV しか使えないスキャナー、電話アプリ、ファイルマネージャー向けのフォルダーです。[設定 › ソース](/settings/sources) でオンにします（*アプリパスワードを作成*）。そこにアドレス、ユーザー名、アプリパスワードがあります。

- **Windows:** エクスプローラー › PC › *ネットワーク ドライブの割り当て* › アドレス（\`https://…/dav/\`、https のみ）。WebClient の上限を上げない限り、Windows は 50 MB までのファイルをコピーします。Microsoft はこのクライアントの開発を終えています。
- **macOS:** Finder › 移動 › *サーバへ接続*（⌘K）› アドレス。**Linux:** ファイル › *他の場所* › \`davs://…/dav/\`。**スキャナーと電話アプリ:** アドレス、ユーザー名、アプリパスワードで WebDAV。
- コピーしたファイルはすべて通常の投入を通って個人スペースに入ります。検査、疑わしいものは隔離、読み取り。サブフォルダーはタグになるか、*フォルダー階層* の指定どおりになります（フォルダースクリプトと同じ: \`korrespondent,feld:Jahr\`）。
- このフォルダーはアーカイブを表示しません。作成したフォルダーと、直近 10 分にコピーしてまだスタックにあるものだけです。そこでそのファイルを削除すると文書はゴミ箱に移ります。開いたり外へコピーしたりはできません。
- **新しいアプリパスワード** で古いものはすぐ無効になり、*オフにする* でフォルダーは終わります。パスワードを 10 回間違えると、そのアドレスは 10 分待ちます。
`,"./ja/security.md":`# セキュリティ

## 外部からのファイル

- **受け取り時のチェック:** 内容がファイル名と一致している必要があります。JavaScript、開いたときのアクション、埋め込みファイル、データを送信するフォームを含む PDF、マクロを含む Office ファイル、プログラムを含むアーカイブは、スタックではなく隔離に入ります。
- **サンドボックス（任意）:** 外部からのすべてのファイルを、インターネット、データベース、ストレージのない専用コンテナーで検査し、読み取ります。応答がない場合、ファイルは隔離されます。
- **ウェブページ（任意の PDF 変換）:** Docs 自身が HTML ファイルをブラウザーで開くことはありません。変換（Gotenberg、インターネットのない専用コンテナー）がある場合、ページは JavaScript なし、外部から何も読み込まずに PDF になり、その PDF は新しいファイルと同様に検査されます。変換がない場合や失敗した場合、ページは隔離されます。
- **サンドボックスがない場合:** Docs は各ファイルを専用の子プロセスで、サンドボックスと同じメモリと時間の制限のもとで読み取ります。制限に達したファイルはテキストなしで、注記を付けて保存されます。Windows の場合のみ、Docs は自身のプロセスで読み取ります。
- **隔離:** 危険に見えるファイルや検査できなかったファイルは、分類されずに脇へ置かれます。管理者は [管理 › 隔離](/admin/quarantine) で理由と送信元とともに確認し、**解放**（スタック上の文書になります）または **破棄** します。AI エージェントは解放を提案することしかできず、[タスク](/tasks) で人が確認します。 ERP のファイルはそこでは「ERP のファイル」としてだけ表示されます。管理者は破棄できますが、解放できるのは ERP だけです。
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

- 文書の下に大きなボタンが 3 つあります：**保管** は確実な提案を採用して保管し、**後で** は文書を最後へ回し、**ゴミ箱** はゴミ箱へ移します。次の文書がすぐに表示されます。
- どの判断も元に戻せます：メッセージの **元に戻す**、**Z** または Ctrl/⌘+Z。文書は一番上に戻ります。**後で**は文書を変更しないため、メッセージは表示されません。
- 保管で採用されるのは確実に見つかった値だけです。「要確認」の提案は、採用するまで開いたままです。
- **日付:** 手紙の日付は、地名の後（「東京、2025年3月3日」）、「日付:」の後、またはヘッダーに単独で書かれた日付です。支払期限、期間、生年月日、「○日付のお手紙」は対象外です。月名は七つの言語で読み取り、中国語と日本語の日付も読み取ります。03/04/2025 のような日付は国の順序で読みます（[設定 › 一般](/settings) › 国：米国では月が先、ヨーロッパの多くの国では日が先）。そこで国を選ぶまでは、このような日付に「要確認」と表示されます。
- **スマートフォンでスワイプ**するとスタックをめくれます（何も決定しません）。左で次の文書、右で前の文書、最初の文書からは最後にスキャンした文書に移ります。アニメーションはありません。カードは指の下で動かず、画面もスクロールしません。初回はボタンの上に短いヒントが表示されます（× で閉じます）。
- キーボードでは（カードまたはページにフォーカスがあり、フィールドに入力中でないとき）：**→** または **↵** で保管、**←** で後で、**Del** でゴミ箱、数字 **1–9** でタグ提案を個別に採用します。

## なぜこの提案？

候補の下にある *なぜこの提案？* は、それぞれの候補の出どころを示します: **割り当てルール**、本文中の**名前**、またはこのスペースで Docs が**学習した語句**。*表示* を押すと [設定 › 学習内容](/settings/learned) の該当項目が開き、そこで削除できます。[Docs が学習した内容](/help/learned) も参照してください。

## 値とタグを変更する

値（金額、期限、種類、取引先 …）をタップすると提案を採用し、もう一度タップするか鉛筆 ✎ で編集できます。↵ またはフィールドを離れると保存、Esc で取り消します。変更した値には「✎ あなたが変更」と表示されます。タグ名はタップしても何も起きません。横の **×** でタグを外し（元に戻せます）、**+ タグ** または *タグを追加…* 欄で追加します。

**常にタイル：** 取引先、種類、日付、金額には常にタイルがあります。提案がなければ空の点線タイル（**+ 取引先**）になり、タップすると入力欄が開きます。取引先と種類は既存のものから選べ、新しい名前は作成されます。金額には通貨を付けられます（「120 CHF」）。タイルの上では、**スペース** で書き込みできる別のスペースへ文書を移動し（複数ある場合のみ表示。提案はそのスペース用に計算し直されます）、**オブジェクト** でそのスペースのオブジェクト（家、車など）を割り当てます。これはオブジェクトのタグを付けることです（**オブジェクトなし** で外します）。どちらも元に戻せます。スマートフォンではこれらは *詳細* シートにあります。

## 拡大表示

ページをタップすると、アプリ内で文書を大きく表示します（全ページ、ズーム付き）。そこから新しいタブで開いたりダウンロードしたりもできます。スマートフォンでは、ページ右上のボタンで幅いっぱい（上下に動かせます）と高さいっぱいを切り替えられます。

## 回転したページと似た書類

- **ページが回転しているようです：** Docs はスキャンを読む前に向きを確認します。確実なときはページを正しい向きで読み、*回転* か *そのまま* を尋ねます（カード上の 1 行、どちらも元に戻せます）。**ページ**（詳細内）で任意のページを手で回転したり、書類を分割したりできます。原本ファイルは決して変更されません。
- **次と似ています …：** 同じスペースの別の書類と似ている書類（同じ差出人・日付・金額、またはほぼ同じテキスト）はそれを示します。*確認* で表示し、もう一方を開く、**重複ではない** とマークする、またはこちらをごみ箱へ移します。Docs が重複を自動で削除することはありません。
- **不完全なスキャン：** 1枚抜けていたために書類の束をもう一度スキャンした場合、Docs はページを比較し（テキストとその数字、テキストがなければページ画像）、両方に表示します：「すべてのページが…にも含まれています、あちらには追加でページ 3」。*不完全な方を削除…* は完全な方へ引き継ぐ内容（タグ、種類、差出人、フィールド、ASN、メモ、リマインダー）を示し、両方の値が異なる所では尋ねます。その後、不完全な方はごみ箱に移ります（元に戻せます）。**不完全ではない** で表示が消えます。自動では何も起きません。

## スマートフォンと狭いウィンドウ

ページはカードの上部いっぱいに表示され、その下にタイトル、入りきる値（取引先、日付、金額、種類 …）の 1 行、タグと提案されたタグのチップ、3 つのボタンが並びます。チップは幅いっぱいに並び、スマートフォンでは 1 行、広いウィンドウでは最大 2 行です。**×** でタグを外し、提案（**+ 名前**、点線）をタップすると付きます。どちらも元に戻せます。入りきらないものは **+N** の中です。値（**詳細**）、**+N**、**+ タグ** をタップすると、すべての値、すべてのタグ、タグの提案とその理由がシートに表示されます。長いタイトルやタグ名は「…」で終わります。

不明な語が黙って作成されることはありません。新しいタグは、あなたが採用したときにだけ追加されます。

**幅の広いカードでのページの幅：** ページと項目の間の線をドラッグすると、ページを広く・狭くできます（線にフォーカスがあるときは ← →）。ダブルクリックで自動の幅に戻ります。ブラウザーが覚えています。
`,"./ja/start.md":`# はじめに

Docs はあなたの紙の書類とファイルを保管します。新しいものはすべてまず **スタック** に届き、そこで候補を確認して保管します。探すときは **検索、タグ、ビュー** を使います – フォルダーはありません。

- **取り込む:** アップロードボタン、ウィンドウへのファイルのドラッグ、スマートフォンでのスキャン、自分のアドレスへのメール、メールボックス、ネットワークフォルダー、または Paperless-ngx や Papra からのインポート。
- **保管する:** [スタック](/) で候補を採用する（↵ キー）か、修正します。
- **探す:** 上部で検索します – 質問形式でも可能です（「自動車保険はいつ終わる？」）– または [文書](/documents) でビューを開きます。
- **対応する:** [タスク](/tasks) に期日が来たものが表示されます（例: 期日のある未払いの請求書）。
`,"./ja/stats.md":`# 統計

[統計](/stats)ページ（サイドバー、電話では *その他* の中）は、アーカイブの数値とグラフを表示します。対象はあなたが閲覧できる文書だけです。各タイル、各バー、各月をクリックすると、まさにその文書の一覧が開きます。

## ページに表示されるもの

- **タイル：** 期間内の文書、30（と 90）日以内の期限、期限切れでまだ *unpaid* のもの、スタックと最も古い文書、原本の保存容量。
- **月ごとの文書：** 文書の日付ごとと、Docs に入った日ごと。3 年を超えると年ごと。マウスか矢印キーで月の数値が見え、クリックか Enter でその月の文書が開きます。
- **種類別、よく出てくる取引先、よく使うタグ：** 長い順のバーで表示。
- **通貨ごとの金額：** 月または年ごとの合計（クレジットノートを含む）。
- **スタック：** 文書がどのくらい待っているか。
- **認識：** 学習した提案が変更されずに採用された頻度（[学習内容](/help/learned)を参照）と、テキストの出どころ（テキスト層、文字認識、AI 文字認識）。
- **表で表示：** どのグラフにもリンク付きの表があり、スクリーンリーダーや書き写しに使えます。

## 期間とスペース

上部で**スペース**（またはすべて）と文書の日付の**年**を選びます。初期設定は昨年と今年で、*すべての年* で全期間になります。期間を選ぶと、日付のない文書は一覧の日付絞り込みと同じく除外されます。スタック、期限、保存容量、認識は現在の状態を示し、スペースだけに左右されます。

## 数え方

- 上位のタグは下位タグの文書も数えます。各文書は一度だけで、一覧のタグ絞り込みと同じです。
- 金額を通貨をまたいで合算することはありません。**クレジットノート**はマイナス、**督促状**は数えません（請求書の繰り返しのため）。オブジェクトの費用と同じです。
- ゴミ箱と共有受信箱は数えません。
- 非常に大きなアーカイブでは、Docs は数値を最長 1 分間保持します。小さなアーカイブは常に数え直します。

## もっと色を

[設定 › 一般](/settings)で**色づかい**を *カラフル* にします（初期設定は *控えめ*、ブラウザごと）。文書の種類に色が付き、タグはチップを色付けし、メニューのアイコンがカラーになり、タイルと見出しに色の帯が付き、スタックでは見つかった値が緑、確認が必要な値が黄色の地になります。色は選んだ配色から取られ、文字は読みやすさのため文字色のままです。
`,"./ja/workflows.md":`# ワークフローとタスク

ワークフローは道具箱です: 何かが起きた **とき**、**かつ** 条件を満たすと、アクションを **実行** します。設定は [設定 › ワークフロー](/settings/workflows) で行います。複数のユーザーがいる場合、共有のワークフローは管理者が変更します。

- **トリガー:** 文書が届く、保管される、タグが付く、日付が近づく、定期的（毎日、毎週、毎月）、ボタン、**値が変わったとき**（タグ、種類、差出人、金額、日付、独自フィールドなどから選択。同じ値を保存し直しても変更ではなく、ワークフロー自身の変更でそのワークフローが再び始まることはありません）。
- **条件:** 種類、タグ、取引先、金額、期日、状態、取り込み経路（*ソース*）、**メールボックス**（メールが来たメールボックスの名前、例: *送信済み*）、本文、独自フィールド。*文書が届いたとき* は種類がまだ提案にすぎないことが多いため、「メールボックスが 送信済み かつ 種類が 請求書」には *ファイルされたとき* を使います。
- **アクション:** タグの追加・削除、フィールドの設定（例: today、today+14、候補）、リマインド（**宛先** 欄：人、領域、グループ、文書の領域。[リマインダー](/help/reminders)を参照）、ログへの記録。
- **ボタン**（例: 「支払済み」）は、条件に合うすべての文書に表示されます – リマインダー内のリンクとしても表示されます。
- 標準のテンプレート: *請求書を検出、期日前にリマインド、支払済み*。無効になっているもの: *未処理の文書*、*紙の廃棄*。
- **既存の文書に適用**（保存済みのワークフローで）は、条件を満たす既存の文書にそのアクションを実行します：まずプレビュー、その後元に戻せる一括変更として実行します。古い文書についてはメッセージは送られず、リマインドの手順はタスクタグを付けるだけです。
`,"./zh/ai.md":`# AI 和代理（订阅）

在 [管理 › AI](/admin/ai) 中，你可以为每项任务选择一个服务：**建议、提问、信件回复、文字识别、语义搜索**。

- 本地（Compose）、Ollama、Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务。
- **代理（订阅）：** 用你的订阅使用 Claude Code、Codex 或 OpenCode，而不是 API 密钥。可直接在设置中安装和登录（终端中有可点击的链接）。代理不能使用 shell，也不能访问文件；使用 Docs 的工具时，它以提问者的身份工作，只能看到此人可见的内容。删除、移动、共享、更改权限以及描述中写有“recorded as a proposal”的其他工具会成为提议，需由人确认；其他更改——文档的字段、文本和标签，对象及其费用——会直接执行；仅限人员使用的工具会被拒绝。订阅是个人的。
- **代理可以做什么、不可以做什么：** 它可以回答问题、读取页面图像进行文字识别，并在开启 Docs 的工具时以提问者的身份搜索、阅读和更改 Docs（部分更改只能作为提议，见上文）。它不能执行命令，不能读取、写入或修改文件，不能访问或搜索网络，也不能启动自己的子代理。Claude Code 在每次会话中都会收到这些限制；对于 Codex 和 OpenCode，Docs 在每次启动前把固定设置写入它们的主目录（那里的更改会被覆盖），让 Codex 保持只读，并拒绝所有不是针对 Docs 自身工具的权限请求。在代理容器中，Codex 另有一个受保护的策略文件，只允许只读模式。Codex 仍会向模型显示其编辑文件的工具，但每次编辑都需要权限，而 Docs 会拒绝。如果 Docs 无法确认这些限制（未检查过的版本、仍提供的工具、自定义代理命令），管理 › AI 会显示警告。
- **独立容器：** 使用 Compose 时，代理在容器 \`agent\` 中运行（在 \`COMPOSE_PROFILES\` 中加入配置文件 \`agent\`），接触不到 Docs 的数据、数据库和 \`.env\`。Docs 在那里只启动固定的命令（运行、安装、登录、退出登录、状态）；开启 Docs 的工具后，代理只能用短期令牌访问它们。不使用 Compose 时（试用、Windows），代理在 Docs 进程内与其数据一起运行，设置页面会注明这一点。
- 网络之外的服务只有在你确认文档内容会发送到那里之后才会运行。

## 本机上的 AI 工具（桌面应用）

桌面应用自己的 Docs 不附带 AI 模型：可选择外部服务商、你自己的服务（你自己运行的 Ollama 或 LM Studio，作为*自有服务*）以及你订阅中的代理——那里不提供 Compose 服务。

当[桌面应用](/help/desktop)处于 *仅此计算机* 模式时，本地 AI 工具可通过 MCP 使用密钥访问 \`http://127.0.0.1:<端口>/mcp\` 上的 Docs。应用在 *本机 › 连接 AI 工具* 中显示地址、密钥，以及适用于 Claude Code（\`claude mcp add …\`）、Claude Desktop 和其他 MCP 客户端的现成设置；**更新令牌**会使旧密钥失效。该密钥**仅用于 AI 工具（MCP）**，以第一个管理员（在应用中：你）的身份和权限操作。仅限人员使用的工具（密码和登录、设备、导入和恢复，以及 AI、邮件接收和完整性检查等设置）会被拒绝。删除、移动、合并、共享、更改权限以及描述中写有“recorded as a proposal”的其他工具会成为建议，需你在 Docs 中确认；其他所有更改——文档的字段、文本和标签，新的标签和名称，对象及其费用——会直接执行。在服务器上，管理员设置 \`DOCS_AI_TOKEN\`（至少 20 个字符）后，Docs 也接受这样的密钥。它不能打开 Docs 的其他部分（应用为窗口和上传使用自己的密钥）。请像密码一样保管。

你订阅中的代理（Claude Code、Codex、OpenCode）在此模式下运行于 Docs 内部，需要计算机上安装 **Node.js**；应用不附带它。如果缺少，[管理 › AI](/admin/ai) 会提示——请从 [nodejs.org](https://nodejs.org/) 安装。

## 一切都可通过 API 和 MCP

Docs 的每项功能都可以通过 API（REST，\`/api/v1\`，说明见 \`/docs\`）和 MCP（\`/mcp\`）使用，权限与应用中相同。AI 工具以其服务的人的身份操作；删除以及涉及权限或他人的更改只作为建议。只有少数路径无法成为独立功能（用浏览器 Cookie 登录、以数据流方式下载和上传文件、投递端口）；README 中列出了它们。

## AI 代理技能（Skill）

Docs 自带一个技能，教 AI 代理正确使用 Docs：哪些操作可以直接执行、哪些会成为提议，如何搜索，如何在不让 Docs 学错的前提下归类文档，对象费用，银行文件——以及绝不把不同货币的金额相加。MCP 客户端可直接从 Docs 获取：资源 \`docs://skill/…\`、提示 \`docs_skill\`（许多客户端中显示为斜杠命令）或工具 \`agent_skill\`；使用您订阅的代理已内置该技能。用于 Claude 或 Claude Code 时，请在 [管理 › AI](/admin/ai) 中下载（*下载技能*），并将 ZIP 作为技能添加。

## 文档上的 AI

- **提问：** 在文档页面，**提问**会打开与 AI 关于该文档的对话；在文档列表中勾选最多 20 份文档并选择**就这些文档提问**。追问会保留上下文。回答会以 [1]、[2] 注明所依据的段落（Docs 知道页码时附上页码）；点击即可打开文档。只有你有权阅读的文档才会发送给模型；过长的文档会缩减为与问题最相关的段落（回答会注明）。对话只保存在你的浏览器标签页中，Docs 不保存任何内容。
- **自定义字段：** 在[设置 › 归档](/settings/filing) › 自定义字段中，为字段勾选 **AI 可建议**，并可添加提示说明要查找什么。读取文档时，AI 会为其空间中空着的字段提出值，并按类型检查（选项必须是其中之一，日期必须是日期）。这些值以 ✦ 建议显示在字段下方：点击即可采纳。由你、工作流、文件夹名称或邮件标记设置的值绝不会被替换。在文档上点击**建议字段**，或对多份文档使用批量操作，会重新询问；你在同一空间其他文档中设置的值会作为示例，因此一次更正就能改进下一次建议。
- **期限：** 见[提醒](/help/reminders)；在那里，**使用 AI** 也会询问模型。
- **给 AI 的提示：** 在[设置 › 归档](/settings/filing) › AI 提示中，按空间和/或文档类型填写简短文本，例如“X 市政公司的发票总是电费”。它们会加入关于此类文档的每次请求（建议、字段、期限、提问）。多人使用时只有管理员可以修改；代理只能提出修改建议。它们包含在备份中。
- 规则与其他地方相同：只有在[管理 › AI](/admin/ai) 中确认后，你网络之外的服务才会收到文档；代理以提问者的权限行事。
`,"./zh/apps.md":`# 应用

套件中的其他应用会把文件存入 Docs，主要是 MiniERP（发票、送货单、物料和项目的文档），也包括 Vereinsheim 或房屋出租应用。应用保存引用和预览，Docs 保存文件（版本、安全检查、文本、保留期限）。每个应用都以相同方式连接，并始终是其业务记录的所有者。

## 服务令牌

- 应用使用自己的**服务令牌**访问 Docs。令牌代表应用而不是个人：只能访问该应用的文档，访问不到你的文档，也不能更改人员、设置或权限。
- 管理员在 [管理 › 应用](/admin/apps) 中创建令牌：应用（例如 \`erp\` 或 \`vereinsheim\`）和一个标签。令牌只显示**一次**；请把它交给应用（例如写入其 \`.env\`）。Docs 只保存它的指纹。
- **撤销**会立即使其失效。令牌也可以来自服务器环境（\`DOCS_APP_TOKENS\`）；页面会显示哪些应用有令牌，但从不显示令牌本身。名称 \`docs\` 和 \`system\` 已保留。

## 连接应用

- 谁可以阅读应用的文档由应用决定。Docs 通过应用的**连接**询问它：应用的地址，以及应用为 Docs 提供的读取权限查询令牌。Docs 只把各应用自己的令牌发给它，也只询问它自己的文档。
- **应用自行登记连接**，使用自己的服务令牌：它把地址和令牌发给 Docs（\`POST /api/v1/apps/links\`），并通知管理员。这样任何 Docs 管理员都无法把应用的连接指向自己的服务器。令牌加密保存，之后不再显示；更换地址需要重新提供令牌。只有当服务器设置 \`DOCS_APP_LINKS_ADMIN=1\` 时，管理员才能在 [管理 › 应用](/admin/apps) 中自行设置连接。
- 服务器也可以在环境中设置：应用 \`erp\` 使用 \`DOCS_APP_ERP_URL\` 和 \`DOCS_APP_ERP_CAN_READ_TOKEN\`，其他应用同样使用大写的应用名称（\`DOCS_APP_VEREINSHEIM_URL\` …）。这样的连接会显示在页面上，但只能在服务器上更改。
- 应用卡片上的**测试**会就一条虚构记录询问应用，并说明它是否按约定回答、拒绝了令牌或无法访问。
- **移除连接**会立即停止询问该应用：在重新设置连接之前，没有人能在 Docs 中看到其文档。
- 连接 ERP 后，Docs 就是 ERP 的文件服务：邮件经由 ERP 传入，Docs 不再收取自己的邮箱。在页面上设置这样的连接前会先确认，并显示邮箱数量；移除后会重新收取。其他应用的连接不影响 Docs 的邮件。
- 人员、群组和登录不通过 Docs 共享：共同的登录服务（例如 Authentik）让每个人用一个账户使用所有应用，每个应用保留自己的权限。

## 谁能看到应用的文档

- 应用拥有其业务记录，因此 Docs 不在其上保存任何权限。当你在 Docs 中打开某个应用的文档时，**Docs 会询问该应用**你是否可以阅读该记录；三秒内没有回答即视为否。如果应用没有回答，Docs 在五秒内不会再次询问它——其他应用照常询问。除此之外，任何人（包括管理员）都不能与人员或群组共享应用的空间；唯一的例外见下一条。
- 应用可以允许 Docs **通过群组授予读取权限**（Vereinsheim 允许，ERP 不允许）。管理员随后在 [管理 › 人员](/admin/people) 中向某个群组开放该应用的文档：其成员无需询问应用即可直接在 Docs 中阅读该应用的**所有**文档，并在左侧的“文档：…”中找到它们。默认情况下没有人拥有此权限，管理员也不例外；它不允许修改或删除。撤销后立即失效。
- 应用的文档在 Docs 中是**只读**的：在应用中修改和删除。工作流、批量修改和 AI 代理都不会动它。
- 应用的文档不在你的堆栈或列表中；你从应用中打开它们。代理和 API 客户端可以通过列表筛选 \`owner_app\`（例如 \`owner_app=erp\`）找到它们——按你的权限，并且只包括应用允许你阅读的文档。
- 没有连接（地址和令牌）时，除上述通过群组的方式外，任何人都无法在 Docs 中看到应用的文档，管理员也不例外。
- 未启用登录（\`DOCS_AUTH=none\`）时，Docs 从不询问应用：应用账户的权限不能交给任何能访问 Docs 的人。此时只有应用本身能读取其文档；[管理 › 应用](/admin/apps) 会说明这一点。
- 应用删除的文档在 Docs 中对你也不可见，回收站中也看不到；只有应用能把它恢复。
- 应用设置的标签、往来方和类型是共享的主数据：每个人都能看到它们的名称，即使它们只出现在应用的文档上（数量只统计你可以阅读的内容）。机密术语不应放进应用的标签中。

## 先文件，后引用

- 应用先把文件存入 Docs，再保存自己的业务记录。自己的步骤成功后，它会在 Docs 中**确认**该文件。
- 应用在 24 小时内（\`DOCS_APP_BIND_HOURS\`，所有应用相同）未确认的文件会移入回收站，不会留下半途而废的内容。迟到的确认会将其恢复；应用自己删除的文件则留在回收站中。
- 文件的新版本会添加到同一文档中；旧版本保持不变。
- 检查扣留的文件会进入[隔离区](/admin/quarantine)。管理员在那里只能看到应用的文件显示为“应用的文件”（例如“ERP 的文件”），没有名称和引用，可以丢弃但不能放行：由应用用自己的令牌决定，并附上会保留在历史记录中的理由。
- 当完整性检查发现某个应用文档的文件缺失或被更改时，报告只写应用的文档（例如“ERP 文档”）及其 ID 和记录类型（例如 \`purchase_doc\`），从不写标题。检查备份时也是如此。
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

所有设置都在 [管理 › 备份](/admin/backup) 中（管理员）。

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

## 文件加密

Docs 可以将保存的文件以加密形式存放在磁盘上：原件、预览图、副本和隔离区。一切照常工作。新安装默认开启；已有安装由管理员在此开启。现有文件在后台转换，期间仍可读取；关闭后会重新解密。

- **密钥**是数据文件夹中的 \`files.key\`，或 \`.env\` 中的 \`DOCS_FILES_KEY\`。**请在别处保留一份副本：没有密钥，文件将无法恢复。**备份不需要密钥。
- **不加密：**数据库中的文本、标题和搜索索引，备份，导出文件夹，以及在监视文件夹中等待的文件。
- **可以保护**位于 NAS 或其他磁盘上的文件夹及其副本，前提是密钥不在旁边。若电脑被盗，只有加密整个磁盘才有用。
- **没有 Docs 时**，脚本 \`tools/docs-decrypt.py\` 可用密钥读取文件。

## 导出文件夹

![管理 › 备份 中的导出文件夹](/help/export-folder.png)

除了备份之外，Docs 还可以自动保持一个**导出文件夹**为最新（管理 › 备份 › 导出文件夹）：逐位保持原样的原件（每个文档取其最新版本：已填写的表单保持填写后的样子），按 \`{space}/{year}/{date}_{title}\` 这样的模式命名；一个可在任何浏览器中离线搜索的 \`index.html\`；\`index.csv\` 和 \`docs.json\`。可选在 \`archive/\` 中生成副本：有旋转页面的文档按显示方向保存，或每个文档的**可搜索 PDF**——按显示方向旋转，扫描页面带不可见的文字层（页面图像保持原样）。有变更时它每隔几分钟运行一次，只写入有变化的内容；移入回收站或合并到其他文档中的文档会从中移除，你自己放入的文件会保留（\`index.html\`、\`index.csv\` 和 \`docs.json\` 除外，它们由 Docs 写入）。它包含所有空间的文档：只与可以查看全部内容的人共享。它不是备份：没有回收站、没有旧版本、无法恢复。文件夹由运行 Docs 的人设定（\`DOCS_EXPORT_DIR\`，在 Compose 中为 \`./export\`）。

## 恢复

- **在应用中：** 备份集旁的“恢复”会找回此处缺失的所有文档——ID、标签、文本和回收站状态都保持不变。不会覆盖或删除任何内容。新启动的安装中已有的内容（内置标签、文档类型和对象类型、第一个管理员）会按名称对应，而不会重复；无法恢复的行会在恢复后列出。
- **完全回到某个状态**（替换全部内容）：停止 Docs，清空数据卷，然后运行 \`docker compose run --rm docs python -m app.backup restore /backups/<set>\`。使用 SQLite 时会用数据库副本；使用 PostgreSQL 时会根据 \`docs.json\` 重建全部内容。对于差异备份集，请指定该差异备份集；它的完整备份集必须位于旁边。
- **迁移到别处：** \`docs.json\` 和 \`SPEC.md\` 描述了其他程序（或 AI）接管这些文档所需的一切。

## 备份集还包含什么

除文档外，备份集还包含 Docs 学到的内容（[设置 › 已学习](/settings/learned)：各空间的建议词、共享收件箱的收件人、对象的费用类别）以及邮件接收名单；恢复后，建议和共享收件箱照常工作。登录会话、代理和设备密钥、投递链接、日历订阅和秘密邮件地址永远不会以有效状态恢复：每个人都需要重新登录并生成新链接。即使没有数据库副本（PostgreSQL），备份集也是完整的：每张表都在 \`data/\` 中，人员可以用自己的密码登录。邮箱、来源和 AI 的已存密码仍以本安装的密钥加密，而该密钥不在备份集中——请单独保管；没有它，这些密码需要重新输入。 用密码打开过的文档会连同已解锁副本一起恢复（无需密码）；已记住的 PDF 密码在备份集中仅以加密形式存在，在另一台机器上恢复后只有使用相同的安装密钥才能使用。网页和 Office 文件会连同转换生成的 PDF 一起恢复，恢复后无需转换服务。

## 合同和账户已移除

合同和账户已从 Docs 中移出（它们属于 ERP）。更新后首次启动时，Docs 把所有合同、数值、账户、记账、付款关联和转账文件写入数据文件夹中的 \`removed-contracts-accounts-<日期>.json\`，并从数据库中删除；对账单文件仍然是文档。此后创建的每个备份集都在 \`removed/\` 下包含该文件，以便 MiniERP 或其他程序接管这些数据。恢复时会把该文件放回数据文件夹，之后的备份集会继续包含它；恢复更新之前的备份集时，不会导入其中的合同和账户，而是把这些行写入这样的文件并给出提示。

## 更新

在更新修改数据库之前，Docs 会自动创建一个备份（\`…_before-update-<旧>-to-<新>\`）；全新的空安装不需要。若该备份失败——磁盘已满、Docs 无权写入的文件夹——Docs 不会启动，并在日志中说明原因；管理员腾出空间或修复文件夹（或者，仅在有自己的备份时，用 \`DOCS_SKIP_PRE_MIGRATION_BACKUP=1\` 启动一次）。本页显示上次更新及其备份。\`.env\` 中的旧设置名称继续有效，并在日志中给出警告。更新后每个人会看到一次 **新功能**。
`,"./zh/desktop.md":`# 桌面应用

适用于 **Windows、Linux 和 macOS** 的桌面应用在自己的窗口中显示 Docs，并补充浏览器做不到的功能：**监视文件夹**、**发送到 › Docs**、**扫描仪**以及**通知区域**图标。它在首次启动时选择两种模式之一：

- **连接到 Docs 服务器：** Docs 运行在服务器、NAS 或你的公司中；本应用是客户端。如果 Docs 已在某处部署或有多人使用，请选择此项。
- **仅此计算机：** 应用在后台启动自己的 Docs——无需服务器、无需 Docker、无需登录。文档保存在你的用户文件夹中。适合试用 Docs，或只有你在这台电脑上使用。参见[迁移到服务器](/help/desktop#迁移到服务器)。

![桌面应用的两种模式：连接到 Docs 服务器，或仅此电脑](/help/desktop-modes.png)

## 配置

计算机的每个用户账户都有自己的设置。如果多人共用一个账户，请为每人添加一个**配置**：各有自己的 Docs 地址、自己的连接（登录）和自己的监视文件夹（可以有多个）。可在窗口和通知区域切换配置；某个配置文件夹中的文件只会进入该人的 Docs。

配置文件会把登录和文件夹分开，但**不是安全边界**：使用此计算机账户的任何人都能打开每个配置文件；在重要场合，请让每个人使用各自的账户。在 macOS 14 及更高版本上，每个配置文件都有自己的浏览器存储；在较旧的 macOS 上所有配置文件共用一个，因此切换配置文件会让另一个在其窗口中退出登录。**删除配置文件**会删除其仍在应用中等待的文件（发送到、尚未发送的扫描）以及窗口中的登录，并在 Docs 中终止其密钥——如果当前无法连接，则在 Docs 可访问后再终止。

## 连接

对于服务器配置，应用会打开 Docs；照常登录即可。随后 Docs 会询问**连接桌面应用？**并显示一个代码——应用会显示相同的代码。点击**连接**后，应用获得自己的密钥：它**只能把文件放入你的个人空间**，并询问 Docs 已有其中哪些文件，别无其他（不能搜索；只有你允许*归档作为驱动器*后才能读取，见下文）。在 [设置](/settings) › *桌面应用* 中可以看到已连接的应用，并用**断开**移除；*在所有地方退出登录*和重置密码也会结束连接。密钥保存在系统钥匙串中。

如果前面有登录服务（Authelia），只有应用的上传路径可以绕过它；Docs 自己检查密钥。使用 Authentik 时，请把 \`^/api/v1/device/(claim|me|upload|has-files|disconnect)$\`和 \`^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$\` 添加为免认证路径。

一年未使用的密钥会自动失效；每次上传都会续期。管理员可在那里看到所有人的桌面应用并断开任意一个。重新连接配置文件会终止其旧密钥。只有在明确警告之后，才接受此计算机和家庭网络之外的 \`http://\` 地址：文档和密钥将以未加密方式在网络上传输——请使用 \`https://\`。

## 监视文件夹

一个配置可以监视任意多个文件夹；默认建议 \`文档/Docs/<名称>\`，用**添加文件夹…**可添加更多。其中的新文件会发送到 Docs。每个文件夹有自己的**设置**：每个文件都会获得的标签、往来方、文档类型、自定义字段（\`名称=值\`）以及**子文件夹层级**——留空时每个子文件夹名称都成为标签；否则与文件夹脚本相同，例如 \`korrespondent,feld:Jahr\` 会把 \`Stadtwerke/2026/发票.pdf\` 变成往来方 *Stadtwerke*、字段 *Jahr* = 2026 的文档。

- **保留文件**（新文件夹的默认设置）：应用会记住每个文件的校验和（SHA-256）。重命名或复制的文件不会再次发送；在原处修改的文件会成为其文档的**新版本**（标签和值保持不变）。
- **移到子文件夹：**已发送的文件移到 **Gesendet**（或当时语言的 *已发送*），保留其子文件夹；被拒绝的文件移到 **Docs-abgelehnt**。来自旧版应用的文件夹继续这样处理。
- **删除：**已发送的文件会被删除；被拒绝的文件移到 **Docs-abgelehnt**。

**排除**接受模式，每行一个：\`*\` 和 \`?\` 匹配名称内部，\`**\` 跨越文件夹；不含 \`/\` 的模式适用于文件名和文件夹名（\`Thumbs.db\`、\`草稿\`），含 \`/\` 的模式适用于文件夹内的路径（\`归档/*.pdf\`）。新文件夹默认带有 \`*.tmp\`、\`~$*\`、\`Thumbs.db\`、\`desktop.ini\`、\`.DS_Store\`、\`*.bak\` 和 \`*.lnk\`；未下载完的文件和以点开头的名称总是被跳过。

仍在写入的文件要等到不再变化才会被取用。**离线**时文件只是等待，稍后再上传。通知区域可暂停所有监视文件夹，文件夹的设置可以单独关闭它。每个文件夹显示上次检查时间、最近发送的文件以及出了什么问题；**立即检查**会马上查看，即使在 Docs 没有回应后的暂停期间也一样。

发送之前，应用会询问 Docs 新文件中哪些它已经有了——只在你能看到的文档中，只按校验和——并跳过这些文件。只有 Docs 本身会把文件移到 **Docs-abgelehnt**（不接受的类型、太大）；前置代理的错误或错误的地址会让文件继续等待。无法读取的文件（被其他程序打开）会被跳过并显示，其他文件继续。发送期间发生变化的文件会留下，稳定后再次上传；Docs 已有的文件绝不会发送两次。

## 发送到和打开方式

- **Windows：** 右键单击文件 › **发送到 › Docs**，或 *打开方式 › Docs*。
- **Linux：** 在文件管理器中使用 *打开方式 › Docs*。
- **命令行：** \`docs-desktop --send 文件1.pdf 文件2.jpg\`。

文件会发送到标记为 *用于“发送到”和扫描仪* 的配置；原文件保持原位。

## 扫描仪

- **Windows：** WIA——几乎所有厂商的扫描仪。选择扫描仪，扫描一页或多页（也可使用进纸器）；它们会合成**一个 PDF**。不提供 TWAIN：WIA 覆盖相同的设备。
- **Linux、macOS：** 使用程序 \`scanimage\`（软件包 *sane-utils*，macOS 上为 Homebrew 的 *sane-backends*），每次点击扫描一页。没有它则扫描不可用。

已有的 PDF 绝不会被修改；扫描结果会生成新的 PDF，且不会重新压缩图片。

## 归档作为驱动器

在*配置*下，**把归档显示为驱动器**会在资源管理器（Windows）或文件管理器（Linux）中以文件夹显示你在 Docs 中可读取的内容：**标签**、**往来方**、**类型**、**年份**。标签文件夹里是它的文档，以及作为子文件夹的下级标签和这些文档还带有的标签——*标签 › A › B* 里是同时带 A 和 B 的文档，依此类推直到单个文档。文件名为 \`<日期> <标题>.<扩展名>\`；网页和 Office 文件以其 PDF 出现，其他都是原件。

- **先允许：**只有你在 Docs 的 [设置](/settings) › *桌面应用* › **归档作为驱动器** 中允许后，应用才会读取（应用会用**在 Docs 中允许**打开该页面）。你可以随时在那里收回；上传照常进行。驱动器显示的正是你在 Docs 中可读取的内容。
- **Windows：**驱动器以 **Docs (<配置>)** 出现在资源管理器的导航窗格中，与 OneDrive 一样。文件只在打开时才加载（*仅在线*）；*始终保留在此设备上*和*释放空间*照常可用。
- **Linux：**驱动器通过 FUSE 挂载到 \`~/Docs (<配置>)\`（可更改）；普通用户需要 \`fusermount3\`（软件包 *fuse3*）。
- **只读：**删除、重命名和移动会被拒绝——请在 Docs 中操作；应用会说明原因。放入顶层 **Eingang** 文件夹的文件会像监视文件夹中的文件一样上传，然后离开该文件夹；在 Windows 上，放在别处的文件会被移到 *Eingang*。
- Docs 中的更改几秒后出现（*检查更改的间隔（秒）*，默认 30，且应用窗口获得焦点时也会检查）。macOS 暂不支持：需要 File Provider 和 Apple 开发者账户。

## 仅此计算机

Docs 运行在 \`http://127.0.0.1:<端口>\`，只响应本机。没有应用保存在你钥匙串中的密钥，本机的其他账户和程序无法获取任何内容。

- **本地端口：** 默认 8765（或下一个空闲端口）。可在应用的 *本机* 中更改；如果启动时端口被占用，应用会提示并提供一个空闲端口。
- **文字识别：** Windows 上应用自带德语和英语；其他语言在 [管理](/admin/ocr-languages) › *文字识别语言* 中安装。Linux 和 macOS 上请安装 Tesseract（\`tesseract-ocr\`、\`tesseract-ocr-deu\`；macOS：\`brew install tesseract tesseract-lang\`）。
- **AI：** 应用不附带任何 AI 模型。建议、提问、难以识别的扫描件的 AI 文字识别以及语义搜索，使用你在 [管理 › AI](/admin/ai) 中选择的服务商——Claude、OpenAI、Mistral、Gemini、OpenRouter 或你自己的服务（例如你自己运行的 Ollama 或 LM Studio）——或你订阅中的代理。只有在你确认后，文档内容才会发送到外部服务。没有 AI 时，一切都通过规则和学习运行。
- 本机上的 **AI 工具**（Claude Code、Claude Desktop、其他 MCP 客户端）：参见 [AI](/help/ai)。
- 日志：*本机 › 打开日志*。如果 Docs 意外停止，应用会重新启动它。
- **HTML 文件**（例如保存的电子邮件或发票）：应用使用系统的网页视图将其转换为 PDF——Windows 上为 WebView2，macOS 和 Linux 上为 WebKit——就像服务器上的 Gotenberg。整个过程不可见、不运行 JavaScript，也不从互联网加载任何内容：因此 PDF 中缺少外部图片和字体。*本机* 显示 **HTML 显示：开启**。Office 文件在这里仍只保留文本。

- **安全：** 应用只与自己的 Docs 通信——在交出密钥或任何文件之前会先验证证明——并让数据文件夹只对你的账户可读。应用崩溃后仍在运行的 Docs 会在下次启动时被结束；两个 Docs 绝不会使用同一份数据。

## 迁移到服务器

两种模式之间不会同步。迁移步骤：

1. 在应用的 Docs 中：[管理 › 备份](/admin/backup)——创建备份集。
2. 在服务器上部署 Docs 并在那里恢复备份集（[备份](/help/backup)）。
3. 在应用中：添加“连接到 Docs 服务器”配置，然后移除 *本机* 配置（其数据会保留在你的用户文件夹中，直到你删除）。

## 安装

Windows（\`.exe\`）、Linux（\`.deb\`、\`.rpm\`；使用系统的 WebKitGTK 和 GTK，不提供 AppImage；需要 Ubuntu 26.04 或至少带 glibc 2.43 和 WebKitGTK 2.52 的发行版，Debian 12/13 和 Ubuntu 22.04/24.04 太旧）和 macOS（\`.dmg\`，仅限 Apple 芯片，不支持 Intel Mac）的安装程序在发布页面提供。它们尚未签名：Windows SmartScreen 会询问一次（*更多信息 › 仍要运行*）；在 macOS 上首次请右键单击应用 › **打开**（或 *系统设置 › 隐私与安全性 › 仍要打开*）。

## 更新

应用在启动时以及每天一次查找新版本（*关于 › 检查更新*，默认开启；**立即检查** 会马上查找）。发往 GitHub 的只有对最新版本号的查询——不含文档、设置或任何标识。有新版本时，通知区域和窗口会显示 **可更新到 <版本>**。

在 Windows 和 macOS 上，**安装并重新启动** 一键完成安装：应用下载更新、检查其签名、正常停止 *仅此计算机*、安装并重新启动。没有你的点击绝不会安装任何东西。在数据库发生变化之前，Docs 会在下次启动时自行创建一个备份集。在 Linux 上以及没有签名的版本中，应用只显示 **新版本 <版本>** 和指向发布页面的链接；请在那里获取新的软件包或安装程序。

如果你的 Docs 服务器要求更新的应用，配置文件会显示 **服务器要求至少版本 <版本>**，并提供相同的操作。

## 管理员：预设服务器

分发时可以预设 Docs 地址，使用 \`docs-desktop --server https://docs.example.com\` 或文件 \`docs-desktop.json\`：

\`\`\`json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
\`\`\`

- **Windows：** 将文件放在安装程序 \`.exe\` 旁边；安装程序会把它复制到安装文件夹中 \`docs-desktop.exe\` 的旁边。
- **macOS：** 放在 \`Docs.app\` 旁边，或放为 \`/Library/Application Support/Docs/docs-desktop.json\`。
- **Linux：** \`/etc/docs-desktop.json\`（或放在程序旁边）。

在没有配置文件的首次启动时，应用会据此创建服务器配置文件并直接显示连接代码；它从不更改已有的配置文件。\`label\` 为配置文件命名（为空：计算机和账户名），\`local_allowed: false\` 隐藏 *仅此计算机*。互联网上的 \`http://\` 地址会像手动输入时一样先询问。
`,"./zh/documents.md":`# 搜索、筛选、提问

[文档](/documents) 首先以磁贴形式显示你的**视图**：默认有 *待办、未付款、最近归档、今年报税、合同和保险、银行对账单、纸质原件、回收站*——外加你自己的视图。

- 顶部的**搜索**：按字词、含义或两者兼用。如果输入像一个问题，AI 会在结果上方作答，并附上来源 [1]、[2]。搜索框右侧的 **✦ AI** 标志表示 AI 可以回答问题；点击它会把文字作为问题提出，即使看起来不像问题。
- **字词：**每个字词都必须出现，最后一个也可作为词首匹配（*rech* 可找到 *Rechnung*），“引号中的字词”须按此顺序出现；不区分大小写和重音。最佳结果排在前面，标题和摘要中的匹配处会高亮显示。从结果中打开的文档会在正文中高亮匹配处：**下一处**跳到下一个，✕ 取消高亮。
- 左侧的**筛选**（手机上：“筛选”按钮）：状态、标签分组、往来方、类型、档案盒。多个筛选条件可以组合。
- **更多筛选**（筛选列表末尾）：文档日期和添加日期的起止、同一币种内的金额范围、文档不含的标签、所选标签中的*任一*而非*全部*、自定义字段条件（等于、不等于、早于/小于、晚于/大于、包含、为空、已填写）以及排序（也可按自定义字段）。可以选择多个往来方或类型。已保存的视图、导出和*选择全部 N 个结果*使用相同的筛选。
- **保存为视图**（选择搜索或筛选后出现）会把搜索和筛选变成一个新磁贴；概览末尾的 **+ 新建视图** 磁贴会打开列表并展开筛选（手机上为筛选面板）。视图会保存列表的所有筛选：标签（全部、任一、排除）、往来方、类型、空间、日期和金额范围、自定义字段、可能的重复、不完整的扫描、（纳税）年度和排序。
- 在自己的视图上点 **更改筛选条件**，其筛选会放入常规的筛选选择中，顶部会显示正在编辑哪个视图。**更新视图** 把筛选保存到视图，**另存为新视图** 生成一个副本，**取消** 则保持原样。Docs 自带的视图（例如 *2026 年报税 – 收集中*）保持不变：**复制为模板** 会生成一个可调整的自己的副本。在“编辑视图”中可以排序和隐藏磁贴，自己的视图可以 **重命名** 并用 × 删除。
- **导出 ZIP** 会将当前搜索、筛选或视图的全部结果的原件连同清单（CSV）打包为 ZIP 下载。超过 5000 份文档（\`DOCS_EXPORT_MAX\`）时，文件只包含前面的部分，Docs 会提示。
- 长列表分批加载：在末尾点 **加载更多**。
- **浏览结果：**从列表打开的文档上方显示 **‹ 第 3 个，共 17 个 ›**：箭头、← → 键（输入时除外）以及手机上向左或向右滑动（不从屏幕边缘开始）会打开下一个或上一个结果，并保留搜索标记。表单有改动时会先询问。**← 结果**或返回键回到列表，停在最后查看的文档处。
- **文档页**在标题右侧用符号显示状态：一叠（尚未归档）、文件夹（已归档）、垃圾桶（在回收站中）。**在手机上**文档铺满屏幕直到边缘；它的操作（归档、下载、回复、页面、表单、回收站……）在右下角浮动的 **⋯** 按钮后面。

## 回复信件

在一封信件上，**回复** 会为您撰写回复草稿。

1. Docs 读取信件：寄件人（其地址）、参考编号（客户编号、发票号码、合同编号、对方编号、来信日期）、信件的请求、截止日期和语言。所有内容都可修改。
2. 它会询问无法得知的信息：同意还是反对（及理由）、您建议的日期、其他补充、是否请求对方确认收到。
3. **撰写草稿** 以来信的语言（英语、德语、法语、西班牙语、意大利语、中文、日语）撰写回复：您的地址、地点和日期、带参考编号的主题、称呼、正文、结束语、您的姓名。每个部分都可编辑。
4. **PDF** 将信件下载为新的 PDF（中文或日文信件使用免费字体 Noto Sans：管理员在信件处加载一次——中文 8 MB，日文 4.5 MB，只下载字体文件；在桌面应用自带的 Docs 中会自动加载；只嵌入用到的字符；没有该字体时为文本文件）；**复制用于邮件** 和 **在邮件应用中打开** 提供邮件的主题和正文。
5. **归档回复** 将其保存为来信所在空间中的新文档，并与来信关联（两者上都显示“回复”），带有状态标签 *回复*，还可附带带 **发送给** 字段的截止日期提醒。

您的信件地址按空间在[设置 › 常规](/settings)中设置：个人空间，或您有写权限的实体。该地址永远不会发送给 AI。

- **AI：** Docs 使用 *信件回复* 任务的 AI（管理 › AI；未单独设置时使用建议功能的 AI）。没有 AI 时，草稿由模板和找到的信息生成。
- **自有网络之外** 的 AI 只有在管理员于“管理 › AI”中确认后才会使用，并且 Docs 会在每封信的文本发送前再次询问。
- 只有能读取该信件 **且** 能在其空间写入的人才能回复。代理可以准备和起草回复；归档是需由人员确认的提议。

## 空间

每个文档都位于一个空间中。文档页面会显示它；如果你可以在多个空间中写入，可以在那里选择另一个空间来移动文档。**新文档存放到**（文档和扫描页面）决定上传、扫描和分享的文件去向；每个上传按钮、拖放区域和上传后的提示都会显示它；该选择只在本次会话中有效，退出登录后会回到你自己的空间。**筛选 › 空间** 显示某个空间的文档。只有读取权限时，页面显示文档但不显示表单和修改它的按钮。

## 一次处理多个文档

在列表中勾选文档（卡片角上的方框；按住 **Shift** 会勾选到上一次勾选的位置，键盘上用 Shift+空格也可以；Esc 取消选择）。当显示的文档全部勾选后，**选择全部 N 个结果** 会选中搜索或筛选的每个结果，包括尚未加载的。

- 底部的操作栏一起更改它们：**标签**（添加或移除）、**类型**、**往来方**、**资产**（只有该资产所在空间的文档会得到它的标签）、**移动**、**延长保存**（只能更晚）、**重新识别**、**删除**（移入回收站）。
- 工具栏中的 **字段** 为所有勾选的文档设置（或清空）一个自定义字段；按名称时是每个文档所在空间中的同名字段，所在空间没有该字段的文档会被跳过。
- Docs 先显示将要更改的内容：多少文档会更改、哪些已是如此、哪些被跳过以及原因（无权限、会缩短保存期限 …）。然后 **更改 N 个文档** 只更改这些文档。
- 每项更改都记录在对应文档的历史中，并标为 *批量*。消息中的 **撤销**，或文档历史中的 **撤销批量操作**，会恢复批量中之后未被更改的每个文档；重新识别的文本保持不变。大的批量会在后台运行并显示进度。
- 对于 Docs 的学习，一个批量只算一次决定：一次给 40 封信加标签，学到的就像一封信，而不是 40 封。
- AI 代理使用同一个命令；删除或移动会成为整个组的一个提议，显示在 [任务](/tasks) 中。

## 邮件、Office 文件、带密码的 PDF

- **邮件**（\`.eml\`、Outlook \`.msg\`）以邮件形式显示：发件人、收件人、抄送、日期、主题、正文和附件名称。正文以纯文本显示——不显示图片，不从外部加载任何内容，不运行脚本。邮件头信息也列在“自定义字段”下，所有内容都可搜索。附件只列出；邮箱（[邮件](/help/mail)）会把它们存为单独的文档。
- **Office 文件**（Word、Excel、PowerPoint、LibreOffice：docx、xlsx、pptx、odt、ods、odp）无需额外服务即可提取文本：表格每行一行，演示文稿逐张幻灯片并包括备注。
- **网页和 Office 文件转为 PDF**（管理员设置了 PDF 转换时）：HTML 文件——获取的小票、邮件附件、上传——会变成 Docs 显示、读取和搜索的 PDF；网页本身作为原件保持不变。Office 文件（也包括 doc、xls、ppt、rtf）也会得到这样的 PDF 用于页面显示；其文本仍从文件本身读取。文档显示 *由 HTML 生成*（或 *Word*、*Excel* …），并提供 **下载原件** 和 **下载 PDF**；在 *文件* 中该 PDF 显示为 *机器生成的 PDF*，永久保留并包含在每次备份中。没有转换服务时，网页会在隔离区等待。邮件本身的正文始终是纯文本。
- **带密码的 PDF**（工资单、银行对账单、部分发票）按原样存储。在文档上输入密码并选择“打开”：Docs 会为文本和页面生成一份机器生成的副本，它在“文件”下显示为“已解锁副本”，会永久保留并包含在每次备份中，因此恢复后无需密码。原件保持不变。只有人可以这样做，AI 代理不行；多次输错密码后 Docs 会等待一段时间。
- **记住密码**（仅在勾选时）：“仅用于此文档”会自动打开它的新版本；“此空间的已知密码”会在该空间每个新的加密 PDF 上尝试——适合总是使用同一密码的银行或电信公司。Docs 加密保存密码，不会再次显示，只尝试已保存的密码（不会猜测）；AI 代理永远看不到密码，但它们上传的文件也会被打开。文档上显示“已记住密码”和“删除密码”；一个空间的全部密码在 [设置](/settings) › “空间” › “已记住的 PDF 密码”（管理员和可在其中写入的人）中，带名称、上次使用和已打开文档数。 新记住的空间密码还会对该空间中已存且仍锁定的 PDF 各尝试一次；提示和列表会显示打开了多少份。

## 页面：排列、旋转、拆分、合并

![页面对话框：移动了一页，略去了一页，标出了空白页](/help/pages-arrange.png)

- 文档上的**页面**显示所有页面：↺ ↻ 旋转页面的显示（图片、预览、大图；通过文字识别读取的页面会重新读取），两页之间的 ✂ 标记拆分点，**拆分为 N 份**用页面副本生成新文件。**按分隔页**在 Docs 分隔页处拆分批量扫描件。
- **排列：**把页面拖到另一个位置（用鼠标拖动页面图片；手机上拖动 ⠿ 手柄），或用 ← → 移动；✕ 去掉一页（↩ 可取回），**去掉 N 个空白页**会删除读取时发现为空白的页面。**另存为新文件**按此顺序用这些页面生成一份文档；其下可选择保留什么：**一个文档**（默认：新文档，原始文件保存在其中）或**两个文档**（旧文档保持不变）。新文档上的**重新拆开**可随时取回旧文档。带着更改关闭对话框时会先询问。
- **在手机上**页面缩略图更紧凑：页面上的 ⋯ 打开 **前移一位 / 后移一位**、**移到位置（1–N）**、旋转和拆分；不常用的按钮在 **⋯ 更多** 中。**排列已归档的文档**会保持其归档状态和日期，并把费用、任务、提醒、邮件链接和历史转到新文档（**重新分开**会还回去）。
- **合并：**在列表中勾选两份或更多文件，在工具栏中选择**合并**；用 ↑ ↓ 排序，或用**逐页排列**自由混排它们的页面（每页按所属文档标为 A、B …）——用它们页面的副本生成一份新文件（均须来自同一空间）。 新文档沿用所有标签以及原件的共同值（类型、往来方、日期、带币种的金额、自定义字段、只有一份有时的 ASN、纸质件存放位置）、最晚的销毁日期和所有备注；不同之处由你选择。被合并的文档如何处理：默认由新文档**并入其原件**，逐位保持原样——只保留一份文档，其文件列表将每份显示为 *“…”的原件*；也可以保留为独立文档，或移入回收站。提示中的**撤销**可恢复合并前的状态；合并后的文档上的**重新拆开**可随时做到同样的事。
- **工作版本：** Docs 在后台为每个文档生成一个 PDF，包含它对页面所知的一切：按显示方向旋转，扫描页上有不可见的文字层（文字识别：每页几秒，只做一次），附件和表单保留，JavaScript 等活动内容被移除。**下载** 得到工作版本，**原件** 得到收到时的文件——逐位不变，留在后台。没有需要添加的内容时（带文字的 PDF、未旋转），原件就是工作版本；电子发票和数字签名的 PDF 始终保持收到时的样子。*文件* 下注明工作版本包含的内容。**设置 › 在桌面上显示文档**：*以页面图片*（默认）或 *在浏览器的 PDF 查看器中*——此时文档页用浏览器的缩放、滚动、搜索和文字选择显示工作版本；手机上始终显示页面图片。带密码的 PDF 以原件下载和发送；只有选择解锁副本时，解锁后的页面才会发出。浏览器的 PDF 查看器只显示已移除活动内容的工作版本；保持原样的电子发票和已签名 PDF 显示页面图片。没有 PDF 的 XRechnung 会得到一份由 Docs 根据发票数据排版的可读 PDF 作为工作版本（见*付款*）。
- 原件永不更改：它们保持原样，离开待办，并与新文件链接（*已拆分为*、*页面来自*、*合并自*）。复制的页面不会重新编码；可以复制 PDF 以及 JPEG 和 PNG 图片的页面。
- **邮件和 Office 文件**不能拆分或合并（没有可复制的页面）；**带密码的 PDF** 在打开之前也不行，打开后仅当 PDF 的保护允许取出页面时才可以；打开后始终可以旋转。**其他应用**（ERP）的文件在这里只读：页面由该应用更改。
- **筛选 › 状态 › 可能的重复**列出与同一空间中另一份文件相似的文件（相同的发件人、日期和金额，或几乎相同的文本）。不会自动删除任何内容；在文档上点**不是重复**即可去掉提示。
- **筛选 › 状态 › 不完整的扫描**列出所有页面也都包含在同一空间中另一份页数更多的文件里的文件（补上缺页后重新扫描的一叠文件）。文件上的提示会转移已填写的内容并将不完整的文件移入回收站；从不自动执行。 如果是 AI 代理提出的建议，[任务](/tasks) 中的 **接受…** 会显示同样的检查，并询问两者值不同之处。

![逐页合并：两个文档 A 和 B 的页面，以及它们之后的去向](/help/merge-pages.png)

## 表单

![填写表单：页面在字段旁边，IBAN 字段已标记](/help/form-fill.png)

带表单字段的 PDF 会在文档页面上显示**填写表单**：每个字段一个输入框（文本、复选框、选择项、单选按钮；只读字段和签名字段会显示，但不填写）。**保存**会把填写的值写入 PDF 的副本，该副本成为文档的下一个版本；空白表单作为之前的版本保持不变，填写的内容可以被搜索到。收到时已填写的表单会连同其中的值一起读取。较早的文档在**重新识别**之后才显示该按钮。 页面显示在字段旁边，每个字段都有标记：点击标记会跳到对应字段，当前所在字段会在页面上高亮（多页表单：图片上方有 ‹ ›）。

## 文件版本与邮件发送

- **版本：** 文档页的 *文件版本* 列出文件的每个版本——日期、大小、校验和开头以及保存者；当前版本有标记，每个版本都可打开或下载。**新版本** 保存更正或更新的文件；旧版本保持不变，文本、页面和建议跟随新版本。其他应用（ERP）的文档由该应用提供版本。
- **通过邮件发送：** 在文档上，或对列表中勾选的文档（最多 50 份），**通过邮件发送** 会经本安装的邮件服务器把文档发到你输入的地址——可选附上受密码保护 PDF 的解锁副本和识别出的文本。Docs 绝不会自行发送；AI 代理只能提出建议（[任务](/tasks)）。每份文档的历史记录会写明收件人，从不记录内容。一封邮件最多 20 MB，每人每小时最多发送 20 封（管理员可修改这两项）。 发送的是工作版本（见 *页面*）；**发送原件而不是工作版本** 会发送收到时的文件。

## 搜索前缀、相近词、计数

在搜索框中输入的一些前缀会变成筛选条件；其余部分按词语搜索。空的搜索框会列出这些前缀，冒号之后会提示您可以使用的名称。

- \`tag:Steuer\`、\`korrespondent:"Stadtwerke Beispielstadt"\`（或 \`correspondent:\`、\`von:\`）、\`art:Rechnung\`（或 \`type:invoice\`）、\`jahr:2025\`（也可 \`2023-2025\`、\`current\`、\`last\`）、\`bereich:privat\`（或带空间名称的 \`space:\`）、\`feld:Zähler=Z-77\`（\`~\` 包含，\`<\` 和 \`>\` 比较，只写 \`feld:名称\`：有值）、\`asn:123\`。
- 含空格的值放在引号中；减号排除一个标签（\`-tag:paid\`）。名称不区分大小写，否则按名称的一部分匹配（\`korrespondent:stadtwerke\`）。
- **相近词**（默认开启，不用 AI）：一个词也会找到其复数和变形（*Rechnungen* → *Rechnung*）、带 ae/oe/ue 和 ss 的拼写（*Müller* ↔ *Mueller*）、同义词以及应用各语言中的文档类型名称（*Rechnung* ↔ *发票*），还有复合词的组成部分（*Stromrechnung* ↔ *Strom* 和 *Rechnung*，双向）。加引号的词只按原样匹配。要精确搜索，请取消结果上方的 *相近词*。
- **AI 词语**（仅当 AI 回答问题时）：语言模型为每个词补充几个词，例如翻译——每次搜索多一次 AI 调用。
- **计数：**“How many invoices from Stadtwerke 2025?”或“Wie viele Rechnungen von X 2025?”由数据库精确回答，绝不由 AI 估计：回答卡片显示数量、计数所用的筛选条件以及 *显示列表*。

## 通过引用编号关联

如果一个文档提到同一空间中另一个文档的发票号码、自定义文本字段的值（案卷号、合同号或客户号）或 ASN——位于 *Rechnungsnummer*、*Ihr Zeichen*、*发票号码*、*订单号* 等标注之后，或作为由字母和数字组成的编号——文档页面会建议关联 **涉及**（催款通知关联到其发票，回信关联到原信）。*接受* 会在两个文档上保留它，*无关* 不会再建议；× 取消关联。Docs 会在一分钟内查看新的和更改的文档，并在后台把所有旧文档查看一次；没有标注的纯数字（日期、邮编、金额）绝不会被当作引用。
`,"./zh/filing.md":`# 标签、往来方、类型

秩序只来自标记。一个文档可以在它的**每个**标签下找到。

- **标签**可以分组（例如 *领域*：房屋、汽车、保险），还有**状态**（待办、已完成、重要、未付款、已付款、报税）。
- **标签树：**标签可以位于另一个标签之下（[设置 › 归档](/settings/filing) 中的 *上级标签*，最多五层；状态标签保持在顶层）。按某个标签筛选时，也会找到其下级标签的文档——*房屋* 也能找到 *房屋 › 电费*；在 *更多筛选* 中，*仅所选标签* 只按该标签本身筛选。设置和筛选栏以树形显示标签（▸/▾ 展开和收起分支，在此浏览器中记住）；数量包含下级标签（每个文档只计一次）。删除标签时，其下级标签上移一层。
- **往来方**（HDI、Sparkasse …）和**文档类型**（发票、催款通知、贷项通知单、合同 …）。Docs 根据标题（“催款”“Payment reminder”“Mahnung”“Credit note”“Gutschrift”）识别催款通知和贷项通知单。
- 每个标记都有一条**匹配规则**：学习（自动）、字词、精确短语或正则表达式。建议就来自这些规则。
- **在文档上：** 标签旁的 × 会移除它（消息中可撤销），*添加标签…* 字段（在堆栈上为 **+ 标签**）用于添加；点按标签名称不会有任何作用。
- **自定义字段**（[设置 › 归档 › 自定义字段](/settings/filing)）：为空间中的文档添加带类型的字段 ―― 文本、数字、带币种的金额、日期、是/否、选项、网址或指向其他文档的链接。字段显示在文档和堆栈详情（**详情**）中，可在文档列表中筛选和排序，可批量设置（工具栏中的 **字段**），也可由工作流填写（\`custom.<名称>\`）。由管理员定义（单人使用时由你定义），能在该空间写入的人都可以填写。金额总是标明币种。
- 编辑、合并、删除：[设置 › 归档](/settings/filing)。有多人时，只有管理员可以修改共享的标记；所有人都可以使用。
`,"./zh/import.md":`# 从 Paperless-ngx 和 Papra 导入

在 [管理 › 导入](/admin/import)（管理员）中，你可以从 Paperless-ngx、Papra 或 Docs 备份迁入文档——连同标签、往来方、类型、文本、ASN、备注和自定义字段。文件逐位保持原样，已有的文本会直接沿用（不再进行第二次文字识别）。已有的内容会被跳过，因此再次运行只会添加新内容。导入的文档视为已归档；工作流不会因它们触发。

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
- 在手机上：底部有 待归档、文档、扫描、任务 和**更多**（对象、设置、帮助、**上传文件**，以及有等待中的扫描件时的等待列表）。
- **等待中的扫描：** 尚未送达 Docs 的扫描件会连同原因列在 [扫描](/scan) 中；其数量显示在底栏的“扫描”上。可对每一个重试、保存为 PDF 或删除。

## 在服务器上

Docs 容器以用户 10001 运行。它要写入的本机文件夹——扫描仪文件夹（\`./consume\`）和备份文件夹（\`./backups\`）——必须属于这个用户，否则备份和“接收后移动”会失败。在 Docs 文件夹中执行一次：

\`\`\`
mkdir -p consume backups && sudo chown -R 10001 consume backups
\`\`\`

NAS 共享请用 \`uid=10001\` 挂载。导入文件夹只需可读。

**网页和 Office 文件转为 PDF（可选）：** 在 \`COMPOSE_PROFILES\` 中加入配置 \`render\`，并在 \`.env\` 中设置 \`DOCS_RENDER_URL=http://gotenberg:3000\`。Gotenberg 随后在独立的无互联网容器中运行；侧边栏的 *状态* 显示它是否可访问。

## 桌面应用

适用于 Windows、Linux 和 macOS 的[桌面应用](/help/desktop)提供监视文件夹、*发送到 › Docs*、扫描仪和通知区域图标。首次启动时选择：

- **连接到 Docs 服务器**——Docs 运行在服务器或 NAS 上（本页）；应用是客户端。适合多人使用和随处访问。
- **仅此计算机**——应用启动自己的 Docs，无需服务器、Docker 或登录。适合试用或一人一台电脑。文字识别使用 Tesseract；AI 只能通过你选择的服务商或订阅代理——电脑上没有 AI 模型。以后可以用备份集[迁移到服务器](/help/desktop#迁移到服务器)。
`,"./zh/languages.md":"# 语言\n\nDocs 支持英语、德语、法语、西班牙语、意大利语、中文和日语。可在 [设置 › 常规](/settings) 中更改语言；未选择时，Docs 跟随浏览器语言。\n\n**配色方案**（设置 › 常规，按浏览器）：*自动*（Werkbank 外观，随系统浅色或深色），或 Werkbank、Solarized 和 SolidCraft 的浅色或深色——与 Werkbank 套件其他应用相同的方案。**外观**选择*对比度*会加深文字和线条，适合阳光下和较暗的屏幕。**图标**：*自动*（Werkbank 方案为*细线*，其他为*彩色*），或套件的五种样式之一：细线、强调色、灰色、彩色、填充。\n\n**色彩**（按浏览器保存）：*淡雅*（默认）或 *多彩*——文档类型、标签、菜单图标、卡片和标题使用所选配色方案的颜色，文字保持文字颜色（详见[统计 › 更多色彩](/help/stats)）。\n\n## 文字识别语言\n\n内置的文字识别 Tesseract 可识别**德语和英语**。其他语言为可选：管理员可在 [管理 › 文字识别语言](/admin/ocr-languages) 中安装——法语、西班牙语、意大利语、中文、日语以及另外约 25 种语言，每种 1–8 MB，从官方仓库 `tesseract-ocr/tessdata_fast`（4.1.0 版，已校验校验和）下载——或在 `.env` 中写成 `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`，启动时即会加载。德语和英语始终保留。\n\n每份文档都按**其自身**语言识别：如有文本层，则用文本层的语言，否则用带来该文档的人的语言（邮件和文件夹：安装所在的国家），并加上英语——仅限已安装的语言。如果第一页实际是另一种已安装的语言，Docs 会用该语言重新识别。带来中文或日文扫描件的人若以中文或日文使用 Docs，识别效果最好。状态（侧栏中的 ⓘ）会显示已安装的语言。`DOCS_OCR_LANGUAGES=deu+fra` 则为每页固定一个语言列表。\n\n## 添加语言\n\n每种语言是一个包含所有文本的文件和一个存放帮助的文件夹：\n\n- `frontend/src/locales/<code>.json`——复制 `en.json`，翻译值，保留键。缺少的文本以英语显示。\n- `frontend/src/help/<code>/<topic>.md`——每个帮助主题一个文件，第一行 `# Title` 是标题。缺少的主题以英语显示。\n- `npm run check-i18n` 检查键、占位符和复数形式；`--strict` 还会在缺少文本时报错。\n\n新语言会自动出现在菜单中，只有在有人选择它时才会加载。\n\n## 占位符和复数\n\n- `{0}`、`{1}` 由程序填入，必须保留。\n- 复数遵循该语言的规则：`{0, plural, one {# page} other {# pages}}`。复数形式更多的语言会添加 `few`、`many` …；没有复数的语言（中文、日语）只需要 `other`。`#` 是数字。\n- 日期、金额和大小由浏览器按语言格式化——无需翻译。\n","./zh/learned.md":`# Docs 学到了什么

在 [设置 › 已学习](/settings/learned) 中，你可以看到 Docs 为你可写入的空间学到的所有内容，并加以更正。那里不会显示你无权读取的空间中的任何文本。

## 建议

对于每个标签、往来方和文档类型，Docs 会从同一空间中带有它的文档里学习识别它的词。页面显示这些词、它们来自多少个文档（由人确认）、被用于建议的次数、最近一次的时间，以及有人更正此类建议的次数。**×** 删除一个条目：它不再从迄今学习过的文档中学习（之后再加标签的文档会重新教它）。**重置** 对整个空间执行同样的操作。学到的词绝不会跨越空间。

## 为什么是这个建议？

在待办卡片上，*为什么是这些建议？* 会为每个建议说明其匹配规则、正文中出现的名称或学到的词——并附有指向该条目的链接。

## 共享收件箱中的收件人

从 [共享收件箱](/help/scan) 的分配中学到的收件人写法：分配或退回的次数，以及该写法是否可以单独决定（两次相同的分配之后）。管理员还能看到全部写法。

## 对象的费用类别

在此空间中识别[对象](/help/objects)各费用类别所用的词语，从人们确认过的费用中学到（例如供应商名称和水费中的“立方米”）。**×** 删除一个条目：它不再从此前学习过的费用中学习；**重置**会对该空间的所有类别这样做。

## 归档规则

Docs 不会学习归档规则：匹配规则由人在 [设置 › 归档](/settings/filing) 中设置。

每一步都可以在几秒内撤销。所有学到的内容都包含在每一份 [备份](/help/backup) 中。
`,"./zh/mail.md":'# 邮件发送到 Docs、投递链接\n\n**邮件投递地址：** 将文档发送到 `tag1+tag2+name@docs.example.com`。各部分会变成标签（能识别输入错误），最后一部分可以是一个人，某一部分也可以是一个空间（例如家庭）。未知的词只作为建议。\n\n- 只接受为你登记过的发件人。\n- **发件人检查很简单：** Docs 只比较邮件中写的发件地址（From），不检查 SPF 或 DKIM。这个地址很容易伪造——知道你的 Docs 地址和你的某个允许发件人的人，就能把文档放到你的待归档中。它们以未经检查的文档形式到达，绝不会改动已有文档；但在根据意外来信采取行动（例如付款）之前请先核实，并且不要把地址告诉别人。通过 IMAP 的全收邮箱会额外带上你的邮件服务商的垃圾邮件和伪造过滤。\n- 地址中的**未知人员**（即使考虑了输入错误）：如果发件人只属于一个人，邮件就交给此人；在单人使用的 Docs 中交给这个人；否则拒收并记录——绝不会落到别人手里。\n- 两种方式：通过 IMAP 的全收邮箱——无需开放端口——或 Docs 自带的邮件接收服务（Compose 配置 *mx*，端口 25）。\n\n**投递链接：** 你的个人链接会打开**投递应用**——只能扫描（带校正）和上传，别无其他。非常适合外出时只开放了投递端口的情况；它不需要登录，链接中的个人代码就是钥匙——所以不要把链接给别人。在手机上选择“添加到主屏幕”。只要在有网络时打开过一次，该链接在没有网络时也能打开；扫描件会在手机上等待。在 [设置 › 来源](/settings/sources) 中点 **新链接** 可生成新链接——旧链接立即失效。\n\n## 邮箱和文件夹\n\n- **邮箱**（IMAP）：每个人在 [设置 › 来源](/settings/sources) 中添加自己的邮箱。加密方式 SSL/TLS（端口 993）或 STARTTLS（143）；*无* 仅限家庭网络，因为此时密码以明文传输。Docs 只打开你指定的文件夹，并可按需给已取回的邮件打上标签。\n- **每个邮件文件夹一个邮箱，带自己的标签：** 已发送邮件请添加第二个邮箱，文件夹为 `Sent`（`已发送`、`Sent Items`——取决于邮件服务商）。*标签* 为来自该邮箱的每个文档添加固定标签，例如已发送用 `发出`，收件箱用 `收到`；工作流也可以按邮箱判断（*邮箱是 已发送*）。\n- **文件夹**（管理员）：挂载到容器中的扫描仪共享（例如 `/consume`）或通过 WebDAV 的云文件夹。新文件进入待归档；之后 Docs 按设置保留、移动或删除它们。\n- 如果邮箱或文件夹的地址或用户发生变化，需要重新输入密码——密码绝不会在未经确认的情况下发往其他服务器。\n\n## Microsoft 365（OneDrive、SharePoint）\n\n管理员可以像从扫描仪共享文件夹一样，从 OneDrive（个人、工作或学校）的文件夹或 SharePoint 文档库中获取文档。Docs 通过**您自己的应用注册**与 Microsoft Graph 通信——Microsoft 那里没有 Docs 应用，也不需要机密：\n\n1. 在 Microsoft Entra 管理中心（或 portal.azure.com）› **应用注册** › **新注册**：名称如 *Docs*，帐户类型选“任何组织目录中的帐户和个人 Microsoft 帐户”（或仅您的组织）。无需重定向地址。\n2. **身份验证** › **允许公共客户端流**：*是*。\n3. **API 权限** › Microsoft Graph › 委托：`Files.ReadWrite.All`（如果 Docs 只需保留文件，则用 `Files.Read.All`）、`User.Read`、`offline_access`。工作帐户可能需要您的管理员授予同意。\n4. 复制**应用程序（客户端）ID**，工作帐户还需复制**目录（租户）ID**或您的域名。\n\n然后在 [设置 › 来源](/settings/sources) › **新建文件夹来源** › *Microsoft 365* 中：填写客户端 ID 和租户（两种帐户均可用 `common`，个人 OneDrive 用 `consumers`，工作用 `organizations` 或您的租户），保存，点击**登录**：Docs 会显示一个代码和 Microsoft 的页面——用 Docs 要获取其文件的帐户在那里登录，Docs 会自动察觉。**选择文件夹**：选择驱动器和文件夹，或粘贴 SharePoint 库或文件夹的地址。\n\n- Docs 按您设置的间隔只向 Microsoft 询问**变化**（delta 查询）；第一次运行会获取文件夹中已有的内容。\n- 之后每个文件会被**保留**（记住）、**移动**到子文件夹 `Docs-abgelegt` 或**删除**（进入 OneDrive 回收站）——与文件夹来源相同。被拒绝的文件进入 `Docs-abgelehnt`。子文件夹名称成为标签。\n- 每个文件都经过与上传相同的检查、沙箱和隔离；超过上传上限的文件不经下载即被拒绝。\n- **仅限您自己的文件：** Docs 把您自己云中的文件取到 Docs。不会有任何文档内容或联系人数据发送给 Microsoft；Docs 只访问 Microsoft 的登录、Graph 和下载地址（`login.microsoftonline.com`、`graph.microsoft.com`）。\n- 登录状态像密码一样以加密令牌保存。新的客户端 ID 或租户，或从*保留*改为*移动*/*删除*（需要更多权限），都需要重新登录；**退出登录**会将其删除。\n- 新来源的预设值放在 `.env` 中：`DOCS_M365_CLIENT_ID`、`DOCS_M365_TENANT`；美国政府云或中国云用 `DOCS_M365_CLOUD`。\n\n## Outlook 邮件（Microsoft 365）\n\n每个人都可以在 [设置 › 来源](/settings/sources) › **Outlook（Microsoft 365）** 中添加**自己的 Outlook 邮箱**（Microsoft 365、Outlook.com）——与 IMAP 邮箱类似，但用代码而不是密码登录。它使用与上文相同的应用注册；需添加委托权限 `Mail.Read`（仅保留邮件）或 `Mail.ReadWrite`（移动、标记已读或设置类别）。\n\n- 先**登录**，再**选择文件夹**：Docs 读取的邮件文件夹（例如收件箱或文件夹 *Rechnungen*）。第一次运行后，Docs 只询问新的和已更改的邮件。\n- 每封邮件都遵循与发往 Docs 的邮件相同的规则：允许的发件人；从您自己的地址转发时，主题或前几行中的 `@名称` 和 `#标签`；公共收件箱；附件被拒绝时在邮件上添加说明。\n- **类别成为标签**；在 *类别 → 标签* 中可以重命名（`Rechnung = 发票`）或忽略（`Privat =`）。已标记的邮件会得到 *待办*。*仅限带有此类别的邮件* 只获取您标记的邮件，例如用 `Docs` 标记。\n- **之后：** 保留、移到子文件夹（`Docs-abgelegt`）、标记为已读或设置类别（`Docs`）。Docs 已有的邮件会被识别，不会再次获取。\n- **仅限您自己的邮件：** Docs 把您自己 Microsoft 帐户中的邮件取到 Docs；Docs 的任何内容都不会发送给 Microsoft。\n\n## 家庭网络中的地址\n\n邮箱、云文件夹、Webhook、ntfy 和导入可以访问互联网上的地址。家庭网络中的地址（NAS、自建邮件服务器）默认禁止，直到管理员在 [设置 › 来源](/settings/sources) › **家庭网络中的地址** 中登记：主机名、地址或整个网段，用逗号分隔（例如 `nas.home.arpa, 192.168.178.0/24`）。`.env` 中的 `DOCS_ALLOW_INTERNAL_HOSTS` 会补充此列表。\n\n## 自己的地址和允许的发件人\n\n在 [设置 › 来源](/settings/sources) 中，每个人维护两个列表（管理员可以编辑所有人的）：\n\n- **自己的邮件地址**——你用来写信的地址（例如 `anna@example.net`、`anna.schmidt@example.org`）。每个地址只属于一个人。新地址只有确认后才生效：Docs 会向它发送链接（已设置发信时——请在登录状态下打开），否则由管理员确认。你的账户邮箱始终属于你。在此之前它显示为*尚未确认*；Docs 从不透露某个地址属于谁。它们告诉 Docs 是谁转发了邮件。\n- **允许的发件人**——可以为你发来邮件的其他人，例如 `rechnung@stadtwerke.de`，或整个域名 `@stadtwerke.de`。多个人可以填写同一个发件人。\n\n## 共享收件箱地址\n\n发往 `eingang@docs.example.com`（或 `inbox@…`；名称由管理员设定）的邮件进入[共享收件箱](/help/scan)：与中央扫描仪一样，由附件中的信件决定收件人——确定的直接交给收件人，不确定的等待。只接受已登记的发件人。\n\n## 用 @名称 和 #标签 转发\n\n从**你自己的地址**转发邮件时，在邮件的**主题**或**前几行**（转发内容之上）写上 `@名称` 和 `#标签`：\n\n- 主题 `Fwd: Stromrechnung @kristian #steuer`——进入 Kristian 的空间并带上标签 *Steuer*。\n- `@haushalt`——进入“家庭”团体；`#auto #versicherung`——两个标签。\n\n`@名称` 可以是登录名、姓名或团体（小的拼写错误会被容忍），并且只对你有**写入**权限的空间有效（你自己的空间、你可写入的团体，或别人向你或你的群组开放的个人空间）。不明确、未知或不被允许：`@名称` 不起作用——邮件归地址中的那个人，并在文档上附注说明；只有发往共享收件箱地址的邮件才在共享收件箱中等待。绝不会落到错误的人手里。其他发件人的标记会被忽略。Docs 会从标题和备注中去掉这些标记。它们适用于每个地址，也适用于通过 IMAP 或从 Outlook 收取的普通邮箱（在那里仅用 `#标签` 也会在该邮箱的空间内为邮件加标签，被拒绝的 `@名称` 会让邮件留在那里）。\n\n- **GMX / WEB.DE：** *Weiterleiten*，在主题末尾加上 `@名称 #标签`，发送到你的 Docs 地址。\n- **Gmail：** *转发*，在“---------- Forwarded message ---------”上方的第一行写 `@名称 #标签`。\n- **Outlook / Apple Mail / Thunderbird：** 同样——写在主题或第一行。\n\n**设置字段：** `#名称=值` 设置该空间的自定义字段（名称不区分大小写），例如 `#项目="北区新建"`（含空格的值放在引号中，也可用 “…”）、`#年份=2026`、`#到期=2026-12-31`；`#correspondent=…` 和 `#type=…`（或 `#korrespondent`、`#dokumentart`）设置往来方和文档类型。与 `#标签` 一样，它适用于邮件及其附件。不合适的内容（没有该字段，或字段不接受该值）不会被设置，文档上的备注会说明。选择字段的新选项只会为管理员（或唯一的用户）添加。地址 `标签+名称@…` 只设置标签。\n\n## 保留邮件本身（#mail）\n\n邮箱默认只保留**附件**；邮件正文作为附注附在附件上。在 [设置 › 来源](/settings/sources) 中开启 *保留每封邮件本身* 后，每封邮件也会作为文档保留。之前设置的邮箱保持原有设置。\n\n- 在主题或开头几行写 **`#mail`**（与 `@名称` 和 `#标签` 一样，须从你自己的地址发出），这封邮件也会作为文档保留，无论发到你的 Docs 地址还是在邮箱中。Docs 会移除该标记；它不会成为标签，即使已有名为 *mail* 的标签（该标签请手动或通过地址添加）。\n- **没有附件时：** 发到你的 Docs 地址的邮件本身会被保留。在邮箱中，只有发给 Docs 的（邮件投递地址或 `@名称`）或带有 `#mail` 的邮件才会保留；否则什么都不保存。\n- **邮件和附件相互关联：** 附件显示 *来自邮件* 及指向邮件的链接（或 *邮件本身未保留*），邮件列出它的附件。在文档列表中，**连同邮件和附件** 会把它们与已勾选的文档一起选中。\n- **作为附件转发**（Outlook：*更多 › 以附件形式转发*，Ctrl+Alt+F；Thunderbird：*消息 › 转发为 › 附件*）：Docs 保留带有原发件人、日期和邮件头的**原始邮件**，而不是你的转发邮件，并把它的附件保存为单独的文档。转发邮件中的 `@名称`、`#标签` 和 `#mail` 依然有效。\n- **无法拆分的邮件**（附件头损坏、嵌套很深的邮件）会按原样保存，并附有说明，指出哪些内容无法取出。邮箱中的某封邮件连续三次处理失败后会被跳过：它留在邮箱中，邮箱的最近错误和历史记录会说明这一点。\n- **拖放：** 保存为 `.eml` 或 `.msg` 的邮件（从 Thunderbird 或 Outlook 拖到桌面，或 *另存为*）可以像其他文件一样上传，或放入桌面应用的监视文件夹；Docs 将其显示为邮件，附件保留在其中。\n\n## 秘密个人地址\n\n发件人地址可以伪造：一封邮件并不能证明是谁发的。在 [设置 › 来源](/settings/sources) 中，你可以创建一个只有你知道的**秘密个人地址**，例如 `anna.k7x2m9q4@docs.example.com`，并像普通地址一样转发到它。勾选**仅在发往此地址的邮件中识别 @名称 和 #标签**后，你的标记只在那里生效；发往你普通地址的伪造邮件就无法分配任何内容。**重新生成**会创建新地址，旧地址随即失效。\n\n## 文件夹脚本\n\n在 [设置 › 来源](/settings/sources) 的投递链接旁，**文件夹脚本** 会下载已填好你的链接的 `docs-send.bat`（Windows）或 `docs-send.sh`（Linux、macOS）。把它放进一个文件夹并运行（Windows：双击；Linux/macOS：`sh docs-send.sh`）：它把该文件夹及其子文件夹中的每个文件依次发送到 Docs，并逐个说明是否送达。它只需要 `curl`（Windows 10 和 11 自带）。\n\n- **子文件夹成为其内容的标签**：`账单\\电费\\a.pdf` 得到 *账单* 和 *电费*。`-t "税务,2026"` 给所有文件加上更多标签。\n- **指定文件夹层级：** `--levels` 从上往下说明每一层文件夹名称的含义：`tag`、`correspondent`、`type`、`field:名称`（自定义字段）或 `skip`；更深的层级成为标签。`--levels "correspondent,field:年份"` 会把 `电力公司\\2026\\账单.pdf` 设为往来方 *电力公司*、年份 = 2026。不合适的值（未知字段、不是日期）不会被设置并显示为提示；文件照样送达。选择字段的新选项只为管理员添加。\n- 文件留在原处——Docs 会识别重复发送的文件；使用 `--move` 时，已发送的文件移到子文件夹 `gesendet`。`--dry-run` 只显示将要发送的内容。隐藏文件、`Thumbs.db`、`desktop.ini` 和未下载完的文件会被跳过。\n- 当 Docs 不需要登录（`DOCS_AUTH=none`）时，也可以用 Docs 本身的地址代替链接，例如 `docs-send.bat http://localhost:8080`。\n- 证书会被检查。使用自己的证书颁发机构（家庭网络中的 Caddy）时，请先把它的根证书加入系统。\n',"./zh/objects.md":`# 对象

**对象**是其文件和费用属于一体的东西：一栋房子、一套公寓、一辆车。在[对象](/objects)中，每个对象通过**自己的标签**汇集其文档，并粗略记录费用——刻意保持简单：没有出租、没有租户、没有记账。

## 创建对象

**新建对象：**选择类型（**房产**或**车辆**；管理员可以添加更多类型）、名称、所属空间、地址（房产）或车牌号（车辆），房产还可填写居住面积（m²）。Docs 会同时创建标签（或沿用同名的已有标签）。能读取或写入该空间的人就能读取或修改该对象——包括通过群组。

该空间中带有此标签的每个文档都属于该对象：在待归档中加标签、通过[归档规则](/help/filing)、[工作流](/help/workflows)或在转发邮件中写 \`#标签\`。

## 费用

Docs 从每个带标签的文档中读取：

- **金额**，
- **期间**——信件中的结算期间（“结算期间 01.07.2025 – 30.06.2026”“2026 年度”），否则为文档日期，
- **费用类别**——房产：电费、燃气、水费/污水、供暖、垃圾费、街道清扫、房产税、保险、维修/保养；车辆：燃油/充电、保险、车船税、修理厂/保养、年检、轮胎、停车/通行费、贷款/租赁，
- 车辆的**里程表读数**（维修账单通常会写明）。

这些是**建议**：在*待确认的费用*中检查，改正错误后**确认**——或将某个文档标记为**不是费用**（合同、信件）。只有已确认的费用才计入。去掉文档的标签（或把它移到其他空间）时，其已确认的费用会被搁置——不计入、不显示——重新加上标签后原样恢复；尚未确认的费用则会重新读取。贷项通知单按负成本（退款）提议，催款通知因重复发票而不带金额提议——如需计入催款费，请填写。

## 每年费用

对象页面以表格和图表显示**按年份和类别**的费用、与上一年的变化，以及在已知参照值时的**每平方米**（居住面积）或**每 100 公里**（根据里程表读数得出的当年行驶里程）费用。期间跨两年的费用按天数分摊到两年。**CSV（表格）**和 **CSV（全部费用）**可按你的语言下载数据用于电子表格。不同货币的金额从不相加：合计、每平方米和每 100 公里的费用使用大多数费用所用的货币，其他货币的费用单独合计（对象列表和 CSV 中也是如此）。

## 学习类别

Docs 根据类别的关键词识别类别，并从你确认的内容中继续学习——按空间进行，与标签相同：确认几张同一供应商的水费账单后，下一张即使没有出现该词也会被建议为水费。学到的内容在[设置 › 已学习](/settings/learned)（*对象的费用类别*）中，你可以在那里删除。一个空间学到的内容不会出现在另一个空间。

## 供其他程序使用

对象、其文档以及读取的费用可通过 API 和 MCP 以相同权限访问。出租管理应用或 ERP 可以做得更多（租户、租金、物业费结算），并使用 Docs 保管文件。
`,"./zh/opentodo.md":`# OpenTodo

如果您使用 [OpenTodo](https://open-todo.app/)（一款自托管的任务管理工具），文档可以在其中成为任务或笔记，或关联到现有项目。任务属于 OpenTodo，文档属于 Docs：Docs 只保留一个引用，并显示其标题、到期日和状态。

## 连接

- 在 [设置 › OpenTodo](/settings/opentodo) 中填写您的 OpenTodo 地址和您自己的 **API 令牌**（在 OpenTodo 中：设置 → 集成 → API 令牌，权限 *完全*）。Docs 会在保存前验证；令牌加密保存，且只发送到该地址。
- **检查连接** 显示账户和服务器版本并加载您的项目；为新任务选择一个项目，或选择收件箱。
- *在 OpenTodo 中完成：标签“待办”变为“已完成”* 会在文档最后一个未完成任务完成后更换其状态标签。
- 您的连接和关联只属于您：其他人看不到也无法使用。**断开连接** 会删除令牌；关联会保留，以便以后重新连接。

## 从文档创建任务和笔记

- 在文档上，**OpenTodo 中的任务** 方框提供 **创建任务**、**创建笔记** 和 **关联…**。任务会预先填写：带金额和到期日的发票会成为“付款：往来方 金额”，到期日与发票相同；内容列出往来方、金额、日期和 ASN，并附有返回文档的链接。
- 在待处理堆中，**任务** 位于详情中（手机上在 *详情* 面板中）。
- 在文档列表中勾选文档，并在操作栏中选择 **任务**：每份文档一个任务，或全部一个任务（最多 50 份）。
- 文档上的 **提醒** 也可以改为创建任务，到期日为所选日期。
- 在工作流中，步骤 **在 OpenTodo 中创建任务** 会使用执行操作者的连接创建任务，否则使用工作流作者的连接；若两者都未连接，或已关联未完成的任务，则跳过。

## 关联现有任务

**关联…** 按关键词搜索您的任务和笔记，或接受在 OpenTodo 中复制的链接（或其 ID）。**×** 只移除 Docs 中的关联（可撤销）；任务仍保留在 OpenTodo 中。

## 已完成、已删除、已加密

- 完成或删除会通过 **Webhook** 回传。Docs 会尽可能在 OpenTodo 中自动设置；只有在所有者允许时（*允许私有网络目标*），OpenTodo 才会向家庭网络发送。否则，设置页会显示需在 OpenTodo 中填写的地址，并接受其密钥。没有 Webhook 时，打开文档时会获取状态。
- 对于 **端到端加密** 的 OpenTodo 账户，可以创建并查看状态，但 Docs 无法读取标题，也无法搜索：请改为粘贴任务链接。
- 代理（MCP）以您的权限工作：可以创建和关联，但只有您能连接或断开连接。

## 管理员：在 Docs 旁运行 OpenTodo

使用 Compose 配置文件 \`opentodo\`，官方 OpenTodo 镜像作为独立容器在 Docs 旁运行（README › OpenTodo › In the Compose file）。设置 \`DOCS_OPENTODO_URL=http://opentodo:8080\` 和 \`DOCS_OPENTODO_PUBLIC_URL\`（人们打开的地址，通过 Caddy 加 \`DOCS_TODO_SITE=on\`，或在家庭网络中使用其自己的端口）：这样“设置 › OpenTodo”中的地址固定，每个人只需填写自己的令牌，回到 Docs 的 webhook 会自动设置。第一个账户需要 \`docker compose logs opentodo\` 中的设置码。备份会一并保存 OpenTodo 的数据；在 OpenTodo 停止时用 \`opentodo restore\` 恢复（见备份中的 \`opentodo/README.txt\`）。
`,"./zh/paper.md":`# 纸质原件（ASN、档案盒）

你保留的纸质件会获得一个**档案序号（ASN）**，并严格按编号顺序存放——按主题的整理在 Docs 中完成。

- 扫描前在第一页贴上“ASN 00123”标签：Docs 会从标签的二维码（或其文字）读取编号。其他文档已有的编号，或文档上不同的 ASN，绝不会被覆盖——Docs 会提出供您检查。只有当编号按其范围的标签格式书写、且不远超该范围的下一个编号时，Docs 才会自动归档；其他情况（例如发货通知上的“ASN 202512345”）都会提出供您检查。或者在文档上点**保留纸质件**——Docs 分配下一个编号。
- **档案盒：** 一个档案盒（类似 fileee）、按年份、按类型或自定义规则（例如标签 汽车 → 档案盒 汽车）。
- 适用于常见标签纸的 PDF **标签**，以及带提醒的**销毁日期**。销毁日期随时可以推后；提前或删除它属于需要说明理由的更正（记录在历史中），AI 代理只能提议。
- 用于中央扫描仪批量扫描的**分隔页**：在[归档 › 纸质件](/settings/filing)中打印，参见[扫描](/help/scan)。
- **编号范围：** 除默认范围外，还可以按空间或按纸箱建立有自己前缀和格式的范围 ―― 公司用 \`F-00012\`，家里用 \`PRIV 0007\`。每个范围单独计数；编号绝不重复使用，删除文档后也一样。误读或误输入的 ASN 被清除后，下一个编号会回退——但绝不会回退到已打印的标签。标签和 *保留纸质件* 使用文档所属的范围；标签页打印所选的范围。
- 用 **ASN 页**代替标签：两面都印有编号二维码的一张纸，扫描前放在文件前面（参见[扫描](/help/scan)）。打印后，其编号与标签一样计为已打印。
- 设置：[归档 › 纸质件](/settings/filing)。
`,"./zh/pay.md":`# 付款与银行文件

合同和资金属于 ERP 的范畴：Docs 是存放文件的地方。文档通过**标签**归属于某个合同（例如“车险”）；Docs 本身不记录合同、账户或账目。属于文档本身的内容留在 Docs 中。

## 支付一张发票

- **从文档中识别：**到期日、金额、IBAN 和收款人会被读取，并在待归档中作为建议提供；期限可以变成[提醒](/help/reminders)。
- **供网银应用扫描的二维码**显示在每张未付发票旁：欧元付款用 **GiroCode**，向瑞士或列支敦士登 IBAN 支付 CHF 或 EUR 用**瑞士 QR 账单**（收款人地址和 QR 或 RF 参考号只需在发票上填写一次）。收款人、IBAN、金额和用途可在框中修改，二维码随即更新。**读取二维码**会把扫描发票上印的 QR 账单或 GiroCode 读入框中。
- **IBAN 校验**适用于所有 IBAN 国家，离线进行：长度、结构和校验位；对 13 个国家（如法国、意大利、西班牙、比利时、波兰）还校验账号本身的校验位。银行名称和 BIC 来自内置的银行目录（德国、奥地利、瑞士、法国、意大利、西班牙、荷兰、比利时、英国等）。对于德国 IBAN，管理员可以在[管理 › 银行代码](/admin/bank-codes)上传德国联邦银行的银行代码文件（来自 bundesbank.de 的 TXT）；它优先并补充所在地。
- **简易收款人核对：**Docs 与你自己发票上的收款人比较，当已知往来方突然换了新 IBAN，或已知 IBAN 换了名称时发出警告。真正的收款人核对由你的银行完成。

Docs 不付款也不记账：你在网银应用中付款，用标签“已付”（或工作流按钮“已付”）标记发票。

## 银行文件也是文档

来自银行或发往银行的对账单和付款文件作为文档保留在 Docs 中：

- **银行对账单：**camt.053 和 camt.052（XML）、MT940（\`.sta\`）以及网银导出的 CSV（德国、奥地利、瑞士、法国、荷兰、意大利和西班牙银行的常见格式）。
- **付款文件：**pain.001（SEPA 转账），例如由 ERP 生成。

Docs 在保存时识别它们，并设置文档类型以及**账户（IBAN）**、**期间**或**执行日期**、**合计**（每种货币各一个，从不相加）和**条目数**——可以像其他文档一样搜索和加标签。打开时以**表格**（日期、金额、对方、用途）显示，而不是 XML 或 CSV；原始文件一键可得。Docs 不认识格式的 CSV 仍是普通的 CSV 文档。Docs 不记账，也不对账。

## 电子发票

**电子发票**——XRechnung（XML）或附带发票数据的 PDF（ZUGFeRD、Factur-X）——自带其数值：编号、发票日期、到期日、含税金额、净额和税额及币种、卖方及其增值税号和 IBAN、买方参考号和订单参考号，以及它是发票还是贷项通知。Docs 将它们作为**来自电子发票**的值提供，优先于从文本中读取的内容：在待整理中归档时会采用它们，在文档页上**采用**会填写仍为空的字段——你自己设置的值始终保留。没有 PDF 的 XRechnung 显示为其明细、税额和合计的**表格**；PDF 保留其页面，并在下方显示电子发票数据。诸如“净额加税额不等于总额”之类的提示会以你的语言显示在文档上。Docs 不记账。为便于查看、下载和发送，Docs 会把没有 PDF 的 XRechnung 排成可读的 **PDF**：卖方、收票方、明细、税、合计、付款和提示。每页都注明由 Docs 根据 XML 生成；XML 文件仍是原件，也是有效的发票（**原件**可下载）。

## 货币

每张发票保留其**货币**（EUR、CHF、GBP……）；金额按你语言的格式与货币一起显示。GiroCode 仅限欧元；瑞士 QR 账单支持 CHF 和 EUR。

## 国家和纳税年度

在[设置](/settings) › 国家中设置你报税的国家（未设置时 Docs 根据你的语言推断）。视图“去年的税务”和“今年的税务”遵循其**纳税年度**：英国从 4 月 6 日起，澳大利亚从 7 月 1 日起，新西兰、印度和香港从 4 月 1 日起，南非从 3 月 1 日起，其他地方为日历年。来自其他国家的 IBAN 会标注“境外账户”。
`,"./zh/people.md":`# 人员、空间、管理

每个人都有一个**个人空间**；**团体**（家庭、公司）有成员。每个空间都可共享为只读或可写，每个文档属于一个空间。设置：[常规](/settings)。

## 登录

- **无需登录**（\`DOCS_AUTH=none\`，配置 \`examples/single.env\`）：Docs 供一人使用，仅限本机。
- **需要登录**（\`DOCS_AUTH=local\`）：每个人都有用户名和密码（至少 10 个字符），并在 Docs 的登录卡片上登录。\`.env\` 中的 \`DOCS_ADMIN_LOGIN\` 和 \`DOCS_ADMIN_PASSWORD\` 会创建第一个管理员（只创建一次；之后请在 Docs 中修改密码）。只能通过 **https** 登录（[从外部访问](/help/reach)）。
- **从互联网**（\`DOCS_AUTH_PROXY=authelia\`）：同样的账户在 Authelia 页面上登录，并使用第二验证因素。使用 \`external\`（例如 Authentik）时，人员来自该服务。
- **使用登录服务的账户**（OpenID Connect，\`DOCS_OIDC_ISSUER\`）：如果服务器已启用，登录卡片还会显示*使用 … 登录*（Pocket ID、Authentik 或公司账户）。在[设置 › 常规](/settings) › 登录中点击*关联*并输入 Docs 密码，即可一次性关联账户；密码仍然有效。除非另行设置，这种登录持续 12 小时。
- 某个用户名从同一地址输错几次密码后（或同一地址输错很多次），从该地址的每次再尝试都要等待更久，最多 15 分钟；从其他地址账户仍可使用，因此没人能锁定它。重启后依然有效。
- **应用和 AI 工具：** 桌面应用（服务器模式）在你确认后获得一个**设备密钥**——它只能把文件上传到你的个人空间。AI 工具通过 MCP 使用具有你权限的密钥访问 Docs；删除、移动、共享、更改权限以及其他标为提议的工具会成为需你确认的提议，其他更改直接执行，仅限人员使用的工具会被拒绝。桌面应用自带的 Docs（*仅此电脑*）对每个请求都要求其安装密钥。参见 [桌面应用](/help/desktop) 和 [AI](/help/ai)。

![登录方式：登录卡片、登录服务、设备密钥、安装密钥、MCP 密钥](/help/signin-paths.png)

## 密码和会话

- **新成员：** 管理员在 [管理 › 人员](/admin/people) 中填写姓名、登录名和电子邮件来创建。在那里设置的密码是一次性密码：此人在首次登录时设置自己的密码。若未设置密码，可用 **重置密码** 生成一次性密码。
- **为他人设置密码** 需要输入你自己的密码。使用 Authelia 时，每个人都需要邮箱地址。
- **修改自己的密码：** [设置 › 常规](/settings) › 修改密码。你的其他设备会被退出登录。
- **退出登录** 结束当前会话；**在所有设备上退出** 结束你所有设备上的会话（例如手机丢失后）。如果是通过 Authelia 登录的，退出登录也会在那里退出。
- **有待发送扫描件时退出登录：** Docs 会先询问——立即发送、为你保留（只有你再次登录时才会发送，绝不会以其他账户发送）或删除。设备还会忘记你的投递链接和正在进行的扫描。
- **忘记密码：** 管理员在 [管理 › 人员](/admin/people) 中该人员处选择**重置密码**，并用自己的密码确认。Docs 只显示一次**一次性密码**——请当面转交。该人员的会话会结束；下次登录时需先设置新密码。
- **没有管理员能再登录：** 在服务器上运行 \`docker compose exec docs python -m app.auth set-password <login>\`。
- 不提供通过邮件重置密码。

## 管理

管理员有自己的菜单项**管理**（在设置旁边，手机上在*更多*中）：[人员](/admin/people)（创建、管理员、启用、重置密码）、[AI](/admin/ai)、[备份](/admin/backup)、[导入](/admin/import)、[隔离区](/admin/quarantine)、[应用](/admin/apps)、[银行代码](/admin/bank-codes) 和 [文字识别语言](/admin/ocr-languages)。他们会收到有关备份和完整性的消息。始终至少保留一名启用的管理员。

有多于一人时，只有管理员可以创建、修改和删除共享的**标签、往来方、文档类型和工作流**；所有人都可以使用它们。日志只向每个人显示其有权阅读的文档和空间的条目。

## 群组

人员较多时，群组让访问权限更易于组织：管理员在 [管理 › 人员](/admin/people) › **群组** 中创建群组（名称、说明），添加或移除人员，并给群组对团体的**读**或**写**权限。每个成员都获得该权限；如果某人另有自己的权限，以较高者为准。把某人移出群组（或删除群组）会立即收回权限——列表、搜索、提问、计数、导出和智能代理都会立刻随之改变。

- **个人空间**只能由其所有者向群组开放：[设置 › 常规](/settings) › 该空间 › *与群组共享*。
- **前置登录服务：** 使用 \`DOCS_AUTH_PROXY=external\`（例如 Authentik）时，群组可以*从登录服务获取成员*：在那里属于同名群组的人在 Docs 中就是成员，每次登录时检查。使用 \`authelia\` 时以 Docs 为准，Docs 会把群组名称写入 Authelia 的用户文件（可用于其访问规则）。
- **OpenID Connect：** 使用 \`DOCS_OIDC_ISSUER\` 时，群组同样可以从该服务获取成员；管理员群组（\`docs-admins\`）的成员会成为管理员。两者都在每次登录时检查。
- **权限立即结束：** 将某人移出群组、将群组从空间移除或将成员从空间移除都会立即生效；*撤销* 会恢复该权限。
- **前置登录服务的限制：** 执行*在所有设备上退出*或重置密码后，Docs 会拒绝它此前见过的该服务会话。Docs 从未见过的会话（已在服务处登录但尚未打开 Docs）在服务处过期之前仍然有效（Authelia：\`session.expiration\` 和 \`inactivity\`）。
`,"./zh/reach.md":"# 从外部访问\n\n![访问途径：端口和地址、反向代理、登录服务、Docs、服务、云服务](/help/architecture.png)\n\n原则：**尽量少开放。** 每个端口只发布在 `.env` 中为它指定的地址上。Docker 会绕过本机防火墙（ufw 规则不起作用），所以这个地址才是真正的边界——应用绝不要用 `0.0.0.0`。\n\n| 配置 | 对互联网开放 | 外出时 |\n|---|---|---|\n| `single.env` | 无 | – |\n| `team-lan.env` | 无 | VPN |\n| `team-full.env` | 443 投递，25 邮件 | VPN；投递、邮件 |\n| `exposed-caddy.env` | 443 应用（Authelia） | 随处 |\n| `exposed-npm.env` | 443 应用（Authelia） | 随处 |\n\n## 各部分如何连接\n\n上图从外到内：\n\n- **端口：** 每个端口在 `.env` 中都有自己的地址：443（和 80）用于代理的公开站点，8443 用于局域网地址上的家庭网络站点，25 用于邮件接收器。应用自己的端口（8090）和投递端口（8091）只在 `127.0.0.1` 上。\n- **反向代理：** Caddy 或 Nginx Proxy Manager 接收 https 并转发给 Docs——对公开的应用，只有在 Authelia 同意之后，并带上共享密钥 `DOCS_PROXY_SECRET`。\n- **Docs** 提供应用、API、供 AI 工具使用的 MCP，以及桌面应用的上传。投递端口和邮件接收器没有通向 Docs 的网络：它们通过一个只接受投递的 Unix 套接字交付文件。代理容器也以同样方式访问 Docs，通过它自己的套接字并使用短期密钥。\n- **内部：** 沙箱、病毒扫描器和 AI 识别器位于没有互联网的网络中；只有 Docs 能访问数据库。你网络之外的服务（AI 提供商、Microsoft 365、WebDAV、邮箱）只在你设置的地方使用。\n- 每个开关都是 `.env` 中的一行；完整列表见 `.env.example` 和 README。\n\n## 在家庭网络中（Caddy）\n\nDocs 只通过 **https** 登录；通过普通 http 访问服务器时会回答“需要 https”。Caddy（配置 `caddy`）为家庭网络提供一个独立地址：\n\n1. 在 `.env` 中：`DOCS_LAN_SITE=on`、`DOCS_LAN_HOST=docs.home.arpa`，以及 `DOCS_LAN_BIND=` 本机在家庭网络中的地址（`hostname -I`，例如 `192.168.178.20`）。\n2. 在路由器的 DNS 中（或每台设备的 hosts 文件中）：`docs.home.arpa` → 这个地址。\n3. 打开 `https://docs.home.arpa:8443`。证书来自 Caddy 自己的证书颁发机构；在每台设备上安装一次它的根证书。用 `docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt docs-root.crt` 获取；Android：*设置 › 安全 › 安装证书 › CA 证书*；iPhone：打开文件、安装描述文件，然后在 *通用 › 关于本机 › 证书信任设置* 中开启；Windows 和 macOS：作为受信任的根证书导入。\n\n这个站点有自己的端口（8443），只发布在局域网地址上。它不依赖访问者的地址：在 rootless Docker、Docker Desktop、Podman 或 IPv6 下，任何连接都可能看起来来自家庭网络。\n\n仅限于你完全信任的网络：`DOCS_INSECURE_COOKIE=1` 允许通过普通的 `http://<机器>:8090` 登录——此时密码和会话在传输途中可被读取。\n\n## 外出时使用 VPN\n\nVPN 由你自己设置，Docs 不需要为此做任何事：\n\n- **Fritzbox / 带 WireGuard 的路由器：** 在 Fritzbox 中打开“VPN (WireGuard)”，用二维码连接手机。手机不在家庭 Wi-Fi 时可以自动开启 VPN。\n- **Tailscale 或 Headscale：** 安装在手机和 Docker 主机上。家庭网络站点只监听局域网地址：让主机把家庭网络作为子网路由发布，或把 `DOCS_LAN_BIND` 设为它的 Tailscale 地址。\n\n如果无法访问 Docs（VPN 关闭、没有网络），应用仍会打开并询问 VPN。扫描件在设备上等待；如果投递地址是公开的（`DOCS_INTAKE_URL`），应用还会尝试通过你的个人投递链接发送，只有确实有一份送达后，提示才会说扫描件经由那里送达。\n\n## 只公开投递功能\n\n投递端口接收带个人代码的扫描件和文件，不显示任何内容：\n\n1. 在 `.env` 中：配置 `intake,caddy`，`DOCS_INTAKE_SITE=on`，`DOCS_INTAKE_HOST=in.your-domain.com`，`DOCS_INBOX_TOKEN=`（长、随机），`DOCS_INTAKE_URL=https://in.your-domain.com`，`DOCS_PROXY_BIND=0.0.0.0`。\n2. 在 DNS 中：`in.your-domain.com` → 你的公网地址；在路由器中把 80 和 443 端口转发到 Docker 主机。\n3. Caddy 会自己获取证书。你的个人链接在 [设置 › 来源](/settings/sources) 中。\n\n投递端口本身留在 `127.0.0.1`（`DOCS_INTAKE_BIND`）上，只有 Caddy 能访问它。它从不位于登录服务之后——个人代码就是钥匙。\n\n## 在互联网上开放整个应用（Authelia）\n\n只能在前面加一个登录服务：**Authelia**（配置 `authelia`）在访问 Docs 的任何内容之前，要求输入密码**和**第二验证因素（验证器应用或通行密钥）。在家里仍使用 Docs 的登录卡片——同一个账户，同一个密码。\n\n1. 以 `examples/exposed-caddy.env` 为起点：`DOCS_AUTH=local`、`DOCS_AUTH_PROXY=authelia`、`DOCS_PUBLIC_SITE=on`、`DOCS_FORWARD_AUTH=authelia`，主机 `DOCS_APP_HOST`（应用）和 `DOCS_AUTH_HOST`（Authelia 页面）位于同一个域名 `DOCS_AUTH_DOMAIN` 下，另外还有 `DOCS_ADMIN_LOGIN`、`DOCS_ADMIN_PASSWORD`、`DOCS_ADMIN_EMAIL`。\n2. 两个主机的 DNS → 你的公网地址；在路由器中把 80 和 443 端口转发到这台机器。然后运行 `docker compose up -d`；Authelia 的密钥会自动生成。\n3. 打开应用地址，以管理员身份在 Authelia 页面登录并设置第二验证因素。Authelia 会发送确认码：如果设置了 `DOCS_AUTH_SMTP_*` 就通过邮件，否则写入一个文件——第一个确认码请在服务器上用 `docker compose exec docs cat /authelia/notify/notification.txt` 读取。\n\n没有登录服务时（`DOCS_FORWARD_AUTH=off`），公开站点会拒绝所有请求。不打算使用经由第三方服务的隧道（例如 Cloudflare）：它们会破坏加密。\n\n**两项措施保护访问入口：**\n\n- `DOCS_PROXY_SECRET`（用 `openssl rand -hex 32` 生成）：只有 Caddy 或 NPM 的登录步骤会把它发给 Docs，Docs 只在带有它时才接受来自代理的人员。缺少 Authelia 片段的代理主机因此只会显示登录卡片，而不会交出别人的账户。在这种部署中，没有该密钥 Docs 不会启动。\n- 为 Authelia 使用独立域名：`DOCS_AUTH_DOMAIN=docs.example.com`，门户位于 `auth.docs.example.com`。Cookie 域名下的每个网站都会收到 Authelia 的登录 Cookie——如果 `example.com` 下还运行着别的服务，就不要用它。\n\n**登录有效多久：** `DOCS_AUTH_INACTIVITY`（默认无请求 1h）、`DOCS_AUTH_EXPIRATION`（最长 12h）、`DOCS_AUTH_REMEMBER_ME`（勾选“记住我”时 3d；`-1` 关闭）。登录失效后，已安装的应用会自动转到 Authelia 的页面，之后回到原来的页面。\n\n**自带密钥的链接：** 日历订阅（`/calendar/…`）和提醒中的按钮（`/act/…`）会绕过 Authelia，这样手机日历在外面也能获取到期日。Docs 会对这些链接签名，并且它们会过期；拿到链接的人都能使用——如果日历链接外泄，请在 [设置 › 提醒](/settings/reminders) 中更新。日历链接到期前几周，Docs 会提醒你。\n\n## 使用 Authelia 时的人员\n\n无需任何人编辑文件：Docs 管理人员，并自行写入 Authelia 的用户列表。\n\n- **第一个管理员：** 首次启动时来自 `.env`。\n- **创建、停用、设为管理员：** 和往常一样在 [管理 › 人员](/admin/people) 中进行。停用意味着不能再登录，无论是登录卡片还是通过 Authelia；已打开的会话会结束。\n- **密码：** 两种方式共用一个密码。修改密码，或由管理员重置（一次性密码），会同时对两者生效。\n- **第二验证因素：** 每个人在 Authelia 页面上自行设置（链接在 [设置 › 常规](/settings) 中）。没有邮件时，管理员可在 管理 › 人员 › **登录消息** 中找到确认码，并当面转交。\n- **在 Docs 中：** 空间、团体、成员关系、管理员。**在 Authelia 中：** 第二验证因素和从外部登录。\n- **邮箱地址：** 每个人都需要，因为 Authelia 会把第二因素的验证码发到那里。\n- **重置、停用、“在所有设备上退出”：** Docs 也会结束它见过的 Authelia 会话。限制：Authelia 不会告诉 Docs 会话何时登录，Docs 以首次见到它的时间为准。此前从未到达 Docs 的会话，以及它在同一 Cookie 域名下其他网站的使用，会一直有效直到 Authelia 结束它们——所以请把“记住我”设得短一些。\n- **其他服务：** Authentik（与 Werkbank 中相同），使用 `DOCS_AUTH_PROXY=external` 和 `DOCS_FORWARD_AUTH=authentik`——此时人员在 Authentik 中管理，Docs 会在每个人第一次访问时接管。像 LLDAP 这样带网页界面的用户目录（独立容器）可以放在 Authelia 或 Authentik 后面。\n\n## Nginx Proxy Manager\n\n配置 `npm`（模板 `exposed-npm.env`），在本机浏览器中通过 `http://127.0.0.1:81` 管理（从其他地方：`ssh -L 81:127.0.0.1:81 <机器>`）。它的首次登录 `admin@example.com` / `changeme` 是公开的——请立即修改邮箱和密码。然后创建三个代理主机，每个都启用 “Request a new SSL Certificate”、“Force SSL” 和 “HSTS”，并在 *Advanced* 中填入 `npm/` 文件夹中对应文件的内容：\n\n| 主机 | 转发到 | Advanced |\n|---|---|---|\n| 应用 | `docs`，8080 | `docs-advanced.conf` |\n| Authelia | `authelia`，9091 | `auth-advanced.conf` |\n| 投递 | `intake`，8091 | `intake-advanced.conf` |\n\n主页上的配置器会按你的主机名列出这些代理主机，*Advanced* 的文本可直接复制。\n\n`docs-advanced.conf` 也会发送 `DOCS_PROXY_SECRET`（`authelia-init` 会根据 `.env` 为 NPM 写入它）。在每个经由 Authelia 转发到 `docs` 的代理主机上使用它；没有它的主机无法指明任何人员。\n\nNPM 在其公开的 443 端口上提供所有主机，因此在那里为家庭网络设置的主机也能从互联网访问。在家里请使用 Authelia 地址，或者使用 Caddy，它在独立端口上为家庭网络提供服务。\n\n## 从手机分享\n\nAndroid：已安装的应用和已安装的投递应用都会出现在分享菜单中（Chrome、Edge、Samsung Internet；Firefox 不行）；分享的内容会在手机上等待，直到 Docs 或投递端口可以访问。iPhone：每个人用自己的投递链接做一次快捷指令——只需要投递端口，不需要 VPN。分步说明：[用手机和电脑扫描 › 从手机分享](/help/scan#从手机分享)。\n","./zh/reminders.md":`# 提醒

在 [设置 › 提醒](/settings/reminders) 中选择提醒送达你的方式：电子邮件、推送到手机、Telegram、WhatsApp、ntfy、Webhook。另外还有供手机使用的**日历订阅**，包含所有未完成的到期日。

- Telegram、WhatsApp、ntfy 和 Webhook 经由他人的服务器；因此那里的消息默认是**简短**的（不含标题、金额或姓名）。
- 谁收到提醒由其 **发送给** 字段决定（见下文）；每个人通过各自的渠道、以其使用 Docs 的语言收到（在“设置 › 常规”中选择；未选择时使用安装的语言 \`DOCS_LANGUAGE\`）。
- 计划备份失败时，也会通过这种方式通知管理员。
- 日历地址就是访问这些日期的钥匙：请勿外传。它有效期为一年（页面会显示到期日）；**新的日历地址** 可随时生成新地址，旧地址会立即失效。

## Telegram：你的聊天 ID

管理员在 Telegram 中用 [@BotFather](https://t.me/BotFather) 创建机器人并将其令牌设置为 \`DOCS_TELEGRAM_TOKEN\` 后，即可选择 Telegram。**聊天 ID** 告诉机器人要发给谁：

1. 在 Telegram 中打开该机器人（名称由管理员告知），并发送 **/start**。机器人只能给先给它发过消息的人发消息。
2. 找到你的聊天 ID，一个类似 \`123456789\` 的数字。你发送 /start 后，管理员可在 \`https://api.telegram.org/bot<token>/getUpdates\` 中看到（\`"chat":{"id":…}\`）。也可以用 @userinfobot 之类的机器人获取——那是第三方服务，会因此知道你的 Telegram 账号。
3. 在[设置 › 提醒](/settings/reminders) › Telegram 中填入该数字，然后点击**测试**。

用于群组：把机器人加入群组，在群里发一条消息，然后使用群组的 ID（以负号开头，例如 \`-100123456789\`）。

## 文档上的提醒

在每个文档上，**提醒** 可为某一天设置提醒：附简短消息和 **发送给** 字段。Docs 会在当天 8 点起发送。对信件的回复可以附带截止日期提醒。

## 发送给：提醒发给谁

**发送给** 字段用于文档提醒和工作流中的“提醒”步骤。

- **人员：** 您以及与您共享空间的人（管理员：所有人）。
- **一个空间：** *所有可读者* 或 *仅可写者*。
- **一个组：** 组的成员。
- **文档所在空间**（工作流）：文档所在空间的人员。
- 留空：创建者。Docs 自带的工作流仍像以前一样发给空间内所有可写者。

Docs 在发送时才确定接收人：届时已离开组或空间的人不会收到，新加入的人会收到。被重复指定的人（直接指定并通过组）只收到一次。只有可读取该文档的人才会收到相关提醒；无读取权限的人在保存时即被拒绝。提醒他人需要对文档所在空间有写权限；提醒自己只需读权限。代理只能提议提醒。

## 从文本中识别的期限与预约

除了到期日，Docs 还会按规则从文档文本中读取**解约期限**、**异议期限**、**到期日期**（身份证件、保修、合同结束）以及带时间的**预约**（如“有效期至”“解约期限：在……之前”“……10:30 预约”“自通知之日起一个月内”，从信函日期起算）。它们显示在文档页面和待处理堆栈的详情中，并标有 ✓ 已找到或 ? 待核对。

- **创建提醒**会提前几天创建提醒（解约期限前两周、到期前一个月、异议期限前一周、预约前一天），提醒**发送给**中的人员；之后也会出现在日历订阅中。× 可忽略一条；重新读取文档时它不会再次出现。
- **重新查找**会再次读取文本；**使用 AI** 还会询问语言模型（其结果标有 ✦，大多需要核对）。
- 已有文档：在[设置 › 提醒](/settings/reminders)中点击**立即查找**，会在后台按规则检查所有文档，也可选择同时使用 AI（每份文档一次请求）。
`,"./zh/scan.md":`# 用手机和电脑扫描

在 [扫描](/scan) 中拍摄纸张；Docs 会找到四角，自动校正和裁剪。你可以用放大镜调整边框，并选择滤镜（彩色、灰度、黑白）。多页合成一个 PDF。Docs 会去除阴影，并把折叠或卷曲的纸张拉平。纸张边缘不清楚时，该页会显示**检查四角**：点按它，需要时移动四角。你的照片始终一并保留。 有多页时，**校正并继续**直接进入下一张不清楚的页；‹ › 可逐页查看。所有页面使用相同的白色。纸张在照片边缘被截断、照片模糊或太暗时，Docs 会建议重拍：**重新拍摄**只替换该页。也可以保持原样，缺少的部分留白。**连续拍摄**适合多张纸：把相机对准纸张，纸张静止且清晰时 Docs 会自动拍照，并在后台继续处理。在点按**下一份文档**之前，所有页面属于同一份文档；点按后即归档。只有出问题的页面才会提示。折过的纸张，边框会显示折痕；边上的小白点也可以移动，双击可删除。

- **拍照**会打开手机相机（在嵌入视图中有时会打开相册）。
- **实时相机**（电脑）直接在页面中显示相机画面，并可保持打开以拍摄多页。
- **在电脑上：** 将照片拖到区域中，或使用摄像头。
- 没有网络时，扫描件会在设备上等待，稍后再上传。如果 Docs 拒收某个扫描件（太大、链接已失效……），它会连同原因留在本页的**等待中的扫描**中：可重试、保存为 PDF 或删除。
- 原始照片与 PDF 一起保存；只有在你选择时才保留其元数据（EXIF）。

## 小票上的二维码

[扫描](/scan) 下的 **扫描二维码** 读取购物小票上的二维码——浏览器支持时用相机，否则从你选择的图片中读取。

- **电子小票的链接：** Docs 显示地址（主机名）和 **获取小票**。只有这一点击才会获取小票——这是一次对外请求，仅限 https，绝不访问你自己网络中的地址（重定向之后也不会），最多 20 MB。PDF 或图片会像上传一样进入你的待整理堆（以该链接为来源）；如果管理员设置了 PDF 转换，网页会转为 PDF（网页本身作为原件保留），否则和所有 HTML 文件一样在隔离区等待。
- **德国小票上的 TSE 码**（KassenSichV，印在纸质小票上）：Docs 读取它时不发出任何请求：日期和时间、各税率的含税金额、合计、现金或刷卡，以及 TSE 的编号。带有此码的扫描或上传小票会得到日期、合计和类型 *购物小票* 作为“已找到”的建议；你设置的值保持不变。不校验该码的签名。

## 从手机分享

### Android

已安装的 Docs（以及已安装的投递应用）会出现在其他应用的分享菜单中：相册、文件管理器、邮件应用、PDF 查看器。这在 **Chrome**、**Edge** 和 **Samsung Internet** 中可用：在该浏览器中安装应用（*安装应用* 或 *添加到主屏幕*），并在有网络时打开一次。**Android 版 Firefox 不行**——它不支持把网页应用作为分享目标（Web Share Target）；即使你平时用 Firefox，也请用上述其他浏览器之一安装 Docs。

Docs 接受它会归档的所有文件类型：PDF、图片（也包括 HEIC）、Office 和 OpenDocument 文件、文本、CSV、邮件（\`.eml\`、\`.msg\`）、ZIP 和 CAD 文件。程序和脚本不会出现在选项中。每个文件都会成为单独的文档，并经过与上传相同的检查（病毒扫描、沙箱、隔离区）。Docs 自己读取 PDF、图片、邮件和 Office 文件的文本；带密码的 PDF 要等你打开一次（见[搜索、筛选、提问](/help/documents)）。

**完整应用（*分享 › Docs*）：**

- 分享的文件先保存在手机上，然后 Docs 打开一个简短的对话框：**标题**（仅单个文件时）、**标签**、**空间**（默认：你个人空间的待归档）。*发送* 会带着这些信息发送，*按原样发送* 则不带这些信息发送。**关闭对话框（或点 *稍后*）不会发送任何内容：** 分享的内容会以“已分享——尚未发送”留在 **等待中的扫描** 里，并带有 *发送* 和 *删除*。
- **没有连接**（VPN 关闭、无网络）：分享的内容在 [扫描](/scan) 页面的 **等待中的扫描** 里等待，Docs 一可访问就上传。不会丢失任何东西。
- **已退出或登录已过期：** 分享的内容同样等待，登录后上传——只会以最近在这台手机上登录的人的账户上传，绝不会用别人的账户。如果当时无人登录，下一位登录的人会被询问这些分享的文件是否属于自己：*是，我的*、*不，不是我的*（留给下一位登录的人）或 *删除*。
- **分享的文字或链接**（不带文件，例如通过浏览器的 *分享*）会成为一条 **笔记**：一个包含文字和链接的小文本文档，可以像其他文档一样搜索。随文件一起分享的文字（例如邮件主题）不会保存；请在对话框中为文档填写标题。

**投递应用（*分享 › Docs intake*）：** 已安装的个人投递链接是一个独立的分享目标——在外面只有投递端口开放时很有用。一个简短的对话框列出文件：*发送* 会把它们送到你的个人空间（一有连接就上传；没有标签，也不能选空间），*删除* 会把它们从手机上移除；关闭不会发送任何内容——它们以尚未发送的状态留在 **等待中的扫描** 里，并带有 *发送* 和 *删除*。分享的文字在这里同样会成为笔记。

**安全：** 只接受来自分享菜单的分享（其他网站的表单不会被接受），对话框会显示文件来自哪个应用——或说明某个应用或网页未告知来源；只发送你刚刚亲自分享的内容。Docs 不接受的文件（它不保存的类型，或超过大小限制）会在对话框中标出且永远不会发送；对它们只提供*删除*。退出登录后分享的内容仍属于你：绝不会提供给下一位在此手机上登录的人。

### iPhone 和 iPad：自己的快捷指令

Apple 不允许网页应用进入分享菜单（Safari 网页应用不能作为分享目标）。因此每个人在 Apple 的 *快捷指令* App 中自己做一次 **快捷指令**——里面放的是自己的投递链接；所以没有可以直接下载的现成快捷指令。这个链接就是进入你的待归档的钥匙：绝不要把快捷指令或链接分享给别人。

下面的操作名称用英文并加引号给出，并附上说明；如果 iPhone 不是英文界面，请在 *快捷指令* 的操作搜索中按说明的功能查找。

**快捷指令发送的内容：** 以 \`POST\` 发送到你的投递链接 \`https://<投递地址>/i/<你的代码>\`（就是这个链接，不加任何后缀），请求体为 *表单*（multipart），字段 \`files\`，类型为 *文件*。Docs 的回答是 \`{"accepted": 1, "errors": []}\`；未被接受的文件会列在 \`errors\` 中，带有 \`status\` 和 \`message\`（\`202\` = 被扣留在隔离区，\`409\` = 已经归档过，\`422\` = 被拒绝，例如程序）。每次请求最多 20 个文件，每个文件最大 100 MB（由管理员设置：\`DOCS_INTAKE_MAX_FILES\`、\`DOCS_MAX_UPLOAD_MB\`），每分钟大约 30 次请求（\`DOCS_INTAKE_PER_MINUTE\`）。

1. 在 Docs 中打开 [设置 › 来源](/settings/sources)，复制你的 **投递链接**。如果没有链接，说明管理员没有公开投递端口（\`DOCS_INTAKE_URL\`，见 [从外部访问](/help/reach)）。
2. 打开 *快捷指令* App，在 *快捷指令* 标签页点 **+**（新建快捷指令），命名为“发送到 Docs”。
3. 点底部的 **ⓘ**（详细信息），打开 **"Show in Share Sheet"**（在共享表单中显示）。现在快捷指令顶部以输入块开头（"Receive … input from Share Sheet"）：点类型，只保留 **图像**、**PDF** 和 **文件**（"Images"、"PDFs"、"Files"）。没有输入时（"If there's no input"）选择 "Stop and Respond"（停止）。
4. 添加操作 **"Text"**（文本），把你的投递链接粘贴进去，例如 \`https://in.example.com/i/AbCdEf…\`。
5. 添加操作 **"Repeat with Each"**（对每一项重复），并选择 **"Shortcut Input"**（快捷指令输入）。这样每个分享的文件各用一次请求发送——一个文件和多个文件的做法相同。
6. 在重复内部添加 **"Get Contents of URL"**（获取 URL 的内容）：URL 选变量 **"Text"**（第 4 步的）。点箭头（显示更多）：**方法** *POST*，**请求体**（"Request Body"）选 *"Form"*（表单），添加新字段 › **"File"**（文件），键 \`files\`，值选变量 **"Repeat Item"**（重复项目）。
7. 可选，在重复之后：**"Show Notification"**（显示通知），内容为变量 **"Repeat Results"**（重复结果）——它会显示 Docs 对每个文件的回答（\`"accepted":1\` = 已送达）。
8. **测试：** 在 *文件* App 中分享一个小 PDF › *发送到 Docs*。通知显示 \`"accepted":1\`，文档出现在你的 [待归档](/) 中。第一次运行时 iOS 会询问快捷指令是否可以连接你的投递地址：请允许。

- **一次多个文件：** 选中它们，分享一次；重复会一个接一个地发送。一分钟内超过约 30 个文件：其中一些会因 “Too many requests” 被拒绝——一分钟后再分享这些文件。
- **没有连接** 时快捷指令会失败（"Get Contents of URL" 报错），而且 **什么都不会等待**——和应用不同，快捷指令没有等待队列。稍后再分享，或在 Safari 中打开投递链接：投递应用在没有网络时也会保存扫描和文件，之后再发送。
- **新的投递链接**（在 [设置 › 来源](/settings/sources) 中生成，例如旧链接泄露时）：旧链接立即失效；请在快捷指令的 "Text" 操作中替换它。
- **照片：** iOS 会按原样分享 HEIC 照片；Docs 会归档它们。用相机拍下的信件最好以 PDF 分享（在 *文件* App 中：*扫描文稿*）。

## 中央扫描仪：共享收件箱

管理员在 [设置 › 来源](/settings/sources) 中把一个来源文件夹标记为**共享收件箱**（例如办公室扫描仪写入的文件夹）。Docs 从每封信的地址栏读取**收件人**，并与已知的人员和团体以及之前学到的写法进行比较。

- **确定**（只有一个名称明确匹配）：文档直接进入该人员或团体的空间；其他人看不到。
- **不确定：** 它在 **[共享收件箱](/shared-inbox)** 中等待。点击 *给 …* 即可分配（可撤销）；Docs 会学习该收件人在地址栏中的写法（例如“Familie S.”）——绝不学习发件人的行——在两次相同的分配之后自动把此类信件送到那里。
- **收件人错误：** 在文档上点击 *收件人错误* 会把它退回共享收件箱；此后此类信件总是在那里等待。
- 谁能看到共享收件箱可以设置：**仅管理员**（默认）或**所有成员**。其他人永远看不到其中的文档。

## 批量扫描：分隔页

在[设置 › 归档 › 纸质件](/settings/filing)中打印**分隔页**（七种语言；两面都印有代码），并放在扫描仪进纸器中的文件之间。在来源上启用**按分隔页拆分**（[设置 › 来源](/settings/sources)；默认关闭，现有来源也是如此）后，两张分隔页之间的每组页面都会成为一份独立文件——配合共享收件箱，每份文件都会找到各自的收件人。分隔页会被去掉；批量扫描件作为来源文件保留（已归档），并与新文件链接。文件第一页上的 ASN 标签会从其二维码读取。

- **ASN 页**（[设置 › 归档 › 纸质件](/settings/filing)）是额外带有编号的分隔页：放在一份文件前面，启用了*按分隔页拆分*的来源（或“页面”对话框中的**按分隔页**）就会在那里把它拆分出来并赋予该 ASN——无需粘贴标签。不拆分时，文件获得该编号，分隔页作为首页留在文件中。每张的两面都印有编号；可单面或双面打印，单面打印时空白的背面会被去掉。
- 来源上的**去掉空白页**会去掉没有文字且图像为空白的页面（双面扫描的背面）；扫描件本身作为来源文件保持不变。信件中间的空白页也可以在**页面**中手动去掉。

## 个人投递文件夹

开启**个人投递文件夹**后（管理员，[设置 › 来源](/settings/sources)），Docs 会为每个活跃人员创建 \`/consume/personal/<login>/\`。放入其中的文件——例如来自扫描仪配置“扫描给 Anna”——会进入该人员的个人空间；子文件夹会成为标签（\`Steuer/2026/beleg.pdf\` 会得到 *Steuer* 和 *2026*）。你的文件夹显示在 [设置 › 常规](/settings) 中。文件夹中的链接会被拒绝，路径不能自选，已停用人员的文件夹会被忽略。

## Docs 如何读取收件人

- 只有**收件人的地址栏**起作用：紧挨收件人邮编行上方的几行（地址窗口）。发件人的信头、单行回邮地址以及信件正文都不起决定作用。
- 正文中的名字（“您的家庭医生 Bob Meier 将会收到通知”）最多只让此人成为候选。
- 学到的写法要在**两次相同的分配**之后才能单独决定；在此之前它只是第一个建议。*收件人错误* 会让 Docs 忘掉它。
- 所有学到的内容都列在 [设置 › 已学习](/settings/learned) 中，可在那里删除。
- 如果**所有成员**都能看到共享收件箱，每个人都可以把其中任何文档分配给任何人，包括自己——只在可以接受时选择此项。
- \`DOCS_CONSUME_DISPLAY\`（例如 \`\\\\nas\\scan\`）按人们在网络中熟悉的路径显示个人投放文件夹。

## 通过 WebDAV 投递

为只支持 WebDAV 的扫描仪、手机应用和文件管理器准备的文件夹：在 [设置 › 来源](/settings/sources) 中开启（*创建应用密码*）；那里有地址、您的用户名和应用密码。

- **Windows：**资源管理器 › 此电脑 › *映射网络驱动器* › 地址（\`https://…/dav/\`，仅 https）。除非提高了 WebClient 服务的限制，Windows 只复制 50 MB 以内的文件；Microsoft 已不再开发此客户端。
- **macOS：**访达 › 前往 › *连接服务器*（⌘K）› 地址。**Linux：**文件 › *其他位置* › \`davs://…/dav/\`。**扫描仪和手机应用：**使用地址、用户名和应用密码的 WebDAV。
- 每个复制进来的文件都经过正常投递进入您的个人空间：检查，可疑文件进入隔离区，读取；子文件夹变成标签，或按 *文件夹层级* 的设置（与文件夹脚本相同：\`korrespondent,feld:Jahr\`）。
- 该文件夹从不显示您的档案：只显示您创建的文件夹以及最近 10 分钟内复制进来且仍在待处理堆中的文件。在那里删除这样的文件会把文档移入回收站；任何内容都无法打开或复制出来。
- **新的应用密码** 立即使旧密码失效；*关闭* 结束该文件夹。连续 10 次密码错误后，该地址需等待 10 分钟。
`,"./zh/security.md":`# 安全

## 来自外部的文件

- **到达时检查：** 内容必须与文件名相符；含 JavaScript、打开时执行的动作、嵌入文件或会发送数据的表单的 PDF，含宏的 Office 文件以及含程序的压缩包，会进入隔离区，而不是待归档。
- **沙箱（可选）：** 在独立的容器中检查和读取每个来自外部的文件，该容器没有互联网、数据库或存储。如果它没有响应，文件会进入隔离区。
- **网页（可选的 PDF 转换）：** Docs 自己从不在浏览器中打开 HTML 文件。有转换服务时（Gotenberg，独立容器，无互联网），网页在关闭 JavaScript、不从外部加载任何内容的情况下转为 PDF；该 PDF 会像新文件一样接受检查。没有转换服务或转换失败时，网页进入隔离区。
- **没有沙箱时：** Docs 在单独的子进程中读取每个文件，内存和时间限制与沙箱相同；达到限制的文件会被保存，但没有文本，并附有说明。仅在 Windows 上，Docs 在自己的进程中读取。
- **隔离区：** 看起来危险或无法检查的文件会被放到一边，而不是归档。管理员可在 [管理 › 隔离区](/admin/quarantine) 中看到它们及其原因和来源，并可**放行**（成为待归档中的文档）或**丢弃**。AI 代理只能提议放行；由人员在 [任务](/tasks) 中确认。 ERP 的文件在那里只显示为“ERP 的文件”：管理员可以丢弃，只有 ERP 能放行。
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

- 文档下方有三个大按钮：**归档** 采用确定的建议并归档，**稍后** 把文档放到最后，**回收站** 将其移入回收站。下一个文档立即出现。
- 每个决定都可以撤销：消息中的 **撤销**、**Z** 或 Ctrl/⌘+Z；文档会回到最上面。**稍后**不会改变文档，因此不显示消息。
- 归档只采用确定找到的值；标有“请核对”的建议会保持未处理，直到你采用它们。
- **日期：** 信件日期是地点之后的日期（如“北京，2025年3月3日”）、“日期：”之后的日期或单独位于信头的日期——不是到期日、期间、出生日期或“您某日的来信”。七种语言的月份名称都能识别，中文和日文日期也可以。像 03/04/2025 这样的日期按你所在国家的顺序读取（[设置 › 常规](/settings) › 国家：美国先写月份，欧洲大多数国家先写日）；在那里选定国家之前，这类日期标为“请核对”。
- **在手机上滑动**可翻看堆栈，不做任何决定：向左是下一份文档，向右是上一份；从第一份向右则是最近扫描的那份。没有动画：卡片不会随手指移动，屏幕也不会滚动。第一次使用时，按钮上方的简短提示会说明怎么做（× 可关闭）。
- 使用键盘（卡片或页面获得焦点，且不在字段中输入时）：**→** 或 **↵** 归档，**←** 稍后，**Del** 回收站，数字 **1–9** 采用单个标签建议。

## 为什么是这些建议？

在建议下方，*为什么是这些建议？* 会说明每条建议的来源：它的**匹配规则**、文本中出现的**名称**，或 Docs 在此空间中**学到的词语**——点击 *查看* 会打开 [设置 › 已学习](/settings/learned) 中的对应条目，你可以在那里删除它。参见 [Docs 学到了什么](/help/learned)。

## 修改值和标签

点按一个值（金额、到期日、类型、往来方 …）即采用建议；再点一次或点铅笔 ✎ 可编辑。↵ 或离开字段即保存，Esc 取消。修改过的值带有“✎ 由你修改”。点按标签名称不会有任何作用：旁边的 **×** 会移除标签（可撤销），**+ 标签** 或 *添加标签…* 字段用于添加标签。

**始终有卡片：**往来方、类型、日期和金额始终各有一张卡片；没有建议时为空白虚线卡片（**+ 往来方**），点按即打开输入框——往来方和类型可从现有项中选择，输入新名称会新建。金额可以带上币种（“120 CHF”）。卡片上方，**空间** 把文档移到你可写入的另一个空间（只有多个空间时才显示；建议会按该空间重新计算），**对象** 为它指定所在空间的一个对象——一套房子、一辆车——即加上该对象的标签（**无对象** 将其去掉）。两者都可撤销。在手机上，这些都在 *详情* 面板中。

## 大图查看

点按页面会在应用内放大显示文档，包含所有页面和缩放；也可以从那里在新标签页中打开或下载。在手机上，页面右上角的按钮可在全宽（页面可上下移动）和全高之间切换。

## 旋转的页面和相似文件

- **页面似乎被旋转：**Docs 在读取扫描件前会检查方向；如果确定，它会把页面摆正后读取，并询问*旋转*或*保持*（卡片上一行，均可撤销）。**页面**（在详情中）可手动旋转任一页面或拆分文件——原始文件永不更改。
- **看起来像 …：**与同一空间中另一份文件相似的文件（相同的发件人、日期和金额，或几乎相同的文本）会提示这一点。*检查*会显示它：打开另一份、标记**不是重复**，或将这份移到回收站。Docs 从不自动删除重复文件。
- **不完整的扫描：**如果因为少了一页而把一叠文件重新扫描，Docs 会逐页比较（文本及其中的数字，没有文本时比较页面图像），并在两份文件上提示：“所有页面也都在……中，那里另有第 3 页”。*删除不完整的…*会显示哪些内容将转到完整的文件（标签、类型、发件人、字段、ASN、备注、提醒），并在两者值不同时询问；然后不完整的文件移入回收站，可撤销。**并非不完整**会去掉提示。不会自动执行任何操作。

## 在手机上和窄窗口中

页面占据卡片上部；下面是标题、一行放得下的值（往来方、日期、金额、类型 …）、以标签块显示的标签和建议标签，以及三个按钮。标签块铺满宽度——手机上一行，较宽的窗口中最多两行；**×** 移除标签，点按建议（**+ 名称**，虚线）即可采用，两者都可撤销；放不下的在 **+N** 后面。点按这些值（**详情**）、**+N** 或 **+ 标签** 会在面板中打开全部内容：所有值、所有标签、标签建议及其原因。过长的标题和标签名以“…”结尾。

未知的词绝不会被悄悄创建；新标签只有在你采用时才会出现。

**宽卡片上的页面宽度：** 拖动页面与字段之间的线可加宽或缩窄页面（线获得焦点时用 ← →）；双击恢复自动宽度。浏览器会记住它。
`,"./zh/start.md":`# 入门

Docs 保管你的纸质件和文件。所有新内容都会先进入**待归档**；你在那里核对建议并归档。你通过**搜索、标签和视图**查找内容——没有文件夹。

- **导入：** 上传按钮、将文件拖入窗口、用手机扫描、发邮件到你的地址、邮箱、网络文件夹，或从 Paperless-ngx 或 Papra 导入。
- **归档：** 在 [待归档](/) 中采用建议（按键 ↵）或进行更正。
- **查找：** 在顶部搜索——也可以用问题（“车险什么时候到期？”）——或在 [文档](/documents) 下打开一个视图。
- **处理：** [任务](/tasks) 显示到期事项（例如有到期日的未付发票）。
`,"./zh/stats.md":`# 统计

[统计](/stats)页面（侧边栏；手机上在 *更多* 中）显示你的档案中的数据和图表——只包含你有权阅读的文档。每个卡片、每根条形和每个月份都会打开正好包含这些文档的文档列表。

## 页面显示的内容

- **卡片：** 时间段内的文档、30（和 90）天内到期、已逾期且仍为 *unpaid*、待归档及其中最早的文档、原件占用的存储。
- **每月文档：** 按文档日期和进入 Docs 的日期统计；超过三年时按年显示。用鼠标或方向键可查看某个月的数字，点击或按回车打开该月的文档。
- **按类型、最常见的往来方、最常见的标签：** 以条形显示，最长的在前。
- **各币种金额：** 每月或每年的合计，含贷项通知单。
- **待归档：** 文档在那里已等待多久。
- **识别：** 学习得到的建议被采纳而非修改的频率（见[已学习](/help/learned)），以及文本来源——文本层、文字识别或 AI 文字识别。
- **以表格显示：** 每个图表都有带链接的表格版本，便于屏幕阅读器和抄录。

## 时间段和空间

在顶部选择一个**空间**（或全部）以及文档日期的**年份**；默认是去年和今年，*所有年份* 包含全部。选择时间段后，没有日期的文档不计入，与列表的日期筛选一致。待归档、到期、存储和识别显示当前状态，只取决于空间。

## 如何计数

- 上级标签也计入其下级标签的文档，每个文档只算一次——与列表的标签筛选一致。
- 不同币种的金额从不相加。**贷项通知单**计为负数，**催款通知**不计（它重复一张发票），与对象的费用一致。
- 回收站和共享收件箱不计入。
- 对于非常大的档案，Docs 会把数字保留最多一分钟；小档案总是重新计数。

## 更多色彩

在[设置 › 常规](/settings)中把**色彩**设为 *多彩*（默认 *淡雅*，按浏览器保存）：文档类型获得颜色，标签为其标签块着色，菜单图标变为彩色，卡片和标题带有色条，待归档中已找到的值以绿色衬底、需要检查的以黄色衬底。颜色来自所选的配色方案；文字保持文字颜色，以便清晰易读。
`,"./zh/workflows.md":`# 工作流和任务

工作流是一个工具箱：**当**某件事发生**且**条件满足时，**则**执行操作。在 [设置 › 工作流](/settings/workflows) 中设置。有多人时，由管理员修改共享的工作流。

- **触发条件：** 有文档进来、被归档、设置了标签、日期临近、按周期（每天、每周、每月）、按钮、**某个值发生变化**（可选：标签、类型、往来方、金额、日期、自定义字段……；再次保存相同的值不算变化，工作流自己的更改也绝不会再次启动它）。
- **条件：** 类型、标签、往来方、金额、到期日、状态、进入方式（*来源*）、**邮箱**（邮件来自的邮箱名称，例如 *已发送*）、文本和自定义字段。在*有文档进来*时类型往往只是建议——“邮箱是 已发送 且 类型是 发票”请用触发条件*被归档*。
- **操作：** 添加或移除标签、设置字段（例如 today、today+14、建议值）、提醒（带 **发送给** 字段：人员、空间、组或文档所在空间，见[提醒](/help/reminders)）、写入日志。
- **按钮**（例如“已付款”）会出现在符合其条件的每个文档上——也会作为链接出现在提醒中。
- 内置模板：*识别发票、到期前提醒、已付款*；默认关闭的有 *未处理的文档* 和 *销毁纸质件*。
- **应用于现有文档**（在已保存的工作流上）会对已有且符合其条件的文档执行其操作：先预览，再作为一个可撤销的批量运行；旧文档不会发送消息，提醒步骤只添加其任务标签。
`});export{e as default};