"""Folder sources (Paperless-style consume folders), standalone and with ERP:

- `folder`: a folder inside the container. A network share (SMB/CIFS, NFS) where a scanner writes is mounted by the
  host or as a Docker volume and named here.
- `webdav`: a cloud folder over WebDAV (Nextcloud, ownCloud, most NAS).
- `m365`: OneDrive (personal, work or school) and SharePoint libraries over Microsoft Graph: the owner's app
  registration, device-code sign-in, delta queries (m365.py).

Each new file becomes a document on the stack; sub-folder names can become tags. Afterwards the file is moved to a
"processed" sub-folder, deleted, or kept (then remembered by path, size and modification time, so it is neither read
nor taken twice). A file that was refused or put into the quarantine is remembered the same way and by its checksum,
so it is never checked again; with "move" or "delete" it goes to the sub-folder "Docs-abgelehnt" (M1).

Only administrators set up sources (S1). A folder must lie below the consume root (DOCS_CONSUME_ROOT, default /consume)
after resolving, and symbolic links are never followed, so a source can never reach the file storage or the secret key.
Changing the address of a source that has a stored password needs the password again (it is not sent to a new host);
for Microsoft 365 a new client id or tenant needs the sign-in again."""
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

from . import m365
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
    m365: Mapped[dict | None] = mapped_column(JSON)  # Microsoft 365: client id, tenant, drive, folder, delta state (m365.py)
    separator_sheets: Mapped[bool | None] = mapped_column(Boolean)  # batch scans are split at Docs' separator sheets (pages.py); off when None
    drop_blank_pages: Mapped[bool | None] = mapped_column(Boolean)  # blank pages of a scan are left out of its copied pages (pages.py); off when None


class SourceIn(s.BaseModel):
    id: str | None = None
    name: str
    kind: str = s.Field("folder", description="folder (also a mounted network share) | webdav (cloud folder) | m365 (OneDrive, SharePoint)")
    path: str = s.Field("", description="Folder below the consume root (e.g. /consume/scanner), or the WebDAV URL of the folder; "
                                        "for m365 the folder is chosen with source.m365_folder")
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
    client_id: str | None = s.Field(None, description="m365: application (client) id of your own app registration")
    tenant: str | None = s.Field(None, description="m365: common | organizations | consumers | tenant id or domain")
    separator_sheets: bool = s.Field(False, description="Split batch scans at Docs' separator sheets (paper.separator_sheet): each run of "
                                                        "pages between two sheets becomes its own document, the scan stays as their source")
    drop_blank_pages: bool = s.Field(False, description="Leave out blank pages (no text, an empty picture) of a scan: the document is made of "
                                                        "the other pages, copied; the scan stays as its source, unchanged")


class M365Out(s.BaseModel):
    client_id: str
    tenant: str
    cloud: str
    signed_in: bool
    account: str | None = None
    drive_id: str | None = None
    item_id: str | None = None
    signin_pending: bool = False
    writes: bool = s.Field(description="Signed in with the right to move or delete files")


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
    m365: M365Out | None = None
    separator_sheets: bool = False
    drop_blank_pages: bool = False


class SourceList(s.BaseModel):
    items: list[SourceOut]
    m365_defaults: dict = s.Field({}, description="Presets for new Microsoft 365 sources (DOCS_M365_CLIENT_ID, DOCS_M365_TENANT, DOCS_M365_CLOUD)")


class SourceIdIn(s.BaseModel):
    id: str


class RunOut(s.BaseModel):
    found: int = 0
    documents: int = 0
    failed: int = 0
    errors: list[str] = []


def _out(x: Source) -> SourceOut:
    m = None
    if x.kind == "m365":
        st = x.m365 or {}
        m = M365Out(client_id=st.get("client_id") or "", tenant=st.get("tenant") or "common", cloud=m365.cloud(),
                    signed_in=bool(x.password_enc), account=x.username, drive_id=st.get("drive_id"), item_id=st.get("item_id"),
                    signin_pending=bool(st.get("device")), writes="ReadWrite" in (st.get("scope") or ""))
    return SourceOut(id=x.id, name=x.name, kind=x.kind, path=x.path, username=x.username, has_password=bool(x.password_enc),
                     recursive=x.recursive, subfolder_tags=x.subfolder_tags, tags=x.tags or [], after=x.after,
                     interval_min=x.interval_min, enabled=x.enabled, last_run_at=x.last_run_at, last_error=x.last_error,
                     shared_inbox=bool(x.shared_inbox), m365=m, separator_sheets=bool(x.separator_sheets),
                     drop_blank_pages=bool(x.drop_blank_pages))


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
    if x.kind == "m365":
        from sqlalchemy.orm import object_session
        return m365.take(object_session(x), x, ref)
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
    if x.kind == "m365":
        m365.forget(x, ref)  # handled: no longer waiting, whatever happens below
    if x.after == "keep":
        if not refused:
            x.seen = (x.seen or [])[-5000:] + [key]
        return
    if x.kind == "m365":
        from sqlalchemy.orm import object_session
        m365.after(object_session(x), x, ref, refused)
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
    seen = set(x.seen or []) | set(x.refused or [])
    names: dict[str, str] = {}
    if x.kind == "m365":
        files, names = m365.list_files(ctx.session, x, seen)
        ctx.session.commit()  # the delta position and the waiting files, before anything is taken
    else:
        files = _folder_files(x, skip) if x.kind == "folder" else _dav_list(x)
    out.found = len(files)
    todo = [f for f in files if f[2] not in seen][:limit]  # what was handled or refused before is not read again
    target = space_id or x.space_id

    def again(x: Source) -> Source:  # after a rollback; a drop folder's source is not stored
        return _get(ctx.session, x.id) if x.id else x

    for ref, subdirs, key in todo:
        if x.kind == "m365":
            name = names.get(ref) or ref
        else:
            name = posixpath.basename(unquote(urlparse(ref).path).rstrip("/")) if x.kind != "folder" else Path(ref).name
        sha = ""
        try:
            data = _take(x, ref)
            sha = "sha256:" + hashlib.sha256(data).hexdigest()
            if sha in seen:  # the same refused content under another name or date: not checked again
                _after(x, ref, key, refused=True)
                ctx.session.commit()
                continue
            made, precheck = (None, None)
            # a batch scan: one document per run of pages between separator sheets, blank pages left out if asked
            if getattr(x, "separator_sheets", None) or getattr(x, "drop_blank_pages", None):
                from .pages import add_separated
                made, precheck = add_separated(ctx, data, name, ctx.actor, "import", target, separators=bool(x.separator_sheets),
                                               drop_blank=bool(getattr(x, "drop_blank_pages", None)))
            if made is None:
                made = [add_document(ctx.session, data, name, None, ctx.actor, source="import", space_id=target, route=bool(x.shared_inbox),
                                     precheck=precheck)]
            tags = list(x.tags or []) + (subdirs if x.subfolder_tags else [])
            for d in made if tags else []:
                tag_document(ctx, s.TagChangeIn(id=d.id, add=tags, group=None, source="rule"))
            _after(x, ref, key)
            ctx.session.commit()
            out.documents += 1
        except CommandError as exc:
            ctx.session.rollback()
            if exc.code in ("m365_signin_required", "m365_throttled"):  # no use trying the other files now
                raise
            x = again(x)
            if exc.status == 409:  # already stored: treat as taken
                _after(x, ref, key)
                ctx.session.commit()
                continue
            if exc.status in (202, 422):  # quarantined or refused: remembered, never checked again (M1)
                if sha:  # (a file refused before it was read, e.g. too large, has no checksum)
                    x.refused = (x.refused or [])[-5000:] + [sha]
                    seen.add(sha)
                try:
                    _after(x, ref, key, refused=True)
                except (OSError, httpx.HTTPError, CommandError):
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
    try:
        if x.kind == "webdav":
            from .net import check_url
            check_url(x.path, ctx.session)
        if x.kind == "m365" and not x.password_enc:
            raise CommandError("Microsoft 365: not signed in (Settings › Sources › Sign in).", 400, code="m365_signin_required")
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
    return SourceList(items=[_out(x) for x in ctx.session.scalars(select(Source).order_by(Source.name))], m365_defaults=m365.defaults())


@command("source.save", "Create or change a folder source (password write only; a new address needs the password again)",
         input=SourceIn, output=SourceOut, method="POST", path="/sources", kind="propose", admin=True)
def save_source(ctx: Context, p: SourceIn) -> SourceOut:
    from .mail import encrypt
    from .auditlog import audit
    if p.kind not in KINDS or p.after not in AFTER:
        raise CommandError("kind: folder, webdav, m365; after: move, delete, keep.")
    path = p.path.strip()
    if p.kind in ("folder", "webdav") and not path:
        raise CommandError("A folder or WebDAV source needs its folder or address.", 400, code="path_required")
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
    if p.kind == "m365":
        return _save_m365(ctx, x, p)
    if p.id and x.kind == "m365":
        raise CommandError("A Microsoft 365 source stays one; create a new source for a folder or WebDAV.", 400, code="kind_fixed")
    if p.id and x.password_enc and not p.password and (x.path != path or x.kind != p.kind or (x.username or None) != (p.username or None)):
        raise CommandError("The address changed: please enter the password again.", 400, code="password_required")
    if p.id:
        from . import auth
        auth.require(ctx, x.space_id, write=True)
    _common(ctx, x, p)
    if x.path != path:
        x.seen, x.refused = [], []
    x.path = path
    x.username = p.username or None
    if p.password:
        x.password_enc = encrypt(p.password)
    ctx.session.add(x)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "source_save", None, {"name": x.name, "kind": x.kind, "path": x.path, "after": x.after,
                                                       "shared_inbox": bool(x.shared_inbox), "separator_sheets": bool(x.separator_sheets),
                                                       "drop_blank_pages": bool(x.drop_blank_pages)})
    return _out(x)


def _common(ctx: Context, x: Source, p: SourceIn) -> None:
    from . import auth, routing
    for k in ("name", "kind", "recursive", "subfolder_tags", "tags", "after", "interval_min", "enabled"):
        setattr(x, k, getattr(p, k))
    x.separator_sheets = p.separator_sheets or None
    x.drop_blank_pages = p.drop_blank_pages or None
    x.shared_inbox = p.shared_inbox or None
    x.space_id = routing.inbox_space(ctx.session, create=True).id if p.shared_inbox else auth.default_space(ctx, p.space_id)


def _save_m365(ctx: Context, x: Source, p: SourceIn) -> SourceOut:
    """Microsoft 365: client id and tenant here, the sign-in and the folder with their own commands. A new client id,
    tenant or the step from "keep" to "move"/"delete" (more rights) needs the sign-in again."""
    from . import auth
    from .auditlog import audit
    if p.id and x.kind != "m365":
        raise CommandError("Create a new source for Microsoft 365.", 400, code="kind_fixed")
    if p.id:
        auth.require(ctx, x.space_id, write=True)
    d = m365.defaults()
    client_id, tenant = m365.check_settings(p.client_id or d["client_id"], p.tenant or d["tenant"])
    st = m365.state(x)
    again = (st.get("client_id"), st.get("tenant")) != (client_id, tenant) or \
        (m365.needs_write(p.after) and "ReadWrite" not in (st.get("scope") or "ReadWrite"))
    _common(ctx, x, p)
    if again and x.password_enc:
        m365.sign_out(x)
        st = m365.state(x)
    st.update(client_id=client_id, tenant=tenant)
    x.m365 = st
    x.path = x.path or ""
    ctx.session.add(x)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "source_save", None, {"name": x.name, "kind": "m365", "tenant": tenant, "folder": x.path,
                                                       "after": x.after, "signed_out": bool(again)})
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
    return [x for x in session.scalars(select(Source).where(Source.enabled.is_(True)))
            if interval_due(x.last_run_at, x.interval_min)
            and (x.kind != "m365" or (x.password_enc and (x.m365 or {}).get("item_id")))]  # signed in, folder chosen


# --- Microsoft 365: sign-in and folder (administrators, people only) ---------------------------------------------------

class DeviceCodeOut(s.BaseModel):
    user_code: str = s.Field(description="The code to enter at Microsoft's page")
    verification_uri: str = s.Field(description="Microsoft's page, e.g. https://microsoft.com/devicelogin")
    interval: int = s.Field(description="Seconds between two source.m365_poll calls")
    expires_at: datetime
    message: str = ""


class SignInState(s.BaseModel):
    status: str = s.Field(description="pending | done | declined | expired")
    source: SourceOut


class BrowseIn(s.BaseModel):
    id: str
    drive_id: str | None = s.Field(None, description="Empty: list the drives")
    item_id: str | None = s.Field(None, description="Folder in the drive; empty: its root")
    url: str | None = s.Field(None, description="Address of a SharePoint library or folder (or a OneDrive folder link)")


class FolderIn(s.BaseModel):
    id: str
    drive_id: str
    item_id: str


def _m365_source(ctx: Context, sid: str) -> Source:
    from . import auth
    x = _get(ctx.session, sid)
    if x.kind != "m365":
        raise CommandError("This is not a Microsoft 365 source.", 400, code="not_m365")
    auth.require(ctx, x.space_id, write=True)
    return x


@command("source.m365_signin", "Microsoft 365 source: start the sign-in (device code); administrators, people only",
         input=SourceIdIn, output=DeviceCodeOut, method="POST", path="/sources/{id}/m365/signin", kind="write", admin=True, people_only=True)
def m365_signin(ctx: Context, p: SourceIdIn) -> DeviceCodeOut:
    from .auditlog import audit
    x = _m365_source(ctx, p.id)
    out = m365.start_signin(ctx.session, x)
    audit(ctx.session, ctx.actor, "m365_signin_start", None, {"source": x.name})
    return DeviceCodeOut(**out)


@command("source.m365_poll", "Microsoft 365 source: has the sign-in been completed?", input=SourceIdIn, output=SignInState,
         method="POST", path="/sources/{id}/m365/poll", kind="write", admin=True, people_only=True)
def m365_poll(ctx: Context, p: SourceIdIn) -> SignInState:
    from .auditlog import audit
    x = _m365_source(ctx, p.id)
    status = m365.poll_signin(ctx.session, x)
    if status != "pending":
        audit(ctx.session, ctx.actor, "m365_signin", None, {"source": x.name, "status": status, "account": x.username})
    return SignInState(status=status, source=_out(x))


@command("source.m365_signout", "Microsoft 365 source: forget the sign-in (the stored token)", input=SourceIdIn, output=SourceOut,
         method="POST", path="/sources/{id}/m365/signout", kind="write", admin=True, people_only=True)
def m365_signout(ctx: Context, p: SourceIdIn) -> SourceOut:
    from .auditlog import audit
    x = _m365_source(ctx, p.id)
    m365.sign_out(x)
    audit(ctx.session, ctx.actor, "m365_signout", None, {"source": x.name})
    return _out(x)


@command("source.m365_browse", "Microsoft 365 source: the drives, the folders in a folder, or the folder behind a SharePoint address",
         input=BrowseIn, output=m365.BrowseOut, method="POST", path="/sources/{id}/m365/browse", admin=True)
def m365_browse(ctx: Context, p: BrowseIn) -> m365.BrowseOut:
    return m365.browse(ctx.session, _m365_source(ctx, p.id), p.drive_id, p.item_id, p.url)


@command("source.m365_folder", "Microsoft 365 source: take new files from this folder", input=FolderIn, output=SourceOut,
         method="POST", path="/sources/{id}/m365/folder", kind="propose", admin=True)
def m365_folder(ctx: Context, p: FolderIn) -> SourceOut:
    from .auditlog import audit
    x = _m365_source(ctx, p.id)
    m365.choose(ctx.session, x, p.drive_id, p.item_id)
    audit(ctx.session, ctx.actor, "source_save", None, {"name": x.name, "kind": "m365", "folder": x.path})
    return _out(x)
