# OpenTodo

If you use [OpenTodo](https://open-todo.app/) (a task manager you host yourself), a document can become a task or a note there, or be linked to an existing one. The task belongs to OpenTodo, the document to Docs: Docs only keeps a reference and shows its title, due date and state.

## Connect

- Under [Settings › OpenTodo](/settings/opentodo) enter the address of your OpenTodo and your own **API token** (in OpenTodo: Settings → Integrations → API tokens, access *full*). Docs checks it before saving; the token is stored encrypted and sent only to that address.
- **Check connection** shows the account and the server version and loads your projects; choose one for new tasks, or the Inbox.
- *Done in OpenTodo: tag “to do” becomes “done”* swaps the status tag of a document once its last open task is done.
- Your connection and your links are yours alone: nobody else sees or uses them. **Disconnect** deletes the token; the links stay for a later connection.

## Tasks and notes from a document

- On a document, the box **Tasks in OpenTodo** offers **Create task**, **Create note** and **Link…**. A task is prefilled: an invoice with amount and due date becomes “Pay: partner amount”, due on its due date; the text names partner, amount, date and ASN and carries a link back to the document.
- On the stack, **Task** sits in the details (on the phone in the *Details* sheet).
- In the document list, tick documents and choose **Task** in the bar: one task per document, or one task for all of them (at most 50).
- **Remind** on a document can create a task instead, due on the chosen day.
- In workflows, the step **create task in OpenTodo** creates one with the connection of the person who acted, else of the workflow's author; it is skipped when neither is connected or an open task is linked already.

## Link an existing task

**Link…** searches your tasks and notes by words, or takes a link copied in OpenTodo (or its id). **×** removes only the link in Docs (with Undo); the task stays in OpenTodo.

## Done, deleted, encrypted

- Done or deleted comes back by **webhook**. Docs sets it up in OpenTodo when it can; OpenTodo sends into the home network only when its owner allows it (*Allow private network targets*). Otherwise the settings show the address to enter in OpenTodo and take its secret. Without a webhook the state is fetched when a document opens.
- With an **end-to-end encrypted** OpenTodo account, creating and the state work, but Docs cannot read titles and cannot search: paste the task's link instead.
- Agents (MCP) work with your rights: they may create and link, but only you connect or disconnect.

## For administrators: OpenTodo next to Docs

With the Compose profile `opentodo` the official OpenTodo image runs as its own container next to Docs (README › OpenTodo › In the Compose file). Set `DOCS_OPENTODO_URL=http://opentodo:8080` and `DOCS_OPENTODO_PUBLIC_URL` (the address people open, through Caddy with `DOCS_TODO_SITE=on` or its own port in the home network): the address in Settings › OpenTodo is then fixed, everyone enters only their token, and the webhook back to Docs is set up by itself. The first account needs the setup code from `docker compose logs opentodo`. Backup sets take OpenTodo's data along; restore it with `opentodo restore` while OpenTodo is stopped (`opentodo/README.txt` in the set).
