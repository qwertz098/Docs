// A PDF protected by a password: Docs keeps it as it came. A person enters the password once; the server makes a
// machine-made copy without the protection for text and pictures (document.unlock). The password is sent once, kept
// in no state after that, and stored nowhere. A document another app owns (ERP link) is not unlocked here (409
// app_owned): that app sends a version without the password.
import { useState } from 'react'
import { api, type DocDetail } from '../api'
import { useBusy } from '../lib/hooks'
import { t } from '../i18n'

export function PdfUnlock({ id, readOnly, appOwned = false, onDone }: { id: string; readOnly: boolean; appOwned?: boolean; onDone: (d: DocDetail) => void }) {
  const [pw, setPw] = useState('')
  const [busy, run] = useBusy()
  const submit = () => run(async () => {
    try { onDone(await api.unlock(id, pw)) } finally { setPw('') }
  }, t('pdfUnlocked'))
  return (
    <form className="card col pdf-lock" onSubmit={e => { e.preventDefault(); if (pw && !busy) void submit() }}>
      <b>🔒 {t('pdfLocked')}</b>
      <div className="small muted">{t(appOwned ? 'pdfLockedAppOwned' : readOnly ? 'pdfLockedReadOnly' : 'pdfLockedHint')}</div>
      {!readOnly && <div className="row">
        <label className="f grow">{t('pdfPassword')}
          <input className="field" type="password" autoComplete="off" value={pw} onChange={e => setPw(e.target.value)} disabled={busy} />
        </label>
        <button className="btn primary" disabled={busy || !pw} style={{ alignSelf: 'flex-end' }}>{t('pdfUnlock')}</button>
      </div>}
    </form>
  )
}
