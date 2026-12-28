"""The app link, Docs → app: may this person read this record of the app? (ERP link of 2026-12-13, design by the MiniERP
session, generalised to every app of the suite on 2026-12-20; ground rule: "The ERP owns its business records; Docs
never stores rights on them and asks the ERP (deny if it does not answer)." – the same for every app.)

A document another app owns (owner_app ≠ "docs") lives in that app's space, on which no person has rights. When a
person – in the app, over REST or MCP, or through an agent acting for them – reads such a document (get, list and
search hits, file, page and preview, ZIP export, batch), Docs asks the owning app at its own address:

    POST {address of the app}/api/v1/docs/can-read
    Authorization: Bearer <Docs' can-read token for that app>
    {"user": "<login>", "refs": [{"app": "erp", "kind": "purchase_doc", "id": "<id>"}, …],
     "external_ref": {…}}                      # the single form, only when exactly one ref is asked
    → {"allow": {"purchase_doc:<id>": true, …}}  # or, for a single ref, {"allow": true}

Where an app's link comes from (`link`): the environment, DOCS_APP_<NAME>_URL and DOCS_APP_<NAME>_CAN_READ_TOKEN
(<NAME> is the app name in capitals, '-' as '_': DOCS_APP_ERP_URL), or Administration › Apps (one setting per app,
`app_link:<app>`, the token encrypted with the installation key). An app whose DOCS_APP_<NAME>_URL is set is configured
there only: the page shows it and cannot change it, so whoever runs the server can pin where Docs asks (an administrator
could otherwise point the link at an address that says yes to everything).

- at most MAX_REFS refs per request, timeout 3 s; no answer, an error status or anything but this shape: deny.
- answers are cached per (user, ref) for at most 60 s (DOCS_APP_CACHE_SECONDS). After a failure the app counts as
  down for 5 s: the rest of that question and every question in those 5 s are denied without asking, so an app that is
  down or hangs does not slow every list by the timeout. One question (all batches of a list) takes at most 5 s
  (BUDGET_S); what is not answered by then is denied. All of this per app: one app being down does not deny another.
- without an address or a can-read token for the app nobody is asked and every person is denied (fail closed),
  administrators and the sole user of an installation without sign-in included; the app itself (its service token)
  reads without asking.
- a document without a reference cannot be asked about: denied.
- besides the app's answer there is one other way to read (owner's decision of 2026-12-22): an app may let Docs'
  administrators give groups read access to all of its documents (`app.readers_set`, off by default; the ERP does not).
  A member of such a group reads them without the app being asked (`apps.read_through_groups`); never changes them.
- a document the app deleted (in the trash) is gone for persons: denied without asking; only the app's token reads and
  restores it (owner's decision of 2026-12-14, „Passt“).
- without sign-in (DOCS_AUTH=none) every request is the first administrator, so Docs never asks an app for a person:
  an app account's rights must not go to whoever reaches the address (owner's decision of 2026-12-14). Only the app's
  token reads its documents then; Docs logs it at start and Administration › Apps shows it.
"""
import hashlib
import logging
import os
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select, update

from . import models as m
from .commands import CommandError, Context
from .config import settings

log = logging.getLogger("docs.applink")
CAN_READ_PATH = "/api/v1/docs/can-read"
MAX_REFS = 200  # refs per request
CHECK_MAX = 2000  # documents of an app checked for one list (the newest first); more: narrow the list (external_ref_kind/id, q)
TIMEOUT_S = 3.0
FAIL_SECONDS = 5.0
BUDGET_S = 5.0  # all batches of one question together
SETTING = "app_link:"  # Administration › Apps: one setting per app, `app_link:<app>` = {"url", "token_enc", "by", "at"}
_ENV_LINK = re.compile(r"DOCS_APP_([A-Z0-9_]+?)_(URL|CAN_READ_TOKEN)")

_lock = threading.Lock()
# (login, app, kind, id, fingerprint of the link) → (allowed, until): a changed address or token asks anew at once, in
# every process, without waiting for the old answers to expire
_cache: dict[tuple[str, str, str, str, str], tuple[bool, float]] = {}
_down: dict[tuple[str, str], float] = {}  # (app, fingerprint) → until when it is not asked (after a failure)
_CACHE_MAX = 50_000
_now = time.monotonic  # replaced in tests


def ttl() -> float:
    try:
        return max(0.0, min(60.0, float(os.environ.get("DOCS_APP_CACHE_SECONDS", "60"))))
    except ValueError:
        return 60.0


# --- where Docs asks an app ------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Link:
    app: str
    url: str  # the app's base address (without the can-read path)
    token: str  # Docs' bearer token for the app's can-read endpoint ("" = none: nobody is asked)
    source: str  # "env" | "settings"
    by: str | None = None
    at: str | None = None

    @property
    def fingerprint(self) -> str:
        """Changes with the address or the token: the key of cached answers and failures."""
        return hashlib.sha256(f"{self.url}\0{self.token}".encode()).hexdigest()[:16]


def env_var(app: str, part: str) -> str:
    """The environment variable of an app's link: env_var("erp", "URL") → DOCS_APP_ERP_URL."""
    return f"DOCS_APP_{app.upper().replace('-', '_')}_{part}"


def _env_app(name: str) -> str:
    return name.lower().replace("_", "-")


def env_links() -> tuple[dict[str, Link], list[str]]:
    """Links from the environment and the variables that are ignored. An app is set in the environment only when its
    DOCS_APP_<NAME>_URL is set: then the environment alone decides (a link stored under Administration › Apps is not
    used). Ignored and listed: a bad or reserved app name (DOCS_APP_DOCS_URL), a token variable without its URL
    variable, a token that breaks the token rule (apps.token_problem). An address that cannot be used pins the app
    with no address (fail closed) and is listed too."""
    from .apps import APP_RE, RESERVED, token_problem
    parts: dict[str, dict[str, str]] = {}
    bad: list[str] = []
    for key, value in os.environ.items():
        hit = _ENV_LINK.fullmatch(key)
        if hit is None or not value.strip():
            continue
        app = _env_app(hit.group(1))
        if not APP_RE.fullmatch(app) or app in RESERVED:
            bad.append(key)
            continue
        parts.setdefault(app, {})[hit.group(2)] = value.strip()
    out: dict[str, Link] = {}
    for app, p in sorted(parts.items()):
        url, token = p.get("URL", ""), p.get("CAN_READ_TOKEN", "")
        if not url:
            bad.append(env_var(app, "CAN_READ_TOKEN"))  # a token without an address: not a link
            continue
        if url_problem(url):
            bad.append(env_var(app, "URL"))
            url = ""
        if token and "CHANGE_ME" not in token and token_problem(token):
            bad.append(env_var(app, "CAN_READ_TOKEN"))
            token = ""
        out[app] = Link(app, url.rstrip("/"), token, "env")
    return out, sorted(bad)


def url_problem(url: str) -> str | None:
    """Why an app's address cannot be used, or None: http(s) with a host and, if any, a numeric port; printable ASCII
    without spaces (a host in another script is written as xn--); no user or password (the token goes in the header),
    no query or fragment, not even an empty `?` or `#` (Docs appends the can-read path). Last, httpx must accept it as
    it will be asked."""
    url = url.strip()
    if not url or not url.isascii() or not url.isprintable() or any(c.isspace() for c in url):
        return "printable ASCII without spaces (write a host in another script as xn--…)"
    if "?" in url or "#" in url:
        return "no query or fragment"
    try:
        u = urlsplit(url)
        host = u.hostname
        u.port  # noqa: B018  raises for a port that is not a number or out of range
        if u.scheme not in ("http", "https") or not host:
            return "http:// or https:// with a host"
        if u.username is not None or u.password is not None:
            return "no user or password in the address"
        httpx.URL(url.rstrip("/") + CAN_READ_PATH)
    except (ValueError, httpx.InvalidURL):
        return "not an address (check the host and the port)"
    return None


def _stored(session=None, app: str | None = None) -> dict:
    """Links stored under Administration › Apps: app → {"url", "token_enc", "by", "at"} (all, or one app's)."""
    from sqlalchemy.exc import SQLAlchemyError
    if session is None:
        from . import db
        try:
            with db.SessionLocal() as own:
                return _stored(own, app)
        except SQLAlchemyError:  # no database (yet), e.g. CLI tools: the environment only
            return {}
    if app is not None:
        row = session.get(m.Setting, SETTING + app)
        rows = [row] if row is not None else []
    else:
        rows = list(session.scalars(select(m.Setting).where(m.Setting.key.like(SETTING + "%"))))
    return {r.key.removeprefix(SETTING): dict(r.value) for r in rows if isinstance(r.value, dict)}


def _decrypt(value: str) -> str:
    if not value:
        return ""
    from .mail import decrypt
    try:
        return decrypt(value)
    except Exception:  # noqa: BLE001  the installation key changed: the token has to be entered again
        return ""


def _stored_link(app: str, v) -> Link | None:
    if not isinstance(v, dict):
        return None
    return Link(app, str(v.get("url") or "").rstrip("/"), _decrypt(str(v.get("token_enc") or "")), "settings", v.get("by"), v.get("at"))


def links(session=None) -> dict[str, Link]:
    """Every app's link: the environment's, and those of Administration › Apps for apps the environment does not name."""
    out, _ = env_links()
    for app, v in _stored(session).items():
        ln = None if app in out else _stored_link(app, v)
        if ln is not None:
            out[app] = ln
    return out


def link(app: str, session=None) -> Link | None:
    """One app's link (the environment's first; only this app's stored token is decrypted)."""
    envs, _ = env_links()
    if app in envs:
        return envs[app]
    return _stored_link(app, _stored(session, app).get(app))


def shadowed(session=None) -> list[str]:
    """Apps with a link stored under Administration › Apps that the environment overrides (not used; removable)."""
    envs, _ = env_links()
    return sorted(a for a in _stored(session) if a in envs)


def usable(ln: Link | None) -> bool:
    """Can Docs ask this app? Only with an address and a token (not a CHANGE_ME placeholder)."""
    return bool(ln and ln.url and ln.token and "CHANGE_ME" not in ln.token)


def endpoint(app: str, session=None) -> tuple[str, str] | None:
    """(can-read address, token) of an app, or None when Docs cannot ask it (then: deny)."""
    ln = link(app, session)
    if not usable(ln):
        return None
    assert ln is not None
    return ln.url + CAN_READ_PATH, ln.token


def erp_attached(session=None) -> bool:
    """Docs is the file service of an ERP: the app `erp` has an address (DOCS_APP_ERP_URL set, even one that cannot be
    used, or a link stored under Administration › Apps). Mail then comes through the ERP's inbox and Docs has no
    mailboxes of its own (Docs.md 5.6). Only the ERP: links of other apps leave Docs' mail alone."""
    if os.environ.get(env_var("erp", "URL"), "").strip():
        return True
    ln = link("erp", session)
    return bool(ln and ln.url)


def clear_cache() -> None:
    """Forget cached answers and failures (tests; a changed link needs no clearing: its fingerprint is in the keys)."""
    with _lock:
        _cache.clear()
        _down.clear()


def _key(ref: tuple[str, str, str]) -> str:
    return f"{ref[1]}:{ref[2]}"


def _parse(body, refs: list[tuple[str, str, str]]) -> dict[tuple[str, str, str], bool] | None:
    """The answer of the can-read endpoint, or None when it is not of the agreed shape (then: deny)."""
    if not isinstance(body, dict):
        return None
    allow = body.get("allow")
    if isinstance(allow, bool):  # the single form: only for exactly one ref
        return {refs[0]: allow is True} if len(refs) == 1 else None
    if not isinstance(allow, dict):
        return None
    return {r: allow.get(_key(r)) is True for r in refs}


def _ask(app: str, login: str, refs: list[tuple[str, str, str]], timeout: float = TIMEOUT_S,
         ln: Link | None = None) -> dict[tuple[str, str, str], bool] | None:
    if ln is None or not usable(ln):
        return None
    url, token = ln.url + CAN_READ_PATH, ln.token
    body: dict = {"user": login, "refs": [{"app": r[0], "kind": r[1], "id": r[2]} for r in refs]}
    if len(refs) == 1:
        body["external_ref"] = body["refs"][0]
    try:
        # trust_env=False: no proxy from the environment sees the bearer token or the logins
        r = httpx.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=timeout, follow_redirects=False,
                       trust_env=False)
    except (httpx.HTTPError, httpx.InvalidURL, UnicodeError, ValueError) as exc:
        log.warning("can-read of app %s not reachable (%s): denied", app, type(exc).__name__)
        return None
    if r.status_code != 200:
        log.warning("can-read of app %s answered HTTP %s: denied", app, r.status_code)
        return None
    try:
        out = _parse(r.json(), refs)
    except ValueError:
        out = None
    if out is None:
        log.warning("can-read of app %s answered something else than {allow: …}: denied", app)
    return out


def check(login: str, refs: list[tuple[str, str, str]], session=None) -> dict[tuple[str, str, str], bool]:
    """May `login` read these refs (app, kind, id)? Cached answers first; the rest asked in batches, each app at its own
    link. Fail closed: an app that failed is not asked again for FAIL_SECONDS, and what is not answered within
    BUDGET_S is denied. Answers and failures are kept per link (its fingerprint): a changed address or token asks anew."""
    out: dict[tuple[str, str, str], bool] = {}
    ask: dict[str, list[tuple[str, str, str]]] = {}
    t = _now()
    deadline = t + BUDGET_S
    apps = {ref[0] for ref in refs}
    lns = {app: link(app, session) for app in apps}
    fps = {app: (ln.fingerprint if usable(ln) and ln is not None else "") for app, ln in lns.items()}
    with _lock:
        for ref in dict.fromkeys(refs):
            if not fps[ref[0]]:
                out[ref] = False  # no usable link: nobody is asked
                continue
            hit = _cache.get((login, *ref, fps[ref[0]]))
            if hit is not None and hit[1] > t:
                out[ref] = hit[0]
            else:
                out[ref] = False  # until the app says yes
                ask.setdefault(ref[0], []).append(ref)
    for app, todo in ask.items():
        fp = fps[app]
        for i in range(0, len(todo), MAX_REFS):
            left = deadline - _now()
            with _lock:
                down = _down.get((app, fp), 0.0) > _now()
            if down or left <= 0:
                if not down:
                    log.warning("can-read of app %s: no answer within %.0f s for one question; the rest is denied", app, BUDGET_S)
                break  # denied without asking (not cached: asked again once the app is back)
            part = todo[i:i + MAX_REFS]
            got = _ask(app, login, part, min(TIMEOUT_S, left), lns[app])
            if got is None:
                with _lock:
                    _down[(app, fp)] = _now() + FAIL_SECONDS
            until = _now() + (ttl() if got is not None else min(ttl(), FAIL_SECONDS))
            with _lock:
                if len(_cache) > _CACHE_MAX:
                    now_t = _now()
                    for k in [k for k, v in _cache.items() if v[1] <= now_t]:
                        del _cache[k]
                    if len(_cache) > _CACHE_MAX:
                        _cache.clear()
                for ref in part:
                    allow = bool(got and got.get(ref))
                    out[ref] = allow
                    if until > _now():
                        _cache[(login, *ref, fp)] = (allow, until)
    return out


def probe(ln: Link, login: str) -> str:
    """Administration › Apps › Test: ask the app about a made-up record of its own for `login`. `ok` (it answered in
    the agreed shape), `no_link` (no address or token), `unauthorized` (401/403: the token is wrong), `status`
    (another HTTP status), `shape` (not {allow: …}), `unreachable`."""
    if not usable(ln):
        return "no_link"
    ref = (ln.app, "docs-link-test", "0")
    one = {"app": ref[0], "kind": ref[1], "id": ref[2]}
    body = {"user": login, "refs": [one], "external_ref": one}
    try:
        r = httpx.post(ln.url + CAN_READ_PATH, json=body, headers={"Authorization": f"Bearer {ln.token}"}, timeout=TIMEOUT_S,
                       follow_redirects=False, trust_env=False)
    except (httpx.HTTPError, httpx.InvalidURL, UnicodeError, ValueError):
        return "unreachable"
    if r.status_code in (401, 403):
        return "unauthorized"
    if r.status_code != 200:
        return "status"
    try:
        return "ok" if _parse(r.json(), [ref]) is not None else "shape"
    except ValueError:
        return "shape"


def persons_closed() -> bool:
    """No sign-in (DOCS_AUTH=none): Docs never asks an app for a person, so no person reads an app's documents."""
    return settings.auth == "none"


def _login(session, user_id: str) -> str | None:
    from .auth import User
    u = session.get(User, user_id)
    return u.login if u is not None and u.active else None


def allowed(session, user_id: str, rows) -> set[str]:
    """Of rows (id, owner_app, ext_app, ext_kind, ext_id) the ids this person may read, by asking the owning app.
    Never without sign-in (persons_closed), never for a document in the trash (the app deleted it: gone for persons)."""
    if persons_closed():
        return set()
    login = _login(session, user_id)
    if login is None:
        return set()
    from .apps import read_through_groups
    rows = list(rows)
    open_apps = read_through_groups(session, user_id) if any(r[1] != "docs" for r in rows) else set()
    out: set[str] = set()
    if through := [r[0] for r in rows if r[1] in open_apps]:  # a group's right: all of the app's documents but its trash
        for i in range(0, len(through), 1000):
            out |= set(session.scalars(select(m.Document.id).where(m.Document.id.in_(through[i:i + 1000]), m.Document.deleted_at.is_(None))))
        rows = [r for r in rows if r[1] not in open_apps]
    refs = {}
    for doc_id, owner, ext_app, kind, ext_id in rows:
        if owner == "docs":
            continue
        if kind and ext_id and (ext_app or owner) == owner:  # an app answers only for its own records
            refs[doc_id] = (owner, kind, ext_id)
    if refs:  # deleted by the app: not asked about, denied (owner's decision of 2026-12-14)
        ids = list(refs)
        for i in range(0, len(ids), 1000):
            for gone in session.scalars(select(m.Document.id).where(m.Document.id.in_(ids[i:i + 1000]), m.Document.deleted_at.is_not(None))):
                refs.pop(gone, None)
    if not refs:
        return out
    answer = check(login, list(refs.values()), session)
    return out | {doc_id for doc_id, ref in refs.items() if answer.get(ref)}


def can_read(ctx: Context, d: m.Document) -> bool:
    """May the caller read this document? A service token: only its own app's documents. A person: the space rights
    for Docs' own documents, the owning app's answer for an app's document. Internal jobs (no person): yes."""
    if ctx.how == "app":
        return d.owner_app == ctx.app
    if d.owner_app == "docs":
        if ctx.user_id is None:
            return True
        from . import auth
        return d.space_id in auth.readable(ctx.session, ctx.user_id)
    if ctx.user_id is None:
        return True
    if d.deleted_at is not None:  # deleted by the app: gone for persons, only its token reads and restores it
        return False
    return d.id in allowed(ctx.session, ctx.user_id, [(d.id, d.owner_app, d.ext_app, d.ext_kind, d.ext_id)])


def readable_ids(ctx: Context | None, docs) -> set[str]:
    """Of these documents the ids the reader may read, like `can_read`, asking an app once for all of its documents.
    For answers that name other documents (possible duplicates, the sources of a derived file). None: an internal
    job, which reads everything."""
    docs = [d for d in docs if d is not None]
    if ctx is None or (ctx.how != "app" and ctx.user_id is None):
        return {d.id for d in docs}
    if ctx.how == "app" or ctx.user_id is None:
        return {d.id for d in docs if d.owner_app == ctx.app}
    out: set[str] = set()
    own = [d for d in docs if d.owner_app == "docs"]
    if own:
        from . import auth
        spaces = set(auth.readable(ctx.session, ctx.user_id))
        out |= {d.id for d in own if d.space_id in spaces}
    others = [(d.id, d.owner_app, d.ext_app, d.ext_kind, d.ext_id) for d in docs if d.owner_app != "docs"]
    if others:
        out |= allowed(ctx.session, ctx.user_id, others)
    return out


def writes_refused(d: m.Document) -> CommandError:
    """The error a person gets for changing or deleting a document another app owns."""
    app = d.owner_app.upper()
    return CommandError(f"This document belongs to the {app}: it is changed and deleted there, not in Docs.", 409, code="app_owned",
                        owner_app=d.owner_app)


def reads_all(ctx: Context) -> set[str]:
    """Apps all of whose documents (but the trash) the person reads through a group; none without sign-in."""
    from .apps import read_through_groups
    if persons_closed() or ctx.user_id is None or _login(ctx.session, ctx.user_id) is None:
        return set()
    return read_through_groups(ctx.session, ctx.user_id)


def gate(ctx: Context, q, owner: str, among: list[str] | None = None):
    """Limit a query of the documents of the app `owner` to those the person may read. `among`: only
    these ids are candidates (search hits). At most CHECK_MAX documents are asked about (the newest)."""
    if owner in reads_all(ctx):  # a group's right: all but the trash; nobody is asked, so no limit either
        return q.where(m.Document.deleted_at.is_(None))
    cand = q.with_only_columns(m.Document.id, m.Document.owner_app, m.Document.ext_app, m.Document.ext_kind, m.Document.ext_id)
    if among is not None:
        cand = cand.where(m.Document.id.in_(among or [""]))
    rows = ctx.session.execute(cand.order_by(m.Document.created_at.desc(), m.Document.id).limit(CHECK_MAX)).all()
    ok = allowed(ctx.session, ctx.user_id, rows) if ctx.user_id else set()
    return q.where(m.Document.id.in_(ok or {""}))


def trash_unbound(session) -> int:
    """App documents the app did not confirm (document.bind) within DOCS_APP_BIND_HOURS go to the trash: "first the
    file into Docs, then the reference in the app" – a file whose transaction in the app failed is cleaned up."""
    from . import apps
    from .auditlog import audit
    limit = datetime.now(timezone.utc) - timedelta(hours=apps.bind_hours())
    unbound = (m.Document.owner_app != "docs", m.Document.bound_at.is_(None), m.Document.deleted_at.is_(None))
    rows = session.execute(select(m.Document.id, m.Document.owner_app).where(*unbound, m.Document.created_at < limit).limit(500)).all()
    now = datetime.now(timezone.utc)
    n = 0
    for doc_id, owner in rows:
        # still unbound at this moment: a bind committed since the list was read wins (review 6a: it ended in the trash)
        done = session.execute(update(m.Document).where(m.Document.id == doc_id, *unbound)
                               .values(deleted_at=now, unbound_trashed_at=now).execution_options(synchronize_session=False))
        if done.rowcount:
            audit(session, "system", "trash_unbound", doc_id, {"owner_app": owner, "hours": apps.bind_hours()})
            n += 1
    session.commit()
    return n


def trashed_unbound(d: m.Document) -> bool:
    """Is the document in the trash because nobody bound it (trash_unbound), and not because it was deleted?"""
    from .auth import _aware
    return d.deleted_at is not None and d.unbound_trashed_at is not None and _aware(d.deleted_at) == _aware(d.unbound_trashed_at)
