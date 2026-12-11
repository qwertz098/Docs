"""Where the features of 0.1.0 meet: groups in banking, contracts and the agent's token; the shared inbox and banking;
server texts in the reader's language for the sign-in errors."""
from test_core import API
from test_groups import login
from test_security import _agent_token
from test_shared_inbox import FAMILY, _inbox, _scan, _scanner

IBAN = "DE89370400440532013000"


def _firm_with_group(client, people, access: str):
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    g = client.post(f"{API}/groups", json={"name": "Buchhaltung"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": access})
    acc = client.post(f"{API}/accounts", json={"name": "Firmenkonto", "iban": IBAN, "space_id": firm["id"]}).json()
    con = client.post(f"{API}/contracts", json={"kind": "insurance", "name": "Betriebshaftpflicht", "space_id": firm["id"]}).json()
    assert acc["space_id"] == firm["id"] and con["space_id"] == firm["id"], (acc, con)
    return firm, g, acc, con


def test_groups_give_rights_on_accounts_and_contracts(client, people):
    firm, g, acc, con = _firm_with_group(client, people, "read")
    # bob reads through the group, but may not change
    login(client, "bob")
    assert [a["id"] for a in client.get(f"{API}/accounts").json()["items"]] == [acc["id"]]
    assert con["id"] in {c["id"] for c in client.get(f"{API}/contracts").json()["items"]}
    assert client.get(f"{API}/contracts/{con['id']}").status_code == 200
    assert client.post(f"{API}/accounts", json={"id": acc["id"], "name": "Umbenannt", "iban": IBAN}).status_code == 403
    assert client.post(f"{API}/contracts", json={"id": con["id"], "kind": "insurance", "name": "X"}).status_code == 403
    assert client.delete(f"{API}/accounts/{acc['id']}").status_code == 403
    # a second person outside the group sees nothing
    login(client, "carol")
    assert client.get(f"{API}/accounts").json()["items"] == []
    assert con["id"] not in {c["id"] for c in client.get(f"{API}/contracts").json()["items"]}
    assert client.get(f"{API}/contracts/{con['id']}").status_code == 404
    # write through the group: bob may change
    login(client, "me")
    client.post(f"{API}/spaces/{firm['id']}/groups", json={"group_id": g["id"], "access": "write"})
    login(client, "bob")
    assert client.post(f"{API}/accounts", json={"id": acc["id"], "name": "Umbenannt", "iban": IBAN}).status_code == 200
    # removed from the group: gone at once
    login(client, "me")
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": False})
    login(client, "bob")
    assert client.get(f"{API}/accounts").json()["items"] == []
    assert client.get(f"{API}/contracts/{con['id']}").status_code == 404


def test_the_agent_token_has_the_persons_group_rights(client, people):
    """The agent acts with the rights of the person it works for, groups included, and loses them with the person."""
    _firm_with_group(client, people, "read")
    client.cookies.clear()
    token = _agent_token(people["bob"])
    assert [a["name"] for a in client.get(f"{API}/accounts", headers=token).json()["items"]] == ["Firmenkonto"]
    assert [s["name"] for s in client.get(f"{API}/me", headers=token).json()["spaces"] if s["kind"] == "entity"] == ["Firma"]
    assert client.get(f"{API}/accounts", headers=_agent_token(people["carol"])).json()["items"] == []
    login(client, "me")
    gid = client.get(f"{API}/groups").json()["items"][0]["id"]
    client.post(f"{API}/groups/{gid}/members", json={"user_id": people["bob"], "member": False})
    client.cookies.clear()
    assert client.get(f"{API}/accounts", headers=token).json()["items"] == []


def test_shared_inbox_letters_stay_out_of_banking_and_contracts(client, people, tmp_path):
    from app import db
    from app import models as m
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    _scan(client, sid, folder, "f.txt", FAMILY.format(n=1) + "Rechnung Nr. 99\nBetrag 50,00 EUR\nIBAN DE02120300000000202051\n")
    waiting = _inbox(client)[0]
    inbox_space = client.get(f"{API}/scan-settings").json()["shared_inbox_space_id"]
    # an unpaid invoice that waits for its recipient is nobody's to pay yet
    with db.SessionLocal() as s:
        d = s.get(m.Document, waiting["id"])
        d.amount = 50
        unpaid = s.query(m.Tag).filter_by(name="unpaid").one_or_none() or m.Tag(name="unpaid")
        d.tags.append(unpaid)
        s.commit()
    assert waiting["id"] not in {c["document_id"] for c in client.get(f"{API}/transfers/candidates").json()["items"]}
    # accounts and contracts cannot be kept in the shared inbox
    r = client.post(f"{API}/accounts", json={"name": "Eingang", "iban": IBAN, "space_id": inbox_space})
    assert r.status_code == 400 and r.json()["code"] == "inbox_space"
    r = client.post(f"{API}/contracts", json={"kind": "insurance", "name": "X", "space_id": inbox_space})
    assert r.status_code == 400 and r.json()["code"] == "inbox_space"
    assert r.json()["detail"] != client.post(f"{API}/contracts", json={"kind": "insurance", "name": "X", "space_id": inbox_space},
                                            headers={"Accept-Language": "de-DE, en;q=0.9"}).json()["detail"]
    # once assigned, the invoice is the recipient's
    anna = next(x for x in client.get(f"{API}/shared-inbox/recipients").json()["items"] if x["name"] == "Anna Schmidt")
    client.post(f"{API}/shared-inbox/{waiting['id']}/assign", json={"space_id": anna["space_id"]})
    login(client, "anna")
    assert waiting["id"] in {c["document_id"] for c in client.get(f"{API}/transfers/candidates").json()["items"]}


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
    r = client.post(f"{API}/accounts", json={"id": "nope", "name": "X", "iban": IBAN}, headers=de).json()
    assert r["code"] == "account_not_found" and r["detail"] == "Konto nicht gefunden."  # banking texts by language
