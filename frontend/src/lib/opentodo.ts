// OpenTodo (backend todos.py): the person's own connection and the tasks and notes linked to documents. The connection
// is loaded once and shared by every place that shows an OpenTodo action; nothing of it shows without a connection.
import { useEffect, useSyncExternalStore } from 'react'
import { http } from './http'

export type TodoKind = 'task' | 'note'
export type TodoState = 'open' | 'done' | 'deleted'
export type TodoConnection = {
  connected: boolean; base_url?: string | null; base_url_fixed?: boolean; account?: string | null; server_version?: string | null; encrypted?: boolean
  default_project_id?: string | null; default_project_name?: string | null; docs_url?: string | null; docs_url_fixed?: boolean
  hook: 'auto' | 'manual' | 'off'; hook_url?: string | null; hook_note?: string | null; hook_seen_at?: string | null
  done_tag?: boolean; checked_at?: string | null; last_error?: string | null
}
export type TodoProject = { id: string; name?: string | null }
export type TodoCheck = { account?: string | null; server_version?: string | null; encrypted: boolean; projects: TodoProject[] }
export type TodoLink = { id: string; document_id: string; kind: TodoKind; remote_id: string; url: string; title?: string | null; due?: string | null
  state: TodoState; attached?: string | null; created_at: string; updated_at: string }
export type TodoList = { connected: boolean; encrypted: boolean; stale: boolean; items: TodoLink[] }
export type TodoDraft = { kind: TodoKind; title: string; due?: string | null; description: string; project_id?: string | null; link: string }
export type TodoItem = { kind: TodoKind; id: string; title?: string | null; due?: string | null; state: TodoState; url: string; linked: boolean }
export type TodoCreate = { kind: TodoKind; title?: string; due?: string | null; clear_due?: boolean; project_id?: string | null; description?: string }

export const todoApi = {
  connection: () => http.get<TodoConnection>('/todo/connection'),
  connect: (b: { base_url: string; token?: string; default_project_id?: string | null; default_project_name?: string | null; docs_url?: string | null
    done_tag?: boolean; hook_secret?: string; auto_hook?: boolean }) => http.post<TodoConnection>('/todo/connection', b),
  disconnect: () => http.del('/todo/connection'),
  check: () => http.get<TodoCheck>('/todo/check'),
  projects: () => http.get<{ items: TodoProject[] }>('/todo/projects'),
  draft: (id: string, kind: TodoKind) => http.get<TodoDraft>(`/documents/${id}/todo-draft`, { kind }),
  list: (id: string, refresh = false) => http.get<TodoList>(`/documents/${id}/todos`, { refresh }),
  create: (id: string, b: TodoCreate) => http.post<TodoLink>(`/documents/${id}/todos`, b),
  createMany: (b: { ids: string[]; mode: 'each' | 'one'; kind: TodoKind; title?: string; due?: string | null; project_id?: string | null }) =>
    http.post<{ items: TodoLink[]; skipped: { id: string; code: string }[] }>('/todos/batch', b),
  search: (q: string, kind: 'all' | TodoKind, document_id?: string) => http.get<{ encrypted: boolean; items: TodoItem[] }>('/todo/search', { q, kind, document_id }),
  link: (id: string, ref: string, kind?: TodoKind) => http.post<TodoLink>(`/documents/${id}/todos/link`, { ref, kind }),
  unlink: (id: string, linkId: string) => http.del(`/documents/${id}/todos/${linkId}`),
}

// --- the connection, shared ---------------------------------------------------------------------------------------------
let current: TodoConnection | null | undefined  // undefined: not asked yet; null: could not be asked
let asking: Promise<void> | null = null
const subs = new Set<() => void>()
const set = (c: TodoConnection | null) => { current = c; subs.forEach(f => f()) }

/** Ask again (after connecting or disconnecting). */
export function reloadTodoConnection(): Promise<void> {
  asking = todoApi.connection().then(set, () => set(null)).finally(() => { asking = null })
  return asking
}

/** The person's OpenTodo connection; null while unknown or when there is none (then nothing of OpenTodo is shown). */
export function useTodoConnection(): TodoConnection | null {
  const c = useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => current)
  useEffect(() => { if (current === undefined && !asking) void reloadTodoConnection() }, [])
  return c?.connected ? c : null
}

/** Only for tests: forget the cached connection. */
export function resetTodoConnection(c?: TodoConnection | null) { current = c === undefined ? undefined : c; asking = null }
