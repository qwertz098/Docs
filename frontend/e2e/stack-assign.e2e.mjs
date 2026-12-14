// Assigning on the Stack card (owner, 2026-12-14): correspondent, type, date and amount always have a tile – an empty
// dashed one without a suggestion opens the field with the existing names; above the tiles "Space" moves the document
// (the server renews its suggestions for the new space) and "Object" sets an object's tag, both with Undo:
// - desktop (1440×900): "+ Correspondent" takes a new name (the server has it, the values line of the narrow card later
//   shows it); Object sets the object's tag and Undo takes it off; Space moves the document and Undo moves it back;
//   the Object choice follows the space (none in a space without objects);
// - Pixel 7: the compact card shows neither the row nor the empty tiles, the Details sheet has both, the stack stays a
//   fixed screen.
// Files whatever waits on the stack first (run it against a test instance). Same setup as share.e2e.mjs.
//   Run: NODE_PATH=$(npm root -g) node e2e/stack-assign.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
await api.post('/api/v1/whats-new/seen', { data: {} })  // a fresh instance would show "What's new" over the stack
const me = await (await api.get('/api/v1/me')).json()
const own = me.spaces.find(s => s.access === 'owner').id
const doc = async id => (await api.get(`/api/v1/documents/${id}`)).json()
const inbox = async () => (await (await api.get('/api/v1/documents?status=inbox&limit=500')).json()).items

// a known stack: one text document without a correspondent; a second space; an object in the own space
for (const d of await inbox()) await api.post(`/api/v1/documents/${d.id}/file`)
const club = await (await api.post('/api/v1/entities', { data: { name: `Club ${run}` } })).json()
const kinds = (await (await api.get('/api/v1/object-kinds')).json()).items
const house = await (await api.post('/api/v1/objects', { data: { name: `House ${run}`, kind_id: kinds.find(k => k.code === 'property').id, tag: `house-${run}` } })).json()
assert.equal(house.space_id, own)
const up = await api.post('/api/v1/documents/upload', { multipart: { files: { name: `Note ${run}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`4711 0815\n${Date.now()}\n`) } } })  // no letters: no sender read from the text
assert.equal(up.status(), 200, await up.text())
const id = (await up.json()).added[0].id
assert.ok(!(await doc(id)).suggestions?.correspondent, 'the test document has no correspondent suggestion')

const browser = await chromium.launch()
async function signedIn(options) {
  const ctx = await browser.newContext({ locale: 'en-US', ...options })
  const page = await ctx.newPage()
  page.on('pageerror', e => { throw e })
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.locator('button.primary').click()
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}
const undo = async page => { await page.locator('.toasts').getByRole('button', { name: 'Undo' }).last().click() }
const waitFor = async (what, fn, ms = 8000) => {
  const end = Date.now() + ms
  for (;;) { const v = await fn(); if (v) return v; if (Date.now() > end) assert.fail(`timed out: ${what}`); await new Promise(r => setTimeout(r, 150)) }
}

step('desktop: the empty correspondent tile takes a new name')
const desk = await signedIn({ viewport: { width: 1440, height: 900 } })
let page = desk.page
await page.goto(`${DOCS}/`)
const card = page.locator('.stack-card.wide')
await card.locator('h2').filter({ hasText: `Note ${run}` }).waitFor()
for (const label of ['+ Correspondent', '+ Amount']) assert.equal(await card.locator('.fact.empty', { hasText: label }).count(), 1, `an empty tile "${label}"`)
await shot(page, 'stack-assign-desktop')
await card.locator('.fact.empty', { hasText: '+ Correspondent' }).click()
const field = card.locator('.fact.editing input')
await field.waitFor()
assert.equal(await field.getAttribute('list'), 'corr-names', 'the field offers the existing correspondents')
await field.fill(`Partner ${run}`)
await field.press('Enter')
await card.locator('.fact.applied', { hasText: `Partner ${run}` }).waitFor()
assert.equal(await card.locator('.fact.empty', { hasText: '+ Correspondent' }).count(), 0)
await waitFor('the server has the correspondent', async () => (await doc(id)).correspondent === `Partner ${run}`)

step('desktop: Object sets the object\'s tag, Undo takes it off')
const assign = card.locator('.stack-assign')
const objectPick = assign.locator('select').nth(1)
await objectPick.selectOption({ label: `House ${run}` })
await waitFor('the object tag is set', async () => (await doc(id)).tags.some(t => t.name === `house-${run}`))
await card.locator('.chip', { hasText: `house-${run}` }).first().waitFor()
assert.equal(await objectPick.inputValue(), house.id, 'the object is shown as chosen')
await undo(page)
await waitFor('Undo takes the object tag off', async () => !(await doc(id)).tags.some(t => t.name === `house-${run}`))
await waitFor('the choice is back on none', async () => (await objectPick.inputValue()) === '')
await objectPick.selectOption({ label: `House ${run}` })
await waitFor('the object tag is set again', async () => (await doc(id)).tags.some(t => t.name === `house-${run}`))

step('desktop: Space moves the document, the object choice follows the space, Undo moves it back')
const spacePick = assign.locator('select').first()
assert.equal(await spacePick.inputValue(), own)
await spacePick.selectOption(club.id)
await waitFor('the server moved it', async () => (await doc(id)).space_id === club.id)
await waitFor('no object choice in a space without objects', async () => (await assign.locator('select').count()) === 1)
assert.equal(await spacePick.inputValue(), club.id)
await shot(page, 'stack-assign-moved')
await undo(page)
await waitFor('Undo moved it back', async () => (await doc(id)).space_id === own)
await waitFor('the object choice is back', async () => (await assign.locator('select').count()) === 2)
assert.equal(await assign.locator('select').nth(1).inputValue(), house.id)
await desk.ctx.close()

step('Pixel 7: the compact card stays as it was, the Details sheet has the row and the tiles')
const phone = await signedIn({ ...devices['Pixel 7'], hasTouch: true })
page = phone.page
await page.goto(`${DOCS}/`)
await page.locator('.stack-card.narrow h2').filter({ hasText: `Note ${run}` }).waitFor()
assert.equal(await page.locator('.stack-card .stack-assign').count(), 0, 'no space/object row on the compact card')
assert.equal(await page.locator('.stack-card .fact').count(), 0, 'no tiles on the compact card')
assert.ok((await page.locator('.stack-sum .vals').first().innerText()).includes(`Partner ${run}`), 'the values line shows the chosen correspondent')
const fixed = await page.evaluate(() => document.scrollingElement.scrollHeight <= innerHeight + 1)
assert.ok(fixed, 'the stack is a fixed screen')
await shot(page, 'stack-assign-phone')
await page.locator('.stack-sum').tap()
const sheet = page.locator('.stack-sheet')
await sheet.waitFor()
await waitFor('space and object in the sheet', async () => (await sheet.locator('.stack-assign select').count()) === 2)
assert.equal(await sheet.locator('.fact.empty', { hasText: '+ Amount' }).count(), 1, 'the empty amount tile in the sheet')
await sheet.locator('.fact.empty', { hasText: '+ Amount' }).tap()
const amount = sheet.locator('.fact.editing input')
await amount.fill('120,50 CHF')
await amount.press('Enter')
await waitFor('amount and currency saved', async () => { const d = await doc(id); return d.amount === 120.5 && d.currency === 'CHF' })
await shot(page, 'stack-assign-phone-sheet')
await phone.ctx.close()

await browser.close()
console.log('ok: assigning on the stack card checks passed')
