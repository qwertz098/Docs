// Unsaved changes (W12): a form says whether it differs from what is saved; leaving the page then asks first. The
// shell guards links inside the app (`useLeaveGuard`), the browser asks on reload and close (beforeunload).
import { useEffect, useRef } from 'react'

const dirty = new Set<symbol>()

/** Mark this form as changed while `isDirty` is true; forgotten when the form goes away. */
export function useUnsaved(isDirty: boolean) {
  const id = useRef(Symbol('form'))
  useEffect(() => {
    const key = id.current
    if (isDirty) dirty.add(key)
    else dirty.delete(key)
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
    window.addEventListener('beforeunload', unload)
    document.addEventListener('click', click, true)
    return () => { window.removeEventListener('beforeunload', unload); document.removeEventListener('click', click, true) }
  }, [])
}
