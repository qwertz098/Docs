// Pages as tiles to arrange (owner 2026-12-15: „Seiten per Ziehen umsortieren. Einzelne Seiten löschen. Seiten aus
// mehreren Dokumenten frei mischen.“): drag a tile by its handle (mouse, pen or finger; no animation, the tiles change
// places as the pointer passes them), or move it with ← →; ✕ leaves a page out, ↩ takes it back. The board only plans:
// the original files never change, the caller makes a new document of copied pages.
import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react'
import { pageUrl } from '../api'
import { pagePx } from '../lib/stack'
import { t } from '../i18n'
import { Dialog } from './Dialog'

const NARROW = '(max-width: 520px)'
/** A phone-wide screen: each tile shows only ⠿, its number, ✕ and ⋯; the rest is in the ⋯ sheet (owner 2026-12-16). */
export function useNarrow(): boolean {
  const q = () => typeof window.matchMedia === 'function' && window.matchMedia(NARROW).matches
  const [narrow, setNarrow] = useState(q)
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const m = window.matchMedia(NARROW)
    const on = () => setNarrow(m.matches)
    m.addEventListener('change', on)
    return () => m.removeEventListener('change', on)
  }, [])
  return narrow
}

export type Tile = { key: string; doc: string; page: number; turn: number; removed: boolean; badge?: string; blank?: boolean }

/** The tiles in a new order: `from` moved to where `to` is. */
export function moved<T>(list: T[], from: number, to: number): T[] {
  if (from === to || from < 0 || to < 0 || from >= list.length || to >= list.length) return list
  const x = [...list]
  const [it] = x.splice(from, 1)
  x.splice(to, 0, it)
  return x
}

/** Did the tiles change against the pages as they are (same order, nothing left out)? */
export const arranged = (tiles: Tile[], start: Tile[]) => tiles.some((x, i) => x.removed || x.key !== start[i]?.key)

export function PageBoard({ tiles, setTiles, title, short, busy, max, extra, after }: {
  tiles: Tile[]; setTiles: (f: (x: Tile[]) => Tile[]) => void; title: (x: Tile) => string; short?: (x: Tile) => string; busy?: boolean; max: number
  extra?: (x: Tile, i: number) => ReactNode; after?: (x: Tile, i: number) => ReactNode
}) {
  const [drag, setDrag] = useState<{ from: number; over: number } | null>(null)
  const start = useRef<{ i: number; x: number; y: number; id: number; live: boolean; over: number } | null>(null)
  const list = useRef<HTMLOListElement>(null)
  const shown = tiles.slice(0, max)
  const narrow = useNarrow()
  const [menu, setMenu] = useState<string | null>(null)  // the key of the tile whose ⋯ sheet is open
  const [place, setPlace] = useState('')

  const down = (e: ReactPointerEvent<HTMLElement>, i: number) => {
    if (busy || (e.pointerType === 'mouse' && e.button !== 0)) return
    try { e.currentTarget.setPointerCapture(e.pointerId) } catch { /* a pointer the browser no longer knows */ }
    start.current = { i, x: e.clientX, y: e.clientY, id: e.pointerId, live: false, over: i }
  }
  const move = (e: ReactPointerEvent<HTMLElement>) => {
    const s = start.current
    if (!s || s.id !== e.pointerId) return
    if (!s.live && Math.hypot(e.clientX - s.x, e.clientY - s.y) < 6) return
    s.live = true
    e.preventDefault()
    const el = document.elementFromPoint(e.clientX, e.clientY)?.closest<HTMLElement>('[data-tile]')
    const over = el ? Number(el.dataset.tile) : s.i
    s.over = over  // kept here too: events can come faster than React renders
    setDrag({ from: s.i, over })
    const box = list.current?.closest('dialog')  // near the dialog's edge: scroll on
    if (box) {
      const r = box.getBoundingClientRect()
      if (e.clientY < r.top + 60) box.scrollBy(0, -24)
      else if (e.clientY > r.bottom - 60) box.scrollBy(0, 24)
    }
  }
  const up = (e: ReactPointerEvent<HTMLElement>) => {
    const s = start.current
    if (!s || s.id !== e.pointerId) return
    start.current = null
    if (s.live && s.over !== s.i) setTiles(x => moved(x, s.i, s.over))
    setDrag(null)
  }
  const cancel = () => { start.current = null; setDrag(null) }

  return (<>
    <ol ref={list} className={`page-tiles board${drag ? ' dragging' : ''}`} aria-label={t('pbBoard', tiles.filter(x => !x.removed).length)}>
      {shown.map((x, i) => {
        const name = title(x)
        return (
          <li key={x.key} data-tile={i} data-testid="page-tile"
            className={`page-tile${x.removed ? ' removed' : ''}${drag?.from === i ? ' lifted' : ''}${drag && drag.over === i && drag.from !== i ? ' drop-here' : ''}`}>
            <div className="page-pic" onPointerDown={e => e.pointerType === 'mouse' && down(e, i)} onPointerMove={move} onPointerUp={up} onPointerCancel={cancel}>
              <img src={pageUrl(x.doc, x.page, pagePx(180), x.turn)} alt={name} loading={i < 9 ? 'eager' : 'lazy'} draggable={false} />
              {x.badge && <span className="page-badge">{x.badge}</span>}
              {x.blank && !x.removed && <span className="page-flag">{t('pbBlank')}</span>}
              {narrow && <span className="page-cap ellipsis" title={name}>{i + 1}. {short ? short(x) : name}{x.turn ? ` · ${x.turn}°` : ''}</span>}
            </div>
            <div className="row page-bar">
              <span className="btn sm grab" role="button" tabIndex={-1} aria-hidden="true" title={t('pbDrag')}
                onPointerDown={e => down(e, i)} onPointerMove={move} onPointerUp={up} onPointerCancel={cancel}>⠿</span>
              {narrow ? <span className="grow" /> : <span className="small grow page-no ellipsis" title={name}>{i + 1}. {short ? short(x) : name}{x.turn ? ` · ${x.turn}°` : ''}</span>}
              <button type="button" className="btn sm" disabled={busy} aria-pressed={x.removed} data-testid="page-remove"
                onClick={() => setTiles(l => l.map(y => y.key === x.key ? { ...y, removed: !y.removed } : y))}
                aria-label={x.removed ? t('pbBack', name) : t('pbRemove', name)} title={x.removed ? t('pbBack', name) : t('pbRemove', name)}>{x.removed ? '↩' : '✕'}</button>
              {narrow && <button type="button" className="btn sm" disabled={busy} data-testid="page-menu" aria-haspopup="dialog"
                onClick={() => { setPlace(String(i + 1)); setMenu(x.key) }} aria-label={t('pbActions', name)} title={t('pbActions', name)}>⋯</button>}
            </div>
            {!narrow && <>
            <div className="row page-bar">
              <button type="button" className="btn sm" disabled={busy || i === 0} onClick={() => setTiles(l => moved(l, i, i - 1))} aria-label={t('pbLeft', name)} title={t('pbLeft', name)}>←</button>
              <span className="grow" />
              <button type="button" className="btn sm" disabled={busy || i === tiles.length - 1} onClick={() => setTiles(l => moved(l, i, i + 1))} aria-label={t('pbRight', name)} title={t('pbRight', name)}>→</button>
            </div>
            {extra && <div className="row page-bar">{extra(x, i)}</div>}
            {after?.(x, i)}
            </>}
          </li>
        )
      })}
    </ol>
      {(() => {
        const i = tiles.findIndex(y => y.key === menu)
        if (i < 0) return null
        const x = tiles[i], name = title(x)
        const go = (to: number) => { setTiles(l => moved(l, i, Math.max(0, Math.min(l.length - 1, to)))); setMenu(null) }
        return (
          <Dialog label={t('pbActions', name)} onClose={() => setMenu(null)} className="sheet-dlg">
            <div className="sheet col page-sheet" data-testid="page-sheet">
              <b>{i + 1}. {name}</b>
              <div className="row page-bar">
                <button type="button" className="btn grow" disabled={busy || i === 0} onClick={() => go(i - 1)}>← {t('pbEarlier')}</button>
                <button type="button" className="btn grow" disabled={busy || i === tiles.length - 1} onClick={() => go(i + 1)}>{t('pbLater')} →</button>
              </div>
              <form className="row page-bar" onSubmit={e => { e.preventDefault(); const n = Number(place); if (n >= 1 && n <= tiles.length) go(n - 1) }}>
                <label className="row grow small" style={{ flexWrap: 'nowrap' }}>{t('pbMoveTo', tiles.length)}
                  <input className="field" type="number" inputMode="numeric" min={1} max={tiles.length} value={place} onChange={e => setPlace(e.target.value)} style={{ width: 80 }} /></label>
                <button className="btn" disabled={busy}>{t('pbMoveGo')}</button>
              </form>
              {extra && <div className="row page-bar">{extra(x, i)}</div>}
              {after?.(x, i)}
              <button type="button" className="btn ghost" onClick={() => setMenu(null)}>{t('close')}</button>
            </div>
          </Dialog>
        )
      })()}
  </>)
}
