# People, spaces, administration

Every person has a **personal space**; **entities** (household, company) have members. Each space can be shared to read or to write, and every document belongs to one space. Settings: [General](/settings).

## Sign-in

- **Without sign-in** (`DOCS_AUTH=none`, setup `examples/single.env`): Docs runs for one person, on this machine only.
- **With sign-in** (`DOCS_AUTH=local`): every person has a login and a password (at least 10 characters) and signs in on Docs' login card. `DOCS_ADMIN_LOGIN` and `DOCS_ADMIN_PASSWORD` in `.env` create the first administrator (once; change the password in Docs afterwards). Sign-in works only over **https** ([Reachable from outside](/help/reach)).
- **From the internet** (`DOCS_AUTH_PROXY=authelia`): the same accounts sign in on Authelia's page, with a second factor. With `external` (for example Authentik) the people come from that service.
- After a few wrong passwords for a login (or from one address) each further attempt waits longer, up to 15 minutes; this survives a restart.

## Password and sessions

- **New person:** an administrator creates them under [Settings › People](/settings/people) with name, login and e-mail. A password given there is a one-time password: the person sets their own at the first sign-in. Without one, choose **Reset password** to get a one-time password.
- **Change your password:** [Settings › General](/settings) › Change password. Your other devices are signed out.
- **Sign out** ends this session; **Sign out everywhere** ends the sessions on all your devices (for example after losing a phone). Signed in through Authelia, signing out also signs you out there.
- **Forgotten:** an administrator chooses **Reset password** at the person under [Settings › People](/settings/people) and confirms with their own password. Docs shows a **one-time password** once – pass it on in person. The person's sessions end; at the next sign-in they first set a new password.
- **No administrator can sign in any more:** on the server `docker compose exec docs python -m app.auth set-password <login>`.
- There is no reset by mail.

## Administration

Administrators see the group **Administration** in Settings: [People](/settings/people) (create, administrator, active, reset password), [AI](/settings/ai), [Backup](/settings/backup), [Import](/settings/import), [Quarantine](/settings/quarantine) and **Bank codes**. They get the messages about backups and integrity. At least one active administrator always stays.

With more than one person, shared **tags, correspondents, document types and workflows** are created, changed and deleted by administrators only; everyone uses them. The log shows each person only entries for documents and spaces they can read.

## Groups

Groups make access easier to organise when there are many people: under [Settings › People](/settings/people) › **Groups** an administrator creates a group (name, description), adds and removes people and gives the group **read** or **write** access to entities. Every member gets that access; if someone also has access of their own, the higher one counts. Taking a person out of a group (or deleting the group) takes the access away at once – lists, search, Ask, counts, export and the agent follow immediately.

- A **personal space** is opened to a group only by its owner: [Settings › General](/settings) › the space › *Share with a group*.
- **Sign-in service in front:** with `DOCS_AUTH_PROXY=external` (for example Authentik) a group can *take its members from the sign-in service*: whoever is in the group of the same name there is a member in Docs, checked at every sign-in. With `authelia` Docs is the source of truth and writes the group names into Authelia's user file (usable in Authelia's access rules).
