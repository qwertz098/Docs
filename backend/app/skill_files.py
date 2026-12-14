"""The files of the agent skill (skills/docs). Imports nothing of Docs: the agent image carries this module next to the
relay (agent_proc.write_skill lays the skill down in the agents' home); skill.py serves it over MCP and REST."""
import os
import re
from pathlib import Path

NAME = "docs"
_FILE = re.compile(r"^(?:SKILL\.md|references/[a-z0-9][a-z0-9-]*\.md)$")


def root() -> Path | None:
    """The skill folder: DOCS_SKILL_DIR, else next to the app (image and desktop app: <app>/../skills/docs), else the
    repository's (development: backend/app/../../skills/docs). None when it is not there."""
    env = os.environ.get("DOCS_SKILL_DIR", "").strip()
    here = Path(__file__).resolve()
    for p in ([Path(env)] if env else []) + [here.parents[1] / "skills" / NAME, here.parents[2] / "skills" / NAME]:
        if (p / "SKILL.md").is_file():
            return p
    return None


def files() -> list[str]:
    """The skill's files as paths inside the folder: SKILL.md first, then the references (sorted)."""
    base = root()
    if base is None:
        return []
    refs = sorted(f"references/{p.name}" for p in (base / "references").glob("*.md") if p.is_file() and _FILE.match(f"references/{p.name}"))
    return ["SKILL.md", *refs]


def text(name: str) -> str | None:
    """One file of the skill (UTF-8), or None for anything that is not one of `files()` (no other path is ever read)."""
    base = root()
    if base is None or name not in files():
        return None
    return (base / name).read_text(encoding="utf-8")


def front_matter(markdown: str) -> dict[str, str]:
    """The YAML front matter of SKILL.md as plain `key: value` pairs (the skill uses no nested YAML)."""
    hit = re.match(r"^---\n(.*?)\n---\n", markdown, re.S)
    if not hit:
        return {}
    out: dict[str, str] = {}
    for line in hit.group(1).splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            out[key.strip()] = value.strip()
    return out


def body(markdown: str) -> str:
    """SKILL.md without its front matter (the prompt, AGENTS.md and CLAUDE.md of the agents)."""
    return re.sub(r"^---\n.*?\n---\n+", "", markdown, count=1, flags=re.S)
