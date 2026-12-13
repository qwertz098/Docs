// The one HTTP client of the app. Every request to Docs goes through here, so the answers are handled the same way
// everywhere: errors carry the server's `detail` and `code`, an expired session (401) shows the sign-in over the
// current page and then repeats the request, a forced password change (403 password_change_required) shows that
// screen and repeats, and a failed connection marks the app offline (banner) without throwing the page away.
import { getLang, t, tMaybe } from '../i18n'

export class ApiError extends Error {
  status: number
  code?: string
  body: Record<string, unknown>
  /** Seconds from a Retry-After header (429). */
  retryAfter?: number
  constructor(status: number, detail: string, body: Record<string, unknown> = {}, retryAfter?: number) {
    super(detail)
    this.status = status
    this.retryAfter = retryAfter
    this.code = typeof body.code === 'string' ? body.code : undefined
    this.body = body
  }
}

/** No answer at all (no network, VPN off, server down). */
export class NetworkError extends Error {}

type Handlers = {
  /** Session missing or expired: show the sign-in (or leave for the sign-in service); resolves true once signed in
   *  again as the same person, false when the request must not be repeated. */
  unauthorized?: (err: ApiError) => Promise<boolean>
  /** The person has to set a new password first; resolves true once done. */
  passwordChange?: () => Promise<boolean>
  /** Reachability changed (true = no answer from Docs). */
  reachable?: (ok: boolean) => void
}
const handlers: Handlers = {}
export function setHttpHandlers(h: Handlers) { Object.assign(handlers, h) }

// While the page is being closed, waiting steps still have to reach the server: keepalive requests survive that.
let keepaliveAll = false
export function setKeepalive(on: boolean) { keepaliveAll = on }

export type Opts = {
  body?: unknown
  form?: FormData
  query?: Record<string, unknown>
  signal?: AbortSignal
  keepalive?: boolean
  /** false: no sign-in prompt on 401 (the sign-in itself, the first probe, the intake). */
  auth?: boolean
  headers?: Record<string, string>
}

/** "/documents" → "/api/v1/documents"; absolute URLs, "/api/…" and the intake's "/i/…" stay as they are. */
export const apiUrl = (path: string) => (/^(https?:|\/api\/|\/i\/)/.test(path) ? path : `/api/v1${path}`)

function withQuery(url: string, query?: Record<string, unknown>): string {
  if (!query) return url
  const u = new URL(url, location.href)
  for (const [k, v] of Object.entries(query)) {
    if (v === undefined || v === null || v === '' || v === false) continue
    // a list of objects (field_filters): each as JSON text, as the server reads it
    if (Array.isArray(v)) v.forEach(x => u.searchParams.append(k, typeof x === 'object' && x !== null ? JSON.stringify(x) : String(x)))
    else u.searchParams.set(k, String(v))
  }
  return u.origin === location.origin ? u.pathname + u.search : u.href
}

async function errorOf(r: Response): Promise<ApiError> {
  let body: Record<string, unknown> = {}
  try { body = await r.clone().json() } catch { /* not JSON */ }
  const d = body.detail
  const detail = typeof d === 'string' && d ? d : Array.isArray(d) ? d.map(x => (x as { msg?: string }).msg ?? JSON.stringify(x)).join('; ') : r.statusText || t('httpError', r.status)
  const ra = Number(r.headers.get('Retry-After'))
  return new ApiError(r.status, detail, body, Number.isFinite(ra) && ra > 0 ? ra : undefined)
}

/** The app's language for texts the server makes, with the browser's region when it is the same language (de-AT:
 * the server takes the country from it, e.g. for the tax year), then the browser's own list. */
function acceptLanguage(): string {
  const app = getLang()
  const own = typeof navigator !== 'undefined' ? [...(navigator.languages ?? [navigator.language])].filter(Boolean) : []
  const first = own.find(l => l.toLowerCase().split('-')[0] === app) ?? app
  // English next: the server writes English and German, and English reads better than the browser's other languages
  return [first, 'en;q=0.9', ...own.filter(l => l !== first).slice(0, 3).map((l, i) => `${l};q=${(0.8 - i * 0.1).toFixed(1)}`)].join(', ')
}

/** The raw response of a successful request; throws ApiError (with detail and code) or NetworkError. */
export async function send(method: string, path: string, opts: Opts = {}, retried = false): Promise<Response> {
  const headers: Record<string, string> = { 'Accept-Language': acceptLanguage(), ...(opts.headers ?? {}) }
  // Marks requests of the app (not navigations): a sign-in service in front answers them 401 instead of redirecting
  // to its portal, which fetch cannot follow (M3). Same origin only: elsewhere (the intake link) it would need CORS.
  if (!/^https?:/.test(path)) headers['X-Requested-With'] ??= 'XMLHttpRequest'
  let body: BodyInit | undefined
  if (opts.form) body = opts.form
  else if (opts.body !== undefined) { body = JSON.stringify(opts.body); headers['Content-Type'] = 'application/json' }
  let r: Response
  try {
    r = await fetch(withQuery(apiUrl(path), opts.query), { method, headers, body, signal: opts.signal, keepalive: opts.keepalive ?? keepaliveAll, credentials: 'same-origin' })
  } catch (e) {
    if ((e as Error).name === 'AbortError') throw e
    handlers.reachable?.(false)
    throw new NetworkError(t('networkError'))
  }
  handlers.reachable?.(true)
  if (r.ok) return r
  const err = await errorOf(r)
  if (!retried && opts.auth !== false) {
    if (r.status === 401 && handlers.unauthorized && (await handlers.unauthorized(err))) return send(method, path, opts, true)
    if (r.status === 403 && err.code === 'password_change_required' && handlers.passwordChange && (await handlers.passwordChange())) return send(method, path, opts, true)
  }
  throw err
}

/** JSON answer (undefined for 204). */
export async function json<T>(method: string, path: string, opts: Opts = {}): Promise<T> {
  const r = await send(method, path, opts)
  if (r.status === 204) return undefined as T
  const text = await r.text()
  return (text ? JSON.parse(text) : undefined) as T
}

export const http = {
  get: <T>(path: string, query?: Record<string, unknown>, opts: Opts = {}) => json<T>('GET', path, { ...opts, query }),
  post: <T>(path: string, body?: unknown, opts: Opts = {}) => json<T>('POST', path, { ...opts, body }),
  put: <T>(path: string, body?: unknown, opts: Opts = {}) => json<T>('PUT', path, { ...opts, body }),
  patch: <T>(path: string, body?: unknown, opts: Opts = {}) => json<T>('PATCH', path, { ...opts, body }),
  del: <T>(path: string, opts: Opts = {}) => json<T>('DELETE', path, opts),
  form: <T>(path: string, form: FormData, opts: Opts = {}) => json<T>('POST', path, { ...opts, form }),
}

/** A readable sentence for any error: the server's detail, the network, or the message. */
export function errorText(e: unknown): string {
  // known errors of other services (Microsoft 365 …) in the reader's language; the server's own words stay as details
  if (e instanceof ApiError && e.code) return tMaybe(`errCode_${e.code}`) ?? e.message
  if (e instanceof ApiError || e instanceof NetworkError) return e.message
  if (e instanceof Error) return e.message
  return String(e)
}

/** What another service said exactly (Microsoft's text with its trace ids): shown folded away under "Details". */
export function errorDetails(e: unknown): string | undefined {
  return e instanceof ApiError && typeof e.body.details === 'string' && e.body.details ? e.body.details : undefined
}

/** Save a response (or blob) as a file: the browser's download. */
export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 10000)
}

/** The file name from Content-Disposition (filename* first), else the fallback. */
export function filenameOf(r: Response, fallback: string): string {
  const cd = r.headers.get('Content-Disposition') ?? ''
  const star = cd.match(/filename\*=UTF-8''([^;]+)/i)
  if (star) return decodeURIComponent(star[1])
  const plain = cd.match(/filename="?([^";]+)"?/i)
  return plain ? plain[1] : fallback
}
