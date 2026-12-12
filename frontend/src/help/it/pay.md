# Contratti e conti

In [Contratti e conti](/accounts) Docs raccoglie ciò che appartiene a un contratto: **conto, prestito, pensione, assicurazione, risparmio**.

- **Documenti:** tutto ciò che cita il numero di contratto o l'IBAN gli appartiene automaticamente; gli altri si possono collegare a mano.
- **Andamento:** valori dai documenti – saldo per estratto conto, pensione prevista per comunicazione annuale, debito residuo per rendiconto annuale del prestito, valore di riscatto. Nulla viene calcolato; i valori presi dal testo sono **proposte** (punto vuoto nel grafico), i saldi dai file degli estratti conto sono confermati subito.
- **Scadenze:** data di disdetta e fine del contratto vanno nel calendario del telefono e diventano promemoria.

## Conti

I conti sono contratti di tipo «conto». Il loro valore è l’**ultimo saldo noto** da un estratto. I movimenti provengono da **file di estratto conto** (CAMT.053/052, MT940, CSV dall’home banking). Docs non si collega mai a una banca.

- Dopo un’importazione Docs propone quale movimento appartiene a quale fattura aperta (importo e valuta, numero di fattura, riferimento di pagamento, IBAN, nome, data). **Solo proposte:** tu confermi, poi la fattura risulta pagata.
- «Senza documento» elenca i movimenti senza ricevuta; collegane una o segna «non serve documento».
- **Bonifico:** spunta le fatture aperte, controllale, crea un file **pain.001** e caricalo nell’home banking. I file SEPA sono **solo in euro**.
- **Verificato prima che tu lo riceva:** ogni file pain.001 (versione 09 o 03, addebito singolo o cumulativo, istantaneo) viene controllato secondo le regole dello schema ISO 20022 e le regole SEPA dell’EPC e delle banche tedesche: ordine degli elementi, formato IBAN e BIC, importi, lunghezze dei testi, set di caratteri SEPA, euro, somme. Un file che non le rispetta non viene offerto. I file XSD ufficiali non possono essere distribuiti con Docs; un amministratore può metterli nella cartella `DOCS_PAIN_XSD_DIR` (predefinita `xsd` nella cartella dei dati) e Docs li usa anche per la verifica. Manca ancora una prova con una banca reale: controlla il primo file nell’home banking prima di inviarlo.
- **Schemi ufficiali** (scaricali tu, poi in `DOCS_PAIN_XSD_DIR`): il [catalogo dei messaggi ISO 20022](https://www.iso20022.org/iso-20022-message-definitions) per pain.001.001.09, l’[archivio dei messaggi ISO 20022](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive) per pain.001.001.03, le [linee guida del bonifico SEPA](https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook) (EPC132-08) e del [bonifico istantaneo SEPA](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp) (EPC122-16) dell’EPC, e l’[Anlage 3 dell’accordo DFÜ](https://www.ebics.de/de/datenformate) delle banche tedesche. [Impostazioni › Codici bancari](/settings/bank-codes) mostra gli stessi link e quali file di schema Docs ha trovato.
- **Codice QR** accanto a ogni fattura aperta per l’app della banca: il **GiroCode** per i pagamenti in euro, la **QR-fattura svizzera** per CHF o EUR verso un IBAN svizzero o del Liechtenstein (indirizzo del beneficiario e riferimento QR o RF si inseriscono una volta sulla fattura). **Leggi codice QR** porta nel riquadro di pagamento una QR-fattura o un GiroCode stampato sulla fattura scansionata.
- **Verifica IBAN** per tutti i paesi IBAN, offline: lunghezza, struttura e cifre di controllo; per 13 paesi (ad es. Francia, Italia, Spagna, Belgio, Polonia) anche il carattere di controllo del numero di conto. Nome della banca e BIC provengono dall’elenco bancario integrato (Germania, Austria, Svizzera, Francia, Italia, Spagna, Paesi Bassi, Belgio, Regno Unito e altri). Per gli IBAN tedeschi un amministratore può caricare il file dei codici bancari della Bundesbank (TXT da bundesbank.de) in [Impostazioni › Codici bancari](/settings/bank-codes); prevale e aggiunge la località. Docs controlla anche il tuo storico e avvisa quando un corrispondente noto ha improvvisamente un nuovo IBAN. La vera verifica del beneficiario la fa la tua banca.

## Valute

Ogni conto e ogni contratto ha una **valuta** (EUR, CHF, GBP, …). Gli importi sono mostrati con la loro valuta nel formato della tua lingua. I movimenti mantengono la valuta dell’estratto.

## CSV di qualsiasi banca

Ogni banca scrive il suo CSV in modo diverso. Docs riconosce i formati comuni di Germania, Austria, Svizzera, Francia, Paesi Bassi, Italia e Spagna. Per un formato sconosciuto mostra le prime righe e chiede una volta quale colonna è la data, l’importo (o addebito e accredito), il nome, l’IBAN, la causale e il riferimento, come sono scritti date e importi, il separatore e la riga di intestazione. Docs **ricorda le colonne per conto**; «Dimentica le colonne CSV» se la banca cambia la sua esportazione.

## Paese e anno fiscale

In [Impostazioni](/settings) › Paese indichi dove presenti la dichiarazione dei redditi (senza impostazione Docs lo ricava dalla lingua). Le viste «Tasse anno scorso» e «Tasse quest’anno» seguono il suo **anno fiscale**: Regno Unito dal 6 aprile, Australia dal 1° luglio, Nuova Zelanda, India e Hong Kong dal 1° aprile, Sudafrica dal 1° marzo, altrove l’anno solare.

## Separatore decimale e formato della data

Docs legge il separatore decimale e il formato della data dai dati, anche per un formato sconosciuto, e li inserisce. Un importo deve corrispondere al separatore decimale: l'altro segno può solo raggruppare le migliaia a tre a tre (`1.044,70` con virgola decimale, `1,044.70` con punto decimale); tutto il resto viene rifiutato, così un'impostazione sbagliata non salva mai un importo sbagliato. I valori leggibili in due modi (`1.044` da solo) e le date che corrispondono a due formati (`01/02/2026`) sono segnalati nell'anteprima, e l'importazione attende che tu confermi il separatore decimale o il formato della data; un modello di paese li decide.
