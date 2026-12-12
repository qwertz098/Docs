"""Sixth review: regressions for its findings (numbers as in the review)."""
import json
from pathlib import Path

from conftest import pdf_with_text
from test_core import API, upload

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("en", "de", "fr", "es", "it", "zh", "ja")


# --- 1: what an agent's token may do, as the texts say -------------------------------------------------------------

def _agent_token(user_login: str | None = None) -> str:
    from app import auth, db
    with db.SessionLocal() as s:
        user = auth.first_admin(s) if user_login is None else s.query(auth.User).filter_by(login=user_login).one()
        token = auth.make_session(s, user.id, kind="agent", seconds=auth.AGENT_SECONDS)
        s.commit()
    return token


def test_1_the_agent_token_runs_writes_and_proposes_only_propose_commands(client):
    client.get(f"{API}/me")  # the first person
    d = upload(client, "brief.pdf", pdf_with_text("Brief"))
    head = {"Authorization": f"Bearer {_agent_token()}"}
    r = client.patch(f"{API}/documents/{d['id']}", json={"title": "Vom Agenten"}, headers=head)
    assert r.status_code == 200 and client.get(f"{API}/documents/{d['id']}").json()["title"] == "Vom Agenten"  # runs directly
    r = client.delete(f"{API}/documents/{d['id']}", headers=head)
    assert r.status_code == 202 and r.json()["status"] == "open"  # a proposal
    assert client.get(f"{API}/documents/{d['id']}").status_code == 200
    r = client.post(f"{API}/proposals/x/decide", json={"accept": True}, headers=head)
    assert r.status_code == 403 and r.json()["code"] == "people_only"


def test_1_the_texts_say_what_the_agent_token_does():
    from app import agent
    doc = " ".join((agent.ask.__doc__ or "").split())
    assert "proposals only" not in doc and "become proposals" in doc and "other write tools run directly" in doc
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    for wrong in ("agent token whose changes are only proposals", "changes only as proposals", "(proposals only)"):
        assert wrong not in readme, wrong
    assert ("a short-lived agent token; either way as an agent: tools of kind `propose` become proposals a person confirms, "
            "other write tools run directly, people-only tools are refused") in readme
    wrong = {"en": "changes are only proposals", "de": "ändert nur per Vorschlag", "fr": "ne modifie que par proposition",
             "es": "solo cambia cosas mediante propuestas", "it": "modifica solo tramite proposte", "zh": "只能以提议的方式做出更改",
             "ja": "変更は提案としてのみ行います"}
    for lang in LANGS:
        for page in ("ai.md", "people.md"):
            text = (ROOT / "frontend/src/help" / lang / page).read_text(encoding="utf-8")
            assert wrong[lang] not in text, (lang, page)
    en = (ROOT / "frontend/src/help/en/ai.md").read_text(encoding="utf-8")
    assert "become proposals a person confirms; other changes – a document's fields, text and tags, objects and their costs – are made directly" in en


# --- 2: a document's currency is an ISO 4217 code --------------------------------------------------------------------

def test_2_document_update_takes_only_iso_currency_codes(client):
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung"))
    url = f"{API}/documents/{d['id']}"
    assert client.patch(url, json={"currency": "chf"}).json()["currency"] == "CHF"  # case is normalised
    assert client.patch(url, json={"currency": " usd "}).json()["currency"] == "USD"
    for bad in ("€", "Euro", "XYZ", "EU", "EURO", "", "ABC"):
        r = client.patch(url, json={"currency": bad})
        assert r.status_code == 400 and r.json()["code"] == "bad_currency", (bad, r.text)
    assert client.get(url).json()["currency"] == "USD"  # unchanged
    assert client.patch(url, json={"clear": ["currency"]}).json()["currency"] is None
    r = client.patch(url, json={"currency": "XYZ"}, headers={"Accept-Language": "de"})
    assert "ISO-4217" in r.json()["detail"]


def test_2_applied_suggestions_carry_a_code_or_no_currency(client):
    from app import db, models as m
    d = upload(client, "rechnung.pdf", pdf_with_text("Rechnung"))
    for written, stored in (("€", "EUR"), ("Fr.", "CHF"), ("gbp", "GBP"), ("Taler", None)):
        with db.SessionLocal() as s:
            doc = s.get(m.Document, d["id"])
            doc.currency = None
            doc.suggestions = {"currency": {"value": written, "source": "llm", "check": "check"}}
            s.commit()
        r = client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": ["currency"]})
        assert r.status_code == 200 and r.json()["currency"] == stored, (written, r.text)


# --- 3: a cost's currency: empty is the object's main currency, unknown is refused ------------------------------------

def _house_with_costs(client, *docs: tuple[str, float, str | None]) -> tuple[dict, list[dict]]:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    house = client.post(f"{API}/objects", json={"name": "Chalet", "kind_id": kind["id"]}).json()
    ids = []
    for i, (text, amount, currency) in enumerate(docs):
        d = upload(client, f"c{i}.pdf", pdf_with_text(f"{text} {i}"))
        body: dict = {"amount": amount, "doc_date": "2026-03-01"}
        if currency:
            body["currency"] = currency
        assert client.patch(f"{API}/documents/{d['id']}", json=body).status_code == 200
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Chalet"]})
        ids.append(d["id"])
    got = client.get(f"{API}/objects/{house['id']}").json()
    return house, [next(c for c in got["costs"] if c["document_id"] == i) for i in ids]


def test_3_cost_currency_empty_is_the_main_currency_and_unknown_is_refused(client):
    house, (a, b, c) = _house_with_costs(client, ("Strom", 100, "CHF"), ("Wasser", 50, "CHF"), ("Heizung", 70, None))
    for cost in (a, b):
        assert client.post(f"{API}/object-costs/{cost['id']}", json={"category": "electricity", "state": "confirmed"}).status_code == 200
    r = client.post(f"{API}/object-costs/{c['id']}", json={"currency": ""})
    assert r.status_code == 200 and r.json()["currency"] == "CHF"  # the object's main currency, not EUR
    for bad in ("XYZ", "Fr.", "euro"):
        r = client.post(f"{API}/object-costs/{c['id']}", json={"currency": bad})
        assert r.status_code == 400 and r.json()["code"] == "bad_currency", (bad, r.text)
    assert client.post(f"{API}/object-costs/{c['id']}", json={"currency": "gbp"}).json()["currency"] == "GBP"


def test_3_cost_currency_empty_without_a_main_currency_is_eur(client):
    house, (a,) = _house_with_costs(client, ("Strom", 100, None))
    r = client.post(f"{API}/object-costs/{a['id']}", json={"currency": ""})
    assert r.status_code == 200 and r.json()["currency"] == "EUR"
