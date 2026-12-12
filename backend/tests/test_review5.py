"""Fifth review: regressions for its findings (numbers as in the review)."""
import json

from sqlalchemy import func, select

from conftest import pdf_with_text
from test_core import API, upload


def _object_with_cost(client, category: str = "water") -> dict:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    cats = [{"key": c["key"], "name": c["name"], "match": c["match"]} for c in kind["categories"]]
    assert client.post(f"{API}/object-kinds", json={"id": kind["id"], "name": kind["name"], "reference": "area",
                                                    "categories": [*cats, {"name": "Garden", "match": "gaertnerei"}]}).status_code == 200
    flat = client.post(f"{API}/objects", json={"name": "Ferienwohnung", "kind_id": kind["id"]}).json()
    d = upload(client, "w.pdf", pdf_with_text("Wasser Abrechnung 2025 Betrag 100,00 EUR"))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 100})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Ferienwohnung", "todo"]})
    cost = client.get(f"{API}/objects/{flat['id']}").json()["costs"][0]
    assert client.post(f"{API}/object-costs/{cost['id']}", json={"category": category, "state": "confirmed"}).status_code == 200
    return flat


def _started_install(tmp_path, monkeypatch):
    """A second installation that has been started once (as `docker compose up` does) before the restore."""
    from app import db
    from app.config import settings
    from app.main import create_app
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    if settings.is_sqlite:
        url = f"sqlite:///{other / 'docs.sqlite3'}"
    else:
        from conftest import database_url
        url = database_url(tmp_path)
    monkeypatch.setattr(settings, "database_url", url)
    create_app(url, jobs=False)


def _backup(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    return tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]


def test_1_restore_into_started_install_keeps_objects_and_costs(client, tmp_path, monkeypatch):
    from app import db, importer, models as m, objects, workflows
    flat = _object_with_cost(client, "garden")
    with db.SessionLocal() as s:
        counts = {"tags": s.scalar(select(func.count()).select_from(m.Tag)), "workflows": s.scalar(select(func.count()).select_from(workflows.Workflow)),
                  "views": s.scalar(select(func.count()).select_from(m.View)), "types": s.scalar(select(func.count()).select_from(m.DocType))}
        s.execute(m.Tag.__table__.update().where(m.Tag.name == "todo").values(color="#123456"))
        s.commit()
    root = _backup(client, tmp_path, monkeypatch)
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert res.errors == [] and res.new == 1, res
    with db.SessionLocal() as s:
        o = s.get(objects.Obj, flat["id"])
        assert o is not None, "the object came back"
        kind = s.get(objects.ObjectKind, o.kind_id)
        assert kind.code == "property" and "garden" in {c["key"] for c in kind.categories}  # the category its cost names
        cost = s.scalars(select(objects.ObjectCost).where(objects.ObjectCost.object_id == o.id)).one()
        assert (cost.state, cost.category, float(cost.amount)) == ("confirmed", "garden", 100.0)
        assert s.get(m.Tag, o.tag_id).name == "Ferienwohnung"
        # built-in rows are matched, not doubled: one "todo" (with the colour of the set), no second workflow template
        todo = list(s.scalars(select(m.Tag).where(m.Tag.name == "todo")))
        assert len(todo) == 1 and todo[0].color == "#123456"
        assert {"tags": s.scalar(select(func.count()).select_from(m.Tag)), "workflows": s.scalar(select(func.count()).select_from(workflows.Workflow)),
                "views": s.scalar(select(func.count()).select_from(m.View)), "types": s.scalar(select(func.count()).select_from(m.DocType))} == counts
        doc = s.scalars(select(m.Document)).one()
        assert {t.name for t in doc.tags} == {"Ferienwohnung", "todo"}


def test_1_restore_names_rows_it_could_not_restore(client, tmp_path, monkeypatch):
    from app import db, importer
    _object_with_cost(client)
    root = _backup(client, tmp_path, monkeypatch)
    f = root / "data" / "docs_object.json"
    data = json.loads(f.read_text())
    data["rows"][0][data["columns"].index("space_id")] = "00000000-0000-4000-8000-000000000000"  # a space the set does not hold
    f.write_text(json.dumps(data))
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert any(e.startswith("docs_object ") for e in res.errors), res.errors
    assert any(e.startswith("object_cost ") for e in res.errors), res.errors  # and what hangs on it


# --- 3: a bank-looking file never stops a document from being stored -------------------------------------------

CAMT = b'''<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.02"><BkToCstmrStmt><Stmt><Acct><Id><IBAN>DE89370400440532013000</IBAN></Id></Acct>
<Ntry><Amt Ccy="EUR">%s</Amt><CdtDbtInd>DBIT</CdtDbtInd><BookgDt><Dt>2025-01-02</Dt></BookgDt></Ntry></Stmt></BkToCstmrStmt></Document>'''
PAIN = b'''<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"><CstmrCdtTrfInitn><GrpHdr><CtrlSum>%s</CtrlSum></GrpHdr>
<PmtInf><DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct><ReqdExctnDt>2025-03-01</ReqdExctnDt>
<CdtTrfTxInf><Amt><InstdAmt Ccy="EUR">%s</InstdAmt></Amt><Cdtr><Nm>Stadtwerke</Nm></Cdtr></CdtTrfTxInf></PmtInf></CstmrCdtTrfInitn></Document>'''


def _store(client, name: str, data: bytes, ctype: str = "application/octet-stream") -> dict:
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)})
    assert r.status_code == 200, r.text
    added = r.json()["added"]
    assert len(added) == 1, r.json()
    return client.get(f"{API}/documents/{added[0]['id']}").json()


def test_3_amounts_that_are_no_amounts_are_not_read_as_a_statement(client):
    for i, amt in enumerate((b"NaN", b"sNaN", b"Infinity", b"-Infinity", b"1E+999999", b"1E+20")):
        d = _store(client, f"a{i}.xml", CAMT % amt + b"<!-- %d -->" % i, "application/xml")
        assert d["doc_type"] is None and "_bank_file_note" in d["fields"], (amt, d["fields"])
        r = client.get(f"{API}/documents/{d['id']}/bank-file")
        assert r.status_code == 422, (amt, r.status_code, r.text)
    ok = _store(client, "ok.xml", CAMT % b"12.50", "application/xml")
    assert ok["doc_type"] == "statement" and ok["fields"]["total"] == -12.5


def test_3_a_control_sum_that_is_no_amount_falls_back_to_the_sum(client):
    d = _store(client, "p.xml", PAIN % (b"Infinity", b"40.00"), "application/xml")
    assert d["doc_type"] == "payment_file" and d["fields"]["total"] == 40.0
    d = _store(client, "q.xml", PAIN % (b"40.00", b"NaN"), "application/xml")
    assert d["doc_type"] is None and "_bank_file_note" in d["fields"]


def test_3_csv_with_a_huge_field_is_stored_as_an_ordinary_document(client):
    d = _store(client, "notes.csv", b'name;text\nfoo;"' + b"x" * 200_000 + b"\nbar;baz\n", "text/csv")
    assert d["doc_type"] is None
    from app import bankcsv
    assert bankcsv.detect(b"Buchungstag;Betrag\n01.02.2025;123456789012345,00\n") is None  # beyond any account


def test_3_any_error_of_the_reader_leaves_a_note_and_the_document_is_stored(client, monkeypatch):
    from app import sandbox

    def broken(data, filename):
        raise RecursionError("maximum recursion depth exceeded")
    monkeypatch.setattr(sandbox, "bank_file", broken)
    d = _store(client, "s.xml", CAMT % b"12.50", "application/xml")
    assert d["doc_type"] is None and "recursion" in d["fields"]["_bank_file_note"]


def test_3_reading_again_keeps_what_a_person_corrected(client):
    d = _store(client, "k.xml", CAMT % b"12.50", "application/xml")
    assert d["doc_type"] == "statement" and d["doc_date"] == "2025-01-02" and d["currency"] == "EUR"
    assert client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "letter", "doc_date": "2025-02-01", "currency": "CHF"}).status_code == 200
    again = client.post(f"{API}/documents/{d['id']}/reread").json()
    assert (again["doc_type"], again["doc_date"], again["currency"]) == ("letter", "2025-02-01", "CHF")
    assert again["fields"]["total"] == -12.5  # the file's own values are read again


# --- 4: the export of the removed tables survives a restore ---------------------------------------------------------

REMOVED = {"format": "docs-removed/1", "made_at": "2026-12-12T08:00:00+00:00", "why": "test",
           "tables": {"contract": {"columns": ["id", "name"], "rows": [["c1", "Riester"]]}}}


def test_4_removed_export_is_put_back_and_carried_by_later_sets(client, tmp_path, monkeypatch):
    from app import backup, db, importer
    from app.config import settings
    (settings.data_dir / "removed-contracts-accounts-2026-12-12.json").write_text(json.dumps(REMOVED))
    root = _backup(client, tmp_path, monkeypatch)
    assert (root / "removed" / "removed-contracts-accounts-2026-12-12.json").is_file()
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert res.errors == [] and any("removed-contracts-accounts-2026-12-12.json" in n for n in res.notes), res
    back = settings.data_dir / "removed-contracts-accounts-2026-12-12.json"
    assert json.loads(back.read_text()) == REMOVED
    with db.SessionLocal() as s:
        later = backup.create(s, tmp_path / "later")
    assert json.loads((later / "removed" / back.name).read_text()) == REMOVED


def test_4_removed_export_comes_back_with_the_database_copy(client, tmp_path, monkeypatch):
    from app import backup, db
    from app.config import settings
    if not settings.is_sqlite:
        import pytest
        pytest.skip("the database copy exists for SQLite only")
    (settings.data_dir / "removed-contracts-accounts-2026-12-12.json").write_text(json.dumps(REMOVED))
    root = _backup(client, tmp_path, monkeypatch)
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{other / 'docs.sqlite3'}")
    assert "removed-contracts-accounts-2026-12-12.json" in backup.restore(root)
    assert json.loads((other / "removed-contracts-accounts-2026-12-12.json").read_text()) == REMOVED


def test_4_a_set_from_before_the_update_names_the_tables_it_does_not_import(client, tmp_path, monkeypatch):
    from app import db, importer
    from app.config import settings
    root = _backup(client, tmp_path, monkeypatch)
    (root / "data" / "contract.json").write_text(json.dumps({"table": "contract", "columns": ["id", "name", "amount"],
                                                             "rows": [["c1", "Riester", "12.50"]]}))
    (root / "data" / "bank_account.json").write_text(json.dumps({"table": "bank_account", "columns": ["id", "iban"],
                                                                 "rows": [["a1", "DE89370400440532013000"]]}))
    _started_install(tmp_path, monkeypatch)
    for _ in range(2):  # a second restore of the same set writes no second file
        with db.SessionLocal() as s:
            res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert any(n.startswith("bank_account, contract: not imported") for n in res.notes), res.notes
    files = sorted(settings.data_dir.glob("removed-contracts-accounts-*.json"))
    assert len(files) == 1
    out = json.loads(files[0].read_text())
    assert out["format"] == "docs-removed/1" and list(out["tables"]) == ["bank_account", "contract"]
    assert out["tables"]["contract"]["rows"] == [["c1", "Riester", "12.50"]]


# --- 5: a cost category learns from distinct documents that are not in the trash ----------------------------------

def _two_houses(client):
    kind = next(k["id"] for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    a = client.post(f"{API}/objects", json={"name": "HausA", "kind_id": kind}).json()
    b = client.post(f"{API}/objects", json={"name": "HausB", "kind_id": kind}).json()
    for i in range(4):
        upload(client, f"other{i}.pdf", pdf_with_text(f"Brief Nummer {i} ganz anderes Thema Kindergarten Elternabend"))
    return a, b


def _confirm(client, obj: dict, doc_id: str, category: str = "repair") -> None:
    c = next(c for c in client.get(f"{API}/objects/{obj['id']}").json()["costs"] if c["document_id"] == doc_id)
    assert client.post(f"{API}/object-costs/{c['id']}", json={"category": category, "state": "confirmed"}).status_code == 200


def _cost_entry(client):
    return next(iter(client.get(f"{API}/learned").json()["spaces"][0]["costs"]), None)


def test_5_one_document_of_two_objects_counts_once(client):
    a, b = _two_houses(client)
    d = upload(client, "g.pdf", pdf_with_text("Gaertnerei Blumenkohl Rasenmaehen Heckenschnitt Pauschale beide Haeuser 300,00 EUR"))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 300})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["HausA", "HausB"]})
    _confirm(client, a, d["id"])
    _confirm(client, b, d["id"])
    entry = _cost_entry(client)
    assert entry is None or (entry["words"] == [] and entry["documents"] == 1), entry


def test_5_trashed_documents_teach_nothing(client):
    a, _ = _two_houses(client)
    ids = []
    for n in (1, 2, 3):
        d = upload(client, f"g{n}.pdf", pdf_with_text(f"Gaertnerei Blumenkohl Rasenmaehen Heckenschnitt Rechnung {n} 300,00 EUR"))
        client.patch(f"{API}/documents/{d['id']}", json={"amount": 300})
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["HausA"]})
        _confirm(client, a, d["id"])
        ids.append(d["id"])
    assert _cost_entry(client)["documents"] == 3
    assert client.delete(f"{API}/documents/{ids[2]}").status_code == 200
    entry = _cost_entry(client)
    assert "blumenkohl" in entry["words"] and entry["documents"] == 2, entry
    assert client.delete(f"{API}/documents/{ids[1]}").status_code == 200
    assert _cost_entry(client) is None  # one document left: nothing learned


# --- 6: an amount must be an amount ----------------------------------------------------------------------------------

def test_6_costs_and_documents_refuse_amounts_that_are_no_amounts(client):
    kind = next(k["id"] for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    o = client.post(f"{API}/objects", json={"name": "Haus", "kind_id": kind}).json()
    d = upload(client, "w.pdf", pdf_with_text("Wasser Rechnung Betrag 100,00"))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 100})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Haus"]})
    c = client.get(f"{API}/objects/{o['id']}").json()["costs"][0]
    for body in ('{"amount": NaN, "state": "confirmed", "category": "water"}', '{"amount": Infinity}', '{"amount": -Infinity}',
                 '{"amount": 1e400}', '{"amount": 1e20}', '{"amount": 1000000000000}'):
        r = client.post(f"{API}/object-costs/{c['id']}", content=body, headers={"content-type": "application/json"})
        assert r.status_code == 400 and r.json()["code"] == "bad_amount", (body, r.status_code, r.text)
        r = client.patch(f"{API}/documents/{d['id']}", content=body.replace(', "state": "confirmed", "category": "water"', ""),
                         headers={"content-type": "application/json"})
        assert r.status_code == 400 and r.json()["code"] == "bad_amount", (body, r.status_code, r.text)
    r = client.post(f"{API}/object-costs/{c['id']}", json={"amount": 999999999999.99, "state": "confirmed", "category": "water"})
    assert r.status_code == 200 and r.json()["amount"] == 999999999999.99
    assert client.get(f"{API}/documents/{d['id']}").json()["amount"] == 100.0


def test_6_an_amount_read_from_a_letter_that_is_no_amount_is_left_empty(client):
    from app import db, models as m, objects
    d = upload(client, "w.pdf", pdf_with_text("Wasser Rechnung"))
    with db.SessionLocal() as s:
        doc = s.get(m.Document, d["id"])
        for v in ("NaN", "Infinity", "1E+999999", "123456789012345"):
            doc.suggestions = {"amount": {"value": v}}
            assert objects._amount(doc)[0] is None, v
        doc.suggestions = {"amount": {"value": "12.5"}}
        assert str(objects._amount(doc)[0]) == "12.50"


# --- 7: amounts in different currencies are never added up ----------------------------------------------------------

def test_7_costs_in_two_currencies_have_a_total_each(client):
    import csv as csvlib
    import io
    from datetime import date
    kind = next(k["id"] for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    o = client.post(f"{API}/objects", json={"name": "Haus", "kind_id": kind, "area": 100}).json()
    y = date.today().year
    for i, (cur, amount) in enumerate((("EUR", 100), ("EUR", 50), ("CHF", 80))):
        d = upload(client, f"w{i}.pdf", pdf_with_text(f"Wasser Rechnung {i}"))
        client.patch(f"{API}/documents/{d['id']}", json={"amount": amount, "currency": cur, "doc_date": f"{y}-03-0{i + 1}"})
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Haus"]})
    for c in client.get(f"{API}/objects/{o['id']}").json()["costs"]:
        assert client.post(f"{API}/object-costs/{c['id']}", json={"category": "water", "state": "confirmed"}).status_code == 200
    det = client.get(f"{API}/objects/{o['id']}").json()
    t = det["table"]
    assert t["currency"] == "EUR" and t["totals"] == {str(y): 150.0} and t["values"][str(y)] == {"water": 150.0}
    assert t["others"] == {"CHF": {str(y): 80.0}} and t["per_unit"] == {str(y): 1.5}
    assert (det["currency"], det["this_year"], det["this_year_others"]) == ("EUR", 150.0, {"CHF": 80.0})
    card = client.get(f"{API}/objects").json()["items"][0]
    assert (card["currency"], card["this_year"], card["this_year_others"], card["last_year"]) == ("EUR", 150.0, {"CHF": 80.0}, None)
    rows = list(csvlib.reader(io.StringIO(client.get(f"{API}/objects/{o['id']}/export").json()["csv"]), delimiter=";"))
    assert ["total EUR", "150.0"] in rows and ["total CHF", "80.0"] in rows and ["per m² EUR", "1.5"] in rows, rows


# --- 8: the accounting period, not the first date range or year on the letter -------------------------------------

def test_8_period_and_year_of_realistic_bills():
    from datetime import date
    from app.objects import read_period
    strom = ("Stadtwerke Musterstadt GmbH\nJahresverbrauchsabrechnung Strom\nKundennummer 4711 Rechnungsdatum 15.01.2025\n"
             "Zahlbar vom 01.02.2025 bis 15.02.2025 ohne Abzug.\nAbrechnungszeitraum: 01.01.2024 bis 31.12.2024\n"
             "Ihr Verbrauch 3.250 kWh, Verbrauch Vorjahr 2023: 3.100 kWh\nGesamtbetrag 1.044,70 EUR")
    assert read_period(strom) == (date(2024, 1, 1), date(2024, 12, 31))
    wasser = ("Kreiswerke Abwasser\nVerbrauch Vorjahr 2023: 98 m³\nAbrechnung fuer 2024, Rechnungsdatum 15.01.2025\n"
              "Der Betrag wird am 01.02.2025 abgebucht.")
    assert read_period(wasser) == (date(2024, 1, 1), date(2024, 12, 31))
    grundsteuer = ("Stadt Beispielstadt – Grundsteuerbescheid\nGrundstück Lindenweg 3, Baujahr 2019, Eigentümer seit dem Jahr 2020\n"
                   "Festsetzung für das Kalenderjahr 2025: 480,00 EUR, fällig vom 15.02.2025 bis 15.11.2025 in Raten")
    assert read_period(grundsteuer) == (date(2025, 1, 1), date(2025, 12, 31))
    heizung = "Heizkostenabrechnung\nLeistungszeitraum vom 01.07.2024 bis 30.06.2025\nVorjahr 2023/2024: 1.120 kWh"
    assert read_period(heizung) == (date(2024, 7, 1), date(2025, 6, 30))
    miete = "Garagenmiete vom 01.03.2025 bis 31.03.2025\nBetrag 60,00 EUR"
    assert read_period(miete) == (date(2025, 3, 1), date(2025, 3, 31))  # a bare range still counts without a named one
    assert read_period("Rechnung Nr. 17\nZahlbar vom 01.02.2025 bis 15.02.2025\nBaujahr 2019, Vorjahr 2023, seit dem Jahr 2020") is None


# --- 9: forgotten cost-category words stay forgotten when learned state is merged on restore ------------------------

def test_9_merged_learned_state_keeps_cost_entries(client, tmp_path, monkeypatch):
    from app import db, importer, learned
    space = client.get(f"{API}/me").json()["spaces"][0]["id"]
    key = "cost:property:water"
    with db.SessionLocal() as s:
        learned._save(s, space, {"forgot": {key: ["kreiswerke"]}, "skip": {key: ["d1"]}, "used": {}, "corrected": {key: 2}})
        s.commit()
    root = _backup(client, tmp_path, monkeypatch)
    with db.SessionLocal() as s:  # the installation has its own learned state for the space: the set's is merged into it
        learned._save(s, space, {"forgot": {}, "skip": {}, "used": {}, "corrected": {}})
        s.commit()
        importer.run(s, importer.DocsBackup(root), keep_ids=True)
    with db.SessionLocal() as s:
        st = learned.state(s, space)
    assert st["forgot"].get(key) == ["kreiswerke"] and st["skip"].get(key) == ["d1"], st


# --- 11: what the AI token may do, exactly as the texts say -------------------------------------------------------

def test_11_ai_token_on_a_server_proposes_only_propose_tools_and_runs_other_writes(client, monkeypatch):
    """No DOCS_REQUIRE_TOKEN (a server, not the desktop app): the token still works, on /mcp only."""
    from test_review4 import AI_TOKEN, _tool
    monkeypatch.setenv("DOCS_AI_TOKEN", AI_TOKEN)
    monkeypatch.setenv("DOCS_ALLOWED_HOSTS", "testserver,localhost")
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    tag = _tool(client, "tag_create", {"name": "Vom KI-Werkzeug"})  # a write tool: runs at once
    assert tag.get("name") == "Vom KI-Werkzeug", tag
    _tool(client, "document_update", {"id": d["id"], "title": "Neu benannt"})
    assert client.get(f"{API}/documents/{d['id']}").json()["title"] == "Neu benannt"
    out = _tool(client, "document_delete", {"id": d["id"]})  # a propose tool: a proposal
    assert "proposal" in json.dumps(out).lower() and client.get(f"{API}/documents/{d['id']}").status_code == 200
    out = _tool(client, "import_start", {"kind": "docs_backup", "path": "/nowhere"})  # people only: refused
    assert out.get("code") == "people_only", out


def test_11_the_texts_no_longer_say_that_every_change_becomes_a_proposal():
    from pathlib import Path
    from app import auth
    root = Path(__file__).resolve().parents[2]
    texts = {"docstring": auth.ai_token_ok.__doc__ or "", "README": (root / "README.md").read_text(encoding="utf-8"),
             "help": (root / "frontend/src/help/en/ai.md").read_text(encoding="utf-8"),
             "desktop": json.loads((root / "desktop/ui/i18n.json").read_text(encoding="utf-8"))["en"]["aiHint"]}
    wrong = ("changes become proposals a person confirms)", "where changes become proposals", "(changes become proposals)",
             "deleting, moving and other changes become proposals", "deleting, moving and similar changes become proposals")
    for name, text in texts.items():
        assert not any(w in text for w in wrong), name
    assert "runs directly" in " ".join(texts["docstring"].split()) and "every other write tool runs directly" in texts["README"]
    assert "any installation where the variable is set" in texts["README"]
