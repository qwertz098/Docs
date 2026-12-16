# Search, filter, ask

[Documents](/documents) first shows your **views** as tiles: out of the box *To do, Unpaid, Recently filed, Tax this year, Contracts and insurance, Bank statements, Paper originals, Trash* – plus your own.

- **Search** at the top: words, meaning or both. If the input sounds like a question, the AI answers above the hits with sources [1], [2]. The **✦ AI** symbol at the right of the search field shows that the AI can answer questions; clicking it asks the text as a question, even when it does not sound like one.
- **Words:** every word must occur; the last one also as the beginning of a word (*rech* finds *Rechnung*), "words in quotes" in exactly this order; capitals and accents do not matter. The best hits come first, and the hits are marked in titles and snippets. A document opened from the hits shows them marked in its text: **Next hit** steps through them, ✕ removes the marks.
- **Filters** on the left (phone: the "Filters" button): status, tag groups, correspondents, types, boxes. Several filters combine.
- **More filters** (at the end of the filters): document date and added date from/to, an amount range in one currency, tags none of which a document carries, *any* instead of *all* chosen tags, conditions on custom fields (is, is not, before/below, after/above, contains, empty, set) and the order – also by a custom field. Several correspondents or types may be chosen. Saved views, the export and *Select all N matches* take the same filters.
- **Save as view** (shown once a search or filter is chosen) turns search and filters into a new tile; the tile **+ New view** at the end of the overview opens the list with the filters open (on the phone the filter sheet). A view keeps every filter of the list: tags (all, any of them, none), correspondents, types, spaces, date and amount ranges, custom fields, possible duplicates, incomplete scans, (tax) year and order.
- **Change filters** on an own view puts its filters into the normal filter choice; a banner says which view you are editing. **Update view** saves the filters into the view, **Save as new view** makes a copy, **Cancel** leaves everything as it was. Views that come with Docs (such as *Tax 2026 – collecting*) stay unchanged: **Copy as template** makes an own copy to adapt. In "Edit views" tiles can be ordered and hidden, own ones **renamed** and deleted with ×.
- **Export ZIP** downloads the originals of every hit of the current search, filters or view as a ZIP with a list (CSV). Above 5,000 documents (`DOCS_EXPORT_MAX`) the file holds the first ones and Docs says so.
- Long lists load piece by piece: **Load more** at the end.
- **Through the results:** a document opened from the list shows **‹ 3 of 17 ›** above it: the arrows, the ← → keys (not while typing) and, on the phone, a swipe to the left or right (not from the screen edge) open the next or previous result, with the search marks. A changed form asks first. **← Results** or the back button returns to the list, at the document you looked at last.
- **The document page** shows the status as a symbol right of the title: a stack (not filed yet), a folder (filed), a trash can (in the trash). **On the phone** the document fills the screen, edge to edge; its actions (file, download, reply, pages, form, trash …) are behind the floating **⋯** button at the bottom right.

## Reply to a letter

On a letter, **Reply** writes a draft answer for you.

1. Docs reads the letter: who sent it (their address), the references (customer number, invoice number, contract number, their reference, the letter's date), what the letter asks for, a deadline and the language. Everything can be corrected.
2. It asks what it cannot know: agree or object (and why), which date you propose, anything else, whether to ask for a confirmation of receipt.
3. **Write draft** makes the reply in the letter's language (English, German, French, Spanish, Italian, Chinese, Japanese): your address, place and date, subject with the references, salutation, text, closing, your name. Every part stays editable.
4. **PDF** downloads the letter as a new PDF (letters in Chinese or Japanese with the free Noto Sans font: an administrator loads it once from the letter – 8 MB for Chinese, 4.5 MB for Japanese, only the font file is fetched; in the desktop app's own Docs it loads by itself; only the characters used are embedded; without it a text file); **Copy for a mail** and **Open in mail app** give subject and text for an e-mail.
5. **File reply** stores it as a new document in the letter's space, linked to the letter ("Reply to" / "Replies" on both), with the status tag *reply* and, if you like, a reminder for the deadline with a **To** field.

Your address for letters is set per space under [Settings › General](/settings): your personal space, or an entity you may write in. It never goes to an AI.

- **AI:** Docs uses the AI of the job *Replies to letters* (Administration › AI; without settings of its own the one for suggestions). Without AI the draft comes from templates with the values Docs found.
- An AI **outside your own network** is used only when an administrator confirmed it under Administration › AI, and then Docs asks again for each letter before its text goes there.
- Only people who may read the letter **and** write in its space can reply. Agents may prepare and draft replies; filing one is a proposal a person confirms.

## Spaces

Every document lies in one space. The document page shows it; if you may write in more than one space, choose another one there to move the document. **Store new documents in** (Documents and Scan) sets where uploads, scans and shared files go; every upload button, the drop zone and the message after an upload name it; the choice lasts only for this session and goes back to your own space when you sign out. **Filters › Spaces** shows the documents of one space. With read access only, the page shows the document without the form and without the buttons that change it.

## Many documents at once

Tick documents in the list (the box in a tile's corner; **Shift** ticks everything up to the last tick, also with Shift+Space; Esc clears). With everything shown ticked, **Select all N matches** takes every hit of the search or filter, also those not loaded yet.

- The bar at the bottom changes them together: **Tags** (add or remove), **Type**, **Correspondent**, **Object** (only documents of the object's space get its tag), **Move**, **Keep paper longer** (only later), **Read again**, **Delete** (into the trash).
- **Field** in the bar sets one custom field on all ticked documents (or clears it); by name it is the field of that name in each document's space, documents of a space without it are skipped.
- First Docs shows what changes: how many documents change, which are already so, which are skipped and why (no right, would shorten the retention, …). Then **Change N documents** changes exactly those.
- Each change is in the history of its document, marked *batch*. **Undo** in the message, or **Undo batch** in a document's history, puts back every document of the batch that was not changed since; reading the text again stays. Large batches run in the background with progress.
- A batch is one decision for what Docs learns: tagging 40 letters at once teaches like one letter, not like 40.
- An AI agent uses the same command; deleting or moving becomes one proposal for the whole group under [Tasks](/tasks).

## Mails, Office files, PDFs with a password

- **Mails** (`.eml`, Outlook `.msg`) show as a mail: from, to, copy, date, subject, the text and the names of the attachments. The text is shown as plain text – no pictures, nothing loaded from outside, no scripts. The header values are also under *Own fields*, and everything is searchable. Attachments are only listed; a mailbox ([Mail](/help/mail)) stores them as documents of their own.
- **Office files** (Word, Excel, PowerPoint, LibreOffice: docx, xlsx, pptx, odt, ods, odp) get their text without extra services: spreadsheets one line per row, presentations slide by slide with the speaker notes.
- **Web pages and Office files as PDF** (when the administrator set up the PDF renderer): an HTML file – a fetched receipt, a mail attachment, an upload – becomes a PDF that Docs shows, reads and searches; the page itself stays unchanged as the original. Office files (also doc, xls, ppt, rtf) get such a PDF for their pages; their text is still read from the file. The document says *Made from HTML* (or *Word*, *Excel* …) with **Download original** and **Download PDF**; under *Files* the PDF is the *machine-made PDF*, kept for good and in every backup. Without the renderer a web page waits in the quarantine. A mail's own text always stays plain text.
- **PDFs with a password** (payslips, bank statements, some invoices) are stored as they came. On the document, enter the password and choose **Open**: Docs makes a machine-made copy for text and pages; it appears under *Files* as *unlocked copy*, is kept for good and is in every backup, so no password is needed after a restore. The original stays unchanged. Only people can do this, not AI agents; after several wrong passwords Docs waits a while.
- **Remember password** (off unless you tick it): *Only for this document* opens its new versions by itself; *Known password of this space* is tried on every new locked PDF there – handy for a bank or phone company that always uses the same password. Docs stores it encrypted, never shows it again and only tries stored passwords (nothing is guessed); AI agents never see one, but their uploads are opened too. The document shows *Password remembered* with **Forget password**; all of a space's are under [Settings](/settings) › *Spaces* › *Remembered PDF passwords* (administrators and who may write there) with name, last use and documents opened. A newly remembered known password is also tried once on the PDFs of the space stored still locked; the message and the list say how many it opened.

## Pages: arrange, turn, split, merge

![The Pages dialog: one page moved, one left out, the blank page marked](/help/pages-arrange.png)

- **Pages** on a document shows every page: ↺ ↻ turn a page for display (pictures, preview, large view; a page read by text recognition is read again), ✂ between two pages marks a split, **Split into N** makes new documents from copies of the pages. **At separator sheets** splits a batch scan at Docs' separator sheets.
- **Arrange:** drag a page to another place (with the mouse on its picture; on the phone by the ⠿ handle), or move it with ← →; ✕ leaves a page out (↩ takes it back), **Leave out N blank pages** removes the pages reading found empty. **Save as a new document** makes a document of the pages in this order; below it you choose what remains: **One document** (the default: the new one, with the original file kept inside it) or **Two documents** (the old one stays as it is). **Separate again** on the new document brings the old one back, at any time. Closing the dialog with changes asks first.
- **On the phone** the tiles are compact: ⋯ on a page opens **One place earlier / later**, **To place (1–N)**, turn and split; the rarely needed buttons are under **⋯ More**. **Arranging a filed document** keeps it filed with its date, and moves its costs, tasks, reminders, mail links and history to the new document (**Separate again** gives them back).
- **Merge:** tick two or more documents in the list and choose **Merge** in the bar; put them in order with ↑ ↓, or **Arrange page by page** to mix their pages freely (each page marked A, B … by its document) – a new document is made from copies of their pages (all from one space). The new document takes every tag and what the originals have in common (type, correspondent, dates, amount with its currency, custom fields, the ASN when only one has one, the paper place), the latest destroy date and all their notes; where they differ, you choose. What becomes of the documents you merge: by default the new document **takes their originals**, bit for bit – one document remains, its file list shows each one as *Original of …*; or keep them as documents of their own, or move them to the trash. **Undo** in the message brings back the state before; **Separate again** on the merged document does the same at any time.
- **Download:** when a page is turned, **Download as shown** gives a PDF with the pages turned as on screen (made by Docs), **Original** the file as it came.
- The originals are never changed: they stay as they are, leave the stack and are linked to the new documents (*Split into*, *Pages of*, *Merged from*). Copied pages are not encoded again; pages of PDFs, JPEG and PNG pictures can be copied.
- **Mails and Office files** cannot be split or merged (they have no pages to copy), nor can **PDFs with a password** until they are opened – then only if the PDF's protection allows taking pages out; turning always works once opened. Documents of **another app** (ERP) are read only here: the app changes their pages.
- **Filters › Status › Possible duplicates** lists documents that look like another one of their space (same correspondent, date and amount, or almost the same text). Nothing is ever deleted by itself; **Not a duplicate** on the document removes the hint.
- **Filters › Status › Incomplete scans** lists documents whose every page is also in another document of their space that has more pages (a bundle scanned again with the missing sheet). The hint on the document carries over what was set and trashes the incomplete one; never by itself. When an AI agent proposes it, **Accept…** under [Tasks](/tasks) shows the same check and asks where both have different values.

![Merge page by page: pages of two documents, A and B, and what becomes of them](/help/merge-pages.png)

## Forms

![Fill in the form: the page beside the fields, the IBAN field marked](/help/form-fill.png)

A PDF with form fields shows **Fill in form** on the document page: one input per field (text, box, choice, radio buttons; read-only and signature fields are shown but not filled). **Save** writes the values into a copy of the PDF that becomes the document's next version; the empty form stays unchanged as the version before, and what you entered is found by the search. Forms that come in filled are read with their values. Older documents show the button after **Read again**. The page is shown beside the fields with every field marked: a click on a mark goes to its field, and the field you are in lights up on the page (a form with several pages: ‹ › above the picture).

## File versions and sending by mail

- **Versions:** under *File versions* the document page lists every version of its file – date, size, the start of its checksum and who stored it; the current one is marked, each opens or downloads. **New version** stores a corrected or newer file; the older versions stay unchanged, and text, pages and suggestions follow the new one. Documents of another app (the ERP) get their versions from that app.
- **Send by mail:** on a document, or for documents ticked in the list (up to 50), **Send by mail** sends the originals to the address you type – optionally the unlocked copy of a PDF with a password and the read text – over the mail server of this installation. Docs never sends anything by itself; an AI agent can only propose it ([Tasks](/tasks)). The history of each document names the recipient, never the content. A mail takes up to 20 MB, a person sends up to 20 mails an hour (an administrator can change both).
