"""Agent relay: runs in its own container (Compose service `agent`) and starts the fixed agent commands for Docs.

S4: the coding agents (Claude Code, Codex, OpenCode) are restricted to Docs' MCP tools (agent_proc.write_restrictions,
agent.CLAUDE_DISALLOWED), but they are large programs with their own logins; they must not run next to Docs' data.
In the container the relay (uid 10001, like Docs) starts every agent command under the agents' own uid 10002
(DOCS_AGENT_RUN_UID): the socket folder is the relay's alone (0700), so an agent can neither ask the relay for
anything nor replace its socket, and code an agent installed never runs as the relay (become_relay). The agent container holds only its own home volume (the agents' logins and npm packages); it
has no /data, no database and no network to Docs. Docs and the relay share one small in-memory volume with two Unix
sockets, both only for uid 10001 (directory 0700, socket 0600, and the peer's uid is checked):

  relay.sock  served here. Docs asks for an agent + action by name; only the commands of `agent_proc.AGENTS` run,
              nothing from the channel becomes a command line, an environment variable or configuration (the
              agents' fixed configuration is written here before every start).
  mcp.sock    served by Docs: its MCP endpoint, only for the short-lived agent token (as an agent: propose tools become proposals). The relay passes
              it on as http://127.0.0.1:<DOCS_AGENT_MCP_PORT>/mcp/ inside this container, the address the agent gets.

Protocol on relay.sock, one request per connection:
  client → relay   one JSON line: {"v": 1, "op": "info", "agent": "claude"}
                                  {"v": 1, "op": "spawn", "agent": "claude", "action": "run" | "install" | "login" |
                                   "logout" | "status", "pty": false}
  relay → client   one JSON line: {"ok": true, ...} or {"ok": false, "code": "...", "error": "..."}
  after a spawn, frames both ways: 1 byte kind, 4 bytes length (big endian), payload
    relay → client   o stdout   e stderr   x exit (payload: the exit code as text)
    client → relay   i stdin    c close stdin   k stop the command
  Closing the connection stops the command.

Run: python -m app.agent_relay (DOCS_AGENT_SOCKET, DOCS_AGENT_HOME, DOCS_AGENT_MCP_SOCKET, DOCS_AGENT_MCP_PORT).
"""
import json
import logging
import os
import socket
import socketserver
import struct
import sys
import threading
from typing import Any, BinaryIO
from pathlib import Path

from . import agent_proc

log = logging.getLogger("docs.agent_relay")

VERSION = 1
HEADER_MAX = 4096
FRAME_MAX = 64 * 1024 * 1024  # a page picture for text recognition travels as base64 inside one ACP line
MAX_CONNECTIONS = 8
OUT, ERR, EXIT, IN, CLOSE, KILL = b"o", b"e", b"x", b"i", b"c", b"k"
_HEAD = struct.Struct(">cI")


class ProtocolError(Exception):
    pass


class RelayDown(OSError):
    """The relay does not answer (the agent container is not running)."""


# --- framing ------------------------------------------------------------------------------------------------------

def send_frame(sock: socket.socket, kind: bytes, payload: bytes = b"", lock: threading.Lock | None = None) -> None:
    data = _HEAD.pack(kind, len(payload)) + payload
    if lock is None:
        sock.sendall(data)
    else:
        with lock:
            sock.sendall(data)


def _read_exact(rfile, n: int) -> bytes | None:
    buf = b""
    while len(buf) < n:
        chunk = rfile.read(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def recv_frame(rfile) -> tuple[bytes, bytes] | None:
    """The next frame, or None at the end of the connection."""
    head = _read_exact(rfile, _HEAD.size)
    if head is None:
        return None
    kind, size = _HEAD.unpack(head)
    if size > FRAME_MAX:
        raise ProtocolError("frame too large")
    payload = _read_exact(rfile, size) if size else b""
    if payload is None:
        return None
    return kind, payload


def read_line(rfile) -> dict:
    line = rfile.readline(HEADER_MAX + 1)
    if not line:
        raise ProtocolError("no request")
    if len(line) > HEADER_MAX or not line.endswith(b"\n"):
        raise ProtocolError("request line too long")
    try:
        msg = json.loads(line)
    except ValueError as exc:
        raise ProtocolError("request is not JSON") from exc
    if not isinstance(msg, dict):
        raise ProtocolError("request is not an object")
    return msg


def write_line(sock: socket.socket, msg: dict) -> None:
    sock.sendall((json.dumps(msg) + "\n").encode())


def parse_request(msg: dict) -> dict:
    """Check a request against the protocol and the fixed commands. Returns {op, agent, action, argv, pty}."""
    if msg.get("v") != VERSION:
        raise ProtocolError("unknown protocol version")
    unknown = set(msg) - {"v", "op", "agent", "action", "pty"}
    if unknown:
        raise ProtocolError(f"unknown fields: {', '.join(sorted(unknown))}")
    op, agent = msg.get("op"), msg.get("agent")
    if not isinstance(agent, str) or (agent not in agent_proc.AGENTS and agent != "custom"):
        raise agent_proc.NotAllowed(f"agent: {', '.join(agent_proc.AGENTS)}")
    if op == "info":
        if agent == "custom":
            raise agent_proc.NotAllowed("agent: " + ", ".join(agent_proc.AGENTS))
        return {"op": op, "agent": agent}
    if op != "spawn":
        raise ProtocolError("op: info, spawn")
    action, pty = msg.get("action"), msg.get("pty", False)
    if not isinstance(action, str) or not isinstance(pty, bool):
        raise ProtocolError("action must be text, pty true or false")
    return {"op": op, "agent": agent, "action": action, "argv": agent_proc.argv(agent, action), "pty": pty}


# --- the relay (server) ------------------------------------------------------------------------------------------

def _peer_uid(sock: socket.socket) -> int | None:
    if not hasattr(socket, "SO_PEERCRED"):
        return None
    creds = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return struct.unpack("3i", creds)[1]


class _Handler(socketserver.StreamRequestHandler):
    server: "RelayServer"

    def handle(self) -> None:
        sock = self.request
        uid = _peer_uid(sock)
        if uid is not None and uid != os.getuid():
            log.warning("refused a connection from uid %s", uid)
            return
        if not self.server.slots.acquire(blocking=False):
            write_line(sock, {"ok": False, "code": "busy", "error": "Too many agent commands at once."})
            return
        try:
            self._serve(sock)
        except OSError as exc:  # the client went away (the health check only connects)
            log.debug("connection: %s", exc)
        finally:
            self.server.slots.release()

    def _serve(self, sock: socket.socket) -> None:
        home = self.server.home
        try:
            line = read_line(self.rfile)
        except ProtocolError as exc:
            if str(exc) != "no request":  # the health check connects and leaves
                write_line(sock, {"ok": False, "code": "protocol", "error": str(exc)})
            return
        try:
            req = parse_request(line)
        except agent_proc.NotAllowed as exc:
            write_line(sock, {"ok": False, "code": "not_allowed", "error": str(exc)})
            return
        except ProtocolError as exc:
            write_line(sock, {"ok": False, "code": "protocol", "error": str(exc)})
            return
        if req["op"] == "info":
            write_line(sock, {"ok": True, **agent_proc.info(req["agent"], home)})
            return
        lock, ready, done = threading.Lock(), threading.Event(), threading.Event()

        def out(kind):
            def sink(data: bytes) -> None:
                ready.wait()
                try:
                    send_frame(sock, kind, data, lock)
                except OSError:
                    pass
            return sink

        def exited(code: int | None) -> None:
            ready.wait()
            try:
                send_frame(sock, EXIT, str(code).encode(), lock)
            except OSError:
                pass
            done.set()

        try:
            proc = agent_proc.Process(req["argv"], home, out(OUT), out(ERR), exited, pty=req["pty"], cwd=home / "home")
        except FileNotFoundError as exc:
            write_line(sock, {"ok": False, "code": "not_installed", "error": str(exc)})
            return
        except OSError as exc:
            write_line(sock, {"ok": False, "code": "failed", "error": f"{req['argv'][0]}: {exc}"})
            return
        log.info("started %s %s", req["agent"], req["action"])
        with lock:
            write_line(sock, {"ok": True, "cwd": str(home / "home"), "mcp_url": self.server.mcp_url})
        ready.set()
        try:
            while True:
                frame = recv_frame(self.rfile)
                if frame is None:
                    break
                kind, payload = frame
                if kind == IN:
                    proc.write(payload)
                elif kind == CLOSE:
                    proc.close_stdin()
                elif kind == KILL:
                    proc.terminate()
                else:
                    raise ProtocolError("unknown frame")
        except (OSError, ProtocolError) as exc:
            log.info("connection ended: %s", exc)
        finally:
            proc.terminate()  # the connection is gone: so is the command
            done.wait(10)


# Windows has no Unix sockets and no relay (it is a container of the Compose setup), but Docs itself reads this file
# for the other end: the desktop app's own server stopped here (2026-12-28).
_UnixServer: Any = getattr(socketserver, "UnixStreamServer", socketserver.TCPServer)


class RelayServer(socketserver.ThreadingMixIn, _UnixServer):
    daemon_threads = True

    def __init__(self, path: str, home: Path, mcp_url: str = ""):
        self.home, self.mcp_url = home, mcp_url
        self.slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        if os.path.exists(path):
            os.unlink(path)
        old = os.umask(0o177)
        try:
            super().__init__(path, _Handler)
        finally:
            os.umask(old)
        os.chmod(path, 0o600)


# --- MCP: 127.0.0.1:<port> in this container → Docs' mcp.sock ---------------------------------------------------------

def _pipe(src: socket.socket, dst: socket.socket) -> None:
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for s in (dst,):
            try:
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass


class _McpForward(socketserver.BaseRequestHandler):
    server: "McpForwarder"

    def handle(self) -> None:
        up = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            up.connect(self.server.target)
        except OSError as exc:
            log.warning("Docs' MCP socket %s does not answer: %s", self.server.target, exc)
            up.close()
            return
        t = threading.Thread(target=_pipe, args=(up, self.request), daemon=True)
        t.start()
        _pipe(self.request, up)
        t.join(600)
        up.close()


class McpForwarder(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, target: str, port: int):
        self.target = target
        super().__init__(("127.0.0.1", port), _McpForward)


# --- the client (Docs) ---------------------------------------------------------------------------------------------

def _connect(path: str, request: dict, timeout: float) -> tuple[socket.socket, BinaryIO, dict]:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(path)
    except OSError as exc:
        sock.close()
        raise RelayDown(f"The agent container does not answer ({exc.strerror or exc}).") from exc
    rfile = sock.makefile("rb")
    try:
        write_line(sock, {"v": VERSION, **request})
        reply = read_line(rfile)
    except (OSError, ProtocolError) as exc:
        sock.close()
        raise RelayDown(f"The agent container does not answer ({exc}).") from exc
    if not reply.get("ok"):
        sock.close()
        code, msg = reply.get("code"), str(reply.get("error", "refused"))
        if code == "not_installed":
            raise FileNotFoundError(msg)
        if code == "not_allowed":
            raise agent_proc.NotAllowed(msg)
        raise RelayDown(msg)
    return sock, rfile, reply


def remote_info(path: str, agent: str, timeout: float = 30) -> dict:
    sock, _, reply = _connect(path, {"op": "info", "agent": agent}, timeout)
    sock.close()
    reply.pop("ok", None)
    return reply


class RemoteProcess:
    """The same surface as `agent_proc.Process`, for a command started by the relay."""

    def __init__(self, path: str, agent: str, action: str, on_out, on_err, on_exit, pty: bool = False):
        self.on_out, self.on_err, self.on_exit = on_out, on_err or on_out, on_exit
        self.sock, self.rfile, hello = _connect(path, {"op": "spawn", "agent": agent, "action": action, "pty": pty}, 30)
        self.sock.settimeout(None)
        self.cwd, self.mcp_url = hello.get("cwd", ""), hello.get("mcp_url", "")
        self.lock = threading.Lock()
        self.exited = False
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        code = None
        try:
            while True:
                frame = recv_frame(self.rfile)
                if frame is None:
                    break
                kind, payload = frame
                if kind == OUT:
                    self.on_out(payload)
                elif kind == ERR:
                    self.on_err(payload)
                elif kind == EXIT:
                    text = payload.decode(errors="replace")
                    code = int(text) if text.lstrip("-").isdigit() else None
                    break
        except (OSError, ProtocolError):
            pass
        self.exited = True
        for close in (self.rfile.close, self.sock.close):
            try:
                close()
            except OSError:
                pass
        self.on_exit(code)

    def alive(self) -> bool:
        return not self.exited

    def _send(self, kind: bytes, payload: bytes = b"") -> None:
        try:
            send_frame(self.sock, kind, payload, self.lock)
        except OSError as exc:
            raise BrokenPipeError("The agent container closed the connection.") from exc

    def write(self, data: bytes) -> None:
        for i in range(0, len(data), FRAME_MAX):
            self._send(IN, data[i:i + FRAME_MAX])

    def close_stdin(self) -> None:
        self._send(CLOSE)

    def terminate(self) -> None:
        if not self.exited:
            try:
                self._send(KILL)
            except BrokenPipeError:
                pass


# --- two uids: the relay and the agents ------------------------------------------------------------------------------

CAP_CHOWN, CAP_SETGID, CAP_SETUID = 0, 6, 7
_PR_SET_KEEPCAPS = 8
_CAP_VERSION_3 = 0x20080522


def _capset(*caps: int) -> None:
    """Set this process' permitted and effective capabilities to exactly `caps` (Linux capset, version 3)."""
    import ctypes

    class Header(ctypes.Structure):
        _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

    class Data(ctypes.Structure):
        _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32), ("inheritable", ctypes.c_uint32)]

    libc = ctypes.CDLL(None, use_errno=True)
    data = (Data * 2)()
    mask = sum(1 << c for c in caps)
    data[0].effective = data[0].permitted = mask
    if libc.capset(ctypes.byref(Header(_CAP_VERSION_3, 0)), data) != 0:
        raise OSError(ctypes.get_errno(), "capset failed")


def become_relay(relay_uid: int, relay_gid: int, home: Path) -> None:
    """Agent container, started as root: continue as the relay's uid with the agents' group as the only other group and
    keep only CAP_SETUID and CAP_SETGID, to start agent commands under their own uid (agent_proc.run_as). A home from
    before the agents had their own uid (everything the relay's) is first handed over to the agents (CAP_CHOWN, then
    dropped)."""
    import ctypes
    ids = agent_proc.run_as()
    if ids is None:
        raise SystemExit("DOCS_AGENT_RUN_UID is not set: the agents would run as the relay.")
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(_PR_SET_KEEPCAPS, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_KEEPCAPS) failed")
    os.setgroups([ids[1]])
    os.setresgid(relay_gid, relay_gid, relay_gid)
    os.setresuid(relay_uid, relay_uid, relay_uid)
    _capset(CAP_CHOWN, CAP_SETGID, CAP_SETUID)
    try:
        hand_over(home, relay_uid, ids)
    finally:
        _capset(CAP_SETGID, CAP_SETUID)
    libc.prctl(_PR_SET_KEEPCAPS, 0, 0, 0, 0)


def hand_over(home: Path, relay_uid: int, ids: tuple[int, int]) -> None:
    """Give the agents' files that still belong to the relay (a home from an earlier version) to the agents' uid,
    once: only when the home folder itself is still the relay's. Links are changed, not followed."""
    base = home / "home"
    if not base.is_dir() or base.is_symlink() or base.lstat().st_uid != relay_uid:
        return
    log.info("handing the agents' home %s over to uid %s", home, ids[0])
    for d in (home, base, home / "npm"):  # setgid and group-writable while they are still the relay's
        if d.is_dir() and not d.is_symlink() and d.lstat().st_uid == relay_uid:
            os.chmod(d, 0o2775)
            os.lchown(d, ids[0], ids[1])
    for root, dirs, files in os.walk(home):
        for name in dirs + files:
            p = os.path.join(root, name)
            if os.lstat(p).st_uid == relay_uid:
                os.lchown(p, ids[0], ids[1])
    for rel in (".codex", ".config", ".config/opencode"):  # the folders of the fixed configuration stay the relay's
        d = base / rel
        if d.is_dir() and not d.is_symlink():
            os.lchown(d, relay_uid, ids[1])
            os.chmod(d, 0o2775)


READY = Path(os.environ.get("DOCS_AGENT_READY_FILE", "/tmp/docs-agent-relay.ready"))


# --- main ----------------------------------------------------------------------------------------------------------

def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    path = os.environ.get("DOCS_AGENT_SOCKET", "/run/docs-agent/relay.sock").strip()
    home = Path(os.environ.get("DOCS_AGENT_HOME", "/agent")).resolve()
    mcp_socket = os.environ.get("DOCS_AGENT_MCP_SOCKET", "").strip()
    port = int(os.environ.get("DOCS_AGENT_MCP_PORT", "8099"))
    if os.getuid() == 0:  # the image starts as root only to hand the agents their own uid
        become_relay(int(os.environ.get("DOCS_RELAY_UID", "10001")), int(os.environ.get("DOCS_RELAY_GID", "10001")), home)
    elif agent_proc.run_as() and agent_proc.run_as() != (os.getuid(), os.getgid()):
        log.error("DOCS_AGENT_RUN_UID is set, but the relay was not started as root: agent commands cannot start.")
    (home / "home").mkdir(parents=True, exist_ok=True)
    mcp_url = ""
    if mcp_socket:
        fwd = McpForwarder(mcp_socket, port)
        threading.Thread(target=fwd.serve_forever, daemon=True).start()
        mcp_url = f"http://127.0.0.1:{port}/mcp/"
    server = RelayServer(path, home, mcp_url)
    log.info("agent relay on %s (home %s, Docs' tools %s, agents as %s)", path, home, mcp_url or "off", agent_proc.run_as() or "the relay's uid")
    try:
        READY.write_text(str(os.getpid()))  # for the health check, which cannot reach the socket folder
    except OSError as exc:
        log.warning("ready file %s: %s", READY, exc)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if os.path.exists(path):
            os.unlink(path)
    sys.exit(0)


if __name__ == "__main__":
    main()
