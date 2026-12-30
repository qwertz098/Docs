// Scan with phone or PC: photos from the camera, the file picker, drag and drop or the webcam. Each page is straightened
// and cropped automatically; the detected frame is a proposal the person can adjust (mouse or finger) before saving.
// Other files (PDF, office files) chosen here go up as they are. The scan in progress is kept on the device, so a
// reload or a lost connection does not lose pages or title.
import { PDFDocument } from 'pdf-lib'
import { useCallback, useEffect, useRef, useState } from 'react'
import { clearDraft, enqueue, isIntake, loadDraft, saveDraft, send, type Pending } from '../capture/queue'
import { detectSheet, loadBitmap, renderPage, sidePoints, stripJpegMetadata, toJpeg, type Bend, type Filter, type Knots, type Point, type Poor, type Quad } from '../capture/image'
import { HelpLink } from '../components/HelpLink'
import { QrScan } from '../components/QrScan'
import { WaitingScans } from '../components/WaitingScans'
import { api } from '../api'
import { changed } from '../lib/events'
import { NetworkError } from '../lib/http'
import { usePageTitle } from '../lib/hooks'
import { getMe } from '../lib/session'
import { targetSpace, targetSpaceName } from '../lib/space'
import { uploadedText } from '../lib/uploaded'
import { TargetSpacePicker } from '../components/SpacePicker'
import { Dialog } from '../components/Dialog'
import { Series, troubled } from './Series'
import { toast, toastError } from '../lib/toast'
import { t } from '../i18n'

/** `ask`: the corners are only a guess – the page asks for a look at them until the person has seen them. `cut` (the sheet
 *  runs out of the photo) and `poor` (blurred, dark): the page can stay, a new photo would be better. */
type Page = { id: string; file: File; src: HTMLCanvasElement; quad: Quad; knots?: Knots; bend?: Bend | null; ask?: boolean; cut?: boolean; poor?: Poor; doc?: number; order?: number; turns: number; filter: Filter; result: HTMLCanvasElement; preview: string }

/** Straighten, turn and filter a page (in the scan's Web Worker where the browser can). */
async function render(p: Omit<Page, 'result' | 'preview' | 'poor' | 'bend'>): Promise<Page> {
  const { result, preview, poor, bend } = await renderPage(p.src, p.quad, p.turns, p.filter, p.knots)
  return { ...p, result, poor, bend, preview: URL.createObjectURL(preview) }
}

/** The corners of one page, large. With several pages it is a run through them: ‹ › goes on with what was set, and the main
 *  button leads from one unclear page to the next (`more`: how many others still ask). */
// the symbols of the scan page's tiles, on a 24 grid
const CAMERA = 'M4 8h3l2-3h6l2 3h3v11H4zM12 17a4 4 0 100-8 4 4 0 000 8', PICTURES = 'M3 5h14v12H3zM7 21h14V9M3 14l4-4 4 4 2-2 4 4', SHEETS = 'M8 3h11v14H8zM5 7v14h11M11 7h5M11 10h5M11 13h3',
  FILE = 'M6 3h8l4 4v14H6zM14 3v4h4M12 18v-6M9.5 14.5L12 12l2.5 2.5', QR = 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2h-2zM18 14h2M14 18h2v2M19 18v2h1'
const Glyph = ({ d }: { d: string }) => <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>

const NO_KNOTS: Knots = [null, null, null, null]
/** Room around the photo in the editor when a corner lies outside it (the sheet runs out of the picture). */
const roomFor = (q: Quad, W: number, H: number) => { const o = Math.max(...q.map(p => Math.max(-p.x / W, p.x / W - 1, -p.y / H, p.y / H - 1))); return o > 0 ? o + 0.04 : 0 }

function CornerEditor({ page, index, total, more, onStep, onTurn, onDone }: {
  page: Page; index: number; total: number; more: number; onStep: (by: number, q: Quad, k: Knots) => void; onTurn: (q: Quad, k: Knots) => void; onDone: (q: Quad | null, k: Knots) => void
}) {
  const [quad, setQuad] = useState<Quad>(page.quad)
  const [knots, setKnots] = useState<Knots>(page.knots ?? NO_KNOTS)
  /** What is being moved: a corner (0 … 3), or a point on a side. */
  const [drag, setDrag] = useState<number | { side: number; i: number } | null>(null)
  const stage = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const loupe = useRef<HTMLCanvasElement>(null)
  const W = page.src.width, H = page.src.height
  const [room, setRoom] = useState(() => roomFor(page.quad, W, H))
  const mx = W * room, my = H * room, wide = 1 + 2 * room
  const within = (x: number, y: number) => ({ x: Math.max(-mx, Math.min(W + mx, x)), y: Math.max(-my, Math.min(H + my, y)) })
  useEffect(() => {
    const c = canvas.current!
    c.width = Math.min(1200, W); c.height = Math.round((c.width / W) * H)
    c.getContext('2d')!.drawImage(page.src, (room / wide) * c.width, (room / wide) * c.height, c.width / wide, c.height / wide)
  }, [page, W, H, room, wide])
  const toImage = (e: React.PointerEvent) => {
    const r = stage.current!.getBoundingClientRect()
    return within(((e.clientX - r.left) / r.width) * W * wide - mx, ((e.clientY - r.top) / r.height) * H * wide - my)
  }
  const drawLoupe = (x: number, y: number) => {
    const l = loupe.current
    if (!l) return
    const ctx = l.getContext('2d')!
    const size = Math.max(W, H) / 12
    ctx.clearRect(0, 0, l.width, l.height)
    ctx.drawImage(page.src, x - size / 2, y - size / 2, size, size, 0, 0, l.width, l.height)
    ctx.strokeStyle = '#5AA2F5'; ctx.beginPath(); ctx.moveTo(l.width / 2, 0); ctx.lineTo(l.width / 2, l.height); ctx.moveTo(0, l.height / 2); ctx.lineTo(l.width, l.height / 2); ctx.stroke()
  }
  // the points on a side: set by hand, else where Docs saw it bend (as long as its two corners are where they were)
  const ends = (s: number): [number, number] => [[0, 1], [1, 2], [3, 2], [0, 3]][s] as [number, number]
  const onSide = (s: number): Point[] => knots[s] ?? (page.bend && ends(s).every(c => quad[c].x === page.quad[c].x && quad[c].y === page.quad[c].y) ? sidePoints(quad, s, page.bend) : [])
  const sides = [0, 1, 2, 3].map(s => ({ s, a: quad[ends(s)[0]], b: quad[ends(s)[1]], points: onSide(s) }))
  const path = [...[quad[0], ...sides[0].points, quad[1], ...sides[1].points, quad[2]], ...[...sides[2].points].reverse(), quad[3], ...[...sides[3].points].reverse()]
  // between two points another one can be pulled out: in the middle of a side without any, everywhere on one worked on
  const middles = sides.flatMap(({ s, a, b, points }) => (points.length && !knots[s] ? [] : [a, ...points, b].slice(0, -1).map((p, i, l) => { const q = l[i + 1] ?? b; return { s, i, x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 } })))
  const setSide = (s: number, points: Point[]) => setKnots(k => k.map((v, j) => (j === s ? points : v)) as Knots)
  const place = (at: number | { side: number; i: number }, p: Point) => {
    if (typeof at === 'number') { const q = [...quad] as Quad; q[at] = p; setQuad(q) } else setSide(at.side, onSide(at.side).map((v, i) => (i === at.i ? p : v)))
  }
  const grab = (e: React.PointerEvent, at: number | { side: number; i: number }, p: Point) => { stage.current?.setPointerCapture?.(e.pointerId); setDrag(at); drawLoupe(p.x, p.y) }
  const arrows = (e: React.KeyboardEvent): [number, number] | null => {
    const step = (e.shiftKey ? 40 : 8) * Math.max(W, H) / 1000
    return ({ ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] } as Record<string, [number, number]>)[e.key] ?? null
  }
  const held = drag === null ? null : typeof drag === 'number' ? quad[drag] : onSide(drag.side)[drag.i]
  // Keyboard: Tab to a corner, arrows move it (Shift: in bigger steps).
  const nudge = (i: number, dx: number, dy: number) => { const q = [...quad] as Quad; q[i] = within(q[i].x + dx, q[i].y + dy); setQuad(q) }
  return (
    <div className="scan-full">
      <div className="scan-top">
        <button className="btn icon" onClick={() => onDone(null, knots)} title={t('back')} aria-label={t('back')}>×</button>
        <span className="small grow" id="corners-hint">{t('corners')}</span>
        {total > 1 && <>
          <button className="btn icon" disabled={index === 0} onClick={() => onStep(-1, quad, knots)} title={t('ffPrevPage')} aria-label={t('ffPrevPage')}>‹</button>
          <span className="small" data-testid="corner-place">{t('stackOf', index + 1, total)}</span>
          <button className="btn icon" disabled={index === total - 1} onClick={() => onStep(1, quad, knots)} title={t('ffNextPage')} aria-label={t('ffNextPage')}>›</button>
        </>}
      </div>
      <div className="scan-room"><div className="cap-stage" ref={stage} style={{ '--r': W / H } as React.CSSProperties}
        onPointerMove={e => { if (drag === null) return; const p = toImage(e); place(drag, p); drawLoupe(p.x, p.y) }}
        onPointerUp={() => setDrag(null)} onPointerCancel={() => setDrag(null)}>
        <canvas ref={canvas} />
        <svg viewBox={`${-mx} ${-my} ${W * wide} ${H * wide}`} preserveAspectRatio="none">
          <polygon points={path.map(p => `${p.x},${p.y}`).join(' ')} fill="rgba(90,162,245,.15)" stroke="#5AA2F5" strokeWidth={Math.max(W, H) / 300} />
          {middles.map(m => <g key={`m${m.s}-${m.i}`} className="knot more" onPointerDown={e => { const l = [...onSide(m.s)]; l.splice(m.i, 0, { x: m.x, y: m.y }); setSide(m.s, l); grab(e, { side: m.s, i: m.i }, m) }}>
            <circle cx={m.x} cy={m.y} r={Math.max(W, H) / 38} fill="transparent" /><circle className="dot" cx={m.x} cy={m.y} r={Math.max(W, H) / 130} /></g>)}
          {sides.flatMap(({ s, points }) => points.map((p, i) => <g key={`k${s}-${i}`} className="knot" tabIndex={0} role="slider" aria-label={t('cornerPoint')} aria-describedby="corners-hint" aria-valuetext={`${Math.round(p.x)}, ${Math.round(p.y)}`}
            onDoubleClick={() => setSide(s, points.filter((_, j) => j !== i))}
            onKeyDown={e => { const d = arrows(e); if (d) { e.preventDefault(); place({ side: s, i }, within(p.x + d[0], p.y + d[1])) } else if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); setSide(s, points.filter((_, j) => j !== i)) } }}
            onPointerDown={e => grab(e, { side: s, i }, p)}><circle cx={p.x} cy={p.y} r={Math.max(W, H) / 38} fill="transparent" /><circle className="dot" cx={p.x} cy={p.y} r={Math.max(W, H) / 85} /></g>))}
          {quad.map((p, i) => (
            <circle key={i} className="handle" cx={p.x} cy={p.y} r={Math.max(W, H) / 45} strokeWidth={Math.max(W, H) / 250}
              tabIndex={0} role="slider" aria-label={t('cornerN', i + 1)} aria-describedby="corners-hint" aria-valuetext={`${Math.round(p.x)}, ${Math.round(p.y)}`}
              onKeyDown={e => {
                const d = arrows(e)
                if (d) { e.preventDefault(); nudge(i, d[0], d[1]) }
              }}
              onPointerDown={e => grab(e, i, p)} />
          ))}
        </svg>
        {held && <canvas className={`loupe${held.x > W / 2 && held.y < H / 2 ? ' left' : ''}`} ref={loupe} width={110} height={110} />}
      </div></div>
      <div className="scan-bar">
        <button className="btn" onClick={() => onTurn(quad, knots)}>⟳ {t('rotate')}</button>
        <button className="btn" onClick={async () => { const q = (await detectSheet(page.src)).quad; setRoom(roomFor(q, W, H)); setQuad(q); setKnots(NO_KNOTS) }}>{t('autoDetect')}</button>
        <button className="btn primary" onClick={() => onDone(quad, knots)}>{more ? t('useCornersNext', more) : t('useCorners')}</button>
      </div>
    </div>
  )
}

function Webcam({ onShot, onClose }: { onShot: (f: File) => void; onClose: () => void }) {
  const video = useRef<HTMLVideoElement>(null)
  const [err, setErr] = useState('')
  const [shots, setShots] = useState(0)
  useEffect(() => {
    let stream: MediaStream | null = null
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 3840 }, height: { ideal: 2160 } } })
      .then(s => { stream = s; if (video.current) { video.current.srcObject = s; video.current.play() } })
      .catch(e => setErr(['NotAllowedError', 'SecurityError'].includes((e as Error).name) ? t('camBlocked') : `${t('camBlocked')} (${(e as Error).name})`))
    return () => stream?.getTracks().forEach(tr => tr.stop())
  }, [])
  const shoot = () => {
    const v = video.current!
    const c = document.createElement('canvas')
    c.width = v.videoWidth; c.height = v.videoHeight
    c.getContext('2d')!.drawImage(v, 0, 0)
    c.toBlob(b => { if (b) { onShot(new File([b], `camera-${Date.now()}.jpg`, { type: 'image/jpeg' })); setShots(n => n + 1) } }, 'image/jpeg', 0.92)
  }
  return (
    <div className="scan-full">
      <div className="scan-room">{err ? <div className="warn" role="alert">{err}</div> : <video ref={video} playsInline muted aria-label={t('webcam')} />}</div>
      <div className="scan-bar"><button className="btn big" onClick={onClose}>{shots ? t('camDone', shots) : t('back')}</button><button className="btn primary big" data-autofocus onClick={shoot} disabled={!!err}>◉ {t('shoot')}</button></div>
    </div>
  )
}

const pdfItem = (file: Blob, title: string): Pending => ({ id: crypto.randomUUID(), title, tags: '', keepMetadata: true, pdf: file, images: [], created: Date.now(), space: targetSpace(getMe()?.spaces) })

/** The pages as one PDF, with their photos. */
async function scanItem(pages: Page[], title: string, tags: string, keep: boolean): Promise<Pending> {
  const pdf = await PDFDocument.create()
  for (const p of pages) {
    const jpg = await pdf.embedJpg(new Uint8Array(await (await toJpeg(p.result, p.filter === 'color' ? 0.82 : 0.75)).arrayBuffer()))
    const w = 595, h = (w / jpg.width) * jpg.height
    pdf.addPage([w, h]).drawImage(jpg, { x: 0, y: 0, width: w, height: h })
  }
  pdf.setTitle(title || 'Scan')
  pdf.setProducer('Docs')
  const pdfBytes = await pdf.save()
  const images = await Promise.all(pages.map(async (p, i) => {
    const raw = new Uint8Array(await p.file.arrayBuffer())
    const bytes = !keep && p.file.type === 'image/jpeg' ? stripJpegMetadata(raw) : raw
    return { name: p.file.name || `page${i + 1}.jpg`, blob: new Blob([bytes.slice().buffer as ArrayBuffer], { type: p.file.type || 'image/jpeg' }) }
  }))
  return { id: crypto.randomUUID(), title, tags, keepMetadata: keep, pdf: new Blob([pdfBytes.slice().buffer as ArrayBuffer], { type: 'application/pdf' }), images, created: Date.now(), space: targetSpace(getMe()?.spaces) }
}

/** Send a scan or a PDF; without network it waits on the device. Throws server errors (the pages stay). */
async function sendOrQueue(item: Pending): Promise<'sent' | 'queued'> {
  try {
    if ((await send(item)) === 'quarantined') toastError(t('scanQuarantined'))
    return 'sent'
  } catch (e) {
    if (e instanceof NetworkError) { await enqueue(item); return 'queued' }
    throw e
  }
}

/** Files that are no photos: PDFs and other documents go up unchanged (the intake takes PDFs only). */
async function uploadOthers(files: File[]) {
  if (!files.length) return
  const pdfs = files.filter(f => f.type === 'application/pdf' || /\.pdf$/i.test(f.name))
  if (isIntake()) {
    if (pdfs.length < files.length) toastError(t('intakeOnlyPdf'))
    for (const f of pdfs) {
      try { toast((await sendOrQueue(pdfItem(f, f.name.replace(/\.pdf$/i, '')))) === 'sent' ? t('sent') : t('queued')) } catch (e) { toastError(e) }
    }
    return
  }
  toast(t('uploading'))
  try {
    const r = await api.upload(files, targetSpace(getMe()?.spaces))
    if (r.added.length) toast(uploadedText(r.added.length, targetSpaceName(getMe()?.spaces)))
    if (r.errors.length) toastError(`${t('uploadErrors')}: ${r.errors.map(e => `${e.filename}: ${e.code === 'quarantined' ? t('quarantinedFile') : e.message}`).join('; ')}`)
    changed('docs', 'counts')
  } catch (e) {
    if (!(e instanceof NetworkError)) { toastError(e); return }
    // No network: PDFs wait on the device like scans; other files have to be chosen again later.
    for (const f of pdfs) await enqueue(pdfItem(f, f.name.replace(/\.pdf$/i, '')))
    if (pdfs.length) toast(t('queued'))
    if (pdfs.length < files.length) toastError(e)
  }
}

export function CapturePage({ keepDefault }: { keepDefault: boolean }) {
  usePageTitle(t('scan'))
  const [pages, setPages] = useState<Page[]>([])
  const [editing, setEditing] = useState<string | null>(null)
  const [busy, setBusy] = useState('')
  const [cam, setCam] = useState(false)
  const [qr, setQr] = useState(false)
  const [series, setSeries] = useState(false)
  const [filed, setFiled] = useState(0)
  const [closed, setClosed] = useState<number[]>([])  // documents of the series that are complete
  const developing = useRef(new Map<number, number>()), filing = useRef(new Set<number>())
  const [title, setTitle] = useState('')
  const [tags, setTags] = useState('')
  const [keep, setKeep] = useState(keepDefault)
  const [filter, setFilter] = useState<Filter>('gray')
  const [over, setOver] = useState(false)
  const restored = useRef(false)
  useEffect(() => setKeep(keepDefault), [keepDefault])

  // The scan in progress comes back after a reload; afterwards every change is kept on the device.
  useEffect(() => {
    let live = true
    loadDraft().then(async d => {
      if (d?.pages.length && live) {
        setBusy(t('processing'))
        const out: Page[] = []
        for (const p of d.pages) {
          try {
            const file = new File([p.file], p.name, { type: p.type })
            out.push(await render({ id: p.id, file, src: await loadBitmap(file), quad: p.quad as Quad, knots: p.knots as Knots | undefined, ask: p.ask, cut: p.cut, turns: p.turns, filter: p.filter as Filter }))
          } catch { /* a page that cannot be read again is dropped */ }
        }
        if (live) { setPages(out); setTitle(d.title); setTags(d.tags); setKeep(d.keep); setFilter(d.filter as Filter); toast(t('scanRestored', out.length)) }
        setBusy('')
      }
    }).finally(() => { restored.current = true })
    return () => { live = false }
  }, [])
  useEffect(() => {
    if (!restored.current) return
    const id = setTimeout(() => {
      if (!pages.length) clearDraft()
      else saveDraft({ title, tags, keep, filter, pages: pages.map(p => ({ id: p.id, file: p.file, name: p.file.name, type: p.file.type, quad: p.quad, knots: p.knots, ask: p.ask, cut: p.cut, turns: p.turns, filter: p.filter })) })
    }, 300)
    return () => clearTimeout(id)
  }, [pages, title, tags, keep, filter])

  /** Read a photo, find its sheet and draw the page. */
  const develop = async (file: File, id: string = crypto.randomUUID()) => {
    const src = await loadBitmap(file), found = await detectSheet(src)
    return render({ id, file, src, quad: found.quad, ask: !found.sure, cut: found.cut, turns: 0, filter })
  }
  /** The series: a photo for a document (pages stay in the order they were taken), or in the place of a page. */
  const shot = async (file: File, doc: number, replace?: string) => {
    const at = (n: number) => developing.current.set(doc, (developing.current.get(doc) ?? 0) + n)
    const id = replace ?? crypto.randomUUID(), order = Date.now()
    at(1)
    try {
      const page = { ...(await develop(file, id)), order }
      setPages(list => replace && list.some(x => x.id === replace) ? list.map(x => (x.id === replace ? { ...page, doc: x.doc, order: x.order } : x))
        : [...list, { ...page, doc }].sort((a, b) => (a.order ?? 0) - (b.order ?? 0)))
    } catch (e) { toastError(e) }
    at(-1)
    setClosed(c => [...c])  // a complete document may have waited for this page
  }
  // a complete document is filed once its pages are ready and none of them asks for something
  useEffect(() => {
    for (const doc of closed) {
      const own = pages.filter(p => p.doc === doc)
      if (developing.current.get(doc) || filing.current.has(doc) || own.some(troubled)) continue
      filing.current.add(doc)
      const over = () => setClosed(c => c.filter(d => d !== doc))
      if (!own.length) { over(); continue }
      void scanItem(own, '', '', keep).then(sendOrQueue).then(how => {
        setPages(list => list.filter(p => p.doc !== doc)); setFiled(n => n + 1); over()
        if (how === 'queued') toast(t('queued')); else changed('docs', 'counts')
      }).catch(e => { toastError(e); over(); setSeries(false) })  // refused: the pages wait on the scan page
    }
  }, [closed, pages, keep])
  /** Leaving the series: what is not filed yet waits on the scan page. */
  const endSeries = useCallback(() => { setSeries(false); setClosed([]); if (filed) toast(t('seriesFiled', filed)) }, [filed])
  /** A new photo in the place of a page. */
  const retake = async (id: string, file?: File) => {
    if (!file) return
    running.current++
    setBusy(t('processing'))
    try { const next = await develop(file, id); setPages(list => list.map(x => (x.id === id ? next : x))) } catch (e) { toastError(e) }
    if (!--running.current) setBusy('')
  }
  const add = async (files: File[]) => {
    const images = files.filter(f => f.type.startsWith('image/') && !/tiff|heic|heif|svg/.test(f.type))
    uploadOthers(files.filter(f => !images.includes(f)))
    if (!images.length) return
    try {
      for (const [i, file] of images.entries()) {  // every page shows as soon as it is done
        setBusy(images.length > 1 ? `${t('processing')} ${t('stackOf', i + 1, images.length)}` : t('processing'))
        const done = await develop(file)
        setPages(p => [...p, done])
      }
    } catch (e) { toastError(e) }
    setBusy('')
  }
  const running = useRef(0)  // several pages may be drawn again at once (going through the corners)
  const update = async (id: string, change: Partial<Page>) => {
    const p = pages.find(x => x.id === id)
    if (!p) return
    setPages(list => list.map(x => (x.id === id ? { ...x, ...change } : x)))
    running.current++
    setBusy(t('processing'))
    try {
      const next = await render({ ...p, ...change })
      setPages(list => list.map(x => (x.id === id && x.quad === next.quad && x.knots === next.knots && x.turns === next.turns && x.filter === next.filter ? next : x)))
    } catch (e) { toastError(e) }
    if (!--running.current) setBusy('')
  }
  /** The corners were seen: draw the page again if they moved. */
  const seen = (p: Page, q: Quad, k: Knots) => {
    const moved = q.some((c, i) => c.x !== p.quad[i].x || c.y !== p.quad[i].y)
    if (moved || k !== (p.knots ?? NO_KNOTS)) void update(p.id, { quad: q, knots: k, ask: false, ...(moved ? { cut: false } : {}) })
    else if (p.ask) setPages(list => list.map(x => (x.id === p.id ? { ...x, ask: false } : x)))
  }
  const setAllFilter = async (f: Filter) => {
    setFilter(f)
    setBusy(t('processing'))
    const next = await Promise.all(pages.map(p => render({ ...p, filter: f })))
    setPages(next)
    setBusy('')
  }
  const move = (i: number, d: number) => setPages(list => { const l = [...list]; const [x] = l.splice(i, 1); l.splice(Math.max(0, Math.min(l.length, i + d)), 0, x); return l })

  const save = async () => {
    if (!pages.length || busy) return
    setBusy(t('processing'))
    try {
      const how = await sendOrQueue(await scanItem(pages, title, tags, keep))
      toast(how === 'sent' ? t('sent') : t('queued'))
      if (how === 'sent') changed('docs', 'counts')
      setPages([]); setTitle(''); setTags(''); clearDraft()
    } catch (e) { toastError(e) }  // refused by the server: the pages stay, the reason is shown
    setBusy('')
  }

  const current = pages.find(p => p.id === editing), asking = pages.filter(p => p.ask)
  const pick = (accept: string, extra: Record<string, unknown> = {}) => (
    <input type="file" accept={accept || undefined} className="sr-only" {...extra} onChange={e => { add([...(e.target.files ?? [])]); e.target.value = '' }} />
  )
  return (
    <section className="cap" onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
      onDrop={e => { e.preventDefault(); setOver(false); add([...e.dataTransfer.files]) }}>
      <div className="page-head"><h1>{t('scanTitle')}</h1><HelpLink topic="scan" />{busy && <span className="muted small" role="status">{busy}</span>}</div>
      {!isIntake() && <TargetSpacePicker />}
      <WaitingScans />
      {cam && <Dialog className="scan-dlg" label={t('webcam')} onClose={() => setCam(false)}><Webcam onShot={f => add([f])} onClose={() => setCam(false)} /></Dialog>}
      {series && <Dialog className="scan-dlg" label={t('series')} onClose={endSeries}>
        <Series pages={pages.filter(p => p.doc)} filed={filed} paused={!!current} onShot={shot} onCorners={setEditing}
          onAccept={id => setPages(list => list.map(p => (p.id === id ? { ...p, ask: false, cut: false, poor: undefined } : p)))}
          onNext={doc => setClosed(c => [...c, doc])} onClose={endSeries} /></Dialog>}
      {qr && !cam && <QrScan onClose={() => setQr(false)} />}
      {current && <Dialog className="scan-dlg" label={t('adjustCorners')} onClose={() => setEditing(null)}><CornerEditor key={current.id} page={current} index={pages.indexOf(current)} total={pages.length} more={pages.filter(p => p.ask && p !== current).length}
        onStep={(by, q, k) => { seen(current, q, k); setEditing(pages[pages.indexOf(current) + by].id) }}
        onTurn={(q, k) => void update(current.id, { quad: q, knots: k, ask: false, turns: current.turns + 1 })}
        onDone={(q, k) => {
          if (!q) { setEditing(null); return }
          seen(current, q, k)
          // on to the next unclear page (from here on, then from the start), else back to the overview
          const i = pages.indexOf(current), rest = [...pages.slice(i + 1), ...pages.slice(0, i)]
          setEditing(rest.find(p => p.ask)?.id ?? null)
        }} /></Dialog>}
      {!qr && (
        <>
          <div className={`scan-drop ${over ? 'drop-on' : ''} ${pages.length ? 'compact' : ''}`}>
            {!pages.length && <b className="scan-title">{t('scanDropTitle')}</b>}
            <div className={`scan-actions${isIntake() ? ' few' : ''}`}>
              <label className="scan-tile main phone-only"><Glyph d={CAMERA} /><b>{t('takePhoto')}</b><small>{t('takePhotoHint')}</small>{pick('image/*', { capture: 'environment' })}</label>
              <label className="scan-tile pc-main"><Glyph d={PICTURES} /><b>{t('fromGallery')}</b>{pick('image/*', { multiple: true })}</label>
              {'mediaDevices' in navigator && <button className="scan-tile series-tile" onClick={() => { setFiled(0); setSeries(true) }} title={t('seriesHint')}><Glyph d={SHEETS} /><b>{t('series')}</b><small>{t('seriesShort')}</small></button>}
              <label className="scan-tile"><Glyph d={FILE} /><b>{t('uploadFiles')}</b>{pick(isIntake() ? 'application/pdf,image/*' : '', { multiple: true })}</label>
              {'mediaDevices' in navigator && <button className="scan-tile pc-only" onClick={() => setCam(true)}><Glyph d={CAMERA} /><b>{t('webcam')}</b></button>}
              {!isIntake() && <button className="scan-tile" onClick={() => setQr(true)} title={t('rcScanHint')}><Glyph d={QR} /><b>{t('rcScan')}</b></button>}
            </div>
            {!pages.length && <span className="small muted scan-note">{t('scanDrop')}</span>}
          </div>
          {pages.length > 0 && (
            <>
              <div className="seg" role="group" aria-label={t('scanFilter')}>
                {(['color', 'gray', 'bw'] as Filter[]).map(f => <button key={f} className={filter === f ? 'on' : ''} aria-pressed={filter === f} onClick={() => setAllFilter(f)}>{t(f === 'color' ? 'colour' : f === 'gray' ? 'grey' : 'bw')}</button>)}
              </div>
              {asking.length > 0 && <div className="row corner-hint" role="status"><span className="small warn grow">{t('checkCornersHint', asking.length, pages.length)}</span>
                <button className="btn sm" onClick={() => setEditing(asking[0].id)}>⌗ {t('checkCorners')}</button></div>}
              <ol className="pages">
                {pages.map((p, i) => (
                  <li key={p.id}>
                    <figure>
                      <button className="page-open" onClick={() => setEditing(p.id)} aria-label={`${t('adjustCorners')} (${t('page', i + 1)})`}><img src={p.preview} alt={t('page', i + 1)} /></button>
                      {p.ask && <button className="btn sm check-corners" onClick={() => setEditing(p.id)} aria-label={`${t('checkCorners')} (${t('page', i + 1)})`}>⌗ {t('checkCorners')}</button>}
                      {(p.cut || p.poor) && <div className="retake" role="note"><span>{t(p.poor === 'dark' ? 'retakeDark' : p.poor === 'blurred' ? 'retakeBlurred' : 'retakeCut')}</span>
                        <label className="btn sm">{t('retake')}<input type="file" accept="image/*" capture="environment" className="sr-only" aria-label={`${t('retake')} (${t('page', i + 1)})`} onChange={e => { void retake(p.id, e.target.files?.[0]); e.target.value = '' }} /></label></div>}
                      <figcaption className="page-tools">
                        <button className="btn icon" onClick={() => setEditing(p.id)} title={t('adjustCorners')} aria-label={`${t('adjustCorners')} (${t('page', i + 1)})`}>⌗</button>
                        <button className="btn icon" onClick={() => update(p.id, { turns: p.turns + 1 })} title={t('rotate')} aria-label={`${t('rotate')} (${t('page', i + 1)})`}>⟳</button>
                        <button className="btn icon" disabled={i === 0} onClick={() => move(i, -1)} title={t('rvMoveEarlier')} aria-label={`${t('rvMoveEarlier')} (${t('page', i + 1)})`}>←</button>
                        <button className="btn icon" disabled={i === pages.length - 1} onClick={() => move(i, 1)} title={t('scMoveLater')} aria-label={`${t('scMoveLater')} (${t('page', i + 1)})`}>→</button>
                        <button className="btn icon" onClick={() => setPages(l => l.filter(x => x.id !== p.id))} title={t('remove')} aria-label={`${t('remove')} (${t('page', i + 1)})`}>×</button>
                      </figcaption>
                    </figure>
                  </li>
                ))}
              </ol>
              <div className="kv">
                <label className="f">{t('title')}<input className="field" value={title} onChange={e => setTitle(e.target.value)} /></label>
                <label className="f">{t('tags')}<input className="field" value={tags} placeholder={t('tagsExample')} onChange={e => setTags(e.target.value)} /></label>
              </div>
              <label className="check"><input type="checkbox" checked={keep} onChange={e => setKeep(e.target.checked)} />{t('keepMetadata')}</label>
              <button className="btn primary big" onClick={save} disabled={!!busy}>{t('saveScan')}</button>
            </>
          )}
        </>
      )}
    </section>
  )
}
