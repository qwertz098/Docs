import { describe, expect, it } from 'vitest'
import { evenLight, findBend, findSheet, renderPx, sharpen, sheetRatio, warpSize, type Point, type Px, type Quad } from './pixels'

type Rgb = [number, number, number]
/** A sheet on a table, 300 × 400: `paper(u, v)` its colour, `light(x, y)` the light, `bulge` how far its left and right sides
 *  bend outwards in the middle (a fold). */
function photo(q: Quad, table: Rgb, opts: { paper?: (u: number, v: number) => Rgb; light?: (x: number, y: number) => number; bulge?: number } = {}): Px {
  const w = 300, h = 400, data = new Uint8ClampedArray(w * h * 4)
  const lerp = (a: Point, b: Point, t: number) => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t })
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // the place on the sheet, by a few rounds of correction (good enough for an outline)
    let u = 0.5, v = 0.5
    for (let k = 0; k < 14; k++) {
      const b = (opts.bulge ?? 0) * (1 - Math.abs(2 * v - 1)) * (2 * u - 1)
      const p = lerp(lerp(q[0], q[1], u), lerp(q[3], q[2], u), v)
      u += (x - p.x - b) / Math.hypot(q[1].x - q[0].x, q[1].y - q[0].y) * 0.8
      v += (y - p.y) / Math.hypot(q[3].x - q[0].x, q[3].y - q[0].y) * 0.8
    }
    const on = u >= 0 && u <= 1 && v >= 0 && v <= 1
    const c = on ? opts.paper?.(u, v) ?? [240, 238, 230] : table, l = opts.light?.(x, y) ?? 1
    for (let i = 0; i < 3; i++) data[(y * w + x) * 4 + i] = c[i] * l
    data[(y * w + x) * 4 + 3] = 255
  }
  return { data, width: w, height: h }
}
const Q: Quad = [{ x: 60, y: 50 }, { x: 240, y: 45 }, { x: 255, y: 350 }, { x: 45, y: 345 }]
const off = (a: Quad, b: Quad) => Math.max(...a.map((p, i) => Math.hypot(p.x - b[i].x, p.y - b[i].y)))

describe('finding the sheet', () => {
  it('on a dark table, under a hard shadow, and paper on a light table', () => {
    for (const [table, light] of [[[70, 50, 30], undefined], [[120, 120, 122], (x: number) => (x > 150 ? 1 : 0.5)], [[205, 200, 192], undefined]] as [Rgb, ((x: number) => number) | undefined][]) {
      const f = findSheet(photo(Q, table, { light }), 300, 400)
      expect(off(f.quad, Q), String(table)).toBeLessThan(6)
      expect(f.sure).toBe(true)
    }
  })

  it('keeps a dark letterhead at the edge of the sheet', () => {
    const f = findSheet(photo(Q, [130, 128, 125], { paper: (_, v) => (v < 0.06 ? [20, 60, 150] : [240, 238, 230]) }), 300, 400)
    if (f.sure) expect(off(f.quad, Q)).toBeLessThan(6)  // whole, or the person is asked
  })

  it('takes the whole picture and asks when there is no sheet to see', () => {
    const f = findSheet(photo(Q, [240, 238, 230]), 3000, 4000)
    expect(f.sure).toBe(false)
    expect(f.quad).toEqual([{ x: 0, y: 0 }, { x: 3000, y: 0 }, { x: 3000, y: 4000 }, { x: 0, y: 4000 }])
  })
})

describe('pulling flat', () => {
  it('follows the bent sides of a folded sheet, leaves a flat one and a frame set inside the sheet alone', () => {
    const bent = findBend(photo(Q, [60, 60, 60], { bulge: 9 }), Q)!
    expect(bent.left[24]).toBeLessThan(-0.02)
    expect(bent.right[24]).toBeGreaterThan(0.02)
    expect(Math.abs(bent.top[24])).toBeLessThan(0.012)
    expect(findBend(photo(Q, [60, 60, 60]), Q)).toBeNull()
    const inner: Quad = [{ x: 110, y: 120 }, { x: 190, y: 120 }, { x: 190, y: 280 }, { x: 110, y: 280 }]
    expect(findBend(photo(Q, [60, 60, 60]), inner)).toBeNull()
  })

  it('gives a sheet photographed at an angle its true ratio back', () => {
    // A4 seen by a phone lens (0.72 of the long side) 40 degrees from the side, 500 mm away
    const f = 0.72 * 4000, a = (40 * Math.PI) / 180
    const quad = [[-105, -148.5], [105, -148.5], [105, 148.5], [-105, 148.5]].map(([x, y]) => { const z = 500 + y * Math.sin(a); return { x: 1500 + (f * x) / z, y: 2000 + (f * y * Math.cos(a)) / z } }) as Quad
    const flat = warpSize(quad)
    expect(flat.width / flat.height).toBeGreaterThan(0.85)
    expect(sheetRatio(quad, 3000, 4000)).toBeCloseTo(210 / 297, 5)
  })
})

describe('light and sharpness', () => {
  const page = (light: (x: number, y: number) => number, spot?: Rgb): Px => {
    const w = 600, h = 800, data = new Uint8ClampedArray(w * h * 4)
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const inSpot = spot && x > 150 && x < 400 && y > 300 && y < 500, ink = y % 40 < 6 && x % 14 < 8
      const c = inSpot ? spot : ink ? [30, 30, 30] : [235, 235, 235]
      for (let i = 0; i < 3; i++) data[(y * w + x) * 4 + i] = c[i] * light(x, y)
      data[(y * w + x) * 4 + 3] = 255
    }
    return { data, width: w, height: h }
  }
  const at = (p: Px, x: number, y: number) => [...p.data.subarray((y * p.width + x) * 4, (y * p.width + x) * 4 + 3)]

  it('takes a shadow out and leaves print dark', () => {
    const p = evenLight(page(x => 1 - 0.5 / (1 + Math.exp((x - 300) / 25))))
    expect(at(p, 60, 420)[0]).toBeGreaterThan(225)
    expect(at(p, 560, 420)[0]).toBeGreaterThan(225)
    expect(at(p, 58, 402)[0]).toBeLessThan(80)
  })

  it('a coloured field keeps its colour', () => {
    const [r, g, b] = at(evenLight(page(() => 0.8, [200, 50, 40])), 270, 400)
    expect(r).toBeGreaterThan(150)
    expect(g).toBeLessThan(90)
    expect(b).toBeLessThan(90)
  })

  it('sharpens print and leaves faint grain', () => {
    const p = page(() => 1), before = at(p, 1, 41)[0]
    expect(at(sharpen(p), 1, 41)[0]).toBeLessThanOrEqual(before)
    const grain: Px = { data: new Uint8ClampedArray(40 * 40 * 4).map((_, i) => 200 + (i % 3)), width: 40, height: 40 }
    expect([...sharpen({ ...grain, data: grain.data.slice() }).data]).toEqual([...grain.data])
  })

  it('renders a page in every filter', () => {
    for (const f of ['color', 'gray', 'bw'] as const) {
      const r = renderPx(photo(Q, [70, 50, 30], { light: x => (x > 150 ? 1 : 0.55) }), Q, 1, f)
      expect(r.width).toBeGreaterThan(r.height)  // turned once
      expect(at(r, r.width >> 1, r.height >> 2)[1]).toBeGreaterThan(215)
      expect(at(r, r.width >> 1, (r.height * 3) >> 2)[1]).toBeGreaterThan(215)
    }
  })
})
