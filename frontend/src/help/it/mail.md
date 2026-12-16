# Mail a Docs, link di invio

**Indirizzi di invio mail:** invia documenti a `tag1+tag2+name@docs.example.com`. Le parti diventano tag (gli errori di battitura vengono riconosciuti), l'ultima parte può essere una persona, una parte può anche essere uno spazio (ad esempio famiglia). Le parole sconosciute vengono solo suggerite.

- Sono accettati solo i mittenti registrati per te.
- **Il controllo del mittente è semplice:** Docs confronta solo l'indirizzo del mittente scritto nella mail (From), senza SPF né DKIM. Questo indirizzo si falsifica facilmente – chi conosce il tuo indirizzo Docs e uno dei tuoi mittenti consentiti può mettere documenti nella tua pila. Arrivano come documenti non controllati e non modificano mai quelli esistenti, ma controlla la posta inattesa prima di agire (pagare una fattura, ad esempio) e tieni l'indirizzo per te. Una casella catch-all via IMAP aggiunge i filtri antispam e anti-falsificazione del tuo provider di posta.
- **Persona sconosciuta** nell'indirizzo (anche tenendo conto degli errori di battitura): se il mittente appartiene esattamente a una persona, la mail va a lei; in un Docs per una sola persona a quella persona; altrimenti viene rifiutata e registrata – non finisce mai da qualcun altro.
- Due modi: una casella catch-all via IMAP – nessuna porta aperta – oppure il ricevitore di posta di Docs (profilo Compose *mx*, porta 25).

**Link di invio:** il tuo link personale apre l'**app di invio** – scansione con raddrizzamento e caricamento, nient'altro. Ideale fuori casa quando è aperta solo la porta di invio; non richiede accesso, il codice personale nel link è la chiave – quindi non condividere il link. Sul telefono scegli "Aggiungi a schermata Home". Aperto una volta con la connessione, il link si apre anche senza rete; le scansioni aspettano allora sul telefono. **Nuovo link** in [Impostazioni › Fonti](/settings/sources) ne crea uno nuovo – il vecchio smette subito di funzionare.

## Caselle di posta e cartelle

- **Caselle di posta** (IMAP): ogni persona aggiunge le proprie in [Impostazioni › Fonti](/settings/sources). Cifratura SSL/TLS (porta 993) o STARTTLS (143); *Nessuna* solo nella rete di casa, perché la password viaggia allora leggibile. Docs apre solo la cartella indicata e, se vuoi, contrassegna con un tag le mail prelevate.
- **Una casella per cartella di posta, con le proprie etichette:** per la posta inviata aggiungi una seconda casella con la cartella `Sent` (`Inviati`, `Sent Items` – dipende dal provider). *Etichette* dà a ogni documento di una casella etichette fisse, ad esempio `in uscita` per Inviati e `in entrata` per la posta in arrivo; i flussi di lavoro possono anche chiedere la casella (*Casella è Inviati*).
- **Cartelle** (amministratori): una condivisione dello scanner montata nel container (ad esempio `/consume`) o una cartella cloud via WebDAV. I nuovi file finiscono nella pila; poi Docs li tiene, li sposta o li elimina, come impostato.
- Se cambiano l'indirizzo o l'utente di una casella o di una cartella, inserisci di nuovo la password – non va mai a un altro server senza chiedere.

## Microsoft 365 (OneDrive, SharePoint)

Gli amministratori possono prendere documenti da una cartella di OneDrive (personale, di lavoro o della scuola) o da una raccolta documenti di SharePoint, come da una condivisione dello scanner. Docs parla con Microsoft Graph tramite **la tua registrazione dell’app**: non esiste un’app Docs presso Microsoft e non serve alcun segreto:

1. Nell’interfaccia di amministrazione di Microsoft Entra (o su portal.azure.com) › **Registrazioni app** › **Nuova registrazione**: un nome come *Docs*, tipi di account «qualsiasi directory organizzativa e account Microsoft personali» (o solo la tua organizzazione). Non serve alcun indirizzo di reindirizzamento.
2. **Autenticazione** › **Consenti flussi client pubblici**: *Sì*.
3. **Autorizzazioni API** › Microsoft Graph › delegate: `Files.ReadWrite.All` (o `Files.Read.All` se Docs deve solo lasciare i file), `User.Read`, `offline_access`. Con un account di lavoro può servire il consenso dell’amministratore.
4. Copia l’**ID applicazione (client)** e, per gli account di lavoro, l’**ID directory (tenant)** o il tuo dominio.

Poi in [Impostazioni › Fonti](/settings/sources) › **Nuova cartella sorgente** › *Microsoft 365*: inserisci l’ID client e il tenant (`common` per entrambi i tipi di account, `consumers` per un OneDrive personale, `organizations` o il tuo tenant per il lavoro), salva, **Accedi**: Docs mostra un codice e la pagina di Microsoft; accedi lì con l’account i cui file Docs deve prendere, e Docs se ne accorge da solo. **Scegli cartella**: scegli l’unità e la cartella, oppure incolla l’indirizzo di una raccolta o cartella SharePoint.

- Docs chiede a Microsoft solo le **modifiche** (query delta), all’intervallo impostato; la prima esecuzione prende ciò che è già nella cartella.
- Poi ogni file viene **mantenuto** (ricordato), **spostato** nella sottocartella `Docs-abgelegt` o **eliminato** (cestino di OneDrive), come per le cartelle. I file rifiutati finiscono in `Docs-abgelehnt`. I nomi delle sottocartelle diventano tag.
- Ogni file passa per gli stessi controlli, sandbox e quarantena di un caricamento; i file oltre il limite di caricamento vengono rifiutati senza scaricarli.
- **Solo i tuoi file:** Docs porta i tuoi file dal tuo cloud in Docs. Nessun contenuto dei documenti e nessun dato di contatto va a Microsoft; Docs raggiunge solo gli indirizzi di accesso, di Graph e di download di Microsoft (`login.microsoftonline.com`, `graph.microsoft.com`).
- L’accesso viene conservato come token cifrato, come una password. Un nuovo ID client o tenant, o il passaggio da *mantieni* a *sposta*/*elimina* (servono più diritti), richiede un nuovo accesso; **Esci** lo dimentica.
- Valori predefiniti per le nuove fonti in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` per i cloud del governo statunitense o della Cina.

## Posta di Outlook (Microsoft 365)

Ogni persona può aggiungere la **propria casella di Outlook** (Microsoft 365, Outlook.com) in [Impostazioni › Fonti](/settings/sources) › **Outlook (Microsoft 365)**, come una casella IMAP ma con un codice invece di una password. Usa la stessa registrazione dell’app vista sopra; aggiungi l’autorizzazione delegata `Mail.Read` (solo mantenere) o `Mail.ReadWrite` (spostare, segnare come letto o impostare una categoria).

- **Accedi**, poi **Scegli cartella**: la cartella di posta che Docs legge (ad esempio la posta in arrivo o una cartella *Rechnungen*). Dopo la prima esecuzione Docs chiede solo i messaggi nuovi e modificati.
- Ogni messaggio segue le stesse regole della posta verso Docs: mittenti consentiti, `@nome` e `#tag` nell’oggetto o nelle prime righe quando inoltri dal tuo indirizzo, la casella comune e una nota sul messaggio quando un allegato è stato rifiutato.
- **Le categorie diventano tag**; in *Categorie → tag* le rinomini (`Rechnung = Fattura`) o le ignori (`Privat =`). Un messaggio contrassegnato riceve *da fare*. *Solo messaggi con la categoria* prende solo quelli che contrassegni, ad esempio con `Docs`.
- **Dopo:** mantieni, sposta in una sottocartella (`Docs-abgelegt`), segna come letto o imposta una categoria (`Docs`). Un messaggio che Docs ha già viene riconosciuto e non viene scaricato di nuovo.
- **Solo la tua posta:** Docs porta la tua posta dal tuo account Microsoft in Docs; niente di Docs va a Microsoft.

## Indirizzi della rete di casa

Caselle di posta, cartelle cloud, webhook, ntfy e importazioni raggiungono gli indirizzi su internet. Gli indirizzi della rete di casa (NAS, server di posta locale) restano chiusi finché un amministratore non li inserisce in [Impostazioni › Fonti](/settings/sources) › **Indirizzi della rete di casa**: nomi host, indirizzi o intere reti, separati da virgole (ad esempio `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` nel file `.env` integra l'elenco.

## Indirizzi propri e mittenti consentiti

In [Impostazioni › Fonti](/settings/sources) ogni persona tiene due elenchi (gli amministratori possono modificare quelli di tutti):

- **Indirizzi mail propri** – gli indirizzi da cui scrivi (per esempio `anna@example.net`, `anna.schmidt@example.org`). Ognuno appartiene a una sola persona. Uno nuovo vale solo quando è confermato: Docs gli invia un link (se l'invio di mail è configurato – aprilo con l'accesso effettuato), altrimenti lo conferma un amministratore. L'indirizzo mail del tuo account è sempre tuo. Fino ad allora appare come *non ancora confermato*; Docs non dice mai di chi è un indirizzo. Dicono a Docs chi inoltra una mail.
- **Mittenti consentiti** – altri le cui mail possono arrivare per te, come `rechnung@stadtwerke.de` o un intero dominio `@stadtwerke.de`. Più persone possono indicare lo stesso mittente.

## Indirizzo della posta comune

Le mail a `eingang@docs.example.com` (o `inbox@…`; i nomi li stabiliscono gli amministratori) vanno nella [posta comune](/help/scan): la lettera allegata decide il destinatario, come con lo scanner centrale – il sicuro va direttamente al destinatario, l'incerto aspetta. Sono accettati solo i mittenti registrati.

## Inoltrare con @nome e #etichetta

Quando inoltri una mail da uno dei **tuoi indirizzi propri**, scrivi `@nome` e `#etichetta` nell'**oggetto** o nelle **prime righe** della mail (sopra la parte inoltrata):

- Oggetto `Fwd: Stromrechnung @kristian #steuer` – va nello spazio di Kristian con l'etichetta *Steuer*.
- `@haushalt` – nell'entità Casa; `#auto #versicherung` – due etichette.

`@nome` è un nome utente, un nome o un'entità (i piccoli errori di battitura sono perdonati) e vale solo per uno spazio in cui puoi **scrivere** (il tuo, un'entità in cui scrivi o uno spazio personale che qualcuno ha aperto a te o al tuo gruppo). Poco chiaro, sconosciuto o non consentito: il `@nome` non decide nulla – la mail va alla persona dell'indirizzo, con una nota sul documento; solo una mail inviata all'indirizzo della posta comune aspetta lì. Non arriva mai alla persona sbagliata. I segni di altri mittenti vengono ignorati. Docs toglie i segni dal titolo e dalla nota. Funzionano a ogni indirizzo, anche in una semplice casella letta via IMAP o da Outlook (lì `#etichetta` da sola etichetta la mail nello spazio della casella, e un `@nome` rifiutato la lascia lì).

- **GMX / WEB.DE:** *Weiterleiten*, aggiungi `@nome #etichetta` alla fine dell'oggetto e invia al tuo indirizzo Docs.
- **Gmail:** *Inoltra*, scrivi `@nome #etichetta` nella prima riga sopra «---------- Forwarded message ---------».
- **Outlook / Apple Mail / Thunderbird:** allo stesso modo – nell'oggetto o nella prima riga.

**Impostare campi:** `#Nome=Valore` imposta un campo personalizzato dello spazio (maiuscole indifferenti), ad es. `#Progetto="Nord nuovo"` (un valore con spazi tra virgolette, anche “…”), `#Anno=2026`, `#Scadenza=31.12.2026`; `#correspondent=…` e `#type=…` (o `#korrespondent`, `#dokumentart`) impostano corrispondente e tipo di documento. Come `#etichetta`, vale per la mail e i suoi allegati. Ciò che non va (campo inesistente, valore che il campo non accetta) non viene impostato e una nota sul documento lo dice. Una nuova scelta di un campo a scelta viene aggiunta solo per gli amministratori (o l'unica persona). L'indirizzo `etichetta+nome@…` imposta solo etichette.

## Conservare la mail stessa (#mail)

Una casella di posta conserva per impostazione predefinita solo gli **allegati**; il testo della mail diventa una nota su di essi. Con *Conserva anche ogni mail* in [Impostazioni › Fonti](/settings/sources) ogni mail viene conservata anche come documento. Le caselle configurate prima mantengono la loro impostazione.

- **`#mail`** nell’oggetto o nelle prime righe – da uno dei tuoi indirizzi, come `@nome` e `#etichetta` – conserva anche questa mail come documento, al tuo indirizzo Docs e in una casella. Docs rimuove il marcatore; non diventa mai un’etichetta, anche se esiste un’etichetta *mail* (quella si mette a mano o nell’indirizzo).
- **Senza allegati:** al tuo indirizzo Docs la mail stessa viene conservata. In una casella solo se era indirizzata a Docs (un indirizzo di invio mail o un `@nome`) o porta `#mail`; altrimenti non se ne salva nulla.
- **Mail e allegati vanno insieme:** un allegato mostra *Dalla mail* con un link alla mail (o *la mail stessa non è stata conservata*), la mail mostra i suoi allegati. Nell’elenco dei documenti **Con mail e allegati** li seleziona insieme ai documenti spuntati.
- **Inoltra come allegato** (Outlook: *Altro › Inoltra come allegato*, Ctrl+Alt+F; Thunderbird: *Messaggio › Inoltra come › Allegato*): Docs conserva la **mail originale** con il suo mittente, la data e le intestazioni al posto del tuo inoltro, e i suoi allegati come documenti propri. I tuoi `@nome`, `#etichetta` e `#mail` nell’inoltro continuano a valere.
- **Una mail che non si può scomporre** (un'intestazione di allegato rotta, mail annidate molto in profondità) viene conservata così com'è arrivata, con una nota su ciò che non è stato possibile estrarre. Una mail di una casella che fallisce in tre passaggi viene saltata: resta nella casella, e l'ultimo errore della casella e la cronologia lo indicano.
- **Trascinare e rilasciare:** una mail salvata come `.eml` o `.msg` (trascinala da Thunderbird o Outlook sul desktop, o *Salva con nome*) si può caricare o mettere nella cartella controllata dell’app desktop come ogni file; Docs la mostra come mail, i suoi allegati restano al suo interno.

## Indirizzo personale segreto

Gli indirizzi del mittente si possono falsificare: una mail non prova chi l'ha inviata. In [Impostazioni › Fonti](/settings/sources) puoi creare un **indirizzo personale segreto** come `anna.k7x2m9q4@docs.example.com` che conosci solo tu, e inoltrare a esso come al tuo indirizzo normale. Con **Considerare @nome e #tag solo nelle mail a questo indirizzo** i tuoi segni valgono solo lì; una mail falsificata al tuo indirizzo normale non può assegnare nulla. **Rinnova** ne crea uno nuovo; il vecchio smette di funzionare.

## Script della cartella

In [Impostazioni › Fonti](/settings/sources), accanto al link di invio, **Script della cartella** scarica `docs-send.bat` (Windows) o `docs-send.sh` (Linux, macOS) con il tuo link già inserito. Mettilo in una cartella e avvialo (Windows: doppio clic; Linux/macOS: `sh docs-send.sh`): invia a Docs ogni file della cartella e delle sottocartelle, uno dopo l'altro, e dice per ciascuno se è arrivato. Serve solo `curl` (incluso in Windows 10 e 11).

- **Le sottocartelle diventano etichette** del loro contenuto: `Fatture\Luce\a.pdf` riceve *Fatture* e *Luce*. `-t "Tasse,2026"` dà altre etichette a tutti i file.
- **Assegnare i livelli:** `--levels` dice per ogni livello, dall'alto, cos'è il nome della cartella: `tag`, `correspondent`, `type`, `field:Nome` (un campo personalizzato) o `skip`; i livelli più profondi diventano etichette. `--levels "correspondent,field:Anno"` trasforma `Fornitore\2026\fattura.pdf` nel corrispondente *Fornitore* e Anno = 2026. Un valore che non va (campo sconosciuto, non una data) non viene impostato e appare come avviso; il file arriva comunque. Una nuova scelta di un campo a scelta viene aggiunta solo per gli amministratori.
- I file restano dove sono – Docs riconosce gli invii doppi; con `--move` quelli inviati vanno nella sottocartella `gesendet`. `--dry-run` mostra solo cosa verrebbe inviato. File nascosti, `Thumbs.db`, `desktop.ini` e download parziali vengono saltati.
- Se Docs funziona senza accesso (`DOCS_AUTH=none`), al posto del link va bene anche l'indirizzo di Docs, ad es. `docs-send.bat http://localhost:8080`.
- I certificati vengono verificati. Con un'autorità di certificazione propria (Caddy nella rete di casa), aggiungi prima il suo certificato radice al sistema.
