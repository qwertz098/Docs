// The unsorted stack as a card stack: one document at a time, suggestions as chips, swipe or keys to decide.
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, fileUrl, thumbUrl, type DocDetail, type Suggestion, type Tag, type TagSug } from '../api'
import { changed } from '../App'
import { t, type Key } from '../i18n'
import { SuggestChip, TagEditor, fmtAmount, fmtDate, toast, useKeys } from '../ui'

const FACTS: [string, Key][] = [['amount', 'amount'], ['due_date', 'due'], ['doc_date', 'date'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['invoice_number', 'fields'], ['iban', 'fields']]

/** Pages as pictures rendered by the server (PDF viewers in frames fail on phones); click opens the original. */
export function Preview({ doc, all = false }: { doc: DocDetail; all?: boolean }) {
  const main = doc.files.find(f => f.role === 'main')
  if (!main) return null
  const pdf = main.content_type === 'application/pdf'
  if (!pdf && !main.content_type.startsWith('image/')) return <img src={thumbUrl(doc.id)} alt={doc.title} onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />
  const n = all && pdf ? Math.min(main.pages ?? 1, 30) : 1
  return (
    <a className="pages-col" href={fileUrl(main.id)} target="_blank" rel="noreferrer" title={t('open')}>
      {Array.from({ length: n }, (_, i) => <img key={i} src={`/api/v1/documents/${doc.id}/page/${i + 1}?w=1200`} alt={`${doc.title} ${i + 1}`} loading="lazy" />)}
    </a>
  )
}

function factValue(key: string, s: Suggestion) {
  const v = s.value as string | number
  if (key === 'amount') return fmtAmount(Number(v), 'EUR')
  if (key.endsWith('date')) return fmtDate(String(v))
  return String(v)
}

export function StackCard({ doc, pool, onDone }: { doc: DocDetail; pool: Tag[]; onDone: (how: 'file' | 'later' | 'trash') => void }) {
  const [d, setD] = useState(doc)
  const [fly, setFly] = useState('')
  const start = useRef<{ x: number; y: number } | null>(null)
  const [dx, setDx] = useState(0)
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
  const takeTag = async (s: TagSug) => setD(await api.tag(d.id, [s.name], [], s.group))
  const decide = useCallback(async (how: 'file' | 'later' | 'trash') => {
    setFly(how === 'file' ? 'fly-right' : how === 'later' ? 'fly-left' : 'fly-up')
    try {
      if (how === 'file') {
        const keys = facts.filter(([k]) => !applied(k)).map(([k]) => k)
        if (keys.length) await api.apply(d.id, keys)
        await api.file(d.id)
        toast(t('filedToast', d.title), async () => { await api.unfile(d.id); changed() })
      } else if (how === 'trash') {
        await api.trash(d.id)
        toast(t('trashToast', d.title), async () => { await api.restore(d.id); changed() })
      } else toast(t('laterToast', d.title))
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
    setTimeout(() => onDone(how), 220)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [d, onDone])
  const keyMap: Record<string, () => void> = { ArrowRight: () => decide('file'), Enter: () => decide('file'), ArrowLeft: () => decide('later'), ArrowUp: () => decide('trash') }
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
      <div className="stack-body">
        <div>
          <div className="small muted">{t(`via_${d.source}` as Key)} · {fmtDate(d.created_at)} · {d.text_source ? `${t('textSource')}: ${d.text_source}` : t('noText')}</div>
          <h2><Link to={`/documents/${d.id}`} style={{ color: 'inherit', textDecoration: 'none' }}>{d.title}</Link></h2>
        </div>
        {facts.length > 0 && (
          <div className="facts">
            {facts.slice(0, 6).map(([k, label]) => {
              const s = sug[k] as Suggestion
              return (
                <button key={k} className={`fact ${applied(k) ? 'applied' : ''}`} onClick={() => applyKeys([k])} title={t('apply')}>
                  <div className="small muted">{k === 'iban' ? 'IBAN' : k === 'invoice_number' ? t('invoiceNo' as Key) : t(label)}</div>
                  <div className="v">{factValue(k, s)}</div>
                  <div className={s.check === 'found' ? 'ok' : 'chk'}>{s.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}{s.source === 'llm' ? ' · ✦' : ''}</div>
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
          <button className="btn primary big" onClick={() => decide('file')}>{t('fileWithSuggestions')} →</button>
          <button className="btn big" onClick={() => decide('later')}>← <span className="label">{t('later')}</span></button>
          <div className="grow" />
          <button className="btn big ghost" onClick={() => decide('trash')}>↑ <span className="label">{t('trash')}</span></button>
        </div>
        <div className="small muted keys-hint">{t('keysHint')}</div>
      </div>
    </article>
  )
}

export function StackPage() {
  const [ids, setIds] = useState<string[] | null>(null)
  const [skipped, setSkipped] = useState<string[]>([])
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
  const order = ids ? [...ids.filter(i => !skipped.includes(i)), ...skipped.filter(i => ids.includes(i))] : []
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
          {order.length > 2 && <div className="stack-back" style={{ inset: '18px 26px -10px 26px', opacity: 0.5 }} />}
          {order.length > 1 && <div className="stack-back" style={{ inset: '9px 13px -5px 13px', opacity: 0.8 }} />}
          <StackCard key={doc.id} doc={doc} pool={pool} onDone={how => {
            if (how === 'later') setSkipped(s => [...s.filter(x => x !== doc.id), doc.id])
            else setIds(list => (list ?? []).filter(x => x !== doc.id))
            changed()
          }} />
        </div>
      )}
    </section>
  )
}
