"""Sixth review: regressions for its findings (numbers as in the review)."""
import json
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload
from test_spaces import multi  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("en", "de", "fr", "es", "it", "zh", "ja")


# --- 1: what an agent's token may do, as the texts say -------------------------------------------------------------

def _agent_token(user_login: str | None = None) -> str:
    from app import auth, db
    with db.SessionLocal() as s:
        user = auth.first_admin(s) if user_login is None else s.query(auth.User).filter_by(login=user_login).one()
        token = auth.make_session(s, user.id, kind="agent", seconds=auth.AGENT_SECONDS)
        s.commit()
    return token


def test_1_the_agent_token_runs_writes_and_proposes_only_propose_commands(client):
    client.get(f"{API}/me")  # the first person
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    head = {"Authorization": f"Bearer {_agent_token()}"}
    r = client.patch(f"{API}/documents/{d['id']}", json={"title": "Vom Agenten"}, headers=head)
    assert r.status_code == 200 and client.get(f"{API}/documents/{d['id']}").json()["title"] == "Vom Agenten"  # runs directly
    r = client.delete(f"{API}/documents/{d['id']}", headers=head)
    assert r.status_code == 202 and r.json()["status"] == "open"  # a proposal
    assert client.get(f"{API}/documents/{d['id']}").status_code == 200
    r = client.post(f"{API}/proposals/x/decide", json={"accept": True}, headers=head)
    assert r.status_code == 403 and r.json()["code"] == "people_only"


def test_1_the_texts_say_what_the_agent_token_does():
    from app import agent
    doc = " ".join((agent.ask.__doc__ or "").split())
    assert "proposals only" not in doc and "become proposals" in doc and "other write tools run directly" in doc
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    for wrong in ("agent token whose changes are only proposals", "changes only as proposals", "(proposals only)"):
        assert wrong not in readme, wrong
    assert ("a short-lived agent token; either way as an agent: tools of kind `propose` become proposals a person confirms, "
            "other write tools run directly, people-only tools are refused") in readme
    wrong = {"en": "changes are only proposals", "de": "ändert nur per Vorschlag", "fr": "ne modifie que par proposition",
             "es": "solo cambia cosas mediante propuestas", "it": "modifica solo tramite proposte", "zh": "只能以提议的方式做出更改",
             "ja": "変更は提案としてのみ行います"}
    for lang in LANGS:
        for page in ("ai.md", "people.md"):
            text = (ROOT / "frontend/src/help" / lang / page).read_text(encoding="utf-8")
            assert wrong[lang] not in text, (lang, page)
    en = (ROOT / "frontend/src/help/en/ai.md").read_text(encoding="utf-8")
    assert "become proposals a person confirms; other changes – a document's fields, text and tags, objects and their costs – are made directly" in en


# --- 2: a document's currency is an ISO 4217 code --------------------------------------------------------------------

def test_2_document_update_takes_only_iso_currency_codes(client):
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung"))
    url = f"{API}/documents/{d['id']}"
    assert client.patch(url, json={"currency": "chf"}).json()["currency"] == "CHF"  # case is normalised
    assert client.patch(url, json={"currency": " usd "}).json()["currency"] == "USD"
    for bad in ("€", "Euro", "XYZ", "EU", "EURO", "", "ABC"):
        r = client.patch(url, json={"currency": bad})
        assert r.status_code == 400 and r.json()["code"] == "bad_currency", (bad, r.text)
    assert client.get(url).json()["currency"] == "USD"  # unchanged
    assert client.patch(url, json={"clear": ["currency"]}).json()["currency"] is None
    r = client.patch(url, json={"currency": "XYZ"}, headers={"Accept-Language": "de"})
    assert "ISO-4217" in r.json()["detail"]


def test_2_applied_suggestions_carry_a_code_or_no_currency(client):
    from app import db, models as m
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung"))
    for written, stored in (("€", "EUR"), ("Fr.", "CHF"), ("gbp", "GBP"), ("Taler", None)):
        with db.SessionLocal() as s:
            doc = s.get(m.Document, d["id"])
            doc.currency = None
            doc.suggestions = {"currency": {"value": written, "source": "llm", "check": "check"}}
            s.commit()
        r = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": ["currency"]})
        assert r.status_code == 200 and r.json()["currency"] == stored, (written, r.text)


# --- 3: a cost's currency: empty is the object's main currency, unknown is refused ------------------------------------

def _house_with_costs(client, *docs: tuple[str, float, str | None]) -> tuple[dict, list[dict]]:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    house = client.post(f"{API}/objects", json={"name": "Chalet", "kind_id": kind["id"]}).json()
    ids = []
    for i, (text, amount, currency) in enumerate(docs):
        d = upload(client, f"c{i}.pdf", pdf_with_text(f"{text} {i}"))
        body: dict = {"amount": amount, "doc_date": "2026-03-01"}
        if currency:
            body["currency"] = currency
        assert client.patch(f"{API}/documents/{d['id']}", json=body).status_code == 200
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Chalet"]})
        ids.append(d["id"])
    got = client.get(f"{API}/objects/{house['id']}").json()
    return house, [next(c for c in got["costs"] if c["document_id"] == i) for i in ids]


def test_3_cost_currency_empty_is_the_main_currency_and_unknown_is_refused(client):
    house, (a, b, c) = _house_with_costs(client, ("Strom", 100, "CHF"), ("Wasser", 50, "CHF"), ("Heizung", 70, None))
    for cost in (a, b):
        assert client.post(f"{API}/object-costs/{cost['id']}", json={"category": "electricity", "state": "confirmed"}).status_code == 200
    r = client.post(f"{API}/object-costs/{c['id']}", json={"currency": ""})
    assert r.status_code == 200 and r.json()["currency"] == "CHF"  # the object's main currency, not EUR
    for bad in ("XYZ", "Fr.", "euro"):
        r = client.post(f"{API}/object-costs/{c['id']}", json={"currency": bad})
        assert r.status_code == 400 and r.json()["code"] == "bad_currency", (bad, r.text)
    assert client.post(f"{API}/object-costs/{c['id']}", json={"currency": "gbp"}).json()["currency"] == "GBP"


def test_3_cost_currency_empty_without_a_main_currency_is_eur(client):
    house, (a,) = _house_with_costs(client, ("Strom", 100, None))
    r = client.post(f"{API}/object-costs/{a['id']}", json={"currency": ""})
    assert r.status_code == 200 and r.json()["currency"] == "EUR"


# --- 4: a bank file's totals per currency ---------------------------------------------------------------------------

CAMT_MIXED = b'''<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.02"><BkToCstmrStmt><Stmt><Acct><Id><IBAN>CH9300762011623852957</IBAN></Id></Acct>
<Ntry><Amt Ccy="CHF">100.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><BookgDt><Dt>2026-11-02</Dt></BookgDt></Ntry>
<Ntry><Amt Ccy="CHF">30.50</Amt><CdtDbtInd>DBIT</CdtDbtInd><BookgDt><Dt>2026-11-03</Dt></BookgDt></Ntry>
<Ntry><Amt Ccy="EUR">20.00</Amt><CdtDbtInd>DBIT</CdtDbtInd><BookgDt><Dt>2026-11-04</Dt></BookgDt></Ntry>
<Ntry><Amt Ccy="USD">5.25</Amt><CdtDbtInd>CRDT</CdtDbtInd><BookgDt><Dt>2026-11-05</Dt></BookgDt></Ntry>
</Stmt></BkToCstmrStmt></Document>'''
PAIN_MIXED = b'''<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"><CstmrCdtTrfInitn><GrpHdr><CtrlSum>%s</CtrlSum></GrpHdr>
<PmtInf><DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct><ReqdExctnDt>2026-03-01</ReqdExctnDt>
<CdtTrfTxInf><Amt><InstdAmt Ccy="EUR">40.00</InstdAmt></Amt><Cdtr><Nm>Stadtwerke</Nm></Cdtr></CdtTrfTxInf>
<CdtTrfTxInf><Amt><InstdAmt Ccy="EUR">2.00</InstdAmt></Amt><Cdtr><Nm>Baeckerei</Nm></Cdtr></CdtTrfTxInf>
<CdtTrfTxInf><Amt><InstdAmt Ccy="%s">10.00</InstdAmt></Amt><Cdtr><Nm>Hotel</Nm></Cdtr></CdtTrfTxInf></PmtInf></CstmrCdtTrfInitn></Document>'''


def _store(client, name: str, data: bytes) -> dict:
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, "application/xml")})
    assert r.status_code == 200 and len(r.json()["added"]) == 1, r.text
    return client.get(f"{API}/documents/{r.json()['added'][0]['id']}").json()


def test_4_a_statement_never_adds_different_currencies(client):
    d = _store(client, "camt.xml", CAMT_MIXED)
    assert d["doc_type"] == "statement"
    f = d["fields"]
    assert f["currency"] == "CHF" and f["total"] == 69.5 and f["total_others"] == {"EUR": -20.0, "USD": 5.25}, f
    t = client.get(f"{API}/documents/{d['id']}/bank-file").json()
    assert t["currency"] == "CHF" and t["total"] == 69.5 and t["total_others"] == {"EUR": -20.0, "USD": 5.25}


def test_4_a_payment_file_keeps_its_control_sum_only_in_one_currency(client):
    one = _store(client, "p1.xml", PAIN_MIXED % (b"52.00", b"EUR"))
    assert one["fields"]["total"] == 52.0 and "total_others" not in one["fields"]
    t = client.get(f"{API}/documents/{one['id']}/bank-file").json()
    assert t["total"] == 52.0 and t["total_others"] == {}
    mixed = _store(client, "p2.xml", PAIN_MIXED % (b"52.00", b"CHF"))  # the control sum adds EUR and CHF: not used
    assert mixed["fields"]["currency"] == "EUR" and mixed["fields"]["total"] == 42.0 and mixed["fields"]["total_others"] == {"CHF": 10.0}


def test_4_entries_without_a_currency_count_in_the_main_one():
    from decimal import Decimal
    from app import bankfiles
    rows = [{"amount": Decimal("10"), "currency": "EUR"}, {"amount": Decimal("5"), "currency": None},
            {"amount": Decimal("7"), "currency": "GBP"}, {"amount": Decimal("1"), "currency": "EUR"}]
    assert bankfiles.totals(rows) == ("EUR", Decimal("16"), {"GBP": Decimal("7")})
    assert bankfiles.totals([{"amount": Decimal("3"), "currency": None}]) == (None, Decimal("3"), {})  # no currency at all: the plain sum


# --- 5: rule-based recognition: amounts, currencies, document types --------------------------------------------------

def test_5_amounts_in_german_english_swiss_and_french_writing():
    from app.suggest import _amount, rules
    for written, value in (("1.234,56", 1234.56), ("1,234.56", 1234.56), ("1'234.56", 1234.56), ("1’234.56", 1234.56),
                           ("1 234,56", 1234.56), ("1\u00a0234,56", 1234.56), ("1\u202f234,56", 1234.56), ("1234,56", 1234.56),
                           ("1234.56", 1234.56), ("1.234.567,89", 1234567.89), ("1,234,567.89", 1234567.89), ("12,50", 12.5),
                           ("-50,00", -50.0)):
        assert _amount(written) == value, written
        assert rules(f"Rechnung\nGesamtbetrag {written} EUR")["amount"] == value, written
    # ambiguous: one separator before exactly three digits is a thousands separator (amounts have two decimals at most)
    assert _amount("1,234") == 1234.0 and _amount("1.234") == 1234.0
    assert rules("Invoice\nTotal 1,234 USD")["amount"] == 1234.0 and rules("Rechnung\nSumme 1.234 €")["amount"] == 1234.0
    for wrong in ("0.234", "1.234.56", "1,234,56", "1.234'567,00", "12.3456"):
        assert _amount(wrong) is None, wrong
    # a date is no amount, also right after a total word (it was read as 12.03)
    assert "amount" not in rules("Rechnung\nBetrag vom 12.03.2025")
    assert rules("Rechnung\nBetrag vom 12.03.2025: 80,00 EUR").get("amount") != 12.03


def test_5_the_suggested_amount_is_found_in_the_text(client):
    from app.suggest import suggest
    for text in ("Invoice\nTotal 1,234.56 USD", "Rechnung\nTotal CHF 1’234.50", "Facture\nTotal 1 234,56 EUR", "Rechnung\nSumme 1.234 €"):
        sug = suggest(text)
        assert sug["amount"]["check"] == "found", (text, sug)


def test_5_currencies_by_code_and_symbol_on_word_boundaries():
    from app.suggest import currency_of, rules
    cases = {"Gesamt 120,00 €": "EUR", "Total 120.00 EUR": "EUR", "Total CHF 120.00": "CHF", "Total Fr. 120.00": "CHF",
             "Total 120.00 Fr.": "CHF", "Total SFr. 120.00": "CHF", "Total $120.00": "USD", "Amount due 120.00 USD": "USD",
             "Total £120.00": "GBP", "Total 120.00 GBP": "GBP", "Betrag 120,00 Euro": "EUR"}
    for text, cur in cases.items():
        assert rules(f"Rechnung\n{text}").get("currency") == cur, text
    # "eur" inside a word is no currency, nor is "Fr." away from the amount (Frau, Freitag)
    for text in ("Neuregelung der Gebühren\nGesamt 120,00", "Europa-Reisen\nSumme 50,00", "Fr. Müller\nGesamt 80,00",
                 "Termin Fr. 12.03.\nBetrag 80,00"):
        assert rules(text).get("currency") is None, text
    # the currency next to the amount wins; elsewhere the one named most, none when two are named equally
    assert rules("Kurs 1 EUR = 0,94 CHF\nGesamt CHF 500.00")["currency"] == "CHF"
    assert currency_of("Preise in CHF. Versand CHF. Rabatt EUR.") == "CHF"
    assert currency_of("Preise in CHF oder EUR.") is None


def test_5_reminders_credit_notes_tax_notices_and_insurance_letters():
    from app.suggest import doc_type_of
    have = {"invoice", "contract", "letter", "receipt", "till_receipt", "insurance", "tax", "payslip", "statement", "reminder", "credit_note", "other"}
    from app.masterdata import DOC_TYPES
    assert {c for c, _ in DOC_TYPES} == have  # types of their own for reminders and credit notes since 2026-12-12
    cases = {  # more in test_reminders_credit_notes.py
        "Mahnung\nSehr geehrte Frau Muster,\nzu unserer Rechnung 2026-17 haben wir keine Zahlung erhalten.": "reminder",
        "Zahlungserinnerung\nunsere Rechnung vom 01.03.2026 ist noch offen.": "reminder",
        "Payment reminder\nDear customer, our invoice 77 is overdue.": "reminder",
        "Gutschrift Nr. 5\nzur Rechnung 2026-17 schreiben wir Ihnen 20,00 EUR gut.": "credit_note",
        "Credit note 12\nfor invoice 77": "credit_note",
        "Finanzamt Musterstadt\nBescheid für 2025 über Einkommensteuer\nSehr geehrte Frau Muster,\nBerechnung der Steuer": "tax",
        "Einkommensteuerbescheid 2025\nSehr geehrter Herr Muster,": "tax",
        "Sicher & Gut Versicherung AG\nSehr geehrter Herr Muster,\nIhr Versicherungsvertrag Nr. 7 bleibt bestehen.": "insurance",
        "Your insurance policy\nDear Mr Smith,": "insurance",
        "Stadtwerke\nStromrechnung\nBei Zahlungsverzug erfolgt eine Mahnung." + " " * 1600 + "Mahnung": "invoice",
        "Rechnung 2026-17\nSehr geehrte Frau Muster,": "invoice",
        "Mietvertrag\nzwischen A und B": "contract",
        "Sehr geehrte Frau Muster,\nwir laden Sie ein.": "letter",
        "Verrechnung mit Ihrem Guthaben\nSehr geehrte Frau Muster,": "letter",
        "Entgeltabrechnung März 2026\nRechnung": "payslip",
    }
    for text, want in cases.items():
        assert doc_type_of(text) == want, (text[:40], doc_type_of(text))


# --- 6: what a person confirmed is never deleted by sync; reads do not write ----------------------------------------

def _cost_rows(doc_id: str) -> list:
    from sqlalchemy import select
    from app import db
    from app.objects import ObjectCost
    with db.SessionLocal() as s:
        return [(c.state, float(c.amount) if c.amount is not None else None, c.category, c.currency, c.period_from.isoformat()
                 if c.period_from else None, c.detached_at is not None) for c in s.scalars(select(ObjectCost).where(ObjectCost.document_id == doc_id))]


def _flat(client, name: str = "Wohnung") -> dict:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    return client.post(f"{API}/objects", json={"name": name, "kind_id": kind["id"], "area": 50}).json()


def _tagged(client, tag: str, text: str, amount: float, when: str = "2026-02-01") -> dict:
    d = upload(client, "x.pdf", pdf_with_text(text))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": amount, "currency": "EUR", "doc_date": when})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": [tag]})
    return d


def test_6_untagging_keeps_a_confirmed_cost_aside_and_tagging_again_brings_it_back(client):
    flat = _flat(client)
    url = f"{API}/objects/{flat['id']}"
    d = _tagged(client, "Wohnung", "Stromrechnung Betrag 300,00 EUR", 300)
    keep = _tagged(client, "Wohnung", "Wasser Betrag 100,00 EUR", 100)
    got = client.get(url).json()
    cost = next(c for c in got["costs"] if c["document_id"] == d["id"])
    other = next(c for c in got["costs"] if c["document_id"] == keep["id"])
    r = client.post(f"{API}/object-costs/{cost['id']}", json={"amount": 280, "category": "gas", "period_from": "2025-07-01",
                                                               "period_to": "2026-06-30", "state": "confirmed"})
    assert r.status_code == 200
    client.post(f"{API}/object-costs/{other['id']}", json={"category": "water", "state": "confirmed"})
    before = client.get(url).json()
    # the tag goes: the cost is kept, but neither shown nor counted
    client.post(f"{API}/documents/{d['id']}/tags", json={"remove": ["Wohnung"]})
    rows = _cost_rows(d["id"])
    assert rows == [("confirmed", 280.0, "gas", "EUR", "2025-07-01", True)], rows
    now = client.get(url).json()
    assert d["id"] not in {c["document_id"] for c in now["costs"]} and now["documents"] == 1
    assert now["table"]["totals"] == {"2026": 100.0} and "gas" not in now["table"]["categories"]
    assert next(o for o in client.get(f"{API}/objects").json()["items"] if o["id"] == flat["id"])["this_year"] in (100.0, None)
    # the tag comes back: the cost as it was
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Wohnung"]})
    assert _cost_rows(d["id"]) == [("confirmed", 280.0, "gas", "EUR", "2025-07-01", False)]
    again = client.get(url).json()
    assert again["table"] == before["table"] and _cost_by_doc(again, d["id"]) == _cost_by_doc(before, d["id"])


def _cost_by_doc(obj: dict, doc_id: str) -> dict:
    return next(c for c in obj["costs"] if c["document_id"] == doc_id)


def test_6_a_proposal_nobody_decided_on_goes_and_is_read_again(client):
    flat = _flat(client)
    d = _tagged(client, "Wohnung", "Stromrechnung Betrag 300,00 EUR", 300)
    ignored = _tagged(client, "Wohnung", "Vertrag Betrag 10,00 EUR", 10)
    got = client.get(f"{API}/objects/{flat['id']}").json()
    client.post(f"{API}/object-costs/{_cost_by_doc(got, ignored['id'])['id']}", json={"state": "ignored"})
    for doc in (d, ignored):
        client.post(f"{API}/documents/{doc['id']}/tags", json={"remove": ["Wohnung"]})
    assert _cost_rows(d["id"]) == [] and _cost_rows(ignored["id"])[0][0] == "ignored"  # "not a cost" is a decision too
    for doc in (d, ignored):
        client.post(f"{API}/documents/{doc['id']}/tags", json={"add": ["Wohnung"]})
    got = client.get(f"{API}/objects/{flat['id']}").json()
    assert _cost_by_doc(got, d["id"])["state"] == "proposed" and _cost_by_doc(got, ignored["id"])["state"] == "ignored"


def test_6_moving_a_document_away_and_back_keeps_its_confirmed_cost(client):
    flat = _flat(client)
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    d = _tagged(client, "Wohnung", "Stromrechnung Betrag 300,00 EUR", 300)
    cost = client.get(f"{API}/objects/{flat['id']}").json()["costs"][0]
    client.post(f"{API}/object-costs/{cost['id']}", json={"category": "electricity", "state": "confirmed"})
    home = client.get(f"{API}/documents/{d['id']}").json()["space_id"]
    client.post(f"{API}/documents/{d['id']}/move", json={"space_id": firm["id"]})
    assert _cost_rows(d["id"]) == [("confirmed", 300.0, "electricity", "EUR", "2026-02-01", True)]
    assert client.get(f"{API}/objects/{flat['id']}").json()["costs"] == []
    client.post(f"{API}/documents/{d['id']}/move", json={"space_id": home})
    assert _cost_rows(d["id"])[0][-1] is False
    assert client.get(f"{API}/objects/{flat['id']}").json()["table"]["totals"] == {"2026": 300.0}


def test_6_reading_objects_writes_nothing(client):
    from sqlalchemy import event
    from app import db
    flat = _flat(client)
    d = _tagged(client, "Wohnung", "Stromrechnung Betrag 300,00 EUR", 300)  # tagged: its cost is read now
    assert _cost_rows(d["id"])
    writes: list[str] = []

    def seen(conn, cursor, statement, params, context, executemany):
        if statement.lstrip().split()[0].upper() in ("INSERT", "UPDATE", "DELETE"):
            writes.append(statement[:60])
    event.listen(db.engine, "before_cursor_execute", seen)
    try:
        client.get(f"{API}/objects/{flat['id']}")
        client.get(f"{API}/objects")
        client.get(f"{API}/objects/{flat['id']}/export")
        client.post(f"{API}/documents/{d['id']}/tags", json={"remove": ["Wohnung"]})  # a change writes ...
        assert writes
        writes.clear()
        client.get(f"{API}/objects/{flat['id']}")  # ... the read after it does not
        client.get(f"{API}/objects")
    finally:
        event.remove(db.engine, "before_cursor_execute", seen)
    assert writes == [], writes


def test_6_a_cost_set_aside_survives_backup_and_restore(client, tmp_path):
    from app import backup, db, importer
    flat = _flat(client)
    d = _tagged(client, "Wohnung", "Stromrechnung Betrag 300,00 EUR", 300)
    cost = client.get(f"{API}/objects/{flat['id']}").json()["costs"][0]
    client.post(f"{API}/object-costs/{cost['id']}", json={"category": "electricity", "state": "confirmed"})
    client.post(f"{API}/documents/{d['id']}/tags", json={"remove": ["Wohnung"]})
    with db.SessionLocal() as s:
        root = backup.create(s, tmp_path / "set")
    from sqlalchemy import delete
    from app.objects import ObjectCost
    with db.SessionLocal() as s:
        s.execute(delete(ObjectCost))
        s.commit()
    with db.SessionLocal() as s:
        importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert _cost_rows(d["id"]) == [("confirmed", 300.0, "electricity", "EUR", "2026-02-01", True)]


def test_6_an_older_database_gets_the_new_column(tmp_path):
    from sqlalchemy import inspect, text
    from conftest import database_url
    from app import auth, db, models, objects, routing, sources  # noqa: F401
    eng = db.make_engine(database_url(tmp_path))
    db.migrate(eng)
    with eng.begin() as c:  # the state before this change: schema version 2 without object_cost.detached_at
        c.execute(text('ALTER TABLE "object_cost" DROP COLUMN "detached_at"'))
    assert "detached_at" not in {x["name"] for x in inspect(eng).get_columns("object_cost")}
    assert db.migrate(eng) == [] and db.schema_version(eng) == max(v for v, _, _ in db.MIGRATIONS)  # a nullable column, no numbered step
    assert "detached_at" in {x["name"] for x in inspect(eng).get_columns("object_cost")}
    eng.dispose()


# --- 7: retention is extended, never shortened, except by the correction --------------------------------------------

def test_7_document_update_only_moves_the_destroy_date_later(client):
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    url = f"{API}/documents/{d['id']}"
    assert client.patch(url, json={"clear": ["destroy_after"]}).status_code == 200  # nothing to clear: fine
    assert client.patch(url, json={"destroy_after": "2030-12-31"}).json()["destroy_after"] == "2030-12-31"  # the first date
    assert client.patch(url, json={"destroy_after": "2031-12-31"}).json()["destroy_after"] == "2031-12-31"  # later
    assert client.patch(url, json={"destroy_after": "2031-12-31", "title": "Gleich"}).status_code == 200  # the same
    for body in ({"destroy_after": "2030-01-01"}, {"clear": ["destroy_after"]}, {"title": "x", "clear": ["destroy_after", "note"]}):
        r = client.patch(url, json=body)
        assert r.status_code == 409 and r.json()["code"] == "retention_shorten", (body, r.text)
        assert r.json()["use"] == "document.retention" and "document.retention" in r.json()["detail"]
    got = client.get(url).json()
    assert got["destroy_after"] == "2031-12-31" and got["title"] == "Gleich"  # a refused change changes nothing


def test_7_the_correction_sets_it_earlier_or_removes_it_with_a_reason(client):
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    url = f"{API}/documents/{d['id']}"
    client.patch(url, json={"destroy_after": "2031-12-31"})
    assert client.post(f"{url}/retention", json={"destroy_after": "2028-12-31"}).status_code == 422  # no reason
    r = client.post(f"{url}/retention", json={"destroy_after": "2028-12-31", "reason": "Frist war falsch berechnet"})
    assert r.status_code == 200 and r.json()["destroy_after"] == "2028-12-31"
    assert client.post(f"{url}/retention", json={"destroy_after": None, "reason": "Original behalten"}).json()["destroy_after"] is None
    history = client.get(f"{API}/audit", params={"document_id": d["id"]}).json()["items"]
    assert [h["action"] for h in history].count("retention") == 2


def test_7_an_agent_only_proposes_the_correction(client):
    client.get(f"{API}/me")
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    url = f"{API}/documents/{d['id']}"
    client.patch(url, json={"destroy_after": "2031-12-31"})
    head = {"Authorization": f"Bearer {_agent_token()}"}
    r = client.patch(url, json={"destroy_after": "2027-01-01"}, headers=head)  # update: refused for agents too
    assert r.status_code == 409 and r.json()["code"] == "retention_shorten"
    assert client.patch(url, json={"destroy_after": "2032-12-31"}, headers=head).status_code == 200  # later: runs
    r = client.post(f"{url}/retention", json={"destroy_after": "2027-01-01", "reason": "Agent"}, headers=head)
    assert r.status_code == 202 and r.json()["status"] == "open"
    assert client.get(url).json()["destroy_after"] == "2032-12-31"
    proposal = r.json()["id"]
    assert client.post(f"{API}/proposals/{proposal}/decide", json={"accept": True}).status_code == 200  # a person confirms
    assert client.get(url).json()["destroy_after"] == "2027-01-01"


def test_7_the_paper_settings_never_shorten_a_date(client):
    from app import paper
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    client.patch(f"{API}/documents/{d['id']}", json={"destroy_after": "2040-12-31", "doc_date": "2026-01-01"})
    client.post(f"{API}/paper", json={**{k: v for k, v in client.get(f"{API}/paper").json().items()
                                          if k in paper.DEFAULTS}, "keep_years": 2})
    assert client.post(f"{API}/documents/{d['id']}/asn", json={}).json()["destroy_after"] == "2040-12-31"


def test_7_a_second_person_must_not_correct_it(client, multi):  # noqa: F811
    from test_spaces import login
    login(client, "p1")
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    client.patch(f"{API}/documents/{d['id']}", json={"destroy_after": "2031-12-31"})
    login(client, "p2")
    r = client.post(f"{API}/documents/{d['id']}/retention", json={"destroy_after": None, "reason": "fremd"})
    assert r.status_code in (403, 404)
    login(client, "p1")
    assert client.get(f"{API}/documents/{d['id']}").json()["destroy_after"] == "2031-12-31"


# --- 8: the CSV export and the restore's notes in the reader's language ----------------------------------------------

def _rows(text: str) -> list[list[str]]:
    import csv
    import io
    return list(csv.reader(io.StringIO(text), delimiter=";"))


def _flat_with_costs(client) -> dict:
    flat = _flat(client)
    for text, amount, cat in (("Stromrechnung Betrag 300,00 EUR", 300, "electricity"), ("Wasser Betrag 100,00 EUR", 100, "water")):
        d = _tagged(client, "Wohnung", text, amount)
        cost = _cost_by_doc(client.get(f"{API}/objects/{flat['id']}").json(), d["id"])
        client.post(f"{API}/object-costs/{cost['id']}", json={"category": cat, "state": "confirmed"})
    return flat


def test_8_the_csv_export_is_in_the_persons_language(client):
    flat = _flat_with_costs(client)
    assert client.post(f"{API}/account/language", json={"lang": "de"}).status_code == 200
    out = client.get(f"{API}/objects/{flat['id']}/export").json()
    rows = _rows(out["csv"])
    assert rows[0] == ["Kostenart", "2026"] and ["Strom", "300.0"] in rows and ["Wasser/Abwasser", "100.0"] in rows
    assert ["Summe", "400.0"] in rows and ["je m²", "8.0"] in rows and out["filename"].startswith("Wohnung_Tabelle_")
    detail = client.get(f"{API}/objects/{flat['id']}/export", params={"detail": True}).json()
    rows = _rows(detail["csv"])
    assert rows[0][:2] == ["Dokument-ID", "Titel"] and rows[0][-1] == "Status" and {r[-1] for r in rows[1:]} == {"bestätigt"}
    assert {r[4] for r in rows[1:]} == {"Strom", "Wasser/Abwasser"}
    client.post(f"{API}/account/language", json={"lang": "ja"})
    assert _rows(client.get(f"{API}/objects/{flat['id']}/export").json()["csv"])[0][0] == "費用区分"


def test_8_without_a_chosen_language_the_installation_language(client, monkeypatch):
    flat = _flat_with_costs(client)
    monkeypatch.setenv("DOCS_LANGUAGE", "fr")
    rows = _rows(client.get(f"{API}/objects/{flat['id']}/export").json()["csv"])
    assert rows[0][0] == "Catégorie de coût" and ["Électricité", "300.0"] in rows and ["Total", "400.0"] in rows
    monkeypatch.delenv("DOCS_LANGUAGE")
    rows = _rows(client.get(f"{API}/objects/{flat['id']}/export").json()["csv"])
    assert rows[0][0] == "Cost category" and ["Electricity", "300.0"] in rows


def test_8_categories_an_administrator_added_stay_as_written(client):
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    cats = [{"key": c["key"], "name": c["name"], "match": c["match"]} for c in kind["categories"]]
    client.post(f"{API}/object-kinds", json={"id": kind["id"], "name": kind["name"], "categories": [*cats, {"name": "Gartenpflege"}]})
    flat = _flat(client)
    d = _tagged(client, "Wohnung", "Gärtnerei Betrag 50,00 EUR", 50)
    cost = _cost_by_doc(client.get(f"{API}/objects/{flat['id']}").json(), d["id"])
    client.post(f"{API}/object-costs/{cost['id']}", json={"category": "gartenpflege", "state": "confirmed"})
    client.post(f"{API}/account/language", json={"lang": "it"})
    assert ["Gartenpflege", "50.0"] in _rows(client.get(f"{API}/objects/{flat['id']}/export").json()["csv"])


def test_8_the_server_words_are_the_apps_words():
    from app import objects
    loc = {lang: json.loads((ROOT / f"frontend/src/locales/{lang}.json").read_text(encoding="utf-8")) for lang in LANGS}
    app_key = {"category": "obCategory", "total": "obTotal", "per_m2": "obPerM2", "per_100km": "obPer100km", "km": "obKm",
               "title": "title", "period_from": "obFrom", "period_to": "obTo", "amount": "amount", "odometer": "obOdometer",
               "proposed": "obStateProposed", "confirmed": "obStateConfirmed", "ignored": "obStateIgnored"}
    for word, key in app_key.items():
        assert objects.CSV_WORDS[word] == {lang: loc[lang][key] for lang in LANGS}, word
    built_in = {key for k in objects.KINDS.values() for key, _, _ in k["categories"]}
    assert set(objects.CATEGORY_NAMES) == built_in
    for key in built_in:
        assert objects.CATEGORY_NAMES[key] == {lang: loc[lang][f"obCat_{key}"] for lang in LANGS}, key
    assert all(set(v) == set(LANGS) for v in objects.CSV_WORDS.values())


def test_8_every_restore_message_code_has_its_text_in_every_language():
    import re
    codes = set()
    for f in (ROOT / "backend/app").glob("*.py"):
        codes |= set(re.findall(r"""\bMsg\(\s*["']([a-z_]+)["']""", f.read_text(encoding="utf-8")))
    assert {"removed_back", "removed_there", "removed_written", "audit_kept", "row_not_restored", "doc_failed", "restarted",
            "failed"} <= codes
    for lang in LANGS:
        loc = json.loads((ROOT / f"frontend/src/locales/{lang}.json").read_text(encoding="utf-8"))
        assert not [c for c in codes if f"rs_{c}" not in loc], lang


def test_8_the_restore_job_reports_its_notes_and_errors_with_codes(client):
    import time
    upload(client, "brief.pdf", pdf_with_text("Brief"))
    name = client.post(f"{API}/backups", json={}).json()["name"]
    job = client.post(f"{API}/backups/{name}/restore").json()
    for _ in range(200):
        if job["state"] != "running":
            break
        time.sleep(0.05)
        job = client.get(f"{API}/import").json()
    assert job["state"] == "done", job
    codes = [n["code"] for n in job["notes"]]
    assert "audit_kept" in codes, job  # this installation keeps its own audit log
    note = job["notes"][codes.index("audit_kept")]
    assert note["args"] and note["text"] in job["message"]


def test_8_a_stopped_import_says_so_with_a_code(client):
    from app import db, importer, models as m
    with db.SessionLocal() as s:
        s.merge(m.Setting(key=importer.JOB_KEY, value={"state": "running", "label": "x", "message": ""}))
        s.commit()
        job = importer._load_job(s)
    assert job["state"] == "stopped" and job["notes"][0]["code"] == "restarted"
