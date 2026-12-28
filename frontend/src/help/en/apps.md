# Apps

Other apps of the suite store their files in Docs – MiniERP above all (invoices, delivery notes, the documents of articles and projects), and also Vereinsheim or a landlord app. The app keeps a reference and a preview, Docs holds the file (versions, security check, text, retention). Every app connects the same way and stays the owner of its records.

## Service tokens

- An app reaches Docs with a **service token** of its own. It acts as the app, not as a person: it reaches only that app's documents and none of yours, and it cannot change people, settings or rights.
- Administrators create one under [Administration › Apps](/admin/apps): app (for example `erp` or `vereinsheim`) and a label. The token is shown **once**; give it to the app (for example in its `.env`). Docs keeps only a fingerprint of it.
- **Revoke** ends it at once. A token can also come from the server's environment (`DOCS_APP_TOKENS`); the page shows which apps have one, never the token. The names `docs` and `system` are reserved.

## Linking an app

- Who may read an app's documents, the app decides. Docs asks it at its **link**: the app's address and a can-read token the app gives for Docs. Docs sends each app only its own token and asks it only about its own documents.
- **The app registers its link itself**, with its service token: it sends its address and the token to Docs (`POST /api/v1/apps/links`), and the administrators are told. That way no Docs administrator can point an app's link at a server of their own. The token is stored encrypted and never shown again; a new address needs the token again. Only when the server sets `DOCS_APP_LINKS_ADMIN=1` may administrators set links under [Administration › Apps](/admin/apps) themselves.
- The server can also set it in its environment: `DOCS_APP_ERP_URL` and `DOCS_APP_ERP_CAN_READ_TOKEN` for the app `erp`, the same with the app's name in capitals for any other (`DOCS_APP_VEREINSHEIM_URL` …). Such a link is shown on the page but changed only on the server.
- **Test** on an app's card asks the app about a made-up record and says whether it answered as agreed, refused the token or cannot be reached.
- **Remove link** stops asking the app at once: nobody sees its documents in Docs until the link is set again.
- With a link for the ERP, Docs is the ERP's file service: mail comes through the ERP and Docs no longer fetches its own mailboxes. Setting such a link on the page asks first and names the mailboxes; removing it fetches them again. Links of other apps leave Docs' mail alone.
- People, groups and sign-in are not shared through Docs: a common sign-in service (such as Authentik) gives everyone one account for all apps, and each app keeps its own rights.

## Who sees an app's documents

- The app owns its records, so Docs stores no rights on them. When you open an app's document in Docs, **Docs asks the app** whether you may read that record; without an answer within three seconds the answer is no. If the app does not answer, Docs does not ask it again for five seconds – other apps are asked as usual. Otherwise nobody can share an app's space with people or groups, administrators included; the next point is the only exception.
- An app can let Docs give **read access through groups** (Vereinsheim does, the ERP does not). An administrator then opens that app's documents to a group under [Administration › People](/admin/people): its members read **all** documents of the app directly in Docs, without the app being asked, and find them on the left under “Documents: …”. Nobody has this right by default, administrators included; it never changes or deletes anything. Taken away, it ends at once.
- An app's document is **read only** in Docs: it is changed and deleted in the app. Workflows, changes to many documents and AI agents leave it alone.
- App documents are not on your stack or in your lists; you open them from the app. Agents and API clients find them with the list filter `owner_app` (for example `owner_app=erp`) – with your rights, and only those the app lets you read.
- Without a link (address and token) nobody sees an app's documents in Docs, administrators included, except through a group as above.
- Without sign-in (`DOCS_AUTH=none`) Docs never asks an app: the rights of an app's account must not go to whoever reaches Docs. Then only the app itself reads its documents; [Administration › Apps](/admin/apps) says so.
- A document the app deleted is gone for you in Docs too, also in the trash; only the app brings it back.
- Tags, correspondents and types an app sets are shared master data: everyone sees their names, even when they are only on the app's documents (the numbers count only what you may read). Confidential terms do not belong in an app's tags.

## First the file, then the reference

- The app stores the file in Docs first and then its record. When its own step has worked, it **confirms** the file in Docs.
- A file the app does not confirm within 24 hours (`DOCS_APP_BIND_HOURS`, the same for every app) goes to the trash, so nothing half-done is left behind. A late confirmation brings it back; a file the app deleted itself stays in the trash.
- New versions of a file are added to the same document; older versions stay unchanged.
- Files the check holds back go to the [quarantine](/admin/quarantine). Administrators see an app's files there only as “file of the app” (for example “file of the ERP”), without name or reference, and may discard them but never release them: the app decides with its token, with a reason that is kept in the history.
- When the integrity check finds the file of an app's document missing or changed, its report names only the app's document (for example “ERP document”) with the id and the kind of record (for example `purchase_doc`), never the title. The same holds when a backup set is checked.
