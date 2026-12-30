import { describe, expect, it } from 'vitest'
import { Trigger } from './Series'

const quad = (d = 0) => [{ x: 100 + d, y: 100 }, { x: 900 + d, y: 100 }, { x: 900 + d, y: 1300 }, { x: 100 + d, y: 1300 }]
const scene = (v: number) => new Uint8Array(576).fill(v)

describe('the series takes the picture by itself', () => {
  it('only when a clear sheet lies still, and once per sheet', () => {
    const tr = new Trigger(), look = (q: ReturnType<typeof quad> | null, v = 100) => tr.look(q, scene(v), 1600)
    expect([look(null), look(quad()), look(quad(60)), look(quad(120))]).toEqual([false, false, false, false])  // moving
    expect([look(quad(122)), look(quad(121))]).toEqual([false, true])
    tr.took(scene(100))
    expect([look(quad(121)), look(quad(121)), look(quad(121)), look(quad(121), 104)]).toEqual([false, false, false, false])  // the same sheet still lies there
    expect([look(null, 230), look(quad()), look(quad()), look(quad())]).toEqual([false, false, false, false])  // the camera's flash is no new sheet
    expect([look(null, 160), look(null, 160)]).toEqual([false, false])  // a hand, the next sheet
    expect([look(quad()), look(quad()), look(quad())]).toEqual([false, false, true])
  })

  it('at once again when a new photo was asked for', () => {
    const tr = new Trigger()
    tr.took(scene(100)); tr.again()
    expect([1, 2, 3].map(() => tr.look(quad(), scene(100), 1600))).toEqual([false, false, true])
  })
})
