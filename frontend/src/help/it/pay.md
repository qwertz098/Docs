# Pagare e file bancari

Contratti e denaro sono compito dell’ERP: Docs è il luogo dove stanno i documenti. Un documento si collega a un contratto con un **tag** (ad esempio «Assicurazione auto»); Docs non tiene contratti, conti o registrazioni propri. Ciò che appartiene al documento resta in Docs.

## Pagare una fattura

- **Riconosciuto nel documento:** scadenza, importo, IBAN e beneficiario vengono letti e proposti come suggerimenti nella pila; le scadenze possono diventare [promemoria](/help/reminders).
- **Codice QR per l’app della banca** accanto a ogni fattura aperta: il **GiroCode** per i pagamenti in euro, la **QR-fattura svizzera** per CHF o EUR verso un IBAN svizzero o del Liechtenstein (indirizzo del beneficiario e riferimento QR o RF si inseriscono una volta sulla fattura). Beneficiario, IBAN, importo e causale si possono cambiare nel riquadro; il codice si aggiorna subito. **Leggi codice QR** porta nel riquadro una QR-fattura o un GiroCode stampato sulla fattura scansionata.
- **Controllo dell’IBAN** per tutti i paesi IBAN, offline: lunghezza, struttura e cifre di controllo; per 13 paesi (ad es. Francia, Italia, Spagna, Belgio, Polonia) anche il carattere di controllo del numero di conto. Nome della banca e BIC vengono dall’elenco bancario integrato (Germania, Austria, Svizzera, Francia, Italia, Spagna, Paesi Bassi, Belgio, Regno Unito e altri). Per gli IBAN tedeschi un amministratore può caricare il file dei codici bancari della Bundesbank (TXT da bundesbank.de) in [Amministrazione › Codici bancari](/admin/bank-codes); ha la precedenza e aggiunge la località.
- **Verifica leggera del beneficiario:** Docs confronta con i beneficiari delle tue fatture e avvisa quando un interlocutore noto ha all’improvviso un nuovo IBAN, o un IBAN noto un altro nome. La vera verifica del beneficiario la fa la tua banca.

Docs non paga e non registra nulla: paghi nell’app della banca, e il tag «pagato» (o il pulsante del workflow «Pagato») segna la fattura.

## I file bancari sono documenti

Estratti conto e file di pagamento da e per la banca restano in Docs come documenti:

- **Estratto conto:** camt.053 e camt.052 (XML), MT940 (`.sta`) e CSV dell’home banking (i formati comuni delle banche tedesche, austriache, svizzere, francesi, olandesi, italiane e spagnole).
- **File di pagamento:** pain.001 (bonifici SEPA), ad esempio prodotto dall’ERP.

Docs li riconosce al salvataggio e imposta il tipo di documento con **conto (IBAN)**, **periodo** o **data di esecuzione**, **totale** (uno per valuta, mai sommati) e **numero di movimenti**: si cercano e si taggano come qualsiasi altro documento. Aperti, si mostrano come **tabella** (data, importo, controparte, causale) invece che come XML o CSV; il file originale resta a un clic. Un CSV in un formato che Docs non conosce resta un normale documento CSV. Docs non registra e non riconcilia nulla.

## Fatture elettroniche

Una **fattura elettronica** – una XRechnung (XML) o un PDF con i dati della fattura allegati (ZUGFeRD, Factur-X) – porta con sé i suoi valori: numero, data della fattura, scadenza, importi lordo, netto e IVA con la valuta, il venditore con partita IVA e IBAN, i riferimenti dell'acquirente e dell'ordine, e se si tratta di una fattura o di una nota di credito. Docs li propone come valori **dalla fattura elettronica**, prima di ciò che legge nel testo: archiviare dalla pila li riprende, e sul documento **Riprendi** compila ciò che è ancora vuoto – un valore che hai impostato tu resta sempre. Una XRechnung senza PDF appare come **tabella** delle sue righe, imposte e totali; un PDF mantiene le sue pagine e mostra sotto i dati della fattura elettronica. Avvisi come «L'imponibile più l'imposta non dà l'importo lordo» compaiono sul documento, nella tua lingua. Docs non registra nulla. Per visualizzare, scaricare e inviare, Docs impagina una XRechnung senza PDF come **PDF** leggibile: venditore, destinatario, righe, imposte, totali, pagamento e note. Ogni pagina dice che Docs l’ha creata dall’XML; il file XML resta l’originale ed è la fattura che fa fede (**Originale** lo scarica).

## Valute

Ogni fattura conserva la sua **valuta** (EUR, CHF, GBP, …); gli importi compaiono con essa nel formato della tua lingua. Il GiroCode è solo per l’euro; la QR-fattura svizzera accetta CHF ed EUR.

## Paese e anno fiscale

In [Impostazioni](/settings) › Paese indichi dove presenti la dichiarazione dei redditi (senza impostazione Docs lo ricava dalla lingua). Le viste «Tasse anno scorso» e «Tasse quest’anno» seguono il suo **anno fiscale**: Regno Unito dal 6 aprile, Australia dal 1° luglio, Nuova Zelanda, India e Hong Kong dal 1° aprile, Sudafrica dal 1° marzo, altrove l’anno solare. Un IBAN di un altro paese riceve la nota «conto all’estero».
