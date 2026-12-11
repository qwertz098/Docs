"""Folder sources (Paperless-style consume folders), standalone and with ERP:

- `folder`: a folder inside the container. A network share (SMB/CIFS, NFS) where a scanner writes is mounted by the
  host or as a Docker volume and named here.
- `webdav`: a cloud folder over WebDAV (Nextcloud, ownCloud, most NAS).
- `m365`: OneDrive/SharePoint over Microsoft Graph: planned (needs an app registration and device-code sign-in).

Each new file becomes a document on the stack; sub-folder names can become tags. Afterwards the file is moved to a
"processed" sub-folder, deleted, or kept (then remembered by path, size and modification time, so it is neither read
nor taken twice). A file that was refused or put into the quarantine is remembered the same way and by its checksum,
so it is never checked again; with "move" or "delete" it goes to the sub-folder "Docs-abgelehnt" (M1).

Only administrators set up sources (S1). A folder must lie below the consume root (DOCS_CONSUME_ROOT, default /consume)
after resolving, and symbolic links are never followed, so a source can never reach the file storage or the secret key.
Changing the address of a source that has a stored password needs the password again (it is not sent to a new host)."""
import hashlib
import os
import posixpath
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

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
REJECTED_DIR = "Docs-abgelehnt"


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
    seen: Mapped[list] = mapped_column(JSON, default=list)  # "path|size|mtime" of files already handled (after = keep)
    refused: Mapped[list | None] = mapped_column(JSON)  # "path|size|mtime" and "sha256:<hex>" of refused or quarantined files
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(300))
    shared_inbox: Mapped[bool | None] = mapped_column(Boolean)  # central scanner: documents get a recipient (routing.py)


class SourceIn(s.BaseModel):
    id: str | None = None
    name: str
    kind: str = s.Field("folder", description="folder (also a mounted network share) | webdav (cloud folder) | m365 (planned)")
    path: str = s.Field(description="Folder below the consume root (e.g. /consume/scanner), or the WebDAV URL of the folder")
    username: str | None = None
    password: str | None = s.Field(None, description="Write only")
    recursive: bool = True
    subfolder_tags: bool = s.Field(True, description="Sub-folder names become tags")
    tags: list[str] = s.Field([], description="Tags for every file of this source")
    after: str = s.Field("move", description="move (to a sub-folder Docs-abgelegt) | delete | keep")
    interval_min: int = s.Field(5, ge=1)
    enabled: bool = False
    space_id: str | None = s.Field(None, description="Space its documents go to; default the personal space")
    shared_inbox: bool = s.Field(False, description="Shared inbox of a central scanner: each document goes to the recipient on the "
                                                    "letter when that is sure, else it waits in the shared inbox")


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
    shared_inbox: bool = False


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
                     interval_min=x.interval_min, enabled=x.enabled, last_run_at=x.last_run_at, last_error=x.last_error,
                     shared_inbox=bool(x.shared_inbox))


def _get(session, sid: str) -> Source:
    x = session.get(Source, sid)
    if x is None:
        raise CommandError("Source not found.", 404)
    return x


# --- where folders may be ---------------------------------------------------------------------------------------

def consume_root() -> Path:
    from .config import settings
    raw = os.environ.get("DOCS_CONSUME_ROOT", "").strip()
    if raw:
        return Path(raw).resolve()
    return Path("/consume").resolve() if Path("/consume").is_dir() else (settings.data_dir / "consume").resolve()


def folder_of(path: str) -> Path:
    """The folder of a source, checked: absolute or relative to the consume root, inside it after resolving, and no
    symbolic link on the way."""
    root = consume_root()
    raw = Path(path)
    norm = Path(os.path.normpath(raw if raw.is_absolute() else root / raw))
    if norm != root and root not in norm.parents:
        raise CommandError(f"A folder source must lie below {root}.", 400, code="outside_consume_root")
    cur = norm
    while cur != root:  # no symbolic link anywhere between the root and the folder
        if cur.is_symlink():
            raise CommandError("A folder source must not be or pass through a symbolic link.", 400, code="symlink")
        cur = cur.parent
    resolved = norm.resolve()
    if resolved != root and root not in resolved.parents:
        raise CommandError(f"A folder source must lie below {root}.", 400, code="outside_consume_root")
    return norm


def _key(ref: str, size: int | None, mtime) -> str:
    return f"{ref}|{size if size is not None else ''}|{mtime or ''}"


# --- listing and taking files -------------------------------------------------------------------------

def _folder_files(x: Source, skip: Path | None = None) -> list[tuple[str, list[str], str]]:
    """[(path, sub-folder names, seen key)]; symbolic links and files outside the folder are skipped, and so is `skip`
    (the personal drop folders, when a source watches the whole consume root)."""
    root = folder_of(x.path)
    if not root.is_dir():
        raise CommandError(f"The folder {x.path} does not exist in the container (is the share mounted?).", 404)
    out = []
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if e.is_symlink() or e.name.startswith("."):
                continue
            p = Path(e.path)
            if e.is_dir(follow_symlinks=False):
                if x.recursive and e.name not in (DONE_DIR, REJECTED_DIR) and (skip is None or p != skip):
                    stack.append(p)
                continue
            if not e.is_file(follow_symlinks=False):
                continue
            st = e.stat(follow_symlinks=False)
            if st.st_size > 0:
                rel = p.relative_to(root)
                out.append((str(p), list(rel.parts[:-1]), _key(str(rel), st.st_size, int(st.st_mtime))))
    return sorted(out)


def _dav(x: Source):
    from .mail import decrypt
    from .webdav import Client
    from sqlalchemy.orm import object_session
    return Client(x.path, (x.username or "", decrypt(x.password_enc)) if x.password_enc else None, session=object_session(x))


def _dav_list(x: Source, depth_left: int = 5) -> list[tuple[str, list[str], str]]:
    client = _dav(x)
    out = []

    def walk(url: str, subs: list[str], depth: int) -> None:
        for e in client.list(url):
            if e.is_dir:
                if x.recursive and depth > 0 and e.name not in (DONE_DIR, REJECTED_DIR):
                    walk(e.url.rstrip("/") + "/", subs + [e.name], depth - 1)
            elif not e.name.startswith("."):
                out.append((e.url, subs, _key(e.url, e.size, e.modified)))
    walk(client.base, [], depth_left)
    return sorted(out)


def _take(x: Source, ref: str) -> bytes:
    if x.kind == "folder":
        p = Path(ref)
        root = folder_of(x.path)
        if p.is_symlink() or root not in p.resolve().parents:
            raise CommandError("The file is outside the source folder.", 400, code="outside_consume_root")
        return p.read_bytes()
    return _dav(x).get(ref)


def _after(x: Source, ref: str, key: str, refused: bool = False) -> None:
    """After a file was taken (or refused): remember it (keep), delete it or move it to the sub-folder. A refused file
    is never deleted: it goes to REJECTED_DIR for a look, and is remembered in any case."""
    if refused:
        x.refused = (x.refused or [])[-5000:] + [key]
    if x.after == "keep":
        if not refused:
            x.seen = (x.seen or [])[-5000:] + [key]
        return
    folder = REJECTED_DIR if refused else DONE_DIR
    if x.kind == "folder":
        root = folder_of(x.path)
        p = Path(ref)
        if p.is_symlink() or root not in p.resolve().parents:
            return
        if x.after == "delete" and not refused:
            p.unlink(missing_ok=True)
        else:
            target = root / folder / p.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), target)
        return
    client = _dav(x)
    if x.after == "delete" and not refused:
        client.delete(ref)
    else:
        client.mkcol(client.url(folder) + "/")
        client.move(ref, client.url(folder, posixpath.basename(unquote(urlparse(ref).path))))


def _in_personal(session, path: str) -> bool:
    from . import routing
    if not routing.folders_on(session):
        return False
    base = routing.personal_root()
    p = Path(os.path.normpath(path))
    return p == base or base in p.parents


def consume_files(ctx: Context, x: Source, out: RunOut, limit: int = 200, space_id: str | None = None, skip: Path | None = None) -> None:
    """Take the new files of a source (or a personal drop folder) into Docs; one file failing does not stop the others.
    Refused or quarantined files are remembered (path key and content hash) and never checked again (M1)."""
    from .filing import add_document
    from .documents import tag_document
    files = _folder_files(x, skip) if x.kind == "folder" else _dav_list(x)
    out.found = len(files)
    seen = set(x.seen or []) | set(x.refused or [])
    todo = [f for f in files if f[2] not in seen][:limit]  # what was handled or refused before is not read again
    target = space_id or x.space_id

    def again(x: Source) -> Source:  # after a rollback; a drop folder's source is not stored
        return _get(ctx.session, x.id) if x.id else x

    for ref, subdirs, key in todo:
        name = posixpath.basename(unquote(urlparse(ref).path).rstrip("/")) if x.kind != "folder" else Path(ref).name
        sha = ""
        try:
            data = _take(x, ref)
            sha = "sha256:" + hashlib.sha256(data).hexdigest()
            if sha in seen:  # the same refused content under another name or date: not checked again
                _after(x, ref, key, refused=True)
                ctx.session.commit()
                continue
            d = add_document(ctx.session, data, name, None, ctx.actor, source="import", space_id=target, route=bool(x.shared_inbox))
            tags = list(x.tags or []) + (subdirs if x.subfolder_tags else [])
            if tags:
                tag_document(ctx, s.TagChangeIn(id=d.id, add=tags, group=None, source="rule"))
            _after(x, ref, key)
            ctx.session.commit()
            out.documents += 1
        except CommandError as exc:
            ctx.session.rollback()
            x = again(x)
            if exc.status == 409:  # already stored: treat as taken
                _after(x, ref, key)
                ctx.session.commit()
                continue
            if exc.status in (202, 422):  # quarantined or refused: remembered, never checked again (M1)
                x.refused = (x.refused or [])[-5000:] + [sha]
                seen.add(sha)
                try:
                    _after(x, ref, key, refused=True)
                except (OSError, httpx.HTTPError):
                    pass
                ctx.session.commit()
            out.failed += 1
            out.errors.append(f"{name}: {exc}")
        except (OSError, httpx.HTTPError) as exc:
            ctx.session.rollback()
            x = again(x)
            out.failed += 1
            out.errors.append(f"{name}: {exc}")


def run(ctx: Context, x: Source, limit: int = 200) -> RunOut:
    from .auditlog import audit
    out = RunOut()
    if x.kind == "m365":
        raise CommandError("Microsoft 365 folders are planned (Graph API with an app registration); not in this version.", 501)
    try:
        if x.kind == "webdav":
            from .net import check_url
            check_url(x.path, ctx.session)
        skip = None
        if x.kind == "folder":
            from . import routing
            if _in_personal(ctx.session, str(folder_of(x.path))):
                raise CommandError("This folder lies in the personal drop folders; Docs files those itself.", 400, code="personal_folder")
            skip = routing.personal_root() if routing.folders_on(ctx.session) else None
        if x.shared_inbox:
            from . import routing
            x.space_id = routing.inbox_space(ctx.session, create=True).id
        sid = x.id
        consume_files(ctx, x, out, limit, skip=skip)
        x = _get(ctx.session, sid)
        x.last_error = out.errors[-1][:300] if out.errors else None
    except CommandError as exc:
        x.last_error = str(exc)[:300]
        raise
    finally:
        x.last_run_at = datetime.now(timezone.utc)
        audit(ctx.session, ctx.actor, "source_run", None, {"source": x.name, **out.model_dump(exclude={"errors"})})
        ctx.session.commit()
    return out


# --- commands (administrators) --------------------------------------------------------------------------------

@command("source.list", "Folder sources (scanner shares, cloud folders); administrators", input=s.Empty, output=SourceList,
         method="GET", path="/sources", admin=True)
def list_sources(ctx: Context, p: s.Empty) -> SourceList:
    return SourceList(items=[_out(x) for x in ctx.session.scalars(select(Source).order_by(Source.name))])


@command("source.save", "Create or change a folder source (password write only; a new address needs the password again)",
         input=SourceIn, output=SourceOut, method="POST", path="/sources", kind="propose", admin=True)
def save_source(ctx: Context, p: SourceIn) -> SourceOut:
    from .mail import encrypt
    from .auditlog import audit
    if p.kind not in KINDS or p.after not in AFTER:
        raise CommandError("kind: folder, webdav, m365; after: move, delete, keep.")
    path = p.path.strip()
    if p.kind == "webdav":
        if not path.startswith(("http://", "https://")):
            raise CommandError("A WebDAV source needs the URL of the folder.")
        from .net import check_url
        check_url(path, ctx.session)
    elif p.kind == "folder":
        path = str(folder_of(path))
        if _in_personal(ctx.session, path):
            raise CommandError("This folder lies in the personal drop folders; Docs files those itself.", 400, code="personal_folder")
    x = _get(ctx.session, p.id) if p.id else Source()
    if p.id and x.password_enc and not p.password and (x.path != path or x.kind != p.kind or (x.username or None) != (p.username or None)):
        raise CommandError("The address changed: please enter the password again.", 400, code="password_required")
    if p.id:
        from . import auth
        auth.require(ctx, x.space_id, write=True)
    for k in ("name", "kind", "recursive", "subfolder_tags", "tags", "after", "interval_min", "enabled"):
        setattr(x, k, getattr(p, k))
    x.shared_inbox = p.shared_inbox or None
    if x.path != path:
        x.seen, x.refused = [], []
    x.path = path
    x.username = p.username or None
    from . import auth, routing
    x.space_id = routing.inbox_space(ctx.session, create=True).id if p.shared_inbox else auth.default_space(ctx, p.space_id)
    if p.password:
        x.password_enc = encrypt(p.password)
    ctx.session.add(x)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "source_save", None, {"name": x.name, "kind": x.kind, "path": x.path, "after": x.after,
                                                       "shared_inbox": bool(x.shared_inbox)})
    return _out(x)


@command("source.delete", "Delete a folder source (stored documents stay)", input=SourceIdIn, output=s.Ok, method="DELETE",
         path="/sources/{id}", kind="propose", admin=True)
def delete_source(ctx: Context, p: SourceIdIn) -> s.Ok:
    from .auditlog import audit
    x = _get(ctx.session, p.id)
    ctx.session.delete(x)
    audit(ctx.session, ctx.actor, "source_delete", None, {"name": x.name})
    return s.Ok()


@command("source.run", "Take new files from a folder source now", input=SourceIdIn, output=RunOut, method="POST",
         path="/sources/{id}/run", kind="write", admin=True)
def run_source(ctx: Context, p: SourceIdIn) -> RunOut:
    from . import auth
    x = _get(ctx.session, p.id)
    auth.require(ctx, x.space_id, write=True)
    return run(ctx, x)


def due(session) -> list[Source]:
    from .schedule import interval_due
    return [x for x in session.scalars(select(Source).where(Source.enabled.is_(True), Source.kind != "m365"))
            if interval_due(x.last_run_at, x.interval_min)]
