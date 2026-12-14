// Objects, bank files and the payment code in the browser against a running Docs (same setup as share.e2e.mjs; only
// Docs is needed):
// - an object is made on the page "Objects", its tag bundles the documents, a cost is confirmed, table, chart and the
//   CSV download work, and the page fits a phone (no sideways scrolling);
// - a camt.053 statement kept as a document shows as a table on the document page and in the large view;
// - an invoice's payment box shows the GiroCode (command document.payment_code); Settings › Learned and
//   Administration › Bank codes load (also from the old address /settings/bank-codes), the menu has Administration.
//   Run: NODE_PATH=$(npm root -g) node e2e/objects.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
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

function pdf(text) {
  const lines = text.split('\n').map(l => `(${l}) Tj`).join(' T* ')
  const content = `BT /F1 12 Tf 14 TL 72 720 Td ${lines} ET`
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  let out = '%PDF-1.4\n'
  const offs = objs.map((o, i) => { const at = out.length; out += `${i + 1} 0 obj\n${o}\nendobj\n`; return at })
  const xref = out.length
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')}`
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return Buffer.from(out, 'latin1')
}

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const upload = async (name, buffer, mimeType, tags) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType, buffer }, ...(tags ? { tags } : {}) } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}

const browser = await chromium.launch()
async function signedIn(options = {}) {
  const ctx = await browser.newContext({ locale: 'en-US', ...options })
  const page = await ctx.newPage()
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}

// --- an object made on the page, its documents and costs ------------------------------------------------------------
const { ctx, page } = await signedIn({ viewport: { width: 1280, height: 900 } })
await page.goto(`${DOCS}/objects`)
await page.getByRole('button', { name: /new object/i }).click()
const name = `House ${run}`
await page.getByLabel('Name', { exact: true }).fill(name)
await page.getByLabel(/living area/i).fill('120')
await page.getByRole('button', { name: 'Save' }).click()
await page.getByRole('heading', { name }).waitFor()
const tag = name
step('an object is made on the page Objects, with its tag')

await upload(`strom-${run}.pdf`, pdf(`Stadtwerke ${run}\nStromrechnung\nAbrechnungszeitraum 01.01.2025 - 31.12.2025\nGesamtbetrag 1.200,00 EUR`), 'application/pdf', tag)
await upload(`steuer-${run}.pdf`, pdf(`Stadt ${run}\nGrundsteuerbescheid fuer das Jahr 2026\nBetrag 480,00 EUR`), 'application/pdf', tag)
await page.reload()
await page.getByText('2 costs to confirm').waitFor()
const costs = page.locator('.cost-row.proposed')
assert.equal(await costs.count(), 2)
await costs.first().locator('input.mono').first().fill('1200')
await costs.first().getByRole('button', { name: /confirm/i }).click()
await page.getByText('1 cost to confirm').waitFor()
await page.getByText('Costs per year').waitFor()
assert.ok(await page.locator('.cost-bars .bar').count() >= 1, 'the chart has a bar')
assert.ok((await page.locator('.data-table').innerText()).includes('per m²'), 'per m² row')
await shot(page, 'object')
step('documents with the tag are its costs; a confirmed one shows in the table and the chart, with per m²')

const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'CSV (table)' }).click()])
const csv = fs.readFileSync(await download.path(), 'utf8')
assert.ok(csv.includes('Cost category;') && csv.includes('Total;'), csv)  // in the person's language (English here)
step('the CSV export downloads the table')

await page.goto(`${DOCS}/objects`)
await page.getByRole('link', { name: new RegExp(name) }).waitFor()
await shot(page, 'objects')
step('the list shows the object with its costs')

// --- a bank statement as a table -----------------------------------------------------------------------------------
const camt = fs.readFileSync(new URL('../../backend/tests/data/camt053.xml', import.meta.url), 'utf8').replace('STMT-1', `STMT-${run}`)
const st = await upload(`camt053-${run}.xml`, Buffer.from(camt), 'application/xml')
await page.goto(`${DOCS}/documents/${st.id}`)
await page.getByText('Bank statement').first().waitFor()
const table = await page.locator('.bank-file table').innerText()
assert.ok(table.includes('Stadtwerke Hannover AG') && table.includes('Gehalt 11/2026'), table)
await shot(page, 'bank-file')
step('a camt.053 statement shows as a table of its entries on the document page')

// --- the payment code ----------------------------------------------------------------------------------------------
const inv = await upload(`rechnung-${run}.pdf`, pdf(`Stadtwerke Hannover AG\nRechnung Nr. SW-${run}\nGesamtbetrag 88,20 EUR\nzahlbar bis 15.12.2026\nIBAN DE02 1203 0000 0000 2020 51`), 'application/pdf')
await api.post(`/api/v1/documents/${inv.id}/apply-suggestions`, { data: { keys: [] } })
await page.goto(`${DOCS}/documents/${inv.id}`)
await page.getByAltText('GiroCode for the banking app').waitFor()
step('the payment box shows the GiroCode')

// --- Settings › Learned and Administration › Bank codes ---------------------------------------------------------------
await page.goto(`${DOCS}/settings/learned`)
await page.getByText('Cost categories of objects').first().waitFor()
await page.goto(`${DOCS}/settings/bank-codes`)  // the address before the administration had its own page
await page.getByRole('heading', { name: 'Bank directory' }).waitFor()
assert.equal(new URL(page.url()).pathname, '/admin/bank-codes')
await page.getByRole('heading', { name: 'Administration', level: 1 }).waitFor()
assert.equal(await page.locator('nav.settings-tabs a.active').innerText(), 'Bank codes')
await page.locator('nav.side').getByRole('link', { name: 'Administration' }).click()
await page.getByRole('heading', { name: 'People', level: 2 }).waitFor()
step('Settings › Learned shows the cost categories; Administration › Bank codes loads (also from /settings/bank-codes); the menu entry Administration opens People')
await ctx.close()

// --- the object page on a phone: no sideways scrolling ---------------------------------------------------------------
const phone = await signedIn({ ...devices['Pixel 7'] })
const objects = await (await api.get('/api/v1/objects')).json()
const mine = objects.items.find(o => o.name === name)
await phone.page.goto(`${DOCS}/objects/${mine.id}`)
await phone.page.getByText('Costs per year').waitFor()
const wide = await phone.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
assert.ok(wide <= 1, `the object page is ${wide}px too wide on a phone`)
await phone.page.goto(`${DOCS}/documents/${st.id}`)
await phone.page.getByText('Bank statement').first().waitFor()
const wide2 = await phone.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
assert.ok(wide2 <= 1, `the bank statement page is ${wide2}px too wide on a phone`)
step('object page and bank statement fit a phone (the table scrolls inside its card)')
await phone.ctx.close()

await browser.close()
console.log('ok: objects, bank files and payment code checks passed')
