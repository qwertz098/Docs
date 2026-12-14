// Where new documents go (upload, scan, share): a space the person may write in. Empty: the person's own space (the
// server's default). Fourth review F1: the choice is never invisible – every upload button, the drop zone and the toast
// name it – and it lives only as long as this browser session (sessionStorage, not localStorage); signing out sets it
// back to the own space. A remembered space the person can no longer write in is ignored.
import { useSyncExternalStore } from 'react'
import type { Space } from './session'

const KEY = 'docs.target-space'
const OLD_KEY = 'docs.target-space' // the same name was kept in localStorage before: removed, never read
const subs = new Set<() => void>()
let value = ''
try { localStorage.removeItem(OLD_KEY) } catch { /* private window */ }
try { value = sessionStorage.getItem(KEY) ?? '' } catch { /* private window: per page only */ }

/** Spaces new documents can go to: personal spaces the person owns or writes in, and entities they write in. */
export const writableSpaces = (spaces: Space[] | undefined): Space[] =>
  (spaces ?? []).filter(s => s.kind !== 'inbox' && (s.access === 'owner' || s.access === 'write'))

/** The chosen space, if the person may still write in it. */
export function targetSpace(spaces?: Space[]): string | undefined {
  if (!value) return undefined
  return !spaces || writableSpaces(spaces).some(s => s.id === value) ? value : undefined
}

/** The name of the chosen space, or null when new documents go to the own space. */
export function targetSpaceName(spaces?: Space[]): string | null {
  const id = targetSpace(spaces)
  const sp = id ? (spaces ?? []).find(s => s.id === id) : undefined
  return sp && sp.access !== 'owner' ? sp.name : null
}

export function setTargetSpace(id: string) {
  value = id
  try { if (id) sessionStorage.setItem(KEY, id); else sessionStorage.removeItem(KEY) } catch { /* not kept */ }
  subs.forEach(f => f())
}

/** Signing out (and another person signing in): back to the own space. */
export const resetTargetSpace = () => setTargetSpace('')

export function useTargetSpace(): string {
  return useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => value)
}

/** Read access only: the person sees the document but may not change it. */
export const readOnlyIn = (spaces: Space[] | undefined, spaceId: string | null | undefined): boolean =>
  !!spaceId && (spaces ?? []).find(s => s.id === spaceId)?.access === 'read'
