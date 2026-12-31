import { describe, expect, it } from 'vitest'
import { chipsFit, pagePx, PREVIEW_STEPS, previewWidth, stackFrom, stackOrder } from './stack'

describe('stackFrom', () => {
  it('goes round: before the first comes the last, unknown documents change nothing', () => {
    expect(stackFrom(['a', 'b', 'c', 'd'], 'c')).toEqual(['c', 'd', 'a', 'b'])
    expect(stackFrom(['a', 'b', 'c'], 'c').at(1)).toBe('a')
    expect(stackFrom(['a', 'b'], 'x')).toEqual(['a', 'b'])
    expect(stackFrom(['a', 'b'], null)).toEqual(['a', 'b'])
  })
})

describe('stackOrder', () => {
  const ids = ['a', 'b', 'c', 'd']
  it('keeps the list order and leaves out what was filed or trashed', () => {
    expect(stackOrder(ids, ['b'], [], null)).toEqual(['a', 'c', 'd'])
  })
  it('puts documents for later at the back, in the order they were put back', () => {
    expect(stackOrder(ids, [], ['a', 'c'], null)).toEqual(['b', 'd', 'a', 'c'])
  })
  it('brings an undone document back on top', () => {
    expect(stackOrder(ids, [], ['a'], 'a')).toEqual(['a', 'b', 'c', 'd'])
    expect(stackOrder(ids, ['c'], [], 'c')).toEqual(['a', 'b', 'd'])  // still gone: nothing on top
  })
  it('the next document is known before the server answers', () => {
    const before = stackOrder(ids, [], [], null)
    const after = stackOrder(ids, ['a'], [], null)
    expect(after[0]).toBe(before[1])
  })
})

describe('previewWidth', () => {
  it('a phone card (tall box) asks for the width times the pixel ratio, rounded up to a step', () => {
    expect(previewWidth(388, 600, 2.625)).toBe(1200)  // 388 × 2.625 = 1019
    expect(previewWidth(336, 300, 3)).toBe(720)       // the box height limits the page: 300 / 1.41 × 3 = 638
  })
  it('never more than the largest step, never less than the smallest', () => {
    expect(previewWidth(4000, 6000, 3)).toBe(PREVIEW_STEPS[PREVIEW_STEPS.length - 1])
    expect(previewWidth(10, 10, 1)).toBe(PREVIEW_STEPS[0])
  })
  it('the same box gives the same width (prefetch and display hit the same picture)', () => {
    expect(previewWidth(360, 420, 3)).toBe(previewWidth(360, 420, 3))
  })
  it('treats odd pixel ratios sanely', () => {
    expect(previewWidth(400, 800, 0)).toBe(480)
    expect(previewWidth(400, 800, 8)).toBe(1600)  // at most 4 device pixels per CSS pixel
  })
})

describe('pagePx', () => {
  it('asks for the shown width in device pixels, rounded up to a step', () => {
    expect(pagePx(600, 1)).toBe(720)
    expect(pagePx(600, 2)).toBe(1200)
    expect(pagePx(170, 2)).toBe(480)
  })
  it('a page at full height on an 8K screen gets up to the server limit', () => {
    expect(PREVIEW_STEPS[PREVIEW_STEPS.length - 1]).toBe(4000)  // reading.PAGE_MAX_WIDTH
    expect(pagePx(1500, 2)).toBe(3200)   // 8K at 200 %: 1500 CSS px wide page
    expect(pagePx(1500, 3)).toBe(4000)
    expect(pagePx(5000, 4)).toBe(4000)
  })
})

describe('chipsFit', () => {
  it('shows every chip when the row is wide enough', () => {
    expect(chipsFit([80, 60, 70], 400, 1, 6, [60])).toBe(3)  // 80+60+70+60 and three gaps = 288
  })
  it('keeps room for the tail and the "+N" chip', () => {
    // 100+100 + "+N" 40 + "+ Tag" 60 + three gaps 18 = 318 ≤ 320; a third chip would not fit
    expect(chipsFit([100, 100, 100, 100], 320, 1, 6, [60], 40)).toBe(2)
    expect(chipsFit([100, 100, 100, 100], 300, 1, 6, [60], 40)).toBe(1)
  })
  it('fills a second row when there are two', () => {
    expect(chipsFit([100, 100, 100, 100, 100], 320, 2, 6, [60], 40)).toBe(5)  // all fit: 3, then 2 + "+ Tag"
    expect(chipsFit([100, 100, 100, 100, 100, 100, 100], 320, 2, 6, [60], 40)).toBe(5)  // 3, then 2 + "+N" + "+ Tag" = 318
    expect(chipsFit([100, 100, 100, 100], 320, 2, 6, [60], 40)).toBe(4)  // all fit: no "+N"
  })
  it('a phone shows what fits, at least the tail stays', () => {
    expect(chipsFit([150, 150], 200, 1, 6, [60], 40)).toBe(0)
    expect(chipsFit([], 200, 1, 6, [60], 40)).toBe(0)
    expect(chipsFit([300], 200, 1, 6, [], 0)).toBe(1)  // one value wider than the row: shown, cut with an ellipsis
  })
  it('nothing without room', () => {
    expect(chipsFit([10], 0, 1, 6)).toBe(0)
    expect(chipsFit([10], 100, 0, 6)).toBe(0)
  })
})
