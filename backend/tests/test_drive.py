"""The archive as a drive (drive.py): the read scope of a device token, rights, the faceted folders, safe names, the
change token and the file route."""
import hashlib
import secrets

import pytest

API = "/api/v1"
PW = {"me": "admin-secret-pw"}


def _upload(client, name, data=b"", headers=None):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data or f"Inhalt {name} {secrets.token_hex(4)}".encode(), "text/plain")},
                    headers=headers or {})
    assert r.status_code == 200 and r.json()["added"], r.text
    return r.json()["added"][0]


def _tag(client, name, parent=None):
    r = client.post(f"{API}/tags", json={"name": name, **({"parent_id": parent} if parent else {})})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def _ls(client, *path, headers=None, **kw):
    params = [("path", p) for p in path] + [(k, str(v)) for k, v in kw.items()]
    r = client.get(f"{API}/device/drive", params=params, headers=headers or {})
    assert r.status_code == 200, r.text
    return r.json()


def _folders(listing):
    return {f["name"]: (f["id"], f["count"]) for f in listing["folders"]}


def _titles(listing):
    return sorted(f["name"].split(" ", 1)[1].rsplit(".", 1)[0] for f in listing["files"])


# --- one person, no sign-in ----------------------------------------------------------------------------------------

def test_tag_drill_down_with_hierarchy(client):
    a, b, c = _tag(client, "A"), _tag(client, "B"), _tag(client, "C")
    v = _tag(client, "Versicherung")
    auto = _tag(client, "Auto", parent=v)
    haus = _tag(client, "Haus", parent=v)
    docs = {}
    for title, tags in (("d1", ["A", "B"]), ("d2", ["A", "C"]), ("d3", ["A", "Auto"]), ("d4", ["B"]), ("d5", ["Auto", "Haus"]),
                        ("d6", [])):
        d = _upload(client, f"{title}.txt")
        if tags:
            assert client.post(f"{API}/documents/{d['id']}/tags", json={"id": d["id"], "add": tags}).status_code == 200
        docs[title] = d["id"]
    top = _ls(client, lang="de")
    assert [f["name"] for f in top["folders"]] == ["Schlagworte", "Korrespondenten", "Arten", "Jahre"] and top["files"] == []
    assert [f["name"] for f in _ls(client, lang="ja")["folders"]][0] == "タグ"
    tags = _ls(client, "tags")
    assert _folders(tags) == {"A": (f"t.{a}", 3), "B": (f"t.{b}", 2), "C": (f"t.{c}", 1), "Versicherung": (f"t.{v}", 2)}
    assert tags["files"] == []
    # A: its documents, and as sub-folders the tags they also carry; a tag below another shows as its top tag first
    in_a = _ls(client, "tags", f"t.{a}")
    assert _titles(in_a) == ["d1", "d2", "d3"]
    assert _folders(in_a) == {"B": (f"t.{b}", 1), "C": (f"t.{c}", 1), "Versicherung": (f"t.{v}", 1)}
    in_ab = _ls(client, "tags", f"t.{a}", f"t.{b}")
    assert _titles(in_ab) == ["d1"] and in_ab["folders"] == []  # A and B are in the path: not offered again
    in_av = _ls(client, "tags", f"t.{a}", f"t.{v}")
    assert _titles(in_av) == ["d3"] and _folders(in_av) == {"Auto": (f"t.{auto}", 1)}
    # a parent tag stands for its children (like the list's filter); the children are its sub-folders
    in_v = _ls(client, "tags", f"t.{v}")
    assert _titles(in_v) == ["d3", "d5"]
    assert _folders(in_v) == {"A": (f"t.{a}", 1), "Auto": (f"t.{auto}", 2), "Haus": (f"t.{haus}", 1)}
    in_v_auto = _ls(client, "tags", f"t.{v}", f"t.{auto}")
    assert _titles(in_v_auto) == ["d3", "d5"] and _folders(in_v_auto) == {"A": (f"t.{a}", 1), "Haus": (f"t.{haus}", 1)}
    # the same document at every place, under the same identity
    ids = {f["id"] for f in in_ab["files"]} | {f["id"] for f in _ls(client, "tags", f"t.{b}")["files"]}
    assert docs["d1"] in ids
    # unknown, repeated or misplaced segments: 404
    for bad in (["nope"], ["tags", "t.unknown"], ["tags", f"t.{a}", f"t.{a}"], ["tags", "x.y"], ["correspondents", f"t.{a}"]):
        assert client.get(f"{API}/device/drive", params=[("path", p) for p in bad]).status_code == 404, bad


def test_correspondents_types_years(client):
    client.post(f"{API}/doc-types", json={"name": "Rechnung"})
    t = _tag(client, "Steuer")
    d1, d2, d3 = (_upload(client, f"{n}.txt") for n in ("r1", "r2", "r3"))
    client.patch(f"{API}/documents/{d1['id']}", json={"id": d1["id"], "correspondent": "Stadtwerke", "doc_date": "2024-03-01"})
    client.patch(f"{API}/documents/{d2['id']}", json={"id": d2["id"], "correspondent": "Stadtwerke", "doc_date": "2023-05-02"})
    client.patch(f"{API}/documents/{d3['id']}", json={"id": d3["id"], "doc_date": "2024-07-07"})
    client.post(f"{API}/documents/{d1['id']}/tags", json={"id": d1["id"], "add": ["Steuer"]})
    corr = _ls(client, "correspondents")
    (cid, n), = _folders(corr).values()
    assert list(_folders(corr)) == ["Stadtwerke"] and n == 2 and corr["files"] == []
    inside = _ls(client, "correspondents", cid)
    assert _titles(inside) == ["r1", "r2"] and _folders(inside) == {"Steuer": (f"t.{t}", 1)}
    assert [f["name"] for f in inside["files"]] == ["2023-05-02 r2.txt", "2024-03-01 r1.txt"]
    assert _titles(_ls(client, "correspondents", cid, f"t.{t}")) == ["r1"]
    years = _ls(client, "years")
    got = {f["name"]: f["count"] for f in years["folders"]}
    assert got["2024"] == 2 and got["2023"] == 1
    assert _titles(_ls(client, "years", "y.2024")) == ["r1", "r3"]
    assert _ls(client, "types")["folders"] == []  # no document of that type yet


def test_safe_names_and_collisions(client):
    from app import drive
    assert drive.safe_name('a<b>c:d"e/f\\g|h?i*j') == "a_b_c_d_e_f_g_h_i_j"
    assert drive.safe_name("Ende. . ") == "Ende"
    assert drive.safe_name("CON") == "_CON" and drive.safe_name("lpt1.txt") == "_lpt1.txt" and drive.safe_name("Console") == "Console"
    assert drive.safe_name("  ") == "_" and drive.safe_name("x" * 300) == "x" * drive.MAX_NAME
    assert drive.safe_name("Zeile\nzwei\ttab") == "Zeile_zwei_tab"
    assert drive.unique(["X", "x", "X"]) == ["X", "x (2)", "X (3)"]
    assert drive.unique(["a.pdf", "A.pdf", "a (2).pdf"], files=True) == ["a.pdf", "A (2).pdf", "a (2) (2).pdf"]
    assert drive.unique(["B"], taken={"b"}) == ["B (2)"]
    _tag(client, "a:b")
    _tag(client, "a?b")
    t = _tag(client, "Gleich")
    for title in ("Same", "same", "CON", "Frage?"):
        d = _upload(client, f"{title}.txt")
        client.patch(f"{API}/documents/{d['id']}", json={"id": d["id"], "doc_date": "2025-01-02", "title": title})
        client.post(f"{API}/documents/{d['id']}/tags", json={"id": d["id"], "add": ["Gleich", "a:b", "a?b"]})
    assert sorted(_folders(_ls(client, "tags"))) == ["Gleich", "a_b", "a_b (2)"]
    names = [f["name"] for f in _ls(client, "tags", f"t.{t}")["files"]]
    assert sorted(n.casefold() for n in names) == ["2025-01-02 con.txt", "2025-01-02 frage_.txt", "2025-01-02 same (2).txt",
                                                   "2025-01-02 same.txt"]
    # paging: folders come whole, files in pages
    p1 = _ls(client, "tags", f"t.{t}", limit=3)
    p2 = _ls(client, "tags", f"t.{t}", limit=3, offset=3)
    assert p1["total_files"] == 4 and p1["next_offset"] == 3 and len(p1["files"]) == 3 and len(p2["files"]) == 1 and p2["next_offset"] is None
    assert [f["name"] for f in p1["files"] + p2["files"]] == names


def test_change_token(client):
    d = _upload(client, "brief.txt")
    t0 = client.get(f"{API}/device/drive/change").json()
    assert t0["documents"] == 1 and client.get(f"{API}/device/drive/change").json() == t0  # stable
    assert _ls(client)["change"] == t0["change"]
    client.patch(f"{API}/documents/{d['id']}", json={"id": d["id"], "title": "Brief neu"})
    t1 = client.get(f"{API}/device/drive/change").json()["change"]
    assert t1 != t0["change"]
    client.post(f"{API}/documents/{d['id']}/tags", json={"id": d["id"], "add": ["Neu"]})
    t2 = client.get(f"{API}/device/drive/change").json()["change"]
    assert t2 != t1
    tag = next(x for x in client.get(f"{API}/tags").json()["items"] if x["name"] == "Neu")
    client.patch(f"{API}/tags/{tag['id']}", json={"id": tag["id"], "name": "Neuer"})
    t3 = client.get(f"{API}/device/drive/change").json()["change"]
    assert t3 != t2
    assert client.get(f"{API}/device/drive/change", params={"lang": "de"}).json()["change"] != t3  # other folder names
    _upload(client, "zweiter.txt")
    assert client.get(f"{API}/device/drive/change").json()["documents"] == 2


def test_file_route_ranges_and_pdf_of_office_files(client):
    from app import db, storage
    from app import models as m
    data = b"0123456789" * 1000
    d = _upload(client, "zahlen.txt", data)
    r = client.get(f"{API}/device/drive/files/{d['id']}")
    assert r.status_code == 200 and r.content == data and r.headers["accept-ranges"] == "bytes" and r.headers["x-docs-kind"] == "original"
    r = client.get(f"{API}/device/drive/files/{d['id']}", headers={"Range": "bytes=10-19"})
    assert r.status_code == 206 and r.content == data[10:20] and r.headers["content-range"] == f"bytes 10-19/{len(data)}"
    assert client.get(f"{API}/device/drive/files/{d['id']}", headers={"Range": "bytes=-5"}).content == data[-5:]
    assert client.get(f"{API}/device/drive/files/{d['id']}", headers={"Range": "bytes=99999-"}).status_code == 416
    assert client.get(f"{API}/device/drive/files/nope").status_code == 404
    # a web page or Office file: the machine-made PDF (the original stays as it is)
    with db.SessionLocal() as s:
        doc = s.get(m.Document, d["id"])
        pdf = b"%PDF-1.4 rendered"
        storage.put("rendered-test.pdf", pdf, False)
        s.add(m.StoredFile(document_id=doc.id, role="derived", filename="zahlen.pdf", content_type="application/pdf", size_bytes=len(pdf),
                           sha256=hashlib.sha256(pdf).hexdigest(), storage_key="rendered-test.pdf", check_detail={"derived": "rendered"}))
        s.commit()
    f, = _ls(client, "years", _ls(client, "years")["folders"][0]["id"])["files"]
    assert f["kind"] == "pdf" and f["name"].endswith(" zahlen.pdf") and f["size"] == len(pdf)
    assert client.get(f"{API}/device/drive/files/{d['id']}").content == pdf
    trashed = _upload(client, "weg.txt")
    client.delete(f"{API}/documents/{trashed['id']}")
    assert client.get(f"{API}/device/drive/files/{trashed['id']}").status_code == 404


# --- several people, device tokens ----------------------------------------------------------------------------------

@pytest.fixture()
def people(client, monkeypatch):
    from app.config import settings
    admin_me = client.get(f"{API}/me").json()
    ids = {n: client.post(f"{API}/users", json={"name": n.upper(), "login": n, "password": f"{n}-secret-pw"}).json()["id"] for n in ("p1", "p2")}
    client.post(f"{API}/users", json={"id": admin_me["id"], "name": "Admin", "login": "me", "password": PW["me"], "is_admin": True})
    from conftest import settle_passwords
    settle_passwords("p1", "p2")
    monkeypatch.setattr(settings, "auth", "local")
    monkeypatch.setattr(settings, "auth_insecure_cookie", True)
    return ids


def login(client, who):
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"login": who, "password": PW.get(who, f"{who}-secret-pw")})
    assert r.status_code == 200, r.text
    return {s["name"]: s for s in r.json()["spaces"]}


def connect(client, who):
    login(client, who)
    secret = secrets.token_urlsafe(32)
    key = hashlib.sha256(secret.encode()).hexdigest()
    assert client.post(f"{API}/devices", json={"key": key, "name": "Laptop"}).status_code == 200
    client.cookies.clear()
    r = client.post(f"{API}/device/claim", json={"secret": secret}).json()
    return {"Authorization": f"Bearer {r['token']}"}, r["device_id"]


def test_read_scope_is_granted_per_device_and_logged(client, people):
    login(client, "p1")
    doc = _upload(client, "mein.txt")
    h, dev = connect(client, "p1")
    me = client.get(f"{API}/device/me", headers=h).json()
    assert me["read"] is False and me["device_id"] == dev
    for path in ("/device/drive", "/device/drive/change", f"/device/drive/files/{doc['id']}"):
        r = client.get(f"{API}{path}", headers=h)
        assert r.status_code == 403 and r.json()["code"] == "device_read_scope", path
    # another person cannot grant it; a device cannot grant it to itself
    login(client, "p2")
    assert client.put(f"{API}/devices/{dev}/read", json={"read": True}).status_code == 404
    client.cookies.clear()
    assert client.put(f"{API}/devices/{dev}/read", json={"read": True}, headers=h).status_code == 403
    login(client, "p1")
    r = client.put(f"{API}/devices/{dev}/read", json={"read": True})
    assert r.status_code == 200 and r.json()["read"] is True and r.json()["read_since"]
    assert client.get(f"{API}/devices").json()["items"][0]["read"] is True
    client.cookies.clear()
    assert client.get(f"{API}/device/me", headers=h).json()["read"] is True
    years = _ls(client, "years", headers=h)
    (yid, _), = _folders(years).values()
    assert [f["id"] for f in _ls(client, "years", yid, headers=h)["files"]] == [doc["id"]]
    assert client.get(f"{API}/device/drive/files/{doc['id']}", headers=h).status_code == 200
    # still nothing else: the rest of the API stays closed to the token
    for path in ("/documents", f"/documents/{doc['id']}", f"/documents/{doc['id']}/original", "/tags"):
        assert client.get(f"{API}{path}", headers=h).status_code == 403, path
    # taken back: uploads still work, reading not
    login(client, "p1")
    assert client.put(f"{API}/devices/{dev}/read", json={"read": False}).json()["read"] is False
    client.cookies.clear()
    assert client.get(f"{API}/device/drive", headers=h).status_code == 403
    assert client.post(f"{API}/device/upload", headers=h, files={"files": ("x.txt", b"weiter hochladen", "text/plain")}).status_code == 200
    from app import db
    from app import models as m
    from sqlalchemy import select
    with db.SessionLocal() as s:
        acts = [a for a, in s.execute(select(m.AuditLog.action).order_by(m.AuditLog.at))]
        reads = s.scalars(select(m.AuditLog).where(m.AuditLog.action == "download")).all()
    assert "device_read_allow" in acts and "device_read_end" in acts
    assert any((r.detail or {}).get("drive") and (r.detail or {}).get("device") == "Laptop" for r in reads)


def test_drive_shows_only_what_the_person_may_read(client, people):
    sp1 = login(client, "p1")
    mine = _upload(client, "p1-privat.txt")
    sp2 = login(client, "p2")
    theirs = _upload(client, "p2-privat.txt")
    e = client.post(f"{API}/entities", json={"name": "Verein"}).json()
    client.post(f"{API}/spaces/{e['id']}/members", json={"user_id": people["p1"], "access": "read"})
    shared = client.post(f"{API}/documents/upload", files={"files": ("verein.txt", b"Vereinsbrief", "text/plain")},
                         data={"space_id": e["id"]}).json()["added"][0]
    assert sp1 and sp2
    h, dev = connect(client, "p1")
    login(client, "p1")
    client.put(f"{API}/devices/{dev}/read", json={"read": True})
    client.cookies.clear()
    seen = set()
    for y in _ls(client, "years", headers=h)["folders"]:
        seen |= {f["id"] for f in _ls(client, "years", y["id"], headers=h)["files"]}
    assert seen == {mine["id"], shared["id"]}
    assert client.get(f"{API}/device/drive/files/{theirs['id']}", headers=h).status_code == 404
    assert client.get(f"{API}/device/drive/change", headers=h).json()["documents"] == 2
    # the person in the browser sees the same (a command like any other)
    login(client, "p1")
    assert {f["id"] for y in _ls(client, "years")["folders"] for f in _ls(client, "years", y["id"])["files"]} == seen
    # leaving the space: gone from the drive, and the change token says so
    before = client.get(f"{API}/device/drive/change").json()["change"]
    login(client, "p2")
    client.post(f"{API}/spaces/{e['id']}/members", json={"user_id": people["p1"], "access": "none"})
    client.cookies.clear()
    assert client.get(f"{API}/device/drive/change", headers=h).json()["change"] != before
    assert client.get(f"{API}/device/drive/files/{shared['id']}", headers=h).status_code == 404
