"""Load test with large collections (not part of the normal tests).

Creates N synthetic documents (realistic text sizes, tags, correspondents, spaces, trash, ERP documents) in an EMPTY
database and measures the main reads through the HTTP API in-process (FastAPI TestClient): document list (default,
filters, sorts), full-text search (common word, rare word, phrase), stack, tasks, views, objects, the Learned page, a
batch preview of 5,000 documents, the backup listing and the start-up time; plus one document change (the index
update of the full text).

    cd backend
    .venv/bin/python scripts/bench_large.py --url sqlite:////tmp/bench/docs.sqlite3 --docs 50000
    .venv/bin/python scripts/bench_large.py --url postgresql://docs:pw@localhost:5432/docsbench --docs 200000 --json out.json

The database is wiped first (SQLite: the file; PostgreSQL: the schema public) – never point it at real data.
`--measure-only` measures an existing benchmark database again (after a code change); `--explain` prints the query
plans of the slowest reads. Delete the database afterwards: 200,000 documents take several GB.
"""
import argparse
import json
import math
import os
import random
import shutil
import statistics
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

API = "/api/v1"
RARE = "Quittungsbelegzwerg"  # in exactly 7 documents
PHRASE = '"sehr geehrte damen"'
COMMON = "rechnung"  # in about a third of the documents (all invoices)

_SYL = ["ab", "an", "be", "ber", "bra", "da", "de", "den", "der", "die", "ein", "el", "en", "er", "ge", "gen", "hal", "hei",
        "ka", "ken", "kun", "la", "lan", "lich", "lung", "ma", "men", "mit", "na", "ne", "nen", "or", "ra", "re", "ren", "sch",
        "se", "sen", "stel", "ster", "tag", "te", "ten", "ter", "tung", "um", "un", "ver", "wa", "we", "zah", "zu", "ung", "keit",
        "heit", "schaft", "mü", "lä", "grö", "fü", "ß"]
_FIX = ["und", "der", "die", "das", "mit", "für", "von", "wir", "Ihnen", "bitte", "Betrag", "Konto", "Vertrag", "Kunde",
        "Nummer", "Datum", "Zahlung", "Leistung", "Zeitraum", "Monat", "Jahr", "Versicherung", "Strom", "Gas", "Wasser",
        "Steuer", "Bescheid", "Mitteilung", "Änderung", "Beitrag", "Gebühr", "Abrechnung", "Zählerstand", "Überweisung"]


def vocabulary(rng: random.Random, n: int = 30000) -> list[str]:
    words = set(_FIX)
    while len(words) < n:
        w = "".join(rng.choice(_SYL) for _ in range(rng.choice((2, 2, 3, 3, 3, 4))))
        words.add(w.capitalize() if rng.random() < 0.3 else w)
    return list(words)


class Corpus:
    """Letters and invoices with a Zipf word distribution; text sizes log-normal around 2.5 KB (a one- or two-page
    letter after OCR), a few long ones (contracts, statements) up to 60 KB."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.words = vocabulary(rng)
        weights = [1 / (i + 1) ** 1.05 for i in range(len(self.words))]
        acc, total = [], 0.0
        for w in weights:
            total += w
            acc.append(total)
        self.cum = acc

    def sentence(self) -> str:
        n = self.rng.randint(6, 18)
        ws = self.rng.choices(self.words, cum_weights=self.cum, k=n)
        return " ".join(ws).capitalize() + self.rng.choice((".", ".", ".", ",", ":"))

    def text(self, sender: str, invoice: bool, rare: bool) -> str:
        size = min(60000, int(self.rng.lognormvariate(math.log(2500), 0.8)))
        head = [sender, f"Musterstraße {self.rng.randint(1, 200)}", f"{self.rng.randint(10000, 99999)} Beispielstadt", "",
                f"Beispielstadt, {self.rng.randint(1, 28)}.{self.rng.randint(1, 12)}.{self.rng.randint(2015, 2026)}", ""]
        if invoice:
            head += [f"Rechnung Nr. RE-{self.rng.randint(100000, 999999)}", f"Kundennummer {self.rng.randint(1000, 99999)}", ""]
        if self.rng.random() < 0.6:
            head.append("Sehr geehrte Damen und Herren,")
        else:
            head.append("Guten Tag,")
        body, length = [], sum(len(x) for x in head)
        while length < size:
            s = self.sentence()
            body.append(s)
            length += len(s) + 1
        if rare:
            body.insert(self.rng.randrange(len(body) + 1), f"Bitte beachten Sie den {RARE} im Anhang.")
        if invoice:
            body.append(f"Gesamtbetrag {self.rng.randint(5, 5000)},{self.rng.randint(10, 99)} EUR. Bitte überweisen Sie bis zum Fälligkeitsdatum.")
        return "\n".join(head) + "\n" + " ".join(body) + "\nMit freundlichen Grüßen\n" + sender


# --- setup --------------------------------------------------------------------------------------------------------

def wipe(url: str) -> None:
    if url.startswith("sqlite:///"):
        p = Path(url.removeprefix("sqlite:///"))
        for suffix in ("", "-wal", "-shm"):
            Path(str(p) + suffix).unlink(missing_ok=True)
        return
    from sqlalchemy import create_engine, text
    eng = create_engine(url)
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        c.execute(text("CREATE SCHEMA public"))
    eng.dispose()


def configure(url: str, data_dir: Path) -> None:
    from app.config import settings
    settings.database_url = url
    settings.data_dir = data_dir
    settings.storage_dir = data_dir / "files"
    settings.secret_key = "bench-secret"
    for key in ("ocr_url", "llm_url", "embed_url", "erp_url", "clamav_host"):
        setattr(settings, key, "")
    settings.ocr = "off"
    os.environ.setdefault("DOCS_ALLOWED_HOSTS", "testserver")
    os.environ.setdefault("DOCS_CONSUME_ROOT", str(data_dir / "consume"))
    from app import auth
    auth.SCRYPT_N = 2 ** 12


def _client(url: str):
    from fastapi.testclient import TestClient
    from app.main import create_app
    return TestClient(create_app(url, jobs=False))


def generate(url: str, n: int, seed: int = 7) -> dict:
    """Fill an empty database; returns the names the measurements use and the phase timings."""
    from sqlalchemy import insert, select
    from app import db, models as m
    from app.auth import Space
    rng = random.Random(seed)
    timings: dict[str, float] = {}
    t0 = time.perf_counter()
    with _client(url) as c:
        me = c.get(f"{API}/me").json()
        firm = c.post(f"{API}/entities", json={"name": "Firma Beispiel GmbH"}).json()
        anna = c.post(f"{API}/users", json={"name": "Anna Schmidt", "login": "anna", "password": "anna-secret-pw"}).json()
        c.post(f"{API}/users", json={"id": me["id"], "name": "Admin", "login": "me", "password": "admin-secret-pw", "is_admin": True})
        c.post(f"{API}/spaces/{firm['id']}/members", json={"user_id": anna["id"], "access": "read"})
        token = c.post(f"{API}/apps/tokens", json={"app": "erp", "name": "bench"}).json()["token"]
        kinds = {k["code"]: k for k in c.get(f"{API}/object-kinds").json()["items"]}
    timings["setup"] = time.perf_counter() - t0
    from app.auth import User
    with db.SessionLocal() as s:
        s.query(User).update({User.must_change_password: None})
        spaces = {sp.kind + ":" + (sp.owner_id or sp.name): sp.id for sp in s.scalars(select(Space))}
        s.commit()
        from app import apps
        erp_space = apps.app_space(s, "erp")
        mine = next(v for k, v in spaces.items() if k == f"personal:{me['id']}")
        annas = next(v for k, v in spaces.items() if k == f"personal:{anna['id']}")
        firm_id = firm["id"]
        status_tags = {t.name: t.id for t in s.scalars(select(m.Tag).where(m.Tag.kind == "status"))}
        types = {t.code: t.id for t in s.scalars(select(m.DocType))}
    corpus = Corpus(rng)
    t0 = time.perf_counter()
    # master data: 1,500 correspondents, 60 labels
    corrs = [{"id": str(uuid.uuid4()), "name": f"{rng.choice(corpus.words).capitalize()} {rng.choice(['GmbH', 'AG', 'KG', 'e.V.', 'Stadtwerke', 'Versicherung', 'Praxis'])} {i}",
              "matching": "auto"} for i in range(1500)]
    labels = [{"id": str(uuid.uuid4()), "name": f"{rng.choice(corpus.words).lower()}-{i}", "kind": "label", "color": "#5D6878", "matching": "auto"}
              for i in range(60)]
    labels[0]["name"], labels[1]["name"], labels[2]["name"] = "haus", "auto", "steuer-2025"
    rare_docs = set(rng.sample(range(n), 7))
    with db.engine.begin() as conn:
        conn.execute(insert(m.Correspondent), corrs)
        conn.execute(insert(m.Tag), labels)
    corr_ids = [x["id"] for x in corrs]
    corr_name = {x["id"]: x["name"] for x in corrs}
    label_name = {x["id"]: x["name"] for x in labels}
    label_ids = [x["id"] for x in labels]
    type_codes = [c for c in ("invoice", "letter", "contract", "statement", "notice", "receipt", "reminder") if c in types] or list(types)
    now = datetime.now(timezone.utc)
    erp_refs = 0
    chunk = 2000
    from app import search
    bodies: list[tuple[str, str, str]] = []
    for start in range(0, n, chunk):
        docs, dtags, files, audits = [], [], [], []
        for i in range(start, min(n, start + chunk)):
            did = str(uuid.uuid4())
            r = rng.random()
            erp = r < 0.05
            space = erp_space if erp else (mine if r < 0.55 else annas if r < 0.75 else firm_id)
            code = rng.choice(type_codes)
            invoice = code == "invoice" or rng.random() < 0.2
            cid = rng.choice(corr_ids[:300]) if rng.random() < 0.7 else rng.choice(corr_ids)
            text_ = corpus.text(f"Absender {i % 1500}", invoice, i in rare_docs)
            created = now - timedelta(days=rng.uniform(0, 3650), seconds=i)
            doc_date = (created - timedelta(days=rng.randint(0, 20))).date() if rng.random() < 0.9 else None
            status = "inbox" if rng.random() < 0.03 else "filed"
            deleted = now - timedelta(days=rng.uniform(0, 30)) if rng.random() < 0.03 else None
            fields = {"invoice_number": f"RE-{rng.randint(100000, 999999)}"} if invoice else {}
            doc = {"id": did, "space_id": space, "owner_app": "erp" if erp else "docs", "title": f"{code.capitalize()} {rng.choice(corpus.words)} {i}",
                   "status": status, "doc_type_id": types.get(code), "correspondent_id": cid, "doc_date": doc_date,
                   "amount": round(rng.uniform(5, 5000), 2) if invoice else None, "currency": "EUR" if invoice else None,
                   "due_date": (doc_date + timedelta(days=14)) if invoice and doc_date else None,
                   "asn": (i + 1) if rng.random() < 0.1 else None, "paper_location": "Ordner 3" if rng.random() < 0.05 else None,
                   "fields": fields, "suggestions": {}, "text": text_, "text_source": "textlayer", "note": None,
                   "source": "upload", "created_by": "user", "created_at": created, "updated_at": created, "deleted_at": deleted,
                   "ext_app": "erp" if erp else None, "ext_kind": "invoice" if erp else None, "ext_id": f"INV-{i}" if erp else None,
                   "bound_at": created if erp else None}
            if erp:
                erp_refs += 1
            docs.append(doc)
            names = []
            if not erp:
                for tid in rng.sample(label_ids, rng.choice((0, 1, 1, 2, 2, 3, 4))):
                    dtags.append({"document_id": did, "tag_id": tid, "source": "user"})
                    names.append(label_name[tid])
                if rng.random() < 0.04:
                    dtags.append({"document_id": did, "tag_id": status_tags["todo"], "source": "user"})
                    names.append("todo")
                if invoice and rng.random() < 0.5:
                    dtags.append({"document_id": did, "tag_id": status_tags["paid" if rng.random() < 0.8 else "unpaid"], "source": "user"})
            files.append({"id": str(uuid.uuid4()), "document_id": did, "role": "main", "version": 1, "filename": f"scan-{i}.pdf",
                          "content_type": "application/pdf", "size_bytes": rng.randint(30_000, 900_000), "sha256": uuid.uuid4().hex * 2,
                          "storage_key": f"bench/{did}", "check_result": "clean", "pages": rng.randint(1, 4), "created_at": created})
            audits.append({"at": created, "actor": "user", "action": "upload", "document_id": did, "detail": {"filename": f"scan-{i}.pdf"},
                           "prev_hash": "0" * 64, "hash": "0" * 64})
            if rng.random() < 0.5:
                audits.append({"at": created, "actor": "user", "action": "file", "document_id": did, "detail": {}, "prev_hash": "0" * 64, "hash": "0" * 64})
            body = " ".join(filter(None, [text_, corr_name[cid], " ".join(names), " ".join(str(v) for v in fields.values())]))
            bodies.append((did, doc["title"], body))
        with db.engine.begin() as conn:
            conn.execute(insert(m.Document), docs)
            if dtags:
                conn.execute(insert(m.DocumentTag), dtags)
            conn.execute(insert(m.StoredFile), files)
            conn.execute(insert(m.AuditLog), audits)
        if len(bodies) >= 10000 or start + chunk >= n:
            _index_bulk(search, bodies)
            bodies = []
        print(f"  {min(n, start + chunk):>7} documents", file=sys.stderr, flush=True)
    timings["insert"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    extras = _extras(rng, mine)  # custom fields, number ranges, duplicate and incomplete-scan hints (before the full text)
    timings["extras"] = time.perf_counter() - t0
    t0 = time.perf_counter()
    if hasattr(search, "backfill"):  # the maintained full-text column (PostgreSQL) and index tables: done like an update
        with db.SessionLocal() as s:
            while search.backfill(s):
                pass
    timings["fulltext_backfill"] = time.perf_counter() - t0
    with _client(url) as c:  # objects: two with a tag each
        for name, kind in (("Haus Gartenweg", "property"), ("Auto", "vehicle")):
            if kind in kinds:
                c.post(f"{API}/objects", json={"name": f"{name}", "kind_id": kinds[kind]["id"], "tag": labels[0 if kind == "property" else 1]["name"]})
    if db.engine.dialect.name == "postgresql":
        t0 = time.perf_counter()
        from sqlalchemy import create_engine
        auto = create_engine(db.engine.url, isolation_level="AUTOCOMMIT")
        with auto.connect() as conn:
            conn.exec_driver_sql("VACUUM ANALYZE")
        auto.dispose()
        timings["vacuum_analyze"] = time.perf_counter() - t0
    else:
        with db.engine.begin() as conn:
            conn.exec_driver_sql("ANALYZE")
    meta = {"docs": n, "token": token, "label": labels[0]["name"], "correspondent": corrs[0]["name"], "space_firm": firm_id,
            "erp_ref": "INV-12", "erp_docs": erp_refs, "timings": timings, **extras}
    return meta


def _extras(rng: random.Random, space_id: str) -> dict:
    """What the branches merged on 2026-12-13 add to a collection: two custom fields of the administrator's space
    (a contract number on 30 % of its documents, an amount on 20 %), the default ASN range on the documents with an
    ASN, and 300 possible-duplicate and 300 incomplete-scan hints between documents of one space. The full text is
    written afterwards (search.backfill / the bulk index above), so contract numbers are found as words where the
    code indexes custom fields."""
    from sqlalchemy import insert, select, text, update
    from app import db, models as m
    try:
        from app.fields import FieldDef, FieldValue
        from app.duplicates import NearDuplicate
        from app.incomplete import IncompleteScan
    except ImportError:
        return {}
    now = datetime.now(timezone.utc)
    nr, fee = str(uuid.uuid4()), str(uuid.uuid4())
    with db.engine.begin() as conn:
        conn.execute(insert(FieldDef), [{"id": nr, "space_id": space_id, "name": "Vertragsnummer", "type": "text", "options": [], "position": 0,
                                         "created_at": now},
                                        {"id": fee, "space_id": space_id, "name": "Beitrag", "type": "money", "currency": "EUR", "options": [],
                                         "position": 1, "created_at": now}])
        ids = list(conn.execute(select(m.Document.id).where(m.Document.space_id == space_id, m.Document.deleted_at.is_(None))).scalars())
        values = []
        for i, did in enumerate(ids):
            if rng.random() < 0.3:
                values.append({"document_id": did, "field_id": nr, "v_text": f"KV-{i:06d}", "v_num": None, "v_date": None, "v_bool": None, "currency": None})
            if rng.random() < 0.2:
                values.append({"document_id": did, "field_id": fee, "v_text": None, "v_num": round(rng.uniform(5, 900), 2), "v_date": None, "v_bool": None,
                               "currency": "EUR"})
        for start in range(0, len(values), 5000):
            conn.execute(insert(FieldValue), values[start:start + 5000])
        rid = conn.execute(text("SELECT id FROM asn_range WHERE builtin = 'default'")).scalar()
        if rid:
            conn.execute(update(m.Document).where(m.Document.asn.is_not(None)).values(asn_range_id=rid))
        pairs = [ids[i:i + 2] for i in rng.sample(range(0, len(ids) - 1, 2), min(600, len(ids) // 2 - 1))]
        conn.execute(insert(NearDuplicate), [{"document_id": a, "other_id": b, "reason": "text", "score": 0.9, "created_at": now} for a, b in pairs[:300]]
                     + [{"document_id": b, "other_id": a, "reason": "text", "score": 0.9, "created_at": now} for a, b in pairs[:300]])
        conn.execute(insert(IncompleteScan), [{"document_id": a, "other_id": b, "extra": [3], "pages": 4, "created_at": now} for a, b in pairs[300:]])
    from app import search
    if hasattr(search, "reindex"):  # the documents with a contract number: their entries with the custom field values
        with db.SessionLocal() as s:
            search.reindex(s, sorted({v["document_id"] for v in values if v["field_id"] == nr}))
            s.commit()
    return {"contract_number": "KV-000042", "field_values": len(values)}


def _index_bulk(search, bodies) -> None:
    """The full-text rows for freshly inserted documents, like search.index would write them one by one."""
    from sqlalchemy import text
    from app import db
    if hasattr(search, "index_rows"):
        with db.engine.begin() as conn:
            search.index_rows(conn, bodies)
        return
    if db.engine.dialect.name != "sqlite":
        return  # before the maintained column: nothing to index on PostgreSQL
    with db.engine.begin() as conn:
        conn.execute(text("INSERT INTO document_fts(document_id, title, body) VALUES (:id, :t, :b)"),
                     [{"id": i, "t": t, "b": b} for i, t, b in bodies])


# --- measurements -------------------------------------------------------------------------------------------------

SKIP: list[str] = []


def timed(fn, repeat: int, warm: bool = True, name: str = "") -> dict:
    if any(x in name for x in SKIP):
        return {"skipped": True}
    if warm:
        fn()  # warm-up (caches, plans)
    xs = []
    for _ in range(repeat):
        t = time.perf_counter()
        fn()
        xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    p95 = xs[min(len(xs) - 1, max(0, math.ceil(0.95 * len(xs)) - 1))]
    return {"p50": round(statistics.median(xs), 1), "p95": round(p95, 1), "max": round(xs[-1], 1)}


def measure(url: str, meta: dict, repeat: int, skip: list[str] | None = None) -> dict:
    from app import db, masterdata
    from app.config import settings
    out: dict[str, dict] = {}
    SKIP[:] = skip or []
    from app import stats
    stats.SLOW_SECONDS = float("inf")  # the statistics measured as counted, not as kept from the warm-up
    t0 = time.perf_counter()
    c = _client(url)
    c.__enter__()
    out["startup (create_app + lifespan)"] = {"p50": round((time.perf_counter() - t0) * 1000, 1)}
    try:
        def get(path, params=None, headers=None, expect=200):
            def f():
                r = c.get(f"{API}{path}", params=params, headers=headers)
                assert r.status_code == expect, (path, r.status_code, r.text[:300])
                return r
            return f

        some = c.get(f"{API}/documents", params={"limit": 1}).json()["items"][0]["id"]
        lists = {
            "list: default (all, newest, 60)": ("/documents", {"limit": 60}),
            "list: page 50 (offset 3000)": ("/documents", {"limit": 60, "offset": 3000}),
            "list: filed": ("/documents", {"status": "filed", "limit": 60}),
            "list: tag": ("/documents", {"tags": meta["label"], "limit": 60}),
            "list: correspondent": ("/documents", {"correspondent": meta["correspondent"], "limit": 60}),
            "list: type invoice": ("/documents", {"doc_type": "invoice", "limit": 60}),
            "list: year 2024": ("/documents", {"year": "2024", "limit": 60}),
            "list: sort due": ("/documents", {"sort": "due", "limit": 60}),
            "list: sort date": ("/documents", {"sort": "date", "limit": 60}),
            "list: one space": ("/documents", {"space_id": meta["space_firm"], "limit": 60}),
            "list: trash": ("/documents", {"trash": True, "limit": 60}),
            "stack (inbox, 500)": ("/documents", {"status": "inbox", "limit": 500}),
            "search: common word": ("/documents", {"q": COMMON, "mode": "words", "limit": 60}),
            "search: rare word": ("/documents", {"q": RARE, "mode": "words", "limit": 60}),
            "search: phrase": ("/documents", {"q": PHRASE, "mode": "words", "limit": 60}),
            "search: two words": ("/documents", {"q": "rechnung kundennummer", "mode": "words", "limit": 60}),
            "search: prefix": ("/documents", {"q": "zahl", "mode": "words", "limit": 60}),
            "search: word + tag": ("/documents", {"q": COMMON, "tags": meta["label"], "mode": "words", "limit": 60}),
            **({
                "list: possible duplicates": ("/documents", {"duplicates": True, "limit": 60}),
                "list: incomplete scans": ("/documents", {"incomplete": True, "limit": 60}),
                "list: custom field = value": ("/documents", {"field_filters": [json.dumps({"field": "Vertragsnummer", "op": "eq", "value": meta["contract_number"]})], "limit": 60}),
                "list: custom amount > 500 EUR": ("/documents", {"field_filters": [json.dumps({"field": "Beitrag", "op": "gt", "value": 500, "currency": "EUR"})], "limit": 60}),
                "list: custom field not empty": ("/documents", {"field_filters": [json.dumps({"field": "Vertragsnummer", "op": "not_empty"})], "limit": 60}),
                "list: sort by custom field": ("/documents", {"sort": "field:Beitrag:desc", "limit": 60}),
                "list: date + amount range": ("/documents", {"date_from": "2022-01-01", "date_to": "2023-12-31", "currency": "EUR",
                                                            "amount_min": 100, "amount_max": 1000, "limit": 60}),
                "list: tags any · none": ("/documents", {"tags_any": [meta["label"], "auto"], "tags_not": ["steuer-2025"], "limit": 60}),
                "search: custom field value": ("/documents", {"q": meta["contract_number"], "mode": "words", "limit": 60}),
            } if meta.get("contract_number") else {}),
            "tasks": ("/tasks", None),
            "views (with counts)": ("/views", None),
            "info (counts)": ("/info", None),
            "statistics (all years)": ("/stats", None),
            "statistics (one year, one space)": ("/stats", {"year_from": 2024, "year_to": 2024, "space_id": meta["space_firm"]}),
            "tags": ("/tags", None),
            "correspondents": ("/correspondents", None),
            "objects": ("/objects", None),
            "backup listing": ("/backups", None),
            "document: get one": (f"/documents/{some}", None),
            "document: history": ("/audit", {"document_id": some}),
        }
        for name, (path, params) in lists.items():
            out[name] = timed(get(path, params), repeat, name=name)
            print(f"  {name:<36} {out[name]}", file=sys.stderr, flush=True)

        def learned():
            masterdata._pools.clear()
            r = c.get(f"{API}/learned")
            assert r.status_code == 200, r.text[:300]
        out["learned page (cold)"] = timed(learned, 2, warm=False, name="learned page (cold)")

        def preview():
            r = c.post(f"{API}/documents/batch", json={"filter": {"status": "filed", "limit": 50}, "dry_run": True,
                                                        "actions": [{"type": "tag", "add": ["bench-batch"]}]})
            assert r.status_code in (200, 400), r.text[:300]
        out["batch preview (5,000)"] = timed(preview, max(3, repeat // 3), name="batch preview (5,000)")

        def update():
            r = c.patch(f"{API}/documents/{some}", json={"title": f"Bench {time.perf_counter()}"})
            assert r.status_code == 200, r.text[:300]
        out["document: change title (re-index)"] = timed(update, repeat, name="document: change title (re-index)")

        h = {"Authorization": f"Bearer {meta['token']}"}
        out["ERP: list by external_ref"] = timed(get("/documents", {"external_ref_id": meta["erp_ref"]}, h), repeat, name="ERP: list by external_ref")
        out["ERP: search common word"] = timed(get("/documents", {"q": COMMON, "mode": "words", "limit": 60}, h), repeat, name="ERP: search common word")

        # a person with rights on two of the four spaces (sign-in on)
        settings.auth = "local"
        settings.auth_insecure_cookie = True
        r = c.post(f"{API}/auth/login", json={"login": "anna", "password": "anna-secret-pw"})
        assert r.status_code == 200, r.text[:300]
        out["anna: list default"] = timed(get("/documents", {"limit": 60}), repeat, name="anna: list default")
        out["anna: search common word"] = timed(get("/documents", {"q": COMMON, "mode": "words", "limit": 60}), repeat, name="anna: search common word")
        out["anna: search rare word"] = timed(get("/documents", {"q": RARE, "mode": "words", "limit": 60}), repeat, name="anna: search rare word")
        out["anna: info (counts)"] = timed(get("/info"), repeat, name="anna: info (counts)")
        settings.auth = "none"
    finally:
        c.__exit__(None, None, None)
        db.engine.dispose()
    return out


def explain(url: str) -> None:
    """Query plans of the reads that matter most (EXPLAIN QUERY PLAN / EXPLAIN ANALYZE)."""
    from sqlalchemy import create_engine, text
    eng = create_engine(url)
    pg = eng.dialect.name == "postgresql"
    queries = {
        "list default": "SELECT id FROM document WHERE owner_app='docs' AND deleted_at IS NULL ORDER BY created_at DESC LIMIT 60",
        "count live": "SELECT count(*) FROM document WHERE owner_app='docs' AND deleted_at IS NULL",
        "stack": "SELECT id FROM document WHERE owner_app='docs' AND deleted_at IS NULL AND status='inbox' ORDER BY created_at DESC LIMIT 500",
        "trash": "SELECT id FROM document WHERE owner_app='docs' AND deleted_at IS NOT NULL ORDER BY created_at DESC LIMIT 60",
        "tag": "SELECT document_id FROM document_tag WHERE tag_id = (SELECT id FROM tag LIMIT 1)",
        "correspondent": "SELECT id FROM document WHERE correspondent_id = (SELECT id FROM correspondent LIMIT 1)",
        "sort due": "SELECT id FROM document WHERE owner_app='docs' AND deleted_at IS NULL ORDER BY due_date IS NULL, due_date, created_at DESC LIMIT 60",
    }
    with eng.connect() as c:
        for name, q in queries.items():
            print(f"-- {name}")
            plan = c.execute(text(("EXPLAIN (ANALYZE, BUFFERS) " if pg else "EXPLAIN QUERY PLAN ") + q)).all()
            for row in plan:
                print("   ", row[-1] if not pg else row[0])
    eng.dispose()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="sqlite:////path/file.sqlite3 or postgresql://user:pw@host:port/db (wiped!)")
    ap.add_argument("--docs", type=int, default=50000)
    ap.add_argument("--repeat", type=int, default=15, help="timed runs per read (after one warm-up)")
    ap.add_argument("--data-dir", help="data folder (default: a temporary one)")
    ap.add_argument("--measure-only", action="store_true", help="measure an existing benchmark database again")
    ap.add_argument("--generate-only", action="store_true")
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("--json", help="write the results here")
    ap.add_argument("--skip", default="", help="comma-separated reads to leave out (substring of their name, e.g. learned)")
    a = ap.parse_args()
    import logging
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("mcp").setLevel(logging.WARNING)
    import re
    url = re.sub(r"^postgres(?:ql)?(?:\+\w+)?://", "postgresql+pg8000://", a.url)
    data_dir = Path(a.data_dir) if a.data_dir else Path(tempfile.mkdtemp(prefix="docs-bench-"))
    data_dir.mkdir(parents=True, exist_ok=True)
    configure(url, data_dir)
    meta_file = data_dir / "bench-meta.json"
    if not a.measure_only:
        wipe(url)
        t0 = time.perf_counter()
        meta = generate(url, a.docs)
        meta["timings"]["total_generate"] = time.perf_counter() - t0
        meta_file.write_text(json.dumps(meta))
        print(json.dumps(meta["timings"], indent=1), file=sys.stderr)
    else:
        meta = json.loads(meta_file.read_text())
    results = {}
    if not a.generate_only:
        results = measure(url, meta, a.repeat, [x for x in a.skip.split(",") if x])
        width = max(len(k) for k in results)
        print(f"\n{'read':<{width}}  {'p50 ms':>8}  {'p95 ms':>8}  {'max ms':>8}")
        for k, v in results.items():
            print(f"{k:<{width}}  {v.get('p50', ''):>8}  {v.get('p95', ''):>8}  {v.get('max', ''):>8}")
    if a.explain:
        explain(url)
    if a.json:
        Path(a.json).write_text(json.dumps({"meta": {k: v for k, v in meta.items() if k != "token"}, "results": results}, indent=1))
    if not a.data_dir:
        shutil.rmtree(data_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
