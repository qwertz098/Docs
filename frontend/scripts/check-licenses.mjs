// Fails when a package that ends up in the built web app has a licence outside the allowed list: the production
// dependencies in package-lock.json plus the Workbox parts the PWA plugin puts into the service worker.
// Allowed (Konventionen): MIT, Apache-2.0, BSD, ISC, Zlib; accepted exceptions: 0BSD, MIT-0, CC0-1.0.
// An expression passes when every AND part passes and, for OR, at least one choice. The Python side is checked by
// scripts/check_licenses.py; the texts are in THIRD_PARTY_NOTICES (scripts/third_party_notices.py).
import fs from 'node:fs'
import path from 'node:path'

const ALLOWED = new Set(['MIT', 'Apache-2.0', 'BSD', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC', 'Zlib', '0BSD', 'MIT-0', 'CC0-1.0'])
// Bundled into the service worker by the build (vite-plugin-pwa is a dev dependency, its runtime is not).
const BUILD_BUNDLED = ['workbox-core', 'workbox-precaching', 'workbox-routing', 'workbox-strategies']

const ok = expr => {
  const e = (expr || '').trim().replace(/^\((.*)\)$/, '$1')
  if (!e) return false
  if (/\bOR\b/.test(e)) return e.split(/\bOR\b/).some(x => ok(x))
  if (/\bAND\b/.test(e)) return e.split(/\bAND\b/).every(x => ok(x))
  return ALLOWED.has(e.replace(/[()]/g, '').trim())
}

const lock = JSON.parse(fs.readFileSync(path.resolve(import.meta.dirname, '../package-lock.json'), 'utf8'))
let count = 0
const bad = []
for (const [where, p] of Object.entries(lock.packages)) {
  if (!where) continue
  const name = where.split('node_modules/').pop()
  if ((p.dev || p.devOptional) && !BUILD_BUNDLED.includes(name)) continue
  count++
  if (!ok(p.license)) bad.push(`  ${name} ${p.version}: ${p.license ?? 'no licence given'}`)
}
if (bad.length) {
  console.error(`Licences outside the allowed list:\n${bad.join('\n')}`)
  process.exit(1)
}
console.log(`${count} web packages: licences ok`)
