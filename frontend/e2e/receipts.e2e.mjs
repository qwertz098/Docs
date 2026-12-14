// Receipts by QR code in the browser against a running Docs (same setup as share.e2e.mjs; only Docs is needed, best
// started without HTTPS_PROXY/HTTP_PROXY so nothing can leave the machine):
// - Scan › "Scan QR code" with a picture (headless Chromium has no BarcodeDetector, so the server reads it): a link to
//   a digital receipt shows its host and "Fetch receipt"; reading it stored and fetched nothing. Only the click fetches:
//   the invented host (.invalid) cannot be reached, which the page says. A link into the home network has no button.
// - the TSE code of a paper receipt shows date, total, the gross amount per VAT rate and the payments; "Store picture
//   as a document" files the picture, whose document page shows the receipt card; "Take over" fills in date, amount and
//   the type Till receipt.
// - a phone (Pixel 7): the QR panel fits without sideways scrolling; nothing is loaded from another origin.
//   Run: NODE_PATH=$(npm root -g) node e2e/receipts.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import zlib from 'node:zlib'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false }) }
const fixture = name => fs.readFileSync(new URL(`./fixtures/${name}`, import.meta.url))

/** The same picture with a text chunk naming this run, so a second run's receipt is no "already stored" duplicate. */
function unique(png) {
  const data = Buffer.from(`Comment\0e2e ${run}`, 'latin1')
  const chunk = Buffer.alloc(12 + data.length)
  chunk.writeUInt32BE(data.length, 0)
  chunk.write('tEXt', 4, 'latin1')
  data.copy(chunk, 8)
  chunk.writeUInt32BE(zlib.crc32(chunk.subarray(4, 8 + data.length)) >>> 0, 8 + data.length)
  const end = png.length - 12  // IEND is the last chunk
  return Buffer.concat([png.subarray(0, end), chunk, png.subarray(end)])
}
const TSE = unique(fixture('receipt-tse.png'))  // V0;E2E-KASSE-0001;Kassenbeleg-V1;Beleg^75.33_7.99_0.00_0.00_0.00^80.00:Bar_3.32:Unbar;…
const LINK = fixture('receipt-link.png')  // https://bon.e2e.invalid/r/7Q2X
const INTERN = fixture('receipt-intern.png')  // https://192.168.1.20/bon.pdf

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const total = async () => (await (await api.get('/api/v1/documents', { params: { limit: 1, status: 'inbox' } })).json()).total

const browser = await chromium.launch()
try {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: 'en-US' })
  await ctx.addCookies((await api.storageState()).cookies)
  const page = await ctx.newPage()
  const outside = []
  page.on('request', r => { const u = new URL(r.url()); if (u.origin !== new URL(DOCS).origin) outside.push(r.url()) })
  const before = await total()

  // --- a link to a digital receipt: shown, fetched only on the click ----------------------------------------------------
  await page.goto(`${DOCS}/scan`)
  await page.getByRole('button', { name: /Scan QR code/ }).click()
  const panel = page.locator('section.qr-scan')
  await panel.waitFor()
  await panel.locator('input[type=file]').setInputFiles({ name: 'link.png', mimeType: 'image/png', buffer: LINK })
  const result = panel.locator('.qr-result').first()
  await result.getByText('bon.e2e.invalid', { exact: true }).waitFor()
  await result.getByText('Link to a digital receipt at').waitFor()
  assert.equal(await total(), before, 'reading a code stores nothing')
  const fetchBtn = result.getByRole('button', { name: 'Fetch receipt' })
  await fetchBtn.waitFor()
  await shot(page, 'receipt-link')
  await fetchBtn.click()  // the invented host cannot be reached: the request fails and the page says so
  await page.getByText(/could not be (fetched|reached)/).first().waitFor({ timeout: 40_000 })
  assert.equal(await total(), before, 'nothing stored from an unreachable link')
  step('a receipt link shows its host; reading fetched and stored nothing; "Fetch receipt" tries it only on the click')

  await panel.locator('input[type=file]').setInputFiles({ name: 'intern.png', mimeType: 'image/png', buffer: INTERN })
  const intern = panel.locator('.qr-result').first()
  await intern.getByText('192.168.1.20', { exact: true }).waitFor()
  await intern.getByText('This address is in an internal network; Docs does not fetch it.').waitFor()
  assert.equal(await intern.getByRole('button', { name: 'Fetch receipt' }).count(), 0, 'no fetch button for an internal address')
  step('a link into the home network is shown without a fetch button')

  // --- the TSE code of a paper receipt ------------------------------------------------------------------------------------
  await panel.locator('input[type=file]').setInputFiles({ name: `bon-${run}.png`, mimeType: 'image/png', buffer: TSE })
  const rc = panel.locator('.qr-result').first()
  await rc.getByText('Till receipt').first().waitFor()
  const text = await rc.innerText()
  assert.match(text, /€83\.32/)
  assert.match(text, /standard \(19 %\)/)
  assert.match(text, /€75\.33/)
  assert.match(text, /reduced \(7 %\)/)
  assert.match(text, /cash €80\.00, card or other €3\.32/)
  assert.match(text, /11:15/)  // 10:15:42 UTC is 11:15 in German winter time
  assert.equal(await total(), before, 'reading the code stores nothing')
  await shot(page, 'receipt-tse')
  await rc.getByRole('button', { name: 'Store picture as a document' }).click()
  await rc.getByRole('link', { name: 'Open document' }).click()
  await page.waitForURL(/\/documents\/[^/]+$/)
  const card = page.locator('.rc-view')
  await card.waitFor()
  await card.getByText(/Receipt: 4 values not taken over yet/).waitFor()
  assert.match(await card.innerText(), /€83\.32/)
  await card.getByRole('button', { name: 'Take over' }).click()
  await card.getByText(/not taken over yet/).waitFor({ state: 'detached' })
  const id = page.url().split('/').pop()
  const doc = await (await api.get(`/api/v1/documents/${id}`)).json()
  assert.equal(doc.amount, 83.32)
  assert.equal(doc.currency, 'EUR')
  assert.equal(doc.doc_date, '2026-03-14')
  assert.equal(doc.doc_type, 'till_receipt')
  assert.equal(await page.locator('select').filter({ has: page.locator('option[value="till_receipt"]') }).first().inputValue(), 'till_receipt')
  await shot(page, 'receipt-document')
  step('a TSE code shows date, total, rates and payments; stored as a picture, its card takes over date, amount and type')

  await page.waitForTimeout(300)
  assert.deepEqual(outside, [], 'nothing loaded from another origin')
  await ctx.close()

  // --- a phone ------------------------------------------------------------------------------------------------------------
  const phone = await browser.newContext({ ...devices['Pixel 7'], locale: 'en-US' })
  await phone.addCookies((await api.storageState()).cookies)
  const p = await phone.newPage()
  await p.goto(`${DOCS}/scan`)
  await p.getByRole('button', { name: /Scan QR code/ }).tap()
  const pp = p.locator('section.qr-scan')
  await pp.locator('input[type=file]').setInputFiles({ name: 'link.png', mimeType: 'image/png', buffer: LINK })
  await pp.getByRole('button', { name: 'Fetch receipt' }).waitFor()
  const wide = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  assert.ok(wide <= 1, `no sideways scrolling (${wide} px)`)
  const box = await pp.getByRole('button', { name: 'Fetch receipt' }).boundingBox()
  assert.ok(box && box.height >= 40, `a finger-sized button (${box?.height} px)`)
  await shot(p, 'receipt-phone')
  await pp.getByRole('button', { name: 'Back' }).tap()
  await p.getByRole('button', { name: /Scan QR code/ }).waitFor()
  step('phone: the QR panel fits, its buttons are finger-sized, Back returns to the scan page')
  await phone.close()
} finally {
  await browser.close()
}
console.log('receipts e2e: ok')
