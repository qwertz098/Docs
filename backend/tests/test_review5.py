"""Fifth review: regressions for its findings (numbers as in the review)."""
import json

from sqlalchemy import func, select

from conftest import pdf_with_text
from test_core import API, upload


def _object_with_cost(client, category: str = "water") -> dict:
    kind = next(k for k in client.get(f"{API}/object-kinds").json()["items"] if k["code"] == "property")
    cats = [{"key": c["key"], "name": c["name"], "match": c["match"]} for c in kind["categories"]]
    assert client.post(f"{API}/object-kinds", json={"id": kind["id"], "name": kind["name"], "reference": "area",
                                                    "categories": [*cats, {"name": "Garden", "match": "gaertnerei"}]}).status_code == 200
    flat = client.post(f"{API}/objects", json={"name": "Ferienwohnung", "kind_id": kind["id"]}).json()
    d = upload(client, "w.pdf", pdf_with_text("Wasser Abrechnung 2025 Betrag 100,00 EUR"))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 100})
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Ferienwohnung", "todo"]})
    cost = client.get(f"{API}/objects/{flat['id']}").json()["costs"][0]
    assert client.post(f"{API}/object-costs/{cost['id']}", json={"category": category, "state": "confirmed"}).status_code == 200
    return flat


def _started_install(tmp_path, monkeypatch):
    """A second installation that has been started once (as `docker compose up` does) before the restore."""
    from app import db
    from app.config import settings
    from app.main import create_app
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
    create_app(url, jobs=False)


def _backup(client, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCS_BACKUP_DIR", str(tmp_path / "backups"))
    return tmp_path / "backups" / client.post(f"{API}/backups", json={"label": ""}).json()["name"]


def test_1_restore_into_started_install_keeps_objects_and_costs(client, tmp_path, monkeypatch):
    from app import db, importer, models as m, objects, workflows
    flat = _object_with_cost(client, "garden")
    with db.SessionLocal() as s:
        counts = {"tags": s.scalar(select(func.count()).select_from(m.Tag)), "workflows": s.scalar(select(func.count()).select_from(workflows.Workflow)),
                  "views": s.scalar(select(func.count()).select_from(m.View)), "types": s.scalar(select(func.count()).select_from(m.DocType))}
        s.execute(m.Tag.__table__.update().where(m.Tag.name == "todo").values(color="#123456"))
        s.commit()
    root = _backup(client, tmp_path, monkeypatch)
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert res.errors == [] and res.new == 1, res
    with db.SessionLocal() as s:
        o = s.get(objects.Obj, flat["id"])
        assert o is not None, "the object came back"
        kind = s.get(objects.ObjectKind, o.kind_id)
        assert kind.code == "property" and "garden" in {c["key"] for c in kind.categories}  # the category its cost names
        cost = s.scalars(select(objects.ObjectCost).where(objects.ObjectCost.object_id == o.id)).one()
        assert (cost.state, cost.category, float(cost.amount)) == ("confirmed", "garden", 100.0)
        assert s.get(m.Tag, o.tag_id).name == "Ferienwohnung"
        # built-in rows are matched, not doubled: one "todo" (with the colour of the set), no second workflow template
        todo = list(s.scalars(select(m.Tag).where(m.Tag.name == "todo")))
        assert len(todo) == 1 and todo[0].color == "#123456"
        assert {"tags": s.scalar(select(func.count()).select_from(m.Tag)), "workflows": s.scalar(select(func.count()).select_from(workflows.Workflow)),
                "views": s.scalar(select(func.count()).select_from(m.View)), "types": s.scalar(select(func.count()).select_from(m.DocType))} == counts
        doc = s.scalars(select(m.Document)).one()
        assert {t.name for t in doc.tags} == {"Ferienwohnung", "todo"}


def test_1_restore_names_rows_it_could_not_restore(client, tmp_path, monkeypatch):
    from app import db, importer
    _object_with_cost(client)
    root = _backup(client, tmp_path, monkeypatch)
    f = root / "data" / "docs_object.json"
    data = json.loads(f.read_text())
    data["rows"][0][data["columns"].index("space_id")] = "00000000-0000-4000-8000-000000000000"  # a space the set does not hold
    f.write_text(json.dumps(data))
    _started_install(tmp_path, monkeypatch)
    with db.SessionLocal() as s:
        res = importer.run(s, importer.DocsBackup(root), keep_ids=True)
    assert any(e.startswith("docs_object ") for e in res.errors), res.errors
    assert any(e.startswith("object_cost ") for e in res.errors), res.errors  # and what hangs on it
