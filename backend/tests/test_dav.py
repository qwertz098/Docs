"""WebDAV intake (decision 2026-12-28, item 5): a write-only folder per person with an app password. Files go through
the normal intake onto the person's stack; folders become tags (or what the person's levels say); a listing shows only
the person's own recent uploads; Windows and macOS clients' habits (empty PUT first, PROPPATCH, LOCK, `._` files,
renaming a new folder, temporary names) work; wrong passwords and too large files are refused, paths cannot leave the
folder; the intake port passes everything on."""
import base64

import pytest

from conftest import pdf_with_text
from test_core import API
from test_groups import login

PROPFIND_ALL = b'<?xml version="1.0" encoding="utf-8"?><D:propfind xmlns:D="DAV:"><D:allprop/></D:propfind>'
PROPFIND_SOME = (b'<?xml version="1.0"?><propfind xmlns="DAV:" xmlns:Z="urn:schemas-microsoft-com:"><prop><resourcetype/>'
                 b'<getcontentlength/><quota-available-bytes/><Z:Win32FileAttributes/></prop></propfind>')
PROPPATCH_WIN = (b'<?xml version="1.0" encoding="utf-8" ?><D:propertyupdate xmlns:D="DAV:" xmlns:Z="urn:schemas-microsoft-com:">'
                 b'<D:set><D:prop><Z:Win32CreationTime>Mon, 28 Dec 2026 10:00:00 GMT</Z:Win32CreationTime>'
                 b'<Z:Win32FileAttributes>00000020</Z:Win32FileAttributes></D:prop></D:set></D:propertyupdate>')
LOCK_BODY = (b'<?xml version="1.0" encoding="utf-8" ?><D:lockinfo xmlns:D="DAV:"><D:lockscope><D:exclusive/></D:lockscope>'
             b'<D:locktype><D:write/></D:locktype><D:owner><D:href>Beispiel-PC\\kim</D:href></D:owner></D:lockinfo>')


@pytest.fixture(autouse=True)
def _fresh_limits():
    from app import dav
    dav.LIMITS.hits.clear()
    dav.LIMITS.fails.clear()
    yield
    dav.LIMITS.hits.clear()
    dav.LIMITS.fails.clear()


def auth(password: str, user: str = "kim") -> dict:
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}


def enable(client) -> dict:
    r = client.post(f"{API}/dav-access")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["enabled"] and len(out["password"]) >= 20
    return auth(out["password"])


def dav(client, method, path, h, body=b"", **extra):
    return client.request(method, "/dav/" + path.lstrip("/"), headers={**h, **extra}, content=body)


def stack(client) -> list[dict]:
    items = client.get(f"{API}/documents", params={"status": "inbox"}).json()["items"]
    return [{**d, "tags": [t["name"] for t in d["tags"]]} for d in items]


def test_options_propfind_put_and_the_listing(client):
    r = client.options("/dav/")
    assert r.status_code == 200 and "2" in r.headers["DAV"] and "PROPFIND" in r.headers["Allow"]
    assert client.options("/").headers["DAV"] == "1, 2"  # Windows asks the server's root first
    assert dav(client, "PROPFIND", "", {}).status_code == 401  # no app password yet
    h = enable(client)
    r = dav(client, "PROPFIND", "", h, PROPFIND_ALL, Depth="1")
    assert r.status_code == 207 and r.headers["content-type"].startswith("text/xml")
    assert r.text.count("<D:response>") == 1 and "<D:collection/>" in r.text  # the folder only: nothing of the archive
    upload_old = client.post(f"{API}/documents/upload", files={"files": ("alt.pdf", pdf_with_text("Alter Brief"), "application/pdf")})
    assert upload_old.status_code == 200
    r = dav(client, "PUT", "brief.pdf", h, pdf_with_text("Brief der Stadtwerke Beispielstadt"), **{"Content-Type": "application/pdf"})
    assert r.status_code == 201, r.text
    assert "ETag" in r.headers
    mine = [d for d in stack(client) if d["title"].startswith("brief")]
    assert len(mine) == 1
    r = dav(client, "PROPFIND", "", h, PROPFIND_ALL, Depth="1")
    assert "/dav/brief.pdf" in r.text and "alt.pdf" not in r.text and "<D:getcontentlength>" in r.text
    r = dav(client, "PROPFIND", "brief.pdf", h, PROPFIND_SOME, Depth="0")
    assert r.status_code == 207 and "HTTP/1.1 404 Not Found" in r.text and "Win32FileAttributes" in r.text
    assert dav(client, "PROPFIND", "", h, PROPFIND_SOME, Depth="0").text.count("quota-available-bytes>") == 2
    assert dav(client, "GET", "brief.pdf", h).status_code == 403  # write-only: nothing comes back
    assert dav(client, "HEAD", "brief.pdf", h).status_code == 200
    assert dav(client, "GET", "", h).status_code == 200
    assert dav(client, "PROPFIND", "nicht-da.pdf", h, Depth="0").status_code == 404
    assert dav(client, "COPY", "brief.pdf", h, Destination="/dav/kopie.pdf").status_code == 403
    # filed: no longer in the folder
    assert client.post(f"{API}/documents/{mine[0]['id']}/file").status_code == 200
    assert "/dav/brief.pdf" not in dav(client, "PROPFIND", "", h, Depth="1").text


def test_folders_become_tags_or_what_the_levels_say(client):
    h = enable(client)
    assert dav(client, "MKCOL", "Steuer", h).status_code == 201
    assert dav(client, "MKCOL", "Steuer", h).status_code == 405
    assert dav(client, "MKCOL", "fehlt/unten", h).status_code == 409  # the folder above must exist
    assert dav(client, "MKCOL", "Steuer/2025", h).status_code == 201
    assert dav(client, "PUT", "Steuer/2025/beleg.pdf", h, pdf_with_text("Spendenquittung 2025")).status_code == 201
    d = [x for x in stack(client) if x["title"].startswith("beleg")][0]
    assert {"Steuer", "2025"} <= set(d["tags"])
    listing = dav(client, "PROPFIND", "Steuer/", h, Depth="1").text
    assert "/dav/Steuer/2025/" in listing and "beleg" not in listing  # depth 1: the sub-folder, not its files
    assert "/dav/Steuer/2025/beleg.pdf" in dav(client, "PROPFIND", "Steuer/2025", h, Depth="1").text
    # the person's levels: first level the correspondent, second a custom field would be possible too
    r = client.post(f"{API}/dav-access/settings", json={"levels": "korrespondent"})
    assert r.status_code == 200 and r.json()["levels"] == "korrespondent"
    assert client.post(f"{API}/dav-access/settings", json={"levels": "quatsch"}).status_code == 400
    assert dav(client, "PUT", "Stadtwerke Beispielstadt/Haus/rechnung.pdf", h, pdf_with_text("Rechnung Strom")).status_code == 201
    d = [x for x in stack(client) if x["title"].startswith("rechnung")][0]
    assert d["correspondent"] == "Stadtwerke Beispielstadt" and "Haus" in d["tags"]


def test_wrong_passwords_wait_and_a_new_password_ends_the_old(client):
    h = enable(client)
    assert dav(client, "PROPFIND", "", h, Depth="0").status_code == 207
    r = dav(client, "PROPFIND", "", auth("falsch-falsch-falsch-1"), Depth="0")
    assert r.status_code == 401 and r.headers["WWW-Authenticate"].startswith("Basic")
    assert dav(client, "PROPFIND", "", {"Authorization": "Basic !!!"}, Depth="0").status_code == 401
    assert dav(client, "PROPFIND", "", {"Authorization": "Bearer x"}, Depth="0").status_code == 401
    for _ in range(10):
        dav(client, "PROPFIND", "", auth("falsch-falsch-falsch-1"), Depth="0")
    r = dav(client, "PROPFIND", "", h, Depth="0")  # this address waits now, also with the right one
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    from app import dav as davmod
    davmod.LIMITS.fails.clear()
    new = client.post(f"{API}/dav-access").json()["password"]
    assert dav(client, "PROPFIND", "", h, Depth="0").status_code == 401
    assert dav(client, "PROPFIND", "", auth(new, "egal"), Depth="0").status_code == 207  # the user name does not matter
    assert client.delete(f"{API}/dav-access").json()["enabled"] is False
    assert dav(client, "PROPFIND", "", auth(new), Depth="0").status_code == 401


def test_requests_per_minute(client, monkeypatch):
    monkeypatch.setenv("DOCS_DAV_PER_MINUTE", "5")
    h = enable(client)
    codes = [dav(client, "PROPFIND", "", h, Depth="0").status_code for _ in range(7)]
    assert codes[:5] == [207] * 5 and codes[5:] == [429, 429]


def test_size_limit_and_paths_that_leave_the_folder(client, monkeypatch):
    from app.config import settings
    h = enable(client)
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    assert dav(client, "PUT", "gross.pdf", h, b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10)).status_code == 413
    # macOS Finder: chunked with the expected length announced
    assert dav(client, "PUT", "gross2.pdf", h, b"%PDF", **{"X-Expected-Entity-Length": str(5 * 1024 * 1024)}).status_code == 413
    assert not [d for d in stack(client) if d["title"].startswith("gross")]
    for bad in ("%2e%2e/geheim.pdf", "a/%2e%2e/%2e%2e/geheim.pdf", "a%5c..%5cb.pdf", "x%00y.pdf", "/".join(["t"] * 13) + "/f.pdf"):
        r = client.request("PUT", "/dav/" + bad, headers=h, content=b"%PDF-1.4 x")
        assert r.status_code == 400, (bad, r.status_code)
    assert dav(client, "MOVE", "x", h, Destination="https://elsewhere.example/api/v1/documents").status_code in (400, 404, 502)
    r = dav(client, "PROPFIND", "", h, b"<!DOCTYPE x [<!ENTITY a 'b'>]><D:propfind xmlns:D='DAV:'/>", Depth="0")
    assert r.status_code == 400  # no DTD


def test_windows_explorer_habits(client):
    """Map network drive: an empty PUT first, LOCK, the content, PROPPATCH of the file times, UNLOCK; New folder then
    rename (MKCOL + MOVE)."""
    h = enable(client)
    assert dav(client, "PUT", "scan.pdf", h, b"").status_code == 201  # reserves the name
    assert not [d for d in stack(client) if d["title"].startswith("scan")]
    r = dav(client, "LOCK", "scan.pdf", h, LOCK_BODY, Timeout="Second-3600")
    assert r.status_code == 200 and r.headers["Lock-Token"].startswith("<opaquelocktoken:") and "Beispiel-PC" in r.text
    token = r.headers["Lock-Token"]
    refresh = dav(client, "LOCK", "scan.pdf", h, b"", If=f"({token})")
    assert refresh.status_code == 200 and refresh.headers["Lock-Token"] == token
    assert dav(client, "PUT", "scan.pdf", h, pdf_with_text("Gescannter Vertrag"), If=f"({token})").status_code == 204
    assert len([d for d in stack(client) if d["title"].startswith("scan")]) == 1
    r = dav(client, "PROPPATCH", "scan.pdf", h, PROPPATCH_WIN)
    assert r.status_code == 207 and "Win32CreationTime" in r.text and "200 OK" in r.text
    assert dav(client, "UNLOCK", "scan.pdf", h, **{"Lock-Token": token}).status_code == 204
    assert dav(client, "LOCK", "neu.docx", h, LOCK_BODY).status_code == 201  # a new name: an empty file
    assert dav(client, "MKCOL", "Neuer Ordner", h).status_code == 201
    r = dav(client, "MOVE", "Neuer Ordner", h, Destination="http://docs.example.com/dav/Versicherung", Overwrite="F")
    assert r.status_code == 201
    listing = dav(client, "PROPFIND", "", h, Depth="1").text
    assert "/dav/Versicherung/" in listing and "Neuer%20Ordner" not in listing
    assert dav(client, "PUT", "Versicherung/police.pdf", h, pdf_with_text("Versicherungspolice Hausrat")).status_code == 201
    d = [x for x in stack(client) if x["title"].startswith("police")][0]
    assert "Versicherung" in d["tags"]
    assert dav(client, "MOVE", "scan.pdf", h, Destination="/dav/Versicherung/police.pdf", Overwrite="F").status_code == 412


def test_macos_finder_habits(client):
    """AppleDouble `._` files and .DS_Store are taken and thrown away; a decomposed (NFD) name is the same name."""
    h = enable(client)
    assert dav(client, "PUT", "._brief.pdf", h, b"\x00\x05\x16\x07 resource fork").status_code == 201
    assert dav(client, "PUT", ".DS_Store", h, b"\x00\x00\x00\x01Bud1").status_code == 201
    assert dav(client, "PUT", "Thumbs.db", h, b"\xd0\xcf\x11\xe0").status_code == 201
    assert stack(client) == []
    assert dav(client, "PROPFIND", "._brief.pdf", h, Depth="0").status_code == 207  # the client finds what it wrote
    nfd = "Gru\u0308n.pdf"  # "Grün" as macOS writes it
    from urllib.parse import quote
    assert client.request("PUT", "/dav/" + quote(nfd), headers=h, content=pdf_with_text("Gruener Strom")).status_code == 201
    assert quote("Grün.pdf") in dav(client, "PROPFIND", "", h, Depth="1").text


def test_temporary_name_then_rename(client):
    """Clients that copy under a temporary name rename it when the copy is complete: only then it is taken in."""
    h = enable(client)
    assert dav(client, "PUT", "vertrag.pdf.part", h, pdf_with_text("Mietvertrag Wohnung")).status_code == 201
    assert stack(client) == []
    assert dav(client, "MOVE", "vertrag.pdf.part", h, Destination="/dav/vertrag.pdf").status_code == 201
    assert [d["title"] for d in stack(client)] and stack(client)[0]["title"].startswith("vertrag")
    listing = dav(client, "PROPFIND", "", h, Depth="1").text
    assert "/dav/vertrag.pdf<" in listing and ".part" not in listing


def test_delete_an_own_upload_still_on_the_stack(client):
    h = enable(client)
    assert dav(client, "PUT", "falsch.pdf", h, pdf_with_text("Aus Versehen geschickt")).status_code == 201
    d = stack(client)[0]
    assert dav(client, "DELETE", "falsch.pdf", h).status_code == 204
    assert stack(client) == []
    assert [x["id"] for x in client.get(f"{API}/documents", params={"trash": True}).json()["items"]] == [d["id"]]
    assert dav(client, "DELETE", "falsch.pdf", h).status_code == 404
    assert dav(client, "DELETE", "", h).status_code == 403
    dav(client, "MKCOL", "weg", h)
    dav(client, "PUT", "weg/a.pdf", h, pdf_with_text("Noch ein Versehen"))
    assert dav(client, "DELETE", "weg", h).status_code == 204
    assert stack(client) == [] and "/dav/weg/" not in dav(client, "PROPFIND", "", h, Depth="1").text


def test_refused_files_quarantine_and_duplicates(client):
    h = enable(client)
    assert dav(client, "PUT", "programm.exe", h, b"MZ\x90\x00" + b"\x00" * 200).status_code == 415
    pdf = pdf_with_text("Ein Brief zweimal")
    assert dav(client, "PUT", "zweimal.pdf", h, pdf).status_code == 201
    assert dav(client, "PUT", "nochmal.pdf", h, pdf).status_code == 201  # already in Docs: taken
    assert len(stack(client)) == 1


def test_a_second_person_sees_only_their_own(client, people):
    login(client, "anna")
    ha = enable(client)
    assert dav(client, "PUT", "anna.pdf", ha, pdf_with_text("Annas Arztrechnung")).status_code == 201
    dav(client, "MKCOL", "Arzt", ha)
    login(client, "bob")
    hb = enable(client)
    listing = dav(client, "PROPFIND", "", hb, Depth="1").text
    assert "anna" not in listing and "Arzt" not in listing
    assert dav(client, "DELETE", "anna.pdf", hb).status_code == 404
    assert dav(client, "PUT", "bob.pdf", hb, pdf_with_text("Bobs Brief")).status_code == 201
    assert all(not d["title"].startswith("anna") for d in stack(client))
    login(client, "anna")
    assert all(not d["title"].startswith("bob") for d in stack(client))
    me = client.get(f"{API}/dav-access").json()
    assert me["user"] == "anna" and auth(me["password"]) == ha
    # an agent never reads the app password
    from app.commands import REGISTRY
    assert REGISTRY["dav.access"].people_only and REGISTRY["dav.renew"].people_only


def test_a_switched_off_person_is_refused(client, people):
    login(client, "anna")
    ha = enable(client)
    login(client, "me")
    client.post(f"{API}/users", json={"id": people["anna"], "name": "Anna Schmidt", "login": "anna", "active": False})
    assert dav(client, "PROPFIND", "", ha, Depth="0").status_code == 401


def test_through_the_intake_port(client, monkeypatch):
    from fastapi.testclient import TestClient
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    h = enable(client)

    class Docs:  # the internal listener, here the test app itself
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Docs())
    ic = TestClient(intake_server.app)
    assert ic.options("/dav/").headers["DAV"] == "1, 2" and ic.options("/").status_code == 200
    r = ic.request("PROPFIND", "/dav/", headers={**h, "Depth": "1"})
    assert r.status_code == 207 and "<D:collection/>" in r.text
    assert ic.request("MKCOL", "/dav/Belege", headers=h).status_code == 201
    r = ic.request("PUT", "/dav/Belege/quittung.pdf", headers={**h, "Content-Type": "application/pdf"}, content=pdf_with_text("Quittung Baumarkt"))
    assert r.status_code == 201, r.text
    d = [x for x in stack(client) if x["title"].startswith("quittung")][0]
    assert "Belege" in d["tags"]
    assert "/dav/Belege/quittung.pdf" in ic.request("PROPFIND", "/dav/Belege/", headers={**h, "Depth": "1"}).text
    wrong = auth("falsch-falsch-falsch-1")
    r = ic.request("PUT", "/dav/x.pdf", headers=wrong, content=b"%PDF-1.4 " + b"x" * 1000)
    assert r.status_code == 401 and r.headers["WWW-Authenticate"].startswith("Basic")
    # Docs' internal route itself needs the intake token
    assert client.request("PROPFIND", "/api/v1/intake/dav/", headers=h).status_code == 401
