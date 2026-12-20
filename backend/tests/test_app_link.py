"""The app link (2026-12-20): the ERP link of 2026-12-13 for every app of the suite. Each app has its own address and
can-read token (environment DOCS_APP_<NAME>_URL / _CAN_READ_TOKEN or Administration › Apps), Docs asks the app that
owns a document and no other, one app being down does not deny another, the environment pins a link, only the new
variable names are read (owner 2026-12-20: „alles alte raus, kein legacy“). Runs on SQLite and, with
DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import json

import pytest

from test_erp_link import API, APP_H, DOCS_TO_ERP, ERP_TOKEN, FakeErp, app_upload, erp  # noqa: F401  (fixture)
from test_groups import login

CLUB_TOKEN = "club-env-service-token-0123456789"
CLUB_H = {"Authorization": f"Bearer {CLUB_TOKEN}"}
DOCS_TO_CLUB = "docs-to-club-token-0123456789abcdef"


@pytest.fixture(autouse=True)
def admin_form(monkeypatch):
    """Most tests here set links as an administrator: the form is switched on (DOCS_APP_LINKS_ADMIN=1); the tests of
    the default (off, the app registers itself) switch it off again."""
    monkeypatch.setenv("DOCS_APP_LINKS_ADMIN", "1")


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
            stored = s.get(m.Setting, applink.SETTING + "vereinsheim").value
        assert DOCS_TO_CLUB not in json.dumps(stored) and stored["url"] == fake.url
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
    ({"app": "club", "url": "http://x:abc", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x:99999", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://bücher.example", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x\t:1", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x y:1", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x:1/?", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://x:1#", "token": DOCS_TO_CLUB}, "bad_url"),
    ({"app": "club", "url": "http://[::1", "token": DOCS_TO_CLUB}, "bad_url"),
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


def test_only_the_new_variable_names_are_read(monkeypatch):
    """No aliases: DOCS_ERP_URL / DOCS_ERP_TOKEN / DOCS_ERP_BIND_HOURS / DOCS_ERP_CACHE_SECONDS mean nothing, and no
    warning names them."""
    from app import applink, apps, config
    env = {"DOCS_ERP_URL": "http://erp:8000", "DOCS_ERP_TOKEN": "t" * 30, "DOCS_ERP_BIND_HOURS": "2", "DOCS_ERP_CACHE_SECONDS": "10"}
    assert config.legacy_env(dict(env)) == []
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert applink.link("erp") is None and applink.erp_attached() is False
    assert apps.bind_hours() == 24 and applink.ttl() == 60
    monkeypatch.setenv("DOCS_APP_BIND_HOURS", "2")
    monkeypatch.setenv("DOCS_APP_CACHE_SECONDS", "10")
    assert apps.bind_hours() == 2 and applink.ttl() == 10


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
    """An address that is set but unusable asks nobody, yet Docs stays the ERP's file service (no own mailboxes) – it
    is logged at start instead of silently fetching mail."""
    from app import applink
    monkeypatch.setenv("DOCS_APP_ERP_URL", "erp:8000")
    assert applink.endpoint("erp") is None and applink.erp_attached() is True
    assert client.post(f"{API}/mailboxes", json={"name": "x", "host": "h", "folder": "Belege"}).status_code == 409


def test_an_app_with_more_than_ten_letters_tags_its_documents(client, club):  # noqa: F811
    """Who set a tag holds the app's name (up to 20 characters; PostgreSQL refused `vereinsheim` in VARCHAR(10))."""
    c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
    r = client.post(f"{API}/documents/{c['id']}/tags", json={"add": ["Antrag"]}, headers=CLUB_H)
    assert r.status_code == 200, r.text
    assert [(x["name"], x["source"], x["source_app"]) for x in r.json()["tags"]] == [("Antrag", "vereinsheim", True)]
    login(client, "me")
    d = client.post(f"{API}/documents/upload-base64", json={"filename": "x.txt", "content_type": "text/plain",
                                                             "content_base64": "SGFsbG8="}).json()
    got = client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Privat"]}).json()["tags"]
    assert [(x["source"], x["source_app"]) for x in got] == [("user", False)]


def test_unusable_environment_values_ask_nobody_and_never_fail_a_read(client, people, monkeypatch):
    """An address httpx refuses, or a token with a control character, is listed and denies – never a 500."""
    from app import applink
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN}")
    monkeypatch.setenv("DOCS_APP_VEREINSHEIM_URL", "http://club:abc")
    monkeypatch.setenv("DOCS_APP_VEREINSHEIM_CAN_READ_TOKEN", DOCS_TO_CLUB)
    monkeypatch.setenv("DOCS_APP_PLAN_CAN_READ_TOKEN", DOCS_TO_CLUB)  # a token without its URL variable
    monkeypatch.setenv("DOCS_APP_TIME_URL", "http://time:1")
    monkeypatch.setenv("DOCS_APP_TIME_CAN_READ_TOKEN", "docs-to-time-token-01234\x01x")
    links, bad = applink.env_links()
    assert links["vereinsheim"].url == "" and links["time"].token == "" and "plan" not in links
    assert bad == ["DOCS_APP_PLAN_CAN_READ_TOKEN", "DOCS_APP_TIME_CAN_READ_TOKEN", "DOCS_APP_VEREINSHEIM_URL"]
    c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
    login(client, "anna")
    assert client.get(f"{API}/documents/{c['id']}").status_code == 404
    assert client.get(f"{API}/documents", params={"owner_app": "vereinsheim"}).json()["total"] == 0


def test_ask_denies_an_address_httpx_refuses(monkeypatch):
    """Even a link that slipped past url_problem (an older stored value) denies instead of raising."""
    from app import applink
    ln = applink.Link("club", "http://club:abc", DOCS_TO_CLUB, "settings")
    assert applink._ask("club", "anna", [("club", "member", "M-1")], 1.0, ln) is None
    assert applink.probe(ln, "anna") == "unreachable"


def test_a_lone_token_variable_does_not_hide_the_page_link(client, people, monkeypatch):
    from app import applink
    login(client, "me")
    assert client.post(f"{API}/apps/links", json={"app": "erp", "url": "http://erp:1", "token": DOCS_TO_ERP}).status_code == 200
    monkeypatch.setenv("DOCS_APP_ERP_CAN_READ_TOKEN", DOCS_TO_CLUB)
    assert applink.link("erp").source == "settings" and applink.erp_attached() is True
    st = client.get(f"{API}/apps").json()
    assert "DOCS_APP_ERP_CAN_READ_TOKEN" in st["link_problems"] and st["erp_attached"] is True


def test_a_stored_link_under_an_environment_link_can_be_removed(client, people, monkeypatch):
    """The environment wins; the stored link is shown as not used and can be removed (its token leaves the database)."""
    from app import applink, db, models as m
    login(client, "me")
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://club:1", "token": DOCS_TO_CLUB}).status_code == 200
    monkeypatch.setenv("DOCS_APP_CLUB_URL", "http://club-env:1")
    monkeypatch.setenv("DOCS_APP_CLUB_CAN_READ_TOKEN", DOCS_TO_CLUB)
    ln = client.get(f"{API}/apps").json()["links"][0]
    assert ln["source"] == "env" and ln["url"] == "http://club-env:1" and ln["shadowed"] is True
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://x:1", "token": DOCS_TO_CLUB}).status_code == 409
    assert client.post(f"{API}/apps/links/club/remove").status_code == 204
    with db.SessionLocal() as s:
        assert s.get(m.Setting, applink.SETTING + "club") is None
    assert client.get(f"{API}/apps").json()["links"][0]["shadowed"] is False
    assert client.post(f"{API}/apps/links/club/remove").status_code == 409  # only the environment's link is left


def test_a_changed_address_asks_anew_at_once(client, people, monkeypatch):
    """Cached answers belong to the link they came from: a new address or token is asked at once, also in another
    process (no clearing needed)."""
    from app import applink
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN}")
    first, second = FakeErp(token=DOCS_TO_CLUB), FakeErp(token=DOCS_TO_CLUB)
    try:
        c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
        first.allow = {("anna", "member:M-1")}
        login(client, "me")
        assert client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": first.url, "token": DOCS_TO_CLUB}).status_code == 200
        login(client, "anna")
        assert client.get(f"{API}/documents/{c['id']}").status_code == 200
        login(client, "me")
        assert client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": second.url, "token": DOCS_TO_CLUB}).status_code == 200
        login(client, "anna")
        assert client.get(f"{API}/documents/{c['id']}").status_code == 404  # the new app says no; the old yes is not used
        assert len(second.calls) == 1
        assert applink._cache  # answers stay cached, keyed by the link they came from
    finally:
        first.close()
        second.close()


def test_two_links_saved_at_once_are_both_kept(client, people):
    """One setting per app (`app_link:<app>`): two administrators saving the links of two apps, each in a session of
    their own, touch different rows, so the second save cannot overwrite the first one's link (it did when all links
    were one JSON value)."""
    from app import applink, apps, db, models as m
    from app.commands import Context
    with db.SessionLocal() as a, db.SessionLocal() as b:
        apps.set_link(Context(a, "me", "ui"), apps.AppLinkIn(app="club", url="http://club:1", token=DOCS_TO_CLUB))
        a.commit()
        apps.set_link(Context(b, "me", "ui"), apps.AppLinkIn(app="plan", url="http://plan:1", token=DOCS_TO_CLUB))
        b.commit()
    with db.SessionLocal() as s:
        keys = sorted(r.key for r in s.query(m.Setting).filter(m.Setting.key.like(applink.SETTING + "%")))
    assert keys == ["app_link:club", "app_link:plan"] and set(applink.links()) == {"club", "plan"}


def test_link_test_reports_what_the_app_answered(client, people, monkeypatch):
    fake = FakeErp(token=DOCS_TO_CLUB)
    try:
        login(client, "me")
        assert client.post(f"{API}/apps/links", json={"app": "club", "url": fake.url, "token": DOCS_TO_CLUB}).status_code == 200
        assert client.post(f"{API}/apps/links/club/test").json() == {"app": "club", "result": "ok"}
        assert fake.calls[-1]["user"] == "me" and fake.calls[-1]["refs"][0]["app"] == "club"
        fake.mode = "garbage"
        assert client.post(f"{API}/apps/links/club/test").json()["result"] == "shape"
        fake.token = "another-token-0123456789abcdef"
        assert client.post(f"{API}/apps/links/club/test").json()["result"] == "unauthorized"
        assert client.post(f"{API}/apps/links/nothing/test").status_code == 404
    finally:
        fake.close()
    assert client.post(f"{API}/apps/links/club/test").json()["result"] == "unreachable"


def test_a_plain_http_address_outside_the_network_is_marked(client, people):
    login(client, "me")
    assert client.post(f"{API}/apps/links", json={"app": "club", "url": "http://club.example.org", "token": DOCS_TO_CLUB}).status_code == 200
    assert client.post(f"{API}/apps/links", json={"app": "plan", "url": "http://plan:8000", "token": DOCS_TO_CLUB}).status_code == 200
    by = {x["app"]: x for x in client.get(f"{API}/apps").json()["links"]}
    assert by["club"]["plain_external"] is True and by["plan"]["plain_external"] is False


def test_by_default_the_app_registers_its_own_link(client, people, monkeypatch):
    """Owner 2026-12-20 („App meldet sich selbst an“): without DOCS_APP_LINKS_ADMIN=1 no administrator sets a link; the
    app sets its own with its service token – never another app's – and the administrators hear of it."""
    from app import notify
    monkeypatch.delenv("DOCS_APP_LINKS_ADMIN", raising=False)
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN},erp:{ERP_TOKEN}")
    sent = []
    monkeypatch.setattr(notify, "send", lambda session, ids, note, only=None: sent.append((ids, note("de").subject)) or [])
    fake = FakeErp(token=DOCS_TO_CLUB)
    try:
        login(client, "me")
        r = client.post(f"{API}/apps/links", json={"app": "vereinsheim", "url": fake.url, "token": DOCS_TO_CLUB})
        assert r.status_code == 403 and r.json()["code"] == "links_by_app"
        assert client.get(f"{API}/apps").json()["admin_form"] is False
        client.cookies.clear()
        r = client.post(f"{API}/apps/links", json={"url": fake.url, "token": DOCS_TO_CLUB}, headers=CLUB_H)
        assert r.status_code == 200, r.text
        assert r.json()["app"] == "vereinsheim" and r.json()["by"].startswith("app:vereinsheim")
        r = client.post(f"{API}/apps/links", json={"app": "erp", "url": fake.url, "token": DOCS_TO_CLUB}, headers=CLUB_H)
        assert r.status_code == 403 and r.json()["code"] == "app_scope"
        assert sent and "vereinsheim" in sent[-1][1] and sent[-1][0] == [people["me"]]
        c = club_upload(client, "c.txt", b"Mitgliedsantrag").json()
        fake.allow = {("anna", "member:M-1")}
        login(client, "anna")
        assert client.get(f"{API}/documents/{c['id']}").status_code == 200
        login(client, "me")
        assert client.post(f"{API}/apps/links/vereinsheim/remove").status_code == 204  # removing (closing) stays with the admins
    finally:
        fake.close()


def test_a_new_service_token_is_told_to_the_other_administrators(client, people, monkeypatch):
    from app import notify
    sent = []
    monkeypatch.setattr(notify, "send", lambda session, ids, note, only=None: sent.append((ids, note("en").subject)) or [])
    login(client, "me")
    assert client.post(f"{API}/apps/tokens", json={"app": "vereinsheim", "name": "Club"}).status_code == 200
    assert sent == []  # „me“ is the only administrator and made it
    client.post(f"{API}/users", json={"id": people["anna"], "name": "Anna Schmidt", "login": "anna", "is_admin": True})
    assert client.post(f"{API}/apps/tokens", json={"app": "vereinsheim", "name": "Club 2"}).status_code == 200
    assert sent == [([people["anna"]], "Docs: a service token for the app vereinsheim was created")]
