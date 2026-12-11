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

    def fake(method):
        def call(url, **kw):
            path = url.split("/api/v1", 1)[1]
            return client.request(method, "/api/v1" + path, headers=kw.get("headers"), files=kw.get("files"))
        return call
    monkeypatch.setattr(intake_server.httpx, "get", fake("GET"))
    monkeypatch.setattr(intake_server.httpx, "post", fake("POST"))
    ic = TestClient(intake_server.app)
    assert "Einwurf" in ic.get(f"/i/{code}").text
    assert ic.post(f"/i/{code}", files={"files": ("a.pdf", pdf_with_text("Brief A"), "application/pdf")}).json()["accepted"] == 1
    assert ic.get("/i/wrong").status_code == 404
    assert ic.get("/docs").status_code == 404 and ic.get("/api/v1/documents").status_code == 404
