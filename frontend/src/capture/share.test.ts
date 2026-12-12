// Shares from the phone's share menu: what the service worker puts into the waiting queue (public/share-sw.js), who
// may send it (owner, unclaimed, the share dialog) and how it goes up (the normal upload path).
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, NetworkError } from '../lib/http'
import shareSw from '../../public/share-sw.js?raw'
import accept from '../../share-accept.json'
import { shareCheck } from './share-check'

const sendMock = vi.fn()
vi.mock('../lib/http', async orig => ({ ...(await orig<typeof import('../lib/http')>()), send: (...a: unknown[]) => sendMock(...a) }))

const q = await import('./queue')
type Pending = import('./queue').Pending

// The service worker's share handler, loaded the way the browser does (a classic script on `self`).
type Share = {
  noteName: (title?: string, text?: string, url?: string) => string
  entries: (form: FormData, o: { owner?: string; ask: boolean; now: number; newId: () => string; accept?: string[] | null; maxBytes?: number; from?: string }) => Pending[]
  check: (name: string, type: string, size: number, accept: string[] | null, maxBytes: number) => string
  origin: (referrer: string) => string
  isShare: (req: { mode: string; referrer: string; headers: Headers }) => boolean
}
const fakeSelf: { docsShare?: Share; addEventListener: ReturnType<typeof vi.fn>; location: { origin: string } } = { addEventListener: vi.fn(), location: { origin: 'https://docs.example' } }
new Function('self', shareSw)(fakeSelf)
const sw = fakeSelf.docsShare!
let n = 0
const newId = () => `id${++n}`

const shared = (over: Partial<Pending> = {}, share: Partial<NonNullable<Pending['share']>> = {}): Pending => ({
  id: 's1', title: '', tags: '', keepMetadata: true, images: [], created: 1,
  share: { name: 'bill.pdf', type: 'application/pdf', blob: new Blob(['%PDF']), group: 'g', ...share }, ...over,
})
const answer = (body: unknown, status = 200) => ({ status, json: async () => body })

describe('the service worker takes a share into the queue', () => {
  it('makes one entry per file, for the person last signed in, waiting for the dialog', () => {
    const f = new FormData()
    f.append('title', 'From the bank')
    f.append('files', new File(['%PDF-1'], 'a.pdf', { type: 'application/pdf' }))
    f.append('files', new File(['img'], 'b.jpg', { type: 'image/jpeg' }))
    const list = sw.entries(f, { owner: 'anna', ask: true, now: 5, newId })
    expect(list).toHaveLength(2)
    expect(list.map(p => p.share?.name)).toEqual(['a.pdf', 'b.jpg'])
    expect(list.every(p => p.owner === 'anna' && p.share?.ask && p.share.group === list[0].share?.group && p.created === 5)).toBe(true)
    expect(list[0].title).toBe('')  // a title only fits a single file
    expect(list[0].pdf).toBeUndefined()
  })

  it('leaves the owner open when nobody is known on the device', () => {
    const f = new FormData()
    f.append('files', new File(['x'], 'x.png', { type: 'image/png' }))
    const [p] = sw.entries(f, { owner: undefined, ask: true, now: 1, newId })
    expect('owner' in p).toBe(false)
    expect(p.title).toBe('')
  })

  it('turns shared text and a link into a note, without repeating the link', async () => {
    const f = new FormData()
    f.append('title', 'Tarif: neu/2027')
    f.append('text', 'Look at this https://example.org/t')
    f.append('url', 'https://example.org/t')
    const [p] = sw.entries(f, { owner: 'anna', ask: true, now: 1, newId })
    expect(p.share?.note).toBe(true)
    expect(p.share?.name).toBe('Tarif  neu 2027.txt')
    expect(p.title).toBe('Tarif: neu/2027')
    expect(await p.share?.blob.text()).toBe('Look at this https://example.org/t\n')
  })

  it('stores text only when no file came with it', () => {
    const f = new FormData()
    f.append('text', 'subject line')
    f.append('files', new File(['%PDF'], 'a.pdf', { type: 'application/pdf' }))
    const list = sw.entries(f, { owner: 'anna', ask: true, now: 1, newId })
    expect(list).toHaveLength(1)
    expect(list[0].share?.name).toBe('a.pdf')
    expect(sw.entries(new FormData(), { owner: 'anna', ask: true, now: 1, newId })).toEqual([])
  })

  it('names notes like the server does (backend/app/sharing.py)', () => {
    expect(sw.noteName('', '\n  first line\nsecond', '')).toBe('first line.txt')
    expect(sw.noteName('', '', 'https://a.b/c')).toBe('https a.b c.txt')
    expect(sw.noteName('...', '', '')).toBe('Note.txt')
    expect(sw.noteName('x'.repeat(100))).toBe(`${'x'.repeat(80)}.txt`)
  })

  it('marks every share as not to be sent before the person says so', () => {
    const f = new FormData()
    f.append('files', new File(['x'], 'x.pdf', { type: 'application/pdf' }))
    expect(sw.entries(f, { ask: true, now: 1, newId })[0].share?.ask).toBe(true)
    expect(shareSw).toMatch(/entries\(form, \{ owner: owner \|\| undefined, ask: true,/)  // in both apps
  })
})

describe('who may send a share', () => {
  it('sends one’s own share only after the dialog, never another person’s', () => {
    expect(q.sendable(shared({ owner: 'a' }, { ask: true }), 'a', false)).toBe(false)
    expect(q.sendable(shared({ owner: 'a' }), 'a', false)).toBe(true)
    expect(q.sendable(shared({ owner: 'a' }), 'b', false)).toBe(false)
    expect(q.sendable(shared({ owner: 'a' }), null, false)).toBe(false)
    expect(q.sendable(shared(), 'a', false)).toBe(false)  // unclaimed: only after the question
    expect(q.sendable(shared({}, { ask: true }), null, true)).toBe(false)  // intake app: also only after "Send"
    expect(q.sendable(shared(), null, true)).toBe(true)  // intake app: one link, one person
  })
  it('offers an unclaimed share to whoever signs in, unless they said it is not theirs', () => {
    expect(q.claimable(shared(), 'a')).toBe(true)
    expect(q.claimable(shared({}, { declined: ['a'] }), 'a')).toBe(false)
    expect(q.claimable(shared({}, { declined: ['a'] }), 'b')).toBe(true)
    expect(q.claimable(shared({ owner: 'a' }), 'b')).toBe(false)
    expect(q.claimable(shared(), null)).toBe(false)
    expect(q.claimable({ ...shared(), share: undefined, pdf: new Blob(['%PDF']) }, 'a')).toBe(false)  // an old scan without owner is not offered
  })
  it('asks only the owner about their shares, and not again once the dialog was closed', () => {
    expect(q.asking(shared({ owner: 'a' }, { ask: true }), 'a', false)).toBe(true)
    expect(q.asking(shared({ owner: 'a' }, { ask: true }), 'b', false)).toBe(false)
    expect(q.asking(shared({ owner: 'a' }), 'a', false)).toBe(false)
    expect(q.asking(shared({}, { ask: true }), 'a', false)).toBe(false)
    expect(q.asking(shared({ owner: 'a' }, { ask: true, later: true }), 'a', false)).toBe(false)
    expect(q.asking(shared({}, { ask: true }), null, true)).toBe(true)  // intake app
  })
  it('closing the dialog keeps a share unsent; only "Send" releases it', () => {
    const kept = q.postpone(shared({ owner: 'a' }, { ask: true }))
    expect(kept.share?.later).toBe(true)
    expect(q.sendable(kept, 'a', false)).toBe(false)
    expect(q.sendable(kept, null, true)).toBe(false)
    const sent = q.release(kept, { title: 'Bill', tags: 'Tax' })
    expect([sent.share?.ask, sent.share?.later, sent.title, sent.tags]).toEqual([false, false, 'Bill', 'Tax'])
    expect(q.sendable(sent, 'a', false)).toBe(true)
    expect(q.sendable(q.release(shared({}, { ask: true })), 'a', false)).toBe(false)  // unclaimed: still only after the question
  })
  it('shows unclaimed shares, not another person’s', () => {
    expect(q.visible(shared(), 'a', false)).toBe(true)
    expect(q.visible(shared({ owner: 'b' }), 'a', false)).toBe(false)
  })
})

describe('sending a share', () => {
  beforeEach(() => { sendMock.mockReset(); q.setTarget('/api/v1/capture'); q.setFallback(null) })

  it('goes the normal upload path with title, tags and space', async () => {
    sendMock.mockResolvedValueOnce(answer({ added: [{ id: 'd1' }], errors: [] }))
    expect(await q.send(shared({ owner: 'a', title: 'Bill', tags: 'Tax, Car', space: 'sp2' }))).toBe('stored')
    const [method, url, opts] = sendMock.mock.calls[0]
    expect([method, url, opts.auth]).toEqual(['POST', '/api/v1/documents/upload', true])
    const f = opts.form as FormData
    expect((f.get('files') as File).name).toBe('bill.pdf')
    expect([f.get('title'), f.get('tags'), f.get('space_id')]).toEqual(['Bill', 'Tax, Car', 'sp2'])
  })

  it('counts quarantine and "already there" as taken, a refusal as an error that stays', async () => {
    sendMock.mockResolvedValueOnce(answer({ added: [], errors: [{ status: 202, code: 'quarantined', message: 'held' }] }))
    expect(await q.send(shared({ owner: 'a' }))).toBe('quarantined')
    sendMock.mockResolvedValueOnce(answer({ added: [], errors: [{ status: 409, message: 'already stored' }] }))
    expect(await q.send(shared({ owner: 'a' }))).toBe('stored')
    sendMock.mockResolvedValueOnce(answer({ added: [], errors: [{ status: 422, code: 'rejected', message: 'program' }] }))
    const e = await q.send(shared({ owner: 'a' })).catch(x => x)
    expect(e).toBeInstanceOf(ApiError)
    expect([e.status, e.message, q.permanent(e.status)]).toEqual([422, 'program', true])
  })

  it('waits for Docs itself: not over the intake link from the app', async () => {
    q.setFallback('https://in.example.com/i/CODE/capture')
    sendMock.mockRejectedValueOnce(new NetworkError('offline'))
    await expect(q.send(shared({ owner: 'a' }))).rejects.toBeInstanceOf(NetworkError)
    expect(sendMock).toHaveBeenCalledTimes(1)
    q.setFallback(null)
  })

  it('in the intake app goes to the intake link’s upload, without tags or space', async () => {
    q.setTarget('/i/CODE/capture')
    sendMock.mockResolvedValueOnce(answer({ accepted: 1, errors: [] }))
    expect(await q.send(shared({ title: 'Bill', tags: 'x', space: 'sp' }))).toBe('stored')
    const [, url, opts] = sendMock.mock.calls[0]
    expect([url, opts.auth]).toEqual(['/i/CODE', false])
    const f = opts.form as FormData
    expect([f.get('title'), f.get('tags'), f.get('space_id')]).toEqual(['Bill', null, null])
  })
})

describe('fourth review F2: only a share from the share menu, and what Docs would not take', () => {
  const req = (mode: string, referrer = '', site?: string) => ({ mode, referrer, headers: new Headers(site ? { 'sec-fetch-site': site } : {}) })
  it('takes only navigations, never a form of another site or a fetch', () => {
    expect(sw.isShare(req('navigate'))).toBe(true)                                  // the share menu (no referrer)
    expect(sw.isShare(req('navigate', 'android-app://com.google.android.gm/'))).toBe(true)
    expect(sw.isShare(req('navigate', '', 'none'))).toBe(true)
    expect(sw.isShare(req('navigate', '', 'same-origin'))).toBe(true)
    expect(sw.isShare(req('navigate', '', 'cross-site'))).toBe(false)              // a foreign page, referrer hidden
    expect(sw.isShare(req('navigate', '', 'same-site'))).toBe(false)
    expect(sw.isShare(req('navigate', 'https://evil.example/form'))).toBe(false)
    expect(sw.isShare(req('cors'))).toBe(false)                                     // fetch() of a page
    expect(sw.isShare(req('no-cors'))).toBe(false)
  })
  it('records where a share came from for the dialog', () => {
    expect(sw.origin('android-app://com.whatsapp/')).toBe('com.whatsapp')
    expect(sw.origin('')).toBe('')
    const f = new FormData()
    f.append('files', new File(['%PDF'], 'a.pdf', { type: 'application/pdf' }))
    expect(sw.entries(f, { ask: true, now: 1, newId, from: 'com.whatsapp' })[0].share?.from).toBe('com.whatsapp')
  })
  it('marks files Docs would not take, by type and size, the same way as the app', () => {
    const f = new FormData()
    f.append('files', new File(['MZ'], 'setup.exe', { type: 'application/x-msdownload' }))
    f.append('files', new File(['x'.repeat(2048)], 'big.pdf', { type: 'application/pdf' }))
    f.append('files', new File(['%PDF'], 'ok.pdf', { type: 'application/pdf' }))
    const list = sw.entries(f, { ask: true, now: 1, newId, accept, maxBytes: 1024 })
    expect(list.map(p => p.share?.refused ?? '')).toEqual(['type', 'size', ''])
    const cases: [string, string, number][] = [['a.PDF', '', 10], ['x.exe', 'application/octet-stream', 10], ['photo', 'image/jpeg', 10], ['noext', 'application/octet-stream', 10],
      ['scan.heic', 'image/heic', 10], ['macro.docm', 'application/vnd.ms-word.document.macroEnabled.12', 10], ['big.png', 'image/png', 5000], ['x.txt', 'text/plain; charset=utf-8', 1]]
    for (const [name, type, size] of cases) expect(sw.check(name, type, size, accept, 4096), name).toBe(shareCheck(name, type, size, 4096))
    expect(shareCheck('x.exe', '', 1, 0)).toBe('type')
    expect(shareCheck('x.pdf', '', 10 * 1024 * 1024 + 1, 10 * 1024 * 1024)).toBe('size')
    expect(sw.check('x.exe', '', 1, null, 0)).toBe('')  // no list (offline): the dialog and the server check
  })
  it('never sends a refused share', () => {
    expect(q.sendable(shared({ owner: 'anna' }, { refused: 'type' }), 'anna', false)).toBe(false)
    expect(q.sendable(shared({ owner: 'anna' }), 'anna', false)).toBe(true)
  })
})
