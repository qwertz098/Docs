// Pages as pictures rendered by the server (PDF viewers in frames fail on phones); a click shows the document large
// inside the app (with "open in new tab" there). At the desktop, when chosen in the settings: the working version in
// the browser's PDF viewer instead (lib/working.ts).
import { useEffect, useRef, useState } from 'react'
import { fileUrl, pageUrl, thumbUrl, type DocDetail } from '../api'
import { dragOut, viewFile } from '../lib/docs'
import { pagePx } from '../lib/stack'
import { useBrowserViewer } from '../lib/working'
import { PdfFrame } from './PdfFrame'
import { Viewer } from './Viewer'
import { t } from '../i18n'

export function Preview({ doc, all = false }: { doc: DocDetail; all?: boolean }) {
  const [big, setBig] = useState(false)
  const browser = useBrowserViewer(doc)
  // the pictures are fetched as wide as the column shows them (sharp on large and dense screens, small on phones)
  const col = useRef<HTMLButtonElement>(null)
  const [cssW, setCssW] = useState(600)
  useEffect(() => {
    const el = col.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(([e]) => { if (e.contentRect.width > 0) setCssW(e.contentRect.width) })
    ro.observe(el)
    return () => ro.disconnect()
  }, [browser])
  // which page is in sight (several pages under each other; owner 2026-12-17: up and down flips through the pages)
  const [at, setAt] = useState(1)
  const many = all && (viewFile(doc)?.pages ?? 1) > 1 && viewFile(doc)?.content_type === 'application/pdf'
  useEffect(() => {
    const el = col.current
    if (!el || !many || typeof IntersectionObserver === 'undefined') return
    const seen = new Map<Element, number>()
    const io = new IntersectionObserver(entries => {
      for (const e of entries) seen.set(e.target, e.intersectionRatio)
      let best = 0, page = 1
      el.querySelectorAll('img[data-page]').forEach(img => {
        const v = seen.get(img) ?? 0
        if (v > best) { best = v; page = Number((img as HTMLElement).dataset.page) }
      })
      if (best > 0) setAt(page)
    }, { threshold: [0, 0.25, 0.5, 0.75, 1] })
    el.querySelectorAll('img[data-page]').forEach(img => io.observe(img))
    return () => io.disconnect()
  }, [many, doc.id, browser])
  const main = doc.files.find(f => f.role === 'main')
  // a web page or an Office file: the pages of the PDF the renderer made; dragging out still gives the original
  const shown = viewFile(doc)
  if (!main || !shown) return null
  if (browser) return <PdfFrame doc={doc} />
  const pdf = shown.content_type === 'application/pdf'
  const n = all && pdf ? Math.min(shown.pages ?? 1, 30) : 1
  return (
    <>
      <button type="button" className="pages-col" ref={col} onClick={() => setBig(true)} title={`${t('enlarge')} · ${t('dragHint')}`} aria-label={`${t('enlarge')}: ${doc.title}`}
        draggable onDragStart={e => dragOut(e, fileUrl(main.id, true), main.filename, main.content_type)}>
        {many && <span className="page-pos small mono" aria-hidden="true" data-testid="page-pos">{t('pgPos', at, shown.pages ?? n)}</span>}
        {pdf || shown.content_type.startsWith('image/')
          ? Array.from({ length: n }, (_, i) => <img key={i} data-page={i + 1} src={pageUrl(doc.id, i + 1, pagePx(cssW), doc.rotation?.[String(i + 1)] ?? 0)} alt="" loading="lazy" draggable={false} />)
          : <img src={thumbUrl(doc.id, doc.rotation?.['1'] ?? 0)} alt="" draggable={false} onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />}
      </button>
      {big && <Viewer doc={doc} onClose={() => setBig(false)} />}
    </>
  )
}
