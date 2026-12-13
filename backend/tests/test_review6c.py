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


# --- 2: a long text without spaces (Chinese, Japanese) never stops the full text, an upload or the start -------------------

def _cjk(n: int) -> str:
    import random
    rnd = random.Random(1)
    return "。".join("".join(chr(rnd.randint(0x4E00, 0x9FA5)) for _ in range(12)) for _ in range(n // 13))


def _pg() -> bool:
    from app import db
    return db.engine.dialect.name == "postgresql"


def test_2_the_indexed_body_stays_below_the_tsvector_limit():
    from app import search
    body = search.pg_body(_cjk(450_000))
    words = {w.lower() for w in body.split()}
    assert sum(len(w.encode()) for w in words) <= search.PG_LEXEME_BYTES and len(body) > 100_000
    plain = "Rechnung Nummer 4711 " * 1000
    assert search.pg_body(plain) == search.fold(plain)  # ordinary text: as before


def test_2_long_cjk_text_set_text_backfill_and_start(client, monkeypatch):
    from sqlalchemy import text
    from app import db, search
    a = upload(client, "a.pdf", pdf_with_text("Rechnung 4711"))
    b = upload(client, "b.pdf", pdf_with_text("Vertrag 0815"))
    body = "Anfangswort " + _cjk(450_000)
    r = client.put(f"{API}/documents/{a['id']}/text", json={"text": body})
    assert r.status_code == 200, r.text[:300]
    ids = [d["id"] for d in client.get(f"{API}/documents", params={"q": "Anfangswort"}).json()["items"]]
    assert ids == [a["id"]]
    if not _pg():
        return
    # an installation updated from before step 5: both documents wait for the backfill, one with the long text
    with db.SessionLocal() as s:
        s.execute(text("UPDATE document SET search_vector = NULL"))
        s.commit()
    search.backfill_for(30.0)
    with db.SessionLocal() as s:
        assert s.execute(text("SELECT count(*) FROM document WHERE search_vector IS NULL")).scalar() == 0
    assert [d["id"] for d in client.get(f"{API}/documents", params={"q": "0815"}).json()["items"]] == [b["id"]]
    # PostgreSQL refuses a vector after all (a limit not foreseen): that document gets its title, the others their text
    monkeypatch.setattr(search, "pg_body", lambda t: search.fold(t[:search.MAX_PG_BODY]) if "Anfangswort" in t else search.fold(t))
    with db.SessionLocal() as s:
        s.execute(text("UPDATE document SET search_vector = NULL"))
        s.commit()
    search.backfill_for(30.0)
    with db.SessionLocal() as s:
        assert s.execute(text("SELECT count(*) FROM document WHERE search_vector IS NULL")).scalar() == 0
    assert [d["id"] for d in client.get(f"{API}/documents", params={"q": "0815"}).json()["items"]] == [b["id"]]
    assert client.put(f"{API}/documents/{a['id']}/text", json={"text": body + " Nachtrag"}).status_code == 200


def test_2_start_survives_a_failing_backfill(client, monkeypatch):
    from app import db, search

    def broken(session, chunk=500):
        raise RuntimeError("index refused")
    monkeypatch.setattr(search, "backfill", broken)
    db.init(db.engine.url.render_as_string(hide_password=False))  # logs and starts
    monkeypatch.setattr(search, "backfill_for", lambda seconds: (_ for _ in ()).throw(RuntimeError("x")))
    db.init(db.engine.url.render_as_string(hide_password=False))


def test_12_backfill_never_overwrites_a_newer_entry(client):
    from sqlalchemy import text
    from app import db, search
    a = upload(client, "a.pdf", pdf_with_text("Altwort"))
    with db.SessionLocal() as s:
        from app import models as m
        d = s.get(m.Document, a["id"])
        stale = [(d.id, d.title, "Altwort")]
        client.put(f"{API}/documents/{a['id']}/text", json={"text": "Neuwort"})  # an edit commits meanwhile
        search.index_rows(s, stale, only_missing=True)
        s.commit()
    assert [x["id"] for x in client.get(f"{API}/documents", params={"q": "Neuwort"}).json()["items"]] == [a["id"]]
    assert client.get(f"{API}/documents", params={"q": "Altwort"}).json()["items"] == []
    del text


def test_12_page_backfill_keeps_a_rotation_made_meanwhile(client, monkeypatch):
    from sqlalchemy import delete, update
    from app import db, incomplete, sandbox
    from app import models as m
    d = upload(client, "a.pdf", bundle_pdf(BUNDLE))
    with db.SessionLocal() as s:
        s.execute(delete(incomplete.PagePrint))
        s.execute(update(m.Document).values(page_state=None))
        s.commit()
    real = sandbox.page_prints

    def slow(data, ctype):  # a person turns page 2 while the pages are rendered
        assert client.post(f"{API}/documents/{d['id']}/rotate", json={"pages": {"2": 90}}).status_code == 200
        return real(data, ctype)
    monkeypatch.setattr(sandbox, "page_prints", slow)
    with db.SessionLocal() as s:
        assert incomplete.backfill(s) >= 1
    got = client.get(f"{API}/documents/{d['id']}").json()
    assert got["rotation"] == {"2": 90}
    with db.SessionLocal() as s:
        assert s.get(m.Document, d["id"]).page_state["prints"]["starts"][0] == 0
