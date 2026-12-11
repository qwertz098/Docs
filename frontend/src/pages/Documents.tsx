// Documents: search (words, meaning or both) and any number of tags as filters; a document appears under every tag.
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, thumbUrl, type DocSummary, type Tag, type View } from '../api'
import { changed } from '../App'
import { t } from '../i18n'
import { fmtAmount, fmtDate, toast } from '../ui'
import { tagLabel } from './Tags'

export function DocTile({ d }: { d: DocSummary }) {
  return (
    <Link to={`/documents/${d.id}`} className="tile">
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

export function DocumentsPage() {
  const [params, setParams] = useSearchParams()
  const [res, setRes] = useState<{ total: number; items: DocSummary[] } | null>(null)
  const [tags, setTags] = useState<Tag[]>([])
  const [view, setView] = useState<View | null>(null)
  const corr = params.get('correspondent') ?? '', q = params.get('q') ?? '', mode = params.get('mode') ?? 'hybrid', status = params.get('status') ?? '', trash = params.get('trash') === '1'
  const chosen = params.getAll('tag'), viewId = params.get('view'), place = params.get('place') ?? ''
  const update = (fn: (p: URLSearchParams) => void) => { const p = new URLSearchParams(params); fn(p); setParams(p) }
  useEffect(() => { api.tags().then(r => setTags(r.items)) }, [])
  const query = (): Record<string, unknown> => view ? { ...view.query } : { q, mode, status, trash, tags: chosen }
  useEffect(() => {
    const load = async () => {
      let v: View | null = null
      if (viewId) v = (await api.views()).items.find(x => x.id === viewId) ?? null
      setView(v)
      const qy: Record<string, unknown> = v ? { ...v.query } : { q, mode, status, trash, correspondent: corr, place }
      const url = new URLSearchParams()
      for (const [k, val] of Object.entries(qy)) if (val !== undefined && val !== '' && val !== false && !Array.isArray(val)) url.set(k, String(val))
      for (const tg of (v ? (v.query.tags as string[] | undefined) ?? [] : chosen)) url.append('tags', tg)
      if (v?.query.tag) url.set('tag', String(v.query.tag))
      url.set('limit', '200')
      const r = await fetch(`/api/v1/documents?${url}`)
      setRes(await r.json())
    }
    load()
    window.addEventListener('docs:changed', load)
    return () => window.removeEventListener('docs:changed', load)
  }, [q, mode, status, trash, corr, place, chosen.join('|'), viewId]) // eslint-disable-line react-hooks/exhaustive-deps
  const saveView = async () => {
    const name = prompt(t('name'), [q, ...chosen].filter(Boolean).join(' + ') || t('views'))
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
  return (
    <section>
      <div className="page-head">
        <h1>{view ? view.name : trash ? t('trash') : corr || t('documents')}</h1>
        <span className="muted small">{res ? t('count', res.total) : ''}</span>
      </div>
      {!view && (
        <>
          <div className="filters">
            <input type="search" placeholder={t('search')} defaultValue={q} onKeyDown={e => { if (e.key === 'Enter') update(p => { const v = (e.target as HTMLInputElement).value; if (v) p.set('q', v); else p.delete('q') }) }} aria-label={t('search')} />
            <select value={mode} onChange={e => update(p => p.set('mode', e.target.value))} aria-label={t('searchMode')}>
              <option value="hybrid">{t('modeHybrid')}</option><option value="words">{t('modeWords')}</option><option value="meaning">{t('modeMeaning')}</option>
            </select>
            <select value={status} onChange={e => update(p => { if (e.target.value) p.set('status', e.target.value); else p.delete('status') })} aria-label="status">
              <option value="">{t('all')}</option><option value="inbox">{t('inbox')}</option><option value="filed">{t('filed')}</option>
            </select>
            <label className="check"><input type="checkbox" checked={trash} onChange={e => update(p => { if (e.target.checked) p.set('trash', '1'); else p.delete('trash') })} />{t('trash')}</label>
            <div className="grow" />
            {(q || chosen.length > 0) && <button className="btn" onClick={saveView}>{t('saveView')}</button>}
            <a className="btn" href={exportUrl()}>{t('export')}</a>
          </div>
          <div className="filters">
            {tags.map(x => {
              const on = chosen.includes(x.name)
              return (
                <button key={x.id} className={`chip ${on ? '' : 'ghost'}`} style={{ ['--c' as string]: x.color, borderStyle: on ? 'solid' : undefined, borderColor: on ? x.color : undefined }}
                  onClick={() => update(p => { const list = p.getAll('tag').filter(n => n !== x.name); if (!on) list.push(x.name); p.delete('tag'); list.forEach(n => p.append('tag', n)) })}>
                  <i className="dot" />{tagLabel(x)}<span className="small muted">{x.count ?? ''}</span>
                </button>
              )
            })}
          </div>
        </>
      )}
      {view && <div className="filters"><a className="btn" href={exportUrl()}>{t('export')}</a><Link className="btn ghost" to="/documents">← {t('documents')}</Link></div>}
      {res && res.items.length === 0 && <p className="muted">{t('empty')}</p>}
      <div className="grid">{res?.items.map(d => <DocTile key={d.id} d={d} />)}</div>
    </section>
  )
}
