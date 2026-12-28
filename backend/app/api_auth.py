"""Signing in and out (DOCS_AUTH=local: the session cookie) and passwords. Setting and clearing the browser's sign-in
cookie and the redirects of a browser sign-in are routes (api.NOT_COMMANDS); changing and resetting passwords, the
sign-in service's notifications and the desktop app's sign-in ticket are commands (REST and MCP; people only where a
password is involved)."""
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import auditlog
from . import auth as auth_schemas
from . import schemas as s
from .api import client_ip
from .commands import CommandError, Context, command
from .config import settings
from .db import get_session

router = APIRouter(prefix="/api/v1")


def _local_host(request: Request) -> bool:
    return (request.url.hostname or "").strip("[]").lower() in ("localhost", "127.0.0.1", "::1")



@router.post("/auth/login", operation_id="auth.login", tags=["auth"],
             summary="Sign in with login and password (DOCS_AUTH=local); sets the session cookie. Over plain http only "
                     "on localhost or with DOCS_INSECURE_COOKIE=1 (code https_required)")
def login(body: auth_schemas.LoginIn, request: Request, session: Session = Depends(get_session)):
    from . import auth
    if not auth.cookies_here():
        raise CommandError("Sign-in happens at the sign-in service in front of Docs." if settings.auth == "proxy" else
                           "This Docs runs without sign-in.", 400, code="proxy_auth" if settings.auth == "proxy" else "no_auth")
    _need_https(request)
    user = auth.login(session, body, client_ip(request))
    resp = JSONResponse(auth.me_out(session, user, "session").model_dump(mode="json"))
    resp.set_cookie(auth.COOKIE, auth.make_session(session, user.id), max_age=auth.SESSION_SECONDS, httponly=True, samesite="strict",
                    secure=not settings.auth_insecure_cookie)
    auditlog.audit(session, user.login, "login", None, {})
    session.commit()
    return resp


@router.post("/auth/logout", operation_id="auth.logout", tags=["auth"],
             summary="Sign out: ends this session (all=1: every session of the person). DOCS_AUTH=proxy: answers the "
                     "sign-in service's logout address as `redirect`")
def logout(request: Request, all: bool = False, session: Session = Depends(get_session)):
    import os
    from . import auth
    redirect = None
    try:
        w = auth.who(session, request)
    except CommandError:
        w = None
    if w is not None and w.token:
        if all:
            auth.revoke(session, w.user.id)
        else:
            auth.end_session(session, w.token)
        session.commit()
    elif w is not None and all and w.how == "proxy":
        auth.revoke(session, w.user.id)
        session.commit()
    if w is not None and w.how == "proxy":  # signed in at the service in front: sign out there
        redirect = os.environ.get("DOCS_AUTH_LOGOUT_URL", "").strip() or None
    resp = JSONResponse({"ok": True, "redirect": redirect})
    resp.delete_cookie(auth.COOKIE)
    return resp


class OidcOption(BaseModel):
    name: str = Field(description="Name of the sign-in service, for the button")


class SignInOptions(BaseModel):
    password: bool = Field(description="Sign-in with login and password (auth.login)")
    oidc: OidcOption | None = Field(None, description="Sign-in with OpenID Connect: a browser starts it at /api/v1/auth/oidc/start; null: off")


@router.get("/auth/options", operation_id="auth.options", tags=["auth"], response_model=SignInOptions,
            summary="The ways to sign in that the login card offers (answers without sign-in)")
def sign_in_options():
    from . import auth, oidc
    return SignInOptions(password=auth.cookies_here(), oidc=OidcOption(name=oidc.service_name()) if oidc.enabled() else None)


def _need_https(request: Request) -> None:
    if request.url.scheme != "https" and not settings.auth_insecure_cookie and not _local_host(request):
        raise CommandError("Sign-in needs HTTPS: open Docs through its https:// address (Caddy or another reverse proxy). "
                           "Only for a test in a trusted network: DOCS_INSECURE_COOKIE=1.", 400, code="https_required")


def _oidc_problem(exc: CommandError, linking: bool):
    """Back to the app, which says in the person's language what went wrong."""
    from fastapi.responses import RedirectResponse
    from . import oidc
    resp = RedirectResponse(f"{'/settings' if linking else '/'}?signin_error={exc.code or 'oidc_failed'}", status_code=303,
                            headers={"Cache-Control": "no-store"})
    resp.delete_cookie(oidc.FLOW_COOKIE, path=oidc.FLOW_PATH)
    return resp


@router.get("/auth/oidc/start", include_in_schema=False)
def oidc_start(request: Request, to: str = "/", link: str = "", session: Session = Depends(get_session)):
    """The button of the login card: off to the sign-in service. With `link` (a ticket of account.oidc_link) the account
    there is connected to the person signed in here; the ticket alone is not enough, so nobody can be sent a link that
    connects their account to someone else."""
    from fastapi.responses import RedirectResponse
    from . import auth, oidc, tokens
    if not oidc.enabled():
        raise CommandError("Not available here.", 404, code="not_found")
    try:
        _need_https(request)
        user_id = None
        if link:
            ticket = tokens.verify("oidc-link", link, 1)
            try:
                w = auth.who(session, request)
            except CommandError:  # signed out meanwhile, or another browser
                w = None
            if ticket is None or w is None or w.how not in ("session", "proxy") or w.user.id != ticket[0]:
                raise CommandError("This sign-in has expired; please try again.", 400, code="oidc_expired")
            user_id, to = w.user.id, "/settings"
        url, flow = oidc.begin(str(request.base_url).rstrip("/") + oidc.FLOW_PATH + "/callback", to, user_id)
    except CommandError as exc:
        return _oidc_problem(exc, bool(link))
    resp = RedirectResponse(url, status_code=303, headers={"Cache-Control": "no-store"})
    # Lax: the way back is a navigation from the service's site, which a Strict cookie would not come along with
    resp.set_cookie(oidc.FLOW_COOKIE, flow, max_age=oidc.FLOW_SECONDS, path=oidc.FLOW_PATH, httponly=True, samesite="lax",
                    secure=not settings.auth_insecure_cookie)
    return resp


@router.get("/auth/oidc/callback", include_in_schema=False)
def oidc_callback(request: Request, code: str = "", state: str = "", error: str = "", iss: str = "", session: Session = Depends(get_session)):
    """The way back from the sign-in service: the normal Docs session (revocable, HttpOnly, SameSite=Strict)."""
    from fastapi.responses import RedirectResponse
    from . import auth, oidc
    if not oidc.enabled():
        raise CommandError("Not available here.", 404, code="not_found")
    flow = oidc.read_flow(request.cookies.get(oidc.FLOW_COOKIE))
    linking = bool(flow and flow.get("link"))
    try:
        user = oidc.finish(session, flow, state, code, error, iss)
    except CommandError as exc:
        session.rollback()
        return _oidc_problem(exc, linking)
    resp = RedirectResponse(flow["to"] if flow else "/", status_code=303, headers={"Cache-Control": "no-store"})
    resp.delete_cookie(oidc.FLOW_COOKIE, path=oidc.FLOW_PATH)
    if not linking:
        seconds = oidc.session_seconds()
        resp.set_cookie(auth.COOKIE, auth.make_session(session, user.id, seconds=seconds), max_age=seconds, httponly=True, samesite="strict",
                        secure=not settings.auth_insecure_cookie)
        auditlog.audit(session, user.login, "login", None, {"via": "oidc"})
    session.commit()
    return resp


@router.get("/auth/return", include_in_schema=False)
def auth_return(to: str = "/"):
    """A plain navigation past the app's service worker (M3): with a sign-in service in front, an expired sign-in is
    redirected to its portal on the way here, and afterwards this sends the person back to the page they were on."""
    from fastapi.responses import RedirectResponse
    target = to if to.startswith("/") and not to.startswith(("//", "/\\")) and "\\" not in to else "/"
    return RedirectResponse(target[:2000], status_code=303, headers={"Cache-Control": "no-store"})


class PasswordIn(BaseModel):
    current: str
    new: str


class ResetIn(BaseModel):
    id: str = Field(description="The person")
    admin_password: str = Field(description="The administrator's own password, again")


class ResetOut(BaseModel):
    one_time_password: str


class Notification(BaseModel):
    time: str
    recipient: str
    subject: str
    body: str


class NotificationList(BaseModel):
    items: list[Notification]


class TicketOut(BaseModel):
    ticket: str = Field(description="One-time sign-in ticket for /api/v1/auth/local, valid 60 seconds")


def _password_person(ctx: Context):
    from . import auth
    if not auth.passwords_here():
        raise CommandError("Passwords are managed at the sign-in service." if settings.auth == "proxy" else
                           "This Docs runs without sign-in.", 409, code="proxy_auth" if settings.auth == "proxy" else "no_auth")
    if ctx.how not in ("session", "proxy"):
        raise CommandError("Only a signed-in person can do this.", 403, code="people_only")
    return auth.user_of(ctx.session, ctx.user_id)


@command("account.password", "Change my password (needs the current one); ends all my other sessions", input=PasswordIn,
         output=s.NoContent, method="POST", path="/account/password", kind="write", tag="auth", people_only=True)
def change_password(ctx: Context, p: PasswordIn) -> s.NoContent:
    from . import auth, authelia
    user = _password_person(ctx)
    auth.verify_own_password(ctx.session, user, p.current, ctx.ip)
    if p.new == p.current:
        raise CommandError("The new password is the old one.", 400, code="same_password")
    auth.set_password(ctx.session, user, p.new)
    auth.revoke(ctx.session, user.id, keep=ctx.token, keep_proxy=ctx.proxy_digest if ctx.how == "proxy" else None)
    auditlog.audit(ctx.session, user.login, "password_change", None, {})
    authelia.sync(ctx.session)  # written once the change is committed
    return s.NoContent()


@command("user.password_reset", "Administrators: a one-time password for a person (who then chooses their own); ends their "
         "sessions", input=ResetIn, output=ResetOut, method="POST", path="/users/{id}/password-reset", kind="write", tag="auth",
         admin=True, people_only=True)
def password_reset(ctx: Context, p: ResetIn) -> ResetOut:
    import secrets
    from . import auth, authelia
    me = _password_person(ctx)
    auth.verify_own_password(ctx.session, me, p.admin_password, ctx.ip)
    u = ctx.session.get(auth.User, p.id)
    if u is None:
        raise CommandError("Person not found.", 404, code="not_found")
    one_time = "-".join(secrets.token_hex(3) for _ in range(3))  # 3 × 6 hex digits, easy to read out
    auth.set_password(ctx.session, u, one_time, must_change=True)
    mine = u.id == me.id
    auth.revoke(ctx.session, u.id, keep=ctx.token if mine else None, keep_proxy=ctx.proxy_digest if mine and ctx.how == "proxy" else None)
    auditlog.audit(ctx.session, me.login, "password_reset", None, {"login": u.login})
    authelia.sync(ctx.session)
    return ResetOut(one_time_password=one_time)


@command("auth.notifications", "Administrators, DOCS_AUTH_PROVIDER=authelia: the newest messages of Authelia's file notifier "
         "(confirmation codes to pass on when no mail server is set up)", input=s.Empty, output=NotificationList, method="GET",
         path="/auth/notifications", tag="auth", admin=True, people_only=True)
def auth_notifications(ctx: Context, p: s.Empty) -> NotificationList:
    from . import authelia
    return NotificationList(items=[Notification(**n) for n in (authelia.notifications(20) if authelia.managed() else [])])


# --- "only this computer" (desktop app): the app's window signs in with the service token ---------------------------

_TICKETS_USED: dict[str, float] = {}


@command("auth.local_ticket", "Desktop app, only this computer (DOCS_REQUIRE_TOKEN=1): a one-time sign-in ticket for the app's "
         "window, for the bearer of DOCS_SERVICE_TOKEN only; valid 60 seconds", input=s.Empty, output=TicketOut, method="POST",
         path="/auth/local-ticket", kind="write", tag="auth")
def local_ticket(ctx: Context, p: s.Empty) -> TicketOut:
    from . import auth, tokens
    if not settings.require_token or settings.auth != "none":
        raise CommandError("Not available here.", 404, code="not_found")
    if ctx.how != "service":
        raise CommandError("Please sign in.", 401, code="unauthenticated")
    return TicketOut(ticket=tokens.sign("local-signin", auth.new_token().replace(".", "_"), seconds=60))


@router.get("/auth/local", include_in_schema=False)
def local_signin(ticket: str = "", to: str = "/", session: Session = Depends(get_session)):
    """The app's window opens this once with a fresh ticket: it gets the session cookie and lands on the start page. A
    ticket works once; the cookie is the normal Docs session (revocable, HttpOnly, SameSite=Strict)."""
    import time
    from fastapi.responses import RedirectResponse
    from . import auth, tokens
    if not settings.require_token or settings.auth != "none":
        raise CommandError("Not available here.", 404, code="not_found")
    now = time.time()
    for k in [k for k, exp in _TICKETS_USED.items() if exp < now]:
        _TICKETS_USED.pop(k, None)
    if tokens.verify("local-signin", ticket, 1) is None or ticket in _TICKETS_USED:
        raise CommandError("This sign-in link has expired: open Docs from the desktop app again.", 401, code="unauthenticated")
    _TICKETS_USED[ticket] = now + 120
    user = auth._first_admin(session)
    target = to if to.startswith("/") and not to.startswith(("//", "/\\")) and "\\" not in to else "/"
    resp = RedirectResponse(target[:2000], status_code=303, headers={"Cache-Control": "no-store"})
    # plain http on 127.0.0.1 only (the app binds there): no Secure flag, the browser would drop the cookie otherwise
    resp.set_cookie(auth.COOKIE, auth.make_session(session, user.id), max_age=auth.SESSION_SECONDS, httponly=True, samesite="strict",
                    secure=False)
    auditlog.audit(session, user.login, "login", None, {"via": "desktop"})
    session.commit()
    return resp
