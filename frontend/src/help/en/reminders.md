# Reminders

Under [Settings › Reminders](/settings/reminders) you choose where reminders reach you: e-mail, push to the phone, Telegram, WhatsApp, ntfy, webhook. There is also a **calendar subscription** for the phone with all open due dates.

- Telegram, WhatsApp, ntfy and webhooks run over other people's servers; that is why messages there are **short** by default (no title, amount or names).
- Who gets a reminder is set in its **To** field (see below); each person gets it over their own channels, in the language they use Docs in (chosen under Settings › General; until then the installation's language, `DOCS_LANGUAGE`).
- A failed scheduled backup also reaches the administrators this way.
- The calendar address is the key to these dates: keep it to yourself. It works for a year (the page shows until when); **New calendar address** makes a new one at any time, and the old one stops working at once.

## Telegram: your chat ID

Telegram is offered once the administrator has created a bot (with [@BotFather](https://t.me/BotFather) in Telegram) and set its token as `DOCS_TELEGRAM_TOKEN`. The **chat ID** tells the bot whom to write to:

1. Open the bot in Telegram (the administrator tells you its name) and send it **/start**. A bot may only write to people who wrote to it first.
2. Find your chat ID, a number such as `123456789`. The administrator sees it in `https://api.telegram.org/bot<token>/getUpdates` after your /start (`"chat":{"id":…}`). Alternatively a bot such as @userinfobot answers with it – that is another service, so it learns your Telegram account.
3. Enter the number under [Settings › Reminders](/settings/reminders) › Telegram and press **Test**.

For a group: add the bot to the group, write something there, and use the group's ID (it starts with a minus, e.g. `-100123456789`).

## Reminders on a document

On every document, **Remind** sets a reminder for a day: with a short message and the **To** field. Docs sends it from 8 o'clock that day. A reply to a letter can bring its own reminder for the deadline.

## To: whom a reminder reaches

The **To** field exists for reminders on a document and for the "Remind" step of workflows.

- **People:** you and the people you share a space with (administrators: everyone).
- **A space:** either *everyone who may read* it, or *only who may write* in it.
- **A group:** its members.
- **The document's space** (workflows): the people of the space the document is in.
- Empty: the person who set it up. Workflows that come with Docs go to everyone who may write in the space, as before.

Docs works out who that is when it sends the reminder: whoever has left a group or a space by then gets nothing, whoever has joined gets it. A person named twice (in person and through a group) gets it once. Only people who may read the document are told about it; a person who may not is refused when the reminder is saved. To remind others you need write access to the document's space; reminding yourself only needs read access. Agents only propose reminders.
