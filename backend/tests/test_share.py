"""Sharing from the phone (Android Web Share Target): the accepted file types of both manifests, shared text as a note,
the main app's /share fallback, the upload's title/tags/space, and the intake app as a share target (manifest,
service worker, and the POST /i/<code>/share fallback without the service worker)."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from conftest import pdf_with_text
from test_core import API
from test_security import _users, login

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


@pytest.fixture()
def two(client, monkeypatch):
    return _users(client, monkeypatch)


def docs(client):
    return client.get(f"{API}/documents").json()["items"]


# --- what the share menu offers --------------------------------------------------------------------------------

def test_share_accept_is_what_docs_stores_and_equal_in_the_web_app():
    from app import filecheck
    accept = filecheck.share_accept()
    assert set(filecheck.SHARE_MIME) == filecheck.KNOWN_EXT  # every stored type has its media types listed
    assert {".pdf", ".docx", ".heic", ".eml", ".zip", ".x_t"} <= set(accept) and "application/pdf" in accept
    assert not {f".{e}" for e in filecheck.BLOCKED_EXT | filecheck.MACRO_EXT} & set(accept)  # no programs, no macros
    assert "*/*" not in accept and "application/octet-stream" not in accept
    if not (FRONTEND / "share-accept.json").exists():
        pytest.skip("web app sources not here")
    assert json.loads((FRONTEND / "share-accept.json").read_text()) == accept  # vite.config.ts reads this file


def test_note_from_shared_text_and_link():
    from app import sharing
    assert sharing.note(None, "", " ") is None
    name, data = sharing.note("Tarif: neu/2027", "Look at this https://example.org/t", "https://example.org/t")
    assert name == "Tarif  neu 2027.txt" and data == b"Look at this https://example.org/t\n"
    assert sharing.note(None, "Hello", "https://a.b/c")[1] == b"Hello\n\nhttps://a.b/c\n"
    # the same names as the service worker (frontend/src/capture/share.test.ts)
    assert sharing.note_name("", "\n  first line\nsecond", "") == "first line.txt"
    assert sharing.note_name("", "", "https://a.b/c") == "https a.b c.txt"
    assert sharing.note_name("...") == "Note.txt" and sharing.note_name("x" * 100) == "x" * 80 + ".txt"


# --- the main app ------------------------------------------------------------------------------------------------

def test_share_fallback_stores_for_the_signed_in_person_only(client, two):
    client.cookies.clear()
    r = client.post("/share", files={"files": ("x.pdf", pdf_with_text("ohne Anmeldung"), "application/pdf")}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/?share=login"
    login(client, "bob")
    assert docs(client) == []
    r = client.post("/share", data={"title": "Bank letter"}, files={"files": ("x.pdf", pdf_with_text("Brief der Bank"), "application/pdf")},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/?stored=1"
    (d,) = docs(client)
    assert d["title"] == "Bank letter"
    bob_space = d["space_id"]
    # text and a link without files: a note, searchable like any text file
    r = client.post("/share", data={"title": "Tarif", "text": "Neuer Stromtarif ab Januar", "url": "https://example.org/tarif"}, follow_redirects=False)
    assert r.headers["location"] == "/?stored=1"
    note = next(x for x in docs(client) if x["title"] == "Tarif")
    assert client.get(f"{API}/documents", params={"q": "Stromtarif"}).json()["total"] == 1
    assert note["space_id"] == bob_space
    # the second person sees none of it
    login(client, "me")
    assert all(x["space_id"] != bob_space for x in docs(client))
    assert client.get(f"{API}/documents/{d['id']}").status_code in (403, 404)


def test_upload_takes_title_tags_and_a_space_one_may_write(client, two):
    login(client, "bob")
    r = client.post(f"{API}/documents/upload", data={"title": "Rechnung Werkstatt", "tags": "Auto, Steuer 2026"},
                    files={"files": ("scan.pdf", pdf_with_text("Rechnung Werkstatt"), "application/pdf")})
    assert r.status_code == 200, r.text
    (d,) = r.json()["added"]
    assert d["title"] == "Rechnung Werkstatt" and {t["name"] for t in d["tags"]} >= {"Auto", "Steuer 2026"}
    # several files: the title is not used for any of them
    r = client.post(f"{API}/documents/upload", data={"title": "Gleich"},
                    files=[("files", ("a.pdf", pdf_with_text("Eins"), "application/pdf")), ("files", ("b.pdf", pdf_with_text("Zwei"), "application/pdf"))]).json()
    assert len(r["added"]) == 2 and all(x["title"] != "Gleich" for x in r["added"])
    # the second person must not upload into Bob's space
    login(client, "me")
    r = client.post(f"{API}/documents/upload", data={"space_id": d["space_id"]}, files={"files": ("c.pdf", pdf_with_text("Fremd"), "application/pdf")})
    assert r.status_code in (403, 404)


def test_upload_reports_quarantine_and_duplicates_per_file(client):
    data = pdf_with_text("Doppelt")
    assert client.post(f"{API}/documents/upload", files={"files": ("a.pdf", data, "application/pdf")}).json()["added"]
    r = client.post(f"{API}/documents/upload", files={"files": ("a.pdf", data, "application/pdf")}).json()
    assert r["added"] == [] and r["errors"][0]["status"] == 409  # the app counts it as taken
    r = client.post(f"{API}/documents/upload", files={"files": ("tool.exe", b"MZ\x90\x00" + b"\x00" * 64, "application/octet-stream")}).json()
    assert r["added"] == [] and r["errors"][0]["status"] == 422  # refused: stays in the app's queue with the reason


# --- the intake app ----------------------------------------------------------------------------------------------

@pytest.fixture()
def intake(client, monkeypatch):
    """The intake port in front of the test app (as the internal listener)."""
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    intake_server._hits.clear()

    class Docs:
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Docs())
    return TestClient(intake_server.app), client.get(f"{API}/intake-link").json()["code"]


def test_intake_manifest_is_a_share_target_and_its_worker_takes_shares(intake):
    from app import filecheck
    ic, code = intake
    m = ic.get(f"/i/{code}/manifest.webmanifest").json()
    st = m["share_target"]
    assert st["action"] == f"/i/{code}/share" and st["method"] == "POST" and st["enctype"] == "multipart/form-data"
    assert st["params"]["files"][0]["name"] == "files" and st["params"]["files"][0]["accept"] == filecheck.share_accept()
    assert st["params"]["text"] == "text" and st["params"]["url"] == "url"
    assert m["scope"] == m["id"] == f"/i/{code}" and st["action"].startswith(m["scope"] + "/")
    sw = ic.get(f"/i/{code}/sw.js").text
    assert "importScripts('/share-sw.js')" in sw and "method !== 'GET'" in sw


def test_intake_serves_the_share_handler_from_the_web_build(intake, tmp_path, monkeypatch):
    from app import intake_server
    ic, _ = intake
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "intake.html").write_text("<html><head></head></html>")
    (tmp_path / "web" / "share-sw.js").write_text("self.docsShare = {}")
    monkeypatch.setattr(intake_server, "_web", lambda: tmp_path / "web")
    r = ic.get("/share-sw.js")
    assert r.status_code == 200 and r.text == "self.docsShare = {}" and r.headers["cache-control"] == "no-cache"
    assert r.headers["x-content-type-options"] == "nosniff"
    # fourth review: the share handler checks shared files against the same list on the phone
    (tmp_path / "web" / "share-accept.json").write_text('[".pdf"]')
    r = ic.get("/share-accept.json")
    assert r.status_code == 200 and r.json() == [".pdf"] and r.headers["cache-control"] == "no-cache"


def test_the_phone_knows_the_upload_limit(client, intake, monkeypatch):
    """Shared files are checked against the limit on the phone already (fourth review); the server refuses anyway."""
    from app.config import settings
    monkeypatch.setattr(settings, "max_upload_mb", 7)
    monkeypatch.setenv("DOCS_MAX_UPLOAD_MB", "7")
    assert client.get(f"{API}/me").json()["max_upload_mb"] == 7
    ic, code = intake
    assert ic.get(f"/i/{code}/who").json()["max_upload_mb"] == 7


def test_intake_share_without_service_worker_goes_the_upload_way(client, intake):
    ic, code = intake
    r = ic.post(f"/i/{code}/share", data={"title": "Quittung Bäcker"}, files={"files": ("q.pdf", pdf_with_text("Quittung"), "application/pdf")},
                follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == f"/i/{code}?stored=1&refused=0"
    (d,) = docs(client)
    assert d["title"] == "Quittung Bäcker"
    # the same again: already there counts as arrived
    r = ic.post(f"/i/{code}/share", files={"files": ("q.pdf", pdf_with_text("Quittung"), "application/pdf")}, follow_redirects=False)
    assert r.headers["location"] == f"/i/{code}?stored=1&refused=0" and len(docs(client)) == 1
    # a program is refused by the same checks as every upload
    r = ic.post(f"/i/{code}/share", files={"files": ("x.exe", b"MZ" + b"\x00" * 64, "application/octet-stream")}, follow_redirects=False)
    assert r.headers["location"] == f"/i/{code}?stored=0&refused=1" and len(docs(client)) == 1
    # shared text: a note
    r = ic.post(f"/i/{code}/share", data={"text": "Paketnummer 12345 abholen"}, follow_redirects=False)
    assert r.headers["location"] == f"/i/{code}?stored=1&refused=0"
    assert any(x["title"] == "Paketnummer 12345 abholen" for x in docs(client))


def test_intake_share_keeps_the_limits_and_the_page_headers(client, intake, monkeypatch):
    ic, code = intake
    monkeypatch.setenv("DOCS_INTAKE_MAX_FILES", "2")
    files = [("files", (f"{i}.pdf", pdf_with_text(f"Seite {i}"), "application/pdf")) for i in range(3)]
    r = ic.post(f"/i/{code}/share", files=files, follow_redirects=False)
    assert r.status_code == 413 and r.headers["content-type"].startswith("text/html")
    csp = r.headers["content-security-policy"]
    assert "frame-ancestors 'none'" in csp and r.headers["x-frame-options"] == "DENY" and f'href="/i/{code}"' in r.text
    assert "<script" not in r.text and docs(client) == []
    r = ic.post(f"/i/{code}/share", content=b"x", headers={"Content-Length": str(10 ** 12), "Content-Type": "multipart/form-data; boundary=x"})
    assert r.status_code == 413  # refused before the body is read
    assert ic.post(f"/i/{code}/share", data={"text": " "}, follow_redirects=False).status_code == 422  # nothing shared
    # an unknown link: the page that removes the old service worker, nothing stored
    r = ic.post("/i/" + "Z" * 24 + "/share", files={"files": ("q.pdf", pdf_with_text("Fremd"), "application/pdf")}, follow_redirects=False)
    assert r.status_code == 404 and "unregister" in r.text and docs(client) == []
    # GET of the action stores nothing (the share is a POST)
    assert ic.get(f"/i/{code}/share").status_code in (404, 405) and docs(client) == []


def test_intake_share_is_limited_per_address(client, intake, monkeypatch):
    ic, code = intake
    monkeypatch.setenv("DOCS_INTAKE_PER_MINUTE", "1")
    assert ic.post(f"/i/{code}/share", data={"text": "eins"}, follow_redirects=False).status_code == 303
    assert ic.post(f"/i/{code}/share", data={"text": "zwei"}, follow_redirects=False).status_code == 429


def test_intake_upload_reports_the_status_of_each_refusal(client, intake):
    ic, code = intake
    data = pdf_with_text("Einmal")
    assert ic.post(f"/i/{code}", files={"files": ("a.pdf", data, "application/pdf")}).json()["accepted"] == 1
    r = ic.post(f"/i/{code}", data={"title": "x"}, files={"files": ("a.pdf", data, "application/pdf")}).json()
    assert r["accepted"] == 0 and r["errors"][0]["status"] == 409
