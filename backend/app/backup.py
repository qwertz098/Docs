"""Backup and restore. A backup set is readable without Docs:

    <set>/LIESMICH.txt, README.txt     what this is (German, English)
    <set>/SPEC.md                      exact format for developers and language models
    <set>/index.html                   offline page: search, filter by tag, space, year; links to the files
    <set>/index.csv                    one row per document
    <set>/docs.json                    all metadata (spaces, people without passwords, tags, documents, files)
    <set>/Dateien/<space>/<year>/<date>_<title>.<ext>    originals bit for bit (camera images next to them)
    <set>/datenbank/                   exact database copy (SQLite file) for a full restore
    <set>/pruefsummen.sha256           checksums, `sha256sum -c pruefsummen.sha256`

Standalone: `python -m app.backup create|list|verify|restore`, or the API (administrators). In the Werkbank the suite's
`suite backup` (later Tresor) calls `create` and keeps the set with the others.
"""
import argparse
import csv
import hashlib
import html
import io
import json
import re
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path, PurePath

from sqlalchemy import select

from . import __version__, storage
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

FORMAT = "docs-backup/1"


def backup_dir() -> Path:
    import os
    return Path(os.environ.get("DOCS_BACKUP_DIR") or settings.data_dir / "backups")


def _name(text: str, limit: int = 80) -> str:
    text = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", text or "").strip(" .") or "Dokument"
    return text[:limit]


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(session) -> dict:
    """Everything except passwords, keys and derived files."""
    from . import auth
    users = [{"id": u.id, "name": u.name, "login": u.login, "is_admin": u.is_admin, "active": u.active} for u in session.scalars(select(auth.User))]
    spaces = [{"id": x.id, "name": x.name, "kind": x.kind, "owner_id": x.owner_id} for x in session.scalars(select(auth.Space))]
    members = [{"space_id": x.space_id, "user_id": x.user_id, "access": x.access} for x in session.scalars(select(auth.Membership))]
    tags = [{"id": t.id, "name": t.name, "kind": t.kind, "group": t.group, "color": t.color, "match": t.match, "matching": t.matching}
            for t in session.scalars(select(m.Tag))]
    views = [{"id": v.id, "name": v.name, "query": v.query, "owner_id": v.owner_id} for v in session.scalars(select(m.View))]
    docs = []
    for d in session.scalars(select(m.Document).order_by(m.Document.created_at)):
        src = dict(session.execute(select(m.DocumentTag.tag_id, m.DocumentTag.source).where(m.DocumentTag.document_id == d.id)).all())
        docs.append({
            "id": d.id, "space_id": d.space_id, "title": d.title, "status": d.status, "doc_type": d.doc_type.code if d.doc_type else None,
            "correspondent": d.correspondent.name if d.correspondent else None, "doc_date": d.doc_date.isoformat() if d.doc_date else None,
            "amount": float(d.amount) if d.amount is not None else None, "currency": d.currency,
            "due_date": d.due_date.isoformat() if d.due_date else None, "asn": d.asn, "fields": d.fields or {}, "note": d.note,
            "text": d.text, "text_source": d.text_source, "source": d.source, "created_by": d.created_by,
            "created_at": d.created_at.isoformat(), "deleted_at": d.deleted_at.isoformat() if d.deleted_at else None,
            "tags": [{"name": t.name, "group": t.group, "kind": t.kind, "source": src.get(t.id)} for t in d.tags],
            "files": [{"id": f.id, "role": f.role, "version": f.version, "filename": f.filename, "content_type": f.content_type,
                       "size_bytes": f.size_bytes, "sha256": f.sha256, "storage_key": f.storage_key, "created_at": f.created_at.isoformat()}
                      for f in d.files if f.role in ("main", "source")]})
    return {"format": FORMAT, "docs_version": __version__, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "users": users, "spaces": spaces, "memberships": members, "tags": tags, "views": views, "documents": docs}


def create(session, target: Path | None = None, label: str = "") -> Path:
    data = collect(session)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    root = (target or backup_dir()) / (stamp + (f"_{_name(label, 40)}" if label else ""))
    files_dir = root / "Dateien"
    files_dir.mkdir(parents=True)
    spaces = {x["id"]: x["name"] for x in data["spaces"]}
    used: set[str] = set()
    rows = []
    for d in data["documents"]:
        space = _name(spaces.get(d["space_id"], "Ohne Bereich"), 60) + (" (Papierkorb)" if d["deleted_at"] else "")
        date = d["doc_date"] or d["created_at"][:10]
        base = f"{space}/{date[:4]}/{date}_{_name(d['title'])}"
        for f in d["files"]:
            ext = PurePath(f["filename"]).suffix.lower() or ".bin"
            rel = base + (f"_Kamerabild-{len([x for x in used if x.startswith(base + '_Kamerabild')]) + 1}" if f["role"] == "source" else "")
            n = 2
            candidate = rel + ext
            while candidate in used:
                candidate = f"{rel}_{n}{ext}"
                n += 1
            used.add(candidate)
            dest = files_dir / candidate
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(storage.get(f["storage_key"]))
            if _sha(dest) != f["sha256"]:
                raise RuntimeError(f"checksum differs for {candidate}")
            f["backup_path"] = "Dateien/" + candidate
        main = next((f for f in d["files"] if f["role"] == "main"), None)
        rows.append({"title": d["title"], "space": spaces.get(d["space_id"], ""), "date": d["doc_date"] or "", "correspondent": d["correspondent"] or "",
                     "type": d["doc_type"] or "", "amount": d["amount"] if d["amount"] is not None else "", "currency": d["currency"] or "",
                     "due": d["due_date"] or "", "tags": ", ".join(t["name"] for t in d["tags"]), "status": d["status"],
                     "trash": "yes" if d["deleted_at"] else "", "file": main["backup_path"] if main else "", "sha256": main["sha256"] if main else "",
                     "document_id": d["id"]})
    (root / "docs.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(root / "index.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["title"], delimiter=";")
        w.writeheader()
        w.writerows(rows)
    (root / "index.html").write_text(_index_html(data, rows), encoding="utf-8")
    (root / "SPEC.md").write_text(SPEC, encoding="utf-8")
    (root / "LIESMICH.txt").write_text(LIESMICH, encoding="utf-8")
    (root / "README.txt").write_text(README, encoding="utf-8")
    if settings.is_sqlite:
        (root / "datenbank").mkdir()
        src = sqlite3.connect(session.get_bind().url.database)
        dst = sqlite3.connect(root / "datenbank" / "docs.sqlite3")
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
    sums = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            sums.append(f"{_sha(p)}  {p.relative_to(root).as_posix()}")
    (root / "pruefsummen.sha256").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return root


def verify(root: Path) -> list[str]:
    """Problems found (empty = fine): every checksum, and every document file against docs.json."""
    problems = []
    for line in (root / "pruefsummen.sha256").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        p = root / rel
        if not p.exists():
            problems.append(f"missing: {rel}")
        elif _sha(p) != digest:
            problems.append(f"changed: {rel}")
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    for d in data["documents"]:
        for f in d["files"]:
            p = root / f.get("backup_path", "")
            if not p.is_file() or _sha(p) != f["sha256"]:
                problems.append(f"document file wrong: {f.get('backup_path')}")
    return problems


def restore(root: Path) -> str:
    """Restore into an EMPTY data folder (the app must be stopped): the exact database copy when there is one,
    the files from the set at their storage keys. Every file is checked against its checksum first."""
    problems = verify(root)
    if problems:
        raise RuntimeError("The set is damaged: " + "; ".join(problems[:5]))
    data = json.loads((root / "docs.json").read_text(encoding="utf-8"))
    store = settings.storage_dir
    if store.exists() and any(store.iterdir()):
        raise RuntimeError(f"{store} is not empty; restore only into an empty data folder.")
    for d in data["documents"]:
        for f in d["files"]:
            dest = store / f["storage_key"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / f["backup_path"], dest)
    db_copy = root / "datenbank" / "docs.sqlite3"
    if db_copy.exists() and settings.is_sqlite:
        target = Path(settings.database_url.removeprefix("sqlite:///"))
        if target.exists():
            raise RuntimeError(f"{target} exists; restore only into an empty data folder.")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_copy, target)
        return "database and files restored"
    return "files restored; without a database copy load docs.json with `python -m app.backup import` (not in this version)"


# --- texts in the set -------------------------------------------------------------------------------------------

LIESMICH = """Sicherung von Docs
==================
Dieser Ordner ist eine vollständige Sicherung und ohne Docs lesbar.

- index.html im Browser öffnen: suchen, nach Schlagwort, Bereich und Jahr filtern, Dateien öffnen.
- index.csv in einer Tabellenkalkulation öffnen (Trennzeichen Semikolon).
- Dateien/<Bereich>/<Jahr>/: die Originale, bitgleich; Kamerabilder liegen neben dem PDF.
- docs.json: alle Angaben (Schlagworte, Korrespondent, Beträge, Text) für eine Wiederherstellung.
- pruefsummen.sha256: Unverändertheit prüfen mit `sha256sum -c pruefsummen.sha256`.
- SPEC.md: das genaue Format für Entwickler und Sprachmodelle.
Passwörter und Schlüssel sind nicht enthalten.
"""

README = """Docs backup
===========
This folder is a complete backup, readable without Docs. Open index.html in a browser (search, filter by tag, space and
year), or index.csv in a spreadsheet. Originals are under Dateien/<space>/<year>/, bit for bit. docs.json holds all
metadata; SPEC.md describes the format exactly. Check integrity with `sha256sum -c pruefsummen.sha256`.
No passwords or keys are included.
"""

SPEC = """# Docs backup format `docs-backup/1`

A backup set is a folder named `YYYY-MM-DD_HHMMSS[_label]`. Everything in it is plain files; no Docs program is needed
to read it. This file describes the format for developers and language models (import into another system, audits,
recovery).

## Files

| Path | Content |
|---|---|
| `docs.json` | All metadata, UTF-8 JSON, schema below. The source of truth for a restore. |
| `index.csv` | One row per document, `;` separated, UTF-8 with BOM. Columns: `title; space; date; correspondent; type; amount; currency; due; tags; status; trash; file; sha256; document_id`. `tags` is a `, ` separated list. |
| `index.html` | Offline viewer (search, filters) generated from the same data; no network access. |
| `Dateien/<space>/<year>/<date>_<title>[_Kamerabild-n][_n].<ext>` | The stored files, bit for bit. `<date>` is the document date, else the storage date. Trashed documents are in `<space> (Papierkorb)`. |
| `datenbank/docs.sqlite3` | Exact copy of the SQLite database (only for SQLite installations). |
| `pruefsummen.sha256` | `sha256  relative/path` for every file of the set except itself (`sha256sum -c` format). |
| `LIESMICH.txt`, `README.txt` | Short notes in German and English. |

## `docs.json`

```json
{
  "format": "docs-backup/1",
  "docs_version": "0.1.0",
  "created_at": "2026-12-11T21:05:00+00:00",
  "users":       [{"id": "uuid", "name": "P1", "login": "p1", "is_admin": false, "active": true}],
  "spaces":      [{"id": "uuid", "name": "P1", "kind": "personal|entity", "owner_id": "uuid|null"}],
  "memberships": [{"space_id": "uuid", "user_id": "uuid", "access": "read|write"}],
  "tags":        [{"id": "uuid", "name": "Auto", "kind": "label|status", "group": "Bereich|null", "color": "#2E7D32",
                   "match": "kfz fahrzeug|null", "matching": "none|any|all|exact|regex|auto"}],
  "views":       [{"id": "uuid", "name": "Steuer 2026", "query": {"tags": ["tax"], "q": "..."}, "owner_id": "uuid|null"}],
  "documents": [{
    "id": "uuid", "space_id": "uuid", "title": "HDI Beitragsrechnung Kfz", "status": "inbox|filed",
    "doc_type": "invoice|null", "correspondent": "HDI|null", "doc_date": "YYYY-MM-DD|null",
    "amount": 486.2, "currency": "EUR", "due_date": "YYYY-MM-DD|null", "asn": 17,
    "fields": {"iban": "...", "invoice_number": "..."}, "note": "text|null",
    "text": "extracted or recognised text|null", "text_source": "textlayer|ocr|ai_ocr|mixed|external|none",
    "source": "upload|capture|mail|import|api", "created_by": "login", "created_at": "ISO 8601", "deleted_at": "ISO 8601|null",
    "tags": [{"name": "Auto", "group": "Bereich", "kind": "label", "source": "user|ai|rule|erp|mail"}],
    "files": [{"id": "uuid", "role": "main|source", "version": 1, "filename": "original name", "content_type": "application/pdf",
               "size_bytes": 12345, "sha256": "hex", "storage_key": "v/<file id>", "created_at": "ISO 8601",
               "backup_path": "Dateien/P1/2026/2026-12-03_HDI Beitragsrechnung Kfz.pdf"}]
  }]
}
```

Meaning:

- **Spaces**: every document belongs to one space. `personal` spaces belong to one person (`owner_id`); `entity` spaces
  (household, company) have members. `memberships` give `read` or `write`; a personal space can be shared the same way.
- **Tags** are the only order (there are no folders). A document carries any number; `status` tags are fixed states
  (`todo`, `done`, `important`, `paid`, `tax`). `source` says who set a tag.
- **Files**: `role: main` is the document (versions by `version`), `role: source` are the unchanged camera images behind a
  capture. Files are never re-encoded; `sha256` is of the exact bytes.
- **Text** is for search only; `text_source` tells whether it is exact (`textlayer`) or recognised (`ocr`, `ai_ocr`).
- Not included: passwords, keys, mailbox and source credentials, derived files (thumbnails, search index, embeddings).

## Restore

- Docs: stop it, then `python -m app.backup restore <set>` into an empty data folder (checks every checksum first).
- Another system: read `docs.json`, take each document's `files[].backup_path`, map `tags`, `correspondent`, `doc_type`,
  `doc_date`, `amount` to its fields. Paperless-ngx: tags → tags, correspondent → correspondent, doc_type → document type,
  `asn` → archive serial number.
"""


def _index_html(data: dict, rows: list[dict]) -> str:
    payload = json.dumps([{**r, "text": (next((d["text"] for d in data["documents"] if d["id"] == r["document_id"]), "") or "")[:4000]}
                          for r in rows], ensure_ascii=False).replace("</", "<\\/")
    return INDEX_HTML.replace("__DATA__", payload).replace("__CREATED__", html.escape(data["created_at"]))


INDEX_HTML = """<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self'">
<title>Docs – Sicherung</title>
<style>
:root{--bg:#EEF1F5;--panel:#fff;--line:#D5DBE3;--fg:#1B2330;--muted:#5D6878;--accent:#1F6FD1}
@media (prefers-color-scheme:dark){:root{--bg:#12161D;--panel:#1B212B;--line:#323B49;--fg:#E3E8EF;--muted:#9AA5B5;--accent:#5AA2F5}}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}
header{background:var(--panel);border-bottom:1px solid var(--line);padding:14px 20px;display:flex;gap:12px;flex-wrap:wrap;align-items:center}
h1{font-size:18px;margin:0 12px 0 0}input,select{height:34px;border:1px solid var(--line);border-radius:8px;padding:0 10px;background:var(--panel);color:var(--fg)}
input{flex:1;min-width:200px}main{padding:16px 20px}.tags{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.tag{border:1px dashed var(--line);border-radius:14px;padding:3px 10px;cursor:pointer;background:none;color:var(--muted)}.tag.on{border-style:solid;border-color:var(--accent);color:var(--accent)}
table{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:12px;color:var(--muted)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}a{color:var(--accent)}.muted{color:var(--muted);font-size:12px}
</style></head><body>
<header><h1>Docs – Sicherung</h1><span class="muted">__CREATED__</span>
<input id="q" type="search" placeholder="Suchen in Titel, Text, Korrespondent, Schlagworten…" aria-label="Suchen">
<select id="space" aria-label="Bereich"><option value="">Alle Bereiche</option></select>
<select id="year" aria-label="Jahr"><option value="">Alle Jahre</option></select></header>
<main><div class="tags" id="tags"></div><div class="muted" id="count"></div>
<table><thead><tr><th>Datum</th><th>Titel</th><th>Korrespondent</th><th>Betrag</th><th>Schlagworte</th><th>Bereich</th></tr></thead><tbody id="rows"></tbody></table></main>
<script>
const D=__DATA__;const $=id=>document.getElementById(id);const chosen=new Set();
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tags=[...new Set(D.flatMap(r=>r.tags?r.tags.split(', '):[]))].sort();
for(const s of [...new Set(D.map(r=>r.space))].sort())$('space').insertAdjacentHTML('beforeend',`<option>${esc(s)}</option>`);
for(const y of [...new Set(D.map(r=>(r.date||'').slice(0,4)).filter(Boolean))].sort().reverse())$('year').insertAdjacentHTML('beforeend',`<option>${y}</option>`);
for(const t of tags){const b=document.createElement('button');b.className='tag';b.textContent=t;b.onclick=()=>{chosen.has(t)?chosen.delete(t):chosen.add(t);b.classList.toggle('on');draw()};$('tags').append(b)}
function draw(){const q=$('q').value.toLowerCase().split(/\\s+/).filter(Boolean),sp=$('space').value,yr=$('year').value;
const out=D.filter(r=>{const t=r.tags?r.tags.split(', '):[];const hay=(r.title+' '+r.correspondent+' '+r.tags+' '+r.text+' '+r.type).toLowerCase();
return q.every(w=>hay.includes(w))&&(!sp||r.space===sp)&&(!yr||(r.date||'').startsWith(yr))&&[...chosen].every(c=>t.includes(c))});
$('count').textContent=out.length+' von '+D.length+' Dokumenten';
$('rows').innerHTML=out.map(r=>`<tr><td class="n">${esc(r.date)}</td><td><a href="${encodeURI(r.file)}">${esc(r.title)}</a>${r.trash?' <span class="muted">(Papierkorb)</span>':''}</td><td>${esc(r.correspondent)}</td><td class="n">${r.amount!==''?esc(r.amount)+' '+esc(r.currency):''}</td><td>${esc(r.tags)}</td><td>${esc(r.space)}</td></tr>`).join('')}
['q','space','year'].forEach(id=>$(id).addEventListener('input',draw));draw();
</script></body></html>
"""


# --- commands (administrators) and command line ---------------------------------------------------------------------

class BackupOut(s.BaseModel):
    name: str
    path: str
    documents: int
    size_bytes: int


class BackupList(s.BaseModel):
    items: list[BackupOut]


class BackupIn(s.BaseModel):
    label: str = ""


class BackupNameIn(s.BaseModel):
    name: str


class VerifyOut(s.BaseModel):
    ok: bool
    problems: list[str]


def _admin(ctx: Context) -> None:
    from . import auth
    u = ctx.session.get(auth.User, ctx.user_id) if ctx.user_id else None
    if u is None or not u.is_admin:
        raise CommandError("Only an administrator may do this.", 403)


def _out(p: Path) -> BackupOut:
    try:
        n = len(json.loads((p / "docs.json").read_text(encoding="utf-8"))["documents"])
    except (OSError, ValueError, KeyError):
        n = 0
    return BackupOut(name=p.name, path=str(p), documents=n, size_bytes=sum(f.stat().st_size for f in p.rglob("*") if f.is_file()))


@command("backup.create", "Make a backup set now (readable folder with originals, index.html, SPEC.md, checksums)",
         input=BackupIn, output=BackupOut, method="POST", path="/backups", kind="write")
def create_cmd(ctx: Context, p: BackupIn) -> BackupOut:
    _admin(ctx)
    from .service import audit
    root = create(ctx.session, label=p.label)
    audit(ctx.session, ctx.actor, "backup", None, {"set": root.name})
    return _out(root)


@command("backup.list", "Backup sets", input=s.Empty, output=BackupList, method="GET", path="/backups")
def list_cmd(ctx: Context, p: s.Empty) -> BackupList:
    _admin(ctx)
    base = backup_dir()
    return BackupList(items=[_out(x) for x in sorted(base.iterdir(), reverse=True) if (x / "docs.json").exists()] if base.exists() else [])


@command("backup.verify", "Check a backup set (every checksum and every document file)", input=BackupNameIn, output=VerifyOut,
         method="POST", path="/backups/{name}/verify")
def verify_cmd(ctx: Context, p: BackupNameIn) -> VerifyOut:
    _admin(ctx)
    root = backup_dir() / _name(p.name, 120)
    if not (root / "docs.json").exists():
        raise CommandError("Backup set not found.", 404)
    problems = verify(root)
    return VerifyOut(ok=not problems, problems=problems)


def main() -> None:
    from . import db
    ap = argparse.ArgumentParser(prog="python -m app.backup", description="Docs backup and restore")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create"); c.add_argument("--to", type=Path); c.add_argument("--label", default="")
    sub.add_parser("list")
    v = sub.add_parser("verify"); v.add_argument("set", type=Path)
    r = sub.add_parser("restore"); r.add_argument("set", type=Path)
    a = ap.parse_args()
    if a.cmd == "restore":
        print(restore(a.set))
        return
    if a.cmd == "verify":
        problems = verify(a.set)
        print("ok" if not problems else "\n".join(problems))
        raise SystemExit(1 if problems else 0)
    db.init()
    with db.SessionLocal() as session:
        if a.cmd == "create":
            print(create(session, a.to, a.label))
        else:
            for x in sorted(backup_dir().iterdir(), reverse=True) if backup_dir().exists() else []:
                print(x)


if __name__ == "__main__":
    main()
