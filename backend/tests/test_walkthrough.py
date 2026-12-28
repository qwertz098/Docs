"""Found by walking through Docs like a person (2026-12-28): the notice date after its verb, an IBAN with O for 0, and
"0 bytes" after the first upload."""
from datetime import date

import pytest

from app import dates, suggest

API = "/api/v1"
TODAY = date(2026, 12, 28)


@pytest.mark.parametrize("text, kind", [
    ("Ihr Vertrag verlängert sich um 12 Monate, wenn Sie ihn\nnicht bis zum 31.01.2027 kündigen.", "notice"),
    ("wenn Sie ihn nicht bis zum 31.01.2027 kUndigen.", "notice"),  # an ü as text recognition may read it
    ("Der Vertrag kann bis zum 31.01.2027 gekündigt werden.", "notice"),
    ("Bis spätestens 31.01.2027 können Sie in Textform kündigen.", "notice"),
    ("The contract renews unless cancelled by 31 January 2027.", "notice"),
    ("Die neuen Preise gelten, wenn Sie nicht bis zum 31.01.2027 widersprechen.", "objection"),
])
def test_a_deadline_whose_word_comes_after_the_date(text, kind):
    assert [(d["kind"], d["day"]) for d in dates.deadlines(text, today=TODAY)] == [(kind, date(2027, 1, 31))]


@pytest.mark.parametrize("text", [
    "Der Arbeitspreis steigt ab 01.02.2027 auf 34,9 ct/kWh.",
    "Zahlbar bis 14.01.2027 ohne Abzug. Kündigen können Sie jederzeit.",  # another sentence
    "Geöffnet bis 31.01.2027.",
    "Am 31.01.2027 kündigen wir den neuen Tarif an.",  # no "until"
])
def test_no_deadline_out_of_other_dates(text):
    assert dates.deadlines(text, today=TODAY) == []


@pytest.mark.parametrize("text, iban", [
    ("IBAN: DE02 1203 0000 0000 2020 51\nBIC: BYLADEM1001", "DE02120300000000202051"),
    ("IBAN: DEO2 1203 0000 0000 2020 51", "DE02120300000000202051"),
    ("IBAN DEO2 l2O3 OOOO 0000 2020 5I", "DE02120300000000202051"),
    ("IBAN DE02 1203 0000 0000 2020 51 BIC BYLADEM1001", "DE02120300000000202051"),
    ("NL91 ABNA 0417 1643 00", "NL91ABNA0417164300"),
    ("IBAN: DE02 1203 0000 0000 2020 52", "DE02120300000000202052"),  # wrong: kept as printed, the form says so
])
def test_iban_as_text_recognition_reads_it(text, iban):
    assert suggest.rules(text).get("iban") == iban


def test_no_iban_out_of_words():
    assert "iban" not in suggest.rules("DIE VOLLSTÄNDIGE RECHNUNG FINDEN SIE UNTER BESTELLNUMMER DEOI 4711 0815 1234")


def test_the_size_follows_the_first_upload(client):
    import time

    from app import views
    views._BYTES.clear()
    assert client.get(f"{API}/info").json()["counts"]["bytes"] == 0
    client.post(f"{API}/documents/upload", files={"files": ("a.txt", b"hello", "text/plain")})
    time.sleep(2.1)
    assert client.get(f"{API}/info").json()["counts"]["bytes"] == 5


def test_an_empty_archive_is_not_remembered_by_the_statistics(client, monkeypatch):
    from app import stats
    stats._CACHE.clear()
    monkeypatch.setattr(stats, "SLOW_SECONDS", 0)  # as on a slow machine: every answer is dear enough to keep
    assert client.get(f"{API}/stats").json()["total"] == 0
    client.post(f"{API}/documents/upload", files={"files": ("a.txt", b"hello", "text/plain")})
    assert client.get(f"{API}/stats").json()["total"] == 1


def test_two_sign_ins_at_the_same_moment_are_both_counted(client):
    """Both saw no row yet: the second insert must not fail the sign-in (500), it counts on the first one's row."""
    from app import auth, db
    keys = ["pair:anna|10.0.0.9"]
    with db.SessionLocal() as one, db.SessionLocal() as two:
        real = two.get
        seen = []

        def get(model, key, **kw):  # the first look comes before the other sign-in commits
            if not seen:
                seen.append(key)
                auth.throttle_fail(one, keys)
                one.commit()
                return None
            return real(model, key, **kw)
        two.get = get
        auth.throttle_fail(two, keys)
        two.commit()
        assert real(auth.LoginThrottle, keys[0]).failures == 2
