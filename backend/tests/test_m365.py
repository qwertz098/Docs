"""Microsoft 365 as a source (m365.py): device-code sign-in, folder choice, delta paging, after-actions, token refresh
and errors, all against a mocked Microsoft (login.microsoftonline.com, graph.microsoft.com, a SharePoint download host)."""
import json
import time
from urllib.parse import parse_qs

import httpx
import pytest

from test_core import API
from test_review2 import _suspicious

CLIENT = "11111111-2222-3333-4444-555555555555"
GRAPH = "https://graph.microsoft.com/v1.0"


class FakeMicrosoft:
    """One OneDrive with folders and files, a change log for delta queries, and the sign-in endpoints."""

    def __init__(self, drive_type: str = "personal"):
        self.drive_type = drive_type
        self.items: dict[str, dict] = {"root": {"name": "root", "parent": None, "folder": True, "root": True}}
        self.log: list[str] = []  # ids changed, in order (the delta feed)
        self.calls: list[tuple[str, str, dict]] = []
        self.polls = 0
        self.refresh = "refresh-1"
        self.access = "access-1"
        self.token_error: str | None = None
        self.throttle = False
        self.page = 2
        self.n = 0
        self.redirect_host = "contoso-my.sharepoint.com"
        self.delta_gone = False

    def add(self, name: str, parent: str = "root", content: bytes | None = None, size: int | None = None) -> str:
        self.n += 1
        iid = f"i{self.n}"
        self.items[iid] = {"name": name, "parent": parent, "folder": content is None and size is None, "content": content,
                           "size": size if size is not None else len(content or b""), "mtime": f"2026-12-11T10:00:{self.n:02d}Z"}
        self.log.append(iid)
        return iid

    def json(self, status: int, body: dict) -> httpx.Response:
        return httpx.Response(status, json=body)

    def entry(self, iid: str) -> dict:
        it = self.items[iid]
        e = {"id": iid, "name": it["name"], "parentReference": {"id": it["parent"], "driveId": "d1",
                                                                "path": "/drive/root:" + self.path(it["parent"])}}
        if it.get("deleted"):
            return {"id": iid, "deleted": {"state": "deleted"}, "parentReference": {"id": it["parent"]}}
        if it.get("root"):
            e["root"] = {}
            e["folder"] = {"childCount": 0}
            e["parentReference"] = {"driveId": "d1"}
        elif it["folder"]:
            e["folder"] = {"childCount": sum(1 for x in self.items.values() if x.get("parent") == iid)}
        else:
            e["file"] = {"mimeType": "text/plain"}
            e["size"] = it["size"]
            e["lastModifiedDateTime"] = it["mtime"]
        return e

    def path(self, iid: str | None) -> str:
        parts = []
        while iid and iid != "root":
            parts.append(self.items[iid]["name"])
            iid = self.items[iid]["parent"]
        return "/" + "/".join(reversed(parts)) if parts else ""

    def under(self, iid: str, top: str) -> bool:
        while iid:
            if iid == top:
                return True
            iid = self.items[iid]["parent"]
        return False

    def __call__(self, req: httpx.Request) -> httpx.Response:
        u = req.url
        body = parse_qs(req.content.decode()) if req.method == "POST" and u.host.startswith("login.") else {}
        self.calls.append((req.method, str(u), dict(req.headers)))
        if u.host == "login.microsoftonline.com":
            return self.login(u.path, {k: v[0] for k, v in body.items()})
        if u.host == self.redirect_host or u.host == "evil.example.net":
            assert "authorization" not in req.headers  # the access token never goes to a download host
            return httpx.Response(200, content=self.items[u.path.rsplit("/", 1)[-1]]["content"])
        assert u.host == "graph.microsoft.com"
        if req.headers.get("authorization") != f"Bearer {self.access}":
            return self.json(401, {"error": {"code": "InvalidAuthenticationToken", "message": "expired"}})
        if self.throttle:
            return httpx.Response(429, headers={"Retry-After": "10"}, json={"error": {"code": "TooManyRequests"}})
        return self.graph(req, u.path.removeprefix("/v1.0"), {k: v for k, v in u.params.items()})

    def login(self, path: str, form: dict) -> httpx.Response:
        assert path.startswith("/common/oauth2/v2.0/")
        assert form["client_id"] == CLIENT
        if path.endswith("/devicecode"):
            assert "offline_access" in form["scope"] and "Files." in form["scope"]
            self.scope = form["scope"]
            return self.json(200, {"device_code": "DEVICE-SECRET", "user_code": "ABCD-EFGH", "verification_uri": "https://microsoft.com/devicelogin",
                                   "expires_in": 900, "interval": 5, "message": "To sign in, use a web browser ..."})
        if form["grant_type"].endswith("device_code"):
            assert form["device_code"] == "DEVICE-SECRET"
            self.polls += 1
            if self.polls == 1:
                return self.json(400, {"error": "authorization_pending"})
            return self.json(200, {"access_token": self.access, "refresh_token": self.refresh, "expires_in": 3600})
        assert form["grant_type"] == "refresh_token"
        if self.token_error:
            return self.json(400, {"error": self.token_error, "error_description": "AADSTS700082: The refresh token has expired."})
        assert form["refresh_token"] == self.refresh
        n = int(self.refresh.split("-")[1]) + 1
        self.refresh, self.access = f"refresh-{n}", f"access-{n}"
        return self.json(200, {"access_token": self.access, "refresh_token": self.refresh, "expires_in": 3600})

    def graph(self, req: httpx.Request, path: str, q: dict) -> httpx.Response:
        m = req.method
        if path == "/me":
            return self.json(200, {"userPrincipalName": "kristian@contoso.onmicrosoft.com", "displayName": "Kristian"})
        if path == "/me/drives":
            return self.json(200, {"value": [{"id": "d1", "name": "OneDrive", "driveType": self.drive_type,
                                              "owner": {"user": {"displayName": "Kristian"}}}]})
        if path == "/drives/d1":
            return self.json(200, {"id": "d1", "name": "OneDrive", "driveType": self.drive_type})
        if path.startswith("/shares/u!"):
            return self.json(200, self.entry(self.find("Scans")))
        if path in ("/drives/d1/root/delta",) or (path.startswith("/drives/d1/items/") and path.endswith("/delta")):
            return self.delta(path, q)
        if path.startswith("/drives/d1/items/") and ":/" in path:  # path addressing below an item
            base, name = path.removeprefix("/drives/d1/items/").split(":/", 1)
            name = name.rstrip(":")
            hit = [k for k, v in self.items.items() if v.get("parent") == base and v["name"] == name and not v.get("deleted")]
            return self.json(200, self.entry(hit[0])) if hit else self.json(404, {"error": {"code": "itemNotFound"}})
        if path == "/drives/d1/root" or path == "/drives/d1/root/children":
            return self.children("root") if path.endswith("children") else self.json(200, self.entry("root"))
        parts = path.removeprefix("/drives/d1/items/").split("/")
        iid = parts[0]
        if iid not in self.items:
            return self.json(404, {"error": {"code": "itemNotFound", "message": "Item not found"}})
        if len(parts) == 2 and parts[1] == "children":
            if m == "POST":
                data = json.loads(req.content)
                if any(v.get("parent") == iid and v["name"] == data["name"] for v in self.items.values()):
                    return self.json(409, {"error": {"code": "nameAlreadyExists"}})
                return self.json(201, self.entry(self.add(data["name"], iid)))
            return self.children(iid)
        if len(parts) == 2 and parts[1] == "content":
            return httpx.Response(302, headers={"Location": f"https://{self.redirect_host}/download/{iid}"})
        if m == "DELETE":
            self.items[iid]["deleted"] = True
            self.log.append(iid)
            return httpx.Response(204)
        if m == "PATCH":
            data = json.loads(req.content)
            assert q.get("@microsoft.graph.conflictBehavior") == "rename"
            self.items[iid]["parent"] = data["parentReference"]["id"]
            self.log.append(iid)
            return self.json(200, self.entry(iid))
        return self.json(200, self.entry(iid))

    def find(self, name: str) -> str:
        return next(k for k, v in self.items.items() if v["name"] == name)

    def children(self, iid: str) -> httpx.Response:
        kids = [self.entry(k) for k, v in self.items.items() if v.get("parent") == iid and not v.get("deleted")]
        return self.json(200, {"value": kids})

    def delta(self, path: str, q: dict) -> httpx.Response:
        if self.delta_gone and "token" in q:
            self.delta_gone = False
            return self.json(410, {"error": {"code": "resyncRequired"}})
        scope = "root" if path.endswith("/root/delta") else path.split("/")[4]
        start = int(q.get("token", 0))
        ids = list(dict.fromkeys(self.log[start:]))
        ids = [i for i in ids if scope == "root" or self.under(i, scope) or self.items[i].get("deleted")]
        skip = int(q.get("skip", 0))
        page = ids[skip:skip + self.page]
        out: dict = {"value": [self.entry(i) for i in page]}
        if skip + self.page < len(ids):
            out["@odata.nextLink"] = f"{GRAPH}{path}?token={start}&skip={skip + self.page}"
        else:
            out["@odata.deltaLink"] = f"{GRAPH}{path}?token={len(self.log)}"
        return self.json(200, out)


@pytest.fixture()
def ms(monkeypatch):
    from app import m365
    fake = FakeMicrosoft()
    monkeypatch.setattr(m365, "TRANSPORT", httpx.MockTransport(fake))
    m365._tokens.clear()
    return fake


def _new(client, **kw):
    r = client.post(f"{API}/sources", json={"name": "OneDrive", "kind": "m365", "client_id": CLIENT, "tenant": "common", **kw})
    assert r.status_code == 200, r.text
    return r.json()


def _sign_in(client, src):
    r = client.post(f"{API}/sources/{src['id']}/m365/signin")
    assert r.status_code == 200, r.text
    code = r.json()
    assert code["user_code"] == "ABCD-EFGH" and code["verification_uri"] == "https://microsoft.com/devicelogin"
    assert client.post(f"{API}/sources/{src['id']}/m365/poll").json()["status"] == "pending"
    done = client.post(f"{API}/sources/{src['id']}/m365/poll").json()
    assert done["status"] == "done" and done["source"]["m365"]["account"] == "kristian@contoso.onmicrosoft.com"
    return done["source"]


def _tree(ms):
    scans = ms.add("Scans")
    auto = ms.add("Auto", scans)
    other = ms.add("Privat")
    ms.add("brief.txt", scans, b"Brief der Stadt Hannover")
    ms.add("tuev.txt", auto, b"TUeV Bericht Hauptuntersuchung bestanden")
    ms.add("geheim.txt", other, b"not below the chosen folder")
    return scans, auto


def test_sign_in_choose_folder_and_take_files_with_move(client, ms):
    from app import db, m365, sources
    scans, auto = _tree(ms)
    r = client.post(f"{API}/sources", json={"name": "x", "kind": "m365", "client_id": "not-a-guid"})
    assert r.status_code == 400 and r.json()["code"] == "m365_client_id"
    src = _new(client)
    assert src["m365"]["signed_in"] is False and src["m365"]["tenant"] == "common" and src["path"] == ""
    r = client.post(f"{API}/sources/{src['id']}/run")
    assert r.status_code == 400 and r.json()["code"] == "m365_signin_required"
    src = _sign_in(client, src)
    assert "Files.ReadWrite.All" in ms.scope  # "move" needs write access
    assert src["m365"]["signed_in"] and src["m365"]["writes"] and "password" not in json.dumps(src).lower().replace("has_password", "")
    with db.SessionLocal() as s:  # the refresh token is stored encrypted only
        x = s.get(sources.Source, src["id"])
        assert x.password_enc and "refresh-1" not in x.password_enc and "DEVICE-SECRET" not in json.dumps(x.m365)
    r = client.post(f"{API}/sources/{src['id']}/run")
    assert r.json()["code"] == "m365_no_folder"
    drives = client.post(f"{API}/sources/{src['id']}/m365/browse", json={"id": src["id"]}).json()["drives"]
    assert drives == [{"id": "d1", "name": "OneDrive", "kind": "personal", "owner": "Kristian"}]
    root = client.post(f"{API}/sources/{src['id']}/m365/browse", json={"id": src["id"], "drive_id": "d1"}).json()
    assert [f["name"] for f in root["folders"]] == ["Privat", "Scans"] and root["path"] == "OneDrive"
    via_url = client.post(f"{API}/sources/{src['id']}/m365/browse",
                          json={"id": src["id"], "url": "https://contoso.sharepoint.com/sites/Buero/Shared%20Documents/Scans"}).json()
    assert via_url["item_id"] == scans and via_url["path"] == "OneDrive › Scans" and [f["name"] for f in via_url["folders"]] == ["Auto"]
    src = client.post(f"{API}/sources/{src['id']}/m365/folder", json={"id": src["id"], "drive_id": "d1", "item_id": scans}).json()
    assert src["path"] == "OneDrive › Scans" and src["m365"]["item_id"] == scans
    out = client.post(f"{API}/sources/{src['id']}/run").json()
    assert out["documents"] == 2 and out["failed"] == 0, out
    assert any(c[1].startswith(f"{GRAPH}/drives/d1/items/{scans}/delta") for c in ms.calls)  # personal: delta of the folder
    done = ms.find(sources.DONE_DIR)
    assert ms.items[done]["parent"] == scans
    assert {ms.items[i]["name"] for i, v in ms.items.items() if v.get("parent") == done} == {"brief.txt", "tuev.txt"}
    assert ms.items[ms.find("geheim.txt")]["parent"] != done  # outside the folder: untouched
    assert client.get(f"{API}/documents", params={"tag": "Auto"}).json()["total"] == 1
    with db.SessionLocal() as s:
        st = s.get(sources.Source, src["id"]).m365
        assert "geheim.txt" not in json.dumps(st) and st["delta"] and not st.get("pending")
    # next run: only changes (the delta link); the moved files are in Docs-abgelegt and stay there
    calls = len(ms.calls)
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 0
    assert any("token=" in c[1] for c in ms.calls[calls:])
    ms.add("neu.txt", auto, b"Neuer Brief vom Finanzamt")
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 1
    assert m365.download_ok("https://contoso-my.sharepoint.com/x") and not m365.download_ok("http://contoso.sharepoint.com/x")
    assert not m365.download_ok("https://sharepoint.com.evil.example/x")


def test_business_drive_uses_root_delta_with_paging_and_keep(client, ms):
    ms.drive_type = "business"
    ms.page = 1
    scans, auto = _tree(ms)
    src = _sign_in(client, _new(client, after="keep"))
    assert "Files.Read.All" in ms.scope and "ReadWrite" not in ms.scope  # keep: read only
    client.post(f"{API}/sources/{src['id']}/m365/folder", json={"id": src["id"], "drive_id": "d1", "item_id": scans})
    out = client.post(f"{API}/sources/{src['id']}/run").json()
    assert out["documents"] == 2
    assert any(c[1].startswith(f"{GRAPH}/drives/d1/root/delta") for c in ms.calls)
    assert sum(1 for c in ms.calls if "skip=" in c[1]) >= 5  # one item per page: paging followed
    assert not any(c[0] in ("PATCH", "DELETE") for c in ms.calls)  # keep: nothing changed in OneDrive
    # a changed file is new again; an unchanged one is not taken twice
    ms.items[ms.find("brief.txt")]["mtime"] = "2026-12-12T08:00:00Z"
    ms.items[ms.find("brief.txt")]["content"] = b"Brief der Stadt Hannover, zweite Fassung"
    ms.log.append(ms.find("brief.txt"))
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 1
    # switching to "move" needs more rights: signed out, sign in again
    r = client.post(f"{API}/sources", json={"id": src["id"], "name": "OneDrive", "kind": "m365", "client_id": CLIENT, "after": "move"}).json()
    assert r["m365"]["signed_in"] is False and r["m365"]["item_id"] == scans


def test_delete_refused_and_too_large(client, ms, monkeypatch):
    from app import sources
    from app.config import settings
    _suspicious(monkeypatch)
    scans = ms.add("Scans")
    ms.add("gut.txt", scans, b"Ein guter Brief")
    ms.add("kaputt.txt", scans, b"KAPUTT 1")
    ms.add("gross.pdf", scans, size=50 * 1024 * 1024)
    monkeypatch.setattr(settings, "max_upload_mb", 10)
    src = _sign_in(client, _new(client, after="delete"))
    client.post(f"{API}/sources/{src['id']}/m365/folder", json={"id": src["id"], "drive_id": "d1", "item_id": scans})
    out = client.post(f"{API}/sources/{src['id']}/run").json()
    assert out["documents"] == 1 and out["failed"] == 2, out
    assert ms.items[ms.find("gut.txt")].get("deleted")  # taken: deleted (OneDrive recycle bin)
    rejected = ms.find(sources.REJECTED_DIR)
    assert ms.items[ms.find("kaputt.txt")]["parent"] == rejected and not ms.items[ms.find("kaputt.txt")].get("deleted")
    assert ms.items[ms.find("gross.pdf")]["parent"] == rejected  # refused before downloading
    assert not any("/download/" + ms.find("gross.pdf") in c[1] for c in ms.calls)
    assert client.post(f"{API}/sources/{src['id']}/run").json() == {"found": 0, "documents": 0, "failed": 0, "errors": []}


def test_token_refresh_rotation_and_errors(client, ms):
    from app import db, m365, sources
    from app.mail import decrypt
    scans, _ = _tree(ms)
    src = _sign_in(client, _new(client, after="keep"))
    client.post(f"{API}/sources/{src['id']}/m365/folder", json={"id": src["id"], "drive_id": "d1", "item_id": scans})
    # the access token expired: refreshed with the refresh token, which Microsoft rotates
    m365._tokens[src["id"]] = ("access-1", time.time() - 1)
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 2
    with db.SessionLocal() as s:
        assert decrypt(s.get(sources.Source, src["id"]).password_enc) == "refresh-2"
    # Graph says 401 (token revoked early): one refresh, then it works
    ms.access = "access-new"
    ms.refresh = "refresh-2"
    assert client.post(f"{API}/sources/{src['id']}/run").status_code == 200
    # throttled
    ms.throttle = True
    r = client.post(f"{API}/sources/{src['id']}/run")
    assert r.status_code == 503 and r.json()["code"] == "m365_throttled"
    ms.throttle = False
    # a delta link that is too old: start over, nothing taken twice
    ms.delta_gone = True
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 0
    # a download address outside Microsoft: not followed
    ms.redirect_host = "evil.example.net"
    ms.add("x.txt", scans, b"Neuer Brief")
    out = client.post(f"{API}/sources/{src['id']}/run").json()
    assert out["documents"] == 0 and out["failed"] == 1 and "outside" in out["errors"][0]
    ms.redirect_host = "contoso-my.sharepoint.com"
    # the refresh token expired: the run stops and says so
    m365._tokens.clear()
    ms.token_error = "invalid_grant"
    r = client.post(f"{API}/sources/{src['id']}/run")
    assert r.status_code == 400 and r.json()["code"] == "m365_signin_required"
    assert "sign in again" in client.get(f"{API}/sources").json()["items"][0]["last_error"]
    # a next page on another host is not followed
    g = m365.Graph(None, type("X", (), {"id": "q", "password_enc": None, "m365": {}, "after": "keep"})())
    with pytest.raises(Exception) as e:
        g.url("https://evil.example.net/v1.0/drives/d1/root/delta")
    assert getattr(e.value, "code", "") == "m365_outside"


def test_new_client_id_signs_out_and_defaults_from_env(client, ms, monkeypatch):
    monkeypatch.setenv("DOCS_M365_CLIENT_ID", CLIENT)
    monkeypatch.setenv("DOCS_M365_TENANT", "contoso.onmicrosoft.com")
    lst = client.get(f"{API}/sources").json()
    assert lst["m365_defaults"] == {"client_id": CLIENT, "tenant": "contoso.onmicrosoft.com", "cloud": "global"}
    r = client.post(f"{API}/sources", json={"name": "SP", "kind": "m365"}).json()
    assert r["m365"]["client_id"] == CLIENT and r["m365"]["tenant"] == "contoso.onmicrosoft.com"
    monkeypatch.delenv("DOCS_M365_TENANT")
    src = _sign_in(client, _new(client))
    same = client.post(f"{API}/sources", json={"id": src["id"], "name": "Renamed", "kind": "m365", "client_id": CLIENT, "tenant": "common", "after": "move"}).json()
    assert same["m365"]["signed_in"] and same["name"] == "Renamed"
    other = client.post(f"{API}/sources", json={"id": src["id"], "name": "Renamed", "kind": "m365", "client_id": CLIENT, "tenant": "organizations"}).json()
    assert other["m365"]["signed_in"] is False and other["m365"]["account"] is None
    r = client.post(f"{API}/sources", json={"id": src["id"], "name": "x", "kind": "webdav", "path": "https://dav.example.org/x/"})
    assert r.json()["code"] == "kind_fixed"


def test_second_person_and_agents_must_not(client, ms, people):
    from test_security import _agent_token, login
    login(client, "me")
    src = _new(client)
    login(client, "anna")
    for path, body in (("signin", None), ("poll", None), ("signout", None), ("browse", {"id": src["id"]}),
                       ("folder", {"id": src["id"], "drive_id": "d1", "item_id": "root"})):
        r = client.post(f"{API}/sources/{src['id']}/m365/{path}", json=body)
        assert r.status_code == 403 and r.json()["code"] == "admin_required", path
    r = client.post(f"{API}/sources", json={"name": "mine", "kind": "m365", "client_id": CLIENT})
    assert r.status_code == 403
    client.cookies.clear()
    agent = _agent_token(people["me"])
    r = client.post(f"{API}/sources/{src['id']}/m365/signin", headers=agent)
    assert r.status_code == 403 and r.json()["code"] == "people_only"
    r = client.post(f"{API}/sources/{src['id']}/m365/folder", headers=agent, json={"id": src["id"], "drive_id": "d1", "item_id": "root"})
    assert r.status_code == 202 and r.json()["status"] == "open"  # an agent only proposes
