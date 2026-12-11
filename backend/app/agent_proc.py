"""The fixed agent commands and how they are started. Shared by Docs (in-process fallback) and the agent relay
(`app.agent_relay`, its own container); this module imports nothing of Docs, so the agent image carries only it and
the relay.

Only the commands of AGENTS run, chosen by name (agent + action); nothing that comes over a channel is ever turned into
a command line or an environment variable. The one exception is DOCS_AGENT_COMMAND, read from the environment of the
process that starts the agent (Compose, never the web page or the relay channel).
"""
import os
import shlex
import shutil
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path

# Fixed commands per agent. Nothing else is ever run.
AGENTS = {
    "claude": {
        "label": "Claude Code (Claude-Abo)",
        "packages": ["@agentclientprotocol/claude-agent-acp@>=0.117.0 <1.0.0"],
        "run": ["claude-agent-acp"],
        "login": ["claude-agent-acp", "--cli", "auth", "login", "--claudeai"],
        "logout": ["claude-agent-acp", "--cli", "auth", "logout"],
        "status": ["claude-agent-acp", "--cli", "auth", "status", "--text"],
        "models": ["", "haiku", "sonnet", "opus", "fable"],  # the adapter's model choices (session config option)
    },
    "codex": {
        "label": "Codex (ChatGPT-Abo)",
        "packages": ["@agentclientprotocol/codex-acp@^2.13.0"],
        "run": ["codex-acp"],
        "login": ["codex-acp", "cli", "login", "--device-auth"],
        "logout": ["codex-acp", "cli", "logout"],
        "status": ["codex-acp", "cli", "login", "status"],
        "models": [""],
    },
    "opencode": {
        "label": "OpenCode (eigene Anbieter-Logins)",
        "packages": ["opencode-ai@^1.19.6"],
        "run": ["opencode", "acp"],
        "login": ["opencode", "auth", "login"],
        "logout": ["opencode", "auth", "logout"],
        "status": ["opencode", "auth", "list"],
        "models": [""],
    },
}
# run: the ACP agent itself; the others are the terminal of Settings › AI (the version comes with `info`).
ACTIONS = ("run", "install", "login", "logout", "status")
KEEP_ENV = ("PATH", "LANG", "LC_ALL", "TZ", "SYSTEMROOT", "COMSPEC", "PATHEXT", "TEMP", "TMP",
            "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS")


class NotAllowed(ValueError):
    """An agent or action outside the fixed list."""


def custom_command() -> list[str]:
    """DOCS_AGENT_COMMAND of this process (Compose or a test): replaces the `run` command of every agent."""
    raw = os.environ.get("DOCS_AGENT_COMMAND", "").strip()
    return shlex.split(raw) if raw else []


def argv(agent: str, action: str) -> list[str]:
    """The command line for agent + action, from the fixed list only."""
    if action not in ACTIONS:
        raise NotAllowed(f"action: {', '.join(ACTIONS)}")
    custom = custom_command()
    if agent == "custom" and action == "run" and custom:
        return custom
    a = AGENTS.get(agent) if isinstance(agent, str) else None
    if a is None:
        raise NotAllowed(f"agent: {', '.join(AGENTS)}")
    if action == "run":
        return custom or list(a["run"])
    if action == "install":
        return ["npm", "install", "--global", "--no-audit", "--no-fund", *a["packages"]]
    return list(a[action])


def env(home: Path) -> dict:
    """Environment of every agent process: its own HOME and npm prefix below `home`, nothing else of the caller's."""
    (home / "home").mkdir(parents=True, exist_ok=True)
    (home / "npm").mkdir(parents=True, exist_ok=True)
    bin_dir = home / "npm" / ("" if os.name == "nt" else "bin")
    keep = {k: v for k, v in os.environ.items() if k in KEEP_ENV}
    out = {**keep, "HOME": str(home / "home"), "USERPROFILE": str(home / "home"), "NPM_CONFIG_PREFIX": str(home / "npm"),
           "NPM_CONFIG_UPDATE_NOTIFIER": "false", "DISABLE_AUTOUPDATER": "1", "TERM": "xterm-256color", "NO_COLOR": "1"}
    out["PATH"] = os.pathsep.join([str(bin_dir), keep.get("PATH", "")])
    for name in filter(None, (x.strip() for x in os.environ.get("DOCS_AGENT_PASS_ENV", "").split(","))):  # set by the admin in Compose
        if name in os.environ and not name.startswith("DOCS_"):
            out[name] = os.environ[name]
    return out


def which(cmd: str, home: Path) -> str | None:
    return shutil.which(cmd, path=env(home)["PATH"])


def info(agent: str, home: Path) -> dict:
    """What the status page shows: Node.js/npm there, which agents are installed, whether `agent` can be started
    (`runnable`, also for DOCS_AGENT_COMMAND) and its version."""
    installed = {k: bool(which(a["run"][0], home)) for k, a in AGENTS.items()}
    try:
        runnable = bool(which(argv(agent, "run")[0], home))
    except NotAllowed:
        runnable = False
    version = None
    exe = which(AGENTS[agent]["run"][0], home) if agent in AGENTS else None
    if exe:
        try:
            version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20, env=env(home)).stdout.strip()[:80] or None
        except (OSError, subprocess.TimeoutExpired):
            version = None
    return {"node": bool(which("npm", home)), "installed": installed, "runnable": runnable, "version": version, "cwd": str(home / "home")}


class Process:
    """A started fixed command. Output arrives through the callbacks (in a reader thread): on_out(bytes),
    on_err(bytes) and finally on_exit(code). With a terminal (pty) stderr is part of the output."""

    def __init__(self, cmd: list[str], home: Path, on_out: Callable[[bytes], None], on_err: Callable[[bytes], None] | None,
                 on_exit: Callable[[int | None], None], pty: bool = False, cwd: Path | None = None):
        exe = which(cmd[0], home)
        if not exe:
            raise FileNotFoundError(f"{cmd[0]} is not installed.")
        self.on_out, self.on_err, self.on_exit = on_out, on_err or on_out, on_exit
        self.fd: int | None = None
        self.cwd, self.mcp_url = "", ""  # set by the caller (agent.start), like the relay's remote process
        run_env, where = env(home), str(cwd or home)
        if pty and os.name != "nt":
            import pty as ptylib
            master, slave = ptylib.openpty()
            self.proc = subprocess.Popen([exe, *cmd[1:]], stdin=slave, stdout=slave, stderr=slave, env=run_env, cwd=where,
                                         start_new_session=True, close_fds=True)
            os.close(slave)
            self.fd = master
            threading.Thread(target=self._pump_pty, daemon=True).start()
        else:  # pipes (the ACP agent; Windows has no terminal, most logins still print the link and read from stdin)
            self.proc = subprocess.Popen([exe, *cmd[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         env=run_env, cwd=where, bufsize=0)
            self._readers = [threading.Thread(target=self._pump, args=(self.proc.stdout, self.on_out), daemon=True),
                             threading.Thread(target=self._pump, args=(self.proc.stderr, self.on_err), daemon=True)]
            for t in self._readers:
                t.start()
            threading.Thread(target=self._wait_pipes, daemon=True).start()

    def _pump(self, stream, sink) -> None:
        for chunk in iter(lambda: stream.read1(65536) if hasattr(stream, "read1") else stream.read(65536), b""):
            sink(chunk)

    def _wait_pipes(self) -> None:
        for t in self._readers:
            t.join()
        self.on_exit(self.proc.wait())

    def _pump_pty(self) -> None:
        assert self.fd is not None
        while True:
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                break
            if not data:
                break
            self.on_out(data)
        code = self.proc.wait()
        try:
            os.close(self.fd)
        except OSError:
            pass
        self.on_exit(code)

    def alive(self) -> bool:
        return self.proc.poll() is None

    def write(self, data: bytes) -> None:
        if self.fd is not None:
            os.write(self.fd, data)
        elif self.proc.stdin is not None:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()

    def close_stdin(self) -> None:
        if self.fd is None and self.proc.stdin:
            try:
                self.proc.stdin.close()
            except OSError:
                pass

    def terminate(self) -> None:
        if self.alive():
            self.proc.terminate()
