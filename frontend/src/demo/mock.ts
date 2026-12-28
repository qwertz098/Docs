// Demo mode (VITE_DEMO=1): the whole API answered in the browser, with example documents, so the UI runs without a
// server (published as an Artifact). Nothing leaves the browser; data lives only in this tab.
type Tag = { id: string; name: string; kind: 'label' | 'status'; color: string; group: string | null; matching: string; match: string | null; parent_id?: string | null }
type Doc = Record<string, any> // eslint-disable-line @typescript-eslint/no-explicit-any

const uid = () => crypto.randomUUID()
const now = () => new Date().toISOString()
// Signed in with the app's own login; Authelia (managed by Docs) is on for access from outside.
const ME = { id: 'u-me', name: 'Kristian', login: 'kristian', is_admin: true, auth: 'local', via: 'session', auth_provider: 'authelia', auth_portal_url: 'https://auth.example.com', has_password: true, oidc: null, must_change_password: false, several_people: true,
  groups: ['Buchhaltung'], drop_folder: '/consume/personal/kristian', ask_ready: true, suggest_ready: true }  // the demo answers questions (/ask, Administration › AI: ready)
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
  // a small tag tree (invented): Haus › Nebenkosten › Strom, Haus › Garage, Versicherung › Kfz
  ['Nebenkosten', 'Bereich', '#1F6FD1', null, 'Haus'], ['Strom', 'Bereich', '#1F6FD1', 'abschlag kilowattstunden', 'Nebenkosten'], ['Garage', 'Bereich', '#1F6FD1', null, 'Haus'],
  ['Kfz', 'Bereich', '#A86400', 'haftpflicht teilkasko', 'Versicherung'],
].map(([name, g, color, match, parent]) => ({ id: uid(), name: name!, kind: g === 'status' ? 'status' : 'label', group: g === 'status' ? null : g!, color: color!, matching: match ? 'any' : 'auto', match: match ?? null, parent: parent ?? null }))
  .map((x, _i, all) => { const { parent, ...t } = x; return { ...t, parent_id: parent ? all.find(y => y.name === parent)!.id : null } as Tag })
const tag = (n: string) => tags.find(t => t.name === n)!
/** The tag and every tag below it (cycle-safe), as document.list's tag filters take them (tags_exact: the tag alone). */
const below = (ids: string[], exact: boolean) => {
  const out = new Set<string>(), todo = [...ids]
  while (todo.length) { const x = todo.pop()!; if (out.has(x)) continue; out.add(x); if (!exact) todo.push(...tags.filter(t => t.parent_id === x).map(t => t.id)) }
  return out
}
const tagIds = (names: string[], exact: boolean) => below(tags.filter(t => names.some(n => n.toLowerCase() === t.name.toLowerCase())).map(t => t.id), exact)
const pathOf = (t: Tag): string => { const seen = new Set<string>(); const names = [t.name]; for (let p = tags.find(x => x.id === t.parent_id); p && !seen.has(p.id); p = tags.find(x => x.id === p!.parent_id)) { seen.add(p.id); names.unshift(p.name) } return names.join(' › ') }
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
// Service tokens of other apps (Administration › Apps)
const appTokens: Doc[] = [{ id: 'app-1', app: 'erp', name: 'MiniERP', created_at: '2026-12-13T09:00:00Z', created_by: 'kristian', last_used_at: '2026-12-13T10:15:00Z' }]
const appLinks: { app: string; url: string; token: boolean; asks: boolean; source: 'env' | 'settings'; env_url: string; env_token: string; by: string | null; at: string | null; plain_external?: boolean; shadowed?: boolean }[] = [{ app: 'erp', url: 'http://erp:8000', token: true, asks: true, source: 'env', env_url: 'DOCS_APP_ERP_URL', env_token: 'DOCS_APP_ERP_CAN_READ_TOKEN', by: null, at: null }]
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
const channels: Doc[] = [
  { id: 'c-1', kind: 'mail', name: 'kristian@example.org', config: { address: 'kristian@example.org' }, minimal: false, enabled: true, external: false },
  { id: 'c-2', kind: 'push', name: 'Telefon', config: { endpoint_host: 'fcm.googleapis.com' }, minimal: false, enabled: true, external: false },
  { id: 'c-3', kind: 'ntfy', name: 'ntfy (NAS)', config: { url: 'https://ntfy.nas.local/docs' }, minimal: true, enabled: true, external: true },
]
const held: Doc[] = [
  { id: 'q1', filename: 'Rechnung_Dezember.pdf.exe', size: 184_320, reason: 'Virus scan: Win.Trojan.Agent', source: 'mail', created_at: '2026-12-10T21:14:00', user: 'Kristian' },
  { id: 'q2', filename: 'Scan_0042.pdf', size: 2_310_400, reason: 'Sandbox did not answer in time', source: 'intake', created_at: '2026-12-11T07:51:00', user: 'Anna' },
  // a file of the ERP: a person sees no name or reference and may only discard it (owner's decision of 2026-12-14)
  { id: 'q3', filename: 'File of the ERP', size: 96_512, reason: 'The PDF runs JavaScript when opened.', source: 'upload', created_at: '2026-12-12T10:05:00', user: 'app:erp', owner_app: 'erp', app_file: true },
]
const notifications: Doc[] = [{ time: '2026-12-11T08:02:00', recipient: 'anna@example.org', subject: 'Confirm your identity', body: 'Hi Anna,\n\nthe code to register your new authenticator is: 492 118\n\nIt is valid for 5 minutes.' }]
const reminders: Doc[] = []
const letterheads: Record<string, Doc> = { 's-me': { name: 'Kristian Krause', street: 'Lindenweg 3', postal_code: '30159', city: 'Hannover', email: 'kristian@example.org' } }
const links: { from: string; to: string }[] = []
const pageLinks: { from: string; to: string; kind: string }[] = []  // split_from / merged_from (pages)
const refLinks: { from: string; to: string }[] = []  // refers_to (refs.py): accepted suggestions
const linkSuggestions: { from: string; to: string; ref: string; what: string; declined?: boolean }[] = []
const dav: { enabled: boolean; password: string | null; levels: string } = { enabled: false, password: null, levels: '' }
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
// A new document of copied pages (split, merge): the demo keeps the text and makes a new file marked as made by Docs
function pagesDoc(like: Doc, title: string, text: string, how: string, from: Doc[], pages = 1): Doc {
  const nd = sample(title, like.correspondent ?? '', String(text ?? '').split('\n').slice(1).join('\n'), { space: like.space_id, status: 'inbox', type: like.doc_type, source: how })
  nd.text = text
  nd.files[0] = { ...nd.files[0], filename: `${title.slice(0, 120)}.pdf`, pages, derived: { how, from } }
  docs.unshift(nd)
  return nd
}
// OpenTodo: a connection to an invented server; two invented tasks linked to the first documents (after `docs`)
const fileEncryption = { encrypted: true }
const exportFolder: Doc = { enabled: true, pattern: '{space}/{year}/{date}_{title}', copies: 'turned', folder: '/export', places: ['space', 'year', 'month', 'date', 'title', 'correspondent', 'type', 'asn', 'id'],
  last_run: null, last_ok: null, last_error: null, counts: null, pending: 0 }
let todoConn: Doc = { connected: true, base_url: 'https://todo.example.com', base_url_fixed: false, account: 'Kristian', server_version: '1.20.0', encrypted: false, default_project_id: 'p-home',
  default_project_name: 'Haushalt', docs_url: 'https://docs.example.com', docs_url_fixed: false, hook: 'auto', hook_url: 'https://docs.example.com/api/v1/opentodo/hook/demo',
  hook_note: null, hook_seen_at: '2026-12-13T18:02:00+00:00', done_tag: true, checked_at: '2026-12-14T08:00:00+00:00', last_error: null }
const TODO_PROJECTS = [{ id: 'p-home', name: 'Haushalt' }, { id: 'p-car', name: 'Auto' }, { id: 'p-firm', name: '2K technology' }]
const TODO_POOL: { kind: 'task' | 'note'; id: string; title: string; due: string | null; state: string }[] = [
  { kind: 'task', id: 't-kfz', title: 'Kfz-Versicherung bezahlen', due: '2027-01-01', state: 'open' },
  { kind: 'task', id: 't-steuer', title: 'Unterlagen für die Steuer sammeln', due: '2027-03-31', state: 'open' },
  { kind: 'note', id: 'n-zaehler', title: 'Zählerstände 2026', due: null, state: 'open' },
]
const todoLinks: Doc[] = []
function todoLink(docId: string, kind: string, rid: string, title: string, due: string | null = null, state = 'open') {
  const x = { id: uid(), document_id: docId, kind, remote_id: rid, url: `${todoConn.base_url}/?${kind}=${rid}`, title, due, state, attached: 'attachment', created_at: now(), updated_at: now() }
  todoLinks.push(x)
  return x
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
  sample('Stromabrechnung 2026', 'Stadtwerke Hannover', 'Jahresabrechnung Strom 2026\nGesamtbetrag 1.044,70 EUR\nzahlbar bis 15.01.2027', { amount: 1044.7, due: '2027-01-15', tags: ['Strom', 'tax', 'unpaid', 'todo'], space: 's-home', date: '2026-12-01' }),
  sample('Grundsteuerbescheid 2027', 'Finanzamt Hannover-Nord', 'Grundsteuer Vorauszahlung Q1\nfällig 15.02.2027 – 212,00 EUR', { amount: 212, due: '2027-02-15', tags: ['Haus', 'todo', 'tax'], space: 's-home', type: 'tax', date: '2026-11-20' }),
  sample('TÜV Bericht', 'TÜV Nord', 'Hauptuntersuchung Fahrzeug H-KK 2026 bestanden\nnächste HU 11/2028', { tags: ['Auto'], type: 'other', date: '2026-11-12' }),
  sample('Mietvertrag Garage', 'Garagen Krause GbR', 'Mietvertrag Garage Musterstraße 4\nMiete 60,00 EUR monatlich\nKündigung drei Monate zum Monatsende', { amount: 60, tags: ['Garage', 'Auto'], type: 'contract', space: 's-home', date: '2025-04-01' }),
  sample('Brief Familie K.', 'Rundfunkbeitrag', 'Beitragsservice\nFamilie K.\nMusterstraße 4\n30159 Hannover\nZahlungserinnerung', { status: 'inbox', space: 's-inbox', type: 'letter', source: 'import',
    sug: { _recipient: { space_id: 's-home', name: 'Haushalt', kind: 'entity', score: 2, sure: false, candidates: [{ space_id: 's-home', name: 'Haushalt', kind: 'entity', score: 2 }, { space_id: 's-me', name: 'Kristian', kind: 'person', score: 1 }] } } }),
  sample('Rechnung Schrauben M6', 'Würth', 'Rechnung RE-77821\nSchrauben M6 x 30, 500 Stück\nGesamtbetrag 89,40 EUR', { amount: 89.4, tags: ['paid'], space: 's-firm', date: '2026-12-05', src: 'erp' }),
]
// A payment reminder that names the invoice number of the Würth invoice: Docs suggests the link "refers to" (refs.py)
{
  const invoice = docs.find(d => d.title === 'Rechnung Schrauben M6')!
  const reminder = sample('Zahlungserinnerung Würth', 'Würth', 'Zahlungserinnerung\nzu unserer Rechnung Nr. RE-77821 vom 05.12.2026\noffen: 89,40 EUR', { type: 'reminder', space: 's-firm', date: '2026-12-19', created: '2026-12-20T09:15:00' })
  docs.push(reminder)
  linkSuggestions.push({ from: reminder.id, to: invoice.id, ref: 'RE-77821', what: 'invoice_number' })
}
todoLink(docs[0].id, 'task', 't-kfz', 'Kfz-Versicherung bezahlen', '2027-01-01')
todoLink(docs[0].id, 'task', 't-beleg', 'Beleg an die Buchhaltung', '2026-12-10', 'done')

// An incomplete scan: the tenancy agreement scanned again because page 3 was missing (both documents say so)
{
  const text = 'Mietvertrag Wohnung Lindenweg 3\nMiete 980,00 EUR monatlich\nKaution 2.940,00 EUR\nHausordnung, Anlage Übergabeprotokoll'
  const full = sample('Mietvertrag Wohnung', 'Hausverwaltung Meier GmbH', text, { status: 'inbox', type: 'contract', space: 's-home', date: '2026-11-28', created: '2026-12-13T08:40:00' })
  const part = sample('Mietvertrag Wohnung (Scan)', 'Hausverwaltung Meier GmbH', text, { type: 'contract', tags: ['Haus'], space: 's-home', date: '2026-11-28', created: '2026-12-12T17:05:00' })
  full.files[0].pages = 5
  part.files[0].pages = 4
  part.note = 'Original im Ordner Wohnung'
  part.asn = 214
  full.incomplete = [{ id: part.id, title: part.title, role: 'complete', extra_pages: [3], pages: 5, doc_date: part.doc_date, created_at: part.created_at }]
  part.incomplete = [{ id: full.id, title: full.title, role: 'incomplete', extra_pages: [3], pages: 5, doc_date: full.doc_date, created_at: full.created_at }]
  full.blank_pages = [5]  // the empty back of the last sheet
  docs.unshift(full)
  docs.push(part)
}

// A PDF form to fill in (pdfforms.py): the health insurer's refund form
const formDoc = sample('Antrag auf Kostenerstattung', 'Techniker Krankenkasse', 'Antrag auf Kostenerstattung\nName, Versichertennummer\nArt der Leistung\nBankverbindung',
  { status: 'inbox', type: 'letter', space: 's-home', date: '2026-12-09', created: '2026-12-14T19:10:00' })
formDoc.form_fields = 5
docs.push(formDoc)
const demoForm = [
  { name: 'name', label: 'Name, Vorname', type: 'text', value: '', options: [], readonly: false, multiline: false, max_len: 60, combo: false, page: 1 },
  { name: 'versnr', label: 'Versichertennummer', type: 'text', value: '', options: [], readonly: false, multiline: false, max_len: 10, combo: false, page: 1 },
  { name: 'art', label: 'Art der Leistung', type: 'choice', value: '', options: ['Brille', 'Zahnersatz', 'Heilpraktiker', 'Kur'], readonly: false, multiline: false, max_len: null, combo: false, page: 1 },
  { name: 'iban', label: 'IBAN für die Erstattung', type: 'text', value: '', options: [], readonly: false, multiline: false, max_len: 34, combo: false, page: 1 },
  { name: 'privat', label: 'Zusatzversicherung vorhanden', type: 'checkbox', value: '', options: ['Ja'], readonly: false, multiline: false, max_len: null, combo: false, page: 1 },
  { name: 'aktenzeichen', label: 'Aktenzeichen', type: 'text', value: 'KE-2026-4471', options: [], readonly: true, multiline: false, max_len: null, combo: false, page: 1 },
  { name: 'unterschrift', label: 'Unterschrift', type: 'signature', value: '', options: [], readonly: true, multiline: false, max_len: null, combo: false, page: 1 },
]

// Where each field sits on the demo form's page (shares of the page, from the top left), and the page drawn to match
const W = 620, H = 877, SHARP = 2
const formRect = (i: number, f: Doc) => {
  const y = 190 + i * 82
  return f.type === 'checkbox' ? [50, y + 28, 22, 22] : [50, y + 26, 520, f.type === 'signature' ? 56 : 34]
}
demoForm.forEach((f: Doc, i) => { const [x, y, w, h] = formRect(i, f); f.boxes = [{ page: 1, rect: [x / W, y / H, w / W, h / H], state: f.type === 'checkbox' ? 'Ja' : null }] })

function formPicture(d: Doc): string {
  const key = `${d.id}:form:${demoForm.map(f => f.value).join('|')}`
  if (pictures.has(key)) return pictures.get(key)!
  const c = document.createElement('canvas'); c.width = W * SHARP; c.height = H * SHARP
  const g = c.getContext('2d')!
  g.scale(SHARP, SHARP)  // drawn at twice the size: sharp when enlarged and on high-density screens
  g.fillStyle = '#fff'; g.fillRect(0, 0, W, H)
  g.fillStyle = '#0b3d91'; g.font = 'bold 24px system-ui'; g.fillText(d.correspondent || 'Krankenkasse', 50, 70)
  g.fillStyle = '#1B2330'; g.font = '600 20px system-ui'; g.fillText(d.title, 50, 120)
  g.font = '13px system-ui'; g.fillStyle = '#555'; g.fillText('Bitte vollständig ausfüllen und unterschrieben zurücksenden.', 50, 150)
  demoForm.forEach((f: Doc, i) => {
    const [x, y, w, h] = formRect(i, f)
    g.fillStyle = '#1B2330'; g.font = '14px system-ui'
    if (f.type === 'checkbox') g.fillText(f.label, x + w + 12, y + 16); else g.fillText(f.label, x, y - 8)
    g.strokeStyle = '#8A94A6'; g.lineWidth = 1.5; g.strokeRect(x, y, w, h)
    if (f.type === 'checkbox' && f.value) { g.font = 'bold 18px system-ui'; g.fillText('✓', x + 4, y + 18) }
    else if (f.value && f.type !== 'signature') { g.font = '15px system-ui'; g.fillStyle = '#0b3d91'; g.fillText(String(f.value), x + 8, y + 23) }
  })
  const url = c.toDataURL('image/jpeg', 0.85)
  pictures.set(key, url)
  return url
}

// Custom fields, an ASN number range, a mail with its attachment, file versions (the branches merged on 2026-12-13)
const fieldDefs: Doc[] = [
  { id: 'f-nr', space_id: 's-home', name: 'Vertragsnummer', type: 'text', currency: null, options: [], position: 0, used: 1 },
  { id: 'f-fee', space_id: 's-home', name: 'Beitrag', type: 'money', currency: 'EUR', options: [], position: 1, used: 0, ai_suggest: true, ai_hint: '' },
  { id: 'f-end', space_id: 's-home', name: 'Vertragsende', type: 'date', currency: null, options: [], position: 2, used: 0, ai_suggest: true, ai_hint: 'Ende der Mindestlaufzeit' },
]
// Deadlines found in documents (deadlines.py), hints to the AI (ai_hints.py), the backfill of old documents
const deadlines: Doc[] = []
const aiHints: Doc[] = [{ id: 'h-1', space_id: 's-home', space_name: 'Haushalt', doc_type: 'invoice', doc_type_name: 'Rechnung', text: 'Rechnungen der Stadtwerke Hannover sind immer Strom.', updated_by: 'kristian', updated_at: '2026-12-20T10:00:00Z' }]
let deadlineJob: Doc = { status: 'idle', total: 0, done: 0, found: 0, use_ai: false, errors: 0 }
const LEAD: Record<string, number> = { notice: 14, objection: 7, expiry: 30, appointment: 1, other: 3 }
const remindOn = (day: string, kind: string) => { const x = new Date(`${day}T12:00:00`); x.setDate(x.getDate() - (LEAD[kind] ?? 3)); const today = new Date().toISOString().slice(0, 10); const v = x.toISOString().slice(0, 10); return v < today ? today : v }
const addDeadline = (d: Doc, kind: string, day: string, text: string, check = 'found', time: string | null = null, source = 'rules') =>
  deadlines.push({ id: uid(), document_id: d.id, document_title: d.title, kind, day, time, text, check, source, status: 'open', reminder_id: null, remind_on: remindOn(day, kind) })
const deadlinesOf = (d: Doc) => deadlines.filter(x => x.document_id === d.id && x.status !== 'dismissed')
const ranges: Doc[] = [
  { id: 'r-default', name: 'Standard', prefix: 'ASN', separator: ' ', digits: 5, next_number: 215, space_id: null, box: null, location: null, default: true, papers: 12, example: 'ASN 00215' },
  { id: 'r-firm', name: '2K technology', prefix: 'F', separator: '-', digits: 5, next_number: 1, space_id: 's-firm', box: null, location: null, default: false, papers: 0, example: 'F-00001' },
]
const asnLabel = (d: Doc) => { if (d.asn == null) return null; const r = ranges.find(x => x.id === d.asn_range_id) ?? ranges[0]; return `${r.prefix}${r.separator}${String(d.asn).padStart(r.digits, '0')}` }
function customOf(d: Doc): Doc[] {
  return fieldDefs.filter(f => f.space_id === d.space_id).map(f => ({ field_id: f.id, name: f.name, type: f.type, value: (d._custom ?? {})[f.id] ?? null }))
}
{
  const lease = docs.find(d => d.title === 'Mietvertrag Wohnung (Scan)')!
  lease._custom = { 'f-nr': 'MV-2001' }
  lease.asn_range_id = 'r-default'
  // the AI's proposal for an empty custom field (✦) and deadlines the rules found in the text
  lease.suggestions = { ...lease.suggestions, _custom: { 'f-end': { value: '2028-11-30', name: 'Vertragsende', type: 'date', source: 'llm', check: 'check' } } }
  addDeadline(lease, 'notice', '2028-08-31', 'Kündigungsfrist: drei Monate zum Monatsende, spätestens am 31.08.2028')
  addDeadline(lease, 'appointment', '2027-02-10', 'Wohnungsübergabe am 10.02.2027 um 15:00 Uhr', 'found', '15:00')
  const hdi = docs.find(d => d.title === 'HDI Beitragsrechnung Kfz 2027')!  // came by mail; the mail itself was not kept (attachments only), a second attachment came with it
  const sepa = sample('SEPA-Lastschriftmandat HDI', 'HDI Versicherung AG', 'SEPA-Lastschriftmandat\nGläubiger-ID DE12ZZZ00000012345', { status: 'inbox', source: 'mail', type: 'other' })
  docs.splice(docs.indexOf(hdi) + 1, 0, sepa)
  hdi.mail_group = { subject: 'Ihre Beitragsrechnung 2027', part: 'attachment', mail: null, mail_kept: false, attachments: [{ id: sepa.id, title: sepa.title }], hidden: 0 }
  sepa.mail_group = { subject: 'Ihre Beitragsrechnung 2027', part: 'attachment', mail: null, mail_kept: false, attachments: [{ id: hdi.id, title: hdi.title }], hidden: 0 }
  const power = docs.find(d => d.title === 'Stromabrechnung 2026')!  // a corrected bill stored as version 2
  power.files = [{ ...power.files[0], version: 1, filename: 'Stromabrechnung 2026.pdf', created_at: '2026-12-02T10:00:00Z', created_by: 'anna' },
    { ...power.files[0], id: uid(), version: 2, filename: 'Stromabrechnung 2026 korrigiert.pdf', created_at: '2026-12-09T15:30:00Z', created_by: 'kristian', sha256: 'demo2' + power.id.replace(/-/g, '').slice(0, 55) }]
}
let whatsNewSeen = false

{
  const tuv = docs.find(d => d.title === 'TÜV Bericht')!, hdi = docs[0]
  proposals.push({ id: 'p1', command: 'document.delete', payload: { id: tuv.id }, actor: 'agent (claude)', created_at: '2026-12-11T09:30:00', status: 'open', document_id: tuv.id, document_title: tuv.title })
  // an agent's batch that moves: one proposal for the whole group (Tasks)
  const garage = docs.find(d => d.title === 'Kontoauszug Dezember')!
  proposals.push({ id: 'p3', command: 'document.batch', payload: { ids: [tuv.id, garage.id], actions: [{ type: 'move', space_id: 's-home' }] }, actor: 'agent (claude)', created_at: '2026-12-12T08:15:00', status: 'open',
    document_id: null, document_title: null, space_id: 's-me', batch: { count: 2, actions: [{ type: 'move', space_id: 's-home' }], titles: [tuv.title, garage.title], undo: false } })
  proposals.push({ id: 'p2', command: 'document.tag', payload: { id: hdi.id, add: ['Versicherung', 'tax'] }, actor: 'agent (claude)', created_at: '2026-12-11T09:31:00', status: 'open', document_id: hdi.id, document_title: hdi.title })
  // an agent proposes to take the incomplete scan's hint; the person chooses where both differ (Tasks › Accept…)
  const part = docs.find(d => d.title === 'Mietvertrag Wohnung (Scan)')!, full = docs.find(d => d.title === 'Mietvertrag Wohnung')!
  proposals.push({ id: 'p4', command: 'document.incomplete_accept', payload: { id: part.id, other_id: full.id, choose: {} }, actor: 'agent (claude)', created_at: '2026-12-13T09:05:00',
    status: 'open', document_id: part.id, document_title: part.title, asks: ['choose'] })
}

// --- objects (a house, a car) with their costs, a bank statement kept as a document ---------------------------------------
const CATS: Record<string, [string, string][]> = {
  property: [['electricity', 'Electricity'], ['gas', 'Gas'], ['water', 'Water / sewage'], ['heating', 'Heating'], ['waste', 'Waste'], ['street_cleaning', 'Street cleaning'],
    ['property_tax', 'Property tax'], ['insurance', 'Insurance'], ['repair', 'Repair / maintenance']],
  vehicle: [['fuel', 'Fuel / charging'], ['insurance', 'Insurance'], ['vehicle_tax', 'Vehicle tax'], ['workshop', 'Workshop / maintenance'], ['inspection', 'MOT / inspection'],
    ['tyres', 'Tyres'], ['parking', 'Parking / tolls'], ['financing', 'Financing / leasing']],
}
const KINDS: Doc[] = [
  { id: 'k-property', code: 'property', name: 'Property', reference: 'area', builtin: true, categories: CATS.property.map(([key, name]) => ({ key, name, builtin: true })) },
  { id: 'k-vehicle', code: 'vehicle', name: 'Vehicle', reference: 'odometer', builtin: true, categories: CATS.vehicle.map(([key, name]) => ({ key, name, builtin: true })) },
]
const OBJECTS: Doc[] = [
  { id: 'o-house', name: 'Haus Lindenweg', kind_id: 'k-property', space_id: 's-home', address: 'Lindenweg 3, 30159 Hannover', plate: null, area: 140, note: null, tag: 'Haus' },
  { id: 'o-car', name: 'VW Golf', kind_id: 'k-vehicle', space_id: 's-me', address: null, plate: 'H-KK 2026', area: null, note: 'Baujahr 2019', tag: 'Auto' },
]
const COSTS: Doc[] = []
{
  const cost = (o: string, title: string, corr: string, text: string, date: string, amount: number, category: string, state = 'confirmed', extra: Doc = {}) => {
    const obj = OBJECTS.find(x => x.id === o)!
    const d = docs.find(x => x.title === title) ?? sample(title, corr, text, { amount, tags: [obj.tag], space: obj.space_id, date, type: 'invoice' })
    if (!docs.includes(d)) docs.push(d)
    COSTS.push({ id: uid(), object_id: o, document_id: d.id, amount, currency: 'EUR', period_from: extra.from ?? date, period_to: extra.to ?? date, category, odometer: extra.odo ?? null, state,
      suggested: { category: { key: category, by: extra.by ?? 'rule', words: extra.words ?? [] }, period: extra.from ? 'letter' : 'date' } })
  }
  const y = (n: number) => ({ from: `${n}-01-01`, to: `${n}-12-31` })
  cost('o-house', 'Stromabrechnung 2026', '', '', '2026-12-01', 1044.7, 'electricity', 'proposed', { ...y(2026), words: ['strom'] })
  cost('o-house', 'Grundsteuerbescheid 2027', '', '', '2026-11-20', 212, 'property_tax', 'proposed', { words: ['grundsteuer'] })
  cost('o-house', 'Stromabrechnung 2025', 'Stadtwerke Hannover', 'Jahresabrechnung Strom 2025\nAbrechnungszeitraum 01.01.2025 – 31.12.2025\nGesamtbetrag 1.122,40 EUR', '2025-12-03', 1122.4, 'electricity', 'confirmed', y(2025))
  cost('o-house', 'Stromabrechnung 2024', 'Stadtwerke Hannover', 'Jahresabrechnung Strom 2024\nGesamtbetrag 1.198,10 EUR', '2024-12-04', 1198.1, 'electricity', 'confirmed', y(2024))
  cost('o-house', 'Wasser und Abwasser 2025', 'enercity', 'Verbrauchsabrechnung Wasser/Abwasser 2025\nKubikmeter 96\nGesamtbetrag 512,30 EUR', '2026-01-20', 512.3, 'water', 'confirmed', { ...y(2025), by: 'learned', words: ['kubikmeter', 'verbrauchsabrechnung', 'enercity'] })
  cost('o-house', 'Wasser und Abwasser 2024', 'enercity', 'Verbrauchsabrechnung Wasser/Abwasser 2024\nGesamtbetrag 488,00 EUR', '2025-01-18', 488, 'water', 'confirmed', y(2024))
  cost('o-house', 'Abfallgebühren 2026', 'aha Zweckverband', 'Abfallgebühren 2026\nRestabfall 120 l, Bioabfall\nBetrag 286,80 EUR', '2026-01-10', 286.8, 'waste', 'confirmed', y(2026))
  cost('o-house', 'Abfallgebühren 2025', 'aha Zweckverband', 'Abfallgebühren 2025\nBetrag 279,60 EUR', '2025-01-09', 279.6, 'waste', 'confirmed', y(2025))
  cost('o-house', 'Grundsteuer 2026', 'Stadt Hannover', 'Grundsteuerbescheid 2026\nJahresbetrag 848,00 EUR', '2026-01-25', 848, 'property_tax', 'confirmed', y(2026))
  cost('o-house', 'Grundsteuer 2025', 'Stadt Hannover', 'Grundsteuerbescheid 2025\nJahresbetrag 812,00 EUR', '2025-01-24', 812, 'property_tax', 'confirmed', y(2025))
  cost('o-house', 'Wohngebäudeversicherung 2026', 'VHV', 'Wohngebäudeversicherung\nBeitrag 2026: 655,20 EUR', '2025-12-15', 655.2, 'insurance', 'confirmed', y(2026))
  cost('o-house', 'Wohngebäudeversicherung 2025', 'VHV', 'Wohngebäudeversicherung\nBeitrag 2025: 618,90 EUR', '2024-12-12', 618.9, 'insurance', 'confirmed', y(2025))
  cost('o-house', 'Schornsteinfeger 2026', 'Bezirksschornsteinfeger Meier', 'Feuerstättenschau\nBetrag 96,50 EUR', '2026-05-07', 96.5, 'repair')
  cost('o-house', 'Mietvertrag Garage', '', '', '2025-04-01', 60, 'repair', 'ignored')
  cost('o-car', 'TÜV Bericht', '', '', '2026-11-12', 139, 'inspection', 'confirmed', { odo: 61450, words: ['hauptuntersuchung'] })
  cost('o-car', 'Inspektion März 2026', 'Autohaus Meier', 'Werkstatt\nInspektion mit Ölwechsel\nKilometerstand: 54.300 km\nGesamtbetrag 412,80 EUR', '2026-03-10', 412.8, 'workshop', 'confirmed', { odo: 54300 })
  cost('o-car', 'Inspektion Februar 2025', 'Autohaus Meier', 'Werkstatt\nInspektion\nKilometerstand: 41.200 km\nGesamtbetrag 389,00 EUR', '2025-02-14', 389, 'workshop', 'confirmed', { odo: 41200 })
  cost('o-car', 'Winterreifen', 'Reifen Schulze', 'Reifenwechsel, 4 Winterreifen\nKm-Stand 47.900\nBetrag 640,00 EUR', '2025-10-20', 640, 'tyres', 'confirmed', { odo: 47900 })
  cost('o-car', 'Kfz-Steuer 2026', 'Hauptzollamt Hannover', 'Kraftfahrzeugsteuer 2026\nBetrag 142,00 EUR', '2026-04-02', 142, 'vehicle_tax', 'confirmed', y(2026))
  cost('o-car', 'Kfz-Steuer 2025', 'Hauptzollamt Hannover', 'Kraftfahrzeugsteuer 2025\nBetrag 142,00 EUR', '2025-04-03', 142, 'vehicle_tax', 'confirmed', y(2025))
}
const learnedCosts: Record<string, Doc[]> = {
  's-home': [{ key: 'cost:property:water', kind: 'property', kind_name: 'Property', category: 'water', name: 'Water / sewage', words: ['kubikmeter', 'verbrauchsabrechnung', 'enercity', 'zählerstand'], documents: 2, corrected: 0, forgotten: 0 }],
}
const statement = sample('Kontoauszug November camt.053', 'Sparkasse Hannover', '<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08">…', {
  type: 'statement', space: 's-me', date: '2026-11-30', tags: ['Bank'],
  fields: { bank_format: 'camt', account_iban: 'DE89370400440532013000', period_from: '2026-11-01', period_to: '2026-11-30', total: 1408.85, currency: 'EUR', entries: 5, closing_balance: 3218.4, closing_date: '2026-11-30' } })
statement.files[0] = { ...statement.files[0], filename: 'camt053_2026-11.xml', content_type: 'text/plain', pages: null }
docs.push(statement)
const BANK_FILE = { document_id: statement.id, kind: 'statement', format: 'camt', account_iban: 'DE89370400440532013000', holder: null, currency: 'EUR', period_from: '2026-11-01', period_to: '2026-11-30',
  execution_date: null, total: 1408.85, count: 5, closing_balance: 3218.4, closing_date: '2026-11-30', truncated: false, rows: [
    { date: '2026-11-28', amount: -45.9, currency: 'EUR', name: 'HDI Versicherung AG', iban: 'DE44500105175407324931', purpose: 'KFZ-Versicherung 2027 Vertrag KR-445566' },
    { date: '2026-11-27', amount: 2500, currency: 'EUR', name: 'Arbeitgeber GmbH', iban: 'DE75512108001245126199', purpose: 'Gehalt 11/2026' },
    { date: '2026-11-15', amount: -980, currency: 'EUR', name: 'Sparkasse Hannover', iban: null, purpose: 'Darlehen DA 7788 99 Rate 11/2026' },
    { date: '2026-11-05', amount: -60, currency: 'EUR', name: 'Garagen Krause GbR', iban: 'DE02120300000000202051', purpose: 'Miete Garage November' },
    { date: '2026-11-02', amount: -5.25, currency: 'EUR', name: 'Bäckerei Lindenweg', iban: null, purpose: 'Kartenzahlung' }] }

// An XRechnung (UBL XML) on the stack: its values are suggestions "from the e-invoice", the document shows it as a table
const einv = (() => {
  const f = (value: unknown) => ({ value, source: 'einvoice', check: 'found' })
  const d = sample('xrechnung_RE-2026-1187', 'Bürobedarf Lindner GmbH', 'Am Hafen 12\n28195 Bremen\nDE999999999\nDE89370400440532013000\nRE-2026-1187\n2026-12-08\n2027-01-07\n'
    + '991-12345-07\nB-2026-0815\n1 Bürostuhl ergonomisch BS-200 2 249.00 498.00\n2 Druckerpapier A4 500 Blatt PAP-A4 10 4.90 49.00\n547.00 103.93 650.93 EUR', {
    status: 'inbox', space: 's-me', type: 'invoice', date: '2026-12-08', created: '2026-12-13T08:20:00Z',
    fields: { _einvoice: { format: 'ubl', embedded: false, kind: 'invoice', type_code: '380', number: 'RE-2026-1187', warnings: [] } },
    sug: { invoice_number: f('RE-2026-1187'), doc_date: f('2026-12-08'), due_date: f('2027-01-07'), amount: f(650.93), currency: f('EUR'), net_amount: f(547), tax_amount: f(103.93),
      correspondent: { ...f('Bürobedarf Lindner GmbH'), existing: false }, vat_id: f('DE999999999'), iban: f('DE89370400440532013000'), buyer_reference: f('991-12345-07'),
      order_reference: f('B-2026-0815'), doc_type: f('invoice'), tags: [{ name: 'Büro', group: 'Bereich', existing: false, source: 'llm' }] } })
  d.text = d.text.replace(/^[^\n]*\n/, 'Bürobedarf Lindner GmbH\n')
  d.text_source = 'einvoice'
  d.files[0] = { ...d.files[0], filename: 'xrechnung_RE-2026-1187.xml', content_type: 'application/xml', pages: null }
  docs.push(d)
  return d
})()
const EINVOICE = { document_id: einv.id, embedded: false, warnings: [], warning_codes: [], result: {
  format: 'ubl', profile: 'urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0', number: 'RE-2026-1187', type_code: '380', issue_date: '2026-12-08',
  due_date: '2027-01-07', payment_terms: 'Zahlbar innerhalb von 30 Tagen ohne Abzug', currency: 'EUR',
  seller: { name: 'Bürobedarf Lindner GmbH', vat_id: 'DE999999999', tax_number: null, street: 'Am Hafen 12', zip: '28195', city: 'Bremen', country: 'DE', email: null, iban: 'DE89370400440532013000', bic: null },
  buyer: { name: 'Kristian', vat_id: null, tax_number: null, street: 'Lindenweg 3', zip: '30159', city: 'Hannover', country: 'DE', email: null },
  buyer_reference: '991-12345-07', order_reference: 'B-2026-0815',
  lines: [{ pos: '1', text: 'Bürostuhl ergonomisch', description: 'mit Armlehnen', seller_item_id: 'BS-200', qty: 2, unit: 'C62', unit_price: 249, net: 498, tax_rate: 19, tax_category: 'S' },
    { pos: '2', text: 'Druckerpapier A4 500 Blatt', description: null, seller_item_id: 'PAP-A4', qty: 10, unit: 'C62', unit_price: 4.9, net: 49, tax_rate: 19, tax_category: 'S' }],
  tax_groups: [{ rate: 19, basis: 547, tax: 103.93, category: 'S' }], totals: { net: 547, tax: 103.93, gross: 650.93, due: 650.93 }, source: 'xml', confidence: 1 } }

/** A picture that looks like a payment QR code (the demo has no code generator). */
function demoCode(seed: string): string {
  let h = 0
  for (const c of seed) h = (h * 31 + c.charCodeAt(0)) >>> 0
  const cells: string[] = []
  for (let y = 0; y < 25; y++) for (let x = 0; x < 25; x++) {
    const finder = (x < 7 && y < 7) || (x > 17 && y < 7) || (x < 7 && y > 17)
    const on = finder ? (x % 6 === 0 || y % 6 === 0 || (x % 6 >= 2 && x % 6 <= 4 && y % 6 >= 2 && y % 6 <= 4) || (x > 17 && ((x - 18) % 6 === 0))) : ((h >>> ((x * 7 + y * 13) % 31)) ^ (x * y)) & 1
    if (on) cells.push(`<rect x="${x + 2}" y="${y + 2}" width="1" height="1"/>`)
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 29 29" width="190" height="190"><rect width="29" height="29" fill="#fff"/><g fill="#000">${cells.join('')}</g></svg>`
}

function objectOut(o: Doc): Doc {
  const kind = KINDS.find(k => k.id === o.kind_id)!
  const docsOf = docs.filter(d => !d.deleted_at && d.space_id === o.space_id && d.tags.some((t: Tag) => t.name === o.tag))
  const costs = COSTS.filter(c => c.object_id === o.id && docsOf.some(d => d.id === c.document_id))
  const total = (year: number) => { const v = costs.filter(c => c.state === 'confirmed' && Number(String(c.period_to).slice(0, 4)) === year); return v.length ? v.reduce((a, c) => a + c.amount, 0) : null }
  return { ...o, kind: kind.code, kind_name: kind.name, reference: kind.reference, tag_id: tag(o.tag)?.id ?? null, documents: docsOf.length, proposed: costs.filter(c => c.state === 'proposed').length,
    this_year: total(2026), last_year: total(2025), writable: true, _docs: docsOf, _costs: costs }
}

function objectDetail(o: Doc): Doc {
  const { _docs, _costs, ...out } = objectOut(o)
  const values: Record<string, Record<string, number>> = {}, km: Record<string, number> = {}, per: Record<string, number> = {}
  for (const c of _costs as Doc[]) {
    if (c.state !== 'confirmed') continue
    const y = String(c.period_to).slice(0, 4)
    values[y] = values[y] ?? {}
    values[y][c.category] = Math.round(((values[y][c.category] ?? 0) + c.amount) * 100) / 100
  }
  const years = Object.keys(values).map(Number).sort((a, b) => b - a)
  const totals = Object.fromEntries(years.map(y => [y, Math.round(Object.values(values[y]).reduce((a, b) => a + b, 0) * 100) / 100]))
  const readings = (_costs as Doc[]).filter(c => c.state === 'confirmed' && c.odometer).map(c => [String(c.period_to), c.odometer as number] as [string, number]).sort()
  for (const y of years) {
    const inside = readings.filter(([d]) => d.startsWith(String(y))).map(([, n]) => n), before = readings.filter(([d]) => d < `${y}`).map(([, n]) => n)
    if (inside.length && Math.max(...inside) > (before.at(-1) ?? inside[0])) km[y] = Math.max(...inside) - (before.at(-1) ?? inside[0])
    if (out.reference === 'area' && o.area) per[y] = Math.round(totals[y] / o.area * 100) / 100
    if (out.reference === 'odometer' && km[y]) per[y] = Math.round(totals[y] / km[y] * 10000) / 100
  }
  const cats = [...new Set(years.flatMap(y => Object.keys(values[y])))]
  const order = KINDS.find(k => k.id === o.kind_id)!.categories.map((c: Doc) => c.key)
  cats.sort((a, b) => order.indexOf(a) - order.indexOf(b))
  return { ...out, documents_list: _docs, costs: (_costs as Doc[]).map(c => ({ ...c, title: docs.find(d => d.id === c.document_id)?.title ?? '', doc_date: docs.find(d => d.id === c.document_id)?.doc_date })),
    table: { years, categories: cats, values, totals, per_unit: per, km, currency: 'EUR' } }
}

function objectRoutes(method: string, path: string, q: URLSearchParams, b: Doc): Response | null {
  let m: RegExpMatchArray | null
  if (path === '/object-kinds' && method === 'GET') return json({ items: KINDS })
  if (path === '/object-kinds' && method === 'POST') {
    const k = KINDS.find(x => x.id === b.id) ?? { id: uid(), code: String(b.name).toLowerCase(), name: b.name, reference: b.reference ?? null, builtin: false, categories: [] }
    k.categories = [...k.categories.filter((c: Doc) => c.builtin), ...(b.categories ?? []).map((c: Doc) => ({ key: c.key ?? String(c.name).toLowerCase(), name: c.name, match: c.match ?? null, builtin: false }))]
    if (!KINDS.includes(k)) KINDS.push(k)
    return json(k)
  }
  if (path === '/objects' && method === 'GET') return json({ items: OBJECTS.map(o => { const { _docs, _costs, ...x } = objectOut(o); void _docs; void _costs; return x }) })
  if (path === '/objects' && method === 'POST') {
    let o = OBJECTS.find(x => x.id === b.id)
    if (!o) {
      const name = String(b.tag || b.name)
      if (!tags.some(t => t.name === name)) tags.push({ id: uid(), name, kind: 'label', group: 'Objekte', color: '#00796B', matching: 'auto', match: null })
      o = { id: uid(), kind_id: b.kind_id, space_id: b.space_id || 's-me', tag: name }
      OBJECTS.push(o)
    }
    Object.assign(o, { name: b.name, address: b.address ?? null, plate: b.plate ? String(b.plate).toUpperCase() : null, area: b.area ?? null, note: b.note ?? null })
    return json(objectDetail(o))
  }
  if ((m = path.match(/^\/objects\/([^/]+)\/export$/))) {
    const o = OBJECTS.find(x => x.id === m![1])
    if (!o) return json({ detail: 'Object not found.', code: 'object_not_found' }, 404)
    const d = objectDetail(o), t = d.table
    const rows = q.get('detail') === 'true'
      ? [['document_id', 'title', 'period_from', 'period_to', 'category', 'amount', 'currency', 'odometer', 'state'], ...d.costs.map((c: Doc) => [c.document_id, c.title, c.period_from, c.period_to, c.category, c.amount, c.currency, c.odometer ?? '', c.state])]
      : [['category', ...t.years], ...t.categories.map((k: string) => [k, ...t.years.map((y: number) => t.values[y][k] ?? '')]), ['total', ...t.years.map((y: number) => t.totals[y])]]
    return json({ filename: `${o.name}_${q.get('detail') === 'true' ? 'costs' : 'table'}.csv`, csv: rows.map(r => r.join(';')).join('\n') + '\n' })
  }
  if ((m = path.match(/^\/objects\/([^/]+)$/))) {
    const i = OBJECTS.findIndex(x => x.id === m![1])
    if (i < 0) return json({ detail: 'Object not found.', code: 'object_not_found' }, 404)
    if (method === 'DELETE') { OBJECTS.splice(i, 1); return json({ ok: true }) }
    return json(objectDetail(OBJECTS[i]))
  }
  if ((m = path.match(/^\/object-costs\/([^/]+)$/))) {
    const c = COSTS.find(x => x.id === m![1])
    if (!c) return json({ detail: 'Not found' }, 404)
    for (const k of ['amount', 'period_from', 'period_to', 'category', 'odometer', 'state']) if (b[k] !== undefined) c[k] = b[k]
    for (const k of b.clear ?? []) c[k] = null
    return json({ ...c, title: docs.find(d => d.id === c.document_id)?.title ?? '' })
  }
  return null
}

function pagePicture(d: Doc, angle = 0): string {
  const key = `${d.id}:${angle}`
  if (pictures.has(key)) return pictures.get(key)!
  const c = document.createElement('canvas')
  const side = angle === 90 || angle === 270
  c.width = (side ? 877 : 620) * SHARP; c.height = (side ? 620 : 877) * SHARP
  const g = c.getContext('2d')!
  g.scale(SHARP, SHARP)  // twice the size, as formPicture
  g.translate(c.width / SHARP / 2, c.height / SHARP / 2); g.rotate(angle * Math.PI / 180); g.translate(-310, -438.5)  // turned as shown (document.rotate)
  g.fillStyle = '#fff'; g.fillRect(0, 0, 620, 877)
  g.fillStyle = '#0b3d91'; g.font = 'bold 26px system-ui'; g.fillText(d.correspondent || String(d.text ?? '').split('\n')[0] || d.title, 50, 80)
  g.fillStyle = '#1B2330'; g.font = '600 20px system-ui'; g.fillText(d.title, 50, 140)
  g.font = '16px system-ui'
  String(d.text ?? '').split('\n').slice(1).forEach((line, i) => g.fillText(line, 50, 190 + i * 30))
  g.fillStyle = '#EEF1F5'
  for (let i = 0; i < 12; i++) g.fillRect(50, 340 + i * 30, 420 + ((i * 37) % 100), 10)
  const url = c.toDataURL('image/jpeg', 0.9)
  pictures.set(key, url)
  return url
}

/** Image and file URLs the UI puts into <img>/<a>: answered here, since no server exists. */
export function demoUrl(path: string): string {
  const m = path.match(/documents\/([^/]+)\/(?:page\/(\d+)|thumbnail|as-shown\.pdf)/)  // as shown: the demo's picture, turned
  if (m) { const d = docs.find(x => x.id === m[1]); if (d) return d._picture ?? (d.form_fields ? formPicture(d) : pagePicture(d, Number(d.rotation?.[m[2] ?? '1'] ?? 0))) }
  const f = path.match(/files\/([^/?]+)/)
  if (f) {
    if (blobs.has(f[1])) return URL.createObjectURL(blobs.get(f[1])!)
    const d = docs.find(x => x.files.some((y: Doc) => y.id === f[1]))
    if (d) return pagePicture(d)
  }
  return path
}

const visible = (d: Doc) => SPACES.some(s => s.id === d.space_id)
const summary = (d: Doc) => { const { text: _t, files: _f, suggestions: _s, fields: _fi, note: _n, _custom: _c, _merge: _mg, ...rest } = d; return { ...rest, asn_label: asnLabel(d), custom_fields: customOf(d).filter(c => c.value != null) } } // eslint-disable-line @typescript-eslint/no-unused-vars
const full = (d: Doc) => { const { _merge: _mg, ...rest } = d; return { ...rest, asn_label: asnLabel(d), custom_fields: customOf(d), deadlines: deadlinesOf(d) } } // eslint-disable-line @typescript-eslint/no-unused-vars

// The built-in types and words that mean them (searchterms.type_codes), for the prefixes art:/type: and count questions
const DEMO_TYPES: Record<string, string[]> = { invoice: ['rechnung', 'invoice'], contract: ['vertrag', 'verträge', 'contract'], letter: ['brief', 'letter'],
  receipt: ['beleg', 'quittung', 'receipt'], statement: ['kontoauszug', 'statement'], reminder: ['mahnung', 'zahlungserinnerung', 'reminder'], tax: ['steuer', 'tax'], other: ['sonstig', 'other'] }
const PREFIX = /(?<!\S)(-?)(tag|schlagwort|korrespondent|correspondent|von|from|art|type|typ|jahr|year|bereich|space|asn):(?:"([^"]*)"|(\S*))/gi

/** The search prefixes of the demo (searchterms.apply_prefixes): tag:, korrespondent:, art:, jahr:, bereich:, asn:. */
function prefixed(raw: string, out: Doc[], tagged: (d: Doc, names: string[]) => boolean): [string, Doc[]] {
  for (const m of raw.matchAll(PREFIX)) {
    const [neg, key, v] = [m[1], m[2].toLowerCase(), (m[3] ?? m[4] ?? '').toLowerCase()]
    if (!v) continue
    if (/^(tag|schlagwort)$/.test(key)) out = out.filter(d => (neg ? !tagged(d, [v]) : tagged(d, [v])))
    else if (/^(korrespondent|correspondent|von|from)$/.test(key)) out = out.filter(d => String(d.correspondent ?? '').toLowerCase().includes(v))
    else if (/^(art|type|typ)$/.test(key)) out = out.filter(d => d.doc_type === v || (DEMO_TYPES[d.doc_type] ?? []).some(w => v.startsWith(w) || w.startsWith(v)))
    else if (/^(jahr|year)$/.test(key)) out = out.filter(d => String(d.doc_date ?? '').startsWith(v))
    else if (/^(bereich|space)$/.test(key)) out = out.filter(d => (SPACES.find(x => x.id === d.space_id)?.name ?? '').toLowerCase().includes(v))
    else if (key === 'asn') out = out.filter(d => String(d.asn ?? '') === v.replace(/\D/g, '').replace(/^0+/, ''))
  }
  return [raw.replace(PREFIX, ' '), out]
}

function list(q: URLSearchParams) {
  const want = q.getAll('tags').concat(q.getAll('tag'))
  let out = docs.filter(d => visible(d) && (q.get('trash') === 'true' || q.get('trash') === '1' ? d.deleted_at : !d.deleted_at))
  out = q.get('space_id') ? out.filter(d => d.space_id === q.get('space_id')) : out.filter(d => d.space_id !== 's-inbox')
  if (q.get('status')) out = out.filter(d => d.status === q.get('status'))
  if (q.get('correspondent')) out = out.filter(d => d.correspondent === q.get('correspondent'))
  if (q.get('doc_type')) out = out.filter(d => d.doc_type === q.get('doc_type'))
  if (q.getAll('correspondents').length) out = out.filter(d => q.getAll('correspondents').includes(d.correspondent))
  if (q.getAll('doc_types').length) out = out.filter(d => q.getAll('doc_types').includes(d.doc_type))
  const exact = q.get('tags_exact') === 'true'
  const tagged = (d: Doc, names: string[]) => { const ids = tagIds(names, exact); return d.tags.some((t: Tag) => ids.has(t.id)) }
  if (q.getAll('tags_any').length) out = out.filter(d => tagged(d, q.getAll('tags_any')))
  if (q.getAll('tags_not').length) out = out.filter(d => !tagged(d, q.getAll('tags_not')))
  if (q.get('date_from')) out = out.filter(d => d.doc_date && d.doc_date >= q.get('date_from')!)
  if (q.get('date_to')) out = out.filter(d => d.doc_date && d.doc_date <= q.get('date_to')!)
  if (q.get('todo') === 'true') out = out.filter(d => d.tags.some((t: Tag) => t.name === 'todo'))
  if (q.get('incomplete') === 'true') out = out.filter(d => (d.incomplete ?? []).some((x: Doc) => x.role === 'incomplete' && docs.some(o => o.id === x.id && !o.deleted_at)))
  if (q.get('duplicates') === 'true') out = out.filter(d => (d.duplicates ?? []).length > 0)
  out = out.filter(d => want.every(w => tagged(d, [w])))
  const [rest, kept] = prefixed(q.get('q') ?? '', out, tagged)
  out = kept
  const words = rest.toLowerCase().split(/\s+/).filter(Boolean)
  out = out.filter(d => words.every(w => `${d.title} ${d.text} ${d.correspondent} ${d.tags.map((t: Tag) => t.name).join(' ')}`.toLowerCase().includes(w)))
  const offset = Number(q.get('offset') ?? 0), limit = Number(q.get('limit') ?? 200)
  const total = out.length
  out = out.slice(offset, offset + limit)
  return { total, items: out.map(d => ({ ...summary(d), snippet: words.length ? String(d.text).split('\n').find((l: string) => words.some(w => l.toLowerCase().includes(w))) ?? null : null })) }
}

// --- batch editing (document.batch, workflow.apply_existing) in the browser: preview, run, undo ---------------------
const batches = new Map<string, Doc>()
const snap = (d: Doc) => ({ tags: d.tags.map((t: Tag) => t.name), doc_type: d.doc_type, correspondent: d.correspondent, space_id: d.space_id, destroy_after: d.destroy_after ?? null, deleted_at: d.deleted_at })
function batchCheck(d: Doc | undefined, a: Doc): [string, string | null, string[]] {
  if (!d || !visible(d)) return ['skip', 'not_found', []]
  if (d.space_id === 's-firm' && a.type === 'delete') return ['skip', 'no_right', []]  // demo: the firm's documents are only filed, never deleted here
  if (d.deleted_at) return a.type === 'delete' ? ['same', null, []] : ['skip', 'in_trash', []]
  const has = (n: string) => d.tags.some((t: Tag) => t.name.toLowerCase() === n.toLowerCase())
  if (a.type === 'tag') { const ch = [...(a.add ?? []).filter((n: string) => !has(n)).map((n: string) => `tag+:${n}`), ...(a.remove ?? []).filter(has).map((n: string) => `tag-:${n}`)]; return [ch.length ? 'change' : 'same', null, ch] }
  if (a.type === 'doc_type' || a.type === 'correspondent') return (d[a.type] ?? '') === (a.value ?? '') ? ['same', null, []] : ['change', null, [`${a.type}:${a.value}`]]
  if (a.type === 'object') { const o = OBJECTS.find(x => x.id === a.object_id); if (!o || o.space_id !== d.space_id) return ['skip', 'object_other_space', []]; return has(o.tag) ? ['same', null, []] : ['change', null, [`tag+:${o.tag}`]] }
  if (a.type === 'move') return d.space_id === a.space_id ? ['same', null, []] : ['change', null, [`move:${a.space_id}`]]
  if (a.type === 'retention') return d.destroy_after === a.destroy_after ? ['same', null, []] : d.destroy_after && d.destroy_after > a.destroy_after ? ['skip', 'retention_shorten', []] : ['change', null, [`destroy_after:${a.destroy_after}`]]
  if (a.type === 'workflow') { const wf = workflows.find(w => w.id === a.workflow_id); const ok = (wf?.conditions ?? []).every((c: Doc) => c.field !== 'tag' || (c.op === 'has') === has(String(c.value)))
    if (!ok) return ['skip', 'conditions', []]
    const ch = (wf?.actions ?? []).flatMap((x: Doc) => x.type === 'add_tags' ? x.tags.filter((n: string) => !has(n)).map((n: string) => `tag+:${n}`) : x.type === 'remove_tags' ? x.tags.filter(has).map((n: string) => `tag-:${n}`) : [])
    return [ch.length ? 'change' : 'same', null, ch] }
  return ['change', null, [a.type]]
}
function batchApply(d: Doc, a: Doc) {
  if (a.type === 'tag') { addTags(d, a.add ?? [], null); d.tags = d.tags.filter((t: Tag) => !(a.remove ?? []).includes(t.name)) }
  if (a.type === 'doc_type' || a.type === 'correspondent') { d[a.type] = a.value || null; if (a.type === 'correspondent' && a.value) corrs.add(a.value) }
  if (a.type === 'object') addTags(d, [OBJECTS.find(x => x.id === a.object_id)!.tag], null)
  if (a.type === 'move') d.space_id = a.space_id
  if (a.type === 'retention') d.destroy_after = a.destroy_after
  if (a.type === 'delete') d.deleted_at = now()
  if (a.type === 'workflow') for (const x of workflows.find(w => w.id === a.workflow_id)?.actions ?? []) {
    if (x.type === 'add_tags') addTags(d, x.tags, null, 'rule')
    if (x.type === 'remove_tags') d.tags = d.tags.filter((t: Tag) => !x.tags.includes(t.name))
  }
}
function batchOut(bt: Doc, status: string, rows: Doc[]) {
  const reasons: Record<string, number> = {}
  rows.filter(r => r.outcome === 'skip' || ['changed_since'].includes(r.outcome)).forEach(r => { reasons[r.reason] = (reasons[r.reason] ?? 0) + 1 })
  const n = (o: string[]) => rows.filter(r => o.includes(r.outcome)).length
  return { id: bt.id, command: bt.command, status, actions: bt.actions, workflow_id: bt.actions[0]?.workflow_id ?? null, total: bt.ids.length, done: bt.ids.length,
    change: n(['change', 'undone']), same: n(['same']), skip: n(['skip', 'changed_since']), reasons,
    per_action: bt.actions.map((a: Doc) => ({ type: a.type, change: n(['change']), same: n(['same']), skip: n(['skip']) })),
    items: rows.slice(0, 500).map(r => ({ id: r.id, title: r.title, outcome: r.outcome, reason: r.reason, changes: r.changes ?? [] })), truncated: rows.length > 500,
    not_undoable: bt.actions.filter((a: Doc) => a.type === 'reread').map((a: Doc) => a.type), for_agents: bt.actions.some((a: Doc) => ['delete', 'move'].includes(a.type)) ? 'propose' : 'write',
    undo: bt.undo ?? null }
}
function batchRoutes(method: string, path: string, b: Doc): Response | null {
  let m: RegExpMatchArray | null
  const wf = path.match(/^\/workflows\/([^/]+)\/apply$/)
  if ((path === '/documents/batch' || wf) && method === 'POST') {
    let bt: Doc
    if (b.preview_id) { bt = batches.get(b.preview_id)!; if (!bt || bt.status !== 'preview') return json({ detail: 'The preview is gone; preview again.', code: 'preview_gone' }, 409) }
    else {
      const actions = wf ? [{ type: 'workflow', workflow_id: wf[1] }] : b.actions ?? []
      const ids = wf ? docs.filter(d => visible(d) && !d.deleted_at && d.space_id !== 's-inbox').map(d => d.id)
        : b.ids?.length ? b.ids : list(new URLSearchParams(Object.entries({ ...b.filter, limit: 10000 }).flatMap(([k, v]) => Array.isArray(v) ? v.map(x => [k, String(x)]) : v === undefined || v === null ? [] : [[k, String(v)]]))).items.map((d: Doc) => d.id)
      bt = { id: uid(), command: wf ? 'workflow.apply_existing' : 'document.batch', actions, ids, status: 'preview' }
      if (wf) bt.ids = bt.ids.filter((id: string) => batchCheck(docs.find(d => d.id === id), actions[0])[1] !== 'conditions')
    }
    const rows = bt.ids.map((id: string) => {
      const d = docs.find(x => x.id === id)
      const checks = bt.actions.map((a: Doc) => batchCheck(d, a))
      const skip = checks.find((c: Doc) => c[0] === 'skip')
      return { id, title: d && visible(d) ? d.title : null, outcome: skip ? 'skip' : checks.some((c: Doc) => c[0] === 'change') ? 'change' : 'same', reason: skip?.[1] ?? null, changes: checks.flatMap((c: Doc) => c[2]) }
    })
    if (b.dry_run) { batches.set(bt.id, bt); return json(batchOut(bt, 'preview', rows)) }
    bt.status = 'done'; bt.items = []
    for (const r of rows) {
      const d = docs.find(x => x.id === r.id)
      if (r.outcome !== 'change' || !d) continue
      const before = snap(d)
      bt.actions.forEach((a: Doc) => batchApply(d, a))
      bt.items.push({ id: d.id, before, after: snap(d) })
    }
    bt.rows = rows
    batches.set(bt.id, bt)
    return json(batchOut(bt, 'done', rows))
  }
  if ((m = path.match(/^\/batches\/([^/]+)$/))) { const bt = batches.get(m[1]); return bt ? json(batchOut(bt, bt.status, bt.rows ?? [])) : json({ detail: 'Batch not found.', code: 'not_found' }, 404) }
  if ((m = path.match(/^\/batches\/([^/]+)\/undo$/)) && method === 'POST') {
    const bt = batches.get(m[1])
    if (!bt) return json({ detail: 'Batch not found.', code: 'not_found' }, 404)
    if (bt.status === 'undone') return json({ detail: 'This batch was undone already.', code: 'already_undone' }, 409)
    const rows = bt.items.map((it: Doc) => {
      const d = docs.find(x => x.id === it.id)!
      const same = JSON.stringify(snap(d)) === JSON.stringify(it.after)
      if (same && !b.dry_run) {
        d.tags = it.before.tags.map((n: string) => ({ ...(tags.find(t => t.name === n) ?? tag('todo')), source: 'user' }))
        Object.assign(d, { doc_type: it.before.doc_type, correspondent: it.before.correspondent, space_id: it.before.space_id, destroy_after: it.before.destroy_after, deleted_at: it.before.deleted_at })
      }
      return { id: d.id, title: d.title, outcome: same ? 'undone' : 'changed_since', reason: same ? null : 'changed_since' }
    })
    if (!b.dry_run) { bt.status = 'undone'; bt.undo = { undone: rows.filter((r: Doc) => r.outcome === 'undone').length, same: 0, left: rows.filter((r: Doc) => r.outcome !== 'undone').length, reasons: {} } }
    return json(batchOut(bt, b.dry_run ? 'undo_preview' : 'undone', rows))
  }
  return null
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

// The statistics page (stats.overview) with invented, plausible numbers for a household and a small firm over the years:
// a seeded pseudo-random walk, so the demo shows the same picture every time; one space or a range of years scales it.
function demoStats(q: URLSearchParams): Doc {
  let seed = 7
  const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646 }
  const year = new Date().getFullYear()
  const years = Array.from({ length: 7 }, (_, i) => year - 6 + i)
  const y0 = Number(q.get('year_from')) || years[0], y1 = Number(q.get('year_to')) || year
  const space = q.get('space_id')
  const scale = space === 's-firm' ? 0.45 : space === 's-home' ? 0.35 : space === 's-me' ? 0.2 : 1
  const kind = y1 - y0 + 1 <= 3 ? 'month' : 'year'
  const months = years.flatMap(y => Array.from({ length: 12 }, (_, m) => `${y}-${String(m + 1).padStart(2, '0')}`))
  const cur = new Date().toISOString().slice(0, 7)
  const base = months.map((p, i) => p > cur ? 0 : Math.round((38 + 10 * Math.sin(i / 2.1) + (p.endsWith('-01') ? 22 : 0) + rnd() * 18) * scale))
  const inRange = (p: string) => Number(p.slice(0, 4)) >= y0 && Number(p.slice(0, 4)) <= y1
  const monthly = months.filter(inRange).map(p => { const i = months.indexOf(p); return { period: p, dated: base[i], added: p > cur ? 0 : Math.round((base[i - 1] ?? base[i]) * (p.slice(0, 4) === String(years[0]) ? 2.2 : 0.8) + rnd() * 12 * scale) } })
  const per = kind === 'month' ? monthly : Array.from({ length: y1 - y0 + 1 }, (_, i) => String(y0 + i)).map(y => ({ period: y,
    dated: monthly.filter(x => x.period.startsWith(y)).reduce((a, x) => a + x.dated, 0), added: monthly.filter(x => x.period.startsWith(y)).reduce((a, x) => a + x.added, 0) }))
  const total = monthly.reduce((a, x) => a + x.dated, 0)
  const share = (f: number) => Math.round(total * f)
  const types = [['invoice', 'Invoice', 0.31], ['letter', 'Letter', 0.17], ['receipt', 'Receipt', 0.12], ['statement', 'Statement', 0.1], ['contract', 'Contract', 0.06],
    ['insurance', 'Insurance', 0.05], ['tax', 'Tax', 0.04], ['payslip', 'Payslip', 0.04], ['credit_note', 'Credit note', 0.02], ['reminder', 'Payment reminder', 0.01]] as const
  const corr = [['Stadtwerke Hannover', 0.09], ['HUK-Coburg', 0.05], ['Sparkasse Hannover', 0.05], ['Finanzamt Hannover-Nord', 0.035], ['Telekom', 0.03], ['Muster Elektro GmbH', 0.025],
    ['AOK Niedersachsen', 0.02], ['Allianz', 0.018], ['Bürobedarf Weber', 0.015], ['Autohaus Linden', 0.012]] as const
  const treeTags = [['Haus', '#1F6FD1', 0.24, 2], ['Haus › Nebenkosten', '#1F6FD1', 0.15, 1], ['Versicherung', '#A86400', 0.12, 1], ['Bank', '#6A1B9A', 0.1, 0], ['Haus › Nebenkosten › Strom', '#1F6FD1', 0.08, 0],
    ['Auto', '#2E7D32', 0.07, 0], ['Gesundheit', '#C62828', 0.05, 0], ['Versicherung › Kfz', '#A86400', 0.04, 0], ['Haus › Garage', '#1F6FD1', 0.02, 0]] as const
  const amount = (cur: string, avg: number, f: number) => {
    const rows = per.map(x => { const n = Math.round(x.dated * f); const credits = -Math.round(n * 0.04 * avg * 100) / 100; return { period: x.period, count: n, credits, total: Math.round((n * avg * (0.8 + rnd() * 0.4) + credits) * 100) / 100 } })
    const ys = Array.from({ length: y1 - y0 + 1 }, (_, i) => String(y0 + i)).map(y => { const r = rows.filter(x => x.period.startsWith(y)); return { period: y, count: r.reduce((a, x) => a + x.count, 0), credits: Math.round(r.reduce((a, x) => a + x.credits, 0) * 100) / 100, total: Math.round(r.reduce((a, x) => a + x.total, 0) * 100) / 100 } })
    return { currency: cur, total: Math.round(ys.reduce((a, x) => a + x.total, 0) * 100) / 100, count: ys.reduce((a, x) => a + x.count, 0), periods: rows, years: ys }
  }
  const docs = Math.round(5400 * scale)
  return {
    total, undated: Math.round(64 * scale), year_from: y0, year_to: y1, years, period: kind, per_period: per,
    types: types.map(([code, name, f]) => ({ id: `dt-${code}`, code, name, count: share(f) })), untyped: share(0.08),
    correspondents: corr.map(([name, f], i) => ({ id: `c-${i}`, name, count: share(f) })), no_correspondent: share(0.11),
    tags: treeTags.map(([path, color, f, below], i) => ({ id: `t-${i}`, name: path.split(' › ').pop(), path, color, count: share(f), own: share(below ? f * 0.3 : f), below })),
    amounts: [amount('EUR', 186, 0.42), ...(space === 's-home' || space === 's-me' ? [] : [amount('CHF', 240, 0.015)])],
    due: { next30: Math.round(9 * scale) || 1, next90: Math.round(23 * scale) || 2, overdue_unpaid: space === 's-me' ? 0 : 2 },
    stack: { size: 15 + (docs % 4), oldest_days: 41 + 70 * (docs % 4), ages: { week: 9, month: 4, quarter: 2, older: docs % 4 } },
    storage: { bytes: Math.round(docs * 412_000), files: Math.round(docs * 1.08), documents: docs },
    recognition: { used: Math.round(3120 * scale), corrected: Math.round(286 * scale), accepted_share: 1 - 286 / 3120 },
    text_sources: { textlayer: share(0.46), ocr: share(0.43), ai_ocr: share(0.07), mixed: share(0.03), none: share(0.01) }, computed_at: new Date().toISOString(),
  }
}

async function handle(method: string, path: string, q: URLSearchParams, body: unknown): Promise<Response> {
  const b = (body ?? {}) as Doc
  let m: RegExpMatchArray | null
  if (path === '/me') return json({ ...ME, spaces: SPACES, max_upload_mb: 100 })
  if (path === '/stats') return json(demoStats(q))
  if (path === '/account/language') { Object.assign(ME, { lang: b.lang }); return json({ ...ME, spaces: SPACES }) }
  // --- sign-in, passwords, people, quarantine, sign-in messages (contract B, H, W5) ---
  if (path === '/auth/options') return json({ password: true, oidc: null })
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
    else if (sp) {  // like the server: a member's access changes, a new one is added
      const had = sp.members.find(x => x.user_id === b.user_id)
      if (had) had.access = b.access
      else sp.members.push({ user_id: b.user_id, name: USERS.find(u => u.id === b.user_id)?.name ?? b.user_id, access: b.access })
    }
    return json({ ok: true })
  }
  if (path === '/quarantine') return json({ items: held })
  if ((m = path.match(/^\/quarantine\/([^/]+)\/(release|discard)$/))) {
    const i = held.findIndex(x => x.id === m![1])
    if (i < 0) return json({ detail: 'Not found' }, 404)
    if (m[2] === 'release' && held[i].app_file) return json({ detail: 'This file belongs to the ERP: only the ERP releases it. You may discard it.', code: 'app_owned' }, 409)
    const [h] = held.splice(i, 1)
    if (m[2] === 'discard') return new Response(null, { status: 204 })
    if (h.user !== ME.name) return json({ document_id: uid(), readable: false, space_name: h.user })  // went to the sender's stack (M7)
    const d = sample(h.filename, '', '(Demo: released from quarantine)', { status: 'inbox', source: h.source, type: null, created: now() })
    docs.unshift(d)
    return json({ document_id: d.id, readable: true, space_name: ME.name })
  }
  if (path === '/auth/notifications') return json({ items: notifications })
  if ((m = path.match(/^\/proposals\/([^/]+)\/decide$/))) {
    const i = proposals.findIndex(x => x.id === m![1])
    if (i < 0) return json({ detail: 'Not found' }, 404)
    const [p] = proposals.splice(i, 1)
    if (b.accept && p.command === 'document.batch') {  // runs the batch it proposed, answers with the batch (Undo)
      const out = await batchRoutes('POST', '/documents/batch', { ...p.payload })!.json()
      return json({ ...p, status: 'done', result: { batch_id: out.id, status: out.status, change: out.change, skip: out.skip } })
    }
    if (b.accept && p.command === 'document.incomplete_accept') {  // with the person's choice (input.choose), as on the document page
      const r = await handle('POST', `/documents/${p.payload.id}/incomplete-accept`, new URLSearchParams(), { other_id: p.payload.other_id, choose: b.input?.choose ?? {} })
      if (!r.ok) { proposals.splice(i, 0, p); return r }
      return json({ ...p, status: 'done', payload: { ...p.payload, choose: b.input?.choose ?? {} } })
    }
    const d = docs.find(x => x.id === p.document_id)
    if (b.accept && d && p.command === 'document.delete') d.deleted_at = now()
    if (b.accept && d && p.command === 'document.tag') addTags(d, p.payload.add ?? [], null, 'ai')
    return json({ ok: true })
  }
  const notHere = () => json({ detail: 'Not available in the demo.' }, 400)
  // --- newer pages: AI, agent, objects, paper (read-only sample data) ---
  if (path === '/ai' && method === 'GET') {
    const job = (j: string, x: Doc = {}) => ({ job: j, protocol: 'openai', url: '', model: '', has_key: false, external: false, external_ok: false, ready: false, source: 'off', preset: '', agent: '', agent_mcp: false, agent_ocr: 'weak', ...x })
    return json({ jobs: [job('chat', { url: 'http://llm:8080/v1', model: 'local', ready: true, source: 'compose' }), job('ask', { url: 'http://llm:8080/v1', model: 'local', ready: true, source: 'chat' }), job('ocr'), job('embed', { url: 'http://embed:8080/v1', model: 'embed', ready: true, source: 'compose' })],
      presets: { local: { label: 'Lokal (Compose: llama.cpp)', protocol: 'openai', url: { chat: 'http://llm:8080/v1', ocr: 'http://ocr:8080/v1', embed: 'http://embed:8080/v1' }, model: { chat: 'local', ocr: 'ocr', embed: 'embed' } },
        anthropic: { label: 'Claude (Anthropic)', protocol: 'anthropic', url: 'https://api.anthropic.com', model: { chat: 'claude-opus-5-5', ocr: 'claude-opus-5-5' } },
        agent: { label: 'Agent (Abo): Claude Code, Codex, OpenCode', protocol: 'agent', url: '', model: {}, jobs: ['chat', 'ask', 'ocr'] }, off: { label: 'Aus', protocol: 'openai', url: '', model: {} } } })
  }
  if (path === '/agent' && method === 'GET') return json({ agent: 'claude', node: true, installed: false, version: null, isolated: true, reachable: true, restricted: true, restriction_note: '', restriction_detail: '', terminal: { action: '', running: false, output: '' },
    agents: { claude: { label: 'Claude Code (Claude-Abo)', models: ['', 'haiku', 'sonnet', 'opus'], installed: false }, codex: { label: 'Codex (ChatGPT-Abo)', models: [''], installed: false } } })
  if (path === '/dav-access' || path === '/dav-access/settings') {
    if (path === '/dav-access/settings') dav.levels = String(b.levels ?? '')
    else if (method === 'POST') { dav.enabled = true; dav.password = `demo-${uid().slice(0, 8)}-${uid().slice(0, 8)}` }
    else if (method === 'DELETE') Object.assign(dav, { enabled: false, password: null, levels: '' })
    return json({ enabled: dav.enabled, urls: [`${location.origin}/dav/`], user: ME.login, password: dav.password, levels: dav.levels, show_minutes: 10, max_upload_mb: 100 })
  }
  if (path === '/search/terms') {
    const key = String(q.get('key') ?? ''), want = (q.get('q') ?? '').toLowerCase()
    const pool = /^(tag|tags|schlagwort)$/.test(key) ? tags.filter(t => t.kind === 'label').map(t => t.name)
      : /^(correspondent|korrespondent|von|from)$/.test(key) ? [...corrs]
      : /^(type|art|typ|dokumentart)$/.test(key) ? Object.values(DEMO_TYPES).map(w => w[0][0].toUpperCase() + w[0].slice(1))
      : /^(space|bereich)$/.test(key) ? SPACES.filter(x => x.kind !== 'inbox').map(x => x.name)
      : /^(year|jahr)$/.test(key) ? Array.from({ length: 8 }, (_, i) => String(new Date().getFullYear() - i)) : []
    const hits = [...new Set(pool)].filter(n => n.toLowerCase().includes(want)).sort((a, b) => Number(!a.toLowerCase().startsWith(want)) - Number(!b.toLowerCase().startsWith(want)) || a.length - b.length)
    return json({ items: hits.slice(0, Number(q.get('limit') ?? 10)) })
  }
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
  if (path === '/learned' && method === 'GET') return json({ spaces: SPACES.filter(x => x.kind !== 'inbox').map(x => ({ space_id: x.id, name: x.name, kind: x.kind, suggestions: learnedEntries[x.id] ?? [], variants: variants.filter(v => v.space_id === x.id), costs: learnedCosts[x.id] ?? [] })), all_variants: variants, filing_rules: [] })
  if (path === '/learned/forget') { learnedEntries[b.space_id] = (learnedEntries[b.space_id] ?? []).filter(e => e.key !== b.key); learnedCosts[b.space_id] = (learnedCosts[b.space_id] ?? []).filter(e => e.key !== b.key); return json({ ok: true }) }
  if (path === '/learned/reset') { if (b.section === 'suggestions') learnedEntries[b.space_id] = []; if (b.section === 'variants') variants.splice(0, variants.length, ...variants.filter(v => v.space_id !== b.space_id)); if (b.section === 'costs') learnedCosts[b.space_id] = []; return json({ ok: true }) }
  { const vm = path.match(/^\/shared-inbox\/variants\/(\d+)$/); if (vm) { const i = variants.findIndex(v => v.id === Number(vm[1])); if (i >= 0) variants.splice(i, 1); return json({ ok: true }) } }
  if (path === '/shared-inbox/variants') return json({ items: variants, sure_after: 2 })
  if (path === '/shared-inbox' && method === 'GET') return json({ items: docs.filter(d => d.space_id === 's-inbox' && !d.deleted_at).map(d => ({ ...d, recipient: d.suggestions?._recipient ?? null })) })
  // OpenTodo (Settings › OpenTodo, the box on a document): a fake connection with two invented tasks
  if (path === '/todo/connection' && method === 'GET') return json(todoConn)
  if (path === '/todo/connection' && method === 'POST') { todoConn = { ...todoConn, connected: true, base_url: String(b.base_url ?? todoConn.base_url).replace(/\/+$/, ''), done_tag: b.done_tag ?? todoConn.done_tag, default_project_id: b.default_project_id ?? null, default_project_name: b.default_project_name ?? null }; return json(todoConn) }
  if (path === '/todo/connection' && method === 'DELETE') { todoConn = { connected: false, hook: 'off' }; return json({ ok: true }) }
  if (path === '/todo/check') return json({ account: 'Kristian', server_version: '1.20.0', encrypted: false, projects: TODO_PROJECTS })
  if (path === '/todo/projects') return json({ items: TODO_PROJECTS })
  if (path === '/todo/search') {
    const words = (q.get('q') ?? '').toLowerCase().split(/\s+/).filter(Boolean)
    const mine = todoLinks.filter(x => x.document_id === q.get('document_id')).map(x => x.remote_id)
    return json({ encrypted: false, items: TODO_POOL.filter(x => words.every(w => x.title.toLowerCase().includes(w))).map(x => ({ ...x, url: `${todoConn.base_url}/?task=${x.id}`, linked: mine.includes(x.id) })) })
  }
  if (path === '/todos/batch' && method === 'POST') {
    const ids: string[] = b.ids ?? [], rid = `t-${uid().slice(0, 8)}`
    const made = ids.map((id, i) => todoLink(id, b.kind ?? 'task', b.mode === 'one' ? rid : `t-${uid().slice(0, 8)}${i}`, b.title || (docs.find(d => d.id === id)?.title ?? '')))
    return json({ items: made, skipped: [] })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/todo-draft$/))) {
    const d = docs.find(x => x.id === m![1]), kind = q.get('kind') ?? 'task'
    const bill = kind === 'task' && d?.amount != null && d?.due_date
    return json({ kind, title: bill ? `Bezahlen: ${d!.correspondent ?? ''} ${Number(d!.amount).toFixed(2).replace('.', ',')} ${d!.currency ?? 'EUR'}` : d?.title ?? '', due: kind === 'task' ? d?.due_date ?? null : null,
      description: `Partner: ${d?.correspondent ?? '–'}\nDokument in Docs: ${location.origin}/documents/${m[1]}`, project_id: todoConn.default_project_id ?? null, link: `${location.origin}/documents/${m[1]}` })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/todos\/link$/))) {
    const id = String(b.ref ?? '').split('=').pop()!, x = TODO_POOL.find(p => p.id === id)
    if (!x) return json({ detail: 'Your OpenTodo has no such task or note.', code: 'todo_not_found' }, 404)
    return json(todoLink(m[1], x.kind, x.id, x.title, x.due, x.state))
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/todos\/([^/]+)$/)) && method === 'DELETE') { const i = todoLinks.findIndex(x => x.id === m![2]); if (i >= 0) todoLinks.splice(i, 1); return json({ ok: true }) }
  if ((m = path.match(/^\/documents\/([^/]+)\/todos$/))) {
    if (method === 'POST') return json(todoLink(m[1], b.kind ?? 'task', `t-${uid().slice(0, 8)}`, b.title ?? '', b.kind === 'note' ? null : b.due ?? null))
    return json({ connected: todoConn.connected, encrypted: false, stale: false, items: todoConn.connected ? todoLinks.filter(x => x.document_id === m![1]) : [] })
  }
  if (path === '/apps' && method === 'GET') return json({ tokens: appTokens, env_apps: [], env_problems: [], links: appLinks, link_problems: [], erp_attached: appLinks.some(l => l.app === 'erp'), mailboxes: 0, admin_form: true, bind_hours: 24, documents: { erp: 128, vereinsheim: 12 }, unbound: { erp: 1 } })
  if (path === '/apps/links' && method === 'POST') {
    const ln = { app: String(b.app ?? ''), url: String(b.url ?? '').replace(/\/+$/, ''), token: true, asks: true, source: 'settings' as const, env_url: '', env_token: '', by: 'kristian', at: new Date().toISOString() }
    const i = appLinks.findIndex(x => x.app === ln.app); if (i >= 0) appLinks.splice(i, 1, ln); else appLinks.push(ln)
    return json(ln)
  }
  if ((m = path.match(/^\/apps\/links\/([^/]+)\/test$/))) return json({ app: decodeURIComponent(m[1]), result: 'ok' })
  if ((m = path.match(/^\/apps\/links\/([^/]+)\/remove$/))) { const i = appLinks.findIndex(x => x.app === decodeURIComponent(m![1]) && x.source === 'settings'); if (i >= 0) appLinks.splice(i, 1); return json({ ok: true }) }
  if (path === '/apps/tokens' && method === 'POST') { const tk = { id: `app-${appTokens.length + 1}`, app: String(b.app ?? 'erp'), name: String(b.name ?? ''), created_at: new Date().toISOString(), created_by: 'kristian', last_used_at: null }; appTokens.push(tk); return json({ ...tk, token: 'app_demo-token-not-for-use-0000000000000000000' }) }
  if ((m = path.match(/^\/apps\/tokens\/([^/]+)\/revoke$/))) { const i = appTokens.findIndex(x => x.id === m![1]); if (i >= 0) appTokens.splice(i, 1); return json({ ok: true }) }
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
  if ((m = path.match(/^\/devices\/([^/]+)\/read$/)) && method === 'PUT') { const d = devices.find(x => x.id === m![1]); if (!d) return json({ detail: 'Device not found.', code: 'not_found' }, 404); const on = !!(body as { read?: boolean })?.read; d.read = on; d.read_since = on ? new Date().toISOString() : null; return json(d) }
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
  if (path === '/banking/directory') return json({ source: 'schwifty (MIT)', iban_countries: Array.from({ length: 127 }, (_, i) => `C${i}`), national_check: ['BE', 'CZ', 'EE', 'ES', 'FI', 'FR', 'IS', 'IT', 'MC', 'NO', 'PL', 'SK', 'SM'],
    bank_countries: ['AT', 'BE', 'CH', 'CZ', 'DE', 'DK', 'ES', 'FI', 'FR', 'GB', 'HU', 'IE', 'IT', 'LI', 'LU', 'NL', 'NO', 'PL', 'PT', 'SE', 'SI', 'SK'], bundesbank_file: false })
  if (path === '/settings/region') return json({ country: b.country ?? 'DE', stored: !!b.country, tax_year_start: '01-01', current: ['2026-01-01', '2026-12-31'], last: ['2025-01-01', '2025-12-31'], special: { GB: '04-06', AU: '07-01' } })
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
    const back: Record<string, string> = { split_from: 'split_into', merged_from: 'merged_into' }
    for (const l of pageLinks.filter(x => x.from === id || x.to === id)) { const o = docs.find(x => x.id === (l.from === id ? l.to : l.from)); if (o) out.push({ kind: l.from === id ? l.kind : back[l.kind], id: o.id, title: o.title, doc_date: o.doc_date }) }
    for (const l of refLinks.filter(x => x.from === id || x.to === id)) { const o = docs.find(x => x.id === (l.from === id ? l.to : l.from)); if (o) out.push({ kind: l.from === id ? 'refers_to' : 'referred_by', id: o.id, title: o.title, doc_date: o.doc_date }) }
    const suggested = linkSuggestions.filter(x => !x.declined && (x.from === id || x.to === id)).flatMap(x => {
      const o = docs.find(d => d.id === (x.from === id ? x.to : x.from))
      return o ? [{ kind: x.from === id ? 'refers_to' : 'referred_by', id: o.id, title: o.title, doc_date: o.doc_date, ref: x.ref, what: x.what }] : []
    })
    return json({ items: out, suggested })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/link-suggestions$/)) && method === 'POST') {
    const id = m[1], i = linkSuggestions.findIndex(x => !x.declined && ((x.from === id && x.to === b.other_id) || (x.to === id && x.from === b.other_id)))
    if (i < 0) return json({ detail: 'There is no such suggestion (any more).' }, 404)
    const x = linkSuggestions[i]
    if (b.accept) { refLinks.push({ from: x.from, to: x.to }); linkSuggestions.splice(i, 1) } else x.declined = true
    return json({ ok: true })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/unlink$/)) && method === 'POST') {
    const id = m[1], i = refLinks.findIndex(x => (x.from === id && x.to === b.other_id) || (x.to === id && x.from === b.other_id))
    if (i < 0) return json({ detail: 'These documents are not linked that way.' }, 404)
    const [x] = refLinks.splice(i, 1)
    linkSuggestions.push({ ...x, ref: '', what: '', declined: true })
    return json({ ok: true })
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
    return json({ data: { name: d?.correspondent ?? '', iban: String(d?.fields?.iban ?? 'DE02120300000000202051'), amount: d?.amount ?? null, currency: d?.currency ?? 'EUR', purpose: d?.title ?? '', address: {}, girocode: (d?.currency ?? 'EUR') === 'EUR', qrbill: false,
      report: { ok: true, bank: { name: 'Beispielbank' }, known_names: [], warnings: [] } } })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/payment-code$/))) return json({ kind: q.get('kind') === 'qrbill' ? 'qrbill' : 'girocode', payload: 'BCD\n002\n1\nSCT', svg: demoCode(m[1]) })
  // receipts by QR code: the demo tells a link from an (invented) TSE code; it fetches nothing from outside
  if (path === '/receipts/read-qr' && method === 'POST') {
    const text = String(b.text ?? 'https://bon.example.org/r/demo')
    const url = /^https?:\/\//i.test(text) ? text : null
    const receipt = text.startsWith('V0;') ? { kind: 'Beleg', date: '2026-03-14', time: '11:15:42', total: 83.32, currency: 'EUR', amounts: { normal: 75.33, reduced: 7.99 },
      payments: [{ type: 'cash', name: 'Bar', amount: 83.32, currency: 'EUR' }], client_serial: 'DEMOKASSE-1', transaction: '4711', signature_counter: '1022', warnings: [] } : null
    return json({ codes: [{ text, kind: url ? 'url' : receipt ? 'receipt' : 'text', url, host: url ? new URL(url).hostname : null, fetchable: !!url?.startsWith('https:'), problem: url && !url.startsWith('https:') ? 'https_only' : null, receipt }], pages: b.text ? null : 1 })
  }
  if (path === '/receipts/fetch' && method === 'POST') return json({ detail: 'The demo fetches nothing from outside.', code: 'fetch_failed' }, 502)
  if ((m = path.match(/^\/documents\/([^/]+)\/einvoice$/))) {
    return m[1] === einv.id ? json(EINVOICE) : json({ detail: 'This document is no e-invoice.', code: 'not_einvoice' }, 404)
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/bank-file$/))) {
    const d = docs.find(x => x.id === m![1])
    return d?.fields?.bank_format ? json(BANK_FILE) : json({ detail: 'This document is not a bank file.', code: 'not_bank_file' }, 404)
  }
  { const r = objectRoutes(method, path, q, b); if (r) return r }
  if (path.endsWith('/payment-qr') || path.endsWith('/payee') || path.endsWith('/labels.pdf') || path === '/paper' || path.startsWith('/ai') || path.startsWith('/agent') || path.startsWith('/iban') || path === '/banking/blz') return notHere()
  if (path === '/info') return json({ version: '0.1.0-demo', database: 'demo', ocr: { engine: 'tesseract', llm: true, embeddings: true, mail: true, llm_name: 'qwen3.5:4b · Ollama', embed_name: 'qwen3-embedding:0.6b · Ollama', ocr_languages: [...ocrInstalled].filter(l => l !== 'osd').sort() }, assistant: false, keep_capture_metadata: true, counts: counts() })
  { const r = batchRoutes(method, path, b); if (r) return r }
  if (path === '/documents' && method === 'GET') return json(list(q))
  if (path === '/export') return json({ detail: 'Not available in the demo.' }, 400)
  // pages (document.rotate, split, merge, not_duplicate): in the browser, the original stays as it is here too
  if (path === '/documents/merge' && method === 'POST') {
    if (b.undo) {  // the state before the merge: the sources back, the merged document to the trash
      const nd = docs.find(x => x.id === b.undo)
      if (!nd || !nd._merge) return json({ detail: 'This merge cannot be taken back.', code: 'not_undoable' }, 409)
      if (b.dry_run) return json({ ...full(nd), state: 'undo_preview', carry: [], conflicts: [], trashed: [], restored: [...nd._merge.trashed, ...(nd._merge.absorbed ?? []).map((x: Doc) => x.id)] })  // a dry run changes nothing
      for (const x of nd._merge.absorbed ?? []) { docs.push(x); nd.files = nd.files.filter((f: Doc) => !x.files.some((g: Doc) => g.id === f.id)) }  // separate documents again
      for (const x of docs) { if (nd._merge.trashed.includes(x.id)) x.deleted_at = null; if (nd._merge.filed.includes(x.id)) x.status = 'inbox' }
      for (const [rid, docId] of nd._merge.reminders) { const r = reminders.find(x => x.id === rid); if (r) r.document_id = docId }
      nd.deleted_at = now(); const restored = [...nd._merge.trashed, ...(nd._merge.absorbed ?? []).map((x: Doc) => x.id)]; nd._merge = null
      return json({ ...full(nd), state: 'undone', carry: [], conflicts: [], trashed: [], restored })
    }
    const src = (b.ids ?? []).map((id: string) => docs.find(x => x.id === id)).filter(Boolean) as Doc[]
    if (src.length < 2 && !(b.pages ?? []).length) return json({ detail: 'Merging needs at least two documents (or chosen pages).', code: 'no_parts' }, 400)
    if (new Set(src.map(x => x.space_id)).size > 1) return json({ detail: 'The documents are in different spaces; move them into one space first.', code: 'spaces_differ' }, 400)
    // what the new document takes: every tag, and type, correspondent, date, amount where the sources agree (or one has it)
    const carry: Doc[] = [...new Set(src.flatMap(x => x.tags.map((t: Tag) => t.name)))].map(n => ({ key: `tag:${n}`, value: n }))
    const conflicts: Doc[] = []
    for (const k of ['doc_type', 'correspondent', 'doc_date', 'amount', 'paper_location']) {
      const have = src.filter(x => x[k] != null && x[k] !== '').map(x => ({ document_id: x.id, value: k === 'amount' ? `${Number(x.amount).toFixed(2)} ${x.currency ?? ''}`.trim() : String(x[k]) }))
      if (!have.length) continue
      if (new Set(have.map(h => h.value)).size === 1) carry.push({ key: k, value: have[0].value }); else conflicts.push({ key: k, options: have })
    }
    // the latest destroy date (retention is never shortened), the notes joined; with the sources to the trash also
    // their open reminders (moved to the new document)
    const dates = src.map(x => x.destroy_after).filter(Boolean).sort()
    if (dates.length) carry.push({ key: 'destroy_after', value: dates[dates.length - 1] })
    const notes = [...new Set(src.map(x => (x.note ?? '').trim()).filter(Boolean))]
    if (notes.length) carry.push({ key: 'note', value: notes.join('\n\n') })
    const open = b.trash_sources || b.take_originals ? reminders.filter(r => src.some(x => x.id === r.document_id) && !r.sent_at) : []
    for (const r of open) carry.push({ key: `reminder:${r.id}`, value: `${r.day} ${r.message ?? ''}`.trim() })
    if (b.dry_run) return json({ id: '', title: b.title || src.map(x => x.title).join(' + '), status: 'inbox', created_at: now(), source: 'merge', tags: [], files: [], fields: {}, suggestions: {}, state: 'preview', carry, conflicts, trashed: [] })
    const missing = conflicts.filter(c => !(b.choose ?? {})[c.key]).map(c => c.key)
    if (missing.length) return json({ detail: 'The documents have different values here; choose for each which one the new document takes.', code: 'conflicts', conflicts, keys: missing }, 409)
    const nd = pagesDoc(src[0], (b.title || src.map(x => x.title).join(' + ')).slice(0, 300), src.map(x => x.text).join('\n\n'), 'merge',
      src.map(x => ({ document_id: x.id, file_id: x.files[0].id, sha256: x.files[0].sha256, pages: Array.from({ length: x.files[0].pages ?? 1 }, (_, i) => i + 1) })))
    addTags(nd, carry.filter(c => c.key.startsWith('tag:')).map(c => c.value), null)
    for (const k of ['doc_type', 'correspondent', 'doc_date', 'amount', 'paper_location']) {
      const pick = carry.some(c => c.key === k) ? src.find(x => x[k] != null && x[k] !== '') : src.find(x => x.id === (b.choose ?? {})[k])
      if (pick) { nd[k] = pick[k]; if (k === 'amount') nd.currency = pick.currency }
    }
    for (const c of carry) { if (c.key === 'destroy_after' || c.key === 'note') nd[c.key] = c.value }
    const moved: [string, string][] = open.map(r => [r.id, r.document_id])
    for (const r of open) { r.document_id = nd.id; r.document_title = nd.title }
    const filed: string[] = [], trashed: string[] = [], absorbed: Doc[] = []
    for (const x of src) {
      pageLinks.push({ from: nd.id, to: x.id, kind: 'merged_from' })
      if ((b.file_sources !== false || b.trash_sources) && x.status === 'inbox') { x.status = 'filed'; filed.push(x.id) }
      if (b.take_originals) {  // its original files go into the new document, bit for bit; the source is gone from lists and trash
        nd.files.push(...x.files.filter((f: Doc) => f.role === 'main' || f.role === 'source').map((f: Doc) => ({ ...f, role: 'original', original_of: { document_id: x.id, title: x.title, role: f.role, version: f.version } })))
        docs.splice(docs.indexOf(x), 1); absorbed.push(x)
      } else if (b.trash_sources) { x.deleted_at = now(); trashed.push(x.id) }
    }
    nd._merge = { filed, trashed, reminders: moved, absorbed }
    return json({ ...full(nd), state: 'done', carry, conflicts, trashed, absorbed: absorbed.map(x => x.id) })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/(rotate|split|not-duplicate)$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1])
    if (!d) return json({ detail: 'Not found', code: 'not_found' }, 404)
    if (m[2] === 'rotate') {
      const rot: Record<string, number> = { ...(d.rotation ?? {}) }
      for (const [k, v] of Object.entries((b.pages ?? {}) as Record<string, number>)) { if (v % 360) rot[k] = v % 360; else delete rot[k] }
      if (b.proposal === 'accept') for (const [k, v] of Object.entries((d.rotation_proposed ?? {}) as Record<string, Doc>)) rot[k] = v.angle
      if (b.proposal === 'accept' || b.proposal === 'dismiss') d.rotation_proposed = {}
      d.rotation = rot
      return json(d)
    }
    if (m[2] === 'not-duplicate') { d.duplicates = (d.duplicates ?? []).filter((x: Doc) => x.id !== b.other_id); return json(d) }
    if (b.separators) return json({ detail: 'No separator sheet was found in this document.', code: 'no_separators' }, 400)
    const parts = ((b.parts ?? []) as number[][]).filter(x => x.length)
    if (!parts.length) return json({ detail: 'Name the pages of at least one new document.', code: 'no_parts' }, 400)
    const made = parts.map((part, i) => {
      const nd = pagesDoc(d, (b.titles ?? [])[i] || `${d.title} (${part.join(', ')})`, d.text, 'split', [{ document_id: d.id, file_id: d.files[0].id, sha256: d.files[0].sha256, pages: part }], part.length)
      pageLinks.push({ from: nd.id, to: d.id, kind: 'split_from' })
      return nd
    })
    if (b.file_source !== false && d.status === 'inbox') d.status = 'filed'
    return json({ source_id: d.id, documents: made.map(summary), separator_pages: [] })
  }
  // incomplete scans (document.incomplete_accept, not_incomplete): carry over tags, note and ASN, then the incomplete one to the trash
  if ((m = path.match(/^\/documents\/([^/]+)\/(incomplete-accept|not-incomplete)$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1]), o = docs.find(x => x.id === b.other_id)
    if (!d || !o) return json({ detail: 'Not found', code: 'not_found' }, 404)
    if (m[2] === 'not-incomplete') { d.incomplete = []; o.incomplete = (o.incomplete ?? []).filter((x: Doc) => x.id !== d.id); return json(d) }
    if (b.undo) {
      const c = d.carried as Doc | undefined
      if (!c) return json({ detail: 'This pair was not accepted.', code: 'not_accepted' }, 409)
      if (b.dry_run) return json({ id: d.id, other_id: o.id, status: 'undo_preview', carry: [], conflicts: [], document: o })  // changes nothing
      o.tags = o.tags.filter((t: Tag) => !c.tags.includes(t.name)); o.note = c.note; o.asn = c.asn; d.asn = c.myAsn
      d.deleted_at = null; d.carried = undefined; d.incomplete = c.inc; o.incomplete = c.oinc
      return json({ id: d.id, other_id: o.id, status: 'undone', carry: [], conflicts: [], document: o })
    }
    const carry = [...d.tags.filter((t: Tag) => !o.tags.some((x: Tag) => x.name === t.name)).map((t: Tag) => ({ key: `tag:${t.name}`, value: t.name })),
      ...(d.asn && !o.asn ? [{ key: 'asn', value: String(d.asn) }] : []), ...(d.note && !String(o.note ?? '').includes(d.note) ? [{ key: 'note', value: d.note }] : [])]
    if (b.dry_run) return json({ id: d.id, other_id: o.id, status: 'preview', carry, conflicts: [] })
    d.carried = { tags: carry.filter(x => x.key.startsWith('tag:')).map(x => x.value), note: o.note, asn: o.asn, myAsn: d.asn, inc: d.incomplete, oinc: o.incomplete }
    o.tags = [...o.tags, ...d.tags.filter((t: Tag) => !o.tags.some((x: Tag) => x.name === t.name))]
    if (d.note && !String(o.note ?? '').includes(d.note)) o.note = o.note ? `${o.note}\n\n${d.note}` : d.note
    if (d.asn && !o.asn) { o.asn = d.asn; d.asn = null }
    d.deleted_at = now(); o.incomplete = (o.incomplete ?? []).filter((x: Doc) => x.id !== d.id)
    return json({ id: d.id, other_id: o.id, status: 'done', carry, conflicts: [], document: o })
  }
  if (path === '/paper/separator-sheet' || path === '/paper/separator.pdf') return json({ detail: 'Not available in the demo.' }, 400)
  // --- what's new, sending by mail, custom fields, number ranges, remembered PDF passwords (nothing leaves the browser) ---
  if (path === '/whats-new' && method === 'GET') return json({ version: '0.1.0', show: !whatsNewSeen && new URLSearchParams(location.search).has('whatsnew'),
    entries: [{ version: '0.1.0', keys: ['recognition', 'pages', 'duplicates', 'incomplete', 'mail_groups', 'pdf_passwords', 'versions', 'send_mail', 'changed', 'fields', 'filters', 'asn_ranges', 'search', 'updates'] }], changelog: 'CHANGELOG.md' })
  if (path === '/whats-new/seen') { whatsNewSeen = true; return json({ ok: true }) }
  if (path === '/documents/send-mail' && method === 'POST') {
    const ids = (b.ids ?? []) as string[]
    return json({ sent: ids.length, to: b.to ?? [], attachments: ids.length + (b.text ? ids.length : 0), size_bytes: ids.length * 48213, left_this_hour: 19 })
  }
  if (path === '/fields' && method === 'GET') return json({ items: fieldDefs.filter(f => !q.get('space_id') || f.space_id === q.get('space_id')) })
  if (path === '/fields' && method === 'POST') {
    const f = b.id ? fieldDefs.find(x => x.id === b.id) : null
    if (f) { Object.assign(f, b); return json(f) }
    if (fieldDefs.some(x => x.space_id === (b.space_id ?? 's-me') && x.name.toLowerCase() === String(b.name ?? '').toLowerCase())) return json({ detail: 'A field of this name exists in the space.', code: 'name_taken' }, 409)
    const nf = { id: uid(), space_id: b.space_id ?? 's-me', name: String(b.name ?? ''), type: b.type ?? 'text', currency: b.currency ?? null, options: b.options ?? [], position: fieldDefs.length, used: 0, ai_suggest: !!b.ai_suggest, ai_hint: b.ai_hint ?? '' }
    fieldDefs.push(nf)
    return json(nf)
  }
  if ((m = path.match(/^\/fields\/([^/]+)$/)) && method === 'DELETE') { const i = fieldDefs.findIndex(f => f.id === m![1]); if (i >= 0) fieldDefs.splice(i, 1); return json({ ok: true, message: 'Demo: field removed' }) }
  if (path === '/paper/ranges' && method === 'GET') return json({ items: ranges })
  if (path === '/paper/ranges' && method === 'POST') {
    const r = b.id ? ranges.find(x => x.id === b.id) : null
    const out = r ?? { id: uid(), name: '', prefix: 'ASN', separator: ' ', digits: 5, next_number: 1, space_id: null, box: null, location: null, default: false, papers: 0 }
    Object.assign(out, b)
    out.example = `${out.prefix}${out.separator}${String(out.next_number).padStart(out.digits, '0')}`
    if (!r) ranges.push(out)
    return json(out)
  }
  if ((m = path.match(/^\/paper\/ranges\/([^/]+)$/)) && method === 'DELETE') { const i = ranges.findIndex(r => r.id === m![1] && !r.default && !r.papers); if (i >= 0) ranges.splice(i, 1); return json({ ok: true }) }
  if ((m = path.match(/^\/spaces\/([^/]+)\/pdf-passwords$/))) return json({ items: [] })
  if ((m = path.match(/^\/pdf-passwords\/([^/]+)$/))) return json({ ok: true })
  // --- AI at the document (a fake model: the demo has no language model) ---
  if (path === '/documents/ask' && method === 'POST') {
    const chosen = docs.filter(d => (b.ids ?? []).includes(d.id))
    const sources = chosen.map((d, i) => ({ n: i + 1, id: d.id, title: d.title, page: 1, snippet: String(d.text).split('\n').slice(0, 2).join(' ').slice(0, 160) }))
    const words = String(b.question ?? '').toLowerCase().split(/\W+/).filter(w => w.length > 3)
    const hit = chosen.findIndex(d => words.some(w => String(d.text).toLowerCase().includes(w)))
    const line = hit >= 0 ? String(chosen[hit].text).split('\n').find(l => words.some(w => l.toLowerCase().includes(w))) : null
    const answer = (b.history ?? []).length ? `Demo (follow-up): ${line ?? 'the documents say nothing more about it'} [${Math.max(hit, 0) + 1}]`
      : line ? `Demo without a language model: „${line}“ [${hit + 1}]` : 'The documents do not say that.'
    return json({ answer, sources, model: true, model_name: 'Demo', cut: false })
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/suggest-fields$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1])!
    const own = fieldDefs.filter(f => f.space_id === d.space_id && f.ai_suggest && (d._custom ?? {})[f.id] == null)
    if (!own.length) return json({ detail: 'No custom field of this space may be suggested by the AI.', code: 'no_ai_fields' }, 409)
    const found: Doc = {}
    for (const f of own) {
      const amount = /(\d+[.,]\d{2}) ?EUR/.exec(String(d.text))?.[1]
      if (f.type === 'money' && amount) found[f.id] = { value: { amount: Number(amount.replace(',', '.')), currency: 'EUR' }, name: f.name, type: f.type, source: 'llm', check: 'found' }
      if (f.type === 'date') found[f.id] = { value: '2028-12-31', name: f.name, type: f.type, source: 'llm', check: 'check' }
    }
    d.suggestions = { ...d.suggestions, _custom: { ...(d.suggestions._custom ?? {}), ...found } }
    return json(full(d))
  }
  if (path === '/deadlines' && method === 'GET') return json({ items: deadlines.filter(x => (!q.get('document_id') || x.document_id === q.get('document_id')) && (q.get('status') ? x.status === q.get('status') : x.status !== 'dismissed')) })
  if ((m = path.match(/^\/documents\/([^/]+)\/deadlines\/scan$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1])!
    if (b.use_ai && !deadlinesOf(d).some(x => x.source === 'llm')) addDeadline(d, 'expiry', '2029-06-30', 'Garantie bis Juni 2029', 'check', null, 'llm')
    return json({ items: deadlinesOf(d) })
  }
  if ((m = path.match(/^\/deadlines\/([^/]+)\/(accept|dismiss)$/)) && method === 'POST') {
    const x = deadlines.find(y => y.id === m![1])
    if (!x) return json({ detail: 'Deadline not found.', code: 'not_found' }, 404)
    if (m[2] === 'dismiss') { x.status = 'dismissed'; const i = reminders.findIndex(r => r.id === x.reminder_id); if (i >= 0) reminders.splice(i, 1); return json({ ok: true }) }
    const r = { id: uid(), document_id: x.document_id, document_title: x.document_title, day: b.day ?? x.remind_on, hour: b.hour ?? 8, message: b.message || `${x.kind}: ${x.day}${x.time ? ` ${x.time}` : ''}`, to: b.to ?? [], to_labels: [], created_by: 'u-me', created_by_name: ME.name, sent_at: null, told: null }
    reminders.push(r)
    Object.assign(x, { status: 'accepted', reminder_id: r.id })
    return json(x)
  }
  if (path === '/deadlines/backfill') {
    if (method === 'POST') { const n = docs.filter(d => !d.deleted_at).length; deadlineJob = { status: 'done', total: n, done: n, found: deadlines.filter(x => x.status === 'open').length, use_ai: !!b.use_ai, errors: 0, started_at: now(), finished_at: now() } }
    return json(deadlineJob)
  }
  if (path === '/ai/hints' && method === 'GET') return json({ items: aiHints })
  if (path === '/ai/hints' && method === 'POST') {
    const h = b.id ? aiHints.find(x => x.id === b.id) : null
    const out = h ?? { id: uid() }
    Object.assign(out, { space_id: b.space_id ?? null, space_name: SPACES.find(x => x.id === b.space_id)?.name ?? null, doc_type: b.doc_type ?? null, doc_type_name: b.doc_type ?? null, text: String(b.text ?? ''), updated_by: 'kristian', updated_at: now() })
    if (!h) aiHints.push(out)
    return json(out)
  }
  if ((m = path.match(/^\/ai\/hints\/([^/]+)$/)) && method === 'DELETE') { const i = aiHints.findIndex(x => x.id === m![1]); if (i >= 0) aiHints.splice(i, 1); return json({ ok: true }) }
  if ((m = path.match(/^\/documents\/([^/]+)\/fields$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1])
    if (!d) return json({ detail: 'Not found', code: 'not_found' }, 404)
    d._custom = { ...(d._custom ?? {}) }
    for (const [k, v] of Object.entries((b.values ?? {}) as Record<string, unknown>)) {
      const f = fieldDefs.find(x => x.space_id === d.space_id && (x.id === k || x.name.toLowerCase() === k.toLowerCase()))
      if (!f) return json({ detail: `The document's space has no field „${k}“.`, code: 'unknown_field' }, 400)
      if (v == null || v === '') delete d._custom[f.id]; else d._custom[f.id] = v
      if (d.suggestions?._custom?.[f.id]) { const { [f.id]: _gone, ...rest } = d.suggestions._custom; d.suggestions = { ...d.suggestions, _custom: rest } }
    }
    return json(full(d))
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/asn$/)) && method === 'POST') {
    const d = docs.find(x => x.id === m![1])
    if (!d) return json({ detail: 'Not found', code: 'not_found' }, 404)
    const r = ranges.find(x => x.id === b.range_id) ?? ranges.find(x => x.space_id === d.space_id) ?? ranges[0]
    d.asn = b.asn ?? r.next_number; d.asn_range_id = r.id; r.next_number = Math.max(r.next_number, d.asn + 1); r.papers += 1
    return json(full(d))
  }
  if ((m = path.match(/^\/documents\/([^/]+)\/form$/))) {  // document.form, document.form_fill (pdfforms.py)
    const d = docs.find(x => x.id === m![1])
    if (!d || !d.form_fields) return json({ detail: 'Only a PDF can have a form.', code: 'no_form' }, 400)
    const version = Math.max(...d.files.filter((f: Doc) => f.role === 'main').map((f: Doc) => f.version))
    if (method === 'GET') return json({ document_id: d.id, version, fields: demoForm, xfa: false })
    for (const [k, v] of Object.entries(b.values ?? {})) { const f = demoForm.find(x => x.name === k); if (f) f.value = v === true ? 'Ja' : v === false ? '' : String(v) }
    d.files.push({ ...d.files[0], id: uid(), version: version + 1, filename: `${d.title} (filled in).pdf`, derived: { how: 'form', from: [] }, created_at: now() })
    return json(full(d))
  }
  if ((m = path.match(/^\/documents\/([^/]+)$/))) {
    const d = docs.find(x => x.id === m![1])
    if (!d) return json({ detail: 'Not found' }, 404)
    if (method === 'GET') return json(full(d))
    if (method === 'DELETE') { d.deleted_at = now(); return json({ ok: true }) }
    if (method === 'PATCH') {
      for (const k of ['title', 'correspondent', 'doc_type', 'doc_date', 'due_date', 'amount', 'asn', 'note', 'paper_location', 'destroy_after']) if (k in b) d[k] = b[k] === '' ? null : b[k]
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
    if (act === 'retention') d.destroy_after = b.destroy_after ?? null
    if (act === 'move') { if (!SPACES.some(x => x.id === b.space_id && x.kind !== 'inbox')) return json({ detail: 'Not allowed for this space.' }, 403); d.space_id = b.space_id }
    if (act === 'restore') d.deleted_at = null
    if (act === 'tags') { addTags(d, b.add ?? [], b.group ?? null); d.tags = d.tags.filter((x: Tag) => !(b.remove ?? []).includes(x.name)) }
    if (act === 'apply-suggestions') {
      const s = d.suggestions, keys: string[] = b.keys ?? []
      for (const k of ['amount', 'due_date', 'doc_date', 'doc_type', 'correspondent', 'currency']) if (s[k] && (!keys.length || keys.includes(k))) d[k] = s[k].value
      if (d.amount && !d.currency) d.currency = 'EUR'
      for (const k of ['invoice_number', 'iban', 'net_amount', 'tax_amount', 'vat_id', 'buyer_reference', 'order_reference'])  // no column: the document's own fields
        if (s[k] && (!keys.length || keys.includes(k))) d.fields = { ...d.fields, [k]: s[k].value }
      for (const k of keys.filter(x => x.startsWith('cf:'))) {  // the AI's proposal for a custom field: only into an empty field
        const id = k.slice(3), p = (s._custom ?? {})[id]
        if (p && (d._custom ?? {})[id] == null) { d._custom = { ...(d._custom ?? {}), [id]: p.value }; const { [id]: _taken, ...rest } = s._custom; d.suggestions = { ...s, _custom: rest } }
      }
      if (keys.length && keys.every(k => k.startsWith('cf:'))) return json(full(d))
      const tk = keys.filter(k => k.startsWith('tag:')).map(k => k.slice(4))
      for (const t of (s.tags ?? []) as Doc[]) if (!keys.length || tk.includes(t.name)) addTags(d, [t.name], t.group, t.source === 'llm' ? 'ai' : 'rule')
    }
    return json(d)
  }
  if (path === '/tags' && method === 'GET') {
    const live = docs.filter(d => visible(d) && !d.deleted_at)
    return json({ items: tags.map(t => { const ids = below([t.id], false); return { ...t, path: pathOf(t), count: live.filter(d => d.tags.some((x: Tag) => x.id === t.id)).length, count_tree: live.filter(d => d.tags.some((x: Tag) => ids.has(x.id))).length } }) })
  }
  if (path === '/tags' && method === 'POST') { const t = { id: uid(), kind: 'label', color: '#5D6878', matching: 'auto', match: null, group: null, ...b, parent_id: b.parent_id || null } as Tag; tags.push(t); return json(t) }
  if ((m = path.match(/^\/tags\/([^/]+)$/)) && method === 'PATCH') {
    const t = tags.find(x => x.id === m![1])!
    if (b.parent_id !== undefined) {
      const p = b.parent_id || null
      if (p === t.id) return json({ detail: 'A tag cannot be its own parent.', code: 'tag_parent_self' }, 400)
      if (p && below([t.id], false).has(p)) return json({ detail: 'A tag cannot go under a tag below it.', code: 'tag_cycle' }, 400)
      t.parent_id = p
    }
    const { parent_id: _p, ...rest } = b
    Object.assign(t, rest); return json(t)
  }
  if ((m = path.match(/^\/tags\/([^/]+)$/)) && method === 'DELETE') {  // the tags below move up to the deleted tag's parent
    const t = tags.find(x => x.id === m![1])
    if (!t || t.kind === 'status') return json({ detail: 'Status tags stay.' }, 409)
    tags.forEach(x => { if (x.parent_id === t.id) x.parent_id = t.parent_id ?? null })
    tags.splice(tags.indexOf(t), 1)
    docs.forEach(d => { d.tags = d.tags.filter((x: Tag) => x.id !== t.id) })
    return json({ ok: true })
  }
  if (path === '/correspondents' && method === 'GET') return json({ items: [...corrs].sort().map(n => ({ id: n, name: n, matching: 'auto', count: docs.filter(d => d.correspondent === n && !d.deleted_at).length })) })
  if (path === '/correspondents' && method === 'POST') { corrs.add(b.name); return json({ id: b.name, name: b.name, matching: 'auto', count: 0 }) }
  if ((m = path.match(/^\/correspondents\/([^/]+)(\/merge)?$/))) {
    const old = decodeURIComponent(m[1]), into = m[2] ? b.into : method === 'PATCH' ? b.name : null
    corrs.delete(old); if (into) corrs.add(into)
    docs.forEach(d => { if (d.correspondent === old) d.correspondent = into })
    return json({ ok: true })
  }
  // The built-in types as the backend seeds them (masterdata.DOC_TYPES); the app shows them as dt_<code>.
  if (path === '/doc-types' && method === 'GET') return json({ items: [['invoice', 'Invoice'], ['contract', 'Contract'], ['letter', 'Letter'], ['receipt', 'Receipt'], ['till_receipt', 'Till receipt'], ['insurance', 'Insurance'], ['tax', 'Tax'], ['payslip', 'Payslip'], ['statement', 'Statement'], ['reminder', 'Payment reminder'], ['credit_note', 'Credit note'], ['other', 'Other']].map(([code, name]) => ({ id: code, code, name, matching: 'auto', count: docs.filter(d => d.doc_type === code && !d.deleted_at).length })) })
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
  // saved views: an own view is renamed and gets new filters; a view that comes with Docs keeps both and is copied (view.copy)
  const viewQuery = (q: Doc) => Object.fromEntries(Object.entries(q ?? {}).filter(([k, v]) => !['limit', 'offset'].includes(k) && v !== '' && v !== null && v !== false && !(Array.isArray(v) && !v.length)))
  if ((m = path.match(/^\/views\/([^/]+)$/)) && method === 'PATCH') {
    const v = views.find(x => x.id === m![1])
    if (!v) return json({ detail: 'View not found.', code: 'not_found' }, 404)
    if (v.builtin && (b.name !== undefined || b.query !== undefined)) return json({ detail: 'A view that comes with Docs keeps its name and filters; copy it and change the copy.', code: 'builtin_view' }, 409)
    if (b.name !== undefined && !String(b.name).trim()) return json({ detail: 'A view needs a name.', code: 'name_required' }, 400)
    Object.assign(v, { ...b, ...(b.name !== undefined ? { name: String(b.name).trim() } : {}), ...(b.query !== undefined ? { query: viewQuery(b.query) } : {}) })
    return json(v)
  }
  if ((m = path.match(/^\/views\/([^/]+)\/copy$/)) && method === 'POST') {
    const src = views.find(x => x.id === m![1])
    if (!src) return json({ detail: 'View not found.', code: 'not_found' }, 404)
    const v = { id: uid(), name: String(b.name || `${src.name} (copy)`).trim(), query: { ...src.query }, position: views.length }
    views.push(v); return json({ ...v, count: 0 })
  }
  if (path === '/views' && method === 'POST') { const v = { id: uid(), name: String(b.name).trim(), query: viewQuery(b.query), position: views.length }; views.push(v); return json({ ...v, count: 0 }) }
  if ((m = path.match(/^\/views\/([^/]+)$/))) { views.splice(views.findIndex(v => v.id === m![1]), 1); return json({ ok: true }) }
  if (path === '/tasks') return json(list(new URLSearchParams({ todo: 'true' })))
  if (path === '/proposals') return json({ items: proposals })
  if (path === '/ask' && /^\s*(wie\s*viele?|how\s+many)\b/i.test(String(b.question ?? ''))) {
    // „how many …?": counted from the data with the list's filters (as searchterms.count_question), never guessed
    const text = String(b.question).replace(/\?\s*$/, ''), parts: string[] = []
    const year = text.match(/\b(19|20)\d{2}\b/)
    if (year) parts.push(`jahr:${year[0]}`)
    const low = text.toLowerCase()
    for (const [code, words] of Object.entries(DEMO_TYPES)) if (words.some(w => low.includes(w))) parts.push(`art:${code}`)
    for (const c of corrs) { const first = c.toLowerCase().split(' ')[0]; if (first.length >= 4 && low.includes(first)) parts.push(`korrespondent:"${c}"`) }
    const query = parts.join(' ')
    const n = list(new URLSearchParams({ q: query, limit: '1' })).total
    return json({ answer: `${n} documents match: ${query}.`, model: false, sources: [], count: { n, capped: false, query } })
  }
  if (path === '/ask') {
    const words = String(b.question ?? '').toLowerCase().split(/\W+/).filter(w => w.length > 3)
    const hits = docs.filter(d => visible(d) && !d.deleted_at && words.some(w => `${d.title} ${d.text}`.toLowerCase().includes(w))).slice(0, 5)
    const answer = hits.length ? `Demo without a language model. Matching: ${hits.map((d, i) => `${d.title}${d.due_date ? `, due ${d.due_date}` : ''}${d.amount ? `, ${d.amount} EUR` : ''} [${i + 1}]`).join('; ')}.` : 'Nothing matching found.'
    return json({ answer, model: true, sources: hits.map((d, i) => ({ n: i + 1, id: d.id, title: d.title, snippet: String(d.text).split('\n')[1] })) })
  }
  if (path === '/mailboxes') return json(method === 'GET' ? { items: [{ id: 'mb1', name: 'Belege', host: 'imap.example.org', port: 143, security: 'starttls', username: 'kristian', has_password: true, folder: 'INBOX/Belege', only_keyword: null, interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: true, filed_keyword: 'DocsFiled', enabled: false, last_run_at: null, last_error: null, tags: ['eingehend'] },
    { id: 'mb2', name: 'Gesendet', host: 'imap.example.org', port: 143, security: 'starttls', username: 'kristian', has_password: true, folder: 'Sent', only_keyword: null, interval_min: 15, read_only: true, sync_tags: true, store_mail: true, mark_filed: false, filed_keyword: 'DocsFiled', enabled: false, last_run_at: null, last_error: null, tags: ['ausgehend'] }, outlookBox],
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
  if (path === '/export-folder') {  // the live export folder (export_mirror.py)
    if (method === 'PUT') Object.assign(exportFolder, { enabled: !!b.enabled, pattern: b.pattern, copies: b.copies })
    return json({ ...exportFolder, example: `originals/${exportFolder.pattern.replace('{space}', 'Private').replace('{year}', '2026').replace('{date}', '2026-12-01').replace('{title}', 'Stadtwerke Stromrechnung').replace(/\{\w+\}/g, '-')}.pdf` })
  }
  if (path === '/export-folder/run') { exportFolder.last_run = exportFolder.last_ok = now(); exportFolder.counts = { written: 2, removed: 0, kept: docs.length, failed: 0, pending: 0 }; return json({ ...exportFolder, example: '' }) }
  if (path === '/backups/plan/test') return json({ ok: true, message: 'onedrive-crypt:Docs-Backup: reachable, 3 entries' })
  if (path === '/file-encryption') {  // fileencryption.py; the demo turns its files over at once
    if (method === 'PUT') fileEncryption.encrypted = !!b.encrypted
    return json({ ...fileEncryption, files: docs.length * 2 + 3, waiting: 0, failed: 0, locked: 0, key_in: 'file', key_file: '/data/files.key' })
  }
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

/** A new version of a document's file (document.add_version): kept in this tab; the older versions stay. */
function addVersion(id: string, file: File | null): Response {
  const d = docs.find(x => x.id === id)
  if (!d || !file) return json({ detail: 'Not found', code: 'not_found' }, 404)
  const version = Math.max(...d.files.filter((f: Doc) => f.role === 'main').map((f: Doc) => f.version)) + 1
  const f = { id: uid(), role: 'main', version, filename: file.name, content_type: file.type || 'application/octet-stream', size_bytes: file.size, sha256: 'demo' + uid().replace(/-/g, ''), pages: 1,
    check_result: 'clean', created_at: now(), created_by: ME.login }
  blobs.set(f.id, file)
  d.files.push(f)
  return json({ document: full(d), version })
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
      const vm = path.match(/^\/documents\/([^/]+)\/versions$/)
      if (vm) return addVersion(vm[1], init.body.get('file') as File)
      return json({ detail: 'Not available in the demo.' }, 400)
    }
    const body = typeof init?.body === 'string' ? JSON.parse(init.body) : undefined
    return handle(method, path, url.searchParams, body)
  }
  ;(window as unknown as { __docsDemo: unknown }).__docsDemo = { url: demoUrl }
}
