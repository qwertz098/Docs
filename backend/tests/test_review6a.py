"""Review 6a (the ERP link and sign-in): regressions for its findings (numbers as in the review; 2 and 7 are fixed
elsewhere). Runs on SQLite and, with DOCS_TEST_DATABASE_URL, on PostgreSQL."""
import json
import logging
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

from test_erp_link import API, APP_H, ERP_TOKEN, app_upload, b64, erp  # noqa: F401  (fixture)
from test_groups import login


def _erp_space(client) -> str:
    return app_upload(client, "anker.txt", b"Lieferschein Anker", ref="PD-ANKER").json()["space_id"]


# --- 1: no person gets rights on an app's space ------------------------------------------------------------------

def test_1_nobody_shares_an_app_space_and_stray_rights_grant_nothing(client, erp, caplog):  # noqa: F811
    from app import auth, db, reminders
    secret = []
    for i in range(3):
        d = app_upload(client, f"g{i}.txt", f"Lieferschein {i} Zitronenfalter Tarnkappe".encode(), ref=f"PD-{i}").json()
        client.patch(f"{API}/documents/{d['id']}", json={"title": f"Geheimvertrag {i}", "correspondent": "Ruestung Nord"}, headers=APP_H)
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Projekt X"]}, headers=APP_H)
        secret.append(d)
    sid = secret[0]["space_id"]
    me = login(client, "me")  # an administrator the ERP allows nothing
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json()["total"] == 0
    r = client.post(f"{API}/spaces/{sid}/members", json={"user_id": me["id"], "access": "write"})
    assert r.status_code == 400 and r.json()["code"] == "app_space"
    g = client.post(f"{API}/groups", json={"name": "Einkauf"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": me["id"], "member": True})
    r = client.post(f"{API}/spaces/{sid}/groups", json={"group_id": g["id"], "access": "write"})
    assert r.status_code == 400 and r.json()["code"] == "app_space"
    # rows written before this was refused (or brought in by a restore) grant nothing
    with db.SessionLocal() as s:
        s.add(auth.Membership(space_id=sid, user_id=me["id"], access="write"))
        s.add(auth.GroupAccess(space_id=sid, group_id=g["id"], access="write"))
        s.commit()
        assert sid not in auth.readable(s, me["id"]) and sid not in auth.writable(s, me["id"])
        assert auth.writers(s, sid) == [] and reminders.space_people(s, sid, write=False) == []
    assert sid not in {x["id"] for x in client.get(f"{API}/me").json()["spaces"]}
    log = json.dumps(client.get(f"{API}/audit", params={"limit": 200}).json())
    assert "Geheimvertrag" not in log and "g0.txt" not in log
    assert all(x["kind"] != "app" for x in client.get(f"{API}/learned").json()["spaces"])
    tags = {t["name"]: t.get("count") for t in client.get(f"{API}/tags").json()["items"]}
    assert not tags.get("Projekt X")
    kinds = client.get(f"{API}/object-kinds").json()
    kid = (kinds.get("items") if isinstance(kinds, dict) else kinds)[0]["id"]
    r = client.post(f"{API}/objects", json={"name": "Spion", "kind_id": kid, "space_id": sid, "tag": "Projekt X"})
    assert r.status_code == 403
    assert client.get(f"{API}/spaces/{sid}/pdf-passwords").status_code == 403
    # at startup such rows are removed, and the log says so
    with caplog.at_level(logging.WARNING, logger="docs.auth"), db.SessionLocal() as s:
        assert auth.drop_app_space_grants(s) == 2
        assert s.query(auth.Membership).filter_by(space_id=sid).count() == 0
        assert s.query(auth.GroupAccess).filter_by(space_id=sid).count() == 0
        assert auth.drop_app_space_grants(s) == 0
    assert "app's space" in caplog.text


# --- 3: file.inspect learns only from the caller's own space ------------------------------------------------------

def test_3_inspect_suggests_from_the_callers_own_space_only(client, erp):  # noqa: F811
    from app import masterdata
    for i in range(4):
        d = app_upload(client, f"l{i}.txt", f"Lieferschein {i} Zitronenfalter Tarnkappe Wolfram Legierung Nummer {i}".encode(), ref=f"PD-{i}").json()
        client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Ruestung Nord GmbH"}, headers=APP_H)
    for i in range(4):
        app_upload(client, f"o{i}.txt", f"Rechnung Bueromaterial Papier Stifte Nummer {i}".encode(), ref=f"PX-{i}")
    masterdata._pools.clear()
    probe = {"filename": "probe.txt", "content_base64": b64(b"Hallo Zitronenfalter Tarnkappe Wolfram Legierung"),
             "content_type": "text/plain", "ops": ["read"]}
    login(client, "anna")  # the ERP allows her none of them
    got = client.post(f"{API}/files/inspect", json=probe).json()["read"]["suggestions"]
    assert "Ruestung" not in json.dumps(got)
    client.cookies.clear()
    got = client.post(f"{API}/files/inspect", json=probe, headers=APP_H).json()["read"]["suggestions"]
    assert got.get("correspondent", {}).get("value") == "Ruestung Nord GmbH"  # the app learns from its own documents


def test_3_the_app_token_does_not_learn_from_peoples_documents(client, erp):  # noqa: F811
    from app import masterdata
    login(client, "anna")
    for i in range(4):
        d = client.post(f"{API}/documents/upload-base64", json={"filename": f"a{i}.txt", "content_type": "text/plain",
                                                                 "content_base64": b64(f"Brief {i} Kuendigung Arbeitsvertrag Nummer {i}".encode())}).json()
        client.patch(f"{API}/documents/{d['id']}", json={"correspondent": "Anwalt Kanzlei Huber"})
    for i in range(4):
        client.post(f"{API}/documents/upload-base64", json={"filename": f"b{i}.txt", "content_type": "text/plain",
                                                            "content_base64": b64(f"Rechnung Strom Gas Nummer {i}".encode())})
    masterdata._pools.clear()
    client.cookies.clear()
    probe = {"filename": "p.txt", "content_base64": b64(b"Hallo Brief Kuendigung Arbeitsvertrag"), "content_type": "text/plain", "ops": ["read"]}
    got = client.post(f"{API}/files/inspect", json=probe, headers=APP_H).json()["read"]["suggestions"]
    assert "Huber" not in json.dumps(got)


# --- 4: the history of a purged ERP document ---------------------------------------------------------------------

def _purge(doc_id: str) -> None:
    from app import db, documents, models as m
    with db.SessionLocal() as s:
        s.get(m.Document, doc_id).deleted_at = datetime.now(timezone.utc) - timedelta(days=400)
        s.commit()
        assert documents.purge_trash(s) == 1


def test_4_administrators_do_not_read_the_history_of_a_purged_erp_document(client, erp):  # noqa: F811
    a = app_upload(client, "geheim-datei.txt", b"Lieferschein", ref="PD-G").json()
    client.patch(f"{API}/documents/{a['id']}", json={"title": "ERP geheim Titel"}, headers=APP_H)
    client.delete(f"{API}/documents/{a['id']}", headers=APP_H)
    _purge(a["id"])
    login(client, "me")
    own = client.post(f"{API}/documents/upload-base64", json={"filename": "mein-brief.txt", "content_type": "text/plain",
                                                              "content_base64": b64(b"Mein Brief")}).json()
    client.delete(f"{API}/documents/{own['id']}")
    _purge(own["id"])
    items = client.get(f"{API}/audit", params={"limit": 200}).json()["items"]
    text = json.dumps(items).lower()
    assert "geheim" not in text and a["files"][0]["sha256"] not in text
    erp_entries = [x for x in items if x["document_id"] == a["id"]]
    assert {x["action"] for x in erp_entries} >= {"create", "update", "purge"}  # that something happened stays visible
    assert all(x["detail"] == {"owner_app": "erp", "hidden": True} for x in erp_entries)
    mine = [x for x in items if x["document_id"] == own["id"]]
    assert {"purge": {"title": "mein-brief"}}.items() <= {x["action"]: x["detail"] for x in mine}.items()  # Docs' own: as before


# --- 5: bind and the clean-up of unbound documents ---------------------------------------------------------------

def _age(doc_id: str, hours: float = 25) -> None:
    from app import db, models as m
    with db.SessionLocal() as s:
        s.get(m.Document, doc_id).created_at = datetime.now(timezone.utc) - timedelta(hours=hours)
        s.commit()


def test_5_a_bind_during_the_clean_up_wins(client, erp, monkeypatch):  # noqa: F811
    from app import db, applink as erp_mod, models as m
    d = app_upload(client, "spaet.txt", b"Spaet gebunden", ref="PD-S").json()
    _age(d["id"])
    real = erp_mod.datetime
    seen = []

    class Clock(real):
        @classmethod
        def now(cls, tz=None):
            seen.append(1)
            if len(seen) == 2:  # the job has read its list: the ERP binds now (and commits)
                r = client.post(f"{API}/documents/{d['id']}/bind", headers=APP_H)
                assert r.status_code == 200 and r.json()["deleted_at"] is None
            return real.now(tz)

    monkeypatch.setattr(erp_mod, "datetime", Clock)
    with db.SessionLocal() as s:
        assert erp_mod.trash_unbound(s) == 0
    with db.SessionLocal() as s:
        x = s.get(m.Document, d["id"])
        assert x.bound_at is not None and x.deleted_at is None


def test_5_bind_restores_only_the_clean_ups_trash(client, erp):  # noqa: F811
    from app import db, applink as erp_mod
    late = app_upload(client, "late.txt", b"Spaet", ref="PD-L").json()
    gone = app_upload(client, "gone.txt", b"Geloescht", ref="PD-D").json()
    _age(late["id"])
    with db.SessionLocal() as s:
        assert erp_mod.trash_unbound(s) == 1
    r = client.post(f"{API}/documents/{late['id']}/bind", headers=APP_H)  # the clean-up was quicker: back by binding
    assert r.status_code == 200 and r.json()["deleted_at"] is None and r.json()["bound_at"]
    client.delete(f"{API}/documents/{gone['id']}", headers=APP_H)  # the ERP deletes on purpose
    r = client.post(f"{API}/documents/{gone['id']}/bind", headers=APP_H)
    assert r.status_code == 409 and r.json()["code"] == "in_trash"
    assert client.get(f"{API}/documents/{gone['id']}", headers=APP_H).json()["deleted_at"] is not None
    # trashed by the clean-up, restored, deleted by the ERP: a late bind does not bring it back either
    again = app_upload(client, "again.txt", b"Nochmal", ref="PD-A").json()
    _age(again["id"])
    with db.SessionLocal() as s:
        assert erp_mod.trash_unbound(s) == 1
    client.post(f"{API}/documents/{again['id']}/restore", headers=APP_H)
    client.delete(f"{API}/documents/{again['id']}", headers=APP_H)
    assert client.post(f"{API}/documents/{again['id']}/bind", headers=APP_H).status_code == 409


def test_5_the_purge_keeps_a_bound_document_the_clean_up_trashed(client, erp):  # noqa: F811
    """A document an older version left bound and in the clean-up's trash (the race above) is restored, not purged."""
    from app import db, documents, applink as erp_mod, models as m
    d = app_upload(client, "alt.txt", b"Alt", ref="PD-O").json()
    _age(d["id"])
    with db.SessionLocal() as s:
        assert erp_mod.trash_unbound(s) == 1
        x = s.get(m.Document, d["id"])
        x.bound_at, x.unbound_trashed_at = datetime.now(timezone.utc), None  # as the older version left it
        x.deleted_at = datetime.now(timezone.utc) - timedelta(days=400)
        s.commit()
        assert documents.purge_trash(s) == 0
        assert s.get(m.Document, d["id"]).deleted_at is None


# --- 6: reserved app names ---------------------------------------------------------------------------------------

def test_6_reserved_app_names_are_refused(client, erp, monkeypatch):  # noqa: F811
    from app import apps
    login(client, "anna")
    mine = client.post(f"{API}/documents/upload-base64", json={"filename": "p.txt", "content_type": "text/plain",
                                                               "content_base64": b64(b"Privat"), "title": "Annas Brief"}).json()
    client.cookies.clear()
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN},docs:docs-app-token-0123456789abcdef,system:system-token-0123456789abcd")
    assert set(apps.env_problems()) == {"docs", "system"} and set(apps.env_tokens()) == {"erp"}
    head = {"Authorization": "Bearer docs-app-token-0123456789abcdef"}
    r = client.get(f"{API}/documents", headers=head)
    assert r.status_code in (401, 403) or "Annas Brief" not in r.text
    assert client.delete(f"{API}/documents/{mine['id']}", headers=head).status_code in (401, 403, 404)
    login(client, "me")
    for name in ("docs", "system"):
        r = client.post(f"{API}/apps/tokens", json={"app": name, "name": "x"})
        assert r.status_code == 400 and r.json()["code"] == "bad_app"
    assert set(client.get(f"{API}/apps").json()["env_problems"]) == {"docs", "system"}


# --- 8: a slow or failing ERP ------------------------------------------------------------------------------------

def test_8_after_a_failed_batch_the_rest_is_denied_without_asking(client, erp, monkeypatch):  # noqa: F811
    from app import applink as erp_mod
    monkeypatch.setattr(erp_mod, "MAX_REFS", 2)
    for i in range(9):
        app_upload(client, f"l{i}.txt", f"Lieferschein {i}".encode(), ref=f"PD-{i}")
    erp.mode = "500"
    login(client, "anna")
    n = len(erp.calls)
    assert client.get(f"{API}/documents", params={"owner_app": "erp"}).json()["total"] == 0
    assert len(erp.calls) - n == 1


def test_8_one_question_has_a_time_budget(client, erp, monkeypatch):  # noqa: F811
    from app import applink as erp_mod
    monkeypatch.setattr(erp_mod, "MAX_REFS", 2)
    monkeypatch.setattr(erp_mod, "BUDGET_S", 0.5)
    asked = []

    def slow(app, login_, refs, timeout=erp_mod.TIMEOUT_S, session=None):
        asked.append(timeout)
        time.sleep(0.3)
        return {r: True for r in refs}

    monkeypatch.setattr(erp_mod, "_ask", slow)
    for i in range(9):
        app_upload(client, f"l{i}.txt", f"Lieferschein {i}".encode(), ref=f"PD-{i}")
    login(client, "anna")
    t0 = time.monotonic()
    lst = client.get(f"{API}/documents", params={"owner_app": "erp"}).json()
    assert len(asked) == 2 and lst["total"] == 4  # two batches answered in time, the rest denied
    assert asked[1] <= 0.5 and time.monotonic() - t0 < 2.5


# --- 9: tokens compared in constant time -------------------------------------------------------------------------

def test_9_environment_tokens_are_compared_in_constant_time(client, monkeypatch):
    import hmac
    from app import apps
    monkeypatch.setenv("DOCS_APP_TOKENS", f"erp:{ERP_TOKEN}")
    calls = []
    real = hmac.compare_digest

    def counting(a, b):
        calls.append(1)
        return real(a, b)

    monkeypatch.setattr(hmac, "compare_digest", counting)
    assert apps.looks_like(ERP_TOKEN) and calls
    calls.clear()
    assert not apps.looks_like("erp-env-service-token-01234567890") and calls
    assert apps.token_app(None, ERP_TOKEN) == "erp"


# --- 10: full text in the ERP's documents ------------------------------------------------------------------------

def test_10_a_search_asks_the_erp_beyond_the_first_ranked_page(client, erp, monkeypatch):  # noqa: F811
    from app import documents
    monkeypatch.setattr(documents, "SEARCH_MAX", 4)
    for i in range(8):  # ranked first: short, the word twice; the ERP denies them
        app_upload(client, f"d{i}.txt", f"Kugelventil Kugelventil {i}".encode(), ref=f"PD-D{i}")
    filler = " ".join(f"wort{j}" for j in range(60))
    for i in range(3):  # ranked last; anna may read them
        app_upload(client, f"a{i}.txt", f"Kugelventil {filler} {i}".encode(), ref=f"PD-A{i}")
    erp.allow = {("anna", f"purchase_doc:PD-A{i}") for i in range(3)}
    login(client, "anna")
    lst = client.get(f"{API}/documents", params={"owner_app": "erp", "q": "Kugelventil"}).json()
    assert lst["total"] == 3 and sorted(x["title"] for x in lst["items"]) == ["a0", "a1", "a2"]


# --- 11: uniqueness behind check-then-insert ---------------------------------------------------------------------

def test_11_one_space_per_app_held_by_the_database(client, erp, monkeypatch):  # noqa: F811
    from sqlalchemy.exc import IntegrityError
    from app import apps, auth, db
    sid = _erp_space(client)
    with db.SessionLocal() as s:
        s.add(auth.Space(name="ERP", kind="app"))
        with pytest.raises(IntegrityError):
            s.commit()
    found = iter([None])  # two first uploads at once: this one did not see the other's space yet
    real = apps.find_space
    monkeypatch.setattr(apps, "find_space", lambda session, app: next(found, None) or real(session, app))
    with db.SessionLocal() as s:
        assert apps.app_space(s, "erp") == sid


def test_11_new_versions_get_distinct_numbers(client, erp):  # noqa: F811
    from sqlalchemy.exc import IntegrityError
    from app import db, filing, models as m
    d = app_upload(client, "v.txt", b"Version eins", ref="PD-V").json()
    with db.SessionLocal() as a, db.SessionLocal() as b:
        stale = a.get(m.Document, d["id"])
        assert [f.version for f in stale.files if f.role == "main"] == [1]  # this request read the versions …
        filing.add_version(b, b.get(m.Document, d["id"]), b"Version zwei", "v2.txt", "text/plain", "app:erp")
        b.commit()  # … another stored one meanwhile
        f = filing.add_version(a, stale, b"Version drei", "v3.txt", "text/plain", "app:erp")
        a.commit()
        assert f.version == 3
    with db.SessionLocal() as s:
        versions = sorted(x.version for x in s.query(m.StoredFile).filter_by(document_id=d["id"], role="main"))
        assert versions == [1, 2, 3]
        one = s.query(m.StoredFile).filter_by(document_id=d["id"], version=3, role="main").one()
        s.add(m.StoredFile(document_id=d["id"], role="main", version=3, filename="x", content_type="text/plain", size_bytes=1,
                           sha256="0" * 64, storage_key=one.storage_key))
        with pytest.raises(IntegrityError):
            s.commit()


def test_11_a_retried_upload_in_parallel_is_stored_once(client, erp, monkeypatch):  # noqa: F811
    from app import db, filing, models as m
    from app.commands import CommandError
    space = _erp_space(client)
    real = filing.duplicate_of
    barrier = threading.Barrier(2, timeout=1.5)

    def checked_together(*a, **k):  # both uploads have looked for the file before either stores it
        out = real(*a, **k)
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            pass
        return out

    monkeypatch.setattr(filing, "duplicate_of", checked_together)
    results: list[str] = []

    def upload():
        with db.SessionLocal() as s:
            try:
                filing.add_document(s, b"Lieferschein 99 doppelt", "doppelt.txt", "text/plain", "app:erp", source="api",
                                    space_id=space, owner_app="erp", external_ref={"app": "erp", "kind": "purchase_doc", "id": "PD-99"})
                s.commit()
                results.append("stored")
            except CommandError as exc:
                s.rollback()
                results.append(exc.code or "")

    threads = [threading.Thread(target=upload) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert sorted(results) == ["duplicate", "stored"]
    with db.SessionLocal() as s:
        assert s.query(m.Document).filter_by(owner_app="erp", ext_id="PD-99").count() == 1


def test_11_startup_mends_what_older_versions_let_in(client, erp):  # noqa: F811
    from sqlalchemy import text
    from app import auth, db, models as m
    sid = _erp_space(client)
    d = app_upload(client, "v.txt", b"Version eins", ref="PD-V").json()
    client.post(f"{API}/documents/{d['id']}/versions-base64", json={"filename": "v2.txt", "content_base64": b64(b"Version zwei"),
                                                                     "content_type": "text/plain"}, headers=APP_H)
    with db.engine.begin() as conn:
        for name, _, _ in db.UNIQUE_INDEXES:
            conn.execute(text(f"DROP INDEX {name}"))
    with db.SessionLocal() as s:
        twin = auth.Space(name="ERP", kind="app")
        s.add(twin)
        s.flush()
        s.get(m.Document, d["id"]).space_id = twin.id
        for f in s.query(m.StoredFile).filter_by(document_id=d["id"], role="main"):
            f.version = 1
        s.commit()
    db._unique_indexes(db.engine)
    with db.SessionLocal() as s:
        kept = [x.id for x in s.query(auth.Space).filter_by(kind="app")]
        assert len(kept) == 1 and kept[0] in (sid, twin.id) and s.get(m.Document, d["id"]).space_id == kept[0]
        assert sorted(f.version for f in s.query(m.StoredFile).filter_by(document_id=d["id"], role="main")) == [1, 2]
