import { useEffect, useState } from 'react'
import { api, type DocSummary, type Proposal } from '../api'
import { changed } from '../App'
import { t } from '../i18n'
import { fmtAmount, fmtDate, toast, WorkflowButtons } from '../ui'
import { Link } from 'react-router-dom'
import { GiroCode } from './Payment'

export function TasksPage() {
  const [tasks, setTasks] = useState<DocSummary[]>([])
  const [props, setProps] = useState<Proposal[]>([])
  const [qr, setQr] = useState<string | null>(null)
  const load = async () => { setTasks((await api.tasks()).items); setProps((await api.proposals()).items) }
  useEffect(() => { load() }, [])
  const today = new Date().toISOString().slice(0, 10)
  return (
    <section className="col" style={{ gap: 20 }}>
      <div className="page-head"><h1>{t('tasks')}</h1></div>
      {tasks.length === 0 && <p className="muted">{t('tasksEmpty')}</p>}
      {tasks.map(d => (<div key={d.id} className="col" style={{ gap: 0 }}>
        <div className="card row">
          <span className={`mono ${d.due_date && d.due_date <= today ? 'warn' : 'muted'}`} style={{ width: 96 }}>{fmtDate(d.due_date) || '—'}</span>
          <Link to={`/documents/${d.id}`} className="grow" style={{ color: 'inherit', fontWeight: 600 }}>{d.title}</Link>
          <span className="muted small">{[d.correspondent, fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ')}</span>
          {d.tags.some(x => x.name === 'unpaid') && <button className="btn ghost" onClick={() => setQr(qr === d.id ? null : d.id)} title={t('bankQr')}>▦ QR</button>}
          <WorkflowButtons id={d.id} onDone={() => { load(); changed() }} />
          <button className="btn" onClick={async () => { await api.tag(d.id, ['done']); toast(`${t('done')}: ${d.title}`, async () => { await api.tag(d.id, ['todo'], ['done']); load(); changed() }); load(); changed() }}>✓ {t('done')}</button>
        </div>
        {qr === d.id && <div className="card"><GiroCode id={d.id} /></div>}
      </div>))}
      {props.length > 0 && (
        <div className="col">
          <h2>{t('proposals')}</h2>
          {props.map(p => (
            <div key={p.id} className="card row">
              <span className="mono small">{p.command}</span>
              <span className="grow small muted">{JSON.stringify(p.payload)} · {p.actor}</span>
              <button className="btn primary" onClick={async () => { await api.decide(p.id, true); load(); changed() }}>{t('accept')}</button>
              <button className="btn" onClick={async () => { await api.decide(p.id, false); load(); changed() }}>{t('reject')}</button>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
