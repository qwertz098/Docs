// Pages without changing the original, possible duplicates and separator sheets in the browser (owner 2026-12-13:
// „und alles Offene dann auch noch umsetzen.“), at desktop size and on a phone by touch (Pixel 7, and 390 px):
// - an upside-down scan: Tesseract's orientation detection proposes the turn; "Turn" on the Stack (desktop and phone)
//   turns the page picture, Undo in the message turns it back; the original file stays byte for byte;
// - a three-page document: "Pages" turns one page, ✂ marks a split, "Split into 2" makes two new documents linked to
//   their source; the dialog fits 390 px without sideways scrolling;
// - two scans of the same letter: "Looks like …" on the phone's Stack (one line, the screen stays fixed), "Not a
//   duplicate" in the sheet; the list filter "Possible duplicates"; two ticked documents merged from the list's bar;
// - Pages (owner 2026-12-15): a page dragged to the front (mouse; on the phone by touch on ⠿), one moved with →, one and
//   the blank page left out, saved as a new document (the original unchanged); pages of two documents mixed;
// - Settings › Filing has the separator sheet and ASN sheets (PDFs), Settings › Sources the switches "Split at separator
//   sheets" and "Leave out blank pages".
// Needs Docs with Tesseract and its OSD data (DOCS_OCR=tesseract), same setup as share.e2e.mjs otherwise.
//   Run: NODE_PATH=$(npm root -g) node e2e/pages.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder)
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }
const sha = b => crypto.createHash('sha256').update(b).digest('hex')

/** A PDF with a text layer, one page per entry of `pages` (each a list of lines). */
function pdf(pages) {
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', null, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  const kids = []
  for (const lines of pages) {
    const content = 'BT /F1 12 Tf 72 760 Td 16 TL ' + lines.map(l => `(${l}) Tj T*`).join(' ') + ' ET'
    objs.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents ${objs.length + 2} 0 R /Resources << /Font << /F1 3 0 R >> >> >>`)
    kids.push(`${objs.length} 0 R`)
    objs.push(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`)
  }
  objs[1] = `<< /Type /Pages /Kids [${kids.join(' ')}] /Count ${pages.length} >>`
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
const inbox = async () => (await (await api.get('/api/v1/documents?status=inbox&limit=500')).json()).items
async function upload(name, buffer, mimeType) {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType, buffer } }, timeout: 180_000 })  // OCR and OSD of a scan
  assert.equal(r.status(), 200, await r.text())
  const out = await r.json()
  assert.equal(out.added.length, 1, JSON.stringify(out))
  return out.added[0]
}
const original = async d => (await api.get(`/api/v1/files/${d.files.find(f => f.role === 'main').id}`)).body()

const browser = await chromium.launch()
async function signedIn(device) {
  const ctx = await browser.newContext({ ...device, locale: 'en-US' })
  const page = await ctx.newPage()
  page.on('pageerror', e => { throw e })
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await (device.hasTouch ? page.locator('button.primary').tap() : page.locator('button.primary').click())
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)
const fixedScreen = page => page.evaluate(() => { const se = document.scrollingElement; return se.scrollHeight <= innerHeight + 0.5 && se.scrollWidth <= innerWidth + 0.5 })
const DESKTOP = { viewport: { width: 1280, height: 860 }, hasTouch: false }
const PIXEL7 = { ...devices['Pixel 7'], hasTouch: true }
const PHONE390 = { ...devices['Pixel 7'], viewport: { width: 390, height: 844 }, screen: { width: 390, height: 844 }, hasTouch: true }

// --- test documents --------------------------------------------------------------------------------------------------
for (const d of await inbox()) await api.post(`/api/v1/documents/${d.id}/file`)  // a known stack: only this run's documents
const desk = await signedIn(DESKTOP)
// an upside-down scan, drawn by the browser: a letter's lines turned by 180° as a JPEG picture
const jpeg = Buffer.from(await desk.page.evaluate(async run => {
  const c = document.createElement('canvas'); c.width = 1240; c.height = 1754
  const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height)
  g.translate(c.width, c.height); g.rotate(Math.PI); g.fillStyle = '#000'; g.font = '34px serif'
  const lines = ['Stadtwerke Musterstadt GmbH', 'Postfach 12 34, 12345 Musterstadt', 'Jahresabrechnung Strom 2026', 'Sehr geehrte Damen und Herren,',
    'mit diesem Schreiben erhalten Sie Ihre Abrechnung', 'für den Zeitraum vom 1. Januar bis 31. Dezember.', 'Ihr Verbrauch betrug 3.412 Kilowattstunden.',
    'Der Gesamtbetrag beträgt 1.234,56 Euro.', 'Ihre Abschläge betragen 1.200,00 Euro.', 'Der Rest wird am 15. Februar abgebucht.', `Mit freundlichen Grüßen ${run}`]
  lines.concat(lines).forEach((l, i) => g.fillText(l, 110, 150 + i * 62))
  const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', 0.9))
  return [...new Uint8Array(await blob.arrayBuffer())]
}, run))
const turned = await upload(`Upside down ${run}.jpg`, jpeg, 'image/jpeg')
assert.equal(turned.rotation_proposed?.['1']?.angle, 180, `the orientation detection proposes 180°: ${JSON.stringify(turned.rotation_proposed)} (Tesseract with OSD data?)`)
step('upside-down scan: the orientation detection proposes 180° (Tesseract OSD)')
const LETTER = ['Hausverwaltung Meier GmbH, Lindenstrasse 12, 12345 Musterstadt', 'Nebenkostenabrechnung fuer das Jahr 2026, Wohnung 3 links',
  'Sehr geehrte Frau Schmidt, anbei erhalten Sie die Abrechnung der Betriebskosten fuer den Zeitraum vom 01.01. bis 31.12.2026.',
  'Die Kosten fuer Heizung, Wasser, Muellabfuhr, Strassenreinigung und Hausmeister verteilen sich nach Wohnflaeche und Personen.',
  'Ihr Anteil betraegt 1.876,40 EUR, Ihre Vorauszahlungen betrugen 1.800,00 EUR, es ergibt sich eine Nachzahlung von 76,40 EUR.',
  'Bitte ueberweisen Sie den Betrag bis zum 31.01.2027 auf das bekannte Konto. Bei Fragen erreichen Sie uns montags bis freitags.',
  `Mit freundlichen Gruessen, Ihre Hausverwaltung Meier (${run})`]
const dupA = await upload(`Statement ${run} first scan.pdf`, pdf([LETTER]), 'application/pdf')
const dupB = await upload(`Statement ${run} second scan.pdf`, pdf([LETTER.map((l, i) => (i === 3 ? l.replace('Hausmeister', 'Hausmeisler') : l))]), 'application/pdf')
assert.ok((await doc(dupB.id)).duplicates?.some(x => x.id === dupA.id), 'the second scan looks like the first')
const three = await upload(`Three pages ${run}.pdf`, pdf([['Letter one, page one', `run ${run}`], ['Letter one, page two'], ['Letter two, a single page']]), 'application/pdf')
step('two scans of one letter look alike; a three-page document')

// --- desktop: the proposal on the Stack -------------------------------------------------------------------------------
const before = sha(await original(turned))
await desk.page.goto(`${DOCS}/`)
const hint = desk.page.locator('.stack-card .hint-row')
await hint.waitFor()
assert.match(await hint.textContent(), /Page 1 seems turned/)
await shot(desk.page, 'stack-desktop-rotation-proposed')
await hint.getByRole('button', { name: 'Turn' }).click()
const upright = () => { const i = document.querySelector('.stack-card .stack-page img.page'); return !!i && i.complete && i.naturalWidth > 0 && i.currentSrc.includes('r=180') }
await desk.page.waitForFunction(upright)
assert.deepEqual((await doc(turned.id)).rotation, { 1: 180 })
await shot(desk.page, 'stack-desktop-rotation-taken')
await desk.page.locator('.toast').getByRole('button', { name: 'Undo' }).first().click()
await desk.page.waitForFunction(() => !!document.querySelector('.stack-card .hint-row'))
assert.deepEqual((await doc(turned.id)).rotation, {})
assert.equal(sha(await original(await doc(turned.id))), before, 'the original stays byte for byte')
step('desktop Stack: "Turn" turns the page picture, Undo turns it back and the proposal is there again; original unchanged')

// --- phone (Pixel 7, touch): the proposal and "looks like" as one line each, the screen stays fixed ----------------------
const phone = await signedIn(PIXEL7)
await phone.page.goto(`${DOCS}/`)
const line = phone.page.locator('.stack-card .hint-row.compact')
await line.waitFor()
assert.ok(await fixedScreen(phone.page), 'the Stack stays a fixed screen with the hint line')
for (const b of await line.locator('button').all()) { const r = await b.boundingBox(); assert.ok(r.height >= 36 - 0.5, `hint button ${Math.round(r.height)} px high`) }
await shot(phone.page, 'stack-pixel7-rotation-proposed')
await line.getByRole('button', { name: 'Turn' }).tap()
await phone.page.waitForFunction(() => !document.querySelector('.stack-card .hint-row'))
await phone.page.waitForFunction(upright)
assert.deepEqual((await doc(turned.id)).rotation, { 1: 180 })
await shot(phone.page, 'stack-pixel7-rotation-taken')
await phone.page.locator('.act-later').tap()  // to the next document: the first scan of the statement
await phone.page.waitForFunction(t => document.querySelector('.stack-card h2')?.textContent?.includes(t), `Statement ${run} first`)
const note = phone.page.locator('.stack-card .stack-note')
await note.waitFor()
assert.match(await note.textContent(), /Looks like/)
assert.ok(await fixedScreen(phone.page), 'the Stack stays a fixed screen with "looks like"')
await shot(phone.page, 'stack-pixel7-looks-like')
await note.tap()
const sheet = phone.page.locator('dialog.sheet-dlg')
await sheet.waitFor()
await shot(phone.page, 'stack-pixel7-looks-like-sheet')
await sheet.getByRole('button', { name: 'Not a duplicate' }).tap()
await phone.page.waitForFunction(() => !document.querySelector('dialog.sheet-dlg .dup-item'))
assert.deepEqual((await doc(dupA.id)).duplicates, [])
await sheet.getByRole('button', { name: 'Close' }).tap()
await phone.page.waitForFunction(() => !document.querySelector('.stack-card .stack-note'))
step('Pixel 7 Stack by touch: one hint line, fixed screen; "Turn" and "Not a duplicate" in the sheet work')
await api.post(`/api/v1/documents/${dupA.id}/not-duplicate`, { data: { other_id: dupB.id, undo: true } })

// --- document page: Pages dialog (desktop), turn, split ------------------------------------------------------------
const dp = desk.page
await dp.goto(`${DOCS}/documents/${three.id}`)
await dp.getByRole('button', { name: /Pages/ }).click()
const dlg = dp.locator('dialog.pages-dlg')
await dlg.waitFor()
assert.equal(await dlg.locator('.page-tile').count(), 3)
await dlg.getByRole('button', { name: 'Turn page 2 to the right' }).click()
await dp.waitForFunction(() => { const i = document.querySelectorAll('dialog.pages-dlg .page-tile')[1]?.querySelector('img'); return !!i && i.complete && i.currentSrc.includes('r=90') })
await dlg.getByRole('button', { name: 'Split after page 2' }).click()
assert.match(await dlg.locator('.pages-actions').first().textContent(), /2 new documents: pages 1–2 \| 3/)
await shot(dp, 'document-desktop-pages-dialog')
await dlg.getByRole('button', { name: /Split into 2/ }).click()
await dp.locator('.toast', { hasText: '2 new documents made' }).waitFor()
await dlg.getByRole('button', { name: 'Close' }).click()
const links = (await (await api.get(`/api/v1/documents/${three.id}/links`)).json()).items
assert.deepEqual(links.map(x => x.kind), ['split_into', 'split_into'])
await dp.locator('.card', { hasText: 'Split into' }).waitFor()
await shot(dp, 'document-desktop-split-links')
const part = await doc(links[0].id)
assert.equal(part.files.find(f => f.role === 'main').derived?.how, 'split')
// a turned page: "Download" gives the working version (until it is made: the pages as shown, the turn in /Rotate)
// beside the original
const shown = dp.getByTestId('download-working')
await shown.waitFor()
const asShown = await (await api.get(await shown.getAttribute('href'))).body()
assert.ok(asShown.subarray(0, 5).toString() === '%PDF-' && /\/Rotate 90/.test(asShown.toString('latin1')), 'the turned page is turned in the PDF')
await dp.getByRole('link', { name: 'Original', exact: true }).waitFor()
step('document page: Pages turns page 2, ✂ after page 2, "Split into 2" made two documents linked to their source; "Download" (working version) has the turn')

// --- phone 390 px: the Pages dialog fits ------------------------------------------------------------------------------
const small = await signedIn(PHONE390)
await small.page.goto(`${DOCS}/documents/${part.id}`)
await small.page.getByTestId('doc-actions').tap(); await small.page.getByTestId('doc-sheet').getByRole('button', { name: /Pages/ }).tap()
await small.page.locator('dialog.pages-dlg .page-tile').first().waitFor()
assert.ok(await noSideways(small.page), 'no sideways scrolling at 390 px')
const dlgBox = await small.page.locator('dialog.pages-dlg').boundingBox()
assert.ok(dlgBox.x >= 0 && dlgBox.x + dlgBox.width <= 390 + 0.5, `dialog inside 390 px: ${JSON.stringify(dlgBox)}`)
for (const b of await small.page.locator('dialog.pages-dlg .page-bar button').all()) { const r = await b.boundingBox(); assert.ok(r.width >= 44 - 0.5 && r.height >= 40 - 0.5) }
await shot(small.page, 'document-390-pages-dialog')
await small.page.locator('dialog.pages-dlg').getByRole('button', { name: 'Close' }).tap()
step('390 px: the Pages dialog fits, turn buttons at least 44 × 40 px')

// --- Pages: drag into another order, leave a page out (also all blank ones), save as a new document --------------------
const four = await upload(`arrange-${run}.pdf`, pdf([[`Arrange ${run} alpha`], [`Arrange ${run} bravo`], [], [`Arrange ${run} delta`]]), 'application/pdf')
const fourBytes = await original(await doc(four.id))
await dp.goto(`${DOCS}/documents/${four.id}`)
await dp.getByRole('button', { name: /Pages/ }).click()
const board = dp.locator('dialog.pages-dlg')
await board.locator('[data-testid=page-tile]').nth(3).waitFor()
const order = async () => board.locator('[data-testid=page-tile] .page-no').allTextContents()
// drag page 4 by its picture onto page 1 (mouse)
const from = await board.locator('[data-testid=page-tile] .page-pic').nth(3).boundingBox()
const to = await board.locator('[data-testid=page-tile] .page-pic').nth(0).boundingBox()
await dp.mouse.move(from.x + from.width / 2, from.y + from.height / 2)
await dp.mouse.down()
await dp.mouse.move(from.x + from.width / 2 - 10, from.y + from.height / 2, { steps: 3 })
await dp.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 })
assert.equal(await board.locator('.page-tile.drop-here').count(), 1, 'the place it goes is marked while dragging')
await dp.mouse.up()
assert.deepEqual((await order()).map(x => x.replace(/^\d+\. /, '')), ['Page 4', 'Page 1', 'Page 2', 'Page 3'])
// → moves page 1 behind page 2; ✕ leaves page 2 out; the blank page 3 is offered and left out
await board.getByRole('button', { name: 'Move Page 1 one place later' }).click()
await board.getByRole('button', { name: 'Leave out Page 2' }).click()
await board.getByRole('button', { name: 'Leave out the blank page' }).click()
assert.equal(await board.locator('.page-tile.removed').count(), 2)
assert.match(await board.locator('.pages-actions').first().textContent(), /New document: 2 of 4 pages/)
await shot(dp, 'document-desktop-pages-arranged')
await board.getByTestId('save-pages').click()
await dp.waitForURL(url => !url.pathname.endsWith(four.id))
await dp.locator('.toast', { hasText: 'New document with 2 pages' }).waitFor()
const arranged = await doc(dp.url().split('/').pop())
assert.equal(arranged.files.find(f => f.role === 'main').derived?.how, 'merge')
assert.ok(arranged.text.indexOf('delta') < arranged.text.indexOf('alpha') && !arranged.text.includes('bravo'), arranged.text)
// by default the new document takes the original, unchanged: one document remains
assert.deepEqual(arranged.files.filter(f => f.role === 'original').map(f => f.sha256), [sha(fourBytes)], 'the original is unchanged, in the new document')
assert.notEqual((await doc(four.id)).deleted_at, null)
step('Pages: page 4 dragged to the front, page 2 and the blank page left out, saved as a new document holding the unchanged original')

// --- phone: drag by touch on the handle -------------------------------------------------------------------------------
await small.page.goto(`${DOCS}/documents/${arranged.id}`)
await small.page.getByTestId('doc-actions').tap(); await small.page.getByTestId('doc-sheet').getByRole('button', { name: /Pages/ }).tap()
const sb = small.page.locator('dialog.pages-dlg')
await sb.locator('[data-testid=page-tile]').nth(1).waitFor()
await small.page.evaluate(() => {
  const tiles = document.querySelectorAll('dialog.pages-dlg [data-testid=page-tile]')
  const grab = tiles[1].querySelector('.grab'), target = tiles[0].querySelector('.page-pic').getBoundingClientRect()
  const g = grab.getBoundingClientRect()
  const ev = (type, x, y) => grab.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: 7, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y }))
  ev('pointerdown', g.x + 5, g.y + 5)
  ev('pointermove', g.x + 20, g.y + 20)
  ev('pointermove', target.x + target.width / 2, target.y + target.height / 2)
  ev('pointerup', target.x + target.width / 2, target.y + target.height / 2)
})
assert.match((await sb.locator('[data-testid=page-tile] .page-cap').first().textContent()), /Page 2/)
assert.ok(await noSideways(small.page), 'no sideways scrolling at 390 px')
await shot(small.page, 'document-390-pages-drag')
// compact tiles: ⠿, ✕ and ⋯ in one row; ⋯ holds moving, turning and splitting
const tileH = (await sb.locator('[data-testid=page-tile]').first().boundingBox()).height
assert.ok(tileH < 320, `a tile at 390 px is compact: ${tileH}px`)
await sb.locator('[data-testid=page-tile]').nth(1).getByTestId('page-menu').tap()
const psheet = small.page.getByTestId('page-sheet')
await psheet.getByRole('spinbutton').fill('1')
await psheet.getByRole('button', { name: 'Move', exact: true }).tap()
assert.match((await sb.locator('[data-testid=page-tile] .page-cap').first().textContent()), /Page 1/)
await sb.getByRole('button', { name: 'Close' }).tap()  // the pages are in their order again: nothing to ask
step('390 px: a page dragged by touch on ⠿ changes places; tiles are compact, ⋯ moves a page to a place')

// --- list: possible duplicates, merge -----------------------------------------------------------------------------------
await dp.goto(`${DOCS}/documents?dups=1`)
await dp.locator('.tile', { hasText: `Statement ${run} first scan` }).waitFor()
assert.equal(await dp.locator('.tile').count(), 2)
await shot(dp, 'documents-desktop-possible-duplicates')
await dp.goto(`${DOCS}/documents?all=1`)
for (const t of [`Statement ${run} second scan`, `Statement ${run} first scan`]) {
  await dp.locator('.tile-wrap', { hasText: t }).locator('.tile-check input').click()
}
await dp.locator('.batch-bar').getByRole('button', { name: /Merge/ }).click()
const mg = dp.locator('dialog.merge-dlg')
await mg.waitFor()
await mg.locator('input.field').fill(`Merged ${run}`)
await shot(dp, 'documents-desktop-merge-dialog')
await mg.getByRole('button', { name: 'Merge 2' }).click()
await dp.waitForURL(/\/documents\/[0-9a-f-]{36}$/)
const merged = await doc(dp.url().split('/').pop())
assert.equal(merged.title, `Merged ${run}`)
assert.equal(merged.files.find(f => f.role === 'main').derived?.how, 'merge')
// by default the new document takes the originals: one document remains, holding both originals unchanged
assert.equal(merged.files.filter(f => f.role === 'original').length, 2)
await dp.getByText(`Original of “Statement ${run} first scan”`).waitFor()
await shot(dp, 'document-desktop-merged')
const all = (await (await api.get('/api/v1/documents?limit=500')).json()).items
assert.ok(all.some(x => x.id === merged.id) && !all.some(x => x.title.startsWith(`Statement ${run}`)), 'the sources are gone from the list')
step('list: "Possible duplicates" shows both scans; two ticked documents merged from the bar into one document holding both originals')
// "Separate again" on the merged document, at any time (not only while the message's Undo shows)
await dp.getByTestId('separate-again').click()
await dp.locator('dialog.ask').getByRole('button', { name: 'Separate again' }).click()
await dp.waitForURL(u => !u.toString().endsWith(merged.id))
const after = (await (await api.get('/api/v1/documents?limit=500')).json()).items
assert.ok(!after.some(x => x.id === merged.id) && after.filter(x => x.title.startsWith(`Statement ${run}`)).length === 2, 'both scans are back')
step('document: "Separate again" brings back both scans and puts the merged document in the trash')

// --- list: pages of two documents mixed ---------------------------------------------------------------------------------
const mixA = await upload(`mix-a-${run}.pdf`, pdf([[`Mix ${run} anna one`], [`Mix ${run} anna two`]]), 'application/pdf')
const mixB = await upload(`mix-b-${run}.pdf`, pdf([[`Mix ${run} bernd one`]]), 'application/pdf')
await dp.goto(`${DOCS}/documents?all=1&q=${encodeURIComponent(`Mix ${run}`)}`)
for (const d of [mixA, mixB]) await dp.locator('.tile-wrap', { hasText: d.title }).locator('.tile-check input').click()
await dp.locator('.batch-bar').getByRole('button', { name: /Merge/ }).click()
const mx = dp.locator('dialog.merge-dlg')
await mx.getByTestId('merge-keep').getByLabel(/Keep them as documents of their own/).check()  // the sources stay
await mx.getByTestId('merge-by-pages').click()
await mx.locator('[data-testid=page-tile]').nth(2).waitFor()
await mx.getByRole('button', { name: new RegExp(`Leave out Page 2 of`) }).click()
await dp.keyboard.press('Escape')  // arranged pages are not thrown away by a stray Esc: it asks first
await dp.locator('dialog.ask').getByRole('button', { name: 'Cancel' }).click()
assert.ok(await mx.isVisible(), 'the merge dialog stays open after "Cancel"')
// the dialog takes the order of the hit list, and which of the two ranks first depends on how far their text is read:
// B goes to the end first when it is not there, then two places to the front
const moveB = way => mx.getByRole('button', { name: new RegExp(`Move Page 1 of “${mixB.title}” one place ${way}`) })
while (await moveB('later').isEnabled()) await moveB('later').click()
await moveB('earlier').click()
await moveB('earlier').click()
assert.match(await mx.locator('[data-testid=page-tile] .page-no').first().getAttribute('title'), new RegExp(mixB.title))
await shot(dp, 'documents-desktop-merge-pages')
await mx.getByRole('button', { name: /Save as a new document \(2 pages\)/ }).click()
await dp.waitForURL(/\/documents\/[0-9a-f-]{36}$/)
const mixed = await doc(dp.url().split('/').pop())
assert.ok(mixed.text.indexOf('bernd one') < mixed.text.indexOf('anna one') && !mixed.text.includes('anna two'), mixed.text)
assert.equal((await doc(mixA.id)).deleted_at, null)
step('list: pages of two documents mixed page by page, one left out, into a new document')


// --- settings: separator sheet and the source switch ---------------------------------------------------------------------
await dp.goto(`${DOCS}/settings/filing`)
await dp.getByRole('tab', { name: /Paper/ }).click()
const sep = dp.locator('.card', { hasText: 'Separator sheet for batch scans' })
await sep.waitFor()
const href = await sep.locator('a.btn').getAttribute('href')
const sheetPdf = await api.get(href)
assert.equal(sheetPdf.status(), 200)
assert.ok((await sheetPdf.body()).subarray(0, 4).toString() === '%PDF')
await sep.scrollIntoViewIfNeeded()
await shot(dp, 'settings-desktop-separator-sheet')
const asnCard = dp.locator('.card', { hasText: 'ASN sheets' })
const asnHref = await asnCard.getByTestId('asn-sheets').getAttribute('href')
const asnPdf = await api.get(asnHref)
assert.equal(asnPdf.status(), 200)
assert.equal(asnPdf.headers()['content-type'], 'application/pdf')
await asnCard.scrollIntoViewIfNeeded()
await shot(dp, 'settings-desktop-asn-sheets')
await dp.goto(`${DOCS}/settings/sources`)
await dp.getByRole('button', { name: 'New folder source' }).click()
const sw = dp.getByLabel('Split at separator sheets')
assert.equal(await sw.isChecked(), false, 'off for a new source')
await sw.check()
await dp.locator('.card', { hasText: 'batch scan stays as their source' }).locator('a', { hasText: 'Print separator sheet' }).waitFor()
await sw.scrollIntoViewIfNeeded()
await shot(dp, 'settings-desktop-source-separator')
const blankSw = dp.getByLabel('Leave out blank pages')
assert.equal(await blankSw.isChecked(), false, 'off for a new source')
await blankSw.check()
await dp.getByText('the scan stays unchanged as its source').waitFor()
step(`Settings › Filing: the separator sheet (${href}) and ASN sheets are PDFs; Settings › Sources: "Split at separator sheets" and "Leave out blank pages", off by default`)

// --- a PDF form filled in: the copy is version 2, the empty form stays version 1 ------------------------------------------
const FORM = fs.readFileSync(new URL('./fixtures/form.pdf', import.meta.url))  // backend tests/test_forms.py empty_form()
const formDoc = await upload(`form-${run}.pdf`, FORM, 'application/pdf')
await dp.goto(`${DOCS}/documents/${formDoc.id}`)
await dp.getByTestId('fill-form').click()
const fd = dp.locator('dialog.form-dlg')
await fd.getByLabel('Name').fill('Erika Mustermann')
await fd.getByLabel('Konto vorhanden').check()
await fd.getByLabel('Art').fill('Zahn')
await fd.getByText('Signature field: sign it in a PDF program').waitFor()
await shot(dp, 'document-desktop-form')
await fd.getByRole('button', { name: 'Save 3 fields' }).click()
await dp.locator('.toast', { hasText: 'Filled in as version 2' }).waitFor()
const filledDoc = await doc(formDoc.id)
const mains = filledDoc.files.filter(f => f.role === 'main').sort((a, b) => a.version - b.version)
assert.deepEqual(mains.map(f => f.version), [1, 2])
assert.equal(mains[0].sha256, sha(FORM), 'the empty form stays as version 1, bit for bit')
assert.equal(mains[1].derived?.how, 'form')
assert.ok(filledDoc.text.includes('Erika Mustermann'), filledDoc.text)
step('document page: "Fill in form" – three fields filled in, saved as version 2; version 1 is the empty form, unchanged')

// --- Administration › Backup: the export folder -------------------------------------------------------------------------
await dp.goto(`${DOCS}/admin/backup`)
const exf = dp.getByTestId('export-folder')
await exf.waitFor()
await exf.getByRole('checkbox', { name: /^on$/i }).check()
await exf.locator('input.mono').fill('{year}/{date}_{title}')
await exf.getByLabel(/Searchable PDF of every document/).check()
await exf.getByRole('button', { name: 'Save' }).click()
await dp.locator('.toast', { hasText: 'Saved' }).waitFor()
await exf.getByRole('button', { name: 'Export now' }).click()
await dp.locator('.toast', { hasText: 'Export folder up to date' }).waitFor({ timeout: 300_000 })
const exfState = await (await api.get('/api/v1/export-folder')).json()
assert.equal(exfState.last_error, null, exfState.last_error)
assert.ok(exfState.counts.written > 3, JSON.stringify(exfState.counts))
await exf.scrollIntoViewIfNeeded()
await shot(dp, 'admin-desktop-export-folder')
step(`Administration › Backup: export folder on, pattern {year}/{date}_{title}, searchable copies; "Export now" wrote ${exfState.counts.written} files`)

await browser.close()
console.log('pages e2e: ok')
