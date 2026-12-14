// Checks every language against English: missing and extra keys, placeholders ({0}, plural blocks), plural options,
// help topics, and keys that no code uses any more. `--strict` makes missing translations an error (default: they fall
// back to English and are listed).
import fs from 'node:fs'
import path from 'node:path'

const root = path.resolve(import.meta.dirname, '../src')
const strict = process.argv.includes('--strict')
const read = f => JSON.parse(fs.readFileSync(f, 'utf8'))
const en = read(path.join(root, 'locales/en.json'))
const topics = [...fs.readFileSync(path.join(root, 'help/index.ts'), 'utf8').match(/TOPICS = \[([\s\S]*?)\]/)[1].matchAll(/'([\w-]+)'/g)].map(m => m[1])
const PLURAL = /\{(\d+),\s*plural,\s*((?:(?:=\d+|zero|one|two|few|many|other)\s*\{[^{}]*\}\s*)+)\}/g
const args = s => [...new Set([...s.replace(PLURAL, '{$1}').matchAll(/\{(\d+)\}/g)].map(m => m[1]))].sort().join(',')
let errors = 0, warnings = 0
const err = m => { errors++; console.log('  ERROR', m) }
const warn = m => { warnings++; console.log('  missing', m) }

for (const t of topics) if (!fs.existsSync(path.join(root, `help/en/${t}.md`))) err(`help/en/${t}.md (English help is the base)`)
// Every help text and locale file must be valid UTF-8 (a broken byte becomes U+FFFD in the build).
const utf8 = new TextDecoder('utf-8', { fatal: true })
for (const dir of ['help', 'locales']) {
  const walkText = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, f.name)
    if (f.isDirectory()) walkText(p)
    else if (/\.(md|json)$/.test(f.name)) { try { utf8.decode(fs.readFileSync(p)) } catch { err(`${path.relative(root, p)} is not valid UTF-8`) } }
  } }
  walkText(path.join(root, dir))
}
for (const file of fs.readdirSync(path.join(root, 'locales')).filter(f => f.endsWith('.json')).sort()) {
  const code = file.slice(0, -5)
  const d = read(path.join(root, 'locales', file))
  console.log(`${code}: ${Object.keys(d).length}/${Object.keys(en).length} texts`)
  for (const k of Object.keys(d)) {
    if (!(k in en)) { err(`${code}.${k} is not in en.json`); continue }
    if (args(d[k]) !== args(en[k])) err(`${code}.${k}: placeholders ${args(d[k]) || '-'} ≠ en ${args(en[k]) || '-'}`)
    for (const m of d[k].matchAll(PLURAL)) if (!/other\s*\{/.test(m[2])) err(`${code}.${k}: plural without "other"`)
    if ((d[k].match(/\{/g) || []).length !== (d[k].match(/\}/g) || []).length) err(`${code}.${k}: unbalanced braces`)
  }
  const missing = Object.keys(en).filter(k => !(k in d))
  if (missing.length) (strict ? err : warn)(`${code}: ${missing.length} texts (${missing.slice(0, 8).join(', ')}${missing.length > 8 ? ' …' : ''})`)
  if (code !== 'en') {
    const help = topics.filter(t => !fs.existsSync(path.join(root, `help/${code}/${t}.md`)))
    if (help.length) (strict ? err : warn)(`${code}: help ${help.join(', ')}`)
  }
}
// Keys the code never asks for: a key counts as used when it appears as a quoted literal ('key', "key", `key`), or fits
// a key built at run time: `st_${x}` (prefix), `box_${m}_hint` (prefix and suffix), `${kind}Hint` (suffix, with the
// middle part quoted somewhere in the code).
const code = []
const walk = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) {
  const p = path.join(d, f.name)
  if (f.isDirectory()) { if (!['locales', 'help'].includes(f.name)) walk(p) } else if (/\.(tsx?|mjs|js)$/.test(f.name)) code.push(fs.readFileSync(p, 'utf8'))
} }
walk(root)
const all = code.join('\n')
const literals = new Set([...all.matchAll(/['"`]([A-Za-z][\w-]*)['"`]/g)].map(m => m[1]))
const templates = [...all.matchAll(/`([A-Za-z_]*)\$\{[^}`]*\}([A-Za-z_]*)`/g)].map(m => [m[1], m[2]]).filter(([a, b]) => a || b)
const used = k => literals.has(k) || templates.some(([pre, suf]) => k.length > pre.length + suf.length && k.startsWith(pre) && k.endsWith(suf)
  && (pre || literals.has(k.slice(0, k.length - suf.length))))
const unused = Object.keys(en).filter(k => !used(k))
if (unused.length) err(`${unused.length} key(s) not used in the code: ${unused.join(', ')}`)

console.log(errors ? `${errors} error(s)` : `ok${warnings ? ` (${warnings} language(s) incomplete, English is shown there)` : ''}`)
process.exit(errors ? 1 : 0)
