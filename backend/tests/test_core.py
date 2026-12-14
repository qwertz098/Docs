import io
import zipfile

from conftest import jpeg_with_exif, pdf_with_text

API = "/api/v1"


def upload(client, name, data, ctype="application/pdf"):
    r = client.post(f"{API}/documents/upload", files={"files": (name, data, ctype)})
    assert r.status_code == 200, r.text
    body = r.json()
    assert not body["errors"], body["errors"]
    return body["added"][0]


def test_every_command_has_a_route_and_a_tool(client):
    from app.commands import REGISTRY
    spec = client.get("/openapi.json").json()
    ops = {op["operationId"] for path in spec["paths"].values() for op in path.values()}
    assert set(REGISTRY) <= ops
    r = client.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                    headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25"})
    if r.status_code == 200 and "result" in r.json():
        tools = {t["name"] for t in r.json()["result"]["tools"]}
        assert {n.replace(".", "_") for n in REGISTRY if n != "proposal.decide"} <= tools
    else:  # protocol handshake differs by revision; check the server object instead
        from app import mcp_server
        names = {t.name for t in mcp_server.build()._tool_manager.list_tools()}
        assert {n.replace(".", "_") for n in REGISTRY if n != "proposal.decide"} <= names


def test_pdf_upload_text_suggestions_stack_and_search(client):
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung Nr. RE-77 vom 03.12.2026 Gesamtbetrag 119,00 EUR"))
    assert d["status"] == "inbox" and d["text_source"] == "textlayer"
    assert d["suggestions"]["invoice_number"]["value"] == "RE-77"
    assert d["suggestions"]["amount"]["check"] == "found"
    original = [f for f in d["files"] if f["role"] == "main"][0]
    content = client.get(f"{API}/files/{original['id']}").content
    assert content == pdf_with_text("Rechnung Nr. RE-77 vom 03.12.2026 Gesamtbetrag 119,00 EUR")  # bit for bit
    assert client.get(f"{API}/documents/{d['id']}/thumbnail").status_code == 200
    r = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []}).json()
    assert r["doc_type"] == "invoice" and r["amount"] == 119.0 and r["fields"]["invoice_number"] == "RE-77"
    assert client.get(f"{API}/documents", params={"status": "inbox"}).json()["total"] == 1
    client.post(f"{API}/documents/{d['id']}/file")
    assert client.get(f"{API}/documents", params={"status": "inbox"}).json()["total"] == 0
    hits = client.get(f"{API}/documents", params={"q": "gesamtbetrag"}).json()
    assert hits["total"] == 1 and hits["items"][0]["snippet"]
    dup = client.post(f"{API}/documents/upload", files={"files": ("again.pdf", content, "application/pdf")}).json()
    assert dup["errors"][0]["status"] == 409


def test_executable_is_rejected(client):
    r = client.post(f"{API}/documents/upload", files={"files": ("tool.exe", b"MZ\x90\x00" + b"\x00" * 100, "application/octet-stream")}).json()
    assert r["errors"] and r["errors"][0]["status"] == 422


def test_tags_tasks_views_export(client):
    d = upload(client, "brief.txt", b"Versicherung Police 4711, Kuendigung bis 30.06.2027", "text/plain")
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Auto", "todo"]})
    client.patch(f"{API}/documents/{d['id']}", json={"due_date": "2027-06-30", "correspondent": "HUK"})
    tasks = client.get(f"{API}/tasks").json()
    assert tasks["total"] == 1 and tasks["items"][0]["due_date"] == "2027-06-30"
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["done"]})
    assert client.get(f"{API}/tasks").json()["total"] == 0
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Versicherung"]})
    assert client.get(f"{API}/documents", params={"tag": "Auto"}).json()["total"] == 1
    assert client.get(f"{API}/documents", params={"tag": "Versicherung"}).json()["total"] == 1  # one document, found under every tag
    both = client.get(f"{API}/documents", params=[("tags", "Auto"), ("tags", "Versicherung")]).json()
    assert both["total"] == 1
    view = client.post(f"{API}/views", json={"name": "Auto + HUK", "query": {"tags": ["Auto"], "correspondent": "HUK"}}).json()
    assert view["count"] == 1 and {x["name"]: x["count"] for x in client.get(f"{API}/tags").json()["items"]}["Auto"] == 1
    z = zipfile.ZipFile(io.BytesIO(client.get(f"{API}/views/{view['id']}/export").content))
    assert "index.csv" in z.namelist() and len(z.namelist()) == 2


def test_capture_keeps_originals_and_metadata_choice(client):
    jpg = jpeg_with_exif()
    pdf = pdf_with_text("Kassenbon Baumarkt Summe 12,50 EUR")
    r = client.post(f"{API}/capture", files=[("pdf", ("scan.pdf", pdf, "application/pdf")), ("images", ("p1.jpg", jpg, "image/jpeg"))],
                    data={"keep_metadata": "true", "tags": "tax"})
    assert r.status_code == 200, r.text
    d = r.json()
    src = [f for f in d["files"] if f["role"] == "source"][0]
    assert client.get(f"{API}/files/{src['id']}").content == jpg
    assert d["source"] == "capture" and [t["name"] for t in d["tags"]] == ["tax"]
    r2 = client.post(f"{API}/capture", files=[("pdf", ("scan2.pdf", pdf_with_text("Zweiter Bon 3,00 EUR"), "application/pdf")),
                                              ("images", ("p1.jpg", jpg, "image/jpeg"))], data={"keep_metadata": "false"}).json()
    src2 = [f for f in r2["files"] if f["role"] == "source"][0]
    stripped = client.get(f"{API}/files/{src2['id']}").content
    assert b"PhoneMaker" in jpg and b"PhoneMaker" not in stripped and stripped.endswith(jpg[-200:])


def test_agent_delete_is_a_proposal_and_audit_chain(client):
    from app.commands import Context, run
    from app import db
    d = upload(client, "a.txt", b"Mietvertrag Wohnung", "text/plain")
    with db.SessionLocal() as session:
        out = run(Context(session, "agent", "mcp"), "document.delete", {"id": d["id"]})
    assert out.command == "document.delete"
    assert client.get(f"{API}/documents/{d['id']}").json()["deleted_at"] is None
    props = client.get(f"{API}/proposals").json()["items"]
    client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True})
    assert client.get(f"{API}/documents/{d['id']}").json()["deleted_at"] is not None
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 1
    audit = client.get(f"{API}/audit").json()
    assert audit["chain_ok"] and {"create", "propose", "decide", "trash"} <= {a["action"] for a in audit["items"]}


def test_external_text_and_page_image(client):
    d = upload(client, "scan.pdf", pdf_with_text("x"))
    page = client.get(f"{API}/documents/{d['id']}/page-image", params={"page": 1}).json()
    assert page["pages"] == 1 and len(page["png_base64"]) > 100
    r = client.put(f"{API}/documents/{d['id']}/text", json={"text": "Stromrechnung Stadtwerke 88,20 EUR", "source": "external"}).json()
    assert r["text_source"] == "external"
    assert client.get(f"{API}/documents", params={"q": "stadtwerke"}).json()["total"] == 1


def test_semantic_search_and_ask_with_fake_embeddings(client, monkeypatch):
    import numpy as np
    from app import semantic
    from app.config import settings
    monkeypatch.setattr(settings, "embed_url", "http://embed")
    topics = {"auto": 0, "kfz": 0, "wagen": 0, "strom": 1, "energie": 1}

    def fake_embed(texts):
        out = []
        for t in texts:
            v = np.zeros(4, dtype=np.float32)
            for w, i in topics.items():
                if w in t.lower():
                    v[i] += 1
            v[3] += 0.01
            out.append(v / np.linalg.norm(v))
        return np.array(out)
    monkeypatch.setattr(semantic, "embed", fake_embed)
    a = upload(client, "kfz.txt", b"KFZ-Versicherung fuer den Wagen", "text/plain")
    upload(client, "strom.txt", b"Stromabrechnung Energie 2026", "text/plain")
    hits = client.get(f"{API}/documents", params={"q": "auto", "mode": "meaning"}).json()
    assert hits["items"][0]["id"] == a["id"]
    ask = client.post(f"{API}/ask", json={"question": "Was kostet mein Auto?"}).json()
    assert ask["model"] is False and ask["sources"][0]["id"] == a["id"]


def test_tagging_from_pool_rules_learned_and_erp_source(client):
    tags = client.post(f"{API}/tags", json={"name": "Auto", "group": "Bereich", "matching": "any", "match": "kfz fahrzeug"}).json()
    assert tags["group"] == "Bereich"
    client.post(f"{API}/tags", json={"name": "Lieferschein", "group": "ERP", "matching": "none"})
    d = upload(client, "kfz.txt", b"HDI Versicherung KFZ-Haftpflicht fuer Ihr Fahrzeug", "text/plain")
    sug = d["suggestions"]["tags"]
    assert {"name": "Auto", "group": "Bereich", "existing": True, "source": "rule"} in [{k: v for k, v in t.items() if k != "why"} for t in sug]
    assert next(t for t in sug if t["name"] == "Auto")["why"] == {"kind": "tag", "id": tags["id"], "name": "Auto", "by": "rule"}
    r = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": ["tag:Auto"]}).json()
    assert [(t["name"], t["source"]) for t in r["tags"]] == [("Auto", "rule")]
    # learned: two documents of a correspondent teach its words
    for n in (1, 2):
        x = upload(client, f"spk{n}.txt", f"Sparkasse Kontoauszug Girokonto Nummer {n} Saldo Buchungen Monat".encode(), "text/plain")
        client.patch(f"{API}/documents/{x['id']}", json={"correspondent": "Sparkasse"})
    y = upload(client, "spk3.txt", b"Kontoauszug Girokonto Saldo Buchungen Dezember", "text/plain")
    assert y["suggestions"]["correspondent"]["value"] == "Sparkasse"
    assert y["suggestions"]["correspondent"]["why"]["by"] == "learned"  # "why this suggestion?" names the learned words
    # an actor header saying "erp" grants nothing (MiniERP review 2026-12-13): with the desktop app's per-install token it
    # is still a person's tag; the source "erp" comes only from the ERP's own service token (test_erp_link.py)
    import os
    os.environ["DOCS_SERVICE_TOKEN"] = "erp-service-token-0123456789"
    try:
        e = client.post(f"{API}/documents/{y['id']}/tags", json={"add": ["Lieferschein"]},
                        headers={"X-Docs-Actor": "erp", "Authorization": "Bearer erp-service-token-0123456789"}).json()
    finally:
        del os.environ["DOCS_SERVICE_TOKEN"]
    assert [(t["name"], t["group"], t["source"]) for t in e["tags"]] == [("Lieferschein", "ERP", "user")]


def test_folder_source_with_subfolder_tags_and_move(client, tmp_path):
    share = tmp_path / "consume" / "scanner"  # below the consume root (DOCS_CONSUME_ROOT in conftest)
    (share / "Auto").mkdir(parents=True)
    (share / "Auto" / "tuev.txt").write_bytes(b"TUeV Bericht Hauptuntersuchung bestanden")
    (share / "brief.txt").write_bytes(b"Brief der Stadt")
    src = client.post(f"{API}/sources", json={"name": "Scanner", "kind": "folder", "path": str(share)}).json()
    r = client.post(f"{API}/sources/{src['id']}/run").json()
    assert r["documents"] == 2 and r["failed"] == 0
    assert not (share / "brief.txt").exists() and (share / "Docs-abgelegt" / "Auto" / "tuev.txt").exists()
    docs = client.get(f"{API}/documents", params={"tag": "Auto"}).json()
    assert docs["total"] == 1
    assert client.post(f"{API}/sources/{src['id']}/run").json()["documents"] == 0


def test_backup_set_is_readable_and_verifiable(client, tmp_path, monkeypatch):
    import json
    import subprocess
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung Nr. 5 vom 03.12.2026 Gesamtbetrag 10,00 EUR"))
    client.patch(f"{API}/documents/{d['id']}", json={"doc_date": "2026-12-03", "title": "Stadtwerke Rechnung"})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Haus"]})
    r = client.post(f"{API}/backups", json={"label": "vor Update"}).json()
    root = tmp_path / "backups" / r["name"]
    assert r["documents"] == 1
    from app.config import settings
    for name in ("index.html", "index.csv", "docs.json", "SPEC.md", "README.txt", "checksums.sha256"):
        assert (root / name).exists(), name
    assert (root / "database" / "docs.sqlite3").exists() == settings.is_sqlite  # the exact copy exists for SQLite only
    pdf = root / "files" / "Me" / "2026" / "2026-12-03_Stadtwerke Rechnung.pdf"
    assert pdf.read_bytes() == pdf_with_text("Rechnung Nr. 5 vom 03.12.2026 Gesamtbetrag 10,00 EUR")
    meta = json.loads((root / "docs.json").read_text())
    assert meta["format"] == "docs-backup/1" and meta["documents"][0]["tags"][0]["name"] == "Haus"
    assert '"password":' not in (root / "docs.json").read_text() and "password_hash" in meta["users"][0]  # hashes only (complete set)
    assert meta["tables"]["document"] == 1 and (root / "data" / "document.json").is_file()
    assert "Stadtwerke Rechnung" in (root / "index.html").read_text()
    assert subprocess.run(["sha256sum", "-c", "--quiet", "checksums.sha256"], cwd=root).returncode == 0
    assert client.post(f"{API}/backups/{r['name']}/verify").json()["ok"]
    pdf.write_bytes(b"changed")
    assert not client.post(f"{API}/backups/{r['name']}/verify").json()["ok"]


def test_invoice_to_pay_workflow_with_mail_link(client, monkeypatch):
    from datetime import date, timedelta
    from app import db, workflows
    sent = []
    monkeypatch.setenv("DOCS_SMTP_HOST", "smtp.example")
    monkeypatch.setenv("DOCS_NOTIFY_EMAIL", "me@example.org")
    monkeypatch.setattr(workflows, "send_mail", lambda to, subject, text: sent.append((to, subject, text)))
    due = (date.today() + timedelta(days=2)).strftime("%d.%m.%Y")
    d = upload(client, "strom.pdf", pdf_with_text(f"Stadtwerke GmbH\nRechnung Nr. SW-1\nGesamtbetrag 88,20 EUR\nzahlbar bis {due}"))
    r = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []}).json()
    names = {t["name"] for t in r["tags"]}
    assert {"unpaid", "todo"} <= names and r["due_date"] == (date.today() + timedelta(days=2)).isoformat()
    assert client.get(f"{API}/tasks").json()["total"] == 1
    from datetime import datetime, time
    with db.SessionLocal() as session:
        assert workflows.daily(session, datetime.combine(date.today(), time(6))) == 0  # not before 8 o'clock
        assert workflows.daily(session, datetime.combine(date.today(), time(9))) == 1
        assert workflows.daily(session, datetime.combine(date.today(), time(10))) == 0  # once a day
    token = sent[0][2].split("/act/")[1].split()[0]
    assert "Bezahlt" in client.get(f"/act/{token}").text and {"unpaid"} <= {t["name"] for t in client.get(f"{API}/documents/{d['id']}").json()["tags"]}
    assert client.post(f"/act/{token}").status_code == 200
    done = client.get(f"{API}/documents/{d['id']}").json()
    assert {"paid"} <= {t["name"] for t in done["tags"]} and not {"unpaid", "todo"} & {t["name"] for t in done["tags"]}
    assert done["fields"]["paid_on"] == date.today().isoformat()
    assert client.post(f"/act/{token[:-2]}xx").status_code == 410


def test_filing_settings_merge_and_delete(client):
    a = upload(client, "a.pdf", pdf_with_text("HDI Versicherung AG\nBeitragsrechnung"))
    b = upload(client, "b.pdf", pdf_with_text("HDI Versicherung\nPolice"))
    hdi = client.post(f"{API}/correspondents", json={"name": "HDI", "matching": "any", "match": "hdi"}).json()
    other = client.post(f"{API}/correspondents", json={"name": "HDI Versicherung AG"}).json()
    assert client.post(f"{API}/correspondents", json={"name": "hdi"}).status_code == 409
    assert client.post(f"{API}/correspondents", json={"name": "X", "matching": "regex", "match": "("}).status_code == 400
    client.patch(f"{API}/documents/{a['id']}", json={"id": a["id"], "correspondent": "HDI Versicherung AG"})
    r = client.post(f"{API}/correspondents/{other['id']}/merge", json={"id": other["id"], "into": hdi["id"]})
    assert r.status_code == 200 and r.json()["count"] == 1
    assert client.get(f"{API}/documents/{a['id']}").json()["correspondent"] == "HDI"
    # tags: merge KFZ into Auto, status tags stay
    client.post(f"{API}/documents/{a['id']}/tags", json={"add": ["KFZ"]})
    client.post(f"{API}/documents/{b['id']}/tags", json={"add": ["KFZ", "Auto"]})
    tags = {t["name"]: t for t in client.get(f"{API}/tags").json()["items"]}
    r = client.post(f"{API}/tags/{tags['KFZ']['id']}/merge", json={"id": tags["KFZ"]["id"], "into": tags["Auto"]["id"]})
    assert r.status_code == 200
    tags = {t["name"]: t for t in client.get(f"{API}/tags").json()["items"]}
    assert "KFZ" not in tags and tags["Auto"]["count"] == 2
    assert client.delete(f"{API}/tags/{tags['todo']['id']}").status_code == 409
    # document types: create with code, delete keeps documents
    dt = client.post(f"{API}/doc-types", json={"name": "Kontoauszug", "matching": "any", "match": "kontoauszug"}).json()
    assert dt["code"] == "kontoauszug"
    assert client.delete(f"{API}/doc-types/{dt['id']}").status_code == 200
    assert client.delete(f"{API}/correspondents/{hdi['id']}").status_code == 200
    assert client.get(f"{API}/documents/{a['id']}").json()["correspondent"] is None


def test_builtin_views(client):
    from datetime import date
    views = {v["builtin"]: v for v in client.get(f"{API}/views").json()["items"] if v["builtin"]}
    assert list(views)[:3] == ["todo", "unpaid", "recent"] and "paper" in views and "trash" in views
    d = upload(client, "steuer.pdf", pdf_with_text(f"Spendenquittung\nDatum 01.02.{date.today().year}"))
    client.patch(f"{API}/documents/{d['id']}", json={"id": d["id"], "doc_date": f"{date.today().year}-02-01"})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["tax"]})
    old = upload(client, "alt.pdf", pdf_with_text("Spende 2019"))
    client.patch(f"{API}/documents/{old['id']}", json={"id": old["id"], "doc_date": "2019-02-01"})
    client.post(f"{API}/documents/{old['id']}/tags", json={"add": ["tax"]})
    items = client.get(f"{API}/views").json()["items"]
    assert any(v["builtin"] == "tax_last" for v in items)
    tax = next(v for v in items if v["builtin"] == "tax")
    assert tax["count"] == 1 and tax["previews"] == [d["id"]]
    # a built-in view is hidden instead of deleted, and stays hidden after the next start
    assert client.delete(f"{API}/views/{tax['id']}").status_code == 200
    from app import db, views
    with db.SessionLocal() as session:
        views.seed_views(session)
    again = [v for v in client.get(f"{API}/views").json()["items"] if v["builtin"] == "tax"]
    assert len(again) == 1 and again[0]["hidden"]
    assert client.patch(f"{API}/views/{tax['id']}", json={"id": tax["id"], "hidden": False, "position": 0}).json()["position"] == 0
