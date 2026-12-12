// On a document: its reminders (when, what, to whom, sent or open) and a small form for a new one with the "To" field,
// plus the links between a letter and the replies to it.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Target } from '../api'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, useHidden } from '../lib/toast'
import { fmtDate, t } from '../i18n'
import { targetLabel, useTargets } from '../lib/recipients'
import { RecipientsField } from './Recipients'

export function DocReminders({ id, spaceId, due }: { id: string; spaceId?: string | null; due?: string | null }) {
  const list = useLoad(async () => (await api.reminders({ document_id: id })).items, [id])
  const targets = useTargets(spaceId)
  const hidden = useHidden()
  const [nu, setNu] = useState<{ day: string; message: string; to: Target[] } | null>(null)
  const [busy, run] = useBusy()
  const items = (list.data ?? []).filter(r => !hidden.has(`rem:${r.id}`))
  return (
    <div className="card col">
      <div className="row"><span className="small muted grow">{t('rmReminders')}</span>
        {!nu && <button className="btn sm" onClick={() => setNu({ day: due ?? new Date(Date.now() + 7 * 86400_000).toISOString().slice(0, 10), message: '', to: [] })}>⏰ {t('rmNew')}</button>}
      </div>
      {items.map(r => (
        <div key={r.id} className="row small list-row">
          <span className="mono">{fmtDate(r.day)}{r.hour !== 8 ? ` ${String(r.hour).padStart(2, '0')}:00` : ''}</span>
          <span className="grow">{r.message || '–'} <span className="muted">→ {r.to.length ? r.to.map(x => targetLabel(x, targets.data)).join(', ') : (r.created_by_name ?? t('rmCreator'))}</span></span>
          {r.sent_at ? <span className="chip">{t('rmSent', r.told ?? 0)}</span> : <span className="chip status">{t('rmOpen')}</span>}
          <button className="btn ghost danger sm" aria-label={`${t('remove')}: ${t('rmReminders')} ${fmtDate(r.day)}`} title={t('remove')}
            onClick={() => afterUndo(t('rmRemovedToast'), `rem:${r.id}`, async () => { await api.deleteReminder(r.id); list.reload() })}>×</button>
        </div>
      ))}
      {nu && (
        <form className="col" style={{ gap: 6 }} onSubmit={e => { e.preventDefault(); run(async () => { await api.saveReminder({ document_id: id, day: nu.day, message: nu.message, to: nu.to }); setNu(null); list.reload() }, t('saved')) }}>
          <div className="row">
            <input className="field" type="date" required value={nu.day} onChange={e => setNu({ ...nu, day: e.target.value })} aria-label={t('rmDay')} />
            <input className="field grow" style={{ minWidth: 160 }} value={nu.message} placeholder={t('message')} onChange={e => setNu({ ...nu, message: e.target.value })} aria-label={t('message')} />
          </div>
          <RecipientsField value={nu.to} onChange={to => setNu({ ...nu, to })} targets={targets.data} emptyLabel={t('rmMeDefault')} />
          <div className="row"><button className="btn primary sm" disabled={busy || !nu.day}>{t('save')}</button><button type="button" className="btn ghost sm" onClick={() => setNu(null)}>{t('cancel')}</button></div>
        </form>
      )}
    </div>
  )
}

/** "Reply to …" on a reply, "Replies" on a letter. */
export function DocLinks({ id }: { id: string }) {
  const links = useLoad(async () => (await api.links(id)).items, [id])
  const items = links.data ?? []
  if (!items.length) return null
  const to = items.filter(x => x.kind === 'reply_to'), replies = items.filter(x => x.kind === 'reply')
  return (
    <div className="card col">
      {to.length > 0 && <div className="small"><span className="muted">{t('rpReplyTo')}: </span>{to.map(x => <Link key={x.id} to={`/documents/${x.id}`}>{x.title}</Link>)}</div>}
      {replies.length > 0 && <div className="small"><span className="muted">{t('rpReplies')}: </span>{replies.map((x, i) => <span key={x.id}>{i ? ', ' : ''}<Link to={`/documents/${x.id}`}>{x.title}</Link>{x.doc_date ? ` (${fmtDate(x.doc_date)})` : ''}</span>)}</div>}
    </div>
  )
}
