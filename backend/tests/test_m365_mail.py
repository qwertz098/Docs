"""Outlook mail over Microsoft Graph (m365_mail.py): a person's own mailbox, device-code sign-in, mail folders, delta
paging, MIME through the mail-in path (markers, refused attachments), categories as tags, after-actions, rights – all
against a mocked Microsoft."""
import json
from email.message import EmailMessage
from urllib.parse import parse_qs

import httpx
import pytest

from conftest import pdf_with_text
from test_core import API
from test_groups import login
from test_mail_markers import _setup
from test_review2 import _suspicious

CLIENT = "11111111-2222-3333-4444-555555555555"
GRAPH = "https://graph.microsoft.com/v1.0"


def _mime(sender: str, subject: str, attachment: str | None = "Rechnung 4711", body: str = "Siehe Anhang.", n: int = 0) -> bytes:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, "anna@contoso.com", subject
    msg["Message-ID"] = f"<m{n}@contoso.com>"
    msg.set_content(body)
    if attachment is not None:
        msg.add_attachment(pdf_with_text(attachment), maintype="application", subtype="pdf", filename=f"anhang{n}.pdf")
    return msg.as_bytes()


class FakeOutlook:
    def __init__(self):
        self.folders = {"inbox": {"name": "Posteingang", "parent": "ROOT"}, "rech": {"name": "Rechnungen", "parent": "inbox"},
                        "sent": {"name": "Gesendet", "parent": "ROOT"}}
        self.msgs: dict[str, dict] = {}
        self.log: list[tuple[str, str]] = []  # (folder, message id) changes in order
        self.calls: list[tuple[str, str]] = []
        self.polls = 0
        self.scope = ""
        self.page = 2
        self.n = 0
        self.throttle = False

    def add(self, folder: str, raw: bytes, categories=(), flagged=False) -> str:
        self.n += 1
        mid = f"AAMk{self.n}"
        mid_header = raw.split(b"Message-ID: ", 1)[1].split(b"\n", 1)[0].strip().decode()
        self.msgs[mid] = {"folder": folder, "raw": raw, "categories": list(categories), "flagged": flagged, "read": False, "imid": mid_header}
        self.log.append((folder, mid))
        return mid

    def entry(self, mid: str, folder: str) -> dict:
        v = self.msgs[mid]
        if v["folder"] != folder:
            return {"id": mid, "@removed": {"reason": "deleted"}}
        return {"id": mid, "internetMessageId": v["imid"], "categories": v["categories"], "isRead": v["read"],
                "flag": {"flagStatus": "flagged" if v["flagged"] else "notFlagged"}, "subject": "x"}

    def folder(self, fid: str) -> dict:
        f = self.folders[fid]
        return {"id": fid, "displayName": f["name"], "parentFolderId": f["parent"], "totalItemCount": sum(1 for v in self.msgs.values() if v["folder"] == fid),
                "unreadItemCount": 0, "childFolderCount": sum(1 for x in self.folders.values() if x["parent"] == fid)}

    def __call__(self, req: httpx.Request) -> httpx.Response:
        u = req.url
        self.calls.append((req.method, str(u)))
        if u.host == "login.microsoftonline.com":
            form = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
            if u.path.endswith("/devicecode"):
                self.scope = form["scope"]
                return httpx.Response(200, json={"device_code": "DEV", "user_code": "MAIL-CODE", "verification_uri": "https://microsoft.com/devicelogin",
                                                 "expires_in": 900, "interval": 5})
            if form["grant_type"].endswith("device_code"):
                self.polls += 1
                if self.polls == 1:
                    return httpx.Response(400, json={"error": "authorization_pending"})
                return httpx.Response(200, json={"access_token": "acc", "refresh_token": "ref", "expires_in": 3600})
            return httpx.Response(200, json={"access_token": "acc", "refresh_token": "ref", "expires_in": 3600})
        assert u.host == "graph.microsoft.com" and req.headers["authorization"] == "Bearer acc"
        if self.throttle:
            return httpx.Response(429, json={"error": {"code": "TooManyRequests"}})
        path, q, m = u.path.removeprefix("/v1.0"), dict(u.params), req.method
        if path == "/me":
            return httpx.Response(200, json={"userPrincipalName": "anna@contoso.com"})
        if path == "/me/mailFolders/msgfolderroot":
            return httpx.Response(200, json={"id": "ROOT"})
        if path == "/me/mailFolders":
            return httpx.Response(200, json={"value": [self.folder(f) for f, v in self.folders.items() if v["parent"] == "ROOT"]})
        parts = path.split("/")  # ['', 'me', 'mailFolders' | 'messages', id, ...]
        if parts[2] == "mailFolders":
            fid = parts[3]
            if len(parts) == 4:
                return httpx.Response(200, json=self.folder(fid))
            if parts[4] == "childFolders":
                if m == "POST":
                    name = json.loads(req.content)["displayName"]
                    self.folders[name.lower()] = {"name": name, "parent": fid}
                    return httpx.Response(201, json=self.folder(name.lower()))
                kids = [self.folder(k) for k, v in self.folders.items() if v["parent"] == fid]
                if "$filter" in q:
                    want = q["$filter"].split("'", 1)[1].rsplit("'", 1)[0].replace("''", "'")
                    kids = [k for k in kids if k["displayName"] == want]
                return httpx.Response(200, json={"value": kids})
            if parts[4] == "messages" and parts[5] == "delta":
                assert req.headers.get("prefer") == "odata.maxpagesize=50"
                start, skip = int(q.get("token", 0)), int(q.get("skip", 0))
                ids = list(dict.fromkeys(mid for f, mid in self.log[start:] if f == fid or self.msgs[mid]["folder"] != fid))
                ids = [i for i in ids if self.msgs[i]["folder"] == fid or any(f == fid for f, x in self.log if x == i)]
                page = ids[skip:skip + self.page]
                out: dict = {"value": [self.entry(i, fid) for i in page]}
                if skip + self.page < len(ids):
                    out["@odata.nextLink"] = f"{GRAPH}{path}?token={start}&skip={skip + self.page}"
                else:
                    out["@odata.deltaLink"] = f"{GRAPH}{path}?token={len(self.log)}"
                return httpx.Response(200, json=out)
        if parts[2] == "messages":
            mid = parts[3]
            v = self.msgs[mid]
            if len(parts) == 5 and parts[4] == "$value":
                return httpx.Response(200, content=v["raw"], headers={"content-type": "text/plain"})
            if len(parts) == 5 and parts[4] == "move":
                old = v["folder"]
                v["folder"] = json.loads(req.content)["destinationId"]
                self.log += [(old, mid), (v["folder"], mid)]
                return httpx.Response(201, json={"id": mid})
            if m == "PATCH":
                body = json.loads(req.content)
                if "isRead" in body:
                    v["read"] = body["isRead"]
                if "categories" in body:
                    v["categories"] = body["categories"]
                self.log.append((v["folder"], mid))
                return httpx.Response(200, json={"id": mid})
        return httpx.Response(404, json={"error": {"code": "ErrorItemNotFound"}})


@pytest.fixture()
def outlook(monkeypatch):
    from app import m365
    fake = FakeOutlook()
    monkeypatch.setattr(m365, "TRANSPORT", httpx.MockTransport(fake))
    m365._tokens.clear()
    return fake


def _box(client, **kw) -> dict:
    r = client.post(f"{API}/mailboxes/m365", json={"name": "Outlook", "client_id": CLIENT, "tenant": "common", "store_mail": True, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def _sign_in_and_choose(client, box, folder="inbox") -> dict:
    code = client.post(f"{API}/mailboxes/{box['id']}/m365/signin").json()
    assert code["user_code"] == "MAIL-CODE"
    assert client.post(f"{API}/mailboxes/{box['id']}/m365/poll").json()["status"] == "pending"
    done = client.post(f"{API}/mailboxes/{box['id']}/m365/poll").json()
    assert done["status"] == "done" and done["mailbox"]["m365"]["account"] == "anna@contoso.com"
    r = client.post(f"{API}/mailboxes/{box['id']}/m365/folder", json={"id": box["id"], "folder_id": folder})
    assert r.status_code == 200, r.text
    return r.json()


def test_own_outlook_mailbox_markers_categories_and_move(client, monkeypatch, people, outlook):
    _setup(client, monkeypatch, people)
    outlook.add("inbox", _mime("rechnung@stadtwerke.de", "Stromrechnung", n=1), categories=["Rechnung", "Steuer", "Privat"], flagged=True)
    outlook.add("inbox", _mime("anna@example.org", "Fwd: Versicherung @anna #steuer", "Police 2027", n=2))
    outlook.add("inbox", _mime("unbekannt@example.net", "Werbung", "Angebot", n=3))
    outlook.add("rech", _mime("rechnung@stadtwerke.de", "In einem anderen Ordner", n=4))
    login(client, "anna")  # a person adds her own mailbox, like an IMAP mailbox
    box = _box(client, after="move", categories={"Steuer": "Steuer", "Privat": ""})
    assert box["kind"] == "m365-mail" and box["m365"]["signed_in"] is False and box["m365"]["after"] == "move"
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["code"] == "m365_signin_required"
    tops = client.post(f"{API}/mailboxes/{box['id']}/m365/folders", json={"id": box["id"]})
    assert tops.status_code == 400  # not signed in yet
    box = _sign_in_and_choose(client, box)
    assert "Mail.ReadWrite" in outlook.scope and "offline_access" in outlook.scope
    assert box["folder"] == "Posteingang" and box["m365"]["writes"]
    tops = client.post(f"{API}/mailboxes/{box['id']}/m365/folders", json={"id": box["id"]}).json()
    assert [f["name"] for f in tops["folders"]] == ["Posteingang", "Gesendet"]
    sub = client.post(f"{API}/mailboxes/{box['id']}/m365/folders", json={"id": box["id"], "folder_id": "inbox"}).json()
    assert sub["path"] == "Posteingang" and [f["name"] for f in sub["folders"]] == ["Rechnungen"]
    assert client.post(f"{API}/mailboxes/{box['id']}/m365/folders", json={"id": box["id"], "folder_id": "rech"}).json()["path"] == "Posteingang › Rechnungen"
    assert client.post(f"{API}/mailboxes/{box['id']}/test").json()["messages"] == 3
    r = client.post(f"{API}/mailboxes/{box['id']}/fetch").json()
    assert r["new"] == 3 and r["failed"] == 0, r
    assert sum(1 for c in outlook.calls if "skip=" in c[1]) >= 1  # delta paging followed
    # moved into the sub-folder Docs-abgelegt of the watched folder (created once)
    assert {v["folder"] for v in outlook.msgs.values()} == {"docs-abgelegt", "rech"}
    assert outlook.folders["docs-abgelegt"]["parent"] == "inbox"
    docs = client.get(f"{API}/documents", params={"limit": 50}).json()["items"]
    strom = next(d for d in docs if d["title"] == "Stromrechnung")
    tags = {t["name"] for t in strom["tags"]}
    assert {"Rechnung", "Steuer", "todo"} <= tags and "Privat" not in tags  # categories → tags, flagged → todo, Privat ignored
    police = next(d for d in client.get(f"{API}/documents", params={"q": "Police"}).json()["items"])
    assert "Steuer" in {t["name"] for t in police["tags"]}  # the #steuer marker from Anna's own address
    # the next run asks for changes only and does not fetch moved mails again
    values = sum(1 for c in outlook.calls if c[1].endswith("/$value"))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["new"] == 0
    assert sum(1 for c in outlook.calls if c[1].endswith("/$value")) == values
    outlook.add("inbox", _mime("rechnung@stadtwerke.de", "Neue Rechnung", n=5))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["new"] == 1
    listed = client.get(f"{API}/mailboxes").json()["items"]
    assert listed[0]["m365"]["seen_categories"] == ["Privat", "Rechnung", "Steuer"]


def test_refused_attachment_category_after_action_and_only_category(client, monkeypatch, outlook):
    _suspicious(monkeypatch)
    outlook.page = 1
    outlook.add("inbox", _mime("a@example.org", "Kaputt", "KAPUTT 1", n=1), categories=["Docs-Eingang"])
    outlook.add("inbox", _mime("a@example.org", "Gut", "Gute Rechnung", n=2), categories=["Docs-Eingang"])
    outlook.add("inbox", _mime("a@example.org", "Ohne Kategorie", "Andere Rechnung", n=3))
    box = _sign_in_and_choose(client, _box(client, after="category", category="Docs", only_category="Docs-Eingang"))
    r = client.post(f"{API}/mailboxes/{box['id']}/fetch").json()
    assert r["new"] == 2 and r["failed"] == 1 and "KAPUTT" not in json.dumps(r) and r["errors"], r
    titles = sorted(d["title"] for d in client.get(f"{API}/documents").json()["items"])
    assert "Kaputt" in titles and "Gut" in titles and "Ohne Kategorie" not in titles
    kaputt = client.get(f"{API}/documents/{next(d['id'] for d in client.get(f'{API}/documents').json()['items'] if d['title'] == 'Kaputt')}").json()
    assert "anhang1.pdf" in (kaputt["note"] or "")  # the note names the refused attachment
    assert [v["categories"] for v in outlook.msgs.values()] == [["Docs-Eingang", "Docs"], ["Docs-Eingang", "Docs"], []]
    # our own category change shows the mails again in the delta: recognised, not fetched again
    values = sum(1 for c in outlook.calls if c[1].endswith("/$value"))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json() == {"new": 0, "documents": 0, "duplicate": 0, "failed": 0, "errors": []}
    assert sum(1 for c in outlook.calls if c[1].endswith("/$value")) == values
    # the category is set later: the mail is taken then
    m3 = next(k for k, v in outlook.msgs.items() if not v["categories"])
    outlook.msgs[m3]["categories"] = ["Docs-Eingang"]
    outlook.log.append(("inbox", m3))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["new"] == 1


def test_keep_and_mark_read_and_scopes(client, outlook):
    outlook.add("inbox", _mime("a@example.org", "Eins", n=1))
    box = _sign_in_and_choose(client, _box(client))  # keep: read only
    assert "Mail.Read" in outlook.scope and "ReadWrite" not in outlook.scope
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["new"] == 1
    assert not any(c[0] in ("PATCH", "POST") and "/messages/" in c[1] for c in outlook.calls)
    # switching to "mark read" needs more rights: signed out
    r = client.post(f"{API}/mailboxes/m365", json={"id": box["id"], "name": "Outlook", "client_id": CLIENT, "after": "read"}).json()
    assert r["m365"]["signed_in"] is False and r["m365"]["folder_id"] == "inbox"
    outlook.polls = 0
    _sign_in_and_choose(client, r)
    outlook.add("inbox", _mime("a@example.org", "Zwei", n=2))
    assert client.post(f"{API}/mailboxes/{box['id']}/fetch").json()["new"] == 1
    assert [v["read"] for v in outlook.msgs.values()] == [False, True]
    outlook.throttle = True
    r = client.post(f"{API}/mailboxes/{box['id']}/fetch")
    assert r.status_code == 503 and r.json()["code"] == "m365_throttled"
    assert "wait" in client.get(f"{API}/mailboxes").json()["items"][0]["last_error"]


def test_second_person_and_agents_must_not(client, people, outlook):
    from test_security import _agent_token
    login(client, "anna")
    box = _box(client)
    login(client, "bob")
    assert client.get(f"{API}/mailboxes").json()["items"] == []  # not even listed
    for path, body in (("m365/signin", None), ("m365/poll", None), ("m365/signout", None), ("m365/folders", {"id": box["id"]}),
                       ("m365/folder", {"id": box["id"], "folder_id": "inbox"}), ("fetch", None)):
        r = client.post(f"{API}/mailboxes/{box['id']}/{path}", json=body)
        assert r.status_code in (403, 404), (path, r.status_code)
    assert client.post(f"{API}/mailboxes/m365", json={"id": box["id"], "name": "x", "client_id": CLIENT}).status_code in (403, 404)
    client.cookies.clear()
    r = client.post(f"{API}/mailboxes/{box['id']}/m365/signin", headers=_agent_token(people["anna"]))
    assert r.status_code == 403 and r.json()["code"] == "people_only"
    login(client, "anna")
    r = client.post(f"{API}/mailboxes", json={"id": box["id"], "name": "x", "host": "imap.example", "folder": "INBOX"})
    assert r.json()["code"] == "kind_fixed"
