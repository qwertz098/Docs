# Paperless-AI, Paperless-AI Desktop & Co. – was Docs übernehmen könnte; Archiv als Ordner am Desktop

Recherche vom 2026-12-27 (nur lesen, nichts übernommen, kein Code aus GPL/AGPL-Projekten). Grundlage für „was Docs schon
hat“: `/home/user/docs/README.md` (Stand Commit `ac29b0e`), `docs/ideas.md`, `docs/decisions.md`, einzelne Module im
Backend (`questions.py`, `suggest.py`, `export_mirror.py`, `devices.py`). Ältere Vergleichsarbeit: `/home/user/paperless-vergleich.md`
(Paperless-ngx selbst); hier geht es um die **KI-Zusatzprojekte** und um **Ordneransichten am Desktop**.

Lizenzregel für alles, was Docs selbst nutzt: MIT/Apache/BSD/ISC/Zlib (+ MPL-2.0 unverändert usw.); GPL/LGPL nur als
eigener Prozess. Docs selbst steht unter Apache-2.0 (README „License“).

---

## Kurzfassung

- **Paperless-AI (clusterzx, MIT)** ist seit v4 kein reines Zusatzprogramm mehr, sondern hat ein **eigenes Archiv**
  und kommt damit Docs sehr nahe. Für Docs interessant sind vor allem: **Prompt-Regeln je Dokumentgruppe**, **KI füllt
  eigene Felder**, **Fragen an ein einzelnes Dokument mit Rückfragen**, **Termine und Fristen per KI → iCal**,
  eine **zu Paperless-ngx kompatible API** (damit laufen die fertigen iOS- und Android-Apps für Paperless),
  ein **WebDAV-Einwurf** und ein **lesbarer Ordnerbaum aus Hardlinks**.
- **„Paperless AI Desktop“** ist ein inoffizieller Community-Client (xXRoxXeRXx, **MIT**, **Tauri 2 + Rust + Svelte**,
  Windows/macOS/Linux, erste Version v0.6.0 vom 26.12.). Er ist fast ein Zwilling der Docs-Desktop-App. Was Docs fehlt:
  **mehrere überwachte Ordner je Konto** mit eigenem Schlagwort und **Ausschlussmustern**, **Dateien bleiben liegen**
  (der Client verschiebt nichts), **Prüfsumme vorab** gegen Duplikate, **geänderte Datei → neue Version**,
  **Client-Zertifikat (mTLS)** und Proxy-Header. Eine Ordneransicht des Archivs hat er **nicht**: er synchronisiert
  nur in eine Richtung, zum Server hin.
- **paperless-gpt (MIT)**: LLM-OCR (auch Google Document AI, Azure, Docling), durchsuchbare PDFs, **Verknüpfung von
  Dokumenten über zitierte Bezugsnummern** und **Ad-hoc-Analyse ausgewählter Dokumente mit eigenem Prompt**.
- **Paperless-ngx 3.x** hat eigene KI (Vorschläge, Chat, LLM-Index, Workflow-Aktion „KI-Vorschläge anwenden“).
- **Ordneransicht unter Windows:** Empfohlen ist ein Vorgehen in Stufen: **(1)** ein einseitiger **Spiegel je Person**
  durch die Desktop-App (lesbare Kopien, funktioniert überall und offline), **(2)** ein **WebDAV-Server in Docs**, der
  vor allem liest, mit virtuellen Ordnern und einem Ordner *Eingang* zum Hochladen (macOS, Linux, Hilfsprogramme;
  unter Windows nur eingeschränkt, denn der WebClient-Dienst ist seit 11/2023 abgekündigt), **(3)** ein **Windows Cloud
  Files Provider** (Platzhalter wie bei OneDrive) in der Tauri-App, wenn (1) und (2) sich bewähren. Für Windows geht es
  ohne eigenen Kerneltreiber. WinFsp und Dokany scheiden wegen der Lizenzen aus, außer als vom Nutzer installiertes
  Fremdprogramm.

---

# Teil A – Paperless-AI und verwandte Projekte

## A1. clusterzx/paperless-ai

| | |
|---|---|
| Lizenz | **MIT** („MIT License, Copyright (c) 2024 clusterzx“) – https://raw.githubusercontent.com/clusterzx/paperless-ai/main/LICENSE |
| Stand | v4.13.0 (27.12.), vorher 4.12.0 (20.12.), 4.10.0 Sicherheitsrelease (13.12.) – https://github.com/clusterzx/paperless-ai/releases |
| Technik | Docker, Port 3000, Volume `/app/data`; TypeScript/Node (package.json, Vite, Vitest, Playwright); PaddleOCR, LibreOffice – https://github.com/clusterzx/paperless-ai |
| Selbstbeschreibung | Hobbyprojekt; „large parts of the v4 code are written with the help of AI coding tools“ – https://github.com/clusterzx/paperless-ai |

**Zwei Betriebsarten:** *Companion* zu Paperless-ngx oder *Built-in Archive* ohne Paperless-ngx
(https://clusterzx.github.io/paperless-ai).

### Funktionen

**KI-Verarbeitung** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/README.md)
- Setzt Titel, Schlagworte, Korrespondent, Dokumenttyp, Datum und **eigene Felder**.
- Auslöser: **Zeitplan** (das Intervall wird nicht genannt) oder **sofort per Paperless-ngx-Workflow** (Webhook); dazu
  **Trigger- und Ausschluss-Schlagworte**. Die KI lässt sich auf vorhandene Schlagworte, Korrespondenten und Typen
  beschränken.
- **Prompt-Regeln** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/prompt-rules.md):
  - Bedingungen: Schlagworte (eins oder alle), Typ, Korrespondent, Speicherpfad, Eigentümer, eigenes Feld mit Wert. Die
    erste passende Regel gewinnt; eine Regel ohne Bedingung fängt den Rest auf.
  - Eine Regel bestimmt: welche Felder die KI füllt, welche eigenen Felder, ob nur Vorhandenes erlaubt ist, feste Listen
    erlaubter Schlagworte und Typen, ein **anderes Modell** (z. B. ein größeres für schwierige Dokumente).
  - Ein Prompt, der mit dem Webhook kommt, schlägt alle Regeln. Im Playground und in der manuellen Prüfung sieht man,
    welche Regel greift. Per API: `POST /api/documents/{id}/analyze` mit `ruleSettings`. In Docker wird
    `PROMPT_RULES` als JSON gesetzt.
- **Werkzeuge:** manuelle Prüfung, **Prompt-Playground und Prompt-Bibliothek**, **Verlauf mit Rückgängig**, Live-Logs
  (README).

**„Ask your archive“ (RAG)** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/ask-your-archive.md)
- Hybride Suche aus BM25 und Vektoren, Antworten gestreamt und mit nummerierten Quellen [1], [2].
- **Exakte Zahlen bei „wie viele …?“-Fragen**. Ein reiner Suchmodus kostet keine KI.
- Index alle 15 Minuten und wenn die Warteschlange leer ist. Abschnitte von etwa 1.000 Zeichen, jeweils mit Titel,
  Korrespondent, Typ, Schlagworten und Datum eingebettet.
- Lokales Standardmodell `Xenova/multilingual-e5-small` (≈120 MB, über 100 Sprachen, CPU). Wahlweise Ollama, OpenAI,
  Azure oder keine Einbettungen.
- **„Smart search terms“**: Die KI ergänzt vor der Suche Synonyme, Namen und Übersetzungen (ein kurzer KI-Aufruf
  mehr). Laut Projekt stieg hit@3 auf dem eigenen DE/EN-Testsatz von 70 % (nur Stichworte) über 89 % (hybrid) auf 100 %.
- **Chat mit einem einzelnen Dokument**, Rückfragen werden umformuliert, **eigener Anbieter und eigenes Modell für den
  Chat** (Version 4.12.0), eigene Chat-Anweisungen (die Quellen bleiben trotzdem).
- Rechte beschreibt diese Seite nicht.

**OCR:** PaddleOCR lokal (CPU oder NVIDIA), auf Wunsch **durchsuchbares PDF** mit Textebene (README). Vision-OCR mit
Wiederholung bei Rate-Limits, kleinere Seiten bei GPU-Speichermangel. Auf einem einzelnen Modellserver wechseln sich
OCR und Analyse ab, damit das Modell nicht ständig neu geladen wird (Releases 4.8.4, 4.9.4, 4.10.0).

**Kalender** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/calendar.md)
- Die KI sucht Termine (mit Uhrzeit), Zahlungsfristen, Kündigungs-, Widerspruchs- und Antragsfristen sowie Ablauf- und
  Verlängerungsdaten.
- Seite *Kalender* mit Link zum Dokument; Einträge lassen sich ausblenden und bleiben das auch nach einer neuen Analyse.
- **Nachträglich für alte Dokumente** (letzte 3 oder 12 Monate, 3 Jahre, alle), mit einem kleinen KI-Aufruf je Dokument.
- **Privater `.ics`-Feed**; das Geheimnis steckt im Link und kann neu erzeugt werden.

**Eigenes Archiv** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/built-in-archive.md)
- Dateien einmal nach Prüfsumme abgelegt.
- **Lesbare Ordner** (Standard `data/folders`) nach einer Vorlage wie
  `{{ library }}/{{ correspondent }}/{{ created_year }}/{{ title }}`: **Hardlinks, nur lesbar, laufend aktuell**.
- Versionen mit Textvergleich, Papierkorb (30 Tage), Änderungsprotokoll mit Rückgängig, Bibliotheken mit den Rollen
  Eigentümer, Bearbeiter, Leser.
- **Freigabelinks** ohne Konto (Ablauf nach 1/7/30 Tagen, einem Jahr oder nie; Zahl der Aufrufe; widerrufbar; global
  abschaltbar).
- Notizen, Seiten drehen, löschen, umsortieren, teilen und zusammenfügen (jeweils als neue Version); Export im
  Paperless-ngx-Format oder als Ordner.

**Einwurf** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/intake.md)
- Hochladen, REST, **zu Paperless-ngx kompatibles `post_document`**.
- **WebDAV-Server unter `/dav/inbox/`**: Paperless-AI ist hier der Server, nur zum Einwerfen. Dateien bleiben
  10 Minuten sichtbar, Dokumente werden dort nie aufgelistet.
- Überwachte Ordner: eine Datei gilt als fertig, wenn sie sich zweimal im Abstand von 10 s nicht geändert hat. Danach
  geht sie nach `.done/<Datum>/`, abgelehnte nach `.failed/` mit einer `.error.txt` daneben.
- IMAP alle 5 Minuten, PWA-Teilen-Ziel unter Android, iOS-Kurzbefehl mit einem API-Schlüssel, der nur hochladen darf.

**Zu Paperless-ngx kompatible API für Apps** (https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/mobile-apps.md)
- Eine zweite API unter `/ngx/api/…` bildet die **Paperless-ngx-REST-API v9 (ngx 2.17)** nach.
- Dafür ausdrücklich unterstützt: Swift Paperless (iOS), Paperless Mobile (Android/iOS), Paperless Native (Android),
  Paperparrot (iOS/macOS, nicht quelloffen) sowie Scanner-Apps.
- Jede Anmeldung erzeugt einen widerrufbaren persönlichen Schlüssel. Die Rechte folgen den Bibliotheksrollen.
- Nicht dabei: gespeicherte Ansichten, Posteingangs-Schlagworte, Mail-Regeln, ngx-Workflows, Rechte je Dokument,
  Klassifikator-Vorschläge.

**Weiteres:** MCP-Server mit Rechten, Bibliothek und Rate-Limit je API-Schlüssel. Suchsyntax `tag:steuer from:adac
created:2024`. Doppelte Schlagworte und Korrespondenten finden und zusammenführen. Workflows mit Testlauf und
Rückgängig, ab 4.12.0 als Knoten-Canvas mit HTTP-, Code-, Schleifen- und Warte-Schritten (nur für Admins; HTTP-Anfragen
gehen standardmäßig ins Internet). 2FA, OIDC-SSO, verschlüsselte Sicherung (README, Releases).

**Datenschutz:** Ollama wird als „100 % local“ beschrieben. Das Projekt rät, die Einrichtung abzuschließen, bevor die
Instanz von außen erreichbar ist, und sie nur im LAN, per VPN oder hinter einem Proxy mit Anmeldung zu betreiben
(https://github.com/clusterzx/paperless-ai). Den Inhalt von `PRIVACY_POLICY.md` habe ich nicht gelesen.

## A2. „Paperless AI Desktop“ – xXRoxXeRXx/paperless-ai-desktop

Unter diesem Namen finden sich mehrere Projekte. Am besten passt **„Paperless-AI Desktop“ von xXRoxXeRXx**. Andere
Treffer: *Paperless Scanner* (nfons, Python, mit KI-Vorschlag für Dateinamen, https://nfons.github.io/Paperless-Scanner/),
*Archi* (App Store, siehe A4) sowie ältere Paperless-Desktop-Clients ohne KI (tsia/paperless-desktop mit Electron;
thomasbrueggemann/paperless-desktop für macOS, archiviert 2023) – https://github.com/thomasbrueggemann/paperless-desktop.
Ein Desktop-Client **von clusterzx selbst** existiert nicht: Die Projektseite nennt keine Desktop-Downloads
(https://clusterzx.github.io/paperless-ai).

| | |
|---|---|
| Hersteller | GitHub-Nutzer xXRoxXeRXx; „unofficial community desktop client … not made, endorsed, or supported by the Paperless-AI or Paperless-ngx maintainers“ |
| Lizenz | **MIT** |
| Technik | **Tauri 2**, Rust-Backend (`src-tauri/`), SvelteKit, Svelte 5, Tailwind 4 |
| Plattformen | Windows x64 (setup.exe), macOS universal (.dmg), Linux (AppImage, .deb); **nicht signiert** |
| Voraussetzung | Paperless-AI ≥ 4.9.0 mit eigenem Archiv oder Paperless-ngx ≥ 2.16 |
| Versionen | v0.6.0 (26.12., erste öffentliche), v0.7.0 (26.12.), v0.7.1 (27.12.) |

Quellen: https://github.com/xXRoxXeRXx/paperless-ai-desktop, https://github.com/xXRoxXeRXx/paperless-ai-desktop/releases

**Funktionen:**
- **Mehrere überwachte Ordner**, jeder mit eigenem Schlagwort (Standard `Paperless Desktop`) und **Ausschlussmustern**.
  Versteckte und temporäre Dateien (`~$*`, `*.tmp`, `*.part`, `Thumbs.db`) werden übergangen.
- „Senden an“ im Explorer, Dienste im Finder, Linux-Dateimanager (GNOME Files, Dolphin, Nemo, Thunar).
- **Nur in eine Richtung**: „Files go from your computer to the archive, never back.“
- **Duplikatprüfung vor dem Hochladen** (auch nach Absturz und Neustart); eine **geänderte Datei wird eine neue Version**
  des Dokuments.
- **Mehrere Konten**, jedes mit eigenen Ordnern; Ordner lassen sich zwischen Konten kopieren.
- Fehlgeschlagene Dateien mit Grund, *Retry*, *Show in folder*, Pause, Fortschrittsbalken mit Prozent, Größe und
  Übertragungsrate (v0.7.0).
- Infobereich, Autostart, Updates „install only when you confirm“, zehn Sprachen.
- **Anmeldung:** Benutzer und Passwort mit 2FA, SSO oder API-Schlüssel. Der Schlüssel liegt im Schlüsselbund des
  Systems, „your password is never stored“.
- **Proxy-Header** (z. B. für Cloudflare Access oder Authelia) verschlüsselt gespeichert, nur an den eigenen Server.
- **Client-Zertifikat (mTLS)** aus einer `.p12`/`.pfx`-Datei, verschlüsselt gespeichert.
- **Fasst Dateien nicht an:** „It never changes, moves, renames or deletes a file or folder.“ „Deleting a file on your
  computer changes nothing in the archive.“
- Härtung in v0.7.0: Größe und Dauer jeder Serverantwort begrenzt, Datenordner unter macOS und Linux nur für den
  eigenen Benutzer.
- **Nicht dabei:** Scanner, virtuelles Laufwerk, Ordneransicht des Archivs, eigene KI.

**Abgleich mit der Docs-Desktop-App:** Docs hat schon Tauri 2, „Senden an“, *Öffnen mit*, Infobereich, Autostart,
Profile, Schlüsselbund, Auto-Update mit Bestätigung, Warteschlange ohne Netz, dazu Scanner (WIA/scanimage), den Modus
„Nur dieser Rechner“ und HTML→PDF (README „Desktop app“). **Docs fehlt:** mehrere Ordner je Profil mit eigenem
Ziel, Ausschlussmuster, Modus „Dateien liegen lassen“ (Docs verschiebt nach *Gesendet* bzw. *Docs-abgelehnt*),
Prüfsumme vorab, geänderte Datei → neue Version, mTLS und Proxy-Header. mTLS passt zur offenen Docs-Idee
„Anmeldung per Client-Zertifikat“ in `docs/ideas.md`.

## A3. icereed/paperless-gpt

Lizenz **MIT** – https://github.com/icereed/paperless-gpt

- **LLM-OCR** mit OpenAI, Ollama, Mistral oder Anthropic; außerdem **Google Document AI**, **Azure Document
  Intelligence** und **Docling Server** als OCR-Anbieter.
- **Durchsuchbare PDFs** mit transparenter Textebene; positionsgenaue hOCR-Textebenen laut Seite **nur mit Google
  Document AI**.
- Vorschläge für Titel, Schlagworte, Korrespondent, Erstelldatum und **eigene Felder** (Modi Append, Update oder
  Replace).
- **Dokumente verknüpfen:** füllt ein Feld *Document Link*, wenn ein Dokument die Bezugsnummer eines anderen zitiert.
- **Prüfoberfläche** und **Ad-hoc-Analyse ausgewählter Dokumente mit eigenem Prompt**; Prompts in der Web-Oberfläche.
- **Auslöser** sind Schlagworte in Paperless-ngx: `paperless-gpt` (manuell mit Prüfung), `paperless-gpt-auto`,
  `paperless-gpt-ocr-auto`.
- **Datenschutz:** Web-Oberfläche und `/api/*` **ohne eigene Anmeldung** (Proxy oder VPN empfohlen).
  `OPENROUTER_ENFORCE_ZDR` beschränkt OpenRouter auf Anbieter, die nichts speichern (Zero Data Retention).
- Getestet mit ngx 2.20.x und 3.0.0-beta. Die neueste Versionsnummer habe ich nicht ermittelt.

## A4. Weitere

- **Paperless-ngx 3.x, eigene KI** (https://docs.paperless-ngx.com/ai/):
  - Knopf *Suggest* für Titel, Schlagworte, Korrespondent, Typ, Speicherpfad und Daten, **zusammengeführt** mit den
    klassischen ML-Vorschlägen. Für Dokumente mit Posteingangs-Schlagwort automatisch.
  - **Workflow-Aktion**, die KI-Vorschläge ohne Prüfung anwendet. LLM-Index über Einbettungen (huggingface lokal,
    ollama, openai-like), Neuaufbau per Cron (täglich).
  - **Chat** über ein oder mehrere Dokumente mit Quellen. Laut einem Blog durchsucht er nur, was die Person sehen darf
    (https://wz-it.com/en/blog/paperless-ngx-ai-setup/).
  - Dokumentinhalt gilt als nicht vertrauenswürdig; private Endpunkte lassen sich sperren.
  - **Nicht sicher belegt:** dass die KI mit 3.0.0 kam (laut Blog 22.07.2026) und die Workflow-Aktion mit 3.1.0
    (https://wz-it.com/en/blog/paperless-ngx-ai-setup/, https://jacar.es/en/paperless-ngx-3-local-ai-ollama/). Im
    offiziellen Changelog habe ich nur den Teil ab 3.6.0 gelesen (https://docs.paperless-ngx.com/changelog/).
  - Lizenz von Paperless-ngx: GPL-3.0 (nicht neu geprüft) → nur Ideen.
- **paperless-aissist** (MIT, https://nyxtron.github.io/paperless-aissist/):
  - Korrespondent und Typ mit **Wahrscheinlichkeit**; unter einer Schwelle bleibt das Feld leer und das Dokument bekommt
    ein Prüf-Schlagwort.
  - Vision-OCR mit Textkorrektur, Extraktions-Prompts für eigene Felder, Modell je Aufgabe, Automations-API und MCP.
- **Archi – Paperless Scanner** (App Store, Arne Stenmanns, https://apps.apple.com/bf/app/id6762153317):
  - Paperless-ngx-Client für iPhone, iPad und Mac (OS 26+). OCR mit Apple Vision, Metadaten **auf dem Gerät** mit Apple
    Intelligence oder Gemma 4 (≈2,4 GB).
  - Scans warten offline; ab Version 2.0 auch Offline-Volltext über die Serverdokumente.
  - 3,99 USD einmalig; laut Hersteller „Data Not Collected“ (von Apple nicht geprüft).

## A5. Funktionstabelle: was Docs schon hat und was sich lohnt

Legende: **Docs?** ja / teils / nein (mit Fundstelle). Aufwand S (Tage), M (1–2 Wochen), L (mehr). ★ = Top 10.

| Funktion (Quelle) | Docs? | Lohnt? (Empfehlung) | Aufwand |
|---|---|---|---|
| KI-Vorschläge Titel/Schlagworte/Partner/Typ/Datum (alle) | **ja** (README „File“, `suggest.py`, mit Lernen und „Warum?“) | – | – |
| KI nur mit vorhandenen Schlagworten/Partnern (PAI) | **teils** (`suggest.py`: bevorzugt Vorhandenes, markiert `new`) | Schalter „nur Vorhandenes“ je Bereich ist billig | S |
| ★ **KI füllt eigene Felder** (PAI, gpt, aissist) | **nein** (Felder setzen nur Person, Workflow, E-Rechnung, Ordner/Mail) | Ja: je Feld „KI darf füllen“ plus kurze Beschreibung, Ergebnis als Vorschlag *check/found* wie bei den anderen | M |
| ★ **Prompt-Regeln / Hinweise an die KI je Gruppe** (PAI) | **nein** (fester System-Prompt in `suggest.py`; OCR-Prompt nur per Konfiguration) | Ja, aber schlank: „Hinweise an die KI“ je Bereich bzw. Art (Freitext, erlaubte Schlagworte, Modell) mit Probelauf an einem Dokument. Kein frei editierbarer Gesamt-Prompt, sonst geht das Lernen kaputt | M |
| Prompt-Playground / -Bibliothek (PAI) | nein | Nur als Probelauf im vorigen Punkt; eine eigene Bibliothek lohnt nicht | – |
| ★ **Fragen an ein Dokument / an eine Auswahl, mit Rückfragen** (PAI, ngx, gpt „ad hoc“) | **nein** (`questions.py`: eine Frage, ganzes Archiv, ohne Verlauf) | Ja: *Fragen* auf der Dokumentseite und für markierte Dokumente, Verlauf in der Sitzung; dieselben Rechte und Quellen wie bei `ask` | M |
| ★ **Suchbegriffe erweitern** (Synonyme, Übersetzungen) und **„wie viele“-Fragen** (PAI) | **teils** (hybrid Wort + semantisch: `semantic.fuse`) | Ja: optionaler KI-Schritt vor der Suche; Zählfragen über die vorhandenen Filter beantworten statt raten | S–M |
| Eigenes Modell für Chat und Verarbeitung (PAI 4.12) | **ja** (Dienst je Aufgabe, README „AI“) | – | – |
| Lokale CPU-Einbettung ohne GPU (PAI: e5-small) | **teils** (Profil `ai`: Qwen3-Embedding; Desktop „Nur dieser Rechner“ ohne Modelle) | Vielleicht: kleines Einbettungsmodell für den Desktop-Modus; Lizenz der Gewichte und Laufzeit zuerst prüfen | M |
| ★ **Fristen und Termine per KI erkennen**, auch für alte Dokumente; iCal (PAI) | **teils** (Fälligkeit, Erinnerungen, `.ics`-Feed `/calendar/{token}.ics`, Frist beim Antworten) | Ja: Kündigungs-, Widerspruchs- und Ablauffristen sowie Termine als **Erinnerungsvorschlag** (Person bestätigt); Nachlauf für alte Dokumente; der Feed ist schon da | M |
| Vision-/LLM-OCR (PAI, gpt) | **ja** (OvisOCR2, jeder Vision-Dienst, Abo-Agent) | – | – |
| Durchsuchbares PDF (PAI, gpt) | **ja** (`working.pdf`, Export `archive/`, Original bleibt bitgleich) | – | – |
| OCR-Anbieter Google Document AI / Azure / Docling (gpt) | nein | Eher nein: Cloud-OCR passt schlecht zum Datenschutz; Docling (MIT) könnte als eigener Container später interessant sein | M |
| OCR wiederholen bei Rate-Limit/OOM; OCR und KI teilen sich ein Modell (PAI) | unbekannt | Prüfen: kleine Robustheitsaufgabe, vor allem für den Abo-Agenten und llama.cpp | S |
| ★ **Verknüpfen über Bezugsnummern** (Mahnung ↔ Rechnung, Antwort ↔ Brief) (gpt) | **teils** (Verweisfeld auf ein Dokument, Antwort-Verknüpfung, Rechnungsnummer erkannt) | Ja: zitiert ein Dokument eine bekannte Rechnungs-, Vertrags- oder Aktennummer, wird ein Link vorgeschlagen; ohne KI per Regel möglich | M |
| Wahrscheinlichkeit + Prüf-Schlagwort (aissist) | **ja**, sinngemäß (*check/found*, Stapel als Prüfung) | – | – |
| KI-Vorschläge automatisch anwenden (ngx-Workflow-Aktion) | teils (Workflows; Ablegen macht die Person) | Nein: widerspricht dem Stapelprinzip; höchstens „sichere Vorschläge übernehmen“ als Workflow-Aktion | S |
| Verlauf mit Rückgängig (PAI) | **ja** (Historie, Undo, Batch-Undo) | – | – |
| ★ **Zu Paperless-ngx kompatible Upload-Route** `post_document` (PAI) | **nein** | Ja, billig: Scanner-Apps und Kurzbefehle für Paperless laden direkt in Docs; Gerätetoken oder Einwurf-Link als Schlüssel | S |
| ★ **Zu Paperless-ngx kompatible Lese- und Schreib-API für Apps** (PAI `/ngx`) | **nein** | Ja, mittelfristig: Docs bekäme sofort native iOS- und Android-Apps (Swift Paperless, Paperless Mobile …). Lückt die offene iPhone-Frage in `ideas.md`. Nur nach der öffentlichen API-Doku nachbauen, keinen ngx-Code; Teilmenge wie bei PAI | L |
| ★ **WebDAV-Einwurf** `/dav/inbox/` (PAI) | **nein** (Docs ist nur WebDAV-*Client* für Quellen und Sicherung) | Ja: Scanner, die nur WebDAV können, iOS-Apps; zugleich Stufe 0 von Teil B | S–M |
| Überwachter Ordner: `.error.txt` neben abgelehnten Dateien (PAI) | **teils** (*Docs-abgelehnt*) | Ja, Kleinigkeit: Grund als Textdatei daneben | S |
| ★ **Desktop: mehrere Ordner je Profil, Ausschlussmuster, Dateien liegen lassen, Prüfsumme vorab, geänderte Datei → Version** (PAI Desktop) | **teils** (ein Ordner je Profil, verschiebt nach *Gesendet*) | Ja: der größte praktische Gewinn am Desktop, passt zum vorhandenen Code | M |
| Desktop: Client-Zertifikat (mTLS), Proxy-Header (PAI Desktop) | **nein** (mTLS als offene Idee in `ideas.md`) | Ja, zusammen mit der mTLS-Idee am Server | M |
| Lesbarer Ordnerbaum (PAI Hardlinks) | **ja** (Exportordner `DOCS_EXPORT_DIR` mit Muster, `index.html`, `export_mirror.py`) | Siehe Teil B: fehlt *je Person* und am Desktop | – |
| Freigabelinks mit Ablauf und Zählung (PAI) | **nein** | Offen: nützlich (Steuerberater), aber ein Rechte- und Datenschutzthema → Kristian fragen | M |
| Suchsyntax `tag:` `from:` `created:` (PAI) | **teils** (Wörter, Phrasen, Präfix; Filter in der Oberfläche; ASN-Suche) | Ja, klein: einige Präfixe auf die vorhandenen Filter abbilden, hilft auch Agenten. Mit der Suchbegriff-Erweiterung oben gezählt | S |
| Doppelte Partner/Typen zusammenführen (PAI) | **teils** (Schlagworte zusammenführen ja; Partner nicht geprüft) | Prüfen, ggf. ergänzen | S |
| Versionen mit Textvergleich (PAI) | **teils** (Versionen ja, Vergleich nein) | Nett, aber nicht dringend | S |
| Workflow-Canvas mit HTTP und Code (PAI 4.12) | **nein** (Werkzeugkasten-Workflows) | Nein: Angriffsfläche (Code, HTTP ins Netz) und Komplexität; das ERP und MCP decken das ab | – |
| MCP mit Rechten je Schlüssel, Rate-Limit (PAI) | **teils** (MCP mit den Rechten der Person, KI-Token, Agent-Token) | Rate-Limit je Token prüfen | S |
| OpenRouter nur mit Zero Data Retention (gpt) | **nein** | Ja, klein: Schalter für OpenRouter | S |
| KI auf dem Telefon / offline (Archi) | nein | Später mit nativen Apps; die kompatible API (oben) wäre der schnellere Weg | – |

### Top 10 (Reihenfolge = Empfehlung)

1. **Desktop: mehrere Ordner, Ausschlussmuster, Dateien liegen lassen, Prüfsumme vorab, geänderte Datei → Version** (M)
2. **Fragen an ein Dokument oder eine Auswahl, mit Rückfragen** (M)
3. **KI füllt eigene Felder** (M)
4. **Fristen und Termine erkennen → Erinnerungsvorschläge**, Nachlauf für alte Dokumente (M)
5. **Zu Paperless-ngx kompatible Upload-Route `post_document`** (S)
6. **WebDAV-Einwurf** (S–M; Grundstein für Teil B)
7. **Hinweise an die KI je Bereich bzw. Art mit Probelauf** (Prompt-Regeln light) (M)
8. **Verknüpfen über Bezugsnummern** (M)
9. **Suchbegriffe erweitern, Zählfragen, Suchpräfixe** (S–M)
10. **Zu Paperless-ngx kompatible API für die mobilen Apps** (L)

Außerhalb der Top 10, aber billig: `.error.txt`, OpenRouter-ZDR, „nur Vorhandenes“, OCR-Robustheit. Zu entscheiden
von Kristian: Freigabelinks.

---

# Teil B – Archiv als Ordner am Desktop (Windows zuerst)

## B0. Ausgangslage in Docs

- **Exportordner auf dem Server** (`DOCS_EXPORT_DIR`, Administration › Sicherung): Originale nach Muster
  (`{space}/{year}/{date}_{title}`, auch `{correspondent}`, `{type}`, `{asn}`), `index.html`, `index.csv`, optional
  durchsuchbare PDFs, inkrementell (README „Backup, integrity, restore“). Er ist aber **ein Baum für die ganze
  Installation**, wird von Admins verwaltet und kennt **keine Rechte je Person**.
- **Desktop-App:** Der Gerätetoken darf **nur hochladen**, in den eigenen Bereich (`/api/v1/device/*`; `devices.py`:
  „everything else answers 403 device_scope“). Für jede Ordneransicht am Desktop braucht es also einen **neuen,
  ausdrücklich erteilten Lese-Umfang** (Grundregel: Rechte wie die Person, widerrufbar, sichtbar unter Einstellungen ›
  Desktop-App).
- **Modell:** Ein Dokument kann viele Schlagworte haben → **virtuelle Ordner**, dieselbe Datei an mehreren Stellen.
  Originale bleiben bitgleich, also **schreibt ein Ordner nie in ein Original**.

## B1. Optionen

### a) WebDAV-Server in Docs + Windows „Netzlaufwerk verbinden“

**Windows-Grenzen** (WebClient-Dienst, Registry `HKLM\SYSTEM\CurrentControlSet\Services\WebClient\Parameters`,
https://learn.microsoft.com/en-us/archive/blogs/robert_mcmurray/webdav-redirector-registry-settings):

| Wert | Standard | Bedeutung |
|---|---|---|
| `FileSizeLimitInBytes` | 50.000.000 (50 MB) | größere Dateien scheitern; anheben nur per Registry und Neustart des Dienstes |
| `BasicAuthLevel` | 1 | Basic-Auth **nur über HTTPS** (0 = aus, 2 = auch HTTP) |
| `FileAttributesLimitInBytes` | 1 MB | Größe aller Eigenschaften einer Sammlung (große Ordner!) |
| `SendReceiveTimeoutInSec` / `InternetServerTimeoutInSec` | 60 / 30 | Zeitgrenzen |
| `SupportLocking` | 1 | Sperren (Office) |

Diese Tabelle stammt aus einem Microsoft-Blog von 2008 (Vista/Server 2008). Dass die Werte unter Windows 11 noch
gelten, habe ich nicht selbst geprüft. Eine Siemens-Notiz nennt abweichend 5.000.000 als Standard (siehe
Suchergebnisse in der Quellenliste).

**Wichtig:** Microsoft führt den **„Webclient (WebDAV) Service“ seit November 2023 als abgekündigt**: „The Webclient
(WebDAV) service is deprecated. The Webclient service isn't started by default in Windows.“
(https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features). Er funktioniert noch, wird aber nicht
weiterentwickelt und kann in einem künftigen Update entfallen.

- **Weitere Erfahrungswerte (nicht belegt):** langsame PROPFIND bei großen Ordnern, keine Vorschaubilder ohne Laden,
  Office will LOCK.
- **macOS Finder** nimmt WebDAV-Adressen in „Mit Server verbinden“ an (`http://DNSname/pathname`,
  https://support.apple.com/guide/mac-help/servers-and-shared-computers-you-can-connect-to-mchlp3015/mac).
- **Linux:** GNOME Files mit `dav://` und „Secure WebDAV“ (https://help.gnome.org/users/gnome-help/stable/nautilus-connect.html.en);
  davfs2 ist ein eigenes Programm des Nutzers (Lizenz für Docs unerheblich, nicht geprüft).
- **Bibliothek: WsgiDAV**, **MIT**, Version 4.4.1 vom 16.11.2026, Python 3.8–3.13 laut PyPI
  (https://pypi.org/pypi/WsgiDAV/json, https://github.com/mar10/wsgidav).
  - Eigene Provider über `DAVProvider`, `DAVCollection`, `DAVNonCollection`, `is_readonly`, LockManager
    (https://wsgidav.readthedocs.io/en/latest/user_guide_custom_providers.html).
  - Das Beispiel `virtual_dav_provider.py` passt fast genau zu Docs: **dieselbe Ressource unter `by_tag/cool/` und
    `by_tag/hot/`, eine davon der „real-path“**. Ein **DELETE in `by_tag/cool/…` entfernt nur das Schlagwort**.
    Virtuelle Sammlungen lassen sich nicht sperren. Es ist ausdrücklich Beispielcode „not intended for production use“
    (https://raw.githubusercontent.com/mar10/wsgidav/master/wsgidav/samples/virtual_dav_provider.py).
  - WsgiDAV ist WSGI, Docs ist FastAPI (ASGI). Möglich ist es als eigener Unterpfad per WSGI-Adapter oder als eigener
    Prozess. Ob das gut mit FastAPI läuft, habe ich nicht geprüft.
- **Alternative: eigener kleiner DAV-Teil in FastAPI**: OPTIONS, PROPFIND (Tiefe 0/1), GET/HEAD, PUT nur in *Eingang*,
  LOCK/UNLOCK als Schein-Sperre für Explorer und Office. Das bleibt überschaubar, wenn fast alles nur gelesen wird,
  und es fällt keine Abhängigkeit an.

### b) Windows Cloud Files API (Platzhalter wie OneDrive)

Quelle: https://learn.microsoft.com/en-us/windows/win32/cfapi/build-a-cloud-file-sync-engine

- **Ab Windows 10 1709.** Im Kern arbeitet der systemeigene Minifilter `cldflt.sys`; **es braucht keinen eigenen
  Treiber**. **Nur auf NTFS.**
- Platzhalter belegen etwa 1 KB und laden beim Öffnen nach. Drei Zustände: Platzhalter, voll, angeheftet
  („immer behalten“). **Statussymbole, Fortschritt, Eintrag im Navigationsbereich, Kontextmenü** kommen vom System; dazu
  Vorschaubilder und eigene Zustandssymbole. Ab Windows 11 21H2 ein Teilen-Handler, ab 24H2 auf Copilot+-PCs eine
  Such-Erweiterung.
- Lädt eine App im Hintergrund nach, erscheint eine Meldung; die Person kann Apps unter „Automatische Dateidownloads“
  sperren.
- Microsofts Doku nennt die **Desktop Bridge (Paket-Identität) als „implementation requirement“**. In einem
  Microsoft-Q&A-Thread heißt es dagegen: **`CfRegisterSyncRoot` (Win32) geht ohne Paket**, das WinRT-`Register`
  braucht vermutlich eins (https://learn.microsoft.com/en-us/answers/questions/2288103/cloud-file-api-faq).
  **Nicht verifiziert**, ob die unverpackte NSIS-Installation von Docs alle Shell-Teile (Navigationsbereich, Symbole)
  bekommt. Das muss ein Prototyp klären.
- **Löschen und Umbenennen:** Es kommen Benachrichtigungen (`NOTIFY_FILE_DELETE` / `NOTIFY_FILE_RENAME`), aber keine
  für neu angelegte oder geänderte Dateien; dafür braucht es `ReadDirectoryChangesW`. Ein Löschen kann mehrere Rückrufe
  auslösen (Papierkorb, Unterelemente) → idempotent behandeln. Keine einstellbare Zeitgrenze, Fehler nach etwa einer
  Minute bei `FETCH_PLACEHOLDERS` (gleiche Q&A-Quelle). Virenscanner können Platzhalter nachladen lassen (laut Thread
  nicht ausdrücklich behandelt).
- **Beispiel:** CloudMirror (C++, „not intended to be used as production code“), https://github.com/Microsoft/Windows-classic-samples/tree/master/Samples/CloudMirror.
- **Rust:**
  - `cloud-filter` 0.1.0, **MIT**, Fork von `wincs`; „Experimental and under active development“, nicht
    produktionsreif. Zwei Windows-Fehler sind dokumentiert: Platzhalter im Stapel anlegen kann Metadaten beschädigen;
    Löschen gefüllter Ordner lässt leere Ordnerbäume zurück. Mit Cloud-Mirror-Beispiel inklusive `--readonly`
    (https://github.com/ho-229/cloud-filter-rs; crates.io: Lizenz MIT, aktualisiert 2026-11-26).
  - `wincs` 0.1.1, Apache-2.0 (crates.io).
  - Direkt über das Crate `windows` (MIT OR Apache-2.0, https://github.com/microsoft/windows-rs).

### c) macOS File Provider, Linux FUSE

- **macOS:** `NSFileProviderReplicatedExtension` ab **macOS 11**
  (https://developer.apple.com/tutorials/data/documentation/fileprovider/nsfileproviderreplicatedextension.json,
  „A File Provider extension in which the system replicates the contents on disk“).
  - Es ist eine **App-Extension**; nach allgemeinem Kenntnisstand braucht sie Signatur, Sandbox und App Group (auf der
    Apple-Seite selbst nicht nachgelesen).
  - Docs hat noch **kein Apple-Entwicklerkonto** (`ideas.md`: „Signierte Installer … offen“). Ob Tauri eine
    Swift-Extension sauber mitbündelt, **habe ich nicht geprüft**. → später.
- **Linux:** `fuser` 0.23.0, **MIT**, linkt libfuse nicht, braucht aber den FUSE-Treiber des Kernels und
  `fusermount3`. Unter macOS nur über macFUSE (https://github.com/cberner/fuser). Ein nur lesbares FUSE-Dateisystem
  wäre machbar (M), lohnt aber nur, wenn Linux-Desktops gefragt sind.

### d) WinFsp / Dokany

- **WinFsp:** GPLv3 „with a special exception for Free/Libre and Open Source Software“, kommerzielle Lizenz auf Anfrage,
  eigener Kerneltreiber (https://github.com/winfsp/winfsp). Den genauen Wortlaut der Ausnahme habe ich nicht gelesen.
- **Dokany:** Treiber, `dokan3.dll`, FUSE-Wrapper und Installer unter **LGPL**; nur `dokanctl`, die Beispiele und Tests
  unter MIT (https://github.com/dokan-dev/dokany).
- **Folge für Docs:** Beides würde in die App gelinkt bzw. mit ihr ausgeliefert → **nach der Lizenzregel nicht
  zulässig** (GPL/LGPL nur als eigener Prozess). Erlaubt bleibt nur, in der Hilfe zu beschreiben, wie jemand selbst
  WinFsp und z. B. `rclone mount` gegen den WebDAV-Server von Docs einrichtet: ein eigenes Programm, nicht von Docs
  ausgeliefert. Dass rclone dafür WinFsp nutzt, ist bekannt, hier aber nicht neu belegt.

### e) Einfacher Weg: einseitiger Spiegel durch die Desktop-App

- Die Desktop-App lädt die Dokumente, die die Person lesen darf, als **nur lesbare Kopien** in einen lokalen Ordner
  (z. B. `Dokumente\Docs-Archiv\`), angeordnet nach einem Muster oder nach gespeicherten Ansichten. Sie hält den Ordner
  über eine Änderungsliste („seit Stand X“) aktuell und entfernt nur ihre eigenen Dateien (wie `export_mirror.py` auf
  dem Server).
- **Vorteile:** jedes Betriebssystem, offline, Explorer-Suche, Vorschau, Outlook-Anhang, schnell; keine Shell-Technik.
- **Nachteile:** Speicherplatz (Mehrfach-Schlagworte → Kopien; unter NTFS ginge ein Hardlink je weiterer Fundstelle,
  wie bei Paperless-AI, das ich aber nicht geprüft habe); Änderungen im Ordner gehen nicht zurück.
- Als Vorbild gibt es den Ordnerbaum aus Hardlinks in Paperless-AI (A1) und den Exportordner von Docs.

## B2. Bewertung

| Kriterium | Spiegel (e) | WebDAV (a) | Cloud Files (b) | File Provider (c) | FUSE (c) |
|---|---|---|---|---|---|
| Windows | gut | mäßig (abgekündigt, 50 MB, langsam) | sehr gut (wie OneDrive) | – | – |
| macOS / Linux | gut | gut | – | sehr gut | gut |
| offline | ja | nein | angeheftete Dateien ja | ja (repliziert) | nein |
| Speicher | voll | keiner | nur geöffnete | nur geöffnete | keiner |
| Lizenz | – | WsgiDAV MIT oder eigener Code | `cloud-filter` MIT / `windows` MIT/Apache | Apple-SDK | `fuser` MIT |
| Aufwand | M | M | L | L (+ Entwicklerkonto) | M |
| Risiko | gering | Windows-Zukunft, Auth | Shell-Eigenheiten, Paket-Identität, experimentelles Crate | Signatur | gering |

## B3. Empfehlung für Docs (Windows zuerst)

**Grundsätze für alle Stufen**
- **Nur lesen**, außer im Ordner **„Eingang“**: Ablegen dort = hochladen wie heute (Stapel, Lernen). Originale werden
  nie überschrieben. „Speichern“ einer geöffneten Datei wird abgelehnt oder als **neue Version** angeboten (nicht
  still).
- **Virtuelle Ordner:** `Ansichten/<Ansicht>/`, `Schlagworte/<Baum>/` (der Schlagwort-Baum wird zu Unterordnern),
  `Partner/`, `Arten/`, `Jahre/<JJJJ>/`, `Bereiche/<Bereich>/`, `Eingang/`. Dateiname nach Muster
  `{date}_{title}.{ext}` mit `(2)` bei Gleichnamigen; die Dokument-ID steckt in den Eigenschaften (DAV-Property bzw.
  Platzhalter-Identität), nicht im Namen.
- **Löschen, Verschieben, Umbenennen im Explorer:** zuerst **abgelehnt**, mit verständlicher Meldung. Später nur mit
  Einverständnis und vorsichtig zuordnen (wie im WsgiDAV-Beispiel): Löschen in `Schlagworte/X/` = Schlagwort X
  entfernen; Verschieben von `Eingang` nach `Schlagworte/X/` = taggen. **Nie** ein Dokument löschen. Alles über die
  normalen Befehle, mit Historie und Rückgängig. Agenten-Regeln greifen hier nicht, weil es Personen sind.
- **Rechte:** genau `auth.readable()` der Person; ERP-Dokumente nur, wenn das ERP es erlaubt (wie bei `ask`). Der
  Desktop bekommt einen **eigenen Lese-Umfang am Gerätetoken** (opt-in beim Koppeln, getrennt widerrufbar,
  „Gerät X darf lesen“ unter Einstellungen › Desktop-App, Historie: „gelesen über Gerät X“). Der heutige Token, der
  nur hochladen darf, bleibt unverändert.

**Stufe 1 – Spiegel in der Desktop-App (M, ca. 1–2 Wochen)**
- Neuer Gerätebefehl, z. B. `device/list_changes` (ID, Version, Prüfsumme, Pfade nach Muster) plus Datei-Download für
  den Lese-Umfang.
- Die App spiegelt nach Wahl *alles* / *bestimmte Ansichten* / *bestimmte Bereiche*; Dateien schreibgeschützt; Hinweis
  „Kopie aus Docs – Änderungen hier gehen nicht zurück“; `Eingang/` = der vorhandene überwachte Ordner.
- Mehrere Fundstellen unter NTFS als Hardlink, sonst als Kopie (kann man abschalten: „nur ein Hauptbaum“).
- Läuft unter Windows, macOS und Linux gleich, Grundlage für alles Weitere (Änderungsliste, Rechte, Benennung).

**Stufe 2 – WebDAV in Docs, fast nur lesend (M)**
- `/dav/` mit denselben virtuellen Ordnern und `Eingang/` (deckt Top-10 Nr. 6 ab).
- Anmeldung mit einem **App-Passwort** je Person (Basic nur über HTTPS; hinter Authelia wie `/api/v1/device/*`
  freigegeben, aber nur mit diesem Passwort).
- Zuerst ein eigener kleiner DAV-Teil in FastAPI; WsgiDAV (MIT) als Alternative, falls LOCK/PROPPATCH-Feinheiten
  ausufern.
- Zielgruppe: macOS Finder, GNOME, iOS/Android-Datei-Apps, `rclone`, Scanner. Windows-Netzlaufwerk **dokumentiert,
  aber nicht als Hauptweg** (Abkündigung, 50-MB-Grenze).

**Stufe 3 – Windows Cloud Files Provider in der Tauri-App (L, mehrere Wochen)**
- Erst nach Stufe 1, mit derselben Änderungsliste.
- Sync-Root „Docs“ im Navigationsbereich; Platzhalter für die virtuellen Ordner; `FETCH_DATA` lädt über den
  Lese-Umfang; Richtlinie „nur lesen“, zuerst Löschen und Umbenennen ablehnen; „Immer auf diesem Gerät behalten“ für
  offline.
- Vorher ein **zweitägiger Prototyp** mit `cloud-filter` (MIT) oder direkt mit `windows`-rs, der klärt:
  - Geht die unverpackte Registrierung mit allen Shell-Teilen?
  - Wie verhalten sich Virenscanner?
  - Wie schnell sind 50.000 Platzhalter?
  - Was passiert bei Absturz und Deinstallation (CloudMirror warnt vor einer hängenden Registrierung)?
- Fällt der Prototyp durch, bleibt Stufe 1 der Windows-Weg.

**Später / bei Bedarf:** macOS File Provider (mit Apple-Entwicklerkonto, zusammen mit signierten Installern), Linux
FUSE (`fuser`, MIT). WinFsp und Dokany nicht ausliefern.

**Risiken:** Speicherbedarf beim Spiegel; Verwirrung, wenn dieselbe Datei an mehreren Stellen liegt; ein Lese-Token auf
dem Desktop vergrößert die Folgen eines Diebstahls (deshalb opt-in, widerrufbar, nach einem Jahr ohne Nutzung
ungültig wie heute); der WebClient kann entfallen; das Cloud-Files-Crate ist experimentell; Fehler im Explorer fallen
auf Docs zurück („Docs hat meinen Explorer kaputt gemacht“).

**Passt zum Docs-Modell:** Nur lesen schützt die bitgleichen Originale; virtuelle Ordner spiegeln Schlagworte,
Ansichten und Bereiche ohne Mappen (`ideas.md`: „Keine Mappen“); alles Schreibende läuft über die vorhandenen Befehle
mit Rechten, Historie und Rückgängig.

---

## Nicht verifiziert / offen

- Ob Paperless-ngx die KI mit 3.0.0 und die Workflow-Aktion mit 3.1.0 bekam (nur Blogs; Changelog nur teilweise
  gelesen).
- Die neueste Version von paperless-gpt.
- Ob `FileSizeLimitInBytes` und `BasicAuthLevel` unter Windows 11 noch dieselben Standardwerte haben (Quelle von 2008;
  eine Siemens-Notiz nennt 5 MB).
- Ob eine **unverpackte** Tauri-App unter Windows alle Cloud-Files-Shell-Teile bekommt (Paket-Identität) → Prototyp.
- Signatur, Sandbox und App Group für den macOS File Provider (Apple-Seite nicht gerendert, nur die Metadaten
  „ab macOS 11“ geprüft); Tauri plus Swift-Extension.
- Der genaue Wortlaut der FLOSS-Ausnahme von WinFsp; die Lizenz von davfs2.
- Wie Paperless-AI die Rechte beim „Ask your archive“ behandelt (Seite schweigt dazu).
- Der Inhalt von `PRIVACY_POLICY.md` bei Paperless-AI.
- Ob Docs doppelte Korrespondenten zusammenführen kann und ob MCP Rate-Limits je Token hat (nicht im Code
  nachgesehen).

## Quellen

- Paperless-AI: https://github.com/clusterzx/paperless-ai · https://raw.githubusercontent.com/clusterzx/paperless-ai/main/README.md · https://raw.githubusercontent.com/clusterzx/paperless-ai/main/LICENSE · https://github.com/clusterzx/paperless-ai/releases · https://clusterzx.github.io/paperless-ai · Guides: prompt-rules.md, mobile-apps.md, intake.md, calendar.md, ask-your-archive.md, built-in-archive.md unter https://raw.githubusercontent.com/clusterzx/paperless-ai/main/docs/guide/
- Paperless-AI Desktop: https://github.com/xXRoxXeRXx/paperless-ai-desktop · https://github.com/xXRoxXeRXx/paperless-ai-desktop/releases
- Weitere Clients: https://nfons.github.io/Paperless-Scanner/ · https://github.com/thomasbrueggemann/paperless-desktop · https://apps.apple.com/bf/app/id6762153317
- paperless-gpt: https://github.com/icereed/paperless-gpt
- paperless-aissist: https://nyxtron.github.io/paperless-aissist/
- Paperless-ngx KI: https://docs.paperless-ngx.com/ai/ · https://docs.paperless-ngx.com/changelog/ · https://wz-it.com/en/blog/paperless-ngx-ai-setup/ · https://jacar.es/en/paperless-ngx-3-local-ai-ollama/
- WebDAV Windows: https://learn.microsoft.com/en-us/archive/blogs/robert_mcmurray/webdav-redirector-registry-settings · https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features · https://support.sw.siemens.com/en-US/okba/PL8003645/Solid-Edge-Edit-Links-replace-source-file-is-too-large/index.html
- WebDAV macOS/Linux: https://support.apple.com/guide/mac-help/servers-and-shared-computers-you-can-connect-to-mchlp3015/mac · https://help.gnome.org/users/gnome-help/stable/nautilus-connect.html.en
- WsgiDAV: https://github.com/mar10/wsgidav · https://pypi.org/pypi/WsgiDAV/json · https://wsgidav.readthedocs.io/en/latest/user_guide_custom_providers.html · https://raw.githubusercontent.com/mar10/wsgidav/master/wsgidav/samples/virtual_dav_provider.py
- Cloud Files API: https://learn.microsoft.com/en-us/windows/win32/cfapi/build-a-cloud-file-sync-engine · https://learn.microsoft.com/en-us/answers/questions/2288103/cloud-file-api-faq · https://github.com/Microsoft/Windows-classic-samples/tree/master/Samples/CloudMirror · https://learn.microsoft.com/en-us/windows/win32/api/cfapi/nf-cfapi-cfregistersyncroot
- Rust-Crates: https://github.com/ho-229/cloud-filter-rs · https://crates.io/crates/cloud-filter · https://crates.io/crates/wincs · https://github.com/microsoft/windows-rs · https://github.com/cberner/fuser
- macOS File Provider: https://developer.apple.com/documentation/fileprovider · https://developer.apple.com/tutorials/data/documentation/fileprovider/nsfileproviderreplicatedextension.json
- WinFsp / Dokany: https://github.com/winfsp/winfsp · https://github.com/dokan-dev/dokany
