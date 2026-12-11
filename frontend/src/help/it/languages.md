# Lingue

Docs parla inglese, tedesco, francese, spagnolo, italiano, cinese e giapponese. Cambia la lingua in [Impostazioni › Generale](/settings); senza una scelta Docs segue il browser.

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
