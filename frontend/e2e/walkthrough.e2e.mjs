// What walking through Docs like a person found (owner 2026-12-28: „alles testen, Layout prüfen, keine Überlappungen“):
// one note at a time and not over the values, the tag list in view, the form beside or below the page, the open tab in view.
//
//   VITE_DEMO=1 npx vite build --outDir dist-demo
//   node e2e/walkthrough.e2e.mjs
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
const { chromium, devices } = createRequire(import.meta.url)('playwright')

const ROOT = new URL('../dist-demo/', import.meta.url).pathname
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json' }
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname))
  const file = p.startsWith(ROOT) && fs.existsSync(p) && fs.statSync(p).isFile() ? p : path.join(ROOT, 'index.html')
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream' })
  fs.createReadStream(file).pipe(res)
}).listen(0)
const BASE = `http://127.0.0.1:${server.address().port}/`
const browser = await chromium.launch()
const errors = []

const open = async (hash, opts) => {
  const page = await (await browser.newContext({ locale: 'de-DE', ...opts })).newPage()
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(BASE)
  await page.evaluate(() => localStorage.setItem('docs.lang', 'de'))
  await page.goto(`${BASE}#${hash}`)
  await page.reload()
  return page
}
const box = async l => { const b = await l.boundingBox(); assert.ok(b, 'is on the page'); return b }
const apart = (a, b) => a.x + a.width <= b.x + 1 || b.x + b.width <= a.x + 1 || a.y + a.height <= b.y + 1 || b.y + b.height <= a.y + 1

{ // the stack at 1280: three buttons in one row, two decisions = one note, beside the values
  const page = await open('/', { viewport: { width: 1280, height: 800 } })
  const later = page.locator('.act-later')
  await page.locator('.stack-card.wide .fact').first().waitFor()
  const row = await Promise.all(['.act-file', '.act-later', '.act-trash'].map(c => box(page.locator(c))))
  assert.ok(row.every(b => Math.abs(b.y - row[0].y) < 2), 'the three buttons stand in one row')
  const tag = page.locator('.stack-main .tag-input input')
  await tag.click()
  const list = await box(page.locator('.stack-main .options')), main = await box(page.locator('.stack-main'))
  assert.ok(list.y + list.height <= main.y + main.height + 1, 'the tag list is not cut off')
  await tag.press('Escape')
  await later.click(); await page.waitForTimeout(450)
  assert.equal(await page.locator('.toast:visible').count(), 0, 'Later says nothing')
  for (let i = 0; i < 2; i++) { await page.locator('.act-trash').click(); await page.waitForTimeout(450) }
  assert.equal(await page.locator('.toast:visible').count(), 1, 'only the newest note')
  assert.ok(apart(await box(page.locator('.toast:visible')), await box(page.locator('.stack-body'))), 'the note leaves the values free')
}
for (const [w, h] of [[820, 1100], [1024, 768], [1280, 800]]) { // page and form never on each other
  const page = await open('/documents?q=Rechnung', { viewport: { width: w, height: h } })
  await page.locator('a.tile').first().click()
  await page.getByLabel('Titel', { exact: true }).waitFor()
  const [view, side] = [page.locator('.doc > *').nth(0), page.locator('.doc > *').nth(1)]
  assert.ok(apart(await box(view), await box(side)), `page and form apart at ${w}`)
  assert.ok(apart(await box(page.locator('.doc .viewer').first()), await box(page.getByLabel('Titel', { exact: true }))), `the title is free at ${w}`)
}
{ // the phone's row of settings tabs shows the open one
  const page = await open('/settings/reminders', { ...devices['iPhone 13'] })
  const tab = await box(page.locator('.settings-tab.active'))
  assert.ok(tab.x >= 0 && tab.x + tab.width <= page.viewportSize().width, 'the open tab is in view')
}
{ // typing on right after taking a suggestion, on a slow machine (frames 400 ms late): every letter in its place
  const page = await open('/', { viewport: { width: 1280, height: 800 } })
  await page.evaluate(() => { const raf = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => setTimeout(() => raf(f), 400) })
  const field = page.getByRole('combobox', { name: 'Dokumente durchsuchen' })
  await field.fill('korr')
  await page.locator('.search-suggest [role=option]').first().waitFor()
  await field.press('ArrowDown'); await field.press('Enter')
  const taken = await field.inputValue()
  await field.pressSequentially('stadtwerke', { delay: 80 })
  assert.equal(await field.inputValue(), `${taken}stadtwerke`)
}
assert.deepEqual(errors, [])
console.log('ok')
await browser.close(); server.close()
