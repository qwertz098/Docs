"""Mailboxes over IMAP for standalone Docs (not attached to an ERP); modelled on MiniERP `services/inbox.py`.

- Docs opens only the configured folder (SELECT), never lists or touches other folders.
- Optional filter: only mails carrying a given IMAP keyword (tag), e.g. "Docs".
- New mails are found by UID (not by \\Seen), so the read state stays as it is.
- Reading tags: IMAP keywords become tags, \\Flagged becomes the status tag "todo".
- Writing (only when not read-only): the "filed" keyword after storing (optional), and tag changes in Docs go back as
  keywords; "todo" sets \\Flagged, "done" removes it. Gmail keeps labels elsewhere (X-GM-LABELS) and is not covered yet.
"""
import base64
import hashlib
import imaplib
import re
import socket
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

SECURITY = ("ssl", "starttls", "none")
SYSTEM_FLAGS = {"\\seen", "\\answered", "\\flagged", "\\deleted", "\\draft", "\\recent", "$mdnsent", "$forwarded", "$junk", "$notjunk", "$phishing"}


def clean_tags(tags: list[str] | None) -> list[str]:
    """The fixed tags of a mailbox: trimmed, without empty entries and repeats (case kept, compared without case)."""
    out: list[str] = []
    for x in tags or []:
        x = str(x).strip()[:80]
        if x and x.lower() not in {y.lower() for y in out}:
            out.append(x)
    return out[:20]


# --- secret for stored passwords ---------------------------------------------------------------------

def _fernet() -> Fernet:
    key = settings.secret_key
    if not key:
        path = settings.data_dir / "secret.key"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(Fernet.generate_key().decode())
            path.chmod(0o600)
        key = path.read_text().strip()
    raw = hashlib.sha256(key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(raw))


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken:
        raise CommandError("The stored mailbox password cannot be decrypted (secret key changed); please enter it again.")


def keyword_atom(name: str) -> str:
    """IMAP keywords are atoms: no spaces, brackets, quotes, percent, star or backslash."""
    return re.sub(r'[\s(){}\[\]"%*\\\x00-\x1f]', "_", name.strip())[:60] or "Docs"


# --- schemas --------------------------------------------------------------------------------------------

class MailboxIn(s.BaseModel):
    id: str | None = s.Field(None, description="Empty to create")
    name: str
    host: str
    port: int | None = None
    security: str = "ssl"
    username: str | None = None
    password: str | None = s.Field(None, description="Write only; empty keeps the stored password")
    folder: str = s.Field("INBOX", description="The only folder Docs opens")
    only_keyword: str | None = s.Field(None, description="Optional: only mails with this IMAP keyword (tag)")
    interval_min: int = s.Field(15, ge=1)
    space_id: str | None = s.Field(None, description="Space its documents go to; default the personal space")
    read_only: bool = s.Field(True, description="Never write flags or keywords to the server")
    sync_tags: bool = s.Field(True, description="IMAP keywords <-> tags, \\Flagged <-> todo")
    store_mail: bool | None = s.Field(None, description="Keep every mail itself as a document (.eml); off: only the attachments, the "
                                                          "mail text as their note, the mail itself only with the marker #mail. Empty: off "
                                                          "for a new mailbox, unchanged for an existing one")
    mark_filed: bool = s.Field(True, description="Tag the mail on the server once stored (needs read_only false)")
    tags: list[str] = s.Field([], description="Tags for every document from this mailbox (e.g. Sent: outgoing)")
    filed_keyword: str = "DocsFiled"
    enabled: bool = False


class MailboxOut(s.BaseModel):
    id: str
    name: str
    host: str
    port: int
    security: str
    username: str | None
    has_password: bool
    folder: str
    only_keyword: str | None
    interval_min: int
    read_only: bool
    sync_tags: bool
    store_mail: bool
    mark_filed: bool
    filed_keyword: str
    tags: list[str] = []
    enabled: bool
    last_uid: int
    last_run_at: datetime | None
    last_error: str | None
    kind: str = s.Field("imap", description="imap | m365-mail (Outlook over Microsoft Graph)")
    m365: dict | None = s.Field(None, description="m365-mail: sign-in, folder, after-action and category settings")


class MailboxList(s.BaseModel):
    items: list[MailboxOut]
    m365_defaults: dict = s.Field({}, description="Presets for new Outlook (Microsoft 365) mailboxes: client id, tenant, cloud")


class MailboxIdIn(s.BaseModel):
    id: str


class TestOut(s.BaseModel):
    ok: bool
    folder: str
    messages: int
    matching: int
    keywords_allowed: bool = s.Field(description="The server accepts own keywords in this folder (PERMANENTFLAGS \\*)")


class FetchOut(s.BaseModel):
    new: int = 0
    documents: int = 0
    duplicate: int = 0
    failed: int = 0
    errors: list[str] = []


def _out(b: m.Mailbox) -> MailboxOut:
    if b.kind == "m365-mail":
        from . import m365_mail
        return m365_mail.out(b)
    return _imap_out(b)


def _imap_out(b: m.Mailbox) -> MailboxOut:
    return MailboxOut(id=b.id, name=b.name, host=b.host, port=b.port, security=b.security, username=b.username, has_password=bool(b.password_enc),
                      folder=b.folder, only_keyword=b.only_keyword, interval_min=b.interval_min, read_only=b.read_only, sync_tags=b.sync_tags,
                      store_mail=b.store_mail, mark_filed=b.mark_filed, filed_keyword=b.filed_keyword, enabled=b.enabled, tags=list(b.tags or []),
                      last_uid=b.last_uid, last_run_at=b.last_run_at, last_error=b.last_error)


def _box(session, box_id: str) -> m.Mailbox:
    b = session.get(m.Mailbox, box_id)
    if b is None:
        raise CommandError("Mailbox not found.", 404)
    return b


def _guard(session=None) -> None:
    from . import applink
    if applink.erp_attached(session):
        raise CommandError("Docs is attached to an ERP; mail comes through the ERP inbox (Docs.md 5.6).", 409)


# --- connection --------------------------------------------------------------------------------------------

def _pinned(base: type[imaplib.IMAP4], ip: str) -> type[imaplib.IMAP4]:
    """`base` connecting to `ip` (the address that passed the check) instead of looking the name up again (S14). The
    name stays the host: TLS (SSL and STARTTLS) still verifies the certificate against it."""
    class Pinned(base):  # type: ignore[valid-type,misc]  # a class chosen at run time (tests replace imaplib's)
        def _create_socket(self, timeout):
            if timeout is not None and not timeout:
                raise ValueError("Non-blocking socket (timeout=0) is not supported")
            sock = socket.create_connection((ip, self.port), timeout)
            if isinstance(self, imaplib.IMAP4_SSL):
                return self.ssl_context.wrap_socket(sock, server_hostname=self.host)
            return sock
    return Pinned


def connect(b: m.Mailbox):
    from sqlalchemy.orm import object_session
    from .net import checked_ip
    ip = checked_ip(b.host, object_session(b))  # no internal hosts unless allowed (S14), checked again at every connection
    try:
        cls = _pinned(imaplib.IMAP4_SSL if b.security == "ssl" else imaplib.IMAP4, ip)
        conn = cls(b.host, b.port, timeout=30)
        if b.security == "starttls":
            conn.starttls()
        conn.login(b.username or "", decrypt(b.password_enc) if b.password_enc else "")
        return conn
    except (imaplib.IMAP4.error, OSError) as exc:
        raise CommandError(f"Connection to the mailbox failed: {exc}", 502)


def _quote(folder: str) -> str:
    return '"' + folder.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _select(conn, b: m.Mailbox, readonly: bool) -> int:
    status, data = conn.select(_quote(b.folder), readonly=readonly)
    if status != "OK":
        raise CommandError(f"The folder „{b.folder}“ cannot be opened.", 404)
    return int((data[0] or b"0").decode() or 0) if data else 0


def _uidvalidity(conn) -> int | None:
    typ, data = conn.response("UIDVALIDITY")
    try:
        return int(data[0]) if data and data[0] else None
    except (TypeError, ValueError):
        return None


def _criteria(b: m.Mailbox, since_uid: int | None = None) -> list[str]:
    crit = []
    if since_uid is not None:
        crit += ["UID", f"{since_uid + 1}:*"]
    if b.only_keyword:
        crit += ["KEYWORD", keyword_atom(b.only_keyword)]
    if b.mark_filed and b.filed_keyword:
        crit += ["UNKEYWORD", keyword_atom(b.filed_keyword)]
    return crit or ["ALL"]


def _close(conn) -> None:
    try:
        conn.logout()
    except Exception:
        pass


# --- commands ------------------------------------------------------------------------------------------------

@command("mailbox.list", "Mailboxes (standalone Docs)", input=s.Empty, output=MailboxList, method="GET", path="/mailboxes")
def list_boxes(ctx: Context, p: s.Empty) -> MailboxList:
    from . import auth
    mine = auth.writable(ctx.session, ctx.user_id) if ctx.user_id else None
    from . import m365
    return MailboxList(items=[_out(b) for b in ctx.session.scalars(select(m.Mailbox).order_by(m.Mailbox.name)) if mine is None or b.space_id in mine],
                       m365_defaults=m365.defaults())


@command("mailbox.save", "Create or change a mailbox (password write only)", input=MailboxIn, output=MailboxOut,
         method="POST", path="/mailboxes", kind="propose")
def save_box(ctx: Context, p: MailboxIn) -> MailboxOut:
    _guard(ctx.session)
    from .auditlog import audit
    if p.security not in SECURITY:
        raise CommandError("Encryption: ssl, starttls or none.")
    if not p.name.strip() or not p.host.strip() or not p.folder.strip():
        raise CommandError("Please enter name, server and folder.")
    from . import auth
    from .net import check_host
    b = _box(ctx.session, p.id) if p.id else m.Mailbox()
    if p.id:
        auth.require(ctx, b.space_id, write=True)  # S1: only who may write in its space changes a mailbox
        if b.kind == "m365-mail":
            raise CommandError("A Microsoft 365 mailbox stays one; create a new IMAP mailbox.", 400, code="kind_fixed")
        moved = (b.host, b.port, b.security, b.username or None) != (p.host.strip(), p.port or (993 if p.security == "ssl" else 143),
                                                                    p.security, (p.username or "").strip() or None)
        if moved and b.password_enc and not p.password:
            raise CommandError("The server changed: please enter the password again.", 400, code="password_required")
    check_host(p.host.strip(), ctx.session)
    b.name, b.host, b.security = p.name.strip(), p.host.strip(), p.security
    b.port = p.port or (993 if p.security == "ssl" else 143)
    b.username, b.folder = (p.username or "").strip() or None, p.folder.strip()
    b.only_keyword = keyword_atom(p.only_keyword or "") if (p.only_keyword or "").strip() else None
    b.interval_min, b.read_only, b.sync_tags = p.interval_min, p.read_only, p.sync_tags
    b.tags = clean_tags(p.tags)
    b.store_mail = bool(p.store_mail) if p.store_mail is not None or not p.id else b.store_mail  # default off (2026-12-13)
    b.mark_filed, b.filed_keyword, b.enabled = p.mark_filed, keyword_atom(p.filed_keyword), p.enabled
    if p.password:
        b.password_enc = encrypt(p.password)
    from . import auth
    b.space_id = auth.default_space(ctx, p.space_id)
    ctx.session.add(b)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "mailbox_save", None, {"name": b.name, "host": b.host, "folder": b.folder,
                                                        "only_keyword": b.only_keyword, "read_only": b.read_only, "password_changed": bool(p.password)})
    return _out(b)


@command("mailbox.delete", "Delete a mailbox (stored documents stay)", input=MailboxIdIn, output=s.Ok, method="DELETE",
         path="/mailboxes/{id}", kind="propose")
def delete_box(ctx: Context, p: MailboxIdIn) -> s.Ok:
    from . import auth
    from .auditlog import audit
    b = _box(ctx.session, p.id)
    auth.require(ctx, b.space_id, write=True)
    ctx.session.delete(b)
    if (row := ctx.session.get(m.Setting, _attempts_key(b))) is not None:
        ctx.session.delete(row)
    audit(ctx.session, ctx.actor, "mailbox_delete", None, {"name": b.name})
    return s.Ok()


@command("mailbox.test", "Test the connection: open only the configured folder, count matching mails", input=MailboxIdIn,
         output=TestOut, method="POST", path="/mailboxes/{id}/test")
def test_box(ctx: Context, p: MailboxIdIn) -> TestOut:
    from . import auth
    b = _box(ctx.session, p.id)
    auth.require(ctx, b.space_id, write=True)
    if b.kind == "m365-mail":
        from . import m365_mail
        return m365_mail.test(ctx, b)
    conn = connect(b)
    try:
        total = _select(conn, b, readonly=True)
        _, found = conn.uid("SEARCH", None, *_criteria(b))
        matching = len(found[0].split()) if found and found[0] else 0
        _, perm = conn.response("PERMANENTFLAGS")
        allowed = bool(perm and perm[0] and b"\\*" in perm[0])
        return TestOut(ok=True, folder=b.folder, messages=total, matching=matching, keywords_allowed=allowed)
    finally:
        _close(conn)


@command("mailbox.fetch", "Fetch new mails of the folder now (by UID; the read state stays)", input=MailboxIdIn,
         output=FetchOut, method="POST", path="/mailboxes/{id}/fetch", kind="write")
def fetch_box(ctx: Context, p: MailboxIdIn) -> FetchOut:
    _guard(ctx.session)
    from . import auth
    b = _box(ctx.session, p.id)
    auth.require(ctx, b.space_id, write=True)
    return fetch(ctx, b)


def fetch(ctx: Context, b: m.Mailbox, limit: int = 100) -> FetchOut:
    if b.kind == "m365-mail":
        from . import m365_mail
        return m365_mail.fetch(ctx, b, limit)
    from .auditlog import audit
    stats = FetchOut()
    conn = connect(b)
    try:
        _select(conn, b, readonly=b.read_only)
        validity = _uidvalidity(conn)
        if validity is not None and b.uid_validity not in (None, validity):
            b.last_uid = 0  # the server renumbered the folder; duplicates are caught by Message-ID and hash
        b.uid_validity = validity
        _, found = conn.uid("SEARCH", None, *_criteria(b, since_uid=b.last_uid))
        uids = sorted(int(u) for u in (found[0].split() if found and found[0] else []) if int(u) > b.last_uid)[:limit]
        for uid in uids:
            try:
                _, data = conn.uid("FETCH", str(uid), "(FLAGS BODY.PEEK[])")
                raw, flags = b"", b""
                for part in data:
                    if isinstance(part, tuple):
                        flags, raw = part[0], part[1]
                keywords = [k for k in re.findall(rb"FLAGS \(([^)]*)\)", flags)[0].decode(errors="replace").split()
                            if k.lower() not in SYSTEM_FLAGS and k != b.filed_keyword] if b"FLAGS (" in flags else []
                docs = take_message(ctx, b, raw, stats, uid=uid, validity=validity, keywords=keywords, flagged=b"\\Flagged" in flags)
                if docs is None:
                    stats.duplicate += 1
                    b.last_uid = max(b.last_uid, uid)
                    continue
                if docs and b.mark_filed and not b.read_only:
                    conn.uid("STORE", str(uid), "+FLAGS", f"({keyword_atom(b.filed_keyword)})")
                b.last_uid = max(b.last_uid, uid)
                ctx.session.commit()
            except Exception as exc:  # one broken mail does not stop the run
                ctx.session.rollback()
                b = _box(ctx.session, b.id)
                stats.failed += 1
                stats.errors.append(_give_up(ctx, b, uid, validity, exc))
        _forget_attempts(ctx.session, b)
        b.last_error = stats.errors[-1][:300] if stats.failed else None
    except CommandError as exc:
        b.last_error = str(exc)[:300]
        raise
    finally:
        b.last_run_at = datetime.now(timezone.utc)
        audit(ctx.session, ctx.actor, "mail_fetch", None, {"mailbox": b.name, **stats.model_dump(exclude={"errors"})})
        ctx.session.commit()
        _close(conn)
    return stats


MAX_ATTEMPTS = 3  # runs a mail that fails is tried in; then it is passed over with a note (fable review 6b, 3)


def _attempts_key(b: m.Mailbox) -> str:
    return f"mail_attempts:{b.id}"


def _give_up(ctx: Context, b: m.Mailbox, uid: int, validity: int | None, exc: Exception) -> str:
    """Count a failed attempt at one mail (in a setting, per mailbox). After MAX_ATTEMPTS runs the mail is passed over:
    `last_uid` moves past it, so it is not tried for ever; it stays in the mailbox, and the run's error and the audit
    log say so. The error text for the run."""
    from .auditlog import audit
    row = ctx.session.get(m.Setting, _attempts_key(b))
    seen = dict(row.value) if row is not None and row.value else {}
    key = f"{validity or 0}:{uid}"
    n = int(seen.get(key, 0)) + 1
    if n >= MAX_ATTEMPTS:
        seen.pop(key, None)
        b.last_uid = max(b.last_uid, uid)
        audit(ctx.session, ctx.actor, "mail_failed", None, {"mailbox": b.name, "uid": uid, "attempts": n, "error": str(exc)[:200]})
        text = f"UID {uid}: {exc} – passed over after {n} attempts; the mail stays in the mailbox"
    else:
        seen[key] = n
        text = f"UID {uid}: {exc} (attempt {n} of {MAX_ATTEMPTS})"
    if row is None:
        ctx.session.add(m.Setting(key=_attempts_key(b), value=seen))
    else:
        row.value = seen
    ctx.session.commit()
    return text[:300]


def _forget_attempts(session, b: m.Mailbox) -> None:
    """Drop the counts of mails at or below `last_uid` (stored or passed over since)."""
    row = session.get(m.Setting, _attempts_key(b))
    if row is None or not row.value:
        return
    keep = {k: v for k, v in row.value.items() if int(k.rpartition(":")[2] or 0) > b.last_uid}
    if keep != row.value:
        row.value = keep


def take_message(ctx: Context, b: m.Mailbox, raw: bytes, stats: FetchOut, uid: int = 0, validity: int | None = None,
                 keywords: list[str] | None = None, flagged: bool = False) -> list | None:
    """One mail (RFC 822) into Docs – the same for IMAP and Microsoft 365 mailboxes: its attachments as documents, the
    mail itself too when the mailbox keeps mails or the mail says #mail (else its text is a note on the attachments),
    an original mail forwarded as an attachment as the mail (mailparts.py), all of them linked as one group; the mail-in
    rules (allowed senders, @name/#tag markers, the shared-inbox address, notes for refused attachments), `keywords`
    (IMAP keywords or Outlook categories) as tags, `flagged` as todo. None: already stored (same Message-ID).

    Without attachments and without #mail a mailbox that keeps only attachments stores nothing of a mail, unless it
    was addressed to Docs (a mail-in address of a catch-all mailbox, or an @name that decided): then the mail is kept,
    as the own receiver does."""
    from .filing import add_document
    from .masterdata import _tag_by_name
    from . import inbox, mailparts
    keywords = keywords or []
    msg, problem = mailparts.parse(raw)
    message_id = (msg["Message-ID"] or "").strip()[:300] or None
    if message_id and ctx.session.scalars(select(m.MailRef).where(m.MailRef.message_id == message_id)).first():
        return None
    subject = (msg["Subject"] or "(no subject)").strip()[:250]
    sender = (msg["From"] or "").strip()
    icfg = inbox.settings_of(ctx.session)
    local = next(iter(inbox.addresses_for(icfg, msg)), None)
    planned = inbox.plan(ctx.session, icfg, msg, sender, local)
    route: dict | None = planned
    if planned["how"] == "none" and planned["user_id"] is not None:
        # a plain mailbox, mail from someone's own address without a deciding @name: it stays in the mailbox's space,
        # its #tags count as everywhere (known tags set, other words only suggested)
        route = {**planned, "how": "tags", "space_id": None}
    elif planned["how"] in ("refuse", "none"):
        # catch-all or a plain mailbox: unknown senders and refused markers are filed plainly in the
        # mailbox's own space, the address or the @name decides nothing (never with someone else)
        route = None
    elif planned["how"] == "shared" and planned["route"] == "hold":
        route = {**planned, "how": "kept"}  # a refused @name in a mailbox: it stays in the mailbox's space
    subject = ((route["subject"] if route else inbox.drop_mail_marker(subject) if planned["keep_mail"] else subject) or subject)[:250]
    delivery = mailparts.split(msg, raw, subject, keep=b.store_mail or planned["keep_mail"], problem=problem)
    dropped = list(delivery.dropped)

    def add(f: mailparts.File, title: str | None):
        try:
            return add_document(ctx.session, f.data, f.name, f.content_type, ctx.actor, source="mail", title=title, space_id=b.space_id,
                                quiet=True)  # workflows run below, once mailbox, tags and route are set
        except CommandError as exc:
            if exc.status != 409:  # already stored: nothing lost
                dropped.append(f"{f.name}: {exc}")
                stats.errors.append(f"{subject}: {exc}"[:300])
            return None
    mailparts.store(delivery, add)
    if not delivery.docs and (dropped or planned["how"] in ("marker", "address", "shared")):
        # nothing stored: keep the mail itself so the text and the note are not lost; or it was meant for Docs
        mailparts.keep_incoming(delivery, raw, subject, add)
    if dropped:
        stats.failed += 1  # W7: refused or quarantined attachments count as errors (last_error shows them)
    docs = delivery.docs
    kept = any(part == "mail" and not g.original for _, part, g in docs)
    inbox.note_mail([d for d, _, _ in docs], msg, dropped, with_text=not kept, text=planned["text"])
    for d, _, _ in docs:
        if (why := inbox.marker_note(planned, inbox.note_lang(ctx.session, d.space_id, planned.get("user_id")))) is not None:
            d.note = "\n\n".join(x for x in [d.note, why] if x)
    for d, part, g in docs:
        if route:
            if route["how"] in ("marker", "shared", "address") and route["space_id"] and d.space_id != route["space_id"]:
                from . import routing
                routing.place(ctx.session, d, route["space_id"], route["recipient"], letter=route["how"] == "shared")
            inbox.apply(ctx.session, d, {**route, "space_id": None})
            if local:
                d.fields = {**(d.fields or {}), "mail_to": local}
        ctx.session.add(m.MailRef(document_id=d.id, mailbox_id=b.id, uid=uid, uid_validity=validity, message_id=message_id, part=part))
        d.fields = {**(d.fields or {}), **mailparts.fields(g, part, sender, subject)}
        if b.sync_tags:
            wanted = [_tag_by_name(ctx.session, k, group="Mail") for k in keywords]
            if flagged:
                wanted.append(_tag_by_name(ctx.session, "todo", create=False))
            have = {t.id for t in d.tags}
            for t in wanted:
                if t is not None and t.id not in have:
                    ctx.session.add(m.DocumentTag(document_id=d.id, tag_id=t.id, source="mail"))
                    have.add(t.id)
            ctx.session.flush()
            ctx.session.expire(d, ["tags"])
    if route:
        inbox.apply_given(ctx, [d for d, _, _ in docs], route)  # #Name=Wert: correspondent, type, custom fields
    mailparts.link(ctx.session, delivery)
    if b.tags:  # the mailbox's own tags (owner 2026-12-16: "gesendet vs. posteingang"); set directly: they are not
        # written back to the mail on the server (no IMAP keyword, no flag for "todo"), unlike a person's tagging
        from . import objects, search
        from .masterdata import _tag_by_name
        for d, _, _ in docs:
            have = {t.id for t in d.tags}
            for name in b.tags:
                t = _tag_by_name(ctx.session, name)
                if t is not None and t.id not in have:
                    ctx.session.add(m.DocumentTag(document_id=d.id, tag_id=t.id, source="rule"))
                    have.add(t.id)
            ctx.session.flush()
            ctx.session.expire(d, ["tags"])
            objects.sync_document(ctx.session, d)
            search.index(ctx.session, d)
    from . import workflows
    for d, _, _ in docs:  # "added" sees the mailbox (condition "mailbox"), its tags and the routed space
        workflows.fire(Context(ctx.session, ctx.actor, "ui"), "added", d)
    stats.documents += len(docs)
    stats.new += 1
    return [(d, part) for d, part, _ in docs]


def push_tags(session, doc: m.Document, added: list[str], removed: list[str]) -> list[str]:
    """Write tag changes back to the mail on the server (best effort). Returns notes."""
    from . import applink
    notes: list[str] = []
    refs = list(session.scalars(select(m.MailRef).where(m.MailRef.document_id == doc.id)))
    if not refs or applink.erp_attached(session):  # with the ERP, mail is the ERP's
        return notes
    for ref in refs:
        b = session.get(m.Mailbox, ref.mailbox_id)
        if b is None or b.kind == "m365-mail" or b.read_only or not b.sync_tags:  # Outlook: categories are read only
            continue
        plus = [keyword_atom(n) for n in added if n.lower() not in ("todo", "done")]
        minus = [keyword_atom(n) for n in removed if n.lower() not in ("todo", "done")]
        if "todo" in [n.lower() for n in added]:
            plus.append("\\Flagged")
        if "done" in [n.lower() for n in added] or "todo" in [n.lower() for n in removed]:
            minus.append("\\Flagged")
        if not plus and not minus:
            continue
        try:
            conn = connect(b)
            try:
                _select(conn, b, readonly=False)
                if ref.uid_validity is not None and _uidvalidity(conn) not in (None, ref.uid_validity):
                    notes.append(f"{b.name}: folder was renumbered, tags not written.")
                    continue
                if plus:
                    conn.uid("STORE", str(ref.uid), "+FLAGS", f"({' '.join(plus)})")
                if minus:
                    conn.uid("STORE", str(ref.uid), "-FLAGS", f"({' '.join(minus)})")
            finally:
                _close(conn)
        except CommandError as exc:
            notes.append(f"{b.name}: {exc}")
    return notes


def due_boxes(session) -> list[m.Mailbox]:
    from .schedule import interval_due
    from . import m365_mail
    return [b for b in session.scalars(select(m.Mailbox).where(m.Mailbox.enabled.is_(True))) if interval_due(b.last_run_at, b.interval_min)
            and (b.kind != "m365-mail" or m365_mail.due(b))]
