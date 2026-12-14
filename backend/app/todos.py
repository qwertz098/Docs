"""OpenTodo on documents (decision of 2026-12-14, „Aufgabe (oder notiz) aus dokument generieren (und dokument zur
Aufgabe verlinken); dokument einer aufgabe zuweisen/verlinken“): Docs' side of the connection. The HTTP API of
OpenTodo is in opentodo.py.

- A connection per person (`todo_connection`): the address of their OpenTodo and their own API token (encrypted with the
  installation's key like mailbox passwords, never shown, logged or sent anywhere but to that address), the account it
  belongs to, a default project, and the webhook back to Docs. Without sign-in (DOCS_AUTH=none) the sole person has
  one like everybody else.
- Links (`todo_link`): which task or note of a person's OpenTodo belongs to which document, with snapshots of title,
  due date and state (open, done, deleted). A link is the person's own: nobody else sees it or uses their connection.
  No content is synchronised: the task belongs to OpenTodo, the document to Docs. Creating or linking puts a link to
  the document on the task (an attachment of kind link).
- The state comes back by webhook (`POST /api/v1/opentodo/hook/<connection>`, OpenTodo's signature with the secret of
  that connection, at most TOLERANCE_S old, each delivery once) and, without webhooks, when a document page opens
  (at most once a minute per link). With "done tag" on, a document whose last open task is done gets the status tag
  `done` instead of `todo`.
- Commands act with the asking person's rights: a document they may read, their own connection and links. Agents may
  create, link and unlink (nothing is deleted in OpenTodo); connecting and disconnecting is for people only.
- Workflows: the action `todo` (workflows.py) creates a task with the acting person's connection, else with the one of
  the workflow's author; without one the step is skipped with a note.
- The OpenTodo of this stack (Compose profile `opentodo`): with DOCS_OPENTODO_URL set the address is fixed (a person
  enters only their token), the API is called at that internal address, links to tasks and notes use
  DOCS_OPENTODO_PUBLIC_URL and the webhook goes to DOCS_OPENTODO_HOOK_URL (Docs in the internal network)."""
import logging
import os
import threading
import time
from collections import deque
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, mapped_column

from . import models as m
from . import opentodo as ot
from . import schemas as s
from .commands import CommandError, Context, command
from .db import Base

log = logging.getLogger("docs.opentodo")
KINDS = ("task", "note")
REFRESH_S = 60  # a link's state is fetched at most this often when its document opens
REFRESH_MAX = 20  # links refreshed per document page
BATCH_MAX = 50
HOOK_BODY_MAX = 256 * 1024
HOOK_PER_MINUTE = 120


class TodoConnection(Base):
    """A person's OpenTodo: address, their API token (Fernet, installation key), the account it belongs to."""
    __tablename__ = "todo_connection"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=m._uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"), unique=True)
    base_url: Mapped[str] = mapped_column(String(500))
    token_enc: Mapped[str] = mapped_column(Text)
    account: Mapped[str | None] = mapped_column(String(200))
    server_version: Mapped[str | None] = mapped_column(String(40))
    encrypted: Mapped[bool] = mapped_column(Boolean, default=False)  # the account is end-to-end encrypted
    default_project_id: Mapped[str | None] = mapped_column(String(100))
    default_project_name: Mapped[str | None] = mapped_column(String(200))
    docs_url: Mapped[str | None] = mapped_column(String(500))  # the address of Docs as the person opens it (links, webhook)
    hook_id: Mapped[str | None] = mapped_column(String(100))  # the webhook Docs made in OpenTodo (automatic setup)
    hook_secret_enc: Mapped[str | None] = mapped_column(Text)
    hook_note: Mapped[str | None] = mapped_column(String(40))  # why the automatic setup did not work (an error code)
    hook_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_tag: Mapped[bool] = mapped_column(Boolean, default=False)  # done in OpenTodo: status tag todo → done
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(300))


class TodoLink(Base):
    """A task or note of a person's OpenTodo that belongs to a document (the person's own reference)."""
    __tablename__ = "todo_link"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=m._uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(10))  # task | note
    remote_id: Mapped[str] = mapped_column(String(100))
    remote_url: Mapped[str] = mapped_column(String(700))
    title: Mapped[str | None] = mapped_column(String(500))  # as last seen in plain text (never ciphertext)
    due: Mapped[date | None] = mapped_column(Date)
    state: Mapped[str] = mapped_column(String(10), default="open")  # open | done | deleted
    attached: Mapped[str | None] = mapped_column(String(12))  # how the document's link is on the item: attachment | text
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=m.now)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def migrate_step(conn) -> None:
    """Schema version 7: one link per person, document and item, and the lookup of a webhook's item."""
    from sqlalchemy import text
    conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_todo_link ON todo_link (user_id, document_id, kind, remote_id)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_todo_link_remote ON todo_link (user_id, remote_id)"))


# --- texts the server writes into OpenTodo (the person's language) -----------------------------------------------------

TEXTS: dict[str, dict[str, str]] = {
    "pay": {"en": "Pay: {0}", "de": "Bezahlen: {0}", "fr": "Payer : {0}", "es": "Pagar: {0}", "it": "Pagare: {0}", "zh": "付款：{0}", "ja": "支払い：{0}"},
    "many": {"en": "{0} documents", "de": "{0} Dokumente", "fr": "{0} documents", "es": "{0} documentos", "it": "{0} documenti",
             "zh": "{0} 份文档", "ja": "{0} 件の文書"},
    "partner": {"en": "Partner", "de": "Partner", "fr": "Partenaire", "es": "Interlocutor", "it": "Interlocutore", "zh": "往来方", "ja": "取引先"},
    "amount": {"en": "Amount", "de": "Betrag", "fr": "Montant", "es": "Importe", "it": "Importo", "zh": "金额", "ja": "金額"},
    "date": {"en": "Date", "de": "Datum", "fr": "Date", "es": "Fecha", "it": "Data", "zh": "日期", "ja": "日付"},
    "due": {"en": "Due", "de": "Fällig", "fr": "Échéance", "es": "Vence", "it": "Scadenza", "zh": "到期", "ja": "期限"},
    "doc": {"en": "Document in Docs", "de": "Dokument in Docs", "fr": "Document dans Docs", "es": "Documento en Docs", "it": "Documento in Docs",
            "zh": "Docs 中的文档", "ja": "Docs の文書"},
}


def _t(key: str, lang: str, *args) -> str:
    x = TEXTS[key]
    return (x.get(lang) or x["en"]).format(*args)


# --- the connection --------------------------------------------------------------------------------------------------

def _fernet():
    from .mail import _fernet as f
    return f()


def _enc(v: str) -> str:
    return _fernet().encrypt(v.encode()).decode()


def _dec(v: str | None, what: str = "API token") -> str:
    from cryptography.fernet import InvalidToken
    if not v:
        raise CommandError(f"The OpenTodo {what} is missing; please enter it again.", 409, code="todo_token_lost")
    try:
        return _fernet().decrypt(v.encode()).decode()
    except InvalidToken:
        raise CommandError(f"The stored OpenTodo {what} cannot be decrypted (secret key changed); please enter it again.", 409,
                           code="todo_token_lost") from None


def connection_of(session, user_id: str | None) -> TodoConnection | None:
    if user_id is None:
        return None
    return session.scalars(select(TodoConnection).where(TodoConnection.user_id == user_id)).first()


def _conn(ctx: Context) -> TodoConnection:
    if ctx.user_id is None:
        raise CommandError("Only a person has an OpenTodo connection.", 403, code="people_only")
    c = connection_of(ctx.session, ctx.user_id)
    if c is None:
        raise CommandError("Connect OpenTodo first (Settings › OpenTodo).", 409, code="todo_not_connected")
    return c


def client(session, c: TodoConnection) -> ot.Client:
    return ot.Client(c.base_url, _dec(c.token_enc), session)


def docs_base(c: TodoConnection | None) -> str:
    """The address links to documents use: DOCS_PUBLIC_URL, else the address the person opens Docs at (saved with the
    connection), else Docs' default."""
    from . import notify
    env = os.environ.get("DOCS_PUBLIC_URL", "").strip().rstrip("/")
    return env or ((c.docs_url or "").rstrip("/") if c else "") or notify.base_url()


def _hook_base(c: TodoConnection) -> str | None:
    """Where the managed OpenTodo reaches Docs (DOCS_OPENTODO_HOOK_URL), for its connections only."""
    return ot.hook_base() if ot.is_managed(c.base_url) else None


def hook_url(c: TodoConnection) -> str:
    return f"{_hook_base(c) or docs_base(c)}/api/v1/opentodo/hook/{c.id}"


def _hook_base_known(c: TodoConnection) -> bool:
    return bool(_hook_base(c) or os.environ.get("DOCS_PUBLIC_URL", "").strip() or c.docs_url)


def web_base(c: TodoConnection) -> str:
    """The address of the person's OpenTodo in links (the public one for the OpenTodo of this stack)."""
    return ot.web_base(c.base_url)


def _bases(c: TodoConnection) -> tuple[str, ...]:
    """Every address a pasted link to this OpenTodo may carry."""
    return tuple(dict.fromkeys((web_base(c), c.base_url)))


def _clean_docs_url(url: str | None) -> str | None:
    raw = (url or "").strip()
    if not raw:
        return None
    u = urlparse(raw)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise CommandError("The address of Docs starts with http:// or https://", 400, code="todo_docs_url")
    return f"{u.scheme}://{u.netloc}{u.path.rstrip('/')}"[:500]


class ConnectionOut(BaseModel):
    connected: bool
    base_url: str | None = Field(None, description="The OpenTodo address (for the OpenTodo of this stack: the one people open)")
    base_url_fixed: bool = Field(False, description="The OpenTodo of this installation (DOCS_OPENTODO_URL): only the token is entered")
    account: str | None = Field(None, description="The OpenTodo account the token belongs to (name or e-mail)")
    server_version: str | None = None
    encrypted: bool = Field(False, description="The account is end-to-end encrypted: creating and states work, search does not")
    default_project_id: str | None = None
    default_project_name: str | None = None
    docs_url: str | None = Field(None, description="The address of Docs that links to documents use")
    docs_url_fixed: bool = Field(False, description="Set by DOCS_PUBLIC_URL (cannot be changed here)")
    hook: str = Field("off", description="auto: Docs made the webhook in OpenTodo; manual: a secret was entered; off: none (states "
                                         "are fetched when a document opens)")
    hook_url: str | None = Field(None, description="The address to enter in OpenTodo's webhook settings (manual setup)")
    hook_note: str | None = Field(None, description="Why the automatic setup did not work (error code, e.g. todo_hook_private)")
    hook_seen_at: datetime | None = None
    done_tag: bool = False
    checked_at: datetime | None = None
    last_error: str | None = None


def _out(c: TodoConnection | None) -> ConnectionOut:
    managed = ot.managed()
    if c is None:
        return ConnectionOut(connected=False, base_url=(ot.public() or managed) if managed else None, base_url_fixed=bool(managed))
    fixed = bool(os.environ.get("DOCS_PUBLIC_URL", "").strip())
    return ConnectionOut(connected=True, base_url=web_base(c), base_url_fixed=bool(managed), account=c.account, server_version=c.server_version,
                         encrypted=bool(c.encrypted),
                         default_project_id=c.default_project_id, default_project_name=c.default_project_name, docs_url=docs_base(c),
                         docs_url_fixed=fixed, hook="auto" if c.hook_id and c.hook_secret_enc else "manual" if c.hook_secret_enc else "off",
                         hook_url=hook_url(c), hook_note=c.hook_note, hook_seen_at=c.hook_seen_at, done_tag=bool(c.done_tag),
                         checked_at=c.checked_at, last_error=c.last_error)


class ConnectIn(BaseModel):
    base_url: str = Field("", description="The address of the OpenTodo server, e.g. https://todo.example.com or http://192.168.1.20:8080; "
                                          "ignored when the installation has its own OpenTodo (DOCS_OPENTODO_URL)")
    token: str | None = Field(None, description="The person's own OpenTodo API token (ot_…). Needed the first time and whenever the "
                                                "address changes; empty keeps the stored one")
    default_project_id: str | None = Field(None, description="Project for new tasks and notes; empty: the Inbox")
    default_project_name: str | None = None
    docs_url: str | None = Field(None, description="The address of Docs as the person opens it (for links and the webhook)")
    done_tag: bool | None = Field(None, description="Done in OpenTodo: the document's status tag todo becomes done")
    hook_secret: str | None = Field(None, description="The secret (whsec_…) of a webhook made by hand in OpenTodo; empty keeps the stored one")
    auto_hook: bool = Field(True, description="Make the webhook back to Docs in OpenTodo when possible")


@command("todo.connection", "My OpenTodo connection (address, account, default project, webhook); never the token",
         input=s.Empty, output=ConnectionOut, method="GET", path="/todo/connection", tag="opentodo")
def get_connection(ctx: Context, p: s.Empty) -> ConnectionOut:
    return _out(connection_of(ctx.session, ctx.user_id))


@command("todo.connect", "Connect my OpenTodo or change the connection: the address is checked with the token (GET /api/v1/me) "
         "before it is stored; the webhook back to Docs is made when possible (people only)",
         input=ConnectIn, output=ConnectionOut, method="POST", path="/todo/connection", kind="write", tag="opentodo", people_only=True)
def connect(ctx: Context, p: ConnectIn) -> ConnectionOut:
    from .auditlog import audit
    if ctx.user_id is None:
        raise CommandError("Only a person has an OpenTodo connection.", 403, code="people_only")
    base = ot.managed() or ot.clean_base(p.base_url)  # the address is checked before each request (opentodo.Client.call)
    c = connection_of(ctx.session, ctx.user_id)
    token = (p.token or "").strip()
    moved = c is not None and c.base_url != base
    if not token:
        if c is None or moved:  # the token belongs to its server: never send it to another address
            raise CommandError("Enter the API token of this OpenTodo.", 400, code="todo_token_missing")
        token = _dec(c.token_enc)
    if len(token) > 500 or not token.isascii() or any(ch.isspace() for ch in token):
        raise CommandError("That does not look like an OpenTodo API token.", 400, code="todo_unauthorized")
    cl = ot.Client(base, token, ctx.session)
    who = cl.me()
    version = cl.version()
    old_hook = (c.hook_id, _dec(c.token_enc), c.base_url) if c is not None and c.hook_id and (moved or p.token) else None
    if c is None:
        c = TodoConnection(user_id=ctx.user_id, base_url=base, token_enc=_enc(token))
        ctx.session.add(c)
        ctx.session.flush()
    if moved:
        c.hook_secret_enc, c.hook_id = None, None
    c.base_url, c.token_enc = base, _enc(token)
    c.account = (who["name"] or who["email"] or "")[:200] or None
    c.server_version = version or None
    c.encrypted = who["encrypted"]
    c.default_project_id = (p.default_project_id or "").strip()[:100] or None
    c.default_project_name = ((p.default_project_name or "").strip()[:200] or None) if c.default_project_id else None
    if p.docs_url is not None:
        c.docs_url = _clean_docs_url(p.docs_url)
    if p.done_tag is not None:
        c.done_tag = p.done_tag
    if p.hook_secret and p.hook_secret.strip():
        c.hook_secret_enc, c.hook_id, c.hook_note = _enc(p.hook_secret.strip()[:200]), None, None
    elif p.auto_hook and (c.hook_secret_enc is None or old_hook is not None):
        _auto_hook(c, cl)
    if old_hook is not None and old_hook[0] != c.hook_id:
        try:
            ot.Client(old_hook[2], old_hook[1], ctx.session).delete_webhook(old_hook[0])
        except CommandError:
            pass  # the old server or token is gone: its webhook can be deleted in OpenTodo
    c.checked_at, c.last_error, c.updated_at = m.now(), None, m.now()
    audit(ctx.session, ctx.actor, "todo_connect", None, {"server": urlparse(base).hostname, "hook": _out(c).hook})
    ctx.session.flush()
    return _out(c)


def _auto_hook(c: TodoConnection, cl: ot.Client) -> None:
    if not _hook_base_known(c):
        c.hook_note = "todo_hook_no_url"
        return
    try:
        hid, secret = cl.create_webhook(hook_url(c))
    except CommandError as exc:
        c.hook_note = (exc.code or "todo_error")[:40]
        return
    c.hook_id, c.hook_secret_enc, c.hook_note = hid, _enc(secret), None


@command("todo.disconnect", "Remove my OpenTodo connection (the token is deleted; the webhook Docs made is removed in OpenTodo when "
         "possible; links on documents stay for a later connection) – people only",
         input=s.Empty, output=s.Ok, method="DELETE", path="/todo/connection", kind="write", tag="opentodo", people_only=True)
def disconnect(ctx: Context, p: s.Empty) -> s.Ok:
    from .auditlog import audit
    c = _conn(ctx)
    if c.hook_id:
        try:
            client(ctx.session, c).delete_webhook(c.hook_id)
        except CommandError:
            pass
    ctx.session.delete(c)
    audit(ctx.session, ctx.actor, "todo_disconnect", None, {})
    return s.Ok()


class Project(BaseModel):
    id: str
    name: str | None = Field(None, description="None on an end-to-end encrypted account (the name is ciphertext)")


class CheckOut(BaseModel):
    account: str | None = None
    server_version: str | None = None
    encrypted: bool = False
    projects: list[Project] = []


@command("todo.check", "Check my OpenTodo connection now: account, server version, end-to-end encryption, projects",
         input=s.Empty, output=CheckOut, method="GET", path="/todo/check", tag="opentodo")
def check(ctx: Context, p: s.Empty) -> CheckOut:
    c = _conn(ctx)
    cl = client(ctx.session, c)
    try:
        who = cl.me()
    except CommandError as exc:
        c.last_error, c.checked_at = str(exc)[:300], m.now()
        ctx.session.commit()
        raise
    c.account = (who["name"] or who["email"] or "")[:200] or None
    c.encrypted, c.server_version = who["encrypted"], cl.version() or c.server_version
    c.checked_at, c.last_error = m.now(), None
    return CheckOut(account=c.account, server_version=c.server_version, encrypted=c.encrypted, projects=[Project(**x) for x in cl.projects()])


class ProjectList(BaseModel):
    items: list[Project]


@command("todo.projects", "The projects of my OpenTodo (for the default project and new tasks)", input=s.Empty, output=ProjectList,
         method="GET", path="/todo/projects", tag="opentodo")
def projects(ctx: Context, p: s.Empty) -> ProjectList:
    c = _conn(ctx)
    return ProjectList(items=[Project(**x) for x in client(ctx.session, c).projects()])


# --- links on documents ------------------------------------------------------------------------------------------------

class LinkOut(BaseModel):
    id: str
    document_id: str
    kind: str
    remote_id: str
    url: str = Field(description="Opens the task or note in OpenTodo")
    title: str | None = Field(None, description="As last seen in plain text (None: not known, e.g. end-to-end encrypted)")
    due: date | None = None
    state: str = Field(description="open | done | deleted")
    attached: str | None = Field(None, description="How the link to the document is on the item: attachment | text | None")
    created_at: datetime
    updated_at: datetime


def _link_out(x: TodoLink) -> LinkOut:
    return LinkOut(id=x.id, document_id=x.document_id, kind=x.kind, remote_id=x.remote_id, url=x.remote_url, title=x.title, due=x.due,
                   state=x.state, attached=x.attached, created_at=x.created_at, updated_at=x.updated_at)


def _doc(ctx: Context, doc_id: str) -> m.Document:
    from .documents import _doc as find
    return find(ctx, doc_id, write=False)  # a reference of the person's own: reading the document is enough


def _links(session, user_id: str, doc_id: str) -> list[TodoLink]:
    return list(session.scalars(select(TodoLink).where(TodoLink.user_id == user_id, TodoLink.document_id == doc_id)
                                .order_by(TodoLink.created_at, TodoLink.id)))


def doc_link(c: TodoConnection | None, d: m.Document) -> str:
    return f"{docs_base(c)}/documents/{d.id}"


class DraftOut(BaseModel):
    kind: str
    title: str
    due: date | None = None
    description: str
    project_id: str | None = None
    link: str = Field(description="The document's address in Docs, put on the item as a link")


class DraftIn(BaseModel):
    id: str
    kind: str = Field("task", description="task | note")


def _is_bill(d: m.Document) -> bool:
    code = d.doc_type.code if d.doc_type else None
    return d.amount is not None and d.due_date is not None and (code in ("invoice", "reminder") or any(t.name == "unpaid" for t in d.tags))


def draft_of(session, c: TodoConnection | None, d: m.Document, kind: str, lang: str) -> DraftOut:
    from . import notify, paper
    partner = d.correspondent.name if d.correspondent else None
    amount = notify.fmt_amount(float(d.amount), d.currency, lang) if d.amount is not None else None
    if kind == "task" and _is_bill(d):
        title = _t("pay", lang, " ".join(x for x in (partner, amount) if x) or d.title)
    else:
        title = d.title
    lines = []
    if partner:
        lines.append(f"{_t('partner', lang)}: {partner}")
    if amount:
        lines.append(f"{_t('amount', lang)}: {amount}")
    if d.doc_date:
        lines.append(f"{_t('date', lang)}: {notify.fmt_date(d.doc_date, lang)}")
    if d.due_date:
        lines.append(f"{_t('due', lang)}: {notify.fmt_date(d.due_date, lang)}")
    label = paper.label_of(session, d) if d.asn is not None else None
    if label:
        lines.append(f"ASN: {label}")
    link = doc_link(c, d)
    lines.append(f"{_t('doc', lang)}: {link}")
    return DraftOut(kind=kind, title=title[:500], due=d.due_date if kind == "task" else None, description="\n".join(lines),
                    project_id=c.default_project_id if c else None, link=link)


def _kind_ok(kind: str) -> str:
    if kind not in KINDS:
        raise CommandError("kind: task or note.", 400, code="bad_kind")
    return kind


@command("todo.draft", "What a new OpenTodo task or note from this document would hold (title, due date, description with partner, "
         "amount, date, ASN and the link to the document); nothing is created",
         input=DraftIn, output=DraftOut, method="GET", path="/documents/{id}/todo-draft", tag="opentodo")
def draft(ctx: Context, p: DraftIn) -> DraftOut:
    from .notify import lang_of
    d = _doc(ctx, p.id)
    return draft_of(ctx.session, connection_of(ctx.session, ctx.user_id), d, _kind_ok(p.kind), lang_of(ctx.session, ctx.user_id))


class CreateIn(BaseModel):
    id: str
    kind: str = Field("task", description="task | note")
    title: str | None = Field(None, description="Empty: from the document (todo.draft)")
    due: date | None = Field(None, description="Tasks only; empty: the document's due date (send clear_due to leave it empty)")
    clear_due: bool = False
    project_id: str | None = Field(None, description="Empty: the default project of the connection; \"inbox\": the Inbox")
    description: str | None = Field(None, description="Empty: from the document (todo.draft)")


def _project(c: TodoConnection, wanted: str | None) -> str | None:
    if wanted == "inbox":
        return None
    return (wanted or "").strip()[:100] or c.default_project_id


def _remember(ctx: Context, c: TodoConnection, d: m.Document, kind: str, item: dict, attached: str | None) -> TodoLink:
    rid = str(item["id"])[:100]
    x = ctx.session.scalars(select(TodoLink).where(TodoLink.user_id == c.user_id, TodoLink.document_id == d.id, TodoLink.kind == kind,
                                                   TodoLink.remote_id == rid)).first()
    if x is None:
        x = TodoLink(document_id=d.id, user_id=c.user_id, kind=kind, remote_id=rid, remote_url=ot.web_url(web_base(c), kind, rid)[:700])
        ctx.session.add(x)
    x.title = ot.shown(item.get("title")) or x.title
    x.due = ot.due_of(item)
    x.state = ot.state_of(item)
    x.attached = attached or x.attached
    x.checked_at = x.updated_at = m.now()
    ctx.session.flush()
    return x


def create_for(ctx: Context, c: TodoConnection, d: m.Document, kind: str, title: str | None = None, due: date | None = None,
               clear_due: bool = False, project_id: str | None = None, description: str | None = None) -> TodoLink:
    from .auditlog import audit
    from .notify import lang_of
    dr = draft_of(ctx.session, c, d, kind, lang_of(ctx.session, c.user_id))
    fields: dict = {"title": (title or "").strip()[:500] or dr.title, "description": (description if description is not None else dr.description)[:20000]}
    proj = _project(c, project_id)
    if proj:
        fields["project_id"] = proj
    when = None if clear_due else (due or dr.due)
    if kind == "task":
        if when:
            fields["due"] = {"date": when.isoformat()}
        fields["origin"] = {"kind": "url", "provider": "docs", "url": dr.link, "title": d.title[:200]}
    cl = client(ctx.session, c)
    item = cl.create(kind, fields)
    try:
        attached = cl.attach_link(kind, str(item["id"]), dr.link, f"Docs: {d.title}")
    except CommandError:
        attached = ""
    link = _remember(ctx, c, d, kind, {**item, "title": item.get("title") if not ot.encrypted(item.get("title")) else fields["title"]}, attached or None)
    audit(ctx.session, ctx.actor, "todo_create", d.id, {"kind": kind, "remote_id": link.remote_id})
    return link


@command("todo.create", "Create a task or note in my OpenTodo from this document (prefilled like todo.draft), with a link to the "
         "document on it; the reference is kept on the document (only for me)",
         input=CreateIn, output=LinkOut, method="POST", path="/documents/{id}/todos", kind="write", tag="opentodo")
def create(ctx: Context, p: CreateIn) -> LinkOut:
    c = _conn(ctx)
    d = _doc(ctx, p.id)
    return _link_out(create_for(ctx, c, d, _kind_ok(p.kind), p.title, p.due, p.clear_due, p.project_id, p.description))


class BatchIn(BaseModel):
    ids: list[str] = Field(description=f"Documents (at most {BATCH_MAX})")
    mode: str = Field("each", description="each: one task or note per document; one: one for all, linked to each")
    kind: str = "task"
    title: str | None = Field(None, description="Mode one: the title (empty: \"N documents\"); mode each: empty = each document's draft")
    due: date | None = None
    project_id: str | None = None


class Skipped(BaseModel):
    id: str
    code: str


class BatchOut(BaseModel):
    items: list[LinkOut]
    skipped: list[Skipped] = []


@command("todo.create_many", "Tasks or notes in my OpenTodo for several documents: one per document, or one for all of them "
         "(linked to each)", input=BatchIn, output=BatchOut, method="POST", path="/todos/batch", kind="write", tag="opentodo")
def create_many(ctx: Context, p: BatchIn) -> BatchOut:
    from .auditlog import audit
    from .notify import lang_of
    c = _conn(ctx)
    kind = _kind_ok(p.kind)
    ids = list(dict.fromkeys(p.ids))
    if not ids or len(ids) > BATCH_MAX:
        raise CommandError(f"Between 1 and {BATCH_MAX} documents.", 400, code="too_many")
    docs, skipped = [], []
    for i in ids:
        try:
            docs.append(_doc(ctx, i))
        except CommandError as exc:
            skipped.append(Skipped(id=i, code=exc.code or "not_found"))
    out: list[TodoLink] = []
    if p.mode == "each":
        for d in docs:
            try:
                out.append(create_for(ctx, c, d, kind, p.title, p.due, False, p.project_id))
            except CommandError as exc:
                if exc.code in ("todo_unreachable", "todo_unauthorized", "todo_address"):
                    raise  # nothing will work: say so once
                skipped.append(Skipped(id=d.id, code=exc.code or "todo_error"))
    elif p.mode == "one":
        if not docs:
            return BatchOut(items=[], skipped=skipped)
        lang = lang_of(ctx.session, c.user_id)
        lines = [f"- [{ot._md(d.title)}]({doc_link(c, d)})" for d in docs]
        fields: dict = {"title": (p.title or "").strip()[:500] or (docs[0].title if len(docs) == 1 else _t("many", lang, len(docs))),
                        "description": "\n".join(lines)}
        proj = _project(c, p.project_id)
        if proj:
            fields["project_id"] = proj
        dues = [d.due_date for d in docs if d.due_date]
        if kind == "task" and (p.due or dues):
            fields["due"] = {"date": (p.due or min(dues)).isoformat()}
        cl = client(ctx.session, c)
        item = cl.create(kind, fields)
        plain = {**item, "title": fields["title"] if ot.encrypted(item.get("title")) else item.get("title")}
        for d in docs:
            try:
                att = cl.attach_link(kind, str(item["id"]), doc_link(c, d), f"Docs: {d.title}")
            except CommandError:
                att = ""
            out.append(_remember(ctx, c, d, kind, plain, att or None))
            audit(ctx.session, ctx.actor, "todo_create", d.id, {"kind": kind, "remote_id": str(item["id"])[:100], "documents": len(docs)})
    else:
        raise CommandError("mode: each or one.", 400, code="bad_mode")
    return BatchOut(items=[_link_out(x) for x in out], skipped=skipped)


class LinkIn(BaseModel):
    id: str
    ref: str = Field(description="A link to the task or note in OpenTodo (…/?task=<id>, …/?note=<id>) or its id")
    kind: str | None = Field(None, description="task | note; empty: from the link, else tried as a task, then as a note")


def _find(cl: ot.Client, ref: str, kind: str | None, bases: tuple[str, ...]) -> tuple[str, dict]:
    got = ot.parse_ref(ref, *bases)
    if got is None:
        raise CommandError("Paste a link to a task or note of your OpenTodo, or its id.", 400, code="todo_bad_ref")
    k, rid = got
    k = kind or k
    for kk in ([k] if k else list(KINDS)):
        item = cl.get(kk, rid)
        if item is not None and not item.get("deleted_at"):
            return kk, item
    raise CommandError("Your OpenTodo has no such task or note (or it is in the trash).", 404, code="todo_not_found")


@command("todo.link", "Link this document to an existing task or note of my OpenTodo (a link to the document is put on it; the "
         "reference is kept on the document, only for me)", input=LinkIn, output=LinkOut, method="POST", path="/documents/{id}/todos/link",
         kind="write", tag="opentodo")
def link(ctx: Context, p: LinkIn) -> LinkOut:
    from .auditlog import audit
    c = _conn(ctx)
    d = _doc(ctx, p.id)
    cl = client(ctx.session, c)
    kind, item = _find(cl, p.ref, _kind_ok(p.kind) if p.kind else None, _bases(c))
    rid = str(item["id"])[:100]
    have = ctx.session.scalars(select(TodoLink).where(TodoLink.user_id == c.user_id, TodoLink.document_id == d.id, TodoLink.kind == kind,
                                                      TodoLink.remote_id == rid)).first()
    attached = None
    if have is None or not have.attached:
        try:
            attached = cl.attach_link(kind, rid, doc_link(c, d), f"Docs: {d.title}") or None
        except CommandError:
            attached = None
    x = _remember(ctx, c, d, kind, item, attached)
    audit(ctx.session, ctx.actor, "todo_link", d.id, {"kind": kind, "remote_id": rid})
    return _link_out(x)


class UnlinkIn(BaseModel):
    id: str
    link_id: str


@command("todo.unlink", "Remove the reference of a task or note from this document (the task or note stays in OpenTodo)",
         input=UnlinkIn, output=s.Ok, method="DELETE", path="/documents/{id}/todos/{link_id}", kind="write", tag="opentodo")
def unlink(ctx: Context, p: UnlinkIn) -> s.Ok:
    from .auditlog import audit
    if ctx.user_id is None:
        raise CommandError("Only a person has OpenTodo links.", 403, code="people_only")
    d = _doc(ctx, p.id)
    x = ctx.session.get(TodoLink, p.link_id)
    if x is None or x.user_id != ctx.user_id or x.document_id != d.id:
        raise CommandError("Link not found.", 404, code="not_found")
    ctx.session.delete(x)
    audit(ctx.session, ctx.actor, "todo_unlink", d.id, {"kind": x.kind, "remote_id": x.remote_id})
    return s.Ok()


class ListIn(BaseModel):
    id: str
    refresh: bool = Field(False, description="Fetch the states from OpenTodo (each link at most once a minute)")


class TodoList(BaseModel):
    connected: bool
    encrypted: bool = False
    stale: bool = Field(False, description="OpenTodo could not be reached: the states are the last ones seen")
    items: list[LinkOut]


@command("todo.list_for_document", "My OpenTodo tasks and notes linked to this document: title, due date, state (open, done, deleted), "
         "address", input=ListIn, output=TodoList, method="GET", path="/documents/{id}/todos", tag="opentodo")
def list_for_document(ctx: Context, p: ListIn) -> TodoList:
    d = _doc(ctx, p.id)
    c = connection_of(ctx.session, ctx.user_id)
    if c is None:
        return TodoList(connected=False, items=[])
    items = _links(ctx.session, c.user_id, d.id)
    stale = False
    if p.refresh:
        stale = not refresh(ctx.session, c, items)
    return TodoList(connected=True, encrypted=bool(c.encrypted), stale=stale, items=[_link_out(x) for x in items])


def refresh(session, c: TodoConnection, items: list[TodoLink]) -> bool:
    """Fetch the state of links not checked for REFRESH_S seconds; False when OpenTodo could not be asked."""
    from .auth import _aware
    due = [x for x in items if x.checked_at is None or _aware(x.checked_at) < m.now() - timedelta(seconds=REFRESH_S)][:REFRESH_MAX]
    if not due:
        return True
    try:
        cl = client(session, c)
        for x in due:
            apply(session, c, x, cl.get(x.kind, x.remote_id))
    except CommandError as exc:
        log.info("OpenTodo state refresh failed: %s", exc.code or "error")
        return False
    return True


def apply(session, c: TodoConnection, x: TodoLink, item: dict | None) -> None:
    """A task's or note's current state on a link (None: OpenTodo does not know it any more)."""
    before = x.state
    x.state = ot.state_of(item)
    if item is not None:
        x.title = ot.shown(item.get("title")) or x.title
        if x.kind == "task":
            x.due = ot.due_of(item)
    x.checked_at = m.now()
    if x.state != before:
        x.updated_at = m.now()
        session.flush()
        if x.state == "done" and c.done_tag:
            _done_tag(session, c, x.document_id)


def _done_tag(session, c: TodoConnection, doc_id: str) -> None:
    """The last open task of this person on the document is done: status tag todo → done (when the person may write)."""
    from .auth import user_of
    from .documents import tag_document
    if session.scalars(select(TodoLink.id).where(TodoLink.user_id == c.user_id, TodoLink.document_id == doc_id, TodoLink.state == "open",
                                                 TodoLink.kind == "task")).first():
        return
    d = session.get(m.Document, doc_id)
    if d is None or d.deleted_at is not None or not any(t.name == "todo" for t in d.tags):
        return
    try:
        u = user_of(session, c.user_id)
        ctx = Context(session=session, actor=f"opentodo/{u.login}"[:120], via="api", user_id=c.user_id, how="opentodo")
        with session.begin_nested():
            tag_document(ctx, s.TagChangeIn(id=doc_id, add=["done"], source="rule"))
    except CommandError as exc:
        log.info("OpenTodo done: the tag of document %s was not changed (%s)", doc_id, exc.code or "error")


# --- search ------------------------------------------------------------------------------------------------------------

class SearchIn(BaseModel):
    q: str = Field(description="Words of the title or text, or a link to a task or note (…/?task=<id>), or its id")
    kind: str = Field("all", description="all | task | note")
    document_id: str | None = Field(None, description="Marks items already linked to this document")


class Item(BaseModel):
    kind: str
    id: str
    title: str | None = None
    due: date | None = None
    state: str
    url: str
    linked: bool = False


class SearchOut(BaseModel):
    encrypted: bool = Field(False, description="End-to-end encrypted account: OpenTodo cannot search; paste a link or id instead")
    items: list[Item]


@command("todo.search", "Find tasks and notes in my OpenTodo by words, or by a pasted link or id (end-to-end encrypted accounts: "
         "only by link or id)", input=SearchIn, output=SearchOut, method="GET", path="/todo/search", tag="opentodo")
def search(ctx: Context, p: SearchIn) -> SearchOut:
    c = _conn(ctx)
    if p.kind not in ("all", *KINDS):
        raise CommandError("kind: all, task or note.", 400, code="bad_kind")
    linked: set[tuple[str, str]] = set()
    if p.document_id:
        _doc(ctx, p.document_id)
        linked = {(x.kind, x.remote_id) for x in _links(ctx.session, c.user_id, p.document_id)}
    cl = client(ctx.session, c)

    def item(kind: str, x: dict) -> Item:
        rid = str(x["id"])[:100]
        return Item(kind=kind, id=rid, title=ot.shown(x.get("title")), due=ot.due_of(x), state=ot.state_of(x),
                    url=ot.web_url(web_base(c), kind, rid), linked=(kind, rid) in linked)
    q = p.q.strip()
    ref = ot.parse_ref(q, *_bases(c)) if q else None
    if ref is not None and ("://" in q or len(q) >= 8):  # a link or something that looks like an id
        try:
            kind, x = _find(cl, q, None if p.kind == "all" else p.kind, _bases(c))
            return SearchOut(encrypted=bool(c.encrypted), items=[item(kind, x)])
        except CommandError as exc:
            if "://" in q or exc.code != "todo_not_found":
                raise
    if c.encrypted:
        return SearchOut(encrypted=True, items=[])
    words = [w for w in q.lower().split() if w]
    found: list[Item] = []
    for kind in (KINDS if p.kind == "all" else (p.kind,)):
        for x in cl.items(kind):
            if x.get("deleted_at"):
                continue
            hay = f"{ot.shown(x.get('title')) or ''}\n{ot.shown(x.get('description')) or ''}".lower()
            if all(w in hay for w in words):
                found.append(item(kind, x))
    found.sort(key=lambda i: (i.state != "open", i.due is None, i.due or date.max, (i.title or "").lower()))
    return SearchOut(encrypted=False, items=found[:30])


# --- workflows -----------------------------------------------------------------------------------------------------------

def workflow_action(ctx: Context, wf, d: m.Document, a: dict) -> str:
    """The workflow action `todo`: a task (or note) for the document in the OpenTodo of the acting person, else of the
    workflow's author; skipped with a note when neither is connected or may read the document, or when that person has
    an open one of this kind on the document already."""
    from . import auth
    kind = str(a.get("kind")) if a.get("kind") in KINDS else "task"
    for uid in dict.fromkeys(x for x in (ctx.user_id, getattr(wf, "created_by", None)) if x):
        c = connection_of(ctx.session, uid)
        if c is None or d.space_id not in auth.readable(ctx.session, uid):
            continue
        if ctx.session.scalars(select(TodoLink.id).where(TodoLink.user_id == uid, TodoLink.document_id == d.id, TodoLink.kind == kind,
                                                         TodoLink.state == "open")).first():
            return "OpenTodo: already linked (skipped)"
        who = ctx if uid == ctx.user_id else Context(session=ctx.session, actor=ctx.actor, via=ctx.via, user_id=uid, how=ctx.how)
        try:
            days = a.get("days")
            due = date.today() + timedelta(days=int(days)) if isinstance(days, int | str) and str(days).lstrip("-").isdigit() else None
            create_for(who, c, d, kind, str(a.get("title") or "") or None, due)
        except CommandError as exc:
            return f"OpenTodo: not created ({exc.code or 'error'})"
        return f"OpenTodo: {kind} created"
    return "OpenTodo: not connected (skipped)"


# --- webhook receiver (not a command: OpenTodo is not a signed-in person; the signature is the key) --------------------------

router = APIRouter(prefix="/api/v1")
_lock = threading.Lock()
_hits: dict[str, deque] = {}
_seen: dict[str, float] = {}  # delivery ids taken in the last 2 × TOLERANCE_S (a replay within the window does nothing)


def _limited(key: str) -> bool:
    now = time.monotonic()
    with _lock:
        if len(_hits) > 10000:
            for k in [k for k, q in _hits.items() if not q or now - q[-1] > 60]:
                _hits.pop(k, None)
        q = _hits.setdefault(key, deque())
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= HOOK_PER_MINUTE:
            return True
        q.append(now)
        return False


def _first_time(delivery: str) -> bool:
    now = time.time()
    with _lock:
        for k in [k for k, t in _seen.items() if now - t > 2 * ot.TOLERANCE_S]:
            _seen.pop(k, None)
        if delivery in _seen:
            return False
        _seen[delivery] = now
        return True


def receive(conn_id: str, headers: dict, body: bytes) -> tuple[int, dict]:
    import json
    from . import db
    with db.SessionLocal() as session:
        c = session.get(TodoConnection, conn_id)
        if c is None or not c.hook_secret_enc:
            return 404, {"detail": "Not found", "code": "not_found"}
        try:
            secret = _dec(c.hook_secret_enc, "webhook secret")
        except CommandError:
            return 404, {"detail": "Not found", "code": "not_found"}
        if not ot.signature_ok(secret, headers.get("x-opentodo-timestamp"), body, headers.get("x-opentodo-signature")):
            return 401, {"detail": "Bad signature.", "code": "bad_signature"}
        if c.hook_id and headers.get("x-opentodo-webhook") and headers["x-opentodo-webhook"] != c.hook_id:
            return 401, {"detail": "Bad signature.", "code": "bad_signature"}
        try:
            payload = json.loads(body)
        except ValueError:
            return 400, {"detail": "Not JSON.", "code": "bad_body"}
        if not isinstance(payload, dict):
            return 400, {"detail": "Not JSON.", "code": "bad_body"}
        delivery = str(headers.get("x-opentodo-delivery") or payload.get("id") or "")[:100]
        if delivery and not _first_time(f"{c.id}:{delivery}"):
            return 200, {"ok": True, "duplicate": True}
        c.hook_seen_at = m.now()
        got = ot.event_item(payload)
        n = 0
        if got is not None and got[1].get("id"):
            kind, item = got
            for x in session.scalars(select(TodoLink).where(TodoLink.user_id == c.user_id, TodoLink.kind == kind,
                                                            TodoLink.remote_id == str(item["id"])[:100])):
                apply(session, c, x, item)
                n += 1
        session.commit()
        return 200, {"ok": True, "links": n}


@router.post("/opentodo/hook/{conn_id}", include_in_schema=False)
async def hook(conn_id: str, request: Request):
    ip = request.client.host if request.client else "?"
    if _limited(f"c:{conn_id}") or _limited(f"ip:{ip}"):
        return JSONResponse({"detail": "Too many requests.", "code": "rate_limited"}, status_code=429, headers={"Retry-After": "60"})
    try:
        if int(request.headers.get("content-length") or 0) > HOOK_BODY_MAX:
            return JSONResponse({"detail": "Too large.", "code": "too_large"}, status_code=413)
    except ValueError:
        return JSONResponse({"detail": "Bad Content-Length.", "code": "bad_body"}, status_code=400)
    buf = bytearray()
    async for chunk in request.stream():
        buf += chunk
        if len(buf) > HOOK_BODY_MAX:
            return JSONResponse({"detail": "Too large.", "code": "too_large"}, status_code=413)
    headers = {k.lower(): v for k, v in request.headers.items()}
    status, out = await run_in_threadpool(receive, conn_id[:40], headers, bytes(buf))
    return JSONResponse(out, status_code=status)
