// "Waiting scans": what has not reached Docs yet (scans and shared files), with the reason, and retry / delete / save
// as a file. A share not sent yet (the dialog was closed) offers only Send and Delete; an unclaimed share in the app
// is sent only after its question at sign-in (ShareIn).
import { useState } from 'react'
import { isIntake, release, remove, retry, update, usePending, type Pending } from '../capture/queue'
import { changed } from '../lib/events'
import { saveBlob } from '../lib/http'
import { toast } from '../lib/toast'
import { confirmDialog } from './Dialog'
import { fmtBytes, fmtDate, t } from '../i18n'

export function WaitingScans() {
  const list = usePending()
  const [busy, setBusy] = useState<string | null>(null)
  if (!list.length) return null
  const again = async (p: Pending) => {
    setBusy(p.id)
    const r = await retry(p)
    setBusy(null)
    if (r === 'sent') { toast(t('sent')); changed('docs', 'counts') }
  }
  const sendNow = async (p: Pending) => {
    const go = release(p)
    await update(go)
    await again(go)
  }
  const del = async (p: Pending) => { if (await confirmDialog(t('waitingDelete'), { text: p.title || p.share?.name || t('scanTitle'), ok: t('delete'), danger: true })) await remove(p.id) }
  return (
    <section className="card col waiting" id="waiting" aria-labelledby="waiting-title">
      <h2 id="waiting-title">{t('waitingTitle', list.length)}</h2>
      <p className="small muted" style={{ margin: 0 }}>{t('waitingHint')}</p>
      <ul className="waiting-list">
        {list.map(p => (
          <li key={p.id} className="col" style={{ gap: 4 }}>
            <div className="row" style={{ gap: 8 }}>
              <b className="grow ellipsis">{p.title || p.share?.name || t('scanTitle')}</b>
              <span className="small muted">
                {fmtDate(new Date(p.created), true)} · {p.share ? t('shareInShared') : t('pagesCount', Math.max(1, p.images.length))} · {fmtBytes((p.share?.blob ?? p.pdf)?.size ?? 0)}
              </span>
            </div>
            <div className={`small ${p.error ? 'warn-text' : 'muted'}`} role={p.error ? 'note' : undefined}>
              {p.error ? `${p.status ? `${p.status} · ` : ''}${p.error}` : p.share && !p.owner && !isIntake() ? t('shareInUnclaimed') : p.share?.ask ? t('shareInAsk') : t('waitingNetwork')}
            </div>
            {p.share?.ask ? (
              <div className="row" style={{ gap: 6 }}>
                {(isIntake() || !!p.owner) && <button className="btn sm primary" disabled={busy === p.id} onClick={() => sendNow(p)}>{busy === p.id ? t('processing') : t('shareInSend')}</button>}
                <button className="btn sm ghost danger" onClick={() => del(p)}>{t('delete')}</button>
              </div>
            ) : (
              <div className="row" style={{ gap: 6 }}>
                <button className="btn sm" disabled={busy === p.id} onClick={() => again(p)}>{busy === p.id ? t('processing') : t('retrySend')}</button>
                {p.share
                  ? <button className="btn sm ghost" onClick={() => p.share && saveBlob(p.share.blob, p.share.name)}>{t('shareInSave')}</button>
                  : p.pdf && <button className="btn sm ghost" onClick={() => p.pdf && saveBlob(p.pdf, `${p.title || 'scan'}.pdf`)}>{t('exportPdf')}</button>}
                <button className="btn sm ghost danger" onClick={() => del(p)}>{t('delete')}</button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
