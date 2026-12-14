"""Web pages and Office files as PDF with a renderer of their own (Gotenberg, Compose profile `render`; owner 2026-12-14:
„Gotenberg"). There is no Docker here: a fake renderer answers the two documented routes with a small real PDF."""
import hashlib
import io
import json
import re
import zipfile

import httpx
import pytest

from conftest import pdf_with_text
from test_core import API

PAGE = (b"<!doctype html><html><head><title>Bon</title><script>document.write('Gutschein 999')</script></head><body>"
        b"<h1>Musterladen Beispielstadt</h1><p>Rechnung Nr. 4711</p><p>Summe 12,50 EUR</p>"
        b"<img src='https://tracker.example.org/pixel.gif'></body></html>")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
CT = '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'


def docx(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT)
        z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')
    return buf.getvalue()


def _visible_text(html: bytes) -> str:
    """What a browser without JavaScript prints: the text outside <script> and <head>."""
    body = re.sub(rb"(?is)<(script|head)\b.*?</\1>", b" ", html)
    return "\n".join(x.strip() for x in re.sub(rb"<[^>]+>", b"\n", body).decode().split("\n") if x.strip())


class Fake:
    """The fake renderer: the two routes and /health, every request recorded."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.down = False
        self.answer: httpx.Response | None = None
        self.office_text = "Office PDF Seite eins"

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("connection refused", request=request)
        if self.answer is not None:
            return self.answer
        path = request.url.path
        if path == "/health":
            return httpx.Response(200, json={"status": "up"})
        if path == "/forms/chromium/convert/html":
            html = self.parts(request)[b"files"]
            return httpx.Response(200, headers={"content-type": "application/pdf"}, content=pdf_with_text(_visible_text(html)))
        if path == "/forms/libreoffice/convert":
            return httpx.Response(200, headers={"content-type": "application/pdf"}, content=pdf_with_text(self.office_text))
        return httpx.Response(404)

    def parts(self, request: httpx.Request) -> dict[bytes, bytes]:
        """The multipart form: name → content; a file's name under b"filename"."""
        boundary = request.headers["content-type"].split("boundary=", 1)[1].encode()
        out = {}
        for part in request.read().split(b"--" + boundary)[1:-1]:
            head, _, content = part.partition(b"\r\n\r\n")
            name = re.search(rb'name="([^"]+)"', head).group(1)
            out[name] = content[:-2]
            if (fn := re.search(rb'filename="([^"]+)"', head)) is not None:
                out[b"filename"] = fn.group(1)
        return out

    def fields(self, request: httpx.Request) -> dict[str, str]:
        return {k.decode(): v.decode() for k, v in self.parts(request).items() if k not in (b"files", b"filename")}


@pytest.fixture()
def renderer(monkeypatch):
    from app import render
    fake = Fake()
    monkeypatch.setenv("DOCS_RENDER_URL", "http://gotenberg:3000")
    monkeypatch.setattr(render, "TRANSPORT", httpx.MockTransport(fake))
    render._HEALTH.clear()
    yield fake
    render._HEALTH.clear()


def _upload(client, name: str, data: bytes, ctype: str) -> dict:
    return client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)}).json()


def test_a_web_page_becomes_a_pdf_and_the_page_stays_as_it_came(client, renderer):
    r = _upload(client, "bon.html", PAGE, "text/html")
    assert r["errors"] == [], r["errors"]
    d = client.get(f"{API}/documents/{r['added'][0]['id']}").json()
    main, copy = d["files"]
    # the original: the page bit for bit, never shown in the browser
    assert main["role"] == "main" and main["content_type"] == "text/html" and main["sha256"] == hashlib.sha256(PAGE).hexdigest()
    got = client.get(f"{API}/files/{main['id']}")
    assert got.content == PAGE and got.headers["content-type"] == "application/octet-stream" and got.headers["content-disposition"].startswith("attachment")
    # the PDF: machine-made, named so, shown and read
    assert copy["role"] == "derived" and copy["content_type"] == "application/pdf" and copy["filename"] == "bon.pdf"
    assert copy["derived"] == {"how": "rendered", "source": "html"} and copy["pages"] == 1
    assert client.get(f"{API}/files/{copy['id']}").content.startswith(b"%PDF-")
    assert "Rechnung Nr. 4711" in d["text"] and "Gutschein" not in d["text"] and d["text_source"] == "textlayer"
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/thumbnail").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/page-image", params={"page": 1}).status_code == 200
    # the request: the documented subset – index.html, A4, small margins, backgrounds, no waiting for the network
    req = [x for x in renderer.requests if x.url.path != "/health"]
    assert len(req) == 1 and str(req[0].url) == "http://gotenberg:3000/forms/chromium/convert/html"
    assert renderer.parts(req[0])[b"filename"] == b"index.html" and renderer.parts(req[0])[b"files"] == PAGE
    f = renderer.fields(req[0])
    assert f["paperWidth"] == "8.27" and f["paperHeight"] == "11.7" and f["printBackground"] == "true" and f["skipNetworkIdleEvent"] == "true"
    assert float(f["marginTop"]) < 0.5
    # reading again keeps reading the PDF; nothing in the quarantine
    again = client.post(f"{API}/documents/{d['id']}/reread").json()
    assert "Summe 12,50 EUR" in again["text"]
    assert client.get(f"{API}/quarantine").json()["items"] == []
    check = client.post(f"{API}/integrity/run", json={}).json()
    assert check["files"] == 2 and check["problems"] == []  # the page and its PDF


def test_without_a_renderer_or_when_it_fails_the_page_goes_to_the_quarantine(client, monkeypatch, caplog):
    from app import render
    r = _upload(client, "a.html", PAGE, "text/html")
    assert r["errors"][0]["status"] == 202  # no renderer: as before
    fake = Fake()
    monkeypatch.setenv("DOCS_RENDER_URL", "http://gotenberg:3000")
    monkeypatch.setattr(render, "TRANSPORT", httpx.MockTransport(fake))
    fake.down = True
    r = _upload(client, "b.html", PAGE.replace(b"4711", b"4712"), "text/html")
    assert r["errors"][0]["status"] == 202 and r["errors"][0]["code"] == "quarantined"
    assert "not reachable" in caplog.text
    fake.down = False
    for n, answer in enumerate((httpx.Response(500, text="Chromium crashed"), httpx.Response(200, content=b"<html>not a pdf</html>"),
                                httpx.Response(302, headers={"location": "http://elsewhere.example.org/x.pdf"}))):
        fake.answer = answer
        r = _upload(client, "c.html", PAGE + f"<!-- {n} -->".encode(), "text/html")
        assert r["errors"][0]["status"] == 202, answer
    assert not any(x.url.host == "elsewhere.example.org" for x in fake.requests)  # a redirect is never followed
    # a PDF that the check does not pass (JavaScript inside) is not kept either: the page waits in the quarantine
    fake.answer = httpx.Response(200, content=b"%PDF-1.4\n1 0 obj << /OpenAction << /S /JavaScript /JS (app.alert(1)) >> >> endobj\n%%EOF")
    r = _upload(client, "d.html", PAGE + b"<!-- d -->", "text/html")
    assert r["errors"][0]["status"] == 202
    assert client.get(f"{API}/documents").json()["total"] == 0
    assert len(client.get(f"{API}/quarantine").json()["items"]) == 6


def test_limits_size_and_time(client, renderer, monkeypatch):
    from app import render
    monkeypatch.setenv("DOCS_RENDER_MAX_MB", "1")
    big = PAGE.replace(b"</body>", b"<p>" + b"x" * (1024 * 1024) + b"</p></body>")
    assert render.html_to_pdf(big, "big.html") is None and renderer.requests == []  # not even sent
    renderer.answer = httpx.Response(200, content=b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10))
    assert render.html_to_pdf(PAGE, "x.html") is None
    renderer.answer = httpx.Response(200, headers={"content-length": str(5 * 1024 * 1024)}, content=b"%PDF-1.4\n")
    assert render.html_to_pdf(PAGE, "x.html") is None

    def slow(request):
        raise httpx.ReadTimeout("too slow", request=request)
    monkeypatch.setattr(render, "TRANSPORT", httpx.MockTransport(slow))
    monkeypatch.setenv("DOCS_RENDER_TIMEOUT_S", "2")
    assert render.html_to_pdf(PAGE, "x.html") is None and render.timeout_s() == 2.0
    assert _upload(client, "slow.html", PAGE, "text/html")["errors"][0]["status"] == 202
    monkeypatch.setenv("DOCS_RENDER_TIMEOUT_S", "nonsense")
    assert render.timeout_s() == 60.0


def test_only_a_page_held_for_its_script_alone_is_rendered(client, renderer, monkeypatch):
    from app import filecheck, sandbox
    real = sandbox.check

    def also_unscanned(data, name, ctype):  # a second reason (the virus scanner did not answer): stays in the quarantine
        res = real(data, name, ctype)
        if name.endswith(".html"):
            res.raise_to(filecheck.SUSPICIOUS, "Virus scanner not reachable.")
        return res
    monkeypatch.setattr(sandbox, "check", also_unscanned)
    assert _upload(client, "bon.html", PAGE, "text/html")["errors"][0]["status"] == 202
    assert [x for x in renderer.requests if x.url.path != "/health"] == []
    # a picture called .html is no web page; a program never reaches the renderer
    monkeypatch.setattr(sandbox, "check", real)
    assert _upload(client, "tool.html", b"MZ\x90\x00" + b"\x00" * 64, "text/html")["errors"][0]["status"] == 422
    assert [x for x in renderer.requests if x.url.path != "/health"] == []


def test_a_web_page_without_an_ending_and_an_svg(client, renderer):
    # a mail attachment without a name but with the page's type: rendered; an SVG stays held (no web page)
    r = _upload(client, "attachment1", b"<!DOCTYPE html>\n<html><body><p>Lieferschein 88</p></body></html>", "text/html")
    assert r["errors"] == [] and r["added"][0]
    d = client.get(f"{API}/documents/{r['added'][0]['id']}").json()
    assert d["files"][0]["content_type"] == "text/html" and "Lieferschein 88" in d["text"]
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    assert _upload(client, "logo.svg", svg, "image/svg+xml")["errors"][0]["status"] == 202


def test_an_office_file_gets_a_pdf_for_its_pages_and_keeps_its_own_text(client, renderer):
    data = docx("Kuendigung zum 31.03.2027")
    d = client.get(f"{API}/documents/{_upload(client, 'kuendigung.docx', data, 'application/octet-stream')['added'][0]['id']}").json()
    main, copy = d["files"]
    assert client.get(f"{API}/files/{main['id']}").content == data and main["sha256"] == hashlib.sha256(data).hexdigest()
    assert copy["derived"] == {"how": "rendered", "source": "word"} and copy["filename"] == "kuendigung.pdf"
    assert d["text"] == "Kuendigung zum 31.03.2027" and d["text_source"] == "docx"  # read from the file itself, not the PDF
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200
    req = [x for x in renderer.requests if x.url.path != "/health"]
    assert [x.url.path for x in req] == ["/forms/libreoffice/convert"] and renderer.parts(req[0])[b"filename"] == b"document.docx"
    # an old Word file stays in the quarantine (macros); released, it gets its PDF and its text from the PDF
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 600
    r = _upload(client, "alt.doc", ole, "application/msword")
    assert r["errors"][0]["status"] == 202
    held = client.get(f"{API}/quarantine").json()["items"][0]
    renderer.office_text = "Altes Word Dokument"
    doc = client.get(f"{API}/documents/{client.post(f'{API}/quarantine/{held['id']}/release').json()['document_id']}").json()
    assert doc["files"][1]["derived"] == {"how": "rendered", "source": "word"} and "Altes Word Dokument" in doc["text"]
    # without a renderer an Office file is stored as before: its text, no pages
    from app import render
    render.TRANSPORT = httpx.MockTransport(lambda req: (_ for _ in ()).throw(httpx.ConnectError("down", request=req)))
    plain = client.get(f"{API}/documents/{_upload(client, 'b.docx', docx('Zweiter Brief'), 'application/octet-stream')['added'][0]['id']}").json()
    assert len(plain["files"]) == 1 and plain["text"] == "Zweiter Brief"


def test_a_released_web_page_and_a_new_version(client, renderer):
    renderer.down = True
    assert _upload(client, "bon.html", PAGE, "text/html")["errors"][0]["status"] == 202
    renderer.down = False
    held = client.get(f"{API}/quarantine").json()["items"][0]
    doc_id = client.post(f"{API}/quarantine/{held['id']}/release").json()["document_id"]
    d = client.get(f"{API}/documents/{doc_id}").json()
    assert d["files"][0]["content_type"] == "text/html" and d["files"][1]["derived"]["how"] == "rendered" and "Rechnung Nr. 4711" in d["text"]
    # a new version: its own PDF, the older one goes
    v2 = PAGE.replace(b"4711", b"4799")
    r = client.post(f"{API}/documents/{doc_id}/versions", files={"file": ("bon.html", v2, "text/html")})
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents/{doc_id}").json()
    copies = [f for f in d["files"] if f["role"] == "derived"]
    assert len(copies) == 1 and "4799" in d["text"] and "4711" not in d["text"]
    assert client.get(f"{API}/files/{[f for f in d['files'] if f['version'] == 2 and f['role'] == 'main'][0]['id']}").content == v2


def test_a_fetched_web_page_receipt_is_stored_as_pdf(client, renderer, monkeypatch):
    import ipaddress
    from app import net, receipts
    monkeypatch.setattr(net, "_resolve", lambda host: [ipaddress.ip_address("8.8.4.4")])
    monkeypatch.setattr(receipts, "_transport", httpx.MockTransport(
        lambda req: httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=PAGE)))
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/view"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["source"] == "url" and d["fields"]["source_url"] == "https://bon.example.org/view"
    assert d["files"][0]["filename"] == "view.html" and client.get(f"{API}/files/{d['files'][0]['id']}").content == PAGE
    assert d["files"][1]["derived"]["how"] == "rendered" and "Summe 12,50 EUR" in d["text"]


def test_a_backup_brings_the_pdf_back_without_a_renderer(client, renderer, tmp_path, monkeypatch):
    from app import render
    from test_pdflock import _restore_elsewhere
    d = _upload(client, "bon.html", PAGE, "text/html")["added"][0]
    before = client.get(f"{API}/documents/{d['id']}").json()["files"][1]
    renderer.down = True  # the new installation has no renderer: nothing may be rendered again
    monkeypatch.delenv("DOCS_RENDER_URL")
    root = _restore_elsewhere(client, tmp_path, monkeypatch, "test-secret")
    assert [x for x in renderer.requests if x.url.path != "/health"][1:] == []
    files = next(x for x in json.loads((root / "docs.json").read_text())["documents"] if x["id"] == d["id"])["files"]
    assert [(f["role"], (f.get("derived") or {}).get("how")) for f in files] == [("main", None), ("derived", "rendered")]
    assert files[1]["backup_path"].endswith("_rendered.pdf") and files[1]["derived"]["from_kind"] == "html"
    monkeypatch.setattr(render, "TRANSPORT", None)
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["files"][0]["content_type"] == "text/html" and client.get(f"{API}/files/{full['files'][0]['id']}").content == PAGE
    assert full["files"][1]["derived"]["how"] == "rendered" and full["files"][1]["sha256"] == before["sha256"]  # the same PDF
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200
    assert client.post(f"{API}/integrity/run", json={}).json()["problems"] == []


def test_the_status_names_the_renderer(client, monkeypatch):
    from app import render
    assert client.get(f"{API}/info").json()["render"] == {"configured": False, "reachable": None}
    fake = Fake()
    monkeypatch.setenv("DOCS_RENDER_URL", "http://gotenberg:3000")
    monkeypatch.setattr(render, "TRANSPORT", httpx.MockTransport(fake))
    render._HEALTH.clear()
    assert client.get(f"{API}/info").json()["render"] == {"configured": True, "reachable": True}
    client.get(f"{API}/info")
    assert sum(1 for x in fake.requests if x.url.path == "/health") == 1  # kept for a minute
    fake.down = True
    render._HEALTH.clear()
    assert client.get(f"{API}/info").json()["render"] == {"configured": True, "reachable": False}
    render._HEALTH.clear()


def test_the_html_is_never_opened_in_the_docs_process(client, renderer, monkeypatch):
    """Docs hands the page over as bytes; no part of Docs parses it as a page (no browser engine in the image)."""
    from app import reading
    seen = []
    real = reading.read

    def spy(data, filename, content_type, *a, **k):
        seen.append(content_type)
        return real(data, filename, content_type, *a, **k)
    monkeypatch.setattr(reading, "read", spy)
    _upload(client, "bon.html", PAGE, "text/html")
    assert seen == ["application/pdf"]  # only the PDF is read


def test_a_mail_keeps_its_html_body_as_text_and_its_attached_web_page_becomes_a_pdf(client, renderer, monkeypatch):
    from email.message import EmailMessage
    from test_mail_groups import _box, _imap
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "laden@example.org", "docs@mail.example", "Ihr Beleg"
    msg.set_content("Ihr Beleg im Anhang")
    msg.add_alternative("<html><body><p>Ihr Beleg im Anhang</p><script>x()</script></body></html>", subtype="html")
    msg.add_attachment(PAGE, maintype="text", subtype="html", filename="beleg.html")
    _imap(monkeypatch, msg.as_bytes())
    r = client.post(f"{API}/mailboxes/{_box(client)}/fetch").json()
    assert r["documents"] == 1 and r["failed"] == 0, r
    item = client.get(f"{API}/documents").json()["items"][0]
    d = client.get(f"{API}/documents/{item['id']}").json()
    assert d["title"] == "beleg" and d["files"][0]["content_type"] == "text/html" and d["files"][1]["derived"]["how"] == "rendered"
    assert "Rechnung Nr. 4711" in d["text"] and "Ihr Beleg im Anhang" in d["note"]  # the body: plain text as the note
    assert [x.url.path for x in renderer.requests if x.url.path != "/health"] == ["/forms/chromium/convert/html"]  # only the attachment


def test_credentials_in_the_address_are_sent_but_never_logged_and_a_renderer_without_office(client, monkeypatch, caplog):
    """The desktop app's renderer: http://docs:<secret>@127.0.0.1:<port>, basic auth from the address; no Office route (404)."""
    import logging
    from app import render
    caplog.set_level(logging.DEBUG)
    seen: list[httpx.Request] = []
    fake = Fake()

    def desktop(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/forms/libreoffice/convert":
            return httpx.Response(404)
        if request.url.path == "/forms/chromium/convert/html" and request.headers.get("authorization") != "Basic ZG9jczpzM2NyM3QtdG9rZW4=":
            return httpx.Response(401)
        return fake(request)
    monkeypatch.setenv("DOCS_RENDER_URL", "http://docs:s3cr3t-token@127.0.0.1:8987")
    monkeypatch.setattr(render, "TRANSPORT", httpx.MockTransport(desktop))
    render._HEALTH.clear()
    d = client.get(f"{API}/documents/{_upload(client, 'bon.html', PAGE, 'text/html')['added'][0]['id']}").json()
    assert d["files"][1]["derived"]["how"] == "rendered"
    plain = client.get(f"{API}/documents/{_upload(client, 'brief.docx', docx('Brief ohne PDF'), 'application/octet-stream')['added'][0]['id']}").json()
    assert len(plain["files"]) == 1 and plain["text"] == "Brief ohne PDF"  # no Office route: as without a renderer
    info = client.get(f"{API}/info").json()
    assert info["render"] == {"configured": True, "reachable": True}
    assert "s3cr3t" not in caplog.text and "s3cr3t" not in json.dumps(info)
    assert not [r for r in caplog.records if r.name == "docs.render" and r.levelno >= logging.WARNING]  # the 404 is no failure
    render._HEALTH.clear()
