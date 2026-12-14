// Mails, password-protected PDFs and letter dates in the browser against a running Docs (same setup as share.e2e.mjs;
// only Docs is needed):
// - a mail (.eml) with an HTML body shows as a mail on the document page: headers, the body as plain text, the
//   attachments; no picture or anything else is fetched from outside, nothing of the HTML runs; it fits a phone;
// - a PDF with a password shows the box to open it; a wrong password says so, the right one makes the unlocked copy:
//   text, page picture and the file list with the machine-made copy; the original stays as uploaded;
// - "Remember password" as a known password of the space: the next locked PDF of the space opens by itself; the
//   space's settings list it by name (never the value) and forget it;
// - a French letter gets its date from "Paris, le 1er mars 2025", not from the due date;
// - an XRechnung (XML) brings its values as found suggestions, shows as a table with its lines and the warnings in the
//   reader's language, and "Take over" fills in the document.
//   Run: NODE_PATH=$(npm root -g) node e2e/recognition.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false }) }
const LOCKED = fs.readFileSync(new URL('./fixtures/locked.pdf', import.meta.url))  // password "e2e-Passwort"
const STATEMENT = fs.readFileSync(new URL('./fixtures/locked-statement.pdf', import.meta.url))  // the same password

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const upload = async (name, buffer, mimeType) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType, buffer } } })
  assert.equal(r.status(), 200, await r.text())
  const body = await r.json()
  assert.deepEqual(body.errors, [], JSON.stringify(body.errors))
  return body.added[0]
}

// --- a mail with an HTML body (base64, so the security check sees no markup), a tracking picture and a script --------
const html = `<html><head><script>document.title='pwned'</script></head><body><h1>Order ${run} confirmed</h1>
<p>Thank you for your order.<img src="http://127.0.0.1:9/track.gif" alt="logo"></p><p>Details: <a href="https://shop.example/o/${run}">your account</a></p></body></html>`
const b64 = Buffer.from(html).toString('base64').replace(/(.{76})/g, '$1\r\n')
const eml = Buffer.from([
  'From: Shop <orders@shop.example>', 'To: Anna <anna@example.org>', `Subject: Order ${run}`, 'Date: Wed, 12 Mar 2025 09:30:00 +0100',
  `Message-ID: <${run}@shop.example>`, 'MIME-Version: 1.0', 'Content-Type: multipart/mixed; boundary="b1"', '',
  '--b1', 'Content-Type: text/html; charset=utf-8', 'Content-Transfer-Encoding: base64', '', b64, '',
  '--b1', 'Content-Type: application/pdf; name="invoice.pdf"', 'Content-Disposition: attachment; filename="invoice.pdf"',
  'Content-Transfer-Encoding: base64', '', Buffer.from('%PDF-1.4\n%x\n').toString('base64'), '--b1--', ''].join('\r\n'))
const mail = await upload(`order-${run}.eml`, eml, 'message/rfc822')

const browser = await chromium.launch()
try {
  for (const [label, opts] of [['desktop', { viewport: { width: 1280, height: 900 } }], ['pixel7', devices['Pixel 7']]]) {
    const ctx = await browser.newContext({ ...opts, locale: 'en-US' })
    await ctx.addCookies((await api.storageState()).cookies)
    const page = await ctx.newPage()
    const outside = []
    page.on('request', r => { const u = new URL(r.url()); if (u.origin !== new URL(DOCS).origin) outside.push(r.url()) })
    await page.goto(`${DOCS}/documents/${mail.id}`)
    const view = page.locator('.mail-view')
    await view.waitFor()
    const text = await view.innerText()
    assert.match(text, new RegExp(`Order ${run}`))
    assert.match(text, /Shop <orders@shop\.example>/)
    assert.match(text, /Thank you for your order\./)
    assert.match(text, /your account <https:\/\/shop\.example\/o\//)
    assert.match(text, /invoice\.pdf/)
    assert.equal(await view.locator('img, a, script, iframe').count(), 0, 'the mail is text only')
    assert.notEqual(await page.title(), 'pwned')
    await page.waitForTimeout(500)
    assert.deepEqual(outside, [], 'nothing fetched from outside')
    const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    assert.ok(wide <= 1, `no sideways scrolling (${wide} px)`)
    await shot(page, `mail-${label}`)
    step(`${label}: a mail shows as a mail, as text only, nothing fetched from outside, no sideways scrolling`)
    await ctx.close()
  }

  // --- a PDF with a password --------------------------------------------------------------------------------------------
  const locked = await upload(`payslip-${run}.pdf`, LOCKED, 'application/pdf')
  const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'en-US' })
  await ctx.addCookies((await api.storageState()).cookies)
  const page = await ctx.newPage()
  await page.goto(`${DOCS}/documents/${locked.id}`)
  const box = page.locator('.pdf-lock')
  await box.waitFor()
  await shot(page, 'locked-pixel7')
  await box.locator('input[type=password]').fill('wrong one')
  await box.locator('button').click()
  await page.getByText('The password does not open this PDF.').waitFor()
  assert.equal(await box.locator('input[type=password]').inputValue(), '', 'the field is emptied after a try')
  await box.locator('input[type=password]').fill('e2e-Passwort')
  assert.equal(await box.locator('input[name=remember]').isChecked(), false, 'remembering is off by default')
  await box.locator('input[name=remember]').check()
  await box.locator('input[name=remember_for][value=space]').check()
  await box.locator('input[name=label]').fill(`Payslips ${run}`)
  await shot(page, 'remember-pixel7')
  await box.locator('button').click()
  await page.locator('.pages-col img').first().waitFor()
  await page.waitForFunction(() => { const img = document.querySelector('.pages-col img'); return img && img.complete && img.naturalWidth > 0 })
  assert.equal(await page.locator('.pdf-lock').count(), 0)
  assert.match(await page.locator('.textbox').innerText(), /Entgeltabrechnung Maerz 2025/)
  assert.match(await page.locator('ul.files').innerText(), /unlocked copy \(machine-made\)/)
  await shot(page, 'unlocked-pixel7')
  const detail = await (await api.get(`/api/v1/documents/${locked.id}`)).json()
  const original = detail.files.find(f => f.role === 'main')
  assert.equal(original.sha256, crypto.createHash('sha256').update(LOCKED).digest('hex'), 'the original is unchanged')
  step('pixel7: a locked PDF asks for its password, a wrong one says so, the right one shows text, page and the copy')
  assert.match(await page.locator('.pdf-password').innerText(), new RegExp(`known password “Payslips ${run}” of this space`))
  assert.equal(detail.pdf_password.scope, 'space')
  // the next locked PDF of the space opens by itself with the remembered password
  const statement = await upload(`statement-${run}.pdf`, STATEMENT, 'application/pdf')
  await page.goto(`${DOCS}/documents/${statement.id}`)
  await page.locator('.pdf-password').waitFor()
  assert.equal(await page.locator('.pdf-lock').count(), 0)
  assert.match(await page.locator('.textbox').innerText(), /Kontoauszug Nr\. 7/)
  assert.ok(!(await page.content()).includes('e2e-Passwort'), 'the password is in no page')
  // the space's settings: by name, never the value; forgotten there
  await page.goto(`${DOCS}/settings`)
  await page.getByRole('button', { name: /Remembered PDF passwords/ }).first().click()
  const list = page.locator('.pdf-passwords')
  await list.getByText(`Payslips ${run}`).waitFor()
  assert.match(await list.innerText(), /2 documents opened/)
  assert.ok(!(await page.content()).includes('e2e-Passwort'), 'the password is in no page')
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  assert.ok(wide <= 1, `no sideways scrolling (${wide} px)`)
  await shot(page, 'pdf-passwords-pixel7')
  await list.getByRole('button', { name: 'Forget password' }).click()
  await page.locator('dialog[open]').getByRole('button', { name: 'Forget password' }).click()
  await list.getByText('No remembered passwords in this space.').waitFor()
  step('pixel7: remembered as a known password of the space, the next locked PDF opens by itself; listed by name and forgotten')
  await ctx.close()

  // --- the date of a French letter --------------------------------------------------------------------------------------
  const letter = await upload(`lettre-${run}.txt`, Buffer.from(`EDF Commerce\nMonsieur Jean Dupont\n75002 Paris\n\nParis, le 1er mars 2025\n\nObjet : facture ${run}\nÉchéance : 15/03/2025\n`), 'text/plain')
  const sug = (await (await api.get(`/api/v1/documents/${letter.id}`)).json()).suggestions
  assert.deepEqual([sug.doc_date.value, sug.doc_date.check, sug.due_date.value], ['2025-03-01', 'found', '2025-03-15'])
  step('a French letter: the date after the place, the due date apart')

  // --- an XRechnung (UBL XML, invented data): its values as found suggestions, shown as a table, taken over -----------
  const ubl = `<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
 <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0</cbc:CustomizationID>
 <cbc:ID>XR-${run}</cbc:ID><cbc:IssueDate>2026-12-08</cbc:IssueDate><cbc:DueDate>2027-01-07</cbc:DueDate><cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode>
 <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode><cbc:BuyerReference>991-${run}</cbc:BuyerReference>
 <cac:AccountingSupplierParty><cac:Party><cac:PostalAddress><cbc:StreetName>Am Hafen 12</cbc:StreetName><cbc:CityName>Bremen</cbc:CityName><cbc:PostalZone>28195</cbc:PostalZone>
  <cac:Country><cbc:IdentificationCode>DE</cbc:IdentificationCode></cac:Country></cac:PostalAddress>
  <cac:PartyTaxScheme><cbc:CompanyID>DE999999999</cbc:CompanyID><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>
  <cac:PartyLegalEntity><cbc:RegistrationName>Bürobedarf ${run} GmbH</cbc:RegistrationName></cac:PartyLegalEntity></cac:Party></cac:AccountingSupplierParty>
 <cac:AccountingCustomerParty><cac:Party><cac:PartyLegalEntity><cbc:RegistrationName>Beispielkunde</cbc:RegistrationName></cac:PartyLegalEntity></cac:Party></cac:AccountingCustomerParty>
 <cac:PaymentMeans><cbc:PaymentMeansCode>58</cbc:PaymentMeansCode><cac:PayeeFinancialAccount><cbc:ID>DE89 3704 0044 0532 0130 00</cbc:ID></cac:PayeeFinancialAccount></cac:PaymentMeans>
 <cac:TaxTotal><cbc:TaxAmount currencyID="EUR">94.62</cbc:TaxAmount></cac:TaxTotal>
 <cac:LegalMonetaryTotal><cbc:LineExtensionAmount currencyID="EUR">498.00</cbc:LineExtensionAmount><cbc:TaxExclusiveAmount currencyID="EUR">498.00</cbc:TaxExclusiveAmount>
  <cbc:TaxInclusiveAmount currencyID="EUR">592.62</cbc:TaxInclusiveAmount><cbc:PayableAmount currencyID="EUR">592.62</cbc:PayableAmount></cac:LegalMonetaryTotal>
 <cac:InvoiceLine><cbc:ID>1</cbc:ID><cbc:InvoicedQuantity unitCode="C62">2</cbc:InvoicedQuantity><cbc:LineExtensionAmount currencyID="EUR">500.00</cbc:LineExtensionAmount>
  <cac:Item><cbc:Name>Bürostuhl ergonomisch</cbc:Name><cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>19</cbc:Percent></cac:ClassifiedTaxCategory></cac:Item>
  <cac:Price><cbc:PriceAmount currencyID="EUR">250.00</cbc:PriceAmount></cac:Price></cac:InvoiceLine>
</Invoice>`
  const xr = await upload(`xrechnung-${run}.xml`, Buffer.from(ubl), 'application/xml')
  assert.equal(xr.fields._einvoice.format, 'ubl')
  assert.deepEqual([xr.suggestions.amount.value, xr.suggestions.amount.source, xr.suggestions.amount.check], [592.62, 'einvoice', 'found'])
  assert.equal(xr.suggestions.iban.value, 'DE89370400440532013000')
  {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: 'en-US' })
    await ctx.addCookies((await api.storageState()).cookies)
    const page = await ctx.newPage()
    await page.goto(`${DOCS}/documents/${xr.id}`)
    const view = page.locator('.ei-view')
    await view.getByText(`Bürobedarf ${run} GmbH`).first().waitFor()
    assert.match(await view.innerText(), /Bürostuhl ergonomisch/)
    // the lines say 500.00, the invoice 498.00: the warning in the reader's language
    assert.match(await view.locator('.ei-warn').innerText(), /The lines add up to 500\.00, but the invoice states a net amount of 498\.00/)
    await shot(page, 'einvoice-table')
    await page.getByRole('button', { name: 'Take over', exact: true }).click()
    await page.getByText('Saved').first().waitFor()
    const after = await (await api.get(`/api/v1/documents/${xr.id}`)).json()
    assert.deepEqual([after.amount, after.currency, after.doc_type, after.correspondent, after.fields.invoice_number, after.fields.vat_id],
      [592.62, 'EUR', 'invoice', `Bürobedarf ${run} GmbH`, `XR-${run}`, 'DE999999999'])
    assert.equal(await page.getByRole('button', { name: 'Take over', exact: true }).count(), 0, 'nothing left to take over')
    await ctx.close()
  }
  step('an XRechnung: found values from the e-invoice, a table with the lines and the warning, taken over at once')
} finally {
  await browser.close()
}
console.log('recognition e2e: ok')
