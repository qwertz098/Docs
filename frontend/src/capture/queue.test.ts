import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NetworkError } from '../lib/http'

const sendMock = vi.fn()
vi.mock('../lib/http', async orig => ({ ...(await orig<typeof import('../lib/http')>()), send: (...a: unknown[]) => sendMock(...a) }))

const q = await import('./queue')
const scan = (over: Partial<import('./queue').Pending> = {}): import('./queue').Pending => ({
  id: 'p1', title: 'Scan', tags: '', keepMetadata: true, pdf: new Blob(['%PDF']), images: [], created: 1, ...over,
})

describe('which waiting scans may go up', () => {
  it('sends only the signed-in person’s own scans, never another person’s', () => {
    expect(q.sendable(scan({ owner: 'a' }), 'a', false)).toBe(true)
    expect(q.sendable(scan({ owner: 'a' }), 'b', false)).toBe(false)
    expect(q.sendable(scan({ owner: 'a' }), null, false)).toBe(false)
    expect(q.sendable(scan({}), 'a', false)).toBe(false)  // no owner: shown, not sent by itself
    expect(q.sendable(scan({ owner: 'a' }), null, true)).toBe(true)  // the intake app: one link, one person
  })
  it('shows one’s own and ownerless scans', () => {
    expect(q.visible(scan({ owner: 'a' }), 'a', false)).toBe(true)
    expect(q.visible(scan({}), 'a', false)).toBe(true)
    expect(q.visible(scan({ owner: 'b' }), 'a', false)).toBe(false)
  })
  it('does not retry by itself what will not go away', () => {
    for (const s of [413, 422, 404, 400]) expect(q.permanent(s)).toBe(true)
    for (const s of [undefined, 0, 401, 403, 408, 429, 500, 502, 503]) expect(q.permanent(s)).toBe(false)
  })
})

describe('sending one scan', () => {
  beforeEach(() => { sendMock.mockReset(); q.setTarget('/api/v1/capture'); q.setFallback(null) })
  afterEach(() => q.setFallback(null))

  it('answers stored, quarantined (202) and already there (409)', async () => {
    sendMock.mockResolvedValueOnce({ status: 200 })
    expect(await q.send(scan())).toBe('stored')
    sendMock.mockResolvedValueOnce({ status: 202 })
    expect(await q.send(scan())).toBe('quarantined')
    sendMock.mockRejectedValueOnce(new ApiError(409, 'already', { code: 'duplicate' }))
    expect(await q.send(scan())).toBe('stored')
  })

  it('goes over the intake link when Docs does not answer, and remembers that it worked', async () => {
    q.setFallback('https://in.example.com/i/CODE/capture')
    sendMock.mockRejectedValueOnce(new NetworkError('offline')).mockResolvedValueOnce({ status: 200 })
    expect(await q.send(scan())).toBe('stored')
    expect(sendMock.mock.calls[1][1]).toBe('https://in.example.com/i/CODE/capture')
    expect(sendMock.mock.calls[1][2].auth).toBe(false)
  })

  it('keeps the scan when the intake link fails too', async () => {
    q.setFallback('https://in.example.com/i/CODE/capture')
    sendMock.mockRejectedValueOnce(new NetworkError('offline')).mockRejectedValueOnce(new NetworkError('offline'))
    await expect(q.send(scan())).rejects.toBeInstanceOf(NetworkError)
  })

  it('does not fall back for a refusal of Docs itself', async () => {
    q.setFallback('https://in.example.com/i/CODE/capture')
    sendMock.mockRejectedValueOnce(new ApiError(422, 'not accepted', { code: 'rejected' }))
    await expect(q.send(scan())).rejects.toBeInstanceOf(ApiError)
    expect(sendMock).toHaveBeenCalledTimes(1)
  })
})
