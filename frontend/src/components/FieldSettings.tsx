// Settings › Filing › Fields: the custom fields of each space (field.save, field.delete), and the ASN number ranges
// of the paper archive (paper.range_save, paper.range_delete). Both are shared settings: with several people only
// administrators change them; everyone sees them.
import { useState } from 'react'
import { api, type AsnRange, type FieldDef, type FieldType } from '../api'
import { confirmDialog } from './Dialog'
import { FoldButton } from './FoldButton'
import { Load } from './Load'
import { changed } from '../lib/events'
import { useBusy, useLoad } from '../lib/hooks'
import { useMe } from '../lib/session'
import { t, type Key } from '../i18n'

const TYPES: FieldType[] = ['text', 'number', 'money', 'date', 'boolean', 'select', 'url', 'document']
type Draft = { id?: string; name: string; type: FieldType; currency: string; options: string; space_id: string; ai?: boolean; hint?: string }
const blank = (space_id: string): Draft => ({ name: '', type: 'text', currency: 'EUR', options: '', space_id })

function FieldRow({ f, edit, onSaved }: { f: FieldDef; edit: boolean; onSaved: () => void }) {
  const [x, setX] = useState<Draft>({ id: f.id, name: f.name, type: f.type, currency: f.currency ?? '', options: f.options.join(', '), space_id: f.space_id, ai: !!f.ai_suggest, hint: f.ai_hint ?? '' })
  const [open, setOpen] = useState(false)
  const [busy, run] = useBusy()
  const dirty = x.name !== f.name || x.type !== f.type || (x.currency || '') !== (f.currency || '') || x.options !== f.options.join(', ')
    || !!x.ai !== !!f.ai_suggest || (x.hint ?? '') !== (f.ai_hint ?? '')
  const save = () => run(async () => {
    await api.saveField({ id: f.id, name: x.name, type: x.type, currency: x.type === 'money' ? x.currency : null, options: x.type === 'select' ? x.options.split(',').map(o => o.trim()).filter(Boolean) : [],
      ai_suggest: !!x.ai && x.type !== 'document', ai_hint: x.hint ?? '' } as Partial<FieldDef>)
    onSaved(); changed('docs')
  }, t('saved'))
  const remove = () => run(async () => {
    if (f.used && !(await confirmDialog(t('cfDeleteUsed', f.name, f.used), { danger: true, ok: t('remove') }))) return
    await api.deleteField(f.id); onSaved(); changed('docs')
  }, t('saved'))
  return (
    <div className={`row list-row cf-row fold-row ${open || dirty ? 'open' : ''}`}>
      <input className="field fold-name" style={{ width: 200 }} value={x.name} disabled={!edit} aria-label={t('name')} onChange={e => setX({ ...x, name: e.target.value })} />
      <select className="field" style={{ width: 150 }} value={x.type} disabled={!edit || f.used > 0} aria-label={t('cfType')} onChange={e => setX({ ...x, type: e.target.value as FieldType })}>
        {TYPES.map(k => <option key={k} value={k}>{t(`cfType_${k}` as Key)}</option>)}
      </select>
      {x.type === 'money' && <input className="field mono" style={{ width: 70 }} maxLength={3} value={x.currency} disabled={!edit} aria-label={t('cfCurrency')} onChange={e => setX({ ...x, currency: e.target.value.toUpperCase() })} />}
      {x.type === 'select' && <input className="field grow" style={{ minWidth: 160 }} value={x.options} disabled={!edit} placeholder={t('cfOptionsHint')} aria-label={t('cfOptions')} onChange={e => setX({ ...x, options: e.target.value })} />}
      <label className="row small cf-ai" title={t('cfAiHint')}>
        <input type="checkbox" checked={!!x.ai && x.type !== 'document'} disabled={!edit || x.type === 'document'} onChange={e => setX({ ...x, ai: e.target.checked })} />✦ {t('cfAi')}
      </label>
      {x.ai && x.type !== 'document' && <input className="field small" style={{ width: 200 }} value={x.hint ?? ''} maxLength={300} disabled={!edit} placeholder={t('cfAiHintPlaceholder')}
        aria-label={`${f.name}: ${t('cfAiHintLabel')}`} onChange={e => setX({ ...x, hint: e.target.value })} />}
      <span className="muted small count-col">{t('count', f.used)}</span>
      <FoldButton open={open || dirty} label={f.name} onClick={() => setOpen(!open)} />
      {edit && <button className="btn" disabled={!dirty || busy || !x.name.trim()} onClick={save}>{t('save')}</button>}
      {edit && <button className="btn icon ghost danger" disabled={busy} aria-label={`${t('remove')}: ${f.name}`} onClick={remove}>×</button>}
    </div>
  )
}

export function FieldSettings({ edit }: { edit: boolean }) {
  const me = useMe()
  const spaces = (me?.spaces ?? []).filter(s => s.kind === 'personal' || s.kind === 'entity')
  const [nu, setNu] = useState<Draft>(() => blank(spaces[0]?.id ?? ''))
  const state = useLoad(() => api.fields().then(r => r.items), [])
  const [busy, run] = useBusy()
  const space = nu.space_id || spaces[0]?.id || ''
  const add = () => run(async () => {
    await api.saveField({ name: nu.name.trim(), type: nu.type, space_id: space, currency: nu.type === 'money' ? nu.currency : null,
      options: nu.type === 'select' ? nu.options.split(',').map(o => o.trim()).filter(Boolean) : [] } as Partial<FieldDef>)
    setNu(blank(space)); state.reload()
  }, t('saved'))
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('cfHint')}</p>
      {edit && (
        <form className="row" onSubmit={e => { e.preventDefault(); if (nu.name.trim()) void add() }}>
          {spaces.length > 1 && <select className="field" style={{ width: 180 }} value={space} aria-label={t('spaces')} onChange={e => setNu({ ...nu, space_id: e.target.value })}>
            {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>}
          <input className="field" style={{ width: 220 }} value={nu.name} placeholder={t('cfNewField')} aria-label={t('name')} onChange={e => setNu({ ...nu, name: e.target.value })} />
          <select className="field" style={{ width: 150 }} value={nu.type} aria-label={t('cfType')} onChange={e => setNu({ ...nu, type: e.target.value as FieldType })}>
            {TYPES.map(k => <option key={k} value={k}>{t(`cfType_${k}` as Key)}</option>)}
          </select>
          {nu.type === 'money' && <input className="field mono" style={{ width: 70 }} maxLength={3} value={nu.currency} aria-label={t('cfCurrency')} onChange={e => setNu({ ...nu, currency: e.target.value.toUpperCase() })} />}
          {nu.type === 'select' && <input className="field grow" style={{ minWidth: 160 }} value={nu.options} placeholder={t('cfOptionsHint')} aria-label={t('cfOptions')} onChange={e => setNu({ ...nu, options: e.target.value })} />}
          <button className="btn" disabled={busy || !nu.name.trim() || (nu.type === 'select' && !nu.options.trim())}>{t('create')}</button>
        </form>
      )}
      <Load state={state}>{items => (
        <div className="col" style={{ gap: 12 }}>
          {spaces.filter(s => items.some(f => f.space_id === s.id)).map(s => (
            <div key={s.id} className="card col list-card">
              {spaces.length > 1 && <b className="small">{s.name}</b>}
              {items.filter(f => f.space_id === s.id).map(f => <FieldRow key={f.id + f.name + f.type + f.used + f.options.join() + String(f.ai_suggest) + (f.ai_hint ?? '')} f={f} edit={edit} onSaved={state.reload} />)}
            </div>
          ))}
          {items.length === 0 && <p className="muted">{t('cfEmpty')}</p>}
        </div>
      )}</Load>
    </div>
  )
}

type RangeDraft = { id?: string; name: string; prefix: string; separator: string; digits: number; next_number?: number; space_id: string; box: string }

function RangeRow({ r, edit, onSaved }: { r: AsnRange; edit: boolean; onSaved: () => void }) {
  const me = useMe()
  const spaces = (me?.spaces ?? []).filter(s => s.kind === 'personal' || s.kind === 'entity')
  const [x, setX] = useState<RangeDraft>({ id: r.id, name: r.name, prefix: r.prefix, separator: r.separator, digits: r.digits, next_number: r.next_number, space_id: r.space_id ?? '', box: r.box ?? '' })
  const [busy, run] = useBusy()
  const save = () => run(async () => { await api.saveRange({ ...x, space_id: x.space_id || null, box: x.box || null } as Partial<AsnRange>); onSaved() }, t('saved'))
  const example = `${x.prefix}${x.separator}${String(x.next_number ?? 1).padStart(Number(x.digits) || 1, '0')}`
  return (
    <fieldset className="row plain-fieldset asn-range" disabled={!edit} style={{ alignItems: 'flex-end' }}>
      <label className="f">{t('name')}<input className="field" style={{ width: 130 }} value={x.name} onChange={e => setX({ ...x, name: e.target.value })} /></label>
      <label className="f">{t('paperPrefix')}<input className="field mono" style={{ width: 80 }} value={x.prefix} disabled={!edit || (r.papers > 0 && !r.default)} onChange={e => setX({ ...x, prefix: e.target.value })} /></label>
      <label className="f">{t('asnSeparator')}<select className="field" style={{ width: 70 }} value={x.separator} onChange={e => setX({ ...x, separator: e.target.value })}>
        {[' ', '-', '/', '.', ''].map(s => <option key={s} value={s}>{s === ' ' ? '␣' : s || '–'}</option>)}
      </select></label>
      <label className="f">{t('paperDigits')}<input className="field" type="number" min={1} max={9} style={{ width: 64 }} value={x.digits} onChange={e => setX({ ...x, digits: Number(e.target.value) })} /></label>
      <label className="f">{t('asnNext')}<input className="field" type="number" min={1} style={{ width: 90 }} value={x.next_number ?? ''} onChange={e => setX({ ...x, next_number: Number(e.target.value) })} /></label>
      {!r.default && <>
        <label className="f">{t('spaces')}<select className="field" style={{ width: 150 }} value={x.space_id} onChange={e => setX({ ...x, space_id: e.target.value })}>
          <option value="">{t('asnAnySpace')}</option>
          {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select></label>
        <label className="f">{t('asnBox')}<input className="field" style={{ width: 150 }} value={x.box} placeholder={t('boxExample')} onChange={e => setX({ ...x, box: e.target.value })} /></label>
      </>}
      <span className="small muted mono" title={t('asnExample')}>{example}</span>
      <span className="small muted">{r.default ? t('asnDefault') : t('count', r.papers)}</span>
      {edit && <button type="button" className="btn" disabled={busy || !x.name.trim() || !x.prefix.trim()} onClick={save}>{t('save')}</button>}
      {edit && !r.default && r.papers === 0 && <button type="button" className="btn icon ghost danger" aria-label={`${t('remove')}: ${r.name}`} disabled={busy}
        onClick={() => run(async () => { await api.deleteRange(r.id); onSaved() })}>×</button>}
    </fieldset>
  )
}

export function AsnRanges({ edit, ranges, onSaved }: { edit: boolean; ranges: AsnRange[]; onSaved: () => void }) {
  const [busy, run] = useBusy()
  const [nu, setNu] = useState({ name: '', prefix: '' })
  return (
    <div className="card col" style={{ gap: 10 }}>
      <b>{t('asnRanges')}</b>
      <span className="small muted">{t('asnRangesHint')}</span>
      {ranges.map(r => <RangeRow key={r.id + r.next_number + r.prefix + r.papers} r={r} edit={edit} onSaved={onSaved} />)}
      {edit && (
        <form className="row" onSubmit={e => { e.preventDefault(); void run(async () => { await api.saveRange({ name: nu.name.trim(), prefix: nu.prefix.trim(), separator: '-', digits: 5 } as Partial<AsnRange>); setNu({ name: '', prefix: '' }); onSaved() }, t('saved')) }}>
          <input className="field" style={{ width: 160 }} value={nu.name} placeholder={t('asnNewRange')} aria-label={t('name')} onChange={e => setNu({ ...nu, name: e.target.value })} />
          <input className="field mono" style={{ width: 90 }} value={nu.prefix} placeholder="F" aria-label={t('paperPrefix')} onChange={e => setNu({ ...nu, prefix: e.target.value })} />
          <button className="btn" disabled={busy || !nu.name.trim() || !nu.prefix.trim()}>+ {t('asnAddRange')}</button>
        </form>
      )}
    </div>
  )
}
