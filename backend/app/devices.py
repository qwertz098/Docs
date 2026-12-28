"""Connected desktop apps (the Tauri app in desktop/, decision of 2026-12-11: watched folder, "Send to", scanner).

A desktop app uploads files without a person at the keyboard, so it cannot use the browser's sign-in (a cookie that
expires, or the sign-in service in front with its second factor). Instead it holds a device token:

- Pairing (like the OAuth device flow, but without any unauthenticated row): the app makes a random secret and opens
  Docs at /settings?device_key=<SHA-256 of the secret>&device_name=<name>. The signed-in person confirms there
  (command `device.approve`, people only); the app shows the first eight characters of the key, the page shows the
  same, so a link sent by someone else is noticed. The app then fetches its token once with the secret
  (POST /api/v1/device/claim); an approval not fetched within 10 minutes lapses.
- Rights: a device token reaches only the device routes (`DEVICE_PATHS`): who it belongs to, upload into the person's
  own personal space (a changed file as a new version of the document the app made from it), and which checksums Docs
  holds among the documents the person can see (device.has_files: ids only, never content). No searching, no other
  space, no MCP. It is refused everywhere else.
- Reading (the archive as a drive, drive.py, decision of 2026-12-28): only when the person grants it for this device
  (`device.allow_read`, Settings › Desktop app; off by default, revocable on its own, logged). Then the token also
  reaches the drive routes (`READ_PATHS`): the folders and files of what the person may read, never more.
- Revocable: the person removes it under Settings (`device.revoke`), an administrator removes any person's device
  (`device.admin_list`, `device.admin_remove`), the app ends its own token when its profile is removed or connected
  again (POST /api/v1/device/disconnect); "sign out everywhere", a password reset and switching the person off end it
  too. Only the SHA-256 of the token is stored.
- Expiry (fourth review): a token not used for TOKEN_DAYS (one year) ends; every use renews it.
With DOCS_AUTH=none (one person, no sign-in) the app needs no token: the device routes answer without one."""
import hashlib
import re
import secrets
from datetime import datetime, timedelta

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, String, delete, func, select
from sqlalchemy.orm import Mapped, mapped_column

from . import auditlog
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base
from .models import _uuid, now

PREFIX = "dsk_"
TOKEN_RE = re.compile(r"dsk_[A-Za-z0-9_-]{43}")
KEY_RE = re.compile(r"[0-9a-f]{64}")
SECRET_RE = re.compile(r"[A-Za-z0-9_-]{43,128}")
PAIR_SECONDS = 10 * 60
MAX_DEVICES = 20
TOKEN_DAYS = 365  # a device token ends after a year without use; every use renews it
# The only routes a device token may use (exact paths; everything else answers 403 device_scope).
DEVICE_PATHS = frozenset({"/api/v1/device/me", "/api/v1/device/upload", "/api/v1/device/has-files", "/api/v1/device/disconnect"})
# The drive (drive.py): only with the read scope the person granted for this device.
READ_PATHS = frozenset({"/api/v1/device/drive", "/api/v1/device/drive/change"})
READ_FILES = re.compile(r"/api/v1/device/drive/files/[A-Za-z0-9-]{1,36}")
READ_REFUSED = "This desktop app may not read your archive: allow it in Docs (Settings › Desktop app › Archive as a drive)."


def read_path(path: str) -> bool:
    """A route that needs the read scope (the drive)."""
    return path in READ_PATHS or READ_FILES.fullmatch(path) is not None


class Device(Base):
    """A connected desktop app. `pair_key`: SHA-256 (hex) of the app's pairing secret until the token is fetched;
    `token_hash`: SHA-256 (hex) of the token afterwards."""
    __tablename__ = "device"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    pair_key: Mapped[str | None] = mapped_column(String(64), unique=True)
    pair_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The person allowed this device to read their archive (the drive) at this moment; None: not allowed (the default)
    read_granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def code_of(key: str) -> str:
    """The check code both sides show: the first eight characters of the key, as XXXX-XXXX."""
    return f"{key[:4]}-{key[4:8]}".upper()


def is_device_token(token: str | None) -> bool:
    return bool(token) and token.startswith(PREFIX)  # type: ignore[union-attr]


def find(session, token: str | None) -> Device | None:
    """The device of a token (None for anything malformed, unknown or revoked); notes when it was last used."""
    from .auth import _aware
    if not token or not token.isascii() or not TOKEN_RE.fullmatch(token):
        return None
    d = session.scalars(select(Device).where(Device.token_hash == _sha(token))).first()
    if d is None:
        return None
    if expired(d):
        session.delete(d)
        session.flush()
        return None
    if d.last_used_at is None or _aware(d.last_used_at) < now() - timedelta(minutes=5):
        d.last_used_at = now()
        session.flush()
    return d


def expires_at(d: Device) -> datetime | None:
    """When the token ends unless it is used before (None while the approval waits)."""
    from .auth import _aware
    if d.token_hash is None:
        return None
    last = _aware(d.last_used_at or d.created_at)
    return last + timedelta(days=TOKEN_DAYS) if last is not None else None


def expired(d: Device) -> bool:
    end = expires_at(d)
    return end is not None and end < now()


def claim(session, secret: str) -> tuple[Device, str] | None:
    """Hands out the token of an approved pairing exactly once (None: unknown, not yet approved or lapsed)."""
    from .auth import _aware
    if not secret or not secret.isascii() or not SECRET_RE.fullmatch(secret):
        return None
    d = session.scalars(select(Device).where(Device.pair_key == _sha(secret))).first()
    if d is None or d.pair_until is None or _aware(d.pair_until) < now():
        return None
    token = PREFIX + secrets.token_urlsafe(32)
    d.token_hash, d.pair_key, d.pair_until, d.last_used_at = _sha(token), None, None, now()
    session.flush()
    return d, token


def revoke_all(session, user_id: str) -> int:
    return session.execute(delete(Device).where(Device.user_id == user_id)).rowcount or 0


def purge(session) -> None:
    """Approvals the app never fetched."""
    session.execute(delete(Device).where(Device.token_hash.is_(None), Device.pair_until < now()))


# --- commands -----------------------------------------------------------------------------------------------------

class DeviceOut(BaseModel):
    id: str
    name: str
    connected: bool = Field(description="False while the approval waits for the app to fetch its token")
    code: str | None = Field(None, description="Check code of a waiting approval")
    created_at: datetime
    last_used_at: datetime | None = None
    expires_at: datetime | None = Field(None, description="The token ends then unless the app uses it before (every use renews it)")
    read: bool = Field(False, description="The person allowed it to read their archive (archive as a drive)")
    read_since: datetime | None = None
    login: str | None = Field(None, description="Whose device (administrators' list only)")
    person: str | None = Field(None, description="Name of that person (administrators' list only)")


class DeviceList(BaseModel):
    items: list[DeviceOut]


class DeviceApproveIn(BaseModel):
    key: str = Field(description="SHA-256 (64 hex characters) of the pairing secret the desktop app made")
    name: str = Field(min_length=1, max_length=80, description="Name of the computer, as the app sent it")


class DeviceIdIn(BaseModel):
    id: str


class DeviceReadIn(BaseModel):
    id: str
    read: bool = Field(description="True: the device may read what you may read (archive as a drive); False: uploads only again")


def _out(d: Device, user=None) -> DeviceOut:
    return DeviceOut(id=d.id, name=d.name, connected=d.token_hash is not None, code=code_of(d.pair_key) if d.pair_key else None,
                     created_at=d.created_at, last_used_at=d.last_used_at, expires_at=expires_at(d),
                     read=d.read_granted_at is not None, read_since=d.read_granted_at,
                     login=user.login if user is not None else None, person=user.name if user is not None else None)


def purge_expired(session) -> None:
    """Tokens a year without use: gone (also from the lists)."""
    for d in session.scalars(select(Device).where(Device.token_hash.is_not(None))).all():
        if expired(d):
            session.delete(d)
    session.flush()


def _person(ctx: Context) -> str:
    if ctx.user_id is None:
        raise CommandError("Only a person can connect a desktop app.", 403, code="people_only")
    if ctx.how == "device":
        raise CommandError("A desktop app cannot manage devices.", 403, code="device_scope")
    return ctx.user_id


@command("device.list", "Your connected desktop apps", input=s.Empty, output=DeviceList, method="GET", path="/devices",
         tag="device", people_only=True)
def list_devices(ctx: Context, p: s.Empty) -> DeviceList:
    uid = _person(ctx)
    purge_expired(ctx.session)
    rows = ctx.session.scalars(select(Device).where(Device.user_id == uid).order_by(Device.created_at)).all()
    return DeviceList(items=[_out(d) for d in rows])


@command("device.approve", "Connect a desktop app: it may then put files into your personal space (nothing else)",
         input=DeviceApproveIn, output=DeviceOut, method="POST", path="/devices", kind="write", tag="device", people_only=True)
def approve(ctx: Context, p: DeviceApproveIn) -> DeviceOut:
    uid = _person(ctx)
    key = p.key.strip().lower()
    if not KEY_RE.fullmatch(key):
        raise CommandError("This connection link is not valid.", 400, code="bad_device_key")
    purge(ctx.session)
    if ctx.session.scalars(select(Device).where(Device.pair_key == key)).first() is not None:
        raise CommandError("This desktop app is already waiting for its connection.", 409, code="device_pending")
    count = ctx.session.scalar(select(func.count()).select_from(Device).where(Device.user_id == uid)) or 0
    if count >= MAX_DEVICES:
        raise CommandError("Too many connected desktop apps: remove one first.", 409, code="too_many_devices")
    name = re.sub(r"[\x00-\x1f\x7f]", "", p.name).strip()[:80] or "Desktop"
    d = Device(user_id=uid, name=name, pair_key=key, pair_until=now() + timedelta(seconds=PAIR_SECONDS))
    ctx.session.add(d)
    ctx.session.flush()
    auditlog.audit(ctx.session, ctx.actor, "device_approve", None, {"device": d.id, "name": name})
    return _out(d)


@command("device.revoke", "Disconnect one of your desktop apps (its token stops working at once)", input=DeviceIdIn,
         output=s.Ok, method="DELETE", path="/devices/{id}", kind="write", tag="device", people_only=True)
def revoke(ctx: Context, p: DeviceIdIn) -> s.Ok:
    uid = _person(ctx)
    d = ctx.session.get(Device, p.id)
    if d is None or d.user_id != uid:
        raise CommandError("Device not found.", 404, code="not_found")
    ctx.session.delete(d)
    auditlog.audit(ctx.session, ctx.actor, "device_revoke", None, {"device": d.id, "name": d.name})
    return s.Ok()


@command("device.allow_read", "Allow one of your desktop apps to read your archive (archive as a drive: only what you may read), "
         "or take it back (uploads stay)", input=DeviceReadIn, output=DeviceOut, method="PUT", path="/devices/{id}/read", kind="write",
         tag="device", people_only=True)
def allow_read(ctx: Context, p: DeviceReadIn) -> DeviceOut:
    uid = _person(ctx)
    d = ctx.session.get(Device, p.id)
    if d is None or d.user_id != uid:
        raise CommandError("Device not found.", 404, code="not_found")
    if p.read != (d.read_granted_at is not None):
        d.read_granted_at = now() if p.read else None
        ctx.session.flush()
        auditlog.audit(ctx.session, ctx.actor, "device_read_allow" if p.read else "device_read_end", None, {"device": d.id, "name": d.name})
    return _out(d)


# --- administrators: every person's devices (fourth review) ---------------------------------------------------------

@command("device.admin_list", "Every person's connected desktop apps (administrators only)", input=s.Empty, output=DeviceList,
         method="GET", path="/admin/devices", tag="device", admin=True, people_only=True)
def admin_list(ctx: Context, p: s.Empty) -> DeviceList:
    from .auth import User
    _person(ctx)
    purge_expired(ctx.session)
    rows = ctx.session.execute(select(Device, User).join(User, User.id == Device.user_id).order_by(User.login, Device.created_at)).all()
    return DeviceList(items=[_out(d, u) for d, u in rows])


@command("device.admin_remove", "Disconnect any person's desktop app (administrators only; its token stops working at once)",
         input=DeviceIdIn, output=s.Ok, method="DELETE", path="/admin/devices/{id}", kind="write", tag="device", admin=True,
         people_only=True)
def admin_remove(ctx: Context, p: DeviceIdIn) -> s.Ok:
    from .auth import User
    _person(ctx)
    d = ctx.session.get(Device, p.id)
    if d is None:
        raise CommandError("Device not found.", 404, code="not_found")
    owner = ctx.session.get(User, d.user_id)
    ctx.session.delete(d)
    auditlog.audit(ctx.session, ctx.actor, "device_revoke", None, {"device": d.id, "name": d.name, "login": owner.login if owner else None})
    return s.Ok()
