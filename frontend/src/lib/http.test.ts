import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NetworkError, send, setHttpHandlers } from './http'

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const fetchMock = vi.fn()
vi.stubGlobal('fetch', fetchMock)

describe('the HTTP client and an expired session', () => {
  const unauthorized = vi.fn()
  const reachable = vi.fn()
  beforeEach(() => {
    fetchMock.mockReset(); unauthorized.mockReset(); reachable.mockReset()
    setHttpHandlers({ unauthorized, reachable })
  })

  it('asks for the sign-in on 401 and repeats the request once', async () => {
    fetchMock.mockResolvedValueOnce(json(401, { detail: 'Please sign in.', code: 'unauthenticated' })).mockResolvedValueOnce(json(200, { ok: true }))
    unauthorized.mockResolvedValueOnce(true)
    const r = await send('GET', '/documents')
    expect(r.status).toBe(200)
    expect(fetchMock).toHaveBeenCalledTimes(2)
    const err = unauthorized.mock.calls[0][0] as ApiError
    expect(err).toBeInstanceOf(ApiError)
    expect(err.code).toBe('unauthenticated')
  })

  it('does not repeat when the sign-in says no (another person signed in)', async () => {
    fetchMock.mockResolvedValueOnce(json(401, { detail: 'Please sign in.', code: 'unauthenticated' }))
    unauthorized.mockResolvedValueOnce(false)
    await expect(send('POST', '/documents/x/tags', { body: {} })).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('passes a 401 without a Docs code on (the sign-in service answered)', async () => {
    fetchMock.mockResolvedValueOnce(new Response('Unauthorized', { status: 401 }))
    unauthorized.mockResolvedValueOnce(false)
    await expect(send('GET', '/me')).rejects.toBeInstanceOf(ApiError)
    expect((unauthorized.mock.calls[0][0] as ApiError).code).toBeUndefined()
  })

  it('never asks for requests that must not (auth: false), nor twice', async () => {
    fetchMock.mockResolvedValue(json(401, { detail: 'no', code: 'unauthenticated' }))
    await expect(send('POST', '/auth/login', { body: {}, auth: false })).rejects.toMatchObject({ status: 401 })
    expect(unauthorized).not.toHaveBeenCalled()
    unauthorized.mockResolvedValue(true)
    await expect(send('GET', '/documents')).rejects.toMatchObject({ status: 401 })
    expect(unauthorized).toHaveBeenCalledTimes(1)
  })

  it('marks its own requests for the sign-in service, not those to the intake link', async () => {
    fetchMock.mockResolvedValue(json(200, {}))
    await send('GET', '/documents')
    await send('POST', 'https://in.example.com/i/CODE/capture', { auth: false })
    expect(fetchMock.mock.calls[0][1].headers['X-Requested-With']).toBe('XMLHttpRequest')
    expect(fetchMock.mock.calls[1][1].headers['X-Requested-With']).toBeUndefined()
  })

  it('sends the app language with the mark, also to the intake link (a CORS-safelisted value)', async () => {
    vi.stubGlobal('navigator', { languages: ['de-AT', 'fr-FR'], language: 'de-AT' })
    fetchMock.mockResolvedValue(json(200, {}))
    await send('GET', '/documents')
    await send('POST', 'https://in.example.com/i/CODE/capture', { auth: false })
    const own = fetchMock.mock.calls[0][1].headers, intake = fetchMock.mock.calls[1][1].headers
    expect(own['X-Requested-With']).toBe('XMLHttpRequest')
    expect(own['Accept-Language']).toMatch(/^en, en;q=0\.9, de-AT;q=0\.8, fr-FR;q=0\.7$/)
    expect(intake['Accept-Language']).toBe(own['Accept-Language'])
    expect(intake['Accept-Language']).toMatch(/^[0-9A-Za-z *,\-.;=]+$/)
    vi.unstubAllGlobals()
    vi.stubGlobal('fetch', fetchMock)
  })

  it('reports a missing answer as offline', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    await expect(send('GET', '/documents')).rejects.toBeInstanceOf(NetworkError)
    expect(reachable).toHaveBeenCalledWith(false)
  })
})
