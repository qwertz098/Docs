"""The agent skill (skills/docs; Kristian 2026-12-12: „… ein Skill für einen Agenten, dass der dann passend mit unserem Tool
interagieren kann und liefer das dann über MCP mit aus.“): its front matter is valid, every tool it names exists under
its MCP name, the tool tables say the right kind and limits, and it is delivered as MCP resources, the prompt
`docs_skill`, the command `agent.skill`, the ZIP download and into the agents' home."""
import base64
import io
import json
import re
import zipfile
from pathlib import Path

import pytest

API = "/api/v1"
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "docs"
MCP_HEAD = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Host": "localhost",
            "MCP-Protocol-Version": "2025-11-25"}


def _files() -> dict[str, str]:
    return {p.relative_to(SKILL).as_posix(): p.read_text(encoding="utf-8") for p in sorted(SKILL.rglob("*.md"))}


def _registry():
    from app import main  # noqa: F401  (registers every command)
    from app.commands import REGISTRY
    return REGISTRY


# --- the files ------------------------------------------------------------------------------------------------------

def test_front_matter_is_valid():
    from app import skill_files
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    fm = skill_files.front_matter(text)
    assert set(fm) == {"name", "description"}, fm
    assert fm["name"] == "docs" == SKILL.name and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fm["name"]) and len(fm["name"]) <= 64
    assert 50 < len(fm["description"]) < 1024 and "<" not in fm["description"] and ">" not in fm["description"]
    assert len(text.splitlines()) < 300, "keep SKILL.md short; details belong in references/"


def test_skill_md_names_every_reference_and_they_exist():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    named = set(re.findall(r"references/([a-z0-9-]+\.md)", text))
    have = {p.name for p in (SKILL / "references").glob("*.md")}
    assert named == have, (named, have)
    for name, body in _files().items():  # references point to each other by their file name only
        for ref in re.findall(r"\b([a-z0-9-]+\.md)\b", body):
            assert ref in have or ref in ("SKILL.md",), (name, ref)


def _field_names(registry) -> set[str]:
    """Every field of every command's input and output model, nested models included."""
    from pydantic import BaseModel
    seen: set[type] = set()
    out: set[str] = set()

    def walk(model) -> None:
        if not isinstance(model, type) or not issubclass(model, BaseModel) or model in seen:
            return
        seen.add(model)
        for name, f in model.model_fields.items():
            out.add(name)
            for arg in getattr(f.annotation, "__args__", ()) or ():
                walk(arg)
                for inner in getattr(arg, "__args__", ()) or ():
                    walk(inner)
            walk(f.annotation)
    for c in registry.values():
        walk(c.input)
        walk(c.output)
    return out


def _error_codes() -> set[str]:
    codes: set[str] = set()
    for f in (ROOT / "backend" / "app").glob("*.py"):
        codes |= set(re.findall(r"""code=["']([a-z_]+)["']""", f.read_text(encoding="utf-8")))
        codes |= set(re.findall(r"""["']code["']\s*:\s*["']([a-z_]+)["']""", f.read_text(encoding="utf-8")))
    return codes


def test_every_tool_the_skill_names_exists_under_its_mcp_name():
    """A backticked word that starts like a tool (`document_…`, `object_…`) must be an MCP tool, a field of a command's
    schema or an error code; a command's dotted name (`document.list`) must be written as the tool (`document_list`)."""
    from app import mcp_server
    registry = _registry()
    tools = {mcp_server.tool_name(n) for n in registry}
    areas = sorted({n.split(".")[0] for n in registry} | {n for n in registry if "." not in n}, key=len, reverse=True)
    known = tools | _field_names(registry) | _error_codes()
    wrong = []
    for name, text in _files().items():
        for line in text.splitlines():  # a dotted name only where the line explains it next to the tool's name
            for token in re.findall(r"`([a-z_]+\.[a-z_]+)`", line):
                if token in registry and f"`{mcp_server.tool_name(token)}`" not in line:
                    wrong.append(f"{name}: `{token}` – write the MCP tool name `{mcp_server.tool_name(token)}`")
        for token in set(re.findall(r"`([^`\n]+)`", text)):
            if not re.fullmatch(r"[a-z][a-z0-9_]*", token):
                continue
            if token in tools:
                continue
            if any(token.startswith(a + "_") for a in areas) and token not in known:
                wrong.append(f"{name}: `{token}` is no tool, field or error code")
    assert not wrong, "\n".join(sorted(wrong))
    # and the main workflows are there by name
    text = "\n".join(_files().values())
    for t in ("document_list", "document_get", "ask", "document_update", "document_apply_suggestions", "document_tag", "object_get",
              "object_cost_save", "document_bank_file", "document_payment_code", "iban_check", "reminder_save", "reply_prepare",
              "shared_inbox_assign", "learned_list", "proposal_list", "agent_skill"):
        assert f"`{t}`" in text, t


def test_the_tool_tables_say_the_right_kind_and_limits():
    from app import mcp_server
    registry = _registry()
    by_tool = {mcp_server.tool_name(n): c for n, c in registry.items()}
    rows = re.findall(r"^\| `([a-z0-9_]+)` \| (read|write|propose) \| ([^|]+) \|", (SKILL / "references" / "tools.md").read_text(encoding="utf-8"), re.M)
    wrong, seen = [], []
    for tool, kind, limits in rows:
        c = by_tool.get(tool)
        if c is None:
            wrong.append(f"{tool}: no such tool")
            continue
        seen.append(tool)
        want = ", ".join(x for x, on in (("people only", c.people_only), ("admins", c.admin), ("shared", c.shared)) if on) or "–"
        if kind != c.kind or limits.strip() != want:
            wrong.append(f"{tool}: {kind} / {limits.strip()} – registry: {c.kind} / {want}")
    missing = sorted(set(by_tool) - set(seen))
    twice = sorted({t for t in seen if seen.count(t) > 1})
    assert not wrong and not missing and not twice, (f"skills/docs/references/tools.md is out of date – wrong: {wrong}, "
                                                     f"missing: {missing}, twice: {twice}")


def test_the_examples_in_skill_md_match_the_kinds():
    """The table "What runs, what becomes a proposal" puts each example under its real kind."""
    from app import mcp_server
    registry = _registry()
    by_tool = {mcp_server.tool_name(n): c for n, c in registry.items()}
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    for label, check in (("read", lambda c: c.kind == "read" and not c.people_only), ("write", lambda c: c.kind == "write" and not c.people_only),
                         ("propose", lambda c: c.kind == "propose" and not c.people_only), ("people only", lambda c: c.people_only)):
        row = re.search(r"^\| " + ("`" + label + "`" if label != "people only" else label) + r" \|.*\|(.*)\|$", text, re.M)
        assert row, label
        for tool in re.findall(r"`([a-z0-9_]+)`", row.group(1)):
            assert check(by_tool[tool]), (label, tool)


# --- delivery ---------------------------------------------------------------------------------------------------------

def test_the_command_lists_and_returns_the_files(client):
    files = _files()
    out = client.get(f"{API}/agent/skill").json()
    assert out["name"] == "docs" and out["description"].startswith("Work with Docs")
    assert [f["path"] for f in out["files"]] == ["SKILL.md", *sorted(n for n in files if n != "SKILL.md")]
    assert all(f["uri"] == "docs://skill/" + f["path"] for f in out["files"])
    for name, text in files.items():
        got = client.get(f"{API}/agent/skill", params={"file": name}).json()
        assert got["content"] == text and got["file"] == name, name
    for bad in ("../README.md", "references/../SKILL.md", "/etc/passwd", "references/nope.md", "SKILL.MD"):
        r = client.get(f"{API}/agent/skill", params={"file": bad})
        assert r.status_code == 404 and r.json()["code"] == "not_found", bad
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(client.get(f"{API}/agent/skill", params={"zip": True}).json()["zip_base64"])))
    assert {n: z.read(n).decode() for n in z.namelist()} == {f"docs/{n}": t for n, t in files.items()}


def test_the_zip_download(client):
    r = client.get(f"{API}/agent/skill.zip")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip" and "docs-skill.zip" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert z.namelist()[0] == "docs/SKILL.md" and {n: z.read(n).decode() for n in z.namelist()} == {f"docs/{n}": t for n, t in _files().items()}
    assert client.get(f"{API}/agent/skill.zip").content == r.content  # the same bytes every time


def test_signed_in_like_every_command(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    client.cookies.clear()
    assert client.get(f"{API}/agent/skill").status_code == 401
    assert client.get(f"{API}/agent/skill.zip").status_code == 401


def _mcp(client, method, params=None, token=None):
    head = {**MCP_HEAD, **({"Authorization": f"Bearer {token}"} if token else {})}
    r = client.post("/mcp/", headers=head, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert r.status_code == 200, r.text
    return r.json()["result"]


@pytest.fixture()
def mcp_client(client, monkeypatch):
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver,localhost")
    return client


def test_mcp_resources_and_prompt(mcp_client):
    files = _files()
    listed = {r["uri"]: r for r in _mcp(mcp_client, "resources/list")["resources"]}
    assert set(listed) == {f"docs://skill/{n}" for n in files}, listed
    assert all(r["mimeType"] == "text/markdown" for r in listed.values())
    for name, text in files.items():
        got = _mcp(mcp_client, "resources/read", {"uri": f"docs://skill/{name}"})["contents"]
        assert got[0]["text"] == text and got[0]["uri"] == f"docs://skill/{name}", name
    prompts = {p["name"]: p for p in _mcp(mcp_client, "prompts/list")["prompts"]}
    assert "docs_skill" in prompts and not prompts["docs_skill"].get("arguments")
    msg = _mcp(mcp_client, "prompts/get", {"name": "docs_skill"})["messages"]
    from app import skill_files
    assert msg[0]["role"] == "user" and msg[0]["content"]["text"] == skill_files.body(files["SKILL.md"])
    assert not msg[0]["content"]["text"].startswith("---")


def test_mcp_tool_and_instructions_also_with_the_ai_token(mcp_client, monkeypatch):
    from app import mcp_server
    token = "ai-tools-token-0123456789abcdef"
    monkeypatch.setenv("DOCS_AI_TOKEN", token)
    init = _mcp(mcp_client, "initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}, token)
    assert init["instructions"] == mcp_server.INSTRUCTIONS and "resources" in init["capabilities"] and "prompts" in init["capabilities"]
    for word in ("docs://skill/SKILL.md", "docs_skill", "agent_skill"):
        assert word in mcp_server.INSTRUCTIONS
    assert len(mcp_server.INSTRUCTIONS) < 700  # it goes into every client's context
    r = _mcp(mcp_client, "tools/call", {"name": "agent_skill", "arguments": {"file": "references/currencies.md"}}, token)
    out = json.loads(r["content"][0]["text"])
    assert out["content"] == _files()["references/currencies.md"]
    # the AI token stays on /mcp: the REST route refuses it
    assert mcp_client.get(f"{API}/agent/skill", headers={"Authorization": f"Bearer {token}"}).json()["code"] == "ai_token_scope"


# --- the agents' home and the packages ---------------------------------------------------------------------------------

def test_the_skill_is_laid_down_in_the_agents_home(tmp_path, monkeypatch):
    from app import agent_proc, skill_files
    monkeypatch.delenv("DOCS_AGENT_RUN_UID", raising=False)
    assert agent_proc.write_skill(tmp_path) == []
    home = tmp_path / "home"
    for name, text in _files().items():
        assert (home / ".claude" / "skills" / "docs" / name).read_text(encoding="utf-8") == text, name
    body = skill_files.body(_files()["SKILL.md"])
    for f in ("CLAUDE.md", "AGENTS.md"):
        got = (home / f).read_text(encoding="utf-8")
        assert got.endswith(body) and got.startswith("<!-- Written by Docs") and "agent_skill" in got.split("-->")[0]
    assert "agent_skill" in (home / ".config" / "opencode" / "AGENTS.md").read_text(encoding="utf-8")
    # written again before every start: an agent's change does not stay
    (home / "AGENTS.md").write_text("changed", encoding="utf-8")
    agent_proc.write_skill(tmp_path)
    assert (home / "AGENTS.md").read_text(encoding="utf-8").endswith(body)


def test_a_file_that_cannot_be_written_never_stops_the_agent(tmp_path, monkeypatch):
    from app import agent_proc
    monkeypatch.delenv("DOCS_AGENT_RUN_UID", raising=False)
    (tmp_path / "home").mkdir()
    (tmp_path / "home" / ".claude").write_text("a file, not a folder", encoding="utf-8")
    failed = agent_proc.write_skill(tmp_path)
    assert failed and all(f.startswith(".claude/") for f in failed)
    assert (tmp_path / "home" / "AGENTS.md").exists()


def test_the_skill_ships_in_the_images_and_the_desktop_app():
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    runtime = docker[docker.index("AS runtime"):docker.index("AS agent")]
    agent = docker[docker.index("AS agent"):]
    assert "COPY skills/docs /app/skills/docs" in runtime and "COPY skills/docs /app/skills/docs" in agent
    assert "backend/app/skill_files.py" in agent
    build = (ROOT / "desktop" / "scripts" / "build_server.py").read_text(encoding="utf-8")
    assert 'shutil.copytree(ROOT / "skills" / "docs", out / "skills" / "docs")' in build
    assert "skills" not in (ROOT / ".dockerignore").read_text(encoding="utf-8")
    # and the layout those copies give is the one skill_files looks for: <app>/../skills/docs
    from app import skill_files
    assert skill_files.root() == SKILL


def test_the_search_rules_in_the_skill_match_the_code():
    """What the skill says about words, prefix, phrases and the hit cap is what search.py and documents.py do."""
    from app import documents, search
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert f"at most {documents.SEARCH_MAX} hits are ranked" in text
    assert "**last word also as a prefix**" in text and '`"words in quotes"`' in text
    assert search.parse("rech kunde") == [(["rech"], False), (["kunde"], True)]
    assert search.parse('"sehr geehrte"') == [(["sehr", "geehrte"], False)]
    assert search.parse("RE-2025-001") == [(["re", "2025", "001"], True)]
