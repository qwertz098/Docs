// Documents: one place to search, filter and ask. Without a search it opens with view tiles (built-in and own);
// a search or a tile shows the hits with filters on the left (phone: a sheet), and a question gets an answer card
// with sources above the hits. Editing tags, correspondents and types lives in Settings › Filing.
import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, thumbUrl, type DocSummary, type Named, type Tag, type View, originalUrl } from '../api'
import { changed } from '../App'
import { t, type Key } from '../i18n'
import { afterUndo, dragOut, fmtAmount, fmtDate, toast, typeName, useHidden } from '../ui'
import { groupTags, tagLabel } from './Tags'

export function DocTile({ d }: { d: DocSummary }) {
  return (
    <Link to={`/documents/${d.id}`} className="tile" onDragStart={e => dragOut(e, originalUrl(d.id), `${d.title}.pdf`)}>
      <div className="thumb"><img src={thumbUrl(d.id)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></div>
      <div className="meta">
        <div className="t" title={d.title}>{d.title}</div>
        <div className="small muted">{[d.correspondent, fmtDate(d.doc_date), fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ') || fmtDate(d.created_at)}</div>
        <div className="dots">{d.tags.map(x => <span key={x.id} className="chip" style={{ height: 22, fontSize: 11, ['--c' as string]: x.color }}><i className="dot" />{tagLabel(x)}</span>)}</div>
        {d.snippet && <div className="snippet">{d.snippet}</div>}
      </div>
    </Link>
  )
}

const QUESTION = /\?\s*$|^(wann|wie|was|wo|wer|wen|wem|welche[rsmn]?|wieviel|warum|weshalb|wozu|habe|hab|hat|ist|sind|gibt|muss|kann|when|what|how|where|who|which|why|do|does|did|is|are|can)\b/i
export const isQuestion = (q: string) => q.trim().length > 8 && QUESTION.test(q.trim())
export const viewName = (v: View) => {
  const y = new Date().getFullYear()
  if (v.builtin === 'tax') return t('view_tax_year', y)
  if (v.builtin === 'tax_last') return t('view_tax_last_year', y - 1)
  return v.builtin ? t(`view_${v.builtin}` as Key) : v.name
}

type Answer = Awaited<ReturnType<typeof api.ask>>
type Box = { place: string; papers: number }

function AnswerCard({ q }: { q: string }) {
  const [res, setRes] = useState<Answer | null>(null)
  const [busy, setBusy] = useState(true)
  useEffect(() => { let on = true; setBusy(true); setRes(null); api.ask(q).then(r => { if (on) setRes(r) }).catch(() => undefined).finally(() => on && setBusy(false)); return () => { on = false } }, [q])
  if (!busy && (!res || !res.model)) return null
  return (
    <div className="card col answer-card" aria-live="polite">
      <div className="small muted">✦ {t('aiAnswer')}</div>
      {busy ? <div className="muted">{t('processing')}</div> : <div className="answer">{res!.answer}</div>}
      {res && res.sources.length > 0 && <div className="row small" style={{ gap: 6 }}>{res.sources.map(s => <Link key={s.id} className="chip" to={`/documents/${s.id}`}>[{s.n}] {s.title}</Link>)}</div>}
    </div>
  )
}

type FacetItem = { key: string; label: string; count?: number | null; on: boolean; color?: string; toggle: () => void }
function Facet({ title, items, open = true }: { title: string; items: FacetItem[]; open?: boolean }) {
  const [more, setMore] = useState(false)
  if (!items.length) return null
  const shown = more || items.length <= 8 ? items : items.slice(0, 8)
  return (
    <details className="facet" open={open || items.some(x => x.on)}>
      <summary>{title}</summary>
      {shown.map(x => (
        <button key={x.key} className={`facet-item ${x.on ? 'on' : ''}`} onClick={x.toggle} aria-pressed={x.on}>
          {x.color && <i className="dot" style={{ background: x.color }} />}<span className="grow ellipsis">{x.label}</span><span className="small muted">{x.count ?? ''}</span>
        </button>
      ))}
      {items.length > 8 && <button className="btn sm ghost" onClick={() => setMore(!more)}>{more ? t('less') : t('moreItems', items.length - 8)}</button>}
    </details>
  )
}

function ViewTiles({ views, onChanged }: { views: View[]; onChanged: () => void }) {
  const hidden = useHidden()
  const [edit, setEdit] = useState(false)
  const list = edit ? views : views.filter(v => !v.hidden)
  const move = async (i: number, dir: number) => {
    const order = [...views]; const [x] = order.splice(i, 1); order.splice(i + dir, 0, x)
    await Promise.all(order.map((v, n) => api.updateView(v.id, { position: n }))); onChanged()
  }
  return (
    <div className="col" style={{ gap: 12 }}>
      <div className="row"><h2 className="grow" style={{ margin: 0 }}>{t('views')}</h2><button className="btn sm ghost" onClick={() => setEdit(!edit)}>{edit ? t('done') : t('editViews')}</button></div>
      <div className="view-grid">
        {!edit && <Link className="card view-tile" to="/documents?all=1"><b>{t('allDocuments')}</b><span className="small muted">→</span></Link>}
        {list.filter(v => !hidden.has(v.id)).map(v => {
          const i = views.indexOf(v)
          const body = <>
            <div className="row" style={{ flexWrap: 'nowrap' }}><b className="grow ellipsis">{viewName(v)}</b><span className="count">{v.count}</span></div>
            <div className="thumbs">{(v.previews ?? []).map(id => <img key={id} src={thumbUrl(id)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} />)}</div>
          </>
          return edit ? (
            <div key={v.id} className={`card view-tile ${v.hidden ? 'off' : ''}`}>
              {body}
              <div className="row" style={{ gap: 4 }}>
                <button className="btn sm ghost" disabled={i === 0} onClick={() => move(i, -1)} aria-label="↑">↑</button>
                <button className="btn sm ghost" disabled={i === views.length - 1} onClick={() => move(i, 1)} aria-label="↓">↓</button>
                <button className="btn sm ghost" onClick={async () => { await api.updateView(v.id, { hidden: !v.hidden }); onChanged() }}>{v.hidden ? t('show') : t('hide')}</button>
                {!v.builtin && <button className="btn sm ghost danger" onClick={() => afterUndo(t('removedToast', v.name), v.id, async () => { await api.deleteView(v.id); onChanged() })}>×</button>}
              </div>
            </div>
          ) : <Link key={v.id} className="card view-tile" to={`/documents?view=${v.id}`}>{body}</Link>
        })}
      </div>
    </div>
  )
}

export function DocumentsPage() {
  const [params, setParams] = useSearchParams()
  const [res, setRes] = useState<{ total: number; items: DocSummary[] } | null>(null)
  const [tags, setTags] = useState<Tag[]>([])
  const [corrs, setCorrs] = useState<Named[]>([])
  const [types, setTypes] = useState<Named[]>([])
  const [views, setViews] = useState<View[]>([])
  const [boxes, setBoxes] = useState<Box[]>([])
  const [sheet, setSheet] = useState(false)
  const [askAnyway, setAskAnyway] = useState(false)
  const corr = params.get('correspondent') ?? '', q = params.get('q') ?? '', mode = params.get('mode') ?? 'hybrid', status = params.get('status') ?? '', trash = params.get('trash') === '1'
  const chosen = params.getAll('tag'), viewId = params.get('view'), place = params.get('place') ?? '', type = params.get('doc_type') ?? '', all = params.get('all') === '1'
  const view = viewId ? views.find(v => v.id === viewId) ?? null : null
  const home = !q && !viewId && !all && !corr && !status && !trash && !place && !type && chosen.length === 0
  const update = (fn: (p: URLSearchParams) => void) => { const p = new URLSearchParams(params); fn(p); p.delete('all'); if (![...p.keys()].length) p.set('all', '1'); setParams(p) }
  const setOne = (k: string, v: string) => update(p => { if (p.get(k) === v || !v) p.delete(k); else p.set(k, v); p.delete('view') })
  const toggleTag = (name: string) => update(p => { const list = p.getAll('tag'); const next = list.includes(name) ? list.filter(n => n !== name) : [...list, name]; p.delete('tag'); next.forEach(n => p.append('tag', n)); p.delete('view') })
  const loadFacets = async () => {
    const [a, b, c, v] = await Promise.all([api.tags(), api.correspondents(), api.docTypes(), api.views()])
    setTags(a.items); setCorrs(b.items.filter(x => x.count !== 0)); setTypes(c.items.filter(x => x.count !== 0)); setViews(v.items)
    fetch('/api/v1/paper/boxes').then(r => (r.ok ? r.json() : { items: [] })).then(j => setBoxes(j.items ?? [])).catch(() => setBoxes([]))
  }
  useEffect(() => { loadFacets(); window.addEventListener('docs:changed', loadFacets); return () => window.removeEventListener('docs:changed', loadFacets) }, [])
  useEffect(() => setAskAnyway(false), [q])
  const query = (): Record<string, unknown> => view ? { ...view.query } : { q, mode, status, trash, tags: chosen, correspondent: corr || undefined, doc_type: type || undefined, place: place || undefined }
  useEffect(() => {
    if (home) { setRes(null); return }
    if (viewId && !view) return
    const load = async () => {
      const qy = query()
      const url = new URLSearchParams()
      for (const [k, val] of Object.entries(qy)) {
        if (Array.isArray(val)) val.forEach(x => url.append(k, String(x)))
        else if (val !== undefined && val !== '' && val !== false) url.set(k, String(val))
      }
      url.set('limit', '200')
      const r = await fetch(`/api/v1/documents?${url}`)
      setRes(await r.json())
    }
    load()
    window.addEventListener('docs:changed', load)
    return () => window.removeEventListener('docs:changed', load)
  }, [home, q, mode, status, trash, corr, place, type, chosen.join('|'), viewId, view?.id]) // eslint-disable-line react-hooks/exhaustive-deps
  const saveView = async () => {
    const name = prompt(t('name'), [q, corr, ...chosen].filter(Boolean).join(' + ') || t('views'))
    if (!name) return
    await api.createView(name, query())
    toast(t('saved')); changed()
  }
  const exportUrl = () => {
    if (view) return `/api/v1/views/${view.id}/export`
    const u = new URLSearchParams()
    if (q) u.set('q', q)
    if (status) u.set('status', status)
    chosen.forEach(x => u.append('tags', x))
    return `/api/v1/export?${u}`
  }
  const active: [string, () => void][] = [
    ...(view ? [[viewName(view), () => update(p => p.delete('view'))] as [string, () => void]] : []),
    ...(status ? [[status === 'inbox' ? t('inbox') : t('filed'), () => setOne('status', '')] as [string, () => void]] : []),
    ...chosen.map(n => [tagLabel(tags.find(x => x.name === n) ?? ({ name: n, kind: 'label' } as Tag)), () => toggleTag(n)] as [string, () => void]),
    ...(corr ? [[corr, () => setOne('correspondent', '')] as [string, () => void]] : []),
    ...(type ? [[typeName(type, types.find(x => x.code === type)?.name), () => setOne('doc_type', '')] as [string, () => void]] : []),
    ...(place ? [[`📦 ${place}`, () => setOne('place', '')] as [string, () => void]] : []),
    ...(trash ? [[t('trash'), () => setOne('trash', '')] as [string, () => void]] : []),
  ]
  const groups = useMemo(() => groupTags(tags), [tags])
  const filters = (
    <>
      <Facet title={t('views')} open={false} items={views.filter(v => !v.hidden).map(v => ({ key: v.id, label: viewName(v), count: v.count, on: viewId === v.id, toggle: () => update(p => { if (viewId === v.id) p.delete('view'); else p.set('view', v.id) }) }))} />
      <Facet title={t('statusGroup')} items={[
        { key: 'inbox', label: t('inbox'), on: status === 'inbox', toggle: () => setOne('status', 'inbox') },
        { key: 'filed', label: t('filed'), on: status === 'filed', toggle: () => setOne('status', 'filed') },
        ...(groups.find(([g]) => g === t('statusGroup'))?.[1] ?? []).map(x => ({ key: x.id, label: tagLabel(x), count: x.count, color: x.color, on: chosen.includes(x.name), toggle: () => toggleTag(x.name) })),
      ]} />
      {groups.filter(([g]) => g !== t('statusGroup')).map(([g, list]) => (
        <Facet key={g} title={g} items={list.map(x => ({ key: x.id, label: tagLabel(x), count: x.count, color: x.color, on: chosen.includes(x.name), toggle: () => toggleTag(x.name) }))} />
      ))}
      <Facet title={t('correspondent')} open={false} items={corrs.map(c => ({ key: c.id, label: c.name, count: c.count, on: corr === c.name, toggle: () => setOne('correspondent', c.name) }))} />
      <Facet title={t('type')} open={false} items={types.map(c => ({ key: c.id, label: typeName(c.code, c.name), count: c.count, on: type === c.code, toggle: () => setOne('doc_type', c.code ?? '') }))} />
      {boxes.length > 0 && <Facet title={t('boxMode')} open={false} items={boxes.map(b => ({ key: b.place, label: `📦 ${b.place}`, count: b.papers, on: place === b.place, toggle: () => setOne('place', b.place) }))} />}
      <Link className="small" to="/settings/filing">{t('editInSettings')}</Link>
    </>
  )
  if (home) return <section><div className="page-head"><h1>{t('documents')}</h1></div><ViewTiles views={views} onChanged={loadFacets} /></section>
  return (
    <section className="docs-layout">
      <aside className="facets" aria-label={t('filters')}>{filters}</aside>
      <div className="col" style={{ gap: 12, minWidth: 0 }}>
        <div className="page-head" style={{ marginBottom: 0 }}>
          <h1>{view ? viewName(view) : q ? t('quoted', q) : t('documents')}</h1>
          <span className="muted small">{res ? t('count', res.total) : ''}</span>
        </div>
        {q && !view && (isQuestion(q) || askAnyway) && <AnswerCard q={q} />}
        <div className="row" style={{ gap: 6 }}>
          <Link className="btn sm ghost" to="/documents">← {t('views')}</Link>
          <button className="btn sm filter-btn" onClick={() => setSheet(true)}>⚲ {t('filters')}{active.length ? ` (${active.length})` : ''}</button>
          {active.map(([label, off]) => <button key={label} className="chip" onClick={off} title={t('remove')}>{label} ×</button>)}
          {q && !view && !isQuestion(q) && !askAnyway && <button className="btn sm ghost" onClick={() => setAskAnyway(true)}>✦ {t('askAi')}</button>}
          <div className="grow" />
          {q && <select className="field" style={{ width: 170, height: 30 }} value={mode} onChange={e => update(p => p.set('mode', e.target.value))} aria-label={t('searchMode')}>
            <option value="hybrid">{t('modeHybrid')}</option><option value="words">{t('modeWords')}</option><option value="meaning">{t('modeMeaning')}</option>
          </select>}
          {!view && (q || active.length > 0) && <button className="btn sm" onClick={saveView}>{t('saveView')}</button>}
          <a className="btn sm" href={exportUrl()}>{t('export')}</a>
        </div>
        {res && res.items.length === 0 && <p className="muted">{t('empty')}</p>}
        <div className="grid">{res?.items.map(d => <DocTile key={d.id} d={d} />)}</div>
      </div>
      {sheet && (
        <div className="sheet-bg" onClick={() => setSheet(false)}>
          <div className="sheet filters-sheet" onClick={e => e.stopPropagation()}>
            <div className="row"><b className="grow">{t('filters')}</b><button className="btn sm primary" onClick={() => setSheet(false)}>{t('showHits', res?.total ?? 0)}</button></div>
            {filters}
          </div>
        </div>
      )}
    </section>
  )
}
