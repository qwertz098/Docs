import { describe, expect, it } from 'vitest'
import { editAmount, fmtAmount, parseAmount, splitCurrency } from './format'

describe('parseAmount', () => {
  it('reads the usual spellings in German and English', () => {
    for (const s of ['1.044,70', '1044,70', '1 044,70', '1044.70', '1,044.70', '€ 1.044,70', '1044,70 EUR']) expect(parseAmount(s, 'de')).toBe(1044.7)
    for (const s of ['1,044.70', '1044.70', '$1,044.70']) expect(parseAmount(s, 'en')).toBe(1044.7)
  })
  it('takes one separator by the language: a group of three digits or a decimal', () => {
    expect(parseAmount('1.044', 'de')).toBe(1044)
    expect(parseAmount('1,044', 'en')).toBe(1044)
    expect(parseAmount('1,04', 'de')).toBe(1.04)
    expect(parseAmount('1.044', 'en')).toBe(1.044)
    expect(parseAmount('1.000.000', 'en')).toBe(1000000)
  })
  it('knows empty, negative and nonsense', () => {
    expect(parseAmount('  ', 'de')).toBeNull()
    expect(parseAmount('-12,50', 'de')).toBe(-12.5)
    expect(parseAmount('−3', 'de')).toBe(-3)
    expect(parseAmount('12a', 'de')).toBeNaN()
    expect(parseAmount('1.2.3,4.5', 'de')).toBeNaN()
  })
})

describe('showing amounts', () => {
  it('formats in the chosen language (English by default) and keeps the currency', () => {
    expect(editAmount(1044.7)).toBe('1044.70')
    expect(editAmount(null)).toBe('')
    expect(fmtAmount(1044.7)).toBe('€1,044.70')
    expect(fmtAmount(5, 'chf')).toContain('CHF')
    expect(fmtAmount(null)).toBe('')
    expect(fmtAmount(2, 'NOT-A-CURRENCY')).toBe('2.00 NOT-A-CURRENCY')
  })
})

describe('splitCurrency', () => {
  it('finds a currency before or after the amount', () => {
    expect(splitCurrency('120,50 CHF')).toEqual(['120,50', 'CHF'])
    expect(splitCurrency('€ 12')).toEqual(['12', 'EUR'])
    expect(splitCurrency('usd1,044.70')).toEqual(['1,044.70', 'USD'])
    expect(splitCurrency('1.044,70')).toEqual(['1.044,70', null])
    expect(splitCurrency('')).toEqual(['', null])
    expect(splitCurrency('EUR 12 CHF')).toEqual(['EUR 12 CHF', null])
    expect(parseAmount(splitCurrency('1 044,70 GBP')[0], 'de')).toBe(1044.7)
  })
})
