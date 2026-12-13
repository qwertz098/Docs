"""Text from mails and Office files without Tika or Gotenberg (Paperless comparison top-10 #5, owner 2026-12-13: „und
alles Offene dann auch noch umsetzen."): .eml and Outlook .msg with their headers as fields and a readable view,
xlsx, pptx, docx, odt, ods and odp through zipfile and a DTD-free XML parser, with size limits; the original stays as
it was sent, and the file is read in the sandbox when one is set up."""
import hashlib
import io
import zipfile
from datetime import datetime, timezone
from email.message import EmailMessage

import pytest

from msgfile import lzfu, outlook
from test_core import API, upload
from test_spaces import login, multi  # noqa: F401  (fixture)


def _eml_plain() -> bytes:
    m = EmailMessage()
    m["From"] = "Stadtwerke Musterstadt <rechnung@stadtwerke.example>"
    m["To"] = "Erika Muster <erika@example.org>, max@example.org"
    m["Cc"] = "Buchhaltung <bh@example.org>"
    m["Subject"] = "Ihre Rechnung März – Kundennummer 4711"
    m["Date"] = "Wed, 12 Mar 2025 09:30:00 +0100"
    m["Message-ID"] = "<abc@stadtwerke.example>"
    m.set_content("Sehr geehrte Frau Muster,\n\nanbei Ihre Rechnung über 84,20 EUR, fällig am 26.03.2025.\n\nFreundliche Grüße")
    m.add_alternative("<html><body><p>Sehr geehrte Frau Muster,</p><p>anbei <b>Ihre Rechnung</b>.</p></body></html>", subtype="html")
    m.add_attachment(b"%PDF-1.4\n%fake\n", maintype="application", subtype="pdf", filename="Rechnung-2025-03.pdf")
    m.add_attachment("Datum;Betrag\n12.03.2025;84,20\n".encode(), maintype="text", subtype="csv", filename="posten.csv")
    return m.as_bytes()


def _eml_html_only() -> bytes:
    m = EmailMessage()
    m["From"] = "Newsletter <news@shop.example>"
    m["To"] = "erika@example.org"
    m["Subject"] = "=?iso-8859-1?q?Bestellbest=E4tigung?="
    m["Date"] = "Thu, 13 Mar 2025 10:00:00 +0000"
    m.set_content("<html><head><title>T</title><style>p{color:red}</style><script>alert('x')</script></head><body>"
                  "<h1>Danke für Ihre Bestellung</h1><img src='https://tracker.example/p.gif' alt='Logo'>"
                  "<table><tr><td>Artikel</td><td>Preis</td></tr><tr><td>Kaffee</td><td>9,99&nbsp;EUR</td></tr></table>"
                  "<p>Mehr unter <a href='https://shop.example/bestellung/77'>Ihr Konto</a>.</p>"
                  "<iframe src='https://evil.example/'></iframe></body></html>", subtype="html", charset="iso-8859-1")
    return m.as_bytes()


def _zip(parts: dict[str, str | bytes], first: tuple[str, bytes] | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if first:
            z.writestr(zipfile.ZipInfo(first[0]), first[1])  # ODF: "mimetype" first and stored
        for name, data in parts.items():
            z.writestr(name, data)
    return buf.getvalue()


CT = '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'
RELNS = "http://schemas.openxmlformats.org/package/2006/relationships"
SML = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def xlsx(rows_by_sheet: dict[str, list[list[str | int]]]) -> bytes:
    strings: list[str] = []
    parts: dict[str, str | bytes] = {"[Content_Types].xml": CT}
    sheets, rels = [], []
    for i, (name, rows) in enumerate(rows_by_sheet.items(), 1):
        sheets.append(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>')
        rels.append(f'<Relationship Id="rId{i}" Type="{RNS}/worksheet" Target="worksheets/sheet{i}.xml"/>')
        xml_rows = []
        for r, row in enumerate(rows, 1):
            cells = []
            for value in row:
                if isinstance(value, int):
                    cells.append(f"<c><v>{value}</v></c>")
                else:
                    strings.append(value)
                    cells.append(f'<c t="s"><v>{len(strings) - 1}</v></c>')
            xml_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
        parts[f"xl/worksheets/sheet{i}.xml"] = f'<worksheet xmlns="{SML}"><sheetData>{"".join(xml_rows)}</sheetData></worksheet>'
    parts["xl/workbook.xml"] = f'<workbook xmlns="{SML}" xmlns:r="{RNS}"><sheets>{"".join(sheets)}</sheets></workbook>'
    parts["xl/_rels/workbook.xml.rels"] = f'<Relationships xmlns="{RELNS}">{"".join(rels)}</Relationships>'
    parts["xl/sharedStrings.xml"] = f'<sst xmlns="{SML}">' + "".join(
        f"<si><t>{s}</t></si>" if k else f"<si><r><t>{s[:3]}</t></r><r><t>{s[3:]}</t></r><rPh><t>ふりがな</t></rPh></si>"
        for k, s in enumerate(strings)) + "</sst>"
    return _zip(parts)


def pptx(slides: list[list[str]], notes: str | None = None) -> bytes:
    a, p = "http://schemas.openxmlformats.org/drawingml/2006/main", "http://schemas.openxmlformats.org/presentationml/2006/main"
    parts: dict[str, str | bytes] = {"[Content_Types].xml": CT}
    ids, rels = [], []
    for i, lines in enumerate(slides, 1):
        ids.append(f'<p:sldId id="{255 + i}" r:id="rId{i}"/>')
        rels.append(f'<Relationship Id="rId{i}" Type="{RNS}/slide" Target="slides/slide{i}.xml"/>')
        body = "".join(f"<a:p><a:r><a:t>{t}</a:t></a:r></a:p>" for t in lines)
        parts[f"ppt/slides/slide{i}.xml"] = f'<p:sld xmlns:p="{p}" xmlns:a="{a}"><p:cSld><p:spTree><p:sp><p:txBody>{body}</p:txBody></p:sp></p:spTree></p:cSld></p:sld>'
    # slides listed in reverse order in the folder names: the presentation's order counts
    parts["ppt/presentation.xml"] = f'<p:presentation xmlns:p="{p}" xmlns:r="{RNS}"><p:sldIdLst>{"".join(ids)}</p:sldIdLst></p:presentation>'
    parts["ppt/_rels/presentation.xml.rels"] = f'<Relationships xmlns="{RELNS}">{"".join(rels)}</Relationships>'
    if notes:
        parts["ppt/slides/_rels/slide1.xml.rels"] = f'<Relationships xmlns="{RELNS}"><Relationship Id="rId9" Type="{RNS}/notesSlide" Target="../notesSlides/notesSlide1.xml"/></Relationships>'
        parts["ppt/notesSlides/notesSlide1.xml"] = f'<p:notes xmlns:p="{p}" xmlns:a="{a}"><a:p><a:r><a:t>{notes}</a:t></a:r></a:p><a:p><a:r><a:t>1</a:t></a:r></a:p></p:notes>'
    return _zip(parts)


ODF_NS = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
          'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"')


def odf(kind: str, body: str) -> bytes:
    mime = {"odt": "text", "ods": "spreadsheet", "odp": "presentation"}[kind]
    content = f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {ODF_NS}><office:body>{body}</office:body></office:document-content>'
    return _zip({"content.xml": content, "META-INF/manifest.xml": "<manifest/>"},
                first=("mimetype", f"application/vnd.oasis.opendocument.{mime}".encode()))


# --- reading -----------------------------------------------------------------------------------------------------------

def test_eml_headers_body_and_attachments():
    from app import mailtext
    r = mailtext.read(_eml_plain(), "rechnung.eml")
    assert r["source"] == "mail" and r["mail"]["body_kind"] == "plain"
    assert r["fields"] == {"mail_from": "Stadtwerke Musterstadt <rechnung@stadtwerke.example>",
                           "mail_to": "Erika Muster <erika@example.org>, max@example.org", "mail_cc": "Buchhaltung <bh@example.org>",
                           "mail_date": "2025-03-12T09:30:00+01:00", "mail_subject": "Ihre Rechnung März – Kundennummer 4711",
                           "mail_attachments": "Rechnung-2025-03.pdf, posten.csv"}
    assert r["text"].startswith("From: Stadtwerke Musterstadt") and "fällig am 26.03.2025" in r["text"]
    assert r["text"].endswith("Attachments: Rechnung-2025-03.pdf, posten.csv")
    assert [a["name"] for a in r["mail"]["attachments"]] == ["Rechnung-2025-03.pdf", "posten.csv"]


def test_an_html_mail_becomes_plain_text_without_scripts_or_remote_content():
    from app import mailtext
    r = mailtext.read(_eml_html_only(), "news.eml")
    body = r["mail"]["body"]
    assert r["mail"]["body_kind"] == "html" and r["fields"]["mail_subject"] == "Bestellbestätigung"
    assert "Danke für Ihre Bestellung" in body and "Kaffee\t9,99 EUR" in body and "[Logo]" in body
    assert "Ihr Konto <https://shop.example/bestellung/77>" in body
    for bad in ("alert", "color:red", "tracker.example", "evil.example", "<", "T\n"):
        assert bad not in body.replace("<https://shop.example/bestellung/77>", ""), bad
    assert mailtext.looks_like_mail(_eml_html_only()) and not mailtext.looks_like_mail(b"Hallo\nFrom: nobody")


def test_outlook_msg_with_recipients_attachments_and_bodies():
    from app import mailtext
    sent = datetime(2025, 3, 12, 8, 30, tzinfo=timezone.utc)
    msg = outlook("Angebot 2025-17", "Müller GmbH", "info@mueller.example", body="Guten Tag,\r\nanbei unser Angebot.\r\n",
                  to=[("Erika Muster", "erika@example.org")], cc=[("Max", "max@example.org")], sent=sent,
                  attachments=[("Angebot.pdf", b"%PDF-1.4 " + b"x" * 6000), ("Preise.xlsx", b"PK")])
    r = mailtext.read(msg, "angebot.msg")
    assert r["fields"]["mail_from"] == "Müller GmbH <info@mueller.example>"
    assert r["fields"]["mail_to"] == "Erika Muster <erika@example.org>" and r["fields"]["mail_cc"] == "Max <max@example.org>"
    assert r["fields"]["mail_date"] == "2025-03-12T08:30:00+00:00" and r["mail"]["format"] == "msg"
    assert r["mail"]["body"] == "Guten Tag,\nanbei unser Angebot."
    assert [(a["name"], a["size"]) for a in r["mail"]["attachments"]] == [("Angebot.pdf", 6009), ("Preise.xlsx", 2)]
    # only HTML, only compressed RTF, compressed RTF around HTML (Outlook's usual way)
    assert mailtext.read(outlook("H", "A", "a@x.example", html="<p>Hallo <b>Welt</b></p><script>x()</script>"), "h.msg")["mail"]["body"] == "Hallo Welt"
    rtf = mailtext.read(outlook("R", "A", "a@x.example", rtf=lzfu(b"{\\rtf1\\ansi{\\fonttbl{\\f0 Arial;}}Erste\\par Zweite \\'e4 \\u8364? Euro}")), "r.msg")
    assert rtf["mail"]["body"] == "Erste\nZweite ä € Euro" and rtf["mail"]["body_kind"] == "rtf"
    wrapped = (b"{\\rtf1\\ansi\\fromhtml1 {\\*\\htmltag19 <html>}{\\*\\htmltag50 <body>}\\htmlrtf {\\htmlrtf0 Sehr geehrte"
               b"{\\*\\htmltag116 <br>}\\htmlrtf\\par\\htmlrtf0 Damen und Herren}{\\*\\htmltag58 </body>}}")
    got = mailtext.read(outlook("W", "A", "a@x.example", rtf=lzfu(wrapped)), "w.msg")["mail"]
    assert got["body"] == "Sehr geehrte\nDamen und Herren" and got["body_kind"] == "html"
    # the internet headers of a received mail win for From and To
    hdr = "From: Real Sender <real@sender.example>\r\nTo: erika@example.org\r\nDate: Wed, 12 Mar 2025 09:30:00 +0100\r\n\r\n"
    got = mailtext.read(outlook("X", "Exchange Name", "/O=ORG/CN=X", body="b", headers=hdr), "x.msg")["fields"]
    assert got["mail_from"] == "Real Sender <real@sender.example>" and got["mail_to"] == "erika@example.org"


def test_broken_or_hostile_compound_files_end_in_an_error_not_a_hang():
    from app import cfb, mailtext
    good = outlook("S", "A", "a@x.example", body="b")
    for bad in (good[:600], good[:512] + b"\xff" * (len(good) - 512), b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600):
        with pytest.raises((ValueError, KeyError, IndexError)):
            mailtext.read_msg(bad)
    assert cfb.CompoundFile(good).read("__substg1.0_1000001F") == "b".encode("utf-16-le")
    # a FAT whose directory chain points at itself
    import struct
    data = bytearray(good)
    dir_start, fat0 = struct.unpack_from("<I", data, 0x30)[0], struct.unpack_from("<I", data, 0x4C)[0]
    struct.pack_into("<I", data, (fat0 + 1) * 512 + dir_start * 4, dir_start)
    with pytest.raises(ValueError, match="chain"):
        cfb.CompoundFile(bytes(data))


def test_office_files_give_text():
    from app import officetext
    x = officetext.read(xlsx({"Kosten 2025": [["Monat", "Strom", "Gas"], ["Januar", 84, 120]], "Leer": [], "Notiz": [["Zählerstand"]]}), "k.xlsx")
    assert x["text"] == "# Kosten 2025\nMonat\tStrom\tGas\nJanuar\t84\t120\n# Leer\n# Notiz\nZählerstand" and x["source"] == "office"
    p = officetext.read(pptx([["Quartalsbericht", "Umsatz +12 %"], ["Ausblick 2026"]], notes="Sprechernotiz: Zahlen prüfen"), "q.pptx")
    assert p["text"] == "# 1\nQuartalsbericht\nUmsatz +12 %\nSprechernotiz: Zahlen prüfen\n# 2\nAusblick 2026"
    t = officetext.read(odf("odt", '<office:text><text:h>Mietvertrag</text:h><text:p>Zwischen<text:s text:c="2"/>A<text:tab/>und B'
                                   '<office:annotation><text:p>Kommentar</text:p></office:annotation></text:p></office:text>'), "m.odt")
    assert t["text"] == "Mietvertrag\nZwischen  A\tund B"
    s = officetext.read(odf("ods", '<office:spreadsheet><table:table table:name="Konto"><table:table-row><table:table-cell><text:p>IBAN</text:p>'
                                   '</table:table-cell><table:table-cell table:number-columns-repeated="2"><text:p>x</text:p></table:table-cell>'
                                   '<table:table-cell table:number-columns-repeated="16000"/></table:table-row>'
                                   '<table:table-row table:number-rows-repeated="1048000"><table:table-cell/></table:table-row>'
                                   '</table:table></office:spreadsheet>'), "k.ods")
    assert s["text"] == "# Konto\nIBAN\tx\tx"  # 16 000 empty cells and a million empty rows are not expanded
    o = officetext.read(odf("odp", '<office:presentation><draw:page draw:name="Titel"><draw:frame><draw:text-box><text:p>Hallo</text:p>'
                                   '</draw:text-box></draw:frame></draw:page></office:presentation>'), "p.odp")
    assert o["text"] == "# Titel\nHallo"
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    d = officetext.read(_zip({"[Content_Types].xml": CT, "word/document.xml": f'<w:document xmlns:w="{w}"><w:body><w:p><w:r><w:t>Kündigung</w:t>'
                                                                              f'<w:tab/><w:t>zum 31.03.</w:t></w:r></w:p></w:body></w:document>'}), "k.docx")
    assert d["text"] == "Kündigung\tzum 31.03." and d["source"] == "docx"
    assert officetext.kind_of(xlsx({"a": [["b"]]}), "no-ending") == "xlsx"


def test_office_files_with_a_dtd_or_too_large_parts_are_not_read(monkeypatch):
    from app import officetext, reading
    lol = ('<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;">]>'
           f'<worksheet xmlns="{SML}"><sheetData><row><c t="inlineStr"><is><t>&lol2;</t></is></c></row></sheetData></worksheet>')
    bomb = xlsx({"a": [["x"]]})
    parts = {"[Content_Types].xml": CT, "xl/workbook.xml": f'<workbook xmlns="{SML}" xmlns:r="{RNS}"><sheets><sheet name="a" r:id="rId1"/></sheets></workbook>',
             "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{RELNS}"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
             "xl/worksheets/sheet1.xml": lol}
    r = reading.read(_zip(parts), "lol.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert r["text"] == "" and r["source"] == "none" and "DTD" in r["notes"][0]
    monkeypatch.setattr(officetext, "MAX_PART", 100)
    r = reading.read(bomb, "big.xlsx", "application/octet-stream")
    assert r["text"] == "" and "larger than" in r["notes"][0]
    ext = _zip({"[Content_Types].xml": CT, "xl/workbook.xml": f'<workbook xmlns="{SML}"/>',
                "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{RELNS}"><Relationship Id="x" TargetMode="External" Target="https://evil.example/"/></Relationships>'})
    monkeypatch.setattr(officetext, "MAX_PART", 64 * 1024 * 1024)
    assert reading.read(ext, "e.xlsx", "")["text"] == ""  # an external target is never followed


# --- as documents ------------------------------------------------------------------------------------------------------

def test_a_mail_upload_is_searchable_with_fields_title_and_a_readable_view(client):
    raw = _eml_plain()
    d = upload(client, "mail.eml", raw, "message/rfc822")
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["title"] == "Ihre Rechnung März – Kundennummer 4711" and full["text_source"] == "mail"
    assert full["fields"]["mail_from"].startswith("Stadtwerke") and full["fields"]["mail_attachments"] == "Rechnung-2025-03.pdf, posten.csv"
    main = full["files"][0]
    assert main["content_type"] == "message/rfc822" and main["sha256"] == hashlib.sha256(raw).hexdigest()
    assert client.get(f"{API}/files/{main['id']}").content == raw  # the original, bit for bit
    assert full["suggestions"]["doc_date"]["value"] == "2025-03-12" and full["suggestions"]["due_date"]["value"] == "2025-03-26"
    hits = client.get(f"{API}/documents", params={"q": "Kundennummer"}).json()["items"]
    assert [h["id"] for h in hits] == [d["id"]]
    view = client.get(f"{API}/documents/{d['id']}/mail").json()
    assert view["sender"] == "Stadtwerke Musterstadt <rechnung@stadtwerke.example>" and view["format"] == "eml"
    assert "84,20 EUR" in view["body"] and [a["name"] for a in view["attachments"]] == ["Rechnung-2025-03.pdf", "posten.csv"]
    other = upload(client, "k.xlsx", xlsx({"Kosten": [["Heizöl", 1200]]}), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert client.get(f"{API}/documents/{other['id']}/mail").json()["code"] == "not_mail"
    assert "Heizöl\t1200" in client.get(f"{API}/documents/{other['id']}").json()["text"]


def test_an_outlook_upload_and_reading_again(client):
    msg = outlook("Kündigungsbestätigung", "Fitness AG", "service@fitness.example", body="Ihre Kündigung zum 31.12.2025 ist bestätigt.",
                  sent=datetime(2025, 3, 1, 12, 0, tzinfo=timezone.utc))
    d = upload(client, "k.msg", msg, "application/octet-stream")
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["files"][0]["content_type"] == "application/vnd.ms-outlook" and full["title"] == "Kündigungsbestätigung"
    assert "31.12.2025" in full["text"] and full["fields"]["mail_from"] == "Fitness AG <service@fitness.example>"
    again = client.post(f"{API}/documents/{d['id']}/reread", json={}).json()
    assert again["fields"]["mail_subject"] == "Kündigungsbestätigung"
    assert client.get(f"{API}/documents/{d['id']}/mail").json()["body"].startswith("Ihre Kündigung")


def test_a_second_person_must_not_read_the_mail_view(client, multi):  # noqa: F811
    login(client, "p1")
    d = upload(client, "privat.eml", _eml_plain(), "message/rfc822")
    assert client.get(f"{API}/documents/{d['id']}/mail").status_code == 200
    login(client, "p2")
    assert client.get(f"{API}/documents/{d['id']}/mail").status_code == 404


def test_mails_and_office_files_are_read_in_the_sandbox(client, monkeypatch):
    import threading
    import time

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
    calls = []
    real = sandbox_server.run_isolated
    monkeypatch.setattr(sandbox_server, "run_isolated", lambda op, *a, **k: calls.append(op) or real(op, *a, **k))
    try:
        d = upload(client, "a.eml", _eml_plain(), "message/rfc822")
        assert client.get(f"{API}/documents/{d['id']}/mail").json()["subject"].startswith("Ihre Rechnung")
        o = upload(client, "p.odt", odf("odt", "<office:text><text:p>Aus der Sandbox</text:p></office:text>"), "application/vnd.oasis.opendocument.text")
        assert client.get(f"{API}/documents/{o['id']}").json()["text"] == "Aus der Sandbox"
        assert calls.count("read") == 3 and "check" in calls
    finally:
        server.should_exit = True
        th.join(5)
