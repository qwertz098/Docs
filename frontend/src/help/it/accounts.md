# Contratti e conti

In [Contratti e conti](/accounts) Docs raccoglie ciò che appartiene a un contratto: **conto, prestito, pensione, assicurazione, risparmio**.

- **Documenti:** tutto ciò che cita il numero di contratto o l'IBAN gli appartiene automaticamente; gli altri si possono collegare a mano.
- **Andamento:** valori dai documenti – saldo per estratto conto, pensione prevista per comunicazione annuale, debito residuo per rendiconto annuale del prestito, valore di riscatto. Nulla viene calcolato; i valori presi dal testo sono **proposte** (punto vuoto nel grafico), i saldi dai file degli estratti conto sono confermati subito.
- **Scadenze:** data di disdetta e fine del contratto vanno nel calendario del telefono e diventano promemoria.

## Conti

I conti sono contratti di tipo "conto". Il loro valore è l'**ultimo saldo noto** da un estratto conto. I movimenti arrivano dai **file degli estratti conto** (CAMT.053/052, MT940, CSV dall'home banking). Docs non si collega mai a una banca.

- Dopo un'importazione Docs propone quale movimento appartiene a quale fattura aperta (importo, numero di fattura, IBAN, nome, data). **Solo proposte:** tu confermi, poi la fattura risulta pagata.
- "Senza documento" elenca i movimenti a cui manca una ricevuta; collegane una o segna "Non serve un documento".
- **Bonifico:** spunta le fatture aperte, verificale, crea un file **pain.001** e caricalo nel tuo home banking.
- **GiroCode:** un codice QR accanto a ogni fattura aperta per l'app della banca.
- **Controllo IBAN:** cifre di controllo, lunghezza, banca (per gli IBAN tedeschi dal file dei codici bancari della Bundesbank – il file TXT di bundesbank.de, che un amministratore carica in [Impostazioni › Codici bancari](/settings/bank-codes); senza di esso gli IBAN vengono comunque controllati, mancano solo nome della banca e BIC) e la tua cronologia – Docs avvisa quando un corrispondente noto ha all'improvviso un nuovo IBAN. La vera verifica del beneficiario la fa la tua banca.
