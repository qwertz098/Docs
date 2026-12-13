"""The marker #mail, mailboxes keeping only attachments by default, a mail and its attachments linked as one group, and
mails forwarded as an attachment (owner 2026-12-13: „nur der Mail-Tag, der ist natürlich so. Ansonsten defaultmäßig
aus, dass alle Mails gespeichert werden“; „Ja, die beiden kleinen Punkte mitbauen“). Invented data throughout."""
import hashlib
import imaplib
from email.message import EmailMessage

from conftest import pdf_with_text
from msgfile import outlook
from test_core import API
from test_groups import login
from test_mail import FakeImap, public_dns
from test_mail_markers import H, _mail, _send, _setup


def _docs(client) -> dict[str, dict]:
    """My documents by title, in full."""
    return {d["title"]: client.get(f"{API}/documents/{d['id']}").json() for d in client.get(f"{API}/documents", params={"limit": 100}).json()["items"]}


def _imap(monkeypatch, *raws: bytes) -> None:
    public_dns(monkeypatch)
    FakeImap.instances = []
    FakeImap.folders = {"INBOX": {i: {"raw": raw, "flags": set()} for i, raw in enumerate(raws, 1)}}
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeImap)


def _box(client, **kw) -> str:
    r = client.post(f"{API}/mailboxes", json={"name": "Post", "host": "imap.example", "username": "x", "password": "pw", "folder": "INBOX", **kw})
    assert r.status_code == 200, r.text
    return r.json()["id"]


# --- #mail -----------------------------------------------------------------------------------------------------------

def test_mail_marker_at_the_own_receiver_keeps_mail_and_attachment_linked(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    login(client, "me")
    client.post(f"{API}/tags", json={"name": "mail"})  # a tag of that name is not what #mail means
    r = _send(client, "anna@example.org", "anna@docs.example.com", "Fwd: Stromrechnung #mail #steuer", body="#mail\nbitte ablegen")
    assert r.status_code == 200, r.text
    assert len(r.json()["documents"]) == 2
    login(client, "anna")
    docs = _docs(client)
    assert set(docs) == {"Fwd: Stromrechnung", "rechnung"}  # the marker is gone from the title
    mail, pdf = docs["Fwd: Stromrechnung"], docs["rechnung"]
    assert mail["files"][0]["content_type"] == "message/rfc822"
    assert [t["name"] for t in mail["tags"]] == ["Steuer"] == [t["name"] for t in pdf["tags"]]  # no tag "mail"
    assert "#mail" not in (pdf["note"] or "") and "#mail" not in mail["fields"]["mail_subject"]
    assert "Mail text" not in (pdf["note"] or "")  # the mail is kept: its text is not repeated as a note
    assert mail["mail_group"] == {"subject": "Fwd: Stromrechnung", "part": "mail", "mail": None, "mail_kept": True,
                                  "attachments": [{"id": pdf["id"], "title": "rechnung"}], "hidden": 0}
    assert pdf["mail_group"]["mail"] == {"id": mail["id"], "title": "Fwd: Stromrechnung"} and pdf["mail_group"]["part"] == "attachment"
    # without the marker the receiver keeps only the attachment, the mail text as its note
    r = _send(client, "anna@example.org", "anna@docs.example.com", "Fwd: Abschlag", body="Abschlag Januar", attachment="Abschlag 2027")
    login(client, "anna")
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert len(r.json()["documents"]) == 1 and "Abschlag Januar" in d["note"]
    assert d["mail_group"] == {"subject": "Fwd: Abschlag", "part": "attachment", "mail": None, "mail_kept": False, "attachments": [], "hidden": 0}


def test_mail_marker_only_from_own_addresses(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    r = _send(client, "rechnung@stadtwerke.de", "anna@docs.example.com", "Rechnung #mail")
    assert r.status_code == 200 and len(r.json()["documents"]) == 1  # an allowed external sender: #mail decides nothing
    login(client, "anna")
    assert list(_docs(client)) == ["rechnung"]


def test_mailbox_keeps_only_attachments_by_default_and_mail_marker_keeps_the_mail(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    _imap(monkeypatch,
          _mail("anna@example.org", "docs@mail.example", "Fwd: Versicherung #Mail", attachment="Police 2027"),
          _mail("rechnung@stadtwerke.de", "docs@mail.example", "Strom", body="Ihre Rechnung", attachment="Strom 2027"),
          _mail("rechnung@stadtwerke.de", "docs@mail.example", "Nur Text", body="Ohne Anhang", attachment=None),
          _mail("anna@example.org", "docs@mail.example", "Notiz #mail", body="Bitte merken", attachment=None))
    login(client, "anna")
    bid = _box(client)  # no store_mail given: off for a new mailbox
    assert client.get(f"{API}/mailboxes").json()["items"][0]["store_mail"] is False
    r = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert r["new"] == 4 and r["documents"] == 4 and r["failed"] == 0, r
    docs = _docs(client)
    # #mail (any case): the mail and its attachment; the marker removed although no other marker decided anything
    assert sorted(docs) == ["Fwd: Versicherung", "Notiz", "rechnung"] and len(client.get(f"{API}/documents").json()["items"]) == 4
    assert docs["Notiz"]["files"][0]["content_type"] == "message/rfc822" and docs["Notiz"]["fields"]["mail_subject"] == "Notiz"
    items = [client.get(f"{API}/documents/{d['id']}").json() for d in client.get(f"{API}/documents").json()["items"] if d["title"] == "rechnung"]
    police = next(d for d in items if d["mail_group"]["mail"])
    strom = next(d for d in items if not d["mail_group"]["mail"])
    assert police["mail_group"]["mail"]["id"] == docs["Fwd: Versicherung"]["id"]
    assert strom["mail_group"]["mail_kept"] is False and "Ihre Rechnung" in strom["note"]  # only the attachment, the text as note
    assert "Nur Text" not in docs  # a plain mailbox: a mail without attachments is not kept without #mail
    assert not any(t["name"].lower() == "mail" for t in client.get(f"{API}/tags").json()["items"])


def test_existing_mailbox_keeps_its_setting(client, monkeypatch):
    from app import db, models as m
    public_dns(monkeypatch)
    bid = _box(client, store_mail=True)
    r = client.post(f"{API}/mailboxes", json={"id": bid, "name": "Post 2", "host": "imap.example", "username": "x", "folder": "INBOX"})
    assert r.status_code == 200 and r.json()["store_mail"] is True  # saved without the field: unchanged
    assert client.post(f"{API}/mailboxes", json={"id": bid, "name": "Post 2", "host": "imap.example", "username": "x", "folder": "INBOX",
                                                 "store_mail": False}).json()["store_mail"] is False
    with db.SessionLocal() as s:  # a mailbox from before keeps what it had (no migration flips it)
        s.add(m.Mailbox(id="old", name="Alt", host="imap.example", port=993, security="ssl", folder="INBOX", store_mail=True,
                        space_id=s.get(m.Mailbox, bid).space_id))
        s.commit()
        assert s.get(m.Mailbox, "old").store_mail is True and m.Mailbox(name="Neu").store_mail is None
        neu = m.Mailbox(name="Neu", host="h", port=993, security="ssl", folder="INBOX", space_id=s.get(m.Mailbox, bid).space_id)
        s.add(neu)
        s.flush()
        assert neu.store_mail is False  # the column's default for new ones
        s.rollback()


def test_markers_parse_mail_as_control_word():
    from app.inbox import drop_mail_marker, markers
    mk = markers("Fwd: Rechnung #MAIL #steuer @anna", "#mail #mails\nText")
    assert mk["mail"] is True and mk["tags"] == ["steuer", "mails"] and mk["subject"] == "Fwd: Rechnung" and mk["text"] == "Text"
    assert markers("Rechnung #mailing", "")["mail"] is False
    assert drop_mail_marker("Notiz #mail #steuer") == "Notiz #steuer"


# --- groups and rights -----------------------------------------------------------------------------------------------

def test_group_shows_only_what_the_reader_may_read(client, monkeypatch, people):
    from app import db, models as m
    from app.auth import personal_space
    from app.auth import User
    _setup(client, monkeypatch, people)
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "anna@example.org", "anna@docs.example.com", "Fwd: Zwei Belege #mail"
    msg.set_content("Zwei Belege")
    msg.add_attachment(pdf_with_text("Beleg A 1"), maintype="application", subtype="pdf", filename="a.pdf")
    msg.add_attachment(pdf_with_text("Beleg B 2"), maintype="application", subtype="pdf", filename="b.pdf")
    r = client.post(f"{API}/inbox/receive", content=msg.as_bytes(), headers={**H, "X-Envelope-To": "anna@docs.example.com"})
    assert r.status_code == 200 and len(r.json()["documents"]) == 3, r.text
    login(client, "anna")
    docs = _docs(client)
    with db.SessionLocal() as s:  # b.pdf ends up in bob's space (moved by someone who may)
        s.get(m.Document, docs["b"]["id"]).space_id = personal_space(s, s.get(User, people["bob"])).id
        s.commit()
    a = client.get(f"{API}/documents/{docs['a']['id']}").json()["mail_group"]
    assert a["mail"]["id"] == docs["Fwd: Zwei Belege"]["id"] and a["attachments"] == [] and a["hidden"] == 1
    assert docs["b"]["id"] not in str(a)
    login(client, "bob")
    b = client.get(f"{API}/documents/{docs['b']['id']}").json()["mail_group"]
    assert b["mail"] is None and b["mail_kept"] is True and b["hidden"] == 2 and b["subject"] == "Fwd: Zwei Belege"
    # in the trash: left out
    login(client, "anna")
    assert client.delete(f"{API}/documents/{docs['a']['id']}").status_code == 200
    g = client.get(f"{API}/documents/{docs['Fwd: Zwei Belege']['id']}").json()["mail_group"]
    assert g["attachments"] == [] and g["hidden"] == 1


# --- forwarded as an attachment --------------------------------------------------------------------------------------

def _original(n: int, attachment: str) -> EmailMessage:
    inner = EmailMessage()
    inner["From"] = "Stadtwerke Musterstadt <rechnung@stadtwerke.de>"
    inner["To"] = "anna@example.org"
    inner["Subject"] = f"Ihre Stromrechnung {n}/2026"
    inner["Date"] = "Tue, 01 Dec 2026 09:30:00 +0100"
    inner["Message-ID"] = f"<orig-{n}@stadtwerke.de>"
    inner["Received"] = "from mx.stadtwerke.de by mail.example.org; Tue, 01 Dec 2026 09:30:05 +0100"
    inner.set_content("Sehr geehrte Frau Schmidt,\nanbei Ihre Rechnung.")
    inner.add_attachment(pdf_with_text(attachment), maintype="application", subtype="pdf", filename=f"rechnung-{n}.pdf")
    return inner


def _forward(inner: EmailMessage | None, subject: str, filename: str | None = "Ihre Stromrechnung.eml", msg_file: bytes | None = None,
             to: str = "anna@docs.example.com", body: str = "") -> bytes:
    """Thunderbird: a message/rfc822 part named after the subject; Outlook to the internet: the same without a name, or
    the item as an .msg file."""
    outer = EmailMessage()
    outer["From"], outer["To"], outer["Subject"] = "Anna Schmidt <anna@example.org>", to, subject
    outer["Message-ID"] = f"<fwd-{abs(hash(subject))}@example.org>"
    outer.set_content(body or "\n")
    if inner is not None:
        outer.add_attachment(inner, disposition="attachment", filename=filename)
    if msg_file is not None:
        outer.add_attachment(msg_file, maintype="application", subtype="octet-stream", filename="Ihre Stromrechnung.msg")
    return outer.as_bytes()


def _check_original(client, title: str, pdf_title: str) -> tuple[dict, dict]:
    docs = _docs(client)
    assert set(docs) == {title, pdf_title}, set(docs)  # the forwarding mail itself is not kept
    mail, pdf = docs[title], docs[pdf_title]
    view = client.get(f"{API}/documents/{mail['id']}/mail").json()
    assert "rechnung@stadtwerke.de" in view["sender"] and (view["date"] or "").startswith("2026-12-01"), view
    assert "anna@example.org" in mail["fields"]["mail_forwarded_by"] and "stadtwerke" in mail["fields"]["mail_from"]
    assert pdf["fields"]["mail_from"].endswith("<rechnung@stadtwerke.de>") and pdf["fields"]["mail_subject"] == title
    assert mail["mail_group"]["attachments"] == [{"id": pdf["id"], "title": pdf_title}] and pdf["mail_group"]["mail"]["id"] == mail["id"]
    assert [t["name"] for t in mail["tags"]] == ["Steuer"] == [t["name"] for t in pdf["tags"]]  # the forwarder's #tag counts
    return mail, pdf


def test_forwarded_as_attachment_thunderbird_at_the_own_receiver(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    raw = _forward(_original(12, "Strom 12 Betrag 88,20"), "Fwd: Ihre Stromrechnung 12/2026 #steuer")
    r = client.post(f"{API}/inbox/receive", content=raw, headers={**H, "X-Envelope-To": "anna@docs.example.com"})
    assert r.status_code == 200 and len(r.json()["documents"]) == 2, r.text
    login(client, "anna")
    mail, _ = _check_original(client, "Ihre Stromrechnung 12/2026", "rechnung-12")
    assert mail["files"][0]["filename"] == "Ihre Stromrechnung.eml"


def test_forwarded_as_attachment_outlook_without_a_name_and_as_msg_file(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    raw = _forward(_original(11, "Strom 11 Betrag 70,10"), "WG: Ihre Stromrechnung #steuer #mail", filename=None)
    assert client.post(f"{API}/inbox/receive", content=raw, headers={**H, "X-Envelope-To": "anna@docs.example.com"}).status_code == 200
    login(client, "anna")
    _check_original(client, "Ihre Stromrechnung 11/2026", "rechnung-11")  # #mail: the original takes the forwarding mail's place
    for d in client.get(f"{API}/documents").json()["items"]:
        client.delete(f"{API}/documents/{d['id']}")
    # an Outlook item (.msg) attached as a file, fetched from a plain mailbox that keeps only attachments: kept bit for bit
    item = outlook("Ihre Stromrechnung 10/2026", "Stadtwerke Musterstadt", "rechnung@stadtwerke.de", body="Anbei Ihre Rechnung.",
                   headers="From: Stadtwerke Musterstadt <rechnung@stadtwerke.de>\r\nDate: Tue, 01 Dec 2026 09:30:00 +0100\r\n",
                   attachments=[("rechnung-10.pdf", pdf_with_text("Strom 10 Betrag 65,00"))])
    _imap(monkeypatch, _forward(None, "WG: Ihre Stromrechnung #steuer @anna", msg_file=item, to="docs@mail.example"))
    bid = _box(client)
    r = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert r["documents"] == 2 and r["failed"] == 0, r
    mail, _ = _check_original(client, "Ihre Stromrechnung 10/2026", "rechnung-10")
    assert mail["files"][0]["sha256"] == hashlib.sha256(item).hexdigest() and mail["files"][0]["content_type"] == "application/vnd.ms-outlook"


def test_two_forwarded_mails_are_two_groups(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    outer = EmailMessage()
    outer["From"], outer["To"], outer["Subject"] = "anna@example.org", "anna@docs.example.com", "Fwd: zwei Rechnungen"
    outer.set_content("zwei")
    outer.add_attachment(_original(8, "Strom 8"), disposition="attachment", filename="acht.eml")
    outer.add_attachment(_original(9, "Strom 9"), disposition="attachment", filename="neun.eml")
    outer.add_attachment(pdf_with_text("Begleitschreiben"), maintype="application", subtype="pdf", filename="begleit.pdf")
    r = client.post(f"{API}/inbox/receive", content=outer.as_bytes(), headers={**H, "X-Envelope-To": "anna@docs.example.com"})
    assert r.status_code == 200 and len(r.json()["documents"]) == 5, r.text
    login(client, "anna")
    docs = _docs(client)
    assert docs["rechnung-8"]["mail_group"]["mail"]["title"] == "Ihre Stromrechnung 8/2026"
    assert docs["Ihre Stromrechnung 9/2026"]["mail_group"]["attachments"] == [{"id": docs["rechnung-9"]["id"], "title": "rechnung-9"}]
    begleit = docs["begleit"]["mail_group"]  # the forwarding mail's own file: its own group, the forwarding mail not kept
    assert begleit["subject"] == "Fwd: zwei Rechnungen" and begleit["mail_kept"] is False and "zwei" in docs["begleit"]["note"]


def test_split_takes_an_eml_file_and_the_sandbox_reads_msg_attachments():
    import email
    from email import policy
    from app import mailparts, sandbox_server
    inner = _original(7, "Strom 7").as_bytes()
    outer = EmailMessage()
    outer["From"], outer["Subject"] = "anna@example.org", "Fwd"
    outer.set_content("x")
    outer.add_attachment(inner, maintype="application", subtype="octet-stream", filename="original.eml")
    raw = outer.as_bytes()
    d = mailparts.split(email.message_from_bytes(raw, policy=policy.default), raw, "Fwd", keep=True)
    assert [g.original for g in d.groups] == [True] and d.groups[0].mail.data == inner and d.groups[0].mail.name == "original.eml"
    assert [f.name for f in d.groups[0].attachments] == ["rechnung-7.pdf"] and d.groups[0].subject == "Ihre Stromrechnung 7/2026"
    item = outlook("Betreff", "S", "s@example.org", body="b", attachments=[("klein.txt", b"klein"), ("gross.bin", b"x" * 5000)])
    out = sandbox_server.work("msg_parts", item, "", "", opt="4096")
    assert [a["name"] for a in out["attachments"]] == ["klein.txt"] and out["dropped"] == ["gross.bin: larger than 0 MB"]
    assert out["subject"] == "Betreff"


# --- #tag in a plain mailbox -----------------------------------------------------------------------------------------

def _plain_tags(client, people) -> None:
    """After fetching: the forward from anna's own address stays with the mailbox (me) with its known #tag set and the
    unknown word only suggested; an allowed external sender's #tag is ignored; nothing reaches anna."""
    login(client, "me")
    docs = {d["title"]: client.get(f"{API}/documents/{d['id']}").json() for d in client.get(f"{API}/documents").json()["items"]}
    assert set(docs) == {"Fwd: Abschlag", "Rechnung Strom #steuer"}, set(docs)
    mine = docs["Fwd: Abschlag"]  # kept with #mail; the markers are gone from the title
    assert [t["name"] for t in mine["tags"] if t["name"] != "todo"] == ["Steuer"]
    assert any(x["name"] == "wohnungxy" and not x["existing"] for x in mine["suggestions"].get("tags", []))
    assert not any(t["name"].lower() == "wohnungxy" for t in client.get(f"{API}/tags").json()["items"])  # never created
    assert [t["name"] for t in docs["Rechnung Strom #steuer"]["tags"]] == []  # not from someone's own address
    login(client, "anna")
    assert client.get(f"{API}/documents").json()["items"] == []  # stays in the mailbox's space


def _plain_raws() -> list[bytes]:
    return [f"Message-ID: <plain-{i}@example.org>\n".encode() + raw for i, raw in enumerate([
        _mail("anna@example.org", "docs@mail.example", "Fwd: Abschlag #steuer #wohnungxy #mail", attachment=None),
        _mail("rechnung@stadtwerke.de", "docs@mail.example", "Rechnung Strom #steuer", attachment=None)])]


def test_tags_from_own_address_count_in_a_plain_imap_mailbox(client, monkeypatch, people):
    _setup(client, monkeypatch, people)
    _imap(monkeypatch, *_plain_raws())
    login(client, "me")
    bid = _box(client, store_mail=True)
    assert client.post(f"{API}/mailboxes/{bid}/fetch").json()["failed"] == 0
    _plain_tags(client, people)


def test_tags_from_own_address_count_in_a_plain_outlook_mailbox(client, monkeypatch, people):
    from test_m365_mail import FakeOutlook, _box as m365_box, _sign_in_and_choose
    import httpx
    from app import m365
    fake = FakeOutlook()
    monkeypatch.setattr(m365, "TRANSPORT", httpx.MockTransport(fake))
    m365._tokens.clear()
    _setup(client, monkeypatch, people)
    for raw in _plain_raws():
        fake.add("inbox", raw)
    login(client, "me")
    box = _sign_in_and_choose(client, m365_box(client, store_mail=True))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["failed"] == 0
    _plain_tags(client, people)
