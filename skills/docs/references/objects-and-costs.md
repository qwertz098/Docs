# Objects and their costs

Docs keeps objects deliberately simple: an object bundles its documents and keeps its costs roughly, per year and
category. No renting, tenants, bookkeeping or service-charge statements – programs that do more (the ERP, a landlord
app) read objects, documents and costs through the API and MCP and keep their own records.

## Kinds and categories

`object_kinds` lists the kinds with their cost categories (`key`, `name`, recognition words):

| Kind (`kind`) | Reference | Built-in categories (`key`) |
|---|---|---|
| `property` (Immobilie) | `area`: living area in m², costs per m² | `electricity`, `gas`, `water`, `heating`, `waste`, `street_cleaning`, `property_tax`, `insurance`, `repair` |
| `vehicle` (Fahrzeug) | `odometer`: costs per 100 km | `fuel`, `insurance`, `vehicle_tax`, `workshop`, `inspection`, `tyres`, `parking`, `financing` |

Administrators may add kinds and categories (`object_kind_save`, shared master data); built-in categories stay.
Use only keys of the object's kind; anything else answers 400 `bad_category`.

## Which documents belong to an object

- An object lives in a **space** (its rights are the space's) and has its **own tag**, created with it
  (`object_save`; an existing label of that name is taken over).
- Its documents are the documents **of the same space** that carry its tag and are not in the trash. The same tag on
  a document of another space does **not** count – do not "fix" that by moving documents; ask the person.
- Objects are never kept in the shared inbox (400 `inbox_space`).
- To add a document: `document_tag` with the object's tag (a write). To remove it: take the tag off. A cost a person
  decided on (`confirmed`, `ignored`) is then **set aside, never deleted**: not counted, not in `costs` or `table`, and
  it comes back unchanged (amount, period, category, state) when the document carries the tag again. A `proposed`
  cost is dropped and read again then. Moving the document to another space does the same. Trashing keeps the row (a
  restore brings it back), but a trashed document does not count. A cost set aside teaches no category.

## The cost Docs reads from each document

When a document gets the object's tag (or, for documents tagged another way – mail, import, a rule –, when
`object_list` or `object_get` next sees it), Docs reads **one** cost row, state `proposed`:

- `amount` / `currency`: the document's amount and currency (else the suggested ones). A value that is no amount
  (NaN, Infinity, ≥ 10^12) is left empty.
- **period** (`period_from`, `period_to`), in this order:
  1. a named accounting period: "Abrechnungszeitraum", "Leistungszeitraum", "Zeitraum", "Periode", "billing period"
     followed by a range (`01.01.2024 – 31.12.2024`, `bis`, `to`, `until`, ISO dates too);
  2. a bare "vom … bis …" / "from … to …" that is **not** a payment window ("zahlbar", "Zahlung", "fällig",
     "überweisen", "Abbuchung", "payable", "payment", "due" just before it);
  3. a year only where the words say it is the letter's year: "Kalenderjahr 2025", "Abrechnungsjahr",
     "Veranlagungsjahr", "Beitragsjahr", "Erhebungsjahr", "Jahresabrechnung", "für das Jahr 2025", "for the year",
     "Abrechnung für 2024", "statement for" → 1 January to 31 December. Never "Vorjahr 2023", "Baujahr 2019",
     "seit dem Jahr 2020";
  4. otherwise the document date (or the day it was added). `suggested.period` says `letter` or `date`.
  Ranges that end before they start or span more than about three years are ignored.
- `category`: learned words of the space first (`suggested.category.by: "learned"`), then the category's words
  (`rule`, e.g. "Stromrechnung" → `electricity`), then its name (`name`).
- `odometer` (vehicles): the number after "Kilometerstand", "km-Stand", "Laufleistung", "Tachostand", "odometer",
  "mileage" (`40.000`, `52 500` and `61000` all work).

- `amount` by the document's type (its type, else the suggested one; a person's own type for reminders or credit
  notes counts too): a **credit note** (`credit_note`) gives the amount as a **negative** cost (money back lowers the
  costs); a **payment reminder** (`reminder`) gives **no** amount – it repeats an invoice that is a cost already;
  `suggested.doc_type` says which.

The row is read **once**. Changing the document's currency or text later, or `document_reread`, does not change the
cost row – correct the cost itself with `object_cost_save`. Only an open proposal (`proposed`) follows when a person
sets the document's type or amount (`document_update`): a type set to `credit_note` turns its amount negative. A cost
a person confirmed or set aside is never overwritten by Docs.

## Confirming and correcting

`object_cost_save` (a **write**: it runs at once, also for agents, and a confirmed category teaches the space):

- `state`: `confirmed` (counts), `ignored` (not a cost: e.g. a contract, a reminder), `proposed` (back to open).
- `amount`, `currency`, `period_from`, `period_to`, `category`, `odometer`; `clear: ["amount" | "odometer" |
  "category"]` empties a value.
- Errors: `cost_incomplete` (a confirmed cost needs an amount and a category), `bad_period` (ends before it starts),
  `bad_category`, `bad_amount` (NaN, Infinity, ≥ 10^12), `bad_currency` (no ISO 4217 code).
- `currency`: an ISO 4217 code (400 `bad_currency` otherwise); `""` sets the object's main currency (EUR when it has
  none). Send the code the document is in, or leave it out.
- Agree the values with the person before confirming; for many costs, show a table first (document, amount,
  currency, period, category) and confirm in small batches.

Judgement the code cannot make for you:

- **Annual utility statements**: the cost of the period is the period's total ("Gesamtbetrag" of the
  Abrechnungszeitraum), not the balance (Nachzahlung / Guthaben) and not the monthly advance (Abschlag). If the
  advances are documents of the object too, count either the advances or the statement, never both.
- **Reminders and repeated invoices**: a reminder repeats an invoice – Docs proposes it without an amount; set it
  `ignored`, or enter only its fee if the person wants fees counted. A reminder not typed `reminder` (the rules missed
  its heading) gets the invoice's amount proposed: do not confirm it.
- **Credit notes**: Docs proposes the negative amount; confirm it in the same category and period as the invoice
  it corrects. A credit note not typed `credit_note` gets a positive amount proposed: set the type first (the open
  proposal turns negative) or confirm with a negative amount.
- **One bill for two objects**: the document carries both tags and gets a cost row in each object. Split the amount
  between them as the person says (or mark one `ignored`); never count the full amount in both. For learning the
  document counts once.
- **Duplicates**: the same bill twice (scan and mail) gives two rows – confirm one, set the other `ignored`, and
  tell the person.
- **VAT**: costs are what was paid (gross) unless the person keeps costs net.

## Costs per year and category

`object_get` → `table` (only `confirmed` costs count):

- `years` (newest first), `categories`, `values` (`{year: {category: amount}}`), `totals` (`{year: amount}`),
  `per_unit` (per m² for a property with `area`, per 100 km for a vehicle with odometer readings), `km`
  (`{year: km}`), `currency`, `others`.
- **Split by days**: a cost whose period spans several years is divided by the days in each year (e.g. 1200 for
  01.07.2025–30.06.2026 → 2025: 1200 × 184/365 = 604.93, 2026: 595.07). Each part is rounded to cents; the rounding
  rest goes to the last year, so the parts add up to the amount exactly.
- **Currencies**: `currency` is the currency most confirmed costs are in; `values`, `totals`, `per_unit`,
  `this_year` and `last_year` are in it. Costs in another currency are never added to them: `table.others`
  (`{currency: {year: amount}}`), `this_year_others`, `last_year_others`. A cost without currency counts as the
  main currency – give each cost its currency.
- **km per year**: last odometer reading of the year minus the last reading before it (or the year's first reading
  in the first year). Per 100 km = total ÷ km × 100, only for years with km.
- `object_list` gives each object's `documents`, `proposed` (costs to confirm), `this_year`, `last_year` (+ others).
- `object_export`: CSV (`;`, UTF-8) of the table (`detail: false`; with several currencies each total row names its
  currency, e.g. `Total EUR`, `Total CHF`, `per m² EUR`) or of every cost with its document (`detail: true`). Headers,
  row names, built-in category names and states are in the asking person's language (their app language, else the
  installation's `DOCS_LANGUAGE`): in German `Kostenart`, `Summe EUR`, `Strom`, `bestätigt`. Read numbers by column
  position, not by header text; `object_get` gives the same figures with fixed keys.

## Rights

Who may read the space reads the object; who may write it changes it. `object_delete` (removes the object and its
cost rows; documents and tag stay) is a proposal for agents. Another space's object answers 404 `object_not_found`.
