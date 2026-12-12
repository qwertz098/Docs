"""Sixth review: regressions for its findings (numbers as in the review)."""
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload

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
    have = {"invoice", "contract", "letter", "receipt", "insurance", "tax", "payslip", "statement", "other"}
    from app.masterdata import DOC_TYPES
    assert {c for c, _ in DOC_TYPES} == have  # no type for reminders or credit notes: the rules suggest none
    cases = {
        "Mahnung\nSehr geehrte Frau Muster,\nzu unserer Rechnung 2026-17 haben wir keine Zahlung erhalten.": None,
        "Zahlungserinnerung\nunsere Rechnung vom 01.03.2026 ist noch offen.": None,
        "Payment reminder\nDear customer, our invoice 77 is overdue.": None,
        "Gutschrift Nr. 5\nzur Rechnung 2026-17 schreiben wir Ihnen 20,00 EUR gut.": None,
        "Credit note 12\nfor invoice 77": None,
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
