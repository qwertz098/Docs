# Importazione da Paperless-ngx e Papra

In [Impostazioni › Importazione](/settings/import) (amministratori) trasferisci documenti da Paperless-ngx, Papra o da un backup di Docs – con tag, corrispondenti, tipi, testo, ASN, note e campi personali. I file restano bit per bit, il testo esistente viene ripreso (nessun secondo riconoscimento del testo). Ciò che è già presente viene saltato, quindi una seconda esecuzione aggiunge solo le novità. I documenti importati contano come archiviati; i flussi di lavoro non partono per loro.

Prima **Verifica** (conta ciò che c'è), poi **Avvia importazione**. L'importazione gira in background e può essere interrotta.

## Paperless-ngx: esportazione (consigliata)

1. Esporta in Paperless: `docker compose exec webserver document_exporter ../export` (senza `--passphrase`; funziona anche `--zip`).
2. Nel `.env` di Docs: `PAPERLESS_IMPORT_DIR=/path/to/paperless/export` – Docs vede la cartella in sola lettura come `/import/paperless`.
3. Importazione › Paperless-ngx: esportazione, scegli la cartella, Verifica, Avvia.

Vengono ripresi: titolo, contenuto, data, corrispondente, tipo, tag con la loro regola di assegnazione e il loro colore, ASN, note e campi personalizzati. I documenti con il tag della posta in arrivo di Paperless finiscono nella pila. Il cestino solo se spuntato.

## Paperless-ngx: API

L'indirizzo e un token API (Paperless: profilo › API auth token). Il token viene usato solo per questa esecuzione e non viene salvato. Utile quando Paperless gira su un'altra macchina.

## Papra: cartella dati

Papra non ha un'esportazione propria; Docs legge direttamente la sua cartella dati:

1. Nel `.env` di Docs: `PAPRA_IMPORT_DIR=/path/to/papra/app-data` (la cartella con `db/` e `documents/`).
2. Importazione › Papra: cartella dati, Verifica, Avvia.

I file che Papra conserva cifrati arrivano solo tramite l'API.

## Papra: API

L'indirizzo e una chiave API con i permessi `organizations:read`, `documents:read` e `tags:read` (Papra: impostazioni › chiavi API). Vengono riprese tutte le organizzazioni dell'account.

## Backup di Docs

Un set di backup sotto `/import` o nella cartella di backup – per passare da un'installazione a un'altra o per unirne due.
