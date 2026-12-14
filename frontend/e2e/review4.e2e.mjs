// Fourth review, in the browser against a running Docs (same setup as share.e2e.mjs; only Docs is needed):
// - F1: the upload target is shown at the upload button, the drop zone and in the toast, and goes back to the own
//   space when signing out;
// - Settings › Sources fits a 320 px wide screen (no sideways scrolling);
// - the browser's back button asks before leaving a changed document.
// A shared file Docs would not take is checked in share.e2e.mjs.
//   Run: NODE_PATH=$(npm root -g) node e2e/review4.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const entity = await (await api.post('/api/v1/entities', { data: { name: `Haushalt ${run}` } })).json()

// some content for Settings › Sources: a folder source with a long name, a secret address, own addresses
await api.post('/api/v1/sources', { data: { name: `Scanner im Büro, Erdgeschoss links ${run}`, kind: 'folder', path: '/consume', recursive: true, subfolder_tags: true, tags: ['Eingang'], after: 'move', interval_min: 5, enabled: false } })
await api.post('/api/v1/inbox', { data: { domain: 'docs.example.com', require_sender: true, shared_addresses: ['scanner'], own: {}, allowed: {} } })
await api.post('/api/v1/inbox/senders', { data: { own: ['anna.mustermann-sehr-lang@example.org'], allowed: ['@stadtwerke-musterstadt.de'] } })
await api.post('/api/v1/inbox/secret', { data: { enabled: true, only: false } })

const browser = await chromium.launch()
async function signIn(page) {
  await page.goto(DOCS)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
}

try {
  {
    step('F1: the chosen space is named at the upload button, on the drop zone and in the toast; sign-out resets it')
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 }, locale: 'en' })
    const page = await ctx.newPage()
    await signIn(page)
    await page.waitForSelector('label.upload')
    assert.equal(await page.locator('label.upload .upload-target').count(), 0)  // own space: nothing extra
    await page.goto(`${DOCS}/scan`)  // the scan page (and a document list) offers "Store new documents in"
    assert.ok(entity.id, JSON.stringify(entity))
    await page.locator(`select:has(option[value="${entity.id}"])`).first().selectOption(entity.id)
    await page.locator('label.upload .upload-target').waitFor()
    assert.match(await page.locator('label.upload .upload-target').innerText(), new RegExp(`Haushalt ${run}`))
    // the drop zone (outside the scan page) names it too
    await page.locator('nav a[href="/"]').first().click()
    await page.evaluate(() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'x.txt')); window.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, cancelable: true })) })
    await page.locator('.dropzone .upload-target').waitFor()
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/f1-dropzone.png` })
    await page.evaluate(() => window.dispatchEvent(new DragEvent('dragleave', {})))
    await page.locator('label.upload input[type=file]').setInputFiles({ name: `note-${run}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`Notiz ${run}`) })
    await page.locator('.toast', { hasText: `uploaded to Haushalt ${run}` }).waitFor()
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/f1-toast.png` })
    const docs = await (await api.get('/api/v1/documents', { params: { q: `Notiz ${run}` } })).json()
    assert.equal(docs.items[0]?.space_id, entity.id)
    // never kept beyond the session: not in localStorage
    assert.equal(await page.evaluate(() => localStorage.getItem('docs.target-space')), null)
    // signing out sets it back
    await page.goto(`${DOCS}/settings`)
    await page.getByRole('button', { name: 'Sign out', exact: true }).first().click()
    const ask = page.locator('dialog button', { hasText: /^Sign out$/ })
    if (await ask.count()) await ask.first().click()
    await page.waitForSelector('input[autocomplete=username]')
    assert.equal(await page.evaluate(() => sessionStorage.getItem('docs.target-space')), null)
    await ctx.close()
  }
  {
    step('Settings › Sources fits 320 px (no sideways scrolling)')
    const ctx = await browser.newContext({ ...devices['iPhone SE'], viewport: { width: 320, height: 640 }, locale: 'de' })
    const page = await ctx.newPage()
    await signIn(page)
    await page.waitForSelector('nav.bottom')
    await page.goto(`${DOCS}/settings/sources`)
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(500)
    const over = await page.evaluate(() => {
      // every element of the page that reaches past the right edge (also inside scrolling containers), except the tabs
      // inside the tab strip, which scrolls sideways within itself by design (the strip itself must fit)
      const wide = [...document.querySelectorAll('main *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > document.documentElement.clientWidth + 1 && !e.parentElement?.closest('.settings-tabs') })
      return { scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
        wide: wide.slice(0, 5).map(e => `${e.tagName}.${e.className} ${Math.round(e.getBoundingClientRect().right)}`) }
    })
    if (SHOTS) await page.screenshot({ path: `${SHOTS}/sources-320.png`, fullPage: true })
    assert.ok(over.scroll <= over.client && over.wide.length === 0, `Sources at 320 px is ${over.scroll - over.client} px too wide: ${over.wide.join(', ')}`)
    await ctx.close()
  }
  {
    step('the browser back button asks before leaving a changed document')
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 }, locale: 'en' })
    const page = await ctx.newPage()
    await signIn(page)
    await page.waitForSelector('label.upload')
    const up = await (await api.post('/api/v1/documents/upload', { multipart: { files: { name: `back-${run}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`Zurück ${run}`) } } })).json()
    // inside the app (router navigation), as a person clicks: search, then the document
    await page.fill('form.search input', `back-${run}`)
    await page.press('form.search input', 'Enter')
    await page.locator(`a[href^="/documents/${up.added[0].id}"]`).first().click()
    const title = page.locator('input.field').first()
    await title.waitFor()
    await title.fill(`changed ${run}`)
    await page.goBack()
    const dlg = page.locator('dialog')
    await dlg.waitFor()
    assert.ok(page.url().includes(`/documents/${up.added[0].id}`), `still on the document: ${page.url()}`)
    await dlg.locator('button', { hasText: /cancel|stay/i }).first().click()
    assert.equal(await title.inputValue(), `changed ${run}`)  // the change is still there
    await ctx.close()
  }
  console.log('ok: all fourth-review browser checks passed')
} finally {
  await browser.close()
}
