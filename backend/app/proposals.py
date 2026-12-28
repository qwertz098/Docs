"""Proposals: what an agent may only propose (changes that affect rights or other people) waits here until a person
who may run it decides; it then runs with that person's rights."""
from datetime import datetime, timezone

from sqlalchemy import select

from . import models as m
from . import schemas as s
from .auditlog import audit
from .commands import REGISTRY, Command, CommandError, Context, command
from .documents import _doc

def _target(ctx: Context, cmd: Command, data) -> tuple[str | None, str | None]:
    """(space, document) a proposal touches, checked with the rights of `ctx` (the agent's person or the decider)."""
    from . import auth
    values = data.model_dump() if hasattr(data, "model_dump") else dict(data)
    if cmd.name in ("document.batch", "document.batch_undo"):  # one proposal for a whole group of documents
        from . import batch
        return batch.target(ctx, cmd.name, values)
    if cmd.name == "document.send_mail":  # several documents: each readable now; the space when they share one
        docs = [_doc(ctx, i, write=False) for i in values.get("ids") or []]
        if not docs:
            raise CommandError("Name the documents to send.", 400, code="no_documents")
        spaces = {d.space_id for d in docs}
        return (spaces.pop() if len(spaces) == 1 else None), (docs[0].id if len(docs) == 1 else None)
    if cmd.name == "document.merge":  # the sources (each to change now), or for an undo the merged document
        if values.get("undo"):
            d = _doc(ctx, values["undo"], deleted=None)
            return d.space_id, d.id
        docs = [_doc(ctx, i) for i in values.get("ids") or []]
        if not docs:
            raise CommandError("Name the documents to merge.", 400, code="no_parts")
        return docs[0].space_id, docs[0].id
    if cmd.name.startswith(("reminder.save",)):
        d = _doc(ctx, values["document_id"], write=False)
        return d.space_id, d.id
    if cmd.name == "reminder.delete":
        from .reminders import Reminder
        r = ctx.session.get(Reminder, values["id"])
        if r is None:
            raise CommandError("Reminder not found.", 404, code="not_found")
        rd = _doc(ctx, r.document_id, deleted=None, write=False)
        return rd.space_id, rd.id
    if cmd.name.startswith("deadline."):  # a found deadline: its document, readable now
        from .deadlines import Deadline
        found = ctx.session.get(Deadline, values.get("id") or "")
        if found is None:
            raise CommandError("Deadline not found.", 404, code="not_found")
        dd = _doc(ctx, found.document_id, write=False)
        return dd.space_id, dd.id
    if cmd.name == "space.letterhead_save":
        auth.require(ctx, values["id"], write=False)
        return values["id"], None
    if cmd.name.startswith(("document.", "reply.")):
        d = _doc(ctx, values["id"], deleted=None)
        if values.get("space_id"):
            auth.require(ctx, values["space_id"], write=True)
        return d.space_id, d.id
    if cmd.name == "space.member":
        sp = ctx.session.get(auth.Space, values["id"])
        if sp is None or not auth.may_share(ctx.session, sp, ctx.user_id):
            raise CommandError("Only the owner, a writing member or an administrator may share this space.", 403, code="forbidden")
        return sp.id, None
    if cmd.name == "space.group":
        sp = ctx.session.get(auth.Space, values["id"])
        if sp is None or not auth.may_share_with_group(ctx.session, sp, ctx.user_id):
            raise CommandError("Only the owner of a personal space, or a writing member or an administrator for an entity, may share "
                               "it with a group.", 403, code="forbidden")
        return sp.id, None
    if cmd.name == "shared_inbox.variant_delete":
        from . import routing
        row = ctx.session.get(routing.RecipientVariant, values["id"])
        scope = routing._variant_scope(ctx)
        if row is None or (scope is not None and row.space_id not in scope):
            raise CommandError("Not found.", 404, code="not_found")
        return row.space_id, None
    if cmd.name.startswith("shared_inbox."):
        d = _doc(ctx, values["id"])
        return d.space_id, d.id
    if cmd.name == "quarantine.release":
        from .quarantine import refuse_release
        q = ctx.session.get(m.Quarantine, values["id"])
        refuse_release(ctx, q)  # an app's file: only the app releases it, not even as a proposal
        return (q.space_id if q else None), None
    owner = {"mailbox.": m.Mailbox}.get(cmd.name.split(".")[0] + ".")
    if cmd.name.startswith("workflow.") or cmd.name.startswith("source.") or owner is not None or cmd.name.startswith("object."):
        from . import objects, sources, workflows
        model = {"workflow": workflows.Workflow, "source": sources.Source, "mailbox": m.Mailbox, "object": objects.Obj}[cmd.name.split(".")[0]]
        obj = ctx.session.get(model, values["id"]) if values.get("id") else None
        space = getattr(obj, "space_id", None) if obj is not None else values.get("space_id")
        if space:
            auth.require(ctx, space, write=True)
        return space, None
    if values.get("space_id"):
        auth.require(ctx, values["space_id"], write=True)
        return values["space_id"], None
    return None, None


def make_proposal(ctx: Context, cmd: Command, data) -> s.ProposalOut:
    """An agent asks for a change: its person's rights are checked now (S2); a person who may decide confirms it later.
    Passwords are never part of a proposal (they would be stored and shown): setting one is for people only."""
    if any(getattr(data, k, None) for k in ("password", "admin_password")):
        raise CommandError("Only a person can set a password, not an agent.", 403, code="people_only")
    space_id, doc_id = _target(ctx, cmd, data)
    p = m.Proposal(command=cmd.name, payload=data.model_dump(mode="json"), actor=f"{ctx.actor} (agent)", user_id=ctx.user_id,
                   space_id=space_id, document_id=doc_id)
    ctx.session.add(p)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "propose", doc_id, {"command": cmd.name, "proposal": p.id})
    ctx.session.commit()
    return _proposal(ctx, p)


def _proposal(ctx: Context, p: m.Proposal) -> s.ProposalOut:
    from . import auth
    title = None
    if p.document_id:
        d = ctx.session.get(m.Document, p.document_id)
        if d is not None and (ctx.user_id is None or d.space_id in auth.readable(ctx.session, ctx.user_id)):
            title = d.title
    group = None
    if p.command in ("document.batch", "document.batch_undo"):
        from . import batch
        group = batch.summary(ctx, p)
    return s.ProposalOut(id=p.id, command=p.command, payload=p.payload, actor=p.actor, status=p.status, created_at=p.created_at,
                         document_id=p.document_id, document_title=title, space_id=p.space_id, batch=group,
                         asks=list(DECIDE_INPUT.get(p.command, ())))


def may_decide(ctx: Context, p: m.Proposal) -> bool:
    """The person whose agent proposed it, or someone who may write in its space (administrators for proposals without
    a space), and only if the command's own rights let that person run it."""
    from . import auth
    from .commands import check
    if ctx.user_id is None:
        return True
    cmd = REGISTRY.get(p.command)
    if cmd is None:
        return False
    try:
        check(Context(ctx.session, ctx.actor, "ui", ctx.user_id), cmd)
    except CommandError:
        return False
    if p.user_id == ctx.user_id:
        return True
    if p.space_id:
        return p.space_id in auth.writable(ctx.session, ctx.user_id)
    return auth.is_admin(ctx.session, ctx.user_id)


@command("proposal.list", "Open proposals from AI agents that I may confirm", input=s.Empty, output=s.ProposalList,
         method="GET", path="/proposals")
def list_proposals(ctx: Context, p: s.Empty) -> s.ProposalList:
    rows = ctx.session.scalars(select(m.Proposal).where(m.Proposal.status == "open").order_by(m.Proposal.created_at))
    return s.ProposalList(items=[_proposal(ctx, x) for x in rows if may_decide(ctx, x)])



# Proposals whose command needs a person's choice when it is accepted: the keys proposal.decide takes in `input`
# (the Tasks page asks for them; without them the command answers 409 with what is to be chosen).
DECIDE_INPUT: dict[str, tuple[str, ...]] = {"document.incomplete_accept": ("choose",), "document.merge": ("choose",)}


@command("proposal.decide", "Confirm or reject a proposal (people only, not available to agents); it runs with my rights",
         input=s.DecideIn, output=s.ProposalOut, method="POST", path="/proposals/{id}/decide", kind="write", people_only=True)
def decide_proposal(ctx: Context, p: s.DecideIn) -> s.ProposalOut:
    prop = ctx.session.get(m.Proposal, p.id)
    if prop is None or prop.status != "open" or not may_decide(ctx, prop):
        raise CommandError("Proposal not found or already decided.", 404, code="not_found")
    result = None
    if p.input:
        allowed = DECIDE_INPUT.get(prop.command, ())
        if not p.accept or set(p.input) - set(allowed):
            raise CommandError(f"This proposal takes no such input (only: {', '.join(allowed) or 'none'}).", 400, code="bad_input")
        prop.payload = {**(prop.payload or {}), **p.input}  # what the person chose is part of what was decided
    if p.accept:
        cmd = REGISTRY[prop.command]
        out = cmd.handler(Context(ctx.session, ctx.actor, "ui", ctx.user_id, ctx.how), cmd.input.model_validate(prop.payload))
        if prop.command in ("document.batch", "document.batch_undo"):  # the batch it ran (to follow or undo it)
            result = {"batch_id": out.id, "status": out.status, "change": out.change, "skip": out.skip}
    prop.status = "done" if p.accept else "rejected"
    prop.decided_at = datetime.now(timezone.utc)
    prop.decided_by = ctx.actor[:120]
    doc_id = prop.document_id or (prop.payload.get("id") if prop.command != "document.batch_undo" else None)
    audit(ctx.session, ctx.actor, "decide", doc_id, {"proposal": prop.id, "accept": p.accept})
    out_p = _proposal(ctx, prop)
    out_p.result = result
    return out_p
