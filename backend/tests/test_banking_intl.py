"""European banking: IBANs of all countries with the bank directory, CSV statements of European banks kept as
documents (recognised layouts), currencies, Swiss QR-bill (make and read), country and tax year, server texts in
English and German."""
import io
from datetime import date, timedelta

from conftest import pdf_with_text
from test_core import API, upload
from test_spaces import login, multi  # noqa: F401  (fixture)

DE = {"Accept-Language": "de-DE,de;q=0.9"}


def make_iban(cc: str, bban: str) -> str:
    n = int("".join(str(int(c, 36)) for c in bban + cc + "00"))
    return f"{cc}{98 - n % 97:02d}{bban}"


def fix_check(iban: str) -> str:
    return make_iban(iban[:2], iban[4:])


# --- IBAN directory --------------------------------------------------------------------------------------------------

def test_iban_directory_all_countries(client):
    from app import iban
    cases = {
        "FR1420041010050500013M02606": ("La Banque Postale", "PSSTFRPP"),
        "NL91ABNA0417164300": ("ABN AMRO BANK N.V.", "ABNANL2A"),
        "IT60X0542811101000000123456": ("INTESA SANPAOLO S.P.A.", "BCITITMM"),
        "ES9121000418450200051332": ("CAIXABANK, S.A.", "CAIXESBB"),
        "GB29NWBK60161331926819": ("NATIONAL WESTMINSTER BANK PUBLIC LIMITED COMPANY", "NWBKGB2L"),
        make_iban("AT", "2011100012345678"): ("Erste Bank der oesterreichischen Sparkassen AG", "GIBAATWW"),
        make_iban("CH", "09000000123456789"): ("PostFinance AG", "POFICHBE"),
        "PL61109010140000071219812874": (None, "WBKPPLPP"),
    }
    for x, (name, bic) in cases.items():
        rep = client.post(f"{API}/iban/check", json={"iban": x}).json()
        assert rep["ok"], (x, rep)
        assert rep["bank"]["bic"] == bic and (name is None or rep["bank"]["name"] == name), (x, rep["bank"])
    # national check digits: the account number of a French IBAN changed, the IBAN check digits made right again
    wrong = fix_check("FR1420041010050500013M02607")
    rep = client.post(f"{API}/iban/check", json={"iban": wrong}).json()
    assert not rep["ok"] and rep["problem_code"] == "national" and "FR" in rep["problem"]
    assert "Prüfziffer der Kontonummer" in client.post(f"{API}/iban/check", json={"iban": wrong}, headers=DE).json()["problem"]
    for bad, code in (("BE68539007547035", "check"), (fix_check("BE68539007547035"), "national"), ("XX12345678901234", "country"),
                      ("CH93007620116238529570", "length"), (fix_check("ES9121000418450200051333"), "national")):
        assert iban.issue(bad)[0] == code, bad
    cov = client.get(f"{API}/banking/directory").json()
    assert len(cov["iban_countries"]) > 100 and {"DE", "AT", "CH", "FR", "IT", "ES", "NL", "BE", "GB", "PL"} <= set(cov["bank_countries"])
    assert {"FR", "IT", "ES", "BE", "PL", "NO", "FI"} <= set(cov["national_check"]) and "schwifty" in cov["source"]
    # an account abroad is noted when the own country is known
    rep = client.post(f"{API}/iban/check", json={"iban": "NL91ABNA0417164300"}, headers=DE).json()
    assert rep["warning_codes"] == ["warn_foreign"] and rep["warnings"] == ["Konto im Ausland (NL)."]


# --- CSV -----------------------------------------------------------------------------------------------------------

SWISS = ("Buchungsdatum;Valuta;Buchungstext;Belastung;Gutschrift;Währung\n"
         "03.12.2026;03.12.2026;Migros Zürich;45.20;;CHF\n05.12.2026;05.12.2026;Lohn Dezember;;5'200.00;CHF\n").encode("cp1252")
DUTCH = ('"Datum","Naam / Omschrijving","Rekening","Tegenrekening","Code","Af Bij","Bedrag (EUR)","Mutatiesoort","Mededelingen"\n'
         '"20261203","Albert Heijn","NL91ABNA0417164300","","BA","Af","23,45","Betaalautomaat","Pasvolgnr: 001"\n'
         '"20261205","Werkgever BV","NL91ABNA0417164300","NL20INGB0001234567","GT","Bij","2500,00","Overschrijving","Salaris"\n').encode()
FRENCH = "Date;Libellé;Débit;Crédit\n03/12/2026;CB CARREFOUR;-54,30;\n05/12/2026;VIR SALAIRE;;2 100,00\n".encode("cp1252")
ITALIAN = b"Data contabile;Data valuta;Descrizione;Addebiti;Accrediti;Divisa\n03/12/2026;03/12/2026;PAGAMENTO POS;12,50;;EUR\n04/12/2026;04/12/2026;BONIFICO;;100,00;EUR\n"
SPANISH = "Fecha;Fecha valor;Concepto;Importe;Saldo\n03/12/2026;03/12/2026;Compra tarjeta;-15,20;1.234,56\n".encode()
AUSTRIAN = ("Buchungsdatum;Partnername;Partner IBAN;Verwendungszweck;Betrag;Währung\n"
            "03.12.2026;Billa AG;AT792011100012345678;Einkauf;-1.012,30;EUR\n").encode()
UNKNOWN = b"when|what|value\n2026-12-03|coffee|-3.50\n2026-12-04|refund|10.00\n"


def test_csv_presets_of_european_exports():
    from decimal import Decimal

    from app import bankcsv
    expect = {"ch": (SWISS, [Decimal("-45.20"), Decimal("5200.00")]), "nl": (DUTCH, [Decimal("-23.45"), Decimal("2500.00")]),
              "fr": (FRENCH, [Decimal("-54.30"), Decimal("2100.00")]), "it": (ITALIAN, [Decimal("-12.50"), Decimal("100.00")]),
              "es": (SPANISH, [Decimal("-15.20")]), "at": (AUSTRIAN, [Decimal("-1012.30")])}
    for preset, (data, amounts) in expect.items():
        m = bankcsv.detect(data)
        assert m and m["preset"] == preset, (preset, m)
        acct, rows = bankcsv.parse(data, m)
        assert [r["amount"] for r in rows] == amounts, preset
        assert rows[0]["booking_date"] == date(2026, 12, 3)
    _, rows = bankcsv.parse(DUTCH, bankcsv.detect(DUTCH))
    assert rows[1]["iban"] == "NL20INGB0001234567" and rows[0]["purpose"] == "Pasvolgnr: 001"
    assert bankcsv.detect(UNKNOWN) is None
    assert bankcsv.parse(SWISS, bankcsv.detect(SWISS))[1][0]["currency"] == "CHF"


def test_csv_statements_of_european_banks_become_documents(client):
    for name, data, currency, total in (("ch.csv", SWISS, "CHF", 5154.8), ("ing.csv", DUTCH, None, 2476.55), ("releve.csv", FRENCH, None, 2045.7),
                                        ("estratto.csv", ITALIAN, "EUR", 87.5), ("extracto.csv", SPANISH, None, -15.2),
                                        ("george.csv", AUSTRIAN, "EUR", -1012.3)):
        r = client.post(f"{API}/documents/upload", files={"files": (name, data, "text/csv")}).json()
        d = client.get(f"{API}/documents/{r['added'][0]['id']}").json()
        assert d["doc_type"] == "statement" and d["fields"]["bank_format"] == "csv", (name, d["fields"])
        assert d["fields"].get("currency") == currency and d["fields"]["total"] == total and d["currency"] == currency, name
    nl = next(x for x in client.get(f"{API}/documents", params={"q": "Werkgever"}).json()["items"])
    rows = client.get(f"{API}/documents/{nl['id']}/bank-file").json()["rows"]
    assert rows[1]["name"] == "Werkgever BV" and rows[1]["iban"] == "NL20INGB0001234567" and rows[1]["amount"] == 2500.0
    # a layout no preset reads without doubt stays a CSV document: Docs asks nothing, keeps no column mapping
    r = client.post(f"{API}/documents/upload", files={"files": ("export.csv", UNKNOWN, "text/csv")}).json()
    assert "bank_format" not in client.get(f"{API}/documents/{r['added'][0]['id']}").json()["fields"]
    broken = FRENCH.replace(b"-54,30", b"abc")
    r = client.post(f"{API}/documents/upload", files={"files": ("releve2.csv", broken, "text/csv")}).json()
    assert "bank_format" not in client.get(f"{API}/documents/{r['added'][0]['id']}").json()["fields"]


# --- currencies ------------------------------------------------------------------------------------------------------

def test_currencies_and_euro_only_standards(client):
    # an invoice in CHF: no GiroCode, the Swiss QR-bill instead
    inv = _swiss_invoice(client)
    r = client.get(f"{API}/documents/{inv['id']}/payment-code", params={"kind": "girocode"})
    assert r.status_code == 409 and r.json()["code"] == "not_euro" and "Swiss QR-bill" in r.json()["detail"]
    r = client.get(f"{API}/documents/{inv['id']}/payment-code", params={"kind": "girocode"}, headers=DE)
    assert "Schweizer QR-Rechnung" in r.json()["detail"]
    pay = client.get(f"{API}/documents/{inv['id']}/payment").json()["data"]
    assert pay["currency"] == "CHF" and pay["qrbill"] and not pay["girocode"]
    gbp = upload(client, "invoice-uk.pdf", pdf_with_text("Invoice 7\nTotal 30.00 GBP"))
    client.patch(f"{API}/documents/{gbp['id']}", json={"amount": 30, "currency": "GBP", "correspondent": "Acme Ltd",
                                                     "fields": {"iban": "GB29NWBK60161331926819"}})
    r = client.get(f"{API}/documents/{gbp['id']}/payment-code", headers=DE)
    assert r.status_code == 409 and "nur für Zahlungen in Euro" in r.json()["detail"]


# --- Swiss QR-bill ---------------------------------------------------------------------------------------------------

QR_IBAN = "CH4431999123000889012"
QRR = "210000000003139471430009017"


def _swiss_invoice(client):
    d = upload(client, "rechnung-ch.pdf", pdf_with_text("Robert Schneider AG\nRechnung Nr. 3139\nTotal 1949,75 CHF\nIBAN CH44 3199 9123 0008 8901 2"))
    client.patch(f"{API}/documents/{d['id']}", json={"amount": 1949.75, "currency": "CHF", "correspondent": "Robert Schneider AG",
                                                     "fields": {"iban": QR_IBAN}})
    return client.get(f"{API}/documents/{d['id']}").json()


def test_qrbill_payload_rules():
    import pytest

    from app import qrbill
    assert qrbill.qrr_valid(QRR) and not qrbill.qrr_valid(QRR[:-1] + "8")
    assert qrbill.scor_valid("RF18 5390 0754 7034") and not qrbill.scor_valid("RF19539007547034")
    assert qrbill.is_qr_iban(QR_IBAN) and not qrbill.is_qr_iban(make_iban("CH", "09000000123456789"))
    text = qrbill.payload(iban="CH44 3199 9123 0008 8901 2", name="Robert Schneider AG", street="Rue du Lac", number="1268",
                          postal_code="2501", town="Biel", country="ch", amount=1949.75, currency="CHF", reference=QRR,
                          message="Auftrag vom 15.06.2020",
                          debtor={"name": "Pia-Maria Rutschmann-Schnyder", "street": "Grosse Marktgasse", "number": "28",
                                  "postal_code": "9400", "town": "Rorschach", "country": "CH"})
    lines = text.split("\n")
    assert lines[:11] == ["SPC", "0200", "1", QR_IBAN, "S", "Robert Schneider AG", "Rue du Lac", "1268", "2501", "Biel", "CH"]
    assert lines[11:18] == [""] * 7 and lines[18:20] == ["1949.75", "CHF"]
    assert lines[20:27] == ["S", "Pia-Maria Rutschmann-Schnyder", "Grosse Marktgasse", "28", "9400", "Rorschach", "CH"]
    assert lines[27:] == ["QRR", QRR, "Auftrag vom 15.06.2020", "EPD"] and len(lines) == 31
    plain = make_iban("CH", "09000000123456789")
    text = qrbill.payload(iban=plain, name="Verein", street=None, number=None, postal_code="3000", town="Bern", country="CH",
                          amount=None, currency="EUR", reference="RF18539007547034", message="Beitrag")
    assert text.split("\n")[18:20] == ["", "EUR"] and text.split("\n")[27:29] == ["SCOR", "RF18539007547034"]
    for kw, key in ((dict(iban=QR_IBAN, reference=None), "err_qr_needs_qrr"), (dict(iban=plain, reference=QRR), "err_qr_no_qrr"),
                    (dict(iban=plain, reference=None, currency="USD"), "err_qr_currency"),
                    (dict(iban="DE89370400440532013000", reference=None), "err_qr_iban"),
                    (dict(iban=plain, reference=None, town=""), "err_qr_address"), (dict(iban=plain, reference="12345"), "err_qr_reference")):
        args = dict(name="A", street="", number="", postal_code="3000", town="Bern", country="CH", amount=1, currency="CHF") | kw
        with pytest.raises(qrbill.QrBillError) as exc:
            qrbill.payload(**args)
        assert exc.value.key == key, kw
    svg = qrbill.svg(text).decode()
    assert svg.startswith("<svg") and svg.count('fill="#fff"') >= 4  # background and the Swiss cross


def _qr_pdf(text: str) -> bytes:
    import segno
    from PIL import Image
    buf = io.BytesIO()
    segno.make_qr(text, error="m", encoding="utf-8", boost_error=False).save(buf, kind="png", scale=6, border=4)
    page = Image.new("RGB", (1240, 1754), "white")  # A4 at 150 dpi, the code bottom left like a payment part
    page.paste(Image.open(io.BytesIO(buf.getvalue())), (420, 1250))
    out = io.BytesIO()
    page.save(out, format="PDF", resolution=150)
    return out.getvalue()


def test_qrbill_for_an_invoice_and_read_from_a_scan(client):
    import pytest
    pytest.importorskip("zxingcpp")
    from app import qrbill
    inv = _swiss_invoice(client)
    r = client.get(f"{API}/documents/{inv['id']}/payment-code", headers=DE)
    assert r.status_code == 409 and "Postleitzahl, Ort und Land" in r.json()["detail"]
    client.post(f"{API}/documents/{inv['id']}/payee", json={"street": "Rue du Lac", "number": "1268", "postal_code": "2501", "town": "Biel",
                                                            "country": "CH", "reference": "21 00000 00003 13947 14300 09017"})
    r = client.get(f"{API}/documents/{inv['id']}/payment-code")
    assert r.status_code == 200 and r.json()["kind"] == "qrbill" and r.json()["svg"].startswith("<svg"), r.text
    assert r.json()["payload"].split("\n")[:4] == ["SPC", "0200", "1", QR_IBAN]
    pay = client.get(f"{API}/documents/{inv['id']}/payment").json()["data"]
    assert pay["reference"] == QRR and pay["address"]["town"] == "Biel"
    assert client.get(f"{API}/documents/{inv['id']}/payment-code", params={"reference": ""}).json()["code"] == "qrbill_invalid"
    # a scanned bill: the QR code is read, its data fills the payment box
    text = qrbill.payload(iban=QR_IBAN, name="Robert Schneider AG", street="Rue du Lac", number="1268", postal_code="2501", town="Biel",
                          country="CH", amount=199.95, currency="CHF", reference=QRR, message="Rechnung 4711")
    r = client.post(f"{API}/documents/upload", files={"files": ("scan.pdf", _qr_pdf(text), "application/pdf")}).json()
    doc = r["added"][0]
    out = client.post(f"{API}/documents/{doc['id']}/payment-qr").json()["data"]
    assert out["qr_read"]["kind"] == "qrbill" and out["iban"] == QR_IBAN and out["amount"] == 199.95 and out["currency"] == "CHF"
    assert out["reference"] == QRR and out["address"]["postal_code"] == "2501" and out["name"] == "Robert Schneider AG"
    assert out["purpose"] == "Rechnung 4711" and out["qrbill"]
    assert client.get(f"{API}/documents/{doc['id']}/payment-code").json()["kind"] == "qrbill"
    # a GiroCode on a scan is read as well
    from app import banking
    giro = banking.girocode_payload("Stadtwerke", "DE02120300000000202051", 88.2, "Rechnung SW-4711")
    r = client.post(f"{API}/documents/upload", files={"files": ("giro.pdf", _qr_pdf(giro), "application/pdf")}).json()
    out = client.post(f"{API}/documents/{r['added'][0]['id']}/payment-qr").json()["data"]
    assert out["qr_read"]["kind"] == "girocode" and out["iban"] == "DE02120300000000202051" and out["amount"] == 88.2


# --- country and tax year ----------------------------------------------------------------------------------------------

def test_country_and_tax_year(client):
    from app import region
    assert region.tax_year("GB", "current", date(2026, 12, 11)) == (date(2026, 4, 6), date(2027, 4, 5))
    assert region.tax_year("GB", "last", date(2026, 4, 5)) == (date(2024, 4, 6), date(2025, 4, 5))
    assert region.tax_year("AU", "current", date(2026, 12, 11)) == (date(2026, 7, 1), date(2027, 6, 30))
    assert region.tax_year("NZ", "current", date(2026, 3, 31)) == (date(2025, 4, 1), date(2026, 3, 31))
    assert region.tax_year("DE", "last", date(2026, 12, 11)) == (date(2025, 1, 1), date(2025, 12, 31))
    assert region.from_locale("de-AT,de;q=0.9") == "AT" and region.from_locale("de") == "DE" and region.from_locale("en") is None
    r = client.get(f"{API}/settings/region", headers={"Accept-Language": "en-GB,en;q=0.8"}).json()
    assert r["country"] == "GB" and not r["stored"] and r["tax_year_start"] == "04-06"
    # the tax views follow the country
    start, end = region.tax_year("GB", "current")
    inside = upload(client, "p60.txt", b"P60 tax certificate")
    before = upload(client, "old.txt", b"older tax paper")
    for d, when in ((inside, start), (before, start - timedelta(days=1))):
        client.patch(f"{API}/documents/{d['id']}", json={"doc_date": when.isoformat()})
        client.post(f"{API}/documents/{d['id']}/tags", json={"add": ["tax"]})
    saved = client.post(f"{API}/settings/region", json={"country": "gb"}).json()
    assert saved["stored"] and saved["country"] == "GB"
    view = next(v for v in client.get(f"{API}/views").json()["items"] if v["builtin"] == "tax")
    assert view["period"] == f"{start.year}/{(start.year + 1) % 100:02d}"
    ids = {x["id"] for x in client.get(f"{API}/documents", params={"tag": "tax", "year": "current"}).json()["items"]}
    assert inside["id"] in ids and before["id"] not in ids and view["count"] >= 1
    last = {x["id"] for x in client.get(f"{API}/documents", params={"tag": "tax", "year": "last"}).json()["items"]}
    assert before["id"] in last and inside["id"] not in last
    client.post(f"{API}/settings/region", json={"country": "DE"})
    jan = {x["id"] for x in client.get(f"{API}/documents", params={"tag": "tax", "year": str(start.year)}).json()["items"]}
    assert inside["id"] in jan
    assert client.post(f"{API}/settings/region", json={"country": "Germany"}).status_code == 400


# --- rights ------------------------------------------------------------------------------------------------------------

def test_second_person_must_not(client, multi):  # noqa: F811
    login(client, "p1")
    inv = _swiss_invoice(client)
    login(client, "p2")
    assert client.post(f"{API}/documents/{inv['id']}/payment-qr").status_code in (403, 404)
    assert client.post(f"{API}/documents/{inv['id']}/payee", json={"town": "Bern"}).status_code in (403, 404)
    assert client.get(f"{API}/documents/{inv['id']}/payment-code").status_code in (403, 404)
    r = client.post(f"{API}/settings/region", json={"country": "AT"})
    assert r.status_code == 403 and r.json()["code"] == "admin_required"
    assert client.get(f"{API}/settings/region").status_code == 200
    login(client, "me")
    assert client.post(f"{API}/settings/region", json={"country": "AT"}).json()["country"] == "AT"
