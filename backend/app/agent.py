"""Agent (subscription): a coding agent the person signed in to themselves (Claude Code, Codex, OpenCode) answers the
chat job instead of an API (Kristian 2026-12-11: "mir geht es darum das abo und nicht die API zu nutzen").

Pattern from SolidCraft (docs/design/in-app-agent-chat.md): Docs speaks ACP (Agent Client Protocol, JSON-RPC 2.0 over
stdin/stdout) with the agent. Docs holds no key: the agent keeps its own login in its home folder (~/.claude, ~/.codex,
…). It gets no file system and no terminal from Docs, and its own shell, file, web and sub-agent tools are switched off
(Kristian 2026-12-11: "Ja, beide einschränken"): Claude Code per session (CLAUDE_DISALLOWED), Codex and OpenCode by
fixed configuration files written before every start (`agent_proc.write_restrictions`); Codex's session mode is
checked here. Every permission request that is not for a tool of Docs' own MCP server is refused. With `mcp` on it
gets Docs' MCP server (as the asking person, with a short-lived agent token) and nothing else. Where Docs cannot
confirm a restriction (unknown adapter version, a tool still offered), Administration › AI warns (`agent_proc.check`).

Where the agent runs (S4):
- DOCS_AGENT_SOCKET set (Compose, profile `agent`): in its own container without Docs' data, database or network to
  Docs. Docs asks the relay there (`agent_relay`) over a Unix socket to start one of the fixed commands; the agent
  reaches Docs' MCP endpoint through a second socket that takes only agent tokens.
- otherwise (development, Windows without Docker): as a child process of Docs with its home in DOCS_DATA_DIR/agent.
  Less isolated: next to Docs' data, with only the restrictions above between them. Logged as a warning.

The agent packages are not part of Docs (the Claude Agent SDK is under Anthropic's own terms): the administration
installs them from Administration › AI, which runs only the fixed commands of `agent_proc.AGENTS`. The same page shows their
output in a small terminal and takes typed input (the login code).
"""
import json
import logging
import os
import queue
import re
import threading
import time
from pathlib import Path

from . import agent_proc
from . import schemas as s
from .agent_proc import AGENTS, NotAllowed
from .agent_relay import RelayDown, RemoteProcess, remote_info
from .commands import CommandError, Context, command
from .config import settings

log = logging.getLogger("docs.agent")

CLAUDE_DISALLOWED = ["Bash", "BashOutput", "KillShell", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep",
                     "WebFetch", "WebSearch", "Task", "TodoWrite", "Skill", "SlashCommand"]


def home() -> Path:
    """Home of the in-process agent (fallback without the agent container)."""
    return settings.data_dir / "agent"


def relay_socket() -> str:
    """The relay of the agent container (DOCS_AGENT_SOCKET); empty = the agent runs inside Docs."""
    return os.environ.get("DOCS_AGENT_SOCKET", "").strip()


_warned = False


def _warn_in_process() -> None:
    global _warned
    if not _warned:
        _warned = True
        log.warning("The agent runs inside the Docs process, next to its data folder (less isolated). In Compose, use the "
                    "profile 'agent' (its own container, DOCS_AGENT_SOCKET).")


def _local_mcp_url() -> str:
    return os.environ.get("DOCS_INTERNAL_URL", f"http://127.0.0.1:{os.environ.get('DOCS_INTERNAL_PORT', '8080')}") + "/mcp/"


def start(agent: str, action: str, on_out, on_err, on_exit, pty: bool = False):
    """Start a fixed command (agent + action by name): through the relay of the agent container, else in-process.
    Raises NotAllowed (not in the list), FileNotFoundError (not installed), RelayDown (container not running)."""
    path = relay_socket()
    if path:
        return RemoteProcess(path, agent, action, on_out, on_err, on_exit, pty=pty)
    _warn_in_process()
    proc = agent_proc.Process(agent_proc.argv(agent, action), home(), on_out, on_err, on_exit, pty=pty, cwd=home() / "home")
    proc.cwd, proc.mcp_url = str(home() / "home"), _local_mcp_url()
    return proc


def info(agent: str) -> dict:
    """Installed agents, Node.js, version; `isolated` (own container) and `reachable` (its relay answers)."""
    path = relay_socket()
    if path:
        try:
            return {**remote_info(path, agent), "isolated": True, "reachable": True}
        except (RelayDown, FileNotFoundError, NotAllowed) as exc:
            log.warning("agent relay: %s", exc)
            return {"node": False, "installed": {k: False for k in AGENTS}, "runnable": False, "version": None,
                    "isolated": True, "reachable": False, "restricted": False, "restriction_note": "unreachable", "restriction_detail": ""}
    return {**agent_proc.info(agent, home()), "isolated": False, "reachable": True}


def selected(job: str = "chat") -> dict:
    """Agent of a job (chat or ask): Administration › AI (protocol agent) over DOCS_AGENT. `id` is the entry of AGENTS that
    is started; `name` is "custom" when DOCS_AGENT_COMMAND replaces it (only from Compose, never from the web page)."""
    from . import ai
    c = ai.config(job)
    if c["protocol"] != "agent":  # agent status page: whichever job uses the agent
        c = next((x for x in (ai.config(j) for j in ai.AGENT_JOBS) if x["protocol"] == "agent"), c)
    name = c.get("agent") or os.environ.get("DOCS_AGENT", "claude")
    if name not in AGENTS:
        name = "claude"
    a = dict(AGENTS[name])
    return {"id": name, "name": "custom" if agent_proc.custom_command() else name, "model": c.get("model", ""),
            "mcp": bool(c.get("agent_mcp")), **a}


# --- ACP client ---------------------------------------------------------------------------------------------

class AcpError(Exception):
    pass


class Acp:
    """One agent process; requests are serialised (one prompt at a time)."""

    def __init__(self, agent: dict):
        self.agent = agent
        self.next_id = 0
        self.lock = threading.Lock()
        self.replies: dict[int, queue.Queue] = {}
        self.chunks: dict[str, list[str]] = {}
        self.tool_calls: dict[str, dict] = {}  # what the agent reported about each tool call (for permission requests)
        self.stderr: list[str] = []
        self._buf = b""
        self._err_buf = b""
        self._send_lock = threading.Lock()
        self.stopped = False
        try:
            self.proc = start(agent["id"], "run", self._out, self._err, self._exit)
        except FileNotFoundError as exc:
            raise AcpError(f"{exc} (Administration › AI › Agent: Install).") from exc
        except RelayDown as exc:
            raise AcpError(f"{exc} Start the agent container (Compose profile agent).") from exc
        except (NotAllowed, OSError) as exc:
            raise AcpError(f"The agent could not be started: {exc}") from exc
        self.cwd, self.mcp_url = self.proc.cwd, self.proc.mcp_url
        init = self.call("initialize", {"protocolVersion": 1, "clientInfo": {"name": "docs", "title": "Docs", "version": "0.1"},
                                        "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}}, timeout=120)
        self.caps = init.get("agentCapabilities", {}) if isinstance(init, dict) else {}

    def alive(self) -> bool:
        return not self.stopped and self.proc.alive()

    def _send(self, msg: dict) -> None:
        with self._send_lock:
            self.proc.write((json.dumps(msg) + "\n").encode())

    def _err(self, data: bytes) -> None:
        self._err_buf += data
        *lines, self._err_buf = self._err_buf.split(b"\n")
        self.stderr = (self.stderr + [x.decode(errors="replace").rstrip() for x in lines])[-40:]

    def _out(self, data: bytes) -> None:
        self._buf += data
        *lines, self._buf = self._buf.split(b"\n")
        for raw in lines:
            if raw.strip():
                self._line(raw)

    def _exit(self, code: int | None) -> None:
        self.stopped = True
        if self._err_buf:
            self._err(b"\n")
        for q in list(self.replies.values()):
            q.put({"error": {"message": "The agent stopped. " + " ".join(self.stderr[-3:])}})

    def _line(self, raw: bytes) -> None:
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        if "id" in msg and ("result" in msg or "error" in msg) and "method" not in msg:
            q = self.replies.get(msg["id"])
            if q:
                q.put(msg)
        elif msg.get("method") == "session/update":
            p = msg.get("params", {})
            u = p.get("update", {})
            if u.get("sessionUpdate") == "agent_message_chunk" and (u.get("content") or {}).get("type") == "text":
                self.chunks.setdefault(p.get("sessionId", ""), []).append(u["content"]["text"])
            elif u.get("sessionUpdate") in ("tool_call", "tool_call_update") and isinstance(u.get("toolCallId"), str):
                seen = self.tool_calls.setdefault(u["toolCallId"], {})
                seen.update({k: u[k] for k in ("title", "kind", "rawInput", "name", "_meta") if u.get(k) not in (None, "")})
                while len(self.tool_calls) > 500:
                    self.tool_calls.pop(next(iter(self.tool_calls)))
        elif "id" in msg and msg.get("method"):
            self._answer(msg)

    def _answer(self, msg: dict) -> None:
        """Requests from the agent. Permissions: only tools of Docs' own MCP server (exactly the server named "docs" and
        a tool it offers); everything else (the agent's shell, file edits, web, more rights) is refused. Files and a
        terminal are not offered."""
        if msg["method"] == "session/request_permission":
            p = msg.get("params", {})
            call = p.get("toolCall") if isinstance(p.get("toolCall"), dict) else {}
            cid = call.get("toolCallId")
            seen = self.tool_calls.get(cid) if isinstance(cid, str) else None
            allow = bool(self.agent.get("mcp")) and docs_tool(call, seen)
            opt = next((o for o in p.get("options", []) if o.get("kind") == ("allow_once" if allow else "reject_once")), None)
            outcome = {"outcome": "selected", "optionId": opt["optionId"]} if opt else {"outcome": "cancelled"}
            self._send({"jsonrpc": "2.0", "id": msg["id"], "result": {"outcome": outcome}})
        else:
            self._send({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "Docs offers no files and no terminal."}})

    def call(self, method: str, params: dict, timeout: float = 600):
        self.next_id += 1
        rid = self.next_id
        q: queue.Queue = queue.Queue()
        self.replies[rid] = q
        try:
            self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
            msg = q.get(timeout=timeout)
        except queue.Empty as exc:
            raise AcpError(f"The agent did not answer {method} within {int(timeout)} s.") from exc
        finally:
            self.replies.pop(rid, None)
        if "error" in msg:
            err = msg["error"] or {}
            if err.get("code") == -32000 or "auth" in str(err.get("message", "")).lower():
                raise AcpError("The agent is not signed in (Administration › AI › Agent: Sign in).")
            raise AcpError(f"Agent: {err.get('message', err)}")
        return msg.get("result")

    def prompt(self, system: str, text: str, mcp: list[dict], timeout: float = 600, image_png: bytes | None = None) -> str:
        with self.lock:
            meta: dict[str, object] = {"systemPrompt": {"append": system}} if system else {}
            if self.agent["name"] == "claude":
                meta["claudeCode"] = {"options": {"tools": [], "disallowedTools": CLAUDE_DISALLOWED, "strictMcpConfig": True}}  # no built-in tool (checked live: the agent reports none)
            params = {"cwd": self.cwd, "mcpServers": mcp, "_meta": meta}
            if system and self.agent["name"] != "claude":  # agents without a system prompt field get it in front of the text
                text = f"{system}\n\n---\n\n{text}"
            res = self.call("session/new", params, timeout=120)
            sid = res["sessionId"]
            if self.agent["id"] == "codex":
                self._read_only(sid, res)
            for opt in res.get("configOptions") or []:  # model chosen in Administration › AI, if the agent offers it
                want = self.agent.get("model")
                if opt.get("id") == "model" and want and want != opt.get("currentValue") and any(o.get("value") == want for o in opt.get("options", [])):
                    self.call("session/set_config_option", {"sessionId": sid, "configId": "model", "value": want}, timeout=60)
            self.chunks[sid] = []
            blocks: list[dict] = [{"type": "text", "text": text}]
            if image_png is not None:
                if not (self.caps.get("promptCapabilities") or {}).get("image"):
                    raise AcpError("This agent takes no pictures; use Tesseract or a local model for text recognition.")
                import base64
                blocks.insert(0, {"type": "image", "mimeType": "image/png", "data": base64.b64encode(image_png).decode()})
            self.call("session/prompt", {"sessionId": sid, "prompt": blocks}, timeout=timeout)
            return "".join(self.chunks.pop(sid, [])).strip()

    def _read_only(self, sid: str, res: dict) -> None:
        """Codex: the adapter sets sandbox and approvals per turn from the session mode (default "agent": writes in the
        working folder, approvals reviewed by a model). Docs wants "read-only" (INITIAL_AGENT_MODE), where every edit,
        command or network access comes to Docs as a permission request, and sets it when the session has another."""
        opt = next((o for o in res.get("configOptions") or [] if isinstance(o, dict) and o.get("id") == "mode"), None)
        current = opt.get("currentValue") if opt else (res.get("modes") or {}).get("currentModeId")
        if current != "read-only" and opt and any(isinstance(o, dict) and o.get("value") == "read-only" for o in opt.get("options") or []):
            try:
                got = self.call("session/set_config_option", {"sessionId": sid, "configId": "mode", "value": "read-only"}, timeout=60)
            except AcpError as exc:
                log.warning("agent: could not switch Codex to read-only: %s", exc)
            else:
                new = next((o for o in (got or {}).get("configOptions") or [] if isinstance(o, dict) and o.get("id") == "mode"), None)
                current = new.get("currentValue") if new else "read-only"
        MODE_NOTE[self.agent["id"]] = "" if current == "read-only" else str(current or "?")
        if MODE_NOTE[self.agent["id"]]:
            log.warning("agent: Codex runs in mode %r, not read-only; its edits are not stopped by the sandbox.", current)

    def close(self) -> None:
        if self.alive():
            self.proc.terminate()


MODE_NOTE: dict[str, str] = {}  # agent → the session mode seen when it was not the restricted one
_proc: dict = {"acp": None, "key": None}
_proc_lock = threading.Lock()


def _client(agent: dict) -> Acp:
    key = (agent["id"], tuple(agent_proc.custom_command()), relay_socket(), agent.get("model"), agent.get("mcp"))
    with _proc_lock:
        c = _proc["acp"]
        if c is None or not c.alive() or _proc["key"] != key:
            if c is not None:
                c.close()
            c = Acp(agent)
            _proc.update(acp=c, key=key)
        return c


# How the adapters name a tool of the MCP server "docs": Claude mcp__docs__x, Codex "docs: x" (with server and tool in
# rawInput), OpenCode docs_x; docs.x, docs/x and docs__x as well.
_TOOL_NAMES = (re.compile(r"mcp__docs__([A-Za-z0-9_]+)"), re.compile(r"docs[./:]\s?([A-Za-z0-9_]+)"), re.compile(r"docs__?([A-Za-z0-9_]+)"))
# Kinds of the agent's own tools (ACP ToolKind). A call of these kinds is Docs' only when it names its MCP server.
_OWN_KINDS = {"execute", "edit", "delete", "move", "read", "search", "fetch"}


def docs_tool(call: dict, seen: dict | None = None) -> bool:
    """True when a tool call (with what the agent reported about it before, `seen`) is a tool of the MCP server "docs"
    exactly. A call that names its MCP server in rawInput (Codex) must name "docs" and one of its tools; a shell,
    file or web call never counts, whatever its title says."""
    from .commands import REGISTRY
    tools = {n.replace(".", "_") for n in REGISTRY if n != "proposal.decide"}
    call = {**(seen or {}), **{k: v for k, v in call.items() if v not in (None, "")}}
    raw = call.get("rawInput")
    if isinstance(raw, dict) and ("server" in raw or "serverName" in raw):
        return raw.get("server", raw.get("serverName")) == "docs" and isinstance(raw.get("tool"), str) and raw["tool"] in tools
    if call.get("kind") in _OWN_KINDS:
        return False
    # OpenCode titles a request with its input (a search query, a URL, a command): such a title names no tool
    inputs = {v.strip() for v in raw.values() if isinstance(v, str)} if isinstance(raw, dict) else set()
    title = call.get("title")
    names = [None if isinstance(title, str) and title.strip() in inputs else title, call.get("toolName"), call.get("name")]
    meta = call.get("_meta") or {}
    for v in meta.values():
        if isinstance(v, dict):
            names.append(v.get("toolName"))
    for n in names:
        if not isinstance(n, str):
            continue
        for pattern in _TOOL_NAMES:
            hit = pattern.fullmatch(n.strip())
            if hit and hit.group(1) in tools:
                return True
    return False


def ask(system: str, text: str, user_id: str | None = None, job: str = "chat", image_png: bytes | None = None) -> str:
    """A text job through the agent. With MCP on and a person asking, the agent may use Docs' tools with that person's
    rights through a short-lived agent token. That token acts as an agent everywhere (MCP and REST): `propose` tools
    become proposals a person confirms, other write tools run directly, people-only tools are refused. Without a
    person: no tools."""
    agent = selected(job)
    mcp, token = [], None
    try:
        client = _client(agent)
        if agent["mcp"] and user_id is not None and image_png is None:
            if client.mcp_url:  # in the agent container: Docs' agent-only MCP socket, passed on by the relay
                from . import auth, db
                with db.SessionLocal() as session:
                    token = auth.make_session(session, user_id, kind="agent", seconds=auth.AGENT_SECONDS)
                    session.commit()
                mcp = [{"type": "http", "name": "docs", "url": client.mcp_url, "headers": [{"name": "Authorization", "value": f"Bearer {token}"}]}]
            else:
                log.warning("Docs' tools for the agent are on, but the agent container has no MCP socket (DOCS_AGENT_MCP_SOCKET).")
        return client.prompt(system, text, mcp, image_png=image_png)
    except (OSError, BrokenPipeError) as exc:
        raise AcpError(f"The agent could not be started: {exc}") from exc
    finally:
        if token:
            from . import auth, db
            with db.SessionLocal() as session:
                auth.end_session(session, token)
                session.commit()


# --- the terminal of Administration › AI ------------------------------------------------------------------------------

class Terminal:
    """One fixed command at a time; output is kept for the page, input goes to the process (the login code)."""

    def __init__(self):
        self.proc = None
        self.out = ""
        self.action = ""
        self.started = 0.0
        self.pty = False
        self.lock = threading.Lock()

    def running(self) -> bool:
        return self.proc is not None and self.proc.alive()

    def start(self, agent: str, action: str) -> None:
        with self.lock:
            if self.running():
                raise CommandError("A command is still running; stop it first.", 409)
            try:
                line = agent_proc.argv(agent, action)
            except NotAllowed as exc:
                raise CommandError(str(exc)) from exc
            # a terminal (pty) in the agent container and on Linux/macOS; Windows: pipes, most logins still print the
            # link and read the code from stdin
            self.pty = bool(relay_socket()) or os.name != "nt"
            self.out, self.action, self.started = f"$ {' '.join(line)}\n", action, time.time()
            try:
                self.proc = start(agent, action, self._add, None, self._done, pty=self.pty)
            except FileNotFoundError as exc:
                self.out += f"{exc}\n"
                raise CommandError(f"{line[0]} is not installed.", 409) from exc
            except RelayDown as exc:
                self.out += f"{exc}\n"
                raise CommandError("The agent container does not answer. Start it with the Compose profile agent.", 503,
                                   code="agent_down") from exc

    def _add(self, data: bytes) -> None:
        self.out = (self.out + data.decode(errors="replace"))[-60000:]

    def _done(self, code: int | None) -> None:
        self.out += f"\n[{'fertig' if code == 0 else f'Ende mit Code {code}'}]\n"

    def write(self, text: str) -> None:
        if self.proc is None or not self.running():
            raise CommandError("No command is running.", 409)
        try:
            self.proc.write((text + ("\r" if self.pty else "\n")).encode())
        except OSError as exc:
            raise CommandError("The command has ended.", 409) from exc

    def stop(self) -> None:
        if self.proc is not None and self.running():
            self.proc.terminate()


TERM = Terminal()


# --- commands ---------------------------------------------------------------------------------------------------

class AgentOut(s.BaseModel):
    agent: str
    agents: dict
    node: bool = s.Field(description="Node.js/npm available (needed to install)")
    installed: bool
    version: str | None = None
    terminal: dict
    isolated: bool = s.Field(False, description="The agent runs in its own container (Compose profile agent), not inside Docs")
    reachable: bool = s.Field(True, description="With its own container: the container answers")
    restricted: bool = s.Field(False, description="Docs confirmed that the agent has no shell, file, web or sub-agent tools of its own, only Docs' MCP server")
    restriction_note: str = s.Field("", description="Why not: custom (own command), not_installed, unreachable, version (not checked), check_failed, tools (still offered), mode (Codex not read-only)")
    restriction_detail: str = s.Field("", description="The version, the tools still offered or the mode")


class AgentActionIn(s.BaseModel):
    agent: str = s.Field("claude", description="claude | codex | opencode")
    action: str = s.Field(description="install | login | logout | status | stop")


class TerminalIn(s.BaseModel):
    text: str = s.Field(description="Typed input, e.g. the login code; a newline is added")


def _term() -> dict:
    return {"action": TERM.action, "running": TERM.running(), "output": TERM.out}


@command("agent.status", "Agent (subscription): installed, version, terminal output", input=s.Empty, output=AgentOut, method="GET", path="/agent", admin=True, people_only=True)
def agent_status(ctx: Context, p: s.Empty) -> AgentOut:
    a = selected()
    i = info(a["id"])
    agents = {k: {"label": v["label"], "models": v["models"], "installed": bool(i["installed"].get(k))} for k, v in AGENTS.items()}
    restricted, note, detail = bool(i.get("restricted")), str(i.get("restriction_note", "")), str(i.get("restriction_detail", ""))
    if restricted and MODE_NOTE.get(a["id"]):
        restricted, note, detail = False, "mode", MODE_NOTE[a["id"]]
    return AgentOut(agent=a["name"], agents=agents, node=i["node"], installed=i["runnable"], version=i["version"], terminal=_term(),
                    isolated=i["isolated"], reachable=i["reachable"], restricted=restricted, restriction_note=note, restriction_detail=detail)


class TermOut(s.BaseModel):
    action: str
    running: bool
    output: str


@command("agent.terminal", "Output of the agent command running in the page's terminal", input=s.Empty, output=TermOut,
         method="GET", path="/agent/terminal", admin=True, people_only=True)
def agent_terminal(ctx: Context, p: s.Empty) -> TermOut:
    return TermOut(**_term())


@command("agent.action", "Run a fixed agent command (install, sign in, sign out, status) in the page's terminal", input=AgentActionIn,
         output=AgentOut, method="POST", path="/agent/action", kind="write", admin=True, people_only=True)
def agent_action(ctx: Context, p: AgentActionIn) -> AgentOut:
    if p.agent not in AGENTS or p.action not in ("install", "login", "logout", "status", "stop"):
        raise CommandError("agent: claude, codex, opencode; action: install, login, logout, status, stop")
    if p.action == "stop":
        TERM.stop()
    else:
        TERM.start(p.agent, p.action)
        if p.action in ("install", "login", "logout"):
            with _proc_lock:  # a new login or version: start the agent afresh on the next request
                if _proc["acp"] is not None:
                    _proc["acp"].close()
                _proc.update(acp=None, key=None)
    from .auditlog import audit
    audit(ctx.session, ctx.actor, "agent", None, {"agent": p.agent, "action": p.action})
    return agent_status(ctx, s.Empty())


@command("agent.input", "Type into the running agent command (e.g. the login code)", input=TerminalIn, output=TermOut,
         method="POST", path="/agent/input", kind="write", admin=True, people_only=True)
def agent_input(ctx: Context, p: TerminalIn) -> TermOut:
    TERM.write(p.text.replace("\r", "").replace("\n", ""))
    time.sleep(0.3)
    return TermOut(**_term())


