"""Where the features of 0.1.0 meet: groups in objects and the agent's token; the shared inbox and objects and payments;
server texts in the reader's language for the sign-in errors."""
from test_core import API
from test_groups import login
from test_security import _agent_token
from test_shared_inbox import FAMILY, _inbox, _scan, _scanner

def _kinds(client):
    return {k["code"]: k for k in client.get(f"{API}/object-kinds").json()["items"]}


def _firm_with_group(client, people, access: str):
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    g = client.post(f"{API}/groups", json={"name": "Buchhaltung"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": access})
    car = client.post(f"{API}/objects", json={"name": "Firmenwagen", "kind_id": _kinds(client)["vehicle"]["id"], "plate": "h-ab 123",
                                              "space_id": firm["id"]}).json()
    assert car["space_id"] == firm["id"] and car["plate"] == "H-AB 123", car
    return firm, g, car


def test_groups_give_rights_on_objects(client, people):
    firm, g, car = _firm_with_group(client, people, "read")
    # bob reads through the group, but may not change
    login(client, "bob")
    assert [o["id"] for o in client.get(f"{API}/objects").json()["items"]] == [car["id"]]
    assert client.get(f"{API}/objects/{car['id']}").json()["writable"] is False
    assert client.post(f"{API}/objects", json={"id": car["id"], "name": "Umbenannt", "kind_id": car["kind_id"]}).status_code == 403
    assert client.delete(f"{API}/objects/{car['id']}").status_code == 403
    # a second person outside the group sees nothing
    login(client, "carol")
    assert client.get(f"{API}/objects").json()["items"] == []
    assert client.get(f"{API}/objects/{car['id']}").status_code == 404
    # write through the group: bob may change
    login(client, "me")
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "write"})
    login(client, "bob")
    assert client.post(f"{API}/objects", json={"id": car["id"], "name": "Umbenannt", "kind_id": car["kind_id"]}).status_code == 200
    # removed from the group: gone at once
    login(client, "me")
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": False})
    login(client, "bob")
    assert client.get(f"{API}/objects").json()["items"] == []
    assert client.get(f"{API}/objects/{car['id']}").status_code == 404


def test_the_agent_token_has_the_persons_group_rights(client, people):
    """The agent acts with the rights of the person it works for, groups included, and loses them with the person."""
    _firm_with_group(client, people, "read")
    client.cookies.clear()
    token = _agent_token(people["bob"])
    assert [o["name"] for o in client.get(f"{API}/objects", headers=token).json()["items"]] == ["Firmenwagen"]
    assert [s["name"] for s in client.get(f"{API}/me", headers=token).json()["spaces"] if s["kind"] == "entity"] == ["Firma"]
    assert client.get(f"{API}/objects", headers=_agent_token(people["carol"])).json()["items"] == []
    login(client, "me")
    gid = client.get(f"{API}/groups").json()["items"][0]["id"]
    client.post(f"{API}/groups/{gid}/members", json={"user_id": people["bob"], "member": False})
    client.cookies.clear()
    assert client.get(f"{API}/objects", headers=token).json()["items"] == []


def test_shared_inbox_letters_stay_out_of_objects(client, people, tmp_path):
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    house = client.post(f"{API}/objects", json={"name": "Gartenhaus", "kind_id": _kinds(client)["property"]["id"]}).json()
    _scan(client, sid, folder, "f.txt", FAMILY.format(n=1) + "Stadtwerke\nStromrechnung\nBetrag 50,00 EUR\nGartenhaus\n")
    waiting = _inbox(client)[0]
    inbox_space = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    # a letter that waits for its recipient belongs to nobody yet, also when it carries an object's tag
    client.post(f"{API}/documents/{waiting['id']}/tags", json={"add": [house["tag"]]})
    assert client.get(f"{API}/objects/{house['id']}").json()["documents"] == 0
    # objects cannot be kept in the shared inbox
    body = {"name": "Eingang", "kind_id": house["kind_id"], "space_id": inbox_space}
    r = client.post(f"{API}/objects", json=body)
    assert r.status_code == 400 and r.json()["code"] == "inbox_space"
    assert r.json()["detail"] != client.post(f"{API}/objects", json=body, headers={"Accept-Language": "de-DE, en;q=0.9"}).json()["detail"]


def test_sign_in_errors_follow_the_apps_accept_language(client, people):
    """http.ts sends the app's language first, English next, then the browser's other languages (bank branch); the
    error texts of the second review follow it."""
    de = {"Accept-Language": "de-DE, en;q=0.9, fr;q=0.8"}
    fr = {"Accept-Language": "fr-FR, en;q=0.9, de;q=0.8"}
    client.cookies.clear()
    bad = {"login": "anna", "password": "falsch-falsch"}
    assert client.post(f"{API}/auth/login", json=bad, headers=de).json()["detail"] == "Login oder Passwort falsch."
    r = client.post(f"{API}/auth/login", json=bad, headers=fr).json()
    assert r["code"] == "bad_login" and r["detail"] != "Login oder Passwort falsch."  # English, the app translates by code
    login(client, "anna")
    r = client.post(f"{API}/account/password", json={"current": "anna-secret-pw", "new": "anna-secret-pw"}, headers=de).json()
    assert r["code"] == "same_password" and r["detail"] == "Das neue Passwort ist das alte."
    r = client.get(f"{API}/objects/nope", headers=de).json()
    assert r["code"] == "object_not_found" and r["detail"] == "Objekt nicht gefunden."
