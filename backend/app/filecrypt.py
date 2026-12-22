"""The encrypted form of a stored file and the keys for it (fileencryption.py decides whether files are encrypted).

A sealed file is `MAGIC (16) | key id (8) | nonce (12) | AES-256-GCM ciphertext and tag (16)`; the first 24 bytes are
authenticated with it. So every file says itself how it lies there: reading needs neither the setting nor the
database, and a file may change its form at any time without anyone noticing. `tools/docs-decrypt.py` reads the same
format without Docs; keep both in step (tests/test_file_encryption.py runs it).

Keys are 32 random bytes in Base64 or hexadecimal. DOCS_FILES_KEY (one or several, separated by commas: the first encrypts, all of
them decrypt) comes first, then the lines of `<data>/files.key`, which Docs makes itself when nothing else is there.
They are apart from DOCS_SECRET_KEY on purpose: losing that one means entering passwords again, losing this one means
losing files.
"""
import base64
import binascii
import contextlib
import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .commands import CommandError
from .config import settings

MAGIC = b"\x93DOCS-ENC\r\n\x1a\n\x00\x00\x01"
_ID, _NONCE, _TAG = 8, 12, 16
HEAD = len(MAGIC) + _ID
KEY_FILE = "files.key"


class Unreadable(CommandError, ValueError):
    """A sealed file that cannot be opened. A ValueError too: whoever skips a missing file skips this one as well."""


@dataclass(frozen=True)
class Key:
    raw: bytes = field(repr=False)

    @property
    def id(self) -> str:
        return hashlib.sha256(b"docs-files-key" + self.raw).hexdigest()[:2 * _ID]


def parse(text: str) -> list[Key]:
    """The keys in a text (commas, spaces or lines between them; `#` starts a comment line). ValueError if one of them
    is no 32 bytes in Base64 or hexadecimal: a short password typed in here would protect nothing."""
    lines = [x for x in text.splitlines() if not x.lstrip().startswith("#")]
    out = []
    for word in " ".join(lines).replace(",", " ").split():
        try:
            raw = bytes.fromhex(word) if len(word) == 64 else base64.b64decode(word.replace("-", "+").replace("_", "/") + "=" * (-len(word) % 4), validate=True)
        except (binascii.Error, ValueError):
            raw = b""
        if len(raw) != 32:
            raise ValueError("a key for the files is 32 random bytes, e.g. from: openssl rand -hex 32")
        out.append(Key(raw))
    return out


def key_file() -> Path:
    return settings.data_dir / KEY_FILE


_cache: dict[tuple, list[Key]] = {}


def keys() -> list[Key]:
    """Every key Docs has, the one that encrypts first."""
    path = key_file()
    try:
        st = path.stat()
        stamp: tuple = (st.st_mtime_ns, st.st_size)
    except FileNotFoundError:
        stamp = ()
    at = (settings.files_key, str(path), stamp)
    if at not in _cache:
        try:
            found = parse(settings.files_key)
        except ValueError as exc:
            raise RuntimeError(f"DOCS_FILES_KEY: {exc}") from None
        if stamp:
            try:
                found += parse(path.read_text(encoding="utf-8-sig"))
            except ValueError as exc:
                raise RuntimeError(f"{path}: {exc}") from None
        _cache.clear()
        _cache[at] = list({k.id: k for k in found}.values())
    return _cache[at]


def to_disk(folder: Path) -> None:
    """The names in a folder too (no such thing on Windows)."""
    with contextlib.suppress(OSError):
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def make_key() -> Key:
    """A new key in `<data>/files.key`; one another process made in the meantime wins."""
    path = key_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{KEY_FILE}.{os.getpid()}.{os.urandom(4).hex()}")
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as fh:
        fh.write("# Docs: the key of the encrypted files. Without it they are lost - keep a copy somewhere else.\n"
                 + base64.b64encode(os.urandom(32)).decode() + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    try:
        os.link(tmp, path)  # never over a key that is there, and never half written
    except FileExistsError:
        pass
    except OSError:  # a file system without hard links
        if not path.exists():
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    to_disk(path.parent)  # before any file depends on it
    return keys()[0]


def is_sealed(data: bytes) -> bool:
    return data.startswith(MAGIC)


def key_id(data: bytes) -> str | None:
    """The key a stored file is sealed with; None: it lies there as it is."""
    return data[len(MAGIC):HEAD].hex() if is_sealed(data) else None


def seal(data: bytes, key: Key) -> bytes:
    head, nonce = MAGIC + bytes.fromhex(key.id), os.urandom(_NONCE)
    return head + nonce + AESGCM(key.raw).encrypt(nonce, data, head)


def unseal(data: bytes) -> bytes:
    """What a stored file says. Raises Unreadable without its key or when the file was changed."""
    kid = key_id(data)
    if kid is None:
        return data
    key = next((k for k in keys() if k.id == kid), None)
    if key is None:
        raise Unreadable(f"The file is encrypted with a key Docs does not have (key {kid}): put it back into DOCS_FILES_KEY or {KEY_FILE}.",
                         503, code="file_key_missing")
    body = HEAD + _NONCE
    try:
        return AESGCM(key.raw).decrypt(data[HEAD:body], memoryview(data)[body:], data[:HEAD])
    except (InvalidTag, ValueError):
        raise Unreadable("The encrypted file is damaged.", 500, code="file_damaged") from None
