"""Batch editing (decision of 2026-12-12, „Ja, Stapelbearbeitung so bauen“): document.batch with preview, run and undo,
the same rights and checks as one document at a time, one proposal for an agent's batch that deletes or moves, one
decision for learning, workflow.apply_existing."""
import time
from datetime import date

import pytest

from conftest import pdf_with_text
from test_core import API, upload
from test_groups import login


def _docs(client, n: int, text: str = "Brief {i}", **tags) -> list[dict]:
    return [upload(client, f"b{i}-{text[:8]}.txt", text.format(i=i).encode(), "text/plain") for i in range(n)]


def _batch(client, headers=None, **body):
    return client.post(f"{API}/documents/batch", json=body, headers=headers or {})


def _tags(client, doc_id: str) -> set[str]:
    return {t["name"] for t in client.get(f"{API}/documents/{doc_id}").json()["tags"]}


def test_preview_run_undo_tags_with_one_group_in_the_history(client):
    docs = _docs(client, 4)
    ids = [d["id"] for d in docs]
    client.post(f"{API}/documents/{ids[0]}/tags", json={"add": ["Steuer"]})
    pre = _batch(client, ids=ids, actions=[{"type": "tag", "add": ["Steuer"], "remove": ["nope"]}], dry_run=True).json()
    assert pre["status"] == "preview" and pre["total"] == 4 and pre["change"] == 3 and pre["same"] == 1 and pre["skip"] == 0
    assert pre["per_action"] == [{"type": "tag", "change": 3, "same": 1, "skip": 0}] and pre["for_agents"] == "write"
    assert {i["outcome"] for i in pre["items"]} == {"change", "same"} and pre["items"][1]["changes"] == ["tag+:Steuer"]
    assert all(_tags(client, i) == set() for i in ids[1:])  # a preview changes nothing
    run = _batch(client, preview_id=pre["id"]).json()
    assert run["id"] == pre["id"] and run["status"] == "done" and run["change"] == 3 and run["done"] == 4
    assert all("Steuer" in _tags(client, i) for i in ids)
    assert _batch(client, preview_id=pre["id"]).json()["code"] == "preview_gone"  # a preview runs once
    entries = [e for e in client.get(f"{API}/audit").json()["items"] if e["detail"].get("batch") == run["id"]]
    assert sorted(e["action"] for e in entries) == ["batch", "tag", "tag", "tag"]
    assert client.get(f"{API}/batches/{run['id']}").json()["status"] == "done"
    assert [b["id"] for b in client.get(f"{API}/batches").json()["items"]] == [run["id"]]
    # undo: a document changed since keeps its state, the others go back
    client.post(f"{API}/documents/{ids[1]}/tags", json={"remove": ["Steuer"]})
    dry = client.post(f"{API}/batches/{run['id']}/undo", json={"dry_run": True}).json()
    assert dry["status"] == "undo_preview" and dry["change"] == 2 and dry["reasons"] == {"changed_since": 1} and dry["same"] == 1
    assert "Steuer" in _tags(client, ids[2])
    undo = client.post(f"{API}/batches/{run['id']}/undo", json={}).json()
    assert undo["status"] == "undone" and undo["change"] == 2
    assert [("Steuer" in _tags(client, i)) for i in ids] == [True, False, False, False]
    assert client.post(f"{API}/batches/{run['id']}/undo", json={}).json()["code"] == "already_undone"
    audit = client.get(f"{API}/audit").json()
    assert audit["chain_ok"] and any(e["detail"].get("undo") and e["detail"].get("batch") == run["id"] for e in audit["items"])


def test_selection_rules_filter_resolved_once_and_capped(client, monkeypatch):
    from app import batch
    for d in _docs(client, 3, "Vertrag {i}"):
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Vertrag"]})
    pre = _batch(client, filter={"tag": "Vertrag"}, actions=[{"type": "tag", "add": ["Ablage"]}], dry_run=True).json()
    assert pre["total"] == 3
    late = upload(client, "late.txt", b"Vertrag spaeter", "text/plain")
    client.post(f"{API}/documents/{late['id']}/tags", json={"add": ["Vertrag"]})
    run = _batch(client, preview_id=pre["id"]).json()
    assert run["change"] == 3 and "Ablage" not in _tags(client, late["id"])  # exactly what the preview showed
    assert _batch(client, filter={"tag": "Vertrag"}, actions=[{"type": "tag", "add": ["Ablage"]}]).json()["change"] == 1
    # the full-text filter takes every page, not only the first
    assert _batch(client, filter={"q": "Vertrag", "limit": 1}, actions=[{"type": "tag", "add": ["X"]}], dry_run=True).json()["total"] == 4
    monkeypatch.setattr(batch, "MAX_DOCS", 2)
    r = _batch(client, filter={"tag": "Vertrag"}, actions=[{"type": "tag", "add": ["Y"]}], dry_run=True)
    assert r.status_code == 400 and r.json()["code"] == "batch_too_large"
    assert _batch(client, ids=["a"], filter={}, actions=[{"type": "delete"}]).json()["code"] == "no_selection"
    assert _batch(client, ids=["a"], actions=[]).json()["code"] == "no_actions"
    assert _batch(client, ids=["a"], actions=[{"type": "explode"}]).json()["code"] == "bad_action"
    assert _batch(client, preview_id="nope").json()["code"] == "preview_gone"


def test_every_action_and_its_undo(client):
    docs = _docs(client, 3, "Rechnung {i} Stadtwerke")
    ids = [d["id"] for d in docs]
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    kinds = client.get(f"{API}/object-kinds").json()["items"]
    house = client.post(f"{API}/objects", json={"name": "Haus", "kind_id": kinds[0]["id"]}).json()
    client.patch(f"{API}/documents/{ids[2]}", json={"destroy_after": "2035-01-01"})
    acts = [{"type": "doc_type", "value": "invoice"}, {"type": "correspondent", "value": "Stadtwerke"}, {"type": "object", "object_id": house["id"]}]
    r = _batch(client, ids=ids, actions=acts).json()
    assert r["change"] == 3
    d = client.get(f"{API}/documents/{ids[0]}").json()
    assert d["doc_type"] == "invoice" and d["correspondent"] == "Stadtwerke" and house["tag"] in {t["name"] for t in d["tags"]}
    assert client.get(f"{API}/objects/{house['id']}").json()["documents"] == 3
    undo = client.post(f"{API}/batches/{r['id']}/undo", json={}).json()
    assert undo["change"] == 3
    d = client.get(f"{API}/documents/{ids[0]}").json()
    assert d["doc_type"] is None and d["correspondent"] is None and d["tags"] == []
    # retention: only later; earlier is skipped and points to document.retention
    r = _batch(client, ids=ids, actions=[{"type": "retention", "destroy_after": "2030-01-01"}]).json()
    assert r["change"] == 2 and r["reasons"] == {"retention_shorten": 1}
    assert client.get(f"{API}/documents/{ids[2]}").json()["destroy_after"] == "2035-01-01"
    r2 = _batch(client, ids=ids, actions=[{"type": "retention", "destroy_after": "2036-06-30"}]).json()
    assert r2["change"] == 3 and client.get(f"{API}/documents/{ids[2]}").json()["destroy_after"] == "2036-06-30"
    client.post(f"{API}/batches/{r2['id']}/undo", json={})
    assert client.get(f"{API}/documents/{ids[2]}").json()["destroy_after"] == "2035-01-01"
    assert client.get(f"{API}/documents/{ids[0]}").json()["destroy_after"] == "2030-01-01"
    hist = [e for e in client.get(f"{API}/audit", params={"document_id": ids[2]}).json()["items"] if e["action"] == "retention"]
    assert hist and hist[0]["detail"]["reason"] == f"Undo of batch {r2['id']}"
    # move, read again, delete; undo brings them back and says that reading again stays
    r = _batch(client, ids=ids, actions=[{"type": "move", "space_id": firm["id"]}, {"type": "reread"}], dry_run=True).json()
    assert r["not_undoable"] == ["reread"] and r["for_agents"] == "propose"
    r = _batch(client, preview_id=r["id"]).json()
    assert r["change"] == 3 and all(client.get(f"{API}/documents/{i}").json()["space_id"] == firm["id"] for i in ids)
    client.post(f"{API}/batches/{r['id']}/undo", json={})
    assert all(client.get(f"{API}/documents/{i}").json()["space_id"] != firm["id"] for i in ids)
    r = _batch(client, ids=ids, actions=[{"type": "delete"}]).json()
    assert r["change"] == 3 and client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 3
    assert _batch(client, ids=ids, actions=[{"type": "tag", "add": ["x"]}], dry_run=True).json()["reasons"] == {"in_trash": 3}
    client.post(f"{API}/batches/{r['id']}/undo", json={})
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 0
    assert _batch(client, ids=ids, actions=[{"type": "move", "space_id": "nope"}]).json()["code"] == "not_found"


def test_rights_mixed_spaces_other_people_and_no_titles(client, people):
    login(client, "bob")
    bobs = upload(client, "bob.txt", b"Bobs Brief", "text/plain")
    login(client, "me")
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    client.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": people["anna"], "access": "read"})
    shared = upload(client, "firma.txt", b"Firmenbrief", "text/plain")
    client.post(f"{API}/documents/{shared['id']}/move", json={"space_id": firm["id"]})
    login(client, "anna")
    own = upload(client, "anna.txt", b"Annas Brief", "text/plain")
    pre = _batch(client, ids=[own["id"], shared["id"], bobs["id"]], actions=[{"type": "tag", "add": ["Ablage"]}], dry_run=True).json()
    assert pre["total"] == 3 and pre["change"] == 1 and pre["reasons"] == {"no_right": 1, "not_found": 1}
    titles = {i["id"]: i["title"] for i in pre["items"]}
    assert titles[shared["id"]] == "firma" and titles[bobs["id"]] is None  # nothing of a document anna may not read
    run = _batch(client, preview_id=pre["id"]).json()
    assert run["change"] == 1 and _tags(client, own["id"]) == {"Ablage"} and _tags(client, shared["id"]) == set()
    # a target space without write access refuses the whole batch
    assert _batch(client, ids=[own["id"]], actions=[{"type": "move", "space_id": firm["id"]}]).json()["code"] == "forbidden"
    # the filter only ever finds what anna may read
    assert _batch(client, filter={}, actions=[{"type": "delete"}], dry_run=True).json()["total"] == 2
    # bob neither sees nor undoes anna's batch
    login(client, "bob")
    assert client.get(f"{API}/batches/{run['id']}").status_code == 404
    assert client.post(f"{API}/batches/{run['id']}/undo", json={}).status_code == 404
    assert _tags(client, bobs["id"]) == set()


def test_agent_batch_that_deletes_is_one_proposal_a_person_confirms_once(client, people):
    from test_security import _agent_token
    login(client, "anna")
    ids = [d["id"] for d in _docs(client, 3, "Werbung {i}")]
    agent = _agent_token(people["anna"])
    # tags: the agent's batch runs at once
    r = _batch(client, agent, ids=ids, actions=[{"type": "tag", "add": ["Werbung"]}])
    assert r.status_code == 200 and r.json()["change"] == 3
    # a preview is fine, the run becomes one proposal for the whole group
    pre = _batch(client, agent, ids=ids, actions=[{"type": "delete"}], dry_run=True).json()
    assert pre["for_agents"] == "propose" and pre["change"] == 3
    r = _batch(client, agent, preview_id=pre["id"])
    assert r.status_code == 202 and r.json()["command"] == "document.batch"
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 0
    props = client.get(f"{API}/proposals").json()["items"]
    assert len(props) == 1 and props[0]["batch"]["count"] == 3 and sorted(t.strip() for t in props[0]["batch"]["titles"]) == ["b0-Werbung", "b1-Werbung", "b2-Werbung"]
    assert client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True}, headers=agent).json()["code"] == "people_only"
    done = client.post(f"{API}/proposals/{props[0]['id']}/decide", json={"accept": True}).json()
    assert done["status"] == "done" and done["result"]["change"] == 3
    assert client.get(f"{API}/documents", params={"trash": True}).json()["total"] == 3
    # undoing a delete is a restore: the agent may do it; undoing a move is a proposal again
    r = client.post(f"{API}/batches/{done['result']['batch_id']}/undo", json={}, headers=agent)
    assert r.status_code == 200 and r.json()["change"] == 3
    firm = client.post(f"{API}/entities", json={"name": "Anna GmbH"}).json()
    moved = _batch(client, ids=ids, actions=[{"type": "move", "space_id": firm["id"]}]).json()
    r = client.post(f"{API}/batches/{moved['id']}/undo", json={}, headers=agent)
    assert r.status_code == 202 and r.json()["command"] == "document.batch_undo" and r.json()["batch"]["undo"] is True
    assert client.get(f"{API}/documents/{ids[0]}").json()["space_id"] == firm["id"]
    # the same over MCP (the tool runs the same command)
    from app import db
    from app.commands import Context, run
    with db.SessionLocal() as session:
        out = run(Context(session, "agent for anna", "mcp", people["anna"], "agent"), "document.batch", {"ids": ids, "actions": [{"type": "delete"}]})
    assert out.command == "document.batch" and out.batch["count"] == 3


def test_background_run_reports_progress(client, monkeypatch):
    from app import batch
    monkeypatch.setattr(batch, "SYNC_LIMIT", 2)
    monkeypatch.setattr(batch, "CHUNK", 2)
    ids = [d["id"] for d in _docs(client, 5)]
    r = _batch(client, ids=ids, actions=[{"type": "tag", "add": ["Stapel"]}]).json()
    assert r["status"] == "running" and r["total"] == 5
    for _ in range(100):
        st = client.get(f"{API}/batches/{r['id']}").json()
        if st["status"] != "running":
            break
        time.sleep(0.05)
    assert st["status"] == "done" and st["done"] == 5 and st["change"] == 5 and len(st["items"]) == 5
    assert all("Stapel" in _tags(client, i) for i in ids)
    u = client.post(f"{API}/batches/{r['id']}/undo", json={}).json()
    assert u["status"] == "undoing"
    for _ in range(100):
        st = client.get(f"{API}/batches/{r['id']}").json()
        if st["status"] != "undoing":
            break
        time.sleep(0.05)
    assert st["status"] == "undone" and not any("Stapel" in _tags(client, i) for i in ids)


def test_workflow_applied_to_existing_documents(client, monkeypatch):
    from app import notify
    sent = []
    monkeypatch.setattr(notify, "send", lambda *a, **k: sent.append(a) or ["sent"])
    docs = _docs(client, 3, "Rechnung {i}")
    for d in docs[:2]:
        client.patch(f"{API}/documents/{d['id']}", json={"doc_type": "invoice", "amount": 12.5})
    wf = client.post(f"{API}/workflows", json={"name": "Prüfen", "trigger": {"type": "button"},
                                               "conditions": [{"field": "doc_type", "op": "is", "value": "invoice"}],
                                               "actions": [{"type": "add_tags", "tags": ["geprüft"]}, {"type": "set_field", "field": "fields.checked", "value": "today"},
                                                           {"type": "notify", "task_tag": "todo", "message": "Bitte ansehen"}]}).json()
    pre = client.post(f"{API}/workflows/{wf['id']}/apply", json={"dry_run": True}).json()
    assert pre["total"] == 2 and pre["change"] == 2 and pre["command"] == "workflow.apply_existing" and pre["workflow_id"] == wf["id"]
    assert "tag+:geprüft" in pre["items"][0]["changes"]
    run = client.post(f"{API}/workflows/{wf['id']}/apply", json={"preview_id": pre["id"]}).json()
    assert run["change"] == 2 and not sent  # no message for each old document
    d = client.get(f"{API}/documents/{docs[0]['id']}").json()
    assert {"geprüft", "todo"} <= {t["name"] for t in d["tags"]} and d["fields"]["checked"] == date.today().isoformat()
    assert client.post(f"{API}/workflows/{wf['id']}/apply", json={"dry_run": True}).json()["same"] == 2
    client.post(f"{API}/batches/{run['id']}/undo", json={})
    d = client.get(f"{API}/documents/{docs[0]['id']}").json()
    assert d["tags"] == [] and "checked" not in d["fields"]
    assert client.post(f"{API}/workflows/nope/apply", json={}).status_code == 404


@pytest.mark.learning
def test_learning_one_batch_is_one_decision(client):
    """A batch assignment teaches as one decision: tagging five letters at once makes no learned suggestion (that needs
    two documents), tagging two by hand does."""
    for i in range(6):
        upload(client, f"other{i}.txt", f"Allgemeiner Brief {i} Wetter Urlaub Garten {i * 7}".encode(), "text/plain")
    club = [upload(client, f"verein{i}.txt", f"Kleingartenverein Sonnenschein Mitgliedsbeitrag Jahr {2020 + i}".encode(), "text/plain")["id"]
            for i in range(5)]
    _batch(client, ids=club, actions=[{"type": "tag", "add": ["Verein"]}, {"type": "correspondent", "value": "Sonnenschein e.V."}])
    from app import masterdata
    masterdata.forget_pool(all_spaces=True)
    new = upload(client, "neu.txt", b"Kleingartenverein Sonnenschein Mitgliedsbeitrag Jahr 2031", "text/plain")
    sug = client.get(f"{API}/documents/{new['id']}").json()["suggestions"]
    assert "Verein" not in [t["name"] for t in sug.get("tags", [])]
    learned = client.get(f"{API}/learned").json()["spaces"][0]["suggestions"]
    assert all(e["name"] != "Verein" for e in learned)
    # by hand, a second document is a second decision
    client.post(f"{API}/documents/{club[1]}/tags", json={"remove": ["Verein"]})
    client.post(f"{API}/documents/{club[1]}/tags", json={"add": ["Verein"]})
    masterdata.forget_pool(all_spaces=True)
    again = upload(client, "neu2.txt", b"Kleingartenverein Sonnenschein Mitgliedsbeitrag Jahr 2032", "text/plain")
    sug = client.get(f"{API}/documents/{again['id']}").json()["suggestions"]
    assert "Verein" in [t["name"] for t in sug.get("tags", [])]
    entry = next(e for e in client.get(f"{API}/learned").json()["spaces"][0]["suggestions"] if e["name"] == "Verein")
    assert entry["documents"] == 2


@pytest.mark.learning
def test_learning_one_batch_of_letters_does_not_make_a_recipient_sure(client, people, tmp_path):
    from test_shared_inbox import FAMILY, _inbox, _scan, _scanner
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    for n in range(3):
        _scan(client, sid, folder, f"f{n}.txt", FAMILY.format(n=n))
    waiting = [d["id"] for d in _inbox(client)]
    anna = next(r for r in client.get(f"{API}/shared-inbox/recipients").json()["items"] if r["name"] == "Anna Schmidt")
    r = _batch(client, ids=waiting, actions=[{"type": "move", "space_id": anna["space_id"]}]).json()
    assert r["change"] == 3 and _inbox(client) == []
    variants = client.get(f"{API}/shared-inbox/variants").json()["items"]
    assert [(v["variant"], v["count"], v["sure"]) for v in variants] == [("familie s", 1, False)]  # one decision, not three
    _scan(client, sid, folder, "f9.txt", FAMILY.format(n=9))
    assert len(_inbox(client)) == 1  # not sure yet: it waits
    # undo puts the letters back and takes the step back
    client.post(f"{API}/batches/{r['id']}/undo", json={})
    assert len(_inbox(client)) == 4 and client.get(f"{API}/shared-inbox/variants").json()["items"] == []
    # into a space that is no recipient: skipped per letter
    firm = client.post(f"{API}/entities", json={"name": "Firma"}).json()
    pre = _batch(client, filter={"space_id": _inbox(client)[0]["space_id"]}, actions=[{"type": "move", "space_id": firm["id"]}], dry_run=True).json()
    assert pre["total"] == 4 and pre["change"] == 4


def test_pdf_reread_in_batch(client):
    d = upload(client, "r.pdf", pdf_with_text("Rechnung Nr. RE-9 Gesamtbetrag 10,00 EUR"))
    r = _batch(client, ids=[d["id"]], actions=[{"type": "reread"}]).json()
    assert r["change"] == 1 and r["not_undoable"] == ["reread"]


def test_a_restart_stops_a_running_batch_and_its_done_part_can_be_undone(client):
    from app import batch, db
    ids = [d["id"] for d in _docs(client, 2)]
    r = _batch(client, ids=ids, actions=[{"type": "tag", "add": ["Halb"]}]).json()
    with db.SessionLocal() as session:  # as if Docs stopped in the middle of a background run
        session.get(batch.Batch, r["id"]).status = "running"
        session.commit()
        batch.recover(session)
        assert session.get(batch.Batch, r["id"]).status == "failed"
    st = client.get(f"{API}/batches/{r['id']}").json()
    assert st["status"] == "failed" and st["message"] == "Stopped by a restart of Docs."
    assert client.post(f"{API}/batches/{r['id']}/undo", json={}).json()["change"] == 2
    assert all("Halb" not in _tags(client, i) for i in ids)
