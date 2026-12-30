// Deadlines and appointments found in a document (deadlines.py): notice, objection, expiry, appointment. Each open one
// is a proposal: one click makes a reminder some days before (to the people in "To"; empty: me) and puts it into the
// calendar feed; × dismisses it (it is not proposed again). "Search again" reads the text by rules, "with AI" asks the
// model too. Used on the document page and, compact, in the stack's details.
import { useEffect, useState } from 'react'
import { api, type Deadline, type DeadlineJob, type Target } from '../api'
import { useBusy } from '../lib/hooks'
import { useMe } from '../lib/session'
import { targetLabel, useTargets } from '../lib/recipients'
import { toast } from '../lib/toast'
import { fmtDate, t, type Key } from '../i18n'
import { RecipientsField } from './Recipients'

const KIND: Record<Deadline['kind'], Key> = { notice: 'dl_notice', objection: 'dl_objection', expiry: 'dl_expiry', appointment: 'dl_appointment', other: 'dl_other' }

export function DeadlineList({ docId, spaceId, items, readOnly, compact, onChange }: {
  docId: string; spaceId?: string | null; items: Deadline[]; readOnly: boolean; compact?: boolean; onChange: (items: Deadline[]) => void
}) {
  const [to, setTo] = useState<Target[]>([])
  const [showTo, setShowTo] = useState(false)
  const targets = useTargets(spaceId)
  const [busy, run] = useBusy()
  const ai = !!useMe()?.suggest_ready
  const reload = async () => onChange((await api.deadlines({ document_id: docId })).items)
  const scan = (useAi: boolean) => run(async () => { onChange((await api.scanDeadlines(docId, useAi)).items) }, t('dlScanned'))
  if ((compact || readOnly) && !items.length) return null
  return (
    <div className={compact ? 'col dl-list compact' : 'card col dl-list'} data-testid="deadlines">
      <div className="row"><span className="small muted grow">{t('dlTitle')}</span>
        {!readOnly && !compact && <button type="button" className="btn sm ghost" disabled={busy} onClick={() => scan(false)} title={t('dlScanHint')}>{t('dlScan')}</button>}
        {!readOnly && !compact && ai && <button type="button" className="btn sm ghost" disabled={busy} onClick={() => scan(true)} title={t('dlScanAiHint')}>✦ {t('dlScanAi')}</button>}
      </div>
      {!items.length && <p className="small muted" style={{ margin: 0 }}>{t('dlNone')}</p>}
      {items.map(x => (
        <div key={x.id} className="col dl-item" data-testid="deadline">
          <div className="row small dl-row">
            <span className="chip mini">{t(KIND[x.kind] ?? 'dl_other')}</span>
            <span className="mono">{fmtDate(x.day)}{x.time ? ` ${x.time}` : ''}</span>
            <span className={x.check === 'found' ? 'ok' : 'chk'}>{x.check === 'found' ? `✓ ${t('found')}` : `? ${t('check')}`}{x.source === 'llm' ? ' · ✦' : ''}</span>
            <span className="row dl-acts">
            {x.status === 'accepted'
              ? <span className="chip status" title={t('dlAcceptedHint')}>⏰ {fmtDate(x.remind_on)}</span>
              : !readOnly && <button type="button" className="btn sm" disabled={busy} title={t('dlRemindHint', fmtDate(x.remind_on))}
                  onClick={() => run(async () => { await api.acceptDeadline(x.id, { to }); await reload(); toast(t('dlReminded', fmtDate(x.remind_on))) })}>⏰ {t('dlRemind')}</button>}
            {!readOnly && <button type="button" className="btn icon ghost danger sm" disabled={busy} aria-label={`${t('dlDismiss')}: ${t(KIND[x.kind] ?? 'dl_other')} ${fmtDate(x.day)}`} title={t('dlDismiss')}
              onClick={() => run(async () => { await api.dismissDeadline(x.id); await reload() })}>×</button>}
            </span>
          </div>
          {!compact && x.text && <div className="small muted ellipsis dl-text" title={x.text}>„{x.text}“</div>}
        </div>
      ))}
      {!readOnly && items.some(x => x.status === 'open') && (showTo
        ? <RecipientsField value={to} onChange={setTo} targets={targets.data} emptyLabel={t('rmMeDefault')} />
        : <button type="button" className="btn sm ghost dl-to" onClick={() => setShowTo(true)}>{t('rmTo')}: {to.length ? to.map(x => targetLabel(x, targets.data)).join(', ') : t('rmMeDefault')}</button>)}
    </div>
  )
}

/** Settings › Reminders: look for deadlines in the documents that are already there (rules; the model when ticked), in
 *  the background with progress (deadline.backfill). */
export function DeadlineBackfill() {
  const [job, setJob] = useState<DeadlineJob | null>(null)
  const [useAi, setUseAi] = useState(false)
  const [busy, run] = useBusy()
  const ai = !!useMe()?.suggest_ready
  useEffect(() => {
    let on = true
    api.deadlineBackfillStatus().then(j => { if (on) setJob(j) }).catch(() => undefined)
    return () => { on = false }
  }, [])
  const running = job?.status === 'running'
  useEffect(() => {
    if (!running) return
    const h = window.setInterval(() => { api.deadlineBackfillStatus().then(setJob).catch(() => undefined) }, 1500)
    return () => window.clearInterval(h)
  }, [running])
  return (
    <div className="col" data-testid="deadline-backfill">
      <h2>{t('dlBackfill')}</h2>
      <p className="small muted" style={{ margin: 0 }}>{t('dlBackfillHint')}</p>
      <div className="row btn-row">
        {ai && <label className="row small"><input type="checkbox" checked={useAi} disabled={running} onChange={e => setUseAi(e.target.checked)} />✦ {t('dlBackfillAi')}</label>}
        <button type="button" className="btn" disabled={busy || running} onClick={() => run(async () => setJob(await api.deadlineBackfill(useAi && ai)))}>{t('dlBackfillRun')}</button>
        {job && job.status !== 'idle' && <span className="small muted" role="status">{t(running ? 'dlBackfillRunning' : job.status === 'failed' ? 'dlBackfillFailed' : 'dlBackfillDone', job.done, job.total, job.found)}</span>}
      </div>
    </div>
  )
}
