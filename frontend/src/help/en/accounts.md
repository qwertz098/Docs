# Contracts & accounts

Under [Contracts & accounts](/accounts) Docs collects what belongs to a contract: **account, loan, pension, insurance, savings**.

- **Documents:** everything that mentions the contract number or IBAN belongs to it automatically; others can be linked by hand.
- **History:** values from the documents – balance per statement, expected pension per annual statement, remaining debt per annual loan statement, surrender value. Nothing is calculated; values from text are **proposals** (hollow dot in the chart), balances from statement files are confirmed at once.
- **Deadlines:** notice date and end of contract go to the phone calendar and become reminders.

## Accounts

Accounts are contracts of the kind "account". Their value is the **last known balance** from a statement. Bookings come from **statement files** (CAMT.053/052, MT940, CSV from online banking). Docs never connects to a bank.

- After an import Docs proposes which booking belongs to which open invoice (amount, invoice number, IBAN, name, date). **Only proposals:** you confirm, then the invoice is paid.
- "Without document" lists bookings that lack a receipt; link one or mark "needs no document".
- **Transfer:** tick open invoices, check them, create a **pain.001** file and upload it to your online banking.
- **GiroCode:** a QR code next to every open invoice for the banking app.
- **IBAN check:** check digits, length, bank (for German IBANs from the Bundesbank bank code file – the TXT file from bundesbank.de, which an administrator uploads under [Settings › Bank codes](/settings/bank-codes); without it IBANs are still checked, only bank name and BIC are missing) and your history – Docs warns when a known correspondent suddenly has a new IBAN. The real payee check is done by your bank.
