// Order comes only from tags: a tag overview by group (a document shows up under every tag it carries),
// saved views (search plus tags), and the tag pool with groups and matching rules.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Tag, type View } from '../api'
import { changed } from '../App'
import { t, type Key } from '../i18n'
import { toast } from '../ui'

const MATCHING: [string, Key][] = [['auto', 'mAuto'], ['any', 'mAny'], ['all', 'mAll'], ['exact', 'mExact'], ['regex', 'mRegex'], ['none', 'mNone']]

export const tagLabel = (x: Tag) => (x.kind === 'status' ? t(`st_${x.name}` as Key) : x.name)

export function groupTags(tags: Tag[]): [string, Tag[]][] {
  const g = new Map<string, Tag[]>()
  for (const x of tags) {
    const k = x.kind === 'status' ? t('statusGroup') : x.group || t('labels')
    g.set(k, [...(g.get(k) ?? []), x])
  }
  return [...g.entries()]
}

function TagRow({ tag, onSaved }: { tag: Tag; onSaved: () => void }) {
  const [x, setX] = useState(tag)
  const dirty = JSON.stringify(x) !== JSON.stringify(tag)
  return (
    <div className="row" style={{ borderBottom: '1px solid var(--line)', padding: '6px 0' }}>
      <input type="color" value={x.color} onChange={e => setX({ ...x, color: e.target.value })} aria-label="colour" style={{ width: 32, height: 30, border: 0, background: 'none' }} />
      <input className="field" style={{ width: 160 }} value={x.name} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} disabled={x.kind === 'status'} />
      <input className="field" style={{ width: 130 }} value={x.group ?? ''} placeholder={t('group')} onChange={e => setX({ ...x, group: e.target.value })} aria-label={t('group')} />
      <select className="field" style={{ width: 170 }} value={x.matching ?? 'auto'} onChange={e => setX({ ...x, matching: e.target.value })} aria-label={t('matching')}>
        {MATCHING.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
      </select>
      <input className="field grow" style={{ minWidth: 140 }} value={x.match ?? ''} placeholder={x.matching === 'regex' ? '^HDI.*' : 'kfz fahrzeug'} onChange={e => setX({ ...x, match: e.target.value })} aria-label={t('matching')} disabled={x.matching === 'auto' || x.matching === 'none'} />
      <button className="btn" disabled={!dirty} onClick={async () => { await api.updateTag(x.id, { name: x.name, color: x.color, group: x.group ?? '', matching: x.matching, match: x.match ?? '' }); toast(t('saved')); onSaved() }}>{t('save')}</button>
    </div>
  )
}

export function TagsPage() {
  const [tags, setTags] = useState<Tag[]>([])
  const [views, setViews] = useState<View[]>([])
  const [corrs, setCorrs] = useState<{ id: string; name: string }[]>([])
  const [edit, setEdit] = useState(false)
  const [newTag, setNewTag] = useState({ name: '', group: '' })
  const load = async () => { setTags((await api.tags()).items); setViews((await api.views()).items); setCorrs((await api.correspondents()).items) }
  useEffect(() => { load() }, [])
  return (
    <section className="col" style={{ gap: 22 }}>
      <div className="page-head">
        <h1>{t('manageTags')}</h1>
        <button className="btn" onClick={() => setEdit(!edit)}>{edit ? t('back') : t('editTags')}</button>
      </div>
      {!edit && groupTags(tags).map(([g, list]) => (
        <div key={g} className="col" style={{ gap: 8 }}>
          <div className="small muted">{g}</div>
          <div className="row">
            {list.map(x => (
              <Link key={x.id} to={`/documents?tag=${encodeURIComponent(x.name)}`} className="chip" style={{ ['--c' as string]: x.color, textDecoration: 'none', color: 'inherit', height: 36, padding: '0 14px' }}>
                <i className="dot" />{tagLabel(x)}<span className="muted small">{x.count ?? 0}</span>
              </Link>
            ))}
          </div>
        </div>
      ))}
      {!edit && corrs.length > 0 && (
        <div className="col" style={{ gap: 8 }}>
          <div className="small muted">{t('correspondent')}</div>
          <div className="row">
            {corrs.map(c => <Link key={c.id} to={`/documents?correspondent=${encodeURIComponent(c.name)}`} className="chip" style={{ textDecoration: 'none', color: 'inherit', height: 36, padding: '0 14px' }}>{c.name}</Link>)}
          </div>
        </div>
      )}
      {!edit && (
        <div className="col">
          <h2>{t('views')}</h2>
          <p className="small muted" style={{ margin: 0 }}>{t('viewsHint')}</p>
          <div className="grid">
            {views.map(v => (
              <div key={v.id} className="tile" style={{ padding: 14, gap: 6 }}>
                <Link to={`/documents?view=${v.id}`} className="t" style={{ color: 'inherit' }}>{v.name}</Link>
                <div className="small muted">{t('count', v.count)}</div>
                <div className="row">
                  <a className="btn" href={`/api/v1/views/${v.id}/export`}>{t('export')}</a>
                  <button className="btn ghost" onClick={async () => { await api.deleteView(v.id); load(); changed() }} aria-label={t('remove')}>×</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      {edit && (
        <div className="card col">
          <p className="small muted" style={{ margin: 0 }}>{t('tagsHint')}</p>
          {tags.map(x => <TagRow key={x.id + x.name + x.group + x.matching + x.match + x.color} tag={x} onSaved={load} />)}
          <form className="row" onSubmit={async e => { e.preventDefault(); if (!newTag.name.trim()) return; await api.createTag({ name: newTag.name.trim(), group: newTag.group || null }); setNewTag({ name: '', group: '' }); load() }}>
            <input className="field" style={{ width: 200 }} value={newTag.name} placeholder={t('addTag')} onChange={e => setNewTag({ ...newTag, name: e.target.value })} aria-label={t('addTag')} />
            <input className="field" style={{ width: 160 }} value={newTag.group} placeholder={t('group')} onChange={e => setNewTag({ ...newTag, group: e.target.value })} aria-label={t('group')} />
            <button className="btn">{t('create')}</button>
          </form>
        </div>
      )}
    </section>
  )
}
