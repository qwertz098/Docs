# Backup

Un backup è una **cartella leggibile** che si apre senza Docs:

```
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

Tutto si trova in [Amministrazione › Backup](/admin/backup) (amministratori).

## Backup pianificati

- **Frequenza:** ogni giorno, ogni settimana o ogni mese a un orario. Gli appuntamenti persi mentre Docs era spento vengono recuperati al successivo avvio.
- **Completo o differenziale:** con il completo ogni backup contiene ogni file. Il differenziale fa un backup completo ogni settimana o ogni mese e nel frattempo salva solo ciò che è stato aggiunto (`..._diff`, che rimanda al backup completo accanto).
- **A rotazione:** gli N backup completi più recenti restano insieme ai loro differenziali; quelli più vecchi vengono rimossi. I backup fatti a mano non vengono mai rimossi.

## Destinazione

- **Cartella di backup:** un volume a sé in Compose (`DOCS_BACKUP_PATH`), meglio su un altro disco o su una condivisione del NAS.
- **WebDAV:** Nextcloud, ownCloud, la maggior parte dei NAS – indirizzo della cartella, utente, password.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP e molti altri. Configuralo con `docker compose exec docs rclone config`, poi inserisci `remote:folder`. Per il cloud di altri fornitori usa un remote **crypt**: i file vengono cifrati prima di lasciare la casa.
- "Verifica destinazione" controlla che la destinazione sia raggiungibile e scrivibile.

## Integrità dei dati

Prima di ogni backup Docs rilegge ogni originale e lo confronta con il checksum conservato da quando è stato salvato; vengono verificati anche la catena del registro e i backup più recenti. Facoltativamente la verifica gira anche con una frequenza propria.

- Se la verifica trova qualcosa, il backup viene eseguito comunque (tutto ciò che è integro viene salvato, i file danneggiati sono elencati in `docs.json`), ma **i backup più vecchi non vengono rimossi** finché tutto non torna a posto.
- I problemi trovati e i backup non riusciti arrivano agli amministratori tramite i loro [canali dei promemoria](/settings/reminders).

## Cifratura dei file

Docs può conservare i suoi file cifrati sul disco: originali, anteprime, copie e quarantena. Tutto funziona come prima. Nelle nuove installazioni è attiva; in una esistente la attiva qui un amministratore. I file presenti vengono convertiti in background e restano leggibili; disattivandola vengono decifrati di nuovo.

- **La chiave** è `files.key` nella cartella dei dati, oppure `DOCS_FILES_KEY` in `.env`. **Conservane una copia altrove: senza di essa i file sono persi.** I backup non ne hanno bisogno.
- **Non cifrati:** testi, titoli e indice di ricerca nel database, i backup, la cartella di esportazione e i file in attesa nelle cartelle sorvegliate.
- **Protegge** la cartella dei file su un NAS o un altro disco, e le sue copie, finché la chiave non è accanto. Contro il furto del computer protegge solo un disco cifrato.
- **Senza Docs**, lo script `tools/docs-decrypt.py` legge i file con la chiave.

## Cartella di esportazione

![La cartella di esportazione in Amministrazione › Backup](/help/export-folder.png)

Oltre ai backup, Docs può tenere aggiornata da sé una **cartella di esportazione** (Amministrazione › Backup › Cartella di esportazione): gli originali bit per bit (di ogni documento la versione più recente: un modulo compilato così come compilato), nominati secondo uno schema come `{space}/{year}/{date}_{title}`, un `index.html` per cercarli offline in qualsiasi browser, `index.csv` e `docs.json`. A scelta, copie in `archive/`: i documenti con pagine ruotate come mostrati, oppure un **PDF ricercabile** di ogni documento – ruotato come mostrato, con un livello di testo invisibile sulle pagine scansionate (le immagini delle pagine restano come sono). Si aggiorna ogni pochi minuti, se qualcosa è cambiato, e scrive solo ciò che è cambiato; i documenti spostati nel cestino o uniti a un altro ne escono, i file che vi metti tu restano (tranne `index.html`, `index.csv` e `docs.json`, che scrive Docs). Contiene i documenti di tutti gli spazi: condividila solo con persone che possono vedere tutto. Non è un backup: niente cestino, niente versioni precedenti, niente ripristino. La cartella la stabilisce chi gestisce Docs (`DOCS_EXPORT_DIR`, in Compose `./export`).

## Ripristino

- **Nell'app:** "Ripristina" accanto a un set riporta ogni documento che qui manca – con gli stessi id, tag, testo e stato del cestino. Nulla viene sovrascritto o rimosso. Ciò che un’installazione appena avviata ha già (tag, tipi di documento e tipi di oggetto integrati, il primo amministratore) viene abbinato per nome invece di essere duplicato; le righe che non si possono ripristinare vengono elencate dopo il ripristino.
- **Tornare completamente a uno stato** (sostituire tutto): ferma Docs, svuota il volume dei dati, poi `docker compose run --rm docs python -m app.backup restore /backups/<set>`. Con SQLite viene usata la copia del database; con PostgreSQL tutto viene ricostruito da `docs.json`. Per un set differenziale indica il set differenziale; il suo set completo deve trovarsi accanto.
- **Altrove:** `docs.json` e `SPEC.md` descrivono tutto ciò che serve a un altro programma (o a un'IA) per prendere in carico i documenti.

## Cos'altro contiene un set

Oltre ai documenti, un set contiene ciò che Docs ha appreso ([Impostazioni › Appreso](/settings/learned): parole dei suggerimenti per spazio, destinatari della posta comune, categorie di costo degli oggetti) e gli elenchi della posta in arrivo; dopo un ripristino suggerimenti e posta comune funzionano come prima. Accessi, chiavi di agente e dispositivo, link di consegna, feed del calendario e indirizzi mail segreti non vengono mai ripristinati come validi: tutti accedono di nuovo e creano nuovi link. Il set è completo anche senza la copia del database (PostgreSQL): ogni tabella è in `data/`, le persone accedono con la propria password. Le password salvate di caselle, fonti e IA restano cifrate con la chiave dell'installazione, che non è nel set – conservala a parte; senza di essa vanno reinserite. I documenti aperti con password tornano con la loro copia sbloccata (nessuna password necessaria); le password PDF ricordate sono nel set solo cifrate e, dopo un ripristino su un’altra macchina, funzionano solo con la stessa chiave di installazione. Le pagine web e i file Office tornano con il PDF che la conversione ne ha fatto; dopo un ripristino la conversione non serve.

## Contratti e conti rimossi

Contratti e conti sono usciti da Docs (appartengono all'ERP). Al primo avvio dopo questo aggiornamento Docs ha scritto tutti i contratti, valori, conti, movimenti, collegamenti di pagamento e file di bonifico in `removed-contracts-accounts-<data>.json` nella sua cartella dati e li ha rimossi dal database; i file degli estratti conto sono rimasti documenti. Ogni set di backup creato da allora contiene quel file in `removed/`, così che MiniERP o un altro programma possa riprendere i dati. Un ripristino rimette il file nella cartella dati, così i set successivi lo contengono ancora; un set precedente all’aggiornamento non importa i suoi contratti e conti, ma ne scrive le righe in un file del genere e lo segnala.

## Aggiornamenti

Prima che un aggiornamento modifichi il database, Docs crea da solo un backup (`…_before-update-<da>-to-<a>`); un’installazione nuova e vuota non ne ha bisogno. Se questo backup fallisce – disco pieno, una cartella in cui Docs non può scrivere –, Docs non si avvia e ne indica il motivo nel registro; un amministratore libera spazio o ripara la cartella (oppure, solo con un proprio backup, avvia una volta con `DOCS_SKIP_PRE_MIGRATION_BACKUP=1`). Questa pagina mostra l’ultimo aggiornamento e il suo backup. I vecchi nomi delle impostazioni in `.env` continuano a valere con un avviso nel registro. Dopo un aggiornamento ognuno vede una volta le **Novità**.
