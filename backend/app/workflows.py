"""Workflow toolbox (Kristian 2026-12-11: "nicht genau den Ablauf, sondern den Werkzeugkasten dafür").

A workflow = trigger + conditions + actions, stored as data and edited by people:

- trigger: `added` (new document), `filed`, `tagged` (a given tag was set), `changed` (one of the chosen values of a
  document changed: tags, type, correspondent, a date, the amount, an own field … – not every save, see `track`), `date`
  (a date field is N days away or past;
  checked once a day from `hour`), `schedule` (a rhythm: daily, weekly on a weekday, monthly on a day, at `hour`; the
  actions see all matching documents at once, e.g. one reminder "5 documents unprocessed"), `button` (a person presses it
  on a matching document, in the UI, by MCP or by a link in a reminder)
- conditions (all must hold): field + operator + value; fields: doc_type, tag, correspondent, amount, text, space_id,
  source, mailbox (the name of the mailbox it came from), status, due_date, any own field `fields.<name>`, a typed custom field `custom.<name>` (fields.py; money compares
  its amount); operators: is, is_not, has, has_not, contains, gt, lt, set, unset
- actions: add_tags, remove_tags, set_field (value: a literal, `today`, `today+N`, `suggestion`; `custom.<name>` sets a
  typed custom field, checked against its type), notify (a task tag plus a
  message to the channels of the people in its "to" field (reminders.py: a person, the people of a space, a group;
  default the creator of the workflow; workflows without a creator: the people who may write in the document's space)
  over mail, push, Telegram, WhatsApp, ntfy, webhook, see notify.py; with links to the button workflows that match the
  document), log, todo (a task or note in OpenTodo with the acting person's connection, else the author's; todos.py)

Documents owned by an ERP are skipped: the ERP runs its own processes. "Invoice to pay" ships as a template of three
workflows (recognise, remind, paid button) that people change, switch off or delete.
"""
import os
import re
import smtplib
import uuid
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from typing import TYPE_CHECKING, Any, Callable

from sqlalchemy import JSON, Boolean, Integer, String, event, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from . import models as m
from . import schemas as s

if TYPE_CHECKING:
    from .notify import Note
from .commands import CommandError, Context, command
from .db import Base

TRIGGERS = ("added", "filed", "tagged", "changed", "date", "schedule", "button")
# What the trigger "changed" can watch: these values of a document, its tags (any change), and own fields `fields.<name>`
# (`fields` alone: any own field).
CHANGE_FIELDS = ("tag", "doc_type", "correspondent", "title", "doc_date", "amount", "currency", "due_date", "asn", "note", "status",
                 "space_id", "paper_location", "destroy_after", "fields")
_COLUMNS = {"doc_type_id": "doc_type", "correspondent_id": "correspondent", **{c: c for c in CHANGE_FIELDS if c not in ("tag", "doc_type", "correspondent", "fields")}}
RHYTHMS = ("daily", "weekly", "monthly")
OPS = ("is", "is_not", "has", "has_not", "contains", "gt", "lt", "set", "unset")
ACTIONS = ("add_tags", "remove_tags", "set_field", "notify", "log", "todo")
LINK_DAYS = 30


class Workflow(Base):
    __tablename__ = "workflow"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    trigger: Mapped[dict] = mapped_column(JSON, default=dict)  # {"type": ..., "tag": ..., "field": ..., "days": ...}
    conditions: Mapped[list] = mapped_column(JSON, default=list)  # [{"field", "op", "value"}]
    actions: Mapped[list] = mapped_column(JSON, default=list)  # [{"type", ...}]
    space_id: Mapped[str | None] = mapped_column(String(36))  # None = all spaces
    created_by: Mapped[str | None] = mapped_column(String(36))  # who made it: notify steps without "to" remind this person


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


# --- conditions ---------------------------------------------------------------------------------------------

def _value(d: m.Document, field: str):
    if field == "doc_type":
        return d.doc_type.code if d.doc_type else None
    if field == "correspondent":
        return d.correspondent.name if d.correspondent else None
    if field == "tag":
        return [t.name for t in d.tags]
    if field == "text":
        return f"{d.title}\n{d.text or ''}"
    if field == "mailbox":  # the name of the mailbox it came from (mail.py, m365_mail.py); None for other ways in
        from sqlalchemy.orm import object_session
        session = object_session(d)
        return session.scalar(select(m.Mailbox.name).join(m.MailRef, m.MailRef.mailbox_id == m.Mailbox.id)
                              .where(m.MailRef.document_id == d.id)) if session is not None else None
    if field.startswith("fields."):
        return (d.fields or {}).get(field[7:])
    if field.startswith("custom."):  # a typed custom field of the document's space (fields.py), by name or id
        from sqlalchemy.orm import object_session
        from .fields import value_of
        session = object_session(d)
        return value_of(session, d, field[7:]) if session is not None else None
    v = getattr(d, field, None)
    return float(v) if field == "amount" and v is not None else v


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def holds(d: m.Document, cond: dict) -> bool:
    v, op, want = _value(d, cond.get("field", "")), cond.get("op", "is"), cond.get("value")
    from .fields import Money
    if isinstance(v, Money) and op not in ("set", "unset"):  # amounts are never compared across currencies
        from .money import code
        cur = code(cond.get("currency") or (want.get("currency") if isinstance(want, dict) else None) or v.default, default=None)
        if cur != v.currency:
            return op == "is_not"  # another currency: not this amount, and never greater or less
        v, want = v.amount, want.get("amount") if isinstance(want, dict) else want
    elif cond.get("field") == "amount" and cond.get("currency") and op not in ("set", "unset"):
        from .money import code
        if d.currency != code(cond.get("currency"), default=None):
            return op == "is_not"
    if op == "set":
        return v not in (None, "", [])
    if op == "unset":
        return v in (None, "", [])
    if op in ("has", "has_not"):
        found = isinstance(v, list) and str(want).lower() in [str(x).lower() for x in v]
        return found if op == "has" else not found
    if op == "contains":
        return v is not None and str(want).lower() in str(v).lower()
    if op in ("gt", "lt"):
        a, b = (_num(v), _num(want)) if not isinstance(v, date) else (v, date.fromisoformat(str(want)))
        return a is not None and b is not None and (a > b if op == "gt" else a < b)
    same = str(v).lower() == str(want).lower() if v is not None else want in (None, "")
    return same if op == "is" else not same


def matches(wf: Workflow, d: m.Document) -> bool:
    return wf.enabled and d.owner_app == "docs" and (not wf.space_id or wf.space_id == d.space_id) and all(holds(d, c) for c in wf.conditions or [])


# --- actions ------------------------------------------------------------------------------------------------------

def _resolve(d: m.Document, field: str, value):
    if value == "today":
        return date.today().isoformat()
    if isinstance(value, str) and (mm := re.fullmatch(r"today([+-]\d+)", value)):
        return (date.today() + timedelta(days=int(mm.group(1)))).isoformat()
    if value == "suggestion":
        sug = (d.suggestions or {}).get(field.removeprefix("fields."))
        return sug.get("value") if isinstance(sug, dict) else None
    return value


def run_actions(ctx: Context, wf: Workflow, d: m.Document, send: bool = True) -> list[str]:
    """The workflow's actions on one document. `send=False` (applied to existing documents, workflow.apply_existing):
    a notify step only sets its task tag; nobody gets a message for each old document."""
    from .auditlog import audit
    notes: list[str] = []
    if ctx.session.info.get(_TRACK) is not None:  # at most once per document per command, whatever started it
        ctx.session.info.setdefault(_RAN, set()).add((wf.id, d.id))
    before = ctx.session.info.get(_RUNNING)
    ctx.session.info[_RUNNING] = wf.id  # what these actions change is this workflow's own change (trigger "changed")
    try:
        _actions(ctx, wf, d, send, notes)
        ctx.session.flush()
        if any(a.get("type") == "set_field" for a in wf.actions or []):  # title, note, own or custom fields: searched words
            from . import search
            search.index(ctx.session, d)
    finally:
        if before is None:
            ctx.session.info.pop(_RUNNING, None)
        else:
            ctx.session.info[_RUNNING] = before
    audit(ctx.session, ctx.actor, "workflow", d.id, {"workflow": wf.name, "notes": [n for n in notes if n]})
    return notes


def _actions(ctx: Context, wf: Workflow, d: m.Document, send: bool, notes: list[str]) -> None:
    from .documents import tag_document
    for a in wf.actions or []:
        kind = a.get("type")
        if kind in ("add_tags", "remove_tags") and a.get("tags"):
            names = [t for t in a["tags"] if t]
            tag_document(ctx, s.TagChangeIn(id=d.id, add=names if kind == "add_tags" else [], remove=names if kind == "remove_tags" else [], source="rule"))
            ctx.session.refresh(d)
        elif kind == "set_field" and a.get("field"):
            field, value = a["field"], _resolve(d, a["field"], a.get("value"))
            if value in (None, "") and a.get("value") == "suggestion":
                continue
            if field in ("due_date", "doc_date"):
                setattr(d, field, date.fromisoformat(str(value)) if value else None)
            elif field == "amount":
                from .money import amount_or_none
                v = amount_or_none(value if not isinstance(value, str) else value.replace(",", "."))
                d.amount = float(v) if v is not None else None
            elif field in ("title", "note"):
                setattr(d, field, value)
            elif field.startswith("custom."):  # a typed custom field: checked like a person's value; one that does not fit is left
                notes.append(set_custom(ctx, d, field[7:], value))
            else:
                d.fields = {**(d.fields or {}), field.removeprefix("fields."): value}
        elif kind == "notify" and not send:
            if a.get("task_tag", "todo"):
                tag_document(ctx, s.TagChangeIn(id=d.id, add=[a.get("task_tag", "todo")], source="rule"))
                ctx.session.refresh(d)
            notes.append("task only (applied to existing documents)")
        elif kind == "notify":
            notes.append(notify(ctx, wf, d, a))
        elif kind == "log":
            notes.append(str(a.get("text", "")))
        elif kind == "todo" and send:  # a task in OpenTodo (todos.py); not for every old document (apply_existing)
            from .todos import workflow_action
            notes.append(workflow_action(ctx, wf, d, a))


# --- trigger "changed" -----------------------------------------------------------------------------------------------
# While a person's (or an agent's) write command runs (commands.run) and for each document of a batch (batch.py), the
# session records which watched values of which existing documents really changed (`before_flush`: the attribute
# history, tag rows added or removed; setting a value to what it was is no change). At the end, before the commit,
# `fire_changed` runs the enabled "changed" workflows whose watched values are among them. Loop protection: a change a
# workflow's own actions made never triggers that workflow again, each workflow runs at most once per document per
# command (whatever started it: a button, "tagged", "added", workflow.apply_existing), and changes of changes are followed
# for at most ROUNDS rounds. New documents are left to `added`. Internal
# jobs (mailboxes, imports, restores) do not record anything.
ROUNDS = 3
_TRACK, _RUNNING, _NEW, _RAN = "wf_changes", "wf_running", "wf_new_docs", "wf_ran"


def track(session) -> None:
    """Start recording changes in this session (from now until fire_changed or stop)."""
    session.info[_TRACK] = {}
    session.info[_NEW] = set()
    session.info[_RAN] = set()


def stop(session) -> None:
    for k in (_TRACK, _RUNNING, _NEW, _RAN):
        session.info.pop(k, None)


def _mark(changes: dict, doc_id: str, field: str, origin: str | None) -> None:
    changes.setdefault(doc_id, {}).setdefault(field, set()).add(origin)


@event.listens_for(Session, "before_flush")
def _record(session, flush_context, instances) -> None:
    changes = session.info.get(_TRACK)
    if changes is None:
        return
    from sqlalchemy import inspect as sa_inspect
    origin = session.info.get(_RUNNING)
    new = session.info.setdefault(_NEW, set())
    for obj in session.new:
        if isinstance(obj, m.Document):
            new.add(obj.id)
    for obj in list(session.new) + list(session.deleted):
        if isinstance(obj, m.DocumentTag) and obj.document_id not in new:
            _mark(changes, obj.document_id, "tag", origin)
    for obj in session.dirty:
        if not isinstance(obj, m.Document) or obj.id in new:
            continue
        st = sa_inspect(obj)
        for attr, name in _COLUMNS.items():
            if st.attrs[attr].history.has_changes():
                _mark(changes, obj.id, name, origin)
        if st.attrs["tags"].history.has_changes():
            _mark(changes, obj.id, "tag", origin)
        h = st.attrs["fields"].history
        if h.has_changes():
            before = (h.deleted[0] if h.deleted else None) or {}
            after = (h.added[0] if h.added else None) or {}
            for key in set(before) | set(after):
                if not str(key).startswith("_") and before.get(key) != after.get(key):  # _wf_… bookkeeping is no change
                    _mark(changes, obj.id, f"fields.{key}", origin)
    _record_custom(session, changes, new, origin)


def _record_custom(session, changes: dict, new: set, origin: str | None) -> None:
    """Custom field values (fields.py, their own table) set, changed or cleared: `custom.<field name>`."""
    from sqlalchemy import inspect as sa_inspect
    from .fields import FieldDef, FieldValue
    cols = ("v_text", "v_num", "v_date", "v_bool", "currency")
    touched = [v for v in list(session.new) + list(session.deleted) if isinstance(v, FieldValue)]
    touched += [v for v in session.dirty if isinstance(v, FieldValue) and any(sa_inspect(v).attrs[c].history.has_changes() for c in cols)]
    with session.no_autoflush:
        for v in touched:
            if v.document_id in new:
                continue
            f = session.get(FieldDef, v.field_id)
            if f is not None:
                _mark(changes, v.document_id, f"custom.{f.name.lower()}", origin)


def _watched(wf: "Workflow", field: str) -> bool:
    watch = set((wf.trigger or {}).get("fields") or [])
    return field in watch or (field.startswith("fields.") and "fields" in watch) or \
        (field.startswith("custom.") and field in {w.lower() for w in watch if w.startswith("custom.")})


def fire_changed(ctx: Context, send: bool = True) -> int:
    """Run the "changed" workflows for what this session recorded (see above); returns how many runs. `send=False`
    (a batch, workflow.apply_existing): notify steps only set their task tag."""
    session = ctx.session
    if session.info.get(_TRACK) is None:
        return 0
    session.flush()
    flows = [wf for wf in session.scalars(select(Workflow).where(Workflow.enabled.is_(True)).order_by(Workflow.position))
             if (wf.trigger or {}).get("type") == "changed" and (wf.trigger or {}).get("fields")]
    ran: set[tuple[str, str]] = session.info.setdefault(_RAN, set())  # also the runs of other triggers in this command
    before = len(ran)
    for _ in range(ROUNDS):
        pending, session.info[_TRACK] = session.info[_TRACK], {}
        if not pending or not flows:
            break
        for doc_id, fields in pending.items():
            d = session.get(m.Document, doc_id)
            if d is None or d.deleted_at is not None:
                continue
            for wf in flows:
                if (wf.id, doc_id) in ran or not any(_watched(wf, f) and (origins - {wf.id}) for f, origins in fields.items()):
                    continue
                if not matches(wf, d):
                    continue
                run_actions(Context(session, "workflow", "ui", lang=ctx.lang, locale=ctx.locale), wf, d, send=send)
    session.info[_TRACK] = {}
    return len(ran) - before


def set_custom(ctx: Context, d: m.Document, key: str, value) -> str:
    """A workflow step sets a custom field (`custom.<name>`): the field of the document's space; a value its type does
    not take, or a space without that field, leaves the document as it was (noted in the history)."""
    from . import fields
    f = fields.field_of(ctx.session, d, key)
    if f is None:
        return f"no field {key} in this space"
    try:
        fields.store(ctx, d, f, value)
    except CommandError as exc:
        return f"{key}: {exc}"
    return ""


def fire(ctx: Context, trigger: str, d: m.Document, tag: str | None = None, only_space: bool = False) -> None:
    """Run every enabled workflow with this trigger whose conditions hold (called by the core). `only_space`: only the
    workflows of the document's space (a document assigned from the shared inbox already met the others)."""
    for wf in ctx.session.scalars(select(Workflow).where(Workflow.enabled.is_(True)).order_by(Workflow.position)):
        if only_space and wf.space_id != d.space_id:
            continue
        t = wf.trigger or {}
        if t.get("type") != trigger or (trigger == "tagged" and t.get("tag", "").lower() != (tag or "").lower()):
            continue
        if matches(wf, d):
            run_actions(ctx, wf, d)


def _due_schedule(t: dict, now: datetime) -> bool:
    if now.hour < int(t.get("hour", 8)):
        return False
    every = t.get("every", "daily")
    if every == "weekly":
        return now.isoweekday() == int(t.get("weekday", 1))  # 1 = Monday
    if every == "monthly":
        return now.day == min(int(t.get("day", 1)), 28)
    return True


def _last(session, key: str, value: str | None = None) -> str | None:
    row = session.get(m.Setting, key)
    if value is None:
        return (row.value or {}).get("v") if row else None
    if row is None:
        session.add(m.Setting(key=key, value={"v": value}))
    else:
        row.value = {"v": value}
    return value


DATE_COLUMNS = {"due_date": m.Document.due_date, "doc_date": m.Document.doc_date, "destroy_after": m.Document.destroy_after}


def daily(session, now: datetime | None = None) -> int:
    """Called every minute by the job loop; each workflow runs at most once a day (P2). Date triggers: from `hour`,
    the documents whose date is due (found by SQL for date columns), each once a day. Schedule triggers: once per
    rhythm slot over all matching documents. A failing workflow does not stop the others."""
    import logging
    now = now or datetime.now()
    today = now.date()
    ctx = Context(session, "workflow", "ui")
    n = 0
    for wf in list(session.scalars(select(Workflow).where(Workflow.enabled.is_(True)))):
        t = wf.trigger or {}
        if t.get("type") not in ("schedule", "date"):
            continue
        key = f"wf_last:{wf.id}"
        if _last(session, key) == today.isoformat():
            continue
        if t.get("type") == "schedule" and not _due_schedule(t, now):
            continue
        if t.get("type") == "date" and now.hour < int(t.get("hour", 8)):
            continue
        try:
            n += _run_schedule(session, wf) if t.get("type") == "schedule" else _run_date(session, ctx, wf, t, today)
            _last(session, key, today.isoformat())
            session.commit()
        except Exception as exc:  # noqa: BLE001
            session.rollback()
            logging.getLogger("docs.workflows").warning("workflow %s: %s", wf.name, exc)
    return n


def _candidates(session, wf: Workflow):
    q = select(m.Document).where(m.Document.deleted_at.is_(None), m.Document.owner_app == "docs")
    if wf.space_id:
        q = q.where(m.Document.space_id == wf.space_id)
    return q


def _run_schedule(session, wf: Workflow) -> int:
    docs = [d for d in session.scalars(_candidates(session, wf)) if matches(wf, d)]
    if not docs:
        return 0
    from .auditlog import audit
    audit(session, "workflow", "workflow", None, {"workflow": wf.name, "documents": len(docs), "notes": digest(session, wf, docs)})
    return 1


def _run_date(session, ctx: Context, wf: Workflow, t: dict, today: date) -> int:
    field, days = t.get("field", "due_date"), int(t.get("days", 0))
    q = _candidates(session, wf)
    col = DATE_COLUMNS.get(field)
    if col is not None:  # only due documents leave the database
        q = q.where(col.is_not(None), col <= today + timedelta(days=days))
    n = 0
    for d in session.scalars(q):
        when = _value(d, field)
        if isinstance(when, str):
            try:
                when = date.fromisoformat(when)
            except ValueError:
                continue
        key = f"_wf_{wf.id[:8]}"
        if not isinstance(when, date) or when > today + timedelta(days=days) or (d.fields or {}).get(key) == today.isoformat():
            continue
        if matches(wf, d):
            run_actions(ctx, wf, d)
            d.fields = {**(d.fields or {}), key: today.isoformat()}
            n += 1
    return n


# --- notify: task and mail with button links -----------------------------------------------------------------------

def buttons_for(session, d: m.Document) -> list[Workflow]:
    return [wf for wf in session.scalars(select(Workflow).where(Workflow.enabled.is_(True)).order_by(Workflow.position))
            if (wf.trigger or {}).get("type") == "button" and matches(wf, d)]


def _note(session, wf: Workflow, a: dict, docs: list[m.Document]) -> "Callable[[str], Note]":
    """The message of a notify step, made for each recipient's language (names and messages of the shipped workflows
    are translated; what a person wrote stays as written)."""
    from . import notify
    base = notify.base_url()
    one = docs[0] if len(docs) == 1 else None
    buttons = [(b.name, f"{base}/act/{action_token(one.id, b.id)}") for b in buttons_for(session, one)] if one else []

    def make(lang: str) -> "Note":
        lines = []
        for d in docs[:20]:
            amount = f", {notify.fmt_amount(float(d.amount), d.currency, lang)}" if d.amount is not None else ""
            due = ", " + notify.text("due", lang, notify.fmt_date(d.due_date, lang)) if d.due_date else ""
            lines.append(f"- {d.title}{amount}{due}")
        if len(docs) > 20:
            lines.append(notify.text("more", lang, len(docs) - 20))
        if a.get("message"):
            lines.insert(0, notify.shipped(a["message"], lang))
        return notify.Note(subject=a.get("subject") or notify.shipped(wf.name, lang), lines=lines, count=len(docs),
                           buttons=[(notify.shipped(label, lang), link) for label, link in buttons],
                           url=f"{base}/documents/{one.id}" if one else f"{base}/{a.get('open', 'stack')}", lang=lang)
    return make


def notify(ctx: Context, wf: Workflow, d: m.Document, a: dict) -> str:
    from . import notify as nt
    from .documents import tag_document
    if a.get("task_tag", "todo"):
        tag_document(ctx, s.TagChangeIn(id=d.id, add=[a.get("task_tag", "todo")], source="rule"))
    out = nt.send(ctx.session, _people(ctx.session, wf, a, d), _note(ctx.session, wf, a, [d]), a.get("channels") or None)
    return "; ".join(out) or "task only"


def _people(session, wf: Workflow, a: dict, d: m.Document) -> list[str]:
    """Whom a notify step tells about one document: its "to" targets, expanded now, each person once and only people
    who may read the document. Steps from before the field on workflows nobody created: the space's writers as before."""
    from . import notify as nt
    from .reminders import resolve
    if not a.get("to") and not wf.created_by:
        return nt.recipients(session, d.space_id)
    return resolve(session, a.get("to"), wf.created_by, d.space_id)


def digest(session, wf: Workflow, docs: list[m.Document]) -> list[str]:
    """Schedule trigger: one message per person (per notify step) over all matching documents they are told about."""
    from . import notify as nt
    out = []
    for a in wf.actions or []:
        if a.get("type") != "notify":
            continue
        per: dict[str, list[m.Document]] = {}
        for d in docs:
            for uid in _people(session, wf, a, d):
                per.setdefault(uid, []).append(d)
        for uid, mine in per.items():
            out += nt.send(session, [uid], _note(session, wf, a, mine), a.get("channels") or None)
    return out


def send_mail(to: str, subject: str, text: str) -> None:
    msg = EmailMessage()
    msg["From"] = _env("DOCS_SMTP_FROM") or to
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    with smtplib.SMTP(_env("DOCS_SMTP_HOST"), int(_env("DOCS_SMTP_PORT", "587")), timeout=30) as smtp:
        if _env("DOCS_SMTP_STARTTLS", "1") == "1":
            smtp.starttls()
        if _env("DOCS_SMTP_USER"):
            smtp.login(_env("DOCS_SMTP_USER"), _env("DOCS_SMTP_PASSWORD"))
        smtp.send_message(msg)


def action_token(doc_id: str, workflow_id: str, days: int = LINK_DAYS) -> str:
    from .tokens import sign
    return sign("action", doc_id, workflow_id, seconds=days * 86400)


def read_token(token: str) -> tuple[str, str] | None:
    from .tokens import verify
    parts = verify("action", token, 2)
    return (parts[0], parts[1]) if parts else None


# --- template ------------------------------------------------------------------------------------------------------

TEMPLATE: list[dict[str, Any]] = [
    {"name": "Rechnung erkennen", "trigger": {"type": "filed"},
     "conditions": [{"field": "doc_type", "op": "is", "value": "invoice"}, {"field": "amount", "op": "set"},
                    {"field": "tag", "op": "has_not", "value": "paid"}, {"field": "tag", "op": "has_not", "value": "unpaid"}],
     "actions": [{"type": "add_tags", "tags": ["unpaid", "todo"]}, {"type": "set_field", "field": "due_date", "value": "suggestion"}]},
    {"name": "Erinnern vor Fälligkeit", "trigger": {"type": "date", "field": "due_date", "days": 3},
     "conditions": [{"field": "tag", "op": "has", "value": "unpaid"}],
     "actions": [{"type": "notify", "task_tag": "todo", "message": "Diese Rechnung ist bald fällig oder überfällig."}]},
    {"name": "Unbearbeitete Dokumente", "enabled": False, "trigger": {"type": "schedule", "every": "weekly", "weekday": 1, "hour": 8},
     "conditions": [{"field": "status", "op": "is", "value": "inbox"}],
     "actions": [{"type": "notify", "message": "Diese Dokumente liegen noch auf dem Stapel.", "open": "stack"}]},
    {"name": "Papier vernichten", "enabled": False, "trigger": {"type": "date", "field": "destroy_after", "days": 0, "hour": 8},
     "conditions": [{"field": "asn", "op": "set"}],
     "actions": [{"type": "notify", "task_tag": "todo", "message": "Das Papier-Original darf vernichtet werden (Ablageort und ASN in Docs)."}]},
    {"name": "Bezahlt", "trigger": {"type": "button"},
     "conditions": [{"field": "tag", "op": "has", "value": "unpaid"}],
     "actions": [{"type": "remove_tags", "tags": ["unpaid", "todo"]}, {"type": "add_tags", "tags": ["paid"]},
                 {"type": "set_field", "field": "fields.paid_on", "value": "today"}]},
]


def seed(session) -> None:
    """Templates come once each: a template the person deleted stays deleted; new ones in later versions appear."""
    row = session.get(m.Setting, "workflow_templates")
    done = set((row.value or {}).get("names", [])) if row is not None else set()
    if row is None and session.scalar(select(Workflow.id).limit(1)) is not None:
        done = {w.name for w in session.scalars(select(Workflow))}  # installations from before this bookkeeping
    added = False
    for i, w in enumerate(TEMPLATE):
        if w["name"] not in done:
            session.add(Workflow(position=i, **{"enabled": True, **w}))
            done.add(w["name"])
            added = True
    if row is None:
        session.add(m.Setting(key="workflow_templates", value={"names": sorted(done)}))
    elif added:
        row.value = {"names": sorted(done)}
    session.commit()


# --- commands -----------------------------------------------------------------------------------------------------

class WorkflowIn(s.BaseModel):
    id: str | None = None
    name: str
    enabled: bool = True
    position: int = 0
    trigger: dict = s.Field(description='{"type": "added|filed|tagged|changed|date|schedule|button", "tag": "for tagged", "fields": ["tag", "doc_type", "correspondent", "amount", "fields.x", "custom.<custom field name>", ...] for changed (the values whose change starts it), "field": "due_date", "days": 3, "hour": 8, "every": "daily|weekly|monthly", "weekday": 1, "day": 1}')
    conditions: list[dict] = s.Field([], description='[{"field": "doc_type|tag|correspondent|amount|text|space_id|source|status|due_date|fields.x|custom.<field name>", "op": "is|is_not|has|has_not|contains|gt|lt|set|unset", "value": ..., "currency": "for amount and money fields: amounts are only compared within one currency (money field default: its own)"}]')
    actions: list[dict] = s.Field([], description='[{"type": "add_tags|remove_tags", "tags": [...]}, {"type": "set_field", "field": "due_date|doc_date|amount|title|note|fields.x|custom.<field name>", "value": "literal|today|today+N|suggestion"}, {"type": "notify", "task_tag": "todo", "channels": ["mail", "push", "telegram", "whatsapp", "ntfy", "webhook"] (empty: all of the person), "message": "...", "to": [{"type": "person", "id"}, {"type": "space", "id", "who": "read|write"}, {"type": "doc_space", "who": "read|write"}, {"type": "group", "id"}] (empty: the creator of the workflow)}, {"type": "log", "text": "..."}, {"type": "todo", "kind": "task|note", "title": "... (empty: from the document)", "days": "due in N days (empty: the document due date)"} (a task in the OpenTodo of the acting person, else of the workflow author)]')
    space_id: str | None = None


class WorkflowOut(WorkflowIn):
    id: str
    created_by: str | None = None


class WorkflowList(s.BaseModel):
    items: list[WorkflowOut]


class ButtonIn(s.BaseModel):
    id: str = s.Field(description="Document id")
    workflow_id: str


class ButtonList(s.BaseModel):
    items: list[dict]


def _out(w: Workflow) -> WorkflowOut:
    return WorkflowOut(id=w.id, name=w.name, enabled=w.enabled, position=w.position, trigger=w.trigger or {}, conditions=w.conditions or [],
                       actions=w.actions or [], space_id=w.space_id, created_by=w.created_by)


def _check(p: WorkflowIn) -> None:
    if (p.trigger or {}).get("type") not in TRIGGERS:
        raise CommandError(f"trigger.type: {', '.join(TRIGGERS)}")
    if p.trigger["type"] == "schedule" and p.trigger.get("every", "daily") not in RHYTHMS:
        raise CommandError(f"trigger.every: {', '.join(RHYTHMS)}")
    if p.trigger["type"] == "changed":
        watch = p.trigger.get("fields")
        if not isinstance(watch, list) or not watch or any(not isinstance(f, str) or not (
                f in CHANGE_FIELDS or (f.startswith("fields.") and len(f) > 7) or (f.startswith("custom.") and len(f) > 7)) for f in watch):
            raise CommandError(f"trigger.fields: one or more of {', '.join(CHANGE_FIELDS)}, fields.<name> or custom.<custom field name>",
                               code="bad_trigger")
    for c in p.conditions:
        if c.get("op") not in OPS:
            raise CommandError(f"condition op: {', '.join(OPS)}")
    for a in p.actions:
        if a.get("type") not in ACTIONS:
            raise CommandError(f"action type: {', '.join(ACTIONS)}")


@command("workflow.list", "Workflows (trigger, conditions, actions)", input=s.Empty, output=WorkflowList, method="GET", path="/workflows")
def list_workflows(ctx: Context, p: s.Empty) -> WorkflowList:
    from . import auth
    mine = set(auth.readable(ctx.session, ctx.user_id)) if ctx.user_id else None
    return WorkflowList(items=[_out(w) for w in ctx.session.scalars(select(Workflow).order_by(Workflow.position, Workflow.name))
                               if mine is None or not w.space_id or w.space_id in mine])


def _may_edit(ctx: Context, space_id: str | None) -> None:
    """A workflow of one space: who may write there; a workflow for all spaces is shared: administrators when several
    people use Docs (S10)."""
    from . import auth
    if ctx.user_id is None:
        return
    if space_id:
        auth.require(ctx, space_id, write=True)
    elif not auth.is_admin(ctx.session, ctx.user_id) and auth.several_people(ctx.session):
        raise CommandError("Workflows for all spaces are changed by an administrator.", 403, code="admin_required")


@command("workflow.save", "Create or change a workflow (agents: proposal only)", input=WorkflowIn, output=WorkflowOut,
         method="POST", path="/workflows", kind="propose")
def save_workflow(ctx: Context, p: WorkflowIn) -> WorkflowOut:
    from .auditlog import audit
    _check(p)
    w = ctx.session.get(Workflow, p.id) if p.id else Workflow()
    if w is None:
        raise CommandError("Workflow not found.", 404)
    if p.id:
        _may_edit(ctx, w.space_id)
    _may_edit(ctx, p.space_id)
    from .reminders import check_targets, normalize
    for a in p.actions:
        if a.get("type") == "notify" and "to" in a:
            a["to"] = normalize(a.get("to"))
            check_targets(ctx, a["to"], p.space_id)
    for k in ("name", "enabled", "position", "trigger", "conditions", "actions", "space_id"):
        setattr(w, k, getattr(p, k))
    if not p.id:
        from . import auth
        w.created_by = ctx.user_id or auth.seed(ctx.session).id
    ctx.session.add(w)
    ctx.session.flush()
    audit(ctx.session, ctx.actor, "workflow_save", None, {"name": w.name, "enabled": w.enabled})
    return _out(w)


@command("workflow.delete", "Delete a workflow", input=s.IdIn, output=s.Ok, method="DELETE", path="/workflows/{id}", kind="propose")
def delete_workflow(ctx: Context, p: s.IdIn) -> s.Ok:
    w = ctx.session.get(Workflow, p.id)
    if w is None:
        raise CommandError("Workflow not found.", 404)
    _may_edit(ctx, w.space_id)
    from .auditlog import audit
    ctx.session.delete(w)
    audit(ctx.session, ctx.actor, "workflow_delete", None, {"name": w.name})
    return s.Ok()


@command("document.buttons", "Button workflows that apply to a document (e.g. Paid)", input=s.IdIn, output=ButtonList,
         method="GET", path="/documents/{id}/buttons")
def document_buttons(ctx: Context, p: s.IdIn) -> ButtonList:
    from .documents import _doc
    d = _doc(ctx, p.id, write=False)
    return ButtonList(items=[{"id": w.id, "name": w.name} for w in buttons_for(ctx.session, d)])


@command("document.press", "Press a button workflow on a document", input=ButtonIn, output=s.DocumentDetail,
         method="POST", path="/documents/{id}/press", kind="write")
def press(ctx: Context, p: ButtonIn) -> s.DocumentDetail:
    from .documents import _doc, detail
    d = _doc(ctx, p.id)
    w = ctx.session.get(Workflow, p.workflow_id)
    if w is None or (w.trigger or {}).get("type") != "button" or not matches(w, d):
        raise CommandError("This button does not apply to the document.", 409)
    run_actions(ctx, w, d)
    return detail(d)
