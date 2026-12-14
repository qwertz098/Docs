# Sicurezza

## File da fuori

- **Controllo all'arrivo:** il contenuto deve corrispondere al nome del file; i PDF con JavaScript, azioni all'apertura, file incorporati o moduli che inviano dati, i file Office con macro e gli archivi con programmi vanno in quarantena invece che nella pila.
- **Sandbox (facoltativa):** controlla e legge ogni file da fuori in un proprio container senza internet, database né archivio. Se non risponde, il file va in quarantena.
- **Pagine web (conversione PDF facoltativa):** Docs non apre mai da sé un file HTML in un browser. Con la conversione (Gotenberg, un proprio container senza internet) la pagina diventa un PDF senza JavaScript e senza caricare nulla dall’esterno; il PDF viene controllato come un nuovo file. Senza, o se fallisce, la pagina va in quarantena.
- **Senza sandbox:** Docs legge ogni file in un proprio processo figlio con i limiti di memoria e di tempo della sandbox; un file che raggiunge un limite viene conservato senza testo e con una nota. Solo su Windows Docs legge nel proprio processo.
- **Quarantena:** i file che sembrano pericolosi o che non si sono potuti controllare vengono messi da parte invece di essere archiviati. Gli amministratori li vedono in [Amministrazione › Quarantena](/admin/quarantine) con motivo e provenienza e li **rilasciano** (diventano un documento nella pila) o li **scartano**. Un agente IA può solo proporre un rilascio; una persona lo conferma in [Attività](/tasks). I file dell'ERP vi compaiono solo come «file dell'ERP»: gli amministratori possono scartarli, solo l'ERP li rilascia.
- **Antivirus (facoltativo):** ClamAV accanto alla sandbox, senza internet; un aiutante a parte scarica le firme.
- **Mail:** i mittenti consentiti vengono riconosciuti solo dall'indirizzo del mittente (From), senza SPF né DKIM – vedi [Mail](/help/mail).

## Accesso e sessioni

- Le password sono salvate come hash scrypt; l'accesso funziona solo via https; il cookie di sessione è HttpOnly e SameSite=Strict.
- Dal servizio di accesso davanti (Authelia, Authentik) Docs prende la persona solo per le richieste che passano da Caddy o Nginx Proxy Manager di questo stack (o da un indirizzo in `DOCS_TRUSTED_PROXIES`); le stesse intestazioni da altrove vengono ignorate.
- Docs accetta quella persona solo insieme al segreto condiviso `DOCS_PROXY_SECRET`, che invia solo il passaggio di accesso di Caddy o NPM; un host proxy senza di esso ottiene la scheda di accesso. Dopo una reimpostazione della password, una disattivazione o «Esci ovunque», Docs rifiuta anche le sessioni del servizio di accesso viste in precedenza.
- Le password sbagliate si contano per login **e** indirizzo, così nessun altro può bloccare un account; al massimo due verifiche di password girano contemporaneamente.
- Le sessioni stanno sul server: uscire (o uscire ovunque) le chiude subito, un cambio di password chiude tutte le altre sessioni, disattivare una persona chiude le sue.
- Le password sbagliate rallentano: dopo alcune, ogni nuovo tentativo attende di più, fino a 15 minuti.
- Condividere verso Docs (`/share`) e la documentazione dell'API (`/docs`) richiedono una persona che abbia effettuato l'accesso.
- Con più persone solo gli amministratori modificano tag, corrispondenti, tipi di documento e flussi di lavoro comuni; il registro mostra a ciascuno solo ciò che può leggere.
- Da internet Authelia chiede password e secondo fattore prima che Docs sia raggiungibile ([Raggiungibile da fuori](/help/reach)).

## Raggiungibilità

- Ogni porta viene pubblicata solo sul proprio indirizzo; Docker scavalca il firewall della macchina, quindi questo indirizzo è il vero limite.
- **Rete di casa:** la porta propria di Caddy sull'indirizzo locale. **Fuori casa:** una VPN, o l'app dietro Authelia. **Solo l'invio:** scansioni con codice personale, niente da vedere.

## Nei container

- Docs, sandbox, porta di invio e ricevitore di posta: file system in sola lettura, nessun privilegio aggiuntivo, utente 10001, un `/tmp` di dimensione limitata, limiti di memoria e processi.
- Caddy, Authelia, i modelli linguistici e il lettore IA girano anch'essi in sola lettura senza privilegi; il lettore IA e l'antivirus non hanno internet.
- Nginx Proxy Manager ha bisogno di root; il suo primo accesso è noto pubblicamente – cambialo subito.

Gli originali non vengono mai modificati; ogni modifica è nel registro (con una catena di checksum).
