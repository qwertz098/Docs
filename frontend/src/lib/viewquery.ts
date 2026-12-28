// The document list's URL ↔ the filters of a saved view (document.list query). Every filter the list takes has a
// place in the URL, so a view opened with "Change filters" shows its filters in the normal filter UI (facets, more
// filters, chips) and "Update view" stores them back unchanged. Views that come with Docs use the single keys of the
// list (`tag`, `doc_type`, `correspondent`); they become the lists (`tags`, `doc_types`, `correspondents`), which find
// the same documents.
import type { FieldCond } from '../api'
import { conditionsOf } from './filters'

/** URL params that hold a filter (all others – view, edit, new, all, ask – say what the page shows). */
export const FILTER_PARAMS = ['q', 'mode', 'status', 'trash', 'tag', 'tagmode', 'exact', 'any', 'not', 'correspondent', 'doc_type', 'place', 'space', 'spaces',
  'dups', 'incomplete', 'from', 'to', 'added_from', 'added_to', 'due_from', 'due_to', 'amin', 'amax', 'cur', 'ff', 'sort', 'todo', 'since', 'year', 'paper', 'asn',
  'asn_range', 'owner', 'app', 'ref_kind', 'ref_id', 'literal', 'aiterms'] as const

/** Single values: URL param ↔ query key (text). */
const TEXT: [string, string][] = [['q', 'q'], ['status', 'status'], ['place', 'place'], ['space', 'space_id'], ['from', 'date_from'], ['to', 'date_to'],
  ['added_from', 'added_from'], ['added_to', 'added_to'], ['due_from', 'due_from'], ['due_to', 'due_to'], ['sort', 'sort'], ['year', 'year'], ['asn_range', 'asn_range_id'], ['owner', 'owner_id'],
  ['app', 'owner_app'], ['ref_kind', 'external_ref_kind'], ['ref_id', 'external_ref_id']]
/** Yes/no filters: URL param (=1) ↔ query key. */
const FLAG: [string, string][] = [['trash', 'trash'], ['dups', 'duplicates'], ['incomplete', 'incomplete'], ['todo', 'todo'], ['paper', 'has_asn'], ['exact', 'tags_exact'],
  ['aiterms', 'expand_ai']]
/** Numbers: URL param ↔ query key. */
const NUM: [string, string][] = [['amin', 'amount_min'], ['amax', 'amount_max'], ['since', 'since_days'], ['asn', 'asn']]
/** Lists: URL param (repeated) ↔ query key. */
const LIST: [string, string][] = [['correspondent', 'correspondents'], ['doc_type', 'doc_types'], ['not', 'tags_not'], ['spaces', 'space_ids']]

const empty = (v: unknown) => v === undefined || v === null || v === '' || v === false || (Array.isArray(v) && v.length === 0)
const num = (s: string) => { const n = Number(s.replace(',', '.')); return Number.isFinite(n) ? n : s }
const list = (v: unknown): string[] => (Array.isArray(v) ? v.map(String) : empty(v) ? [] : [String(v)])

/** Leaves out empty values (and the default search mode): what a view stores. */
export function compact(q: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(q)) if (!empty(v) && !(k === 'mode' && (v === 'hybrid' || !q.q)) && !(k === 'sort' && v === 'new')) out[k] = v
  return out
}

/** The document.list query of the URL's filters (compact: no empty values). */
export function paramsToQuery(params: URLSearchParams): Record<string, unknown> {
  const q: Record<string, unknown> = {}
  for (const [p, k] of TEXT) q[k] = params.get(p) || undefined
  for (const [p, k] of FLAG) q[k] = params.get(p) === '1' || undefined
  for (const [p, k] of NUM) q[k] = params.get(p) ? num(params.get(p)!) : undefined
  for (const [p, k] of LIST) q[k] = params.getAll(p)
  const chosen = params.getAll('tag'), any = params.getAll('any')
  if (params.get('tagmode') === 'any') q.tags_any = [...chosen, ...any.filter(x => !chosen.includes(x))]
  else { q.tags = chosen; q.tags_any = any }
  if (q.q) q.mode = params.get('mode') || undefined
  // amounts are compared within one currency: a range without a currency means EUR, as the field shows
  q.currency = params.get('cur') || (params.get('amin') || params.get('amax') ? 'EUR' : undefined)
  q.field_filters = conditionsOf(params)
  const out = compact(q)
  if (params.get('literal') === '1' && out.q) out.expand = false  // the words only as written (no similar words)
  return out
}

/** The URL params of a view's filters (any document.list query; keys the list does not know are left out). */
export function queryToParams(query: Record<string, unknown>): URLSearchParams {
  const p = new URLSearchParams()
  const set = (k: string, v: unknown) => { if (!empty(v)) p.set(k, String(v)) }
  for (const [k, key] of TEXT) set(k, query[key])
  if (query.q && query.mode && query.mode !== 'hybrid') p.set('mode', String(query.mode))
  for (const [k, key] of FLAG) if (query[key] === true || query[key] === 'true') p.set(k, '1')
  if (query.expand === false || query.expand === 'false') p.set('literal', '1')
  for (const [k, key] of NUM) set(k, query[key])
  set('cur', query.currency)
  // the single keys of the views that come with Docs (and of older views) join their lists
  const tags = [...list(query.tag), ...list(query.tags)], anyOf = list(query.tags_any)
  const uniq = (xs: string[]) => [...new Set(xs)]
  if (!tags.length && anyOf.length) { uniq(anyOf).forEach(x => p.append('tag', x)); p.set('tagmode', 'any') }
  else { uniq(tags).forEach(x => p.append('tag', x)); uniq(anyOf).forEach(x => p.append('any', x)) }
  const lists: Record<string, string[]> = {
    correspondent: [...list(query.correspondent), ...list(query.correspondents)], doc_type: [...list(query.doc_type), ...list(query.doc_types)],
    not: list(query.tags_not), spaces: list(query.space_ids),
  }
  for (const [k, xs] of Object.entries(lists)) uniq(xs).forEach(x => p.append(k, x))
  for (const c of (Array.isArray(query.field_filters) ? query.field_filters : []) as FieldCond[]) p.append('ff', JSON.stringify(c))
  return p
}

/** The same filters, written the way paramsToQuery writes them (for comparing a view with the URL). */
export const normalQuery = (query: Record<string, unknown>) => paramsToQuery(queryToParams(query))

/** Whether the URL holds any filter. */
export const hasFilters = (params: URLSearchParams) => FILTER_PARAMS.some(k => k !== 'mode' && params.has(k))
