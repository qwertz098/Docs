# Promemoria

In [Impostazioni › Promemoria](/settings/reminders) scegli dove ti raggiungono i promemoria: e-mail, push sul telefono, Telegram, WhatsApp, ntfy, webhook. C'è anche un **calendario sottoscritto** per il telefono con tutte le scadenze aperte e i termini dei contratti.

- Telegram, WhatsApp, ntfy e i webhook passano da server di altri; per questo lì i messaggi sono **brevi** per impostazione predefinita (senza titolo, importo o nomi).
- Chi riceve un promemoria è indicato nel campo **A** (vedi sotto); ognuno lo riceve sui propri canali, nella lingua in cui usa Docs (scelta in Impostazioni › Generale; fino ad allora la lingua dell'installazione, `DOCS_LANGUAGE`).
- Anche un backup pianificato non riuscito raggiunge così gli amministratori.
- L'indirizzo del calendario è la chiave di queste date: tienilo per te. Vale un anno (la pagina mostra fino a quando); **Nuovo indirizzo del calendario** ne crea uno nuovo in qualsiasi momento e il vecchio smette subito di funzionare.

## Promemoria su un documento

Su ogni documento, **Ricorda** imposta un promemoria per un giorno: con un breve messaggio e il campo **A**. Docs lo invia quel giorno a partire dalle 8. Una risposta a una lettera può portare il proprio promemoria per la scadenza.

## A: chi riceve un promemoria

Il campo **A** esiste per i promemoria su un documento, per il passo «Ricorda» dei flussi di lavoro e per le scadenze dei contratti.

- **Persone:** tu e le persone con cui condividi uno spazio (amministratori: tutti).
- **Uno spazio:** *tutti con diritto di lettura* oppure *solo chi può scrivere*.
- **Un gruppo:** i suoi membri.
- **Lo spazio del documento** (flussi di lavoro): le persone dello spazio in cui si trova il documento.
- Vuoto: chi l'ha creato. I flussi forniti con Docs e le scadenze dei contratti senza destinatari vanno, come prima, a tutti quelli che possono scrivere nello spazio.

Docs stabilisce i destinatari al momento dell'invio: chi nel frattempo ha lasciato un gruppo o uno spazio non riceve nulla, chi si è aggiunto lo riceve. Chi è indicato due volte (direttamente e tramite un gruppo) lo riceve una volta sola. Del documento vengono informate solo le persone che possono leggerlo; una persona senza diritto di lettura viene rifiutata già al salvataggio. Per ricordare ad altri serve il diritto di scrittura nello spazio del documento; per sé stessi basta quello di lettura. Gli agenti propongono soltanto i promemoria.
