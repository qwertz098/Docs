import io
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Files are read in the test process itself, so tests can stand in for readers and engines; test_review6b reads in the
# limited child process as Docs does by default (DOCS_READ_LIMITS=1 runs every test that way, children forked).
os.environ.setdefault("DOCS_READ_LIMITS", "0")
from app import sandbox_server as _sandbox_server  # noqa: E402

if os.environ["DOCS_READ_LIMITS"] != "0":
    _sandbox_server.START_METHOD = "fork"
_real_limits = _sandbox_server._limits


def _limits_on_top(mem_mb: int, cpu_s: float) -> None:
    """A forked child starts with the test process's address space (pytest, its threads and every library loaded so far,
    often more than the limit itself), a child of Docs' fork server with a small one: in a forked child the memory limit
    counts on top of what it starts with. Docs itself never forks this way (START_METHOD "forkserver")."""
    if _sandbox_server.START_METHOD == "fork":
        mem_mb += next(int(x.split()[1]) // 1024 for x in open("/proc/self/status") if x.startswith("VmSize:"))
    _real_limits(mem_mb, cpu_s)


_sandbox_server._limits = _limits_on_top


def stand_in(real, fake):
    """A stand-in for text recognition or orientation detection that also holds in a reader child process: there the real
    function asks Docs (reading.ask_parent), as in operation, and Docs answers with the stand-in."""
    def call(*a, **k):
        from app import reading
        return (real if reading._ask is not None else fake)(*a, **k)
    return call


def database_url(tmp_path) -> str:
    """SQLite by default; DOCS_TEST_DATABASE_URL=postgresql://user:pw@host/db runs the same tests on PostgreSQL
    (the schema `public` of that database is wiped before every test)."""
    url = os.environ.get("DOCS_TEST_DATABASE_URL", "").strip()
    if not url:
        return f"sqlite:///{tmp_path / 'docs.sqlite3'}"
    import re
    from sqlalchemy import create_engine, text
    url = re.sub(r"^postgres(?:ql)?(?:\+\w+)?://", "postgresql+pg8000://", url)
    eng = create_engine(url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    eng.dispose()
    return url


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app.config import settings
    url = database_url(tmp_path)
    monkeypatch.setattr(settings, "database_url", url)
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "files")
    monkeypatch.setattr(settings, "secret_key", "test-secret")
    for key in ("ocr_url", "llm_url", "embed_url", "clamav_host"):
        monkeypatch.setattr(settings, key, "")
    for key in [k for k in os.environ if re.fullmatch(r"DOCS_APP_\w+_(URL|CAN_READ_TOKEN)|DOCS_ERP_\w+", k)]:
        monkeypatch.delenv(key)  # no app link from the developer's environment
    monkeypatch.setattr(settings, "ocr", "off")
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver")  # the TestClient's host name (S12 host check)
    monkeypatch.setenv("DOCS_CONSUME_ROOT", str(tmp_path / "consume"))
    from app import auth, masterdata
    monkeypatch.setattr(auth, "SCRYPT_N", 2 ** 12)  # fast hashes in tests; test_security checks the real cost
    masterdata._pools.clear()
    from app import sandbox
    sandbox._costly.clear()  # files that took a reader to its limit (one test must not refuse another's)
    from fastapi.testclient import TestClient
    from app.main import create_app
    app = create_app(url, jobs=False)
    with TestClient(app) as c:
        yield c
    from app import db
    if db.engine is not None:
        db.engine.dispose()


def settle_passwords(*logins: str) -> None:
    """A password an administrator sets for someone else is a one-time password; tests that are not about that let
    these people keep it."""
    from sqlalchemy import update
    from app import db
    from app.auth import User
    with db.SessionLocal() as s:
        s.execute(update(User).where(User.login.in_(logins)).values(must_change_password=None))
        s.commit()


def pdf_with_text(text: str) -> bytes:
    """A minimal one-page PDF with a text layer (lines split at newlines)."""
    lines = " T* ".join(f"({line}) Tj" for line in text.split("\n"))
    content = f"BT /F1 12 Tf 14 TL 72 720 Td {lines} ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


def jpeg_with_exif() -> bytes:
    from PIL import Image
    img = Image.new("RGB", (40, 30), "white")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # Make
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


os.environ.setdefault("DOCS_DATA_DIR", "/tmp/docs-test-default")


@pytest.fixture()
def people(client, monkeypatch):  # shared by test_groups, test_shared_inbox, test_mail_markers
    """Admin 'me', and anna, bob, carol with passwords; then sign-in switched on."""
    from app.config import settings
    me = client.get("/api/v1/me").json()
    ids = {"me": me["id"]}
    for login_, name in (("anna", "Anna Schmidt"), ("bob", "Bob Meier"), ("carol", "Carol Weber")):
        ids[login_] = client.post("/api/v1/users", json={"name": name, "login": login_, "password": f"{login_}-secret-pw"}).json()["id"]
    client.post("/api/v1/users", json={"id": me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    settle_passwords("anna", "bob", "carol")
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    return ids


def pytest_configure(config):
    config.addinivalue_line("markers", "learning: the learning test suite (suggestions, shared-inbox recipients, cost categories, "
                                       "mail markers); part of every run, select alone with -m learning")
    config.addinivalue_line("markers", "upgrade: the update test from the 0.1.0 database (test_upgrade.py); part of every run, "
                                       "select alone with -m upgrade")


def pytest_terminal_summary(terminalreporter):
    """The accuracy table of the learning tests (before and after learning), when they ran."""
    try:
        from learning_corpus import REPORT
    except ImportError:
        return
    if not REPORT.rows:
        return
    terminalreporter.section("learning: accuracy")
    for scenario, measure, hits, total in REPORT.rows:
        terminalreporter.write_line(f"{scenario:<22} {measure:<44} {hits:>3}/{total:<3} {hits / total if total else 0:6.0%}")
