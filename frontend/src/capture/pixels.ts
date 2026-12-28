// The pixel work of the scan, without DOM or canvas: finding the sheet on a small picture, perspective correction
// (homography, bilinear sampling) that also pulls folded and curled sheets flat, shadows taken out, quarter turns, the
// filters and sharpening. Runs in the Web Worker (image.worker.ts) and, where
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

const FULL = (w: number, h: number): Quad => [{ x: 0, y: 0 }, { x: w, y: 0 }, { x: w, y: h }, { x: 0, y: h }]

/** The largest connected region of `on`, holes included (its outline is what counts). */
function largest(on: Uint8Array, w: number, h: number): { mask: Uint8Array; size: number } {
  const mark = new Int32Array(w * h)
  const stack: number[] = []
  let best = 0, size = 0, id = 0
  for (let start = 0; start < w * h; start++) {
    if (mark[start] || !on[start]) continue
    id++
    let n = 0
    stack.push(start); mark[start] = id
    while (stack.length) {
      const p = stack.pop()!, x = p % w
      n++
      if (x + 1 < w && !mark[p + 1] && on[p + 1]) { mark[p + 1] = id; stack.push(p + 1) }
      if (x > 0 && !mark[p - 1] && on[p - 1]) { mark[p - 1] = id; stack.push(p - 1) }
      if (p + w < w * h && !mark[p + w] && on[p + w]) { mark[p + w] = id; stack.push(p + w) }
      if (p >= w && !mark[p - w] && on[p - w]) { mark[p - w] = id; stack.push(p - w) }
    }
    if (n > size) { size = n; best = id }
  }
  const mask = new Uint8Array(w * h)
  for (let i = 0; i < w * h; i++) mask[i] = best && mark[i] === best ? 1 : 0
  return { mask, size }
}

const cross = (o: Point, a: Point, b: Point) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)

/** The corners of a region: the four outline points that span the largest area (whichever way the sheet is turned),
 *  clockwise, beginning top left. */
function corners(mask: Uint8Array, w: number, h: number): { quad: Quad; area: number } | null {
  const pts: Point[] = []
  for (let y = 0; y < h; y++) {
    let a = -1, b = -1
    for (let x = 0; x < w; x++) if (mask[y * w + x]) { if (a < 0) a = x; b = x }
    if (a >= 0) { pts.push({ x: a, y }); if (b > a) pts.push({ x: b, y }) }
  }
  pts.sort((p, q) => p.x - q.x || p.y - q.y)
  const half = (list: Point[]) => { const out: Point[] = []; for (const p of list) { while (out.length > 1 && cross(out[out.length - 2], out[out.length - 1], p) <= 0) out.pop(); out.push(p) } out.pop(); return out }
  let hull = [...half(pts), ...half([...pts].reverse())]
  // a few dozen outline points are enough: drop the one that changes the outline least
  while (hull.length > 36) {
    let k = 0, least = Infinity
    for (let i = 0; i < hull.length; i++) { const c = Math.abs(cross(hull[(i + hull.length - 1) % hull.length], hull[i], hull[(i + 1) % hull.length])); if (c < least) { least = c; k = i } }
    hull = hull.filter((_, i) => i !== k)
  }
  const n = hull.length
  if (n < 4) return null
  let area = 0, best: number[] = []
  for (let i = 0; i < n; i++) for (let k = i + 2; k < n; k++) {
    let one = 0, j1 = -1, two = 0, j2 = -1
    for (let j = i + 1; j < k; j++) { const c = Math.abs(cross(hull[i], hull[j], hull[k])); if (c > one) { one = c; j1 = j } }
    for (let j = k + 1; j < n + i; j++) { const c = Math.abs(cross(hull[i], hull[j % n], hull[k])); if (c > two) { two = c; j2 = j % n } }
    if (j1 >= 0 && j2 >= 0 && one + two > area) { area = one + two; best = [i, j1, k, j2] }
  }
  if (!best.length) return null
  let q = best.map(i => hull[i])
  if (cross(q[0], q[1], q[2]) < 0) q = q.reverse()
  const first = q.reduce((a, p, i) => (p.x + p.y < q[a].x + q[a].y ? i : a), 0)
  return { quad: [0, 1, 2, 3].map(i => q[(first + i) % 4]) as Quad, area: area / 2 }
}

type Plane = Float32Array<ArrayBuffer>
const SHARP = 0.52
/** The frame, and whether it is certain; if not, the scan asks the person to look at the corners. */
export type Found = { quad: Quad; sure: boolean }

/** How well the four sides of a frame lie on an edge of the picture (one step in brightness or colour all along, the
 *  same way round): 0 … 1, the weakest side counts most. A shadow's edge is soft and scores little, print beside it
 *  averages out; sides on the picture's border say little. */
function edgeScore(planes: Plane[], w: number, h: number, q: Quad, reach = 4): number {
  const sides: number[] = []
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4], L = dist(a, b) || 1
    const nx = (b.y - a.y) / L, ny = -(b.x - a.x) / L  // outwards (clockwise frame)
    let n = 0
    const hits = new Float32Array(planes.length * 2)
    for (let t = 0.05; t <= 0.96; t += 0.045) {
      const x = a.x + (b.x - a.x) * t, y = a.y + (b.y - a.y) * t
      if (x < 5 || y < 5 || x > w - 6 || y > h - 6) continue
      n++
      planes.forEach((p, c) => {
        const at = (o: number) => p[Math.max(0, Math.min(h - 1, Math.round(y + ny * o))) * w + Math.max(0, Math.min(w - 1, Math.round(x + nx * o)))]
        let out = 1, into = 1
        const off = [0, 0]
        for (let o = -reach; o <= reach; o++) {
          let r = (at(o - 2) + at(o - 4) + at(o - 6) + 24) / (at(o + 2) + at(o + 4) + at(o + 6) + 24)
          // sharp? Most of a sheet's edge happens within four pixels, a shadow's edge takes many more
          const wide = Math.abs(Math.log((at(o - 7) + 8) / (at(o + 7) + 8))), close = Math.abs(Math.log((at(o - 2) + 8) / (at(o + 2) + 8)))
          if (wide > 0.05 && close < wide * SHARP) r = 1 + (r - 1) * 0.35
          const near = 1 - 0.03 * Math.abs(o)  // the closer to the frame, the better
          if ((r - 1) * near + 1 > out) { out = (r - 1) * near + 1; off[0] = Math.abs(o) }
          if ((1 / r - 1) * near + 1 > into) { into = (1 / r - 1) * near + 1; off[1] = Math.abs(o) }
        }
        hits[c * 2] += Math.min(1 - 0.02 * off[0], Math.max(0, (out - 1.03) / 0.09))
        hits[c * 2 + 1] += Math.min(1 - 0.02 * off[1], Math.max(0, (into - 1.05) / 0.12))
      })
    }
    sides.push(n > 6 ? Math.max(...hits) / n : 0.3)
  }
  return Math.min(...sides) * 0.6 + sides.reduce((a, b) => a + b, 0) * 0.1
}

/** For each corner: is it one – something else right outside it than right inside? 0 … 1. A frame of straight lines
 *  around a bent sheet has table on both sides there. A corner on the picture's border is left open (0.5). */
function cornerScores(planes: Plane[], w: number, h: number, q: Quad): number[] {
  return q.map((c, i) => {
    const a = q[(i + 3) % 4], b = q[(i + 1) % 4], la = dist(a, c) || 1, lb = dist(b, c) || 1
    const ux = (a.x - c.x) / la + (b.x - c.x) / lb, uy = (a.y - c.y) / la + (b.y - c.y) / lb, l = Math.hypot(ux, uy) || 1
    if (c.x < 7 || c.y < 7 || c.x > w - 8 || c.y > h - 8) return 0.5
    let best = 0
    for (const p of planes) {
      const at = (o: number) => { const x = Math.max(0, Math.min(w - 1, Math.round(c.x + (ux / l) * o))), y = Math.max(0, Math.min(h - 1, Math.round(c.y + (uy / l) * o))); return p[y * w + x] + 8 }
      const r = (at(7) + at(9) + at(11)) / (at(-4) + at(-6) + at(-8))
      best = Math.max(best, (r - 1.03) / 0.09, (1 / r - 1.05) / 0.12)
    }
    return Math.max(0, Math.min(1, best))
  })
}

/** The straight sides of a bent sheet meet beyond its corners. Where a region found by brightness has its corner a little
 *  further in, and all between the two looks like the table (same colour, perhaps in the sheet's shadow), that one is
 *  taken. A letterhead or a picture at the sheet's edge does not look like the table: nothing of the sheet is lost. */
function snapCorners(planes: Plane[], w: number, h: number, quad: Quad, regions: Quad[]): Quad {
  const out = [...quad] as Quad, diag = Math.hypot(w, h)
  const cx = quad.reduce((a, p) => a + p.x, 0) / 4, cy = quad.reduce((a, p) => a + p.y, 0) / 4
  const patch = (x: number, y: number) => planes.map(p => { let s = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) s += p[Math.max(0, Math.min(h - 1, Math.round(y) + j)) * w + Math.max(0, Math.min(w - 1, Math.round(x) + i))]; return s / 9 + 8 })
  for (let i = 0; i < 4; i++) {
    const c = quad[i], l = Math.hypot(c.x - cx, c.y - cy) || 1, table = patch(c.x + ((c.x - cx) / l) * 14, c.y + ((c.y - cy) / l) * 14)
    let far = diag * 0.012
    for (const r of regions) for (const n of r) {
      const d = dist(n, c)
      if (d < far || d > diag * 0.1 || Math.hypot(n.x - cx, n.y - cy) > l) continue
      if (cornerScores(planes, w, h, out.map((p, k) => (k === i ? n : p)) as Quad)[i] < 0.6) continue
      const asTable = (x: number, y: number) => {
        const q = patch(x, y).map((v, k) => v / table[k]), lo = Math.min(...q), hi = Math.max(...q)
        return lo > 0.42 && hi < 1.3 && hi / lo < 1.22
      }
      const asPaper = (x: number, y: number) => patch(x, y).every((v, k) => v > table[k] * 1.08)  // a bent side bulges out
      // the way there, right outside the new corner and beside the first part of its two new sides
      const beside: number[][] = []
      for (const [o, turn] of [[quad[(i + 3) % 4], 1], [quad[(i + 1) % 4], -1]] as const) {
        const m = dist(o, n) || 1, ux = (o.x - n.x) / m, uy = (o.y - n.y) / m
        beside.push([n.x - ux * 7, n.y - uy * 7])
        for (const t of [0.08, 0.16, 0.24]) beside.push([n.x + ux * m * t - uy * 8 * turn, n.y + uy * m * t + ux * 8 * turn])  // along the new side, outside it
      }
      const like = [...[0.15, 0.4, 0.65].map(t => [c.x + (n.x - c.x) * t, c.y + (n.y - c.y) * t])].every(([x, y]) => asTable(x, y)) && beside.every(([x, y]) => asTable(x, y) || asPaper(x, y))
      if (like) { out[i] = n; far = d }
    }
  }
  return out
}

/** Does something of the sheet seem to lie outside a side of the frame – a strip that is neither like the table further
 *  out nor in its shadow (a dark letterhead)? Then the person is asked. */
function leftOut(planes: Plane[], w: number, h: number, q: Quad): boolean {
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4], L = dist(a, b) || 1, nx = (b.y - a.y) / L, ny = -(b.x - a.x) / L
    let odd = 0, n = 0
    for (let t = 0.08; t <= 0.93; t += 0.05) {
      const at = (o: number) => { const x = Math.round(a.x + (b.x - a.x) * t + nx * o), y = Math.round(a.y + (b.y - a.y) * t + ny * o); return x < 2 || y < 2 || x > w - 3 || y > h - 3 ? null : planes.map(p => p[y * w + x] + 8) }
      const table = at(34) ?? at(26)
      if (!table) continue
      n++
      if ([6, 8, 10].filter(o => { const v = at(o)?.map((c, k) => c / table[k]); if (!v) return false; const lo = Math.min(...v), hi = Math.max(...v); return hi / lo > 1.3 || lo < 0.36 || hi > 1.35 }).length > 1) odd++
    }
    if (n > 8 && odd > n * 0.6) return true
  }
  return false
}

type Line = { a: number; r: number; votes: number }  // the normal's angle and the distance from the middle

/** The strongest straight edges (Hough transform; every pixel votes only for its own direction). */
function lines(planes: Plane[], w: number, h: number): Line[] {
  const R = Math.ceil(Math.hypot(w, h) / 2), A = 180, votes = new Float32Array(A * (2 * R + 1))
  const cos = Array.from({ length: A }, (_, i) => Math.cos((i * Math.PI) / A)), sin = Array.from({ length: A }, (_, i) => Math.sin((i * Math.PI) / A))
  for (let y = 3; y < h - 3; y++) for (let x = 3; x < w - 3; x++) {
    const i = y * w + x
    let gx = 0, gy = 0, g = 0
    for (const p of planes) {
      const s = p[i] + 16, dx = (p[i + 2] - p[i - 2]) / s, dy = (p[i + 2 * w] - p[i - 2 * w]) / s, m = dx * dx + dy * dy
      if (m > g) { g = m; gx = dx; gy = dy }
    }
    if (g < 0.0012) continue
    const mid = Math.round((Math.atan2(gy, gx) * A) / Math.PI), v = Math.min(0.16, Math.sqrt(g))
    for (let k = mid - 2; k <= mid + 2; k++) { const a = ((k % A) + A) % A; votes[a * (2 * R + 1) + Math.round((x - w / 2) * cos[a] + (y - h / 2) * sin[a]) + R] += v }
  }
  const out: Line[] = []
  while (out.length < 18) {
    let best = 0, at = -1
    for (let i = 0; i < votes.length; i++) if (votes[i] > best) { best = votes[i]; at = i }
    if (at < 0 || best < 2 || best < (out[0]?.votes ?? 0) * 0.06) break
    const a = Math.floor(at / (2 * R + 1)), r = (at % (2 * R + 1)) - R
    out.push({ a: (a * Math.PI) / A, r, votes: best })
    for (let k = -7; k <= 7; k++) for (let o = -7; o <= 7; o++) {
      const b = a + k, flip = b < 0 || b >= A, rr = (flip ? -r : r) + o + R
      if (rr >= 0 && rr <= 2 * R) votes[(((b % A) + A) % A) * (2 * R + 1) + rr] = 0
    }
  }
  return out
}

/** Frames made of four of these lines: two pairs that run roughly side by side, crossing at a steep angle. */
function frames(list: Line[], w: number, h: number): { quad: Quad; area: number }[] {
  const meet = (p: Line, q: Line): Point => {
    const D = Math.sin(q.a - p.a)
    return { x: w / 2 + (p.r * Math.sin(q.a) - q.r * Math.sin(p.a)) / D, y: h / 2 + (q.r * Math.cos(p.a) - p.r * Math.cos(q.a)) / D }
  }
  const apart = (p: Line, q: Line) => { const x = Math.abs(p.a - q.a) % Math.PI; return Math.min(x, Math.PI - x) }
  const pairs: [Line, Line][] = []
  for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) if (apart(list[i], list[j]) < 0.6) pairs.push([list[i], list[j]])
  const out: { quad: Quad; area: number }[] = []
  const inside = (p: Point) => p.x > -w * 0.03 && p.y > -h * 0.03 && p.x < w * 1.03 && p.y < h * 1.03
  for (let i = 0; i < pairs.length; i++) for (let j = i + 1; j < pairs.length; j++) {
    const [a, b] = pairs[i], [c, d] = pairs[j]
    if (apart(a, c) < 0.87 || apart(b, d) < 0.87 || apart(a, d) < 0.87 || apart(b, c) < 0.87) continue
    let q = [meet(a, c), meet(c, b), meet(b, d), meet(d, a)]
    if (!q.every(inside)) continue
    const turns = q.map((_, k) => Math.sign(cross(q[k], q[(k + 1) % 4], q[(k + 2) % 4])))
    if (turns.some(t => t !== turns[0])) continue
    if (turns[0] < 0) q = q.reverse()
    const area = (Math.abs(cross(q[0], q[1], q[2])) + Math.abs(cross(q[0], q[2], q[3]))) / 2
    if (area < w * h * 0.1) continue
    const first = q.reduce((m, p, k) => (p.x + p.y < q[m].x + q[m].y ? k : m), 0)
    out.push({ quad: [0, 1, 2, 3].map(k => q[(first + k) % 4]) as Quad, area })
  }
  return out.sort((x, y) => y.area - x.area).slice(0, 700)
}

/** The sheet in a small, blurred copy of the picture: its four corners in the coordinates of the full picture
 *  (srcW × srcH). Several guesses – brighter than the table at different levels, and everything the smooth table around
 *  it does not reach (a hard shadow over the sheet or a dark letterhead splits it by brightness, but not by that), and
 *  frames of straight lines (paper on a table as bright) – and the one whose sides lie on real edges wins, the larger one when in doubt. No sheet found: the whole picture, so that
 *  nothing is cut off. */
export function findSheet(small: Px, srcW: number, srcH: number): Found {
  const { width: w, height: h, data: d } = small
  const n = w * h, inv = srcW / w
  const planes = [0, 1, 2].map(() => new Float32Array(n)), gray = new Float32Array(n), g8 = new Uint8Array(n)
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < 3; c++) planes[c][i] = d[i * 4 + c]
    g8[i] = gray[i] = d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114
  }
  const masks: Uint8Array[] = []
  const above = (t: number) => { const on = new Uint8Array(n); for (let i = 0; i < n; i++) on[i] = gray[i] > t ? 1 : 0; masks.push(on) }
  const t = otsu(g8), rest = g8.filter(v => v > t)
  for (const f of [1, 0.8, 0.62, 1.15]) above(t * f)
  if (rest.length) above(otsu(rest))  // print, table and paper: three levels, the paper is the brightest
  for (const step of [1.02, 1.035, 1.06]) {  // the table: from the picture's border over everything without a step
    const table = new Uint8Array(n), stack: number[] = []
    const push = (p: number) => { if (!table[p]) { table[p] = 1; stack.push(p) } }
    const flat = (p: number, q: number) => planes.every(c => { const a = c[p] + 8, b = c[q] + 8; return a < b * step && b < a * step })
    for (let x = 0; x < w; x++) { push(x); push(n - 1 - x) }
    for (let y = 0; y < h; y++) { push(y * w); push(y * w + w - 1) }
    while (stack.length) {
      const p = stack.pop()!, x = p % w
      if (x + 1 < w && flat(p, p + 1)) push(p + 1)
      if (x > 0 && flat(p, p - 1)) push(p - 1)
      if (p + w < n && flat(p, p + w)) push(p + w)
      if (p >= w && flat(p, p - w)) push(p - w)
    }
    masks.push(table.map(v => 1 - v))
  }
  const guesses: { quad: Quad; area: number; bent: boolean }[] = []
  for (const on of masks) {
    const { mask, size } = largest(on, w, h)
    if (size < n * 0.06) continue
    const c = corners(mask, w, h)
    if (c && c.area > n * 0.08 && c.area < n * 0.985) guesses.push({ ...c, bent: true })
  }
  // straight lines know nothing of a bent side's true corners: only when they fit better
  for (const f of frames(lines(planes, w, h), w, h)) guesses.push({ ...f, bent: false })
  let best: { quad: Quad; edge: number; corner: number } | null = null, top = 0.9
  const seen: { edge: number; area: number }[] = []
  for (const { quad, area, bent } of guesses) {  // a region's own outline may bend between its corners (folds)
    const share = area / n, edge = edgeScore(planes, w, h, quad, bent ? 14 : 4), all = cornerScores(planes, w, h, quad), corner = Math.min(...all)
    seen.push({ edge, area })
    const score = edge * Math.min(1, 0.6 + 1.3 * share) + share * 0.6 + corner * 0.1 + all.reduce((a, b) => a + b, 0) * 0.025 - (bent ? 0 : 0.02)
    if (score > top) { top = score; best = { quad, edge, corner } }
  }
  if (!best) return { quad: FULL(srcW, srcH), sure: false }
  const met = snapCorners(planes, w, h, best.quad, guesses.filter(g => g.bent).map(g => g.quad))
  best = { ...best, quad: met, corner: Math.min(...cornerScores(planes, w, h, met)) }
  const size = Math.abs(cross(best.quad[0], best.quad[1], best.quad[2])) / 2 + Math.abs(cross(best.quad[0], best.quad[2], best.quad[3])) / 2
  const larger = seen.some(g => g.area > size * 1.18 && g.edge > 0.6)  // another frame that takes in much more is nearly as good
  const quad = best.quad.map(p => ({ x: Math.max(0, Math.min(srcW, (p.x + 0.5) * inv)), y: Math.max(0, Math.min(srcH, (p.y + 0.5) * inv)) })) as Quad
  return { quad, sure: !larger && best.edge > 0.72 && best.corner > 0.6 && !leftOut(planes, w, h, best.quad) }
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

/** Width : height of the sheet itself. A tilted phone shortens one side; how much follows from the frame's vanishing
 *  points and the lens (Zhang & He, "Whiteboard scanning"), assuming the picture was not cropped. Close to A4 or Letter
 *  it is exactly that. */
export function sheetRatio(quad: Quad, srcW: number, srcH: number): number {
  const W = (dist(quad[0], quad[1]) + dist(quad[3], quad[2])) / 2, H = (dist(quad[0], quad[3]) + dist(quad[1], quad[2])) / 2
  const plain = W / Math.max(1, H)
  const long = Math.max(srcW, srcH)
  const m = quad.map(p => [(p.x - srcW / 2) / long, (p.y - srcH / 2) / long, 1])
  const x3 = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
  const dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
  const [m1, m2, m4, m3] = m  // top left, top right, bottom right, bottom left
  const k2 = dot(x3(m1, m4), m3) / dot(x3(m2, m4), m3), k3 = dot(x3(m1, m4), m2) / dot(x3(m3, m4), m2)
  const n2 = m2.map((v, i) => k2 * v - m1[i]), n3 = m3.map((v, i) => k3 * v - m1[i])
  if (![k2, k3].every(Number.isFinite)) return plain
  let f2 = -(n2[0] * n3[0] + n2[1] * n3[1]) / (n2[2] * n3[2])
  if (!(Math.abs(n2[2] * n3[2]) > 0.004 && f2 > 0.3 && f2 < 1.7)) f2 = 0.52  // hardly tilted: a phone's usual lens
  const len = (v: number[]) => (v[0] * v[0] + v[1] * v[1]) / f2 + v[2] * v[2]
  const r = Math.sqrt(len(n2) / len(n3))
  if (!Number.isFinite(r) || r < plain / 2.2 || r > plain * 2.2) return plain
  for (const known of [210 / 297, 297 / 210, 8.5 / 11, 11 / 8.5]) if (Math.abs(r / known - 1) < 0.045) return known
  return r
}

/** Size of the straightened page: the longer of the opposite edges, long side at most maxSide pixels; with `ratio`
 *  (sheetRatio) the shortened side gets its length back. */
export function warpSize(quad: Quad, maxSide = 2400, ratio?: number): { width: number; height: number } {
  let W = Math.max(dist(quad[0], quad[1]), dist(quad[3], quad[2]))
  let H = Math.max(dist(quad[0], quad[3]), dist(quad[1], quad[2]))
  if (ratio) { if (W / H > ratio) H = W / ratio; else W = H * ratio }
  const s = Math.min(1, maxSide / Math.max(W, H))
  return { width: Math.max(1, Math.round(W * s)), height: Math.max(1, Math.round(H * s)) }
}

/** How far the sheet's four sides leave the straight frame, as shares of the page (top and bottom: down, left and
 *  right: to the right) at BENDS + 1 even places. Folds and curls show there. */
export type Bend = { top: number[]; right: number[]; bottom: number[]; left: number[] }
const BENDS = 48

/** Follow the sheet's edge along each side of the frame. Null when it is straight, or when the edge is not clearly
 *  seen (a frame set by hand inside the sheet, a table as bright as the paper). */
export function findBend(src: Px, quad: Quad): Bend | null {
  const m = homography([{ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 1, y: 1 }, { x: 0, y: 1 }], quad)
  const { width: sw, height: sh, data: d } = src
  const look = (u: number, v: number, sum: number[]): boolean => {  // adds the colour there (3 × 3 pixels)
    const z = m[6] * u + m[7] * v + 1, x = Math.round((m[0] * u + m[1] * v + m[2]) / z), y = Math.round((m[3] * u + m[4] * v + m[5]) / z)
    if (x < 1 || y < 1 || x >= sw - 1 || y >= sh - 1) return false
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const o = ((y + j) * sw + x + i) * 4; sum[0] += d[o]; sum[1] += d[o + 1]; sum[2] += d[o + 2] }
    return true
  }
  const REACH = 0.1, N = 160, AVG = 5, MID = N / 2
  const side = (at: (t: number, inwards: number) => [number, number]): number[] | null => {
    // how much each place looks like the step from the table to the sheet: 0 … 1 (print is no better than that). Mostly the
    // sheet is brighter; a dark letterhead at its edge shows as a step the other way or in one colour
    const fit: Float32Array[] = []
    for (let i = 0; i <= BENDS; i++) {
      const line: (number[] | null)[] = [], f = new Float32Array(N + 1)
      for (let k = 0; k <= N; k++) {
        const s = [0, 0, 0]
        let c = 0
        for (let a = 0; a < AVG; a++) {
          const t = Math.max(0.004, Math.min(0.996, i / BENDS + ((a - (AVG - 1) / 2) / AVG) / BENDS * 0.6))
          if (look(...at(t, (k / MID - 1) * REACH), s)) c += 9
        }
        line.push(c ? s.map(v => v / c) : null)
      }
      for (let k = 4; k <= N - 4; k++) {
        const a = [16, 16, 16], b = [16, 16, 16]
        let whole = true
        for (let j = 1; j <= 4; j++) { const p = line[k - j], q = line[k + j - 1]; if (!p || !q) { whole = false; break } for (let c = 0; c < 3; c++) { a[c] += p[c]; b[c] += q[c] } }
        if (!whole) continue
        const step = a.map((v, c) => Math.log(b[c] / v))
        f[k] = Math.max(0, Math.min(1, Math.max((Math.max(...step) - 0.02) / 0.08, (Math.max(...step.map(v => -v)) - 0.12) / 0.2)))
      }
      fit.push(f)
    }
    // the one unbroken line with the best fit (dynamic programming): it may bend, not jump, and it starts and ends at the corners
    const cost = fit.map(() => new Float32Array(N + 1)), from = fit.map(() => new Int16Array(N + 1))
    for (let i = 0; i <= BENDS; i++) for (let k = 0; k <= N; k++) {
      const pull = Math.abs(k - MID) * (i === 0 || i === BENDS ? 0.12 : 0.0025)
      let best = i ? Infinity : 0, at = k
      if (i) for (let q = Math.max(0, k - 6); q <= Math.min(N, k + 6); q++) { const c = cost[i - 1][q] + Math.abs(q - k) * 0.05; if (c < best) { best = c; at = q } }
      cost[i][k] = best + 1 - fit[i][k] + pull; from[i][k] = at
    }
    const path = new Array<number>(BENDS + 1)
    path[BENDS] = cost[BENDS].indexOf(Math.min(...cost[BENDS]))
    for (let i = BENDS; i > 0; i--) path[i - 1] = from[i][path[i]]
    const good = (line: number[]) => line.reduce((a, k, i) => a + Math.max(...fit[i].subarray(Math.max(0, k - 2), k + 3)), 0) / (BENDS + 1)
    const straight = good(path.map(() => MID)), bent = good(path)
    if (bent < 0.6) return straight > 0.5 ? path.map(() => 0) : null
    if (bent < straight + 0.08) return path.map(() => 0)
    const v = path.map(k => (k / MID - 1) * REACH)
    return v.map((x, i) => (i && i < BENDS ? (v[i - 1] + 2 * x + v[i + 1]) / 4 : x))
  }
  const top = side((t, i) => [t, i]), bottom = side((t, i) => [t, 1 - i]), left = side((t, i) => [i, t]), right = side((t, i) => [1 - i, t])
  if (!top || !bottom || !left || !right) return null
  const bend = { top, right: right.map(v => -v), bottom: bottom.map(v => -v), left }
  return Math.max(...Object.values(bend).map(x => Math.max(...x) - Math.min(...x))) < 0.004 ? null : bend
}

/** Straighten the quad into a rectangle (bilinear sampling); with `bend` the page is also pulled flat between its
 *  bent sides. */
export function warp(src: Px, quad: Quad, maxSide = 2400, bend: Bend | null = null, ratio?: number): Px {
  const { width: W, height: H } = warpSize(quad, maxSide, ratio)
  const m = homography([{ x: 0, y: 0 }, { x: W, y: 0 }, { x: W, y: H }, { x: 0, y: H }], quad)
  const sd = src.data, sw = src.width, sh = src.height
  const out = px(W, H)
  const od = out.data
  // a hair inside the frame, so that no line of the table stays along the sheet (not when the frame is the whole picture)
  const whole = quad.every(p => (p.x < 2 || p.x > sw - 2) && (p.y < 2 || p.y > sh - 2)), trim = whole ? 0 : 0.0035
  const spread = (list: number[], n: number, scale: number) => Float32Array.from({ length: n }, (_, i) => {
    const p = (i / Math.max(1, n - 1)) * BENDS, a = Math.min(BENDS - 1, p | 0)
    return (list[a] + (list[a + 1] - list[a]) * (p - a)) * scale
  })
  const b = bend && { top: spread(bend.top, W, H), bottom: spread(bend.bottom, W, H), left: spread(bend.left, H, W), right: spread(bend.right, H, W) }
  for (let y = 0; y < H; y++) {
    const fv = y / H
    for (let x = 0; x < W; x++) {
      let X = x + (0.5 - x / W) * 2 * trim * W, Y = y + (0.5 - fv) * 2 * trim * H
      if (b) { const fu = x / W; X += b.left[y] * (1 - fu) + b.right[y] * fu; Y += b.top[x] * (1 - fv) + b.bottom[x] * fv }
      const z = m[6] * X + m[7] * Y + 1
      const u = (m[0] * X + m[1] * Y + m[2]) / z
      const v = (m[3] * X + m[4] * Y + m[5]) / z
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

/** Take shadows out, also those of folds: how bright the paper itself is at every place (the brightest part of each
 *  small field, dark print and pictures bridged from around them), then every place as bright as the brightest paper.
 *  Coloured areas are no shadow and keep their colour. In place. */
export function evenLight(img: Px): Px {
  const { width: w, height: h, data: d } = img
  const cell = Math.max(8, Math.round(Math.max(w, h) / 72)), cw = Math.ceil(w / cell), chh = Math.ceil(h / cell)
  if (cw < 4 || chh < 4) return img
  let paper = new Float32Array(cw * chh)
  const tint = new Float32Array(cw * chh)
  const hist = new Uint16Array(256)
  for (let cy = 0; cy < chh; cy++) for (let cx = 0; cx < cw; cx++) {
    hist.fill(0)
    let n = 0, r = 0, g = 0, b = 0
    for (let y = cy * cell; y < Math.min(h, (cy + 1) * cell); y += 2) for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x += 2) {
      const o = (y * w + x) * 4
      hist[(d[o] * 0.299 + d[o + 1] * 0.587 + d[o + 2] * 0.114) | 0]++; n++; r += d[o]; g += d[o + 1]; b += d[o + 2]
    }
    let v = 255
    for (let acc = 0; v > 0 && (acc += hist[v]) < n * 0.15; v--);
    paper[cy * cw + cx] = v
    tint[cy * cw + cx] = (Math.max(r, g, b) - Math.min(r, g, b)) / Math.max(1, Math.max(r, g, b))
  }
  const usual = [...tint].sort((a, b) => a - b)[tint.length >> 1]
  // a coloured field says nothing about the light: what lies around it counts, however large it is
  let unknown = [...paper.keys()].filter(i => tint[i] > usual + 0.16)
  if (unknown.length > paper.length * 0.6) return img  // a coloured sheet or a picture: left as it is
  for (const i of unknown) paper[i] = 0
  while (unknown.length) {
    const next = unknown.map(i => {
      let s = 0, c = 0
      for (let j = -1; j <= 1; j++) for (let k = -1; k <= 1; k++) { const x = i % cw + k, y = ((i / cw) | 0) + j; if (x >= 0 && y >= 0 && x < cw && y < chh && paper[y * cw + x]) { s += paper[y * cw + x]; c++ } }
      return c ? s / c : 0
    })
    if (!next.some(v => v)) break
    unknown.forEach((i, k) => { paper[i] = next[k] })
    unknown = unknown.filter(i => !paper[i])
  }
  const pass = (list: Float32Array<ArrayBuffer>, r: number, f: (a: number, b: number) => number) => {
    const a = new Float32Array(list.length), o = new Float32Array(list.length)
    for (let y = 0; y < chh; y++) for (let x = 0; x < cw; x++) { let v = list[y * cw + x]; for (let k = Math.max(0, x - r); k <= Math.min(cw - 1, x + r); k++) v = f(v, list[y * cw + k]); a[y * cw + x] = v }
    for (let y = 0; y < chh; y++) for (let x = 0; x < cw; x++) { let v = a[y * cw + x]; for (let k = Math.max(0, y - r); k <= Math.min(chh - 1, y + r); k++) v = f(v, a[k * cw + x]); o[y * cw + x] = v }
    return o
  }
  // closing: dark fields up to about a tenth of the page (headings, logos, stamps) take the paper around them
  paper = pass(pass(paper, 4, Math.max), 4, Math.min)
  const sorted = Float32Array.from(paper).sort(), white = sorted[(sorted.length * 0.9) | 0]
  for (let i = 0; i < paper.length; i++) paper[i] = Math.max(paper[i], white * 0.28)  // darker is print, not shadow
  const soft = new Float32Array(paper.length)
  for (let y = 0; y < chh; y++) for (let x = 0; x < cw; x++) {
    let s = 0, c = 0
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= cw || Y >= chh) continue; const k = (i ? 1 : 2) * (j ? 1 : 2); s += paper[Y * cw + X] * k; c += k }
    soft[y * cw + x] = s / c
  }
  const gx = new Int32Array(w), fx = new Float32Array(w)
  for (let x = 0; x < w; x++) { const p = Math.max(0, Math.min(cw - 1, (x + 0.5) / cell - 0.5)); gx[x] = Math.min(cw - 2, p | 0); fx[x] = p - gx[x] }
  for (let y = 0; y < h; y++) {
    const p = Math.max(0, Math.min(chh - 1, (y + 0.5) / cell - 0.5)), y0 = Math.min(chh - 2, p | 0), fy = p - y0, a = y0 * cw, b = a + cw
    for (let x = 0; x < w; x++) {
      const i = gx[x], f = fx[x]
      const l = (soft[a + i] * (1 - f) + soft[a + i + 1] * f) * (1 - fy) + (soft[b + i] * (1 - f) + soft[b + i + 1] * f) * fy
      const k = 246 / l, o = (y * w + x) * 4
      d[o] *= k; d[o + 1] *= k; d[o + 2] *= k  // the clamped array rounds and caps
    }
  }
  return img
}

/** Sharpen print a little (unsharp mask on the brightness); faint differences – paper grain, noise – stay as they are. */
export function sharpen(img: Px, amount = 0.7): Px {
  const { width: w, height: h, data: d } = img
  const lum = new Float32Array(w * h), tmp = new Float32Array(w * h)
  for (let i = 0, o = 0; i < lum.length; i++, o += 4) lum[i] = d[o] * 0.299 + d[o + 1] * 0.587 + d[o + 2] * 0.114
  const at = (k: number, n: number) => (k < 0 ? 0 : k >= n ? n - 1 : k)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const r = y * w
    tmp[r + x] = x > 1 && x < w - 2 ? (lum[r + x - 2] + lum[r + x + 2] + 4 * (lum[r + x - 1] + lum[r + x + 1]) + 6 * lum[r + x]) / 16
      : (lum[r + at(x - 2, w)] + lum[r + at(x + 2, w)] + 4 * (lum[r + at(x - 1, w)] + lum[r + at(x + 1, w)]) + 6 * lum[r + x]) / 16
  }
  for (let y = 0; y < h; y++) {
    const a = at(y - 2, h) * w, b = at(y - 1, h) * w, c = y * w, e = at(y + 1, h) * w, f = at(y + 2, h) * w
    for (let x = 0; x < w; x++) {
      const diff = lum[c + x] - (tmp[a + x] + tmp[f + x] + 4 * (tmp[b + x] + tmp[e + x]) + 6 * tmp[c + x]) / 16
      if (diff < 5 && diff > -5) continue
      const k = diff * amount, o = (c + x) * 4
      d[o] += k; d[o + 1] += k; d[o + 2] += k
    }
  }
  return img
}

/** Colour: auto levels. Grey: levels on luminance. Black and white: adaptive threshold (evens out
 *  shadows). Changes the pixels in place. */
export function enhance(img: Px, filter: Filter): Px {
  const { width: w, height: h, data: d } = img
  const n = w * h
  if (filter === 'color') {
    // the white point per channel (the lamp's tint goes), one black point for all: colours and black print keep their hue
    const levels = [0, 1, 2].map(ch => {
      const hist = new Array(256).fill(0)
      for (let i = 0; i < n; i++) hist[d[i * 4 + ch]]++
      let lo = 0, hi = 255, acc = 0
      while (lo < 255 && (acc += hist[lo]) < n * 0.01) lo++
      acc = 0
      while (hi > 0 && (acc += hist[hi]) < n * 0.01) hi--
      return { lo, hi }
    })
    const lo = Math.min(...levels.map(l => l.lo))
    levels.forEach(({ hi }, ch) => {
      const span = Math.max(1, hi - lo)
      for (let i = 0; i < n; i++) d[i * 4 + ch] = ((d[i * 4 + ch] - lo) * 255) / span
    })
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

/** One page: straighten and pull flat, even out the light, turn, filter, sharpen. */
export function renderPx(src: Px, quad: Quad, turns: number, filter: Filter): Px {
  const page = evenLight(warp(src, quad, 2400, findBend(src, quad), sheetRatio(quad, src.width, src.height)))
  const out = enhance(rotate(page, turns), filter)
  return filter === 'bw' ? out : sharpen(out)
}
