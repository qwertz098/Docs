// Help texts (German first, English the same topics). A tiny markup: blank line = paragraph, "- " = list item,
// "**x**" = bold, "## " = sub heading, "[text](/path)" = link inside the app.
export type Topic = { id: string; title: string; body: string }

export const de: Topic[] = [
  { id: 'start', title: 'Erste Schritte', body: `Docs ist deine Ablage für Papier und Dateien. Alles Neue landet zuerst auf dem **Stapel**; dort prüfst du die Vorschläge und legst ab. Gefunden wird über **Suche, Schlagworte und Ansichten** – Ordner gibt es nicht.

- **Hineinbringen:** Hochladen-Knopf, Dateien ins Fenster ziehen, scannen mit dem Telefon, Mail an deine Adresse, Postfach, Netzwerkordner.
- **Ablegen:** auf dem [Stapel](/) Vorschläge übernehmen (Taste ↵) oder korrigieren.
- **Finden:** oben suchen – auch als Frage („Wann endet die Autoversicherung?“) – oder eine Ansicht unter [Dokumente](/documents) öffnen.
- **Erledigen:** [Aufgaben](/tasks) zeigt, was zu tun ist (z. B. unbezahlte Rechnungen mit Fälligkeit).` },
  { id: 'stack', title: 'Stapel und Ablegen', body: `Der Stapel ist der Eingang: jedes neue Dokument, noch nicht abgelegt. Docs liest den Text (Textebene, sonst Texterkennung) und schlägt Titel, Datum, Betrag, Fälligkeit, Kommunikationspartner, Art und Schlagworte vor. Bei jedem Vorschlag steht, ob er **im Text gefunden** wurde oder **zu prüfen** ist.

- **↵** übernehmen und ablegen, **→** später, **←** zurück, Zahlen **1–9** übernehmen einzelne Schlagwort-Vorschläge.
- Am Telefon nach rechts wischen = ablegen, nach links = später.
- Unbekannte Wörter werden nie still angelegt; neue Schlagworte entstehen nur, wenn du sie übernimmst.` },
  { id: 'scan', title: 'Scannen mit Telefon und PC', body: `Unter [Scannen](/scan) fotografierst du Papier; Docs erkennt die Ecken, entzerrt und schneidet zu. Den Rahmen kannst du mit der Lupe nachziehen, dazu Filter (Farbe, Grau, Schwarzweiß). Mehrere Seiten werden ein PDF.

- **Foto aufnehmen** öffnet die Kamera des Telefons (in eingebetteten Ansichten manchmal die Galerie).
- **Live-Kamera** zeigt das Kamerabild direkt in der Seite und bleibt für mehrere Seiten offen.
- **Am PC:** Fotos ins Feld ziehen oder die Webcam nutzen.
- Ohne Verbindung landen Scans in einer Warteschlange und werden später hochgeladen.
- Die Originalfotos werden neben dem PDF aufbewahrt; Metadaten (EXIF) nur, wenn eingestellt.` },
  { id: 'documents', title: 'Suchen, Filtern, Fragen', body: `[Dokumente](/documents) zeigt zuerst deine **Ansichten** als Kacheln: ab Werk *Zu erledigen, Unbezahlt, Zuletzt abgelegt, Steuer dieses Jahr, Verträge und Versicherungen, Kontoauszüge, Papier-Originale, Papierkorb* – dazu eigene.

- **Suche** oben: Wörter, Bedeutung oder beides. Klingt die Eingabe wie eine Frage, antwortet die KI über den Treffern mit Quellen [1], [2].
- **Filter** links (Telefon: Knopf „Filter“): Status, Schlagwort-Gruppen, Kommunikationspartner, Arten, Kartons. Mehrere Filter kombinieren sich.
- **Als Ansicht speichern** macht aus Suche und Filtern eine neue Kachel. Kacheln lassen sich ordnen und ausblenden („Ansichten bearbeiten“).
- **Export** lädt die Originale als ZIP mit einer Liste (CSV).` },
  { id: 'filing', title: 'Schlagworte, Partner, Arten', body: `Ordnung entsteht nur über Kennzeichnungen. Ein Dokument steht unter **jedem** seiner Schlagworte.

- **Schlagworte** mit Gruppen (z. B. *Bereich*: Haus, Auto, Versicherung) und **Status** (zu erledigen, erledigt, wichtig, unbezahlt, bezahlt, Steuer).
- **Kommunikationspartner** (HDI, Sparkasse …) und **Dokumentarten** (Rechnung, Vertrag …).
- Jede Kennzeichnung hat eine **Zuordnungsregel**: gelernt (automatisch), Wörter, exakt oder regulärer Ausdruck. Daraus kommen die Vorschläge.
- Bearbeiten, zusammenführen, löschen: [Einstellungen › Ablage](/settings/filing).` },
  { id: 'workflows', title: 'Abläufe und Aufgaben', body: `Abläufe sind ein Werkzeugkasten: **Wenn** etwas passiert **und** Bedingungen passen, **dann** laufen Aktionen. Eingestellt unter [Einstellungen › Abläufe](/settings/workflows).

- **Auslöser:** Dokument geht ein, wird abgelegt, Schlagwort gesetzt, Datum rückt näher, Rhythmus (täglich, wöchentlich, monatlich), Knopf.
- **Aktionen:** Schlagworte setzen oder entfernen, Feld setzen (z. B. heute, heute+14, Vorschlag), erinnern, ins Protokoll.
- **Knöpfe** (z. B. „Bezahlt“) erscheinen an jedem Dokument, auf das ihre Bedingungen passen – auch als Link in Erinnerungen.
- Vorlagen ab Werk: *Rechnung erkennen, Erinnern vor Fälligkeit, Bezahlt*, ausgeschaltet *Unbearbeitete Dokumente* und *Papier vernichten*.` },
  { id: 'reminders', title: 'Erinnerungen', body: `Unter [Einstellungen › Erinnerungen](/settings/reminders) legst du fest, wo dich Erinnerungen erreichen: E-Mail, Push aufs Telefon, Telegram, WhatsApp, ntfy, Webhook. Dazu ein **Kalender-Abo** für das Telefon mit allen offenen Fälligkeiten.

- Bei Telegram, WhatsApp, ntfy und Webhook gehen Nachrichten über fremde Server; ab Werk deshalb **kurz** (ohne Titel, Betrag, Namen).
- Bei Bereichen mit mehreren Personen bekommen alle mit Schreibrecht die Erinnerung, jede über ihre Kanäle.` },
  { id: 'accounts', title: 'Verträge & Konten', body: `Unter [Verträge & Konten](/accounts) sammelt Docs, was zu einem Vertrag gehört: **Konto, Kredit, Rente, Versicherung, Sparen**.

- **Dokumente:** alles, worin die Vertragsnummer oder IBAN steht, gehört automatisch dazu; anderes lässt sich von Hand verknüpfen.
- **Verlauf:** Werte aus den Dokumenten – Kontostand je Auszug, voraussichtliche Rente je Standmitteilung, Restschuld je Jahresauszug, Rückkaufswert. Gerechnet wird nichts; Werte aus dem Text sind **Vorschläge** (hohler Punkt im Diagramm), Salden aus Auszugsdateien sind sofort bestätigt.
- **Fristen:** Kündbar-bis und Vertragsende kommen in den Telefon-Kalender und als Erinnerung.

## Konten
Konten sind Verträge der Art „Konto“. Ihr Stand ist der **letzte bekannte Kontostand** laut Auszug. Buchungen aus **Kontoauszugsdateien** (CAMT.053/052, MT940, CSV aus dem Online-Banking). Docs verbindet sich nie mit einer Bank.

- Nach dem Import schlägt Docs vor, welche Buchung zu welcher offenen Rechnung gehört (Betrag, Rechnungsnummer, IBAN, Name, Datum). **Nur Vorschläge:** du bestätigst, dann ist die Rechnung bezahlt.
- „Ohne Beleg“ zeigt Buchungen, zu denen eine Quittung fehlt; verknüpfen oder als „braucht keinen Beleg“ markieren.
- **Überweisen:** offene Rechnungen anhaken, prüfen, Datei **pain.001** erzeugen und im Online-Banking hochladen.
- **GiroCode:** neben jeder offenen Rechnung ein QR-Code für die Banking-App.
- **IBAN-Prüfung:** Prüfziffer, Länge, Bank (mit BLZ-Liste der Bundesbank) und deine Historie – Docs warnt, wenn ein bekannter Partner plötzlich eine neue IBAN hat. Die echte Empfängerüberprüfung macht deine Bank.` },
  { id: 'paper', title: 'Papier-Originale (ASN, Kartons)', body: `Papier, das du aufhebst, bekommt eine **Archivnummer (ASN)** und liegt streng in Nummernfolge – die Ordnung nach Thema steckt in Docs.

- Etikett „ASN 00123“ vor dem Scannen auf die erste Seite: Docs liest die Nummer. Oder am Dokument **Papier aufheben** – Docs vergibt die nächste Nummer.
- **Kartons:** ein Karton (wie fileee), nach Jahren, nach Art oder eigene Regeln (z. B. Schlagwort Auto → Karton Auto).
- **Etiketten** als PDF für gängige Bögen, **Vernichtungsdatum** mit Erinnerung.
- Einstellungen: [Ablage › Papier](/settings/filing).` },
  { id: 'mail', title: 'Mail an Docs, Einwurf-Link', body: `**Mail-Adressen:** Schick Dokumente an \`schlagwort1+schlagwort2+name@docs.example.com\`. Die Teile werden zu Schlagworten (Tippfehler werden erkannt), der letzte Teil kann eine Person sein, ein Teil auch ein Bereich (z. B. haushalt). Unbekannte Wörter werden nur vorgeschlagen.

- Nur Absender, die für dich eingetragen sind, werden angenommen.
- Zwei Wege: Sammelpostfach (Catch-all) per IMAP – kein offener Port – oder der eigene Mail-Empfänger (Compose-Profil *mx*).

**Einwurf-Link:** dein persönlicher Link öffnet die **Einwurf-App** – Scannen mit Entzerrung und Hochladen, sonst nichts. Ideal unterwegs, wenn nur der Annahme-Port offen ist. Auf dem Telefon „Zum Startbildschirm“ wählen.` },
  { id: 'ai', title: 'KI und Agent (Abo)', body: `Unter [Einstellungen › KI](/settings/ai) wählst du je Aufgabe einen Dienst: **Vorschläge, Fragen, Texterkennung, semantische Suche**.

- Lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter oder eigener Dienst.
- **Agent (Abo):** Claude Code, Codex oder OpenCode mit deinem Abo statt API-Schlüssel. Installieren und anmelden direkt in den Einstellungen (Terminal mit klickbarem Link). Der Agent bekommt keine Shell und keine Dateien. Ein Abo ist persönlich.
- Dienste außerhalb deines Netzes laufen erst, wenn du bestätigst, dass Dokumentinhalte dorthin gehen.` },
  { id: 'people', title: 'Personen und Bereiche', body: `Jede Person hat einen **persönlichen Bereich**; **Entitäten** (Haushalt, Firma) haben Mitglieder. Jeder Bereich lässt sich zum Lesen oder Schreiben freigeben, jedes Dokument gehört zu einem Bereich. Ohne Anmeldung (DOCS_AUTH=none) läuft Docs für eine Person. Einstellungen: [Allgemein](/settings).` },
  { id: 'security', title: 'Sicherheit und Erreichbarkeit', body: `- **Sandbox (optional):** prüft und liest jede Datei von außen in einem eigenen Container ohne Internet, ohne Datenbank und Speicher. Antwortet sie nicht, kommt die Datei in die Quarantäne.
- **Nur Annahme-Port öffentlich (optional):** nach außen ist nur der Einwurf erreichbar; die App selbst bleibt im Heimnetz.
- **Volle App unterwegs:** über VPN (Fritzbox, WireGuard, Tailscale) – dann ist nichts weiter öffentlich.
- Originale werden nie verändert; jede Änderung steht im Protokoll (mit Prüfsummenkette).` },
  { id: 'backup', title: 'Sicherung', body: `Eine Sicherung ist ein **lesbarer Ordner**: Originale nach Bereich und Jahr, \`index.html\` mit Suche und Schlagworten, \`index.csv\`, \`docs.json\`, \`SPEC.md\` für Entwickler und KI, Prüfsummen. Anlegen und prüfen unter [Einstellungen](/settings); wiederherstellen per Kommandozeile (\`python -m app.backup restore\`).` },
  { id: 'install', title: 'App aufs Telefon', body: `Docs ist eine Web-App (PWA): im Browser öffnen und **Zum Startbildschirm** wählen.

- **Zuhause:** die Adresse im Heimnetz öffnen und installieren; Scans unterwegs warten in der Warteschlange.
- **Unterwegs mit VPN:** volle App überall.
- **Einwurf-App:** dein Einwurf-Link als eigene App – nur scannen und senden.
- Am Telefon: unten Stapel, Dokumente, Scannen, Aufgaben und **Mehr** (Konten, Quellen, Hilfe, Einstellungen).` },
]

export const en: Topic[] = [
  { id: 'start', title: 'Getting started', body: `Docs keeps your paper and files. Everything new lands on the **stack** first; check the suggestions there and file. You find things by **search, tags and views** – there are no folders.

- **Bring in:** upload button, drag files into the window, scan with the phone, mail to your address, mailbox, network folder.
- **File:** on the [stack](/) take the suggestions (↵) or correct them.
- **Find:** search at the top – also as a question – or open a view under [Documents](/documents).
- **Do:** [Tasks](/tasks) shows what is due.` },
  { id: 'stack', title: 'Stack and filing', body: `The stack is the inbox. Docs reads the text and suggests title, dates, amount, correspondent, type and tags, each marked **found in the text** or **please check**.

- **↵** apply and file, **→** later, **←** back, **1–9** take single tag suggestions.
- Phone: swipe right to file, left for later.
- Unknown words are never created silently.` },
  { id: 'scan', title: 'Scanning', body: `[Scan](/scan) photographs paper; Docs finds the corners, straightens and crops. Adjust the frame with the loupe; filters colour, grey, black and white; several pages make one PDF.

- **Take photo** opens the phone camera; **Live camera** shows it in the page and stays open for more pages.
- On a PC: drop photos or use the webcam. Offline scans wait in a queue.` },
  { id: 'documents', title: 'Search, filter, ask', body: `[Documents](/documents) opens with your **views** (built-in and own). Search at the top: words, meaning or both; a question gets an AI answer with sources. Filters on the left (phone: “Filters”). Save search and filters as a view; export as ZIP.` },
  { id: 'filing', title: 'Tags, correspondents, types', body: `Order comes only from labels; a document shows up under **every** tag. Tags have groups and matching rules (learned, words, exact, regex). Edit, merge, delete under [Settings › Filing](/settings/filing).` },
  { id: 'workflows', title: 'Workflows and tasks', body: `A toolbox: **when** something happens **and** conditions hold, **then** actions run – triggers: added, filed, tagged, date, rhythm, button. Buttons like “Paid” appear on matching documents and as links in reminders. [Settings › Workflows](/settings/workflows).` },
  { id: 'reminders', title: 'Reminders', body: `Mail, push, Telegram, WhatsApp, ntfy, webhook and a calendar feed for the phone: [Settings › Reminders](/settings/reminders). External chat channels send short texts by default.` },
  { id: 'accounts', title: 'Contracts & accounts', body: `[Contracts & accounts](/accounts) gathers what belongs to a contract (account, loan, pension, insurance, savings): documents that mention its number or IBAN, a history of values read from them (proposals to confirm; balances from statement files are exact), and its deadlines. Accounts show the last known balance from a statement. Accounts are built from statement files (CAMT, MT940, CSV); Docs never connects to a bank. Payments are matched to open invoices as **proposals only**. Create SEPA transfer files (pain.001); a GiroCode sits next to every open invoice. IBANs are checked offline and against your history.` },
  { id: 'paper', title: 'Paper originals', body: `Kept paper gets an archive serial number (ASN) and lies in number order, in one box, by year, by type or by own rules. Labels as PDF, destroy date with reminder. [Filing › Paper](/settings/filing).` },
  { id: 'mail', title: 'Mail to Docs, intake link', body: `Send to \`tag1+tag2+name@docs.example.com\`: parts become tags (typos forgiven), unknown words are only suggested, only listed senders are accepted. Your **intake link** opens the intake app: scan and send, nothing else.` },
  { id: 'ai', title: 'AI and agent', body: `Per job a service: suggestions, questions, text recognition, semantic search – local, Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, own, or a coding agent with your subscription. [Settings › AI](/settings/ai).` },
  { id: 'people', title: 'People and spaces', body: `Every person has a personal space; entities have members who read or write. Every document belongs to one space. [Settings](/settings).` },
  { id: 'security', title: 'Security and reach', body: `Optional sandbox for every file from outside; optional intake-only port; the full app from outside via VPN. Originals never change; every change is logged.` },
  { id: 'backup', title: 'Backup', body: `A readable folder: originals by space and year, index.html with search, CSV, JSON, SPEC.md, checksums. [Settings](/settings).` },
  { id: 'install', title: 'App on the phone', body: `Open Docs in the browser and choose **Add to home screen** – at home, via VPN, or the intake app from your intake link.` },
]
