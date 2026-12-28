// Search hits marked in text, by the rules of the server's full text (backend/app/search.py): words are split at
// everything that is not a letter or digit, case and accents do not matter, the last word also matches as a prefix,
// "words in quotes" must follow each other. Only text parts come out – the caller renders them as text nodes (React
// escapes them), so a document's text never becomes markup.

import { withoutPrefixes } from './searchprefix'

export type Part = { text: string; hit: boolean }
type Group = { words: string[]; prefix: boolean; stem?: string }

// The server's similar words (searchterms.stem): a word of five letters or more also matches its stem as a prefix.
const SUFFIXES: [string, string][] = [['innen', ''], ['ungen', 'ung'], ['ies', 'y'], ['nen', ''], ['en', ''], ['er', ''], ['es', ''], ['e', ''], ['n', ''], ['s', '']]
export function stem(w: string): string {
  for (const [suf, repl] of SUFFIXES) if (w.endsWith(suf) && w.length - suf.length + repl.length >= 4) return w.slice(0, -suf.length) + repl
  return w
}

const TOKEN = /[\p{L}\p{M}\p{N}]+/gu

/** Lower case without accents (NFKD, the combining diacritics of Latin, Greek and Cyrillic removed), as
 * `search.fold` does on the server; the marks of other scripts (Japanese dakuten …) stay. */
export function fold(s: string): string {
  return s.normalize('NFKD').replace(/[\u0300-\u036f]+/g, '').normalize('NFC').toLowerCase()
}

const words = (s: string): string[] => fold(s).match(TOKEN) ?? []

/** The query as groups of words: several words in a group are a phrase; only the last group is a prefix. */
export function parseQuery(query: string): Group[] {
  const groups: Group[] = []
  const q = withoutPrefixes(query ?? '')  // tag:, jahr: … are filters, not words
  const parts = q.split(/("[^"]*")/)
  for (const part of parts) {
    if (part.length >= 2 && part.startsWith('"') && part.endsWith('"')) {
      const ws = words(part.slice(1, -1))
      if (ws.length) groups.push({ words: ws, prefix: false })
      continue
    }
    for (const w of part.replace(/"/g, ' ').split(/\s+/)) {
      if (!w || w === 'OR') continue
      const ws = words(w)
      if (ws.length) groups.push({ words: ws, prefix: false, ...(ws.length === 1 && ws[0].length >= 5 && !/\d/.test(ws[0]) && stem(ws[0]) !== ws[0] ? { stem: stem(ws[0]) } : {}) })
    }
  }
  if (groups.length && !q.trimEnd().endsWith('"')) groups[groups.length - 1].prefix = true
  return groups
}

/** The text cut into parts, the hits marked; at most `max` hits (a long text stays quick). */
export function highlight(text: string, q: string, max = 2000): Part[] {
  const groups = parseQuery(q)
  if (!text || !groups.length) return text ? [{ text, hit: false }] : []
  const tokens: { start: number; end: number; w: string }[] = []
  for (const m of text.matchAll(TOKEN)) tokens.push({ start: m.index, end: m.index + m[0].length, w: fold(m[0]) })
  const spans: [number, number][] = []
  for (let i = 0; i < tokens.length && spans.length < max; i++) {
    for (const g of groups) {
      const n = g.words.length
      if (i + n > tokens.length) continue
      let ok = true
      for (let j = 0; j < n && ok; j++) {
        const t = tokens[i + j].w, w = g.words[j]
        ok = (j === n - 1 && g.prefix ? t.startsWith(w) : t === w) || (!!g.stem && t.startsWith(g.stem))
      }
      if (ok) { spans.push([tokens[i].start, tokens[i + n - 1].end]); break }
    }
  }
  const out: Part[] = []
  let at = 0
  for (const [s, e] of spans) {
    if (s < at) continue  // overlaps the previous hit (a phrase)
    if (s > at) out.push({ text: text.slice(at, s), hit: false })
    out.push({ text: text.slice(s, e), hit: true })
    at = e
  }
  if (at < text.length) out.push({ text: text.slice(at), hit: false })
  return out
}

/** How many hits `highlight` marks. */
export const hitCount = (parts: Part[]): number => parts.reduce((n, p) => n + (p.hit ? 1 : 0), 0)
