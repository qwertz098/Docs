"""Password-protected PDFs (Paperless comparison, owner 2026-12-13: „und alles Offene dann auch noch umsetzen."): stored as
they came and marked; a person enters the password once and Docs keeps a machine-made unlocked copy for text and
pictures; the original stays bit for bit; the password is stored and logged nowhere; agents may not try passwords,
and wrong passwords slow down."""
import hashlib
import io
import logging

import pytest
from pypdf import PdfReader, PdfWriter

from conftest import pdf_with_text
from test_core import API, upload
from test_spaces import login, multi  # noqa: F401  (fixture)

PASSWORD = "Lohn-2025!geheim"


def locked_pdf(text: str = "Entgeltabrechnung Maerz 2025\nNetto 2.345,67 EUR\nDatum: 31.03.2025", user: str = PASSWORD,
               algorithm: str = "AES-256") -> bytes:
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf_with_text(text))))
    w.encrypt(user_password=user, owner_password="owner-" + (user or "x"), algorithm=algorithm)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _everything_stored(client) -> str:
    """Every row of every table as text (to look for the password)."""
    from sqlalchemy import inspect, text
    from app import db
    out = []
    with db.engine.connect() as c:
        for table in inspect(c).get_table_names():
            out += [repr(tuple(r)) for r in c.execute(text(f'SELECT * FROM "{table}"'))]
    return "\n".join(out)


def test_a_locked_pdf_is_stored_as_it_came_and_marked(client):
    data = locked_pdf()
    d = upload(client, "lohn.pdf", data)
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["text"] is None and full["fields"]["_locked"] is True
    assert full["files"][0]["sha256"] == hashlib.sha256(data).hexdigest() and len(full["files"]) == 1
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code in (404, 422)
    # a PDF with only an owner password (print or copy limits) opens without one: read as usual
    open_one = upload(client, "limits.pdf", locked_pdf("Rechnung 77 Datum: 03.03.2025", user=""))
    full = client.get(f"{API}/documents/{open_one['id']}").json()
    assert "Rechnung 77" in full["text"] and "_locked" not in full["fields"]


@pytest.mark.parametrize("algorithm", ["AES-256", "AES-128", "RC4-128"])
def test_a_person_unlocks_it_once_and_the_original_stays(client, caplog, algorithm):
    caplog.set_level(logging.DEBUG)
    data = locked_pdf(algorithm=algorithm)
    d = upload(client, "lohn.pdf", data)
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": "falsch"})
    assert r.status_code == 400 and r.json()["code"] == "wrong_password"
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})
    assert r.status_code == 200, r.text
    got = r.json()
    assert "Entgeltabrechnung" in got["text"] and got["fields"]["_locked"] is True  # the original still is; the copy is there
    assert got["suggestions"]["doc_date"]["value"] == "2025-03-31" and got["suggestions"]["doc_type"]["value"] == "payslip"
    original, copy = got["files"][0], got["files"][1]
    assert original["role"] == "main" and original["sha256"] == hashlib.sha256(data).hexdigest()
    assert client.get(f"{API}/files/{original['id']}").content == data  # bit for bit
    assert copy["role"] == "derived" and copy["filename"] == "lohn (unlocked).pdf"
    unlocked = client.get(f"{API}/files/{copy['id']}").content
    assert not PdfReader(io.BytesIO(unlocked)).is_encrypted and hashlib.sha256(unlocked).hexdigest() == copy["sha256"]
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/thumbnail").status_code == 200
    assert [x["id"] for x in client.get(f"{API}/documents", params={"q": "Entgeltabrechnung"}).json()["items"]] == [d["id"]]
    # reading again reads the copy; a second unlock is refused
    assert "Entgeltabrechnung" in client.post(f"{API}/documents/{d['id']}/reread", json={}).json()["text"]
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).json()["code"] == "already_unlocked"
    # the password is nowhere: not in the database (history included), not in the log
    history = client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]
    assert {"unlock", "unlock_failed"} <= {h["action"] for h in history}
    assert PASSWORD not in _everything_stored(client) and "falsch" not in _everything_stored(client)
    assert PASSWORD not in caplog.text


def test_agents_may_not_enter_passwords_and_wrong_ones_slow_down(client):
    from test_review6 import _agent_token
    d = upload(client, "lohn.pdf", locked_pdf())
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}, headers={"Authorization": f"Bearer {_agent_token()}"})
    assert r.status_code == 403 and r.json()["code"] == "people_only"
    codes = [client.post(f"{API}/documents/{d['id']}/unlock", json={"password": f"try-{i}"}).status_code for i in range(12)]
    assert codes[:10] == [400] * 10 and codes[-1] == 429
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).status_code == 429  # even the right one, for now
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": ""}).json()["code"] == "password_missing"
    other = upload(client, "a.txt", b"kein PDF", "text/plain")
    assert client.post(f"{API}/documents/{other['id']}/unlock", json={"password": "x"}).json()["code"] == "not_pdf"


def test_a_second_person_must_not_unlock(client, multi):  # noqa: F811
    login(client, "p1")
    d = upload(client, "lohn.pdf", locked_pdf())
    login(client, "p2")
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).status_code == 404


def test_unlocking_in_the_sandbox_sends_the_password_only_in_a_header(client, monkeypatch):
    import threading
    import time

    import httpx
    import uvicorn

    from app import sandbox_server
    from test_sandbox import _free_port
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
    sent = []
    real = httpx.post
    monkeypatch.setattr(httpx, "post", lambda url, **kw: sent.append((url, kw.get("params"), kw.get("headers"))) or real(url, **kw))
    try:
        d = upload(client, "lohn.pdf", locked_pdf())
        assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": "falsch"}).json()["code"] == "wrong_password"
        r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})
        assert r.status_code == 200 and "Entgeltabrechnung" in r.json()["text"]
    finally:
        server.should_exit = True
        th.join(5)
    unlocks = [x for x in sent if x[0].endswith("/v1/unlock")]
    assert len(unlocks) == 2 and unlocks[1][2]["X-Sandbox-Secret"] == PASSWORD
    assert all(PASSWORD not in repr(url) + repr(params) for url, params, _ in sent)
