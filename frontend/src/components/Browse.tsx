// "‹ 3 of 17 ›" above a document opened from a result list: the buttons, a sideways swipe (phone) and the arrow keys
// (desktop) go to the previous or next result. A changed form asks first; the step replaces the history entry, so Back
// returns to the list, which scrolls to the document last looked at.
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { confirmDialog } from './Dialog'
import { isSwipe, nextOf, placeOf, readBrowse, saveBrowse, swipeStartOk } from '../lib/browse'
import { forgetUnsaved, hasUnsaved } from '../lib/unsaved'
import { toastError } from '../lib/toast'
import { t } from '../i18n'

/** `children`: shown in the bar's middle (on a phone the document's status, so the head takes one row). */
export function BrowseBar({ id, swipeArea, children }: { id: string; swipeArea: React.RefObject<HTMLElement | null>; children?: React.ReactNode }) {
  const nav = useNavigate()
  const [b] = useState(readBrowse)
  const [busy, setBusy] = useState(false)
  const place = placeOf(b, id)
  const more = !!b && !!place && !place.next && b.ids.length < b.total
  useEffect(() => { const cur = readBrowse(); if (cur && cur.ids.includes(id) && cur.at !== id) saveBrowse({ ...cur, at: id }) }, [id]) // eslint-disable-line react-hooks/exhaustive-deps

  const go = async (step: 1 | -1) => {
    const cur = readBrowse()
    if (!cur || busy) return
    if (hasUnsaved()) {
      if (!(await confirmDialog(t('rvUnsavedTitle'), { text: t('rvUnsavedHint'), ok: t('rvLeave'), danger: true }))) return
      forgetUnsaved()
    }
    setBusy(true)
    try {
      const to = await nextOf(cur, id, step)
      if (!to) return
      saveBrowse({ ...(readBrowse() ?? cur), at: to })
      nav(`/documents/${to}${cur.q.trim() ? `?q=${encodeURIComponent(cur.q.trim())}` : ''}`, { replace: true })
    } catch (e) { toastError(e) } finally { setBusy(false) }
  }
  const goRef = useRef(go)
  useEffect(() => { goRef.current = go })

  // arrow keys: not while typing, in a dialog, with a modifier or when something else took the key
  useEffect(() => {
    if (!place) return
    const key = (e: KeyboardEvent) => {
      if ((e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') || e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
      const el = e.target as HTMLElement | null
      if (el?.closest('input, textarea, select, [contenteditable="true"], .viewer-pages, [role="slider"], [role="tablist"]') || document.querySelector('dialog[open]')) return
      e.preventDefault()
      void goRef.current(e.key === 'ArrowRight' ? 1 : -1)
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [!!place]) // eslint-disable-line react-hooks/exhaustive-deps

  // a sideways swipe on the page; it follows the finger a little so one sees it will turn
  useEffect(() => {
    const area = swipeArea.current
    if (!place || !area) return
    let start: { x: number; y: number; at: number } | null = null
    const reset = () => { area.style.transform = ''; area.style.transition = '' }
    const down = (e: TouchEvent) => {
      start = e.touches.length === 1 && swipeStartOk(e.target, e.touches[0].clientX)
        ? { x: e.touches[0].clientX, y: e.touches[0].clientY, at: Date.now() } : null
    }
    const move = (e: TouchEvent) => {
      if (!start || e.touches.length !== 1) { start = null; reset(); return }
      const dx = e.touches[0].clientX - start.x, dy = e.touches[0].clientY - start.y
      if (Math.abs(dx) > 12 && Math.abs(dx) > 2 * Math.abs(dy)) area.style.transform = `translateX(${Math.round(dx * 0.35)}px)`
      else if (Math.abs(dy) > 12) reset()
    }
    const up = (e: TouchEvent) => {
      const s = start
      start = null
      area.style.transition = 'transform .15s'
      area.style.transform = ''
      if (!s) return
      const p = e.changedTouches[0]
      if (isSwipe(p.clientX - s.x, p.clientY - s.y, Date.now() - s.at)) void goRef.current(p.clientX < s.x ? 1 : -1)
    }
    area.addEventListener('touchstart', down, { passive: true })
    area.addEventListener('touchmove', move, { passive: true })
    area.addEventListener('touchend', up)
    area.addEventListener('touchcancel', reset)
    return () => {
      area.removeEventListener('touchstart', down); area.removeEventListener('touchmove', move)
      area.removeEventListener('touchend', up); area.removeEventListener('touchcancel', reset); reset()
    }
  }, [!!place, swipeArea]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!b || !place) return null
  return (
    <nav className="browse-bar" aria-label={t('brNav')} data-testid="browse-bar">
      <Link className="btn sm ghost" to={b.list} aria-label={t('brBack')}>←<span className="br-label"> {t('brBack')}</span></Link>
      <span className="grow row" style={{ justifyContent: 'center' }}>{children}</span>
      <button type="button" className="btn sm" disabled={busy || !place.prev} onClick={() => void go(-1)} aria-label={t('brPrev')} title={`${t('brPrev')} (←)`}>‹</button>
      <span className="small" aria-live="polite" data-testid="browse-place">{t('brOf', place.index + 1, place.total)}</span>
      <button type="button" className="btn sm" disabled={busy || (!place.next && !more)} onClick={() => void go(1)} aria-label={t('brNext')} title={`${t('brNext')} (→)`}>›</button>
    </nav>
  )
}
