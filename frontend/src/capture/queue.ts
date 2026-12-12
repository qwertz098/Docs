// Waiting scans: captures wait in IndexedDB until they reached Docs. A scan leaves the queue only when the server
// took it (2xx) or already has it (409); otherwise it stays with the reason, and the list "Waiting scans" offers
// retry, delete and export. Errors that will not go away by themselves (e.g. 413 too large, 422 not accepted, 404 old
// intake link) are not sent again automatically. The scan being worked on (pages, title) is kept here too, so a
// reload or a network change does not lose it.
// Every waiting scan belongs to the person who made it (M5): it is sent only while that person is signed in, never
// under someone else's account; signing out asks what to do with one's own waiting scans.
import { useEffect, useState, useSyncExternalStore } from 'react'
import { ApiError, NetworkError, send as httpSend } from '../lib/http'

export type Pending = {
  id: string; title: string; tags: string; keepMetadata: boolean; pdf: Blob; images: { name: string; blob: Blob }[]; created: number
  /** Why the last attempt failed (server detail), its status (0 = no answer), number of attempts. */
  error?: string; status?: number; tries?: number; lastTry?: number
  /** The signed-in person who made it (id); none in the intake app. */
  owner?: string
  /** The space it goes to (chosen on the scan page); none: the person's own space. */
  space?: string
}
export type DraftPage = { id: string; file: Blob; name: string; type: string; quad: { x: number; y: number }[]; turns: number; filter: string }
export type Draft = { title: string; tags: string; keep: boolean; filter: string; pages: DraftPage[] }

const DB = 'docs-capture', STORE = 'queue', DRAFT = 'draft'

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 2)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE)) db.createObjectStore(STORE, { keyPath: 'id' })
      if (!db.objectStoreNames.contains(DRAFT)) db.createObjectStore(DRAFT)
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

async function tx<T>(store: string, mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open()
  return new Promise((resolve, reject) => {
    const r = fn(db.transaction(store, mode).objectStore(store))
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error)
  })
}

const notify = () => window.dispatchEvent(new Event('docs:queue'))
export const pending = () => tx<Pending[]>(STORE, 'readonly', s => s.getAll() as IDBRequest<Pending[]>).then(l => l.sort((a, b) => a.created - b.created))
export async function enqueue(p: Pending) { await tx(STORE, 'readwrite', s => s.put({ ...p, owner: p.owner ?? owner ?? undefined })); notify() }
export async function remove(id: string) { await tx(STORE, 'readwrite', s => s.delete(id)); notify() }
const put = (p: Pending) => tx(STORE, 'readwrite', s => s.put(p))

export const loadDraft = () => tx<Draft | undefined>(DRAFT, 'readonly', s => s.get('current') as IDBRequest<Draft | undefined>).catch(() => undefined)
export const saveDraft = (d: Draft) => tx(DRAFT, 'readwrite', s => s.put(d, 'current')).catch(() => undefined)
export const clearDraft = () => tx(DRAFT, 'readwrite', s => s.delete('current')).catch(() => undefined)

// What this device remembers for the signed-in person: who it was (so scans made without network still get their
// owner) and the personal intake link. Signing out forgets both, and the scan being worked on (`forgetDevice`).
const OWNER_KEY = 'docs.owner', INTAKE_KEY = 'docs.intakeLink'
const stored = (k: string): string | null => { try { return localStorage.getItem(k) } catch { return null } }
const store = (k: string, v: string | null) => { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k) } catch { /* private mode */ } }

/** The signed-in person (session.ts keeps it up to date); without network the last one on this device. */
let owner: string | null = stored(OWNER_KEY)
export const setOwner = (id: string | null) => {
  if (id && owner && id !== owner) rememberIntake(null)  // another person: the previous person's link is not theirs
  store(OWNER_KEY, id)
  if (id !== owner) { owner = id; notify() }
}

/** The personal intake link of the signed-in person (Docs › /intake-link), for scans while Docs is out of reach. */
export const rememberedIntake = (): string | null => stored(INTAKE_KEY)
export function rememberIntake(link: string | null) {
  store(INTAKE_KEY, link)
  setFallback(link ? `${link}/capture` : null)
}

/** Signing out: this device forgets the person, their intake link and the scan being worked on. */
export async function forgetDevice() {
  rememberIntake(null)
  store(OWNER_KEY, null)
  owner = null
  await clearDraft()
  notify()
}
export const currentOwner = () => owner

/** Waiting scans this device may send now: in the intake app all (one link, one person), in the app only the
 *  signed-in person's own. Scans without an owner (made before owners were recorded) are shown, not sent by themselves. */
export const sendable = (p: Pending, who: string | null, intake = isIntake()) => intake || (!!who && p.owner === who)
/** Shown in "Waiting scans": the person's own and those without an owner. */
export const visible = (p: Pending, who: string | null, intake = isIntake()) => intake || !p.owner || p.owner === who

/** Where scans go: the app's own API, or the intake port (intake app sets it to /i/<code>/capture). */
const OWN = '/api/v1/capture'
let target = OWN
export const setTarget = (url: string) => { target = url }
/** True in the intake app (no documents API, scans and PDFs only). */
export const isIntake = () => target !== OWN
/** When Docs cannot be reached (VPN off, no network to home), scans go to the personal intake link instead. */
let fallback: string | null = null
export const setFallback = (url: string | null) => { if (url !== fallback) { fallback = url; setFallbackState('none') } }

/** What the last attempt over the intake link did (H1): the offline banner only says "scans go over the intake"
 *  after one actually went there. */
export type FallbackState = 'none' | 'ok' | 'failed'
let fallbackState: FallbackState = 'none'
const fbSubs = new Set<() => void>()
function setFallbackState(v: FallbackState) { if (v !== fallbackState) { fallbackState = v; fbSubs.forEach(f => f()) } }
export const useFallbackState = () => useSyncExternalStore(cb => { fbSubs.add(cb); return () => fbSubs.delete(cb) }, () => fallbackState)

function form(p: Pending): FormData {
  const f = new FormData()
  f.append('pdf', p.pdf, `${p.title || 'scan'}.pdf`)
  p.images.forEach(i => f.append('images', i.blob, i.name))
  if (p.title) f.append('title', p.title)
  if (p.tags) f.append('tags', p.tags)
  f.append('keep_metadata', String(p.keepMetadata))
  if (p.space) f.append('space_id', p.space)
  return f
}

/** Send one scan. Resolves when the server took it (or already has it, 409): 'quarantined' when it was held back
 *  for a check (202); throws ApiError or NetworkError. */
export async function send(p: Pending): Promise<'stored' | 'quarantined'> {
  const go = async (url: string, own: boolean) => {
    const r = await httpSend('POST', url, { form: form(p), auth: own })
    return r.status === 202 ? 'quarantined' as const : 'stored' as const
  }
  try {
    return await go(target, !isIntake())
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) return e.code === 'quarantined' ? 'quarantined' : 'stored'
    if (e instanceof NetworkError && fallback && !isIntake()) {
      try {
        const r = await go(fallback, false)
        setFallbackState('ok')
        return r
      } catch (e2) {
        if (e2 instanceof ApiError && e2.status === 409) { setFallbackState('ok'); return 'stored' }
        setFallbackState('failed')
        throw e2
      }
    }
    throw e
  }
}

/** Errors that a new attempt will not fix by itself (the person decides in the list). */
export const permanent = (status?: number) => !!status && status >= 400 && status < 500 && ![401, 403, 408, 425, 429].includes(status)

/** Try what is waiting; `all` also retries scans that failed for good. Returns how many went up and failed.
 *  One run at a time: the shell and the offline banner both flush when the connection comes back, and two runs
 *  would send the same scan twice. */
let flushing: Promise<{ sent: number; failed: number }> | null = null
export function flush(all = false): Promise<{ sent: number; failed: number }> {
  flushing ??= (async () => {
    let sent = 0, failed = 0
    for (const p of await pending()) {
      if (!sendable(p, owner)) continue  // another person's scans wait for that person
      if (!all && permanent(p.status)) continue
      const r = await retry(p)
      if (r === 'sent') sent++
      else if (r === 'offline') break
      else failed++
    }
    return { sent, failed }
  })().finally(() => { flushing = null })
  return flushing
}

/** One attempt for one waiting scan; the reason of a failure is stored with it. A scan already on its way is not
 *  sent a second time: the caller gets the running attempt. */
const inFlight = new Map<string, Promise<'sent' | 'failed' | 'offline'>>()
export function retry(p: Pending): Promise<'sent' | 'failed' | 'offline'> {
  const running = inFlight.get(p.id)
  if (running) return running
  const attempt = (async () => {
    try {
      await send(p)
      await remove(p.id)
      return 'sent' as const
    } catch (e) {
      const offline = e instanceof NetworkError
      await put({ ...p, error: (e as Error).message, status: e instanceof ApiError ? e.status : 0, tries: (p.tries ?? 0) + 1, lastTry: Date.now() })
      notify()
      return offline ? 'offline' as const : 'failed' as const
    }
  })().finally(() => inFlight.delete(p.id))
  inFlight.set(p.id, attempt)
  return attempt
}

/** The signed-in person's own waiting scans (M5: asked about when signing out). */
export const ownPending = async () => (await pending()).filter(p => !!owner && p.owner === owner)

/** The waiting scans this person may see, kept up to date. */
export function usePending(): Pending[] {
  const [list, setList] = useState<Pending[]>([])
  useEffect(() => {
    const load = () => { pending().then(l => setList(l.filter(p => visible(p, owner)))).catch(() => setList([])) }
    load()
    window.addEventListener('docs:queue', load)
    return () => window.removeEventListener('docs:queue', load)
  }, [])
  return list
}
