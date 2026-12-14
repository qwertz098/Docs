"""The OpenTodo HTTP API as Docs uses it (decision of 2026-12-14: Docs talks to a person's OpenTodo only over its REST
API; OpenTodo is AGPL-3.0 and stays a process of its own, no code of it is in Docs). Everything that depends on the
shape of OpenTodo's API is in this module, so a change there is a change here only; todos.py holds Docs' side (the
connection, the links on documents, the commands, the webhook receiver).

Verified against OpenTodo's published OpenAPI description (docs/openapi.json, API 1.x, "only grows") and its guides
(docs/api.md, docs/webhooks.md, docs/e2ee.md) on 2026-12-14:

- Base path `/api/v1`, JSON, `Authorization: Bearer <token>` (an API token from Settings → Integrations → API tokens).
  Errors are `{"error": {"code", "message"}}`.
- `GET /api/v1/me` → `{user: {id, name, email, role}, encryption: {enabled, keyVersion}, auth: {method, scope}, …}`;
  `GET /api/v1/health` → `{status, version}` (version only with a valid token).
- `GET /api/v1/projects` → `{projects: [{id, name, archived, deleted_at, …}]}`.
- `POST /api/v1/tasks` `{title, description, due: {date, time?, tz?}, project_id, origin?}` → 201 task; optional
  `Idempotency-Key`. `GET /api/v1/tasks/{id}` → task or 404; `GET /api/v1/tasks` → `{tasks: […]}` (no server-side text
  search exists, so Docs filters the list itself). Task: `id, title, description, due, project_id, completed_at,
  deleted_at` (unix ms or null).
- Standalone notes: `POST/GET /api/v1/notes…` `{title, description, project_id}`; a note has `deleted_at`, no completion.
- Link attachments: `POST /api/v1/{tasks|notes}/{id}/attachments` with JSON `{url, name}`; when attachments are off
  (403 `attachments_disabled`) Docs appends the link to the note instead (`POST /api/v1/tasks/{id}/note/append`,
  `POST /api/v1/notes/{id}/append`, `{text}`).
- The web app opens an item at `<base>/?task=<id>` and `<base>/?note=<id>` (the address its own notifications use).
- Webhooks: `POST /api/v1/webhooks {url, events, enabled}` → 201 `{webhook: {id, secret, …}}` (the secret `whsec_…` is
  shown only then); `DELETE /api/v1/webhooks/{id}`. A delivery is a POST with `X-OpenTodo-Event`,
  `X-OpenTodo-Delivery`, `X-OpenTodo-Webhook`, `X-OpenTodo-Timestamp` (unix seconds) and `X-OpenTodo-Signature:
  v1=<hex HMAC-SHA256(secret, "<timestamp>.<raw body>")>`; body `{version, id, event, time, data: {task|note}, …}`.
  OpenTodo refuses webhook targets in private networks unless its owner allows them (400 `private_target`).
- End-to-end encrypted accounts: content fields (title, description, links) come back as ciphertext `enc:v1:…` /
  `enc:v2:…`; due, completed_at and deleted_at stay plain. Writing plain text over REST is allowed (the devices encrypt
  it later).

Assumptions that could not be checked against a running server (kept here so they are easy to change): the answer
of creating a link attachment is not used beyond its status (the OpenAPI example shows only `{uploaded}`); an
`origin` of kind `url` is accepted on create (if a server refuses it with 400, the task is created again without it).

Network: OpenTodo is usually self-hosted in the home network and the person types its address, so – unlike other
addresses people type in (net.py: refused unless an administrator allowed the host) – private networks (10/8,
172.16/12, 192.168/16, 100.64/10, fc00::/7) are allowed here. This computer itself (loopback) only without sign-in
(the sole user, DOCS_AUTH=none) or when an administrator allowed the host; link-local (cloud metadata), unspecified,
multicast and reserved addresses never (unless allowed by an administrator). Plain http only to addresses that are
not on the internet (like the desktop app's insecure_remote rule). Docs connects only to an address it checked (no
second name lookup, net.py S14), never follows redirects, ignores proxy settings (a proxy would connect on its
behalf and bypass the check) and reads at most a bounded answer. The token goes only to that address.

The OpenTodo of this stack (Compose profile `opentodo`, decision of 2026-12-14): DOCS_OPENTODO_URL is the address Docs
reaches its API at (http://opentodo:8080 in the internal network `todo`), DOCS_OPENTODO_PUBLIC_URL the address people
open (links to tasks and notes), DOCS_OPENTODO_HOOK_URL the address of Docs that OpenTodo's webhook reaches (default
http://docs:8080 in Compose). With DOCS_OPENTODO_URL set every new connection uses it and a person enters only their
token; its host counts as allowed by an administrator (the address comes from the environment, not from a person)."""
import hashlib
import hmac
import ipaddress
import json
import os
import time
import uuid
from dataclasses import dataclass
from datetime import date
from urllib.parse import parse_qs, quote, urlparse

import httpcore
import httpx

from . import net
from .commands import CommandError
from .config import settings

TIMEOUT_S = 10.0
SMALL = 1024 * 1024  # bytes read of a single answer
LARGE = 32 * 1024 * 1024  # bytes read of a list (search)
CIPHER = ("enc:v1:", "enc:v2:")
HOOK_EVENTS = ["task.completed", "task.reopened", "task.deleted", "task.updated", "note.deleted", "note.updated"]
TOLERANCE_S = 300  # a webhook's timestamp may be this old (OpenTodo's recommendation)
_CGNAT = ipaddress.ip_network("100.64.0.0/10")

# Tests replace this with a function returning an httpx transport (httpx.MockTransport); None: the checked transport.
transport_factory = None


class TodoError(CommandError):
    """An OpenTodo request that did not work; `code` says what for the app (errCode_<code>)."""


# --- the address ----------------------------------------------------------------------------------------------------

def _kind(ip) -> str:
    """public | private | loopback | other (link-local, unspecified, multicast, reserved)."""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if ip.is_loopback:
        return "loopback"
    if ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip.is_reserved:
        return "other"
    if isinstance(ip, ipaddress.IPv4Address) and ip in _CGNAT:
        return "private"
    if ip.is_private:
        return "private"
    return "public" if ip.is_global else "other"


def _check_ips(host: str, ips: list, allow: list[str]) -> None:
    for ip in ips:
        k = _kind(ip)
        if k in ("public", "private"):
            continue
        if net._allowed(host, [ip], allow):
            continue
        if k == "loopback" and settings.auth == "none":
            continue  # the sole user on this computer (OpenTodo next to Docs)
        raise TodoError(f"{host} is an address Docs does not connect to for OpenTodo (this computer, link-local or reserved); an "
                        "administrator can allow it (Settings › Sources › Addresses in the home network).", 400, code="todo_address", host=host)


class _Backend(httpcore.SyncBackend):
    """Resolves the host once, checks every address and connects to a checked one (TLS still checks the name)."""

    def __init__(self, allow: list[str]):
        self.allow = allow

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        name = str(host).strip("[]")
        ips = net._resolve(name)
        if not ips:
            raise httpcore.ConnectError(f"{name} cannot be resolved")
        _check_ips(name, ips, self.allow)
        return super().connect_tcp(str(ips[0]), port, timeout, local_address, socket_options)


def clean_base(url: str) -> str:
    """The server's address as stored: scheme, host, port and an optional path prefix, without a trailing slash, query or
    fragment (and without /api/v1 when it was pasted with it)."""
    raw = (url or "").strip()
    u = urlparse(raw)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise TodoError("The OpenTodo address starts with http:// or https://", 400, code="todo_address")
    if u.username or u.password:
        raise TodoError("The OpenTodo address must not contain a user name or password.", 400, code="todo_address")
    path = u.path.rstrip("/")
    for tail in ("/api/v1", "/api"):
        if path.endswith(tail):
            path = path[: -len(tail)]
    port = f":{u.port}" if u.port else ""
    host = f"[{u.hostname}]" if ":" in u.hostname else u.hostname
    return f"{u.scheme}://{host.lower()}{port}{path}"


def check_address(base: str, session=None) -> None:
    """Raise TodoError when Docs does not connect to this OpenTodo address (see the module text)."""
    u = urlparse(base)
    host = (u.hostname or "").strip("[]")
    ips = net._resolve(host)
    if not ips:
        raise TodoError(f"{host} cannot be resolved.", 502, code="todo_unreachable", host=host)
    _check_ips(host, ips, _allow(session))
    if u.scheme == "http" and any(_kind(ip) == "public" for ip in ips):
        raise TodoError("An OpenTodo on the internet is reached only over https://", 400, code="todo_https", host=host)


def _env_base(name: str) -> str | None:
    raw = os.environ.get(name, "").strip()
    return clean_base(raw) if raw else None


def managed() -> str | None:
    """DOCS_OPENTODO_URL: the API address of the OpenTodo every connection uses (None: each person enters one)."""
    return _env_base("DOCS_OPENTODO_URL")


def public() -> str | None:
    """DOCS_OPENTODO_PUBLIC_URL: the address people open that OpenTodo at (links to tasks and notes)."""
    return _env_base("DOCS_OPENTODO_PUBLIC_URL")


def hook_base() -> str | None:
    """DOCS_OPENTODO_HOOK_URL: the address of Docs that the managed OpenTodo's webhook reaches (Compose: http://docs:8080)."""
    raw = os.environ.get("DOCS_OPENTODO_HOOK_URL", "").strip().rstrip("/")
    if not raw:
        return None
    u = urlparse(raw)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise TodoError("DOCS_OPENTODO_HOOK_URL is an http:// or https:// address without user name or password.", 500, code="todo_docs_url")
    return raw


def is_managed(base: str | None) -> bool:
    m = managed()
    return bool(m and base and base == m)


def web_base(base: str) -> str:
    """The address links to tasks and notes use: the public address for the managed OpenTodo, else the stored one."""
    if is_managed(base):
        return public() or base
    return base


def _allow(session=None) -> list[str]:
    """The administrator's allowed hosts plus the host of DOCS_OPENTODO_URL (set by the administrator, not a person)."""
    allow = net._allowlist(session)
    host = (urlparse(managed() or "").hostname or "").strip("[]").lower()
    return [*allow, host] if host else allow


# --- the client -----------------------------------------------------------------------------------------------------

@dataclass
class Answer:
    status: int
    body: object


class Client:
    """One person's OpenTodo: its address and their API token (never logged, never sent anywhere else)."""

    def __init__(self, base: str, token: str, session=None):
        self.base = clean_base(base)
        self.token = token
        self.session = session

    def _transport(self) -> httpx.BaseTransport:
        if transport_factory is not None:
            return transport_factory()
        t = httpx.HTTPTransport()
        pool = getattr(t, "_pool", None)
        if isinstance(pool, httpcore.ConnectionPool):
            pool._network_backend = _Backend(_allow(self.session))
        return t

    def call(self, method: str, path: str, body: dict | None = None, limit: int = SMALL, headers: dict | None = None) -> Answer:
        if transport_factory is None:
            check_address(self.base, self.session)
        h = {"Authorization": f"Bearer {self.token}", "Accept": "application/json", "User-Agent": "Docs"}
        h.update(headers or {})
        try:
            with httpx.Client(transport=self._transport(), timeout=TIMEOUT_S, follow_redirects=False, trust_env=False) as c:
                with c.stream(method, self.base + path, json=body, headers=h) as r:
                    buf = bytearray()
                    for chunk in r.iter_bytes():
                        buf += chunk
                        if len(buf) > limit:
                            raise TodoError("OpenTodo answered more than Docs reads.", 502, code="todo_error")
                    status = r.status_code
        except CommandError:
            raise
        except (httpx.HTTPError, httpcore.ConnectError, OSError) as exc:
            raise TodoError(f"OpenTodo cannot be reached ({type(exc).__name__}).", 502, code="todo_unreachable") from None
        try:
            data = json.loads(bytes(buf)) if buf else None
        except ValueError:
            data = None
        if status == 401:
            raise TodoError("OpenTodo does not accept the API token.", 502, code="todo_unauthorized")
        if 300 <= status < 400:
            raise TodoError("OpenTodo answered with a redirect; enter the address the server itself uses.", 502, code="todo_address")
        return Answer(status, data)

    def _ok(self, a: Answer, what: str) -> dict:
        if a.status >= 400 or not isinstance(a.body, dict):
            code = _err_code(a.body)
            if code == "insufficient_scope":
                raise TodoError("The OpenTodo API token may only read; make a token with full access.", 502, code="todo_scope")
            raise TodoError(f"OpenTodo refused {what} (HTTP {a.status}{', ' + code if code else ''}).", 502, code="todo_error",
                            remote=code or str(a.status))
        return a.body

    # account
    def me(self) -> dict:
        body = self._ok(self.call("GET", "/api/v1/me"), "the sign-in check")
        user, enc, auth = (_obj(body.get(k)) for k in ("user", "encryption", "auth"))
        return {"name": _text(user.get("name")), "email": _text(user.get("email")), "encrypted": enc.get("enabled") is True,
                "scope": _text(auth.get("scope"))}

    def version(self) -> str:
        try:
            a = self.call("GET", "/api/v1/health")
        except TodoError:
            return ""
        return _text(a.body.get("version"))[:40] if isinstance(a.body, dict) and a.body.get("version") else ""

    def projects(self) -> list[dict]:
        body = self._ok(self.call("GET", "/api/v1/projects", limit=LARGE), "the project list")
        out = []
        for p in body.get("projects") or []:
            if isinstance(p, dict) and p.get("id") and not p.get("deleted_at") and not p.get("archived"):
                out.append({"id": str(p["id"])[:100], "name": shown(p.get("name"))})
        return out

    # items
    def create(self, kind: str, fields: dict, key: str | None = None) -> dict:
        path = "/api/v1/tasks" if kind == "task" else "/api/v1/notes"
        h = {"Idempotency-Key": key or str(uuid.uuid4())}
        a = self.call("POST", path, fields, headers=h)
        if a.status == 400 and "origin" in fields:  # an older server without task origins: once more without it
            fields = {k: v for k, v in fields.items() if k != "origin"}
            a = self.call("POST", path, fields, headers={"Idempotency-Key": str(uuid.uuid4())})
        item = self._ok(a, f"creating the {kind}")
        if not item.get("id"):
            raise TodoError("OpenTodo answered without an id.", 502, code="todo_error")
        return item

    def get(self, kind: str, item_id: str) -> dict | None:
        """The item, or None when OpenTodo does not know it (any more) or the person may not see it."""
        a = self.call("GET", f"/api/v1/{'tasks' if kind == 'task' else 'notes'}/{quote(item_id, safe='')}")
        if a.status == 404:
            return None
        return self._ok(a, f"reading the {kind}")

    def items(self, kind: str) -> list[dict]:
        body = self._ok(self.call("GET", f"/api/v1/{'tasks' if kind == 'task' else 'notes'}", limit=LARGE), f"the {kind} list")
        return [x for x in body.get("tasks" if kind == "task" else "notes") or [] if isinstance(x, dict) and x.get("id")]

    def attach_link(self, kind: str, item_id: str, url: str, name: str) -> str:
        """Put a link to the document on the item: an attachment of kind link, else (attachments switched off) a line
        appended to its note. Returns "attachment", "text" or "" (neither was possible)."""
        coll = "tasks" if kind == "task" else "notes"
        iid = quote(item_id, safe="")
        a = self.call("POST", f"/api/v1/{coll}/{iid}/attachments", {"url": url, "name": name[:200]})
        if a.status in (200, 201):
            return "attachment"
        if a.status == 404 and _err_code(a.body) != "attachments_disabled":
            raise TodoError("OpenTodo does not know this item (any more).", 404, code="todo_not_found")
        tail = "/note/append" if kind == "task" else "/append"
        b = self.call("POST", f"/api/v1/{coll}/{iid}{tail}", {"text": f"[{_md(name)}]({url})"})
        return "text" if b.status in (200, 201) else ""

    # webhooks
    def create_webhook(self, url: str) -> tuple[str, str]:
        a = self.call("POST", "/api/v1/webhooks", {"url": url, "events": HOOK_EVENTS, "enabled": True})
        if a.status >= 400 and _err_code(a.body) == "private_target":
            raise TodoError("OpenTodo does not send webhooks into the home network unless its owner allows it.", 502, code="todo_hook_private")
        body = self._ok(a, "creating the webhook")
        hook = _obj(body.get("webhook"))
        if not hook.get("id") or not hook.get("secret"):
            raise TodoError("OpenTodo answered without a webhook secret.", 502, code="todo_error")
        return str(hook["id"])[:100], str(hook["secret"])

    def delete_webhook(self, hook_id: str) -> None:
        self.call("DELETE", f"/api/v1/webhooks/{quote(hook_id, safe='')}")


# --- the shapes ------------------------------------------------------------------------------------------------------

def _err_code(body) -> str:
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return _text(body["error"].get("code"))[:60]
    return ""


def _obj(v) -> dict:
    return v if isinstance(v, dict) else {}


def _text(v) -> str:
    return v if isinstance(v, str) else ""


def _md(text: str) -> str:
    return text.replace("[", "(").replace("]", ")").replace("\n", " ")


def encrypted(v) -> bool:
    return isinstance(v, str) and v.startswith(CIPHER)


def shown(v) -> str | None:
    """A content field as Docs may show it: None for ciphertext (end-to-end encrypted account) or anything not text."""
    if not isinstance(v, str) or encrypted(v):
        return None
    return v[:500]


def state_of(item: dict | None) -> str:
    if item is None or item.get("deleted_at"):
        return "deleted"
    return "done" if item.get("completed_at") else "open"


def due_of(item: dict | None) -> date | None:
    d = (item or {}).get("due")
    if isinstance(d, dict) and isinstance(d.get("date"), str):
        try:
            return date.fromisoformat(d["date"][:10])
        except ValueError:
            return None
    return None


def web_url(base: str, kind: str, item_id: str) -> str:
    return f"{base}/?{'task' if kind == 'task' else 'note'}={quote(item_id, safe='')}"


def parse_ref(text: str, base: str, *more: str) -> tuple[str | None, str] | None:
    """A pasted link to a task or note of this server (`…/?task=<id>`, `…/?note=<id>`; the server's addresses are
    `base` and `more`, e.g. the public and the internal one) or a bare id: (kind or None, id). None when it is neither
    (a link to another server, or not an id)."""
    raw = (text or "").strip()
    if not raw:
        return None
    if "://" in raw:
        u = urlparse(raw)
        here = {((urlparse(b).hostname or "").lower(), urlparse(b).port or None) for b in (base, *more)}
        if ((u.hostname or "").lower(), u.port or None) not in here:
            return None
        q = parse_qs(u.query)
        for kind in ("task", "note"):
            if q.get(kind) and _ID_OK(q[kind][0]):
                return kind, q[kind][0]
        return None
    return (None, raw) if _ID_OK(raw) else None


def _ID_OK(v: str) -> bool:  # noqa: N802  (ids are uuids and similar: letters, digits, - and _)
    return 0 < len(v) <= 100 and all(c.isalnum() or c in "-_" for c in v)


# --- webhooks ---------------------------------------------------------------------------------------------------------

def sign(secret: str, timestamp: str, body: bytes) -> str:
    return "v1=" + hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()


def signature_ok(secret: str, timestamp: str | None, body: bytes, signature: str | None, now: float | None = None) -> bool:
    """OpenTodo's webhook signature (v1, HMAC-SHA256 over "<timestamp>.<body>") and a timestamp at most TOLERANCE_S
    away (replays of old deliveries are refused)."""
    if not secret or not timestamp or not signature or not timestamp.isdigit():
        return False
    if abs((time.time() if now is None else now) - int(timestamp)) > TOLERANCE_S:
        return False
    return hmac.compare_digest(sign(secret, timestamp, body).encode(), signature.strip().encode())


def event_item(payload: dict) -> tuple[str, dict] | None:
    """(kind, item) a webhook payload is about: a task (task.*) or a standalone note (note.*); None for anything else."""
    event, data = payload.get("event"), payload.get("data")
    if not isinstance(event, str) or not isinstance(data, dict):
        return None
    if event.startswith("task.") and isinstance(data.get("task"), dict):
        return "task", data["task"]
    if event.startswith("note.") and isinstance(data.get("note"), dict):
        return "note", data["note"]
    return None
