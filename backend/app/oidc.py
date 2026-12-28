"""Docs' own sign-in with OpenID Connect, next to the login card (owner 2026-12-23): Docs talks to the sign-in service
itself (Pocket ID, Authentik, Authelia, a company account), without a forward-auth proxy in front. Off unless
DOCS_OIDC_ISSUER is set; only with DOCS_AUTH=local. The login card and DOCS_AUTH_PROXY=authelia keep working.

- Authorization code flow with PKCE (S256), `state` and `nonce`. What belongs to a running sign-in lies encrypted in a
  short-lived cookie of this browser, so Docs keeps no table of started sign-ins.
- A person is recognised by issuer and `sub`, never by mail address or login: both can be changed at many services, and a
  stranger could take someone's account over with them. An existing person therefore connects their account themselves
  (`account.oidc_link`, with their Docs password); a login that is taken is never handed to a new identity.
- Unknown people are refused unless DOCS_OIDC_AUTOCREATE=1. Name, login and (verified) mail are taken once, when the
  person is created; afterwards Docs manages them.
- Groups as with DOCS_AUTH_PROXY=external: groups marked "members from the sign-in service" follow the groups claim, and
  DOCS_AUTH_ADMIN_GROUP makes administrators. Checked at every sign-in, so these sessions are short
  (DOCS_OIDC_SESSION_HOURS). An administrator made in Docs stays one: only a role that came from the service ends with it."""
import base64
import hashlib
import json
import logging
import os
import secrets
import threading
import time
from datetime import datetime
from typing import Any
from urllib.parse import quote_plus, urlencode, urlparse

import httpx
import jwt
from cryptography.fernet import InvalidToken
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column

from . import auditlog, auth, tokens
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings
from .db import Base
from .models import _uuid, now

log = logging.getLogger("docs.oidc")
FLOW_COOKIE = "docs_oidc"
FLOW_PATH = "/api/v1/auth/oidc"
FLOW_SECONDS = 10 * 60
CACHE_SECONDS = 3600
# Signatures with a key pair only: `none` and the HMAC family (signed with the client secret) are never accepted.
ALGORITHMS = ["RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512", "EdDSA"]


class OidcIdentity(Base):
    """An account at the sign-in service that signs a person in: the issuer and its fixed id of the account (`sub`)."""
    __tablename__ = "oidc_identity"
    __table_args__ = (UniqueConstraint("issuer", "subject"), UniqueConstraint("user_id", "issuer"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"))
    issuer: Mapped[str] = mapped_column(String(300))
    subject: Mapped[str] = mapped_column(String(255))
    admin_given: Mapped[bool | None] = mapped_column(Boolean)  # administrator through DOCS_AUTH_ADMIN_GROUP, not made in Docs
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --- settings -----------------------------------------------------------------------------------------------------

def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def issuer() -> str:
    return _env("DOCS_OIDC_ISSUER")


def enabled() -> bool:
    return bool(issuer()) and settings.auth == "local"


def service_name() -> str:
    """What the button says: DOCS_OIDC_NAME, else the host of the service."""
    return _env("DOCS_OIDC_NAME", urlparse(issuer()).hostname or "OpenID Connect")[:60]


def _client_secret() -> str:
    path = _env("DOCS_OIDC_CLIENT_SECRET_FILE")
    if path and not _env("DOCS_OIDC_CLIENT_SECRET"):
        try:
            with open(path, encoding="utf-8") as fh:
                return fh.read().strip()
        except OSError as exc:
            log.error("DOCS_OIDC_CLIENT_SECRET_FILE cannot be read: %s", exc)
    return _env("DOCS_OIDC_CLIENT_SECRET")


def autocreate() -> bool:
    return _env("DOCS_OIDC_AUTOCREATE", "0") == "1"


def session_seconds() -> int:
    try:
        hours = int(_env("DOCS_OIDC_SESSION_HOURS", "12"))
    except ValueError:
        hours = 12
    return max(1, min(hours, 30 * 24)) * 3600


def _secure_url(url: str) -> bool:
    u = urlparse(url)
    return bool(u.hostname) and (u.scheme == "https" or (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1")))


def check_setup() -> None:
    """At start: a half or contradictory setup stops Docs with a clear message instead of a button that cannot work."""
    if not issuer():
        return
    from . import authelia
    if settings.auth != "local":
        raise SystemExit("DOCS_OIDC_ISSUER needs DOCS_AUTH=local: the OpenID Connect sign-in stands next to the login card.")
    if authelia.proxy_mode() == "external":
        raise SystemExit("DOCS_OIDC_ISSUER and DOCS_AUTH_PROXY=external exclude each other: only one sign-in service may name the "
                         "people. Remove one of them from .env.")
    if not _secure_url(issuer()):
        raise SystemExit("DOCS_OIDC_ISSUER has to be an https:// address (http only for localhost).")
    if not _env("DOCS_OIDC_CLIENT_ID"):
        raise SystemExit("DOCS_OIDC_ISSUER needs DOCS_OIDC_CLIENT_ID: the id the sign-in service gave Docs.")


# --- the service: its addresses and keys --------------------------------------------------------------------------

_cache: dict[str, tuple[float, dict]] = {}
_cache_lock = threading.Lock()


def _failed(why: str) -> CommandError:
    log.warning("OpenID Connect: %s", why)
    return CommandError("The sign-in service did not answer as expected; the server log says why.", 502, code="oidc_failed")


def _request(method: str, url: str, **kw) -> dict:
    """JSON from the sign-in service. The address comes from the server's own settings, not from a person, so internal
    addresses are allowed; redirects are not followed."""
    if not _secure_url(url):
        raise _failed(f"{url} is not an https:// address")
    try:
        with httpx.Client(timeout=10, follow_redirects=False) as c:
            r = c.request(method, url, headers={"Accept": "application/json", **kw.pop("headers", {})}, **kw)
        data = r.json() if r.content else {}
    except (httpx.HTTPError, ValueError) as exc:
        raise _failed(f"{method} {url}: {type(exc).__name__}: {exc}") from exc
    if r.status_code != 200 or not isinstance(data, dict):
        reason = data.get("error") if isinstance(data, dict) else None
        raise _failed(f"{method} {url} answered {r.status_code} {str(reason or '')[:200]}")
    return data


def _cached(url: str, max_age: float = CACHE_SECONDS) -> dict:
    with _cache_lock:
        hit = _cache.get(url)
    if hit and time.monotonic() - hit[0] < max_age:
        return hit[1]
    data = _request("GET", url)
    with _cache_lock:
        _cache[url] = (time.monotonic(), data)
    return data


def provider() -> dict:
    """The service's own description (discovery). Its issuer must be the configured one; a trailing slash does not matter."""
    meta = _cached(issuer().rstrip("/") + "/.well-known/openid-configuration")
    if str(meta.get("issuer", "")).rstrip("/") != issuer().rstrip("/"):
        raise _failed(f"the service calls itself {meta.get('issuer')!r}, DOCS_OIDC_ISSUER is {issuer()!r}")
    if len(meta["issuer"]) > 300 or not all(_secure_url(str(meta.get(k, ""))) for k in ("authorization_endpoint", "token_endpoint", "jwks_uri")):
        raise _failed("its description lacks an https:// address for sign-in, tokens or keys")
    return meta


def _scopes(meta: dict) -> str:
    """DOCS_OIDC_SCOPES, else openid, profile and email, and `groups` when the service knows it (others refuse it)."""
    offered = meta.get("scopes_supported")
    groups = " groups" if isinstance(offered, list) and "groups" in offered else ""
    return _env("DOCS_OIDC_SCOPES", "openid profile email" + groups)


def _signing_key(meta: dict, token: str) -> Any:
    header = jwt.get_unverified_header(token)
    if header.get("alg") not in ALGORITHMS:
        raise jwt.InvalidAlgorithmError(f"algorithm {header.get('alg')!r}")
    for max_age in (CACHE_SECONDS, 10):  # an unknown key: the service may have changed its keys, so ask once more
        keys = [k for k in _cached(meta["jwks_uri"], max_age).get("keys") or [] if isinstance(k, dict) and k.get("use", "sig") == "sig"]
        if header.get("kid") is not None:
            keys = [k for k in keys if k.get("kid") == header["kid"]]
        if len(keys) == 1:
            return jwt.PyJWK(keys[0], algorithm=header["alg"]).key
    raise jwt.InvalidKeyError("no matching key at the service")


def _id_claims(meta: dict, token: str, nonce: str) -> dict:
    client = _env("DOCS_OIDC_CLIENT_ID")
    try:
        claims = jwt.decode(token, _signing_key(meta, token), algorithms=ALGORITHMS, audience=client, issuer=meta["issuer"], leeway=60,
                            options={"require": ["exp", "iat", "iss", "aud", "sub"]})
    except jwt.PyJWTError as exc:
        raise _failed(f"the ID token is not valid: {exc}") from exc
    if not tokens.ascii_equal(claims.get("nonce"), nonce):
        raise _failed("the ID token belongs to another sign-in (nonce)")
    if claims.get("azp", client) != client:
        raise _failed("the ID token was issued to another client (azp)")
    if not claims["sub"] or len(claims["sub"]) > 255:
        raise _failed("the ID token names no usable account (sub)")
    return claims


def _claims(meta: dict, code: str, flow: dict) -> dict:
    """The code for an ID token, checked, with what only the userinfo address tells (groups and mail at some services)."""
    client, secret = _env("DOCS_OIDC_CLIENT_ID"), _client_secret()
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": flow["uri"], "code_verifier": flow["verifier"]}
    kw: dict[str, Any] = {}
    methods = meta.get("token_endpoint_auth_methods_supported") or ["client_secret_basic"]
    if secret and "client_secret_basic" in methods:
        kw["auth"] = (quote_plus(client), quote_plus(secret))  # RFC 6749, 2.3.1: form-encoded first
    else:
        form["client_id"] = client
        if secret:
            form["client_secret"] = secret
    answer = _request("POST", meta["token_endpoint"], data=form, **kw)
    claims = _id_claims(meta, str(answer.get("id_token") or ""), flow["nonce"])
    if meta.get("userinfo_endpoint") and answer.get("access_token"):
        info = _request("GET", meta["userinfo_endpoint"], headers={"Authorization": f"Bearer {answer['access_token']}"})
        if info.get("sub") != claims["sub"]:
            raise _failed("userinfo speaks of another account")
        claims = {**info, **claims}
    return claims


# --- one sign-in: from the button to the person -------------------------------------------------------------------

def app_path(to: str | None) -> str:
    """Where to go afterwards: only a page of the app itself."""
    to = to or "/"
    if not to.startswith("/") or to.startswith(("//", "/\\", "/api/", "/mcp", "/docs")) or "\\" in to or not to.isprintable():
        return "/"
    return to[:2000]


def begin(redirect_uri: str, to: str | None, link_user: str | None = None) -> tuple[str, str]:
    """(address at the service, value of the flow cookie)."""
    from .mail import encrypt
    meta = provider()
    verifier = secrets.token_urlsafe(48)
    flow = {"purpose": "oidc", "state": secrets.token_urlsafe(24), "nonce": secrets.token_urlsafe(24), "verifier": verifier, "uri": redirect_uri,
            "to": app_path(to), "link": link_user, "at": time.time()}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    query = urlencode({"response_type": "code", "client_id": _env("DOCS_OIDC_CLIENT_ID"), "redirect_uri": redirect_uri, "scope": _scopes(meta),
                       "state": flow["state"], "nonce": flow["nonce"], "code_challenge": challenge, "code_challenge_method": "S256"})
    url = meta["authorization_endpoint"]
    return f"{url}{'&' if '?' in url else '?'}{query}", encrypt(json.dumps(flow))


def read_flow(cookie: str | None) -> dict | None:
    from .mail import _fernet
    try:
        flow = json.loads(_fernet().decrypt((cookie or "").encode(), ttl=FLOW_SECONDS))
    except (InvalidToken, ValueError):
        return None
    return flow if isinstance(flow, dict) and flow.get("purpose") == "oidc" else None


def finish(session, flow: dict | None, state: str, code: str, error: str, iss: str) -> auth.User:
    """The way back from the service: the person who signed in (or who connected their account)."""
    if flow is None or not tokens.ascii_equal(state, flow["state"]):
        raise CommandError("This sign-in has expired; please try again.", 400, code="oidc_expired")
    if error:
        log.info("OpenID Connect: the service answered %r", error[:200])
        raise CommandError("The sign-in was cancelled at the sign-in service.", 400, code="oidc_cancelled")
    meta = provider()
    if iss and iss != meta["issuer"]:  # RFC 9207: the answer of another service
        raise _failed("the answer came from another service (iss)")
    claims = _claims(meta, code, flow)
    row = session.scalars(select(OidcIdentity).where(OidcIdentity.issuer == meta["issuer"], OidcIdentity.subject == claims["sub"])).first()
    try:
        row = _link(session, row, meta["issuer"], claims["sub"], flow) if flow.get("link") else row or _create(session, meta["issuer"], claims)
        user = auth.user_of(session, row.user_id)
        if not user.active:
            raise CommandError("This account is switched off.", 403, code="inactive")
        row.last_at = now()
        _follow_groups(session, user, row, claims)
        session.flush()
    except IntegrityError as exc:  # the same account in two windows at once
        session.rollback()
        raise CommandError("This sign-in has expired; please try again.", 409, code="oidc_expired") from exc
    return user


def _link(session, row: OidcIdentity | None, iss: str, sub: str, flow: dict) -> OidcIdentity:
    user = auth.user_of(session, flow["link"])
    since = auth._aware(user.sessions_valid_since)
    if since is not None and since.timestamp() > flow["at"]:  # a password reset or "sign out everywhere" meanwhile
        raise CommandError("This sign-in has expired; please try again.", 400, code="oidc_expired")
    if row is not None and row.user_id != user.id:
        raise CommandError("This account already signs in another person of Docs.", 409, code="oidc_linked_elsewhere")
    if row is None:
        row = session.scalars(select(OidcIdentity).where(OidcIdentity.issuer == iss, OidcIdentity.user_id == user.id)).first()
        if row is None:
            row = OidcIdentity(user_id=user.id, issuer=iss)
            session.add(row)
        row.subject = sub
    auditlog.audit(session, user.login, "oidc_link", None, {"issuer": iss})
    return row


def _create(session, iss: str, claims: dict) -> OidcIdentity:
    if not autocreate():
        raise CommandError("This account is not connected to a person in Docs.", 403, code="oidc_unknown")
    mail = str(claims.get("email") or "").strip()[:200] if claims.get("email_verified") is True else ""
    login = str(claims.get("preferred_username") or mail or claims["sub"]).strip().lower()[:120]
    if not login or not login.isprintable():
        raise _failed("the service names no usable login (preferred_username)")
    if session.scalars(select(auth.User.id).where(auth.User.login == login)).first():
        raise CommandError("A person with this login exists already: sign in with the password and connect the account in the settings.", 409,
                           code="oidc_login_taken")
    # Mail to Docs is assigned to people by their address: never take one another person already has.
    if mail and session.scalars(select(auth.User.id).where(func.lower(auth.User.email) == mail.lower())).first():
        mail = ""
    user = auth.User(name=str(claims.get("name") or "").strip()[:120] or login, login=login, is_admin=False, email=mail or None)
    session.add(user)
    session.flush()
    auth.personal_space(session, user)
    from . import authelia, routing
    routing.ensure_drop_folder(session, user)
    row = OidcIdentity(user_id=user.id, issuer=iss, subject=claims["sub"])
    session.add(row)
    auditlog.audit(session, "oidc", "user_create", None, {"login": login})
    authelia.sync(session)  # written once the change is committed
    return row


def _follow_groups(session, user: auth.User, row: OidcIdentity, claims: dict) -> None:
    """A missing claim means no groups: some services leave it out for a person in none, and rights must end then."""
    raw = claims.get(_env("DOCS_OIDC_GROUPS_CLAIM", "groups"))
    groups = {str(g).strip() for g in (raw if isinstance(raw, list) else [raw] if isinstance(raw, str) else [])}
    auth.sync_groups(session, user, groups)
    admin_group = os.environ.get("DOCS_AUTH_ADMIN_GROUP", "docs-admins").strip()
    inside = bool(admin_group) and admin_group in groups
    if inside and not user.is_admin:
        user.is_admin, row.admin_given = True, True
    elif not inside and row.admin_given:
        others = session.scalar(select(func.count()).select_from(auth.User).where(auth.User.is_admin.is_(True), auth.User.active.is_(True),
                                                                                  auth.User.id != user.id))
        if user.is_admin and not others:
            log.warning("%s is no longer in %s at the sign-in service but stays administrator: the last active one", user.login, admin_group)
            return
        user.is_admin, row.admin_given = False, None
    else:
        return
    auditlog.audit(session, "oidc", "user_save", None, {"login": user.login, "admin": user.is_admin})


# --- what the app shows, connecting an account --------------------------------------------------------------------

class OidcState(BaseModel):
    name: str = Field(description="Name of the sign-in service (DOCS_OIDC_NAME)")
    linked: bool = Field(description="The person's account there is connected: it signs them in")


def state_of(session, user_id: str) -> OidcState | None:
    if not enabled():
        return None
    found = session.scalars(select(OidcIdentity.issuer).where(OidcIdentity.user_id == user_id)).all()
    return OidcState(name=service_name(), linked=any(i.rstrip("/") == issuer().rstrip("/") for i in found))


class OwnPasswordIn(BaseModel):
    password: str = Field(description="Write only: the person's own Docs password, again")


class LinkOut(BaseModel):
    url: str = Field(description="Open it in the same browser within 60 seconds: it leads to the sign-in service and back to the settings")


def _confirmed_person(ctx: Context, password: str) -> auth.User:
    if not enabled():
        raise CommandError("This Docs has no OpenID Connect sign-in.", 409, code="oidc_off")
    if ctx.how not in ("session", "proxy"):
        raise CommandError("Only a signed-in person can do this.", 403, code="people_only")
    user = auth.user_of(ctx.session, ctx.user_id)
    auth.verify_own_password(ctx.session, user, password, ctx.ip)
    return user


@command("account.oidc_link", "Connect my account at the sign-in service (OpenID Connect), so it signs me in: answers the address to "
         "open. Needs my Docs password", input=OwnPasswordIn, output=LinkOut, method="POST", path="/account/oidc-link", kind="write",
         tag="auth", people_only=True)
def link(ctx: Context, p: OwnPasswordIn) -> LinkOut:
    user = _confirmed_person(ctx, p.password)
    return LinkOut(url=f"{FLOW_PATH}/start?link={tokens.sign('oidc-link', user.id, seconds=60)}")


@command("account.oidc_unlink", "Disconnect my account at the sign-in service: it no longer signs me in. Needs my Docs password, "
         "which stays the way in", input=OwnPasswordIn, output=s.NoContent, method="POST", path="/account/oidc-unlink", kind="write",
         tag="auth", people_only=True)
def unlink(ctx: Context, p: OwnPasswordIn) -> s.NoContent:
    user = _confirmed_person(ctx, p.password)
    for row in ctx.session.scalars(select(OidcIdentity).where(OidcIdentity.user_id == user.id)):
        if row.issuer.rstrip("/") == issuer().rstrip("/"):
            ctx.session.delete(row)
    auditlog.audit(ctx.session, user.login, "oidc_unlink", None, {})
    return s.NoContent()
