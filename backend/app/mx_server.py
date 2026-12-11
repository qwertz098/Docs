"""Own mail receiver for the mail-in addresses (tag1+tag2+person@docs.example.com), Compose profile "mx".

Start in the same image as Docs:  python -m app.mx_server   (port 2525; Compose publishes it as 25)
It takes mail only for DOCS_INBOX_DOMAIN, never relays, limits size, and passes each message over the internal network
to Docs (POST /api/v1/inbox/receive), which checks the sender against the list in Settings, routes it and stores the
attachments (through the sandbox, if set up). No database, no files kept here. TLS (STARTTLS) with
DOCS_MX_TLS_CERT / DOCS_MX_TLS_KEY if given.
"""
import os

import httpx

MAX = 40 * 1024 * 1024


class Handler:
    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        dom = os.environ.get("DOCS_INBOX_DOMAIN", "").lower()
        if not dom or not address.lower().endswith("@" + dom):
            return "550 5.7.1 Relaying denied"
        if len(envelope.rcpt_tos) >= 5:
            return "452 4.5.3 Too many recipients"
        envelope.rcpt_tos.append(address)
        return "250 OK"

    async def handle_DATA(self, server, session, envelope):
        data = envelope.original_content or envelope.content
        if len(data) > MAX:
            return "552 5.3.4 Message too big"
        import asyncio
        try:
            r = await asyncio.to_thread(httpx.post, os.environ.get("DOCS_INTERNAL_URL", "http://docs:8080").rstrip("/") + "/api/v1/inbox/receive",
                                        content=data, timeout=600, headers={"X-Docs-Intake-Token": os.environ.get("DOCS_INBOX_TOKEN", ""),
                                        "X-Envelope-From": envelope.mail_from or "", "X-Envelope-To": ",".join(envelope.rcpt_tos),
                                        "Content-Type": "message/rfc822"})
        except httpx.HTTPError:
            return "451 4.3.0 Try again later"
        if r.status_code == 200:
            return "250 Message accepted"
        if r.status_code == 403:
            return "550 5.7.1 Sender not allowed"
        if r.status_code == 404:
            return "550 5.1.1 No such mailbox"
        return "451 4.3.0 Try again later"


def main() -> None:
    missing = [n for n in ['DOCS_INBOX_DOMAIN', 'DOCS_INBOX_TOKEN'] if not os.environ.get(n)]
    if missing:
        raise SystemExit(f"Set {', '.join(missing)} in .env (see examples/team-full.env).")
    import ssl
    import time
    from aiosmtpd.controller import Controller
    tls = None
    if os.environ.get("DOCS_MX_TLS_CERT") and os.environ.get("DOCS_MX_TLS_KEY"):
        tls = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        tls.load_cert_chain(os.environ["DOCS_MX_TLS_CERT"], os.environ["DOCS_MX_TLS_KEY"])
    c = Controller(Handler(), hostname="0.0.0.0", port=int(os.environ.get("DOCS_MX_PORT", "2525")), data_size_limit=MAX,
                   server_hostname=os.environ.get("DOCS_INBOX_DOMAIN") or None, tls_context=tls, require_starttls=False)
    c.start()
    print(f"Docs mail receiver for @{os.environ.get('DOCS_INBOX_DOMAIN', '?')} on port {c.port}", flush=True)
    try:
        while True:
            time.sleep(3600)
    finally:
        c.stop()


if __name__ == "__main__":
    main()
