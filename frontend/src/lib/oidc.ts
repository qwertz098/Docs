// The browser's side of the sign-in with OpenID Connect (backend/app/oidc.py): where the button leads, and what the way
// back reports in the address (`?signin_error=<code>`).
const PARAM = 'signin_error'

/** The page to come back to, without an error reported before. */
export function appPath(at: Pick<Location, 'pathname' | 'search'> = location): string {
  const q = new URLSearchParams(at.search)
  q.delete(PARAM)
  const rest = q.toString()
  return at.pathname + (rest ? `?${rest}` : '')
}

export const oidcStart = (to: string) => `/api/v1/auth/oidc/start?to=${encodeURIComponent(to)}`

/** The code the way back reported; the address is cleaned, so a reload does not show it again. */
export function takeSignInError(): string | null {
  const code = new URLSearchParams(location.search).get(PARAM)
  if (code) history.replaceState(history.state, '', appPath() + location.hash)
  return code
}
