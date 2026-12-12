// Demo mode (VITE_DEMO=1): the whole API answered in the browser, with example documents, so the UI runs without a
// server (published as an Artifact). Nothing leaves the browser; data lives only in this tab.
type Tag = { id: string; name: string; kind: 'label' | 'status'; color: string; group: string | null; matching: string; match: string | null }
type Doc = Record<string, any> // eslint-disable-line @typescript-eslint/no-explicit-any

const uid = () => crypto.randomUUID()
const now = () => new Date().toISOString()
// Signed in with the app's own login; Authelia (managed by Docs) is on for access from outside.
const ME = { id: 'u-me', name: 'Kristian', login: 'kristian', is_admin: true, auth: 'local', via: 'session', auth_provider: 'authelia', auth_portal_url: 'https://auth.example.com', must_change_password: false, several_people: true,
  groups: ['Buchhaltung'], drop_folder: '/consume/personal/kristian' }
const SPACES = [
  { id: 's-me', name: 'Kristian', kind: 'personal', access: 'owner', members: [{ user_id: 'u-anna', name: 'Anna', access: 'read' }] },
  { id: 's-home', name: 'Haushalt', kind: 'entity', access: 'write', members: [{ user_id: 'u-me', name: 'Kristian', access: 'write' }, { user_id: 'u-anna', name: 'Anna', access: 'write' }] },
  { id: 's-firm', name: '2K technology', kind: 'entity', access: 'write', members: [{ user_id: 'u-me', name: 'Kristian', access: 'write' }], groups: [{ group_id: 'g-acc', name: 'Buchhaltung', access: 'write' }] },
  { id: 's-inbox', name: 'Shared inbox', kind: 'inbox', access: 'write', members: [] },
]
// Groups with access to spaces, and the shared inbox of the central scanner (its documents live in 's-inbox').
const GROUPS: Doc[] = [{ id: 'g-acc', name: 'Buchhaltung', description: 'Rechnungen und Belege der Firma', sync: false,
  members: [{ user_id: 'u-me', name: 'Kristian', login: 'kristian', active: true }], spaces: [{ space_id: 's-firm', name: '2K technology', kind: 'entity', access: 'write' }] }]
const scanSettings = { inbox_visibility: 'admins', personal_folders: true, shared_inbox_space_id: 's-inbox', personal_root: '/consume/personal' }
const inboxCfg: Doc = { domain: 'docs.example.com', require_sender: true, shared_addresses: ['eingang', 'inbox'], own: { 'u-me': ['kristian@example.org'] }, allowed: { 'u-me': ['@stadtwerke-hannover.de'] }, pending: {} }
// What Docs learned (Settings › Learned) and the secret mail-in address of the demo person.
let secret: Doc = { local: null, address: null, only: false }
const variants: Doc[] = [{ id: 1, variant: 'familie k', space_id: 's-me', name: 'Kristian', count: 2, sure: true }, { id: 2, variant: 'haushalt hannover', space_id: 's-home', name: 'Haushalt', count: 1, sure: false }]
const learnedEntries: Record<string, Doc[]> = {
  's-me': [{ key: 'correspondent:c-swh', kind: 'correspondent', id: 'c-swh', name: 'Stadtwerke Hannover', words: ['abschlag', 'zählernummer', 'kilowattstunden', 'grundversorgung'], documents: 3, used: 4, last_used: '2026-12-10T09:12:00+00:00', corrected: 0, forgotten: 0 },
    { key: 'tag:t-auto', kind: 'tag', id: 't-auto', name: 'Auto', words: ['kfz', 'fahrzeug', 'haftpflicht', 'teilkasko'], documents: 2, used: 1, last_used: '2026-12-08T17:40:00+00:00', corrected: 1, forgotten: 0 }],
}
const tags: Tag[] = [
  ['todo', 'status', '#A86400'], ['done', 'status', '#2E7D32'], ['important', 'status', '#C62828'], ['unpaid', 'status', '#C62828'], ['paid', 'status', '#1F6FD1'], ['tax', 'status', '#6A1B9A'], ['reply', 'status', '#00838F'],
  ['Auto', 'Bereich', '#2E7D32', 'kfz fahrzeug kennzeichen'], ['Haus', 'Bereich', '#1F6FD1', 'strom miete grundsteuer garage'], ['Versicherung', 'Bereich', '#A86400', 'versicherung police beitrag'],
  ['Bank', 'Bereich', '#6A1B9A', 'kontoauszug girokonto'], ['Gesundheit', 'Bereich', '#C62828', 'arzt rezept krankenkasse'],
].map(([name, g, color, match]) => ({ id: uid(), name: name!, kind: g === 'status' ? 'status' : 'label', group: g === 'status' ? null : g!, color: color!, matching: match ? 'any' : 'auto', match: match ?? null }))
const tag = (n: string) => tags.find(t => t.name === n)!
const views: Doc[] = [
  { id: 'v-todo', builtin: 'todo', name: 'To do', query: { todo: true }, position: 0 },
  { id: 'v-unpaid', builtin: 'unpaid', name: 'Unpaid', query: { tag: 'unpaid' }, position: 1 },
  { id: 'v-recent', builtin: 'recent', name: 'Recently filed', query: { status: 'filed' }, position: 2 },
  { id: 'v-tax-last', builtin: 'tax_last', name: 'Tax last year', query: { tag: 'tax' }, position: 3 },
  { id: 'v-tax', builtin: 'tax', name: 'Tax this year', query: { tag: 'tax' }, position: 4 },
  { id: 'v-auto', name: 'Auto', query: { tags: ['Auto'] }, position: 4 },
  { id: 'v-trash', builtin: 'trash', name: 'Trash', query: { trash: true }, position: 5 },
]
const proposals: Doc[] = []
const USERS: Doc[] = [{ id: 'u-me', name: 'Kristian', login: 'kristian', email: 'kristian@example.org', is_admin: true, active: true, has_password: true, must_change_password: false }, { id: 'u-anna', name: 'Anna', login: 'anna', email: 'anna@example.org', is_admin: false, active: true, has_password: true, must_change_password: false }]
const network: { allow_internal: string[]; from_env: string[] } = { allow_internal: ['nas.home.arpa'], from_env: [] }
let calendarCode = 'demo'
// Connected desktop apps (Settings › Desktop app)
const devices: Doc[] = [{ id: 'dev-1', name: 'Büro-PC', connected: true, code: null, created_at: '2026-12-02T09:12:00Z', last_used_at: '2026-12-11T08:40:00Z', expires_at: '2027-12-11T08:40:00Z', login: 'kristian', person: 'Kristian' }]
// other people's desktop apps (administrators see them, fourth review)
const otherDevices: Doc[] = [{ id: 'dev-2', name: 'Laptop Anna', connected: true, code: null, created_at: '2026-12-05T10:00:00Z', last_used_at: '2026-12-10T18:02:00Z', expires_at: '2027-12-10T18:02:00Z', login: 'anna', person: 'Anna' }]
const corrs = new Set<string>()
const workflows: Doc[] = [
  { id: 'wf-1', name: 'Rechnung erkennen', enabled: true, position: 0, trigger: { type: 'filed' }, conditions: [{ field: 'doc_type', op: 'is', value: 'invoice' }, { field: 'amount', op: 'set' }, { field: 'tag', op: 'has_not', value: 'paid' }], actions: [{ type: 'add_tags', tags: ['unpaid', 'todo'] }, { type: 'set_field', field: 'due_date', value: 'suggestion' }] },
  { id: 'wf-2', name: 'Erinnern vor Fälligkeit', enabled: true, position: 1, trigger: { type: 'date', field: 'due_date', days: 3, hour: 8 }, conditions: [{ field: 'tag', op: 'has', value: 'unpaid' }], actions: [{ type: 'notify', message: 'Diese Rechnung ist bald fällig oder überfällig.', channels: [] }] },
  { id: 'wf-3', name: 'Unbearbeitete Dokumente', enabled: false, position: 2, trigger: { type: 'schedule', every: 'weekly', weekday: 1, hour: 8 }, conditions: [{ field: 'status', op: 'is', value: 'inbox' }], actions: [{ type: 'notify', message: 'Diese Dokumente liegen noch auf dem Stapel.', channels: ['push'] }] },
  { id: 'wf-paid', name: 'Bezahlt', enabled: true, position: 3, trigger: { type: 'button' }, conditions: [{ field: 'tag', op: 'has', value: 'unpaid' }], actions: [{ type: 'remove_tags', tags: ['unpaid', 'todo'] }, { type: 'add_tags', tags: ['paid'] }, { type: 'set_field', field: 'fields.paid_on', value: 'today' }] },
]
const val = (id: string, at: string, label: string, value: number, state = 'confirmed') => ({ id, at, label, value, state })
const CONTRACTS: Doc[] = [
  { id: 'k-giro', kind: 'account', name: 'Girokonto Sparkasse', provider: 'Sparkasse Hannover', iban: 'DE89370400440532013000', account_id: 'acc1', documents: 3,
    history: [val('g1', '2026-09-30', 'Kontostand', 1984.2), val('g2', '2026-10-31', 'Kontostand', 2211.9), val('g3', '2026-11-30', 'Kontostand', 2380.16)] },
  { id: 'k-bau', kind: 'loan', name: 'Baufinanzierung', provider: 'Sparkasse Hannover', number: 'DA 7788 99', amount: 980, notice_until: '2027-01-15', documents: 3,
    history: [val('b1', '2023-12-31', 'Restschuld', 212400), val('b2', '2024-12-31', 'Restschuld', 198900), val('b3', '2025-12-31', 'Restschuld', 184950)] },
  { id: 'k-rente', kind: 'pension', name: 'Riester-Rente', provider: 'Allianz', number: 'RV 12-345 678', amount: 162.5, documents: 5,
    history: [val('r1', '2022-07-01', 'Voraussichtliche Rente', 355.1), val('r2', '2023-07-01', 'Voraussichtliche Rente', 378.4), val('r3', '2024-07-01', 'Voraussichtliche Rente', 395.7), val('r4', '2025-07-01', 'Voraussichtliche Rente', 412.5), val('r5', '2026-07-01', 'Voraussichtliche Rente', 431.2, 'proposed')] },
  { id: 'k-kfz', kind: 'insurance', name: 'KFZ-Versicherung', provider: 'HDI', number: 'KR-445566', amount: 45.9, notice_until: '2026-11-30', documents: 1, history: [] },
]
const channels: Doc[] = [
  { id: 'c-1', kind: 'mail', name: 'kristian@example.org', config: { address: 'kristian@example.org' }, minimal: false, enabled: true, external: false },
  { id: 'c-2', kind: 'push', name: 'Telefon', config: { endpoint_host: 'fcm.googleapis.com' }, minimal: false, enabled: true, external: false },
  { id: 'c-3', kind: 'ntfy', name: 'ntfy (NAS)', config: { url: 'https://ntfy.nas.local/docs' }, minimal: true, enabled: true, external: true },
]
const held: Doc[] = [
  { id: 'q1', filename: 'Rechnung_Dezember.pdf.exe', size: 184_320, reason: 'Virus scan: Win.Trojan.Agent', source: 'mail', created_at: '2026-12-10T21:14:00', user: 'Kristian' },
  { id: 'q2', filename: 'Scan_0042.pdf', size: 2_310_400, reason: 'Sandbox did not answer in time', source: 'intake', created_at: '2026-12-11T07:51:00', user: 'Anna' },
]
const notifications: Doc[] = [{ time: '2026-12-11T08:02:00', recipient: 'anna@example.org', subject: 'Confirm your identity', body: 'Hi Anna,\n\nthe code to register your new authenticator is: 492 118\n\nIt is valid for 5 minutes.' }]
const reminders: Doc[] = []
const letterheads: Record<string, Doc> = { 's-me': { name: 'Kristian Krause', street: 'Lindenweg 3', postal_code: '30159', city: 'Hannover', email: 'kristian@example.org' } }
const links: { from: string; to: string }[] = []
const pictures = new Map<string, string>()
const blobs = new Map<string, Blob>()

function sample(title: string, corr: string, text: string, opts: Doc = {}): Doc {
  corrs.add(corr)
  const id = uid(), fid = uid()
  return {
    id, space_id: opts.space ?? 's-me', title, status: opts.status ?? 'filed', doc_type: opts.type ?? 'invoice', correspondent: opts.status === 'inbox' ? null : corr,
    doc_date: opts.date ?? '2026-12-03', amount: opts.status === 'inbox' ? null : opts.amount ?? null, currency: opts.amount ? 'EUR' : null, due_date: opts.due ?? null, asn: null,
    tags: (opts.tags ?? []).map((n: string) => ({ ...tag(n), source: opts.src ?? 'rule' })), snippet: null, created_at: opts.created ?? now(), deleted_at: null,
    text: `${corr}\n${text}`, text_source: 'textlayer', note: null, fields: opts.fields ?? {}, source: opts.source ?? 'upload',
    files: [{ id: fid, role: 'main', version: 1, filename: `${title}.pdf`, content_type: 'application/pdf', size_bytes: 48213, sha256: 'demo' + id.replace(/-/g, '').slice(0, 56), pages: 1, check_result: 'clean' }],
    suggestions: opts.sug ?? {},
  }
}
const docs: Doc[] = [
  sample('HDI Beitragsrechnung Kfz 2027', 'HDI Versicherung AG', 'Beitragsrechnung Kfz-Haftpflicht\nKennzeichen H-KK 2026\nJahresbeitrag 486,20 EUR\nfällig am 01.01.2027', {
    status: 'inbox', source: 'mail', amount: 486.2, sug: {
      amount: { value: 486.2, source: 'rules', check: 'found' }, due_date: { value: '2027-01-01', source: 'rules', check: 'found' }, doc_type: { value: 'invoice', source: 'rules', check: 'found' },
      correspondent: { value: 'HDI', source: 'rule', check: 'found' },
      tags: [{ name: 'Auto', group: 'Bereich', existing: true, source: 'rule' }, { name: 'Versicherung', group: 'Bereich', existing: true, source: 'llm' }, { name: 'Kennzeichen H-KK', group: 'Bereich', existing: false, source: 'llm' }],
    } }),
  sample('Kontoauszug Dezember', 'Sparkasse Hannover', 'Kontoauszug Girokonto 12/2026\nSaldo 3.218,40 EUR', {
    status: 'inbox', source: 'capture', type: 'statement', sug: { correspondent: { value: 'Sparkasse', source: 'rule', check: 'found', why: { kind: 'correspondent', id: 'c-spk', name: 'Sparkasse', by: 'name' } },
      tags: [{ name: 'Bank', group: 'Bereich', existing: true, source: 'rule', why: { kind: 'tag', id: tag('Bank').id, name: 'Bank', by: 'rule' } },
        { name: 'Haus', group: 'Bereich', existing: true, source: 'llm', why: { kind: 'tag', id: tag('Haus').id, name: 'Haus', by: 'learned', words: ['girokonto', 'miete', 'grundsteuer', 'hannover'] } }] } }),
  sample('Stromabrechnung 2026', 'Stadtwerke Hannover', 'Jahresabrechnung Strom 2026\nGesamtbetrag 1.044,70 EUR\nzahlbar bis 15.01.2027', { amount: 1044.7, due: '2027-01-15', tags: ['Haus', 'tax', 'unpaid', 'todo'], space: 's-home', date: '2026-12-01' }),
  sample('Grundsteuerbescheid 2027', 'Finanzamt Hannover-Nord', 'Grundsteuer Vorauszahlung Q1\nfällig 15.02.2027 – 212,00 EUR', { amount: 212, due: '2027-02-15', tags: ['Haus', 'todo', 'tax'], space: 's-home', type: 'tax', date: '2026-11-20' }),
  sample('TÜV Bericht', 'TÜV Nord', 'Hauptuntersuchung Fahrzeug H-KK 2026 bestanden\nnächste HU 11/2028', { tags: ['Auto'], type: 'other', date: '2026-11-12' }),
  sample('Mietvertrag Garage', 'Garagen Krause GbR', 'Mietvertrag Garage Musterstraße 4\nMiete 60,00 EUR monatlich\nKündigung drei Monate zum Monatsende', { amount: 60, tags: ['Haus', 'Auto'], type: 'contract', space: 's-home', date: '2025-04-01' }),
  sample('Brief Familie K.', 'Rundfunkbeitrag', 'Beitragsservice\nFamilie K.\nMusterstraße 4\n30159 Hannover\nZahlungserinnerung', { status: 'inbox', space: 's-inbox', type: 'letter', source: 'import',
    sug: { _recipient: { space_id: 's-home', name: 'Haushalt', kind: 'entity', score: 2, sure: false, candidates: [{ space_id: 's-home', name: 'Haushalt', kind: 'entity', score: 2 }, { space_id: 's-me', name: 'Kristian', kind: 'person', score: 1 }] } } }),
  sample('Rechnung Schrauben M6', 'Würth', 'Rechnung RE-77821\nSchrauben M6 x 30, 500 Stück\nGesamtbetrag 89,40 EUR', { amount: 89.4, tags: ['paid'], space: 's-firm', date: '2026-12-05', src: 'erp' }),
]

{
  const tuv = docs.find(d => d.title === 'TÜV Bericht')!, hdi = docs[0]
  proposals.push({ id: 'p1', command: 'document.delete', payload: { id: tuv.id }, actor: 'agent (claude)', created_at: '2026-12-11T09:30:00', status: 'open', document_id: tuv.id, document_title: tuv.title })
  proposals.push({ id: 'p2', command: 'document.tag', payload: { id: hdi.id, add: ['Versicherung', 'tax'] }, actor: 'agent (claude)', created_at: '2026-12-11T09:31:00', status: 'open', document_id: hdi.id, document_title: hdi.title })
}

function pagePicture(d: Doc): string {
  const key = d.id
  if (pictures.has(key)) return pictures.get(key)!
  const c = document.createElement('canvas')
  c.width = 620; c.height = 877
  const g = c.getContext('2d')!
  g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height)
  g.fillStyle = '#0b3d91'; g.font = 'bold 26px system-ui'; g.fillText(d.correspondent || String(d.text ?? '').split('\n')[0] || d.title, 50, 80)
  g.fillStyle = '#1B2330'; g.font = '600 20px system-ui'; g.fillText(d.title, 50, 140)
  g.font = '16px system-ui'
  String(d.text ?? '').split('\n').slice(1).forEach((line, i) => g.fillText(line, 50, 190 + i * 30))
  g.fillStyle = '#EEF1F5'
  for (let i = 0; i < 12; i++) g.fillRect(50, 340 + i * 30, 420 + ((i * 37) % 100), 10)
  const url = c.toDataURL('image/jpeg', 0.8)
  pictures.set(key, url)
  return url
}

/** Image and file URLs the UI puts into <img>/<a>: answered here, since no server exists. */
export function demoUrl(path: string): string {
  const m = path.match(/documents\/([^/]+)\/(?:page\/\d+|thumbnail)/)
  if (m) { const d = docs.find(x => x.id === m[1]); if (d) return d._picture ?? pagePicture(d) }
  const f = path.match(/files\/([^/?]+)/)
  if (f) {
    if (blobs.has(f[1])) return URL.createObjectURL(blobs.get(f[1])!)
    const d = docs.find(x => x.files.some((y: Doc) => y.id === f[1]))
    if (d) return pagePicture(d)
  }
  return path
}

const visible = (d: Doc) => SPACES.some(s => s.id === d.space_id)
const summary = (d: Doc) => { const { text: _t, files: _f, suggestions: _s, fields: _fi, note: _n, ...rest } = d; return rest } // eslint-disable-line @typescript-eslint/no-unused-vars

function list(q: URLSearchParams) {
  const words = (q.get('q') ?? '').toLowerCase().split(/\s+/).filter(Boolean)
  const want = q.getAll('tags').concat(q.getAll('tag'))
  let out = docs.filter(d => visible(d) && (q.get('trash') === 'true' || q.get('trash') === '1' ? d.deleted_at : !d.deleted_at))
  out = q.get('space_id') ? out.filter(d => d.space_id === q.get('space_id')) : out.filter(d => d.space_id !== 's-inbox')
  if (q.get('status')) out = out.filter(d => d.status === q.get('status'))
  if (q.get('correspondent')) out = out.filter(d => d.correspondent === q.get('correspondent'))
  if (q.get('doc_type')) out = out.filter(d => d.doc_type === q.get('doc_type'))
  if (q.get('todo') === 'true') out = out.filter(d => d.tags.some((t: Tag) => t.name === 'todo'))
  out = out.filter(d => want.every(w => d.tags.some((t: Tag) => t.name.toLowerCase() === w.toLowerCase())))
  out = out.filter(d => words.every(w => `${d.title} ${d.text} ${d.correspondent} ${d.tags.map((t: Tag) => t.name).join(' ')}`.toLowerCase().includes(w)))
  const offset = Number(q.get('offset') ?? 0), limit = Number(q.get('limit') ?? 200)
  const total = out.length
  out = out.slice(offset, offset + limit)
  return { total, items: out.map(d => ({ ...summary(d), snippet: words.length ? String(d.text).split('\n').find((l: string) => words.some(w => l.toLowerCase().includes(w))) ?? null : null })) }
}

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
const counts = () => {
  const live = docs.filter(d => visible(d) && !d.deleted_at)
  return { documents: live.length, stack: live.filter(d => d.status === 'inbox' && d.space_id !== 's-inbox').length, shared_inbox: live.filter(d => d.space_id === 's-inbox').length, tasks: live.filter(d => d.tags.some((t: Tag) => t.name === 'todo')).length,
    trash: docs.filter(d => d.deleted_at).length, proposals: proposals.length, quarantine: held.length,
    bytes: 1_840_000 + live.length * 312_000, disk_free: 118_400_000_000 }
}

function addTags(d: Doc, names: string[], group: string | null, source = 'user') {
  for (const n of names) {
    let tg = tags.find(x => x.name.toLowerCase() === n.toLowerCase())
    if (!tg) { tg = { id: uid(), name: n, kind: 'label', group, color: '#5D6878', matching: 'auto', match: null }; tags.push(tg) }
    if (!d.tags.some((x: Tag) => x.id === tg!.id)) d.tags.push({ ...tg, source })
    if (n === 'done') d.tags = d.tags.filter((x: Tag) => x.name !== 'todo')
  }
}

const m365Source: Doc = { id: 'src-m365', name: 'OneDrive Scans', kind: 'm365', path: '', username: null, has_password: false, recursive: true, subfolder_tags: true, tags: [],
  after: 'move', interval_min: 15, enabled: false, last_run_at: null, last_error: null, shared_inbox: false,
  m365: { client_id: '11111111-2222-3333-4444-555555555555', tenant: 'common', cloud: 'global', signed_in: false, account: null, drive_id: null, item_id: null, signin_pending: false, writes: false } }
let m365Polls = 0
const outlookBox: Doc = { id: 'mb-outlook', kind: 'm365-mail', name: 'Outlook', host: 'graph.microsoft.com', port: 443, security: 'ssl', username: null, has_password: false, folder: '', only_keyword: null,
  interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: false, filed_keyword: 'Docs', enabled: false, last_run_at: null, last_error: null,
  m365: { client_id: '11111111-2222-3333-4444-555555555555', tenant: 'common', cloud: 'global', signed_in: false, account: null, signin_pending: false, writes: false, folder_id: null,
    after: 'category', move_to: 'Docs-abgelegt', category: 'Docs', only_category: null, categories: { Privat: '' }, seen_categories: ['Privat', 'Rechnung', 'Steuer'] } }
const MAIL_PATH: Record<string, string> = { inbox: 'Inbox', rech: 'Inbox › Rechnungen', sent: 'Sent Items' }
const MAIL_TREE: Record<string, { id: string; name: string; children: number; total: number }[]> = { top: [{ id: 'inbox', name: 'Inbox', children: 1, total: 42 }, { id: 'sent', name: 'Sent Items', children: 0, total: 7 }], inbox: [{ id: 'rech', name: 'Rechnungen', children: 0, total: 12 }] }
const M365_PATH: Record<string, string> = { root: 'OneDrive', scans: 'OneDrive › Scans', auto: 'OneDrive › Scans › Auto', privat: 'OneDrive › Privat' }
const M365_TREE: Record<string, { id: string; name: string; children: number }[]> = { root: [{ id: 'privat', name: 'Privat', children: 0 }, { id: 'scans', name: 'Scans', children: 1 }], scans: [{ id: 'auto', name: 'Auto', children: 0 }] }
const OCR_SIZES: Record<string, number> = { chi_sim: 2469156, fra: 1130365, ita: 2701314, jpn: 2471260, nld: 6050296, spa: 2294433 }
const ocrInstalled = new Set(['deu', 'eng', 'osd', 'fra'])
const ocrLanguages = () => ({ builtin: ['deu', 'eng', 'osd'], folder: '/tessdata', writable: true, source: 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0',
  installed: [...ocrInstalled].sort().map(l => ({ lang: l, size: OCR_SIZES[l] ?? 1525436, builtin: ['deu', 'eng', 'osd'].includes(l), installed: true })),
  available: Object.entries(OCR_SIZES).map(([l, size]) => ({ lang: l, size, builtin: false, installed: ocrInstalled.has(l) })),
  job: { state: 'idle', langs: [], done_bytes: 0, total_bytes: 0, fetched: [], failed: {} } })

async function handle(method: string, path: string, q: URLSearchParams, body: unknown): Promise<Response> {
  const b = (body ?? {}) as Doc
  let m: RegExpMatchArray | null
  if (path === '/me') return json({ ...ME, spaces: SPACES, max_upload_mb: 100 })
  if (path === '/account/language') { Object.assign(ME, { lang: b.lang }); return json({ ...ME, spaces: SPACES }) }
  // --- sign-in, passwords, people, quarantine, sign-in messages (contract B, H, W5) ---
  if (path === '/auth/login') return new Response(null, { status: 204 })
  if (path === '/auth/logout') return json({ ok: true, redirect: location.href.split('#')[0] })
  if (path === '/network') { if (method === 'POST') network.allow_internal = Array.isArray(b.allow_internal) ? b.allow_internal.map(String) : []; return json(network) }
  if (path === '/notify/calendar/renew') { calendarCode = uid().slice(0, 8); return json({ calendar_url: `${location.origin}/calendar/${calendarCode}.ics` }) }
  if (path === '/account/password') {
    if (String(b.new ?? '').length < 10) return json({ detail: 'The new password needs at least 10 characters.', code: 'weak_password' }, 400)
    ME.must_change_password = false
    return new Response(null, { status: 204 })
  }
  if ((m = path.match(/^\/users\/([^/]+)\/password-reset$/))) {
    if (b.admin_password === 'wrong') return json({ detail: 'The password is not right.', code: 'bad_password' }, 403)
    const u = USERS.find(x => x.id === m![1]); if (u) u.must_change_password = true
    return json({ one_time_password: `demo-${Math.random().toString(36).slice(2, 8)}-${Math.random().toString(36).slice(2, 6)}` })
  }
  if (path === '/users' && method === 'GET') return json({ items: USERS })
  if (path === '/users' && method === 'POST') {
    if (b.password && !b.admin_password) return json({ detail: 'The password is wrong.', code: 'bad_password' }, 403)
    const u = USERS.find(x => x.id === b.id)
    if (u) Object.assign(u, { name: b.name, login: b.login, is_admin: b.is_admin, active: b.active })
    else USERS.push({ id: uid(), name: b.name, login: b.login, email: b.email ?? null, is_admin: false, active: true, has_password: !!b.password, must_change_password: !!b.password })
    return json(u ?? USERS[USERS.length - 1])
  }
  if ((m = path.match(/^\/spaces\/([^/]+)\/members$/))) {
    const sp = SPACES.find(x => x.id === m![1])
    if (sp && b.access === 'none') sp.members = sp.members.filter(x => x.user_id !== b.user_id)
    else if (sp) sp.members.push({ user_id: b.user_id, name: USERS.find(u => u.id === b.user_id)?.name ?? b.user_id, access: b.access })
    return json({ ok: true })
  }
  if (path === '/quarantine') return json({ items: held })
  if ((m = path.match(/^\/quarantine\/([^/]+)\/(release|discard)$/))) {
    const i = held.findIndex(x => x.id === m![1])
    if (i < 0) return json({ detail: 'Not found' }, 404)
    const [h] = held.splice(i, 1)
    if (m[2] === 'discard') return new Response(null, { status: 204 })
    if (h.user !== ME.name) return json({ document_id: uid(), readable: false, space_name: h.user })  // went to the sender's stack (M7)
    const d = sample(h.filename, '', '(Demo: released from quarantine)', { status: 'inbox', source: h.source, type: null, created: now() })
    docs.unshift(d)
    return json({ document_id: d.id, readable: true, space_name: ME.name })
  }
  if (path === '/auth/notifications') return json(notifications)
  if ((m = path.match(/^\/proposals\/([^/]+)\/decide$/))) {
    const i = proposals.findIndex(x => x.id === m![1])
    if (i < 0) return json({ detail: 'Not found' }, 404)
    const [p] = proposals.splice(i, 1)
    const d = docs.find(x => x.id === p.document_id)
    if (b.accept && d && p.command === 'document.delete') d.deleted_at = now()
    if (b.accept && d && p.command === 'document.tag') addTags(d, p.payload.add ?? [], null, 'ai')
    return json({ ok: true })
  }
  const notHere = () => json({ detail: 'Not available in the demo.' }, 400)
  // --- newer pages: AI, agent, accounts, paper (read-only sample data) ---
  if (path === '/ai' && method === 'GET') {
    const job = (j: string, x: Doc = {}) => ({ job: j, protocol: 'openai', url: '', model: '', has_key: false, external: false, external_ok: false, ready: false, source: 'off', preset: '', agent: '', agent_mcp: false, agent_ocr: 'weak', ...x })
    return json({ jobs: [job('chat', { url: 'http://llm:8080/v1', model: 'local', ready: true, source: 'compose' }), job('ask', { url: 'http://llm:8080/v1', model: 'local', ready: true, source: 'chat' }), job('ocr'), job('embed', { url: 'http://embed:8080/v1', model: 'embed', ready: true, source: 'compose' })],
      presets: { local: { label: 'Lokal (Compose: llama.cpp)', protocol: 'openai', url: { chat: 'http://llm:8080/v1', ocr: 'http://ocr:8080/v1', embed: 'http://embed:8080/v1' }, model: { chat: 'local', ocr: 'ocr', embed: 'embed' } },
        anthropic: { label: 'Claude (Anthropic)', protocol: 'anthropic', url: 'https://api.anthropic.com', model: { chat: 'claude-opus-5-5', ocr: 'claude-opus-5-5' } },
        agent: { label: 'Agent (Abo): Claude Code, Codex, OpenCode', protocol: 'agent', url: '', model: {}, jobs: ['chat', 'ask', 'ocr'] }, off: { label: 'Aus', protocol: 'openai', url: '', model: {} } } })
  }
  if (path === '/agent' && method === 'GET') return json({ agent: 'claude', node: true, installed: false, version: null, isolated: true, reachable: true, restricted: true, restriction_note: '', restriction_detail: '', terminal: { action: '', running: false, output: '' },
    agents: { claude: { label: 'Claude Code (Claude-Abo)', models: ['', 'haiku', 'sonnet', 'opus'], installed: false }, codex: { label: 'Codex (ChatGPT-Abo)', models: [''], installed: false } } })
  if (path === '/contracts' && method === 'GET') return json({ labels: {}, items: CONTRACTS.map(c => ({ ...c, proposals: c.history.filter((v: Doc) => v.state === 'proposed').length, latest: [...c.history].reverse().find((v: Doc) => v.state === 'confirmed') ?? null })) })
  if ((m = path.match(/^\/contracts\/([^/]+)$/)) && method === 'GET') {
    const c = CONTRACTS.find(x => x.id === m![1])
    return c ? json({ ...c, proposals: c.history.filter((v: Doc) => v.state === 'proposed').length, latest: [...c.history].reverse().find((v: Doc) => v.state === 'confirmed') ?? null, docs: [] }) : json({ detail: 'Not found' }, 404)
  }
  if ((m = path.match(/^\/contract-values\/([^/]+)\/decide$/))) { for (const c of CONTRACTS) for (const v of c.history) if (v.id === m![1]) v.state = b.accept ? 'confirmed' : 'rejected'; return json({ ok: true }) }
  if (path === '/intake-link') return json({ link: `${location.origin}/i/demo-link`, code: 'demo-link', mail_domain: 'docs.example.com' })
  if (path === '/inbox' && method === 'GET') return json(inboxCfg)
  if (path === '/inbox' && method === 'POST') { Object.assign(inboxCfg, { domain: b.domain, shared_addresses: b.shared_addresses ?? inboxCfg.shared_addresses }); return json(inboxCfg) }
  if (path === '/inbox/senders') {
    const u = String(b.user_id ?? 'u-me'), had: string[] = inboxCfg.own[u] ?? []
    inboxCfg.own[u] = (b.own ?? []).filter((a: string) => had.includes(a) || u === 'u-me'); inboxCfg.pending[u] = (b.own ?? []).filter((a: string) => !inboxCfg.own[u].includes(a)); inboxCfg.allowed[u] = b.allowed ?? []
    return json({ user_id: u, own: inboxCfg.own[u], allowed: inboxCfg.allowed[u], pending: inboxCfg.pending[u], confirm_by: 'admin' })
  }
  if (path === '/inbox/own/approve') { const u = String(b.user_id); inboxCfg.pending[u] = (inboxCfg.pending[u] ?? []).filter((a: string) => a !== b.address); if (b.accept) inboxCfg.own[u] = [...(inboxCfg.own[u] ?? []), b.address]; return json({ user_id: u, own: inboxCfg.own[u] ?? [], allowed: inboxCfg.allowed[u] ?? [], pending: inboxCfg.pending[u], confirm_by: 'admin' }) }
  if (path === '/inbox/own/confirm') return json({ detail: 'This confirmation link is not valid (any more).', code: 'confirm_invalid' }, 400)
  if (path === '/inbox/secret') {
    if (method === 'POST') secret = b.enabled ? { local: !secret.local || b.rotate ? `kristian.${uid().slice(0, 8)}` : secret.local, only: !!b.only } : { local: null, only: false }
    return json({ ...secret, address: secret.local ? `${secret.local}@${inboxCfg.domain}` : null })
  }
  if (path === '/learned' && method === 'GET') return json({ spaces: SPACES.filter(x => x.kind !== 'inbox').map(x => ({ space_id: x.id, name: x.name, kind: x.kind, suggestions: learnedEntries[x.id] ?? [], variants: variants.filter(v => v.space_id === x.id), csv: [] })), all_variants: variants, filing_rules: [] })
  if (path === '/learned/forget') { learnedEntries[b.space_id] = (learnedEntries[b.space_id] ?? []).filter(e => e.key !== b.key); return json({ ok: true }) }
  if (path === '/learned/reset') { if (b.section === 'suggestions') learnedEntries[b.space_id] = []; if (b.section === 'variants') variants.splice(0, variants.length, ...variants.filter(v => v.space_id !== b.space_id)); return json({ ok: true }) }
  { const vm = path.match(/^\/shared-inbox\/variants\/(\d+)$/); if (vm) { const i = variants.findIndex(v => v.id === Number(vm[1])); if (i >= 0) variants.splice(i, 1); return json({ ok: true }) } }
  if (path === '/shared-inbox/variants') return json({ items: variants, sure_after: 2 })
  if (path === '/shared-inbox' && method === 'GET') return json({ items: docs.filter(d => d.space_id === 's-inbox' && !d.deleted_at).map(d => ({ ...d, recipient: d.suggestions?._recipient ?? null })) })
  if (path === '/devices' && method === 'GET') return json({ items: devices })
  if (path === '/devices' && method === 'POST') {
    const key = String(b.key ?? '')
    const d = { id: uid(), name: String(b.name ?? 'Desktop'), connected: false, code: `${key.slice(0, 4)}-${key.slice(4, 8)}`.toUpperCase(), created_at: new Date().toISOString(), last_used_at: null }
    devices.push(d)
    return json(d)
  }
  if (path === '/admin/devices' && method === 'GET') return json({ items: [...devices, ...otherDevices] })
  if ((m = path.match(/^\/admin\/devices\/([^/]+)$/)) && method === 'DELETE') { for (const list of [devices, otherDevices]) { const i = list.findIndex(d => d.id === m![1]); if (i >= 0) list.splice(i, 1) } return json({ ok: true }) }
  if (path === '/fonts' && method === 'GET') return json({ fonts: [{ lang: 'zh', name: 'Noto Sans SC', installed: false, size_mb: 8.3, licence: 'OFL-1.1', source: '' }, { lang: 'ja', name: 'Noto Sans JP', installed: false, size_mb: 4.5, licence: 'OFL-1.1', source: '' }], automatic: false })
  if ((m = path.match(/^\/fonts\/(zh|ja)$/)) && method === 'POST') return json({ fonts: [], automatic: false })
  if ((m = path.match(/^\/devices\/([^/]+)$/)) && method === 'DELETE') { const i = devices.findIndex(d => d.id === m![1]); if (i >= 0) devices.splice(i, 1); return json({ ok: true }) }
  if (path === '/groups' && method === 'GET') return json({ items: GROUPS, entities: SPACES.filter(x => x.kind === 'entity').map(x => ({ id: x.id, name: x.name })) })
  if (path === '/groups' && method === 'POST') {
    const g = GROUPS.find(x => x.id === b.id) ?? (() => { const n = { id: uid(), members: [], spaces: [] } as Doc; GROUPS.push(n); return n })()
    Object.assign(g, { name: b.name, description: b.description ?? null, sync: !!b.sync }); return json(g)
  }
  { const m = path.match(/^\/groups\/([^/]+)(\/members)?$/)
    if (m) {
      const g = GROUPS.find(x => x.id === m[1])
      if (!g) return json({ detail: 'Group not found.' }, 404)
      if (method === 'DELETE') { GROUPS.splice(GROUPS.indexOf(g), 1); return json({ ok: true }) }
      const u = USERS.find(x => x.id === b.user_id)
      g.members = g.members.filter((x: Doc) => x.user_id !== b.user_id)
      if (b.member && u) g.members.push({ user_id: u.id, name: u.name, login: u.login, active: u.active })
      return json(g)
    } }
  { const m = path.match(/^\/spaces\/([^/]+)\/groups$/)
    if (m) {
      const sp = SPACES.find(x => x.id === m[1]) as Doc, g = GROUPS.find(x => x.id === b.group_id)
      if (!sp || !g) return json({ detail: 'Not found.' }, 404)
      sp.groups = (sp.groups ?? []).filter((x: Doc) => x.group_id !== g.id)
      g.spaces = g.spaces.filter((x: Doc) => x.space_id !== sp.id)
      if (b.access !== 'none') { sp.groups.push({ group_id: g.id, name: g.name, access: b.access }); g.spaces.push({ space_id: sp.id, name: sp.name, kind: sp.kind, access: b.access }) }
      return json(sp)
    } }
  if (path === '/scan-settings') { if (method === 'POST') Object.assign(scanSettings, { inbox_visibility: b.inbox_visibility, personal_folders: !!b.personal_folders }); return json(scanSettings) }
  if (path === '/shared-inbox/recipients') return json({ items: [{ space_id: 's-me', name: 'Kristian', kind: 'person' }, { space_id: 'u-anna-space', name: 'Anna', kind: 'person' }, { space_id: 's-home', name: 'Haushalt', kind: 'entity' }, { space_id: 's-firm', name: '2K technology', kind: 'entity' }] })
  { const m = path.match(/^\/shared-inbox\/([^/]+)\/(assign|return)$/)
    if (m) {
      const d = docs.find(x => x.id === m[1])
      if (!d) return json({ detail: 'Document not found.' }, 404)
      d.space_id = m[2] === 'assign' ? (SPACES.some(x => x.id === b.space_id) ? b.space_id : 's-gone') : 's-inbox'
      return json({ id: d.id, space_id: d.space_id, learned: [] })
    } }
  if (path === '/inbox/try') { const parts = String(b.address ?? '').split('@')[0].split('+'); const known = tags.map(x => x.name.toLowerCase()); return json({ user: 'me', space: null, tags: parts.filter(x => known.includes(x.toLowerCase())), unknown: parts.filter(x => !known.includes(x.toLowerCase()) && x !== 'me'), corrected: {} }) }
  if (path === '/accounts' && method === 'GET') return json({ blz_list: false, items: [{ id: 'acc1', name: 'Girokonto Sparkasse', iban: 'DE89370400440532013000', holder: 'Kristian', currency: 'EUR', balance: 2380.16, bookings: 3, unlinked: 2, proposals: 1, csv_mapping: null }] })
  if (path === '/banking/directory') return json({ source: 'schwifty (MIT)', iban_countries: Array.from({ length: 127 }, (_, i) => `C${i}`), national_check: ['BE', 'CZ', 'EE', 'ES', 'FI', 'FR', 'IS', 'IT', 'MC', 'NO', 'PL', 'SK', 'SM'],
    bank_countries: ['AT', 'BE', 'CH', 'CZ', 'DE', 'DK', 'ES', 'FI', 'FR', 'GB', 'HU', 'IE', 'IT', 'LI', 'LU', 'NL', 'NO', 'PL', 'PT', 'SE', 'SI', 'SK'], bundesbank_file: false })
  if (path === '/banking/csv-presets') return json({ fields: ['booking_date', 'value_date', 'amount', 'debit', 'credit', 'sign', 'currency', 'name', 'iban', 'purpose', 'reference', 'account'],
    date_formats: ['DD.MM.YYYY', 'DD.MM.YY', 'DD/MM/YYYY', 'YYYY-MM-DD', 'YYYYMMDD'], encodings: ['auto', 'utf-8', 'cp1252', 'latin-1', 'utf-16'], delimiters: [';', ',', '\t', '|'],
    presets: [['de', 'Deutschland'], ['at', 'Österreich'], ['ch', 'Schweiz / Suisse'], ['fr', 'France'], ['nl', 'Nederland'], ['it', 'Italia'], ['es', 'España'], ['generic', 'Generic']].map(([key, label]) => ({ key, label })) })
  if (path === '/settings/region') return json({ country: b.country ?? 'DE', stored: !!b.country, tax_year_start: '01-01', current: ['2026-01-01', '2026-12-31'], last: ['2025-01-01', '2025-12-31'], special: { GB: '04-06', AU: '07-01' } })
  if (path.startsWith('/accounts/acc1/bookings')) {
    const strom = docs.find(d => d.title.startsWith('Stromabrechnung'))
    const all = [
      { id: 'b1', booking_date: '2026-12-10', amount: -1044.70, currency: 'EUR', name: 'Stadtwerke Hannover', iban: 'DE02120300000000202051', purpose: 'Jahresabrechnung Strom 2026 Kd 4711', status: 'open',
        links: strom ? [{ id: 'l1', state: 'proposed', score: 90, reasons: ['Betrag gleich', 'Name passt (Stadtwerke Hannover)', 'Datum passt'], document_id: strom.id, title: strom.title }] : [] },
      { id: 'b2', booking_date: '2026-12-03', amount: -45.90, currency: 'EUR', name: 'HDI Versicherung AG', iban: 'DE44500105175407324931', purpose: 'KFZ-Versicherung 2027', status: 'open', links: [] },
      { id: 'b3', booking_date: '2026-12-01', amount: 2500, currency: 'EUR', name: 'Arbeitgeber GmbH', purpose: 'Gehalt 11/2026', status: 'ignored', links: [] }]
    const f = q.get('filter')
    return json({ total: 3, items: all.filter(x => f === 'proposed' ? x.links.length : f === 'unlinked' ? x.status === 'open' : f === 'out' ? x.amount < 0 : f === 'in' ? x.amount > 0 : true) })
  }
  if (path === '/transfers/candidates') return json({ items: docs.filter(d => !d.deleted_at && d.tags.some((x: Tag) => x.name === 'unpaid')).map(d => ({ document_id: d.id, title: d.title, name: d.correspondent ?? '', iban: 'DE02120300000000202051', amount: d.amount, currency: d.currency ?? 'EUR', girocode: true, qrbill: false, purpose: d.title, due_date: d.due_date,
    report: { ok: true, bank: { name: 'Beispielbank' }, known_names: [d.correspondent ?? ''], warnings: [] } })) })
  if (path === '/transfers' && method === 'GET') return json({ items: [] })
  if (path === '/transfers/schemas') return json({ folder: '/data/xsd', files: [], links: [
    { id: 'iso', label: 'ISO 20022', url: 'https://www.iso20022.org/iso-20022-message-definitions' },
    { id: 'epc-sct', label: 'EPC', url: 'https://www.europeanpaymentscouncil.eu/what-we-do/sepa-credits-transfer/sepa-credit-transfer-rulebook' },
    { id: 'dk', label: 'DK', url: 'https://www.ebics.de/de/datenformate' }] })
  if (path === '/paper' && method === 'GET') return json({ prefix: 'ASN', digits: 5, per_folder: 500, location: 'Ordner {n}', layout: 'avery-l4731', keep_years: 0, next_asn: 13, papers: 12, mode: 'year', box_year: 'Karton {year}', box_type: 'Karton {type}', rules: [], fallback: 'Sammelkarton',
    layouts: { 'avery-l4731': 'Avery L4731REV, 25,4 × 10 mm, 189 je Bogen', 'a4-70x37': '70 × 37 mm, 24 je Bogen' } })
  if (path === '/paper/boxes') return json({ items: [{ place: 'Karton 2025', papers: 7, first_asn: 1, last_asn: 7 }, { place: 'Karton 2026', papers: 5, first_asn: 8, last_asn: 12 }] })
  // --- replies to a letter and reminders with "To" (the server's rules in short; no language model in the demo) ---
  if (path === '/reminders/targets') return json({ me: 'u-me', people: USERS.map(u => ({ id: u.id, name: u.name })), spaces: SPACES.filter(s => s.kind !== 'inbox').map(s => ({ id: s.id, name: s.name, kind: s.kind })), groups: GROUPS.map(g => ({ id: g.id, name: g.name })) })
  if (path === '/reminders' && method === 'GET') return json({ items: reminders.filter(r => !q.get('document_id') || r.document_id === q.get('document_id')) })
  if (path === '/reminders' && method === 'POST') {
    const d = docs.find(x => x.id === b.document_id)
    const r = { id: b.id ?? uid(), document_id: b.document_id, document_title: d?.title ?? '', day: b.day, hour: b.hour ?? 8, message: b.message ?? '', to: b.to ?? [], to_labels: [], created_by: 'u-me', created_by_name: ME.name, sent_at: null, told: null }
    reminders.push(r)
    return json(r)
  }
  if ((m = path.match(/^\/reminders\/([^/]+)$/))) { reminders.splice(reminders.findIndex(r => r.id === m![1]), 1); return json({ ok: true }) }
  if ((m = path.match(/^\/spaces\/([^/]+)\/letterhead$/))) {
    if (method === 'POST') letterheads[m[1]] = { ...b }
    return json({ id: m[1], name: '', street: '', postal_code: '', city: '', country: '', email: '', phone: '', signature: '', ...letterheads[m[1]], stored: !!letterheads[m[1]], may_edit: true })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/links$/))) {
    const id = m[1], out = links.filter(l => l.from === id || l.to === id).map(l => { const o = docs.find(x => x.id === (l.from === id ? l.to : l.from))!; return { kind: l.from === id ? 'reply_to' : 'reply', id: o.id, title: o.title, doc_date: o.doc_date } })
    return json({ items: out })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/reply(?:\/(prepare|draft|render))?$/))) {
    const d = docs.find(x => x.id === m![1])!
    const head = letterheads[d.space_id] ?? {}
    const sender = [head.name || SPACES.find(s => s.id === d.space_id)?.name || ME.name, head.street, [head.postal_code, head.city].filter(Boolean).join(' '), head.country].filter(Boolean)
    const text = String(d.text ?? '')
    if (m[2] === 'prepare') {
      const inv = text.match(/Rechnung\s*(?:Nr\.?)?\s*([A-Z]{2}-?\d+)/)
      return json({ language: 'de', recipient: [d.correspondent].filter(Boolean), references: inv ? { invoice_number: inv[1] } : {}, letter_date: d.doc_date, request: text.split('\n').find(l => /bitte|zahlbar|fällig/i.test(l)) ?? '',
        deadline: d.due_date, questions: [{ key: 'stance', kind: 'choice', options: ['agree', 'object', 'partly', 'ack'] }, { key: 'reason', kind: 'text', options: [], when: { stance: ['object', 'partly'] } },
          { key: 'date', kind: 'date', options: [], optional: true }, { key: 'note', kind: 'text', options: [], optional: true }, { key: 'confirm_receipt', kind: 'bool', options: [], optional: true }],
        sender, own_address_missing: !letterheads[d.space_id], space_id: d.space_id, ai: 'off', ai_model: '', ai_note: null })
    }
    const deDate = (s?: string | null) => (s ? s.split('-').reverse().join('.') : '')
    if (m[2] === 'draft') {
      const a = (b.answers ?? {}) as Doc
      const stance: Record<string, string> = { agree: 'Hiermit bestätige ich Ihnen mein Einverständnis.', object: 'Hiermit widerspreche ich Ihrem Schreiben.', partly: 'Ihrem Anliegen stimme ich nur teilweise zu.', ack: 'Ich habe Ihr Schreiben zur Kenntnis genommen.' }
      const body = [b.letter_date ? `vielen Dank für Ihr Schreiben vom ${deDate(b.letter_date)}.` : 'vielen Dank für Ihr Schreiben.', (stance[a.stance] ?? '') + (a.reason && ['object', 'partly'].includes(a.stance) ? `\nBegründung: ${a.reason}` : ''),
        a.date ? `Als Termin schlage ich den ${deDate(a.date)} vor.` : '', a.note ?? '', a.confirm_receipt ? 'Bitte bestätigen Sie mir den Eingang dieses Schreibens.' : ''].filter(Boolean).join('\n\n')
      const refs = Object.entries((b.references ?? {}) as Record<string, string>).filter(([, v]) => v).map(([k, v]) => `${({ customer_number: 'Kundennummer', invoice_number: 'Rechnungsnummer', contract_number: 'Vertragsnummer', file_reference: 'Ihr Zeichen' } as Record<string, string>)[k]}: ${v}`).join(' · ')
      const dr = { language: b.language ?? 'de', sender, recipient: b.recipient ?? [], place_date: [head.city, deDate(new Date().toISOString().slice(0, 10))].filter(Boolean).join(', '),
        subject: b.letter_date ? `Ihr Schreiben vom ${deDate(b.letter_date)}` : 'Ihr Schreiben', references: refs, salutation: 'Sehr geehrte Damen und Herren,', body, closing: 'Mit freundlichen Grüßen', signature: head.signature || sender[0] }
      return json({ ...dr, ai: 'off', ai_model: '', ai_note: null, text: '', mail_subject: dr.subject, mail_body: body, pdf_ok: !['zh', 'ja'].includes(String(dr.language)), font_needed: ['zh', 'ja'].includes(String(dr.language)) ? dr.language : null })
    }
    const dr = b.draft as Doc
    if (m[2] === 'render') {
      const { PDFDocument, StandardFonts } = await import('pdf-lib')
      const pdf = await PDFDocument.create(), page = pdf.addPage([595.28, 841.89]), font = await pdf.embedFont(StandardFonts.Helvetica)
      let y = 800
      for (const line of [...dr.sender, '', ...dr.recipient, '', dr.place_date, '', dr.subject, dr.references, '', dr.salutation, '', ...String(dr.body).split('\n'), '', dr.closing, '', dr.signature]) { page.drawText(String(line ?? ''), { x: 70, y, size: 10.5, font }); y -= 15 }
      const bytes = await pdf.save()
      let bin = ''
      bytes.forEach(c => { bin += String.fromCharCode(c) })
      return json({ filename: `Antwort ${d.title}.pdf`, pdf_base64: btoa(bin), text: '', mail_subject: dr.subject, mail_body: dr.body })
    }
    const nd = sample(`Antwort: ${d.title}`, d.correspondent ?? '', String(dr.body), { space: d.space_id, type: 'letter', date: new Date().toISOString().slice(0, 10), tags: ['reply'], source: 'reply', fields: { _reply_draft: dr } })
    docs.unshift(nd)
    links.push({ from: nd.id, to: d.id })
    if (b.remind_on) reminders.push({ id: uid(), document_id: nd.id, document_title: nd.title, day: b.remind_on, hour: 8, message: b.remind_message ?? '', to: b.remind_to ?? [], to_labels: [], created_by: 'u-me', created_by_name: ME.name, sent_at: null, told: null })
    return json(nd)
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/payment$/))) {
    const d = docs.find(x => x.id === m![1])
    return json({ data: { name: d?.correspondent ?? '', iban: 'DE02120300000000202051', amount: d?.amount ?? null, currency: d?.currency ?? 'EUR', purpose: d?.title ?? '', address: {}, girocode: (d?.currency ?? 'EUR') === 'EUR', qrbill: false,
      report: { ok: true, bank: { name: 'Beispielbank' }, known_names: [], warnings: [] } }, bookings: [] })
  }
  if (path.endsWith('/girocode.svg') || path.endsWith('/qrbill.svg') || path.endsWith('/payment-qr') || path.endsWith('/payee') || path.endsWith('/labels.pdf') || path === '/paper' || path.startsWith('/accounts') || path.startsWith('/transfers') || path.startsWith('/payments') || path.startsWith('/bookings') || path.startsWith('/ai') || path.startsWith('/agent') || path.startsWith('/iban') || /\/asn$/.test(path)) return notHere()
  if (path === '/info') return json({ version: '0.1.0-demo', database: 'demo', ocr: { engine: 'tesseract', llm: true, embeddings: true, mail: true, llm_name: 'qwen3.5:4b · Ollama', embed_name: 'qwen3-embedding:0.6b · Ollama', ocr_languages: [...ocrInstalled].filter(l => l !== 'osd').sort() }, assistant: false, keep_capture_metadata: true, counts: counts() })
  if (path === '/documents' && method === 'GET') return json(list(q))
  if (path === '/export') return json({ detail: 'Not available in the demo.' }, 400)
  if ((m = path.match(/^\/documents\/([^/]+)$/))) {
    const d = docs.find(x => x.id === m![1])
    if (!d) return json({ detail: 'Not found' }, 404)
    if (method === 'GET') return json(d)
    if (method === 'DELETE') { d.deleted_at = now(); return json({ ok: true }) }
    if (method === 'PATCH') {
      for (const k of ['title', 'correspondent', 'doc_type', 'doc_date', 'due_date', 'amount', 'asn', 'note']) if (k in b) d[k] = b[k] === '' ? null : b[k]
      for (const k of (b.clear ?? []) as string[]) d[k] = null
      if (d.correspondent) corrs.add(d.correspondent)
      return json(d)
    }
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/(\w[\w-]*)$/))) {
    const d = docs.find(x => x.id === m![1])!
    const act = m[2]
    if (act === 'buttons') return json({ items: d.tags.some((x: Tag) => x.name === 'unpaid') && workflows[3].enabled ? [{ id: 'wf-paid', name: 'Bezahlt' }] : [] })
    if (act === 'press') { d.tags = d.tags.filter((x: Tag) => !['unpaid', 'todo'].includes(x.name)); addTags(d, ['paid'], null); d.fields = { ...d.fields, paid_on: new Date().toISOString().slice(0, 10) } }
    if (act === 'file') { d.status = 'filed'; if (d.doc_type === 'invoice' && d.amount && !d.tags.some((x: Tag) => ['paid', 'unpaid'].includes(x.name))) addTags(d, ['unpaid', 'todo'], null, 'rule') }
    if (act === 'unfile') d.status = 'inbox'
    if (act === 'move') { if (!SPACES.some(x => x.id === b.space_id && x.kind !== 'inbox')) return json({ detail: 'Not allowed for this space.' }, 403); d.space_id = b.space_id }
    if (act === 'restore') d.deleted_at = null
    if (act === 'tags') { addTags(d, b.add ?? [], b.group ?? null); d.tags = d.tags.filter((x: Tag) => !(b.remove ?? []).includes(x.name)) }
    if (act === 'apply-suggestions') {
      const s = d.suggestions, keys: string[] = b.keys ?? []
      for (const k of ['amount', 'due_date', 'doc_date', 'doc_type', 'correspondent']) if (s[k] && (!keys.length || keys.includes(k))) d[k] = s[k].value
      if (d.amount) d.currency = 'EUR'
      const tk = keys.filter(k => k.startsWith('tag:')).map(k => k.slice(4))
      for (const t of (s.tags ?? []) as Doc[]) if (!keys.length || tk.includes(t.name)) addTags(d, [t.name], t.group, t.source === 'llm' ? 'ai' : 'rule')
    }
    return json(d)
  }
  if (path === '/tags' && method === 'GET') return json({ items: tags.map(t => ({ ...t, count: docs.filter(d => visible(d) && !d.deleted_at && d.tags.some((x: Tag) => x.id === t.id)).length })) })
  if (path === '/tags' && method === 'POST') { const t = { id: uid(), kind: 'label', color: '#5D6878', matching: 'auto', match: null, ...b } as Tag; tags.push(t); return json(t) }
  if ((m = path.match(/^\/tags\/([^/]+)$/))) { const t = tags.find(x => x.id === m![1])!; Object.assign(t, b); return json(t) }
  if (path === '/correspondents' && method === 'GET') return json({ items: [...corrs].sort().map(n => ({ id: n, name: n, matching: 'auto', count: docs.filter(d => d.correspondent === n && !d.deleted_at).length })) })
  if (path === '/correspondents' && method === 'POST') { corrs.add(b.name); return json({ id: b.name, name: b.name, matching: 'auto', count: 0 }) }
  if ((m = path.match(/^\/correspondents\/([^/]+)(\/merge)?$/))) {
    const old = decodeURIComponent(m[1]), into = m[2] ? b.into : method === 'PATCH' ? b.name : null
    corrs.delete(old); if (into) corrs.add(into)
    docs.forEach(d => { if (d.correspondent === old) d.correspondent = into })
    return json({ ok: true })
  }
  if (path === '/doc-types' && method === 'GET') return json({ items: [['invoice', 'Rechnung'], ['contract', 'Vertrag'], ['letter', 'Brief'], ['delivery_note', 'Lieferschein'], ['statement', 'Kontoauszug']].map(([code, name]) => ({ id: code, code, name, matching: 'auto', count: docs.filter(d => d.doc_type === code && !d.deleted_at).length })) })
  if (path === '/doc-types' && method === 'GET') return json({ items: ['invoice', 'contract', 'letter', 'receipt', 'insurance', 'tax', 'payslip', 'statement', 'other'].map((c, i) => ({ id: `dt-${i}`, code: c, name: c[0].toUpperCase() + c.slice(1), matching: 'auto', count: docs.filter(d => d.doc_type === c).length })) })
  if (path.startsWith('/doc-types') || (path.startsWith('/tags/') && (method === 'DELETE' || path.endsWith('/merge')))) return json({ detail: 'Not available in the demo.' }, 400)
  if (path === '/workflows' && method === 'GET') return json({ items: workflows })
  if (path === '/workflows' && method === 'POST') { const i = workflows.findIndex(w => w.id === b.id); const w = { ...b, id: b.id ?? uid() }; if (i >= 0) workflows[i] = w; else workflows.push(w); return json(w) }
  if ((m = path.match(/^\/workflows\/([^/]+)$/))) { workflows.splice(workflows.findIndex(w => w.id === m![1]), 1); return json({ ok: true }) }
  if (path === '/notify/channels' && method === 'GET') return json({ items: channels, calendar_url: `${location.origin}/calendar/${calendarCode}.ics`, calendar_expires: '2027-12-11', vapid_public_key: '', available: ['mail', 'push', 'ntfy', 'webhook'] })
  if (path === '/notify/channels' && method === 'POST') {
    const c = channels.find(x => x.id === b.id)
    if (c) Object.assign(c, { ...b, config: c.config }); else channels.push({ id: uid(), name: b.name ?? b.kind, minimal: ['telegram', 'whatsapp', 'ntfy', 'webhook'].includes(b.kind), enabled: true, external: ['telegram', 'whatsapp', 'ntfy', 'webhook'].includes(b.kind), ...b })
    return json({ ok: true })
  }
  if ((m = path.match(/^\/notify\/channels\/([^/]+)\/test$/))) return json({ notes: ['Demo: nichts gesendet'] })
  if ((m = path.match(/^\/notify\/channels\/([^/]+)$/))) { channels.splice(channels.findIndex(c => c.id === m![1]), 1); return json({ ok: true }) }
  if (path === '/views' && method === 'GET') return json({ items: views.map(v => { const r = list(new URLSearchParams(Object.entries(v.query).flatMap(([k, val]) => Array.isArray(val) ? val.map(x => [k, String(x)]) : [[k, String(val)]]))); return { ...v, count: r.total, previews: r.items.slice(0, 3).map((d: Doc) => d.id) } }) })
  if ((m = path.match(/^\/views\/([^/]+)$/)) && method === 'PATCH') { const v = views.find(x => x.id === m![1]); if (v) Object.assign(v, b); return json(v ?? {}) }
  if (path === '/views' && method === 'POST') { const v = { id: uid(), name: b.name, query: b.query }; views.push(v); return json({ ...v, count: 0 }) }
  if ((m = path.match(/^\/views\/([^/]+)$/))) { views.splice(views.findIndex(v => v.id === m![1]), 1); return json({ ok: true }) }
  if (path === '/tasks') return json(list(new URLSearchParams({ todo: 'true' })))
  if (path === '/proposals') return json({ items: proposals })
  if (path === '/ask') {
    const words = String(b.question ?? '').toLowerCase().split(/\W+/).filter(w => w.length > 3)
    const hits = docs.filter(d => visible(d) && !d.deleted_at && words.some(w => `${d.title} ${d.text}`.toLowerCase().includes(w))).slice(0, 5)
    const answer = hits.length ? `Demo without a language model. Matching: ${hits.map((d, i) => `${d.title}${d.due_date ? `, due ${d.due_date}` : ''}${d.amount ? `, ${d.amount} EUR` : ''} [${i + 1}]`).join('; ')}.` : 'Nothing matching found.'
    return json({ answer, model: true, sources: hits.map((d, i) => ({ n: i + 1, id: d.id, title: d.title, snippet: String(d.text).split('\n')[1] })) })
  }
  if (path === '/mailboxes') return json(method === 'GET' ? { items: [{ id: 'mb1', name: 'Belege', host: 'imap.example.org', port: 143, security: 'starttls', username: 'kristian', has_password: true, folder: 'INBOX/Belege', only_keyword: null, interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false, last_run_at: null, last_error: null }, outlookBox],
    m365_defaults: { client_id: '11111111-2222-3333-4444-555555555555', tenant: 'common', cloud: 'global' } } : { detail: 'The demo connects no mailboxes.' }, method === 'GET' ? 200 : 400)
  if ((m = path.match(/^\/mailboxes\/mb-outlook\/m365\/(signin|poll|signout|folders|folder)$/))) {
    const op = m[1]
    if (op === 'signin') { m365Polls = 0; return json({ user_code: 'MAIL-CODE', verification_uri: 'https://microsoft.com/devicelogin', interval: 2, expires_at: new Date(Date.now() + 900_000).toISOString(), message: '' }) }
    if (op === 'poll') {
      if (m365Polls++ < 1) return json({ status: 'pending', mailbox: outlookBox })
      outlookBox.m365 = { ...outlookBox.m365, signed_in: true, account: 'demo@contoso.onmicrosoft.com', writes: true }
      return json({ status: 'done', mailbox: outlookBox })
    }
    if (op === 'signout') { outlookBox.m365 = { ...outlookBox.m365, signed_in: false, account: null }; return json(outlookBox) }
    if (op === 'folder') { outlookBox.folder = MAIL_PATH[String(b.folder_id)] ?? ''; outlookBox.m365 = { ...outlookBox.m365, folder_id: b.folder_id }; return json(outlookBox) }
    const fid = b.folder_id ? String(b.folder_id) : null
    return json({ folder_id: fid, path: fid ? MAIL_PATH[fid] : null, parent_id: fid === 'rech' ? 'inbox' : null, folders: MAIL_TREE[fid ?? 'top'] ?? [] })
  }
  // Microsoft 365: one source, a pretend sign-in (pending once, then done) and a small OneDrive to pick a folder from
  if (path === '/sources' && method === 'GET') return json({ items: [m365Source], m365_defaults: { client_id: '11111111-2222-3333-4444-555555555555', tenant: 'common', cloud: 'global' } })
  if (path === '/sources') return json({ detail: 'The demo connects no folders.' }, 400)
  if ((m = path.match(/^\/sources\/[^/]+\/m365\/(signin|poll|signout|browse|folder)$/))) {
    const op = m[1]
    if (op === 'signin') { m365Polls = 0; return json({ user_code: 'DEMO-CODE', verification_uri: 'https://microsoft.com/devicelogin', interval: 2, expires_at: new Date(Date.now() + 900_000).toISOString(), message: '' }) }
    if (op === 'poll') {
      if (m365Polls++ < 1) return json({ status: 'pending', source: m365Source })
      m365Source.m365 = { ...m365Source.m365, signed_in: true, account: 'demo@contoso.onmicrosoft.com', writes: true }
      return json({ status: 'done', source: m365Source })
    }
    if (op === 'signout') { m365Source.m365 = { ...m365Source.m365, signed_in: false, account: null }; return json(m365Source) }
    if (op === 'folder') { m365Source.path = M365_PATH[String(b.item_id)] ?? 'OneDrive'; m365Source.m365 = { ...m365Source.m365, drive_id: 'd1', item_id: b.item_id }; return json(m365Source) }
    const item = b.url ? 'scans' : (b.item_id ?? (b.drive_id ? 'root' : null))
    if (!item) return json({ drives: [{ id: 'd1', name: 'OneDrive', kind: 'business', owner: 'Demo' }], folders: [] })
    return json({ drives: [], drive_id: 'd1', item_id: item, path: M365_PATH[String(item)], parent_id: item === 'root' ? null : item === 'auto' ? 'scans' : 'root',
      folders: M365_TREE[String(item)] ?? [] })
  }
  if (path === '/ocr/languages' && method === 'GET') return json(ocrLanguages())
  if (path === '/ocr/languages' && method === 'POST') { for (const l of (b.langs ?? []) as string[]) ocrInstalled.add(l); return json(ocrLanguages()) }
  if (path === '/ocr/languages/remove') { for (const l of (b.langs ?? []) as string[]) ocrInstalled.delete(l); return json(ocrLanguages()) }
  if (path === '/audit') return json({ items: [{ id: 2, at: '2026-12-11T09:12:00', actor: 'kristian', action: 'update', document_id: null, detail: {} }, { id: 1, at: '2026-12-11T08:40:00', actor: 'mail', action: 'create', document_id: null, detail: {} }], chain_ok: true })
  if (path === '/backups') return json(method === 'GET' ? { items: [
    { name: '2026-12-11_023000_diff', documents: docs.length, size_bytes: 410_000, kind: 'differential', base: '2026-12-07_023000_full', scheduled: true, problems: [] },
    { name: '2026-12-10_184212_vor Update', documents: docs.length, size_bytes: 2_380_000, kind: 'full', scheduled: false, problems: [] },
    { name: '2026-12-07_023000_full', documents: docs.length - 2, size_bytes: 2_250_000, kind: 'full', scheduled: true, problems: [] },
  ] } : { detail: 'Not available in the demo.' }, method === 'GET' ? 200 : 400)
  if (path === '/backups/plan') return json({ enabled: true, rhythm: 'daily', weekday: 0, day: 1, time: '02:30', mode: 'differential', full_every: 'weekly', keep_full: 4,
    target: 'rclone', webdav_url: '', webdav_user: '', has_webdav_password: false, rclone_remote: 'onedrive-crypt:Docs-Backup', keep_local: true, rclone_available: true,
    local_dir: '/backups', last_run: '2026-12-11T02:30:04', last_ok: '2026-12-11T02:30:04', last_error: null, last_set: '2026-12-11_023000_diff', next_run: '2026-12-12T02:30', retention_paused: false })
  if (path === '/backups/plan/test') return json({ ok: true, message: 'onedrive-crypt:Docs-Backup: reachable, 3 entries' })
  if (path === '/integrity') return json({ before_backup: true, own_rhythm: true, rhythm: 'weekly', weekday: 6, day: 1, time: '03:30', check_backups: true,
    last_run: '2026-12-11T02:29:51', last_ok: '2026-12-11T02:29:51', next_run: '2026-12-13T03:30', files: docs.length + 3, bytes: 3_950_000, seconds: 1.4, problems: [] })
  if (path === '/import/found') return json({ import_dir: '/import', items: [{ path: '/import/paperless', kind: 'paperless_export', label: 'Paperless-ngx export: paperless' }, { path: '/import/papra', kind: 'papra_data', label: 'Papra data folder: papra' }] })
  if (path === '/import/check') return json({ ok: true, label: 'Paperless-ngx export', summary: { documents: 1284, tags: 37, correspondents: 112, types: 9 } })
  if (path === '/import') return json(method === 'GET' ? { state: 'idle', label: '', total: 0, new: 0, skipped: 0, errors: [], message: '' } : { detail: 'Not available in the demo.' }, method === 'GET' ? 200 : 400)
  if (path.endsWith('/verify')) return json({ ok: true, problems: [] })
  if (path === '/entities') return json({ detail: 'Not available in the demo.' }, 400)
  return json({ detail: `Demo: ${method} ${path} not mocked` }, 404)
}

async function store(form: FormData, capture: boolean): Promise<Response> {
  const files = capture ? [form.get('pdf') as File] : (form.getAll('files') as File[])
  const added = []
  for (const f of files) {
    const title = String(form.get('title') || f.name.replace(/\.[^.]+$/, ''))
    const d = sample(title, '', '', { status: 'inbox', source: capture ? 'capture' : 'upload', type: null, created: now() })
    d.correspondent = null; d.text = `${title}\n(Demo: kein Server, keine Texterkennung)`
    d.files[0] = { ...d.files[0], filename: f.name, content_type: f.type || 'application/octet-stream', size_bytes: f.size }
    blobs.set(d.files[0].id, f)
    const imgs = capture ? (form.getAll('images') as File[]) : f.type.startsWith('image/') ? [f] : []
    if (imgs[0]) d._picture = URL.createObjectURL(imgs[0])
    imgs.forEach((img, i) => { const id = uid(); blobs.set(id, img); if (capture) d.files.push({ id, role: 'source', version: 1, filename: img.name || `page${i + 1}.jpg`, content_type: img.type, size_bytes: img.size, sha256: 'demo', pages: 1 }) })
    if (form.get('tags')) addTags(d, String(form.get('tags')).split(',').map(s => s.trim()).filter(Boolean), null)
    docs.unshift(d)
    added.push(d)
  }
  return capture ? json(added[0]) : json({ added, errors: [] })
}

export function install() {
  const real = window.fetch.bind(window)
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(typeof input === 'string' ? input : input instanceof URL ? input.href : input.url, location.href)
    const i = url.pathname.indexOf('/api/v1')
    if (i < 0) return real(input, init)
    const path = url.pathname.slice(i + 7)
    const method = (init?.method ?? 'GET').toUpperCase()
    await new Promise(r => setTimeout(r, 120))
    if (!navigator.onLine) throw new TypeError('Failed to fetch')  // like a real request without network
    if (init?.body instanceof FormData) {
      if (path === '/capture' || path === '/documents/upload') return store(init.body, path === '/capture')
      return json({ detail: 'Not available in the demo (statements and lists are imported by the server).' }, 400)
    }
    const body = typeof init?.body === 'string' ? JSON.parse(init.body) : undefined
    return handle(method, path, url.searchParams, body)
  }
  ;(window as unknown as { __docsDemo: unknown }).__docsDemo = { url: demoUrl }
}
