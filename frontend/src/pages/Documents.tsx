// Documents: one place to search, filter and ask. Without a search it opens with view tiles (built-in and own);
// a search or a tile shows the hits with filters on the left (phone: a sheet), and a question gets an answer card
// with sources above the hits. Hits come page by page ("Load more"); the export takes the same filters.
// Editing tags, correspondents and types lives in Settings › Filing. Every hit has a tick box: ticked documents (or all
// matches of the filter) are changed together through the bar at the bottom (document.batch, preview first); a few ticked
// documents can be merged into a new one (the originals stay). The filter "possible duplicates" shows what looks alike,
// "incomplete scans" the documents whose pages are all in another one.
// Views: "+ New view" opens the list with the filters open (phone: the filter sheet); "Change filters" on an own view
// puts its filters into the URL (lib/viewquery.ts) with a banner to update the view or save a new one; a view that comes
// with Docs is copied as a template first (view.copy). Own views are renamed in "Edit views".
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { api, thumbUrl, type DocSummary, type Named, type Tag, type View } from '../api'
import { ASK_MAX, BatchBar, BatchDialog, MAIL_MAX, TODO_MAX } from '../components/Batch'
import { AskPanel } from '../components/AskPanel'
import { TodoCreateDialog } from '../components/Todos'
import { useTodoConnection } from '../lib/opentodo'
import { SendMailDialog } from '../components/SendMail'
import type { BatchKind } from '../lib/batch'
import { DocTile } from '../components/DocTile'
import { MergeDialog } from '../components/Pages'
import { MoreFilters } from '../components/MoreFilters'
import { moreChips } from '../lib/filters'
import { hasFilters, paramsToQuery, queryToParams } from '../lib/viewquery'
import { NONE, addShown, batchTarget, isSelected, keepShown, offerMatches, selectMatches, selectShown, selectedCount, toggle, type Selection } from '../lib/selection'
import { TargetSpacePicker } from '../components/SpacePicker'
import { useMe } from '../lib/session'
import { Dialog, promptDialog } from '../components/Dialog'
import { ErrorBox } from '../components/Load'
import { changed, useChanged } from '../lib/events'
import { filenameOf, http, saveBlob } from '../lib/http'
import { groupTags, tagLabel, typeName } from '../lib/docs'
import { groupTree, pathOfName, tagPath, tagTree } from '../lib/tagtree'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { afterUndo, toast, toastError, useHidden } from '../lib/toast'
import { t, tMaybe } from '../i18n'
import { readBrowse, saveBrowse } from '../lib/browse'

const PAGE = 60
const isPhone = () => typeof window.matchMedia === 'function' && window.matchMedia('(max-width: 760px)').matches

const QUESTION = /\?\s*$|^(wann|wie|was|wo|wer|wen|wem|welche[rsmn]?|wieviel|warum|weshalb|wozu|habe|hab|hat|ist|sind|gibt|muss|kann|when|what|how|where|who|which|why|do|does|did|is|are|can)\b/i
const isQuestion = (q: string) => q.trim().length > 8 && QUESTION.test(q.trim())
const viewName = (v: View) => {
  const y = new Date().getFullYear()
  // the server names the tax year of the country ("2026", or "2026/27" in the UK)
  if (v.builtin === 'tax') return t('view_tax_year', v.period ?? y)
  if (v.builtin === 'tax_last') return t('view_tax_last_year', v.period ?? y - 1)
  return v.builtin ? tMaybe(`view_${v.builtin}`) ?? v.name : v.name
}

type Answer = Awaited<ReturnType<typeof api.ask>>
type Box = { place: string; papers: number }

function AnswerCard({ q, asked }: { q: string; asked?: boolean }) {
  const [res, setRes] = useState<Answer | null>(null)
  const [busy, setBusy] = useState(true)
  useEffect(() => { let on = true; setBusy(true); setRes(null); api.ask(q).then(r => { if (on) setRes(r) }).catch(() => undefined).finally(() => on && setBusy(false)); return () => { on = false } }, [q])
  if (!busy && res?.count) {  // „how many …?": counted by the database with the list's filters, not by the language model
    const c = res.count
    return (
      <div className="card col answer-card" aria-live="polite" data-count={c.n}>
        <div className="small muted">{t('askCountFrom')}</div>
        <div className="answer"><b>{t(c.capped ? 'askCountAtLeast' : 'askCount', c.n)}</b></div>
        <div className="row small" style={{ gap: 6 }}>
          {c.query && <code className="break">{c.query}</code>}
          <Link className="btn sm" to={`/documents?q=${encodeURIComponent(c.query)}`}>{t('askCountShow')}</Link>
        </div>
      </div>
    )
  }
  if (!busy && (!res || !res.model)) return asked ? <div className="card small muted answer-card" role="status">{t('askNoAi')}</div> : null
  return (
    <div className="card col answer-card" aria-live="polite">
      <div className="small muted">✦ {t('aiAnswer')}</div>
      {busy ? <div className="muted">{t('processing')}</div> : <div className="answer">{res!.answer}</div>}
      {res && res.sources.length > 0 && <div className="row small" style={{ gap: 6 }}>{res.sources.map(s => <Link key={s.id} className="chip" to={`/documents/${s.id}`}>[{s.n}] {s.title}</Link>)}</div>}
    </div>
  )
}

type FacetItem = { key: string; label: string; count?: number | null; on: boolean; color?: string; toggle: () => void; depth?: number; title?: string }
function Facet({ title, items, open = true }: { title: string; items: FacetItem[]; open?: boolean }) {
  const [more, setMore] = useState(false)
  if (!items.length) return null
  const shown = more || items.length <= 8 ? items : items.slice(0, 8)
  return (
    <details className="facet" open={open || items.some(x => x.on)}>
      <summary>{title}</summary>
      {shown.map(x => (
        <button key={x.key} className={`facet-item ${x.on ? 'on' : ''}`} onClick={x.toggle} aria-pressed={x.on} title={x.title} data-depth={x.depth || undefined}>
          {x.depth ? <span className="tree-pad" aria-hidden="true" style={{ width: x.depth * 14 }} /> : null}
          {x.color && <i className="dot" style={{ background: x.color }} />}<span className="grow ellipsis">{x.label}</span><span className="small muted">{x.count ?? ''}</span>
        </button>
      ))}
      {items.length > 8 && <button className="btn sm ghost" onClick={() => setMore(!more)}>{more ? t('less') : t('moreItems', items.length - 8)}</button>}
    </details>
  )
}

function ViewTiles({ views, onChanged, onCopy, onNew }: { views: View[]; onChanged: () => void; onCopy: (v: View) => void; onNew: () => void }) {
  const hidden = useHidden()
  const [edit, setEdit] = useState(false)
  const [busy, run] = useBusy()
  const list = edit ? views : views.filter(v => !v.hidden)
  const move = (i: number, dir: number) => run(async () => {
    const order = [...views]; const [x] = order.splice(i, 1); order.splice(i + dir, 0, x)
    await Promise.all(order.map((v, n) => api.updateView(v.id, { position: n }))); onChanged()
  })
  const rename = async (v: View) => {
    const name = await promptDialog(t('renameView'), v.name)
    if (!name || name === v.name) return
    try { await api.updateView(v.id, { name }); toast(t('saved')); onChanged() } catch (e) { toastError(e) }
  }
  return (
    <div className="col" style={{ gap: 12 }}>
      <div className="row"><h2 className="grow" style={{ margin: 0 }}>{t('views')}</h2><button className="btn sm ghost" aria-pressed={edit} onClick={() => setEdit(!edit)}>{edit ? t('done') : t('editViews')}</button></div>
      <div className="view-grid">
        {!edit && <Link className="card view-tile" to="/documents?all=1"><b>{t('allDocuments')}</b></Link>}
        {list.filter(v => !hidden.has(v.id)).map(v => {
          const i = views.indexOf(v)
          const name = viewName(v)
          const body = <>
            <div className="row" style={{ flexWrap: 'nowrap' }}><b className="grow ellipsis">{name}</b><span className="count">{v.count}</span></div>
            <div className="thumbs">{(v.previews ?? []).map(id => <img key={id} src={thumbUrl(id)} alt="" loading="lazy" onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} />)}</div>
          </>
          return edit ? (
            <div key={v.id} className={`card view-tile ${v.hidden ? 'off' : ''}`}>
              {body}
              <div className="row" style={{ gap: 6 }}>
                <button className="btn icon sm ghost" disabled={busy || i === 0} onClick={() => move(i, -1)} aria-label={`${t('moveUp')}: ${name}`}>↑</button>
                <button className="btn icon sm ghost" disabled={busy || i === views.length - 1} onClick={() => move(i, 1)} aria-label={`${t('moveDown')}: ${name}`}>↓</button>
                <button className="btn sm ghost" disabled={busy} onClick={() => run(async () => { await api.updateView(v.id, { hidden: !v.hidden }); onChanged() })}>{v.hidden ? t('show') : t('hide')}</button>
                {v.builtin
                  ? <button className="btn sm ghost" disabled={busy} onClick={() => onCopy(v)} aria-label={`${t('copyAsTemplate')}: ${name}`}>{t('copyAsTemplate')}</button>
                  : <button className="btn sm ghost" disabled={busy} onClick={() => void rename(v)} aria-label={`${t('rename')}: ${name}`}>{t('rename')}</button>}
                {!v.builtin && <button className="btn icon sm ghost danger" aria-label={`${t('remove')}: ${name}`} onClick={() => afterUndo(t('removedToast', v.name), v.id, async () => { await api.deleteView(v.id); onChanged() })}>×</button>}
              </div>
            </div>
          ) : <Link key={v.id} className="card view-tile" to={`/documents?view=${v.id}`}>{body}</Link>
        })}
        {!edit && <Link className="card view-tile view-new" to="/documents?new=1" onClick={onNew}><b>+ {t('newView')}</b><span className="small muted">{t('newViewSub')}</span></Link>}
      </div>
    </div>
  )
}

export function DocumentsPage() {
  const [params, setParams] = useSearchParams()
  const [res, setRes] = useState<{ total: number; items: DocSummary[] } | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [more, setMore] = useState(false)
  const [sheet, setSheet] = useState(() => (params.get('new') === '1' || params.has('edit')) && isPhone())
  const [askClicked, setAskAnyway] = useState(false)
  // the selection belongs to one filter: another filter starts with nothing ticked; gone documents drop out
  const [picks, setPicks] = useState<{ key: string; sel: Selection }>({ key: '', sel: NONE })
  const [batch, setBatch] = useState<BatchKind | null>(null)
  const [merging, setMerging] = useState(false)
  const nav = useNavigate()
  const [mail, setMail] = useState<string[] | null>(null)
  const [asking, setAsking] = useState<string[] | null>(null)
  const [todo, setTodo] = useState<string[] | null>(null)
  const todoConn = useTodoConnection()
  const [exporting, runExport] = useBusy()
  const q = params.get('q') ?? '', mode = params.get('mode') ?? 'hybrid', status = params.get('status') ?? '', trash = params.get('trash') === '1'
  const askAnyway = askClicked || params.get('ask') === '1'  // ✦ Ask AI here, or the AI symbol in the search field
  const chosen = params.getAll('tag'), viewId = params.get('view'), place = params.get('place') ?? '', all = params.get('all') === '1'
  // correspondents and types: several may be chosen (any of them)
  const corrList = params.getAll('correspondent'), typeList = params.getAll('doc_type')
  const corr = corrList.join(', ')
  const editId = params.get('edit'), newMode = params.get('new') === '1'
  const space = params.get('space') ?? '', dups = params.get('dups') === '1', partial = params.get('incomplete') === '1'
  const meNow = useMe()
  const mySpaces = (meNow?.spaces ?? []).filter(s => s.kind !== 'inbox')
  const askReady = !!meNow?.ask_ready
  const facets = useLoad(async () => {
    const [a, b, c, v] = await Promise.all([api.tags(), api.correspondents(), api.docTypes(), api.views()])
    const boxes = await http.get<{ items?: Box[] }>('/paper/boxes').then(j => j.items ?? []).catch(() => [] as Box[])
    return { tags: a.items as Tag[], corrs: b.items.filter(x => x.count !== 0) as Named[], types: c.items.filter(x => x.count !== 0) as Named[], views: v.items, boxes }
  }, [], ['tags', 'views', 'counts'])
  const { tags = [], corrs = [], types = [], views = [], boxes = [] } = facets.data ?? {}
  const view = viewId ? views.find(v => v.id === viewId) ?? null : null
  const editing = editId ? views.find(v => v.id === editId) ?? null : null
  const home = !viewId && !all && !editId && !newMode && !hasFilters(params)
  usePageTitle(view ? viewName(view) : q ? t('quoted', q) : t('documents'))
  const update = (fn: (p: URLSearchParams) => void) => { const p = new URLSearchParams(params); fn(p); p.delete('all'); if (![...p.keys()].length) p.set('all', '1'); setParams(p) }
  const setOne = (k: string, v: string) => update(p => { if (p.get(k) === v || !v) p.delete(k); else p.set(k, v); p.delete('view') })
  const toggleIn = (k: string, name: string) => update(p => { const list = p.getAll(k); const next = list.includes(name) ? list.filter(n => n !== name) : [...list, name]; p.delete(k); next.forEach(n => p.append(k, n)); p.delete('view') })
  const toggleTag = (name: string) => toggleIn('tag', name)
  useEffect(() => setAskAnyway(false), [q])
  const query = (): Record<string, unknown> => view ? { ...view.query } : paramsToQuery(params)
  // "+ New view" and "Change filters": on the phone the filters are in a sheet, so it opens by itself
  const editView = (v: View) => { const p = queryToParams(v.query); p.set('edit', v.id); setParams(p); setSheet(isPhone()) }
  const copyTemplate = async (v: View) => {
    try {
      const c = await api.copyView(v.id, t('viewCopyName', viewName(v)))
      toast(t('viewCopied', c.name)); changed('views'); editView(c)
    } catch (e) { toastError(e) }
  }
  const updateEditing = async () => {
    if (!editId) return
    try { await api.updateView(editId, { query: query() }); toast(t('viewUpdated')); changed('views'); setParams({ view: editId }) } catch (e) { toastError(e) }
  }
  const key = [home, params.toString(), view?.id].join('¦')
  const here = useLocation()
  const listAt = here.pathname + here.search
  // only the newest request counts: with two filters set in a row the first answer may come last, and would show results
  // that do not belong to the filters chosen
  const loadSeq = useRef(0)
  const load = async (offset = 0) => {
    const n = ++loadSeq.current
    // back from a document of this list: as many results as were shown (or paged through) again, so its place stays
    const kept = offset ? null : readBrowse()
    const limit = kept && kept.list === listAt ? Math.min(Math.max(PAGE, kept.ids.length), 500) : PAGE
    let r: Awaited<ReturnType<typeof api.list>>
    try { r = await api.list({ ...query(), limit, offset }) } catch (e) { if (n !== loadSeq.current) return; throw e }
    if (n !== loadSeq.current) return
    setRes(prev => (offset && prev ? { total: r.total, items: [...prev.items, ...r.items.filter(x => !prev.items.some(y => y.id === x.id))] } : r))
    setError(null)
  }
  useEffect(() => {
    loadSeq.current++  // what is still under way belongs to the list before
    if (home) { setRes(null); return }
    if (viewId && !view) return
    setRes(null)
    load().catch(setError)
  }, [key]) // eslint-disable-line react-hooks/exhaustive-deps
  const returned = useRef(false)
  // the order shown, for paging through it from a document ("‹ 3 of 17 ›", swipe); on return the list scrolls to the
  // document last looked at
  useEffect(() => {
    if (!res || home || trash) return
    const kept = readBrowse()
    const same = kept?.list === listAt
    saveBrowse({ list: listAt, query: query(), q: view ? String(view.query.q ?? '') : q, ids: res.items.map(d => d.id), total: res.total, at: same ? kept?.at : undefined })
    if (same && kept?.at && !returned.current) {
      returned.current = true
      const at = kept.at
      requestAnimationFrame(() => document.querySelector(`[data-doc="${CSS.escape(at)}"]`)?.scrollIntoView({ block: 'center' }))
    }
  }, [res]) // eslint-disable-line react-hooks/exhaustive-deps
  const sel = useMemo(() => (picks.key === key && res ? keepShown(picks.sel, res.items) : NONE), [picks, key, res])
  const setSel = (next: Selection | ((x: Selection) => Selection)) => setPicks(p => ({ key, sel: typeof next === 'function' ? next(p.key === key ? p.sel : NONE) : next }))
  const order = useMemo(() => res?.items.map(d => d.id) ?? [], [res])
  const picked = selectedCount(sel, res?.total ?? 0)
  /** Tick the mails and attachments that came with the ticked documents (document.get `mail_group`; only shown ones). */
  const withMail = async () => {
    try {
      const groups = (await Promise.all(sel.ids.map(id => api.get(id)))).map(d => d.mail_group).filter(g => !!g)
      const more = groups.flatMap(g => [...(g.mail ? [g.mail.id] : []), ...g.attachments.map(x => x.id)])
      const next = addShown(sel, order, more)
      if (next.ids.length === sel.ids.length) toast(t('btWithMailNone'))
      setSel(next)
    } catch (e) { toastError(e) }
  }
  useEffect(() => {
    if (!picked) return
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape' && !document.querySelector('dialog[open]')) setPicks(p => ({ ...p, sel: NONE })) }
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [picked])
  useChanged(() => { if (!home && (!viewId || view)) load().catch(setError) }, ['docs'])
  const saveView = async (title = t('saveView'), suggest = [q, corr, ...chosen].filter(Boolean).join(' + ') || t('views')) => {
    const name = await promptDialog(title, suggest)
    if (!name) return
    try {
      const v = await api.createView(name, query()); toast(t('saved')); changed('views')
      if (editId || newMode) setParams({ view: v.id })  // made from "+ New view" or as a copy: open it
    } catch (e) { toastError(e) }
  }
  const doExport = () => runExport(async () => {
    const { blob, truncated, response } = await api.exportZip(query(), view?.id)
    saveBlob(blob, filenameOf(response, 'docs-export.zip'))
    if (truncated) toastError(t('exportTruncated'))
  })
  const active: [string, () => void][] = [
    ...(view ? [[viewName(view), () => update(p => p.delete('view'))] as [string, () => void]] : []),
    ...(status ? [[status === 'inbox' ? t('inbox') : t('filed'), () => setOne('status', '')] as [string, () => void]] : []),
    ...chosen.map(n => [pathOfName(n, tags), () => toggleTag(n)] as [string, () => void]),
    ...corrList.map(c => [c, () => toggleIn('correspondent', c)] as [string, () => void]),
    ...typeList.map(c => [typeName(c, types.find(x => x.code === c)?.name), () => toggleIn('doc_type', c)] as [string, () => void]),
    ...moreChips(params, update),
    ...(place ? [[`📦 ${place}`, () => setOne('place', '')] as [string, () => void]] : []),
    ...(space ? [[mySpaces.find(s => s.id === space)?.name ?? t('spaces'), () => setOne('space', '')] as [string, () => void]] : []),
    ...(trash ? [[t('trash'), () => setOne('trash', '')] as [string, () => void]] : []),
    ...(dups ? [[`⧉ ${t('dupFilter')}`, () => setOne('dups', '')] as [string, () => void]] : []),
    ...(partial ? [[`◫ ${t('incFilter')}`, () => setOne('incomplete', '')] as [string, () => void]] : []),
  ]
  const groups = useMemo(() => groupTags(tags), [tags])
  const tree = groupTree(tagTree(tags))  // labels: each tag under its parent (a filter on it finds the tags below too)
  const filters = (
    <>
      <Facet title={t('views')} open={false} items={views.filter(v => !v.hidden).map(v => ({ key: v.id, label: viewName(v), count: v.count, on: viewId === v.id, toggle: () => setParams(viewId === v.id ? { all: '1' } : { view: v.id }) }))} />
      <Facet title={t('statusGroup')} items={[
        { key: 'inbox', label: t('inbox'), on: status === 'inbox', toggle: () => setOne('status', 'inbox') },
        { key: 'filed', label: t('filed'), on: status === 'filed', toggle: () => setOne('status', 'filed') },
        { key: 'dups', label: `⧉ ${t('dupFilter')}`, on: dups, toggle: () => setOne('dups', '1') },
        { key: 'incomplete', label: `◫ ${t('incFilter')}`, on: partial, toggle: () => setOne('incomplete', '1') },
        ...(groups.find(([g]) => g === t('statusGroup'))?.[1] ?? []).map(x => ({ key: x.id, label: tagLabel(x), count: x.count, color: x.color, on: chosen.includes(x.name), toggle: () => toggleTag(x.name) })),
      ]} />
      {tree.filter(([g]) => g !== t('statusGroup')).map(([g, rows]) => (
        <Facet key={g} title={g} items={rows.map(({ tag: x, depth }) => ({ key: x.id, label: tagLabel(x), count: x.count_tree ?? x.count, color: x.color, on: chosen.includes(x.name),
          toggle: () => toggleTag(x.name), depth, title: depth ? tagPath(x, tags) : undefined }))} />
      ))}
      <Facet title={t('correspondent')} open={false} items={corrs.map(c => ({ key: c.id, label: c.name, count: c.count, on: corrList.includes(c.name), toggle: () => toggleIn('correspondent', c.name) }))} />
      <Facet title={t('type')} open={false} items={types.map(c => ({ key: c.id, label: typeName(c.code, c.name), count: c.count, on: typeList.includes(c.code ?? ''), toggle: () => toggleIn('doc_type', c.code ?? '') }))} />
      {mySpaces.length > 1 && <Facet title={t('spaces')} open={false} items={mySpaces.map(s => ({ key: s.id, label: s.name, on: space === s.id, toggle: () => setOne('space', s.id) }))} />}
      {boxes.length > 0 && <Facet title={t('boxMode')} open={false} items={[...new Map(boxes.map(b => [b.place, b])).values()].map(b => ({ key: b.place, label: `📦 ${b.place}`, count: boxes.filter(x => x.place === b.place).reduce((n, x) => n + x.papers, 0), on: place === b.place, toggle: () => setOne('place', b.place) }))} />}
      <MoreFilters params={params} update={fn => update(p => { fn(p); p.delete('view') })} tags={tags} open={newMode} />
      <Link className="small" to="/settings/filing">{t('editInSettings')}</Link>
    </>
  )
  if (home) return (
    <section>
      <div className="page-head"><h1>{t('documents')}</h1></div>
      {facets.error ? <ErrorBox error={facets.error} onRetry={facets.reload} /> : null}
      {facets.data ? <ViewTiles views={views} onChanged={() => changed('views')} onCopy={v => void copyTemplate(v)} onNew={() => setSheet(isPhone())} /> : !facets.error && <p className="muted loading" role="status">{t('loading')}</p>}
    </section>
  )
  return (
    <section className="docs-layout">
      <aside className="facets" aria-label={t('filters')}>{filters}</aside>
      <div className="col" style={{ gap: 12, minWidth: 0 }}>
        <div className="page-head" style={{ marginBottom: 0 }}>
          <h1>{view ? viewName(view) : q ? t('quoted', q) : t('documents')}</h1>
          <span className="muted small" aria-live="polite">{res ? t('count', res.total) : ''}</span>
        </div>
        {editId && (
          <div className="hint-row card view-edit" role="region" aria-label={t('editingView', editing ? viewName(editing) : '…')}>
            <div className="col grow" style={{ gap: 2, minWidth: 0 }}>
              <b className="ellipsis">✎ {t('editingView', editing ? viewName(editing) : '…')}</b>
              <span className="small muted">{t('editingViewHint')}</span>
            </div>
            <div className="row view-edit-actions" style={{ gap: 6 }}>
              {(!editing || !editing.builtin) && <button className="btn sm primary" onClick={() => void updateEditing()}>{t('updateView')}</button>}
              <button className="btn sm" onClick={() => void saveView(t('saveAsNewView'), t('viewCopyName', editing ? viewName(editing) : t('views')))}>{t('saveAsNewView')}</button>
              <button className="btn sm ghost" onClick={() => setParams({ view: editId })}>{t('cancel')}</button>
            </div>
          </div>
        )}
        {newMode && (
          <div className="hint-row card view-edit" role="note">
            <span className="grow">{t('newViewHint')}</span>
            <button className="btn sm ghost" onClick={() => nav('/documents')}>{t('cancel')}</button>
          </div>
        )}
        {q && !view && (isQuestion(q) || askAnyway) && <AnswerCard q={q} asked={askAnyway} />}
        <div className="docs-bar">
          <div className="row btn-row">
          <Link className="btn sm ghost" to="/documents">← {t('views')}</Link>
          <button className="btn sm filter-btn" aria-haspopup="dialog" onClick={() => setSheet(true)}>⚲ {t('filters')}{active.length ? ` (${active.length})` : ''}</button>
          </div>
          {active.length > 0 && <div className="row docs-chips">
          {active.map(([label, off]) => <button key={label} className="chip" onClick={off} aria-label={t('removeFilter', label)}>{label} <span aria-hidden="true">×</span></button>)}
          </div>}
          <div className="grow" />
          {q && <div className="row docs-search">
          {!view && !isQuestion(q) && !askAnyway && <button className="btn sm ghost" onClick={() => setAskAnyway(true)}>✦ {t('askAi')}</button>}
          {q && mode !== 'meaning' && <label className="row small" style={{ gap: 4 }} title={t('srSimilarHint')}>
            <input type="checkbox" checked={params.get('literal') !== '1'} onChange={e => update(p => { if (e.target.checked) p.delete('literal'); else p.set('literal', '1') })} />{t('srSimilar')}</label>}
          {q && mode !== 'meaning' && askReady && params.get('literal') !== '1' && <label className="row small" style={{ gap: 4 }} title={t('srAiTermsHint')}>
            <input type="checkbox" checked={params.get('aiterms') === '1'} onChange={e => update(p => { if (e.target.checked) p.set('aiterms', '1'); else p.delete('aiterms') })} />✦ {t('srAiTerms')}</label>}
          {q && <select className="field" value={mode} onChange={e => update(p => p.set('mode', e.target.value))} aria-label={t('searchMode')}>
            <option value="hybrid">{t('modeHybrid')}</option><option value="words">{t('modeWords')}</option><option value="meaning">{t('modeMeaning')}</option>
          </select>}
          </div>}
          <div className="row btn-row">
          {!view && !editId && (q || active.length > 0) && <button className={`btn sm ${newMode ? 'primary' : ''}`} onClick={() => void saveView()}>{t('saveView')}</button>}
          {view && !view.builtin && <button className="btn sm" onClick={() => editView(view)}>{t('changeFilters')}</button>}
          {view?.builtin && <button className="btn sm" onClick={() => void copyTemplate(view)}>{t('copyAsTemplate')}</button>}
          <button className="btn sm" disabled={exporting} onClick={doExport}>{exporting ? t('processing') : t('export')}</button>
          </div>
        </div>
        <TargetSpacePicker />
        {error ? <ErrorBox error={error} onRetry={() => load().catch(setError)} /> : null}
        {!res && !error && <p className="muted loading" role="status">{t('loading')}</p>}
        {res && res.items.length === 0 && <p className="muted">{t('empty')}</p>}
        <div className={`grid ${picked ? 'selecting' : ''}`}>{res?.items.map(d => <DocTile key={d.id} d={d} q={view ? String(view.query.q ?? '') : q} selected={isSelected(sel, d.id)} onSelect={trash ? undefined : range => setSel(x => toggle(x, order, d.id, range))} />)}</div>
        {res && res.items.length < res.total && (
          <div className="row" style={{ justifyContent: 'center' }}>
            <span className="small muted">{t('shownOf', res.items.length, res.total)}</span>
            <button className="btn" disabled={more} onClick={async () => { setMore(true); try { await load(res.items.length) } catch (e) { toastError(e) } finally { setMore(false) } }}>{more ? t('loading') : t('loadMore')}</button>
          </div>
        )}
        {picked > 0 && res && (
          <BatchBar count={picked} total={res.total} allSelected={sel.all} offerAll={offerMatches(sel, order, res.total)} onShown={() => setSel(selectShown(order))}
            onAll={() => setSel(selectMatches(sel))} onClear={() => setSel(NONE)} onAction={setBatch}
            onMerge={!sel.all && !trash && sel.ids.length >= 2 && sel.ids.length <= 50 ? () => setMerging(true) : undefined}
            onMail={!trash && (sel.all ? res.total <= order.length : true) && picked <= MAIL_MAX ? () => setMail(sel.all ? [...order] : [...sel.ids]) : null}
            onWithMail={!sel.all && !trash && sel.ids.length <= 50 ? () => void withMail() : undefined}
            onAsk={!askReady || trash ? undefined : !sel.all && sel.ids.length <= ASK_MAX ? () => setAsking([...sel.ids]) : null}
            onTodo={!todoConn || trash ? undefined : (sel.all ? res.total <= order.length : true) && picked <= TODO_MAX ? () => setTodo(sel.all ? [...order] : [...sel.ids]) : null} />
        )}
      </div>
      {mail && <SendMailDialog ids={mail} onClose={() => setMail(null)} />}
      {asking && <AskPanel ids={asking} title={asking.map(id => res?.items.find(x => x.id === id)?.title ?? '').filter(Boolean).join(' · ')} onClose={() => setAsking(null)} />}
      {todo && todoConn && <TodoCreateDialog ids={todo} kind="task" conn={todoConn} onClose={() => setTodo(null)} onDone={() => setSel(NONE)} />}
      {batch && <BatchDialog kind={batch} count={picked} target={batchTarget(sel, query())} onClose={() => setBatch(null)} onDone={() => setSel(NONE)} />}
      {merging && res && <MergeDialog docs={sel.ids.map(id => res.items.find(x => x.id === id)).filter((x): x is DocSummary => !!x)} onClose={() => setMerging(false)}
        onDone={d => {
          setMerging(false); setSel(NONE); nav(`/documents/${d.id}`)
          // Undo: the state before the merge – the sources back (from the trash, onto the stack), the new document to the trash
          toast(t(d.absorbed?.length ? 'mgDoneTake' : d.trashed.length ? 'mgDoneTrash' : 'mgDone', d.title), async () => {
            try { await api.merge({ undo: d.id }); changed('docs', 'counts'); toast(t('mgUndone')); nav('/documents') } catch (e) { toastError(e) }
          })
        }} />}
      {sheet && (
        <Dialog label={t('filters')} onClose={() => setSheet(false)} className="sheet-dlg">
          <div className="sheet filters-sheet">
            <div className="row"><b className="grow">{t('filters')}</b><button className="btn sm primary" data-autofocus onClick={() => setSheet(false)}>{t('showHits', res?.total ?? 0)}</button></div>
            {(editId || newMode) && <p className="small muted" style={{ margin: 0 }}>{editId ? t('editingView', editing ? viewName(editing) : '…') : t('newViewHint')}</p>}
            {filters}
          </div>
        </Dialog>
      )}
    </section>
  )
}
