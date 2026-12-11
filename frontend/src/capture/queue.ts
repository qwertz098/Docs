// Offline queue: captures wait in IndexedDB until the network is back.
export type Pending = { id: string; title: string; tags: string; keepMetadata: boolean; pdf: Blob; images: { name: string; blob: Blob }[]; created: number }

const DB = 'docs-capture', STORE = 'queue'

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 1)
    req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: 'id' })
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

async function tx<T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open()
  return new Promise((resolve, reject) => {
    const r = fn(db.transaction(STORE, mode).objectStore(STORE))
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error)
  })
}

export const enqueue = (p: Pending) => tx('readwrite', s => s.put(p))
export const pending = () => tx<Pending[]>('readonly', s => s.getAll() as IDBRequest<Pending[]>)
export const remove = (id: string) => tx('readwrite', s => s.delete(id))

/** Where scans go: the app's own API, or the intake port (intake app sets it to /i/<code>/capture). */
let target = '/api/v1/capture'
export const setTarget = (url: string) => { target = url }
/** When Docs cannot be reached (VPN off, no network to home), scans go to the personal intake link instead. */
let fallback: string | null = null
export const setFallback = (url: string | null) => { fallback = url }

export async function send(p: Pending): Promise<Response> {
  try {
    return await post(target, p)
  } catch (e) {
    if (!fallback) throw e
    return post(fallback, p)
  }
}

async function post(url: string, p: Pending): Promise<Response> {
  const form = new FormData()
  form.append('pdf', p.pdf, `${p.title || 'scan'}.pdf`)
  p.images.forEach(i => form.append('images', i.blob, i.name))
  if (p.title) form.append('title', p.title)
  if (p.tags) form.append('tags', p.tags)
  form.append('keep_metadata', String(p.keepMetadata))
  return fetch(url, { method: 'POST', body: form })
}

/** Try to send everything waiting; returns how many went up. */
export async function flush(): Promise<number> {
  let n = 0
  for (const p of await pending()) {
    try {
      const r = await send(p)
      if (r.ok || r.status === 409 || r.status === 422) { await remove(p.id); n++ }
    } catch { break }
  }
  return n
}
