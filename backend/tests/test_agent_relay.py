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

MCP_PORT = 8813  # inside the assigned range of this branch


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
