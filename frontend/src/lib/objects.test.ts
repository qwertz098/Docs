import { describe, expect, it } from 'vitest'
import { vsYearBefore } from './objects'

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
