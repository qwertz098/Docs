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
- answers are cached per (user, ref) for at most 60 s (DOCS_ERP_CACHE_SECONDS). After a failure the app counts as
  down for 5 s: the rest of that question and every question in those 5 s are denied without asking, so an ERP that is
  down or hangs does not slow every list by the timeout. One question (all batches of a list) takes at most 5 s
  (BUDGET_S); what is not answered by then is denied.
- without DOCS_ERP_URL or DOCS_ERP_TOKEN nobody is asked and every person is denied (fail closed), administrators
  and the sole user of an installation without sign-in included; the app itself (its service token) reads without
  asking.
- a document without a reference cannot be asked about: denied.
- a document the app deleted (in the trash) is gone for persons: denied without asking; only the app's token reads and
  restores it (owner's decision of 2026-12-14, „Passt“).
- without sign-in (DOCS_AUTH=none) every request is the first administrator, so Docs never asks the app for a person:
  an app account's rights must not go to whoever reaches the address (owner's decision of 2026-12-14). Only the app's
  token reads its documents then; Docs logs it at start and Administration › Apps shows it.
Apps other than the ERP have no address to ask yet: their documents are read only by their own service token.
"""
import logging
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select, update

from . import models as m
from .commands import CommandError, Context
from .config import settings

log = logging.getLogger("docs.erp")
MAX_REFS = 200  # refs per request
CHECK_MAX = 2000  # documents of an app checked for one list (the newest first); more: narrow the list (external_ref_kind/id, q)
TIMEOUT_S = 3.0
FAIL_SECONDS = 5.0
BUDGET_S = 5.0  # all batches of one question together

_lock = threading.Lock()
_cache: dict[tuple[str, str, str, str], tuple[bool, float]] = {}
_down: dict[str, float] = {}  # app → until when it is not asked (after a failure)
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


def _ask(app: str, login: str, refs: list[tuple[str, str, str]], timeout: float = TIMEOUT_S) -> dict[tuple[str, str, str], bool] | None:
    where = endpoint(app)
    if where is None:
        return None
    url, token = where
    body: dict = {"user": login, "refs": [{"app": r[0], "kind": r[1], "id": r[2]} for r in refs]}
    if len(refs) == 1:
        body["external_ref"] = body["refs"][0]
    try:
        r = httpx.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=timeout, follow_redirects=False)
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
    """May `login` read these refs (app, kind, id)? Cached answers first; the rest asked in batches. Fail closed: an app
    that failed is not asked again for FAIL_SECONDS, and what is not answered within BUDGET_S is denied."""
    out: dict[tuple[str, str, str], bool] = {}
    ask: dict[str, list[tuple[str, str, str]]] = {}
    t = _now()
    deadline = t + BUDGET_S
    with _lock:
        for ref in dict.fromkeys(refs):
            hit = _cache.get((login, *ref))
            if hit is not None and hit[1] > t:
                out[ref] = hit[0]
            else:
                out[ref] = False  # until the app says yes
                ask.setdefault(ref[0], []).append(ref)
    for app, todo in ask.items():
        for i in range(0, len(todo), MAX_REFS):
            left = deadline - _now()
            with _lock:
                down = _down.get(app, 0.0) > _now()
            if down or left <= 0:
                if not down:
                    log.warning("ERP can-read: no answer within %.0f s for one question; the rest is denied", BUDGET_S)
                break  # denied without asking (not cached: asked again once the app is back)
            part = todo[i:i + MAX_REFS]
            got = _ask(app, login, part, min(TIMEOUT_S, left))
            if got is None:
                with _lock:
                    _down[app] = _now() + FAIL_SECONDS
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
