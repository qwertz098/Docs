"""Incomplete scans (owner 2026-12-13: „oft passiert es ja beim Scannen, dass ein Blatt vergessen wurde und dann das ganze
Bündel nochmal gescannt wird. Fliegt das dann auch auf? … das Unvollständige dann zum Löschen vorschlägt.“ – „Ok, so
bauen“): a bundle scanned twice, once without a sheet, is found page by page in either order; the incomplete one is
proposed for the trash after carrying over what was set on it; never for letters of one template, never between
documents made from each other's pages, never across owners. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on
PostgreSQL."""
import io
import random

import pytest

from test_erp_link import APP_H, b64, erp  # noqa: F401  (fixture)
from test_groups import login

API = "/api/v1"

SENTENCES = [
    "Der Mieter verpflichtet sich die Raeume pfleglich zu behandeln und Schaeden unverzueglich dem Vermieter anzuzeigen",
    "Die Miete betraegt monatlich {a} Euro und ist bis zum dritten Werktag eines jeden Monats im Voraus zu zahlen",
    "Neben der Miete traegt der Mieter die Betriebskosten nach der Betriebskostenverordnung als Vorauszahlung von {b} Euro",
    "Das Mietverhaeltnis beginnt am {d} und laeuft auf unbestimmte Zeit es kann mit einer Frist von drei Monaten gekuendigt werden",
    "Eine Untervermietung ist nur mit schriftlicher Zustimmung des Vermieters zulaessig die nicht ohne Grund verweigert wird",
    "Der Mieter leistet eine Kaution in Hoehe von {c} Euro die auf einem gesonderten Konto angelegt und verzinst wird",
    "Schoenheitsreparaturen fuehrt der Mieter waehrend der Mietzeit fachgerecht aus soweit sie durch seine Nutzung noetig werden",
    "Die Hausordnung ist Bestandteil dieses Vertrages und von allen Bewohnern sowie ihren Besuchern zu beachten",
    "Tierhaltung mit Ausnahme von Kleintieren bedarf der vorherigen Zustimmung des Vermieters im Einzelfall",
    "Der Vermieter darf die Mietsache nach rechtzeitiger Ankuendigung zu ueblichen Tageszeiten besichtigen",
    "Bauliche Veraenderungen durch den Mieter sind nur mit Erlaubnis des Vermieters gestattet und bei Auszug zurueckzubauen",
    "Bei Beendigung des Mietverhaeltnisses ist die Wohnung besenrein mit allen Schluesseln zurueckzugeben",
    "Die Zaehlerstaende fuer Strom Gas und Wasser werden bei Uebergabe gemeinsam abgelesen und im Protokoll festgehalten",
    "Muell ist getrennt nach Restmuell Papier Verpackungen und Bioabfall in die dafuer vorgesehenen Behaelter zu geben",
    "Fahrraeder duerfen nur im Fahrradkeller abgestellt werden Treppenhaus und Flure sind freizuhalten",
    "Der Winterdienst vor dem Haus wird von einem beauftragten Unternehmen erledigt die Kosten sind umlagefaehig",
    "Aenderungen und Ergaenzungen dieses Vertrages beduerfen der Schriftform muendliche Nebenabreden bestehen nicht",
    "Sollte eine Bestimmung unwirksam sein bleibt die Wirksamkeit der uebrigen Bestimmungen davon unberuehrt",
    "Der Mieter versichert seinen Hausrat und schliesst eine private Haftpflichtversicherung fuer die Mietzeit ab",
    "Die Gartenflaeche hinter dem Haus darf der Mieter mitbenutzen die Pflege obliegt der Hausgemeinschaft",
]


def page_text(seed: int, words: int = 160) -> str:
    """A page of a tenancy agreement: sentences of the bundle with its own numbers (amounts, dates, references)."""
    r = random.Random(seed)
    out, n = [f"Vertragsnummer MV-{2000 + seed} Seite {seed % 7 + 1}"], 0
    while n < words:
        line = r.choice(SENTENCES).format(a=f"{r.randint(400, 1400)},00", b=f"{r.randint(80, 300)},00", c=f"{r.randint(800, 4000)},00",
                                          d=f"{r.randint(1, 28):02d}.{r.randint(1, 12):02d}.20{r.randint(20, 27)}")
        out.append(line)
        n += len(line.split())
    return "\n".join(out)


SLIPS = [("rn", "m"), ("l", "1"), ("e", "c"), ("ue", "u"), ("ae", "a"), ("o", "0"), ("i", "l"), ("ss", "B")]


def ocr_noise(text: str, rate: float = 0.03, seed: int = 0) -> str:
    """The same page scanned again and recognised: a few words read wrongly."""
    r = random.Random(seed)
    out = []
    for line in text.split("\n"):
        words = []
        for w in line.split(" "):
            if r.random() < rate and not any(c.isdigit() for c in w):
                a, b = r.choice(SLIPS)
                w = w.replace(a, b, 1) if a in w else w[:-1] or w
            words.append(w)
        out.append(" ".join(words))
    return "\n".join(out)


def bundle_pdf(pages: list[str]) -> bytes:
    """A PDF with a text layer per page (lines wrapped), as a scanner with recognition makes it."""
    import textwrap
    n = len(pages)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % (5 + 2 * i) for i in range(n)), n),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for i, text in enumerate(pages):
        lines = [x for para in text.split("\n") for x in textwrap.wrap(para, 85)] or [" "]
        body = " T* ".join(f"({x}) Tj" for x in lines)
        content = f"BT /F1 10 Tf 13 TL 50 780 Td {body} ET".encode()
        objs.append(b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream")
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R /Resources << /Font << /F1 3 0 R >> >> >>" % (4 + 2 * i))
    out, offsets = io.BytesIO(), []
    out.write(b"%PDF-1.4\n")
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + o + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return out.getvalue()


def upload(client, name, data, ctype="application/pdf", headers=None):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)}, headers=headers or {}).json()
    assert r["added"], r
    return r["added"][0]


def get(client, doc_id, headers=None):
    return client.get(f"{API}/documents/{doc_id}", headers=headers or {}).json()


def inc(client, doc_id):
    return [(x["role"], x["id"], x["extra_pages"]) for x in get(client, doc_id)["incomplete"]]


BUNDLE = [page_text(i) for i in range(1, 6)]


def rescan(pages: list[int], seed: int = 1) -> bytes:
    """The bundle scanned again with these pages (1-based), each recognised with its own slips."""
    return bundle_pdf([ocr_noise(BUNDLE[p - 1], seed=seed * 100 + p) for p in pages])


# --- the fingerprints --------------------------------------------------------------------------------------------

def test_page_fingerprints_and_matching():
    from app import incomplete as ic
    a = ic.unpack(ic.pack([BUNDLE[0], ocr_noise(BUNDLE[0], 0.03, 3), BUNDLE[1], ""], {"4": "blank"})[0])
    assert len(a) == 4 and a[3].blank and not a[0].blank
    assert ic.page_match(a[0], a[1]) and not ic.page_match(a[0], a[2])
    # the same page with other numbers (a letter of the same template): the numbers tell them apart
    other = BUNDLE[0].replace("MV-2001", "MV-7777")
    for x in ("00", ".20"):
        other = other.replace(x, x[::-1], 3)
    assert not ic.page_match(a[0], ic.unpack(ic.pack([other], {})[0])[0])
    blob, count = ic.pack(BUNDLE + [""], {"6": "blank"})
    assert count == 5 and len(blob) < 5 * (1 + 128 + 1 + 4 * 16) + 2
    # offsets of the pages in the text, and the texts back from them
    from app.reading import starts_of
    texts = ["eins", "", "zwei drei"]
    st = starts_of(texts)
    joined = "\n\n".join(t for t in texts if t)
    assert st == [0, -1, 6] and ic.page_texts(joined, ic.keep_prints(joined, {"starts": st})) == texts
    assert ic.page_texts("changed", ic.keep_prints(joined, {"starts": st})) == [None, None, None]
    # which one is incomplete, and which pages it lacks (blank pages left out, page numbers count every page)
    big = ic.unpack(ic.pack(BUNDLE, {})[0])
    small = ic.unpack(ic.pack([BUNDLE[0], "", BUNDLE[1], BUNDLE[3], BUNDLE[4]], {"2": "blank"})[0])
    assert ic.incomplete_of(small, big) == ("mine", [3]) and ic.incomplete_of(big, small) == ("theirs", [3])
    assert ic.incomplete_of(big, big) is None  # the same pages: a duplicate, not incomplete
    assert ic.incomplete_of(ic.unpack(ic.pack(BUNDLE[:2], {})[0]), big) is None  # less than half of the bundle


def test_picture_fingerprint_of_pages_without_text():
    from PIL import Image, ImageDraw
    from app import incomplete as ic
    from app.reading import page_hash

    def page(seed, dx=0, dy=0, scale=1.0, turn=False):
        r = random.Random(seed)
        im = Image.new("L", (620, 877), 255)
        d = ImageDraw.Draw(im)
        d.rectangle((40 + dx, 30 + dy, 260 + dx, 80 + dy), fill=30)
        y = 140 + dy
        for _ in range(r.randint(8, 16)):
            d.rectangle((40 + dx, y, 40 + dx + r.randint(200, 520), y + 9), fill=60)
            y += r.choice((18, 18, 36))
        if scale != 1.0:
            im = im.resize((int(620 * scale), int(877 * scale)))
        return im.rotate(180) if turn else im
    h = [page_hash(page(i)) for i in range(4)]
    again = page_hash(page(1, dx=9, dy=-7, scale=1.1))
    upside = page_hash(page(2, turn=True))
    assert page_hash(Image.new("L", (620, 877), 252)) == "blank"
    p = ic.unpack(ic.pack(["", "", "", "", "", ""], {"1": h[0], "2": h[1], "3": h[2], "4": h[3], "5": again, "6": upside})[0])
    assert ic.page_match(p[1], p[4]) and ic.page_match(p[2], p[5])  # shifted and scaled; upside down
    assert not any(ic.page_match(p[i], p[j]) for i in range(4) for j in range(4) if i != j)


# --- found, both ways round, wherever the page is missing --------------------------------------------------------

@pytest.mark.parametrize("missing", [3, 1, 5])
def test_bundle_without_one_sheet_is_found_in_either_order(client, missing):
    full = upload(client, "mietvertrag.pdf", bundle_pdf(BUNDLE))
    pages = [p for p in range(1, 6) if p != missing]
    part = upload(client, "mietvertrag-scan.pdf", rescan(pages))
    assert inc(client, part["id"]) == [("incomplete", full["id"], [missing])]
    assert inc(client, full["id"]) == [("complete", part["id"], [missing])]
    # one hint for the pair, not also "looks like"
    assert all(x["id"] != full["id"] for x in get(client, part["id"])["duplicates"])
    lst = client.get(f"{API}/documents", params={"incomplete": True}).json()
    assert lst["total"] == 1 and lst["items"][0]["id"] == part["id"]
    assert client.get(f"{API}/documents", params={"duplicates": True}).json()["total"] == 0
    # the other order: the incomplete scan first, the complete one later – the incomplete one is still the one
    client.delete(f"{API}/documents/{full['id']}")
    assert inc(client, part["id"]) == [] and client.get(f"{API}/documents", params={"incomplete": True}).json()["total"] == 0
    later = upload(client, "mietvertrag-komplett.pdf", rescan(range(1, 6), seed=7))
    assert inc(client, part["id"]) == [("incomplete", later["id"], [missing])]
    assert inc(client, later["id"]) == [("complete", part["id"], [missing])]


def test_rescan_with_slips_and_pages_out_of_order(client):
    full = upload(client, "vertrag.pdf", rescan([1, 2, 3, 4, 5, 6][:5], seed=2))
    part = upload(client, "vertrag2.pdf", rescan([2, 1, 4, 5], seed=3))  # two sheets swapped, page 3 forgotten
    assert inc(client, part["id"]) == [("incomplete", full["id"], [3])]
    # a duplex scan with an empty back side: blank pages do not count
    d = client.get(f"{API}/documents/{part['id']}").json()
    assert d["incomplete"][0]["pages"] == 5


def test_letters_of_one_template_and_other_documents_are_not_incomplete(client):
    def letter(name, number, amount, day):
        p1 = (f"Hausverwaltung Meier GmbH Postfach 12 34 50667 Koeln\n{name}\nIhre Nebenkostenabrechnung {number} vom {day}\n"
              "Sehr geehrte Mieterin sehr geehrter Mieter anbei erhalten Sie die Abrechnung der Betriebskosten fuer das vergangene "
              f"Jahr. Es ergibt sich eine Nachzahlung von {amount} Euro die bitte innerhalb von vier Wochen auf das unten genannte "
              "Konto zu ueberweisen ist. Die Aufstellung der einzelnen Kostenarten finden Sie auf den folgenden Seiten.")
        return p1
    terms = BUNDLE[1]
    a = upload(client, "nk-mueller.pdf", bundle_pdf([letter("Frau Anna Mueller Ringstrasse 4 50667 Koeln", "NK-2026-0412", "312,40", "03.03.2026"), terms]))
    b = upload(client, "nk-schmidt.pdf", bundle_pdf([letter("Herrn Bernd Schmidt Ringstrasse 6 50667 Koeln", "NK-2026-0413", "87,15", "03.03.2026"),
                                                       terms, BUNDLE[2]]))
    c = upload(client, "anderes.pdf", bundle_pdf([BUNDLE[3], page_text(40)]))
    for x in (a, b, c):
        assert inc(client, x["id"]) == []
    assert client.get(f"{API}/documents", params={"incomplete": True}).json()["total"] == 0


def test_documents_made_from_each_others_pages_are_never_incomplete(client):
    full = upload(client, "stapel.pdf", bundle_pdf(BUNDLE))
    out = client.post(f"{API}/documents/{full['id']}/split", json={"parts": [[1, 2, 3, 4], [5]]}).json()
    first = out["documents"][0]["id"]
    assert inc(client, first) == [] and inc(client, full["id"]) == []
    merged = client.post(f"{API}/documents/merge", json={"ids": [full["id"]], "pages": [{"id": full["id"], "page": p} for p in (1, 2, 4, 5)]}).json()
    assert inc(client, merged["id"]) == [] and inc(client, full["id"]) == []
    assert client.get(f"{API}/documents", params={"incomplete": True}).json()["total"] == 0


def test_spaces_and_owners_are_never_crossed(client, erp):  # noqa: F811
    from test_erp_link import app_upload
    login(client, "anna")
    own = upload(client, "anna.pdf", bundle_pdf(BUNDLE))
    login(client, "bob")
    bobs = upload(client, "bob.pdf", rescan([1, 2, 4, 5]))
    assert inc(client, bobs["id"]) == []  # another person's space
    client.cookies.clear()
    full = app_upload(client, "a.pdf", bundle_pdf(BUNDLE), ref="PD-A", ctype="application/pdf").json()
    part = app_upload(client, "b.pdf", rescan([1, 2, 3, 4]), ref="PD-B", ctype="application/pdf").json()
    assert [(x["role"], x["id"]) for x in get(client, part["id"], APP_H)["incomplete"]] == [("incomplete", full["id"])]  # the app sees both
    login(client, "anna")
    assert inc(client, own["id"]) == []  # Docs' own document and the app's never
    erp.allow = {("anna", "purchase_doc:PD-B")}
    from app import applink as erp_mod
    erp_mod.clear_cache()
    assert get(client, part["id"])["incomplete"] == []  # the complete one is not hers to read: not named
    assert client.get(f"{API}/documents", params={"owner_app": "erp", "incomplete": True}).json() == {"total": 0, "items": []}
    erp.allow = {("anna", "purchase_doc:PD-A"), ("anna", "purchase_doc:PD-B")}
    erp_mod.clear_cache()
    assert [x["id"] for x in get(client, part["id"])["incomplete"]] == [full["id"]]
    lst = client.get(f"{API}/documents", params={"owner_app": "erp", "incomplete": True}).json()
    assert lst["total"] == 1 and lst["items"][0]["id"] == part["id"]
    for path, body in (("incomplete-accept", {"other_id": full["id"]}), ("not-incomplete", {"other_id": full["id"]})):
        r = client.post(f"{API}/documents/{part['id']}/{path}", json=body)
        assert r.status_code == 409 and r.json()["code"] == "app_owned", r.text  # read only for people
    r = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}, headers=APP_H)
    assert r.status_code == 403  # nor the app's service token: it deletes its own documents itself


# --- accepting, undo, dismissing -----------------------------------------------------------------------------------

def test_accept_carries_over_then_trashes_and_undo_takes_it_back(client):
    full = upload(client, "komplett.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "teil.pdf", rescan([1, 2, 4, 5]))
    pid, fid = part["id"], full["id"]
    client.patch(f"{API}/documents/{pid}", json={"doc_type": "contract", "correspondent": "Hausverwaltung Meier", "asn": 17,
                                                 "note": "Original im Ordner Wohnung", "paper_location": "Ordner 3",
                                                 "fields": {"vertragsnummer": "MV-2001", "iban": "DE02120300000000202051"}})
    client.post(f"{API}/documents/{pid}/tags", json={"add": ["Wohnung", "wichtig"]})
    client.patch(f"{API}/documents/{fid}", json={"correspondent": "Meier Hausverwaltung", "fields": {"iban": "DE02120300000000202051"}})
    rem = client.post(f"{API}/reminders", json={"document_id": pid, "day": "2027-01-15", "message": "Kuendigungsfrist"}).json()
    pre = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "dry_run": True}).json()
    keys = {x["key"] for x in pre["carry"]}
    assert pre["status"] == "preview" and {"tag:Wohnung", "tag:wichtig", "doc_type", "asn", "note", "paper_location",
                                            "field:vertragsnummer", f"reminder:{rem['id']}"} <= keys
    assert "field:iban" not in keys  # the same value on both
    assert pre["conflicts"] == [{"key": "correspondent", "incomplete": "Hausverwaltung Meier", "complete": "Meier Hausverwaltung"}]
    assert get(client, pid)["deleted_at"] is None  # a preview changes nothing
    r = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid})
    assert r.status_code == 409 and r.json()["code"] == "conflicts" and r.json()["keys"] == ["correspondent"]  # never silently
    done = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "choose": {"correspondent": "complete"}}).json()
    assert done["status"] == "done"
    b = done["document"]
    assert {t["name"] for t in b["tags"]} >= {"Wohnung", "wichtig"} and b["doc_type"] == "contract" and b["asn"] == 17
    assert b["correspondent"] == "Meier Hausverwaltung" and b["note"] == "Original im Ordner Wohnung" and b["paper_location"] == "Ordner 3"
    assert b["fields"]["vertragsnummer"] == "MV-2001" and b["incomplete"] == []
    assert get(client, pid)["deleted_at"] is not None and get(client, pid)["asn"] is None
    assert client.get(f"{API}/reminders").json()["items"][0]["document_id"] == fid
    acts_a = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": pid}).json()["items"]]
    acts_b = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": fid}).json()["items"]]
    assert "trash" in acts_a and "incomplete_carried" in acts_b
    again = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "choose": {"correspondent": "complete"}})
    assert again.status_code in (404, 409)
    # a person changes the note on the complete one afterwards: the undo leaves that alone
    client.patch(f"{API}/documents/{fid}", json={"note": "Original im Ordner Wohnung – geprueft"})
    back = client.post(f"{API}/documents/{pid}/incomplete-accept", json={"other_id": fid, "undo": True}).json()
    assert back["status"] == "undone"
    b = back["document"]
    assert {t["name"] for t in b["tags"]}.isdisjoint({"Wohnung", "wichtig"}) and b["doc_type"] is None and b["asn"] is None
    assert b["paper_location"] is None and "vertragsnummer" not in b["fields"] and b["fields"]["iban"] == "DE02120300000000202051"
    assert b["note"] == "Original im Ordner Wohnung – geprueft"  # changed since: stays
    a = get(client, pid)
    assert a["deleted_at"] is None and a["asn"] == 17 and {t["name"] for t in a["tags"]} >= {"Wohnung", "wichtig"}
    assert client.get(f"{API}/reminders").json()["items"][0]["document_id"] == pid
    assert inc(client, pid) == [("incomplete", fid, [3])]  # the hint is back
    acts_b = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": fid}).json()["items"]]
    assert "incomplete_undo" in acts_b


def test_not_incomplete_stays_and_undo(client):
    full = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "b.pdf", rescan([1, 2, 3, 4]))
    r = client.post(f"{API}/documents/{full['id']}/not-incomplete", json={"other_id": part["id"]}).json()  # from either side
    assert r["incomplete"] == [] and inc(client, part["id"]) == []
    client.post(f"{API}/documents/{part['id']}/reread")
    assert inc(client, part["id"]) == [] and client.get(f"{API}/documents", params={"incomplete": True}).json()["total"] == 0
    r = client.post(f"{API}/documents/{part['id']}/not-incomplete", json={"other_id": full["id"], "undo": True}).json()
    assert [x["id"] for x in r["incomplete"]] == [full["id"]]
    assert client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": "nope"}).status_code == 404


def test_agent_proposes_once_per_pair_and_a_person_confirms(client, people):
    from test_security import _agent_token
    login(client, "anna")
    full = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "b.pdf", rescan([1, 2, 4, 5]))
    client.post(f"{API}/documents/{part['id']}/tags", json={"add": ["Wohnung"]})
    agent = _agent_token(people["anna"])
    pre = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"], "dry_run": True}, headers=agent)
    assert pre.status_code == 200 and pre.json()["carry"][0]["key"] == "tag:Wohnung"
    r1 = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}, headers=agent)
    r2 = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}, headers=agent)
    assert r1.status_code == 202 and r1.json()["command"] == "document.incomplete_accept" and r2.json()["id"] == r1.json()["id"]
    assert get(client, part["id"])["deleted_at"] is None
    props = client.get(f"{API}/proposals").json()["items"]
    assert len(props) == 1 and props[0]["document_id"] == part["id"]
    assert client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True}, headers=agent).json()["code"] == "people_only"
    done = client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True}).json()
    assert done["status"] == "done" and get(client, part["id"])["deleted_at"] is not None
    assert "Wohnung" in {t["name"] for t in get(client, full["id"])["tags"]}
    # bob may not read anna's documents: no hint, no accepting, no undo
    login(client, "bob")
    assert client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"], "undo": True}).status_code in (403, 404)


# --- documents from before, pictures without text, costs ---------------------------------------------------------

def test_backfill_finds_documents_read_before(client):
    from sqlalchemy import delete, update
    from app import db, incomplete, models as m
    full = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "b.pdf", rescan([1, 3, 4, 5]))
    with db.SessionLocal() as s:
        for t in (incomplete.IncompleteScan, incomplete.PageBand, incomplete.PagePrint):
            s.execute(delete(t))
        s.execute(update(m.Document).values(page_state=None))  # read before page offsets were kept
        s.commit()
    assert inc(client, part["id"]) == []
    with db.SessionLocal() as s:
        assert incomplete.backfill(s) >= 2
        assert incomplete.backfill(s) == 0
        assert s.get(m.Document, part["id"]).page_state["prints"]["starts"][0] == 0
    assert inc(client, part["id"]) == [("incomplete", full["id"], [2])]


def test_scans_without_text_recognition_compare_by_picture(client):
    from test_pages import scan_pdf  # noqa: F401
    from PIL import Image, ImageDraw

    def scan(pages: list[int], shift: int = 0) -> bytes:
        imgs = []
        for p in pages:
            r = random.Random(p)
            im = Image.new("RGB", (620, 877), "white")
            d = ImageDraw.Draw(im)
            d.rectangle((40 + shift, 30 + shift, 260 + shift, 80 + shift), fill="black")
            y = 140 + shift
            for _ in range(r.randint(8, 16)):
                d.rectangle((40 + shift, y, 40 + shift + r.randint(200, 520), y + 9), fill=(60, 60, 60))
                y += r.choice((18, 18, 36))
            imgs.append(im)
        buf = io.BytesIO()
        imgs[0].save(buf, "PDF", save_all=True, append_images=imgs[1:], resolution=75)
        return buf.getvalue()
    full = upload(client, "scan1.pdf", scan([1, 2, 3]))
    part = upload(client, "scan2.pdf", scan([1, 3], shift=6))
    assert get(client, part["id"])["text_source"] in ("none", None)
    assert inc(client, part["id"]) == [("incomplete", full["id"], [2])]


def test_offsets_of_documents_read_before_are_recovered():
    from app.incomplete import recover
    layer = ["a" * 40, "", "b" * 40, "", ""]  # page 2 and pages 4–5 were read by text recognition
    text = "\n\n".join(["a" * 40, "ocr page two", "b" * 40, "ocr four", "ocr five"])
    assert recover(layer, text) == [0, 42, 56, -2, -2]  # one page between two known ones: its text; a run of two: not known
    assert recover(["x" * 40, "y" * 40], "\n\n".join(["x" * 40, "y" * 40])) == [0, 42]
    assert recover(["x" * 40], "changed") == [-2]


def test_choosing_the_incomplete_ones_value_and_links_follow(client):
    full = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "b.pdf", rescan([1, 2, 3, 4]))
    letter = upload(client, "antwort.pdf", bundle_pdf([page_text(77)]))
    from app import db
    from app.reply import DocLink
    with db.SessionLocal() as s:
        s.add(DocLink(document_id=letter["id"], target_id=part["id"], kind="reply_to"))
        s.commit()
    client.patch(f"{API}/documents/{part['id']}", json={"asn": 5, "doc_type": "contract"})
    client.patch(f"{API}/documents/{full['id']}", json={"asn": 6, "doc_type": "letter"})
    pre = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"], "dry_run": True}).json()
    assert {c["key"] for c in pre["conflicts"]} == {"asn", "doc_type"} and f"link:reply_to:{letter['id']}" in {x["key"] for x in pre["carry"]}
    done = client.post(f"{API}/documents/{part['id']}/incomplete-accept",
                       json={"other_id": full["id"], "choose": {"asn": "incomplete", "doc_type": "complete"}}).json()
    assert done["document"]["asn"] == 5 and done["document"]["doc_type"] == "letter"
    links = client.get(f"{API}/documents/{full['id']}/links").json()["items"]
    assert any(x["id"] == letter["id"] for x in links)
    back = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"], "undo": True}).json()
    assert back["document"]["asn"] == 6 and get(client, part["id"])["asn"] == 5
    assert any(x["id"] == letter["id"] for x in client.get(f"{API}/documents/{part['id']}/links").json()["items"])
    assert not any(x["id"] == letter["id"] for x in client.get(f"{API}/documents/{full['id']}/links").json()["items"])
