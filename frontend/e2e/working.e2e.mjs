// The working version in the browser (owner 2026-12-16: „Dann umschaltbar am desktop“, „in einstelung viewer
// wählbar“, „eine abschliessende Arbeitsversion … und das original voll im hintergrund“):
// - a scan gets a working version with a text layer (made now with document.working_make instead of waiting for the
//   background job); the original stays byte for byte;
// - Settings › "Show documents at the desktop": page pictures (default) or the browser's PDF viewer;
// - with the PDF viewer chosen the document page shows the working version in a frame that takes most of the width and
//   (almost) the whole height; the large view too; "Download" gives the working version, "Original" the file;
// - under Files: the working version with what it holds; on a phone the page pictures stay.
// Needs Docs with Tesseract (DOCS_OCR=tesseract).
//   Run: NODE_PATH=$(npm root -g) node e2e/working.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder)
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }
const sha = b => crypto.createHash('sha256').update(b).digest('hex')

const browser = await chromium.launch({ channel: 'chromium' })  // the full browser: its PDF viewer shows the frame (the headless shell has none)

/** A scan as scanners make it: one JPEG picture as the page, no text. The picture is a rendered letter. */
async function scanPdf(lines) {
  const p = await browser.newPage({ viewport: { width: 620, height: 877 } })
  await p.setContent(`<body style="margin:60px;font:22px serif;background:#fff">${lines.map(l => `<p>${l}</p>`).join('')}</body>`)
  const jpg = await p.screenshot({ type: 'jpeg', quality: 85 })
  await p.close()
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /XObject << /Im0 5 0 R >> >> >>']
  const content = 'q 595 0 0 842 0 0 cm /Im0 Do Q'
  objs.push(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`)
  let out = Buffer.from('%PDF-1.4\n', 'latin1')
  const offs = []
  const add = b => { out = Buffer.concat([out, typeof b === 'string' ? Buffer.from(b, 'latin1') : b]) }
  objs.forEach((o, i) => { offs.push(out.length); add(`${i + 1} 0 obj\n${o}\nendobj\n`) })
  offs.push(out.length)
  add(`5 0 obj\n<< /Type /XObject /Subtype /Image /Width 620 /Height 877 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpg.length} >>\nstream\n`)
  add(jpg); add('\nendstream\nendobj\n')
  const xref = out.length
  add(`xref\n0 6\n0000000000 65535 f \n${offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')}`)
  add(`trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`)
  return out
}

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const scan = await scanPdf(['Stadtwerke Nordheim', 'Stromrechnung Dezember', 'Betrag 84,20 EUR', `Kunde ${Date.now().toString(36)}`])
const up = await api.post('/api/v1/documents/upload', { multipart: { files: { name: 'strom.pdf', mimeType: 'application/pdf', buffer: scan } }, timeout: 180_000 })
assert.equal(up.status(), 200, await up.text())
const d = (await up.json()).added[0]
const made = await (await api.post(`/api/v1/documents/${d.id}/working`, { timeout: 180_000 })).json()
assert.equal(made.state, 'ready', JSON.stringify(made))
assert.deepEqual(made.pages_with_text_layer, [1])
const wpdf = await (await api.get(`/api/v1/documents/${d.id}/working.pdf`)).body()
assert.ok(wpdf.subarray(0, 5).toString() === '%PDF-' && wpdf.length > scan.length / 2, 'the working version is a PDF')
assert.equal(sha(await (await api.get(`/api/v1/documents/${d.id}/original`)).body()), sha(scan), 'the original stays byte for byte')
step('a scan got its working version with a text layer on page 1; the original is unchanged')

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

// --- desktop: the choice in the settings ------------------------------------------------------------------------------
const { ctx, page } = await signedIn({ viewport: { width: 1440, height: 900 }, hasTouch: false })
await page.goto(`${DOCS}/documents/${d.id}`)
await page.locator('.doc .pages-col img').first().waitFor()
assert.equal(await page.getByTestId('pdf-frame').count(), 0, 'page pictures by default')
await page.getByTestId('working-file').waitFor()
assert.match(await page.getByTestId('working-file').textContent(), /text layer on pages 1/)
const dl = page.getByTestId('download-working')
assert.match(await dl.getAttribute('href'), /working\.pdf\?download=1$/)
await page.getByRole('link', { name: 'Original', exact: true }).waitFor()
step('default: page pictures; "Download" is the working version, "Original" beside it; Files names what the working version holds')

await page.goto(`${DOCS}/settings`)
const choice = page.getByTestId('viewer-setting')
await choice.waitFor()
assert.equal(await choice.inputValue(), 'pictures')
await choice.selectOption('pdf')
await shot(page, 'settings-viewer')
await page.goto(`${DOCS}/documents/${d.id}`)
const frame = page.getByTestId('pdf-frame')
await frame.waitFor()
const box = await frame.locator('iframe').boundingBox()
assert.ok(box.height >= 900 - 200, `the viewer takes (almost) the whole height: ${JSON.stringify(box)}`)
const area = await page.locator('.doc').boundingBox()
assert.ok(box.width >= area.width * 0.55, `and more than half of the document's width: ${JSON.stringify({ box, area })}`)
const src = await frame.locator('iframe').getAttribute('src')
assert.match(src, /\/working\.pdf\?v=.*#navpanes=0&view=FitH$/)
const shown = await page.request.get(new URL(src.split('#')[0], DOCS).toString())
assert.equal(shown.headers()['x-docs-working'], 'ready')
assert.match(shown.headers()['content-disposition'], /^inline/)
assert.ok((await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)), 'no sideways scrolling')
await shot(page, 'document-desktop-pdf-viewer')
step('Settings › "Show documents at the desktop" → PDF viewer: the document page shows the working version inline, (almost) full height')

// a document without pages (a text file) keeps its view
const note = await api.post('/api/v1/documents/upload', { multipart: { files: { name: 'notiz.txt', mimeType: 'text/plain', buffer: Buffer.from(`Nur eine Notiz ${Date.now()}`) } } })
const nid = (await note.json()).added[0].id
await page.goto(`${DOCS}/documents/${nid}`)
await page.locator('.doc').waitFor()
await page.waitForTimeout(300)
assert.equal(await page.getByTestId('pdf-frame').count(), 0, 'a text file has no working version: no PDF frame')
step('a text file keeps its view (no working version)')
await ctx.close()

// --- phone: always the page pictures -----------------------------------------------------------------------------------
const phone = await signedIn({ ...devices['Pixel 7'], hasTouch: true })
await phone.page.evaluate(() => localStorage.setItem('docs.pdf-viewer', '1'))
await phone.page.goto(`${DOCS}/documents/${d.id}`)
await phone.page.locator('.doc .pages-col img').first().waitFor()
assert.equal(await phone.page.getByTestId('pdf-frame').count(), 0, 'phones keep the page pictures')
step('phone: the page pictures stay, also with the PDF viewer chosen')
await phone.ctx.close()

await browser.close()
console.log('working version e2e: all passed')
