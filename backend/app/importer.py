"""Import from Paperless-ngx, Papra and Docs backup sets. Every source yields the same records (file, title, text,
date, correspondent, type, tags with their matching rules, ASN, notes, own fields); one common part stores them.

Sources (each also a mount in Compose, read-only):
- Docs backup set (`/backups/<set>` or any folder): also the restore path for PostgreSQL, keeping the document ids.
- Paperless-ngx export: the folder (or zip) written by `document_exporter`, mounted as /import/paperless.
- Paperless-ngx API: URL and API token.
- Papra data folder: Papra's `app-data` (SQLite database and documents), mounted as /import/papra.
- Papra API: URL and API key (permissions organizations:read, documents:read, tags:read).

Files are stored as they are (never re-encoded) and pass the usual file check; text the source already has is kept,
so nothing is recognised twice. A file whose checksum is already stored in the space is skipped, so a second run only
adds what is new. Imported documents count as filed unless the source marks them as inbox. Workflows do not fire for
imported documents.
"""
import hashlib
import json
import logging
import mimetypes
import os
import re
import sqlite3
import threading
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from functools import partial
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterator

import httpx
from sqlalchemy import func, select, update

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .i18n import Msg, msg_out

log = logging.getLogger("docs.import")
PAPERLESS_MATCHING = {0: "none", 1: "any", 2: "all", 3: "exact", 4: "regex", 5: "any", 6: "auto"}


def _read_file(path: Path | None) -> bytes:
    if path is None:
        raise FileNotFoundError("file outside the set")
    return path.read_bytes()


def _matching(algorithm) -> str | None:
    return PAPERLESS_MATCHING.get(algorithm) if isinstance(algorithm, int) else None


def import_dir() -> Path:
    from .config import settings
    return Path(os.environ.get("DOCS_IMPORT_DIR") or ("/import" if Path("/import").is_dir() else settings.data_dir / "import"))


@dataclass
class TagRec:
    name: str
    color: str | None = None
    match: str | None = None
    matching: str | None = None
    group: str | None = None
    kind: str = "label"


@dataclass
class Rec:
    load: Callable[[], bytes]
    filename: str
    content_type: str | None = None
    title: str | None = None
    text: str | None = None
    doc_date: date | None = None
    correspondent: str | None = None
    doc_type: str | None = None
    tags: list[TagRec] = field(default_factory=list)
    asn: int | None = None
    note: str | None = None
    fields: dict = field(default_factory=dict)
    inbox: bool = False
    deleted: bool = False
    origin: str = ""
    doc_id: str | None = None
    space: str | None = None  # id or name of the space (Docs backups)
    added: datetime | None = None
    extra: dict = field(default_factory=dict)  # Docs backups: amount, currency, due date, sources (camera images)


@dataclass
class Result:
    total: int = 0
    new: int = 0
    skipped: int = 0
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # restore: what the person should know (nothing went wrong)


class Source:
    """A source yields records; `summary` counts without importing (for the check before a run)."""
    label = ""

    def records(self) -> Iterator[Rec]:
        raise NotImplementedError

    def summary(self) -> dict:
        raise NotImplementedError

    def tag_parents(self) -> list[tuple[TagRec, TagRec]]:
        """(tag, the tag it sits under) of the source's tag tree, after the records were read; none by default."""
        return []


def _date(v) -> date | None:
    if not v:
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, tz=timezone.utc).date()
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def _when(v) -> datetime | None:
    if not v:
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, tz=timezone.utc)
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


# --- Docs backup set -----------------------------------------------------------------------------------------------

class DocsBackup(Source):
    label = "Docs backup"

    def __init__(self, root: Path):
        from .backup_tables import RestoreState
        self.root = Path(root)
        if not (self.root / "docs.json").is_file():
            raise CommandError(f"{self.root} is not a Docs backup set (docs.json missing).")
        self.data = json.loads((self.root / "docs.json").read_text(encoding="utf-8"))
        self.state = RestoreState()  # filled by prepare(): ids matched to rows here, rows not restored, notes

    @property
    def problems(self) -> list[str]:
        return self.state.problems

    @property
    def notes(self) -> list[str]:
        return self.state.notes

    def summary(self) -> dict:
        return {"documents": len(self.data["documents"]), "tags": len(self.data["tags"]), "kind": (self.data.get("backup") or {}).get("kind", "full")}

    def prepare(self, session) -> None:
        """Restore (keep_ids): with `data/` (sets since the third review) every table that does not hang on a document,
        with its ids and the people's password hashes (backup_tables.py). Older sets: people (without password),
        spaces, memberships and groups that are not there yet."""
        from . import auth, backup, backup_tables
        notes = backup.restore_removed(self.root)  # the export of the tables an update removed (contracts, accounts)
        if (self.root / "data").is_dir():
            self.state = backup_tables.restore_before(session, self.root / "data")
            self.state.notes[:0] = notes
            return
        self.state.notes.extend(notes)
        now = datetime.now(timezone.utc)
        logins = {u.login for u in session.scalars(select(auth.User))}
        for u in self.data.get("users") or []:
            if session.get(auth.User, u["id"]) is None and u["login"] not in logins:
                session.add(auth.User(id=u["id"], name=u["name"], login=u["login"], is_admin=bool(u.get("is_admin")), active=bool(u.get("active", True)),
                                      email=u.get("email"), sessions_valid_since=now))
                logins.add(u["login"])
        session.flush()
        for sp in self.data.get("spaces") or []:
            owner_ok = sp.get("owner_id") is None or session.get(auth.User, sp["owner_id"]) is not None
            taken = sp["kind"] in ("personal", "inbox") and session.scalars(select(auth.Space).where(
                auth.Space.kind == sp["kind"], *([auth.Space.owner_id == sp["owner_id"]] if sp["kind"] == "personal" else []))).first()
            if session.get(auth.Space, sp["id"]) is None and owner_ok and not taken:
                session.add(auth.Space(id=sp["id"], name=sp["name"], kind=sp["kind"], owner_id=sp.get("owner_id")))
        session.flush()
        def person_space(space_id) -> bool:  # no person or group gets rights on an app's space (apps.py)
            sp = session.get(auth.Space, space_id)
            return sp is not None and sp.kind != "app"

        for x in self.data.get("memberships") or []:
            if person_space(x["space_id"]) and session.get(auth.User, x["user_id"]) and not session.scalars(select(auth.Membership).where(
                    auth.Membership.space_id == x["space_id"], auth.Membership.user_id == x["user_id"])).first():
                session.add(auth.Membership(space_id=x["space_id"], user_id=x["user_id"], access=x["access"]))
        for g in self.data.get("groups") or []:
            if session.get(auth.Group, g["id"]) is not None or session.scalars(select(auth.Group).where(auth.Group.name == g["name"])).first():
                continue
            session.add(auth.Group(id=g["id"], name=g["name"], description=g.get("description"), sync=bool(g.get("sync"))))
            session.flush()
            for uid in g.get("members") or []:
                if session.get(auth.User, uid):
                    session.add(auth.GroupMember(group_id=g["id"], user_id=uid))
            for a in g.get("spaces") or []:
                if person_space(a["space_id"]):
                    session.add(auth.GroupAccess(group_id=g["id"], space_id=a["space_id"], access=a["access"]))
        session.commit()

    def finish(self, session, new_ids: set[str] | None = None) -> None:
        """Restore (keep_ids): what Docs learned (backup.learned_data). Settings that are already there are merged
        (deleted words: both lists), recipient variants are added where missing. CSV column mappings of sets made before
        accounts left Docs (2026-12-12) are not restored."""
        from . import auth, routing
        learned = self.data.get("learned") or {}
        old_names = learned.get("names") or {}
        now_ids = {"tag": {t.name: t.id for t in session.scalars(select(m.Tag))},
                   "correspondent": {c.name: c.id for c in session.scalars(select(m.Correspondent))},
                   "doc_type": {d.code: d.id for d in session.scalars(select(m.DocType))}}

        def rekey(key: str) -> str | None:  # "tag:<old id>" → "tag:<id here>" by name (ids may differ after a restore)
            kind, _, old = key.partition(":")
            if kind == "cost":  # "cost:<kind code>:<category>" names no id: it stays as it is (fifth review, 9)
                return key
            name = (old_names.get(kind) or {}).get(old)
            return f"{kind}:{now_ids[kind][name]}" if kind in now_ids and name in now_ids[kind] else (key if not old_names else None)

        from .backup_tables import swap_ids
        flat = self.state.flat()  # people and spaces matched to the ones here (`learned:<space>`, addresses per person)
        for key, value in (learned.get("settings") or {}).items():
            if not (key in ("inbox", "shared_inbox", "personal_folders") or key.startswith("learned:")):
                continue
            value = {k: v for k, v in (value or {}).items() if k != "secret"}
            if key.startswith("learned:"):
                value = {part: {nk: v for k, v in (value.get(part) or {}).items() if (nk := rekey(k))} for part in ("forgot", "skip", "used", "corrected")}
            else:
                value = swap_ids(value, flat)
            key = swap_ids(key, flat)
            row = session.get(m.Setting, key)
            if row is None:
                session.add(m.Setting(key=key, value=value))
            elif key.startswith("learned:"):
                cur = dict(row.value or {})
                merged = {}
                for part in ("forgot", "skip"):
                    both = dict(cur.get(part) or {})
                    for k, items in (value.get(part) or {}).items():
                        both[k] = sorted({*both.get(k, []), *items})
                    merged[part] = both
                row.value = {**value, **cur, **merged}
        for v in learned.get("recipient_variants") or []:
            sid = flat.get(v["space_id"], v["space_id"])
            if session.get(auth.Space, sid) and not session.scalars(select(routing.RecipientVariant).where(
                    routing.RecipientVariant.variant == v["variant"], routing.RecipientVariant.space_id == sid)).first():
                session.add(routing.RecipientVariant(variant=v["variant"], space_id=sid, count=int(v["count"])))
        session.commit()
        if (self.root / "data").is_dir():
            from . import backup_tables
            backup_tables.restore_after(session, self.root / "data", new_ids or set(), self.state)
            from . import fileencryption
            marks = backup_tables.restore_quarantine_files(self.root, lambda key, content: fileencryption.put(session, key, content))
            for key, mark in marks.items():
                session.execute(update(m.Quarantine).where(m.Quarantine.storage_key == key).values(sealed=mark))
            session.commit()
        from .masterdata import forget_pool
        forget_pool(all_spaces=True)

    def records(self) -> Iterator[Rec]:
        from .backup import file_path
        spaces = {x["id"]: x["name"] for x in self.data["spaces"]}
        tags = {t["name"].lower(): t for t in self.data["tags"]}
        for d in self.data["documents"]:
            mains = sorted((f for f in d["files"] if f["role"] == "main" and f.get("backup_path")), key=lambda f: f.get("version") or 1)
            if not mains:
                continue
            main = mains[0]  # the version chain from its start; the later versions follow (store, `versions`)
            path = file_path(self.root, main)
            sources = [f for f in d["files"] if f["role"] == "source" and f.get("backup_path")]
            originals = [f for f in d["files"] if f["role"] == "original" and f.get("backup_path")]  # of documents merged into it
            copy = next((f for f in d["files"] if f["role"] == "derived" and (f.get("derived") or {}).get("how") == "unlocked"
                         and f.get("backup_path")), None)  # the unlocked copy of a password-protected PDF (pdflock.py)
            made = next((f for f in d["files"] if f["role"] == "derived" and (f.get("derived") or {}).get("how") == "rendered"
                         and f.get("backup_path")), None)  # the PDF of a web page or an Office file (render.py)
            yield Rec(load=partial(_read_file, path), filename=main["filename"], content_type=main["content_type"],
                      title=d["title"], text=d["text"] or "", doc_date=_date(d["doc_date"]), correspondent=d["correspondent"],
                      doc_type=d["doc_type"], asn=d.get("asn"), note=d.get("note"), fields=d.get("fields") or {},
                      tags=[TagRec(t["name"], tags.get(t["name"].lower(), {}).get("color"), tags.get(t["name"].lower(), {}).get("match"),
                                   tags.get(t["name"].lower(), {}).get("matching"), t.get("group"), t.get("kind", "label")) for t in d["tags"]],
                      inbox=d["status"] == "inbox", deleted=bool(d.get("deleted_at")), origin=f"docs:{d['id']}", doc_id=d["id"],
                      space=self.state.ids.get("space", {}).get(d["space_id"], d["space_id"]) if d["space_id"] else None,
                      added=_when(d.get("created_at")),
                      extra={"amount": d.get("amount"), "currency": d.get("currency"), "due_date": d.get("due_date"),
                             "space_name": spaces.get(d["space_id"]),
                             "sources": [(f["filename"], f["content_type"], file_path(self.root, f)) for f in sources],
                             "originals": [(f["filename"], f["content_type"], file_path(self.root, f), f.get("original_of"), f.get("sha256"))
                                           for f in originals],
                             "first_by": main.get("created_by"),
                             "versions": [(f.get("version") or n, f["filename"], f["content_type"], file_path(self.root, f), f.get("created_by"))
                                          for n, f in enumerate(mains[1:], 2)],
                             "unlocked": (copy["filename"], file_path(self.root, copy), copy.get("derived") or {}, copy["sha256"]) if copy else None,
                             "rendered": (made["filename"], file_path(self.root, made), made.get("derived") or {}, made["sha256"]) if made else None})


    def tag_parents(self) -> list[tuple[TagRec, TagRec]]:
        """The labels of docs.json under their parent (sets since the tag hierarchy; a set with `data/` already brought
        the tag table as it was). A parent nobody's document carries comes back too."""
        return _parents_of({t["id"]: t for t in self.data.get("tags") or [] if t.get("kind", "label") == "label"},
                           lambda t: TagRec(t["name"], t.get("color"), t.get("match"), t.get("matching"), t.get("group")), "parent_id")


def _parents_of(rows: dict, rec: Callable[[dict], TagRec], *keys: str) -> list[tuple[TagRec, TagRec]]:
    """(child, parent) of tag rows by id whose parent field (the first of `keys` a row has) names another row."""
    out = []
    for row in rows.values():
        parent = next((row[k] for k in keys if row.get(k) is not None), None)
        if parent is not None and parent in rows and rows[parent] is not row and row.get("name") and rows[parent].get("name"):
            out.append((rec(row), rec(rows[parent])))
    return out


def link_tag_parents(session, pairs: list[tuple[TagRec, TagRec]]) -> int:
    """Put imported labels under their parent as the source had them. Only a label without a parent here is moved (an
    order made here stays), never into a circle, deeper than masterdata.MAX_TAG_DEPTH or next to a namesake. Missing
    parents are created. Returns how many were put under a parent."""
    from .masterdata import MAX_TAG_DEPTH, tag_tree
    if not pairs:
        return 0
    tree = tag_tree(session)
    done = 0
    for child_rec, parent_rec in pairs:
        child, parent = _tag(session, child_rec), _tag(session, parent_rec)
        tree.parent.setdefault(child.id, child.parent_id)
        tree.parent.setdefault(parent.id, parent.parent_id)
        if child.parent_id or child.id == parent.id or "status" in (child.kind, parent.kind) or parent.id in tree.below([child.id]):
            continue
        if 1 + len(tree.ancestors(parent.id)) + tree.height(child.id) > MAX_TAG_DEPTH:
            continue
        if session.scalars(select(m.Tag.id).where(m.Tag.name == child.name, m.Tag.kind == child.kind, m.Tag.parent_id == parent.id)).first():
            continue
        child.parent_id = parent.id
        tree.parent[child.id] = parent.id
        tree.children.setdefault(parent.id, []).append(child.id)
        done += 1
    session.flush()
    return done


# --- Paperless-ngx export (document_exporter) -----------------------------------------------------------------------

class _Folder:
    """A folder or a zip file, read the same way."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.zip = zipfile.ZipFile(self.path) if self.path.is_file() and zipfile.is_zipfile(self.path) else None
        if self.zip is None and not self.path.is_dir():
            raise CommandError(f"{self.path} is neither a folder nor a zip file.")

    def names(self) -> list[str]:
        if self.zip:
            return [n for n in self.zip.namelist() if not n.endswith("/")]
        return [p.relative_to(self.path).as_posix() for p in self.path.rglob("*") if p.is_file()]

    def read(self, name: str) -> bytes:
        name = str(PurePosixPath(name))
        if name.startswith("/") or ".." in PurePosixPath(name).parts:
            raise CommandError(f"Unsafe path in the export: {name}")
        if self.zip:
            return self.zip.read(name)
        return (self.path / name).read_bytes()


class PaperlessExport(Source):
    label = "Paperless-ngx export"

    def __init__(self, path: Path, include_trash: bool = False):
        self.folder = self._find(Path(path))
        self.include_trash = include_trash
        names = self.folder.names()
        manifests = [n for n in names if PurePosixPath(n).name == "manifest.json"]
        if not manifests:
            raise CommandError("No manifest.json found: point to the folder or zip written by Paperless-ngx's document_exporter.")
        self.prefix = str(PurePosixPath(manifests[0]).parent)
        self.prefix = "" if self.prefix == "." else self.prefix + "/"
        meta = self.prefix + "metadata.json"
        if meta in names and "__crypto__" in self.folder.read(meta).decode("utf-8", "replace"):
            raise CommandError("This export is encrypted with a passphrase; export again without --passphrase, or use the API import.")
        items = json.loads(self.folder.read(manifests[0]))
        for n in names:  # --split-manifest: one <name>-manifest.json per document
            if n.endswith("-manifest.json"):
                items += json.loads(self.folder.read(n))
        self.items = items

    @staticmethod
    def _find(path: Path) -> _Folder:
        if path.is_dir() and not (path / "manifest.json").exists():
            zips = sorted(path.glob("*.zip"))
            if zips and not any(path.rglob("manifest.json")):
                return _Folder(zips[-1])
        return _Folder(path)

    def _of(self, model: str) -> dict:
        return {x["pk"]: x for x in self.items if x.get("model") == model}

    def summary(self) -> dict:
        docs = [x for x in self.items if x.get("model") == "documents.document"]
        return {"documents": len([d for d in docs if self.include_trash or not d["fields"].get("deleted_at")]),
                "trashed": len([d for d in docs if d["fields"].get("deleted_at")]), "tags": len(self._of("documents.tag")),
                "correspondents": len(self._of("documents.correspondent")), "types": len(self._of("documents.documenttype"))}

    def tag_parents(self) -> list[tuple[TagRec, TagRec]]:
        """Nested tags of Paperless-ngx (2.19 and later: `parent`, stored by its tree as `tn_parent`); inbox tags are not
        imported as tags."""
        rows = {pk: x["fields"] for pk, x in self._of("documents.tag").items() if not x["fields"].get("is_inbox_tag")}
        return _parents_of(rows, lambda t: TagRec(t["name"], t.get("color"), t.get("match") or None, _matching(t.get("matching_algorithm"))),
                           "parent", "tn_parent")

    def records(self) -> Iterator[Rec]:
        tags, corr, types = self._of("documents.tag"), self._of("documents.correspondent"), self._of("documents.documenttype")
        fields_def = self._of("documents.customfield")
        notes: dict[int, list[str]] = {}
        for x in self.items:
            if x.get("model") == "documents.note" and not x["fields"].get("deleted_at"):
                notes.setdefault(x["fields"]["document"], []).append(x["fields"].get("note") or "")
        custom: dict[int, dict] = {}
        for x in self.items:
            if x.get("model") == "documents.customfieldinstance":
                f = x["fields"]
                definition = fields_def.get(f.get("field"), {}).get("fields", {})
                value = next((f[k] for k in f if k.startswith("value_") and f[k] not in (None, "", [])), None)
                if definition.get("data_type") == "select" and value is not None:
                    opts = {o.get("id"): o.get("label") for o in (definition.get("extra_data") or {}).get("select_options", []) if isinstance(o, dict)}
                    value = opts.get(value, value)
                if value is not None:
                    custom.setdefault(f["document"], {})[definition.get("name", f"field {f.get('field')}")] = value
        for x in self.items:
            if x.get("model") != "documents.document":
                continue
            f = x["fields"]
            if f.get("deleted_at") and not self.include_trash:
                continue
            name = x.get("__exported_file_name__")
            if not name:
                continue
            tag_recs, inbox = [], False
            for pk in f.get("tags") or []:
                t = tags.get(pk, {}).get("fields", {})
                if not t:
                    continue
                if t.get("is_inbox_tag"):
                    inbox = True
                    continue
                tag_recs.append(TagRec(t["name"], t.get("color"), t.get("match") or None, _matching(t.get("matching_algorithm"))))
            ctype = f.get("mime_type") or mimetypes.guess_type(f.get("original_filename") or name)[0]
            note = "\n\n".join(n for n in notes.get(x["pk"], []) if n) or None
            yield Rec(load=partial(self.folder.read, self.prefix + name), filename=f.get("original_filename") or PurePosixPath(name).name,
                      content_type=ctype, title=f.get("title") or None, text=f.get("content") or None, doc_date=_date(f.get("created")),
                      correspondent=corr.get(f.get("correspondent"), {}).get("fields", {}).get("name"),
                      doc_type=types.get(f.get("document_type"), {}).get("fields", {}).get("name"), tags=tag_recs,
                      asn=f.get("archive_serial_number"), note=note, fields={**custom.get(x["pk"], {}), "paperless_id": x["pk"]},
                      inbox=inbox, deleted=bool(f.get("deleted_at")), origin=f"paperless:{x['pk']}", added=_when(f.get("added")))


# --- Paperless-ngx API ---------------------------------------------------------------------------------------------

class PaperlessApi(Source):
    label = "Paperless-ngx API"

    def __init__(self, url: str, token: str, session=None):
        if not url.startswith(("http://", "https://")) or not token:
            raise CommandError("Paperless-ngx: the address (https://…) and an API token are needed (Profile › API token).")
        from .net import client
        self.base = url.rstrip("/").removesuffix("/api")
        self.client = client(session, headers={"Authorization": f"Token {token}", "Accept": "application/json; version=9"}, timeout=120,
                             follow_redirects=False)

    def _get(self, path: str, **params) -> dict:
        r = self.client.get(path if path.startswith("http") else f"{self.base}/api/{path}", params=params or None)
        if r.status_code in (401, 403):
            raise CommandError("Paperless-ngx refuses the token (401/403).", 502)
        r.raise_for_status()
        return r.json()

    def _all(self, path: str) -> Iterator[dict]:
        from .net import same_origin
        page = self._get(path, page_size=100)
        while True:
            yield from page.get("results", [])
            nxt = page.get("next")
            if not nxt:
                break
            if not same_origin(self.base, nxt):  # the token goes only to the server it was given for (S14)
                raise CommandError("Paperless-ngx answered a next page on another server; stopped.", 502, code="foreign_next")
            page = self._get(nxt)

    def summary(self) -> dict:
        return {"documents": self._get("documents/", page_size=1).get("count", 0), "tags": self._get("tags/", page_size=1).get("count", 0),
                "correspondents": self._get("correspondents/", page_size=1).get("count", 0),
                "types": self._get("document_types/", page_size=1).get("count", 0)}

    def tag_parents(self) -> list[tuple[TagRec, TagRec]]:
        rows = {k: t for k, t in getattr(self, "_tags", {}).items() if not t.get("is_inbox_tag")}
        return _parents_of(rows, lambda t: TagRec(t["name"], t.get("color"), t.get("match") or None, _matching(t.get("matching_algorithm"))),
                           "parent")

    def records(self) -> Iterator[Rec]:
        tags = {t["id"]: t for t in self._all("tags/")}
        self._tags = tags  # for tag_parents (nested tags, Paperless-ngx 2.19 and later)
        corr = {c["id"]: c["name"] for c in self._all("correspondents/")}
        types = {t["id"]: t["name"] for t in self._all("document_types/")}
        try:
            custom = {c["id"]: c for c in self._all("custom_fields/")}
        except httpx.HTTPError:
            custom = {}
        for d in self._all("documents/"):
            tag_recs, inbox = [], False
            for pk in d.get("tags") or []:
                t = tags.get(pk)
                if not t:
                    continue
                if t.get("is_inbox_tag"):
                    inbox = True
                    continue
                tag_recs.append(TagRec(t["name"], t.get("color"), t.get("match") or None, _matching(t.get("matching_algorithm"))))
            notes: list = d["notes"] if isinstance(d.get("notes"), list) else []
            fields = {"paperless_id": d["id"]}
            for cf in d.get("custom_fields") or []:
                definition = custom.get(cf.get("field"), {})
                value = cf.get("value")
                if definition.get("data_type") == "select" and value is not None:
                    opts = {o.get("id"): o.get("label") for o in (definition.get("extra_data") or {}).get("select_options", []) if isinstance(o, dict)}
                    value = opts.get(value, value)
                if value not in (None, "", []):
                    fields[definition.get("name", f"field {cf.get('field')}")] = value
            yield Rec(load=partial(self._file, d["id"]), filename=d.get("original_file_name") or f"{d['id']}.pdf", content_type=None,
                      title=d.get("title") or None, text=d.get("content") or None, doc_date=_date(d.get("created_date") or d.get("created")),
                      correspondent=corr.get(d.get("correspondent")), doc_type=types.get(d.get("document_type")), tags=tag_recs,
                      asn=d.get("archive_serial_number"), note="\n\n".join(n.get("note", "") for n in notes if isinstance(n, dict)) or None,
                      fields=fields, inbox=inbox, origin=f"paperless:{d['id']}", added=_when(d.get("added")))

    def _file(self, doc_id: int) -> bytes:
        r = self.client.get(f"{self.base}/api/documents/{doc_id}/download/", params={"original": "true"})
        r.raise_for_status()
        return r.content


# --- Papra data folder (app-data) ----------------------------------------------------------------------------------

class PapraData(Source):
    """Reads Papra's SQLite database and its documents folder directly (mounted read-only). Files that Papra keeps
    encrypted at rest cannot be read this way; use the API import for those."""
    label = "Papra data folder"

    def __init__(self, path: Path, include_trash: bool = False):
        root = Path(path)
        dbs = [p for p in [root / "db" / "db.sqlite", root / "db.sqlite", *root.rglob("*.sqlite"), *root.rglob("*.db")] if p.is_file()]
        if not dbs:
            raise CommandError("No Papra database found: mount Papra's app-data folder (with db/db.sqlite and documents/).")
        self.db_path = dbs[0]
        docs_dir = [p for p in [root / "documents", root / "app-data" / "documents"] if p.is_dir()]
        self.files_root = docs_dir[0] if docs_dir else root
        self.include_trash = include_trash
        self.con = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        self.con.row_factory = sqlite3.Row
        self.cols = {r[1] for r in self.con.execute("PRAGMA table_info(documents)")}
        if not self.cols:
            raise CommandError(f"{self.db_path} has no documents table; is it Papra's database?")

    def _c(self, *names: str) -> str | None:
        return next((n for n in names if n in self.cols), None)

    def _rows(self) -> list[sqlite3.Row]:
        deleted = self._c("is_deleted", "isDeleted")
        where = "" if self.include_trash or not deleted else f" WHERE COALESCE({deleted}, 0) = 0"
        return list(self.con.execute(f"SELECT * FROM documents{where}"))

    def summary(self) -> dict:
        orgs = [dict(r) for r in self.con.execute("SELECT * FROM organizations")] if self._has("organizations") else []
        return {"documents": len(self._rows()), "tags": self.con.execute("SELECT COUNT(*) FROM tags").fetchone()[0] if self._has("tags") else 0,
                "organizations": [o.get("name") for o in orgs]}

    def _has(self, table: str) -> bool:
        return bool(self.con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())

    def records(self) -> Iterator[Rec]:
        tag_rows = {r["id"]: dict(r) for r in self.con.execute("SELECT * FROM tags")} if self._has("tags") else {}
        links: dict[str, list[str]] = {}
        if self._has("documents_tags"):
            dt_cols = {r[1] for r in self.con.execute("PRAGMA table_info(documents_tags)")}
            dcol = "document_id" if "document_id" in dt_cols else "documentId"
            tcol = "tag_id" if "tag_id" in dt_cols else "tagId"
            for r in self.con.execute(f"SELECT {dcol}, {tcol} FROM documents_tags"):
                links.setdefault(r[0], []).append(r[1])
        k = {n: self._c(*v) for n, v in {
            "name": ("name",), "original": ("original_name", "originalName"), "mime": ("mime_type", "mimeType"), "content": ("content",),
            "key": ("original_storage_key", "originalStorageKey"), "date": ("document_date", "documentDate"),
            "created": ("created_at", "createdAt"), "notes": ("notes",), "enc": ("file_encryption_algorithm", "fileEncryptionAlgorithm"),
            "deleted": ("is_deleted", "isDeleted")}.items()}
        for row in self._rows():
            r = dict(row)
            if k["enc"] and r.get(k["enc"]):
                yield Rec(load=lambda: (_ for _ in ()).throw(CommandError("encrypted at rest in Papra: use the API import")),
                          filename=r.get(k["original"]) or r.get(k["name"]) or r["id"], origin=f"papra:{r['id']}")
                continue
            key = r.get(k["key"]) or ""
            path = (self.files_root / key).resolve()
            if not path.is_relative_to(self.files_root.resolve()):
                continue
            yield Rec(load=partial(_read_file, path), filename=r.get(k["original"]) or r.get(k["name"]) or r["id"],
                      content_type=r.get(k["mime"]), title=Path(r.get(k["name"]) or "").stem or None, text=r.get(k["content"]) or None,
                      doc_date=_date(r.get(k["date"])), note=r.get(k["notes"]) or None, fields={"papra_id": r["id"]},
                      tags=[TagRec(tag_rows[t]["name"], tag_rows[t].get("color")) for t in links.get(r["id"], []) if t in tag_rows],
                      deleted=bool(k["deleted"] and r.get(k["deleted"])), origin=f"papra:{r['id']}", added=_when(r.get(k["created"])))


# --- Papra API -----------------------------------------------------------------------------------------------------

class PapraApi(Source):
    label = "Papra API"

    def __init__(self, url: str, token: str, include_trash: bool = False, session=None):
        if not url.startswith(("http://", "https://")) or not token:
            raise CommandError("Papra: the address (https://…) and an API key are needed (permissions organizations:read, documents:read, tags:read).")
        from .net import client
        self.base = url.rstrip("/").removesuffix("/api") + "/api"
        self.client = client(session, headers={"Authorization": f"Bearer {token}"}, timeout=120, follow_redirects=False)
        self.include_trash = include_trash

    def _get(self, path: str, **params) -> dict:
        r = self.client.get(f"{self.base}/{path}", params=params or None)
        if r.status_code in (401, 403):
            raise CommandError(f"Papra refuses the key for {path} (401/403): check the key's permissions.", 502)
        r.raise_for_status()
        return r.json()

    def _orgs(self) -> list[dict]:
        return self._get("organizations").get("organizations", [])

    def _docs(self, org: str, deleted: bool = False) -> Iterator[dict]:
        page = 0
        while True:
            data = self._get(f"organizations/{org}/documents" + ("/deleted" if deleted else ""), pageIndex=page, pageSize=100,
                             **({} if deleted else {"sortField": "createdAt", "sortOrder": "asc"}))
            docs = data.get("documents", [])
            yield from docs
            if len(docs) < 100 or (page + 1) * 100 >= data.get("documentsCount", 0):
                break
            page += 1

    def summary(self) -> dict:
        out: dict[str, Any] = {"documents": 0, "organizations": []}
        for o in self._orgs():
            out["organizations"].append(o.get("name"))
            out["documents"] += self._get(f"organizations/{o['id']}/documents", pageIndex=0, pageSize=1).get("documentsCount", 0)
        return out

    def records(self) -> Iterator[Rec]:
        for o in self._orgs():
            batches = [self._docs(o["id"])] + ([self._docs(o["id"], deleted=True)] if self.include_trash else [])
            for batch in batches:
                for d in batch:
                    yield Rec(load=partial(self._file, o["id"], d["id"]), filename=d.get("originalName") or d.get("name") or d["id"],
                              content_type=d.get("mimeType"), title=Path(d.get("name") or "").stem or None, text=d.get("content") or None,
                              doc_date=_date(d.get("documentDate")), note=d.get("notes") or None, fields={"papra_id": d["id"]},
                              tags=[TagRec(t["name"], t.get("color")) for t in d.get("tags") or [] if isinstance(t, dict) and t.get("name")],
                              deleted=bool(d.get("isDeleted") or d.get("deletedAt")), origin=f"papra:{d['id']}", added=_when(d.get("createdAt")))

    def _file(self, org: str, doc: str) -> bytes:
        r = self.client.get(f"{self.base}/organizations/{org}/documents/{doc}/file")
        r.raise_for_status()
        return r.content


# --- storing -------------------------------------------------------------------------------------------------------

def _tag(session, rec: TagRec) -> m.Tag:
    t = session.scalars(select(m.Tag).where(func.lower(m.Tag.name) == rec.name.strip().lower()).order_by(m.Tag.kind.desc())).first()
    if t is None:
        t = m.Tag(name=rec.name.strip()[:120], kind="label", group=rec.group or None)
        if rec.color and re.fullmatch(r"#[0-9a-fA-F]{6}", rec.color):
            t.color = rec.color
        if rec.matching in ("none", "any", "all", "exact", "regex", "auto"):
            t.matching = rec.matching
        if rec.match:
            t.match = rec.match
        session.add(t)
        session.flush()
    return t


def _doc_type(session, name: str) -> m.DocType:
    t = session.scalars(select(m.DocType).where((func.lower(m.DocType.name) == name.lower()) | (m.DocType.code == name))).first()
    if t is None:  # Paperless-ngx "Mahnung" or "Gutschrift": the built-in payment reminder or credit note type
        from .suggest import builtin_type
        code = builtin_type(None, name)
        t = session.scalars(select(m.DocType).where(m.DocType.code == code)).first() if code else None
    if t is None:
        code = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:40] or "type"
        while session.scalars(select(m.DocType).where(m.DocType.code == code)).first():
            code = (code[:36] + "_" + os.urandom(2).hex())
        t = m.DocType(code=code, name=name[:120])
        session.add(t)
        session.flush()
    return t


def _space(session, rec: Rec, default: str | None) -> str | None:
    if default:
        return default
    from . import auth
    if rec.space and session.get(auth.Space, rec.space):
        return rec.space
    name = rec.extra.get("space_name")
    if name:
        sp = session.scalars(select(auth.Space).where(auth.Space.name == name)).first()
        if sp:
            return sp.id
    return None


def _later_versions(session, doc: m.Document, rec: Rec, actor: str) -> None:
    """A Docs backup: the versions after the first (document.add_version), stored as they were (bit for bit, same
    number and author, the same file check as an upload); the document keeps the text of its newest version from the
    set, and its preview is made from that version."""
    from . import filing, sandbox, storage
    if rec.extra.get("first_by"):
        for f in doc.files:
            if f.role == "main":
                f.created_by = rec.extra["first_by"]
    newest = None
    for version, name, ctype, path, by in rec.extra.get("versions") or []:
        if path is None or not Path(path).is_file():
            continue
        data = Path(path).read_bytes()
        res, stored = filing.check_file(session, data, name, ctype, actor, "import", doc.space_id)
        filing._store_file(session, doc, data, name, stored, "main", int(version), res, by or actor)
        newest = (data, stored, int(version))
    if newest is None:
        return
    for old in [f for f in doc.files if f.role == "derived"]:
        storage.remove(old.storage_key)
        session.delete(old)
    thumb = sandbox.thumbnail(newest[0], newest[1])
    if thumb:
        filing._store_file(session, doc, thumb, "thumbnail.webp", "image/webp", "derived", newest[2], None)
    session.flush()
    session.refresh(doc)


def _rendered(rec: Rec) -> tuple[bytes, dict] | None:
    """A backup set's PDF of a web page or an Office file (render.py) and what the set says about it, when its bytes are
    the ones the set names: it comes back as it was, so no renderer is needed after a restore."""
    got = (rec.extra or {}).get("rendered")
    if not got or got[1] is None or not Path(got[1]).is_file():
        return None
    pdf = Path(got[1]).read_bytes()
    return (pdf, got[2] or {}) if hashlib.sha256(pdf).hexdigest() == got[3] else None


def store(session, rec: Rec, actor: str, space_id: str | None = None, keep_ids: bool = False) -> str:
    """One record: 'new', or 'skipped' when its file is already stored."""
    from . import auditlog, filing, masterdata, search
    data = rec.load()
    rendered = _rendered(rec)
    given = rendered[0] if rendered and rendered[1].get("from_sha256") == hashlib.sha256(data).hexdigest() else None
    sources = []
    for name, ctype, path in rec.extra.get("sources") or []:
        if path is not None and Path(path).is_file():
            sources.append((name, ctype, Path(path).read_bytes()))
    try:
        doc = filing.add_document(session, data, rec.filename, rec.content_type, actor, source="import", title=rec.title,
                                   sources=sources or None, keep_metadata=True, space_id=_space(session, rec, space_id),
                                   text=rec.text, text_source="external",
                                   quiet=True, doc_id=rec.doc_id if keep_ids else None, rendered=given)
    except CommandError as exc:
        if exc.status == 409:
            return "skipped"
        raise
    _later_versions(session, doc, rec, actor)
    for name, ctype, path, of, sha in rec.extra.get("originals") or []:  # the originals of documents merged into it, bit for bit
        if path is not None and Path(path).is_file():
            raw = Path(path).read_bytes()
            if sha and hashlib.sha256(raw).hexdigest() != sha:
                continue
            f = filing._store_file(session, doc, raw, name, ctype, "original", 1, None, actor)
            f.check_detail = {"original_of": of or {}}
    doc.doc_date = rec.doc_date or doc.doc_date
    if rec.correspondent:
        doc.correspondent_id = masterdata._correspondent(session, rec.correspondent).id
    if rec.doc_type:
        doc.doc_type_id = _doc_type(session, rec.doc_type).id
    if rec.asn is not None:
        from . import paper
        r = paper.default_range(session)
        if paper.taken(session, r, rec.asn, doc.id) is None:
            doc.asn, doc.asn_range_id = rec.asn, r.id
            r.next_number = max(int(r.next_number or 1), rec.asn + 1)
    if rec.note:
        doc.note = rec.note
    if rec.fields:
        doc.fields = {**(doc.fields or {}), **{str(k)[:60]: v for k, v in rec.fields.items()}}
    ex = rec.extra
    if ex.get("amount") is not None:
        doc.amount, doc.currency = ex["amount"], ex.get("currency") or "EUR"
    if ex.get("due_date"):
        doc.due_date = _date(ex["due_date"])
    have = {t.id for t in doc.tags}
    for tr in rec.tags:
        t = _tag(session, tr)
        if t.id not in have:
            session.add(m.DocumentTag(document_id=doc.id, tag_id=t.id, source="import"))
            have.add(t.id)
    doc.status = "inbox" if rec.inbox else "filed"
    if rec.added:
        doc.created_at = rec.added
    if rec.deleted:
        doc.deleted_at = datetime.now(timezone.utc)
    session.flush()
    session.refresh(doc)
    unlocked = ex.get("unlocked")  # a backup set's unlocked copy of a password-protected PDF: back without the password
    if unlocked and unlocked[1] is not None and Path(unlocked[1]).is_file():
        pdf = Path(unlocked[1]).read_bytes()
        if hashlib.sha256(pdf).hexdigest() == unlocked[3]:
            from . import pdflock
            pdflock.restore_copy(session, doc, pdf, unlocked[0], unlocked[2], actor)
    if rendered and filing.rendered_file(doc) is None:  # a later version's PDF of a web page or an Office file
        filing.restore_rendered(session, doc, rendered[0], rendered[1], actor)
    search.index(session, doc)
    auditlog.audit(session, actor, "import", doc.id, {"origin": rec.origin, "file": rec.filename})
    return "new"


def run(session, source: Source, actor: str = "import", space_id: str | None = None, keep_ids: bool = False,
        progress: Callable[[Result], bool] | None = None) -> Result:
    """Import every record, one commit per document. `progress` may return False to stop."""
    res = Result()
    new_ids: set[str] = set()
    if keep_ids and hasattr(source, "prepare"):
        source.prepare(session)
    for rec in source.records():
        res.total += 1
        try:
            state = store(session, rec, actor, space_id, keep_ids)
            session.commit()
            res.new += state == "new"
            if state == "new" and rec.doc_id:
                new_ids.add(rec.doc_id)
            res.skipped += state == "skipped"
        except Exception as exc:  # noqa: BLE001  one bad document does not stop the import
            session.rollback()
            res.errors.append(Msg("doc_failed", "{0}: {1}", rec.filename, str(exc)[:280]))
        if progress and progress(res) is False:
            break
    session.commit()
    try:  # the source's tag tree: after the documents, so the tags are there (a parent without documents is created)
        link_tag_parents(session, source.tag_parents())
        session.commit()
    except Exception as exc:  # noqa: BLE001  the documents are in; only the order of the tags is missing
        session.rollback()
        res.errors.append(Msg("tag_tree_failed", "Tag tree: {0}", str(exc)[:280]))
    if keep_ids and hasattr(source, "finish"):
        source.finish(session, new_ids)
        res.errors.extend(getattr(source, "problems", []))  # rows of data/ that could not be restored, named
        res.notes.extend(getattr(source, "notes", []))
    return res


# --- background job and commands -----------------------------------------------------------------------------------

JOB: dict = {"state": "idle"}
_lock = threading.Lock()
JOB_KEY = "import_job"


def _save_job() -> None:
    """The progress is kept in the database too (W12), so it survives a restart; an import that was running when Docs
    stopped shows as stopped."""
    from . import db
    value = {k: v for k, v in JOB.items() if k in ImportJobOut.model_fields}
    try:
        with db.SessionLocal() as session:
            row = session.get(m.Setting, JOB_KEY)
            if row is None:
                session.add(m.Setting(key=JOB_KEY, value=value))
            else:
                row.value = value
            session.commit()
    except Exception as exc:  # noqa: BLE001  progress is a convenience; the import itself goes on
        log.warning("import progress not saved: %s", exc)


def _load_job(session) -> dict:
    row = session.get(m.Setting, JOB_KEY)
    value = dict(row.value) if row is not None and row.value else {"state": "idle"}
    if value.get("state") == "running":
        if not value.get("message"):
            value.update(message=Msg("restarted", "Docs was restarted during the import."))
            value["notes"] = [msg_out(value["message"])]
        value["state"] = "stopped"
    return value


class ImportIn(s.BaseModel):
    kind: str = s.Field(description="docs_backup | paperless_export | paperless_api | papra_data | papra_api")
    path: str = s.Field("", description="folder or zip in the container (exports, data folders, backup sets)")
    url: str = ""
    token: str = s.Field("", description="API token (Paperless) or API key (Papra); used for this run only, never stored")
    space_id: str | None = None
    include_trash: bool = False
    keep_ids: bool = s.Field(False, description="keep the document ids (restoring a Docs backup set)")


class ImportCheckOut(s.BaseModel):
    ok: bool
    label: str = ""
    summary: dict = {}
    message: str = ""


class JobText(s.BaseModel):
    code: str | None = s.Field(None, description="What it says, for a translation: removed_back, removed_there, removed_written, "
                                                 "audit_kept, row_not_restored, doc_failed, tag_tree_failed, restarted, failed; none: plain text")
    args: list[str] = []
    text: str = s.Field(description="In English")


class ImportJobOut(s.BaseModel):
    state: str = s.Field(description="idle | running | done | failed | stopped")
    label: str = ""
    total: int = 0
    new: int = 0
    skipped: int = 0
    errors: list[str] = []
    started: str | None = None
    finished: str | None = None
    message: str = ""
    notes: list[JobText] = s.Field([], description="`message` in parts, each with a code the app translates (rs_<code>)")
    problems: list[JobText] = s.Field([], description="`errors` with codes the app translates (rs_<code>)")


class FoundOut(s.BaseModel):
    path: str
    kind: str
    label: str


class FoundList(s.BaseModel):
    import_dir: str
    items: list[FoundOut]


def source_of(p: ImportIn, session=None) -> Source:
    base = import_dir()
    if p.kind in ("paperless_api", "papra_api") and p.url:
        from .net import check_url
        check_url(p.url, session)

    def inside(path: str) -> Path:
        from .backup import backup_dir
        q = Path(path).resolve()
        allowed = [base.resolve(), backup_dir().resolve()]
        if not any(q == a or q.is_relative_to(a) for a in allowed):
            raise CommandError(f"Only folders under {base} or the backup folder can be imported.")
        return q
    if p.kind == "docs_backup":
        return DocsBackup(inside(p.path))
    if p.kind == "paperless_export":
        return PaperlessExport(inside(p.path), p.include_trash)
    if p.kind == "paperless_api":
        return PaperlessApi(p.url, p.token, session)
    if p.kind == "papra_data":
        return PapraData(inside(p.path), p.include_trash)
    if p.kind == "papra_api":
        return PapraApi(p.url, p.token, p.include_trash, session)
    raise CommandError("kind: docs_backup, paperless_export, paperless_api, papra_data or papra_api.")



@command("import.found", "Folders ready to import: mounts under /import (paperless, papra) and backup sets", input=s.Empty,
         output=FoundList, method="GET", path="/import/found", admin=True)
def found_cmd(ctx: Context, p: s.Empty) -> FoundList:
    from .backup import backup_dir
    out = []
    base = import_dir()
    if base.is_dir():
        for d in sorted(base.iterdir()):
            if (d / "manifest.json").exists() or any(d.glob("*/manifest.json")) or (d.is_dir() and any(d.glob("*.zip"))):
                out.append(FoundOut(path=str(d), kind="paperless_export", label=f"Paperless-ngx export: {d.name}"))
            elif (d / "db" / "db.sqlite").exists() or (d / "app-data").is_dir():
                out.append(FoundOut(path=str(d), kind="papra_data", label=f"Papra data folder: {d.name}"))
            elif (d / "docs.json").exists():
                out.append(FoundOut(path=str(d), kind="docs_backup", label=f"Docs backup set: {d.name}"))
    if backup_dir().is_dir():
        for d in sorted(backup_dir().iterdir(), reverse=True)[:20]:
            if (d / "docs.json").exists():
                out.append(FoundOut(path=str(d), kind="docs_backup", label=f"Docs backup set: {d.name}"))
    return FoundList(import_dir=str(base), items=out)


@command("import.check", "Check an import source and count what it holds (nothing is imported)", input=ImportIn, output=ImportCheckOut,
         method="POST", path="/import/check", admin=True)
def check_cmd(ctx: Context, p: ImportIn) -> ImportCheckOut:
    try:
        src = source_of(p, ctx.session)
        return ImportCheckOut(ok=True, label=src.label, summary=src.summary())
    except (CommandError, OSError, ValueError, httpx.HTTPError, sqlite3.Error, zipfile.BadZipFile) as exc:
        return ImportCheckOut(ok=False, message=str(exc))


@command("import.start", "Start an import in the background (one at a time); see import.status", input=ImportIn, output=ImportJobOut,
         method="POST", path="/import", kind="write", admin=True, people_only=True)
def start_cmd(ctx: Context, p: ImportIn) -> ImportJobOut:
    src = source_of(p, ctx.session)
    actor = ctx.actor
    with _lock:
        if JOB.get("state") == "running":
            raise CommandError("An import is already running.", 409)
        JOB.clear()
        JOB.update(state="running", label=src.label, total=0, new=0, skipped=0, errors=[], message="", notes=[], problems=[],
                   started=datetime.now().isoformat(timespec="seconds"), finished=None, stop=False)

    def work():
        from . import db
        session = db.SessionLocal()
        try:
            def progress(r: Result) -> bool:
                JOB.update(total=r.total, new=r.new, skipped=r.skipped, errors=r.errors[-50:], problems=[msg_out(e) for e in r.errors[-50:]])
                if r.total % 20 == 0:
                    _save_job()
                return not JOB.get("stop")
            r = run(session, src, actor=actor, space_id=p.space_id, keep_ids=p.keep_ids, progress=progress)
            JOB.update(state="stopped" if JOB.get("stop") else "done", total=r.total, new=r.new, skipped=r.skipped, errors=r.errors[-50:],
                       problems=[msg_out(e) for e in r.errors[-50:]], message=" ".join(r.notes)[:2000], notes=[msg_out(n) for n in r.notes])
        except Exception as exc:  # noqa: BLE001
            log.warning("import failed: %s", exc)
            JOB.update(state="failed", message=str(exc)[:500], notes=[msg_out(Msg("failed", "{0}", str(exc)[:500]))])
        finally:
            JOB["finished"] = datetime.now().isoformat(timespec="seconds")
            session.close()
            _save_job()
    _save_job()
    threading.Thread(target=work, name="docs-import", daemon=True).start()
    return status_cmd(ctx, s.Empty())


@command("import.status", "Progress of the running or last import", input=s.Empty, output=ImportJobOut, method="GET", path="/import", admin=True)
def status_cmd(ctx: Context, p: s.Empty) -> ImportJobOut:
    job = JOB if JOB.get("state") != "idle" else _load_job(ctx.session)
    return ImportJobOut(**{k: v for k, v in job.items() if k in ImportJobOut.model_fields})


@command("import.stop", "Stop the running import after the current document", input=s.Empty, output=ImportJobOut, method="POST",
         path="/import/stop", kind="write", admin=True)
def stop_cmd(ctx: Context, p: s.Empty) -> ImportJobOut:
    JOB["stop"] = True
    return status_cmd(ctx, p)
