"""Batch editing (Kristian 2026-12-12: „Ja, Stapelbearbeitung so bauen“): many documents at once with one command,
`document.batch` (REST and MCP alike), and a workflow applied to the documents that are already there
(`workflow.apply_existing`).

- Selection: explicit ids, or the filter `document.list` takes (resolved on the server when the batch is asked for, at
  most MAX_DOCS documents, `batch_too_large` above), or a preview: `dry_run` answers what would change, what is skipped
  and why, and keeps the resolved documents under the preview's id; running with `preview_id` changes exactly those
  (documents added since are not touched).
- Every document goes through the single-document command (`document.tag`, `document.update`, `document.move` or
  `shared_inbox.assign` for the shared inbox, `document.reread`, `document.delete`) with the caller's rights, so
  validation and rights are the same as one by one; a document that one of its actions refuses is skipped whole
  (savepoint) and the reason is reported. Retention only moves later here (`retention_shorten` points to
  `document.retention`, which corrects one document with a reason).
- Each change is its own entry in the history, carrying the batch id (auditlog.BATCH), and the batch keeps every
  document's values before and after: `document.batch_undo` puts back what the batch changed on documents that were
  not changed since (a deleted document comes back from the trash); text read again cannot be taken back – the preview
  says so.
- Agents: a batch with an action that is a proposal for one document (deleting, moving) becomes one proposal for the
  whole group; a person confirms it once (Tasks). Undoing a move or a retention change is a proposal too.
- Learning: one batch is one decision. Only the first document per space teaches the tag, type or correspondent it
  set (learned.quiet), a correction is counted once (learned.COUNTED), and a way of writing a recipient learned from
  shared-inbox letters counts once per batch (routing.BATCH_STEPS), so one batch never makes it "sure".
- Performance: CHUNK documents per transaction; more than SYNC_LIMIT run in the background with progress
  (`document.batch_status`), like the import."""
import logging
import threading
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import REGISTRY, CommandError, Context, command
from .db import Base

log = logging.getLogger("docs.batch")

MAX_DOCS = 5000  # documents in one batch
SYNC_LIMIT = 200  # more run in the background (progress: document.batch_status)
CHUNK = 100  # documents per transaction
SHOWN = 500  # documents listed in an answer (counts always cover all)
PREVIEW_HOURS = 2
ACTIONS = ("tag", "doc_type", "correspondent", "object", "move", "retention", "reread", "delete", "field", "suggest_fields")
PROPOSE = {"delete", "move"}  # their single command is a proposal for agents: the whole batch becomes one
NOT_UNDOABLE = {"reread": "text read again and new suggestions cannot be taken back",
                "suggest_fields": "the AI's proposals for custom fields are suggestions only; nothing to take back"}
COMPARED = ("tags", "doc_type", "correspondent", "space_id", "destroy_after", "deleted", "status", "title", "note", "due_date",
            "doc_date", "amount", "fields", "custom")


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Batch(Base):
    """One batch: a preview (kept PREVIEW_HOURS, so the run changes exactly what it showed) or a run with its result."""
    __tablename__ = "batch"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    command: Mapped[str] = mapped_column(String(60))  # document.batch | workflow.apply_existing
    status: Mapped[str] = mapped_column(String(12), default="preview")  # preview | running | done | failed | undoing | undone
    user_id: Mapped[str | None] = mapped_column(String(36), index=True)
    actor: Mapped[str] = mapped_column(String(160))
    via: Mapped[str] = mapped_column(String(10), default="ui")
    actions: Mapped[list] = mapped_column(JSON, default=list)
    ids: Mapped[list] = mapped_column(JSON, default=list)
    total: Mapped[int] = mapped_column(Integer, default=0)
    done: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BatchItem(Base):
    """What a batch did to one document: outcome, and the values before and after (for the undo)."""
    __tablename__ = "batch_item"
    batch_id: Mapped[str] = mapped_column(ForeignKey("batch.id", ondelete="CASCADE"), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    outcome: Mapped[str] = mapped_column(String(10))  # change | same | skip
    reason: Mapped[str | None] = mapped_column(String(40))
    before: Mapped[dict | None] = mapped_column(JSON)
    after: Mapped[dict | None] = mapped_column(JSON)
    undo: Mapped[str | None] = mapped_column(String(20))  # undone | changed_since | no_right | not_found


# --- schemas ------------------------------------------------------------------------------------------------------------

class BatchAction(s.BaseModel):
    type: str = s.Field(description="tag | doc_type | correspondent | object | move | retention | reread | delete | field | "
                                    "suggest_fields (the AI proposes custom field values as suggestions)")
    add: list[str] = s.Field([], description="tag: tag names to add (created as labels if new)")
    remove: list[str] = s.Field([], description="tag: tag names to remove")
    value: str | None = s.Field(None, description="doc_type: the type's code; correspondent: the name (created if new); '' clears")
    object_id: str | None = s.Field(None, description="object: the object whose tag the documents get (only documents of the object's space)")
    space_id: str | None = s.Field(None, description="move: the target space (write access needed); documents of the shared inbox are "
                                                     "assigned to it, which needs a person's or an entity's space")
    destroy_after: date | None = s.Field(None, description="retention: the new destroy date of the paper originals, only later "
                                                           "(earlier or none: document.retention for one document, with a reason)")
    field: str | None = s.Field(None, description="field: the custom field, by id or name (by name: the field of that name in each "
                                                  "document's space; documents of a space without it are skipped, field_other_space)")
    field_value: Any = s.Field(None, description="field: the value as document.set_fields takes it; null clears")


class BatchIn(s.BaseModel):
    ids: list[str] = s.Field([], max_length=MAX_DOCS, description="The documents, by id")
    filter: s.ListIn | None = s.Field(None, description="Or every document document.list shows for this filter, all pages (resolved "
                                                        "now; at most 5000, more: 400 batch_too_large)")
    preview_id: str | None = s.Field(None, description="Or run exactly the documents and actions of this preview (the id a dry run "
                                                       "answered; kept two hours)")
    actions: list[BatchAction] = s.Field([], max_length=10, description="What to do with each document, in this order")
    dry_run: bool = s.Field(False, description="Preview only: how many documents, what changes per action, what is skipped and "
                                               "why; nothing is changed")


class BatchCount(s.BaseModel):
    type: str
    change: int = 0
    same: int = 0
    skip: int = 0


class BatchDoc(s.BaseModel):
    id: str
    title: str | None = s.Field(None, description="Empty for documents the caller cannot read")
    outcome: str = s.Field(description="Run and preview: change | same | skip; undo: undone | changed_since | no_right | same")
    reason: str | None = s.Field(None, description="Why skipped: not_found, no_right, in_trash, retention_shorten, object_other_space, "
                                                   "target_forbidden, bad_recipient, inactive, conditions, erp, no_file, "
                                                   "field_other_space, or the code of the refusal (bad_amount, bad_currency, bad_option …)")
    changes: list[str] = s.Field([], description="What changes, e.g. 'tag+:tax', 'doc_type:invoice', 'move:<space id>'")


class BatchOut(s.BaseModel):
    id: str = s.Field(description="The batch (for document.batch_undo and document.batch_status) or, for a dry run, the preview")
    command: str
    status: str = s.Field(description="preview | running | done | failed | undoing | undone | undo_preview")
    actions: list[dict]
    workflow_id: str | None = None
    total: int = s.Field(description="Documents selected")
    done: int = s.Field(0, description="Documents handled so far (a batch in the background)")
    change: int = 0
    same: int = 0
    skip: int = 0
    reasons: dict[str, int] = s.Field({}, description="Skipped documents per reason")
    per_action: list[BatchCount] = []
    items: list[BatchDoc] = s.Field([], description=f"The documents with their outcome (the first {SHOWN})")
    truncated: bool = False
    not_undoable: list[str] = s.Field([], description="Actions of this batch that the undo cannot take back")
    for_agents: str = s.Field("write", description="write: an agent's run changes the documents; propose: it becomes one proposal for "
                                                   "the whole group, which a person confirms")
    actor: str = ""
    created_at: datetime | None = None
    finished_at: datetime | None = None
    undone_at: datetime | None = None
    undo: dict | None = s.Field(None, description="After an undo: undone, same (nothing to take back), left (changed since, no right) "
                                                  "and the reasons")
    message: str | None = None


class BatchList(s.BaseModel):
    items: list[BatchOut]


class UndoIn(s.BaseModel):
    id: str = s.Field(description="Batch id")
    dry_run: bool = s.Field(False, description="Only say what the undo would put back and what not (changed since, no right)")


class ApplyExistingIn(s.BaseModel):
    id: str = s.Field(description="Workflow id")
    filter: s.ListIn | None = s.Field(None, description="Only documents document.list shows for this filter (and that meet the workflow's "
                                                        "conditions)")
    dry_run: bool = s.Field(False, description="Preview only")
    preview_id: str | None = s.Field(None, description="Run exactly the documents of this preview")


# --- selection and actions -----------------------------------------------------------------------------------------------

def _too_many(n: int) -> CommandError:
    return CommandError(f"A batch takes at most {MAX_DOCS} documents; narrow the filter.", 400, code="batch_too_large", max=MAX_DOCS, total=n)


def _batch(ctx: Context, batch_id: str) -> Batch:
    """A batch of the caller (administrators: every batch); others are not found."""
    from . import auth
    b = ctx.session.get(Batch, batch_id)
    if b is None or (ctx.user_id is not None and b.user_id != ctx.user_id and not auth.is_admin(ctx.session, ctx.user_id)):
        raise CommandError("Batch not found.", 404, code="not_found")
    return b


def _preview_row(ctx: Context, preview_id: str, command_name: str) -> Batch:
    b = ctx.session.get(Batch, preview_id)
    expires = b.expires_at if b is not None else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if b is None or b.status != "preview" or b.command != command_name or b.user_id != ctx.user_id or expires is None or expires < _now():
        raise CommandError("The preview is gone (older than two hours or already run); preview again.", 409, code="preview_gone")
    return b


def _selection(ctx: Context, p: BatchIn) -> tuple[list[str], list[dict], Batch | None]:
    from .documents import matching_ids
    given = [bool(p.ids), p.filter is not None, bool(p.preview_id)]
    if sum(given) != 1:
        raise CommandError("Choose the documents one way: ids, filter or preview_id.", 400, code="no_selection")
    if p.preview_id:
        if p.actions:
            raise CommandError("A preview is run as it was shown: send preview_id without actions.", 400, code="preview_alone")
        row = _preview_row(ctx, p.preview_id, "document.batch")
        return list(row.ids), list(row.actions), row
    actions = [a.model_dump(mode="json", exclude_defaults=True) | {"type": a.type} for a in p.actions]
    if not actions:
        raise CommandError("Name at least one action.", 400, code="no_actions")
    if p.ids:
        ids = list(dict.fromkeys(i for i in p.ids if i))
    else:
        assert p.filter is not None
        ids = matching_ids(ctx, p.filter, MAX_DOCS)
    if len(ids) > MAX_DOCS:
        raise _too_many(len(ids))
    return ids, actions, None


class _Prepared:
    """An action checked once for the whole batch (target space, object, tag names)."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.type: str = raw.get("type", "")
        self.add: list[str] = []
        self.remove: list[str] = []
        self.value: str | None = None
        self.space: Any = None  # auth.Space (move)
        self.obj: Any = None  # objects.Obj (object)
        self.tag_name: str | None = None
        self.when: date | None = None
        self.workflow: Any = None  # workflows.Workflow (workflow.apply_existing)
        self.field: str = ""  # field: id or name
        self.field_value: Any = None


def _names(values) -> list[str]:
    return list(dict.fromkeys(" ".join(str(v).split())[:120] for v in values or [] if str(v).strip()))


def _prepare(ctx: Context, actions: list[dict], allow_workflow: bool = False) -> list[_Prepared]:
    from . import auth
    out = []
    for raw in actions:
        a = _Prepared(raw)
        if a.type == "workflow" and allow_workflow:
            from .workflows import Workflow
            a.workflow = ctx.session.get(Workflow, raw.get("workflow_id"))
            if a.workflow is None:
                raise CommandError("Workflow not found.", 404, code="not_found")
        elif a.type not in ACTIONS:
            raise CommandError(f"Action type: {', '.join(ACTIONS)}.", 400, code="bad_action")
        elif a.type == "suggest_fields":
            from . import ai
            if not ai.ready("chat", ctx.session):
                raise CommandError("No language model is set up for suggestions (Administration › AI).", 409, code="ai_off")
        elif a.type == "tag":
            a.add, a.remove = _names(raw.get("add")), _names(raw.get("remove"))
            if not a.add and not a.remove:
                raise CommandError("tag: name tags to add or remove.", 400, code="bad_action")
        elif a.type in ("doc_type", "correspondent"):
            if raw.get("value") is None:
                raise CommandError(f"{a.type}: value is needed ('' clears).", 400, code="bad_action")
            a.value = " ".join(str(raw["value"]).split())[:200]
        elif a.type == "object":
            from .objects import Obj
            o = ctx.session.get(Obj, raw.get("object_id") or "")
            if o is None:
                raise CommandError("Object not found.", 404, code="not_found")
            auth.require(ctx, o.space_id, write=False)
            t = ctx.session.get(m.Tag, o.tag_id) if o.tag_id else None
            if t is None:
                raise CommandError("The object has no tag.", 409, code="no_tag")
            a.obj, a.tag_name = o, t.name
        elif a.type == "move":
            if not raw.get("space_id"):
                raise CommandError("move: space_id is needed.", 400, code="bad_action")
            # a target the caller may not write is only a recipient for letters of the shared inbox (shared_inbox.assign)
            if not (ctx.user_id is None or raw["space_id"] in auth.writable(ctx.session, ctx.user_id)) and \
                    not auth.sees_shared_inbox(ctx.session, ctx.user_id):
                auth.require(ctx, raw["space_id"], write=True)
            a.space = ctx.session.get(auth.Space, raw["space_id"])
            if a.space is None:
                raise CommandError("Space not found.", 404, code="not_found")
            if a.space.kind == "inbox":
                raise CommandError("Documents are not moved into the shared inbox.", 400, code="inbox_space")
        elif a.type == "field":
            from .fields import _visible_defs
            a.field, a.field_value = str(raw.get("field") or "").strip(), raw.get("field_value")
            if not a.field or not _visible_defs(ctx, a.field):
                raise CommandError("field: no custom field of that id or name in a space you may read.", 404, code="unknown_field")
        elif a.type == "retention":
            if not raw.get("destroy_after"):
                raise CommandError("retention: destroy_after is needed (only later; none or earlier: document.retention).", 400,
                                   code="bad_action")
            a.when = date.fromisoformat(str(raw["destroy_after"]))
        out.append(a)
    return out


class _Rights:
    def __init__(self, ctx: Context):
        from . import auth
        self.all = ctx.user_id is None
        self.read = set(auth.readable(ctx.session, ctx.user_id))
        self.write = set(auth.writable(ctx.session, ctx.user_id))
        self.inbox = set(auth.inbox_ids(ctx.session))

    def reads(self, d: m.Document) -> bool:
        return self.all or d.space_id in self.read

    def writes(self, space_id: str | None) -> bool:
        return self.all or space_id in self.write


def _iso(v) -> str | None:
    return v.isoformat() if v is not None else None


def _wf_value_changes(ctx: Context, a: _Prepared, d: m.Document) -> list[str]:
    from .workflows import _resolve
    have = {t.name.lower() for t in d.tags}
    out = []
    for act in a.workflow.actions or []:
        kind = act.get("type")
        if kind == "add_tags":
            out += [f"tag+:{n}" for n in act.get("tags") or [] if n and n.lower() not in have]
        elif kind == "remove_tags":
            out += [f"tag-:{n}" for n in act.get("tags") or [] if n and n.lower() in have]
        elif kind == "notify" and act.get("task_tag", "todo") and act.get("task_tag", "todo").lower() not in have:
            out.append(f"tag+:{act.get('task_tag', 'todo')}")
        elif kind == "set_field" and act.get("field"):
            field, value = act["field"], _resolve(d, act["field"], act.get("value"))
            if value in (None, "") and act.get("value") == "suggestion":
                continue
            if field.startswith("custom."):
                from . import fields
                f = fields.field_of(ctx.session, d, field[7:])
                try:
                    if f is not None and not fields.same(ctx, d, f, value):
                        out.append(f"{field}:{value}")
                except CommandError:
                    pass  # the step leaves a value its field does not take
                continue
            current = getattr(d, field, None) if not field.startswith("fields.") and field in ("due_date", "doc_date", "amount", "title", "note") \
                else (d.fields or {}).get(field.removeprefix("fields."))
            if str(current if current is not None else "") != str(value if value is not None else ""):
                out.append(f"{field}:{value}")
    return out


def _wf_holds(a: _Prepared, d: m.Document) -> bool:
    """The workflow's conditions and space (and the condition its trigger stands for), without its on/off switch: a
    workflow that is off can still be applied by hand."""
    from .workflows import holds
    wf = a.workflow
    if wf.space_id and wf.space_id != d.space_id:
        return False
    t = wf.trigger or {}
    if t.get("type") == "tagged" and (t.get("tag") or "").lower() not in {x.name.lower() for x in d.tags}:
        return False
    if t.get("type") == "filed" and d.status != "filed":
        return False
    if t.get("type") == "date":
        from .workflows import _value
        when = _value(d, t.get("field", "due_date"))
        if isinstance(when, str):
            try:
                when = date.fromisoformat(when)
            except ValueError:
                return False
        if not isinstance(when, date) or when > date.today() + timedelta(days=int(t.get("days", 0))):
            return False
    return all(holds(d, c) for c in wf.conditions or [])


def _check_action(ctx: Context, a: _Prepared, d: m.Document, rights: _Rights) -> tuple[str, str | None, list[str]]:
    """(change | same | skip, reason, what changes) of one action on one document, without changing anything."""
    if d.deleted_at is not None:
        return ("same", None, []) if a.type == "delete" else ("skip", "in_trash", [])
    if a.type == "tag":
        have = {t.name.lower() for t in d.tags}
        ch = [f"tag+:{n}" for n in a.add if n.lower() not in have] + [f"tag-:{n}" for n in a.remove if n.lower() in have]
        return ("change" if ch else "same", None, ch)
    if a.type == "doc_type":
        cur = d.doc_type.code if d.doc_type else ""
        return ("same", None, []) if cur == (a.value or "") else ("change", None, [f"doc_type:{a.value}"])
    if a.type == "correspondent":
        cur = d.correspondent.name if d.correspondent else ""
        return ("same", None, []) if cur.lower() == (a.value or "").lower() else ("change", None, [f"correspondent:{a.value}"])
    if a.type == "object":
        if d.space_id != a.obj.space_id:
            return "skip", "object_other_space", []
        if (a.tag_name or "").lower() in {t.name.lower() for t in d.tags}:
            return "same", None, []
        return "change", None, [f"tag+:{a.tag_name}"]
    if a.type == "move":
        if d.space_id == a.space.id:
            return "same", None, []
        if d.space_id not in rights.inbox and not rights.writes(a.space.id):
            return "skip", "target_forbidden", []
        if d.space_id in rights.inbox:
            if a.space.kind not in ("personal", "entity"):
                return "skip", "bad_recipient", []
            if a.space.kind == "personal":
                from . import auth
                u = ctx.session.get(auth.User, a.space.owner_id)
                if u is None or not u.active:
                    return "skip", "inactive", []
        return "change", None, [f"move:{a.space.id}"]
    if a.type == "retention":
        kept = d.destroy_after
        if kept == a.when:
            return "same", None, []
        if kept is not None and a.when is not None and a.when < kept:
            return "skip", "retention_shorten", []
        return "change", None, [f"destroy_after:{_iso(a.when)}"]
    if a.type == "reread":
        if not any(f.role == "main" for f in d.files):
            return "skip", "no_file", []
        return "change", None, ["reread"]
    if a.type == "delete":
        return "change", None, ["trash"]
    if a.type == "suggest_fields":
        from . import aifields
        if not aifields.ai_defs(ctx.session, d.space_id):
            return "skip", "no_ai_fields", []
        return "change", None, ["suggest_fields"]
    if a.type == "field":
        from . import fields
        f = fields.field_of(ctx.session, d, a.field)
        if f is None:
            return "skip", "field_other_space", []
        try:
            if fields.same(ctx, d, f, a.field_value):
                return "same", None, []
        except CommandError as exc:
            return "skip", (exc.code or "bad_value")[:40], []
        return "change", None, [f"field:{f.name}={'' if a.field_value is None else a.field_value}"[:200]]
    if a.type == "workflow":
        if d.owner_app != "docs":
            return "skip", "erp", []
        if not _wf_holds(a, d):
            return "skip", "conditions", []
        ch = _wf_value_changes(ctx, a, d)
        return ("change" if ch else "same", None, ch)
    return "skip", "bad_action", []


def _check(ctx: Context, d: m.Document | None, prepared: list[_Prepared], rights: _Rights) -> tuple[str, str | None, list[str], list[str]]:
    """(outcome, reason, changes, outcome per action) of a document: skipped whole when one action refuses it."""
    if d is not None and d.owner_app != "docs":  # another app's document (app link): never changed or deleted by a batch
        from . import applink
        return "skip", "app_owned" if applink.can_read(ctx, d) else "not_found", [], ["skip"] * len(prepared)
    if d is None or not rights.reads(d):
        return "skip", "not_found", [], ["skip"] * len(prepared)
    if not rights.writes(d.space_id):
        return "skip", "no_right", [], ["skip"] * len(prepared)
    per, changes, reason = [], [], None
    for a in prepared:
        o, r, ch = _check_action(ctx, a, d, rights)
        per.append(o)
        changes += ch
        reason = reason or r
    if "skip" in per:
        return "skip", reason, [], per
    return ("change" if "change" in per else "same"), None, changes, per


def _apply(ctx: Context, a: _Prepared, d: m.Document, rights: _Rights) -> None:
    """One action on one document through its single-document command (same rights and checks)."""
    from . import documents as docs
    if a.type == "tag":
        have = {t.name.lower() for t in d.tags}
        add = [n for n in a.add if n.lower() not in have]
        remove = [n for n in a.remove if n.lower() in have]
        if add or remove:
            docs.tag_document(ctx, s.TagChangeIn(id=d.id, add=add, remove=remove))
    elif a.type in ("doc_type", "correspondent"):
        docs.update_document(ctx, s.UpdateIn.model_validate({"id": d.id, a.type: a.value or ""}))
    elif a.type == "object":
        docs.tag_document(ctx, s.TagChangeIn(id=d.id, add=[a.tag_name or ""]))
    elif a.type == "move":
        if d.space_id in rights.inbox:
            from . import routing
            routing.assign(ctx, routing.AssignIn(id=d.id, space_id=a.space.id))
        else:
            docs.move_document(ctx, s.MoveIn(id=d.id, space_id=a.space.id))
    elif a.type == "retention":
        docs.update_document(ctx, s.UpdateIn(id=d.id, destroy_after=a.when))
    elif a.type == "reread":
        docs.reread_document(ctx, s.IdIn(id=d.id))
    elif a.type == "delete":
        docs.delete_document(ctx, s.IdIn(id=d.id))
    elif a.type == "suggest_fields":
        from . import aifields
        aifields.suggest_now(ctx, d)
    elif a.type == "field":
        from . import fields
        f = fields.field_of(ctx.session, d, a.field)
        if f is None:
            raise CommandError("No such field in the document's space.", 400, code="field_other_space")
        fields.set_fields(ctx, fields.SetFieldsIn(id=d.id, values={f.id: a.field_value}))
    elif a.type == "workflow":
        from .workflows import run_actions
        docs._doc(ctx, d.id)  # the caller's write right, as for a button
        run_actions(ctx, a.workflow, d, send=False)  # its history entry "workflow" carries the batch id
    ctx.session.flush()
    ctx.session.refresh(d)


def _snap(session, d: m.Document) -> dict:
    from .fields import snapshot
    tags = dict(session.execute(select(m.DocumentTag.tag_id, m.DocumentTag.source).where(m.DocumentTag.document_id == d.id)).all())
    return {"tags": tags, "doc_type": d.doc_type_id, "correspondent": d.correspondent_id, "space_id": d.space_id,
            "destroy_after": _iso(d.destroy_after), "deleted": d.deleted_at is not None, "status": d.status, "title": d.title, "note": d.note,
            "due_date": _iso(d.due_date), "doc_date": _iso(d.doc_date), "amount": str(d.amount) if d.amount is not None else None,
            "fields": d.fields or {}, "recipient": (d.suggestions or {}).get("_recipient"), "custom": snapshot(session, d)}


def _diff(before: dict, after: dict) -> list[str]:
    return [k for k in COMPARED if before.get(k) != after.get(k)]


def _for_agents(actions: list[dict]) -> str:
    return "propose" if any(a.get("type") in PROPOSE for a in actions) else "write"


def _not_undoable(actions: list[dict]) -> list[str]:
    return [a["type"] for a in actions if a.get("type") in NOT_UNDOABLE]


def _counts(actions: list[dict]) -> dict:
    return {"change": 0, "same": 0, "skip": 0, "reasons": {}, "per_action": [{"type": a.get("type"), "change": 0, "same": 0, "skip": 0} for a in actions]}


def _count(c: dict, outcome: str, reason: str | None, per: list[str]) -> None:
    c[outcome] += 1
    if outcome == "skip" and reason:
        c["reasons"][reason] = c["reasons"].get(reason, 0) + 1
    for slot, o in zip(c["per_action"], per):
        slot[o] += 1


def _out(b: Batch, items: list[BatchDoc] | None = None, status: str | None = None, counts: dict | None = None) -> BatchOut:
    res = counts if counts is not None else (b.result or {})
    wf = next((a.get("workflow_id") for a in b.actions or [] if a.get("type") == "workflow"), None)
    shown = items if items is not None else []
    return BatchOut(id=b.id, command=b.command, status=status or b.status, actions=list(b.actions or []), workflow_id=wf, total=b.total,
                    done=b.done if status is None else b.total, change=int(res.get("change") or 0), same=int(res.get("same") or 0),
                    skip=int(res.get("skip") or 0), reasons=dict(res.get("reasons") or {}),
                    per_action=[BatchCount(**x) for x in res.get("per_action") or []], items=shown, truncated=b.total > len(shown) if items is not None else False,
                    not_undoable=_not_undoable(b.actions or []), for_agents=_for_agents(b.actions or []), actor=b.actor, created_at=b.created_at,
                    finished_at=b.finished_at, undone_at=b.undone_at, undo=(b.result or {}).get("undo"), message=res.get("message"))


def _load(session, ids: list[str]) -> dict[str, m.Document]:
    return {d.id: d for d in session.scalars(select(m.Document).where(m.Document.id.in_(ids or [""])))}


def _chunks(ids: list[str], n: int = CHUNK):
    for i in range(0, len(ids), n):
        yield i, ids[i:i + n]


# --- preview, run, undo ---------------------------------------------------------------------------------------------------

def _preview(ctx: Context, name: str, ids: list[str], actions: list[dict], prepared: list[_Prepared]) -> BatchOut:
    rights = _Rights(ctx)
    c = _counts(actions)
    items: list[BatchDoc] = []
    for _, chunk in _chunks(ids, 500):
        docs = _load(ctx.session, chunk)
        for doc_id in chunk:
            d = docs.get(doc_id)
            outcome, reason, changes, per = _check(ctx, d, prepared, rights)
            _count(c, outcome, reason, per)
            if len(items) < SHOWN:
                items.append(BatchDoc(id=doc_id, title=d.title if d is not None and rights.reads(d) else None, outcome=outcome, reason=reason,
                                      changes=changes))
    ctx.session.execute(delete(Batch).where(Batch.status == "preview", Batch.expires_at < _now()))
    b = Batch(command=name, status="preview", user_id=ctx.user_id, actor=ctx.actor[:160], via=ctx.via, actions=actions, ids=ids,
              total=len(ids), done=0, result=c, expires_at=_now() + timedelta(hours=PREVIEW_HOURS))
    ctx.session.add(b)
    ctx.session.flush()
    return _out(b, items, counts=c)


def _start(ctx: Context, name: str, ids: list[str], actions: list[dict], row: Batch | None) -> BatchOut:
    """Run a batch: here up to SYNC_LIMIT documents, else in the background (the answer says `running`)."""
    b = row or Batch(command=name, user_id=ctx.user_id)
    b.status, b.actor, b.via, b.actions, b.ids, b.total, b.done = "running", ctx.actor[:160], ctx.via, actions, ids, len(ids), 0
    b.result, b.expires_at, b.created_at = _counts(actions), None, _now()
    ctx.session.add(b)
    ctx.session.flush()
    if len(ids) <= SYNC_LIMIT:
        items = _run(ctx, b)
        return _out(b, items)
    ctx.session.commit()
    _background(ctx, b.id)
    return _out(b, [])


def _background(ctx: Context, batch_id: str, undo: bool = False) -> None:
    keep: dict[str, Any] = dict(actor=ctx.actor, via=ctx.via, user_id=ctx.user_id, how=ctx.how, lang=ctx.lang, locale=ctx.locale)

    def work():
        from . import db
        session = db.SessionLocal()
        try:
            b = session.get(Batch, batch_id)
            if b is not None:
                (_undo(Context(session=session, **keep), b, dry=False) if undo else _run(Context(session=session, **keep), b))
        except Exception as exc:  # noqa: BLE001
            log.warning("batch %s failed: %s", batch_id, exc)
            session.rollback()
            b = session.get(Batch, batch_id)
            if b is not None:  # a failed undo leaves what it put back; the rest can be undone again
                b.status, b.finished_at = ("done", b.finished_at) if undo else ("failed", _now())
                b.result = {**(b.result or {}), "message": str(exc)[:500]}
                session.commit()
        finally:
            session.close()
    threading.Thread(target=work, name="docs-batch", daemon=True).start()


def _run(ctx: Context, b: Batch) -> list[BatchDoc]:
    from . import auditlog, learned, routing, search, workflows
    from .auditlog import audit
    prepared = _prepare(ctx, list(b.actions or []), allow_workflow=b.command == "workflow.apply_existing")
    from .documents import ANSWER
    marks = (auditlog.BATCH.set({"id": b.id}), learned.COUNTED.set(set()), search.DEFER.set({}))
    mark_answer = ANSWER.set(False)
    steps: dict = {}
    mark_steps = routing.BATCH_STEPS.set(steps)
    ctx.session.info["granted"] = {}
    taught: set[tuple[str | None, str]] = set()
    items: list[BatchDoc] = []
    c = _counts(list(b.actions or []))
    try:
        rights = _Rights(ctx)
        for start, chunk in _chunks(list(b.ids or [])):
            docs = _load(ctx.session, chunk)
            quiet: dict[tuple[str | None, str], list[str]] = {}
            for n, doc_id in enumerate(chunk, start):
                d = docs.get(doc_id)
                outcome, reason, changes, per = _check(ctx, d, prepared, rights)
                item = BatchItem(batch_id=b.id, document_id=doc_id, position=n, outcome=outcome, reason=reason)
                if outcome == "change" and d is not None:
                    before = _snap(ctx.session, d)
                    known = set(steps)
                    try:
                        with ctx.session.begin_nested():
                            workflows.track(ctx.session)  # "changed" workflows follow, without messages (as below)
                            for a in prepared:
                                _apply(ctx, a, d, rights)
                            workflows.fire_changed(ctx, send=False)
                            ctx.session.flush()
                            ctx.session.refresh(d)
                    except CommandError as exc:
                        item.outcome, item.reason = "skip", (exc.code or "refused")[:40]
                        per = ["skip"] * len(prepared)
                        ctx.session.refresh(d)
                    except Exception as exc:  # noqa: BLE001  (a file that cannot be read again, …): this document only
                        log.warning("batch %s, document %s: %s", b.id, doc_id, exc)
                        item.outcome, item.reason = "skip", "error"
                        per = ["skip"] * len(prepared)
                        ctx.session.refresh(d)
                    else:
                        after = _snap(ctx.session, d)
                        item.before = before
                        item.after = {**after, "steps": [[v, sp, steps[(v, sp)]] for (v, sp) in steps if (v, sp) not in known]}
                        for key in _taught_keys(before, after):  # a batch is one decision: its first document per space teaches
                            if (d.space_id, key) in taught:
                                quiet.setdefault((d.space_id, key), []).append(d.id)
                            else:
                                taught.add((d.space_id, key))
                _count(c, item.outcome, item.reason, per)
                ctx.session.add(item)
                if len(items) < SHOWN:
                    items.append(BatchDoc(id=doc_id, title=d.title if d is not None and rights.reads(d) else None, outcome=item.outcome,
                                          reason=item.reason, changes=changes if item.outcome == "change" else []))
            for (space_id, key), doc_ids in quiet.items():
                learned.hush(ctx.session, space_id, key, doc_ids)
            search.flush(ctx.session)
            b.done = min(b.total, start + len(chunk))
            b.result = dict(c, per_action=[dict(x) for x in c["per_action"]], reasons=dict(c["reasons"]))
            ctx.session.commit()
        b.status, b.finished_at = "done", _now()
        b.result = dict(c, per_action=[dict(x) for x in c["per_action"]], reasons=dict(c["reasons"]))
        audit(ctx.session, ctx.actor, "batch", None, {"command": b.command, "actions": b.actions, "documents": b.total, "changed": c["change"],
                                                     "skipped": c["skip"]})
        ctx.session.commit()
    finally:
        workflows.stop(ctx.session)
        auditlog.BATCH.reset(marks[0])
        learned.COUNTED.reset(marks[1])
        search.DEFER.reset(marks[2])
        ANSWER.reset(mark_answer)
        routing.BATCH_STEPS.reset(mark_steps)
        ctx.session.info.pop("granted", None)
    return items


def _taught_keys(before: dict, after: dict) -> list[str]:
    keys = [f"tag:{t}" for t in after.get("tags") or {} if t not in (before.get("tags") or {})]
    for k in ("doc_type", "correspondent"):
        if after.get(k) and after.get(k) != before.get(k):
            keys.append(f"{k}:{after[k]}")
    return keys


def _undo_kind(b: Batch, items: list[BatchItem]) -> str:
    """propose when the undo moves documents back or changes a destroy date (a correction): for agents a proposal."""
    for it in items:
        if it.before and it.after and {"space_id", "destroy_after"} & set(_diff(it.before, it.after)):
            return "propose"
    return "write"


def _undo(ctx: Context, b: Batch, dry: bool) -> BatchOut:
    from . import auditlog, learned, search, workflows
    workflows.stop(ctx.session)  # putting values back is no change "changed" workflows react to
    rights = _Rights(ctx)
    rows = list(ctx.session.scalars(select(BatchItem).where(BatchItem.batch_id == b.id).order_by(BatchItem.position)))
    c: dict[str, Any] = {"change": 0, "same": 0, "skip": 0, "reasons": {}, "per_action": []}
    items: list[BatchDoc] = []
    marks = (auditlog.BATCH.set({"id": b.id, "undo": True}), learned.COUNTED.set("off"), search.DEFER.set({}))
    try:
        loud: dict[tuple[str | None, str], list[str]] = {}
        for start in range(0, len(rows), 200):
            part = rows[start:start + 200]
            docs = _load(ctx.session, [r.document_id for r in part])
            for it in part:
                d = docs.get(it.document_id)
                outcome = _undo_one(ctx, b, it, d, rights, dry, loud)
                bucket = "change" if outcome == "undone" else "same" if outcome == "same" else "skip"
                c[bucket] += 1
                if bucket == "skip":
                    c["reasons"][outcome] = c["reasons"].get(outcome, 0) + 1
                if len(items) < SHOWN:
                    items.append(BatchDoc(id=it.document_id, title=d.title if d is not None and rights.reads(d) else None, outcome=outcome,
                                          reason=None if outcome in ("undone", "same") else outcome))
            if not dry:
                for (space_id, key), doc_ids in loud.items():
                    learned.unhush(ctx.session, space_id, key, doc_ids, force=True)
                loud.clear()
                search.flush(ctx.session)
                ctx.session.commit()
        if dry:
            out = _out(b, items, status="undo_preview", counts=c)
            out.for_agents = _undo_kind(b, rows)
            return out
        b.status, b.undone_at = "undone", _now()
        b.result = {**(b.result or {}), "undo": {"undone": c["change"], "same": c["same"], "left": c["skip"], "reasons": dict(c["reasons"])}}
        from .auditlog import audit
        audit(ctx.session, ctx.actor, "batch_undo", None, {"command": b.command, "undone": c["change"], "left": c["skip"]})
        ctx.session.commit()
    finally:
        auditlog.BATCH.reset(marks[0])
        learned.COUNTED.reset(marks[1])
        search.DEFER.reset(marks[2])
    out = _out(b, items, counts=c)
    out.for_agents = _undo_kind(b, rows)
    return out


def _undo_one(ctx: Context, b: Batch, it: BatchItem, d: m.Document | None, rights: _Rights, dry: bool, loud: dict) -> str:
    """undone | same (nothing to take back) | changed_since | no_right | not_found. `loud` collects the documents that
    no longer carry an entry the batch had set quietly (learned.quiet), cleared once per chunk."""
    from . import objects, routing, search
    from .auditlog import audit
    from .masterdata import forget_pool
    if it.outcome != "change" or not it.before or not it.after or it.undo == "undone":
        return "same"
    keys = _diff(it.before, it.after)
    if not keys:
        return "same"
    # a letter this person assigned from the shared inbox may go back there although its recipient's space is closed
    # to them: it only returns to where they saw it, and only while nobody changed it since
    back_to_inbox = "space_id" in keys and it.before["space_id"] in rights.inbox and rights.writes(it.before["space_id"])
    if d is None or not (rights.reads(d) or back_to_inbox):
        return "not_found"
    now = _snap(ctx.session, d)
    if any(now.get(k) != it.after.get(k) for k in keys):
        it.undo = "changed_since" if not dry else it.undo
        return "changed_since"
    if not (rights.writes(d.space_id) or back_to_inbox) or ("space_id" in keys and not rights.writes(it.before["space_id"])):
        return "no_right"
    if dry:
        return "undone"
    before, after = it.before, it.after
    if "tags" in keys:
        old, new = before.get("tags") or {}, after.get("tags") or {}
        gone = [t for t in new if t not in old]
        back = [t for t in old if t not in new]
        names = {t.id: t.name for t in ctx.session.scalars(select(m.Tag).where(m.Tag.id.in_(gone + back or [""])))}
        if gone:
            ctx.session.execute(delete(m.DocumentTag).where(m.DocumentTag.document_id == d.id, m.DocumentTag.tag_id.in_(gone)))
        for t in back:
            if t in names:
                ctx.session.add(m.DocumentTag(document_id=d.id, tag_id=t, source=old[t] or "user"))
        ctx.session.flush()
        ctx.session.expire(d, ["tags"])
        for t in gone:
            loud.setdefault((d.space_id, f"tag:{t}"), []).append(d.id)
        from . import mail
        mail.push_tags(ctx.session, d, [names[t] for t in back if t in names], [names[t] for t in gone if t in names])
        audit(ctx.session, ctx.actor, "tag", d.id, {"add": [names[t] for t in back if t in names], "remove": [names[t] for t in gone if t in names]})
    plain = [k for k in ("doc_type", "correspondent", "status", "title", "note", "due_date", "doc_date", "amount", "fields") if k in keys]
    if plain:
        for k in plain:
            v = before.get(k)
            if k == "doc_type":
                loud.setdefault((d.space_id, f"doc_type:{after.get(k)}"), []).append(d.id)
                d.doc_type_id = v
            elif k == "correspondent":
                loud.setdefault((d.space_id, f"correspondent:{after.get(k)}"), []).append(d.id)
                d.correspondent_id = v
            elif k in ("due_date", "doc_date"):
                setattr(d, k, date.fromisoformat(v) if v else None)
            elif k == "amount":
                d.amount = float(v) if v is not None else None
            else:
                setattr(d, k, v)
        forget_pool(d.space_id)
        audit(ctx.session, ctx.actor, "update", d.id, {"changes": {k: str(before.get(k)) for k in plain}, "before": {k: str(after.get(k)) for k in plain}})
    if "custom" in keys:
        from .fields import restore
        restore(ctx.session, d, before.get("custom") or {})
        audit(ctx.session, ctx.actor, "fields", d.id, {"undo": b.id})
    if "destroy_after" in keys:  # back to the earlier date: a correction, recorded as one
        d.destroy_after = date.fromisoformat(before["destroy_after"]) if before.get("destroy_after") else None
        audit(ctx.session, ctx.actor, "retention", d.id, {"before": after.get("destroy_after"), "after": before.get("destroy_after"),
                                                         "reason": f"Undo of batch {b.id}"})
    if "space_id" in keys:
        to = before["space_id"]
        d.space_id = to
        if to in rights.inbox:  # back into the shared inbox: as it was before the assignment
            sug = dict(d.suggestions or {})
            if before.get("recipient") is not None:
                sug["_recipient"] = before["recipient"]
            d.suggestions = sug
        for v, sp, delta in after.get("steps") or []:  # the way of writing this batch learned from this letter
            row = ctx.session.scalars(select(routing.RecipientVariant).where(routing.RecipientVariant.variant == v,
                                                                              routing.RecipientVariant.space_id == sp)).first()
            if row is not None:
                row.count = (row.count or 0) - int(delta)
                if row.count == 0:
                    ctx.session.delete(row)
        ctx.session.flush()
        objects.sync_document(ctx.session, d)
        audit(ctx.session, ctx.actor, "move", d.id, {"from": after.get("space_id"), "to": to})
    if "deleted" in keys and not before.get("deleted"):
        d.deleted_at = None
        audit(ctx.session, ctx.actor, "restore", d.id)
    ctx.session.flush()
    if "tags" in keys:
        objects.sync_document(ctx.session, d)
    search.index(ctx.session, d)
    it.undo = "undone"
    return "undone"


def recover(session) -> None:
    """At the start: a batch the last run of Docs left in the background stops where it was (its done documents stay
    and can be undone); an undo left halfway can be run again."""
    for b in session.scalars(select(Batch).where(Batch.status.in_(("running", "undoing")))):
        b.result = {**(b.result or {}), "message": "Stopped by a restart of Docs."}
        b.status, b.finished_at = ("failed", _now()) if b.status == "running" else ("done", b.finished_at)
    session.commit()


# --- commands ------------------------------------------------------------------------------------------------------------

def target(ctx: Context, name: str, values: dict) -> tuple[str | None, None]:
    """The space a batch proposal touches: the one space of all its documents, else none (then the person whose agent
    proposed it, or an administrator, decides)."""
    if name == "document.batch_undo":
        b = _batch(ctx, values["id"])
        ids = list(b.ids or [])
    else:
        ids = list(values.get("ids") or [])
    spaces = set(ctx.session.scalars(select(m.Document.space_id).where(m.Document.id.in_(ids or [""])).distinct()))
    return (spaces.pop() if len(spaces) == 1 else None), None


def summary(ctx: Context, p: m.Proposal) -> dict:
    """For the Tasks page: how many documents, what is done, the titles the deciding person may read (the first 50)."""
    from . import auth
    values = p.payload or {}
    if p.command == "document.batch_undo":
        b = ctx.session.get(Batch, values.get("id"))
        ids, actions = (list(b.ids or []), list(b.actions or [])) if b is not None else ([], [])
    else:
        ids, actions = list(values.get("ids") or []), list(values.get("actions") or [])
    mine = set(auth.readable(ctx.session, ctx.user_id)) if ctx.user_id else None
    titles = [d.title for d in ctx.session.scalars(select(m.Document).where(m.Document.id.in_(ids[:200] or [""])))
              if mine is None or d.space_id in mine][:50]
    return {"count": len(ids), "actions": actions, "titles": titles, "undo": p.command == "document.batch_undo"}


@command("document.batch", "Change many documents at once: tags, type, correspondent, object, move, retention (only later), read "
         "again, delete, set a custom field – by ids, by a document.list filter or by a preview; dry_run first shows what changes and what is skipped "
         "and why. Every change goes through the single-document command with the caller's rights; agents: a batch that deletes "
         "or moves becomes one proposal for the whole group", input=BatchIn, output=BatchOut, method="POST", path="/documents/batch",
         kind="write")
def batch_cmd(ctx: Context, p: BatchIn) -> BatchOut | s.ProposalOut:
    ids, actions, row = _selection(ctx, p)
    prepared = _prepare(ctx, actions)
    if p.dry_run:
        return _preview(ctx, "document.batch", ids, actions, prepared)
    if ctx.via == "mcp" and _for_agents(actions) == "propose":
        from . import proposals
        return proposals.make_proposal(ctx, REGISTRY["document.batch"], BatchIn(ids=ids, actions=[BatchAction(**a) for a in actions]))
    return _start(ctx, "document.batch", ids, actions, row)


@command("document.batch_status", "One batch of mine (administrators: any) with its progress and result per document",
         input=s.IdIn, output=BatchOut, method="GET", path="/batches/{id}")
def batch_status(ctx: Context, p: s.IdIn) -> BatchOut:
    b = _batch(ctx, p.id)
    rights = _Rights(ctx)
    rows = list(ctx.session.scalars(select(BatchItem).where(BatchItem.batch_id == b.id).order_by(BatchItem.position).limit(SHOWN)))
    docs = _load(ctx.session, [r.document_id for r in rows])
    items = [BatchDoc(id=r.document_id, title=docs[r.document_id].title if r.document_id in docs and rights.reads(docs[r.document_id]) else None,
                      outcome=r.outcome, reason=r.reason) for r in rows]
    return _out(b, items)


@command("document.batch_list", "My recent batches (administrators: everybody's), newest first, without previews", input=s.Empty,
         output=BatchList, method="GET", path="/batches")
def batch_list(ctx: Context, p: s.Empty) -> BatchList:
    from . import auth
    q = select(Batch).where(Batch.status != "preview").order_by(Batch.created_at.desc()).limit(50)
    if ctx.user_id is not None and not auth.is_admin(ctx.session, ctx.user_id):
        q = q.where(Batch.user_id == ctx.user_id)
    return BatchList(items=[_out(b) for b in ctx.session.scalars(q)])


@command("document.batch_undo", "Undo a batch: puts back the values before it on every document not changed since (deleted ones "
         "come back from the trash); text read again stays. dry_run says what would be put back. Agents: an undo that moves "
         "documents back or changes a destroy date becomes a proposal", input=UndoIn, output=BatchOut, method="POST",
         path="/batches/{id}/undo", kind="write")
def batch_undo(ctx: Context, p: UndoIn) -> BatchOut | s.ProposalOut:
    b = _batch(ctx, p.id)
    if b.status == "undone":
        raise CommandError("This batch was undone already.", 409, code="already_undone")
    if b.status not in ("done", "failed"):
        raise CommandError("Only a finished batch can be undone (once).", 409, code="not_finished")
    if p.dry_run:
        return _undo(ctx, b, dry=True)
    if ctx.via == "mcp":
        rows = list(ctx.session.scalars(select(BatchItem).where(BatchItem.batch_id == b.id)))
        if _undo_kind(b, rows) == "propose":
            from . import proposals
            return proposals.make_proposal(ctx, REGISTRY["document.batch_undo"], UndoIn(id=b.id))
    if b.total > SYNC_LIMIT:  # in the background like the run; document.batch_status says when it is undone
        b.status = "undoing"
        ctx.session.commit()
        _background(ctx, b.id, undo=True)
        return _out(b, [])
    return _undo(ctx, b, dry=False)


def _workflow_ids(ctx: Context, a: _Prepared, among: s.ListIn | None = None) -> list[str]:
    """The documents a workflow's conditions (and its trigger's condition) hold for, of the spaces the caller may read;
    `among`: only those a document.list filter shows."""
    from . import auth
    q = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.owner_app == "docs")
    if among is not None:
        from .documents import matching_ids
        found = matching_ids(ctx, among.model_copy(update={"trash": False}), 50000)
        q = q.where(m.Document.id.in_(found or [""]))
    if a.workflow.space_id:
        q = q.where(m.Document.space_id == a.workflow.space_id)
    if ctx.user_id is not None:
        q = q.where(m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    out = []
    for d in ctx.session.scalars(q.order_by(m.Document.created_at.desc(), m.Document.id).execution_options(yield_per=500)):
        if _wf_holds(a, d):
            out.append(d.id)
            if len(out) > MAX_DOCS:
                raise _too_many(len(out))
    return out


@command("workflow.apply_existing", "Apply a workflow to the documents already there that meet its conditions (the same preview, "
         "run and undo as document.batch); notify steps only set their task tag, nobody gets a message per old document",
         input=ApplyExistingIn, output=BatchOut, method="POST", path="/workflows/{id}/apply", kind="write")
def apply_existing(ctx: Context, p: ApplyExistingIn) -> BatchOut:
    from . import auth
    from .workflows import Workflow
    wf = ctx.session.get(Workflow, p.id)
    if wf is None or (ctx.user_id is not None and wf.space_id and wf.space_id not in auth.readable(ctx.session, ctx.user_id)):
        raise CommandError("Workflow not found.", 404, code="not_found")
    actions = [{"type": "workflow", "workflow_id": wf.id}]
    row = None
    if p.preview_id:
        row = _preview_row(ctx, p.preview_id, "workflow.apply_existing")
        if list(row.actions or []) != actions:
            raise CommandError("The preview is of another workflow.", 409, code="preview_gone")
        ids = list(row.ids)
    prepared = _prepare(ctx, actions, allow_workflow=True)
    if row is None:
        ids = _workflow_ids(ctx, prepared[0], p.filter)
    if p.dry_run:
        return _preview(ctx, "workflow.apply_existing", ids, actions, prepared)
    return _start(ctx, "workflow.apply_existing", ids, actions, row)
