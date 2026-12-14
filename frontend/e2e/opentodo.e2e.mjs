// OpenTodo in the browser against a running Docs and a tiny fake OpenTodo started here (node:http, its REST API as
// Docs uses it, invented data only):
// - Settings › OpenTodo: address and token, Connect, the account and version shown, the webhook made in OpenTodo;
// - a document: "Tasks in OpenTodo", Create task prefilled from the invoice ("Pay: …", due date), the task in the
//   fake with a link attachment back to the document; done in OpenTodo comes back by the signed webhook;
// - Link…: search by words, link an existing task; × removes the link (Undo in the message);
// - the document list: tick two documents, "Task" in the bar, one task for all;
// - a phone (Pixel 7): the document page without sideways scrolling, "Task" in the Stack card's Details sheet.
// Docs needs to reach the fake on this computer, so it runs with DOCS_ALLOW_INTERNAL_HOSTS=127.0.0.1 (same setup as
// share.e2e.mjs otherwise; only Docs is needed):
//   Docs: DOCS_AUTH=local DOCS_ADMIN_LOGIN=anna DOCS_ADMIN_PASSWORD=anna-secret-pw DOCS_INSECURE_COOKIE=1 DOCS_OCR=off \
//         DOCS_WEB_DIR=frontend/dist DOCS_ALLOW_INTERNAL_HOSTS=127.0.0.1 uvicorn app.main:create_app --factory --port 8855
//   Run:  NODE_PATH=$(npm root -g) node e2e/opentodo.e2e.mjs   (DOCS_URL, LOGIN, PASSWORD, OT_PORT; SHOTS: a folder;
//         KEEP=1 leaves the connection and the fake running, e.g. to run phone.e2e.mjs with a connection)
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const OT_PORT = Number(process.env.OT_PORT ?? 8963)
const OT = `http://127.0.0.1:${OT_PORT}`
const TOKEN = 'ot_e2e_token_0123456789abcdefghijkl'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`) }) }

// --- the fake OpenTodo ---------------------------------------------------------------------------------------------------
const fake = { tasks: new Map(), notes: new Map(), attachments: [], webhooks: new Map(), n: 0 }
const id = () => `00000000-0000-4000-8000-${String(++fake.n).padStart(12, '0')}`
fake.tasks.set('t-gas', { id: 't-gas', title: `Gasvertrag kündigen ${run}`, description: '', due: { date: '2027-01-31' }, completed_at: null, deleted_at: null })
const server = http.createServer((req, res) => {
  let raw = ''
  req.on('data', c => { raw += c })
  req.on('end', () => {
    const send = (status, body) => { res.writeHead(status, { 'Content-Type': 'application/json' }); res.end(body === undefined ? '' : JSON.stringify(body)) }
    if (req.headers.authorization !== `Bearer ${TOKEN}`) return send(401, { error: { code: 'unauthorized', message: 'no' } })
    const body = raw ? JSON.parse(raw) : null
    const url = new URL(req.url, OT), p = url.pathname
    if (p === '/api/v1/me') return send(200, { user: { id: 'u1', name: 'Erika Muster', email: 'erika@example.test' }, encryption: { enabled: false }, auth: { scope: 'full' } })
    if (p === '/api/v1/health') return send(200, { status: 'ok', version: '1.20.0' })
    if (p === '/api/v1/projects') return send(200, { projects: [{ id: 'p-home', name: 'Haushalt', archived: false }] })
    if (p === '/api/v1/webhooks' && req.method === 'POST') { const h = { ...body, id: id(), secret: `whsec_${crypto.randomBytes(12).toString('hex')}` }; fake.webhooks.set(h.id, h); return send(201, { webhook: h }) }
    if (p.startsWith('/api/v1/webhooks/') && req.method === 'DELETE') { fake.webhooks.delete(p.split('/').pop()); return send(204) }
    for (const [coll, store] of [['tasks', fake.tasks], ['notes', fake.notes]]) {
      const pre = `/api/v1/${coll}`
      if (p === pre && req.method === 'POST') { const x = { id: id(), title: body.title, description: body.description ?? '', due: body.due ?? null, project_id: body.project_id ?? null, completed_at: null, deleted_at: null }; store.set(x.id, x); return send(201, x) }
      if (p === pre && req.method === 'GET') return send(200, { [coll]: [...store.values()] })
      if (p.startsWith(pre + '/')) {
        const [iid, ...rest] = p.slice(pre.length + 1).split('/')
        const x = store.get(iid)
        if (!x) return send(404, { error: { code: 'not_found', message: 'no' } })
        if (!rest.length && req.method === 'GET') return send(200, x)
        if (rest[0] === 'attachments' && req.method === 'POST') { fake.attachments.push({ item: iid, ...body }); return send(201, { uploaded: false }) }
      }
    }
    send(404, { error: { code: 'not_found', message: p } })
  })
})
await new Promise(r => server.listen(OT_PORT, '127.0.0.1', r))

/** OpenTodo tells Docs that a task changed, signed like OpenTodo does (HMAC-SHA256 over "<timestamp>.<body>"). */
async function hook(event, task) {
  const h = [...fake.webhooks.values()].at(-1)
  const body = JSON.stringify({ version: 1, id: crypto.randomUUID(), event, time: Date.now(), webhook_id: h.id, source: 'device', data: { task }, changes: {} })
  const ts = String(Math.floor(Date.now() / 1000))
  const sig = 'v1=' + crypto.createHmac('sha256', h.secret).update(`${ts}.${body}`).digest('hex')
  const r = await fetch(h.url, { method: 'POST', body, headers: { 'Content-Type': 'application/json', 'X-OpenTodo-Timestamp': ts, 'X-OpenTodo-Signature': sig, 'X-OpenTodo-Webhook': h.id, 'X-OpenTodo-Delivery': crypto.randomUUID() } })
  assert.equal(r.status, 200, await r.text())
}

// --- Docs ------------------------------------------------------------------------------------------------------------------
const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
await api.delete('/api/v1/todo/connection')  // left from an earlier run
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) } } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const bill = await upload(`Stromrechnung ${run}.txt`, `Stromrechnung ${run} Stadtwerke Musterstadt`)
assert.equal((await api.patch(`/api/v1/documents/${bill.id}`, { data: { title: `Stromrechnung ${run}`, correspondent: 'Stadtwerke Musterstadt', doc_type: 'invoice',
  amount: 120.5, currency: 'EUR', due_date: '2027-01-20' } })).status(), 200)
const other = await upload(`Brief ${run}.txt`, `Brief ${run} Hausverwaltung`)

const browser = await chromium.launch()
async function signedIn(options = {}) {
  const ctx = await browser.newContext({ locale: 'en-US', deviceScaleFactor: 1, ...options })
  const page = await ctx.newPage()
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}

try {
  // --- connect ------------------------------------------------------------------------------------------------------------
  const { ctx, page } = await signedIn({ viewport: { width: 1280, height: 900 } })
  await page.goto(`${DOCS}/documents/${bill.id}`)
  await page.getByRole('heading', { name: `Stromrechnung ${run}` }).waitFor()
  assert.equal(await page.getByText('Tasks in OpenTodo').count(), 0)
  step('without a connection the document shows nothing of OpenTodo')
  await page.goto(`${DOCS}/settings/opentodo`)
  await page.getByLabel('OpenTodo address').fill(OT)
  await page.getByLabel('Your API token').fill(TOKEN)
  await page.getByRole('button', { name: 'Connect' }).click()
  await page.getByText('Connected as Erika Muster · OpenTodo 1.20.0').waitFor()
  await page.getByText('Set up in OpenTodo by Docs').waitFor()
  assert.equal(fake.webhooks.size, 1)
  assert.match([...fake.webhooks.values()][0].url, /\/api\/v1\/opentodo\/hook\/[0-9a-f-]+$/)
  assert.ok(!(await page.content()).includes(TOKEN), 'the token is never shown again')
  await shot(page, 'settings')
  step('Settings › OpenTodo connects, shows the account and makes the webhook')

  // --- create from the document ----------------------------------------------------------------------------------------------
  await page.goto(`${DOCS}/documents/${bill.id}`)
  const box = page.locator('.todo-box')
  await box.getByText('No task or note linked yet.').waitFor()
  await box.getByRole('button', { name: 'Create task' }).click()
  const dlg = page.getByRole('dialog', { name: 'Create task' })
  await dlg.getByLabel('Title', { exact: true }).waitFor()
  await page.waitForFunction(() => document.querySelector('dialog input.field')?.value?.startsWith('Pay:'))
  assert.equal(await dlg.getByLabel('Title', { exact: true }).inputValue(), 'Pay: Stadtwerke Musterstadt 120.50 EUR')
  assert.equal(await dlg.getByLabel('Due', { exact: true }).inputValue(), '2027-01-20')
  await dlg.getByRole('button', { name: 'Create' }).click()
  await box.getByText('Pay: Stadtwerke Musterstadt 120.50 EUR').waitFor()
  const made = [...fake.tasks.values()].find(x => x.title.startsWith('Pay:'))
  assert.deepEqual(made.due, { date: '2027-01-20' })
  assert.ok(fake.attachments.some(a => a.item === made.id && a.url.endsWith(`/documents/${bill.id}`)), 'a link back to the document')
  assert.equal(await box.locator('a[href$="?task=' + made.id + '"]').count(), 1)
  step('Create task: prefilled from the invoice, in OpenTodo with a link back, listed on the document')

  // --- done comes back by webhook ------------------------------------------------------------------------------------------------
  await hook('task.completed', { ...made, completed_at: Date.now() })
  await page.reload()
  await box.locator('.todo-row.done').getByText('done').waitFor()
  await shot(page, 'document-done')
  step('done in OpenTodo comes back by the signed webhook')

  // --- link an existing one, unlink with undo -------------------------------------------------------------------------------------
  await box.getByRole('button', { name: 'Link…' }).click()
  const ld = page.getByRole('dialog', { name: 'Link to a task or note' })
  await ld.getByPlaceholder('Words, or paste a link to the task').fill(`gasvertrag ${run}`)
  await ld.getByRole('button', { name: 'Find' }).click()
  await ld.getByText(`Gasvertrag kündigen ${run}`).waitFor()
  await ld.getByRole('button', { name: 'Link', exact: true }).click()
  await ld.waitFor({ state: 'detached' })
  await box.locator('.todo-row').getByText(`Gasvertrag kündigen ${run}`).waitFor()
  assert.ok(fake.attachments.some(a => a.item === 't-gas'))
  step('Link…: found by words and linked')
  await box.getByRole('button', { name: `Remove link: Gasvertrag kündigen ${run}` }).click()
  await page.getByText(`Link removed: Gasvertrag kündigen ${run}`).waitFor()
  assert.equal(await box.locator('.todo-row').getByText(`Gasvertrag kündigen ${run}`).count(), 0)
  await page.getByRole('button', { name: 'Undo' }).click()
  await box.locator('.todo-row').getByText(`Gasvertrag kündigen ${run}`).waitFor()
  step('× removes the link, Undo brings it back')

  // --- batch ----------------------------------------------------------------------------------------------------------------------------
  await page.goto(`${DOCS}/documents?q=${run}`)
  await page.waitForSelector('.tile-wrap')
  const boxes = page.locator('.tile-check input')
  assert.equal(await boxes.count(), 2)
  await boxes.nth(0).click()
  await boxes.nth(1).click()
  await page.getByRole('toolbar').getByRole('button', { name: 'Task' }).click()
  const bd = page.getByRole('dialog')
  await bd.getByLabel('One for all').check()
  const before = fake.tasks.size
  await bd.getByRole('button', { name: 'Create' }).click()
  await page.getByText('1 created in OpenTodo').or(page.getByText('2 created in OpenTodo')).first().waitFor()
  assert.equal(fake.tasks.size, before + 1)
  assert.equal([...fake.tasks.values()].at(-1).title, '2 documents')
  step('the batch bar: one task for both documents')
  await ctx.close()

  // --- phone ------------------------------------------------------------------------------------------------------------------------------
  const phone = await signedIn({ ...devices['Pixel 7'] })
  const pp = phone.page
  await pp.goto(`${DOCS}/documents/${other.id}`)
  await pp.locator('.todo-box').getByText('Pay: Stadtwerke').or(pp.locator('.todo-box').getByText('2 documents')).first().waitFor()
  assert.ok(await pp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), 'no sideways scrolling')
  for (const b of await pp.locator('.todo-box button').all()) assert.ok((await b.boundingBox()).width > 0)
  await shot(pp, 'phone-document')
  await pp.goto(`${DOCS}/`)
  await pp.locator('.stack-card').first().waitFor()
  await pp.locator('.stack-card .stack-sum').first().tap()
  const sheet = pp.getByRole('dialog')
  await sheet.getByRole('button', { name: 'Task' }).waitFor()
  assert.equal(await pp.locator('.stack-card .stack-actions button.big').count(), 3, 'still three big buttons')
  await shot(pp, 'phone-stack-sheet')
  step('phone: the document page fits, "Task" is in the Stack card\'s Details sheet')
  await phone.ctx.close()
  console.log('opentodo e2e: ok')
} finally {
  await browser.close()
  if (!process.env.KEEP) {
    await api.delete('/api/v1/todo/connection')
    server.close()
  } else {
    console.log(`KEEP: the fake OpenTodo keeps running on ${OT} (Ctrl+C ends it)`)
  }
}
