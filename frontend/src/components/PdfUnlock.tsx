// A PDF protected by a password: Docs keeps it as it came. A person enters the password; the server keeps a
// machine-made copy without the protection for text and pictures (document.unlock; in backups too). The password is
// sent once and kept in no state after that; the server stores it only when "Remember password" is ticked (off by
// default) – encrypted, for this document or as a known password of the space – and never sends it back. A document
// another app owns (ERP link) is not unlocked here (409 app_owned): that app sends a version without the password.
import { useState } from 'react'
import { api, type DocDetail } from '../api'
import { useBusy } from '../lib/hooks'
import { confirmDialog } from './Dialog'
import { toast } from '../lib/toast'
import { t } from '../i18n'

export function PdfUnlock({ id, readOnly, appOwned = false, onDone }: { id: string; readOnly: boolean; appOwned?: boolean; onDone: (d: DocDetail) => void }) {
  const [pw, setPw] = useState('')
  const [remember, setRemember] = useState(false)
  const [scope, setScope] = useState<'document' | 'space'>('document')
  const [label, setLabel] = useState('')
  const [busy, run] = useBusy()
  const submit = () => run(async () => {
    try {
      const out = await api.unlock(id, pw, remember ? { remember, remember_for: scope, ...(label.trim() ? { label: label.trim() } : {}) } : {})
      onDone(out)
      // a new known password of the space was also tried on the space's PDFs stored still locked
      if (out.stored) toast(t(out.stored.pending ? 'pdfStoredPending' : 'pdfStoredOpened', out.stored.opened))
    } finally { setPw('') }
  }, t('pdfUnlocked'))
  return (
    <form className="card col pdf-lock" onSubmit={e => { e.preventDefault(); if (pw && !busy) void submit() }}>
      <b>🔒 {t('pdfLocked')}</b>
      <div className="small muted">{t(appOwned ? 'pdfLockedAppOwned' : readOnly ? 'pdfLockedReadOnly' : 'pdfLockedHint')}</div>
      {!readOnly && <>
        <div className="row">
          <label className="f grow">{t('pdfPassword')}
            <input className="field" type="password" autoComplete="off" value={pw} onChange={e => setPw(e.target.value)} disabled={busy} />
          </label>
          <button className="btn primary unlock" disabled={busy || !pw} style={{ alignSelf: 'flex-end' }}>{t('pdfUnlock')}</button>
        </div>
        <label className="check"><input type="checkbox" name="remember" checked={remember} disabled={busy} onChange={e => setRemember(e.target.checked)} />{t('pdfRemember')}</label>
        {remember && <div className="col" style={{ gap: 6 }}>
          <label className="check"><input type="radio" name="remember_for" value="document" checked={scope === 'document'} disabled={busy} onChange={() => setScope('document')} />{t('pdfRememberDoc')}</label>
          <label className="check"><input type="radio" name="remember_for" value="space" checked={scope === 'space'} disabled={busy} onChange={() => setScope('space')} />{t('pdfRememberSpace')}</label>
          <label className="f">{t('pdfRememberLabel')}
            <input className="field" name="label" autoComplete="off" maxLength={120} value={label} onChange={e => setLabel(e.target.value)} disabled={busy} />
          </label>
          <div className="small muted">{t('pdfRememberHint')}</div>
        </div>}
      </>}
    </form>
  )
}

/** On an opened PDF: which remembered password belongs to it or opened it (never the value), and "Forget". */
export function PdfPasswordNote({ pw, readOnly, onForgotten }: { pw: NonNullable<DocDetail['pdf_password']>; readOnly: boolean; onForgotten: () => void }) {
  const [busy, run] = useBusy()
  return (
    <div className="row small pdf-password">
      <span className="grow">🔑 {pw.scope === 'document' ? t('pdfPwRememberedDoc') : t('pdfPwRememberedSpace', pw.label)}</span>
      {!readOnly && <button className="btn ghost sm" disabled={busy} onClick={async () => {
        if (await confirmDialog(t('pdfPwForget'), { text: t('pdfPwForgetHint'), ok: t('pdfPwForget'), danger: true }))
          void run(async () => { await api.forgetPdfPassword(pw.id); onForgotten() }, t('pdfPwForgotten'))
      }}>{t('pdfPwForget')}</button>}
    </div>
  )
}
