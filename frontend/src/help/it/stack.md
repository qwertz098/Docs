# Pila e archiviazione

La pila è l'ingresso: ogni nuovo documento non ancora archiviato. Docs legge il testo (livello di testo, altrimenti riconoscimento del testo) e suggerisce titolo, data, importo, scadenza, corrispondente, tipo e tag. Ogni suggerimento dice se è stato **trovato nel testo** o se va **verificato**.

## Decidere

- Tre grandi pulsanti sotto il documento: **Archivia** prende i suggerimenti sicuri e archivia, **Dopo** mette il documento in fondo, **Cestino** lo sposta nel cestino. Il documento successivo è subito lì.
- Ogni decisione si può annullare: **Annulla** nel messaggio, **Z** o Ctrl/⌘+Z; il documento torna in cima. **Dopo** non cambia nulla nel documento, quindi non mostra messaggi.
- Archiviando si prendono solo i valori trovati con certezza; i suggerimenti «da verificare» restano aperti finché non li prendi.
- **Date:** la data della lettera è quella dopo il luogo («Roma, 3 marzo 2025»), dopo «Data:» o da sola nell’intestazione – non una scadenza, un periodo, una data di nascita o «la sua lettera del …». I nomi dei mesi vengono letti in tutte e sette le lingue, anche le date cinesi e giapponesi. Una data come 03/04/2025 viene letta nell’ordine del tuo paese ([Impostazioni › Generale](/settings) › Paese: prima il mese negli USA, prima il giorno nella maggior parte d’Europa); finché lì non è scelto un paese, una data così è segnata «da verificare».
- **Scorrere col dito sul telefono** sfoglia la pila e non decide nulla: verso sinistra il documento successivo, verso destra il precedente, e dal primo l’ultimo scansionato. Non ci sono animazioni: la scheda non si muove sotto il dito e lo schermo non scorre. La prima volta un breve suggerimento sopra i pulsanti dice cosa fare (× lo chiude).
- Con la tastiera (la scheda o la pagina ha il focus, non mentre scrivi in un campo): **→** o **↵** archivia, **←** dopo, **Canc** cestino, le cifre **1–9** prendono singoli suggerimenti di tag.

## Perché questi suggerimenti?

Sotto i suggerimenti, *Perché questi suggerimenti?* indica per ciascuno da dove viene: la sua **regola di assegnazione**, il suo **nome** nel testo o le **parole che Docs ha appreso** in questo spazio – con *Mostra*, che apre la voce in [Impostazioni › Appreso](/settings/learned), dove puoi eliminarla. Vedi [Ciò che Docs ha appreso](/help/learned).

## Modificare valori e tag

Un tocco su un valore (importo, scadenza, tipo, corrispondente …) prende il suggerimento; un secondo tocco o la matita ✎ lo apre per modificarlo. ↵ o uscire dal campo salva, Esc annulla. I valori cambiati portano «✎ da te». Il nome di un tag non fa nulla se toccato: **×** accanto lo rimuove (con Annulla), **+ Tag** o il campo *Aggiungi tag…* ne aggiunge uno.

**Sempre un riquadro:** corrispondente, tipo, data e importo ne hanno sempre uno; senza suggerimento è vuoto e tratteggiato (**+ Corrispondente**), e un tocco apre il campo – corrispondente e tipo offrono quelli esistenti, un nome nuovo viene creato. Un importo può avere la sua valuta («120 CHF»). Sopra i riquadri, **Spazio** sposta il documento in un altro spazio in cui puoi scrivere (mostrato solo se ce ne sono più di uno; i suggerimenti vengono ricalcolati per quello spazio), e **Oggetto** gli assegna un oggetto del suo spazio – una casa, un'auto – mettendo il tag dell'oggetto (**Nessun oggetto** lo toglie). Entrambi con Annulla. Sul telefono tutto questo è nel foglio *Dettagli*.

## Vista grande

Un tocco sulla pagina mostra il documento in grande nell’app, con tutte le pagine e lo zoom; da lì si apre anche in una nuova scheda o si scarica. Sul telefono il pulsante in alto a destra della pagina passa da tutta larghezza (la pagina si può muovere su e giù) a tutta altezza.

## Pagine ruotate e documenti simili

- **La pagina sembra ruotata:** prima di leggere una scansione Docs controlla l'orientamento; se è sicuro, legge la pagina diritta e chiede *Ruotare* o *Lasciare* (una riga sulla scheda, entrambe con Annulla). **Pagine** (nei dettagli) ruota qualsiasi pagina a mano o divide il documento – il file originale non viene mai modificato.
- **Sembra …:** un documento simile a un altro dello spazio (stesso mittente, data e importo, o testo quasi uguale) lo segnala. *Controllare* lo mostra: apri l'altro, segna **Non è un duplicato** o sposta questo nel cestino. Docs non elimina mai un duplicato da solo.
- **Scansione incompleta:** se un fascicolo è stato scansionato di nuovo perché mancava un foglio, Docs confronta le pagine (testo e numeri, o l'immagine della pagina senza testo) e lo segnala su entrambi: «tutte le pagine sono anche in …, là in più la pagina 3». *Elimina quella incompleta…* mostra cosa passa a quella completa (etichette, tipo, mittente, campi, ASN, nota, promemoria) e chiede dove i due hanno valori diversi; poi quella incompleta va nel cestino, con Annulla. **Non incompleta** toglie l'avviso. Nulla succede da solo.

## Sul telefono e nelle finestre strette

La pagina riempie la parte alta della scheda; sotto ci sono il titolo, una riga con i valori che ci stanno (corrispondente, data, importo, tipo …), i tag e i tag suggeriti come chip, e i tre pulsanti. I chip riempiono la larghezza – una riga sul telefono, fino a due in una finestra più larga; **×** toglie un tag, un tocco su un suggerimento (**+ Nome**, tratteggiato) lo prende, entrambi con Annulla; ciò che non ci sta è dietro **+N**. Un tocco sui valori (**Dettagli**), su **+N** o su **+ Tag** apre tutto in un pannello: tutti i valori, tutti i tag, i suggerimenti di tag e il loro motivo. Titoli e nomi di tag lunghi finiscono con «…».

Le parole sconosciute non vengono mai create di nascosto; i nuovi tag compaiono solo quando li prendi.

**Larghezza della pagina sulla scheda larga:** trascina la linea tra pagina e campi per allargare o restringere la pagina (← → con la linea attiva); un doppio clic ripristina la larghezza automatica. Il browser la ricorda.
