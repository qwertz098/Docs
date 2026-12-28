"""Links by cited reference numbers (decision 2026-12-28, item 7): a document whose text cites the invoice number, a
custom text field value or the ASN of another document of its space gets the suggestion „refers to"; accepted it is a
document link on both, declined it is never proposed again; both orders of arrival; never across spaces; plain numbers
without a label are no reference."""
from conftest import pdf_with_text
from test_core import API, upload
from test_groups import login


def run_job():
    from app import db, refs
    with db.SessionLocal() as session:
        while refs.backfill(session):
            pass


def doc(client, name, text, **patch):
    d = upload(client, f"{name}.pdf", pdf_with_text(text))
    if patch:
        r = client.patch(f"{API}/documents/{d['id']}", json=patch)
        assert r.status_code == 200, r.text
    return d["id"]


def links(client, i):
    r = client.get(f"{API}/documents/{i}/links")
    assert r.status_code == 200, r.text
    return r.json()


def test_cited(client):
    from app import db, refs
    text = ("Mahnung\nIhre Rechnungsnummer: RE-2025-0042 vom 12.03.2025\nKundennummer K 4711\nIhr Zeichen: AZ 12/345\n"
            "Bestell-Nr. 900-1234 · Invoice no. INV/77/2025 · Your ref. ABC-778899\nPLZ 12345, Tel. 0221 123456, Betrag 1.234,56\n"
            "Siehe auch Vorgang XQ-55-ZZ und ASN 00012")
    with db.SessionLocal() as session:
        found = refs.cited(session, text, None)
    shown = {v[1] for v in found.values()}
    assert {"RE-2025-0042", "K 4711", "4711", "AZ 12/345", "12/345", "900-1234", "INV/77/2025", "ABC-778899", "XQ-55-ZZ"} <= shown
    assert not {"12345", "123456", "12.03.2025", "1.234,56"} & shown  # plain numbers, dates and amounts without a label
    assert any(k.startswith("asn") for k in found)


def test_a_reminder_refers_to_its_invoice_accept_and_unlink(client):
    inv = doc(client, "rechnung", "Rechnung Stadtwerke Beispielstadt\nBetrag 120,00 EUR", fields={"invoice_number": "RE-2025-0042"})
    rem = doc(client, "mahnung", "Zahlungserinnerung\nzu unserer Rechnung Nr. RE 2025 0042 ist noch offen.")
    other = doc(client, "anderes", "Ein Brief ohne Nummer.")
    run_job()
    sug = links(client, rem)["suggested"]
    assert [(x["kind"], x["id"], x["what"]) for x in sug] == [("refers_to", inv, "invoice_number")]
    assert [(x["kind"], x["id"]) for x in links(client, inv)["suggested"]] == [("referred_by", rem)]
    assert links(client, other)["suggested"] == []
    r = client.post(f"{API}/documents/{inv}/link-suggestions", json={"other_id": rem, "accept": True})
    assert r.status_code == 200, r.text
    assert [(x["kind"], x["id"]) for x in links(client, rem)["items"]] == [("refers_to", inv)]
    assert [(x["kind"], x["id"]) for x in links(client, inv)["items"]] == [("referred_by", rem)]
    assert links(client, rem)["suggested"] == []
    assert client.post(f"{API}/documents/{rem}/link-suggestions", json={"other_id": inv, "accept": True}).status_code == 404
    assert client.post(f"{API}/documents/{rem}/unlink", json={"other_id": inv}).status_code == 200
    assert links(client, rem)["items"] == []
    client.post(f"{API}/link-suggestions/rescan", json={})
    run_job()
    assert links(client, rem)["suggested"] == []  # removed by a person: not proposed again


def test_a_recognised_number_of_the_reminder_does_not_hide_the_invoice(client):
    """Recognition suggests „RE-2026-0815" as the reminder's own invoice number (its text says „Rechnungsnummer"); the
    invoice has it set: the reminder still refers to the invoice, in both orders of arrival."""
    inv = doc(client, "rechnung", "Rechnung Stadtwerke Betrag 120,00 EUR", fields={"invoice_number": "RE-2026-0815"})
    rem = doc(client, "mahnung", "Zahlungserinnerung\nzu unserer Rechnungsnummer RE-2026-0815 ist noch offen.")
    run_job()
    assert [(x["kind"], x["id"]) for x in links(client, rem)["suggested"]] == [("refers_to", inv)]
    rem2 = doc(client, "mahnung2", "Zweite Mahnung\nRechnungsnummer RE-2026-0999 offen.")
    inv2 = doc(client, "rechnung2", "Rechnung Gas")
    run_job()
    assert links(client, rem2)["suggested"] == []  # both only recognised: nothing
    client.patch(f"{API}/documents/{inv2}", json={"fields": {"invoice_number": "RE-2026-0999"}})
    run_job()
    assert [(x["kind"], x["id"]) for x in links(client, rem2)["suggested"]] == [("refers_to", inv2)]
    # an invoice on the stack whose number is only recognised still counts, being an invoice
    inv3 = doc(client, "rechnung3", "Rechnung Nr. RE-2026-1234 Wasser", doc_type="invoice")
    rem3 = doc(client, "mahnung3", "Mahnung: Rechnungsnummer RE-2026-1234 ist offen.", doc_type="reminder")
    run_job()
    assert [(x["kind"], x["id"]) for x in links(client, rem3)["suggested"]] == [("refers_to", inv3)]


def test_the_number_arrives_after_the_citing_document_and_decline(client):
    reply = doc(client, "antwort", "Sehr geehrte Damen und Herren,\nIhr Zeichen: AZ 12/345\nwir widersprechen.")
    run_job()
    assert links(client, reply)["suggested"] == []
    letter = doc(client, "bescheid", "Bescheid der Behörde")
    f = client.post(f"{API}/fields", json={"name": "Aktenzeichen", "type": "text"}).json()
    assert client.post(f"{API}/documents/{letter}/fields", json={"values": {f["id"]: "AZ 12/345"}}).status_code == 200
    run_job()
    assert [(x["kind"], x["id"], x["what"]) for x in links(client, reply)["suggested"]] == [("refers_to", letter, "field:Aktenzeichen")]
    assert client.post(f"{API}/documents/{reply}/link-suggestions", json={"other_id": letter, "accept": False}).status_code == 200
    client.post(f"{API}/link-suggestions/rescan", json={})
    run_job()
    assert links(client, reply)["suggested"] == [] and links(client, reply)["items"] == []


def test_asn_and_the_own_number_is_no_reference(client):
    paper = doc(client, "vertrag", "Mietvertrag Wohnung")
    r = client.post(f"{API}/documents/{paper}/asn", json={})
    assert r.status_code == 200, r.text
    label = r.json().get("asn_label") or f"ASN {r.json()['asn']:05d}"
    note = doc(client, "notiz", f"Notiz: das Original liegt unter {label} im Ordner.")
    own = doc(client, "selbst", "Rechnung Nr. RE-77-2026 über Reparatur", fields={"invoice_number": "RE-77-2026"})
    run_job()
    assert [x["id"] for x in links(client, note)["suggested"]] == [paper]
    assert links(client, own)["suggested"] == []  # an invoice names its own number


def test_never_across_spaces(client, people):
    login(client, "bob")
    bob = doc(client, "bob", "Rechnung von Bob", fields={"invoice_number": "BOB-2025-1"})
    login(client, "anna")
    anna = doc(client, "anna", "Mahnung zur Rechnungsnummer BOB-2025-1")
    run_job()
    assert links(client, anna)["suggested"] == []
    assert client.post(f"{API}/documents/{anna}/link-suggestions", json={"other_id": bob, "accept": True}).status_code in (403, 404)
