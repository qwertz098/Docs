// The configurator and the homepage in Chromium (Playwright), against a fresh build served from this computer:
// - opens without a shortcut: the defaults give a valid .env (COMPOSE_PROFILES= and nothing else);
// - each shortcut gives the same settings as its examples/*.env (defaults filled in, CHANGE_ME secrets rolled in the
//   browser), downloaded with "Herunterladen (.env)";
// - a shortcut, then a change by hand; a second shortcut is undone with Undo, the change is back; reset to defaults;
// - a profile switched on shows its options (sandbox: address and token), off hides them again;
// - an exported .env imported again gives the same .env; an unknown line is kept under Advanced;
// - compose.yaml: the link points to the build's ref, the copy button puts the unchanged file into the clipboard; the
//   same for a helper file (caddy/Caddyfile);
// - secrets are not kept in the browser unless asked; English; 360 px without sideways scrolling; the folded guides open;
// - not one request to any host but the local server.
// Run (from the repository root):
//   NODE_PATH=$(npm root -g) node site/test/configurator.e2e.mjs      (PORT, default 8995; SHOTS=<folder> for screenshots)
// It builds the site itself with python3 scripts/build_site.py into a temporary folder.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const PORT = Number(process.env.PORT ?? 8995)
const BASE = `http://127.0.0.1:${PORT}`
const SHOTS = process.env.SHOTS
const REF = 'v0.1.0'
const step = s => console.log(`- ${s}`)

// ---- build and serve -----------------------------------------------------------------------------------------------
const OUT = fs.mkdtempSync(path.join(os.tmpdir(), 'docs-site-'))
execFileSync('python3', [path.join(ROOT, 'scripts/build_site.py'), '--out', path.join(OUT, 'dist'), '--ref', REF], { stdio: 'inherit' })
const DIST = path.join(OUT, 'dist')
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json' }
const server = http.createServer((req, res) => {
  const p = decodeURIComponent(new URL(req.url, BASE).pathname)
  let f = path.join(DIST, p)
  if (!f.startsWith(DIST)) { res.writeHead(403).end(); return }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html')
  if (!fs.existsSync(f)) { res.writeHead(404).end(); return }
  res.writeHead(200, { 'content-type': TYPES[path.extname(f)] ?? 'application/octet-stream' }).end(fs.readFileSync(f))
})
await new Promise(r => server.listen(PORT, '127.0.0.1', r))

const OPTIONS = JSON.parse(fs.readFileSync(path.join(ROOT, 'site/options.json'), 'utf8'))
const OPT = new Map(OPTIONS.options.map(o => [o.key, o]))
const COMPOSE = fs.readFileSync(path.join(ROOT, 'compose.yaml'), 'utf8')

function parseEnv(text) {  // as Docker Compose reads the values the configurator writes (plain, single- or double-quoted)
  const out = {}
  for (let line of text.split('\n')) {
    line = line.trim()
    if (!line || line.startsWith('#')) continue
    const m = /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/.exec(line)
    assert.ok(m, `not a .env line: ${line}`)
    let v = m[2]
    if (v.startsWith("'")) v = v.slice(1, v.lastIndexOf("'"))
    else if (v.startsWith('"')) v = v.slice(1, v.lastIndexOf('"')).replace(/\\(.)/g, (_, c) => (c === 'n' ? '\n' : c)).replace(/\$\$/g, '$')
    else v = v.replace(/\s#.*$/, '').trim().replace(/\$\$/g, '$')
    out[m[1]] = v
  }
  return out
}
function effective(env) {
  const out = {}
  for (const o of OPTIONS.options) out[o.key] = o.key in env ? env[o.key] : o.default
  for (const [k, v] of Object.entries(env)) if (!OPT.has(k)) out[k] = v
  out.COMPOSE_PROFILES = (env.COMPOSE_PROFILES ?? '').split(',').filter(Boolean).sort().join(',')
  return out
}
function expectedFromExample(file, got) {
  const ex = parseEnv(fs.readFileSync(path.join(ROOT, file), 'utf8'))
  for (const [k, v] of Object.entries(ex)) {
    const o = OPT.get(k)
    if (o && o.type === 'secret' && v.includes('CHANGE_ME')) {
      assert.ok(got[k] && !got[k].includes('CHANGE_ME') && got[k].length >= (o.min ?? 16), `${file}: ${k} rolled (${got[k]})`)
      ex[k] = got[k]
    }
  }
  if (ex.DOCS_DATABASE_URL) ex.DOCS_DATABASE_URL = ex.DOCS_DATABASE_URL.replace('CHANGE_ME_long_random', got.DOCS_DB_PASSWORD)
  return effective(ex)
}

// ---- browser -------------------------------------------------------------------------------------------------------
const browser = await chromium.launch()
const foreign = []
async function newPage(viewport = { width: 1440, height: 900 }) {
  const ctx = await browser.newContext({ viewport, acceptDownloads: true, locale: 'de-DE' })
  await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: BASE })
  const page = await ctx.newPage()
  page.on('request', r => { if (!r.url().startsWith(BASE + '/') && !r.url().startsWith('data:') && !r.url().startsWith('blob:')) foreign.push(r.url()) })
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
  page.errors = errors
  return page
}
async function downloadEnv(page) {  // "Herunterladen (.env)"; Chromium allows only about ten downloads in a row, so rarely
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#env-download')])
  const name = dl.suggestedFilename()
  const text = fs.readFileSync(await dl.path(), 'utf8')
  return { name, text, env: parseEnv(text) }
}
async function clipboard(page) { return page.evaluate(() => navigator.clipboard.readText()) }
async function copiedEnv(page) {  // "Kopieren": the same text as the download
  await page.evaluate(() => navigator.clipboard.writeText(''))
  await page.click('#env-copy')
  const text = await clipboard(page)
  return { text, env: parseEnv(text) }
}

try {
  const page = await newPage()
  await page.goto(`${BASE}/configurator.html`)
  assert.equal(await page.getAttribute('html', 'lang'), 'de', 'German from the browser language')

  step('without a shortcut: the defaults')
  let { name, env, text } = await downloadEnv(page)
  assert.equal(name, 'docs.env', 'the download is docs.env (browsers drop a leading dot)')
  assert.deepEqual(env, { COMPOSE_PROFILES: '' }, 'the default .env holds only COMPOSE_PROFILES=')
  assert.match(text, /^# Docs/)
  assert.equal(await page.locator('#warns li.error').count(), 0, 'no errors with the defaults')
  assert.equal(await page.locator('[data-preset][aria-pressed="true"]').count(), 0)

  step('each shortcut equals its examples/*.env')
  for (const p of OPTIONS.presets) {
    await page.click(`[data-preset="${p.id}"]`)
    const got = (await copiedEnv(page)).env
    assert.deepEqual(effective(got), expectedFromExample(p.file, got), `shortcut ${p.id} = ${p.file}`)
    assert.equal(await page.getAttribute(`[data-preset="${p.id}"]`, 'aria-pressed'), 'true')
  }

  step('shortcut, change by hand, another shortcut undone')
  await page.click('[data-preset="team-lan"]')
  await page.fill('#f-DOCS_LAN_BIND', '192.168.178.20')
  assert.equal(await page.getAttribute('[data-preset="team-lan"]', 'aria-pressed'), 'false', 'a change by hand ends the shortcut mark')
  assert.equal((await copiedEnv(page)).env.DOCS_LAN_BIND, '192.168.178.20')
  await page.click('[data-preset="single"]')
  assert.equal(effective((await copiedEnv(page)).env).DOCS_AUTH, 'none')
  await page.click('#toast-undo')
  env = (await copiedEnv(page)).env
  assert.equal(env.DOCS_LAN_BIND, '192.168.178.20', 'Undo brings the change by hand back')
  assert.equal(env.DOCS_AUTH, 'local')
  await page.click('#reset')
  assert.deepEqual((await copiedEnv(page)).env, { COMPOSE_PROFILES: '' }, 'reset to defaults')
  await page.click('#toast-undo')
  assert.equal((await copiedEnv(page)).env.DOCS_LAN_BIND, '192.168.178.20', 'reset undone')
  await page.click('#reset')

  step('a profile shows its options')
  assert.equal(await page.isVisible('#f-DOCS_SANDBOX_TOKEN'), false)
  await page.check('[data-profile="sandbox"]')
  assert.equal(await page.isVisible('#f-DOCS_SANDBOX_TOKEN'), true)
  assert.equal(await page.inputValue('#f-DOCS_SANDBOX_URL'), 'http://sandbox:8090')
  assert.equal(await page.getAttribute('#f-DOCS_SANDBOX_TOKEN', 'type'), 'password', 'secrets shown masked')
  env = (await copiedEnv(page)).env
  assert.match(env.DOCS_SANDBOX_TOKEN, /^[0-9a-f]{64}$/)
  assert.equal(env.COMPOSE_PROFILES, 'sandbox')
  assert.ok(!(await page.textContent('#env-text')).includes(env.DOCS_SANDBOX_TOKEN), 'the preview masks secrets')
  const before = env.DOCS_SANDBOX_TOKEN
  await page.click('[data-regen="DOCS_SANDBOX_TOKEN"]')
  assert.notEqual((await copiedEnv(page)).env.DOCS_SANDBOX_TOKEN, before, 'roll again')
  await page.uncheck('[data-profile="sandbox"]')
  assert.equal(await page.isVisible('#f-DOCS_SANDBOX_TOKEN'), false)
  assert.deepEqual((await copiedEnv(page)).env, { COMPOSE_PROFILES: '' })
  await page.check('[data-profile="caddy"]')
  await page.check('[data-profile="npm"]')
  assert.equal(await page.isChecked('[data-profile="caddy"]'), false, 'one reverse proxy at a time')
  await page.uncheck('[data-profile="npm"]')
  await page.check('[data-profile="authelia"]')
  assert.equal(await page.locator('#warns li.error').filter({ hasText: 'Authelia braucht' }).count(), 1, 'Authelia without a proxy is an error')
  assert.equal(await page.inputValue('#f-DOCS_AUTH'), 'local')
  await page.click('#reset')
  // OpenTodo sits under Advanced; with Caddy its site and address follow the host name
  await page.locator('#sec-advanced > details > summary').click()
  assert.equal(await page.isVisible('#f-DOCS_TODO_PORT'), false)
  await page.check('[data-profile="opentodo"]')
  assert.equal(await page.isVisible('#f-DOCS_TODO_PORT'), true)
  assert.equal(await page.inputValue('#f-DOCS_OPENTODO_URL'), 'http://opentodo:8080')
  assert.equal(await page.isVisible('#f-DOCS_TODO_SITE'), false, 'the Caddy site only with Caddy')
  await page.check('[data-profile="caddy"]')
  await page.check('#f-DOCS_TODO_SITE')
  await page.fill('#f-DOCS_TODO_HOST', 'todo.example.org')
  env = (await copiedEnv(page)).env
  assert.equal(env.DOCS_OPENTODO_PUBLIC_URL, 'https://todo.example.org', 'the public address follows the host')
  assert.equal(env.COMPOSE_PROFILES, 'caddy,opentodo')
  assert.ok((await page.textContent('#cmds')).includes('docker compose logs opentodo'))
  assert.equal(await page.locator('#out a[href$="npm/todo-advanced.conf"]').count(), 1)
  await page.uncheck('#f-DOCS_TODO_SITE')
  assert.equal((await copiedEnv(page)).env.DOCS_OPENTODO_PUBLIC_URL, undefined, 'and goes with it')
  await page.click('#reset')

  step('import: an exported .env comes back the same')
  await page.click('[data-preset="exposed-caddy"]')
  await page.fill('#f-DOCS_APP_HOST', 'docs.example.org')
  await page.fill('#f-DOCS_ADMIN_PASSWORD', "pa$$ 'quoted' #1")
  const exported = await downloadEnv(page)
  assert.equal(exported.text, (await copiedEnv(page)).text, 'download and copy give the same .env')
  assert.equal(exported.env.DOCS_ADMIN_PASSWORD, "pa$$ 'quoted' #1", 'special characters kept')
  await page.click('#reset')
  await page.click('#import-toggle')
  await page.fill('#import-text', exported.text + '\nSOMETHING_ELSE=kept\n')
  await page.click('#import-go')
  const again = await copiedEnv(page)
  assert.deepEqual(again.env, { ...exported.env, SOMETHING_ELSE: 'kept' }, 'import round trip')
  assert.equal(await page.inputValue('#f-extra'), 'SOMETHING_ELSE=kept')

  step('compose.yaml and helper files: link and clipboard')
  assert.equal(await page.getAttribute('#compose-link', 'href'), `https://github.com/qwertz098/Docs/blob/${REF}/compose.yaml`)
  await page.click('#compose-copy')
  assert.equal(await clipboard(page), COMPOSE, 'compose.yaml copied unchanged')
  assert.equal(await page.locator('#out a[href$="caddy/Caddyfile"]').getAttribute('href'), `https://github.com/qwertz098/Docs/blob/${REF}/caddy/Caddyfile`)
  await page.click('[data-copy-file="caddy/Caddyfile"]')
  assert.equal(await clipboard(page), fs.readFileSync(path.join(ROOT, 'caddy/Caddyfile'), 'utf8'))
  assert.ok((await page.textContent('#cmds')).includes('docker compose up -d'))

  step('secrets stay out of the browser storage unless asked')
  const stored = await page.evaluate(() => localStorage.getItem('docs-configurator-v1'))
  assert.ok(!stored.includes(again.env.DOCS_DB_PASSWORD) && !stored.includes('DOCS_PROXY_SECRET'), 'no secrets stored')
  await page.reload()
  env = (await copiedEnv(page)).env
  assert.equal(env.DOCS_APP_HOST, 'docs.example.org', 'the form is kept')
  assert.notEqual(env.DOCS_DB_PASSWORD, again.env.DOCS_DB_PASSWORD, 'secrets rolled again after reload')
  await page.check('#remember')
  const kept = (await copiedEnv(page)).env.DOCS_DB_PASSWORD
  await page.reload()
  assert.equal((await copiedEnv(page)).env.DOCS_DB_PASSWORD, kept, 'kept when asked')
  await page.uncheck('#remember')
  assert.deepEqual(page.errors, [], 'no errors in the page')

  step('English, 360 px phone without sideways scrolling, the site pages')
  const phone = await newPage({ width: 360, height: 740 })
  await phone.goto(`${BASE}/en/configurator.html`)
  assert.equal(await phone.getAttribute('html', 'lang'), 'en')
  assert.ok((await phone.textContent('h1')).includes('configurator'))
  await phone.click('[data-preset="team-full"]')
  for (const d of await phone.$$('details')) await d.evaluate(e => { e.open = true })
  assert.ok(await phone.isVisible('[data-prof="postgres"] details.why dd'), 'a profile says when to use it and when not')
  assert.ok(await phone.isVisible('[data-key="DOCS_AUTH"] details.why dd'), 'so does an option that is a real choice')
  assert.equal(await phone.evaluate(() => {
    const w = document.createTreeWalker(document.getElementById('form'), NodeFilter.SHOW_TEXT); let n; let c = 0
    while ((n = w.nextNode())) if (/^(null|undefined)$/.test(n.textContent.trim())) c++
    return c
  }), 0, 'an option without a guide shows nothing in its place')
  const widths = await phone.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
  assert.ok(widths[0] <= widths[1], `no sideways scroll at 360 px (${widths})`)
  assert.equal(await phone.getAttribute('a[aria-current="page"]', 'href'), '../en/configurator.html')  // its own entry in the navigation (owner 2026-12-15)
  if (SHOTS) {  // the configurator on the site with a shortcut taken, at the top, without the message
    for (const [vp, file] of [[{ width: 1440, height: 900 }, 'site-configurator-desktop.png'], [{ width: 390, height: 844 }, 'site-configurator-phone.png']]) {
      const s = await newPage(vp)
      await s.goto(`${BASE}/konfigurator.html`)
      await s.click('[data-preset="team-lan"]')
      await s.evaluate(() => { document.getElementById('toast').classList.remove('show'); window.scrollTo(0, 0) })
      await s.screenshot({ path: path.join(SHOTS, file) })
    }
  }
  for (const p of ['index.html', 'install.html', 'license.html', 'en/index.html', 'en/install.html', 'en/license.html']) {
    await phone.goto(`${BASE}/${p}`)
    const w = await phone.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth])
    assert.ok(w[0] <= w[1], `${p}: no sideways scroll at 360 px (${w})`)
  }
  const home = await newPage()
  await home.goto(`${BASE}/index.html`)
  if (SHOTS) await home.screenshot({ path: path.join(SHOTS, 'site-index.png') })
  await home.click('header.site a[href="demo/index.html"]')
  await home.waitForSelector('#root *', { timeout: 15000 })
  assert.deepEqual([...phone.errors, ...home.errors.filter(e => !/service ?worker|manifest/i.test(e))], [], 'no errors on the pages')

  step('not one request to another host')
  assert.deepEqual(foreign, [])
  console.log('configurator e2e: all passed')
} finally {
  await browser.close()
  server.close()
  fs.rmSync(OUT, { recursive: true, force: true })
}
