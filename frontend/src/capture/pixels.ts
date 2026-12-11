// The pixel work of the scan, without DOM or canvas: corner detection on a small grey picture, perspective correction
// (homography, bilinear sampling), quarter turns and the filters. Runs in the Web Worker (image.worker.ts) and, where
// OffscreenCanvas or workers are missing, on the main thread – the same code, so both give the same pages.

export type Point = { x: number; y: number }
export type Quad = [Point, Point, Point, Point] // top left, top right, bottom right, bottom left
export type Filter = 'color' | 'gray' | 'bw'
/** RGBA pixels, as in ImageData (which fits this type). */
export type Px = { data: Uint8ClampedArray; width: number; height: number }

const px = (width: number, height: number): Px => ({ data: new Uint8ClampedArray(width * height * 4), width, height })

function otsu(gray: Uint8ClampedArray | Uint8Array): number {
  const hist = new Array(256).fill(0)
  for (const v of gray) hist[v]++
  const total = gray.length
  let sum = 0
  for (let i = 0; i < 256; i++) sum += i * hist[i]
  let sumB = 0, wB = 0, best = 0, threshold = 127
  for (let t = 0; t < 256; t++) {
    wB += hist[t]
    if (!wB) continue
    const wF = total - wB
    if (!wF) break
    sumB += t * hist[t]
    const mB = sumB / wB, mF = (sum - sumB) / wF
    const between = wB * wF * (mB - mF) ** 2
    if (between > best) { best = between; threshold = t }
  }
  return threshold
}

/** Largest bright region (the paper) in a small, blurred copy and its four extreme corners, in the coordinates of the
 *  full picture (srcW × srcH). Falls back to a slightly inset frame. */
export function findQuad(small: Px, srcW: number, srcH: number): Quad {
  const { width: w, height: h, data: d } = small
  const inv = srcW / w
  const gray = new Uint8Array(w * h)
  for (let i = 0; i < w * h; i++) gray[i] = (d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114) | 0
  const t = otsu(gray)
  const seen = new Uint8Array(w * h)
  let bestPixels: number[] = []
  const stack: number[] = []
  for (let start = 0; start < w * h; start++) {
    if (seen[start] || gray[start] <= t) continue
    const pixels: number[] = []
    stack.push(start); seen[start] = 1
    while (stack.length) {
      const p = stack.pop()!
      pixels.push(p)
      const x = p % w, y = (p / w) | 0
      if (x + 1 < w && !seen[p + 1] && gray[p + 1] > t) { seen[p + 1] = 1; stack.push(p + 1) }
      if (x > 0 && !seen[p - 1] && gray[p - 1] > t) { seen[p - 1] = 1; stack.push(p - 1) }
      if (y + 1 < h && !seen[p + w] && gray[p + w] > t) { seen[p + w] = 1; stack.push(p + w) }
      if (y > 0 && !seen[p - w] && gray[p - w] > t) { seen[p - w] = 1; stack.push(p - w) }
    }
    if (pixels.length > bestPixels.length) bestPixels = pixels
  }
  const area = bestPixels.length / (w * h)
  if (area < 0.08 || area > 0.97) {
    const mx = srcW * 0.05, my = srcH * 0.05
    return [{ x: mx, y: my }, { x: srcW - mx, y: my }, { x: srcW - mx, y: srcH - my }, { x: mx, y: srcH - my }]
  }
  let tl = 0, tr = 0, br = 0, bl = 0
  let sMin = Infinity, sMax = -Infinity, dMin = Infinity, dMax = -Infinity
  for (const p of bestPixels) {
    const x = p % w, y = (p / w) | 0
    const s = x + y, df = x - y
    if (s < sMin) { sMin = s; tl = p }
    if (s > sMax) { sMax = s; br = p }
    if (df > dMax) { dMax = df; tr = p }
    if (df < dMin) { dMin = df; bl = p }
  }
  const pt = (p: number): Point => ({ x: (p % w) * inv, y: ((p / w) | 0) * inv })
  return [pt(tl), pt(tr), pt(br), pt(bl)]
}

function solve(a: number[][], b: number[]): number[] {
  const n = b.length
  for (let i = 0; i < n; i++) {
    let max = i
    for (let r = i + 1; r < n; r++) if (Math.abs(a[r][i]) > Math.abs(a[max][i])) max = r
    ;[a[i], a[max]] = [a[max], a[i]]
    ;[b[i], b[max]] = [b[max], b[i]]
    for (let r = i + 1; r < n; r++) {
      const f = a[r][i] / a[i][i]
      for (let c = i; c < n; c++) a[r][c] -= f * a[i][c]
      b[r] -= f * b[i]
    }
  }
  const x = new Array(n).fill(0)
  for (let i = n - 1; i >= 0; i--) {
    let s = b[i]
    for (let c = i + 1; c < n; c++) s -= a[i][c] * x[c]
    x[i] = s / a[i][i]
  }
  return x
}

/** Homography that maps destination points onto source points (for inverse mapping). */
function homography(dst: Point[], src: Point[]): number[] {
  const a: number[][] = [], b: number[] = []
  for (let i = 0; i < 4; i++) {
    const { x, y } = dst[i], { x: u, y: v } = src[i]
    a.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u)
    a.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v)
  }
  return [...solve(a, b), 1]
}

const dist = (p: Point, q: Point) => Math.hypot(p.x - q.x, p.y - q.y)

/** Size of the straightened page: the longer of the opposite edges, long side at most maxSide pixels. */
export function warpSize(quad: Quad, maxSide = 2400): { width: number; height: number } {
  const W = Math.max(dist(quad[0], quad[1]), dist(quad[3], quad[2]))
  const H = Math.max(dist(quad[0], quad[3]), dist(quad[1], quad[2]))
  const s = Math.min(1, maxSide / Math.max(W, H))
  return { width: Math.max(1, Math.round(W * s)), height: Math.max(1, Math.round(H * s)) }
}

/** Straighten the quad into a rectangle (bilinear sampling). */
export function warp(src: Px, quad: Quad, maxSide = 2400): Px {
  const { width: W, height: H } = warpSize(quad, maxSide)
  const m = homography([{ x: 0, y: 0 }, { x: W, y: 0 }, { x: W, y: H }, { x: 0, y: H }], quad)
  const sd = src.data, sw = src.width, sh = src.height
  const out = px(W, H)
  const od = out.data
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const z = m[6] * x + m[7] * y + 1
      const u = (m[0] * x + m[1] * y + m[2]) / z
      const v = (m[3] * x + m[4] * y + m[5]) / z
      const x0 = Math.max(0, Math.min(sw - 2, u | 0)), y0 = Math.max(0, Math.min(sh - 2, v | 0))
      const fx = Math.min(1, Math.max(0, u - x0)), fy = Math.min(1, Math.max(0, v - y0))
      const i00 = (y0 * sw + x0) * 4, i10 = i00 + 4, i01 = i00 + sw * 4, i11 = i01 + 4
      const o = (y * W + x) * 4
      for (let ch = 0; ch < 3; ch++) {
        const top = sd[i00 + ch] * (1 - fx) + sd[i10 + ch] * fx
        const bot = sd[i01 + ch] * (1 - fx) + sd[i11 + ch] * fx
        od[o + ch] = top * (1 - fy) + bot * fy
      }
      od[o + 3] = 255
    }
  }
  return out
}

/** Quarter turns clockwise. */
export function rotate(src: Px, quarterTurns: number): Px {
  const q = ((quarterTurns % 4) + 4) % 4
  if (!q) return src
  const { width: w, height: h } = src
  const W = q % 2 ? h : w, H = q % 2 ? w : h
  const out = px(W, H)
  const s = new Uint32Array(src.data.buffer, src.data.byteOffset, w * h), d = new Uint32Array(out.data.buffer)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [X, Y] = q === 1 ? [h - 1 - y, x] : q === 2 ? [w - 1 - x, h - 1 - y] : [y, w - 1 - x]
      d[Y * W + X] = s[y * w + x]
    }
  }
  return out
}

/** Colour: auto levels per channel. Grey: levels on luminance. Black and white: adaptive threshold (evens out
 *  shadows). Changes the pixels in place. */
export function enhance(img: Px, filter: Filter): Px {
  const { width: w, height: h, data: d } = img
  const n = w * h
  if (filter === 'color') {
    for (let ch = 0; ch < 3; ch++) {
      const hist = new Array(256).fill(0)
      for (let i = 0; i < n; i++) hist[d[i * 4 + ch]]++
      let lo = 0, hi = 255, acc = 0
      while (lo < 255 && (acc += hist[lo]) < n * 0.01) lo++
      acc = 0
      while (hi > 0 && (acc += hist[hi]) < n * 0.01) hi--
      const span = Math.max(1, hi - lo)
      for (let i = 0; i < n; i++) d[i * 4 + ch] = ((d[i * 4 + ch] - lo) * 255) / span
    }
  } else {
    const gray = new Float32Array(n)
    for (let i = 0; i < n; i++) gray[i] = d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114
    if (filter === 'gray') {
      const sorted = Float32Array.from(gray).sort()
      const lo = sorted[(n * 0.01) | 0], hi = sorted[(n * 0.99) | 0]
      const span = Math.max(1, hi - lo)
      for (let i = 0; i < n; i++) { const v = ((gray[i] - lo) * 255) / span; d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = v }
    } else {
      const integral = new Float64Array((w + 1) * (h + 1))
      for (let y = 0; y < h; y++) {
        let row = 0
        for (let x = 0; x < w; x++) {
          row += gray[y * w + x]
          integral[(y + 1) * (w + 1) + x + 1] = integral[y * (w + 1) + x + 1] + row
        }
      }
      const r = Math.max(8, Math.round(Math.max(w, h) / 32))
      for (let y = 0; y < h; y++) {
        const y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1)
        for (let x = 0; x < w; x++) {
          const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1)
          const sum = integral[y1 * (w + 1) + x1] - integral[y0 * (w + 1) + x1] - integral[y1 * (w + 1) + x0] + integral[y0 * (w + 1) + x0]
          const mean = sum / ((x1 - x0) * (y1 - y0))
          const v = gray[y * w + x] < mean - 12 ? 0 : 255
          d[(y * w + x) * 4] = d[(y * w + x) * 4 + 1] = d[(y * w + x) * 4 + 2] = v
        }
      }
    }
  }
  return img
}

/** One page: straighten, turn, filter. */
export const renderPx = (src: Px, quad: Quad, turns: number, filter: Filter): Px => enhance(rotate(warp(src, quad), turns), filter)
