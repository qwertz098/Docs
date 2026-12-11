"""Command registry: every feature is a command. HTTP routes (with OpenAPI/Swagger) and MCP tools are generated from it,
so the UI, the API and AI agents always see the same functions (conventions, section 5; Docs.md 5a)."""
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel
from sqlalchemy.orm import Session


class CommandError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


@dataclass
class Context:
    session: Session
    actor: str = "user"
    via: str = "ui"  # ui | api | mcp
    user_id: str | None = None  # None only for internal jobs (mailboxes, folder sources)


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


REGISTRY: dict[str, Command] = {}


def command(name: str, summary: str, *, input: type[BaseModel], output: type[BaseModel], method: str, path: str,
            kind: str = "read", tag: str = "docs"):
    def deco(fn):
        if name in REGISTRY:
            raise RuntimeError(f"duplicate command {name}")
        REGISTRY[name] = Command(name, summary, input, output, fn, method.upper(), path, kind, [tag])
        return fn
    return deco


def run(ctx: Context, name: str, payload: BaseModel | dict) -> BaseModel:
    cmd = REGISTRY[name]
    data = payload if isinstance(payload, cmd.input) else cmd.input.model_validate(payload)
    if cmd.kind == "propose" and ctx.via == "mcp":
        from . import service
        return service.make_proposal(ctx, cmd, data)
    result = cmd.handler(ctx, data)
    ctx.session.commit()
    return result
