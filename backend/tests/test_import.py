"""Import from Paperless-ngx (export folder, zip, API) and Papra (data folder, API); a second run adds nothing."""
import json
import sqlite3
import zipfile

import httpx

from conftest import pdf_with_text
from test_core import API


def _paperless_export(root):
    root.mkdir(parents=True)
    (root / "2026-01-05 HDI Police.pdf").write_bytes(pdf_with_text("HDI Police Kfz"))
    (root / "Stromrechnung.pdf").write_bytes(pdf_with_text("Stadtwerke Strom 2026"))
    (root / "metadata.json").write_text(json.dumps({"version": "2.20.0"}))
    items = [
        {"model": "documents.correspondent", "pk": 1, "fields": {"name": "HDI", "match": "", "matching_algorithm": 6}},
        {"model": "documents.documenttype", "pk": 1, "fields": {"name": "Police", "match": "", "matching_algorithm": 6}},
        {"model": "documents.tag", "pk": 1, "fields": {"name": "Auto", "color": "#2e7d32", "match": "kfz", "matching_algorithm": 1, "is_inbox_tag": False}},
        {"model": "documents.tag", "pk": 2, "fields": {"name": "Posteingang", "color": "#a6cee3", "match": "", "matching_algorithm": 0, "is_inbox_tag": True}},
        {"model": "documents.customfield", "pk": 1, "fields": {"name": "Vertragsnummer", "data_type": "string", "extra_data": {}}},
        {"model": "documents.document", "pk": 10, "fields": {"title": "HDI Police", "content": "HDI Police Kfz", "created": "2026-01-05",
         "correspondent": 1, "document_type": 1, "tags": [1], "archive_serial_number": 42, "mime_type": "application/pdf",
         "original_filename": "police.pdf", "added": "2026-01-06T10:00:00Z"}, "__exported_file_name__": "2026-01-05 HDI Police.pdf"},
        {"model": "documents.document", "pk": 11, "fields": {"title": "Strom", "content": "Stadtwerke Strom 2026", "created": "2026-02-01",
         "correspondent": None, "document_type": None, "tags": [2], "archive_serial_number": None, "mime_type": "application/pdf",
         "original_filename": "strom.pdf"}, "__exported_file_name__": "Stromrechnung.pdf"},
        {"model": "documents.note", "pk": 1, "fields": {"document": 10, "note": "Original im Ordner Auto", "user": 1}},
        {"model": "documents.customfieldinstance", "pk": 1, "fields": {"document": 10, "field": 1, "value_text": "KV-4711"}},
    ]
    (root / "manifest.json").write_text(json.dumps(items))
    return root


def test_paperless_export_folder_and_zip(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_IMPORT_DIR", str(tmp_path / "import"))
    root = _paperless_export(tmp_path / "import" / "paperless")
    found = client.get(f"{API}/import/found").json()
    assert any(x["kind"] == "paperless_export" for x in found["items"])
    body = {"kind": "paperless_export", "path": str(root)}
    chk = client.post(f"{API}/import/check", json=body).json()
    assert chk["ok"] and chk["summary"]["documents"] == 2 and chk["summary"]["tags"] == 2
    from app import db, importer
    with db.SessionLocal() as s:
        r = importer.run(s, importer.PaperlessExport(root))
    assert (r.new, r.skipped, r.errors) == (2, 0, [])
    docs = {d["title"]: d for d in client.get(f"{API}/documents", params={"limit": 10, "status": ""}).json()["items"]}
    police = client.get(f"{API}/documents/{docs['HDI Police']['id']}").json()
    assert police["status"] == "filed" and police["correspondent"] == "HDI" and police["asn"] == 42 and police["doc_date"] == "2026-01-05"
    assert {t["name"] for t in police["tags"]} == {"Auto"} and police["note"] == "Original im Ordner Auto"
    assert police["fields"]["Vertragsnummer"] == "KV-4711" and police["fields"]["paperless_id"] == 10
    assert client.get(f"{API}/documents/{docs['Strom']['id']}").json()["status"] == "inbox"  # inbox tag → on the stack
    tag = next(t for t in client.get(f"{API}/tags").json()["items"] if t["name"] == "Auto")
    assert tag["matching"] == "any" and tag["match"] == "kfz"
    # the same export as a zip: everything already there
    z = tmp_path / "import" / "zipped"
    z.mkdir()
    with zipfile.ZipFile(z / "export-2026-12-11.zip", "w") as zf:
        for p in root.iterdir():
            zf.write(p, f"export/{p.name}")
    with db.SessionLocal() as s:
        again = importer.run(s, importer.PaperlessExport(z))
    assert again.new == 0 and again.skipped == 2


def test_paperless_encrypted_export_is_refused(tmp_path):
    import pytest
    from app import importer
    from app.commands import CommandError
    root = _paperless_export(tmp_path / "exp")
    (root / "metadata.json").write_text(json.dumps({"version": "2.20", "__crypto__": {"__key_iters__": 1}}))
    with pytest.raises(CommandError):
        importer.PaperlessExport(root)


def test_paths_outside_the_import_folders_are_refused(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_IMPORT_DIR", str(tmp_path / "import"))
    r = client.post(f"{API}/import/check", json={"kind": "paperless_export", "path": "/etc"}).json()
    assert not r["ok"] and "Only folders" in r["message"]


def test_papra_data_folder(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_IMPORT_DIR", str(tmp_path / "import"))
    root = tmp_path / "import" / "papra"
    (root / "db").mkdir(parents=True)
    (root / "documents" / "org_1" / "originals").mkdir(parents=True)
    (root / "documents" / "org_1" / "originals" / "doc_1.pdf").write_bytes(pdf_with_text("Mietvertrag Garage"))
    con = sqlite3.connect(root / "db" / "db.sqlite")
    con.executescript("""
      CREATE TABLE organizations (id TEXT PRIMARY KEY, name TEXT);
      CREATE TABLE documents (id TEXT PRIMARY KEY, organization_id TEXT, name TEXT, original_name TEXT, mime_type TEXT, content TEXT,
        original_storage_key TEXT, document_date INTEGER, created_at INTEGER, notes TEXT, is_deleted INTEGER, file_encryption_algorithm TEXT);
      CREATE TABLE tags (id TEXT PRIMARY KEY, organization_id TEXT, name TEXT, color TEXT, description TEXT);
      CREATE TABLE documents_tags (document_id TEXT, tag_id TEXT);
      INSERT INTO organizations VALUES ('org_1', 'Familie');
      INSERT INTO documents VALUES ('doc_1', 'org_1', 'Mietvertrag Garage.pdf', 'scan001.pdf', 'application/pdf', 'Mietvertrag Garage',
        'org_1/originals/doc_1.pdf', 1767225600000, 1767225600000, 'unterschrieben', 0, NULL);
      INSERT INTO documents VALUES ('doc_2', 'org_1', 'Alt.pdf', 'alt.pdf', 'application/pdf', '', 'org_1/originals/doc_2.pdf', NULL, NULL, NULL, 1, NULL);
      INSERT INTO tags VALUES ('tag_1', 'org_1', 'Garage', '#d32f2f', NULL);
      INSERT INTO documents_tags VALUES ('doc_1', 'tag_1');
    """)
    con.commit()
    con.close()
    chk = client.post(f"{API}/import/check", json={"kind": "papra_data", "path": str(root)}).json()
    assert chk["ok"] and chk["summary"]["documents"] == 1 and chk["summary"]["organizations"] == ["Familie"]
    from app import db, importer
    with db.SessionLocal() as s:
        r = importer.run(s, importer.PapraData(root))
    assert (r.new, r.errors) == (1, [])
    d = client.get(f"{API}/documents", params={"q": "Garage"}).json()["items"][0]
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["title"] == "Mietvertrag Garage" and full["doc_date"] == "2026-01-01" and full["note"] == "unterschrieben"
    assert [t["name"] for t in full["tags"]] == ["Garage"] and full["fields"]["papra_id"] == "doc_1"


def _mock_client(monkeypatch, handler):
    real = httpx.Client

    def make(*a, **kw):
        kw.pop("transport", None)
        return real(*a, transport=httpx.MockTransport(handler), **kw)
    monkeypatch.setattr(httpx, "Client", make)


def test_paperless_api(client, monkeypatch):
    pdf = pdf_with_text("Rechnung 99 Telekom")

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["Authorization"] == "Token t0k"
        path = req.url.path
        page = {"count": 1, "next": None}
        if path == "/api/tags/":
            return httpx.Response(200, json={**page, "results": [{"id": 1, "name": "Telefon", "color": "#1f6fd1", "match": "", "matching_algorithm": 6, "is_inbox_tag": False}]})
        if path == "/api/correspondents/":
            return httpx.Response(200, json={**page, "results": [{"id": 3, "name": "Telekom"}]})
        if path == "/api/document_types/":
            return httpx.Response(200, json={**page, "results": [{"id": 4, "name": "Invoice"}]})
        if path == "/api/custom_fields/":
            return httpx.Response(200, json={**page, "results": []})
        if path == "/api/documents/":
            return httpx.Response(200, json={**page, "results": [{"id": 7, "title": "Telekom Rechnung", "content": "Rechnung 99 Telekom", "tags": [1],
                                                                  "correspondent": 3, "document_type": 4, "created": "2026-03-01", "archive_serial_number": None,
                                                                  "original_file_name": "telekom.pdf", "notes": [{"note": "bezahlt per Lastschrift"}], "custom_fields": []}]})
        if path == "/api/documents/7/download/":
            assert req.url.params["original"] == "true"
            return httpx.Response(200, content=pdf, headers={"Content-Type": "application/pdf"})
        return httpx.Response(404)
    _mock_client(monkeypatch, handler)
    from app import db, importer
    src = importer.PaperlessApi("https://paperless.example.org", "t0k")
    assert src.summary()["documents"] == 1
    with db.SessionLocal() as s:
        r = importer.run(s, src)
    assert (r.new, r.errors) == (1, [])
    d = client.get(f"{API}/documents", params={"q": "Telekom"}).json()["items"][0]
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["doc_type"] == "invoice"  # matched the built-in type by name
    assert full["correspondent"] == "Telekom" and full["note"] == "bezahlt per Lastschrift" and [t["name"] for t in full["tags"]] == ["Telefon"]


def test_papra_api(client, monkeypatch):
    pdf = pdf_with_text("Arztrechnung Dr. Meier")

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["Authorization"] == "Bearer k3y"
        path = req.url.path
        if path == "/api/organizations":
            return httpx.Response(200, json={"organizations": [{"id": "org_1", "name": "Ich"}]})
        if path == "/api/organizations/org_1/documents":
            docs = [{"id": "d1", "name": "Arztrechnung.pdf", "originalName": "IMG_1.pdf", "mimeType": "application/pdf", "content": "Arztrechnung Dr. Meier",
                     "documentDate": "2026-04-02T00:00:00.000Z", "createdAt": "2026-04-03T08:00:00.000Z", "tags": [{"id": "t1", "name": "Gesundheit", "color": "#d32f2f"}]}]
            return httpx.Response(200, json={"documents": docs if req.url.params.get("pageIndex") == "0" else [], "documentsCount": 1})
        if path == "/api/organizations/org_1/documents/d1/file":
            return httpx.Response(200, content=pdf)
        return httpx.Response(404)
    _mock_client(monkeypatch, handler)
    from app import db, importer
    src = importer.PapraApi("https://papra.example.org/", "k3y")
    assert src.summary() == {"documents": 1, "organizations": ["Ich"]}
    with db.SessionLocal() as s:
        r = importer.run(s, src)
    assert (r.new, r.errors) == (1, [])
    d = client.get(f"{API}/documents", params={"q": "Arztrechnung"}).json()["items"][0]
    full = client.get(f"{API}/documents/{d['id']}").json()
    assert full["title"] == "Arztrechnung" and full["doc_date"] == "2026-04-02" and [t["name"] for t in full["tags"]] == ["Gesundheit"]
