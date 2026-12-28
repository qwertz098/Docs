"""The statistics page (owner 2026-12-28: „Mir gefällt auch das Statistik-Dashboard.“): stats.overview counts only the
documents the person may read, per space and range of years; amounts stay per currency (a credit note negative, a
payment reminder not at all); a parent tag counts the documents of the tags below it once; links of the page are the
list's filters, so the list finds the same documents (due_from / due_to are new list filters)."""
from datetime import date, datetime, timedelta, timezone

import pytest

from test_core import API
from test_security import _agent_token, _users, login


@pytest.fixture(autouse=True)
def _fresh():
    from app import stats
    stats._CACHE.clear()
    stats._FILES.clear()
    yield
    stats._CACHE.clear()
    stats._FILES.clear()


def _space_of(user_id: str | None = None) -> str:
    from app import auth, db
    with db.SessionLocal() as s:
        u = auth.user_of(s, user_id) if user_id else auth.seed(s)
        return auth.personal_space(s, u).id


def _add(space: str, title: str, *, doc_date=None, added=None, amount=None, currency=None, doc_type=None, correspondent=None,
         tags=(), due=None, status="filed", size=1000, text_source=None, deleted=False) -> str:
    from sqlalchemy import select

    from app import db
    from app import models as m
    with db.SessionLocal() as s:
        d = m.Document(space_id=space, title=title, status=status, doc_date=doc_date, amount=amount, currency=currency, due_date=due,
                       text_source=text_source, created_at=added or datetime(2026, 3, 1, tzinfo=timezone.utc))
        if doc_type:
            d.doc_type_id = s.scalars(select(m.DocType.id).where(m.DocType.code == doc_type)).one()
        if correspondent:
            c = s.scalars(select(m.Correspondent).where(m.Correspondent.name == correspondent)).first() or m.Correspondent(name=correspondent)
            s.add(c)
            s.flush()
            d.correspondent_id = c.id
        if deleted:
            d.deleted_at = datetime.now(timezone.utc)
        s.add(d)
        s.flush()
        for t in tags:
            kind = "status" if t in ("unpaid", "paid", "todo") else "label"
            *parents, name = t.split("/")
            parent_id = None
            for pn in parents:
                p = s.scalars(select(m.Tag).where(m.Tag.name == pn, m.Tag.kind == "label")).first()
                if p is None:
                    p = m.Tag(name=pn, kind="label", parent_id=parent_id)
                    s.add(p)
                    s.flush()
                parent_id = p.id
            tag = s.scalars(select(m.Tag).where(m.Tag.name == name, m.Tag.kind == kind)).first()
            if tag is None:
                tag = m.Tag(name=name, kind=kind, parent_id=parent_id)
                s.add(tag)
                s.flush()
            s.add(m.DocumentTag(document_id=d.id, tag_id=tag.id))
        s.add(m.StoredFile(document_id=d.id, role="main", filename=f"{title}.pdf", content_type="application/pdf", size_bytes=size,
                           sha256="0" * 64, storage_key=f"k/{d.id}"))
        s.add(m.StoredFile(document_id=d.id, role="derived", filename="thumb.png", content_type="image/png", size_bytes=99999,
                           sha256="1" * 64, storage_key=f"t/{d.id}"))
        s.commit()
        return d.id


def _stats(client, **params):
    r = client.get(f"{API}/stats", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def _ids(client, **params) -> set[str]:
    r = client.get(f"{API}/documents", params={"limit": 500, **params})
    assert r.status_code == 200, r.text
    return {d["id"] for d in r.json()["items"]}


def test_counts_periods_types_correspondents_and_list_links(client):
    sp = _space_of()
    _add(sp, "a", doc_date=date(2025, 1, 5), added=datetime(2025, 2, 1, tzinfo=timezone.utc), doc_type="invoice", correspondent="Stadtwerke")
    _add(sp, "b", doc_date=date(2025, 1, 20), added=datetime(2026, 1, 3, tzinfo=timezone.utc), doc_type="invoice", correspondent="Stadtwerke")
    _add(sp, "c", doc_date=date(2026, 6, 1), added=datetime(2026, 6, 2, tzinfo=timezone.utc), doc_type="letter", correspondent="HUK")
    _add(sp, "d", added=datetime(2026, 7, 1, tzinfo=timezone.utc))  # no date, no type
    _add(sp, "gone", doc_date=date(2025, 1, 1), doc_type="invoice", deleted=True)  # the trash counts nowhere
    st = _stats(client)
    assert st["total"] == 4 and st["undated"] == 1
    assert (st["year_from"], st["year_to"], st["period"]) == (2025, 2026, "month") and len(st["per_period"]) == 24
    jan = next(x for x in st["per_period"] if x["period"] == "2025-01")
    assert (jan["dated"], jan["added"]) == (2, 0)
    assert next(x for x in st["per_period"] if x["period"] == "2026-01")["added"] == 1
    assert [(t["code"], t["count"]) for t in st["types"]] == [("invoice", 2), ("letter", 1)] and st["untyped"] == 1
    assert [(c["name"], c["count"]) for c in st["correspondents"]] == [("Stadtwerke", 2), ("HUK", 1)] and st["no_correspondent"] == 1
    # the links of the page are list filters: the list finds the same documents
    assert len(_ids(client, date_from="2025-01-01", date_to="2025-01-31")) == jan["dated"]
    assert len(_ids(client, added_from="2026-01-01", added_to="2026-01-31")) == 1
    assert len(_ids(client, doc_types=["invoice"])) == 2 and len(_ids(client, correspondents=["Stadtwerke"])) == 2
    # a range of years: by document date; undated documents drop out (as in the list's date filter)
    st = _stats(client, year_from=2026, year_to=2026)
    assert st["total"] == 1 and [t["code"] for t in st["types"]] == ["letter"] and len(st["per_period"]) == 12
    assert client.get(f"{API}/stats", params={"year_from": 2027, "year_to": 2026}).json()["code"] == "bad_range"
    # more than three years: per year
    _add(sp, "old", doc_date=date(2019, 3, 3), added=datetime(2019, 3, 4, tzinfo=timezone.utc))
    st = _stats(client)
    assert st["period"] == "year" and [x["period"] for x in st["per_period"]] == [str(y) for y in range(2019, 2027)]
    assert st["years"] == list(range(2019, 2027))


def test_amounts_per_currency_credit_notes_negative_reminders_left_out(client):
    sp = _space_of()
    _add(sp, "inv1", doc_date=date(2026, 2, 1), amount=100, currency="EUR", doc_type="invoice")
    _add(sp, "inv2", doc_date=date(2026, 2, 9), amount=50.5, currency="EUR", doc_type="invoice")
    _add(sp, "cn", doc_date=date(2026, 2, 10), amount=20, currency="EUR", doc_type="credit_note")
    _add(sp, "cn-neg", doc_date=date(2026, 3, 1), amount=-5, currency="EUR", doc_type="credit_note")  # already negative: stays -5
    _add(sp, "rem", doc_date=date(2026, 2, 20), amount=100, currency="EUR", doc_type="reminder")  # repeats inv1
    _add(sp, "chf", doc_date=date(2026, 2, 3), amount=80, currency="CHF", doc_type="invoice")
    _add(sp, "nocur", doc_date=date(2026, 2, 3), amount=999)  # without a currency: in no sum
    st = _stats(client, year_from=2026, year_to=2026)
    by = {a["currency"]: a for a in st["amounts"]}
    assert set(by) == {"EUR", "CHF"}
    assert by["EUR"]["total"] == pytest.approx(125.5) and by["EUR"]["count"] == 4
    feb = next(x for x in by["EUR"]["periods"] if x["period"] == "2026-02")
    assert feb["total"] == pytest.approx(130.5) and feb["credits"] == pytest.approx(-20) and feb["count"] == 3
    assert by["EUR"]["years"] == [{"period": "2026", "total": 125.5, "credits": -25.0, "count": 4}]
    assert by["CHF"]["total"] == 80 and by["CHF"]["count"] == 1  # never added to the euros
    # the link of a currency: the list in that currency
    assert len(_ids(client, currency="CHF")) == 1


def test_tags_count_the_tags_below_once_and_due_stack_storage_text(client):
    sp = _space_of()
    today = date.today()
    now = datetime.now(timezone.utc)
    _add(sp, "1", tags=["Haus/Strom"], due=today + timedelta(days=10), text_source="textlayer", size=100)
    _add(sp, "2", tags=["Haus/Strom", "Haus/Gas"], due=today + timedelta(days=60), text_source="ai_ocr", size=200)
    _add(sp, "3", tags=["Haus", "Haus/Gas", "unpaid"], due=today - timedelta(days=3), text_source="ocr", size=300)
    _add(sp, "4", tags=["Auto"], due=today + timedelta(days=200), status="inbox", added=now - timedelta(days=2), size=400)
    _add(sp, "5", status="inbox", added=now - timedelta(days=40), size=500)
    _add(sp, "6", status="inbox", added=now - timedelta(days=400), size=600)
    st = _stats(client)
    tags = {t["path"]: t for t in st["tags"]}
    assert tags["Haus"]["count"] == 3 and tags["Haus"]["own"] == 1 and tags["Haus"]["below"] == 2  # each document once
    assert tags["Haus › Strom"]["count"] == 2 and tags["Haus › Gas"]["count"] == 2 and tags["Auto"]["count"] == 1
    assert "unpaid" not in {t["name"] for t in st["tags"]}  # status tags are not labels
    assert [t["name"] for t in st["tags"]][0] == "Haus"
    assert len(_ids(client, tags=["Haus"])) == 3  # the list's tag filter takes the tags below too
    assert st["due"] == {"next30": 1, "next90": 2, "overdue_unpaid": 1}
    assert len(_ids(client, due_from=today.isoformat(), due_to=(today + timedelta(days=90)).isoformat())) == 2
    assert len(_ids(client, tags=["unpaid"], due_to=(today - timedelta(days=1)).isoformat())) == 1
    assert st["stack"]["size"] == 3 and st["stack"]["ages"] == {"week": 1, "month": 0, "quarter": 1, "older": 1}
    assert 399 <= st["stack"]["oldest_days"] <= 401
    assert st["storage"] == {"bytes": 2100, "files": 6, "documents": 6}  # previews do not count
    assert st["text_sources"]["ai_ocr"] == 1 and st["text_sources"]["none"] == 3


def test_recognition_from_learned_counts(client):
    from app import db, learned
    sp = _space_of()
    st = _stats(client)
    assert st["recognition"] == {"used": 0, "corrected": 0, "accepted_share": None}
    with db.SessionLocal() as s:
        learned._save(s, sp, {"used": {"tag:x": {"n": 8, "last": "2026-01-01"}, "correspondent:y": {"n": 2}}, "corrected": {"tag:x": 1}})
        learned._save(s, "elsewhere", {"used": {"tag:z": {"n": 50}}, "corrected": {"tag:z": 50}})  # a space nobody reads here
        s.commit()
    st = _stats(client)
    assert st["recognition"] == {"used": 10, "corrected": 1, "accepted_share": 0.9}


def test_only_what_the_person_may_read(client, monkeypatch):
    me, bob = _users(client, monkeypatch)
    mine, bobs = _space_of(me), _space_of(bob)
    _add(mine, "mine", doc_date=date(2026, 1, 1), amount=10, currency="EUR", doc_type="invoice", correspondent="Geheim GmbH", tags=["Privat"])
    _add(bobs, "bob1", doc_date=date(2026, 1, 1), amount=7, currency="USD", doc_type="letter", correspondent="Bobs Bank")
    _add(bobs, "bob2", status="inbox")
    login(client, "bob")
    st = _stats(client)
    assert st["total"] == 2 and st["stack"]["size"] == 1
    assert [c["name"] for c in st["correspondents"]] == ["Bobs Bank"] and st["tags"] == []
    assert [a["currency"] for a in st["amounts"]] == ["USD"]
    assert st["storage"]["documents"] == 2
    # another person's space: nothing, not an error that tells it exists
    st = _stats(client, space_id=mine)
    assert st["total"] == 0 and st["amounts"] == [] and st["storage"]["bytes"] == 0 and st["stack"]["size"] == 0
    # the administrator reads their own documents only too (no right on bob's personal space)
    login(client, "me")
    st = _stats(client)
    assert [c["name"] for c in st["correspondents"]] == ["Geheim GmbH"] and st["total"] == 1
    assert _stats(client, space_id=mine)["total"] == 1
    # an agent of bob sees what bob sees
    client.cookies.clear()
    r = client.get(f"{API}/stats", headers=_agent_token(bob))
    assert r.status_code == 200 and r.json()["total"] == 2


def test_a_slow_answer_is_kept_briefly_per_person(client, monkeypatch):
    from app import stats
    sp = _space_of()
    _add(sp, "a", doc_date=date(2026, 1, 1))
    monkeypatch.setattr(stats, "SLOW_SECONDS", 0)  # every answer counts as slow
    assert _stats(client)["total"] == 1
    _add(sp, "b", doc_date=date(2026, 1, 2))
    assert _stats(client)["total"] == 1  # kept
    assert _stats(client, year_from=2026)["total"] == 2  # other filters: counted afresh
    monkeypatch.setattr(stats, "SLOW_SECONDS", 10)
    stats._CACHE.clear()
    assert _stats(client)["total"] == 2
