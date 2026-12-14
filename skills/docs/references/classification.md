# Classification, recognition and learning

## Where suggestions come from

When a document is stored or read again, Docs fills `suggestions` (`document_get`):

```json
{"doc_type": {"value": "invoice", "source": "rules", "check": "found"},
 "correspondent": {"value": "Stadtwerke", "source": "rule", "check": "found", "why": {"by": "learned", "words": ["kwh", "zählernummer"]}},
 "amount": {"value": 1044.7, "source": "rules", "check": "found"},
 "tags": [{"name": "Haus", "group": "Objekte", "existing": true, "source": "rule"}],
 "_notes": ["Language model not usable: …"]}
```

- `source`: `rules` (patterns on the text), `rule` (a matching rule or learned words of an existing tag,
  correspondent or type), `llm` (the language model, if one is set up). `why.by`: `rule`, `name` (its name occurs),
  `learned` (words learned in this space).
- `check: "found"` – the value occurs in the text; `check: "check"` – it does not, look at the document. Keys that
  start with `_` (`_recipient`, `_notes`) are not values.
- `existing: false` on a tag or correspondent from the model means a *new* name. Prefer an existing one.
- `document_suggest` renews suggestions from the stored text. `document_reread` first **replaces the stored text**
  with a fresh recognition (also a text set from outside), may take an ASN from the label's QR code or text, and refreshes the
  exact fields of a bank file; type, dates and amount a person set stay. `document_set_text` replaces the text with
  yours – only when yours is clearly better (e.g. you read a poor scan from `document_page_image`), and say so.
  Values change only with `document_apply_suggestions` or `document_update`.
- `document_apply_suggestions` without `keys` applies **every** suggestion (and fires "filed" workflows). Pass
  `keys` (`doc_type`, `correspondent`, `doc_date`, `due_date`, `amount`, `currency`, `title`, `tag:<name>`, or
  `tags` for all tags). `invoice_number` and `iban` go into `fields`. `asn` sets the archive number from a label's QR
  code or text: Docs suggests it (`source: "qr"` or `"text"`, `check: "check"`, `label`, `range_id`, `conflict`:
  `asn_taken`, `asn_differs`, or `asn_unlikely` – not written like a label of its range, or far beyond the range's next
  number, such as the "ASN 202512345" of a delivery notice) instead of overwriting an ASN, taking a number another
  document has or moving the number range – ask the person which is right. Without `keys` a suggestion to check is
  left out; only `keys: ["asn"]` takes it.
- A correspondent or type the person **gave with the file** (a folder level of the folder script, a `#korrespondent=`
  or `#dokumentart=` mail marker) is listed in `suggestions._given`; applying all suggestions leaves it, only naming
  its key replaces it – do that only when the person asks.

## Document types

Codes that come with Docs: `invoice`, `contract`, `letter`, `receipt`, `till_receipt` (till receipt, "Kassenbon"),
`insurance`, `tax`, `payslip`, `statement`,
`reminder` (payment reminder, "Mahnung"), `credit_note` (credit note, "Gutschrift"), `other`; bank files get
`statement` or `payment_file` (exact, not a guess). An administrator may add more (`doc_type_create`).
`document_update` with an unknown code **creates** a new type – use `doc_type_list`. An installation whose person made
their own type for reminders or credit notes before (named "Mahnung", "Zahlungserinnerung", "Gutschrift", "Avoir",
"Credit note" …) keeps it and gets no built-in one; suggestions and `document_update` with `reminder` or
`credit_note` then use the person's type (its own code, e.g. `mahnung`). The same holds for `till_receipt` and a type
named "Kassenbon", "Kassenzettel", "Ticket de caisse", "Scontrino", "レシート" ….

A receipt whose picture or PDF carries the German **TSE code** (KassenSichV, starts with `V0;`) gets its values from
the code, read locally: `doc_date` (the local German date of the end of the transaction), and for a sale (`kind`
`Beleg`) `amount` (the total of the gross amounts), `currency` `EUR` and `doc_type` `till_receipt`, each with
`source: "receipt_qr"` and `check: "found"`. The rest is in `fields._receipt`: `time`, `amounts` per VAT category
(`normal` 19 %, `reduced` 7 %, `average_24_1_3` 10.7 %, `average_24_1_2` 5.5 %, `zero`), `payments` (`cash`,
`non_cash`), `client_serial` (the till), `tse_serial`, `transaction`, `signature_counter`, `warnings`
(`payments_mismatch`: payments and total differ, e.g. change; the signature is not checked).

The rules go through these in order and take the first that fits: payslip ("Entgeltabrechnung", "Lohnabrechnung",
"payslip"); tax notice ("Steuerbescheid", "Bescheid für 2025 über", "tax assessment"); **payment reminder** and
**credit note** – only when named at the start of a line in the first 1500 characters (the subject, also after
"Betreff:", "Subject:", "Objet :", "Oggetto:", "Asunto:"):

- `reminder`: "Mahnung", "1./2./Letzte Mahnung", "Zahlungserinnerung", "payment reminder", "Relance", "Rappel de
  paiement", "Sollecito (di pagamento)", "Recordatorio de pago", "督促状", "催款"; a bare "Reminder", "Rappel" or
  "Recordatorio" only with an ordinal ("Final reminder", "Second reminder", "1er rappel") – alone it also heads an
  appointment.
- `credit_note`: "Gutschrift", "Stornorechnung", "credit note", "credit memo", "Avoir n° …", "Note de crédit",
  "Nota di credito", "Nota de crédito", "Nota de abono"; "Rechnungskorrektur" / "Korrekturrechnung" only when the
  text credits ("Gutschrift", "zu Ihren Gunsten", "erstatten", "Guthaben" or a negative total), else it is an invoice.
  Not when an invoice heading comes first (an invoice line "Gutschrift aus Vormonat -3,00") or the text is a bank
  statement ("Kontoauszug": its bookings say "Gutschrift").

Then invoice ("Rechnung" – not "Berechnung", "Verrechnung", "Anrechnung", "Umrechnung", "Hochrechnung" … –,
"invoice"); insurance named near the top ("Versicherung", "insurance"); contract; till receipt ("Kassenbon",
"Kassenzettel", "KassenSichV"); receipt ("Quittung", "Beleg"); insurance anywhere; tax
office ("Finanzamt"); letter ("sehr geehrte", "dear"). A reminder or credit note heading beats a type learned from
the sender's words (a supplier's reminders share every word with its invoices); a matching rule a person set
(`any`, `all`, `exact`, `regex`) still beats it. So:

| Document | Rules suggest | Usually right |
|---|---|---|
| Payment reminder with "Mahnung" as its subject | `reminder` | `reminder`: the reminder of an invoice, not a new invoice – no new cost, no second payment |
| Credit note with "Gutschrift" as its heading | `credit_note` | `credit_note`: money back, counted negative by objects |
| Reminder or credit note that says so only in the running text | the type of the words (often `invoice`, `letter`) | set `reminder` / `credit_note` |
| Invoice with "Mahnung" only in its small print | `invoice` | `invoice` |
| Contract or offer that mentions "Rechnung" | `invoice` | `contract` / `letter` |
| Insurer's invoice ("Beitragsrechnung") | `invoice` | `invoice` or `insurance`, as the person files them |
| Annual utility statement | `invoice` | `invoice`; the cost is the period total (see objects-and-costs.md) |

Learned or rule matches of a type (`why`) beat the plain word rule, except as said above for reminders and credit
notes.

## Dates

- `doc_date` from the rules is the **letter's date**: the date after a place ("Berlin, den 3. März 2025", "Paris, le
  …"), after "Datum:", "Date:", "Rechnungsdatum", "Invoice date" …, or alone on a line in the head. Due dates,
  periods ("vom … bis", "01.03. – 31.03."), birth dates, "gültig bis", order and delivery dates and "Ihr Schreiben
  vom …" are skipped; a date more than 14 days ahead is never the letter date. Without a clear letter date the
  likeliest date comes as `check` – check it against the letterhead.
- Read: dots (`31.12.2025`, `31. 12. 25`), ISO and year first (`2025-12-31`, `2025/12/31`), slashes and dashes
  (`31/12/2025`), month names full and short in English, German, French, Spanish and Italian ("31 Dec 2025",
  "December 31, 2025", "31. Dezember 2025", "1er mars 2025", "3 de abril de 2025", "3 aprile 2025") and 年月日
  (also Chinese numerals and the Japanese eras 令和/平成). Two-digit years are 20yy unless that lies ahead (then 19yy).
- **Slashes depend on the country** (`region_get`): month first in the USA, year first in China, Japan, Korea, day
  first elsewhere. `04/03/2025` is `check` unless a country is set in the settings (then `found`); `14/03/2025`
  has only one reading. Dots always mean day first.
- `due_date` comes after "fällig", "zahlbar bis", "due", "payable by", "échéance", "vencimiento", "scadenza",
  "支払期限", "到期日" … "Zahlbar vom … bis …" is a payment window, not the accounting period (that matters for costs).
- Year words that are **not** the document's year: "Vorjahr 2023", "Baujahr 2019", "seit dem Jahr 2020",
  "Geschäftsjahr" of the sender.

## Amounts

- The rules take the **largest** number after total words ("Gesamt", "Summe", "Total", "Betrag", "Rechnungsbetrag",
  "zu zahlen", "amount due", "Brutto"). Usually the gross amount, but on a statement it may be a sum of earlier
  payments, a yearly total next to the monthly advance, or the balance instead of the cost.
- Gross, net, VAT: Docs keeps one `amount` per document – the amount of the document as the person pays it (gross).
  Net and VAT are not separate columns; put them into `fields` only when the person asks, and never compute VAT
  yourself without saying so.
- Written forms the rules read: `1.234,56` (German), `1,234.56` (English), `1'234.56` / `1’234.56` (Swiss),
  `1 234,56` (French, also with a no-break space), `1234,56`, `1234.56`. An amount needs two decimals or thousands
  groups. One separator before exactly three digits and nothing after (`1,234`, `1.234`) is read as **thousands**
  (1234), since amounts have at most two decimals; check such a value against the text. A date is never an amount.
- A minus sign is kept (`-50,00`). A credit note's `amount` is what it credits, always **positive** (the rules take
  the line with the largest absolute value, also from "Gesamt -20,00"); objects count a credit note as a negative
  cost. A payment reminder's amount repeats the invoice's (plus fees): never count or pay it a second time.
- Amounts must be finite and below 10^12 (`bad_amount`); Docs keeps two decimals.

## Currency

- The rules recognise **EUR, CHF, USD and GBP** by code (`EUR`, `CHF` …), symbol (€, $, £, "Fr.", "SFr.") or name
  ("Euro", "Franken", "Dollar"), as whole words only ("eur" inside "Neuregelung" is none). The currency written next
  to the amount wins; else the one the text names most; two named equally often give none. "Fr." counts only next to
  the amount (it also means Frau or Freitag), and "$" is read as USD. Other currencies come from the model, a payment
  QR code (`document_payment_qr`) or bank files.
- Write ISO 4217 codes (`EUR`, `CHF`, `USD`). `document_update` takes a known code in any case (`chf` becomes `CHF`)
  and refuses a symbol, a name or an unknown code with 400 `bad_currency`; clear the currency with `clear`.
- A document without currency is "currency unknown". `document_payment` assumes EUR then (CHF for a Swiss or
  Liechtenstein IBAN) – confirm the currency before a payment code is made.

## Correspondents and tags

- Correspondents and tags are shared by all spaces. `document_update` with a new correspondent name and
  `document_tag` with a new tag name create them. Look for the existing spelling first (`correspondent_list`,
  `tag_list` with counts); "Stadtwerke Musterstadt" and "Stadtwerke Musterstadt GmbH" become two correspondents.
- The rules' correspondent is the first words of the first text line – often the sender, sometimes the recipient's
  own name or a heading ("Rechnungsbetrag"). Prefer a pool match (`source: "rule"`) or the letterhead.
- Status tags: `todo` (tasks), `done`, `important`, `unpaid`, `paid`, `tax`. Workflow buttons (`document_buttons`,
  `document_press`) may set several at once (e.g. "Paid"); read what a button does before pressing it.
- A contract's documents carry the contract's tag; Docs keeps no contract records.

## Duplicates

- A byte-identical file in the same space is refused (409 "already stored (document <id>)").
- **Possible duplicates** are marked, never removed: `document_get` lists `duplicates` (`id`, `title`, `reason`:
  `facts` = same correspondent, date and amount; `text` = at least 85 % the same text, dates and amounts not
  contradicting; `facts+text`; `score`), and `document_list` with `duplicates: true` lists every document that has
  one. Only documents of the same space are compared; documents made from each other's pages (split, merge,
  separator sheets) never are.
- A mark is a hint, not proof: compare the two (text, invoice number, date, amount) and tell the person. Do not trash
  either yourself (`document_delete` is a proposal anyway). When the person says they are different, mark it with
  `document_not_duplicate` (`other_id`; `undo: true` takes it back) – the hint then stays away.
- An invoice and its payment reminder, or two monthly invoices of one sender, are usually **not** marked (different
  type, date or amount) – before counting or paying, still compare correspondent, number, date and amount.
- **Incomplete scans:** every page of one document is also in another of the same space that has more pages (a bundle
  scanned again because a sheet was forgotten; compared page by page: text with its numbers, or the page picture when
  there is no text). `document_get` lists `incomplete` (`role`: `incomplete` = this one lacks pages, `complete` = the
  other one does; `extra_pages`: the pages only the complete one has), `document_list` with `incomplete: true` lists
  the incomplete ones. Such a pair is not also listed under `duplicates`. Check the pages named, then
  `document_incomplete_accept` (`id` = the incomplete one, `other_id`; `dry_run: true` first: `carry` and
  `conflicts`) – for an agent a proposal a person confirms; it carries over tags, type, correspondent, dates, amount,
  own and custom fields, the ASN with its range, place, retention, note, reminders and reply links where the complete one has none, asks via
  `choose` (`incomplete` | `complete`) where both differ, then trashes the incomplete one. `undo: true` takes it back.
  Not the same bundle: `document_not_incomplete`.

## Learning

What is learned is per space and never crosses spaces; `learned_list` shows it (suggestion words, shared-inbox
recipient variants, cost categories, how often each was used and corrected).

- **Suggestion words** (tags, correspondents, types with matching `auto`): learned from the documents of the space
  that carry the entry, once **two** documents carry it; a word must occur in at least 60 % of them and be rare in
  the space's other documents. Two wrong assignments can therefore create a wrong rule. Matching `none`, `any`,
  `all`, `exact`, `regex` are set by people and never learned.
- **Shared inbox recipients**: each assignment teaches the lines of the address block; a variant decides alone after
  `SURE_AFTER` = 2 identical assignments, if no other target has the same variant. "Wrong recipient"
  (`shared_inbox_return`) unteaches it and blocks it from being sure again.
- **Cost categories**: learned from confirmed costs of the space's objects of one kind; a document counts once per
  category (also when it belongs to two objects); trashed documents teach nothing. Confirming a category different
  from a learned suggestion is counted as a correction.
- Correcting a learned suggestion with `document_update` is counted on the Learned page – that is fine and wanted.

Rules for you:

1. One document wrong is a mistake; the same mistake twice is a rule. Before giving more than a few documents the
   same tag, type, correspondent, recipient or cost category, show the list and get a yes.
2. Never tag or assign "to try it". Undo a mistake right away (`document_tag` with `remove`, `document_update`).
3. Do not mass-apply suggestions that came from learned words without reading the documents.
4. To make Docs forget, propose `learned_forget` (one entry, `key` like `tag:<id>`, `correspondent:<id>`,
   `doc_type:<id>`, `cost:<kind>:<category>`) or `learned_reset` (a section of a space); a person confirms.
