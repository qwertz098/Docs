"""Integrity runs: every original (and the unlocked copy of a password-protected PDF) is read again and compared with
the SHA-256 kept since it was stored, the audit log's hash chain is checked, and optionally the newest backup sets. A
run happens before every backup and, if set, on its own rhythm. Findings go to the administrators (reminder channels) and stay visible in Settings."""
import hashlib
import logging
import time
from datetime import datetime

from sqlalchemy import or_, select

from . import models as m
from . import fileencryption, filecrypt, schedule, storage
from . import schemas as s
from .commands import Context, command

log = logging.getLogger("docs.integrity")
KEY = "integrity"
DEFAULTS = {"before_backup": True, "own_rhythm": False, "rhythm": "weekly", "weekday": 6, "day": 1, "time": "03:30",
            "check_backups": True, "last_run": None, "last_ok": None, "files": 0, "bytes": 0, "seconds": 0, "problems": []}


def settings_of(session) -> dict:
    row = session.get(m.Setting, KEY)
    return {**DEFAULTS, **(row.value if row else {})}


def _store(session, value: dict) -> None:
    row = session.get(m.Setting, KEY)
    if row is None:
        session.add(m.Setting(key=KEY, value=value))
    else:
        row.value = value


def check(session, backups: bool | None = None) -> dict:
    """Read every kept file and compare; returns {files, bytes, seconds, problems} and records the result."""
    from .auditlog import chain_ok
    cfg = settings_of(session)
    started, problems, files, size = time.monotonic(), [], 0, 0
    seen: list[tuple[str, str | None, str | None]] = []
    # The originals, the unlocked copies of password-protected PDFs and the PDFs of web pages and Office files (kept for
    # good and backed up, pdflock.py, render.py); other
    # derived files (previews) are made again.
    rows = session.execute(select(m.StoredFile.id, m.StoredFile.storage_key, m.StoredFile.sha256, m.StoredFile.size_bytes,
                                  m.Document.title, m.StoredFile.role, m.StoredFile.check_detail, m.Document.id, m.Document.owner_app,
                                  m.Document.ext_kind, m.StoredFile.sealed).join(m.Document)
                           .where(or_(m.StoredFile.role != "derived", m.StoredFile.content_type == "application/pdf"))).all()
    for fid, key, sha, n, title, role, detail, doc_id, owner, kind, sealed in rows:
        if role == "derived" and (detail or {}).get("derived") not in ("unlocked", "rendered"):
            continue
        title = named(title, doc_id, owner, kind)
        files += 1
        try:
            data, lies = storage.load(key)
        except filecrypt.Unreadable as exc:
            problems.append(f"{'no key' if exc.code == 'file_key_missing' else 'changed'}: {title} ({key})")
            continue
        except (OSError, ValueError):
            problems.append(f"missing: {title} ({key})")
            continue
        seen.append((fid, sealed, lies))
        size += len(data)
        if hashlib.sha256(data).hexdigest() != sha:
            problems.append(f"changed: {title} ({key}), {len(data)} bytes instead of {n}")
    fileencryption.mend(session, seen)
    chain = chain_ok(session)
    if not chain:
        problems.append("audit log: the hash chain is broken (an entry was changed or removed)")
    if cfg["check_backups"] if backups is None else backups:
        problems += _check_backups()
    result = {"files": files, "bytes": size, "seconds": round(time.monotonic() - started, 1), "problems": problems[:200], "chain_ok": chain}
    now = datetime.now().isoformat(timespec="seconds")
    _store(session, {**cfg, **result, "last_run": now, "last_ok": now if not problems else cfg.get("last_ok")})
    if problems:
        _notify(session, problems)
    return result


def named(title: str, doc_id: str, owner: str, kind: str | None) -> str:
    """How a finding names its document. An app's document (app link) only by its kind of owner, id and reference kind –
    the administrators get the report but may not read the document (owner's decision of 2026-12-14, „Passt“); the id
    is enough to bring the file back from a backup."""
    if owner == "docs":
        return title
    return f"{owner.upper()} document {doc_id}" + (f" ({kind})" if kind else "")


def _check_backups() -> list[str]:
    """The newest full set and the newest set after it (local sets only)."""
    from . import backup
    base = backup.backup_dir()
    if not base.exists():
        return []
    sets = sorted(x for x in base.iterdir() if (x / "docs.json").exists())
    fulls = [x for x in sets if not x.name.endswith("_diff")]
    pick = ([fulls[-1]] if fulls else []) + ([sets[-1]] if sets and (not fulls or sets[-1] != fulls[-1]) else [])
    out = []
    for x in pick:
        out += [f"backup {x.name}: {p}" for p in backup.verify(x)[:20]]
    return out


def _notify(session, problems: list[str]) -> None:
    from . import auth, notify
    admins = [u.id for u in session.scalars(select(auth.User).where(auth.User.is_admin.is_(True), auth.User.active.is_(True)))]
    try:
        notify.send(session, admins, lambda lang: notify.Note(subject=notify.text("integrity", lang), lines=problems[:10],
                                                              url=notify.base_url() + "/admin/backup", count=len(problems), lang=lang))
    except Exception as exc:  # noqa: BLE001  a missing channel must not hide the finding
        log.warning("integrity notification: %s", exc)
    log.warning("integrity: %d problem(s), first: %s", len(problems), problems[0])


def scheduled(session) -> None:
    cfg = settings_of(session)
    if cfg["own_rhythm"] and schedule.due(cfg["rhythm"], cfg["time"], cfg["last_run"], datetime.now(), cfg["weekday"], cfg["day"]):
        check(session)
        session.commit()


# --- commands (administrators) -----------------------------------------------------------------------------------

class IntegrityIn(s.BaseModel):
    before_backup: bool = True
    own_rhythm: bool = False
    rhythm: str = "weekly"
    weekday: int = s.Field(6, ge=0, le=6)
    day: int = s.Field(1, ge=1, le=28)
    time: str = s.Field("03:30", pattern=r"^\d{1,2}:\d{2}$")
    check_backups: bool = True


class IntegrityOut(IntegrityIn):
    last_run: str | None = None
    last_ok: str | None = None
    next_run: str | None = None
    files: int = 0
    bytes: int = 0
    seconds: float = 0
    problems: list[str] = []


def _out(session) -> IntegrityOut:
    cfg = settings_of(session)
    nxt = schedule.next_slot(cfg["rhythm"], cfg["time"], datetime.now(), cfg["weekday"], cfg["day"]).isoformat(timespec="minutes") if cfg["own_rhythm"] else None
    return IntegrityOut(**{k: v for k, v in cfg.items() if k in IntegrityOut.model_fields}, next_run=nxt)


@command("integrity.get", "Integrity runs: settings and the last result", input=s.Empty, output=IntegrityOut, method="GET", path="/integrity", admin=True)
def get_cmd(ctx: Context, p: s.Empty) -> IntegrityOut:
    return _out(ctx.session)


@command("integrity.save", "Set when integrity runs happen (before every backup, own rhythm)", input=IntegrityIn, output=IntegrityOut,
         method="PUT", path="/integrity", kind="write", admin=True, people_only=True)
def save_cmd(ctx: Context, p: IntegrityIn) -> IntegrityOut:
    if p.rhythm not in schedule.RHYTHMS:
        from .commands import CommandError
        raise CommandError("rhythm: daily, weekly or monthly.")
    cfg = settings_of(ctx.session)
    _store(ctx.session, {**cfg, **p.model_dump(), "last_run": cfg["last_run"] or datetime.now().isoformat(timespec="seconds")})
    return _out(ctx.session)


@command("integrity.run", "Check every original (and unlocked PDF copy) against its checksum, the audit chain and the newest backups now",
         input=s.Empty, output=IntegrityOut, method="POST", path="/integrity/run", kind="write", admin=True)
def run_cmd(ctx: Context, p: s.Empty) -> IntegrityOut:
    check(ctx.session)
    return _out(ctx.session)
