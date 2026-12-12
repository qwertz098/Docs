// Typed calls to the Docs API (/api/v1, see /docs for Swagger). All of them go through the one client in lib/http.
import { http, send } from './lib/http'

export { ApiError, NetworkError } from './lib/http'

export type Tag = { id: string; name: string; kind: 'label' | 'status'; color: string; group?: string | null; match?: string | null; matching?: string; source?: string | null; count?: number | null }
export type Source = { id: string; name: string; kind: string; path: string; username?: string | null; has_password: boolean; recursive: boolean; subfolder_tags: boolean; tags: string[]; after: string; interval_min: number; enabled: boolean; last_run_at?: string | null; last_error?: string | null; shared_inbox?: boolean }
export type FileInfo = { id: string; role: string; version: number; filename: string; content_type: string; size_bytes: number; sha256: string; pages?: number | null; check_result?: string | null }
/** Why a suggestion was made: a matching rule, the name occurring, or words learned in this space (Settings › Learned). */
export type Why = { kind: 'tag' | 'correspondent' | 'doc_type'; id: string; name: string; by: 'rule' | 'name' | 'learned'; words?: string[] }
export type Suggestion = { value: unknown; source: string; check: 'found' | 'check'; existing?: boolean; why?: Why }
export type TagSug = { name: string; group?: string | null; existing: boolean; source: string; why?: Why }
export type DocSummary = {
  id: string; space_id?: string | null; title: string; status: 'inbox' | 'filed'; doc_type?: string | null; correspondent?: string | null; doc_date?: string | null
  amount?: number | null; currency?: string | null; due_date?: string | null; asn?: number | null; paper_location?: string | null; destroy_after?: string | null; tags: Tag[]
  snippet?: string | null; created_at: string; deleted_at?: string | null
}
export type DocDetail = DocSummary & {
  text?: string | null; text_source?: string | null; note?: string | null; fields: Record<string, unknown>
  suggestions: Record<string, Suggestion | TagSug[] | string[]>; source: string; files: FileInfo[]
}
export type View = { id: string; name: string; query: Record<string, unknown>; count: number; builtin?: string | null; hidden?: boolean; position?: number | null; previews?: string[]; period?: string | null }
export type Info = { version: string; database: string; ocr: { engine: string; llm: boolean; embeddings: boolean; mail: boolean; llm_name?: string; embed_name?: string; ocr_ai_name?: string }; assistant: boolean; keep_capture_metadata: boolean; counts: Record<string, number> }
export type Proposal = { id: string; command: string; payload: Record<string, unknown>; actor: string; created_at: string; document_id?: string | number | null; document_title?: string | null }
export type Mailbox = {
  id: string; name: string; host: string; port: number | null; security: 'ssl' | 'starttls' | 'none' | string; username?: string | null; has_password: boolean; folder: string
  only_keyword?: string | null; interval_min: number; read_only: boolean; sync_tags: boolean; store_mail: boolean; mark_filed: boolean
  filed_keyword: string; enabled: boolean; last_run_at?: string | null; last_error?: string | null
}
export type Named = { id: string; name: string; code?: string | null; match?: string | null; matching: string; count?: number | null }
export type Cond = { field: string; op: string; value?: unknown }
export type Action = { type: string; [k: string]: unknown }
export type Workflow = { id?: string; name: string; enabled: boolean; position: number; trigger: Record<string, unknown>; conditions: Cond[]; actions: Action[]; space_id?: string | null }
export type Channel = { id: string; kind: string; name: string; config: Record<string, unknown>; minimal: boolean; enabled: boolean; external: boolean }
export type Held = { id: string; filename: string; size: number; reason: string; source: string; created_at: string; user?: string | null }
export type User = { id: string; name: string; login: string; email?: string | null; is_admin: boolean; active: boolean; has_password: boolean; must_change_password?: boolean }
/** Access group: read or write on spaces, inherited by its members (members and spaces only for administrators). */
export type Group = { id: string; name: string; description?: string | null; sync: boolean; members: { user_id: string; name: string; login: string; active: boolean }[]; spaces: { space_id: string; name: string; kind: string; access: string }[] }
/** Where a shared-inbox document should go: from the address block of the letter, or set by hand. */
export type Recipient = { space_id: string | null; name: string | null; kind: string | null; score: number; sure: boolean; held?: boolean; candidates: { space_id: string; name: string; kind: string; score: number }[] }
export type ScanSettings = { inbox_visibility: 'admins' | 'all'; personal_folders: boolean; shared_inbox_space_id?: string | null; personal_root?: string }
export type Variant = { id: number; variant: string; space_id: string; name: string; count: number; sure: boolean }
export type LearnedEntry = { key: string; kind: 'tag' | 'correspondent' | 'doc_type'; id: string; name: string; words: string[]; documents: number; used: number; last_used?: string | null; corrected: number; forgotten: number }
export type LearnedSpace = { space_id: string; name: string; kind: string; suggestions: LearnedEntry[]; variants: Variant[]; csv: { account_id: string; name: string; preset?: string | null; delimiter: string; decimal: string; date_format: string; columns: Record<string, string | string[]> }[] }
export type Learned = { spaces: LearnedSpace[]; all_variants?: Variant[] | null; filing_rules: string[] }
export type Senders = { user_id: string; own: string[]; allowed: string[]; pending: string[]; confirm_by: 'mail' | 'admin' }
export type Secret = { local?: string | null; address?: string | null; only: boolean }
export type UploadResult = { added: DocDetail[]; errors: { filename: string; message: string; status?: number; code?: string }[] }

export const api = {
  info: () => http.get<Info>('/info'),
  list: (q: Record<string, unknown>) => http.get<{ total: number; items: DocSummary[] }>('/documents', q),
  get: (id: string) => http.get<DocDetail>(`/documents/${id}`),
  update: (id: string, body: Record<string, unknown>) => http.patch<DocDetail>(`/documents/${id}`, body),
  apply: (id: string, keys: string[] = []) => http.post<DocDetail>(`/documents/${id}/apply-suggestions`, { keys }),
  file: (id: string) => http.post<DocDetail>(`/documents/${id}/file`),
  unfile: (id: string) => http.post<DocDetail>(`/documents/${id}/unfile`),
  tag: (id: string, add: string[], remove: string[] = [], group?: string | null) => http.post<DocDetail>(`/documents/${id}/tags`, { add, remove, group }),
  createTag: (b: Record<string, unknown>) => http.post<Tag>('/tags', b),
  updateTag: (id: string, b: Record<string, unknown>) => http.patch<Tag>(`/tags/${id}`, b),
  correspondents: () => http.get<{ items: Named[] }>('/correspondents'),
  docTypes: () => http.get<{ items: Named[] }>('/doc-types'),
  /** kind: correspondents | doc-types | tags */
  createNamed: (kind: string, b: Record<string, unknown>) => http.post<Named>(`/${kind}`, b),
  updateNamed: (kind: string, id: string, b: Record<string, unknown>) => http.patch<Named>(`/${kind}/${id}`, { id, ...b }),
  deleteNamed: (kind: string, id: string) => http.del(`/${kind}/${id}`),
  mergeNamed: (kind: string, id: string, into: string) => http.post(`/${kind}/${id}/merge`, { id, into }),
  assignAsn: (id: string, asn?: number) => http.post<DocDetail>(`/documents/${id}/asn`, asn ? { asn } : {}),
  buttons: (id: string) => http.get<{ items: { id: string; name: string }[] }>(`/documents/${id}/buttons`),
  press: (id: string, workflow_id: string) => http.post<DocDetail>(`/documents/${id}/press`, { workflow_id }),
  workflows: () => http.get<{ items: Workflow[] }>('/workflows'),
  saveWorkflow: (w: Workflow) => http.post<Workflow>('/workflows', w),
  deleteWorkflow: (id: string) => http.del(`/workflows/${id}`),
  channels: () => http.get<{ items: Channel[]; calendar_url: string; calendar_expires?: string | null; vapid_public_key: string; available: string[] }>('/notify/channels'),
  renewCalendar: () => http.post<{ calendar_url?: string }>('/notify/calendar/renew'),
  saveChannel: (c: Partial<Channel>) => http.post<Channel>('/notify/channels', c),
  deleteChannel: (id: string) => http.del(`/notify/channels/${id}`),
  testChannel: (id: string) => http.post<{ notes: string[] }>(`/notify/channels/${id}/test`),
  trash: (id: string) => http.del(`/documents/${id}`),
  restore: (id: string) => http.post<DocDetail>(`/documents/${id}/restore`),
  reread: (id: string) => http.post<DocDetail>(`/documents/${id}/reread`),
  tags: () => http.get<{ items: Tag[] }>('/tags'),
  views: () => http.get<{ items: View[] }>('/views'),
  createView: (name: string, query: Record<string, unknown>) => http.post<View>('/views', { name, query }),
  deleteView: (id: string) => http.del(`/views/${id}`),
  updateView: (id: string, b: { name?: string; hidden?: boolean; position?: number }) => http.patch<View>(`/views/${id}`, { id, ...b }),
  sources: () => http.get<{ items: Source[] }>('/sources'),
  saveSource: (b: Record<string, unknown>) => http.post<Source>('/sources', b),
  deleteSource: (id: string) => http.del(`/sources/${id}`),
  runSource: (id: string) => http.post<{ found: number; documents: number; failed: number; errors: string[] }>(`/sources/${id}/run`),
  tasks: () => http.get<{ total: number; items: DocSummary[] }>('/tasks'),
  proposals: () => http.get<{ items: Proposal[] }>('/proposals'),
  decide: (id: string, accept: boolean) => http.post(`/proposals/${id}/decide`, { id, accept }),
  ask: (question: string) => http.post<{ answer?: string | null; model: boolean; sources: { n: number; id: string; title: string; snippet?: string | null }[] }>('/ask', { question }),
  audit: (document_id: string) => http.get<{ items: { id: number; at: string; actor: string; action: string }[]; chain_ok: boolean }>('/audit', { document_id }),
  mailboxes: () => http.get<{ items: Mailbox[] }>('/mailboxes'),
  saveMailbox: (b: Record<string, unknown>) => http.post<Mailbox>('/mailboxes', b),
  deleteMailbox: (id: string) => http.del(`/mailboxes/${id}`),
  testMailbox: (id: string) => http.post<{ messages: number; matching: number; keywords_allowed: boolean }>(`/mailboxes/${id}/test`),
  fetchMailbox: (id: string) => http.post<{ new: number; documents: number; failed: number; errors: string[] }>(`/mailboxes/${id}/fetch`),
  quarantine: async () => { const r = await http.get<Held[] | { items: Held[] }>('/quarantine'); return Array.isArray(r) ? r : r.items },
  release: (id: string) => http.post<{ document_id: string; readable?: boolean; space_name?: string | null }>(`/quarantine/${id}/release`),
  discard: (id: string) => http.post(`/quarantine/${id}/discard`),
  users: () => http.get<{ items: User[] }>('/users'),
  saveUser: (b: Record<string, unknown>) => http.post<User>('/users', b),
  resetPassword: (id: string, admin_password: string) => http.post<{ one_time_password: string }>(`/users/${id}/password-reset`, { admin_password }),
  groups: () => http.get<{ items: Group[]; entities?: { id: string; name: string }[] }>('/groups'),
  saveGroup: (b: { id?: string; name: string; description?: string | null; sync?: boolean }) => http.post<Group>('/groups', b),
  deleteGroup: (id: string) => http.del(`/groups/${id}`),
  groupMember: (id: string, user_id: string, member: boolean) => http.post<Group>(`/groups/${id}/members`, { user_id, member }),
  spaceGroup: (space: string, group_id: string, access: 'read' | 'write' | 'none') => http.post(`/spaces/${space}/groups`, { group_id, access }),
  scanSettings: () => http.get<ScanSettings>('/scan-settings'),
  saveScanSettings: (b: { inbox_visibility: string; personal_folders: boolean }) => http.post<ScanSettings>('/scan-settings', b),
  recipients: () => http.get<{ items: { space_id: string; name: string; kind: string }[] }>('/shared-inbox/recipients'),
  assign: (id: string, space_id: string) => http.post<{ id: string; space_id: string; learned: string[] }>(`/shared-inbox/${id}/assign`, { space_id }),
  move: (id: string, space_id: string) => http.post<DocDetail>(`/documents/${id}/move`, { space_id }),
  sendBack: (id: string) => http.post<{ id: string; space_id: string }>(`/shared-inbox/${id}/return`),
  saveSenders: (b: { user_id?: string; own: string[]; allowed: string[] }) => http.post<Senders>('/inbox/senders', b),
  confirmOwn: (token: string) => http.post<Senders>('/inbox/own/confirm', { token }),
  approveOwn: (user_id: string, address: string, accept: boolean) => http.post<Senders>('/inbox/own/approve', { user_id, address, accept }),
  secret: () => http.get<Secret>('/inbox/secret'),
  saveSecret: (b: { enabled: boolean; only: boolean; rotate?: boolean }) => http.post<Secret>('/inbox/secret', b),
  sharedInbox: () => http.get<{ items: (DocSummary & { recipient?: Recipient | null })[] }>('/shared-inbox'),
  learned: () => http.get<Learned>('/learned'),
  forgetLearned: (space_id: string, key: string) => http.post('/learned/forget', { space_id, key }),
  resetLearned: (space_id: string, section: 'suggestions' | 'variants' | 'csv') => http.post('/learned/reset', { space_id, section }),
  forgetVariant: (id: number) => http.del(`/shared-inbox/variants/${id}`),
  forgetCsvMapping: (account_id: string) => http.post(`/accounts/${account_id}/csv-mapping`, { mapping: null }),
  changePassword: (current: string, next: string) => http.post('/account/password', { current, new: next }),
  upload(files: File[], space_id?: string) {
    const form = new FormData()
    files.forEach(f => form.append('files', f, f.name))
    if (space_id) form.append('space_id', space_id)
    return http.form<UploadResult>('/documents/upload', form)
  },
  /** The export as a file: the same filters as the list; `truncated` when the server capped it. */
  async exportZip(query: Record<string, unknown>, viewId?: string) {
    const r = await send('GET', viewId ? `/views/${viewId}/export` : '/export', { query: viewId ? undefined : query })
    return { blob: await r.blob(), truncated: r.headers.get('X-Docs-Truncated') === '1', response: r }
  },
}

/** In demo mode (no server) pictures and files are answered in the browser. */
const media = (path: string) => (window as unknown as { __docsDemo?: { url: (p: string) => string } }).__docsDemo?.url(path) ?? path
export const fileUrl = (id: string, download = false) => media(`/api/v1/files/${id}${download ? '?download=true' : ''}`)
export const originalUrl = (docId: string) => media(`/api/v1/documents/${docId}/original`)
export const thumbUrl = (id: string) => media(`/api/v1/documents/${id}/thumbnail`)
export const pageUrl = (id: string, n: number, w = 1200) => media(`/api/v1/documents/${id}/page/${n}?w=${w}`)
