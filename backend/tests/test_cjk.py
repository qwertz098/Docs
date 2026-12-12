"""Chinese and Japanese replies as PDF with the Noto font (cjk.py): loaded only when asked (administrators) or by
itself in the desktop app's own Docs, checked by checksum, only the used glyphs embedded, text searchable. The fonts
here are small subsets of Noto Sans JP/SC (OFL-1.1, tests/data/fonts/OFL.txt); no network."""
import base64
import hashlib
import io
from pathlib import Path

import httpx
import pytest

from test_core import API
from test_security import _users, login

FIXTURES = Path(__file__).parent / "data" / "fonts"
JA_DRAFT = {"language": "ja", "sender": ["株式会社東京", "東京都千代田区一丁目"], "recipient": ["山田様", "東京都千代田区"],
            "place_date": "2026年12月12日", "subject": "ご連絡", "references": "", "salutation": "山田様",
            "body": "お世話になっております。12月12日までにご返信ください。", "closing": "よろしくお願いいたします。",
            "signature": "Kristian Krause"}
ZH_DRAFT = {**JA_DRAFT, "language": "zh", "sender": ["北京市朝阳区有限公司"], "recipient": ["王先生"], "place_date": "2026年12月12日",
            "subject": "关于通知", "salutation": "尊敬的王先生：", "body": "您好！请于2026年12月12日前回复。", "closing": "此致敬礼",
            "signature": "Kristian Krause"}


@pytest.fixture()
def fonts(tmp_path, monkeypatch):
    """The pins point at the fixture fonts; downloads are served from them (and counted)."""
    from app import cjk
    served = {"n": 0}
    pins = {}
    for lang, region in (("ja", "JP"), ("zh", "SC")):
        data = (FIXTURES / f"NotoSans{region}-Regular.otf").read_bytes()
        old = cjk.FONTS[lang]
        pins[lang] = cjk.Pin(old.path, old.file, hashlib.sha256(data).hexdigest(), len(data), old.name)
    monkeypatch.setattr(cjk, "FONTS", pins)
    monkeypatch.setenv("DOCS_FONTS_DIR", str(tmp_path / "fonts"))
    monkeypatch.delenv("DOCS_LOCAL_APP", raising=False)

    def handler(request: httpx.Request) -> httpx.Response:
        served["n"] += 1
        assert request.url.host == "raw.githubusercontent.com" and "/notofonts/noto-cjk/Sans2.004/" in request.url.path
        region = "JP" if "/JP/" in request.url.path else "SC"
        return httpx.Response(200, content=(FIXTURES / f"NotoSans{region}-Regular.otf").read_bytes())
    monkeypatch.setattr(cjk, "TRANSPORT", httpx.MockTransport(handler))
    cjk._checked.clear()
    return served


def _doc(client, text="Brief"):
    r = client.post(f"{API}/documents/upload", files={"files": ("brief.txt", text.encode(), "text/plain")})
    return r.json()["added"][0]


def _render(client, doc_id, draft):
    r = client.post(f"{API}/documents/{doc_id}/reply/render", json={"draft": draft})
    assert r.status_code == 200, r.text
    return r.json()


def test_scripts():
    from app import cjk
    assert cjk.script_of("Sehr geehrte Damen und Herren") is None
    assert cjk.script_of("お世話になっております") == "ja"
    assert cjk.script_of("东京") == "zh" and cjk.script_of("東京", "ja") == "ja"


def test_without_the_font_a_text_file_and_the_need_is_named(client, fonts):
    d = _doc(client)
    out = _render(client, d["id"], JA_DRAFT)
    assert out["pdf_base64"] is None and out["filename"].endswith(".txt")
    listed = client.get(f"{API}/fonts").json()
    assert {f["lang"]: f["installed"] for f in listed["fonts"]} == {"ja": False, "zh": False} and not listed["automatic"]
    assert all(f["licence"] == "OFL-1.1" for f in listed["fonts"])
    assert fonts["n"] == 0  # a server never loads it by itself


def test_admin_loads_the_font_then_chinese_and_japanese_are_real_pdfs(client, fonts):
    import pypdfium2 as pdfium
    from pypdf import PdfReader
    r = client.post(f"{API}/fonts/ja")
    assert r.status_code == 200 and {f["lang"]: f["installed"] for f in r.json()["fonts"]}["ja"]
    assert client.post(f"{API}/fonts/zh").status_code == 200
    assert fonts["n"] == 2
    d = _doc(client)
    for draft, needle in ((JA_DRAFT, "お世話になっております"), (ZH_DRAFT, "您好")):
        out = _render(client, d["id"], draft)
        assert out["pdf_base64"] and out["filename"].endswith(".pdf")
        data = base64.b64decode(out["pdf_base64"])
        text = "".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)
        assert needle in text.replace(" ", "") and "Kristian Krause" in text  # searchable, Latin through the same font
        assert b"/FontFile2" in data and b"/Identity-H" in data and b"/ToUnicode" in data
        page = pdfium.PdfDocument(data)[0]
        img = page.render(scale=1).to_pil().convert("L")
        assert img.getextrema()[0] < 128  # glyphs were drawn, not empty boxes only
    # only the used glyphs: the embedded font is smaller than the (already small) fixture
    assert len(data) < (FIXTURES / "NotoSansSC-Regular.otf").stat().st_size + 8000
    # filed as a PDF
    rep = client.post(f"{API}/documents/{d['id']}/reply", json={"draft": JA_DRAFT}).json()
    assert rep["files"][0]["content_type"] == "application/pdf"
    # a character the font does not have: the text file, as before
    out = _render(client, d["id"], {**JA_DRAFT, "body": "鬱"})
    assert out["pdf_base64"] is None


def test_a_wrong_download_is_never_stored(client, fonts, monkeypatch):
    from app import cjk
    monkeypatch.setattr(cjk, "TRANSPORT", httpx.MockTransport(lambda req: httpx.Response(200, content=b"not a font")))
    r = client.post(f"{API}/fonts/ja")
    assert r.status_code == 502 and r.json()["code"] == "font_checksum"
    assert not any(cjk.fonts_dir().glob("*.otf")) if cjk.fonts_dir().exists() else True
    monkeypatch.setenv("DOCS_FONTS_URL", "http://mirror.example/fonts")
    assert client.post(f"{API}/fonts/ja").status_code == 400
    assert client.post(f"{API}/fonts/xx").status_code == 404


def test_only_administrators_load_fonts_and_agents_never(client, fonts, monkeypatch):
    _users(client, monkeypatch)
    login(client, "bob")
    r = client.post(f"{API}/fonts/ja")
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    assert client.get(f"{API}/fonts").status_code == 200  # reading what is there is fine
    assert fonts["n"] == 0
    from sqlalchemy import select

    from app import cjk, commands
    from app.auth import User
    from app.commands import CommandError, Context
    from app.db import SessionLocal
    with SessionLocal() as s:
        admin = s.scalars(select(User).where(User.login == "me")).first()
        with pytest.raises(CommandError) as e:
            commands.run(Context(session=s, actor="agent for me", via="mcp", user_id=admin.id), "fonts.install", {"lang": "ja"})
        assert e.value.code == "people_only"
    assert cjk.installed("ja") is None


def test_the_desktop_apps_own_docs_loads_the_font_by_itself(client, fonts, monkeypatch):
    monkeypatch.setenv("DOCS_LOCAL_APP", "desktop")
    d = _doc(client)
    out = _render(client, d["id"], JA_DRAFT)
    assert out["pdf_base64"] and fonts["n"] == 1
    _render(client, d["id"], JA_DRAFT)
    assert fonts["n"] == 1  # loaded once
    assert client.get(f"{API}/fonts").json()["automatic"]
