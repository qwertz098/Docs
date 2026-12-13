"""Password-protected PDFs (Paperless comparison, owner 2026-12-13: „und alles Offene dann auch noch umsetzen."): stored as
they came and marked; a person enters the password once and Docs keeps a machine-made unlocked copy for text and
pictures; the original stays bit for bit; the password is stored and logged nowhere; agents may not try passwords,
and wrong passwords slow down."""
import base64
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
    assert len(unlocks) == 2 and base64.b64decode(unlocks[1][2]["X-Sandbox-Secret-B64"]).decode() == PASSWORD
    assert all(PASSWORD not in repr(url) + repr(params) for url, params, _ in sent)


# --- remembered passwords and the kept copy (owner 2026-12-13: „Gesperrte PDFs. Passwort mit ablegen und oder entsperren") ---

BANK = "Bank-2025/statement"


def _unlock(client, doc_id, password=PASSWORD, **kw):
    return client.post(f"{API}/documents/{doc_id}/unlock", json={"password": password, **kw})


def _everything_said(client, doc_ids) -> str:
    """Every answer a person or agent could get about the documents and the space: details, lists, history."""
    out = [client.get(f"{API}/documents/{i}").text for i in doc_ids]
    out += [client.get(f"{API}/audit", params={"document_id": i}).text for i in doc_ids]
    out.append(client.get(f"{API}/audit").text)
    space = client.get(f"{API}/documents/{doc_ids[0]}").json()["space_id"]
    out.append(client.get(f"{API}/spaces/{space}/pdf-passwords").text)
    return "\n".join(out)


def test_a_known_password_of_the_space_opens_new_locked_pdfs(client, caplog):
    caplog.set_level(logging.DEBUG)
    a = upload(client, "konto-01.pdf", locked_pdf("Kontoauszug Januar 2025\nSaldo 1.234,56 EUR", user=BANK))
    r = _unlock(client, a["id"], BANK, remember=True, remember_for="space", label="Kontoauszüge Bank")
    assert r.status_code == 200, r.text
    assert r.json()["pdf_password"] == {"id": r.json()["pdf_password"]["id"], "scope": "space", "label": "Kontoauszüge Bank"}
    # the next statement of the bank opens by itself: the copy is kept, the text is read from it
    b = upload(client, "konto-02.pdf", locked_pdf("Kontoauszug Februar 2025\nSaldo 2.000,00 EUR", user=BANK))
    full = client.get(f"{API}/documents/{b['id']}").json()
    assert "Kontoauszug Februar" in full["text"] and full["fields"]["_locked"] is True
    copy = next(f for f in full["files"] if f["role"] == "derived")
    assert copy["derived"]["how"] == "unlocked"
    assert full["pdf_password"]["scope"] == "space" and client.get(f"{API}/documents/{b['id']}/page/1").status_code == 200
    history = client.get(f"{API}/audit", params={"document_id": b["id"]}).json()["items"]
    auto = next(h for h in history if h["action"] == "unlock")
    assert auto["detail"]["auto"] is True and auto["detail"]["password"] == full["pdf_password"]["id"]
    # another password: tried, skipped silently, logged by id only; the PDF waits for its password as before
    c = upload(client, "lohn.pdf", locked_pdf())
    full = client.get(f"{API}/documents/{c['id']}").json()
    assert full["text"] is None and len(full["files"]) == 1 and full["pdf_password"] is None
    assert "does not open document" in caplog.text
    # the space's settings list it by name, never the value
    items = client.get(f"{API}/spaces/{full['space_id']}/pdf-passwords").json()["items"]
    assert len(items) == 1 and items[0]["label"] == "Kontoauszüge Bank" and items[0]["scope"] == "space"
    assert items[0]["opened_count"] == 2 and items[0]["last_used_at"] and items[0]["usable"] is True
    assert set(items[0]) == {"id", "scope", "label", "document_id", "document_title", "created_at", "created_by", "last_used_at",
                             "opened_count", "usable", "stored_opened", "stored_pending"}
    # the same password remembered again is kept once
    d = upload(client, "konto-03.pdf", locked_pdf("Kontoauszug Maerz 2025", user="anders"))
    assert _unlock(client, d["id"], "anders", remember=True, remember_for="space", label="Zweite Bank").status_code == 200
    assert len(client.get(f"{API}/spaces/{full['space_id']}/pdf-passwords").json()["items"]) == 2
    # the password is nowhere in clear text: database (history included), log, answers
    stored, said = _everything_stored(client), _everything_said(client, [a["id"], b["id"], c["id"], d["id"]])
    for secret in (BANK, "anders"):
        assert secret not in stored and secret not in caplog.text and secret not in said
    assert "gAAAA" in stored  # Fernet tokens: stored encrypted


def test_a_password_remembered_for_one_document_opens_its_new_versions(client):
    from test_erp_link import b64
    d = upload(client, "lohn.pdf", locked_pdf())
    r = _unlock(client, d["id"], remember=True)
    assert r.status_code == 200 and r.json()["pdf_password"]["scope"] == "document" and r.json()["pdf_password"]["label"] == "lohn"
    other = upload(client, "lohn-2.pdf", locked_pdf("Entgeltabrechnung Juni 2025"))  # only this document: not tried on others
    assert client.get(f"{API}/documents/{other['id']}").json()["text"] is None
    v = client.post(f"{API}/documents/{d['id']}/versions-base64",
                    json={"filename": "lohn-april.pdf", "content_base64": b64(locked_pdf("Entgeltabrechnung April 2025\nNetto 2.400,00 EUR")),
                          "content_type": "application/pdf"})
    assert v.status_code == 200, v.text
    doc = v.json()["document"]
    assert "2.400,00" in doc["text"] and [(f["role"], f["version"]) for f in doc["files"]] == [("main", 1), ("main", 2), ("derived", 2)]
    items = client.get(f"{API}/spaces/{doc['space_id']}/pdf-passwords").json()["items"]
    assert [(x["scope"], x["document_id"], x["document_title"], x["opened_count"]) for x in items] == [("document", d["id"], "lohn", 2)]
    # the name must not be the password
    assert _unlock(client, other["id"], remember=True, label=PASSWORD).json()["code"] == "label_is_password"


def test_forgetting_a_password(client):
    a = upload(client, "konto-01.pdf", locked_pdf("Kontoauszug Januar 2025", user=BANK))
    pw = _unlock(client, a["id"], BANK, remember=True, remember_for="space", label="Bank").json()["pdf_password"]
    r = client.delete(f"{API}/pdf-passwords/{pw['id']}")
    assert r.status_code == 200, r.text
    full = client.get(f"{API}/documents/{a['id']}").json()
    assert full["pdf_password"] is None and "Kontoauszug Januar" in full["text"]  # the copy stays
    assert client.get(f"{API}/spaces/{full['space_id']}/pdf-passwords").json()["items"] == []
    b = upload(client, "konto-02.pdf", locked_pdf("Kontoauszug Februar 2025", user=BANK))
    assert client.get(f"{API}/documents/{b['id']}").json()["text"] is None  # no longer tried
    assert client.delete(f"{API}/pdf-passwords/{pw['id']}").status_code == 404
    assert "pdf_password_forget" in {h["action"] for h in client.get(f"{API}/audit").json()["items"]}


def test_agents_never_see_or_set_passwords_but_profit(client):
    from test_review6 import _agent_token
    head = {"Authorization": f"Bearer {_agent_token()}"}
    a = upload(client, "konto-01.pdf", locked_pdf("Kontoauszug Januar 2025", user=BANK))
    r = client.post(f"{API}/documents/{a['id']}/unlock", json={"password": BANK, "remember": True, "remember_for": "space"}, headers=head)
    assert r.status_code == 403 and r.json()["code"] == "people_only"
    pw = _unlock(client, a["id"], BANK, remember=True, remember_for="space").json()["pdf_password"]
    space = client.get(f"{API}/documents/{a['id']}").json()["space_id"]
    assert client.get(f"{API}/spaces/{space}/pdf-passwords", headers=head).json()["code"] == "people_only"
    assert client.delete(f"{API}/pdf-passwords/{pw['id']}", headers=head).json()["code"] == "people_only"
    # an agent's upload is opened with the space's known password all the same
    r = client.post(f"{API}/documents/upload", files={"files": ("konto-02.pdf", locked_pdf("Kontoauszug Februar 2025", user=BANK), "application/pdf")},
                    headers=head)
    got = client.get(f"{API}/documents/{r.json()['added'][0]['id']}", headers=head).json()
    assert "Kontoauszug Februar" in got["text"] and BANK not in repr(got)


def test_only_writers_and_administrators_manage_a_spaces_passwords(client, multi):  # noqa: F811
    spaces = login(client, "p1")
    space = spaces["P1"]["id"]
    a = upload(client, "konto.pdf", locked_pdf("Kontoauszug Januar 2025", user=BANK))
    pw = _unlock(client, a["id"], BANK, remember=True, remember_for="space", label="Bank").json()["pdf_password"]
    client.post(f"{API}/spaces/{space}/members", json={"user_id": multi["p2"], "access": "read"})
    login(client, "p2")  # may read, not write: no list, no forgetting
    assert client.get(f"{API}/spaces/{space}/pdf-passwords").status_code == 403
    assert client.delete(f"{API}/pdf-passwords/{pw['id']}").status_code == 404
    login(client, "p3")
    assert client.get(f"{API}/spaces/{space}/pdf-passwords").status_code == 403
    login(client, "me")  # an administrator: the names, not the documents of someone else's space
    assert [x["label"] for x in client.get(f"{API}/spaces/{space}/pdf-passwords").json()["items"]] == ["Bank"]
    login(client, "p1")
    assert client.delete(f"{API}/pdf-passwords/{pw['id']}").status_code == 200


def _restore_elsewhere(client, tmp_path, monkeypatch, key: str):
    """A backup set of this installation restored into a new one (started once, as compose does) with `key` as its
    secret key; returns the set."""
    from app import db, importer
    from app.config import settings
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    monkeypatch.setattr(settings, "secret_key", key)
    if settings.is_sqlite:
        url = f"sqlite:///{other / 'docs.sqlite3'}"
    else:
        from conftest import database_url
        url = database_url(tmp_path)
    monkeypatch.setattr(settings, "database_url", url)
    from app.main import create_app
    create_app(url, jobs=False)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert res.errors == [], res.errors
    return root


@pytest.mark.parametrize("key", ["test-secret", "another-machine"])
def test_backup_keeps_the_unlocked_copy_and_the_encrypted_passwords(client, tmp_path, monkeypatch, caplog, key):
    import json
    caplog.set_level(logging.DEBUG)
    data = locked_pdf()
    a = upload(client, "lohn.pdf", data)
    _unlock(client, a["id"], remember=True)
    b = upload(client, "konto-01.pdf", locked_pdf("Kontoauszug Januar 2025", user=BANK))
    _unlock(client, b["id"], BANK, remember=True, remember_for="space", label="Bank")
    assert client.post(f"{API}/integrity/run", json={}).json()["files"] == 4  # two originals, two copies
    root = _restore_elsewhere(client, tmp_path, monkeypatch, key)
    # the set: the copy next to its original, marked machine-made; the passwords only encrypted
    meta = json.loads((root / "docs.json").read_text())
    files = next(d for d in meta["documents"] if d["id"] == a["id"])["files"]
    assert [(f["role"], f.get("derived", {}).get("how")) for f in files] == [("main", None), ("derived", "unlocked")]
    assert files[1]["backup_path"].endswith("_unlocked.pdf") and files[1]["derived"]["from_sha256"] == hashlib.sha256(data).hexdigest()
    set_text = "".join(p.read_text(errors="ignore") for p in root.rglob("*") if p.is_file() and p.suffix in (".json", ".md", ".txt", ".html", ".csv"))
    assert PASSWORD not in set_text and BANK not in set_text
    rows = json.loads((root / "data" / "pdf_password.json").read_text())["rows"]
    assert len(rows) == 2
    # after the restore: no password needed – text, pages, the copy itself, and the original bit for bit
    full = client.get(f"{API}/documents/{a['id']}").json()
    assert "Entgeltabrechnung" in full["text"] and full["fields"]["_locked"] is True
    original, copy = full["files"][0], full["files"][1]
    assert client.get(f"{API}/files/{original['id']}").content == data and copy["role"] == "derived"
    assert not PdfReader(io.BytesIO(client.get(f"{API}/files/{copy['id']}").content)).is_encrypted
    assert client.get(f"{API}/documents/{a['id']}/page/1").status_code == 200
    assert client.post(f"{API}/integrity/run", json={}).json()["problems"] == []
    items = {x["label"]: x for x in client.get(f"{API}/spaces/{full['space_id']}/pdf-passwords").json()["items"]}
    assert set(items) == {"lohn", "Bank"}
    c = upload(client, "konto-02.pdf", locked_pdf("Kontoauszug Februar 2025", user=BANK))
    got = client.get(f"{API}/documents/{c['id']}").json()
    if key == "test-secret":  # the same key: the passwords work as before
        assert all(x["usable"] for x in items.values()) and "Kontoauszug Februar" in got["text"]
    else:  # another key: the copies still work; the passwords are unusable but harmless (skipped, can be forgotten)
        assert not any(x["usable"] for x in items.values()) and got["text"] is None and len(got["files"]) == 1
        assert "cannot be decrypted" in caplog.text
        assert client.delete(f"{API}/pdf-passwords/{items['Bank']['id']}").status_code == 200
    assert PASSWORD not in caplog.text and BANK not in caplog.text


def test_restore_with_the_database_copy_brings_the_copy_back(client, tmp_path, monkeypatch):
    from app import backup, db
    from app.config import settings
    if not settings.is_sqlite:
        pytest.skip("the database copy exists for SQLite only")
    a = upload(client, "lohn.pdf", locked_pdf())
    _unlock(client, a["id"], remember=True)
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{other / 'docs.sqlite3'}")
    backup.restore(root)
    from app.main import create_app
    create_app(settings.database_url, jobs=False)
    copy = client.get(f"{API}/documents/{a['id']}").json()["files"][1]
    assert copy["role"] == "derived" and not PdfReader(io.BytesIO(client.get(f"{API}/files/{copy['id']}").content)).is_encrypted
    assert client.get(f"{API}/documents/{a['id']}/page/1").status_code == 200


def test_a_newly_remembered_space_password_opens_the_stored_locked_pdfs(client, caplog, monkeypatch):
    """Owner 2026-12-13 („2 ja“): a password remembered for the space is also tried on the space's PDFs stored still
    locked – only it, once each, in chunks (the first right away, the rest by the job), never on other passwords' PDFs."""
    from app import db, pdflock
    caplog.set_level(logging.DEBUG)
    stored = [upload(client, f"konto-0{i}.pdf", locked_pdf(f"Kontoauszug {month} 2025", user=BANK)) for i, month in
              enumerate(("Januar", "Februar", "Maerz", "April"), 1)]
    other = upload(client, "lohn.pdf", locked_pdf())  # another password: stays locked
    monkeypatch.setattr(pdflock, "STORED_CHUNK", 2)
    r = _unlock(client, stored[0]["id"], BANK, remember=True, remember_for="space", label="Bank")
    assert r.status_code == 200, r.text
    first = r.json()["stored"]  # the first chunk: two tries (the other password's PDF may be one of them)
    assert first["pending"] is True and first["opened"] in (1, 2)
    space = r.json()["space_id"]
    item = client.get(f"{API}/spaces/{space}/pdf-passwords").json()["items"][0]
    assert (item["stored_opened"], item["stored_pending"]) == (first["opened"], True)
    with db.SessionLocal() as s:  # the job every minute does the rest
        assert pdflock.stored_job(s) == 3 - first["opened"]
    item = client.get(f"{API}/spaces/{space}/pdf-passwords").json()["items"][0]
    assert (item["stored_opened"], item["stored_pending"], item["opened_count"]) == (3, False, 4)
    for d in stored:
        got = client.get(f"{API}/documents/{d['id']}").json()
        assert "Kontoauszug" in got["text"] and got["pdf_password"]["label"] == "Bank"
    assert client.get(f"{API}/documents/{other['id']}").json()["text"] is None
    hist = client.get(f"{API}/audit", params={"document_id": stored[2]["id"]}).json()["items"]
    assert any(h["action"] == "unlock" and h["detail"].get("auto") for h in hist)
    assert BANK not in caplog.text and BANK not in _everything_said(client, [d["id"] for d in stored])
    with db.SessionLocal() as s:  # nothing pending: the job does nothing
        assert pdflock.stored_job(s) == 0


def test_the_stored_try_leaves_app_documents_and_the_trash_alone(client):
    from app import db, models as m, pdflock
    a = upload(client, "konto-01.pdf", locked_pdf("Kontoauszug Januar 2025", user=BANK))
    b = upload(client, "konto-02.pdf", locked_pdf("Kontoauszug Februar 2025", user=BANK))
    c = upload(client, "konto-03.pdf", locked_pdf("Kontoauszug Maerz 2025", user=BANK))
    client.delete(f"{API}/documents/{c['id']}")
    with db.SessionLocal() as s:  # as if an app owned it (in a person's space only for this test)
        s.get(m.Document, b["id"]).owner_app = "erp"
        s.commit()
    r = _unlock(client, a["id"], BANK, remember=True, remember_for="space")
    assert r.json()["stored"] == {"opened": 0, "pending": False}
    with db.SessionLocal() as s:
        assert len([f for f in s.get(m.Document, b["id"]).files if f.role == "derived" and (f.check_detail or {}).get("derived") == "unlocked"]) == 0
        assert pdflock.stored_job(s) == 0
