# App desktop

L’app desktop per **Windows, Linux e macOS** mostra Docs in una finestra propria e aggiunge ciò che un browser non può fare: **cartelle sorvegliate**, **Invia a › Docs**, lo **scanner** e un’icona nell’**area di notifica**. Funziona in una di due modalità, scelta al primo avvio:

- **Collegarsi a un server Docs:** Docs gira su un server, un NAS o nella tua azienda; l’app è un client. Sceglila se Docs è già installato da qualche parte o lo usano più persone.
- **Solo questo computer:** l’app avvia il proprio Docs in background – niente server, niente Docker, nessun accesso. I documenti restano nella tua cartella utente. Sceglila per provare Docs o se solo tu lo usi su questo PC. Vedi [Passare a un server](/help/desktop#passare-a-un-server).

![Le due modalità dell’app desktop: collegata a un server Docs o solo questo computer](/help/desktop-modes.png)

## Profili

Ogni account del computer ha le proprie impostazioni. Se più persone condividono un account, aggiungete un **profilo** per persona: ciascuno con il proprio indirizzo di Docs, il proprio collegamento e le proprie cartelle sorvegliate. I profili si cambiano nella finestra e nell’area di notifica; un file della cartella di un profilo va solo nel Docs di quella persona.

I profili tengono separati accessi e cartelle, ma **non sono un confine di sicurezza**: chi usa questo account del computer può aprire ogni profilo; dove conta, dai a ogni persona il proprio account. Su macOS 14 e successivi ogni profilo ha il proprio archivio del browser; sui macOS precedenti tutti ne condividono uno, quindi cambiando profilo l’altro viene disconnesso nella sua finestra. **Rimuovere un profilo** elimina i suoi file ancora in attesa nell’app (Invia a, scansioni non ancora inviate) e il suo accesso nella finestra, e chiude la sua chiave in Docs – più tardi, appena Docs è raggiungibile, se ora non è possibile.

## Collegare

Per un profilo server l’app apre Docs; accedi come al solito. Docs chiede allora **Collegare l’app desktop?** e mostra un codice – l’app mostra lo stesso. Dopo **Collega** l’app riceve una chiave propria: può **solo mettere file nel tuo spazio personale** e chiedere quali dei suoi file Docs ha già, nient’altro (non cerca; legge solo se consenti *Archivio come unità*, vedi sotto). In [Impostazioni](/settings) › *App desktop* vedi le app collegate e ne rimuovi una con **Scollega**; anche *Esci ovunque* e il ripristino della password le terminano. La chiave è conservata nel portachiavi del sistema.

Con un servizio di accesso davanti (Authelia) solo i percorsi di caricamento dell’app lo attraversano; Docs controlla la chiave da sé. Con Authentik aggiungi `^/api/v1/device/(claim|me|upload|has-files|disconnect)$` e `^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$` ai percorsi senza autenticazione.

Una chiave non usata per un anno scade da sola; ogni caricamento la rinnova. Gli amministratori vedono lì le app desktop di ogni persona e possono scollegarne qualsiasi. Ricollegare un profilo chiude la sua vecchia chiave. Un indirizzo con `http://` fuori da questo computer e dalla rete di casa viene accettato solo dopo un chiaro avviso: documenti e chiave attraverserebbero la rete senza cifratura – usa `https://`.

## Cartelle sorvegliate

Un profilo sorveglia quante cartelle vuoi; propone `Documenti/Docs/<nome>`, **Aggiungi cartella…** ne aggiunge altre. I nuovi file al loro interno vanno in Docs. Ogni cartella ha le proprie **impostazioni**: etichette per ogni file, un corrispondente, un tipo di documento, campi personalizzati (`Nome=Valore`) e i **livelli delle sottocartelle** – vuoto, ogni nome di sottocartella diventa un’etichetta; altrimenti come nello script delle cartelle, ad es. `korrespondent,feld:Jahr` fa di `Stadtwerke/2026/fattura.pdf` un documento del corrispondente *Stadtwerke* con il campo *Jahr* = 2026.

- **Lascia i file dove sono** (predefinito per una nuova cartella): l’app ricorda il checksum (SHA-256) di ogni file. Un file rinominato o copiato non viene inviato di nuovo; uno modificato sul posto diventa una **nuova versione** del suo documento (etichette e valori restano).
- **Sposta in una sottocartella:** un file inviato va in **Gesendet** (o *Inviato*, nella lingua di quel momento), con le sue sottocartelle; i file rifiutati vanno in **Docs-abgelehnt**. Una cartella di una versione precedente dell’app continua così.
- **Elimina:** un file inviato viene eliminato; i file rifiutati vanno in **Docs-abgelehnt**.

**Escludi** accetta modelli, uno per riga: `*` e `?` all’interno di un nome, `**` attraverso le cartelle; senza `/` un modello vale per i nomi di file e cartelle (`Thumbs.db`, `Bozze`), con `/` per il percorso nella cartella (`Archivio/*.pdf`). Una nuova cartella parte con `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak` e `*.lnk`; i download parziali e i nomi che iniziano con un punto vengono sempre saltati.

Un file ancora in scrittura viene preso solo quando smette di cambiare. **Offline** i file semplicemente aspettano e vengono caricati più tardi. L’area di notifica mette in pausa tutte le cartelle sorvegliate, le impostazioni di una cartella la disattivano da sola. Ogni cartella mostra quando è stata controllata l’ultima volta, l’ultimo file inviato e cosa non è andato; **Controlla ora** guarda subito, anche durante la pausa dopo che Docs non ha risposto.

Prima di inviare, l’app chiede a Docs quali dei nuovi file ha già – solo tra i documenti che puoi vedere, solo per checksum – e li salta. Solo Docs stesso sposta un file in **Docs-abgelehnt** (un tipo che non accetta, troppo grande); un errore di un proxy davanti o un indirizzo sbagliato lascia il file in attesa. Un file che non si può leggere (aperto da un altro programma) viene saltato e mostrato, gli altri proseguono. Un file cambiato durante l’invio resta e viene ricaricato appena è stabile; un file che Docs ha già non viene mai inviato due volte.

## Invia a e Apri con

- **Windows:** clic destro sui file › **Invia a › Docs**, oppure *Apri con › Docs*.
- **Linux:** *Apri con › Docs* nel file manager.
- **Riga di comando:** `docs-desktop --send file1.pdf file2.jpg`.

I file vanno al profilo contrassegnato *usato per «Invia a» e lo scanner*; gli originali restano dove sono.

## Scanner

- **Windows:** WIA – gli scanner di quasi tutti i produttori. Scegli lo scanner e scansiona una o più pagine (anche dall’alimentatore); diventano **un solo PDF**. TWAIN non è offerto: WIA copre gli stessi dispositivi.
- **Linux, macOS:** con il programma `scanimage` (pacchetto *sane-utils*, su macOS *sane-backends* da Homebrew) una pagina per clic. Senza di esso la scansione è disattivata.

I PDF esistenti non vengono mai modificati; una scansione diventa un nuovo PDF senza ricomprimere le immagini.

## Archivio come unità

In *Profili*, **Mostra l’archivio come unità** mostra ciò che puoi leggere in Docs come cartelle in Esplora file (Windows) o nel file manager (Linux): **Etichette**, **Corrispondenti**, **Tipi**, **Anni**. Una cartella di etichetta contiene i suoi documenti e, come sottocartelle, le etichette sotto di essa e quelle che i suoi documenti portano in più – *Etichette › A › B* contiene i documenti con A e B, e così via fino al singolo documento. Un file si chiama `<data> <titolo>.<estensione>`; pagine web e file Office arrivano come il loro PDF, tutto il resto come originale.

- **Prima consentirlo:** l’app legge solo dopo che lo consenti in Docs in [Impostazioni](/settings) › *App desktop* › **Archivio come unità** (l’app apre quella pagina con **Consenti in Docs**). Lì puoi revocarlo in qualsiasi momento; il caricamento continua. L’unità mostra esattamente ciò che puoi leggere in Docs.
- **Windows:** l’unità compare come **Docs (<profilo>)** nel riquadro di spostamento di Esplora file, come OneDrive. Un file viene caricato solo quando lo apri (*solo online*); *Mantieni sempre su questo dispositivo* e *Libera spazio* funzionano come al solito.
- **Linux:** l’unità viene montata con FUSE in `~/Docs (<profilo>)` (modificabile); un utente normale ha bisogno di `fusermount3` (pacchetto *fuse3*).
- **Sola lettura:** eliminare, rinominare e spostare vengono rifiutati – fallo in Docs; l’app dice perché. I file messi nella cartella **Eingang** in alto vengono caricati come quelli della cartella sorvegliata e poi la lasciano; su Windows un file messo altrove viene spostato in *Eingang*.
- Le modifiche in Docs compaiono dopo pochi secondi (*Cerca modifiche ogni … secondi*, 30 di default, e quando una finestra dell’app riceve il focus). macOS non è ancora supportato: servono un File Provider e un account sviluppatore Apple.

## Solo questo computer

Docs gira su `http://127.0.0.1:<porta>` e risponde solo a questo computer. Gli altri account e programmi del computer non ottengono nulla senza la chiave che l’app conserva nel tuo portachiavi.

- **Porta locale:** 8765 per impostazione predefinita (o la successiva libera). Si cambia nell’app in *Questo computer*; se la porta è occupata all’avvio, l’app lo dice e ne propone una libera.
- **Riconoscimento del testo:** tedesco e inglese arrivano con l’app su Windows; altre lingue in [Amministrazione](/admin/ocr-languages) › *Lingue del riconoscimento del testo*. Su Linux e macOS installa Tesseract (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **IA:** l’app non porta modelli di IA. Suggerimenti, domande, riconoscimento del testo con IA delle scansioni difficili e ricerca semantica usano un fornitore che scegli in [Amministrazione › IA](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio proprio (ad esempio un Ollama o LM Studio che fai girare tu) – oppure gli agenti del tuo abbonamento. Il contenuto dei documenti va a un servizio esterno solo dopo la tua conferma. Senza IA tutto funziona con regole e apprendimento.
- **Strumenti di IA** su questo computer (Claude Code, Claude Desktop, altri client MCP): vedi [IA](/help/ai).
- Log: *Questo computer › Apri i log*. Se Docs si ferma inaspettatamente, l’app lo riavvia.
- **File HTML** (ad esempio e-mail o fatture salvate): l’app li trasforma in PDF con la vista web del sistema – WebView2 su Windows, WebKit su macOS e Linux –, come Gotenberg su un server. In modo invisibile, senza JavaScript e senza caricare nulla da internet: immagini e caratteri esterni mancano quindi nel PDF. *Questo computer* mostra **Visualizzazione HTML: attiva**. I file Office restano qui al testo.

- **Sicurezza:** l’app parla solo con il proprio Docs – verifica una prova prima di consegnare la sua chiave o un file – e tiene la cartella dei dati leggibile solo dal tuo account. Un Docs rimasto in esecuzione dopo un arresto anomalo dell’app viene chiuso all’avvio successivo; due non lavorano mai sugli stessi dati.

## Passare a un server

Tra le due modalità non c’è sincronizzazione. Per traslocare:

1. Nel Docs dell’app: [Amministrazione › Backup](/admin/backup) – crea un set di backup.
2. Installa Docs sul server e ripristina lì il set di backup ([Backup](/help/backup)).
3. Nell’app: aggiungi un profilo **Collegarsi a un server Docs**, poi rimuovi il profilo *Questo computer* (i suoi dati restano nella tua cartella utente finché non li elimini).

## Installare

I programmi di installazione per Windows (`.exe`), Linux (`.deb`, `.rpm`; usano WebKitGTK e GTK del sistema, nessun AppImage; Ubuntu 26.04 o una distribuzione con almeno glibc 2.43 e WebKitGTK 2.52 – Debian 12/13 e Ubuntu 22.04/24.04 sono troppo vecchi) e macOS (`.dmg`, solo Apple silicon, non i Mac Intel) sono nella pagina delle versioni. Non sono ancora firmati: Windows SmartScreen chiede una volta (*Ulteriori informazioni › Esegui comunque*); su macOS apri l’app la prima volta con clic destro › **Apri** (oppure *Impostazioni di Sistema › Privacy e sicurezza › Apri comunque*).

## Aggiornamenti

L’app cerca una nuova versione all’avvio e una volta al giorno (*Informazioni › Cerca aggiornamenti*, attivo per impostazione predefinita; **Cerca ora** cerca subito). A GitHub va solo la richiesta del numero di versione più recente – nessun documento, nessuna impostazione, nessun identificativo. Se ce n’è una, l’area di notifica e la finestra mostrano **Aggiornamento a <versione> disponibile**.

Su Windows e macOS, **Installa e riavvia** la installa con un clic: l’app scarica l’aggiornamento, ne verifica la firma, ferma in modo pulito *Solo questo computer*, installa e si riavvia. Senza il tuo clic non viene mai installato nulla. Prima di modificare il database, Docs crea da sé un set di backup all’avvio successivo. Su Linux e in una build senza firma, l’app mostra solo **Nuova versione <versione>** con un link alla pagina della versione; lì si prende il nuovo pacchetto o programma di installazione.

Se il tuo server Docs richiede un’app più recente, il profilo mostra **Il server richiede almeno la versione <versione>** con la stessa azione.

## Per gli amministratori: preimpostare un server

Per una distribuzione si può preimpostare l’indirizzo di Docs, con `docs-desktop --server https://docs.example.com` o un file `docs-desktop.json`:

```json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
```

- **Windows:** mettere il file accanto al `.exe` di installazione; il programma di installazione lo copia nella cartella di installazione, accanto a `docs-desktop.exe`.
- **macOS:** accanto a `Docs.app` o come `/Library/Application Support/Docs/docs-desktop.json`.
- **Linux:** `/etc/docs-desktop.json` (o accanto al programma).

Al primo avvio senza profilo, l’app crea così il profilo server e passa subito al codice per collegarsi; non modifica mai i profili esistenti. `label` dà il nome al profilo (vuoto: nome del computer e dell’account), `local_allowed: false` nasconde *Solo questo computer*. Un indirizzo `http://` su internet chiede prima conferma, come quando lo si digita.
