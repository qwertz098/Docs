"""Stored files encrypted on the disk (filecrypt.py, fileencryption.py, storage.py): the switch, turning files over
without losing one, keys, backup and restore, and the script that reads them without Docs."""
import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from test_core import API, pdf_with_text, upload

TOOL = Path(__file__).resolve().parents[2] / "tools" / "docs-decrypt.py"


@pytest.fixture(autouse=True)
def _fresh(monkeypatch, tmp_path):
    from app import fileencryption
    from app.config import settings
    fileencryption._failed.clear()
    monkeypatch.setattr(settings, "files_key", "")
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))


def _new_key() -> str:
    return base64.b64encode(os.urandom(32)).decode()


def _disk() -> dict[str, bytes]:
    from app.config import settings
    return {p.relative_to(settings.storage_dir).as_posix(): p.read_bytes() for p in settings.storage_dir.rglob("*") if p.is_file()}


def _follow(**kw) -> int:
    from app import db, fileencryption
    with db.SessionLocal() as s:
        return fileencryption.follow(s, **kw)


def _switch(client, on: bool) -> dict:
    r = client.put(f"{API}/file-encryption", json={"encrypted": on})
    assert r.status_code == 200, r.text
    return r.json()


def _sealed(data: bytes) -> bool:
    from app import filecrypt
    return filecrypt.is_sealed(data)


def _main(d: dict) -> dict:
    return next(f for f in d["files"] if f["role"] == "main")


def _same(client, d: dict, data: bytes) -> None:
    r = client.get(f"{API}/files/{_main(d)['id']}")
    assert r.status_code == 200 and r.content == data


def test_a_new_installation_encrypts_every_file_and_everything_still_works(client):
    pdf = pdf_with_text("Rechnung Stadtwerke Musterstadt Strom")
    d = upload(client, "a.pdf", pdf)
    disk = _disk()
    assert len(disk) >= 2 and all(_sealed(x) for x in disk.values())  # the original and its preview
    assert not any(b"Stadtwerke" in x or b"%PDF" in x for x in disk.values())
    _same(client, d, pdf)
    for path in ("thumbnail", "page/1"):
        assert client.get(f"{API}/documents/{d['id']}/{path}").status_code == 200, path
    assert client.post(f"{API}/documents/{d['id']}/working").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/working.pdf").content.startswith(b"%PDF")
    assert [x["id"] for x in client.get(f"{API}/documents", params={"q": "Stadtwerke"}).json()["items"]] == [d["id"]]
    out = client.get(f"{API}/file-encryption").json()
    assert out["encrypted"] and out["waiting"] == out["locked"] == out["failed"] == 0 and out["key_in"] == "file" and out["files"] == len(_disk())
    from app import filecrypt
    if os.name == "posix":
        assert filecrypt.key_file().stat().st_mode & 0o077 == 0
    assert client.post(f"{API}/integrity/run").json()["problems"] == []


def test_switching_off_and_on_turns_every_file_and_loses_none(client):
    texts = {n: pdf_with_text(f"Brief Nummer {n}") for n in range(3)}
    docs = {n: upload(client, f"{n}.pdf", x) for n, x in texts.items()}
    out = _switch(client, False)
    assert not out["encrypted"] and out["waiting"] == len(_disk())
    assert _follow() == out["waiting"]
    disk = _disk()
    assert not any(_sealed(x) for x in disk.values())
    assert sorted(hashlib.sha256(x).hexdigest() for x in texts.values()) == sorted(
        hashlib.sha256(x).hexdigest() for k, x in disk.items() if k.startswith("v/"))  # bit for bit
    new = upload(client, "neu.txt", b"liegt offen", "text/plain")
    assert _disk()[_key(new)] == b"liegt offen"
    assert _switch(client, True)["waiting"] == len(_disk())
    assert client.get(f"{API}/files/{_main(new)['id']}").content == b"liegt offen"  # readable before its turn too
    _follow()
    assert all(_sealed(x) for x in _disk().values()) and client.get(f"{API}/file-encryption").json()["waiting"] == 0
    for n, d in docs.items():
        _same(client, d, texts[n])
    assert _follow() == 0
    log = client.get(f"{API}/audit").json()
    assert sum(1 for x in log["items"] if x["action"] == "file_encryption") == 2


def _key(d: dict) -> str:
    from app import db
    from app import models as m
    with db.SessionLocal() as s:
        return s.get(m.StoredFile, _main(d)["id"]).storage_key


def test_an_installation_with_files_stays_as_it_is_until_somebody_switches_it_on(client):
    from app import db, fileencryption
    from app import models as m
    _switch(client, False)
    d = upload(client, "alt.txt", b"von frueher", "text/plain")
    _follow()
    with db.SessionLocal() as s:
        s.delete(s.get(m.Setting, fileencryption.KEY))  # a database from before
        s.commit()
        fileencryption.seed(s)
        assert not fileencryption.wanted(s)
    assert _follow() == 0 and _disk()[_key(d)] == b"von frueher"


def test_a_file_that_looks_encrypted_comes_back_as_it_was_filed(client):
    """Someone files a file of the storage itself: Docs must hand out exactly that, also with encryption off."""
    from app import filecrypt
    fake = filecrypt.seal(b"innen", filecrypt.Key(os.urandom(32)))
    own = filecrypt.seal(b"innen", (filecrypt.keys() or [filecrypt.make_key()])[0])
    from app import storage
    for on in (True, False):
        for n, data in enumerate((fake, own)):
            key = f"v/{on}{n}"
            mark = storage.put(key, data, on)
            assert storage.get(key) == data and mark.startswith("kept:") == (not on)
            for turn in (not on, on, on):
                storage.turn(key, hashlib.sha256(data).hexdigest(), turn)
                assert storage.get(key) == data


def test_a_new_key_put_first_takes_over_and_the_old_one_may_go(client, monkeypatch):
    from app import filecrypt
    from app.config import settings
    d = upload(client, "a.txt", b"Schluesselwechsel", "text/plain")
    old = filecrypt.key_file().read_text()
    monkeypatch.setattr(settings, "files_key", _new_key())
    assert client.get(f"{API}/file-encryption").json()["waiting"] == len(_disk())
    _same(client, d, b"Schluesselwechsel")
    _follow()
    filecrypt.key_file().unlink()
    _same(client, d, b"Schluesselwechsel")
    out = client.get(f"{API}/file-encryption").json()
    assert out["waiting"] == out["locked"] == 0 and out["key_in"] == "env"
    assert old


def test_without_its_key_nothing_is_overwritten_and_no_second_key_is_made(client):
    from app import filecrypt
    d = upload(client, "a.txt", b"Schluessel weg", "text/plain")
    kept, before = filecrypt.key_file().read_text(), _disk()
    filecrypt.key_file().unlink()
    r = client.get(f"{API}/files/{_main(d)['id']}")
    assert r.status_code == 503 and r.json()["code"] == "file_key_missing"
    r = client.post(f"{API}/documents/upload", files={"files": ("b.txt", b"neu", "text/plain")})
    assert "file_key_missing" in r.text or r.status_code == 503, r.text
    assert client.get(f"{API}/file-encryption").json()["locked"] == len(before)
    _switch(client, False)
    assert _follow() == 0
    _switch(client, True)
    assert _follow() == 0
    problems = client.post(f"{API}/integrity/run").json()["problems"]
    assert problems and all(p.startswith("no key:") for p in problems)
    assert not filecrypt.key_file().exists() and _disk() == before
    filecrypt.key_file().write_text(kept)
    _same(client, d, b"Schluessel weg")


def test_a_changed_file_is_noticed_and_left_alone(client):
    from app.config import settings
    d = upload(client, "a.txt", b"unversehrt", "text/plain")
    p = settings.storage_dir / _key(d)
    raw = bytearray(p.read_bytes())
    raw[-1] ^= 1
    p.write_bytes(raw)
    assert client.get(f"{API}/files/{_main(d)['id']}").status_code == 500
    assert any(x.startswith("changed:") for x in client.post(f"{API}/integrity/run").json()["problems"])
    _switch(client, False)
    _follow()
    assert p.read_bytes() == bytes(raw)
    out = client.get(f"{API}/file-encryption").json()
    assert out["waiting"] == out["failed"] == 1


def test_stopped_half_way_the_file_is_whole_and_no_copy_stays(client, monkeypatch):
    from app import fileencryption, storage
    from app.config import settings
    d = upload(client, "a.txt", b"mitten im Umstellen", "text/plain")
    before = _disk()
    _switch(client, False)

    def power_cut(src, dst):
        raise KeyboardInterrupt
    with monkeypatch.context() as mp:
        mp.setattr(storage.os, "replace", power_cut)
        with pytest.raises(KeyboardInterrupt):
            _follow()
    assert _disk() == before
    (settings.storage_dir / (_key(d) + storage.HALF)).write_bytes(b"mitten im Umst")  # the process was killed: no cleaning up
    _switch(client, True)
    fileencryption._tidied.clear()  # the next start
    _follow()
    assert _disk() == before
    _same(client, d, b"mitten im Umstellen")


def test_a_file_deleted_while_it_is_turned_does_not_come_back(client, monkeypatch):
    from app import storage
    d = upload(client, "a.txt", b"wird geloescht", "text/plain")
    key = _key(d)
    real = storage.filecrypt.unseal

    def meanwhile(raw):
        if not storage.filecrypt.is_sealed(raw):  # reading the new form back: just before it takes the place
            storage.remove(key)
        return real(raw)
    monkeypatch.setattr(storage.filecrypt, "unseal", meanwhile)
    with pytest.raises(FileNotFoundError):
        storage.turn(key, hashlib.sha256(b"wird geloescht").hexdigest(), False)
    assert key not in _disk() and key + storage.HALF not in _disk()


def test_a_full_disk_stops_the_run_and_the_next_one_goes_on(client, monkeypatch):
    import errno
    from app import storage
    upload(client, "a.txt", b"eins", "text/plain")
    upload(client, "b.txt", b"zwei", "text/plain")
    _switch(client, False)
    calls = []

    def full(*a):
        calls.append(a)
        raise OSError(errno.ENOSPC, "No space left on device")
    with monkeypatch.context() as mp:
        mp.setattr(storage, "turn", full)
        assert _follow() == 0 and len(calls) == 1
    assert _follow() == len(_disk())


def test_files_that_are_away_for_a_while_do_not_count_as_done(client, monkeypatch):
    from app import db, filecrypt, fileencryption
    from app import models as m
    from app.config import settings
    d = upload(client, "a.txt", b"auf dem NAS", "text/plain")
    n = len(_disk())
    monkeypatch.setattr(settings, "files_key", _new_key())
    away = settings.storage_dir.with_name("away")
    settings.storage_dir.rename(away)  # not mounted: no folder, then an empty one
    assert _follow() == 0
    settings.storage_dir.mkdir()
    assert _follow() == 0 and not fileencryption._failed
    settings.storage_dir.rmdir()
    away.rename(settings.storage_dir)
    p = settings.storage_dir / _key(d)
    p.rename(p.with_name("aside"))
    assert _follow() == n - 1
    out = client.get(f"{API}/file-encryption").json()
    assert out["waiting"] == out["failed"] == 1
    p.with_name("aside").rename(p)
    fileencryption._failed.clear()  # ten minutes later
    assert _follow() == 1
    with db.SessionLocal() as s:
        assert {x.sealed for x in s.query(m.StoredFile)} == {filecrypt.keys()[0].id}


def test_one_file_that_breaks_the_reader_does_not_hold_up_the_others(client, monkeypatch):
    from app import storage
    upload(client, "a.txt", b"eins", "text/plain")
    upload(client, "b.txt", b"zwei", "text/plain")
    _switch(client, False)
    real, seen = storage.turn, []

    def turn(*a):
        seen.append(a)
        if len(seen) == 1:
            raise MemoryError
        return real(*a)
    monkeypatch.setattr(storage, "turn", turn)
    assert _follow() == len(_disk()) - 1


def test_the_key_file_may_be_saved_by_a_windows_editor(client):
    from app import filecrypt
    d = upload(client, "a.txt", b"BOM", "text/plain")
    p = filecrypt.key_file()
    p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes().replace(b"\n", b"\r\n") + _new_key().encode())
    _same(client, d, b"BOM")
    assert len(filecrypt.keys()) == 2


def test_quarantine_is_encrypted_and_turned_too(client):
    from app import db
    from app import models as m
    r = client.post(f"{API}/documents/upload", files={"files": ("x.pdf", pdf_with_text("Hallo").replace(b"/Type /Catalog", b"/Type /Catalog /OpenAction << /S /JavaScript /JS (1) >>", 1), "application/pdf")})
    with db.SessionLocal() as s:
        q = s.query(m.Quarantine).filter_by(status="held").first()
        if q is None:
            pytest.fail(r.text)
        key, mark, qid = q.storage_key, q.sealed, q.id
    assert _sealed(_disk()[key]) and mark
    _switch(client, False)
    _follow()
    assert _disk()[key].startswith(b"%PDF")
    _switch(client, True)
    _follow()
    assert client.post(f"{API}/quarantine/{qid}/release", json={}).status_code == 200


@pytest.mark.parametrize("on", [True, False])
def test_a_backup_set_is_readable_and_a_restore_keeps_the_setting(client, tmp_path, monkeypatch, on):
    from app import backup, db, fileencryption
    from app.config import settings
    if not settings.is_sqlite:
        pytest.skip("the database copy exists for SQLite only; test_backup_complete covers the other way")
    if not on:
        _switch(client, False)
    d = upload(client, "a.txt", b"in der Sicherung lesbar", "text/plain")
    name = client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    root = tmp_path / "backups" / name
    assert [p.read_bytes() for p in (root / "files").rglob("*") if p.is_file()] == [b"in der Sicherung lesbar"]
    assert not list(root.rglob("files.key")) and backup.verify(root) == []
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{other / 'docs.sqlite3'}")
    held = sorted(p.name for p in (root / "database").iterdir())
    real, uris = backup.sqlite3.connect, []
    monkeypatch.setattr(backup.sqlite3, "connect", lambda *a, **k: uris.append(str(a[0])) or real(*a, **k))
    backup.restore(root)
    assert any("immutable=1" in u for u in uris) and sorted(p.name for p in (root / "database").iterdir()) == held  # a set may be read-only
    assert {_sealed(x) for x in _disk().values()} == {on}
    _same(client, d, b"in der Sicherung lesbar")
    with db.SessionLocal() as s:
        assert fileencryption.wanted(s) is on and fileencryption._out(s).waiting == fileencryption._out(s).locked == 0


def test_the_integrity_run_finds_a_file_put_back_by_hand(client):
    from app.config import settings
    d = upload(client, "a.txt", b"aus der Sicherung kopiert", "text/plain")
    (settings.storage_dir / _key(d)).write_bytes(b"aus der Sicherung kopiert")
    assert client.post(f"{API}/integrity/run").json()["problems"] == []
    assert client.get(f"{API}/file-encryption").json()["waiting"] == 1
    _follow()
    assert _sealed(_disk()[_key(d)])


def test_the_script_reads_the_files_without_docs(client, tmp_path):
    from app import filecrypt
    from app.config import settings
    pdf = pdf_with_text("Ohne Docs lesbar")
    d = upload(client, "a.pdf", pdf)
    client.patch(f"{API}/documents/{d['id']}", json={"title": "Vertrag: Strom/Gas"})
    run = [sys.executable, "-I", str(TOOL), "--key-file", str(filecrypt.key_file()), "--out"]
    r = subprocess.run([*run, str(tmp_path / "a"), str(settings.storage_dir)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "a" / (_key(d) + ".pdf")).read_bytes() == pdf
    assert len([p for p in (tmp_path / "a").rglob("*") if p.is_file()]) == len(_disk())
    r = subprocess.run([*run, str(tmp_path / "a"), str(settings.storage_dir)], capture_output=True, text=True)
    assert r.returncode == 1 and "File exists" in r.stderr and "Traceback" not in r.stderr  # nothing is overwritten
    if settings.is_sqlite:
        r = subprocess.run([*run, str(tmp_path / "b"), "--database", str(tmp_path / "docs.sqlite3"), str(settings.storage_dir)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        (one,) = [p for p in (tmp_path / "b").rglob("*") if p.is_file()]
        assert "Vertrag_ Strom_Gas_v1" in one.name and one.suffix == ".pdf" and one.read_bytes() == pdf
    (tmp_path / "wrong.key").write_text(_new_key())
    r = subprocess.run([*run[:3], "--key-file", str(tmp_path / "wrong.key"), "--out", str(tmp_path / "c"), str(settings.storage_dir)], capture_output=True, text=True)
    assert r.returncode == 1 and "needs another key" in r.stderr


def test_a_mistyped_key_stops_the_start(client, monkeypatch):
    from app import filecrypt
    from app.config import settings
    monkeypatch.setattr(settings, "files_key", "geheim")
    with pytest.raises(RuntimeError, match="DOCS_FILES_KEY"):
        filecrypt.keys()
    a, b = _new_key(), _new_key()
    monkeypatch.setattr(settings, "files_key", f"{a}, {b}")
    assert [base64.b64encode(k.raw).decode() for k in filecrypt.keys()] == [a, b]
    monkeypatch.setattr(settings, "files_key", base64.b64decode(a).hex())  # openssl rand -hex 32, as for the other secrets
    assert base64.b64encode(filecrypt.keys()[0].raw).decode() == a
    assert a not in repr(filecrypt.keys())


def test_only_administrators_and_no_agents(client):
    from app import commands
    c = commands.REGISTRY["file_encryption.save"]
    assert c.admin and c.people_only and commands.REGISTRY["file_encryption.get"].admin
    assert json.loads(client.get("/openapi.json").text)["paths"][f"{API}/file-encryption"]


@pytest.mark.parametrize("encrypted", [True, False])
def test_the_archive_drive_hands_out_the_plain_file_in_every_range(client, encrypted):
    """The desktop app's drive reads ranges (api_devices.drive_file); over a megabyte, so several pieces."""
    _switch(client, encrypted)
    pdf = pdf_with_text("Mietvertrag Wohnung")
    pdf += b"\n% " + bytes(65 + i % 26 for i in range(2_500_000)) + b"\n%%EOF\n"
    d = upload(client, "gross.pdf", pdf)
    big = [x for x in _disk().values() if len(x) > 2_000_000]  # the original as it lies on the disk
    assert big and all(_sealed(x) is encrypted for x in big)
    url = f"{API}/device/drive/files/{d['id']}"
    r = client.get(url)
    assert r.content == pdf and r.headers["content-length"] == str(len(pdf))
    for a, b in ((0, 9), (1_048_570, 1_048_585), (1_048_576, 2_300_000), (len(pdf) - 5, len(pdf) - 1)):
        r = client.get(url, headers={"Range": f"bytes={a}-{b}"})
        assert r.status_code == 206 and r.content == pdf[a:b + 1] and r.headers["content-range"] == f"bytes {a}-{b}/{len(pdf)}"


def test_a_drive_file_without_its_key_is_an_error_and_not_a_cut_off_file(client):
    from app import filecrypt
    d = upload(client, "a.pdf", pdf_with_text("Strom"))
    filecrypt.key_file().write_text(_new_key() + "\n")
    assert client.get(f"{API}/device/drive/files/{d['id']}").status_code == 503


@pytest.mark.parametrize("encrypted", [True, False])
def test_a_webdav_upload_under_a_temporary_name_waits_encrypted(client, encrypted):
    from app import dav as webdav
    from test_dav import dav, enable, stack
    _switch(client, encrypted)
    h, pdf = enable(client), pdf_with_text("Mietvertrag Wohnung")
    assert dav(client, "PUT", "vertrag.pdf.part", h, pdf).status_code == 201
    (waiting,) = [p.read_bytes() for p in webdav.staging_dir().iterdir()]
    assert _sealed(waiting) is encrypted and (waiting == pdf) is not encrypted
    assert dav(client, "MOVE", "vertrag.pdf.part", h, Destination="/dav/vertrag.pdf").status_code == 201
    (d,) = stack(client)
    _same(client, client.get(f"{API}/documents/{d['id']}").json(), pdf)
