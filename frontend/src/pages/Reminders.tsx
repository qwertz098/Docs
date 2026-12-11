// Settings › Reminders: my channels (mail, push, Telegram, WhatsApp, ntfy, webhook) and the phone calendar feed.
import { useEffect, useState } from 'react'
import { api, type Channel } from '../api'
import { t, type Key } from '../i18n'
import { toast } from '../ui'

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
  await api.saveChannel({ kind: 'push', name: navigator.userAgent.includes('Mobile') ? 'Telefon' : 'Browser', config: { subscription: sub.toJSON() } })
}

export function RemindersPage() {
  const [items, setItems] = useState<Channel[]>([])
  const [cal, setCal] = useState('')
  const [key, setKey] = useState('')
  const [avail, setAvail] = useState<string[]>([])
  const [nu, setNu] = useState({ kind: 'mail', value: '' })
  const load = async () => { const r = await api.channels(); setItems(r.items); setCal(r.calendar_url); setKey(r.vapid_public_key); setAvail(r.available) }
  useEffect(() => { load().catch(e => toast(String(e))) }, [])
  const run = (fn: () => Promise<unknown>, ok = t('saved')) => async () => { try { await fn(); toast(ok); load() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  const field = KINDS.find(k => k[0] === nu.kind)!
  const webcal = cal.replace(/^https?:/, 'webcal:')
  return (
    <div className="col" style={{ gap: 18 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('channelsHint')}</p>
      <div className="card col">
        {items.length === 0 && <p className="muted" style={{ margin: 0 }}>{t('empty')}</p>}
        {items.map(c => (
          <div key={c.id} className="row" style={{ borderBottom: '1px solid var(--line)', padding: '6px 0' }}>
            <b style={{ width: 150 }}>{t(`ch_${c.kind}` as Key)}</b>
            <span className="grow small muted mono" style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{c.name} {String(c.config.address ?? c.config.chat_id ?? c.config.phone ?? c.config.url ?? c.config.endpoint_host ?? '')}</span>
            {!avail.includes(c.kind) && <span className="chip warn small">{t('notAvailable')}</span>}
            {c.external && (
              <label className="row small" title={t('externalHint')}>
                <input type="checkbox" checked={c.minimal} onChange={run(() => api.saveChannel({ ...c, config: {}, minimal: !c.minimal }))} />{t('minimal')}
              </label>
            )}
            <label className="row small"><input type="checkbox" checked={c.enabled} onChange={run(() => api.saveChannel({ ...c, config: {}, enabled: !c.enabled }))} />{t('on')}</label>
            <button className="btn" onClick={async () => { const r = await api.testChannel(c.id); toast(r.notes.join('; ')) }}>{t('test')}</button>
            <button className="btn ghost danger" aria-label={t('remove')} onClick={run(() => api.deleteChannel(c.id))}>×</button>
          </div>
        ))}
        <form className="row" onSubmit={e => { e.preventDefault(); if (nu.value.trim()) run(() => api.saveChannel({ kind: nu.kind, name: nu.value.trim(), config: { [field[1]]: nu.value.trim() } }))().then(() => setNu({ ...nu, value: '' })) }}>
          <select className="field" style={{ width: 150 }} value={nu.kind} onChange={e => setNu({ kind: e.target.value, value: '' })} aria-label={t('reminders')}>
            {KINDS.map(([k]) => <option key={k} value={k}>{t(`ch_${k}` as Key)}{avail.includes(k) ? '' : ` (${t('notAvailable')})`}</option>)}
          </select>
          <input className="field grow" style={{ minWidth: 200 }} value={nu.value} onChange={e => setNu({ ...nu, value: e.target.value })} placeholder={t(field[2])} aria-label={t(field[2])}
            type={nu.kind === 'mail' ? 'email' : nu.kind === 'whatsapp' ? 'tel' : 'text'} />
          <button className="btn">{t('addChannel')}</button>
        </form>
        {EXTERNAL.includes(nu.kind) && <div className="small muted">{t('externalHint')}</div>}
        <div className="row"><button className="btn primary" onClick={run(() => enablePush(key))}>🔔 {t('enablePush')}</button></div>
      </div>
      <div className="col">
        <h2>{t('calendar')}</h2>
        <p className="small muted" style={{ margin: 0 }}>{t('calendarHint')}</p>
        <div className="row">
          <input className="field grow mono" readOnly value={cal} aria-label={t('calendar')} onFocus={e => e.target.select()} />
          <button className="btn" onClick={async () => { try { await navigator.clipboard.writeText(cal); toast(t('copied')) } catch { /* not allowed: the field is selectable */ } }}>{t('copy')}</button>
          <a className="btn primary" href={webcal}>📅 {t('calendar')}</a>
        </div>
      </div>
    </div>
  )
}
