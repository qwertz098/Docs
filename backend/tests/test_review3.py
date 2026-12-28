"""Third review (fable-review3.md): H1, H2, M1–M5, M7 and the smaller items; each test first plays the reviewer's scenario."""
from test_core import API
from test_groups import login, titles
from test_shared_inbox import _inbox, _scan, _scanner

SENDER_BLOCK = "Stadtwerke Musterstadt\nHauptstr. 1\n12345 Musterstadt\n\n{to}\nGartenweg 3\n54321 Beispielstadt\n\nAbschlag {n}\n"


def _rec(client, doc_id: str) -> dict:
    return client.get(f"{API}/documents/{doc_id}").json()["suggestions"]["_recipient"]


# --- H1: the shared inbox learns the recipient's block only, and only after repeated assignments --------------------------

def test_h1_assigning_never_learns_the_sender(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "b1.txt", SENDER_BLOCK.format(to="Familie B", n=1))
    doc = _inbox(client)[0]
    bob = next(r for r in client.get(f"{API}/shared-inbox/recipients").json()["items"] if r["name"] == "Bob Meier")
    r = client.post(f"{API}/shared-inbox/{doc['id']}/assign", json={"space_id": bob["space_id"]}).json()
    assert r["learned"] == ["familie b"]  # never "stadtwerke musterstadt"
    # the next Stadtwerke letter to another family stays in the shared inbox, visible to the administrators
    _scan(client, sid, folder, "a1.txt", SENDER_BLOCK.format(to="Familie Ahorn", n=2))
    waiting = _inbox(client)
    assert [d["title"] for d in waiting] == ["a1"] and _rec(client, waiting[0]["id"])["sure"] is False
    login(client, "bob")
    assert titles(client) == ["b1"]


def test_h1_one_assignment_is_not_sure_and_learned_variants_can_be_seen_and_forgotten(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    bob = next(r for r in client.get(f"{API}/shared-inbox/recipients").json()["items"] if r["name"] == "Bob Meier")
    _scan(client, sid, folder, "b1.txt", SENDER_BLOCK.format(to="Familie B", n=1))
    client.post(f"{API}/shared-inbox/{_inbox(client)[0]['id']}/assign", json={"space_id": bob["space_id"]})
    _scan(client, sid, folder, "b2.txt", SENDER_BLOCK.format(to="Familie B", n=2))
    second = _inbox(client)[0]
    rec = _rec(client, second["id"])
    assert rec["sure"] is False and rec["name"] == "Bob Meier"  # first candidate only
    out = client.get(f"{API}/shared-inbox/variants").json()
    assert [(v["variant"], v["name"], v["count"], v["sure"]) for v in out["items"]] == [("familie b", "Bob Meier", 1, False)]
    assert out["sure_after"] == 2
    client.post(f"{API}/shared-inbox/{second['id']}/assign", json={"space_id": bob["space_id"]})
    v = client.get(f"{API}/shared-inbox/variants").json()["items"][0]
    assert v["count"] == 2 and v["sure"] is True
    _scan(client, sid, folder, "b3.txt", SENDER_BLOCK.format(to="Familie B", n=3))
    assert _inbox(client) == []
    # anna (second person) neither sees nor forgets bob's variants
    login(client, "anna")
    assert client.get(f"{API}/shared-inbox/variants").json()["items"] == []
    assert client.delete(f"{API}/shared-inbox/variants/{v['id']}").status_code == 404
    # bob sees the one pointing to him and forgets it; the next such letter waits again
    login(client, "bob")
    assert [x["variant"] for x in client.get(f"{API}/shared-inbox/variants").json()["items"]] == ["familie b"]
    assert client.delete(f"{API}/shared-inbox/variants/{v['id']}").status_code == 200
    login(client, "me")
    assert client.get(f"{API}/shared-inbox/variants").json()["items"] == []
    _scan(client, sid, folder, "b4.txt", SENDER_BLOCK.format(to="Familie B", n=4))
    assert [d["title"] for d in _inbox(client)] == ["b4"]


def test_h1_recipient_block_rules():
    from app import routing
    no_blank = "Stadtwerke Musterstadt\nHauptstr. 1\n12345 Musterstadt\nBob Meier\nGartenweg 3\n54321 Beispielstadt\nRechnung"
    assert routing._learnable(no_blank, [["bob", "meier"]]) == ["bob meier"]
    window = "Stadtwerke Musterstadt · Hauptstr. 1 · 12345 Musterstadt\nAnna Schmidt\nGartenweg 3\n54321 Beispielstadt\n"
    assert routing.recipient_block(window) == ([["anna", "schmidt"], ["gartenweg", "3"]], True)
    # a sender block with contact data and no other block: nothing is learned blindly
    only_sender = "Bauer Bedachungen\nAm Hang 4\n12345 Musterstadt\nTel. 0123 456\n\nAngebot\n"
    assert routing._learnable(only_sender, [["bob", "meier"]]) == []
    # role words ("An die Patientin") are never learned as a name
    assert routing._learnable("Praxis\nAm Markt 2, 12345 Ort\n\nAn die Patientin\nGartenweg 3\n54321 Ort\n", [["x"]]) == []


# --- M2: a name in the body is a candidate at most -------------------------------------------------------------------------

LETTER_M2 = ("Praxis Dr. Weiss\nAm Markt 2, 12345 Musterstadt\n\nAn die Patientin\nErika Muster\nGartenweg 3\n54321 Beispielstadt\n\n"
             "Befund vom 3. Mai\nSehr geehrte Frau Muster,\nIhr Hausarzt Bob Meier wird informiert.\n")


def test_m2_mention_in_the_body_is_not_sure(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "befund.txt", LETTER_M2)
    waiting = _inbox(client)
    assert [d["title"] for d in waiting] == ["befund"]
    rec = _rec(client, waiting[0]["id"])
    assert rec["sure"] is False and rec["candidates"][0]["name"] == "Bob Meier" and rec["candidates"][0]["score"] == 1
    login(client, "bob")
    assert titles(client) == []
    # the same doctor writing to anna: anna's name in the address block decides, bob in the body does not stand in the way
    login(client, "me")
    _scan(client, sid, folder, "anna.txt", LETTER_M2.replace("An die Patientin\nErika Muster", "Frau\nAnna Schmidt"))
    login(client, "anna")
    assert titles(client) == ["anna"]
    # without any address block, a name is a candidate at most
    login(client, "me")
    _scan(client, sid, folder, "kurz.txt", "Befund\nIhr Hausarzt Bob Meier wird informiert.\n")
    assert sorted(d["title"] for d in _inbox(client)) == ["befund", "kurz"]


# --- M1: an unclear or forbidden @name never sends a mail to the shared inbox -----------------------------------------------

def test_m1_unclear_marker_stays_with_the_person_in_the_address(client, monkeypatch, people):
    from test_mail_markers import _send, _setup, _shared
    _setup(client, monkeypatch, people)
    for subject, att in (("Fwd: Vertrag @telekom_hilft", "Brief 1"), ("Fwd: Rechnung @bob", "Brief 2")):
        r = _send(client, "anna@example.org", "anna@docs.example.com", subject, attachment=att)
        assert r.status_code == 200, r.text
    assert _shared(client) == []  # the administrators read nothing of anna's
    login(client, "anna")
    docs = client.get(f"{API}/documents").json()["items"]
    assert len(docs) == 2
    notes = [client.get(f"{API}/documents/{d['id']}").json()["note"] for d in docs]
    assert any("@telekom_hilft" in n for n in notes) and any("@bob" in n for n in notes)
    login(client, "bob")
    assert titles(client) == []


# --- M3: own addresses are confirmed; account e-mails are locked; secret mail-in address ------------------------------------

def _person_of(addr: str, local: str | None = None):
    from app import db, inbox
    with db.SessionLocal() as s:
        u = inbox.person_of(s, inbox.settings_of(s), addr, local)
        return u.login if u else None


def test_m3_someone_elses_address_is_never_taken_over(client, monkeypatch, people):
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    login(client, "me")
    client.post(f"{API}/inbox", json={"domain": "docs.example.com"})
    login(client, "bob")
    r = client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]}).json()
    assert r["own"] == [] and r["pending"] == ["anna@example.org"] and r["confirm_by"] == "admin"
    assert _person_of("anna@example.org") is None  # bob is not the forwarder of anna's mails
    login(client, "anna")  # anna is not told "belongs to another person"
    r = client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]})
    assert r.status_code == 200 and r.json()["pending"] == ["anna@example.org"]
    login(client, "me")
    assert client.get(f"{API}/inbox").json()["pending"] == {people["anna"]: ["anna@example.org"], people["bob"]: ["anna@example.org"]}
    assert client.post(f"{API}/inbox/own/approve", json={"user_id": people["anna"], "address": "anna@example.org"}).status_code == 200
    # fourth review: confirmed for anna, the address leaves bob's pending list (nothing left to approve there)
    assert client.get(f"{API}/inbox").json()["pending"] == {}
    r = client.post(f"{API}/inbox/own/approve", json={"user_id": people["bob"], "address": "anna@example.org"})
    assert r.status_code == 404
    assert _person_of("anna@example.org") == "anna"
    # approving is for administrators only
    login(client, "anna")
    assert client.post(f"{API}/inbox/own/approve", json={"user_id": people["anna"], "address": "x@example.org"}).status_code == 403
    assert client.get(f"{API}/inbox").json()["pending"] == {}


def test_m3_confirmation_link_by_mail(client, monkeypatch, people):
    from app import workflows
    sent: list[tuple[str, str]] = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example.org")
    monkeypatch.setattr(workflows, "send_mail", lambda to, subject, text: sent.append((to, text)))
    login(client, "anna")
    r = client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]}).json()
    assert r["confirm_by"] == "mail" and r["pending"] == ["anna@example.org"]
    assert [to for to, _ in sent] == ["anna@example.org"]
    token = sent[0][1].split("confirm=")[1].split()[0]
    client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]})  # saving again sends no second mail
    assert len(sent) == 1
    login(client, "bob")  # the link only works for the person who added the address
    r = client.post(f"{API}/inbox/own/confirm", json={"token": token})
    assert r.status_code == 400 and r.json()["code"] == "confirm_invalid"
    # bob adding anna's (soon confirmed) address gets no mail sent to anna once it is hers
    login(client, "anna")
    assert client.post(f"{API}/inbox/own/confirm", json={"token": token}).json()["own"] == ["anna@example.org"]
    assert client.post(f"{API}/inbox/own/confirm", json={"token": token}).status_code == 400  # used up
    login(client, "bob")
    client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]})
    assert len(sent) == 1
    assert client.post(f"{API}/inbox/own/confirm", json={"token": "x.y.1.z"}).status_code == 400


def test_m3_account_email_is_always_the_persons(client, monkeypatch, people):
    from app import db
    from app.auth import User
    from app import models as m
    login(client, "me")
    client.post(f"{API}/users", json={"id": people["anna"], "name": "Anna Schmidt", "login": "anna", "email": "Anna@Example.org"})
    login(client, "anna")
    assert client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]}).json()["own"] == ["anna@example.org"]
    login(client, "bob")
    assert client.post(f"{API}/inbox/senders", json={"own": ["anna@example.org"]}).json()["own"] == []
    login(client, "me")
    r = client.post(f"{API}/inbox/senders", json={"user_id": people["bob"], "own": ["anna@example.org"]})
    assert r.status_code == 409
    # an old setting that gave bob anna's account e-mail: it counts for nobody but anna
    with db.SessionLocal() as s:
        row = s.get(m.Setting, "inbox")
        row.value = {**row.value, "own": {people["bob"]: ["anna@example.org"]}}
        s.commit()
        assert s.get(User, people["anna"]).email == "Anna@Example.org"
    assert _person_of("anna@example.org") is None


def test_m3_secret_personal_address_and_markers_only_there(client, monkeypatch, people):
    from test_mail_markers import _send, _setup, _shared
    from test_security import _agent_token
    _setup(client, monkeypatch, people)
    login(client, "anna")
    sec = client.post(f"{API}/inbox/secret", json={"enabled": True, "only": True}).json()
    assert sec["local"].startswith("anna.") and len(sec["local"]) == len("anna.") + 8 and sec["address"].endswith("@docs.example.com")
    assert sec["only"] is True
    # a forged mail "from anna" to the shared address: her markers are not honoured, the letter decides
    r = _send(client, "anna@example.org", "eingang@docs.example.com", "Fwd: Strom @anna #steuer", attachment="Strom 1")
    assert r.status_code == 200 and _shared(client) == ["rechnung"]
    # to her secret address: honoured
    login(client, "anna")
    r = _send(client, "anna@example.org", sec["address"], "Fwd: Strom @anna #steuer", attachment="Strom 2")
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert [t["name"] for t in d["tags"]] == ["Steuer"] and d["suggestions"]["_recipient"]["by"] == "marker"
    # strangers still cannot use it
    assert _send(client, "fremd@example.net", sec["address"], "Hallo", attachment="Brief").status_code == 403
    # renewing makes the old one stop working
    new = client.post(f"{API}/inbox/secret", json={"enabled": True, "only": True, "rotate": True}).json()
    assert new["local"] != sec["local"]
    assert _person_of("anna@example.org", sec["local"]) is None and _person_of("anna@example.org", new["local"]) == "anna"
    # bob neither sees anna's secret address nor makes one through an agent
    login(client, "bob")
    assert client.get(f"{API}/inbox/secret").json()["local"] is None
    assert client.post(f"{API}/inbox/secret", json={"enabled": True}, headers=_agent_token(people["bob"])).status_code == 403
    login(client, "anna")
    assert client.post(f"{API}/inbox/secret", json={"enabled": False}).json()["local"] is None


# --- H2: CSV amounts are never read with the wrong decimal sign ---------------------------------------------------------------

COMMA_FILE = "Datum;Text;Wert\n03.12.2026;Miete;-1.044,70\n04.12.2026;Gehalt;2.500,00\n05.12.2026;Bäcker;-55,10\n".encode()


def test_h2_decimal_comma_file_with_an_unknown_layout(client):
    import pytest
    from decimal import Decimal
    from app import bankcsv
    # a layout no preset reads stays an ordinary CSV document: nothing is read with a guessed decimal sign
    r = client.post(f"{API}/documents/upload", files={"files": ("export.csv", COMMA_FILE, "text/csv")}).json()
    assert "bank_format" not in client.get(f"{API}/documents/{r['added'][0]['id']}").json()["fields"]
    guessed = bankcsv.suggest(COMMA_FILE)
    assert guessed["decimal"] == "," and guessed["date_format"] == "DD.MM.YYYY" and guessed["delimiter"] == ";"
    # the reviewer's mapping: decimal point kept → refused, never "-1.04", "2.50", "-5510.00"
    wrong = {**guessed, "decimal": ".", "columns": {"booking_date": "Datum", "amount": "Wert", "purpose": ["Text"]}}
    with pytest.raises(ValueError, match="decimal sign"):
        bankcsv.parse(COMMA_FILE, wrong)
    _, rows = bankcsv.parse(COMMA_FILE, {**wrong, "decimal": ","})
    assert [r["amount"] for r in rows] == [Decimal("-1044.70"), Decimal("2500.00"), Decimal("-55.10")]


def test_h2_strict_thousands_and_ambiguous_values_block_until_confirmed():
    import pytest
    from decimal import Decimal
    from app import bankcsv
    assert bankcsv.amount("-1.044,70", ",") == Decimal("-1044.70") and bankcsv.amount("1,044.70", ".") == Decimal("1044.70")
    assert bankcsv.amount("5'200.00", ".") == Decimal("5200.00") and bankcsv.amount("2 100,00", ",") == Decimal("2100.00")
    for bad, dec in (("-55,10", "."), ("2.500,00", "."), ("1.04", ","), ("12.34.56", ","), ("1,0447", ".")):
        with pytest.raises(ValueError):
            bankcsv.amount(bad, dec)
    assert [bankcsv.decimal_of(x) for x in ("1.044", "2,500", "-55,10", "1.044,70", "0.125", "1234.567", "12")] == \
        [None, None, ",", ",", ".", ".", None]
    unclear = b"when;what;value\n2026-12-03;x;1.044\n2026-12-04;y;2.500\n"
    mapping = {**bankcsv.suggest(unclear), "columns": {"booking_date": "when", "amount": "value"}}
    with pytest.raises(ValueError, match="two ways"):
        bankcsv.parse(unclear, mapping)
    assert bankcsv.parse(unclear, {**mapping, "decimal": ",", "confirmed": ["decimal"]})[1]
    # dates that fit two formats (01/02 or 02/01) are not read; a country preset settles it
    dates = b"when;value\n01/02/2026;-3,50\n03/02/2026;-1,00\n"
    m = {**bankcsv.suggest(dates), "columns": {"booking_date": "when", "amount": "value"}, "decimal": ","}
    with pytest.raises(ValueError, match="date format"):
        bankcsv.parse(dates, m)
    assert bankcsv.parse(dates, {**m, "preset": "fr", "date_format": "DD/MM/YYYY"})[1]
    # a confirmation never overrules a contradiction
    with pytest.raises(ValueError):
        bankcsv.parse(dates, {**m, "decimal": ".", "confirmed": ["decimal", "date_format"]})


# --- shared inbox in one request (small UI item) ------------------------------------------------------------------------------

def test_shared_inbox_list_in_one_answer(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "b1.txt", SENDER_BLOCK.format(to="Familie B", n=1))
    items = client.get(f"{API}/shared-inbox").json()["items"]
    assert [d["title"] for d in items] == ["b1"] and items[0]["recipient"]["sure"] is False
    login(client, "bob")  # second person (no administrator) must not
    assert client.get(f"{API}/shared-inbox").status_code == 403


# --- Learned page: visible, deletable, resettable; per space ---------------------------------------------------------------

def _teach(client, n=3, space_id=None):
    from test_core import upload
    ids = []
    for i, other in enumerate(("Arztrechnung Praxis Weiss Befund", "Stromabschlag Stadtwerke Zaehler", "Kfz Versicherung Police Beitrag",
                               "Mietvertrag Wohnung Nebenkosten", "Zeugnis Schule Halbjahr Noten")):
        upload(client, f"other{i}.txt", other.encode(), "text/plain")
    for i in range(n):
        d = upload(client, f"spk{i}.txt", f"Sparkasse Kontoauszug Girokonto Nummer {i} Saldo Buchungen Monat".encode(), "text/plain")
        client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Hausbank"})
        ids.append(d["id"])
    return ids


def test_learned_entries_visible_deletable_resettable(client, people):
    from test_core import upload
    login(client, "anna")
    _teach(client)
    y = upload(client, "neu.txt", b"Kontoauszug Girokonto Saldo Buchungen Dezember", "text/plain")
    why = y["suggestions"]["correspondent"]["why"]
    assert y["suggestions"]["correspondent"]["value"] == "Hausbank" and why["by"] == "learned"
    out = client.get(f"{API}/learned").json()
    mine = next(sp for sp in out["spaces"] if sp["kind"] == "personal")
    entry = next(e for e in mine["suggestions"] if e["name"] == "Hausbank")
    assert entry["key"] == f"correspondent:{why['id']}" and entry["documents"] == 3 and entry["used"] >= 1 and "girokonto" in entry["words"]
    assert out["all_variants"] is None  # not an administrator
    # a correction is counted
    client.patch(f"{API}/documents/{y['id']}", json={"correspondent": "Andere Bank"})
    entry = next(e for e in client.get(f"{API}/learned").json()["spaces"][0]["suggestions"] if e["name"] == "Hausbank")
    assert entry["corrected"] == 1
    # bob (second person) sees nothing of anna's space and cannot delete or reset it
    login(client, "bob")
    assert all(sp["space_id"] != mine["space_id"] for sp in client.get(f"{API}/learned").json()["spaces"])
    assert client.post(f"{API}/learned/forget", json={"space_id": mine["space_id"], "key": entry["key"]}).status_code in (403, 404)
    assert client.post(f"{API}/learned/reset", json={"space_id": mine["space_id"], "section": "suggestions"}).status_code in (403, 404)
    # deleting the entry removes its effect
    login(client, "anna")
    assert client.post(f"{API}/learned/forget", json={"space_id": mine["space_id"], "key": entry["key"]}).status_code == 200
    z = upload(client, "neu2.txt", b"Kontoauszug Girokonto Saldo Buchungen Januar", "text/plain")
    assert (z["suggestions"].get("correspondent") or {}).get("value") != "Hausbank"
    assert all(e["name"] != "Hausbank" for e in client.get(f"{API}/learned").json()["spaces"][0]["suggestions"])
    assert client.post(f"{API}/learned/reset", json={"space_id": mine["space_id"], "section": "bogus"}).status_code == 400


# --- low items ------------------------------------------------------------------------------------------------------------

def test_exports_never_carry_formulas(client, tmp_path, monkeypatch):
    import csv
    import io
    import zipfile
    from app.views import cell
    assert [cell(x) for x in ("=HYPERLINK(\"x\")", "+1", "-2", "@SUM(A1)", "\tx", "Strom", -12.5)] == \
        ["'=HYPERLINK(\"x\")", "'+1", "'-2", "'@SUM(A1)", "'\tx", "Strom", -12.5]
    from test_core import upload
    d = upload(client, "evil.txt", b"Rechnung", "text/plain")
    client.patch(f"{API}/documents/{d['id']}", json={"title": "=cmd|' /C calc'!A0"})
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    rows = list(csv.DictReader(io.StringIO((root / "index.csv").read_text(encoding="utf-8-sig")), delimiter=";"))
    assert rows[0]["title"] == "'=cmd|' /C calc'!A0"
    r = client.get(f"{API}/export", params={"status": "inbox"})
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        rows = list(csv.reader(io.StringIO(z.read("index.csv").decode()), delimiter=";"))
    assert rows[1][1] == "'=cmd|' /C calc'!A0"


def test_api_description_needs_the_new_password_first(client, monkeypatch):
    from test_security import _users, login as slogin
    me, bob = _users(client, monkeypatch)
    slogin(client, "me")
    otp = client.post(f"{API}/users/{bob}/password-reset", json={"admin_password": "admin-secret-pw"}).json()["one_time_password"]
    slogin(client, "bob", otp)
    for path in ("/docs", "/openapi.json"):
        r = client.get(path)
        assert r.status_code == 403 and r.json()["code"] == "password_change_required", path
    assert client.post(f"{API}/account/password", json={"current": otp, "new": "bobs-eigenes-1"}).status_code == 204
    assert client.get("/openapi.json").status_code == 200


def test_drop_folder_shown_as_the_scanner_share(client, people, monkeypatch, tmp_path):
    login(client, "me")
    client.post(f"{API}/scan-settings", json={"inbox_visibility": "admins", "personal_folders": True})
    monkeypatch.setenv("DOCS_CONSUME_DISPLAY", "\\\\nas\\scan")
    assert client.get(f"{API}/scan-settings").json()["personal_root"] == "\\\\nas\\scan\\personal"
    assert login(client, "anna")["drop_folder"] == "\\\\nas\\scan\\personal\\anna"
    monkeypatch.setenv("DOCS_CONSUME_DISPLAY", "smb://nas/scan/")
    assert login(client, "anna")["drop_folder"] == "smb://nas/scan/personal/anna"


# --- M4: spaces: move only where one may write --------------------------------------------------------------------------

def test_m4_move_between_spaces_and_readers_cannot(client, people, tmp_path):
    from test_core import upload
    login(client, "me")
    verein = client.post(f"{API}/entities", json={"name": "Verein"}).json()["id"]
    client.post(f"{API}/spaces/{verein}/members", json={"user_id": people["anna"], "access": "write"})
    client.post(f"{API}/spaces/{verein}/members", json={"user_id": people["bob"], "access": "read"})
    sid, folder = _scanner(client, tmp_path)
    inbox = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    login(client, "anna")
    d = upload(client, "beitrag.txt", b"Mitgliedsbeitrag", "text/plain")
    moved = client.post(f"{API}/documents/{d['id']}/move", json={"space_id": verein})
    assert moved.status_code == 200 and moved.json()["space_id"] == verein
    assert client.post(f"{API}/documents/{d['id']}/move", json={"space_id": people["bob"]}).status_code in (403, 404)
    # upload straight into the entity
    r = client.post(f"{API}/documents/upload", files=[("files", ("b.txt", b"Protokoll", "text/plain"))], data={"space_id": verein}).json()
    assert r["added"][0]["space_id"] == verein
    # bob reads the entity, but neither moves nor changes its documents
    login(client, "bob")
    bob_space = next(sp["id"] for sp in login(client, "bob")["spaces"] if sp["access"] == "owner")
    assert client.get(f"{API}/documents/{d['id']}").status_code == 200
    assert client.post(f"{API}/documents/{d['id']}/move", json={"space_id": bob_space}).status_code in (403, 404)
    assert client.patch(f"{API}/documents/{d['id']}", json={"title": "x"}).status_code in (403, 404)
    # nobody moves a document into the shared inbox
    login(client, "me")
    x = upload(client, "y.txt", b"Admin", "text/plain")
    assert client.post(f"{API}/documents/{x['id']}/move", json={"space_id": inbox}).json()["code"] == "inbox_space"
    assert sid


# --- M5: a new package release never breaks the image build ---------------------------------------------------------------

def test_m5_notices_are_generated_in_the_build_and_only_warned_about(tmp_path, monkeypatch, capsys):
    import importlib.util
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("tpn", root / "scripts" / "third_party_notices.py")
    tpn = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(root / "scripts"))
    spec.loader.exec_module(tpn)
    monkeypatch.setattr(tpn, "python_packages", lambda python: [])
    monkeypatch.setattr(tpn, "npm_packages", lambda: [])
    monkeypatch.setattr(tpn, "render", lambda py, npm, desktop=None: "notices of today's packages\n")
    monkeypatch.setattr(tpn, "OUT", tmp_path / "THIRD_PARTY_NOTICES")
    (tmp_path / "THIRD_PARTY_NOTICES").write_text("notices of last week's packages\n")
    monkeypatch.setattr(sys, "argv", ["tpn", "--check", "--warn"])
    tpn.main()  # the workflow: a warning, no failure
    assert "::warning::" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["tpn", "--check"])
    import pytest
    with pytest.raises(SystemExit):
        tpn.main()
    monkeypatch.setattr(sys, "argv", ["tpn", "--out", str(tmp_path / "image" / "THIRD_PARTY_NOTICES")])
    tpn.main()  # the image build: generated for what it installs
    assert (tmp_path / "image" / "THIRD_PARTY_NOTICES").read_text() == "notices of today's packages\n"
    docker = (root / "Dockerfile").read_text()
    assert "third_party_notices.py --python /opt/venv/bin/python --out /licences/THIRD_PARTY_NOTICES" in docker
    assert "--check --python" not in docker and "COPY --from=licences /licences/THIRD_PARTY_NOTICES" in docker
    desktop = (root / ".github" / "workflows" / "desktop.yml").read_text()  # the desktop app: the same, per platform
    assert "third_party_notices.py --check --warn" in desktop and "third_party_notices.py --check\n" not in desktop
    assert '"$py" scripts/third_party_notices.py --python "$py"' in desktop


def test_upload_errors_in_the_readers_language(client):
    r = client.post(f"{API}/documents/upload", files=[("files", ("leer.txt", b"", "text/plain"))], headers={"Accept-Language": "de"}).json()
    assert r["errors"][0]["message"] == "Die Datei ist leer."


def test_every_module_the_desktop_bundle_removes_has_a_reason(tmp_path):
    """The Windows build stopped at libtommath.dll (Tcl 9): removed, but without a reason for BUNDLE.json."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("build_server", Path(__file__).resolve().parents[2] / "desktop" / "scripts" / "build_server.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    dlls = tmp_path / "python" / "DLLs"  # the layout of the Windows distribution
    dlls.mkdir(parents=True)
    (tmp_path / "python" / "python.exe").write_bytes(b"")
    (tmp_path / "python" / "Lib" / "site-packages").mkdir(parents=True)
    gone = {"tcl90.dll", "tcl9tk90.dll", "tcl86t.dll", "tk86t.dll", "libtommath.dll", "_tkinter.pyd", "_bz2.pyd"}
    for name in gone | {"_ssl.pyd", "sqlite3.dll"}:
        (dlls / name).write_bytes(b"")
    removed = b.prune_python(tmp_path)
    assert set(removed) == gone and all(b.removal_reason(m) for m in removed)
    assert {f.name for f in dlls.iterdir()} == {"_ssl.pyd", "sqlite3.dll"}
