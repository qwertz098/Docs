"""Routes for signing in and out (DOCS_AUTH=local: the session cookie) and for passwords."""
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import auditlog
from . import auth as auth_schemas
from .api import _ctx, client_ip
from .commands import CommandError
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
    if request.url.scheme != "https" and not settings.auth_insecure_cookie and not _local_host(request):
        raise CommandError("Sign-in needs HTTPS: open Docs through its https:// address (Caddy or another reverse proxy). "
                           "Only for a test in a trusted network: DOCS_INSECURE_COOKIE=1.", 400, code="https_required")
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
    admin_password: str


def _password_user(session, request: Request):
    from . import auth
    if not auth.passwords_here():
        raise CommandError("Passwords are managed at the sign-in service." if settings.auth == "proxy" else
                           "This Docs runs without sign-in.", 409, code="proxy_auth" if settings.auth == "proxy" else "no_auth")
    w = auth.who(session, request)
    if w.how not in ("session", "proxy"):
        raise CommandError("Only a signed-in person can do this.", 403, code="people_only")
    return w


@router.post("/account/password", operation_id="account.password", tags=["auth"], status_code=204,
             summary="Change my password (needs the current one); ends all my other sessions")
def change_password(body: PasswordIn, request: Request, session: Session = Depends(get_session)):
    from . import auth
    w = _password_user(session, request)
    auth.verify_own_password(session, w.user, body.current, client_ip(request))
    if body.new == body.current:
        raise CommandError("The new password is the old one.", 400, code="same_password")
    auth.set_password(session, w.user, body.new)
    auth.revoke(session, w.user.id, keep=w.token, keep_proxy=auth.proxy_cookie_digest(request) if w.how == "proxy" else None)
    auditlog.audit(session, w.user.login, "password_change", None, {})
    session.commit()
    from . import authelia
    authelia.sync(session)
    return Response(status_code=204)


@router.post("/users/{id}/password-reset", operation_id="user.password_reset", tags=["auth"],
             summary="Administrators: a one-time password for a person (who then chooses their own); ends their sessions")
def password_reset(id: str, body: ResetIn, request: Request, session: Session = Depends(get_session)):
    import secrets
    from . import auth
    w = _password_user(session, request)
    if not w.user.is_admin:
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    auth.verify_own_password(session, w.user, body.admin_password, client_ip(request))
    u = session.get(auth.User, id)
    if u is None:
        raise CommandError("Person not found.", 404, code="not_found")
    one_time = "-".join(secrets.token_hex(3) for _ in range(3))  # 3 × 6 hex digits, easy to read out
    auth.set_password(session, u, one_time, must_change=True)
    mine = u.id == w.user.id
    auth.revoke(session, u.id, keep=w.token if mine else None, keep_proxy=auth.proxy_cookie_digest(request) if mine and w.how == "proxy" else None)
    auditlog.audit(session, w.user.login, "password_reset", None, {"login": u.login})
    session.commit()
    from . import authelia
    authelia.sync(session)
    return {"one_time_password": one_time}


@router.get("/auth/notifications", operation_id="auth.notifications", tags=["auth"],
            summary="Administrators, DOCS_AUTH_PROVIDER=authelia: the newest messages of Authelia's file notifier (confirmation "
                    "codes to pass on when no mail server is set up)")
def auth_notifications(request: Request, session: Session = Depends(get_session)):
    from . import auth, authelia
    ctx = _ctx(session, request)
    if not auth.is_admin(session, ctx.user_id) or ctx.via == "mcp":
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    return authelia.notifications(20) if authelia.managed() else []



# --- "only this computer" (desktop app): the app's window signs in with the service token ---------------------------

_TICKETS_USED: dict[str, float] = {}


@router.post("/auth/local-ticket", operation_id="auth.local_ticket", tags=["auth"],
             summary="Desktop app, only this computer (DOCS_REQUIRE_TOKEN=1): a one-time sign-in ticket for the app's "
                     "window, for the bearer of DOCS_SERVICE_TOKEN only; valid 60 seconds")
def local_ticket(request: Request, session: Session = Depends(get_session)):
    from . import auth, tokens
    if not settings.require_token or settings.auth != "none":
        raise CommandError("Not available here.", 404, code="not_found")
    if auth.who(session, request).how != "service":
        raise CommandError("Please sign in.", 401, code="unauthenticated")
    return {"ticket": tokens.sign("local-signin", auth.new_token().replace(".", "_"), seconds=60)}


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
