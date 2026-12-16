"""Live export folder (owner 2026-12-15: „export wie bei paperless?“ – „ich möchte alles“ – „export ist quasi ein
lebendes backup das ich als html archiv nutzen kann?“).

A folder Docs keeps current by itself, readable without Docs:

    <folder>/originals/<pattern>.<ext>        the originals, bit for bit (camera images and originals of merged documents
                                              next to them: _camera-1, _original-1 …)
    <folder>/archive/<pattern>.pdf            machine-made copies (setting `copies`): "turned": the document as shown
                                              where a page is turned; "all": a searchable copy of every document with
                                              pages (archivepdf.py: turned as shown, invisible text where a page had none)
    <folder>/index.html                       search and filters offline in any browser (like a backup set's)
    <folder>/index.csv, docs.json             the list for a spreadsheet, the data for programs

`pattern` names the files: {space} {year} {month} {date} {title} {correspondent} {type} {asn} {id}; a "/" makes
folders. Each run changes only what changed (`.docs-export.json` holds what was written, with a fingerprint each):
new and changed documents are written, files of documents that are gone (trash, merged into another one) are removed,
and nothing else in the folder is touched. It is no backup: a backup set (backup.py) has every table, past versions and
the trash, and can be restored; the export folder is for reading, searching and taking documents elsewhere.

The folder is DOCS_EXPORT_DIR (default <data>/export), set by whoever runs Docs (a volume in Compose), never a path typed
in the UI. Runs every few minutes when something changed (main.py JOBS), and on "Export now".
"""
import csv
import hashlib
import io
import json
import logging
import os
import re
import shutil
import threading
import time
from datetime import datetime, timezone
from pathlib import Path, PurePath

from sqlalchemy import func, select

from . import auth, backup, paper, storage
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.export")
KEY = "export_mirror"
MANIFEST = ".docs-export.json"
FORMAT = "docs-export/1"
PLACES = ("space", "year", "month", "date", "title", "correspondent", "type", "asn", "id")
DEFAULT_PATTERN = "{space}/{year}/{date}_{title}"
COPIES = ("none", "turned", "all")
DEFAULTS = {"enabled": False, "pattern": DEFAULT_PATTERN, "copies": "turned", "last_run": None, "last_ok": None, "last_error": None,
            "stamp": None, "counts": None, "pending": 0}
ARCHIVE_BUDGET_S = 120.0  # searchable copies made per run (text recognition is slow on a NAS); the rest in the next runs
_lock = threading.Lock()


def export_dir() -> Path:
    from .config import settings
    return Path(os.environ.get("DOCS_EXPORT_DIR") or settings.data_dir / "export")


def settings_of(session) -> dict:
    row = session.get(m.Setting, KEY)
    return {**DEFAULTS, **(row.value if row else {})}


def _store(session, value: dict) -> None:
    row = session.get(m.Setting, KEY)
    if row is None:
        session.add(m.Setting(key=KEY, value=value))
    else:
        row.value = value


def check_pattern(pattern: str) -> str:
    pattern = (pattern or "").strip().strip("/")
    names = set(re.findall(r"\{(\w+)\}", pattern))
    if not pattern or len(pattern) > 200 or not names or names - set(PLACES) or re.search(r"[{}]", re.sub(r"\{\w+\}", "", pattern)):
        raise CommandError(f"The file name pattern uses {{{'}, {'.join(PLACES)}}} and \"/\" for folders, e.g. {DEFAULT_PATTERN}.",
                           code="bad_pattern")
    if any(part in ("", ".", "..") for part in pattern.split("/")):
        raise CommandError("The file name pattern has an empty folder or \"..\".", code="bad_pattern")
    if "title" not in names and "id" not in names:
        raise CommandError("The file name pattern needs {title} or {id}, so that documents do not share a name.", code="bad_pattern")
    return pattern


def name_of(session, d: m.Document, pattern: str, spaces: dict[str, str]) -> str:
    """The path of a document by the pattern (without extension); every part a safe file name."""
    date = (d.doc_date.isoformat() if d.doc_date else d.created_at.date().isoformat())
    values = {"space": spaces.get(d.space_id or "", "No space"), "year": date[:4], "month": date[5:7], "date": date,
              "title": d.title or "Document", "correspondent": d.correspondent.name if d.correspondent else "-",
              "type": d.doc_type.code if d.doc_type else "-", "asn": paper.label_of(session, d) or "-", "id": d.id}
    parts = []
    for part in pattern.split("/"):
        text = re.sub(r"\{(\w+)\}", lambda x: str(values.get(x.group(1), "")), part)
        parts.append(backup._name(text, 120))
    return "/".join(parts)


def _wanted(session, cfg: dict) -> tuple[dict[str, dict], list[dict]]:
    """{path: {doc, kind, file|sha, key}} of everything the folder should hold, and the rows of the index."""
    from .filing import main_file
    from .pages import pageable, rotation
    spaces = {x.id: x.name for x in session.scalars(select(auth.Space))}
    used: set[str] = set()
    want: dict[str, dict] = {}
    rows = []

    def unique(rel: str, ext: str) -> str:
        n, cand = 2, rel + ext
        while cand.lower() in used:
            cand, n = f"{rel}_{n}{ext}", n + 1
        used.add(cand.lower())
        return cand

    docs = session.scalars(select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.absorbed_into.is_(None))
                           .order_by(m.Document.created_at, m.Document.id))
    for d in docs:
        base = name_of(session, d, cfg["pattern"], spaces)
        main = main_file(d)
        if main is None:
            continue
        orig = unique("originals/" + base, PurePath(main.filename).suffix.lower() or ".bin")
        want[orig] = {"doc": d.id, "kind": "original", "file": main.id, "key": main.sha256}
        extra = [f for f in d.files if f.role in ("source", "original")]
        for n, f in enumerate(extra, 1):
            tag = "camera" if f.role == "source" else "original"
            p = unique(f"originals/{base}_{tag}-{n}", PurePath(f.filename).suffix.lower() or ".bin")
            want[p] = {"doc": d.id, "kind": f.role, "file": f.id, "key": f.sha256}
        copy = ""
        rot = rotation(d)
        if cfg["copies"] != "none" and pageable(main) and (cfg["copies"] == "all" or rot) and (d.fields or {}).get("_locked") is not True:
            how = "archive" if cfg["copies"] == "all" else "as_shown"
            copy = unique("archive/" + base, ".pdf")
            key = hashlib.sha256(json.dumps([main.sha256, sorted(rot.items()), how], sort_keys=True).encode()).hexdigest()
            want[copy] = {"doc": d.id, "kind": how, "file": main.id, "key": key}
        rows.append({"title": d.title, "space": spaces.get(d.space_id or "", ""), "date": d.doc_date.isoformat() if d.doc_date else "",
                     "correspondent": d.correspondent.name if d.correspondent else "", "type": d.doc_type.code if d.doc_type else "",
                     "amount": float(d.amount) if d.amount is not None else "", "currency": d.currency or "",
                     "due": d.due_date.isoformat() if d.due_date else "", "asn": paper.label_of(session, d) or "",
                     "tags": ", ".join(backup.STATUS_NAMES.get(t.name, t.name) if t.kind == "status" else t.name for t in d.tags),
                     "status": d.status, "trash": "", "file": copy or orig, "original": orig, "sha256": main.sha256, "document_id": d.id,
                     "text": (d.text or "")[:4000]})
    return want, rows


def _stamp(session) -> str:
    n, last = session.execute(select(func.count(m.Document.id), func.max(m.Document.updated_at))).one()
    t = session.execute(select(func.count(m.DocumentTag.document_id))).scalar()
    return f"{n}:{last}:{t}"


def _read_manifest(root: Path) -> dict:
    try:
        data = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
        return data.get("files", {}) if data.get("format") == FORMAT else {}
    except (OSError, ValueError):
        return {}


def _write(root: Path, rel: str, data: bytes) -> None:
    dest = root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def _content(session, item: dict, cfg: dict, langs: list[str]) -> bytes:
    f = session.get(m.StoredFile, item["file"])
    if item["kind"] in ("original", "source", "main"):
        data = storage.get(f.storage_key)
        if hashlib.sha256(data).hexdigest() != f.sha256:
            raise ValueError("the stored file is damaged (checksum)")
        return data
    from .pages import as_shown, rotation
    d = session.get(m.Document, item["doc"])
    if item["kind"] == "as_shown":
        return as_shown(d)[0]
    from . import sandbox, working
    if (w := working.file_for(d)) is not None:  # the working version is made already: no second text recognition
        return storage.get(w.storage_key)
    from .pages import _paged_file
    src = _paged_file(d)
    return sandbox.archive_pdf(storage.get(src.storage_key), src.content_type, rotation(d), langs)


def run(session) -> dict:
    """Bring the folder up to date. Returns the counts {written, removed, kept, failed, pending}."""
    if not _lock.acquire(blocking=False):
        raise CommandError("The export is running already.", 409, code="running")
    try:
        return _run(session)
    finally:
        _lock.release()


def _run(session) -> dict:
    from . import reading
    cfg = settings_of(session)
    root = export_dir()
    root.mkdir(parents=True, exist_ok=True)
    stamp = _stamp(session)
    old = _read_manifest(root)
    want, rows = _wanted(session, cfg)
    langs = reading.languages(reading.hint_for(session))
    written = kept = failed = pending = 0
    problems: list[str] = []
    started = time.monotonic()
    done: dict[str, dict] = {}
    for rel, item in want.items():
        have = old.get(rel)
        if have and have.get("key") == item["key"] and (root / rel).is_file():
            done[rel] = have
            kept += 1
            continue
        if item["kind"] == "archive" and time.monotonic() - started > ARCHIVE_BUDGET_S:
            pending += 1  # the next run goes on
            if have and (root / rel).is_file():
                done[rel] = have  # the older copy stays until the new one is made
            continue
        try:
            _write(root, rel, _content(session, item, cfg, langs))
        except (CommandError, ValueError, OSError) as exc:
            failed += 1
            problems.append(f"{rel}: {exc}"[:300])
            if have and (root / rel).is_file():
                done[rel] = have  # the older file stays rather than none
            continue
        done[rel] = {"doc": item["doc"], "kind": item["kind"], "key": item["key"]}
        written += 1
    removed = 0
    for rel in set(old) - set(done):
        p = root / rel
        if p.is_file() and _inside(root, p):
            p.unlink()
            removed += 1
            _prune(root, p.parent)
    # index.html, index.csv and docs.json: always written (titles, tags and amounts change without a new file)
    for r in rows:
        if r["file"] not in done:
            r["file"] = r["original"] if r["original"] in done else ""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    html = backup.INDEX_HTML.replace("Docs – backup", "Docs – export")
    payload = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    _write(root, "index.html", html.replace("__DATA__", payload).replace("__CREATED__", now).encode())
    buf = io.StringIO()
    cols = [k for k in (rows[0].keys() if rows else ["title"]) if k != "text"]
    w = csv.DictWriter(buf, fieldnames=cols, delimiter=";", extrasaction="ignore")
    w.writeheader()
    from .views import cell
    w.writerows({k: cell(v) for k, v in r.items() if k in cols} for r in rows)
    _write(root, "index.csv", ("﻿" + buf.getvalue()).encode())
    _write(root, "docs.json", json.dumps({"format": FORMAT, "created_at": now, "pattern": cfg["pattern"], "copies": cfg["copies"],
                                          "documents": rows}, ensure_ascii=False, indent=1).encode())
    _write(root, MANIFEST, json.dumps({"format": FORMAT, "files": done}, ensure_ascii=False).encode())
    counts = {"written": written, "removed": removed, "kept": kept, "failed": failed, "pending": pending}
    cfg = settings_of(session)
    # a file that fails is tried again with the hourly run, not every two minutes (a damaged file would rewrite all for good)
    cfg.update(last_run=now, counts=counts, pending=pending, stamp=None if pending else stamp,
               last_error="; ".join(problems[:5]) or None, **({"last_ok": now} if not failed else {}))
    _store(session, cfg)
    session.commit()
    if problems:
        log.warning("export: %s", "; ".join(problems[:5]))
    return counts


def _inside(root: Path, p: Path) -> bool:
    try:
        p.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _prune(root: Path, folder: Path) -> None:
    """Empty folders left by removed files go too (never the export folder itself)."""
    root = root.resolve()
    while folder.resolve() != root and _inside(root, folder):
        try:
            folder.rmdir()
        except OSError:
            return
        folder = folder.parent


def scheduled(session) -> None:
    """Every few minutes when something changed (or copies are pending); at least once an hour."""
    cfg = settings_of(session)
    if not cfg["enabled"]:
        return
    last = datetime.fromisoformat(cfg["last_run"]) if cfg["last_run"] else None
    age = (datetime.now(timezone.utc) - last).total_seconds() if last else None
    changed = cfg["stamp"] != _stamp(session)
    if age is None or (changed and age >= 120) or age >= 3600:
        try:
            run(session)
        except CommandError:
            pass


# --- commands (administrators) -----------------------------------------------------------------------------------

class ExportIn(s.BaseModel):
    enabled: bool = False
    pattern: str = s.Field(DEFAULT_PATTERN, description=f"File names: {', '.join('{' + x + '}' for x in PLACES)}; \"/\" makes folders")
    copies: str = s.Field("turned", description="Machine-made PDFs in archive/: none; turned (the document as shown where a page is "
                                                "turned); all (a searchable copy of every document with pages: turned as shown, an "
                                                "invisible text layer where a page has no text)")


class ExportOut(s.BaseModel):
    enabled: bool
    pattern: str
    copies: str
    folder: str = s.Field(description="The export folder (DOCS_EXPORT_DIR)")
    places: list[str]
    example: str = s.Field("", description="The pattern applied to the newest document")
    last_run: str | None = None
    last_ok: str | None = None
    last_error: str | None = None
    counts: dict | None = None
    pending: int = 0
    text_layer: bool = s.Field(True, description="Text recognition (Tesseract) is installed: copies 'all' can add a text layer")


def _out(session) -> ExportOut:
    c = settings_of(session)
    d = session.scalars(select(m.Document).where(m.Document.deleted_at.is_(None)).order_by(m.Document.created_at.desc()).limit(1)).first()
    spaces = {x.id: x.name for x in session.scalars(select(auth.Space))}
    ex = ""
    if d is not None:
        try:
            ex = "originals/" + name_of(session, d, c["pattern"], spaces) + (PurePath(d.files[0].filename).suffix.lower() if d.files else "")
        except (CommandError, IndexError):
            ex = ""
    return ExportOut(**{k: c[k] for k in ("enabled", "pattern", "copies", "last_run", "last_ok", "last_error", "counts", "pending")},
                     folder=str(export_dir()), places=list(PLACES), example=ex, text_layer=shutil.which("tesseract") is not None)


@command("export.settings", "The live export folder: on or off, file name pattern, machine-made copies, last result", input=s.Empty,
         output=ExportOut, method="GET", path="/export-folder", admin=True)
def settings_cmd(ctx: Context, p: s.Empty) -> ExportOut:
    return _out(ctx.session)


@command("export.settings_save", "Set the live export folder (pattern, copies, on or off)", input=ExportIn, output=ExportOut,
         method="PUT", path="/export-folder", kind="write", admin=True, people_only=True)
def settings_save(ctx: Context, p: ExportIn) -> ExportOut:
    if p.copies not in COPIES:
        raise CommandError(f"copies: {' | '.join(COPIES)}.")
    if p.copies == "all" and shutil.which("tesseract") is None:
        raise CommandError("Searchable copies need text recognition (Tesseract), which is not installed here.", 400, code="no_ocr")
    c = settings_of(ctx.session)
    c.update(enabled=p.enabled, pattern=check_pattern(p.pattern), copies=p.copies, stamp=None)  # the next run checks everything
    _store(ctx.session, c)
    from .auditlog import audit
    audit(ctx.session, ctx.actor, "export_folder", None, {"enabled": p.enabled, "pattern": c["pattern"], "copies": p.copies})
    return _out(ctx.session)


@command("export.run", "Bring the export folder up to date now", input=s.Empty, output=ExportOut, method="POST",
         path="/export-folder/run", kind="write", admin=True)
def run_cmd(ctx: Context, p: s.Empty) -> ExportOut:
    run(ctx.session)
    return _out(ctx.session)
