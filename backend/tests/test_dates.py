"""Date recognition without AI (Paperless comparison top-10 #3, owner 2026-12-13: „und alles Offene dann auch noch
umsetzen."): month names in the seven languages, numeric dates in the order of the installation's country, the letter
date before due dates, periods, birth dates and references, guesses marked "check", nothing far in the future."""
from datetime import date

import pytest

from app import dates
from app.suggest import suggest

from test_core import API, upload

TODAY = date(2026, 12, 13)

LETTERS = {
    "de": ("""Stadtwerke Musterstadt GmbH · Postfach 10 20 30 · 12345 Musterstadt
Herrn
Max Mustermann
Lindenweg 4
12345 Musterstadt
                                                    Musterstadt, den 3. März 2025
Kundennummer: 4711 · Geburtsdatum: 12.05.1980
Rechnung Nr. 2025-0815
Abrechnungszeitraum 01.02.2025 bis 28.02.2025
Sehr geehrter Herr Mustermann,
für den Zeitraum stellen wir Ihnen 84,20 EUR in Rechnung.
Der Betrag ist fällig am 17.03.2025.
Ihr Vertrag ist gültig bis 31.12.2027.""", date(2025, 3, 3), date(2025, 3, 17)),
    "de-at": ("""Wiener Wohnen
Herrn Franz Huber
1010 Wien
Wien, am 7. Jänner 2025
Betreff: Ihr Schreiben vom 12.12.2024
Sehr geehrter Herr Huber,""", date(2025, 1, 7), None),
    "en": ("""Northwind Traders Ltd
10 High Street, London EC1A 1BB
Ms Jane Smith
4 Park Lane, Leeds
Invoice INV-5521
Invoice date: 4th March 2025
Order date: 27 February 2025
Delivery date: 1 March 2025
Payment due: 18 March 2025
Total 1,240.00 GBP""", date(2025, 3, 4), date(2025, 3, 18)),
    "en-us": ("""Contoso Inc.
1 Microsoft Way, Redmond, WA
March 4, 2025
Dear Mr. Smith,
Your policy is valid from Jan 1, 2025 to Dec. 31, 2025.
Please pay by April 3, 2025.""", date(2025, 3, 4), date(2025, 4, 3)),
    "fr": ("""EDF Commerce
TSA 20012 – 41975 Blois Cedex
Monsieur Jean Dupont
12 rue de la Paix
75002 Paris
Paris, le 1er mars 2025
Objet : votre facture d'électricité
Période du 01/01/2025 au 28/02/2025
Date d'échéance : 15 mars 2025
Né le 3 avril 1975""", date(2025, 3, 1), date(2025, 3, 15)),
    "es": ("""Telefónica de España S.A.U.
Sr. D. Juan García
Calle Mayor 5, 28013 Madrid
Madrid, 3 de abril de 2025
Factura n.º 2025/889
Periodo de facturación: 01/03/2025 - 31/03/2025
Fecha de vencimiento: 20 de abril de 2025""", date(2025, 4, 3), date(2025, 4, 20)),
    "it": ("""Enel Energia S.p.A.
Gentile Sig. Mario Rossi
Via Roma 1, 00100 Roma
Roma, lì 3 aprile 2025
Bolletta n. 4471
Periodo dal 1° marzo 2025 al 31 marzo 2025
Scadenza: 20 apr 2025
Data di nascita: 02/06/1970""", date(2025, 4, 3), date(2025, 4, 20)),
    "ja": ("""株式会社サンプル商事
〒100-0001 東京都千代田区
山田太郎 様
令和7年3月12日
請求書
ご注文日：2025年2月28日
お支払い期限：2025年4月30日""", date(2025, 3, 12), date(2025, 4, 30)),
    "zh": ("""示例科技有限公司
发票
开票日期：二〇二五年三月十二日
服务期：2025年2月1日至2025年2月28日
到期日：2025年4月12日""", date(2025, 3, 12), date(2025, 4, 12)),
}


@pytest.mark.parametrize("lang", list(LETTERS))
def test_letters_in_seven_languages(lang):
    text, letter, due = LETTERS[lang]
    order = ("MDY", True) if lang == "en-us" else ("DMY", True)
    got = dates.letter_date(text, *order, today=TODAY)
    assert got == (letter, True), (lang, got)
    assert (dates.due_date(text, *order, today=TODAY) or (None,))[0] == due, lang


def test_numeric_forms_and_two_digit_years():
    def one(text, order=("DMY", True)):
        return [f.value for f in dates.find(text, *order, today=TODAY)]
    assert one("12.03.2025") == [date(2025, 3, 12)]
    assert one("12. 3. 2025") == [date(2025, 3, 12)]
    assert one("am 1.4.25 und 1.4.98") == [date(2025, 4, 1), date(1998, 4, 1)]  # 2098 would lie ahead: 1998
    assert one("2025-03-12, 2025/03/12, 2025. 03. 12.") == [date(2025, 3, 12)] * 3
    assert one("12/03/2025") == [date(2025, 3, 12)] and one("12/03/2025", ("MDY", True)) == [date(2025, 12, 3)]
    assert one("13/03/2025", ("MDY", True)) == [date(2025, 3, 13)]  # 13 is no month: day first whatever the country
    assert one("12-Dec-24 and 3 Mar '25") == [date(2024, 12, 12), date(2025, 3, 3)]
    assert one("12.03.2025 (Version 1.2.3, IBAN DE89 3704 0044 0532 0130 00, 1.234,56 EUR, 31.02.2025)") == [date(2025, 3, 12)]
    assert one("Montag, 3. Feb. 2025; Sa., 1. Mrz. 2025; 2 sept. 2025; 4 févr. 2025; 5 dic 2025; 6 gen 2025") == [
        date(2025, 2, 3), date(2025, 3, 1), date(2025, 9, 2), date(2025, 2, 4), date(2025, 12, 5), date(2025, 1, 6)]
    assert one("２０２５年３月１２日 · 平成31年4月30日 · 令和元年5月1日") == [date(2025, 3, 12), date(2019, 4, 30), date(2019, 5, 1)]


def test_swappable_dates_are_a_guess_unless_the_country_is_set():
    text = "ACME Ltd\nDate: 04/03/2025\nInvoice 55"
    assert dates.letter_date(text, "DMY", False, TODAY) == (date(2025, 3, 4), False)
    assert dates.letter_date(text, "DMY", True, TODAY) == (date(2025, 3, 4), True)
    assert dates.letter_date(text, "MDY", True, TODAY) == (date(2025, 4, 3), True)
    assert dates.letter_date("Date: 14/03/2025", "MDY", False, TODAY) == (date(2025, 3, 14), True)  # no other reading
    assert dates.letter_date("Datum: 04.03.2025", "MDY", False, TODAY) == (date(2025, 3, 4), True)  # dots: day first


def test_the_letter_date_wins_over_other_dates_and_rivals_are_a_check():
    # a reference to an earlier letter comes first, the letter's own date after the place
    text = "Ihr Schreiben vom 02.01.2025\nKöln, 15.01.2025\nSehr geehrte Damen und Herren,"
    assert dates.letter_date(text, today=TODAY) == (date(2025, 1, 15), True)
    # two plain dates in sentences of the head, neither labelled: the first, to be checked; one alone on its line wins
    assert dates.letter_date("Firma\nText 01.02.2025 mehr\nText 03.02.2025 mehr Text", today=TODAY) == (date(2025, 2, 1), False)
    assert dates.letter_date("Firma\nText 01.02.2025 mehr\n03.02.2025\n", today=TODAY) == (date(2025, 2, 3), True)
    # only a period: its start, to be checked; only a due date: no letter date
    assert dates.letter_date("Kontoauszug 01.03.2025 - 31.03.2025", today=TODAY) == (date(2025, 3, 1), False)
    assert dates.letter_date("Bitte zahlen Sie bis zum 31.03.2025.", today=TODAY) is None
    # a date far ahead is never the letter's; a few days ahead may be
    assert dates.letter_date("Gültig ab 01.01.2027\nNächste Ablesung 05.06.2027", today=TODAY) is None
    assert dates.letter_date("Datum: 20.12.2026", today=TODAY) == (date(2026, 12, 20), True)
    # a salutation is no place
    assert dates.letter_date("Sehr geehrte Frau Muster, am 12.03.2025 und 14.03.2025", today=TODAY) == (date(2025, 3, 12), False)


def test_suggestions_mark_guesses_check():
    sug = suggest("ACME Ltd\nDate: 04/03/2025\nDue date: 18/03/2025\nTotal 12.00 GBP")
    assert sug["doc_date"] == {"value": "2025-03-04", "source": "rules", "check": "check"}
    assert sug["due_date"]["value"] == "2025-03-18" and sug["due_date"]["check"] == "found"
    sure = suggest("ACME Ltd\nDate: 04/03/2025", order=("DMY", True))
    assert sure["doc_date"]["check"] == "found"
    fr = suggest(LETTERS["fr"][0])
    assert fr["doc_date"] == {"value": "2025-03-01", "source": "rules", "check": "found"}
    assert dates.occurs("le 12 mars 2025", "2025-03-12") and dates.occurs("03/12/2025", "2025-03-12")
    assert not dates.occurs("le 12 mars 2025", "2025-03-13")


def test_the_country_in_the_settings_and_the_readers_locale_decide_the_order(client):
    letter = "Contoso Inc.\nRedmond\n\n03/04/2025\n\nDear Mr. Smith,\nthank you."
    d = upload(client, "us.txt", letter.encode(), "text/plain")
    sug = client.get(f"{API}/documents/{d['id']}").json()["suggestions"]
    assert sug["doc_date"]["value"] == "2025-04-03" and sug["doc_date"]["check"] == "check"  # day first, a guess
    r = client.post(f"{API}/settings/region", json={"country": "US"})
    assert r.status_code == 200, r.text
    sug = client.post(f"{API}/documents/{d['id']}/suggest", json={}).json()
    sug = sug.get("suggestions", sug)
    assert sug["doc_date"]["value"] == "2025-03-04" and sug["doc_date"]["check"] == "found"  # month first, sure
    client.post(f"{API}/settings/region", json={"country": ""})
    d2 = client.post(f"{API}/documents/upload", files={"files": ("us2.txt", (letter + " ").encode(), "text/plain")},
                     headers={"Accept-Language": "en, en-US;q=0.9"}).json()["added"][0]
    sug = client.get(f"{API}/documents/{d2['id']}").json()["suggestions"]
    assert sug["doc_date"]["value"] == "2025-03-04" and sug["doc_date"]["check"] == "check"  # the browser's US: a guess


def test_region_hint_from_accept_language():
    from app import region
    assert region._hint("en, en-US;q=0.9, de-AT;q=0.8") == "US"
    assert region._hint("de") == "DE" and region._hint("en") is None and region._hint("") is None
