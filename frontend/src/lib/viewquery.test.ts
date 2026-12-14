import { describe, expect, it } from 'vitest'
import { moreChips } from './filters'
import { compact, hasFilters, normalQuery, paramsToQuery, queryToParams } from './viewquery'

// every filter of document.list a view can hold (backend/tests/test_views.py EVERY, in the list form)
const EVERY = {
  q: 'Strom', mode: 'words', status: 'filed', tags: ['Haus'], tags_any: ['unpaid', 'todo'], tags_not: ['paid'], tags_exact: true, correspondents: ['Stadtwerke', 'HUK'],
  doc_types: ['invoice', 'contract'], space_id: 's1', space_ids: ['s1', 's2'], date_from: '2026-01-01', date_to: '2026-12-31', added_from: '2026-02-01',
  added_to: '2026-11-30', amount_min: 10.5, amount_max: 99, currency: 'CHF', duplicates: true, incomplete: true, has_asn: true,
  field_filters: [{ field: 'Zähler', op: 'contains', value: '42' }, { field: 'Beitrag', op: 'lt', value: 200, currency: 'EUR' }], place: 'Ordner 1',
  since_days: 30, year: 'current', todo: true, trash: true, sort: 'field:Zähler:desc', asn: 12, asn_range_id: 'r1', owner_id: 'u1', owner_app: 'erp',
  external_ref_kind: 'invoice', external_ref_id: 'R-1',
}

describe('filters ↔ view', () => {
  it('every filter a view holds comes back unchanged through the URL', () => {
    const p = queryToParams(EVERY)
    expect(paramsToQuery(p)).toEqual(EVERY)
    expect(hasFilters(p)).toBe(true)
    // and the URL the filter UI made comes back as the same URL
    expect(queryToParams(paramsToQuery(p)).toString()).toBe(p.toString())
  })
  it('the filter UI writes what the facets show', () => {
    const p = new URLSearchParams('tag=Haus&tag=Auto&correspondent=HUK&doc_type=invoice&status=inbox&dups=1&space=s9&from=2025-01-01&not=paid&sort=date')
    p.append('ff', JSON.stringify({ field: 'Ende', op: 'empty' }))
    expect(paramsToQuery(p)).toEqual({ tags: ['Haus', 'Auto'], correspondents: ['HUK'], doc_types: ['invoice'], status: 'inbox', duplicates: true,
      space_id: 's9', date_from: '2025-01-01', tags_not: ['paid'], sort: 'date', field_filters: [{ field: 'Ende', op: 'empty' }] })
    // any instead of all chosen tags
    expect(paramsToQuery(new URLSearchParams('tag=a&tag=b&tagmode=any'))).toEqual({ tags_any: ['a', 'b'] })
    expect(queryToParams({ tags_any: ['a', 'b'] }).toString()).toBe('tag=a&tag=b&tagmode=any')
    // the default search mode and order are not stored, a mode without a search neither
    expect(paramsToQuery(new URLSearchParams('q=x&mode=hybrid&sort=new'))).toEqual({ q: 'x' })
    expect(paramsToQuery(new URLSearchParams('mode=words&status=filed'))).toEqual({ status: 'filed' })
    // an amount range without a currency is in EUR, as the field shows
    expect(paramsToQuery(new URLSearchParams('amin=1,5'))).toEqual({ amount_min: 1.5, currency: 'EUR' })
  })
  it('the views that come with Docs open with their filters in the filter UI and stay the same when saved', () => {
    const tax = { tag: 'tax', year: 'current' }, statements = { doc_type: 'statement', sort: 'date' }, recent = { status: 'filed', since_days: 30 }
    expect(queryToParams(tax).toString()).toBe('year=current&tag=tax')
    expect(normalQuery(tax)).toEqual({ tags: ['tax'], year: 'current' })
    expect(normalQuery(statements)).toEqual({ doc_types: ['statement'], sort: 'date' })
    expect(normalQuery(recent)).toEqual(recent)
    expect(normalQuery({ todo: true, sort: 'due' })).toEqual({ todo: true, sort: 'due' })
    expect(normalQuery({ has_asn: true, sort: 'asn' })).toEqual({ has_asn: true, sort: 'asn' })
    expect(normalQuery({ trash: true })).toEqual({ trash: true })
    // single keys join their list without doubles; old views with empty values lose them
    expect(normalQuery({ tag: 'a', tags: ['a', 'b'], correspondent: 'X', correspondents: ['Y'] })).toEqual({ tags: ['a', 'b'], correspondents: ['X', 'Y'] })
    expect(normalQuery({ q: '', mode: 'hybrid', status: '', trash: false, tags: [], unknown: 1 })).toEqual({})
  })
  it('filters without a facet show as chips that remove only themselves', () => {
    let p = queryToParams({ year: 'last', since_days: 7, todo: true, has_asn: true, asn: 3, tags: ['x'], tags_any: ['a', 'b'], space_ids: ['s1'], owner_app: 'erp' })
    const update = (fn: (x: URLSearchParams) => void) => { const n = new URLSearchParams(p); fn(n); p = n }
    const labels = moreChips(p, update).map(c => c[0])
    expect(labels).toHaveLength(8)
    expect(labels).toContain('ASN 3')
    expect(labels).toContain('owner_app: erp')
    moreChips(p, update).find(c => c[0] === 'ASN 3')![1]()
    expect(paramsToQuery(p)).toEqual({ year: 'last', since_days: 7, todo: true, has_asn: true, tags: ['x'], tags_any: ['a', 'b'], space_ids: ['s1'], owner_app: 'erp' })
  })
  it('a URL that only says what the page shows has no filters', () => {
    expect(hasFilters(new URLSearchParams('view=1&edit=2&new=1&all=1&ask=1&mode=words'))).toBe(false)
    expect(compact({ mode: 'words' })).toEqual({})
  })
})
