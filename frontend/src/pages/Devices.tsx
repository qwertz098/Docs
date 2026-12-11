// Settings › Desktop app: the connected desktop apps (watched folder, Send to, scanner) and the confirmation when the
// app asks to connect (it opens /settings?device_key=…&device_name=…). A connected app may only put files into the
// person's own space; removing it ends its token at once (backend devices.py).
import { useSearchParams } from 'react-router-dom'
import { api, type Device } from '../api'
import { Dialog, confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { fmtDate, t } from '../i18n'

const KEY = /^[0-9a-f]{64}$/

export function DesktopDevices() {
  const devices = useLoad(async () => (await api.devices()).items, [])
  const [params, setParams] = useSearchParams()
  const [busy, run] = useBusy()
  const key = (params.get('device_key') ?? '').toLowerCase()
  const name = (params.get('device_name') ?? '').slice(0, 80) || 'Desktop'
  const asking = params.has('device_key')
  const clear = () => { const p = new URLSearchParams(params); p.delete('device_key'); p.delete('device_name'); setParams(p, { replace: true }) }
  const remove = async (d: Device) => {
    if (!await confirmDialog(t('dskRemoveAsk', d.name), { text: t('dskRemoveHint'), ok: t('dskRemove'), danger: true })) return
    await run(async () => { await api.removeDevice(d.id); devices.reload() }, t('dskRemovedToast', d.name))
  }
  return (
    <div className="col">
      <div className="row"><h2 className="grow">{t('dskTitle')}</h2><HelpLink topic="desktop" /></div>
      <div className="small muted">{t('dskHint')}</div>
      <Load state={devices} empty={t('dskNone')}>{list => list.map(d => (
        <div key={d.id} className="card row">
          <b className="grow">{d.name}</b>
          <span className="small muted">{d.connected
            ? `${t('dskConnectedOn', fmtDate(d.created_at))}${d.last_used_at ? ` · ${t('dskLastUsed', fmtDate(d.last_used_at, true))}` : ''}`
            : t('dskWaiting', d.code ?? '')}</span>
          <button className="btn sm ghost" disabled={busy} onClick={() => { remove(d).catch(() => undefined) }}>{t('dskRemove')}</button>
        </div>
      ))}</Load>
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
