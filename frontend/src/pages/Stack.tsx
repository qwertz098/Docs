// The unsorted stack as a card stack: one document at a time, suggestions as chips, swipe or keys to decide.
// Filing takes only the suggestions that were found for sure; those marked "please check" stay open until the person
// takes them. Undo after filing puts the document back and empties what filing filled in.
// Keys act only when the focus is on the card or on the page itself (never on a link, button or field); swiping
// works with a finger only (left/right), so mouse dragging and selecting text never decide anything.
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DocDetail, type Suggestion, type Tag, type TagSug } from '../api'
import { Preview } from '../components/Preview'
import { SuggestChip, TagEditor } from '../components/Tags'
import { WhyList } from '../components/Why'
import { ErrorBox } from '../components/Load'
import { changed, useChanged } from '../lib/events'
import { fmtDate, shortcutAllowed, typeName } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { useLoad, usePageTitle, useStored } from '../lib/hooks'
import { toast, toastError, undoLast } from '../lib/toast'
import { t, tMaybe, type Key } from '../i18n'

const Svg = ({ d }: { d: string }) => <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
const ICON_FILE = 'M5 12.5l4.5 4.5L19 7.5', ICON_LATER = 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2', ICON_TRASH = 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3'
const SWIPE = 110

const FACTS: [string, Key][] = [['amount', 'amount'], ['due_date', 'due'], ['doc_date', 'date'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['invoice_number', 'invoiceNo'], ['iban', 'iban']]
const IN_FIELDS = ['invoice_number', 'iban']
const DATE_KEYS = ['doc_date', 'due_date']

/** The value as it is typed: amounts in the language's form (486,20), dates as ISO for the date field. */
function editValue(key: string, v: unknown): string {
  if (v == null) return ''
  if (key === 'amount' && !Number.isNaN(Number(v))) return editAmount(Number(v))
  return String(v)
}

function factValue(key: string, v: unknown) {
  if (key === 'amount') return fmtAmount(Number(v), 'EUR')
  if (key.endsWith('date')) return fmtDate(String(v))
  if (key === 'doc_type') return typeName(String(v))
  return String(v)
}

type Named = { id: string; name: string; code?: string | null }
let namesCache: Promise<{ types: Named[]; corrs: Named[] }> | null = null
const names = () => (namesCache ??= Promise.all([api.docTypes(), api.correspondents()]).then(([a, b]) => ({ types: a.items, corrs: b.items })).catch(e => { namesCache = null; throw e }))

/** Edit one value right on the card: ↵ or leaving the field saves, Esc cancels. */
function FactEdit({ k, label, value, onSave, onCancel }: { k: string; label: string; value: string; onSave: (v: string) => void; onCancel: () => void }) {
  const [v, setV] = useState(value)
  const [opts, setOpts] = useState<{ types: Named[]; corrs: Named[] }>({ types: [], corrs: [] })
  const done = useRef(false)
  useEffect(() => { names().then(setOpts).catch(() => undefined) }, [])
  const finish = (save: boolean) => { if (done.current) return; done.current = true; if (save && v !== value) onSave(v); else onCancel() }
  const common = {
    autoFocus: true, className: 'field', value: v, 'aria-label': label,
    onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'Enter') { e.preventDefault(); finish(true) } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); finish(false) } },
    onBlur: () => finish(true),
  }
  if (k === 'doc_type') return (
    <select {...common} onChange={e => setV(e.target.value)}>
      <option value="">–</option>
      {opts.types.map(x => <option key={x.id} value={x.code ?? x.name}>{typeName(x.code, x.name)}</option>)}
    </select>
  )
  return <>
    <input {...common} type={DATE_KEYS.includes(k) ? 'date' : 'text'} inputMode={k === 'amount' ? 'decimal' : undefined}
      list={k === 'correspondent' ? 'corr-names' : undefined} onChange={e => setV(e.target.value)} />
    {k === 'correspondent' && <datalist id="corr-names">{opts.corrs.map(x => <option key={x.id} value={x.name} />)}</datalist>}
  </>
}

type How = 'file' | 'later' | 'trash'

export function StackCard({ doc, pool, onDone, onBack }: { doc: DocDetail; pool: Tag[]; onDone: (how: How) => void; onBack: (id: string) => void }) {
  const [d, setD] = useState(doc)
  const [fly, setFly] = useState('')
  const [busy, setBusy] = useState(false)
  const busyRef = useRef(false)
  const card = useRef<HTMLElement>(null)
  const gesture = useRef<{ id: number; x: number; y: number; horizontal: boolean | null } | null>(null)
  const [dx, setDx] = useState(0)
  // Narrow cards (phone, small window): the details float over the document; the handle folds them to title and buttons.
  const [peek, setPeek] = useStored('docs.stackPeek')
  const [editing, setEditing] = useState<string | null>(null)
  useEffect(() => setD(doc), [doc])
  const sug = d.suggestions ?? {}
  const tagSugs = ((sug.tags as TagSug[] | undefined) ?? []).filter(s => !d.tags.some(x => x.name.toLowerCase() === s.name.toLowerCase()))
  const facts = FACTS.filter(([k]) => sug[k] && !Array.isArray(sug[k]))
  const current = (k: string): unknown => IN_FIELDS.includes(k) ? d.fields?.[k] : (d as unknown as Record<string, unknown>)[k]
  const hasOwn = (k: string) => { const v = current(k); return v != null && v !== '' }
  const applied = (k: string) => hasOwn(k) && String(current(k)) === String((sug[k] as Suggestion).value)
  const step = async <R,>(fn: () => Promise<R>) => { try { return await fn() } catch (e) { toastError(e); return undefined } }
  const applyKeys = (keys: string[]) => step(async () => setD(await api.apply(d.id, keys)))
  const saveFact = async (k: string, v: string) => {
    setEditing(null)
    const val = v.trim()
    const body: Record<string, unknown> = {}
    if (IN_FIELDS.includes(k)) body.fields = { ...(d.fields ?? {}), [k]: val }
    else if (k === 'amount') {
      const n = parseAmount(val)
      if (n === null) body.clear = ['amount']
      else if (Number.isNaN(n)) { toastError(t('amountInvalid', val)); return }
      else body.amount = n
    }
    else if (DATE_KEYS.includes(k)) { if (val) body[k] = val; else body.clear = [k] }
    else body[k] = val
    await step(async () => setD(await api.update(d.id, body)))
  }
  const takeTag = (s: TagSug) => step(async () => setD(await api.tag(d.id, [s.name], [], s.group)))
  const decide = useCallback(async (how: How) => {
    if (busyRef.current) return  // a second press while the first runs does nothing
    busyRef.current = true
    setBusy(true)
    setFly(how === 'file' ? 'fly-right' : how === 'later' ? 'fly-left' : 'fly-up')
    try {
      if (how === 'file') {
        // Only sure suggestions, and only where nothing is filled in yet; "please check" stays for the person.
        const keys = facts.filter(([k]) => !hasOwn(k) && (sug[k] as Suggestion).check === 'found').map(([k]) => k)
        const fieldsBefore = d.fields ?? {}
        if (keys.length) await api.apply(d.id, keys)
        await api.file(d.id)
        toast(t('filedToast', d.title), () => step(async () => {
          await api.unfile(d.id)
          const top = keys.filter(k => !IN_FIELDS.includes(k))
          if (keys.length) await api.update(d.id, { ...(keys.some(k => IN_FIELDS.includes(k)) ? { fields: fieldsBefore } : {}), clear: top })
          onBack(d.id); changed('counts')
        }))
      } else if (how === 'trash') {
        await api.trash(d.id)
        toast(t('trashToast', d.title), () => step(async () => { await api.restore(d.id); onBack(d.id); changed('counts') }))
      } else toast(t('laterToast', d.title), () => onBack(d.id))
      setTimeout(() => onDone(how), 220)
    } catch (e) {
      // The card stays: nothing was decided.
      setFly('')
      busyRef.current = false
      setBusy(false)
      toastError(e)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [d, onDone])
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      if (!shortcutAllowed(e, card.current)) return
      const n = Number(e.key)
      const f: (() => void) | undefined = e.key === 'ArrowRight' || e.key === 'Enter' ? () => decide('file')
        : e.key === 'ArrowLeft' ? () => decide('later')
          : e.key === 'Delete' ? () => decide('trash')
            : e.key === 'z' ? () => { undoLast() }
              : n >= 1 && n <= 9 && tagSugs[n - 1] ? () => takeTag(tagSugs[n - 1]) : undefined
      if (f) { e.preventDefault(); f() }
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
  })
  const endGesture = () => { gesture.current = null; setDx(0) }
  const swiped = useRef(false)
  return (
    <article ref={card} className={`stack-card ${fly} ${busy ? 'busy' : ''}`} tabIndex={0} aria-label={t('stackCard', d.title)} aria-describedby="keys-hint" aria-busy={busy}
      style={dx ? { transform: `translateX(${dx}px) rotate(${dx / 30}deg)`, transition: 'none' } : undefined}
      onPointerDown={e => {
        if (e.pointerType !== 'touch' || busy) return
        // The page preview may start a swipe; other buttons, links and fields keep their own touch.
        if ((e.target as HTMLElement).closest('button:not(.pages-col), input, select, textarea, a, .tag-input, .fact.editing')) return
        gesture.current = { id: e.pointerId, x: e.clientX, y: e.clientY, horizontal: null }
      }}
      onPointerMove={e => {
        const g = gesture.current
        if (!g || e.pointerId !== g.id) return
        const mx = e.clientX - g.x, my = e.clientY - g.y
        if (g.horizontal === null) {
          if (Math.abs(mx) < 12 && Math.abs(my) < 12) return
          g.horizontal = Math.abs(mx) > Math.abs(my) * 1.3
          if (!g.horizontal) { gesture.current = null; return }  // vertical: the page scrolls
          e.currentTarget.setPointerCapture(e.pointerId)
        }
        setDx(mx)
      }}
      onPointerUp={e => {
        const g = gesture.current
        if (!g || e.pointerId !== g.id) return
        const mx = e.clientX - g.x
        endGesture()
        if (g.horizontal) { swiped.current = true; setTimeout(() => { swiped.current = false }, 300) }  // no "enlarge" click after a swipe
        if (g.horizontal && mx > SWIPE) decide('file')
        else if (g.horizontal && mx < -SWIPE) decide('later')
      }}
      onClickCapture={e => { if (swiped.current) { e.preventDefault(); e.stopPropagation() } }}
      onPointerCancel={endGesture} onLostPointerCapture={e => { if (e.target === e.currentTarget && gesture.current?.horizontal) endGesture() }}>
      <div className="preview"><Preview doc={d} /></div>
      <div className={`stack-body ${peek ? 'peek' : ''}`}>
        <button type="button" className="sheet-handle" onClick={() => setPeek(!peek)} aria-expanded={!peek} aria-label={peek ? t('showDetails') : t('hideDetails')} title={peek ? t('showDetails') : t('hideDetails')}><i /></button>
        <div className="stack-head">
          <div className="small muted">{tMaybe(`via_${d.source}`) ?? d.source} · {fmtDate(d.created_at)} · {d.text_source ? `${t('textSource')}: ${d.text_source}` : t('noText')}</div>
          <h2><Link to={`/documents/${d.id}`} className="plain">{d.title}</Link></h2>
        </div>
        {facts.length > 0 && (
          <div className="facts">
            {facts.slice(0, 6).map(([k, label]) => {
              const sg = sug[k] as Suggestion
              const own = hasOwn(k)
              const shown = factValue(k, own ? current(k) : sg.value)
              const title = t(label)
              const cls = `fact ${own ? 'applied' : ''} ${sg.check === 'found' ? 'found' : 'tocheck'}`
              if (editing === k) return (
                <div key={k} className={`${cls} editing`}>
                  <div className="small muted">{title}</div>
                  <FactEdit k={k} label={title} value={editValue(k, own ? current(k) : sg.value)} onSave={v => saveFact(k, v)} onCancel={() => setEditing(null)} />
                </div>
              )
              return (
                <div key={k} className={cls}>
                  <button type="button" className="fact-main" onClick={() => (own ? setEditing(k) : applyKeys([k]))}
                    aria-label={`${title}: ${shown} – ${own ? t('edit') : t('apply')}`}>
                    <span className="small muted">{title}</span>
                    <span className="v">{shown}</span>
                    {own && !applied(k)
                      ? <span className="ok">✎ {t('src_user')}</span>
                      : <span className={sg.check === 'found' ? 'ok' : 'chk'}>{sg.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}{sg.source === 'llm' ? ' · ✦' : ''}</span>}
                  </button>
                  <button type="button" className="fact-edit" aria-label={`${title}: ${t('edit')}`} title={t('edit')} onClick={() => setEditing(k)}>✎</button>
                </div>
              )
            })}
          </div>
        )}
        <TagEditor tags={d.tags} pool={pool} onAdd={(n, g) => { step(async () => setD(await api.tag(d.id, [n], [], g))) }} onRemove={n => { step(async () => setD(await api.tag(d.id, [], [n]))) }} />
        {tagSugs.length > 0 && (
          <div className="tag-row">
            <span className="group">{t('suggestions')}</span>
            {tagSugs.slice(0, 9).map((s, i) => <SuggestChip key={s.name} s={s} index={i + 1} onTake={() => takeTag(s)} />)}
          </div>
        )}
        <WhyList sug={sug} />
        <div className="grow" />
        <div className="row stack-actions">
          <button className="btn primary big" disabled={busy} onClick={() => decide('file')} title={`${t('fileWithSuggestions')} (→)`}><Svg d={ICON_FILE} /><span className="label">{t('fileWithSuggestions')}</span><span className="label-short">{t('fileIt')}</span></button>
          <button className="btn big" disabled={busy} onClick={() => decide('later')} title={`${t('later')} (←)`} aria-label={t('later')}><Svg d={ICON_LATER} /><span className="label">{t('later')}</span></button>
          <div className="grow" />
          <button className="btn big ghost" disabled={busy} onClick={() => decide('trash')} title={`${t('trash')} (${t('keyDelete')})`} aria-label={t('trash')}><Svg d={ICON_TRASH} /><span className="label">{t('trash')}</span></button>
        </div>
        <div className="small muted keys-hint" id="keys-hint">{t('keysHint')}</div>
      </div>
    </article>
  )
}

// The sheets under the top one: offset and slightly turned, like a real pile of paper (nearest first).
const PILE: [number, number, number][] = [[6, 8, 1.2], [-4, 14, -1.3], [8, 19, 1.8], [-6, 24, -0.9]]

export function StackPage() {
  usePageTitle(t('stack'))
  const list = useLoad(async () => (await api.list({ status: 'inbox', limit: 500 })).items.map(x => x.id).reverse(), [], ['docs'])
  const [pool, setPool] = useState<Tag[]>([])
  const loadPool = useCallback(() => { api.tags().then(r => setPool(r.items)).catch(() => undefined) }, [])
  useEffect(loadPool, [loadPool])
  useChanged(loadPool, ['tags'])
  const [gone, setGone] = useState<string[]>([])
  const [skipped, setSkipped] = useState<string[]>([])
  const [front, setFront] = useState<string | null>(null)
  const [seen, setSeen] = useState<string[]>([])
  const ids = (list.data ?? []).filter(i => !gone.includes(i))
  const rest = [...ids.filter(i => !skipped.includes(i)), ...skipped.filter(i => ids.includes(i))]
  // An undone step brings its document back on top.
  const order = front && rest.includes(front) ? [front, ...rest.filter(i => i !== front)] : rest
  const current = order[0]
  const doc = useLoad(async () => (current ? api.get(current) : null), [current])
  // "2 of 5": the place in this round through the stack; documents put back for later start a new round.
  const round = current && seen.includes(current) ? [] : seen
  const position = round.length + 1, total = round.length + order.filter(x => !round.includes(x)).length
  if (list.data === undefined) return list.error ? <ErrorBox error={list.error} onRetry={list.reload} /> : <p className="muted loading" role="status">{t('loading')}</p>
  return (
    <section>
      <div className="page-head">
        <h1>{t('stack')}</h1>
        {order.length > 0 && <span className="muted small" aria-live="polite">{t('stackOf', Math.min(position, total), total)}</span>}
      </div>
      {list.error ? <ErrorBox error={list.error} onRetry={list.reload} /> : null}
      {!current && (
        <div className="done-state">
          <div className="big">{t('allFiled')} ✓</div>
          <div>{t('allFiledHint')}</div>
          <div className="row"><Link className="btn" to="/scan">{t('scan')}</Link><Link className="btn" to="/documents">{t('documents')}</Link></div>
        </div>
      )}
      {current && doc.error ? <ErrorBox error={doc.error} onRetry={doc.reload} /> : null}
      {current && doc.data && doc.data.id === current && (
        <div className="stack-wrap">
          {PILE.slice(0, Math.min(order.length - 1, PILE.length)).reverse().map(([x, y, r], i, all) => (
            <div key={all.length - i} className="stack-back" aria-hidden="true" style={{ transform: `translate(${x}px, ${y}px) rotate(${r}deg)` }} />
          ))}
          <StackCard key={doc.data.id} doc={doc.data} pool={pool}
            onBack={id => { setSkipped(s => s.filter(x => x !== id)); setGone(g => g.filter(x => x !== id)); setSeen(s => s.filter(x => x !== id)); setFront(id) }}
            onDone={how => {
              const id = doc.data!.id
              if (front === id) setFront(null)
              setSeen(s => [...(s.includes(id) ? [] : s), id])
              if (how === 'later') setSkipped(s => [...s.filter(x => x !== id), id])
              else setGone(g => [...g, id])
              changed('counts')  // only the numbers; the stack itself is already up to date
            }} />
        </div>
      )}
    </section>
  )
}
