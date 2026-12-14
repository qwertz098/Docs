// Whether an address leaves the own network: the same rule as the server's `ai.is_external` (S12 rest), so the
// warning in Administration › AI says what the server will do. Public host names and public IP addresses are external;
// localhost, names without a dot (compose services such as llm or ollama), .local/.lan/.home.arpa/.internal and
// addresses that are not global (private, loopback, link-local, shared, documentation, reserved, multicast) are not.

function v4(host: string): number[] | null {
  const m = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/)
  if (!m) return null
  const parts = m.slice(1).map(Number)
  return parts.every(n => n <= 255) ? parts : null
}

function internalV4([a, b, c]: number[]): boolean {
  return a === 0 || a === 10 || a === 127 || a >= 224 // this network, private, loopback, multicast and reserved
    || (a === 100 && b >= 64 && b <= 127) // shared address space (carrier-grade NAT)
    || (a === 169 && b === 254) || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168)
    || (a === 192 && b === 0 && (c === 0 || c === 2)) || (a === 198 && (b === 18 || b === 19)) // IETF, documentation, benchmarks
    || (a === 198 && b === 51 && c === 100) || (a === 203 && b === 0 && c === 113)
}

function internalV6(host: string): boolean {
  const h = host.toLowerCase()
  if (h === '::' || h === '::1') return true
  const mapped = h.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/)
  if (mapped) { const p = v4(mapped[1]); return !p || internalV4(p) }
  const hex = h.match(/^::ffff:([0-9a-f]{1,4}):([0-9a-f]{1,4})$/)
  if (hex) {
    const hi = parseInt(hex[1], 16), lo = parseInt(hex[2], 16)
    return internalV4([hi >> 8, hi & 255, lo >> 8, lo & 255])
  }
  const first = parseInt(h.split(':')[0] || '0', 16)
  // unique local fc00::/7, link-local fe80::/10, multicast ff00::/8, documentation 2001:db8::/32; global is 2000::/3
  return (first & 0xfe00) === 0xfc00 || (first & 0xffc0) === 0xfe80 || (first & 0xff00) === 0xff00
    || h.startsWith('2001:db8:') || (first & 0xe000) !== 0x2000
}

/** True for services outside the own network. The URL parser already reads numeric spellings (134744072, 0x7f.1). */
export function isExternal(url: string): boolean {
  let host: string
  try { host = new URL(url).hostname.toLowerCase() } catch { return false }
  if (!host) return false
  if (host.startsWith('[') && host.endsWith(']')) return !internalV6(host.slice(1, -1))
  const ip = v4(host)
  if (ip) return !internalV4(ip)
  if (host === 'localhost' || !host.includes('.') || /\.(local|lan|home\.arpa|internal)$/.test(host)) return false
  return true
}
