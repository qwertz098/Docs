"""The learning test suite (Kristian 2026-12-11: „Teste auch das Lernen regelmäßig mit.“). Runs with every pytest run;
`pytest -m learning` runs it alone. Deterministic: no language model; one test runs the same scenario with a fake model.
The accuracy table is printed at the end of the run (conftest.pytest_terminal_summary).

1. Tag, correspondent and document-type suggestions get better after a few corrections, learned per space, and nothing
   learned in one space shows in another.
2. Shared-inbox recipients: learned from the recipient's address block only, sure only after SURE_AFTER identical
   assignments, "wrong recipient" unlearns, deleting a variant on the Learned page works, mentions never decide.
3. CSV: the column mapping is remembered per account; decimal sign and date format are inferred on several layouts.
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


# --- 3. CSV ------------------------------------------------------------------------------------------------------------

LAYOUTS = [  # (name, bytes, decimal, date format, columns, amounts)
    ("semicolon, decimal comma", "Datum;Text;Wert\n03.12.2026;Miete;-1.044,70\n04.12.2026;Gehalt;2.500,00\n05.12.2026;Bäcker;-55,10\n".encode(),
     ",", "DD.MM.YYYY", {"booking_date": "Datum", "amount": "Wert", "purpose": ["Text"]}, [-1044.7, 2500.0, -55.1]),
    ("comma, decimal point, ISO", b"when,what,value\n2026-12-03,coffee,-3.50\n2026-12-04,refund,1,210.00\n",
     ".", "YYYY-MM-DD", {"booking_date": "when", "amount": "value", "purpose": ["what"]}, None),
    ("pipe, decimal point, ISO", b"when|what|value\n2026-12-03|coffee|-3.50\n2026-12-04|refund|10.00\n",
     ".", "YYYY-MM-DD", {"booking_date": "when", "amount": "value", "purpose": ["what"]}, [-3.5, 10.0]),
    ("tab, Swiss apostrophe", "Tag\tVorgang\tBetrag CHF\n03.12.2026\tMiete\t-1'850.00\n04.12.2026\tLohn\t6'200.50\n".encode(),
     ".", "DD.MM.YYYY", {"booking_date": "Tag", "amount": "Betrag CHF", "purpose": ["Vorgang"]}, [-1850.0, 6200.5]),
    ("semicolon, US dates", b"Posted;Memo;Amt\n12/03/2026;Grocer;-23.45\n12/14/2026;Payroll;1,500.00\n",
     ".", "MM/DD/YYYY", {"booking_date": "Posted", "amount": "Amt", "purpose": ["Memo"]}, [-23.45, 1500.0]),
    ("semicolon, French spaces", "Jour;Objet;Somme\n03/12/2026;CB;-54,30\n15/12/2026;Salaire;2 100,00\n".encode(),
     ",", "DD/MM/YYYY", {"booking_date": "Jour", "amount": "Somme", "purpose": ["Objet"]}, [-54.3, 2100.0]),
]


def test_csv_mapping_remembered_and_inferred(client):
    from app import csvimport
    from test_banking_intl import _account, _import, _rows
    dec_ok = date_ok = 0
    for i, (name, data, dec, fmt, cols, amounts) in enumerate(LAYOUTS):
        guess = csvimport.suggest(data)
        dec_ok += guess["decimal"] == dec
        date_ok += guess["date_format"] == fmt
        if amounts is None:  # "1,210.00" in a comma-separated file splits the column: the import refuses it
            continue
        acc = _account(client, iban=["DE89370400440532013000", "DE75512108001245126199", "AT611904300234573201",
                                     "CH9300762011623852957", "FR1420041010050500013M02606", "NL91ABNA0417164300"][i], name=name)
        assert _import(client, acc, "a.csv", data).status_code == 409  # unknown layout: asks once
        mapping = {**guess, "columns": cols}
        r = _import(client, acc, "a.csv", data, mapping)
        assert r.status_code == 200, (name, r.text)
        assert [x[1] for x in _rows(client, acc)] == sorted(amounts) or sorted(x[1] for x in _rows(client, acc)) == sorted(amounts), name
        again = data.replace(b"2026", b"2025")  # the next statement of the same bank: no question
        assert _import(client, acc, "b.csv", again).status_code == 200, name
    REPORT.add("csv", "decimal sign inferred", dec_ok, len(LAYOUTS))
    REPORT.add("csv", "date format inferred", date_ok, len(LAYOUTS))
    assert dec_ok == len(LAYOUTS) and date_ok >= len(LAYOUTS) - 1
    # another account does not share the mapping
    other = _account(client, iban="BE68539007547034", name="Other")
    assert _import(client, other, "c.csv", LAYOUTS[0][1]).status_code == 409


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
