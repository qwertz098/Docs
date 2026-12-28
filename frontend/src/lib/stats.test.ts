import { describe, expect, it } from 'vitest'
import { listLink, periodDays } from './stats'
import { paramsToQuery } from './viewquery'

describe('statistics links', () => {
  it('gives the days of a month (leap years too) and of a year', () => {
    expect(periodDays('2026-02')).toEqual(['2026-02-01', '2026-02-28'])
    expect(periodDays('2024-02')).toEqual(['2024-02-01', '2024-02-29'])
    expect(periodDays('2026-12')).toEqual(['2026-12-01', '2026-12-31'])
    expect(periodDays('2025')).toEqual(['2025-01-01', '2025-12-31'])
  })
  it('links to the list with exactly the filters asked for', () => {
    const to = listLink({ space_id: 's1', tags: ['Haus'], date_from: '2026-01-01', date_to: '2026-12-31', currency: 'CHF', due_from: '2026-12-28', due_to: '2027-01-27' })
    expect(to.startsWith('/documents?')).toBe(true)
    const q = paramsToQuery(new URLSearchParams(to.split('?')[1]))
    expect(q).toEqual({ space_id: 's1', tags: ['Haus'], date_from: '2026-01-01', date_to: '2026-12-31', currency: 'CHF', due_from: '2026-12-28', due_to: '2027-01-27' })
    expect(listLink({})).toBe('/documents')
    expect(listLink({ space_id: undefined, doc_types: ['invoice'] })).toBe('/documents?doc_type=invoice')
  })
})
