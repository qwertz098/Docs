// Photos of paper (owner 2026-12-28: folded sheets, shadows, corners to check when Docs is not sure): a sheet folded crosswise
// is cut out and pulled flat by itself; where the edge is not clear the page asks for a look at its corners, and stops asking
// once they were seen. The two pictures are made up (computed, no real document). Runs on the demo build.
//
//   VITE_DEMO=1 npx vite build --outDir dist-demo
//   node e2e/photo.e2e.mjs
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

const SHOTS = process.env.SHOTS
const FIX = new URL('./fixtures/', import.meta.url).pathname
for (const [name, opts] of [['phone', devices['iPhone 13']], ['desktop', { viewport: { width: 1280, height: 800 } }]]) {
  const page = await (await browser.newContext({ locale: 'de-DE', ...opts })).newPage()
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(BASE)
  await page.evaluate(() => localStorage.setItem('docs.lang', 'de'))
  await page.goto(`${BASE}#/scan`)
  await page.reload()
  const pick = page.locator('main .scan-actions input[type=file]').nth(1), pages = page.locator('ol.pages li'), ask = page.locator('.check-corners'), dlg = page.locator('.scan-dlg')
  await pick.setInputFiles(`${FIX}photo-folded.jpg`)
  await pages.first().waitFor()
  assert.equal(await ask.count(), 0, `${name}: a clear sheet does not ask`)
  // the page is A4 and white where the table was: cut out, shadows gone
  const seen = await pages.first().locator('img').evaluate(async img => {
    await img.decode()
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight
    const x = c.getContext('2d'); x.drawImage(img, 0, 0)
    const at = (u, v) => { const d = x.getImageData(Math.round(u * c.width) - 6, Math.round(v * c.height) - 6, 12, 12).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i]; return s / 144 }
    return { ratio: c.width / c.height, spots: [at(0.93, 0.05), at(0.93, 0.5), at(0.93, 0.93), at(0.03, 0.3), at(0.03, 0.8)] }
  })
  assert.ok(Math.abs(seen.ratio - 210 / 297) < 0.02, `${name}: ratio ${seen.ratio}`)
  assert.ok(seen.spots.every(v => v > 215), `${name}: paper is white everywhere: ${seen.spots.map(Math.round)}`)
  // several pages in one go: two unclear ones among four; the run leads from one to the next and back to the overview
  await pick.setInputFiles(['unclear', 'folded', 'unclear'].map(n => `${FIX}photo-${n}.jpg`))
  await pages.nth(3).waitFor()
  assert.equal(await ask.count(), 2, `${name}: the two unclear ones ask`)
  const place = page.getByTestId('corner-place'), handles = page.locator('.cap-stage .handle')
  await page.locator('.corner-hint button').click()
  await handles.nth(3).waitFor()
  assert.equal(await place.textContent(), '2 von 4')
  const bar = page.viewportSize().height
  for (const l of [handles.nth(0), handles.nth(2), handles.nth(3), page.locator('.scan-bar .btn.primary')]) { const b = await l.boundingBox(); assert.ok(b.y > 20 && b.y + b.height <= bar, `${name}: corners and button on one screen`) }
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/photo-${name}-corners.png` })
  const photo = await page.locator('.cap-stage').boundingBox(), view = page.viewportSize()
  assert.ok(photo.width > view.width * 0.98 || photo.height > view.height * 0.98, `${name}: the photo has the whole screen: ${Math.round(photo.width)} × ${Math.round(photo.height)}`)
  const h = await handles.nth(0).boundingBox(), stage = await page.locator('.cap-stage').boundingBox()
  await page.mouse.move(Math.max(2, h.x + h.width / 2), h.y + h.height / 2)
  await page.mouse.down()
  await page.mouse.move(stage.x + stage.width * 0.33, stage.y + stage.height * 0.13, { steps: 5 })
  await page.mouse.up()
  // a point pulled out of a side makes the frame bend there; a double click takes it away again
  const knots = page.locator('.cap-stage .knot:not(.more)'), had = await knots.count(), line = () => page.locator('.cap-stage polygon').getAttribute('points'), lineBefore = await line()
  const mid = await page.locator('.cap-stage .knot.more').first().boundingBox()
  await page.mouse.move(mid.x + mid.width / 2, mid.y + mid.height / 2); await page.mouse.down(); await page.mouse.move(mid.x + mid.width / 2 + 14, mid.y + mid.height / 2 + 14, { steps: 4 }); await page.mouse.up()
  assert.equal(await knots.count(), had + 1, `${name}: a new point on the side`)
  assert.notEqual(await line(), lineBefore)
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/photo-${name}-knots.png` })
  await knots.first().focus(); await page.keyboard.press('ArrowDown')
  await page.getByRole('button', { name: 'Entzerren, weiter (noch 1)' }).click()
  await page.getByText('4 von 4', { exact: true }).waitFor()
  await page.getByRole('button', { name: 'Vorige Seite' }).click()  // back and forth keeps what was set
  await page.getByText('3 von 4', { exact: true }).waitFor()
  await page.getByRole('button', { name: 'Nächste Seite' }).click()
  await page.getByText('4 von 4', { exact: true }).waitFor()
  await page.getByRole('button', { name: 'Entzerren', exact: true }).click()
  await pages.nth(3).waitFor()
  assert.equal(await ask.count(), 0, `${name}: nothing asks any more`)
  await page.getByRole('button', { name: /^Nach hinten \(Seite 1\)/ }).click()
  await page.getByRole('button', { name: /^Ecken anpassen \(Seite 2\)/ }).first().click()  // a tap on the picture opens it too
  await dlg.getByRole('button', { name: /Drehen/ }).click()
  await page.getByRole('button', { name: 'Entzerren', exact: true }).click()
  await page.locator('ol.pages li').nth(1).locator('img').evaluate(async img => { for (let i = 0; i < 50 && !(img.naturalWidth > img.naturalHeight); i++) await new Promise(r => setTimeout(r, 100)); if (!(img.naturalWidth > img.naturalHeight)) throw new Error('not turned') })
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/photo-${name}-pages.png`, fullPage: true })
  // a corner outside the photo is no obstacle, a blurred photo neither: both are taken, and a new photo is asked for
  for (let i = await pages.count(); i; i--) { await pages.first().getByRole('button', { name: /^Entfernen/ }).click(); await page.waitForFunction(n => document.querySelectorAll('ol.pages li').length === n, i - 1) }
  await pick.setInputFiles(['folded', 'cut', 'blurred'].map(n => `${FIX}photo-${n}.jpg`))
  await pages.nth(2).waitFor()
  const note = page.locator('.pages .retake')
  assert.equal(await pages.nth(0).locator('.retake').count(), 0, `${name}: nothing to say about a good photo`)
  assert.match(await pages.nth(1).locator('.retake').innerText(), /abgeschnitten/)
  assert.match(await pages.nth(2).locator('.retake').innerText(), /unscharf/)
  assert.equal(await pages.nth(1).locator('.check-corners').count(), 0, `${name}: a missing corner does not ask for a look at the corners`)
  // one paper white on all pages, though the second was taken under a warm lamp
  const paper = li => li.locator('img').evaluate(async img => {
    await img.decode()
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight
    const x = c.getContext('2d'); x.drawImage(img, 0, 0)
    const d = x.getImageData(c.width * 0.2, c.height * 0.2, c.width * 0.6, c.height * 0.6).data
    return [0, 1, 2].map(k => { const v = []; for (let i = k; i < d.length; i += 4) v.push(d[i]); return v.sort((a, b) => a - b)[v.length >> 1] })
  })
  await page.getByRole('button', { name: 'Farbe', exact: true }).click()
  await page.waitForFunction(() => !document.querySelector('.page-head [role=status]'))
  const [one, two] = [await paper(pages.nth(0)), await paper(pages.nth(1))]
  assert.ok(Math.max(...one.map((v, i) => Math.abs(v - two[i])), Math.max(...two) - Math.min(...two)) <= 5, `${name}: one white: ${one} / ${two}`)
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/photo-${name}-retake.png`, fullPage: true })
  await pages.nth(1).locator('.page-open').click()  // the corner outside is in reach
  const far = await handles.nth(3).boundingBox(), room = await page.locator('.cap-stage').boundingBox()
  assert.ok(far.x + far.width / 2 > room.x && far.y + far.height / 2 < room.y + room.height, `${name}: the corner outside the photo can be moved`)
  if (SHOTS) await page.screenshot({ path: `${SHOTS}/photo-${name}-outside.png` })
  await dlg.getByRole('button', { name: 'Zurück', exact: true }).click()
  await pages.nth(1).locator('.retake input[type=file]').setInputFiles(`${FIX}photo-folded.jpg`)
  await page.waitForFunction(() => document.querySelectorAll('.pages .retake').length === 1)
  assert.equal(await pages.count(), 3, `${name}: the new photo takes the place of the page`)
  assert.equal(await note.count(), 1)
}
assert.deepEqual(errors, [])
console.log('photo e2e: ok')
await browser.close(); server.close()
