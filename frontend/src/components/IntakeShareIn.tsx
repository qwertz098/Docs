// The share dialog of the intake app: the shared files go to the stack of the link's person; only "Send" sends,
// "Delete" removes them from the phone, closing keeps them unsent under "Waiting scans" (Send / Delete there).
import { remove, type Pending } from '../capture/queue'
import { fmtBytes, t } from '../i18n'
import { keepShares, refusalOf, sendOrDrop, sendShares, useAsking } from '../lib/shares'
import { toastError } from '../lib/toast'
import { Dialog } from './Dialog'

/** The shared files with size; a note says so; a file Docs would not take says why (fourth review). */
export function SharedFiles({ items }: { items: Pending[] }) {
  return (
    <ul className="small muted" style={{ margin: 0, paddingLeft: 18 }}>
      {items.map(p => {
        const why = refusalOf(p)
        return (
          <li key={p.id} className="ellipsis">{p.share?.note ? `${t('shareInNote')}: ` : ''}{p.share?.name} · {fmtBytes(p.share?.blob.size ?? 0)}
            {why && <span className="warn-text"> · {why === 'size' ? t('rv4ShareTooLarge') : t('rv4ShareType')}</span>}</li>
        )
      })}
    </ul>
  )
}

/** Where the share came from: the dialog says it, so a share nobody made on purpose is noticed (fourth review F2). */
export function ShareOrigin({ items }: { items: Pending[] }) {
  const from = items.find(p => p.share?.from)?.share?.from
  return <p className="small note" role="note" style={{ margin: 0 }}>{from ? t('rv4ShareFromApp', from) : t('rv4ShareFromUnknown')}</p>
}

export function IntakeShareIn() {
  const [open, done] = useAsking(null)
  if (!open.length) return null
  const finish = async (how: 'send' | 'delete' | 'later') => {
    try {
      let sending = 0
      if (how === 'later') await keepShares(open)
      else if (how === 'send') sending = await sendOrDrop(open, () => ({}))
      else for (const p of open) await remove(p.id)
      done()
      if (sending) await sendShares()
    } catch (e) { done(); toastError(e) }
  }
  return (
    <Dialog key={open.map(p => p.id).join()} labelledBy="share-in-title" onClose={() => { finish('later') }} className="share-in">
      <div className="col" style={{ gap: 10 }}>
        <h2 id="share-in-title" style={{ margin: 0 }}>{t('shareInTitle', open.length)}</h2>
        <SharedFiles items={open} />
        <ShareOrigin items={open} />
        <p className="small muted" style={{ margin: 0 }}>{t('shareInIntakeHint')}</p>
        <div className="row dlg-actions">
          <button type="button" className="btn ghost danger" onClick={() => { finish('delete') }}>{t('delete')}</button>
          {open.some(p => !refusalOf(p)) && <button type="button" className="btn primary" autoFocus onClick={() => { finish('send') }}>{t('shareInSend')}</button>}
        </div>
      </div>
    </Dialog>
  )
}
