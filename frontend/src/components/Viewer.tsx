// Large view of a document inside the app (a click on a preview): every page, zoom, open in a new tab, download.
// Pages are pictures rendered by the server, so it works the same on phones; the original stays one click away.
// Browsers show JPEG, PNG, GIF and WebP directly; other pictures (TIFF, HEIF, SVG …) come as server-rendered pages,
// and if even that fails the view offers the original to open or download instead of an empty frame. A bank file
// (statement, payment file) is shown as a table of its entries instead of XML or CSV. Pages turned for display
// (document.rotate) come turned from the server. A pure XML e-invoice (XRechnung) has no page: it is shown as its
// readable table at full width (owner, on the small preview card: „warum nicht größer?“).
import { useEffect, useRef, useState } from 'react'
import { fileUrl, pageUrl, thumbUrl, workingUrl, type DocDetail } from '../api'
import { dragOut, einvoiceOf, isBankFile, viewFile } from '../lib/docs'
import { pagePx } from '../lib/stack'
import { downloadsWorking, useBrowserViewer } from '../lib/working'
import { BankFileTable } from './BankFile'
import { EInvoiceTable } from './EInvoice'
import { Dialog } from './Dialog'
import { PdfFrame } from './PdfFrame'
import { t } from '../i18n'

const STEPS = [50, 75, 100, 125, 150, 200, 300]
const INLINE = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']

export function Viewer({ doc, onClose }: { doc: DocDetail; onClose: () => void }) {
  // `main` is the original (download); `shown` the file whose pages are shown – the PDF the renderer made of a web page
  // or an Office file, else the original
  const main = doc.files.find(f => f.role === 'main')
  const shown = viewFile(doc) ?? main
  const [zoom, setZoom] = useState(100)
  const [broken, setBroken] = useState(false)
  const [ratio, setRatio] = useState(210 / 297)  // of the first page, once it is loaded: 100 % fits the page into the window
  const box = useRef<HTMLDivElement>(null)
  const browser = useBrowserViewer(doc) && !isBankFile(doc)  // the working version in the browser's PDF viewer (desktop, chosen)
  const pdf = shown?.content_type === 'application/pdf'
  const image = !!shown?.content_type.startsWith('image/')
  const pages = pdf ? Math.min(shown?.pages ?? 1, 200) : 1
  const table = isBankFile(doc) || (!!einvoiceOf(doc) && !pdf && !image) || browser
  // 100 % is the whole page in the window: (almost) the full height, narrower windows the full width (owner: „detailansicht
  // sollte (fast) volle fensterhöhe nutzen“); the picture is fetched at the size it is shown
  const fitPx = Math.min(window.innerWidth - 16, (window.innerHeight - 90) * ratio)
  const width = pagePx(Math.max(300, fitPx * zoom / 100))
  const zoomOut = () => setZoom(z => [...STEPS].reverse().find(s => s < z) ?? z)
  const zoomIn = () => setZoom(z => STEPS.find(s => s > z) ?? z)
  useEffect(() => { box.current?.focus() }, [])
  if (!main || !shown) return null
  return (
    <Dialog label={doc.title} onClose={onClose} className="viewer-dlg">
      <div className="viewer-bg" onKeyDown={e => {
        if (e.key === '+' || e.key === '=') zoomIn()
        else if (e.key === '-') zoomOut()
        else if (e.key === '0') setZoom(100)
        else return
        e.preventDefault()
      }}>
        <div className="viewer-bar">
          <b className="grow viewer-title">{doc.title}</b>
          {pdf && <span className="small muted">{t('pagesCount', pages)}</span>}
          {!table && <div className="row viewer-zoom">
            <button className="btn sm" onClick={zoomOut} aria-label={t('zoomOut')} title={t('zoomOut')}>−</button>
            <button className="btn sm" onClick={() => setZoom(100)} title={t('zoomFit')}>{zoom} %</button>
            <button className="btn sm" onClick={zoomIn} aria-label={t('zoomIn')} title={t('zoomIn')}>+</button>
          </div>}
          <a className="btn sm" href={doc.working?.viewable ? workingUrl(doc.id) : fileUrl(shown.id)} target="_blank" rel="noreferrer" draggable onDragStart={e => dragOut(e, fileUrl(main.id, true), main.filename, main.content_type)}>↗ <span className="label">{t('openNewTab')}</span></a>
          <a className="btn sm" href={downloadsWorking(doc) ? workingUrl(doc.id, true) : fileUrl(main.id, true)} aria-label={t('download')} title={t('download')}>⤓</a>
          <button className="btn icon sm" onClick={onClose} aria-label={t('close')} title={t('close')}>✕</button>
        </div>
        <div className="viewer-pages" ref={box} tabIndex={-1} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
          {browser
            ? <PdfFrame doc={doc} />
            : isBankFile(doc)
            ? <div className="viewer-table"><BankFileTable id={doc.id} /></div>
            : einvoiceOf(doc) && !pdf && !image
            ? <div className="viewer-table"><EInvoiceTable id={doc.id} /></div>
            : (pdf || image) && !broken
            ? Array.from({ length: pages }, (_, i) => (
              // a turned page comes from the server (the original stays as it is, pages.py); else a picture as it is
              <img key={`${i}-${width}`} src={INLINE.includes(shown.content_type) && !doc.rotation?.['1'] ? fileUrl(shown.id) : pageUrl(doc.id, i + 1, width, doc.rotation?.[String(i + 1)] ?? 0)}
                alt={t('pageOf', i + 1, doc.title)} loading={i < 2 ? 'eager' : 'lazy'} style={{ width: `min(${zoom}%, calc((100dvh - 90px) * ${ratio * zoom / 100}))` }}
                onLoad={i === 0 ? e => { const m = e.currentTarget; if (m.naturalWidth && m.naturalHeight) setRatio(m.naturalWidth / m.naturalHeight) } : undefined}
                onError={() => setBroken(true)} />
            ))
            : <div className="viewer-other card col">
                <img src={thumbUrl(doc.id)} alt="" onError={e => { (e.target as HTMLImageElement).style.display = 'none' }} />
                <span>{main.filename}</span>
                {broken && <span className="small muted">{t('noPreview')}</span>}
                <div className="row">
                  <a className="btn primary" href={fileUrl(main.id)} target="_blank" rel="noreferrer">↗ {t('openNewTab')}</a>
                  <a className="btn" href={fileUrl(main.id, true)}>{t('download')}</a>
                </div>
              </div>}
        </div>
      </div>
    </Dialog>
  )
}
