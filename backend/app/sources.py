"""Folder sources (Paperless-style consume folders), standalone and with ERP:

- `folder`: a folder inside the container. A network share (SMB/CIFS, NFS) where a scanner writes is mounted by the
  host or as a Docker volume and named here.
- `webdav`: a cloud folder over WebDAV (Nextcloud, ownCloud, most NAS).
- `m365`: OneDrive/SharePoint over Microsoft Graph: planned (needs an app registration and device-code sign-in).

Each new file becomes a document on the stack; sub-folder names can become tags. Afterwards the file is moved to a
"processed" sub-folder, deleted, or kept (then remembered by hash so it is not taken twice)."""
import hashlib
import posixpath
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from xml.etree import ElementTree

import httpx
from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, select
from sqlalchemy.orm import Mapped, mapped_column

from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base
from .models import _uuid

KINDS = ("folder", "webdav", "m365")
AFTER = ("move", "delete", "keep")
DONE_DIR = "Docs-abgelegt"


class Source(Base):
    __tablename__ = "source"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(80))
    space_id: Mapped[str | None] = mapped_column(String(36))  # where its documents go
    kind: Mapped[str] = mapped_column(String(10), default="folder")
    path: Mapped[str] = mapped_column(Text)  # folder path in the container, or WebDAV URL of the folder
    username: Mapped[str | None] = mapped_column(String(200))
    password_enc: Mapped[str | None] = mapped_column(Text)
    recursive: Mapped[bool] = mapped_column(Boolean, default=True)
    subfolder_tags: Mapped[bool] = mapped_column(Boolean, default=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    after: Mapped[str] = mapped_column(String(10), default="move")
    interval_min: Mapped[int] = mapped_column(Integer, default=5)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    seen: Mapped[list] = mapped_column(JSON, default=list)  # hashes taken while `after` is keep
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(300))


class SourceIn(s.BaseModel):
    id: str | None = None
    name: str
    kind: str = s.Field("folder", description="folder (also a mounted network share) | webdav (cloud folder) | m365 (planned)")
    path: str = s.Field(description="Folder in the container, e.g. /consume/scanner, or the WebDAV URL of the folder")
    username: str | None = None
    password: str | None = s.Field(None, description="Write only")
    recursive: bool = True
    subfolder_tags: bool = s.Field(True, description="Sub-folder names become tags")
    tags: list[str] = s.Field([], description="Tags for every file of this source")
    after: str = s.Field("move", description="move (to a sub-folder Docs-abgelegt) | delete | keep")
    interval_min: int = s.Field(5, ge=1)
    enabled: bool = False
    space_id: str | None = s.Field(None, description="Space its documents go to; default the personal space")


class SourceOut(s.BaseModel):
    id: str
    name: str
    kind: str
    path: str
    username: str | None
    has_password: bool
    recursive: bool
    subfolder_tags: bool
    tags: list[str]
    after: str
    interval_min: int
    enabled: bool
    last_run_at: datetime | None
    last_error: str | None


class SourceList(s.BaseModel):
    items: list[SourceOut]


class SourceIdIn(s.BaseModel):
    id: str


class RunOut(s.BaseModel):
    found: int = 0
    documents: int = 0
    failed: int = 0
    errors: list[str] = []


def _out(x: Source) -> SourceOut:
    return SourceOut(id=x.id, name=x.name, kind=x.kind, path=x.path, username=x.username, has_password=bool(x.password_enc),
                     recursive=x.recursive, subfolder_tags=x.subfolder_tags, tags=x.tags or [], after=x.after,
                     interval_min=x.interval_min, enabled=x.enabled, last_run_at=x.last_run_at, last_error=x.last_error)


def _get(session, sid: str) -> Source:
    x = session.get(Source, sid)
    if x is None:
        raise CommandError("Source not found.", 404)
    return x


# --- listing and taking files -------------------------------------------------------------------------

def _folder_files(x: Source) -> list[tuple[str, list[str]]]:
    """[(path, sub-folder names)]"""
    root = Path(x.path)
    if not root.is_dir():
        raise CommandError(f"The folder {x.path} does not exist in the container (is the share mounted?).", 404)
    files = root.rglob("*") if x.recursive else root.glob("*")
    out = []
    for p in files:
        rel = p.relative_to(root)
        if p.is_file() and not p.name.startswith(".") and DONE_DIR not in rel.parts and p.stat().st_size > 0:
            out.append((str(p), list(rel.parts[:-1])))
    return sorted(out)


def _dav_auth(x: Source):
    from .mail import decrypt
    return (x.username or "", decrypt(x.password_enc)) if x.password_enc else None


def _dav_list(x: Source, url: str, depth_left: int) -> list[tuple[str, list[str]]]:
    r = httpx.request("PROPFIND", url, headers={"Depth": "1"}, auth=_dav_auth(x), timeout=60)
    if r.status_code not in (207, 200):
        raise CommandError(f"WebDAV answers {r.status_code} for {url}.", 502)
    ns = {"d": "DAV:"}
    base = urlparse(url)
    out = []
    for resp in ElementTree.fromstring(r.content).findall("d:response", ns):
        href = unquote(resp.findtext("d:href", default="", namespaces=ns))
        full = f"{base.scheme}://{base.netloc}{quote(href)}" if href.startswith("/") else href
        if full.rstrip("/") == url.rstrip("/"):
            continue
        is_dir = resp.find(".//d:resourcetype/d:collection", ns) is not None
        name = posixpath.basename(href.rstrip("/"))
        if is_dir:
            if x.recursive and depth_left > 0 and name != DONE_DIR:
                out += [(u, [name] + sub) for u, sub in _dav_list(x, full.rstrip("/") + "/", depth_left - 1)]
        elif not name.startswith("."):
            out.append((full, []))
    return out


def _take(x: Source, ref: str) -> bytes:
    if x.kind == "folder":
        return Path(ref).read_bytes()
    r = httpx.get(ref, auth=_dav_auth(x), timeout=300)
    r.raise_for_status()
    return r.content


def _after(x: Source, ref: str, digest: str) -> None:
    if x.after == "keep":
        x.seen = (x.seen or [])[-5000:] + [digest]
        return
    if x.kind == "folder":
        p = Path(ref)
        if x.after == "delete":
            p.unlink(missing_ok=True)
        else:
            target = Path(x.path) / DONE_DIR / p.relative_to(x.path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), target)
        return
    if x.after == "delete":
        httpx.request("DELETE", ref, auth=_dav_auth(x), timeout=60)
    else:
        root = x.path.rstrip("/") + "/"
        httpx.request("MKCOL", root + DONE_DIR + "/", auth=_dav_auth(x), timeout=60)
        dest = root + DONE_DIR + "/" + quote(posixpath.basename(urlparse(ref).path))
        httpx.request("MOVE", ref, headers={"Destination": dest, "Overwrite": "F"}, auth=_dav_auth(x), timeout=60)


def run(ctx: Context, x: Source, limit: int = 200) -> RunOut:
    from .service import add_document, audit, tag_document
    out = RunOut()
    if x.kind == "m365":
        raise CommandError("Microsoft 365 folders are planned (Graph API with an app registration); not in this version.", 501)
    try:
        files = _folder_files(x) if x.kind == "folder" else _dav_list(x, x.path.rstrip("/") + "/", 5)
        out.found = len(files)
        for ref, subdirs in files[:limit]:
            name = posixpath.basename(ref.rstrip("/")) if x.kind != "folder" else Path(ref).name
            try:
                data = _take(x, ref)
                digest = hashlib.sha256(data).hexdigest()
                if digest in (x.seen or []):
                    continue
                d = add_document(ctx.session, data, unquote(name), None, ctx.actor, source="import", space_id=x.space_id)
                tags = list(x.tags or []) + (subdirs if x.subfolder_tags else [])
                if tags:
                    tag_document(ctx, s.TagChangeIn(id=d.id, add=tags, group=None, source="rule"))
                _after(x, ref, digest)
                ctx.session.commit()
                out.documents += 1
            except CommandError as exc:
                ctx.session.rollback()
                x = ctx.session.get(Source, x.id)
                if exc.status == 409:  # already stored: treat as taken
                    _after(x, ref, "")
                    ctx.session.commit()
                    continue
                out.failed += 1
                out.errors.append(f"{name}: {exc}")
            except (OSError, httpx.HTTPError) as exc:
                ctx.session.rollback()
                x = ctx.session.get(Source, x.id)
                out.failed += 1
                out.errors.append(f"{name}: {exc}")
        x.last_error = out.errors[-1][:300] if out.errors else None
    except CommandError as exc:
        x.last_error = str(exc)[:300]
        raise
    finally:
        x.last_run_at = datetime.now(timezone.utc)
        audit(ctx.session, ctx.actor, "source_run", None, {"source": x.name, **out.model_dump(exclude={"errors"})})
        ctx.session.commit()
    return out


# --- commands ------------------------------------------------------------------------------------------------

@command("source.list", "Folder sources (scanner shares, cloud folders)", input=s.Empty, output=SourceList, method="GET", path="/sources")
def list_sources(ctx: Context, p: s.Empty) -> SourceList:
    return SourceList(items=[_out(x) for x in ctx.session.scalars(select(Source).order_by(Source.name))])


@command("source.save", "Create or change a folder source (password write only)", input=SourceIn, output=SourceOut,
         method="POST", path="/sources", kind="propose")
def save_source(ctx: Context, p: SourceIn) -> SourceOut:
    from .mail import encrypt
    from .service import audit
    if p.kind not in KINDS or p.after not in AFTER:
        raise CommandError("kind: folder, webdav, m365; after: move, delete, keep.")
    if p.kind == "webdav" and not p.path.startswith(("http://", "https://")):
        raise CommandError("A WebDAV source needs the URL of the folder.")
    x = _get(ctx.session, p.id) if p.id else Source()
    for k in ("name", "kind", "path", "recursive", "subfolder_tags", "tags", "after", "interval_min", "enabled"):
        setattr(x, k, getattr(p, k))
    x.username = p.username or None
    from . import auth
    x.space_id = auth.default_space(ctx, p.space_id)
    if p.password:
        x.password_enc = encrypt(p.password)
    ctx.session.add(x)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "source_save", None, {"name": x.name, "kind": x.kind, "path": x.path, "after": x.after})
    return _out(x)


@command("source.delete", "Delete a folder source (stored documents stay)", input=SourceIdIn, output=s.Ok, method="DELETE",
         path="/sources/{id}", kind="propose")
def delete_source(ctx: Context, p: SourceIdIn) -> s.Ok:
    ctx.session.delete(_get(ctx.session, p.id))
    return s.Ok()


@command("source.run", "Take new files from a folder source now", input=SourceIdIn, output=RunOut, method="POST",
         path="/sources/{id}/run", kind="write")
def run_source(ctx: Context, p: SourceIdIn) -> RunOut:
    from . import auth
    x = _get(ctx.session, p.id)
    auth.require(ctx, x.space_id, write=True)
    return run(ctx, x)


def due(session) -> list[Source]:
    now = datetime.now(timezone.utc)
    out = []
    for x in session.scalars(select(Source).where(Source.enabled.is_(True), Source.kind != "m365")):
        last = x.last_run_at.replace(tzinfo=timezone.utc) if x.last_run_at and x.last_run_at.tzinfo is None else x.last_run_at
        if last is None or (now - last).total_seconds() >= x.interval_min * 60:
            out.append(x)
    return out
