# Cercare, filtrare, chiedere

[Documenti](/documents) mostra prima le tue **viste** come riquadri: già pronte *Da fare, Non pagati, Archiviati di recente, Tasse di quest'anno, Contratti e assicurazioni, Estratti conto, Originali cartacei, Cestino* – più le tue.

- **Ricerca** in alto: parole, significato o entrambi. Se il testo sembra una domanda, l'IA risponde sopra i risultati con le fonti [1], [2]. Il simbolo **✦ IA** a destra nel campo di ricerca indica che l'IA può rispondere alle domande; un clic invia il testo come domanda, anche se non sembra una.
- **Parole:** ogni parola deve comparire, l'ultima anche come inizio di parola (*fatt* trova *fattura*), le "parole tra virgolette" esattamente in quest'ordine; maiuscole e accenti non contano. I risultati migliori vengono prima e le corrispondenze sono evidenziate nei titoli e negli estratti. Un documento aperto dai risultati le mostra evidenziate nel testo: **Risultato successivo** va avanti, ✕ toglie l'evidenziazione.
- **Filtri** a sinistra (telefono: il pulsante "Filtri"): stato, gruppi di tag, corrispondenti, tipi, scatole. Più filtri si combinano.
- **Altri filtri** (alla fine dei filtri): data del documento e data di aggiunta dal/al, un intervallo di importi in una valuta, tag che un documento non ha, *uno* invece di *tutti* i tag scelti, condizioni sui campi personalizzati (è, non è, prima/sotto, dopo/sopra, contiene, vuoto, compilato) e l’ordine – anche per un campo personalizzato. Si possono scegliere più corrispondenti o tipi. Le viste salvate, l’esportazione e *Seleziona tutti gli N risultati* usano gli stessi filtri.
- **Salva come vista** trasforma ricerca e filtri in un nuovo riquadro. I riquadri si possono ordinare e nascondere ("Modifica viste").
- **Esporta ZIP** scarica gli originali di tutti i risultati della ricerca, dei filtri o della vista attuale come ZIP con un elenco (CSV). Oltre 5.000 documenti (`DOCS_EXPORT_MAX`) il file contiene i primi e Docs lo segnala.
- Gli elenchi lunghi si caricano a pezzi: **Carica altri** in fondo.

## Rispondere a una lettera

Su una lettera, **Rispondi** scrive una bozza di risposta.

1. Docs legge la lettera: chi l'ha inviata (il suo indirizzo), i riferimenti (codice cliente, numero fattura, numero di contratto, loro riferimento, data della lettera), cosa chiede la lettera, una scadenza e la lingua. Tutto si può correggere.
2. Chiede ciò che non può sapere: d'accordo o in disaccordo (e perché), quale data proponi, altro da aggiungere, se chiedere conferma di ricezione.
3. **Scrivi bozza** redige la risposta nella lingua della lettera (inglese, tedesco, francese, spagnolo, italiano, cinese, giapponese): il tuo indirizzo, luogo e data, oggetto con i riferimenti, saluto iniziale, testo, saluto finale, il tuo nome. Ogni parte resta modificabile.
4. **PDF** scarica la lettera come nuovo PDF (le lettere in cinese o giapponese con il carattere libero Noto Sans: un amministratore lo carica una volta dalla lettera – 8 MB per il cinese, 4,5 MB per il giapponese, viene scaricato solo il file del carattere; nel Docs proprio dell’app desktop si carica da solo; vengono incorporati solo i caratteri usati; senza, un file di testo); **Copia per una mail** e **Apri nel programma di posta** forniscono oggetto e testo per un'e-mail.
5. **Archivia risposta** la salva come nuovo documento nello spazio della lettera, collegata a essa («Risposta a» / «Risposte» su entrambe), con il tag di stato *risposta* e, se vuoi, un promemoria per la scadenza con un campo **A**.

Il proprio indirizzo per le lettere si imposta per spazio in [Impostazioni › Generale](/settings): il tuo spazio personale o un'entità in cui puoi scrivere. Non viene mai inviato a un'IA.

- **IA:** Docs usa l'IA dell'attività *Risposte alle lettere* (Amministrazione › IA; senza impostazioni proprie, quella dei suggerimenti). Senza IA la bozza nasce da modelli con i dati trovati.
- Un'IA **fuori dalla propria rete** viene usata solo se un amministratore l'ha confermata in Amministrazione › IA, e Docs chiede di nuovo per ogni lettera prima di inviarne il testo.
- Può rispondere solo chi può leggere la lettera **e** scrivere nel suo spazio. Gli agenti possono preparare e redigere risposte; l'archiviazione è una proposta che una persona conferma.

## Spazi

Ogni documento si trova in uno spazio. La pagina del documento lo mostra; se puoi scrivere in più spazi, scegline un altro lì per spostare il documento. **Archiviare i nuovi documenti in** (Documenti e Scansione) stabilisce dove vanno caricamenti, scansioni e condivisioni; ogni pulsante di caricamento, l’area di rilascio e il messaggio successivo lo indicano; la scelta vale solo per questa sessione e torna al tuo spazio quando esci. **Filtri › Spazi** mostra i documenti di uno spazio. Con il solo diritto di lettura la pagina mostra il documento senza modulo e senza i pulsanti che lo modificano.

## Molti documenti insieme

Spunta i documenti nell’elenco (la casella nell’angolo di una scheda; **Maiusc** spunta tutto fino all’ultima spunta, anche con Maiusc+Spazio; Esc annulla). Con tutti quelli mostrati spuntati, **Seleziona tutti gli N risultati** prende ogni risultato della ricerca o del filtro, anche quelli non ancora caricati.

- La barra in basso li modifica insieme: **Etichette** (aggiungere o rimuovere), **Tipo**, **Corrispondente**, **Bene** (solo i documenti dello spazio del bene ricevono la sua etichetta), **Sposta**, **Prolunga la conservazione** (solo più tardi), **Rileggi**, **Elimina** (nel cestino).
- **Campo** nella barra imposta un campo personalizzato su tutti i documenti spuntati (o lo svuota); per nome è il campo con quel nome nello spazio di ogni documento, i documenti di uno spazio senza quel campo vengono saltati.
- Prima Docs mostra cosa cambia: quanti documenti cambiano, quali sono già così, quali vengono saltati e perché (nessun diritto, accorcerebbe la conservazione, …). Poi **Modifica N documenti** modifica esattamente quelli.
- Ogni modifica è nella cronologia del suo documento, segnata come *lotto*. **Annulla** nel messaggio, o **Annulla il lotto** nella cronologia di un documento, ripristina ogni documento del lotto non modificato nel frattempo; la nuova lettura del testo resta. I lotti grandi girano in background con il loro avanzamento.
- Un lotto è una sola decisione per ciò che Docs impara: etichettare 40 lettere insieme insegna come una lettera, non come 40.
- Un agente IA usa lo stesso comando; eliminare o spostare diventa una sola proposta per tutto il gruppo in [Attività](/tasks).

## Email, file Office, PDF con password

- Le **email** (`.eml`, Outlook `.msg`) appaiono come email: da, a, copia, data, oggetto, il testo e i nomi degli allegati. Il testo è mostrato come testo semplice – niente immagini, nulla caricato dall’esterno, nessuno script. I dati dell’intestazione sono anche sotto *Campi personali*, e tutto è ricercabile. Gli allegati sono solo elencati; una casella di posta ([Posta](/help/mail)) li salva come documenti a sé.
- I **file Office** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) ottengono il loro testo senza servizi aggiuntivi: i fogli di calcolo una riga per riga, le presentazioni diapositiva per diapositiva con le note.
- I **PDF con password** (buste paga, estratti conto, alcune fatture) vengono archiviati come sono arrivati. Sul documento inserisci la password e scegli **Apri**: Docs crea una copia generata automaticamente per testo e pagine; compare sotto *File* come *copia sbloccata*, resta per sempre ed è in ogni backup, quindi dopo un ripristino non serve la password. L’originale resta invariato. Può farlo solo una persona, non un agente IA; dopo diverse password errate Docs attende un po’.
- **Ricorda password** (solo se la selezioni): *Solo per questo documento* apre da sé le sue nuove versioni; *Password nota di questo spazio* viene provata su ogni nuovo PDF bloccato lì – comodo per una banca o un gestore telefonico che usa sempre la stessa password. Docs la salva cifrata, non la mostra mai più e prova solo password salvate (nulla viene indovinato); gli agenti IA non ne vedono mai una, ma anche i loro caricamenti vengono aperti. Il documento mostra *Password ricordata* con **Dimentica password**; tutte quelle di uno spazio sono in [Impostazioni](/settings) › *Spazi* › *Password PDF ricordate* (amministratori e chi può scrivervi) con nome, ultimo uso e documenti aperti. Una password dello spazio appena memorizzata viene provata anche una volta sui PDF dello spazio già archiviati e ancora bloccati; il messaggio e l’elenco dicono quanti ne ha aperti.

## Pagine: ruotare, dividere, unire

- **Pagine** su un documento mostra tutte le pagine: ↺ ↻ ruotano una pagina per la visualizzazione (immagini, anteprima, vista grande; una pagina letta con il riconoscimento del testo viene riletta), ✂ tra due pagine segna una divisione, **Dividere in N** crea nuovi documenti da copie delle pagine. **Ai fogli separatori** divide una scansione in blocco ai fogli separatori di Docs.
- **Unire:** spunta due o più documenti nell'elenco e scegli **Unire** nella barra; ordinali con ↑ ↓ – un nuovo documento viene creato da copie delle loro pagine (tutti dello stesso spazio). Il nuovo documento riprende tutte le etichette e ciò che gli originali hanno in comune (tipo, corrispondente, date, importo con la valuta, campi personalizzati, l’ASN se solo uno ne ha uno, il luogo del foglio), la data di distruzione più lontana e tutte le loro note; dove differiscono, scegli tu. Se vuoi, gli originali vanno nel cestino (i loro promemoria aperti e collegamenti passano al nuovo); **Annulla** ripristina lo stato precedente.
- Gli originali non vengono mai modificati: restano come sono, escono dalla pila e sono collegati ai nuovi documenti (*Diviso in*, *Pagine di*, *Unito da*). Le pagine copiate non vengono ricodificate; si possono copiare pagine di PDF e di immagini JPEG e PNG.
- **Le e-mail e i file Office** non si possono dividere né unire (non hanno pagine da copiare), e nemmeno i **PDF con password** finché non sono aperti – dopo solo se la protezione del PDF consente di estrarre pagine; la rotazione funziona sempre una volta aperto. I documenti di **un'altra app** (ERP) qui sono di sola lettura: le loro pagine le modifica l'app.
- **Filtri › Stato › Possibili duplicati** elenca i documenti simili a un altro del loro spazio (stesso mittente, data e importo, o testo quasi uguale). Nulla viene mai eliminato da solo; **Non è un duplicato** sul documento toglie l'avviso.
- **Filtri › Stato › Scansioni incomplete** elenca i documenti le cui pagine sono tutte anche in un altro documento del loro spazio con più pagine (un fascicolo scansionato di nuovo con il foglio mancante). L'avviso sul documento riprende quanto inserito e mette quella incompleta nel cestino; mai da solo. Se lo propone un agente IA, **Accetta…** in [Attività](/tasks) mostra lo stesso controllo e chiede dove i due hanno valori diversi.

## Versioni del file e invio per e-mail

- **Versioni:** sotto *Versioni del file* la pagina del documento elenca ogni versione del suo file – data, dimensione, l’inizio del checksum e chi l’ha salvata; quella attuale è evidenziata, ognuna si apre o si scarica. **Nuova versione** salva un file corretto o più recente; le versioni precedenti restano invariate, testo, pagine e suggerimenti seguono la nuova. I documenti di un’altra app (l’ERP) ricevono le loro versioni da quell’app.
- **Invia per e-mail:** su un documento, o per i documenti spuntati nell’elenco (fino a 50), **Invia per e-mail** invia gli originali all’indirizzo che inserisci – a scelta anche la copia sbloccata di un PDF protetto e il testo letto – tramite il server di posta di questa installazione. Docs non invia mai nulla da solo; un agente IA può solo proporlo ([Attività](/tasks)). La cronologia di ogni documento indica il destinatario, mai il contenuto. Una e-mail porta fino a 20 MB, una persona invia fino a 20 e-mail all’ora (un amministratore può cambiare entrambi).
