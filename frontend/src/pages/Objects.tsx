// Objects (Kristian 2026-12-12: „Mach Objekte draus. Autos wäre z.B. auch ein Thema“): a property or a vehicle bundles
// its documents by its tag and keeps its costs roughly. The list, and one object with the costs Docs read from its
// documents (to confirm), the costs per year and category as a table and a chart, the documents, and the CSV export.
// No renting, no tenants: programs that do more read objects through the API and MCP.
import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type Cost, type ObjDetail, type ObjKind, type Obj } from '../api'
import { confirmDialog, Dialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { editAmount, fmtAmount, parseAmount } from '../lib/format'
import { saveBlob } from '../lib/http'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { CAT_COLORS, catName, kindName } from '../lib/objects'
import { writableSpaces } from '../lib/space'
import { useMe } from '../lib/session'
import { toast } from '../lib/toast'
import { fmtNumber, t } from '../i18n'

const YEARS_SHOWN = 6

function ObjectForm({ kinds, obj, onClose, onSaved }: { kinds: ObjKind[]; obj?: Obj; onClose: () => void; onSaved: (o: ObjDetail) => void }) {
  const me = useMe()
  const spaces = writableSpaces(me?.spaces)
  const [f, setF] = useState({ name: obj?.name ?? '', kind_id: obj?.kind_id ?? kinds[0]?.id ?? '', space_id: obj?.space_id ?? '', address: obj?.address ?? '',
    plate: obj?.plate ?? '', area: obj?.area != null ? editAmount(obj.area) : '', note: obj?.note ?? '', tag: '' })
  const [busy, run] = useBusy()
  const kind = kinds.find(k => k.id === f.kind_id)
  const area = parseAmount(f.area)
  const save = () => run(async () => {
    const o = await api.saveObject({ id: obj?.id, name: f.name, kind_id: f.kind_id, space_id: obj ? undefined : f.space_id || undefined,
      address: f.address || null, plate: f.plate || null, area: area ?? null, note: f.note || null, tag: obj ? undefined : f.tag || undefined })
    changed('docs'); onSaved(o)
  }, t('saved'))
  return (
    <Dialog label={obj ? t('obEdit') : t('obNew')} onClose={onClose}>
      <form className="col" style={{ gap: 10, minWidth: 'min(460px, 86vw)' }} onSubmit={e => { e.preventDefault(); if (f.name.trim() && !Number.isNaN(area)) save() }}>
        <h2 style={{ margin: 0 }}>{obj ? t('obEdit') : t('obNew')}</h2>
        {!obj && (
          <label className="f">{t('obKind')}
            <select className="field" value={f.kind_id} onChange={e => setF({ ...f, kind_id: e.target.value })}>
              {kinds.map(k => <option key={k.id} value={k.id}>{kindName(k.code, k.name)}</option>)}
            </select>
          </label>
        )}
        <label className="f">{t('obName')}<input className="field" required value={f.name} onChange={e => setF({ ...f, name: e.target.value })}
          placeholder={kind?.reference === 'odometer' ? t('obNameCar') : t('obNameHouse')} /></label>
        {!obj && spaces.length > 1 && (
          <label className="f">{t('obSpace')}
            <select className="field" value={f.space_id} onChange={e => setF({ ...f, space_id: e.target.value })}>
              <option value="">{t('rv3MySpace')}</option>
              {spaces.filter(s => s.access !== 'owner').map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </label>
        )}
        {kind?.reference === 'odometer'
          ? <label className="f">{t('obPlate')}<input className="field mono" value={f.plate} onChange={e => setF({ ...f, plate: e.target.value })} /></label>
          : <label className="f">{t('obAddress')}<input className="field" value={f.address} onChange={e => setF({ ...f, address: e.target.value })} /></label>}
        {kind?.reference === 'area' && (
          <label className="f">{t('obArea')}<input className="field mono" inputMode="decimal" value={f.area} aria-invalid={Number.isNaN(area)} onChange={e => setF({ ...f, area: e.target.value })} /></label>
        )}
        {!obj && <div className="col" style={{ gap: 2 }}><label className="f">{t('obTag')}<input className="field" value={f.tag} placeholder={f.name} aria-describedby="ob-tag-hint" onChange={e => setF({ ...f, tag: e.target.value })} /></label>
          <span id="ob-tag-hint" className="small muted">{t('obTagHint')}</span></div>}
        <label className="f">{t('note')}<textarea className="field" value={f.note} onChange={e => setF({ ...f, note: e.target.value })} /></label>
        <div className="row"><button className="btn primary" disabled={busy || !f.name.trim() || Number.isNaN(area)}>{t('save')}</button>
          <button type="button" className="btn ghost" onClick={onClose}>{t('cancel')}</button></div>
      </form>
    </Dialog>
  )
}

/** Amounts in other currencies, each in its own ("120.00 CHF · 80.00 USD"): never added to the main figure. */
function others(by?: Record<string, number>): string {
  return Object.entries(by ?? {}).map(([c, v]) => fmtAmount(v, c)).join(' · ')
}

function change(now?: number | null, before?: number | null): string {
  if (now == null || before == null || before === 0) return ''
  const p = Math.round((now - before) / before * 100)
  return `${p > 0 ? '+' : ''}${p} %`
}

export function ObjectsPage() {
  usePageTitle(t('obNav'))
  const nav = useNavigate()
  const state = useLoad(async () => {
    const [o, k] = await Promise.all([api.objects(), api.objectKinds()])
    return { objects: o.items, kinds: k.items }
  }, [], ['docs'])
  const [form, setForm] = useState(false)
  const me = useMe()
  const canAdd = writableSpaces(me?.spaces).length > 0
  return (
    <section className="col" style={{ gap: 14 }}>
      <div className="page-head"><h1>{t('obNav')}</h1><div className="row"><HelpLink topic="objects" />
        {canAdd && <button className="btn primary" onClick={() => setForm(true)}>+ {t('obNew')}</button>}</div></div>
      <p className="small muted" style={{ margin: 0, maxWidth: 760 }}>{t('obIntro')}</p>
      <Load state={state}>{({ objects, kinds }) => <>
        {objects.length === 0 && <p className="muted">{t('obNone')}</p>}
        <div className="acc-grid">
          {objects.map(o => (
            <Link key={o.id} to={`/objects/${o.id}`} className="card acc" style={{ textDecoration: 'none' }}>
              <div className="row"><b className="grow ellipsis">{o.name}</b><span className="chip small">{kindName(o.kind, o.kind_name)}</span></div>
              <span className="small muted ellipsis">{o.plate ?? o.address ?? ''}</span>
              <span className="small">{t('obDocs', o.documents)}{o.proposed ? ` · ` : ''}{o.proposed ? <b className="warn-text">{t('obToConfirm', o.proposed)}</b> : null}</span>
              <span className="balance">{o.this_year != null ? fmtAmount(o.this_year, o.currency) : '–'}</span>
              {others(o.this_year_others) && <span className="small warn-text">+ {others(o.this_year_others)}</span>}
              <span className="small muted">{t('obThisYear')}{o.last_year != null || others(o.last_year_others)
                ? ` · ${t('obLastYear')} ${[o.last_year != null ? fmtAmount(o.last_year, o.currency) : '', others(o.last_year_others)].filter(Boolean).join(' + ')}` : ''}</span>
            </Link>
          ))}
        </div>
        {form && <ObjectForm kinds={kinds} onClose={() => setForm(false)} onSaved={o => { setForm(false); nav(`/objects/${o.id}`) }} />}
      </>}</Load>
    </section>
  )
}

function CostEditor({ c, kind, readOnly, onSaved }: { c: Cost; kind?: ObjKind; readOnly: boolean; onSaved: () => void }) {
  const [f, setF] = useState({ amount: editAmount(c.amount), period_from: c.period_from ?? '', period_to: c.period_to ?? '', category: c.category ?? '',
    odometer: c.odometer != null ? String(c.odometer) : '' })
  const [busy, run] = useBusy()
  const amount = parseAmount(f.amount)
  const odo = f.odometer.replace(/\D/g, '')
  const save = (state?: string) => run(async () => {
    const clear = [...(amount === null ? ['amount'] : []), ...(odo === '' ? ['odometer'] : [])]
    await api.saveCost(c.id, { state, amount: amount ?? undefined, period_from: f.period_from || undefined, period_to: f.period_to || undefined,
      category: f.category || undefined, odometer: odo ? Number(odo) : undefined, clear })
    changed('docs'); onSaved()
  }, t('saved'))
  const why = c.suggested?.category
  return (
    <div className={`cost-row ${c.state}`}>
      <div className="row small"><Link to={`/documents/${c.document_id}`} className="grow break"><b>{c.title}</b></Link>
        {c.doc_date && <span className="muted">{fmtDate(c.doc_date)}</span>}
        <span className="chip small">{t(c.state === 'proposed' ? 'obStateProposed' : c.state === 'confirmed' ? 'obStateConfirmed' : 'obStateIgnored')}</span></div>
      <fieldset disabled={readOnly || busy} className="col plain" style={{ gap: 6 }}>
        <div className="row">
          <input className="field mono" inputMode="decimal" aria-label={t('amount')} placeholder={t('amount')} value={f.amount} aria-invalid={Number.isNaN(amount)} onChange={e => setF({ ...f, amount: e.target.value })} />
          <select className="field" aria-label={t('obCategory')} value={f.category} onChange={e => setF({ ...f, category: e.target.value })}>
            <option value="">{t('obCategory')} …</option>
            {kind?.categories.map(x => <option key={x.key} value={x.key}>{catName(kind, x.key)}</option>)}
          </select>
          <input className="field" type="date" aria-label={t('obFrom')} title={t('obFrom')} value={f.period_from} onChange={e => setF({ ...f, period_from: e.target.value })} />
          <input className="field" type="date" aria-label={t('obTo')} title={t('obTo')} value={f.period_to} onChange={e => setF({ ...f, period_to: e.target.value })} />
          {kind?.reference === 'odometer' && <input className="field mono" inputMode="numeric" aria-label={t('obOdometer')} placeholder={t('obOdometer')} value={f.odometer} onChange={e => setF({ ...f, odometer: e.target.value })} />}
        </div>
        {why && c.state === 'proposed' && <span className="small muted">{t(why.by === 'learned' ? 'obWhyLearned' : why.by === 'rule' ? 'obWhyRule' : 'obWhyName', catName(kind, why.key))}{why.words.length ? `: ${why.words.join(', ')}` : ''}</span>}
        {!readOnly && <div className="row">
          {c.state !== 'confirmed'
            ? <button type="button" className="btn sm primary" disabled={Number.isNaN(amount) || amount === null || !f.category} onClick={() => save('confirmed')}>✓ {t('obConfirm')}</button>
            : <button type="button" className="btn sm" disabled={Number.isNaN(amount)} onClick={() => save()}>{t('save')}</button>}
          {c.state !== 'ignored' && <button type="button" className="btn sm ghost" onClick={() => save('ignored')}>{t('obIgnore')}</button>}
          {c.state === 'ignored' && <button type="button" className="btn sm ghost" onClick={() => save('proposed')}>{t('obReopen')}</button>}
        </div>}
      </fieldset>
    </div>
  )
}

function CostChart({ d, kind }: { d: ObjDetail; kind?: ObjKind }) {
  const tbl = d.table
  const years = [...tbl.years].slice(0, YEARS_SHOWN).reverse()
  const max = Math.max(1, ...years.map(y => tbl.totals[y] ?? 0))
  const color = (k: string) => CAT_COLORS[tbl.categories.indexOf(k) % CAT_COLORS.length]
  return (
    <div className="col" style={{ gap: 6 }} role="img" aria-label={t('obChart')}>
      <div className="cost-bars">
        {years.map(y => (
          <div key={y} className="bar" style={{ height: `${Math.max(2, (tbl.totals[y] ?? 0) / max * 100)}%` }} title={`${y}: ${fmtAmount(tbl.totals[y], tbl.currency)}`}>
            {tbl.categories.filter(k => tbl.values[y]?.[k]).map(k => (
              <span key={k} style={{ background: color(k), height: `${(tbl.values[y][k] / (tbl.totals[y] || 1)) * 100}%` }} title={`${catName(kind, k)}: ${fmtAmount(tbl.values[y][k], tbl.currency)}`} />
            ))}
          </div>
        ))}
      </div>
      <div className="cost-bars-x small muted">{years.map(y => <span key={y}>{y}</span>)}</div>
      <div className="legend small">{tbl.categories.map(k => <span key={k}><i style={{ background: color(k) }} />{catName(kind, k)}</span>)}</div>
    </div>
  )
}

function CostTable({ d, kind }: { d: ObjDetail; kind?: ObjKind }) {
  const tbl = d.table
  const years = tbl.years.slice(0, YEARS_SHOWN)
  const cur = tbl.currency ?? undefined
  const other = Object.entries(tbl.others ?? {})
  return (
    <div className="table-wrap">
      <table className="data-table small">
        <thead><tr><th>{t('obCategory')}</th>{years.map(y => <th key={y} className="num">{y}</th>)}</tr></thead>
        <tbody>
          {tbl.categories.map(k => <tr key={k}><td>{catName(kind, k)}</td>{years.map(y => <td key={y} className="num">{tbl.values[y]?.[k] ? fmtAmount(tbl.values[y][k], cur) : ''}</td>)}</tr>)}
          <tr className="sum"><td>{t('obTotal')}{other.length > 0 && cur ? ` ${cur}` : ''}</td>{years.map(y => <td key={y} className="num">{fmtAmount(tbl.totals[y], cur)}</td>)}</tr>
          {other.map(([c, by]) => <tr key={c} className="sum"><td>{t('obTotal')} {c}</td>{years.map(y => <td key={y} className="num">{fmtAmount(by[y], c)}</td>)}</tr>)}
          <tr><td className="muted">{t('obVsLastYear')}</td>{years.map((y, i) => <td key={y} className="num muted">{change(tbl.totals[y], tbl.totals[years[i + 1]] ?? tbl.totals[y - 1])}</td>)}</tr>
          {Object.keys(tbl.per_unit).length > 0 && <tr><td>{t(d.reference === 'area' ? 'obPerM2' : 'obPer100km')}</td>{years.map(y => <td key={y} className="num">{tbl.per_unit[y] != null ? fmtAmount(tbl.per_unit[y], cur) : ''}</td>)}</tr>}
          {Object.keys(tbl.km).length > 0 && <tr><td>{t('obKm')}</td>{years.map(y => <td key={y} className="num">{tbl.km[y] != null ? fmtNumber(tbl.km[y], 0) : ''}</td>)}</tr>}
        </tbody>
      </table>
      {other.length > 0 && <div className="small warn-text">{t('obMixedCurrencies', cur ?? '–')}</div>}
    </div>
  )
}

export function ObjectPage() {
  const { id = '' } = useParams()
  const nav = useNavigate()
  const state = useLoad(async () => {
    const [o, k] = await Promise.all([api.object(id), api.objectKinds()])
    return { o, kinds: k.items }
  }, [id], ['docs'])
  usePageTitle(state.data?.o.name ?? t('obNav'))
  const [edit, setEdit] = useState(false)
  const [all, setAll] = useState(false)
  const [busy, run] = useBusy()
  const kind = useMemo(() => state.data?.kinds.find(k => k.id === state.data?.o.kind_id), [state.data])
  const download = (detail: boolean) => run(async () => {
    const r = await api.exportObject(id, detail)
    saveBlob(new Blob(['﻿' + r.csv], { type: 'text/csv;charset=utf-8' }), r.filename)
  })
  const remove = (o: ObjDetail) => run(async () => {
    if (!(await confirmDialog(t('obDeleteQ', o.name), { text: t('obDeleteHint'), ok: t('remove'), danger: true }))) return
    await api.deleteObject(o.id); toast(t('obDeleted', o.name)); nav('/objects')
  })
  return (
    <section className="col" style={{ gap: 14 }}>
      <Load state={state}>{({ o, kinds }) => {
        const open = o.costs.filter(c => c.state === 'proposed')
        const done = o.costs.filter(c => c.state !== 'proposed')
        return <>
          <div className="page-head">
            <h1>{o.name}</h1>
            <div className="row">
              <span className="chip">{kindName(o.kind, o.kind_name)}</span>
              {o.tag && <Link className="btn" to={`/documents?tag=${encodeURIComponent(o.tag)}`}>🏷 {o.tag}</Link>}
              <button className="btn" disabled={busy} onClick={() => download(false)}>⤓ {t('obExportTable')}</button>
              <button className="btn" disabled={busy} onClick={() => download(true)}>⤓ {t('obExportCosts')}</button>
              {o.writable && <button className="btn" onClick={() => setEdit(true)}>{t('obEdit')}</button>}
              {o.writable && <button className="btn danger" disabled={busy} onClick={() => remove(o)}>{t('remove')}</button>}
              <HelpLink topic="objects" />
            </div>
          </div>
          <div className="small muted">{[o.plate, o.address, o.area != null ? `${fmtNumber(o.area, o.area % 1 ? 2 : 0)} m²` : null].filter(Boolean).join(' · ')}{o.note ? ` · ${o.note}` : ''}</div>
          {o.documents === 0 && <div className="card small">{t('obNoDocs', o.tag ?? '')}</div>}
          {open.length > 0 && (
            <div className="card col" style={{ gap: 8 }}>
              <b>{t('obToConfirm', open.length)}</b>
              <span className="small muted">{t('obToConfirmHint')}</span>
              {open.map(c => <CostEditor key={c.id + c.state} c={c} kind={kind} readOnly={!o.writable} onSaved={state.reload} />)}
            </div>
          )}
          {o.table.years.length > 0 && (
            <div className="card col" style={{ gap: 12 }}>
              <b>{t('obCosts')}</b>
              <CostChart d={o} kind={kind} />
              <CostTable d={o} kind={kind} />
              {o.reference === 'area' && o.area == null && <span className="small muted">{t('obAreaMissing')}</span>}
              {o.reference === 'odometer' && Object.keys(o.table.km).length === 0 && <span className="small muted">{t('obKmMissing')}</span>}
            </div>
          )}
          {done.length > 0 && (
            <div className="card col" style={{ gap: 8 }}>
              <div className="row"><b className="grow">{t('obDocuments')}</b>
                <button className="btn sm ghost" aria-expanded={all} onClick={() => setAll(!all)}>{all ? t('obHide') : t('obShowAll', done.length)}</button></div>
              {(all ? done : done.slice(0, 8)).map(c => all
                ? <CostEditor key={c.id + c.state} c={c} kind={kind} readOnly={!o.writable} onSaved={state.reload} />
                : <div key={c.id} className="row small"><Link to={`/documents/${c.document_id}`} className="grow break">{c.title}</Link>
                    <span className="muted">{c.state === 'ignored' ? t('obStateIgnored') : catName(kind, c.category)}</span>
                    <span className="mono">{fmtAmount(c.amount, c.currency)}</span></div>)}
            </div>
          )}
          {edit && <ObjectForm kinds={kinds} obj={o} onClose={() => setEdit(false)} onSaved={() => { setEdit(false); state.reload() }} />}
        </>
      }}</Load>
      <Link to="/objects" className="small">← {t('obNav')}</Link>
    </section>
  )
}
