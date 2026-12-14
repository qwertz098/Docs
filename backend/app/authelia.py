"""Authelia managed from Docs (DOCS_AUTH=proxy with DOCS_AUTH_PROVIDER=authelia; Kristian 2026-12-11: „Also zumindest
das Anlegen und so weiter und so fort.").

Docs is the source of truth for people and their groups. After every change Docs writes Authelia's file user database
(DOCS_AUTHELIA_USERS_FILE, Authelia watches it) atomically: a temporary file next to it, then a rename. Each person's
Docs groups go there by name (for Authelia's access rules). Passwords go
there as PBKDF2-SHA512 digests in the crypt format Authelia reads ($pbkdf2-sha512$<rounds>$<salt>$<key>, adapted
base64), made with the standard library only. Administrators are in the group `docs-admins` (DOCS_AUTH_ADMIN_GROUP).

Authelia's filesystem notifier (DOCS_AUTHELIA_NOTIFICATIONS_FILE) holds the confirmation codes when no mail server is
set up; administrators read them through GET /api/v1/auth/notifications and pass them on."""
import base64
import hashlib
import json
import logging
import os
import re
import tempfile
from pathlib import Path

from sqlalchemy import select

log = logging.getLogger("docs.authelia")
PBKDF2_ROUNDS = 310000  # Authelia's default for pbkdf2-sha512


def proxy_mode() -> str:
    """off | authelia | external. DOCS_AUTH=local with DOCS_AUTH_PROXY=authelia|external: the login card for the home
    network and the forward-auth service from outside, side by side (Kristian 2026-12-11). DOCS_AUTH=proxy (alias):
    only the service in front (external, or authelia with DOCS_AUTH_PROVIDER/DOCS_AUTH_PROXY=authelia)."""
    from .config import settings
    want = (os.environ.get("DOCS_AUTH_PROXY", "") or "").strip().lower()
    if settings.auth == "proxy":
        legacy = os.environ.get("DOCS_AUTH_PROVIDER", "").strip().lower()
        return "authelia" if "authelia" in (want, legacy) else "external"
    if settings.auth == "local" and want in ("authelia", "external"):
        return want
    return "off"


def provider() -> str | None:
    """authelia (people managed by Docs) | external (Authentik and others; Docs writes nothing) | None (no service in front)."""
    mode = proxy_mode()
    return None if mode == "off" else mode


def managed() -> bool:
    return provider() == "authelia"


def portal_url() -> str | None:
    return os.environ.get("DOCS_AUTH_PORTAL_URL", "").strip() or None


def users_file() -> Path:
    return Path(os.environ.get("DOCS_AUTHELIA_USERS_FILE", "/authelia/users/users_database.yml"))


def notifications_file() -> Path:
    return Path(os.environ.get("DOCS_AUTHELIA_NOTIFICATIONS_FILE", "/authelia/notify/notification.txt"))


def admin_group() -> str:
    return os.environ.get("DOCS_AUTH_ADMIN_GROUP", "docs-admins").strip() or "docs-admins"


def _ab64(b: bytes) -> str:
    return base64.b64encode(b).decode().rstrip("=").replace("+", ".")


def digest(password: str, salt: bytes | None = None, rounds: int = PBKDF2_ROUNDS) -> str:
    salt = salt or os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, rounds, dklen=64)
    return f"$pbkdf2-sha512${rounds}${_ab64(salt)}${_ab64(key)}"


def _q(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # a JSON string is a valid double-quoted YAML scalar


def render(session) -> str:
    from .auth import User, group_names
    lines = ["# Written by Docs (people are managed in Docs › Administration › People). Changes made here are overwritten.", "users:"]
    for u in session.scalars(select(User).order_by(User.login)):
        pw = u.authelia_digest or digest(os.urandom(24).hex())  # no password known yet: nobody can sign in with it
        email = u.email or f"{u.login}@localhost.invalid"
        groups = ([admin_group()] if u.is_admin else []) + group_names(session, u.id)  # Docs is the source of truth for groups
        lines += [f"  {_q(u.login)}:", f"    displayname: {_q(u.name or u.login)}", f"    email: {_q(email)}",
                  f"    password: {_q(pw)}", f"    groups: [{', '.join(_q(g) for g in groups)}]",
                  f"    disabled: {'false' if u.active else 'true'}"]
    return "\n".join(lines) + "\n"


def write_users(session) -> None:
    """Write the user database for Authelia (managed mode only); atomic, readable only by the owner and its group.
    Raises OSError; changes in Docs use `sync`, which writes after the commit and never fails the request."""
    if not managed():
        return
    target = users_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".users-", suffix=".yml", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(render(session))
        os.chmod(tmp, 0o640)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


_pending = [False]


def _write_fresh() -> bool:
    """Write the file from the committed state (a session of its own); on failure log it and try again later."""
    from . import db
    try:
        with db.SessionLocal() as fresh:
            write_users(fresh)
        _pending[0] = False
        return True
    except Exception as exc:  # noqa: BLE001  a full disk or a missing volume must not turn a saved change into a 500
        _pending[0] = True
        log.error("Could not write Authelia's user file %s: %s (Docs tries again every minute)", users_file(), exc)
        return False


def sync(session) -> None:
    """After a change to people: write Authelia's file once the change is committed (not before: a failed commit would
    leave the file ahead of the database). Without an open transaction (already committed) it is written now."""
    if not managed():
        return
    if session.in_transaction():
        from sqlalchemy import event
        event.listen(session, "after_commit", lambda _s: _write_fresh(), once=True)
    else:
        _write_fresh()


def retry_pending() -> None:
    """Called every minute: a file that could not be written is written again."""
    if _pending[0] and managed():
        _write_fresh()


_ENTRY = re.compile(r"^Date: ", re.M)


def notifications(limit: int = 20) -> list[dict]:
    """The newest messages of Authelia's filesystem notifier ([] when the file is missing, e.g. SMTP is set up)."""
    try:
        text = notifications_file().read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    starts = [m.start() for m in _ENTRY.finditer(text)]
    out = []
    for i, a in enumerate(starts):
        chunk = text[a:starts[i + 1] if i + 1 < len(starts) else len(text)]
        head, body = {}, []
        lines = chunk.splitlines()
        for n, line in enumerate(lines):
            key, _, value = line.partition(": ")
            if key in ("Date", "Recipient", "Subject") and key.lower() not in head:
                head[key.lower()] = value.strip()
            elif key == "Body":
                body = [value] + lines[n + 1:]
                break
            elif "subject" in head:
                body = lines[n:]
                break
        out.append({"time": head.get("date", ""), "recipient": head.get("recipient", ""), "subject": head.get("subject", ""),
                    "body": "\n".join(body).strip()[:20000]})
    return out[-limit:][::-1]
