// The statistics page and "more colour" in the browser against a running Docs (same setup as fields.e2e.mjs; only Docs
// is needed, best an empty one: the numbers are compared with the API's own):
// - Statistics in the side bar (desktop) and in "More" (phone); the tiles, the bars and the periods show what the API
//   counts, and each opens the document list with the same documents (type, correspondent, tag with the tags below it,
//   due in 30 days, a month of the chart by keyboard, an amount's currency); "As table" shows the table twin with links;
// - at 360 px (phone) and 1280 px nothing scrolls sideways, also with the tables open;
// - Settings › General › Colour "Colourful" sets data-colour on <html>, survives a reload and a second tab, turns the
//   automatic icons into the coloured ones, tints the tiles; "Subtle" leaves the look of before; a contrast spot check
//   (text on the tinted tiles, the stack's facts and tag chips, light and dark scheme) keeps 4.5:1.
//   Run: NODE_PATH=$(npm root -g) node e2e/stats.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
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
const back = async page => { await page.goBack(); await page.waitForSelector('[data-testid="tile-total"]'); await page.waitForSelector('.chart-card .bars') }
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const year = new Date().getFullYear()
const iso = d => d.toISOString().slice(0, 10)
const inDays = n => iso(new Date(Date.now() + n * 864e5))
async function doc(name, change, tags = []) {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name: `${name}-${run}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`${name} ${run}`) } } })
  assert.equal(r.status(), 200, await r.text())
  const d = (await r.json()).added[0]
  assert.equal((await api.patch(`/api/v1/documents/${d.id}`, { data: { id: d.id, ...change } })).status(), 200)
  if (tags.length) await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: tags } })
  return d
}
const before = await (await api.get('/api/v1/stats', { params: { year_from: year - 1, year_to: year } })).json()
const sumOf = (x, cur) => x.amounts.find(a => a.currency === cur)?.total ?? 0
// invented documents of this year: invoices of a utility, a credit note, a Swiss invoice, a letter; a tag tree
const house = `Haus-${run}`, power = `Strom-${run}`
const util = `Stadtwerke Musterstadt ${run}`
await api.post('/api/v1/tags', { data: { name: house } })
const parent = (await (await api.get('/api/v1/tags')).json()).items.find(t => t.name === house)
await api.post('/api/v1/tags', { data: { name: power, parent_id: parent.id } })
await doc('power-jan', { doc_type: 'invoice', correspondent: util, doc_date: `${year}-01-15`, amount: 120, currency: 'EUR', due_date: inDays(10) }, [power])
await doc('power-feb', { doc_type: 'invoice', correspondent: util, doc_date: `${year}-02-15`, amount: 80.5, currency: 'EUR', due_date: inDays(60) }, [power])
await doc('credit', { doc_type: 'credit_note', correspondent: util, doc_date: `${year}-02-20`, amount: 20, currency: 'EUR' }, [house])
await doc('swiss', { doc_type: 'invoice', correspondent: `Muster AG ${run}`, doc_date: `${year}-03-02`, amount: 300, currency: 'CHF' })
await doc('letter', { doc_type: 'letter', correspondent: util, doc_date: `${year}-03-05` })
const st = await (await api.get('/api/v1/stats', { params: { year_from: year - 1, year_to: year } })).json()
const ids = async query => (await (await api.get(`/api/v1/documents?${query}&limit=500`)).json()).total

const browser = await chromium.launch()
try {
  // --- desktop ---------------------------------------------------------------------------------------------------
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: 'en-GB' })
  const page = await ctx.newPage()
  await page.request.post(`${DOCS}/api/v1/auth/login`, { data: { login: LOGIN, password: PASSWORD } })
  await page.goto(`${DOCS}/`)
  step('Statistics in the side bar')
  await page.locator('nav.side a[href="/stats"]').click()
  await page.waitForSelector('[data-testid="tile-total"]')
  assert.equal(await page.locator('h1').innerText(), 'Statistics')
  assert.match(await page.getByTestId('tile-total').innerText(), new RegExp(`\\b${st.total}\\b`))
  assert.ok(await noSideways(page), 'no sideways scrolling at 1280 px')
  await shot(page, 'stats-desktop', true)

  step('a type bar opens the list of that type (same count as the API)')
  const invoices = st.types.find(t => t.code === 'invoice').count
  await page.locator('.bar-row', { hasText: 'Invoice' }).first().click()
  await page.waitForURL(/\/documents\?.*doc_type=invoice/)
  assert.match(page.url(), new RegExp(`from=${year - 1}-01-01`))
  assert.equal(await ids(`doc_types=invoice&date_from=${year - 1}-01-01&date_to=${year}-12-31`), invoices)
  await back(page)
  step('a correspondent and a parent tag (counting the tag below it)')
  await page.locator('.bar-row', { hasText: util }).click()
  await page.waitForURL(/correspondent=/)
  assert.equal(await ids(`correspondents=${encodeURIComponent(util)}`), 4)
  await back(page)
  const houseRow = st.tags.find(t => t.name === house)
  assert.equal(houseRow.count, 3, 'Haus counts the documents of Strom below it')
  await page.locator('.bar-row', { hasText: house }).first().click()
  await page.waitForURL(new RegExp(`tag=${encodeURIComponent(house)}`))
  await page.waitForSelector('.tile')
  assert.equal(await page.locator('.tile').count(), 3)
  await back(page)

  step('due in 30 days')
  await page.getByTestId('tile-due').click()
  await page.waitForURL(/due_from=/)
  assert.equal(await ids(`due_from=${inDays(0)}&due_to=${inDays(30)}`), st.due.next30)
  await back(page)

  step('a month of the chart by keyboard opens its documents')
  const plot = page.locator('.chart-card.wide .plot').first()
  await plot.focus()
  await page.keyboard.press('Home')
  for (let i = 0; i < 12 + 1; i++) await page.keyboard.press('ArrowRight')  // February of this year (the range starts with last year)
  assert.match(await page.locator('.chart-tip').innerText(), /February/)
  await page.keyboard.press('Enter')
  await page.waitForURL(new RegExp(`from=${year}-02-01&to=${year}-02-28|from=${year}-02-01&to=${year}-02-29`))
  await back(page)

  step('amounts per currency, never added; credit notes negative')
  assert.equal(Math.round((sumOf(st, 'EUR') - sumOf(before, 'EUR')) * 100) / 100, 180.5)
  assert.equal(Math.round((sumOf(st, 'CHF') - sumOf(before, 'CHF')) * 100) / 100, 300)
  assert.equal(await page.locator('.chart-card h2', { hasText: /Amounts in (EUR|CHF)/ }).count(), 2)
  step('"As table": the table twin with links, still no sideways scrolling')
  const card = page.locator('.chart-card', { has: page.locator('h2', { hasText: 'Amounts in EUR' }) })
  await card.getByRole('button', { name: 'As table' }).click()
  assert.ok(await card.locator('table a').count() > 0)
  await card.getByRole('button', { name: 'As chart' }).click()
  while (await page.getByRole('button', { name: 'As table' }).count()) await page.getByRole('button', { name: 'As table' }).first().click()
  assert.ok(await noSideways(page), 'tables open: no sideways scrolling at 1280 px')
  await page.locator('.chart-card', { has: page.locator('h2', { hasText: 'Amounts in CHF' }) }).locator('tr.sum a').last().click()
  await page.waitForURL(/cur=CHF/)
  assert.equal(await ids('currency=CHF'), st.amounts.find(a => a.currency === 'CHF').count)

  // --- colour ----------------------------------------------------------------------------------------------------
  step('Subtle is the default: no colour attribute effect, tiles untinted')
  await page.goto(`${DOCS}/stats`)
  await page.waitForSelector('[data-testid="tile-total"]')
  assert.equal(await page.evaluate(() => document.documentElement.dataset.colour), 'subtle')
  const plain = await page.getByTestId('tile-total').evaluate(e => getComputedStyle(e).backgroundColor)
  const panel = await page.evaluate(() => { const d = document.createElement('div'); d.style.background = 'var(--panel)'; document.body.append(d); const c = getComputedStyle(d).backgroundColor; d.remove(); return c })
  assert.equal(plain, panel)
  const iconsBefore = await page.evaluate(() => document.documentElement.dataset.icons)
  step('Settings › General › Colour "Colourful": applied at once, kept over a reload and in another tab')
  await page.goto(`${DOCS}/settings`)
  await page.getByTestId('colour-setting').selectOption('vivid')
  assert.equal(await page.evaluate(() => document.documentElement.dataset.colour), 'vivid')
  assert.equal(await page.evaluate(() => document.documentElement.dataset.icons), 'colour', 'automatic icons become the coloured ones')
  await page.reload()
  assert.equal(await page.evaluate(() => document.documentElement.dataset.colour), 'vivid')
  assert.equal(await page.getByTestId('colour-setting').inputValue(), 'vivid')
  const other = await ctx.newPage()
  await other.goto(`${DOCS}/stats`)
  assert.equal(await other.evaluate(() => document.documentElement.dataset.colour), 'vivid')
  await other.waitForSelector('[data-testid="tile-total"]')
  assert.notEqual(await other.getByTestId('tile-total').evaluate(e => getComputedStyle(e).backgroundColor), panel, 'the tile is tinted')
  await shot(other, 'stats-vivid', true)

  step('contrast spot check (text on tinted tiles, chips, facts) in Werkbank light, dark, Solarized and SolidCraft contrast')
  const contrast = async (p, sel) => p.evaluate(sel => {
    const parse = c => {
      const m = c.match(/rgba?\(([^)]+)\)/) ?? c.match(/color\(srgb ([^)]+)\)/)
      if (!m) return null
      const v = m[1].split(/[ ,/]+/).filter(Boolean).map(Number)
      const scale = c.startsWith('color(') ? 255 : 1
      return { r: v[0] * scale, g: v[1] * scale, b: v[2] * scale, a: v[3] ?? 1 }
    }
    const lum = ({ r, g, b }) => { const f = x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4 }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b) }
    const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0.5) return c } return { r: 255, g: 255, b: 255 } }
    return [...document.querySelectorAll(sel)].slice(0, 8).map(el => {
      const fg = parse(getComputedStyle(el).color), bg = bgOf(el)
      const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x)
      return { text: el.textContent.trim().slice(0, 20), ratio: (a + 0.05) / (b + 0.05) }
    })
  }, sel)
  for (const [scheme, look] of [['wbLight', 'standard'], ['wbDark', 'standard'], ['solLight', 'standard'], ['scDark', 'contrast']]) {
    await other.evaluate(([s, l]) => { window.WbThemes.setScheme(s); window.WbThemes.setLook(l) }, [scheme, look])
    for (const sel of ['.stat-tile .stat-label', '.stat-tile .stat-value', '.stat-tile .small', '.bar-label', '.chart .endval']) {
      for (const r of await contrast(other, sel)) assert.ok(r.ratio >= 4.5, `${scheme}/${look} ${sel} "${r.text}": ${r.ratio.toFixed(2)}`)
    }
  }
  await other.evaluate(() => { window.WbThemes.setScheme('auto'); window.WbThemes.setLook('standard') })
  await other.goto(`${DOCS}/documents?tag=${encodeURIComponent(house)}`)
  await other.waitForSelector('.tile')
  for (const r of await contrast(other, '.tile .chip.mini')) assert.ok(r.ratio >= 4.5, `tag chip "${r.text}": ${r.ratio.toFixed(2)}`)
  await other.goto(`${DOCS}/`)
  await other.waitForTimeout(800)
  for (const r of await contrast(other, '.fact.found:not(.applied) :is(.v, .ok, .fact-label), .fact.tocheck:not(.applied) :is(.v, .chk, .fact-label)')) assert.ok(r.ratio >= 4.5, `stack fact "${r.text}": ${r.ratio.toFixed(2)}`)
  await shot(other, 'stack-vivid')
  await other.close()

  step('back to Subtle: as before')
  await page.getByTestId('colour-setting').selectOption('subtle')
  assert.equal(await page.evaluate(() => document.documentElement.dataset.icons), iconsBefore)
  await page.goto(`${DOCS}/stats`)
  await page.waitForSelector('[data-testid="tile-total"]')
  assert.equal(await page.getByTestId('tile-total').evaluate(e => getComputedStyle(e).backgroundColor), panel)
  await ctx.close()

  // --- phone -----------------------------------------------------------------------------------------------------
  for (const [name, opts] of [['360', { viewport: { width: 360, height: 740 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['Pixel 7', devices['Pixel 7']]]) {
    step(`phone ${name}: Statistics under "More", no sideways scrolling (also with the tables)`)
    const phone = await browser.newContext({ ...opts, locale: 'en-GB' })
    const p = await phone.newPage()
    await p.request.post(`${DOCS}/api/v1/auth/login`, { data: { login: LOGIN, password: PASSWORD } })
    await p.goto(`${DOCS}/documents`)
    await p.locator('nav.bottom .more-btn').tap()
    await p.locator('.sheet a[href="/stats"]').tap()
    await p.waitForSelector('[data-testid="tile-total"]')
    await p.waitForTimeout(300)
    assert.ok(await noSideways(p), `no sideways scrolling at ${name}`)
    for (const el of await p.locator('.chart-card, .stat-tile').all()) {
      const box = await el.boundingBox()
      assert.ok(box.x >= 0 && box.x + box.width <= opts.viewport.width + 1, `inside the screen at ${name}`)
    }
    await shot(p, `stats-phone-${name.replace(' ', '')}`, true)
    while (await p.getByRole('button', { name: 'As table' }).count()) await p.getByRole('button', { name: 'As table' }).first().tap()
    assert.ok(await noSideways(p), `tables open: no sideways scrolling at ${name}`)
    // the icon in the round scan button takes the button's text colour in every scheme, icon style and colour setting
    for (const scheme of ['wbLight', 'wbDark', 'solLight', 'solDark', 'scLight', 'scDark']) for (const icons of ['auto', 'colour', 'solid']) for (const colour of ['subtle', 'vivid']) {
      await p.evaluate(([a, b, c]) => { localStorage.setItem('wb-theme', a); localStorage.setItem('wb-icons', b); localStorage.setItem('docs-colour', c) }, [scheme, icons, colour])
      await p.reload()
      const [btn, ico, filled] = await p.locator('.bottom a.scan').evaluate(e => {
        const i = e.querySelector('.wb-ico')
        return [getComputedStyle(e).color, getComputedStyle(i).color, [...i.querySelectorAll('[class^="t-"]')].some(x => getComputedStyle(x).fill !== 'none')]
      })
      assert.ok(ico === btn && !filled, `scan icon at ${name}, ${scheme}, ${icons}, ${colour}: ${ico} on a button with ${btn}`)
    }
    await phone.close()
  }
  console.log('stats e2e: ok')
} finally {
  await browser.close()
}
