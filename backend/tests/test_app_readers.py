"""Reading an app's documents through a group (owner's decision of 2026-12-22: „Bestimmte rechte in Docs sollten dort
natürlich auch den Zugriff ermöglichen, zumindest lesend“): only when the app lets groups read (app.readers_set, its
service token), only through a group an administrator gave read access, never to change anything, never the trash. The
ERP lets nobody: everything there stays as it was. Runs on SQLite and PostgreSQL."""
import pytest

from test_app_link import CLUB_H, CLUB_TOKEN, club_upload
from test_erp_link import API, APP_H, app_upload, erp  # noqa: F401  (fixture)
from test_groups import login


@pytest.fixture()
def club(client, people, monkeypatch):
    """Vereinsheim without a link: Docs has nobody to ask."""
    from app import applink
    monkeypatch.setenv("DOCS_APP_TOKENS", f"vereinsheim:{CLUB_TOKEN}")
    applink.clear_cache()
    return client


def allow(client, on=True, headers=CLUB_H):
    return client.post(f"{API}/apps/readers", json={"allow": on}, headers=headers)


def give(client, access="read", member="anna"):
    """As the administrator: a group with `member` gets access to the club's documents."""
    who = login(client, member)["id"]
    login(client, "me")
    groups = client.get(f"{API}/groups").json()
    g = next((x for x in groups["items"] if x["name"] == "Kasse"), None) or client.post(f"{API}/groups", json={"name": "Kasse"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": who, "member": True})
    space = next(a["id"] for a in groups["apps"] if a["name"] == "vereinsheim")
    return g["id"], space, client.post(f"{API}/spaces/{space}/groups", json={"group_id": g["id"], "access": access})


def titles(client, **params):
    r = client.get(f"{API}/documents", params={"owner_app": "vereinsheim", **params}).json()
    return r["total"], sorted(d["title"] for d in r["items"])


def test_nobody_reads_until_a_group_may(club):
    c = club
    assert allow(c).status_code == 200
    d = club_upload(c, "beleg.txt", b"Quittung Hallenmiete Zitronenfalter").json()
    for who in ("me", "anna", "bob"):  # the administrator too
        login(c, who)
        assert c.get(f"{API}/documents/{d['id']}").status_code == 404 and titles(c)[0] == 0
        assert c.get(f"{API}/me").json()["app_documents"] == []
    gid, space, r = give(c)
    assert r.status_code == 200, r.text
    assert c.get(f"{API}/documents/{d['id']}").status_code == 404  # still not the administrator
    assert c.get(f"{API}/apps").json()["readers"] == {"vereinsheim": ["Kasse"]}
    login(c, "bob")
    assert c.get(f"{API}/documents/{d['id']}").status_code == 404
    me = login(c, "anna")
    assert c.get(f"{API}/me").json()["app_documents"] == ["vereinsheim"] and me
    assert c.get(f"{API}/documents/{d['id']}").status_code == 200
    assert c.get(f"{API}/files/{d['files'][0]['id']}").status_code == 200
    assert titles(c)[0] == 1 and titles(c, q="Zitronenfalter")[0] == 1
    assert c.get(f"{API}/documents").json()["total"] == 0  # not among the person's own
    # taken back: at once
    login(c, "me")
    assert c.post(f"{API}/spaces/{space}/groups", json={"group_id": gid, "access": "none"}).status_code == 200
    login(c, "anna")
    assert c.get(f"{API}/documents/{d['id']}").status_code == 404 and titles(c, q="Zitronenfalter")[0] == 0


def test_only_reading_and_never_the_trash(club):
    c = club
    allow(c)
    d = club_upload(c, "beleg.txt", b"Quittung Zitronenfalter").json()
    gone = club_upload(c, "alt.txt", b"Alte Quittung Zitronenfalter", ref="M-2").json()
    assert give(c, "write")[2].json()["code"] == "app_space_read"
    assert give(c)[2].status_code == 200
    assert c.delete(f"{API}/documents/{gone['id']}", headers=CLUB_H).status_code == 200
    login(c, "anna")
    assert c.patch(f"{API}/documents/{d['id']}", json={"title": "x"}).json()["code"] == "app_owned"
    assert c.delete(f"{API}/documents/{d['id']}").status_code == 409
    assert c.get(f"{API}/documents/{gone['id']}").status_code == 404
    assert titles(c, trash=True)[0] == 0 and titles(c, trash=True, q="Zitronenfalter")[0] == 0
    assert titles(c, q="Zitronenfalter")[0] == 1


def test_only_administrators_give_it_and_only_groups_get_it(club):
    c = club
    allow(c)
    gid, space, _ = give(c)
    anna = login(c, "anna")
    r = c.post(f"{API}/spaces/{space}/groups", json={"group_id": gid, "access": "none"})
    assert (r.status_code, r.json()["code"]) == (403, "app_space_read")
    assert c.get(f"{API}/groups").json()["apps"] == []
    login(c, "me")
    r = c.post(f"{API}/spaces/{space}/members", json={"user_id": anna["id"], "access": "read"})
    assert r.json()["code"] == "app_space"


def test_only_the_app_lets_groups_read(club):
    c = club
    login(c, "me")
    assert allow(c, headers={}).json()["code"] == "app_only"  # no administrator opens an app's documents alone
    allow(c)
    d = club_upload(c, "beleg.txt", b"Quittung").json()
    gid, space, _ = give(c)
    login(c, "anna")
    assert c.get(f"{API}/documents/{d['id']}").status_code == 200
    allow(c, False)
    assert c.get(f"{API}/documents/{d['id']}").status_code == 404
    allow(c)  # again: it starts with nobody, the right given before is gone
    assert c.get(f"{API}/documents/{d['id']}").status_code == 404 and c.get(f"{API}/me").json()["app_documents"] == []
    allow(c, False)
    login(c, "me")
    assert c.get(f"{API}/groups").json()["apps"] == [] and c.get(f"{API}/apps").json()["readers"] == {}
    r = c.post(f"{API}/spaces/{space}/groups", json={"group_id": gid, "access": "none"})
    assert (r.status_code, r.json()["code"]) == (400, "app_space")  # as for the ERP


def test_a_group_right_without_the_apps_permission_goes_at_start(club):
    """Brought in by a restore or an import."""
    from app import auth, db
    from app.apps import READERS
    from app.models import Setting
    allow(club)
    give(club)
    with db.SessionLocal() as s:
        s.delete(s.get(Setting, READERS + "vereinsheim"))
        s.commit()
        assert auth.drop_app_space_grants(s) == 1


def test_a_start_keeps_the_rights_of_an_app_that_lets_groups_read(club):
    allow(club)
    give(club)
    from app import auth, db
    with db.SessionLocal() as s:
        assert auth.drop_app_space_grants(s) == 0


def test_the_erp_stays_closed(client, erp, monkeypatch):  # noqa: F811
    """Next to an open app: the ERP's documents follow the ERP's answer alone, and no group gets them."""
    from test_erp_link import ERP_TOKEN
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN},vereinsheim:{CLUB_TOKEN}")
    a = app_upload(client, "a.txt", b"Lieferschein Zitronenfalter", ref="PD-A").json()
    allow(client)
    c = club_upload(client, "c.txt", b"Quittung Zitronenfalter").json()
    gid, _, r = give(client)
    assert r.status_code == 200
    r = client.post(f"{API}/spaces/{a['space_id']}/groups", json={"group_id": gid, "access": "read"})
    assert (r.status_code, r.json()["code"]) == (400, "app_space")
    login(client, "anna")
    assert client.get(f"{API}/documents/{c['id']}").status_code == 200
    assert client.get(f"{API}/documents/{a['id']}").status_code == 404
    erp.allow = {("anna", "purchase_doc:PD-A")}
    from app import applink
    applink.clear_cache()
    assert client.get(f"{API}/documents/{a['id']}").status_code == 200
    assert client.get(f"{API}/documents/{a['id']}", headers=APP_H).status_code == 200


def test_without_sign_in_nobody_reads(club, monkeypatch):
    from app.config import settings
    allow(club)
    d = club_upload(club, "beleg.txt", b"Quittung").json()
    give(club, member="me")
    assert club.get(f"{API}/documents/{d['id']}").status_code == 200
    monkeypatch.setattr(settings, "auth", "none")
    assert club.get(f"{API}/documents/{d['id']}").status_code == 404 and titles(club)[0] == 0
