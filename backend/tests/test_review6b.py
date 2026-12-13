"""Fable review 6b (parsers, mail, locked PDFs, sandbox ops): regressions for its findings (numbers as in the review)."""
import multiprocessing as mp
import time


def _within(seconds: float, fn, *args) -> float:
    """Run fn(*args) in a child process and return how long it took; a run that is not done after `seconds` is
    killed and fails the test (a regex holds the GIL, so a thread could not be stopped)."""
    ctx = mp.get_context("fork")
    t = time.perf_counter()
    p = ctx.Process(target=fn, args=args)
    p.start()
    p.join(seconds)
    took = time.perf_counter() - t
    if p.is_alive():
        p.kill()
        p.join()
        raise AssertionError(f"{fn.__name__} took longer than {seconds} s")
    assert p.exitcode == 0, f"{fn.__name__} failed (exit code {p.exitcode})"
    return took


# --- 1: the date and invoice-number rules on adversarial text ---------------------------------------------------------

KB100 = 100_000
ADVERSARIAL = {
    "digit, then blanks": "Notiz 1" + " " * KB100 + "x",
    "digit, then blank lines": "x 1" + "\n" * KB100,
    "month, day, then blanks": "mar 1" + " " * KB100,
    "label, then blanks": "Rechnungsnr" + " " * KB100,
    "blanks and line breaks": "März 1" + " \n" * (KB100 // 2),
    "one line of dates": "01.03.2025 " * (KB100 // 11),
    "a place, then blanks": "Berlin, " + " " * KB100 + "12.03.2025",
    "long lines of dates": ("x" * 300 + " 12.03.2025 13.03.2025\n") * (KB100 // 320),
    "era and year marks": "2025年" + " " * KB100,
}


def _all_rules(text: str) -> None:
    from app import dates, suggest
    dates.letter_date(text)
    dates.due_date(text)
    dates.occurs(text, "2025-03-12")
    suggest.rules(text)


def test_1_the_rules_read_100_kb_of_adversarial_text_in_well_under_a_second():
    for name, text in ADVERSARIAL.items():
        took = _within(5, _all_rules, text)
        assert took < 1.0, f"{name}: {took:.2f} s"


def test_1_many_dates_are_not_compared_with_each_other():
    from app import dates
    csv = "".join(f"{(i % 28) + 1:02d}.03.2025;Buchung {i};-12,34\n" for i in range(20_000))
    t = time.perf_counter()
    found = dates.find(csv, limit=len(csv))
    assert time.perf_counter() - t < 1.5
    assert len(found) == dates.MAX_DATES and found[0].value.day == 1 and [f.start for f in found] == sorted(f.start for f in found)


def test_1_the_bounded_rules_read_what_they_read_before():
    from datetime import date

    from app import dates, suggest
    today = date(2026, 12, 13)
    assert dates.letter_date("Berlin, den 3.   März 2025\nSehr geehrte", today=today) == (date(2025, 3, 3), True)
    assert dates.letter_date("Datum:\n12 de\n marzo de 2025", today=today)[0] == date(2025, 3, 12)
    assert dates.letter_date("Rechnung\nMarch 12 ,   2025", today=today)[0] == date(2025, 3, 12)
    assert dates.due_date("Zahlbar bis 15.01.2027", today=today) == (date(2027, 1, 15), True)
    assert dates.occurs("am 2025 年 3 月 12 日", "2025-03-12")
    assert suggest.rules("Rechnungsnr.:    R-2025-17\nGesamt 12,00 EUR")["invoice_number"] == "R-2025-17"
    # a date alone on its line after a long blank run, and a period's "bis" across a short gap
    assert dates.find("x\n" + " " * 40 + "12.03.2025\n", today=today)[0].kind == "date"
    assert [f.kind for f in dates.find("Leistung 01.03.2025 bis 31.03.2025", today=today)] == ["other", "other"]
