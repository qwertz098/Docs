import { describe, expect, it } from 'vitest'
import { applyGuess, type CsvMap } from './csv'

const base: CsvMap = { encoding: 'auto', delimiter: ';', header_row: 1, decimal: '.', date_format: 'YYYY-MM-DD', columns: { booking_date: 'Datum', amount: 'Wert' } }

describe('applyGuess (third review H2)', () => {
  it('takes the decimal sign and date format the data speak for', () => {
    expect(applyGuess(base, { decimal: ',', date_format: 'DD.MM.YYYY' }, new Set())).toEqual({ ...base, decimal: ',', date_format: 'DD.MM.YYYY' })
  })
  it('never overrides what the person chose', () => {
    expect(applyGuess(base, { decimal: ',', date_format: 'DD.MM.YYYY' }, new Set(['decimal']))).toEqual({ ...base, date_format: 'DD.MM.YYYY' })
    expect(applyGuess(base, { decimal: ',', date_format: 'DD.MM.YYYY' }, new Set(['decimal', 'date_format']))).toBeNull()
  })
  it('changes nothing when the guess is the mapping', () => {
    expect(applyGuess(base, { decimal: '.', date_format: 'YYYY-MM-DD' }, new Set())).toBeNull()
    expect(applyGuess(base, undefined, new Set())).toBeNull()
  })
})
