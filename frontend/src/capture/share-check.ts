// Would Docs take a shared file? The same rule as `check` in public/share-sw.js (share.test.ts keeps both equal): its
// type must be one of share-accept.json (by extension, or by media type other than application/octet-stream), and it
// must not be larger than the upload limit. The server checks again anyway; this only spares sending what it refuses.
import accept from '../../share-accept.json'

export type Refusal = '' | 'type' | 'size'

export function shareCheck(name: string, type: string, size: number, maxBytes: number, list: string[] = accept): Refusal {
  if (maxBytes && size > maxBytes) return 'size'
  if (!list.length) return ''
  const dot = name.lastIndexOf('.')
  const ext = dot > 0 ? name.slice(dot).toLowerCase() : ''
  const mime = (type || '').toLowerCase().split(';')[0].trim()
  return (ext && list.includes(ext)) || (mime && mime !== 'application/octet-stream' && list.includes(mime)) ? '' : 'type'
}
