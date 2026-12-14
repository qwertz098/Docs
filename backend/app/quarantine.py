"""Quarantine (W5): files the check found suspicious are kept apart, never shown or read. Administrators list them,
release one (it then becomes a document, unchecked by intention, with a note) or discard it. Agents may only propose
a release; discarding is for people only. An app's service token (ERP link) releases or discards its own app's files
directly, with a reason kept in the history (the administrator decides in the ERP).

An app's file (ERP link, owner's decision of 2026-12-14, „Passt“): persons, administrators included, see it only as
"file of the ERP" – no file name, no reference, no target document, no ERP user. They may discard it (that protects),
never release it (that would write into the ERP's record): only the app's own token releases it."""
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
    owner_app: str | None = s.Field(None, description="An app's file (ERP link): the app it was meant for")
    external_ref: dict | None = s.Field(None, description="An app's file: the record it was meant for")
    document_id: str | None = s.Field(None, description="An app's file: a new version of this document")
    app_file: bool = s.Field(False, description="An app's file seen by a person: name, reference and target are hidden; only the "
                             "app's token releases it, a person may only discard it")


class DecisionIn(s.BaseModel):
    id: str = s.Field(description="Quarantine entry id")
    reason: str | None = s.Field(None, max_length=500, description="Why (kept in the history); required for an app's service token")


class QuarantineList(s.BaseModel):
    items: list[QuarantineOut]


class ReleaseOut(s.BaseModel):
    document_id: str
    readable: bool = s.Field(True, description="The releasing person may open the document (else it went to another person's space)")
    space_name: str | None = s.Field(None, description="Where the document went (the person's or entity's name)")


def app_of(q: m.Quarantine) -> str | None:
    """The app a held file was meant for (ERP link), or None for a person's file."""
    app = (q.meta or {}).get("owner_app")
    return app if isinstance(app, str) and app and app != "docs" else None


def _out(q: m.Quarantine, ctx: Context | None = None) -> QuarantineOut:
    reasons = (q.findings or {}).get("reasons") or []
    meta = q.meta or {}
    app = app_of(q)
    if app and (ctx is None or ctx.how != "app"):  # a person: only "file of the ERP"
        return QuarantineOut(id=q.id, filename=f"File of the {app.upper()}", size=q.size_bytes, reason=" ".join(reasons) or "suspicious",
                             source=q.source, created_at=q.created_at, user=f"app:{app}", owner_app=app, app_file=True)
    return QuarantineOut(id=q.id, filename=q.filename, size=q.size_bytes, reason=" ".join(reasons) or "suspicious", source=q.source,
                         created_at=q.created_at, user=q.actor, owner_app=meta.get("owner_app"), external_ref=meta.get("external_ref"),
                         document_id=meta.get("document_id"))


def _held(ctx: Context, qid: str, reason: str | None = None) -> m.Quarantine:
    """A held entry. A service token (ERP link) reaches only its own app's files and must give a reason: the
    administrator decides in the ERP, Docs keeps the reason in its history."""
    q = ctx.session.get(m.Quarantine, qid)
    if q is None or q.status != "held":
        raise CommandError("File in the quarantine not found.", 404, code="not_found")
    if ctx.how == "app":
        if (q.meta or {}).get("owner_app") != ctx.app:
            raise CommandError("File in the quarantine not found.", 404, code="not_found")
        if not reason or len(reason.strip()) < 3:
            raise CommandError("A reason is needed (kept in the history).", 400, code="reason_required")
    return q


def refuse_release(ctx: Context, q: m.Quarantine | None) -> None:
    """A person (or an agent's proposal) never releases an app's file: it would write into the app's record."""
    app = app_of(q) if q is not None else None
    if app and ctx.how != "app":
        raise CommandError(f"This file belongs to the {app.upper()}: only the {app.upper()} releases it. You may discard it.", 409,
                           code="app_owned", owner_app=app)


@command("quarantine.list", "Files held in the quarantine (administrators)", input=s.Empty, output=QuarantineList, method="GET",
         path="/quarantine", admin=True)
def list_held(ctx: Context, p: s.Empty) -> QuarantineList:
    rows = ctx.session.scalars(select(m.Quarantine).where(m.Quarantine.status == "held").order_by(m.Quarantine.created_at.desc()))
    if ctx.how == "app":  # a service token sees its own app's files only
        return QuarantineList(items=[_out(q, ctx) for q in rows if (q.meta or {}).get("owner_app") == ctx.app])
    return QuarantineList(items=[_out(q, ctx) for q in rows])


@command("quarantine.release", "Release a file from the quarantine: it becomes a document on the stack (agents: proposal only; an app's service "
         "token releases its own files directly, with a reason; never a file of the ERP for a person: only its token releases it)",
         input=DecisionIn, output=ReleaseOut, method="POST", path="/quarantine/{id}/release", kind="propose", admin=True)
def release(ctx: Context, p: DecisionIn) -> ReleaseOut:
    from . import auth
    from .auditlog import audit
    from .filing import store_released
    q = _held(ctx, p.id, p.reason)
    refuse_release(ctx, q)
    data = storage.get(q.storage_key)
    space = q.space_id if q.space_id and ctx.session.get(auth.Space, q.space_id) is not None else auth.default_space(ctx)
    d = store_released(ctx.session, data, q, ctx.actor, space)
    q.status = "released"
    storage.remove(q.storage_key)
    audit(ctx.session, ctx.actor, "quarantine_release", d.id, {"file": q.filename, "quarantine": q.id,
                                                               **({"reason": p.reason.strip()} if p.reason else {})})
    sp = ctx.session.get(auth.Space, space)
    readable = ctx.user_id is None or space in auth.readable(ctx.session, ctx.user_id)
    if ctx.how == "app":
        readable = d.owner_app == ctx.app
    return ReleaseOut(document_id=d.id, readable=readable, space_name=sp.name if sp is not None else None)


@command("quarantine.discard", "Delete a file from the quarantine for good (people only; an app's service token for its own files, "
         "with a reason)", input=DecisionIn, output=s.NoContent, method="POST",
         path="/quarantine/{id}/discard", kind="write", admin=True, people_only=True)
def discard(ctx: Context, p: DecisionIn) -> s.NoContent:
    from .auditlog import audit
    q = _held(ctx, p.id, p.reason)
    storage.remove(q.storage_key)
    q.status = "discarded"
    app = app_of(q)
    what = {"owner_app": app} if app and ctx.how != "app" else {"file": q.filename}  # a person never learns an app file's name
    audit(ctx.session, ctx.actor, "quarantine_discard", None, {**what, "quarantine": q.id,
                                                               **({"reason": p.reason.strip()} if p.reason else {})})
    return s.NoContent()
