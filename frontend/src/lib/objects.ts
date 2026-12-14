// Names of object kinds and cost categories: the built-in ones in the app's language (by code or key), the ones an
// administrator added as they were written.
import type { CostTable, ObjCategory, ObjKind } from '../api'
import { tMaybe } from '../i18n'
import { fmtAmount } from './format'

export const kindName = (code?: string | null, name?: string | null) => (code ? tMaybe(`obKind_${code}`) ?? name ?? code : name ?? '')

export function catName(kind: ObjKind | undefined, key?: string | null, fallback?: string): string {
  if (!key) return ''
  const c: ObjCategory | undefined = kind?.categories.find(x => x.key === key)
  return (c?.builtin || !c ? tMaybe(`obCat_${key}`) : undefined) ?? c?.name ?? fallback ?? key
}

/** Colours of the categories in the chart (stable per position). */
export const CAT_COLORS = ['#1F6FD1', '#E08A00', '#2E7D32', '#C62828', '#6A1B9A', '#00838F', '#8D6E63', '#5D6878', '#AD1457', '#9E9D24', '#3949AB', '#00796B']

/** The change of a year's total against the year before it ("+12 %"); empty when that year has no costs (a gap is
 * not bridged to an older year) or nothing to compare with. */
export function vsYearBefore(totals: Record<string, number>, year: number): string {
  const now = totals[year], before = totals[year - 1]
  if (now == null || before == null || before === 0) return ''
  const p = Math.round((now - before) / before * 100)
  return `${p > 0 ? '+' : ''}${p} %`
}

/** A year's costs as shown at its bar in the chart: the total in the main currency plus each other currency's total
 * ("€1,500.00 + CHF 500.00"), never added up; a year with costs only in another currency names those instead of
 * showing nothing. */
export function yearAmounts(tbl: Pick<CostTable, 'totals' | 'currency' | 'others'>, year: number): string {
  return [fmtAmount(tbl.totals[year], tbl.currency), ...Object.entries(tbl.others ?? {}).map(([c, by]) => fmtAmount(by[year], c))]
    .filter(Boolean).join(' + ')
}
