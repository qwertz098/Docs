# IA e agente (abbonamento)

In [Impostazioni › IA](/settings/ai) scegli un servizio per ogni compito: **suggerimenti, domande, risposte alle lettere, riconoscimento del testo, ricerca semantica**.

- Locale (Compose), Ollama, Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio tuo.
- **Agente (abbonamento):** Claude Code, Codex o OpenCode con il tuo abbonamento invece di una chiave API. Installa e accedi direttamente dalle impostazioni (terminale con un link cliccabile). L'agente non ha né shell né file; con gli strumenti di Docs agisce come la persona che chiede, vede solo ciò che lei può vedere e modifica solo tramite proposte. Un abbonamento è personale.
- **Cosa può fare l'agente e cosa no:** può rispondere, leggere immagini delle pagine per il riconoscimento del testo e, con gli strumenti di Docs attivi, cercare e leggere in Docs come la persona che chiede e fare proposte. Non può eseguire comandi, leggere, scrivere o modificare file, consultare il web o cercarvi, né avviare propri sottoagenti. Claude Code lo riceve per ogni sessione; per Codex e OpenCode Docs scrive impostazioni fisse nella loro cartella home prima di ogni avvio (le modifiche lì vengono sovrascritte), tiene Codex in sola lettura e rifiuta ogni richiesta di autorizzazione che non riguardi gli strumenti di Docs. Nel container dell'agente Codex ha inoltre un file di criteri protetto che consente solo la modalità di sola lettura. Codex mostra ancora al modello il suo strumento per modificare i file, ma ogni modifica richiede un'autorizzazione, che Docs rifiuta. Dove Docs non può confermare la limitazione (una versione non verificata, uno strumento ancora offerto, un comando agente proprio), Impostazioni › IA mostra un avviso.
- **Un proprio container:** con Compose l'agente gira nel container `agent` (aggiungi il profilo `agent` a `COMPOSE_PROFILES`), senza i dati, il database e il `.env` di Docs. Docs vi avvia solo i comandi previsti (esegui, installa, accedi, esci, stato); con gli strumenti di Docs attivi, l'agente li raggiunge solo con un token di breve durata. Senza Compose (per provare, Windows) gira nel processo di Docs, accanto ai suoi dati: la pagina delle impostazioni lo indica.
- I servizi fuori dalla tua rete funzionano solo dopo che hai confermato che il contenuto dei documenti va lì.

## Strumenti di IA su questo computer (app desktop)

Il Docs proprio dell’app desktop non porta modelli di IA: si sceglie tra i fornitori esterni, un servizio proprio (un Ollama o LM Studio che fai girare tu, come *servizio proprio*) e gli agenti del tuo abbonamento – i servizi Compose lì non sono offerti.

Con l’[app desktop](/help/desktop) nella modalità *Solo questo computer*, gli strumenti di IA locali raggiungono Docs tramite MCP su `http://127.0.0.1:<porta>/mcp` con una chiave. L’app mostra indirizzo, chiave e impostazioni pronte per Claude Code (`claude mcp add …`), Claude Desktop e altri client MCP in *Questo computer › Collegare strumenti di IA*; **Rinnova token** esclude la vecchia chiave. Questa chiave vale **solo per gli strumenti di IA (MCP)**: eliminare, spostare e altre modifiche diventano proposte che confermi in Docs; non apre nient’altro di Docs (l’app ha una propria chiave per la finestra e i caricamenti). Custodiscila come una password.

Gli agenti del tuo abbonamento (Claude Code, Codex, OpenCode) in questa modalità girano dentro Docs e richiedono **Node.js** sul computer; l’app non lo include. Se manca, [Impostazioni › IA](/settings/ai) lo segnala – installalo da [nodejs.org](https://nodejs.org/).

## Tutto tramite API e MCP

Ogni funzione di Docs è raggiungibile tramite l'API (REST, `/api/v1`, descritta in `/docs`) e tramite MCP (`/mcp`), con gli stessi permessi dell'app. Gli strumenti di IA agiscono come la persona per cui lavorano; eliminare e le modifiche che riguardano permessi o altre persone restano proposte. Solo poche rotte non possono essere funzioni a sé (l'accesso con il cookie del browser, download e caricamenti di file come flusso, la porta di consegna); il README le elenca.
