import { describe, expect, it } from 'vitest'
import { PREVIEW_STEPS, previewWidth, stackOrder, tagsShown } from './stack'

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
    expect(previewWidth(400, 800, 8)).toBe(1200)
  })
})

describe('tagsShown', () => {
  it('shows all tags that fit', () => {
    expect(tagsShown(2, 3)).toEqual({ shown: 2, more: 0 })
    expect(tagsShown(3, 3)).toEqual({ shown: 3, more: 0 })
  })
  it('the "+N" chip takes the place of one tag', () => {
    expect(tagsShown(7, 3)).toEqual({ shown: 2, more: 5 })
    expect(tagsShown(2, 1)).toEqual({ shown: 0, more: 2 })
  })
  it('no room: everything behind "+N"', () => {
    expect(tagsShown(4, 0)).toEqual({ shown: 0, more: 4 })
  })
})
