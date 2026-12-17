# Paying and bank files

Contracts and money are the ERP's business: Docs is the place where the papers are. A document belongs to a contract by a **tag** (for example "Riester" or "Car insurance"); Docs keeps no contracts, accounts or bookings of its own. What belongs to the document stays in Docs.

## Paying an invoice

- **Recognised in the document:** due date, amount, IBAN and payee are read and offered as suggestions on the stack; deadlines can become [reminders](/help/reminders).
- **QR code for the banking app** next to every open invoice: the **GiroCode** for euro payments, the **Swiss QR-bill** for CHF or EUR to a Swiss or Liechtenstein IBAN (payee address and QR or RF reference are entered once at the invoice). Payee, IBAN, amount and purpose can be changed in the box; the code follows at once. **Read QR code** takes a QR-bill or GiroCode printed on the scanned invoice into the box.
- **IBAN check** for all IBAN countries, offline: length, structure and check digits; for 13 countries (e.g. France, Italy, Spain, Belgium, Poland) also the check digit of the account number. Bank name and BIC come from the built-in bank directory (Germany, Austria, Switzerland, France, Italy, Spain, the Netherlands, Belgium, the UK and more). For German IBANs an administrator can upload the Bundesbank bank code file (TXT from bundesbank.de) under [Administration › Bank codes](/admin/bank-codes); it wins and adds the place.
- **Payee check light:** Docs compares with the payees of your own invoices and warns when a known correspondent suddenly has a new IBAN, or a known IBAN another name. The real payee check is done by your bank.

Docs pays nothing and books nothing: you pay in your banking app, and the tag "paid" (or the workflow button "Paid") marks the invoice.

## Bank files are documents

Statements and payment files from and for the bank stay in Docs as documents:

- **Bank statement:** camt.053 and camt.052 (XML), MT940 (`.sta`) and CSV from online banking (the common layouts of German, Austrian, Swiss, French, Dutch, Italian and Spanish banks).
- **Payment file:** pain.001 (SEPA credit transfers), for example made by the ERP.

Docs recognises them when they are stored and sets the document type with the **account (IBAN)**, the **period** or the **execution date**, the **total** (one per currency, never added up) and the **number of entries** – searchable and taggable like any other document. Opened, they show as a **table** (date, amount, counterparty, purpose) instead of XML or CSV; the original file stays one click away. A CSV whose layout Docs does not know stays an ordinary CSV document. Docs books nothing and matches nothing.

## E-invoices

An **e-invoice** – an XRechnung (XML) or a PDF with the invoice data attached (ZUGFeRD, Factur-X) – brings its values along: number, invoice date, due date, gross, net and tax amount with currency, the seller with VAT ID and IBAN, buyer and order reference, and whether it is an invoice or a credit note. Docs offers them as values **from the e-invoice**, ahead of what it reads in the text: filing on the stack takes them, and on the document **Take over** fills in what is still empty – a value you set yourself always stays. An XRechnung without a PDF shows as a **table** of its lines, taxes and totals; a PDF keeps its pages and shows the e-invoice data below. Hints such as "net plus tax does not give the gross amount" show on the document, in your language. Docs books nothing. For viewing, downloading and sending, Docs lays an XRechnung without a PDF out as a readable **PDF** – seller, recipient, lines, taxes, totals, payment and the hints. Every page says that Docs made it from the XML; the XML file stays the original and is the invoice that counts (**Original** downloads it).

## Currencies

Every invoice keeps its **currency** (EUR, CHF, GBP, …); amounts are shown with it in your language's format. The GiroCode is euro only; the Swiss QR-bill takes CHF and EUR.

## Country and tax year

Under [Settings](/settings) › Country you set where you file your taxes (without a setting Docs takes it from your language). The views "Tax last year" and "Tax this year" follow its **tax year**: United Kingdom from 6 April, Australia from 1 July, New Zealand, India and Hong Kong from 1 April, South Africa from 1 March, everywhere else the calendar year. An IBAN from another country gets the note "account abroad".
