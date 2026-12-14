// Incomplete scans in the browser (owner 2026-12-13: „… dass ein Blatt vergessen wurde und dann das ganze Bündel nochmal
// gescannt wird. Fliegt das dann auch auf? … das Unvollständige dann zum Löschen vorschlägt.“), at desktop size and on a
// phone by touch (Pixel 7):
// - a five-page agreement and its rescan without page 3: both documents say so ("every page is also in …, there also
//   page 3"), on the document page, the Stack (desktop: in the card; phone: one line, the sheet) and the list filter
//   "Incomplete scans";
// - "Trash the incomplete one…" shows what is carried over and asks where both differ (the button waits for a choice);
//   afterwards the complete one has the tags, the incomplete one is in the trash; Undo in the message brings it back;
// - "Not incomplete" removes the hint (Undo in the message); the screens never scroll sideways.
// Same setup as pages.e2e.mjs (text layers only: no OCR needed).
//   Run: NODE_PATH=$(npm root -g) node e2e/incomplete.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder)
import assert from 'node:assert/strict'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }

/** A PDF with a text layer, one page per entry of `pages` (each a list of lines). */
function pdf(pages) {
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', null, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  const kids = []
  for (const lines of pages) {
    const content = 'BT /F1 10 Tf 50 780 Td 13 TL ' + lines.map(l => `(${l}) Tj T*`).join(' ') + ' ET'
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

// five pages of a tenancy agreement, each with its own sentences and numbers
const SENT = ['Der Mieter verpflichtet sich, die Raeume pfleglich zu behandeln und Schaeden unverzueglich anzuzeigen.',
  'Die Miete betraegt monatlich {a} Euro und ist bis zum dritten Werktag eines jeden Monats im Voraus zu zahlen.',
  'Neben der Miete traegt der Mieter die Betriebskosten als monatliche Vorauszahlung von {b} Euro.',
  'Das Mietverhaeltnis beginnt am {d} und laeuft auf unbestimmte Zeit; die Kuendigungsfrist betraegt drei Monate.',
  'Eine Untervermietung ist nur mit schriftlicher Zustimmung des Vermieters zulaessig.',
  'Der Mieter leistet eine Kaution in Hoehe von {c} Euro, die auf einem gesonderten Konto angelegt wird.',
  'Schoenheitsreparaturen fuehrt der Mieter waehrend der Mietzeit fachgerecht aus, soweit sie noetig werden.',
  'Die Hausordnung ist Bestandteil dieses Vertrages und von allen Bewohnern zu beachten.',
  'Bauliche Veraenderungen sind nur mit Erlaubnis des Vermieters gestattet und bei Auszug zurueckzubauen.',
  'Die Zaehlerstaende fuer Strom, Gas und Wasser werden bei Uebergabe gemeinsam abgelesen.',
  'Aenderungen und Ergaenzungen dieses Vertrages beduerfen der Schriftform.']
const page = n => {
  const lines = [`Mietvertrag Lindenweg 3, Vertragsnummer MV-${4100 + n}, Seite ${n} von 5 (${run})`]
  for (let i = 0; i < 14; i++) lines.push(SENT[(n * 7 + i * 3) % SENT.length].replace('{a}', `${900 + n * 13},00`).replace('{b}', `${150 + n * 7},00`)
    .replace('{c}', `${2700 + n * 31},00`).replace('{d}', `0${n}.0${(n % 9) + 1}.2026`))
  return lines
}
const slip = lines => lines.map((l, i) => (i === 4 ? l.replace('Miete', 'Mlete') : i === 9 ? l.replace('Vertrages', 'Vertragcs') : l))

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const doc = async id => (await api.get(`/api/v1/documents/${id}`)).json()
const inbox = async () => (await (await api.get('/api/v1/documents?status=inbox&limit=500')).json()).items
async function upload(name, buffer) {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'application/pdf', buffer } }, timeout: 120_000 })
  assert.equal(r.status(), 200, await r.text())
  const out = await r.json()
  assert.equal(out.added.length, 1, JSON.stringify(out))
  return out.added[0]
}

const browser = await chromium.launch()
async function signedIn(device) {
  const ctx = await browser.newContext({ ...device, locale: 'en-US' })
  const p = await ctx.newPage()
  p.on('pageerror', e => { throw e })
  await p.goto(`${DOCS}/`)
  await p.fill('input[autocomplete=username]', LOGIN)
  await p.fill('input[autocomplete=current-password]', PASSWORD)
  await (device.hasTouch ? p.locator('button.primary').tap() : p.locator('button.primary').click())
  await p.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page: p }
}
const noSideways = p => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)
const fixedScreen = p => p.evaluate(() => { const se = document.scrollingElement; return se.scrollHeight <= innerHeight + 0.5 && se.scrollWidth <= innerWidth + 0.5 })
const DESKTOP = { viewport: { width: 1280, height: 860 }, hasTouch: false }
const PIXEL7 = { ...devices['Pixel 7'], hasTouch: true }

// --- the documents: the complete agreement filed, its rescan without page 3 on the stack ---------------------------------
for (const d of await inbox()) await api.post(`/api/v1/documents/${d.id}/file`)  // a known stack: only this run's documents
const full = await upload(`Tenancy agreement ${run}.pdf`, pdf([1, 2, 3, 4, 5].map(page)))
await api.post(`/api/v1/documents/${full.id}/file`)
await api.patch(`/api/v1/documents/${full.id}`, { data: { correspondent: `Meier Hausverwaltung ${run}` } })
const part = await upload(`Tenancy agreement ${run} scan.pdf`, pdf([1, 2, 4, 5].map(n => slip(page(n)))))
await api.patch(`/api/v1/documents/${part.id}`, { data: { correspondent: `Hausverwaltung Meier ${run}`, note: 'Original in the flat folder' } })
await api.post(`/api/v1/documents/${part.id}/tags`, { data: { add: [`Flat ${run}`] } })
const hint = (await doc(part.id)).incomplete
assert.deepEqual(hint.map(x => [x.role, x.id, x.extra_pages]), [['incomplete', full.id, [3]]], JSON.stringify(hint))
assert.deepEqual((await doc(full.id)).incomplete.map(x => [x.role, x.id]), [['complete', part.id]])
step('a five-page agreement and its rescan without page 3: both say so (API)')

// --- desktop: the document page, the dialog with a choice, Undo ---------------------------------------------------------
const desk = await signedIn(DESKTOP)
const dp = desk.page
await dp.goto(`${DOCS}/documents/${part.id}`)
const card = dp.locator('.inc-card')
await card.waitFor()
const text = await card.innerText()
assert.ok(text.includes('Incomplete scan – every page is also in') && text.includes(`Tenancy agreement ${run}`) && text.includes('there also page 3'), text)
await shot(dp, 'document-desktop-incomplete-hint')
await card.getByRole('button', { name: 'Trash the incomplete one…' }).click()
const dlg = dp.locator('dialog.inc-dlg')
await dlg.getByText(`Tags: Flat ${run}`).waitFor()
assert.ok((await dlg.innerText()).includes('Original in the flat folder'), 'the note is carried over')
const go = dlg.getByRole('button', { name: 'Carry over and trash' })
assert.equal(await go.isDisabled(), true, 'waits for a choice where both differ (correspondent)')
await shot(dp, 'document-desktop-incomplete-dialog')
await dlg.getByLabel(`Keep: Meier Hausverwaltung ${run}`).check()
await go.click()
await dp.locator('.toast', { hasText: 'Carried over; the incomplete scan is in the trash' }).waitFor()
let a = await doc(part.id), b = await doc(full.id)
assert.ok(a.deleted_at, 'the incomplete scan is in the trash')
assert.ok(b.tags.some(x => x.name === `Flat ${run}`) && b.note === 'Original in the flat folder' && b.correspondent === `Meier Hausverwaltung ${run}`, JSON.stringify(b))
await shot(dp, 'document-desktop-incomplete-done')
await dp.locator('.toast').getByRole('button', { name: 'Undo' }).click()
for (let i = 0; i < 50 && (await doc(part.id)).deleted_at; i++) await dp.waitForTimeout(100)
a = await doc(part.id); b = await doc(full.id)
assert.ok(!a.deleted_at && !b.tags.some(x => x.name === `Flat ${run}`) && !b.note, 'Undo brings it back and takes back what was carried over')
assert.ok(await noSideways(dp))
step('desktop document page: hint, dialog waits for the choice, carried over and trashed, Undo takes it back')

// --- desktop Stack: the hint in the card --------------------------------------------------------------------------------
await dp.goto(`${DOCS}/`)
const stackCard = dp.locator('.stack-card')
await stackCard.locator('.inc-list').waitFor()
assert.ok((await stackCard.locator('.inc-list').innerText()).includes('there also page 3'))
await shot(dp, 'stack-desktop-incomplete')
step('desktop Stack: the hint in the card')

// --- list filter ----------------------------------------------------------------------------------------------------
await dp.goto(`${DOCS}/documents?incomplete=1`)
await dp.locator('.hit, .doc-row, [data-doc-id]').first().waitFor().catch(() => undefined)
const listed = await (await api.get('/api/v1/documents?incomplete=true&limit=500')).json()
assert.ok(listed.items.some(x => x.id === part.id) && !listed.items.some(x => x.id === full.id), 'the filter lists the incomplete one only')
assert.ok((await dp.locator('main').innerText()).includes(`Tenancy agreement ${run} scan`))
await shot(dp, 'documents-desktop-incomplete-filter')
step('list filter "Incomplete scans" lists the incomplete one')

// --- Pixel 7: one line on the Stack, the sheet, "Not incomplete" with Undo -----------------------------------------------
const phone = await signedIn(PIXEL7)
const pp = phone.page
await pp.goto(`${DOCS}/`)
const note = pp.locator('.stack-note')
await note.waitFor()
assert.ok((await note.innerText()).includes('Incomplete scan of'), await note.innerText())
assert.ok(await fixedScreen(pp), 'the Stack stays a fixed screen')
await shot(pp, 'stack-pixel7-incomplete-line')
await note.tap()
const sheet = pp.locator('dialog.sheet-dlg')
await sheet.locator('.inc-list').waitFor()
assert.ok(await noSideways(pp))
await shot(pp, 'stack-pixel7-incomplete-sheet')
await sheet.getByRole('button', { name: 'Trash the incomplete one…' }).tap()
const pdlg = pp.locator('dialog.inc-dlg')
await pdlg.getByText(`Tags: Flat ${run}`).waitFor()
assert.ok(await noSideways(pp))
await shot(pp, 'stack-pixel7-incomplete-dialog')
await pdlg.getByRole('button', { name: 'Cancel' }).tap()
await sheet.getByRole('button', { name: 'Not incomplete' }).tap()
await pp.locator('.toast', { hasText: 'Marked as not incomplete' }).waitFor()
for (let i = 0; i < 50 && (await doc(part.id)).incomplete.length; i++) await pp.waitForTimeout(100)
assert.deepEqual((await doc(part.id)).incomplete, [])
await pp.locator('.toast').getByRole('button', { name: 'Undo' }).tap()
for (let i = 0; i < 50 && !(await doc(part.id)).incomplete.length; i++) await pp.waitForTimeout(100)
assert.equal((await doc(part.id)).incomplete.length, 1, 'Undo shows the hint again')
step('Pixel 7 Stack: one line, the sheet, the dialog fits; "Not incomplete" with Undo')

// --- clean up: both to the trash -------------------------------------------------------------------------------------
for (const id of [part.id, full.id]) await api.delete(`/api/v1/documents/${id}`)
await browser.close()
console.log('incomplete scans e2e: ok')
