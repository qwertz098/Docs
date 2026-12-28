# Desktop app

The desktop app for **Windows, Linux and macOS** shows Docs in its own window and adds what a browser cannot: **watched folders**, **Send to › Docs**, the **scanner** and an icon in the **tray**. It works in one of two modes, chosen at the first start:

- **Connect to a Docs server:** Docs runs on a server, a NAS or in your company; the app is a client. Choose this when Docs is already set up somewhere or several people use it.
- **Only this computer:** the app starts its own Docs in the background – no server, no Docker, no sign-in. The documents stay in your user folder. Choose this to try Docs or when only you use it on this PC. See [Move to a server](/help/desktop#move-to-a-server).

![The two modes of the desktop app: connected to a Docs server, or only this computer](/help/desktop-modes.png)

## Profiles

Every account of the computer has its own settings. On a computer shared under one account, add a **profile** per person: each has its own Docs address, its own connection (sign-in) and its own watched folders. Profiles are switched in the window and in the tray; a file of one profile's folder only ever goes to that person's Docs.

Profiles keep sign-ins and folders apart, but they are **not a security boundary**: anyone using this account of the computer can open every profile; give each person their own account where that matters. On macOS 14 and later each profile has its own browser store; on older macOS all profiles share one, so switching the profile signs the other one out in its window. **Removing a profile** deletes its files still waiting in the app (Send to, scans not sent yet) and its sign-in in the window, and ends its key in Docs – later, as soon as Docs can be reached, if it cannot be now.

## Connecting

For a server profile the app opens Docs; sign in as usual. Docs then asks **Connect the desktop app?** and shows a code – the app shows the same one. After **Connect** the app gets its own key: it may **only put files into your personal space** and ask which of its files Docs has already, nothing else (no searching; reading only once you allow *Archive as a drive*, see below). Under [Settings](/settings) › *Desktop app* you see your connected apps and remove one with **Disconnect**; *Sign out everywhere* and a password reset end them too. The key is kept in the system's keychain.

With a sign-in service (Authelia) in front, only the app's upload paths pass it; Docs checks the key itself. With Authentik, add `^/api/v1/device/(claim|me|upload|has-files|disconnect)$` and `^/api/v1/device/drive(/change|/files/[^/?]+)?([?].*)?$` as unauthenticated paths.

A key that is not used for a year ends by itself; every upload renews it. Administrators see the desktop apps of every person there and can disconnect any of them. Connecting a profile again ends its old key. An address with `http://` outside this computer and your home network is only accepted after a clear warning: documents and the key would cross the network unencrypted – use `https://`.

## Watched folders

A profile watches as many folders as you like; it suggests `Documents/Docs/<name>`, **Add folder…** adds more. New files in them go to Docs. Each folder has its own **settings**: tags every file gets, a correspondent, a document type, custom fields (`Name=Value`) and the **sub-folder levels** – empty, every sub-folder name becomes a tag; otherwise, as with the folder script, e.g. `korrespondent,feld:Jahr` makes `Stadtwerke/2026/invoice.pdf` a document of the correspondent *Stadtwerke* with the field *Jahr* = 2026.

- **Leave files where they are** (the default for a new folder): the app remembers each file's checksum (SHA-256). A renamed or copied file is not sent again; a file changed in place becomes a **new version** of its document (its tags and values stay).
- **Move to a sub-folder:** a sent file moves to **Gesendet** (or *Sent*, in the language of that moment), keeping its sub-folders; refused files move to **Docs-abgelehnt**. A folder from an older version of the app keeps doing this.
- **Delete:** a sent file is deleted; refused files move to **Docs-abgelehnt**.

**Exclude** takes patterns, one per line: `*` and `?` within a name, `**` across folders; without `/` a pattern applies to file and folder names (`Thumbs.db`, `Entwürfe`), with `/` to the path inside the folder (`Archiv/*.pdf`). A new folder starts with `*.tmp`, `~$*`, `Thumbs.db`, `desktop.ini`, `.DS_Store`, `*.bak` and `*.lnk`; partial downloads and names starting with a dot are always skipped.

A file still being written is taken only when it stopped changing. **Offline** the files simply wait and go up later. The tray pauses all watched folders, a folder's settings switch it off alone. Each folder shows when it was checked last, the last file sent and what went wrong; **Check now** looks at once, also within the pause after Docs did not answer.

Before sending, the app asks Docs which of the new files it has already – only among the documents you can see, only by checksum – and skips those. Only Docs itself moves a file to **Docs-abgelehnt** (a type it does not take, too large); an error of a proxy in front or a wrong address keeps the file waiting. A file that cannot be read (opened by another program) is skipped and shown, the others go on. A file that changed while it was being sent stays and goes up again once it is stable; a file Docs already has is never sent twice.

## Send to and Open with

- **Windows:** right-click files › **Send to › Docs**, or *Open with › Docs*.
- **Linux:** *Open with › Docs* in the file manager.
- **Command line:** `docs-desktop --send file1.pdf file2.jpg`.

The files go to the profile marked *used for Send to and the scanner*; the originals stay where they are.

## Scanner

- **Windows:** WIA – the scanners of nearly every maker. Choose the scanner, scan one or more pages (also from the feeder); they become **one PDF**. TWAIN is not offered: WIA covers the same devices.
- **Linux, macOS:** with the program `scanimage` (package *sane-utils*, on macOS *sane-backends* from Homebrew) one page per click. Without it, scanning is off.

Existing PDFs are never changed; a scan is made into a new PDF without recompressing the pictures.

## Archive as a drive

Under *Profiles*, **Show the archive as a drive** shows what you may read in Docs as folders in Explorer (Windows) or the file manager (Linux): **Tags**, **Correspondents**, **Types**, **Years**. A tag folder holds its documents and, as sub-folders, the tags below it and the tags its documents also carry – *Tags › A › B* holds the documents with A and B, and so on down to the single document. A file is named `<date> <title>.<ext>`; web pages and Office files come as their PDF, everything else as the original.

- **Allow it first:** the app reads only once you allow it in Docs under [Settings](/settings) › *Desktop app* › **Archive as a drive** (the app opens that page with **Allow in Docs**). You can take it back there at any time; uploads keep working. The drive shows exactly what you may read in Docs.
- **Windows:** the drive appears as **Docs (<profile>)** in Explorer's navigation pane, like OneDrive. A file is loaded only when you open it (*online only*); *Always keep on this device* and *Free up space* work as usual.
- **Linux:** the drive is mounted with FUSE at `~/Docs (<profile>)` (changeable); a normal user needs `fusermount3` (package *fuse3*).
- **Read only:** deleting, renaming and moving are refused – do that in Docs; the app says why. Files dropped into the folder **Eingang** at the top are uploaded like those of the watched folder and then leave it; on Windows a file put anywhere else is moved to *Eingang*.
- Changes in Docs show after a few seconds (*Look for changes every … seconds*, default 30, and whenever a window of the app gets the focus). macOS is not supported yet: it needs a File Provider and an Apple developer account.

## Only this computer

Docs runs at `http://127.0.0.1:<port>` and only answers this computer. Other accounts and programs of the computer get nothing without the key the app keeps in your keychain.

- **Local port:** default 8765 (or the next free one). Change it in the app under *This computer*; if the port is taken at start, the app says so and offers a free one.
- **Text recognition:** German and English come with the app on Windows; further languages under [Administration](/admin/ocr-languages) › *Text recognition languages*. On Linux and macOS install Tesseract (`tesseract-ocr`, `tesseract-ocr-deu`; macOS: `brew install tesseract tesseract-lang`).
- **AI:** no AI models come with the app. Suggestions, questions, AI text recognition of difficult scans and semantic search use a provider you choose under [Administration › AI](/admin/ai) – Claude, OpenAI, Mistral, Gemini, OpenRouter or your own service (for example an Ollama or LM Studio you run yourself) – or the agents with your subscription. Document contents go to an outside service only after you confirm it. Without AI everything works with rules and learning.
- **AI tools** on this computer (Claude Code, Claude Desktop, other MCP clients): see [AI](/help/ai).
- Logs: *This computer › Open logs*. If Docs stops unexpectedly, the app starts it again.
- **HTML files** (for example saved e-mails or invoices) are turned into PDFs by the app with the system's web view – WebView2 on Windows, WebKit on macOS and Linux –, like Gotenberg on a server. Invisibly, without JavaScript and without loading anything from the internet: images and fonts from elsewhere are then missing in the PDF. *This computer* shows **HTML view: on**. Office files stay with their text here.

- **Safety:** the app only talks to its own Docs – it checks a proof before it hands over its key or any file – and keeps the data folder readable only for your account. A Docs left running after the app crashed is ended at the next start, so two never use the same data.

## Move to a server

There is no synchronisation between the two modes. To move:

1. In the app's Docs: [Administration › Backup](/admin/backup) – create a backup set.
2. Set up Docs on the server and restore the backup set there ([Backup](/help/backup)).
3. In the app: add a profile **Connect to a Docs server**, then remove the *This computer* profile (its data stays in your user folder until you delete it).

## Installing

Installers for Windows (`.exe`), Linux (`.deb`, `.rpm`; they use the system's WebKitGTK and GTK, no AppImage; Ubuntu 26.04 or a distribution with at least glibc 2.43 and WebKitGTK 2.52 – Debian 12/13 and Ubuntu 22.04/24.04 are too old) and macOS (`.dmg`, Apple silicon only, no Intel Macs) come from the release page. They are not signed yet: Windows SmartScreen asks once (*More info › Run anyway*); on macOS open the app the first time with right-click › **Open** (or *System Settings › Privacy & Security › Open anyway*).

## Updates

The app looks for a new version at the start and once a day (*About › Check for updates*, on by default; **Check now** looks at once). Only the question for the latest version number goes to GitHub – no documents, no settings, no ids. When there is one, the tray and the window show **Update to <version> available**.

On Windows and macOS, **Install and restart** installs it with one click: the app downloads the update, checks its signature, stops *Only this computer* cleanly, installs and restarts. Nothing is ever installed without your click. Before the database changes, Docs makes a backup set by itself at the next start. On Linux and in a build without a signature, the app only shows **New version <version>** with a link to the release page; get the new package or installer there.

When your Docs server expects a newer app, the profile shows **The server expects at least version <version>** with the same action.

## For administrators: preset a server

For a rollout, the Docs address can be preset, with `docs-desktop --server https://docs.example.com` or a file `docs-desktop.json`:

```json
{ "server": "https://docs.example.com", "label": "Firma", "local_allowed": false }
```

- **Windows:** put the file next to the setup `.exe`; the installer copies it into the install folder next to `docs-desktop.exe`.
- **macOS:** next to `Docs.app` or as `/Library/Application Support/Docs/docs-desktop.json`.
- **Linux:** `/etc/docs-desktop.json` (or next to the program).

At the first start without a profile, the app then makes the server profile and goes straight to the code for connecting; it never changes existing profiles. `label` names the profile (empty: the computer and account name), `local_allowed: false` hides *Only this computer*. An `http://` address on the internet asks first, as when typed in.
