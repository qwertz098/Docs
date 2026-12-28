"""Fable review 6b (parsers, mail, locked PDFs, sandbox ops): regressions for its findings (numbers as in the review)."""
import multiprocessing as mp
import resource
import time

import pytest


def _within(seconds: float, fn, *args) -> float:
    """Run fn(*args) in a child process and return the processor time it took (not the clock: a busy machine made
    0.5 s into 1.1 s on 2026-12-28); a run that is not done after `seconds` on the clock is killed and fails the test
    (a regex holds the GIL, so a thread could not be stopped)."""
    ctx = mp.get_context("fork")

    def used() -> float:  # of the finished child processes
        r = resource.getrusage(resource.RUSAGE_CHILDREN)
        return r.ru_utime + r.ru_stime
    before = used()
    p = ctx.Process(target=fn, args=args)
    p.start()
    p.join(seconds)
    if p.is_alive():
        p.kill()
        p.join()
        raise AssertionError(f"{fn.__name__} took longer than {seconds} s")
    assert p.exitcode == 0, f"{fn.__name__} failed (exit code {p.exitcode})"
    return used() - before


# --- 1: the date and invoice-number rules on adversarial text ---------------------------------------------------------

KB100 = 100_000
ADVERSARIAL = {
    "digit, then blanks": "Notiz 1" + " " * KB100 + "x",
    "digit, then blank lines": "x 1" + "\n" * KB100,
    "month, day, then blanks": "mar 1" + " " * KB100,
    "label, then blanks": "Rechnungsnr" + " " * KB100,
    "blanks and line breaks": "März 1" + " \n" * (KB100 // 2),
    "one line of dates": "01.03.2025 " * (KB100 // 11),
    "a place, then blanks": "Berlin, " + " " * KB100 + "12.03.2025",
    "long lines of dates": ("x" * 300 + " 12.03.2025 13.03.2025\n") * (KB100 // 320),
    "era and year marks": "2025年" + " " * KB100,
}


def _all_rules(text: str) -> None:
    from app import dates, suggest
    dates.letter_date(text)
    dates.due_date(text)
    dates.occurs(text, "2025-03-12")
    suggest.rules(text)


def _deadline_rules(text: str) -> None:
    from datetime import date

    from app import dates
    dates.deadlines(text)
    dates.deadlines(text, letter=date(2026, 12, 1))  # with the letter's date also the periods counted from it


def test_1_the_rules_read_100_kb_of_adversarial_text_in_well_under_a_second():
    for name, text in ADVERSARIAL.items():
        took = _within(5, _all_rules, text)
        assert took < 1.0, f"{name}: {took:.2f} s"
    one_line = {f"one line: {w}": (w + " ") * (100_000 // len(w)) for w in (
        "Ablauf 12.03.2099", "Termin am 12.03.2099 um 14:30 Uhr", "Widerspruch innerhalb eines Monats nach Bekanntgabe")}
    for name, text in {**ADVERSARIAL, **one_line}.items():  # 14 s for blank lines after a digit before 2026-12-28
        took = _within(5, _deadline_rules, text)
        assert took < 1.5, f"deadlines, {name}: {took:.2f} s"


def test_1_many_dates_are_not_compared_with_each_other():
    from app import dates
    csv = "".join(f"{(i % 28) + 1:02d}.03.2025;Buchung {i};-12,34\n" for i in range(20_000))
    t = time.perf_counter()
    found = dates.find(csv, limit=len(csv))
    assert time.perf_counter() - t < 1.5
    assert len(found) == dates.MAX_DATES and found[0].value.day == 1 and [f.start for f in found] == sorted(f.start for f in found)


def test_1_the_bounded_rules_read_what_they_read_before():
    from datetime import date

    from app import dates, suggest
    today = date(2026, 12, 13)
    assert dates.letter_date("Berlin, den 3.   März 2025\nSehr geehrte", today=today) == (date(2025, 3, 3), True)
    assert dates.letter_date("Datum:\n12 de\n marzo de 2025", today=today)[0] == date(2025, 3, 12)
    assert dates.letter_date("Rechnung\nMarch 12 ,   2025", today=today)[0] == date(2025, 3, 12)
    assert dates.due_date("Zahlbar bis 15.01.2027", today=today) == (date(2027, 1, 15), True)
    assert dates.occurs("am 2025 年 3 月 12 日", "2025-03-12")
    assert suggest.rules("Rechnungsnr.:    R-2025-17\nGesamt 12,00 EUR")["invoice_number"] == "R-2025-17"
    # a date alone on its line after a long blank run, and a period's "bis" across a short gap
    assert dates.find("x\n" + " " * 40 + "12.03.2025\n", today=today)[0].kind == "date"
    assert [f.kind for f in dates.find("Leistung 01.03.2025 bis 31.03.2025", today=today)] == ["other", "other"]


# --- a sandbox server for the tests below ---------------------------------------------------------------------------

def _sandbox(monkeypatch):
    """A real sandbox server in a thread (its readers in forked children); returns a function that stops it."""
    import threading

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
    monkeypatch.setenv("DOCS_SANDBOX_TOKEN", "t0k3n-t0k3n-t0k3n")

    def stop():
        server.should_exit = True
        th.join(5)
    return stop


# --- 3: whatever a mail contains, the mail itself is stored -----------------------------------------------------------

FWD_HEAD = (b"From: anna@example.org\r\nTo: anna@docs.example.com\r\nSubject: Fwd\r\nMIME-Version: 1.0\r\n"
            b"Content-Type: multipart/mixed; boundary=B\r\n\r\n--B\r\nContent-Type: text/plain\r\n\r\nsee attached\r\n")


def _nested(levels: int) -> bytes:
    inner = b"From: a@b.c\r\nSubject: innermost\r\n\r\nhello\r\n"
    for _ in range(levels):
        inner = b"From: a@b.c\r\nSubject: level\r\nMIME-Version: 1.0\r\nContent-Type: message/rfc822\r\n\r\n" + inner
    return FWD_HEAD + b"--B\r\nContent-Type: message/rfc822\r\nContent-Disposition: attachment\r\n\r\n" + inner + b"\r\n--B--\r\n"


def _with_eml(disposition: bytes) -> bytes:
    """A forwarded .eml whose own attachment has a broken Content-Disposition (found by fuzzing)."""
    inner = (b"From: Stadtwerke <rechnung@stadtwerke.de>\r\nSubject: Rechnung\r\nMIME-Version: 1.0\r\n"
             b"Content-Type: multipart/mixed; boundary=I\r\n\r\n--I\r\nContent-Type: text/plain\r\n\r\nAnbei.\r\n--I\r\n"
             b"Content-Type: application/pdf\r\nContent-Disposition: " + disposition + b"\r\n\r\n%PDF-1.4\r\n--I--\r\n")
    return FWD_HEAD + b"--B\r\nContent-Type: message/rfc822\r\nContent-Disposition: attachment; filename=o.eml\r\n\r\n" + inner + b"\r\n--B--\r\n"


def _bad_codepage_msg() -> bytes:
    """An Outlook item whose code page is no codec (99999) and whose body is HTML only."""
    import struct

    from msgfile import _props, _u, compound
    return compound({"__substg1.0_0037001F": _u("Rechnung"), "__substg1.0_10130102": b"<p>hi</p>",
                     "__properties_version1.0": _props({0x3FDE: (0x0003, struct.pack("<i", 99999))}, 32),
                     "__attach_version1.0_#00000000/__substg1.0_3707001F": _u("a.pdf"),
                     "__attach_version1.0_#00000000/__substg1.0_37010102": b"%PDF-1.4 x",
                     "__attach_version1.0_#00000000/__properties_version1.0": _props({}, 8)})


def test_3_split_never_raises_and_keeps_the_mail_when_a_part_cannot_be_taken_out():
    from email.message import EmailMessage

    from app import mailparts
    for levels in (300, 1000):
        raw = _nested(levels)
        msg, problem = mailparts.parse(raw)
        d = mailparts.split(msg, raw, "Fwd", keep=False, problem=problem)
        kept = [g.mail for g in d.groups if g.mail is not None and not g.original]
        assert kept and kept[0].data == raw, levels  # the incoming mail as it came
        assert d.dropped and ("nested more than" in d.dropped[0] or "cannot be taken apart" in d.dropped[0])
    for disposition in (b"attachment; filename*0*=us-ascii''x; filename*1*", b"attachment; filename*0*=us-a\x00scii''x; filename*1*=y"):
        raw = _with_eml(disposition)
        d = mailparts.split(*mailparts.parse(raw)[:1], raw, "Fwd", keep=False)
        assert [g.original for g in d.groups] == [True] and d.groups[0].mail.name == "o.eml"
        assert [f.name for f in d.groups[0].attachments] == ["attachment1"]  # the broken name: one of our own
    outer = EmailMessage()
    outer["From"], outer["To"], outer["Subject"] = "anna@example.org", "anna@docs.example.com", "WG"
    outer.set_content("x")
    outer.add_attachment(_bad_codepage_msg(), maintype="application", subtype="octet-stream", filename="a.msg")
    raw = outer.as_bytes()
    d = mailparts.split(mailparts.parse(raw)[0], raw, "WG", keep=False)
    assert d.groups[0].original and [f.data for f in d.groups[0].attachments] == [b"%PDF-1.4 x"]


def test_3_a_deeply_nested_mail_is_stored_by_the_receiver(client, monkeypatch, people):
    from test_mail_markers import H, _setup
    _setup(client, monkeypatch, people)
    raw = _nested(1000)
    r = client.post("/api/v1/inbox/receive", content=raw, headers={**H, "X-Envelope-To": "anna@docs.example.com"})
    assert r.status_code == 200, r.text


def test_3_a_mailbox_passes_over_a_mail_after_three_failed_runs(client, monkeypatch):
    from app import db, mail
    from app import models as m
    with db.SessionLocal() as s:
        b = m.Mailbox(name="Box", host="imap.example.org", folder="INBOX", last_uid=0)
        s.add(b)
        s.commit()

        class Ctx:
            session, actor = s, "system"
        errors = [mail._give_up(Ctx, b, 7, 1, RuntimeError("broken")) for _ in range(3)]
        assert "attempt 1 of 3" in errors[0] and "attempt 2 of 3" in errors[1] and "passed over after 3 attempts" in errors[2]
        assert b.last_uid == 7 and s.get(m.Setting, mail._attempts_key(b)).value == {}
        mail._give_up(Ctx, b, 9, 1, RuntimeError("broken"))
        b.last_uid = 9
        mail._forget_attempts(s, b)
        assert s.get(m.Setting, mail._attempts_key(b)).value == {}


# --- 4: every op of the sandbox is served, msg_parts through HTTP -----------------------------------------------------

def test_4_the_sandbox_serves_every_op_its_dispatcher_knows():
    import inspect
    import re

    from app import sandbox_server
    known = set(re.findall(r'op == "(\w+)"', inspect.getsource(sandbox_server.work)))
    assert known == set(sandbox_server.OPS), known ^ set(sandbox_server.OPS)
    called = set(re.findall(r'_call\("(\w+)"', inspect.getsource(__import__("app.sandbox", fromlist=["x"]))))
    assert called <= set(sandbox_server.OPS), called - set(sandbox_server.OPS)


def test_4_a_forwarded_outlook_item_is_taken_apart_through_the_sandbox(client, monkeypatch):
    from email.message import EmailMessage

    from app import mailparts
    from msgfile import outlook
    stop = _sandbox(monkeypatch)
    try:
        outer = EmailMessage()
        outer["From"], outer["To"], outer["Subject"] = "anna@example.org", "anna@docs.example.com", "WG"
        outer.set_content("x")
        outer.add_attachment(outlook("Rechnung", "S", "s@example.org", body="b", attachments=[("r.pdf", b"%PDF-1.4 inner")]),
                             maintype="application", subtype="vnd.ms-outlook", filename="Rechnung.msg")
        raw = outer.as_bytes()
        d = mailparts.split(mailparts.parse(raw)[0], raw, "WG", keep=False)
    finally:
        stop()
    assert d.groups[0].original and [(f.name, f.data) for f in d.groups[0].attachments] == [("r.pdf", b"%PDF-1.4 inner")]


# --- 5: PDF passwords through the sandbox -----------------------------------------------------------------------------

UMLAUT = "Geheim-ä-2025€密"


def test_5_a_password_with_umlauts_opens_the_pdf_through_the_sandbox(client, monkeypatch):
    from test_core import API, upload
    from test_pdflock import locked_pdf
    stop = _sandbox(monkeypatch)
    try:
        d = upload(client, "lohn.pdf", locked_pdf(user=UMLAUT))
        r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": UMLAUT})
    finally:
        stop()
    assert r.status_code == 200, r.text
    assert "Entgeltabrechnung" in r.json()["text"]


def test_5_a_sandbox_that_does_not_answer_counts_no_attempt_and_logs_nothing_of_the_password(client, monkeypatch, caplog):
    import logging

    from app import db, pdflock, sandbox
    from app import models as m
    from test_core import API, upload
    from test_pdflock import locked_pdf
    from test_sandbox import _free_port
    d = upload(client, "lohn.pdf", locked_pdf(user=UMLAUT))
    monkeypatch.setenv("DOCS_SANDBOX_URL", f"http://127.0.0.1:{_free_port()}")  # nobody listens there
    monkeypatch.setenv("DOCS_SANDBOX_TOKEN", "t0k3n-t0k3n-t0k3n")
    for _ in range(12):  # more than the throttle allows
        r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": UMLAUT})
        assert r.status_code == 503 and r.json()["code"] == "sandbox_unavailable", r.text
        assert "ä" not in r.text and "Connect" not in r.text
    monkeypatch.delenv("DOCS_SANDBOX_URL")
    assert client.post(f"{API}/documents/{d['id']}/unlock", json={"password": UMLAUT}).status_code == 200
    # remembered passwords: a sandbox error on one does not stop the next
    d2 = upload(client, "lohn2.pdf", locked_pdf("Zweite Abrechnung Netto 1.000,00 EUR", user="zweites-passwort"))
    calls = []

    def unlock(data, password):
        calls.append(password)
        if len(calls) == 1:
            raise sandbox.SandboxDown("the sandbox did not answer")
        return real(data, password)
    real = sandbox.unlock_pdf
    monkeypatch.setattr(sandbox, "unlock_pdf", unlock)
    with db.SessionLocal() as s:
        doc = s.get(m.Document, d2["id"])
        for i, pw in enumerate(("zweites-passwort", "owner-zweites-passwort")):  # both open it (user and owner password)
            s.add(m.PdfPassword(space_id=doc.space_id, label=f"p{i}", secret_enc=pdflock._encrypt(pw), created_by="test", opened_count=0))
        s.flush()
        with caplog.at_level(logging.INFO, logger="docs.pdflock"):
            assert pdflock.try_known(s, doc, "system") is True
        s.commit()
    assert len(calls) == 2 and "did not answer" in caplog.text and "passwort" not in caplog.text


# --- 6: an Outlook item's attachments cannot be larger than the item ---------------------------------------------------

def test_6_attachments_on_one_sector_chain_are_taken_once():
    import struct

    from app import cfb, mailtext
    from msgfile import outlook
    n, big = 60, 200_000
    item = bytearray(outlook("S", "N", "n@example.org", body="b",
                             attachments=[("big.bin", b"A" * big)] + [(f"a{i}.bin", bytes([i]) * 5000) for i in range(n - 1)]))
    f = cfb.CompoundFile(bytes(item))
    first_dir = struct.unpack_from("<I", item, 0x30)[0]
    target = f.entries[f.paths["__attach_version1.0_#00000000/__substg1.0_37010102"]]
    for k in range(1, n):  # every other attachment names the big one's chain, each with another size
        i = f.paths[f"__attach_version1.0_#{k:08X}/__substg1.0_37010102"]
        struct.pack_into("<IQ", item, (first_dir + 1) * 512 + i * 128 + 116, target["start"], big - k)
    out = mailtext.msg_parts(bytes(item), 50 << 20)
    assert len(out["attachments"]) == 1 and len(out["dropped"]) == n - 1
    assert sum(len(a["data"]) * 3 // 4 for a in out["attachments"]) <= len(item)


def test_6_attachments_together_get_at_most_the_size_of_the_item():
    import struct

    from app import cfb, mailtext
    from msgfile import outlook
    n, big = 40, 200_000
    item = bytearray(outlook("S", "N", "n@example.org", body="b",
                             attachments=[("big.bin", b"A" * big)] + [(f"a{i}.bin", bytes([i]) * 5000) for i in range(n - 1)]))
    f = cfb.CompoundFile(bytes(item))
    first_dir = struct.unpack_from("<I", item, 0x30)[0]
    target = f.entries[f.paths["__attach_version1.0_#00000000/__substg1.0_37010102"]]
    for k in range(1, n):  # each starts one sector further into the big one's chain: other starts, the same data
        i = f.paths[f"__attach_version1.0_#{k:08X}/__substg1.0_37010102"]
        struct.pack_into("<IQ", item, (first_dir + 1) * 512 + i * 128 + 116, target["start"] + k, big - 512 * k)
    out = mailtext.msg_parts(bytes(item), 50 << 20)
    assert sum(len(a["data"]) * 3 // 4 for a in out["attachments"]) <= len(item)
    assert any("larger than the message itself" in x for x in out["dropped"])
    item = outlook("S", "N", "n@example.org", body="b", attachments=[(f"a{i}.bin", bytes([i]) * 20_000) for i in range(5)])
    out = mailtext.msg_parts(item, 50 << 20)
    assert len(out["attachments"]) == 5 and not out["dropped"]
    big = outlook("S", "N", "n@example.org", body="b", attachments=[("x.bin", b"x" * 20_000)] * 3)
    assert len(mailtext.msg_parts(big, 50 << 20)["attachments"]) == 3  # honest copies have their own sectors


# --- 7: e-invoice amounts that are no numbers -------------------------------------------------------------------------

UBL_AMOUNTS = '''<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2">
<cbc:ID>R-1</cbc:ID><cbc:IssueDate>2026-12-01</cbc:IssueDate><cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
<cac:AccountingSupplierParty><cac:Party><cac:PartyName><cbc:Name>S</cbc:Name></cac:PartyName></cac:Party></cac:AccountingSupplierParty>
<cac:TaxTotal><cbc:TaxAmount>%s</cbc:TaxAmount></cac:TaxTotal>
<cac:LegalMonetaryTotal><cbc:TaxExclusiveAmount>%s</cbc:TaxExclusiveAmount><cbc:TaxInclusiveAmount>%s</cbc:TaxInclusiveAmount><cbc:PayableAmount>%s</cbc:PayableAmount></cac:LegalMonetaryTotal>
</Invoice>'''


def test_7_amounts_that_are_no_numbers_are_left_out_with_a_warning():
    import json

    from app import einvoice
    ok = einvoice.read((UBL_AMOUNTS % ("19", "100", "119", "119")).encode(), "a.xml")
    assert ok["result"]["totals"] == {"net": 100.0, "tax": 19.0, "gross": 119.0, "due": 119.0} and ok["warning_codes"] == []
    assert ok["result"]["confidence"] == 1.0 and "bad_amounts" not in ok["result"]
    assert einvoice.read((UBL_AMOUNTS % ("+19.", "100.00", ".5", "-1")).encode())["result"]["totals"]["gross"] == 0.5
    for vals in (("nan", "nan", "nan", "nan"), ("0", "1e400", "inf", "Infinity"), ("1_9", "1_00", "１１９", "1,190.00"), ("19", "100", "1" * 400, "119")):
        r = einvoice.read((UBL_AMOUNTS % vals).encode(), "a.xml")
        assert "bad_amount" in r["warning_codes"] and r["result"]["confidence"] == 0.5, vals
        assert r["result"]["bad_amounts"] and json.dumps(r, allow_nan=False)  # strict JSON: the sandbox can answer it
    assert "no_gross" in einvoice.read((UBL_AMOUNTS % (("nan",) * 4)).encode())["warning_codes"]
    de = einvoice.check(einvoice.read((UBL_AMOUNTS % ("nan", "1", "1", "1")).encode())["result"], "de")[0]
    assert "keine Zahl" in de[0]


# --- 8: no DTD in any encoding ------------------------------------------------------------------------------------------

def _dtd_xml(root: str, encoding: str) -> bytes:
    text = (f'<?xml version="1.0" encoding="{encoding.upper()[:6]}"?><!DOCTYPE x [<!ENTITY a "{"A" * 1000}">'
            f'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>{root.replace("&b;", "&b;&b;&b;")}')
    bom = {"utf-16": b"\xff\xfe", "utf-16-le": b"", "utf-16-be": b"", "utf-8": b""}[encoding]
    return bom + text.encode("utf-16-le" if encoding == "utf-16" else encoding)


def test_8_a_dtd_is_refused_in_utf16_with_and_without_a_byte_order_mark():
    import io
    import zipfile

    import pytest

    from app import bankfiles, einvoice, officetext, safexml
    invoice = ('<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"><ID xmlns="urn:oasis:names:specification:'
               'ubl:schema:xsd:CommonBasicComponents-2">&b;</ID></Invoice>')
    for enc in ("utf-16", "utf-16-le", "utf-16-be", "utf-8"):
        with pytest.raises(einvoice.EInvoiceError, match="DTD"):
            einvoice.read(_dtd_xml(invoice, enc), "a.xml")
        with pytest.raises(officetext.Unsafe, match="DTD"):
            officetext.parse(_dtd_xml("<r>&b;</r>", enc))
        with pytest.raises(ValueError, match="DOCTYPE"):
            bankfiles._xml(_dtd_xml('<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08">&b;</Document>', enc))
    # UTF-32 and EBCDIC are not read at all; a comment that mentions a DOCTYPE is no DTD
    with pytest.raises(Exception):
        safexml.parse(_dtd_xml("<r/>", "utf-8").decode().replace("UTF-8", "UTF-32").encode("utf-32"))
    assert safexml.parse(b"<r><!-- <!DOCTYPE x> --><a>1</a></r>").find("a").text == "1"
    assert safexml.parse('<?xml version="1.0" encoding="UTF-16"?><r>ü</r>'.encode("utf-16")).text == "ü"
    with pytest.raises(safexml.Refused, match="elements"):
        safexml.parse(b"<r>" + b"<a/>" * 101 + b"</r>", max_elements=100)
    # an Office part in UTF-16 with a DTD: not read, a note instead
    sheet = _dtd_xml('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c t="inlineStr">'
                     '<is><t>&b;</t></is></c></row></sheetData></worksheet>', "utf-16")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://'
                   'schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="a" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", sheet)
    from app import reading
    r = reading.read(buf.getvalue(), "a.xlsx", "")
    assert r["text"] == "" and "DTD" in r["notes"][0]


# --- 2: tiny files that asked for gigabytes ----------------------------------------------------------------------------

def test_2a_a_huge_page_is_rendered_within_the_pixel_budget():
    import resource

    from app import pages, reading
    from conftest import pdf_with_text
    pdf = pdf_with_text("Rechnung 1").replace(b"/MediaBox [0 0 612 792]", b"/MediaBox [0 0 14400 14400]")
    assert len(pdf) < 1000

    def render():
        vm = next(int(x.split()[1]) * 1024 for x in open("/proc/self/status") if x.startswith("VmSize:"))
        resource.setrlimit(resource.RLIMIT_AS, (vm + (1 << 30), vm + (1 << 30)))  # 1 GB more: the old bitmap needed 5.4 GB
        img = reading._pdf_render(pdf, 0, scale=3.0)
        assert img.width * img.height <= reading.MAX_PIXELS
        pages.read_codes(pdf, "application/pdf", 1, 3.0)
        assert reading.thumbnail(pdf, "application/pdf") and reading.page_webp(pdf, "application/pdf", 1, 2400)
        reading.page_prints(pdf, "application/pdf")
    _within(30, render)


def _cfb_bomb(fat_refs: int, n_fat: int) -> bytes:
    """A compound file whose DIFAT names sector 0 as a FAT sector `fat_refs` times (n_fat: what the header claims)."""
    import struct

    from app import cfb
    hdr = bytearray(4096)
    hdr[:8] = cfb.SIGNATURE
    struct.pack_into("<HHHHH", hdr, 0x18, 0x3E, 4, 0xFFFE, 12, 6)
    per, n_difat = 1023, -(-fat_refs // 1023)
    struct.pack_into("<IIIIIIII", hdr, 0x2C, n_fat, 0, 0, 4096, cfb.ENDOFCHAIN, 0, 0, n_difat)
    struct.pack_into("<109I", hdr, 0x4C, *([cfb.FREESECT] * 109))
    out = bytes(hdr)
    for i in range(n_difat):
        out += struct.pack(f"<{per + 1}I", *([0] * per), i + 1 if i + 1 < n_difat else cfb.ENDOFCHAIN)
    return out


def test_2b_a_compound_file_cannot_make_its_fat_larger_than_itself():
    import pytest

    from app import cfb, reading
    for n_fat in (0, 10 ** 6, 40):  # no limit, more than the file holds, a sector named twice
        with pytest.raises(ValueError):
            cfb.CompoundFile(_cfb_bomb(6000, n_fat))
    t = time.perf_counter()
    r = reading.read(_cfb_bomb(128 * 1023, 0), "x.msg", "application/vnd.ms-outlook")
    assert time.perf_counter() - t < 1 and "cannot be read" in r["notes"][0]


def test_2c_office_files_are_read_within_their_budget():
    import io
    import zipfile

    from app import officetext, reading
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", f"<w:document {w}>" + "<w:p/>" * 2_000_000 + "</w:document>")
    r = reading.read(buf.getvalue(), "a.docx", "")
    assert r["text"] == "" and "elements" in r["notes"][0]
    s = ('xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
         'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:  # 2,000 sheets on one part of 300,000 rows
        z.writestr("xl/workbook.xml", f"<workbook {s}><sheets>" + "".join(f'<sheet name="s{i}" r:id="rId1"/>' for i in range(2000))
                   + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {s}><sheetData>" + "<row/>" * 300_000
                   + '<row><c t="inlineStr"><is><t>Ende</t></is></c></row></sheetData></worksheet>')
    t = time.perf_counter()
    r = reading.read(buf.getvalue(), "a.xlsx", "")
    assert time.perf_counter() - t < 3 and r["text"] == "# s0\nEnde" and f"first {officetext.MAX_SHEETS} sheets" in r["notes"][0]


def test_2d_html_mail_bodies_are_turned_into_text_in_linear_time():
    from app import mailtext
    t = time.perf_counter()
    assert mailtext.html_to_text("<td>" * 160_000) == ""
    assert mailtext.html_to_text("<table><tr><td>a</td><td>b</td></tr>\n<tr> <td> c </td></tr></table>") == "a\tb\n\nc"  # as before
    assert time.perf_counter() - t < 1


# --- 2: without a sandbox, files are read in a child process with limits ------------------------------------------------

def _limited(monkeypatch, method: str = "forkserver", **env: str) -> None:
    from app import sandbox, sandbox_server
    monkeypatch.setattr(sandbox, "_costly", {})
    monkeypatch.delenv("DOCS_SANDBOX_URL", raising=False)
    monkeypatch.setenv("DOCS_READ_LIMITS", "1")
    monkeypatch.setattr(sandbox_server, "START_METHOD", method)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def test_2_without_a_sandbox_documents_are_read_in_a_limited_child(client, monkeypatch):
    from app import reading, sandbox, sandbox_server
    from conftest import pdf_with_text
    from test_core import API, upload
    _limited(monkeypatch)
    assert sandbox.limited() and not sandbox.direct()
    seen = []
    real = sandbox_server.run_isolated
    monkeypatch.setattr(sandbox_server, "run_isolated", lambda op, *a, **k: seen.append(op) or real(op, *a, **k))
    d = upload(client, "brief.pdf", pdf_with_text("Stadtwerke Rechnung 4711\nGesamtbetrag 88,20 EUR"))
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert "Rechnung 4711" in full["text"] and {"read", "codes", "thumbnail"} <= set(seen)
    assert client.get(f"{API}/documents/{d['id']}/page/1").status_code == 200 and "page" in seen
    # an image: the child asks Docs for text recognition, with the engine and readers chosen here (not seen by the
    # fork server's child), and the time that takes does not count against the time limit
    import io

    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(buf, format="PNG")
    monkeypatch.setattr(reading, "engine", lambda: "tesseract")
    monkeypatch.setattr(reading, "recognize_tesseract", lambda image, langs=None: time.sleep(2) or "Erkannt im Docs-Prozess")
    monkeypatch.setenv("DOCS_SANDBOX_TIMEOUT_S", "1")
    r = sandbox.read(buf.getvalue(), "scan.png", "image/png")
    assert r["text"] == "Erkannt im Docs-Prozess" and r["source"] == "ocr", r


def test_2_a_reader_that_reaches_a_limit_ends_alone_and_the_file_gets_a_note(monkeypatch):
    from app import reading, sandbox
    # 512 MB on top of the address space the forked child starts with (conftest._limits_on_top)
    _limited(monkeypatch, "fork", DOCS_SANDBOX_MEM_MB=str(512), DOCS_SANDBOX_TIMEOUT_S="2", DOCS_SANDBOX_CPU_S="1")
    monkeypatch.setattr(reading, "read", lambda *a, **k: bytearray(4 << 30))
    r = sandbox.read(b"x1", "big.txt", "text/plain")
    assert r["text"] == "" and "memory limit" in r["notes"][0] and "within the reader's limits" in r["notes"][0]
    monkeypatch.setattr(reading, "read", lambda *a, **k: time.sleep(30))
    t = time.perf_counter()
    r = sandbox.read(b"x2", "slow.txt", "text/plain")
    assert time.perf_counter() - t < 10 and "time limit" in r["notes"][0]

    def spin(*a, **k):
        while True:
            pass
    monkeypatch.setattr(reading, "read", spin)
    monkeypatch.setenv("DOCS_SANDBOX_TIMEOUT_S", "20")
    r = sandbox.read(b"x3", "spin.txt", "text/plain")
    assert "signal" in r["notes"][0]  # SIGXCPU after one second of CPU time


def _tiny_tiling_pdf() -> bytes:
    """One page filled with a tiling pattern whose cells are a thousandth of a point apart: PDFium renders it until a
    limit stops it (PDF corpus run 2026-12-15)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Resources << /Pattern << /T 4 0 R >> >> /Contents 5 0 R >>"]
    cell, paint = b"0 0 4 4 re f", b"/Pattern cs /T scn 0 0 300 300 re f"
    body = [b"%PDF-1.7\n"]
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(sum(map(len, body)))
        body.append(f"{i} 0 obj\n{o}\nendobj\n".encode())
    offsets.append(sum(map(len, body)))
    body.append(b"4 0 obj\n<< /PatternType 1 /PaintType 1 /TilingType 1 /BBox [0 0 4 4] /XStep 0.001 /YStep 0.001 /Resources << >> "
                b"/Length %d >>\nstream\n%s\nendstream\nendobj\n" % (len(cell), cell))
    offsets.append(sum(map(len, body)))
    body.append(b"5 0 obj\n<< /Length %d >>\nstream\n%s\nendstream\nendobj\n" % (len(paint), paint))
    xref = sum(map(len, body))
    body.append(b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets))
    body.append(b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % xref)
    return b"".join(body)


def test_2_a_file_that_took_a_reader_to_its_limit_is_not_rendered_again(monkeypatch):
    """A file of under 1 KB kept every page step busy until the CPU limit: on upload (preview, reading, QR codes) and on
    every page view after. Once a step reached a limit, the further page steps of the same bytes are refused at once."""
    from app import sandbox, sandbox_server
    _limited(monkeypatch, "fork", DOCS_SANDBOX_TIMEOUT_S="20", DOCS_SANDBOX_CPU_S="1")
    runs = []
    real = sandbox_server.run_isolated
    monkeypatch.setattr(sandbox_server, "run_isolated", lambda op, *a, **k: runs.append(op) or real(op, *a, **k))
    pdf = _tiny_tiling_pdf()
    t = time.perf_counter()
    assert sandbox.thumbnail(pdf, "application/pdf") is None  # stopped by the CPU limit (SIGXCPU)
    r = sandbox.read(pdf, "muster.pdf", "application/pdf")
    assert r["text"] == "" and "not tried again" in r["notes"][0] and "signal" in r["notes"][0]
    with pytest.raises(ValueError, match="not tried again"):
        sandbox.page(pdf, "application/pdf", 1, 800)
    with pytest.raises(ValueError, match="not tried again"):
        sandbox.codes(pdf, "application/pdf", 1)
    assert runs == ["thumbnail"] and time.perf_counter() - t < 15
    assert sandbox.codes(pdf, "application/pdf", 0)["count"] == 1  # the page count alone renders nothing
    # what does not render pages still runs: copying a page (pypdf)
    assert sandbox.assemble([(pdf, "application/pdf")], [[(0, 0, 0)]])[0].startswith(b"%PDF")
    # another file is read as before
    from conftest import pdf_with_text
    assert "Brief" in sandbox.read(pdf_with_text("Brief"), "brief.pdf", "application/pdf")["text"]
    # forgotten after a day
    for key, (since, reason) in list(sandbox._costly.items()):
        sandbox._costly[key] = (since - sandbox._COSTLY_TTL_S - 1, reason)
    runs.clear()
    assert sandbox.thumbnail(pdf, "application/pdf") is None and runs == ["thumbnail"]


def test_2_a_forked_reader_starts_with_a_free_pdfium_lock(monkeypatch):
    from app import reading, sandbox
    from conftest import pdf_with_text
    _limited(monkeypatch, "fork", DOCS_SANDBOX_TIMEOUT_S="10")
    with reading._PDFIUM:  # another thread renders in Docs right now
        assert sandbox.thumbnail(pdf_with_text("Brief"), "application/pdf")


def test_2_off_and_on_windows_files_are_read_in_the_process(monkeypatch):
    from app import sandbox
    monkeypatch.delenv("DOCS_SANDBOX_URL", raising=False)
    monkeypatch.setenv("DOCS_READ_LIMITS", "0")
    assert sandbox.direct()
    monkeypatch.setenv("DOCS_READ_LIMITS", "1")
    monkeypatch.setattr(sandbox.os, "name", "nt")
    assert sandbox.direct()


# --- 1: what the ReDoS sweep over every pattern in backend/app found -------------------------------------------------

def _mail_markers(body: str) -> None:
    from app import inbox
    assert inbox.markers("Fwd", body + "\nHallo @anna #steuer")["tags"] in ([], ["steuer"])


def _place_and_label(text: str) -> None:
    from app import dates
    dates._LETTER.search(text)
    dates._PLACE.match(text)


def test_1_sweep_mail_quote_lines_labels_and_long_texts_stay_linear():
    for body in ("-" * KB100, "am " + "schrieb " * (KB100 // 8), "on " + "x wrote" * (KB100 // 7)):
        assert _within(5, _mail_markers, body) < 1.0
    for text in ("date" + "\xa0" * KB100 + "!", "Berlin," + "\r\n" * (KB100 // 2) + "!"):
        assert _within(5, _place_and_label, text) < 1.0
    assert _within(10, _all_rules, "x 1" + " " * 500_000) < 2.0  # the whole kept text: due dates look at 200,000


def test_1_sweep_typed_addresses_and_values_are_checked_by_length_first():
    import pytest

    from app import fields, inbox
    from app.commands import CommandError
    t = time.perf_counter()
    assert inbox._clean_allowed(["a@" + "a." * 50_000 + " x", "anna@example.org"]) == ["anna@example.org"]
    with pytest.raises(CommandError):
        inbox._clean_own(["a@" + "a." * 50_000 + "!"])
    assert fields._today_plus("today" + " " * 50_000 + "!") is None
    assert time.perf_counter() - t < 1


def _letter_rules(text: str) -> None:
    from app import objects, reply
    objects.read_period(text)
    objects.read_odometer(text)
    for rx in reply._REFS.values():
        rx.search(text)
    reply._DEADLINE.search(text)
    reply._DATE.findall(text[:4000])
    reply._SEP.split(text)


def test_1_sweep_object_and_reply_rules_stay_linear():
    from app import m365, objects, officetext, reply
    for text in ("from" + "\t" * KB100 + "!", "veranlagungsjahr" + "\xa0" * KB100, "km" + " " * KB100, "aktenzeichen" + "\t" * KB100 + "!",
                 "fattura" + "\n" * KB100, "ab" * (KB100 // 2), "x " + " \n" * (KB100 // 2) + "-"):
        assert _within(5, _letter_rules, text) < 1.0
    assert _within(5, m365._TRACE.sub, "", "x 1" + "\r\n" * (KB100 // 2) + "!") < 1.0
    assert officetext._slide_number("ppt/slides/slide" + "1" * 60_000 + ".xml") == 0
    # the same readings as before
    assert reply._SEP.split("Muster GmbH · Hauptstr. 5 - 10115 Berlin;Tel -1") == ["Muster GmbH", "Hauptstr. 5", "10115 Berlin", "Tel -1"]
    assert reply._REFS["file_reference"].search("Aktenzeichen:   AZ-2025/17 bitte").group(1).startswith("AZ-2025/17")
    assert objects.read_odometer("km - Stand  123.456") == 123456 and objects.read_period("Zeitraum:  vom 01.01.2025 – 31.12.2025")
