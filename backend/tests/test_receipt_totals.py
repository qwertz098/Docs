"""The total of a till receipt (docs/decisions.md 2026-12-22): the text recognition can lose the line "SUMME" between two
rules of the receipt; what is left is the tax table, whose first number is the net amount."""
import time

import pytest

from app import suggest

TABLE = "Steuer % Netto Steuer Brutto\nA= 19,0% 7,22 1,37 8,59\nB= 7,0% 8,76 0,61 9,37\n"


def amount(text: str) -> tuple:
    got = suggest.suggest(text, {})["amount"]
    return got["value"], got["check"]


@pytest.mark.parametrize(("text", "total"), [
    (TABLE + "Gesamtbetrag 15,98 1,98 17,96\n18.12.2026 17:32", 17.96),  # the line SUMME was lost
    ("SUMME EUR 17,96\nGeg. BAR EUR 50,00\n" + TABLE + "Gesamtbetrag 15,98 1,98 17,96", 17.96),
    ("Gesamt 1.000,00 190,00 1.190,00 EUR", 1190.0),
    ("Total 1'000.00 81.00 1'081.00 CHF", 1081.0),
    ("Gesamtbetrag 17,96 15,98 1,98", 17.96),  # gross first
    ("Summe netto 86,39\n19% MwSt 16,41\nGesamtsumme 102,80 EUR", 102.8),
    ("Zwischensumme 141,49\nZu zahlen 141,49\nBezahlt Bar 150,00", 141.49),
    ("Summe 12,00 EUR 3 Stk 36,00", 12.0),  # nothing adds up: the number behind the label, as before
    ("Summe 5,00 0,00 5,00", 5.0),
    # Fable's review: other orders, a broken line, a return
    ("Gesamtbetrag 15,98 17,96 1,98", 17.96),
    ("Gesamtbetrag 1,98 17,96 15,98", 17.96),
    ("Gesamtbetrag 15,98 1,98\n17,96\n18.12.2026", 17.96),
    ("Summe -15,98 -1,98 -17,96", -17.96),
    # rows that add up and are no tax rows: as before
    ("Total 17,96 32,04 50,00", 17.96),
    ("Rechnung\nSumme 3,00 2,00 5,00 Stk\nRechnungsbetrag 4,00", 4.0),
    ("Gesamt km 120,50 30,25 150,75 km", 120.5),
    ("Gesamt 19,00 81,00 100,00 %", 19.0),
    # "netto" that does not speak of the amount
    ("Zahlbar rein netto: Gesamtbetrag 119,00 EUR", 119.0),
    ("Zahlungsbedingungen: netto Kasse. Betrag: 119,00", 119.0),
    ("Lohnabrechnung\nNetto-Auszahlungsbetrag 2.100,00", 2100.0),
    ("Nettobetrag 100,00\nBruttobetrag 100,00", 100.0),
    ("Summe netto 86,39 16,41 102,80", 102.8),
])
def test_the_total_of_a_receipt(text, total):
    assert amount(text) == (total, "found")


@pytest.mark.parametrize("text", ["Summe netto 86,39\n19% MwSt 16,41\nGesamtsumme", "Zwischensumme 86,39", "Total net 86.39 EUR",
                                  "Nettobetrag 86,39\nSteuerbetrag 16,41", "Sub Total 86.39\nTax 8.00", "Total exkl. MWST 86.39",
                                  "Gesamtbetrag ohne MwSt 86,39", "Total HT 86,39", "Sous-total 86,39", "Zwischentotal 86.39",
                                  "Totale imponibile 86,39", "Betrag 86,39 EUR netto"])
def test_a_net_amount_alone_is_only_a_guess(text):
    assert amount(text) == (86.39, "check")


def test_the_total_of_a_credit_note_with_a_tax_row():
    got = suggest.rules("Gutschrift Nr. 5\nGesamt -16,81 -3,19 -20,00 EUR\n")
    assert (got["amount"], got["currency"]) == (20.0, "EUR")


def test_a_subtotal_with_a_tax_row_stays_a_subtotal():
    assert amount("Zwischensumme 10,00 1,90 11,90\nVersand 4,90") == (11.9, "check")


def test_the_currency_of_a_tax_row_is_the_one_at_its_label():
    assert suggest.rules("Total CHF 1'000.00 81.00 1'081.00\nEUR 1'150.00")["currency"] == "CHF"
    assert suggest.rules("Gesamt EUR 1.000,00 190,00 1.190,00\nUSD")["currency"] == "EUR"


def test_a_row_of_digits_is_no_amount():
    assert "amount" not in suggest.suggest("Summe 1" + " 000" * 103, {})


@pytest.mark.parametrize("text", ["Summe 1,00 " * 9_000, "Zwischensumme 1,00\n" * 5_000, "Summe 1,00 0,19 1,19\n" * 5_000,
                                  "Summe " + " " * 100_000, "a" * 100_000 + "summe 1,00"])
def test_a_long_text_stays_quick(text):
    start = time.monotonic()
    suggest.rules(text)
    assert time.monotonic() - start < 2
