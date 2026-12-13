"""Reminders on a document and the "To" field of reminders and workflow notifications (Kristian 2026-12-11: "Alles
umsetzen bitte, auch die späteren Punkte"; idea "Erinnerungen für Entitäten: Feld „An“").

A reminder (or a workflow's notify step) is addressed to a list of targets:

- `{"type": "person", "id": <user id>}`
- `{"type": "space", "id": <space id>, "who": "read" | "write"}`: everyone who may read the space, or only its writers
- `{"type": "group", "id": <group id>}`: the members of an access group
- `{"type": "doc_space", "who": "read" | "write"}`: the people of the document's own space (workflows over many spaces)

Empty means the person who created it. Workflows from before the field (and the templates, which nobody created) keep
going to the people who may write in the document's space. Targets are expanded when the reminder is sent, so a
membership change counts (removed from a group the day before: no reminder); each person is told once over their own
channels, and only people who may read the document are told about it.
"""
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

TYPES = ("person", "space", "group", "doc_space")
MAX_TARGETS = 20


class Reminder(Base):
    __tablename__ = "reminder"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[str | None] = mapped_column(String(36))
    day: Mapped[date] = mapped_column(Date, index=True)
    hour: Mapped[int] = mapped_column(Integer, default=8)
    message: Mapped[str | None] = mapped_column(Text)
    recipients: Mapped[list] = mapped_column(JSON, default=list)  # the "To" targets, see the module text
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict | None] = mapped_column(JSON)  # who was told, channel notes


# --- targets ----------------------------------------------------------------------------------------------------

def normalize(targets: list | None) -> list[dict]:
    """Checked, de-duplicated targets in a fixed shape. Raises CommandError for unknown types."""
    out: list[dict] = []
    for t in targets or []:
        if not isinstance(t, dict) or t.get("type") not in TYPES:
            raise CommandError(f"to: each target is one of {', '.join(TYPES)}.", code="bad_target")
        x: dict = {"type": t["type"]}
        if t["type"] != "doc_space":
            if not t.get("id"):
                raise CommandError("to: the target needs an id.", code="bad_target")
            x["id"] = str(t["id"])
        if t["type"] in ("space", "doc_space"):
            who = t.get("who") or "write"
            if who not in ("read", "write"):
                raise CommandError("to: who is read (everyone who may read) or write (only writers).", code="bad_target")
            x["who"] = who
        if x not in out:
            out.append(x)
    if len(out) > MAX_TARGETS:
        raise CommandError(f"to: at most {MAX_TARGETS} targets.", code="bad_target")
    return out


def space_people(session, space_id: str | None, write: bool) -> list[str]:
    """Active people of a space: only the writers, or everyone who may read it (owner, members, group members,
    viewers of the shared inbox)."""
    from . import auth
    if write:
        return auth.writers(session, space_id)
    sp = session.get(auth.Space, space_id) if space_id else None
    if sp is None or sp.kind == "app":  # no person has rights on an app's space (apps.py)
        return []
    ids = {sp.owner_id} if sp.owner_id else set()
    ids |= set(session.scalars(select(auth.Membership.user_id).where(auth.Membership.space_id == sp.id)))
    ids |= set(session.scalars(select(auth.GroupMember.user_id).join(auth.GroupAccess, auth.GroupAccess.group_id == auth.GroupMember.group_id)
                               .where(auth.GroupAccess.space_id == sp.id)))
    if sp.kind == "inbox":
        everyone = auth.inbox_visibility(session) == "all"
        ids |= {u.id for u in session.scalars(select(auth.User).where(auth.User.active.is_(True))) if everyone or u.is_admin}
    return sorted(session.scalars(select(auth.User.id).where(auth.User.active.is_(True), auth.User.id.in_(ids or {""}))))


def group_people(session, group_id: str) -> list[str]:
    from . import auth
    return sorted(session.scalars(select(auth.User.id).join(auth.GroupMember, auth.GroupMember.user_id == auth.User.id)
                                  .where(auth.GroupMember.group_id == group_id, auth.User.active.is_(True))))


def resolve(session, targets: list | None, creator: str | None, space_id: str | None) -> list[str]:
    """The people to tell now: targets expanded at this moment (memberships as they are today), each person once, only
    active people who may read `space_id` (the document's space). Empty targets: the creator; without a creator (older
    workflows, templates): the writers of the document's space."""
    from . import auth
    targets = list(targets or []) or ([{"type": "person", "id": creator}] if creator else [{"type": "doc_space", "who": "write"}])
    ids: set[str] = set()
    for t in targets:
        kind = t.get("type")
        if kind == "person":
            ids.add(str(t.get("id")))
        elif kind == "space":
            ids |= set(space_people(session, t.get("id"), t.get("who", "write") == "write"))
        elif kind == "doc_space":
            ids |= set(space_people(session, space_id, t.get("who", "write") == "write"))
        elif kind == "group":
            ids |= set(group_people(session, str(t.get("id"))))
    active = set(session.scalars(select(auth.User.id).where(auth.User.active.is_(True), auth.User.id.in_(ids or {""}))))
    if space_id is not None:
        active = {u for u in active if space_id in auth.readable(session, u)}
    return sorted(active)


def check_targets(ctx: Context, targets: list[dict], space_id: str | None) -> None:
    """Who may be addressed when a reminder or workflow is saved: a person who may read the document's space (when
    there is one); a space the asking person may read; a group the asking person is in (administrators: any)."""
    from . import auth
    for t in targets:
        if t["type"] == "person":
            u = ctx.session.get(auth.User, t["id"])
            if u is None or not u.active:
                raise CommandError("Person not found.", 404, code="not_found")
            if space_id and space_id not in auth.readable(ctx.session, u.id):
                raise CommandError(f"{u.name} may not read this space.", 400, code="remind_cannot_read", name=u.name)
        elif t["type"] == "space":
            if ctx.session.get(auth.Space, t["id"]) is None:
                raise CommandError("Space not found.", 404, code="not_found")
            if ctx.user_id is not None and t["id"] not in auth.readable(ctx.session, ctx.user_id):
                raise CommandError("Space not found.", 404, code="not_found")
        elif t["type"] == "group":
            if ctx.session.get(auth.Group, t["id"]) is None:
                raise CommandError("Group not found.", 404, code="not_found")
            if ctx.user_id is not None and not auth.is_admin(ctx.session, ctx.user_id) \
                    and ctx.session.get(auth.GroupMember, (t["id"], ctx.user_id)) is None:
                raise CommandError("Only members of a group (or administrators) remind it.", 403, code="remind_group")


def labels(session, targets: list | None, creator: str | None) -> list[str]:
    """Short names of the targets for lists ("Anna Schmidt", "Firma: everyone who may read", "Team")."""
    from . import auth
    out = []
    for t in targets or ([{"type": "person", "id": creator}] if creator else [{"type": "doc_space", "who": "write"}]):
        if t.get("type") == "person":
            u = session.get(auth.User, t.get("id"))
            out.append(u.name if u else "?")
        elif t.get("type") == "space":
            sp = session.get(auth.Space, t.get("id"))
            out.append(f"{sp.name if sp else '?'} ({t.get('who', 'write')})")
        elif t.get("type") == "group":
            g = session.get(auth.Group, t.get("id"))
            out.append(g.name if g else "?")
        elif t.get("type") == "doc_space":
            out.append(f"* ({t.get('who', 'write')})")
    return out


# --- sending ------------------------------------------------------------------------------------------------------

def note_for(r: Reminder, d: m.Document):
    """The reminder in each recipient's own language (the person's message and the title stay as written)."""
    from . import notify

    def make(lang: str) -> "notify.Note":
        due = notify.text("due", lang, notify.fmt_date(d.due_date, lang)) if d.due_date else ""
        return notify.Note(subject=notify.text("reminder", lang), lines=[x for x in [r.message or "", d.title, due] if x],
                           url=f"{notify.base_url()}/documents/{d.id}", lang=lang)
    return make


def due(session, now: datetime | None = None) -> int:
    """Called every minute by the job loop: reminders whose day has come (from their hour). Each is recorded as sent and
    committed before it is sent, so a failure never sends it twice; recipients are worked out now."""
    from . import notify
    from .auditlog import audit
    now = now or datetime.now()
    today = now.date()
    n = 0
    rows = list(session.scalars(select(Reminder).where(Reminder.sent_at.is_(None), Reminder.day <= today).order_by(Reminder.day)))
    for r in rows:
        if r.day == today and now.hour < (r.hour if r.hour is not None else 8):
            continue
        r.sent_at = datetime.now(timezone.utc)
        session.commit()
        d = session.get(m.Document, r.document_id)
        if d is None or d.deleted_at is not None:
            r.result = {"people": [], "notes": ["document in the trash"]}
            session.commit()
            continue
        people = resolve(session, r.recipients, r.created_by, d.space_id)
        notes = notify.send(session, people, note_for(r, d)) if people else []
        r.result = {"people": people, "notes": notes}
        audit(session, "reminder", "reminder", d.id, {"reminder": r.id, "people": len(people), "notes": notes})
        session.commit()
        n += 1
    return n


# --- commands -----------------------------------------------------------------------------------------------------

class ReminderIn(s.BaseModel):
    id: str | None = None
    document_id: str
    day: date
    hour: int = s.Field(8, ge=0, le=23)
    message: str = ""
    to: list[dict] = s.Field([], description='Who is reminded: [{"type": "person", "id"}, {"type": "space", "id", "who": "read|write"}, '
                                             '{"type": "group", "id"}]; empty: the person who sets it')


class ReminderOut(s.BaseModel):
    id: str
    document_id: str
    document_title: str
    day: date
    hour: int
    message: str
    to: list[dict]
    to_labels: list[str]
    created_by: str | None = None
    created_by_name: str | None = None
    sent_at: datetime | None = None
    told: int | None = s.Field(None, description="How many people were told (after sending)")


class ReminderList(s.BaseModel):
    items: list[ReminderOut]


class ReminderListIn(s.BaseModel):
    document_id: str | None = s.Field(None, description="Only the reminders of this document")
    open: bool = s.Field(False, description="Only reminders not sent yet")


class TargetsIn(s.BaseModel):
    space_id: str | None = s.Field(None, description="Only people who may read this space")


class TargetsOut(s.BaseModel):
    me: str
    people: list[dict] = s.Field(description="[{id, name}] people the asking person shares a space with (administrators: all)")
    spaces: list[dict] = s.Field(description="[{id, name, kind}] spaces the asking person may read")
    groups: list[dict] = s.Field(description="[{id, name}] groups the asking person is in (administrators: all)")


def _me(ctx: Context) -> str:
    from . import auth
    return ctx.user_id or auth.seed(ctx.session).id


def _out(session, r: Reminder) -> ReminderOut:
    from . import auth
    d = session.get(m.Document, r.document_id)
    u = session.get(auth.User, r.created_by) if r.created_by else None
    return ReminderOut(id=r.id, document_id=r.document_id, document_title=d.title if d else "", day=r.day, hour=r.hour if r.hour is not None else 8,
                       message=r.message or "", to=list(r.recipients or []), to_labels=labels(session, r.recipients, r.created_by),
                       created_by=r.created_by, created_by_name=u.name if u else None, sent_at=r.sent_at,
                       told=len((r.result or {}).get("people", [])) if r.sent_at else None)


def _mine(ctx: Context, r: Reminder) -> Reminder:
    """A reminder the asking person may change: its creator, or someone who may write in the document's space."""
    from . import auth
    from .documents import _doc
    d = _doc(ctx, r.document_id, deleted=None, write=False)
    if ctx.user_id is not None and r.created_by != ctx.user_id and d.space_id not in auth.writable(ctx.session, ctx.user_id):
        raise CommandError("Not allowed for this space.", 403, code="forbidden")
    return r


def create(ctx: Context, d: m.Document, day: date, hour: int, message: str, to: list | None) -> Reminder:
    """A new reminder on a document (also used when a reply is filed). Addressing others needs write access to the
    document's space; reminding oneself only read access."""
    from . import auth
    targets = normalize(to)
    me = _me(ctx)
    if targets and targets != [{"type": "person", "id": me}]:
        auth.require(ctx, d.space_id, write=True)
    check_targets(ctx, targets, d.space_id)
    r = Reminder(document_id=d.id, created_by=me, day=day, hour=hour, message=message.strip()[:2000] or None, recipients=targets)
    ctx.session.add(r)
    ctx.session.flush()
    return r


@command("reminder.list", "Reminders on documents I may read (one document, or all; optionally only open ones)", input=ReminderListIn,
         output=ReminderList, method="GET", path="/reminders", tag="reminders")
def list_reminders(ctx: Context, p: ReminderListIn) -> ReminderList:
    from . import auth
    q = select(Reminder).join(m.Document, m.Document.id == Reminder.document_id).where(m.Document.deleted_at.is_(None))
    if ctx.user_id is not None:
        q = q.where(m.Document.space_id.in_(auth.readable(ctx.session, ctx.user_id) or [""]))
    if p.document_id:
        q = q.where(Reminder.document_id == p.document_id)
    if p.open:
        q = q.where(Reminder.sent_at.is_(None))
    return ReminderList(items=[_out(ctx.session, r) for r in ctx.session.scalars(q.order_by(Reminder.day, Reminder.hour).limit(500))])


@command("reminder.save", "Set or change a reminder on a document, with whom to remind (agents: proposal only)", input=ReminderIn,
         output=ReminderOut, method="POST", path="/reminders", kind="propose", tag="reminders")
def save_reminder(ctx: Context, p: ReminderIn) -> ReminderOut:
    from . import auth
    from .auditlog import audit
    from .documents import _doc
    d = _doc(ctx, p.document_id, write=False)
    if not p.id:
        r = create(ctx, d, p.day, p.hour, p.message, p.to)
    else:
        found = ctx.session.get(Reminder, p.id)
        if found is None or found.document_id != d.id:
            raise CommandError("Reminder not found.", 404, code="not_found")
        r = _mine(ctx, found)
        targets = normalize(p.to)
        if targets and targets != [{"type": "person", "id": _me(ctx)}]:
            auth.require(ctx, d.space_id, write=True)
        check_targets(ctx, targets, d.space_id)
        if (r.day, r.hour) != (p.day, p.hour):
            r.sent_at, r.result = None, None  # a new time: it is sent again
        r.day, r.hour, r.message, r.recipients = p.day, p.hour, p.message.strip()[:2000] or None, targets
        ctx.session.flush()
    audit(ctx.session, ctx.actor, "reminder_save", d.id, {"day": str(p.day), "to": labels(ctx.session, r.recipients, r.created_by)})
    return _out(ctx.session, r)


class ReminderIdIn(s.BaseModel):
    id: str = s.Field(description="Reminder id")


@command("reminder.delete", "Remove a reminder (agents: proposal only)", input=ReminderIdIn, output=s.Ok, method="DELETE",
         path="/reminders/{id}", kind="propose", tag="reminders")
def delete_reminder(ctx: Context, p: ReminderIdIn) -> s.Ok:
    from .auditlog import audit
    r = ctx.session.get(Reminder, p.id)
    if r is None:
        raise CommandError("Reminder not found.", 404, code="not_found")
    _mine(ctx, r)
    ctx.session.delete(r)
    audit(ctx.session, ctx.actor, "reminder_delete", r.document_id, {"reminder": r.id})
    return s.Ok()


@command("reminder.targets", "Whom I can remind: people, spaces (everyone who may read, or only writers) and groups", input=TargetsIn,
         output=TargetsOut, method="GET", path="/reminders/targets", tag="reminders")
def targets(ctx: Context, p: TargetsIn) -> TargetsOut:
    from . import auth
    me = _me(ctx)
    admin = auth.is_admin(ctx.session, me)
    spaces = [sp for sp in (ctx.session.get(auth.Space, i) for i in auth.readable(ctx.session, me)) if sp is not None and sp.kind != "inbox"]
    if admin:
        people = set(ctx.session.scalars(select(auth.User.id).where(auth.User.active.is_(True))))
        groups = list(ctx.session.scalars(select(auth.Group).order_by(auth.Group.name)))
    else:
        people = {me}
        for sp in spaces:
            people |= set(space_people(ctx.session, sp.id, write=False))
        groups = list(ctx.session.scalars(select(auth.Group).join(auth.GroupMember, auth.GroupMember.group_id == auth.Group.id)
                                          .where(auth.GroupMember.user_id == me).order_by(auth.Group.name)))
    if p.space_id:
        auth.require(ctx, p.space_id, write=False)
        people = {u for u in people if p.space_id in auth.readable(ctx.session, u)}
    users = sorted((u for u in (ctx.session.get(auth.User, i) for i in people) if u is not None and u.active), key=lambda u: (u.id != me, u.name.lower()))
    return TargetsOut(me=me, people=[{"id": u.id, "name": u.name} for u in users],
                      spaces=[{"id": sp.id, "name": sp.name, "kind": sp.kind} for sp in sorted(spaces, key=lambda x: (x.kind != "personal", x.name.lower()))],
                      groups=[{"id": g.id, "name": g.name} for g in groups])
