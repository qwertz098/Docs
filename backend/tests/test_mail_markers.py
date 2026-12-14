"""Mail-in: own addresses and allowed senders per person, the shared-inbox address, and forwarding markers (@name, #tag)
in the subject or at the beginning of the mail (Kristian 2026-12-11)."""
from email.message import EmailMessage

from conftest import pdf_with_text
from test_core import API
from test_groups import login, titles

H = {"X-Docs-Intake-Token": "secret", "Content-Type": "message/rfc822"}
LETTER = "Stadtwerke Musterstadt\nHauptstr. 1, 12345 Musterstadt\n\nFrau\nAnna Schmidt\nGartenweg 3\n54321 Beispielstadt\n\nStromrechnung\n"


def _mail(sender: str, to: str, subject: str, body: str = "Siehe Anhang.", attachment: str | None = "Rechnung 4711") -> bytes:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, to, subject
    msg.set_content(body)
    if attachment is not None:
        msg.add_attachment(pdf_with_text(attachment), maintype="application", subtype="pdf", filename="rechnung.pdf")
    return msg.as_bytes()


def _send(client, sender, to, subject, body="Siehe Anhang.", attachment="Rechnung 4711"):
    return client.post(f"{API}/inbox/receive", content=_mail(sender, to, subject, body, attachment),
                       headers={**H, "X-Envelope-To": to, "X-Envelope-From": sender})


def _setup(client, monkeypatch, people):
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    login(client, "me")
    client.post(f"{API}/tags", json={"name": "Steuer"})
    assert client.post(f"{API}/inbox", json={"domain": "docs.example.com"}).status_code == 200
    for who in ("anna", "bob"):
        login(client, who)
        r = client.post(f"{API}/inbox/senders", json={"own": [f"{who}@example.org"], "allowed": ["@stadtwerke.de"]})
        assert r.status_code == 200, r.text  # every person keeps their own lists (not only administrators)
        assert r.json()["pending"] == [f"{who}@example.org"] and r.json()["own"] == []  # counts once confirmed (M3)
    login(client, "me")
    for who in ("anna", "bob"):
        r = client.post(f"{API}/inbox/own/approve", json={"user_id": people[who], "address": f"{who}@example.org"})
        assert r.json()["own"] == [f"{who}@example.org"], r.text


def _shared(client):
    login(client, "me")
    sp = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    return [d["title"] for d in client.get(f"{API}/documents", params={"space_id": sp}).json()["items"]] if sp else []


def test_own_addresses_are_unique_and_each_person_keeps_their_lists(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    login(client, "bob")
    r = client.post(f"{API}/inbox/senders", json={"own": ["bob@example.org", "anna@example.org"], "allowed": ["@stadtwerke.de"]})
    # never confirmed for bob, and the answer does not say the address is taken (M3)
    assert r.status_code == 200 and r.json()["own"] == ["bob@example.org"] and r.json()["pending"] == ["anna@example.org"]
    assert client.post(f"{API}/inbox/senders", json={"user_id": people["anna"], "own": ["x@example.org"]}).status_code == 403
    assert client.post(f"{API}/inbox/senders", json={"own": ["@example.org"]}).json()["code"] == "bad_address"
    assert client.post(f"{API}/inbox", json={"domain": "evil.example"}).status_code == 403  # the domain stays admin-only
    mine = client.get(f"{API}/inbox").json()
    assert mine["own"] == {people["bob"]: ["bob@example.org"]} and mine["allowed"] == {people["bob"]: ["@stadtwerke.de"]}
    assert mine["pending"] == {people["bob"]: ["anna@example.org"]}
    login(client, "me")  # administrators edit everyone's
    r = client.post(f"{API}/inbox/senders", json={"user_id": people["anna"], "own": ["anna@example.org", "a.schmidt@example.org"],
                                                  "allowed": ["rechnung@stadtwerke.de", "@stadtwerke.de"]})
    assert r.json()["own"] == ["a.schmidt@example.org", "anna@example.org"]
    everyone = client.get(f"{API}/inbox").json()
    assert set(everyone["own"]) == {people["anna"], people["bob"]} and everyone["shared_addresses"] == ["eingang", "inbox"]


def test_old_single_sender_list_is_migrated(client, people):
    from app import db, inbox, models as m
    from app.auth import User
    with db.SessionLocal() as s:
        s.get(User, people["anna"]).email = "Anna@Example.org"
        s.add(m.Setting(key="inbox", value={"domain": "docs.example.com", "require_sender": True,
                                            "senders": {people["anna"]: ["anna@example.org", "@stadtwerke.de"]}}))
        s.commit()
        cfg = inbox.settings_of(s)
    assert cfg["own"] == {people["anna"]: ["anna@example.org"]}
    assert cfg["allowed"] == {people["anna"]: ["anna@example.org", "@stadtwerke.de"]} and "senders" not in cfg


def test_markers_in_subject_assign_and_tag_and_are_removed(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    r = _send(client, "anna@example.org", "eingang@docs.example.com", "Fwd: Stromrechnung @anna #steuer")
    assert r.status_code == 200, r.text
    login(client, "anna")
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert d["fields"]["mail_subject"] == "Fwd: Stromrechnung" and [t["name"] for t in d["tags"]] == ["Steuer"]
    assert d["suggestions"]["_recipient"]["by"] == "marker"
    # in the body, before the forwarded part; markers in the quoted part do not count; the stored note has none
    body = "@anna #steuer\nbitte ablegen\n\n---------- Forwarded message ---------\nFrom: x@y.de\n@bob #privat\n"
    r = _send(client, "anna@example.org", "eingang@docs.example.com", "Fwd: Abschlag", body, attachment=None)
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert d["title"] == "Fwd: Abschlag" and [t["name"] for t in d["tags"]] == ["Steuer"]
    assert _shared(client) == []


def test_bob_cannot_route_into_annas_space(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    r = _send(client, "bob@example.org", "bob@docs.example.com", "Fwd: Rechnung @anna")
    assert r.status_code == 200, r.text
    login(client, "anna")
    assert titles(client) == []
    # the address (bob's) wins over the forbidden @name, never the shared inbox (third review M1)
    login(client, "bob")
    d = client.get(f"{API}/documents").json()["items"]
    assert [x["title"] for x in d] == ["rechnung"]
    assert "Not assigned to @anna" in client.get(f"{API}/documents/{d[0]['id']}").json()["note"]
    assert _shared(client) == []
    # sent to the shared-inbox address, a forbidden @name holds the mail there for an administrator
    r = _send(client, "bob@example.org", "eingang@docs.example.com", "Fwd: Rechnung 2 @anna", attachment="Rechnung 4712")
    assert r.status_code == 200 and _shared(client) == ["rechnung"]
    # with a group's write right on anna's space, bob may
    login(client, "me")
    g = client.post(f"{API}/groups", json={"name": "Familie"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    anna = login(client, "anna")
    own = next(s for s in anna["spaces"] if s["access"] == "owner")
    client.post(f"{API}/spaces/{own['id']}/groups", json={"group_id": g["id"], "access": "write"})
    r = _send(client, "bob@example.org", "bob@docs.example.com", "Fwd: Rechnung 3 @anna", attachment="Rechnung 4713")
    assert r.status_code == 200
    login(client, "anna")
    assert titles(client) == ["rechnung"]


def test_markers_only_from_own_addresses_and_unclear_names_go_to_the_shared_inbox(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    # an allowed external sender writing "@bob" decides nothing: the address (anna) counts
    r = _send(client, "rechnung@stadtwerke.de", "anna@docs.example.com", "Rechnung @bob")
    assert r.status_code == 200
    login(client, "anna")
    assert titles(client) == ["rechnung"]
    # unknown or two different @names sent to her own address: anna keeps them, with a note; never the shared inbox
    _send(client, "anna@example.org", "anna@docs.example.com", "Fwd: X @niemandhier", attachment="Brief X")
    _send(client, "anna@example.org", "anna@docs.example.com", "Fwd: Y @anna @bob", attachment="Brief Y")
    login(client, "anna")
    assert titles(client) == ["rechnung", "rechnung", "rechnung"]
    assert _shared(client) == []
    # to the shared-inbox address: held there
    _send(client, "anna@example.org", "eingang@docs.example.com", "Fwd: Z @niemandhier", attachment="Brief Z1")
    assert len(_shared(client)) == 1
    # strangers cannot use the shared-inbox address
    r = _send(client, "fremd@example.net", "eingang@docs.example.com", "Hallo", attachment="Brief Z")
    assert r.status_code == 403


def test_shared_inbox_address_uses_the_letter(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    r = _send(client, "rechnung@stadtwerke.de", "eingang@docs.example.com", "Ihre Rechnung", attachment=LETTER)
    assert r.status_code == 200, r.text
    login(client, "anna")
    assert titles(client) == ["rechnung"]
    _send(client, "rechnung@stadtwerke.de", "inbox@docs.example.com", "Ohne Anschrift", attachment="Nur Text ohne Namen")
    assert _shared(client) == ["rechnung"]


def test_markers_in_a_plain_imap_mailbox(client, monkeypatch, people):
    """A plain mailbox (no catch-all) fetched by IMAP: markers work; a refused @name stays in the mailbox's space."""
    import imaplib
    from test_mail import FakeImap, public_dns
    public_dns(monkeypatch)
    _setup(client, monkeypatch, people)
    FakeImap.instances = []
    FakeImap.folders = {"INBOX": {
        1: {"raw": _mail("anna@example.org", "docs@mail.example", "Fwd: Strom @anna #steuer", attachment="Strom 1"), "flags": set()},
        2: {"raw": _mail("bob@example.org", "docs@mail.example", "Fwd: Bobs @anna", attachment="Strom 2"), "flags": set()}}}
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeImap)
    login(client, "me")
    bid = client.post(f"{API}/mailboxes", json={"name": "Post", "host": "imap.example", "username": "x", "password": "pw",
                                               "folder": "INBOX", "store_mail": False}).json()["id"]
    assert client.post(f"{API}/mailboxes/{bid}/fetch").json()["documents"] == 2
    assert [d["title"] for d in client.get(f"{API}/documents").json()["items"]] == ["rechnung"]  # bob's stayed with the mailbox
    note = client.get(f"{API}/documents/{client.get(f'{API}/documents').json()['items'][0]['id']}").json()["note"]
    assert "@anna" in note
    login(client, "anna")
    docs = client.get(f"{API}/documents").json()["items"]
    assert [d["title"] for d in docs] == ["rechnung"] and [t["name"] for t in docs[0]["tags"]] == ["Steuer"]


def test_marker_note_is_in_the_readers_language(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    login(client, "bob")
    assert client.post(f"{API}/account/language", json={"lang": "de"}).status_code == 200
    r = _send(client, "bob@example.org", "bob@docs.example.com", "Fwd: Rechnung @anna")
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents").json()["items"]
    note = client.get(f"{API}/documents/{d[0]['id']}").json()["note"]
    assert "Nicht @anna zugeordnet" in note and "Not assigned" not in note
    # anna reads French: nothing reaches her, and her language never decides bob's note
    login(client, "anna")
    assert client.post(f"{API}/account/language", json={"lang": "fr"}).status_code == 200
    login(client, "bob")
    assert client.post(f"{API}/account/language", json={"lang": "ja"}).status_code == 200
    _send(client, "bob@example.org", "bob@docs.example.com", "Fwd: Strom @anna", attachment="Strom 4713")
    notes = [client.get(f"{API}/documents/{x['id']}").json()["note"] for x in client.get(f"{API}/documents").json()["items"]]
    assert any("@anna に割り当てていません" in (n or "") for n in notes)


def test_marker_note_texts():
    from app.inbox import marker_note
    route = {"refused": "not_allowed", "markers": ["anna", "bob"]}
    assert marker_note(route) == "Not assigned to @anna, @bob: unclear or not allowed for this sender."
    assert marker_note(route, "de").startswith("Nicht @anna, @bob zugeordnet")
    assert marker_note(route, "xx") == marker_note(route)  # unknown language: English
    assert marker_note({"refused": None, "markers": ["anna"]}, "de") is None
