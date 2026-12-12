// Unsaved changes (W12): a form says whether it differs from what is saved; leaving the page then asks first. The
// shell guards links inside the app and the browser's back and forward buttons (`useLeaveGuard`, fourth review), the
// browser asks on reload and close (beforeunload).
import { useEffect, useRef } from 'react'

const dirty = new Set<symbol>()
/** The router's history index of the page with the changed form (React Router keeps `idx` in history.state). */
let pageIdx: number | null = null

/** Mark this form as changed while `isDirty` is true; forgotten when the form goes away. */
export function useUnsaved(isDirty: boolean) {
  const id = useRef(Symbol('form'))
  useEffect(() => {
    const key = id.current
    if (isDirty) {
      dirty.add(key)
      pageIdx = typeof history.state?.idx === 'number' ? history.state.idx : null
    } else dirty.delete(key)
    return () => { dirty.delete(key) }
  }, [isDirty])
}

/** Two values differ as saved data (key order of objects aside). */
export function differs(a: unknown, b: unknown): boolean {
  const norm = (v: unknown): unknown => Array.isArray(v) ? v.map(norm)
    : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v as Record<string, unknown>).filter(([, x]) => x !== undefined).sort(([x], [y]) => x.localeCompare(y)).map(([k, x]) => [k, norm(x)]))
      : v
  return JSON.stringify(norm(a)) !== JSON.stringify(norm(b))
}

export const hasUnsaved = () => dirty.size > 0

// Back/forward (fourth review): the router must not see the step while a form is changed. This listener is added when
// this module loads – before the router adds its own – so it runs first: it goes back to the changed page and asks;
// agreed, the step is taken again.
let askBack: (() => Promise<boolean>) | null = null
let restoring = false
function onPop(e: PopStateEvent) {
  if (restoring) { restoring = false; e.stopImmediatePropagation(); return }
  if (!hasUnsaved() || !askBack) return
  const now = typeof history.state?.idx === 'number' ? history.state.idx : null
  const delta = pageIdx !== null && now !== null ? pageIdx - now : 1  // back (+1) or forward (-1) to the form
  if (!delta) return
  e.stopImmediatePropagation()
  restoring = true
  history.go(delta)
  askBack().then(ok => { if (ok) { dirty.clear(); history.go(-delta) } })
}
if (typeof window !== 'undefined') window.addEventListener('popstate', onPop)
export const forgetUnsaved = () => dirty.clear()

/** In the shell: ask before a link inside the app leaves a changed form; the browser asks on reload and close.
 *  `go` gets the full address of the link once the person agreed. */
export function useLeaveGuard(ask: () => Promise<boolean>, go: (to: string) => void) {
  const askRef = useRef(ask)
  const goRef = useRef(go)
  useEffect(() => { askRef.current = ask; goRef.current = go })
  useEffect(() => {
    const unload = (e: BeforeUnloadEvent) => { if (hasUnsaved()) { e.preventDefault(); e.returnValue = '' } }
    const click = (e: MouseEvent) => {
      if (!hasUnsaved() || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
      const a = (e.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null
      if (!a || a.target === '_blank' || a.hasAttribute('download')) return
      const url = new URL(a.href, location.href)
      if (url.origin !== location.origin || url.href === location.href) return
      e.preventDefault()
      e.stopPropagation()
      askRef.current().then(ok => { if (ok) { forgetUnsaved(); goRef.current(url.href) } })
    }
    askBack = () => askRef.current()
    window.addEventListener('beforeunload', unload)
    document.addEventListener('click', click, true)
    return () => { askBack = null; window.removeEventListener('beforeunload', unload); document.removeEventListener('click', click, true) }
  }, [])
}
