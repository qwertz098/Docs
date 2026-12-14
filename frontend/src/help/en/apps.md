# Apps and the ERP

Other apps of the suite store their files in Docs – the ERP above all: invoices, delivery notes, the documents of articles and projects. The ERP keeps a reference and a preview, Docs holds the file (versions, security check, text, retention).

## Service tokens

- An app reaches Docs with a **service token** of its own. It acts as the app, not as a person: it reaches only that app's documents and none of yours, and it cannot change people, settings or rights.
- Administrators create one under [Administration › Apps](/admin/apps): app (for example `erp`) and a label. The token is shown **once**; give it to the app (for example in the ERP's `.env`). Docs keeps only a fingerprint of it.
- **Revoke** ends it at once. A token can also come from the server's environment (`DOCS_APP_TOKENS`); the page shows which apps have one, never the token. The names `docs` and `system` are reserved.

## Who sees the ERP's documents

- The ERP owns its records, so Docs stores no rights on them. When you open an ERP document in Docs, Docs **asks the ERP** whether you may read that record; without an answer within three seconds the answer is no. If the ERP does not answer, Docs does not ask it again for five seconds. The ERP's space cannot be shared with people or groups – administrators included.
- An ERP document is **read only** in Docs: it is changed and deleted in the ERP. Workflows, changes to many documents and AI agents leave it alone.
- ERP documents are not on your stack or in your lists; you open them from the ERP. Agents and API clients find them with the list filter `owner_app=erp` – with your rights, and only those the ERP lets you read.
- Without the ERP's address (`DOCS_ERP_URL`) and its key (`DOCS_ERP_TOKEN`) nobody sees them in Docs – administrators included.
- Without sign-in (`DOCS_AUTH=none`) Docs never asks the ERP: the rights of an ERP account must not go to whoever reaches Docs. Then only the ERP itself reads its documents; [Administration › Apps](/admin/apps) says so.
- A document the ERP deleted is gone for you in Docs too, also in the trash; only the ERP brings it back.
- Tags, correspondents and types the ERP sets are shared master data: everyone sees their names, even when they are only on ERP documents (the numbers count only what you may read). Confidential terms do not belong in the ERP's tags.

## First the file, then the reference

- The ERP stores the file in Docs first and then its record. When its own step has worked, it **confirms** the file in Docs.
- A file the ERP does not confirm within 24 hours (`DOCS_ERP_BIND_HOURS`) goes to the trash, so nothing half-done is left behind. A late confirmation brings it back; a file the ERP deleted itself stays in the trash.
- New versions of a file are added to the same document; older versions stay unchanged.
- Files the check holds back go to the [quarantine](/admin/quarantine). Administrators see the ERP's files there only as “file of the ERP”, without name or reference, and may discard them but never release them: the ERP decides with its token, with a reason that is kept in the history.
- When the integrity check finds the file of an ERP document missing or changed, its report names only “ERP document” with the id and the kind of record (for example `purchase_doc`), never the title. The same holds when a backup set is checked.
