// Messages at the bottom: short notes vanish after a few seconds, errors stay until they are closed (role=alert),
// steps that can be taken back carry "Undo" for 10 seconds (also Ctrl/⌘+Z, and Z on the stack).
import { useSyncExternalStore } from 'react'
import { errorDetails, errorText, setKeepalive } from './http'
import { t } from '../i18n'

export type Toast = { id: number; text: string; kind: 'info' | 'error'; undo?: () => void; details?: string; links?: { to: string; label: string }[] }
let toasts: Toast[] = []
const subs = new Set<() => void>()
const emit = () => subs.forEach(f => f())
export const UNDO_MS = 10000
let lastUndo: Toast | null = null

export function useToasts(): Toast[] {
  return useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => toasts)
}

/** A message; with `undo` it carries an "Undo" button for 10 seconds (or `ms`). Returns it (to take it away early with `dismiss`). */
export function toast(text: string, undo?: () => void, links?: Toast['links'], ms = undo || links ? UNDO_MS : 4000): Toast {
  const item: Toast = { id: Date.now() + Math.random(), text, kind: 'info', undo, links }
  toasts = [...toasts, item]
  if (undo) lastUndo = item
  emit()
  setTimeout(() => dismiss(item), ms)
  return item
}

/** A step not worth a message that Z or Ctrl/⌘+Z still takes back. */
export function quietUndo(undo: () => void) {
  const item: Toast = { id: Date.now() + Math.random(), text: '', kind: 'info', undo }
  lastUndo = item
  setTimeout(() => dismiss(item), UNDO_MS)
}

/** An error: stays until the person closes it; shows the server's explanation. */
export function toastError(e: unknown) {
  const text = `${t('error')}: ${errorText(e)}`
  if (toasts.some(x => x.kind === 'error' && x.text === text)) return
  toasts = [...toasts, { id: Date.now() + Math.random(), text, kind: 'error', details: errorDetails(e) }]
  emit()
}

export function dismiss(item: Toast) {
  toasts = toasts.filter(x => x.id !== item.id)
  if (lastUndo?.id === item.id) lastUndo = null
  emit()
}

export function runUndo(item: Toast) {
  dismiss(item)
  item.undo?.()
}

/** Undo the latest step that can still be undone; false when there is none. */
export function undoLast(): boolean {
  if (!lastUndo) return false
  runUndo(lastUndo)
  return true
}

// Steps without a way back on the server (delete, merge, new link) are not asked about: the item disappears at once
// and the step runs when the undo time is over. Lists filter with useHidden(), so the item is gone meanwhile.
let hidden = new Set<string>()
const hiddenSubs = new Set<() => void>()
const pendingSteps = new Set<() => void>()

export function useHidden(): Set<string> {
  return useSyncExternalStore(cb => { hiddenSubs.add(cb); return () => hiddenSubs.delete(cb) }, () => hidden)
}

function setHidden(id: string, on: boolean) {
  hidden = new Set(hidden)
  if (on) hidden.add(id); else hidden.delete(id)
  hiddenSubs.forEach(f => f())
}

export function afterUndo(text: string, id: string, run: () => Promise<unknown>) {
  setHidden(id, true)
  let cancelled = false
  const go = () => {
    clearTimeout(timer)
    if (!pendingSteps.delete(go) || cancelled) return
    run().catch(toastError).finally(() => setHidden(id, false))
  }
  const timer = setTimeout(go, UNDO_MS)
  pendingSteps.add(go)
  toast(text, () => { cancelled = true; clearTimeout(timer); pendingSteps.delete(go); setHidden(id, false) })
}

if (typeof window !== 'undefined') {
  // Leaving the page carries out what is still waiting (the person did not undo it); keepalive lets the requests
  // finish after the page is gone.
  window.addEventListener('pagehide', () => {
    if (!pendingSteps.size) return
    setKeepalive(true)
    try { [...pendingSteps].forEach(f => f()) } finally { setTimeout(() => setKeepalive(false), 0) }
  })
  window.addEventListener('keydown', e => {
    const el = e.target as HTMLElement | null
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && !el?.closest('input, textarea, select, [contenteditable]')) {
      if (undoLast()) e.preventDefault()
    }
  })
}
