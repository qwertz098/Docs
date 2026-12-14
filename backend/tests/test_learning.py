"""The learning test suite (Kristian 2026-12-11: „Teste auch das Lernen regelmäßig mit.“). Runs with every pytest run;
`pytest -m learning` runs it alone. Deterministic: no language model; one test runs the same scenario with a fake model.
The accuracy table is printed at the end of the run (conftest.pytest_terminal_summary).

1. Tag, correspondent and document-type suggestions get better after a few corrections, learned per space, and nothing
   learned in one space shows in another.
2. Shared-inbox recipients: learned from the recipient's address block only, sure only after SURE_AFTER identical
   assignments, "wrong recipient" unlearns, deleting a variant on the Learned page works, mentions never decide.
3. Cost categories of objects: learned per space from the confirmed costs, nothing learned in one space shows in
   another, deleting the entry on the Learned page removes it.
4. Mail markers (@name, #tag) teach nothing wrong."""
import pytest

from learning_corpus import CUSTOM_TYPES, REPORT, RECIPIENTS, SENDERS, letter
from test_core import API
from test_groups import login
from test_shared_inbox import _scan, _scanner

pytestmark = pytest.mark.learning
TRAIN = 3  # corrections per sender


def _space_of(me: dict, kind: str = "owner") -> str:
    return next(sp["id"] for sp in me["spaces"] if sp["access"] == kind)


def _up(client, name: str, text: str, space_id: str | None = None) -> dict:
    from test_core import upload as up
    if space_id is None:
        return up(client, name, text.encode(), "text/plain")
    r = client.post(f"{API}/documents/upload", files=[("files", (name, text.encode(), "text/plain"))], data={"space_id": space_id})
    assert r.status_code == 200, r.text
    return client.get(f"{API}/documents/{r.json()['added'][0]['id']}").json()


def _correct(client, doc: dict, tag: str, label: str, doc_type: str) -> None:
    client.patch(f"{API}/documents/{doc['id']}", json={"correspondent": label, "doc_type": doc_type})
    client.post(f"{API}/documents/{doc['id']}/tags", json={"add": [tag]})


def _measure(client, space_id: str | None, n: int, prefix: str, mapping=None) -> dict:
    """Upload one fresh letter per sender and count the right suggestions; the letters go to the trash afterwards."""
    hits = {"tag": 0, "correspondent": 0, "doc_type": 0}
    seen: dict = {"tags": set(), "correspondents": set(), "learned_types": set(), "learned": set()}
    for snd in SENDERS:
        want = (mapping or {}).get(snd.key, (snd.tag, snd.label, snd.doc_type))
        d = _up(client, f"{prefix}-{snd.key}-{n}.txt", letter(snd, n), space_id)
        sug = d["suggestions"]
        tags = {t["name"] for t in sug.get("tags") or []}
        corr = (sug.get("correspondent") or {}).get("value")
        dt = sug.get("doc_type") or {}
        hits["tag"] += want[0] in tags
        hits["correspondent"] += corr == want[1]
        hits["doc_type"] += dt.get("value") == want[2]
        seen["tags"] |= tags
        seen["correspondents"].add(corr)
        seen["learned"] |= {t["name"] for t in sug.get("tags") or [] if (t.get("why") or {}).get("by") == "learned"}
        if ((sug.get("correspondent") or {}).get("why") or {}).get("by") == "learned":
            seen["learned"].add(corr)
        if (dt.get("why") or {}).get("by") == "learned":
            seen["learned_types"].add(dt.get("value"))
        client.delete(f"{API}/documents/{d['id']}")
    return {**hits, **seen}


def _record(scenario: str, before: dict, after: dict) -> None:
    for k in ("tag", "correspondent", "doc_type"):
        REPORT.add(scenario, f"{k} before {TRAIN} corrections", before[k], len(SENDERS))
        REPORT.add(scenario, f"{k} after {TRAIN} corrections", after[k], len(SENDERS))


def _setup_spaces(client, people) -> dict:
    """Anna's space, Bob's space, the entity Musikverein Harmonie (anna writes) and Ferienhaus Ahorn (group Familie writes)."""
    login(client, "me")
    for code, name in CUSTOM_TYPES.items():
        client.post(f"{API}/doc-types", json={"name": name, "code": code})
    verein = client.post(f"{API}/entities", json={"name": "Musikverein Harmonie"}).json()["id"]
    haus = client.post(f"{API}/entities", json={"name": "Ferienhaus Ahorn"}).json()["id"]
    client.post(f"{API}/spaces/{verein}/members", json={"user_id": people["anna"], "access": "write"})
    g = client.post(f"{API}/groups", json={"name": "Familie"}).json()
    client.post(f"{API}/groups/{g['id']}/members", json={"user_id": people["bob"], "member": True})
    client.post(f"{API}/spaces/{haus}/groups", json={"group_id": g["id"], "access": "write"})
    return {"verein": verein, "haus": haus, "anna": _space_of(login(client, "anna")), "bob": _space_of(login(client, "bob"))}


# --- 1. suggestions ------------------------------------------------------------------------------------------------------

def _fake_model(monkeypatch):
    """With a language model configured, the tests use a fake one: it always proposes the same new tag and nothing else."""
    from app import ai, suggest
    monkeypatch.setattr(ai, "ready", lambda job, session=None: job == "chat")
    monkeypatch.setattr(suggest, "llm", lambda text, pool=None: {"tags": [{"name": "Post", "group": None, "new": True}], "title": "Brief"})


@pytest.mark.parametrize("model", ["none", "fake"])
def test_suggestions_improve_per_space_without_leaking(client, people, monkeypatch, model):
    if model == "fake":
        _fake_model(monkeypatch)
    sp = _setup_spaces(client, people)
    login(client, "anna")
    for i in range(4):  # some unrelated documents, as in every real space
        _up(client, f"misc{i}.txt", f"Notiz {i}\nEinkaufsliste Brot Milch Äpfel Termin {i}\n")
    before = _measure(client, None, 50, "before")
    for snd in SENDERS:
        for n in range(1, TRAIN + 1):
            _correct(client, _up(client, f"train-{snd.key}-{n}.txt", letter(snd, n)), snd.tag, snd.label, snd.doc_type)
    after = _measure(client, None, 60, "after")
    _record(f"suggestions ({model})", before, after)
    assert before["tag"] == 0 and before["correspondent"] == 0
    assert after["tag"] >= 7 and after["correspondent"] >= 7 and after["doc_type"] >= 7, after
    assert after["doc_type"] >= before["doc_type"] + 3
    labels = {s.label for s in SENDERS}
    tags = {s.tag for s in SENDERS}
    # the entity learns its own names for the same senders, from its own documents only
    verein = {s.key: (f"Verein-{s.tag}", f"Verein {s.label}", s.doc_type) for s in SENDERS}
    for snd in SENDERS:
        for n in range(1, TRAIN + 1):
            t, lab, dt = verein[snd.key]
            _correct(client, _up(client, f"v-{snd.key}-{n}.txt", letter(snd, n + 10, "verein"), sp["verein"]), t, lab, dt)
    in_verein = _measure(client, sp["verein"], 70, "verein", verein)
    REPORT.add(f"suggestions ({model})", "entity space: own names after training", in_verein["correspondent"], len(SENDERS))
    assert in_verein["correspondent"] >= 7 and in_verein["tag"] >= 7
    assert not (in_verein["learned"] & (labels | tags))  # nothing learned in anna's space
    # bob's space and the group space learned nothing of anna's or the entity's
    login(client, "bob")
    for space, name in ((sp["bob"], "bob"), (sp["haus"], "group")):
        out = _measure(client, space, 80, name)
        leaked = out["learned"] & (labels | tags | {v[1] for v in verein.values()} | {v[0] for v in verein.values()})
        REPORT.add(f"suggestions ({model})", f"leaks into {name} space (must be 0)", len(leaked), len(SENDERS))
        assert not leaked and not out["learned_types"], (name, leaked, out["learned_types"])
    # the group space learns from what bob files there; anna's space keeps anna's names
    for n in range(1, TRAIN + 1):
        _correct(client, _up(client, f"h-{n}.txt", letter(SENDERS[0], n + 20, "ferienhaus"), sp["haus"]), "Ferienhaus-Strom", "Inselwerke", "abschlag")
    d = _up(client, "h-new.txt", letter(SENDERS[0], 99, "ferienhaus"), sp["haus"])
    assert d["suggestions"]["correspondent"]["value"] == "Inselwerke"
    login(client, "anna")
    d = _up(client, "a-new.txt", letter(SENDERS[0], 98))
    assert d["suggestions"]["correspondent"]["value"] == "Stromversorger"
    # the Learned page: deleting the entry removes its effect
    entry = next(e for s_ in client.get(f"{API}/learned").json()["spaces"] if s_["space_id"] == sp["anna"]
                 for e in s_["suggestions"] if e["name"] == "Stromversorger")
    assert entry["documents"] == TRAIN and entry["used"] >= 1 and d["suggestions"]["correspondent"]["why"]["id"] == entry["id"]
    assert client.post(f"{API}/learned/forget", json={"space_id": sp["anna"], "key": entry["key"]}).status_code == 200
    d = _up(client, "a-new2.txt", letter(SENDERS[0], 97))
    assert (d["suggestions"].get("correspondent") or {}).get("value") != "Stromversorger"
    REPORT.add(f"suggestions ({model})", "deleted entry still suggested (must be 0)",
               int((d["suggestions"].get("correspondent") or {}).get("value") == "Stromversorger"), 1)
    if model == "fake":  # the model's new tag is offered as new, the learned ones stay first
        assert any(t["name"] == "Post" and not t["existing"] for t in d["suggestions"]["tags"])


# --- 2. shared-inbox recipients ----------------------------------------------------------------------------------------

def test_shared_inbox_recipient_learning(client, people, tmp_path):
    from app import routing
    sp = _setup_spaces(client, people)
    login(client, "me")
    sid, folder = _scanner(client, tmp_path)
    targets = {r["name"]: r["space_id"] for r in client.get(f"{API}/shared-inbox/recipients").json()["items"]}
    truth = {r.key: targets[r.name] for r in RECIPIENTS}
    sender_words = {w for s in SENDERS for line in s.block for w in routing._tokens(line)}
    stats = {"sure_right": 0, "sure_wrong": 0, "unsure": 0}
    first_sure: dict[str, int] = {}
    n = 0
    # rounds of letters: every sender writes to every recipient, plainly and in the way Docs must learn
    for rnd in range(4):
        for i, rec in enumerate(RECIPIENTS):
            for written in ("plain", "variant"):
                snd = SENDERS[(rnd * 4 + i) % len(SENDERS)]
                n += 1
                _scan(client, sid, folder, f"l{n}.txt", letter(snd, n, rec.key, written))
                waiting = {d["title"]: d for d in client.get(f"{API}/shared-inbox").json()["items"]}
                if f"l{n}" in waiting:
                    stats["unsure"] += 1
                    client.post(f"{API}/shared-inbox/{waiting[f'l{n}']['id']}/assign", json={"space_id": truth[rec.key]})
                else:
                    from app import db, models as m
                    from sqlalchemy import select
                    with db.SessionLocal() as s:
                        d = s.scalars(select(m.Document).where(m.Document.title == f"l{n}")).first()
                        right = d.space_id == truth[rec.key]
                    stats["sure_right" if right else "sure_wrong"] += 1
                    if written == "variant":
                        first_sure.setdefault(rec.key, rnd)
    total = sum(stats.values())
    REPORT.add("shared inbox", "sure and right (of all letters)", stats["sure_right"], total)
    REPORT.add("shared inbox", "sure and WRONG (must be 0)", stats["sure_wrong"], total)
    assert stats["sure_wrong"] == 0
    # a learned way of writing decides only after SURE_AFTER identical assignments
    assert all(r == routing.SURE_AFTER for r in first_sure.values()) and len(first_sure) == len(RECIPIENTS), first_sure
    REPORT.add("shared inbox", f"variants sure exactly after {routing.SURE_AFTER} assignments", len(first_sure), len(RECIPIENTS))
    # nothing of a sender's block was ever learned
    variants = client.get(f"{API}/shared-inbox/variants").json()["items"]
    learned_words = {w for v in variants for w in v["variant"].split()}
    REPORT.add("shared inbox", "learned words from sender blocks (must be 0)", len(learned_words & sender_words), len(learned_words))
    assert not (learned_words & sender_words), learned_words & sender_words
    # mentions in the body never make a recipient sure
    mentions = 0
    for k in range(3):
        n += 1
        _scan(client, sid, folder, f"m{n}.txt", letter(SENDERS[k], n, "anna", "plain", mention="Bob Meier").replace("Anna Schmidt", "Erika Muster"))
        mentions += f"m{n}" in {d["title"] for d in client.get(f"{API}/shared-inbox").json()["items"]}
    REPORT.add("shared inbox", "body mentions kept unsure", mentions, 3)
    assert mentions == 3
    # "wrong recipient" unlearns: anna sends a sure letter back, the next one written so waits again
    n += 1
    _scan(client, sid, folder, f"w{n}.txt", letter(SENDERS[1], n, "anna", "variant"))
    login(client, "anna")
    w = next(d for d in client.get(f"{API}/documents").json()["items"] if d["title"] == f"w{n}")
    assert client.post(f"{API}/shared-inbox/{w['id']}/return").status_code == 200
    login(client, "me")
    n += 1
    _scan(client, sid, folder, f"w{n}.txt", letter(SENDERS[2], n, "anna", "variant"))
    assert f"w{n}" in {d["title"] for d in client.get(f"{API}/shared-inbox").json()["items"]}
    # deleting a variant on the Learned page: bob's letters written "Eheleute Meier" wait again
    login(client, "bob")
    page = client.get(f"{API}/learned").json()
    mine = next(s for s in page["spaces"] if s["space_id"] == sp["bob"])
    v = next(x for x in mine["variants"] if x["variant"] == "eheleute meier")
    assert v["sure"] is True and client.delete(f"{API}/shared-inbox/variants/{v['id']}").status_code == 200
    login(client, "me")
    n += 1
    _scan(client, sid, folder, f"e{n}.txt", letter(SENDERS[3], n, "bob", "variant"))
    assert f"e{n}" in {d["title"] for d in client.get(f"{API}/shared-inbox").json()["items"]}
    # and resetting a space's variants
    login(client, "anna")
    assert client.post(f"{API}/learned/reset", json={"space_id": sp["verein"], "section": "variants"}).status_code == 200
    login(client, "me")
    assert all(x["space_id"] != sp["verein"] for x in client.get(f"{API}/shared-inbox/variants").json()["items"])


# --- 3. cost categories of objects ---------------------------------------------------------------------------------------

COST_SENDERS = [  # (key, sender, words of its letters – none of them a word of the category presets, category)
    ("kreiswerke", "Kreiswerke Nordheide", "Verbrauchsabrechnung Kubikmeter Zählerstand Grundpreis Hausanschluss", "water"),
    ("gemeinde", "Gemeindekasse Bad Bramstedt", "Abgabenbescheid Hebesatz Messbetrag Steuerbescheid Flurstück", "property_tax"),
    ("entsorgung", "Ostholsteiner Entsorgungsbetriebe", "Gefäßgebühr Leerungen Tonnenvolumen Behälter Abfuhrkalender", "waste"),
    ("hausmeister", "Hausmeisterservice Krüger", "Rasenmähen Heckenschnitt Arbeitsstunden Gartenpflege Laubbeseitigung", "repair"),
]


def cost_letter(key: str, n: int) -> str:
    _, who, words, _ = next(c for c in COST_SENDERS if c[0] == key)
    return (f"{who}\nPostfach {100 + n}\n\nRechnung Nr. {key.upper()}-{n}\nKundennummer 4711-{n}\n{words}\n"
            f"Abrechnungszeitraum 01.01.2025 - 31.12.2025\nGesamtbetrag {100 + n},50 EUR\nVielen Dank.")


def _cost_of(client, obj_id: str, doc_id: str) -> dict:
    return next(c for c in client.get(f"{API}/objects/{obj_id}").json()["costs"] if c["document_id"] == doc_id)


def _measure_costs(client, obj: dict, space_id: str | None, n: int) -> dict:
    hits, learned = 0, 0
    for key, _, _, cat in COST_SENDERS:
        d = _up(client, f"cost-{key}-{n}.txt", cost_letter(key, n), space_id)
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": [obj["tag"]]})
        sug = _cost_of(client, obj["id"], d["id"])["suggested"]["category"] or {}
        hits += sug.get("key") == cat
        learned += sug.get("by") == "learned"
        client.delete(f"{API}/documents/{d['id']}")
    return {"right": hits, "learned": learned}


def test_cost_categories_are_learned_per_space(client, people):
    sp = _setup_spaces(client, people)
    login(client, "anna")
    kinds = {k["code"]: k["id"] for k in client.get(f"{API}/object-kinds").json()["items"]}
    flat = client.post(f"{API}/objects", json={"name": "Ferienwohnung Ostsee", "kind_id": kinds["property"], "area": 62}).json()
    for i in range(4):  # some unrelated documents, as in every real space
        _up(client, f"misc{i}.txt", f"Notiz {i}\nEinkaufsliste Brot Milch Äpfel Termin {i}\n")
    before = _measure_costs(client, flat, None, 50)
    for key, _, _, cat in COST_SENDERS:
        for n in range(1, TRAIN + 1):
            d = _up(client, f"train-cost-{key}-{n}.txt", cost_letter(key, n))
            client.post(f"{API}/documents/{d['id']}/tags", json={"add": [flat["tag"]]})
            c = _cost_of(client, flat["id"], d["id"])
            assert c["amount"] == 100 + n + 0.5 and c["period_from"] == "2025-01-01" and c["period_to"] == "2025-12-31", c
            r = client.post(f"{API}/object-costs/{c['id']}", json={"category": cat, "state": "confirmed"})
            assert r.status_code == 200, r.text
    after = _measure_costs(client, flat, None, 60)
    REPORT.add("cost categories", f"right before {TRAIN} confirmations", before["right"], len(COST_SENDERS))
    REPORT.add("cost categories", f"right after {TRAIN} confirmations", after["right"], len(COST_SENDERS))
    assert before["right"] <= 1 and before["learned"] == 0
    assert after["right"] == len(COST_SENDERS) and after["learned"] == len(COST_SENDERS), after
    table = client.get(f"{API}/objects/{flat['id']}").json()["table"]
    assert table["years"] == [2025] and set(table["categories"]) == {c[3] for c in COST_SENDERS}
    assert table["per_unit"]["2025"] == round(table["totals"]["2025"] / 62, 2)
    # bob's space (an object of the same kind) and the group space learned nothing of anna's
    login(client, "bob")
    for space, name in ((sp["bob"], "bob"), (sp["haus"], "group")):
        other = client.post(f"{API}/objects", json={"name": f"Haus {name}", "kind_id": kinds["property"], "space_id": space}).json()
        out = _measure_costs(client, other, space, 80)
        REPORT.add("cost categories", f"leaks into {name} space (must be 0)", out["learned"], len(COST_SENDERS))
        assert out["learned"] == 0, (name, out)
    # the Learned page shows the entries; deleting one removes its effect
    login(client, "anna")
    page = next(s_ for s_ in client.get(f"{API}/learned").json()["spaces"] if s_["space_id"] == sp["anna"])
    entry = next(e for e in page["costs"] if e["category"] == "water")
    assert entry["key"] == "cost:property:water" and entry["documents"] == TRAIN and "kubikmeter" in entry["words"]
    assert client.post(f"{API}/learned/forget", json={"space_id": sp["anna"], "key": entry["key"]}).status_code == 200
    d = _up(client, "cost-after-forget.txt", cost_letter("kreiswerke", 97))
    client.post(f"{API}/documents/{d['id']}/tags", json={"add": [flat["tag"]]})
    gone = (_cost_of(client, flat["id"], d["id"])["suggested"]["category"] or {}).get("by") != "learned"
    REPORT.add("cost categories", "deleted entry still suggested (must be 0)", int(not gone), 1)
    assert gone
    assert client.post(f"{API}/learned/reset", json={"space_id": sp["anna"], "section": "costs"}).status_code == 200
    page = next(s_ for s_ in client.get(f"{API}/learned").json()["spaces"] if s_["space_id"] == sp["anna"])
    assert page["costs"] == []


# --- 4. mail markers -----------------------------------------------------------------------------------------------------

def test_mail_markers_teach_nothing_wrong(client, monkeypatch, people):
    from sqlalchemy import func, select
    from app import db, models as m, routing
    from test_mail_markers import _send, _setup
    _setup(client, monkeypatch, people)
    with db.SessionLocal() as s:
        tags_before = {t.name for t in s.scalars(select(m.Tag))}
    sent = [("anna@example.org", "anna@docs.example.com", "Fwd: Strom @anna #steuer"), ("anna@example.org", "anna@docs.example.com", "Fwd: X @bob #privatkram"),
            ("bob@example.org", "eingang@docs.example.com", "Fwd: Y @anna #steuer"), ("anna@example.org", "eingang@docs.example.com", "Fwd: Z @niemand #stuer")]
    for i, (frm, to, subj) in enumerate(sent):
        assert _send(client, frm, to, subj, attachment=letter(SENDERS[i], i + 1)).status_code == 200
    with db.SessionLocal() as s:
        variants = s.scalar(select(func.count()).select_from(routing.RecipientVariant))
        tags_after = {t.name for t in s.scalars(select(m.Tag))}
        learned_rows = [r.key for r in s.scalars(select(m.Setting)) if r.key.startswith("learned:") and (r.value or {}).get("forgot")]
    REPORT.add("mail markers", "recipient variants learned (must be 0)", variants, len(sent))
    REPORT.add("mail markers", "tags created from #words (must be 0)", len(tags_after - tags_before), len(sent))
    assert variants == 0 and tags_after == tags_before and not learned_rows
    login(client, "bob")  # anna's forbidden @bob did not put anything into bob's space
    assert client.get(f"{API}/documents").json()["items"] == []


# --- 5. e-invoices teach the text learning nothing wrong ---------------------------------------------------------------

def _xrechnung(seller: str, vat: str, number: str, item: str, net: str, other: bool = False) -> bytes:
    """test_einvoice.CII with another seller, number, line and amounts; `other`: also another address, IBAN, dates and
    references (a second firm); the buyer stays the same, as on every invoice of one reader."""
    from test_einvoice import CII
    gross = f"{float(net) * 1.19:.2f}"
    tax = f"{float(net) * 0.19:.2f}"
    x = (CII.replace(b"Muster Armaturen GmbH", seller.encode()).replace(b"DE123456789", vat.encode()).replace(b"RE-2026-0815", number.encode())
         .replace(b"Kugelventil DN25", item.encode()).replace(b">100.00<", f">{net}<".encode()).replace(b">19.00<", f">{tax}<".encode())
         .replace(b">119.00<", f">{gross}<".encode()).replace(b">50.00<", f">{float(net) / 2:.2f}<".encode()))
    if other:
        for a, b in ((b"Hauptstr. 1", b"Lindenallee 22"), (b"70173", b"20095"), (b"Stuttgart", b"Hamburg"), (b"DE02120300000000202051", b"DE89370400440532013000"),
                     (b"04011000-12345-34", b"991-77"), (b"B-2026-0042", b"PO-8812"), (b"KV-100", b"PAP-A4"), (b"20261201", b"20261105"),
                     (b"20261231", b"20261205")):
            x = x.replace(a, b)
    return x


def test_einvoices_teach_nothing_wrong(client):
    """Structured fields are no text: an XML invoice's markup (the same in every XRechnung) and the buyer (the reader on
    every invoice) never become learned words (sent as text/xml, which Docs would otherwise keep as the text), so a seller's invoices do not pull another seller's toward its tag or name;
    the e-invoice's own suggestions are not counted as learned ones; the words of its lines do teach, as a letter's do."""
    from test_core import upload
    for i in range(4):  # some unrelated documents, as in every real space
        _up(client, f"misc{i}.txt", f"Notiz {i}\nEinkaufsliste Brot Milch Äpfel Termin {i}\n")
    for n in range(1, 4):
        d = upload(client, f"a{n}.xml", _xrechnung("Heizungsbau Sonnental GmbH", "DE999999999", f"HB-{n}", "Wartung Heizkessel Brennwerttherme", f"{180 + n}.00"),
                   "text/xml")
        assert d["suggestions"]["correspondent"] == {"value": "Heizungsbau Sonnental GmbH", "source": "einvoice", "check": "found", "existing": False} or n > 1
        client.post(f"{API}/documents/{d['id']}/apply-suggestions", json={"keys": ["correspondent", "doc_type", "amount", "doc_date"]})
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["Heizung"]})
    other = upload(client, "b.xml", _xrechnung("Papierhandel Muster KG", "DE123456789", "PM-77", "Druckerpapier A4 Recycling", "42.00", other=True),
                   "text/xml")
    sug = other["suggestions"]
    assert sug["correspondent"]["value"] == "Papierhandel Muster KG" and "why" not in sug["correspondent"]
    assert not any(t["name"] == "Heizung" for t in sug.get("tags") or []), sug.get("tags")
    REPORT.add("e-invoices", "tag of another seller suggested (must be 0)", int(any(t["name"] == "Heizung" for t in sug.get("tags") or [])), 1)
    learned = {e["name"]: e for s_ in client.get(f"{API}/learned").json()["spaces"] for e in s_["suggestions"]}
    words = set(learned["Heizung"]["words"]) | set(learned["Heizungsbau Sonnental GmbH"]["words"])
    assert not words & {"crossindustryinvoice", "ram", "udt", "rsm", "beispiel", "technik", "urn", "en16931"}, words
    assert learned["Heizungsbau Sonnental GmbH"]["used"] == 0  # the e-invoices' correspondent is no learned suggestion
    # what an invoice's lines say teaches like a letter: a plain letter of the same firm finds its name and tag
    letter_ = _up(client, "brief.txt", "Heizungsbau Sonnental GmbH\nIhre Brennwerttherme: Wartung Heizkessel im Januar\nMit freundlichen Grüßen\n")
    assert letter_["suggestions"]["correspondent"]["value"] == "Heizungsbau Sonnental GmbH"
    assert any(t["name"] == "Heizung" for t in letter_["suggestions"].get("tags") or [])
