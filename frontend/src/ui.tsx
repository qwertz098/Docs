// Small shared UI pieces: toast with undo, tag chips, suggestion chips, tag editor with autocomplete.
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react'
import { api, type DocDetail, type Tag } from './api'
import { fmtDate as i18nDate, fmtNumber, t, tMaybe, type Key } from './i18n'

type Toast = { id: number; text: string; undo?: () => void }
let toasts: Toast[] = []
const subs = new Set<() => void>()
const emit = () => subs.forEach(f => f())
const UNDO_MS = 10000
let lastUndo: Toast | null = null

/** A message; with `undo` it carries a "Undo" button for 10 seconds (also Ctrl/⌘+Z, and Z on the stack). */
export function toast(text: string, undo?: () => void) {
  const item: Toast = { id: Date.now() + Math.random(), text, undo }
  toasts = [...toasts, item]
  if (undo) lastUndo = item
  emit()
  setTimeout(() => { dismiss(item) }, undo ? UNDO_MS : 3500)
}

function dismiss(item: Toast) {
  toasts = toasts.filter(x => x.id !== item.id)
  if (lastUndo?.id === item.id) lastUndo = null
  emit()
}

function runUndo(item: Toast) {
  dismiss(item)
  item.undo?.()
}

/** Undo the latest step that can still be undone; false when there is none. */
export function undoLast(): boolean {
  if (!lastUndo) return false
  runUndo(lastUndo)
  return true
}

// Steps without a way back on the server (delete, merge, new link) are not asked about: the item disappears at once
// and the step runs when the undo time is over. Lists filter with useHidden(), so the item is gone meanwhile.
let hidden = new Set<string>()
const hiddenSubs = new Set<() => void>()
const pendingSteps = new Set<() => void>()

export function useHidden(): Set<string> {
  return useSyncExternalStore(cb => { hiddenSubs.add(cb); return () => hiddenSubs.delete(cb) }, () => hidden)
}

function setHidden(id: string, on: boolean) {
  hidden = new Set(hidden)
  if (on) hidden.add(id); else hidden.delete(id)
  hiddenSubs.forEach(f => f())
}

export function afterUndo(text: string, id: string, run: () => Promise<unknown>) {
  setHidden(id, true)
  let cancelled = false
  const go = () => {
    clearTimeout(timer)
    if (!pendingSteps.delete(go) || cancelled) return
    run().catch(e => toast(`${t('error')}: ${(e as Error).message}`)).finally(() => setHidden(id, false))
  }
  const timer = setTimeout(go, UNDO_MS)
  pendingSteps.add(go)
  toast(text, () => { cancelled = true; clearTimeout(timer); pendingSteps.delete(go); setHidden(id, false) })
}

if (typeof window !== 'undefined') {
  // Leaving the page carries out what is still waiting (the user did not undo it).
  window.addEventListener('pagehide', () => [...pendingSteps].forEach(f => f()))
  window.addEventListener('keydown', e => {
    const el = e.target as HTMLElement | null
    if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z' && !el?.closest('input, textarea, select, [contenteditable]')) {
      if (undoLast()) e.preventDefault()
    }
  })
}

export function Toasts() {
  const list = useSyncExternalStore(cb => { subs.add(cb); return () => subs.delete(cb) }, () => toasts)
  return (
    <div className="toasts" role="status" aria-live="polite">
      {list.map(x => (
        <div key={x.id} className="toast">
          <span>{x.text}</span>
          {x.undo && <button className="link" onClick={() => runUndo(x)}>{t('undo')}</button>}
        </div>
      ))}
    </div>
  )
}

const SOURCE_MARK: Record<string, string> = { rule: '⚙', rules: '⚙', llm: '✦', ai: '✦', erp: 'ERP', mail: '✉', user: '' }

export function SourceMark({ source }: { source?: string | null }) {
  const mark = SOURCE_MARK[source ?? 'user'] ?? ''
  if (!mark) return null
  return <span className={`src src-${source}`} title={t(`src_${source}` as Key)}>{mark}</span>
}

export function TagChip({ tag, onRemove }: { tag: Tag & { source?: string | null }; onRemove?: () => void }) {
  return (
    <span className={`chip ${tag.kind === 'status' ? 'status' : ''}`} style={{ ['--c' as string]: tag.color }}>
      <i className="dot" />
      {tag.kind === 'status' ? tMaybe(`st_${tag.name}`) ?? tag.name : tag.name}
      <SourceMark source={tag.source} />
      {onRemove && <button className="x" aria-label={t('remove')} onClick={onRemove}>×</button>}
    </span>
  )
}

export type TagSuggestion = { name: string; group?: string | null; existing: boolean; source: string }

export function SuggestChip({ s, onTake, index }: { s: TagSuggestion; onTake: () => void; index?: number }) {
  return (
    <button className={`chip ghost ${s.existing ? '' : 'new'}`} onClick={onTake} title={s.existing ? t('fromPool') : t('newTag')}>
      + {s.name}{!s.existing && <em>{t('new')}</em>}<SourceMark source={s.source} />{index && index < 10 ? <span className="key">{index}</span> : null}
    </button>
  )
}

/** Tag editor: chips of the document by group, typing completes from the pool, Enter adds (new tags in the group). */
export function TagEditor({ tags, pool, onAdd, onRemove }: {
  tags: (Tag & { source?: string | null; group?: string | null })[]; pool: (Tag & { group?: string | null })[]
  onAdd: (name: string, group?: string | null) => void; onRemove: (name: string) => void
}) {
  const [q, setQ] = useState('')
  const [focus, setFocus] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const have = new Set(tags.map(x => x.name.toLowerCase()))
  const groups = useMemo(() => {
    const g = new Map<string, typeof tags>()
    for (const x of tags) {
      const k = x.kind === 'status' ? t('statusGroup' as Key) : x.group || t('labels' as Key)
      g.set(k, [...(g.get(k) ?? []), x])
    }
    return [...g.entries()]
  }, [tags])
  const options = pool.filter(p => !have.has(p.name.toLowerCase()) && p.name.toLowerCase().includes(q.toLowerCase())).slice(0, 8)
  const add = (name: string, group?: string | null) => { if (name.trim()) onAdd(name.trim(), group); setQ(''); input.current?.focus() }
  return (
    <div className="tag-editor">
      {groups.map(([g, list]) => (
        <div key={g} className="tag-row">
          <span className="group">{g}</span>
          {list.map(x => <TagChip key={x.id} tag={x} onRemove={() => onRemove(x.name)} />)}
        </div>
      ))}
      <div className="tag-input">
        <input ref={input} value={q} placeholder={t('addTag')} onFocus={() => setFocus(true)} onBlur={() => setTimeout(() => setFocus(false), 150)}
          onChange={e => setQ(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); add(options[0] && options[0].name.toLowerCase() === q.toLowerCase() ? options[0].name : q) } }} />
        <button type="button" className="btn plus" aria-label={t('addTag')} disabled={!q.trim()}
          onMouseDown={e => e.preventDefault()} onClick={() => { const hit = pool.find(p => p.name.toLowerCase() === q.trim().toLowerCase()); add(hit ? hit.name : q, hit?.group) }}>+</button>
        {focus && (q || options.length > 0) && (
          <div className="options">
            {options.map(o => (
              <button key={o.id} onMouseDown={e => e.preventDefault()} onClick={() => add(o.name, o.group)}>
                <i className="dot" style={{ ['--c' as string]: o.color }} />{o.kind === 'status' ? t(`st_${o.name}` as Key) : o.name}
                {o.group && <small>{o.group}</small>}
              </button>
            ))}
            {q && !pool.some(p => p.name.toLowerCase() === q.toLowerCase()) && (
              <button onMouseDown={e => e.preventDefault()} onClick={() => add(q)}>+ „{q}“ <small>{t('newTag' as Key)}</small></button>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export function useKeys(map: Record<string, () => void>, deps: unknown[]) {
  useEffect(() => {
    const on = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (el && ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName)) return
      if (e.ctrlKey || e.metaKey || e.altKey) return  // Ctrl/⌘+Z and other shortcuts are handled elsewhere
      const f = map[e.key]
      if (f) { e.preventDefault(); f() }
    }
    window.addEventListener('keydown', on)
    return () => window.removeEventListener('keydown', on)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
}

export const fmtDate = (d?: string | null) => i18nDate(d)
/** Name of a document type: built-in types in the chosen language, own types as named. */
/** Names of the workflows Docs ships, in the chosen language while nobody renamed them. */
const WF_TEMPLATES: Record<string, string> = { 'Rechnung erkennen': 'wf_invoice', 'Erinnern vor Fälligkeit': 'wf_remind', 'Unbearbeitete Dokumente': 'wf_unprocessed', 'Papier vernichten': 'wf_destroy', 'Bezahlt': 'wf_paid' }
export const wfName = (name: string) => (WF_TEMPLATES[name] ? tMaybe(WF_TEMPLATES[name]) ?? name : name)
export const typeName = (code?: string | null, name?: string | null) => (code ? tMaybe(`dt_${code}`) ?? name ?? code : '')
export const fmtAmount = (a?: number | null, c?: string | null) => (a == null ? '' : `${fmtNumber(a, 2)} ${c ?? ''}`.trim())

/** Button workflows that fit this document (e.g. “Paid”), from the workflow toolbox. */
export function WorkflowButtons({ id, version, onDone }: { id: string; version?: string; onDone: (d: DocDetail) => void }) {
  const [items, setItems] = useState<{ id: string; name: string }[]>([])
  useEffect(() => { api.buttons(id).then(r => setItems(r.items)).catch(() => setItems([])) }, [id, version])
  return <>{items.map(b => (
    <button key={b.id} className="btn primary" onClick={async () => {
      try { const d = await api.press(id, b.id); toast(`${wfName(b.name)}: ${d.title}`); onDone(d) } catch (e) { toast(`${t('error')}: ${(e as Error).message}`) }
    }}>✓ {wfName(b.name)}</button>
  ))}</>
}

/** Tell every open list that documents changed (they reload). */
export const changed = () => window.dispatchEvent(new Event('docs:changed'))

/** Drag a document out to the desktop or the file explorer (Chrome and Edge: the browser stores the original there).
 *  Elsewhere dragging simply does nothing; the download button stays. */
export function dragOut(e: React.DragEvent, url: string, filename: string, contentType = 'application/octet-stream') {
  const abs = new URL(url, location.href).href
  const name = filename.replace(/[:\\/]/g, '_')
  e.dataTransfer.setData('DownloadURL', `${contentType}:${name}:${abs}`)
  e.dataTransfer.setData('text/uri-list', abs)
  e.dataTransfer.effectAllowed = 'copy'
}
