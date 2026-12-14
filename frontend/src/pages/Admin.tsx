// Administration (only for the administrator role; owner, 2026-12-14: „mach mal administration einen eigenen punkt hier
// und damit eine eigene seite"): people, AI, backup, import, quarantine, apps, bank codes, text recognition languages.
// Its own entry in the menu next to Settings; /settings/<tab> of before leads here (lib/admin.ts).
import { lazy, Suspense, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, type User } from '../api'
import { Dialog, confirmDialog } from '../components/Dialog'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox, Load, NotFound } from '../components/Load'
import { ADMIN_TABS } from '../lib/admin'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { loadMe, managesPasswords, proxyMode, useMe } from '../lib/session'
import { useUnsaved } from '../lib/unsaved'
import { toast, toastError } from '../lib/toast'
import { fmtDate, t } from '../i18n'
import { GroupsSettings } from './Groups'
import { TabsNav } from './Settings'

const AiPage = lazy(() => import('./Ai').then(m => ({ default: m.AiPage })))
const BackupSettings = lazy(() => import('./Backup').then(m => ({ default: m.BackupSettings })))
const ImportSection = lazy(() => import('./Import').then(m => ({ default: m.ImportSection })))
const QuarantinePage = lazy(() => import('./Quarantine').then(m => ({ default: m.QuarantinePage })))
const AppsPage = lazy(() => import('./Apps').then(m => ({ default: m.AppsPage })))
const BankCodes = lazy(() => import('./BankCodes').then(m => ({ default: m.BankCodes })))
const OcrLanguages = lazy(() => import('./OcrLanguages').then(m => ({ default: m.OcrLanguages })))

// The help topic that explains each tab.
const HELP: Record<string, string> = { people: 'people', ai: 'ai', backup: 'backup', import: 'import', quarantine: 'security', apps: 'apps', 'bank-codes': 'pay', 'ocr-languages': 'languages' }

export function AdminPage() {
  const { tab = '' } = useParams()
  const me = useMe()
  useEffect(() => { if (!me) loadMe().catch(() => undefined) }, [me])
  const label = ADMIN_TABS.find(([k]) => k === tab)?.[1]
  usePageTitle(label ? `${t(label)} · ${t('administration')}` : t('administration'))
  if (!label) return <NotFound />
  const body = me && !me.is_admin ? <ErrorBox error={new Error(t('adminOnly'))} />
    : tab === 'people' ? <PeopleSettings />
      : tab === 'import' ? <section className="col" style={{ maxWidth: 980 }}><ImportSection /></section>
        : tab === 'backup' ? <BackupSettings />
          : tab === 'quarantine' ? <QuarantinePage />
            : tab === 'apps' ? <AppsPage />
              : tab === 'bank-codes' ? <BankCodes />
                : tab === 'ocr-languages' ? <OcrLanguages /> : <AiPage />
  return (
    <section className="col" style={{ gap: 18, maxWidth: 1100 }}>
      <div className="page-head"><h1>{t('administration')}</h1>{HELP[tab] && <HelpLink topic={HELP[tab]} />}</div>
      {me?.is_admin && <TabsNav label={t('administration')} base="/admin" tabs={ADMIN_TABS} />}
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
