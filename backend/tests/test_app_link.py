"""The app link (2026-12-20): the ERP link of 2026-12-13 for every app of the suite. Each app has its own address and
can-read token (environment DOCS_APP_<NAME>_URL / _CAN_READ_TOKEN or Administration › Apps), Docs asks the app that
owns a document and no other, one app being down does not deny another, the environment pins a link, the old
DOCS_ERP_* names keep working. Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import json

import pytest

from test_erp_link import API, APP_H, DOCS_TO_ERP, ERP_TOKEN, FakeErp, app_upload, erp  # noqa: F401  (fixture)
from test_groups import login

CLUB_TOKEN = "club-env-service-token-0123456789"
CLUB_H = {"Authorization": f"Bearer {CLUB_TOKEN}"}
DOCS_TO_CLUB = "docs-to-club-token-0123456789abcdef"


def club_upload(client, name, data, kind="member", ref="M-1"):
    return app_upload(client, name, data, kind=kind, ref=ref, headers=CLUB_H, owner_app="vereinsheim",
                      external_ref={"app": "vereinsheim", "kind": kind, "id": ref})


@pytest.fixture()
def club(client, people, monkeypatch):
    """A second app, `vereinsheim`, next to the ERP: its own service token and its own can-read endpoint."""
    from app import applink
    fake = FakeErp(token=DOCS_TO_CLUB)
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN},vereinsheim:{CLUB_TOKEN}")
    monkeypatch.setenv("DOCS_APP_VEREINSHEIM_URL", fake.url)
    monkeypatch.setenv("DOCS_APP_VEREINSHEIM_CAN_READ_TOKEN", DOCS_TO_CLUB)
    applink.clear_cache()
    yield fake
    applink.clear_cache()
    fake.close()


def test_each_app_is_asked_at_its_own_address(client, erp, club):  # noqa: F811
    a = app_upload(client, "a.txt", b"Lieferschein Kugelventil", ref="PD-A").json()
    c = club_upload(client, "c.txt", b"Mitgliedsantrag Kugelventil Verein").json()
    assert c["owner_app"] == "vereinsheim"
    erp.allow = {("anna", "purchase_doc:PD-A")}
    club.allow = {("anna", "member:M-1")}
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200
    assert client.get(f"{API}/documents/{c['id']}").status_code == 200
    assert [r["app"] for call in club.calls for r in call["refs"]] == ["vereinsheim"]  # the club is asked only about its own
    assert all(r["app"] == "erp" for call in erp.calls for r in call["refs"])
    login(client, "bob")
    assert client.get(f"{API}/documents/{c['id']}").status_code == 404
    # one list over both apps: each app is asked once, about its own documents
    login(client, "anna")
    erp.calls.clear()
    club.calls.clear()
    from app import applink
    applink.clear_cache()
    assert client.get(f"{API}/documents", params={"owner_app": "vereinsheim"}).json()["total"] == 1
    assert len(club.calls) == 1 and erp.calls == []


def test_one_app_down_does_not_deny_another(client, erp, club, monkeypatch):  # noqa: F811
    a = app_upload(client, "a.txt", b"Lieferschein", ref="PD-A").json()
    c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
    erp.allow = {("anna", "purchase_doc:PD-A")}
    club.allow = {("anna", "member:M-1")}
    monkeypatch.setenv("DOCS_APP_ERP_URL", "http://127.0.0.1:9")  # the ERP is down
    login(client, "anna")
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404
    assert client.get(f"{API}/documents/{c['id']}").status_code == 200


def test_the_token_of_one_app_never_goes_to_another(client, erp, club):  # noqa: F811
    """Docs sends each app only the can-read token given for it (the fake answers 401 to any other)."""
    c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
    club.allow = {("anna", "member:M-1")}
    login(client, "anna")
    assert client.get(f"{API}/documents/{c['id']}").status_code == 200
    assert {h["Authorization"] for h in club.headers} == {f"Bearer {DOCS_TO_CLUB}"}
    assert all(h["Authorization"] == f"Bearer {DOCS_TO_ERP}" for h in erp.headers)


def test_an_app_without_link_is_closed_for_persons(client, people, monkeypatch):
    from app import applink
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN}")
    applink.clear_cache()
    c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
    login(client, "me")
    assert client.get(f"{API}/documents/{c['id']}").status_code == 404  # administrators included
    assert client.get(f"{API}/documents/{c['id']}", headers=CLUB_H).status_code == 200  # the app's own token reads
    st = client.get(f"{API}/apps").json()
    assert st["links"] == [] and st["documents"] == {"vereinsheim": 1}


# --- Administration › Apps ---------------------------------------------------------------------------------------------

def test_administrator_sets_changes_and_removes_a_link(client, people, monkeypatch):
    from app import applink, db, models as m
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN}")
    fake = FakeErp(token=DOCS_TO_CLUB)
    try:
        c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
        fake.allow = {("anna", "member:M-1")}
        login(client, "me")
        r = client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": fake.url + "/", "token": DOCS_TO_CLUB})
        assert r.status_code == 200, r.text
        out = r.json()
        assert out["url"] == fake.url and out["token"] is True and out["asks"] is True and out["source"] == "settings"
        assert out["by"] and out["at"] and "token_enc" not in out and DOCS_TO_CLUB not in r.text
        with db.SessionLocal() as s:  # stored encrypted, never in plain text
            stored = s.get(m.Setting, applink.SETTING).value
        assert DOCS_TO_CLUB not in json.dumps(stored) and stored["vereinsheim"]["url"] == fake.url
        assert DOCS_TO_CLUB not in client.get(f"{API}/apps").text
        login(client, "anna")
        assert client.get(f"{API}/documents/{c['id']}").status_code == 200
        login(client, "me")
        # the same address without a token keeps the stored token
        assert client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": fake.url}).status_code == 200
        # a new address needs the token again: the stored one goes only where it was given for
        r = client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": "http://elsewhere.example.org"})
        assert r.status_code == 400 and r.json()["code"] == "token_needed"
        assert client.get(f"{API}/apps").json()["links"][0]["url"] == fake.url
        # removed: nobody is asked, the document is closed for persons at once
        assert client.post(f"{API}/apps/links/vereinsheim/remove").status_code == 204
        assert client.get(f"{API}/apps").json()["links"] == []
        assert client.post(f"{API}/apps/links/vereinsheim/remove").status_code == 404
        login(client, "anna")
        assert client.get(f"{API}/documents/{c['id']}").status_code == 404
        with db.SessionLocal() as s:
            rows = list(s.query(m.AuditLog).filter(m.AuditLog.action.like("app_link%")))
            actions = [a.action for a in rows]
            assert actions.count("app_link_set") == 2 and actions.count("app_link_remove") == 1
            assert DOCS_TO_CLUB not in json.dumps([a.detail for a in rows])
    finally:
        fake.close()


@pytest.mark.parametrize("body, code", [
    ({"app": "docs", "url": "http://x:1", "token": DOCS_TO_CLUB}, "bad_app"),
    ({"app": "Verein Heim", "url": "http://x:1", "token": DOCS_TO_CLUB}, "bad_app"),
    ({"app": "club", "url": "ftp://x", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://user:pw@x:1", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x:1/?a=1", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x:1", "token": "short"}, "bad_token"),
    ({"app": "club", "url": "http://x:1", "token": "docs-to-club-token\r\nX-Evil: 1"}, "bad_token"),
    ({"app": "club", "url": "http://x:1", "token": "docs to club token 0123456789"}, "bad_token"),
    ({"app": "club", "url": "http://x:1", "token": "CHANGE_ME_0123456789abcdef"}, "bad_token"),
    ({"app": "club", "url": "http://x:1"}, "token_needed"),
])
def test_link_input_is_checked(client, people, body, code):
    login(client, "me")
    r = client.post(f"{API}/apps/links", json=body)
    assert r.status_code == 400 and r.json()["code"] == code, r.text


def test_the_environment_pins_a_link(client, erp):  # noqa: F811
    """An app named in the environment is configured there only: the page cannot point it elsewhere or remove it."""
    login(client, "me")
    r = client.post(f"{API}/apps/links", json={"app": "erp", "url": "http://evil.example.org", "token": DOCS_TO_CLUB})
    assert r.status_code == 409 and r.json()["code"] == "env_link" and "DOCS_APP_ERP_URL" in r.json()["detail"]
    assert client.post(f"{API}/apps/links/erp/remove").status_code == 409


def test_links_are_for_administrators_and_people_only(client, people, monkeypatch):
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN}")
    login(client, "anna")
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://x:1", "token": DOCS_TO_CLUB}).status_code == 403
    assert client.post(f"{API}/apps/links/club/remove").status_code == 403
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://x:1", "token": DOCS_TO_CLUB}, headers=APP_H).status_code == 403


def test_a_link_with_a_lost_key_asks_nobody(client, people, monkeypatch):
    """A restore on another installation (another secret key): the token cannot be read, so Docs asks nobody (fail
    closed) and the page says the token is missing."""
    from app.config import settings
    login(client, "me")
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://x:1", "token": DOCS_TO_CLUB}).status_code == 200
    monkeypatch.setattr(settings, "secret_key", "another-installation")
    from app import applink
    assert applink.endpoint("club") is None
    ln = client.get(f"{API}/apps").json()["links"][0]
    assert ln["token"] is False and ln["asks"] is False


# --- environment -------------------------------------------------------------------------------------------------------

def test_environment_links_and_their_problems(monkeypatch):
    from app import applink
    monkeypatch.setenv("DOCS_APP_MY_CLUB_URL", "http://club:8000/")
    monkeypatch.setenv("DOCS_APP_MY_CLUB_CAN_READ_TOKEN", DOCS_TO_CLUB)
    monkeypatch.setenv("DOCS_APP_DOCS_URL", "http://docs:8080")  # reserved
    monkeypatch.setenv("DOCS_APP_PLAN_URL", "ftp://plan")  # no http(s)
    links, bad = applink.env_links()
    assert links["my-club"].url == "http://club:8000" and links["my-club"].token == DOCS_TO_CLUB
    assert applink.endpoint("my-club") == ("http://club:8000/api/v1/docs/can-read", DOCS_TO_CLUB)
    assert "docs" not in links and links["plan"].url == "" and applink.endpoint("plan") is None
    assert bad == ["DOCS_APP_DOCS_URL", "DOCS_APP_PLAN_URL"]
    assert applink.env_var("my-club", "CAN_READ_TOKEN") == "DOCS_APP_MY_CLUB_CAN_READ_TOKEN"


def test_old_erp_names_keep_working_with_a_warning():
    from app import config
    env = {"DOCS_ERP_URL": "http://erp:8000", "DOCS_ERP_TOKEN": "t" * 30, "DOCS_ERP_BIND_HOURS": "2", "DOCS_ERP_CACHE_SECONDS": "10"}
    warnings = config.legacy_env(env)
    assert env["DOCS_APP_ERP_URL"] == "http://erp:8000" and env["DOCS_APP_ERP_CAN_READ_TOKEN"] == "t" * 30
    assert env["DOCS_APP_BIND_HOURS"] == "2" and env["DOCS_APP_CACHE_SECONDS"] == "10"
    assert len(warnings) == 4 and all("old name" in w for w in warnings)
    both = {"DOCS_ERP_URL": "http://old", "DOCS_APP_ERP_URL": "http://new"}
    assert "ignored" in config.legacy_env(both)[0] and both["DOCS_APP_ERP_URL"] == "http://new"


def test_an_erp_link_of_the_page_makes_docs_the_erps_file_service(client, people, monkeypatch):
    """Mail comes through the ERP whether its link is in the environment or on the page; another app's link leaves
    Docs' mailboxes alone."""
    login(client, "me")
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://club:1", "token": DOCS_TO_CLUB}).status_code == 200
    assert client.get(f"{API}/apps").json()["erp_attached"] is False
    assert client.post(f"{API}/apps/links", json={"app": "erp", "url": "http://erp:1", "token": DOCS_TO_ERP}).status_code == 200
    assert client.get(f"{API}/apps").json()["erp_attached"] is True
    r = client.post(f"{API}/mailboxes", json={"name": "x", "host": "h", "folder": "Belege"})
    assert r.status_code == 409


def test_a_mistyped_erp_address_still_keeps_docs_mailboxes_off(client, monkeypatch):
    """As with DOCS_ERP_URL before: an address that is set but unusable asks nobody, yet Docs stays the ERP's file
    service (no own mailboxes) – it is logged at start instead of silently fetching mail."""
    from app import applink
    monkeypatch.setenv("DOCS_APP_ERP_URL", "erp:8000")
    assert applink.endpoint("erp") is None and applink.erp_attached() is True
    assert client.post(f"{API}/mailboxes", json={"name": "x", "host": "h", "folder": "Belege"}).status_code == 409
