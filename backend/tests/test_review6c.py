"""Review 6c (pages, custom fields, search, updates) and the overlapping findings 6a #2 and 6b #9: regressions for its
findings (numbers as in the review). Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import json

import pytest

from conftest import pdf_with_text
from test_incomplete import BUNDLE, bundle_pdf, rescan
from test_pages import _merge, labelled, scan_pdf, upload

API = "/api/v1"


def _run(name: str, payload: dict, via: str = "mcp", user: str | None = None):
    """A command as an agent ("mcp") or a person ("ui") of the first administrator (or `user`)."""
    from app import auth, db
    from app.commands import Context, run
    with db.SessionLocal() as s:
        u = auth.first_admin(s) if user is None else s.query(auth.User).filter_by(login=user).one()
        uid = u.id if u is not None else None
        return run(Context(s, "agent for me" if via == "mcp" else "me", via, uid), name, payload)


# --- 1: a dry run never changes anything; the agent's proposal gate holds ----------------------------------------------

def test_1_merge_undo_with_dry_run_changes_nothing_and_an_agent_proposes(client):
    client.get(f"{API}/me")
    a = upload(client, "a.pdf", scan_pdf(1, "Brief A"))
    b = upload(client, "b.pdf", scan_pdf(1, "Brief B"))
    merged = _merge(client, [a["id"], b["id"]], trash_sources=True).json()
    out = _run("document.merge", {"undo": merged["id"], "dry_run": True})  # an agent: a preview, nothing else
    assert out.state == "undo_preview" and set(out.restored) == {a["id"], b["id"]}
    assert client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    assert client.get(f"{API}/documents/{a['id']}").json()["deleted_at"] is not None
    pre = _merge(client, [], undo=merged["id"], dry_run=True).json()  # a person: the same preview
    assert pre["state"] == "undo_preview" and client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    prop = _run("document.merge", {"undo": merged["id"]})  # a real undo by an agent: a proposal
    assert prop.status == "open" and client.get(f"{API}/documents/{merged['id']}").json()["deleted_at"] is None
    acts = [e["action"] for e in client.get(f"{API}/audit", params={"document_id": merged["id"]}).json()["items"]]
    assert "trash" not in acts


def test_1_incomplete_undo_with_dry_run_changes_nothing(client):
    full = upload(client, "komplett.pdf", bundle_pdf(BUNDLE))
    part = upload(client, "teil.pdf", rescan([1, 2, 4, 5]))
    client.patch(f"{API}/documents/{part['id']}", json={"note": "Original im Ordner"})
    done = client.post(f"{API}/documents/{part['id']}/incomplete-accept", json={"other_id": full["id"]}).json()
    assert done["status"] == "done"
    for via in ("ui", "mcp"):
        out = _run("document.incomplete_accept", {"id": part["id"], "other_id": full["id"], "undo": True, "dry_run": True}, via=via)
        assert out.status == "undo_preview" and "note" in {c.key for c in out.carry}
        assert client.get(f"{API}/documents/{part['id']}").json()["deleted_at"] is not None
        assert client.get(f"{API}/documents/{full['id']}").json()["note"] == "Original im Ordner"


# --- 9: empty ids answer 400 ---------------------------------------------------------------------------------------------

def test_9_agent_merge_and_send_mail_without_ids(client):
    from app.commands import CommandError
    client.get(f"{API}/me")
    for name, payload in (("document.merge", {"ids": [], "trash_sources": True}), ("document.merge", {"ids": [""], "trash_sources": True})):
        with pytest.raises(CommandError) as e:
            _run(name, payload)
        assert e.value.status == 400
    assert _merge(client, [""]).status_code == 400
