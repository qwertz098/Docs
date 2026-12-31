# Stack and filing

The stack is the way in: every new document that is not filed yet. Docs reads the text (text layer, otherwise text recognition) and suggests title, date, amount, due date, correspondent, type and tags. Each suggestion says whether it was **found in the text** or should be **checked**.

## Deciding

- Three large buttons under the document: **File** takes the suggestions found for sure and files, **Later** puts the document at the back, **Trash** moves it to the trash. The next document is there at once.
- Every decision can be undone: the arrow **Undo** in the message, **Z** or Ctrl/⌘+Z; the document is back on top. **Later** changes nothing about the document, so it shows no message.
- Filing takes only the values found for sure; suggestions marked "please check" stay open until you take them.
- **Dates:** the date of the letter is the one after the place ("Berlin, 3 March 2025"), after "Date:" or alone in the head – not a due date, a period, a birth date or "your letter of …". Month names are read in all seven languages, Chinese and Japanese dates too. A date like 03/04/2025 is read in the order of your country ([Settings › General](/settings) › Country: month first in the USA, day first in most of Europe); until a country is set there, such a date is marked "please check".
- **Swiping on the phone** leafs through the stack and decides nothing: to the left comes the next document, to the right the one before, from the first one the last one scanned. There is no animation: the card does not move under your finger, and the screen does not scroll. On first use a short hint above the buttons says what to do (× closes it).
- With a keyboard (the card or the page focused, not while typing in a field): **→** or **↵** files, **←** later, **Del** trash, the digits **1–9** take single tag suggestions.

## Why these suggestions?

Below the suggestions, *Why these suggestions?* names for each one where it comes from: its **matching rule**, its **name** in the text, or the **words Docs learned** in this space – with *Show*, which opens the entry under [Settings › Learned](/settings/learned), where you can delete it. See [What Docs learned](/help/learned).

## Changing values and tags

A tap on a value (amount, due date, type, correspondent …) takes the suggestion; a second tap or the pencil ✎ opens it for editing. ↵ or leaving the field saves, Esc cancels. Changed values carry "✎ by you". A tag's name does nothing when tapped: **×** next to it removes the tag (with Undo), **+ Tag** or the field *Add tag…* adds one.

**Always a tile:** correspondent, type, date and amount always have one; without a suggestion it is empty and dashed (**+ Correspondent**), and a tap opens the field – correspondent and type offer the existing ones, a new name is created. An amount may carry its currency (“120 CHF”). Above the tiles, **Space** moves the document to another space you may write in (shown only when there are several; the suggestions are made anew for that space), and **Object** gives it an object of its space – a house, a car – by setting the object's tag (**No object** takes it off). Both with Undo. On a phone this is in the *Details* sheet.

## Large view

A tap on the page shows the document large inside the app, with every page and zoom; from there it also opens in a new tab or downloads. On the phone the button at the top right of the page switches between full width (the page can then be moved up and down) and full height.

## Turned pages and look-alikes

- **Page seems turned:** before Docs reads a scan it checks the orientation; when it is sure, it reads the page upright and asks *Turn* or *Leave* (one line on the card, both with Undo). **Pages** (in the details) turns any page by hand or splits the document – the original file is never changed.
- **Looks like …:** a document that looks like another one of the space (same correspondent, date and amount, or almost the same text) says so. *Check* shows it: open the other one, mark **Not a duplicate**, or move this one to the trash. Docs never deletes a duplicate by itself.
- **Incomplete scan:** when a bundle was scanned again because a sheet was missing, Docs compares the pages (their text and numbers, or the page picture when there is no text) and says so on both: “every page is also in …, there also page 3”. *Trash the incomplete one…* shows what is carried over to the complete one (tags, type, correspondent, fields, ASN, note, reminders) and asks where both have different values; then the incomplete one goes to the trash, with Undo. **Not incomplete** removes the hint. Nothing happens by itself.

## On the phone and in narrow windows

The page fills the top of the card; below it the title, one line with the values that fit (correspondent, date, amount, type …), the tags and the suggested tags as chips and the three buttons. The chips fill the width – one row on a phone, up to two in a wider window; **×** removes a tag, a tap on a suggestion (**+ Name**, dashed) takes it, both with Undo; what does not fit is behind **+N**. A tap on the values (**Details**), on **+N** or on **+ Tag** opens everything in a sheet: all values, all tags, the tag suggestions and why they were made. Long titles and tag names end in "…".

Unknown words are never created silently; new tags only appear when you take them.

**Page width on a wide card:** drag the line between the page and the fields to make the page wider or narrower (← → with the line focused); a double-click gives back the automatic width. The browser remembers it.
