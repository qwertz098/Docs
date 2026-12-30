// Paging through results from a document (owner 2026-12-16: „suchergebnisse auf telefon: durch-swipen?“): "‹ 2 of N ›",
// arrow keys on the desktop, a swipe on the phone, a changed form asks first, Back returns to the list at the document.
//
//   VITE_DEMO=1 npx vite build
//   node e2e/browse.e2e.mjs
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

const open = async opts => {
  const ctx = await browser.newContext({ locale: 'en-US', ...opts })
  const page = await ctx.newPage()
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(BASE)
  await page.evaluate(() => localStorage.setItem('docs.lang', 'en'))
  return page
}
/** The place shown, once the page has caught up with the address (the hash changes first). */
const placed = (page, text) => page.waitForFunction(x => document.querySelector('[data-testid=browse-place]')?.textContent === x, text)
const docOf = page => page.evaluate(() => location.hash.match(/documents\/([^?]+)/)?.[1])

// --- desktop: arrow keys, buttons, unsaved form, back to the list
{
  const page = await open({ viewport: { width: 1280, height: 800 } })
  await page.goto(`${BASE}#/documents?q=Rechnung`)
  const tiles = page.locator('a.tile')
  await tiles.nth(2).waitFor()
  const n = await tiles.count()
  assert.ok(n >= 4, `search shows ${n} results`)
  const ids = await tiles.evaluateAll(xs => xs.map(x => x.getAttribute('data-doc')))
  await tiles.nth(1).click()
  await page.getByTestId('browse-bar').waitFor()
  await placed(page, `2 of ${n}`)
  assert.match(await page.evaluate(() => location.hash), /\?q=Rechnung/)
  await page.keyboard.press('ArrowRight')
  await page.waitForFunction(id => location.hash.includes(id), ids[2])
  await placed(page, `3 of ${n}`)
  await page.getByRole('button', { name: 'Previous result' }).click()
  await page.waitForFunction(id => location.hash.includes(id), ids[1])
  await page.getByRole('button', { name: 'Previous result' }).click()
  await page.waitForFunction(id => location.hash.includes(id), ids[0])
  await page.getByTestId('browse-place').filter({ hasText: `1 of ${n}` }).waitFor()
  assert.ok(await page.getByRole('button', { name: 'Previous result' }).isDisabled(), 'no step before the first')
  // typing in a field: the arrow keys stay in the field
  const title = page.getByLabel('Title', { exact: true })
  await title.click()
  await title.press('End')
  await title.press('ArrowLeft')
  assert.equal(await docOf(page), ids[0])
  // a changed form asks; "stay" keeps the document and the change
  await title.fill('Changed title')
  await page.locator('h1').click()
  await page.keyboard.press('ArrowRight')
  const ask = page.locator('dialog[open]')
  await ask.waitFor()
  await ask.getByRole('button', { name: /Cancel|Stay/ }).first().click()
  assert.equal(await docOf(page), ids[0])
  assert.equal(await title.inputValue(), 'Changed title')
  await page.getByRole('button', { name: 'Next result' }).click()
  await ask.waitFor()
  await ask.getByRole('button', { name: 'Leave' }).click()
  await page.waitForFunction(id => location.hash.includes(id), ids[1])
  // Back: the list (the steps replaced the history entry), scrolled to the document last looked at
  await page.goBack()
  await page.locator(`a.tile[data-doc="${ids[1]}"]`).waitFor()
  assert.match(await page.evaluate(() => location.hash), /#\/documents\?q=Rechnung$/)
  // opened without a list (direct address): no bar
  await page.evaluate(() => sessionStorage.clear())
  await page.goto(`${BASE}#/documents/${ids[0]}`)
  await page.locator('h1').waitFor()
  await page.waitForTimeout(300)
  assert.equal(await page.getByTestId('browse-bar').count(), 0)
  await page.context().close()
}

// --- phone: a swipe turns, a short or steep one and one from the screen edge do not
{
  const page = await open({ ...devices['iPhone 13'] })
  await page.goto(`${BASE}#/documents?all=1`)
  const tiles = page.locator('a.tile')
  await tiles.nth(3).waitFor()
  const ids = await tiles.evaluateAll(xs => xs.map(x => x.getAttribute('data-doc')))
  await tiles.nth(1).click()
  await page.getByTestId('browse-bar').waitFor()
  const swipe = async (x0, x1, dy = 0) => { await page.locator('.page-head h1').waitFor(); await page.getByTestId('browse-bar').waitFor(); return page.evaluate(([x0, x1, dy]) => {
    const el = document.querySelector('.page-head h1')
    const touch = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y })
    const y0 = el.getBoundingClientRect().top + 10
    el.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [touch(x0, y0)], changedTouches: [touch(x0, y0)] }))
    for (let i = 1; i <= 5; i++) {
      const x = x0 + (x1 - x0) * i / 5, y = y0 + dy * i / 5
      el.dispatchEvent(new TouchEvent('touchmove', { bubbles: true, touches: [touch(x, y)], changedTouches: [touch(x, y)] }))
    }
    el.dispatchEvent(new TouchEvent('touchend', { bubbles: true, touches: [], changedTouches: [touch(x1, y0 + dy)] }))
  }, [x0, x1, dy]) }
  await swipe(300, 120)
  await page.waitForFunction(id => location.hash.includes(id), ids[2])
  await placed(page, `3 of ${await page.evaluate(() => JSON.parse(sessionStorage.getItem('docs.browse')).total)}`)
  await swipe(100, 300)
  await page.waitForFunction(id => location.hash.includes(id), ids[1])
  await page.getByTestId('browse-place').filter({ hasText: /^2 of/ }).waitFor()
  await swipe(300, 260)          // too short
  await swipe(300, 150, 200)     // more down than across: scrolling
  await swipe(8, 250)            // from the edge: the system's back gesture
  await page.waitForTimeout(400)
  assert.equal(await docOf(page), ids[1])
  // the bar's buttons are large enough to hit
  const box = await page.getByRole('button', { name: 'Next result' }).boundingBox()
  assert.ok(box.height >= 40 && box.width >= 40, `next button ${box.width}x${box.height}`)
  await page.screenshot({ path: process.env.SHOT ?? '/dev/null' }).catch(() => undefined)
  await page.context().close()
}

await browser.close()
server.close()
assert.deepEqual(errors, [])
console.log('browse e2e: ok')
