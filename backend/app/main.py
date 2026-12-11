"""Docs: FastAPI app with REST (Swagger at /docs), MCP at /mcp, Krischan manifest, health, the built web UI and background jobs."""
import asyncio
import contextlib
import logging

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, api, auth, backup, db, mail, mcp_server, service, sources  # noqa: F401  (modules register their commands)
from .commands import Context
from .config import settings

log = logging.getLogger("docs")


async def _jobs():
    """Every minute: fetch due mailboxes (standalone only), purge the trash."""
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
        except Exception as exc:  # noqa: BLE001
            log.warning("background job: %s", exc)
        finally:
            session.close()


def create_app(database_url: str | None = None, jobs: bool = True) -> FastAPI:
    db.init(database_url)
    from . import auth
    with db.SessionLocal() as session:
        service.seed(session)
        auth.seed(session)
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

