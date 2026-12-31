// The web app on a phone, driven by touch (Playwright Chromium with phone descriptors, hasTouch and isMobile; taps with
// the touchscreen, swipes and holds as raw touch events over CDP):
// - the Stack is a fixed screen at 360×640, 412×839 (Pixel 7), 412×915, Pixel 7 landscape and as installed app (safe
//   areas): nothing scrolls, nothing overflows, no inner scroll areas; the three buttons are whole, not covered (scan
//   button, messages) and at least 44 px; no animation or transition on the card; the tags and suggested tags in one
//   row of chips as many as fit, the values line not in a monospace font; a compact card in a 1024×768 window shows the
//   tags inline in up to two rows (the rest behind "+N") and several values;
// - swipes on the card (slow, fast, vertical from the card, small finger jitter, a long press) move nothing and decide
//   nothing; File, Later and Trash work by tap end to end (the server has it, the next document is there, Undo in the
//   message puts it back);
// - under a 4× slower CPU and slow 4G the next document is shown within NEXT_MS after the tap (default 300; the target
//   is 100) without long tasks over 50 ms;
// - tags on the Stack and on the document page: the name does nothing, × (44 px) removes with Undo, "+ Tag" and the
//   field add; chips never overlap each other or buttons, long names stay on one line;
// - the document list (tick boxes visible and 44 px without a mouse), Tasks and the bottom bar: no sideways scrolling,
//   targets of 44 px, the scan button covers no content; leaving the Stack gives the page its scrolling back;
// - no animation anywhere longer than 150 ms or on anything but opacity/transform.
// Files whatever waits on the stack first (run it against a test instance). Same setup as share.e2e.mjs (Docs and the
// intake port on the built app).
//   Run: NODE_PATH=$(npm root -g) node e2e/phone.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder; NEXT_MS)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const NEXT_MS = Number(process.env.NEXT_MS ?? 300)
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }

// --- test documents: one-page PDFs with an invoice's text (Docs reads the text layer, no OCR needed) -----------------
function pdf(lines) {
  const content = 'BT /F1 12 Tf 72 720 Td 16 TL ' + lines.map(l => `(${l}) Tj T*`).join(' ') + ' ET'
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  let out = '%PDF-1.4\n'
  const offs = objs.map((o, i) => { const at = out.length; out += `${i + 1} 0 obj\n${o}\nendobj\n`; return at })
  const xref = out.length
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')}`
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return Buffer.from(out, 'latin1')
}
const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const doc = async id => (await api.get(`/api/v1/documents/${id}`)).json()
const tagsOf = async id => (await doc(id)).tags.map(x => x.name)
const inbox = async () => (await (await api.get('/api/v1/documents?status=inbox&limit=500')).json()).items
let n = 0
async function upload(tags = []) {
  const i = n++
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name: `Phone ${run} ${String(i).padStart(2, '0')} Stadtwerke Musterstadt invoice December.pdf`, mimeType: 'application/pdf',
    buffer: pdf(['Stadtwerke Musterstadt', `Rechnung Nr. RE-${run}-${i}`, 'Rechnungsdatum 01.12.2026', 'Betrag 486,20 EUR', 'faellig bis 20.12.2026', 'IBAN DE89370400440532013000']) } } })
  assert.equal(r.status(), 200, await r.text())
  const d = (await r.json()).added[0]
  if (tags.length) await api.post(`/api/v1/documents/${d.id}/tags`, { data: { add: tags } })
  return d
}
const LONG = `Lindenstraße 12 ground floor left flat ${run}`
const TAGS = [`power-${run}`, LONG, 'tax 2026', 'service charges', 'important', 'insurance']
async function freshStack(count) {
  for (const d of await inbox()) await api.post(`/api/v1/documents/${d.id}/file`)  // a known stack: only this run's documents
  const out = []
  for (let i = 0; i < count; i++) out.push(await upload(i === 0 ? TAGS : [`power-${run}`]))
  return out
}

const browser = await chromium.launch()
async function signedIn(device, extra = {}) {
  const ctx = await browser.newContext({ ...device, hasTouch: true, locale: 'en-US', ...extra })
  const page = await ctx.newPage()
  page.on('pageerror', e => { throw e })
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await (extra.hasTouch === false ? page.locator('button.primary').click() : page.locator('button.primary').tap())
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page, cdp: await ctx.newCDPSession(page) }
}
/** Raw touch input: a finger moving from one point to another in `steps`, with optional jitter; a hold. */
function finger(page, cdp) {
  const ev = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y]) => ({ x, y, id: 1, radiusX: 6, radiusY: 6, force: 1 })) })
  return {
    async swipe(x0, y0, x1, y1, ms = 300, steps = 12, jitter = 0) {
      await ev('touchStart', [[x0, y0]])
      for (let i = 1; i <= steps; i++) {
        const j = () => (jitter ? (Math.random() - 0.5) * 2 * jitter : 0)
        await ev('touchMove', [[x0 + (x1 - x0) * i / steps + j(), y0 + (y1 - y0) * i / steps + j()]])
        await page.waitForTimeout(ms / steps)
      }
      await ev('touchEnd', [])
    },
    async hold(x, y, ms = 800) { await ev('touchStart', [[x, y]]); await page.waitForTimeout(ms); await ev('touchEnd', []) },
  }
}
const box = async loc => { const b = await loc.boundingBox(); assert.ok(b, 'element is shown'); return b }
const overlap = (a, b) => a.x < b.x + b.width - 0.5 && b.x < a.x + a.width - 0.5 && a.y < b.y + b.height - 0.5 && b.y < a.y + a.height - 0.5
const big = (b, what) => assert.ok(b.width >= 44 - 0.5 && b.height >= 44 - 0.5, `${what}: ${Math.round(b.width)}×${Math.round(b.height)} is under 44 px`)
/** Nothing scrolls sideways: neither the document nor the page area (a wide chip widened the document's column). */
const noSideways = page => page.evaluate(() => { const m = document.querySelector('.main'); return document.documentElement.scrollWidth <= innerWidth + 1 && m.scrollWidth <= m.clientWidth + 1 && m.scrollLeft === 0 })
/** The Stack's screen: nothing scrolls, no inner area overflows (within the page and the document itself). */
const fixedScreen = page => page.evaluate(() => {
  const se = document.scrollingElement
  const overflowing = [...document.querySelectorAll('.main, .main *')].filter(e => {
    const s = getComputedStyle(e)
    return /(auto|scroll)/.test(s.overflowX + s.overflowY) && (e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1)
  }).map(e => e.className)
  const main = document.querySelector('.main')
  return { fits: se.scrollHeight <= innerHeight + 0.5 && se.scrollWidth <= innerWidth + 0.5, overflowing, scrollY, mainTop: main.scrollTop, mainScrolls: main.scrollHeight > main.clientHeight + 1 && getComputedStyle(main).overflowY !== 'hidden' }
})
const cardState = page => page.evaluate(() => {
  const c = document.querySelector('.stack-card'), r = c.getBoundingClientRect(), s = getComputedStyle(c)
  return { title: c.querySelector('h2').textContent, rect: [r.x, r.y, r.width, r.height].map(Math.round).join(), transform: s.transform, scrollY, main: document.querySelector('.main').scrollTop }
})
/** Every running or possible animation on the page: transitions longer than 150 ms or on layout properties, keyframes. */
const motion = page => page.evaluate(() => {
  const bad = []
  for (const e of document.querySelectorAll('body *')) {
    const s = getComputedStyle(e)
    const durs = s.transitionDuration.split(',').map(x => parseFloat(x) * (x.trim().endsWith('ms') ? 1 : 1000))
    const props = s.transitionProperty.split(',').map(x => x.trim())
    durs.forEach((d, i) => { const p = props[i] ?? props[0]; if (d > 0 && (d > 150 || !['opacity', 'transform'].includes(p))) bad.push(`${e.className}: ${p} ${d}ms`) })
    if (s.animationName !== 'none') bad.push(`${e.className}: animation ${s.animationName}`)
  }
  return [...new Set(bad)]
})

const SIZES = {
  small: { ...devices['Pixel 7'], viewport: { width: 360, height: 640 }, screen: { width: 360, height: 640 }, deviceScaleFactor: 3 },
  pixel7: devices['Pixel 7'],
  large: { ...devices['Pixel 7'], viewport: { width: 412, height: 915 }, screen: { width: 412, height: 915 }, deviceScaleFactor: 3.5 },
  landscape: devices['Pixel 7 landscape'],
  installed: { ...devices['Pixel 7'], viewport: { width: 412, height: 891 }, screen: { width: 412, height: 915 } },  // no browser bar, safe areas
}

// --- the Stack as a fixed screen at every size, swipes move nothing ------------------------------------------------
let docs = await freshStack(4)
for (const [name, device] of Object.entries(SIZES)) {
  const { ctx, page, cdp } = await signedIn(device)
  if (name === 'installed') await cdp.send('Emulation.setSafeAreaInsetsOverride', { insets: { top: 24, bottom: 20, left: 0, right: 0 } })
  await page.goto(`${DOCS}/`)
  await page.waitForSelector('.stack-card h2')
  await page.waitForTimeout(400)
  await shot(page, `stack-${name}`)
  const fs = await fixedScreen(page)
  assert.ok(fs.fits, `${name}: the page is taller or wider than the screen`)
  assert.deepEqual(fs.overflowing, [], `${name}: inner scroll areas`)
  assert.ok(!fs.mainScrolls, `${name}: the page area scrolls`)
  assert.ok(await page.evaluate(() => document.documentElement.classList.contains('fixed-screen') && getComputedStyle(document.body).overscrollBehaviorY === 'none'))
  // the three buttons: whole, inside the screen, 44 px, not covered by the scan button, the bar or anything else
  const vp = page.viewportSize()
  const nav = page.locator('nav.bottom')
  const navTop = await nav.isVisible() ? (await box(nav)).y : vp.height
  const scan = await page.locator('nav.bottom a.scan').isVisible() ? await box(page.locator('nav.bottom a.scan')) : null
  for (const sel of ['.act-file', '.act-later', '.act-trash']) {
    const b = await box(page.locator(sel))
    big(b, `${name} ${sel}`)
    assert.ok(b.y >= 0 && b.y + b.height <= navTop + 0.5 && b.x >= 0 && b.x + b.width <= vp.width, `${name}: ${sel} is cut off`)
    if (scan) assert.ok(!overlap(b, scan), `${name}: the scan button covers ${sel}`)
    assert.ok(await page.evaluate(([x, y, s]) => !!document.elementFromPoint(x, y)?.closest(s), [b.x + b.width / 2, b.y + b.height / 2, sel]), `${name}: ${sel} is covered`)
  }
  // chips, the values line and the title never meet the buttons; the chips not each other
  const chips = await page.locator('.stack-tags .chip').all()
  const parts = [...await Promise.all(chips.map(box)), await box(page.locator('.stack-sum')), await box(page.locator('.stack-card h2'))]
  for (const sel of ['.act-file', '.act-later', '.act-trash']) for (const p of parts) assert.ok(!overlap(p, await box(page.locator(sel))), `${name}: ${sel} overlaps the card's details`)
  for (let i = 0; i < chips.length; i++) for (let j = i + 1; j < chips.length; j++) assert.ok(!overlap(parts[i], parts[j]), `${name}: tag chips overlap`)
  for (const c of await page.locator('.stack-tags .chip .x, .stack-tags .chip.add, .stack-tags .chip.more, .stack-tags .chip.ghost').all()) big(await box(c), `${name} tag control`)
  // a phone: one row of chips, as many as fit (the rest behind "+N"), and the values line in the normal font
  const tops = new Set(await Promise.all(chips.map(async c => Math.round((await box(c)).y))))
  assert.equal(tops.size, 1, `${name}: the chips take more than one row`)
  assert.ok(chips.length >= 3, `${name}: only ${chips.length} chips on the card`)
  assert.ok(!/mono/i.test(await page.locator('.stack-sum .vals').first().evaluate(e => getComputedStyle(e).fontFamily)), `${name}: the values in a monospace font`)
  big(await box(page.locator('.stack-sum')), `${name} values line`)
  assert.ok(await noSideways(page), `${name}: sideways scrolling`)
  assert.deepEqual(await motion(page), [], `${name}: animations`)
  // swipes and holds on the card: nothing moves, nothing is decided
  const before = await cardState(page)
  const T = finger(page, cdp)
  const c = await box(page.locator('.stack-card .preview'))
  const cx = c.x + c.width / 2, cy = c.y + c.height / 2
  await T.swipe(cx, cy + 60, cx + 15, cy - 80, 500, 15, 3)              // vertical from the card, slow, jitter
  await T.swipe(cx, cy - 60, cx - 5, cy + 90, 90, 3)                    // vertical, fast
  await T.swipe(cx - 100, cy, cx + 140, cy + 12, 1100, 25, 2)           // dragged slowly: no swipe
  const s = await box(page.locator('.stack-sum'))
  await T.swipe(s.x + s.width / 2, s.y + 10, s.x + s.width / 2 + 3, s.y - 120, 300, 10, 2)  // up from the details
  await T.hold(cx, cy, 800)
  await page.waitForTimeout(300)
  if (await page.locator('.viewer-bg').count()) await page.keyboard.press('Escape')   // a hold may count as a tap
  const after = await cardState(page)
  assert.deepEqual(after, before, `${name}: a swipe moved or decided something`)
  const fs2 = await fixedScreen(page)
  assert.ok(fs2.scrollY === 0 && fs2.mainTop === 0, `${name}: the page moved`)
  assert.equal((await inbox()).length, 4, `${name}: a swipe decided something`)
  // sideways: leafs through the stack, goes round (right from the first: the last one scanned) and decides nothing
  const names = async () => [(await cardState(page)).title, (await page.locator('.stack-page .page-head').textContent()).match(/\d of \d/)[0]]
  const leaf = async dir => { await T.swipe(cx - 80 * dir, cy, cx + 80 * dir, cy + 4, 120, 6); await page.waitForTimeout(350); return names() }
  const start = await names()
  assert.equal(start[1], '1 of 4')
  const last = await leaf(1)
  assert.equal(last[1], '4 of 4', `${name}: right from the first is the newest one`)
  assert.deepEqual(await leaf(-1), start, `${name}: and back`)
  assert.equal((await leaf(-1))[1], '2 of 4', `${name}: left is the next one`)
  assert.deepEqual(await leaf(1), start)
  assert.equal((await cardState(page)).rect, before.rect, `${name}: the card stays where it is`)
  assert.equal(await page.locator('.viewer-bg').count(), 0, `${name}: a swipe is no tap on the page`)
  assert.equal((await inbox()).length, 4, `${name}: leafing decided something`)
  // the button at the top right of the page: full width, its picture scrolls while the screen stays put, and back
  const fit = page.locator('.stack-fit'), sheet = page.locator('.stack-shot img.page'), frame = page.locator('.stack-shot')
  if (await fit.count()) {
    big(await box(fit), `${name} full width button`)
    const whole = await box(sheet)
    await fit.click()
    await page.waitForFunction(() => { const i = document.querySelector('.stack-shot.full img.page:not(.loading)'), s = document.querySelector('.stack-shot'); return i && i.getBoundingClientRect().width > s.clientWidth - 2 })
    const wideSheet = await box(sheet), room = await box(frame)
    assert.ok(wideSheet.width >= whole.width, `${name}: not wider`)
    assert.ok(Math.abs(wideSheet.y - room.y) < 3, `${name}: the page starts at its top (${wideSheet.y} / ${room.y})`)
    assert.ok(await frame.evaluate((e, h) => e.scrollHeight > h - 3, wideSheet.height), `${name}: the page can be moved to its end`)
    if (wideSheet.height > room.height + 20) {
      await T.swipe(cx, cy + 50, cx, cy - 60, 200, 10)
      await page.waitForFunction(() => document.querySelector('.stack-shot').scrollTop > 10)
    }
    const fs3 = await fixedScreen(page)
    assert.ok(fs3.scrollY === 0 && fs3.mainTop === 0, `${name}: the page moved at full width`)
    assert.equal((await inbox()).length, 4)
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/stack-full-${name}.png` })
    await fit.click()
    await page.waitForFunction(() => !document.querySelector('.stack-shot.full'))
    assert.ok(Math.abs((await box(sheet)).width - whole.width) < 2, `${name}: back to the whole page`)
  }
  step(`${name}: fixed screen, buttons whole and ≥44 px, nothing overlaps, swipes move and decide nothing`)
  await ctx.close()
}

// --- a compact card in a desktop window: the tags and suggestions inline, up to two rows, values in a line -------------
{
  const { ctx, page } = await signedIn({ viewport: { width: 1024, height: 768 }, deviceScaleFactor: 1 }, { hasTouch: false })
  await page.waitForSelector('.stack-card.narrow h2')
  await page.waitForTimeout(400)
  await shot(page, 'stack-compact-1024')
  const id = (await page.locator('.stack-card h2 a').getAttribute('href')).split('/').pop()
  const d = await (await api.get(`/api/v1/documents/${id}`)).json()
  const sugs = (d.suggestions?.tags ?? []).filter(s => !d.tags.some(x => x.name.toLowerCase() === s.name.toLowerCase())).length
  const row = page.locator('.stack-tags')
  const shown = await row.locator('.chip.editable, .chip.ghost').count()
  const more = await row.locator('.chip.more').count() ? Number((await row.locator('.chip.more').innerText()).replace('+', '')) : 0
  assert.equal(shown + more, d.tags.length + sugs, 'every tag and suggestion is on the card or behind "+N"')
  assert.ok(shown >= 4, `a wide compact card shows only ${shown} chips`)
  const tops = new Set(await Promise.all((await row.locator('.chip').all()).map(async c => Math.round((await box(c)).y))))
  assert.ok(tops.size <= 2, `the chips take ${tops.size} rows`)
  assert.ok((await page.locator('.stack-sum .vals').first().locator('span').count()) >= 3, 'the values line shows several values')
  const fs = await fixedScreen(page)
  assert.ok(fs.fits && !fs.mainScrolls, 'the compact card fits the window')
  step(`compact card at 1024×768: ${shown} chips inline${more ? ` (+${more})` : ''} in ${tops.size} row(s), several values in the line, no scrolling`)
  await ctx.close()
}

// --- File, Later, Trash by tap end to end, Undo from the message ------------------------------------------------------
{
  const { ctx, page } = await signedIn(devices['Pixel 7'])
  await page.waitForSelector('.stack-card h2')
  const title = () => page.locator('.stack-card h2').textContent()
  const idOf = async () => (await page.locator('.stack-card h2 a').getAttribute('href')).split('/').pop()
  let id = await idOf()
  const places = async () => JSON.stringify(await Promise.all(['.act-file', '.act-later', '.act-trash'].map(s => box(page.locator(s)))))
  const placed = await places()
  await page.locator('.act-file').tap()
  await page.waitForFunction(old => document.querySelector('.stack-card h2 a')?.getAttribute('href') !== old, `/documents/${id}`)
  await page.locator('.toast', { hasText: 'Filed' }).waitFor()
  assert.equal(await places(), placed, 'the buttons moved when the document changed')
  await shot(page, 'stack-filed')
  await page.waitForTimeout(300)
  let d = await doc(id)
  assert.equal(d.status, 'filed')
  assert.equal(d.amount, 486.2, 'filing took the sure values')
  // the message sits above the buttons, never over them
  assert.ok(!overlap(await box(page.locator('.toast').first()), await box(page.locator('.act-file'))), 'the message covers the buttons')
  const note = await box(page.locator('.toast').first()), card = await box(page.locator('.stack-card'))
  assert.ok(note.y > card.y + card.height * 0.9 && !overlap(note, await box(page.locator('.act-trash'))) && !overlap(note, await box(page.locator('.stack-sum'))), 'the message is at the bottom, clear of the card')
  big(await box(page.locator('.toast-undo').first()), 'undo')
  await page.locator('.toast', { hasText: 'Filed' }).getByRole('button', { name: 'Undo' }).tap()
  await page.waitForFunction(id => document.querySelector('.stack-card h2 a')?.getAttribute('href') === `/documents/${id}`, id)
  await page.waitForTimeout(300)
  assert.equal((await doc(id)).status, 'inbox')
  step('File by tap: filed on the server with the sure values, the next document at once; Undo brings it back on top')
  const first = await title()
  const later = await box(page.locator('.act-later'))
  await page.touchscreen.tap(later.x + later.width / 2, later.y + later.height / 2)   // a double tap …
  await page.waitForTimeout(90)
  await page.touchscreen.tap(later.x + later.width / 2, later.y + later.height / 2)
  await page.waitForTimeout(400)
  assert.notEqual(await title(), first)
  assert.match(await page.locator('.stack-page .page-head').textContent(), /2 of 4/, 'a double tap decided twice')
  assert.equal(await page.locator('.toast').filter({ hasText: /Later/ }).count(), 0, 'Later changes nothing and says nothing')
  for (const place of ['3 of 4', '4 of 4']) {  // clicking through quickly: every tap counts, nothing to wait for
    await page.touchscreen.tap(later.x + later.width / 2, later.y + later.height / 2)
    await page.waitForTimeout(260)
    assert.ok((await page.locator('.stack-page .page-head').textContent()).includes(place), `quick taps: ${place}`)
  }
  step('Later by double tap: one decision, the next document, "2 of 4"; the buttons stay in their place')
  id = await idOf()
  await page.locator('.act-trash').tap()
  await page.waitForFunction(old => document.querySelector('.stack-card h2 a')?.getAttribute('href') !== old, `/documents/${id}`)
  await page.waitForTimeout(400)
  assert.ok((await doc(id)).deleted_at, 'in the trash')
  await page.locator('.toast', { hasText: 'Trash' }).getByRole('button', { name: 'Undo' }).tap()
  await page.waitForFunction(id => document.querySelector('.stack-card h2 a')?.getAttribute('href') === `/documents/${id}`, id)
  await page.waitForTimeout(300)
  assert.ok(!(await doc(id)).deleted_at, 'back from the trash')
  step('Trash by tap: in the trash on the server, Undo restores it')
  await ctx.close()
}

// --- the desktop: the same buttons, keys, no animation, a mouse drag moves nothing ---------------------------------
{
  const { ctx, page } = await signedIn({ viewport: { width: 1280, height: 860 }, deviceScaleFactor: 1 }, { hasTouch: false })
  await page.waitForSelector('.stack-card.wide h2 a')
  assert.deepEqual(await motion(page), [], 'desktop: animations')
  const before = await cardState(page)
  const c = await box(page.locator('.stack-card .preview'))
  await page.mouse.move(c.x + 100, c.y + 200); await page.mouse.down(); await page.mouse.move(c.x + 400, c.y + 220, { steps: 10 }); await page.mouse.up()
  if (await page.locator('.viewer-bg').count()) await page.keyboard.press('Escape')
  assert.deepEqual(await cardState(page), before, 'desktop: a drag moved or decided something')
  const b = await box(page.locator('.act-file'))
  assert.ok(b.y + b.height <= 860, 'desktop: the File button is cut off')
  await page.locator('.stack-card').focus()
  await page.keyboard.press('ArrowLeft')
  await page.waitForFunction(old => document.querySelector('.stack-card h2')?.textContent !== old, before.title)
  await shot(page, 'stack-desktop')
  step('desktop: buttons in view, ← decides, no animation, a mouse drag moves nothing')
  await ctx.close()
}

// --- quick under a slow phone: CPU 4× slower, slow 4G --------------------------------------------------------------
{
  docs = await freshStack(6)
  const { ctx, page, cdp } = await signedIn(devices['Pixel 7'])
  await page.waitForSelector('.stack-card h2')
  await page.waitForTimeout(1500)  // the next documents are fetched ahead
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 })
  await cdp.send('Network.enable')
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 750e3 / 8 })
  await page.evaluate(() => { window.__long = []; new PerformanceObserver(l => { for (const e of l.getEntries()) window.__long.push(Math.round(e.duration)) }).observe({ type: 'longtask' }) })
  const times = [], longs = []
  for (const sel of ['.act-file', '.act-later', '.act-file', '.act-trash']) {
    const old = await page.locator('.stack-card h2').textContent()
    await page.evaluate(() => { window.__long = [] })
    const wait = page.evaluate(old => new Promise(resolve => {
      let t0 = 0
      addEventListener('pointerdown', e => { t0 = e.timeStamp }, { capture: true, once: true })
      const tick = () => {
        const h = document.querySelector('.stack-card h2')
        if (t0 && h && h.textContent !== old) return resolve(Math.round(performance.now() - t0))
        requestAnimationFrame(tick)
      }
      requestAnimationFrame(tick)
    }), old)
    await page.waitForTimeout(50)
    const b = await box(page.locator(sel))
    await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2)
    times.push(await wait)
    await page.waitForTimeout(700)
    longs.push(...await page.evaluate(() => window.__long))
  }
  console.log(`  next document shown after ${times.join(', ')} ms (CPU 4×, slow 4G); long tasks: ${longs.length ? longs.join(', ') + ' ms' : 'none'}`)
  for (const ms of times) assert.ok(ms <= NEXT_MS, `next document after ${ms} ms (limit ${NEXT_MS})`)
  assert.ok(longs.every(x => x <= 50 * 4), `long tasks: ${longs}`)  // 4× CPU: 200 ms there is 50 ms on the phone
  step(`the next document within ${NEXT_MS} ms of the tap on a slow phone`)
  await ctx.close()
}

// --- tags on the Stack: the name does nothing, × removes with Undo, "+ Tag" adds --------------------------------------
{
  docs = await freshStack(2)
  const { ctx, page } = await signedIn(devices['Pixel 7'])
  await page.waitForSelector('.stack-card h2')
  const id = (await page.locator('.stack-card h2 a').getAttribute('href')).split('/').pop()
  assert.equal(id, docs[0].id)
  const chip = page.locator('.stack-tags .chip.editable').first()
  const name = (await chip.locator('.name').textContent()).trim()
  const url = page.url()
  const nb = await box(chip.locator('.name'))
  await page.touchscreen.tap(nb.x + 5, nb.y + nb.height / 2)
  await page.waitForTimeout(300)
  assert.equal(page.url(), url)
  assert.equal((await tagsOf(id)).length, TAGS.length, 'a tap on the name changes nothing')
  await chip.locator('.x').tap()
  await page.locator('.toast', { hasText: `Tag removed: ${name}` }).waitFor()
  await page.waitForTimeout(300)
  assert.ok(!(await tagsOf(id)).includes(name))
  await page.locator('.toast', { hasText: 'Tag removed' }).getByRole('button', { name: 'Undo' }).tap()
  await page.waitForTimeout(500)
  assert.ok((await tagsOf(id)).includes(name), 'Undo puts the tag back')
  step('Stack: a tap on a tag name does nothing; × removes it, Undo puts it back')
  await page.locator('.stack-tags .chip.add').tap()
  const input = page.locator('dialog[open] .tag-input input')
  await input.waitFor()
  assert.ok(await input.evaluate(e => e === document.activeElement), 'the field is ready to type')
  await shot(page, 'stack-tag-sheet')
  await input.fill(`added-${run}`)
  await input.press('Enter')
  await page.locator(`dialog[open] .chip:has-text("added-${run}")`).waitFor()
  assert.ok((await tagsOf(id)).includes(`added-${run}`))
  await page.locator('dialog[open] .sheet-head .btn').tap()
  assert.equal(await page.locator('dialog[open]').count(), 0)
  assert.ok((await fixedScreen(page)).fits, 'the screen is still fixed after the sheet')
  step('Stack: "+ Tag" opens the sheet with the field ready; the tag is added; the sheet closes')
  await ctx.close()
}

// --- the document page, the list, Tasks: chips, buttons, the scan button, sideways scrolling, 44 px ---------------
for (const [name, device] of Object.entries({ small: SIZES.small, pixel7: SIZES.pixel7 })) {
  const { ctx, page } = await signedIn(device)
  await page.goto(`${DOCS}/documents/${docs[0].id}`)
  await page.waitForSelector('.tag-editor .chip')
  assert.equal(await page.evaluate(() => document.documentElement.classList.contains('fixed-screen')), false, 'leaving the Stack gives the page its scrolling back')
  await page.locator('.tag-editor').scrollIntoViewIfNeeded()
  await shot(page, `document-tags-${name}`)
  assert.ok(await noSideways(page), `${name}: the document page scrolls sideways`)
  const chips = await Promise.all((await page.locator('.tag-editor .chip').all()).map(box))
  for (let i = 0; i < chips.length; i++) for (let j = i + 1; j < chips.length; j++) assert.ok(!overlap(chips[i], chips[j]), `${name}: tag chips overlap`)
  const controls = await Promise.all((await page.locator('.main .btn, .tag-input input, .tag-input .plus').all()).map(async l => (await l.isVisible()) ? l.boundingBox() : null))
  for (const c of chips) for (const b of controls.filter(Boolean)) assert.ok(!overlap(c, b), `${name}: a button covers a tag`)
  for (const x of await page.locator('.tag-editor .chip .x').all()) big(await box(x), `${name} ×`)
  const long = await box(page.locator('.tag-editor .chip', { hasText: 'Lindenstraße' }))
  assert.ok(long.height <= 46, `${name}: a long tag name wraps (${long.height} px)`)
  // remove with Undo, add with the field
  const id = docs[0].id
  await page.locator('.tag-editor .chip', { hasText: 'important' }).locator('.x').tap()
  await page.locator('.toast', { hasText: 'Tag removed: important' }).waitFor()
  await page.waitForTimeout(300)
  assert.ok(!(await tagsOf(id)).includes('important'))
  await page.locator('.toast', { hasText: 'Tag removed' }).getByRole('button', { name: 'Undo' }).tap()
  await page.waitForTimeout(500)
  assert.ok((await tagsOf(id)).includes('important'))
  await page.locator('.tag-input input').tap()
  await page.locator('.tag-input input').fill(`doc-${name}-${run}`)
  await page.locator('.tag-input .plus').tap()
  await page.waitForTimeout(500)
  assert.ok((await tagsOf(id)).includes(`doc-${name}-${run}`))
  // the last thing on the page can be scrolled above the scan button
  await page.evaluate(() => { const m = document.querySelector('.main'); m.scrollTop = m.scrollHeight })
  await page.waitForTimeout(200)
  const last = await page.evaluate(() => { const m = document.querySelector('.main'); const els = [...m.querySelectorAll('section > * :is(a, button, .card)')].filter(e => e.getBoundingClientRect().height); return els.at(-1).getBoundingClientRect().bottom })
  assert.ok(last <= (await box(page.locator('nav.bottom a.scan'))).y + 0.5, `${name}: the scan button covers the end of the page`)
  step(`${name}: document page – chips apart and clear of buttons, × 44 px with Undo, adding by field, end of page clear of the scan button`)
  // the list: tick boxes visible without a mouse and 44 px; no sideways scrolling
  await page.goto(`${DOCS}/documents?all=1`)
  await page.waitForSelector('.tile-check')
  const tick = page.locator('.tile-check').first()
  assert.equal(await tick.evaluate(e => getComputedStyle(e).opacity), '1')
  big(await box(tick), `${name} tick box`)
  await tick.tap()
  await page.locator('.batch-bar').waitFor()
  const bar = await box(page.locator('.batch-bar'))
  assert.ok(!overlap(bar, await box(page.locator('nav.bottom a.scan'))), `${name}: the scan button covers the batch bar`)
  assert.ok(await noSideways(page), `${name}: the list scrolls sideways`)
  assert.deepEqual(await motion(page), [], `${name}: animations on the list`)
  await shot(page, `list-${name}`)
  await page.keyboard.press('Escape')
  step(`${name}: list – tick boxes shown and 44 px, the batch bar clear of the scan button`)
  await page.goto(`${DOCS}/tasks`)
  await page.waitForSelector('h1')
  await page.waitForTimeout(400)
  assert.ok(await noSideways(page), `${name}: Tasks scrolls sideways`)
  for (const a of await page.locator('nav.bottom a, nav.bottom button').all()) { const b = await box(a); assert.ok(b.height >= 44 && b.width >= 44, `${name}: bottom bar target ${b.width}×${b.height}`) }
  await shot(page, `tasks-${name}`)
  step(`${name}: Tasks without sideways scrolling, bottom bar targets ≥44 px`)
  await ctx.close()
}

await browser.close()
console.log('phone: all checks passed')
