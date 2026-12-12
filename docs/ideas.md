# Ideen

Alle Ideen aus den Gesprächen mit ihrem Stand. **gebaut** = im Prototyp, **später** = gewollt, noch nicht gebaut,
**Werkbank** = gehört in eine andere App oder den Hub, **verworfen** = mit Grund. Entscheidungen mit Kristians Wortlaut
stehen in `decisions.md`.

## Eingang und Erfassung

| Idee | Stand | Notiz |
|---|---|---|
| Stapel als Kartenstapel, Vorschläge übernehmen, Tasten und Wischen | gebaut | Z/Strg+Z rückgängig |
| Angaben direkt auf der Stapelkarte bearbeiten | gebaut | |
| Telefon-Ansicht: Dokument füllt die Karte, Angaben schweben durchscheinend darüber | gebaut | auch in schmalen Fenstern |
| Scannen mit Entzerrung, Live-Kamera, Warteschlange ohne Netz | gebaut | |
| Einwurf-Link und Einwurf-App (nur scannen und senden) | gebaut | |
| Ohne Verbindung zu Docs (VPN aus): Hinweis und Scannen über den Einwurf | gebaut | |
| Mail an `tag+tag+person@domain`, eigener Mail-Empfänger | gebaut | unbekannte Person: Absender entscheidet |
| Ordner-Quellen (Scanner-Freigabe, WebDAV, Microsoft 365: OneDrive/SharePoint über Graph) | gebaut | eigene App-Registrierung, Gerätecode-Anmeldung |
| Outlook-Mail über Microsoft Graph (Kategorien als Schlagworte) | gebaut | je Person, wie IMAP-Postfächer |
| Teilen am Telefon: Android als Teilen-Ziel | gebaut | ohne Verlust: Warteschlange auf dem Telefon (ohne Netz, ohne Anmeldung, nur unter dem eigenen Konto), alle Dateiarten, Text/Link als Notiz, kurzer Dialog (Titel, Schlagworte, Bereich); Firefox kann kein Teilen-Ziel sein |
| Einwurf-App als Teilen-Ziel (Android) | gebaut | Warteschlange der Einwurf-App; ohne Service Worker nimmt der Einwurf-Port es selbst an |
| Teilen am iPhone über einen Kurzbefehl an den Einwurf-Link | gebaut (Anleitung) | Schritt für Schritt in der Hilfe zum Selbstbauen; ohne Netz keine Warteschlange; fertiger Kurzbefehl zum Laden: **offen** – muss einmal auf einem iPhone gebaut und per iCloud-Link geteilt werden; Kristian hat kein iPhone (erinnern) |
| „Öffnen mit › Docs“ im Explorer (installierte Web-App) | gebaut | Chrome/Edge |
| Import aus Paperless-ngx (Export, ZIP, API) und Papra (Datenordner, API) | gebaut | |
| Desktop-App mit Tauri: Scanner (WIA/TWAIN), beobachteter Ordner, „Senden an“, Infobereich | gebaut | zwei Betriebsarten (Server / nur dieser Rechner), Profile je Person; Scanner nur WIA (TWAIN: kein Paket mit passender Lizenz), Linux/macOS über `scanimage`; Installer per Workflow, unsigniert |
| Native Apps für Android und iPhone (Teilen-Ziel auch auf dem iPhone und in Firefox, Kamera-Scan nativ, Hintergrund-Upload) | später | ausdrücklich nach dem ersten Release; bis dahin PWA, Einwurf-App und iPhone-Kurzbefehl |
| Eine Desktop-App als Client für die ganze 2K Werkbank (ohne Browser, Umschalter zwischen den Programmen, lokale Extras wie überwachter Ordner) | Werkbank | eigenständiger Desktop-Client der Werkbank (geplante gemeinsame Desktop-Hülle in `IDEE.md`), unabhängig von Docs; hier nur als Idee weitergegeben |

## Ordnung und Finden

| Idee | Stand | Notiz |
|---|---|---|
| Keine Mappen; Schlagworte mit Gruppen, Ansichten als Kacheln | gebaut | |
| Fragen oben in der Suche, Antwort mit Quellen | gebaut | |
| Steuer-Ansichten letztes und dieses Jahr | gebaut | |
| Papier-Originale nach ASN, Kartons, Etiketten, Vernichtungsdatum | gebaut | |
| Große Ansicht in der App, Ziehen auf den Desktop | gebaut | Ziehen nur Chrome/Edge |
| Verträge & Konten mit Werteverlauf, Kontoauszüge, Zahlungsabgleich, SEPA, GiroCode | gebaut | pain.001 gegen Schemaregeln geprüft (offizielle XSD optional); Test mit echter Bank: offen |
| Auf ein Schreiben antworten (Entwurf mit Fragen) | gebaut | Absender, Bezüge, Bitte, Frist, Sprache aus dem Brief; Rückfragen; Entwurf in der Sprache des Briefs mit eigener Anschrift je Bereich; PDF (lateinische Schrift) oder Text für die Mail; als Antwort verknüpft abgelegt, mit Erinnerung; KI optional |
| Erinnerungen für Entitäten: Feld „An“ | gebaut | Person, Bereich (alle mit Leserecht oder nur Schreibende), Gruppe; Voreinstellung: wer sie anlegt; beim Senden ausgewertet; auch in Abläufen und bei Vertragsfristen |

## Betrieb und Sicherheit

| Idee | Stand | Notiz |
|---|---|---|
| Fertige Konfigurationen `single`, `team-ocr`, `team-full` | gebaut | |
| PostgreSQL als Profil | gebaut | Suite: gemeinsamer Server |
| Sandbox für Dateien von außen, Virenprüfung | gebaut | |
| Caddy und Nginx Proxy Manager als Profile | gebaut | |
| VPN (WireGuard, Tailscale, Headscale) | Anleitung | richtet jeder selbst ein |
| Zweiter Faktor: Passkeys, TOTP, Ersatzcodes; Pflicht per `DOCS_REQUIRE_2FA` | gebaut | |
| Anmeldung über den Hub (OIDC), Authelia/Authentik | Werkbank | |
| Tunnel über Cloudflare | verworfen | bricht die Verschlüsselung auf; Dokumente bei Dritten |
| Administration als eigene Gruppe, erster Administrator aus der `.env` | gebaut | |
| Geplante Sicherungen (komplett/differenziell, rollierend, lokal/WebDAV/rclone) | gebaut | |
| Integritätsläufe vor jeder Sicherung und im eigenen Rhythmus | gebaut | |
| Wiederherstellen in der Oberfläche | gebaut | vollständiges Zurücksetzen per Kommandozeile |
| Statuszeile mit Zahlen, Speicher, Modellen | gebaut | |

## KI

| Idee | Stand | Notiz |
|---|---|---|
| KI je Aufgabe wählbar (lokal, Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter, eigener Dienst) | gebaut | |
| Agent mit Abo (Claude Code, Codex, OpenCode) über ACP | gebaut | auch für Texterkennung |
| Agent mit Abo in Krischan | Werkbank | |

## Oberfläche und Sprache

| Idee | Stand | Notiz |
|---|---|---|
| Sieben Sprachen, erweiterbar über Dateien | gebaut | Texterkennung: Deutsch und Englisch im Image, weitere nachladbar |
| Hilfe je Sprache mit Inhaltsverzeichnis, Bildern, Tabellen | gebaut | |
| Seitenleiste einklappbar, Symbole | gebaut | |
| Rückgängig statt Rückfrage | gebaut | |
| Tesseract-Sprachen für Französisch, Spanisch, Italienisch, Chinesisch, Japanisch | gebaut | nicht im Image: `DOCS_OCR_LANGS` oder Einstellungen › Verwaltung lädt sie (tessdata_fast 4.1.0) |
