# Persone, spazi, amministrazione

Ogni persona ha uno **spazio personale**; le **entità** (famiglia, azienda) hanno dei membri. Ogni spazio può essere condiviso in lettura o in scrittura, e ogni documento appartiene a un solo spazio. Impostazioni: [Generale](/settings).

## Accesso

- **Senza accesso** (`DOCS_AUTH=none`, configurazione `examples/single.env`): Docs funziona per una sola persona, solo su questa macchina.
- **Con accesso** (`DOCS_AUTH=local`): ogni persona ha un nome utente e una password. `DOCS_ADMIN_LOGIN` e `DOCS_ADMIN_PASSWORD` nel `.env` creano il primo amministratore (una volta sola; poi cambia la password in Docs). Senza di essi Docs non si avvia con l'accesso.
- Password dimenticata: `docker compose exec docs python -m app.auth set-password <login>`.

## Amministrazione

Gli amministratori vedono il gruppo **Amministrazione** nelle Impostazioni: [Persone](/settings/people) (creare, ruolo, attivo), [IA](/settings/ai), [Backup](/settings/backup) e [Importazione](/settings/import). Ricevono i messaggi su backup e integrità. Resta sempre almeno un amministratore attivo.
