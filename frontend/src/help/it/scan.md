# Scansionare con telefono e PC

In [Scansiona](/scan) fotografi la carta; Docs trova gli angoli, raddrizza e ritaglia. Puoi regolare la cornice con la lente e scegliere un filtro (colore, grigio, bianco e nero). Più pagine diventano un unico PDF. Docs toglie le ombre e distende i fogli piegati o ondulati. Se il bordo del foglio non è chiaro, sulla pagina compare **Controlla angoli**: toccalo e sposta gli angoli se serve. La tua foto resta sempre conservata. Con più pagine **Raddrizza, avanti** porta alla prossima dubbia; con ‹ › le scorri tutte. Tutte le pagine ricevono lo stesso bianco. Se il foglio è tagliato al bordo della foto, o la foto è sfocata o troppo scura, Docs ne chiede un’altra: **Rifai la foto** sostituisce solo quella pagina. Puoi anche lasciarla; ciò che manca resta bianco. **Serie** è per molti fogli: tieni la fotocamera sopra; Docs scatta appena un foglio è fermo e chiaro nell’immagine e continua in sottofondo. Tutte le pagine formano un documento finché tocchi **Documento successivo**, che lo archivia. Solo una pagina con un problema si fa sentire. Con i fogli piegati la cornice mostra la piega; anche i piccoli punti bianchi sui lati si spostano, un doppio tocco ne toglie uno.

- **Scatta foto** apre la fotocamera del telefono (nelle viste incorporate a volte la galleria).
- **Fotocamera dal vivo** (al PC) mostra l'immagine della fotocamera direttamente nella pagina e resta aperta per più pagine.
- **Sul PC:** trascina le foto nel riquadro o usa la webcam.
- Senza connessione le scansioni aspettano sul dispositivo e vengono caricate dopo. Se Docs ne rifiuta una (troppo grande, link non più valido …), resta con il motivo in **Scansioni in attesa** su questa pagina: riprova, salva come PDF o elimina.
- Le foto originali sono conservate accanto al PDF; i loro metadati (EXIF) solo se lo scegli.

## Codice QR di uno scontrino

**Scansiona codice QR** in [Scansiona](/scan) legge il codice QR di uno scontrino: con la fotocamera dove il browser lo consente, altrimenti da un'immagine che scegli.

- **Un link a uno scontrino digitale:** Docs mostra l'indirizzo (l'host) e **Scarica scontrino**. Solo quel clic scarica lo scontrino: una richiesta verso l'esterno, solo via https, mai verso un indirizzo della tua rete (nemmeno dopo un reindirizzamento), al massimo 20 MB. Un PDF o un'immagine arriva nella tua pila come un caricamento (con il link come origine); una pagina web diventa un PDF se l’amministratore ha configurato la conversione PDF (la pagina stessa resta come originale), altrimenti attende in quarantena come ogni file HTML.
- **Il codice TSE di uno scontrino tedesco** (KassenSichV, stampato sugli scontrini cartacei): Docs lo legge senza alcuna richiesta: data e ora, importi lordi per aliquota IVA, totale, contanti o carta e i numeri della TSE. Uno scontrino scansionato o caricato con questo codice riceve data, totale e il tipo *Scontrino* come suggerimenti trovati; un valore che hai impostato resta. La firma del codice non viene verificata.

## Condividere dal telefono

### Android

Docs installato (e l'app di invio installata) compaiono nel menu di condivisione delle altre app: galleria, gestore file, app di posta, visualizzatore PDF. Funziona in **Chrome**, **Edge** e **Samsung Internet**: installa l'app in quel browser (*Installa app* o *Aggiungi a schermata Home*) e aprila una volta con la connessione. **Firefox per Android non può**: non supporta le app web come destinazione di condivisione (Web Share Target); per questo installa Docs con uno degli altri browser, anche se per il resto usi Firefox.

Docs accetta tutti i tipi di file che archivia: PDF, immagini (anche HEIC), file Office e OpenDocument, testo, CSV, email (`.eml`, `.msg`), ZIP e file CAD. Programmi e script non vengono offerti. Ogni file diventa un documento a sé e passa gli stessi controlli di un caricamento (antivirus, sandbox, quarantena). Docs legge da sé il testo di PDF, immagini, email e file Office; un PDF con password aspetta che tu lo apra una volta (vedi [Cercare, filtrare, chiedere](/help/documents)).

**App completa (*Condividi › Docs*):**

- I file condivisi vengono prima trattenuti sul telefono, poi Docs si apre con una breve finestra: **titolo** (per un solo file), **etichette**, **spazio** (predefinito: la pila del tuo spazio personale). *Invia* invia con questi dati, *Invia così* senza. **Chiudere la finestra (o *Più tardi*) non invia nulla:** la condivisione resta in **Scansioni in attesa** come "Condiviso – non ancora inviato", con *Invia* ed *Elimina*.
- **Senza connessione** (VPN spenta, nessuna rete): la condivisione attende in **Scansioni in attesa** nella pagina [Scansiona](/scan) e viene caricata appena Docs è di nuovo raggiungibile. Non si perde nulla.
- **Disconnesso o accesso scaduto:** la condivisione attende anch'essa e viene caricata dopo l'accesso, solo con l'account dell'ultima persona che ha effettuato l'accesso su questo telefono, mai con quello di altri. Se nessuno aveva effettuato l'accesso, alla prossima persona che accede viene chiesto se i file sono suoi: *Sì, mio*, *No, non è mio* (restano per la persona successiva) o *Elimina*.
- **Un testo o un link condiviso** senza file (per esempio con *Condividi* del browser) diventa una **nota**: un piccolo documento di testo con il testo e il link, ricercabile come ogni documento. Il testo che accompagna dei file (per esempio l'oggetto di una email) non viene archiviato; dai piuttosto un titolo al documento nella finestra.

**App di invio (*Condividi › Docs intake*):** il link di invio personale installato è una destinazione di condivisione a sé, utile fuori casa quando è aperta solo la porta di invio. Una breve finestra nomina i file: *Invia* li manda nel tuo spazio personale (appena c'è connessione; né etichette né spazio), *Elimina* li toglie dal telefono; chiudere non invia nulla – restano in **Scansioni in attesa**, non ancora inviati, con *Invia* ed *Elimina*. Anche qui il testo condiviso diventa una nota.

**Sicurezza:** viene accettato solo ciò che arriva dal menu di condivisione (non il modulo di un altro sito web), e la finestra indica da quale app vengono i file – oppure che un’app o una pagina non lo dice; invia solo ciò che hai appena condiviso tu. I file che Docs non accetterebbe (un tipo che non archivia, o più grandi del suo limite) sono segnalati nella finestra e non vengono mai inviati; per loro c’è solo *Elimina*. Ciò che condividi dopo essere uscito resta tuo: non viene mai offerto alla persona successiva che accede su questo telefono.

### iPhone e iPad: il tuo comando rapido

Apple non ammette le app web nel menu di condivisione (le app web di Safari non possono essere destinazione di condivisione). Ogni persona crea invece una volta un **comando rapido** nell'app *Comandi Rapidi* di Apple, con dentro il proprio link di invio; per questo non c'è un comando rapido già pronto da scaricare. Il link è la chiave della tua pila: non condividere mai il comando rapido né il link.

I nomi delle azioni sono indicati in inglese tra virgolette, con una descrizione; li trovi così anche nella ricerca delle azioni di *Comandi Rapidi* se l'iPhone è in inglese, altrimenti cerca la funzione descritta.

**Cosa invia il comando rapido:** `POST` al tuo link di invio `https://<indirizzo di invio>/i/<il tuo codice>` (esattamente il link, senza aggiunte), corpo della richiesta *Modulo* (multipart), campo `files` di tipo *File*. Docs risponde `{"accepted": 1, "errors": []}`; un file non accettato compare in `errors` con `status` e `message` (`202` = trattenuto in quarantena, `409` = già archiviato, `422` = rifiutato, per esempio un programma). Per richiesta al massimo 20 file e 100 MB per file (impostabile dall'amministratore: `DOCS_INTAKE_MAX_FILES`, `DOCS_MAX_UPLOAD_MB`), circa 30 richieste al minuto (`DOCS_INTAKE_PER_MINUTE`).

1. In Docs apri [Impostazioni › Fonti](/settings/sources) e copia il tuo **link di invio**. Se non c'è un link, l'amministratore non ha reso pubblica la porta di invio (`DOCS_INTAKE_URL`, vedi [Raggiungibile da fuori](/help/reach)).
2. Apri l'app *Comandi Rapidi*, scheda *Comandi rapidi*, tocca **+** (nuovo comando rapido) e chiamalo "Invia a Docs".
3. Tocca la **ⓘ** (dettagli) in basso e attiva **"Show in Share Sheet"** (mostra nel foglio di condivisione). In alto il comando rapido ora inizia con il blocco di input ("Receive … input from Share Sheet"): tocca i tipi e lascia attivi solo **immagini**, **PDF** e **file** ("Images", "PDFs", "Files"). Per il caso senza input ("If there's no input") scegli "Stop and Respond" (fermati).
4. Aggiungi l'azione **"Text"** (testo) e incolla il tuo link di invio, per esempio `https://in.example.com/i/AbCdEf…`.
5. Aggiungi l'azione **"Repeat with Each"** (ripeti per ogni elemento) e scegli **"Shortcut Input"** (l'input del comando rapido). Così ogni file condiviso va in una richiesta propria: uno o molti funzionano allo stesso modo.
6. Dentro la ripetizione aggiungi **"Get Contents of URL"** (ottieni i contenuti di un URL): come URL la variabile **"Text"** (del passo 4). Tocca la freccia (mostra altro): **metodo** *POST*, **corpo della richiesta** ("Request Body") *"Form"* (modulo), aggiungi campo › **"File"**, chiave `files`, valore la variabile **"Repeat Item"** (l'elemento della ripetizione).
7. Facoltativo, dopo la ripetizione: **"Show Notification"** (mostra notifica) con la variabile **"Repeat Results"** (risultati della ripetizione): mostra la risposta di Docs per ogni file (`"accepted":1` = arrivato).
8. **Prova:** nell'app *File* condividi un piccolo PDF › *Invia a Docs*. La notifica mostra `"accepted":1` e il documento è nella tua [pila](/). La prima volta iOS chiede se il comando rapido può collegarsi al tuo indirizzo di invio: consenti.

- **Più file insieme:** selezionali e condividi una volta; la ripetizione li invia uno dopo l'altro. Più di circa 30 file in un minuto: alcuni vengono respinti con "Too many requests"; condividili di nuovo un minuto dopo.
- **Senza connessione** il comando rapido fallisce ("Get Contents of URL" segnala un errore) e **non resta nulla in attesa**: a differenza delle app, un comando rapido non ha coda. Condividi più tardi, oppure apri il link di invio in Safari: l'app di invio trattiene scansioni e file senza rete e li invia dopo.
- **Nuovo link di invio** (in [Impostazioni › Fonti](/settings/sources), per esempio perché il vecchio è stato divulgato): il vecchio link smette subito di funzionare; sostituiscilo nell'azione "Text" del comando rapido.
- **Foto:** iOS condivide le foto HEIC così come sono; Docs le archivia. Una lettera ripresa con la fotocamera si condivide meglio come PDF (nell'app *File*: *Scansiona documenti*).

## Scanner centrale: posta comune

Un amministratore segna una cartella sorgente come **posta comune** in [Impostazioni › Fonti](/settings/sources) (per esempio la cartella in cui scrive lo scanner dell'ufficio). Docs legge il **destinatario** nel blocco dell'indirizzo di ogni lettera e lo confronta con le persone e le entità che conosce e con le grafie già imparate.

- **Sicuro** (un nome corrisponde chiaramente, nessun altro): il documento va direttamente nello spazio di quella persona o entità; nessun altro lo vede.
- **Incerto:** aspetta nella **[posta comune](/shared-inbox)**. Un clic su *A …* lo assegna (con annulla); Docs impara come è scritto quel destinatario nel blocco dell'indirizzo (per esempio «Familie S.») – mai le righe del mittente – e dopo due assegnazioni uguali invia lì queste lettere da solo.
- **Destinatario sbagliato:** sul documento, *Destinatario sbagliato* lo rimanda nella posta comune; in seguito lettere simili aspettano sempre lì.
- Chi vede la posta comune si imposta: **solo amministratori** (predefinito) o **tutti i membri**. Nessun altro vede mai i suoi documenti.

## Scansioni in blocco: fogli separatori

Stampa il **foglio separatore** da [Impostazioni › Archiviazione › Carta](/settings/filing) (sette lingue; il codice è su entrambi i lati) e inseriscilo tra i documenti nell'alimentatore dello scanner. Con **Dividi ai fogli separatori** su una fonte ([Impostazioni › Fonti](/settings/sources); disattivato di base, anche per le fonti esistenti) ogni serie di pagine tra due fogli diventa un documento – con l'ingresso comune ognuno trova il proprio destinatario. I fogli vengono tolti; la scansione in blocco resta come documento sorgente (archiviato) ed è collegata ai nuovi documenti. Un'etichetta ASN sulla prima pagina di un documento viene letta dal suo codice QR.

- **Fogli ASN** ([Impostazioni › Archiviazione › Carta](/settings/filing)): fogli separatori che portano anche un numero; messo un foglio davanti a un documento, una fonte con *Dividi ai fogli separatori* attivo (o **Ai fogli separatori** nella finestra Pagine) lo separa lì e gli dà quell’ASN – senza etichetta da incollare. Senza divisione, il documento riceve il numero e il foglio resta al suo interno come prima(e) pagina(e). Ogni foglio ha il suo numero su entrambi i lati; stampa solo fronte o fronte-retro, il retro vuoto di un foglio stampato solo fronte viene tolto.
- **Togliere le pagine vuote** su una fonte toglie le pagine senza testo e con immagine vuota (i retri di una scansione fronte-retro); la scansione stessa resta invariata come documento sorgente. Una pagina vuota in mezzo a una lettera si può togliere anche a mano in **Pagine**.

## Cartella di consegna personale

Con **Cartelle di consegna personali** attivo (amministratori, [Impostazioni › Fonti](/settings/sources)) Docs crea `/consume/personal/<login>/` per ogni persona attiva. Ciò che vi arriva – per esempio da un profilo dello scanner «Scansione per Anna» – va nello spazio personale di quella persona; le sottocartelle diventano etichette (`Steuer/2026/beleg.pdf` riceve *Steuer* e *2026*). La tua cartella è indicata in [Impostazioni › Generale](/settings). I collegamenti nella cartella vengono rifiutati, il percorso non si può scegliere e la cartella di una persona disattivata viene ignorata.

## Come Docs legge il destinatario

- Conta solo il **blocco dell'indirizzo del destinatario**: le righe subito sopra la sua riga del codice postale (la finestra dell'indirizzo). L'intestazione del mittente, la sua riga di ritorno e il testo della lettera non decidono mai.
- Un nome nel testo («il tuo medico Bob Meier sarà informato») rende quella persona al massimo una candidata.
- Un modo di scrivere appreso decide da solo solo dopo **due assegnazioni uguali**; prima è il primo suggerimento. *Destinatario sbagliato* lo disimpara.
- Tutto ciò che è stato appreso è elencato in [Impostazioni › Appreso](/settings/learned) e lì si può eliminare.
- Se **tutti i membri** vedono la posta comune, ognuno può assegnare lì ogni documento a chiunque, anche a sé stesso – sceglilo solo dove va bene.
- `DOCS_CONSUME_DISPLAY` (per esempio `\\nas\scan`) mostra le cartelle personali di deposito come le si conosce in rete.

## Ingresso via WebDAV

Una cartella per scanner che conoscono solo WebDAV, app del telefono e file manager: attivala in [Impostazioni › Fonti](/settings/sources) (*Crea una password per app*); lì trovi l'indirizzo, il tuo nome utente e la password per app.

- **Windows:** Esplora file › Questo PC › *Connetti unità di rete* › l'indirizzo (`https://…/dav/`, solo https). Windows copia file fino a 50 MB se il limite del suo servizio WebClient non è stato alzato; Microsoft non sviluppa più questo client.
- **macOS:** Finder › Vai › *Connessione al server* (⌘K) › l'indirizzo. **Linux:** File › *Altre posizioni* › `davs://…/dav/`. **Scanner e app:** WebDAV con indirizzo, nome utente e password per app.
- Ogni file copiato passa dall'ingresso normale alla tua area personale: controllato, la quarantena per quelli sospetti, letto; le sottocartelle diventano etichette, o ciò che dicono i *Livelli di cartella* (come lo script delle cartelle: `korrespondent,feld:Jahr`).
- La cartella non mostra mai il tuo archivio: solo le cartelle che hai creato e ciò che hai copiato negli ultimi 10 minuti ed è ancora nella pila. Eliminare lì un file simile sposta il documento nel cestino; non si può aprire né copiare fuori nulla.
- **Nuova password** annulla subito la vecchia; *Disattiva* chiude la cartella. Dopo 10 password errate un indirizzo attende 10 minuti.
