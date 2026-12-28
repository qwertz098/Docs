"""The audit log: every change as an entry in a hash chain (integrity.py checks it); entries that must outlive the
caller's transaction (audit_now), and the log as a command for the people who may read it."""
import hashlib
import json
from contextvars import ContextVar
from datetime import datetime, timezone

from sqlalchemy import event, select, text
from sqlalchemy.orm import Session

from . import models as m
from . import schemas as s
from .commands import Context, command

def _hash(prev: str, at: datetime, actor: str, action: str, doc_id: str | None, detail: dict) -> str:
    raw = json.dumps([prev, at.isoformat(), actor, action, doc_id, detail], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def _serialise_audit(session) -> None:
    """Two writers must not read the same predecessor (P4): PostgreSQL takes a transaction lock, SQLite the write
    lock (a no-op write) before the last entry is read; both are held until commit."""
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        session.execute(text("SELECT pg_advisory_xact_lock(7340551)"))
    elif dialect == "sqlite":
        session.execute(text("UPDATE audit_log SET id = id WHERE 0"))


# The batch (batch.py) a change belongs to: every entry written while it runs carries its id, so the history shows the
# changes of one batch as a group and document.batch_undo finds them.
BATCH: ContextVar[dict | None] = ContextVar("docs_batch", default=None)


def audit(session, actor: str, action: str, doc_id: str | None, detail: dict | None = None) -> None:
    _serialise_audit(session)
    last = session.scalars(select(m.AuditLog).order_by(m.AuditLog.id.desc()).limit(1)).first()
    prev = last.hash if last else "0" * 64
    at = datetime.now(timezone.utc).replace(microsecond=0)
    detail = detail or {}
    group = BATCH.get()
    if group and "batch" not in detail:
        detail = {**detail, "batch": group["id"], **({"undo": True} if group.get("undo") else {})}
    session.add(m.AuditLog(at=at, actor=actor, action=action, document_id=doc_id, detail=detail, prev_hash=prev,
                           hash=_hash(prev, at, actor, action, doc_id, detail)))
    session.flush()


# Sessions that already wrote in their transaction: a second session would wait for their lock (S17 audit below).
@event.listens_for(Session, "after_flush")
def _wrote(session, ctx):
    session.info["wrote"] = True


@event.listens_for(Session, "after_commit")
@event.listens_for(Session, "after_rollback")
def _clean(session):
    session.info.pop("wrote", None)


def audit_now(session, actor: str, action: str, doc_id: str | None, detail: dict | None = None, extra=None) -> None:
    """An audit entry (plus optional rows) that stays even when the caller's transaction is rolled back: written in its
    own session, unless the caller already holds the write lock (then in the caller's session, which commits it with
    the rest)."""
    from . import db
    if session.info.get("wrote") or db.SessionLocal.kw.get("bind") is None:
        for row in extra or []:
            session.add(row)
        audit(session, actor, action, doc_id, detail)
        return
    with db.SessionLocal() as own:
        for row in extra or []:
            own.add(row)
        audit(own, actor, action, doc_id, detail)
        own.commit()


def chain_ok(session) -> bool:
    prev = "0" * 64
    for row in session.scalars(select(m.AuditLog).order_by(m.AuditLog.id)):
        at = row.at if row.at.tzinfo else row.at.replace(tzinfo=timezone.utc)
        if row.prev_hash != prev or row.hash != _hash(prev, at, row.actor, row.action, row.document_id, row.detail):
            return False
        prev = row.hash
    return True


def _purged_app_documents(session, rows) -> dict[str, str]:
    """Of the entries' documents those that are gone and were another app's (app link): document id → app. Their
    entries are shown without details (title, file name, checksum, tags): the app decided who read them, and nobody
    can ask it any more (review 6a). Known by the app's own entries (`app:` actors) or an `owner_app` in the detail."""
    from sqlalchemy import or_
    ids = {r.document_id for r in rows if r.document_id}
    if not ids:
        return {}
    ids -= set(session.scalars(select(m.Document.id).where(m.Document.id.in_(ids))))
    out: dict[str, str] = {}
    for doc_id, actor, detail in session.execute(
            select(m.AuditLog.document_id, m.AuditLog.actor, m.AuditLog.detail).where(
                m.AuditLog.document_id.in_(ids or {""}),
                or_(m.AuditLog.actor.like("app:%"), m.AuditLog.action.in_(("create", "purge", "trash_unbound", "bind"))))):
        app = (detail or {}).get("owner_app") if isinstance(detail, dict) else None
        if isinstance(app, str) and app != "docs":
            out[doc_id] = app
        elif actor.startswith("app:") and doc_id not in out:
            out[doc_id] = actor[4:].split("/")[0] or "app"
    return out


QUARANTINE_ACTIONS = ("quarantine", "quarantine_release", "quarantine_discard", "reject")


def _app_files(session, rows) -> dict[int, str]:
    """Of the entries about held or refused files those of an app's file (app link): entry id → app. A person sees
    them only as "file of the ERP" – no file name, check details or ERP user (owner's decision of 2026-12-14)."""
    rows = [r for r in rows if r.action in QUARANTINE_ACTIONS and r.document_id is None]
    qids = {(r.detail or {}).get("quarantine") for r in rows if isinstance(r.detail, dict)} - {None}
    held = {q.id: (q.meta or {}).get("owner_app") for q in session.scalars(select(m.Quarantine).where(m.Quarantine.id.in_(qids or {""})))}
    out: dict[int, str] = {}
    for r in rows:
        detail = r.detail if isinstance(r.detail, dict) else {}
        app = held.get(detail.get("quarantine")) or detail.get("owner_app") or (r.actor[4:].split("/")[0] if r.actor.startswith("app:") else None)
        if isinstance(app, str) and app and app != "docs":
            out[r.id] = app
    return out


def _actor_names(login: str) -> list[str]:
    return [login, f"agent for {login}", f"intake:{login}", f"{login} (agent)", f"agent for {login} (agent)"]


@command("audit.list", "Audit log: entries of documents I can read and my own actions (administrators: also system events)",
         input=s.AuditIn, output=s.AuditList, method="GET", path="/audit")
def list_audit(ctx: Context, p: s.AuditIn) -> s.AuditList:
    from sqlalchemy import and_, exists, or_
    from . import auth, integrity
    from .documents import _doc
    q = select(m.AuditLog).order_by(m.AuditLog.id.desc()).limit(p.limit)
    if p.document_id:
        _doc(ctx, p.document_id, deleted=None, write=False)
        ids, todo = [p.document_id], [p.document_id]
        while todo and len(ids) < 200:  # with the history of the documents whose originals it took (arranged, merged)
            todo = list(ctx.session.scalars(select(m.Document.id).where(m.Document.absorbed_into.in_(todo))))
            ids += todo
        q = q.where(m.AuditLog.document_id.in_(ids))
    if ctx.user_id is not None:
        # per entry, by the document's key (as "IN (all readable documents)" it listed every document first: 100 ms
        # for a document's history in 50,000 – load test)
        readable_docs = exists().where(m.Document.id == m.AuditLog.document_id,
                                       m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
        user = ctx.session.get(auth.User, ctx.user_id)
        mine = and_(m.AuditLog.document_id.is_(None), m.AuditLog.actor.in_(_actor_names(user.login) if user else []))
        if auth.is_admin(ctx.session, ctx.user_id):
            gone = ~exists().where(m.Document.id == m.AuditLog.document_id)
            q = q.where(or_(m.AuditLog.document_id.is_(None), readable_docs, gone))
        else:
            q = q.where(or_(readable_docs, mine))
    found = list(ctx.session.scalars(q))
    hidden = _purged_app_documents(ctx.session, found) if ctx.user_id is not None else {}
    files = _app_files(ctx.session, found) if ctx.user_id is not None else {}

    def shown(r) -> dict:
        if r.document_id in hidden:
            return {"owner_app": hidden[r.document_id], "hidden": True}
        if r.id in files:
            return {"owner_app": files[r.id], "hidden": True, **{k: v for k, v in (r.detail or {}).items() if k in ("quarantine", "reason")}}
        return r.detail
    rows = [s.AuditOut(id=r.id, at=r.at, actor=f"app:{files[r.id]}" if r.id in files and r.actor.startswith("app:") else r.actor,
                       action=r.action, document_id=r.document_id, hash=r.hash, detail=shown(r))
            for r in found]
    last = integrity.settings_of(ctx.session)
    return s.AuditList(items=rows, chain_ok=bool(last.get("chain_ok", True)), chain_checked_at=last.get("last_run"))
