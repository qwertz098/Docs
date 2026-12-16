"""IMAP with a fake server: only the configured folder, keyword filter, tags in and out, filed marker."""
from email.message import EmailMessage

import pytest

API = "/api/v1"


def mail(n: int, subject: str, attachment: bytes | None = None) -> bytes:
    m = EmailMessage()
    m["From"] = "Stadtwerke <rechnung@stadtwerke.example>"
    m["To"] = "me@example.org"
    m["Subject"] = subject
    m["Message-ID"] = f"<m{n}@example>"
    m.set_content(f"Ihre Rechnung {n}")
    if attachment:
        m.add_attachment(attachment, maintype="text", subtype="plain", filename=f"rechnung{n}.txt")
    return m.as_bytes()


class FakeImap:
    instances: list["FakeImap"] = []
    messages: dict = {}
    folders = {"Belege": {}, "INBOX": {}}

    def __init__(self, host, port, timeout=None):
        self.selected = None
        self.stored: list = []
        FakeImap.instances.append(self)

    def login(self, user, password):
        assert password == "pw"
        return "OK", [b""]

    def select(self, folder, readonly=False):
        name = folder.strip('"')
        if name not in self.folders:
            return "NO", [b""]
        self.selected, self.readonly = name, readonly
        return "OK", [str(len(self.folders[name])).encode()]

    def response(self, code):
        return code, [b"7" if code == "UIDVALIDITY" else b"(\\Flagged \\Seen \\*)"]

    def uid(self, cmd, *args):
        box = self.folders[self.selected]
        if cmd == "SEARCH":
            crit = list(args[1:])
            uids = sorted(box)
            if "UID" in crit:
                lo = int(crit[crit.index("UID") + 1].split(":")[0])
                uids = [u for u in uids if u >= lo]
            if "KEYWORD" in crit:
                kw = crit[crit.index("KEYWORD") + 1]
                uids = [u for u in uids if kw in box[u]["flags"]]
            if "UNKEYWORD" in crit:
                kw = crit[crit.index("UNKEYWORD") + 1]
                uids = [u for u in uids if kw not in box[u]["flags"]]
            return "OK", [" ".join(map(str, uids)).encode()]
        if cmd == "FETCH":
            u = int(args[0])
            flags = " ".join(box[u]["flags"])
            return "OK", [(f"{u} (UID {u} FLAGS ({flags}) BODY[] {{{len(box[u]['raw'])}}}".encode(), box[u]["raw"]), b")"]
        if cmd == "STORE":
            assert not self.readonly, "wrote to a read-only folder"
            u, op, flags = int(args[0]), args[1], args[2].strip("()").split()
            for f in flags:
                (box[u]["flags"].add if op == "+FLAGS" else box[u]["flags"].discard)(f)
            self.stored.append((u, op, flags))
            return "OK", [b""]
        raise AssertionError(cmd)

    def list(self, *a):
        raise AssertionError("Docs must not list folders")

    def logout(self):
        return "BYE", [b""]


def public_dns(monkeypatch):
    """Test names (*.example) resolve to a public address: the IMAP connection is pinned to a checked address (S14)."""
    import ipaddress
    from app import net
    real = net._resolve
    monkeypatch.setattr(net, "_resolve", lambda host: [ipaddress.ip_address("93.184.216.34")] if host.endswith(".example") else real(host))


@pytest.fixture()
def imap(monkeypatch):
    import imaplib
    public_dns(monkeypatch)
    FakeImap.instances = []
    FakeImap.folders = {"INBOX": {1: {"raw": mail(1, "Privat"), "flags": {"\\Seen"}}},
                        "Belege": {5: {"raw": mail(5, "Strom Dezember", b"Betrag 88,20 EUR"), "flags": {"Steuer", "\\Flagged"}},
                                   6: {"raw": mail(6, "Newsletter"), "flags": set()}}}
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeImap)
    return FakeImap


def box(client, **kw):
    body = {"name": "Belege", "host": "imap.example", "username": "me", "password": "pw", "folder": "Belege", **kw}
    r = client.post(f"{API}/mailboxes", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["has_password"] and "password" not in r.json()
    return r.json()["id"]


def test_folder_only_keyword_filter_tags_and_filed_marker(client, imap):
    bid = box(client, only_keyword="Steuer", read_only=False, store_mail=True)
    t = client.post(f"{API}/mailboxes/{bid}/test").json()
    assert t["matching"] == 1 and t["keywords_allowed"]
    r = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert r["new"] == 1 and r["documents"] == 2 and r["failed"] == 0
    assert all(i.selected == "Belege" for i in imap.instances)  # never another folder
    assert "DocsFiled" in imap.folders["Belege"][5]["flags"] and imap.folders["Belege"][6]["flags"] == set()
    docs = client.get(f"{API}/documents").json()["items"]
    names = {t["name"] for d in docs for t in d["tags"]}
    assert {"Steuer", "todo"} <= names
    again = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert again["new"] == 0
    mail_doc = [d for d in docs if d["title"] == "Strom Dezember"][0]
    client.post(f"{API}/documents/{mail_doc['id']}/tags", json={"add": ["Wohnung", "done"]})
    flags = imap.folders["Belege"][5]["flags"]
    assert "Wohnung" in flags and "\\Flagged" not in flags


def test_read_only_mailbox_writes_nothing(client, imap):
    bid = box(client, read_only=True)
    r = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert r["new"] == 2
    assert all(not i.stored for i in imap.instances)
    d = client.get(f"{API}/documents").json()["items"][0]
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["X"]})
    assert all(not i.stored for i in imap.instances)


def test_no_own_mailboxes_when_attached_to_erp(client, imap, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "erp_url", "http://erp")
    r = client.post(f"{API}/mailboxes", json={"name": "x", "host": "h", "folder": "Belege"})
    assert r.status_code == 409


def test_imap_connects_to_the_checked_address(client, monkeypatch):
    """S14 for IMAP: the name is looked up once and checked; the connection goes to that address (no second lookup),
    while TLS still checks the certificate against the name. A name resolving to an internal address is refused."""
    import ipaddress
    import socket as socketlib
    from app import mail, net
    from app import models as m
    from app.commands import CommandError
    answers = {"mail.example": ["93.184.216.34"], "rebind.example": ["127.0.0.1"]}
    monkeypatch.setattr(net, "_resolve", lambda host: [ipaddress.ip_address(a) for a in answers.get(host, [])])
    connected = []

    def create_connection(address, timeout=None):
        connected.append(address)
        raise OSError("stop")  # the test ends here: the address is what counts
    monkeypatch.setattr(mail.socket, "create_connection", create_connection)
    monkeypatch.setattr(socketlib, "getaddrinfo", lambda *a, **k: (_ for _ in ()).throw(AssertionError("second lookup")))
    b = m.Mailbox(name="x", host="mail.example", port=993, security="ssl", username="u", folder="INBOX")
    with pytest.raises(CommandError) as e:
        mail.connect(b)
    assert e.value.status == 502 and connected == [("93.184.216.34", 993)]
    for host, code in (("rebind.example", "internal_address"), ("nowhere.example", "unresolvable")):
        b.host = host
        with pytest.raises(CommandError) as e:
            mail.connect(b)
        assert e.value.code == code
    assert connected == [("93.184.216.34", 993)]


def test_mailbox_tags_and_mailbox_condition(client, imap):
    """A mailbox's own tags on every document from it, and workflows on "added" see the mailbox by name (owner
    2026-12-16: „z.b. gesendet vs. posteingang“): they run once mailbox, tags and route are set."""
    wf = client.post(f"{API}/workflows", json={"name": "Ausgehend", "trigger": {"type": "added"},
                                               "conditions": [{"field": "mailbox", "op": "is", "value": "Gesendet"},
                                                              {"field": "tag", "op": "has", "value": "ausgehend"}],
                                               "actions": [{"type": "add_tags", "tags": ["Ausgang"]}]})
    assert wf.status_code == 200, wf.text
    bid = box(client, name="Gesendet", tags=[" ausgehend ", "", "Ausgehend"], store_mail=True)
    assert client.get(f"{API}/mailboxes").json()["items"][0]["tags"] == ["ausgehend"]
    r = client.post(f"{API}/mailboxes/{bid}/fetch").json()
    assert r["documents"] >= 1
    docs = client.get(f"{API}/documents").json()["items"]
    assert docs and all({"ausgehend", "Ausgang"} <= {t["name"] for t in d["tags"]} for d in docs)
    # the mailbox's own tags are set in Docs only: they go to no mail on the server as keywords
    assert not any("ausgehend" in f.lower() for i in imap.instances for _, _, flags in i.stored for f in flags)


def test_mailbox_condition_does_not_match_other_mailboxes_or_uploads(client, imap):
    client.post(f"{API}/workflows", json={"name": "Nur Gesendet", "trigger": {"type": "added"},
                                         "conditions": [{"field": "mailbox", "op": "is", "value": "Gesendet"}],
                                         "actions": [{"type": "add_tags", "tags": ["Ausgang"]}]})
    bid = box(client, name="Posteingang", tags=["eingehend"])
    client.post(f"{API}/mailboxes/{bid}/fetch")
    assert client.post(f"{API}/documents/upload", files={"files": ("x.txt", b"hello upload", "text/plain")}).status_code == 200
    docs = client.get(f"{API}/documents").json()["items"]
    assert len(docs) >= 2
    assert not any("Ausgang" in {t["name"] for t in d["tags"]} for d in docs)
    assert any("eingehend" in {t["name"] for t in d["tags"]} for d in docs)
