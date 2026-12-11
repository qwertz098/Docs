# KI und Agent (Abo)

Unter [Einstellungen › KI](/settings/ai) wählst du je Aufgabe einen Dienst: **Vorschläge, Fragen, Texterkennung, semantische Suche**.

- Lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter oder eigener Dienst.
- **Agent (Abo):** Claude Code, Codex oder OpenCode mit deinem Abo statt API-Schlüssel. Installieren und anmelden direkt in den Einstellungen (Terminal mit klickbarem Link). Der Agent bekommt keine Shell und keine Dateien; mit den Werkzeugen von Docs arbeitet er als die fragende Person, sieht nur, was sie sehen darf, und ändert nur per Vorschlag. Ein Abo ist persönlich.
- **Eigener Container:** Mit Compose läuft der Agent im Container `agent` (Profil `agent` in `COMPOSE_PROFILES` aufnehmen), ohne die Daten, die Datenbank und die `.env` von Docs. Docs startet dort nur die festen Befehle (Ausführen, Installieren, Anmelden, Abmelden, Status); mit eingeschalteten Werkzeugen erreicht der Agent Docs nur mit einem kurzlebigen Token. Ohne Compose (zum Ausprobieren, Windows) läuft er im Docs-Prozess neben dessen Daten – die Einstellungsseite sagt das.
- Dienste außerhalb deines Netzes laufen erst, wenn du bestätigst, dass Dokumentinhalte dorthin gehen.
## KI-Werkzeuge auf diesem Rechner (Desktop-App)

Das eigene Docs der Desktop-App bringt keine KI-Modelle mit: Zur Wahl stehen die äußeren Anbieter, ein eigener Dienst (ein selbst betriebenes Ollama oder LM Studio, als *eigener Dienst*) und die Agenten mit deinem Abo – die Compose-Dienste werden dort nicht angeboten.

Mit der [Desktop-App](/help/desktop) in der Betriebsart *Nur dieser Rechner* erreichen lokale KI-Werkzeuge Docs über MCP unter `http://127.0.0.1:<Port>/mcp` mit einem Schlüssel. Die App zeigt Adresse, Schlüssel und fertige Einstellungen für Claude Code (`claude mcp add …`), Claude Desktop und andere MCP-Clients unter *Dieser Rechner › KI-Werkzeuge verbinden*; **Token erneuern** sperrt den alten Schlüssel aus. Der Schlüssel öffnet jedes Dokument dieses Docs – bewahre ihn wie ein Passwort auf.

Die Agenten mit deinem Abo (Claude Code, Codex, OpenCode) laufen in dieser Betriebsart in Docs und brauchen **Node.js** auf dem Rechner; die App bringt es nicht mit. Fehlt es, sagt das [Einstellungen › KI](/settings/ai) – installiere es von [nodejs.org](https://nodejs.org/).
