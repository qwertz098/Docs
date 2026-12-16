// Every highlight frame stays whole: no focus ring, selection frame or field mark may be cut off by a scrolling box
// (owner 2026-12-16: „check mal alle highlight rahmen, dass sie nicht verschwinden“).
// Runs on the demo build at desktop and phone size, tabs through every screen and the dialogs of a document.
//
//   VITE_DEMO=1 npx vite build
//   node e2e/focus-rings.e2e.mjs
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'
const { chromium, devices } = createRequire(import.meta.url)('playwright')

const ROOT = new URL('../dist-demo/', import.meta.url).pathname
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json',
  '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' }
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname))
  const file = p.startsWith(ROOT) && fs.existsSync(p) && fs.statSync(p).isFile() ? p : path.join(ROOT, 'index.html')
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream' })
  fs.createReadStream(file).pipe(res)
}).listen(0)
const BASE = `http://127.0.0.1:${server.address().port}/`

// In the page: how far does the element's frame (outline, outer box-shadow) stick out of the box of every scrolling
// ancestor that holds the element itself? A frame cut while the element is whole is a fault.
const measure = (el, label) => {
  const cs = getComputedStyle(el)
  let ring = 0
  if (cs.outlineStyle !== 'none') ring = Math.max(ring, parseFloat(cs.outlineWidth) + parseFloat(cs.outlineOffset))
  for (const m of cs.boxShadow.matchAll(/(?:^|,)\s*(?:rgba?\([^)]*\)\s*)?(-?[\d.]+)px\s+(-?[\d.]+)px(?:\s+([\d.]+)px)?(?:\s+(-?[\d.]+)px)?(?![^,]*inset)/g)) {
    ring = Math.max(ring, parseFloat(m[4] ?? '0') + Math.max(Math.abs(parseFloat(m[1])), Math.abs(parseFloat(m[2]))))
  }
  if (ring <= 0.5) return null
  const r = el.getBoundingClientRect()
  if (!r.width || !r.height) return null
  for (let a = el.parentElement; a && a !== document.documentElement; a = a.parentElement) {
    const s = getComputedStyle(a)
    if (s.overflowX === 'visible' && s.overflowY === 'visible' && s.contain.indexOf('paint') < 0) continue
    const b = a.getBoundingClientRect()
    const left = b.left + a.clientLeft, top = b.top + a.clientTop
    const right = left + a.clientWidth, bottom = top + a.clientHeight
    // the element is out of sight here (scrolled away): no fault of the frame
    if (r.left < left - 0.5 || r.right > right + 0.5 || r.top < top - 0.5 || r.bottom > bottom + 0.5) return null
    const cut = []
    if (r.left - ring < left - 0.5 && s.overflowX !== 'visible') cut.push('left')
    if (r.right + ring > right + 0.5 && s.overflowX !== 'visible') cut.push('right')
    if (r.top - ring < top - 0.5 && s.overflowY !== 'visible') cut.push('top')
    if (r.bottom + ring > bottom + 0.5 && s.overflowY !== 'visible') cut.push('bottom')
    if (cut.length) {
      const name = x => x.tagName.toLowerCase() + (x.id ? '#' + x.id : '') + [...x.classList].map(c => '.' + c).join('')
      const what = el.getAttribute('aria-label') || el.getAttribute('data-testid') || el.textContent.trim().slice(0, 30) || el.getAttribute('name') || ''
      return `${label}: ${name(el)} „${what}“ cut ${cut.join('+')} by ${name(a)}`
    }
  }
  return null
}

const faults = new Set()
const tabThrough = async (page, where, scope = 'body') => {
  const count = await page.evaluate(s => document.querySelector(s)?.querySelectorAll(
    'a[href],button,input,select,textarea,summary,[tabindex]:not([tabindex="-1"])').length ?? 0, scope)
  const seen = new Set()
  await page.evaluate(s => { const x = document.querySelector(s); x?.setAttribute('tabindex', '-1'); x?.focus() }, scope)
  for (let i = 0; i < Math.min(count + 5, 260); i++) {
    await page.keyboard.press('Tab')
    const r = await page.evaluate(([fn, label, s]) => {
      const el = document.activeElement
      if (!el || el === document.body || !document.querySelector(s)?.contains(el)) return { done: true }
      const f = new Function('return ' + fn)()
      return { key: el.outerHTML.slice(0, 200), fault: f(el, label) }
    }, [measure.toString(), where, scope])
    if (r.done || seen.has(r.key)) break
    seen.add(r.key)
    if (r.fault) faults.add(r.fault)
  }
}
// highlight frames that are not focus: selections, field marks, active options
const marked = async (page, where) => {
  for (const f of await page.evaluate(([fn, label]) => {
    const m = new Function('return ' + fn)()
    return [...document.querySelectorAll('.tile.selected,.form-box.on,.card.acc.sel,.options li.active,.page-tile.drop-here,.facet-item.on')]
      .map(el => { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); return m(el, label + ' (marked)') }).filter(Boolean)
  }, [measure.toString(), where])) faults.add(f)
}

const browser = await chromium.launch()
for (const [size, opts] of [['desktop', { viewport: { width: 1280, height: 800 } }], ['phone', { ...devices['iPhone 13'] }]]) {
  const ctx = await browser.newContext({ locale: 'en-US', ...opts })
  const page = await ctx.newPage()
  page.on('pageerror', e => faults.add(`${size}: page error ${e.message}`))
  const go = async hash => { await page.goto(`${BASE}#${hash}`); await page.waitForLoadState('networkidle'); await page.waitForTimeout(250) }
  await page.goto(BASE)
  await page.evaluate(() => localStorage.setItem('docs.lang', 'en'))
  for (const route of ['/', '/documents', '/tags', '/help', '/tasks', '/ask', '/objects', '/accounts', '/scan', '/sources', '/shared-inbox', '/settings', '/admin']) {
    await go(route)
    await tabThrough(page, `${size} ${route}`)
    await marked(page, `${size} ${route}`)
    // every tab of settings and admin
    if (route === '/settings' || route === '/admin') {
      const tabs = await page.locator('.settings-tab').count()
      for (let t = 0; t < tabs; t++) {
        await page.locator('.settings-tab').nth(t).click()
        await page.waitForTimeout(200)
        await tabThrough(page, `${size} ${route} tab ${t + 1}`)
      }
    }
  }
  // the documents and their dialogs
  const ids = await page.evaluate(async () => {
    const out = []
    for (const q of ['status=inbox', 'all=1']) out.push(...(await (await fetch(`/api/v1/documents?limit=500&${q}`)).json()).items.map(x => [x.id, x.title]))
    return out
  })
  const pick = ['Antrag auf Kostenerstattung', 'Mietvertrag Wohnung', 'Rechnung Schrauben M6'].map(t => ids.find(x => x[1] === t)).filter(Boolean)
  for (const [id, title] of pick) {
    await go(`/documents/${id}`)
    await tabThrough(page, `${size} document ${title}`)
    // on a phone the actions are in a sheet behind the floating button
    if (size === 'phone') {
      await page.getByTestId('doc-actions').click()
      await page.getByTestId('doc-sheet').waitFor()
      await tabThrough(page, `${size} document ${title} actions`, 'dialog[open]')
      await page.keyboard.press('Escape')
      await page.waitForTimeout(150)
    }
    for (const name of [/^Pages/, /Fill in form/, /Merge|Combine/, /Share/, /Reply/, /Download/]) {
      if (size === 'phone') { await page.getByTestId('doc-actions').click(); await page.getByTestId('doc-sheet').waitFor() }
      const b = page.getByRole('button', { name }).first()
      if (!(await b.isVisible().catch(() => false))) { if (size === 'phone') await page.keyboard.press('Escape'); continue }
      await b.click()
      const dlg = page.locator('dialog[open]').last()
      if (!(await dlg.isVisible().catch(() => false))) continue
      await page.waitForTimeout(400)
      await tabThrough(page, `${size} document ${title} dialog ${name}`, 'dialog[open]')
      await marked(page, `${size} document ${title} dialog ${name}`)
      await page.keyboard.press('Escape')
      const discard = page.getByRole('button', { name: 'Discard' })
      if (await discard.isVisible().catch(() => false)) await discard.click()
      await page.waitForTimeout(150)
    }
  }
  // a selection in the list
  await go('/documents')
  const check = page.locator('.tile-check input').first()
  if (await check.count()) { await check.check({ force: true }); await marked(page, `${size} /documents selection`) }
  await ctx.close()
}
await browser.close()
server.close()
if (faults.size) { console.log([...faults].join('\n')); console.log(`focus rings: ${faults.size} cut`); process.exit(1) }
console.log('focus rings: ok')
