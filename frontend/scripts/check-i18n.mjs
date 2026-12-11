// Checks every language against English: missing and extra keys, placeholders ({0}, plural blocks), plural options,
// and help topics. `--strict` makes missing translations an error (default: they fall back to English and are listed).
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
console.log(errors ? `${errors} error(s)` : `ok${warnings ? ` (${warnings} language(s) incomplete, English is shown there)` : ''}`)
process.exit(errors ? 1 : 0)
