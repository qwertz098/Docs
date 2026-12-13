// Pages of a document without changing its original (owner 2026-12-13): turn pages for display, split into new
// documents of copied pages, merge several documents; the orientation detection's proposal ("page 1 is upside down")
// and the hint "looks like …" for a possible duplicate. Buttons only (no dragging, no gestures), on the stack too.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, pageUrl, type DocDetail, type DocSummary } from '../api'
import { Dialog } from './Dialog'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { useBusy } from '../lib/hooks'
import { toast, toastError } from '../lib/toast'
import { t } from '../i18n'

const PAGED = ['application/pdf', 'image/png', 'image/jpeg', 'image/webp', 'image/tiff', 'image/gif', 'image/bmp']
const MAX_TILES = 60

export const mainFile = (d: DocDetail) => d.files.find(f => f.role === 'main')
/** Pages Docs can show (and turn): PDFs and pictures. */
export const hasPages = (d: DocDetail) => { const f = mainFile(d); return !!f && PAGED.includes(f.content_type) }
export const pageCount = (d: DocDetail) => { const f = mainFile(d); return f?.content_type === 'application/pdf' ? Math.max(1, f.pages ?? 1) : 1 }
export const turnOf = (d: { rotation?: Record<string, number> }, page: number) => d.rotation?.[String(page)] ?? 0

/** "1–3, 5" */
function pagesLabel(pages: number[]): string {
  const out: string[] = []
  for (let i = 0; i < pages.length; i++) {
    let j = i
    while (j + 1 < pages.length && pages[j + 1] === pages[j] + 1) j++
    out.push(i === j ? String(pages[i]) : `${pages[i]}–${pages[j]}`)
    i = j
  }
  return out.join(', ')
}

/** Turn one page with Undo in the message. */
export async function turnPage(d: DocDetail, page: number, by: number, set: (x: DocDetail) => void) {
  const before = turnOf(d, page), next = (before + by + 360) % 360
  try {
    set(await api.rotate(d.id, { pages: { [page]: next } }))
    changed('docs')
    toast(t('pgTurned', page), async () => { try { set(await api.rotate(d.id, { pages: { [page]: before } })); changed('docs') } catch (e) { toastError(e) } })
  } catch (e) { toastError(e) }
}

/** The pages as tiles: turn each one left or right; mark where to split (between two pages) and split into new documents. */
export function PagesDialog({ doc, onClose, onChange }: { doc: DocDetail; onClose: () => void; onChange: (d: DocDetail) => void }) {
  const [d, setD] = useState(doc)
  const [cuts, setCuts] = useState<number[]>([])  // a cut after page n
  const [busy, run] = useBusy()
  const n = pageCount(d)
  const shown = Math.min(n, MAX_TILES)
  const set = (x: DocDetail) => { setD(x); onChange(x) }
  const parts: number[][] = []
  let run_: number[] = []
  for (let p = 1; p <= n; p++) { run_.push(p); if (cuts.includes(p) || p === n) { parts.push(run_); run_ = [] } }
  const split = () => run(async () => {
    const out = await api.split(d.id, { parts })
    changed('docs', 'counts')
    toast(t('pgSplitDone', out.documents.length))
    setCuts([])
    set(await api.get(d.id))
  })
  const atSheets = () => run(async () => {
    const out = await api.split(d.id, { separators: true })
    changed('docs', 'counts')
    toast(t('pgSplitDone', out.documents.length))
    set(await api.get(d.id))
  })
  return (
    <Dialog label={t('pgPages')} onClose={onClose} className="pages-dlg">
      <div className="col pages-box">
        <div className="row sheet-head">
          <h2 className="grow ellipsis" style={{ margin: 0 }}>{t('pgPages')} · {d.title}</h2>
          <button type="button" className="btn" data-autofocus onClick={onClose}>{t('close')}</button>
        </div>
        <p className="small muted" style={{ margin: 0 }}>{t('pgHint')}</p>
        <ol className="page-tiles" aria-label={t('pagesCount', n)}>
          {Array.from({ length: shown }, (_, i) => i + 1).map(p => (
            <li key={p} className={`page-tile ${cuts.includes(p - 1) ? 'cut-before' : ''}`}>
              <div className="page-pic"><img src={pageUrl(d.id, p, 360, turnOf(d, p))} alt={t('pageOf', p, d.title)} loading={p < 7 ? 'eager' : 'lazy'} /></div>
              <div className="row page-bar">
                <button type="button" className="btn sm" disabled={busy} onClick={() => turnPage(d, p, -90, set)} aria-label={t('pgTurnLeft', p)} title={t('pgTurnLeft', p)}>↺</button>
                <span className="small grow page-no">{p}{turnOf(d, p) ? ` · ${turnOf(d, p)}°` : ''}</span>
                <button type="button" className="btn sm" disabled={busy} onClick={() => turnPage(d, p, 90, set)} aria-label={t('pgTurnRight', p)} title={t('pgTurnRight', p)}>↻</button>
              </div>
              {p < n && (
                <button type="button" className={`btn sm cut ${cuts.includes(p) ? 'on' : ''}`} aria-pressed={cuts.includes(p)} disabled={busy}
                  onClick={() => setCuts(c => c.includes(p) ? c.filter(x => x !== p) : [...c, p].sort((a, b) => a - b))}>
                  ✂ {cuts.includes(p) ? t('pgCutOn', p) : t('pgCut', p)}
                </button>
              )}
            </li>
          ))}
        </ol>
        {n > shown && <p className="small muted">{t('pgMore', n - shown)}</p>}
        {n > 1 && (
          <div className="row pages-actions">
            <span className="small grow">{cuts.length ? t('pgParts', parts.length, parts.map(pagesLabel).join(' | ')) : t('pgNoCut')}</span>
            <button type="button" className="btn" disabled={busy} onClick={atSheets} title={t('pgAtSheetsHint')}>{t('pgAtSheets')}</button>
            <button type="button" className="btn primary" disabled={busy || !cuts.length} onClick={split}>✂ {t('pgSplit', Math.max(2, parts.length))}</button>
          </div>
        )}
        <p className="small muted" style={{ margin: 0 }}>{t('pgOriginalStays')}</p>
      </div>
    </Dialog>
  )
}

/** "Page 1 seems to be upside down": take the proposed rotation or leave the page as it is (both with Undo). */
export function RotateHint({ d, set, compact = false }: { d: DocDetail; set: (x: DocDetail) => void; compact?: boolean }) {
  const [busy, run] = useBusy()
  const prop = Object.entries(d.rotation_proposed ?? {})
  if (!prop.length || d.deleted_at) return null
  const pages = prop.map(([p]) => Number(p)).sort((a, b) => a - b)
  const text = pages.length === 1 ? t('pgProposed', pages[0], prop[0][1].angle) : t('pgProposedMany', pagesLabel(pages))
  const decide = (proposal: 'accept' | 'dismiss') => run(async () => {
    const before = d.rotation ?? {}
    set(await api.rotate(d.id, { proposal }))
    changed('docs')
    toast(proposal === 'accept' ? t('pgTurnedMany', pagesLabel(pages)) : t('pgKept'), async () => {
      try {
        set(proposal === 'accept'
          ? await api.rotate(d.id, { pages: Object.fromEntries(pages.map(p => [p, before[String(p)] ?? 0])) })
          : await api.rotate(d.id, { proposal: 'restore' }))
        changed('docs')
      } catch (e) { toastError(e) }
    })
  })
  return (
    <div className={`hint-row ${compact ? 'compact' : 'card'}`} role="note">
      <span className="grow ellipsis" title={text}>↻ {text}</span>
      <button type="button" className="btn sm primary" disabled={busy} onClick={() => decide('accept')}>{t('pgTurn')}</button>
      <button type="button" className="btn sm ghost" disabled={busy} onClick={() => decide('dismiss')}>{t('pgKeep')}</button>
    </div>
  )
}

/** "Looks like …": the possible duplicate(s), each with Open and "Not a duplicate"; "to the trash" for this one. */
export function DupList({ d, set, onTrash }: { d: DocDetail; set: (x: DocDetail) => void; onTrash?: () => void }) {
  const [busy, run] = useBusy()
  const items = d.duplicates ?? []
  if (!items.length || d.deleted_at) return null
  const notDup = (other: string) => run(async () => {
    set(await api.notDuplicate(d.id, other))
    changed('docs')
    toast(t('dupNotToast'), async () => { try { set(await api.notDuplicate(d.id, other, true)); changed('docs') } catch (e) { toastError(e) } })
  })
  return (
    <div className="col dup-list" style={{ gap: 6 }}>
      {items.map(x => (
        <div key={x.id} className="row small dup-item">
          <span className="grow">⧉ {t('dupLooksLike')} <Link to={`/documents/${x.id}`}>{x.title}</Link>
            <span className="muted"> · {x.reason === 'facts' ? t('dupFacts') : t('dupText', Math.round((x.score ?? 0) * 100))}{x.doc_date ? ` · ${fmtDate(x.doc_date)}` : ''}</span></span>
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => notDup(x.id)}>{t('dupNot')}</button>
        </div>
      ))}
      {onTrash && <div className="row"><span className="small muted grow">{t('dupNeverDeleted')}</span><button type="button" className="btn sm danger" disabled={busy} onClick={onTrash}>{t('dupTrash')}</button></div>}
    </div>
  )
}

export function DupHint({ d, set, onTrash }: { d: DocDetail; set: (x: DocDetail) => void; onTrash?: () => void }) {
  if (!d.duplicates?.length || d.deleted_at) return null
  return <div className="card dup-card" role="note"><DupList d={d} set={set} onTrash={onTrash} /></div>
}

/** Several ticked documents as one new document: order with ↑ ↓, a title, then merge (the originals stay). */
export function MergeDialog({ docs, onClose, onDone }: { docs: DocSummary[]; onClose: () => void; onDone: (d: DocDetail) => void }) {
  const [order, setOrder] = useState(docs)
  const [title, setTitle] = useState('')
  const [busy, run] = useBusy()
  const move = (i: number, by: number) => setOrder(o => { const x = [...o]; const [it] = x.splice(i, 1); x.splice(i + by, 0, it); return x })
  return (
    <Dialog label={t('mgTitle')} onClose={onClose} className="merge-dlg">
      <form className="col" onSubmit={e => { e.preventDefault(); run(async () => { const d = await api.merge({ ids: order.map(x => x.id), title: title.trim() || null }); changed('docs', 'counts'); onDone(d) }) }}>
        <h2 style={{ margin: 0 }}>{t('mgTitle')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('mgHint')}</p>
        <ol className="plain-list merge-list">
          {order.map((x, i) => (
            <li key={x.id} className="row" style={{ flexWrap: 'nowrap', gap: 6 }}>
              <span className="mono small">{i + 1}.</span>
              <span className="grow ellipsis">{x.title}</span>
              <button type="button" className="btn sm ghost" disabled={i === 0} onClick={() => move(i, -1)} aria-label={`${t('moveUp')}: ${x.title}`}>↑</button>
              <button type="button" className="btn sm ghost" disabled={i === order.length - 1} onClick={() => move(i, 1)} aria-label={`${t('moveDown')}: ${x.title}`}>↓</button>
            </li>
          ))}
        </ol>
        <label className="f">{t('title')}<input className="field" value={title} placeholder={order.map(x => x.title).join(' + ').slice(0, 80)} onChange={e => setTitle(e.target.value)} /></label>
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={onClose}>{t('cancel')}</button>
          <button className="btn primary" disabled={busy || order.length < 2}>{t('mgDo', order.length)}</button>
        </div>
      </form>
    </Dialog>
  )
}
