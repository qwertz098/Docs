// The tag tree in the browser against a running Docs (same setup as views.e2e.mjs; only Docs is needed):
// - Settings › Filing shows the tags as a tree: tags below a tag indented under it, counts with the tags below (each
//   document once); ▾/▸ collapses a branch and the browser remembers it after a reload;
// - "Parent tag" puts a tag under another one and back to the top; a tag below it is never offered (no circle);
// - in the document list the filter column indents the tags below; a filter on the parent finds the documents of the
//   tags below it, the chip shows the path "Parent › Child", "Only the chosen tags" takes the tag alone;
// - deleting a tag moves the tags below it up at once (Undo puts it back), and the server does the same afterwards;
// - on a phone (Pixel 7) Settings › Filing and the filter sheet fit without sideways scrolling and show the tree.
//   Run: NODE_PATH=$(npm root -g) node e2e/tags.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name, fullPage = false) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `tags-${name}.png`), fullPage }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
await api.post('/api/v1/whats-new/seen', { data: {} })  // a fresh instance greets with "What's new" once
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const tags = async () => Object.fromEntries((await (await api.get('/api/v1/tags')).json()).items.map(x => [x.name, x]))
const newTag = async (name, parent) => {
  const r = await api.post('/api/v1/tags', { data: { name, group: `Tree ${run}`, ...(parent ? { parent_id: parent.id } : {}) } })
  assert.equal(r.status(), 200, await r.text())
  return r.json()
}
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

// invented: home › power › meter, and car; one document on each tag
const home = `home-${run}`, power = `power-${run}`, meter = `meter-${run}`, car = `car-${run}`
const tHome = await newTag(home), tPower = await newTag(power, tHome)
await newTag(meter, tPower)
await newTag(car)
for (const name of [home, power, meter, car]) {
  const d = await upload(`${name}.txt`, `Letter about ${name}`)
  await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: [name] } })
}
let all = await tags()
assert.equal(all[home].count, 1)
assert.equal(all[home].count_tree, 3)
assert.equal(all[meter].path, `${home} › ${power} › ${meter}`)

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
const row = (page, name) => page.locator('.tag-row-tree').filter({ has: page.getByLabel(`Colour: ${name}`, { exact: true }) })
const depth = async (page, name) => Number(await row(page, name).getAttribute('data-depth'))

const { ctx, page } = await signedIn({ viewport: { width: 1366, height: 900 } })
step('Settings › Filing: the tree, counts with the tags below')
await page.goto(`${DOCS}/settings/filing`)
await row(page, meter).waitFor()
assert.deepEqual([await depth(page, home), await depth(page, power), await depth(page, meter), await depth(page, car)], [0, 1, 2, 0])
assert.match(await row(page, home).locator('.count-col').innerText(), /^3 documents$/)
assert.match(await row(page, home).locator('.count-col').getAttribute('title'), /^1 document carries this tag itself$/)
await page.getByText('A filter on a tag also finds the documents of the tags below it').waitFor()
await shot(page, 'filing-tree')

step('collapse a branch; the browser remembers it')
await page.getByRole('button', { name: `Hide the tags below: ${home}` }).click()
await row(page, power).waitFor({ state: 'detached' })
assert.equal(await row(page, meter).count(), 0)
await page.reload()
await row(page, home).waitFor()
assert.equal(await row(page, power).count(), 0, 'still collapsed after a reload')
await page.getByRole('button', { name: `Show the tags below: ${home}` }).click()
await row(page, meter).waitFor()

step('"Parent tag": under another tag and back to the top; no circle offered')
const homeChoices = await page.getByLabel(`Parent tag: ${home}`).locator('option').allInnerTexts()
assert.ok(!homeChoices.some(x => x.includes(power) || x.includes(meter)), `no tag below it: ${homeChoices}`)
await page.getByLabel(`Parent tag: ${car}`).selectOption({ label: home })
await row(page, car).getByRole('button', { name: 'Save' }).click()
await page.waitForFunction(n => [...document.querySelectorAll('.tag-row-tree')].some(r => r.querySelector(`input[aria-label="Colour: ${n}"]`) && r.getAttribute('data-depth') === '1'), car)
all = await tags()
assert.equal(all[car].parent_id, all[home].id)
assert.equal(all[home].count_tree, 4)
await page.getByLabel(`Parent tag: ${car}`).selectOption({ value: '' })
await row(page, car).getByRole('button', { name: 'Save' }).click()
await page.waitForFunction(n => [...document.querySelectorAll('.tag-row-tree')].some(r => r.querySelector(`input[aria-label="Colour: ${n}"]`) && r.getAttribute('data-depth') === '0'), car)
assert.equal((await tags())[car].parent_id, null)

step('document list: the tree in the filter column, a parent finds the tags below, path in the chip, "Only the chosen tags"')
await page.goto(`${DOCS}/documents?all=1`)
const facet = page.locator('aside details.facet', { has: page.locator('summary', { hasText: `Tree ${run}` }) })
await facet.locator('.facet-item', { hasText: meter }).waitFor()
assert.equal(await facet.locator('.facet-item', { hasText: meter }).getAttribute('data-depth'), '2')
assert.match(await facet.locator('.facet-item', { hasText: home }).innerText(), /3$/)
await facet.locator('.facet-item', { hasText: home }).click()
await page.getByText(/^3 documents$/).first().waitFor()
await shot(page, 'list-parent')
const more = page.locator('aside .more-filters')
if (!(await more.evaluate(e => e.open))) await more.locator('summary').click()
await more.getByLabel('Only the chosen tags (not the tags below them)').click()  // the URL changes in a transition: check() looks too early
await page.getByText(/^1 document$/).first().waitFor()
assert.equal(new URL(page.url()).searchParams.get('exact'), '1')
await page.getByRole('button', { name: 'Remove filter Only the chosen tags (not the tags below them)' }).click()
await page.getByText(/^3 documents$/).first().waitFor()
await facet.locator('.facet-item', { hasText: home }).click()
await facet.locator('.facet-item', { hasText: meter }).click()
await page.getByText(/^1 document$/).first().waitFor()
await page.getByRole('button', { name: `Remove filter ${home} › ${power} › ${meter}` }).waitFor()

step('delete a tag: the tags below move up at once, Undo puts it back, the server moves them afterwards')
await page.goto(`${DOCS}/settings/filing`)
await row(page, meter).waitFor()
await row(page, power).getByRole('button', { name: `Remove: ${power}` }).click()
await row(page, power).waitFor({ state: 'detached' })
assert.equal(await depth(page, meter), 1, 'meter moved up under home')
await page.getByRole('button', { name: 'Undo' }).click()
await row(page, power).waitFor()
assert.equal(await depth(page, meter), 2)
await row(page, power).getByRole('button', { name: `Remove: ${power}` }).click()
await row(page, power).waitFor({ state: 'detached' })
await page.waitForTimeout(11000)  // the undo time, then the step runs
for (let i = 0; i < 20 && (await tags())[power]; i++) await page.waitForTimeout(300)
all = await tags()
assert.equal(all[power], undefined)
assert.equal(all[meter].parent_id, all[home].id)
assert.equal(all[home].count_tree, 2)
await shot(page, 'filing-after-delete')
await ctx.close()

step('Pixel 7: Settings › Filing and the filter sheet fit and show the tree')
const phone = await signedIn({ ...devices['Pixel 7'], viewport: { width: 390, height: 844 } })
const p = phone.page
await p.goto(`${DOCS}/settings/filing`)
await row(p, meter).waitFor()
assert.ok(await noSideways(p), 'Settings › Filing: no sideways scrolling')
const toggle = await p.getByRole('button', { name: `Hide the tags below: ${home}` }).boundingBox()
assert.ok(toggle.width >= 44 && toggle.height >= 44, `toggle ${toggle.width}×${toggle.height}`)
await shot(p, 'phone-filing')
await p.goto(`${DOCS}/documents?all=1`)
await p.locator('.filter-btn').tap()
const sheet = p.locator('.filters-sheet')
const sheetFacet = sheet.locator('details.facet', { has: p.locator('summary', { hasText: `Tree ${run}` }) })
await sheetFacet.locator('.facet-item', { hasText: meter }).waitFor()
assert.equal(await sheetFacet.locator('.facet-item', { hasText: meter }).getAttribute('data-depth'), '1')
await sheetFacet.locator('.facet-item', { hasText: home }).tap()
await sheet.getByRole('button', { name: /^Show 2$/ }).waitFor()
assert.ok(await noSideways(p), 'filter sheet: no sideways scrolling')
await shot(p, 'phone-filter-sheet')
await phone.ctx.close()
await browser.close()

for (const name of [meter, home, car]) { const x = (await tags())[name]; if (x) await api.delete(`/api/v1/tags/${x.id}`) }
console.log('ok')
