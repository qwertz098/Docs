"""People and spaces (Docs.md 3b, decisions of 2026-12-11).

- Every person has a personal space; entities (household, company, club) are spaces with members.
- A member reads or writes a space; a personal space can be shared the same way (P2 reads P1's space).
- Every document belongs to exactly one space; search, ask and MCP only see readable spaces.
- `DOCS_AUTH=none` (default): one person, no password, admin. `DOCS_AUTH=local`: accounts with password and a signed
  session cookie. OIDC comes with the suite. This is membership with read/write, not a role system, so it works on SQLite.
"""
import base64
import hashlib
import hmac
import os
import secrets
import time
from datetime import datetime

from fastapi import Request
from sqlalchemy import Boolean, DateTime, ForeignKey, String, select
from sqlalchemy.orm import Mapped, mapped_column

from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .db import Base
from .models import _uuid, now

COOKIE = "docs_session"
SESSION_SECONDS = 30 * 24 * 3600


class User(Base):
    __tablename__ = "app_user"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(120))
    login: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(300))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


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


# --- passwords and sessions -----------------------------------------------------------------------------

def hash_password(pw: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def check_password(pw: str, stored: str | None) -> bool:
    if not stored or not stored.startswith("scrypt$"):
        return False
    _, salt, dk = stored.split("$")
    got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=2 ** 14, r=8, p=1, dklen=32)
    return hmac.compare_digest(got, base64.b64decode(dk))


def _secret() -> bytes:
    from .mail import _fernet
    _fernet()  # makes sure data/secret.key exists when no DOCS_SECRET_KEY is set
    key = settings.secret_key or (settings.data_dir / "secret.key").read_text().strip()
    return hashlib.sha256(("session:" + key).encode()).digest()


def make_session(user_id: str) -> str:
    exp = str(int(time.time()) + SESSION_SECONDS)
    sig = hmac.new(_secret(), f"{user_id}|{exp}".encode(), hashlib.sha256).hexdigest()
    return f"{user_id}|{exp}|{sig}"


def read_session(value: str | None) -> str | None:
    try:
        user_id, exp, sig = (value or "").split("|")
    except ValueError:
        return None
    good = hmac.new(_secret(), f"{user_id}|{exp}".encode(), hashlib.sha256).hexdigest()
    return user_id if hmac.compare_digest(sig, good) and int(exp) > time.time() else None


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
    from .config import settings
    if settings.auth != "local":
        return
    login = (os.environ.get("DOCS_ADMIN_LOGIN") or "").strip().lower()
    password = os.environ.get("DOCS_ADMIN_PASSWORD") or ""
    if login and password:
        u = session.scalars(select(User).where(User.login == login)).first()
        if u is None:
            u = User(name=login, login=login, is_admin=True)
            session.add(u)
        if not u.password_hash:
            if len(password) < 10:
                raise SystemExit("DOCS_ADMIN_PASSWORD needs at least 10 characters.")
            u.password_hash, u.is_admin, u.active = hash_password(password), True, True
        session.flush()
    if not session.scalars(select(User).where(User.is_admin.is_(True), User.active.is_(True), User.password_hash.is_not(None))).first():
        raise SystemExit("DOCS_AUTH=local needs an administrator who can sign in: set DOCS_ADMIN_LOGIN and DOCS_ADMIN_PASSWORD "
                         "in .env (used once, while that account has no password).")


def set_password_cli() -> None:
    """`python -m app.auth set-password <login>`: a new password for a person (forgotten admin password)."""
    import argparse
    import getpass
    from . import db
    ap = argparse.ArgumentParser(prog="python -m app.auth")
    ap.add_argument("command", choices=["set-password"])
    ap.add_argument("login")
    a = ap.parse_args()
    pw = getpass.getpass("New password (at least 10 characters): ")
    if len(pw) < 10 or pw != getpass.getpass("Again: "):
        raise SystemExit("Too short or not the same.")
    db.init()
    with db.SessionLocal() as session:
        u = session.scalars(select(User).where(User.login == a.login.strip().lower())).first()
        if u is None:
            raise SystemExit(f"No person with the login {a.login}.")
        u.password_hash, u.active = hash_password(pw), True
        from .service import audit
        audit(session, "cli", "user_password", None, {"login": u.login})
        session.commit()
    print(f"Password set for {u.login}.")


def seed(session) -> User:
    """First start: one admin person ('me') with a personal space; documents without a space go there."""
    from . import models as m
    admin = session.scalars(select(User).where(User.is_admin.is_(True)).order_by(User.created_at)).first()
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
    return admin


def current_user(session, request: Request | None) -> User:
    """Who is asking. Without sign-in (DOCS_AUTH=none) always the first admin."""
    if settings.auth == "none" or request is None:
        return session.scalars(select(User).where(User.is_admin.is_(True)).order_by(User.created_at)).first()
    uid = read_session(request.cookies.get(COOKIE))
    user = session.get(User, uid) if uid else None
    if user is None or not user.active:
        raise CommandError("Please sign in.", 401)
    return user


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
        raise CommandError("Not allowed for this space." if write else "Document not found.", 403 if write else 404)


def default_space(ctx: Context, wanted: str | None = None) -> str:
    if wanted:
        require(ctx, wanted, write=True)
        return wanted
    if ctx.user_id is None:
        return personal_space(ctx.session, seed(ctx.session)).id
    return personal_space(ctx.session, ctx.session.get(User, ctx.user_id)).id


def _admin(ctx: Context) -> User:
    u = ctx.session.get(User, ctx.user_id) if ctx.user_id else None
    if u is None or not u.is_admin:
        raise CommandError("Only an administrator may do this.", 403)
    return u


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
    auth: str
    spaces: list[SpaceOut]
    has_2fa: bool = False
    require_2fa: bool = False


class UserIn(s.BaseModel):
    id: str | None = None
    name: str
    login: str
    password: str | None = s.Field(None, description="Write only")
    is_admin: bool = False
    active: bool = True


class UserOut(s.BaseModel):
    id: str
    name: str
    login: str
    is_admin: bool
    active: bool
    has_password: bool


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


def me_out(session, user: User) -> MeOut:
    ids = readable(session, user.id)
    spaces = [_space_out(session, session.get(Space, i), user.id) for i in ids]
    spaces.sort(key=lambda x: (x.access != "owner", x.kind != "personal", x.name.lower()))
    from . import twofactor
    return MeOut(id=user.id, name=user.name, login=user.login, is_admin=user.is_admin, auth=settings.auth, spaces=spaces,
                 has_2fa=twofactor.has_second(session, user.id), require_2fa=twofactor.required() and settings.auth == "local")


# --- commands ---------------------------------------------------------------------------------------------------------

@command("me", "The asking person and the spaces they may read or write", input=s.Empty, output=MeOut, method="GET", path="/me")
def me(ctx: Context, p: s.Empty) -> MeOut:
    user = ctx.session.get(User, ctx.user_id) if ctx.user_id else seed(ctx.session)
    return me_out(ctx.session, user)


@command("user.list", "People (administrators only)", input=s.Empty, output=UserList, method="GET", path="/users")
def list_users(ctx: Context, p: s.Empty) -> UserList:
    _admin(ctx)
    return UserList(items=[UserOut(id=u.id, name=u.name, login=u.login, is_admin=u.is_admin, active=u.active, has_password=bool(u.password_hash))
                           for u in ctx.session.scalars(select(User).order_by(User.name))])


@command("user.save", "Create or change a person; each person gets a personal space", input=UserIn, output=UserOut,
         method="POST", path="/users", kind="propose")
def save_user(ctx: Context, p: UserIn) -> UserOut:
    _admin(ctx)
    from .service import audit
    u = ctx.session.get(User, p.id) if p.id else User()
    if p.id and u is None:
        raise CommandError("Person not found.", 404)
    other = ctx.session.scalars(select(User).where(User.login == p.login.strip().lower(), User.id != (p.id or ""))).first()
    if other:
        raise CommandError("This login is taken.", 409)
    u.name, u.login, u.is_admin, u.active = p.name.strip()[:120], p.login.strip().lower()[:120], p.is_admin, p.active
    if p.password:
        if len(p.password) < 10:
            raise CommandError("The password needs at least 10 characters.")
        u.password_hash = hash_password(p.password)
    ctx.session.add(u)
    ctx.session.flush()
    if not ctx.session.scalars(select(User).where(User.is_admin.is_(True), User.active.is_(True))).first():
        raise CommandError("At least one active administrator has to stay.", 409)
    personal_space(ctx.session, u).name = u.name
    audit(ctx.session, ctx.actor, "user_save", None, {"login": u.login, "admin": u.is_admin, "password_changed": bool(p.password)})
    return UserOut(id=u.id, name=u.name, login=u.login, is_admin=u.is_admin, active=u.active, has_password=bool(u.password_hash))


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


@command("space.member", "Give a person read or write access to a space (an entity or a personal space), or remove it",
         input=MemberIn, output=SpaceOut, method="POST", path="/spaces/{id}/members", kind="propose")
def set_member(ctx: Context, p: MemberIn) -> SpaceOut:
    from .service import audit
    sp = ctx.session.get(Space, p.id)
    if sp is None:
        raise CommandError("Space not found.", 404)
    me_user = ctx.session.get(User, ctx.user_id) if ctx.user_id else None
    owner = sp.kind == "personal" and sp.owner_id == ctx.user_id
    if not (owner or (me_user and me_user.is_admin) or (sp.kind == "entity" and sp.id in writable(ctx.session, ctx.user_id))):
        raise CommandError("Only the owner, a writing member or an administrator may share this space.", 403)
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


def login(session, p: LoginIn) -> User:
    u = session.scalars(select(User).where(User.login == p.login.strip().lower(), User.active.is_(True))).first()
    if u is None or not check_password(p.password, u.password_hash):
        time.sleep(0.5)
        raise CommandError("Login or password wrong.", 401)
    return u


def new_token() -> str:
    return secrets.token_urlsafe(32)


if __name__ == "__main__":
    set_password_cli()
