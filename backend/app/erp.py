"""The ERP link, Docs → ERP: may this person read this business record? (decision of 2026-12-13, design by the MiniERP
session; ground rule: "The ERP owns its business records; Docs never stores rights on them and asks the ERP (deny if
it does not answer).")

A document another app owns (owner_app ≠ "docs") lives in that app's space, on which no person has rights. When a
person – in the app, over REST or MCP, or through an agent acting for them – reads such a document (get, list and
search hits, file, page and preview, ZIP export, batch), Docs asks the app:

    POST {DOCS_ERP_URL}/api/v1/docs/can-read
    Authorization: Bearer <DOCS_ERP_TOKEN>
    {"user": "<login>", "refs": [{"app": "erp", "kind": "purchase_doc", "id": "<id>"}, …],
     "external_ref": {…}}                      # the single form, only when exactly one ref is asked
    → {"allow": {"purchase_doc:<id>": true, …}}  # or, for a single ref, {"allow": true}

- at most MAX_REFS refs per request, timeout 3 s; no answer, an error status or anything but this shape: deny.
- answers are cached per (user, ref) for at most 60 s (DOCS_ERP_CACHE_SECONDS); a failure for 5 s, so an ERP that is
  down does not slow every list by the timeout.
- without DOCS_ERP_URL or DOCS_ERP_TOKEN nobody is asked and every person is denied (fail closed), administrators
  and the sole user of an installation without sign-in included; the app itself (its service token) reads without
  asking.
- a document without a reference cannot be asked about: denied.
Apps other than the ERP have no address to ask yet: their documents are read only by their own service token.
"""
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select

from . import models as m
from .commands import CommandError, Context
from .config import settings

log = logging.getLogger("docs.erp")
MAX_REFS = 200  # refs per request
CHECK_MAX = 2000  # documents of an app checked for one list (the newest first); more: narrow the list (external_ref_kind/id, q)
TIMEOUT_S = 3.0
FAIL_SECONDS = 5.0

_lock = threading.Lock()
_cache: dict[tuple[str, str, str, str], tuple[bool, float]] = {}
_CACHE_MAX = 50_000
_now = time.monotonic  # replaced in tests


def ttl() -> float:
    try:
        return max(0.0, min(60.0, float(os.environ.get("DOCS_ERP_CACHE_SECONDS", "60"))))
    except ValueError:
        return 60.0


def endpoint(app: str) -> tuple[str, str] | None:
    """(can-read address, token) of an app, or None when Docs cannot ask it (then: deny)."""
    if app != "erp":
        return None
    url, token = settings.erp_url.rstrip("/"), os.environ.get("DOCS_ERP_TOKEN", "").strip()
    if not url or not token or "CHANGE_ME" in token:
        return None
    return f"{url}/api/v1/docs/can-read", token


def clear_cache() -> None:
    with _lock:
        _cache.clear()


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


def _ask(app: str, login: str, refs: list[tuple[str, str, str]]) -> dict[tuple[str, str, str], bool] | None:
    where = endpoint(app)
    if where is None:
        return None
    url, token = where
    body: dict = {"user": login, "refs": [{"app": r[0], "kind": r[1], "id": r[2]} for r in refs]}
    if len(refs) == 1:
        body["external_ref"] = body["refs"][0]
    try:
        r = httpx.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT_S, follow_redirects=False)
    except httpx.HTTPError as exc:
        log.warning("ERP can-read not reachable (%s): denied", type(exc).__name__)
        return None
    if r.status_code != 200:
        log.warning("ERP can-read answered HTTP %s: denied", r.status_code)
        return None
    try:
        out = _parse(r.json(), refs)
    except ValueError:
        out = None
    if out is None:
        log.warning("ERP can-read answered something else than {allow: …}: denied")
    return out


def check(login: str, refs: list[tuple[str, str, str]]) -> dict[tuple[str, str, str], bool]:
    """May `login` read these refs (app, kind, id)? Cached answers first; the rest asked in batches. Fail closed."""
    out: dict[tuple[str, str, str], bool] = {}
    ask: dict[str, list[tuple[str, str, str]]] = {}
    t = _now()
    with _lock:
        for ref in dict.fromkeys(refs):
            hit = _cache.get((login, *ref))
            if hit is not None and hit[1] > t:
                out[ref] = hit[0]
            else:
                ask.setdefault(ref[0], []).append(ref)
    for app, todo in ask.items():
        for i in range(0, len(todo), MAX_REFS):
            part = todo[i:i + MAX_REFS]
            got = _ask(app, login, part)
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
                        _cache[(login, *ref)] = (allow, until)
    return out


def _login(session, user_id: str) -> str | None:
    from .auth import User
    u = session.get(User, user_id)
    return u.login if u is not None and u.active else None


def allowed(session, user_id: str, rows) -> set[str]:
    """Of rows (id, owner_app, ext_app, ext_kind, ext_id) the ids this person may read, by asking the owning app."""
    login = _login(session, user_id)
    if login is None:
        return set()
    refs = {}
    for doc_id, owner, ext_app, kind, ext_id in rows:
        if owner == "docs":
            continue
        if kind and ext_id and (ext_app or owner) == owner:  # an app answers only for its own records
            refs[doc_id] = (owner, kind, ext_id)
    if not refs:
        return set()
    answer = check(login, list(refs.values()))
    return {doc_id for doc_id, ref in refs.items() if answer.get(ref)}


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


def gate(ctx: Context, q, among: list[str] | None = None):
    """Limit a document query of an app's documents (owner_app ≠ docs) to those the person may read. `among`: only
    these ids are candidates (search hits). At most CHECK_MAX documents are asked about (the newest)."""
    cand = q.with_only_columns(m.Document.id, m.Document.owner_app, m.Document.ext_app, m.Document.ext_kind, m.Document.ext_id)
    if among is not None:
        cand = cand.where(m.Document.id.in_(among or [""]))
    rows = ctx.session.execute(cand.order_by(m.Document.created_at.desc(), m.Document.id).limit(CHECK_MAX)).all()
    ok = allowed(ctx.session, ctx.user_id, rows) if ctx.user_id else set()
    return q.where(m.Document.id.in_(ok or {""}))


def trash_unbound(session) -> int:
    """App documents the app did not confirm (document.bind) within DOCS_ERP_BIND_HOURS go to the trash: "first the
    file into Docs, then the reference in the ERP" – a file whose ERP transaction failed is cleaned up."""
    from . import apps
    from .auditlog import audit
    limit = datetime.now(timezone.utc) - timedelta(hours=apps.bind_hours())
    rows = session.scalars(select(m.Document).where(m.Document.owner_app != "docs", m.Document.bound_at.is_(None),
                                                    m.Document.deleted_at.is_(None), m.Document.created_at < limit).limit(500)).all()
    now = datetime.now(timezone.utc)
    for d in rows:
        d.deleted_at = now
        audit(session, "system", "trash_unbound", d.id, {"owner_app": d.owner_app, "hours": apps.bind_hours()})
    session.commit()
    return len(rows)
