// The share dialog of the intake app: the shared files go to the stack of the link's person; only "Send" sends,
// "Delete" removes them from the phone, closing keeps them unsent under "Waiting scans" (Send / Delete there).
import { release, remove, update, type Pending } from '../capture/queue'
import { fmtBytes, t } from '../i18n'
import { keepShares, sendShares, useAsking } from '../lib/shares'
import { toastError } from '../lib/toast'
import { Dialog } from './Dialog'

/** The shared files with size; a note says so. */
export function SharedFiles({ items }: { items: Pending[] }) {
  return (
    <ul className="small muted" style={{ margin: 0, paddingLeft: 18 }}>
      {items.map(p => <li key={p.id} className="ellipsis">{p.share?.note ? `${t('shareInNote')}: ` : ''}{p.share?.name} · {fmtBytes(p.share?.blob.size ?? 0)}</li>)}
    </ul>
  )
}

export function IntakeShareIn() {
  const [open, done] = useAsking(null)
  if (!open.length) return null
  const finish = async (how: 'send' | 'delete' | 'later') => {
    try {
      if (how === 'later') await keepShares(open)
      else for (const p of open) await (how === 'send' ? update(release(p)) : remove(p.id))
      done()
      if (how === 'send') await sendShares()
    } catch (e) { done(); toastError(e) }
  }
  return (
    <Dialog key={open.map(p => p.id).join()} labelledBy="share-in-title" onClose={() => { finish('later') }} className="share-in">
      <div className="col" style={{ gap: 10 }}>
        <h2 id="share-in-title" style={{ margin: 0 }}>{t('shareInTitle', open.length)}</h2>
        <SharedFiles items={open} />
        <p className="small muted" style={{ margin: 0 }}>{t('shareInIntakeHint')}</p>
        <div className="row dlg-actions">
          <button type="button" className="btn ghost danger" onClick={() => { finish('delete') }}>{t('delete')}</button>
          <button type="button" className="btn primary" autoFocus onClick={() => { finish('send') }}>{t('shareInSend')}</button>
        </div>
      </div>
    </Dialog>
  )
}
