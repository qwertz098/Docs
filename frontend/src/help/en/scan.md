# Scanning with phone and PC

Under [Scan](/scan) you photograph paper; Docs finds the corners, straightens and crops. You can adjust the frame with the magnifier and choose a filter (colour, grey, black and white). Several pages become one PDF. Docs takes shadows out and pulls folded and curled sheets flat. Where the edge of the sheet is not clear, the page says **Check corners**: tap it and move the corners if needed. Your photo is always kept too. With several pages **Straighten, next** leads straight to the next unclear one; ‹ › goes through all of them. All pages get the same white. If a sheet is cut off at the edge of the photo, or the photo is blurred or too dark, Docs asks for a new one: **Retake photo** replaces just that page. You can also leave it; what is missing stays white. **Series** is for many sheets: hold the camera over them, Docs takes the picture as soon as a sheet lies still and clear in sight, and works on in the background. All pages belong to one document until you tap **Next document**, which files it. Only a page with a problem says something. With creased sheets the frame shows the crease; the small white points on its sides can be moved too, a double tap removes one.

- **Take photo** opens the phone's camera (in embedded views sometimes the gallery).
- **Live camera** (on a PC) shows the camera picture right in the page and stays open for several pages.
- **On the PC:** drag photos into the field or use the webcam.
- Without a connection scans wait on the device and go up later. If Docs refuses one (too large, link no longer valid …), it stays under **Waiting scans** on this page with the reason: try again, save as PDF or delete.
- The original photos are kept next to the PDF; their metadata (EXIF) only if you choose so.

## QR code of a receipt

**Scan QR code** under [Scan](/scan) reads the QR code of a till receipt – with the camera where the browser can, otherwise from a picture you choose.

- **A link to a digital receipt:** Docs shows the address (host) and **Fetch receipt**. Only that click fetches the receipt – a request to the outside, only over https, never to an address in your own network (also not after a redirect), at most 20 MB. A PDF or picture lands on your stack like an upload (with the link as its source); a web page becomes a PDF when the administrator set up the PDF renderer (the page itself is kept as the original), otherwise it waits in the quarantine like every HTML file.
- **The TSE code of a German receipt** (KassenSichV, printed on paper receipts): Docs reads it without any request: date and time, gross amounts per VAT rate, total, cash or card, and the TSE's numbers. A scanned or uploaded receipt with this code gets date, total and the type *Till receipt* as found suggestions; a value you set stays. The code's signature is not checked.

## Sharing from the phone

### Android

Installed Docs (and the installed intake app) appear in the share menu of other apps: in the photo gallery, the file manager, the mail app, a PDF viewer. This works in **Chrome**, **Edge** and **Samsung Internet**: install the app there (*Install app* or *Add to home screen*) and open it once with a connection. **Firefox for Android cannot** – it does not support web apps as share targets (Web Share Target); install Docs with one of the other browsers for this, even if you otherwise use Firefox.

Docs accepts every file type it stores: PDF, images (also HEIC), Office and OpenDocument files, text, CSV, mails (`.eml`, `.msg`), ZIP and CAD files. Programs and scripts are not offered. Each file becomes a document of its own and goes through the same checks as an upload (virus scan, sandbox, quarantine). Docs reads the text of PDFs, pictures, mails and Office files itself; a PDF with a password waits for you to open it once (see [Search, filter, ask](/help/documents)).

**Full app (*Share › Docs*):**

- The shared files are first kept on the phone, then Docs opens with a short dialog: **title** (for a single file), **tags**, **space** (default: the stack of your personal space). *Send* sends with these details, *Send as it is* without them. **Closing the dialog (or *Later*) sends nothing:** the share stays under **Waiting scans** as "Shared – not sent yet", with *Send* and *Delete*.
- **Without a connection** (VPN off, no network): the share waits under **Waiting scans** on the [Scan](/scan) page and goes up as soon as Docs can be reached again. Nothing is lost.
- **Signed out or the sign-in has expired:** the share waits as well and goes up after you sign in – only under the account of the person last signed in on this phone, never under someone else's. If nobody was signed in, the next person who signs in is asked whether the shared files are theirs: *Yes, mine*, *No, not mine* (they stay for the next person) or *Delete*.
- **Shared text or a link** without a file (for example from the browser's *Share*) becomes a **note**: a small text document with the text and the link, searchable like any document. Text that comes along with files (for example a mail subject) is not stored; give the document a title in the dialog instead.

**Intake app (*Share › Docs intake*):** the installed personal intake link is a share target of its own – useful on the road when only the intake port is open. A short dialog names the files: *Send* sends them into your personal space (as soon as there is a connection; no tags, no space), *Delete* removes them from the phone; closing sends nothing – they stay under **Waiting scans**, not sent yet, with *Send* and *Delete*. Shared text becomes a note here too.

**Safety:** only a share from the share menu is taken (a form of another web site is not), and the dialog says which app the files came from – or that an app or page did not say; send only what you just shared yourself. Files Docs would not take (a type it does not store, or larger than its limit) are marked in the dialog and never sent; only *Delete* is offered for them. A share made after you signed out stays yours: it is never offered to the next person who signs in on this phone.

### iPhone and iPad: your own shortcut

Apple does not let web apps into the share menu (Safari web apps cannot be share targets). Instead every person builds a **shortcut** in Apple's *Shortcuts* app once – with their own intake link inside, which is why there is no ready-made shortcut to download. The link is the key to your stack: never share the shortcut or the link with anyone.

The action names are given as they appear on an iPhone set to English; they can also be found in the action search of *Shortcuts*.

**What the shortcut sends:** `POST` to your intake link `https://<intake address>/i/<your code>` (exactly the link, no addition), request body *Form* (multipart), field `files` of type *File*. Docs answers with `{"accepted": 1, "errors": []}`; a file not taken is listed under `errors` with `status` and `message` (`202` = held in the quarantine, `409` = already stored, `422` = refused, for example a program). Per request at most 20 files and 100 MB per file (set by the administrator: `DOCS_INTAKE_MAX_FILES`, `DOCS_MAX_UPLOAD_MB`), about 30 requests per minute (`DOCS_INTAKE_PER_MINUTE`).

1. In Docs, open [Settings › Sources](/settings/sources) and copy your **intake link** (field *Intake link*). If there is no link, the administrator has not made the intake port public (`DOCS_INTAKE_URL`, see [Reachable from outside](/help/reach)).
2. Open the *Shortcuts* app, tab *Shortcuts*, tap **+** (new shortcut) and name it "Send to Docs".
3. Tap the **ⓘ** (details) at the bottom and switch on **"Show in Share Sheet"**. At the top the shortcut now starts with **"Receive … input from Share Sheet"**: tap the types and leave only **Images**, **PDFs** and **Files** on. For *If there's no input* choose **Stop and Respond** (or "Stop").
4. Add the action **"Text"** and paste your intake link into it, for example `https://in.example.com/i/AbCdEf…`.
5. Add the action **"Repeat with Each"** and choose **Shortcut Input** as what to repeat with. This sends each shared file in its own request – one file or many work the same way.
6. Inside the repeat, add **"Get Contents of URL"**: as URL choose the variable **Text** (from step 4). Tap the arrow (*Show More*): **Method** *POST*, **Request Body** *Form*, *Add new field* › **File**, key `files`, value the variable **Repeat Item**.
7. Optional, after the repeat: **"Show Notification"** with the variable **Repeat Results** – it shows Docs' answer for every file (`"accepted":1` = arrived).
8. **Test:** in the *Files* app, share a small PDF › *Send to Docs*. The notification shows `"accepted":1`, and the document is on your [stack](/). The first time, iOS asks whether the shortcut may connect to your intake address: allow it.

- **Several files at once:** select them, share once; the repeat sends one after the other. More than about 30 files within a minute: some are refused with "Too many requests" – share those again a minute later.
- **Without a connection** the shortcut fails (*Get Contents of URL* reports an error) and **nothing waits** – unlike the apps, a shortcut has no queue. Share again later, or open the intake link in Safari: the intake app keeps scans and files without network and sends them later.
- **New intake link** (made under [Settings › Sources](/settings/sources), for example because the old one got out): the old link stops working at once; replace it in the *Text* action of the shortcut.
- **Photos:** iOS shares HEIC photos as they are; Docs stores them. Sharing a scan made with the camera works best as a PDF (in the *Files* app: *Scan documents*).

## Central scanner: shared inbox

An administrator marks a folder source as **shared inbox** under [Settings › Sources](/settings/sources) (for example the folder the office scanner writes to). Docs reads the **addressee** in the address block of each letter and compares it with the people and entities it knows, and with the ways of writing it learned before.

- **Sure** (one name clearly fits, no other): the document goes straight into that person's or entity's space; nobody else sees it.
- **Unsure:** it waits in the **[Shared inbox](/shared-inbox)**. One click on *To …* assigns it (with undo); Docs learns how that recipient is written in the address block (for example "Familie S.") – never the sender's lines – and after two identical assignments sends such letters there by itself.
- **Wrong recipient:** on the document, *Wrong recipient* sends it back to the shared inbox; such letters then always wait there.
- Who sees the shared inbox is a setting: **administrators only** (default) or **all members**. Nobody else ever sees its documents.

## Batch scans: separator sheets

Print the **separator sheet** under [Settings › Filing › Paper](/settings/filing) (seven languages; both sides carry the code) and put it between the documents in the scanner's feeder. With **Split at separator sheets** on a source ([Settings › Sources](/settings/sources); off by default, also for existing sources) each run of pages between two sheets becomes its own document – with the shared inbox each one finds its own recipient. The sheets are left out; the batch scan stays as the source document (filed) and is linked to the new documents. An ASN label on a document's first page is read from its QR code.

- **ASN sheets** ([Settings › Filing › Paper](/settings/filing)) are separator sheets that also carry a number: put one in front of a document, and a source with *Split at separator sheets* on (or **At separator sheets** in the Pages dialog) splits it off there and gives it that ASN – no label to stick on. Without splitting, the document takes the number and the sheet stays in it as its first page(s). Each sheet has its number on both sides; print one-sided or two-sided, the empty back of a one-sided sheet is left out.
- **Leave out blank pages** on a source drops pages without text and with an empty picture (the backs of a duplex scan); the scan itself stays unchanged as the source document. A blank page inside a letter can also be left out by hand under **Pages**.

## Personal drop folder

With **Personal drop folders** switched on (administrators, [Settings › Sources](/settings/sources)) Docs creates `/consume/personal/<login>/` for every active person. What lands there – for example from a scanner profile "Scan to Anna" – goes into that person's personal space; sub-folders become tags (`Steuer/2026/beleg.pdf` gets the tags *Steuer* and *2026*). Your folder is shown under [Settings › General](/settings). Links in the folder are refused, the path cannot be chosen, and the folder of a switched-off person is ignored.

## How Docs reads the recipient

- Only the **recipient's address block** counts: the lines right above the recipient's postcode line (the address window). The sender's letterhead, its one-line return address and the text of the letter never decide.
- A name in the text ("your doctor Bob Meier will be informed") makes that person a candidate at most.
- A learned way of writing decides alone only after **two identical assignments**; before that it is the first suggestion. *Wrong recipient* unlearns it.
- Everything learned is listed under [Settings › Learned](/settings/learned) and can be deleted there.
- With **all members** seeing the shared inbox, everyone can assign every document there to anyone, also to themselves – choose it only where that is fine.
- `DOCS_CONSUME_DISPLAY` (for example `\\nas\scan`) shows the personal drop folders as people know them on the network.

## WebDAV intake

A folder for scanners that only know WebDAV, phone apps and file managers: switch it on under [Settings › Sources](/settings/sources) (*Make an app password*); there are the address, your user name and the app password.

- **Windows:** Explorer › This PC › *Map network drive* › the address (`https://…/dav/`, https only). Windows copies files up to 50 MB unless its WebClient limit is raised; Microsoft no longer develops this client.
- **macOS:** Finder › Go › *Connect to Server* (⌘K) › the address. **Linux:** Files › *Other Locations* › `davs://…/dav/`. **Scanners and phone apps:** WebDAV with the address, the user name and the app password.
- Every copied file goes through the normal intake into your personal space: checked, the quarantine for suspicious files, read; sub-folders become tags, or what *Folder levels* says (as the folder script: `korrespondent,feld:Jahr`).
- The folder never shows your archive: only the folders you made and what you copied in the last 10 minutes and that is still on the stack. Deleting such a file there moves the document to the trash; nothing can be opened or copied out.
- **New app password** ends the old one at once; *Switch off* ends the folder. After 10 wrong passwords an address waits 10 minutes.
