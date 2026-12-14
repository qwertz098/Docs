// Custom fields, more filters and ASN number ranges in the browser against a running Docs (same setup as
// share.e2e.mjs; only Docs is needed):
// - Settings › Filing › Fields defines fields (text, money, date, choice); the document page shows and saves them;
// - the document list filters by a field condition, an amount range and "without tag", the filter goes into a saved
//   view, and a batch sets a field on all matches (preview, run);
// - Settings › Filing › Paper adds a number range for a space; "Keep paper" on a document of that space gives its label;
// - on a phone (Pixel 7, touch) the document page fits (no sideways scrolling) and the stack's details sheet shows the
//   fields while the stack itself stays a fixed screen.
//   Run: NODE_PATH=$(npm root -g) node e2e/fields.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name, fullPage = false) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const me = await (await api.get('/api/v1/me')).json()
const personal = me.spaces.find(s => s.kind === 'personal').id
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const valuesOf = async id => Object.fromEntries((await (await api.get(`/api/v1/documents/${id}`)).json()).custom_fields.map(c => [c.name, c.value]))
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

const browser = await chromium.launch()
async function signedIn(options = {}) {
  const ctx = await browser.newContext({ locale: 'en-GB', ...options })
  const page = await ctx.newPage()
  page.on('pageerror', e => { throw e })
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}

// --- definitions in Settings › Filing › Fields --------------------------------------------------------------------------
const names = { nr: `Policy ${run}`, fee: `Premium ${run}`, end: `Ends ${run}`, kind: `Line ${run}` }
const { ctx, page } = await signedIn({ viewport: { width: 1366, height: 900 } })
step('Settings › Filing › Fields: define four fields')
await page.goto(`${DOCS}/settings/filing`)
await page.getByRole('tab', { name: /Custom fields/ }).click()
const define = async (name, type, extra) => {
  const form = page.locator('form', { has: page.getByPlaceholder('New field') })
  await form.getByPlaceholder('New field').fill(name)
  await form.getByLabel('Type').selectOption(type)
  if (extra) await extra(form)
  await form.getByRole('button', { name: 'Create' }).click()
  await page.locator('.cf-row input[aria-label="Name"]').filter({ hasText: '' }).first().waitFor()
  await page.waitForFunction(n => [...document.querySelectorAll('.cf-row input')].some(i => i.value === n), name)
}
await define(names.nr, 'text')
await define(names.fee, 'money')
await define(names.end, 'date')
await define(names.kind, 'select', form => form.getByPlaceholder('Options, separated by commas').fill('Car, House, Life'))
await shot(page, 'settings-fields')
const defs = (await (await api.get('/api/v1/fields', { params: { space_id: personal } })).json()).items
assert.ok([names.nr, names.fee, names.end, names.kind].every(n => defs.some(f => f.name === n)))

// --- the document page ----------------------------------------------------------------------------------------------------
const docs = []
for (let i = 0; i < 4; i++) docs.push(await upload(`Policy letter ${run} ${i}.txt`, `Insurance policy ${run} number ${i}`))
step('document page: fill and save the custom fields')
await page.goto(`${DOCS}/documents/${docs[0].id}`)
const card = page.locator('form.cf')
await card.waitFor()
await card.getByLabel(names.nr).fill('KFZ-4711')
await card.getByLabel(names.fee, { exact: true }).fill('486.20')
await card.getByLabel(names.end).fill('2027-03-31')
await card.getByLabel(names.kind).selectOption('Car')
await shot(page, 'document-fields-edit')
await card.getByRole('button', { name: 'Save' }).click()
await page.locator('form.cf button.primary').waitFor({ state: 'detached' })
const saved = await valuesOf(docs[0].id)
assert.equal(saved[names.nr], 'KFZ-4711')
assert.deepEqual(saved[names.fee], { amount: 486.2, currency: 'EUR' })
assert.equal(saved[names.end], '2027-03-31')
assert.equal(saved[names.kind], 'Car')
await shot(page, 'document-fields-saved')
// a value the type does not take is marked and not sent
await card.getByLabel(names.fee, { exact: true }).fill('lots')
await card.getByText('Not a valid value for this field').waitFor()
assert.equal(await card.getByRole('button', { name: 'Save' }).isDisabled(), true)
await card.getByRole('button', { name: 'Cancel' }).click()

// other documents through the API: one more car policy, a house policy
await api.post(`/api/v1/documents/${docs[1].id}/fields`, { data: { values: { [names.nr]: 'KFZ-0815', [names.fee]: { amount: 120, currency: 'EUR' }, [names.kind]: 'Car' } } })
await api.post(`/api/v1/documents/${docs[2].id}/fields`, { data: { values: { [names.nr]: 'HAUS-1', [names.fee]: { amount: 900, currency: 'CHF' }, [names.kind]: 'House' } } })
for (const d of docs) await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: [`ins-${run}`] } })
await api.patch(`/api/v1/documents/${docs[0].id}`, { data: { amount: 486.2, currency: 'EUR' } })  // the document's own amount
await api.patch(`/api/v1/documents/${docs[1].id}`, { data: { amount: 120, currency: 'EUR' } })
await api.post(`/api/v1/documents/${docs[3].id}/tags`, { data: { add: [`old-${run}`] } })

// --- more filters, saved view, batch ------------------------------------------------------------------------------------------
step('documents: a field condition, an amount range, without a tag')
await page.goto(`${DOCS}/documents?tag=ins-${run}`)
await page.getByText(/4 documents/).first().waitFor()
const more = page.locator('aside .more-filters')
await more.locator('summary').click()
await more.getByLabel('Field').selectOption(names.kind)
await more.getByLabel('Condition').selectOption('eq')
await more.getByLabel('Value').selectOption('Car')
await more.locator('fieldset button', { hasText: '+' }).click()
await page.getByText(/^2 documents$/).first().waitFor()
await shot(page, 'documents-field-filter')
await more.getByLabel('Amount from').fill('200')
await page.getByText(/^1 document$/).first().waitFor()
const chips = await page.locator('.chip').allInnerTexts()
assert.ok(chips.some(c => c.includes('200') && c.includes('EUR')), chips.join(' | '))
await page.getByRole('button', { name: /Remove filter.*Amount/ }).click()
await page.getByText(/^2 documents$/).first().waitFor()
step('save the filter as a view')
await page.getByRole('button', { name: 'Save as view' }).click()
await page.locator('dialog[open] input').fill(`Cars ${run}`)
await page.locator('dialog[open] button.primary').click()
await page.locator('dialog[open]').waitFor({ state: 'detached' })
await page.waitForTimeout(300)
const view = (await (await api.get('/api/v1/views')).json()).items.find(v => v.name === `Cars ${run}`)
assert.ok(view, 'view saved')
assert.equal(view.count, 2)
assert.equal(view.query.field_filters[0].field, names.kind)
step('batch: set a field on all matches')
await page.locator('.tile-check input').first().click()
await page.getByRole('button', { name: /^Field$/ }).click()
const dlg = page.locator('dialog[open]')
await dlg.locator('select').first().selectOption(names.end)
await dlg.locator('input[type="date"]').fill('2028-12-31')
await dlg.locator('button.primary').click()
await dlg.getByText(/1 change/).waitFor()
await shot(page, 'batch-field-preview')
await dlg.getByRole('button', { name: /Change 1 document/ }).click()
await dlg.waitFor({ state: 'detached' })
await page.waitForTimeout(500)
const v0 = await valuesOf(docs[0].id), v1 = await valuesOf(docs[1].id)
assert.ok(v0[names.end] === '2028-12-31' || v1[names.end] === '2028-12-31', JSON.stringify([v0, v1]))
step('without a tag')
await page.goto(`${DOCS}/documents?tag=ins-${run}&not=old-${run}`)
await page.getByText(/^3 documents$/).first().waitFor()
assert.ok(await noSideways(page))

// --- number ranges ----------------------------------------------------------------------------------------------------
step('Settings › Filing › Paper: a number range')
const firm = await (await api.post('/api/v1/entities', { data: { name: `Firm ${run}` } })).json()
const prefix = `F${run.slice(-3).replace(/[^a-z0-9]/g, '')}`.toUpperCase().replace(/^([^A-Z])/, 'F$1').slice(0, 8)
await page.goto(`${DOCS}/settings/filing`)
await page.getByRole('tab', { name: 'Paper' }).click()
await page.getByPlaceholder('Name, e.g. Company').fill(`Firm ${run}`)
await page.getByPlaceholder('F', { exact: true }).fill(prefix)
await page.getByRole('button', { name: /\+ Range/ }).click()
const row = page.locator('fieldset.asn-range', { has: page.locator(`input[value="${prefix}"]`) })
await row.waitFor()
await row.getByLabel('Spaces').selectOption(firm.id)
await row.getByRole('button', { name: 'Save' }).click()
await page.waitForTimeout(500)
await shot(page, 'paper-ranges', true)
const range = (await (await api.get('/api/v1/paper/ranges')).json()).items.find(r => r.prefix === prefix)
assert.equal(range.space_id, firm.id)
const fd = await upload(`Firm paper ${run}.txt`, `Firm paper ${run}`)
await api.post(`/api/v1/documents/${fd.id}/move`, { data: { space_id: firm.id } })
await page.goto(`${DOCS}/documents/${fd.id}`)
await page.getByRole('button', { name: 'Keep paper' }).click()
await page.locator('.paper .chip', { hasText: `${prefix}-` }).waitFor()
await shot(page, 'document-asn-range')
await ctx.close()

// --- phone ------------------------------------------------------------------------------------------------------------------
step('Pixel 7: document page and the stack details sheet')
const phone = await signedIn({ ...devices['Pixel 7'] })
await phone.page.goto(`${DOCS}/documents/${docs[0].id}`)
await phone.page.locator('form.cf').waitFor()
await phone.page.locator('form.cf').scrollIntoViewIfNeeded()
assert.ok(await noSideways(phone.page), 'document page: no sideways scrolling')
await shot(phone.page, 'phone-document-fields')
// put one document on the stack (unfiled) with values
await api.post(`/api/v1/documents/${docs[2].id}/unfile`)
for (const d of (await (await api.get('/api/v1/documents', { params: { status: 'inbox', limit: 200 } })).json()).items) {
  if (d.id !== docs[2].id) await api.post(`/api/v1/documents/${d.id}/file`)
}
await phone.page.goto(`${DOCS}/`)
await phone.page.locator('.stack-card').waitFor()
const fixed = await phone.page.evaluate(() => document.scrollingElement.scrollHeight <= window.innerHeight + 1)
assert.ok(fixed, 'the stack is a fixed screen')
await shot(phone.page, 'phone-stack')
await phone.page.locator('.stack-sum').tap()
const sheet = phone.page.locator('.stack-sheet')
await sheet.locator('form.cf').waitFor()
assert.equal(await sheet.locator('form.cf').getByLabel(names.nr).inputValue(), 'HAUS-1')
await sheet.locator('form.cf').getByLabel(names.nr).fill('HAUS-2')
await sheet.locator('form.cf').getByRole('button', { name: 'Save' }).tap()
await sheet.locator('form.cf button.primary').waitFor({ state: 'detached' })
assert.equal((await valuesOf(docs[2].id))[names.nr], 'HAUS-2')
assert.ok(await noSideways(phone.page))
await shot(phone.page, 'phone-stack-sheet-fields')
await phone.page.locator('.stack-sheet .sheet-head button').tap()
assert.ok(await phone.page.evaluate(() => document.scrollingElement.scrollHeight <= window.innerHeight + 1), 'still fixed after the sheet')
step('Pixel 7: filters sheet with more filters')
await phone.page.goto(`${DOCS}/documents?tag=ins-${run}`)
await phone.page.getByRole('button', { name: /Filters/ }).tap()
await phone.page.locator('.filters-sheet .more-filters summary').tap()
await phone.page.locator('.filters-sheet .more-filters').evaluate(e => e.scrollIntoView({ block: 'start' }))
assert.ok(await noSideways(phone.page))
await shot(phone.page, 'phone-more-filters')
await phone.ctx.close()
await browser.close()
console.log('ok')
