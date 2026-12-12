# Contracts & accounts

Under [Contracts & accounts](/accounts) Docs collects what belongs to a contract: **account, loan, pension, insurance, savings**.

- **Documents:** everything that mentions the contract number or IBAN belongs to it automatically; others can be linked by hand.
- **History:** values from the documents – balance per statement, expected pension per annual statement, remaining debt per annual loan statement, surrender value. Nothing is calculated; values from text are **proposals** (hollow dot in the chart), balances from statement files are confirmed at once.
- **Deadlines:** notice date and end of contract go to the phone calendar and become reminders.

## Accounts

Accounts are contracts of the kind "account". Their value is the **last known balance** from a statement. Bookings come from **statement files** (CAMT.053/052, MT940, CSV from online banking). Docs never connects to a bank.

- After an import Docs proposes which booking belongs to which open invoice (amount and currency, invoice number, payment reference, IBAN, name, date). **Only proposals:** you confirm, then the invoice is paid.
- "Without document" lists bookings that lack a receipt; link one or mark "needs no document".
- **Transfer:** tick open invoices, check them, create a **pain.001** file and upload it to your online banking. SEPA files are **euro only**.
- **Checked before you get it:** every pain.001 file (version 09 or 03, single or batch booking, instant) is checked against the rules of the ISO 20022 schema and the SEPA rules of the EPC and the German banks – element order, IBAN and BIC format, amounts, text lengths, the SEPA character set, euro, the sums. A file that fails is not offered. The official XSD files may not be passed on with Docs; an administrator can put them into the folder `DOCS_PAIN_XSD_DIR` (default `xsd` in the data folder), and Docs validates against them too. A test with a real bank is still pending – check the first file in your online banking before you send it.
- **Official schemas** (download them yourself, then into `DOCS_PAIN_XSD_DIR`): [ISO 20022 message catalogue](https://www.iso20022.org/iso-20022-message-definitions) for pain.001.001.09, the [ISO 20022 message archive](https://www.iso20022.org/catalogue-messages/iso-20022-messages-archive) for pain.001.001.03, the EPC's [SEPA Credit Transfer guidelines](https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook) (EPC132-08) and [SEPA Instant guidelines](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-instant-credit-transfer-scheme-customer-psp) (EPC122-16), and the German banks' [Anlage 3 of the DFÜ agreement](https://www.ebics.de/de/datenformate). [Settings › Bank codes](/settings/bank-codes) lists the same links and shows which schema files Docs found.
- **QR code** next to every open invoice for the banking app: the **GiroCode** for euro payments, the **Swiss QR-bill** for CHF or EUR to a Swiss or Liechtenstein IBAN (payee address and QR or RF reference are entered once at the invoice). **Read QR code** takes a QR-bill or GiroCode printed on the scanned invoice into the payment box.
- **IBAN check** for all IBAN countries, offline: length, structure and check digits; for 13 countries (e.g. France, Italy, Spain, Belgium, Poland) also the check digit of the account number. Bank name and BIC come from the built-in bank directory (Germany, Austria, Switzerland, France, Italy, Spain, the Netherlands, Belgium, the UK and more). For German IBANs an administrator can upload the Bundesbank bank code file (TXT from bundesbank.de) under [Settings › Bank codes](/settings/bank-codes); it wins and adds the place. Docs also checks your history and warns when a known correspondent suddenly has a new IBAN. The real payee check is done by your bank.

## Currencies

Every account and contract has a **currency** (EUR, CHF, GBP, …). Amounts are shown with their currency in your language's format. Bookings keep the currency of the statement.

## CSV from any bank

Every bank writes its CSV differently. Docs recognises common layouts from Germany, Austria, Switzerland, France, the Netherlands, Italy and Spain. For an unknown layout it shows the first rows and asks once which column is the date, the amount (or debit and credit), the name, IBAN, purpose and reference, how dates and amounts are written, the delimiter and the header line. Docs **remembers the columns per account**; "Forget CSV columns" if the bank changes its export.

## Country and tax year

Under [Settings](/settings) › Country you set where you file your taxes (without a setting Docs takes it from your language). The views "Tax last year" and "Tax this year" follow its **tax year**: United Kingdom from 6 April, Australia from 1 July, New Zealand, India and Hong Kong from 1 April, South Africa from 1 March, everywhere else the calendar year.

## Decimal sign and date format

Docs reads the decimal sign and the date format from the data, also for an unknown layout, and fills them in. An amount must fit the decimal sign: the other sign may only group thousands in threes (`1.044,70` with a decimal comma, `1,044.70` with a decimal point); anything else is refused, so a wrong setting never stores a wrong amount. Values that can be read two ways (`1.044` alone) and dates that fit two formats (`01/02/2026`) are marked in the preview, and the import waits until you confirm the decimal sign or the date format; a country preset settles them.
