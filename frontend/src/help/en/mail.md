# Mail to Docs, intake link

**Mail-in addresses:** send documents to `tag1+tag2+name@docs.example.com`. The parts become tags (typing errors are recognised), the last part can be a person, a part can also be a space (for example household). Unknown words are only suggested.

- Only senders registered for you are accepted.
- **The sender check is simple:** Docs compares only the sender address written in the mail (From), without SPF or DKIM. That address is easy to fake – anyone who knows your Docs address and one of your allowed senders can put documents on your stack. They arrive as unchecked documents and never change existing ones, but check unexpected mail before you act on it (paying an invoice, for example), and keep the address to yourself. A catch-all mailbox over IMAP adds your mail provider's spam and forgery filters.
- **Unknown person** in the address (even allowing for typos): if the sender belongs to exactly one person, the mail goes to them; in a one-person Docs to that person; otherwise it is refused and logged – it never lands with someone else.
- Two ways: a catch-all mailbox over IMAP – no open port – or Docs' own mail receiver (Compose profile *mx*, port 25).

**Intake link:** your personal link opens the **intake app** – scanning with straightening and uploading, nothing else. Ideal on the road when only the intake port is open; it needs no sign-in, the personal code in the link is the key, so keep the link to yourself. On the phone choose "Add to home screen". Once opened with a connection, the link also opens without network; scans then wait on the phone. **New link** under [Settings › Sources](/settings/sources) makes a new one – the old one stops working at once.

## Mailboxes and folders

- **Mailboxes** (IMAP): every person adds their own under [Settings › Sources](/settings/sources). Encryption SSL/TLS (port 993) or STARTTLS (143); *None* only in the home network, since the password then travels readable. Docs opens only the folder you name and, if you wish, tags fetched mails.
- **Folders** (administrators): a scanner share mounted into the container (for example `/consume`) or a cloud folder over WebDAV. New files land on the stack; afterwards Docs keeps, moves or deletes them, as set.
- If the address or the user of a mailbox or folder changes, enter the password again – it never goes to another server unasked.

## Addresses in the home network

Mailboxes, cloud folders, webhooks, ntfy and imports reach addresses on the internet. Addresses in the home network (NAS, your own mail server) are closed until an administrator lists them under [Settings › Sources](/settings/sources) › **Addresses in the home network**: host names, addresses or whole networks, separated by commas (for example `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in `.env` adds to the list.

## Own addresses and allowed senders

Under [Settings › Sources](/settings/sources) every person keeps two lists (administrators can edit everyone's):

- **Own mail addresses** – the addresses you write from (for example `anna@gmx.de`, `anna.schmidt@gmail.com`). Each belongs to one person only. A new one counts only once it is confirmed: Docs sends a link to it (when outgoing mail is set up – open it while signed in), otherwise an administrator confirms it. Your account e-mail is always yours. Until then it shows as *not confirmed yet*; Docs never says whose an address is. They tell Docs who forwards a mail.
- **Allowed senders** – others whose mail may come in for you, such as `rechnung@stadtwerke.de` or a whole domain as `@stadtwerke.de`. Several people may list the same sender.

## Shared inbox address

Mail to `eingang@docs.example.com` (or `inbox@…`; administrators set the names) goes to the [shared inbox](/help/scan): the letter in the attachment decides the recipient, like a scan from the central scanner – sure goes straight to the recipient, unsure waits. Only listed senders are accepted.

## Forwarding with @name and #tag

When you forward a mail from one of **your own addresses**, write `@name` and `#tag` into the **subject** or the **first lines** of the mail (above the forwarded part):

- Subject `Fwd: Stromrechnung @kristian #steuer` – goes to Kristian's space with the tag *Steuer*.
- `@haushalt` – into the household entity; `#auto #versicherung` – two tags.

`@name` is a login, a name or an entity (small typos are forgiven) and works only for a space you may **write** to (your own, an entity you write in, or a personal space someone opened to you or your group). Unclear, unknown or not allowed: the `@name` decides nothing – the mail goes to the person in the address, with a note on the document; only a mail sent to the shared-inbox address waits in the shared inbox. It never lands with the wrong person. Markers from other senders are ignored. Docs removes the markers from the title and the note. They work at every address, also in a plain mailbox fetched over IMAP (there a refused `@name` keeps the mail in the mailbox's space).

- **GMX / WEB.DE:** *Weiterleiten*, add `@name #tag` at the end of the subject, send to your Docs address.
- **Gmail:** *Forward*, write `@name #tag` in the first line above "---------- Forwarded message ---------".
- **Outlook / Apple Mail / Thunderbird:** the same – in the subject or the first line.

## Secret personal address

Sender addresses can be forged: a mail does not prove who sent it. Under [Settings › Sources](/settings/sources) you can make a **secret personal address** such as `anna.k7x2m9q4@docs.example.com` that only you know, and forward to it like to your normal address. With **Honour @name and #tag only on mails to this address** your markers count only there, so a forged mail to your normal address cannot route anything. **Renew** makes a new one; the old one stops working.
