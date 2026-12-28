import { describe, expect, it } from 'vitest'
import { fold, highlight, hitCount, parseQuery } from './highlight'

const marked = (text: string, q: string) => highlight(text, q).filter(p => p.hit).map(p => p.text)

describe('search hits marked like the server matches them', () => {
  it('ignores case and accents, last word as a prefix', () => {
    expect(fold('Müller ÉTÉ')).toBe('muller ete')
    expect(fold('がっこう')).toBe('がっこう')  // Japanese marks stay (as SQLite's remove_diacritics)
    expect(marked('Herr Müller schickt die Rechnung, rechnet nach.', 'muller rech')).toEqual(['Müller', 'Rechnung', 'rechnet'])
    expect(marked('Rechnung Rechnungen', 'rechnung kunde')).toEqual(['Rechnung'])  // only the last word is a prefix
  })
  it('a phrase in quotes is marked as one span, in order only', () => {
    expect(marked('Sehr geehrte Damen und Herren, geehrte Sehr', '"sehr geehrte"')).toEqual(['Sehr geehrte'])
    expect(parseQuery('"sehr geehrte"')).toEqual([{ words: ['sehr', 'geehrte'], prefix: false }])
  })
  it('splits words at punctuation like the full text (12.03.2025 is three words in a row)', () => {
    expect(marked('Datum: 12.03.2025, Nr. RE-2025-001', '2025')).toEqual(['2025', '2025'])
    expect(marked('Datum: 12.03.2025', '12.03.2025')).toEqual(['12.03.2025'])
    expect(parseQuery('OR rechnung')).toEqual([{ words: ['rechnung'], prefix: true }])
  })
  it('returns only text: markup in a document stays text', () => {
    const parts = highlight('<img src=x onerror=alert(1)> Rechnung', 'rechnung')
    expect(parts.map(p => p.text).join('')).toBe('<img src=x onerror=alert(1)> Rechnung')
    expect(hitCount(parts)).toBe(1)
    expect(parts.every(p => typeof p.text === 'string')).toBe(true)
  })
  it('nothing to mark: one plain part', () => {
    expect(highlight('Text', '')).toEqual([{ text: 'Text', hit: false }])
    expect(highlight('Text', '"" ,,')).toEqual([{ text: 'Text', hit: false }])
    expect(highlight('', 'x')).toEqual([])
  })
  it("prefixes are filters, not words; a plural also marks its stem (the server's similar words)", () => {
    expect(marked('Steuer Haus', 'tag:Steuer korrespondent:"Haus und Hof" haus')).toEqual(['Haus'])
    expect(marked('Die Rechnung und Rechnungen', 'rechnungen')).toEqual(['Rechnung', 'Rechnungen'])
    expect(parseQuery('jahr:2025 feld:Zähler="Z 7" asn:12')).toEqual([])
  })
})
