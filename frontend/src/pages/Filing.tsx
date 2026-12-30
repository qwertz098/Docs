// Settings › Filing: tags, correspondents and document types in one place (rename, matching, merge, delete), and the
// paper originals (ASN, boxes, labels). With more than one person only administrators change these shared lists;
// everyone else sees them read-only.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, separatorUrl, type AsnRange, type Named, type Tag } from '../api'
import { Load } from '../components/Load'
import { AsnRanges, FieldSettings } from '../components/FieldSettings'
import { AiHintsSettings } from '../components/AiHints'
import { changed } from '../lib/events'
import { http } from '../lib/http'
import { tagLabel } from '../lib/docs'
import { loadCollapsed, openRows, parentChoices, saveCollapsed, tagPath, tagTree } from '../lib/tagtree'
import { FoldButton } from '../components/FoldButton'
import { useBusy, useLoad } from '../lib/hooks'
import { canEditShared, useMe } from '../lib/session'
import { afterUndo, useHidden } from '../lib/toast'
import { getLang, languageName, t, type Key } from '../i18n'
import { useUnsaved } from '../lib/unsaved'

type Tab = 'tags' | 'correspondents' | 'doc-types' | 'fields' | 'ai-hints' | 'paper'
const MATCHING: [string, Key][] = [['auto', 'mAuto'], ['any', 'mAny'], ['all', 'mAll'], ['exact', 'mExact'], ['regex', 'mRegex'], ['none', 'mNone']]

/** Merge into another entry or delete; documents stay. Used for tags, correspondents and document types. */
function MergeDelete({ kind, item, label, others, onDone }: { kind: string; item: { id: string; count?: number | null }; label: string; others: { id: string; name: string }[]; onDone: () => void }) {
  const later = (text: string, fn: () => Promise<unknown>) => afterUndo(text, item.id, async () => { await fn(); onDone(); changed('tags', 'docs') })
  return (
    <>
      <select className="field" style={{ width: 170 }} value="" aria-label={`${t('mergeInto')} (${label})`} onChange={e => {
        const into = others.find(o => o.id === e.target.value)
        if (into) later(t('mergedToast', label, into.name), () => api.mergeNamed(kind, item.id, into.id))
      }}>
        <option value="">{t('mergeInto')}</option>
        {others.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
      <button className="btn icon ghost danger" aria-label={`${t('remove')}: ${label}`} title={t('remove')} onClick={() => later(t('removedToast', label), () => api.deleteNamed(kind, item.id))}>×</button>
    </>
  )
}

/** The tag a tag sits under: "–" is the top level. Only labels that are not the tag itself, not below it and leave
 *  at most five levels (lib/tagtree). */
function ParentSelect({ tag, all, value, onChange, disabled, label }: { tag: Tag | null; all: Tag[]; value: string; onChange: (id: string) => void; disabled?: boolean; label: string }) {
  const choices = parentChoices(tag, all)
  return (
    <select className="field parent-select" style={{ width: 170 }} value={value} disabled={disabled || (tag?.kind === 'status')} onChange={e => onChange(e.target.value)} aria-label={label} title={t('tagParent')}>
      <option value="">{t('tagParentNone')}</option>
      {choices.map(o => <option key={o.id} value={o.id}>{tagPath(o, all)}</option>)}
      {value && !choices.some(o => o.id === value) && <option value={value}>{all.find(o => o.id === value)?.name ?? value}</option>}
    </select>
  )
}

function TagRow({ tag, onSaved, all, edit, depth, kids, collapsed, onToggle }: { tag: Tag; onSaved: () => void; all: Tag[]; edit: boolean
  depth: number; kids: number; collapsed: boolean; onToggle: () => void }) {
  const [x, setX] = useState(tag)
  const [open, setOpen] = useState(false)  // on a phone the row shows colour, name and count; ✎ opens the rest
  const [busy, run] = useBusy()
  const dirty = JSON.stringify(x) !== JSON.stringify(tag)
  useUnsaved(dirty)
  const label = tagLabel(tag)
  const total = tag.count_tree ?? tag.count ?? 0
  return (
    <div className={`row list-row tag-row-tree fold-row ${open || dirty ? 'open' : ''}`} style={{ paddingInlineStart: depth * 20 }} data-depth={depth}>
      {kids > 0
        ? <button type="button" className="btn icon ghost sm tree-toggle" aria-expanded={!collapsed} aria-label={`${collapsed ? t('tagExpand') : t('tagCollapse')}: ${label}`}
          title={collapsed ? t('tagExpand') : t('tagCollapse')} onClick={onToggle}><span aria-hidden="true">{collapsed ? '▸' : '▾'}</span></button>
        : <span className="tree-toggle" aria-hidden="true" />}
      <input type="color" value={x.color} disabled={!edit} onChange={e => setX({ ...x, color: e.target.value })} aria-label={`${t('colour')}: ${label}`} className="swatch" />
      <input className="field fold-name" style={{ width: 160 }} value={x.kind === 'status' ? label : x.name} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} disabled={!edit || x.kind === 'status'} />
      {x.kind !== 'status' && <ParentSelect tag={tag} all={all} value={x.parent_id ?? ''} disabled={!edit} label={`${t('tagParent')}: ${label}`} onChange={v => setX({ ...x, parent_id: v || null })} />}
      <input className="field" style={{ width: 130 }} value={x.group ?? ''} placeholder={t('group')} disabled={!edit} onChange={e => setX({ ...x, group: e.target.value })} aria-label={`${t('group')}: ${label}`} />
      <select className="field" style={{ width: 170 }} value={x.matching ?? 'auto'} disabled={!edit} onChange={e => setX({ ...x, matching: e.target.value })} aria-label={`${t('matching')}: ${label}`}>
        {MATCHING.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
      </select>
      <input className="field grow" style={{ minWidth: 140 }} value={x.match ?? ''} placeholder={x.matching === 'regex' ? t('regexExample') : t('wordsExample')} onChange={e => setX({ ...x, match: e.target.value })} aria-label={`${t('matchWords')}: ${label}`} disabled={!edit || x.matching === 'auto' || x.matching === 'none'} />
      <span className="muted small count-col" title={total !== (tag.count ?? 0) ? t('tagCountDirect', tag.count ?? 0) : undefined}>{t('count', total)}</span>
      <FoldButton open={open || dirty} label={label} onClick={() => setOpen(!open)} />
      {edit && <button className="btn" disabled={!dirty || busy} onClick={() => run(async () => {
        await api.updateTag(x.id, { name: x.name, color: x.color, group: x.group ?? '', matching: x.matching, match: x.match ?? '', ...(x.parent_id !== tag.parent_id ? { parent_id: x.parent_id ?? '' } : {}) })
        onSaved(); changed('tags', 'docs')
      }, t('saved'))}>{t('save')}</button>}
      {edit && tag.kind !== 'status' && <MergeDelete kind="tags" item={tag} label={tag.name} others={all.filter(o => o.id !== tag.id && o.kind !== 'status')} onDone={onSaved} />}
    </div>
  )
}

/** Settings › Filing › Tags as a tree: the tags below a tag indented under it, branches collapse (remembered on this
 *  browser); a deleted tag's tags move up at once (the server does the same when the Undo time is over). */
function TagTreeList({ tags, edit, onSaved, hidden }: { tags: Tag[]; edit: boolean; onSaved: () => void; hidden: Set<string> }) {
  const [collapsed, setCollapsed] = useState(loadCollapsed)
  const toggle = (id: string) => setCollapsed(c => { const n = new Set(c); if (n.has(id)) n.delete(id); else n.add(id); saveCollapsed(n); return n })
  const rows = openRows(tagTree(tags, hidden), collapsed)
  return <>{rows.map(({ tag: x, depth, children }) => (
    <TagRow key={x.id + x.name + x.group + x.matching + x.match + x.color + x.count + x.count_tree + x.parent_id} tag={x} all={tags} onSaved={onSaved} edit={edit}
      depth={depth} kids={children} collapsed={collapsed.has(x.id)} onToggle={() => toggle(x.id)} />
  ))}</>
}

function NamedRow({ kind, item, all, onSaved, edit }: { kind: Tab; item: Named; all: Named[]; onSaved: () => void; edit: boolean }) {
  const [x, setX] = useState(item)
  const [open, setOpen] = useState(false)
  const [busy, run] = useBusy()
  const dirty = JSON.stringify(x) !== JSON.stringify(item)
  useUnsaved(dirty)
  return (
    <div className={`row list-row fold-row ${open || dirty ? 'open' : ''}`}>
      <input className="field fold-name" style={{ width: 220 }} value={x.name} disabled={!edit} onChange={e => setX({ ...x, name: e.target.value })} aria-label={t('name')} />
      {kind === 'doc-types' && <span className="mono small muted" style={{ width: 110 }} title={t('code')}>{x.code}</span>}
      <select className="field" style={{ width: 170 }} value={x.matching} disabled={!edit} onChange={e => setX({ ...x, matching: e.target.value })} aria-label={`${t('matching')}: ${item.name}`}>
        {MATCHING.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
      </select>
      <input className="field grow" style={{ minWidth: 140 }} value={x.match ?? ''} placeholder={x.matching === 'regex' ? t('regexExample') : t('wordsExample')}
        onChange={e => setX({ ...x, match: e.target.value })} aria-label={`${t('matchWords')}: ${item.name}`} disabled={!edit || x.matching === 'auto' || x.matching === 'none'} />
      <span className="muted small count-col">{t('count', item.count ?? 0)}</span>
      <FoldButton open={open || dirty} label={item.name} onClick={() => setOpen(!open)} />
      {edit && <button className="btn" disabled={!dirty || busy} onClick={() => run(async () => { await api.updateNamed(kind, x.id, { name: x.name, matching: x.matching, match: x.match ?? '' }); onSaved(); changed('tags', 'docs') }, t('saved'))}>{t('save')}</button>}
      {edit && <MergeDelete kind={kind} item={item} label={item.name} others={all.filter(o => o.id !== item.id)} onDone={onSaved} />}
    </div>
  )
}

type Rule = { box: string; conditions: { field: string; op: string; value?: unknown }[] }
type Paper = { prefix: string; digits: number; per_folder: number; location: string; layout: string; keep_years: number; next_asn: number; layouts: Record<string, string>; papers: number
  mode: string; box_year: string; box_type: string; rules: Rule[]; fallback: string; ranges: AsnRange[] }
type BoxRow = { place: string; papers: number; first_asn: number; last_asn: number; range_id?: string | null; first_label?: string | null; last_label?: string | null }
const RULE_FIELDS: [string, Key][] = [['tag', 'tags'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['space_id', 'spaces'], ['text', 'f_text']]

function PaperSettings({ edit }: { edit: boolean }) {
  const [p, setP] = useState<Paper | null>(null)
  const [print, setPrint] = useState({ start: 0, count: 27, skip: 0, range: '' })
  const state = useLoad(async () => {
    const [paper, boxes] = await Promise.all([http.get<Paper>('/paper'), http.get<{ items?: BoxRow[] }>('/paper/boxes')])
    setP(paper); setPrint(x => ({ ...x, start: ((paper.ranges ?? []).find(r => r.id === x.range) ?? (paper.ranges ?? []).find(r => r.default))?.next_number ?? paper.next_asn }))
    return boxes.items ?? []
  }, [])
  const [busy, run] = useBusy()
  const save = () => p && run(async () => {
    await http.post('/paper', { prefix: p.prefix, digits: p.digits, per_folder: p.per_folder, location: p.location, layout: p.layout, keep_years: p.keep_years,
      mode: p.mode, box_year: p.box_year, box_type: p.box_type, rules: p.rules.filter(r => r.box.trim()), fallback: p.fallback })
    state.reload()
  }, t('saved'))
  return <Load state={state}>{boxes => !p ? null : (() => {
    const num = (k: keyof Paper, label: string, w = 90) => <label className="f">{label}<input className="field" type="number" disabled={!edit} style={{ width: w }} value={Number(p[k])} onChange={e => setP({ ...p, [k]: Number(e.target.value) })} /></label>
    return (
      <div className="col" style={{ gap: 14 }}>
        <p className="small muted" style={{ margin: 0 }}>{t('paperHint')}</p>
        <div className="small">{t('paperNext', p.next_asn, p.papers)}</div>
        <fieldset className="card row plain-fieldset" disabled={!edit} style={{ alignItems: 'flex-end' }}>
          <label className="f">{t('paperPrefix')}<input className="field" style={{ width: 90 }} value={p.prefix} onChange={e => setP({ ...p, prefix: e.target.value })} /></label>
          {num('digits', t('paperDigits'), 70)}
          {num('per_folder', t('paperPerFolder'))}
          <label className="f grow">{t('paperPattern')}<input className="field" value={p.location} onChange={e => setP({ ...p, location: e.target.value })} /></label>
          {num('keep_years', t('paperKeepYears'), 70)}
          {edit && <button className="btn primary" disabled={busy} onClick={save}>{t('save')}</button>}
        </fieldset>
        <fieldset className="card col plain-fieldset" disabled={!edit} style={{ gap: 10 }}>
          <b>{t('boxMode')}</b>
          <div className="row">
            {(['single', 'year', 'type', 'rules'] as const).map(m => <button key={m} type="button" aria-pressed={p.mode === m} className={`btn sm ${p.mode === m ? 'primary' : 'ghost'}`} onClick={() => setP({ ...p, mode: m })}>{t(`box_${m}` as Key)}</button>)}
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
                  <select className="field" style={{ width: 160 }} value={c.field} aria-label={t('field')} onChange={e => setRule({}, { field: e.target.value, op: e.target.value === 'tag' ? 'has' : e.target.value === 'text' ? 'contains' : 'is' })}>
                    {RULE_FIELDS.map(([v, k]) => <option key={v} value={v}>{t(k)}</option>)}
                  </select>
                  <span className="small">{t(`op_${c.op}` as Key)}</span>
                  <input className="field" style={{ width: 180 }} value={String(c.value ?? '')} onChange={e => setRule({}, { value: e.target.value })} aria-label={t('value')} />
                  <span className="small" aria-hidden="true">→</span>
                  <input className="field grow" style={{ minWidth: 160 }} value={r.box} placeholder={t('boxExample')} onChange={e => setRule({ box: e.target.value })} aria-label={t('boxName')} />
                  <button type="button" className="btn icon sm ghost" aria-label={t('remove')} onClick={() => setP({ ...p, rules: p.rules.filter((_, j) => j !== i) })}>×</button>
                </div>
              )
            })}
            <div className="row">
              <button type="button" className="btn sm ghost" onClick={() => setP({ ...p, rules: [...p.rules, { box: '', conditions: [{ field: 'tag', op: 'has', value: '' }] }] })}>+ {t('boxRule')}</button>
              <label className="f grow">{t('boxFallback')}<input className="field" value={p.fallback} onChange={e => setP({ ...p, fallback: e.target.value })} /></label>
            </div>
          </>}
          {edit && <div className="row"><button type="button" className="btn primary" disabled={busy} onClick={save}>{t('save')}</button></div>}
        </fieldset>
        {boxes.length > 0 && (
          <div className="acc-grid">
            {boxes.map(b => (
              <Link key={b.place + (b.range_id ?? '')} className="card acc" to={`/documents?place=${encodeURIComponent(b.place)}`} style={{ minHeight: 0, textDecoration: 'none' }}>
                <b>📦 {b.place}</b>
                <span className="small muted">{t('count', b.papers)} · {b.first_label ?? b.first_asn}–{b.last_label ?? b.last_asn}</span>
              </Link>
            ))}
          </div>
        )}
        <AsnRanges edit={edit} ranges={p.ranges ?? []} onSaved={state.reload} />
        <div className="card row" style={{ alignItems: 'flex-end' }}>
          {(p.ranges ?? []).length > 1 && <label className="f">{t('asnRange')}<select className="field" value={print.range} onChange={e => {
            const r = p.ranges.find(x => x.id === e.target.value); setPrint({ ...print, range: e.target.value, start: r?.next_number ?? p.next_asn })
          }}>{p.ranges.map(r => <option key={r.id} value={r.default ? '' : r.id}>{r.name} ({r.example})</option>)}</select></label>}
          <label className="f grow">{t('paperSheet')}<select className="field" value={p.layout} onChange={e => setP({ ...p, layout: e.target.value })}>{Object.entries(p.layouts).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
          <label className="f">{t('paperFrom')}<input className="field" type="number" style={{ width: 100 }} value={print.start} onChange={e => setPrint({ ...print, start: Number(e.target.value) })} /></label>
          <label className="f">{t('paperCount')}<input className="field" type="number" style={{ width: 90 }} value={print.count} onChange={e => setPrint({ ...print, count: Number(e.target.value) })} /></label>
          <label className="f">{t('paperSkip')}<input className="field" type="number" style={{ width: 90 }} value={print.skip} onChange={e => setPrint({ ...print, skip: Number(e.target.value) })} /></label>
          <a className="btn primary" target="_blank" rel="noreferrer" href={`/api/v1/paper/labels.pdf?start=${print.start}&count=${print.count}&skip=${print.skip}&layout=${p.layout}${print.range ? `&range_id=${print.range}` : ''}`}>🏷 {t('paperPrint')}</a>
        </div>
        <AsnSheetCard ranges={p.ranges ?? []} next={p.next_asn} />
        <SeparatorCard />
      </div>
    )
  })()}</Load>
}

/** ASN sheets (owner 2026-12-15): an A4 sheet per number, the code on both sides, put in front of a document instead of
 * a label; a source that splits at separator sheets gives the document after it that number and leaves the sheet out. */
function AsnSheetCard({ ranges, next }: { ranges: AsnRange[]; next: number }) {
  const [lang, setLang] = useState(() => (SHEET_LANGS.includes(getLang()) ? getLang() : 'en'))
  const [range, setRange] = useState('')
  const [start, setStart] = useState(next)
  const [count, setCount] = useState(10)
  const url = `/api/v1/paper/asn-sheets.pdf?start=${start}&count=${count}&lang=${lang}${range ? `&range_id=${range}` : ''}`
  return (
    <div className="card col">
      <b>📄 {t('asnSheetTitle')}</b>
      <span className="small muted">{t('asnSheetHint')}</span>
      <div className="row" style={{ alignItems: 'flex-end' }}>
        {ranges.length > 1 && <label className="f">{t('asnRange')}<select className="field" value={range} onChange={e => {
          const r = ranges.find(x => x.id === e.target.value); setRange(e.target.value); setStart(r?.next_number ?? next)
        }}>{ranges.map(r => <option key={r.id} value={r.default ? '' : r.id}>{r.name} ({r.example})</option>)}</select></label>}
        <label className="f">{t('paperFrom')}<input className="field" type="number" min={1} style={{ width: 100 }} value={start} onChange={e => setStart(Number(e.target.value))} /></label>
        <label className="f">{t('paperCount')}<input className="field" type="number" min={1} max={200} style={{ width: 90 }} value={count} onChange={e => setCount(Number(e.target.value))} /></label>
        <label className="f">{t('language')}<select className="field" style={{ width: 160 }} value={lang} onChange={e => setLang(e.target.value)}>
          {SHEET_LANGS.map(l => <option key={l} value={l}>{languageName(l)}</option>)}
        </select></label>
        <a className="btn primary" target="_blank" rel="noreferrer" href={url} data-testid="asn-sheets"
          onClick={() => setTimeout(() => setStart(s => s + count), 0)}>{t('asnSheetPrint')}</a>
      </div>
    </div>
  )
}

/** The separator sheet for batch scans of the central scanner, in the seven languages of the app. */
function SeparatorCard() {
  const [lang, setLang] = useState(() => (SHEET_LANGS.includes(getLang()) ? getLang() : 'en'))
  return (
    <div className="card col">
      <b>✂ {t('sepTitle')}</b>
      <span className="small muted">{t('sepHint')}</span>
      <div className="row">
        <select className="field" style={{ width: 160 }} value={lang} onChange={e => setLang(e.target.value)} aria-label={t('language')}>
          {SHEET_LANGS.map(l => <option key={l} value={l}>{languageName(l)}</option>)}
        </select>
        <a className="btn" target="_blank" rel="noreferrer" href={separatorUrl(lang)}>{t('sepPrint')}</a>
      </div>
    </div>
  )
}
const SHEET_LANGS = ['de', 'en', 'fr', 'es', 'it', 'zh', 'ja']

export function FilingPage() {
  const hidden = useHidden()
  const me = useMe()
  const edit = canEditShared(me)
  const [tab, setTab] = useState<Tab>('tags')
  const [nu, setNu] = useState({ name: '', group: '', parent: '' })
  const state = useLoad(async () => {
    const [a, b, c] = await Promise.all([api.tags(), api.correspondents(), api.docTypes()])
    return { tags: a.items, corrs: b.items, types: c.items }
  }, [], ['tags'])
  const [busy, run] = useBusy()
  useEffect(() => setNu({ name: '', group: '', parent: '' }), [tab])
  const add = () => nu.name.trim() && run(async () => {
    if (tab === 'tags') await api.createTag({ name: nu.name.trim(), group: nu.group || null, parent_id: nu.parent || null })
    else await api.createNamed(tab, { name: nu.name.trim() })
    setNu({ name: '', group: '', parent: '' }); state.reload(); changed('tags')
  })
  const d = state.data
  const tabs: [Tab, Key, number][] = [['tags', 'tags', d?.tags.length ?? 0], ['correspondents', 'correspondents', d?.corrs.length ?? 0], ['doc-types', 'docTypes', d?.types.length ?? 0], ['fields', 'cfTitle', 0], ['ai-hints', 'ahTitle', 0], ['paper', 'paper', 0]]
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('filingHint')}</p>
      {!edit && <p className="small note" role="note" style={{ margin: 0 }}>{t('sharedAdminOnly')}</p>}
      <div className="row filing-tabs" role="tablist">
        {tabs.map(([k, label, n]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={`btn ${tab === k ? 'primary' : 'ghost'}`} onClick={() => setTab(k)}>{t(label)} {k !== 'paper' && k !== 'fields' && k !== 'ai-hints' && <span className="small">{n}</span>}</button>
        ))}
      </div>
      {tab === 'paper' ? <PaperSettings edit={edit} /> : tab === 'fields' ? <FieldSettings edit={edit} /> : tab === 'ai-hints' ? <AiHintsSettings edit={edit} /> : <>
        {edit && (
          <form className="row" onSubmit={e => { e.preventDefault(); add() }}>
            <input className="field grow" value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })}
              placeholder={tab === 'tags' ? t('addTag') : tab === 'correspondents' ? t('newCorrespondent') : t('newDocType')} aria-label={t('name')} />
            {tab === 'tags' && <input className="field" style={{ width: 160 }} value={nu.group} placeholder={t('group')} onChange={e => setNu({ ...nu, group: e.target.value })} aria-label={t('group')} />}
            {tab === 'tags' && d && <ParentSelect tag={null} all={d.tags} value={nu.parent} label={t('tagParent')} onChange={v => setNu({ ...nu, parent: v })} />}
            <button className="btn" disabled={busy || !nu.name.trim()}>{t('create')}</button>
          </form>
        )}
        <Load state={state}>{data => {
          const list = tab === 'correspondents' ? data.corrs : data.types
          return (
            <div className="card col list-card">
              {tab === 'tags' && <p className="small muted tag-tree-hint">{t('tagTreeHint')}</p>}
              {tab === 'tags'
                ? <TagTreeList tags={data.tags} edit={edit} onSaved={state.reload} hidden={hidden} />
                : list.filter(x => !hidden.has(x.id)).map(x => <NamedRow key={x.id + x.name + x.matching + x.match + x.count} kind={tab} item={x} all={list} onSaved={state.reload} edit={edit} />)}
              {(tab === 'tags' ? data.tags : list).length === 0 && <p className="muted">{t('empty')}</p>}
            </div>
          )
        }}</Load>
      </>}
    </div>
  )
}
