// The series (owner 2026-12-30: „einfach hintereinander wegknipsen und automatisch nachbearbeiten und ablegen. Nur bei
// Problemen melden“) in the browser against a running Docs: the camera is a canvas that shows made-up photos. Docs takes the
// pictures by itself, files each document, and speaks up only for a blurred page, which the next photo replaces.
//
//   DOCS_URL=http://localhost:8443 node e2e/series.e2e.mjs      (Docs with DOCS_ADMIN_LOGIN=anna …, see share.e2e.mjs)
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { createRequire } from 'node:module'
const { chromium, devices } = createRequire(import.meta.url)('playwright')

const DOCS = process.env.DOCS_URL ?? 'http://localhost:8443', SHOTS = process.env.SHOTS
const FIX = new URL('./fixtures/', import.meta.url)
const img = n => `data:image/jpeg;base64,${fs.readFileSync(new URL(`photo-${n}.jpg`, FIX)).toString('base64')}`
const browser = await chromium.launch(), errors = []
const context = await browser.newContext({ ...devices['iPhone 13'], locale: 'de-DE' })
const login = await context.request.post(`${DOCS}/api/v1/auth/login`, { data: { login: 'anna', password: 'anna-secret-pw' }, headers: { Origin: DOCS } })
assert.ok(login.ok(), `sign-in: ${login.status()}`)
const page = await context.newPage()
page.on('pageerror', e => errors.push(e.message))
await page.addInitScript(() => {
  const c = document.createElement('canvas'); c.width = 1200; c.height = 1600
  const x = c.getContext('2d')
  let shown = null
  setInterval(() => { if (shown) x.drawImage(shown, 0, 0, c.width, c.height); else { x.fillStyle = '#4a3522'; x.fillRect(0, 0, c.width, c.height) } x.fillStyle = `rgb(1,1,${Math.random() * 9 | 0})`; x.fillRect(0, 0, 2, 2) }, 60)
  window.__show = async src => { if (!src) { shown = null; return } const i = new Image(); i.src = src; await i.decode(); shown = i }
  Object.defineProperty(navigator, 'mediaDevices', { value: { getUserMedia: async () => c.captureStream(15) } })
})
const total = async () => (await (await context.request.get(`${DOCS}/api/v1/documents?limit=50`)).json())
const count = r => (Array.isArray(r) ? r : r.items ?? r.documents).length
const before = count(await total())
await page.goto(`${DOCS}/scan`)
await page.getByRole('button', { name: /Serie/ }).click()
const dlg = page.locator('.scan-dlg'), status = dlg.getByRole('status'), trouble = dlg.locator('.scan-trouble')
const says = (re, ms = 20000) => page.waitForFunction(s => new RegExp(s).test(document.querySelector('.scan-dlg [role=status]')?.textContent ?? ''), re, { timeout: ms })
await says('0 Seiten')
// by itself: in colour while on; a tap switches it off, plain, and nothing is taken until it is on again
const auto = dlg.getByRole('button', { name: /Automatisch/ }), look = () => auto.evaluate(e => [e.getAttribute('aria-pressed'), getComputedStyle(e).backgroundColor, e.textContent])
const on = await look()
assert.equal(on[0], 'true'); assert.match(on[2], /✓/)
await auto.click()
const offLook = await look()
assert.equal(offLook[0], 'false'); assert.notEqual(offLook[1], on[1]); assert.doesNotMatch(offLook[2], /✓/)
await page.evaluate(s => window.__show(s), img('folded')); await page.waitForTimeout(2500)
if (SHOTS) await page.screenshot({ path: `${SHOTS}/series-off.png` })
assert.match(await status.textContent(), /^0 Seiten/, 'switched off it takes nothing')
await page.evaluate(() => window.__show(null)); await page.waitForTimeout(900); await auto.click(); await page.waitForTimeout(600)
assert.deepEqual(await look(), on)
// two sheets, taken by themselves; the first is not taken twice while it lies there
await page.evaluate(s => window.__show(s), img('folded'))
await says('^1 Seite')
await page.waitForTimeout(2500)
assert.match(await status.textContent(), /^1 Seite/, 'one sheet, one page')
if (SHOTS) await page.screenshot({ path: `${SHOTS}/series-live.png` })
await page.evaluate(() => window.__show(null)); await page.waitForTimeout(1800)
await page.evaluate(s => window.__show(s), img('folded'))
await says('^2 Seiten')
assert.equal(await trouble.count(), 0, 'good pages say nothing')
await dlg.getByRole('button', { name: 'Nächstes Dokument' }).click()
await says('1 Dokument abgelegt')
// a blurred page speaks up at once and holds its document back; the next photo takes its place
await page.evaluate(() => window.__show(null)); await page.waitForTimeout(1800)
await page.evaluate(s => window.__show(s), img('blurred'))
await page.waitForTimeout(1200)
if (!(await trouble.count())) await dlg.getByRole('button', { name: /Auslösen/ }).click().catch(() => {})
await trouble.waitFor()
assert.match(await trouble.innerText(), /unscharf/)
assert.match(await status.textContent(), /^1 Seite/, 'the sheet still lying there was not taken again for the next document')
if (SHOTS) await page.screenshot({ path: `${SHOTS}/series-trouble.png` })
await dlg.getByRole('button', { name: 'Fertig' }).click()
await page.waitForTimeout(1500)
assert.equal(await dlg.count(), 1, 'the page with a problem holds the end back')
assert.equal(count(await total()), before + 1)
await page.evaluate(s => window.__show(s), img('folded'))
await trouble.getByRole('button', { name: 'Neu aufnehmen' }).click()
await says('2 Dokumente abgelegt')
await dlg.getByRole('button', { name: 'Fertig' }).click()
await dlg.waitFor({ state: 'detached' })
assert.equal(await page.locator('ol.pages li').count(), 0, 'nothing is left on the scan page')
const now = await total(), list = Array.isArray(now) ? now : now.items ?? now.documents
assert.equal(list.length, before + 2)
assert.deepEqual(errors, [])
console.log('series e2e: ok')
await browser.close()
