"""The archive as a drive (decision of 2026-12-28, research part B): the desktop app shows the documents a person may
read as virtual folders in the file manager – Windows Explorer through the Cloud Files API, Linux through FUSE.

A folder is a path of facets. The top folders are *Tags*, *Correspondents*, *Types* and *Years* (named in the reader's
language); below them a folder adds one facet each:

- ``tags`` → the top tags; ``tags/t.A`` → the documents carrying A (or a tag below it, like the list's filter) and, as
  sub-folders, the tags below A and the other tags those documents also carry; ``tags/t.A/t.B`` → documents with A
  and B, and so on, until the single document (owner's words: „wenn ein Dokument A und B hat und ich in den Ordner A
  reingehe, dort auch einen Ordner mit Tag B habe“). A tag that is in the path, or above a tag in the path, is not
  offered again; a co-occurring tag shows as its topmost ancestor that is not yet implied (Versicherung › Auto inside
  A: first *Versicherung*, inside it *Auto*).
- ``correspondents/c.X``, ``types/d.X``, ``years/y.2024`` list their documents, with tag sub-folders the same way.

Rights: exactly the documents the person may read in Docs' own spaces (auth.readable), without the shared inbox and
without another app's documents (the ERP answers per document; the drive does not ask it). A device token needs the
read scope the person granted (devices.py); everything else answers as for the person. Names are made safe for
Windows (no <>:"/\\|?*, no trailing dot or space, no CON/PRN/…, at most MAX_NAME characters) and unique per folder
regardless of letter case (" (2)"). The document id is the file's identity, never part of its name. `change` is one
short token over everything a listing shows: the app asks for it every few seconds and lists again only when it
changed. Only labels make folders, not status tags (todo, done …: states of work, not topics)."""
import hashlib
import re
from datetime import date, datetime, timezone

from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select

from . import models as m
from .commands import CommandError, Context, command

ROOTS = ("tags", "correspondents", "types", "years")
KIND_OF_ROOT = {"tags": "t", "correspondents": "c", "types": "d", "years": "y"}
MAX_NAME = 120  # characters of a name without its extension (Windows allows 255, but paths get long: MAX_PATH)
MAX_TAGS = 12  # tag levels in one path
MAX_LIMIT = 5000
LANGS = ("en", "de", "fr", "es", "it", "zh", "ja")
NAMES = {
    "en": {"tags": "Tags", "correspondents": "Correspondents", "types": "Types", "years": "Years", "none": "No date"},
    "de": {"tags": "Schlagworte", "correspondents": "Korrespondenten", "types": "Arten", "years": "Jahre", "none": "Ohne Datum"},
    "fr": {"tags": "Étiquettes", "correspondents": "Correspondants", "types": "Types", "years": "Années", "none": "Sans date"},
    "es": {"tags": "Etiquetas", "correspondents": "Corresponsales", "types": "Tipos", "years": "Años", "none": "Sin fecha"},
    "it": {"tags": "Etichette", "correspondents": "Corrispondenti", "types": "Tipi", "years": "Anni", "none": "Senza data"},
    "zh": {"tags": "标签", "correspondents": "往来方", "types": "类型", "years": "年份", "none": "无日期"},
    "ja": {"tags": "タグ", "correspondents": "取引先", "types": "種類", "years": "年", "none": "日付なし"},
}
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10)),
             "COM¹", "COM²", "COM³", "LPT¹", "LPT²", "LPT³"}
_SEGMENT = re.compile(r"([tcdy])\.([A-Za-z0-9-]{1,36})")


def safe_name(name: str, limit: int = MAX_NAME) -> str:
    """A name Windows (and every other file manager) accepts: forbidden characters become "_", runs of spaces one
    space, no leading space, no trailing dot or space, not a reserved device name, at most `limit` characters."""
    s = re.sub(r"\s+", " ", _BAD.sub("_", name or "")).strip()
    if len(s) > limit:
        s = s[:limit]
    s = s.rstrip(". ")
    if not s:
        return "_"
    if s.split(".")[0].rstrip(" ").upper() in _RESERVED:
        s = "_" + s
    return s


def unique(names: list[str], taken: set[str] | None = None, files: bool = False) -> list[str]:
    """The same names, made unique ignoring letter case (Windows, macOS): the second „X“ becomes „X (2)“ (for files
    before the extension). `taken`: names already used in the folder (the folders, when naming its files)."""
    seen = set(taken or ())
    out = []
    for n in names:
        stem, dot, ext = n.rpartition(".") if files and "." in n else (n, "", "")
        cand, i = n, 1
        while cand.casefold() in seen:
            i += 1
            cand = f"{stem} ({i}){dot}{ext}"
        seen.add(cand.casefold())
        out.append(cand)
    return out


def lang_for(ctx: Context, wanted: str | None) -> str:
    if wanted and wanted[:2].lower() in LANGS:
        return wanted[:2].lower()
    from . import auth
    u = ctx.session.get(auth.User, ctx.user_id) if ctx.user_id else None
    if u is not None and (u.lang or "")[:2] in LANGS:
        return (u.lang or "")[:2]
    for part in (ctx.locale or "").split(","):
        tag = part.strip().split(";")[0].split("-")[0].lower()
        if tag in LANGS:
            return tag
    return ctx.lang if ctx.lang in LANGS else "en"


# --- what the person may see ----------------------------------------------------------------------------------------

def _base(ctx: Context):
    """Ids of the documents the drive shows to this reader (see the module text)."""
    from . import auth
    q = select(m.Document.id).where(m.Document.owner_app == "docs", m.Document.deleted_at.is_(None))
    if ctx.user_id is not None:
        q = q.where(m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    inbox = select(auth.Space.id).where(auth.Space.kind == "inbox")
    return q.where(or_(m.Document.space_id.is_(None), m.Document.space_id.not_in(inbox)))


def _check_device(ctx: Context) -> None:
    """A device token reaches these commands only with the read scope (auth.who checks it before; again here). Another
    app's service token never: the drive is a person's view."""
    if ctx.how == "app" or ctx.user_id is None:
        raise CommandError("Only a person or their desktop app reads the archive as a drive.", 403, code="people_only")
    if ctx.how != "device":
        return
    from . import devices
    d = devices.find(ctx.session, ctx.token)
    if d is None or d.read_granted_at is None:
        raise CommandError(devices.READ_REFUSED, 403, code="device_read_scope")


class _Path:
    """A parsed folder path: its root and its facets (tag ids in order, at most one correspondent, type, year)."""

    def __init__(self, ctx: Context, segments: list[str]):
        self.root: str | None = None
        self.tags: list[str] = []
        self.correspondent: str | None = None
        self.doc_type: str | None = None
        self.year: int | None = None
        self.no_year = False
        if not segments:
            return
        if segments[0] not in ROOTS:
            raise CommandError("Folder not found.", 404, code="not_found")
        self.root = segments[0]
        for seg in segments[1:]:
            mt = _SEGMENT.fullmatch(seg)
            if mt is None:
                raise CommandError("Folder not found.", 404, code="not_found")
            kind, val = mt.groups()
            if kind == "t":
                if val in self.tags or len(self.tags) >= MAX_TAGS or ctx.session.get(m.Tag, val) is None:
                    raise CommandError("Folder not found.", 404, code="not_found")
                self.tags.append(val)
            elif kind == "c" and self.correspondent is None and ctx.session.get(m.Correspondent, val) is not None:
                self.correspondent = val
            elif kind == "d" and self.doc_type is None and ctx.session.get(m.DocType, val) is not None:
                self.doc_type = val
            elif kind == "y" and self.year is None and not self.no_year and (val == "none" or (val.isdigit() and 1000 <= int(val) <= 9999)):
                if val == "none":
                    self.no_year = True
                else:
                    self.year = int(val)
            else:
                raise CommandError("Folder not found.", 404, code="not_found")
        # the first facet below a root is of that root's kind (tags/t…, correspondents/c…, years/y…)
        first = segments[1][0] if len(segments) > 1 else None
        if first is not None and first != KIND_OF_ROOT[self.root]:
            raise CommandError("Folder not found.", 404, code="not_found")

    @property
    def facet_open(self) -> bool:
        """At a root other than tags with no value chosen yet: the folders are that root's values."""
        if self.root is None:
            return False
        return {"tags": False, "correspondents": self.correspondent is None, "types": self.doc_type is None,
                "years": self.year is None and not self.no_year}[self.root]

    @property
    def lists_files(self) -> bool:
        if self.root is None or self.facet_open:
            return False
        return self.root != "tags" or bool(self.tags)

    def query(self, ctx: Context, tree):
        q = _base(ctx)
        for t in self.tags:
            q = q.where(m.Document.id.in_(select(m.DocumentTag.document_id).where(m.DocumentTag.tag_id.in_(sorted(tree.below([t]))))))
        if self.correspondent:
            q = q.where(m.Document.correspondent_id == self.correspondent)
        if self.doc_type:
            q = q.where(m.Document.doc_type_id == self.doc_type)
        if self.year is not None:
            y = self.year
            q = q.where(or_(m.Document.doc_date.between(date(y, 1, 1), date(y, 12, 31)),
                            m.Document.doc_date.is_(None) & (m.Document.created_at >= datetime(y, 1, 1, tzinfo=timezone.utc))
                            & (m.Document.created_at < datetime(y + 1, 1, 1, tzinfo=timezone.utc))))
        if self.no_year:
            q = q.where(m.Document.doc_date.is_(None), m.Document.created_at.is_(None))
        return q


# --- answers --------------------------------------------------------------------------------------------------------

class DriveListIn(BaseModel):
    path: list[str] = Field([], description="Folder path: ids of the folders from the top, e.g. [\"tags\", \"t.<tag id>\", \"t.<tag id>\"]; "
                                            "empty: the top (tags, correspondents, types, years)")
    offset: int = Field(0, ge=0, description="Files to skip (paging; folders always come whole, with the first page)")
    limit: int = Field(1000, ge=1, le=MAX_LIMIT, description="Files per page")
    lang: str | None = Field(None, description="Language of the top folders' names (en de fr es it zh ja); default: the person's")


class DriveFolder(BaseModel):
    id: str = Field(description="Append it to the path to open this folder")
    name: str = Field(description="Name as the file manager shows it (safe for Windows, unique in its folder)")
    count: int = Field(description="Documents in it (with those in its sub-folders)")


class DriveFile(BaseModel):
    id: str = Field(description="Document id (download: GET /api/v1/device/drive/files/{id})")
    name: str = Field(description="\"<date> <title>.<ext>\", safe for Windows, unique in its folder")
    size: int
    modified: datetime = Field(description="The document's last change")
    created: datetime
    kind: str = Field(description="original | pdf (the machine-made PDF of a web page or an Office file; its original stays as it is)")
    content_type: str


class DriveListing(BaseModel):
    path: list[str]
    folders: list[DriveFolder]
    files: list[DriveFile]
    total_files: int
    next_offset: int | None = Field(None, description="Offset of the next page of files; None: this was the last")
    change: str = Field(description="Change token of the whole drive (as drive.change)")


class DriveChange(BaseModel):
    change: str = Field(description="Changes whenever a listing of the drive would: documents, their files and tags, tag, "
                                    "correspondent and type names, the person's rights, the language")
    documents: int


def served_file(d: m.Document) -> tuple[m.StoredFile | None, str]:
    """The file the drive shows of a document: the machine-made PDF of a web page or an Office file, else the newest
    original (bit for bit)."""
    from . import filing
    r = filing.rendered_file(d)
    if r is not None:
        return r, "pdf"
    mains = [f for f in d.files if f.role == "main"]
    return (max(mains, key=lambda f: f.version) if mains else None), "original"


def _ext(f: m.StoredFile) -> str:
    import mimetypes
    suffix = f.filename.rsplit(".", 1)[-1].lower() if "." in (f.filename or "") else ""
    if f.content_type == "application/pdf":
        return "pdf"
    if suffix and re.fullmatch(r"[a-z0-9]{1,8}", suffix):
        return suffix
    guess = mimetypes.guess_extension((f.content_type or "").split(";")[0].strip())
    return (guess or ".bin").lstrip(".")


def _day(d: m.Document) -> date:
    return d.doc_date or (d.created_at.date() if d.created_at else date(1970, 1, 1))


def file_name(d: m.Document, f: m.StoredFile) -> str:
    ext = _ext(f)
    title = (d.title or "").strip() or "document"
    if title.lower().endswith("." + ext):
        title = title[: -len(ext) - 1]
    return f"{safe_name(f'{_day(d).isoformat()} {title}')}.{ext}"


def _aware(t: datetime | None) -> datetime:
    if t is None:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _tag_folders(ctx: Context, tree, p: _Path, ids_q) -> list[tuple[str, str, int]]:
    """(id, name, count) of the tag sub-folders (see the module text)."""
    labels = set(ctx.session.scalars(select(m.Tag.id).where(m.Tag.kind == "label")))
    in_path = set(p.tags)
    implied = set(in_path)
    for t in p.tags:
        implied.update(tree.ancestors(t))
    top_of: dict[str, str | None] = {}

    def topmost(tag_id: str) -> str | None:
        if tag_id not in top_of:
            chain = [*reversed(tree.ancestors(tag_id)), tag_id]
            top_of[tag_id] = next((x for x in chain if x not in implied), None)
        return top_of[tag_id]

    docs_of: dict[str, set[str]] = {}
    rows = ctx.session.execute(select(m.DocumentTag.document_id, m.DocumentTag.tag_id).where(m.DocumentTag.document_id.in_(ids_q)))
    for doc_id, tag_id in rows:
        if tag_id not in labels:
            continue
        x = topmost(tag_id)
        if x is not None and x in labels:
            docs_of.setdefault(x, set()).add(doc_id)
    return [(f"t.{x}", tree.names.get(x, "?"), len(ds)) for x, ds in docs_of.items()]


def _facet_folders(ctx: Context, p: _Path, lang: str) -> list[tuple[str, str, int]]:
    base = _base(ctx)
    if p.root == "correspondents":
        rows = ctx.session.execute(select(m.Correspondent.id, m.Correspondent.name, func.count(m.Document.id))
                                   .join(m.Document, m.Document.correspondent_id == m.Correspondent.id)
                                   .where(m.Document.id.in_(base)).group_by(m.Correspondent.id, m.Correspondent.name))
        return [(f"c.{i}", n, c) for i, n, c in rows]
    if p.root == "types":
        rows = ctx.session.execute(select(m.DocType.id, m.DocType.name, func.count(m.Document.id))
                                   .join(m.Document, m.Document.doc_type_id == m.DocType.id)
                                   .where(m.Document.id.in_(base)).group_by(m.DocType.id, m.DocType.name))
        return [(f"d.{i}", n, c) for i, n, c in rows]
    years: dict[str, int] = {}
    for d, c in ctx.session.execute(select(m.Document.doc_date, m.Document.created_at).where(m.Document.id.in_(base))):
        y = str(d.year) if d is not None else str(_aware(c).year) if c is not None else "none"
        years[y] = years.get(y, 0) + 1
    return [(f"y.{y}", y if y != "none" else NAMES[lang]["none"], n) for y, n in sorted(years.items(), reverse=True)]


def listing(ctx: Context, p: DriveListIn) -> DriveListing:
    from .masterdata import tag_tree
    lang = lang_for(ctx, p.lang)
    path = _Path(ctx, list(p.path))
    tree = tag_tree(ctx.session)
    folders: list[tuple[str, str, int]]
    if path.root is None:
        base = _base(ctx)
        n = ctx.session.scalar(select(func.count()).select_from(base.subquery())) or 0
        folders = [(r, NAMES[lang][r], n) for r in ROOTS]
        sort = False
    elif path.facet_open:
        folders = _facet_folders(ctx, path, lang)
        sort = path.root != "years"
    else:
        folders = _tag_folders(ctx, tree, path, path.query(ctx, tree))
        sort = True
    if sort:
        folders.sort(key=lambda f: (f[1].casefold(), f[0]))
    names = unique([safe_name(n) for _, n, _ in folders])
    out_folders = [DriveFolder(id=i, name=nm, count=c) for (i, _, c), nm in zip(folders, names)]
    files: list[DriveFile] = []
    total = 0
    next_offset = None
    if path.lists_files:
        ids = path.query(ctx, tree)
        docs = ctx.session.scalars(select(m.Document).where(m.Document.id.in_(ids))).all()
        rows = []
        for d in docs:
            f, kind = served_file(d)
            if f is not None:
                rows.append((d, f, kind))
        rows.sort(key=lambda r: (_day(r[0]), (r[0].title or "").casefold(), r[0].id))
        fnames = unique([file_name(d, f) for d, f, _ in rows], taken={n.casefold() for n in names}, files=True)
        total = len(rows)
        page = list(zip(rows, fnames))[p.offset:p.offset + p.limit]
        files = [DriveFile(id=d.id, name=nm, size=f.size_bytes, modified=_aware(d.updated_at), created=_aware(d.created_at), kind=kind,
                           content_type="application/pdf" if kind == "pdf" else f.content_type) for (d, f, kind), nm in page]
        next_offset = p.offset + p.limit if p.offset + p.limit < total else None
    return DriveListing(path=list(p.path), folders=out_folders, files=files, total_files=total, next_offset=next_offset,
                        change=change_token(ctx, lang).change)


def change_token(ctx: Context, lang: str) -> DriveChange:
    """One short token over everything listings show (see DriveChange), from a few aggregate queries: documents (count,
    newest change), their files, how many readable documents carry each tag (tagging does not touch a document's
    updated_at), the names of tags, correspondents and types, the person's spaces. A tag moved from one document to
    another in the same moment keeps the counts: the app lists everything again every few minutes anyway."""
    from . import auth
    base = _base(ctx)
    h = hashlib.sha256(lang.encode())
    n, newest = ctx.session.execute(select(func.count(m.Document.id), func.max(m.Document.updated_at)).where(m.Document.id.in_(base))).one()
    files = ctx.session.execute(select(func.count(m.StoredFile.id), func.max(m.StoredFile.created_at))
                                .where(m.StoredFile.document_id.in_(base))).one()
    h.update(repr((n, str(newest), files[0], str(files[1]))).encode())
    h.update(repr(sorted(auth.readable(ctx.session, ctx.user_id)) if ctx.user_id else []).encode())
    for row in ctx.session.execute(select(m.DocumentTag.tag_id, func.count()).where(m.DocumentTag.document_id.in_(base))
                                   .group_by(m.DocumentTag.tag_id).order_by(m.DocumentTag.tag_id)):
        h.update(f"{row[0]}{row[1]}".encode())
    for q in (select(m.Tag.id, m.Tag.name, m.Tag.parent_id, m.Tag.kind).order_by(m.Tag.id),
              select(m.Correspondent.id, m.Correspondent.name).order_by(m.Correspondent.id),
              select(m.DocType.id, m.DocType.name).order_by(m.DocType.id)):
        for row in ctx.session.execute(q):
            h.update(repr(tuple(row)).encode())
    return DriveChange(change=h.hexdigest()[:32], documents=n or 0)


class DriveChangeIn(BaseModel):
    lang: str | None = Field(None, description="As for drive.list")


@command("drive.list", "Archive as a drive: the folders and files of one folder of the virtual tree (tags, correspondents, "
         "types, years; tag folders drill down to the tags the documents also carry); what the person may read",
         input=DriveListIn, output=DriveListing, method="GET", path="/device/drive", tag="device")
def drive_list(ctx: Context, p: DriveListIn) -> DriveListing:
    _check_device(ctx)
    return listing(ctx, p)


@command("drive.change", "Archive as a drive: the change token (list again only when it changed)", input=DriveChangeIn,
         output=DriveChange, method="GET", path="/device/drive/change", tag="device")
def drive_change(ctx: Context, p: DriveChangeIn) -> DriveChange:
    _check_device(ctx)
    return change_token(ctx, lang_for(ctx, p.lang))
