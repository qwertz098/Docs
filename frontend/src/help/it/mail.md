# Mail a Docs, link di invio

**Indirizzi di invio mail:** invia documenti a `tag1+tag2+name@docs.example.com`. Le parti diventano tag (gli errori di battitura vengono riconosciuti), l'ultima parte può essere una persona, una parte può anche essere uno spazio (ad esempio famiglia). Le parole sconosciute vengono solo suggerite.

- Sono accettati solo i mittenti registrati per te.
- **Il controllo del mittente è semplice:** Docs confronta solo l'indirizzo del mittente scritto nella mail (From), senza SPF né DKIM. Questo indirizzo si falsifica facilmente – chi conosce il tuo indirizzo Docs e uno dei tuoi mittenti consentiti può mettere documenti nella tua pila. Arrivano come documenti non controllati e non modificano mai quelli esistenti, ma controlla la posta inattesa prima di agire (pagare una fattura, ad esempio) e tieni l'indirizzo per te. Una casella catch-all via IMAP aggiunge i filtri antispam e anti-falsificazione del tuo provider di posta.
- **Persona sconosciuta** nell'indirizzo (anche tenendo conto degli errori di battitura): se il mittente appartiene esattamente a una persona, la mail va a lei; in un Docs per una sola persona a quella persona; altrimenti viene rifiutata e registrata – non finisce mai da qualcun altro.
- Due modi: una casella catch-all via IMAP – nessuna porta aperta – oppure il ricevitore di posta di Docs (profilo Compose *mx*, porta 25).

**Link di invio:** il tuo link personale apre l'**app di invio** – scansione con raddrizzamento e caricamento, nient'altro. Ideale fuori casa quando è aperta solo la porta di invio; non richiede accesso, il codice personale nel link è la chiave – quindi non condividere il link. Sul telefono scegli "Aggiungi a schermata Home".
