# App desktop

L’app desktop per **Windows, Linux e macOS** mostra Docs in una finestra propria e aggiunge ciò che un browser non può fare: una **cartella sorvegliata**, **Invia a › Docs**, lo **scanner** e un’icona nell’**area di notifica**. Funziona in una di due modalità, scelta al primo avvio:

- **Collegarsi a un server Docs:** Docs gira su un server, un NAS o nella tua azienda; l’app è un client. Sceglila se Docs è già installato da qualche parte o lo usano più persone.
- **Solo questo computer:** l’app avvia il proprio Docs in background – niente server, niente Docker, nessun accesso. I documenti restano nella tua cartella utente. Sceglila per provare Docs o se solo tu lo usi su questo PC. Vedi [Passare a un server](/help/desktop#passare-a-un-server).

![Le due modalità dell’app desktop: collegata a un server Docs o solo questo computer](/help/desktop-modes.png)

## Profili

Ogni account del computer ha le proprie impostazioni. Se più persone condividono un account, aggiungete un **profilo** per persona: ciascuno con il proprio indirizzo di Docs, il proprio collegamento e la propria cartella sorvegliata. I profili si cambiano nella finestra e nell’area di notifica; un file della cartella di un profilo va solo nel Docs di quella persona.

## Collegare

Per un profilo server l’app apre Docs; accedi come al solito. Docs chiede allora **Collegare l’app desktop?** e mostra un codice – l’app mostra lo stesso. Dopo **Collega** l’app riceve una chiave propria: può **solo mettere file nel tuo spazio personale**, nient’altro (né leggere né cercare). In [Impostazioni](/settings) › *App desktop* vedi le app collegate e ne rimuovi una con **Scollega**; anche *Esci ovunque* e il ripristino della password le terminano. La chiave è conservata nel portachiavi del sistema.

Con un servizio di accesso davanti (Authelia) solo i percorsi di caricamento dell’app lo attraversano; Docs controlla la chiave da sé. Con Authentik aggiungi `^/api/v1/device/(claim|me|upload|disconnect)$` ai percorsi senza autenticazione.

## Cartella sorvegliata

Ogni profilo propone `Documenti/Docs/<nome>`; puoi sceglierne un’altra. I nuovi file lì vanno in Docs, **le sottocartelle diventano etichette**. Poi un file passa nella sottocartella **Inviato** (nella lingua del momento in cui è stata creata); i file rifiutati in **Docs-abgelehnt**. Un file ancora in scrittura viene preso solo quando smette di cambiare. **Offline** i file semplicemente aspettano e vengono caricati più tardi. Dall’area di notifica metti in pausa le cartelle sorvegliate.

## Invia a e Apri con

- **Windows:** clic destro sui file › **Invia a › Docs**, oppure *Apri con › Docs*.
- **Linux:** *Apri con › Docs* nel file manager.
- **Riga di comando:** `docs-desktop --send file1.pdf file2.jpg`.

I file vanno al profilo contrassegnato *usato per «Invia a» e lo scanner*; gli originali restano dove sono.

## Scanner

- **Windows:** WIA – gli scanner di quasi tutti i produttori. Scegli lo scanner e scansiona una o più pagine (anche dall’alimentatore); diventano **un solo PDF**. TWAIN non è offerto: WIA copre gli stessi dispositivi.
- **Linux, macOS:** con il programma `scanimage` (pacchetto *sane-utils*, su macOS *sane-backends* da Homebrew) una pagina per clic. Senza di esso la scansione è disattivata.

I PDF esistenti non vengono mai modificati; una scansione diventa un nuovo PDF senza ricomprimere le immagini.

## Solo questo computer

Docs gira su `http://127.0.0.1:<porta>` e risponde solo a questo computer. Gli altri account e programmi del computer non ottengono nulla senza la chiave che l’app conserva nel tuo portachiavi.

- **Porta locale:** 8765 per impostazione predefinita (o la successiva libera). Si cambia nell’app in *Questo computer*; se la porta è occupata all’avvio, l’app lo dice e ne propone una libera.
- **Riconoscimento del testo:** tedesco e inglese arrivano con l’app su Windows; altre lingue in [Impostazioni](/settings/ocr-languages) › Amministrazione › *Lingue del riconoscimento del testo*. Su Linux e macOS installa Tesseract (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **IA:** l’app non porta modelli di IA. Suggerimenti, domande, riconoscimento del testo con IA delle scansioni difficili e ricerca semantica usano un fornitore che scegli in [Impostazioni › IA](/settings/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter o un servizio proprio (ad esempio un Ollama o LM Studio che fai girare tu) – oppure gli agenti del tuo abbonamento. Il contenuto dei documenti va a un servizio esterno solo dopo la tua conferma. Senza IA tutto funziona con regole e apprendimento.
- **Strumenti di IA** su questo computer (Claude Code, Claude Desktop, altri client MCP): vedi [IA](/help/ai).
- Log: *Questo computer › Apri i log*. Se Docs si ferma inaspettatamente, l’app lo riavvia.

## Passare a un server

Tra le due modalità non c’è sincronizzazione. Per traslocare:

1. Nel Docs dell’app: [Impostazioni › Backup](/settings/backup) – crea un set di backup.
2. Installa Docs sul server e ripristina lì il set di backup ([Backup](/help/backup)).
3. Nell’app: aggiungi un profilo **Collegarsi a un server Docs**, poi rimuovi il profilo *Questo computer* (i suoi dati restano nella tua cartella utente finché non li elimini).

## Installare

I programmi di installazione per Windows (`.exe`), Linux (`.deb`, `.rpm`, AppImage) e macOS (`.dmg`, Apple silicon e Intel) sono nella pagina delle versioni. Non sono ancora firmati: Windows SmartScreen chiede una volta (*Ulteriori informazioni › Esegui comunque*); su macOS apri l’app la prima volta con clic destro › **Apri** (oppure *Impostazioni di Sistema › Privacy e sicurezza › Apri comunque*).
