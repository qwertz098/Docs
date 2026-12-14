# OpenTodo: tasks and notes from documents

A person can connect Docs to their own OpenTodo (a self-hosted task manager). Then a document can become a task or a
note there, or be linked to an existing one. The task belongs to OpenTodo, the document to Docs: Docs keeps only a
reference (title, due date and state as last seen) and never changes the task's content afterwards.

## Before you start

- `todo_connection` says whether the person is connected (`connected`). Without a connection every other tool answers
  409 `todo_not_connected`: tell the person to connect in Docs (Settings › OpenTodo). Connecting needs their API
  token; only the person does that (`todo_connect` is people only). Never ask for the token in the chat.
- Everything is the person's own: their connection, their links. Another person does not see them.
- `encrypted: true`: the OpenTodo account is end-to-end encrypted. Creating, linking and the state work; titles of
  existing tasks are not readable for Docs (`title: null`) and search by words finds nothing. Ask the person for a
  link to the task (copied in OpenTodo, `…/?task=<id>`) instead.

## Creating

1. `todo_draft` with the document's `id` (and `kind: "task"` or `"note"`) shows what would be created: for an
   invoice with amount and due date the title is "Pay: <partner> <amount>" (in the person's language), the due date is
   the document's, the text names partner, amount, date, due date, ASN and the document's link.
2. Show it to the person when they did not ask for exactly this; change `title`, `due`, `project_id` (`todo_projects`;
   `"inbox"` for no project) or `description` when they want.
3. `todo_create` creates it and puts a link to the document on it. Several documents: `todo_create_many` with
   `mode: "each"` (one per document) or `mode: "one"` (one task, linked to each document).

Do not create a second task for a document that has an open one already (`todo_list_for_document`) unless asked.

## Linking an existing task or note

`todo_search` with words (or a pasted link or id) → choose with the person → `todo_link` with the document `id` and
`ref` (the link or id). `todo_unlink` removes only the reference in Docs; the task stays in OpenTodo.

## States

`todo_list_for_document` lists the links with `state` (`open`, `done`, `deleted`), `title`, `due` and `url` (opens
it in OpenTodo). Done or deleted usually comes back by webhook; `refresh: true` asks OpenTodo (each link at most once
a minute). `stale: true`: OpenTodo was not reachable, the states are the last ones seen.

Errors (`todo_unreachable`, `todo_unauthorized`, `todo_address` …): see `errors.md`.
