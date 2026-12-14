# Currencies and amounts

## The rule

**Never add amounts in different currencies.** 100 EUR + 100 CHF is not 200 of anything. Every sum you report is
per currency; a list with several currencies gets one total per currency, side by side.

## How Docs reports amounts

| Where | Amount | Currency |
|---|---|---|
| Document (`document_list`, `document_get`) | `amount` | `currency` (ISO 4217 or empty) |
| Object (`object_list`, `object_get`) | `this_year`, `last_year`, `table.values`, `table.totals`, `table.per_unit` | all in `currency`, the currency most confirmed costs are in |
| Object, other currencies | `this_year_others`, `last_year_others` (`{currency: amount}`), `table.others` (`{currency: {year: amount}}`) | named per entry; never part of the totals |
| Object CSV (`object_export`) | with several currencies: rows `Total EUR`, `Total CHF`, `per m² EUR` … (in the person's language: `Summe EUR` …) | in the row name |
| Bank file (`document_bank_file`, fields) | each entry's `amount`; `total`, `closing_balance`; `total_others` | each entry's `currency`; `total` is in the file's `currency` (the most common one), `total_others` is `{currency: amount}` for the others |
| Payment (`document_payment`, `document_payment_code`) | `amount` | `currency` |

- A cost of an object without currency counts as the object's main currency. A document without currency is
  **unknown**, not EUR: list it apart ("3 documents without currency: …") and ask.
- A bank file's `total` sums only the entries in its `currency` (and those without one); every other currency has its
  own total in `total_others`. Report them side by side.
- `document_payment` assumes EUR when an invoice has no currency (CHF for a Swiss or Liechtenstein IBAN). Confirm
  the currency before making a payment code: a GiroCode is euro only (409 `not_euro`), a Swiss QR-bill takes CHF or
  EUR.

## Converting

Docs never converts. Convert only when the person gives you the **rate and its source** (e.g. "ECB reference rate
of 31.03.2026: 1 EUR = 0.9412 CHF"). Then:

- show the original amounts per currency, the rate, its source and date, and the converted result, marked as
  converted;
- never write a converted amount into Docs (`document_update`, `object_cost_save`) as if the document said so;
- do not look a rate up on the web with document data in the request (no contact data or content goes outside).

## Rounding

- Docs keeps amounts with **two decimals** (`Numeric(14, 2)`); values are rounded to cents when stored (Python
  `Decimal.quantize`, half to even: 0.125 → 0.12). Currencies with three decimals (KWD, BHD …) lose the third;
  currencies without decimals (JPY) carry `.00`.
- Tools answer amounts as JSON numbers. Add them as decimals or integer cents, never by summing binary floats, and
  round only the final figure.
- A cost spread over two years is split by days, each part rounded to cents, the rounding rest in the last year: the
  parts add up to the amount exactly. Do not "correct" a 0.01 difference.
- Per m² and per 100 km are rounded to cents.

## Limits and invalid values

- An amount must be a finite number below 10^12 (positive or negative). NaN, Infinity, `1e400`, `1e20` and text
  that is no number are refused with 400 `bad_amount` (`document_update`, `object_cost_save`); a value read from a
  letter, workflow step or QR code that is no amount is left empty.
- Bank files: an amount that is no finite number below 10^12 makes the file "not readable" (it stays an ordinary
  document with a note).
- Write currencies as ISO 4217 codes (`EUR`, `CHF`, `USD`, `GBP`). Not "€", "Euro" or "Fr.": `document_update` and
  `object_cost_save` refuse anything that is not a known code with 400 `bad_currency` (case does not matter).
  `object_cost_save` with `currency: ""` sets the object's main currency (EUR when it has none).

## Signs

- Documents and costs: positive = money paid or owed. A credit note's document `amount` is positive (what it
  credits, as letters print it); as an object's cost it is negative – Docs proposes it so when the document's type
  is `credit_note`. Another refund: negative, decided with the person.
- Bank files: **negative = money out (debit), positive = money in (credit)**, already applied by Docs:
  - camt.053/052: `CdtDbtInd` `DBIT` → negative; a reversal (`RvslInd` true) flips the sign again. The closing
    balance (`CLBD`/`CLAV`) is negative when `DBIT`.
  - MT940: `:61:` with `D` or `RC` (reversal of credit) → negative, `C` or `RD` → positive; closing balance `:62F:`
    / `:62M:` with `D` → negative.
  - CSV: one amount column with its sign (also `-12,00`, `12,00-` or `(12,00)`), a debit/credit pair (credit minus
    debit), or a sign column (`S`, `D`, `Soll`, `Debit`, `Af`, `-` … mark a debit).
  - pain.001 (transfers you send): amounts are positive; with one currency `total` is the control sum (`CtrlSum`),
    else the sum; with several, `total` and `total_others` are the sums of the rows per currency.
- A statement's `total` is the net movement of its entries, **not** the balance; the balance is `closing_balance`
  on `closing_date` (camt and MT940 only).

## Decimal comma, decimal point, thousands

- In text: `1.234,56` (German), `1,234.56` (English), `1'234.56` (Swiss), `1 234,56` (French). Read the convention
  of the document's country and language; when a value can be read two ways ("1.234", "2,500") and nothing on the
  page decides, ask.
- Docs' rules read all of these; `1,234` and `1.234` without decimals are taken as 1234 (thousands) – compare such
  a suggested amount with the text.
- Bank CSV: the layout's preset fixes the decimal sign (German, Austrian, French, Italian, Spanish, Dutch: comma;
  Swiss and generic: point). A row whose amount contradicts it, or would get more than two decimals, means the file
  is not taken as a statement at all (it stays an ordinary CSV document) instead of showing a wrong amount. MT940
  always uses a comma, camt and pain a point.
- When you write an amount into a tool, send a JSON number (`1234.56`), never a formatted string.
