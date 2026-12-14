"""The e-invoice adapter (einvoice.read) around the shared library werkbank-einvoice: the contract agreed with the
MiniERP session on 2026-12-13 – the output shape of MiniERP's reader ({result, warnings}; floats, ISO dates) plus
warning_codes, and the errors no_einvoice, unsupported_format, unreadable_xml. Every company, VAT id, IBAN, address and number here is invented (the IBANs are well-known test
IBANs with a valid checksum)."""
import io

import pytest

from conftest import pdf_with_text

UBL = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
 xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
 <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0</cbc:CustomizationID>
 <cbc:ID>UBL-2026-0001</cbc:ID>
 <cbc:IssueDate>2026-08-01</cbc:IssueDate>
 <cbc:DueDate>2026-08-31</cbc:DueDate>
 <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
 <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
 <cbc:BuyerReference>1-0001</cbc:BuyerReference>
 <cac:OrderReference><cbc:ID>B-2026-0003</cbc:ID></cac:OrderReference>
 <cac:AccountingSupplierParty><cac:Party>
  <cac:PostalAddress><cbc:StreetName>Musterweg 7</cbc:StreetName><cbc:CityName>Musterstadt</cbc:CityName>
   <cbc:PostalZone>12345</cbc:PostalZone><cac:Country><cbc:IdentificationCode>DE</cbc:IdentificationCode></cac:Country></cac:PostalAddress>
  <cac:PartyTaxScheme><cbc:CompanyID>DE987654321</cbc:CompanyID><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>
  <cac:PartyLegalEntity><cbc:RegistrationName>Probe Messtechnik AG</cbc:RegistrationName></cac:PartyLegalEntity>
 </cac:Party></cac:AccountingSupplierParty>
 <cac:AccountingCustomerParty><cac:Party>
  <cac:PartyLegalEntity><cbc:RegistrationName>Beispielkunde GmbH</cbc:RegistrationName></cac:PartyLegalEntity>
 </cac:Party></cac:AccountingCustomerParty>
 <cac:PaymentMeans><cbc:PaymentMeansCode>58</cbc:PaymentMeansCode>
  <cac:PayeeFinancialAccount><cbc:ID>DE89 3704 0044 0532 0130 00</cbc:ID></cac:PayeeFinancialAccount></cac:PaymentMeans>
 <cac:TaxTotal><cbc:TaxAmount currencyID="EUR">194.86</cbc:TaxAmount>
  <cac:TaxSubtotal><cbc:TaxableAmount currencyID="EUR">1026.00</cbc:TaxableAmount><cbc:TaxAmount currencyID="EUR">194.94</cbc:TaxAmount>
   <cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>19</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory>
  </cac:TaxSubtotal></cac:TaxTotal>
 <cac:LegalMonetaryTotal><cbc:LineExtensionAmount currencyID="EUR">1026.00</cbc:LineExtensionAmount>
  <cbc:TaxExclusiveAmount currencyID="EUR">1026.00</cbc:TaxExclusiveAmount><cbc:TaxInclusiveAmount currencyID="EUR">1220.94</cbc:TaxInclusiveAmount>
  <cbc:PayableAmount currencyID="EUR">1220.94</cbc:PayableAmount></cac:LegalMonetaryTotal>
 <cac:InvoiceLine><cbc:ID>1</cbc:ID><cbc:InvoicedQuantity unitCode="C62">3</cbc:InvoicedQuantity>
  <cbc:LineExtensionAmount currencyID="EUR">1026.00</cbc:LineExtensionAmount>
  <cac:Item><cbc:Name>Drucksensor PS-21</cbc:Name><cac:SellersItemIdentification><cbc:ID>PS21-0001/7</cbc:ID></cac:SellersItemIdentification>
   <cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>19</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:ClassifiedTaxCategory></cac:Item>
  <cac:Price><cbc:PriceAmount currencyID="EUR">342.00</cbc:PriceAmount></cac:Price></cac:InvoiceLine>
</Invoice>""".encode()

UBL_RESULT = {
    "format": "ubl", "profile": "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0", "number": "UBL-2026-0001",
    "type_code": "380", "issue_date": "2026-08-01", "due_date": "2026-08-31", "payment_terms": None, "currency": "EUR",
    "seller": {"name": "Probe Messtechnik AG", "vat_id": "DE987654321", "tax_number": None, "street": "Musterweg 7", "zip": "12345",
               "city": "Musterstadt", "country": "DE", "email": None, "iban": "DE89370400440532013000", "bic": None},
    "buyer": {"name": "Beispielkunde GmbH", "vat_id": None, "tax_number": None, "street": None, "zip": None, "city": None, "country": None,
              "email": None},
    "buyer_reference": "1-0001", "order_reference": "B-2026-0003",
    "lines": [{"pos": "1", "text": "Drucksensor PS-21", "description": None, "seller_item_id": "PS21-0001/7", "qty": 3.0, "unit": "C62",
               "unit_price": 342.0, "net": 1026.0, "tax_rate": 19.0, "tax_category": "S"}],
    "tax_groups": [{"rate": 19.0, "basis": 1026.0, "tax": 194.94, "category": "S"}],
    "totals": {"net": 1026.0, "tax": 194.86, "gross": 1220.94, "due": 1220.94}, "source": "xml", "confidence": 1.0}

CII = """<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
 xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
 xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
 <rsm:ExchangedDocumentContext><ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>urn:cen.eu:en16931:2017</ram:ID>
 </ram:GuidelineSpecifiedDocumentContextParameter></rsm:ExchangedDocumentContext>
 <rsm:ExchangedDocument><ram:ID>RE-2026-0815</ram:ID><ram:TypeCode>380</ram:TypeCode>
  <ram:IssueDateTime><udt:DateTimeString format="102">20261201</udt:DateTimeString></ram:IssueDateTime></rsm:ExchangedDocument>
 <rsm:SupplyChainTradeTransaction>
  <ram:IncludedSupplyChainTradeLineItem>
   <ram:AssociatedDocumentLineDocument><ram:LineID>1</ram:LineID></ram:AssociatedDocumentLineDocument>
   <ram:SpecifiedTradeProduct><ram:SellerAssignedID>KV-100</ram:SellerAssignedID><ram:Name>Kugelventil DN25</ram:Name></ram:SpecifiedTradeProduct>
   <ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>50.00</ram:ChargeAmount></ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement>
   <ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="C62">2</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery>
   <ram:SpecifiedLineTradeSettlement><ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>S</ram:CategoryCode>
    <ram:RateApplicablePercent>19</ram:RateApplicablePercent></ram:ApplicableTradeTax>
    <ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>100.00</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation>
   </ram:SpecifiedLineTradeSettlement>
  </ram:IncludedSupplyChainTradeLineItem>
  <ram:ApplicableHeaderTradeAgreement>
   <ram:BuyerReference>04011000-12345-34</ram:BuyerReference>
   <ram:SellerTradeParty><ram:Name>Muster Armaturen GmbH</ram:Name>
    <ram:PostalTradeAddress><ram:PostcodeCode>70173</ram:PostcodeCode><ram:LineOne>Hauptstr. 1</ram:LineOne><ram:CityName>Stuttgart</ram:CityName>
     <ram:CountryID>DE</ram:CountryID></ram:PostalTradeAddress>
    <ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">DE123456789</ram:ID></ram:SpecifiedTaxRegistration></ram:SellerTradeParty>
   <ram:BuyerTradeParty><ram:Name>Beispiel Technik GmbH</ram:Name></ram:BuyerTradeParty>
   <ram:BuyerOrderReferencedDocument><ram:IssuerAssignedID>B-2026-0042</ram:IssuerAssignedID></ram:BuyerOrderReferencedDocument>
  </ram:ApplicableHeaderTradeAgreement>
  <ram:ApplicableHeaderTradeDelivery/>
  <ram:ApplicableHeaderTradeSettlement>
   <ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode>
   <ram:SpecifiedTradeSettlementPaymentMeans><ram:TypeCode>58</ram:TypeCode>
    <ram:PayeePartyCreditorFinancialAccount><ram:IBANID>DE02120300000000202051</ram:IBANID></ram:PayeePartyCreditorFinancialAccount>
   </ram:SpecifiedTradeSettlementPaymentMeans>
   <ram:ApplicableTradeTax><ram:CalculatedAmount>19.00</ram:CalculatedAmount><ram:TypeCode>VAT</ram:TypeCode><ram:BasisAmount>100.00</ram:BasisAmount>
    <ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>19</ram:RateApplicablePercent></ram:ApplicableTradeTax>
   <ram:SpecifiedTradePaymentTerms><ram:DueDateDateTime><udt:DateTimeString format="102">20261231</udt:DateTimeString></ram:DueDateDateTime>
   </ram:SpecifiedTradePaymentTerms>
   <ram:SpecifiedTradeSettlementHeaderMonetarySummation><ram:LineTotalAmount>100.00</ram:LineTotalAmount>
    <ram:TaxBasisTotalAmount>100.00</ram:TaxBasisTotalAmount><ram:TaxTotalAmount currencyID="EUR">19.00</ram:TaxTotalAmount>
    <ram:GrandTotalAmount>119.00</ram:GrandTotalAmount><ram:DuePayableAmount>119.00</ram:DuePayableAmount>
   </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
  </ram:ApplicableHeaderTradeSettlement>
 </rsm:SupplyChainTradeTransaction>
</rsm:CrossIndustryInvoice>""".encode()

CII_RESULT = {
    "format": "cii", "profile": "urn:cen.eu:en16931:2017", "number": "RE-2026-0815", "type_code": "380", "issue_date": "2026-12-01",
    "due_date": "2026-12-31", "payment_terms": None, "currency": "EUR",
    "seller": {"name": "Muster Armaturen GmbH", "vat_id": "DE123456789", "tax_number": None, "street": "Hauptstr. 1", "zip": "70173",
               "city": "Stuttgart", "country": "DE", "email": None, "iban": "DE02120300000000202051", "bic": None},
    "buyer": {"name": "Beispiel Technik GmbH", "vat_id": None, "tax_number": None, "street": None, "zip": None, "city": None, "country": None,
              "email": None},
    "buyer_reference": "04011000-12345-34", "order_reference": "B-2026-0042",
    "lines": [{"pos": "1", "text": "Kugelventil DN25", "description": None, "seller_item_id": "KV-100", "qty": 2.0, "unit": "C62",
               "unit_price": 50.0, "net": 100.0, "tax_rate": 19.0, "tax_category": "S"}],
    "tax_groups": [{"rate": 19.0, "basis": 100.0, "tax": 19.0, "category": "S"}],
    "totals": {"net": 100.0, "tax": 19.0, "gross": 119.0, "due": 119.0}, "source": "xml", "confidence": 1.0}


def _zugferd(xml: bytes, name: str = "factur-x.xml") -> bytes:
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf_with_text("Rechnung RE-2026-0815"))))
    w.add_attachment(name, xml)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_ubl_with_the_sum_warning():
    from app import einvoice
    out = einvoice.read(UBL, "rechnung.xml")
    assert out == {"result": UBL_RESULT, "warnings": ["Net plus tax does not give the gross amount."], "warning_codes": ["sum_mismatch"]}
    assert einvoice.read(UBL, "rechnung.xml", "de")["warnings"] == ["Netto plus Steuer ergibt nicht den Bruttobetrag."]
    import werkbank_einvoice
    assert set(einvoice.LANGS) == {"en", "de", "fr", "es", "it", "zh", "ja"}  # the app's seven languages, all in the library
    for lang in einvoice.LANGS:
        assert set(werkbank_einvoice.messages(lang)) == set(einvoice.WARNING_CODES) and all(werkbank_einvoice.messages(lang).values()), lang


def test_cii_en16931():
    from app import einvoice
    assert einvoice.read(CII, "x.xml") == {"result": CII_RESULT, "warnings": [], "warning_codes": []}


def test_cii_embedded_in_a_pdf():
    from app import einvoice
    out = einvoice.read(_zugferd(CII), "rechnung.pdf")
    assert out["result"] == CII_RESULT and out["warnings"] == []  # structured data: source "xml" also inside a PDF
    assert einvoice.read(_zugferd(UBL, "xrechnung.xml"), "r.pdf")["result"]["number"] == "UBL-2026-0001"


def test_credit_note_and_more_checks():
    from app import einvoice
    credit = (UBL.replace(b"<Invoice xmlns=\"urn:oasis:names:specification:ubl:schema:xsd:Invoice-2\"",
                          b"<CreditNote xmlns=\"urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2\"")
              .replace(b"</Invoice>", b"</CreditNote>").replace(b"InvoiceTypeCode>380</cbc:InvoiceTypeCode", b"CreditNoteTypeCode>381</cbc:CreditNoteTypeCode")
              .replace(b"cac:InvoiceLine", b"cac:CreditNoteLine").replace(b"cbc:InvoicedQuantity", b"cbc:CreditedQuantity"))
    r = einvoice.read(credit)["result"]
    assert r["type_code"] == "381" and r["lines"][0]["qty"] == 3.0
    bare = {"number": None, "issue_date": None, "seller": {}, "currency": None, "totals": {"net": 10.0, "tax": 1.9, "gross": None},
            "lines": [{"net": 5.0}]}
    assert einvoice.check_codes(bare) == ["lines_mismatch", "no_number", "no_issue_date", "no_seller", "no_currency", "no_gross"]
    assert einvoice.check(bare, "de")[0][0] == "Die Positionen ergeben 5.00, die Rechnung nennt netto 10.00 (Zu-/Abschläge oder Nebenkosten?)."
    assert einvoice.check({**bare, "lines": [{"net": 10.04}]})[1][0] == "no_number"  # lines may differ by 5 cents


@pytest.mark.parametrize("data,code,detail", [
    (pdf_with_text("Ein Brief"), "no_einvoice", "The file contains no electronic invoice (embedded XML)."),
    (b"<Foo/>", "unsupported_format", 'The XML format "Foo" is not supported (expected: CII or UBL).'),
    (b"<Invoice><ID>1</Invoice", "unreadable_xml", None),
    (b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><Invoice>&a;</Invoice>', "unreadable_xml", None),
    (b"just text", "no_einvoice", None),
])
def test_errors(data, code, detail):
    from app import einvoice
    with pytest.raises(einvoice.EInvoiceError) as exc:
        einvoice.read(data, "file")
    assert exc.value.code == code
    if detail:
        assert exc.value.detail == detail
    with pytest.raises(einvoice.EInvoiceError) as exc:
        einvoice.read(_zugferd(b"<Invoice><ID>1</Invoice"), "r.pdf")
    assert exc.value.code == "unreadable_xml" and exc.value.detail.startswith("The embedded XML cannot be read: ")


def test_through_the_sandbox_worker():
    """The reader also runs as the sandbox's op (in its own process there); errors come back as {error: {code, detail}}."""
    from app import sandbox_server
    assert sandbox_server.work("einvoice", CII, "x.xml", "")["result"]["number"] == "RE-2026-0815"
    assert sandbox_server.work("einvoice", b"<Foo/>", "x.xml", "")["error"]["code"] == "unsupported_format"
