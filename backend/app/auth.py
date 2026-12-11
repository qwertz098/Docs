"""People and spaces (Docs.md 3b, decisions of 2026-12-11).

- Every person has a personal space; entities (household, company, club) are spaces with members.
- A member reads or writes a space; a personal space can be shared the same way (P2 reads P1's space).
- Every document belongs to exactly one space; search, ask and MCP only see readable spaces.

Sign-in (`DOCS_AUTH`), Kristian 2026-12-11: "Normales Login lassen für internen Betrieb und für exponierten Betrieb den
vorgeschlagenen Weg mit vorgeschaltenem Dienst benutzen":
- `none` (default): one person, no password, admin.
- `local`: accounts with password; sessions are stored server-side (revocable), the cookie holds a random token.
- `proxy`: a forward-auth service in front (Authelia, Authentik) names the person in request headers; accepted only from
  the addresses in DOCS_TRUSTED_PROXIES. No password and no login form in Docs; the service brings its own 2FA.
This is membership with read/write, not a role system, so it works on SQLite.
"""
import base64
import hashlib
import hmac
import ipaddress
import os
import re
import logging
import secrets
import threading
from datetime import datetime, timedelta, timezone
from typing import overload

from fastapi import Request
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, delete, func, select
from sqlalchemy.orm import Mapped, mapped_column

from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .db import Base
from .models import _uuid, now

log = logging.getLogger("docs.auth")
COOKIE = "docs_session"
SESSION_SECONDS = 30 * 24 * 3600
AGENT_SECONDS = 15 * 60
# scrypt cost (Kristian's decision of 2026-12-11: N=2^17). Older hashes are re-hashed on the next successful sign-in.
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 17, 8, 1
MIN_PASSWORD = 10


class User(Base):
    __tablename__ = "app_user"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120))
    login: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(300))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    must_change_password: Mapped[bool | None] = mapped_column(Boolean)
    email: Mapped[str | None] = mapped_column(String(200))
    authelia_digest: Mapped[str | None] = mapped_column(String(300))  # DOCS_AUTH_PROVIDER=authelia: the password for Authelia
    # Sign-ins from before this moment no longer count (M6): set by a password reset, a new password, switching the
    # person off and "sign out everywhere"; checked against the first sight of a sign-in service session (ProxySeen).
    sessions_valid_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Space(Base):
    __tablename__ = "space"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(10), default="entity")  # personal | entity
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"))  # for personal spaces


class Membership(Base):
    __tablename__ = "membership"
    space_id: Mapped[str] = mapped_column(ForeignKey("space.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), primary_key=True)
    access: Mapped[str] = mapped_column(String(5), default="write")  # read | write


class AuthSession(Base):
    """A sign-in. The cookie (or bearer token) holds a random token; only its SHA-256 is stored, so the table alone
    signs nobody in. `kind`: web (a person in the browser) | agent (short-lived token of the agent: proposals only)."""
    __tablename__ = "auth_session"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10), default="web")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LoginThrottle(Base):
    """Failed sign-ins per login and per address; after a few failures each attempt waits longer (up to 15 minutes)."""
    __tablename__ = "login_throttle"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)  # login:<login> | ip:<address>
    failures: Mapped[int] = mapped_column(Integer, default=0)
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProxySeen(Base):
    """When Docs first saw a session of the sign-in service in front (Authelia's session cookie, only its SHA-256).
    Authelia does not tell its sign-in time; the first sight stands in for it, so sessions that existed before a
    person's `sessions_valid_since` are refused by Docs (M6)."""
    __tablename__ = "proxy_seen"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), index=True)
    first_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


# --- passwords ---------------------------------------------------------------------------------------------------

def _hash_slots() -> int:
    try:
        return max(1, min(int(os.environ.get("DOCS_HASH_CONCURRENCY", "2")), 8))
    except ValueError:
        return 2


# One scrypt check with N=2^17 needs 128 MB; at most DOCS_HASH_CONCURRENCY (default 2) run at the same time, the others
# wait, so parallel sign-ins cannot exhaust the container's memory (M4).
_HASHING = threading.BoundedSemaphore(_hash_slots())


def _scrypt(pw: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    with _HASHING:
        return hashlib.scrypt(pw.encode(), salt=salt, n=n, r=r, p=p, dklen=32, maxmem=64 * 1024 * 1024 + 128 * r * n * p)


def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    dk = _scrypt(pw, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_N},{SCRYPT_R},{SCRYPT_P}$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def _params(stored: str) -> tuple[int, int, int, bytes, bytes] | None:
    parts = (stored or "").split("$")
    try:
        if len(parts) == 3 and parts[0] == "scrypt":  # first format: N=2^14, r=8, p=1
            return 2 ** 14, 8, 1, base64.b64decode(parts[1]), base64.b64decode(parts[2])
        if len(parts) == 4 and parts[0] == "scrypt":
            n, r, p = (int(x) for x in parts[1].split(","))
            return n, r, p, base64.b64decode(parts[2]), base64.b64decode(parts[3])
    except ValueError:
        return None
    return None


def check_password(pw: str, stored: str | None) -> bool:
    got = _params(stored or "")
    if got is None:
        return False
    n, r, p, salt, dk = got
    return hmac.compare_digest(_scrypt(pw, salt, n, r, p), dk)


def needs_rehash(stored: str | None) -> bool:
    got = _params(stored or "")
    return got is None or got[:3] != (SCRYPT_N, SCRYPT_R, SCRYPT_P)


_DUMMY: dict[tuple, str] = {}


def _burn(pw: str) -> None:
    """Same work as a real check, for logins that do not exist (no timing difference)."""
    key = (SCRYPT_N, SCRYPT_R, SCRYPT_P)
    if key not in _DUMMY:
        _DUMMY[key] = hash_password(secrets.token_hex(8))
    check_password(pw, _DUMMY[key])


def weak_password(pw: str | None) -> bool:
    return not pw or len(pw) < MIN_PASSWORD


def _secret() -> bytes:
    from .mail import _fernet
    _fernet()  # makes sure data/secret.key exists when no DOCS_SECRET_KEY is set
    key = settings.secret_key or (settings.data_dir / "secret.key").read_text().strip()
    return hashlib.sha256(("session:" + key).encode()).digest()


# --- sessions ---------------------------------------------------------------------------------------------------

_TOKEN = re.compile(r"[A-Za-z0-9_-]{32,64}")


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@overload
def _aware(t: datetime) -> datetime: ...
@overload
def _aware(t: None) -> None: ...
@overload
def _aware(t: datetime | None) -> datetime | None: ...
def _aware(t: datetime | None) -> datetime | None:
    return t.replace(tzinfo=timezone.utc) if t is not None and t.tzinfo is None else t


def make_session(session, user_id: str, kind: str = "web", seconds: int = SESSION_SECONDS) -> str:
    token = secrets.token_urlsafe(32)
    session.add(AuthSession(id=_digest(token), user_id=user_id, kind=kind, expires_at=now() + timedelta(seconds=seconds)))
    session.flush()
    return token


def find_session(session, token: str | None) -> AuthSession | None:
    if not token or not token.isascii() or not _TOKEN.fullmatch(token):
        return None
    row = session.get(AuthSession, _digest(token))
    if row is None or _aware(row.expires_at) < now():
        return None
    return row


def revoke(session, user_id: str, keep: str | None = None, keep_proxy: str | None = None) -> int:
    """End every session of a person (except `keep`, the token of the current one). Sessions at the sign-in service in
    front end for Docs too: from now on Docs refuses the ones it saw before (`keep_proxy`: the current one stays)."""
    q = delete(AuthSession).where(AuthSession.user_id == user_id)
    if keep:
        q = q.where(AuthSession.id != _digest(keep))
    n = session.execute(q).rowcount or 0
    u = session.get(User, user_id)
    if u is not None:
        u.sessions_valid_since = now()  # the sessions Docs saw so far stay recorded: their first sight is older now
        kept = session.get(ProxySeen, keep_proxy) if keep_proxy else None
        if kept is not None:
            kept.first_at = u.sessions_valid_since
    session.flush()
    return n


def end_session(session, token: str | None) -> None:
    if token and token.isascii() and _TOKEN.fullmatch(token):
        session.execute(delete(AuthSession).where(AuthSession.id == _digest(token)))


def purge_sessions(session) -> None:
    session.execute(delete(AuthSession).where(AuthSession.expires_at < now()))
    session.execute(delete(LoginThrottle).where(LoginThrottle.last_at < now() - timedelta(days=1)))
    session.execute(delete(ProxySeen).where(ProxySeen.first_at < now() - timedelta(days=PROXY_SEEN_DAYS)))
    session.commit()
    from . import authelia
    authelia.retry_pending()


# --- throttling ---------------------------------------------------------------------------------------------------

def _throttle_keys(login: str, ip: str | None) -> list[str]:
    """A login is slowed down per login AND address (`pair:`), so nobody else can lock a known account out by guessing
    (Niedrig: lockout); an address that tries many logins is slowed down on its own (`ip:`)."""
    return [f"pair:{login[:100]}|{(ip or '-')[:60]}"] + ([f"ip:{ip[:60]}"] if ip else [])


def throttle_check(session, keys: list[str]) -> None:
    t = now()
    for k in keys:
        row = session.get(LoginThrottle, k)
        until = _aware(row.locked_until) if row else None
        if until and until > t:
            wait = int((until - t).total_seconds()) + 1
            raise CommandError(f"Too many failed sign-ins; try again in {wait} second{'' if wait == 1 else 's'}.", 429, code="too_many_attempts", retry_after=wait)


def throttle_fail(session, keys: list[str]) -> None:
    t = now()
    for k in keys:
        row = session.get(LoginThrottle, k)
        if row is None:
            row = LoginThrottle(key=k, failures=0)
            session.add(row)
        elif _aware(row.last_at) < t - timedelta(hours=1):
            row.failures = 0
        row.failures = (row.failures or 0) + 1
        row.last_at = t
        free = 3 if k.startswith("pair:") else 10  # an address may hold several people behind one router
        if row.failures >= free:
            row.locked_until = t + timedelta(seconds=min(2 ** (row.failures - free), 900))
    session.flush()


def throttle_ok(session, keys: list[str]) -> None:
    """A successful attempt: the attempt counted beforehand is taken back (the login-and-address counter starts over)."""
    for k in keys:
        if k.startswith("pair:"):
            session.execute(delete(LoginThrottle).where(LoginThrottle.key == k))
            continue
        row = session.get(LoginThrottle, k)
        if row is not None and row.failures:
            row.failures -= 1
            if row.failures < 10:
                row.locked_until = None
    session.flush()


def throttle_count(session, keys: list[str]) -> None:
    """Check, then count the attempt BEFORE the expensive password check and commit it (M4): parallel attempts are
    counted at once instead of after their hashes; a correct password takes it back (throttle_ok)."""
    throttle_check(session, keys)
    throttle_fail(session, keys)
    session.commit()


# --- setup and lookup ---------------------------------------------------------------------------------------

def personal_space(session, user: User) -> Space:
    sp = session.scalars(select(Space).where(Space.kind == "personal", Space.owner_id == user.id)).first()
    if sp is None:
        sp = Space(name=user.name, kind="personal", owner_id=user.id)
        session.add(sp)
        session.flush()
    return sp


def _initial_password(session) -> None:
    """DOCS_AUTH=local: DOCS_ADMIN_LOGIN / DOCS_ADMIN_PASSWORD give that account its first password (only while it has
    none, so a password changed in Docs is never overwritten). Without any administrator who can sign in, Docs refuses
    to start: a sign-in page nobody can pass would only hide an open setup."""
    if not passwords_here():
        return
    login = (os.environ.get("DOCS_ADMIN_LOGIN") or "").strip().lower()
    password = os.environ.get("DOCS_ADMIN_PASSWORD") or ""
    if login and password:
        u = session.scalars(select(User).where(User.login == login)).first()
        if u is None:
            u = User(name=login, login=login, is_admin=True)
            session.add(u)
        if not u.password_hash:
            if weak_password(password):
                raise SystemExit(f"DOCS_ADMIN_PASSWORD needs at least {MIN_PASSWORD} characters.")
            set_password(session, u, password)
            u.is_admin, u.active = True, True
            if os.environ.get("DOCS_ADMIN_EMAIL", "").strip():
                u.email = os.environ["DOCS_ADMIN_EMAIL"].strip()[:200]
        session.flush()
    if not session.scalars(select(User).where(User.is_admin.is_(True), User.active.is_(True), User.password_hash.is_not(None))).first():
        raise SystemExit(f"DOCS_AUTH={settings.auth} needs an administrator who can sign in: set DOCS_ADMIN_LOGIN and DOCS_ADMIN_PASSWORD "
                         "in .env (used once, while that account has no password).")


def set_password(session, user: User, password: str, must_change: bool = False) -> None:
    if weak_password(password):
        raise CommandError(f"The password needs at least {MIN_PASSWORD} characters.", 400, code="weak_password")
    user.password_hash = hash_password(password)
    user.must_change_password = must_change or None
    from . import authelia
    if authelia.managed():
        user.authelia_digest = authelia.digest(password)


def set_password_cli(argv: list[str] | None = None, read=None) -> None:
    """`python -m app.auth set-password <login>`: a new password for a person (forgotten admin password). Ends every
    session of that person."""
    import argparse
    import getpass
    from . import db
    ap = argparse.ArgumentParser(prog="python -m app.auth")
    ap.add_argument("command", choices=["set-password"])
    ap.add_argument("login")
    a = ap.parse_args(argv)
    read = read or getpass.getpass
    pw = read(f"New password (at least {MIN_PASSWORD} characters): ")
    if weak_password(pw) or pw != read("Again: "):
        raise SystemExit("Too short or not the same.")
    db.init()
    with db.SessionLocal() as session:
        u = session.scalars(select(User).where(User.login == a.login.strip().lower())).first()
        if u is None:
            raise SystemExit(f"No person with the login {a.login}.")
        set_password(session, u, pw)
        u.active = True
        revoke(session, u.id)
        from .service import audit
        audit(session, "cli", "user_password", None, {"login": u.login})
        session.commit()
        login_name = u.login
        from . import authelia
        authelia.write_users(session)
    print(f"Password set for {login_name}.")


def first_admin(session) -> User | None:
    return session.scalars(select(User).where(User.is_admin.is_(True)).order_by(User.created_at)).first()


def seed(session) -> User:
    """First start: one admin person ('me') with a personal space; documents without a space go there."""
    from . import models as m
    admin = first_admin(session)
    if admin is None:
        login = (os.environ.get("DOCS_ADMIN_LOGIN") or "me").strip().lower()
        admin = User(name="Me" if login == "me" else login, login=login, is_admin=True)
        session.add(admin)
        session.flush()
    _initial_password(session)
    sp = personal_space(session, admin)
    for d in session.scalars(select(m.Document).where(m.Document.space_id.is_(None))):
        d.space_id = sp.id
    session.commit()
    from . import authelia
    authelia.sync(session)
    return admin


def _first_admin(session) -> User:
    u = first_admin(session)
    if u is None:  # seed() makes one at the first start
        raise CommandError("Docs has no administrator yet.", 503)
    return u


def user_of(session, user_id: str | None) -> User:
    """The person of an id that must exist (the asking person)."""
    u = session.get(User, user_id) if user_id else None
    if u is None:
        raise CommandError("Person not found.", 404, code="not_found")
    return u


def is_admin(session, user_id: str | None) -> bool:
    u = session.get(User, user_id) if user_id else None
    return bool(u and u.is_admin and u.active)


def several_people(session) -> bool:
    return (session.scalar(select(func.count()).select_from(User).where(User.active.is_(True))) or 0) > 1


# --- who is asking ------------------------------------------------------------------------------------------------

class Who:
    """The person behind a request and how they came: `session` (cookie/bearer), `agent` (agent token: proposals only),
    `service` (DOCS_SERVICE_TOKEN, another app such as the ERP), `proxy` (forward-auth headers) or `none`."""

    def __init__(self, user: User, how: str, token: str | None = None, row: AuthSession | None = None):
        self.user, self.how, self.token, self.row = user, how, token, row


def bearer(request: Request) -> str | None:
    h = request.headers.get("authorization", "")
    return h[7:].strip() if h.lower().startswith("bearer ") else None


def service_token_ok(token: str | None) -> bool:
    from .tokens import ascii_equal
    want = os.environ.get("DOCS_SERVICE_TOKEN", "").strip()
    return bool(want) and len(want) >= 20 and ascii_equal(token, want)


def _trusted_nets() -> list:
    raw = os.environ.get("DOCS_TRUSTED_PROXIES") or os.environ.get("FORWARDED_ALLOW_IPS") or "127.0.0.1"
    out = []
    for item in raw.split(","):
        item = item.strip()
        if not item or item == "*":
            continue
        try:
            out.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            continue
    return out


def peer_trusted(request: Request) -> bool:
    """Did the request come straight from a trusted proxy? uvicorn (--proxy-headers) replaces the client address with
    the one from X-Forwarded-For only for a trusted peer, and then without a port (0); a direct connection keeps its real
    source port. So: port 0 means a trusted proxy forwarded it, otherwise the address itself must be trusted."""
    client = request.scope.get("client")
    if not client:
        return False
    host, port = client[0], client[1]
    if port == 0:
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(ip in net for net in _trusted_nets())


def _proxy_user(session, request: Request) -> User:
    env = os.environ.get
    login = (request.headers.get(env("DOCS_AUTH_HEADER_USER", "Remote-User")) or "").strip().lower()[:120]
    if not login or not login.isprintable():
        raise CommandError("Please sign in.", 401, code="unauthenticated")
    name = (request.headers.get(env("DOCS_AUTH_HEADER_NAME", "Remote-Name")) or "").strip()[:120]
    email = (request.headers.get(env("DOCS_AUTH_HEADER_EMAIL", "Remote-Email")) or "").strip()[:200]
    groups_raw = request.headers.get(env("DOCS_AUTH_HEADER_GROUPS", "Remote-Groups"))
    groups = {g.strip() for g in re.split(r"[,|]", groups_raw or "") if g.strip()}  # Authelia: "a,b"; Authentik: "a|b"
    from . import authelia
    managed = authelia.managed()
    admin_group = env("DOCS_AUTH_ADMIN_GROUP", "docs-admins").strip()
    u = session.scalars(select(User).where(User.login == login)).first()
    changed = False
    if u is None:
        if managed or env("DOCS_AUTH_PROXY_AUTOCREATE", "1").strip() == "0":
            raise CommandError("This person is not set up in Docs.", 403, code="unknown_user")
        u = User(name=name or login, login=login, is_admin=False, email=email or None)
        session.add(u)
        session.flush()
        personal_space(session, u)
        from .service import audit
        audit(session, "proxy", "user_create", None, {"login": login})
        changed = True
    if not u.active:
        raise CommandError("This account is switched off.", 403, code="inactive")
    if managed:  # Docs is the source of truth: name, mail and the admin flag come from Docs, not from the headers
        return u
    if name and u.name != name:
        u.name, changed = name, True
    if email and u.email != email:
        u.email, changed = email, True
    if admin_group and admin_group in groups and not u.is_admin:
        u.is_admin, changed = True, True
    elif u.is_admin and admin_group not in groups:  # left the admin group at the sign-in service
        others = session.scalar(select(func.count()).select_from(User).where(User.is_admin.is_(True), User.active.is_(True), User.id != u.id))
        if others:
            u.is_admin, changed = False, True
        else:
            log.warning("%s is no longer in %s at the sign-in service but stays administrator: the last active one", login, admin_group)
    if changed:
        session.commit()
    return u


PROXY_SECRET_HEADER = "X-Docs-Proxy-Secret"
PROXY_SEEN_DAYS = 60
_warned: set[str] = set()


def proxy_secret() -> str:
    """The secret only the forward-auth step of the proxy sends (H2): DOCS_PROXY_SECRET, or the file DOCS_PROXY_SECRET_FILE."""
    value = os.environ.get("DOCS_PROXY_SECRET", "").strip()
    path = os.environ.get("DOCS_PROXY_SECRET_FILE", "").strip()
    if not value and path:
        try:
            with open(path, encoding="utf-8") as fh:
                value = fh.read().strip()
        except OSError:
            value = ""
    return value if len(value) >= 32 else ""


def check_proxy_setup() -> None:
    """At start: a sign-in service in front (DOCS_AUTH_PROXY) needs the shared secret, else Docs would trust the
    Remote-* headers of every proxy host that lacks the forward-auth snippet."""
    from . import authelia
    if authelia.proxy_mode() != "off" and not proxy_secret():
        raise SystemExit("DOCS_AUTH_PROXY needs DOCS_PROXY_SECRET (at least 32 characters, e.g. `openssl rand -hex 32`) in .env: "
                         "only the sign-in step of Caddy or NPM sends it, so a proxy host without it cannot name a person.")


def _proxy_secret_ok(request: Request) -> bool:
    from .tokens import ascii_equal
    want = proxy_secret()
    ok = bool(want) and ascii_equal((request.headers.get(PROXY_SECRET_HEADER) or "").strip(), want)
    if not ok and "secret" not in _warned:
        _warned.add("secret")
        log.warning("A trusted proxy sent %s without the right %s: ignored. Does this proxy host include the forward-auth "
                    "snippet (Help › Reachable from outside)?", os.environ.get("DOCS_AUTH_HEADER_USER", "Remote-User"), PROXY_SECRET_HEADER)
    return ok


def proxy_cookie_digest(request: Request) -> str | None:
    """SHA-256 of the sign-in service's session cookie (DOCS_AUTH_SESSION_COOKIE, default authelia_session)."""
    name = os.environ.get("DOCS_AUTH_SESSION_COOKIE", "authelia_session").strip() or "authelia_session"
    value = request.cookies.get(name)
    return hashlib.sha256(("proxy:" + value).encode()).hexdigest() if value and value.isascii() else None


def _proxy_session_ok(session, request: Request, u: User) -> None:
    """Refuse a sign-in service session that existed before the person's sessions were ended (M6). Its first sight
    stands for its sign-in time; without the cookie (another cookie name, another service) there is nothing to check."""
    digest = proxy_cookie_digest(request)
    if digest is None:
        return
    row = session.get(ProxySeen, digest)
    if row is None:
        row = ProxySeen(id=digest, user_id=u.id, first_at=now())
        try:
            with session.begin_nested():
                session.add(row)
            session.commit()
        except Exception:  # noqa: BLE001  the same session seen by a parallel request
            session.rollback()
            row = session.get(ProxySeen, digest)
            if row is None:
                return
    if row.user_id != u.id:  # the service handed the same session to another person: a new sign-in
        row.user_id, row.first_at = u.id, now()
        session.commit()
    since = _aware(u.sessions_valid_since)
    if since is not None and _aware(row.first_at) < since:
        from . import authelia
        portal = authelia.portal_url()
        out = os.environ.get("DOCS_AUTH_LOGOUT_URL", "").strip() or (f"{portal.rstrip('/')}/logout" if portal else None)
        raise CommandError("This sign-in has ended; please sign in again.", 401, code="session_revoked", redirect=out)


def _proxy_header(request: Request) -> bool:
    return bool((request.headers.get(os.environ.get("DOCS_AUTH_HEADER_USER", "Remote-User")) or "").strip())


def cookies_here() -> bool:
    """Docs' own sessions (login card): DOCS_AUTH=local, and Authelia managed by Docs."""
    from . import authelia
    return settings.auth == "local" or authelia.managed()


def who(session, request: Request | None) -> Who:
    """Who is asking:
    1. DOCS_SERVICE_TOKEN as bearer: another app (the ERP), acting for the first administrator
    2. a bearer session token (the agent's short-lived token, API clients)
    3. the forward-auth headers, when a service is in front (DOCS_AUTH_PROXY) and the request comes from one of
       DOCS_TRUSTED_PROXIES; from any other address the headers are ignored
    4. the session cookie of the login card
    Without sign-in (DOCS_AUTH=none) always the first admin."""
    if request is None:
        return Who(_first_admin(session), "none")
    from . import authelia
    tok = bearer(request)
    if tok and service_token_ok(tok):
        return Who(_first_admin(session), "service")
    if tok:
        row = find_session(session, tok)
        user = session.get(User, row.user_id) if row is not None else None
        if row is None or user is None or not user.active:
            raise CommandError("Please sign in.", 401, code="unauthenticated")
        return Who(user, "agent" if row.kind == "agent" else "session", tok, row)
    if authelia.proxy_mode() != "off" and _proxy_header(request) and peer_trusted(request) and _proxy_secret_ok(request):
        u = _proxy_user(session, request)
        _proxy_session_ok(session, request, u)
        return Who(u, "proxy")
    cookie = request.cookies.get(COOKIE) if cookies_here() else None
    if cookie:
        row = find_session(session, cookie)
        user = session.get(User, row.user_id) if row is not None else None
        if row is not None and user is not None and user.active:
            return Who(user, "agent" if row.kind == "agent" else "session", cookie, row)
    if settings.auth == "none":
        return Who(_first_admin(session), "none")
    raise CommandError("Please sign in.", 401, code="unauthenticated")


# Commands a person who has to choose a new password may still run (REST: api._PASSWORD_FREE).
PASSWORD_FREE_COMMANDS = {"me"}


def require_password_ok(session, user_id: str | None, command: str | None = None) -> None:
    """The forced password change, for every way in (REST, agent token, MCP): nothing but `me` until it is done."""
    if not user_id or command in PASSWORD_FREE_COMMANDS or not passwords_here():
        return
    u = session.get(User, user_id)
    if u is not None and u.must_change_password:
        raise CommandError("Please choose a new password first.", 403, code="password_change_required")


def current_user(session, request: Request | None) -> User:
    return who(session, request).user


def readable(session, user_id: str | None) -> list[str]:
    if user_id is None:
        return []
    own = [x.id for x in session.scalars(select(Space).where(Space.kind == "personal", Space.owner_id == user_id))]
    return own + [m.space_id for m in session.scalars(select(Membership).where(Membership.user_id == user_id))]


def writable(session, user_id: str | None) -> list[str]:
    if user_id is None:
        return []
    own = [x.id for x in session.scalars(select(Space).where(Space.kind == "personal", Space.owner_id == user_id))]
    return own + [m.space_id for m in session.scalars(select(Membership).where(Membership.user_id == user_id, Membership.access == "write"))]


def require(ctx: Context, space_id: str | None, write: bool) -> None:
    if ctx.user_id is None:  # internal jobs (mailboxes, sources) run for their own space
        return
    allowed = writable(ctx.session, ctx.user_id) if write else readable(ctx.session, ctx.user_id)
    if space_id not in allowed:
        raise CommandError("Not allowed for this space." if write else "Document not found.", 403 if write else 404,
                           code="forbidden" if write else "not_found")


def default_space(ctx: Context, wanted: str | None = None) -> str:
    if wanted:
        require(ctx, wanted, write=True)
        return wanted
    if ctx.user_id is None:
        return personal_space(ctx.session, seed(ctx.session)).id
    return personal_space(ctx.session, user_of(ctx.session, ctx.user_id)).id


# --- schemas -------------------------------------------------------------------------------------------------------

class SpaceOut(s.BaseModel):
    id: str
    name: str
    kind: str
    access: str = s.Field(description="What the asking person may do: read | write | owner")
    members: list[dict] = []


class MeOut(s.BaseModel):
    id: str
    name: str
    login: str
    is_admin: bool
    auth: str = s.Field(description="none | local | proxy")
    via: str = s.Field("none", description="How this request was signed in: session (login card) | proxy (sign-in service) | none")
    spaces: list[SpaceOut]
    must_change_password: bool = False
    auth_provider: str | None = s.Field(None, description="DOCS_AUTH=proxy: authelia (people managed in Docs) | external; else null")
    auth_portal_url: str | None = s.Field(None, description="The sign-in service's own page (second factor, devices), DOCS_AUTH_PORTAL_URL")
    several_people: bool = s.Field(False, description="More than one active person: shared master data is admin-only")


class UserIn(s.BaseModel):
    id: str | None = None
    name: str
    login: str
    email: str | None = s.Field(None, description="Mail address (DOCS_AUTH_PROVIDER=authelia: for its confirmation codes)")
    password: str | None = s.Field(None, description="Write only")
    admin_password: str | None = s.Field(None, description="Write only: the asking administrator's own password, needed to set a password")
    is_admin: bool = False
    active: bool = True


class UserOut(s.BaseModel):
    id: str
    name: str
    login: str
    email: str | None = None
    is_admin: bool
    active: bool
    has_password: bool
    must_change_password: bool = False


class UserList(s.BaseModel):
    items: list[UserOut]


class EntityIn(s.BaseModel):
    id: str | None = None
    name: str


class MemberIn(s.BaseModel):
    id: str = s.Field(description="Space id (an entity or a personal space)")
    user_id: str
    access: str = s.Field("write", description="read | write | none (removes the member)")


class LoginIn(s.BaseModel):
    login: str
    password: str


def _space_out(session, sp: Space, user_id: str | None) -> SpaceOut:
    if sp.kind == "personal" and sp.owner_id == user_id:
        access = "owner"
    else:
        mem = session.get(Membership, (sp.id, user_id)) if user_id else None
        access = mem.access if mem else "none"
    members = [{"user_id": m.user_id, "name": session.get(User, m.user_id).name, "access": m.access}
               for m in session.scalars(select(Membership).where(Membership.space_id == sp.id))]
    return SpaceOut(id=sp.id, name=sp.name, kind=sp.kind, access=access, members=members)


def me_out(session, user: User, via: str = "none") -> MeOut:
    ids = readable(session, user.id)
    spaces = [_space_out(session, session.get(Space, i), user.id) for i in ids]
    spaces.sort(key=lambda x: (x.access != "owner", x.kind != "personal", x.name.lower()))
    from . import authelia
    return MeOut(id=user.id, name=user.name, login=user.login, is_admin=user.is_admin, auth=settings.auth, spaces=spaces, via=via,
                 must_change_password=bool(user.must_change_password) and passwords_here(),
                 auth_provider=authelia.provider(), auth_portal_url=authelia.portal_url() if authelia.provider() else None,
                 several_people=several_people(session))


def passwords_here() -> bool:
    """Docs keeps the passwords: local sign-in, or Authelia managed by Docs."""
    from . import authelia
    return settings.auth == "local" or authelia.managed()


def via_of(how: str) -> str:
    return {"session": "session", "agent": "session", "proxy": "proxy"}.get(how, "none")


def _user_out(u: User) -> UserOut:
    return UserOut(id=u.id, name=u.name, login=u.login, email=u.email, is_admin=u.is_admin, active=u.active, has_password=bool(u.password_hash),
                   must_change_password=bool(u.must_change_password))


# --- commands ---------------------------------------------------------------------------------------------------------

@command("me", "The asking person and the spaces they may read or write", input=s.Empty, output=MeOut, method="GET", path="/me")
def me(ctx: Context, p: s.Empty) -> MeOut:
    user = user_of(ctx.session, ctx.user_id) if ctx.user_id else seed(ctx.session)
    return me_out(ctx.session, user, via_of(ctx.how))


@command("user.list", "People (administrators only)", input=s.Empty, output=UserList, method="GET", path="/users", admin=True)
def list_users(ctx: Context, p: s.Empty) -> UserList:
    return UserList(items=[_user_out(u) for u in ctx.session.scalars(select(User).order_by(User.name))])


@command("user.save", "Create or change a person; each person gets a personal space. A password set here for someone "
         "else is a one-time password: they choose their own at the next sign-in", input=UserIn, output=UserOut,
         method="POST", path="/users", kind="propose", admin=True)
def save_user(ctx: Context, p: UserIn) -> UserOut:
    from .service import audit
    from . import authelia
    external = settings.auth == "proxy" and authelia.provider() == "external"  # only the service in front, no login card
    if external and (not p.id or p.password):
        raise CommandError("People and their passwords come from the sign-in service in front of Docs (DOCS_AUTH=proxy).", 409,
                           code="proxy_auth")
    found = ctx.session.get(User, p.id) if p.id else User()
    if found is None:
        raise CommandError("Person not found.", 404)
    u = found
    other = ctx.session.scalars(select(User).where(User.login == p.login.strip().lower(), User.id != (p.id or ""))).first()
    if other:
        raise CommandError("This login is taken.", 409)
    if p.password and passwords_here() and ctx.user_id is not None:
        # like password-reset: setting someone's password needs the administrator's own password (agents never can)
        if ctx.via == "mcp" or ctx.how not in ("session", "proxy"):
            raise CommandError("Only a signed-in person can set a password.", 403, code="people_only")
        verify_own_password(ctx.session, user_of(ctx.session, ctx.user_id), p.admin_password or "", ctx.ip)
    was_active = bool(p.id) and u.active
    u.name, u.is_admin, u.active = p.name.strip()[:120], p.is_admin, p.active
    if p.email is not None:
        u.email = p.email.strip()[:200] or None
    if authelia.managed() and not u.email and (not p.id or p.email is not None):
        # Authelia sends the codes for the second factor by mail; without an address they would go nowhere
        raise CommandError("A mail address is needed: the sign-in service sends the codes for the second factor there.", 400,
                           code="email_required")
    if not external:  # with an external sign-in service the login is the name there
        u.login = p.login.strip().lower()[:120]
    if p.password:
        # set for someone else (also a new person) it is a one-time password: they choose their own at the next sign-in
        set_password(ctx.session, u, p.password, must_change=ctx.user_id is not None and p.id != ctx.user_id)
    ctx.session.add(u)
    ctx.session.flush()
    if not ctx.session.scalars(select(User).where(User.is_admin.is_(True), User.active.is_(True))).first():
        raise CommandError("At least one active administrator has to stay.", 409)
    if p.id and p.id != ctx.user_id and (p.password or (was_active and not u.active)):
        revoke(ctx.session, u.id)  # also when switched off: the Docs sessions end at once (Authelia: disabled in its file)
    personal_space(ctx.session, u).name = u.name
    audit(ctx.session, ctx.actor, "user_save", None, {"login": u.login, "admin": u.is_admin, "password_changed": bool(p.password)})
    authelia.sync(ctx.session)  # after the commit
    return _user_out(u)


@command("entity.save", "Create or rename an entity (household, company, club); the creator becomes a writing member",
         input=EntityIn, output=SpaceOut, method="POST", path="/entities", kind="write")
def save_entity(ctx: Context, p: EntityIn) -> SpaceOut:
    from .service import audit
    if p.id:
        sp = ctx.session.get(Space, p.id)
        if sp is None or sp.kind != "entity":
            raise CommandError("Entity not found.", 404)
        require(ctx, sp.id, write=True)
        sp.name = p.name.strip()[:120]
    else:
        sp = Space(name=p.name.strip()[:120], kind="entity")
        ctx.session.add(sp)
        ctx.session.flush()
        if ctx.user_id:
            ctx.session.add(Membership(space_id=sp.id, user_id=ctx.user_id, access="write"))
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "entity_save", None, {"name": sp.name})
    return _space_out(ctx.session, sp, ctx.user_id)


def may_share(session, sp: Space, user_id: str | None) -> bool:
    if user_id is None:
        return True
    owner = sp.kind == "personal" and sp.owner_id == user_id
    return owner or is_admin(session, user_id) or (sp.kind == "entity" and sp.id in writable(session, user_id))


@command("space.member", "Give a person read or write access to a space (an entity or a personal space), or remove it",
         input=MemberIn, output=SpaceOut, method="POST", path="/spaces/{id}/members", kind="propose")
def set_member(ctx: Context, p: MemberIn) -> SpaceOut:
    from .service import audit
    sp = ctx.session.get(Space, p.id)
    if sp is None:
        raise CommandError("Space not found.", 404)
    if not may_share(ctx.session, sp, ctx.user_id):
        raise CommandError("Only the owner, a writing member or an administrator may share this space.", 403, code="forbidden")
    if ctx.session.get(User, p.user_id) is None:
        raise CommandError("Person not found.", 404)
    if sp.kind == "personal" and sp.owner_id == p.user_id:
        raise CommandError("The owner always has full access.")
    mem = ctx.session.get(Membership, (sp.id, p.user_id))
    if p.access == "none":
        if mem:
            ctx.session.delete(mem)
    elif p.access in ("read", "write"):
        if mem is None:
            ctx.session.add(Membership(space_id=sp.id, user_id=p.user_id, access=p.access))
        else:
            mem.access = p.access
    else:
        raise CommandError("access: read, write or none.")
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "share", None, {"space": sp.name, "user": p.user_id, "access": p.access})
    return _space_out(ctx.session, sp, ctx.user_id)


def login(session, p: LoginIn, ip: str | None = None) -> User:
    """Password check with throttling per login and address. Unknown logins cost the same time as known ones.
    A failure is committed before the error is raised (so it counts even though the request fails)."""
    name = p.login.strip().lower()[:120]
    keys = _throttle_keys(name, ip)
    throttle_count(session, keys)
    u = session.scalars(select(User).where(User.login == name, User.active.is_(True))).first()
    if u is None or not u.password_hash:
        _burn(p.password)
        ok = False
    else:
        ok = check_password(p.password, u.password_hash)
    if not ok:
        raise CommandError("Login or password wrong.", 401, code="bad_login")
    throttle_ok(session, keys)
    if needs_rehash(u.password_hash):
        u.password_hash = hash_password(p.password)
    from . import authelia
    if authelia.managed() and not u.authelia_digest:  # people from before Authelia: their password goes there at sign-in
        u.authelia_digest = authelia.digest(p.password)
        session.flush()
        authelia.sync(session)
    session.flush()
    return u


def verify_own_password(session, user: User, password: str, ip: str | None = None) -> None:
    """For changes that need the password again (own password change, resetting someone else's): throttled like sign-in."""
    keys = _throttle_keys(user.login, ip)
    throttle_count(session, keys)
    if not check_password(password or "", user.password_hash):
        raise CommandError("The password is wrong.", 403, code="bad_password")
    throttle_ok(session, keys)
    session.flush()


def new_token() -> str:
    return secrets.token_urlsafe(32)


if __name__ == "__main__":
    set_password_cli()
