import { describe, expect, it } from 'vitest'
import type { DocDetail } from '../api'
import { hasPages, pageCount, pagesLabel, turnOf } from './pages'

const doc = (content_type: string, pages: number | null = null, rotation: Record<string, number> = {}) => ({
  rotation, files: [{ id: 'f', role: 'main', version: 1, filename: 'x', content_type, size_bytes: 1, sha256: 'a', pages }],
}) as unknown as DocDetail

describe('pages', () => {
  it('names runs of pages', () => {
    expect(pagesLabel([1, 2, 3, 5])).toBe('1–3, 5')
    expect(pagesLabel([4])).toBe('4')
    expect(pagesLabel([1, 3, 4])).toBe('1, 3–4')
  })
  it('knows which files have pages and how many', () => {
    expect(hasPages(doc('application/pdf', 3))).toBe(true)
    expect(hasPages(doc('image/jpeg'))).toBe(true)
    expect(hasPages(doc('text/plain'))).toBe(false)
    expect(pageCount(doc('application/pdf', 3))).toBe(3)
    expect(pageCount(doc('application/pdf', null))).toBe(1)
    expect(pageCount(doc('image/png', 7))).toBe(1)
  })
  it('reads the turn of a page, 0 when none', () => {
    expect(turnOf(doc('application/pdf', 2, { 2: 90 }), 2)).toBe(90)
    expect(turnOf(doc('application/pdf', 2, { 2: 90 }), 1)).toBe(0)
    expect(turnOf({}, 1)).toBe(0)
  })
})
