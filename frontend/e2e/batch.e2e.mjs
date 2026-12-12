// Batch editing in the browser against a running Docs (same setup as share.e2e.mjs; only Docs is needed, with
// DOCS_AI_TOKEN set for the agent's proposal – any value of 20 characters or more, passed here as AI_TOKEN):
// - documents are ticked one by one and with Shift, "select all shown", tags are previewed, changed and undone from the
//   toast; "select all N matches" takes more than one page, deletes them into the trash and the undo brings them back;
// - the bar and the dialog fit a 390 px phone (no sideways scrolling), in German;
// - a workflow is applied to the documents already there (Settings › Workflows) and undone from a document's history;
// - an agent's batch that deletes is one proposal on the Tasks page, confirmed once.
//   Run: NODE_PATH=$(npm root -g) node e2e/batch.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD, AI_TOKEN to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const AI_TOKEN = process.env.AI_TOKEN ?? ''
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const tagged = async (tag, n, word) => {
  const out = []
  for (let i = 0; i < n; i++) {
    const d = await upload(`${word} ${run} ${String(i).padStart(2, '0')}.txt`, `${word} ${run} number ${i}`)
    await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: [tag] } })
    out.push(d)
  }
  return out
}
const tagsOf = async id => (await (await api.get(`/api/v1/documents/${id}`)).json()).tags.map(t => t.name)
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

for (const p of (await (await api.get('/api/v1/proposals')).json()).items.filter(x => x.command === 'document.batch')) {  // left from an earlier run
  await api.post(`/api/v1/proposals/${p.id}/decide`, { data: { id: p.id, accept: false } })
}
const small = `few-${run}`, many = `many-${run}`
const few = await tagged(small, 6, 'Letter')
await tagged(many, 62, 'Flyer')

const browser = await chromium.launch()
async function signedIn(options = {}, lang = 'en') {
  const ctx = await browser.newContext({ locale: lang === 'de' ? 'de-DE' : 'en-US', deviceScaleFactor: 1, ...options })
  const page = await ctx.newPage()
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}

// --- tick, Shift, select all shown, tags with preview, undo from the toast -----------------------------------------------
const { ctx, page } = await signedIn({ viewport: { width: 1280, height: 900 } })
await page.goto(`${DOCS}/documents?tag=${small}`)
await page.waitForSelector('.tile-wrap')
const boxes = page.locator('.tile-check input')
assert.equal(await boxes.count(), 6)
await boxes.nth(0).click()
await boxes.nth(2).click({ modifiers: ['Shift'] })
await page.getByRole('toolbar').getByText('3 selected').waitFor()
step('one tick and Shift+click tick three documents')
await boxes.nth(3).focus()
await page.keyboard.press('Shift+Space')
await page.getByRole('toolbar').getByText('4 selected').waitFor()
step('Shift+Space ticks from the keyboard')
await page.keyboard.press('Escape')
await page.locator('.batch-bar').waitFor({ state: 'detached' })
await boxes.nth(0).click()
await page.getByRole('button', { name: 'Select all shown' }).click()
await page.getByRole('toolbar').getByText('6 selected').waitFor()
await shot(page, 'desktop-en-selected')
await page.getByRole('toolbar').getByRole('button', { name: 'Tags', exact: true }).click()
const dlg = page.locator('dialog[open]')
await dlg.getByLabel('Add tags').fill(`Tax-${run}`)
await dlg.getByRole('button', { name: 'Show what changes' }).click()
await dlg.getByText('6 documents: 6 change, 0 already so, 0 skipped').waitFor()
await shot(page, 'desktop-en-preview')
await dlg.getByRole('button', { name: 'Change 6 documents' }).click()
await page.locator('.toast').getByText('6 documents changed').waitFor()
await shot(page, 'desktop-en-toast')
assert.ok((await tagsOf(few[0].id)).includes(`Tax-${run}`))
step('tags previewed and changed on six documents, the toast offers Undo')
await page.locator('.toast').getByRole('button', { name: 'Undo' }).click()
await page.locator('.toast').getByText('6 documents put back').waitFor()
assert.ok(!(await tagsOf(few[0].id)).includes(`Tax-${run}`))
step('undo from the toast puts all six back')

// --- all matches of the filter (more than one page): delete into the trash and back ---------------------------------
await page.goto(`${DOCS}/documents?tag=${many}`)
await page.waitForSelector('.tile-wrap')
assert.equal(await page.locator('.tile-wrap').count(), 60)
await page.locator('.tile-check input').first().click()
await page.getByRole('button', { name: 'Select all shown' }).click()
await page.getByRole('button', { name: 'Select all 62 matches' }).click()
await page.getByText('All 62 matches of this filter').waitFor()
await page.getByRole('toolbar').getByRole('button', { name: 'Delete' }).click()
await dlg.getByText('62 documents: 62 change').waitFor()
await dlg.getByRole('button', { name: 'Change 62 documents' }).click()
await page.locator('.toast').getByText('62 documents changed').waitFor()
const inTrash = async () => (await (await api.get('/api/v1/documents', { params: { trash: true, tag: many } })).json()).total
assert.equal(await inTrash(), 62)
step('"select all 62 matches" took both pages into the trash')
await page.locator('.toast').getByRole('button', { name: 'Undo' }).click()
await page.locator('.toast').getByText('62 documents put back').waitFor()
assert.equal(await inTrash(), 0)
step('undo brought all 62 back from the trash')
await ctx.close()

// --- phone, German: bar and dialog fit -----------------------------------------------------------------------------------
const phone = await signedIn({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }, 'de')
await phone.page.evaluate(() => localStorage.setItem('docs.lang', 'de'))
await phone.page.goto(`${DOCS}/documents?tag=${small}`)
await phone.page.waitForSelector('.tile-wrap')
await phone.page.locator('.tile-check input').nth(1).click()
await phone.page.locator('.tile-check input').nth(4).click({ modifiers: ['Shift'] })
await phone.page.getByRole('toolbar').getByText('4 ausgewählt').waitFor()
assert.ok(await noSideways(phone.page), 'no sideways scrolling with the bar')
const bar = await phone.page.locator('.batch-bar').boundingBox()
assert.ok(bar && bar.x >= 0 && bar.x + bar.width <= 390, 'the bar fits the phone')
await shot(phone.page, 'phone-de-bar')
await phone.page.getByRole('toolbar').getByRole('button', { name: 'Verschieben' }).click()
await phone.page.locator('dialog[open]').waitFor()
await shot(phone.page, 'phone-de-move')
await phone.page.locator('dialog[open]').getByRole('button', { name: 'Abbrechen' }).click()
await phone.page.getByRole('toolbar').getByRole('button', { name: 'Art', exact: true }).click()
await phone.page.locator('dialog[open] select').selectOption('invoice')
await phone.page.locator('dialog[open]').getByRole('button', { name: 'Zeigen, was sich ändert' }).click()
await phone.page.locator('dialog[open]').getByText('4 Dokumente: 4 ändern sich').waitFor()
assert.ok(await noSideways(phone.page), 'no sideways scrolling with the preview')
await shot(phone.page, 'phone-de-preview')
await phone.page.locator('dialog[open]').getByRole('button', { name: '4 Dokumente ändern' }).click()
await phone.page.locator('.toast').getByText('4 Dokumente geändert').waitFor()
step('phone, German: Shift range, bar and preview fit 390 px; type set on four')
await phone.ctx.close()
await api.post('/api/v1/account/language', { data: { lang: 'en' } })

// --- a workflow applied to the documents already there, undone from a document's history ------------------------------
const wf = await (await api.post('/api/v1/workflows', { data: { name: `Check ${run}`, trigger: { type: 'button' }, conditions: [{ field: 'tag', op: 'has', value: small }],
  actions: [{ type: 'add_tags', tags: [`checked-${run}`] }] } })).json()
const w = await signedIn({ viewport: { width: 1280, height: 900 } })
await w.page.goto(`${DOCS}/settings/workflows`)
const card = w.page.locator('fieldset').filter({ has: w.page.locator(`input[value="Check ${run}"]`) })
await card.getByRole('button', { name: 'Apply to existing documents' }).click()
await w.page.locator('dialog[open]').getByText('6 documents: 6 change').waitFor()
await shot(w.page, 'desktop-en-workflow')
await w.page.locator('dialog[open]').getByRole('button', { name: 'Change 6 documents' }).click()
await w.page.locator('.toast').getByText('6 documents changed').waitFor()
assert.ok((await tagsOf(few[5].id)).includes(`checked-${run}`))
step('a workflow applied to the six documents already there')
await w.page.goto(`${DOCS}/documents/${few[5].id}`)
await w.page.getByRole('button', { name: 'Undo batch' }).click()
await w.page.locator('dialog[open]').getByText('6 documents go back').waitFor()
await shot(w.page, 'desktop-en-history-undo')
await w.page.locator('dialog[open]').getByRole('button', { name: 'Undo' }).click()
await w.page.locator('.toast').getByText('6 documents put back').waitFor()
assert.ok(!(await tagsOf(few[5].id)).includes(`checked-${run}`))
step('"Undo batch" in a document\'s history put the six back')
await api.delete(`/api/v1/workflows/${wf.id}`)

// --- an agent's batch that deletes: one proposal, confirmed once -------------------------------------------------------
if (AI_TOKEN) {
  const r = await api.post('/mcp/', { headers: { Authorization: `Bearer ${AI_TOKEN}`, Accept: 'application/json, text/event-stream', 'MCP-Protocol-Version': '2025-11-25' },
    data: { jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'document_batch', arguments: { ids: few.slice(0, 3).map(d => d.id), actions: [{ type: 'delete' }] } } } })
  const answer = JSON.parse((await r.json()).result.content[0].text)
  assert.equal(answer.command, 'document.batch')
  await w.page.goto(`${DOCS}/tasks`)
  const prop = w.page.locator('.proposal-card').filter({ hasText: 'Change 3 documents: Move to trash' })
  await prop.waitFor()
  await prop.getByText('The 3 documents').click()
  await shot(w.page, 'desktop-en-tasks-proposal')
  await prop.getByRole('button', { name: 'Accept' }).click()
  await w.page.locator('dialog[open]').getByRole('button', { name: 'Accept' }).click()
  await w.page.locator('.toast').getByText('3 documents changed').waitFor()
  const trashed = (await (await api.get('/api/v1/documents', { params: { trash: true, tag: small } })).json()).total
  assert.equal(trashed, 3)
  step('the agent\'s batch was one proposal, confirmed once for three documents')
  await w.page.locator('.toast').getByRole('button', { name: 'Undo' }).click()
  await w.page.locator('.toast').getByText('3 documents put back').waitFor()
} else step('AI_TOKEN not set: the agent\'s proposal is skipped')
await w.ctx.close()
await browser.close()
console.log('batch e2e: ok')
