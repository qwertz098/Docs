// Settings › Filing: tags, correspondents and document types in one place (rename, matching, merge, delete).
import { useEffect, useState } from 'react'
import { api, type Named, type Tag } from '../api'
import { t, type Key } from '../i18n'
import { toast } from '../ui'
import { MATCHING, MergeDelete, TagRow } from './Tags'

type Tab = 'tags' | 'correspondents' | 'doc-types'

function NamedRow({ kind, item, all, onSaved }: { kind: Tab; item: Named; all: Named[]; onSaved: () => void }) {
  const [x, setX] = useState(item)
  const dirty = JSON.stringify(x) !== JSON.stringify(item)
  return (
    <div className="row" style={{ borderBottom: '1px solid var(--line)', padding: '6px 0' }}>
      <input className="field" style={{ width: 220 }} value={x.name} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} />
      {kind === 'doc-types' && <span className="mono small muted" style={{ width: 110 }} title={t('code')}>{x.code}</span>}
      <select className="field" style={{ width: 170 }} value={x.matching} onChange={e => setX({ ...x, matching: e.target.value })} aria-label={t('matching')}>
        {MATCHING.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
      </select>
      <input className="field grow" style={{ minWidth: 140 }} value={x.match ?? ''} placeholder={x.matching === 'regex' ? '^HDI.*' : 'hdi versicherung'}
        onChange={e => setX({ ...x, match: e.target.value })} aria-label={t('matching')} disabled={x.matching === 'auto' || x.matching === 'none'} />
      <button className="btn" disabled={!dirty} onClick={async () => {
        try { await api.updateNamed(kind, x.id, { name: x.name, matching: x.matching, match: x.match ?? '' }); toast(t('saved')); onSaved() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
      }}>{t('save')}</button>
      <MergeDelete kind={kind} item={item} label={item.name} others={all.filter(o => o.id !== item.id)} onDone={onSaved} />
    </div>
  )
}

export function FilingPage() {
  const [tab, setTab] = useState<Tab>('tags')
  const [tags, setTags] = useState<Tag[]>([])
  const [corrs, setCorrs] = useState<Named[]>([])
  const [types, setTypes] = useState<Named[]>([])
  const [nu, setNu] = useState({ name: '', group: '' })
  const load = async () => {
    const [a, b, c] = await Promise.all([api.tags(), api.correspondents(), api.docTypes()])
    setTags(a.items); setCorrs(b.items); setTypes(c.items)
  }
  useEffect(() => { load().catch(e => toast(String(e))) }, [])
  const add = async () => {
    if (!nu.name.trim()) return
    try {
      if (tab === 'tags') await api.createTag({ name: nu.name.trim(), group: nu.group || null })
      else await api.createNamed(tab, { name: nu.name.trim() })
      setNu({ name: '', group: '' }); load()
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
  }
  const tabs: [Tab, Key, number][] = [['tags', 'tags', tags.length], ['correspondents', 'correspondents', corrs.length], ['doc-types', 'docTypes', types.length]]
  const list = tab === 'correspondents' ? corrs : types
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('filingHint')}</p>
      <div className="row" role="tablist">
        {tabs.map(([k, label, n]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={`btn ${tab === k ? 'primary' : 'ghost'}`} onClick={() => setTab(k)}>{t(label)} <span className="small">{n}</span></button>
        ))}
      </div>
      <form className="row" onSubmit={e => { e.preventDefault(); add() }}>
        <input className="field" style={{ width: 260 }} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })}
          placeholder={tab === 'tags' ? t('addTag') : tab === 'correspondents' ? t('newCorrespondent') : t('newDocType')} aria-label={t('name')} />
        {tab === 'tags' && <input className="field" style={{ width: 160 }} value={nu.group} placeholder={t('group')} onChange={e => setNu({ ...nu, group: e.target.value })} aria-label={t('group')} />}
        <button className="btn">{t('create')}</button>
      </form>
      <div className="card col" style={{ gap: 0, overflowX: 'auto' }}>
        {tab === 'tags'
          ? tags.map(x => <TagRow key={x.id + x.name + x.group + x.matching + x.match + x.color + x.count} tag={x} all={tags} onSaved={load} />)
          : list.map(x => <NamedRow key={x.id + x.name + x.matching + x.match + x.count} kind={tab} item={x} all={list} onSaved={load} />)}
        {(tab === 'tags' ? tags : list).length === 0 && <p className="muted">{t('empty')}</p>}
      </div>
    </div>
  )
}
