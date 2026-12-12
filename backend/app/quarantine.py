"""Quarantine (W5): files the check found suspicious are kept apart, never shown or read. Administrators list them,
release one (it then becomes a document, unchecked by intention, with a note) or discard it. Agents may only propose
a release; discarding is for people only."""
from datetime import datetime

from sqlalchemy import select

from . import models as m
from . import schemas as s
from . import storage
from .commands import CommandError, Context, command


class QuarantineOut(s.BaseModel):
    id: str
    filename: str
    size: int | None
    reason: str
    source: str | None
    created_at: datetime
    user: str | None = s.Field(None, description="Who sent it in (login, intake:<login>, inbox, …)")


class QuarantineList(s.BaseModel):
    items: list[QuarantineOut]


class ReleaseOut(s.BaseModel):
    document_id: str
    readable: bool = s.Field(True, description="The releasing person may open the document (else it went to another person's space)")
    space_name: str | None = s.Field(None, description="Where the document went (the person's or entity's name)")


def _out(q: m.Quarantine) -> QuarantineOut:
    reasons = (q.findings or {}).get("reasons") or []
    return QuarantineOut(id=q.id, filename=q.filename, size=q.size_bytes, reason=" ".join(reasons) or "suspicious", source=q.source,
                         created_at=q.created_at, user=q.actor)


def _held(ctx: Context, qid: str) -> m.Quarantine:
    q = ctx.session.get(m.Quarantine, qid)
    if q is None or q.status != "held":
        raise CommandError("File in the quarantine not found.", 404, code="not_found")
    return q


@command("quarantine.list", "Files held in the quarantine (administrators)", input=s.Empty, output=QuarantineList, method="GET",
         path="/quarantine", admin=True)
def list_held(ctx: Context, p: s.Empty) -> QuarantineList:
    rows = ctx.session.scalars(select(m.Quarantine).where(m.Quarantine.status == "held").order_by(m.Quarantine.created_at.desc()))
    return QuarantineList(items=[_out(q) for q in rows])


@command("quarantine.release", "Release a file from the quarantine: it becomes a document on the stack (agents: proposal only)",
         input=s.IdIn, output=ReleaseOut, method="POST", path="/quarantine/{id}/release", kind="propose", admin=True)
def release(ctx: Context, p: s.IdIn) -> ReleaseOut:
    from . import auth
    from .auditlog import audit
    from .filing import store_released
    q = _held(ctx, p.id)
    data = storage.get(q.storage_key)
    space = q.space_id if q.space_id and ctx.session.get(auth.Space, q.space_id) is not None else auth.default_space(ctx)
    d = store_released(ctx.session, data, q, ctx.actor, space)
    q.status = "released"
    storage.remove(q.storage_key)
    audit(ctx.session, ctx.actor, "quarantine_release", d.id, {"file": q.filename, "quarantine": q.id})
    sp = ctx.session.get(auth.Space, space)
    readable = ctx.user_id is None or space in auth.readable(ctx.session, ctx.user_id)
    return ReleaseOut(document_id=d.id, readable=readable, space_name=sp.name if sp is not None else None)


@command("quarantine.discard", "Delete a file from the quarantine for good (people only)", input=s.IdIn, output=s.NoContent, method="POST",
         path="/quarantine/{id}/discard", kind="write", admin=True, people_only=True)
def discard(ctx: Context, p: s.IdIn) -> s.NoContent:
    from .auditlog import audit
    q = _held(ctx, p.id)
    storage.remove(q.storage_key)
    q.status = "discarded"
    audit(ctx.session, ctx.actor, "quarantine_discard", None, {"file": q.filename, "quarantine": q.id})
    return s.NoContent()
