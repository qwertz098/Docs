import { afterEach, describe, expect, it, vi } from 'vitest'
import { ask, setWorkerForTests, withTimeout, WORKER_TIMEOUT_MS } from './image'

describe('scan worker (third review M7)', () => {
  afterEach(() => { vi.useRealTimers(); setWorkerForTests(undefined) })

  it('gives up on a worker that never answers and lets the main thread work', async () => {
    vi.useFakeTimers()
    const silent = { postMessage: vi.fn(), terminate: vi.fn() } as unknown as Worker
    setWorkerForTests(silent)
    const reply = ask({ op: 'quad', data: new Uint8ClampedArray(4), width: 1, height: 1, srcW: 1, srcH: 1 }, [])
    await vi.advanceTimersByTimeAsync(WORKER_TIMEOUT_MS.quad + 1)
    await expect(reply).resolves.toBeNull()
    expect((silent as unknown as { terminate: () => void }).terminate).toHaveBeenCalled()
    // the next page does not wait again: no worker any more
    await expect(ask({ op: 'quad', data: new Uint8ClampedArray(4), width: 1, height: 1, srcW: 1, srcH: 1 }, [])).resolves.toBeNull()
  })

  it('withTimeout passes a quick answer through and rejects a late one', async () => {
    await expect(withTimeout(Promise.resolve(7), 50)).resolves.toBe(7)
    vi.useFakeTimers()
    const late = withTimeout(new Promise(() => undefined), 100, 'x')
    const check = expect(late).rejects.toThrow('x did not answer within 100 ms')
    await vi.advanceTimersByTimeAsync(101)
    await check
  })
})
