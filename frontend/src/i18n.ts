// UI texts. One JSON file per language in ./locales (en.json is the base and always complete). A new language is a
// new file: it shows up in the language menu by itself, is loaded only when chosen, and missing keys fall back to
// English. `npm run check-i18n` checks every file against en.json (keys, placeholders, plural forms, help topics).
//
// Message syntax (a small ICU subset):
//   {0}, {1}                                   positional arguments
//   {0, plural, one {# page} other {# pages}}  plural by Intl.PluralRules; `=0 {…}` for exact numbers; # = the number
import { useSyncExternalStore } from 'react'
import en from './locales/en.json'

export type Key = keyof typeof en
type Dict = Partial<Record<Key, string>>

const loaders = import.meta.glob<Dict>(['./locales/*.json', '!./locales/en.json'], { import: 'default' })
const codeOf = (path: string) => path.slice(path.lastIndexOf('/') + 1, -'.json'.length)

/** Every language there is a file for, English first. */
export const LANGUAGES: string[] = ['en', ...Object.keys(loaders).map(codeOf).sort()]
const RTL = new Set(['ar', 'fa', 'he', 'ur'])

/** The name of a language in that language (Deutsch, Français, 日本語 …). */
export function languageName(code: string): string {
  try {
    const n = new Intl.DisplayNames([code], { type: 'language' }).of(code) ?? code
    return n.charAt(0).toLocaleUpperCase(code) + n.slice(1)
  } catch {
    return code
  }
}

let lang = 'en'
let dict: Dict = en
let plural = new Intl.PluralRules('en')
const listeners = new Set<() => void>()

function pick(wanted: readonly string[]): string {
  for (const w of wanted) {
    const l = w.toLowerCase()
    if (LANGUAGES.includes(l)) return l
    const base = l.split('-')[0]
    if (LANGUAGES.includes(base)) return base
  }
  return 'en'
}

async function load(code: string): Promise<Dict> {
  if (code === 'en') return en
  const loader = Object.entries(loaders).find(([p]) => codeOf(p) === code)?.[1]
  return loader ? await loader() : en
}

function apply(code: string, d: Dict) {
  lang = code
  dict = d
  plural = new Intl.PluralRules(code)
  document.documentElement.lang = code
  document.documentElement.dir = RTL.has(code) ? 'rtl' : 'ltr'
  listeners.forEach(f => f())
}

/** Choose the language before the first render: stored choice, else the browser's languages, else English. */
export async function initI18n(): Promise<void> {
  let stored: string | null = null
  try { stored = localStorage.getItem('docs.lang') } catch { /* storage blocked */ }
  const code = pick([...(stored ? [stored] : []), ...(navigator.languages ?? [navigator.language])])
  apply(code, await load(code))
}

export async function setLang(code: string): Promise<void> {
  if (!LANGUAGES.includes(code)) return
  const d = await load(code)
  try { localStorage.setItem('docs.lang', code) } catch { /* ignore */ }
  apply(code, d)
}

export function getLang(): string { return lang }

export function useLang(): string {
  return useSyncExternalStore(cb => { listeners.add(cb); return () => listeners.delete(cb) }, () => lang)
}

const PLURAL = /\{(\d+),\s*plural,\s*((?:(?:=\d+|zero|one|two|few|many|other)\s*\{[^{}]*\}\s*)+)\}/g
const OPTION = /(=\d+|zero|one|two|few|many|other)\s*\{([^{}]*)\}/g

/** Fill a message: plural blocks first, then {0}, {1} … Numbers in plural blocks are formatted for the language. */
export function format(message: string, args: readonly (string | number)[]): string {
  let s = message.replace(PLURAL, (_, i: string, body: string) => {
    const n = Number(args[Number(i)])
    const options: Record<string, string> = {}
    for (const m of body.matchAll(OPTION)) options[m[1]] = m[2]
    const chosen = options[`=${n}`] ?? options[Number.isFinite(n) ? plural.select(n) : 'other'] ?? options.other ?? ''
    return chosen.replace(/#/g, Number.isFinite(n) ? fmtNumber(n) : String(args[Number(i)] ?? ''))
  })
  args.forEach((a, i) => { s = s.split(`{${i}}`).join(String(a)) })
  return s
}

export function t(key: Key, ...args: (string | number)[]): string {
  return format(dict[key] ?? en[key] ?? key, args)
}

/** For keys built at run time (view_…, st_…): the text, or undefined when there is none. */
export function tMaybe(key: string, ...args: (string | number)[]): string | undefined {
  const m = (dict as Record<string, string>)[key] ?? (en as Record<string, string>)[key]
  return m === undefined ? undefined : format(m, args)
}

/** A text the server made in English with a code and its arguments (a restore's notes and errors): in the chosen
 * language where the app knows the code (rs_…), else as the server wrote it. */
export function jobText(x: { code?: string | null; args?: string[]; text: string }): string {
  return (x.code ? tMaybe(`rs_${x.code}`, ...(x.args ?? [])) : undefined) ?? x.text
}

// --- numbers, dates, sizes: always through Intl, in the chosen language (amounts: lib/format.ts) ------------------------------------

export function fmtNumber(n: number, digits?: number): string {
  return n.toLocaleString(lang, digits === undefined ? undefined : { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

/** A date (ISO "2026-12-11" or a full timestamp) in the language's short form. */
export function fmtDate(value: string | Date | null | undefined, withTime = false): string {
  if (!value) return ''
  const d = typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T12:00:00`) : new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  return withTime ? d.toLocaleString(lang, { dateStyle: 'medium', timeStyle: 'short' }) : d.toLocaleDateString(lang, { dateStyle: 'medium' })
}

export function fmtBytes(n: number): string {
  const units = ['byte', 'kilobyte', 'megabyte', 'gigabyte', 'terabyte']
  let i = 0
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++ }
  try {
    return n.toLocaleString(lang, { style: 'unit', unit: units[i], unitDisplay: 'short', maximumFractionDigits: i < 2 ? 0 : 1 })
  } catch {
    return `${fmtNumber(n)} ${['B', 'KB', 'MB', 'GB', 'TB'][i]}`
  }
}
