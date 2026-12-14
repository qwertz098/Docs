"""The ERP link (2026-12-13) together with the recognition work of the same day (mails, Office files, password-protected
PDFs): file.inspect reads what an upload reads, document.add_version treats a mail or a locked PDF like an upload, and
an app's document is not unlocked by a person (409 app_owned). Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on
PostgreSQL."""
from datetime import datetime, timezone

from conftest import pdf_with_text
from msgfile import outlook
from test_core import API, upload
from test_erp_link import APP_H, app_upload, b64, erp  # noqa: F401  (fixture)
from test_groups import login
from test_mail_office import _eml_plain, xlsx
from test_pdflock import PASSWORD, locked_pdf

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _inspect(client, name, data, ops, ctype=None):
    r = client.post(f"{API}/files/inspect", headers=APP_H, json={"filename": name, "content_base64": b64(data), "ops": ops,
                                                                   **({"content_type": ctype} if ctype else {})})
    assert r.status_code == 200, r.text
    return r.json()


def test_inspect_reads_mails_office_files_and_says_locked(client, erp):  # noqa: F811
    out = _inspect(client, "mail.eml", _eml_plain(), ["text", "read"], "application/octet-stream")
    assert out["check"]["status"] == "clean" and out["text"]["source"] == "mail" and "84,20 EUR" in out["text"]["text"]
    assert out["text"]["fields"]["mail_from"].startswith("Stadtwerke") and out["text"]["fields"]["mail_subject"].startswith("Ihre Rechnung")
    assert out["read"]["suggestions"]["title"]["value"] == "Ihre Rechnung März – Kundennummer 4711"  # as on upload
    msg = outlook("Angebot 2025-17", "Müller GmbH", "info@mueller.example", body="Angebot über 1.200,00 EUR",
                  sent=datetime(2025, 3, 12, 8, 30, tzinfo=timezone.utc))
    out = _inspect(client, "angebot.msg", msg, ["text"])
    assert out["text"]["fields"]["mail_from"] == "Müller GmbH <info@mueller.example>" and "1.200,00 EUR" in out["text"]["text"]
    out = _inspect(client, "kosten.xlsx", xlsx({"Kosten": [["Heizöl", 1200]]}), ["text"], XLSX)
    assert "Heizöl\t1200" in out["text"]["text"] and "fields" not in out["text"]
    out = _inspect(client, "lohn.pdf", locked_pdf(), ["text", "read"])
    assert out["text"]["locked"] is True and out["text"]["text"] == "" and out["check"]["status"] == "clean"
    assert "locked" not in _inspect(client, "brief.pdf", pdf_with_text("Rechnung 42"), ["text"])["text"]


def test_add_version_handles_locked_pdfs_and_mails_like_an_upload(client, erp):  # noqa: F811
    d = app_upload(client, "lohn.pdf", pdf_with_text("Entgeltabrechnung Februar 2025"), ctype="application/pdf", ref="PD-L").json()
    assert "_locked" not in d["fields"] and client.get(f"{API}/documents/{d['id']}/thumbnail", headers=APP_H).status_code == 200
    v = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "lohn-maerz.pdf", "content_base64": b64(locked_pdf()), "content_type": "application/pdf"})
    assert v.status_code == 200, v.text
    doc = v.json()["document"]
    assert doc["fields"]["_locked"] is True and not doc["text"]  # the new version waits for its password, as on upload
    assert client.get(f"{API}/documents/{d['id']}/thumbnail", headers=APP_H).status_code == 404  # no picture of the old version
    v = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "lohn.eml", "content_base64": b64(_eml_plain()), "content_type": "application/octet-stream"})
    out = v.json()
    assert out["content_type"] == "message/rfc822" and "_locked" not in out["document"]["fields"]
    assert out["document"]["fields"]["mail_subject"].startswith("Ihre Rechnung") and "84,20 EUR" in out["document"]["text"]
    v = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "lohn.txt", "content_base64": b64(b"Nur noch Text"), "content_type": "text/plain"})
    assert not any(k.startswith("mail_") for k in v.json()["document"]["fields"])  # the mail's headers follow the version


def test_a_person_does_not_unlock_an_erp_document(client, erp):  # noqa: F811
    d = app_upload(client, "lohn.pdf", locked_pdf(), ctype="application/pdf", ref="PD-X").json()
    assert d["fields"]["_locked"] is True
    erp.allow = {("anna", "purchase_doc:PD-X")}
    login(client, "anna")  # may read it: unlocking would add a file to it, a change (409 app_owned)
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})
    assert r.status_code == 409 and r.json()["code"] == "app_owned"
    login(client, "bob")  # may not read it: not even its existence
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})
    assert r.status_code == 404
    client.cookies.clear()
    assert client.post(f"{API}/documents/{d['id']}/unlock", headers=APP_H, json={"password": PASSWORD}).status_code == 403  # people only
    login(client, "anna")
    assert client.get(f"{API}/documents/{d['id']}").json()["fields"]["_locked"] is True and \
        len(client.get(f"{API}/documents/{d['id']}").json()["files"]) == 1  # nothing was made


def test_a_new_version_removes_the_unlocked_copy_of_the_old_one(client):
    d = upload(client, "lohn.pdf", locked_pdf())
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})
    assert r.status_code == 200 and "_locked" in r.json()["fields"] and "2.345,67" in r.json()["text"]
    v = client.post(f"{API}/documents/{d['id']}/versions-base64",
                    json={"filename": "lohn-april.pdf", "content_base64": b64(locked_pdf("Entgeltabrechnung April 2025\nNetto 2.400,00 EUR")),
                          "content_type": "application/pdf"}).json()
    doc = v["document"]
    assert [(f["role"], f["version"]) for f in doc["files"]] == [("main", 1), ("main", 2)]  # the copy of version 1 is gone
    assert doc["fields"]["_locked"] is True and not doc["text"]
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD})  # the new version: once again
    assert r.status_code == 200 and "2.400,00" in r.json()["text"]
    copy = next(f for f in r.json()["files"] if f["role"] == "derived")
    assert copy["version"] == 2 and copy["filename"] == "lohn-april (unlocked).pdf"
    v = client.post(f"{API}/documents/{d['id']}/versions-base64",
                    json={"filename": "lohn-mai.pdf", "content_base64": b64(pdf_with_text("Entgeltabrechnung Mai 2025 offen")),
                          "content_type": "application/pdf"}).json()
    assert "_locked" not in v["document"]["fields"] and "Mai 2025" in v["document"]["text"]
    assert client.get(f"{API}/documents/{d['id']}/thumbnail").status_code == 200


def test_remembered_passwords_leave_erp_documents_alone(client, erp):  # noqa: F811
    login(client, "anna")
    own = upload(client, "lohn.pdf", locked_pdf())
    r = client.post(f"{API}/documents/{own['id']}/unlock", json={"password": PASSWORD, "remember": True, "remember_for": "space"})
    assert r.status_code == 200 and r.json()["pdf_password"]["scope"] == "space"
    client.cookies.clear()
    d = app_upload(client, "lohn-erp.pdf", locked_pdf("Entgeltabrechnung ERP"), ctype="application/pdf", ref="PD-Y").json()
    assert d["fields"]["_locked"] is True and len(d["files"]) == 1 and not d["text"]  # never tried: the app's file stays as sent
    v = client.post(f"{API}/documents/{d['id']}/versions-base64", headers=APP_H,
                    json={"filename": "lohn-2.pdf", "content_base64": b64(locked_pdf("Entgeltabrechnung ERP 2")), "content_type": "application/pdf"})
    assert v.status_code == 200 and [f["role"] for f in v.json()["document"]["files"]] == ["main", "main"]
    erp.allow = {("anna", "purchase_doc:PD-Y")}
    login(client, "anna")
    r = client.post(f"{API}/documents/{d['id']}/unlock", json={"password": PASSWORD, "remember": True})
    assert r.status_code == 409 and r.json()["code"] == "app_owned"
    assert client.get(f"{API}/documents/{d['id']}").json()["pdf_password"] is None
