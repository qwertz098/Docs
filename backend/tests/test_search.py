"""Full text (paperless comparison #1): the same body and the same rules on SQLite (FTS5) and PostgreSQL (maintained
tsvector, GIN index, unaccent): every word, the last one as a prefix, phrases in quotes, accents and punctuation do not
matter, best hits first, plain snippets; ranked only among what the caller may read (no count, no snippet of another
space); schema step 4 and the backfill can run again."""
from sqlalchemy import text

from test_core import API, upload
from test_groups import login


def add(client, name, body, title=None):
    d = upload(client, f"{name}.txt", body.encode(), "text/plain")
    if title:
        client.patch(f"{API}/documents/{d['id']}", json={"title": title})
    return d["id"]


def ids(client, q, **params):
    r = client.get(f"{API}/documents", params={"q": q, "mode": "words", **params})
    assert r.status_code == 200, r.text
    return [x["id"] for x in r.json()["items"]]


def test_words_prefix_phrase_accents_and_punctuation(client):
    a = add(client, "a", "Sehr geehrte Damen und Herren, anbei die Rechnung RE-2025-001 vom 12.03.2025 für Herrn Müller.")
    b = add(client, "b", "Herren Damen geehrte sehr – die Reihenfolge ist anders. Kundennummer 4711, Muller GmbH, Straße 3")
    assert set(ids(client, "rech")) == {a}  # the last word is a prefix
    assert ids(client, "rech kundennummer") == []  # … only the last one
    assert set(ids(client, "kundennummer rech")) == set()  # both words in the same document
    assert set(ids(client, "damen herren")) == {a, b}
    assert ids(client, '"sehr geehrte damen"') == [a]  # a phrase: in this order
    assert set(ids(client, "müller")) == {a, b} and set(ids(client, "MULLER")) == {a, b}  # accents and case do not matter
    assert ids(client, "2025") == [a] and ids(client, "12.03.2025") == [a] and ids(client, "re-2025-001") == [a]
    assert ids(client, '"anbei die"') == [a] and ids(client, '"die anbei"') == []
    assert ids(client, "") != [] and ids(client, '""') != []  # no words: the plain list


def test_best_hits_first_and_the_title_counts_more(client):
    body = add(client, "body", "Allerlei Text. Im Text steht einmal das Wort Heizöl irgendwo zwischen vielen anderen Wörtern. " * 3)
    title = add(client, "title", "Ganz anderer Inhalt ohne das Wort.", title="Heizöl Lieferung")
    assert ids(client, "heizol") == [title, body]


def test_correspondent_tags_note_and_fields_are_found(client):
    d = add(client, "plain", "Nur ein kurzer Brief.")
    client.patch(f"{API}/documents/{d}", json={"correspondent": "Stadtwerke Beispielstadt", "note": "Zählerwechsel im Keller"})
    client.post(f"{API}/documents/{d}/tags", json={"add": ["Ferienhaus"]})
    for q in ("stadtwerke", "ferienhaus", "zahlerwechsel"):
        assert ids(client, q) == [d], q
    client.post(f"{API}/documents/{d}/tags", json={"add": [], "remove": ["Ferienhaus"]})
    assert ids(client, "ferienhaus") == []  # the entry follows every change


def test_snippets_are_plain_and_only_for_the_page(client):
    d = add(client, "long", "Anfang des Briefes. " + "Füllwort " * 80 + "Hier steht die Kündigungsfrist von drei Monaten. " + "Ende " * 40)
    r = client.get(f"{API}/documents", params={"q": "kundigungsfrist", "mode": "words"}).json()
    snip = r["items"][0]["snippet"]
    assert r["total"] == 1 and r["items"][0]["id"] == d
    assert "Kündigungsfrist" in snip and "[" not in snip and "<b>" not in snip and len(snip) < 300


def test_trash_is_searched_in_the_trash_only(client):
    d = add(client, "gone", "Altes Angebot Zeltplane")
    client.delete(f"{API}/documents/{d}")
    assert ids(client, "zeltplane") == []
    assert ids(client, "zeltplane", trash=True) == [d]


def test_ranked_only_among_what_the_person_may_read(client, people, monkeypatch):
    """The best hits of other spaces never push a person's own out, and nothing of them shows (count, snippet)."""
    from app import documents
    monkeypatch.setattr(documents, "SEARCH_MAX", 2)
    login(client, "bob")
    for i in range(3):
        add(client, f"bob{i}", f"Geheimprojekt Walfisch Walfisch Walfisch {i}", title=f"Walfisch {i}")
    login(client, "anna")
    mine = add(client, "anna", "Ein Brief, in dem einmal Walfisch steht.")
    r = client.get(f"{API}/documents", params={"q": "walfisch", "mode": "words"}).json()
    assert r["total"] == 1 and [x["id"] for x in r["items"]] == [mine]
    assert "Geheimprojekt" not in str(r)
    assert client.get(f"{API}/documents", params={"q": "geheimprojekt", "mode": "words"}).json() == {"total": 0, "items": []}
    login(client, "bob")
    assert client.get(f"{API}/documents", params={"q": "walfisch", "mode": "words"}).json()["total"] == 2  # the cap


def test_batch_all_hits_and_ask_use_the_same_ranking(client):
    a = add(client, "a", "Wärmepumpe Wartung")
    add(client, "b", "Gasheizung Wartung")
    r = client.post(f"{API}/documents/batch", json={"filter": {"q": "warmepumpe", "mode": "words"}, "dry_run": True,
                                                     "actions": [{"type": "tag", "add": ["heizung"]}]}).json()
    assert r["total"] == 1 and [x["id"] for x in r["items"]] == [a]


def test_purge_and_update_keep_the_index_tidy(client):
    from app import db, documents, search
    d = add(client, "x", "Einmaliges Wort Quastenflosser")
    client.patch(f"{API}/documents/{d}", json={"title": "Neuer Titel Pfeilschwanz"})
    assert ids(client, "pfeilschwanz") == [d] and ids(client, "quastenflosser") == [d]
    with db.SessionLocal() as s:
        doc = s.get(documents.m.Document, d)
        from datetime import datetime, timedelta, timezone
        doc.deleted_at = datetime.now(timezone.utc) - timedelta(days=400)
        s.commit()
        assert documents.purge_trash(s) == 1
        if s.get_bind().dialect.name == "sqlite":
            assert s.execute(text("SELECT count(*) FROM document_fts_key WHERE document_id = :d"), {"d": d}).scalar() == 0
            assert s.execute(text("SELECT count(*) FROM document_fts WHERE document_id = :d"), {"d": d}).scalar() == 0
        assert search.matching_ids(s, "quastenflosser") == []


def test_step_4_and_the_backfill_run_again(client):
    """Documents from before step 4 (no entry) become searchable through the backfill, in chunks; the step itself can
    run twice without harm."""
    from app import db, search
    a = add(client, "a", "Erste Seeanemone")
    b = add(client, "b", "Zweite Seeanemone")
    with db.engine.begin() as c:
        if c.dialect.name == "sqlite":
            c.execute(text("DELETE FROM document_fts WHERE rowid IN (SELECT k FROM document_fts_key WHERE document_id = :b)"), {"b": b})
            c.execute(text("DELETE FROM document_fts_key WHERE document_id = :b"), {"b": b})
        else:
            c.execute(text("UPDATE document SET search_vector = NULL"))
        search.migrate_step(c)
        search.migrate_step(c)
    assert set(ids(client, "seeanemone")) <= {a}
    with db.SessionLocal() as s:
        assert search.backfill(s, chunk=1) == 1
        while search.backfill(s, chunk=1):
            pass
        assert search.backfill(s) == 0
    assert set(ids(client, "seeanemone")) == {a, b}


def test_old_fts_rows_get_their_keys(client):
    """SQLite before step 4: FTS rows without the key table are mapped, not re-indexed; leftovers of removed documents
    and duplicates go."""
    from app import db, search
    a = add(client, "a", "Leuchtturm am Meer")
    with db.engine.begin() as c:
        if c.dialect.name != "sqlite":
            return
        c.execute(text("DROP TABLE document_fts_key"))
        c.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES ('gone', 'x', 'Leuchtturm')"))
        c.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:a, 'a', 'Leuchtturm doppelt')"), {"a": a})
        search.migrate_step(c)
        assert c.execute(text("SELECT count(*) FROM document_fts")).scalar() == c.execute(text("SELECT count(*) FROM document_fts_key")).scalar()
        assert c.execute(text("SELECT count(*) FROM document_fts_key WHERE document_id = 'gone'")).scalar() == 0
    assert ids(client, "leuchtturm") == [a]


def test_postgresql_without_unaccent_still_ignores_accents(client, monkeypatch):
    """No right to create the extension (or no contrib): the step goes on, accents are removed by Docs."""
    from app import db, search
    if db.engine.dialect.name != "postgresql":
        return
    with db.engine.begin() as c:
        c.execute(text(f"DROP TEXT SEARCH CONFIGURATION {search.CONFIG}"))
        c.execute(text("DROP EXTENSION unaccent"))
        c.execute(text("UPDATE document SET search_vector = NULL"))
    real = search.text
    monkeypatch.setattr(search, "text", lambda sql: real(sql.replace("CREATE EXTENSION IF NOT EXISTS unaccent", "CREATE EXTENSION no_such_extension_here")))
    with db.engine.begin() as c:
        search.migrate_step(c)
    monkeypatch.setattr(search, "text", real)
    with db.SessionLocal() as s:
        assert search.unaccent_on(s) is False
    d = add(client, "x", "Crème brûlée bei Müller")
    assert ids(client, "creme brulee") == [d] and ids(client, "MÜLLER") == [d]


def test_fold_is_the_same_rule_as_the_app():
    """search.fold and the app's lib/highlight.ts fold alike: Latin accents go, other scripts' marks stay."""
    from app import search
    assert search.fold("Crème brûlée, Müller!") == "Creme brulee Muller"
    assert search.fold("がっこう ﬁ RE-2025-001") == "がっこう fi RE 2025 001"
