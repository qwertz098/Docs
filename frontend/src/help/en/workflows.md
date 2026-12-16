# Workflows and tasks

Workflows are a toolbox: **when** something happens **and** conditions hold, **then** actions run. Set them up under [Settings › Workflows](/settings/workflows); with several people administrators change shared workflows.

- **Triggers:** a document comes in, is filed, a tag is set, a date comes near, a rhythm (daily, weekly, monthly), a button, a **value changes** (choose which: tags, type, correspondent, amount, a date, an own field …; saving the same values is no change, and a workflow's own change never starts it again).
- **Conditions:** type, tags, correspondent, amount, due date, status, way in (*source*), **mailbox** (the name of the mailbox a mail came from, e.g. *Sent*), text and your own fields. On *document comes in* the type is often only suggested – for "mailbox is Sent and type is invoice" use *is filed*.
- **Actions:** add or remove tags, set a field (for example today, today+14, the suggestion), remind (with a **To** field: people, a space, a group or the document's space, see [Reminders](/help/reminders)), write to the log.
- **Buttons** (for example "Paid") appear on every document their conditions fit – also as a link in reminders.
- Templates out of the box: *Detect invoice, Remind before due date, Paid*; switched off *Unprocessed documents* and *Destroy paper*.
- **Apply to existing documents** (on a saved workflow) runs its actions on the documents already there that meet its conditions: first a preview, then one batch that can be undone; no messages go out for old documents, a remind step only sets its task tag.
