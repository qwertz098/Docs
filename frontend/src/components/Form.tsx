// Filling in a PDF form (pdfforms.py): one input per field, in the form's order; Docs writes the values into a copy that
// becomes the document's next version – the empty form stays as the version before.
import { useEffect, useState } from 'react'
import { api, type DocDetail, type FormField, type PdfForm } from '../api'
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
      {[...f.options, ''].map(o => <label key={o} className="row small radio-row"><input type="radio" name={id} checked={v === o} onChange={() => set(o)} /> {o || t('ffNone')}</label>)}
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

const start = (f: FormField): Val => f.type === 'checkbox' ? !!f.value : f.value

export function FormDialog({ d, onClose, onDone }: { d: DocDetail; onClose: () => void; onDone: (x: DocDetail) => void }) {
  const [form, setForm] = useState<PdfForm | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [vals, setVals] = useState<Record<string, Val>>({})
  const [busy, run] = useBusy()
  useEffect(() => { api.form(d.id).then(x => { setForm(x); setVals(Object.fromEntries(x.fields.map(f => [f.name, start(f)]))) }, setError) }, [d.id])
  const changes = form ? Object.fromEntries(form.fields.filter(f => !f.readonly && vals[f.name] !== start(f)).map(f => [f.name, vals[f.name]])) : {}
  const n = Object.keys(changes).length
  const pages = new Set(form?.fields.map(f => f.page).filter(Boolean)).size  // fields on several pages: grouped by page
  const save = () => run(async () => {
    const x = await api.formFill(d.id, changes)
    changed('docs')
    onDone(x)
    onClose()
    toast(t('ffDone', form!.version + 1, form!.version))
  })
  return (
    <Dialog label={t('ffTitle')} onClose={onClose} className="form-dlg" dirty={n > 0}>
      <form className="col" onSubmit={e => { e.preventDefault(); if (n) save() }}>
        <h2 style={{ margin: 0 }}>{t('ffTitle')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('ffHint')}</p>
        {error ? <ErrorBox error={error} /> : !form ? <p className="muted loading" role="status">{t('loading')}</p> : <>
          {form.xfa && <p className="small warn-text" style={{ margin: 0 }}>{t('ffXfa')}</p>}
          {form.fields.some(f => f.signed) && <p className="small warn-text" style={{ margin: 0 }} data-testid="form-signed">{t('ffSigned')}</p>}
          <div className="col form-fields" data-testid="form-fields">
            {form.fields.map((f, i) => <div key={f.name} className="col" style={{ gap: 4 }}>
              {pages > 1 && f.page && f.page !== form.fields[i - 1]?.page && <b className="small muted">{t('pbPage', f.page)}</b>}
              <Input f={f} v={vals[f.name] ?? ''} set={v => setVals(x => ({ ...x, [f.name]: v }))} />
            </div>)}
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
