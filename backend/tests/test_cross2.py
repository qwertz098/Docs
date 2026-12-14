"""Where the features of the second round meet: device tokens and the new routes (replies, Microsoft 365, OCR
languages, reminders), reminders "To" a group on a letter in the shared inbox, Outlook mail under the same mail-in
rules as IMAP, and names the server gives in the person's own language."""
from datetime import date, datetime
from email.message import EmailMessage

from conftest import pdf_with_text
from test_core import API
from test_devices import bearer, connect
from test_groups import login
from test_m365_mail import _box, _sign_in_and_choose, outlook  # noqa: F401  (fixture)
from test_mail_markers import LETTER, _setup
from test_reply import _channels, _letter
from test_shared_inbox import FAMILY, _inbox, _scan, _scanner


def test_a_device_token_reaches_no_reply_m365_ocr_reminder_or_admin_route(client, people):
    login(client, "anna")
    doc = _letter(client)
    own = next(s for s in client.get(f"{API}/me").json()["spaces"] if s["access"] == "owner")["id"]
    token, _ = connect(client, "anna")
    client.cookies.clear()
    h = bearer(token)
    draft = {"language": "de", "sender": ["A"], "recipient": ["B"], "place_date": "x", "subject": "s", "references": "",
             "salutation": "Hallo", "body": "Text", "closing": "Gruß", "signature": "A"}
    calls = [("post", f"{API}/documents/{doc['id']}/reply/prepare", {}), ("post", f"{API}/documents/{doc['id']}/reply/draft", {}),
             ("post", f"{API}/documents/{doc['id']}/reply", {"draft": draft}), ("get", f"{API}/documents/{doc['id']}/links", None),
             ("get", f"{API}/spaces/{own}/letterhead", None), ("post", f"{API}/spaces/{own}/letterhead", {"name": "X"}),
             ("get", f"{API}/mailboxes", None), ("post", f"{API}/mailboxes/m365", {"name": "O", "client_id": "x"}),
             ("get", f"{API}/sources", None), ("get", f"{API}/ocr/languages", None), ("post", f"{API}/ocr/languages", {"langs": ["fra"]}),
             ("get", f"{API}/reminders", None), ("post", f"{API}/reminders", {"document_id": doc["id"], "day": date.today().isoformat()}),
             ("get", f"{API}/reminders/targets", None), ("post", f"{API}/account/language", {"lang": "de"}),
             ("get", f"{API}/users", None), ("get", f"{API}/groups", None), ("get", f"{API}/ai", None), ("get", f"{API}/audit", None)]
    for method, path, body in calls:
        r = getattr(client, method)(path, headers=h) if body is None else client.post(path, headers=h, json=body)
        assert r.status_code == 403 and r.json()["code"] == "device_scope", (path, r.status_code, r.text)
    # still good for its own route
    assert client.post(f"{API}/device/upload", headers=h, files={"files": ("a.txt", b"vom Desktop", "text/plain")}).json()["added"]


def test_reminder_to_a_group_on_a_letter_in_the_shared_inbox(client, people, monkeypatch, tmp_path):
    """Recipients are worked out when the reminder is sent, by who may read the letter then: while it waits in the
    shared inbox (visible to administrators only) a group's members hear nothing; once it is handed to the group's
    entity, they do; with the inbox open to all members, they hear about it there too."""
    from app import db, reminders
    got = _channels(client, people, monkeypatch)
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    team = client.post(f"{API}/groups", json={"name": "Team"}).json()
    client.post(f"{API}/groups/{team['id']}/members", json={"user_id": people["bob"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": team["id"], "access": "read"})
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "f.txt", FAMILY.format(n=1))
    (doc,) = _inbox(client)
    today = date.today().isoformat()
    to = {"document_id": doc["id"], "day": today, "hour": 0, "message": "Bitte zuordnen", "to": [{"type": "group", "id": team["id"]}]}
    assert client.post(f"{API}/reminders", json=to).status_code == 200
    # bob may not address a group reminder on a letter he cannot see
    login(client, "bob")
    assert client.post(f"{API}/reminders", json=to).status_code == 404
    midnight = datetime.combine(date.today(), datetime.min.time())
    with db.SessionLocal() as s:
        assert reminders.due(s, midnight) == 1
    assert got == []  # the letter waits for an administrator: bob may not read it yet
    # the inbox open to all members: bob is told
    login(client, "me")
    client.post(f"{API}/scan-settings", json={"inbox_visibility": "all", "personal_folders": False})
    assert client.post(f"{API}/reminders", json=to).status_code == 200
    with db.SessionLocal() as s:
        assert reminders.due(s, midnight) == 1
    assert [u for u, _ in got] == [people["bob"]]
    # back to administrators only, the letter handed to the firm: bob reads it through the group
    client.post(f"{API}/scan-settings", json={"inbox_visibility": "admins", "personal_folders": False})
    assert client.post(f"{API}/shared-inbox/{doc['id']}/assign", json={"space_id": firm["id"]}).status_code == 200
    assert client.post(f"{API}/reminders", json=to).status_code == 200
    with db.SessionLocal() as s:
        assert reminders.due(s, midnight) == 1
    assert [u for u, _ in got] == [people["bob"]] * 2
    # carol, outside the group and the firm, never hears about it
    assert people["carol"] not in {u for u, _ in got}


def _mail(sender: str, to: str, subject: str, attachment: str, n: int) -> bytes:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"], msg["Message-ID"] = sender, to, subject, f"<x{n}@example.org>"
    msg.set_content("Siehe Anhang.")
    msg.add_attachment(pdf_with_text(attachment), maintype="application", subtype="pdf", filename=f"rechnung{n}.pdf")
    return msg.as_bytes()


def test_outlook_mail_follows_the_same_marker_and_sender_rules_as_imap(client, monkeypatch, people, outlook):  # noqa: F811
    """The counterpart of test_mail_markers.test_markers_in_a_plain_imap_mailbox and the shared-inbox address, for a
    mailbox read over Microsoft Graph: both go through mail.take_message."""
    _setup(client, monkeypatch, people)
    outlook.add("inbox", _mail("anna@example.org", "docs@contoso.com", "Fwd: Strom @anna #steuer", "Strom 1", 1))
    outlook.add("inbox", _mail("bob@example.org", "docs@contoso.com", "Fwd: Bobs @anna", "Strom 2", 2))
    outlook.add("inbox", _mail("rechnung@stadtwerke.de", "eingang@docs.example.com", "Ihre Rechnung", LETTER, 3))
    outlook.add("inbox", _mail("fremd@example.net", "docs@contoso.com", "Werbung @anna", "Angebot", 4))
    login(client, "me")
    box = _sign_in_and_choose(client, _box(client, store_mail=False))
    r = client.post(f"{API}/mailboxes/{box['id']}/fetch").json()
    assert r["new"] == 4 and r["failed"] == 0, r
    mine = client.get(f"{API}/documents").json()["items"]
    # bob's @anna and the stranger's stay with the mailbox's owner, each with a note; nothing reaches anna that way
    notes = {d["title"]: client.get(f"{API}/documents/{d['id']}").json()["note"] for d in mine}
    assert set(notes) == {"rechnung2", "rechnung4"}  # the stranger's @anna is not even read as a marker
    assert "Not assigned to @anna" in notes["rechnung2"] and "@anna" not in notes["rechnung4"]
    login(client, "anna")
    docs = client.get(f"{API}/documents").json()["items"]
    # her own forward with markers, and the letter to the shared-inbox address that names her
    assert len(docs) == 2
    tagged = [d for d in docs if [t["name"] for t in d["tags"]] == ["Steuer"]]
    assert len(tagged) == 1
    login(client, "bob")
    assert client.get(f"{API}/documents").json()["items"] == []


def test_names_docs_gives_shared_and_dropped_files_are_in_the_persons_language(client, people, monkeypatch):
    """A note from shared text without a usable name, and a file without a name (the fallback the upload path uses),
    are named in the language of the person they belong to – not English, not German for everyone."""
    from fastapi.testclient import TestClient
    from app import api, api_intake, intake_server
    login(client, "bob")
    assert client.post(f"{API}/account/language", json={"lang": "de"}).status_code == 200
    r = client.post("/share", data={"text": "///"}, follow_redirects=False)
    assert r.headers["location"] == "/?stored=1"
    (note,) = client.get(f"{API}/documents").json()["items"]
    assert note["title"] == "Notiz"
    fallbacks: list[str] = []
    real = api.store_files

    def store(*a, fallback="document", **kw):
        fallbacks.append(fallback)
        return real(*a, fallback=fallback, **kw)
    monkeypatch.setattr(api, "store_files", store)
    monkeypatch.setattr(api_intake, "store_files", store)
    client.post("/share", files={"files": ("a.pdf", pdf_with_text("geteilt"), "application/pdf")}, follow_redirects=False)
    # the intake port: the language of the person whose link it is, not the sender's browser
    monkeypatch.setenv("DOCS_INBOX_TOKEN", "secret")
    code = client.get(f"{API}/intake-link").json()["code"]

    class Docs:
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(intake_server, "_client", lambda timeout: Docs())
    intake_server._hits.clear()
    r = TestClient(intake_server.app).post(f"/i/{code}", files={"files": ("b.pdf", pdf_with_text("Einwurf"), "application/pdf")},
                                           headers={"Accept-Language": "fr"})
    assert r.status_code == 200 and r.json()["accepted"] == 1, r.text
    # anna never chose a language: the installation's language (DOCS_LANGUAGE)
    monkeypatch.setenv("DOCS_LANGUAGE", "fr")
    login(client, "anna")
    client.post("/share", files={"files": ("c.pdf", pdf_with_text("partagé"), "application/pdf")}, follow_redirects=False)
    assert fallbacks == ["geteilt", "Datei", "partagé"]


def test_a_backup_holds_no_device_token_and_the_round_two_tables(client, people, monkeypatch, tmp_path):
    """Connected desktop apps are never restored as valid (decision „Mit ins backup“: sessions and device tokens are
    not); reminders, reply links and letterheads are in the readable set."""
    import json
    login(client, "anna")
    doc = _letter(client)
    assert client.post(f"{API}/reminders", json={"document_id": doc["id"], "day": date.today().isoformat()}).status_code == 200
    connect(client, "anna")
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    login(client, "me")
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    tables = json.loads((root / "docs.json").read_text())["tables"]
    assert "device" not in tables and not (root / "data" / "device.json").exists()
    assert tables["reminder"] == 1 and "document_link" in tables
    assert "dsk_" not in "".join(p.read_text(errors="ignore") for p in root.rglob("*.json"))


def test_a_database_of_the_baseline_gets_the_round_two_schema(tmp_path):
    """A database at schema version 1 made before sharing, replies, Microsoft 365 and the desktop app: the new tables
    and nullable columns arrive through the migration's additive part, without a numbered step, and data stays."""
    from sqlalchemy import inspect, text
    from conftest import database_url
    from app import db, main  # noqa: F401  (main imports every module: all tables registered)
    eng = db.make_engine(database_url(tmp_path))
    assert db.migrate(eng) == sorted(v for v, _, _ in db.MIGRATIONS)
    new_tables = ("device", "reminder", "document_link", "object_cost", "docs_object")
    new_columns = (("app_user", "lang"), ("mailbox", "kind"), ("mailbox", "m365"), ("source", "m365"))
    with eng.begin() as c:
        for t in new_tables:
            c.execute(text(f'DROP TABLE "{t}"'))
        for t, col in new_columns:
            c.execute(text(f'ALTER TABLE "{t}" DROP COLUMN "{col}"'))
        c.execute(text("INSERT INTO setting (key, value, active) VALUES ('kept', '{\"a\": 1}', :t)"), {"t": True})
    insp = inspect(eng)
    assert not any(insp.has_table(t) for t in new_tables)
    assert db.migrate(eng) == [] and db.schema_version(eng) == max(v for v, _, _ in db.MIGRATIONS)
    insp = inspect(eng)
    assert all(insp.has_table(t) for t in new_tables)
    for t, col in new_columns:
        assert col in {x["name"] for x in insp.get_columns(t)}, (t, col)
    with eng.connect() as c:
        assert c.execute(text("SELECT key FROM setting")).scalar() == "kept"
    eng.dispose()
