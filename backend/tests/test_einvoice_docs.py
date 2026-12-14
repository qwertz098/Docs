"""E-invoices kept as documents (Paperless-ngx comparison, item 4): the structured data of an XRechnung (XML) or a
ZUGFeRD/Factur-X PDF fills the recognised fields as "found" suggestions, a pure XML invoice gets a readable text and the
view document.einvoice, objects take the structured amounts, and nothing of it trains the text learning wrongly. Every
company, VAT ID, IBAN and number here is invented (the IBANs are well-known test IBANs)."""
from conftest import pdf_with_text
from test_core import API, upload
from test_einvoice import CII, UBL, _zugferd

FR = {"Accept-Language": "fr-FR,fr;q=0.9"}


def _sug(d: dict, key: str):
    s = d["suggestions"].get(key)
    return (s["value"], s["source"], s["check"]) if s else None


def test_an_xrechnung_fills_the_recognised_fields_and_reads_as_a_table(client):
    d = upload(client, "xrechnung.xml", CII, "application/xml")
    assert d["fields"]["_einvoice"]["format"] == "cii" and d["fields"]["_einvoice"]["embedded"] is False
    assert d["text_source"] == "einvoice" and "<" not in d["text"] and "Kugelventil DN25" in d["text"] and "RE-2026-0815" in d["text"]
    assert "Beispiel Technik" not in d["text"]  # the buyer (the reader on every invoice) teaches nothing
    want = {"invoice_number": "RE-2026-0815", "doc_date": "2026-12-01", "due_date": "2026-12-31", "amount": 119.0, "currency": "EUR",
            "net_amount": 100.0, "tax_amount": 19.0, "correspondent": "Muster Armaturen GmbH", "vat_id": "DE123456789",
            "iban": "DE02120300000000202051", "buyer_reference": "04011000-12345-34", "order_reference": "B-2026-0042", "doc_type": "invoice"}
    for k, v in want.items():
        assert _sug(d, k) == (v, "einvoice", "found"), k
    view = client.get(f"{API}/documents/{d['id']}/einvoice").json()
    assert view["embedded"] is False and view["result"]["number"] == "RE-2026-0815" and view["result"]["lines"][0]["text"] == "Kugelventil DN25"
    assert view["warnings"] == [] and view["warning_codes"] == []
    # taken over: the values a column has go there, the others into the document's own fields
    got = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": list(want)}).json()
    assert got["amount"] == 119.0 and got["currency"] == "EUR" and got["doc_date"] == "2026-12-01" and got["doc_type"] == "invoice"
    assert got["correspondent"] == "Muster Armaturen GmbH"
    assert {k: got["fields"][k] for k in ("invoice_number", "vat_id", "iban", "net_amount", "tax_amount", "order_reference")} == \
        {"invoice_number": "RE-2026-0815", "vat_id": "DE123456789", "iban": "DE02120300000000202051", "net_amount": 100.0, "tax_amount": 19.0,
         "order_reference": "B-2026-0042"}


def test_warnings_in_the_readers_language_and_a_credit_note(client):
    d = upload(client, "u.xml", UBL, "application/xml")
    view = client.get(f"{API}/documents/{d['id']}/einvoice", headers=FR).json()
    assert view["warning_codes"] == ["sum_mismatch"] and view["warnings"] == ["Le montant HT plus la TVA ne donne pas le montant TTC."]
    assert d["fields"]["_einvoice"]["warnings"] == ["sum_mismatch"]
    credit = (UBL.replace(b"<Invoice xmlns=\"urn:oasis:names:specification:ubl:schema:xsd:Invoice-2\"",
                          b"<CreditNote xmlns=\"urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2\"")
              .replace(b"</Invoice>", b"</CreditNote>").replace(b"InvoiceTypeCode>380</cbc:InvoiceTypeCode", b"CreditNoteTypeCode>381</cbc:CreditNoteTypeCode")
              .replace(b"cac:InvoiceLine", b"cac:CreditNoteLine").replace(b"cbc:InvoicedQuantity", b"cbc:CreditedQuantity"))
    c = upload(client, "gutschrift.xml", credit, "application/xml")
    assert _sug(c, "doc_type") == ("credit_note", "einvoice", "found") and _sug(c, "amount") == (1220.94, "einvoice", "found")


def test_a_zugferd_pdf_structured_data_beats_the_text_rules(client):
    pdf = _zugferd(CII)
    d = upload(client, "rechnung.pdf", pdf)
    assert d["fields"]["_einvoice"]["embedded"] is True and d["text_source"] != "einvoice" and "Rechnung RE-2026-0815" in d["text"]
    assert _sug(d, "invoice_number") == ("RE-2026-0815", "einvoice", "found") and _sug(d, "correspondent")[0] == "Muster Armaturen GmbH"
    assert client.get(f"{API}/documents/{d['id']}/einvoice").json()["embedded"] is True
    # a plain PDF is no e-invoice
    p = upload(client, "brief.pdf", pdf_with_text("Rechnung Nr. 4711\nGesamtbetrag 12,00 EUR"))
    assert "_einvoice" not in p["fields"] and _sug(p, "invoice_number")[1] == "rules"
    r = client.get(f"{API}/documents/{p['id']}/einvoice")
    assert r.status_code == 404 and r.json()["code"] == "not_einvoice"


def test_values_a_person_set_stay(client):
    d = upload(client, "xrechnung.xml", CII, "application/xml")
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 120.5, "correspondent": "Armaturen Muster", "fields": {"iban": "DE89370400440532013000"}})
    again = client.post(f"{API}/documents/{d['id']}/reread").json()
    assert again["amount"] == 120.5 and again["correspondent"] == "Armaturen Muster" and again["fields"]["iban"] == "DE89370400440532013000"
    assert _sug(again, "amount") == (119.0, "einvoice", "found")  # still offered, never applied by itself
    # an existing correspondent of the seller's name is taken as it is written
    client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "MUSTER Armaturen GmbH"})
    other = upload(client, "zweite.xml", CII.replace(b"RE-2026-0815", b"RE-2026-0816"), "application/xml")
    assert other["suggestions"]["correspondent"]["value"] == "MUSTER Armaturen GmbH" and other["suggestions"]["correspondent"]["existing"]


def test_a_new_version_that_is_no_einvoice_drops_the_data(client):
    d = upload(client, "xrechnung.xml", CII, "application/xml")
    r = client.post(f"{API}/documents/{d['id']}/versions", files={"file": ("brief.pdf", pdf_with_text("Ein Brief ohne Rechnung"), "application/pdf")})
    assert r.status_code == 200, r.text
    doc = client.get(f"{API}/documents/{d['id']}").json()
    assert "_einvoice" not in doc["fields"] and not any((v or {}).get("source") == "einvoice" for v in doc["suggestions"].values() if isinstance(v, dict))


def test_amounts_that_are_no_numbers(client):
    bad = CII.replace(b"<ram:GrandTotalAmount>119.00<", b"<ram:GrandTotalAmount>1_19<")
    d = upload(client, "x.xml", bad, "application/xml")
    inv = d["fields"]["_einvoice"]
    assert inv["warnings"][0] == "bad_amount" and inv["bad_amounts"] == ["totals.gross"] and inv["gross"] is None
    assert _sug(d, "amount") == (119.0, "einvoice", "found")  # the amount due stands in for the missing gross amount
    view = client.get(f"{API}/documents/{d['id']}/einvoice", headers={"Accept-Language": "de"}).json()
    assert view["warnings"][0] == "Ein Betrag ist keine Zahl und wurde weggelassen." and view["result"]["confidence"] == 0.5


def test_object_costs_take_the_structured_amounts(client):
    kinds = {k["code"]: k for k in client.get(f"{API}/object-kinds").json()["items"]}
    house = client.post(f"{API}/objects", json={"name": "Haus Lindenweg", "kind_id": kinds["property"]["id"]}).json()
    inv = upload(client, "rechnung.pdf", _zugferd(CII))  # the PDF's text says no amount: the e-invoice does
    credit = upload(client, "gutschrift.xml", CII.replace(b"<ram:TypeCode>380</ram:TypeCode>", b"<ram:TypeCode>381</ram:TypeCode>")
                    .replace(b"RE-2026-0815", b"GS-2026-0003"), "application/xml")
    for d in (inv, credit):
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": [house["tag"]]})
    got = client.get(f"{API}/objects/{house['id']}").json()
    costs = {c["document_id"]: c for c in got["costs"]}
    assert costs[inv["id"]]["amount"] == 119.0 and costs[inv["id"]]["currency"] == "EUR"
    assert costs[credit["id"]]["amount"] == -119.0  # a credit note lowers the costs
