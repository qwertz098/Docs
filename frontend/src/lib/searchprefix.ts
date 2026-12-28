// Prefixes in the search field (backend/app/searchterms.py): tag:, korrespondent:/correspondent:, art:/type:, jahr:/year:,
// bereich:/space:, feld:Name=Wert, asn:; a minus excludes a tag; values with blanks in quotes. The server turns them into
// the list's filters; here: the help, the completion of the value at the caret, and the words left to mark as hits.
import { getLang } from '../i18n'

export type PrefixId = 'tag' | 'correspondent' | 'type' | 'year' | 'space' | 'field' | 'asn'

/** Every word the server takes, for each prefix (the first German and the first English one are shown). */
export const PREFIXES: { id: PrefixId; de: string; en: string; also: string[]; example: { de: string; en: string } }[] = [
  { id: 'tag', de: 'tag', en: 'tag', also: ['tags', 'schlagwort'], example: { de: 'tag:Steuer', en: 'tag:Tax' } },
  { id: 'correspondent', de: 'korrespondent', en: 'correspondent', also: ['von', 'from'], example: { de: 'korrespondent:"Stadtwerke Beispielstadt"', en: 'correspondent:"City Utilities"' } },
  { id: 'type', de: 'art', en: 'type', also: ['typ', 'dokumentart'], example: { de: 'art:Rechnung', en: 'type:invoice' } },
  { id: 'year', de: 'jahr', en: 'year', also: [], example: { de: 'jahr:2025', en: 'year:2023-2025' } },
  { id: 'space', de: 'bereich', en: 'space', also: [], example: { de: 'bereich:privat', en: 'space:Company' } },
  { id: 'field', de: 'feld', en: 'field', also: [], example: { de: 'feld:Zähler=Z-77', en: 'field:Kilometers>1000' } },
  { id: 'asn', de: 'asn', en: 'asn', also: [], example: { de: 'asn:123', en: 'asn:123' } },
]
const BY_WORD = new Map<string, PrefixId>()
for (const p of PREFIXES) for (const w of [p.de, p.en, ...p.also]) BY_WORD.set(w, p.id)
const WORDS = [...BY_WORD.keys()].sort((a, b) => b.length - a.length).join('|')
const PREFIX_RE = new RegExp(`(?<!\\S)-?(?:${WORDS}):(?:"[^"]*"(?:!=|=|~|<|>)(?:"[^"]*"|\\S*)|"[^"]*"|„[^“”]*[“”]|“[^”]*”|[^\\s"]*"[^"]*"|\\S*)`, 'giu')

/** The prefix word shown in the app's language (German words in German, English ones elsewhere). */
export const shownWord = (p: (typeof PREFIXES)[number]) => (getLang() === 'de' ? p.de : p.en)

/** The search text without its prefixes: what is left to search for (and to mark in the hits). */
export function withoutPrefixes(q: string): string {
  return (q ?? '').replace(PREFIX_RE, ' ').replace(/\s+/g, ' ').trim()
}

/** A value as it goes after the colon: in quotes when it has blanks, quotes or colons. */
export const quoteValue = (v: string) => (/[\s":]/.test(v) || !v ? `"${v.replace(/"/g, '')}"` : v)

export type Token = { start: number; end: number; neg: string; word: string; id: PrefixId | null; value: string }

/** The token at the caret: a prefix with the value typed so far (`id` set), or a plain word (`id` null). */
export function tokenAt(text: string, caret: number): Token | null {
  const before = text.slice(0, caret)
  const m = before.match(/(?:^|\s)(-?)([\p{L}]+):("[^"]*|[^\s"]*)$/u)
  if (m) {
    const start = caret - m[0].length + (m[0].length - m[0].trimStart().length)
    const id = BY_WORD.get(m[2].toLowerCase()) ?? null
    return id ? { start, end: endOf(text, caret), neg: m[1], word: m[2], id, value: m[3].replace(/^"/, '') } : null
  }
  const w = before.match(/(?:^|\s)(-?)([\p{L}]*)$/u)
  if (!w) return null
  return { start: caret - w[2].length - w[1].length, end: endOf(text, caret), neg: w[1], word: w[2], id: null, value: '' }
}

const endOf = (text: string, caret: number) => { const rest = text.slice(caret).match(/^[^\s]*/); return caret + (rest ? rest[0].length : 0) }

/** Prefixes whose word starts with what is typed (at least one letter). */
export function prefixesFor(word: string): (typeof PREFIXES)[number][] {
  const w = word.toLowerCase()
  if (!w) return []
  return PREFIXES.filter(p => [p.de, p.en, ...p.also].some(x => x.startsWith(w) && x !== w))
}

/** The text with the token replaced by `insert` (and one blank after it); the caret goes behind it. */
export function replaceToken(text: string, tok: Token, insert: string): { text: string; caret: number } {
  const after = text.slice(tok.end).replace(/^\s*/, '')
  const head = text.slice(0, tok.start) + insert
  const glue = insert.endsWith(':') ? '' : ' '
  return { text: head + glue + after, caret: head.length + glue.length }
}

/** What a chosen value becomes: `tag:"Haus und Hof"` (a field gets its `=`, the value is typed then). */
export function valueInsert(tok: Token, value: string): string {
  return tok.id === 'field' ? `${tok.neg}${tok.word}:${quoteValue(value)}=` : `${tok.neg}${tok.word}:${quoteValue(value)}`
}
