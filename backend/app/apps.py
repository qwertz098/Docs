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
    no_sign_in: bool = Field(False, description="DOCS_AUTH=none: Docs never asks an app for a person, only the app's own token reads "
                             "its documents")
    bind_hours: float = Field(description="DOCS_APP_BIND_HOURS: unbound app documents go to the trash after this time")
    documents: dict[str, int] = Field({}, description="Documents per app (not in the trash)")
    unbound: dict[str, int] = Field({}, description="Of them not bound yet (document.bind)")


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


def _link_out(ln, closed: bool) -> AppLinkOut:
    from . import applink
    return AppLinkOut(app=ln.app, url=ln.url or None, token=bool(ln.token and "CHANGE_ME" not in ln.token),
                      asks=applink.usable(ln) and not closed, source=ln.source, env_url=applink.env_var(ln.app, "URL"),
                      env_token=applink.env_var(ln.app, "CAN_READ_TOKEN"), by=ln.by, at=ln.at)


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
    return AppStatus(tokens=[_out(t) for t in rows], env_apps=sorted(env_tokens()), env_problems=env_problems(),
                     links=[_link_out(ln, closed) for ln in applink.links(ctx.session).values()], link_problems=link_bad,
                     erp_attached=applink.erp_attached(ctx.session), no_sign_in=closed, bind_hours=bind_hours(),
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
    app: str = Field(description="The app's name, as its documents carry it in owner_app (e.g. erp, vereinsheim)")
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
         "can-read token for it (stored encrypted, never shown again; administrators, people only)", input=AppLinkIn, output=AppLinkOut,
         method="POST", path="/apps/links", kind="write", admin=True, people_only=True)
def set_link(ctx: Context, p: AppLinkIn) -> AppLinkOut:
    from . import applink
    from .auditlog import audit
    from .mail import encrypt
    from .models import Setting
    app = _app_name(p.app)
    envs, _ = applink.env_links()
    if app in envs:
        raise _env_refused(app)
    url = p.url.strip().rstrip("/")
    why = applink.url_problem(url)
    if why:
        raise CommandError(f"App address: {why}.", 400, code="bad_url")
    token = (p.token or "").strip()
    if token and (len(token) < ENV_MIN or not token.isascii() or not token.isprintable() or " " in token or "CHANGE_ME" in token):
        raise CommandError(f"Can-read token: at least {ENV_MIN} characters, no spaces, not CHANGE_ME.", 400, code="bad_token")
    row = ctx.session.get(Setting, applink.SETTING)
    stored = dict(row.value) if row is not None and isinstance(row.value, dict) else {}
    old = stored.get(app) if isinstance(stored.get(app), dict) else None
    if not token:
        # the stored token goes only to the address it was given for: a new address needs it again (else an
        # administrator could send the app's token to an address of their choice)
        if old is None or not old.get("token_enc") or str(old.get("url") or "").rstrip("/") != url:
            raise CommandError("Enter the can-read token the app gave for Docs (needed again when the address changes).", 400,
                               code="token_needed")
        token_enc = old["token_enc"]
    else:
        token_enc = encrypt(token)
    when = now().isoformat()
    stored[app] = {"url": url, "token_enc": token_enc, "by": ctx.actor[:120], "at": when}
    if row is None:
        ctx.session.add(Setting(key=applink.SETTING, value=stored))
    else:
        row.value = stored
    audit(ctx.session, ctx.actor, "app_link_set", None, {"app": app, "url": url, "token_changed": bool(token), "new": old is None})
    ctx.session.flush()
    applink.clear_cache(app)
    ln = applink.link(app, ctx.session)
    assert ln is not None
    return _link_out(ln, applink.persons_closed())


@command("app.link_remove", "Remove an app's link set under Administration › Apps: Docs no longer asks the app, so no person reads its "
         "documents in Docs (administrators, people only)", input=AppLinkIdIn, output=s.NoContent, method="POST",
         path="/apps/links/{app}/remove", kind="write", admin=True, people_only=True)
def remove_link(ctx: Context, p: AppLinkIdIn) -> s.NoContent:
    from . import applink
    from .auditlog import audit
    from .models import Setting
    app = p.app.strip().lower()
    envs, _ = applink.env_links()
    if app in envs:
        raise _env_refused(app)
    row = ctx.session.get(Setting, applink.SETTING)
    stored = dict(row.value) if row is not None and isinstance(row.value, dict) else {}
    if row is None or app not in stored:
        raise CommandError("No link for this app.", 404, code="not_found")
    old = stored.pop(app)
    row.value = stored
    audit(ctx.session, ctx.actor, "app_link_remove", None, {"app": app, "url": (old or {}).get("url") if isinstance(old, dict) else None})
    ctx.session.flush()
    applink.clear_cache(app)
    return s.NoContent()
