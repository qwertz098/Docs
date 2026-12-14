import { describe, expect, it } from 'vitest'
import { conditionsOf, moreChips } from './filters'
import { paramsToQuery } from './viewquery'

describe('more filters in the URL', () => {
  it('turn into the document.list query', () => {
    const p = new URLSearchParams('from=2025-01-01&to=2025-12-31&amin=20&not=Haus&not=Auto&sort=field:Ende:desc')
    p.append('ff', JSON.stringify({ field: 'Ende', op: 'lt', value: 'today+30' }))
    p.append('ff', '{broken')
    const q = paramsToQuery(p)
    expect(q).toMatchObject({ date_from: '2025-01-01', date_to: '2025-12-31', amount_min: 20, currency: 'EUR', tags_not: ['Haus', 'Auto'], sort: 'field:Ende:desc' })
    expect(q.field_filters).toEqual([{ field: 'Ende', op: 'lt', value: 'today+30' }])  // a broken condition is left out
    expect(paramsToQuery(new URLSearchParams('amax=5&cur=CHF')).currency).toBe('CHF')
    expect(paramsToQuery(new URLSearchParams('')).currency).toBeUndefined()
  })
  it('show one chip each that removes only itself', () => {
    let p = new URLSearchParams('not=A&not=B')
    p.append('ff', JSON.stringify({ field: 'X', op: 'empty' }))
    p.append('ff', JSON.stringify({ field: 'Y', op: 'eq', value: 1 }))
    const update = (fn: (x: URLSearchParams) => void) => { const n = new URLSearchParams(p); fn(n); p = n }
    const chips = moreChips(p, update)
    expect(chips.length).toBe(4)
    chips[0][1]()  // ≠ A
    expect(p.getAll('not')).toEqual(['B'])
    moreChips(p, update)[1][1]()  // the first field condition
    expect(conditionsOf(p)).toEqual([{ field: 'Y', op: 'eq', value: 1 }])
  })
})
