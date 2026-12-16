// Filling in a PDF form (pdfforms.py): one input per field, in the form's order; Docs writes the values into a copy that
// becomes the document's next version – the empty form stays as the version before.
import { useEffect, useRef, useState } from 'react'
import { api, pageUrl, type DocDetail, type FormField, type PdfForm } from '../api'
import { pagePx } from '../lib/stack'
import { t } from '../i18n'
import { changed } from '../lib/events'
import { useBusy } from '../lib/hooks'
import { toast } from '../lib/toast'
import { Dialog, closeAsking } from './Dialog'
import { ErrorBox } from './Load'

type Val = string | boolean

function Input({ f, v, set }: { f: FormField; v: Val; set: (v: Val) => void }) {
  const id = `ff-${f.name}`
  if (f.readonly) return <div className="col" style={{ gap: 2 }}><span className="small">{f.label}</span>
    <span className="small muted">{f.type === 'signature' ? t('ffSignature') : `${f.value || '–'} · ${t('ffReadonly')}`}</span></div>
  if (f.type === 'checkbox') return <label className="check"><input type="checkbox" checked={v === true} onChange={e => set(e.target.checked)} />{f.label}</label>
  if (f.type === 'radio') return (
    <fieldset className="col" style={{ gap: 4 }}><legend className="small">{f.label}</legend>
      {[...f.options, ''].map((o, i) => <label key={o} className="row small radio-row"><input type="radio" name={id} checked={v === o} onChange={() => set(o)} /> {o ? f.option_labels?.[i] || o : t('ffNone')}</label>)}
    </fieldset>)
  if (f.type === 'choice' && !f.combo) return (
    <label className="f">{f.label}<select className="field" value={String(v)} onChange={e => set(e.target.value)}>
      <option value="">–</option>{f.options.map((o, i) => <option key={o} value={o}>{f.option_labels?.[i] || o}</option>)}</select></label>)
  return (
    <label className="f">{f.label}
      {f.multiline ? <textarea className="field" rows={3} maxLength={f.max_len ?? undefined} value={String(v)} onChange={e => set(e.target.value)} />
        : <input className="field" maxLength={f.max_len ?? undefined} value={String(v)} list={f.type === 'choice' ? `${id}-l` : undefined} onChange={e => set(e.target.value)} />}
      {f.type === 'choice' && <datalist id={`${id}-l`}>{f.options.map((o, i) => <option key={o} value={o} label={f.option_labels?.[i] || undefined} />)}</datalist>}
    </label>)
}

/** The page with the form's fields marked: the focused one stands out; a click on a mark goes to its input. */
function PageView({ docId, page, pages, setPage, fields, focus, vals, pick }: {
  docId: string; page: number; pages: number[]; setPage: (n: number) => void; fields: FormField[]; focus: string; vals: Record<string, Val>
  pick: (name: string) => void
}) {
  const at = pages.indexOf(page)
  const sheet = useRef<HTMLDivElement>(null)
  useEffect(() => { sheet.current?.querySelector('.form-box.on')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }) }, [focus, page])
  return (
    <div className="col form-page" data-testid="form-page">
      {pages.length > 1 && <div className="row small" style={{ justifyContent: 'center', flexWrap: 'nowrap' }}>
        <button type="button" className="btn sm" disabled={at <= 0} onClick={() => setPage(pages[at - 1])} aria-label={t('ffPrevPage')}>‹</button>
        <span>{t('pbPage', page)}</span>
        <button type="button" className="btn sm" disabled={at >= pages.length - 1} onClick={() => setPage(pages[at + 1])} aria-label={t('ffNextPage')}>›</button>
      </div>}
      <div className="form-sheet" ref={sheet}><div className="form-canvas">
        <img src={pageUrl(docId, page, pagePx(560))} alt={t('pbPage', page)} draggable={false} />
        {fields.flatMap(f => (f.boxes ?? []).filter(b => b.page === page).map((b, i) => {
          const on = f.type === 'checkbox' ? vals[f.name] === true : f.type === 'radio' ? !!b.state && vals[f.name] === b.state : false
          return <button key={`${f.name}:${i}`} type="button" tabIndex={-1} aria-hidden="true" title={f.label}
            className={`form-box${f.name === focus ? ' on' : ''}${on ? ' set' : ''}${f.readonly ? ' ro' : ''}`}
            style={{ left: `${b.rect[0] * 100}%`, top: `${b.rect[1] * 100}%`, width: `${b.rect[2] * 100}%`, height: `${b.rect[3] * 100}%` }}
            onClick={() => pick(f.name)} />
        }))}
      </div></div>
    </div>
  )
}

const start = (f: FormField): Val => f.type === 'checkbox' ? !!f.value : f.value

export function FormDialog({ d, onClose, onDone }: { d: DocDetail; onClose: () => void; onDone: (x: DocDetail) => void }) {
  const [form, setForm] = useState<PdfForm | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [vals, setVals] = useState<Record<string, Val>>({})
  const [busy, run] = useBusy()
  useEffect(() => { api.form(d.id).then(x => { setForm(x); setVals(Object.fromEntries(x.fields.map(f => [f.name, start(f)]))) }, setError) }, [d.id])
  const changes = form ? Object.fromEntries(form.fields.filter(f => !f.readonly && vals[f.name] !== start(f)).map(f => [f.name, vals[f.name]])) : {}
  const n = Object.keys(changes).length
  const pageList = [...new Set((form?.fields ?? []).flatMap(f => (f.boxes ?? []).map(b => b.page)))].sort((a, b) => a - b)
  const pages = new Set(form?.fields.map(f => f.page).filter(Boolean)).size  // fields on several pages: grouped by page
  const [focus, setFocus] = useState('')
  const [page, setPage] = useState(0)
  const shownPage = page || pageList[0] || 0
  const fieldsBox = useRef<HTMLDivElement>(null)
  const pick = (name: string) => {  // a mark on the page: to its input
    const el = fieldsBox.current?.querySelector<HTMLElement>(`[data-field="${CSS.escape(name)}"] input, [data-field="${CSS.escape(name)}"] select, [data-field="${CSS.escape(name)}"] textarea`)
    el?.scrollIntoView({ block: 'nearest' }); el?.focus()
    setFocus(name)
  }
  const focused = (name: string) => {
    setFocus(name)
    const f = form?.fields.find(x => x.name === name)
    const p = f?.boxes?.[0]?.page
    if (p && p !== shownPage) setPage(p)
  }
  const save = () => run(async () => {
    const x = await api.formFill(d.id, changes)
    changed('docs')
    onDone(x)
    onClose()
    toast(t('ffDone', form!.version + 1, form!.version))
  })
  return (
    <Dialog label={t('ffTitle')} onClose={onClose} className={`form-dlg${pageList.length ? ' wide' : ''}`} dirty={n > 0}>
      <form className="col" onSubmit={e => { e.preventDefault(); if (n) save() }}>
        <h2 style={{ margin: 0 }}>{t('ffTitle')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('ffHint')}</p>
        {error ? <ErrorBox error={error} /> : !form ? <p className="muted loading" role="status">{t('loading')}</p> : <>
          {form.xfa && <p className="small warn-text" style={{ margin: 0 }}>{t('ffXfa')}</p>}
          {form.fields.some(f => f.signed) && <p className="small warn-text" style={{ margin: 0 }} data-testid="form-signed">{t('ffSigned')}</p>}
          <div className={`form-layout${shownPage ? ' with-page' : ''}`}>
          {shownPage > 0 && <PageView docId={d.id} page={shownPage} pages={pageList} setPage={setPage} fields={form.fields} focus={focus} vals={vals} pick={pick} />}
          <div className="col form-fields" data-testid="form-fields" ref={fieldsBox}>
            {form.fields.map((f, i) => <div key={f.name} className="col" style={{ gap: 4 }} data-field={f.name}
              onFocus={() => focused(f.name)} onMouseEnter={() => setFocus(f.name)}>
              {pages > 1 && f.page && f.page !== form.fields[i - 1]?.page && <b className="small muted">{t('pbPage', f.page)}</b>}
              <Input f={f} v={vals[f.name] ?? ''} set={v => setVals(x => ({ ...x, [f.name]: v }))} />
            </div>)}
          </div>
          </div>
        </>}
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={() => void closeAsking(n > 0, onClose)}>{t('cancel')}</button>
          <button className="btn primary" disabled={busy || !n}>{t('ffSave', n)}</button>
        </div>
      </form>
    </Dialog>
  )
}
