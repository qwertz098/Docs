import { describe, expect, it } from 'vitest'
import { vsYearBefore, yearAmounts } from './objects'

describe('vsYearBefore', () => {
  it('compares a year with the year before it', () => {
    expect(vsYearBefore({ 2026: 110, 2025: 100 }, 2026)).toBe('+10 %')
    expect(vsYearBefore({ 2026: 90, 2025: 100 }, 2026)).toBe('-10 %')
  })
  it('shows nothing when the year before has no costs, instead of comparing with an older year', () => {
    expect(vsYearBefore({ 2025: 200, 2022: 100 }, 2025)).toBe('')
    expect(vsYearBefore({ 2025: 200 }, 2025)).toBe('')
    expect(vsYearBefore({ 2025: 200, 2024: 0 }, 2025)).toBe('')
  })
})

describe('yearAmounts', () => {
  const show = (y: number) => yearAmounts(tbl, y).replace(/\s/g, ' ')  // Intl puts a no-break space after CHF
  const tbl = { currency: 'EUR', totals: { 2026: 1500, 2025: 1000 }, others: { CHF: { 2026: 500, 2024: 350 } } }
  it('names the main total and each other currency on its own, never added up', () => {
    expect(show(2026)).toBe('€1,500.00 + CHF 500.00')
    expect(show(2025)).toBe('€1,000.00')
  })
  it('a year with costs only in another currency names them instead of nothing', () => {
    expect(show(2024)).toBe('CHF 350.00')
  })
})
