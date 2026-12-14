# OpenTodo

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

Con il profilo Compose `opentodo` l’immagine ufficiale di OpenTodo gira in un proprio container accanto a Docs (README › OpenTodo › In the Compose file). Imposta `DOCS_OPENTODO_URL=http://opentodo:8080` e `DOCS_OPENTODO_PUBLIC_URL` (l’indirizzo che le persone aprono, tramite Caddy con `DOCS_TODO_SITE=on` o una propria porta nella rete di casa): l’indirizzo in Impostazioni › OpenTodo è allora fisso, ognuno inserisce solo il proprio token e il webhook verso Docs si configura da solo. Il primo account richiede il codice di configurazione da `docker compose logs opentodo`. I backup includono i dati di OpenTodo; ripristinali con `opentodo restore` mentre OpenTodo è fermo (`opentodo/README.txt` nel backup).
