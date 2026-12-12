import { describe, expect, it, vi } from 'vitest'
import { reauth, samePerson, viaService } from './session'

describe('who answers an expired sign-in', () => {
  it('leaves for the sign-in service when it answered or was used last', () => {
    expect(viaService(401, undefined, null)).toBe(true)  // no Docs code: Authelia answered
    expect(viaService(401, 'session_revoked', null)).toBe(true)
    expect(viaService(401, 'unauthenticated', 'proxy')).toBe(true)
    expect(viaService(401, 'unauthenticated', 'session')).toBe(false)  // Docs' own login card
    expect(viaService(403, undefined, 'proxy')).toBe(false)
  })

  it('goes at most once a minute, to the logout first for an ended session', () => {
    const assign = vi.fn()
    const store = new Map<string, string>()
    vi.stubGlobal('location', { pathname: '/documents', search: '?q=x', assign })
    vi.stubGlobal('sessionStorage', { getItem: (k: string) => store.get(k) ?? null, setItem: (k: string, v: string) => store.set(k, v) })
    expect(reauth(undefined, 1_000_000)).toBe(true)
    expect(assign).toHaveBeenLastCalledWith('/api/v1/auth/return?to=%2Fdocuments%3Fq%3Dx')
    expect(reauth(undefined, 1_030_000)).toBe(false)  // a loop ends on the login card
    expect(reauth({ code: 'session_revoked', body: { redirect: 'https://auth.example.com/logout' } }, 1_100_000)).toBe(true)
    expect(assign).toHaveBeenLastCalledWith('https://auth.example.com/logout')
    vi.unstubAllGlobals()
  })

  it('repeats waiting requests only for the same person', () => {
    expect(samePerson('a', 'a')).toBe(true)
    expect(samePerson(undefined, 'a')).toBe(true)
    expect(samePerson('a', 'b')).toBe(false)
  })
})
