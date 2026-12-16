// Screenshots of the page tools, forms and the export folder for the README and the help, taken from the demo build
// (data in the browser) at device scale 2, English UI with the German example content – like docs/screenshots/.
//
//   VITE_DEMO=1 npx vite build            # dist-demo/
//   NODE_PATH=$(npm root -g) node e2e/screenshots.mjs [out folder, default ../docs/screenshots]
//
// The help shows some of them too: copy pages-arrange, merge-pages, form-fill and export-folder to public/help/.
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'
const { chromium, devices } = createRequire(import.meta.url)('playwright')

const ROOT = new URL('../dist-demo/', import.meta.url).pathname
const OUT = path.resolve(process.argv[2] ?? new URL('../../docs/screenshots/', import.meta.url).pathname)
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json',
  '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' }
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname))
  const file = p.startsWith(ROOT) && fs.existsSync(p) && fs.statSync(p).isFile() ? p : path.join(ROOT, 'index.html')
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream' })
  fs.createReadStream(file).pipe(res)
}).listen(0)
const BASE = `http://127.0.0.1:${server.address().port}/`
fs.mkdirSync(OUT, { recursive: true })

const browser = await chromium.launch()
const open = async (opts = {}) => {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2, locale: 'en-US', ...opts })
  const page = await ctx.newPage()
  await page.goto(BASE)
  await page.evaluate(() => localStorage.setItem('docs.lang', 'en'))
  return page
}
const go = async (page, hash) => { await page.goto(`${BASE}#${hash}`); await page.waitForLoadState('networkidle') }
const shot = async (page, name, el) => {
  await page.waitForTimeout(300)
  await (el ?? page).screenshot({ path: path.join(OUT, `${name}.png`) })
  console.log(`- ${name}.png`)
}
const docId = async (page, title) => page.evaluate(async t => {
  for (const q of ['status=inbox', 'all=1', '']) {
    const r = await fetch(`/api/v1/documents?limit=500&${q}`)
    const hit = (await r.json()).items?.find(x => x.title === t)
    if (hit) return hit.id
  }
  throw new Error(`no demo document ${t}`)
}, title)

const page = await open()

// 1. Pages: arranged – one page moved, one left out, the blank back offered
await go(page, '/documents')
const lease = await docId(page, 'Mietvertrag Wohnung')
await go(page, `/documents/${lease}`)
await page.getByRole('button', { name: /Pages/ }).click()
const board = page.locator('dialog.pages-dlg')
await board.locator('[data-testid=page-tile]').nth(4).waitFor()
await board.getByRole('button', { name: 'Move Page 3 one place earlier' }).click()
await board.getByRole('button', { name: 'Leave out Page 4' }).click()
await shot(page, 'pages-arrange')
await board.getByRole('button', { name: 'Close' }).click()
await page.locator('dialog.ask').getByRole('button', { name: 'Discard' }).click()  // closing with changes asks first

// 2. Merge, page by page, with what becomes of the documents
await go(page, '/documents?all=1')
for (const t of ['Mietvertrag Wohnung', 'Mietvertrag Wohnung (Scan)']) {
  await page.locator('.tile-wrap', { hasText: t }).first().locator('.tile-check input').click()
}
await page.locator('.batch-bar').getByRole('button', { name: /Merge/ }).click()
const mg = page.locator('dialog.merge-dlg')
await mg.getByTestId('merge-by-pages').click()
await mg.locator('[data-testid=page-tile]').nth(3).waitFor()
await mg.getByRole('button', { name: 'Leave out Page 5' }).click()
await mg.locator('.merge-keep').scrollIntoViewIfNeeded()
await shot(page, 'merge-pages')
await mg.getByRole('button', { name: 'Cancel' }).click()
await page.locator('dialog.ask').getByRole('button', { name: 'Discard' }).click()

// 3. A form filled in
const form = await docId(page, 'Antrag auf Kostenerstattung')
await go(page, `/documents/${form}`)
await page.getByTestId('fill-form').click()
const fd = page.locator('dialog.form-dlg')
await fd.getByLabel('Name, Vorname').fill('Mustermann, Erika')
await fd.getByLabel('Versichertennummer').fill('A123456789')
await fd.getByLabel('Art der Leistung').selectOption('Brille')
await fd.getByLabel('IBAN für die Erstattung').fill('DE02 1203 0000 0000 2020 51')
await fd.getByLabel('Zusatzversicherung vorhanden').check()
await fd.getByLabel('IBAN für die Erstattung').focus()  // its box on the page stands out
await fd.getByTestId('form-page').locator('img').evaluate(i => i.complete || new Promise(r => { i.onload = r }))
await shot(page, 'form-fill')
await fd.getByRole('button', { name: 'Cancel' }).click()
await page.locator('dialog.ask').getByRole('button', { name: 'Discard' }).click()

// 4. Administration › Backup: the export folder (and the page as a whole)
await go(page, '/admin/backup')
const exf = page.getByTestId('export-folder')
await exf.waitFor()
await exf.getByLabel(/Searchable PDF of every document/).check()
await exf.getByRole('button', { name: 'Save' }).click()  // "Export now" uses the saved settings
await page.locator('.toast', { hasText: 'Saved' }).waitFor()
await exf.getByRole('button', { name: 'Export now' }).click()
await page.locator('.toast', { hasText: 'Export folder up to date' }).waitFor()
await page.locator('.toast button[aria-label]').first().click().catch(() => undefined)
await exf.scrollIntoViewIfNeeded()
await shot(page, 'export-folder', exf)
await page.evaluate(() => window.scrollTo(0, 0))
await shot(page, 'settings-backup')

// 5. Settings › Filing › Paper: ASN sheets
await go(page, '/settings/filing')
await page.getByRole('tab', { name: /Paper/ }).click()
const asn = page.locator('.card', { hasText: 'ASN sheets' })
await asn.waitFor()
await asn.scrollIntoViewIfNeeded()
await shot(page, 'asn-sheets', asn)

// 6. Phone: arranging pages by the ⠿ handle
const phone = await open({ ...devices['Pixel 7'] })
await go(phone, '/documents')
await go(phone, `/documents/${await docId(phone, 'Mietvertrag Wohnung')}`)
await phone.getByTestId('doc-actions').tap(); await phone.getByTestId('doc-sheet').getByRole('button', { name: /Pages/ }).tap()
await phone.locator('dialog.pages-dlg [data-testid=page-tile]').nth(2).waitFor()
await phone.locator('dialog.pages-dlg').getByRole('button', { name: 'Leave out Page 5' }).tap()
await shot(phone, 'pages-phone')

await browser.close()
server.close()
