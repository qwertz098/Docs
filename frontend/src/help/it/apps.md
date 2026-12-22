# App

Altre app della suite archiviano i loro file in Docs – soprattutto MiniERP (fatture, bolle di consegna, i documenti di articoli e progetti), ma anche Vereinsheim o un'app per affitti. L'app tiene un riferimento e un'anteprima, Docs conserva il file (versioni, controllo di sicurezza, testo, conservazione). Ogni app si collega allo stesso modo e resta proprietaria dei suoi record.

## Token di servizio

- Un'app raggiunge Docs con un proprio **token di servizio**. Agisce come l'app, non come una persona: raggiunge solo i documenti di quell'app e nessuno dei tuoi, e non può modificare persone, impostazioni o permessi.
- Gli amministratori ne creano uno in [Amministrazione › App](/admin/apps): app (ad esempio `erp` o `vereinsheim`) e un'etichetta. Il token viene mostrato **una sola volta**; dallo all'app (ad esempio nel suo `.env`). Docs ne conserva solo un'impronta.
- **Revoca** lo disattiva subito. Un token può anche venire dall'ambiente del server (`DOCS_APP_TOKENS`); la pagina mostra quali app ne hanno uno, mai il token. I nomi `docs` e `system` sono riservati.

## Collegare un'app

- Chi può leggere i documenti di un'app lo decide l'app. Docs glielo chiede tramite il suo **collegamento**: l'indirizzo dell'app e un token per il permesso di lettura che l'app dà per Docs. Docs manda a ogni app solo il suo token e le chiede solo dei suoi documenti.
- **L'app registra da sé il suo collegamento**, con il suo token di servizio: invia a Docs il suo indirizzo e il token (`POST /api/v1/apps/links`), e gli amministratori vengono avvisati. Così nessun amministratore di Docs può indirizzare il collegamento di un'app verso un proprio server. Il token viene salvato cifrato e non viene più mostrato; un nuovo indirizzo richiede di nuovo il token. Solo se il server imposta `DOCS_APP_LINKS_ADMIN=1` gli amministratori possono impostare collegamenti da sé in [Amministrazione › App](/admin/apps).
- Il server può impostarlo anche nel suo ambiente: `DOCS_APP_ERP_URL` e `DOCS_APP_ERP_CAN_READ_TOKEN` per l'app `erp`, allo stesso modo con il nome dell'app in maiuscolo per qualsiasi altra (`DOCS_APP_VEREINSHEIM_URL` …). Un collegamento così viene mostrato nella pagina ma si modifica solo sul server.
- **Prova** sulla scheda di un'app le chiede di un record inventato e dice se ha risposto come concordato, ha rifiutato il token o non è raggiungibile.
- **Rimuovi collegamento** smette subito di chiedere all'app: nessuno vede i suoi documenti in Docs finché il collegamento non viene reimpostato.
- Con un collegamento all'ERP, Docs è il servizio file dell'ERP: la posta arriva tramite l'ERP e Docs non scarica più le proprie caselle. Impostare un tale collegamento nella pagina chiede prima conferma e indica il numero di caselle; rimuovendolo vengono scaricate di nuovo. I collegamenti di altre app non toccano la posta di Docs.
- Persone, gruppi e accesso non vengono condivisi tramite Docs: un servizio di accesso comune (come Authentik) dà a ciascuno un account per tutte le app, e ogni app mantiene i propri permessi.

## Chi vede i documenti di un'app

- L'app possiede i suoi record, quindi Docs non vi salva permessi. Quando apri in Docs un documento di un'app, **Docs chiede all'app** se puoi leggere quel record; senza risposta entro tre secondi la risposta è no. Se l'app non risponde, Docs non le chiede di nuovo per cinque secondi – alle altre app chiede come sempre. Per il resto nessuno può condividere lo spazio di un'app con persone o gruppi, nemmeno gli amministratori; l'unica eccezione è il punto seguente.
- Un'app può permettere a Docs di concedere **la lettura tramite gruppi** (Vereinsheim lo fa, l'ERP no). Un amministratore apre allora i documenti di quell'app a un gruppo in [Amministrazione › Persone](/admin/people): i suoi membri leggono **tutti** i documenti dell'app direttamente in Docs, senza che l'app venga interpellata, e li trovano a sinistra sotto «Documenti: …». Nessuno ha questo permesso in partenza, nemmeno gli amministratori; non consente modifiche né eliminazioni. Se revocato, termina subito.
- Un documento di un'app in Docs è **di sola lettura**: viene modificato ed eliminato nell'app. Workflow, modifiche a molti documenti e agenti IA lo lasciano stare.
- I documenti delle app non sono nella tua pila né nei tuoi elenchi; li apri dall'app. Agenti e client API li trovano con il filtro elenco `owner_app` (ad esempio `owner_app=erp`) – con i tuoi permessi, e solo quelli che l'app ti lascia leggere.
- Senza collegamento (indirizzo e token) nessuno vede i documenti di un'app in Docs, nemmeno gli amministratori, se non tramite un gruppo come sopra.
- Senza accesso (`DOCS_AUTH=none`) Docs non chiede mai a un'app: i permessi di un account dell'app non devono andare a chiunque raggiunga Docs. Allora solo l'app stessa legge i suoi documenti; [Amministrazione › App](/admin/apps) lo segnala.
- Un documento che l'app ha eliminato sparisce anche per te in Docs, cestino compreso; solo l'app può recuperarlo.
- Etichette, corrispondenti e tipi che un'app imposta sono dati anagrafici comuni: tutti vedono i loro nomi, anche se sono solo su documenti dell'app (i numeri contano solo ciò che puoi leggere). I termini riservati non vanno nelle etichette di un'app.

## Prima il file, poi il riferimento

- L'app archivia prima il file in Docs e poi il suo record. Quando il suo passaggio è riuscito, **conferma** il file in Docs.
- Un file che l'app non conferma entro 24 ore (`DOCS_APP_BIND_HOURS`, uguale per tutte le app) finisce nel cestino, così non resta nulla a metà. Una conferma tardiva lo riporta indietro; un file che l'app ha eliminato da sé resta nel cestino.
- Le nuove versioni di un file si aggiungono allo stesso documento; le versioni precedenti restano invariate.
- I file trattenuti dal controllo vanno in [quarantena](/admin/quarantine). Gli amministratori vi vedono i file di un'app solo come «file dell'app» (ad esempio «file dell'ERP»), senza nome né riferimento, e possono scartarli ma mai rilasciarli: decide l'app con il suo token, con una motivazione che resta nella cronologia.
- Quando il controllo di integrità trova mancante o modificato il file di un documento di un'app, il suo rapporto nomina solo il documento dell'app (ad esempio «documento ERP») con l'id e il tipo di record (ad esempio `purchase_doc`), mai il titolo. Lo stesso vale quando si controlla un backup.
