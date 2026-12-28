"""Whether Docs keeps its files encrypted on the disk (Kristian, 2026-12-22, chose encryption in Vereinsheim and in
Docs; for Vereinsheim before: „verschlüssung auch auf Server optional“). Every file of the storage: originals, previews,
working versions, unlocked copies, quarantine. Not the database (texts, titles, search index), not the backup sets and
the export folder, which are meant to be read without Docs.

On for a new installation; one that has files already keeps them as they are until an administrator switches it on.
After a change, and after a new key was put first, the background job turns every file over in place (storage.turn).
The rows say how a file lies there (`sealed`), so the job finds what is left without opening files; the file itself
decides when it is read, so a wrong mark costs nothing but a second look.
"""
import errno
import logging
import time

from sqlalchemy import and_, func, or_, select, update

from . import filecrypt, storage
from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

log = logging.getLogger("docs.files")
KEY = "file_encryption"
ROWS = (m.StoredFile, m.Quarantine)
SECONDS = 30.0  # per minute: reading and uploading go on beside it
AGAIN = 600.0  # a file that could not be turned is tried again after this
NO_ROOM = (errno.ENOSPC, errno.EDQUOT, errno.EROFS)
_failed: dict[str, float] = {}
_tidied: set[str] = set()


def wanted(session) -> bool:
    """Whether new files are encrypted. Asked fresh: a long upload must not go by what was set before it began."""
    with session.no_autoflush:
        value = session.scalar(select(m.Setting.value).where(m.Setting.key == KEY))
    return bool((value or {}).get("encrypted"))


def seed(session) -> None:
    """At the start: check the keys (a mistyped one stops Docs, not the next upload) and settle the default."""
    filecrypt.keys()
    if session.get(m.Setting, KEY) is None:
        empty = all(session.execute(select(t.id).limit(1)).first() is None for t in ROWS)
        session.add(m.Setting(key=KEY, value={"encrypted": empty}))
        session.commit()
    if n := locked(session):
        log.error("%d files are encrypted with a key Docs does not have. Put it back into DOCS_FILES_KEY or as a further "
                  "line into %s.", n, filecrypt.key_file())


def _rows(t):
    """The rows of a table that have a file."""
    return t.status == "held" if t is m.Quarantine else t.id.is_not(None)


def _key_of(t):
    """The key id in a mark (`kept:` left out)."""
    return func.replace(t.sealed, storage.KEPT, "")


def _unknown(t):
    return and_(_rows(t), t.sealed.is_not(None), _key_of(t).not_in([k.id for k in filecrypt.keys()]))


def _waiting(t, encrypt: bool):
    """Files that lie another way than they should and can be turned."""
    have = [k.id for k in filecrypt.keys()]
    now = have[0] if have else ""
    other = or_(t.sealed.is_(None), t.sealed != now) if encrypt else and_(t.sealed.is_not(None), t.sealed != storage.KEPT + now)
    return and_(_rows(t), other, or_(t.sealed.is_(None), _key_of(t).in_(have)))


def _count(session, where) -> int:
    return sum(session.scalar(select(func.count()).select_from(t).where(where(t))) or 0 for t in ROWS)


def locked(session) -> int:
    """How many files need a key Docs does not have."""
    return _count(session, _unknown)


def _key_lost(session) -> bool:
    """No key at all, but files that need one: a second key made now would stand in the way when the first is put back."""
    if filecrypt.keys():
        return False
    with session.no_autoflush:
        return locked(session) > 0


def put(session, key: str, data: bytes) -> str | None:
    """Store a new file as the installation wants it; returns the mark for its row (`sealed`)."""
    encrypt = wanted(session)
    if (encrypt or filecrypt.is_sealed(data)) and _key_lost(session):
        raise CommandError(f"The key of the encrypted files is missing: put it back into DOCS_FILES_KEY or {filecrypt.KEY_FILE}.",
                           503, code="file_key_missing")
    return storage.put(key, data, encrypt)


def seal(session, data: bytes) -> bytes:
    """Bytes kept for a short while outside the store (uploads under a temporary name, dav.py): encrypted like the files."""
    return filecrypt.seal(data, (filecrypt.keys() or [filecrypt.make_key()])[0]) if wanted(session) or filecrypt.is_sealed(data) else data


def follow(session, seconds: float | None = SECONDS) -> int:
    """Background job: turn the files over that lie another way than they should, for at most `seconds` (None: all of
    them). One commit per file; stopped in between, the next run goes on. Returns how many were turned."""
    if not settings.storage_dir.is_dir() or not any(settings.storage_dir.iterdir()):
        return 0  # nothing stored yet, or the disk it lies on is not mounted
    place = str(settings.storage_dir)
    if place not in _tidied:
        storage.tidy()
        _tidied.add(place)
    if _key_lost(session):
        return 0
    end = time.monotonic() + seconds if seconds is not None else float("inf")
    done = 0
    for t in ROWS:
        after = ""
        while True:
            encrypt = wanted(session)
            rows = session.execute(select(t.id, t.storage_key, t.sha256).where(_waiting(t, encrypt), t.id > after)
                                   .order_by(t.id).limit(100)).all()
            session.commit()  # nothing stays open while files are read and written
            if not rows:
                break
            for fid, key, sha in rows:
                after = fid
                now = time.monotonic()
                if now > end:
                    return done
                if _failed.get(fid, 0.0) > now or wanted(session) != encrypt:
                    continue
                session.commit()
                try:
                    mark = storage.turn(key, sha, encrypt)
                except Exception as exc:  # noqa: BLE001  one file does not hold up the others
                    if isinstance(exc, FileNotFoundError) and session.get(t, fid) is None:
                        continue  # deleted meanwhile
                    # A file that is missing keeps its mark: it may only be away (a disk not mounted, moved by hand), and
                    # "all done" would be wrong once it is back.
                    if isinstance(exc, OSError) and exc.errno in NO_ROOM:  # the same with every other file
                        log.warning("files stay as they are for now: %s", exc.strerror)
                        return done
                    _failed[fid] = now + AGAIN
                    log.warning("file %s stays as it is for now: %s: %s", fid, type(exc).__name__, exc)
                    continue
                _failed.pop(fid, None)
                session.execute(update(t).where(t.id == fid).values(sealed=mark))
                session.commit()
                done += 1
    return done


def mend(session, seen: list[tuple[str, str | None, str | None]]) -> None:
    """The integrity run read these files (id, mark, key it is encrypted with): put marks right that are wrong, so the
    job takes care of a file put back by hand from a backup set. Not where the job changed the mark meanwhile."""
    for fid, sealed, lies in seen:
        if (sealed or "").removeprefix(storage.KEPT) != (lies or ""):
            session.execute(update(m.StoredFile).where(m.StoredFile.id == fid, m.StoredFile.sealed.is_(None) if sealed is None
                                                       else m.StoredFile.sealed == sealed).values(sealed=lies))


def restored(session, marks: dict[str, str | None]) -> None:
    """After a restore from a database copy: the marks are those of the old installation. `marks`: how the files were
    written now, by storage key; rows without a file here (previews, made again) count as done."""
    encrypt, have = wanted(session), filecrypt.keys()
    none = have[0].id if encrypt and have else None
    for t in ROWS:
        rows = [{"id": fid, "sealed": marks.get(key, none)} for fid, key in session.execute(select(t.id, t.storage_key))]
        if rows:
            session.execute(update(t), rows)
    session.commit()


# --- commands (administrators) ---------------------------------------------------------------------------------

class FilesIn(s.BaseModel):
    encrypted: bool


class FilesOut(s.BaseModel):
    encrypted: bool
    files: int = s.Field(description="every stored file: originals, previews, copies, quarantine")
    waiting: int = s.Field(description="files still to be encrypted, decrypted or moved to the current key")
    failed: int = s.Field(description="of those: could not be turned (missing, damaged, no access); tried again every ten minutes, see the log")
    locked: int = s.Field(description="files whose key Docs does not have: they cannot be read")
    key_in: str | None = s.Field(None, description="where the key that encrypts comes from: env (DOCS_FILES_KEY) or file; None: no key yet")
    key_file: str


def _out(session) -> FilesOut:
    encrypt = wanted(session)
    waiting = _count(session, lambda t: _waiting(t, encrypt))
    now = time.monotonic()
    failed = sum(1 for until in list(_failed.values()) if until > now)
    return FilesOut(encrypted=encrypt, files=_count(session, _rows), waiting=waiting, failed=min(failed, waiting), locked=locked(session),
                    key_in="env" if settings.files_key else "file" if filecrypt.keys() else None, key_file=str(filecrypt.key_file()))


@command("file_encryption.get", "Whether Docs keeps its files encrypted on the disk, and how many are still to be turned over",
         input=s.Empty, output=FilesOut, method="GET", path="/file-encryption", admin=True)
def get_cmd(ctx: Context, p: s.Empty) -> FilesOut:
    return _out(ctx.session)


@command("file_encryption.save", "Switch the encryption of the stored files on or off (people only). The files that are there "
         "are turned over in the background; the database, backup sets and the export folder are not encrypted",
         input=FilesIn, output=FilesOut, method="PUT", path="/file-encryption", kind="write", admin=True, people_only=True)
def save_cmd(ctx: Context, p: FilesIn) -> FilesOut:
    if p.encrypted != wanted(ctx.session):
        value = {"encrypted": p.encrypted}
        row = ctx.session.get(m.Setting, KEY)
        if row is None:
            ctx.session.add(m.Setting(key=KEY, value=value))
        else:
            row.value = value
        from .auditlog import audit
        audit(ctx.session, ctx.actor, "file_encryption", None, value)
        ctx.session.flush()
        _failed.clear()
    return _out(ctx.session)
