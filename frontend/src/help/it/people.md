# Persone, spazi, amministrazione

Ogni persona ha uno **spazio personale**; le **entità** (famiglia, azienda) hanno dei membri. Ogni spazio può essere condiviso in lettura o in scrittura, e ogni documento appartiene a un solo spazio. Impostazioni: [Generale](/settings).

## Accesso

- **Senza accesso** (`DOCS_AUTH=none`, configurazione `examples/single.env`): Docs funziona per una sola persona, solo su questa macchina.
- **Con accesso** (`DOCS_AUTH=local`): ogni persona ha un nome utente e una password (almeno 10 caratteri) e accede dalla scheda di accesso di Docs. `DOCS_ADMIN_LOGIN` e `DOCS_ADMIN_PASSWORD` nel `.env` creano il primo amministratore (una volta sola; poi cambia la password in Docs). L'accesso funziona solo via **https** ([Raggiungibile da fuori](/help/reach)).
- **Da internet** (`DOCS_AUTH_PROXY=authelia`): gli stessi account accedono sulla pagina di Authelia, con un secondo fattore. Con `external` (ad esempio Authentik) le persone vengono da quel servizio.
- **Con un account presso un servizio di accesso** (OpenID Connect, `DOCS_OIDC_ISSUER`): se è attivo sul server, la scheda di accesso mostra anche *Accedi con …* (Pocket ID, Authentik, un account aziendale). Collega il tuo account una volta in [Impostazioni › Generale](/settings) › Accesso con *Collega* e la tua password di Docs; la password resta valida. Un accesso di questo tipo dura 12 ore, salvo diversa impostazione.
- Dopo alcune password sbagliate per un nome utente da un indirizzo (o molte da un indirizzo) ogni nuovo tentativo da lì attende di più, fino a 15 minuti; da un altro indirizzo l’account funziona ancora, quindi nessuno può bloccarlo. Questo resiste a un riavvio.
- **App e strumenti di IA:** l’app desktop (modalità server) riceve una **chiave del dispositivo** dopo la tua conferma – può solo caricare file nel tuo spazio personale. Gli strumenti di IA raggiungono Docs tramite MCP con una chiave che ha i tuoi permessi; eliminare, spostare, condividere, cambiare i diritti e gli altri strumenti segnati come proposte diventano proposte che confermi, le altre modifiche vengono eseguite direttamente, gli strumenti solo per persone vengono rifiutati. Il Docs proprio dell’app desktop (*Solo questo computer*) richiede la sua chiave di installazione a ogni richiesta. Vedi [App desktop](/help/desktop) e [IA](/help/ai).

![Modi di accesso: scheda di accesso, servizio di accesso, chiave del dispositivo, chiave di installazione, chiave MCP](/help/signin-paths.png)

## Password e sessioni

- **Nuova persona:** un amministratore la crea in [Amministrazione › Persone](/admin/people) con nome, nome utente ed e-mail. Una password data lì è monouso: la persona sceglie la propria al primo accesso. Senza password, scegli **Reimposta password** per ottenerne una monouso.
- **Impostare una password** per un’altra persona richiede la tua password. Con Authelia ogni persona ha bisogno di un indirizzo e-mail.
- **Cambiare la propria password:** [Impostazioni › Generale](/settings) › Cambia password. Gli altri tuoi dispositivi vengono disconnessi.
- **Esci** chiude questa sessione; **Esci ovunque** chiude le sessioni su tutti i tuoi dispositivi (ad esempio dopo aver perso un telefono). Se hai effettuato l'accesso tramite Authelia, esci anche da lì.
- **Uscire con scansioni in attesa:** Docs chiede prima: inviarle ora, tenerle per te (partono solo al tuo prossimo accesso, mai con un altro account) o eliminarle. Il dispositivo dimentica anche il tuo link di invio e la scansione iniziata.
- **Dimenticata:** un amministratore sceglie **Reimposta password** presso la persona in [Amministrazione › Persone](/admin/people) e conferma con la propria password. Docs mostra una sola volta una **password monouso** – da consegnare di persona. Le sessioni della persona terminano; al prossimo accesso imposta prima una nuova password.
- **Nessun amministratore riesce più ad accedere:** sul server `docker compose exec docs python -m app.auth set-password <login>`.
- Non esiste un reset via mail.

## Amministrazione

Gli amministratori hanno una propria voce di menu **Amministrazione** (accanto alle Impostazioni, sul telefono in *Altro*): [Persone](/admin/people) (creare, amministratore, attivo, reimpostare la password), [IA](/admin/ai), [Backup](/admin/backup), [Importazione](/admin/import), [Quarantena](/admin/quarantine), [App](/admin/apps), [Codici bancari](/admin/bank-codes) e [Lingue del riconoscimento testo](/admin/ocr-languages). Ricevono i messaggi su backup e integrità. Resta sempre almeno un amministratore attivo.

Con più di una persona solo gli amministratori creano, modificano ed eliminano **tag, corrispondenti, tipi di documento e flussi di lavoro** comuni; tutti li usano. Il registro mostra a ciascuno solo le voci di documenti e spazi che può leggere.

## Gruppi

I gruppi rendono più semplice organizzare gli accessi quando le persone sono tante: in [Amministrazione › Persone](/admin/people) › **Gruppi** un amministratore crea un gruppo (nome, descrizione), aggiunge o toglie persone e dà al gruppo il diritto di **lettura** o **scrittura** sulle entità. Ogni membro riceve quell'accesso; se qualcuno ha anche un diritto proprio, conta il più alto. Togliere una persona da un gruppo (o eliminare il gruppo) le toglie l'accesso subito: elenchi, ricerca, Chiedi, conteggi, esportazione e l'agente seguono immediatamente.

- Uno **spazio personale** lo apre a un gruppo solo il suo proprietario: [Impostazioni › Generale](/settings) › lo spazio › *Condividi con un gruppo*.
- **Servizio di accesso davanti:** con `DOCS_AUTH_PROXY=external` (per esempio Authentik) un gruppo può *prendere i membri dal servizio di accesso*: chi è lì nel gruppo con lo stesso nome è membro in Docs, verificato a ogni accesso. Con `authelia` fa fede Docs, che scrive i nomi dei gruppi nel file utenti di Authelia (utilizzabili nelle sue regole di accesso).
- **OpenID Connect:** con `DOCS_OIDC_ISSUER` i gruppi possono prendere i membri anche da quel servizio; chi è nel gruppo degli amministratori (`docs-admins`) diventa amministratore. Entrambe le cose vengono verificate a ogni accesso.
- **I diritti finiscono subito:** togliere una persona da un gruppo, un gruppo da uno spazio o un membro da uno spazio ha effetto immediato; *Annulla* restituisce il diritto.
- **Limite con un servizio di accesso davanti:** dopo *Esci ovunque* o un ripristino della password Docs rifiuta le sessioni del servizio che ha già visto. Una sessione che Docs non ha mai visto (accesso fatto al servizio, Docs non ancora aperto) resta valida finché non scade presso il servizio (Authelia: `session.expiration` e `inactivity`).
