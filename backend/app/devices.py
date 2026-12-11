"""Connected desktop apps (the Tauri app in desktop/, decision of 2026-12-11: watched folder, "Send to", scanner).

A desktop app uploads files without a person at the keyboard, so it cannot use the browser's sign-in (a cookie that
expires, or the sign-in service in front with its second factor). Instead it holds a device token:

- Pairing (like the OAuth device flow, but without any unauthenticated row): the app makes a random secret and opens
  Docs at /settings?device_key=<SHA-256 of the secret>&device_name=<name>. The signed-in person confirms there
  (command `device.approve`, people only); the app shows the first eight characters of the key, the page shows the
  same, so a link sent by someone else is noticed. The app then fetches its token once with the secret
  (POST /api/v1/device/claim); an approval not fetched within 10 minutes lapses.
- Rights: a device token reaches only the device routes (`DEVICE_PATHS`): who it belongs to, and upload into the
  person's own personal space. No reading, no searching, no other space, no MCP. It is refused everywhere else.
- Revocable: the person removes it under Settings (`device.revoke`), the app ends its own token when its profile is
  removed (POST /api/v1/device/disconnect); "sign out everywhere", a password reset and
  switching the person off end it too. Only the SHA-256 of the token is stored.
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
# The only routes a device token may use (exact paths; everything else answers 403 device_scope).
DEVICE_PATHS = frozenset({"/api/v1/device/me", "/api/v1/device/upload", "/api/v1/device/disconnect"})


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
    if d.last_used_at is None or _aware(d.last_used_at) < now() - timedelta(minutes=5):
        d.last_used_at = now()
        session.flush()
    return d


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


class DeviceList(BaseModel):
    items: list[DeviceOut]


class DeviceApproveIn(BaseModel):
    key: str = Field(description="SHA-256 (64 hex characters) of the pairing secret the desktop app made")
    name: str = Field(min_length=1, max_length=80, description="Name of the computer, as the app sent it")


class DeviceIdIn(BaseModel):
    id: str


def _out(d: Device) -> DeviceOut:
    return DeviceOut(id=d.id, name=d.name, connected=d.token_hash is not None, code=code_of(d.pair_key) if d.pair_key else None,
                     created_at=d.created_at, last_used_at=d.last_used_at)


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
