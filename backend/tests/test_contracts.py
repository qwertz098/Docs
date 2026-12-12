"""Contracts: documents by number, value history as proposals, balances from statement files, deadlines."""
from datetime import date, timedelta
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload

DATA = Path(__file__).with_name("data")


def test_pension_history_from_statements(client):
    c = client.post(f"{API}/contracts", json={"kind": "pension", "name": "Riester Allianz", "provider": "Allianz", "number": "RV 12-345 678"}).json()
    a = upload(client, "stand2025.pdf", pdf_with_text("Allianz Lebensversicherung\nVertrag RV 12345678\nStandmitteilung Stand: 01.07.2025\nVoraussichtliche monatliche Altersrente 412,50 EUR\nRueckkaufswert 8.910,00 EUR"))
    b = upload(client, "stand2026.pdf", pdf_with_text("Allianz\nVertragsnummer RV-12-345-678\nStand: 01.07.2026\nVoraussichtliche monatliche Altersrente 431,20 EUR"))
    upload(client, "fremd.pdf", pdf_with_text("Andere Versicherung\nVertrag 999\nVoraussichtliche Rente 1,00 EUR"))
    detail = client.get(f"{API}/contracts/{c['id']}").json()
    assert {d["id"] for d in detail["docs"]} == {a["id"], b["id"]}
    props = [v for v in detail["history"] if v["state"] == "proposed"]
    assert sorted((v["at"], v["label"], v["value"]) for v in props) == [
        ("2025-07-01", "Rückkaufswert", 8910.0), ("2025-07-01", "Voraussichtliche Rente", 412.5), ("2026-07-01", "Voraussichtliche Rente", 431.2)]
    for v in props:
        client.post(f"{API}/contract-values/{v['id']}/decide", json={"id": v["id"], "accept": v["label"] != "Rückkaufswert"})
    lst = {x["id"]: x for x in client.get(f"{API}/contracts").json()["items"]}
    assert lst[c["id"]]["latest"]["value"] == 431.2 and lst[c["id"]]["proposals"] == 0
    assert [v["value"] for v in lst[c["id"]]["history"]] == [412.5, 431.2]  # rejected values are gone


def test_account_is_a_contract_with_balance_from_the_file(client):
    acc = client.post(f"{API}/accounts", json={"name": "Girokonto", "iban": "DE89370400440532013000"}).json()
    client.post(f"{API}/accounts/{acc['id']}/import", files={"file": ("auszug.xml", (DATA / "camt053.xml").read_bytes(), "application/xml")})
    items = client.get(f"{API}/contracts").json()["items"]
    giro = next(x for x in items if x["account_id"] == acc["id"])
    assert giro["kind"] == "account" and giro["latest"]["value"] == 2380.16 and giro["latest"]["state"] == "confirmed"
    assert giro["documents"] >= 1  # the statement file


def test_deadlines_reach_calendar_and_reminders(client, monkeypatch):
    from app import contracts, db, notify
    got = []
    monkeypatch.setitem(notify.SENDERS, "webhook", lambda ch, note: got.append(note))
    client.post(f"{API}/notify/channels", json={"kind": "webhook", "config": {"url": "https://hook.example/x"}})
    client.post(f"{API}/account/language", json={"lang": "de"})
    soon = (date.today() + timedelta(days=20)).isoformat()
    client.post(f"{API}/contracts", json={"kind": "insurance", "name": "KFZ HDI", "notice_until": soon})
    with db.SessionLocal() as session:
        assert contracts.daily(session) == 1
        assert contracts.daily(session) == 0
    assert "Kündigungsfrist" in got[0].subject
    path = client.get(f"{API}/notify/channels").json()["calendar_url"].split("/calendar/")[1]
    assert "Kündigungsfrist: KFZ HDI" in client.get(f"/calendar/{path}").text
