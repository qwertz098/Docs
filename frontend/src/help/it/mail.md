# Mail a Docs, link di invio

**Indirizzi di invio mail:** invia documenti a `tag1+tag2+name@docs.example.com`. Le parti diventano tag (gli errori di battitura vengono riconosciuti), l'ultima parte può essere una persona, una parte può anche essere uno spazio (ad esempio famiglia). Le parole sconosciute vengono solo suggerite.

- Sono accettati solo i mittenti registrati per te.
- **Il controllo del mittente è semplice:** Docs confronta solo l'indirizzo del mittente scritto nella mail (From), senza SPF né DKIM. Questo indirizzo si falsifica facilmente – chi conosce il tuo indirizzo Docs e uno dei tuoi mittenti consentiti può mettere documenti nella tua pila. Arrivano come documenti non controllati e non modificano mai quelli esistenti, ma controlla la posta inattesa prima di agire (pagare una fattura, ad esempio) e tieni l'indirizzo per te. Una casella catch-all via IMAP aggiunge i filtri antispam e anti-falsificazione del tuo provider di posta.
- **Persona sconosciuta** nell'indirizzo (anche tenendo conto degli errori di battitura): se il mittente appartiene esattamente a una persona, la mail va a lei; in un Docs per una sola persona a quella persona; altrimenti viene rifiutata e registrata – non finisce mai da qualcun altro.
- Due modi: una casella catch-all via IMAP – nessuna porta aperta – oppure il ricevitore di posta di Docs (profilo Compose *mx*, porta 25).

**Link di invio:** il tuo link personale apre l'**app di invio** – scansione con raddrizzamento e caricamento, nient'altro. Ideale fuori casa quando è aperta solo la porta di invio; non richiede accesso, il codice personale nel link è la chiave – quindi non condividere il link. Sul telefono scegli "Aggiungi a schermata Home". Aperto una volta con la connessione, il link si apre anche senza rete; le scansioni aspettano allora sul telefono. **Nuovo link** in [Impostazioni › Fonti](/settings/sources) ne crea uno nuovo – il vecchio smette subito di funzionare.

## Caselle di posta e cartelle

- **Caselle di posta** (IMAP): ogni persona aggiunge le proprie in [Impostazioni › Fonti](/settings/sources). Cifratura SSL/TLS (porta 993) o STARTTLS (143); *Nessuna* solo nella rete di casa, perché la password viaggia allora leggibile. Docs apre solo la cartella indicata e, se vuoi, contrassegna con un tag le mail prelevate.
- **Cartelle** (amministratori): una condivisione dello scanner montata nel container (ad esempio `/consume`) o una cartella cloud via WebDAV. I nuovi file finiscono nella pila; poi Docs li tiene, li sposta o li elimina, come impostato.
- Se cambiano l'indirizzo o l'utente di una casella o di una cartella, inserisci di nuovo la password – non va mai a un altro server senza chiedere.

## Indirizzi della rete di casa

Caselle di posta, cartelle cloud, webhook, ntfy e importazioni raggiungono gli indirizzi su internet. Gli indirizzi della rete di casa (NAS, server di posta locale) restano chiusi finché un amministratore non li inserisce in [Impostazioni › Fonti](/settings/sources) › **Indirizzi della rete di casa**: nomi host, indirizzi o intere reti, separati da virgole (ad esempio `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` nel file `.env` integra l'elenco.

## Indirizzi propri e mittenti consentiti

In [Impostazioni › Fonti](/settings/sources) ogni persona tiene due elenchi (gli amministratori possono modificare quelli di tutti):

- **Indirizzi mail propri** – gli indirizzi da cui scrivi (per esempio `anna@gmx.de`, `anna.schmidt@gmail.com`). Ognuno appartiene a una sola persona. Uno nuovo vale solo quando è confermato: Docs gli invia un link (se l'invio di mail è configurato – aprilo con l'accesso effettuato), altrimenti lo conferma un amministratore. L'indirizzo mail del tuo account è sempre tuo. Fino ad allora appare come *non ancora confermato*; Docs non dice mai di chi è un indirizzo. Dicono a Docs chi inoltra una mail.
- **Mittenti consentiti** – altri le cui mail possono arrivare per te, come `rechnung@stadtwerke.de` o un intero dominio `@stadtwerke.de`. Più persone possono indicare lo stesso mittente.

## Indirizzo della posta comune

Le mail a `eingang@docs.example.com` (o `inbox@…`; i nomi li stabiliscono gli amministratori) vanno nella [posta comune](/help/scan): la lettera allegata decide il destinatario, come con lo scanner centrale – il sicuro va direttamente al destinatario, l'incerto aspetta. Sono accettati solo i mittenti registrati.

## Inoltrare con @nome e #etichetta

Quando inoltri una mail da uno dei **tuoi indirizzi propri**, scrivi `@nome` e `#etichetta` nell'**oggetto** o nelle **prime righe** della mail (sopra la parte inoltrata):

- Oggetto `Fwd: Stromrechnung @kristian #steuer` – va nello spazio di Kristian con l'etichetta *Steuer*.
- `@haushalt` – nell'entità Casa; `#auto #versicherung` – due etichette.

`@nome` è un nome utente, un nome o un'entità (i piccoli errori di battitura sono perdonati) e vale solo per uno spazio in cui puoi **scrivere** (il tuo, un'entità in cui scrivi o uno spazio personale che qualcuno ha aperto a te o al tuo gruppo). Poco chiaro, sconosciuto o non consentito: il `@nome` non decide nulla – la mail va alla persona dell'indirizzo, con una nota sul documento; solo una mail inviata all'indirizzo della posta comune aspetta lì. Non arriva mai alla persona sbagliata. I segni di altri mittenti vengono ignorati. Docs toglie i segni dal titolo e dalla nota. Funzionano a ogni indirizzo, anche in una semplice casella letta via IMAP (lì un `@nome` rifiutato lascia la mail nello spazio della casella).

- **GMX / WEB.DE:** *Weiterleiten*, aggiungi `@nome #etichetta` alla fine dell'oggetto e invia al tuo indirizzo Docs.
- **Gmail:** *Inoltra*, scrivi `@nome #etichetta` nella prima riga sopra «---------- Forwarded message ---------».
- **Outlook / Apple Mail / Thunderbird:** allo stesso modo – nell'oggetto o nella prima riga.

## Indirizzo personale segreto

Gli indirizzi del mittente si possono falsificare: una mail non prova chi l'ha inviata. In [Impostazioni › Fonti](/settings/sources) puoi creare un **indirizzo personale segreto** come `anna.k7x2m9q4@docs.example.com` che conosci solo tu, e inoltrare a esso come al tuo indirizzo normale. Con **Considerare @nome e #tag solo nelle mail a questo indirizzo** i tuoi segni valgono solo lì; una mail falsificata al tuo indirizzo normale non può assegnare nulla. **Rinnova** ne crea uno nuovo; il vecchio smette di funzionare.
