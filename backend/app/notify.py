"""Notification channels for reminders: mail, push to the phone (Web Push of the PWA), phone calendar (ICS feed),
Telegram, WhatsApp, ntfy and a generic webhook (Home Assistant, n8n, Signal gateways ...).

Every person keeps their own channels. A reminder goes to the people who may write in the document's space.
Chat channels run over external servers (Telegram, Meta), so they send a short text by default: workflow name, count
and a link, no title, amount or correspondent ("minimal"). A person can switch that off per channel.

Web Push is done here without extra packages: VAPID (RFC 8292) and aes128gcm encryption (RFC 8291) with `cryptography`.
"""
import base64
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import JSON, Boolean, ForeignKey, String, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .db import Base

log = logging.getLogger("docs.notify")
KINDS = ("mail", "push", "telegram", "whatsapp", "ntfy", "webhook")
EXTERNAL = ("telegram", "whatsapp", "ntfy", "webhook")


class Channel(Base):
    __tablename__ = "notify_channel"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(12))
    name: Mapped[str] = mapped_column(String(120), default="")
    config: Mapped[dict] = mapped_column(JSON, default=dict)  # mail: address; push: subscription; telegram: chat_id; ...
    minimal: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


@dataclass
class Note:
    subject: str  # workflow name, always sent
    lines: list[str] = field(default_factory=list)  # document titles, amounts: only to channels that are not minimal
    url: str = ""
    buttons: list[tuple[str, str]] = field(default_factory=list)  # (label, link)
    count: int = 1


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def base_url() -> str:
    return _env("DOCS_PUBLIC_URL", "http://127.0.0.1:8090").rstrip("/")


# --- who gets it ------------------------------------------------------------------------------------------------

def recipients(session, space_id: str | None) -> list[str]:
    from .auth import Membership, Space, User
    sp = session.get(Space, space_id) if space_id else None
    ids = {sp.owner_id} if sp is not None and sp.owner_id else set()
    ids |= {x.user_id for x in session.scalars(select(Membership).where(Membership.space_id == space_id, Membership.access == "write"))}
    if not ids:
        admin = session.scalars(select(User).where(User.is_admin.is_(True)).order_by(User.created_at)).first()
        ids = {admin.id} if admin else set()
    return sorted(i for i in ids if i)


def send(session, user_ids: list[str], note: Note, only: list[str] | None = None) -> list[str]:
    """Send to every enabled channel of these people (optionally only some kinds). Returns short notes for the audit log."""
    out = []
    for ch in session.scalars(select(Channel).where(Channel.user_id.in_(user_ids), Channel.enabled.is_(True))):
        if only and ch.kind not in only:
            continue
        try:
            SENDERS[ch.kind](ch, note)
            out.append(f"{ch.kind}: ok")
        except Exception as exc:  # noqa: BLE001  one broken channel does not stop the others
            log.warning("channel %s %s: %s", ch.kind, ch.id, exc)
            out.append(f"{ch.kind}: {exc}")
    if not out and _env("DOCS_NOTIFY_EMAIL") and _env("DOCS_SMTP_HOST") and (not only or "mail" in only):
        _mail(Channel(kind="mail", config={"address": _env("DOCS_NOTIFY_EMAIL")}, minimal=False), note)  # fallback from .env
        out.append("mail: ok")
    return out


def _text(ch: Channel, note: Note, links: bool = True) -> str:
    parts = [note.subject if note.count == 1 else f"{note.subject} ({note.count})"]
    if not ch.minimal:
        parts += note.lines
    if links and note.url:
        parts.append(note.url)
    if links and note.buttons:
        parts += [f"{label}: {url}" for label, url in note.buttons]
    return "\n".join(parts)


# --- senders --------------------------------------------------------------------------------------------------------

def _mail(ch: Channel, note: Note) -> None:
    from .workflows import send_mail
    send_mail(ch.config["address"], f"Docs: {note.subject}", _text(ch, note) +
              ("\n\nDie Knopf-Links zeigen erst eine Bestätigungsseite und gelten 30 Tage." if note.buttons else ""))


def _telegram(ch: Channel, note: Note) -> None:
    token = _env("DOCS_TELEGRAM_TOKEN")
    if not token:
        raise CommandError("DOCS_TELEGRAM_TOKEN is not set.")
    kb = [[{"text": label, "url": url}] for label, url in note.buttons] + ([[{"text": "Öffnen", "url": note.url}]] if note.url else [])
    body = {"chat_id": ch.config["chat_id"], "text": _text(ch, note, links=False), "disable_web_page_preview": True}
    if kb and note.url.startswith("https://"):  # Telegram only takes https buttons
        body["reply_markup"] = {"inline_keyboard": kb}
    else:
        body["text"] = _text(ch, note)
    httpx.post(f"https://api.telegram.org/bot{token}/sendMessage", json=body, timeout=20).raise_for_status()


def _whatsapp(ch: Channel, note: Note) -> None:
    """WhatsApp Business Cloud API. Free text reaches the person only within 24 h after their last message;
    otherwise a template approved by Meta is needed (config: template, language)."""
    token, phone_id = _env("DOCS_WHATSAPP_TOKEN"), _env("DOCS_WHATSAPP_PHONE_ID")
    if not (token and phone_id):
        raise CommandError("DOCS_WHATSAPP_TOKEN and DOCS_WHATSAPP_PHONE_ID are not set.")
    to = ch.config["phone"].lstrip("+").replace(" ", "")
    if ch.config.get("template"):
        body = {"messaging_product": "whatsapp", "to": to, "type": "template",
                "template": {"name": ch.config["template"], "language": {"code": ch.config.get("language", "de")},
                             "components": [{"type": "body", "parameters": [{"type": "text", "text": _text(ch, note)[:900]}]}]}}
    else:
        body = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": _text(ch, note)[:4000]}}
    httpx.post(f"https://graph.facebook.com/v21.0/{phone_id}/messages", json=body, timeout=20,
               headers={"Authorization": f"Bearer {token}"}).raise_for_status()


def _ntfy(ch: Channel, note: Note) -> None:
    """ntfy (self-hosted or ntfy.sh): app on the phone, buttons as view actions."""
    headers = {"Title": f"Docs: {note.subject}".encode().decode("latin-1", "replace"), "Tags": "page_facing_up"}
    if note.url:
        headers["Click"] = note.url
    if note.buttons:
        headers["Actions"] = "; ".join(f"view, {label.replace(',', ' ')}, {url}" for label, url in note.buttons[:3])
    if ch.config.get("token"):
        headers["Authorization"] = f"Bearer {ch.config['token']}"
    _check_target(ch)
    _pinned_post(ch, content=_text(ch, note, links=False).encode(), headers=headers)


def _webhook(ch: Channel, note: Note) -> None:
    body = {"subject": note.subject, "count": note.count, "url": note.url, "buttons": [{"label": a, "url": b} for a, b in note.buttons],
            "lines": [] if ch.minimal else note.lines, "text": _text(ch, note)}
    _check_target(ch)
    _pinned_post(ch, json=body)


def _pinned_post(ch: Channel, **kw) -> None:
    """POST to the checked address only (S14: the name is not looked up a second time between check and request)."""
    from sqlalchemy.orm import object_session
    from .net import request
    request("POST", ch.config["url"], object_session(ch), timeout=20, **kw).raise_for_status()


def _check_target(ch: Channel) -> None:
    """Webhook and ntfy addresses: no internal hosts unless an administrator allowed them (S14); checked again at
    sending time, because a name can point somewhere else later."""
    from sqlalchemy.orm import object_session
    from .net import check_url
    check_url(ch.config.get("url", ""), object_session(ch))


# --- Web Push (RFC 8291 + RFC 8292) -----------------------------------------------------------------------------

def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _vapid_key() -> ec.EllipticCurvePrivateKey:
    path = settings.data_dir / "vapid.pem"
    if not path.exists():
        new = ec.generate_private_key(ec.SECP256R1())
        path.write_bytes(new.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        path.chmod(0o600)
    key = serialization.load_pem_private_key(path.read_bytes(), None)
    if not isinstance(key, ec.EllipticCurvePrivateKey):
        raise RuntimeError(f"{path} does not hold an EC key; remove it and Docs makes a new one")
    return key


def _raw_public(key) -> bytes:
    return key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def vapid_public() -> str:
    return _b64(_raw_public(_vapid_key()))


def _vapid_header(endpoint: str) -> str:
    aud = "/".join(endpoint.split("/")[:3])
    head = _b64(json.dumps({"typ": "JWT", "alg": "ES256"}).encode())
    body = _b64(json.dumps({"aud": aud, "exp": int(time.time()) + 12 * 3600, "sub": _env("DOCS_VAPID_SUBJECT") or base_url()}).encode())
    key = _vapid_key()
    r, s_ = decode_dss_signature(key.sign(f"{head}.{body}".encode(), ec.ECDSA(hashes.SHA256())))
    jwt = f"{head}.{body}.{_b64(r.to_bytes(32, 'big') + s_.to_bytes(32, 'big'))}"
    return f"vapid t={jwt}, k={vapid_public()}"


def encrypt(payload: bytes, p256dh: str, auth: str, salt: bytes | None = None, server_key=None) -> bytes:
    """aes128gcm content encoding for one push message (RFC 8291 section 3.4)."""
    ua_public = _unb64(p256dh)
    server_key = server_key or ec.generate_private_key(ec.SECP256R1())
    as_public = _raw_public(server_key)
    shared = server_key.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_public))
    salt = salt or os.urandom(16)
    ikm = HKDF(hashes.SHA256(), 32, _unb64(auth), b"WebPush: info\x00" + ua_public + as_public).derive(shared)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\x00").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\x00").derive(ikm)
    return salt + (4096).to_bytes(4, "big") + bytes([len(as_public)]) + as_public + AESGCM(cek).encrypt(nonce, payload + b"\x02", None)


def _push(ch: Channel, note: Note) -> None:
    sub = ch.config["subscription"]
    data = {"title": f"Docs: {note.subject}", "body": _text(ch, note, links=False), "url": note.url,
            "actions": [{"action": url, "title": label} for label, url in note.buttons[:2]]}
    body = encrypt(json.dumps(data).encode(), sub["keys"]["p256dh"], sub["keys"]["auth"])
    r = httpx.post(sub["endpoint"], content=body, timeout=20, headers={
        "TTL": "86400", "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "Urgency": "normal",
        "Authorization": _vapid_header(sub["endpoint"])})
    if r.status_code in (404, 410):
        ch.enabled = False  # the browser dropped the subscription
    r.raise_for_status()


SENDERS = {"mail": _mail, "push": _push, "telegram": _telegram, "whatsapp": _whatsapp, "ntfy": _ntfy, "webhook": _webhook}


# --- phone calendar: ICS feed ---------------------------------------------------------------------------------------

FEED_DAYS = 365


def _feed_state(session, user_id: str) -> dict:
    row = session.get(m.Setting, f"calendar:{user_id}")
    return dict(row.value) if row is not None and row.value else {}


def feed_token(session, user_id: str, renew: bool = False) -> str:
    """The calendar link's key: signed, valid for a year from when it was made, renewable (the old one stops working)."""
    from .tokens import sign
    state = _feed_state(session, user_id)
    if renew or not state:
        state = {"v": int(state.get("v", 0)) + 1, "at": int(time.time())}
        row = session.get(m.Setting, f"calendar:{user_id}")
        if row is None:
            session.add(m.Setting(key=f"calendar:{user_id}", value=state))
        else:
            row.value = state
        session.flush()
    return sign("calendar", user_id, str(state["v"]), expires_at=int(state["at"]) + FEED_DAYS * 86400)


def read_feed_token(session, token: str) -> str | None:
    from .tokens import verify
    parts = verify("calendar", token, 2)
    if parts is None:
        return None
    uid, version = parts
    return uid if str(_feed_state(session, uid).get("v")) == version else None


REMIND_DAYS = 28  # the calendar link's end is announced this long before


def feed_fetched(session, user_id: str) -> None:
    """The phone fetched the calendar: noted once a day, so only links in use are announced before they end."""
    row = session.get(m.Setting, f"calendar:{user_id}")
    today = datetime.now(timezone.utc).date().isoformat()
    if row is not None and row.value and row.value.get("seen") != today:
        row.value = {**row.value, "seen": today}
        session.commit()


def calendar_reminders(session) -> int:
    """Some weeks before a calendar link ends: tell its person (their reminder channels) to fetch a new one, once per
    link and only if the phone fetched it in the last two months (Niedrig: the link ended silently after a year)."""
    now_ts = int(time.time())
    n = 0
    for row in session.scalars(select(m.Setting).where(m.Setting.key.like("calendar:%"))):
        st = dict(row.value or {})
        if not st.get("at") or not st.get("seen") or st.get("reminded") == st.get("v"):
            continue
        ends = int(st["at"]) + FEED_DAYS * 86400
        seen = datetime.fromisoformat(str(st["seen"])).replace(tzinfo=timezone.utc).timestamp()
        if not (now_ts < ends <= now_ts + REMIND_DAYS * 86400) or now_ts - seen > 60 * 86400:
            continue
        uid = row.key.split(":", 1)[1]
        row.value = {**st, "reminded": st.get("v")}
        session.commit()  # recorded before sending: never twice
        day = datetime.fromtimestamp(ends, timezone.utc)
        send(session, [uid], Note(subject="Kalender-Link läuft ab",
                                  lines=[f"Der Kalender-Link für die Fristen gilt bis {day:%d.%m.%Y}. Unter Einstellungen › Erinnerungen "
                                         "einen neuen erzeugen und im Kalender neu abonnieren."],
                                  url=f"{base_url()}/settings/reminders"))
        n += 1
    return n


def _ics_escape(t: str) -> str:
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def calendar(session, user_id: str, alarm_days: int = 3) -> str:
    """All open documents with a due date the person can read: one all-day event per document, with an alarm.
    Open = tagged todo or unpaid. Subscribed in the phone calendar (webcal://); the phone fetches it, Docs sends nothing."""
    from .auth import readable
    spaces = readable(session, user_id)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Werkbank//Docs//DE", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Docs Fristen",
             "REFRESH-INTERVAL;VALUE=DURATION:PT6H"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    q = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.due_date.is_not(None), m.Document.space_id.in_(spaces))
    for d in session.scalars(q):
        if not {t.name.lower() for t in d.tags} & {"todo", "unpaid"}:
            continue
        amount = f" · {float(d.amount):.2f} {d.currency or 'EUR'}".replace(".", ",") if d.amount is not None else ""
        lines += ["BEGIN:VEVENT", f"UID:{d.id}@docs", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{d.due_date:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{d.due_date + timedelta(days=1):%Y%m%d}", f"SUMMARY:{_ics_escape('Fällig: ' + d.title + amount)}",
                  f"URL:{base_url()}/documents/{d.id}", f"DESCRIPTION:{_ics_escape(base_url() + '/documents/' + d.id)}",
                  "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_escape(d.title)}", f"TRIGGER:-P{alarm_days}D", "END:VALARM",
                  "END:VEVENT"]
    from .contracts import Contract
    for c in session.scalars(select(Contract).where(Contract.space_id.in_(spaces))):
        for what, when in (("Kündigungsfrist", c.notice_until), ("Vertragsende", c.end)):
            if when:
                lines += ["BEGIN:VEVENT", f"UID:{c.id}-{what}@docs", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{when:%Y%m%d}",
                          f"DTEND;VALUE=DATE:{when + timedelta(days=1):%Y%m%d}", f"SUMMARY:{_ics_escape(what + ': ' + c.name)}",
                          "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_escape(c.name)}", "TRIGGER:-P14D", "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"


def _fold(line: str) -> str:
    b, out = line.encode(), []
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80:  # do not split a UTF-8 character
            cut -= 1
        out.append(b[:cut].decode())
        b = b" " + b[cut:]
    out.append(b.decode())
    return "\r\n".join(out)


# --- commands -------------------------------------------------------------------------------------------------------

class ChannelIn(s.BaseModel):
    id: str | None = None
    kind: str = s.Field(description="mail | push | telegram | whatsapp | ntfy | webhook")
    name: str = ""
    config: dict = s.Field({}, description='mail: {"address"}; push: {"subscription"}; telegram: {"chat_id"}; whatsapp: {"phone", "template"?}; ntfy: {"url", "token"?}; webhook: {"url"}')
    minimal: bool = s.Field(True, description="Send only workflow name, count and link (no titles, amounts, correspondents)")
    enabled: bool = True


class ChannelOut(ChannelIn):
    id: str
    external: bool


class ChannelList(s.BaseModel):
    items: list[ChannelOut]
    calendar_url: str = s.Field(description="ICS feed with due dates for the phone calendar (subscribe as webcal://)")
    vapid_public_key: str
    available: list[str] = s.Field(description="Kinds this server can send now (tokens set)")
    calendar_expires: str | None = s.Field(None, description="Day the calendar link stops working (renew it before)")


def _user(ctx: Context) -> str:
    from .auth import seed
    return ctx.user_id or seed(ctx.session).id


def _ch_out(c: Channel) -> ChannelOut:
    cfg = {k: ("…" if k in ("token",) else v) for k, v in (c.config or {}).items() if k != "subscription"}
    if c.kind == "push":
        cfg["endpoint_host"] = (c.config.get("subscription", {}).get("endpoint", "").split("/") + ["", "", ""])[2]
    return ChannelOut(id=c.id, kind=c.kind, name=c.name, config=cfg, minimal=c.minimal, enabled=c.enabled, external=c.kind in EXTERNAL)


def available() -> list[str]:
    return [k for k, ok in {"mail": bool(_env("DOCS_SMTP_HOST")), "push": True, "telegram": bool(_env("DOCS_TELEGRAM_TOKEN")),
                            "whatsapp": bool(_env("DOCS_WHATSAPP_TOKEN") and _env("DOCS_WHATSAPP_PHONE_ID")),
                            "ntfy": True, "webhook": True}.items() if ok]


@command("notify.channels", "My reminder channels, calendar feed address and push key", input=s.Empty, output=ChannelList,
         method="GET", path="/notify/channels")
def list_channels(ctx: Context, p: s.Empty) -> ChannelList:
    uid = _user(ctx)
    items = [_ch_out(c) for c in ctx.session.scalars(select(Channel).where(Channel.user_id == uid).order_by(Channel.kind, Channel.name))]
    return ChannelList(items=items, calendar_url=f"{base_url()}/calendar/{feed_token(ctx.session, uid)}.ics", vapid_public_key=vapid_public(),
                       available=available(), calendar_expires=_feed_expiry(ctx.session, uid))


def _feed_expiry(session, uid: str) -> str | None:
    st = _feed_state(session, uid)
    return datetime.fromtimestamp(int(st["at"]) + FEED_DAYS * 86400, timezone.utc).date().isoformat() if st else None


@command("notify.calendar_renew", "A new calendar link (the old one stops working; each link is valid for a year)", input=s.Empty,
         output=ChannelList, method="POST", path="/notify/calendar/renew", kind="write", people_only=True)
def renew_calendar(ctx: Context, p: s.Empty) -> ChannelList:
    feed_token(ctx.session, _user(ctx), renew=True)
    return list_channels(ctx, s.Empty())


@command("notify.save_channel", "Add or change one of my reminder channels (agents: proposal only)", input=ChannelIn, output=ChannelOut,
         method="POST", path="/notify/channels", kind="propose")
def save_channel(ctx: Context, p: ChannelIn) -> ChannelOut:
    if p.kind not in KINDS:
        raise CommandError(f"kind: {', '.join(KINDS)}")
    need = {"mail": "address", "push": "subscription", "telegram": "chat_id", "whatsapp": "phone", "ntfy": "url", "webhook": "url"}[p.kind]
    uid = _user(ctx)
    c = ctx.session.get(Channel, p.id) if p.id else None
    if p.id and (c is None or c.user_id != uid):
        raise CommandError("Channel not found.", 404)
    c = c or Channel(user_id=uid, kind=p.kind)
    cfg = {**(c.config or {}), **{k: v for k, v in p.config.items() if v != "…"}}
    if not cfg.get(need):
        raise CommandError(f"config.{need} is missing.")
    for k in ("url",):
        if cfg.get(k) and not str(cfg[k]).startswith(("https://", "http://")):
            raise CommandError("url must start with https://")
        if cfg.get(k) and p.kind in ("ntfy", "webhook"):
            from .net import check_url
            check_url(str(cfg[k]), ctx.session)
    c.kind, c.name, c.config, c.enabled = p.kind, p.name or p.kind, cfg, p.enabled
    c.minimal = p.minimal if p.kind in EXTERNAL else False
    ctx.session.add(c)
    ctx.session.flush()
    return _ch_out(c)


@command("notify.delete_channel", "Remove one of my reminder channels", input=s.IdIn, output=s.Ok, method="DELETE",
         path="/notify/channels/{id}", kind="write")
def delete_channel(ctx: Context, p: s.IdIn) -> s.Ok:
    c = ctx.session.get(Channel, p.id)
    if c is None or c.user_id != _user(ctx):
        raise CommandError("Channel not found.", 404)
    ctx.session.delete(c)
    return s.Ok()


class TestOut(s.BaseModel):
    notes: list[str]


@command("notify.test", "Send a test reminder to one of my channels", input=s.IdIn, output=TestOut, method="POST",
         path="/notify/channels/{id}/test", kind="write")
def test_channel(ctx: Context, p: s.IdIn) -> TestOut:
    c = ctx.session.get(Channel, p.id)
    if c is None or c.user_id != _user(ctx):
        raise CommandError("Channel not found.", 404)
    try:
        SENDERS[c.kind](c, Note(subject="Test", lines=["So sehen Erinnerungen aus."], url=base_url()))
        return TestOut(notes=["ok"])
    except Exception as exc:  # noqa: BLE001
        return TestOut(notes=[str(exc)])
