"""Command registry: every feature is a command. HTTP routes (with OpenAPI/Swagger) and MCP tools are generated from it,
so the UI, the API and AI agents always see the same functions (conventions, section 5; Docs.md 5a).

Rights that do not depend on the object are declared on the command and checked here, in `run`, for every caller:
- `admin=True`: only administrators (internal jobs without a person pass)
- `people_only=True`: refused for agents (MCP and agent tokens)
- `shared=True`: changes shared master data; with more than one person only administrators
- a service token of another app (`how == "app"`) runs only the commands in apps.APP_COMMANDS
Object rights (a document's space) stay in the handlers (`documents._doc`, `auth.require`)."""
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel
from sqlalchemy.orm import Session


class CommandError(Exception):
    """An error for the caller: HTTP status, a machine-readable `code` and optional extra fields for the JSON body."""

    def __init__(self, message: str, status: int = 400, code: str | None = None, **extra):
        super().__init__(message)
        self.status = status
        self.code = code
        self.extra = extra


@dataclass
class Context:
    session: Session
    actor: str = "user"
    via: str = "ui"  # ui | api | mcp
    user_id: str | None = None  # None only for internal jobs (mailboxes, folder sources)
    how: str = "none"  # how the person came: session | agent | proxy | service | device | none
    ip: str | None = None  # the client address (throttling of password checks)
    lang: str = "en"  # language of texts the server makes (i18n.lang_of of Accept-Language)
    locale: str = ""  # the reader's Accept-Language (country default, region.py)
    token: str | None = None  # the bearer or cookie token of this request (kept when a password change ends the others)
    proxy_digest: str | None = None  # the sign-in service's session cookie, hashed (DOCS_AUTH=proxy)
    app: str | None = None  # how == "app": the app of the service token (apps.py); it acts as the app, not as a person


@dataclass
class Command:
    name: str
    summary: str
    input: type[BaseModel]
    output: type[BaseModel]
    handler: Callable[[Context, Any], Any]
    method: str
    path: str
    kind: str = "read"  # read | write | propose (agents may only propose; a person confirms)
    tags: list[str] = field(default_factory=list)
    admin: bool = False
    people_only: bool = False
    shared: bool = False


REGISTRY: dict[str, Command] = {}
CURRENT: ContextVar["Context | None"] = ContextVar("docs_command_context", default=None)  # the caller of the running command


def command(name: str, summary: str, *, input: type[BaseModel], output: type[BaseModel], method: str, path: str,
            kind: str = "read", tag: str = "docs", admin: bool = False, people_only: bool = False, shared: bool = False):
    def deco(fn):
        if name in REGISTRY:
            raise RuntimeError(f"duplicate command {name}")
        REGISTRY[name] = Command(name, summary, input, output, fn, method.upper(), path, kind, [tag], admin, people_only, shared)
        return fn
    return deco


def check(ctx: Context, cmd: Command, user_id: str | None = None) -> None:
    """The declared rights of a command for a person (default: the caller). Raises CommandError (403)."""
    from . import auth
    if ctx.how == "app":  # a service token (apps.py): only its commands, each limited to the app's own documents
        from .apps import APP_COMMANDS
        if cmd.name in APP_COMMANDS:
            return
        if cmd.people_only:
            raise CommandError("Only a person can do this, not an app's service token.", 403, code="people_only")
        raise CommandError("A service token may not do this.", 403, code="app_scope")
    uid = ctx.user_id if user_id is None else user_id
    if cmd.people_only and ctx.via == "mcp":
        raise CommandError("Only a person can do this, not an agent.", 403, code="people_only")
    if uid is None:  # internal jobs (mailboxes, folder sources, scheduler)
        return
    if cmd.admin and not auth.is_admin(ctx.session, uid):
        raise CommandError("Only an administrator may do this.", 403, code="admin_required")
    if cmd.shared and not auth.is_admin(ctx.session, uid) and auth.several_people(ctx.session):
        raise CommandError("Shared tags, correspondents, document types and workflows are changed by an administrator.", 403,
                           code="admin_required")


# Who reads the answer being built: documents.detail and duplicates.hints show other documents (sources of a derived
# file, possible duplicates) only to a reader who may read them (applink.readable_ids). Set by `run` and by the REST
# context (api._ctx); None: an internal job, which reads everything.
READER: ContextVar["Context | None"] = ContextVar("docs_reader", default=None)


def run(ctx: Context, name: str, payload: BaseModel | dict) -> BaseModel:
    token = READER.set(ctx)
    try:
        return _run(ctx, name, payload)
    finally:
        READER.reset(token)


def _without_nul(v):
    """The input without NUL characters: PostgreSQL stores no NUL in text (a 500 otherwise), and no word holds one."""
    if isinstance(v, str):
        return v.replace("\x00", "")
    if isinstance(v, dict):
        return {_without_nul(k): _without_nul(x) for k, x in v.items()}
    if isinstance(v, list | tuple):
        return [_without_nul(x) for x in v]
    return v


def _has_nul(v) -> bool:
    if isinstance(v, str):
        return "\x00" in v
    if isinstance(v, BaseModel):
        return any(_has_nul(getattr(v, k)) for k in type(v).model_fields)
    if isinstance(v, dict):
        return any(_has_nul(k) or _has_nul(x) for k, x in v.items())
    if isinstance(v, list | tuple | set):
        return any(_has_nul(x) for x in v)
    return False


def _run(ctx: Context, name: str, payload: BaseModel | dict) -> BaseModel:
    cmd = REGISTRY[name]
    data = payload if isinstance(payload, cmd.input) else cmd.input.model_validate(payload)
    if _has_nul(data):  # also a NUL a JSON text in the URL carried (field_filters)
        data = cmd.input.model_validate(_without_nul(data.model_dump(exclude_unset=True)))
    check(ctx, cmd)
    CURRENT.set(ctx)
    from . import auth
    auth.require_password_ok(ctx.session, ctx.user_id, cmd.name)  # the forced password change, for REST and MCP alike
    if cmd.kind == "propose" and ctx.via == "mcp":
        from . import proposals
        return proposals.make_proposal(ctx, cmd, data)
    if cmd.kind == "read":
        result = cmd.handler(ctx, data)
    else:  # a write: workflows with the trigger "changed" follow what really changed (workflows.fire_changed)
        from . import workflows
        workflows.track(ctx.session)
        try:
            result = cmd.handler(ctx, data)
            workflows.fire_changed(ctx)
        finally:
            workflows.stop(ctx.session)
    ctx.session.commit()
    return result
