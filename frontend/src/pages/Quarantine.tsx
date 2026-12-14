// Administration › Quarantine: files that were held back (virus scan, sandbox, check failed). Release puts one on the
// stack of the person it came from (after a second look); Discard removes it for good after the undo time. A file of the
// ERP shows only as "file of the ERP" (no name, no reference): only the ERP releases it, a person may discard it.
import { useNavigate } from 'react-router-dom'
import { api, type Held } from '../api'
import { confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { changed } from '../lib/events'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, toast, useHidden } from '../lib/toast'
import { fmtBytes, fmtDate, t } from '../i18n'

const label = (h: Held) => h.app_file && h.owner_app ? t('heldAppFile', h.owner_app.toUpperCase()) : h.filename

export function QuarantinePage() {
  const nav = useNavigate()
  const hidden = useHidden()
  const list = useLoad(() => api.quarantine(), [], ['counts'])
  const [busy, run] = useBusy()
  const release = async (h: Held) => {
    if (!(await confirmDialog(t('releaseAsk', h.filename), { text: `${t('heldReason')}: ${h.reason}\n\n${t('releaseHint')}`, ok: t('release') }))) return
    run(async () => {
      const r = await api.release(h.id)
      list.reload(); changed('docs', 'counts')
      // Only open it when it is readable here; it went to the space of the person who sent it in (M7).
      if (r?.document_id != null && r.readable !== false) { toast(t('releasedToast', h.filename)); nav(`/documents/${r.document_id}`) }
      else toast(t('rvReleasedTo', h.filename, r?.space_name || h.user || '?'))
    })
  }
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <h2>{t('quarantine')}{list.data?.length ? <span className="muted"> · {t('quarantineCount', list.data.filter(h => !hidden.has(h.id)).length)}</span> : null}</h2>
      <div className="small muted">{t('quarantineHint')}</div>
      <Load state={list} empty={t('quarantineEmpty')} isEmpty={l => l.filter(h => !hidden.has(h.id)).length === 0}>{items => (
        <ul className="plain-list col">
          {items.filter(h => !hidden.has(h.id)).map(h => (
            <li key={h.id} className="card col" style={{ gap: 6 }}>
              <div className="row"><b className="grow ellipsis">{label(h)}</b><span className="small muted">{fmtBytes(h.size)} · {fmtDate(h.created_at, true)}</span></div>
              <div className="small"><span className="muted">{t('heldReason')}:</span> <span className="warn-text">{h.reason}</span></div>
              <div className="small muted">{[h.source && `${t('heldSource')}: ${h.source}`, h.user && `${t('heldFor')}: ${h.user}`].filter(Boolean).join(' · ')}</div>
              {h.app_file && h.owner_app && <div className="small muted">{t('heldAppOnly', h.owner_app.toUpperCase())}</div>}
              <div className="row">
                {!h.app_file && <button className="btn" disabled={busy} onClick={() => release(h)}>{t('release')}</button>}
                <button className="btn ghost danger" disabled={busy} onClick={() => afterUndo(t('discardedToast', label(h)), h.id, async () => { await api.discard(h.id); list.reload(); changed('counts') })}>{t('discard')}</button>
              </div>
            </li>
          ))}
        </ul>
      )}</Load>
    </section>
  )
}
