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
