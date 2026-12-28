// Settings › Desktop app: the connected desktop apps (watched folder, Send to, scanner) and the confirmation when the
// app asks to connect (it opens /settings#device_key=…&device_name=… – in the fragment, so the key never reaches a
// server log, a proxy or a Referer; fourth review). A connected app may only put files into the person's own space;
// removing it ends its token at once, a token unused for a year ends by itself (backend devices.py). Administrators
// also see and remove every person's desktop apps. "Archive as a drive" (drive.py): reading only when the person allows
// it per device (here, or when the app asks with /settings#device_read=<id>); taken back on its own.
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, type Device } from '../api'
import { Dialog, confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { pairingRequest, readRequest } from '../lib/pairing'
import { useMe } from '../lib/session'
import { fmtDate, t } from '../i18n'

const KEY = /^[0-9a-f]{64}$/

function line(d: Device) {
  if (!d.connected) return t('dskWaiting', d.code ?? '')
  return [t('dskConnectedOn', fmtDate(d.created_at)), d.last_used_at ? t('dskLastUsed', fmtDate(d.last_used_at, true)) : '',
    d.expires_at ? t('rv4DskExpires', fmtDate(d.expires_at)) : ''].filter(Boolean).join(' · ')
}

export function DesktopDevices() {
  const devices = useLoad(async () => (await api.devices()).items, [])
  const [params, setParams] = useSearchParams()
  const [busy, run] = useBusy()
  const [hash, setHash] = useState(location.hash)
  useEffect(() => { const on = () => setHash(location.hash); window.addEventListener('hashchange', on); return () => window.removeEventListener('hashchange', on) }, [])
  const req = pairingRequest(hash, params)
  const key = req?.key ?? ''
  const name = req?.name ?? 'Desktop'
  const asking = !!req
  const readId = readRequest(hash)
  const clear = () => {
    if (location.hash) { history.replaceState(history.state, '', location.pathname + location.search); setHash('') }
    if (params.has('device_key')) { const p = new URLSearchParams(params); p.delete('device_key'); p.delete('device_name'); setParams(p, { replace: true }) }
  }
  const remove = async (d: Device) => {
    if (!await confirmDialog(t('dskRemoveAsk', d.name), { text: t('dskRemoveHint'), ok: t('dskRemove'), danger: true })) return
    await run(async () => { await api.removeDevice(d.id); devices.reload() }, t('dskRemovedToast', d.name))
  }
  const setRead = (d: Device, read: boolean) =>
    run(async () => { await api.allowDeviceRead(d.id, read); devices.reload() }, t(read ? 'dskReadOnToast' : 'dskReadOffToast', d.name))
  const clearRead = () => { history.replaceState(history.state, '', location.pathname + location.search); setHash('') }
  const readDevice = readId && devices.data ? devices.data.find(d => d.id === readId && d.connected) ?? null : undefined
  return (
    <div className="col">
      <div className="row"><h2 className="grow">{t('dskTitle')}</h2><HelpLink topic="desktop" /></div>
      <div className="small muted">{t('dskHint')}</div>
      <Load state={devices} empty={t('dskNone')}>{list => list.map(d => (
        <div key={d.id} className="card col" style={{ gap: 4 }}>
          <div className="row">
            <b className="grow">{d.name}</b>
            <span className="small muted">{line(d)}</span>
            <button className="btn sm ghost" disabled={busy} onClick={() => { remove(d).catch(() => undefined) }}>{t('dskRemove')}</button>
          </div>
          {d.connected && (
            <label className="check small" title={t('dskReadHint')}>
              <input type="checkbox" checked={!!d.read} disabled={busy} onChange={e => { setRead(d, e.target.checked).catch(() => undefined) }} />
              {t('dskReadLabel')} <span className="muted">· {t('dskReadHint')}</span>
            </label>
          )}
        </div>
      ))}</Load>
      <AllDevices />
      {readId && readDevice !== undefined && !asking && (
        <Dialog labelledBy="dsk-read-title" onClose={clearRead} className="ask">
          {readDevice ? (
            <form className="col" onSubmit={e => { e.preventDefault(); setRead(readDevice, true).then(clearRead).catch(() => undefined) }}>
              <h2 id="dsk-read-title">{t('dskReadAskTitle', readDevice.name)}</h2>
              <p className="small" style={{ margin: 0 }}>{t('dskReadAskText')}</p>
              <div className="row dlg-actions">
                <button type="button" className="btn ghost" onClick={clearRead}>{t('cancel')}</button>
                <button className="btn primary" disabled={busy || !!readDevice.read} autoFocus>{t('dskReadAllow')}</button>
              </div>
            </form>
          ) : (
            <div className="col">
              <h2 id="dsk-read-title">{t('dskReadLabel')}</h2>
              <div className="warn" role="alert">{t('dskReadUnknown')}</div>
              <div className="row dlg-actions"><button className="btn primary" onClick={clearRead}>{t('done')}</button></div>
            </div>
          )}
        </Dialog>
      )}
      {asking && (
        <Dialog labelledBy="dsk-title" onClose={clear} className="ask">
          {KEY.test(key) ? (
            <form className="col" onSubmit={e => { e.preventDefault(); run(async () => { await api.approveDevice(key, name); devices.reload(); clear() }, t('dskApprovedToast', name)) }}>
              <h2 id="dsk-title">{t('dskApproveTitle', name)}</h2>
              <p className="small" style={{ margin: 0 }}>{t('dskApproveText')}</p>
              <div className="row"><span className="small muted">{t('dskApproveCode')}</span><code className="mono otp">{`${key.slice(0, 4)}-${key.slice(4, 8)}`.toUpperCase()}</code></div>
              <p className="small warn-text" style={{ margin: 0 }}>{t('dskApproveWarn')}</p>
              <div className="row dlg-actions">
                <button type="button" className="btn ghost" onClick={clear}>{t('cancel')}</button>
                <button className="btn primary" disabled={busy} autoFocus>{t('dskApprove')}</button>
              </div>
            </form>
          ) : (
            <div className="col">
              <h2 id="dsk-title">{t('dskTitle')}</h2>
              <div className="warn" role="alert">{t('dskBadLink')}</div>
              <div className="row dlg-actions"><button className="btn primary" onClick={clear}>{t('done')}</button></div>
            </div>
          )}
        </Dialog>
      )}
    </div>
  )
}

/** Administrators: every other person's desktop apps, each removable (fourth review). */
function AllDevices() {
  const me = useMe()
  if (!me?.is_admin || me.auth === 'none') return null
  return <AllDevicesList />
}

function AllDevicesList() {
  const all = useLoad(async () => (await api.allDevices()).items, [])
  const [busy, run] = useBusy()
  const me = useMe()
  const remove = async (d: Device) => {
    if (!await confirmDialog(t('rv4DskAdminRemoveAsk', d.name, d.person ?? d.login ?? ''), { text: t('dskRemoveHint'), ok: t('dskRemove'), danger: true })) return
    await run(async () => { await api.removeAnyDevice(d.id); all.reload() }, t('dskRemovedToast', d.name))
  }
  return (
    <div className="col" style={{ gap: 6 }}>
      <h3 style={{ margin: '8px 0 0' }}>{t('rv4DskAllTitle')}</h3>
      <Load state={all} empty={t('dskNone')}>{list => list.filter(d => d.login !== me?.login).map(d => (
        <div key={d.id} className="card row">
          <b className="grow">{d.name} <span className="muted small">· {d.person ?? d.login}</span></b>
          <span className="small muted">{line(d)}</span>
          <button className="btn sm ghost" disabled={busy} onClick={() => { remove(d).catch(() => undefined) }}>{t('dskRemove')}</button>
        </div>
      ))}</Load>
    </div>
  )
}
