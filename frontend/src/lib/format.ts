// Amounts: one way to read what people type and one way to show them, in the chosen language.
// "1.044,70", "1044,70", "1,044.70", "1044.70" and "1 044,70" all read as 1044.7.
import { fmtNumber, getLang } from '../i18n'

function separators(lang: string): { decimal: string; group: string } {
  const parts = new Intl.NumberFormat(lang).formatToParts(12345.6)
  return { decimal: parts.find(p => p.type === 'decimal')?.value ?? '.', group: parts.find(p => p.type === 'group')?.value ?? ',' }
}

const SYMBOLS: Record<string, string> = { '€': 'EUR', '$': 'USD', '£': 'GBP', '¥': 'JPY' }
/** An amount as typed and the currency written before or after it ("120,50 CHF", "€ 12"), if any. */
export function splitCurrency(v: string): [string, string | null] {
  const m = /^\s*([A-Za-z]{3}|[€$£¥])?\s*([-−+]?[\d.,\s' ]*\d[\d.,]*)\s*([A-Za-z]{3}|[€$£¥])?\s*$/.exec(v)
  if (!m || (m[1] && m[3])) return [v, null]
  const c = m[1] ?? m[3]
  return [m[2], c ? SYMBOLS[c] ?? c.toUpperCase() : null]
}

/** The number in a typed amount, or null when the text is empty, or NaN when it is no number. */
export function parseAmount(input: string, lang = getLang()): number | null {
  let s = input.trim().replace(/[\s  ']/g, '').replace(/[€$£¥]|EUR|CHF|USD/gi, '')
  if (!s) return null
  const neg = /^[-−]/.test(s)
  s = s.replace(/^[-−+]/, '')
  if (!/^[\d.,]+$/.test(s)) return NaN
  const lastDot = s.lastIndexOf('.'), lastComma = s.lastIndexOf(',')
  let decimal: string | null
  if (lastDot >= 0 && lastComma >= 0) decimal = lastDot > lastComma ? '.' : ','
  else if (lastDot < 0 && lastComma < 0) decimal = null
  else {
    const sep = lastDot >= 0 ? '.' : ','
    const count = s.split(sep).length - 1
    const grouped = new RegExp(`^\\d{1,3}(\\${sep}\\d{3})+$`).test(s)
    // One separator: the language's decimal sign is a decimal; "1.044" in German or "1,044" in English is a group.
    if (count > 1) decimal = null
    else if (grouped && sep !== separators(lang).decimal) decimal = null
    else decimal = sep
  }
  const group = decimal === '.' ? ',' : decimal === ',' ? '.' : null
  let clean = group ? s.split(group).join('') : s.replace(/[.,]/g, '')
  if (decimal === ',') clean = clean.replace(',', '.')
  if ((clean.match(/\./g) ?? []).length > 1) return NaN
  const n = Number(clean)
  return Number.isFinite(n) ? (neg ? -n : n) : NaN
}

/** The amount as it is typed in a field: "486,20" (German), "486.20" (English), without grouping. */
export function editAmount(n: number | null | undefined): string {
  if (n == null || Number.isNaN(n)) return ''
  return n.toLocaleString(getLang(), { minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false })
}

/** The amount to read: "1.044,70 €" (German), "€1,044.70" (English). */
export function fmtAmount(a?: number | null, currency?: string | null): string {
  if (a == null) return ''
  const c = (currency || 'EUR').toUpperCase()
  try {
    return a.toLocaleString(getLang(), { style: 'currency', currency: c })
  } catch {
    return `${fmtNumber(a, 2)} ${c}`
  }
}
