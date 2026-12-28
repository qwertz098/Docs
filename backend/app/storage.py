"""File storage. Prototype: a folder (small installations, decision F12). S3 comes behind the same functions.

Files are encrypted here and nowhere else (filecrypt.py): `put` and `turn` are told whether to, `get` finds out by
itself. Everyone else sees the plain bytes."""
import hashlib
import os
import threading
from collections.abc import Iterator
from pathlib import Path

from . import filecrypt
from .config import settings

KEPT = "kept:"  # mark of a file that stays encrypted although encryption is off (`_form`)
HALF = ".turn"  # beside a file while its other form is written
_lock = threading.Lock()  # a file deleted while it is turned must not come back


def _path(key: str) -> Path:
    base = settings.storage_dir
    p = (base / key).resolve()
    if base not in p.parents:
        raise ValueError("invalid storage key")
    return p


def _form(data: bytes, encrypt: bool) -> tuple[bytes, str | None]:
    """How the bytes are laid down, and the mark for the row (`sealed`): the key's id, None for a plain file. A file
    that looks like an encrypted one of Docs itself (someone files a copy of the storage) is encrypted in any case:
    otherwise reading would open it and hand out something else than what was filed."""
    if not encrypt and not filecrypt.is_sealed(data):
        return data, None
    key = (filecrypt.keys() or [filecrypt.make_key()])[0]
    return filecrypt.seal(data, key), key.id if encrypt else KEPT + key.id


def put(key: str, data: bytes, encrypt: bool) -> str | None:
    """Write once: an existing key is never overwritten (originals stay as they are). Returns the mark for the row."""
    p = _path(key)
    content, mark = _form(data, encrypt)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "xb") as fh:
        fh.write(content)
    return mark


def get(key: str) -> bytes:
    return filecrypt.unseal(_path(key).read_bytes())


def load(key: str) -> tuple[bytes, str | None]:
    """The plain bytes and the id of the key the file is encrypted with (None: it lies there plain)."""
    raw = _path(key).read_bytes()
    return filecrypt.unseal(raw), filecrypt.key_id(raw)


def turn(key: str, sha256: str, encrypt: bool) -> str | None:
    """Encrypt a file, encrypt it with the current key or decrypt it, in place; returns its new mark. Whoever reads it
    meanwhile gets the old or the new form, both say the same. The old form goes only once the new one is on the disk
    and reads back as the file that was stored (`sha256`); a file that no longer matches stays as it is."""
    p = _path(key)
    raw = p.read_bytes()
    data = filecrypt.unseal(raw)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise filecrypt.Unreadable("The file no longer matches its checksum.", 500, code="file_damaged")
    lies = filecrypt.key_id(raw)
    if encrypt or filecrypt.is_sealed(data):
        have = filecrypt.keys()
        if have and lies == have[0].id:
            return lies if encrypt else KEPT + lies
    elif lies is None:
        return None
    content, mark = _form(data, encrypt)
    half = p.with_name(p.name + HALF)
    try:
        with open(half, "wb") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        if filecrypt.unseal(half.read_bytes()) != data:
            raise OSError(f"{half.name} does not read back as written")
        with _lock:
            if not p.exists():
                raise FileNotFoundError(key)
            os.replace(half, p)
    except BaseException:
        half.unlink(missing_ok=True)
        raise
    filecrypt.to_disk(p.parent)
    return mark


def tidy() -> None:
    """Remove what a turn stopped half-way left behind (it may be a readable copy). Nobody may turn files meanwhile."""
    for half in settings.storage_dir.glob(f"?/*{HALF}"):
        half.unlink(missing_ok=True)


def chunks(key: str, start: int, end: int, step: int = 1 << 20) -> Iterator[bytes]:
    """The plain bytes start..end (inclusive) of a file in pieces, for a streamed answer. A file that lies plain on the
    disk is read piece by piece; an encrypted one is opened as a whole (AES-GCM vouches only for all of it), and here
    rather than while the answer runs: a missing key is still an error then, not a cut-off file."""
    with open(_path(key), "rb") as fh:
        sealed = filecrypt.is_sealed(fh.read(filecrypt.HEAD))
    if sealed:
        data = memoryview(get(key))
        return (bytes(data[at:min(at + step, end + 1)]) for at in range(start, end + 1, step))
    return _pieces(_path(key), start, end - start + 1, step)


def _pieces(p: Path, start: int, left: int, step: int) -> Iterator[bytes]:
    with open(p, "rb") as fh:
        fh.seek(start)
        while left > 0:
            piece = fh.read(min(step, left))
            if not piece:
                return
            left -= len(piece)
            yield piece


def remove(key: str) -> None:
    with _lock:
        _path(key).unlink(missing_ok=True)


def exists(key: str) -> bool:
    return _path(key).exists()
