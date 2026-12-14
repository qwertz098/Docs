// Sharing from the phone's share menu (Web Share Target, Android: Chrome, Edge, Samsung Internet). Imported by both
// service workers: the main app's (workbox `importScripts`, scope "/", action /share) and the intake app's
// (/i/<code>/sw.js, scope /i/<code>, action /i/<code>/share). The share never goes to the server from here: every
// shared file (or shared text/link as a note) becomes an entry of the waiting queue in IndexedDB – the same database,
// store and format as src/capture/queue.ts – and the app opens with `?shared=<n>`. The app sends it the normal way
// (all checks apply) only after the person said so in a short dialog (closing it keeps the share unsent in the list
// of waiting scans), and in the main app only under the owner's account.
// Owner: the person last signed in on this device (queue.ts keeps it in the store `meta`, also after signing out, so a
// share made then stays that person's – fourth review); nobody ever known: no owner, and the next person who signs in
// is asked whether it is theirs. If anything here fails, the share goes to the server as it came (main app: /share,
// intake port: /i/<code>/share), so it is not lost either.
// Fourth review: only a navigation is a share (the share menu opens the action as one; Sec-Fetch-Site none or
// same-origin where the browser tells it); every entry records where it came from (an app, or a page that hid itself)
// and the dialog says so. Files of a type Docs does not take (share-accept.json) or larger than its limit (meta
// `limits`, from the app) are marked `refused` here already: the dialog only offers to delete them.
;(() => {
  const DB = 'docs-capture', VERSION = 3, STORE = 'queue', DRAFT = 'draft', META = 'meta'
  const INTAKE = /^\/i\/[A-Za-z0-9_-]{20,64}$/
  // eslint-disable-next-line no-control-regex -- control characters are exactly what is removed from file names
  const UNSAFE = /[\x00-\x1f\x7f/\\:*?"<>|]+/g

  /** File name of a note from shared text (same rule as backend/app/sharing.py). */
  function noteName(title, text, url) {
    const first = (text || '').split(/\r?\n/).find(l => l.trim()) || ''
    const base = ((title || '').trim() || first.trim() || (url || '').trim()).replace(UNSAFE, ' ').replace(/^[ .]+|[ .]+$/g, '').slice(0, 80).replace(/^[ .]+|[ .]+$/g, '')
    return `${base || 'Note'}.txt`
  }

  /** Shared text and link as a note file, or null when nothing was shared; a link already in the text is not repeated. */
  function note(title, text, url) {
    text = (text || '').trim(); url = (url || '').trim()
    const parts = [text, url && !text.includes(url) ? url : ''].filter(Boolean)
    if (!parts.length) return null
    const name = noteName(title, text, url)
    return { name, type: 'text/plain', blob: new Blob([parts.join('\n\n') + '\n'], { type: 'text/plain' }) }
  }

  const str = v => (typeof v === 'string' ? v : '')

  /** Why Docs would not take this file ('type', 'size') or '' – the same rule as src/capture/share-check.ts. */
  function check(name, type, size, accept, maxBytes) {
    if (maxBytes && size > maxBytes) return 'size'
    if (!accept || !accept.length) return ''
    const dot = (name || '').lastIndexOf('.')
    const ext = dot > 0 ? name.slice(dot).toLowerCase() : ''
    const mime = (type || '').toLowerCase().split(';')[0].trim()
    return (ext && accept.includes(ext)) || (mime && mime !== 'application/octet-stream' && accept.includes(mime)) ? '' : 'type'
  }

  /** Where a share came from: an Android app (android-app://<package>), or unknown (no referrer). */
  function origin(referrer) {
    const m = /^android-app:\/\/([\w.]+)/.exec(referrer || '')
    return m ? m[1] : ''
  }

  /** The queue entries for one share: one per file (each becomes a document of its own); text or a link only when no
   *  file came with it (with files it is not stored). `ask`: not sent before the person says so in the app. */
  function entries(form, { owner, ask, now, newId, accept, maxBytes, from }) {
    const title = str(form.get('title')).trim(), text = str(form.get('text')), url = str(form.get('url'))
    const files = form.getAll('files').filter(f => typeof f === 'object' && f && (f.size > 0 || f.name))
      .map(f => ({ name: f.name || 'shared', type: f.type || 'application/octet-stream', blob: f }))
    const n = files.length ? null : note(title, text, url)
    const list = n ? [n] : files
    const group = newId()
    return list.map(f => {
      const refused = n ? '' : check(f.name, f.type, f.blob.size || 0, accept, maxBytes)
      return {
        id: newId(), title: list.length === 1 ? title : '', tags: '', keepMetadata: true, images: [], created: now,
        ...(owner ? { owner } : {}),
        share: { name: f.name, type: f.type, blob: f.blob, group, ...(ask ? { ask: true } : {}), ...(n ? { note: true } : {}),
          ...(refused ? { refused } : {}), from: from || '' },
      }
    })
  }

  function open() {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(DB, VERSION)
      req.onupgradeneeded = () => {
        const db = req.result
        if (!db.objectStoreNames.contains(STORE)) db.createObjectStore(STORE, { keyPath: 'id' })
        if (!db.objectStoreNames.contains(DRAFT)) db.createObjectStore(DRAFT)
        if (!db.objectStoreNames.contains(META)) db.createObjectStore(META)
      }
      req.onsuccess = () => resolve(req.result)
      req.onerror = () => reject(req.error)
      req.onblocked = () => reject(new Error('blocked'))
    })
  }

  const done = r => new Promise((resolve, reject) => { r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error) })

  async function acceptList() {
    try {
      const r = await fetch('/share-accept.json', { credentials: 'omit' })
      return r.ok ? await r.json() : null
    } catch { return null }
  }

  async function take(request, scope) {
    const copy = request.clone()
    try {
      const form = await request.formData()
      const db = await open()
      try {
        const intake = INTAKE.test(scope)
        const meta = db.transaction(META, 'readonly').objectStore(META)
        // the intake app belongs to one link, one person: no owner there
        const owner = intake ? undefined : await done(meta.get('owner'))
        const limits = await done(db.transaction(META, 'readonly').objectStore(META).get('limits')).catch(() => null)
        const accept = await acceptList()
        const list = entries(form, { owner: owner || undefined, ask: true, now: Date.now(), newId: () => crypto.randomUUID(), accept,
          maxBytes: limits && limits.max_mb ? limits.max_mb * 1024 * 1024 : 0, from: origin(request.referrer) })
        if (!list.length) return Response.redirect(new URL(`${scope}${intake ? '' : '/'}`, self.location.origin).href, 303)
        await new Promise((resolve, reject) => {
          const tx = db.transaction(STORE, 'readwrite')
          list.forEach(p => tx.objectStore(STORE).put(p))
          tx.oncomplete = resolve
          tx.onerror = () => reject(tx.error)
          tx.onabort = () => reject(tx.error)
        })
        return Response.redirect(new URL(`${scope}${intake ? '' : '/'}?shared=${list.length}`, self.location.origin).href, 303)
      } finally { db.close() }
    } catch {
      return fetch(copy)  // the server's fallback takes it
    }
  }

  /** Is this request a share from the share menu? Only a navigation, never from another web site. */
  function isShare(req) {
    if (req.mode !== 'navigate') return false
    const site = req.headers.get('sec-fetch-site')
    if (site && site !== 'none' && site !== 'same-origin') return false
    // The share menu opens the action without a web page as referrer (none, or android-app://…). A form on another
    // web site that posts here is not a share: it goes to the server, which stores nothing without the person's
    // session (SameSite cookie, S3). A page that hides its referrer still reaches the dialog, which says that the
    // share came from another app or a page and names the files.
    return !(/^https?:/.test(req.referrer) && new URL(req.referrer).origin !== self.location.origin)
  }

  self.docsShare = { noteName, note, entries, check, origin, isShare }
  self.addEventListener('fetch', event => {
    const req = event.request
    if (req.method !== 'POST') return
    const url = new URL(req.url)
    const scope = new URL(self.registration.scope).pathname.replace(/\/+$/, '')
    if (url.origin !== self.location.origin || url.pathname !== `${scope}/share`) return
    if (!isShare(req)) return
    event.respondWith(take(req, scope))
  })
})()
