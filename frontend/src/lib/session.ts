// Who is signed in (GET /me), whether Docs answers at all, and the gate in front of the app: the sign-in after an
// expired session, the forced new password. The HTTP client calls into here; the shell shows what is needed.
import { useSyncExternalStore } from 'react'
import { http, setHttpHandlers } from './http'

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
  /** Groups the person is in; the personal drop folder (when switched on). */
  groups?: string[]
  drop_folder?: string | null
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
/** There is a session to end (not with a single person without sign-in). */
export const canSignOut = (m: Me | null) => !!m && m.auth !== 'none' && m.via !== 'none'
/** Signed in with a Docs session (not through the proxy): "sign out everywhere" ends all Docs sessions. */
export const viaSession = (m: Me | null) => !!m && (m.via ? m.via === 'session' : m.auth === 'local')
/** One person alone, or an administrator: may change shared things (tags, partners, types, workflows). */
export const canEditShared = (m: Me | null) => !!m && (m.auth === 'none' || m.is_admin || m.several_people === false)

export async function loadMe(): Promise<Me> {
  const m = await http.get<Me>('/me', undefined, { auth: false })
  me.set(m)
  return m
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

export function openGate(kind: Exclude<Gate, null>) { gate.set(kind) }

setHttpHandlers({
  unauthorized: () => ask('login'),
  passwordChange: () => ask('password'),
  reachable: ok => reachable.set(ok),
})

/** Sign out; with the proxy sign-in the server names the page that ends the session there. */
export async function logout(all = false) {
  const r = await http.post<{ redirect?: string | null } | undefined>(`/auth/logout${all ? '?all=1' : ''}`, undefined, { auth: false })
  location.assign(r?.redirect || '/')
}
