// Administration › Bank codes (administrators): what the offline IBAN check knows, and the Bundesbank bank code file for
// German IBANs (bank name, place, BIC). Used where an invoice is paid from the document (Payment.tsx).
import { api } from '../api'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { toast } from '../lib/toast'
import { t } from '../i18n'

/** A file as base64 (the bank code file goes through the command banking.blz_upload, like every other function). */
async function base64Of(f: File): Promise<string> {
  const bytes = new Uint8Array(await f.arrayBuffer())
  let bin = ''
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  return btoa(bin)
}

export function BankCodes() {
  const state = useLoad(() => api.bankDirectory(), [])
  const [busy, run] = useBusy()
  const upload = (f: File) => run(async () => {
    const j = await api.uploadBankCodes(await base64Of(f))
    toast(t('bankCodesLoaded', j.banks)); state.reload()
  })
  return (
    <section className="col" style={{ gap: 12, maxWidth: 780 }}>
      <h2>{t('bankDirectory')}</h2>
      <Load state={state}>{d => <>
        <p className="small" style={{ margin: 0 }}>{t('bankDirectoryHint', d.iban_countries.length, d.national_check.join(', '), d.bank_countries.length)}</p>
        <p className="small muted mono" style={{ margin: 0 }}>{d.bank_countries.join(' ')}</p>
        {d.source && <p className="small muted" style={{ margin: 0 }}>{d.source}</p>}
        <h2>{t('bankCodes')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('bankBlzHint')}</p>
        <div className="small">{d.bundesbank_file ? `✓ ${t('bankCodesPresent')}` : t('bankCodesMissing')}</div>
      </>}</Load>
      <div className="row">
        <label className="btn primary" aria-disabled={busy}>⬆ {busy ? t('processing') : t('bankCodesUpload')}
          <input type="file" className="sr-only" accept=".txt" disabled={busy} onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} />
        </label>
      </div>
    </section>
  )
}
