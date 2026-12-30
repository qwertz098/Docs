// Custom fields of a document (fields.py): every field of the document's space with a control for its type. Used on
// the document page and in the stack's details sheet. Only changed values are sent (document.set_fields); the server
// checks each against its type (a money value names its currency, a choice one of its options).
import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type CustomValue, type DocDetail, type FieldProposal, type Money } from '../api'
import { fmtDate } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { useBusy } from '../lib/hooks'
import { useMe } from '../lib/session'
import { differs, useUnsaved } from '../lib/unsaved'
import { getLang, t } from '../i18n'

type Entry = { v: string; cur?: string; title?: string | null }

/** A proposal of the AI as it reads (aifields.py: already checked by the field's type on the server). */
function shown(p: FieldProposal): string {
  const v = p.value
  if (p.type === 'money' && v && typeof v === 'object') return fmtAmount((v as Money).amount, (v as Money).currency)
  if (p.type === 'date') return fmtDate(String(v))
  if (p.type === 'boolean') return v ? t('cfYes') : t('cfNo')
  return String(v)
}

const numText = (n: unknown) => (typeof n === 'number' ? n.toLocaleString(getLang(), { useGrouping: false, maximumFractionDigits: 6 }) : '')

function toEntry(c: CustomValue): Entry {
  const v = c.value
  if (c.type === 'money') return { v: v && typeof v === 'object' ? editAmount((v as Money).amount) : '', cur: v && typeof v === 'object' ? (v as Money).currency : '' }
  if (c.type === 'number') return { v: numText(v) }
  if (c.type === 'boolean') return { v: v === true ? 'true' : v === false ? 'false' : '' }
  if (c.type === 'document') return { v: typeof v === 'string' ? v : '', title: c.link_title }
  return { v: v == null ? '' : String(v) }
}

/** The value to send for an entry; undefined when it is no valid value of the type. */
function toValue(c: CustomValue, e: Entry, currency: string | null | undefined): unknown {
  const s = e.v.trim()
  if (c.type === 'boolean') return s === '' ? null : s === 'true'
  if (!s) return null
  if (c.type === 'number' || c.type === 'money') {
    const n = parseAmount(s)
    if (n === null) return null
    if (Number.isNaN(n)) return undefined
    return c.type === 'money' ? { amount: n, currency: (e.cur || currency || '').toUpperCase() } : n
  }
  if (c.type === 'url' && !/^https?:\/\/\S+$/i.test(s)) return undefined
  return s
}

function DocPick({ value, title, disabled, label, onPick }: { value: string; title?: string | null; disabled: boolean; label: string; onPick: (id: string, title: string | null) => void }) {
  const [q, setQ] = useState('')
  const [found, setFound] = useState<{ q: string; hits: { id: string; title: string }[] }>({ q: '', hits: [] })
  const hits = q.trim().length >= 2 && found.q === q ? found.hits : []
  useEffect(() => {
    if (q.trim().length < 2) return
    let on = true
    const h = setTimeout(() => { api.list({ q, limit: 6, mode: 'words' }).then(r => { if (on) setFound({ q, hits: r.items.map(d => ({ id: d.id, title: d.title })) }) }).catch(() => undefined) }, 250)
    return () => { on = false; clearTimeout(h) }
  }, [q])
  if (value) return (
    <span className="row" style={{ gap: 6, flexWrap: 'nowrap', minWidth: 0 }}>
      <Link className="ellipsis" to={`/documents/${value}`}>→ {title ?? t('cfLinked')}</Link>
      {!disabled && <button type="button" className="btn icon sm ghost" aria-label={`${t('remove')}: ${label}`} onClick={() => onPick('', null)}>×</button>}
    </span>
  )
  return (
    <span className="col" style={{ gap: 4 }}>
      <input className="field" value={q} disabled={disabled} placeholder={t('cfFindDoc')} aria-label={`${label}: ${t('cfFindDoc')}`} onChange={e => setQ(e.target.value)} />
      {hits.length > 0 && <span className="col cf-hits">{hits.map(h => <button key={h.id} type="button" className="btn sm ghost ellipsis" onClick={() => { onPick(h.id, h.title); setQ('') }}>{h.title}</button>)}</span>}
    </span>
  )
}

export function CustomFields({ doc, readOnly, onSaved, plain }: { doc: DocDetail; readOnly: boolean; onSaved: (d: DocDetail) => void; plain?: boolean }) {
  const list = useMemo(() => doc.custom_fields ?? [], [doc.custom_fields])
  const initial = useMemo(() => Object.fromEntries(list.map(c => [c.field_id, toEntry(c)])), [list])
  // the form starts again from what is saved whenever the document's values change (saved here or elsewhere)
  const [edited, setEdited] = useState<{ base: typeof initial; form: Record<string, Entry> }>({ base: initial, form: initial })
  const form = edited.base === initial ? edited.form : initial
  const setForm = (fn: Record<string, Entry> | ((f: Record<string, Entry>) => Record<string, Entry>)) =>
    setEdited(e => ({ base: initial, form: typeof fn === 'function' ? fn(e.base === initial ? e.form : initial) : fn }))
  const [defs, setDefs] = useState<Record<string, { currency?: string | null; options: string[]; ai?: boolean }>>({})
  const [busy, run] = useBusy()
  const aiReady = !!useMe()?.suggest_ready
  const proposals = (doc.suggestions?._custom ?? {}) as unknown as Record<string, FieldProposal>
  useEffect(() => {
    if (!list.length || !doc.space_id) return
    let on = true
    api.fields(doc.space_id).then(r => { if (on) setDefs(Object.fromEntries(r.items.map(f => [f.id, { currency: f.currency, options: f.options, ai: !!f.ai_suggest }]))) }).catch(() => undefined)
    return () => { on = false }
  }, [doc.space_id, list.length])
  const dirty = differs(form, initial)
  useUnsaved(dirty && !readOnly)
  if (!list.length) return null
  const bad = list.filter(c => toValue(c, form[c.field_id] ?? { v: '' }, defs[c.field_id]?.currency) === undefined)
  const save = () => run(async () => {
    const values: Record<string, unknown> = {}
    for (const c of list) {
      const e = form[c.field_id], was = initial[c.field_id]
      if (e && was && differs(e, was)) values[c.field_id] = toValue(c, e, defs[c.field_id]?.currency)
    }
    if (Object.keys(values).length) onSaved(await api.setFields(doc.id, values))
  }, t('saved'))
  const take = (id: string) => run(async () => onSaved(await api.apply(doc.id, [`cf:${id}`])), t('saved'))
  const suggest = () => run(async () => {
    const x = await api.suggestFields(doc.id)
    onSaved(x)
    const n = Object.keys((x.suggestions?._custom ?? {}) as object).filter(k => list.some(c => c.field_id === k && c.value == null)).length
    if (!n) throw new Error(t('cfAiNothing'))
  }, t('cfAiDone'))
  const canSuggest = !readOnly && aiReady && list.some(c => defs[c.field_id]?.ai && c.value == null)
  const put = (id: string, x: Partial<Entry>) => setForm(f => ({ ...f, [id]: { ...(f[id] ?? { v: '' }), ...x } }))
  const control = (c: CustomValue) => {
    const e = form[c.field_id] ?? { v: '' }
    const invalid = bad.includes(c)
    const common = { className: 'field', disabled: readOnly, 'aria-invalid': invalid || undefined }
    switch (c.type) {
      case 'date': return <input {...common} type="date" value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })} />
      case 'boolean': return (
        <select {...common} value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })}>
          <option value="">–</option><option value="true">{t('cfYes')}</option><option value="false">{t('cfNo')}</option>
        </select>)
      case 'select': return (
        <select {...common} value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })}>
          <option value="">–</option>
          {(defs[c.field_id]?.options ?? (e.v ? [e.v] : [])).map(o => <option key={o} value={o}>{o}</option>)}
        </select>)
      case 'money': return (
        <span className="row" style={{ gap: 6, flexWrap: 'nowrap' }}>
          <input {...common} className="field mono grow" inputMode="decimal" value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })} />
          <input className="field mono cf-cur" disabled={readOnly} maxLength={3} value={e.cur || defs[c.field_id]?.currency || ''}
            aria-label={`${c.name}: ${t('cfCurrency')}`} onChange={ev => put(c.field_id, { cur: ev.target.value.toUpperCase() })} />
        </span>)
      case 'number': return <input {...common} className="field mono" inputMode="decimal" value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })} />
      case 'url': return (
        <span className="row" style={{ gap: 6, flexWrap: 'nowrap' }}>
          <input {...common} className="field grow" type="url" inputMode="url" value={e.v} placeholder="https://" onChange={ev => put(c.field_id, { v: ev.target.value })} />
          {!invalid && e.v && e.v === initial[c.field_id]?.v && <a className="btn sm ghost" href={e.v} target="_blank" rel="noopener noreferrer" aria-label={`${t('cfOpen')}: ${c.name}`}>↗</a>}
        </span>)
      case 'document': return <DocPick value={e.v} title={e.title} disabled={readOnly} label={c.name} onPick={(id, title) => put(c.field_id, { v: id, title })} />
      default: return <input {...common} value={e.v} onChange={ev => put(c.field_id, { v: ev.target.value })} />
    }
  }
  return (
    <form className={plain ? 'col cf' : 'card col cf'} onSubmit={ev => { ev.preventDefault(); if (!bad.length && dirty && !readOnly) void save() }}>
      <div className="row"><span className="small muted grow">{t('cfTitle')}</span>
        {canSuggest && <button type="button" className="btn sm ghost" disabled={busy} onClick={suggest} title={t('cfAiSuggestHint')} data-testid="suggest-fields">✦ {t('cfAiSuggest')}</button>}
      </div>
      <div className="kv">
        {list.map(c => {
          const p = c.value == null && !readOnly ? proposals[c.field_id] : undefined
          return (
            <label key={c.field_id} className="f" onClick={c.type === 'document' || p ? ev => { if ((ev.target as HTMLElement).closest('.cf-sug') || c.type === 'document') ev.preventDefault() } : undefined}>
              <span>{c.name}</span>
              {control(c)}
              {bad.includes(c) && <span className="warn small">{t('cfInvalid')}</span>}
              {p && <button type="button" className={`chip cf-sug ${p.check === 'found' ? 'found' : 'tocheck'}`} disabled={busy} onClick={() => take(c.field_id)}
                title={t('cfAiTake')} aria-label={`${c.name}: ${t('cfAiTake')} ${shown(p)}`} data-testid="field-proposal">
                ✦ {shown(p)} <span className={p.check === 'found' ? 'ok' : 'chk'}>{p.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}</span>
              </button>}
            </label>
          )
        })}
      </div>
      {!readOnly && dirty && <div className="row"><button className="btn primary" disabled={busy || bad.length > 0}>{t('save')}</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={() => setForm(initial)}>{t('cancel')}</button></div>}
    </form>
  )
}
