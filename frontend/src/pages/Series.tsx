// Photographing one sheet after the other (owner, 2026-12-30: „einfach hintereinander wegknipsen und automatisch
// nachbearbeiten und ablegen. Nur bei Problemen melden“). The camera looks for the sheet all the time and takes the picture
// by itself once a clear sheet lies still; every page is worked on in the background. The pages belong to one document until
// *Next document*, which files it. Only a page with a problem says something, right away, while its sheet is still at hand.
import { useEffect, useRef, useState } from 'react'
import { detectSheet, type Point, type Poor } from '../capture/image'
import { t } from '../i18n'

export type SeriesPage = { id: string; doc?: number; ask?: boolean; cut?: boolean; poor?: Poor; preview: string }
export const troubled = (p: SeriesPage) => !!(p.ask || p.cut || p.poor)

const AUTO = 'docs.scanAuto'
const remembered = () => { try { return localStorage.getItem(AUTO) !== '0' } catch { return true } }

/** When to take the picture: the same clear sheet three looks in a row, and something else in sight since the last one. */
export class Trigger {
  private last: Point[] | null = null
  private still = 0
  private other = 0
  private taken: Uint8Array | null = null
  armed = true
  /** `scene`: the picture in a few hundred grey values; `size`: the longer side of the picture. */
  look(quad: Point[] | null, scene: Uint8Array, size: number): boolean {
    if (!this.armed && this.taken) {
      let sum = 0
      for (let i = 0; i < scene.length; i++) sum += Math.abs(scene[i] - this.taken[i])
      // two looks in a row: the preview may flash or go dark for a moment while the camera takes a photo
      this.other = sum / scene.length > 10 ? this.other + 1 : 0
      if (this.other >= 2) this.armed = true
    }
    const same = quad && this.last && quad.every((p, i) => Math.hypot(p.x - this.last![i].x, p.y - this.last![i].y) < size * 0.012)
    this.still = same ? this.still + 1 : 0
    this.last = quad
    return this.armed && this.still >= 2
  }
  took(scene: Uint8Array) { this.taken = scene; this.armed = false; this.still = this.other = 0 }
  again() { this.armed = true; this.still = 0 }
}

/** The best picture the camera gives: a real photo where the browser can (Chrome), else the frame in sight. */
async function photo(video: HTMLVideoElement): Promise<File> {
  const name = `scan-${Date.now()}.jpg`
  const track = (video.srcObject as MediaStream | null)?.getVideoTracks()[0]
  const Capture = (window as unknown as { ImageCapture?: new (t: MediaStreamTrack) => { takePhoto(): Promise<Blob> } }).ImageCapture
  if (Capture && track) {
    try {
      const blob = await Promise.race([new Capture(track).takePhoto(), new Promise<never>((_, no) => setTimeout(() => no(new Error('late')), 3000))])
      if (blob.size && blob.type.startsWith('image/')) return new File([blob], name, { type: blob.type })
    } catch { /* the frame will do */ }
  }
  const c = document.createElement('canvas')
  c.width = video.videoWidth; c.height = video.videoHeight
  c.getContext('2d')!.drawImage(video, 0, 0)
  const blob = await new Promise<Blob>((yes, no) => c.toBlob(b => (b ? yes(b) : no(new Error('encode'))), 'image/jpeg', 0.92))
  return new File([blob], name, { type: 'image/jpeg' })
}

export function Series({ pages, filed, paused, onShot, onAccept, onCorners, onNext, onClose }: {
  pages: SeriesPage[]; filed: number
  /** Something lies over the camera (the corners of a page): no pictures meanwhile. */
  paused: boolean
  /** A new photo for this document, or in the place of a page; resolves when the page is ready. */
  onShot: (f: File, doc: number, replace?: string) => Promise<void>
  onAccept: (id: string) => void; onCorners: (id: string) => void
  /** This document is complete: file it as soon as its pages are ready and without problems. */
  onNext: (doc: number) => void
  onClose: () => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  const [err, setErr] = useState('')
  const [size, setSize] = useState<{ w: number; h: number } | null>(null)
  const [seen, setSeen] = useState<Point[] | null>(null)
  const [auto, setAuto] = useState(remembered)
  const [doc, setDoc] = useState(() => Date.now())
  const [working, setWorking] = useState(0)
  const [flash, setFlash] = useState(0)
  const [replace, setReplace] = useState<string | null>(null)
  const [ending, setEnding] = useState(false)
  const trigger = useRef(new Trigger()), busy = useRef(false)

  useEffect(() => {
    let stream: MediaStream | null = null, live = true
    const media = navigator.mediaDevices
    if (!media) { setErr(t('camBlocked')); return }
    media.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 3840 }, height: { ideal: 2160 } } })
      .then(s => { if (!live) { s.getTracks().forEach(tr => tr.stop()); return } stream = s; if (video.current) { video.current.srcObject = s; void video.current.play() } })
      .catch(e => setErr(['NotAllowedError', 'SecurityError'].includes((e as Error).name) ? t('camBlocked') : `${t('camBlocked')} (${(e as Error).name})`))
    return () => { live = false; stream?.getTracks().forEach(tr => tr.stop()) }
  }, [])

  const scene = () => {
    const c = document.createElement('canvas')
    c.width = c.height = 24
    const x = c.getContext('2d', { willReadFrequently: true })!
    x.drawImage(video.current!, 0, 0, 24, 24)
    const d = x.getImageData(0, 0, 24, 24).data
    return Uint8Array.from({ length: 576 }, (_, i) => d[i * 4] * 0.3 + d[i * 4 + 1] * 0.59 + d[i * 4 + 2] * 0.11)
  }
  const shoot = async () => {
    const v = video.current
    if (!v?.videoWidth || busy.current) return
    busy.current = true
    try {
      trigger.current.took(scene())
      const file = await photo(v), into = replace
      setFlash(n => n + 1); setReplace(null)
      navigator.vibrate?.(30)
      setWorking(n => n + 1)
      void onShot(file, doc, into ?? undefined).finally(() => setWorking(n => n - 1))
    } finally { busy.current = false }
  }
  const act = useRef(shoot)
  useEffect(() => { act.current = shoot })

  // look for the sheet a few times a second: its outline is shown, and a still, clear one is taken
  useEffect(() => {
    if (!size || paused || ending) return
    let live = true
    const look = async () => {
      while (live) {
        const v = video.current
        if (v && v.videoWidth && !busy.current && document.visibilityState === 'visible') {
          const s = Math.min(1, 800 / Math.max(v.videoWidth, v.videoHeight)), c = document.createElement('canvas')
          c.width = Math.round(v.videoWidth * s); c.height = Math.round(v.videoHeight * s)
          c.getContext('2d')!.drawImage(v, 0, 0, c.width, c.height)
          const now = scene(), found = await detectSheet(c).catch(() => null)
          if (!live) return
          const clear = found?.sure && !found.cut ? found.quad.map(p => ({ x: p.x / s, y: p.y / s })) : null
          setSeen(clear)
          if (trigger.current.look(clear, now, Math.max(v.videoWidth, v.videoHeight)) && auto) await act.current()
        }
        await new Promise(r => setTimeout(r, 250))
      }
    }
    void look()
    return () => { live = false }
  }, [size, paused, ending, auto])

  const mine = pages.filter(p => p.doc === doc), trouble = pages.find(p => troubled(p) && p.id !== replace)
  // done: once everything is filed the camera closes by itself
  useEffect(() => { if (ending && !working && !pages.length) onClose() }, [ending, working, pages.length, onClose])
  const next = () => { if (mine.length || working) { onNext(doc); setDoc(d => d + 1) } }
  const reason = trouble && t(trouble.poor === 'dark' ? 'retakeDark' : trouble.poor === 'blurred' ? 'retakeBlurred' : trouble.cut ? 'retakeCut' : 'seriesUnclear')
  return (
    <div className="scan-full series">
      <div className="scan-top">
        <button className="btn icon" onClick={onClose} title={t('back')} aria-label={t('back')}>×</button>
        <span className="small grow" role="status">{replace ? t('seriesReplace') : `${t('seriesPages', mine.length)}${filed ? ` · ${t('seriesFiled', filed)}` : ''}${working || (ending && pages.length) ? ' …' : ''}`}</span>
        <button className={`btn sm${auto ? ' on' : ''}`} aria-pressed={auto} onClick={() => { setAuto(!auto); try { localStorage.setItem(AUTO, auto ? '0' : '1') } catch { /* private mode */ } }}>{auto && '✓ '}{t('seriesAuto')}</button>
      </div>
      <div className="scan-room">
        {err ? <div className="warn" role="alert">{err}</div> : (
          <div className="cap-stage" style={{ '--r': size ? size.w / size.h : 0.75 } as React.CSSProperties}>
            <video ref={video} playsInline muted aria-label={t('webcam')} onLoadedMetadata={e => setSize({ w: e.currentTarget.videoWidth, h: e.currentTarget.videoHeight })} onResize={e => setSize({ w: e.currentTarget.videoWidth, h: e.currentTarget.videoHeight })} />
            {size && seen && <svg viewBox={`0 0 ${size.w} ${size.h}`} aria-hidden="true"><polygon points={seen.map(p => `${p.x},${p.y}`).join(' ')} fill="rgba(90,162,245,.18)" stroke="#5AA2F5" strokeWidth={Math.max(size.w, size.h) / 200} /></svg>}
            {flash > 0 && <i key={flash} className="scan-flash" />}
          </div>
        )}
        {trouble && (
          <div className="scan-trouble" role="alert">
            <img src={trouble.preview} alt="" />
            <div className="grow"><p>{reason}</p>
              <div className="row">
                <button className="btn sm primary" onClick={() => { setReplace(trouble.id); setEnding(false); trigger.current.again() }}>{t('retake')}</button>
                {trouble.ask && <button className="btn sm" onClick={() => onCorners(trouble.id)}>{t('checkCorners')}</button>}
                <button className="btn sm" onClick={() => onAccept(trouble.id)}>{t('seriesKeep')}</button>
              </div>
            </div>
          </div>
        )}
      </div>
      <div className="scan-bar">
        <button className="btn" onClick={next} disabled={!mine.length && !working}>{t('seriesNext')}</button>
        <button className="btn primary" data-autofocus onClick={() => void shoot()} disabled={!!err}>◉ {t('shoot')}</button>
        <button className="btn" onClick={() => { next(); setReplace(null); setEnding(true) }}>{t('seriesDone')}</button>
      </div>
    </div>
  )
}
