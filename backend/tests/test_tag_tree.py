"""Tag hierarchy (owner 2026-12-14: „… der Tag-Hierarchie“): a filter on a tag also finds the documents of the tags below
it (list, search, views, view counts, negated filters; tags_exact for the tag alone), a tag is put under another one
with tag.update (no circle, not under itself, at most 5 levels, status tags stay at the top), deleting a tag moves the
tags below it up, merging keeps the tree whole, and backup, restore and import keep the tree."""
import json
import shutil

import pytest

from test_core import API, upload
from test_security import _agent_token, _users, login


def _tags(client) -> dict[str, dict]:
    return {t["name"]: t for t in client.get(f"{API}/tags").json()["items"]}


def _new(client, name: str, parent: dict | None = None, **extra) -> dict:
    r = client.post(f"{API}/tags", json={"name": name, **({"parent_id": parent["id"]} if parent else {}), **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _move(client, tag: dict, parent: dict | str | None):
    pid = parent["id"] if isinstance(parent, dict) else ("" if parent is None else parent)
    return client.patch(f"{API}/tags/{tag['id']}", json={"id": tag["id"], "parent_id": pid})


def _doc(client, title: str, *tags: str) -> dict:
    d = upload(client, f"{title}.txt", f"{title} Brief".encode(), "text/plain")
    if tags:
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": list(tags)})
    return d


def _titles(client, **params) -> set[str]:
    r = client.get(f"{API}/documents", params={"limit": 50, **params})
    assert r.status_code == 200, r.text
    return {d["title"].removesuffix(".txt") for d in r.json()["items"]}


@pytest.fixture()
def tree(client):
    """Haus › Strom › Zähler, Haus › Wasser, Auto (invented)."""
    haus = _new(client, "Haus")
    strom = _new(client, "Strom", haus)
    zaehler = _new(client, "Zähler", strom)
    wasser = _new(client, "Wasser", haus)
    auto = _new(client, "Auto")
    for title, tags in (("Hausrat", ["Haus"]), ("Abschlag", ["Strom"]), ("Ablesung", ["Zähler", "Strom"]), ("Wasserrechnung", ["Wasser"]),
                        ("Werkstatt", ["Auto"]), ("Carport", ["Auto", "Haus"])):
        _doc(client, title, *tags)
    return {"Haus": haus, "Strom": strom, "Zähler": zaehler, "Wasser": wasser, "Auto": auto}


def test_a_filter_on_a_parent_finds_the_documents_of_the_tags_below(client, tree):
    every_house = {"Hausrat", "Abschlag", "Ablesung", "Wasserrechnung", "Carport"}
    assert _titles(client, tags=["Haus"]) == every_house
    assert _titles(client, tag="haus") == every_house  # any letter case, the single key of the views that come with Docs
    assert _titles(client, tags=["Strom"]) == {"Abschlag", "Ablesung"}
    assert _titles(client, tags=["Haus", "Auto"]) == {"Carport"}  # all of them: each with its own subtree
    assert _titles(client, tags_any=["Zähler", "Auto"]) == {"Ablesung", "Werkstatt", "Carport"}
    assert _titles(client, tags_not=["Haus"]) == {"Werkstatt"}  # none of them: the tags below are excluded too
    # only the tag itself
    assert _titles(client, tags=["Haus"], tags_exact=True) == {"Hausrat", "Carport"}
    assert _titles(client, tags_not=["Haus"], tags_exact=True) == {"Abschlag", "Ablesung", "Wasserrechnung", "Werkstatt"}
    assert _titles(client, tags=["Unbekannt"]) == set() and len(_titles(client, tags_not=["Unbekannt"])) == 6
    # the full-text search ranks only among the filtered documents
    assert _titles(client, q="Brief", tags=["Strom"], mode="words") == {"Abschlag", "Ablesung"}
    # counts: the tag itself, and with the tags below (each document once), and the path from the top
    tags = _tags(client)
    assert (tags["Haus"]["count"], tags["Haus"]["count_tree"]) == (2, 5)
    assert (tags["Strom"]["count"], tags["Strom"]["count_tree"]) == (2, 2)  # "Ablesung" carries Strom and Zähler: once
    assert (tags["Zähler"]["count"], tags["Zähler"]["count_tree"]) == (1, 1)
    assert tags["Zähler"]["path"] == "Haus › Strom › Zähler" and tags["Zähler"]["parent_id"] == tree["Strom"]["id"]
    assert tags["todo"]["path"] == "todo" and tags["todo"]["count_tree"] == 0


def test_views_view_counts_and_batches_use_the_tree(client, tree):
    v = client.post(f"{API}/views", json={"name": "Haus", "query": {"tags": ["Haus"]}}).json()
    assert next(x for x in client.get(f"{API}/views").json()["items"] if x["id"] == v["id"])["count"] == 5
    exact = client.post(f"{API}/views", json={"name": "Nur Haus", "query": {"tags": ["Haus"], "tags_exact": True}}).json()
    assert exact["query"] == {"tags": ["Haus"], "tags_exact": True}
    assert next(x for x in client.get(f"{API}/views").json()["items"] if x["id"] == exact["id"])["count"] == 2
    # a batch over "every match of the filter" takes the same documents
    r = client.post(f"{API}/documents/batch", json={"filter": {"tags": ["Strom"]}, "actions": [{"type": "tag", "add": ["important"]}]})
    assert r.status_code == 200, r.text
    assert _titles(client, tags=["important"]) == {"Abschlag", "Ablesung"}


def test_putting_a_tag_under_another_is_checked(client, tree):
    haus, zaehler, auto = tree["Haus"], tree["Zähler"], tree["Auto"]
    r = _move(client, haus, haus)
    assert r.status_code == 400 and r.json()["code"] == "tag_parent_self"
    r = _move(client, haus, zaehler)  # under a tag below it: a circle
    assert r.status_code == 400 and r.json()["code"] == "tag_cycle"
    r = _move(client, auto, "no-such-tag")
    assert r.status_code == 404 and r.json()["code"] == "tag_parent_not_found"
    todo = _tags(client)["todo"]
    for r in (_move(client, auto, todo), _move(client, todo, haus)):
        assert r.status_code == 400 and r.json()["code"] == "tag_parent_status"
    # at most 5 levels: Haus › Strom › Zähler › Stand › Tag is fine, one more is refused (also when a subtree moves)
    stand = _new(client, "Stand", zaehler)
    tag5 = _new(client, "Tag", stand)
    r = client.post(f"{API}/tags", json={"name": "Stunde", "parent_id": tag5["id"]})
    assert r.status_code == 400 and r.json()["code"] == "tag_too_deep"
    r = _move(client, haus, auto)  # Auto › Haus › … would be 6 levels
    assert r.status_code == 400 and r.json()["code"] == "tag_too_deep"
    # no two tags of the same name under one parent
    other = _new(client, "Strom", auto)
    r = _move(client, other, haus)
    assert r.status_code == 409 and r.json()["code"] == "tag_exists"
    r = client.patch(f"{API}/tags/{tree['Wasser']['id']}", json={"id": tree["Wasser"]["id"], "name": "Strom"})
    assert r.status_code == 409 and r.json()["code"] == "tag_exists"
    # a move that works; "" moves it to the top level; leaving parent_id out keeps it where it is
    r = _move(client, zaehler, auto)
    assert r.status_code == 200 and r.json()["parent_id"] == auto["id"]
    assert _titles(client, tags=["Auto"]) == {"Werkstatt", "Carport", "Ablesung"}
    assert _titles(client, tags=["Strom"]) == {"Abschlag", "Ablesung"}  # Ablesung also carries Strom itself
    r = client.patch(f"{API}/tags/{zaehler['id']}", json={"id": zaehler["id"], "color": "#123456"})
    assert r.json()["parent_id"] == auto["id"]
    assert _move(client, zaehler, None).json()["parent_id"] is None
    assert _tags(client)["Zähler"]["path"] == "Zähler"


def test_deleting_a_tag_moves_the_tags_below_up_and_merging_keeps_the_tree(client, tree):
    haus, strom = tree["Haus"], tree["Strom"]
    assert client.delete(f"{API}/tags/{strom['id']}").status_code == 200
    tags = _tags(client)
    assert "Strom" not in tags and tags["Zähler"]["parent_id"] == haus["id"]  # to the grandparent
    assert _titles(client, tags=["Haus"]) == {"Hausrat", "Ablesung", "Wasserrechnung", "Carport"}  # Abschlag only had Strom
    assert client.delete(f"{API}/tags/{haus['id']}").status_code == 200
    tags = _tags(client)
    assert tags["Zähler"]["parent_id"] is None and tags["Wasser"]["parent_id"] is None  # to the top level
    # a name already taken under the grandparent: that tag goes to the top level instead
    a = _new(client, "A")
    b = _new(client, "B", a)
    _new(client, "Kind", a)
    _new(client, "Kind", b)
    assert client.delete(f"{API}/tags/{b['id']}").status_code == 200
    kids = [t for t in client.get(f"{API}/tags").json()["items"] if t["name"] == "Kind"]
    assert sorted(t["parent_id"] or "" for t in kids) == sorted(["", a["id"]])
    # merging a tag into one below it: the one that stays takes its place, no circle
    x = _new(client, "X")
    y = _new(client, "Y", x)
    z = _new(client, "Z", x)
    r = client.post(f"{API}/tags/{x['id']}/merge", json={"id": x["id"], "into": y["id"]})
    assert r.status_code == 200, r.text
    tags = _tags(client)
    assert "X" not in tags and tags["Y"]["parent_id"] is None and tags["Z"]["parent_id"] == y["id"]
    assert client.patch(f"{API}/tags/{z['id']}", json={"id": z["id"], "parent_id": z["id"]}).json()["code"] == "tag_parent_self"


def test_a_circle_in_the_data_does_not_hang_the_list(client, tree):
    """A circle can only come from outside (an old restore, a database edited by hand): lists and counts still answer."""
    from app import db
    from app import models as m
    with db.SessionLocal() as s:
        s.get(m.Tag, tree["Haus"]["id"]).parent_id = tree["Zähler"]["id"]
        s.commit()
    assert _titles(client, tags=["Strom"]) == {"Hausrat", "Abschlag", "Ablesung", "Wasserrechnung", "Carport"}
    tags = _tags(client)
    assert tags["Haus"]["count_tree"] == 5 and tags["Haus"]["path"].endswith("Haus")


def test_agents_put_tags_under_others_with_tag_update(client, monkeypatch):
    me, _bob = _users(client, monkeypatch)
    login(client, "me")
    parent = _new(client, "Versicherung")
    child = _new(client, "Kfz-Versicherung")
    agent = _agent_token(me)
    client.cookies.clear()
    r = client.patch(f"{API}/tags/{child['id']}", json={"id": child["id"], "parent_id": parent["id"]}, headers=agent)
    assert r.status_code == 200 and r.json()["parent_id"] == parent["id"], r.text
    r = client.patch(f"{API}/tags/{parent['id']}", json={"id": parent["id"], "parent_id": child["id"]}, headers=agent)
    assert r.status_code == 400 and r.json()["code"] == "tag_cycle"


def test_tag_tools_describe_the_tree():
    from app import api, main  # noqa: F401  (registers every command)
    from app.commands import REGISTRY
    assert "parent_id" in REGISTRY["tag.update"].input.model_fields
    assert "tags_exact" in REGISTRY["document.list"].input.model_fields
    assert REGISTRY["tag.update"].kind == "write" and REGISTRY["tag.delete"].kind == "propose"


@pytest.mark.parametrize("with_tables", [True, False])
def test_backup_and_restore_keep_the_tree(client, tree, tmp_path, monkeypatch, with_tables):
    """A set with data/ restores the tag table as it was; an older set (docs.json only) puts the tags back under their
    parents by name, also a parent nobody's document carries."""
    from app import db, importer
    from app.config import settings
    _new(client, "Leer", tree["Auto"])  # a tag without documents under a tag
    empty_parent = _new(client, "Ordnung")
    _new(client, "Unterordnung", empty_parent)
    client.post(f"{API}/documents/{_doc(client, 'Sortiert')['id']}/tags", json={"add": ["Unterordnung"]})
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    root = tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]
    meta = json.loads((root / "docs.json").read_text())
    by_id = {t["id"]: t for t in meta["tags"]}
    assert by_id[tree["Zähler"]["id"]]["parent_id"] == tree["Strom"]["id"]
    if not with_tables:
        shutil.rmtree(root / "data")
    db.engine.dispose()
    other = tmp_path / "other"
    monkeypatch.setattr(settings, "data_dir", other)
    monkeypatch.setattr(settings, "storage_dir", other / "files")
    if settings.is_sqlite:
        url = f"sqlite:///{other / 'docs.sqlite3'}"
    else:
        from conftest import database_url
        url = database_url(tmp_path)
    monkeypatch.setattr(settings, "database_url", url)
    from app.main import create_app
    create_app(url, jobs=False)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
        assert res.errors == [], res.errors
    tags = _tags(client)
    assert tags["Zähler"]["path"] == "Haus › Strom › Zähler" and tags["Wasser"]["path"] == "Haus › Wasser"
    assert tags["Leer"]["path"] == "Auto › Leer" and tags["Unterordnung"]["path"] == "Ordnung › Unterordnung"
    assert _titles(client, tags=["Haus"]) == {"Hausrat", "Abschlag", "Ablesung", "Wasserrechnung", "Carport"}
    assert _titles(client, tags=["Ordnung"]) == {"Sortiert"}


def test_paperless_nested_tags_are_imported_under_their_parent(client, tmp_path):
    from conftest import pdf_with_text
    from app import db, importer
    root = tmp_path / "paperless"
    root.mkdir()
    (root / "a.pdf").write_bytes(pdf_with_text("Heizung Wartung"))
    (root / "manifest.json").write_text(json.dumps([
        {"model": "documents.tag", "pk": 1, "fields": {"name": "Haus", "color": "#1f6fd1", "match": "", "matching_algorithm": 0, "is_inbox_tag": False}},
        {"model": "documents.tag", "pk": 2, "fields": {"name": "Heizung", "color": "#c62828", "match": "", "matching_algorithm": 0,
                                                         "is_inbox_tag": False, "tn_parent": 1}},
        {"model": "documents.tag", "pk": 3, "fields": {"name": "Wartung", "match": "", "matching_algorithm": 0, "is_inbox_tag": False, "parent": 2}},
        {"model": "documents.tag", "pk": 4, "fields": {"name": "Kreis", "match": "", "matching_algorithm": 0, "is_inbox_tag": False, "parent": 5}},
        {"model": "documents.tag", "pk": 5, "fields": {"name": "Lauf", "match": "", "matching_algorithm": 0, "is_inbox_tag": False, "parent": 4}},
        {"model": "documents.document", "pk": 10, "fields": {"title": "Wartung", "content": "Heizung Wartung", "created": "2026-03-01",
         "tags": [3, 4], "mime_type": "application/pdf", "original_filename": "a.pdf"}, "__exported_file_name__": "a.pdf"},
    ]))
    with db.SessionLocal() as s:
        r = importer.run(s, importer.PaperlessExport(root))
    assert (r.new, r.errors) == (1, [])
    tags = _tags(client)
    assert tags["Wartung"]["path"] == "Haus › Heizung › Wartung" and tags["Heizung"]["color"] == "#c62828"
    # a circle in the source is broken once: one of the two stays at the top
    assert {tags["Kreis"]["path"], tags["Lauf"]["path"]} in ({"Lauf › Kreis", "Lauf"}, {"Kreis › Lauf", "Kreis"})
    assert _titles(client, tags=["Haus"]) == {"Wartung"}
