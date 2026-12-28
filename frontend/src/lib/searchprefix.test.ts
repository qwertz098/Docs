import { describe, expect, it } from 'vitest'
import { prefixesFor, quoteValue, replaceToken, tokenAt, valueInsert, withoutPrefixes } from './searchprefix'

describe('search prefixes', () => {
  it('leaves the words to search for', () => {
    expect(withoutPrefixes('tag:"Haus und Hof" strom -tag:alt art:Rechnung jahr:2024-2025 feld:"Nr"=5 feld:Zähler~keller')).toBe('strom')
    expect(withoutPrefixes('http://example.org rechnung')).toBe('http://example.org rechnung')
  })
  it('finds the token at the caret', () => {
    const t = tokenAt('strom korrespondent:Stadt', 25)!
    expect(t.id).toBe('correspondent')
    expect(t.value).toBe('Stadt')
    expect(tokenAt('tag:"Haus u', 11)!.value).toBe('Haus u')
    expect(tokenAt('kor', 3)!.id).toBe(null)
    expect(prefixesFor('kor').map(p => p.id)).toEqual(['correspondent'])
    expect(prefixesFor('')).toEqual([])
  })
  it('puts the chosen value in, quoted when needed', () => {
    const t = tokenAt('strom tag:ha rest', 12)!
    expect(replaceToken('strom tag:ha rest', t, valueInsert(t, 'Haus und Hof'))).toEqual({ text: 'strom tag:"Haus und Hof" rest', caret: 25 })
    expect(quoteValue('Steuer')).toBe('Steuer')
    const f = tokenAt('feld:Zä', 7)!
    expect(valueInsert(f, 'Zähler')).toBe('feld:Zähler=')
  })
})
