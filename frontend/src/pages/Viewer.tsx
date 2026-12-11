// Large view of a document inside the app (a click on a preview): every page, zoom, open in a new tab, download.
// Pages are pictures rendered by the server, so it works the same on phones; the original stays one click away.
import { useEffect, useRef, useState } from 'react'
import { fileUrl, pageUrl, thumbUrl, type DocDetail } from '../api'
import { t } from '../i18n'
import { dragOut } from '../ui'

const STEPS = [50, 75, 100, 125, 150, 200, 300]

export function Viewer({ doc, onClose }: { doc: DocDetail; onClose: () => void }) {
  const main = doc.files.find(f => f.role === 'main')
  const [zoom, setZoom] = useState(100)
  const box = useRef<HTMLDivElement>(null)
  const pdf = main?.content_type === 'application/pdf'
  const image = main?.content_type.startsWith('image/')
  const pages = pdf ? Math.min(main?.pages ?? 1, 200) : 1
  const width = Math.round(Math.min(2400, 1000 * zoom / 100 * (window.devicePixelRatio > 1 ? 1.6 : 1)))

  useEffect(() => {
    // While open, the view owns the keyboard: the stack below must not file or trash anything.
    const on = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
      else if (e.key === '+' || e.key === '=') setZoom(z => STEPS.find(s => s > z) ?? z)
      else if (e.key === '-') setZoom(z => [...STEPS].reverse().find(s => s < z) ?? z)
      else if (e.key === '0') setZoom(100)
      else return
      e.preventDefault()
    }
    const block = (e: KeyboardEvent) => { on(e); e.stopImmediatePropagation() }
    window.addEventListener('keydown', block, true)
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    box.current?.focus()
    return () => { window.removeEventListener('keydown', block, true); document.body.style.overflow = overflow }
  }, [onClose])

  if (!main) return null
  return (
    <div className="viewer-bg" role="dialog" aria-modal="true" aria-label={doc.title} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div className="viewer-bar">
        <b className="grow viewer-title">{doc.title}</b>
        {pdf && <span className="small muted">{t('pagesCount', pages)}</span>}
        <div className="row viewer-zoom">
          <button className="btn sm" onClick={() => setZoom(z => [...STEPS].reverse().find(s => s < z) ?? z)} aria-label={t('zoomOut')} title={t('zoomOut')}>−</button>
          <button className="btn sm" onClick={() => setZoom(100)} title={t('zoomFit')}>{zoom} %</button>
          <button className="btn sm" onClick={() => setZoom(z => STEPS.find(s => s > z) ?? z)} aria-label={t('zoomIn')} title={t('zoomIn')}>+</button>
        </div>
        <a className="btn sm" href={fileUrl(main.id)} target="_blank" rel="noreferrer" draggable onDragStart={e => dragOut(e, fileUrl(main.id, true), main.filename, main.content_type)}>↗ <span className="label">{t('openNewTab')}</span></a>
        <a className="btn sm" href={fileUrl(main.id, true)} aria-label={t('download')} title={t('download')}>⤓</a>
        <button className="btn sm" onClick={onClose} aria-label={t('close')} title={t('close')}>✕</button>
      </div>
      <div className="viewer-pages" ref={box} tabIndex={-1} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
        {pdf || image
          ? Array.from({ length: pages }, (_, i) => (
            <img key={`${i}-${width}`} src={image && main.content_type !== 'image/heic' ? fileUrl(main.id) : pageUrl(doc.id, i + 1, width)}
              alt={`${doc.title} ${i + 1}`} loading={i < 2 ? 'eager' : 'lazy'} style={{ width: `min(${zoom}%, ${10 * zoom}px)` }} />
          ))
          : <div className="viewer-other card col">
              <img src={thumbUrl(doc.id)} alt="" onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />
              <span>{main.filename}</span>
              <a className="btn primary" href={fileUrl(main.id)} target="_blank" rel="noreferrer">↗ {t('openNewTab')}</a>
            </div>}
      </div>
    </div>
  )
}
