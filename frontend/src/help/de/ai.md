# KI und Agent (Abo)

Unter [Einstellungen › KI](/settings/ai) wählst du je Aufgabe einen Dienst: **Vorschläge, Fragen, Texterkennung, semantische Suche**.

- Lokal (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter oder eigener Dienst.
- **Agent (Abo):** Claude Code, Codex oder OpenCode mit deinem Abo statt API-Schlüssel. Installieren und anmelden direkt in den Einstellungen (Terminal mit klickbarem Link). Der Agent bekommt keine Shell und keine Dateien; mit den Werkzeugen von Docs arbeitet er als die fragende Person, sieht nur, was sie sehen darf, und ändert nur per Vorschlag. Ein Abo ist persönlich.
- **Eigener Container:** Mit Compose läuft der Agent im Container `agent` (Profil `agent` in `COMPOSE_PROFILES` aufnehmen), ohne die Daten, die Datenbank und die `.env` von Docs. Docs startet dort nur die festen Befehle (Ausführen, Installieren, Anmelden, Abmelden, Status); mit eingeschalteten Werkzeugen erreicht der Agent Docs nur mit einem kurzlebigen Token. Ohne Compose (zum Ausprobieren, Windows) läuft er im Docs-Prozess neben dessen Daten – die Einstellungsseite sagt das.
- Dienste außerhalb deines Netzes laufen erst, wenn du bestätigst, dass Dokumentinhalte dorthin gehen.
