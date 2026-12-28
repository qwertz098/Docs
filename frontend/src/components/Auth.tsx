// Sign-in (one step: login and password), the forced "set a new password" screen, and the form to change one's own
// password. With DOCS_AUTH=proxy the sign-in happens in front of Docs, so none of this is shown there.
import { useEffect, useState } from 'react'
import { ApiError, http } from '../lib/http'
import { appPath, oidcStart, takeSignInError } from '../lib/oidc'
import { signOut } from '../lib/signout'
import { useUnsaved } from '../lib/unsaved'
import { t, tMaybe } from '../i18n'

const MIN = 10

function problem(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.code === 'https_required') return `${t('loginHttps')} (${e.message})`
    if (e.code === 'too_many_attempts') return t('loginTooMany', Number(e.retryAfter ?? 0) || 60)
    if (e.code === 'proxy_auth' || e.code === 'no_auth') return `${t('loginNotHere')} (${e.message})`
    if (e.code === 'bad_password') return t('badPassword')
    if (e.code === 'weak_password') return t('weakPassword', MIN)
    if (e.code === 'same_password') return t('rvSamePassword')
    return e.message
  }
  return (e as Error).message
}

/** What the way back from the sign-in service reported (`?signin_error=`), in the person's language. */
const oidcProblem = (code: string | null) => (code ? tMaybe(`errCode_${code}`) ?? t('errCode_oidc_failed') : '')

/** `note`: why the sign-in is asked for (e.g. a share from the phone waits for it). */
export function Login({ onDone, note }: { onDone: () => void; note?: string }) {
  const [login, setLogin] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState(() => oidcProblem(takeSignInError()))
  const [busy, setBusy] = useState(false)
  const [service, setService] = useState<string | null>(null)
  useEffect(() => {
    let on = true
    http.get<{ oidc: { name: string } | null }>('/auth/options', undefined, { auth: false })
      .then(o => { if (on) setService(o.oidc?.name ?? null) }).catch(() => undefined)  // no answer: the login card is enough
    return () => { on = false }
  }, [])
  return (
    <form className="card col auth-card" aria-labelledby="login-title" onSubmit={async e => {
      e.preventDefault()
      setBusy(true); setErr('')
      try { await http.post('/auth/login', { login, password }, { auth: false }); onDone() } catch (x) { setErr(problem(x)) } finally { setBusy(false) }
    }}>
      <h1 id="login-title">Docs</h1>
      {note && <div className="note" role="status">{note}</div>}
      <label className="f">{t('user')}<input className="field" autoComplete="username" autoFocus value={login} onChange={e => setLogin(e.target.value)} /></label>
      <label className="f">{t('password')}<input className="field" type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} /></label>
      {err && <div className="warn" role="alert">{err}</div>}
      <button className="btn primary" disabled={busy || !login || !password}>{busy ? t('processing') : t('signIn')}</button>
      {service && <>
        <div className="auth-or small muted">{t('oidcOr')}</div>
        <a className="btn" href={oidcStart(appPath())}>{t('oidcSignIn', service)}</a>
      </>}
    </form>
  )
}

/** Settings › General: the person's account at the sign-in service (OpenID Connect), connected or not. Both ways need
 *  the Docs password, so nobody connects their own account at a screen left open. */
export function ServiceAccount({ name, linked, hasPassword, onChange }: { name: string; linked: boolean; hasPassword: boolean; onChange: () => void }) {
  const [open, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const [err, setErr] = useState(() => oidcProblem(takeSignInError()))
  const [busy, setBusy] = useState(false)
  const close = () => { setOpen(false); setPassword(''); setErr('') }
  return (
    <div className="card col" style={{ gap: 10 }}>
      <div className="row">
        <span className="grow">{linked ? t('oidcLinked', name) : t('oidcNotLinked', name)}</span>
        {hasPassword && !open && <button className="btn sm" onClick={() => { setErr(''); setOpen(true) }}>{linked ? t('oidcDisconnect') : t('oidcConnect')}</button>}
      </div>
      {!hasPassword && <div className="small muted">{t('oidcNoPassword', name)}</div>}
      {open && (
        <form className="col" style={{ gap: 10, maxWidth: 420 }} onSubmit={async e => {
          e.preventDefault()
          setBusy(true); setErr('')
          try {
            if (linked) { await http.post('/account/oidc-unlink', { password }, { auth: false }); close(); onChange() }
            else location.assign((await http.post<{ url: string }>('/account/oidc-link', { password }, { auth: false })).url)
          } catch (x) { setErr(problem(x)) } finally { setBusy(false) }
        }}>
          <label className="f">{t('yourPassword')}<input className="field" type="password" autoComplete="current-password" autoFocus value={password} onChange={e => setPassword(e.target.value)} /></label>
          {linked && <div className="small muted">{t('oidcDisconnectHint')}</div>}
          <div className="row">
            <button className="btn primary" disabled={busy || !password}>{busy ? t('processing') : linked ? t('oidcDisconnect') : t('oidcConnect')}</button>
            <button type="button" className="btn ghost" onClick={close}>{t('cancel')}</button>
          </div>
        </form>
      )}
      {err && <div className="warn" role="alert">{err}</div>}
    </div>
  )
}

/** New password twice; `current` is the old (or one-time) password. */
export function PasswordForm({ onDone, forced = false }: { onDone: () => void; forced?: boolean }) {
  const [cur, setCur] = useState('')
  const [next, setNext] = useState('')
  const [again, setAgain] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const mismatch = !!again && next !== again
  useUnsaved(!forced && !!(cur || next || again))
  return (
    <form className="col" style={{ gap: 10, maxWidth: 420 }} onSubmit={async e => {
      e.preventDefault()
      if (next.length < MIN) { setErr(t('weakPassword', MIN)); return }
      if (next === cur) { setErr(t('rvSamePassword')); return }
      if (mismatch) return
      setBusy(true); setErr('')
      try { await http.post('/account/password', { current: cur, new: next }, { auth: false }); setCur(''); setNext(''); setAgain(''); onDone() } catch (x) { setErr(problem(x)) } finally { setBusy(false) }
    }}>
      <label className="f">{forced ? t('passwordOneTime') : t('passwordCurrent')}<input className="field" type="password" autoComplete="current-password" value={cur} onChange={e => setCur(e.target.value)} /></label>
      <label className="f">{t('passwordNew')}<input className="field" type="password" autoComplete="new-password" minLength={MIN} value={next} onChange={e => setNext(e.target.value)} aria-describedby="pw-rule" /></label>
      <label className="f">{t('passwordRepeat')}<input className="field" type="password" autoComplete="new-password" value={again} onChange={e => setAgain(e.target.value)} aria-invalid={mismatch} /></label>
      <div id="pw-rule" className="small muted">{t('passwordRule', MIN)}{!forced && ` ${t('passwordOthersOut')}`}</div>
      {mismatch && <div className="warn small">{t('passwordMismatch')}</div>}
      {err && <div className="warn" role="alert">{err}</div>}
      <div className="row">
        <button className="btn primary" disabled={busy || !cur || !next || mismatch}>{busy ? t('processing') : t('passwordSet')}</button>
        {forced && <button type="button" className="btn ghost" onClick={() => { signOut().catch(() => undefined) }}>{t('signOut')}</button>}
      </div>
    </form>
  )
}

/** After an administrator reset the password: nothing else works until a new one is set. */
export function ForcedPassword({ onDone }: { onDone: () => void }) {
  return (
    <div className="card col auth-card" style={{ maxWidth: 460 }}>
      <h1 id="pw-title">{t('passwordForcedTitle')}</h1>
      <p className="muted" style={{ margin: 0 }}>{t('passwordForcedHint')}</p>
      <PasswordForm forced onDone={onDone} />
    </div>
  )
}
