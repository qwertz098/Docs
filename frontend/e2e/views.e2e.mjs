// Saved views in the browser against a running Docs (same setup as fields.e2e.mjs; only Docs is needed):
// - "+ New view" opens the list with the filters open and the hint; a tag chosen there is saved as a view, which opens;
// - "Edit views" › "Rename" renames an own view;
// - "Change filters" on the view shows its filters in the normal filter UI with a banner: a "without tag" filter added
//   there and "Update view" store them in the view; "Cancel" leaves the view as it was; "Save as new view" makes a copy;
// - a view that comes with Docs (tax this year) is copied with "Copy as template", the copy changed and updated, the
//   original stays;
// - on a phone (Pixel 7) "+ New view" and "Change filters" open the filter sheet; no sideways scrolling.
//   Run: NODE_PATH=$(npm root -g) node e2e/views.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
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
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const views = async () => (await (await api.get('/api/v1/views')).json()).items
const viewNamed = async name => (await views()).find(v => v.name === name)
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)
const year = new Date().getFullYear()

// three documents of a house, one of them paid; one tax document of this year
const house = `house-${run}`, paid = `paid-${run}`
const docs = [await upload(`power-${run}.txt`, `Power bill ${run}`), await upload(`water-${run}.txt`, `Water bill ${run}`), await upload(`tax-${run}.txt`, `Tax receipt ${run}`)]
for (const d of docs.slice(0, 2)) await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: [house] } })
await api.post(`/api/v1/documents/${docs[1].id}/tags`, { data: { add: [paid] } })
await api.post(`/api/v1/documents/${docs[2].id}/tags`, { data: { add: ['tax', house] } })
await api.patch(`/api/v1/documents/${docs[2].id}`, { data: { doc_date: `${year}-06-15` } })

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
const answer = async (page, value) => {  // the name prompt
  const dlg = page.locator('dialog[open]')
  if (value !== undefined) await dlg.locator('input').fill(value)
  await dlg.locator('button.primary').click()
  await dlg.waitFor({ state: 'detached' })
}

const { ctx, page } = await signedIn({ viewport: { width: 1366, height: 900 } })
step('"+ New view": the list with the filters open and the hint')
await page.goto(`${DOCS}/documents`)
await page.getByRole('link', { name: /New view/ }).click()
await page.getByText('Choose filters, then save as view').first().waitFor()
assert.ok(await page.locator('aside .more-filters').evaluate(e => e.open), 'more filters open')
assert.equal(await page.getByRole('button', { name: 'Save as view' }).count(), 0, 'no save before a filter')
await shot(page, 'desktop-new-view')
await page.locator('aside .facet-item', { hasText: house }).click()
await page.getByText(/^3 documents$/).first().waitFor()
await page.getByRole('button', { name: 'Save as view' }).click()
await answer(page, `House ${run}`)
await page.waitForURL(/[?&]view=/)
await page.locator('h1', { hasText: `House ${run}` }).waitFor()
let mine = await viewNamed(`House ${run}`)
assert.deepEqual(mine.query, { tags: [house] })

step('"Edit views" › Rename')
await page.goto(`${DOCS}/documents`)
await page.getByRole('button', { name: 'Edit views' }).click()
await page.getByRole('button', { name: `Rename: House ${run}` }).click()
await answer(page, `My house ${run}`)
await page.locator('.view-tile', { hasText: `My house ${run}` }).waitFor()
await shot(page, 'desktop-edit-views')
await page.getByRole('button', { name: 'Done' }).click()
mine = await viewNamed(`My house ${run}`)
assert.ok(mine, 'renamed')

step('"Change filters": banner, a filter more, "Update view"')
await page.locator('a.view-tile', { hasText: `My house ${run}` }).click()
await page.getByText(/^3 documents$/).first().waitFor()
await page.getByRole('button', { name: 'Change filters' }).click()
const banner = page.locator('.view-edit')
await banner.getByText(`Editing view “My house ${run}”`).waitFor()
assert.equal(await page.locator('aside .facet-item', { hasText: house }).getAttribute('aria-pressed'), 'true', 'the view\'s tag is chosen in the facets')
const more = page.locator('aside .more-filters')
if (!(await more.evaluate(e => e.open))) await more.locator('summary').click()
await more.getByLabel('Without the tag').fill(paid)
await more.locator('form button', { hasText: '+' }).click()
await page.getByText(/^2 documents$/).first().waitFor()
await shot(page, 'desktop-change-filters')
await banner.getByRole('button', { name: 'Update view' }).click()
await page.waitForURL(u => u.searchParams.get('view') === mine.id && !u.searchParams.has('edit'))
await page.getByText(/^2 documents$/).first().waitFor()
assert.deepEqual((await viewNamed(`My house ${run}`)).query, { tags: [house], tags_not: [paid] })

step('"Cancel" leaves the view; "Save as new view" makes a copy')
await page.getByRole('button', { name: 'Change filters' }).click()
await page.getByRole('button', { name: `Remove filter ≠ ${paid}` }).click()
await page.getByText(/^3 documents$/).first().waitFor()
await banner.getByRole('button', { name: 'Cancel' }).click()
await page.getByText(/^2 documents$/).first().waitFor()
assert.deepEqual((await viewNamed(`My house ${run}`)).query, { tags: [house], tags_not: [paid] })
await page.getByRole('button', { name: 'Change filters' }).click()
await more.getByLabel('Date from').fill(`${year}-01-01`)
await page.getByText(/^1 document$/).first().waitFor()
// an answer that comes late never replaces the one of the filters chosen since (here: two results without the date)
let late = 0
const slow = async r => {
  if (!new URL(r.request().url()).searchParams.has('date_from')) { await new Promise(x => setTimeout(x, 1000)); late++ }
  await r.continue()
}
await page.route('**/api/v1/documents?*', slow)
await more.getByLabel('Date from').fill('')
await more.getByLabel('Date from').fill(`${year}-01-01`)
await page.getByText(/^1 document$/).first().waitFor()
await page.waitForTimeout(1500)
assert.equal(late, 1, 'the slow answer came')
assert.equal(await page.getByText(/^2 documents$/).count(), 0, 'the late answer took over the list')
await page.unroute('**/api/v1/documents?*', slow)
await banner.getByRole('button', { name: 'Save as new view' }).click()
assert.equal(await page.locator('dialog[open] input').inputValue(), `My house ${run} (copy)`)
await answer(page, `House this year ${run}`)
await page.locator('h1', { hasText: `House this year ${run}` }).waitFor()
assert.deepEqual((await viewNamed(`House this year ${run}`)).query, { tags: [house], tags_not: [paid], date_from: `${year}-01-01` })
assert.deepEqual((await viewNamed(`My house ${run}`)).query, { tags: [house], tags_not: [paid] })

step('a view that comes with Docs: "Copy as template", change the copy, the original stays')
const tax = (await views()).find(v => v.builtin === 'tax')
await page.goto(`${DOCS}/documents?view=${tax.id}`)
assert.equal(await page.getByRole('button', { name: 'Change filters' }).count(), 0, 'no "Change filters" on a built-in view')
await page.getByRole('button', { name: 'Copy as template' }).click()
await page.waitForURL(u => u.searchParams.has('edit') && u.searchParams.get('year') === 'current' && u.searchParams.getAll('tag').includes('tax'))
await banner.getByText(/Editing view “Tax .* \(copy\)”/).waitFor()
await page.locator('aside .facet-item', { hasText: house }).click()
await page.getByText(/^1 document$/).first().waitFor()
await shot(page, 'desktop-copy-template')
await banner.getByRole('button', { name: 'Update view' }).click()
await page.waitForURL(u => u.searchParams.has('view') && !u.searchParams.has('edit'))
const copy = (await views()).find(v => v.id === new URL(page.url()).searchParams.get('view'))
assert.equal(copy.builtin, null)
assert.deepEqual(copy.query, { tags: ['tax', house], year: 'current' })
assert.equal(copy.count, 1)
assert.deepEqual((await views()).find(v => v.id === tax.id).query, { tag: 'tax', year: 'current' })
await ctx.close()

step('Pixel 7: "+ New view" and "Change filters" open the filter sheet')
const phone = await signedIn({ ...devices['Pixel 7'], viewport: { width: 390, height: 844 } })
const p = phone.page
await p.goto(`${DOCS}/documents`)
await p.locator('.view-new').waitFor()
assert.ok(await noSideways(p))
await p.locator('.view-new').scrollIntoViewIfNeeded()
await shot(p, 'phone-tiles')
await p.locator('.view-new').tap()
const sheet = p.locator('.filters-sheet')
await sheet.getByText('Choose filters, then save as view').waitFor()
await shot(p, 'phone-new-view-sheet')
await sheet.locator('.facet-item', { hasText: house }).tap()
await sheet.getByRole('button', { name: /^Show 3$/ }).tap()
await sheet.waitFor({ state: 'detached' })
await p.getByRole('button', { name: 'Save as view' }).waitFor()
assert.ok(await noSideways(p))
await shot(p, 'phone-new-view-list')
await p.goto(`${DOCS}/documents?view=${mine.id}`)
await p.getByRole('button', { name: 'Change filters' }).tap()
await sheet.getByText(`Editing view “My house ${run}”`).waitFor()
assert.ok(await noSideways(p))
await shot(p, 'phone-change-filters-sheet')
await sheet.getByRole('button', { name: /^Show 2$/ }).tap()
await sheet.waitFor({ state: 'detached' })
await p.locator('.view-edit').getByRole('button', { name: 'Update view' }).waitFor()
assert.ok(await noSideways(p))
await shot(p, 'phone-change-filters-banner')
await phone.ctx.close()
await browser.close()

for (const v of await views()) if (!v.builtin && v.name.includes(run)) await api.delete(`/api/v1/views/${v.id}`)
for (const v of await views()) if (v.id === copy.id) await api.delete(`/api/v1/views/${v.id}`)
console.log('ok')
