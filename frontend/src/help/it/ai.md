# IA e agente (abbonamento)

In [Impostazioni › IA](/settings/ai) scegli un servizio per ogni compito: **suggerimenti, domande, riconoscimento del testo, ricerca semantica**.

- Locale (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio tuo.
- **Agente (abbonamento):** Claude Code, Codex o OpenCode con il tuo abbonamento invece di una chiave API. Installa e accedi direttamente dalle impostazioni (terminale con un link cliccabile). L'agente non ha né shell né file; con gli strumenti di Docs agisce come la persona che chiede, vede solo ciò che lei può vedere e modifica solo tramite proposte. Un abbonamento è personale.
- **Un proprio container:** con Compose l'agente gira nel container `agent` (aggiungi il profilo `agent` a `COMPOSE_PROFILES`), senza i dati, il database e il `.env` di Docs. Docs vi avvia solo i comandi previsti (esegui, installa, accedi, esci, stato); con gli strumenti di Docs attivi, l'agente li raggiunge solo con un token di breve durata. Senza Compose (per provare, Windows) gira nel processo di Docs, accanto ai suoi dati: la pagina delle impostazioni lo indica.
- I servizi fuori dalla tua rete funzionano solo dopo che hai confermato che il contenuto dei documenti va lì.
