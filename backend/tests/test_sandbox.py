"""Optional sandbox: files are checked and read in a separate server; if it is down, files go to quarantine."""
import socket
import threading
import time

import uvicorn

from conftest import pdf_with_text
from test_core import API


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_sandbox_checks_and_reads_and_fails_closed(client, monkeypatch):
    from app import sandbox_server
    monkeypatch.setattr(sandbox_server, "START_METHOD", "fork")
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(sandbox_server.app, host="127.0.0.1", port=port, log_level="warning"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.1)
    monkeypatch.setenv("DOCS_SANDBOX_URL", f"http://127.0.0.1:{port}")
    monkeypatch.setenv("DOCS_SANDBOX_TOKEN", "t0k3n")
    r = client.post(f"{API}/documents/upload", files={"files": ("brief.pdf", pdf_with_text("Brief aus der Sandbox\nHDI Versicherung"), "application/pdf")})
    d = r.json()["added"][0]
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert "Sandbox" in (full["text"] or "")
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/thumbnail").status_code == 200
    server.should_exit = True
    th.join(5)
    r = client.post(f"{API}/documents/upload", files={"files": ("zwei.pdf", pdf_with_text("Noch ein Brief"), "application/pdf")}).json()
    assert not r["added"] and "quarantine" in r["errors"][0]["message"]
