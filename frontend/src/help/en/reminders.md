# Reminders

Under [Settings › Reminders](/settings/reminders) you choose where reminders reach you: e-mail, push to the phone, Telegram, WhatsApp, ntfy, webhook. There is also a **calendar subscription** for the phone with all open due dates and contract deadlines.

- Telegram, WhatsApp, ntfy and webhooks run over other people's servers; that is why messages there are **short** by default (no title, amount or names).
- Who gets a reminder is set in its **To** field (see below); each person gets it over their own channels, in the language they use Docs in (chosen under Settings › General; until then the installation's language, `DOCS_LANGUAGE`).
- A failed scheduled backup also reaches the administrators this way.
- The calendar address is the key to these dates: keep it to yourself. It works for a year (the page shows until when); **New calendar address** makes a new one at any time, and the old one stops working at once.

## Reminders on a document

On every document, **Remind** sets a reminder for a day: with a short message and the **To** field. Docs sends it from 8 o'clock that day. A reply to a letter can bring its own reminder for the deadline.

## To: whom a reminder reaches

The **To** field exists for reminders on a document, for the "Remind" step of workflows and for contract deadlines.

- **People:** you and the people you share a space with (administrators: everyone).
- **A space:** either *everyone who may read* it, or *only who may write* in it.
- **A group:** its members.
- **The document's space** (workflows): the people of the space the document is in.
- Empty: the person who set it up. Workflows that come with Docs, and contract deadlines without a To, go to everyone who may write in the space, as before.

Docs works out who that is when it sends the reminder: whoever has left a group or a space by then gets nothing, whoever has joined gets it. A person named twice (in person and through a group) gets it once. Only people who may read the document are told about it; a person who may not is refused when the reminder is saved. To remind others you need write access to the document's space; reminding yourself only needs read access. Agents only propose reminders.
