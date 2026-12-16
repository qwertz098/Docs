// Paging through a result list (owner 2026-12-16: „suchergebnisse auf telefon: durch-swipen?“ – „add the swiping
// before the push“): the document list keeps the order it shows, a document opened from it shows "‹ 3 of 17 ›" and goes
// to the next or previous one by swiping (phone) or the arrow keys. Kept per browser tab (sessionStorage) only.
import { api } from '../api'

export type Browse = {
  /** the list's address (path and query), to go back to and to know it is the same list */
  list: string
  /** the list's filter as sent to document.list, to load further results */
  query: Record<string, unknown>
  /** the search words: the next document opens with its hits marked */
  q: string
  ids: string[]
  total: number
  /** the document last looked at from this list: the list scrolls to it on return */
  at?: string
}

const KEY = 'docs.browse'
const MAX = 2000  // ids kept: enough for any list one pages through by hand

export function readBrowse(): Browse | null {
  try {
    const b = JSON.parse(sessionStorage.getItem(KEY) ?? 'null') as Browse | null
    return b && Array.isArray(b.ids) && typeof b.list === 'string' ? b : null
  } catch { return null }
}

export function saveBrowse(b: Browse) {
  try { sessionStorage.setItem(KEY, JSON.stringify({ ...b, ids: b.ids.slice(0, MAX) })) } catch { /* private window: no paging */ }
}

export function clearBrowse() {
  try { sessionStorage.removeItem(KEY) } catch { /* nothing kept */ }
}

/** Where `id` stands in the kept list, with its neighbours; null when it was not opened from a list. */
export function placeOf(b: Browse | null, id: string) {
  const i = b ? b.ids.indexOf(id) : -1
  if (!b || i < 0) return null
  return { index: i, total: Math.max(b.total, b.ids.length), prev: b.ids[i - 1] ?? null, next: b.ids[i + 1] ?? null }
}

/** The document after `id`, loading the next part of the list when the kept ids end before the list does. */
export async function nextOf(b: Browse, id: string, step: 1 | -1): Promise<string | null> {
  const i = b.ids.indexOf(id)
  if (i < 0) return null
  if (step === -1) return b.ids[i - 1] ?? null
  if (b.ids[i + 1]) return b.ids[i + 1]
  if (b.ids.length >= b.total || b.ids.length >= MAX) return null
  const r = await api.list({ ...b.query, limit: 60, offset: b.ids.length })
  const more = r.items.map(x => x.id).filter(x => !b.ids.includes(x))
  const now = { ...b, ids: [...b.ids, ...more], total: r.total }
  saveBrowse(now)
  return now.ids[i + 1] ?? null
}

/** A sideways swipe on a phone: not near the screen edges (the system's back gesture), not on something that scrolls
 *  or takes input sideways itself, and clearly more across than down. */
export function swipeStartOk(target: EventTarget | null, x: number) {
  if (x < 28 || x > window.innerWidth - 28) return false
  if (document.querySelector('dialog[open]')) return false
  for (let el = target as HTMLElement | null; el && el !== document.body; el = el.parentElement) {
    if (el.matches('input, textarea, select, [contenteditable="true"], .viewer-pages, .cap-stage, [data-no-swipe]')) return false
    const s = getComputedStyle(el)
    if ((s.overflowX === 'auto' || s.overflowX === 'scroll') && el.scrollWidth > el.clientWidth + 1) return false
  }
  return true
}

export const isSwipe = (dx: number, dy: number, ms: number) => Math.abs(dx) >= 70 && Math.abs(dx) > 2 * Math.abs(dy) && ms < 800
