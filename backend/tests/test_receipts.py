"""Receipts by QR code (owner 2026-12-14: „Kassenbons per QR …“): the KassenSichV/TSE code read locally into found
suggestions; a link to a digital receipt fetched only on request, https only, never to an internal address. All test
data is invented (till serials, keys, hosts)."""
import base64
import io
import random

import httpx
import pytest

API = "/api/v1"
KEY = base64.b64encode(bytes(range(65))).decode()  # an invented "public key"
SIG = base64.b64encode(b"invented-signature" * 3).decode()


def tse(process: str = "Beleg^75.33_7.99_0.00_0.00_0.00^80.00:Bar_3.32:Unbar", end: str = "2026-03-14T10:15:42.000Z",
        start: str = "2026-03-14T10:14:01.000Z", serial: str = "TESTKASSE-0001") -> str:
    return f"V0;{serial};Kassenbeleg-V1;{process};4711;1022;{start};{end};ecdsa-plain-SHA384;unixTime;{SIG};{KEY}"


def qr_png(text: str, scale: int = 6) -> bytes:
    import segno
    buf = io.BytesIO()
    segno.make_qr(text, error="m").save(buf, kind="png", scale=scale, border=4)
    return buf.getvalue()


def upload(client, name: str, data: bytes, ctype: str) -> dict:
    r = client.post(f"{API}/documents/upload", files=[("files", (name, data, ctype))])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["errors"] == [], body["errors"]
    return client.get(f"{API}/documents/{body['added'][0]['id']}").json()


# --- the TSE code -----------------------------------------------------------------------------------------------------

def test_the_tse_code_is_read_field_by_field():
    from app.receipts import parse
    r = parse(tse())
    assert r["kind"] == "Beleg" and r["process_type"] == "Kassenbeleg-V1" and r["client_serial"] == "TESTKASSE-0001"
    # the five gross amounts in the DSFinV-K order: 19 %, 7 %, 10.7 % (§ 24 (1) 3), 5.5 % (§ 24 (1) 2), 0 %
    assert r["amounts"] == {"normal": 75.33, "reduced": 7.99, "average_24_1_3": 0.0, "average_24_1_2": 0.0, "zero": 0.0}
    assert r["total"] == 83.32 and r["currency"] == "EUR"
    assert r["payments"] == [{"type": "cash", "name": "Bar", "amount": 80.0, "currency": "EUR"},
                             {"type": "non_cash", "name": "Unbar", "amount": 3.32, "currency": "EUR"}]
    assert r["transaction"] == "4711" and r["signature_counter"] == "1022" and r["signed"] is True
    # the TSE's serial number is the SHA-256 of its public key (BSI TR-03153)
    import hashlib
    assert r["tse_serial"] == hashlib.sha256(base64.b64decode(KEY)).hexdigest()
    # log time (end of the transaction) in German local time: CET in March before the switch
    assert (r["date"], r["time"], r["end"]) == ("2026-03-14", "11:15:42", "2026-03-14T10:15:42Z")
    assert r["warnings"] == []
    # every rate category in its place; a foreign-currency payment keeps its currency (no mismatch counted then)
    r = parse(tse("Beleg^1.00_2.00_3.00_4.00_5.00^10.00:Unbar:CHF_5.00:Bar"))
    assert list(r["amounts"].values()) == [1.0, 2.0, 3.0, 4.0, 5.0] and r["total"] == 15.0
    assert r["payments"][0] == {"type": "non_cash", "name": "Unbar", "amount": 10.0, "currency": "CHF"} and r["warnings"] == []


def test_times_cross_midnight_and_summer_time():
    from app.receipts import parse
    late = parse(tse(end="2026-07-31T22:30:00.000Z"))  # CEST: already 1 August at home
    assert (late["date"], late["time"]) == ("2026-08-01", "00:30:00")
    winter = parse(tse(end="2026-12-31T23:10:00Z"))
    assert (winter["date"], winter["time"]) == ("2027-01-01", "00:10:00")
    switch = [parse(tse(end=e))["time"] for e in ("2026-03-29T00:59:59Z", "2026-03-29T01:00:00Z", "2026-10-25T00:59:59Z", "2026-10-25T01:00:00Z")]
    assert switch == ["01:59:59", "03:00:00", "02:59:59", "02:00:00"]
    assert parse(tse(end="2026-05-04T12:00:00+02:00"))["time"] == "12:00:00"
    assert parse(tse(end="1773483342"))["date"] == "2026-03-14"  # seconds since 1970
    # no usable log time: the start time counts
    assert parse(tse(end="not a time"))["date"] == "2026-03-14"


def test_malformed_codes_never_raise():
    from app.receipts import parse
    for bad in (None, 7, b"V0;x", "", "V0", "V0;", "V1;" + tse()[3:], "V0;a;b", "V0;a;b;c;d;e;f;g", ";;;;;;;;;;;", "V0;" + ";" * 6000,
                "https://bon.example.org/r/1", "\x00V0;" + tse()[3:]):
        assert parse(bad) is None, repr(bad)[:40]
    r = parse(tse("Beleg^7,50_x_0_0_0^"))  # amounts with a comma or letters: no amounts, the time still
    assert "amounts" not in r and "bad_amounts" in r["warnings"] and r["date"] == "2026-03-14"
    assert "bad_amounts" in parse(tse("Beleg^1_2_3_4_5_6^"))["warnings"]
    assert "bad_amounts" in parse(tse("Beleg^99999999999999.00^"))["warnings"]
    few = parse(tse("Beleg^4.20^4.20:Bar"))
    assert few["total"] == 4.2 and "few_amounts" in few["warnings"]
    assert "payments_mismatch" in parse(tse("Beleg^4.20_0.00_0.00_0.00_0.00^5.00:Bar"))["warnings"]
    assert parse(tse("Beleg^1.00_0.00_0.00_0.00_0.00^1.00:Bar:euro"))["payments"] == []
    assert "bad_public_key" in parse(tse().rsplit(";", 1)[0] + ";not base64!")["warnings"]
    # other process types: TSE data and the time, no amounts
    other = parse(tse().replace("Kassenbeleg-V1", "SonstigerVorgang"))
    assert other["kind"] is None and "amounts" not in other and other["date"] == "2026-03-14"
    rnd = random.Random(20261214)
    base = tse()
    for _ in range(3000):  # cut, shuffled and garbled codes
        s = list(base)
        for _ in range(rnd.randint(1, 12)):
            op = rnd.random()
            i = rnd.randrange(len(s))
            if op < 0.4:
                s[i] = chr(rnd.randrange(0, 0x3000))
            elif op < 0.7:
                del s[i]
            else:
                s.insert(i, rnd.choice(";^_:.-Z0"))
        got = parse("".join(s)[:rnd.randint(0, len(s))] if rnd.random() < 0.3 else "".join(s))
        assert got is None or isinstance(got, dict)


def test_codes_are_classified_without_any_request(monkeypatch):
    from app import receipts

    def no_network(*a, **k):
        raise AssertionError("nothing may be fetched while a code is read")
    monkeypatch.setattr(receipts, "fetch", no_network)
    monkeypatch.setattr(httpx.Client, "send", no_network)
    c = receipts.classify("https://bon.example.org/r/AB12?k=1")
    assert (c.kind, c.host, c.fetchable, c.problem) == ("url", "bon.example.org", True, None)
    assert receipts.classify("http://bon.example.org/r/1").problem == "https_only"
    for internal in ("https://127.0.0.1/r", "https://10.1.2.3/r", "https://[::1]/r", "https://169.254.169.254/latest", "https://localhost/r",
                     "https://nas.local/r", "https://printer/r", "https://0x7f000001/r"):
        c = receipts.classify(internal)
        assert not c.fetchable and c.problem == "private_address", internal
    assert receipts.classify("https://user:pw@bon.example.org/").problem == "bad_url"
    assert receipts.classify("WIFI:S:Gast;T:WPA;P:geheim;;").kind == "text"
    assert receipts.classify(tse()).kind == "receipt"


# --- recognition of a stored receipt ----------------------------------------------------------------------------------

def test_a_scanned_receipt_brings_found_suggestions(client):
    doc = upload(client, "bon.png", qr_png(tse()), "image/png")
    rec = doc["fields"]["_receipt"]
    assert rec["total"] == 83.32 and rec["transaction"] == "4711" and rec["date"] == "2026-03-14"
    sug = doc["suggestions"]
    for key, value in (("doc_date", "2026-03-14"), ("amount", 83.32), ("currency", "EUR"), ("doc_type", "till_receipt")):
        assert sug[key] == {"value": value, "source": "receipt_qr", "check": "found"}, key
    # the type Kassenbon is built in (shown in the reader's language by the app)
    assert "till_receipt" in {t["code"] for t in client.get(f"{API}/doc-types").json()["items"]}
    # taking the suggestions fills the document
    took = client.post(f"{API}/documents/{doc['id']}/apply-suggestions", json={"keys": ["doc_date", "amount", "currency", "doc_type"]}).json()
    assert (took["doc_date"], took["amount"], took["currency"], took["doc_type"]) == ("2026-03-14", 83.32, "EUR", "till_receipt")


def test_a_value_a_person_set_stays_and_a_pdf_works_too(client):
    from PIL import Image
    img = Image.open(io.BytesIO(qr_png(tse(serial="TESTKASSE-0002"), scale=4))).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PDF", resolution=150)
    doc = upload(client, "bon.pdf", buf.getvalue(), "application/pdf")
    assert doc["fields"]["_receipt"]["client_serial"] == "TESTKASSE-0002"
    client.patch(f"{API}/documents/{doc['id']}", json={"amount": 12.5, "doc_date": "2026-03-01"})
    again = client.post(f"{API}/documents/{doc['id']}/reread").json()
    assert (again["amount"], again["doc_date"]) == (12.5, "2026-03-01")  # read again: the person's values stay
    assert again["suggestions"]["amount"]["value"] == 83.32  # the code's value stays a suggestion


def test_only_a_sale_suggests_amount_and_type_and_garbage_suggests_nothing(client):
    training = upload(client, "training.png", qr_png(tse("AVTraining^5.00_0.00_0.00_0.00_0.00^5.00:Bar")), "image/png")
    sug = training["suggestions"]
    assert sug["doc_date"]["source"] == "receipt_qr" and "amount" not in sug and "doc_type" not in sug
    junk = upload(client, "junk.png", qr_png("V0;broken;;;"), "image/png")
    assert "_receipt" not in junk["fields"] and not any(isinstance(v, dict) and v.get("source") == "receipt_qr" for v in junk["suggestions"].values())


def test_a_persons_own_kassenbon_type_is_taken(client):
    from app import db, masterdata
    from app import models as m
    from sqlalchemy import select
    with db.SessionLocal() as s:  # an installation where someone made "Kassenbon" before Docs brought it
        built = s.scalars(select(m.DocType).where(m.DocType.code == "till_receipt")).one()
        s.delete(built)
        s.add(m.DocType(code="kassenbon", name="Kassenbon"))
        s.commit()
        masterdata.seed(s)
        assert s.scalars(select(m.DocType).where(m.DocType.code == "till_receipt")).first() is None  # not added twice
    masterdata.forget_pool(all_spaces=True)
    doc = upload(client, "bon2.png", qr_png(tse(serial="TESTKASSE-0003")), "image/png")
    assert doc["suggestions"]["doc_type"]["value"] == "kassenbon"


def test_the_word_kassenbon_suggests_the_type():
    from app.suggest import doc_type_of
    assert doc_type_of("Kassenbon\nMusterladen\nSumme 12,50") == "till_receipt"
    assert doc_type_of("Quittung über 50,00 EUR") == "receipt"


# --- reading a QR code ------------------------------------------------------------------------------------------------

def test_read_qr_from_text_and_from_a_picture(client):
    r = client.post(f"{API}/receipts/read-qr", json={"text": "https://bon.example.org/r/XY"})
    assert r.status_code == 200 and r.json()["codes"][0]["host"] == "bon.example.org"
    pic = base64.b64encode(qr_png("https://bon.example.org/e/42")).decode()
    got = client.post(f"{API}/receipts/read-qr", json={"filename": "qr.png", "content_base64": pic}).json()
    assert [(c["kind"], c["url"], c["fetchable"]) for c in got["codes"]] == [("url", "https://bon.example.org/e/42", True)]
    got = client.post(f"{API}/receipts/read-qr", json={"filename": "bon.png", "content_base64": base64.b64encode(qr_png(tse())).decode()}).json()
    assert got["codes"][0]["kind"] == "receipt" and got["codes"][0]["receipt"]["total"] == 83.32
    assert client.post(f"{API}/receipts/read-qr", json={}).json()["code"] == "nothing_to_read"
    script = base64.b64encode(b"#!/bin/sh\nrm -rf /\n").decode()
    assert client.post(f"{API}/receipts/read-qr", json={"filename": "x.sh", "content_base64": script}).status_code == 422
    nothing = client.post(f"{API}/receipts/read-qr", json={"filename": "white.png", "content_base64": base64.b64encode(_white_png()).decode()}).json()
    assert nothing["codes"] == []
    assert client.get(f"{API}/documents").json()["total"] == 0  # nothing stored


def _white_png() -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("L", (200, 200), 255).save(buf, format="PNG")
    return buf.getvalue()


# --- fetching a digital receipt ---------------------------------------------------------------------------------------

PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n"


@pytest.fixture()
def web(monkeypatch):
    """Invented hosts: bon.example.org is public, intern.example.org resolves into the home network. Requests go to
    the handler below, never to the network."""
    import ipaddress
    from app import net, receipts
    seen: list[str] = []
    routes: dict[str, httpx.Response] = {}

    def resolve(host: str) -> list:
        ip = net.parse_ip(host)
        if ip is not None:
            return [ip]
        return [ipaddress.ip_address({"intern.example.org": "192.168.1.20", "rebind.example.org": "203.0.113.9"}.get(host, "8.8.4.4"))]

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        resp = routes.get(str(request.url))
        return resp if resp is not None else httpx.Response(404)
    monkeypatch.setattr(net, "_resolve", resolve)
    monkeypatch.setattr(receipts, "_transport", httpx.MockTransport(handler))
    return seen, routes


def test_fetch_stores_the_receipt_with_its_source(client, web):
    seen, routes = web
    routes["https://bon.example.org/r/1"] = httpx.Response(302, headers={"location": "/files/bon-1.pdf"})
    routes["https://bon.example.org/files/bon-1.pdf"] = httpx.Response(200, headers={"content-type": "application/pdf"}, content=PDF)
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/r/1"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["source"] == "url" and d["fields"]["source_url"] == "https://bon.example.org/r/1"
    assert d["files"][0]["filename"] == "bon-1.pdf" and client.get(f"{API}/files/{d['files'][0]['id']}").content == PDF  # never re-encoded
    assert seen == ["https://bon.example.org/r/1", "https://bon.example.org/files/bon-1.pdf"]
    audit = client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]
    assert any(a["action"] == "receipt_fetch" for a in audit)
    # the same receipt again: already stored
    assert client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/r/1"}).json()["code"] == "duplicate"


def test_fetch_refuses_internal_addresses_at_every_hop(client, web):
    seen, routes = web
    for url, code in (("http://bon.example.org/r/1", "https_only"), ("https://127.0.0.1/r", "private_address"),
                      ("https://intern.example.org/r", "private_address"), ("https://rebind.example.org/r", "private_address"),
                      ("https://localhost:8855/api/v1/me", "private_address"), ("https://[fd00::1]/r", "private_address"),
                      ("https://user:pw@bon.example.org/r", "bad_url"), ("ftp://bon.example.org/r", "https_only")):
        r = client.post(f"{API}/receipts/fetch", json={"url": url})
        assert r.status_code == 400 and r.json()["code"] == code, (url, r.text)
    assert seen == []  # refused before any request
    routes["https://bon.example.org/r/2"] = httpx.Response(301, headers={"location": "https://169.254.169.254/latest/meta-data"})
    routes["https://bon.example.org/r/3"] = httpx.Response(302, headers={"location": "https://intern.example.org/bon.pdf"})
    routes["https://bon.example.org/r/4"] = httpx.Response(302, headers={"location": "http://bon.example.org/bon.pdf"})
    for n, code in ((2, "private_address"), (3, "private_address"), (4, "https_only")):
        r = client.post(f"{API}/receipts/fetch", json={"url": f"https://bon.example.org/r/{n}"})
        assert r.status_code == 400 and r.json()["code"] == code, r.text
    assert not any("169.254" in u or "intern." in u or u.startswith("http:") for u in seen)
    for i in range(7):
        routes[f"https://bon.example.org/loop/{i}"] = httpx.Response(302, headers={"location": f"/loop/{i + 1}"})
    assert client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/loop/0"}).json()["code"] == "too_many_redirects"
    assert client.get(f"{API}/documents").json()["total"] == 0


def test_fetch_limits_size_and_type(client, web, monkeypatch):
    from app import receipts
    _, routes = web
    monkeypatch.setattr(receipts, "MAX_MB", 1)
    routes["https://bon.example.org/big"] = httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF-" + b"0" * (1024 * 1024))
    routes["https://bon.example.org/claim"] = httpx.Response(200, headers={"content-type": "application/pdf", "content-length": str(50 * 1024 * 1024)},
                                                            content=PDF)
    routes["https://bon.example.org/zip"] = httpx.Response(200, headers={"content-type": "application/zip"}, content=b"PK\x03\x04")
    routes["https://bon.example.org/gone"] = httpx.Response(410)
    routes["https://bon.example.org/raw"] = httpx.Response(200, headers={"content-type": "application/octet-stream"}, content=PDF + b"raw")
    assert client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/big"}).status_code == 413
    assert client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/claim"}).status_code == 413
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/zip"})
    assert r.status_code == 422 and r.json()["code"] == "unsupported_type"
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/gone"})
    assert r.status_code == 502 and r.json()["code"] == "fetch_failed" and r.json()["http_status"] == 410
    raw = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/raw"}).json()
    assert raw["files"][0]["content_type"] == "application/pdf" and raw["files"][0]["filename"] == "raw.pdf"


def test_a_web_page_receipt_goes_the_way_of_every_html_file(client, web):
    _, routes = web
    html = b"<!doctype html><html><body><h1>Musterladen</h1><p>Summe 12,50 EUR</p><script>alert(1)</script></body></html>"
    routes["https://bon.example.org/view"] = httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=html)
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://bon.example.org/view"})
    assert r.status_code == 202 and r.json()["code"] == "quarantined"  # held like an uploaded web page
    held = client.get(f"{API}/quarantine").json()["items"]
    assert held[0]["filename"] == "view.html" and held[0]["source"] == "url"


def test_an_agent_fetches_with_the_persons_rights(client, web):
    from app import auth, commands, db
    from app.commands import CommandError, Context
    _, routes = web
    routes["https://bon.example.org/a.pdf"] = httpx.Response(200, headers={"content-type": "application/pdf"}, content=PDF + b"%agent")
    with db.SessionLocal() as s:
        uid = auth.first_admin(s).id
        ctx = Context(session=s, actor="agent for me", via="mcp", user_id=uid, how="agent")
        out = commands.run(ctx, "receipt.fetch", {"url": "https://bon.example.org/a.pdf"})
        assert out.source == "url" and out.files[0].created_by == "agent for me"  # a write: runs directly, not a proposal
        with pytest.raises(CommandError) as exc:
            commands.run(ctx, "receipt.fetch", {"url": "https://bon.example.org/a.pdf", "space_id": "no-such-space"})
        assert exc.value.status in (403, 404)


def test_the_connection_itself_checks_the_address_again(client, monkeypatch):
    """A name that answers a public address to the check and an internal one when connecting (DNS rebinding) is refused
    by the connection pinned to checked addresses – the real transport, no request leaves the machine."""
    import ipaddress
    from app import net, receipts
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    answers = iter(["8.8.4.4"] + ["127.0.0.1"] * 5)
    monkeypatch.setattr(net, "_resolve", lambda host: [ipaddress.ip_address(next(answers))])
    monkeypatch.setattr(receipts, "_transport", None)
    r = client.post(f"{API}/receipts/fetch", json={"url": "https://rebind.example.org:9/bon.pdf"})
    assert r.status_code == 400 and r.json()["code"] == "private_address", r.text


def test_the_mcp_tool_says_it_reaches_outside():
    import asyncio
    from app import main, mcp_server  # noqa: F401
    tools = {t.name: t for t in asyncio.run(mcp_server.build().list_tools())}
    assert tools["receipt_fetch"].annotations.open_world_hint is True and tools["receipt_fetch"].annotations.read_only_hint is False
    assert tools["receipt_read_qr"].annotations.read_only_hint is True


def test_a_code_on_a_later_page_is_found_when_the_text_speaks_of_a_tse(client):
    """A long receipt scanned on two pages: the first page has no code, but its text names the TSE, so the pages are
    read once more (sharper, up to three) and the code at the end is found."""
    from PIL import Image
    from pypdf import PdfReader, PdfWriter
    from conftest import pdf_with_text
    img = Image.open(io.BytesIO(qr_png(tse(serial="TESTKASSE-0004"), scale=4))).convert("RGB")
    pic = io.BytesIO()
    img.save(pic, format="PDF", resolution=150)
    out = PdfWriter()
    out.add_page(PdfReader(io.BytesIO(pdf_with_text("Musterladen\nKassenbon\nTSE-Transaktion 4711"))).pages[0])
    out.add_page(PdfReader(pic).pages[0])
    buf = io.BytesIO()
    out.write(buf)
    doc = upload(client, "lang.pdf", buf.getvalue(), "application/pdf")
    assert doc["fields"]["_receipt"]["client_serial"] == "TESTKASSE-0004"
    plain = upload(client, "plain.pdf", pdf_with_text("Brief ohne Kasse\nSehr geehrte Frau Muster"), "application/pdf")
    assert "_receipt" not in plain["fields"]
