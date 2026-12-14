// More filters of the document list (document.list): document date and added date from/to, the (tax) year, amount range in one
// currency, tags none of which a document carries, any instead of all chosen tags, only the chosen tags themselves (not
// the tags below them, lib/tagtree.ts), conditions on custom fields and the
// order (also by a custom field). They live in the URL like the facets, so a saved view, the export and a batch over
// "all matches" take exactly the same filter.
import { useEffect, useState } from 'react'
import { api, type FieldCond, type FieldDef, type Tag } from '../api'
import { tagPath } from '../lib/tagtree'
import { moreChips, sortLabel, yearLabel } from '../lib/filters'
import { t, type Key } from '../i18n'

const OPS: Record<string, FieldCond['op'][]> = {
  text: ['contains', 'eq', 'ne', 'empty', 'not_empty'], url: ['contains', 'eq', 'empty', 'not_empty'], select: ['eq', 'ne', 'empty', 'not_empty'],
  number: ['eq', 'lt', 'gt', 'empty', 'not_empty'], money: ['lt', 'gt', 'eq', 'empty', 'not_empty'], date: ['lt', 'gt', 'eq', 'empty', 'not_empty'],
  boolean: ['eq', 'empty', 'not_empty'], document: ['empty', 'not_empty'],
}

export function MoreFilters({ params, update, tags, open = false }: { params: URLSearchParams; update: (fn: (p: URLSearchParams) => void) => void; tags: Tag[]; open?: boolean }) {
  const [fields, setFields] = useState<FieldDef[]>([])
  const [cond, setCond] = useState<{ field: string; op: FieldCond['op']; value: string; currency: string }>({ field: '', op: 'eq', value: '', currency: '' })
  const [not, setNot] = useState('')
  useEffect(() => {
    let on = true
    api.fields().then(r => {
      const seen = new Map<string, FieldDef>()
      for (const f of r.items) if (!seen.has(f.name.toLowerCase())) seen.set(f.name.toLowerCase(), f)
      if (on) setFields([...seen.values()])
    }).catch(() => undefined)
    return () => { on = false }
  }, [])
  const set = (k: string, v: string) => update(p => { if (v) p.set(k, v); else p.delete(k) })
  const input = (k: string, label: string, type = 'date', extra: Record<string, unknown> = {}) => (
    <label className="f mf-in">{label}<input className="field" type={type} value={params.get(k) ?? ''} onChange={e => set(k, e.target.value)} {...extra} /></label>
  )
  const fld = fields.find(f => f.name === cond.field)
  const ops = fld ? OPS[fld.type] ?? ['eq'] : ['eq']
  const needsValue = cond.op !== 'empty' && cond.op !== 'not_empty'
  const addCond = () => {
    if (!fld) return
    const value: unknown = !needsValue ? undefined : fld.type === 'number' || fld.type === 'money' ? Number(cond.value.replace(',', '.')) : fld.type === 'boolean' ? cond.value === 'true' : cond.value
    const c: FieldCond = { field: fld.name, op: cond.op, ...(value !== undefined ? { value } : {}), ...(fld.type === 'money' ? { currency: (cond.currency || fld.currency || 'EUR').toUpperCase() } : {}) }
    update(p => p.append('ff', JSON.stringify(c)))
    setCond({ field: '', op: 'eq', value: '', currency: '' })
  }
  const sorts = ['new', 'date', 'due', 'asn', ...fields.flatMap(f => [`field:${f.name}`, `field:${f.name}:desc`])]
  return (
    <details className="facet more-filters" open={open || moreChips(params, update).length > 0}>
      <summary>{t('mfTitle')}</summary>
      <div className="col" style={{ gap: 8 }}>
        <div className="row mf-row mf-dates">{input('from', t('mfDateFrom'))}{input('to', t('mfDateTo'))}</div>
        <div className="row mf-row mf-dates">{input('added_from', t('mfAddedFrom'))}{input('added_to', t('mfAddedTo'))}</div>
        <label className="f">{t('mfTaxYear')}
          <select className="field" value={params.get('year') ?? ''} onChange={e => set('year', e.target.value)}>
            <option value="">–</option>
            {['current', 'last', ...(params.get('year') && !['current', 'last'].includes(params.get('year')!) ? [params.get('year')!] : [])].map(y => <option key={y} value={y}>{yearLabel(y)}</option>)}
          </select>
        </label>
        <div className="row mf-row">
          {input('amin', t('mfAmountMin'), 'number', { inputMode: 'decimal', step: 'any' })}
          {input('amax', t('mfAmountMax'), 'number', { inputMode: 'decimal', step: 'any' })}
          <label className="f mf-cur">{t('cfCurrency')}<input className="field mono" maxLength={3} value={params.get('cur') ?? ''} placeholder="EUR" onChange={e => set('cur', e.target.value.toUpperCase())} /></label>
        </div>
        <label className="row small" style={{ gap: 6 }}>
          <input type="checkbox" checked={params.get('tagmode') === 'any'} onChange={e => set('tagmode', e.target.checked ? 'any' : '')} />{t('mfTagsAny')}
        </label>
        {tags.some(x => x.parent_id) && <label className="row small" style={{ gap: 6 }}>
          <input type="checkbox" checked={params.get('exact') === '1'} onChange={e => set('exact', e.target.checked ? '1' : '')} />{t('mfTagsExact')}
        </label>}
        <form className="row mf-row" onSubmit={e => { e.preventDefault(); if (not.trim()) { update(p => p.append('not', not.trim())); setNot('') } }}>
          <datalist id="mf-tags">{tags.map(x => <option key={x.id} value={x.name}>{tagPath(x, tags)}</option>)}</datalist>
          <label className="f grow">{t('mfTagsNot')}<input className="field" list="mf-tags" value={not} onChange={e => setNot(e.target.value)} /></label>
          <button className="btn sm" disabled={!not.trim()}>+</button>
        </form>
        {fields.length > 0 && (
          <fieldset className="col plain-fieldset mf-cond" style={{ gap: 6 }}>
            <legend className="small muted">{t('mfFieldCond')}</legend>
            <select className="field" value={cond.field} aria-label={t('btField')} onChange={e => { const f = fields.find(x => x.name === e.target.value); setCond({ field: e.target.value, op: (f ? OPS[f.type]?.[0] : 'eq') ?? 'eq', value: '', currency: '' }) }}>
              <option value="">{t('btField')} …</option>
              {fields.map(f => <option key={f.id} value={f.name}>{f.name}</option>)}
            </select>
            {fld && <div className="row" style={{ gap: 6, flexWrap: 'nowrap' }}>
              <select className="field" style={{ width: 'auto' }} value={cond.op} aria-label={t('mfOperator')} onChange={e => setCond({ ...cond, op: e.target.value as FieldCond['op'] })}>
                {ops.map(o => <option key={o} value={o}>{t(`mfOp_${o}` as Key)}</option>)}
              </select>
              {needsValue && (fld.type === 'select'
                ? <select className="field grow" value={cond.value} aria-label={t('value')} onChange={e => setCond({ ...cond, value: e.target.value })}><option value="" disabled>…</option>{fld.options.map(o => <option key={o}>{o}</option>)}</select>
                : fld.type === 'boolean'
                  ? <select className="field grow" value={cond.value} aria-label={t('value')} onChange={e => setCond({ ...cond, value: e.target.value })}><option value="" disabled>…</option><option value="true">{t('cfYes')}</option><option value="false">{t('cfNo')}</option></select>
                  : <input className="field grow" aria-label={t('value')} type={fld.type === 'date' ? 'date' : 'text'} inputMode={fld.type === 'number' || fld.type === 'money' ? 'decimal' : undefined}
                    value={cond.value} onChange={e => setCond({ ...cond, value: e.target.value })} />)}
              {fld.type === 'money' && needsValue && <input className="field mono cf-cur" maxLength={3} aria-label={t('cfCurrency')} value={cond.currency || fld.currency || ''} onChange={e => setCond({ ...cond, currency: e.target.value.toUpperCase() })} />}
              <button type="button" className="btn sm" disabled={needsValue && !cond.value} onClick={addCond}>+</button>
            </div>}
          </fieldset>
        )}
        <label className="f">{t('mfSort')}
          <select className="field" value={params.get('sort') ?? 'new'} onChange={e => set('sort', e.target.value === 'new' ? '' : e.target.value)}>
            {sorts.map(s => <option key={s} value={s}>{sortLabel(s)}</option>)}
          </select>
        </label>
      </div>
    </details>
  )
}
