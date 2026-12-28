"""Docs starts on a system without the POSIX parts of Python (Windows: the desktop app with its own server). The
standard library is stripped of them in a child process; the real thing is the smoke test of the desktop workflow."""
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
START = """
import os, signal, socket, socketserver, sys
import asyncio, logging.handlers, subprocess, tempfile, uuid, webbrowser  # these pick their own platform's code
import anthropic, fastapi.testclient, lxml.etree, mcp.server, mcp.client.streamable_http, numpy, PIL.Image, pypdf, pypdfium2, sqlalchemy, uvicorn, zxingcpp
NONE = {"fcntl", "grp", "pwd", "pty", "tty", "termios", "resource", "syslog", "uvloop"}
class Missing:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in NONE:
            raise ModuleNotFoundError(f"No module named {name!r} (as on Windows)", name=name)
for name in NONE:
    sys.modules.pop(name, None)
sys.meta_path.insert(0, Missing())
for mod, names in {
    os: ["getuid", "geteuid", "getgid", "getegid", "fork", "setsid", "killpg", "getpgid", "fchown", "chown", "lchown", "uname",
         "statvfs", "getgroups", "setuid", "setgid", "setgroups", "O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC", "O_NONBLOCK", "WNOHANG", "mkfifo"],
    signal: ["SIGKILL", "SIGHUP", "SIGUSR1", "SIGUSR2", "SIGALRM", "SIGCHLD", "SIGQUIT", "alarm", "setitimer"],
    socket: ["AF_UNIX", "SO_PEERCRED"],
    socketserver: ["UnixStreamServer", "ThreadingUnixStreamServer", "UnixDatagramServer", "ThreadingUnixDatagramServer", "ForkingMixIn"],
}.items():
    for name in names:
        if hasattr(mod, name):
            delattr(mod, name)
socket.socketpair = socket._fallback_socketpair  # asyncio's own pair, the way Windows makes it
from fastapi.testclient import TestClient
from app.main import create_app
with TestClient(create_app(), base_url="http://127.0.0.1") as c:
    assert c.get("/health").status_code == 200
    h = {"Authorization": "Bearer windows-token-0123456789"}
    assert c.get("/api/v1/documents").status_code == 401
    r = c.post("/api/v1/documents/upload", headers=h, files={"files": ("note.txt", b"Rechnung Nr. 17, zahlbar bis 15.01.2027", "text/plain")})
    assert r.status_code in (200, 201, 202), r.text
    r = c.get("/api/v1/documents", headers=h)
    assert r.status_code == 200, r.text
print("started")
"""


def test_docs_starts_without_the_posix_parts_of_python(tmp_path):
    env = {**os.environ, "DOCS_AUTH": "none", "DOCS_REQUIRE_TOKEN": "1", "DOCS_SERVICE_TOKEN": "windows-token-0123456789",
           "DOCS_DATA_DIR": str(tmp_path / "data"), "DOCS_LOCAL_APP": "desktop", "PYTHONPATH": str(BACKEND)}
    env.pop("DOCS_DATABASE_URL", None)
    r = subprocess.run([sys.executable, "-c", START], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=120, check=False)
    assert r.returncode == 0 and "started" in r.stdout, r.stderr[-3000:]
