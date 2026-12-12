# Oggetti

Un **oggetto** è qualcosa i cui documenti e costi vanno insieme: una casa, un appartamento, un’auto. In [Oggetti](/objects) ogni oggetto raggruppa i suoi documenti con un **proprio tag** e tiene traccia dei costi a grandi linee – volutamente semplice: niente affitti, niente inquilini, niente contabilità.

## Creare un oggetto

**Nuovo oggetto:** scegli il tipo (**Immobile** o **Veicolo**; un amministratore può aggiungerne altri), un nome, lo spazio a cui appartiene, l’indirizzo (immobile) o la targa (veicolo) e per un immobile la superficie abitabile in m². Docs crea insieme il tag (o usa un tag esistente con quel nome). Chi può leggere o scrivere nello spazio può leggere o modificare l’oggetto – gruppi compresi.

Ogni documento di quello spazio con il tag appartiene all’oggetto: taggalo nella pila, con una [regola di archiviazione](/help/filing), un [workflow](/help/workflows) o `#tag` in una mail inoltrata.

## Costi

Da ogni documento taggato Docs legge:

- l’**importo**,
- il **periodo** – un periodo di fatturazione nella lettera («periodo dal 01.07.2025 al 30.06.2026», «per l’anno 2026»), altrimenti la data del documento,
- la **categoria di costo** – immobile: elettricità, gas, acqua/fognatura, riscaldamento, rifiuti, pulizia strade, IMU, assicurazione, riparazione/manutenzione; veicolo: carburante/ricarica, assicurazione, bollo auto, officina/manutenzione, revisione, pneumatici, parcheggio/pedaggi, finanziamento/leasing,
- per un veicolo il **chilometraggio** (le fatture dell’officina di solito lo riportano).

Sono **proposte**: controllale in *Costi da confermare*, correggi ciò che è sbagliato e **Conferma** – oppure segna un documento come **Non è un costo** (un contratto, una lettera). Contano solo i costi confermati. Togliere il tag a un documento (o spostarlo in un altro spazio) mette da parte il suo costo confermato – non contato, non mostrato – e rimettere il tag lo riporta invariato; un costo che nessuno ha ancora confermato viene semplicemente riletto. Una nota di credito viene proposta come costo negativo (denaro restituito), un sollecito di pagamento senza importo perché ripete una fattura – inserisci la spesa di sollecito se deve contare.

## Costi per anno

La pagina dell’oggetto mostra i costi **per anno e categoria** in tabella e grafico, la variazione rispetto all’anno prima e – dove il riferimento è noto – i costi **per m²** (superficie abitabile) o **per 100 km** (chilometri percorsi nell’anno dalle letture del contachilometri). Un costo il cui periodo copre due anni viene ripartito tra essi in base ai giorni. **CSV (tabella)** e **CSV (tutti i costi)** scaricano le cifre per un foglio di calcolo, nella tua lingua. Importi in valute diverse non vengono mai sommati: i totali, per m² e per 100 km sono nella valuta della maggior parte dei costi, e i costi in un’altra valuta hanno un proprio totale (anche nell’elenco degli oggetti e nel CSV).

## Imparare le categorie

Docs riconosce una categoria dalle sue parole chiave e impara da ciò che confermi – per spazio, come per i tag: dopo alcune bollette dell’acqua confermate dello stesso fornitore, la successiva viene proposta come acqua anche se la parola non compare. Ciò che è stato appreso si trova in [Impostazioni › Appreso](/settings/learned) (*Categorie di costo degli oggetti*), dove puoi eliminarlo. Nulla di quanto appreso in uno spazio compare in un altro.

## Per altri programmi

Gli oggetti, i loro documenti e i costi letti sono raggiungibili tramite API e MCP con gli stessi permessi. Un’app per affitti o l’ERP può fare di più (inquilini, canoni, rendiconto delle spese) e usare Docs per i documenti.
