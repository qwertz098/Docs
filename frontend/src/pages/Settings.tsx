// Settings: personal tabs (general, sources, filing, workflows, reminders) and, for administrators, the
// administration (people, AI, backup, import, quarantine, apps, bank codes, text recognition languages).
import { lazy, Suspense, useEffect, useState } from 'react'
import { Link, NavLink, useParams } from 'react-router-dom'
import { api, type Letterhead, type PdfPassword, type User } from '../api'
import { PasswordForm } from '../components/Auth'
import { Dialog, confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox, Load, NotFound } from '../components/Load'
import { http } from '../lib/http'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { canSignOut, chooseLang, loadMe, managesPasswords, proxyMode, useMe, viaSession, type Space } from '../lib/session'
import { signOut } from '../lib/signout'
import { useUnsaved } from '../lib/unsaved'
import { toast, toastError, useHidden } from '../lib/toast'
import { fmtDate, getLang, LANGUAGES, languageName, t, tMaybe, type Key } from '../i18n'
import { DesktopDevices } from './Devices'
import { FilingPage } from './Filing'
import { GroupsSettings } from './Groups'
import { LearnedPage } from './Learned'
import { RemindersPage } from './Reminders'
import { SourcesPage } from './Sources'
import { WorkflowsPage } from './Workflows'

const AiPage = lazy(() => import('./Ai').then(m => ({ default: m.AiPage })))
const BackupSettings = lazy(() => import('./Backup').then(m => ({ default: m.BackupSettings })))
const ImportSection = lazy(() => import('./Import').then(m => ({ default: m.ImportSection })))
const QuarantinePage = lazy(() => import('./Quarantine').then(m => ({ default: m.QuarantinePage })))
const AppsPage = lazy(() => import('./Apps').then(m => ({ default: m.AppsPage })))
const BankCodes = lazy(() => import('./BankCodes').then(m => ({ default: m.BankCodes })))
const OcrLanguages = lazy(() => import('./OcrLanguages').then(m => ({ default: m.OcrLanguages })))

const TABS: [string, Key][] = [['', 'general'], ['sources', 'sourcesNav'], ['filing', 'filing'], ['workflows', 'workflows'], ['reminders', 'reminders'], ['learned', 'rv3Learned']]
// Only for the administrator role.
const ADMIN_TABS: [string, Key][] = [['people', 'people'], ['ai', 'ai'], ['backup', 'backups'], ['import', 'importNav'], ['quarantine', 'quarantine'], ['apps', 'appsNav'], ['bank-codes', 'bankCodes'], ['ocr-languages', 'ocrLangNav']]
// The help topic that explains each tab (General has one "?" per section instead).
const HELP: Record<string, string> = { learned: 'learned', sources: 'mail', filing: 'filing', workflows: 'workflows', reminders: 'reminders', people: 'people', ai: 'ai', backup: 'backup', import: 'import', quarantine: 'security', apps: 'apps', 'bank-codes': 'pay', 'ocr-languages': 'languages' }

export function SettingsPage() {
  const { tab = '' } = useParams()
  const me = useMe()
  useEffect(() => { if (!me) loadMe().catch(() => undefined) }, [me])
  const all = [...TABS, ...ADMIN_TABS]
  const label = all.find(([k]) => k === tab)?.[1]
  usePageTitle(label ? `${t(label)} · ${t('settings')}` : t('settings'))
  if (!label) return <NotFound />
  const admin = !!me?.is_admin
  const link = ([k, l]: [string, Key]) => <NavLink key={k} end to={`/settings${k ? '/' + k : ''}`} className={({ isActive }) => `settings-tab${isActive ? ' active' : ''}`}>{t(l)}</NavLink>
  const adminOnly = ADMIN_TABS.some(([k]) => k === tab)
  const body = adminOnly && me && !admin ? <ErrorBox error={new Error(t('adminOnly'))} />
    : tab === 'people' ? <PeopleSettings />
      : tab === 'import' ? <section className="col" style={{ maxWidth: 980 }}><ImportSection /></section>
        : tab === 'backup' ? <BackupSettings />
          : tab === 'quarantine' ? <QuarantinePage />
          : tab === 'apps' ? <AppsPage />
            : tab === 'bank-codes' ? <BankCodes />
            : tab === 'ocr-languages' ? <OcrLanguages />
              : tab === 'filing' ? <FilingPage />
                : tab === 'workflows' ? <WorkflowsPage />
                  : tab === 'reminders' ? <RemindersPage />
                    : tab === 'sources' ? <SourcesPage mailAllowed={true} />
                      : tab === 'learned' ? <LearnedPage />
                      : tab === 'ai' ? <AiPage /> : <GeneralSettings />
  return (
    <section className="col" style={{ gap: 18, maxWidth: 1100 }}>
      <div className="page-head"><h1>{t('settings')}</h1>{HELP[tab] && <HelpLink topic={HELP[tab]} />}</div>
      <nav className="settings-tabs" aria-label={t('settings')}>
        <div className="settings-tab-group">{TABS.map(link)}</div>
        {admin && <div className="settings-tab-group admin-tabs" role="group" aria-label={t('administration')}><span className="admin-label small muted" aria-hidden="true">{t('administration')}</span>{ADMIN_TABS.map(link)}</div>}
      </nav>
      <Suspense fallback={<p className="muted loading" role="status">{t('loading')}</p>}>{body}</Suspense>
    </section>
  )
}

/** Administration › People: who may sign in, who is an administrator; deactivating keeps everything a person stored. */
function PeopleSettings() {
  const me = useMe()
  const users = useLoad(async () => (await api.users()).items, [])
  const [nu, setNu] = useState({ name: '', login: '', password: '', email: '', admin_password: '' })
  const [reset, setReset] = useState<User | null>(null)
  const [busy, run] = useBusy()
  const managed = managesPasswords(me)
  const external = proxyMode(me) === 'external'
  const authelia = proxyMode(me) === 'authelia'
  useUnsaved(!!(nu.name || nu.login || nu.password || nu.email))
  const save = (u: User, change: Partial<User>, undoText: string) => run(async () => {
    await api.saveUser({ id: u.id, name: u.name, login: u.login, is_admin: u.is_admin, active: u.active, ...change })
    users.reload()
    toast(undoText, () => { api.saveUser({ id: u.id, name: u.name, login: u.login, is_admin: u.is_admin, active: u.active }).then(users.reload).catch(toastError) })
  })
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <h2>{t('people')}</h2>
      <div className="small muted">{external ? t('peopleExternal') : t('adminHint')}</div>
      <Load state={users}>{list => <>
        {list.map(u => (
          <div key={u.id} className="card row">
            <b className="grow">{u.name}</b>
            <span className="muted small">{u.login}{u.email ? ` · ${u.email}` : ''}{managed && !u.has_password ? ` · ${t('noPassword')}` : ''}{u.must_change_password ? ` · ${t('mustChangePassword')}` : ''}</span>
            <label className="check"><input type="checkbox" checked={u.is_admin} disabled={busy} onChange={e => save(u, { is_admin: e.target.checked }, t(e.target.checked ? 'adminOnToast' : 'adminOffToast', u.name))} />{t('roleAdmin')}</label>
            <label className="check"><input type="checkbox" checked={u.active} disabled={busy} onChange={e => save(u, { active: e.target.checked }, t(e.target.checked ? 'activeOnToast' : 'activeOffToast', u.name))} />{t('active')}</label>
            {managed && <button className="btn sm" onClick={() => setReset(u)}>{t('resetPassword')}</button>}
          </div>
        ))}
      </>}</Load>
      {!external && (
        <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { await api.saveUser({ name: nu.name, login: nu.login, password: nu.password || undefined, admin_password: nu.password ? nu.admin_password : undefined, email: nu.email || undefined }); setNu({ name: '', login: '', password: '', email: '', admin_password: '' }); users.reload() }, t('saved')) }}>
          <input className="field" style={{ width: 160 }} autoComplete="off" placeholder={t('name')} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} aria-label={t('name')} />
          <input className="field" style={{ width: 140 }} autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder={t('user')} value={nu.login} onChange={e => setNu({ ...nu, login: e.target.value })} aria-label={t('user')} />
          <input className="field" style={{ width: 200 }} type="email" autoComplete="off" required={authelia} placeholder={authelia ? `${t('email')} *` : t('email')} title={authelia ? t('rvEmailForAuthelia') : undefined} value={nu.email} onChange={e => setNu({ ...nu, email: e.target.value })} aria-label={t('email')} />
          {managed && <input className="field" style={{ width: 180 }} type="password" autoComplete="new-password" placeholder={t('passwordOneTimeNew')} title={t('passwordOneTimeNew')} value={nu.password} onChange={e => setNu({ ...nu, password: e.target.value })} aria-label={t('password')} />}
          {managed && nu.password && <input className="field" style={{ width: 180 }} type="password" autoComplete="current-password" placeholder={t('yourPassword')} title={t('rvAdminPasswordHint')} value={nu.admin_password} onChange={e => setNu({ ...nu, admin_password: e.target.value })} aria-label={t('yourPassword')} />}
          <button className="btn" disabled={busy || !nu.name || !nu.login || (authelia && !nu.email) || (!!nu.password && !nu.admin_password)}>{t('create')}</button>
        </form>
      )}
      <div className="small muted">{t('authHint')}{authelia ? ` ${t('rvEmailForAuthelia')}` : ''}</div>
      {users.data && <GroupsSettings users={users.data} />}
      {reset && <ResetPassword user={reset} onClose={() => setReset(null)} />}
      {proxyMode(me) === 'authelia' && <SignInMessages />}
    </section>
  )
}

/** The administrator confirms with their own password; the one-time password is shown exactly once. */
function ResetPassword({ user, onClose }: { user: User; onClose: () => void }) {
  const [pw, setPw] = useState('')
  const [otp, setOtp] = useState<string | null>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  // The one-time password is shown exactly once: closing (Esc, background) asks first.
  const close = async () => { if (!otp || await confirmDialog(t('rvOneTimeClose'), { text: t('oneTimeOnce'), ok: t('rvCloseAnyway') })) onClose() }
  return (
    <Dialog labelledBy="reset-title" onClose={() => { close().catch(() => undefined) }} className="ask">
      <div className="col">
        <h2 id="reset-title">{t('resetPasswordFor', user.name)}</h2>
        {otp ? <>
          <p className="small" style={{ margin: 0 }}>{t('oneTimeHint', user.login)}</p>
          <div className="row"><code className="mono otp" aria-label={t('oneTimePassword')}>{otp}</code>
            <button className="btn sm" onClick={() => navigator.clipboard?.writeText(otp).then(() => toast(t('copied'))).catch(() => undefined)}>{t('copy')}</button></div>
          <p className="small warn-text" style={{ margin: 0 }}>{t('oneTimeOnce')}</p>
          <div className="row dlg-actions"><button className="btn primary" onClick={onClose}>{t('done')}</button></div>
        </> : (
          <form className="col" onSubmit={async e => {
            e.preventDefault(); setBusy(true); setErr('')
            try { setOtp((await api.resetPassword(user.id, pw)).one_time_password); setPw('') } catch (x) { setErr((x as { code?: string }).code === 'bad_password' ? t('badPassword') : (x as Error).message) } finally { setBusy(false) }
          }}>
            <p className="small muted" style={{ margin: 0 }}>{t('resetPasswordHint')}</p>
            <label className="f">{t('yourPassword')}<input className="field" type="password" autoComplete="current-password" autoFocus value={pw} onChange={e => setPw(e.target.value)} /></label>
            {err && <div className="warn" role="alert">{err}</div>}
            <div className="row dlg-actions">
              <button type="button" className="btn ghost" onClick={onClose}>{t('cancel')}</button>
              <button className="btn primary" disabled={busy || !pw}>{t('resetPassword')}</button>
            </div>
          </form>
        )}
      </div>
    </Dialog>
  )
}

/** Without mail the sign-in service writes its messages (confirmation codes) to a file; administrators pass them on. */
function SignInMessages() {
  const msgs = useLoad(async () => (await api.signInMessages()).items, [])
  return (
    <div className="col">
      <div className="row"><h2 className="grow">{t('signInMessages')}</h2><button className="btn sm ghost" onClick={msgs.reload}>{t('refresh')}</button></div>
      <div className="small muted">{t('signInMessagesHint')}</div>
      <Load state={msgs} empty={t('signInMessagesNone')}>{list => list.map((m, i) => (
        <details key={i} className="card">
          <summary><b>{m.subject}</b> · {m.recipient} · <span className="small muted">{fmtDate(m.time, true)}</span></summary>
          <pre className="textbox" style={{ marginTop: 8 }}>{m.body}</pre>
        </details>
      ))}</Load>
    </div>
  )
}

// Countries offered for the tax year (the server knows the tax year start; every other country: 1 January).
const COUNTRIES = ['AT', 'AU', 'BE', 'BG', 'CA', 'CH', 'CN', 'CY', 'CZ', 'DE', 'DK', 'EE', 'ES', 'FI', 'FR', 'GB', 'GR', 'HK', 'HR', 'HU', 'IE',
  'IN', 'IS', 'IT', 'JP', 'KR', 'LI', 'LT', 'LU', 'LV', 'MC', 'MT', 'NL', 'NO', 'NZ', 'PH', 'PL', 'PT', 'RO', 'SE', 'SI', 'SK', 'TW', 'US', 'ZA']
type Region = { country?: string | null; stored: boolean; tax_year_start: string; current: [string, string]; last: [string, string] }

/** The country: tax year of the built-in tax views, IBANs abroad. Not set: from the language setting. */
function CountrySetting() {
  const state = useLoad(() => http.get<Region>('/settings/region'), [])
  const [busy, run] = useBusy()
  const names = (() => { try { return new Intl.DisplayNames([getLang()], { type: 'region' }) } catch { return null } })()
  const name = (c: string) => names?.of(c) ?? c
  const save = (country: string) => run(async () => { await http.post('/settings/region', { country: country || null }); state.reload() }, t('saved'))
  return (
    <Load state={state}>{r => (
      <div className="col" style={{ gap: 6 }}>
        <div className="row">
          <label className="row small grow">{t('country')}
            <select className="field" style={{ width: 240 }} disabled={busy} value={r.stored ? r.country ?? '' : ''} onChange={e => save(e.target.value)}>
              <option value="">{t('countryFromLocale', r.country ? name(r.country) : '—')}</option>
              {[...COUNTRIES].sort((a, b) => name(a).localeCompare(name(b))).map(c => <option key={c} value={c}>{name(c)}</option>)}
            </select>
          </label>
          <HelpLink topic="pay" />
        </div>
        <div className="small muted">{t('countryHint')} {t('taxYear', fmtDate(r.current[0]), fmtDate(r.current[1]))}</div>
      </div>
    )}</Load>
  )
}

function GeneralSettings() {
  const me = useMe()
  const users = useLoad(async () => (me?.is_admin ? (await api.users()).items : []), [me?.is_admin])
  const groups = useLoad(async () => (await api.groups()).items, [])
  const [entity, setEntity] = useState('')
  const [pwOpen, setPwOpen] = useState(false)
  const [busy, run] = useBusy()
  const hidden = useHidden()
  if (!me) return <p className="muted loading" role="status">{t('loading')}</p>
  const reloadMe = () => { loadMe().catch(toastError) }
  return (
    <section className="col" style={{ gap: 22, maxWidth: 980 }}>
      <div className="row">
        <span className="muted small grow">{me.name} · {me.auth === 'none' ? t('singleUser') : me.login}</span>
        <label className="row small">{t('language')}
          <select className="field" style={{ width: 160 }} value={getLang()} onChange={e => void chooseLang(e.target.value)}>
            {LANGUAGES.map(code => <option key={code} value={code}>{languageName(code)}</option>)}
          </select>
        </label>
        <HelpLink topic="languages" />
      </div>
      <CountrySetting />
      {canSignOut(me) && (
        <div className="col">
          <div className="row"><h2 className="grow">{t('signInSection')}</h2><HelpLink topic="security" /></div>
          {managesPasswords(me) && (pwOpen
            ? <div className="card col"><b>{t('changePassword')}</b><PasswordForm onDone={() => { setPwOpen(false); toast(t('passwordChanged')) }} /></div>
            : null)}
          <div className="row">
            {managesPasswords(me) && !pwOpen && <button className="btn" onClick={() => setPwOpen(true)}>{t('changePassword')}</button>}
            {me.auth_portal_url && <a className="btn" href={me.auth_portal_url} target="_blank" rel="noreferrer">{t('secondFactorSetup')} ↗</a>}
            <button className="btn" onClick={() => signOut().catch(toastError)}>{t('signOut')}</button>
            {viaSession(me) && <button className="btn ghost" onClick={async () => { if (await confirmDialog(t('signOutAll'), { text: t('signOutAllHint'), ok: t('signOutAll') })) signOut(true).catch(toastError) }}>{t('signOutAll')}</button>}
          </div>
          {me.auth_portal_url && <div className="small muted">{t('secondFactorHint')}</div>}
        </div>
      )}
      <DesktopDevices />
      {me.drop_folder && (
        <div className="col">
          <div className="row"><h2 className="grow">{t('grpDropFolder')}</h2><HelpLink topic="scan" /></div>
          <div className="card row"><code className="mono break grow">{me.drop_folder}</code>
            <button className="btn sm" onClick={() => navigator.clipboard?.writeText(me.drop_folder!).then(() => toast(t('copied'))).catch(() => undefined)}>{t('copy')}</button></div>
          <div className="small muted">{t('grpDropFolderHint')}</div>
        </div>
      )}
      <div className="col">
        <div className="row"><h2 className="grow">{t('spaces')}</h2><HelpLink topic="people" /></div>
        <div className="small muted">{t('spacesHint')}</div>
        {users.error ? <ErrorBox error={users.error} onRetry={users.reload} /> : null}
        {me.spaces.map(s => (
          <div key={s.id} className="card col">
            <div className="row"><b className="grow">{s.kind === 'inbox' ? t('grpSharedInbox') : s.name}</b><span className="chip">{s.kind === 'personal' ? t('personal') : s.kind === 'inbox' ? t('grpSharedInbox') : t('entity')}</span><span className="chip">{tMaybe(`acc_${s.access}`) ?? s.access}</span></div>
            {s.kind === 'inbox' ? <div className="small muted">{t('grpSharedInboxSpaceHint')}</div> : <>
            <div className="row small">
              {s.members.filter(mm => !hidden.has(`${s.id}:${mm.user_id}`)).map(mm => (
                <span key={mm.user_id} className="chip">{mm.name}: {tMaybe(`acc_${mm.access}`) ?? mm.access}
                  {(s.kind === 'personal' ? s.access === 'owner' : s.access === 'write' || me.is_admin) && <button className="x" aria-label={t('removeMember', mm.name, s.name)} title={t('remove')}
                    onClick={() => run(async () => {  // the right ends at once; undo gives it back
                      await http.post(`/spaces/${s.id}/members`, { user_id: mm.user_id, access: 'none' }); reloadMe()
                      toast(t('memberRemovedToast', mm.name, s.name), () => { http.post(`/spaces/${s.id}/members`, { user_id: mm.user_id, access: mm.access }).then(reloadMe).catch(toastError) })
                    })}>×</button>}
                </span>
              ))}
              {(s.access === 'owner' || s.access === 'write' || me.is_admin) && s.kind !== 'inbox' && (users.data ?? []).length > 0 && (
                <select className="field" style={{ width: 220 }} value="" disabled={busy} aria-label={t('shareSpace', s.name)} onChange={e => { const [uid, acc] = e.target.value.split('|'); if (uid) run(async () => { await http.post(`/spaces/${s.id}/members`, { user_id: uid, access: acc }); reloadMe() }, t('saved')) }}>
                  <option value="">{t('share')}…</option>
                  {(users.data ?? []).filter(u => u.id !== me.id && !s.members.some(mm => mm.user_id === u.id)).flatMap(u => [
                    <option key={u.id + 'r'} value={`${u.id}|read`}>{u.name}: {t('acc_read')}</option>,
                    <option key={u.id + 'w'} value={`${u.id}|write`}>{u.name}: {t('acc_write')}</option>])}
                </select>
              )}
            </div>
            <SpaceGroups space={s} groups={groups.data ?? []} mayShare={s.kind === 'personal' ? s.access === 'owner' : s.access === 'write' || me.is_admin} onChange={reloadMe} />
            {(s.kind === 'personal' ? s.access === 'owner' : s.access === 'write') && <SpaceLetterhead space={s} />}
            </>}
            {(s.access === 'owner' || s.access === 'write' || me.is_admin) && <SpacePdfPasswords space={s} />}
          </div>
        ))}
        <form className="row" onSubmit={e => { e.preventDefault(); if (entity.trim()) run(async () => { await http.post('/entities', { name: entity.trim() }); setEntity(''); reloadMe() }, t('saved')) }}>
          <input className="field" style={{ width: 260 }} value={entity} placeholder={t('newEntity')} onChange={e => setEntity(e.target.value)} aria-label={t('newEntity')} />
          <button className="btn" disabled={busy || !entity.trim()}>{t('create')}</button>
        </form>
      </div>
    </section>
  )
}

const HEAD_FIELDS: [keyof Letterhead, Key, string][] = [['name', 'name', 'organization'], ['street', 'rpStreet', 'street-address'], ['postal_code', 'rpPostal', 'postal-code'],
  ['city', 'rpCity', 'address-level2'], ['country', 'country', 'country-name'], ['email', 'email', 'email'], ['phone', 'phone', 'tel'], ['signature', 'rpSignature', 'name']]

/** The address replies written in this space are signed with (own personal space, or an entity one may write in). */
function SpaceLetterhead({ space }: { space: Space }) {
  const [x, setX] = useState<Letterhead | null>(null)
  const [start, setStart] = useState<Letterhead | null>(null)
  const [busy, run] = useBusy()
  useUnsaved(!!x && !!start && JSON.stringify(x) !== JSON.stringify(start))
  if (!x) return <div className="row small"><button className="btn sm ghost" onClick={() => run(async () => { const h = await api.letterhead(space.id); setX(h); setStart(h) })}>✉ {t('rpAddress')}</button></div>
  return (
    <form className="col" style={{ gap: 6 }} onSubmit={e => { e.preventDefault(); run(async () => { const { stored: _s, may_edit: _m, ...b } = x; void _s; void _m; const h = await api.saveLetterhead(b); setX(null); setStart(h) }, t('saved')) }}>
      <b className="small">✉ {t('rpAddress')}</b>
      <div className="small muted">{t('rpAddressHint')}</div>
      <div className="kv">{HEAD_FIELDS.map(([k, label, auto]) => (
        <label key={k} className="f">{t(label)}<input className="field" autoComplete={auto} value={String(x[k] ?? '')} placeholder={k === 'name' ? space.name : k === 'signature' ? t('rpSignatureHint') : ''}
          onChange={e => setX({ ...x, [k]: e.target.value })} /></label>
      ))}</div>
      <div className="row"><button className="btn primary sm" disabled={busy || !x.may_edit}>{t('save')}</button><button type="button" className="btn ghost sm" onClick={() => setX(null)}>{t('cancel')}</button></div>
    </form>
  )
}

/** Passwords remembered when opening locked PDFs in this space (administrators and who may write in it): by name, with
 * created, last used and documents opened – the value is never sent – and "Forget". */
function SpacePdfPasswords({ space }: { space: Space }) {
  const [items, setItems] = useState<PdfPassword[] | null>(null)
  const [busy, run] = useBusy()
  const load = () => run(async () => setItems(await api.pdfPasswords(space.id)))
  if (!items) return <div className="row small"><button className="btn sm ghost" disabled={busy} onClick={() => void load()}>🔑 {t('pdfPwList')}</button></div>
  return (
    <div className="col pdf-passwords" style={{ gap: 6 }}>
      <b className="small">🔑 {t('pdfPwList')}</b>
      <div className="small muted">{t('pdfPwListHint')}</div>
      {items.length === 0 && <div className="small muted">{t('pdfPwNone')}</div>}
      {items.map(x => (
        <div key={x.id} className="row small" style={{ flexWrap: 'wrap' }}>
          <b>{x.label}</b>
          <span className="chip">{x.scope === 'space' ? t('pdfPwScopeSpace') : x.document_id ? <Link to={`/documents/${x.document_id}`}>{x.document_title ?? t('pdfPwScopeDoc')}</Link> : t('pdfPwScopeDoc')}</span>
          {!x.usable && <span className="chip" style={{ color: 'var(--bad)', borderColor: 'var(--bad)' }}>{t('pdfPwUnusable')}</span>}
          <span className="muted grow">{t('pdfPwCreated', fmtDate(x.created_at), x.created_by)}{x.last_used_at ? ` · ${t('pdfPwUsed', fmtDate(x.last_used_at))}` : ''} · {t('pdfPwOpened', x.opened_count)}{x.scope === 'space' && (x.stored_opened || x.stored_pending) ? ` · ${t(x.stored_pending ? 'pdfStoredPending' : 'pdfStoredOpened', x.stored_opened ?? 0)}` : ''}</span>
          <button className="btn ghost sm" disabled={busy} onClick={async () => {
            if (await confirmDialog(t('pdfPwForget'), { text: `${x.label}: ${t('pdfPwForgetHint')}`, ok: t('pdfPwForget'), danger: true }))
              void run(async () => { await api.forgetPdfPassword(x.id); setItems(await api.pdfPasswords(space.id)) }, t('pdfPwForgotten'))
          }}>{t('pdfPwForget')}</button>
        </div>
      ))}
      <div className="row"><button type="button" className="btn ghost sm" onClick={() => setItems(null)}>{t('close')}</button></div>
    </div>
  )
}

/** The groups with access to a space; who may share it adds or removes them (personal spaces: only the owner). */
function SpaceGroups({ space, groups, mayShare, onChange }: { space: Space; groups: { id: string; name: string }[]; mayShare: boolean; onChange: () => void }) {
  const hidden = useHidden()
  const [busy, run] = useBusy()
  const have = (space.groups ?? []).filter(g => !hidden.has(`sg:${space.id}:${g.group_id}`))
  if (!have.length && (!mayShare || !groups.length)) return null
  return (
    <div className="row small">
      {have.map(g => (
        <span key={g.group_id} className="chip">{t('grpChip', g.name)}: {tMaybe(`acc_${g.access}`) ?? g.access}
          {mayShare && <button className="x" aria-label={t('grpRemoveSpace', space.name, g.name)} title={t('remove')}
            onClick={() => run(async () => {
              await api.spaceGroup(space.id, g.group_id, 'none'); onChange()
              toast(t('grpSpaceRemovedToast', space.name, g.name), () => { api.spaceGroup(space.id, g.group_id, g.access as 'read' | 'write').then(onChange).catch(toastError) })
            })}>×</button>}
        </span>
      ))}
      {mayShare && groups.length > 0 && (
        <select className="field" style={{ width: 220 }} value="" disabled={busy} aria-label={t('grpShareSpace', space.name)} onChange={e => { const [gid, acc] = e.target.value.split('|'); if (gid) run(async () => { await api.spaceGroup(space.id, gid, acc as 'read' | 'write'); onChange() }, t('saved')) }}>
          <option value="">{t('grpShareSpace', space.name)}…</option>
          {groups.flatMap(g => (['read', 'write'] as const).filter(a => (space.groups ?? []).find(x => x.group_id === g.id)?.access !== a).map(a =>
            <option key={g.id + a} value={`${g.id}|${a}`}>{t('grpChip', g.name)}: {t(a === 'read' ? 'acc_read' : 'acc_write')}</option>))}
        </select>
      )}
    </div>
  )
}
