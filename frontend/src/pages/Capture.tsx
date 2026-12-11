// Scan with phone or PC: photos from the camera, the file picker, drag and drop or the webcam. Each page is straightened
// and cropped automatically; the detected frame is a proposal the person can adjust (mouse or finger) before saving.
import { PDFDocument } from 'pdf-lib'
import { useEffect, useRef, useState } from 'react'
import { changed } from '../App'
import { enqueue, send, type Pending } from '../capture/queue'
import { detectQuad, enhance, loadBitmap, rotate, stripJpegMetadata, toJpeg, warp, type Filter, type Quad } from '../capture/image'
import { HelpLink } from './Help'
import { t } from '../i18n'
import { toast } from '../ui'

type Page = { id: string; file: File; src: HTMLCanvasElement; quad: Quad; turns: number; filter: Filter; result: HTMLCanvasElement; preview: string }

async function render(p: Omit<Page, 'result' | 'preview'>): Promise<Page> {
  const result = enhance(rotate(warp(p.src, p.quad), p.turns), p.filter)
  const preview = URL.createObjectURL(await toJpeg(result, 0.6))
  return { ...p, result, preview }
}

function CornerEditor({ page, onDone }: { page: Page; onDone: (q: Quad | null) => void }) {
  const [quad, setQuad] = useState<Quad>(page.quad)
  const [drag, setDrag] = useState<number | null>(null)
  const stage = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const loupe = useRef<HTMLCanvasElement>(null)
  const W = page.src.width, H = page.src.height
  useEffect(() => {
    const c = canvas.current!
    c.width = Math.min(1200, W); c.height = Math.round((c.width / W) * H)
    c.getContext('2d')!.drawImage(page.src, 0, 0, c.width, c.height)
  }, [page, W, H])
  const toImage = (e: React.PointerEvent) => {
    const r = stage.current!.getBoundingClientRect()
    return { x: Math.max(0, Math.min(W, ((e.clientX - r.left) / r.width) * W)), y: Math.max(0, Math.min(H, ((e.clientY - r.top) / r.height) * H)) }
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
  return (
    <div className="col">
      <div className="small muted">{t('corners')}</div>
      <div className="cap-stage" ref={stage}
        onPointerMove={e => { if (drag === null) return; const p = toImage(e); const q = [...quad] as Quad; q[drag] = p; setQuad(q); drawLoupe(p.x, p.y) }}
        onPointerUp={() => setDrag(null)} onPointerLeave={() => setDrag(null)}>
        <canvas ref={canvas} />
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
          <polygon points={quad.map(p => `${p.x},${p.y}`).join(' ')} fill="rgba(90,162,245,.15)" stroke="#5AA2F5" strokeWidth={Math.max(W, H) / 300} />
          {quad.map((p, i) => (
            <circle key={i} className="handle" cx={p.x} cy={p.y} r={Math.max(W, H) / 45} strokeWidth={Math.max(W, H) / 250}
              onPointerDown={e => { (e.target as Element).setPointerCapture?.(e.pointerId); setDrag(i); drawLoupe(p.x, p.y) }} />
          ))}
        </svg>
        {drag !== null && <canvas className="loupe" ref={loupe} width={110} height={110} />}
      </div>
      <div className="row">
        <button className="btn primary" onClick={() => onDone(quad)}>{t('useCorners')}</button>
        <button className="btn" onClick={() => setQuad(detectQuad(page.src))}>{t('autoDetect')}</button>
        <button className="btn ghost" onClick={() => onDone(null)}>{t('back')}</button>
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
    c.toBlob(b => { if (b) { onShot(new File([b], `kamera-${Date.now()}.jpg`, { type: 'image/jpeg' })); setShots(n => n + 1) } }, 'image/jpeg', 0.92)
  }
  return (
    <div className="col">
      {err ? <div className="warn">{err}</div> : <video ref={video} playsInline muted style={{ width: '100%', borderRadius: 12, background: '#000' }} />}
      <div className="row"><button className="btn primary big" onClick={shoot} disabled={!!err}>◉ {t('shoot')}</button><button className="btn big" onClick={onClose}>{shots ? t('camDone', shots) : t('back')}</button></div>
    </div>
  )
}

export function CapturePage({ keepDefault }: { keepDefault: boolean }) {
  const [pages, setPages] = useState<Page[]>([])
  const [editing, setEditing] = useState<string | null>(null)
  const [busy, setBusy] = useState('')
  const [cam, setCam] = useState(false)
  const [title, setTitle] = useState('')
  const [tags, setTags] = useState('')
  const [keep, setKeep] = useState(keepDefault)
  const [filter, setFilter] = useState<Filter>('gray')
  const [over, setOver] = useState(false)
  useEffect(() => setKeep(keepDefault), [keepDefault])

  const add = async (files: File[]) => {
    const images = files.filter(f => f.type.startsWith('image/'))
    if (!images.length) return
    setBusy(t('processing'))
    try {
      const out: Page[] = []
      for (const file of images) {
        const src = await loadBitmap(file)
        out.push(await render({ id: crypto.randomUUID(), file, src, quad: detectQuad(src), turns: 0, filter }))
      }
      setPages(p => [...p, ...out])
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
    setBusy('')
  }
  const update = async (id: string, change: Partial<Page>) => {
    const p = pages.find(x => x.id === id)
    if (!p) return
    setBusy(t('processing'))
    const next = await render({ ...p, ...change })
    setPages(list => list.map(x => (x.id === id ? next : x)))
    setBusy('')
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
    if (!pages.length) return
    setBusy(t('processing'))
    try {
      const pdf = await PDFDocument.create()
      for (const p of pages) {
        const jpg = await pdf.embedJpg(new Uint8Array(await (await toJpeg(p.result, p.filter === 'color' ? 0.82 : 0.75)).arrayBuffer()))
        const w = 595, h = (w / jpg.width) * jpg.height
        pdf.addPage([w, h]).drawImage(jpg, { x: 0, y: 0, width: w, height: h })
      }
      pdf.setTitle(title || 'Scan')
      pdf.setProducer('Docs')
      const pdfBytes = await pdf.save()
      const pdfBlob = new Blob([pdfBytes.slice().buffer as ArrayBuffer], { type: 'application/pdf' })
      const images = await Promise.all(pages.map(async (p, i) => {
        const raw = new Uint8Array(await p.file.arrayBuffer())
        const bytes = !keep && p.file.type === 'image/jpeg' ? stripJpegMetadata(raw) : raw
        return { name: p.file.name || `page${i + 1}.jpg`, blob: new Blob([bytes.slice().buffer as ArrayBuffer], { type: p.file.type || 'image/jpeg' }) }
      }))
      const item: Pending = { id: crypto.randomUUID(), title, tags, keepMetadata: keep, pdf: pdfBlob, images, created: Date.now() }
      try {
        const r = await send(item)
        if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
        toast(t('sent'))
        changed()
      } catch (e) {
        if (e instanceof TypeError || !navigator.onLine) { await enqueue(item); toast(t('queued')); window.dispatchEvent(new Event('docs:queued')) }
        else throw e
      }
      setPages([]); setTitle(''); setTags('')
    } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
    setBusy('')
  }

  const current = pages.find(p => p.id === editing)
  return (
    <section className="cap" onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
      onDrop={e => { e.preventDefault(); setOver(false); add([...e.dataTransfer.files]) }}>
      <div className="page-head"><h1>{t('scanTitle')}</h1>{busy && <span className="muted small">{busy}</span>}</div>
      {cam && <Webcam onShot={f => add([f])} onClose={() => setCam(false)} />}
      {current && <CornerEditor page={current} onDone={async q => { setEditing(null); if (q) await update(current.id, { quad: q }) }} />}
      {!cam && !current && (
        <>
          <div className={`scan-drop ${over ? 'drop-on' : ''} ${pages.length ? 'compact' : ''}`}>
            <svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><path d="M4 8V5h3M17 4h3v4M20 16v4h-3M7 20H4v-4M9 12a3 3 0 106 0 3 3 0 00-6 0" /></svg>
            {!pages.length && <b className="scan-title">{t('scanDropTitle')}</b>}
            <div className="row scan-actions">
              <label className="btn primary big phone-first">{t('takePhoto')}<input type="file" accept="image/*" capture="environment" hidden onChange={e => { add([...(e.target.files ?? [])]); e.target.value = '' }} /></label>
              <label className="btn big pc-first">{t('fromGallery')}<input type="file" accept="image/*" multiple hidden onChange={e => { add([...(e.target.files ?? [])]); e.target.value = '' }} /></label>
              {'mediaDevices' in navigator && <button className="btn big" onClick={() => setCam(true)}>{t('webcam')}</button>}
              <HelpLink topic="scan" />
            </div>
            {!pages.length && <span className="small muted" style={{ maxWidth: 520 }}>{t('scanDrop')}</span>}
          </div>
          {pages.length > 0 && (
            <>
              <div className="seg" role="group" aria-label="filter">
                {(['color', 'gray', 'bw'] as Filter[]).map(f => <button key={f} className={filter === f ? 'on' : ''} onClick={() => setAllFilter(f)}>{t(f === 'color' ? 'colour' : f === 'gray' ? 'grey' : 'bw')}</button>)}
              </div>
              <div className="pages">
                {pages.map((p, i) => (
                  <figure key={p.id}>
                    <img src={p.preview} alt={t('page', i + 1)} />
                    <figcaption className="row" style={{ gap: 4 }}>
                      <button className="btn" style={{ height: 30, padding: '0 6px' }} onClick={() => setEditing(p.id)} title={t('adjustCorners')}>⌗</button>
                      <button className="btn" style={{ height: 30, padding: '0 6px' }} onClick={() => update(p.id, { turns: p.turns + 1 })} title={t('rotate')}>⟳</button>
                      <button className="btn" style={{ height: 30, padding: '0 6px' }} onClick={() => move(i, -1)} title={t('moveUp')}>←</button>
                      <button className="btn" style={{ height: 30, padding: '0 6px' }} onClick={() => setPages(l => l.filter(x => x.id !== p.id))} title={t('remove')}>×</button>
                    </figcaption>
                  </figure>
                ))}
              </div>
              <div className="kv">
                <label className="f">{t('title')}<input className="field" value={title} onChange={e => setTitle(e.target.value)} /></label>
                <label className="f">{t('tags')}<input className="field" value={tags} placeholder="Auto, Steuer 2026" onChange={e => setTags(e.target.value)} /></label>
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
