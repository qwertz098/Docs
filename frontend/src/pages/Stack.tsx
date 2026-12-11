// The unsorted stack as a card stack: one document at a time, suggestions as chips, swipe or keys to decide.
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, fileUrl, pageUrl, thumbUrl, type DocDetail, type Suggestion, type Tag, type TagSug } from '../api'
import { changed } from '../App'
import { Viewer } from './Viewer'
import { fmtNumber, t, type Key } from '../i18n'
import { SuggestChip, TagEditor, dragOut, fmtAmount, fmtDate, toast, typeName, undoLast, useKeys } from '../ui'

const Svg = ({ d }: { d: string }) => <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
const ICON_FILE = 'M5 12.5l4.5 4.5L19 7.5', ICON_LATER = 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2', ICON_TRASH = 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3'
const peekKey = 'docs.stackPeek'

const FACTS: [string, Key][] = [['amount', 'amount'], ['due_date', 'due'], ['doc_date', 'date'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['invoice_number', 'fields'], ['iban', 'fields']]

/** Pages as pictures rendered by the server (PDF viewers in frames fail on phones); a click shows the document large
 *  inside the app (with "open in new tab" there). */
export function Preview({ doc, all = false }: { doc: DocDetail; all?: boolean }) {
  const [big, setBig] = useState(false)
  const main = doc.files.find(f => f.role === 'main')
  if (!main) return null
  const pdf = main.content_type === 'application/pdf'
  const n = all && pdf ? Math.min(main.pages ?? 1, 30) : 1
  return (
    <>
      <button type="button" className="pages-col" onClick={() => setBig(true)} title={`${t('enlarge')} · ${t('dragHint')}`} aria-label={`${t('enlarge')}: ${doc.title}`}
        draggable onDragStart={e => dragOut(e, fileUrl(main.id, true), main.filename, main.content_type)}>
        {pdf || main.content_type.startsWith('image/')
          ? Array.from({ length: n }, (_, i) => <img key={i} src={pageUrl(doc.id, i + 1)} alt={`${doc.title} ${i + 1}`} loading="lazy" />)
          : <img src={thumbUrl(doc.id)} alt={doc.title} onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />}
      </button>
      {big && <Viewer doc={doc} onClose={() => setBig(false)} />}
    </>
  )
}

/** The value as it is typed: amounts in the language's form (486,20), dates as ISO for the date field. */
function editValue(key: string, v: unknown): string {
  if (v == null) return ''
  if (key === 'amount' && !Number.isNaN(Number(v))) return fmtNumber(Number(v), 2).replace(/\s|\u202f|\u00a0/g, '')
  return String(v)
}

function factValue(key: string, s: Suggestion) {
  const v = s.value as string | number
  if (key === 'amount') return fmtAmount(Number(v), 'EUR')
  if (key.endsWith('date')) return fmtDate(String(v))
  if (key === 'doc_type') return typeName(String(v))
  return String(v)
}

type Named = { id: string; name: string; code?: string | null }
let namesCache: Promise<{ types: Named[]; corrs: Named[] }> | null = null
const names = () => (namesCache ??= Promise.all([api.docTypes(), api.correspondents()]).then(([a, b]) => ({ types: a.items, corrs: b.items })))
const DATE_KEYS = ['doc_date', 'due_date']

/** Edit one value right on the card: ↵ or leaving the field saves, Esc cancels. */
function FactEdit({ k, value, onSave, onCancel }: { k: string; value: string; onSave: (v: string) => void; onCancel: () => void }) {
  const [v, setV] = useState(value)
  const [opts, setOpts] = useState<{ types: Named[]; corrs: Named[] }>({ types: [], corrs: [] })
  const done = useRef(false)
  useEffect(() => { names().then(setOpts).catch(() => {}) }, [])
  const finish = (save: boolean) => { if (done.current) return; done.current = true; if (save && v !== value) onSave(v); else onCancel() }
  const common = {
    autoFocus: true, className: 'field', value: v, 'aria-label': k,
    onKeyDown: (e: React.KeyboardEvent) => { if (e.key === 'Enter') { e.preventDefault(); finish(true) } else if (e.key === 'Escape') { e.preventDefault(); finish(false) } },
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

export function StackCard({ doc, pool, onDone, onBack }: { doc: DocDetail; pool: Tag[]; onDone: (how: 'file' | 'later' | 'trash') => void; onBack: (id: string) => void }) {
  const [d, setD] = useState(doc)
  const [fly, setFly] = useState('')
  const start = useRef<{ x: number; y: number } | null>(null)
  const [dx, setDx] = useState(0)
  // Narrow cards (phone, small window): the details float over the document; the handle folds them to title and buttons.
  const [peek, setPeekState] = useState(() => { try { return localStorage.getItem(peekKey) === '1' } catch { return false } })
  const setPeek = (v: boolean) => { setPeekState(v); try { localStorage.setItem(peekKey, v ? '1' : '0') } catch { /* private mode */ } }
  useEffect(() => setD(doc), [doc])
  const sug = d.suggestions ?? {}
  const tagSugs = ((sug.tags as TagSug[] | undefined) ?? []).filter(s => !d.tags.some(t2 => t2.name.toLowerCase() === s.name.toLowerCase()))
  const facts = FACTS.filter(([k]) => sug[k] && !Array.isArray(sug[k]))
  const applied = (k: string) => {
    const s = sug[k] as Suggestion
    if (k === 'correspondent') return d.correspondent === s.value
    if (k === 'doc_type') return d.doc_type === s.value
    if (k === 'amount') return d.amount === s.value
    if (k === 'invoice_number' || k === 'iban') return d.fields?.[k] === s.value
    return (d as unknown as Record<string, unknown>)[k] === s.value
  }
  const applyKeys = async (keys: string[]) => setD(await api.apply(d.id, keys))
  const [editing, setEditing] = useState<string | null>(null)
  const current = (k: string): unknown => k === 'invoice_number' || k === 'iban' ? d.fields?.[k] : (d as unknown as Record<string, unknown>)[k]
  const saveFact = async (k: string, v: string) => {
    setEditing(null)
    const val = v.trim()
    const body: Record<string, unknown> = {}
    if (k === 'invoice_number' || k === 'iban') body.fields = { ...(d.fields ?? {}), [k]: val }
    else if (k === 'amount') { const n = Number(val.replace(/\s/g, '').replace(/\.(?=\d{3}(\D|$))/g, '').replace(',', '.')); if (val) body.amount = n; else body.clear = ['amount'] }
    else if (DATE_KEYS.includes(k)) { if (val) body[k] = val; else body.clear = [k] }
    else body[k] = val
    try { setD(await api.update(d.id, body)) } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
  }
  const takeTag = async (s: TagSug) => setD(await api.tag(d.id, [s.name], [], s.group))
  const decide = useCallback(async (how: 'file' | 'later' | 'trash') => {
    setFly(how === 'file' ? 'fly-right' : how === 'later' ? 'fly-left' : 'fly-up')
    try {
      if (how === 'file') {
        const keys = facts.filter(([k]) => !applied(k)).map(([k]) => k)
        if (keys.length) await api.apply(d.id, keys)
        await api.file(d.id)
        toast(t('filedToast', d.title), async () => { await api.unfile(d.id); onBack(d.id); changed() })
      } else if (how === 'trash') {
        await api.trash(d.id)
        toast(t('trashToast', d.title), async () => { await api.restore(d.id); onBack(d.id); changed() })
      } else toast(t('laterToast', d.title), () => onBack(d.id))
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
    setTimeout(() => onDone(how), 220)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [d, onDone])
  const keyMap: Record<string, () => void> = { ArrowRight: () => decide('file'), Enter: () => decide('file'), ArrowLeft: () => decide('later'), ArrowUp: () => decide('trash'), z: () => { undoLast() } }
  tagSugs.slice(0, 9).forEach((s, i) => { keyMap[String(i + 1)] = () => takeTag(s) })
  useKeys(keyMap, [d, decide])
  return (
    <article className={`stack-card ${fly}`} style={dx ? { transform: `translateX(${dx}px) rotate(${dx / 30}deg)`, transition: 'none' } : undefined}
      onPointerDown={e => { if ((e.target as HTMLElement).closest('button,input,a,iframe')) return; start.current = { x: e.clientX, y: e.clientY } }}
      onPointerMove={e => { if (start.current) setDx(e.clientX - start.current.x) }}
      onPointerUp={e => {
        if (!start.current) return
        const mx = e.clientX - start.current.x, my = e.clientY - start.current.y
        start.current = null; setDx(0)
        if (mx > 120) decide('file'); else if (mx < -120) decide('later'); else if (my < -140) decide('trash')
      }}>
      <div className="preview"><Preview doc={d} /></div>
      <div className={`stack-body ${peek ? 'peek' : ''}`}>
        <button type="button" className="sheet-handle" onClick={() => setPeek(!peek)} aria-expanded={!peek} aria-label={peek ? t('showDetails') : t('hideDetails')} title={peek ? t('showDetails') : t('hideDetails')}><i /></button>
        <div className="stack-head">
          <div className="small muted">{t(`via_${d.source}` as Key)} · {fmtDate(d.created_at)} · {d.text_source ? `${t('textSource')}: ${d.text_source}` : t('noText')}</div>
          <h2><Link to={`/documents/${d.id}`} style={{ color: 'inherit', textDecoration: 'none' }}>{d.title}</Link></h2>
        </div>
        {facts.length > 0 && (
          <div className="facts">
            {facts.slice(0, 6).map(([k, label]) => {
              const sg = sug[k] as Suggestion
              const own = current(k)
              const shown = own != null && own !== '' ? factValue(k, { ...sg, value: own } as Suggestion) : factValue(k, sg)
              const title = k === 'iban' ? 'IBAN' : k === 'invoice_number' ? t('invoiceNo' as Key) : t(label)
              const cls = `fact ${applied(k) || (own != null && own !== '') ? 'applied' : ''} ${sg.check === 'found' ? 'found' : 'tocheck'}`
              if (editing === k) return (
                <div key={k} className={`${cls} editing`}>
                  <div className="small muted">{title}</div>
                  <FactEdit k={k} value={editValue(k, own != null && own !== '' ? own : sg.value)} onSave={v => saveFact(k, v)} onCancel={() => setEditing(null)} />
                </div>
              )
              return (
                <button key={k} className={cls} title={applied(k) ? t('edit') : t('apply')}
                  onClick={() => (applied(k) || (own != null && own !== '') ? setEditing(k) : applyKeys([k]))}>
                  <div className="small muted row" style={{ gap: 6 }}><span className="grow">{title}</span>
                    <span className="fact-edit" role="button" tabIndex={-1} aria-label={t('edit')} onClick={e => { e.stopPropagation(); setEditing(k) }}>✎</span></div>
                  <div className="v">{shown}</div>
                  {own != null && own !== '' && String(own) !== String(sg.value)
                    ? <div className="ok">✎ {t('src_user')}</div>
                    : <div className={sg.check === 'found' ? 'ok' : 'chk'}>{sg.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}{sg.source === 'llm' ? ' · ✦' : ''}</div>}
                </button>
              )
            })}
          </div>
        )}
        <TagEditor tags={d.tags} pool={pool} onAdd={async (n, g) => setD(await api.tag(d.id, [n], [], g))} onRemove={async n => setD(await api.tag(d.id, [], [n]))} />
        {tagSugs.length > 0 && (
          <div className="tag-row">
            <span className="group">{t('suggestions')}</span>
            {tagSugs.slice(0, 9).map((s, i) => <SuggestChip key={s.name} s={s} index={i + 1} onTake={() => takeTag(s)} />)}
          </div>
        )}
        <div className="grow" />
        <div className="row stack-actions">
          <button className="btn primary big" onClick={() => decide('file')} title={`${t('fileWithSuggestions')} (→)`}><Svg d={ICON_FILE} /><span className="label">{t('fileWithSuggestions')}</span><span className="label-short">{t('fileIt')}</span></button>
          <button className="btn big" onClick={() => decide('later')} title={`${t('later')} (←)`} aria-label={t('later')}><Svg d={ICON_LATER} /><span className="label">{t('later')}</span></button>
          <div className="grow" />
          <button className="btn big ghost" onClick={() => decide('trash')} title={`${t('trash')} (↑)`} aria-label={t('trash')}><Svg d={ICON_TRASH} /><span className="label">{t('trash')}</span></button>
        </div>
        <div className="small muted keys-hint">{t('keysHint')}</div>
      </div>
    </article>
  )
}

// The sheets under the top one: offset and slightly turned, like a real pile of paper (nearest first).
const PILE: [number, number, number][] = [[6, 8, 1.2], [-4, 14, -1.3], [8, 19, 1.8], [-6, 24, -0.9]]

export function StackPage() {
  const [ids, setIds] = useState<string[] | null>(null)
  const [skipped, setSkipped] = useState<string[]>([])
  const [front, setFront] = useState<string | null>(null)
  const [doc, setDoc] = useState<DocDetail | null>(null)
  const [pool, setPool] = useState<Tag[]>([])
  const load = useCallback(async () => {
    const r = await api.list({ status: 'inbox', limit: 500 })
    setIds(r.items.map(x => x.id).reverse())
    setPool((await api.tags()).items)
  }, [])
  useEffect(() => {
    load()
    window.addEventListener('docs:changed', load)
    return () => window.removeEventListener('docs:changed', load)
  }, [load])
  const rest = ids ? [...ids.filter(i => !skipped.includes(i)), ...skipped.filter(i => ids.includes(i))] : []
  // An undone step brings its document back on top.
  const order = front && rest.includes(front) ? [front, ...rest.filter(i => i !== front)] : rest
  const current = order[0]
  useEffect(() => { if (current) api.get(current).then(setDoc); else setDoc(null) }, [current])
  if (ids === null) return null
  return (
    <section>
      <div className="page-head">
        <h1>{t('stack')}</h1>
        {order.length > 0 && <span className="muted small">{t('stackOf', 1, order.length)}</span>}
      </div>
      {!current && (
        <div className="done-state">
          <div className="big">{t('allFiled')} ✓</div>
          <div>{t('allFiledHint')}</div>
          <div className="row"><Link className="btn" to="/scan">{t('scan')}</Link><Link className="btn" to="/documents">{t('documents')}</Link></div>
        </div>
      )}
      {current && doc && doc.id === current && (
        <div className="stack-wrap">
          {PILE.slice(0, Math.min(order.length - 1, PILE.length)).reverse().map(([x, y, r], i, all) => (
            <div key={all.length - i} className="stack-back" aria-hidden="true" style={{ transform: `translate(${x}px, ${y}px) rotate(${r}deg)` }} />
          ))}
          <StackCard key={doc.id} doc={doc} pool={pool} onBack={id => { setSkipped(s => s.filter(x => x !== id)); setFront(id) }} onDone={how => {
            if (front === doc.id) setFront(null)
            if (how === 'later') setSkipped(s => [...s.filter(x => x !== doc.id), doc.id])
            else setIds(list => (list ?? []).filter(x => x !== doc.id))
            changed()
          }} />
        </div>
      )}
    </section>
  )
}
