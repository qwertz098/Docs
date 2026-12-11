// Settings › Filing: tags, correspondents and document types in one place (rename, matching, merge, delete).
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Named, type Tag } from '../api'
import { t, type Key } from '../i18n'
import { toast, useHidden } from '../ui'
import { MATCHING, MergeDelete, TagRow } from './Tags'

type Tab = 'tags' | 'correspondents' | 'doc-types' | 'paper'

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

type Rule = { box: string; conditions: { field: string; op: string; value?: unknown }[] }
type Paper = { prefix: string; digits: number; per_folder: number; location: string; layout: string; keep_years: number; next_asn: number; layouts: Record<string, string>; papers: number
  mode: string; box_year: string; box_type: string; rules: Rule[]; fallback: string }
type BoxRow = { place: string; papers: number; first_asn: number; last_asn: number }
const RULE_FIELDS: [string, Key][] = [['tag', 'tags'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['space_id', 'spaces'], ['text', 'f_text']]

function PaperSettings() {
  const [p, setP] = useState<Paper | null>(null)
  const [print, setPrint] = useState({ start: 0, count: 27, skip: 0 })
  const [boxes, setBoxes] = useState<BoxRow[]>([])
  const load = async () => {
    const r = await fetch('/api/v1/paper'); const j = await r.json(); setP(j); setPrint(x => ({ ...x, start: j.next_asn }))
    setBoxes((await (await fetch('/api/v1/paper/boxes')).json()).items ?? [])
  }
  useEffect(() => { load() }, [])
  if (!p) return null
  const save = async () => {
    const r = await fetch('/api/v1/paper', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prefix: p.prefix, digits: p.digits, per_folder: p.per_folder, location: p.location, layout: p.layout, keep_years: p.keep_years,
      mode: p.mode, box_year: p.box_year, box_type: p.box_type, rules: p.rules.filter(r => r.box.trim()), fallback: p.fallback }) })
    toast(r.ok ? t('saved') : `${t('error')}: ${(await r.json()).detail}`); load()
  }
  const num = (k: keyof Paper, label: string, w = 90) => <label className="f">{label}<input className="field" type="number" style={{ width: w }} value={Number(p[k])} onChange={e => setP({ ...p, [k]: Number(e.target.value) })} /></label>
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('paperHint')}</p>
      <div className="small">{t('paperNext', p.next_asn, p.papers)}</div>
      <div className="card row" style={{ alignItems: 'flex-end' }}>
        <label className="f">{t('paperPrefix')}<input className="field" style={{ width: 90 }} value={p.prefix} onChange={e => setP({ ...p, prefix: e.target.value })} /></label>
        {num('digits', t('paperDigits'), 70)}
        {num('per_folder', t('paperPerFolder'))}
        <label className="f grow">{t('paperPattern')}<input className="field" value={p.location} onChange={e => setP({ ...p, location: e.target.value })} /></label>
        {num('keep_years', t('paperKeepYears'), 70)}
        <button className="btn primary" onClick={save}>{t('save')}</button>
      </div>
      <div className="card col" style={{ gap: 10 }}>
        <div className="row">
          <b className="grow">{t('boxMode')}</b>
          {(['single', 'year', 'type', 'rules'] as const).map(m => <button key={m} className={`btn sm ${p.mode === m ? 'primary' : 'ghost'}`} onClick={() => setP({ ...p, mode: m })}>{t(`box_${m}` as Key)}</button>)}
        </div>
        <div className="small muted">{t(`box_${p.mode}_hint` as Key)}</div>
        {p.mode === 'year' && <label className="f">{t('boxName')}<input className="field" value={p.box_year} onChange={e => setP({ ...p, box_year: e.target.value })} /></label>}
        {p.mode === 'type' && <label className="f">{t('boxName')}<input className="field" value={p.box_type} onChange={e => setP({ ...p, box_type: e.target.value })} /></label>}
        {p.mode === 'rules' && <>
          {p.rules.map((r, i) => {
            const c = r.conditions[0] ?? { field: 'tag', op: 'has', value: '' }
            const setRule = (x: Partial<Rule>, cc?: Partial<typeof c>) => setP({ ...p, rules: p.rules.map((y, j) => j === i ? { ...y, ...x, conditions: [{ ...c, ...cc }] } : y) })
            return (
              <div key={i} className="row">
                <span className="small muted" style={{ width: 40 }}>{t('when')}</span>
                <select className="field" style={{ width: 160 }} value={c.field} onChange={e => setRule({}, { field: e.target.value, op: e.target.value === 'tag' ? 'has' : e.target.value === 'text' ? 'contains' : 'is' })}>
                  {RULE_FIELDS.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
                </select>
                <span className="small">{t(`op_${c.op}` as Key)}</span>
                <input className="field" style={{ width: 180 }} value={String(c.value ?? '')} onChange={e => setRule({}, { value: e.target.value })} aria-label={t('value')} />
                <span className="small">→</span>
                <input className="field grow" style={{ minWidth: 160 }} value={r.box} placeholder="Karton Auto" onChange={e => setRule({ box: e.target.value })} aria-label={t('boxName')} />
                <button className="btn sm ghost" aria-label={t('remove')} onClick={() => setP({ ...p, rules: p.rules.filter((_, j) => j !== i) })}>×</button>
              </div>
            )
          })}
          <div className="row">
            <button className="btn sm ghost" onClick={() => setP({ ...p, rules: [...p.rules, { box: '', conditions: [{ field: 'tag', op: 'has', value: '' }] }] })}>+ {t('boxRule')}</button>
            <label className="f grow">{t('boxFallback')}<input className="field" value={p.fallback} onChange={e => setP({ ...p, fallback: e.target.value })} /></label>
          </div>
        </>}
        <div className="row"><button className="btn primary" onClick={save}>{t('save')}</button></div>
      </div>
      {boxes.length > 0 && (
        <div className="acc-grid">
          {boxes.map(b => (
            <Link key={b.place} className="card acc" to={`/documents?place=${encodeURIComponent(b.place)}`} style={{ minHeight: 0, textDecoration: 'none' }}>
              <b>📦 {b.place}</b>
              <span className="small muted">{t('count', b.papers)} · {p.prefix} {String(b.first_asn).padStart(p.digits, '0')}–{String(b.last_asn).padStart(p.digits, '0')}</span>
            </Link>
          ))}
        </div>
      )}
      <div className="card row" style={{ alignItems: 'flex-end' }}>
        <label className="f grow">{t('paperSheet')}<select className="field" value={p.layout} onChange={e => setP({ ...p, layout: e.target.value })}>{Object.entries(p.layouts).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label className="f">{t('paperFrom')}<input className="field" type="number" style={{ width: 100 }} value={print.start} onChange={e => setPrint({ ...print, start: Number(e.target.value) })} /></label>
        <label className="f">{t('paperCount')}<input className="field" type="number" style={{ width: 90 }} value={print.count} onChange={e => setPrint({ ...print, count: Number(e.target.value) })} /></label>
        <label className="f">{t('paperSkip')}<input className="field" type="number" style={{ width: 90 }} value={print.skip} onChange={e => setPrint({ ...print, skip: Number(e.target.value) })} /></label>
        <a className="btn primary" target="_blank" rel="noreferrer" href={`/api/v1/paper/labels.pdf?start=${print.start}&count=${print.count}&skip=${print.skip}&layout=${p.layout}`}>🏷 {t('paperPrint')}</a>
      </div>
    </div>
  )
}

export function FilingPage() {
  const hidden = useHidden()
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
  const tabs: [Tab, Key, number][] = [['tags', 'tags', tags.length], ['correspondents', 'correspondents', corrs.length], ['doc-types', 'docTypes', types.length], ['paper', 'paper', 0]]
  const list = tab === 'correspondents' ? corrs : types
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('filingHint')}</p>
      <div className="row" role="tablist">
        {tabs.map(([k, label, n]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={`btn ${tab === k ? 'primary' : 'ghost'}`} onClick={() => setTab(k)}>{t(label)} {k !== 'paper' && <span className="small">{n}</span>}</button>
        ))}
      </div>
      {tab === 'paper' ? <PaperSettings /> : <>
      <form className="row" onSubmit={e => { e.preventDefault(); add() }}>
        <input className="field" style={{ width: 260 }} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })}
          placeholder={tab === 'tags' ? t('addTag') : tab === 'correspondents' ? t('newCorrespondent') : t('newDocType')} aria-label={t('name')} />
        {tab === 'tags' && <input className="field" style={{ width: 160 }} value={nu.group} placeholder={t('group')} onChange={e => setNu({ ...nu, group: e.target.value })} aria-label={t('group')} />}
        <button className="btn">{t('create')}</button>
      </form>
      <div className="card col" style={{ gap: 0, overflowX: 'auto' }}>
        {tab === 'tags'
          ? tags.filter(x => !hidden.has(x.id)).map(x => <TagRow key={x.id + x.name + x.group + x.matching + x.match + x.color + x.count} tag={x} all={tags} onSaved={load} />)
          : list.filter(x => !hidden.has(x.id)).map(x => <NamedRow key={x.id + x.name + x.matching + x.match + x.count} kind={tab} item={x} all={list} onSaved={load} />)}
        {(tab === 'tags' ? tags : list).length === 0 && <p className="muted">{t('empty')}</p>}
      </div>
      </>}
    </div>
  )
}
