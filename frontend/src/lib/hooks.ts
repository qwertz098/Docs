// Small hooks that pages share: loading with loading/error/empty states, a busy flag that disables buttons while a
// request runs (and reports errors), switches kept in localStorage, polling a running job, the page title.
import { useCallback, useEffect, useRef, useState } from 'react'
import { useChanged, type Change } from './events'
import { toast, toastError } from './toast'
import { t } from '../i18n'

export type Loaded<T> = { data: T | undefined; error: unknown; loading: boolean; reload: () => void; setData: (d: T) => void }

/** Load data for a page; reloads when `deps` change and when one of `on` changed elsewhere. Older answers are dropped. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[], on: Change[] = []): Loaded<T> {
  const [data, setData] = useState<T | undefined>(undefined)
  const [error, setError] = useState<unknown>(null)
  const [loading, setLoading] = useState(true)
  const seq = useRef(0)
  const fnRef = useRef(fn)
  useEffect(() => { fnRef.current = fn })
  const reload = useCallback(() => {
    const n = ++seq.current
    setLoading(true)
    fnRef.current().then(d => { if (n === seq.current) { setData(d); setError(null) } }, e => { if (n === seq.current) setError(e) })
      .finally(() => { if (n === seq.current) setLoading(false) })
  }, [])
  useEffect(reload, deps) // eslint-disable-line react-hooks/exhaustive-deps
  useChanged(reload, on)
  return { data, error, loading, reload, setData }
}

/** `run(fn)` marks busy while fn runs (buttons use `disabled={busy}`), shows errors, and `ok` as a note on success. */
export function useBusy(): [boolean, <R>(fn: () => Promise<R>, ok?: string) => Promise<R | undefined>] {
  const [busy, setBusy] = useState(false)
  const running = useRef(false)
  const run = useCallback(async <R,>(fn: () => Promise<R>, ok?: string): Promise<R | undefined> => {
    if (running.current) return undefined  // a second click while the first still runs does nothing
    running.current = true
    setBusy(true)
    try {
      const r = await fn()
      if (ok) toast(ok)
      return r
    } catch (e) {
      toastError(e)
      return undefined
    } finally {
      running.current = false
      setBusy(false)
    }
  }, [])
  return [busy, run]
}

/** Save with the usual "Saved" note. */
export const useSave = () => {
  const [busy, run] = useBusy()
  return [busy, <R,>(fn: () => Promise<R>) => run(fn, t('saved'))] as const
}

/** A yes/no switch remembered in this browser. */
export function useStored(key: string, initial = false): [boolean, (v: boolean) => void] {
  const [v, setV] = useState(() => { try { const s = localStorage.getItem(key); return s === null ? initial : s === '1' } catch { return initial } })
  const set = useCallback((x: boolean) => { setV(x); try { localStorage.setItem(key, x ? '1' : '0') } catch { /* private mode */ } }, [key])
  return [v, set]
}

/** Call `fn` every `ms` while `active`; stops when it returns false. */
export function usePoll(active: boolean, fn: () => Promise<boolean | void>, ms = 1500) {
  const ref = useRef(fn)
  useEffect(() => { ref.current = fn })
  useEffect(() => {
    if (!active) return
    let stop = false
    const timer = setInterval(async () => {
      if (stop) return
      try { if ((await ref.current()) === false) { stop = true; clearInterval(timer) } } catch { /* next round */ }
    }, ms)
    return () => { stop = true; clearInterval(timer) }
  }, [active, ms])
}

/** The browser tab shows where one is: "Stack · Docs". */
export function usePageTitle(title: string | undefined | null) {
  useEffect(() => { document.title = title ? `${title} · Docs` : 'Docs' }, [title])
}

/** Whether a media query matches, following changes (window size, turning the phone). */
export function useMedia(query: string): boolean {
  const q = () => typeof window.matchMedia === 'function' && window.matchMedia(query).matches
  const [on, setOn] = useState(q)
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    const m = window.matchMedia(query)
    const change = () => setOn(m.matches)
    m.addEventListener('change', change)
    return () => m.removeEventListener('change', change)
  }, [query])
  return on
}
