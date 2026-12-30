// Image processing for the mobile capture, all on the device (works without network):
// corner detection, perspective correction (homography), enhancement (colour, grey, black and white).
// No OpenCV: a few hundred lines are enough for documents on a contrasting background (pixels.ts).
// The pixel work runs in a Web Worker (image.worker.ts) so the page stays responsive; where OffscreenCanvas or module
// workers are missing (or the worker fails), the same code runs on the main thread.
import { findSheet, renderPx, type Filter, type Found, type Poor, type Quad } from './pixels'
import type { WorkerReply, WorkerRequest } from './image.worker'

export type { Filter, Found, Point, Poor, Quad } from './pixels'

export async function loadBitmap(file: Blob, maxSide = 3000): Promise<HTMLCanvasElement> {
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' })
  const scale = Math.min(1, maxSide / Math.max(bmp.width, bmp.height))
  const c = document.createElement('canvas')
  c.width = Math.round(bmp.width * scale)
  c.height = Math.round(bmp.height * scale)
  c.getContext('2d')!.drawImage(bmp, 0, 0, c.width, c.height)
  bmp.close()
  return c
}

// --- the worker ------------------------------------------------------------------------------------------------------

type Pending = { resolve: (r: WorkerReply) => void; reject: (e: Error) => void }
let worker: Worker | null | undefined // undefined: not tried yet, null: not available
const pending = new Map<number, Pending>()
let nextId = 0

/** True where the scan can use the worker (OffscreenCanvas with 2D and module workers). */
export function workerSupported(): boolean {
  if (typeof Worker === 'undefined' || typeof OffscreenCanvas === 'undefined' || typeof createImageBitmap === 'undefined') return false
  try { return !!new OffscreenCanvas(1, 1).getContext('2d') } catch { return false }
}

function failAll(why: string) {
  worker?.terminate()
  worker = null
  for (const p of pending.values()) p.reject(new Error(why))
  pending.clear()
}

function getWorker(): Worker | null {
  if (worker !== undefined) return worker
  if (!workerSupported()) return (worker = null)
  try {
    worker = new Worker(new URL('./image.worker.ts', import.meta.url), { type: 'module' })
    worker.onmessage = (e: MessageEvent<WorkerReply>) => { const p = pending.get(e.data.id); pending.delete(e.data.id); p?.resolve(e.data) }
    worker.onerror = e => { e.preventDefault(); failAll(e.message || 'worker failed') }
    worker.onmessageerror = () => failAll('worker message failed')
  } catch {
    worker = null
  }
  return worker
}

type Request = WorkerRequest extends infer R ? R extends WorkerRequest ? Omit<R, 'id'> : never : never

/** How long a page may take in the worker before the scan gives up on it and works on the main thread (third review
 *  M7: a worker that never answers – crashed without an error event, killed by the browser – must not hang the scan). */
export const WORKER_TIMEOUT_MS = { quad: 8000, render: 30000 }

/** A promise that rejects after `ms`. */
export function withTimeout<T>(p: Promise<T>, ms: number, what = 'worker'): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined
  const late = new Promise<never>((_, reject) => { timer = setTimeout(() => reject(new Error(`${what} did not answer within ${ms} ms`)), ms) })
  return Promise.race([p, late]).finally(() => clearTimeout(timer))
}

/** Tests: put a fake worker in place (null: none). */
export function setWorkerForTests(w: Worker | null | undefined) { worker = w; pending.clear() }

/** Send to the worker; null when there is none, it failed or it did not answer in time (the caller then works on the
 *  main thread; a silent worker is dropped for the rest of the session). */
export async function ask(msg: Request, transfer: Transferable[]): Promise<WorkerReply | null> {
  const w = getWorker()
  if (!w) return null
  const id = ++nextId
  try {
    const reply = await withTimeout(new Promise<WorkerReply>((resolve, reject) => {
      pending.set(id, { resolve, reject })
      w.postMessage({ ...msg, id }, transfer)
    }), WORKER_TIMEOUT_MS[msg.op === 'quad' ? 'quad' : 'render'], 'scan worker')
    if (!reply.ok) throw new Error(reply.error)
    return reply
  } catch (e) {
    console.warn('scan: worker failed, working on the main thread', e)
    pending.delete(id)
    if (worker) failAll(String(e))  // the rest of the scan runs on the main thread
    return null
  }
}

export type Options = { worker?: boolean }

// --- corners ---------------------------------------------------------------------------------------------------------

/** The sheet's four corners (pixels.ts findSheet) and whether they are certain; not found: the whole picture, uncertain. */
export async function detectSheet(src: HTMLCanvasElement, opts: Options = {}): Promise<Found> {
  const scale = Math.min(1, 400 / Math.max(src.width, src.height))
  const w = Math.max(1, Math.round(src.width * scale)), h = Math.max(1, Math.round(src.height * scale))
  const c = document.createElement('canvas')
  c.width = w; c.height = h
  const ctx = c.getContext('2d', { willReadFrequently: true })!
  ctx.filter = 'blur(2px)'
  ctx.drawImage(src, 0, 0, w, h)
  const small = ctx.getImageData(0, 0, w, h)
  if (opts.worker !== false) {
    const r = await ask({ op: 'quad', data: small.data, width: w, height: h, srcW: src.width, srcH: src.height }, [small.data.buffer])
    if (r && 'found' in r) return r.found
  }
  const again = small.data.byteLength ? small : ctx.getImageData(0, 0, w, h) // the buffer went to a failed worker
  return findSheet(again, src.width, src.height)
}

// --- one page --------------------------------------------------------------------------------------------------------

/** `poor`: why a new photo would be better (blurred, too dark). */
export type Rendered = { result: HTMLCanvasElement; preview: Blob; poor?: Poor }

/** Straighten, turn and filter one page; the result as a canvas (for the PDF) and a small JPEG preview. */
export async function renderPage(src: HTMLCanvasElement, quad: Quad, turns: number, filter: Filter, opts: Options = {}): Promise<Rendered> {
  const out = document.createElement('canvas')
  if (opts.worker !== false && getWorker()) {
    const bitmap = await createImageBitmap(src)
    const r = await ask({ op: 'render', bitmap, quad, turns, filter, preview: 0.6 }, [bitmap])
    if (r && 'bitmap' in r) {
      out.width = r.width; out.height = r.height
      out.getContext('2d')!.drawImage(r.bitmap, 0, 0)
      r.bitmap.close()
      return { result: out, preview: r.preview, poor: r.poor }
    }
  }
  const seen: { poor?: Poor } = {}
  const px = renderPx(src.getContext('2d', { willReadFrequently: true })!.getImageData(0, 0, src.width, src.height), quad, turns, filter, seen)
  out.width = px.width; out.height = px.height
  out.getContext('2d')!.putImageData(new ImageData(px.data as Uint8ClampedArray<ArrayBuffer>, px.width, px.height), 0, 0)
  return { result: out, preview: await toJpeg(out, 0.6), poor: seen.poor }
}

export function toJpeg(c: HTMLCanvasElement, quality = 0.85): Promise<Blob> {
  return new Promise((resolve, reject) => c.toBlob(b => (b ? resolve(b) : reject(new Error('encode'))), 'image/jpeg', quality))
}

/** Remove EXIF/XMP (APP1) and IPTC (APP13) from a JPEG without re-encoding (same as the server). */
export function stripJpegMetadata(data: Uint8Array): Uint8Array {
  if (data[0] !== 0xff || data[1] !== 0xd8) return data
  const out: number[] = [0xff, 0xd8]
  let i = 2
  while (i + 4 <= data.length && data[i] === 0xff) {
    const marker = data[i + 1]
    if (marker === 0xda) break
    const len = (data[i + 2] << 8) | data[i + 3]
    if (marker !== 0xe1 && marker !== 0xed) for (let k = i; k < i + 2 + len; k++) out.push(data[k])
    i += 2 + len
  }
  const head = Uint8Array.from(out)
  const res = new Uint8Array(head.length + data.length - i)
  res.set(head, 0)
  res.set(data.subarray(i), head.length)
  return res
}
