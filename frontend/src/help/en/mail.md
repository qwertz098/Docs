# Mail to Docs, intake link

**Mail-in addresses:** send documents to `tag1+tag2+name@docs.example.com`. The parts become tags (typing errors are recognised), the last part can be a person, a part can also be a space (for example household). Unknown words are only suggested.

- Only senders registered for you are accepted.
- **The sender check is simple:** Docs compares only the sender address written in the mail (From), without SPF or DKIM. That address is easy to fake – anyone who knows your Docs address and one of your allowed senders can put documents on your stack. They arrive as unchecked documents and never change existing ones, but check unexpected mail before you act on it (paying an invoice, for example), and keep the address to yourself. A catch-all mailbox over IMAP adds your mail provider's spam and forgery filters.
- **Unknown person** in the address (even allowing for typos): if the sender belongs to exactly one person, the mail goes to them; in a one-person Docs to that person; otherwise it is refused and logged – it never lands with someone else.
- Two ways: a catch-all mailbox over IMAP – no open port – or Docs' own mail receiver (Compose profile *mx*, port 25).

**Intake link:** your personal link opens the **intake app** – scanning with straightening and uploading, nothing else. Ideal on the road when only the intake port is open; it needs no sign-in, the personal code in the link is the key, so keep the link to yourself. On the phone choose "Add to home screen".
