// Where new documents go (upload, scan, share): a space the person may write in, remembered on this device. Empty: the
// person's own space (the server's default). A remembered space the person can no longer write in is ignored.
import { useSyncExternalStore } from 'react'
import type { Space } from './session'

const KEY = 'docs.target-space'
const subs = new Set<() => void>()
let value = ''
try { value = localStorage.getItem(KEY) ?? '' } catch { /* private window: per page only */ }

/** Spaces new documents can go to: personal spaces the person owns or writes in, and entities they write in. */
export const writableSpaces = (spaces: Space[] | undefined): Space[] =>
  (spaces ?? []).filter(s => s.kind !== 'inbox' && (s.access === 'owner' || s.access === 'write'))

/** The chosen space, if the person may still write in it. */
export function targetSpace(spaces?: Space[]): string | undefined {
  if (!value) return undefined
  return !spaces || writableSpaces(spaces).some(s => s.id === value) ? value : undefined
}

export function setTargetSpace(id: string) {
  value = id
  try { if (id) localStorage.setItem(KEY, id); else localStorage.removeItem(KEY) } catch { /* not kept */ }
  subs.forEach(f => f())
}

export function useTargetSpace(): string {
  return useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => value)
}

/** Read access only: the person sees the document but may not change it. */
export const readOnlyIn = (spaces: Space[] | undefined, spaceId: string | null | undefined): boolean =>
  !!spaceId && (spaces ?? []).find(s => s.id === spaceId)?.access === 'read'
