# Security

## Files from outside

- **Checked on arrival:** the content must match the file name; PDFs with JavaScript, actions on opening, embedded files or forms that send data, Office files with macros and archives with programs go to quarantine instead of onto the stack.
- **Sandbox (optional):** checks and reads every file from outside in its own container without internet, database or storage. If it does not answer, the file goes to quarantine.
- **Web pages (optional PDF renderer):** Docs never opens an HTML file in a browser itself. With the renderer (Gotenberg, its own container without internet) the page becomes a PDF with JavaScript off and nothing loaded from outside; the PDF is checked like a new file. Without it, or when it fails, the page goes to quarantine.
- **Without a sandbox:** Docs reads each file in a child process of its own with the sandbox's limits for memory and time; a file that reaches a limit is kept without text and with a note. Only on Windows does Docs read in its own process.
- **Quarantine:** files that look dangerous or could not be checked are kept aside, not filed. Administrators see them under [Administration › Quarantine](/admin/quarantine) with reason and source and **release** them (they become a document on the stack) or **discard** them. An AI agent may only propose a release; a person confirms it under [Tasks](/tasks). Files of the ERP appear there only as “file of the ERP”: administrators may discard them, only the ERP releases them.
- **Virus scanner (optional):** ClamAV next to the sandbox, without internet; a separate helper fetches its signatures.
- **Mail:** allowed senders are recognised by the From address only, without SPF or DKIM – see [Mail](/help/mail).

## Sign-in and sessions

- Passwords are stored as scrypt hashes; sign-in works only over https; the session cookie is HttpOnly and SameSite=Strict.
- From the sign-in service in front (Authelia, Authentik), Docs takes the person only from requests that come through Caddy or Nginx Proxy Manager of this stack (or an address in `DOCS_TRUSTED_PROXIES`); the same headers from anywhere else are ignored.
- Docs takes that person only together with the shared secret `DOCS_PROXY_SECRET`, which only the sign-in step of Caddy or NPM sends; a proxy host without it gets the login card. After a password reset, switching off or "Sign out everywhere" Docs also refuses the sign-in service's sessions it saw before.
- Wrong passwords are counted per login **and** address, so nobody else can lock an account; at most two password checks run at the same time.
- Sessions are kept on the server: signing out (or signing out everywhere) ends them at once, a password change ends all other sessions, switching a person off ends theirs.
- Wrong passwords slow down: after a few, each further attempt waits longer, up to 15 minutes.
- Sharing to Docs (`/share`) and the API documentation (`/docs`) need a signed-in person.
- With several people only administrators change shared tags, correspondents, document types and workflows; the log shows each person only what they may read.
- From the internet, Authelia asks for password and second factor before Docs is reached ([Reachable from outside](/help/reach)).

## Reach

- Every port is published only on its own address; Docker passes by the machine's firewall, so this address is the real limit.
- **Home network:** Caddy's own port on the LAN address. **On the road:** a VPN, or the app behind Authelia. **Only the intake:** scans with the personal code, nothing to see.

## In the containers

- Docs, sandbox, intake port and mail receiver: read-only file system, no extra privileges, user 10001, a size-limited `/tmp`, limits for memory and processes.
- Caddy, Authelia, the language models and the AI reader also run read-only without privileges; the AI reader and the virus scanner have no internet.
- Nginx Proxy Manager needs root; its first sign-in is publicly known – change it at once.

Originals are never changed; every change is in the log (with a checksum chain).
