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


@pytest.fixture()
def imap(monkeypatch):
    import imaplib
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
    bid = box(client, only_keyword="Steuer", read_only=False)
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
