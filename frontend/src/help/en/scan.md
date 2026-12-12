# Scanning with phone and PC

Under [Scan](/scan) you photograph paper; Docs finds the corners, straightens and crops. You can adjust the frame with the magnifier and choose a filter (colour, grey, black and white). Several pages become one PDF.

- **Take photo** opens the phone's camera (in embedded views sometimes the gallery).
- **Live camera** shows the camera picture right in the page and stays open for several pages.
- **On the PC:** drag photos into the field or use the webcam.
- Without a connection scans wait on the device and go up later. If Docs refuses one (too large, link no longer valid …), it stays under **Waiting scans** on this page with the reason: try again, save as PDF or delete.
- The original photos are kept next to the PDF; their metadata (EXIF) only if you choose so.

## Central scanner: shared inbox

An administrator marks a folder source as **shared inbox** under [Settings › Sources](/settings/sources) (for example the folder the office scanner writes to). Docs reads the **addressee** in the address block of each letter and compares it with the people and entities it knows, and with the ways of writing it learned before.

- **Sure** (one name clearly fits, no other): the document goes straight into that person's or entity's space; nobody else sees it.
- **Unsure:** it waits in the **[Shared inbox](/shared-inbox)**. One click on *To …* assigns it (with undo); Docs learns how that recipient is written in the address block (for example "Familie S.") – never the sender's lines – and after two identical assignments sends such letters there by itself.
- **Wrong recipient:** on the document, *Wrong recipient* sends it back to the shared inbox; such letters then always wait there.
- Who sees the shared inbox is a setting: **administrators only** (default) or **all members**. Nobody else ever sees its documents.

## Personal drop folder

With **Personal drop folders** switched on (administrators, [Settings › Sources](/settings/sources)) Docs creates `/consume/personal/<login>/` for every active person. What lands there – for example from a scanner profile "Scan to Anna" – goes into that person's personal space; sub-folders become tags (`Steuer/2026/beleg.pdf` gets the tags *Steuer* and *2026*). Your folder is shown under [Settings › General](/settings). Links in the folder are refused, the path cannot be chosen, and the folder of a switched-off person is ignored.

## How Docs reads the recipient

- Only the **recipient's address block** counts: the lines right above the recipient's postcode line (the address window). The sender's letterhead, its one-line return address and the text of the letter never decide.
- A name in the text ("your doctor Bob Meier will be informed") makes that person a candidate at most.
- A learned way of writing decides alone only after **two identical assignments**; before that it is the first suggestion. *Wrong recipient* unlearns it.
- Everything learned is listed under [Settings › Learned](/settings/learned) and can be deleted there.
- With **all members** seeing the shared inbox, everyone can assign every document there to anyone, also to themselves – choose it only where that is fine.
- `DOCS_CONSUME_DISPLAY` (for example `\\nas\scan`) shows the personal drop folders as people know them on the network.
