// Helpers of the statistics page: links to the document list with the page's filters, the days of a period, the width
// of a chart's box.
import { useEffect, useRef, useState, type RefObject } from 'react'
import { queryToParams } from './viewquery'

/** The list of these filters (document.list keys) as a link. */
export function listLink(query: Record<string, unknown>): string {
  const p = queryToParams(query)
  return `/documents${p.size ? `?${p}` : ''}`
}

/** First and last day of a period "2026-03" or "2026". */
export function periodDays(period: string): [string, string] {
  if (period.length === 4) return [`${period}-01-01`, `${period}-12-31`]
  const [y, m] = period.split('-').map(Number)
  const last = new Date(y, m, 0).getDate()
  return [`${period}-01`, `${period}-${String(last).padStart(2, '0')}`]
}

/** The width of an element, kept current (ResizeObserver; 0 before the first layout). */
export function useWidth<T extends HTMLElement>(): [RefObject<T | null>, number] {
  const ref = useRef<T>(null)
  const [w, setW] = useState(0)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    setW(el.clientWidth)
    if (typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(() => setW(el.clientWidth))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  return [ref, w]
}

