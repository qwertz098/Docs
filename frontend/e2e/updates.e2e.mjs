// Safe updates and the open points of the Paperless comparison, in the browser against a running Docs:
// - "What's new" shows once after an update and stays away once closed (also after a reload);
// - Administration › Backup names the last database update and the backup set made before it;
// - the document page lists the file versions (date, size, checksum, who, current marked) and stores a new version;
// - "Send by mail" from a document and from a selection of the list (the server sends over SMTP, the history names the
//   recipient);
// - a workflow with the trigger "changed" in the editor, and it runs when the type changes;
// - desktop Chrome on a touch screen: a sideways swipe on the Stack does not go back in the browser history (it went to
//   about:blank); the Stack takes no sideways pan.
// Same setup as share.e2e.mjs (Docs on the built app), plus an SMTP sink and a database that ran an older version:
//   Docs:  DOCS_AUTH=local DOCS_ADMIN_LOGIN=anna DOCS_ADMIN_PASSWORD=anna-secret-pw DOCS_INSECURE_COOKIE=1 DOCS_OCR=off \
//          DOCS_WEB_DIR=frontend/dist DOCS_SMTP_HOST=127.0.0.1 DOCS_SMTP_PORT=8972 DOCS_SMTP_STARTTLS=0 \
//          uvicorn app.main:create_app --factory --port 8971
//          (once before: an "update" – the setting `versions` with "first": "0.0.0" and `last_update`, see UPDATED below)
//   SMTP:  python -m aiosmtpd -n -l 127.0.0.1:8972 > smtp.log      (SMTP_LOG=smtp.log to check the mail itself)
//   Run:   NODE_PATH=$(npm root -g) node e2e/updates.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD; SHOTS: a folder;
//          CHROME: the browser; default /usr/bin/google-chrome when it exists, else Playwright's headless shell)
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8971'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
const upload = async (name, body) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(body) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}

// The history swipe exists only in the real browser (headless or not), not in Playwright's headless shell, which would
// pass without the fix: Chrome itself when it is there.
const CHROME = process.env.CHROME ?? (fs.existsSync('/usr/bin/google-chrome') ? '/usr/bin/google-chrome' : '')
const launch = CHROME ? { executablePath: CHROME } : {}
if (!CHROME) console.log('  (no Chrome at /usr/bin/google-chrome: the swipe check runs in the headless shell and proves little)')
const browser = await chromium.launch(launch)
async function signIn(page) {
  await page.goto(DOCS)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.locator('main.main').waitFor()
}

try {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 }, locale: 'en' })
  const page = await ctx.newPage()
  {
    step('"What\'s new" once after the update, closed for good')
    const before = await (await api.get('/api/v1/whats-new')).json()
    await signIn(page)
    if (before.show) {
      const dlg = page.locator('[data-testid=whats-new]')
      await dlg.waitFor()
      assert.match(await dlg.innerText(), /What's new in Docs/)
      assert.match(await dlg.innerText(), /File versions on the document page/)
      await shot(page, 'whats-new')
      await dlg.getByRole('button', { name: 'Got it' }).click()
      await dlg.waitFor({ state: 'detached' })
    } else console.log('  (this installation shows no "What\'s new": start it on a database that ran an older version)')
    await page.reload()
    await page.locator('nav').first().waitFor()
    await page.waitForTimeout(800)
    assert.equal(await page.locator('[data-testid=whats-new]').count(), 0)
    assert.equal((await (await api.get('/api/v1/whats-new')).json()).show, false)
  }
  {
    step('Administration › Backup names the last database update')
    const info = await (await api.get('/api/v1/info')).json()
    await page.goto(`${DOCS}/admin/backup`)
    if (info.last_update) {
      const line = page.locator('[data-testid=last-update]')
      await line.waitFor()
      assert.match(await line.innerText(), new RegExp(`schema ${info.last_update.from} → ${info.last_update.to}`))
    } else console.log('  (no update recorded on this database)')
  }
  let doc
  {
    step('file versions on the document page: list, current one, a new version')
    doc = await upload(`brief-${run}.txt`, `Brief Fassung eins ${run}`)
    await page.goto(`${DOCS}/documents/${doc.id}`)
    const box = page.locator('[data-testid=versions]')
    await box.waitFor()
    assert.equal(await box.locator('li[data-version]').count(), 1)
    assert.match(await box.innerText(), /Version 1/)
    assert.match(await box.innerText(), /current/)
    await box.locator('input[type=file]').setInputFiles({ name: `brief-${run}-2.txt`, mimeType: 'text/plain', buffer: Buffer.from(`Brief Fassung zwei ${run}`) })
    await page.locator('.toast', { hasText: 'New version stored' }).waitFor()
    await box.locator('li[data-version="2"]').waitFor()
    const first = box.locator('li[data-version]').first()
    assert.equal(await first.getAttribute('data-version'), '2')  // newest first, marked current
    assert.match(await first.innerText(), /current/)
    assert.match(await first.innerText(), new RegExp(LOGIN))
    assert.equal(await box.locator('li[data-version="1"] .chip').count(), 0)
    const v1 = await box.locator('li[data-version="1"] a[title=Download]').getAttribute('href')
    assert.equal(await (await api.get(v1)).text(), `Brief Fassung eins ${run}`)
    await shot(page, 'versions')
  }
  {
    step('send by mail from the document page')
    await page.getByRole('button', { name: /Send by mail/ }).first().click()
    const dlg = page.locator('dialog[open]')
    await dlg.locator('input[inputmode=email]').fill(`steuer-${run}@example.net`)
    await dlg.locator('label', { hasText: 'read text' }).locator('input').check()
    await shot(page, 'send-mail')
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await page.locator('.toast', { hasText: `steuer-${run}@example.net` }).waitFor()
    const hist = (await (await api.get('/api/v1/audit', { params: { document_id: doc.id } })).json()).items
    assert.deepEqual(hist.find(h => h.action === 'send_mail')?.detail.to, [`steuer-${run}@example.net`])
    if (process.env.SMTP_LOG) {
      await page.waitForTimeout(500)
      const log = fs.readFileSync(process.env.SMTP_LOG, 'utf8')
      assert.ok(log.includes(`steuer-${run}@example.net`) && log.includes(`brief-${run}-2.txt`), 'the mail reached the SMTP server with the current version')
    }
  }
  {
    step('send by mail from a selection of the list')
    const other = await upload(`zettel-${run}.txt`, `Zettel ${run}`)
    await page.goto(`${DOCS}/documents?q=${run}`)
    const tile = page.locator('.grid > *', { hasText: `zettel-${run}` }).first()
    await tile.waitFor()
    await tile.locator('input[type=checkbox], [role=checkbox]').first().click()
    const bar = page.locator('.batch-bar')
    await bar.waitFor()
    await bar.getByRole('button', { name: /Send by mail/ }).click()
    const dlg = page.locator('dialog[open]')
    assert.match(await dlg.innerText(), /Send 1 document by mail/)
    await dlg.locator('input[inputmode=email]').fill(`buero-${run}@example.net`)
    await dlg.getByRole('button', { name: 'Send', exact: true }).click()
    await page.locator('.toast', { hasText: `buero-${run}@example.net` }).waitFor()
    const hist = (await (await api.get('/api/v1/audit', { params: { document_id: other.id } })).json()).items
    assert.ok(hist.some(h => h.action === 'send_mail'))
  }
  {
    step('workflow trigger "changed" in the editor; it runs when the type changes')
    const wf = await (await api.post('/api/v1/workflows', { data: { name: `Typ ${run}`, trigger: { type: 'changed', fields: ['doc_type'] }, actions: [{ type: 'add_tags', tags: [`typ-${run}`] }] } })).json()
    await page.goto(`${DOCS}/settings/workflows`)
    await page.locator('fieldset.card').first().waitFor()
    const index = await page.locator('fieldset.card').evaluateAll((els, name) => els.findIndex(el => [...el.querySelectorAll('input')].some(i => i.value === name)), `Typ ${run}`)
    assert.ok(index >= 0, 'the workflow is in the list')
    const card = page.locator('fieldset.card').nth(index)
    assert.equal(await card.locator('select[aria-label=When]').inputValue(), 'changed')
    assert.ok(await card.locator('label.chip', { hasText: 'Type' }).locator('input').isChecked())
    assert.ok(!(await card.locator('label.chip', { hasText: 'Tags' }).locator('input').isChecked()))
    await card.scrollIntoViewIfNeeded()
    await shot(page, 'workflow-changed')
    await api.patch(`/api/v1/documents/${doc.id}`, { data: { title: `Neu ${run}` } })
    assert.ok(!(await (await api.get(`/api/v1/documents/${doc.id}`)).json()).tags.some(t => t.name === `typ-${run}`))
    await api.patch(`/api/v1/documents/${doc.id}`, { data: { doc_type: 'letter' } })
    assert.ok((await (await api.get(`/api/v1/documents/${doc.id}`)).json()).tags.some(t => t.name === `typ-${run}`))
    await api.delete(`/api/v1/workflows/${wf.id}`)
  }
  await ctx.close()
  {
    step('desktop Chrome on a touch screen: a sideways swipe on the Stack stays on the Stack')
    await upload(`stapel-${run}.txt`, `Stapel ${run}`)
    for (const viewport of [{ width: 1280, height: 860 }, { width: 640, height: 820 }]) {  // the wide card, and the narrow one in a small window
      const tctx = await browser.newContext({ viewport, hasTouch: true, locale: 'en' })
      const tp = await tctx.newPage()
      await signIn(tp)
      await tp.goto('about:blank')
      await tp.goto(DOCS)
      const card = tp.locator('article.stack-card')
      await card.waitFor()
      assert.ok(await tp.evaluate(() => history.length) >= 2)  // about:blank lies behind: "back" would leave Docs
      const wide = viewport.width > 1000
      assert.equal(await card.evaluate(el => getComputedStyle(el).touchAction), wide ? 'pan-y pinch-zoom' : 'none')
      assert.equal(await card.locator('button.stack-page').evaluate(el => getComputedStyle(el).touchAction), wide ? 'pan-y pinch-zoom' : 'none')
      assert.equal(await tp.evaluate(() => getComputedStyle(document.body).overscrollBehaviorX), 'none')
      const cdp = await tctx.newCDPSession(tp)
      const ev = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y]) => ({ x, y, id: 1, radiusX: 6, radiusY: 6, force: 1 })) })
      const b = await card.boundingBox()
      for (const [from, to] of [[0.15, 0.95], [0.85, 0.05], [0.1, 0.9]]) {  // right (back), left (forward), right again
        const y = b.y + b.height * 0.45
        await ev('touchStart', [[b.x + b.width * from, y]])
        for (let i = 1; i <= 16; i++) await ev('touchMove', [[b.x + b.width * (from + (to - from) * i / 16), y]])
        await ev('touchEnd', [])
        await tp.waitForTimeout(900)
        assert.ok(tp.url().startsWith(DOCS), `still on Docs after a swipe, not ${tp.url()}`)
        assert.equal(await card.count(), 1)
      }
      await shot(tp, `stack-touch-${viewport.width}`)
      await tctx.close()
    }
  }
  console.log('ok')
} finally {
  await browser.close()
}
