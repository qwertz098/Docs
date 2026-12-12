"""Mail-in addresses with typos, allowed senders, own receiver endpoint, intake links."""
from email.message import EmailMessage

from conftest import pdf_with_text
from test_core import API


def _mail(to: str, sender: str = "kristian@example.org") -> bytes:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, to, "Police"
    msg.set_content("Anbei die Police.")
    msg.add_attachment(pdf_with_text("HDI Versicherung\nPolice KFZ 123"), maintype="application", subtype="pdf", filename="police.pdf")
    return msg.as_bytes()


def test_address_with_typos_and_unknown_words(client):
    for name in ("Versicherung", "Auto"):
        client.post(f"{API}/tags", json={"name": name, "group": "Bereich"})
    client.post(f"{API}/entities", json={"name": "Haushalt"})
    r = client.post(f"{API}/inbox/try", json={"address": "versicherng+auot+haushalt+xyzzy+me@docs.example.com"}).json()
    assert r["user"] == "me" and r["space"] == "Haushalt"
    assert set(r["tags"]) == {"Versicherung", "Auto"} and r["unknown"] == ["xyzzy"] and r["corrected"]["versicherng"] == "Versicherung"


def test_receive_checks_sender_and_routes(client, monkeypatch):
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    client.post(f"{API}/tags", json={"name": "Versicherung"})
    me = client.get(f"{API}/me").json()
    client.post(f"{API}/inbox", json={"domain": "docs.example.com", "senders": {me["id"]: ["kristian@example.org"]}})
    h = {"X-Docs-Intake-Token": "secret", "X-Envelope-To": "versicherng+neuwort@docs.example.com", "Content-Type": "message/rfc822"}
    assert client.post(f"{API}/inbox/receive", content=_mail("x@docs.example.com", "spam@evil.test"), headers={**h, "X-Envelope-From": "spam@evil.test"}).status_code == 403
    assert client.post(f"{API}/inbox/receive", content=_mail("x@docs.example.com"), headers={**h, "X-Docs-Intake-Token": "wrong"}).status_code == 401
    r = client.post(f"{API}/inbox/receive", content=_mail("x@docs.example.com"), headers={**h, "X-Envelope-From": "kristian@example.org"})
    assert r.status_code == 200, r.text
    d = client.get(f"{API}/documents/{r.json()['documents'][0]}").json()
    assert d["status"] == "inbox" and "Versicherung" in {t["name"] for t in d["tags"]}
    assert "neuwort" not in {t["name"] for t in client.get(f"{API}/tags").json()["items"]}  # unknown words are never created
    assert any(s.get("name") == "neuwort" and not s.get("existing") for s in d["suggestions"]["tags"])


def test_intake_link(client, monkeypatch):
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    monkeypatch.setenv("DOCS_INTAKE_URL", "https://in.docs.example.com")
    link = client.get(f"{API}/intake-link").json()
    assert link["link"].startswith("https://in.docs.example.com/i/")
    code = link["code"]
    h = {"X-Docs-Intake-Token": "secret"}
    assert client.get(f"{API}/intake/{code}", headers=h).json()["name"]
    assert client.get(f"{API}/intake/nope", headers=h).status_code == 404
    r = client.post(f"{API}/intake/{code}", headers=h, files={"files": ("foto.pdf", pdf_with_text("Quittung"), "application/pdf")}).json()
    assert r["accepted"] == 1
    new = client.post(f"{API}/intake-link").json()["code"]
    assert new != code and client.get(f"{API}/intake/{code}", headers=h).status_code == 404


def test_intake_server_forwards(client, monkeypatch):
    """The intake app holds no data: it only forwards to Docs."""
    from fastapi.testclient import TestClient
    from app import intake_server
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    code = client.get(f"{API}/intake-link").json()["code"]

    class Docs:  # the internal listener, here the test app itself
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Docs())
    ic = TestClient(intake_server.app)
    assert "Einwurf" in ic.get(f"/i/{code}", headers={"Accept-Language": "de-DE,de;q=0.9,en;q=0.5"}).text
    assert "Send to Docs" in ic.get(f"/i/{code}", headers={"Accept-Language": "en"}).text
    assert ic.post(f"/i/{code}", files={"files": ("a.pdf", pdf_with_text("Brief A"), "application/pdf")}).json()["accepted"] == 1
    assert ic.get("/i/wrong").status_code == 404
    assert ic.get("/docs").status_code == 404 and ic.get("/api/v1/documents").status_code == 404


def test_unknown_person_goes_by_sender_or_is_refused(client, monkeypatch):
    """A mistyped or unknown person never lands with someone else: the sender decides, otherwise the mail is refused."""
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    me = client.get(f"{API}/me").json()
    anna = client.post(f"{API}/users", json={"name": "Anna", "login": "anna"}).json()
    client.post(f"{API}/inbox", json={"domain": "docs.example.com", "senders": {me["id"]: ["kristian@example.org"], anna["id"]: ["anna@example.org"]}})
    h = {"X-Docs-Intake-Token": "secret", "Content-Type": "message/rfc822"}
    # unknown name, sender belongs to Anna only: Anna gets it
    r = client.post(f"{API}/inbox/receive", content=_mail("x@docs.example.com", "anna@example.org"),
                    headers={**h, "X-Envelope-To": "unbekannterusername@docs.example.com", "X-Envelope-From": "anna@example.org"})
    assert r.status_code == 200, r.text
    # unknown name, sender of nobody: refused (not with the administrator)
    r = client.post(f"{API}/inbox/receive", content=_mail("x@docs.example.com", "fremd@example.net"),
                    headers={**h, "X-Envelope-To": "unbekannterusername@docs.example.com", "X-Envelope-From": "fremd@example.net"})
    assert r.status_code == 403
    assert client.post(f"{API}/inbox/try", json={"address": "unbekannterusername@docs.example.com"}).json()["user"] is None
    # a small typo in a name still finds the person
    assert client.post(f"{API}/inbox/try", json={"address": "auto+annna@docs.example.com"}).json()["user"] == "anna"


def test_initial_admin_password_from_env(tmp_path, monkeypatch):
    from app import auth, db
    from app.config import settings
    monkeypatch.setattr(settings, "auth", "local")
    db.init(f"sqlite:///{tmp_path / 'a.sqlite3'}")
    with db.SessionLocal() as s:
        import pytest
        monkeypatch.delenv("DOCS_ADMIN_PASSWORD", raising=False)
        with pytest.raises(SystemExit):
            auth.seed(s)
        s.rollback()
        monkeypatch.setenv("DOCS_ADMIN_LOGIN", "kristian")
        monkeypatch.setenv("DOCS_ADMIN_PASSWORD", "erstes-passwort-1")
        auth.seed(s)
        u = auth.login(s, auth.LoginIn(login="kristian", password="erstes-passwort-1"))
        assert u.is_admin
        u.password_hash = auth.hash_password("in-docs-geaendert-2")
        s.commit()
        auth.seed(s)  # the env password never overwrites a password set in Docs
        assert auth.login(s, auth.LoginIn(login="kristian", password="in-docs-geaendert-2"))
