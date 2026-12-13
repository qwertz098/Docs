import { describe, expect, it } from 'vitest'
import { NONE, addShown, batchTarget, isSelected, offerMatches, selectMatches, selectShown, selectedCount, toggle } from './selection'

const order = ['a', 'b', 'c', 'd', 'e']

describe('toggle', () => {
  it('ticks and unticks one document and remembers it as the anchor', () => {
    const s = toggle(NONE, order, 'c')
    expect(s).toEqual({ ids: ['c'], all: false, anchor: 'c' })
    expect(toggle(s, order, 'c').ids).toEqual([])
  })
  it('keeps the list order, whatever the order of the clicks', () => {
    expect(toggle(toggle(NONE, order, 'd'), order, 'a').ids).toEqual(['a', 'd'])
  })
  it('Shift ticks the range from the anchor, in both directions', () => {
    expect(toggle(toggle(NONE, order, 'b'), order, 'd', true).ids).toEqual(['b', 'c', 'd'])
    expect(toggle(toggle(NONE, order, 'e'), order, 'c', true).ids).toEqual(['c', 'd', 'e'])
  })
  it('Shift on a ticked document unticks the range', () => {
    const s = selectShown(order)
    expect(toggle({ ...s, anchor: 'a' }, order, 'c', true).ids).toEqual(['d', 'e'])
  })
  it('Shift without an anchor ticks only that document', () => {
    expect(toggle(NONE, order, 'c', true).ids).toEqual(['c'])
  })
  it('leaving "all matches" keeps the shown documents but the one unticked', () => {
    const s = selectMatches(selectShown(order))
    expect(toggle(s, order, 'b')).toEqual({ ids: ['a', 'c', 'd', 'e'], all: false, anchor: 'b' })
  })
  it('keeps ticked documents that are no longer shown', () => {
    expect(toggle({ ids: ['x'], all: false, anchor: 'x' }, order, 'a').ids).toEqual(['a', 'x'])
  })
})

describe('all matches', () => {
  it('is offered only when everything shown is ticked and there are more', () => {
    expect(offerMatches(selectShown(order), order, 5)).toBe(false)
    expect(offerMatches(selectShown(order), order, 37)).toBe(true)
    expect(offerMatches(toggle(NONE, order, 'a'), order, 37)).toBe(false)
  })
  it('counts the filter total and selects every document', () => {
    const s = selectMatches(selectShown(order))
    expect(selectedCount(s, 37)).toBe(37)
    expect(isSelected(s, 'zzz')).toBe(true)
    expect(selectedCount(selectShown(order), 37)).toBe(5)
  })
  it('sends the filter without paging and empty values, or the ids', () => {
    const filter = { q: '', tags: [], status: 'inbox', trash: false, correspondent: undefined, limit: 60, offset: 60, mode: 'hybrid' }
    expect(batchTarget(selectMatches(selectShown(order)), filter)).toEqual({ filter: { status: 'inbox', trash: false, mode: 'hybrid' } })
    expect(batchTarget(toggle(NONE, order, 'b'), filter)).toEqual({ ids: ['b'] })
  })
  it('adds the mails and attachments of ticked documents in the list order, only shown ones', () => {
    const s = toggle(NONE, order, 'd')
    expect(addShown(s, order, ['b', 'zzz', 'd']).ids).toEqual(['b', 'd'])
    const all = selectMatches(s)
    expect(addShown(all, order, ['a'])).toBe(all)
  })
})
