"""Second factor for the sign-in (DOCS_AUTH=local): passkeys (WebAuthn) and TOTP codes, with one-time recovery codes.

Optional for every person; DOCS_REQUIRE_2FA=1 makes it a must for everyone (for Docs on the internet). Then a person
without a second factor gets, after the password, only the way to set one up, and is signed in once it works.

Flow: the password check gives a short "pending" cookie (5 minutes) instead of the session; the second factor turns it
into the session. Five wrong codes pause that person's second step for 15 minutes. TOTP follows RFC 6238 (30 s, 6
digits, SHA-1, one step either way), each step accepted once. Passkeys are checked with py_webauthn (BSD-3).
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import struct
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import quote, urlparse

from sqlalchemy import JSON, DateTime, ForeignKey, String, select
from sqlalchemy.orm import Mapped, mapped_column

from .commands import CommandError
from .db import Base

PENDING_COOKIE = "docs_2fa"
PENDING_SECONDS = 300
LOCK_AFTER, LOCK_SECONDS = 5, 900
_fails: dict[str, tuple[int, float]] = {}
_challenges: dict[str, tuple[bytes, float]] = {}
_totp_setup: dict[str, tuple[str, float]] = {}


def required() -> bool:
    return os.environ.get("DOCS_REQUIRE_2FA", "").strip().lower() in ("1", "true", "yes", "on")


class Factor(Base):
    __tablename__ = "auth_factor"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # passkey | totp | recovery
    name: Mapped[str] = mapped_column(String(120), default="")
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def factors(session, user_id: str, kind: str | None = None) -> list[Factor]:
    q = select(Factor).where(Factor.user_id == user_id)
    if kind:
        q = q.where(Factor.kind == kind)
    return list(session.scalars(q.order_by(Factor.created_at)))


def has_second(session, user_id: str) -> bool:
    return any(f.kind in ("passkey", "totp") for f in factors(session, user_id))


# --- pending step (between password and second factor) ------------------------------------------------------------

def _secret() -> bytes:
    from .auth import _secret as base
    return hashlib.sha256(b"2fa:" + base()).digest()


def make_pending(user_id: str) -> str:
    exp = str(int(time.time()) + PENDING_SECONDS)
    sig = hmac.new(_secret(), f"{user_id}|{exp}".encode(), hashlib.sha256).hexdigest()
    return f"{user_id}|{exp}|{sig}"


def read_pending(value: str | None) -> str | None:
    try:
        user_id, exp, sig = (value or "").split("|")
    except ValueError:
        return None
    good = hmac.new(_secret(), f"{user_id}|{exp}".encode(), hashlib.sha256).hexdigest()
    return user_id if hmac.compare_digest(sig, good) and int(exp) > time.time() else None


def _check_lock(user_id: str) -> None:
    n, until = _fails.get(user_id, (0, 0.0))
    if n >= LOCK_AFTER and until > time.time():
        raise CommandError(f"Too many wrong codes; try again in {int((until - time.time()) // 60) + 1} minutes.", 429)


def _failed(user_id: str) -> None:
    n, _ = _fails.get(user_id, (0, 0.0))
    _fails[user_id] = (n + 1, time.time() + LOCK_SECONDS)
    time.sleep(0.5)


# --- TOTP (RFC 6238) and recovery codes ------------------------------------------------------------------------------

def _totp_at(secret_b32: str, step: int) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    o = digest[-1] & 0x0F
    return f"{(struct.unpack('>I', digest[o:o + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def totp_ok(secret_b32: str, code: str, last_step: int = -1, now: float | None = None) -> int | None:
    """The matching time step (to remember, so a code is used once), or None."""
    code = "".join(c for c in code if c.isdigit())
    step = int((now or time.time()) // 30)
    for s in (step, step - 1, step + 1):
        if s > last_step and hmac.compare_digest(_totp_at(secret_b32, s), code):
            return s
    return None


def totp_start(user_id: str, login: str, issuer: str = "Docs") -> dict:
    secret = base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
    _totp_setup[user_id] = (secret, time.time() + 600)
    uri = f"otpauth://totp/{quote(issuer)}:{quote(login)}?secret={secret}&issuer={quote(issuer)}&digits=6&period=30"
    import segno
    import io
    buf = io.BytesIO()
    segno.make(uri, error="m").save(buf, kind="svg", scale=4, border=2, dark="#1B2330")
    return {"secret": secret, "uri": uri, "qr_svg": buf.getvalue().decode()}


def totp_confirm(session, user_id: str, code: str, name: str = "") -> list[str] | None:
    from .mail import encrypt
    secret, exp = _totp_setup.get(user_id, ("", 0.0))
    if not secret or exp < time.time():
        raise CommandError("Start the setup again (the code expired).", 400)
    step = totp_ok(secret, code)
    if step is None:
        raise CommandError("The code does not fit; check the time on the phone.", 400)
    _totp_setup.pop(user_id, None)
    for f in factors(session, user_id, "totp"):
        session.delete(f)
    session.add(Factor(user_id=user_id, kind="totp", name=name or "Authenticator", data={"secret": encrypt(secret), "last_step": step}))
    session.flush()
    return new_recovery(session, user_id) if not factors(session, user_id, "recovery") else None


def new_recovery(session, user_id: str) -> list[str]:
    for f in factors(session, user_id, "recovery"):
        session.delete(f)
    codes = ["-".join(secrets.token_hex(2) for _ in range(3)) for _ in range(10)]
    session.add(Factor(user_id=user_id, kind="recovery", name="", data={"hashes": [hashlib.sha256(c.encode()).hexdigest() for c in codes]}))
    session.flush()
    return codes


def check_code(session, user_id: str, code: str) -> bool:
    """A TOTP code or a recovery code (used up)."""
    from .mail import decrypt
    _check_lock(user_id)
    for f in factors(session, user_id, "totp"):
        step = totp_ok(decrypt(f.data["secret"]), code, int(f.data.get("last_step", -1)))
        if step is not None:
            f.data = {**f.data, "last_step": step}
            f.last_used_at = datetime.now(timezone.utc)
            _fails.pop(user_id, None)
            return True
    h = hashlib.sha256(code.strip().lower().encode()).hexdigest()
    for f in factors(session, user_id, "recovery"):
        if h in f.data.get("hashes", []):
            f.data = {**f.data, "hashes": [x for x in f.data["hashes"] if x != h]}
            f.last_used_at = datetime.now(timezone.utc)
            _fails.pop(user_id, None)
            return True
    _failed(user_id)
    return False


# --- passkeys (WebAuthn) -------------------------------------------------------------------------------------------

def origin_of(request) -> tuple[str, str]:
    """(rp_id, origin): DOCS_PUBLIC_URL when set, else the address the browser used (through a trusted proxy)."""
    public = os.environ.get("DOCS_PUBLIC_URL", "").strip().rstrip("/")
    if public:
        u = urlparse(public)
        return u.hostname or "", f"{u.scheme}://{u.netloc}"
    origin = request.headers.get("origin") or f"{request.url.scheme}://{request.url.netloc}"
    return urlparse(origin).hostname or "", origin


def _descriptors(session, user_id: str):
    from webauthn.helpers import base64url_to_bytes
    from webauthn.helpers.structs import PublicKeyCredentialDescriptor
    return [PublicKeyCredentialDescriptor(id=base64url_to_bytes(f.data["credential_id"])) for f in factors(session, user_id, "passkey")]


def passkey_register_options(session, user, request) -> dict:
    from webauthn import generate_registration_options, options_to_json
    from webauthn.helpers.structs import AuthenticatorSelectionCriteria, ResidentKeyRequirement, UserVerificationRequirement
    rp_id, _ = origin_of(request)
    opts = generate_registration_options(
        rp_id=rp_id, rp_name="Docs", user_name=user.login, user_display_name=user.name, user_id=user.id.encode(),
        exclude_credentials=_descriptors(session, user.id),
        authenticator_selection=AuthenticatorSelectionCriteria(resident_key=ResidentKeyRequirement.PREFERRED,
                                                               user_verification=UserVerificationRequirement.PREFERRED))
    _challenges[user.id] = (opts.challenge, time.time() + 300)
    return json.loads(options_to_json(opts))


def passkey_register(session, user, request, credential: dict, name: str) -> list[str] | None:
    from webauthn import verify_registration_response
    from webauthn.helpers import bytes_to_base64url
    challenge, exp = _challenges.pop(user.id, (b"", 0.0))
    if not challenge or exp < time.time():
        raise CommandError("Start again (the request expired).", 400)
    rp_id, origin = origin_of(request)
    try:
        v = verify_registration_response(credential=credential, expected_challenge=challenge, expected_rp_id=rp_id, expected_origin=origin)
    except Exception as exc:  # noqa: BLE001  the library raises several kinds; all mean "not accepted"
        raise CommandError(f"The passkey was not accepted: {exc}", 400)
    session.add(Factor(user_id=user.id, kind="passkey", name=(name or "Passkey")[:120],
                       data={"credential_id": bytes_to_base64url(v.credential_id), "public_key": bytes_to_base64url(v.credential_public_key),
                             "sign_count": v.sign_count, "transports": credential.get("response", {}).get("transports") or []}))
    session.flush()
    return new_recovery(session, user.id) if not factors(session, user.id, "recovery") else None


def passkey_login_options(session, user_id: str, request) -> dict:
    from webauthn import generate_authentication_options, options_to_json
    from webauthn.helpers.structs import UserVerificationRequirement
    _check_lock(user_id)
    rp_id, _ = origin_of(request)
    opts = generate_authentication_options(rp_id=rp_id, allow_credentials=_descriptors(session, user_id),
                                           user_verification=UserVerificationRequirement.PREFERRED)
    _challenges[user_id] = (opts.challenge, time.time() + 300)
    return json.loads(options_to_json(opts))


def passkey_login(session, user_id: str, request, credential: dict) -> bool:
    from webauthn import verify_authentication_response
    from webauthn.helpers import base64url_to_bytes
    _check_lock(user_id)
    challenge, exp = _challenges.pop(user_id, (b"", 0.0))
    if not challenge or exp < time.time():
        raise CommandError("Start again (the request expired).", 400)
    f = next((x for x in factors(session, user_id, "passkey") if x.data["credential_id"] == credential.get("id")), None)
    if f is None:
        _failed(user_id)
        return False
    rp_id, origin = origin_of(request)
    try:
        v = verify_authentication_response(credential=credential, expected_challenge=challenge, expected_rp_id=rp_id, expected_origin=origin,
                                           credential_public_key=base64url_to_bytes(f.data["public_key"]),
                                           credential_current_sign_count=int(f.data.get("sign_count", 0)))
    except Exception:  # noqa: BLE001
        _failed(user_id)
        return False
    f.data = {**f.data, "sign_count": v.new_sign_count}
    f.last_used_at = datetime.now(timezone.utc)
    _fails.pop(user_id, None)
    return True
