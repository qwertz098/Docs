// AI at the document in the browser against a running Docs (same setup as share.e2e.mjs; only Docs is needed) with a
// fake language model this script serves itself (OpenAI-compatible, on 127.0.0.1, so Docs counts it as the own network):
// - Settings › Filing › Fields: "AI may suggest" with a hint on a field; Settings › Filing › AI hints: a hint is added;
// - a contract read: its deadlines (notice, expiry, appointment with time) on the document page; "Create reminder" makes
//   the reminder (in the reminders card); the AI's proposal for the empty field (✦) is taken with one click;
// - "Ask" on the document: an answer citing [1] as a link, a follow-up question sends the conversation along;
// - the documents list: two ticked documents, "Ask about these documents";
// - the stack's details show the deadlines; Settings › Reminders runs the search in existing documents;
// - on a phone (Pixel 7) the document page and the question panel fit (no sideways scrolling).
// The AI settings are put back (Compose) at the end.
//   Run: NODE_PATH=$(npm root -g) node e2e/ai-doc.e2e.mjs     (DOCS_URL, LOGIN, PASSWORD to change; SHOTS: a folder)
import assert from 'node:assert/strict'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'

const { chromium, devices, request } = createRequire(import.meta.url)('playwright')
const DOCS = process.env.DOCS_URL ?? 'http://localhost:8855'
const LOGIN = process.env.LOGIN ?? 'anna', PASSWORD = process.env.PASSWORD ?? 'anna-secret-pw'
const SHOTS = process.env.SHOTS
const run = Date.now().toString(36)
const step = s => console.log(`- ${s}`)
const shot = async (page, name) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: false }) }

// --- the fake model ---------------------------------------------------------------------------------------------------
const asked = []
const model = http.createServer((req, res) => {
  let body = ''
  req.on('data', c => { body += c })
  req.on('end', () => {
    const msg = JSON.parse(body || '{}').messages ?? []
    const system = msg.find(m => m.role === 'system')?.content ?? ''
    const text = msg.find(m => m.role === 'user')?.content ?? ''
    asked.push({ system, text })
    let out = '{}'
    if (system.includes('fill the custom fields')) {
      const names = [...system.matchAll(/^- (.+?) \(text/gm)].map(m => m[1])
      out = JSON.stringify(Object.fromEntries(names.map(n => [n, '12345678'])))
    } else if (system.includes('list its deadlines')) out = JSON.stringify({ deadlines: [] })
    else if (system.includes('numbered passages')) out = text.includes('Conversation so far') ? 'Cancel by 30 September 2030 [1].' : 'The contract ends on 31 December 2030 [1].'
    res.writeHead(200, { 'content-type': 'application/json' })
    res.end(JSON.stringify({ choices: [{ message: { role: 'assistant', content: out } }] }))
  })
}).listen(0, '127.0.0.1')
await new Promise(r => model.once('listening', r))
const MODEL = `http://127.0.0.1:${model.address().port}/v1`

const api = await request.newContext({ baseURL: DOCS, extraHTTPHeaders: { 'Accept-Language': 'en' } })
assert.equal((await api.post('/api/v1/auth/login', { data: { login: LOGIN, password: PASSWORD } })).status(), 200)
await api.post('/api/v1/account/language', { data: { lang: 'en' } })
for (const job of ['chat', 'ask']) assert.equal((await api.post('/api/v1/ai', { data: { job, protocol: 'openai', url: MODEL, model: 'fake' } })).status(), 200)
const me = await (await api.get('/api/v1/me')).json()
assert.ok(me.ask_ready && me.suggest_ready, 'the fake model is set up')
const personal = me.spaces.find(s => s.kind === 'personal').id
const upload = async (name, text) => {
  const r = await api.post('/api/v1/documents/upload', { multipart: { files: { name, mimeType: 'text/plain', buffer: Buffer.from(text) }, space_id: personal } })
  assert.equal(r.status(), 200, await r.text())
  return (await r.json()).added[0]
}
const noSideways = page => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)

const browser = await chromium.launch()
async function signedIn(options = {}) {
  const ctx = await browser.newContext({ locale: 'en-GB', ...options })
  const page = await ctx.newPage()
  page.on('pageerror', e => { throw e })
  await page.goto(`${DOCS}/`)
  await page.fill('input[autocomplete=username]', LOGIN)
  await page.fill('input[autocomplete=current-password]', PASSWORD)
  await page.click('button.primary')
  await page.waitForSelector('nav[aria-label="Main menu"]', { state: 'attached' })
  return { ctx, page }
}

try {
  const { ctx, page } = await signedIn({ viewport: { width: 1366, height: 900 } })
  // --- settings ---------------------------------------------------------------------------------------------------------
  const meter = `Meter ${run}`
  step('Settings › Filing › Fields: a field the AI may suggest, with a hint')
  await page.goto(`${DOCS}/settings/filing`)
  await page.getByRole('tab', { name: /Custom fields/ }).click()
  const form = page.locator('form', { has: page.getByPlaceholder('New field') })
  await form.getByPlaceholder('New field').fill(meter)
  await form.getByRole('button', { name: 'Create' }).click()
  const row = page.locator('.cf-row', { has: page.locator(`input[value="${meter}"]`) })
  await row.waitFor()
  await row.getByText('AI may suggest').click()
  await row.getByLabel(`${meter}: Hint for the AI`).fill('8 digits')
  await row.getByRole('button', { name: 'Save' }).click()
  await page.waitForFunction(async n => {
    const r = await fetch('/api/v1/fields').then(x => x.json())
    return r.items.some(f => f.name === n && f.ai_suggest && f.ai_hint === '8 digits')
  }, meter)
  step('Settings › Filing › AI hints: add a hint')
  await page.getByRole('tab', { name: 'AI hints' }).click()
  await page.getByLabel('Hint').first().fill(`Contracts of Example Power ${run} are always electricity.`)
  await page.getByRole('button', { name: 'Add hint' }).click()
  await page.getByTestId('ai-hint').filter({ has: page.locator(`textarea:has-text("Example Power ${run}")`) }).first().waitFor()
  await shot(page, 'ai-hints')

  // --- a contract: deadlines, field proposal ------------------------------------------------------------------------------
  const contract = await upload(`Contract ${run}.txt`, `Example Power ${run} Ltd\nLondon, 3 March 2027\nYour electricity contract, meter 12345678\n` +
    'Your contract is valid until 31 December 2030. Notice period: cancel by 30 September 2030.\n' +
    'Your appointment on 15 April 2030 at 10:30 for reading the meter.\n')
  assert.ok(asked.some(x => x.system.includes(`Example Power ${run} are always electricity`)), 'the hint is in the prompt')
  step('document page: deadlines, "Create reminder", the AI proposal for the field')
  await page.goto(`${DOCS}/documents/${contract.id}`)
  const dl = page.getByTestId('deadlines')
  await dl.waitFor()
  await dl.getByText('Notice deadline').waitFor()
  await dl.getByText('Expires').waitFor()
  assert.ok(await dl.getByText('10:30').count(), 'the appointment has its time')
  const notice = dl.getByTestId('deadline').filter({ hasText: 'Notice deadline' })
  await notice.getByRole('button', { name: 'Create reminder' }).click()
  await notice.getByText('⏰').waitFor()
  await page.locator('.card', { hasText: 'Reminders' }).getByText(/Notice deadline/).waitFor()
  const proposal = page.getByRole('button', { name: `${meter}: Take the AI’s suggestion` })
  await proposal.waitFor()
  assert.match(await proposal.textContent(), /12345678/)
  await proposal.click()
  await page.waitForFunction(async ([id, n]) => {
    const d = await fetch(`/api/v1/documents/${id}`).then(x => x.json())
    return d.custom_fields.some(c => c.name === n && c.value === '12345678')
  }, [contract.id, meter])
  await proposal.waitFor({ state: 'detached' })
  await shot(page, 'document-deadlines')

  // --- questions ------------------------------------------------------------------------------------------------------------
  step('Ask on the document: an answer with [1], then a follow-up')
  await page.getByTestId('ask-doc').click()
  const panel = page.getByTestId('ask-panel')
  await panel.getByLabel('Your question…').fill('When does the contract end?')
  await panel.getByRole('button', { name: 'Ask', exact: true }).click()
  await panel.getByText('The contract ends on 31 December 2030').waitFor()
  assert.equal(await panel.locator('a.cite').first().getAttribute('href'), `/documents/${contract.id}`)
  await panel.getByLabel('Your question…').fill('And until when can I cancel?')
  await panel.getByRole('button', { name: 'Ask', exact: true }).click()
  await panel.getByText('Cancel by 30 September 2030').waitFor()
  assert.ok(asked.at(-1).text.includes('Conversation so far') && asked.at(-1).text.includes('When does the contract end?'))
  await shot(page, 'ask-panel')
  await page.keyboard.press('Escape')

  step('documents list: two ticked, "Ask about these documents"')
  const other = await upload(`Warranty ${run}.txt`, `Example Shop ${run}\nWarranty valid until 01.02.2031 for your kettle.\n`)
  await page.goto(`${DOCS}/documents?q=${run}`)
  for (const id of [contract.id, other.id]) await page.locator(`.tile-wrap:has(a[data-doc="${id}"]) .tile-check input`).check()
  await page.getByTestId('ask-selection').click()
  await page.getByTestId('ask-panel').getByText('About 2 documents').waitFor()
  await page.getByTestId('ask-panel').getByLabel('Your question…').fill('Which warranties are there?')
  await page.getByTestId('ask-panel').getByRole('button', { name: 'Ask', exact: true }).click()
  await page.getByTestId('ask-panel').locator('.ask-turn.assistant').waitFor()
  assert.ok(asked.at(-1).text.includes(`Warranty ${run}`) && asked.at(-1).text.includes(`Contract ${run}`))
  await page.keyboard.press('Escape')

  step('Settings › Reminders: search existing documents')
  await page.goto(`${DOCS}/settings/reminders`)
  const box = page.getByTestId('deadline-backfill')
  await box.getByRole('button', { name: 'Search now' }).click()
  await box.getByText(/^(Done|Running):/).waitFor()
  await ctx.close()

  // --- phone ----------------------------------------------------------------------------------------------------------------
  step('phone: the document page with its deadlines and the question panel fit')
  const phone = await signedIn({ ...devices['Pixel 7'] })
  await phone.page.goto(`${DOCS}/documents/${other.id}`)
  await phone.page.getByTestId('deadlines').getByText('Expires').waitFor()
  assert.ok(await noSideways(phone.page), 'document page fits the phone')
  await phone.page.getByTestId('doc-actions').click()
  await phone.page.getByTestId('ask-doc').click()
  await phone.page.getByTestId('ask-panel').waitFor()
  assert.ok(await noSideways(phone.page), 'question panel fits the phone')
  await shot(phone.page, 'phone-ask')
  await phone.ctx.close()
  console.log('ai-doc e2e: ok')
} finally {
  for (const job of ['chat', 'ask']) await api.post('/api/v1/ai', { data: { job, reset: true } })
  await browser.close()
  model.close()
}
