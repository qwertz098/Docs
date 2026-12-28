# Promemoria

In [Impostazioni › Promemoria](/settings/reminders) scegli dove ti raggiungono i promemoria: e-mail, push sul telefono, Telegram, WhatsApp, ntfy, webhook. C'è anche un **calendario sottoscritto** per il telefono con tutte le scadenze aperte.

- Telegram, WhatsApp, ntfy e i webhook passano da server di altri; per questo lì i messaggi sono **brevi** per impostazione predefinita (senza titolo, importo o nomi).
- Chi riceve un promemoria è indicato nel campo **A** (vedi sotto); ognuno lo riceve sui propri canali, nella lingua in cui usa Docs (scelta in Impostazioni › Generale; fino ad allora la lingua dell'installazione, `DOCS_LANGUAGE`).
- Anche un backup pianificato non riuscito raggiunge così gli amministratori.
- L'indirizzo del calendario è la chiave di queste date: tienilo per te. Vale un anno (la pagina mostra fino a quando); **Nuovo indirizzo del calendario** ne crea uno nuovo in qualsiasi momento e il vecchio smette subito di funzionare.

## Telegram: il tuo ID chat

Telegram è disponibile quando l’amministrazione ha creato un bot (in Telegram con [@BotFather](https://t.me/BotFather)) e impostato il suo token come `DOCS_TELEGRAM_TOKEN`. L’**ID chat** dice al bot a chi scrivere:

1. Apri il bot in Telegram (il nome te lo dice l’amministrazione) e mandagli **/start**. Un bot può scrivere solo a chi gli ha scritto per primo.
2. Trova il tuo ID chat, un numero come `123456789`. L’amministrazione lo vede dopo il tuo /start in `https://api.telegram.org/bot<token>/getUpdates` (`"chat":{"id":…}`). In alternativa un bot come @userinfobot te lo risponde – è un altro servizio, che quindi conosce il tuo account Telegram.
3. Inserisci il numero in [Impostazioni › Promemoria](/settings/reminders) › Telegram e premi **Prova**.

Per un gruppo: aggiungi il bot al gruppo, scrivi qualcosa e usa l’ID del gruppo (inizia con un meno, ad es. `-100123456789`).

## Promemoria su un documento

Su ogni documento, **Ricorda** imposta un promemoria per un giorno: con un breve messaggio e il campo **A**. Docs lo invia quel giorno a partire dalle 8. Una risposta a una lettera può portare il proprio promemoria per la scadenza.

## A: chi riceve un promemoria

Il campo **A** esiste per i promemoria su un documento e per il passo «Ricorda» dei flussi di lavoro.

- **Persone:** tu e le persone con cui condividi uno spazio (amministratori: tutti).
- **Uno spazio:** *tutti con diritto di lettura* oppure *solo chi può scrivere*.
- **Un gruppo:** i suoi membri.
- **Lo spazio del documento** (flussi di lavoro): le persone dello spazio in cui si trova il documento.
- Vuoto: chi l'ha creato. I flussi forniti con Docs vanno, come prima, a tutti quelli che possono scrivere nello spazio.

Docs stabilisce i destinatari al momento dell'invio: chi nel frattempo ha lasciato un gruppo o uno spazio non riceve nulla, chi si è aggiunto lo riceve. Chi è indicato due volte (direttamente e tramite un gruppo) lo riceve una volta sola. Del documento vengono informate solo le persone che possono leggerlo; una persona senza diritto di lettura viene rifiutata già al salvataggio. Per ricordare ad altri serve il diritto di scrittura nello spazio del documento; per sé stessi basta quello di lettura. Gli agenti propongono soltanto i promemoria.

## Scadenze e appuntamenti dal testo

Oltre alla scadenza di pagamento, Docs legge dal testo di un documento i **termini di disdetta**, i **termini di ricorso**, le **date di scadenza** (documento d’identità, garanzia, fine contratto) e gli **appuntamenti** con l’ora, secondo regole («valido fino al», «termine di disdetta: entro il», «appuntamento il … alle 10:30», «entro un mese» contato dalla data della lettera). Compaiono sulla pagina del documento e nei dettagli della pila con ✓ trovato o ? da verificare.

- **Crea promemoria** crea un promemoria alcuni giorni prima (due settimane prima di un termine di disdetta, un mese prima di una scadenza, una settimana prima di un termine di ricorso, un giorno prima di un appuntamento) per le persone in **A**; poi compare anche nell’abbonamento al calendario. × scarta una voce; non torna quando il documento viene riletto.
- **Cerca di nuovo** rilegge il testo; **con IA** interroga anche il modello linguistico (ciò che trova è segnato con ✦ e di solito va verificato).
- Documenti esistenti: **Cerca ora** in [Impostazioni › Promemoria](/settings/reminders) li esamina tutti in background, secondo regole, e se vuoi anche con IA (una richiesta per documento).
