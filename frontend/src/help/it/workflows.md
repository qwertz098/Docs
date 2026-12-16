# Flussi di lavoro e attività

I flussi di lavoro sono una cassetta degli attrezzi: **quando** succede qualcosa **e** valgono delle condizioni, **allora** partono delle azioni. Configurali in [Impostazioni › Flussi di lavoro](/settings/workflows). Con più persone gli amministratori modificano i flussi comuni.

- **Eventi:** arriva un documento, viene archiviato, viene impostato un tag, si avvicina una data, un ritmo (ogni giorno, ogni settimana, ogni mese), un pulsante, un **valore cambia** (a scelta: tag, tipo, corrispondente, importo, una data, un campo proprio…; salvare di nuovo gli stessi valori non è una modifica, e la modifica di un flusso non lo riavvia mai).
- **Condizioni:** tipo, etichette, corrispondente, importo, scadenza, stato, via d'ingresso (*fonte*), **casella** (il nome della casella da cui è arrivata una mail, es. *Inviati*), testo e campi propri. All'*arrivo di un documento* il tipo spesso è solo suggerito – per «casella è Inviati e tipo è fattura» usa *viene archiviato*.
- **Azioni:** aggiungere o rimuovere tag, impostare un campo (ad esempio today, today+14, il suggerimento), ricordare (con un campo **A**: persone, uno spazio, un gruppo o lo spazio del documento, vedi [Promemoria](/help/reminders)), scrivere nel registro.
- **Pulsanti** (ad esempio "Pagato") compaiono su ogni documento a cui si adattano le loro condizioni – anche come link nei promemoria.
- Modelli già pronti: *Riconosci fattura, Ricorda prima della scadenza, Pagato*; disattivati *Documenti non elaborati* e *Distruggi il foglio*.
- **Applica ai documenti esistenti** (su un flusso salvato) esegue le sue azioni sui documenti già presenti che soddisfano le sue condizioni: prima un’anteprima, poi un lotto che si può annullare; per i documenti vecchi non partono messaggi, un passo di promemoria imposta solo la sua etichetta di attività.
