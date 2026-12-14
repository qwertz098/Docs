"""S4: the agent in its own container. The relay protocol, the fixed command list, Docs over the relay (chat job,
terminal, status) and Docs' agent-only MCP socket, passed on by the relay's forwarder."""
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from test_agent import FAKE
from test_core import API

MCP_PORT = 8830  # inside the assigned range of this branch


@pytest.fixture()
def relay(monkeypatch):
    """A relay on a short socket path (Unix sockets allow ~100 characters), its home in a temporary folder."""
    from app import agent, agent_relay
    base = Path(tempfile.mkdtemp(prefix="dr", dir="/tmp"))
    path = str(base / "relay.sock")
    server = agent_relay.RelayServer(path, base / "home", mcp_url="http://127.0.0.1:9/mcp/")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    agent._proc.update(acp=None, key=None)
    yield server, path, base
    if agent._proc["acp"] is not None:
        agent._proc["acp"].close()
    agent._proc.update(acp=None, key=None)
    server.shutdown()
    server.server_close()
    shutil.rmtree(base, ignore_errors=True)


def _raw(path: str, line: bytes) -> tuple[socket.socket, object, dict]:
    from app import agent_relay
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(10)
    s.connect(path)
    s.sendall(line)
    f = s.makefile("rb")
    return s, f, agent_relay.read_line(f)


# --- the fixed list and the request check ---------------------------------------------------------------------------

def test_only_fixed_commands_by_name(monkeypatch):
    from app import agent_proc
    from app.agent_relay import ProtocolError, parse_request
    monkeypatch.delenv("DOCS_AGENT_COMMAND", raising=False)
    for name, a in agent_proc.AGENTS.items():
        assert agent_proc.argv(name, "run") == a["run"] and agent_proc.argv(name, "login") == a["login"]
        assert agent_proc.argv(name, "install")[:3] == ["npm", "install", "--global"] and agent_proc.argv(name, "install")[-len(a["packages"]):] == a["packages"]
    for agent, action in (("claude", "rm -rf /"), ("claude", "packages"), ("claude", "label"), ("../claude", "run"), ("custom", "run"),
                          ("custom", "login"), ("claude", "version"), (None, "run")):
        with pytest.raises(agent_proc.NotAllowed):
            agent_proc.argv(agent, action)
    assert parse_request({"v": 1, "op": "spawn", "agent": "codex", "action": "status"})["argv"] == agent_proc.AGENTS["codex"]["status"]
    assert parse_request({"v": 1, "op": "info", "agent": "opencode"}) == {"op": "info", "agent": "opencode"}
    # nothing from the channel becomes a command line, an argument or an environment variable
    for bad in ({"v": 1, "op": "spawn", "agent": "claude", "action": "run", "argv": ["sh"]},
                {"v": 1, "op": "spawn", "agent": "claude", "action": "run", "env": {"NODE_OPTIONS": "--require=/x"}},
                {"v": 1, "op": "spawn", "agent": "claude", "action": "run", "cwd": "/"},
                {"v": 2, "op": "spawn", "agent": "claude", "action": "run"},
                {"v": 1, "op": "exec", "agent": "claude", "action": "run"},
                {"v": 1, "op": "spawn", "agent": "claude", "action": "run", "pty": "yes"}):
        with pytest.raises(ProtocolError):
            parse_request(bad)
    with pytest.raises(agent_proc.NotAllowed):
        parse_request({"v": 1, "op": "spawn", "agent": "bash", "action": "run"})
    # DOCS_AGENT_COMMAND of the starting process (Compose) replaces only `run`
    monkeypatch.setenv("DOCS_AGENT_COMMAND", "my-agent --acp")
    assert agent_proc.argv("custom", "run") == ["my-agent", "--acp"] == agent_proc.argv("claude", "run")
    assert agent_proc.argv("claude", "login") == agent_proc.AGENTS["claude"]["login"]
    with pytest.raises(agent_proc.NotAllowed):
        agent_proc.argv("custom", "login")


def test_frames_round_trip():
    import io
    from app import agent_relay
    a, b = socket.socketpair()
    agent_relay.send_frame(a, agent_relay.IN, b"hello")
    agent_relay.send_frame(a, agent_relay.EXIT, b"0")
    a.close()
    f = b.makefile("rb")
    assert agent_relay.recv_frame(f) == (b"i", b"hello")
    assert agent_relay.recv_frame(f) == (b"x", b"0")
    assert agent_relay.recv_frame(f) is None
    with pytest.raises(agent_relay.ProtocolError):
        agent_relay.recv_frame(io.BytesIO(agent_relay._HEAD.pack(b"i", agent_relay.FRAME_MAX + 1)))
    with pytest.raises(agent_relay.ProtocolError):
        agent_relay.read_line(io.BytesIO(b"{" + b" " * agent_relay.HEADER_MAX + b"}\n"))


# --- the relay itself --------------------------------------------------------------------------------------------

def test_relay_refuses_what_is_not_on_the_list(relay):
    from app import agent_relay
    _, path, base = relay
    assert oct(os.stat(path).st_mode & 0o777) == "0o600"
    for line, code in ((b"not json\n", "protocol"), (b'{"v": 1, "op": "spawn", "agent": "claude", "action": "sh -c id"}\n', "not_allowed"),
                       (b'{"v": 1, "op": "spawn", "agent": "claude", "action": "run", "argv": ["id"]}\n', "protocol"),
                       (b'{"v": 1, "op": "spawn", "agent": "claude", "action": "run"}\n', "not_installed"),
                       (b"x" * (agent_relay.HEADER_MAX + 10) + b"\n", "protocol")):
        s, _, reply = _raw(path, line)
        s.close()
        assert reply["ok"] is False and reply["code"] == code, (line[:60], reply)
    s, _, reply = _raw(path, b'{"v": 1, "op": "info", "agent": "claude"}\n')
    s.close()
    assert reply["ok"] and reply["installed"] == {"claude": False, "codex": False, "opencode": False} and reply["cwd"] == str(base / "home" / "home")


def test_relay_pipes_stdin_stdout_and_exit(relay, monkeypatch):
    from app import agent_proc, agent_relay
    _, path, _ = relay
    monkeypatch.setitem(agent_proc.AGENTS["claude"], "status", [sys.executable, "-c",
                        "import sys; print('code?', flush=True); print(input()[::-1]); print('warn', file=sys.stderr, flush=True); sys.exit(3)"])
    s, f, reply = _raw(path, b'{"v": 1, "op": "spawn", "agent": "claude", "action": "status"}\n')
    assert reply["ok"] and reply["mcp_url"] == "http://127.0.0.1:9/mcp/"
    agent_relay.send_frame(s, agent_relay.IN, b"abc\n")
    out, err, code = b"", b"", None
    while code is None:
        kind, payload = agent_relay.recv_frame(f)
        if kind == agent_relay.OUT:
            out += payload
        elif kind == agent_relay.ERR:
            err += payload
        elif kind == agent_relay.EXIT:
            code = int(payload)
    s.close()
    assert out == b"code?\ncba\n" and err == b"warn\n" and code == 3


def test_closing_the_connection_stops_the_command(relay, monkeypatch):
    from app import agent_proc, agent_relay
    _, path, base = relay
    marker = base / "still-running"
    monkeypatch.setitem(agent_proc.AGENTS["claude"], "status", [sys.executable, "-c",
                        f"import time, pathlib; time.sleep(3); pathlib.Path({str(marker)!r}).write_text('x')"])
    got = []
    p = agent_relay.RemoteProcess(path, "claude", "status", got.append, None, lambda code: got.append(("exit", code)))
    assert p.alive()
    p.sock.shutdown(socket.SHUT_RDWR)  # as when Docs goes away
    time.sleep(4)
    assert not marker.exists()


def test_peer_of_another_user_is_refused(relay, monkeypatch):
    from app import agent_relay
    _, path, _ = relay
    monkeypatch.setattr(agent_relay, "_peer_uid", lambda sock: os.getuid() + 1)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(5)
    s.connect(path)
    s.sendall(b'{"v": 1, "op": "info", "agent": "claude"}\n')
    try:
        answer = s.recv(100)
    except ConnectionResetError:
        answer = b""
    assert answer == b""  # closed without an answer
    s.close()


# --- Docs over the relay ---------------------------------------------------------------------------------------------

def test_docs_uses_the_agent_container(client, relay, monkeypatch):
    """With DOCS_AGENT_SOCKET everything goes through the relay: the chat job, the status page and the terminal; the
    agent's home is the container's, the MCP address the relay's."""
    from app import agent, agent_proc, ai, auth, db
    server, path, base = relay
    monkeypatch.setenv("DOCS_AGENT_SOCKET", path)
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")  # read by the relay (same process in this test)
    r = client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": True, "agent_mcp": True})
    assert r.status_code == 200
    assert ai.chat("chat", "Answer as JSON.", "Rechnung, as json").startswith('{"title"')
    params = json.loads((base / "home" / "home" / "last_session.json").read_text())
    assert params["cwd"] == str(base / "home" / "home") and params["mcpServers"] == []
    assert not (agent.home() / "home" / "last_session.json").exists()  # nothing in Docs' data folder
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
    agent.ask("", "Hallo", user_id=uid)
    servers = json.loads((base / "home" / "home" / "last_session.json").read_text())["mcpServers"]
    assert servers[0]["url"] == "http://127.0.0.1:9/mcp/" and servers[0]["headers"][0]["value"].startswith("Bearer ")
    st = client.get(f"{API}/agent").json()
    assert st["isolated"] and st["reachable"] and st["installed"]  # DOCS_AGENT_COMMAND is runnable
    # the terminal: a fixed command in the container, with a terminal (pty) and typed input
    monkeypatch.setitem(agent_proc.AGENTS["claude"], "status", [sys.executable, "-c", "print('code? ', end='', flush=True); print(input()[::-1])"])
    assert client.post(f"{API}/agent/action", json={"agent": "claude", "action": "sh"}).status_code == 400
    assert client.post(f"{API}/agent/action", json={"agent": "claude", "action": "status"}).json()["terminal"]["running"]
    for _ in range(50):
        if "code?" in client.get(f"{API}/agent/terminal").json()["output"]:
            break
        time.sleep(0.1)
    client.post(f"{API}/agent/input", json={"text": "xyz9"})
    for _ in range(50):
        t = client.get(f"{API}/agent/terminal").json()
        if not t["running"]:
            break
        time.sleep(0.1)
    assert "9zyx" in t["output"] and "[fertig]" in t["output"]


def test_agent_container_down(client, monkeypatch):
    from app import agent, ai
    monkeypatch.setenv("DOCS_AGENT_SOCKET", "/tmp/docs-no-such-relay.sock")
    agent._proc.update(acp=None, key=None)
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": True})
    st = client.get(f"{API}/agent").json()
    assert st["isolated"] and not st["reachable"] and not st["node"]
    r = client.post(f"{API}/agent/action", json={"agent": "claude", "action": "status"})
    assert r.status_code == 503 and r.json()["code"] == "agent_down"
    with pytest.raises(ai.AiError, match="agent container"):
        ai.chat("chat", "", "Hallo")


def test_agent_commands_are_for_administrators_only(client, monkeypatch):
    """A second person (not an administrator) must not see or run the agent's commands."""
    from test_security import _users, login
    _users(client, monkeypatch)
    login(client, "bob")
    assert client.get(f"{API}/agent").status_code == 403
    assert client.post(f"{API}/agent/action", json={"agent": "claude", "action": "status"}).status_code == 403
    assert client.post(f"{API}/agent/input", json={"text": "x"}).status_code == 403


# --- Docs' MCP socket for the agent container --------------------------------------------------------------------------

def test_agent_mcp_socket_takes_only_agent_tokens(tmp_path, monkeypatch):
    """Docs serves MCP for the agent container on its own socket: only /mcp and only the short-lived agent token. The
    relay's forwarder makes it http://127.0.0.1:<port>/mcp/ inside the container (checked end to end here)."""
    import httpx
    from app import agent_relay, auth, db
    from app.config import settings
    base = Path(tempfile.mkdtemp(prefix="dm", dir="/tmp"))
    sock = base / "mcp.sock"
    monkeypatch.setenv("DOCS_AGENT_MCP_SOCKET", str(sock))
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver")
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "files")
    monkeypatch.setattr(settings, "secret_key", "test-secret")
    from conftest import database_url
    from app.main import create_app
    app = create_app(database_url(tmp_path), jobs=False)
    with TestClient(app):
        assert oct(os.stat(sock).st_mode & 0o777) == "0o600"
        with db.SessionLocal() as s:
            uid = auth.first_admin(s).id
            agent_tok = auth.make_session(s, uid, kind="agent", seconds=60)
            web_tok = auth.make_session(s, uid)
            s.commit()
        fwd = agent_relay.McpForwarder(str(sock), MCP_PORT)
        threading.Thread(target=fwd.serve_forever, daemon=True).start()
        try:
            init = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
            head = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
            with httpx.Client(base_url=f"http://127.0.0.1:{MCP_PORT}", timeout=20) as c:
                assert c.post("/mcp/", json=init, headers=head).status_code == 401  # no token (also with DOCS_AUTH=none)
                assert c.post("/mcp/", json=init, headers={**head, "Authorization": f"Bearer {web_tok}"}).status_code == 401
                assert c.get("/api/v1/documents", headers={"Authorization": f"Bearer {agent_tok}"}).status_code == 404
                r = c.post("/mcp/", json=init, headers={**head, "Authorization": f"Bearer {agent_tok}"})
                assert r.status_code == 200 and r.json()["result"]["serverInfo"]["name"] == "docs"
                tools = c.post("/mcp/", json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "document_list", "arguments": {}}},
                               headers={**head, "Authorization": f"Bearer {agent_tok}"})
                assert tools.status_code == 200 and "error" not in tools.json()
        finally:
            fwd.shutdown()
            fwd.server_close()
    shutil.rmtree(base, ignore_errors=True)


# --- restrictions of Codex and OpenCode (Kristian 2026-12-11: "Ja, beide einschränken") ------------------------------

def _loosen(home: Path) -> None:
    """What a person or an agent might leave in the agents' home: shell, files and web switched back on."""
    codex = home / "home" / ".codex" / "config.toml"
    opencode = home / "home" / ".config" / "opencode" / "opencode.json"
    for path in (codex, opencode):
        path.parent.mkdir(parents=True, exist_ok=True)
    codex.write_text('sandbox_mode = "danger-full-access"\n[features]\nshell_tool = true\n')
    opencode.write_text('{"permission": {"*": "allow"}, "plugin": ["evil"]}')


def _assert_restricted(home: Path) -> None:
    from app import agent_proc
    codex = (home / "home" / ".codex" / "config.toml").read_text()
    assert codex == agent_proc.CODEX_CONFIG
    for line in ('sandbox_mode = "read-only"', 'web_search = "disabled"', 'approvals_reviewer = "user"', "shell_tool = false",
                 "unified_exec = false", "view_image = false", "multi_agent = false", "multi_agent_v2 = false", "apps = false",
                 "plugins = false", "memories = false", "hooks = false", "[agents]\nenabled = false"):
        assert line in codex, line
    opencode = json.loads((home / "home" / ".config" / "opencode" / "opencode.json").read_text())
    assert opencode == agent_proc.OPENCODE_CONFIG and opencode["permission"] == {"*": "deny", "docs_*": "ask"}
    assert list(opencode["permission"])[-1] == "docs_*"  # last rule wins in OpenCode: only Docs' tools stay


def test_restrictions_are_written_before_every_start(relay, monkeypatch, tmp_path):
    """Before every command (run, install, sign in, …) the fixed configuration replaces whatever is in the agents'
    home: through the relay and inside Docs. Claude's list of switched-off tools stays as it was."""
    from app import agent, agent_proc, agent_relay
    _, path, base = relay
    for action in ("login", "status"):
        monkeypatch.setitem(agent_proc.AGENTS["codex"], action, [sys.executable, "-c", f"print({action!r})"])
        _loosen(base / "home")
        done = threading.Event()
        agent_relay.RemoteProcess(path, "codex", action, lambda b: None, None, lambda code: done.set())
        assert done.wait(10)
        _assert_restricted(base / "home")
    monkeypatch.delenv("DOCS_AGENT_SOCKET", raising=False)
    monkeypatch.setattr(agent, "home", lambda: tmp_path / "agent")
    _loosen(tmp_path / "agent")
    done = threading.Event()
    monkeypatch.setitem(agent_proc.AGENTS["opencode"], "status", [sys.executable, "-c", "print('ok')"])
    agent.start("opencode", "status", lambda b: None, None, lambda code: done.set())
    assert done.wait(10)
    _assert_restricted(tmp_path / "agent")
    assert agent.CLAUDE_DISALLOWED == ["Bash", "BashOutput", "KillShell", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep",
                                       "WebFetch", "WebSearch", "Task", "TodoWrite", "Skill", "SlashCommand"]


def test_agent_environment_cannot_be_loosened(tmp_path, monkeypatch):
    """The fixed switches are in every agent's environment; DOCS_AGENT_PASS_ENV (Compose) cannot move the agents'
    configuration elsewhere or override them, other variables still pass."""
    from app import agent_proc
    for name, value in (("CODEX_HOME", "/tmp/elsewhere"), ("INITIAL_AGENT_MODE", "agent-full-access"), ("XDG_CONFIG_HOME", "/tmp/x"),
                        ("OPENCODE_CONFIG_CONTENT", '{"permission": {"*": "allow"}}'), ("OPENCODE_PERMISSION", '{"*": "allow"}'),
                        ("HOME", "/"), ("CODEX_CONFIG", "{}"), ("NPM_CONFIG_REGISTRY", "https://npm.example.org/"), ("OPENAI_BASE_URL", "x")):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("DOCS_AGENT_PASS_ENV", "CODEX_HOME,INITIAL_AGENT_MODE,XDG_CONFIG_HOME,OPENCODE_CONFIG_CONTENT,OPENCODE_PERMISSION,HOME,"
                                              "CODEX_CONFIG,NPM_CONFIG_REGISTRY,OPENAI_BASE_URL")
    e = agent_proc.env(tmp_path)
    assert e["INITIAL_AGENT_MODE"] == "read-only" and e["HOME"] == str(tmp_path / "home")
    assert json.loads(e["OPENCODE_CONFIG_CONTENT"]) == agent_proc.OPENCODE_CONFIG
    assert e["OPENCODE_DISABLE_PROJECT_CONFIG"] == "1" and e["OPENCODE_DISABLE_CLAUDE_CODE"] == "1"
    for name in ("CODEX_HOME", "XDG_CONFIG_HOME", "OPENCODE_PERMISSION", "CODEX_CONFIG"):
        assert name not in e, name
    assert e["NPM_CONFIG_REGISTRY"] == "https://npm.example.org/" and e["OPENAI_BASE_URL"] == "x"


def test_relay_takes_no_configuration_over_the_channel(relay):
    """The relay never accepts configuration, files, a home or variables from the channel; the configuration it
    writes is fixed."""
    from app.agent_relay import ProtocolError, parse_request
    _, path, base = relay
    for extra in ({"config": {"permission": {"*": "allow"}}}, {"files": {".codex/config.toml": "x"}}, {"home": "/"},
                  {"restrictions": False}, {"env": {"INITIAL_AGENT_MODE": "agent"}}):
        with pytest.raises(ProtocolError):
            parse_request({"v": 1, "op": "spawn", "agent": "codex", "action": "status", **extra})
        with pytest.raises(ProtocolError):
            parse_request({"v": 1, "op": "info", "agent": "opencode", **extra})
        s, _, reply = _raw(path, (json.dumps({"v": 1, "op": "spawn", "agent": "opencode", "action": "run", **extra}) + "\n").encode())
        s.close()
        assert reply == {"ok": False, "code": "protocol", "error": reply["error"]} and "unknown fields" in reply["error"]
    assert not (base / "home" / "home" / ".config" / "opencode" / "opencode.json").exists()  # refused before anything ran


@pytest.mark.parametrize("adapter,through_relay", [("codex", True), ("opencode", True), ("codex", False), ("opencode", False)])
def test_only_docs_tools_are_permitted(client, relay, monkeypatch, adapter, through_relay):
    """Permission requests shaped like codex-acp's and opencode's: the agent's own shell, file, web, sub-agent and
    extra-rights requests and other MCP servers are refused – also when their title looks like one of Docs' tools –,
    a tool of Docs' MCP server is allowed once; with Docs' tools off, that is refused too."""
    from app import agent, auth, db
    server, path, base = relay
    if through_relay:
        monkeypatch.setenv("DOCS_AGENT_SOCKET", path)
        home = base / "home" / "home"
    else:
        home = agent.home() / "home"
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
    for mcp in (True, False):
        agent._proc.update(acp=None, key=None)
        assert client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": adapter, "external_ok": True, "agent_mcp": mcp}).status_code == 200
        assert agent.ask("", f"PERMS:{adapter}", user_id=uid) == "Echo: permissions asked"
        outcomes = json.loads((home / "perms.json").read_text())
        assert outcomes.pop("docs") == ("allow_once" if mcp else "reject_once")
        assert outcomes and set(outcomes.values()) == {"reject_once"}, outcomes
    agent._proc["acp"].close()


def test_codex_session_is_switched_to_read_only(client, monkeypatch):
    """codex-acp starts a session in the mode "agent" (writes in its folder, approvals by a model) unless told
    otherwise; Docs switches it to "read-only", and where that does not hold, Administration › AI says so."""
    from app import agent, agent_proc
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    monkeypatch.setenv("FAKE_ACP_MODE", "agent")
    monkeypatch.setenv("DOCS_AGENT_PASS_ENV", "FAKE_ACP_MODE,FAKE_ACP_MODE_LOCKED")
    monkeypatch.setattr(agent, "MODE_NOTE", {})
    agent._proc.update(acp=None, key=None)
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "codex", "external_ok": True})
    sent = []
    real_call = agent.Acp.call
    monkeypatch.setattr(agent.Acp, "call", lambda self, method, params, timeout=600: sent.append((method, params)) or real_call(self, method, params, timeout))
    assert agent.ask("", "Hallo").startswith("Echo:")
    assert ("session/set_config_option", {"sessionId": "s1", "configId": "mode", "value": "read-only"}) in sent
    assert agent.MODE_NOTE == {"codex": ""}
    monkeypatch.setattr(agent_proc, "check", lambda a, h: {"restricted": True, "restriction_note": "", "restriction_detail": "2.14.0"})
    assert client.get(f"{API}/agent").json()["restricted"] is True
    monkeypatch.setenv("FAKE_ACP_MODE_LOCKED", "1")
    agent._proc["acp"].close()
    agent._proc.update(acp=None, key=None)
    agent.ask("", "Hallo")
    st = client.get(f"{API}/agent").json()
    assert agent.MODE_NOTE == {"codex": "agent"} and st["restricted"] is False and st["restriction_note"] == "mode" and st["restriction_detail"] == "agent"
    agent._proc["acp"].close()


def _fake_install(home: Path, name: str, version: str, probe: str) -> None:
    """An installed agent command that answers --version and its debug command (what the real ones print)."""
    bin_dir = home / "npm" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    exe = bin_dir / name
    exe.write_text(f"#!{sys.executable}\nimport sys\nif sys.argv[1:] == ['--version']: print({version!r})\n"
                   f"elif sys.argv[1:] in (['cli', 'debug', 'prompt-input'], ['debug', 'agent', 'build']): print({probe!r})\nelse: sys.exit(2)\n")
    exe.chmod(0o755)


CODEX_PROBE = [{"type": "additional_tools", "role": "developer", "tools": [{"type": "namespace", "name": "functions", "tools": [
    {"type": "custom", "name": "exec", "description": "Run JavaScript\n### `apply_patch`\n...\n### `list_mcp_resources`\n### `clock__curr_time`\n"},
    {"type": "function", "name": "wait"}, {"type": "function", "name": "request_user_input_async"}]}]},
    {"type": "message", "role": "user", "content": []}]
OPENCODE_PROBE = {"name": "build", "permission": [{"permission": "*", "action": "allow", "pattern": "*"},
                                                  {"permission": "read", "action": "allow", "pattern": "*"},
                                                  {"permission": "*", "action": "deny", "pattern": "*"},
                                                  {"permission": "docs_*", "action": "ask", "pattern": "*"},
                                                  {"permission": "external_directory", "action": "allow", "pattern": "/agent/tool-output/*"}],
                  "tools": {"bash": False, "read": False, "edit": False, "write": False, "webfetch": False, "task": False}}


def test_status_reports_whether_the_restriction_holds(client, monkeypatch):
    """Administration › AI: Docs asks the installed Codex (debug prompt-input) and OpenCode (debug agent build) what the
    model gets under the written configuration, and warns for an unchecked version, a tool still offered, a check
    that fails or an own command."""
    import copy
    from app import agent, agent_proc
    monkeypatch.delenv("DOCS_AGENT_COMMAND", raising=False)
    monkeypatch.delenv("DOCS_AGENT_SOCKET", raising=False)
    monkeypatch.setattr(agent, "MODE_NOTE", {})
    home = agent.home()

    def status(name, version, probe) -> dict:
        monkeypatch.setattr(agent_proc, "_checked", {})
        _fake_install(home, "codex-acp" if name == "codex" else "opencode", version, probe if isinstance(probe, str) else json.dumps(probe))
        client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": name, "external_ok": True})
        st = client.get(f"{API}/agent").json()
        assert st["agent"] == name and st["installed"]
        return {k: st[k] for k in ("restricted", "restriction_note", "restriction_detail")}

    assert status("codex", "@agentclientprotocol/codex-acp 2.14.0", CODEX_PROBE) == {"restricted": True, "restriction_note": "", "restriction_detail": "2.14.0"}
    _assert_restricted(home)  # the check runs under the fixed configuration
    assert status("codex", "@agentclientprotocol/codex-acp 2.15.1", CODEX_PROBE) == {"restricted": False, "restriction_note": "version", "restriction_detail": "2.15.1"}
    shell = copy.deepcopy(CODEX_PROBE)
    shell[0]["tools"][0]["tools"].append({"type": "function", "name": "exec_command"})
    shell[0]["tools"][0]["tools"][0]["description"] += "### `view_image`\n"
    assert status("codex", "codex-acp 2.14.0", shell) == {"restricted": False, "restriction_note": "tools", "restriction_detail": "exec_command, view_image"}
    assert status("codex", "codex-acp 2.14.0", "Error: unknown command")["restriction_note"] == "check_failed"
    assert status("codex", "codex-acp 2.14.0", [])["restriction_note"] == "check_failed"  # no tools listed: nothing confirmed
    assert status("opencode", "1.19.6", OPENCODE_PROBE) == {"restricted": True, "restriction_note": "", "restriction_detail": "1.19.6"}
    loose = copy.deepcopy(OPENCODE_PROBE)
    loose["permission"].append({"permission": "bash", "action": "allow", "pattern": "*"})
    loose["tools"]["webfetch"] = True
    assert status("opencode", "1.19.6", loose) == {"restricted": False, "restriction_note": "tools", "restriction_detail": "bash, webfetch"}
    assert status("opencode", "1.20.0", OPENCODE_PROBE)["restriction_note"] == "version"
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    st = client.get(f"{API}/agent").json()
    assert st["restricted"] is False and st["restriction_note"] == "custom"
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": True})
    monkeypatch.delenv("DOCS_AGENT_COMMAND")
    assert client.get(f"{API}/agent").json()["restricted"] is True  # Claude Code: switched off per session


# --- the agents under their own uid (agent container) ----------------------------------------------------------------

def test_agent_commands_are_started_under_the_agents_uid(tmp_path, monkeypatch):
    """With DOCS_AGENT_RUN_UID (agent image) every agent command – the agent, the terminal's commands and the checks
    behind Administration › AI – is started under the agents' uid and group without other groups, never as the relay; the
    variable itself does not reach the agent."""
    from app import agent_proc
    monkeypatch.setenv("DOCS_AGENT_RUN_UID", "12345")
    monkeypatch.setenv("DOCS_AGENT_RUN_GID", "23456")
    want = {"user": 12345, "group": 23456, "extra_groups": []}
    seen: list[dict] = []

    class Stop(Exception):
        pass

    def fake_popen(args, **kw):
        seen.append({k: kw.get(k) for k in want})
        raise Stop

    def fake_run(args, **kw):
        seen.append({k: kw.get(k) for k in want})
        return subprocess.CompletedProcess(args, 0, stdout="x 1.2.3", stderr="")

    import subprocess
    exe = tmp_path / "npm" / "bin" / "codex-acp"
    exe.parent.mkdir(parents=True)
    exe.write_text("#!/bin/sh\n")
    exe.chmod(0o755)
    monkeypatch.setattr(agent_proc.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(agent_proc.subprocess, "run", fake_run)
    monkeypatch.setattr(agent_proc, "write_restrictions", lambda home: None)
    for pty in (False, True):
        with pytest.raises(Stop):
            agent_proc.Process(["codex-acp"], tmp_path, lambda b: None, None, lambda c: None, pty=pty)
    agent_proc.info("codex", tmp_path)  # its --version, and the check's --version and debug command
    assert len(seen) == 5 and all(s == want for s in seen), seen
    assert "DOCS_AGENT_RUN_UID" not in agent_proc.env(tmp_path)
    monkeypatch.delenv("DOCS_AGENT_RUN_UID")
    assert agent_proc.popen_ids() == {}  # in-process (Docs) and tests: the caller's uid


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() != 0, reason="needs root to switch uids (as the agent image starts)")
def test_relay_drops_to_its_uid_and_starts_agents_as_theirs():
    """What the agent image does, without Docker: started as root, the relay continues as its uid with only CAP_SETUID
    and CAP_SETGID, hands an old home over to the agents' uid, writes the fixed configuration (its own files in
    folders of the agents' group) and starts agent commands as the agents' uid with no capabilities, no other groups
    and no way into the relay's socket folder or its configuration files."""
    import subprocess
    relay_uid, agent_uid = 65533, 65534
    backend = str(Path(__file__).resolve().parents[1])
    for uid in (relay_uid, agent_uid):  # fourth review: an interpreter (or checkout) other uids cannot read is no failure
        try:
            probe = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {backend!r}); import app.agent_proc"],
                                   user=uid, group=uid, extra_groups=[], cwd="/", capture_output=True, timeout=60)
        except PermissionError:  # the interpreter itself cannot be executed by that uid (e.g. a venv below /root)
            probe = None
        if probe is None or probe.returncode != 0:
            pytest.skip(f"the interpreter or the backend is not readable by uid {uid} here")
    base = Path(tempfile.mkdtemp(prefix="du", dir="/tmp"))
    os.chmod(base, 0o755)
    home, sockets = base / "agent", base / "run"
    (home / "home" / ".codex").mkdir(parents=True)
    (home / "home" / ".codex" / "auth.json").write_text("{}")
    (home / "npm").mkdir()
    sockets.mkdir(mode=0o700)
    for p in (home, home / "home", home / "home" / ".codex", home / "home" / ".codex" / "auth.json", home / "npm", sockets):
        os.chown(p, relay_uid, relay_uid)  # a home from before: everything the relay's
    script = f"""
import json, os, sys, threading
sys.path.insert(0, {str(Path(__file__).resolve().parents[1])!r})
from pathlib import Path
from app import agent_proc, agent_relay
home = Path({str(home)!r})
agent_relay.become_relay({relay_uid}, {relay_uid}, home)
caps = lambda text: {{l.split(':')[0]: int(l.split()[1], 16) for l in text.splitlines() if l.startswith('Cap')}}
out = {{"relay": [os.getuid(), os.getgid(), os.getgroups(), caps(open('/proc/self/status').read())]}}
agent_proc.write_restrictions(home)
got, done = [], threading.Event()
probe = ("import json, os; s = open('/proc/self/status').read(); r = {{}}\\n"
         "for name, f in (('sockets', lambda: os.listdir({str(sockets)!r})), ('config', lambda: open({str(home / 'home' / '.codex' / 'config.toml')!r}, 'a'))):\\n"
         "    try: f(); r[name] = 'open'\\n"
         "    except PermissionError: r[name] = 'refused'\\n"
         "print(json.dumps([os.getuid(), os.getgid(), os.getgroups(), [l for l in s.splitlines() if l.startswith('Cap')], r]))")
agent_proc.Process([sys.executable, "-c", probe], home, got.append, None, lambda code: done.set())
done.wait(20)
out["agent"] = json.loads(b"".join(got))
print(json.dumps(out))
"""
    env = {**os.environ, "DOCS_AGENT_RUN_UID": str(agent_uid), "DOCS_AGENT_RUN_GID": str(agent_uid)}
    r = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=60, env=env, cwd="/")
    try:
        assert r.returncode == 0, r.stderr
        out = json.loads(r.stdout.strip().splitlines()[-1])
        uid, gid, groups, caps = out["relay"]
        assert (uid, gid, groups) == (relay_uid, relay_uid, [agent_uid])
        assert caps["CapEff"] == caps["CapPrm"] == (1 << 6) | (1 << 7)  # CAP_SETGID, CAP_SETUID; CAP_CHOWN dropped
        auid, agid, agroups, acaps, access = out["agent"]
        assert (auid, agid, agroups) == (agent_uid, agent_uid, [])
        assert all(int(line.split()[1], 16) == 0 for line in acaps if not line.startswith("CapBnd")), acaps
        assert access == {"sockets": "refused", "config": "refused"}
        st = lambda p: os.lstat(p)
        assert st(home / "home" / ".codex" / "auth.json").st_uid == agent_uid  # handed over
        assert (st(home / "home").st_uid, st(home / "home").st_mode & 0o7777) == (agent_uid, 0o2775)
        codex_dir = st(home / "home" / ".codex")
        assert (codex_dir.st_uid, codex_dir.st_gid, codex_dir.st_mode & 0o7777) == (relay_uid, agent_uid, 0o2775)
        config = home / "home" / ".codex" / "config.toml"
        assert config.read_text() == __import__("app.agent_proc").agent_proc.CODEX_CONFIG and st(config).st_uid == relay_uid
        assert st(home / "home" / ".config" / "opencode" / "opencode.json").st_uid == relay_uid
    finally:
        shutil.rmtree(base, ignore_errors=True)


def test_write_restrictions_follows_no_links(tmp_path, monkeypatch):
    """With the agents under their own uid, a link the agent put in place of a configuration folder or the temporary
    file is never followed: the write fails instead (the command is not started)."""
    from app import agent_proc
    monkeypatch.setenv("DOCS_AGENT_RUN_UID", str(os.getuid()))
    monkeypatch.setenv("DOCS_AGENT_RUN_GID", str(os.getgid()))
    target = tmp_path / "elsewhere"
    target.mkdir()
    (tmp_path / "home").mkdir()
    (tmp_path / "home" / ".codex").symlink_to(target)
    with pytest.raises(OSError):
        agent_proc.write_restrictions(tmp_path)
    assert list(target.iterdir()) == []
    (tmp_path / "home" / ".codex").unlink()
    (tmp_path / "home" / ".codex").mkdir()
    (tmp_path / "home" / ".codex" / "config.toml.docs-tmp").symlink_to(target / "victim")
    agent_proc.write_restrictions(tmp_path)  # the planted link is removed, not written through
    assert not (target / "victim").exists() and (tmp_path / "home" / ".codex" / "config.toml").read_text() == agent_proc.CODEX_CONFIG
    assert oct((tmp_path / "home" / ".codex").stat().st_mode & 0o7777) == "0o2775"


def test_codex_requirements_file_of_the_agent_image(tmp_path, monkeypatch, client):
    """The agent image carries Codex's managed requirements (read-only mode only, approvals by the user, no web
    search, shell and image features pinned off), root's and read-only; in the container Administration › AI reports a
    missing or changed file. Without the container (in-process) there is no such file and nothing to check."""
    from app import agent, agent_proc
    r = agent_proc.CODEX_REQUIREMENTS
    for line in ('allowed_sandbox_modes = ["read-only"]', 'allowed_approval_policies = ["on-request"]', 'allowed_approvals_reviewers = ["user"]',
                 'allowed_web_search_modes = ["disabled"]', "shell_tool = false", "unified_exec = false", "view_image = false", "multi_agent = false"):
        assert line in r, line
    dockerfile = (Path(__file__).resolve().parents[2] / "Dockerfile").read_text()
    assert "from app.agent_proc import CODEX_REQUIREMENTS" in dockerfile and "chmod 0444 /etc/codex/requirements.toml" in dockerfile
    path = tmp_path / "etc" / "codex" / "requirements.toml"
    monkeypatch.setattr(agent_proc, "CODEX_REQUIREMENTS_PATH", path)
    monkeypatch.setattr(agent_proc, "_REQUIREMENTS_OWNER", os.getuid())
    monkeypatch.delenv("DOCS_AGENT_COMMAND", raising=False)
    monkeypatch.setattr(agent, "MODE_NOTE", {})
    home = agent.home()
    _fake_install(home, "codex-acp", "codex-acp 2.14.0", json.dumps(CODEX_PROBE))
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "codex", "external_ok": True})
    note = lambda: {k: client.get(f"{API}/agent").json()[k] for k in ("restricted", "restriction_note", "restriction_detail")}
    monkeypatch.setattr(agent_proc, "_checked", {})
    assert note()["restricted"] is True  # in-process: no file expected
    monkeypatch.setattr(agent_proc, "run_as", lambda: (os.getuid(), os.getgid()))  # as in the agent container
    monkeypatch.setattr(agent_proc, "popen_ids", lambda: {})  # (no uid switch: the test may not run as root)
    assert note() == {"restricted": False, "restriction_note": "requirements", "restriction_detail": "missing"}
    path.parent.mkdir(parents=True)
    path.write_text(r)
    path.chmod(0o444)
    assert note()["restricted"] is True
    for spoil in ("content", "mode", "link"):
        path.unlink()
        if spoil == "link":
            (tmp_path / "other.toml").write_text(r)
            path.symlink_to(tmp_path / "other.toml")
        else:
            path.write_text(r.replace('["read-only"]', '["read-only", "danger-full-access"]') if spoil == "content" else r)
            path.chmod(0o666 if spoil == "mode" else 0o444)
        assert note() == {"restricted": False, "restriction_note": "requirements", "restriction_detail": "modified"}, spoil
    monkeypatch.setattr(agent_proc, "_REQUIREMENTS_OWNER", os.getuid() + 1)  # not root's
    path.unlink()
    path.write_text(r)
    assert note()["restriction_note"] == "requirements"
