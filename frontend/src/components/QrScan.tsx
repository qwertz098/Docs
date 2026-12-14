// "Scan QR code" under Scan: the camera reads the code where the browser can (BarcodeDetector), otherwise a picture
// (or PDF) is chosen and the server reads it. A link to a digital receipt shows its host and "Fetch receipt": only that
// click makes Docs fetch it (a request to the outside); nothing is fetched while a code is read. The TSE code of a
// paper receipt shows what it holds; storing the receipt itself is a scan (Docs reads the code from it then).
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type QrCode } from '../api'
import { ReceiptFacts } from './Receipt'
import { changed } from '../lib/events'
import { getMe } from '../lib/session'
import { targetSpace, targetSpaceName } from '../lib/space'
import { toast, toastError } from '../lib/toast'
import { uploadedText } from '../lib/uploaded'
import { t } from '../i18n'

type Detected = { rawValue: string }
type Detector = { detect: (src: ImageBitmapSource) => Promise<Detected[]> }
type DetectorClass = { new (o: { formats: string[] }): Detector; getSupportedFormats?: () => Promise<string[]> }

/** The browser's own QR reader, where there is one (Chrome on Android, macOS, ChromeOS; not Firefox, not Safari on iOS < 17). */
async function qrDetector(): Promise<Detector | null> {
  const D = (window as unknown as { BarcodeDetector?: DetectorClass }).BarcodeDetector
  if (!D) return null
  try {
    if (D.getSupportedFormats && !(await D.getSupportedFormats()).includes('qr_code')) return null
    return new D({ formats: ['qr_code'] })
  } catch { return null }
}

const b64 = async (f: Blob) => {
  const bytes = new Uint8Array(await f.arrayBuffer())
  let s = ''
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  return btoa(s)
}

const PROBLEM: Record<string, 'rcHttpsOnly' | 'rcPrivate' | 'rcBadUrl'> = { https_only: 'rcHttpsOnly', private_address: 'rcPrivate', bad_url: 'rcBadUrl' }

function LiveReader({ detector, onCode, onClose }: { detector: Detector; onCode: (text: string) => void; onClose: () => void }) {
  const video = useRef<HTMLVideoElement>(null)
  const report = useRef(onCode)
  const [err, setErr] = useState('')
  useEffect(() => { report.current = onCode }, [onCode])
  useEffect(() => {
    let stream: MediaStream | null = null, timer = 0, done = false
    const look = async () => {
      const v = video.current
      if (done || !v || v.readyState < 2) { timer = window.setTimeout(look, 250); return }
      try {
        const found = (await detector.detect(v)).find(c => c.rawValue)
        if (found && !done) { done = true; report.current(found.rawValue); return }
      } catch { /* a frame that cannot be read: the next one */ }
      timer = window.setTimeout(look, 250)
    }
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: 'environment' } })
      .then(s => { stream = s; if (video.current) { video.current.srcObject = s; video.current.play().catch(() => {}) } look() })
      .catch(e => setErr(['NotAllowedError', 'SecurityError'].includes((e as Error).name) ? t('camBlocked') : `${t('camBlocked')} (${(e as Error).name})`))
    return () => { done = true; clearTimeout(timer); stream?.getTracks().forEach(tr => tr.stop()) }
  }, [detector])
  return (
    <div className="col">
      {err ? <div className="warn" role="alert">{err}</div> : <video ref={video} className="qr-video" playsInline muted aria-label={t('rcCamera')} />}
      {!err && <span className="small muted">{t('rcAim')}</span>}
      <div className="row"><button className="btn" onClick={onClose}>{t('back')}</button></div>
    </div>
  )
}

function CodeResult({ c, image }: { c: QrCode; image: File | null }) {
  const [busy, setBusy] = useState(false)
  const [doc, setDoc] = useState<{ id: string } | null>(null)
  const space = targetSpace(getMe()?.spaces)
  const fetchIt = async () => {
    if (!c.url || busy) return
    setBusy(true)
    try {
      const r = await api.fetchReceipt(c.url, space)
      if ('quarantined' in r) toastError(t('rcQuarantined'))
      else { setDoc(r); toast(uploadedText(1, targetSpaceName(getMe()?.spaces))); changed('docs', 'counts') }
    } catch (e) { toastError(e) }
    setBusy(false)
  }
  const storePicture = async () => {
    if (!image || busy) return
    setBusy(true)
    try {
      const r = await api.upload([image], space)
      if (r.added.length) { setDoc(r.added[0]); toast(uploadedText(1, targetSpaceName(getMe()?.spaces))); changed('docs', 'counts') }
      if (r.errors.length) toastError(r.errors.map(e => (e.code === 'quarantined' ? t('quarantinedFile') : e.message)).join('; '))
    } catch (e) { toastError(e) }
    setBusy(false)
  }
  const opened = doc && <Link className="btn primary" to={`/documents/${doc.id}`}>{t('rcOpen')}</Link>
  if (c.kind === 'url') {
    return (
      <div className="card col qr-result">
        <span className="small muted">{t('rcLink')}</span>
        <b className="mono break qr-host">{c.host ?? '–'}</b>
        <span className="small muted mono break">{c.url}</span>
        {c.fetchable
          ? <>
            <span className="small">{t('rcFetchHint')}</span>
            <div className="row">{opened || <button className="btn primary" disabled={busy} onClick={fetchIt}>{busy ? t('processing') : t('rcFetch')}</button>}</div>
          </>
          : <div className="warn small" role="note">{t(PROBLEM[c.problem ?? 'bad_url'] ?? 'rcBadUrl')}</div>}
      </div>
    )
  }
  if (c.kind === 'receipt' && c.receipt) {
    return (
      <div className="card col qr-result ei-view rc-view">
        <b>🧾 {t('rcTitle')}</b>
        <ReceiptFacts r={c.receipt} />
        <span className="small">{t('rcPaperHint')}</span>
        {image && <div className="row">{opened || <button className="btn primary" disabled={busy} onClick={storePicture}>{t('rcStorePicture')}</button>}</div>}
      </div>
    )
  }
  return (
    <div className="card col qr-result">
      <span className="small muted">{t('rcPlainText')}</span>
      <span className="mono break small">{c.text.length > 300 ? `${c.text.slice(0, 300)}…` : c.text}</span>
    </div>
  )
}

export function QrScan({ onClose }: { onClose: () => void }) {
  const [detector, setDetector] = useState<Detector | null>(null)
  const [live, setLive] = useState(false)
  const [codes, setCodes] = useState<QrCode[] | null>(null)
  const [image, setImage] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { qrDetector().then(d => { setDetector(d); if (d && 'mediaDevices' in navigator) setLive(true) }) }, [])

  const fromText = async (text: string) => {
    setLive(false); setBusy(true); setImage(null)
    try { setCodes((await api.readQr({ text })).codes) } catch (e) { toastError(e) }
    setBusy(false)
  }
  const fromFile = async (f: File | undefined) => {
    if (!f) return
    setLive(false); setBusy(true); setCodes(null); setImage(f.type.startsWith('image/') || f.type === 'application/pdf' ? f : null)
    try {
      let texts: string[] = []
      if (detector && f.type.startsWith('image/')) {  // the browser's reader first: the picture stays on the device
        try { texts = (await detector.detect(await createImageBitmap(f))).map(c => c.rawValue).filter(Boolean) } catch { texts = [] }
      }
      const out: QrCode[] = []
      if (texts.length) { for (const text of [...new Set(texts)]) out.push(...(await api.readQr({ text })).codes) }
      else out.push(...(await api.readQr({ filename: f.name || 'qr.jpg', content_base64: await b64(f), content_type: f.type || undefined })).codes)
      setCodes(out)
    } catch (e) { toastError(e) }
    setBusy(false)
  }
  return (
    <section className="col qr-scan" aria-label={t('rcScan')}>
      <h2>▦ {t('rcScan')}</h2>
      {live && detector
        ? <LiveReader detector={detector} onCode={fromText} onClose={() => setLive(false)} />
        : <span className="small muted">{t('rcIntro')}</span>}
      {busy && <span className="muted small" role="status">{t('processing')}</span>}
      {codes && codes.length === 0 && <div className="warn small" role="note">{t('rcNoCode')}</div>}
      {codes?.map((c, i) => <CodeResult key={`${i}:${c.text}`} c={c} image={image} />)}
      <div className="row">
        {!live && detector && 'mediaDevices' in navigator && <button className="btn" onClick={() => { setCodes(null); setLive(true) }}>{t('rcCamera')}</button>}
        <label className="btn">{t('rcPickImage')}
          <input type="file" accept="image/*,application/pdf" className="sr-only" onChange={e => { void fromFile(e.target.files?.[0]); e.target.value = '' }} />
        </label>
        <button className="btn ghost" onClick={onClose}>{t('back')}</button>
      </div>
    </section>
  )
}
