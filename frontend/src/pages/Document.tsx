import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, fileUrl, type DocDetail, type Tag, type TagSug } from '../api'
import { changed } from '../App'
import { fmtBytes, t } from '../i18n'
import { SuggestChip, TagEditor, WorkflowButtons, fmtDate, toast, typeName } from '../ui'
import { PaymentBox } from './Payment'
import { Preview } from './Stack'

export function DocumentPage() {
  const { id = '' } = useParams()
  const nav = useNavigate()
  const [d, setD] = useState<DocDetail | null>(null)
  const [pool, setPool] = useState<Tag[]>([])
  const [types, setTypes] = useState<{ id: string; name: string; code?: string | null }[]>([])
  const [form, setForm] = useState<Record<string, string>>({})
  const [history, setHistory] = useState<{ id: number; at: string; actor: string; action: string }[]>([])
  const load = async () => {
    const doc = await api.get(id)
    setD(doc)
    setForm({ title: doc.title, correspondent: doc.correspondent ?? '', doc_type: doc.doc_type ?? '', doc_date: doc.doc_date ?? '', amount: doc.amount?.toString() ?? '', due_date: doc.due_date ?? '', asn: doc.asn?.toString() ?? '', note: doc.note ?? '', paper_location: doc.paper_location ?? '', destroy_after: doc.destroy_after ?? '' })
    setHistory((await api.audit(id)).items)
  }
  useEffect(() => { load(); api.tags().then(r => setPool(r.items)); api.docTypes().then(r => setTypes(r.items)).catch(() => {}) }, [id]) // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return null
  const save = async () => {
    const body: Record<string, unknown> = { title: form.title, correspondent: form.correspondent, doc_type: form.doc_type, note: form.note }
    const clear: string[] = []
    for (const k of ['doc_date', 'due_date']) { if (form[k]) body[k] = form[k]; else clear.push(k) }
    if (form.amount) body.amount = Number(form.amount.replace(',', '.')); else clear.push('amount')
    if (form.asn) body.asn = Number(form.asn); else clear.push('asn')
    for (const k of ['paper_location', 'destroy_after']) { if (form[k]) body[k] = form[k]; else clear.push(k) }
    body.clear = clear
    try { setD(await api.update(d.id, body)); toast(t('saved')); changed() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
  }
  const field = (k: string, label: string, type = 'text') => (
    <label className="f">{label}<input className="field" type={type} value={form[k] ?? ''} onChange={e => setForm({ ...form, [k]: e.target.value })} /></label>
  )
  const tagSugs = ((d.suggestions?.tags as TagSug[] | undefined) ?? []).filter(s => !d.tags.some(x => x.name.toLowerCase() === s.name.toLowerCase()))
  const main = d.files.find(f => f.role === 'main')
  return (
    <section>
      <div className="page-head">
        <h1>{d.title}</h1>
        <div className="row">
          {d.status === 'inbox' ? <button className="btn primary" onClick={async () => { setD(await api.file(d.id)); changed() }}>{t('fileIt')}</button> : <span className="chip">{t('filed')}</span>}
          <WorkflowButtons id={d.id} version={d.tags.map(x => x.name).join()} onDone={x => { setD(x); changed() }} />
          {main && <a className="btn" href={fileUrl(main.id, true)}>{t('download')}</a>}
          <button className="btn" onClick={async () => { setD(await api.reread(d.id)); toast(t('saved')) }}>{t('reread')}</button>
          {d.deleted_at
            ? <button className="btn" onClick={async () => { setD(await api.restore(d.id)); changed() }}>{t('restore')}</button>
            : <button className="btn danger" onClick={async () => { await api.trash(d.id); changed(); toast(t('trashToast', d.title), async () => { await api.restore(d.id); changed() }); nav(-1) }}>{t('toTrash')}</button>}
        </div>
      </div>
      <div className="doc">
        <div className="viewer preview" style={{ width: 'auto' }}><Preview doc={d} all /></div>
        <div className="col">
          {(d.tags.some(x => x.name === 'unpaid') || (d.doc_type === 'invoice' && d.amount != null)) && <PaymentBox id={d.id} version={d.tags.map(x => x.name).join() + (d.fields?.transfer_prepared ?? '')} />}
          <div className="card col">
            {field('title', t('title'))}
            <div className="kv">
              {field('correspondent', t('correspondent'))}
              <label className="f">{t('type')}
                <select className="field" value={form.doc_type ?? ''} onChange={e => setForm({ ...form, doc_type: e.target.value })}>
                  <option value="">–</option>
                  {types.map(x => <option key={x.id} value={x.code ?? x.name}>{typeName(x.code, x.name)}</option>)}
                </select>
              </label>
              {field('doc_date', t('date'), 'date')}
              {field('due_date', t('due'), 'date')}
              {field('amount', t('amount'))}
            </div>
            <div className="paper">
              <div className="row small"><b className="grow">📁 {t('paperOriginal')}</b>
                {d.asn == null
                  ? <button className="btn" onClick={async () => { try { setD(await api.assignAsn(d.id)); toast(t('saved')); changed() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }}>{t('paperKeep')}</button>
                  : <a className="btn ghost" href={`/api/v1/paper/labels.pdf?start=${d.asn}&count=1`} target="_blank" rel="noreferrer">🏷 {t('paperLabel')}</a>}
              </div>
              <div className="kv">
                {field('asn', t('asn'), 'number')}
                {field('paper_location', t('paperPlace'))}
                {field('destroy_after', t('paperDestroy'), 'date')}
              </div>
            </div>
            <label className="f">{t('note')}<textarea className="field" value={form.note ?? ''} onChange={e => setForm({ ...form, note: e.target.value })} /></label>
            <div className="row"><button className="btn primary" onClick={save}>{t('save')}</button></div>
          </div>
          <div className="card col">
            <TagEditor tags={d.tags} pool={pool} onAdd={async (n, g) => setD(await api.tag(d.id, [n], [], g))} onRemove={async n => setD(await api.tag(d.id, [], [n]))} />
            {tagSugs.length > 0 && <div className="tag-row"><span className="group">{t('suggestions')}</span>{tagSugs.map((s, i) => <SuggestChip key={s.name} s={s} index={i + 1} onTake={async () => setD(await api.tag(d.id, [s.name], [], s.group))} />)}</div>}
          </div>
          {Object.keys(d.fields ?? {}).filter(k => !k.startsWith('_')).length > 0 && (
            <div className="card"><div className="small muted">{t('fields')}</div>
              {Object.entries(d.fields).filter(([k]) => !k.startsWith('_')).map(([k, v]) => <div key={k} className="row small"><span className="lbl">{k}</span><span className="mono">{String(v)}</span></div>)}
            </div>
          )}
          <div className="card col">
            <div className="small muted">{t('files')}</div>
            <ul className="files" style={{ margin: 0, paddingLeft: 18 }}>
              {d.files.map(f => (
                <li key={f.id}><a href={fileUrl(f.id)} target="_blank" rel="noreferrer">{f.filename}</a> <span className="small muted">· {f.role === 'source' ? t('cameraImage') : t('original')} · {fmtBytes(f.size_bytes)} · <span className="mono">{f.sha256.slice(0, 12)}…</span></span></li>
              ))}
            </ul>
          </div>
          <div className="card col">
            <div className="small muted">{t('text')} {d.text_source ? `· ${t('textSource')}: ${d.text_source}` : ''}</div>
            <div className="textbox">{d.text || t('noText')}</div>
          </div>
          <div className="card col">
            <div className="small muted">{t('history')}</div>
            {history.map(h => <div key={h.id} className="small"><span className="mono">{fmtDate(h.at)}</span> · {h.action} · <span className="muted">{h.actor}</span></div>)}
          </div>
          <Link to="/documents" className="small">← {t('documents')}</Link>
        </div>
      </div>
    </section>
  )
}
