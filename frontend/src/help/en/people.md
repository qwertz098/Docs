# People, spaces, administration

Every person has a **personal space**; **entities** (household, company) have members. Each space can be shared to read or to write, and every document belongs to one space. Settings: [General](/settings).

## Sign-in

- **Without sign-in** (`DOCS_AUTH=none`, setup `examples/single.env`): Docs runs for one person, on this machine only.
- **With sign-in** (`DOCS_AUTH=local`): every person has a login and password. `DOCS_ADMIN_LOGIN` and `DOCS_ADMIN_PASSWORD` in `.env` create the first administrator (once; change the password in Docs afterwards). Without them Docs does not start with sign-in.
- Forgotten password: `docker compose exec docs python -m app.auth set-password <login>`.

## Administration

Administrators see the group **Administration** in Settings: [People](/settings/people) (create, role, active), [AI](/settings/ai), [Backup](/settings/backup) and [Import](/settings/import). They get the messages about backups and integrity. At least one active administrator always stays.
