// People, spaces (personal and entities, shared read or write) and backups.
import { useEffect, useState } from 'react'
import { NavLink, useParams } from 'react-router-dom'
import { getLang, LANGUAGES, languageName, setLang, t, type Key } from '../i18n'
import { HelpLink } from './Help'
import { toast } from '../ui'
import { AiPage } from './Ai'
import { BackupSettings } from './Backup'
import { ImportSection } from './Import'
import { AccountSecurity } from './SecondFactor'
import { FilingPage } from './Filing'
import { RemindersPage } from './Reminders'
import { SourcesPage } from './Sources'
import { WorkflowsPage } from './Workflows'

const TABS: [string, Key][] = [['', 'general'], ['sources', 'sourcesNav'], ['filing', 'filing'], ['workflows', 'workflows'], ['reminders', 'reminders']]
// Only for the administrator role: people, AI services, backup, import.
const ADMIN_TABS: [string, Key][] = [['people', 'people'], ['ai', 'ai'], ['backup', 'backups'], ['import', 'importNav']]

export function SettingsPage() {
  const { tab = '' } = useParams()
  const [admin, setAdmin] = useState(false)
  useEffect(() => { call<Me>('GET', '/me').then(m => setAdmin(m.is_admin)).catch(() => {}) }, [])
  const link = ([k, label]: [string, Key]) => <NavLink key={k} end to={`/settings${k ? '/' + k : ''}`} className={({ isActive }) => `btn ${isActive ? 'primary' : 'ghost'}`}>{t(label)}</NavLink>
  return (
    <section className="col" style={{ gap: 18, maxWidth: 1100 }}>
      <div className="page-head"><h1>{t('settings')}</h1><HelpLink topic={({ filing: 'filing', workflows: 'workflows', reminders: 'reminders', ai: 'ai', sources: 'mail', backup: 'backup', import: 'import', people: 'people' } as Record<string, string>)[tab] ?? 'people'} /></div>
      <nav className="settings-nav" aria-label={t('settings')}>
        <div className="row">{TABS.map(link)}</div>
        {admin && <div className="row admin-tabs"><span className="small muted">{t('administration')}</span>{ADMIN_TABS.map(link)}</div>}
      </nav>
      {tab === 'people' ? <PeopleSettings /> : tab === 'import' ? <section className="col" style={{ maxWidth: 980 }}><ImportSection /></section> : tab === 'backup' ? <BackupSettings /> : tab === 'filing' ? <FilingPage /> : tab === 'workflows' ? <WorkflowsPage /> : tab === 'reminders' ? <RemindersPage /> : tab === 'sources' ? <SourcesPage mailAllowed={true} /> : tab === 'ai' ? <AiPage /> : <GeneralSettings />}
    </section>
  )
}

type Space = { id: string; name: string; kind: string; access: string; members: { user_id: string; name: string; access: string }[] }
type Me = { id: string; name: string; login: string; is_admin: boolean; auth: string; spaces: Space[] }
type User = { id: string; name: string; login: string; is_admin: boolean; active: boolean; has_password: boolean }

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${path}`, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
  return r.json()
}

/** Administration › People: who may sign in, who is an administrator; deactivating keeps everything a person stored. */
function PeopleSettings() {
  const [users, setUsers] = useState<User[]>([])
  const [nu, setNu] = useState({ name: '', login: '', password: '' })
  const load = async () => setUsers((await call<{ items: User[] }>('GET', '/users')).items)
  useEffect(() => { load().catch(e => toast(String(e))) }, [])
  const act = (fn: () => Promise<unknown>) => async () => { try { await fn(); toast(t('saved')); await load() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`); await load() } }
  const save = (u: User, change: Partial<User>) => act(() => call('POST', '/users', { id: u.id, name: u.name, login: u.login, is_admin: u.is_admin, active: u.active, ...change }))()
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <h2>{t('people')}</h2>
      <div className="small muted">{t('adminHint')}</div>
      {users.map(u => (
        <div key={u.id} className="card row">
          <b className="grow">{u.name}</b>
          <span className="muted small">{u.login}{u.has_password ? '' : ` · ${t('noPassword')}`}</span>
          <label className="check"><input type="checkbox" checked={u.is_admin} onChange={e => save(u, { is_admin: e.target.checked })} />{t('roleAdmin')}</label>
          <label className="check"><input type="checkbox" checked={u.active} onChange={e => save(u, { active: e.target.checked })} />{t('active')}</label>
        </div>
      ))}
      <form className="row" onSubmit={e => { e.preventDefault(); act(() => call('POST', '/users', nu))().then(() => setNu({ name: '', login: '', password: '' })) }}>
        <input className="field" style={{ width: 160 }} placeholder={t('name')} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} aria-label={t('name')} />
        <input className="field" style={{ width: 140 }} placeholder={t('user')} value={nu.login} onChange={e => setNu({ ...nu, login: e.target.value })} aria-label={t('user')} />
        <input className="field" style={{ width: 180 }} type="password" placeholder={t('password')} value={nu.password} onChange={e => setNu({ ...nu, password: e.target.value })} aria-label={t('password')} />
        <button className="btn">{t('create')}</button>
      </form>
      <div className="small muted">{t('authHint')}</div>
    </section>
  )
}

function GeneralSettings() {
  const [me, setMe] = useState<Me | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [entity, setEntity] = useState('')
  const load = async () => {
    const m = await call<Me>('GET', '/me')
    setMe(m)
    if (m.is_admin) setUsers((await call<{ items: User[] }>('GET', '/users')).items)
  }
  useEffect(() => { load().catch(e => toast(String(e))) }, [])
  const act = (fn: () => Promise<unknown>) => async () => { try { await fn(); toast(t('saved')); load() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } }
  if (!me) return null
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <div className="row">
        <span className="muted small grow">{me.name} · {me.auth === 'none' ? t('singleUser') : me.login}</span>
        <label className="row small">{t('language')}
          <select className="field" style={{ width: 160 }} value={getLang()} onChange={e => void setLang(e.target.value)} aria-label={t('language')}>
            {LANGUAGES.map(code => <option key={code} value={code}>{languageName(code)}</option>)}
          </select>
        </label>
      </div>
      <AccountSecurity />
      <div className="col">
        <h2>{t('spaces')}</h2>
        <div className="small muted">{t('spacesHint')}</div>
        {me.spaces.map(s => (
          <div key={s.id} className="card col">
            <div className="row"><b className="grow">{s.name}</b><span className="chip">{s.kind === 'personal' ? t('personal') : t('entity')}</span><span className="chip">{t(`acc_${s.access}` as never)}</span></div>
            <div className="row small">
              {s.members.map(mm => <span key={mm.user_id} className="chip">{mm.name}: {t(`acc_${mm.access}` as never)}<button className="x" aria-label={t('remove')} onClick={act(() => call('POST', `/spaces/${s.id}/members`, { user_id: mm.user_id, access: 'none' }))}>×</button></span>)}
              {(s.access === 'owner' || s.access === 'write' || me.is_admin) && users.length > 0 && (
                <select className="field" style={{ width: 220 }} value="" aria-label={t('share')} onChange={e => { const [uid, acc] = e.target.value.split('|'); if (uid) act(() => call('POST', `/spaces/${s.id}/members`, { user_id: uid, access: acc }))() }}>
                  <option value="">{t('share')}…</option>
                  {users.filter(u => u.id !== me.id && !s.members.some(mm => mm.user_id === u.id)).flatMap(u => [
                    <option key={u.id + 'r'} value={`${u.id}|read`}>{u.name}: {t('acc_read')}</option>,
                    <option key={u.id + 'w'} value={`${u.id}|write`}>{u.name}: {t('acc_write')}</option>])}
                </select>
              )}
            </div>
          </div>
        ))}
        <form className="row" onSubmit={e => { e.preventDefault(); if (entity.trim()) act(() => call('POST', '/entities', { name: entity.trim() }))().then(() => setEntity('')) }}>
          <input className="field" style={{ width: 260 }} value={entity} placeholder={t('newEntity')} onChange={e => setEntity(e.target.value)} aria-label={t('newEntity')} />
          <button className="btn">{t('create')}</button>
        </form>
      </div>
    </section>
  )
}
