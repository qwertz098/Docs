"""File storage. Prototype: a folder (small installations, decision F12). S3 comes behind the same functions."""
from pathlib import Path

from .config import settings


def _path(key: str) -> Path:
    base = settings.storage_dir
    p = (base / key).resolve()
    if base not in p.parents:
        raise ValueError("invalid storage key")
    return p


def put(key: str, data: bytes) -> None:
    """Write once: an existing key is never overwritten (originals stay as they are)."""
    p = _path(key)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "xb") as fh:
        fh.write(data)


def get(key: str) -> bytes:
    return _path(key).read_bytes()


def remove(key: str) -> None:
    _path(key).unlink(missing_ok=True)


def exists(key: str) -> bool:
    return _path(key).exists()
