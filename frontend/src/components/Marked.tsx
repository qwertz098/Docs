// Text with the hits of a search marked (<mark>); the parts are text nodes, never markup (lib/highlight.ts).
import { Fragment, useEffect, useMemo, useRef, useState } from 'react'
import { highlight, hitCount } from '../lib/highlight'
import { t } from '../i18n'

export function Marked({ text, q }: { text: string; q?: string | null }) {
  const parts = useMemo(() => (q?.trim() ? highlight(text, q) : null), [text, q])
  if (!parts) return <>{text}</>
  return <>{parts.map((p, i) => (p.hit ? <mark key={i}>{p.text}</mark> : <Fragment key={i}>{p.text}</Fragment>))}</>
}

/** A document's text with the hits of the search it was opened from (`?q=`): marked, counted, the first one scrolled
 * into view inside the box, "next" steps through them, ✕ takes the marks away. */
export function TextHits({ text, q, onClear }: { text: string; q: string; onClear: () => void }) {
  const box = useRef<HTMLDivElement>(null)
  const parts = useMemo(() => highlight(text, q), [text, q])
  const n = hitCount(parts)
  const [at, setAt] = useState(0)
  const go = (i: number) => {
    const el = box.current
    const marks = el?.querySelectorAll('mark')
    const m = marks?.[i]
    if (!el || !marks || !m) return
    marks.forEach(x => x.classList.remove('current'))
    m.classList.add('current')
    el.scrollTop = Math.max(0, m.offsetTop - el.clientHeight / 3)  // only the box scrolls, not the page
    setAt(i)
  }
  useEffect(() => { if (n) go(0) }, [text, q]) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <div className="row small hits-bar" role="status">
        <span className="grow">{n ? t('hlHits', n, q) : t('hlNone', q)}</span>
        {n > 1 && <button type="button" className="btn sm ghost" onClick={() => go((at + 1) % n)}>{t('hlNext')} ({at + 1}/{n})</button>}
        <button type="button" className="btn icon sm ghost" onClick={onClear} aria-label={t('hlClear')} title={t('hlClear')}>✕</button>
      </div>
      <div className="textbox" ref={box}>{parts.map((p, i) => (p.hit ? <mark key={i}>{p.text}</mark> : <Fragment key={i}>{p.text}</Fragment>))}</div>
    </>
  )
}
