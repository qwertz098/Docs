// End-to-end check of sharing from an Android phone (Chromium with an emulated Pixel 7, service workers on): a share
// is simulated as the share menu does it – a navigating multipart POST to the manifest's share action from a page in
// scope – for the full app and the intake app, online and offline, signed out and with nobody known on the device;
// closing the share dialog sends nothing; a file Docs would not take is marked in the dialog and never sent. Also the
// folder script: downloaded from Settings › Sources with the link filled in, its folder fields through the intake port.
//
// Needs the built app (`npm run build`), Docs and the intake port running with it, and the pre-installed Playwright:
//   Docs:   DOCS_AUTH=local DOCS_ADMIN_LOGIN=anna DOCS_ADMIN_PASSWORD=anna-secret-pw DOCS_INSECURE_COOKIE=1 DOCS_OCR=off \
//           DOCS_WEB_DIR=frontend/dist DOCS_INBOX_TOKEN=e2e-token DOCS_INTAKE_URL=http://localhost:8856 \
//           uvicorn app.main:create_app --factory --port 8855
//   Intake: DOCS_INBOX_TOKEN=e2e-token DOCS_INTERNAL_URL=http://127.0.0.1:8855 DOCS_WEB_DIR=frontend/dist \
//           DOCS_INTAKE_PORT=8856 python -m app.intake_server
//   Run:    NODE_PATH=$(npm root -g) node e2e/share.e2e.mjs     (DOCS_URL, INTAKE_URL, LOGIN, PASSWORD to change)
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const INTAKE = process.env.INTAKE_URL ?? 'http://localhost:8856'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS  // folder for screenshots (optional)
const run = Date.now().toString(36)

// --- test files (unique per run, so "already stored" never hides a lost share) --------------------------------------
function pdf(text) {
  const content = `BT /F1 12 Tf 72 720 Td (${text}) Tj ET`
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
    `<< /Length ${content.length} >>\nstream\n${content}\nendstream`, '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
  let out = '%PDF-1.4\n'
  const offs = objs.map((o, i) => { const at = out.length; out += `${i + 1} 0 obj\n${o}\nendobj\n`; return at })
  const xref = out.length
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${offs.map(o => `${String(o).padStart(10, '0')} 00000 n \n`).join('')}`
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`
  return { name: `${text}.pdf`, type: 'application/pdf', b64: Buffer.from(out, 'latin1').toString('base64') }
}
const text = (name, body) => ({ name, type: 'text/plain', b64: Buffer.from(body).toString('base64') })

// --- helpers ---------------------------------------------------------------------------------------------------------
/** What the share menu does: a navigating multipart POST to the share action. */
async function share(page, action, { files = [], fields = {} }) {
  await page.evaluate(({ action, files, fields }) => {
    const f = document.createElement('form')
    f.method = 'post'; f.enctype = 'multipart/form-data'; f.action = action
    for (const [k, v] of Object.entries(fields)) { const i = document.createElement('input'); i.type = 'hidden'; i.name = k; i.value = v; f.append(i) }
    if (files.length) {
      const input = document.createElement('input')
      input.type = 'file'; input.name = 'files'; input.multiple = true
      const dt = new DataTransfer()
      for (const x of files) dt.items.add(new File([Uint8Array.from(atob(x.b64), c => c.charCodeAt(0))], x.name, { type: x.type }))
      input.files = dt.files
      f.append(input)
    }
    document.body.append(f)
    f.submit()
  }, { action, files, fields })
}

/** The page is controlled by its service worker (first load installs it, the reload is then served by it). */
async function controlled(page) {
  await page.evaluate(() => navigator.serviceWorker.ready)
  if (!(await page.evaluate(() => !!navigator.serviceWorker.controller))) await page.reload()
  await page.waitForFunction(() => !!navigator.serviceWorker.controller)
}

/** Entries waiting in the queue of this origin (the share handler writes them there). */
const queued = page => page.evaluate(() => new Promise(resolve => {
  const r = indexedDB.open('docs-capture')
  r.onsuccess = () => {
    const db = r.result
    if (!db.objectStoreNames.contains('queue')) { db.close(); resolve([]); return }
    const g = db.transaction('queue').objectStore('queue').getAll()
    g.onsuccess = () => { db.close(); resolve(g.result.map(p => ({ name: p.share?.name, owner: p.owner ?? null, ask: !!p.share?.ask, title: p.title, tags: p.tags }))) }
  }
  r.onerror = () => resolve([])
}))

async function poll(fn, what, ms = 15000) {
  const end = Date.now() + ms
  for (;;) {
    const v = await fn()
    if (v) return v
    if (Date.now() > end) throw new Error(`timed out: ${what}`)
    await new Promise(r => setTimeout(r, 300))
  }
}

const api = await request.newContext({ baseURL: DOCS })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
const docs = async () => (await (await api.get('/api/v1/documents', { params: { limit: 200 } })).json()).items
const docByTitle = title => poll(async () => (await docs()).find(d => d.title === title), `document "${title}" on the stack`)
const me = await (await api.get('/api/v1/me')).json()
const code = (await (await api.get('/api/v1/intake-link')).json()).code

const browser = await chromium.launch()
const errors = []
async function phone() {
  const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'en-US', serviceWorkers: 'allow' })
  const page = await ctx.newPage()
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|net::ERR_INTERNET_DISCONNECTED|ERR_FAILED/.test(m.text())) errors.push(m.text()) })
  page.on('pageerror', e => errors.push(String(e)))
  return { ctx, page }
}
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: `${SHOTS}/${name}.png` }) }
const step = s => console.log(`- ${s}`)

try {
  // ===== full app ====================================================================================================
  {
    const { ctx, page } = await phone()
    await page.goto(DOCS)
    await page.fill('input[autocomplete=username]', LOGIN)
    await page.fill('input[autocomplete=current-password]', PASSWORD)
    await page.click('button.primary')
    await page.waitForSelector('nav.bottom')
    await controlled(page)
    const manifest = await (await page.request.get(`${DOCS}/manifest.webmanifest`)).json()
    assert.equal(manifest.share_target.action, '/share')
    assert.ok(manifest.share_target.params.files[0].accept.includes('application/vnd.openxmlformats-officedocument.wordprocessingml.document'))
    const dlg = page.locator('dialog.share-in')

    step('app online: shared PDF waits for the dialog, then goes up with title and tag')
    const a = pdf(`share-online-${run}`)
    await share(page, '/share', { files: [a], fields: { title: 'Shared online' } })
    await dlg.waitFor()
    assert.deepEqual((await queued(page)).map(p => [p.name, p.owner, p.ask]), [[a.name, me.id, true]])
    await dlg.locator('input').first().fill(`Bank letter ${run}`)
    await dlg.locator('input').nth(1).fill('Bank')
    await shot(page, 'app-dialog')
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await docByTitle(`Bank letter ${run}`)
    // the document is there a moment before its tag (two steps on the server)
    const d1 = await poll(async () => (await docs()).find(d => d.title === `Bank letter ${run}` && d.tags.some(t => t.name === 'Bank')), 'tag from the dialog')
    assert.equal(new URL(page.url()).search, '', 'the ?shared parameter is removed')
    await poll(async () => (await queued(page)).length === 0, 'queue empty')

    step('app offline: queued, dialog anyway, goes up after reconnect')
    await ctx.setOffline(true)
    const b = pdf(`share-offline-${run}`)
    await share(page, '/share', { files: [b] })
    await dlg.waitFor()
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await poll(async () => (await queued(page)).some(p => p.name === b.name && !p.ask), 'offline share waits')
    await page.waitForSelector('.offline-banner')
    await shot(page, 'app-offline')
    assert.ok(!(await docs()).some(d => d.title === `share-offline-${run}`))
    await ctx.setOffline(false)
    await page.evaluate(() => window.dispatchEvent(new Event('online')))
    await docByTitle(`share-offline-${run}`)
    await poll(async () => (await queued(page)).length === 0, 'queue empty after reconnect')

    step('app: closing the dialog sends nothing; the share waits unsent until "Send" in Waiting scans')
    {
      const k = pdf(`share-kept-${run}`)
      await share(page, '/share', { files: [k] })
      await dlg.waitFor()
      await page.keyboard.press('Escape')
      await dlg.waitFor({ state: 'detached' })
      await poll(async () => (await queued(page)).some(p => p.name === k.name && p.ask), 'kept unsent')
      await page.evaluate(() => window.dispatchEvent(new Event('online')))  // a flush must not take it
      await new Promise(r => setTimeout(r, 1500))
      assert.ok(!(await docs()).some(d => d.title === `share-kept-${run}`), 'not sent by closing')
      await page.reload()
      await page.waitForSelector('nav.bottom')
      assert.equal(await dlg.count(), 0, 'the dialog does not come back')
      await page.click('nav.bottom a.scan')
      const item = page.locator('.waiting-list li', { hasText: k.name })
      await item.getByText('Shared – not sent yet.').waitFor()
      await shot(page, 'app-kept')
      await item.getByRole('button', { name: 'Send', exact: true }).click()
      await docByTitle(`share-kept-${run}`)
      await page.click('nav.bottom a[href="/"]')
    }

    step('app: shared text and link become a note')
    await share(page, '/share', { fields: { title: `Note ${run}`, text: `Parcel ${run} at the post office`, url: 'https://example.org/parcel' } })
    await dlg.waitFor()
    await dlg.getByRole('button', { name: 'Send as it is' }).click()
    const note = await docByTitle(`Note ${run}`)
    assert.equal(note.files?.[0]?.content_type ?? 'text/plain', 'text/plain')

    step('app: a shared file Docs would not take is marked in the dialog and never sent; the others go up')
    {
      const ok = pdf(`share-mixed-${run}`)
      const bad = { name: `tool-${run}.exe`, type: 'application/x-msdownload', b64: Buffer.from('MZ\x90\x00').toString('base64') }
      await share(page, '/share', { files: [ok, bad] })
      await dlg.waitFor()
      const marked = dlg.locator('li', { hasText: bad.name })
      await marked.getByText('a type Docs does not take – will not be sent').waitFor()
      assert.equal(await dlg.locator('li', { hasText: ok.name }).locator('.warn-text').count(), 0, 'the PDF is not marked')
      await shot(page, 'app-refused')
      await dlg.getByRole('button', { name: 'Send', exact: true }).click()
      await docByTitle(`share-mixed-${run}`)
      await poll(async () => (await queued(page)).length === 0, 'the refused file is deleted from the phone, not kept')
      assert.ok(!(await docs()).some(d => d.title.startsWith(`tool-${run}`)), 'the refused file never went up')
    }

    step('app: a form on another web site posting to /share is not taken as a share')
    {
      // another web site (with the browser's default referrer policy)
      const other = await ctx.newPage()
      await other.route('http://other-site.test/**', r => r.fulfill({ contentType: 'text/html', body: '<!doctype html><title>other</title>' }))
      await other.goto('http://other-site.test/')
      const x = pdf(`cross-site-${run}`)
      await share(other, `${DOCS}/share`, { files: [x] })
      await other.waitForURL(u => u.origin === new URL(DOCS).origin)
      await other.waitForLoadState('networkidle')
      assert.ok(!(await queued(page)).some(p => p.name === x.name), 'not queued')
      assert.ok(!(await docs()).some(d => d.title === `cross-site-${run}`), 'not stored (SameSite session)')
      await other.close()
    }

    step('app signed out (session ended): waits, sign-in, dialog, goes up under the same person')
    await page.evaluate(() => fetch('/api/v1/auth/logout', { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' } }))
    const c = pdf(`share-signedout-${run}`)
    await share(page, '/share', { files: [c] })
    await page.waitForSelector('.auth-card .note')
    assert.match(await page.textContent('.auth-card .note'), /wait on this device/)
    assert.deepEqual((await queued(page)).map(p => [p.name, p.owner]), [[c.name, me.id]])
    await shot(page, 'app-signin')
    await page.fill('input[autocomplete=username]', LOGIN)
    await page.fill('input[autocomplete=current-password]', PASSWORD)
    await page.click('button.primary')
    await dlg.waitFor()
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await docByTitle(`share-signedout-${run}`)

    step('app with nobody known on the device: the next person to sign in is asked')
    await page.evaluate(async () => {
      localStorage.removeItem('docs.owner')
      await new Promise(res => { const r = indexedDB.open('docs-capture'); r.onsuccess = () => { const t = r.result.transaction('meta', 'readwrite'); t.objectStore('meta').delete('owner'); t.oncomplete = () => { r.result.close(); res() } } })
      await fetch('/api/v1/auth/logout', { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    })
    const e = pdf(`share-unclaimed-${run}`)
    await share(page, '/share', { files: [e] })
    await page.waitForSelector('.auth-card')
    assert.deepEqual((await queued(page)).map(p => [p.name, p.owner]), [[e.name, null]])
    await page.fill('input[autocomplete=username]', LOGIN)
    await page.fill('input[autocomplete=current-password]', PASSWORD)
    await page.click('button.primary')
    const claim = page.locator('dialog.ask')
    await claim.waitFor()
    assert.match(await claim.textContent(), /arrived while nobody was signed in/)
    await shot(page, 'app-claim')
    await claim.getByRole('button', { name: /^Yes, mine/ }).click()
    await dlg.waitFor()
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await docByTitle(`share-unclaimed-${run}`)
    await ctx.close()
  }

  // ===== intake app ==================================================================================================
  {
    const { ctx, page } = await phone()
    const base = `${INTAKE}/i/${code}`
    await page.goto(base)
    await page.waitForSelector('.intake')
    await controlled(page)
    const manifest = await (await page.request.get(`${base}/manifest.webmanifest`)).json()
    assert.equal(manifest.share_target.action, `/i/${code}/share`)

    step('intake app online: queued by its service worker, sent by the page')
    const idlg = page.locator('dialog.share-in')
    const f = pdf(`intake-online-${run}`)
    await share(page, `/i/${code}/share`, { files: [f] })
    await page.waitForURL(u => u.pathname === `/i/${code}`)
    await idlg.waitFor()
    assert.deepEqual((await queued(page)).map(p => [p.name, p.ask]), [[f.name, true]])
    // the colour scheme is there: an opaque dialog, a page that is not plain white, borders on the tiles
    const looks = () => page.evaluate(() => ({ scheme: document.documentElement.dataset.theme, dialog: getComputedStyle(document.querySelector('dialog.share-in')).backgroundColor, tile: getComputedStyle(document.querySelector('.scan-tile')).borderTopStyle, text: getComputedStyle(document.body).getPropertyValue('--accent').trim() }))
    const online = await looks()
    assert.ok(online.scheme && online.text, `intake app: colour scheme ${JSON.stringify(online)}`)
    assert.ok(!/rgba\(.*, 0\)|transparent/.test(online.dialog) && online.tile === 'solid', `intake app: ${JSON.stringify(online)}`)
    await shot(page, 'intake-dialog')
    await idlg.getByRole('button', { name: 'Send', exact: true }).click()
    await docByTitle(`intake-online-${run}`)
    await poll(async () => (await queued(page)).length === 0, 'intake queue empty')

    step('intake app offline: page from the cache, share waits, goes up when back')
    await ctx.setOffline(true)
    const g = pdf(`intake-offline-${run}`)
    await share(page, `/i/${code}/share`, { files: [g] })
    await page.waitForSelector('.intake')
    await idlg.waitFor()
    assert.deepEqual(await looks(), online, 'intake app offline: the same colours from the cache')
    await idlg.getByRole('button', { name: 'Send', exact: true }).click()
    await poll(async () => (await queued(page)).some(p => p.name === g.name && !p.ask), 'intake share waits offline')
    await shot(page, 'intake-offline')
    assert.ok(!(await docs()).some(d => d.title === `intake-offline-${run}`))
    await ctx.setOffline(false)
    await page.evaluate(() => window.dispatchEvent(new Event('online')))
    await docByTitle(`intake-offline-${run}`)

    step('intake app: closing sends nothing; Delete in Waiting scans removes it from the phone')
    const k = pdf(`intake-kept-${run}`)
    await share(page, `/i/${code}/share`, { files: [k] })
    await idlg.waitFor()
    await page.keyboard.press('Escape')
    await idlg.waitFor({ state: 'detached' })
    const item = page.locator('.waiting-list li', { hasText: k.name })
    await item.getByText('Shared – not sent yet.').waitFor()
    await item.getByRole('button', { name: 'Delete' }).click()
    await page.locator('dialog.ask').getByRole('button', { name: 'Delete' }).click()
    await poll(async () => (await queued(page)).length === 0, 'deleted from the phone')
    assert.ok(!(await docs()).some(d => d.title === `intake-kept-${run}`), 'never sent')
    await ctx.close()
  }

  step('intake port without the service worker: the server takes the share (fallback)')
  {
    const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'en-US', serviceWorkers: 'block' })
    const page = await ctx.newPage()
    await page.goto(`${INTAKE}/i/${code}`)
    const h = pdf(`intake-fallback-${run}`)
    await share(page, `/i/${code}/share`, { files: [h], fields: { title: `Fallback ${run}` } })
    await page.waitForURL(u => u.pathname === `/i/${code}`)
    await docByTitle(`Fallback ${run}`)
    await ctx.close()
  }

  step('main app without the service worker: /share fallback stores for the signed-in person')
  {
    const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'en-US', serviceWorkers: 'block' })
    const page = await ctx.newPage()
    await page.goto(DOCS)
    await page.fill('input[autocomplete=username]', LOGIN)
    await page.fill('input[autocomplete=current-password]', PASSWORD)
    await page.click('button.primary')
    await page.waitForSelector('nav.bottom')
    await share(page, '/share', { files: [text(`fallback-${run}.txt`, `fallback ${run}`)], fields: { title: `App fallback ${run}` } })
    await docByTitle(`App fallback ${run}`)
    await ctx.close()
  }
  step('folder script: Settings › Sources downloads it with the link filled in; its fields reach Docs through the intake port')
  {
    const ctx = await browser.newContext({ locale: 'en-US', acceptDownloads: true })
    const page = await ctx.newPage()
    await page.goto(DOCS)
    await page.fill('input[autocomplete=username]', LOGIN)
    await page.fill('input[autocomplete=current-password]', PASSWORD)
    await page.click('button.primary')
    await page.waitForLoadState('networkidle')
    await page.goto(`${DOCS}/settings/sources`)
    const link = (await (await api.get('/api/v1/intake-link')).json()).link
    for (const [label, file] of [['Windows (.bat)', 'docs-send.bat'], ['Linux/macOS (.sh)', 'docs-send.sh']]) {
      const [dl] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: label }).click()])
      assert.equal(dl.suggestedFilename(), file)
      const body = Buffer.concat(await (async () => { const out = []; for await (const c of await dl.createReadStream()) out.push(c); return out })()).toString('utf8')
      if (file.endsWith('.bat')) {
        assert.ok(body.includes(`\r\nset "DOCS_URL=${link}"\r\n`), 'the link in the DOCS_URL line')
        assert.equal(body.replace(/\r\n/g, '').search(/[\r\n]/), -1, 'CRLF only')
      } else {
        assert.ok(body.startsWith('#!/bin/sh\n') && body.includes(`\nDOCS_URL='${link}'\n`) && !body.includes('\r'))
      }
    }
    await shot(page, 'folder-script')
    await ctx.close()
    const r = await api.post(`${INTAKE}/i/${code}`, { multipart: {
      files: { name: `folder-${run}.txt`, mimeType: 'text/plain', buffer: Buffer.from(`folder script ${run}`) },
      folder: `Stadtwerke ${run}/Strom`, levels: 'korrespondent' } })
    assert.equal(r.status(), 200)
    const j = await r.json()
    assert.equal(j.accepted, 1)
    assert.deepEqual(j.warnings, [])
    const d = await docByTitle(`folder-${run}`)
    assert.equal(d.correspondent, `Stadtwerke ${run}`)
    assert.deepEqual(d.tags.map(x => x.name), ['Strom'])
  }

  assert.deepEqual(errors, [], 'no errors in the console (CSP, scripts)')
  console.log('ok: all share checks passed')
} finally {
  await browser.close()
  await api.dispose()
}
