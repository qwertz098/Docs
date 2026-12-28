# Lingue

Docs parla inglese, tedesco, francese, spagnolo, italiano, cinese e giapponese. Cambia la lingua in [Impostazioni › Generale](/settings); senza una scelta Docs segue il browser.

**Schema di colori** (Impostazioni › Generale, per browser): *Automatico* (l’aspetto Werkbank, chiaro o scuro come il sistema) oppure Werkbank, Solarized e SolidCraft, ciascuno chiaro o scuro – gli stessi schemi delle altre applicazioni della suite Werkbank. **Aspetto** *Contrasto* scurisce testo e linee per la luce del sole e gli schermi deboli. **Icone**: *Automatico* (*Sottile* con lo schema Werkbank, *Colore* con gli altri) oppure uno dei cinque stili della suite: Sottile, Accento, Grigio, Colore, Pieno.

**Colore** (per browser): *Discreto* (predefinito) o *Colorato* – tipi di documento, tag, icone del menu, riquadri e titoli nei colori dello schema scelto, il testo mantiene il suo colore (di più in [Statistiche › Più colore](/help/stats)).

## Lingue del riconoscimento testo

Tesseract, il riconoscimento testo integrato, legge **tedesco e inglese**. Le altre lingue sono facoltative: un amministratore le installa in [Amministrazione › Lingue del riconoscimento testo](/admin/ocr-languages) – francese, spagnolo, italiano, cinese, giapponese e circa altre 25, da 1 a 8 MB ciascuna, scaricate dal repository ufficiale `tesseract-ocr/tessdata_fast` (versione 4.1.0, checksum verificato) – oppure le indica nel file `.env` come `DOCS_OCR_LANGS=fra spa ita chi_sim jpn`; in tal caso vengono caricate all’avvio. Tedesco e inglese restano sempre.

Ogni documento viene letto nella **sua** lingua: quella del suo livello di testo, se ne ha uno, altrimenti quella della persona che lo porta (per posta e cartelle: il paese dell’installazione), più l’inglese, solo tra le lingue installate. Se la prima pagina risulta in un’altra lingua installata, Docs la rilegge con quella. Le scansioni in cinese e giapponese vengono riconosciute meglio se chi le porta usa Docs in cinese o giapponese. Lo stato (ⓘ nella barra laterale) mostra le lingue installate. `DOCS_OCR_LANGUAGES=deu+fra` fissa invece un elenco per ogni pagina.

## Aggiungere una lingua

Ogni lingua è un file con tutti i testi e una cartella con l'aiuto:

- `frontend/src/locales/<code>.json` – copia `en.json`, traduci i valori, lascia le chiavi. I testi mancanti vengono mostrati in inglese.
- `frontend/src/help/<code>/<topic>.md` – un file per ogni argomento dell'aiuto, la prima riga `# Title` è il titolo. Gli argomenti mancanti vengono mostrati in inglese.
- `npm run check-i18n` controlla chiavi, segnaposto e forme plurali; `--strict` segnala come errore anche i testi mancanti.

La nuova lingua compare da sola nel menu e viene caricata solo quando qualcuno la sceglie.

## Segnaposto e plurali

- `{0}`, `{1}` vengono compilati dal programma e devono restare.
- I plurali seguono le regole della lingua: `{0, plural, one {# page} other {# pages}}`. Le lingue con più forme aggiungono `few`, `many` …; le lingue senza plurale (cinese, giapponese) hanno bisogno solo di `other`. `#` è il numero.
- Date, importi e dimensioni vengono formattati dal browser per la lingua – niente da tradurre.
