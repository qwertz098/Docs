// The extra filters of the document list in the URL (components/MoreFilters.tsx): the field conditions and the chips
// (the list query of the whole URL: lib/viewquery.ts).
import type { FieldCond } from '../api'
import { t, type Key } from '../i18n'

/** The field conditions in the URL (one JSON text each, param `ff`). */
export function conditionsOf(params: URLSearchParams): FieldCond[] {
  return params.getAll('ff').flatMap(x => { try { return [JSON.parse(x) as FieldCond] } catch { return [] } })
}

/** Chips of the active extra filters: [label, remove]. */
export function moreChips(params: URLSearchParams, update: (fn: (p: URLSearchParams) => void) => void): [string, () => void][] {
  const out: [string, () => void][] = []
  const drop = (...keys: string[]) => () => update(p => keys.forEach(k => p.delete(k)))
  if (params.get('from') || params.get('to')) out.push([`${t('date')}: ${params.get('from') ?? '…'} – ${params.get('to') ?? '…'}`, drop('from', 'to')])
  if (params.get('added_from') || params.get('added_to')) out.push([`${t('mfAdded')}: ${params.get('added_from') ?? '…'} – ${params.get('added_to') ?? '…'}`, drop('added_from', 'added_to')])
  if (params.get('due_from') || params.get('due_to')) out.push([`${t('due')}: ${params.get('due_from') ?? '…'} – ${params.get('due_to') ?? '…'}`, drop('due_from', 'due_to')])
  if (params.get('amin') || params.get('amax')) out.push([`${t('amount')}: ${params.get('amin') ?? '…'} – ${params.get('amax') ?? '…'} ${params.get('cur') || 'EUR'}`, drop('amin', 'amax', 'cur')])
  else if (params.get('cur')) out.push([`${t('amount')}: ${params.get('cur')}`, drop('cur')])  // one currency alone (statistics)
  for (const n of params.getAll('not')) out.push([`≠ ${n}`, () => update(p => { const rest = p.getAll('not').filter(x => x !== n); p.delete('not'); rest.forEach(x => p.append('not', x)) })])
  if (params.get('tagmode') === 'any') out.push([t('mfTagsAny'), drop('tagmode')])
  if (params.get('exact') === '1') out.push([t('mfTagsExact'), drop('exact')])
  conditionsOf(params).forEach((c, i) => out.push([`${c.field} ${t(`mfOp_${c.op}` as Key)}${c.value != null && c.value !== '' ? ` ${String(c.value)}` : ''}`,
    () => update(p => { const rest = p.getAll('ff').filter((_, j) => j !== i); p.delete('ff'); rest.forEach(x => p.append('ff', x)) })]))
  if (params.get('sort')) out.push([`${t('mfSort')}: ${sortLabel(params.get('sort')!)}`, drop('sort')])
  // filters a view may hold that have no facet (views that come with Docs, views made by an agent): shown and removable
  if (params.getAll('any').length) out.push([t('mfAnyTag', params.getAll('any').join(', ')), drop('any')])
  if (params.get('year')) out.push([yearLabel(params.get('year')!), drop('year')])
  if (params.get('since')) out.push([t('mfSince', params.get('since')!), drop('since')])
  if (params.get('todo') === '1') out.push([t('view_todo'), drop('todo')])
  if (params.get('paper') === '1') out.push([t('view_paper'), drop('paper')])
  if (params.get('asn')) out.push([`ASN ${params.get('asn')}`, drop('asn')])
  if (params.getAll('spaces').length) out.push([`${t('spaces')} (${params.getAll('spaces').length})`, drop('spaces')])
  for (const [k, label] of [['asn_range', 'asn_range_id'], ['owner', 'owner_id'], ['app', 'owner_app'], ['ref_kind', 'external_ref_kind'], ['ref_id', 'external_ref_id']])
    if (params.get(k)) out.push([`${label}: ${params.get(k)}`, drop(k)])
  return out
}

export const yearLabel = (y: string) => (y === 'current' ? t('mfYearCurrent') : y === 'last' ? t('mfYearLast') : t('mfYear', y))

export const sortLabel = (s: string) => (s.startsWith('field:') ? `${s.split(':')[1]}${s.endsWith(':desc') ? ' ↓' : ''}` : t(`mfSort_${s}` as Key))
