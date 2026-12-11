"""Scheduled backups: a rhythm (daily, weekly, monthly at a time), full or differential sets, rolling retention, and a
target: the local backup folder (its own volume in Compose), a WebDAV folder (Nextcloud, NAS) or any rclone remote
(OneDrive/SharePoint, S3, SFTP …; a `crypt` remote encrypts before upload).

- Before every backup the integrity check runs (integrity.py). If it finds problems the backup still runs, so all
  that is intact is saved, but rolling retention is paused, so no older, still good set is removed.
- Full: every run makes a full set. Differential: a full set on the first run of each week or month, differential
  sets in between (only files added since that full set). Retention keeps the newest N full sets with their
  differential sets; manual sets are never removed by it.
- Failures reach the administrators over their reminder channels and stay visible in Settings.
"""
import json
import logging
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlparse
from xml.etree import ElementTree

import httpx

from . import backup, integrity, schedule
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command

log = logging.getLogger("docs.backup")
KEY = "backup_plan"
SCHEDULED = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}_(full|diff)$")
DEFAULTS = {"enabled": False, "rhythm": "daily", "weekday": 0, "day": 1, "time": "02:30", "mode": "differential",
            "full_every": "weekly", "keep_full": 4, "target": "local", "webdav_url": "", "webdav_user": "", "webdav_password": "",
            "rclone_remote": "", "keep_local": True, "last_run": None, "last_ok": None, "last_error": None, "last_set": None,
            "retention_paused": False}


def settings_of(session) -> dict:
    row = session.get(m.Setting, KEY)
    return {**DEFAULTS, **(row.value if row else {})}


def _store(session, value: dict) -> None:
    row = session.get(m.Setting, KEY)
    if row is None:
        session.add(m.Setting(key=KEY, value=value))
    else:
        row.value = value


def _state_dir() -> Path:
    """Small manifests of full sets ({file id: path}), so differential sets work when the full set is only remote."""
    p = backup.backup_dir() / ".state"
    p.mkdir(parents=True, exist_ok=True)
    return p


# --- targets ---------------------------------------------------------------------------------------------------

class Target:
    def upload(self, root: Path) -> None: ...
    def names(self) -> list[str]: return []
    def remove(self, name: str) -> None: ...
    def test(self) -> str: return "ok"


class Local(Target):
    def names(self) -> list[str]:
        base = backup.backup_dir()
        return sorted(x.name for x in base.iterdir() if (x / "docs.json").exists()) if base.exists() else []

    def remove(self, name: str) -> None:
        shutil.rmtree(backup.backup_dir() / name, ignore_errors=True)

    def test(self) -> str:
        base = backup.backup_dir()
        base.mkdir(parents=True, exist_ok=True)
        probe = base / ".write-test"
        probe.write_text("ok")
        probe.unlink()
        return f"{base}: writable, {shutil.disk_usage(base).free // 2**30} GB free"


class WebDav(Target):
    def __init__(self, url: str, user: str, password: str):
        self.url, self.auth = url.rstrip("/") + "/", ((user, password) if user else None)

    def _req(self, method: str, url: str, **kw) -> httpx.Response:
        r = httpx.request(method, url, auth=self.auth, timeout=120, **kw)
        if r.status_code >= 400 and not (method == "MKCOL" and r.status_code == 405):
            raise CommandError(f"WebDAV answers {r.status_code} for {method} {url}.", 502)
        return r

    def _join(self, *parts: str) -> str:
        return self.url + "/".join(quote(p) for p in parts)

    def upload(self, root: Path) -> None:
        self._req("MKCOL", self._join(root.name) + "/")
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root).parts
            if p.is_dir():
                self._req("MKCOL", self._join(root.name, *rel) + "/")
            else:
                with open(p, "rb") as fh:
                    self._req("PUT", self._join(root.name, *rel), content=fh.read())

    def names(self) -> list[str]:
        r = self._req("PROPFIND", self.url, headers={"Depth": "1"})
        out = []
        for href in ElementTree.fromstring(r.content).iter("{DAV:}href"):
            name = unquote((href.text or "").rstrip("/").rsplit("/", 1)[-1])
            if name and urlparse(self.url).path.rstrip("/").rsplit("/", 1)[-1] != name:
                out.append(name)
        return sorted(out)

    def remove(self, name: str) -> None:
        self._req("DELETE", self._join(name) + "/")

    def test(self) -> str:
        self.names()
        return f"{self.url}: reachable"


class Rclone(Target):
    def __init__(self, remote: str):
        if not shutil.which("rclone"):
            raise CommandError("rclone is not installed in this image.")
        if ":" not in remote:
            raise CommandError("An rclone target looks like remote:folder, e.g. onedrive-crypt:Docs.")
        self.remote = remote.rstrip("/")

    def _run(self, *args: str, timeout: int = 3600) -> str:
        env = {**os.environ, "RCLONE_CONFIG": os.environ.get("RCLONE_CONFIG") or str(backup.settings.data_dir / "rclone.conf")}
        r = subprocess.run(["rclone", *args], capture_output=True, text=True, timeout=timeout, env=env)
        if r.returncode:
            raise CommandError(f"rclone: {(r.stderr or r.stdout).strip()[-400:]}", 502)
        return r.stdout

    def upload(self, root: Path) -> None:
        self._run("copy", str(root), f"{self.remote}/{root.name}")

    def names(self) -> list[str]:
        return sorted(x.rstrip("/") for x in self._run("lsf", "--dirs-only", self.remote, timeout=120).splitlines() if x.strip())

    def remove(self, name: str) -> None:
        self._run("purge", f"{self.remote}/{name}")

    def test(self) -> str:
        self._run("mkdir", self.remote, timeout=120)
        return f"{self.remote}: reachable, {len(self.names())} entries"


def target_of(cfg: dict) -> Target:
    if cfg["target"] == "webdav":
        from .mail import decrypt
        if not cfg["webdav_url"].startswith(("https://", "http://")):
            raise CommandError("WebDAV needs the URL of the folder.")
        return WebDav(cfg["webdav_url"], cfg["webdav_user"], decrypt(cfg["webdav_password"]) if cfg["webdav_password"] else "")
    if cfg["target"] == "rclone":
        return Rclone(cfg["rclone_remote"])
    return Local()


# --- one run ---------------------------------------------------------------------------------------------------

def _latest_full() -> tuple[str, dict] | None:
    manifests = sorted(_state_dir().glob("*_full.json"))
    if not manifests:
        return None
    p = manifests[-1]
    return p.stem, json.loads(p.read_text(encoding="utf-8"))


def _kind(cfg: dict, now: datetime) -> tuple[str, dict | None]:
    if cfg["mode"] == "full":
        return "full", None
    latest = _latest_full()
    if latest is None:
        return "full", None
    name, files = latest
    made = datetime.strptime(name[:17], "%Y-%m-%d_%H%M%S")
    new_period = (now.isocalendar()[:2] != made.isocalendar()[:2]) if cfg["full_every"] == "weekly" else ((now.year, now.month) != (made.year, made.month))
    return ("full", None) if new_period else ("diff", {"name": name, "files": files})


def run(session, now: datetime | None = None) -> dict:
    """Integrity check, then a set, upload, retention. Records the result; raises nothing (errors are reported)."""
    now = now or datetime.now()
    cfg = settings_of(session)
    result = {"last_run": now.isoformat(timespec="seconds")}
    try:
        check = integrity.check(session) if integrity.settings_of(session)["before_backup"] else {"problems": []}
        healthy = not check["problems"]
        kind, base = _kind(cfg, now)
        target = target_of(cfg)
        root = backup.create(session, label=kind, base_set=base)
        if kind == "full":
            (_state_dir() / f"{root.name}.json").write_text(json.dumps(backup.files_of(root)), encoding="utf-8")
        if not isinstance(target, Local):
            target.upload(root)
            if not cfg["keep_local"]:
                shutil.rmtree(root)
        if healthy:
            _retain(target, cfg["keep_full"])
            if not isinstance(target, Local) and cfg["keep_local"]:
                _retain(Local(), cfg["keep_full"])
        result.update(last_ok=result["last_run"], last_error=None, last_set=root.name, retention_paused=not healthy)
        if not healthy:
            result["last_error"] = f"integrity check found {len(check['problems'])} problem(s); older sets were kept"
    except Exception as exc:  # noqa: BLE001  the failure is recorded and reported, the scheduler goes on
        log.warning("scheduled backup failed: %s", exc)
        result["last_error"] = str(exc)[:500]
        _notify(session, str(exc))
    _store(session, {**settings_of(session), **result})
    return result


def _retain(target: Target, keep_full: int) -> None:
    """Keep the newest `keep_full` scheduled full sets and everything after the oldest of them; manual sets stay."""
    names = [n for n in target.names() if SCHEDULED.match(n)]
    fulls = [n for n in names if n.endswith("_full")]
    if len(fulls) <= keep_full:
        return
    oldest_kept = fulls[-keep_full]
    for n in names:
        if n < oldest_kept:
            target.remove(n)
            if n.endswith("_full"):
                (_state_dir() / f"{n}.json").unlink(missing_ok=True)


def _notify(session, error: str) -> None:
    from sqlalchemy import select
    from . import auth, notify
    admins = [u.id for u in session.scalars(select(auth.User).where(auth.User.is_admin.is_(True), auth.User.active.is_(True)))]
    try:
        notify.send(session, admins, notify.Note(subject="Docs: the scheduled backup failed", lines=[error], url=notify.base_url() + "/settings"))
    except Exception as exc:  # noqa: BLE001
        log.warning("backup notification: %s", exc)


def scheduled(session) -> None:
    cfg = settings_of(session)
    if cfg["enabled"] and schedule.due(cfg["rhythm"], cfg["time"], cfg["last_run"], datetime.now(), cfg["weekday"], cfg["day"]):
        run(session)
        session.commit()


# --- commands (administrators) -----------------------------------------------------------------------------------

class PlanIn(s.BaseModel):
    enabled: bool = False
    rhythm: str = "daily"
    weekday: int = s.Field(0, ge=0, le=6)
    day: int = s.Field(1, ge=1, le=28)
    time: str = s.Field("02:30", pattern=r"^\d{1,2}:\d{2}$")
    mode: str = s.Field("differential", description="full | differential")
    full_every: str = s.Field("weekly", description="weekly | monthly (differential mode)")
    keep_full: int = s.Field(4, ge=1, le=100)
    target: str = s.Field("local", description="local | webdav | rclone")
    webdav_url: str = ""
    webdav_user: str = ""
    webdav_password: str | None = s.Field(None, description="only when changing it; empty keeps the stored one")
    rclone_remote: str = s.Field("", description="remote:folder from rclone.conf, e.g. onedrive-crypt:Docs")
    keep_local: bool = True


class PlanOut(s.BaseModel):
    enabled: bool
    rhythm: str
    weekday: int
    day: int
    time: str
    mode: str
    full_every: str
    keep_full: int
    target: str
    webdav_url: str
    webdav_user: str
    has_webdav_password: bool
    rclone_remote: str
    keep_local: bool
    rclone_available: bool
    local_dir: str
    last_run: str | None = None
    last_ok: str | None = None
    last_error: str | None = None
    last_set: str | None = None
    next_run: str | None = None
    retention_paused: bool = False


class TestOut(s.BaseModel):
    ok: bool
    message: str


def _out(session) -> PlanOut:
    c = settings_of(session)
    nxt = schedule.next_slot(c["rhythm"], c["time"], datetime.now(), c["weekday"], c["day"]).isoformat(timespec="minutes") if c["enabled"] else None
    return PlanOut(**{k: c[k] for k in PlanOut.model_fields if k in c}, has_webdav_password=bool(c["webdav_password"]),
                   rclone_available=bool(shutil.which("rclone")), local_dir=str(backup.backup_dir()), next_run=nxt)


@command("backup.plan", "Scheduled backups: rhythm, full or differential, retention, target, last result", input=s.Empty,
         output=PlanOut, method="GET", path="/backups/plan")
def plan_cmd(ctx: Context, p: s.Empty) -> PlanOut:
    backup._admin(ctx)
    return _out(ctx.session)


@command("backup.plan_save", "Set the scheduled backups", input=PlanIn, output=PlanOut, method="PUT", path="/backups/plan", kind="write")
def plan_save(ctx: Context, p: PlanIn) -> PlanOut:
    backup._admin(ctx)
    if p.rhythm not in schedule.RHYTHMS or p.mode not in ("full", "differential") or p.full_every not in ("weekly", "monthly") \
            or p.target not in ("local", "webdav", "rclone"):
        raise CommandError("rhythm: daily|weekly|monthly; mode: full|differential; full_every: weekly|monthly; target: local|webdav|rclone.")
    from .mail import encrypt
    c = settings_of(ctx.session)
    new = {**c, **p.model_dump(exclude={"webdav_password"})}
    if p.webdav_password:
        new["webdav_password"] = encrypt(p.webdav_password)
    if p.enabled and not c["enabled"] and not c["last_run"]:
        new["last_run"] = datetime.now().isoformat(timespec="seconds")  # first run at the next slot, not at once
    _store(ctx.session, new)
    from .service import audit
    audit(ctx.session, ctx.actor, "backup_plan", None, {"enabled": p.enabled, "rhythm": p.rhythm, "mode": p.mode, "target": p.target})
    return _out(ctx.session)


@command("backup.plan_test", "Check that the backup target is reachable and writable", input=s.Empty, output=TestOut,
         method="POST", path="/backups/plan/test")
def plan_test(ctx: Context, p: s.Empty) -> TestOut:
    backup._admin(ctx)
    try:
        return TestOut(ok=True, message=target_of(settings_of(ctx.session)).test())
    except (CommandError, OSError, httpx.HTTPError, subprocess.SubprocessError) as exc:
        return TestOut(ok=False, message=str(exc))


@command("backup.plan_run", "Run the scheduled backup now (integrity check, set, upload, retention)", input=s.Empty,
         output=PlanOut, method="POST", path="/backups/plan/run", kind="write")
def plan_run(ctx: Context, p: s.Empty) -> PlanOut:
    backup._admin(ctx)
    run(ctx.session)
    return _out(ctx.session)

