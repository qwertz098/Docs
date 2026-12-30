// Web Worker of the scan (R8): the heavy pixel work runs here, so the page stays responsive while pages are
// straightened and filtered. Messages: see image.ts (WorkerRequest / WorkerReply).
import { findSheet, renderPx, type Filter, type Found, type Knots, type Quad, type Seen } from './pixels'

export type WorkerRequest =
  | { id: number; op: 'render'; bitmap: ImageBitmap; quad: Quad; knots?: Knots; turns: number; filter: Filter; preview: number }
  | { id: number; op: 'quad'; data: Uint8ClampedArray; width: number; height: number; srcW: number; srcH: number }
export type WorkerReply =
  | { id: number; ok: true; bitmap: ImageBitmap; width: number; height: number; preview: Blob; seen: Seen }
  | { id: number; ok: true; found: Found }
  | { id: number; ok: false; error: string }

type Scope = { onmessage: ((e: MessageEvent<WorkerRequest>) => void) | null; postMessage: (m: WorkerReply, transfer?: Transferable[]) => void }
const scope = self as unknown as Scope

scope.onmessage = async (e: MessageEvent<WorkerRequest>) => {
  const m = e.data
  try {
    if (m.op === 'quad') {
      scope.postMessage({ id: m.id, ok: true, found: findSheet({ data: m.data, width: m.width, height: m.height }, m.srcW, m.srcH) })
      return
    }
    const src = new OffscreenCanvas(m.bitmap.width, m.bitmap.height)
    const sctx = src.getContext('2d', { willReadFrequently: true })!
    sctx.drawImage(m.bitmap, 0, 0)
    m.bitmap.close()
    const seen: Seen = {}
    const out = renderPx(sctx.getImageData(0, 0, src.width, src.height), m.quad, m.turns, m.filter, seen, m.knots)
    const dst = new OffscreenCanvas(out.width, out.height)
    dst.getContext('2d')!.putImageData(new ImageData(out.data as Uint8ClampedArray<ArrayBuffer>, out.width, out.height), 0, 0)
    const preview = await dst.convertToBlob({ type: 'image/jpeg', quality: m.preview })
    const bitmap = dst.transferToImageBitmap()
    scope.postMessage({ id: m.id, ok: true, bitmap, width: out.width, height: out.height, preview, seen }, [bitmap])
  } catch (err) {
    scope.postMessage({ id: m.id, ok: false, error: String((err as Error)?.message ?? err) })
  }
}
