"""Agent (subscription): a coding agent the person signed in to themselves (Claude Code, Codex, OpenCode) answers the
chat job instead of an API (Kristian 2026-12-11: "mir geht es darum das abo und nicht die API zu nutzen").

Pattern from SolidCraft (docs/design/in-app-agent-chat.md): Docs starts the agent as a child process and speaks ACP
(Agent Client Protocol, JSON-RPC 2.0 over stdin/stdout). Docs holds no key: the agent keeps its own login in
DOCS_DATA_DIR/agent/home (~/.claude, ~/.codex, …). It gets no file system and no terminal from Docs; its own shell,
file and web tools are switched off; with `mcp` on it gets Docs' MCP server (as the asking person) and nothing else.

The agent packages are not part of Docs (the Claude Agent SDK is under Anthropic's own terms): the administration
installs them from Settings › AI, which runs only the fixed commands below, into DOCS_DATA_DIR/agent. The same page
shows their output in a small terminal and takes typed input (the login code).
"""
import json
import logging
import os
import queue
import re
import shlex
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import schemas as s
from .commands import CommandError, Context, command
from .config import settings

log = logging.getLogger("docs.agent")

# Fixed commands per agent. Nothing else is ever run from the web page.
AGENTS = {
    "claude": {
        "label": "Claude Code (Claude-Abo)",
        "packages": ["@agentclientprotocol/claude-agent-acp@>=0.117.0 <1.0.0"],
        "run": ["claude-agent-acp"],
        "login": ["claude-agent-acp", "--cli", "auth", "login", "--claudeai"],
        "logout": ["claude-agent-acp", "--cli", "auth", "logout"],
        "status": ["claude-agent-acp", "--cli", "auth", "status", "--text"],
        "model_env": "",
        "models": ["", "haiku", "sonnet", "opus", "fable"],  # the adapter's model choices (session config option)
    },
    "codex": {
        "label": "Codex (ChatGPT-Abo)",
        "packages": ["@agentclientprotocol/codex-acp@^2.13.0"],
        "run": ["codex-acp"],
        "login": ["codex-acp", "cli", "login", "--device-auth"],
        "logout": ["codex-acp", "cli", "logout"],
        "status": ["codex-acp", "cli", "login", "status"],
        "model_env": "",
        "models": [""],
    },
    "opencode": {
        "label": "OpenCode (eigene Anbieter-Logins)",
        "packages": ["opencode-ai@^1.19.6"],
        "run": ["opencode", "acp"],
        "login": ["opencode", "auth", "login"],
        "logout": ["opencode", "auth", "logout"],
        "status": ["opencode", "auth", "list"],
        "model_env": "",
        "models": [""],
    },
}
CLAUDE_DISALLOWED = ["Bash", "BashOutput", "KillShell", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep",
                     "WebFetch", "WebSearch", "Task", "TodoWrite", "Skill", "SlashCommand"]


def home() -> Path:
    return settings.data_dir / "agent"


def _env(extra: dict | None = None) -> dict:
    """Environment of every agent process: its own HOME and npm prefix in the data folder, nothing from Docs."""
    h = home()
    (h / "home").mkdir(parents=True, exist_ok=True)
    (h / "npm").mkdir(parents=True, exist_ok=True)
    bin_dir = h / "npm" / ("" if os.name == "nt" else "bin")
    keep = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT", "COMSPEC", "PATHEXT", "TEMP", "TMP",
                                                          "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS")}
    env = {**keep, "HOME": str(h / "home"), "USERPROFILE": str(h / "home"), "NPM_CONFIG_PREFIX": str(h / "npm"),
           "NPM_CONFIG_UPDATE_NOTIFIER": "false", "DISABLE_AUTOUPDATER": "1", "TERM": "xterm-256color", "NO_COLOR": "1"}
    env["PATH"] = os.pathsep.join([str(bin_dir), keep.get("PATH", "")])
    for name in filter(None, (x.strip() for x in os.environ.get("DOCS_AGENT_PASS_ENV", "").split(","))):  # set by the admin in Compose
        if name in os.environ and not name.startswith("DOCS_"):
            env[name] = os.environ[name]
    return {**env, **(extra or {})}


def which(cmd: str) -> str | None:
    return shutil.which(cmd, path=_env()["PATH"])


def selected(job: str = "chat") -> dict:
    """Agent of a job (chat or ask): Settings › AI (protocol agent) over DOCS_AGENT / DOCS_AGENT_COMMAND."""
    from . import ai
    c = ai.config(job)
    if c["protocol"] != "agent":  # agent status page: whichever job uses the agent
        c = next((x for x in (ai.config(j) for j in ai.AGENT_JOBS) if x["protocol"] == "agent"), c)
    name = c.get("agent") or os.environ.get("DOCS_AGENT", "claude")
    custom = os.environ.get("DOCS_AGENT_COMMAND", "").strip()  # only from Compose, never from the web page
    a = dict(AGENTS.get(name, AGENTS["claude"]))
    if custom:
        a["run"] = shlex.split(custom)
        name = "custom"
    return {"name": name, "model": c.get("model", ""), "mcp": bool(c.get("agent_mcp")), **a}


# --- ACP client ---------------------------------------------------------------------------------------------

class AcpError(Exception):
    pass


class Acp:
    """One agent process; requests are serialised (one prompt at a time)."""

    def __init__(self, agent: dict):
        exe = which(agent["run"][0])
        if not exe:
            raise AcpError(f"{agent['run'][0]} is not installed (Settings › AI › Agent: Install).")
        extra = {agent["model_env"]: agent["model"]} if agent.get("model_env") and agent.get("model") else {}
        self.proc = subprocess.Popen([exe, *agent["run"][1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     env=_env(extra), cwd=str(home()), bufsize=0)
        self.agent = agent
        self.next_id = 0
        self.lock = threading.Lock()
        self.replies: dict[int, queue.Queue] = {}
        self.chunks: dict[str, list[str]] = {}
        self.stderr: list[str] = []
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._read_err, daemon=True).start()
        init = self.call("initialize", {"protocolVersion": 1, "clientInfo": {"name": "docs", "title": "Docs", "version": "0.1"},
                                        "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}, "terminal": False}}, timeout=120)
        self.caps = init.get("agentCapabilities", {}) if isinstance(init, dict) else {}

    def alive(self) -> bool:
        return self.proc.poll() is None

    def _send(self, msg: dict) -> None:
        self.proc.stdin.write((json.dumps(msg) + "\n").encode())
        self.proc.stdin.flush()

    def _read_err(self) -> None:
        for line in self.proc.stderr:
            self.stderr = (self.stderr + [line.decode(errors="replace").rstrip()])[-40:]

    def _read(self) -> None:
        for raw in self.proc.stdout:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            if "id" in msg and ("result" in msg or "error" in msg) and "method" not in msg:
                q = self.replies.get(msg["id"])
                if q:
                    q.put(msg)
            elif msg.get("method") == "session/update":
                p = msg.get("params", {})
                u = p.get("update", {})
                if u.get("sessionUpdate") == "agent_message_chunk" and (u.get("content") or {}).get("type") == "text":
                    self.chunks.setdefault(p.get("sessionId", ""), []).append(u["content"]["text"])
            elif "id" in msg and msg.get("method"):
                self._answer(msg)
        for q in self.replies.values():
            q.put({"error": {"message": "The agent stopped. " + " ".join(self.stderr[-3:])}})

    def _answer(self, msg: dict) -> None:
        """Requests from the agent. Permissions: only tools of Docs' own MCP server (exactly the server named "docs" and
        a tool it offers); files, shell and web are not offered."""
        if msg["method"] == "session/request_permission":
            p = msg.get("params", {})
            allow = bool(self.agent.get("mcp")) and docs_tool(p.get("toolCall") or {})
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
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        try:
            msg = q.get(timeout=timeout)
        except queue.Empty as exc:
            raise AcpError(f"The agent did not answer {method} within {int(timeout)} s.") from exc
        finally:
            self.replies.pop(rid, None)
        if "error" in msg:
            err = msg["error"] or {}
            if err.get("code") == -32000 or "auth" in str(err.get("message", "")).lower():
                raise AcpError("The agent is not signed in (Settings › AI › Agent: Sign in).")
            raise AcpError(f"Agent: {err.get('message', err)}")
        return msg.get("result")

    def prompt(self, system: str, text: str, mcp: list[dict], timeout: float = 600, image_png: bytes | None = None) -> str:
        with self.lock:
            meta = {"systemPrompt": {"append": system}} if system else {}
            if self.agent["name"] == "claude":
                meta["claudeCode"] = {"options": {"tools": [], "disallowedTools": CLAUDE_DISALLOWED, "strictMcpConfig": True}}  # no built-in tool (checked live: the agent reports none)
            params = {"cwd": str(home() / "home"), "mcpServers": mcp, "_meta": meta}
            if system and self.agent["name"] != "claude":  # agents without a system prompt field get it in front of the text
                text = f"{system}\n\n---\n\n{text}"
            res = self.call("session/new", params, timeout=120)
            sid = res["sessionId"]
            for opt in res.get("configOptions") or []:  # model chosen in Settings › AI, if the agent offers it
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

    def close(self) -> None:
        if self.alive():
            self.proc.terminate()


_proc: dict = {"acp": None, "key": None}
_proc_lock = threading.Lock()


def _client(agent: dict) -> Acp:
    key = (tuple(agent["run"]), agent.get("model"), agent.get("mcp"))
    with _proc_lock:
        c = _proc["acp"]
        if c is None or not c.alive() or _proc["key"] != key:
            if c is not None:
                c.close()
            c = Acp(agent)
            _proc.update(acp=c, key=key)
        return c


_TOOL_NAMES = (re.compile(r"mcp__docs__([A-Za-z0-9_]+)"), re.compile(r"docs[./:]([A-Za-z0-9_]+)"), re.compile(r"docs__([A-Za-z0-9_]+)"))


def docs_tool(call: dict) -> bool:
    """True when a tool call names a tool of the MCP server "docs" exactly (mcp__docs__x, docs.x, docs/x, docs:x)."""
    from .commands import REGISTRY
    tools = {n.replace(".", "_") for n in REGISTRY if n != "proposal.decide"}
    names = [call.get("title"), call.get("toolName"), call.get("name")]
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
    rights through a short-lived agent token (proposals only, also over REST). Without a person: no tools."""
    agent = selected(job)
    mcp, token = [], None
    if agent["mcp"] and user_id is not None and image_png is None:
        from . import auth, db
        with db.SessionLocal() as session:
            token = auth.make_session(session, user_id, kind="agent", seconds=auth.AGENT_SECONDS)
            session.commit()
        url = os.environ.get("DOCS_INTERNAL_URL", f"http://127.0.0.1:{os.environ.get('DOCS_INTERNAL_PORT', '8080')}") + "/mcp/"
        mcp = [{"type": "http", "name": "docs", "url": url, "headers": [{"name": "Authorization", "value": f"Bearer {token}"}]}]
    try:
        return _client(agent).prompt(system, text, mcp, image_png=image_png)
    except (OSError, BrokenPipeError) as exc:
        raise AcpError(f"The agent could not be started: {exc}") from exc
    finally:
        if token:
            from . import auth, db
            with db.SessionLocal() as session:
                auth.end_session(session, token)
                session.commit()


# --- the terminal of Settings › AI ------------------------------------------------------------------------------

class Terminal:
    """One fixed command at a time; output is kept for the page, input goes to the process (the login code)."""

    def __init__(self):
        self.proc = None
        self.out = ""
        self.action = ""
        self.started = 0.0
        self.fd = None

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, action: str, argv: list[str]) -> None:
        if self.running():
            raise CommandError("A command is still running; stop it first.", 409)
        exe = which(argv[0])
        if not exe:
            raise CommandError(f"{argv[0]} is not installed.", 409)
        self.out, self.action, self.started = f"$ {' '.join(argv)}\n", action, time.time()
        if os.name != "nt":
            import pty
            master, slave = pty.openpty()
            self.proc = subprocess.Popen([exe, *argv[1:]], stdin=slave, stdout=slave, stderr=slave, env=_env(), cwd=str(home() / "home"),
                                         start_new_session=True, close_fds=True)
            os.close(slave)
            self.fd = master
            threading.Thread(target=self._pump_pty, daemon=True).start()
        else:  # Windows: no terminal; most logins still print the link and read the code from stdin
            self.proc = subprocess.Popen([exe, *argv[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         env=_env(), cwd=str(home() / "home"))
            self.fd = None
            threading.Thread(target=self._pump_pipe, daemon=True).start()

    def _add(self, data: bytes) -> None:
        self.out = (self.out + data.decode(errors="replace"))[-60000:]

    def _pump_pty(self) -> None:
        while True:
            try:
                data = os.read(self.fd, 4096)
            except OSError:
                break
            if not data:
                break
            self._add(data)
        self._done()

    def _pump_pipe(self) -> None:
        for chunk in iter(lambda: self.proc.stdout.read1(4096), b""):
            self._add(chunk)
        self._done()

    def _done(self) -> None:
        code = self.proc.wait() if self.proc else None
        self.out += f"\n[{'fertig' if code == 0 else f'Ende mit Code {code}'}]\n"

    def write(self, text: str) -> None:
        if not self.running():
            raise CommandError("No command is running.", 409)
        if self.fd is not None:
            os.write(self.fd, (text + "\r").encode())
        else:
            self.proc.stdin.write((text + "\n").encode())
            self.proc.stdin.flush()

    def stop(self) -> None:
        if self.running():
            self.proc.terminate()


TERM = Terminal()


def install_argv(agent: dict) -> list[str]:
    return ["npm", "install", "--global", "--no-audit", "--no-fund", *agent["packages"]]


# --- commands ---------------------------------------------------------------------------------------------------

class AgentOut(s.BaseModel):
    agent: str
    agents: dict
    node: bool = s.Field(description="Node.js/npm available (needed to install)")
    installed: bool
    version: str | None = None
    terminal: dict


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
    exe = which(a["run"][0])
    version = None
    if exe:
        try:
            version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20, env=_env()).stdout.strip()[:80] or None
        except (OSError, subprocess.TimeoutExpired):
            version = None
    agents = {k: {"label": v["label"], "models": v["models"], "installed": bool(which(v["run"][0]))} for k, v in AGENTS.items()}
    return AgentOut(agent=a["name"], agents=agents, node=bool(which("npm")), installed=bool(exe), version=version, terminal=_term())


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
    a = AGENTS[p.agent]
    if p.action == "stop":
        TERM.stop()
    else:
        TERM.start(p.action, install_argv(a) if p.action == "install" else a[p.action])
        if p.action in ("install", "login", "logout"):
            with _proc_lock:  # a new login or version: start the agent afresh on the next request
                if _proc["acp"] is not None:
                    _proc["acp"].close()
                _proc.update(acp=None, key=None)
    from .service import audit
    audit(ctx.session, ctx.actor, "agent", None, {"agent": p.agent, "action": p.action})
    return agent_status(ctx, s.Empty())


@command("agent.input", "Type into the running agent command (e.g. the login code)", input=TerminalIn, output=TermOut,
         method="POST", path="/agent/input", kind="write", admin=True, people_only=True)
def agent_input(ctx: Context, p: TerminalIn) -> TermOut:
    TERM.write(p.text.replace("\r", "").replace("\n", ""))
    time.sleep(0.3)
    return TermOut(**_term())


