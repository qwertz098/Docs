// "Send by mail" by hand (document.send_mail): to addresses the person types, the working versions (or the originals,
// when asked; e-invoices and signed PDFs always go as they came) – optionally the unlocked copy of a password-protected
// PDF and the read text – over the installation's mail server. Never automatic; the
// server limits the size of a mail and the mails per hour and notes the recipients in each document's history.
import { useState } from 'react'
import { api } from '../api'
import { t } from '../i18n'
import { useBusy } from '../lib/hooks'
import { toast } from '../lib/toast'
import { Dialog } from './Dialog'

export function SendMailDialog({ ids, title, onClose, onDone }: { ids: string[]; title?: string; onClose: () => void; onDone?: () => void }) {
  const [to, setTo] = useState('')
  const [subject, setSubject] = useState('')
  const [message, setMessage] = useState('')
  const [unlocked, setUnlocked] = useState(false)
  const [text, setText] = useState(false)
  const [original, setOriginal] = useState(false)
  const [busy, run] = useBusy()
  const addresses = to.split(/[,;\s]+/).map(x => x.trim()).filter(Boolean)
  const send = () => run(async () => {
    const out = await api.sendMail({ ids, to: addresses, subject, message, unlocked, text, original })
    toast(t('smSent', out.sent, out.to.join(', ')))
    onClose()
    onDone?.()
  })
  const heading = ids.length === 1 && title ? t('smTitleOne', title) : t('smTitle', ids.length)
  return (
    <Dialog label={heading} onClose={onClose}>
      <form className="col" style={{ gap: 10, minWidth: 'min(460px, 84vw)' }} onSubmit={e => { e.preventDefault(); if (addresses.length && !busy) void send() }}>
        <h2 style={{ margin: 0 }}>{heading}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('smHint')}</p>
        <label className="f">{t('smTo')}<input className="field" type="text" inputMode="email" autoComplete="email" value={to} onChange={e => setTo(e.target.value)} placeholder="name@example.net" required data-autofocus /></label>
        <label className="f">{t('smSubject')}<input className="field" value={subject} maxLength={200} onChange={e => setSubject(e.target.value)} placeholder={ids.length === 1 && title ? title : ''} /></label>
        <label className="f">{t('smMessage')}<textarea className="field" value={message} maxLength={5000} onChange={e => setMessage(e.target.value)} rows={4} /></label>
        <label className="row small" style={{ gap: 6 }} title={t('smOriginalHint')}><input type="checkbox" checked={original} onChange={e => setOriginal(e.target.checked)} />{t('smOriginal')}</label>
        <label className="row small" style={{ gap: 6 }}><input type="checkbox" checked={unlocked} onChange={e => setUnlocked(e.target.checked)} />{t('smUnlocked')}</label>
        <label className="row small" style={{ gap: 6 }}><input type="checkbox" checked={text} onChange={e => setText(e.target.checked)} />{t('smText')}</label>
        <div className="row dlg-actions">
          <button type="button" className="btn" onClick={onClose}>{t('cancel')}</button>
          <button className="btn primary" disabled={!addresses.length || busy}>{busy ? t('processing') : t('smSend')}</button>
        </div>
      </form>
    </Dialog>
  )
}
