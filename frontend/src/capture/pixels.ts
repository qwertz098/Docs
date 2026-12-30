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
/** The frame, and whether it is certain; if not, the scan asks the person to look at the corners. `cut`: the sheet runs out
 *  of the picture, a corner or an edge is missing. */
export type Found = { quad: Quad; sure: boolean; cut?: boolean }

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
  const out = [...quad] as Quad, diag = Math.hypot(w, h), good = cornerScores(planes, w, h, quad)
  const cx = quad.reduce((a, p) => a + p.x, 0) / 4, cy = quad.reduce((a, p) => a + p.y, 0) / 4
  const patch = (x: number, y: number) => planes.map(p => { let s = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) s += p[Math.max(0, Math.min(h - 1, Math.round(y) + j)) * w + Math.max(0, Math.min(w - 1, Math.round(x) + i))]; return s / 9 + 8 })
  for (let i = 0; i < 4; i++) {
    if (good[i] > 0.85 || over(quad[i], w, h) > 0.03) continue  // is one already, or lies outside the picture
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
  // what the table looks like around the other sides (beside this one another sheet may lie)
  const around = q.map((a, i) => {
    const b = q[(i + 1) % 4], L = dist(a, b) || 1, nx = (b.y - a.y) / L, ny = -(b.x - a.x) / L, list: number[][] = []
    for (let t = 0.1; t < 0.95; t += 0.1) { const x = Math.round(a.x + (b.x - a.x) * t + nx * 20), y = Math.round(a.y + (b.y - a.y) * t + ny * 20); if (x > 1 && y > 1 && x < w - 2 && y < h - 2) list.push(planes.map(p => p[y * w + x] + 8)) }
    return list.length > 4 ? planes.map((_, c) => list.map(v => v[c]).sort((m, n) => m - n)[list.length >> 1]) : null
  })
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4], L = dist(a, b) || 1, nx = (b.y - a.y) / L, ny = -(b.x - a.x) / L
    let odd = 0, n = 0
    for (let t = 0.08; t <= 0.93; t += 0.05) {
      const at = (o: number) => { const x = Math.round(a.x + (b.x - a.x) * t + nx * o), y = Math.round(a.y + (b.y - a.y) * t + ny * o); return x < 2 || y < 2 || x > w - 3 || y > h - 3 ? null : planes.map(p => p[y * w + x] + 8) }
      const table = at(34) ?? at(26), paper = at(-8)
      if (!table) continue
      n++
      if (paper && at(7)?.every((c, k) => c > paper[k] * 0.85 && c < paper[k] * 1.18)) continue  // a fold's side bulges out: findBend follows it
      const unlike = (v: number[], ref: number[], slack: number) => { const m = v.map((c, k) => c / ref[k]), lo = Math.min(...m), hi = Math.max(...m); return hi / lo > 1.3 / slack || lo < 0.36 * slack || hi > 1.35 / slack }
      if ([6, 8, 10].filter(o => { const v = at(o); return v && unlike(v, table, 1) && !around.some((ref, k) => k !== i && ref && !unlike(v, ref, 1.15)) }).length > 1) odd++
    }
    if (n > 8 && odd > n * 0.6) return true
  }
  return false
}

/** Sides of the frame that run inside the sheet: a fold is a strong step in brightness, but the paper has the same
 *  colour on both sides of it, while at the other sides the table has another one. */
function folds(tones: Plane[], w: number, h: number, q: Quad): number {
  const steps: number[] = []
  for (let i = 0; i < 4; i++) {
    const a = q[i], b = q[(i + 1) % 4], L = dist(a, b) || 1, nx = (b.y - a.y) / L, ny = -(b.x - a.x) / L
    const list: number[] = []
    for (let t = 0.06; t <= 0.95; t += 0.04) {
      const at = (o: number) => { const x = Math.round(a.x + (b.x - a.x) * t + nx * o), y = Math.round(a.y + (b.y - a.y) * t + ny * o); return x < 1 || y < 1 || x > w - 2 || y > h - 2 ? null : tones.map(p => p[y * w + x]) }
      const out = [at(9), at(12), at(15)], into = [at(-9), at(-12), at(-15)]
      if ([...out, ...into].some(v => !v)) continue
      list.push(Math.hypot(...tones.map((_, c) => out.reduce((m, v) => m + v![c], 0) / 3 - into.reduce((m, v) => m + v![c], 0) / 3)))
    }
    if (list.length > 7) steps.push(list.sort((x, y) => x - y)[list.length >> 1])
  }
  const usual = [...steps].sort((x, y) => y - x)[1] ?? 0
  return usual < 0.1 ? 0 : steps.filter(v => v < usual * 0.3).length
}

/** An outline whose corner lies on the picture's border: where its two sides would meet outside, from the parts of them that
 *  are in the picture. */
function beyondBorder(mask: Uint8Array, w: number, h: number, quad: Quad): Quad | null {
  const edge = (p: Point) => p.x < 3 || p.y < 3 || p.x > w - 4 || p.y > h - 4
  const ends = quad.map(edge)
  if (!ends.some(v => v) || ends.filter(v => v).length > 2) return null
  const sides: Point[][] = [[], [], [], []]
  for (let y = 4; y < h - 4; y++) for (let x = 4; x < w - 4; x++) {
    const i = y * w + x
    if (!mask[i] || (mask[i - 1] && mask[i + 1] && mask[i - w] && mask[i + w])) continue
    let near = w * 0.07, at = -1
    for (let k = 0; k < 4; k++) {
      const a = quad[k], b = quad[(k + 1) % 4], L = dist(a, b) || 1, t = ((x - a.x) * (b.x - a.x) + (y - a.y) * (b.y - a.y)) / (L * L)
      const d = Math.abs(cross(a, b, { x, y })) / L
      if (t > 0.03 && t < 0.97 && d < near) { near = d; at = k }
    }
    if (at >= 0) sides[at].push({ x, y })
  }
  const line = (pts: Point[]) => {  // the main direction of these points
    if (pts.length < 30) return null
    const x = pts.reduce((a, p) => a + p.x, 0) / pts.length, y = pts.reduce((a, p) => a + p.y, 0) / pts.length
    let xx = 0, yy = 0, xy = 0
    for (const p of pts) { xx += (p.x - x) ** 2; yy += (p.y - y) ** 2; xy += (p.x - x) * (p.y - y) }
    const a = Math.atan2(2 * xy, xx - yy) / 2
    return { x, y, dx: Math.cos(a), dy: Math.sin(a) }
  }
  const out = [...quad] as Quad
  for (let k = 0; k < 4; k++) if (ends[k]) {
    const p = line(sides[(k + 3) % 4]), q = line(sides[k])
    if (!p || !q) return null
    const D = p.dx * q.dy - p.dy * q.dx
    if (Math.abs(D) < 0.7) return null
    const t = ((q.x - p.x) * q.dy - (q.y - p.y) * q.dx) / D, c = { x: p.x + p.dx * t, y: p.y + p.dy * t }
    if (over(c, w, h) > BEYOND || dist(c, quad[k]) > Math.max(w, h) * 0.3) return null
    out[k] = c
  }
  return out.some(p => over(p, w, h) > 0.012) ? out : null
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

/** How far a point lies outside the picture, as a share of its width or height. */
const over = (p: Point, w: number, h: number) => Math.max(0, -p.x / w, p.x / w - 1, -p.y / h, p.y / h - 1)
const BEYOND = 0.18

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
  const inside = (p: Point) => over(p, w, h) < BEYOND  // the sheet may run out of the picture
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
  // by colour alone, whatever the light: folds and shadows do not show there
  const tones = [0, 2].map(c => planes[c].map((v, i) => Math.log((v + 12) / (planes[1][i] + 12))))
  for (const tone of [...tones, tones[0].map((v, i) => v - tones[1][i])]) {
    const sorted = Float32Array.from(tone).sort(), lo = sorted[(n * 0.01) | 0], hi = sorted[(n * 0.99) | 0]
    if (hi - lo < 0.08) continue
    const level = Uint8Array.from(tone, v => Math.max(0, Math.min(255, ((v - lo) / (hi - lo)) * 255))), cut = otsu(level)
    // glare takes the colour out of a table: also nearer to either side
    for (const f of [cut, cut * 0.7, cut * 0.4, cut + (255 - cut) * 0.3, cut + (255 - cut) * 0.6]) masks.push(level.map(v => (v > f ? 1 : 0)), level.map(v => (v > f ? 0 : 1)))
  }
  const guesses: { quad: Quad; area: number; bent: boolean }[] = []
  for (const on of masks) {
    const { mask, size } = largest(on, w, h)
    if (size < n * 0.06) continue
    const c = corners(mask, w, h)
    if (!c || c.area < n * 0.08 || c.area > n * 0.985) continue
    guesses.push({ ...c, bent: true })
    const wide = beyondBorder(mask, w, h, c.quad)
    if (wide) guesses.push({ quad: wide, area: (Math.abs(cross(wide[0], wide[1], wide[2])) + Math.abs(cross(wide[0], wide[2], wide[3]))) / 2, bent: true })
  }
  // straight lines know nothing of a bent side's true corners: only when they fit better
  for (const f of frames(lines(planes, w, h), w, h)) guesses.push({ ...f, bent: false })
  let best: { quad: Quad; edge: number; corner: number; fold: number } | null = null, top = 0.9
  const seen: { edge: number; area: number }[] = []
  for (const { quad, area, bent } of guesses) {  // a region's own outline may bend between its corners (folds)
    // an outline ends where the picture does, the sheet need not: straight sides that meet outside say more
    const beyond = quad.some(p => over(p, w, h) > 0.03), ends = bent && quad.some(p => p.x < 3 || p.y < 3 || p.x > w - 4 || p.y > h - 4), share = Math.min(1, area / n), edge = edgeScore(planes, w, h, quad, bent ? 14 : 4), all = cornerScores(planes, w, h, quad), corner = Math.min(...all), fold = folds(tones, w, h, quad)
    seen.push({ edge, area })
    const score = edge * Math.min(1, 0.6 + 1.3 * share) + share * 0.6 + corner * 0.1 + all.reduce((a, b) => a + b, 0) * 0.025 - (bent ? 0 : 0.02) - (beyond ? 0.02 : 0) - (ends ? 0.12 : 0) - fold * 0.4
    if (score > top) { top = score; best = { quad, edge, corner, fold } }
  }
  if (!best) return { quad: FULL(srcW, srcH), sure: false }
  const met = snapCorners(planes, w, h, best.quad, guesses.filter(g => g.bent).map(g => g.quad))
  best = { ...best, quad: met, corner: Math.min(...cornerScores(planes, w, h, met)) }
  const size = Math.abs(cross(best.quad[0], best.quad[1], best.quad[2])) / 2 + Math.abs(cross(best.quad[0], best.quad[2], best.quad[3])) / 2
  const larger = seen.some(g => g.area > size * 1.18 && g.edge > Math.max(0.6, best!.edge * 0.82))  // another frame that takes in much more is nearly as good
  // a corner well outside the picture stays there: only so the sheet can be straightened. A corner cut off is no reason to ask
  // (owner, 2026-12-30): the sides that are there decide
  const there = cornerScores(planes, w, h, best.quad).filter((_, i) => over(best!.quad[i], w, h) <= 0.03)
  const quad = best.quad.map(p => over(p, w, h) > 0.03 ? { x: (p.x + 0.5) * inv, y: (p.y + 0.5) * inv } : { x: Math.max(0, Math.min(srcW, (p.x + 0.5) * inv)), y: Math.max(0, Math.min(srcH, (p.y + 0.5) * inv)) }) as Quad
  const cut = best.quad.some(p => over(p, w, h) > 0.012 || p.x < 2 || p.y < 2 || p.x > w - 3 || p.y > h - 3)
  return { quad, cut, sure: !larger && !best.fold && best.edge > 0.72 && there.length > 1 && Math.min(...there) > 0.6 && !leftOut(planes, w, h, best.quad) }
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

/** Points set by hand on the four sides (top, right, bottom, left; in the photo's coordinates), where a difficult sheet
 *  leaves the straight frame. Null: that side is left to findBend. */
export type Knots = [Point[] | null, Point[] | null, Point[] | null, Point[] | null]
const UNIT: Point[] = [{ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 1, y: 1 }, { x: 0, y: 1 }]

/** The bend of one side that runs straight from corner to point to corner. */
function bendThrough(quad: Quad, side: number, points: Point[]): number[] {
  const m = homography(quad, UNIT)
  const list = points.map(p => {
    const z = m[6] * p.x + m[7] * p.y + 1, u = (m[0] * p.x + m[1] * p.y + m[2]) / z, v = (m[3] * p.x + m[4] * p.y + m[5]) / z
    return side === 0 ? [u, v] : side === 1 ? [v, u - 1] : side === 2 ? [u, v - 1] : [v, u]
  }).filter(([t]) => t > 0.004 && t < 0.996).sort((a, b) => a[0] - b[0])
  const all = [[0, 0], ...list, [1, 0]]
  return Array.from({ length: BENDS + 1 }, (_, i) => {
    const t = i / BENDS, k = Math.max(1, all.findIndex(p => p[0] >= t)), a = all[k - 1], b = all[k]
    return Math.max(-0.4, Math.min(0.4, a[1] + ((b[1] - a[1]) * (t - a[0])) / Math.max(1e-6, b[0] - a[0])))
  })
}

/** Where a bent side runs in the photo, reduced to the few points between its corners that make its shape. */
export function sidePoints(quad: Quad, side: number, bend: Bend): Point[] {
  const list = [bend.top, bend.right, bend.bottom, bend.left][side], m = homography(UNIT, quad), keep = new Set<number>()
  const reduce = (a: number, b: number) => {
    let far = 0.006, at = -1
    for (let i = a + 1; i < b; i++) { const d = Math.abs(list[i] - (list[a] + ((list[b] - list[a]) * (i - a)) / (b - a))); if (d > far) { far = d; at = i } }
    if (at < 0 || keep.size > 3) return
    keep.add(at); reduce(a, at); reduce(at, b)
  }
  reduce(0, BENDS)
  return [...keep].sort((a, b) => a - b).map(i => {
    const t = i / BENDS, o = list[i], [u, v] = side === 0 ? [t, o] : side === 1 ? [1 + o, t] : side === 2 ? [t, 1 + o] : [o, t], z = m[6] * u + m[7] * v + 1
    return { x: (m[0] * u + m[1] * v + m[2]) / z, y: (m[3] * u + m[4] * v + m[5]) / z }
  })
}

/** Follow the sheet's edge along each side of the frame; sides with points set by hand go through those. Null when it is straight, or when the edge is not clearly
 *  seen (a frame set by hand inside the sheet, a table as bright as the paper). */
export function findBend(src: Px, quad: Quad, knots?: Knots): Bend | null {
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
        const up = Math.max(...step), down = Math.max(...step.map(v => -v))
        f[k] = Math.max(0, Math.min(1, Math.max((up - 0.02) / 0.08, (down - 0.12) / 0.2))) * (0.8 + 0.2 * Math.min(1, Math.max(up, down) / 0.5))
      }
      // the picture ends at the sheet's edge: nothing to follow there, and print must not stand in for it
      if (!line[MID - 6]) { f.fill(0); for (let k = MID - 2; k <= MID + 2; k++) f[k] = 1 }
      fit.push(f)
    }
    // the one unbroken line with the best fit (dynamic programming): it may bend, not jump, and it starts and ends at the corners
    const cost = fit.map(() => new Float32Array(N + 1)), from = fit.map(() => new Int16Array(N + 1))
    for (let i = 0; i <= BENDS; i++) for (let k = 0; k <= N; k++) {
      // in doubt the line further out (a page curving into the spine of a magazine): rather a little table than lost text
      const pull = Math.abs(k - MID) * (i === 0 || i === BENDS ? 0.12 : k > MID ? 0.006 : 0.001)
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
  const byHand = (k: number, find: () => number[] | null) => { const p = knots?.[k]; return p ? bendThrough(quad, k, p) : find() ?? (knots?.some(Boolean) ? new Array<number>(BENDS + 1).fill(0) : null) }
  const minus = (l: number[] | null) => l && l.map(v => -v)
  const top = byHand(0, () => side((t, i) => [t, i])), bottom = byHand(2, () => minus(side((t, i) => [t, 1 - i]))), left = byHand(3, () => side((t, i) => [i, t])), right = byHand(1, () => minus(side((t, i) => [1 - i, t])))
  if (!top || !bottom || !left || !right) return null
  const bend = { top, right, bottom, left }
  return Math.max(...Object.values(bend).map(x => Math.max(...x) - Math.min(...x))) < 0.004 ? null : bend
}

/** Straighten the quad into a rectangle (bilinear sampling); with `bend` the page is also pulled flat between its
 *  bent sides. What lies outside the picture gets alpha 0 (renderPx makes it white). */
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
      od[o + 3] = u < -2 || v < -2 || u > sw + 1 || v > sh + 1 ? 0 : 255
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
 *  Coloured areas are no shadow and keep their colour. The light's own colour goes too (a lamp, wood shining back), so the
 *  paper of all pages has one tone, WHITE, whatever each photo looked like (then `info.even` is set). In place. */
const WHITE = 246
export function evenLight(img: Px, info?: { even?: boolean }): Px {
  const { width: w, height: h, data: d } = img
  const cell = Math.max(8, Math.round(Math.max(w, h) / 72)), cw = Math.ceil(w / cell), chh = Math.ceil(h / cell)
  if (cw < 4 || chh < 4) return img
  let paper = new Float32Array(cw * chh)
  const tint = new Float32Array(cw * chh), cast = [0, 1, 2].map(() => new Float32Array(cw * chh))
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
    let R = 0, G = 0, B = 0  // the colour of these brightest parts, against their brightness
    for (let y = cy * cell; y < Math.min(h, (cy + 1) * cell); y += 2) for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x += 2) {
      const o = (y * w + x) * 4
      if (d[o] * 0.299 + d[o + 1] * 0.587 + d[o + 2] * 0.114 >= v - 12) { R += d[o]; G += d[o + 1]; B += d[o + 2] }
    }
    const L = R * 0.299 + G * 0.587 + B * 0.114 || 1
    cast[0][cy * cw + cx] = R / L || 1; cast[1][cy * cw + cx] = G / L || 1; cast[2][cy * cw + cx] = B / L || 1
    tint[cy * cw + cx] = (Math.max(r, g, b) - Math.min(r, g, b)) / Math.max(1, Math.max(r, g, b))
  }
  const usual = [...tint].sort((a, b) => a - b)[tint.length >> 1]
  // a coloured field says nothing about the light, nor does one darker than any shadow (a picture): what lies around it
  // counts, however large it is. Pictures are rectangles with brighter parts in them: their whole box is left out
  const bright = Float32Array.from(paper).sort()[(paper.length * 0.9) | 0]
  const odd = Uint8Array.from(paper, (v, i) => (tint[i] > usual + 0.16 || v < bright * 0.3 ? 1 : 0)), done = new Uint8Array(odd.length)
  for (let start = 0; start < odd.length; start++) {
    if (!odd[start] || done[start]) continue
    const list = [start]
    let x0 = cw, x1 = 0, y0 = chh, y1 = 0
    done[start] = 1
    for (let q = 0; q < list.length; q++) {
      const x = list[q] % cw, y = (list[q] / cw) | 0
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y)
      for (const [i, j] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) if (i >= 0 && j >= 0 && i < cw && j < chh && odd[j * cw + i] && !done[j * cw + i]) { done[j * cw + i] = 1; list.push(j * cw + i) }
    }
    if (list.length > odd.length * 0.012 && list.length > (x1 - x0 + 1) * (y1 - y0 + 1) * 0.35) for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) odd[y * cw + x] = done[y * cw + x] = 1
  }
  let unknown = [...odd.keys()].filter(i => odd[i])
  if (unknown.length > paper.length * 0.4) return img  // a picture or a coloured sheet: left as it is
  // the light's colour changes slowly: averaged over a wide field, so that a pale coloured box keeps its colour
  const wide = Math.max(3, Math.round(Math.max(cw, chh) / 5))
  const colour = cast.map(c => {
    const known = c.filter((_, i) => !odd[i]).sort(), mid = known[known.length >> 1] || 1
    let list = c.map((v, i) => (odd[i] || Math.abs(v - mid) > 0.12 ? mid : v))
    for (let k = 0; k < 2; k++) for (const [n, m, sn, sm] of [[cw, chh, 1, cw], [chh, cw, cw, 1]]) {
      const o = new Float32Array(list.length)
      for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) {
        let s = 0, q = 0
        for (let a = Math.max(0, i - wide); a <= Math.min(n - 1, i + wide); a++) { s += list[j * sm + a * sn]; q++ }
        o[j * sm + i * sn] = s / q
      }
      list = o
    }
    return list
  })
  if (info) info.even = true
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
      const k = WHITE / l, o = (y * w + x) * 4
      for (let c = 0; c < 3; c++) {
        const q = colour[c]
        d[o + c] *= k / ((q[a + i] * (1 - f) + q[a + i + 1] * f) * (1 - fy) + (q[b + i] * (1 - f) + q[b + i + 1] * f) * fy)  // the clamped array rounds and caps
      }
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
 *  shadows). `even`: the paper already has its tone (evenLight), the white point is the same for every page. In place. */
export function enhance(img: Px, filter: Filter, even = false): Px {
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
      return { lo, hi: even ? WHITE : hi }
    })
    const lo = Math.min(...levels.map(l => Math.min(l.lo, l.hi * 0.5)))  // an empty page has no black: its grain stays faint
    levels.forEach(({ hi }, ch) => {
      const span = Math.max(1, hi - lo)
      for (let i = 0; i < n; i++) d[i * 4 + ch] = ((d[i * 4 + ch] - lo) * 255) / span
    })
  } else {
    const gray = new Float32Array(n)
    for (let i = 0; i < n; i++) gray[i] = d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114
    if (filter === 'gray') {
      const sorted = Float32Array.from(gray).sort()
      const hi = even ? WHITE : sorted[(n * 0.99) | 0], lo = Math.min(sorted[(n * 0.01) | 0], hi * 0.5)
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

/** What is wrong with a photo so that a new one would be better: blurred, or too dark to tell print from noise. */
export type Poor = 'blurred' | 'dark' | undefined

/** How sharp is the print? For each strong step in brightness, which share of it happens within two pixels: nearly all in
 *  a sharp photo. A page with hardly any print is not judged. */
export function sharpness(img: Px): number | null {
  const { width: w, height: h, data: d } = img, lum = new Uint8Array(w * h)
  for (let i = 0, o = 0; i < lum.length; i++, o += 4) lum[i] = d[o] * 0.299 + d[o + 1] * 0.587 + d[o + 2] * 0.114
  const found: number[] = []
  for (let y = 12; y < h - 12; y += 5) for (let x = 12; x < w - 12; x++) {
    const i = y * w + x, step = Math.abs(lum[i + 1] - lum[i - 1])
    if (step < 3 || step < Math.abs(lum[i + 2] - lum[i]) || step < Math.abs(lum[i] - lum[i - 2])) continue
    let lo = 255, hi = 0
    for (let k = -6; k <= 6; k++) { const v = lum[i + k]; if (v < lo) lo = v; if (v > hi) hi = v }
    if (hi - lo > Math.max(12, hi * 0.11)) found.push(step / (hi - lo))
  }
  if (found.length < 900) return null
  return found.sort((a, b) => a - b)[(found.length * 0.75) | 0]
}

function quality(img: Px): Poor {
  const { data: d } = img, hist = new Uint32Array(256)
  for (let o = 0; o < d.length; o += 64) hist[(d[o] * 0.299 + d[o + 1] * 0.587 + d[o + 2] * 0.114) | 0]++
  let v = 255
  for (let acc = 0; v > 0 && (acc += hist[v]) < (d.length / 64) * 0.2; v--);
  if (v < 45) return 'dark'
  const s = sharpness(img)
  return s !== null && s < BLURRED ? 'blurred' : undefined
}
const BLURRED = 0.36

/** What drawing a page found out: why a new photo would be better, and how its sides are bent. */
export type Seen = { poor?: Poor; bend?: Bend | null }

/** One page: straighten and pull flat, even out the light, turn, filter, sharpen. */
export function renderPx(src: Px, quad: Quad, turns: number, filter: Filter, seen?: Seen, knots?: Knots): Px {
  const info: { even?: boolean } = {}, bend = findBend(src, quad, knots), flat = warp(src, quad, 2400, bend, sheetRatio(quad, src.width, src.height))
  if (seen) { seen.poor = quality(flat); seen.bend = bend }
  const page = evenLight(flat, info)
  for (let o = 0; o < page.data.length; o += 4) if (!page.data[o + 3]) page.data[o] = page.data[o + 1] = page.data[o + 2] = page.data[o + 3] = 255
  const out = enhance(rotate(page, turns), filter, info.even)
  return filter === 'bw' ? out : sharpen(out)
}
