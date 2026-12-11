// Order comes only from tags: a tag overview by group (a document shows up under every tag it carries),
// saved views (search plus tags), and the tag pool with groups and matching rules.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Tag, type View } from '../api'
import { changed } from '../App'
import { t, type Key } from '../i18n'
import { toast } from '../ui'

export const MATCHING: [string, Key][] = [['auto', 'mAuto'], ['any', 'mAny'], ['all', 'mAll'], ['exact', 'mExact'], ['regex', 'mRegex'], ['none', 'mNone']]

export const tagLabel = (x: Tag) => (x.kind === 'status' ? t(`st_${x.name}` as Key) : x.name)

export function groupTags(tags: Tag[]): [string, Tag[]][] {
  const g = new Map<string, Tag[]>()
  for (const x of tags) {
    const k = x.kind === 'status' ? t('statusGroup') : x.group || t('labels')
    g.set(k, [...(g.get(k) ?? []), x])
  }
  return [...g.entries()]
}

export function TagRow({ tag, onSaved, all }: { tag: Tag; onSaved: () => void; all?: Tag[] }) {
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
      {all && tag.kind !== 'status' && <MergeDelete kind="tags" item={tag} label={tag.name} others={all.filter(o => o.id !== tag.id && o.kind !== 'status')} onDone={onSaved} />}
    </div>
  )
}

/** Merge into another entry or delete; documents stay. Used for tags, correspondents and document types. */
export function MergeDelete({ kind, item, label, others, onDone }: { kind: string; item: { id: string; count?: number | null }; label: string; others: { id: string; name: string }[]; onDone: () => void }) {
  const run = async (fn: () => Promise<unknown>) => { try { await fn(); toast(t('saved')); onDone(); changed() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  return (
    <>
      <span className="muted small" style={{ width: 70, textAlign: 'right' }}>{t('count', item.count ?? 0)}</span>
      <select className="field" style={{ width: 170 }} value="" aria-label={t('mergeInto')} onChange={e => {
        const into = others.find(o => o.id === e.target.value)
        if (into && confirm(t('confirmMerge', label, into.name))) run(() => api.mergeNamed(kind, item.id, into.id))
      }}>
        <option value="">{t('mergeInto')}</option>
        {others.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
      <button className="btn ghost danger" aria-label={t('remove')} onClick={() => { if (confirm(t('confirmDelete', label))) run(() => api.deleteNamed(kind, item.id)) }}>×</button>
    </>
  )
}

export function TagsPage() {
  const [tags, setTags] = useState<Tag[]>([])
  const [views, setViews] = useState<View[]>([])
  const [corrs, setCorrs] = useState<{ id: string; name: string }[]>([])
  const load = async () => { setTags((await api.tags()).items); setViews((await api.views()).items); setCorrs((await api.correspondents()).items) }
  useEffect(() => { load() }, [])
  return (
    <section className="col" style={{ gap: 22 }}>
      <div className="page-head">
        <h1>{t('manageTags')}</h1>
        <Link className="btn" to="/settings/filing">{t('editInSettings')}</Link>
      </div>
      {groupTags(tags).map(([g, list]) => (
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
      {corrs.length > 0 && (
        <div className="col" style={{ gap: 8 }}>
          <div className="small muted">{t('correspondent')}</div>
          <div className="row">
            {corrs.map(c => <Link key={c.id} to={`/documents?correspondent=${encodeURIComponent(c.name)}`} className="chip" style={{ textDecoration: 'none', color: 'inherit', height: 36, padding: '0 14px' }}>{c.name}</Link>)}
          </div>
        </div>
      )}
      {(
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
    </section>
  )
}
