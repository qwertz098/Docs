// The extra filters of the document list in the URL (components/MoreFilters.tsx): the list query and the chips.
import type { FieldCond } from '../api'
import { t, type Key } from '../i18n'

/** The field conditions in the URL (one JSON text each, param `ff`). */
export function conditionsOf(params: URLSearchParams): FieldCond[] {
  return params.getAll('ff').flatMap(x => { try { return [JSON.parse(x) as FieldCond] } catch { return [] } })
}

/** The list query of the URL's extra filters. */
export function moreQuery(params: URLSearchParams): Record<string, unknown> {
  const g = (k: string) => params.get(k) || undefined
  const amount = params.get('amin') || params.get('amax')
  return {
    date_from: g('from'), date_to: g('to'), added_from: g('added_from'), added_to: g('added_to'),
    amount_min: g('amin'), amount_max: g('amax'), currency: amount ? (params.get('cur') || 'EUR') : g('cur'),
    tags_not: params.getAll('not'), field_filters: conditionsOf(params), sort: g('sort'),
  }
}

/** Chips of the active extra filters: [label, remove]. */
export function moreChips(params: URLSearchParams, update: (fn: (p: URLSearchParams) => void) => void): [string, () => void][] {
  const out: [string, () => void][] = []
  const drop = (...keys: string[]) => () => update(p => keys.forEach(k => p.delete(k)))
  if (params.get('from') || params.get('to')) out.push([`${t('date')}: ${params.get('from') ?? '…'} – ${params.get('to') ?? '…'}`, drop('from', 'to')])
  if (params.get('added_from') || params.get('added_to')) out.push([`${t('mfAdded')}: ${params.get('added_from') ?? '…'} – ${params.get('added_to') ?? '…'}`, drop('added_from', 'added_to')])
  if (params.get('amin') || params.get('amax')) out.push([`${t('amount')}: ${params.get('amin') ?? '…'} – ${params.get('amax') ?? '…'} ${params.get('cur') || 'EUR'}`, drop('amin', 'amax', 'cur')])
  for (const n of params.getAll('not')) out.push([`≠ ${n}`, () => update(p => { const rest = p.getAll('not').filter(x => x !== n); p.delete('not'); rest.forEach(x => p.append('not', x)) })])
  if (params.get('tagmode') === 'any') out.push([t('mfTagsAny'), drop('tagmode')])
  conditionsOf(params).forEach((c, i) => out.push([`${c.field} ${t(`mfOp_${c.op}` as Key)}${c.value != null && c.value !== '' ? ` ${String(c.value)}` : ''}`,
    () => update(p => { const rest = p.getAll('ff').filter((_, j) => j !== i); p.delete('ff'); rest.forEach(x => p.append('ff', x)) })]))
  if (params.get('sort')) out.push([`${t('mfSort')}: ${sortLabel(params.get('sort')!)}`, drop('sort')])
  return out
}

export const sortLabel = (s: string) => (s.startsWith('field:') ? `${s.split(':')[1]}${s.endsWith(':desc') ? ' ↓' : ''}` : t(`mfSort_${s}` as Key))
