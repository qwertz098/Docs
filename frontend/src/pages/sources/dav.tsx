// Settings › Sources: the WebDAV intake (dav.py) – a folder for scanners, phone apps and file managers that only takes
// files: the addresses, the user name, the app password (made, shown, renewed or switched off by the person) and what
// each folder level becomes (as the folder script's levels).
import { useState } from 'react'
import { confirmDialog } from '../../components/Dialog'
import { ErrorBox } from '../../components/Load'
import { http } from '../../lib/http'
import { useBusy, useLoad } from '../../lib/hooks'
import { toast } from '../../lib/toast'
import { t } from '../../i18n'

export type DavAccess = { enabled: boolean; urls: string[]; user: string; password?: string | null; levels: string; show_minutes: number; max_upload_mb: number }

function Copy({ value, label }: { value: string; label: string }) {
  return (
    <div className="row">
      <input className="field grow mono" readOnly value={value} aria-label={label} onFocus={e => e.target.select()} />
      <button type="button" className="btn sm" onClick={async () => { try { await navigator.clipboard.writeText(value); toast(t('copied')) } catch { /* select instead */ } }}>{t('copy')}</button>
    </div>
  )
}

export function DavCard() {
  const state = useLoad(() => http.get<DavAccess>('/dav-access'), [])
  const [busy, run] = useBusy()
  const [shown, setShown] = useState(false)
  const [levels, setLevels] = useState<string | null>(null)
  if (state.error) return <ErrorBox error={state.error} onRetry={state.reload} />
  if (!state.data) return null
  const d = state.data
  const urls = [...new Set([...d.urls, `${location.origin}/dav/`])]
  const renew = async () => {
    if (d.enabled && !await confirmDialog(t('davRenewQ'), { ok: t('davRenew'), danger: true })) return
    run(async () => { await http.post('/dav-access'); setShown(true); state.reload() }, d.enabled ? t('davRenewed') : t('davMade'))
  }
  const off = async () => {
    if (!await confirmDialog(t('davOffQ'), { ok: t('davOff'), danger: true })) return
    run(async () => { await http.del('/dav-access'); state.reload() }, t('saved'))
  }
  const lv = levels ?? d.levels
  return (
    <div className="card col dav-card" style={{ gap: 8 }}>
      <b>{t('davTitle')}</b>
      <span className="small muted">{t('davHint', d.show_minutes)}</span>
      {!d.enabled ? (
        <div className="row"><button className="btn primary" disabled={busy} onClick={() => void renew()}>{t('davMake')}</button></div>
      ) : <>
        <span className="small">{t('davAddress')}</span>
        {urls.map(u => <Copy key={u} value={u} label={t('davAddress')} />)}
        <div className="row" style={{ gap: 12 }}>
          <label className="f" style={{ minWidth: 160 }}>{t('davUser')}<input className="field mono" readOnly value={d.user} onFocus={e => e.target.select()} /></label>
          <label className="f grow">{t('davPassword')}
            <div className="row">
              <input className="field grow mono" readOnly type={shown ? 'text' : 'password'} value={d.password ?? ''} onFocus={e => e.target.select()} aria-label={t('davPassword')} />
              <button type="button" className="btn sm" onClick={() => setShown(!shown)} aria-pressed={shown}>{shown ? t('hide') : t('show')}</button>
              <button type="button" className="btn sm" onClick={async () => { try { await navigator.clipboard.writeText(d.password ?? ''); toast(t('copied')) } catch { /* select instead */ } }}>{t('copy')}</button>
            </div>
          </label>
        </div>
        <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { await http.post('/dav-access/settings', { levels: lv }); setLevels(null); state.reload() }, t('saved')) }}>
          <label className="f grow">{t('davLevels')}<input className="field mono" value={lv} placeholder="korrespondent,feld:Jahr" onChange={e => setLevels(e.target.value)} /></label>
          <button className="btn" disabled={busy || lv === d.levels}>{t('save')}</button>
        </form>
        <span className="small muted">{t('davLevelsHint')}</span>
        <ul className="small muted dav-clients">
          <li>{t('davWindows')}</li>
          <li>{t('davMac')}</li>
          <li>{t('davLinux')}</li>
          <li>{t('davScanner', d.max_upload_mb)}</li>
        </ul>
        <div className="row">
          <button className="btn sm" disabled={busy} onClick={() => void renew()}>{t('davRenew')}</button>
          <button className="btn sm ghost danger" disabled={busy} onClick={() => void off()}>{t('davOff')}</button>
        </div>
      </>}
    </div>
  )
}
