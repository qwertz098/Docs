// Who is signed in (GET /me), whether Docs answers at all, and the gate in front of the app: the sign-in after an
// expired session, the forced new password. The HTTP client calls into here; the shell shows what is needed.
import { useSyncExternalStore } from 'react'
import { rememberLimits, setOwner } from '../capture/queue'
import { type ApiError, http, setHttpHandlers } from './http'
import { getLang, setLang } from '../i18n'

export type Space = { id: string; name: string; kind: string; access: string; members: { user_id: string; name: string; access: string }[]; groups?: { group_id: string; name: string; access: string }[] }
export type Me = {
  id: string; name: string; login: string; is_admin: boolean; auth: 'none' | 'local' | 'proxy' | string; must_change_password?: boolean; spaces: Space[]
  /** How this request was signed in: own Docs session, the sign-in proxy in front (Authelia …), or no sign-in at all. */
  via?: 'session' | 'proxy' | 'none' | string
  /** The sign-in proxy: authelia (Docs manages the people and writes Authelia's users), external (another service
   *  does), or null (none). */
  auth_provider?: 'authelia' | 'external' | string | null
  /** More than one person: shared master data and workflows are changed by administrators only. */
  several_people?: boolean
  /** The sign-in service's own page (second factor, devices). */
  auth_portal_url?: string | null
  /** The person has a password in Docs (false: they sign in only through the sign-in service). */
  has_password?: boolean
  /** Sign-in with OpenID Connect: the service, and whether the person's account there is connected; null: off. */
  oidc?: { name: string; linked: boolean } | null
  /** Groups the person is in; the personal drop folder (when switched on). */
  groups?: string[]
  drop_folder?: string | null
  /** The app language stored for the person: reminders and notifications reach them in it. */
  lang?: string | null
  /** The largest file Docs takes (MB): shared files are checked against it on the phone already. */
  max_upload_mb?: number
  /** A question gets an answer from the language model (the rules of `ask`): the search field shows the AI symbol. */
  app_documents?: string[]  // apps whose documents the person reads through a group
  ask_ready?: boolean
  /** A language model makes suggestions (custom fields, deadlines with AI). */
  suggest_ready?: boolean
}

function store<T>(initial: T) {
  let value = initial
  const subs = new Set<() => void>()
  return {
    get: () => value,
    set: (v: T) => { if (v !== value) { value = v; subs.forEach(f => f()) } },
    use: () => useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => value),
  }
}

const me = store<Me | null>(null)
export const useMe = me.use
export const getMe = me.get
export const setMe = me.set
/** The sign-in proxy in front of Docs: off, authelia (people managed by Docs) or external (people come from there). */
export const proxyMode = (m: Me | null): string => m?.auth_provider || (m?.auth === 'proxy' ? 'external' : 'off')
/** Passwords are Docs' business (login card, and the Authelia Docs manages) unless an external service owns the people. */
export const managesPasswords = (m: Me | null) => !!m && m.auth !== 'none' && proxyMode(m) !== 'external'
/** Groups may take their members from a sign-in service: the one in front of Docs, or OpenID Connect. */
export const groupsFromService = (m: Me | null) => proxyMode(m) === 'external' || !!m?.oidc
/** There is a session to end (not with a single person without sign-in). */
export const canSignOut = (m: Me | null) => !!m && m.auth !== 'none' && m.via !== 'none'
/** Signed in with a Docs session (not through the proxy): "sign out everywhere" ends all Docs sessions. */
export const viaSession = (m: Me | null) => !!m && (m.via ? m.via === 'session' : m.auth === 'local')
/** One person alone, or an administrator: may change shared things (tags, partners, types, workflows). */
export const canEditShared = (m: Me | null) => !!m && (m.auth === 'none' || m.is_admin || m.several_people === false)

export async function loadMe(): Promise<Me> {
  const m = await http.get<Me>('/me', undefined, { auth: false })
  me.set(m)
  setOwner(m.id)
  rememberLimits(m.max_upload_mb)
  try { localStorage.setItem(VIA_KEY, m.via ?? '') } catch { /* private mode */ }
  if (!m.must_change_password) syncLang(m)
  return m
}

/** The language a person reads reminders in is the one they use the app in. A choice made on this device wins and is
 *  stored for the person; without one this device takes the stored language. */
function syncLang(m: Me) {
  let chosen: string | null = null
  try { chosen = localStorage.getItem('docs.lang') } catch { /* storage blocked */ }
  if (!chosen && m.lang && m.lang !== getLang()) { void setLang(m.lang); return }
  if (m.lang !== getLang()) http.post('/account/language', { lang: getLang() }).catch(() => undefined)
}

/** The language picked in Settings: for this device and, for reminders, for the person. */
export async function chooseLang(code: string): Promise<void> {
  await setLang(code)
  try { const m = await http.post<Me>('/account/language', { lang: getLang() }); me.set({ ...(me.get() ?? m), lang: m.lang }) } catch { /* offline: sent at the next start */ }
}

// --- an ended sign-in at the service in front (M3, M6) ----------------------------------------------------------
// The installed app starts from the service worker's cache, so the sign-in service cannot redirect it. A 401 that
// does not come from Docs (no code: the service answered), or any 401 after a sign-in through the service, therefore
// leaves the app by a plain navigation (/api/v1/auth/return is never served by the service worker): the service shows
// its portal, and afterwards the person is back on the same page. A session Docs ended (session_revoked) goes to
// the service's logout first. At most once a minute, so a broken setup ends on the login card instead of a loop.
const VIA_KEY = 'docs.via', REAUTH_KEY = 'docs.reauthAt'
const lastVia = (): string | null => { try { return localStorage.getItem(VIA_KEY) } catch { return null } }

/** Whether this 401 is the sign-in service's business rather than Docs' login card. */
export function viaService(status: number, code: string | undefined, via: string | null = lastVia()): boolean {
  return status === 401 && (code === undefined || code === 'session_revoked' || via === 'proxy')
}

/** Leave for the sign-in service; false when that was tried less than a minute ago. */
export function reauth(err?: Pick<ApiError, 'code' | 'body'>, now = Date.now()): boolean {
  try {
    const last = Number(sessionStorage.getItem(REAUTH_KEY) || 0)
    if (now - last < 60_000) return false
    sessionStorage.setItem(REAUTH_KEY, String(now))
  } catch { /* storage blocked: go anyway */ }
  const back = `/api/v1/auth/return?to=${encodeURIComponent(location.pathname + location.search)}`
  const logout = err?.code === 'session_revoked' && typeof err.body?.redirect === 'string' ? err.body.redirect : null
  location.assign(logout ?? back)
  return true
}

// --- reachability: false after a request got no answer, true again with the next answer --------------------------
const reachable = store(true)
export const useReachable = reachable.use
export const setReachable = reachable.set

// --- the gate: 'login' (session gone) or 'password' (a new password is required) -------------------------------
type Gate = null | 'login' | 'password'
const gate = store<Gate>(null)
export const useGate = gate.use
let waiting: ((ok: boolean) => void)[] = []

function ask(kind: Exclude<Gate, null>): Promise<boolean> {
  gate.set(kind)
  return new Promise(resolve => waiting.push(resolve))
}

/** The sign-in or the new password is done: requests that waited are repeated. */
export function gatePassed() {
  gate.set(null)
  const w = waiting
  waiting = []
  w.forEach(f => f(true))
}

/** The waiting requests are dropped (they fail with their 401). */
export function gateFailed() {
  gate.set(null)
  const w = waiting
  waiting = []
  w.forEach(f => f(false))
}

/** A request that waited for the sign-in is repeated only for the same person: never under another account (M5). */
export const samePerson = (before: string | undefined, after: string | undefined) => !before || before === after

/** After the sign-in over the page: the same person carries on; another person starts on a fresh page. */
export async function gateDone() {
  const before = me.get()?.id
  let after: Me | null = null
  try { after = await loadMe() } catch { /* the next request will tell */ }
  if (samePerson(before, after?.id ?? before)) { gatePassed(); return }
  gateFailed()
  location.assign('/')
}

export function openGate(kind: Exclude<Gate, null>) { gate.set(kind) }

setHttpHandlers({
  unauthorized: err => (viaService(err.status, err.code) && reauth(err) ? new Promise<boolean>(() => undefined) : ask('login')),
  passwordChange: () => ask('password'),
  reachable: ok => reachable.set(ok),
})

/** Sign out; with the proxy sign-in the server names the page that ends the session there. Use `signOut` from
 *  lib/signout.ts in the app: it asks about waiting scans and clears the device first. */
export async function logout(all = false) {
  const r = await http.post<{ redirect?: string | null } | undefined>(`/auth/logout${all ? '?all=1' : ''}`, undefined, { auth: false })
  location.assign(r?.redirect || '/')
}
