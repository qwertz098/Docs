"""Service tokens and links of other apps (the ERP link of 2026-12-13, design by the MiniERP session; the app link of
every app since 2026-12-20).

An app such as MiniERP or Vereinsheim stores its files in Docs ("first the file into Docs, then the reference in the
app"). It does that with a service token of its own, not as a person:

- Where a token comes from: an administrator creates one under Administration › Apps (shown once, only its SHA-256 is
  stored, revocable), or the environment names it: DOCS_APP_TOKENS=erp:<token>[,plan:<token>…] (each at least 20
  characters; compared in constant time, never stored). The app name belongs to the token, never to a header.
- What it may do: only the commands in APP_COMMANDS, and only on documents of its own app (owner_app = the app name);
  everything else is refused (people-only commands with `people_only`, the rest with `app_scope`). Its documents live
  in a space of their own (kind `app`) that no person has rights on: Docs stores no rights on the app's records and
  asks the app whether a person may read one (applink.py).
- X-Docs-Actor: only together with a service token, and only for the audit log (`app:erp/kkrause`); it grants nothing.
  With the installation's DOCS_SERVICE_TOKEN it is cleaned and prefixed the same way (`service/kkrause`).

The other direction, Docs asking the app whether a person may read one of its records, is the app's link (address and
can-read token): from the environment or Administration › Apps (applink.py, commands app.link_set / app.link_remove).
"""
import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta

from pydantic import BaseModel, Field
from sqlalchemy import DateTime, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column

from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base
from .models import _uuid, now

PREFIX = "app_"
TOKEN_RE = re.compile(r"app_[A-Za-z0-9_-]{43}")
APP_RE = re.compile(r"[a-z][a-z0-9-]{1,19}")
ENV_MIN = 20
# Names no app may take: `docs` is the owner of Docs' own documents (a token named so would act on every one of them,
# review 6a), `system` the author of Docs' own jobs in the history.
RESERVED = frozenset({"docs", "system"})

# The commands a service token may run – each enforces "only documents of the token's own app" in its handler
# (documents._doc, documents._query_ids, quarantine._held, filing.add_document). Everything else is refused in
# commands.check before any handler runs.
APP_COMMANDS = frozenset({
    "document.upload", "document.add_version", "document.get", "document.list", "document.bind", "document.delete",
    "document.restore", "document.update", "document.tag", "document.page_image", "document.reread",
    "quarantine.list", "quarantine.release", "quarantine.discard", "file.inspect",
    "app.link_set",  # its own link only (owner's decision of 2026-12-20: the app registers itself)
    "app.readers_set",  # its own documents only (owner's decision of 2026-12-22)
})


class AppToken(Base):
    """A service token made under Administration › Apps. Only the SHA-256 (hex) of the token is stored."""
    __tablename__ = "app_token"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    app: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(80))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_by: Mapped[str | None] = mapped_column(String(120))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def env_tokens() -> dict[str, list[str]]:
    """DOCS_APP_TOKENS: app → tokens (`erp:<token>`, several comma separated). Entries with a bad or reserved app name
    or a token shorter than 20 characters are ignored (and listed by `env_problems`)."""
    out: dict[str, list[str]] = {}
    for item in os.environ.get("DOCS_APP_TOKENS", "").split(","):
        app, _, tok = item.strip().partition(":")
        app, tok = app.strip().lower(), tok.strip()
        if _env_ok(app, tok):
            out.setdefault(app, []).append(tok)
    return out


def _env_ok(app: str, tok: str) -> bool:
    return bool(APP_RE.fullmatch(app)) and app not in RESERVED and len(tok) >= ENV_MIN and tok.isascii() and "CHANGE_ME" not in tok


def env_problems() -> list[str]:
    bad = []
    for item in os.environ.get("DOCS_APP_TOKENS", "").split(","):
        if not item.strip():
            continue
        app, _, tok = item.strip().partition(":")
        if not _env_ok(app.strip().lower(), tok.strip()):
            bad.append(app.strip()[:20] or "?")
    return bad


def _env_match(token: str) -> str | None:
    """The app of a DOCS_APP_TOKENS token: every token compared, each in constant time (over their SHA-256, so the
    length does not tell either)."""
    want = _sha(token).encode()
    found = None
    for app, toks in env_tokens().items():
        for t in toks:
            if hmac.compare_digest(want, _sha(t).encode()) and found is None:
                found = app
    return found


def looks_like(token: str | None) -> bool:
    """Could this bearer be a service token (made here, or one of DOCS_APP_TOKENS)?"""
    if not token or not token.isascii():
        return False
    return token.startswith(PREFIX) or _env_match(token) is not None


def token_app(session, token: str | None) -> str | None:
    """The app of a service token, or None. Notes when a stored token was last used (at most once a minute)."""
    if not token or not token.isascii():
        return None
    app = _env_match(token)
    if app is not None:
        return app
    if not TOKEN_RE.fullmatch(token):
        return None
    row = session.scalars(select(AppToken).where(AppToken.token_hash == _sha(token))).first()
    if row is None:
        return None
    from .auth import _aware
    if row.last_used_at is None or _aware(row.last_used_at) < now() - timedelta(minutes=1):
        row.last_used_at = now()
        session.commit()
    return row.app


def actor(app: str, header: str | None) -> str:
    """The audit actor of a service-token request: `app:<app>`, plus the person or job the app names in X-Docs-Actor
    (`erp/kkrause` → `app:erp/kkrause`). The header only labels the entry; it grants nothing."""
    who = re.sub(r"[^\w.@/+-]", "", (header or "").strip())[:80]
    who = who.removeprefix(f"{app}/")
    return f"app:{app}/{who}" if who else f"app:{app}"


def service_actor(header: str | None) -> str:
    """The audit actor of a request with DOCS_SERVICE_TOKEN: `service`, plus the name a script gives in X-Docs-Actor,
    cleaned and prefixed like an app's (`kkrause` → `service/kkrause`). Never a person's bare login: the history must
    not show someone who did not act themselves (owner's decision of 2026-12-14)."""
    who = re.sub(r"[^\w.@/+-]", "", (header or "").strip())[:80].removeprefix("service/")
    return f"service/{who}" if who else "service"


def find_space(session, app: str) -> str | None:
    """The space of an app's documents, if it was made already."""
    from . import auth
    q = select(auth.Space.id).where(auth.Space.kind == "app", auth.Space.name == app.upper()).order_by(auth.Space.id)
    return session.scalars(q).first()


def app_space(session, app: str) -> str:
    """The space of an app's documents (kind `app`, made on first use). No person has rights on it: persons read
    its documents only when the app says yes (applink.py)."""
    from sqlalchemy.exc import IntegrityError

    from . import auth, db
    found = find_space(session, app)
    if found is not None:
        return found
    # made and committed on its own: a refused or quarantined first upload rolls the caller's transaction back, and the
    # quarantine entry (written on its own, auditlog.audit_now) must not wait for or depend on it. Two first uploads at
    # once: the unique index (db.UNIQUE_INDEXES) lets one space in, the other upload takes that one.
    with db.SessionLocal() as own:
        sp = auth.Space(name=app.upper(), kind="app")
        own.add(sp)
        try:
            own.commit()
            return sp.id
        except IntegrityError:
            own.rollback()
            found = find_space(own, app)
            if found is None:
                raise
            return found


# --- groups that read an app's documents (owner's decision of 2026-12-22) ---------------------------------------------

READERS = "app_readers:"  # one setting per app: {"allow": true} once the app lets administrators give groups read access


def lets_groups_read(session, app: str) -> bool:
    """Has the app said that Docs' administrators may give groups read access to all of its documents
    (`app.readers_set`)? No by default: then only the app's own answer counts (the ERP)."""
    from .models import Setting
    row = session.get(Setting, READERS + app)
    return bool(row is not None and isinstance(row.value, dict) and row.value.get("allow") is True)


def reader_spaces(session) -> dict[str, str]:
    """app → its space, for the apps that let groups read (`lets_groups_read`) and have a space."""
    from . import auth
    from .models import Setting
    apps = [r.key.removeprefix(READERS) for r in session.scalars(select(Setting).where(Setting.key.like(READERS.replace("_", r"\_") + "%", escape="\\")))
            if isinstance(r.value, dict) and r.value.get("allow") is True]
    if not apps:
        return {}
    spaces = {name.lower(): i for i, name in session.execute(select(auth.Space.id, auth.Space.name).where(auth.Space.kind == "app"))}
    return {a: spaces[a] for a in sorted(apps) if a in spaces}


def read_through_groups(session, user_id: str | None) -> set[str]:
    """Apps whose documents this person reads through a group: the app lets groups read, an administrator gave the
    group read access to the app's space. Computed on every request, so a change counts at once."""
    from . import auth
    spaces = reader_spaces(session) if user_id else {}
    if not spaces:
        return set()
    granted = set(session.scalars(select(auth.GroupAccess.space_id).join(auth.GroupMember, auth.GroupMember.group_id == auth.GroupAccess.group_id)
                                  .where(auth.GroupMember.user_id == user_id, auth.GroupAccess.space_id.in_(spaces.values()))))
    return {a for a, sid in spaces.items() if sid in granted}


def admin_form() -> bool:
    """DOCS_APP_LINKS_ADMIN=1: administrators may set apps' links under Administration › Apps. Off by default (owner's
    decision of 2026-12-20, „App meldet sich selbst an“): an app registers its own link with its service token, so no
    Docs administrator can point an app's link at a server that says yes to everything."""
    return os.environ.get("DOCS_APP_LINKS_ADMIN", "").strip() == "1"


def notify_admins(session, actor: str, key: str, app: str, lines: list[str]) -> None:
    """Tell the administrators – all but the one who acted – that an app's link was set or a token made for it."""
    from sqlalchemy import select as sel

    from . import auth, notify
    who = actor.split(":", 1)[-1]
    admins = [u.id for u in session.scalars(sel(auth.User).where(auth.User.is_admin.is_(True), auth.User.active.is_(True)))
              if u.login != who]
    if not admins:
        return
    try:
        notify.send(session, admins, lambda lang: notify.Note(subject=notify.text(key, lang, app), lines=lines,
                                                              url=notify.base_url() + "/admin/apps", lang=lang))
    except Exception as exc:  # noqa: BLE001  a broken channel must not undo the change
        import logging
        logging.getLogger("docs.apps").warning("app notification: %s", exc)


def bind_hours() -> float:
    """DOCS_APP_BIND_HOURS: one grace period for every app (an app that needs longer confirms later: a late bind brings
    the document back)."""
    try:
        return max(0.1, float(os.environ.get("DOCS_APP_BIND_HOURS", "24")))
    except ValueError:
        return 24.0


# --- Administration › Apps -------------------------------------------------------------------------------------------------

class AppTokenOut(BaseModel):
    id: str
    app: str
    name: str
    created_at: datetime
    created_by: str | None = None
    last_used_at: datetime | None = None


class AppLinkOut(BaseModel):
    app: str
    url: str | None = Field(None, description="The app's address; Docs asks {url}/api/v1/docs/can-read")
    token: bool = Field(False, description="Docs has a can-read token for the app (never shown)")
    asks: bool = Field(False, description="Docs asks this app for persons: address and token set and sign-in on")
    source: str = Field(description="env (DOCS_APP_<NAME>_URL / _CAN_READ_TOKEN, changed only there) or settings (Administration › Apps)")
    env_url: str = Field(description="The environment variable of the address, e.g. DOCS_APP_ERP_URL")
    env_token: str = Field(description="The environment variable of the token, e.g. DOCS_APP_ERP_CAN_READ_TOKEN")
    by: str | None = None
    at: str | None = None
    plain_external: bool = Field(False, description="The address is plain http:// to a host outside the own network: token and logins "
                                 "travel unencrypted")
    shadowed: bool = Field(False, description="A link is also stored under Administration › Apps but not used, because the "
                           "environment sets this app (remove it with app.link_remove)")


class AppStatus(BaseModel):
    tokens: list[AppTokenOut]
    env_apps: list[str] = Field(description="Apps with a token in DOCS_APP_TOKENS (the tokens themselves are never shown)")
    env_problems: list[str] = Field([], description="Entries of DOCS_APP_TOKENS that are ignored (bad or reserved name such as docs, "
                                    "too short, CHANGE_ME)")
    links: list[AppLinkOut] = Field([], description="Where Docs asks each app whether a person may read one of its documents")
    link_problems: list[str] = Field([], description="Environment variables of app links that are ignored (bad or reserved app name, "
                                     "no http(s) address)")
    erp_attached: bool = Field(False, description="The app erp has an address: Docs is the ERP's file service, mail comes through "
                               "the ERP (no own mailboxes)")
    mailboxes: int = Field(0, description="Docs' own mailboxes: not fetched while Docs is the ERP's file service")
    admin_form: bool = Field(False, description="DOCS_APP_LINKS_ADMIN=1: administrators may set links here; otherwise each app "
                             "registers its own link with its service token")
    no_sign_in: bool = Field(False, description="DOCS_AUTH=none: Docs never asks an app for a person, only the app's own token reads "
                             "its documents")
    bind_hours: float = Field(description="DOCS_APP_BIND_HOURS: unbound app documents go to the trash after this time")
    documents: dict[str, int] = Field({}, description="Documents per app (not in the trash)")
    readers: dict[str, list[str]] = Field({}, description="Apps that let administrators give groups read access to their documents "
                                          "(app.readers_set), with the names of the groups that have it")
    unbound: dict[str, int] = Field({}, description="Of them not bound yet (document.bind)")


def token_problem(token: str) -> str | None:
    """Why a can-read token cannot be used, or None: at least ENV_MIN printable ASCII characters without spaces (it goes
    into an HTTP header), not the CHANGE_ME placeholder."""
    if len(token) < ENV_MIN or not token.isascii() or not token.isprintable() or " " in token or "CHANGE_ME" in token:
        return f"at least {ENV_MIN} characters, no spaces, not CHANGE_ME"
    return None


def _app_name(raw: str) -> str:
    app = raw.strip().lower()
    if not APP_RE.fullmatch(app) or app in RESERVED:
        raise CommandError("App name: lower case letters, digits and '-', 2 to 20 characters, not 'docs' or 'system'.", 400, code="bad_app")
    return app


class AppTokenIn(BaseModel):
    app: str = Field("erp", description="The app's name (lower case letters, digits, '-'; e.g. erp, vereinsheim)")
    name: str = Field(min_length=1, max_length=80, description="A label, e.g. 'MiniERP production'")


class AppTokenCreated(AppTokenOut):
    token: str = Field(description="The token, shown only now: give it to the app as Authorization: Bearer")


class AppTokenIdIn(BaseModel):
    id: str


def _out(t: AppToken) -> AppTokenOut:
    return AppTokenOut(id=t.id, app=t.app, name=t.name, created_at=t.created_at, created_by=t.created_by, last_used_at=t.last_used_at)


def _link_out(ln, closed: bool, shadowed: bool = False) -> AppLinkOut:
    from urllib.parse import urlsplit

    from . import ai, applink
    plain = bool(ln.url) and urlsplit(ln.url).scheme == "http" and ai.is_external(ln.url)
    return AppLinkOut(app=ln.app, url=ln.url or None, token=bool(ln.token and "CHANGE_ME" not in ln.token),
                      asks=applink.usable(ln) and not closed, source=ln.source, env_url=applink.env_var(ln.app, "URL"),
                      env_token=applink.env_var(ln.app, "CAN_READ_TOKEN"), by=ln.by, at=ln.at, plain_external=plain,
                      shadowed=shadowed)


@command("app.status", "Administration › Apps: service tokens of other apps, where Docs asks each app who may read its documents "
         "(app links) and the apps' documents (administrators, people only)", input=s.Empty, output=AppStatus, method="GET",
         path="/apps", admin=True, people_only=True)
def status(ctx: Context, p: s.Empty) -> AppStatus:
    from sqlalchemy import func

    from . import applink, models as m
    rows = ctx.session.scalars(select(AppToken).order_by(AppToken.app, AppToken.created_at))
    live = (m.Document.owner_app != "docs", m.Document.deleted_at.is_(None))
    docs = dict(ctx.session.execute(select(m.Document.owner_app, func.count()).where(*live).group_by(m.Document.owner_app)).all())
    unbound = dict(ctx.session.execute(select(m.Document.owner_app, func.count()).where(*live, m.Document.bound_at.is_(None))
                                       .group_by(m.Document.owner_app)).all())
    closed = applink.persons_closed()
    _, link_bad = applink.env_links()
    hidden = set(applink.shadowed(ctx.session))
    boxes = ctx.session.scalar(select(func.count()).select_from(m.Mailbox)) or 0
    from . import auth
    readers = {a: list(ctx.session.scalars(select(auth.Group.name).join(auth.GroupAccess, auth.GroupAccess.group_id == auth.Group.id)
                                           .where(auth.GroupAccess.space_id == sid).order_by(auth.Group.name)))
               for a, sid in reader_spaces(ctx.session).items()}
    return AppStatus(tokens=[_out(t) for t in rows], env_apps=sorted(env_tokens()), env_problems=env_problems(),
                     links=[_link_out(ln, closed, ln.app in hidden) for ln in applink.links(ctx.session).values()],
                     link_problems=link_bad, erp_attached=applink.erp_attached(ctx.session), mailboxes=int(boxes),
                     admin_form=admin_form(), no_sign_in=closed,
                     bind_hours=bind_hours(), readers=readers,
                     documents={k: int(v) for k, v in docs.items()}, unbound={k: int(v) for k, v in unbound.items()})


@command("app.token_create", "Create a service token for an app (shown once; administrators, people only)", input=AppTokenIn,
         output=AppTokenCreated, method="POST", path="/apps/tokens", kind="write", admin=True, people_only=True)
def create_token(ctx: Context, p: AppTokenIn) -> AppTokenCreated:
    from .auditlog import audit
    app = _app_name(p.app)
    token = PREFIX + secrets.token_urlsafe(32)
    row = AppToken(app=app, name=p.name.strip()[:80], token_hash=_sha(token), created_by=ctx.actor[:120])
    ctx.session.add(row)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "app_token_create", None, {"app": app, "name": row.name, "id": row.id})
    notify_admins(ctx.session, ctx.actor, "app_token_create", app, [row.name, ctx.actor])
    return AppTokenCreated(**_out(row).model_dump(), token=token)


@command("app.token_revoke", "Revoke a service token (it stops working at once; administrators, people only)", input=AppTokenIdIn,
         output=s.NoContent, method="POST", path="/apps/tokens/{id}/revoke", kind="write", admin=True, people_only=True)
def revoke_token(ctx: Context, p: AppTokenIdIn) -> s.NoContent:
    from .auditlog import audit
    row = ctx.session.get(AppToken, p.id)
    if row is None:
        raise CommandError("Token not found.", 404, code="not_found")
    ctx.session.execute(delete(AppToken).where(AppToken.id == row.id))
    audit(ctx.session, ctx.actor, "app_token_revoke", None, {"app": row.app, "name": row.name, "id": row.id})
    return s.NoContent()


# --- app links: where Docs asks an app who may read its documents (applink.py) ---------------------------------------

class AppLinkIn(BaseModel):
    app: str = Field("", description="The app's name, as its documents carry it in owner_app (e.g. erp, vereinsheim); with a service "
                     "token empty or the token's own app")
    url: str = Field(min_length=1, max_length=500, description="The app's address, e.g. http://minierp:8000; Docs asks "
                     "{url}/api/v1/docs/can-read")
    token: str | None = Field(None, max_length=500, description="Docs' bearer token for the app's can-read endpoint (from the app; at "
                              "least 20 characters). Empty keeps the stored one – only while the address stays the same")


class AppLinkIdIn(BaseModel):
    app: str


def _env_refused(app: str) -> CommandError:
    from . import applink
    return CommandError(f"The link of {app} is set in the server's environment ({applink.env_var(app, 'URL')}); change it there.", 409,
                        code="env_link")


@command("app.link_set", "Set where Docs asks an app whether a person may read one of its documents: its address and Docs' "
         "can-read token for it (stored encrypted, never shown again). The app registers its own link with its service token; "
         "administrators only when DOCS_APP_LINKS_ADMIN=1 (people only)", input=AppLinkIn, output=AppLinkOut,
         method="POST", path="/apps/links", kind="write", admin=True, people_only=True)
def set_link(ctx: Context, p: AppLinkIn) -> AppLinkOut:
    from . import applink
    from .auditlog import audit
    from .mail import encrypt
    from .models import Setting
    if ctx.how == "app":  # the app itself: only its own link
        app = _app_name(p.app or ctx.app or "")
        if app != ctx.app:
            raise CommandError("A service token sets only its own app's link.", 403, code="app_scope")
    else:
        if not admin_form():
            raise CommandError("Each app registers its own link with its service token; set DOCS_APP_LINKS_ADMIN=1 to set links here.",
                               403, code="links_by_app")
        app = _app_name(p.app)
    envs, _ = applink.env_links()
    if app in envs:
        raise _env_refused(app)
    url = p.url.strip().rstrip("/")
    why = applink.url_problem(url)
    if why:
        raise CommandError(f"App address: {why}.", 400, code="bad_url")
    token = (p.token or "").strip()
    if token and (why := token_problem(token)):
        raise CommandError(f"Can-read token: {why}.", 400, code="bad_token")
    # one setting per app: two administrators saving links of two apps at once do not lose one; on PostgreSQL the row
    # of this app is locked while it is read and written
    key = applink.SETTING + app
    row = ctx.session.get(Setting, key, with_for_update=True)
    old = dict(row.value) if row is not None and isinstance(row.value, dict) else None
    if not token:
        # the stored token goes only to the address it was given for: a new address needs it again (else an
        # administrator could send the app's token to an address of their choice)
        if old is None or not old.get("token_enc") or str(old.get("url") or "").rstrip("/") != url:
            raise CommandError("Enter the can-read token the app gave for Docs (needed again when the address changes).", 400,
                               code="token_needed")
        token_enc = old["token_enc"]
    else:
        token_enc = encrypt(token)
    value = {"url": url, "token_enc": token_enc, "by": ctx.actor[:120], "at": now().isoformat()}
    if row is None:
        ctx.session.add(Setting(key=key, value=value))
    else:
        row.value = value
    audit(ctx.session, ctx.actor, "app_link_set", None, {"app": app, "url": url, "token_changed": bool(token), "new": old is None})
    if old is None or old.get("url") != url or token:
        notify_admins(ctx.session, ctx.actor, "app_link_set", app, [url, ctx.actor])
    ctx.session.flush()  # cached answers need no clearing: the link's fingerprint is in their key (applink.check)
    ln = applink.link(app, ctx.session)
    assert ln is not None
    return _link_out(ln, applink.persons_closed())


@command("app.link_remove", "Remove an app's link stored under Administration › Apps: Docs no longer asks the app (no person reads its "
         "documents in Docs); when the environment sets the app, this removes the stored link that is not used (administrators, "
         "people only)", input=AppLinkIdIn, output=s.NoContent, method="POST", path="/apps/links/{app}/remove", kind="write", admin=True,
         people_only=True)
def remove_link(ctx: Context, p: AppLinkIdIn) -> s.NoContent:
    from . import applink
    from .auditlog import audit
    from .models import Setting
    app = p.app.strip().lower()
    row = ctx.session.get(Setting, applink.SETTING + app, with_for_update=True) if APP_RE.fullmatch(app) else None
    if row is None:
        envs, _ = applink.env_links()
        if app in envs:
            raise _env_refused(app)
        raise CommandError("No link for this app.", 404, code="not_found")
    old = row.value if isinstance(row.value, dict) else {}
    ctx.session.delete(row)
    audit(ctx.session, ctx.actor, "app_link_remove", None, {"app": app, "url": old.get("url")})
    ctx.session.flush()
    return s.NoContent()


class AppReadersIn(BaseModel):
    allow: bool = Field(description="true: Docs' administrators may give groups read access to all documents of this app "
                        "(space.group on the app's space); false: the rights given are removed, only the app's own answer (can-read) counts")


@command("app.readers_set", "The app says whether Docs' administrators may give groups read access to its documents (its own app "
         "only, service token only). Off by default. Nobody has access until an administrator gives it to a group",
         input=AppReadersIn, output=s.Ok, method="POST", path="/apps/readers", kind="write")
def set_readers(ctx: Context, p: AppReadersIn) -> s.Ok:
    from . import auth
    from .auditlog import audit
    from .models import Setting
    if ctx.how != "app" or not ctx.app:  # never a person: an administrator cannot open the ERP's documents this way
        raise CommandError("Only the app itself decides this (service token).", 403, code="app_only")
    if p.allow:
        app_space(ctx.session, ctx.app)  # so access can be given before the first document
    if lets_groups_read(ctx.session, ctx.app) != p.allow:
        row = ctx.session.get(Setting, READERS + ctx.app)
        if row is None:
            ctx.session.add(Setting(key=READERS + ctx.app, value={"allow": p.allow}))
        else:
            row.value = {"allow": p.allow}
        detail: dict = {"app": ctx.app, "allow": p.allow}
        if not p.allow:  # what an administrator gave ends here: allowing again starts with nobody
            detail["groups"] = auth.drop_group_access(ctx.session, ctx.app)
        audit(ctx.session, ctx.actor, "app_readers_set", None, detail)
        ctx.session.flush()
    return s.Ok()


class AppLinkTestOut(BaseModel):
    app: str
    result: str = Field(description="ok | no_link | unauthorized (401/403: wrong token) | status (another HTTP status) | shape "
                        "(not {allow: …}) | unreachable")


@command("app.link_test", "Test an app's link: ask it about a made-up record for the asking administrator and say whether it "
         "answered in the agreed form (administrators, people only)", input=AppLinkIdIn, output=AppLinkTestOut, method="POST",
         path="/apps/links/{app}/test", kind="write", admin=True, people_only=True)
def probe_link(ctx: Context, p: AppLinkIdIn) -> AppLinkTestOut:
    from . import applink
    from .auth import User
    app = p.app.strip().lower()
    ln = applink.link(app, ctx.session) if APP_RE.fullmatch(app) else None
    if ln is None:
        raise CommandError("No link for this app.", 404, code="not_found")
    who = ctx.session.get(User, ctx.user_id) if ctx.user_id else None
    return AppLinkTestOut(app=app, result=applink.probe(ln, who.login if who is not None else "docs-link-test"))
