// Thin client for the Docs API (/api/v1, see /docs for Swagger).
export type Tag = { id: string; name: string; kind: 'label' | 'status'; color: string; group?: string | null; match?: string | null; matching?: string; source?: string | null; count?: number | null }
export type Source = { id: string; name: string; kind: string; path: string; username?: string | null; has_password: boolean; recursive: boolean; subfolder_tags: boolean; tags: string[]; after: string; interval_min: number; enabled: boolean; last_run_at?: string | null; last_error?: string | null }
export type FileInfo = { id: string; role: string; version: number; filename: string; content_type: string; size_bytes: number; sha256: string; pages?: number | null; check_result?: string | null }
export type Suggestion = { value: unknown; source: string; check: 'found' | 'check'; existing?: boolean }
export type TagSug = { name: string; group?: string | null; existing: boolean; source: string }
export type DocSummary = {
  id: string; title: string; status: 'inbox' | 'filed'; doc_type?: string | null; correspondent?: string | null; doc_date?: string | null
  amount?: number | null; currency?: string | null; due_date?: string | null; asn?: number | null; paper_location?: string | null; destroy_after?: string | null; tags: Tag[]
  snippet?: string | null; created_at: string; deleted_at?: string | null
}
export type DocDetail = DocSummary & {
  text?: string | null; text_source?: string | null; note?: string | null; fields: Record<string, unknown>
  suggestions: Record<string, Suggestion | TagSug[] | string[]>; source: string; files: FileInfo[]
}
export type View = { id: string; name: string; query: Record<string, unknown>; count: number; builtin?: string | null; hidden?: boolean; position?: number | null; previews?: string[] }
export type Info = { version: string; database: string; ocr: { engine: string; llm: boolean; embeddings: boolean; mail: boolean; llm_name?: string; embed_name?: string; ocr_ai_name?: string }; assistant: boolean; keep_capture_metadata: boolean; counts: Record<string, number> }
export type Proposal = { id: string; command: string; payload: Record<string, unknown>; actor: string; created_at: string }
export type Mailbox = {
  id: string; name: string; host: string; port: number; security: string; username?: string | null; has_password: boolean; folder: string
  only_keyword?: string | null; interval_min: number; read_only: boolean; sync_tags: boolean; store_mail: boolean; mark_filed: boolean
  filed_keyword: string; enabled: boolean; last_run_at?: string | null; last_error?: string | null
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) { super(message); this.status = status }
}

export type Named = { id: string; name: string; code?: string | null; match?: string | null; matching: string; count?: number | null }
export type Cond = { field: string; op: string; value?: unknown }
export type Action = { type: string; [k: string]: unknown }
export type Workflow = { id?: string; name: string; enabled: boolean; position: number; trigger: Record<string, unknown>; conditions: Cond[]; actions: Action[]; space_id?: string | null }
export type Channel = { id: string; kind: string; name: string; config: Record<string, unknown>; minimal: boolean; enabled: boolean; external: boolean }

async function call<T>(method: string, path: string, body?: unknown, query?: Record<string, unknown>): Promise<T> {
  const url = new URL(`/api/v1${path}`, location.origin)
  for (const [k, v] of Object.entries(query ?? {})) if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v))
  const r = await fetch(url, { method, headers: body ? { 'Content-Type': 'application/json' } : undefined, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) {
    let msg = r.statusText
    try { msg = (await r.json()).detail ?? msg } catch { /* not json */ }
    throw new ApiError(typeof msg === 'string' ? msg : JSON.stringify(msg), r.status)
  }
  return r.json()
}

export const api = {
  info: () => call<Info>('GET', '/info'),
  list: (q: Record<string, unknown>) => call<{ total: number; items: DocSummary[] }>('GET', '/documents', undefined, q),
  get: (id: string) => call<DocDetail>('GET', `/documents/${id}`),
  update: (id: string, body: Record<string, unknown>) => call<DocDetail>('PATCH', `/documents/${id}`, body),
  apply: (id: string, keys: string[] = []) => call<DocDetail>('POST', `/documents/${id}/apply-suggestions`, { keys }),
  file: (id: string) => call<DocDetail>('POST', `/documents/${id}/file`),
  unfile: (id: string) => call<DocDetail>('POST', `/documents/${id}/unfile`),
  tag: (id: string, add: string[], remove: string[] = [], group?: string | null) => call<DocDetail>('POST', `/documents/${id}/tags`, { add, remove, group }),
  createTag: (b: Record<string, unknown>) => call<Tag>('POST', '/tags', b),
  updateTag: (id: string, b: Record<string, unknown>) => call<Tag>('PATCH', `/tags/${id}`, b),
  correspondents: () => call<{ items: Named[] }>('GET', '/correspondents'),
  docTypes: () => call<{ items: Named[] }>('GET', '/doc-types'),
  /** kind: correspondents | doc-types | tags */
  createNamed: (kind: string, b: Record<string, unknown>) => call<Named>('POST', `/${kind}`, b),
  updateNamed: (kind: string, id: string, b: Record<string, unknown>) => call<Named>('PATCH', `/${kind}/${id}`, { id, ...b }),
  deleteNamed: (kind: string, id: string) => call<unknown>('DELETE', `/${kind}/${id}`),
  mergeNamed: (kind: string, id: string, into: string) => call<unknown>('POST', `/${kind}/${id}/merge`, { id, into }),
  assignAsn: (id: string, asn?: number) => call<DocDetail>('POST', `/documents/${id}/asn`, asn ? { asn } : {}),
  buttons: (id: string) => call<{ items: { id: string; name: string }[] }>('GET', `/documents/${id}/buttons`),
  press: (id: string, workflow_id: string) => call<DocDetail>('POST', `/documents/${id}/press`, { workflow_id }),
  workflows: () => call<{ items: Workflow[] }>('GET', '/workflows'),
  saveWorkflow: (w: Workflow) => call<Workflow>('POST', '/workflows', w),
  deleteWorkflow: (id: string) => call<unknown>('DELETE', `/workflows/${id}`),
  channels: () => call<{ items: Channel[]; calendar_url: string; vapid_public_key: string; available: string[] }>('GET', '/notify/channels'),
  saveChannel: (c: Partial<Channel>) => call<Channel>('POST', '/notify/channels', c),
  deleteChannel: (id: string) => call<unknown>('DELETE', `/notify/channels/${id}`),
  testChannel: (id: string) => call<{ notes: string[] }>('POST', `/notify/channels/${id}/test`),
  trash: (id: string) => call('DELETE', `/documents/${id}`),
  restore: (id: string) => call<DocDetail>('POST', `/documents/${id}/restore`),
  reread: (id: string) => call<DocDetail>('POST', `/documents/${id}/reread`),
  tags: () => call<{ items: Tag[] }>('GET', '/tags'),
  views: () => call<{ items: View[] }>('GET', '/views'),
  createView: (name: string, query: Record<string, unknown>) => call<View>('POST', '/views', { name, query }),
  deleteView: (id: string) => call('DELETE', `/views/${id}`),
  updateView: (id: string, b: { name?: string; hidden?: boolean; position?: number }) => call<View>('PATCH', `/views/${id}`, { id, ...b }),
  sources: () => call<{ items: Source[] }>('GET', '/sources'),
  saveSource: (b: Record<string, unknown>) => call<Source>('POST', '/sources', b),
  deleteSource: (id: string) => call('DELETE', `/sources/${id}`),
  runSource: (id: string) => call<{ found: number; documents: number; failed: number; errors: string[] }>('POST', `/sources/${id}/run`),
  tasks: () => call<{ total: number; items: DocSummary[] }>('GET', '/tasks'),
  proposals: () => call<{ items: Proposal[] }>('GET', '/proposals'),
  decide: (id: string, accept: boolean) => call('POST', `/proposals/${id}/decide`, { accept }),
  ask: (question: string) => call<{ answer?: string | null; model: boolean; sources: { n: number; id: string; title: string; snippet?: string | null }[] }>('POST', '/ask', { question }),
  audit: (document_id: string) => call<{ items: { id: number; at: string; actor: string; action: string }[]; chain_ok: boolean }>('GET', '/audit', undefined, { document_id }),
  mailboxes: () => call<{ items: Mailbox[] }>('GET', '/mailboxes'),
  saveMailbox: (b: Record<string, unknown>) => call<Mailbox>('POST', '/mailboxes', b),
  deleteMailbox: (id: string) => call('DELETE', `/mailboxes/${id}`),
  testMailbox: (id: string) => call<{ messages: number; matching: number; keywords_allowed: boolean }>('POST', `/mailboxes/${id}/test`),
  fetchMailbox: (id: string) => call<{ new: number; documents: number; failed: number; errors: string[] }>('POST', `/mailboxes/${id}/fetch`),
  async upload(files: File[]) {
    const form = new FormData()
    files.forEach(f => form.append('files', f, f.name))
    const r = await fetch('/api/v1/documents/upload', { method: 'POST', body: form })
    if (!r.ok) throw new ApiError(r.statusText, r.status)
    return r.json() as Promise<{ added: DocDetail[]; errors: { filename: string; message: string }[] }>
  },
}

/** In demo mode (no server) pictures and files are answered in the browser. */
const media = (path: string) => (window as unknown as { __docsDemo?: { url: (p: string) => string } }).__docsDemo?.url(path) ?? path
export const fileUrl = (id: string, download = false) => media(`/api/v1/files/${id}${download ? '?download=true' : ''}`)
export const originalUrl = (docId: string) => media(`/api/v1/documents/${docId}/original`)
export const thumbUrl = (id: string) => media(`/api/v1/documents/${id}/thumbnail`)
export const pageUrl = (id: string, n: number, w = 1200) => media(`/api/v1/documents/${id}/page/${n}?w=${w}`)
