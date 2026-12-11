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
