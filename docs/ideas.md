# Ideen

Alle Ideen aus den Gesprächen mit ihrem Stand. **gebaut** = in 0.1.0, **später** = gewollt, nach dem ersten Release,
**Werkbank** = gehört in eine andere App oder den Hub, **offen** = wartet auf etwas (mit Grund), **verworfen** = mit Grund.
Stand: 2026-12-12. Entscheidungen mit Kristians Wortlaut
stehen in `decisions.md`.

## Eingang und Erfassung

| Idee | Stand | Notiz |
|---|---|---|
| Stapel als Kartenstapel, Vorschläge übernehmen, drei Knöpfe und Tasten | gebaut | Z/Strg+Z rückgängig; Wischen und Animation am 2026-12-12 entfernt |
| Angaben direkt auf der Stapelkarte bearbeiten | gebaut | |
| Telefon-Ansicht: fester Bildschirm ohne Scrollen, Seite oben, eine Zeile Angaben, eine Zeile Schlagworte, drei Knöpfe; alles Weitere im Blatt | gebaut | auch in schmalen Fenstern; ersetzt die durchscheinenden Angaben (2026-12-12) |
| Scannen mit Entzerrung, Live-Kamera, Warteschlange ohne Netz | gebaut | |
| Einwurf-Link und Einwurf-App (nur scannen und senden) | gebaut | |
| Ohne Verbindung zu Docs (VPN aus): Hinweis und Scannen über den Einwurf | gebaut | |
| Mail an `tag+tag+person@domain`, eigener Mail-Empfänger | gebaut | unbekannte Person: Absender entscheidet |
| Ordner-Quellen (Scanner-Freigabe, WebDAV, Microsoft 365: OneDrive/SharePoint über Graph) | gebaut | eigene App-Registrierung, Gerätecode-Anmeldung |
| Gemeinsamer Eingang für einen zentralen Scanner (Empfänger aus dem Anschriftfeld, lernt aus Zuordnungen) | gebaut | sicher erkannt direkt in den Bereich, unsicher wartet; Sichtbarkeit „nur Admins“ voreingestellt |
| Persönliche Einwurf-Ordner `/consume/personal/<login>/` | gebaut | Unterordner werden Schlagworte; `DOCS_CONSUME_DISPLAY` zeigt den Netzwerkpfad |
| Mail-Eingangsadresse `eingang@`, Weiterleiten mit `@name` und `#schlagwort` | gebaut | nur von bestätigten eigenen Adressen; geheime persönliche Adresse gegen gefälschte Absender |
| Outlook-Mail über Microsoft Graph (Kategorien als Schlagworte) | gebaut | je Person, wie IMAP-Postfächer |
| Kassenbons per QR-Code: Link zum digitalen Bon holen (erst nach Klick), KassenSichV-/TSE-Code auf Papierbons lokal lesen | gebaut | 2026-12-14; neue Art *Kassenbon*; ein HTML-Bon landet wie jede HTML-Datei in der Quarantäne |
| PDF hinter dem Link holen: Mails, die nur einen Link zur Rechnung enthalten (statt Anhang) | offen | Idee (2026-12-14): Abruf nur über https, mit Schutz vor Adressen im eigenen Netz, Größen- und Zeitgrenze; erst nach Klick oder automatisch nur für freigegebene Absender; gleiche Abrufregeln wie beim Kassenbon-QR |
| E-Rechnungen über Peppol empfangen (Zugangsanbieter per API) | Werkbank | Idee (2026-12-14): Eigentümer des Eingangs wäre MiniERP (Prüfung, Buchung), Docs archiviert; werkbank-einvoice liest XRechnung/ZUGFeRD. In Deutschland bleibt Mail üblich, Peppol ist nicht Pflicht |
| Rechnungen per Shop-API oder Portal-Abruf mit gespeicherten Zugangsdaten | verworfen | (2026-12-14) echte Rechnungs-APIs haben fast nur Cloud-Dienste und Amazon Business; Portal-Abruf ist Scraping, fehleranfällig, Zugangsdaten bzw. Dokumente lägen bei Dritten |
| Teilen am Telefon: Android als Teilen-Ziel | gebaut | ohne Verlust: Warteschlange auf dem Telefon (ohne Netz, ohne Anmeldung, nur unter dem eigenen Konto), alle Dateiarten, Text/Link als Notiz, kurzer Dialog (Titel, Schlagworte, Bereich); Firefox kann kein Teilen-Ziel sein |
| Einwurf-App als Teilen-Ziel (Android) | gebaut | Warteschlange der Einwurf-App; ohne Service Worker nimmt der Einwurf-Port es selbst an |
| Teilen am iPhone über einen Kurzbefehl an den Einwurf-Link | gebaut (Anleitung) | Schritt für Schritt in der Hilfe zum Selbstbauen; ohne Netz keine Warteschlange |
| Fertiger iPhone-Kurzbefehl zum Laden | offen | muss einmal auf einem iPhone nach der Anleitung gebaut und per iCloud-Link geteilt werden; Kristian hat kein iPhone (erinnern) |
| „Öffnen mit › Docs“ im Explorer (installierte Web-App) | gebaut | Chrome/Edge |
| Import aus Paperless-ngx (Export, ZIP, API) und Papra (Datenordner, API) | gebaut | |
| Desktop-App mit Tauri: Scanner, beobachteter Ordner, „Senden an“, Infobereich | gebaut | zwei Betriebsarten (Server mit Geräte-Schlüssel / nur dieser Rechner mit eigenem Docs), Profile je Person; Scanner WIA, Linux/macOS über `scanimage` |
| Laufwerk der Desktop-App: Datei öffnen, ändern, speichern – wird in Docs eine neue Version, das Original bleibt | vorgemerkt | 2026-12-28; erst wenn das Laufwerk unter Windows gelaufen ist; heute nur lesen |
| Mehrere Server: „Senden an“ und Scanner fragen, an welchen Server, der zuletzt genutzte vorgeschlagen | vorgemerkt | 2026-12-28; heute geht es an ein fest gewähltes Profil |
| Mehrere Server: eine Suche über alle Profile der Desktop-App | vorgemerkt | 2026-12-28; heute hat jeder Server sein eigenes Fenster |
| TWAIN in der Desktop-App | verworfen | das einzige Paket bringt LGPL-DLLs mit; WIA deckt dieselben Geräte ab |
| Signierte Installer der Desktop-App (Windows, macOS) | offen | braucht ein Code-Signing-Zertifikat und ein Apple-Entwicklerkonto (Plätze im Workflow beschrieben); bis dahin unsigniert |
| Native Apps für Android und iPhone (Teilen-Ziel auch auf dem iPhone und in Firefox, Kamera-Scan nativ, Hintergrund-Upload) | später | ausdrücklich nach dem ersten Release; bis dahin PWA, Einwurf-App und iPhone-Kurzbefehl |
| Vermieter-App (Mieter, Mieten, Nebenkostenabrechnung) auf Basis der Objekte in Docs, wie das ERP über die Schnittstelle | Werkbank | Docs bleibt einfach (Objekte bündeln, Kosten grob), die Fach-App macht mehr |
| Eine Desktop-App als Client für die ganze 2K Werkbank (ohne Browser, Umschalter zwischen den Programmen, lokale Extras wie überwachter Ordner) | Werkbank | eigenständiger Desktop-Client der Werkbank (geplante gemeinsame Desktop-Hülle in `IDEE.md`), unabhängig von Docs; hier nur als Idee weitergegeben |

## Ordnung und Finden

| Idee | Stand | Notiz |
|---|---|---|
| Keine Mappen; Schlagworte mit Gruppen, Ansichten als Kacheln | gebaut | |
| Schlagwort-Hierarchie: Filter auf ein übergeordnetes Schlagwort findet die darunter, Baum in Ablage und Filterleiste | gebaut | 2026-12-14; „Nur die gewählten Schlagworte“ unter *Weitere Filter*; höchstens 5 Ebenen; Abläufe und Ablageregeln prüfen genau das Schlagwort |
| Fragen oben in der Suche, Antwort mit Quellen | gebaut | |
| Steuer-Ansichten letztes und dieses Jahr | gebaut | |
| Papier-Originale nach ASN, Kartons, Etiketten, Vernichtungsdatum | gebaut | |
| Große Ansicht in der App, Ziehen auf den Desktop | gebaut | Ziehen nur Chrome/Edge |
| Verträge & Konten mit Werteverlauf, Kontoauszug-Import, CSV-Zuordnung, Zahlungsabgleich, SEPA-Überweisungen | Werkbank | gehört ins ERP (2026-12-12): aus Docs entfernt, beim Update in `removed-contracts-accounts-<datum>.json` exportiert; die Banking-Arbeit wird MiniERP zur Übernahme angeboten. Docs ordnet Dokumente per Schlagwort einem Vertrag zu |
| Europäisches Banking am Dokument: IBAN aller Länder, Bankverzeichnis, Währungen, GiroCode, QR-Rechnung (CH), Steuerjahr je Land | gebaut | Empfängerprüfung light gegen die eigenen Rechnungen |
| Bankdateien als Dokumente: camt.053/052, MT940, CSV, pain.001 als Kontoauszug/Zahlungsdatei mit Konto, Zeitraum, Summe, Anzahl, als Tabelle angezeigt | gebaut | Docs bucht und gleicht nichts ab; CSV nur in den bekannten Formaten, sonst normales CSV-Dokument |
| pain.001 erzeugen und gegen die offiziellen Schemas prüfen, Test mit einer echten Bank | Werkbank | mit den Überweisungen ins ERP |
| Objekte (Immobilie, Fahrzeug, erweiterbar): Dokumente per Schlagwort bündeln, Kosten grob je Jahr und Kostenart, je m² und je 100 km, CSV | gebaut | Kostenarten je Bereich gelernt; keine Vermietung, keine Bewohner |
| Alles über Schnittstelle und MCP; Test, dass die Oberfläche nur Befehle nutzt | gebaut | Ausnahmen (Browser-Anmeldung, Datei-Streams, Einwurf-Port, statische Dateien) mit Grund in der README |
| Gelerntes einsehbar und korrigierbar (Einstellungen › Gelerntes, „Warum dieser Vorschlag?“) | gebaut | in jeder Sicherung; Lerntests mit festen Schwellen in jedem Testlauf |
| Auf ein Schreiben antworten (Entwurf mit Fragen) | gebaut | Absender, Bezüge, Bitte, Frist, Sprache aus dem Brief; Rückfragen; Entwurf in der Sprache des Briefs mit eigener Anschrift je Bereich; PDF (lateinische Schrift) oder Text für die Mail; als Antwort verknüpft abgelegt, mit Erinnerung; KI optional |
| Erinnerungen für Entitäten: Feld „An“ | gebaut | Person, Bereich (alle mit Leserecht oder nur Schreibende), Gruppe; Voreinstellung: wer sie anlegt; beim Senden ausgewertet; auch in Abläufen |
| Erinnerungen und Server-Texte in der Sprache der Person | gebaut | sonst `DOCS_LANGUAGE`; Fehlertexte nach Accept-Language (Englisch, Deutsch) |

## Betrieb und Sicherheit

| Idee | Stand | Notiz |
|---|---|---|
| Eine Compose-Datei, alles über die `.env` gesteuert; Beispiele `single`, `team-lan`, `team-full`, `exposed-caddy`, `exposed-npm` | gebaut | Tabelle aller Schalter und Profile im README |
| PostgreSQL als Profil | gebaut | Suite: gemeinsamer Server |
| Sandbox für Dateien von außen, Virenprüfung | gebaut | |
| Robustheitslauf gegen PDF-Testsammlungen (Pentest-PDFs, sample-files.com, PDF Association) | gebaut | [Plan](plans/pdf-korpus-test.md); `scripts/pdf_corpus.py`, erster Lauf 2026-12-15 (4.152 Dateien), Befunde behoben |
| Ausgefüllte Formularfelder von PDFs mitlesen (Suche findet, was eingetragen wurde) | gebaut | 2026-12-15; Original bleibt bitgleich |
| PDF-Formulare in Docs ausfüllen (Felder in der Dokumentansicht, Ergebnis als neue Version, nie über dem Original) | gebaut | 2026-12-15, Kristian: „Ausfüllen als Idee notieren“, dann „dann pdf formular“; XFA-Formulare und Unterschreiben bleiben offen |
| HTML- und Office-Dateien als PDF (Gotenberg, Profil `render`; Desktop-App „Nur dieser Rechner“ über die WebView) | gebaut | 2026-12-14; Original bleibt bitgleich, PDF maschinell erzeugt; ohne Renderer HTML weiter in die Quarantäne. HTML-Mails (Text) später |
| Caddy und Nginx Proxy Manager als Profile | gebaut | |
| VPN (WireGuard, Tailscale, Headscale) | Anleitung | richtet jeder selbst ein |
| Zweiter Faktor in Docs selbst (Passkeys, TOTP, Ersatzcodes) | verworfen | wieder entfernt: der zweite Faktor ist Aufgabe von Authelia (oder Authentik) vor der öffentlichen Seite |
| Authelia vor der App im Internet, Personen in Docs verwaltet | gebaut | ein Konto, ein Passwort: innen Login-Karte, außen Authelia mit zweitem Faktor; `DOCS_PROXY_SECRET` |
| Gruppen mit Rechten auf Bereiche | gebaut | Abgleich mit gleichnamigen Gruppen beim Anmeldedienst (`external`), Authelia bekommt die Gruppennamen |
| Anmeldung über den Hub (OIDC) | Werkbank | mit der Suite; Authentik geht heute schon über `DOCS_AUTH_PROXY=external` |
| Eigene OpenID-Anmeldung (OIDC) in Docs, abschaltbar, neben der Login-Karte | gebaut | 2026-12-23, für die Version nach 0.1.0; `DOCS_OIDC_ISSUER`: Docs spricht selbst mit dem Anmeldedienst (Pocket ID, Authentik, Firmenkonten), ohne vorgeschalteten Proxy. Personen an Aussteller und fester Benutzerkennung (`sub`) erkennen, nicht an der E-Mail-Adresse; Gruppen wie bei `external` abgleichen. Authelia mit den Personen aus Docs bleibt der empfohlene Weg für Docs allein |
| OpenTodo in der ganzen Werkbank (statt oder neben den ToDos aus Hub-Issues) | später | 2026-12-14: erst der Docs-Anschluss; Suite-Nutzung prüfen |
| Anmeldung per Client-Zertifikat (mTLS) | offen | To-do (2026-12-14): eigene kleine Docs-CA stellt je Person und Gerät ein `.p12` aus, Sperren in der Administration; Caddy prüft das Zertifikat (`client_auth`, Schalter `DOCS_MTLS=on` im Compose-Profil) und reicht die Person über den vorhandenen Weg `DOCS_AUTH_PROXY=external` weiter; Desktop über den Schlüsselbund; der Einwurf-Port bleibt ohne Zertifikat; Firefox auf Android kann nur eingeschränkt Zertifikate |
| Benutzerverzeichnis mit Web-Oberfläche (LLDAP) | später | eigener Container hinter Authelia oder Authentik, nur wenn mehr als Docs' Personenverwaltung gebraucht wird |
| Dateispeicher in S3 | später | gleiche Funktionen in `storage.py`; heute ein Ordner |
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
| Agent mit Abo (Claude Code, Codex, OpenCode) über ACP | gebaut | auch für Texterkennung und Antworten; eigener Container (Profil `agent`), eigene uid, nur Docs' MCP-Werkzeuge |
| MCP für lokale KI-Werkzeuge in der Desktop-App („nur dieser Rechner“) | gebaut | Adresse, Schlüssel und Beispiele in der App |
| Agent mit Abo in Krischan | Werkbank | |

## Oberfläche und Sprache

| Idee | Stand | Notiz |
|---|---|---|
| Sieben Sprachen, erweiterbar über Dateien | gebaut | Texterkennung: Deutsch und Englisch im Image, weitere nachladbar |
| Hilfe je Sprache mit Inhaltsverzeichnis, Bildern, Tabellen | gebaut | |
| Seitenleiste einklappbar, Symbole | gebaut | |
| Rückgängig statt Rückfrage | gebaut | |
| Tesseract-Sprachen für Französisch, Spanisch, Italienisch, Chinesisch, Japanisch | gebaut | nicht im Image: `DOCS_OCR_LANGS` oder Administration › Sprachen der Texterkennung lädt sie (tessdata_fast 4.1.0) |
