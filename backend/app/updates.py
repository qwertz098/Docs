"""Safe updates (Paperless comparison, top 10 no. 9; owner 2026-12-13: „und alles Offene dann auch noch umsetzen."):

- Before the numbered migration steps run on an existing database (db.migrate), a backup set is made with the normal
  backup machinery (backup.create, label `before-update-<from>-to-<to>`). A brand-new database (no tables, or tables
  without a single row) needs none. If the backup fails, Docs does not start and says why; DOCS_SKIP_PRE_MIGRATION_BACKUP=1
  updates without it (only with a backup of one's own). What happened is kept in the setting `last_update` and shown by
  system.info.
- Environment variables are never reinterpreted silently (config.py, RENAMED and RETIRED): an old name keeps working
  with a warning at startup, a variable that is no longer read is named with what replaced it.
- "What's new": after an update every person sees once what changed (system.whats_new), as short texts in the app's
  languages (locales `wn_<key>`); one entry per CHANGELOG section (WHATS_NEW, a test keeps both in step).
"""
import logging
import os
from datetime import datetime, timezone

from pydantic import BaseModel, Field
from sqlalchemy import inspect, text

from . import __version__
from . import models as m
from . import schemas as s
from .commands import Context, command

log = logging.getLogger("docs.updates")

SKIP_ENV = "DOCS_SKIP_PRE_MIGRATION_BACKUP"

# --- backup before the numbered migration steps ---------------------------------------------------------------------

def has_data(eng) -> bool:
    """False for a brand-new database: no table yet, or tables without a single row (a first start that stopped early)."""
    names = [n for n in inspect(eng).get_table_names() if n != "schema_migration"]
    if not names:
        return False
    prep = eng.dialect.identifier_preparer
    with eng.connect() as conn:
        for n in names:
            if conn.execute(text(f"SELECT 1 FROM {prep.quote(n)} LIMIT 1")).first():
                return True
    return False


class BackupFailed(RuntimeError):
    pass


def backup_before_steps(eng, from_version: int, to_version: int) -> dict:
    """A backup set before the numbered steps (db.migrate calls it with the steps' advisory lock held). Returns what is
    recorded in `last_update`; raises BackupFailed with a message for the operator."""
    info = {"from": from_version, "to": to_version, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "docs_version": __version__, "backup": None, "skipped": False}
    if os.environ.get(SKIP_ENV, "").strip() == "1":
        log.warning("Database update from schema version %s to %s WITHOUT a backup before it (%s=1).", from_version, to_version, SKIP_ENV)
        info["skipped"] = True
        return info
    from sqlalchemy.orm import Session
    from . import backup
    try:
        with Session(eng) as session:
            path = backup.create(session, label=f"before-update-{from_version}-to-{to_version}")
    except Exception as exc:  # noqa: BLE001  (any failure stops the update: the database stays as it is)
        raise BackupFailed(
            f"Docs did not update the database (schema version {from_version} → {to_version}): the backup before the update "
            f"failed: {exc}. Fix the backup folder ({backup.backup_dir()}: free space, write access) and start again. To update "
            f"without this backup (only if you have one of your own), start once with {SKIP_ENV}=1.") from exc
    log.warning("Backup before the database update (schema version %s → %s): %s", from_version, to_version, path)
    info["backup"] = path.name
    return info


def record(session, migrated: dict | None, existed: bool) -> None:
    """At startup, after the schema is up to date: the last database update (`last_update`) and the versions this
    installation ran (`versions`; `first` is "0.0.0" for a database from before these records, a prototype)."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if migrated and migrated.get("ran") and "from" in migrated:  # an existing database was updated (not a new one)
        _put(session, "last_update", {k: v for k, v in migrated.items() if k != "existed"})
    row = session.get(m.Setting, "versions")
    value: dict = dict(row.value or {}) if row is not None else {"first": "0.0.0" if existed else __version__, "history": []}
    history = list(value.get("history") or [])
    if not history or history[-1].get("version") != __version__:
        history.append({"version": __version__, "at": now})
        value["history"] = history[-50:]
        value["current"] = __version__
        _put(session, "versions", value)
    session.commit()


def _put(session, key: str, value: dict) -> None:
    row = session.get(m.Setting, key)
    if row is None:
        session.add(m.Setting(key=key, value=value))
    else:
        row.value = value


def last_update(session) -> dict | None:
    row = session.get(m.Setting, "last_update")
    return dict(row.value) if row is not None and row.value else None


# --- what's new -----------------------------------------------------------------------------------------------------
# One entry per CHANGELOG section (`## X.Y.Z`): short texts, in the app's languages under `wn_<key>` (test_updates.py
# checks CHANGELOG, this table and the seven locales against each other).
WHATS_NEW: dict[str, list[str]] = {
    "0.1.0": ["recognition", "pages", "duplicates", "incomplete", "mail_groups", "pdf_passwords", "versions", "send_mail", "changed",
              "fields", "filters", "asn_ranges", "search", "encryption", "updates", "ai_doc"],
}


def _v(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in version.split("-")[0].split("."))
    except ValueError:
        return (0,)


class WhatsNewEntry(BaseModel):
    version: str
    keys: list[str] = Field(description="Texts of the app: locales wn_<key>")


class WhatsNewOut(BaseModel):
    version: str = Field(description="The running version")
    show: bool = Field(description="True once after an update, until the person dismisses it (system.whats_new_seen)")
    entries: list[WhatsNewEntry] = Field(description="Versions newer than the person last saw, newest first")
    changelog: str = "CHANGELOG.md"


def _seen_key(user_id: str) -> str:
    return f"whats_new:{user_id}"


def _baseline(session, user_id: str | None) -> str:
    if user_id:
        row = session.get(m.Setting, _seen_key(user_id))
        if row is not None and (row.value or {}).get("seen"):
            return str(row.value["seen"])
    row = session.get(m.Setting, "versions")
    return str((row.value or {}).get("first") or __version__) if row is not None else __version__


@command("system.whats_new", "What changed since the version I last saw (once after an update, per person); texts are keys of the "
         "app's languages", input=s.Empty, output=WhatsNewOut, method="GET", path="/whats-new")
def whats_new(ctx: Context, p: s.Empty) -> WhatsNewOut:
    base, now = _v(_baseline(ctx.session, ctx.user_id)), _v(__version__)
    entries = [WhatsNewEntry(version=v, keys=k) for v, k in sorted(WHATS_NEW.items(), key=lambda x: _v(x[0]), reverse=True)
               if base < _v(v) <= now]
    return WhatsNewOut(version=__version__, show=bool(entries) and ctx.user_id is not None, entries=entries)


@command("system.whats_new_seen", "Dismiss \"What's new\" for me (until the next update)", input=s.Empty, output=s.Ok,
         method="POST", path="/whats-new/seen", kind="write")
def whats_new_seen(ctx: Context, p: s.Empty) -> s.Ok:
    if ctx.user_id is not None:
        _put(ctx.session, _seen_key(ctx.user_id), {"seen": __version__, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    return s.Ok()

