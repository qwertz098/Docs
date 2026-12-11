"""Docs: FastAPI app with REST (Swagger at /docs), MCP at /mcp, Krischan manifest, health, the built web UI and background jobs."""
import asyncio
import contextlib
import html
import logging

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, agent, ai, api, banking, contracts, inbox, auth, backup, backup_plan, db, importer, integrity, mail, mcp_server, notify, paper, service, sources, twofactor, workflows  # noqa: F401  (modules register their commands)
from . import models
from .commands import Context
from .config import settings

log = logging.getLogger("docs")


def _page(message: str, body: str) -> str:
    return ("<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<title>Docs</title><style>body{font:16px system-ui;margin:15vh auto;max-width:420px;padding:0 16px}"
            "button{font:inherit;padding:10px 18px;border-radius:8px;border:0;background:#1F6FD1;color:#fff}</style></head>"
            f"<body><h1>Docs</h1><p>{message}</p>{body}</body></html>")


async def _jobs():
    """Every minute: fetch due mailboxes (standalone only), folder sources, purge the trash, workflows, contracts,
    scheduled backups and integrity runs."""
    while True:
        await asyncio.sleep(60)
        session = db.SessionLocal()
        try:
            if not settings.erp_url:
                for b in mail.due_boxes(session):
                    try:
                        await asyncio.to_thread(mail.fetch, Context(session, "mailbox", "ui"), b)
                    except Exception as exc:  # noqa: BLE001  one mailbox does not stop the others
                        log.warning("mailbox %s: %s", b.name, exc)
            for x in sources.due(session):
                try:
                    await asyncio.to_thread(sources.run, Context(session, "source", "ui"), x)
                except Exception as exc:  # noqa: BLE001
                    log.warning("source %s: %s", x.name, exc)
            service.purge_trash(session)
            try:
                await asyncio.to_thread(workflows.daily, session)
                await asyncio.to_thread(contracts.daily, session)
            except Exception as exc:  # noqa: BLE001
                log.warning("workflows: %s", exc)
            try:
                await asyncio.to_thread(backup_plan.scheduled, session)
                await asyncio.to_thread(integrity.scheduled, session)
            except Exception as exc:  # noqa: BLE001
                log.warning("backup/integrity: %s", exc)
        except Exception as exc:  # noqa: BLE001
            log.warning("background job: %s", exc)
        finally:
            session.close()


def create_app(database_url: str | None = None, jobs: bool = True) -> FastAPI:
    db.init(database_url)
    from . import auth
    with db.SessionLocal() as session:
        service.seed(session)
        service.seed_views(session)
        auth.seed(session)
        workflows.seed(session)
    mcp = mcp_server.build()
    mcp_app = mcp.streamable_http_app(streamable_http_path="/", stateless_http=True, json_response=True)

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(_jobs()) if jobs else None
        async with mcp.session_manager.run():
            yield
        if task:
            task.cancel()

    app = FastAPI(title="Docs API", version=__version__, lifespan=lifespan,
                  description="Document management of the Werkbank suite. Every route is a command; the same commands are MCP tools at /mcp.")
    api.build()
    app.include_router(api.router)
    app.mount("/mcp", mcp_app)

    @app.post("/share", include_in_schema=False)
    async def share_target(request: Request):
        """Web Share Target of the PWA (Android: share files to Docs)."""
        form = await request.form()
        session = db.SessionLocal()
        try:
            for f in form.getlist("files"):
                if hasattr(f, "read"):
                    try:
                        service.add_document(session, await f.read(), f.filename or "shared", f.content_type, "user", source="upload")
                        session.commit()
                    except Exception:  # noqa: BLE001  duplicates and rejected files are reported in the stack later
                        session.rollback()
        finally:
            session.close()
        return RedirectResponse("/", status_code=303)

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
    def act_confirm(token: str):
        """Button link from a reminder. GET only shows a confirmation (mail and chat scanners open links); the button posts."""
        t = _act_target(token)
        if t is None:
            return HTMLResponse(_page("Link ungültig oder abgelaufen.", ""), status_code=410)
        form = f'<form method="post"><button>{html.escape(t[2])}</button></form>'
        return HTMLResponse(_page(f"„{html.escape(t[1])}“: {html.escape(t[2])}?", form))

    @app.post("/act/{token}", include_in_schema=False)
    def act_do(token: str):
        t = _act_target(token)
        if t is None:
            return HTMLResponse(_page("Link ungültig oder abgelaufen.", ""), status_code=410)
        session = db.SessionLocal()
        try:
            workflows.press(Context(session, "mail link", "api"), workflows.ButtonIn(id=t[0][0], workflow_id=t[0][1]))
            session.commit()
        except Exception as exc:  # noqa: BLE001
            return HTMLResponse(_page(f"Nicht möglich: {html.escape(str(exc))}", ""), status_code=409)
        finally:
            session.close()
        return HTMLResponse(_page(f"Erledigt: {html.escape(t[2])}.", '<a href="/tasks">Zu den Aufgaben</a>'))

    @app.get("/calendar/{token}.ics", include_in_schema=False)
    def calendar_feed(token: str):
        """Due dates for the phone calendar (subscribe as webcal://). The token in the address is the key, so it is
        signed per person and only shows what that person may read."""
        uid = notify.read_feed_token(token)
        if uid is None:
            return Response("not found", status_code=404)
        session = db.SessionLocal()
        try:
            return Response(notify.calendar(session, uid), media_type="text/calendar; charset=utf-8",
                            headers={"Cache-Control": "private, max-age=900"})
        finally:
            session.close()

    @app.get("/health", tags=["system"], operation_id="system.health")
    def health():
        return {"ok": True, "version": __version__}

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

