// No text runs out of its box (owner 2026-12-16: „Kommunikationspartner schraibt aus dem tile heraus“ – „löse es
// allgemein“): on every screen, in German (long compound words) and English, at desktop, narrow window and phone size,
// every element whose text is wider than its own box while the box lets it show (overflow visible, no ellipsis) is a
// fault. Runs on the demo build.
//
//   VITE_DEMO=1 npx vite build
//   node e2e/overflow.e2e.mjs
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

// In the page: text that shows outside a box around it. A long word in a flex item widens the item itself, so the text
// is checked against every box around it up to the first one that scrolls (scrolling is fine); text cut off by a box
// that hides overflow is a fault too, unless it ends in an ellipsis on purpose.
const overflowing = () => {
  const out = []
  const ellipsis = el => { for (let a = el; a && a !== document.body; a = a.parentElement) if (getComputedStyle(a).textOverflow === 'ellipsis') return true; return false }
  for (const el of document.querySelectorAll('body *')) {
    if (el.closest('svg, pre, code, textarea, input, select, option, [aria-hidden="true"], .sr-only, dialog:not([open]), .toast')) continue
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
    if (!own) continue
    const cs = getComputedStyle(el)
    if (cs.visibility === 'hidden' || cs.display === 'none' || ellipsis(el)) continue
    const range = document.createRange()
    range.selectNodeContents(el)
    const t = range.getBoundingClientRect()
    if (!t.width || !t.height) continue
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const ac = getComputedStyle(a)
      if (ac.position === 'fixed' || ac.display === 'contents') continue
      if (['auto', 'scroll'].includes(ac.overflowX)) break  // inside a box that scrolls sideways: fine
      const r = a.getBoundingClientRect()
      if (!r.width) continue
      if (t.right > r.right + 1.5 || t.left < r.left - 1.5) {
        const text = el.textContent.trim().replace(/\s+/g, ' ').slice(0, 50)
        out.push(`„${text}“ (${el.tagName.toLowerCase()}) out of ${a.tagName.toLowerCase()}.${[...a.classList].join('.')}: ${Math.round(t.width)}px in ${Math.round(r.width)}px`)
        break
      }
    }
  }
  return out
}

const faults = new Set()
const browser = await chromium.launch()
const SIZES = [['desktop', { viewport: { width: 1280, height: 800 } }], ['narrow', { viewport: { width: 820, height: 800 } }], ['phone', { ...devices['iPhone 13'] }]]
for (const lang of ['de', 'en']) {
  for (const [size, opts] of SIZES) {
    const ctx = await browser.newContext({ locale: lang === 'de' ? 'de-DE' : 'en-US', ...opts })
    const page = await ctx.newPage()
    page.on('pageerror', e => faults.add(`${lang} ${size}: page error ${e.message}`))
    const go = async hash => { await page.goto(`${BASE}#${hash}`); await page.waitForLoadState('networkidle'); await page.waitForTimeout(250) }
    await page.goto(BASE)
    await page.evaluate(l => localStorage.setItem('docs.lang', l), lang)
    // long words where they hurt most: a long correspondent and title on every document (the demo keeps them while
    // the page is not reloaded; the routes below change only the hash)
    await go('/')
    await page.evaluate(async () => {
      const items = (await (await fetch('/api/v1/documents?limit=500&all=1')).json()).items
      for (const d of items) await fetch(`/api/v1/documents/${d.id}`, { method: 'PATCH', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ correspondent: 'Grundstücksverwaltungsgesellschaft Nordheimer Kommunikationspartner', title: `Nebenkostenabrechnungsvorauszahlungsbescheid ${d.title}` }) })
    })
    if (process.env.NO_WRAP) await page.addStyleTag({ content: '*{hyphens:manual!important;overflow-wrap:normal!important;word-break:normal!important}' })
    const check = async where => { for (const f of await page.evaluate(overflowing)) faults.add(`${lang} ${size} ${where}: ${f}`) }
    for (const route of ['/', '/documents', '/tags', '/help', '/tasks', '/objects', '/accounts', '/scan', '/sources', '/shared-inbox', '/settings', '/admin']) {
      await go(route)
      await check(route)
      if (route === '/settings' || route === '/admin') {
        const tabs = await page.locator('.settings-tab').count()
        for (let t = 0; t < tabs; t++) {
          await page.locator('.settings-tab').nth(t).click()
          await page.waitForTimeout(200)
          await check(`${route} tab ${t + 1}`)
        }
      }
    }
    const ids = await page.evaluate(async () => (await (await fetch('/api/v1/documents?limit=500&all=1')).json()).items.map(x => x.id))
    for (const id of ids.slice(0, 8)) {
      await go(`/documents/${id}`)
      await check(`document ${id}`)
    }
    await ctx.close()
  }
}
await browser.close()
server.close()
if (faults.size) {
  console.log([...faults].join('\n'))
  console.log(`${faults.size} texts run out of their box`)
  process.exit(1)
}
console.log('overflow e2e: no text runs out of its box')
