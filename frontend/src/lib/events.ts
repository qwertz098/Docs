// "Something changed": pages say what (documents, counts, tags, views, the scan queue), and only the lists that show
// that kind reload. After a stack decision only the counts are fetched again, not every list.
import { useEffect, useRef } from 'react'

export type Change = 'docs' | 'counts' | 'tags' | 'views' | 'queue'
const ALL: Change[] = ['docs', 'counts', 'tags', 'views']

/** Tell open lists that data changed; without arguments everything that shows documents reloads. */
export function changed(...what: Change[]) {
  window.dispatchEvent(new CustomEvent<Change[]>('docs:changed', { detail: what.length ? what : ALL }))
}

/** Run `fn` whenever one of `kinds` changed. */
export function useChanged(fn: () => void, kinds: Change[]) {
  const ref = useRef(fn)
  useEffect(() => { ref.current = fn })
  const key = kinds.join()
  useEffect(() => {
    const on = (e: Event) => {
      const what = (e as CustomEvent<Change[]>).detail ?? ALL
      if (what.some(k => key.split(',').includes(k))) ref.current()
    }
    window.addEventListener('docs:changed', on)
    return () => window.removeEventListener('docs:changed', on)
  }, [key])
}
