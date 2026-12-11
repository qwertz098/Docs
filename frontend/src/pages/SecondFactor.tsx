// Second factor: the second step of the sign-in, setting up passkeys and an authenticator app, recovery codes, and the
// list in Settings › General. Passkeys go through the browser's WebAuthn; the server checks them (py_webauthn).
import { useEffect, useState } from 'react'
import { fmtDate, t } from '../i18n'
import { afterUndo, toast } from '../ui'

type Factor = { id: string; kind: 'passkey' | 'totp'; name: string; created_at: string; last_used_at?: string | null }
type Account = { required: boolean; items: Factor[]; recovery_left: number; auth: string }

async function post<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/v1${path}`, { method: 'POST', headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(j.detail ?? r.statusText)
  return j as T
}

// --- WebAuthn: JSON (base64url) ↔ browser structures -------------------------------------------------------------
const toBuf = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((s.length + 3) % 4)), c => c.charCodeAt(0)).buffer
const toB64 = (b: ArrayBuffer) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
type Json = Record<string, any> // eslint-disable-line @typescript-eslint/no-explicit-any

export const passkeysAvailable = () => typeof window !== 'undefined' && !!window.PublicKeyCredential && window.isSecureContext

async function createPasskey(o: Json): Promise<Json> {
  const cred = await navigator.credentials.create({ publicKey: {
    ...o, challenge: toBuf(o.challenge), user: { ...o.user, id: toBuf(o.user.id) },
    excludeCredentials: (o.excludeCredentials ?? []).map((c: Json) => ({ ...c, id: toBuf(c.id) })),
  } as PublicKeyCredentialCreationOptions }) as PublicKeyCredential | null
  if (!cred) throw new Error(t('passkeyCancelled'))
  const r = cred.response as AuthenticatorAttestationResponse
  return { id: cred.id, rawId: toB64(cred.rawId), type: cred.type, clientExtensionResults: cred.getClientExtensionResults(),
    response: { clientDataJSON: toB64(r.clientDataJSON), attestationObject: toB64(r.attestationObject), transports: r.getTransports?.() ?? [] } }
}

async function getPasskey(o: Json): Promise<Json> {
  const cred = await navigator.credentials.get({ publicKey: {
    ...o, challenge: toBuf(o.challenge), allowCredentials: (o.allowCredentials ?? []).map((c: Json) => ({ ...c, id: toBuf(c.id) })),
  } as PublicKeyCredentialRequestOptions }) as PublicKeyCredential | null
  if (!cred) throw new Error(t('passkeyCancelled'))
  const r = cred.response as AuthenticatorAssertionResponse
  return { id: cred.id, rawId: toB64(cred.rawId), type: cred.type, clientExtensionResults: cred.getClientExtensionResults(),
    response: { clientDataJSON: toB64(r.clientDataJSON), authenticatorData: toB64(r.authenticatorData), signature: toB64(r.signature),
      userHandle: r.userHandle ? toB64(r.userHandle) : null } }
}

const deviceName = () => /iPhone|iPad/.test(navigator.userAgent) ? 'iPhone' : /Android/.test(navigator.userAgent) ? 'Android'
  : /Windows/.test(navigator.userAgent) ? 'Windows' : /Mac/.test(navigator.userAgent) ? 'Mac' : 'Passkey'

// --- pieces ------------------------------------------------------------------------------------------------------

export function RecoveryCodes({ codes, onClose }: { codes: string[]; onClose: () => void }) {
  return (
    <div className="card col recovery">
      <b>{t('recoveryTitle')}</b>
      <div className="small muted">{t('recoveryHint')}</div>
      <pre className="mono">{codes.join('\n')}</pre>
      <div className="row">
        <button className="btn" onClick={() => navigator.clipboard?.writeText(codes.join('\n')).then(() => toast(t('copied')))}>{t('copy')}</button>
        <a className="btn" href={`data:text/plain;charset=utf-8,${encodeURIComponent(`Docs – ${t('recoveryTitle')}\n\n${codes.join('\n')}\n`)}`} download="docs-recovery-codes.txt">{t('download')}</a>
        <button className="btn primary" onClick={onClose}>{t('recoverySaved')}</button>
      </div>
    </div>
  )
}

/** Add a passkey or an authenticator app; `onAdded` gets the response (recovery codes the first time). */
export function FactorSetup({ onAdded }: { onAdded: (r: { recovery_codes?: string[] | null }) => void }) {
  const [totp, setTotp] = useState<{ secret: string; qr_svg: string; uri: string } | null>(null)
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const run = async (fn: () => Promise<void>) => { setBusy(true); try { await fn() } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) } finally { setBusy(false) } }
  return (
    <div className="col" style={{ gap: 12 }}>
      <div className="row wrap">
        <button className="btn primary" disabled={busy || !passkeysAvailable()} onClick={() => run(async () => {
          const opts = await post<Json>('/account/2fa/passkey/options')
          onAdded(await post('/account/2fa/passkey', { credential: await createPasskey(opts), name: deviceName() }))
        })}>{t('addPasskey')}</button>
        {!totp && <button className="btn" disabled={busy} onClick={() => run(async () => setTotp(await post('/account/2fa/totp/start')))}>{t('addTotp')}</button>}
      </div>
      {!passkeysAvailable() && <div className="small muted">{t('passkeyNeedsHttps')}</div>}
      {totp && (
        <div className="card col totp-setup">
          <div className="small">{t('totpScan')}</div>
          <div className="row" style={{ alignItems: 'flex-start' }}>
            <div className="qr" dangerouslySetInnerHTML={{ __html: totp.qr_svg }} />
            <div className="col small" style={{ gap: 6 }}>
              <span className="muted">{t('totpManual')}</span>
              <code className="mono" style={{ wordBreak: 'break-all' }}>{totp.secret.replace(/(.{4})/g, '$1 ').trim()}</code>
              <a href={totp.uri}>{t('totpOpenApp')}</a>
            </div>
          </div>
          <form className="row" onSubmit={e => { e.preventDefault(); run(async () => onAdded(await post('/account/2fa/totp', { code }))) }}>
            <input className="field mono" style={{ width: 140 }} inputMode="numeric" autoComplete="one-time-code" placeholder="123 456" value={code} onChange={e => setCode(e.target.value)} aria-label={t('totpCode')} />
            <button className="btn primary" disabled={busy || code.replace(/\D/g, '').length < 6}>{t('confirm')}</button>
          </form>
        </div>
      )}
    </div>
  )
}

/** The step after the password: passkey or code; or, when a second factor is required and missing, set one up. */
export function SecondStep({ passkey, code, setup, onDone }: { passkey: boolean; code: boolean; setup: boolean; onDone: () => void }) {
  const [value, setValue] = useState('')
  const [err, setErr] = useState('')
  const [codes, setCodes] = useState<string[] | null>(null)
  if (codes) return <RecoveryCodes codes={codes} onClose={onDone} />
  if (setup) return (
    <div className="col" style={{ gap: 12 }}>
      <b>{t('setupRequired')}</b>
      <div className="small muted">{t('setupRequiredHint')}</div>
      <FactorSetup onAdded={r => (r.recovery_codes ? setCodes(r.recovery_codes) : onDone())} />
    </div>
  )
  const go = async (fn: () => Promise<unknown>) => { setErr(''); try { await fn(); onDone() } catch (e) { setErr((e as Error).message) } }
  return (
    <div className="col" style={{ gap: 12 }}>
      <b>{t('secondStep')}</b>
      {passkey && <button className="btn primary" onClick={() => go(async () => {
        const opts = await post<Json>('/auth/2fa/passkey/options')
        await post('/auth/2fa/passkey', { credential: await getPasskey(opts) })
      })}>{t('usePasskey')}</button>}
      {code && <form className="row" onSubmit={e => { e.preventDefault(); go(() => post('/auth/2fa/code', { code: value })) }}>
        <input className="field mono grow" autoFocus={!passkey} inputMode="text" autoComplete="one-time-code" placeholder={t('codeOrRecovery')} value={value} onChange={e => setValue(e.target.value)} aria-label={t('codeOrRecovery')} />
        <button className="btn">{t('confirm')}</button>
      </form>}
      {err && <div className="warn">{err}</div>}
    </div>
  )
}

/** Settings › General: my second factors. */
export function AccountSecurity() {
  const [acc, setAcc] = useState<Account | null>(null)
  const [codes, setCodes] = useState<string[] | null>(null)
  const load = () => fetch('/api/v1/account/2fa').then(r => (r.ok ? r.json() : null)).then(setAcc).catch(() => {})
  useEffect(() => { load() }, [])
  if (!acc || acc.auth !== 'local') return null
  const added = (r: { recovery_codes?: string[] | null }) => { toast(t('saved')); if (r.recovery_codes) setCodes(r.recovery_codes); load() }
  return (
    <div className="col">
      <h2>{t('signInSecurity')}</h2>
      <div className="small muted">{acc.required ? t('twofaRequired') : t('twofaOptional')}</div>
      {codes && <RecoveryCodes codes={codes} onClose={() => setCodes(null)} />}
      {acc.items.map(f => (
        <div key={f.id} className="card row">
          <span>{f.kind === 'passkey' ? '🔑' : '⏱'}</span>
          <b className="grow">{f.kind === 'passkey' ? `${t('passkey')} · ${f.name}` : t('authenticatorApp')}</b>
          <span className="small muted">{t('addedOn', fmtDate(f.created_at))}{f.last_used_at ? ` · ${t('lastUsed', fmtDate(f.last_used_at))}` : ''}</span>
          <button className="btn ghost danger" aria-label={t('remove')} onClick={() => afterUndo(t('removedToast', f.kind === 'passkey' ? f.name : t('authenticatorApp')), f.id, async () => {
            const r = await fetch(`/api/v1/account/2fa/${f.id}`, { method: 'DELETE' })
            if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
            load()
          })}>×</button>
        </div>
      ))}
      <FactorSetup onAdded={added} />
      {acc.items.length > 0 && (
        <div className="row small">
          <span className="muted grow">{t('recoveryLeft', acc.recovery_left)}</span>
          <button className="btn sm" onClick={async () => { try { setCodes((await post<{ recovery_codes: string[] }>('/account/2fa/recovery')).recovery_codes); load() } catch (e) { toast(String(e)) } }}>{t('recoveryNew')}</button>
        </div>
      )}
    </div>
  )
}
