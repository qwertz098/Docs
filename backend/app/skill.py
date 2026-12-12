"""The agent skill (Kristian 2026-12-12: „Schreib mal aus deinen ganzen Erkenntnissen … ein Skill für einen Agenten,
dass der dann passend mit unserem Tool interagieren kann und liefer das dann über MCP mit aus.“).

The skill is a folder in the Anthropic Agent Skills format, `skills/docs/` in the repository: `SKILL.md` (YAML front
matter `name`, `description`) and `references/*.md`, loaded on demand. It ships next to the app (`/app/skills/docs` in
the image, `server/skills/docs` in the desktop app; `DOCS_SKILL_DIR` moves it) and is delivered
- over MCP: every file as a resource (`docs://skill/SKILL.md`, `docs://skill/references/<name>.md`) and the prompt
  `docs_skill` (SKILL.md), see mcp_server.py;
- as the command `agent.skill` (REST `GET /api/v1/agent/skill`, MCP tool `agent_skill`): the files, one file, or the
  folder as a ZIP (base64), for clients without resources;
- as a ZIP download for uploading to Claude or Claude Code (`GET /api/v1/agent/skill.zip`, api_documents.py);
- into the agent container's home (agent_proc.write_skill), for Claude Code, Codex and OpenCode.
It holds no secrets and nothing of an installation: the same text for everyone."""
import base64
import io
import zipfile

from . import schemas as s
from . import skill_files
from .commands import CommandError, Context, command
from .skill_files import NAME, body, files, front_matter, root  # noqa: F401  (the skill's files: skill_files.py)

URI = "docs://skill/"  # the MCP resources: URI + the file's path inside the folder


def read(name: str) -> str:
    """One file of the skill (UTF-8 text); CommandError 404 for anything that is not one of `files()`."""
    out = skill_files.text(name)
    if out is None:
        raise CommandError("No such file in the skill.", 404, code="not_found")
    return out


def zip_bytes() -> bytes:
    """The skill folder as a ZIP with the folder `docs/` at its top, as Claude and Claude Code take a skill."""
    names = files()
    if not names:
        raise CommandError("The skill is not installed here.", 404, code="not_found")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            info = zipfile.ZipInfo(f"{NAME}/{name}", date_time=(2026, 1, 1, 0, 0, 0))  # the same bytes for the same files
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, read(name).encode("utf-8"))
    return buf.getvalue()


# --- the command ------------------------------------------------------------------------------------------------

class SkillIn(s.BaseModel):
    file: str | None = s.Field(None, description="A file of the skill: SKILL.md or references/<name>.md; empty: the list of files")
    zip: bool = s.Field(False, description="The whole skill folder as a ZIP (base64), for uploading to Claude or Claude Code")


class SkillFile(s.BaseModel):
    path: str = s.Field(description="Path inside the skill folder")
    uri: str = s.Field(description="The same file as an MCP resource")


class SkillOut(s.BaseModel):
    name: str = NAME
    description: str = s.Field("", description="When to use the skill (its front matter)")
    files: list[SkillFile] = []
    file: str | None = None
    content: str | None = s.Field(None, description="The file's text (Markdown) when `file` was given")
    zip_base64: str | None = s.Field(None, description="The folder as a ZIP when `zip` was asked for")
    zip_filename: str | None = None


@command("agent.skill", "The skill for AI agents working with Docs (Agent Skills format): how to find, read and classify documents, "
         "costs of objects, bank files, currencies, what becomes a proposal. Without `file` the list of its files; with `file` one "
         "of them; `zip` the folder as a ZIP (base64) for Claude or Claude Code. Also MCP resources docs://skill/… and the prompt "
         "docs_skill", input=SkillIn, output=SkillOut, method="GET", path="/agent/skill", tag="agent")
def agent_skill(ctx: Context, p: SkillIn) -> SkillOut:
    names = files()
    if not names:
        raise CommandError("The skill is not installed here.", 404, code="not_found")
    out = SkillOut(description=front_matter(read("SKILL.md")).get("description", ""),
                   files=[SkillFile(path=n, uri=URI + n) for n in names])
    if p.file:
        out.file = p.file.strip().lstrip("/")
        out.content = read(out.file)
    if p.zip:
        out.zip_base64, out.zip_filename = base64.b64encode(zip_bytes()).decode(), f"{NAME}-skill.zip"
    return out
