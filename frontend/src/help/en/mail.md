# Mail to Docs, intake link

**Mail-in addresses:** send documents to `tag1+tag2+name@docs.example.com`. The parts become tags (typing errors are recognised), the last part can be a person, a part can also be a space (for example household). Unknown words are only suggested.

- Only senders registered for you are accepted.
- **The sender check is simple:** Docs compares only the sender address written in the mail (From), without SPF or DKIM. That address is easy to fake – anyone who knows your Docs address and one of your allowed senders can put documents on your stack. They arrive as unchecked documents and never change existing ones, but check unexpected mail before you act on it (paying an invoice, for example), and keep the address to yourself. A catch-all mailbox over IMAP adds your mail provider's spam and forgery filters.
- **Unknown person** in the address (even allowing for typos): if the sender belongs to exactly one person, the mail goes to them; in a one-person Docs to that person; otherwise it is refused and logged – it never lands with someone else.
- Two ways: a catch-all mailbox over IMAP – no open port – or Docs' own mail receiver (Compose profile *mx*, port 25).

**Intake link:** your personal link opens the **intake app** – scanning with straightening and uploading, nothing else. Ideal on the road when only the intake port is open; it needs no sign-in, the personal code in the link is the key, so keep the link to yourself. On the phone choose "Add to home screen". Once opened with a connection, the link also opens without network; scans then wait on the phone. **New link** under [Settings › Sources](/settings/sources) makes a new one – the old one stops working at once.

## Mailboxes and folders

- **Mailboxes** (IMAP): every person adds their own under [Settings › Sources](/settings/sources). Encryption SSL/TLS (port 993) or STARTTLS (143); *None* only in the home network, since the password then travels readable. Docs opens only the folder you name and, if you wish, tags fetched mails.
- **One mailbox per mail folder, with its own tags:** for sent mail add a second mailbox with the folder `Sent` (`Gesendet`, `Sent Items` – it depends on the provider). *Tags* gives every document from a mailbox fixed tags, for example `outgoing` for Sent and `incoming` for the inbox; workflows can ask for the mailbox too (*Mailbox is Sent*).
- **Folders** (administrators): a scanner share mounted into the container (for example `/consume`) or a cloud folder over WebDAV. New files land on the stack; afterwards Docs keeps, moves or deletes them, as set.
- If the address or the user of a mailbox or folder changes, enter the password again – it never goes to another server unasked.

## Microsoft 365 (OneDrive, SharePoint)

Administrators can take documents from a folder in OneDrive (personal, work or school) or a SharePoint document library, like from a scanner share. Docs talks to Microsoft Graph with **your own app registration** – there is no Docs app at Microsoft and no secret:

1. In the Microsoft Entra admin center (or at portal.azure.com) › **App registrations** › **New registration**: a name such as *Docs*, account types "any organizational directory and personal Microsoft accounts" (or only your organisation). No redirect address is needed.
2. **Authentication** › **Allow public client flows**: *Yes*.
3. **API permissions** › Microsoft Graph › delegated: `Files.ReadWrite.All` (or `Files.Read.All` if Docs should only keep the files), `User.Read`, `offline_access`. For a work account your administrator may have to grant consent.
4. Copy the **Application (client) ID** and, for work accounts, the **Directory (tenant) ID** or your domain.

Then under [Settings › Sources](/settings/sources) › **New folder source** › *Microsoft 365*: enter the client ID and the tenant (`common` for both kinds of account, `consumers` for a personal OneDrive, `organizations` or your tenant for work), save, **Sign in**: Docs shows a code and Microsoft's page – sign in there with the account whose files Docs should take, and Docs notices it by itself. **Choose folder**: pick the drive and folder, or paste the address of a SharePoint library or folder.

- Docs asks Microsoft only for **changes** (delta queries) at the interval you set; the first run takes what is already in the folder.
- Afterwards each file is **kept** (remembered), **moved** to the sub-folder `Docs-abgelegt` or **deleted** (OneDrive's recycle bin) – as with folders. Refused files go to `Docs-abgelehnt`. Sub-folder names become tags.
- Every file goes through the same checks, sandbox and quarantine as an upload; files above the upload limit are refused without downloading them.
- **Your own files only:** Docs fetches your files from your own cloud into Docs. No document content and no contact data goes to Microsoft; Docs reaches only Microsoft's sign-in, Graph and download addresses (`login.microsoftonline.com`, `graph.microsoft.com`).
- The sign-in is kept as an encrypted token, like a password. A new client ID or tenant, or switching from *keep* to *move*/*delete* (needs more rights), asks for the sign-in again; **Sign out** forgets it.
- Presets for new sources in `.env`: `DOCS_M365_CLIENT_ID`, `DOCS_M365_TENANT`; `DOCS_M365_CLOUD` for the US government or China clouds.

## Outlook mail (Microsoft 365)

Every person can add their **own Outlook mailbox** (Microsoft 365, Outlook.com) under [Settings › Sources](/settings/sources) › **Outlook (Microsoft 365)** – like an IMAP mailbox, but signed in with a code instead of a password. It uses the same app registration as above; add the delegated permission `Mail.Read` (only keeping mails) or `Mail.ReadWrite` (to move them, mark them read or set a category).

- **Sign in**, then **Choose folder**: the mail folder Docs reads (for example the inbox or a folder *Rechnungen*). After the first run Docs asks only for new and changed mails.
- Each mail goes through the same rules as mail to Docs: allowed senders, `@name` and `#tag` in the subject or the first lines when you forward from your own address, the shared inbox, and a note on the mail when an attachment was refused.
- **Categories become tags**; in *Categories → tags* you rename them (`Rechnung = Invoice`) or ignore them (`Privat =`). A flagged mail gets *todo*. *Only mails with the category* takes just the mails you mark, for example with `Docs`.
- **Afterwards:** keep, move to a sub-folder (`Docs-abgelegt`), mark read, or set a category (`Docs`). A mail Docs already has is recognised and not fetched again.
- **Your own mail only:** Docs fetches your mail from your own Microsoft account into Docs; nothing of Docs goes to Microsoft.

## Addresses in the home network

Mailboxes, cloud folders, webhooks, ntfy and imports reach addresses on the internet. Addresses in the home network (NAS, your own mail server) are closed until an administrator lists them under [Settings › Sources](/settings/sources) › **Addresses in the home network**: host names, addresses or whole networks, separated by commas (for example `nas.home.arpa, 192.168.178.0/24`). `DOCS_ALLOW_INTERNAL_HOSTS` in `.env` adds to the list.

## Own addresses and allowed senders

Under [Settings › Sources](/settings/sources) every person keeps two lists (administrators can edit everyone's):

- **Own mail addresses** – the addresses you write from (for example `anna@example.net`, `anna.schmidt@example.org`). Each belongs to one person only. A new one counts only once it is confirmed: Docs sends a link to it (when outgoing mail is set up – open it while signed in), otherwise an administrator confirms it. Your account e-mail is always yours. Until then it shows as *not confirmed yet*; Docs never says whose an address is. They tell Docs who forwards a mail.
- **Allowed senders** – others whose mail may come in for you, such as `rechnung@stadtwerke.de` or a whole domain as `@stadtwerke.de`. Several people may list the same sender.

## Shared inbox address

Mail to `eingang@docs.example.com` (or `inbox@…`; administrators set the names) goes to the [shared inbox](/help/scan): the letter in the attachment decides the recipient, like a scan from the central scanner – sure goes straight to the recipient, unsure waits. Only listed senders are accepted.

## Forwarding with @name and #tag

When you forward a mail from one of **your own addresses**, write `@name` and `#tag` into the **subject** or the **first lines** of the mail (above the forwarded part):

- Subject `Fwd: Stromrechnung @kristian #steuer` – goes to Kristian's space with the tag *Steuer*.
- `@haushalt` – into the household entity; `#auto #versicherung` – two tags.

`@name` is a login, a name or an entity (small typos are forgiven) and works only for a space you may **write** to (your own, an entity you write in, or a personal space someone opened to you or your group). Unclear, unknown or not allowed: the `@name` decides nothing – the mail goes to the person in the address, with a note on the document; only a mail sent to the shared-inbox address waits in the shared inbox. It never lands with the wrong person. Markers from other senders are ignored. Docs removes the markers from the title and the note. They work at every address, also in a plain mailbox fetched over IMAP or from Outlook (there `#tag` alone tags the mail in the mailbox's space, and a refused `@name` keeps it there).

- **GMX / WEB.DE:** *Weiterleiten*, add `@name #tag` at the end of the subject, send to your Docs address.
- **Gmail:** *Forward*, write `@name #tag` in the first line above "---------- Forwarded message ---------".
- **Outlook / Apple Mail / Thunderbird:** the same – in the subject or the first line.

**Setting fields:** `#Name=Value` sets a custom field of the space (the name in any case), e.g. `#Project="New North"` (a value with spaces in quotes, also “…”), `#Year=2026`, `#Due=2026-12-31`; `#correspondent=…` and `#type=…` (or `#korrespondent`, `#dokumentart`) set the correspondent and document type. Like `#tag` it counts for the mail and its attachments. What does not fit (no such field, a value the field does not take) is not set, and a note on the document says so. A new choice of a choice field is added only for administrators (or the sole user). The address `tag+name@…` sets tags only.

## Keeping the mail itself (#mail)

A mailbox keeps only the **attachments** by default; the mail's text becomes a note on them. With *Keep every mail itself* under [Settings › Sources](/settings/sources) each mail is kept as a document too. Mailboxes set up earlier keep their setting.

- **`#mail`** in the subject or the first lines – from one of your own addresses, like `@name` and `#tag` – keeps this one mail as a document as well, at your Docs address and in a mailbox. Docs removes the marker; it never becomes a tag, also when a tag *mail* exists (set that one by hand or in the address).
- **Without attachments:** at your Docs address the mail itself is kept. In a mailbox it is kept when it was addressed to Docs (a mail-in address or an `@name`) or carries `#mail`; otherwise nothing of it is stored.
- **Mail and attachments belong together:** an attachment shows *From the mail* with a link to the mail (or *the mail itself was not kept*), the mail lists its attachments. In the document list **With mail and attachments** ticks them along with the ticked documents.
- **Forward as attachment** (Outlook: *More › Forward as attachment*, Ctrl+Alt+F; Thunderbird: *Message › Forward As › Attachment*): Docs keeps the **original mail** with its own sender, date and headers instead of your forwarding mail, and its attachments as documents of their own. Your `@name`, `#tag` and `#mail` in the forwarding mail still count.
- **A mail that cannot be taken apart** (a broken attachment header, mails nested very deeply) is kept as it came, with a note naming what could not be taken out. A mailbox mail that fails in three runs is passed over: it stays in the mailbox, and the mailbox's last error and the history say so.
- **Drag and drop:** a mail saved as `.eml` or `.msg` (drag it from Thunderbird or Outlook onto the desktop, or *Save as*) can be uploaded or put into the desktop app's watched folder like any file; Docs shows it as a mail, its attachments stay inside it.

## Secret personal address

Sender addresses can be forged: a mail does not prove who sent it. Under [Settings › Sources](/settings/sources) you can make a **secret personal address** such as `anna.k7x2m9q4@docs.example.com` that only you know, and forward to it like to your normal address. With **Honour @name and #tag only on mails to this address** your markers count only there, so a forged mail to your normal address cannot route anything. **Renew** makes a new one; the old one stops working.

## Folder script

In [Settings › Sources](/settings/sources), next to the intake link, **Folder script** downloads `docs-send.bat` (Windows) or `docs-send.sh` (Linux, macOS) with your link already filled in. Put it into a folder and start it (Windows: double-click; Linux/macOS: `sh docs-send.sh`): it sends every file of the folder and its sub-folders to Docs, one after the other, and says for each whether it arrived. It needs only `curl` (part of Windows 10 and 11).

- **Sub-folders become tags** of what is in them: `Bills\Power\a.pdf` gets *Bills* and *Power*. `-t "Tax,2026"` gives all files more tags.
- **Mapping folder levels:** `--levels` says per level, from the top, what the folder name is: `tag`, `correspondent`, `type`, `field:Name` (a custom field) or `skip`; deeper levels become tags. `--levels "correspondent,field:Year"` turns `Utility\2026\bill.pdf` into the correspondent *Utility* and Year = 2026. A value that does not fit (an unknown field, no date) is not set and shown as a note; the file arrives all the same. A new choice of a choice field is added only for administrators.
- Files stay where they are – Docs recognises files sent twice; with `--move` sent ones go to the sub-folder `gesendet`. `--dry-run` only shows what would be sent. Hidden files, `Thumbs.db`, `desktop.ini` and partial downloads are skipped.
- When Docs runs without sign-in (`DOCS_AUTH=none`), the address of Docs itself works instead of the link, e.g. `docs-send.bat http://localhost:8080`.
- Certificates are checked. With an own certificate authority (Caddy in the home network), add its root certificate to the system first.
