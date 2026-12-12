"""Payment reminders and credit notes as document types (owner 2026-12-12: „Belegaeten ok“): seeded for new and existing
installations without doubling a person's own type, recognised by the rules, mapped to a person's own type, counted
sensibly by objects (a credit note negative, a reminder without amount), and kept by backup and restore."""
from sqlalchemy import func, select

from test_core import API, upload
from test_review5 import _backup, _started_install


def _doc(client, name: str, text: str) -> dict:
    return client.get(f"{API}/documents/{upload(client, name, text.encode(), 'text/plain')['id']}").json()


def _types(client) -> dict[str, dict]:
    return {t["code"]: t for t in client.get(f"{API}/doc-types").json()["items"]}


# --- recognition -----------------------------------------------------------------------------------------------------

def test_reminders_and_credit_notes_in_seven_languages_and_the_guards():
    from app.suggest import doc_type_of
    cases = {
        # payment reminders: at the start of a line near the top, with or without "Betreff:" and an ordinal
        "Mahnung\nSehr geehrte Frau Muster,\nzu unserer Rechnung 2026-17 haben wir keine Zahlung erhalten.": "reminder",
        "Zahlungserinnerung\nunsere Rechnung vom 01.03.2026 ist noch offen.": "reminder",
        "Stadtwerke\nBetreff: 2. Mahnung zur Rechnung 4711\nBitte zahlen Sie.": "reminder",
        "Letzte Mahnung vor Übergabe an das Inkasso\nRechnung 77": "reminder",
        "Kundennummer: 4711\nRechnungsnummer: RE-2026-77\nBerlin, 03.12.2026\n\nMahnung\n\nleider haben wir für die Rechnung": "reminder",
        "Payment reminder\nDear customer, our invoice 77 is overdue.": "reminder",
        "Final reminder\nInvoice 77 of 1 March is still unpaid.": "reminder",
        "Subject: Second reminder – invoice 77\nDear Mr Smith,": "reminder",
        "Objet : Rappel de paiement\nFacture n° 12": "reminder",
        "1er rappel\nFacture QR 2026-5 du 3 mars": "reminder",
        "Relance facture 2026-5\nMadame, Monsieur,": "reminder",
        "Oggetto: Sollecito di pagamento\nFattura n. 44": "reminder",
        "Primo sollecito\nGentile cliente,": "reminder",
        "Recordatorio de pago\nFactura 2026/88 vencida": "reminder",
        "督促状\n請求書番号 77": "reminder",
        # credit notes
        "Gutschrift Nr. 5\nzur Rechnung 2026-17 schreiben wir Ihnen 20,00 EUR gut.": "credit_note",
        "Credit note 12\nfor invoice 77": "credit_note",
        "Credit memo CM-4\nRefund for returned goods": "credit_note",
        "Avoir n° 2026-3\nsur facture 2026-1": "credit_note",
        "Nota di credito n. 7\nStorno parziale fattura 12": "credit_note",
        "Nota de crédito 2026/4\nAnulación parcial": "credit_note",
        "Stornorechnung 2026-17\nzur Rechnung 2026-16": "credit_note",
        "Rechnungskorrektur zu Rechnung 2026-17\nDen Betrag von 20,00 EUR schreiben wir Ihrem Kundenkonto gut. Gutschrift": "credit_note",
        # guards: small print, far down, a bare word, an invoice heading first, a bank statement, a correction that charges
        "Stadtwerke\nStromrechnung\nBei Zahlungsverzug erfolgt eine Mahnung." + " " * 1600 + "Mahnung": "invoice",
        "Reminder: your appointment on 3 March\nDear Mr Smith,": "letter",
        "Rappel de vos rendez-vous\nMadame,": None,
        "Rechnung Nr. 2026-17\nStrom Dezember 80,00\nGutschrift aus Vormonat -3,00\nGesamt 77,00": "invoice",
        "Kontoauszug Nr. 12/2026\nGutschrift SEPA Gehalt 2.000,00\nLastschrift Miete -900,00": None,
        "Rechnungskorrektur zu Rechnung 2026-17\nNachberechnung Arbeitszeit, Gesamt 40,00 EUR": "invoice",
        "Avoir et quitter\nTexte libre": None,
        # unchanged
        "Rechnung 2026-17\nSehr geehrte Frau Muster,": "invoice",
        "Entgeltabrechnung März 2026\nRechnung": "payslip",
        "Verrechnung mit Ihrem Guthaben\nSehr geehrte Frau Muster,": "letter",
    }
    wrong = {text[:50]: (doc_type_of(text), want) for text, want in cases.items() if doc_type_of(text) != want}
    assert not wrong, wrong


def test_a_credit_note_amount_is_what_it_credits():
    from app.suggest import rules
    got = rules("Gutschrift Nr. 5\nZwischensumme -16,81 EUR\nMwSt -3,19 EUR\nGesamt -20,00 EUR\n")
    assert (got["doc_type"], got["amount"], got["currency"]) == ("credit_note", 20.0, "EUR")
    assert rules("Gutschrift Nr. 6\nGutschriftsbetrag 35,50 EUR\n")["amount"] == 35.5
    assert rules("Rechnung 7\nRabatt -5,00\nGesamt 95,00 EUR\n")["amount"] == 95.0  # invoices as before


# --- seeding and a person's own type ----------------------------------------------------------------------------------

def test_new_installation_has_both_types_and_a_start_adds_missing_ones(client):
    from app import db, masterdata, models as m
    have = _types(client)
    assert have["reminder"]["name"] == "Payment reminder" and have["credit_note"]["name"] == "Credit note"
    with db.SessionLocal() as s:  # an installation of before: without the two types
        s.execute(m.DocType.__table__.delete().where(m.DocType.code.in_(["reminder", "credit_note"])))
        s.commit()
        masterdata.seed(s)
        masterdata.seed(s)  # every start: never twice
        assert s.scalar(select(func.count()).select_from(m.DocType).where(m.DocType.code.in_(["reminder", "credit_note"]))) == 2


def test_a_persons_own_type_is_kept_and_used(client):
    from app import db, masterdata, models as m
    with db.SessionLocal() as s:  # an installation of before, where the person made "Mahnung" and "Avoir" themselves
        s.execute(m.DocType.__table__.delete().where(m.DocType.code.in_(["reminder", "credit_note"])))
        s.commit()
    own = client.post(f"{API}/doc-types", json={"name": "Mahnung", "match": "", "matching": "none"}).json()
    client.post(f"{API}/doc-types", json={"name": "Avoir"})
    with db.SessionLocal() as s:
        masterdata.seed(s)
    have = _types(client)
    assert "reminder" not in have and "credit_note" not in have, "not doubled"
    assert have["mahnung"]["name"] == "Mahnung" and have["mahnung"]["matching"] == "none", "left as the person made it"
    d = _doc(client, "m.txt", "Mahnung\nzu unserer Rechnung 2026-17 haben wir keine Zahlung erhalten.\n")
    assert d["suggestions"]["doc_type"]["value"] == "mahnung"
    c = _doc(client, "g.txt", "Avoir n° 7\nsur facture 12\nTotal 20,00 EUR\n")
    assert c["suggestions"]["doc_type"]["value"] == "avoir"
    # the code "reminder" (an agent, a workflow, an older suggestion) goes to the person's type, no new one
    r = client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "reminder"}).json()
    assert r["doc_type"] == "mahnung" and own["code"] == "mahnung"
    assert set(_types(client)) == set(have)


def test_a_reminder_heading_beats_words_learned_from_the_senders_invoices(client):
    for n in range(4):
        d = _doc(client, f"r{n}.txt", f"Funkwelle Mobil GmbH\nIhre Mobilfunkrechnung {n}\nRufnummer 0170 555{n} Tarif Flatrate Roaming\n"
                                      f"Vertragskonto MF-{n}21 Mobilfunkvertrag Datenvolumen\nGesamt 2{n},00 EUR\n")
        client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "invoice"})
    d = _doc(client, "m.txt", "Funkwelle Mobil GmbH\nMahnung\nIhre Mobilfunkrechnung 3\nRufnummer 0170 5553 Tarif Flatrate Roaming\n"
                              "Vertragskonto MF-321 Mobilfunkvertrag Datenvolumen\nGesamt 23,00 EUR\n")
    assert d["suggestions"]["doc_type"]["value"] == "reminder"
    i = _doc(client, "i.txt", "Funkwelle Mobil GmbH\nIhre Mobilfunkrechnung 9\nRufnummer 0170 5559 Tarif Flatrate Roaming\n"
                              "Vertragskonto MF-921 Mobilfunkvertrag Datenvolumen\nGesamt 29,00 EUR\n")
    assert i["suggestions"]["doc_type"]["value"] == "invoice"


def test_paperless_names_go_to_the_built_in_types(client):
    from app import db, importer
    with db.SessionLocal() as s:
        assert importer._doc_type(s, "Mahnung").code == "reminder"
        assert importer._doc_type(s, "Gutschrift").code == "credit_note"
        assert importer._doc_type(s, "Kontoauszug").code == "kontoauszug"


# --- objects ------------------------------------------------------------------------------------------------------------

def _flat(client) -> dict:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    return client.post(f"{API}/objects", json={"name": "Ferienwohnung", "kind_id": kind["id"]}).json()


def _cost(client, flat: dict, doc_id: str) -> dict:
    return next(c for c in client.get(f"{API}/objects/{flat['id']}").json()["costs"] if c["document_id"] == doc_id)


def test_objects_count_a_credit_note_negative_and_take_no_amount_from_a_reminder(client):
    flat = _flat(client)
    inv = _doc(client, "w.txt", "Rechnung 2025-4\nWasser Abrechnung 2025\nGesamt 100,00 EUR\n")
    cn = _doc(client, "g.txt", "Gutschrift Nr. 5\nWasser Abrechnung 2025\nGesamt -20,00 EUR\n")
    rem = _doc(client, "m.txt", "2. Mahnung\nWasser Abrechnung 2025, Rechnung 2025-4\nGesamt 100,00 EUR\n")
    for d in (inv, cn, rem):
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Ferienwohnung"]})
    c_inv, c_cn, c_rem = (_cost(client, flat, d["id"]) for d in (inv, cn, rem))
    assert c_inv["amount"] == 100.0 and (c_inv["suggested"] or {}).get("doc_type") is None
    assert c_cn["amount"] == -20.0 and c_cn["suggested"]["doc_type"] == "credit_note"
    assert c_rem["amount"] is None and c_rem["suggested"]["doc_type"] == "reminder"
    for c in (c_inv, c_cn):
        assert client.post(f"{API}/object-costs/{c['id']}", json={"category": "water", "state": "confirmed",
                                                                 "period_from": "2025-01-01", "period_to": "2025-12-31"}).status_code == 200
    assert client.post(f"{API}/object-costs/{c_rem['id']}", json={"state": "ignored"}).status_code == 200
    table = client.get(f"{API}/objects/{flat['id']}").json()["table"]
    assert table["totals"]["2025"] == 80.0


def test_an_open_proposal_follows_the_type_a_person_sets(client):
    flat = _flat(client)
    d = _doc(client, "x.txt", "Wasser Abrechnung 2025\nBetrag 30,00 EUR\n")
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Ferienwohnung"]})
    assert _cost(client, flat, d["id"])["amount"] == 30.0
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "credit_note"})
    c = _cost(client, flat, d["id"])
    assert c["amount"] == -30.0 and c["suggested"]["doc_type"] == "credit_note"
    assert client.post(f"{API}/object-costs/{c['id']}", json={"category": "water", "state": "confirmed"}).status_code == 200
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "invoice"})
    assert _cost(client, flat, d["id"])["amount"] == -30.0, "what a person confirmed stays"


# --- backup and restore -----------------------------------------------------------------------------------------------

def test_restore_matches_the_types_by_code(client, tmp_path, monkeypatch):
    from app import db, importer, models as m
    d = _doc(client, "m.txt", "Mahnung\nRechnung 4711\n")
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "reminder"})
    c = _doc(client, "g.txt", "Gutschrift 5\n")
    client.patch(f"{API}/documents/{c['id']}", json={"doc_type": "credit_note"})
    with db.SessionLocal() as s:
        s.execute(m.DocType.__table__.update().where(m.DocType.code == "reminder").values(name="Mahnungen"))  # renamed by the person
        s.commit()
        count = s.scalar(select(func.count()).select_from(m.DocType))
    root = _backup(client, tmp_path, monkeypatch)
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert res.errors == [] and res.new == 2, res
    with db.SessionLocal() as s:
        assert s.scalar(select(func.count()).select_from(m.DocType)) == count, "matched by code, not doubled"
        rem = s.scalars(select(m.DocType).where(m.DocType.code == "reminder")).one()
        assert rem.name == "Mahnungen"  # a new installation takes the set's values
        assert {x.doc_type.code for x in s.scalars(select(m.Document))} == {"reminder", "credit_note"}


def test_restore_of_an_older_set_with_an_own_mahnung_type(client, tmp_path, monkeypatch):
    from app import db, importer, models as m
    with db.SessionLocal() as s:  # a set made before 2026-12-12: no built-in types, the person's own "Mahnung"
        s.execute(m.DocType.__table__.delete().where(m.DocType.code.in_(["reminder", "credit_note"])))
        s.commit()
    client.post(f"{API}/doc-types", json={"name": "Mahnung"})
    d = _doc(client, "m.txt", "Mahnung\nRechnung 4711\n")
    client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "mahnung"})
    root = _backup(client, tmp_path, monkeypatch)
    _started_install(tmp_path, monkeypatch)  # its first start made "reminder" and "credit_note"
    with db.SessionLocal() as s:
        assert {"reminder", "credit_note"} <= set(s.scalars(select(m.DocType.code)))
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert res.errors == [] and res.new == 1, res
    with db.SessionLocal() as s:
        codes = set(s.scalars(select(m.DocType.code)))
        assert "mahnung" in codes and "reminder" not in codes, codes  # one type for reminders, the person's
        assert "credit_note" in codes  # nothing of the person's stands for it
        assert s.scalars(select(m.Document)).one().doc_type.code == "mahnung"
