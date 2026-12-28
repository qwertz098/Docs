"""Docs: FastAPI app with REST (Swagger at /docs), MCP at /mcp, Krischan manifest, health, the built web UI and background jobs."""
import asyncio
import contextlib
import html
import io
import logging

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import Headers

from . import __version__, agent, ai, ai_hints, aifields, api, apps, auditlog, authelia, bankfiles, banking, batch, cjk, devices, documents, filing, inbox, inspection, auth, backup, backup_plan, db, deadlines, doc_ask, export_mirror, forms, importer, integrity, learned, m365_mail, mail, masterdata, mcp_server, net, notify, objects, paper, pdflock, proposals, quarantine, questions, region, routing, sendmail, skill, sources, tessdata, updates, views, workflows, working, refs, searchterms, applink, fileencryption  # noqa: F401  (modules register their commands)
from . import i18n, models
from . import fields, reminders, reply, search  # noqa: F401  (custom fields; replies to letters; reminders with "to"; full text)
from . import duplicates, incomplete, pages  # noqa: F401  (possible duplicates, incomplete scans; rotate, split, merge pages, separator sheets)
from . import einvoice_docs  # noqa: F401  (e-invoices kept as documents: their data as suggestions, document.einvoice)
from . import receipts  # noqa: F401  (receipts by QR code: receipt.read_qr, receipt.fetch; the TSE code as suggestions)
from . import api_auth, api_dav, api_devices, oidc  # noqa: F401  (their commands: passwords, sign-in ticket, desktop app, WebDAV intake)
from . import todos  # noqa: F401  (OpenTodo: the connection, tasks and notes on documents, the webhook receiver)
from . import stats  # noqa: F401  (the statistics page: stats.overview)
from .commands import CommandError, Context
from .config import settings

log = logging.getLogger("docs")


def _page(message: str, body: str, lang: str = "en") -> str:
    return (f"<!doctype html><html lang='{lang}'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<title>Docs</title><style>body{font:16px system-ui;margin:15vh auto;max-width:420px;padding:0 16px}"
            "button{font:inherit;padding:10px 18px;border-radius:8px;border:0;background:#1F6FD1;color:#fff}</style></head>"
            f"<body><h1>Docs</h1><p>{message}</p>{body}</body></html>")


def _lang(request: Request) -> str:
    return i18n.lang_of(request.headers.get("accept-language"))


# --- background jobs: each on its own, off the event loop (P2) -----------------------------------------------------

def _job(name: str, fn) -> None:
    """One job with its own database session; a failing job does not stop the others."""
    session = db.SessionLocal()
    try:
        fn(session)
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        log.warning("%s: %s", name, exc)
    finally:
        session.close()


def _mailboxes(session) -> None:
    if applink.erp_attached(session):  # Docs as the ERP's file service: mail comes through the ERP
        return
    for b in mail.due_boxes(session):
        try:
            mail.fetch(Context(session, "mailbox", "ui"), b)
        except Exception as exc:  # noqa: BLE001  one mailbox does not stop the others
            session.rollback()
            log.warning("mailbox %s: %s", b.name, exc)


def _sources(session) -> None:
    for x in sources.due(session):
        try:
            sources.run(Context(session, "source", "ui"), x)
        except Exception as exc:  # noqa: BLE001
            session.rollback()
            log.warning("source %s: %s", x.name, exc)


JOBS = [("mailboxes", _mailboxes), ("sources", _sources), ("personal folders", routing.run_personal), ("trash", documents.purge_trash), ("sessions", auth.purge_sessions),
        ("workflows", workflows.daily), ("backup", backup_plan.scheduled), ("export folder", export_mirror.scheduled),
        ("integrity", integrity.scheduled), ("calendar", notify.calendar_reminders)]
JOBS += [("reminders", reminders.due), ("unbound app documents", applink.trash_unbound), ("duplicates", duplicates.backfill),
         ("incomplete scans", incomplete.backfill), ("full text", lambda session: search.backfill_for(30.0)),
         ("stored locked PDFs", pdflock.stored_job), ("working versions", lambda session: working.backfill(session)),
         ("reference links", lambda session: refs.backfill(session)), ("file encryption", fileencryption.follow)]


async def _jobs():
    """Every minute: due mailboxes (standalone only), folder sources, trash, sessions, workflows, scheduled
    backups and integrity runs; each in a worker thread with its own session and its own error handling."""
    while True:
        await asyncio.sleep(60)
        for name, fn in JOBS:
            try:
                await asyncio.to_thread(_job, name, fn)
            except Exception as exc:  # noqa: BLE001
                log.warning("background job %s: %s", name, exc)


# --- startup checks (N7) -------------------------------------------------------------------------------------------

def check_folders() -> list[str]:
    """Folders Docs writes to: data, file storage, backups, consume. A folder Docker created as root (bind mount) is
    not writable for the container user; say so clearly at startup instead of failing later."""
    import os
    from pathlib import Path
    uid = os.getuid() if hasattr(os, "getuid") else None
    places = [("data", settings.data_dir), ("file storage", settings.storage_dir), ("backups", backup.backup_dir()),
              ("consume", sources.consume_root())]
    problems = []
    for what, path in places:
        p = Path(path)
        if not p.exists():
            try:
                p.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
        if p.exists() and not os.access(p, os.W_OK | os.X_OK):
            fix = f"sudo chown -R {uid} <host folder of {p}>" if uid is not None else f"give the Docs user write access to {p}"
            msg = (f"The {what} folder {p} is not writable for Docs (user id {uid}). Fix on the host: {fix} "
                   "(Docker creates missing bind-mount folders as root).")
            log.error(msg)
            problems.append(msg)
    return problems


# --- middleware -----------------------------------------------------------------------------------------------------

APP_CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
           "connect-src 'self'{connect}; frame-src 'self' blob:; worker-src 'self' blob:; manifest-src 'self'; object-src 'none'; base-uri 'self'; "
           "form-action 'self'; frame-ancestors 'none'")


def _origin(url: str) -> str | None:
    """scheme://host[:port] of an http(s) address, None for anything else."""
    from urllib.parse import urlparse
    u = urlparse((url or "").strip())
    if u.scheme not in ("http", "https") or not u.hostname or any(c in u.netloc for c in " ;'\"\\"):
        return None
    return f"{u.scheme}://{u.netloc.rsplit('@', 1)[-1].lower()}"


def app_csp() -> str:
    """The app shell's CSP. connect-src also names the intake port's origin (DOCS_INTAKE_URL): when Docs cannot be
    reached, the installed app sends scans to the personal intake link (H1)."""
    import os
    extra = _origin(os.environ.get("DOCS_INTAKE_URL", ""))
    return APP_CSP.replace("{connect}", f" {extra}" if extra else "")


INTAKE_PATHS = ("/api/v1/intake/", "/api/v1/inbox/receive")
DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


def allowed_hosts() -> list[str] | None:
    """Host names Docs answers to (S12, DNS rebinding). None = every host. DOCS_ALLOWED_HOSTS sets them; without it
    they are enforced only for DOCS_AUTH=none: localhost, the compose name `docs`, IP addresses, and the hosts of
    DOCS_PUBLIC_URL and DOCS_LAN_HOST."""
    import os
    from urllib.parse import urlparse
    raw = [x.strip().lower() for x in os.environ.get("DOCS_ALLOWED_HOSTS", "").split(",") if x.strip()]
    if "*" in raw:
        return None
    if not raw and settings.auth != "none":
        return None
    hosts = set(raw) | {"localhost", "docs"}
    for name in ("DOCS_PUBLIC_URL", "DOCS_INTAKE_URL"):
        h = urlparse(os.environ.get(name, "")).hostname
        if h:
            hosts.add(h.lower())
    if os.environ.get("DOCS_LAN_HOST"):
        hosts.add(os.environ["DOCS_LAN_HOST"].strip().lower())
    return sorted(hosts)


def mcp_hosts() -> list[str] | None:
    """Host names /mcp answers to (M2; DNS rebinding): localhost, the compose name `docs`, IP addresses, the hosts of
    DOCS_PUBLIC_URL and DOCS_LAN_HOST and every name in DOCS_ALLOWED_HOSTS. None (every host) with DOCS_ALLOWED_HOSTS=*."""
    import os
    from urllib.parse import urlparse
    raw = [x.strip().lower() for x in os.environ.get("DOCS_ALLOWED_HOSTS", "").split(",") if x.strip()]
    if "*" in raw:
        return None
    hosts = set(raw) | {"localhost", "docs"}
    h = urlparse(os.environ.get("DOCS_PUBLIC_URL", "")).hostname
    if h:
        hosts.add(h.lower())
    if os.environ.get("DOCS_LAN_HOST", "").strip():
        hosts.add(os.environ["DOCS_LAN_HOST"].strip().lower())
    return sorted(hosts)


def _host_ok(host: str, allowed: list[str] | None) -> bool:
    if allowed is None:
        return True
    name = host.rsplit(":", 1)[0] if not host.startswith("[") else host[1:host.find("]")]
    name = name.lower().rstrip(".")
    if net.parse_ip(name) is not None and not name.isdigit():
        return True  # an address cannot be rebound to another server
    return name in allowed or any(a.startswith(".") and name.endswith(a) for a in allowed)


def _cross_site(headers: dict) -> bool:
    """A write from another web site (S12): Sec-Fetch-Site says so, or an Origin that is not this host."""
    from urllib.parse import urlparse
    if headers.get("sec-fetch-site") == "cross-site":
        return True
    origin = headers.get("origin")
    if not origin or origin == "null":
        return False
    return (urlparse(origin).netloc or "").lower() != (headers.get("host") or "").lower()


class Guard:
    """Pure ASGI middleware: trusted hosts, cross-site writes without sign-in, internal-only routes, API docs behind
    sign-in, security headers for the app shell."""

    def __init__(self, app, internal_only: bool):
        self.app, self.internal_only = app, internal_only

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        path, method = scope.get("path", ""), scope.get("method", "GET")
        lang = i18n.lang_of(headers.get("accept-language"))

        async def refuse(status: int, detail: str, code: str):
            resp = JSONResponse({"detail": i18n.detail(detail, code, lang), "code": code}, status_code=status)
            await resp(scope, receive, send)

        if path != "/health" and not _host_ok(headers.get("host", ""), allowed_hosts()):
            return await refuse(400, "This host name is not one of DOCS_ALLOWED_HOSTS.", "bad_host")
        if path.startswith("/mcp") and not _host_ok(headers.get("host", ""), mcp_hosts()):
            return await refuse(421, "This host name is not one of DOCS_ALLOWED_HOSTS.", "bad_host")
        if settings.auth == "none" and method not in ("GET", "HEAD", "OPTIONS") and _cross_site(headers):
            return await refuse(403, "Request from another web site refused.", "foreign_origin")
        if self.internal_only and path.startswith(INTAKE_PATHS):
            return await refuse(404, "Not found", "not_found")
        # Swagger needs a sign-in; with DOCS_REQUIRE_TOKEN (the desktop app's own Docs) MCP too, before the MCP app
        # answers anything (also the list of tools)
        if path in DOC_PATHS or path.startswith("/docs/") or (settings.require_token and path.startswith("/mcp")):
            if settings.auth != "none" or settings.require_token:
                request = Request(scope)
                with db.SessionLocal() as session:
                    try:
                        w = auth.who(session, request)
                    except CommandError:
                        return await refuse(401, "Please sign in.", "unauthenticated")
                    if w.how == "app":  # a service token reaches commands (REST, /mcp), not the API description
                        if not path.startswith("/mcp"):
                            return await refuse(403, "A service token may not do this.", "app_scope")
                    elif w.user.must_change_password and auth.passwords_here():  # third review: the API description too
                        return await refuse(403, "Please choose a new password first.", "password_change_required")
        shell = not path.startswith(("/api/", "/mcp", "/share", "/calendar/")) and path not in DOC_PATHS and not path.startswith("/docs")

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                h = list(message.get("headers", []))
                have = {k.lower() for k, _ in h}
                extra = {b"x-content-type-options": b"nosniff", b"referrer-policy": b"same-origin"}
                if shell:
                    extra[b"content-security-policy"] = app_csp().encode()
                    extra[b"x-frame-options"] = b"DENY"
                for k, v in extra.items():
                    if k not in have:
                        h.append((k, v))
                message = {**message, "headers": h}
            await send(message)
        return await self.app(scope, receive, send_with_headers)


async def _command_error(request: Request, exc: CommandError):
    if exc.status == 202:  # held in the quarantine: taken, not stored (the same answer everywhere, also for the intake)
        return JSONResponse({"ok": False, "quarantined": True, "code": "quarantined", "message": str(exc),
                             "detail": i18n.detail(str(exc), exc.code, _lang(request)), **(exc.extra or {})}, status_code=202)
    status = exc.status if exc.status >= 400 else 409
    body = {"detail": i18n.detail(str(exc), exc.code, _lang(request))}
    if exc.code:
        body["code"] = exc.code
    body.update(exc.extra or {})
    headers = {"Retry-After": str(exc.extra["retry_after"])} if exc.extra and "retry_after" in exc.extra else None
    return JSONResponse(body, status_code=status, headers=headers)


async def _validation_error(request: Request, exc):
    """An input a command's model refuses after the route took it (a filter given as JSON text in the URL): 422 as for
    any other invalid input, never 500."""
    return JSONResponse({"detail": exc.errors(include_url=False, include_context=False, include_input=False)}, status_code=422)


def internal_app():
    """The internal listener (N4): only the routes of the intake port and the own mail receiver, served on a Unix
    socket (DOCS_INTERNAL_SOCKET) that only those two containers share with Docs; they have no network to Docs."""
    app = FastAPI(title="Docs internal", docs_url=None, redoc_url=None, openapi_url=None)
    from . import api_intake
    app.include_router(api_dav.internal_router)  # before the intake routes: /intake/{code} would take "dav" as a code
    app.include_router(api_intake.router)
    app.add_exception_handler(CommandError, _command_error)  # type: ignore[arg-type]

    @app.get("/health")
    def health():
        return {"ok": True}
    return app


def agent_mcp_app(mcp_app):
    """Docs' MCP endpoint for the agent container (S4), served on DOCS_AGENT_MCP_SOCKET: only /mcp, and only with a
    valid short-lived agent token (acting as an agent). Everything else, and every other kind of sign-in, gets 401/404."""
    import anyio

    def token_ok(token: str | None) -> bool:
        from . import auth
        with db.SessionLocal() as session:
            row = auth.find_session(session, token)
            return row is not None and row.kind == "agent"

    async def app(scope, receive, send):
        if scope["type"] != "http":  # served with lifespan off: the main app runs the MCP session manager
            return
        path = scope.get("path", "")
        if path != "/mcp" and not path.startswith("/mcp/"):
            return await JSONResponse({"detail": "Only /mcp."}, status_code=404)(scope, receive, send)
        auth_header = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin-1")
        token = auth_header[7:].strip() if auth_header.lower().startswith("bearer ") else None
        if not await anyio.to_thread.run_sync(token_ok, token):
            return await JSONResponse({"detail": "Only the agent's short-lived token."}, status_code=401)(scope, receive, send)
        return await mcp_app({**scope, "root_path": scope.get("root_path", "") + "/mcp"}, receive, send)  # as app.mount("/mcp")
    return app


def _internal_socket() -> str:
    import os
    return os.environ.get("DOCS_INTERNAL_SOCKET", "").strip()


def _agent_mcp_socket() -> str:
    import os
    return os.environ.get("DOCS_AGENT_MCP_SOCKET", "").strip()


async def _serve_internal(path: str, app=None, mode: int = 0o660):
    import os
    import uvicorn

    class Quiet(uvicorn.Server):
        @contextlib.contextmanager
        def capture_signals(self):  # the main server owns the signals
            yield

    if os.path.exists(path):
        os.unlink(path)
    server = Quiet(uvicorn.Config(app or internal_app(), uds=path, lifespan="off", access_log=False, log_level="warning"))
    async def serve():
        try:
            await server.serve()
        except SystemExit as exc:  # uvicorn ends a failed start with sys.exit; that must not end the main server
            raise RuntimeError(f"startup failed (exit {exc.code})") from None

    task = asyncio.create_task(serve())
    for _ in range(200):
        if server.started or task.done():
            break
        await asyncio.sleep(0.05)
    if not server.started:
        # The intake port and the mail receiver reach Docs only through this socket: without it they answer 404, so
        # Docs does not start half-working (a failure used to show up only at shutdown).
        server.should_exit = True
        error = task.exception() if task.done() and not task.cancelled() else None
        if not task.done():
            task.cancel()
        log.error("The internal listener on %s did not start: %s", path, error or "timeout")
        raise RuntimeError(f"The internal listener on {path} did not start: {error or 'timeout'}")
    try:
        os.chmod(path, mode)
    except OSError:
        pass
    return server, task


def log_app_links() -> None:
    """Fail closed, but say so: an app link without a token asks nobody, and without sign-in Docs never asks an app for
    a person (owner's decision of 2026-12-14: an app account's rights not for everyone). Links of Administration › Apps
    are read once the database is up; this covers the environment's."""
    links, bad = applink.env_links()
    for name in bad:
        log.error("%s is ignored or not used: the app name must be lower case letters, digits and '-' (2 to 20, not docs or "
                  "system), a token needs its DOCS_APP_<NAME>_URL, the address must be http(s)://host[:port] and the token at "
                  "least 20 printable characters without spaces.", name)
    for ln in links.values():
        if not applink.usable(ln):
            log.error("The link of app %s has no address or no can-read token (%s, %s; or CHANGE_ME): Docs cannot ask it, so no "
                      "person reads its documents in Docs.", ln.app, applink.env_var(ln.app, "URL"), applink.env_var(ln.app, "CAN_READ_TOKEN"))
        elif applink.persons_closed():
            log.warning("DOCS_AUTH=none with a link to app %s: without sign-in Docs never asks an app for a person, so only the "
                        "app's service token reads its documents. Switch sign-in on (DOCS_AUTH=local or proxy) to read them in "
                        "Docs.", ln.app)


def create_app(database_url: str | None = None, jobs: bool = True) -> FastAPI:
    from .config import ENV_WARNINGS
    for warning in ENV_WARNINGS:  # old variable names: never reinterpreted silently (updates.py)
        log.warning(warning)
    db.init(database_url)
    from . import auth
    auth.check_proxy_setup()
    oidc.check_setup()
    log_app_links()
    for bad in apps.env_problems():
        log.error("DOCS_APP_TOKENS: the entry for %r is ignored (app:token, the app not 'docs' or 'system', the token at least "
                  "20 characters, not CHANGE_ME).", bad)
    check_folders()
    with db.SessionLocal() as session:
        masterdata.seed(session)
        objects.seed(session)
        views.seed_views(session)
        auth.seed(session)
        auth.drop_app_space_grants(session)  # no person has rights on an app's space (review 6a)
        workflows.seed(session)
        batch.recover(session)
        fileencryption.seed(session)
    mcp = mcp_server.build()
    # The host check for /mcp is the Guard's (mcp_hosts: real names, IP addresses, suffixes); the SDK's own list
    # knows only exact names and answered 421 under every real host name (M2).
    from mcp.server.transport_security import TransportSecuritySettings
    mcp_app = mcp.streamable_http_app(streamable_http_path="/", stateless_http=True, json_response=True,
                                      transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    socket_path = _internal_socket()
    agent_socket = _agent_mcp_socket()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(_jobs()) if jobs else None
        internal = await _serve_internal(socket_path) if socket_path else None
        # The agent container reaches Docs only here (S4): MCP with the agent token, over a socket only it shares.
        agent_mcp = await _serve_internal(agent_socket, agent_mcp_app(mcp_app), 0o600) if agent_socket else None
        async with mcp.session_manager.run():
            yield
        for listener in (internal, agent_mcp):
            if listener:
                listener[0].should_exit = True
                await asyncio.wait_for(listener[1], timeout=10)
        if task:
            task.cancel()

    app = FastAPI(title="Docs API", version=__version__, lifespan=lifespan,
                  description="Document management of the Werkbank suite. Every route is a command; the same commands are MCP tools at /mcp.")
    app.add_exception_handler(CommandError, _command_error)  # type: ignore[arg-type]  # Starlette types the base Exception
    from pydantic import ValidationError
    app.add_exception_handler(ValidationError, _validation_error)
    api.include(app)  # the intake routes too: refused by the guard when the internal listener serves them
    app.mount("/mcp", mcp_app)
    app.add_middleware(Guard, internal_only=bool(socket_path))

    @app.post("/share", include_in_schema=False)
    def share_target(request: Request, files: list[UploadFile] = File([]), title: str | None = Form(None),
                     text: str | None = Form(None), url: str | None = Form(None)):
        """Web Share Target of the PWA (Android: share files to Docs). Normally the app's service worker takes the
        share into the waiting queue on the phone and this route is never reached; it is the fallback for browsers
        whose service worker does not step in. Only for a signed-in person, into their own space; without a session
        nothing is stored and the app asks to sign in and share again (S3). Shared text or a link without files
        becomes a note (sharing.py); with files it is not stored."""
        from . import sharing
        session = db.SessionLocal()
        try:
            try:
                ctx = api._ctx(session, request)
            except CommandError:
                return RedirectResponse("/?share=login", status_code=303)
            parts = [f for f in files if f.filename or f.size]
            lang = notify.lang_of(session, ctx.user_id)  # names Docs gives are in the person's language
            if not parts:
                n = sharing.note(title, text, url, notify.text("name_note", lang))
                if n:
                    parts = [UploadFile(io.BytesIO(n[1]), filename=n[0], size=len(n[1]), headers=Headers({"content-type": "text/plain; charset=utf-8"}))]
            # duplicates and rejected files are reported in the stack later
            one = (title or "").strip()[:300] or None
            added, _ = api.store_files(session, parts, ctx.actor, auth.default_space(ctx), fallback=notify.text("name_shared", lang),
                                       title=one if len(parts) == 1 else None, lang=ctx.lang)
        finally:
            session.close()
        return RedirectResponse(f"/?stored={len(added)}", status_code=303)

    def _act_target(token: str):
        hit = workflows.read_token(token)
        if hit is None:
            return None
        session = db.SessionLocal()
        try:
            d, w = session.get(models.Document, hit[0]), session.get(workflows.Workflow, hit[1])
            return (hit, d.title, w.name) if d and w else None
        finally:
            session.close()

    @app.get("/act/{token}", include_in_schema=False)
    def act_confirm(token: str, request: Request):
        """Button link from a reminder. GET only shows a confirmation (mail and chat scanners open links); the button posts."""
        lang = _lang(request)
        t = _act_target(token)
        if t is None:
            return HTMLResponse(_page(i18n.page("link_invalid", lang), "", lang), status_code=410)
        form = f'<form method="post"><button>{html.escape(t[2])}</button></form>'
        return HTMLResponse(_page(html.escape(i18n.page("confirm", lang, t[1], t[2])), form, lang))

    @app.post("/act/{token}", include_in_schema=False)
    def act_do(token: str, request: Request):
        lang = _lang(request)
        t = _act_target(token)
        if t is None:
            return HTMLResponse(_page(i18n.page("link_invalid", lang), "", lang), status_code=410)
        session = db.SessionLocal()
        try:
            workflows.press(Context(session, "mail link", "api"), workflows.ButtonIn(id=t[0][0], workflow_id=t[0][1]))
            session.commit()
        except Exception as exc:  # noqa: BLE001
            msg = i18n.detail(str(exc), getattr(exc, "code", None), lang)
            return HTMLResponse(_page(html.escape(i18n.page("not_possible", lang, msg)), "", lang), status_code=409)
        finally:
            session.close()
        return HTMLResponse(_page(html.escape(i18n.page("done", lang, t[2])), f'<a href="/tasks">{i18n.page("to_tasks", lang)}</a>', lang))

    @app.get("/calendar/{token}.ics", include_in_schema=False)
    def calendar_feed(token: str):
        """Due dates for the phone calendar (subscribe as webcal://). The token in the address is the key: signed per
        person, renewable (the old link stops working) and valid for a year; only shows what that person may read."""
        session = db.SessionLocal()
        try:
            uid = notify.read_feed_token(session, token)
            if uid is None:
                return Response("not found", status_code=404)
            notify.feed_fetched(session, uid)
            return Response(notify.calendar(session, uid), media_type="text/calendar; charset=utf-8",
                            headers={"Cache-Control": "private, max-age=900"})
        finally:
            session.close()

    @app.get("/health", tags=["system"], operation_id="system.health")
    def health():
        return {"ok": True, "version": __version__}

    @app.get("/health/proof", tags=["system"], operation_id="system.health_proof", include_in_schema=False)
    def health_proof(nonce: str = ""):
        """Desktop app, only this computer (fourth review D1): before the app hands its token to whatever answers on its
        port, Docs proves it knows that token: HMAC-SHA256 over the app's fresh nonce, keyed with DOCS_SERVICE_TOKEN.
        Another program that took the port cannot answer this, and the nonce makes a recorded answer useless."""
        import hashlib
        import hmac
        import os
        key = os.environ.get("DOCS_SERVICE_TOKEN", "").strip()
        if not settings.require_token or len(key) < 20:
            return JSONResponse({"detail": "Not found", "code": "not_found"}, status_code=404)
        if not (16 <= len(nonce) <= 128) or not nonce.isascii() or not nonce.isalnum():
            return JSONResponse({"detail": "Bad nonce.", "code": "bad_nonce"}, status_code=400)
        proof = hmac.new(key.encode(), f"docs-health:{nonce}".encode(), hashlib.sha256).hexdigest()
        return {"ok": True, "version": __version__, "proof": proof}

    @app.get("/.well-known/krischan.json", tags=["system"], operation_id="system.krischan_manifest")
    def krischan_manifest():
        return {"name": "Docs", "description": "Documents, unsorted stack, labels, folders, tasks, mail, full text and semantic search",
                "icon": "/icon-192.png", "start": "/", "mcp": "/mcp", "chat": bool(settings.assistant_url),
                "links": [{"kind": "document", "title": "Document", "pattern": "/documents/{id}"},
                          {"kind": "folder", "title": "Folder", "pattern": "/folders/{id}"}]}

    web = settings.web_dir
    if web and (web / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            target = (web / path).resolve()
            if path and web.resolve() in target.parents and target.is_file():
                return FileResponse(target)
            if path.startswith(("api/", "mcp")):
                return JSONResponse({"detail": "Not found"}, status_code=404)
            return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})
    return app

