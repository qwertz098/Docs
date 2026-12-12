# Objects

An **object** is something whose papers and costs belong together: a house, a flat, a car. Under [Objects](/objects) each object bundles its documents by its **own tag** and keeps its costs roughly – deliberately simple: no renting, no tenants, no bookkeeping.

## Making an object

**New object:** choose the kind (**Property** or **Vehicle**; an administrator can add more), a name, the space it belongs to, the address (property) or number plate (vehicle) and for a property the living area in m². Docs creates the tag with it (or takes an existing tag of that name). Whoever may read or write the space may read or write the object – groups included.

Every document of that space that carries the tag belongs to the object: tag it on the stack, by a [filing rule](/help/filing), a [workflow](/help/workflows) or `#tag` in a forwarded mail.

## Costs

From every tagged document Docs reads:

- the **amount**,
- the **period** – an accounting period on the letter ("Abrechnungszeitraum 01.07.2025 – 30.06.2026", "for the year 2026"), else the document date,
- the **cost category** – property: electricity, gas, water/sewage, heating, waste, street cleaning, property tax, insurance, repair/maintenance; vehicle: fuel/charging, insurance, vehicle tax, workshop/maintenance, MOT/inspection, tyres, parking/tolls, financing/leasing,
- for a vehicle the **odometer reading** (workshop bills usually show it).

These are **proposals**: check them under *Costs to confirm*, correct what is wrong and **Confirm** – or mark a document **Not a cost** (a contract, a letter). Only confirmed costs count. Taking the tag off a document (or moving it to another space) sets its confirmed cost aside – not counted, not shown – and setting the tag again brings it back unchanged; a cost nobody confirmed yet is simply read again. A credit note is proposed as a negative cost (money back), a payment reminder without an amount because it repeats an invoice – enter a reminder fee if it should count.

## Costs per year

The object page shows the costs **per year and category** as a table and a chart, the change to the year before, and – where the reference is known – the costs **per m²** (living area) or **per 100 km** (kilometres driven in the year, from the odometer readings). A cost whose period spans two years is split between them by days. **CSV (table)** and **CSV (all costs)** download the figures for a spreadsheet, in your language. Amounts in different currencies are never added up: the totals, per m² and per 100 km are in the currency most costs are in, and costs in another currency get a total of their own (also on the objects list and in the CSV).

## Learning the categories

Docs recognises a category by its words and learns more from what you confirm – per space, like tags: after a few confirmed water bills from the same supplier the next one is suggested as water even if the word does not occur. What was learned is under [Settings › Learned](/settings/learned) (*Cost categories of objects*), where you can delete it. Nothing learned in one space shows in another.

## For other programs

Objects, their documents and the costs Docs read are reachable through the API and MCP with the same rights. A landlord app or the ERP can do more (tenants, rent, service charge statements) and use Docs for the papers.
