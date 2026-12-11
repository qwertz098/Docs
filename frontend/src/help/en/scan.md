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
- **Unsure:** it waits in the **[Shared inbox](/shared-inbox)**. One click on *To …* assigns it (with undo); Docs learns how that recipient is written (for example "Familie S.") and sends such letters there by itself next time.
- **Wrong recipient:** on the document, *Wrong recipient* sends it back to the shared inbox; such letters then always wait there.
- Who sees the shared inbox is a setting: **administrators only** (default) or **all members**. Nobody else ever sees its documents.

## Personal drop folder

With **Personal drop folders** switched on (administrators, [Settings › Sources](/settings/sources)) Docs creates `/consume/personal/<login>/` for every active person. What lands there – for example from a scanner profile "Scan to Anna" – goes into that person's personal space; sub-folders become tags (`Steuer/2026/beleg.pdf` gets the tags *Steuer* and *2026*). Your folder is shown under [Settings › General](/settings). Links in the folder are refused, the path cannot be chosen, and the folder of a switched-off person is ignored.
