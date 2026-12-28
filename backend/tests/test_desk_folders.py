"""Watched folders of the desktop app (decision 2026-12-28, item 1): which files Docs has already (device.has_files) and a
changed file as a new version of the document the app made from it (device upload `version_of`)."""
import hashlib

from test_devices import API, bearer, connect, login, people  # noqa: F401 (fixture)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def upload(client, h, name, data, **form):
    r = client.post(f"{API}/device/upload", headers=h, files={"files": (name, data, "text/plain")}, data=form)
    assert r.status_code == 200, r.text
    return r.json()


def test_has_files_only_within_what_the_person_sees(client, people):  # noqa: F811
    sp = login(client, "p1")
    e1 = client.post(f"{API}/entities", json={"name": "E1"}).json()
    r = client.post(f"{API}/documents/upload", files={"files": ("e.txt", b"Vertrag der Firma", "text/plain")}, data={"space_id": e1["id"]})
    assert r.status_code == 200, r.text
    in_entity = r.json()["added"][0]["id"]
    t1, _ = connect(client, "p1")
    t2, _ = connect(client, "p2")
    client.cookies.clear()
    own = upload(client, bearer(t1), "own.txt", b"Kontoauszug Dezember")["added"][0]
    assert own["space_id"] == sp["P1"]["id"]
    ask = [sha(b"Kontoauszug Dezember"), sha(b"Vertrag der Firma"), sha(b"never sent"), "not a checksum", sha(b"Kontoauszug Dezember").upper()]
    r = client.post(f"{API}/device/has-files", headers=bearer(t1), json={"sha256": ask})
    assert r.status_code == 200, r.text
    assert r.json()["known"] == {sha(b"Kontoauszug Dezember"): own["id"], sha(b"Vertrag der Firma"): in_entity}
    # P2 sees neither P1's personal space nor the entity: nothing is known, not even that the files exist
    r = client.post(f"{API}/device/has-files", headers=bearer(t2), json={"sha256": ask})
    assert r.status_code == 200 and r.json()["known"] == {}
    # a deleted document does not count: the app sends the file again
    login(client, "p1")
    assert client.delete(f"{API}/documents/{own['id']}").status_code in (200, 204)
    client.cookies.clear()
    assert client.post(f"{API}/device/has-files", headers=bearer(t1), json={"sha256": ask[:1]}).json()["known"] == {}
    # only with the device token (or without sign-in): a session uses the normal routes
    login(client, "p1")
    assert client.post(f"{API}/device/has-files", json={"sha256": ask}).status_code == 401
    client.cookies.clear()
    assert client.post(f"{API}/device/has-files", headers=bearer(t1), json={"sha256": ["0" * 64] * 1001}).status_code == 422


def test_a_changed_file_becomes_a_new_version(client, people):  # noqa: F811
    t1, _ = connect(client, "p1")
    client.cookies.clear()
    h = bearer(t1)
    first = upload(client, h, "liste.txt", b"Inventar Stand Januar", tags=["Inventar"])
    doc = first["added"][0]
    assert first["version"] is None
    r = upload(client, h, "liste.txt", b"Inventar Stand Februar", version_of=doc["id"], tags=["Anderes"])
    assert r["version"] == 2 and r["errors"] == []
    assert r["added"][0]["id"] == doc["id"]
    assert sorted(t["name"] for t in r["added"][0]["tags"]) == ["Inventar"]  # a version keeps the document's tags
    # the same content again (a retried upload): a duplicate naming the document, never a third version
    r = upload(client, h, "liste.txt", b"Inventar Stand Februar", version_of=doc["id"])
    assert r["added"] == [] and r["errors"][0]["status"] == 409 and r["errors"][0]["document_id"] == doc["id"]
    # a new file that Docs has already: the duplicate names the document too
    r = upload(client, h, "kopie.txt", b"Inventar Stand Januar")
    assert r["errors"][0]["status"] == 409 and r["errors"][0]["document_id"] == doc["id"]
    login(client, "p1")
    versions = [f["version"] for f in client.get(f"{API}/documents/{doc['id']}").json()["files"] if f["role"] == "main"]
    assert sorted(versions) == [1, 2]


def test_version_only_of_the_persons_own_documents(client, people):  # noqa: F811
    sp = login(client, "p1")
    e1 = client.post(f"{API}/entities", json={"name": "E1"}).json()
    shared = client.post(f"{API}/documents/upload", files={"files": ("s.txt", b"Gemeinsame Liste", "text/plain")},
                         data={"space_id": e1["id"]}).json()["added"][0]
    t1, _ = connect(client, "p1")
    t2, _ = connect(client, "p2")
    client.cookies.clear()
    p2_doc = upload(client, bearer(t2), "p2.txt", b"Liste von P2")["added"][0]
    # another person's document, a document of an entity the app did not make, an unknown id, a deleted one: a new
    # document in the person's own space instead, the other documents stay untouched
    for target, content in ((p2_doc["id"], b"Versuch eins"), (shared["id"], b"Versuch zwei"), ("no-such-document", b"Versuch drei")):
        r = upload(client, bearer(t1), "x.txt", content, version_of=target)
        assert r["version"] is None and r["added"][0]["id"] != target and r["added"][0]["space_id"] == sp["P1"]["id"]
    own = upload(client, bearer(t1), "y.txt", b"Eigene Liste")["added"][0]
    login(client, "p1")
    client.delete(f"{API}/documents/{own['id']}")
    client.cookies.clear()
    r = upload(client, bearer(t1), "y.txt", b"Eigene Liste, neu", version_of=own["id"])
    assert r["version"] is None and r["added"][0]["id"] != own["id"]
    login(client, "p1")
    files = client.get(f"{API}/documents/{shared['id']}").json()["files"]
    assert [f["version"] for f in files if f["role"] == "main"] == [1]


def test_version_without_sign_in(client):
    """DOCS_AUTH=none: the sole user's app versions its documents without a token."""
    doc = upload(client, {}, "plan.txt", b"Plan A")["added"][0]
    r = upload(client, {}, "plan.txt", b"Plan B", version_of=doc["id"])
    assert r["version"] == 2 and r["added"][0]["id"] == doc["id"]
    r = client.post(f"{API}/device/has-files", json={"sha256": [sha(b"Plan A"), sha(b"Plan B")]})
    assert r.json()["known"] == {sha(b"Plan A"): doc["id"], sha(b"Plan B"): doc["id"]}
