"""What a person gives with a file (given.py): the folder script's folder names as tags, correspondent, document type or
custom field values, over the intake link (port and Docs' own route) and the device upload (Kristian 2026-12-14:
„Ordner = optional tags für den inhalt.“, „Ordnername = wert eines festzulegenden Feldes oder Ordner = tag.")."""
import pytest
from fastapi.testclient import TestClient

from conftest import pdf_with_text
from test_core import API
from test_groups import login


@pytest.fixture()
def intake(client, monkeypatch):
    """The intake port in front of the test app (as the internal listener), and the person's intake code."""
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    intake_server._hits.clear()

    class Docs:
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Docs())
    return TestClient(intake_server.app), client.get(f"{API}/intake-link").json()["code"]


def _doc(client, title):
    items = client.get(f"{API}/documents", params={"q": ""}).json()["items"]
    d = next(x for x in items if x["title"] == title)
    return client.get(f"{API}/documents/{d['id']}").json()


def _tags(d) -> list[str]:
    return sorted(t["name"] for t in d["tags"])


def _custom(d) -> dict:
    return {c["name"]: c["value"] for c in d["custom_fields"] if c["value"] is not None}


def _field(client, name, type_, **kw):
    r = client.post(f"{API}/fields", json={"name": name, "type": type_, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_intake_port_passes_folder_tags_with_the_limits(client, intake):
    ic, code = intake
    long = "Ä" * 80
    tags = ["Rechnungen", "  Strom   2026 ", "", "   ", "strom   2026", long] + [f"T{i}" for i in range(20)]
    r = ic.post(f"/i/{code}", data={"tags": tags}, files={"files": ("a.pdf", pdf_with_text("Brief A"), "application/pdf")})
    assert r.status_code == 200, r.text
    assert r.json()["accepted"] == 1 and r.json()["warnings"] == []
    names = _tags(_doc(client, "a"))
    assert "Rechnungen" in names and "Strom 2026" in names and "strom 2026" not in names  # blanks collapsed, any case once
    assert "Ä" * 60 in names  # cut to 60 characters, Unicode-safe
    assert len(names) == 10  # at most ten
    # the intake port keeps its own limits on what it passes on: no tags without files, the size check stays first
    assert ic.post(f"/i/{code}", data={"tags": ["x"]}).status_code == 422


def test_intake_port_size_limit_stays_with_tags(client, intake, monkeypatch):
    ic, code = intake
    monkeypatch.setenv("DOCS_MAX_UPLOAD_MB", "1")
    r = ic.post(f"/i/{code}", data={"tags": ["Groß"]}, files={"files": ("big.pdf", b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10), "application/pdf")})
    assert r.status_code == 413


def test_docs_intake_route_takes_tags_and_unicode_names(client, monkeypatch):
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    code = client.get(f"{API}/intake-link").json()["code"]
    h = {"X-Docs-Intake-Token": "secret"}
    r = client.post(f"{API}/intake/{code}", headers=h, data={"tags": ["Ärzte & Co; 50%", "日本語", "Ärzte & Co; 50%"]},
                    files={"files": ("befund.pdf", pdf_with_text("Befund"), "application/pdf")})
    assert r.status_code == 200 and r.json()["accepted"] == 1, r.text
    assert _tags(_doc(client, "befund")) == sorted(["Ärzte & Co; 50%", "日本語"])
    # a file sent again is "already there" (409) and counts as taken; no tag change, no failure
    r = client.post(f"{API}/intake/{code}", headers=h, data={"tags": ["Neu"]},
                    files={"files": ("befund.pdf", pdf_with_text("Befund"), "application/pdf")}).json()
    assert r["accepted"] == 0 and r["errors"][0]["status"] == 409
    # macOS sends decomposed umlauts: the same tag as the composed one
    import unicodedata
    r = client.post(f"{API}/intake/{code}", headers=h, data={"tags": [unicodedata.normalize("NFD", "Ärzte & Co; 50%")]},
                    files={"files": ("zwei.pdf", pdf_with_text("Zweiter Befund"), "application/pdf")})
    assert _tags(_doc(client, "zwei")) == ["Ärzte & Co; 50%"]
    assert sum(1 for t in client.get(f"{API}/tags").json()["items"] if t["name"].startswith("Ärzte")) == 1


def test_folder_script_against_docs_itself_without_sign_in(client):
    """DOCS_AUTH=none: the plain Docs address takes the same upload without a token (the device route)."""
    r = client.post(f"{API}/device/upload", data={"tags": ["Steuer", "2026"], "correspondent": "Finanzamt Musterstadt",
                                                 "doctype": "Steuer"},
                    files={"files": ("bescheid.pdf", pdf_with_text("Bescheid"), "application/pdf")})
    assert r.status_code == 200, r.text
    d = r.json()["added"][0]
    assert _tags(d) == ["2026", "Steuer"] and d["correspondent"] == "Finanzamt Musterstadt" and d["doc_type"] == "tax"
    assert r.json()["warnings"] == []


def test_device_upload_needs_a_token_with_sign_in(client, monkeypatch):
    from app.config import settings
    me = client.get(f"{API}/me").json()
    client.post(f"{API}/users", json={"id": me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
    monkeypatch.setattr(settings, "auth", "local")
    client.cookies.clear()
    r = client.post(f"{API}/device/upload", files={"files": ("a.pdf", pdf_with_text("x"), "application/pdf")})
    assert r.status_code == 401


def test_levels_correspondent_type_and_fields(client, monkeypatch):
    """`--levels korrespondent,feld:Jahr` on Stadtwerke/2026/rechnung.pdf: what the script sends, what Docs sets."""
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    _field(client, "Jahr", "number")
    _field(client, "Eingang", "date")
    _field(client, "Betrag", "money", currency="EUR")
    _field(client, "Projekt", "text")
    _field(client, "Bezahlt", "boolean")
    code = client.get(f"{API}/intake-link").json()["code"]
    corr = client.post(f"{API}/correspondents", json={"name": "Stadtwerke Musterstadt"}).json()
    r = client.post(f"{API}/intake/{code}", headers={"X-Docs-Intake-Token": "secret"},
                    data={"correspondent": "STADTWERKE   musterstadt", "doctype": "rechnung", "tags": ["Strom"],
                          "field": ["Jahr=2026", "eingang=31.12.2026", "Betrag=1.234,50 €", "Projekt=Neubau Nord", "bezahlt=ja"]},
                    files={"files": ("rechnung.pdf", pdf_with_text("Stromrechnung"), "application/pdf")})
    assert r.status_code == 200 and r.json()["warnings"] == [], r.text
    d = _doc(client, "rechnung")
    assert d["correspondent"] == "Stadtwerke Musterstadt" and d["doc_type"] == "invoice" and _tags(d) == ["Strom"]
    assert _custom(d) == {"Jahr": 2026, "Eingang": "2026-12-31", "Betrag": {"amount": 1234.5, "currency": "EUR"},
                          "Projekt": "Neubau Nord", "Bezahlt": True}
    assert len([c for c in client.get(f"{API}/correspondents").json()["items"] if "Stadtwerke" in c["name"]]) == 1
    assert corr["name"] == "Stadtwerke Musterstadt"


def test_unknown_correspondent_and_type_are_created_once(client):
    for name in ("eins", "zwei"):
        r = client.post(f"{API}/device/upload", data={"correspondent": "Ärztekammer Süd", "doctype": "Befundbericht"},
                        files={"files": (f"{name}.pdf", pdf_with_text(f"Bericht {name}"), "application/pdf")})
        assert r.status_code == 200, r.text
    corrs = [c["name"] for c in client.get(f"{API}/correspondents").json()["items"]]
    assert corrs.count("Ärztekammer Süd") == 1
    types = [t for t in client.get(f"{API}/doc-types").json()["items"] if t["name"] == "Befundbericht"]
    assert len(types) == 1 and types[0]["code"] == "befundbericht"
    assert _doc(client, "zwei")["doc_type"] == "befundbericht"


def test_invalid_or_unknown_field_values_are_warnings_and_the_file_is_stored(client):
    _field(client, "Jahr", "number")
    _field(client, "Eingang", "date")
    _field(client, "Kunde", "document")
    r = client.post(f"{API}/device/upload", data={"field": ["Jahr=zweitausend", "Eingang=2026", "Fehlt=x", "Kunde=abc", "ohne Gleich", "Leer="]},
                    files={"files": ("brief.pdf", pdf_with_text("Ein Brief"), "application/pdf")})
    assert r.status_code == 200, r.text
    assert len(r.json()["added"]) == 1
    codes = {(w["code"], w["field"]) for w in r.json()["warnings"]}
    assert codes == {("bad_number", "Jahr"), ("bad_date", "Eingang"), ("unknown_field", "Fehlt"), ("not_given", "Kunde"),
                     ("bad_field", None), ("empty_value", "Leer")}
    assert _custom(r.json()["added"][0]) == {}


def test_select_option_added_only_for_who_may_define_fields(client, people, monkeypatch):
    """A folder name that is no option of a choice field: added for an administrator or the sole user (audited),
    else not set and a warning; the option limit holds."""
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    login(client, "anna")
    anna_space = next(s["id"] for s in client.get(f"{API}/me").json()["spaces"] if s["kind"] == "personal")
    code_anna = client.get(f"{API}/intake-link").json()["code"]
    login(client, "me")
    _field(client, "Status", "select", options=["offen"], space_id=anna_space)
    admin_space = next(s["id"] for s in client.get(f"{API}/me").json()["spaces"] if s["kind"] == "personal")
    _field(client, "Status", "select", options=["offen"], space_id=admin_space)
    code_me = client.get(f"{API}/intake-link").json()["code"]
    h = {"X-Docs-Intake-Token": "secret"}
    # anna is no administrator and Docs has several people: not added, a warning, the file is stored
    r = client.post(f"{API}/intake/{code_anna}", headers=h, data={"field": ["Status=Erledigt"]},
                    files={"files": ("a.pdf", pdf_with_text("Anna Brief"), "application/pdf")}).json()
    assert r["accepted"] == 1 and [(w["code"], w["field"]) for w in r["warnings"]] == [("bad_option", "Status")]
    fields = {(f["space_id"], f["name"]): f for f in client.get(f"{API}/fields").json()["items"]}
    assert fields[(anna_space, "Status")]["options"] == ["offen"]
    # an existing option in another case is taken as it is written in the field
    r = client.post(f"{API}/intake/{code_anna}", headers=h, data={"field": ["Status=OFFEN"]},
                    files={"files": ("b.pdf", pdf_with_text("Anna Zwei"), "application/pdf")}).json()
    assert r["warnings"] == []
    # the administrator: the option is added and audited
    r = client.post(f"{API}/intake/{code_me}", headers=h, data={"field": ["Status=Erledigt"]},
                    files={"files": ("c.pdf", pdf_with_text("Admin Brief"), "application/pdf")}).json()
    assert r["warnings"] == []
    fields = {(f["space_id"], f["name"]): f for f in client.get(f"{API}/fields").json()["items"]}
    assert fields[(admin_space, "Status")]["options"] == ["offen", "Erledigt"]
    assert _custom(_doc(client, "c")) == {"Status": "Erledigt"}
    from app import db, models as m
    from sqlalchemy import select
    with db.SessionLocal() as s:
        rows = [a.detail for a in s.scalars(select(m.AuditLog).where(m.AuditLog.action == "field_save"))]
    assert any(x.get("option_added") == "Erledigt" for x in rows)
    # full: no more options
    from app import fields as fmod
    monkeypatch.setattr(fmod, "MAX_OPTIONS", 2)
    r = client.post(f"{API}/intake/{code_me}", headers=h, data={"field": ["Status=Neu"]},
                    files={"files": ("d.pdf", pdf_with_text("Admin Zwei"), "application/pdf")}).json()
    assert r["accepted"] == 1 and [w["code"] for w in r["warnings"]] == ["bad_option"]


def test_sole_user_adds_options(client):
    _field(client, "Ablage", "select", options=["Keller"])
    r = client.post(f"{API}/device/upload", data={"field": ["Ablage=Dachboden"]},
                    files={"files": ("x.pdf", pdf_with_text("Kiste"), "application/pdf")}).json()
    assert r["warnings"] == [] and _custom(r["added"][0]) == {"Ablage": "Dachboden"}


def test_given_values_are_not_replaced_by_recognition(client):
    """A correspondent and type given with the file stay when the suggestions are renewed and all are applied."""
    text = "Stadtwerke Musterstadt\nRechnung Nr. 4711\nBetrag 12,00 EUR"
    client.post(f"{API}/correspondents", json={"name": "Stadtwerke Musterstadt"})
    _field(client, "Jahr", "number")
    r = client.post(f"{API}/device/upload", data={"correspondent": "Vermieter Huber", "doctype": "Vertrag", "field": ["Jahr=2025"]},
                    files={"files": ("strom.pdf", pdf_with_text(text), "application/pdf")})
    d = r.json()["added"][0]
    assert d["correspondent"] == "Vermieter Huber" and d["doc_type"] == "contract"
    client.post(f"{API}/documents/{d['id']}/suggest")
    client.put(f"{API}/documents/{d['id']}/text", json={"text": text, "source": "external"})
    after = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []}).json()
    assert after["correspondent"] == "Vermieter Huber" and after["doc_type"] == "contract"
    assert _custom(client.get(f"{API}/documents/{d['id']}").json()) == {"Jahr": 2025}
    # a person naming the key still takes the suggestion
    sug = client.get(f"{API}/documents/{d['id']}").json()["suggestions"]
    assert sug["correspondent"]["value"] == "Stadtwerke Musterstadt" and sug["_given"] == ["correspondent", "doc_type"]
    after = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": ["correspondent"]}).json()
    assert after["correspondent"] == "Stadtwerke Musterstadt"


def test_builtin_type_names_match_the_app(client):
    """given.BUILTIN_TYPE_NAMES: the names the app shows for the built-in types (frontend locales dt_<code>)."""
    import json
    from pathlib import Path
    from app import given, masterdata
    loc = Path(__file__).resolve().parents[2] / "frontend" / "src" / "locales"
    langs = ("en", "de", "fr", "es", "it", "zh", "ja")
    texts = {lang: json.loads((loc / f"{lang}.json").read_text(encoding="utf-8")) for lang in langs}
    codes = {k[3:] for k in texts["en"] if k.startswith("dt_")}
    assert set(given.BUILTIN_TYPE_NAMES) == codes >= {c for c, _ in masterdata.DOC_TYPES}
    for code, names in given.BUILTIN_TYPE_NAMES.items():
        assert names == tuple(texts[lang][f"dt_{code}"] for lang in langs), code


# --- mail: #Name=Wert -------------------------------------------------------------------------------------------

def test_field_markers_are_read_and_removed():
    from app.inbox import markers
    mk = markers('Fwd: Strom #Projekt="Neubau Nord" #steuer #Jahr=2026 #tag=Haus', "#korrespondent=„Stadtwerke Süd“ #Status=“in Arbeit”\nText")
    assert mk["fields"] == [("Projekt", "Neubau Nord"), ("Jahr", "2026"), ("korrespondent", "Stadtwerke Süd"), ("Status", "in Arbeit")]
    assert mk["tags"] == ["Haus", "steuer"]
    assert mk["subject"] == "Fwd: Strom" and mk["text"] == "Text"
    # a # in the middle of a word or a link is no marker, as before; the address form has no fields
    mk = markers("Rechnung Nr#4711=x und https://x.de/#a=b", "")
    assert mk["fields"] == [] and mk["tags"] == [] and mk["subject"] == "Rechnung Nr#4711=x und https://x.de/#a=b"
    assert markers("Strom #Jahr=2026. Danke", "")["fields"] == [("Jahr", "2026")]
    mk = markers("#steuer #privat", "")  # unchanged: tags only
    assert mk["tags"] == ["steuer", "privat"] and mk["fields"] == []


def _mail_setup(client, monkeypatch, people):
    from test_mail_markers import _setup
    _setup(client, monkeypatch, people)


def test_field_markers_set_values_and_notes_for_what_does_not_fit(client, monkeypatch, people):
    from test_mail_markers import _send
    _mail_setup(client, monkeypatch, people)
    login(client, "anna")
    anna_space = next(s["id"] for s in client.get(f"{API}/me").json()["spaces"] if s["kind"] == "personal")
    login(client, "me")
    _field(client, "Projekt", "text", space_id=anna_space)
    _field(client, "Jahr", "number", space_id=anna_space)
    _field(client, "Status", "select", options=["offen"], space_id=anna_space)
    assert client.post(f"{API}/account/language", json={"lang": "en"}).status_code == 200
    login(client, "anna")
    assert client.post(f"{API}/account/language", json={"lang": "de"}).status_code == 200
    r = _send(client, "anna@example.org", "anna@docs.example.com",
              'Fwd: Strom #steuer #Projekt="Neubau Nord" #jahr=2026 #dokumentart=Rechnung #Status=fertig #Farbe=rot',
              body="#korrespondent=„Stadtwerke Süd“\nbitte ablegen")
    assert r.status_code == 200, r.text
    ids = r.json()["documents"]
    assert len(ids) == 1
    d = client.get(f"{API}/documents/{ids[0]}").json()
    assert [t["name"] for t in d["tags"]] == ["Steuer"]  # #tags unchanged
    assert d["correspondent"] == "Stadtwerke Süd" and d["doc_type"] == "invoice"
    assert _custom(d) == {"Projekt": "Neubau Nord", "Jahr": 2026}
    assert "Aus der Mail nicht übernommen: #Status, #Farbe" in (d["note"] or "")  # anna is no administrator: no new option
    assert d["fields"]["mail_subject"] == "Fwd: Strom"
    assert "Projekt" not in {t["name"] for t in client.get(f"{API}/tags").json()["items"]}


def test_field_markers_in_a_mailbox_and_options_for_the_administrator(client, monkeypatch, people):
    """IMAP (and so Microsoft 365, the same take_message): the markers count for the mail and its attachments; the
    administrator's choice is added to the field."""
    import imaplib
    from test_mail import FakeImap, public_dns
    from test_mail_markers import _mail
    public_dns(monkeypatch)
    _mail_setup(client, monkeypatch, people)
    login(client, "me")
    me = client.get(f"{API}/me").json()
    client.post(f"{API}/inbox/senders", json={"own": ["admin@example.org"]})
    client.post(f"{API}/inbox/own/approve", json={"user_id": me["id"], "address": "admin@example.org"})
    space = next(s["id"] for s in me["spaces"] if s["kind"] == "personal")
    _field(client, "Status", "select", options=["offen"], space_id=space)
    FakeImap.instances = []
    FakeImap.folders = {"INBOX": {1: {"raw": _mail("admin@example.org", "docs@mail.example", "Fwd: Strom #mail #Status=erledigt",
                                                   attachment="Strom 9"), "flags": set()}}}
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeImap)
    bid = client.post(f"{API}/mailboxes", json={"name": "Post", "host": "imap.example", "username": "x", "password": "pw",
                                               "folder": "INBOX", "store_mail": False}).json()["id"]
    assert client.post(f"{API}/mailboxes/{bid}/fetch").json()["documents"] == 2  # the mail (#mail) and its attachment
    docs = [client.get(f"{API}/documents/{x['id']}").json() for x in client.get(f"{API}/documents").json()["items"]]
    assert len(docs) == 2 and all(_custom(d) == {"Status": "erledigt"} for d in docs)
    assert next(f for f in client.get(f"{API}/fields").json()["items"] if f["name"] == "Status")["options"] == ["offen", "erledigt"]


def test_field_markers_only_from_a_known_forwarder(client, monkeypatch, people):
    from test_mail_markers import _send
    _mail_setup(client, monkeypatch, people)
    login(client, "anna")
    r = _send(client, "rechnung@stadtwerke.de", "anna@docs.example.com", "Ihre Rechnung #korrespondent=Fremd #steuer")
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert d["correspondent"] != "Fremd" and d["tags"] == []


# --- folder levels (`folder` + `levels`, as the scripts send them) -------------------------------------------------

def test_levels_map_each_folder_level_and_deeper_ones_become_tags(client, intake):
    ic, code = intake
    _field(client, "Jahr", "number")
    r = ic.post(f"/i/{code}", data={"folder": "Stadtwerke/2026/Strom/Abschlag", "levels": "korrespondent,feld:Jahr", "tags": ["Haus"]},
                files={"files": ("rechnung.pdf", pdf_with_text("Rechnung Strom"), "application/pdf")})
    assert r.status_code == 200 and r.json()["warnings"] == [], r.text
    d = _doc(client, "rechnung")
    assert d["correspondent"] == "Stadtwerke" and _custom(d) == {"Jahr": 2026} and _tags(d) == ["Abschlag", "Haus", "Strom"]


def test_levels_aliases_skip_and_windows_paths(client):
    cases = [("Ablage\\Vertrag\\Versicherer AG", "ignorieren, dokumentart ,KORRESPONDENT", ("Versicherer AG", "contract", [])),
             ("Ablage/Vertrag/Versicherer AG", "skip,type,correspondent", ("Versicherer AG", "contract", [])),
             ("Privat/Rechnung", "schlagwort,doctype", (None, "invoice", ["Privat"])),
             ("A/B", "", (None, None, ["A", "B"])),
             ("A/B", "tag,tags", (None, None, ["A", "B"]))]
    for i, (folder, levels, (corr, dtype, tags)) in enumerate(cases):
        r = client.post(f"{API}/device/upload", data={"folder": folder, "levels": levels},
                        files={"files": (f"f{i}.pdf", pdf_with_text(f"Datei {i}"), "application/pdf")})
        assert r.status_code == 200, r.text
        d = r.json()["added"][0]
        assert (d["correspondent"], d["doc_type"], _tags(d)) == (corr, dtype, tags), (folder, levels)
    # the answer starts with the warnings and errors (the Windows script reads only its first line's start)
    assert list(r.json()) == ["warnings", "errors", "version", "added"]


def test_unknown_level_key_refuses_the_upload(client, intake):
    ic, code = intake
    r = client.post(f"{API}/device/upload", data={"folder": "A", "levels": "tag,ordner"},
                    files={"files": ("x.pdf", pdf_with_text("X"), "application/pdf")})
    assert r.status_code == 400 and r.json()["code"] == "bad_levels"
    r = ic.post(f"/i/{code}", data={"folder": "A", "levels": "feld:"}, files={"files": ("x.pdf", pdf_with_text("X"), "application/pdf")})
    assert r.status_code == 400 and "levels" in r.json()["detail"]
    assert client.get(f"{API}/documents").json()["total"] == 0


def test_a_move_keeps_given_values_and_the_receipt_reading(client):
    """filing.resuggest after a move (the stack's Space choice) keeps the `_given` marker of values given with the file
    and still reads the receipt's QR data (receipts.of), as a fresh recognition does."""
    from app import db, filing, models as m
    r = client.post(f"{API}/device/upload", data={"correspondent": "Vermieter Huber"},
                    files={"files": ("x.pdf", pdf_with_text("Stadtwerke Musterstadt\nBetrag 12,00 EUR"), "application/pdf")})
    doc_id = r.json()["added"][0]["id"]
    with db.SessionLocal() as s:
        d = s.get(m.Document, doc_id)
        assert (d.suggestions or {}).get("_given") == ["correspondent"]
        seen = []
        orig = filing.suggest_for

        def spy(*a):
            seen.append(len(a))
            return orig(*a)
        filing.suggest_for = spy
        try:
            filing.resuggest(s, d)
        finally:
            filing.suggest_for = orig
        assert d.suggestions.get("_given") == ["correspondent"] and seen == [5]
        d.fields = {**(d.fields or {}), "bank_format": "camt"}
        filing.resuggest(s, d)
        assert d.suggestions.get("_given") == ["correspondent"]
