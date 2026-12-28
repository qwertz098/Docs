import { describe, expect, it } from 'vitest'
import { appPath, oidcStart } from './oidc'

describe('sign-in with OpenID Connect', () => {
  it('comes back to the same page, without an error reported before', () => {
    expect(appPath({ pathname: '/documents', search: '?q=a%26b&signin_error=oidc_expired' })).toBe('/documents?q=a%26b')
    expect(appPath({ pathname: '/', search: '?signin_error=oidc_failed' })).toBe('/')
  })
  it('keeps the page in one parameter', () => {
    expect(oidcStart('/documents?q=a&x=1')).toBe('/api/v1/auth/oidc/start?to=%2Fdocuments%3Fq%3Da%26x%3D1')
  })
})
