// Pages of a document without changing its original (owner 2026-12-13): turn pages for display, split into new
// documents of copied pages, merge several documents; the orientation detection's proposal ("page 1 is upside down")
// and the hint "looks like …" for a possible duplicate, and "incomplete scan" for a bundle scanned again with the sheet
// that was missing (carry over, then the incomplete one to the trash). Buttons, and dragging the pages into another
// order (owner 2026-12-15), on the stack too.
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, type DocDetail, type DocSummary, type Incomplete, type IncompleteAccept, type MergeOut } from '../api'
import { pageCount, pagesLabel, turnOf, turnPage } from '../lib/pages'
import { PageBoard, arranged, type Tile, useNarrow } from './PageBoard'
import { Dialog, closeAsking } from './Dialog'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { useBusy } from '../lib/hooks'
import { errorText } from '../lib/http'
import { toast, toastError } from '../lib/toast'
import { t, tMaybe } from '../i18n'

const MAX_TILES = 200

/** The pages as tiles: turn each one, drag (or ← →) into another order, leave pages out (✕, or all blank ones), mark
 * where to split; then a new document of the pages as arranged, or new documents split there. The original stays. */
export function PagesDialog({ doc, onClose, onChange, openNew = true }: { doc: DocDetail; onClose: () => void; onChange: (d: DocDetail) => void; openNew?: boolean }) {
  const [d, setD] = useState(doc)
  const n = pageCount(d)
  const fresh = (x: DocDetail): Tile[] => Array.from({ length: n }, (_, i) => ({ key: String(i + 1), doc: x.id, page: i + 1, turn: turnOf(x, i + 1), removed: false,
    blank: (x.blank_pages ?? []).includes(i + 1) }))
  const [tiles, setTiles] = useState<Tile[]>(() => fresh(doc))
  const [cuts, setCuts] = useState<string[]>([])  // a cut after the tile with this key
  const [take, setTake] = useState(true)  // the new document takes the original: one document remains
  const narrow = useNarrow()
  const [more, setMore] = useState(false)  // on a phone the footer's other buttons are behind "More"
  const [busy, run] = useBusy()
  const nav = useNavigate()
  const set = (x: DocDetail) => { setD(x); onChange(x); setTiles(l => l.map(y => ({ ...y, turn: turnOf(x, y.page) }))) }
  const kept = tiles.filter(x => !x.removed)
  const parts: number[][] = []
  let run_: number[] = []
  tiles.forEach((x, i) => {
    if (!x.removed) run_.push(x.page)
    if ((cuts.includes(x.key) || i === tiles.length - 1) && run_.length) { parts.push(run_); run_ = [] }
  })
  const changed_ = arranged(tiles, fresh(d))
  const blanks = tiles.filter(x => x.blank && !x.removed)
  const reset = () => { setTiles(fresh(d)); setCuts([]) }
  const split = () => run(async () => {
    const out = await api.split(d.id, { parts })
    changed('docs', 'counts')
    toast([t('pgSplitDone', out.documents.length), ...(out.notes ?? [])].join(' · '))
    setCuts([])
    const x = await api.get(d.id)
    setD(x); onChange(x); setTiles(fresh(x))
  })
  const save = () => run(async () => {
    const out = await api.merge({ ids: [d.id], pages: kept.map(x => ({ id: d.id, page: x.page })), title: d.title, take_originals: take })
    changed('docs', 'counts')
    onClose()
    if (openNew) nav(`/documents/${out.id}`)
    toast(t(out.absorbed?.length ? 'pbSavedTake' : 'pbSaved', kept.length), async () => {
      try { await api.merge({ undo: out.id }); changed('docs', 'counts'); toast(t('pbUndone')); if (openNew) nav(`/documents/${d.id}`) } catch (e) { toastError(e) }
    })
  })
  const atSheets = () => run(async () => {
    const out = await api.split(d.id, { separators: true })
    changed('docs', 'counts')
    toast([t('pgSplitDone', out.documents.length), ...(out.notes ?? [])].join(' · '))
    set(await api.get(d.id))
  })
  return (
    <Dialog label={t('pgPages')} onClose={onClose} className="pages-dlg" dirty={changed_ || cuts.length > 0}>
      <div className="col pages-box">
        <div className="row sheet-head">
          <h2 className="grow ellipsis" style={{ margin: 0 }}>{t('pgPages')} · {d.title}</h2>
          <button type="button" className="btn" data-autofocus onClick={() => void closeAsking(changed_ || cuts.length > 0, onClose)}>{t('close')}</button>
        </div>
        <p className="small muted" style={{ margin: 0 }}>{t('pbHint')}</p>
        <PageBoard tiles={tiles} setTiles={setTiles} busy={busy} max={MAX_TILES} title={x => t('pbPage', x.page)}
          extra={x => <>
            <button type="button" className="btn sm" disabled={busy} onClick={() => turnPage(d, x.page, -90, set)} aria-label={t('pgTurnLeft', x.page)} title={t('pgTurnLeft', x.page)}>↺</button>
            <span className="grow" />
            <button type="button" className="btn sm" disabled={busy} onClick={() => turnPage(d, x.page, 90, set)} aria-label={t('pgTurnRight', x.page)} title={t('pgTurnRight', x.page)}>↻</button>
          </>}
          after={(x, i) => i < tiles.length - 1 && (
            <button type="button" className={`btn sm cut ${cuts.includes(x.key) ? 'on' : ''}`} aria-pressed={cuts.includes(x.key)} disabled={busy}
              onClick={() => setCuts(c => c.includes(x.key) ? c.filter(k => k !== x.key) : [...c, x.key])}>
              ✂ {cuts.includes(x.key) ? t('pgCutOn', x.page) : t('pgCut', x.page)}
            </button>
          )} />
        {n > MAX_TILES && <p className="small muted">{t('pgMore', n - MAX_TILES)}</p>}
        <div className="pages-foot">
        <div className="row pages-actions">
          <span className="small grow pages-plan">{cuts.length ? t('pgParts', parts.length, parts.map(pagesLabel).join(' | '))
            : changed_ ? t('pbPlan', kept.length, n) : t('pbNone')}</span>
          {blanks.length > 0 && <button type="button" className="btn" disabled={busy} data-testid="drop-blank"
            onClick={() => setTiles(l => l.map(y => y.blank ? { ...y, removed: true } : y))}>{t('pbDropBlank', blanks.length)}</button>}
          {narrow && <button type="button" className="btn" aria-expanded={more} onClick={() => setMore(v => !v)} data-testid="pages-more">⋯ {t('more')}</button>}
          {(!narrow || more) && <>
          {(changed_ || cuts.length > 0) && <button type="button" className="btn ghost" disabled={busy} onClick={reset}>{t('pbReset')}</button>}
          {n > 1 && <button type="button" className="btn" disabled={busy} onClick={atSheets} title={t('pgAtSheetsHint')}>{t('pgAtSheets')}</button>}
          </>}
        </div>
        {(changed_ || cuts.length > 0) && (
          <div className="row pages-actions">
            {!cuts.length && <fieldset className="merge-keep grow small">
              <legend>{t('pbAfter')}</legend>
              <label className="row radio-row"><input type="radio" name="pages-take" checked={take} onChange={() => setTake(true)} data-testid="take-original" /> {t('pbTake')}</label>
              <label className="row radio-row"><input type="radio" name="pages-take" checked={!take} onChange={() => setTake(false)} data-testid="keep-both" /> {t('pbBoth')}</label>
            </fieldset>}
            {cuts.length > 0 && <span className="grow" />}
            {cuts.length > 0
              ? <button type="button" className="btn primary" disabled={busy || !parts.length} onClick={split}>✂ {t('pgSplit', parts.length)}</button>
              : <button type="button" className="btn primary" disabled={busy || !kept.length} onClick={save} data-testid="save-pages">{t('pbSave', kept.length)}</button>}
          </div>
        )}
        </div>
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
  // the full question where there is room; on a narrow card the short form, the buttons say the rest
  const text = pages.length > 1 ? t('pgProposedMany', pagesLabel(pages)) : compact ? t('pgProposedShort', pages[0]) : t('pgProposed', pages[0], prop[0][1].angle)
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

/** "Incomplete scan": this document's pages are all in another one (or another one's are all in this one). Accepting opens
 *  the check of what is carried over; "not incomplete" dismisses the hint (with Undo). `onGone`: this document went to the
 *  trash (the stack shows the next one), `onBack`: it came back by Undo. */
export function IncompleteList({ d, set, onGone, onBack }: { d: DocDetail; set: (x: DocDetail) => void; onGone?: (id: string) => void; onBack?: (id: string) => void }) {
  const [busy, run] = useBusy()
  const [accepting, setAccepting] = useState<Incomplete | null>(null)
  const items = d.incomplete ?? []
  if (!items.length || d.deleted_at) return null
  const notInc = (other: string) => run(async () => {
    set(await api.notIncomplete(d.id, other))
    changed('docs')
    toast(t('incNotToast'), async () => { try { set(await api.notIncomplete(d.id, other, true)); changed('docs') } catch (e) { toastError(e) } })
  })
  return (
    <div className="col inc-list" style={{ gap: 6 }}>
      {items.map(x => (
        <div key={x.id} className="col inc-item" style={{ gap: 4 }}>
          <span className="small">◫ {t(x.role === 'incomplete' ? 'incThisStart' : 'incOtherStart')}<Link to={`/documents/${x.id}`}>{x.title}</Link>{t(x.role === 'incomplete' ? 'incThisEnd' : 'incOtherEnd')}
            {x.extra_pages.length > 0 && `, ${t(x.role === 'incomplete' ? 'incExtraThere' : 'incExtraHere', x.extra_pages.length, x.extra_pages.join(', '))}`}</span>
          <div className="row" style={{ gap: 6 }}>
            <button type="button" className="btn sm danger" disabled={busy} onClick={() => setAccepting(x)}>{t('incAccept')}</button>
            <button type="button" className="btn sm ghost" disabled={busy} onClick={() => notInc(x.id)}>{t('incNot')}</button>
          </div>
        </div>
      ))}
      {accepting && <IncompleteDialog d={d} other={accepting} onClose={() => setAccepting(null)} onDone={(out, partId) => {
        setAccepting(null)
        changed('docs', 'counts')
        if (partId === d.id) onGone?.(d.id)
        else if (out.document) set(out.document)
        toast(t('incDoneToast'), async () => {
          try {
            const back = await api.incompleteAccept(partId, { other_id: out.other_id, undo: true })
            changed('docs', 'counts')
            if (partId === d.id) { if (onBack) onBack(d.id); else set(await api.get(d.id)) } else if (back.document) set(back.document)
          } catch (e) { toastError(e) }
        })
      }} />}
    </div>
  )
}

export function IncompleteHint({ d, set }: { d: DocDetail; set: (x: DocDetail) => void }) {
  if (!d.incomplete?.length || d.deleted_at) return null
  return <div className="card inc-card" role="note"><IncompleteList d={d} set={set} onGone={async id => set(await api.get(id))} /></div>
}

const CARRY_LABEL: Record<string, string> = { doc_type: 'type', correspondent: 'correspondent', doc_date: 'date', amount: 'amount', due_date: 'due', asn: 'asn',
  paper_location: 'paperPlace', destroy_after: 'paperDestroy', note: 'note' }

/** The name of a carried-over item: tag, field, reminder, link, or one of the document's values. */
function carryLabel(key: string, value?: string | null): string {
  if (key.startsWith('tag:')) return `${t('tags')}: ${key.slice(4)}`
  if (key.startsWith('field:')) return tMaybe(`field_${key.slice(6)}`) ?? key.slice(6)
  if (key.startsWith('custom:')) return key.slice(7)
  if (key.startsWith('reminder:')) return `${t('reminders')}: ${value ?? ''}`
  if (key.startsWith('link:')) return t('incLink')
  const k = CARRY_LABEL[key]
  return k ? (tMaybe(k) ?? key) : key
}

/** Accepting an incomplete scan: what the complete document gets, a choice where both have different values, then the
 *  incomplete one goes to the trash (Undo in the message afterwards). */
function IncompleteDialog({ d, other, onClose, onDone }: { d: DocDetail; other: Incomplete; onClose: () => void; onDone: (out: IncompleteAccept, partId: string) => void }) {
  const partId = other.role === 'incomplete' ? d.id : other.id
  const fullId = other.role === 'incomplete' ? other.id : d.id
  const partTitle = other.role === 'incomplete' ? d.title : other.title
  const fullTitle = other.role === 'incomplete' ? other.title : d.title
  return <IncompleteChoice partId={partId} fullId={fullId} partTitle={partTitle} fullTitle={fullTitle} onClose={onClose}
    onGo={async choose => onDone(await api.incompleteAccept(partId, { other_id: fullId, choose }), partId)} />
}

/** The check before an incomplete scan goes: what is carried over (a fresh dry run) and a choice for every value both
 *  documents have differently. `onGo` runs it with the choices – on the document page directly, on the Tasks page as
 *  the decision on an agent's proposal (proposal.decide with `input.choose`). */
export function IncompleteChoice({ partId, fullId, partTitle, fullTitle, onClose, onGo }: {
  partId: string; fullId: string; partTitle: string; fullTitle: string; onClose: () => void
  onGo: (choose: Record<string, 'incomplete' | 'complete'>) => Promise<void>
}) {
  const [plan, setPlan] = useState<IncompleteAccept | null>(null)
  const [choose, setChoose] = useState<Record<string, 'incomplete' | 'complete'>>({})
  const [busy, run] = useBusy()
  const [error, setError] = useState<unknown>(null)
  useEffect(() => { api.incompleteAccept(partId, { other_id: fullId, dry_run: true }).then(setPlan, setError) }, [partId, fullId])
  const open = (plan?.conflicts ?? []).filter(c => !choose[c.key])
  return (
    <Dialog label={t('incAcceptTitle')} onClose={onClose} className="inc-dlg">
      <form className="col" onSubmit={e => { e.preventDefault(); run(async () => onGo(choose)) }}>
        <h2 style={{ margin: 0 }}>{t('incAcceptTitle')}</h2>
        <p className="small" style={{ margin: 0 }}>{t('incAcceptHint', partTitle, fullTitle)}</p>
        {error ? <p className="small error" role="alert">{errorText(error)}</p> : null}
        {!plan && !error && <p className="muted small" role="status">{t('loading')}</p>}
        {plan && <>
          <b className="small">{t('incCarry')}</b>
          {plan.carry.length ? <ul className="small inc-carry">{plan.carry.map(c => <li key={c.key}>{carryLabel(c.key, c.value)}{!c.key.startsWith('tag:') && !c.key.startsWith('reminder:') && c.value ? `: ${c.value}` : ''}</li>)}</ul>
            : <p className="small muted" style={{ margin: 0 }}>{t('incNothing')}</p>}
          {plan.conflicts.length > 0 && <>
            <b className="small">{t('incConflicts')}</b>
            {plan.conflicts.map(c => (
              <fieldset key={c.key} className="inc-conflict">
                <legend className="small">{carryLabel(c.key)}</legend>
                <label className="row small"><input type="radio" name={c.key} checked={choose[c.key] === 'complete'} onChange={() => setChoose(x => ({ ...x, [c.key]: 'complete' }))} /> {t('incKeep', c.complete ?? '')}</label>
                <label className="row small"><input type="radio" name={c.key} checked={choose[c.key] === 'incomplete'} onChange={() => setChoose(x => ({ ...x, [c.key]: 'incomplete' }))} /> {t('incTake', c.incomplete ?? '')}</label>
              </fieldset>
            ))}
          </>}
        </>}
        <div className="row" style={{ justifyContent: 'flex-end', gap: 8 }}>
          <button type="button" className="btn" onClick={onClose}>{t('cancel')}</button>
          <button type="submit" className="btn danger" disabled={busy || !plan || open.length > 0} data-autofocus>{t('incAcceptGo')}</button>
        </div>
      </form>
    </Dialog>
  )
}

/** Several ticked documents as one new document: order with ↑ ↓ – or page by page, mixed and left out (owner
 * 2026-12-15) –, a title, then merge (the originals stay). */
export function MergeDialog({ docs, onClose, onDone }: { docs: DocSummary[]; onClose: () => void; onDone: (d: MergeOut) => void }) {
  const [order, setOrder] = useState(docs)
  const [title, setTitle] = useState('')
  // what becomes of the sources: their originals into the new document (one document remains), kept, or to the trash
  const [keep, setKeep] = useState<'take' | 'keep' | 'trash'>('take')
  const trash = keep === 'trash', take = keep === 'take'
  const [plan, setPlan] = useState<MergeOut | null>(null)
  const [choose, setChoose] = useState<Record<string, string>>({})
  const [busy, run] = useBusy()
  const move = (i: number, by: number) => setOrder(o => { const x = [...o]; const [it] = x.splice(i, 1); x.splice(i + by, 0, it); return x })
  const [tiles, setTiles] = useState<Tile[] | null>(null)  // page by page
  const [wholeKeys, setWholeKeys] = useState<string[]>([])  // the page order as it came, to know whether it was arranged
  const letter = (id: string) => String.fromCharCode(65 + docs.findIndex(x => x.id === id))
  const byPages = () => run(async () => {
    const full = await Promise.all(order.map(x => api.get(x.id)))
    const list = full.flatMap(x => Array.from({ length: pageCount(x) }, (_, i) => ({ key: `${x.id}:${i + 1}`, doc: x.id, page: i + 1, turn: turnOf(x, i + 1),
      removed: false, badge: letter(x.id), blank: (x.blank_pages ?? []).includes(i + 1) })))
    setTiles(list)
    setWholeKeys(list.map(x => x.key))
  })
  const picked = (tiles ?? []).filter(x => !x.removed)
  // what the new document takes from the sources and where they differ (the same for any order)
  // (with the sources to the trash, their open reminders and links come along too)
  useEffect(() => { api.merge({ ids: docs.map(x => x.id), dry_run: true, trash_sources: trash, take_originals: take }).then(setPlan, () => setPlan(null)) }, [docs, trash, take])
  const titleOf = (id: string) => docs.find(x => x.id === id)?.title ?? id
  const open = (plan?.conflicts ?? []).filter(c => !choose[c.key])
  return (
    <Dialog label={t('mgTitle')} onClose={onClose} className={`merge-dlg${tiles ? ' pages-dlg' : ''}`} dirty={(tiles !== null || title.trim() !== '' || Object.keys(choose).length > 0)}>
      <form className="col" onSubmit={e => { e.preventDefault(); run(async () => { const d = await api.merge({ ids: order.map(x => x.id), title: title.trim() || null, choose, trash_sources: trash, take_originals: take,
        ...(tiles ? { pages: picked.map(x => ({ id: x.doc, page: x.page })) } : {}) }); changed('docs', 'counts'); onDone(d) }) }}>
        <h2 style={{ margin: 0 }}>{t('mgTitle')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('mgHint')}</p>
        {tiles ? <>
          <PageBoard tiles={tiles} setTiles={f => setTiles(x => f(x ?? []))} busy={busy} max={MAX_TILES} title={x => t('pbPageOf', x.page, titleOf(x.doc))} short={x => t('pbPage', x.page)} />
          <div className="row small">
            <span className="grow">{t('pbPlan', picked.length, tiles.length)}</span>
            {tiles.some(x => x.blank && !x.removed) && <button type="button" className="btn sm" onClick={() => setTiles(l => (l ?? []).map(y => y.blank ? { ...y, removed: true } : y))}>{t('pbDropBlank', tiles.filter(x => x.blank && !x.removed).length)}</button>}
            <button type="button" className="btn sm ghost" onClick={() => void closeAsking(tiles.some((x, i) => x.removed || x.key !== wholeKeys[i]), () => setTiles(null))}>{t('pbWhole')}</button>
          </div>
        </> : <>
        <ol className="plain-list merge-list">
          {order.map((x, i) => (
            <li key={x.id} className="row" style={{ flexWrap: 'nowrap', gap: 6 }}>
              <span className="mono small">{i + 1}.</span>
              <span className="page-badge inline">{letter(x.id)}</span>
              <span className="grow ellipsis">{x.title}</span>
              <button type="button" className="btn icon sm ghost" disabled={i === 0} onClick={() => move(i, -1)} aria-label={`${t('moveUp')}: ${x.title}`}>↑</button>
              <button type="button" className="btn icon sm ghost" disabled={i === order.length - 1} onClick={() => move(i, 1)} aria-label={`${t('moveDown')}: ${x.title}`}>↓</button>
            </li>
          ))}
        </ol>
        <div className="row"><button type="button" className="btn sm" disabled={busy} onClick={byPages} data-testid="merge-by-pages">{t('pbByPages')}</button></div>
        </>}
        <label className="f">{t('title')}<input className="field" value={title} placeholder={order.map(x => x.title).join(' + ').slice(0, 80)} onChange={e => setTitle(e.target.value)} /></label>
        {plan && <div className="col" style={{ gap: 6 }} data-testid="merge-carry">
          <b className="small">{t('mgCarry')}</b>
          {plan.carry.length ? <ul className="small inc-carry">{plan.carry.map(c => <li key={c.key}>{carryLabel(c.key, c.value)}{!c.key.startsWith('tag:') && !c.key.startsWith('reminder:') && c.value ? `: ${c.value}` : ''}</li>)}</ul>
            : <p className="small muted" style={{ margin: 0 }}>{t('incNothing')}</p>}
          {plan.conflicts.length > 0 && <>
            <b className="small">{t('mgConflicts')}</b>
            {plan.conflicts.map(c => (
              <fieldset key={c.key} className="inc-conflict">
                <legend className="small">{carryLabel(c.key)}</legend>
                {c.options.map(o => (
                  <label key={o.document_id} className="row small"><input type="radio" name={c.key} checked={choose[c.key] === o.document_id} onChange={() => setChoose(x => ({ ...x, [c.key]: o.document_id }))} /> {o.value ?? '–'} <span className="muted ellipsis">({titleOf(o.document_id)})</span></label>
                ))}
                <label className="row small"><input type="radio" name={c.key} checked={choose[c.key] === 'none'} onChange={() => setChoose(x => ({ ...x, [c.key]: 'none' }))} /> {t('mgNone')}</label>
              </fieldset>
            ))}
          </>}
        </div>}
        <fieldset className="col merge-keep" style={{ gap: 4 }} data-testid="merge-keep">
          <legend className="small">{t('mgSources')}</legend>
          {(['take', 'keep', 'trash'] as const).map(k => (
            <label key={k} className="row small"><input type="radio" name="merge-keep" checked={keep === k} onChange={() => setKeep(k)} /> {t(k === 'take' ? 'mgTake' : k === 'keep' ? 'mgKeep' : 'mgTrash')}</label>
          ))}
        </fieldset>
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={() => void closeAsking(tiles !== null || title.trim() !== '' || Object.keys(choose).length > 0, onClose)}>{t('cancel')}</button>
          <button className="btn primary" disabled={busy || order.length < 2 || open.length > 0 || (!!tiles && !picked.length)}>{tiles ? t('pbSave', picked.length) : t('mgDo', order.length)}</button>
        </div>
      </form>
    </Dialog>
  )
}
