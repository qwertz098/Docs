// Settings › Reminders: my channels (mail, push, Telegram, WhatsApp, ntfy, webhook) and the phone calendar feed.
import { api } from '../api'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, toast, useHidden } from '../lib/toast'
import { useState } from 'react'
import { confirmDialog } from '../components/Dialog'
import { DeadlineBackfill } from '../components/Deadlines'
import { canEditShared, useMe } from '../lib/session'
import { fmtDate, t, type Key } from '../i18n'

const KINDS: [string, string, Key][] = [['mail', 'address', 'address'], ['telegram', 'chat_id', 'chatId'], ['whatsapp', 'phone', 'phone'], ['ntfy', 'url', 'url'], ['webhook', 'url', 'url']]
const EXTERNAL = ['telegram', 'whatsapp', 'ntfy', 'webhook']

function b64ToBytes(s: string): Uint8Array {
  const raw = atob(s.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (s.length % 4)) % 4))
  return Uint8Array.from(raw, c => c.charCodeAt(0))
}

async function enablePush(key: string): Promise<void> {
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) throw new Error(t('pushNeedsHttps'))
  if ((await Notification.requestPermission()) !== 'granted') throw new Error(t('pushDenied'))
  const reg = await navigator.serviceWorker.ready
  const sub = (await reg.pushManager.getSubscription()) ?? await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64ToBytes(key).slice().buffer as ArrayBuffer })
  await api.saveChannel({ kind: 'push', name: navigator.userAgent.includes('Mobile') ? t('devicePhone') : t('deviceBrowser'), config: { subscription: sub.toJSON() } })
}

export function RemindersPage() {
  const state = useLoad(() => api.channels(), [])
  const shared = canEditShared(useMe())
  const [now] = useState(() => Date.now())
  const hidden = useHidden()
  const [nu, setNu] = useState({ kind: 'mail', value: '' })
  const [busy, run] = useBusy()
  const field = KINDS.find(k => k[0] === nu.kind)!
  const act = (fn: () => Promise<unknown>, ok = t('saved')) => run(async () => { await fn(); state.reload() }, ok)
  return (
    <Load state={state}>{({ items, calendar_url: cal, calendar_expires: expires, vapid_public_key: key, available: avail }) => {
      const webcal = cal.replace(/^https?:/, 'webcal:')
      const list = items.filter(c => !hidden.has(c.id))
      return (
        <div className="col" style={{ gap: 18 }}>
          <p className="small muted" style={{ margin: 0 }}>{t('channelsHint')}</p>
          <div className="card col">
            {list.length === 0 && <p className="muted" style={{ margin: 0 }}>{t('empty')}</p>}
            {list.map(c => (
              <div key={c.id} className="row list-row">
                <b style={{ width: 150 }}>{t(`ch_${c.kind}` as Key)}</b>
                <span className="grow small muted mono ellipsis">{c.name} {String(c.config.address ?? c.config.chat_id ?? c.config.phone ?? c.config.url ?? c.config.endpoint_host ?? '')}</span>
                {!avail.includes(c.kind) && <span className="chip warn small">{t('notAvailable')}</span>}
                {c.external && (
                  <label className="row small" title={t('externalHint')}>
                    <input type="checkbox" checked={c.minimal} disabled={busy} onChange={() => act(() => api.saveChannel({ ...c, config: {}, minimal: !c.minimal }))} />{t('minimal')}
                  </label>
                )}
                <label className="row small"><input type="checkbox" checked={c.enabled} disabled={busy} onChange={() => act(() => api.saveChannel({ ...c, config: {}, enabled: !c.enabled }))} />{t('on')}</label>
                <button className="btn" disabled={busy} onClick={() => run(async () => { const r = await api.testChannel(c.id); toast(r.notes.join('; ') || t('test')) })}>{t('test')}</button>
                <button className="btn ghost danger" aria-label={`${t('remove')}: ${c.name}`} title={t('remove')} onClick={() => afterUndo(t('removedToast', c.name), c.id, async () => { await api.deleteChannel(c.id); state.reload() })}>×</button>
              </div>
            ))}
            <form className="row" onSubmit={e => { e.preventDefault(); if (nu.value.trim()) act(async () => { await api.saveChannel({ kind: nu.kind, name: nu.value.trim(), config: { [field[1]]: nu.value.trim() } }); setNu({ ...nu, value: '' }) }) }}>
              <select className="field" style={{ width: 150 }} value={nu.kind} onChange={e => setNu({ kind: e.target.value, value: '' })} aria-label={t('channelKind')}>
                {KINDS.map(([k]) => <option key={k} value={k}>{t(`ch_${k}` as Key)}{avail.includes(k) ? '' : ` (${t('notAvailable')})`}</option>)}
              </select>
              <input className="field grow" style={{ minWidth: 200 }} value={nu.value} onChange={e => setNu({ ...nu, value: e.target.value })} placeholder={t(field[2])} aria-label={t(field[2])}
                type={nu.kind === 'mail' ? 'email' : nu.kind === 'whatsapp' ? 'tel' : 'text'} />
              <button className="btn" disabled={busy || !nu.value.trim()}>{t('addChannel')}</button>
            </form>
            {EXTERNAL.includes(nu.kind) && <div className="small muted">{t('externalHint')}</div>}
            <div className="row"><button className="btn primary" disabled={busy} onClick={() => act(() => enablePush(key))}>🔔 {t('enablePush')}</button></div>
          </div>
          <div className="col">
            <h2>{t('calendar')}</h2>
            <p className="small muted" style={{ margin: 0 }}>{t('calendarHint')}</p>
            <div className="row">
              <input className="field grow mono" readOnly value={cal} aria-label={t('calendar')} onFocus={e => e.target.select()} />
              <button className="btn" onClick={async () => { try { await navigator.clipboard.writeText(cal); toast(t('copied')) } catch { /* not allowed: the field is selectable */ } }}>{t('copy')}</button>
              <a className="btn primary" href={webcal}>📅 {t('calendar')}</a>
            </div>
            <div className="row small">
              {expires && (new Date(`${expires}T12:00:00`).getTime() - now < 28 * 86400_000
                ? <span className="warn-text grow" role="note">{t('rvCalendarSoon', fmtDate(expires))}</span>
                : <span className="muted grow">{t('calendarExpires', fmtDate(expires))}</span>)}
              <button className="btn sm ghost" disabled={busy} onClick={async () => { if (await confirmDialog(t('calendarRenew'), { text: t('calendarRenewHint'), ok: t('calendarRenew') })) act(() => api.renewCalendar()) }}>{t('calendarRenew')}</button>
            </div>
          </div>
          {shared && <DeadlineBackfill />}
        </div>
      )
    }}</Load>
  )
}
