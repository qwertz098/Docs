// The desktop app asks to be connected by opening /settings#device_key=…&device_name=… (fourth review: the key in the
// fragment, never in a server log, a proxy or a Referer). Older desktop apps used the query; both are read.
export function pairingRequest(hash: string, search: URLSearchParams): { key: string; name: string } | null {
  const frag = new URLSearchParams(hash.replace(/^#/, ''))
  const from = frag.has('device_key') ? frag : search.has('device_key') ? search : null
  if (!from) return null
  return { key: (from.get('device_key') ?? '').toLowerCase(), name: (from.get('device_name') ?? '').slice(0, 80) || 'Desktop' }
}

/** The desktop app asks for the read scope (archive as a drive) of an already connected device: /settings#device_read=<id>. */
export function readRequest(hash: string): string | null {
  const id = new URLSearchParams(hash.replace(/^#/, '')).get('device_read') ?? ''
  return /^[0-9a-f-]{36}$/i.test(id) ? id.toLowerCase() : null
}
