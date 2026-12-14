"""Signed tokens in links (one helper instead of four): a purpose, the parts, an expiry and an HMAC over all of them.

    token = part1.part2….expiry.signature

Parts must not contain dots (ids are UUIDs). The key is derived per purpose from the installation secret, so a token
for one purpose is never valid for another. Anything that is not plain ASCII of the expected shape is refused before
any comparison (hmac.compare_digest raises on non-ASCII text)."""
import hashlib
import hmac
import re
import time

_SHAPE = re.compile(r"[A-Za-z0-9_\-.]{1,600}")


def _key(purpose: str) -> bytes:
    from .auth import _secret
    return hashlib.sha256(f"token:{purpose}:".encode() + _secret()).digest()


def _sig(purpose: str, body: str) -> str:
    return hmac.new(_key(purpose), body.encode(), hashlib.sha256).hexdigest()[:32]


def sign(purpose: str, *parts: str, seconds: int | None = None, expires_at: int | None = None) -> str:
    if any("." in p or not p for p in parts):
        raise ValueError("token parts must be non-empty and without dots")
    exp = expires_at if expires_at is not None else int(time.time()) + int(seconds or 0)
    body = ".".join([*parts, str(int(exp))])
    return f"{body}.{_sig(purpose, body)}"


def verify(purpose: str, token: str | None, parts: int) -> list[str] | None:
    """The parts of a valid, unexpired token for this purpose, else None."""
    if not token or not token.isascii() or not _SHAPE.fullmatch(token):
        return None
    items = token.split(".")
    if len(items) != parts + 2 or not items[-2].isdigit():
        return None
    body, sig = ".".join(items[:-1]), items[-1]
    if not hmac.compare_digest(sig, _sig(purpose, body)) or int(items[-2]) < time.time():
        return None
    return items[:parts]


def ascii_equal(a: str | None, b: str | None) -> bool:
    """Constant-time comparison that answers False (instead of raising) for missing or non-ASCII values."""
    if not a or not b or not a.isascii() or not b.isascii():
        return False
    return hmac.compare_digest(a.encode(), b.encode())
