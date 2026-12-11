import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { t } from '../i18n'

export function AskPage() {
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState<Awaited<ReturnType<typeof api.ask>> | null>(null)
  return (
    <section className="col" style={{ maxWidth: 860 }}>
      <div className="page-head"><h1>{t('ask')}</h1></div>
      <form className="row" onSubmit={async e => { e.preventDefault(); if (!q.trim()) return; setBusy(true); try { setRes(await api.ask(q)) } finally { setBusy(false) } }}>
        <input className="field grow" style={{ height: 44 }} value={q} placeholder={t('askPlaceholder')} onChange={e => setQ(e.target.value)} aria-label={t('ask')} />
        <button className="btn primary big" disabled={busy}>{busy ? t('processing') : t('askButton')}</button>
      </form>
      {res && (
        <div className="card col">
          {res.answer ? <div className="answer">{res.answer}</div> : <div className="muted">{res.model ? '' : t('noModel')}</div>}
          {res.sources.length > 0 && <div className="small muted">{t('sources')}</div>}
          {res.sources.map(s => (
            <div key={s.id} className="small"><b>[{s.n}]</b> <Link to={`/documents/${s.id}`}>{s.title}</Link>{s.snippet && <span className="muted"> — {s.snippet}</span>}</div>
          ))}
        </div>
      )}
    </section>
  )
}
