"""Pages (rotate, split, merge, possible duplicates; 2026-12-13) together with the ERP link and the recognition work of
the same day (mails, Office files, password-protected PDFs): what a person may do with an app's document, that hints
and derived files never name a document the reader may not read, how a locked PDF's pages are turned and copied, and
that a new version starts its pages and its duplicate signature afresh. Runs on SQLite and, with
DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import io

from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions as U

from test_erp_link import APP_H, app_upload, b64, erp  # noqa: F401  (fixture)
from test_groups import login
from test_mail_office import _eml_plain, xlsx
from test_pages import scan_pdf, upload
from test_pdflock import PASSWORD

API = "/api/v1"
TEXT = ("Sehr geehrte Damen und Herren wir bestätigen hiermit den Eingang Ihrer Bestellung über zwölf Kugelventile aus "
        "Edelstahl mit Flanschanschluss sowie die Lieferung frei Haus innerhalb von vierzehn Tagen nach Auftragseingang "
        "und bitten um Prüfung der beigefügten Unterlagen zur Abnahme durch Ihre Qualitätssicherung")


def locked_scan(pages: int = 3, permissions: int = -1) -> bytes:
    """A scan of several pages behind a user password, with these permissions for the user password."""
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(scan_pdf(pages))))
    w.encrypt(user_password=PASSWORD, owner_password="owner-" + PASSWORD, algorithm="AES-256", permissions_flag=permissions)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def _clear_cache():
    from app import applink as erp_mod
    erp_mod.clear_cache()


# --- an app's document: read-only for people, the commands are not the app's ---------------------------------------

def test_people_do_not_turn_split_or_merge_an_erp_document(client, erp):  # noqa: F811
    d = app_upload(client, "lieferschein.pdf", scan_pdf(2), ctype="application/pdf", ref="PD-P").json()
    erp.allow = {("anna", "purchase_doc:PD-P")}
    login(client, "anna")
    own = upload(client, "eigen.pdf", scan_pdf(2))
    for path, body in ((f"documents/{d['id']}/rotate", {"pages": {"1": 90}}), (f"documents/{d['id']}/split", {"parts": [[1], [2]]}),
                       ("documents/merge", {"ids": [own["id"], d["id"]]}), ("documents/merge", {"ids": [d["id"]], "pages": [{"id": d["id"], "page": 1}]})):
        r = client.post(f"{API}/{path}", json=body)
        assert r.status_code == 409 and r.json()["code"] == "app_owned", (path, r.text)
    assert client.get(f"{API}/documents").json()["total"] == 1  # nothing new was made (only her own one)
    login(client, "bob")  # may not read it: not found, as everywhere
    assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 90}}).status_code == 404
    assert client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1]]}).status_code == 404
    client.cookies.clear()  # the app's service token: not its commands (it sends a new version instead)
    for path, body in ((f"documents/{d['id']}/rotate", {"pages": {"1": 90}}), (f"documents/{d['id']}/split", {"parts": [[1], [2]]}),
                       ("documents/merge", {"ids": [d["id"]], "pages": [{"id": d["id"], "page": 1}]})):
        r = client.post(f"{API}/{path}", json=body, headers=APP_H)
        assert r.status_code == 403 and r.json()["code"] == "app_scope", (path, r.text)
    assert client.get(f"{API}/documents/{d['id']}", headers=APP_H).json()["rotation"] == {}


def test_hints_never_cross_owners_and_name_only_readable_erp_documents(client, erp):  # noqa: F811
    a = app_upload(client, "a.txt", f"{TEXT} Projekt Alpha".encode(), ref="PD-A").json()
    b = app_upload(client, "b.txt", f"{TEXT} Projekt Beta".encode(), ref="PD-B").json()
    assert [x["id"] for x in client.get(f"{API}/documents/{a['id']}", headers=APP_H).json()["duplicates"]] == [b["id"]]  # the app sees both
    login(client, "anna")
    own = upload(client, "brief.txt", f"{TEXT} Projekt Alpha".encode(), ctype="text/plain")
    assert own["duplicates"] == []  # Docs' own document never looks like an app's
    erp.allow = {("anna", "purchase_doc:PD-A")}
    _clear_cache()
    x = client.get(f"{API}/documents/{a['id']}").json()
    assert x["duplicates"] == []  # the one it looks like is not hers to read: not named
    lst = client.get(f"{API}/documents", params={"owner_app": "erp", "duplicates": True}).json()
    assert lst == {"total": 0, "items": []}  # nor counted by the filter
    assert client.get(f"{API}/documents", params={"duplicates": True}).json()["total"] == 0
    erp.allow = {("anna", "purchase_doc:PD-A"), ("anna", "purchase_doc:PD-B")}
    _clear_cache()
    assert [x["id"] for x in client.get(f"{API}/documents/{a['id']}").json()["duplicates"]] == [b["id"]]
    lst = client.get(f"{API}/documents", params={"owner_app": "erp", "duplicates": True}).json()
    assert lst["total"] == 2 and {i["id"] for i in lst["items"]} == {a["id"], b["id"]}
    r = client.post(f"{API}/documents/{a['id']}/not-duplicate", json={"other_id": b["id"]})
    assert r.status_code == 409 and r.json()["code"] == "app_owned"  # a change: the app's business


def test_derived_file_names_its_source_only_to_whoever_may_read_it(client, people):
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["anna"], "access": "read"})
    src = upload(client, "stapel.pdf", scan_pdf(3))  # in my own space: anna may not read it
    out = client.post(f"{API}/documents/{src['id']}/split", json={"parts": [[1], [2, 3]]}).json()
    part = out["documents"][0]["id"]
    assert client.post(f"{API}/documents/{part}/move", json={"space_id": firm["id"]}).status_code == 200
    mine = next(f for f in client.get(f"{API}/documents/{part}").json()["files"] if f["role"] == "main")
    assert mine["derived"]["how"] == "split" and mine["derived"]["from"][0]["document_id"] == src["id"] and "hidden" not in mine["derived"]
    login(client, "anna")
    doc = client.get(f"{API}/documents/{part}")
    assert doc.status_code == 200
    f = next(f for f in doc.json()["files"] if f["role"] == "main")
    assert f["derived"] == {"how": "split", "from": [], "hidden": 1}  # made by Docs – but from what, she may not know
    assert src["id"] not in doc.text and next(x for x in src["files"] if x["role"] == "main")["sha256"] not in doc.text


# --- password-protected PDFs, mails and Office files -----------------------------------------------------------------

def test_locked_pdf_pages_come_from_the_unlocked_copy_when_allowed(client):
    d = upload(client, "lohn.pdf", locked_scan(3))
    for path, body in (("rotate", {"pages": {"1": 90}}), ("split", {"parts": [[1], [2, 3]]})):
        r = client.post(f"{API}/documents/{d['id']}/{path}", json=body)
        assert r.status_code == 422 and r.json()["code"] == "pdf_locked", r.text
    x = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).json()
    copy = next(f for f in x["files"] if f["role"] == "derived")
    assert copy["derived"] == {"how": "unlocked"}
    r = client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 90}})  # turns the copy's pictures
    assert r.status_code == 200 and r.json()["rotation"] == {"1": 90}
    assert any(f["role"] == "derived" for f in r.json()["files"])  # the new preview did not take the copy with it
    assert client.get(f"{API}/documents/{d['id']}/page/1?w=300&r=90").status_code == 200
    assert client.get(f"{API}/documents/{d['id']}/thumbnail?r=90").status_code == 200
    out = client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1], [2, 3]]})
    assert out.status_code == 200, out.text
    part = client.get(f"{API}/documents/{out.json()['documents'][0]['id']}").json()
    origin = next(f for f in part["files"] if f["role"] == "main")["derived"]["from"][0]
    assert origin["document_id"] == d["id"] and origin["unlocked"] is True and origin["file_id"] == copy["id"]
    new = client.get(f"{API}/files/{next(f for f in part['files'] if f['role'] == 'main')['id']}").content
    assert not PdfReader(io.BytesIO(new)).is_encrypted and PdfReader(io.BytesIO(new)).pages[0].get("/Rotate") == 90

    # the PDF's own permissions forbid taking pages out: the copy is for text and pictures only
    d = upload(client, "lohn2.pdf", locked_scan(2, permissions=U.PRINT))
    x = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD}).json()
    assert any(f["role"] == "derived" for f in x["files"])
    r = client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1], [2]]})
    assert r.status_code == 422 and r.json()["code"] == "not_copyable"
    other = upload(client, "brief.pdf", scan_pdf(1, words="Brief"))
    r = client.post(f"{API}/documents/merge", json={"ids": [other["id"], d["id"]]})
    assert r.status_code == 422 and r.json()["code"] == "not_copyable"
    assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 180}}).status_code == 200  # turning is fine


def test_mails_and_office_files_have_no_pages_to_copy(client):
    pdf = upload(client, "brief.pdf", scan_pdf(2))
    mail = upload(client, "rechnung.eml", _eml_plain(), ctype="message/rfc822")
    sheet = upload(client, "kosten.xlsx", xlsx({"Kosten": [["Heizöl", 1200]]}),
                   ctype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    for d, what in ((mail, "A mail"), (sheet, "An Office file")):
        r = client.post(f"{API}/documents/{d['id']}/split", json={"parts": [[1]]})
        assert r.status_code == 422 and r.json()["code"] == "not_copyable" and r.json()["detail"].startswith(what), r.text
        r = client.post(f"{API}/documents/merge", json={"ids": [pdf["id"], d["id"]]})
        assert r.status_code == 422 and r.json()["code"] == "not_copyable"
        r = client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"1": 90}})
        assert r.status_code == 400 and r.json()["code"] == "no_pages"


# --- a new version ------------------------------------------------------------------------------------------------

def test_a_new_version_starts_rotation_and_duplicates_afresh(client):
    a = upload(client, "a.txt", f"{TEXT} Projekt Alpha".encode(), ctype="text/plain")
    b = upload(client, "b.txt", f"{TEXT} Projekt Beta".encode(), ctype="text/plain")
    assert [x["id"] for x in client.get(f"{API}/documents/{a['id']}").json()["duplicates"]] == [b["id"]]
    from app import db
    from app.duplicates import DocSignature
    with db.SessionLocal() as s:
        before = s.query(DocSignature).filter_by(document_id=a["id"]).one().sig
    v = client.post(f"{API}/documents/{a['id']}/versions-base64",
                    json={"filename": "a.pdf", "content_base64": b64(scan_pdf(2)), "content_type": "application/pdf"})
    assert v.status_code == 200, v.text
    doc = client.get(f"{API}/documents/{a['id']}").json()
    assert doc["duplicates"] == [] and client.get(f"{API}/documents/{b['id']}").json()["duplicates"] == []  # both directions
    with db.SessionLocal() as s:
        assert s.query(DocSignature).filter_by(document_id=a["id"]).one().sig != before
    r = client.post(f"{API}/documents/{a['id']}/rotate", json={"pages": {"2": 90}})
    assert r.status_code == 200 and r.json()["rotation"] == {"2": 90}
    client.post(f"{API}/documents/{a['id']}/versions-base64",
                json={"filename": "a2.pdf", "content_base64": b64(scan_pdf(3, words="Neu")), "content_type": "application/pdf"})
    doc = client.get(f"{API}/documents/{a['id']}").json()
    assert doc["rotation"] == {} and doc["rotation_proposed"] == {}  # the turns were of the older version's pages
    with db.SessionLocal() as s:
        from app import models as m
        assert not (s.get(m.Document, a["id"]).page_state or {}).get("rotation")


def test_tesseract_runs_with_one_thread_unless_told_otherwise(monkeypatch):
    from app import reading
    monkeypatch.delenv("DOCS_OCR_THREADS", raising=False)
    assert reading.tess_env()["OMP_THREAD_LIMIT"] == "1"
    monkeypatch.setenv("DOCS_OCR_THREADS", "3")
    assert reading.tess_env()["OMP_THREAD_LIMIT"] == "3"
    monkeypatch.setenv("DOCS_OCR_THREADS", "0")
    monkeypatch.delenv("OMP_THREAD_LIMIT", raising=False)
    assert "OMP_THREAD_LIMIT" not in reading.tess_env()
