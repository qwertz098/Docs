// Search hits marked in the browser against a running Docs (same setup as share.e2e.mjs; only Docs is needed):
// - the hits of a word search are marked in the tiles' titles and snippets; markup in a document's text stays text;
// - a document opened from the hits shows them marked in its text, with the count, "Next hit" and ✕ (marks away);
// - the last word is a prefix, a phrase in quotes only in its order, accents do not matter; on a phone too;
// - prefixes (korrespondent:, art:, jahr:) are filters, the search field offers them and completes their values,
//   similar words find the plural, and a "how many" question is counted by the database with a link to the list.
//   Run: NODE_PATH=$(npm root -g) node e2e/search.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36).replace(/\d/g, d => 'qrstuvwxyz'[Number(d)])  // letters only: one word
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const word = `Zebra${run}`  // unique per run
const text = [`Letter about the ${word}fütterung.`, 'Filler line. '.repeat(40),
  `<img src=x onerror="document.title='pwned'"> Second mention of the ${word.toUpperCase()}FÜTTERUNG here,`,
  'more filler. '.repeat(60), `and a third: ${word}futterung, with an accent missing.`].join('\n')
const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name: `${word}.txt`, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
assert.equal(r.status(), 200, await r.text())
const doc = (await r.json()).added[0]
await api.patch(`/api/v1/documents/${doc.id}`, { data: { title: `${word} feeding plan` } })

const hits = async q => (await (await api.get('/api/v1/documents', { params: { q, mode: 'words' } })).json())
step('API: prefix of the last word, accents, phrase order, plain snippet')
assert.equal((await hits(word.slice(0, -2))).total, 1)
assert.equal((await hits(`${word}futterung`)).total, 1)  // "fütterung" without the accent
assert.equal((await hits(`"letter about"`)).total >= 1, true)
assert.equal((await hits(`"about letter" ${word}`)).total, 0)
const snip = (await hits(`${word}fütterung`)).items[0].snippet
assert.ok(snip && !snip.includes('<b>') && !snip.includes('['), snip)

step('API: prefixes as filters, similar words, a count question')
const corr = `Werk${run} Beispiel GmbH`
const made = []
for (const [i, type, date] of [[1, 'invoice', '2025-02-01'], [2, 'invoice', '2025-06-01'], [3, 'letter', '2025-07-01'], [4, 'invoice', '2024-03-01']]) {
  const u = await api.post('/api/v1/documents/upload', { multipart: { files: { name: `werk${run}-${i}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`Rechnungen ${run} Nummer ${i}`) } } })
  const d = (await u.json()).added[0]
  made.push(d.id)
  assert.equal((await api.patch(`/api/v1/documents/${d.id}`, { data: { correspondent: corr, doc_type: type, doc_date: date } })).status(), 200)
}
assert.equal((await hits(`korrespondent:"${corr}" art:invoice jahr:2025`)).total, 2)
assert.equal((await hits(`correspondent:werk${run} -tag:nothing year:2024-2025`)).total, 4)
assert.equal((await hits(`rechnung ${run}`)).total, 4)  // "Rechnungen" found by "rechnung" (and the other way round)
const counted = await (await api.post('/api/v1/ask', { data: { question: `How many invoices from Werk${run} in 2025?` } })).json()
assert.equal(counted.count.n, 2, JSON.stringify(counted))

const browser = await chromium.launch()
try {
  for (const [label, opts] of [['desktop', { viewport: { width: 1280, height: 900 } }], ['pixel7', devices['Pixel 7']]]) {
    const ctx = await browser.newContext({ ...opts, locale: 'en-US' })
    await ctx.addCookies((await api.storageState()).cookies)
    const page = await ctx.newPage()
    const errors = []
    page.on('pageerror', e => errors.push(String(e)))
    step(`${label}: hits marked in the list`)
    await page.goto(`${DOCS}/documents?q=${encodeURIComponent(word)}&mode=words`)
    const tile = page.locator('.tile', { hasText: 'feeding plan' }).first()
    await tile.waitFor()
    assert.match(await tile.locator('.t mark').first().innerText(), new RegExp(word, 'i'))
    assert.ok(await tile.locator('.snippet mark').count() >= 1, 'snippet hit marked')
    assert.equal(await tile.locator('.snippet img').count(), 0)
    await shot(page, `search-list-${label}`)
    step(`${label}: the document opened from the hits shows them in its text`)
    await tile.click()
    await page.waitForURL(/\/documents\/[^?]+\?q=/)
    const bar = page.locator('.hits-bar')
    await bar.waitFor()
    assert.match(await bar.innerText(), /3 hits for/)
    const marks = page.locator('.textbox mark')
    assert.equal(await marks.count(), 3)
    assert.equal(await page.locator('.textbox mark.current').count(), 1)
    assert.equal(await page.locator('.textbox img').count(), 0)  // markup in the text stays text
    assert.match(await page.locator('.textbox').innerText(), /<img src=x/)
    await page.getByRole('button', { name: /Next hit/ }).click()
    assert.match(await page.getByRole('button', { name: /Next hit/ }).innerText(), /2\/3/)
    assert.equal(await marks.nth(1).getAttribute('class'), 'current')
    const box = await page.locator('.textbox').boundingBox()
    assert.ok(box && box.width <= (opts.viewport?.width ?? 412), 'text box fits the screen')
    await shot(page, `search-doc-${label}`)
    await page.getByRole('button', { name: 'Remove the marks' }).click()
    await bar.waitFor({ state: 'detached' })
    assert.equal(await page.locator('.textbox mark').count(), 0)
    assert.doesNotMatch(page.url(), /\?q=/)
    assert.notEqual(await page.title(), 'pwned')
    if (label === 'desktop') {
      step('desktop: the search field offers the prefixes and completes a correspondent')
      const field = page.getByRole('combobox', { name: 'Search' })
      await field.click()
      await field.fill('')
      await page.locator('.search-suggest').getByText('correspondent:', { exact: true }).waitFor()
      await field.fill('corr')
      await page.locator('.search-suggest [role=option]', { hasText: 'correspondent:' }).click()
      assert.equal(await field.inputValue(), 'correspondent:')
      await field.pressSequentially(`werk${run}`)
      const option = page.locator('.search-suggest [role=option]', { hasText: corr })
      await option.waitFor()
      await field.press('ArrowDown')
      await field.press('Enter')
      assert.equal(await field.inputValue(), `correspondent:"${corr}" `)
      await field.pressSequentially('type:invoice')
      await field.press('Enter')  // no suggestion chosen: the search runs
      await page.waitForURL(/\/documents\?q=/)
      await page.locator('.tile', { hasText: `werk${run}-1` }).waitFor()
      assert.equal(await page.locator('.tile').count(), 3)
      assert.equal(await page.locator('.tile .t mark').count(), 0)  // prefixes are filters, not words to mark
      await shot(page, 'search-prefixes')
      step('desktop: a count question is answered from the database with a link to the list')
      await page.goto(`${DOCS}/documents?q=${encodeURIComponent(`How many invoices from Werk${run} in 2025?`)}`)
      const card = page.locator('.answer-card[data-count]')
      await card.waitFor()
      assert.equal(await card.getAttribute('data-count'), '2')
      assert.match(await card.innerText(), /2 documents/)
      await shot(page, 'search-count')
      await card.getByRole('link', { name: 'Show the list' }).click()
      await page.waitForURL(/year%3A2025|year:2025/)
      await page.locator('.tile', { hasText: `werk${run}-2` }).waitFor()
      assert.equal(await page.locator('.tile').count(), 2)
    }
    assert.deepEqual(errors, [])
    await ctx.close()
  }
} finally {
  await browser.close()
  await api.delete(`/api/v1/documents/${doc.id}`)
  for (const id of made) await api.delete(`/api/v1/documents/${id}`)
}
console.log('search e2e: ok')
