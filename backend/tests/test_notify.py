"""Reminder channels: Web Push encryption, calendar feed, chat channels with minimal content, schedule digest."""
import base64
from datetime import date, datetime, time, timedelta

from conftest import pdf_with_text
from test_core import API, upload


def test_push_payload_decrypts_with_browser_keys():
    """Round trip against RFC 8291: decrypt as the browser would."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from app import notify
    ua = ec.generate_private_key(ec.SECP256R1())
    ua_pub = ua.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    auth = b"0123456789abcdef"
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()  # noqa: E731
    body = notify.encrypt(b'{"title":"Docs"}', b64(ua_pub), b64(auth))
    salt, idlen = body[:16], body[20]
    as_pub, cipher = body[21:21 + idlen], body[21 + idlen:]
    shared = ua.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_pub))
    ikm = HKDF(hashes.SHA256(), 32, auth, b"WebPush: info\x00" + ua_pub + as_pub).derive(shared)
    cek = HKDF(hashes.SHA256(), 16, salt, b"Content-Encoding: aes128gcm\x00").derive(ikm)
    nonce = HKDF(hashes.SHA256(), 12, salt, b"Content-Encoding: nonce\x00").derive(ikm)
    assert AESGCM(cek).decrypt(nonce, cipher, None) == b'{"title":"Docs"}\x02'


def _invoice(client, days=2, title="SW-1"):
    due = (date.today() + timedelta(days=days)).strftime("%d.%m.%Y")
    d = upload(client, f"{title}.pdf", pdf_with_text(f"Stadtwerke GmbH\nRechnung Nr. {title}\nGesamtbetrag 88,20 EUR\nzahlbar bis {due}"))
    return client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": []}).json()


def test_calendar_feed_lists_open_due_dates(client):
    d = _invoice(client)
    ch = client.get(f"{API}/notify/channels").json()
    path = ch["calendar_url"].split("://", 1)[1].split("/", 1)[1]
    ics = client.get("/" + path).text
    assert "BEGIN:VCALENDAR" in ics and f"UID:{d['id']}@docs" in ics and "TRIGGER:-P3D" in ics
    assert f"DTSTART;VALUE=DATE:{date.fromisoformat(d['due_date']):%Y%m%d}" in ics
    assert client.get("/calendar/" + path.split("/")[-1].replace(".ics", "") + "x.ics").status_code == 404


def test_chat_channel_sends_minimal_text_and_buttons(client, monkeypatch):
    from app import db, notify, workflows
    sent = []

    class R:
        status_code = 200

        def raise_for_status(self):
            return None

    monkeypatch.setattr(notify.httpx, "post", lambda url, **kw: sent.append((url, kw)) or R())
    monkeypatch.setenv("DOCS_TELEGRAM_TOKEN", "123:abc")
    monkeypatch.setenv("DOCS_PUBLIC_URL", "https://docs.example")
    assert client.post(f"{API}/account/language", json={"lang": "de"}).json()["lang"] == "de"  # texts in the person's language
    r = client.post(f"{API}/notify/channels", json={"kind": "telegram", "config": {"chat_id": "42"}})
    assert r.status_code == 200 and r.json()["minimal"] and r.json()["external"]
    assert client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": "ftp://x"}}).status_code == 400
    _invoice(client)
    with db.SessionLocal() as session:
        assert workflows.daily(session, datetime.combine(date.today(), time(9))) == 1
    url, kw = sent[0]
    assert "api.telegram.org" in url and kw["json"]["chat_id"] == "42"
    assert "Stadtwerke" not in kw["json"]["text"] and "88" not in kw["json"]["text"]  # minimal: no title, no amount
    assert kw["json"]["reply_markup"]["inline_keyboard"][0][0]["text"] == "Bezahlt"
    # full content when the person switches minimal off
    cid = client.get(f"{API}/notify/channels").json()["items"][0]["id"]
    client.post(f"{API}/notify/channels", json={"id": cid, "kind": "telegram", "config": {}, "minimal": False})
    assert client.post(f"{API}/notify/channels/{cid}/test").json()["notes"] == ["ok"]
    assert "So sehen" in sent[-1][1]["json"]["text"]


def test_schedule_reminds_about_unprocessed_documents(client, monkeypatch):
    from app import db, notify, workflows
    got = []
    monkeypatch.setitem(notify.SENDERS, "webhook", lambda ch, note: got.append(note))
    client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": "https://hook.example/x"}})
    upload(client, "a.pdf", pdf_with_text("Brief eins"))
    upload(client, "b.pdf", pdf_with_text("Brief zwei"))
    wf = next(w for w in client.get(f"{API}/workflows").json()["items"] if w["name"] == "Unbearbeitete Dokumente")
    assert not wf["enabled"]
    wf.update(enabled=True, trigger={"type": "schedule", "every": "daily", "hour": 7})
    assert client.post(f"{API}/workflows", json=wf).status_code == 200
    with db.SessionLocal() as session:
        assert workflows.daily(session, datetime.combine(date.today(), time(6))) == 0
        assert workflows.daily(session, datetime.combine(date.today(), time(7, 30))) == 1
        assert workflows.daily(session, datetime.combine(date.today(), time(8))) == 0  # once per slot
    assert got[0].count == 2 and got[0].url.endswith("/stack")
    wf["trigger"] = {"type": "schedule", "every": "hourly"}
    assert client.post(f"{API}/workflows", json=wf).status_code == 400
    weekly = {"type": "schedule", "every": "weekly", "weekday": 3, "hour": 8}
    assert workflows._due_schedule(weekly, datetime(2026, 12, 9, 9)) and not workflows._due_schedule(weekly, datetime(2026, 12, 10, 9))
