"""Review 6c (pages, custom fields, search, updates) and the overlapping findings 6a #2 and 6b #9: regressions for its
findings (numbers as in the review). Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import json

import pytest

from conftest import pdf_with_text
from test_erp_link import erp  # noqa: F401  (fixture)
from test_incomplete import BUNDLE, bundle_pdf, rescan
from test_pages import _merge, labelled, scan_pdf, upload

API = "/api/v1"


def _run(name: str, payload: dict, via: str = "mcp", user: str | None = None):
    """A command as an agent ("mcp") or a person ("ui") of the first administrator (or `user`)."""
    from app import auth, db
    from app.commands import Context, run
    with db.SessionLocal() as s:
        u = auth.first_admin(s) if user is None else s.query(auth.User).filter_by(login=user).one()
        uid = u.id if u is not None else None
        return run(Context(s, "agent for me" if via == "mcp" else "me", via, uid), name, payload)


# --- 1: a dry run never changes anything; the agent's proposal gate holds ----------------------------------------------

def test_1_merge_undo_with_dry_run_changes_nothing_and_an_agent_proposes(client):
    client.get(f"{API}/me")
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    merged = _merge(client, [a["id"], b["id"]], trash_sources=True).json()
    out = _run("document.merge", {"undo": merged["id"], "dry_run": True})  # an agent: a preview, nothing else
    assert out.state == "undo_preview" and set(out.restored) == {a["id"], b["id"]}
    assert client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    assert client.get(f"{API}/documents/{a['id']}").json()["deleted_at"] is not None
    pre = _merge(client, [], undo=merged["id"], dry_run=True).json()  # a person: the same preview
    assert pre["state"] == "undo_preview" and client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    prop = _run("document.merge", {"undo": merged["id"]})  # a real undo by an agent: a proposal
    assert prop.status == "open" and client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    acts = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": merged["id"]}).json()["items"]]
    assert "trash" not in acts


def test_1_incomplete_undo_with_dry_run_changes_nothing(client):
    full = upload(client, "komplett.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "teil.pdf", rescan([1, 2, 4, 5]))
    client.patch(f"{API}/documents/{part['id']}", json={"note": "Original im Ordner"})
    done = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}).json()
    assert done["status"] == "done"
    for via in ("ui", "mcp"):
        out = _run("document.incomplete_accept", {"id": part["id"], "other_id": full["id"], "undo": True, "dry_run": True}, via=via)
        assert out.status == "undo_preview" and "note" in {c.key for c in out.carry}
        assert client.get(f"{API}/documents/{part['id']}").json()["deleted_at"] is not None
        assert client.get(f"{API}/documents/{full['id']}").json()["note"] == "Original im Ordner"


# --- 9: empty ids answer 400 ---------------------------------------------------------------------------------------------

def test_9_agent_merge_and_send_mail_without_ids(client):
    from app.commands import CommandError
    client.get(f"{API}/me")
    for name, payload in (("document.merge", {"ids": [], "trash_sources": True}), ("document.merge", {"ids": [""], "trash_sources": True})):
        with pytest.raises(CommandError) as e:
            _run(name, payload)
        assert e.value.status == 400
    assert _merge(client, [""]).status_code == 400


# --- 2: a long text without spaces (Chinese, Japanese) never stops the full text, an upload or the start -------------------

def _cjk(n: int) -> str:
    import random
    rnd = random.Random(1)
    return "。".join("".join(chr(rnd.randint(0x4E00, 0x9FA5)) for _ in range(12)) for _ in range(n // 13))


def _pg() -> bool:
    from app import db
    return db.engine.dialect.name == "postgresql"


def test_2_the_indexed_body_stays_below_the_tsvector_limit():
    from app import search
    body = search.pg_body(_cjk(450_000))
    words = {w.lower() for w in body.split()}
    assert sum(len(w.encode()) for w in words) <= search.PG_LEXEME_BYTES and len(body) > 100_000
    plain = "Rechnung Nummer 4711 " * 1000
    assert search.pg_body(plain) == search.fold(plain)  # ordinary text: as before


def test_2_long_cjk_text_set_text_backfill_and_start(client, monkeypatch):
    from sqlalchemy import text
    from app import db, search
    a = upload(client, "a.pdf", pdf_with_text("Rechnung 4711"))
    b = upload(client, "b.pdf", pdf_with_text("Vertrag 0815"))
    body = "Anfangswort " + _cjk(450_000)
    r = client.put(f"{API}/documents/{a['id']}/text", json={"text": body})
    assert r.status_code == 200, r.text[:300]
    ids = [d["id"] for d in client.get(f"{API}/documents", params={"q": "Anfangswort"}).json()["items"]]
    assert ids == [a["id"]]
    if not _pg():
        return
    # an installation updated from before step 5: both documents wait for the backfill, one with the long text
    with db.SessionLocal() as s:
        s.execute(text("UPDATE document SET search_vector = NULL"))
        s.commit()
    search.backfill_for(30.0)
    with db.SessionLocal() as s:
        assert s.execute(text("SELECT count(*) FROM document WHERE search_vector IS NULL")).scalar() == 0
    assert [d["id"] for d in client.get(f"{API}/documents", params={"q": "0815"}).json()["items"]] == [b["id"]]
    # PostgreSQL refuses a vector after all (a limit not foreseen): that document gets its title, the others their text
    monkeypatch.setattr(search, "pg_body", lambda t: search.fold(t[:search.MAX_PG_BODY]) if "Anfangswort" in t else search.fold(t))
    with db.SessionLocal() as s:
        s.execute(text("UPDATE document SET search_vector = NULL"))
        s.commit()
    search.backfill_for(30.0)
    with db.SessionLocal() as s:
        assert s.execute(text("SELECT count(*) FROM document WHERE search_vector IS NULL")).scalar() == 0
    assert [d["id"] for d in client.get(f"{API}/documents", params={"q": "0815"}).json()["items"]] == [b["id"]]
    assert client.put(f"{API}/documents/{a['id']}/text", json={"text": body + " Nachtrag"}).status_code == 200


def test_2_start_survives_a_failing_backfill(client, monkeypatch):
    from app import db, search

    def broken(session, chunk=500):
        raise RuntimeError("index refused")
    monkeypatch.setattr(search, "backfill", broken)
    db.init(db.engine.url.render_as_string(hide_password=False))  # logs and starts
    monkeypatch.setattr(search, "backfill_for", lambda seconds: (_ for _ in ()).throw(RuntimeError("x")))
    db.init(db.engine.url.render_as_string(hide_password=False))


def test_12_backfill_never_overwrites_a_newer_entry(client):
    from sqlalchemy import text
    from app import db, search
    a = upload(client, "a.pdf", pdf_with_text("Altwort"))
    with db.SessionLocal() as s:
        from app import models as m
        d = s.get(m.Document, a["id"])
        stale = [(d.id, d.title, "Altwort")]
        client.put(f"{API}/documents/{a['id']}/text", json={"text": "Neuwort"})  # an edit commits meanwhile
        search.index_rows(s, stale, only_missing=True)
        s.commit()
    assert [x["id"] for x in client.get(f"{API}/documents", params={"q": "Neuwort"}).json()["items"]] == [a["id"]]
    assert client.get(f"{API}/documents", params={"q": "Altwort"}).json()["items"] == []
    del text


def test_12_page_backfill_keeps_a_rotation_made_meanwhile(client, monkeypatch):
    from sqlalchemy import delete, update
    from app import db, incomplete, sandbox
    from app import models as m
    d = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    with db.SessionLocal() as s:
        s.execute(delete(incomplete.PagePrint))
        s.execute(update(m.Document).values(page_state=None))
        s.commit()
    real = sandbox.page_prints

    def slow(data, ctype):  # a person turns page 2 while the pages are rendered
        assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 90}}).status_code == 200
        return real(data, ctype)
    monkeypatch.setattr(sandbox, "page_prints", slow)
    with db.SessionLocal() as s:
        assert incomplete.backfill(s) >= 1
    got = client.get(f"{API}/documents/{d['id']}").json()
    assert got["rotation"] == {"2": 90}
    with db.SessionLocal() as s:
        assert s.get(m.Document, d["id"]).page_state["prints"]["starts"][0] == 0


# --- 3: a number in a letter's text never burns the number range ----------------------------------------------------------

def _next(client) -> int:
    return client.get(f"{API}/paper").json()["next_asn"]


def test_3_a_number_far_beyond_or_unlike_a_label_is_only_suggested(client):
    assert _next(client) == 1
    avis = upload(client, "avis.pdf", pdf_with_text("Lieferavis\nASN: 202512345\nIhre Sendung ist unterwegs"))
    assert avis["asn"] is None and _next(client) == 1
    sug = avis["suggestions"]["asn"]
    assert (sug["value"], sug["check"], sug["conflict"], sug["source"]) == (202512345, "check", "asn_unlikely", "text")
    short = upload(client, "kurz.pdf", pdf_with_text("Bitte ASN 42 angeben"))  # not as the range prints it (ASN 00042)
    assert short["asn"] is None and short["suggestions"]["asn"]["value"] == 42 and _next(client) == 1
    # "apply all" leaves a number to check alone; asked for by its key, a person takes it (and the range follows)
    client.post(f"{API}/documents/{avis['id']}/apply-suggestions", json={"keys": []})
    assert client.get(f"{API}/documents/{avis['id']}").json()["asn"] is None
    got = client.post(f"{API}/documents/{avis['id']}/apply-suggestions", json={"keys": ["asn"]}).json()
    assert got["asn"] == 202512345 and _next(client) == 202512346
    # cleared again: no label beyond was printed, so the next number moves back
    client.patch(f"{API}/documents/{avis['id']}", json={"clear": ["asn"]})
    assert _next(client) == 1
    ok = upload(client, "label.pdf", pdf_with_text("ASN 00003\nZulassungsbescheinigung"))
    assert ok["asn"] == 3 and _next(client) == 4  # a label in the window is filed (labels are printed ahead)


def test_3_a_printed_label_is_never_handed_out_again(client):
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    assert client.get(f"{API}/paper/labels.pdf", params={"count": 5}).status_code == 200  # labels 1 to 5 printed
    assert client.post(f"{API}/documents/{a['id']}/asn", json={"asn": 9}).json()["asn"] == 9
    assert _next(client) == 10
    client.patch(f"{API}/documents/{a['id']}", json={"clear": ["asn"]})
    assert _next(client) == 6  # back, but not onto a printed label
    rng = next(x for x in client.get(f"{API}/paper/ranges").json()["items"] if x["default"])
    body = {k: rng[k] for k in ("id", "name", "prefix", "separator", "digits")}
    r = client.post(f"{API}/paper/ranges", json={**body, "next_number": 3})
    assert r.status_code == 409 and r.json()["code"] == "number_used" and r.json()["next_number"] == 6


def test_3_ranges_from_before_lower_only_by_a_person(client):
    from sqlalchemy import update
    from app import db
    from app import models as m
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    assert client.post(f"{API}/documents/{a['id']}/asn", json={"asn": 500}).status_code == 200
    with db.SessionLocal() as s:  # a range of an installation from before: its printed labels are not known
        s.execute(update(m.AsnRange).values(printed_to=None))
        s.commit()
    client.patch(f"{API}/documents/{a['id']}", json={"clear": ["asn"]})
    assert _next(client) == 501  # unknown whether labels were printed: it stays
    rng = next(x for x in client.get(f"{API}/paper/ranges").json()["items"] if x["default"])
    body = {k: rng[k] for k in ("id", "name", "prefix", "separator", "digits")}
    r = client.post(f"{API}/paper/ranges", json={**body, "next_number": 1})  # the person vouches: nothing printed beyond
    assert r.status_code == 200 and r.json()["next_number"] == 1


# --- 5 (6a #2): ASN conflicts name a title only to a reader who may read that document --------------------------------------

def test_5_asn_conflicts_and_notes_do_not_reveal_titles(client, people):
    from test_groups import login
    login(client, "anna")
    a = upload(client, "geheim.pdf", scan_pdf(1, "Geheim"))
    assert client.patch(f"{API}/documents/{a['id']}", json={"title": "Annas Kuendigung geheim", "asn": 77}).status_code == 200
    login(client, "bob")
    b = upload(client, "b.pdf", scan_pdf(1, "Bobs Brief"))
    for r in (client.post(f"{API}/documents/{b['id']}/asn", json={"asn": 77}), client.patch(f"{API}/documents/{b['id']}", json={"asn": 77})):
        assert r.status_code == 409 and "Annas" not in r.text and "another document" in r.text
    for data in (labelled(77, "Noch ein Brief von Bob"), pdf_with_text("ASN 00077\nNoch ein Brief")):
        c = upload(client, "c.pdf", data)
        hist = client.get(f"{API}/audit", params={"document_id": c["id"]}).json()["items"]
        notes = json.dumps([h["detail"].get("notes") for h in hist])
        assert "Annas" not in notes and "another document" in notes
    login(client, "anna")  # her own: she may read it
    a2 = upload(client, "a2.pdf", scan_pdf(1, "Annas zweiter Brief"))
    r = client.post(f"{API}/documents/{a2['id']}/asn", json={"asn": 77})
    assert r.status_code == 409 and "Annas Kuendigung geheim" in r.text


def test_5_an_apps_service_token_gets_no_title_of_a_persons_document(client, erp):  # noqa: F811
    from test_erp_link import APP_H, app_upload
    from test_groups import login
    login(client, "anna")
    a = upload(client, "geheim.pdf", scan_pdf(1, "Geheim"))
    client.patch(f"{API}/documents/{a['id']}", json={"title": "Annas Kuendigung geheim", "asn": 77})
    client.cookies.clear()
    d = app_upload(client, "ls.txt", b"Lieferschein 4711", ref="PD-1").json()
    r = client.patch(f"{API}/documents/{d['id']}", json={"asn": 77}, headers=APP_H)
    assert r.status_code == 409 and "Annas" not in r.text


# --- 7: a QR label of a range is checked within that range; every range's QR labels are read ------------------------------

def _labelled_in(prefix: str, sep: str, asn: int, words: str) -> bytes:
    import io
    from pypdf import PdfReader, PdfWriter
    from app import models as m
    from app import paper
    r = m.AsnRange(name="x", prefix=prefix, separator=sep, digits=5)
    label = PdfReader(io.BytesIO(paper.labels_pdf(paper.DEFAULTS, asn, 1, "avery-l4731", r=r))).pages[0]
    w = PdfWriter()
    page = w.add_page(PdfReader(io.BytesIO(pdf_with_text(words))).pages[0])
    page.mediabox = label.mediabox
    page.merge_page(label)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_7_qr_labels_of_ranges(client):
    rid = client.post(f"{API}/paper/ranges", json={"name": "Firma", "prefix": "F", "separator": "-", "digits": 5}).json()["id"]
    x = upload(client, "x.pdf", scan_pdf(1, "Firmenbrief"))
    assert client.post(f"{API}/documents/{x['id']}/asn", json={"asn": 42, "range_id": rid}).json()["asn_label"] == "F-00042"
    d = upload(client, "a.pdf", labelled(42, "Kaufvertrag Auto"))  # ASN 00042 of the default range is free
    assert (d["asn"], d["asn_label"]) == (42, "ASN 00042") and "asn" not in d["suggestions"]
    f = upload(client, "f.pdf", _labelled_in("F", "-", 12, "Firmenrechnung"))  # the QR code of another range's label
    assert (f["asn"], f["asn_label"]) == (12, "F-00012")
    g = upload(client, "g.pdf", _labelled_in("F", "-", 42, "Noch ein Firmenbrief"))  # taken within its range
    assert g["asn"] is None and g["suggestions"]["asn"]["conflict"] == "asn_taken" and g["suggestions"]["asn"]["label"] == "F-00042"


# --- 6: the title of a linked document only for a reader who may read it, on every route ---------------------------------

def test_6_link_title_on_routes_that_are_not_commands(client, people):
    from test_groups import login
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    for who in ("bob", "anna"):
        client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people[who], "access": "write"})
    assert client.post(f"{API}/fields", json={"name": "Bezug", "type": "document", "space_id": firm["id"]}).status_code == 200
    login(client, "anna")
    private = upload(client, "privat.pdf", scan_pdf(1, "Privat"))
    client.patch(f"{API}/documents/{private['id']}", json={"title": "Annas Kuendigung geheim"})
    r = client.post(f"{API}/documents/upload", files=[("files", ("firma.pdf", scan_pdf(1, "Firmenbrief"), "application/pdf"))],
                    data={"space_id": firm["id"]})
    shared = r.json()["added"][0]
    assert client.post(f"{API}/documents/{shared['id']}/fields", json={"values": {"Bezug": private["id"]}}).status_code == 200
    assert client.get(f"{API}/documents/{shared['id']}").json()["custom_fields"][0]["link_title"] == "Annas Kuendigung geheim"
    login(client, "bob")
    assert client.get(f"{API}/documents/{shared['id']}").json()["custom_fields"][0]["link_title"] is None
    r = client.post(f"{API}/documents/{shared['id']}/versions", files={"file": ("firma2.pdf", scan_pdf(1, "Firmenbrief zwei"), "application/pdf")})
    assert r.status_code == 200 and "Annas" not in r.text


# --- 4: merging with the sources to the trash loses nothing they had ----------------------------------------------------

def test_4_merge_carries_retention_place_note_fields_reminders_and_undo_restores(client):
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    c = upload(client, "c.pdf", scan_pdf(1, "Antwort"))
    r = client.patch(f"{API}/documents/{a['id']}", json={"asn": 5, "destroy_after": "2036-12-31", "paper_location": "Ordner 9", "note": "wichtig",
                                                        "fields": {"vertragsnummer": "V-1"}})
    assert r.status_code == 200, r.text
    client.patch(f"{API}/documents/{b['id']}", json={"destroy_after": "2040-12-31", "note": "Seite 2 nachgereicht"})
    rem = client.post(f"{API}/reminders", json={"document_id": b["id"], "day": "2030-01-15", "message": "Frist"}).json()
    from app import db
    from app.reply import DocLink
    with db.SessionLocal() as s:
        s.add(DocLink(document_id=c["id"], target_id=a["id"], kind="reply_to"))
        s.commit()
    pre = _merge(client, [a["id"], b["id"]], dry_run=True, trash_sources=True).json()
    keys = {x["key"] for x in pre["carry"]}
    assert {"asn", "destroy_after", "paper_location", "note", "field:vertragsnummer", f"reminder:{rem['id']}", f"link:reply_to:{c['id']}"} <= keys
    merged = _merge(client, [a["id"], b["id"]], trash_sources=True).json()
    assert (merged["asn"], merged["destroy_after"], merged["paper_location"]) == (5, "2040-12-31", "Ordner 9")  # the latest date
    assert merged["note"] == "wichtig\n\nSeite 2 nachgereicht" and merged["fields"]["vertragsnummer"] == "V-1"
    assert client.get(f"{API}/reminders").json()["items"][0]["document_id"] == merged["id"]
    with db.SessionLocal() as s:
        assert s.get(DocLink, (c["id"], merged["id"], "reply_to")) is not None
    back = _merge(client, [], undo=merged["id"]).json()
    assert back["state"] == "undone"
    assert client.get(f"{API}/reminders").json()["items"][0]["document_id"] == b["id"]
    got_a = client.get(f"{API}/documents/{a['id']}").json()
    assert (got_a["deleted_at"], got_a["asn"], got_a["destroy_after"], got_a["note"]) == (None, 5, "2036-12-31", "wichtig")
    with db.SessionLocal() as s:
        assert s.get(DocLink, (c["id"], merged["id"], "reply_to")) is None and s.get(DocLink, (c["id"], a["id"], "reply_to")) is not None


def test_4_different_paper_places_need_a_choice(client):
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    client.patch(f"{API}/documents/{a['id']}", json={"paper_location": "Ordner 9"})
    client.patch(f"{API}/documents/{b['id']}", json={"paper_location": "Karton 2"})
    r = _merge(client, [a["id"], b["id"]], trash_sources=True)
    assert r.status_code == 409 and "paper_location" in r.json()["keys"]
    done = _merge(client, [a["id"], b["id"]], trash_sources=True, choose={"paper_location": b["id"]}).json()
    assert done["paper_location"] == "Karton 2"


# --- 8 (6b #9): send by mail – the hourly limit per person and token, the size before reading, odd characters -------------

def test_8_subject_and_title_with_line_separators_send_or_400_never_500(client, monkeypatch):
    from test_extras import FakeSMTP
    from app import sendmail
    FakeSMTP.sent = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.net")
    monkeypatch.setenv("DOCS_SMTP_FROM", "docs@example.net")
    monkeypatch.setattr(sendmail.smtplib, "SMTP", FakeSMTP)
    a = upload(client, "a.pdf", pdf_with_text("Rechnung 4711"))
    for sub in ("Hallo\x0cWelt", "Hallo Welt", "A\x1cB\x85C D\x0bE"):
        r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"], "subject": sub})
        assert r.status_code == 200, r.text
    client.patch(f"{API}/documents/{a['id']}", json={"title": "Titel\nBcc: evil@example.net x"})
    r = client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]})
    assert r.status_code == 200, r.text
    msg = FakeSMTP.sent[-1]
    msg = msg[0] if isinstance(msg, tuple) else msg
    subject = str(msg["Subject"])
    assert "\n" not in subject and " " not in subject and msg["Bcc"] is None and subject.startswith("Titel Bcc:")
    assert sendmail.header_text("a\x00b c") == "a b c"


def test_8_the_hourly_limit_counts_the_token_not_the_name_it_sends(client, monkeypatch):
    from test_extras import FakeSMTP
    from app import sendmail
    FakeSMTP.sent = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.net")
    monkeypatch.setattr(sendmail.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setenv("DOCS_SERVICE_TOKEN", "svc-token-0123456789abcdef")
    monkeypatch.setenv("DOCS_SEND_MAIL_PER_HOUR", "1")
    a = upload(client, "a.pdf", pdf_with_text("Rechnung 4711"))
    codes = [client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]},
                         headers={"Authorization": "Bearer svc-token-0123456789abcdef", "X-Docs-Actor": f"bot{i}"}).status_code for i in range(3)]
    assert codes == [200, 429, 429] and len(FakeSMTP.sent) == 1
    # the person counts apart from the service token
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]}).status_code == 200
    assert client.post(f"{API}/documents/send-mail", json={"ids": [a["id"]], "to": ["x@example.net"]}).status_code == 429


def test_8_size_is_checked_before_the_files_are_read(client, monkeypatch):
    from test_extras import FakeSMTP
    from app import sendmail, storage
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.net")
    monkeypatch.setattr(sendmail.smtplib, "SMTP", FakeSMTP)
    docs = [upload(client, f"{i}.pdf", pdf_with_text(f"Rechnung {i} " + "x" * 500)) for i in range(3)]
    monkeypatch.setenv("DOCS_SEND_MAIL_MAX_MB", "0.0005")  # about 520 bytes
    read = []
    real = storage.get
    monkeypatch.setattr(storage, "get", lambda key: read.append(key) or real(key))
    r = client.post(f"{API}/documents/send-mail", json={"ids": [d["id"] for d in docs], "to": ["x@example.net"]})
    assert r.status_code == 413 and r.json()["code"] == "mail_too_large" and read == []


# --- 10: unchecked input answers 400/422, never 500 (SQLite and PostgreSQL) ----------------------------------------------

def test_10_bounds_nul_and_odd_types(client):
    a = upload(client, "a.pdf", pdf_with_text("Rechnung 4711"))
    client.patch(f"{API}/documents/{a['id']}", json={"doc_type": "invoice"})
    for name, typ, extra in (("T", "text", {}), ("M", "money", {"currency": "EUR"})):
        assert client.post(f"{API}/fields", json={"name": name, "type": typ, **extra}).status_code == 200
    gets = [{"asn": 99999999999}, {"asn": -5}, {"asn": 0}, {"year": "99999"}, {"year": "0"}, {"year": "abc"},
            {"field_filters": json.dumps({"field": "M", "op": "gt", "value": 1, "currency": 5})}]
    for params in gets:
        r = client.get(f"{API}/documents", params=params)
        assert r.status_code in (400, 422), (params, r.status_code, r.text[:200])
    for params in ({"field_filters": json.dumps({"field": "T", "op": "eq", "value": "a\u0000b"})}, {"tag": "a\x00b"},
                   {"correspondents": ["a\x00b"]}, {"field_filters": json.dumps({"field": "M", "op": "gt", "value": {"amount": 1, "currency": 5}})}):
        assert client.get(f"{API}/documents", params=params).status_code == 200, params
    for body in ({"asn": 99999999999}, {"asn": -5}, {"asn": 0}):
        assert client.patch(f"{API}/documents/{a['id']}", json=body).status_code == 422
        assert client.post(f"{API}/documents/{a['id']}/asn", json=body).status_code == 422
    r = client.patch(f"{API}/documents/{a['id']}", json={"title": "Titel\x00mit Null"})
    assert r.status_code == 200 and r.json()["title"] == "Titelmit Null" and r.json()["doc_type"] == "invoice"  # nothing else cleared
    assert client.post(f"{API}/documents/{a['id']}/fields", json={"values": {"T": "a\x00b"}}).status_code == 200
    r = client.post(f"{API}/documents/{a['id']}/fields", json={"values": {"M": {"amount": 1, "currency": 5}}})
    assert r.status_code == 400 and r.json()["code"] == "bad_currency"
    assert client.put(f"{API}/documents/{a['id']}/text", json={"text": "a\x00b"}).status_code == 200


# --- 11: amounts are never compared across currencies ----------------------------------------------------------------

def test_11_duplicate_facts_need_the_same_currency(client):
    a = upload(client, "a.pdf", pdf_with_text("Rechnung A"))
    b = upload(client, "b.pdf", pdf_with_text("Ganz anderes Schreiben B"))
    c = upload(client, "c.pdf", pdf_with_text("Noch ein drittes Schreiben C"))
    for d, cur in ((a, "EUR"), (b, "USD"), (c, "EUR")):
        r = client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Musterfirma", "doc_date": "2026-03-01", "amount": 100, "currency": cur})
        assert r.status_code == 200
    dups = {x["id"] for x in client.get(f"{API}/documents/{a['id']}").json()["duplicates"]}
    assert c["id"] in dups and b["id"] not in dups
    from app.duplicates import _contradict, _facts
    assert _contradict(_facts(None, 100, None, "EUR"), _facts(None, 100, None, "USD"))
    assert not _contradict(_facts(None, 100, None, "EUR"), _facts(None, 100, None, None))


def test_11_workflow_money_conditions_hold_only_in_their_currency(client):
    from app import db, workflows
    from app import models as m
    assert client.post(f"{API}/fields", json={"name": "Preis", "type": "money", "currency": "EUR"}).status_code == 200
    a = upload(client, "a.pdf", pdf_with_text("Rechnung A"))
    assert client.post(f"{API}/documents/{a['id']}/fields", json={"values": {"Preis": {"amount": 150, "currency": "JPY"}}}).status_code == 200
    with db.SessionLocal() as s:
        d = s.get(m.Document, a["id"])
        assert not workflows.holds(d, {"field": "custom.Preis", "op": "gt", "value": 100})  # 150 JPY is not more than 100 EUR
        assert workflows.holds(d, {"field": "custom.Preis", "op": "gt", "value": 100, "currency": "JPY"})
        assert workflows.holds(d, {"field": "custom.Preis", "op": "gt", "value": {"amount": 100, "currency": "jpy"}})
        assert workflows.holds(d, {"field": "custom.Preis", "op": "is_not", "value": 150})
        assert workflows.holds(d, {"field": "custom.Preis", "op": "set"})
        d.amount, d.currency = 150, "JPY"
        assert not workflows.holds(d, {"field": "amount", "op": "gt", "value": 100, "currency": "EUR"})
        assert workflows.holds(d, {"field": "amount", "op": "gt", "value": 100, "currency": "JPY"})


# --- 13: smaller points ----------------------------------------------------------------------------------------------

def test_13_paper_settings_prefix_clash_and_administrators(client, people):
    from test_groups import login
    login(client, "me")
    assert client.post(f"{API}/paper/ranges", json={"name": "Firma", "prefix": "F", "separator": "-", "digits": 5}).status_code == 200
    base = client.get(f"{API}/paper").json()
    body = {k: base[k] for k in ("digits", "per_folder", "location", "layout", "keep_years", "mode", "box_year", "box_type", "rules", "fallback")}
    r = client.post(f"{API}/paper", json={**body, "prefix": "f"})
    assert r.status_code == 409 and r.json()["code"] == "prefix_taken"
    assert client.post(f"{API}/paper", json={**body, "prefix": "AR"}).status_code == 200
    login(client, "bob")
    assert client.post(f"{API}/paper", json={**body, "prefix": "BOB"}).status_code == 403


def test_13_upper_bounds_and_pages_before_reading(client, monkeypatch):
    from app import storage
    a = upload(client, "a.pdf", scan_pdf(2, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    assert client.post(f"{API}/documents/{a['id']}/split", json={"parts": [[1]] * 101}).status_code == 422
    assert _merge(client, [a["id"]] * 101).status_code == 422
    conds = [json.dumps({"field": "X", "op": "not_empty"})] * 26
    assert client.get(f"{API}/documents", params={"field_filters": conds}).status_code == 422
    assert client.get(f"{API}/documents", params={"tags_any": ["x"] * 101}).status_code == 422
    read = []
    real = storage.get
    monkeypatch.setattr(storage, "get", lambda key: read.append(key) or real(key))
    pages = [{"id": a["id"], "page": 1}] * 300 + [{"id": b["id"], "page": 1}] * 200
    r = _merge(client, [a["id"], b["id"]], pages=pages + [{"id": b["id"], "page": 1}])
    assert r.status_code == 422 and read == []  # more than 500 pages: refused by the input model
    monkeypatch.setattr("app.pages.MAX_PAGES", 10)
    r = _merge(client, [a["id"], b["id"]], pages=pages[:11])
    assert r.status_code == 400 and r.json()["code"] == "too_many_pages" and read == []


def test_13_sort_by_a_name_of_two_types_and_ne_without_space(client, monkeypatch):
    from sqlalchemy import select
    from app import db
    from app import models as m
    from app.commands import Context
    from app.fields import apply_conditions
    from app import schemas as s
    me = client.get(f"{API}/me").json()
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    assert client.post(f"{API}/fields", json={"name": "Nr", "type": "number"}).status_code == 200
    assert client.post(f"{API}/fields", json={"name": "Nr", "type": "text", "space_id": firm["id"]}).status_code == 200
    mine = [upload(client, f"{i}.pdf", pdf_with_text(f"Privat {i}")) for i in range(2)]
    r = client.post(f"{API}/documents/upload", files=[("files", ("f.pdf", pdf_with_text("Firma 1"), "application/pdf"))], data={"space_id": firm["id"]})
    theirs = r.json()["added"][0]
    client.post(f"{API}/documents/{mine[0]['id']}/fields", json={"values": {"Nr": 10}})
    client.post(f"{API}/documents/{mine[1]['id']}/fields", json={"values": {"Nr": 2}})
    client.post(f"{API}/documents/{theirs['id']}/fields", json={"values": {"Nr": "abc"}})
    order = [d["id"] for d in client.get(f"{API}/documents", params={"sort": "field:Nr"}).json()["items"]]
    assert order[:3] == [mine[1]["id"], mine[0]["id"], theirs["id"]]  # numbers among numbers, then the text
    from app import fields
    real = fields._visible_defs
    for flip in (False, True):  # whichever field of the name comes first
        monkeypatch.setattr(fields, "_visible_defs", lambda ctx, key, flip=flip: sorted(real(ctx, key), key=lambda f: f.type, reverse=flip))
        again = [d["id"] for d in client.get(f"{API}/documents", params={"sort": "field:Nr"}).json()["items"]]
        assert again[:3] == order[:3]
    monkeypatch.setattr(fields, "_visible_defs", real)
    with db.SessionLocal() as ses:
        ses.get(m.Document, mine[0]["id"]).space_id = None
        ses.commit()
        q = apply_conditions(Context(ses), select(m.Document.id), [s.FieldCond(field="Nr", op="ne", value=2)])
        assert mine[0]["id"] in set(ses.scalars(q))
        q = apply_conditions(Context(ses), select(m.Document.id), [s.FieldCond(field="Nr", op="empty")])
        assert mine[0]["id"] in set(ses.scalars(q))
    del me
