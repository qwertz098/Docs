"""Possible duplicates (owner 2026-12-13: „und alles Offene dann auch noch umsetzen.“): "looks like …" for a second scan of
the same letter (very similar text) or the same correspondent, date and amount; never for monthly letters of one
template, never between documents made from each other's pages; a person marks "not a duplicate"; nothing is deleted."""
from conftest import pdf_with_text

API = "/api/v1"

LETTER = ("Stadtwerke Musterstadt GmbH Postfach 12 34 Musterstadt\nFrau Erika Mustermann Hauptstrasse 5 12345 Musterstadt\n"
          "Jahresabrechnung Strom fuer den Zeitraum vom 01.01.2026 bis 31.12.2026 Kundennummer 4711 0815 Vertragskonto 99 88 77\n"
          "Sehr geehrte Frau Mustermann, mit diesem Schreiben erhalten Sie Ihre Jahresabrechnung fuer Strom. Ihr Verbrauch betrug "
          "3.412 kWh. Daraus ergibt sich ein Gesamtbetrag von 1.234,56 EUR. Ihre geleisteten Abschlaege betragen 1.200,00 EUR. "
          "Der Restbetrag von 34,56 EUR wird am 15.02.2027 von Ihrem Konto abgebucht. Ihre neuen monatlichen Abschlaege betragen "
          "ab Maerz 105,00 EUR. Bei Fragen erreichen Sie uns montags bis freitags von 8 bis 18 Uhr unter der Rufnummer 0800 123 456. "
          "Mit freundlichen Gruessen Ihre Stadtwerke Musterstadt")


def upload(client, name, data, ctype="text/plain"):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)}).json()
    assert r["added"], r
    return r["added"][0]


def hints(client, doc_id):
    return client.get(f"{API}/documents/{doc_id}").json()["duplicates"]


def test_signature_and_similarity():
    from app import duplicates as dup
    a = dup.signature(LETTER)
    b = dup.signature(LETTER.replace("Verbrauch", "Verbrauoh").replace("Rufnummer", "Rufnurnmer"))  # two OCR slips
    c = dup.signature(LETTER.replace("1.234,56", "1.111,11").replace("3.412", "3.001").replace("2026", "2025").replace("34,56", "11,11")
                      .replace("15.02.2027", "15.02.2026"))  # next year's statement: same template
    assert a and b and c and len(a) == 256
    assert dup.similarity(a, b) >= dup.THRESHOLD
    assert dup.similarity(a, c) < dup.similarity(a, b)
    assert dup.signature("zu kurz für einen Vergleich") is None
    assert len(set(dup.bands(a))) == dup.BANDS


def test_second_scan_of_the_same_letter_is_a_hint_and_never_deleted(client):
    a = upload(client, "scan1.txt", LETTER.encode())
    b = upload(client, "scan2.txt", LETTER.replace("Verbrauch", "Verbrauoh").encode())
    other = upload(client, "anders.txt", b"Versicherung Police 4711 Kuendigung zum Jahresende mit freundlichen Gruessen")
    assert b["duplicates"][0]["id"] == a["id"] and b["duplicates"][0]["reason"] == "text" and b["duplicates"][0]["score"] >= 0.85
    assert [x["id"] for x in hints(client, a["id"])] == [b["id"]]
    assert hints(client, other["id"]) == []
    listed = client.get(f"{API}/documents", params={"duplicates": True}).json()
    assert {x["id"] for x in listed["items"]} == {a["id"], b["id"]} and listed["total"] == 2
    # "not a duplicate": gone on both, and it stays gone when the document is looked at again
    r = client.post(f"{API}/documents/{b['id']}/not-duplicate", json={"other_id": a["id"]}).json()
    assert r["duplicates"] == [] and hints(client, a["id"]) == []
    client.post(f"{API}/documents/{b['id']}/reread")
    assert hints(client, b["id"]) == [] and client.get(f"{API}/documents", params={"duplicates": True}).json()["total"] == 0
    assert client.post(f"{API}/documents/{b['id']}/not-duplicate", json={"other_id": a["id"], "undo": True}).json()["duplicates"][0]["id"] == a["id"]
    acts = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": b["id"]}).json()["items"]]
    assert acts.count("not_duplicate") == 2
    # one goes to the trash (by a person): the hint goes with it; both documents still exist
    client.delete(f"{API}/documents/{a['id']}")
    assert hints(client, b["id"]) == [] and client.get(f"{API}/documents", params={"duplicates": True}).json()["total"] == 0
    client.post(f"{API}/documents/{a['id']}/restore")
    assert hints(client, b["id"])[0]["id"] == a["id"]
    assert client.post(f"{API}/documents/{b['id']}/not-duplicate", json={"other_id": other["id"]}).json()["code"] == "not_found"


def test_letters_of_one_template_are_not_duplicates(client):
    a = upload(client, "2026.txt", LETTER.encode())
    nxt = LETTER.replace("2026", "2025").replace("1.234,56", "1.199,00").replace("34,56", "-1,00").replace("3.412", "3.380")
    b = upload(client, "2025.txt", nxt.encode())
    assert b["duplicates"] == [] and hints(client, a["id"]) == []
    # very similar text, but the dates set on them differ: not a duplicate either
    c = upload(client, "copy.txt", (LETTER + " Seite 2").encode())
    assert hints(client, c["id"])[0]["id"] == a["id"]
    client.patch(f"{API}/documents/{a['id']}", json={"doc_date": "2026-12-01"})
    client.patch(f"{API}/documents/{c['id']}", json={"doc_date": "2025-12-01"})
    assert hints(client, c["id"]) == []


def test_same_correspondent_date_and_amount(client):
    a = upload(client, "a.pdf", pdf_with_text("Kurzer Brief A"), "application/pdf")
    b = upload(client, "b.pdf", pdf_with_text("Anderer Text B"), "application/pdf")
    for x in (a, b):
        client.patch(f"{API}/documents/{x['id']}", json={"correspondent": "Hausverwaltung Meier", "doc_date": "2026-11-03", "amount": 450.0})
    h = hints(client, b["id"])
    assert h[0]["id"] == a["id"] and h[0]["reason"] == "facts"
    client.patch(f"{API}/documents/{b['id']}", json={"amount": 451.0})
    assert hints(client, b["id"]) == [] and hints(client, a["id"]) == []


def test_documents_made_from_each_others_pages_are_not_duplicates(client):
    from test_page_tools import _join
    a = upload(client, "a.pdf", _join(pdf_with_text(LETTER[:400] + "\n" + LETTER[400:]), pdf_with_text("Anlage")), "application/pdf")
    m = client.post(f"{API}/documents/merge", json={"ids": [a["id"]], "pages": [{"id": a["id"], "page": 1}]}).json()
    assert m["text"] and hints(client, m["id"]) == [] and hints(client, a["id"]) == []


def test_backfill_finds_older_documents(client):
    from sqlalchemy import delete
    from app import db, duplicates
    a = upload(client, "1.txt", LETTER.encode())
    b = upload(client, "2.txt", (LETTER + " Anlage").encode())
    with db.SessionLocal() as s:
        for t in (duplicates.NearDuplicate, duplicates.DocBand, duplicates.DocSignature):
            s.execute(delete(t))
        s.commit()
    assert hints(client, a["id"]) == []
    with db.SessionLocal() as s:
        assert duplicates.backfill(s) >= 2
        assert duplicates.backfill(s) == 0
    assert hints(client, a["id"])[0]["id"] == b["id"]
