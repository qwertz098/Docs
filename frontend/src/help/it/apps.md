# App e l'ERP

Altre app della suite archiviano i loro file in Docs – soprattutto l'ERP: fatture, bolle di consegna, i documenti di articoli e progetti. L'ERP tiene un riferimento e un'anteprima, Docs conserva il file (versioni, controllo di sicurezza, testo, conservazione).

## Token di servizio

- Un'app raggiunge Docs con un proprio **token di servizio**. Agisce come l'app, non come una persona: raggiunge solo i documenti di quell'app e nessuno dei tuoi, e non può cambiare persone, impostazioni o diritti.
- Gli amministratori ne creano uno in [Impostazioni › App](/settings/apps): app (per esempio `erp`) e un'etichetta. Il token viene mostrato **una sola volta**; dallo all'app (per esempio nel `.env` dell'ERP). Docs ne conserva solo un'impronta.
- **Revoca** lo disattiva subito. Un token può anche venire dall'ambiente del server (`DOCS_APP_TOKENS`); la pagina mostra quali app ne hanno uno, mai il token. I nomi `docs` e `system` sono riservati.

## Chi vede i documenti dell'ERP

- L'ERP possiede le sue pratiche, quindi Docs non vi memorizza diritti. Quando apri un documento dell'ERP in Docs, Docs **chiede all'ERP** se puoi leggere quella pratica; senza risposta entro tre secondi la risposta è no. Se l'ERP non risponde, Docs non lo interroga di nuovo per cinque secondi. Lo spazio dell'ERP non si può condividere con persone o gruppi, nemmeno da parte degli amministratori.
- Un documento dell'ERP in Docs è **di sola lettura**: viene modificato ed eliminato nell'ERP. Workflow, modifiche a molti documenti e agenti IA non lo toccano.
- I documenti dell'ERP non sono nella tua pila né nei tuoi elenchi; li apri dall'ERP. Agenti e programmi API li trovano con il filtro di elenco `owner_app=erp`, con i tuoi diritti e solo quelli che l'ERP ti lascia leggere.
- Senza l'indirizzo dell'ERP (`DOCS_ERP_URL`) e la sua chiave (`DOCS_ERP_TOKEN`) nessuno li vede in Docs, nemmeno gli amministratori.
- Senza accesso (`DOCS_AUTH=none`) Docs non chiede mai all'ERP: i diritti di un account dell'ERP non devono passare a chiunque raggiunga Docs. Allora solo l'ERP stesso legge i suoi documenti; [Impostazioni › App](/settings/apps) lo indica.
- Un documento che l'ERP ha eliminato sparisce anche per te in Docs, anche nel cestino; solo l'ERP può riportarlo indietro.
- Le etichette, i corrispondenti e i tipi che l'ERP imposta sono dati anagrafici comuni: tutti vedono i loro nomi, anche se sono solo su documenti dell'ERP (i numeri contano solo ciò che puoi leggere). I termini riservati non vanno usati come etichette nell'ERP.

## Prima il file, poi il riferimento

- L'ERP archivia prima il file in Docs e poi la sua pratica. Quando il suo passaggio è riuscito, **conferma** il file in Docs.
- Un file che l'ERP non conferma entro 24 ore (`DOCS_ERP_BIND_HOURS`) finisce nel cestino, così non resta nulla a metà. Una conferma tardiva lo riporta indietro; un file che l'ERP ha eliminato da sé resta nel cestino.
- Le nuove versioni di un file si aggiungono allo stesso documento; le versioni precedenti restano invariate.
- I file trattenuti dal controllo vanno in [quarantena](/settings/quarantine). Gli amministratori vi vedono i file dell'ERP solo come «file dell'ERP», senza nome né riferimento, e possono scartarli ma mai rilasciarli: decide l'ERP con il suo token, con una motivazione che resta nella cronologia.
- Se il controllo di integrità trova mancante o modificato il file di un documento dell'ERP, il suo rapporto nomina solo «documento dell'ERP» con l'id e il tipo di record (per esempio `purchase_doc`), mai il titolo. Lo stesso vale quando si controlla un backup.
