# People, spaces, administration

Every person has a **personal space**; **entities** (household, company) have members. Each space can be shared to read or to write, and every document belongs to one space. Settings: [General](/settings).

## Sign-in

- **Without sign-in** (`DOCS_AUTH=none`, setup `examples/single.env`): Docs runs for one person, on this machine only.
- **With sign-in** (`DOCS_AUTH=local`): every person has a login and a password (at least 10 characters) and signs in on Docs' login card. `DOCS_ADMIN_LOGIN` and `DOCS_ADMIN_PASSWORD` in `.env` create the first administrator (once; change the password in Docs afterwards). Sign-in works only over **https** ([Reachable from outside](/help/reach)).
- **From the internet** (`DOCS_AUTH_PROXY=authelia`): the same accounts sign in on Authelia's page, with a second factor. With `external` (for example Authentik) the people come from that service.
- **With an account at a sign-in service** (OpenID Connect, `DOCS_OIDC_ISSUER`): if the server has it switched on, the login card also shows *Sign in with …* (Pocket ID, Authentik, a company account). Connect your account once under [Settings › General](/settings) › Sign-in with *Connect* and your Docs password; the password keeps working. Such a sign-in lasts 12 hours unless set otherwise.
- After a few wrong passwords for a login from one address (or many from one address) each further attempt there waits longer, up to 15 minutes; from another address the account still works, so nobody can lock it. This survives a restart.
- **Apps and AI tools:** the desktop app (server mode) gets a **device token** once you confirm it – it may only upload into your personal space. AI tools reach Docs over MCP with a token that has your rights; deleting, moving, sharing, changing rights and the other tools marked as proposals become proposals you confirm, other changes are made directly, tools only for people are refused. The desktop app's own Docs (*only this computer*) needs its per-install key for every request. See [Desktop app](/help/desktop) and [AI](/help/ai).

![Ways to sign in: login card, sign-in service, device token, per-install key, MCP token](/help/signin-paths.png)

## Password and sessions

- **New person:** an administrator creates them under [Administration › People](/admin/people) with name, login and e-mail. A password given there is a one-time password: the person sets their own at the first sign-in. Without one, choose **Reset password** to get a one-time password.
- **Setting a password** for someone else needs your own password. With Authelia every person needs a mail address.
- **Change your password:** [Settings › General](/settings) › Change password. Your other devices are signed out.
- **Sign out** ends this session; **Sign out everywhere** ends the sessions on all your devices (for example after losing a phone). Signed in through Authelia, signing out also signs you out there.
- **Signing out with waiting scans:** Docs asks first – send them now, keep them for you (they go up only when you sign in again, never under another account) or delete them. The device also forgets your intake link and the scan in progress.
- **Forgotten:** an administrator chooses **Reset password** at the person under [Administration › People](/admin/people) and confirms with their own password. Docs shows a **one-time password** once – pass it on in person. The person's sessions end; at the next sign-in they first set a new password.
- **No administrator can sign in any more:** on the server `docker compose exec docs python -m app.auth set-password <login>`.
- There is no reset by mail.

## Administration

Administrators have their own menu entry **Administration** (next to Settings, also in the phone's *More* menu): [People](/admin/people) (create, administrator, active, reset password), [AI](/admin/ai), [Backup](/admin/backup), [Import](/admin/import), [Quarantine](/admin/quarantine), [Apps](/admin/apps), [Bank codes](/admin/bank-codes) and [Text recognition languages](/admin/ocr-languages). They get the messages about backups and integrity. At least one active administrator always stays.

With more than one person, shared **tags, correspondents, document types and workflows** are created, changed and deleted by administrators only; everyone uses them. The log shows each person only entries for documents and spaces they can read.

## Groups

Groups make access easier to organise when there are many people: under [Administration › People](/admin/people) › **Groups** an administrator creates a group (name, description), adds and removes people and gives the group **read** or **write** access to entities. Every member gets that access; if someone also has access of their own, the higher one counts. Taking a person out of a group (or deleting the group) takes the access away at once – lists, search, Ask, counts, export and the agent follow immediately.

- A **personal space** is opened to a group only by its owner: [Settings › General](/settings) › the space › *Share with a group*.
- **Sign-in service in front:** with `DOCS_AUTH_PROXY=external` (for example Authentik) a group can *take its members from the sign-in service*: whoever is in the group of the same name there is a member in Docs, checked at every sign-in. With `authelia` Docs is the source of truth and writes the group names into Authelia's user file (usable in Authelia's access rules).
- **OpenID Connect:** with `DOCS_OIDC_ISSUER` groups can take their members from there in the same way; members of the administrator group (`docs-admins`) become administrators. Both are checked at every sign-in.
- **Rights end at once:** removing a person from a group, a group from a space or a member from a space takes effect immediately; *Undo* gives the right back.
- **Limit with a sign-in service in front:** after *Sign out everywhere* or a password reset Docs refuses the service's sessions it has seen before. A session Docs has never seen (signed in at the service, Docs not opened yet) stays valid until it expires at the service (Authelia: `session.expiration` and `inactivity`).
