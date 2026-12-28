// Tag chips, suggestion chips, and the tag editor: a combobox (type to filter the pool, ↓/↑ to choose, Enter to add,
// Esc to close), so it works with the keyboard and screen readers alike.
// One rule everywhere (list, document, stack): a tag's name is a label and does nothing when tapped; the × on an
// editable chip removes the tag (with Undo in the message), "+" adds one. Long names end in "…" (the full name is the
// tooltip), so a chip never grows over its neighbours.
import { useEffect, useId, useMemo, useRef, useState } from 'react'
import type { Tag } from '../api'
import { groupTags, removeTag, tagLabel } from '../lib/docs'
import { tagPath } from '../lib/tagtree'
import { t, tMaybe } from '../i18n'

const SOURCE_MARK: Record<string, string> = { rule: '⚙', rules: '⚙', llm: '✦', ai: '✦', mail: '✉', user: '' }

/** Who set a tag: a rule, the AI, mail – or another app (`app`: the server marks a source that is an app's name, e.g. erp,
 *  vereinsheim; an unknown source that is no app shows nothing). */
export function SourceMark({ source, app = false }: { source?: string | null; app?: boolean }) {
  const src = source ?? 'user'
  const mark = app ? src.slice(0, 3).toUpperCase() : SOURCE_MARK[src] ?? ''
  if (!mark) return null
  const label = app ? t('src_app', src) : tMaybe(`src_${src}`) ?? ''
  return <span className={app ? 'src src-app' : `src src-${src}`} title={label} aria-label={label}>{mark}</span>
}

export function TagChip({ tag, onRemove }: { tag: Tag & { source?: string | null; source_app?: boolean }; onRemove?: () => void }) {
  const label = tagLabel(tag)
  return (
    <span className={`chip ${tag.kind === 'status' ? 'status' : ''} ${onRemove ? 'editable' : ''}`} style={{ ['--c' as string]: tag.color }} title={label}>
      <i className="dot" />
      <span className="name">{label}</span>
      <SourceMark source={tag.source} app={tag.source_app} />
      {onRemove && <button type="button" className="x" aria-label={t('removeTag', label)} title={t('removeTag', label)} onClick={onRemove}><span aria-hidden="true">×</span></button>}
    </span>
  )
}

export type TagSuggestion = { name: string; group?: string | null; existing: boolean; source: string }

export function SuggestChip({ s, onTake, index }: { s: TagSuggestion; onTake: () => void; index?: number }) {
  return (
    <button type="button" className={`chip ghost ${s.existing ? '' : 'new'}`} onClick={onTake} title={s.existing ? t('fromPool') : t('newTag')}>
      + {s.name}{!s.existing && <em>{t('new')}</em>}<SourceMark source={s.source} />{index && index < 10 ? <span className="key" aria-hidden="true">{index}</span> : null}
    </button>
  )
}

type PoolTag = Tag & { group?: string | null }
type Option = { key: string; name: string; group?: string | null; color?: string; label: string; isNew?: boolean }

/** Tag editor: chips of the document by group, typing completes from the pool, Enter adds (new tags in the group). */
export function TagEditor({ tags, pool, onAdd, onRemove, disabled, autoFocus }: {
  tags: (Tag & { source?: string | null; group?: string | null })[]; pool: PoolTag[]
  onAdd: (name: string, group?: string | null) => void; onRemove: (name: string) => void; disabled?: boolean; autoFocus?: boolean
}) {
  const id = useId()
  const [q, setQ] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)
  const input = useRef<HTMLInputElement>(null)
  const have = new Set(tags.map(x => x.name.toLowerCase()))
  const groups = useMemo(() => groupTags(tags), [tags])
  const needle = q.trim().toLowerCase()
  // a tag below another one shows its path ("Haus › Strom"), and typing the parent's name finds it too
  const paths = useMemo(() => new Map(pool.map(p => [p.id, p.parent_id ? tagPath(p, pool) : tagLabel(p)])), [pool])
  const options: Option[] = pool.filter(p => !have.has(p.name.toLowerCase()) && ((paths.get(p.id) ?? '').toLowerCase().includes(needle) || p.name.toLowerCase().includes(needle))).slice(0, 8)
    .map(p => ({ key: p.id, name: p.name, group: p.group, color: p.color, label: paths.get(p.id) ?? tagLabel(p) }))
  if (needle && !pool.some(p => p.name.toLowerCase() === needle)) options.push({ key: '+new', name: q.trim(), label: `+ „${q.trim()}“`, isNew: true })
  const shown = open && options.length > 0
  // inside a box that scrolls (the card on the stack) the list was cut off: bring it into view
  const list = useRef<HTMLUListElement>(null)
  useEffect(() => { if (shown) list.current?.scrollIntoView({ block: 'nearest' }) }, [shown, options.length])
  const add = (name: string, group?: string | null) => {
    if (name.trim()) onAdd(name.trim(), group)
    setQ(''); setActive(-1); input.current?.focus(); setOpen(false)  // the list covers what comes next: typing, a click or ↓ opens it again
  }
  const pick = (o: Option) => add(o.name, o.group)
  return (
    <div className="tag-editor">
      {groups.map(([g, list]) => (
        <div key={g} className="tag-row">
          <span className="group">{g}</span>
          {list.map(x => <TagChip key={x.id} tag={x} onRemove={disabled ? undefined : () => removeTag(x, onRemove, onAdd)} />)}
        </div>
      ))}
      {!disabled && <div className="tag-input">
        <input ref={input} value={q} placeholder={t('addTag')} aria-label={t('addTag')} data-autofocus={autoFocus || undefined} enterKeyHint="done"
          role="combobox" aria-autocomplete="list" aria-expanded={shown} aria-controls={`${id}-list`}
          aria-activedescendant={shown && active >= 0 ? `${id}-o${active}` : undefined}
          onFocus={() => setOpen(true)} onClick={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
          onChange={e => { setQ(e.target.value); setOpen(true); setActive(-1) }}
          onKeyDown={e => {
            if (e.key === 'ArrowDown') { e.preventDefault(); setOpen(true); setActive(a => Math.min(options.length - 1, a + 1)) }
            else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(a => Math.max(-1, a - 1)) }
            else if (e.key === 'Escape') { if (shown) { e.preventDefault(); e.stopPropagation(); setOpen(false); setActive(-1) } }
            else if (e.key === 'Enter') {
              e.preventDefault()
              if (shown && active >= 0) pick(options[active])
              else { const hit = pool.find(p => p.name.toLowerCase() === needle); add(hit ? hit.name : q, hit?.group) }
            }
          }} />
        <button type="button" className="btn plus" aria-label={t('addTag')} disabled={!q.trim()}
          onMouseDown={e => e.preventDefault()} onClick={() => { const hit = pool.find(p => p.name.toLowerCase() === needle); add(hit ? hit.name : q, hit?.group) }}>+</button>
        {shown && (
          <ul ref={list} tabIndex={-1} className="options" role="listbox" id={`${id}-list`} aria-label={t('tags')}>
            {options.map((o, i) => (
              <li key={o.key} id={`${id}-o${i}`} role="option" aria-selected={i === active} className={i === active ? 'active' : ''}
                onMouseDown={e => e.preventDefault()} onClick={() => pick(o)}>
                {!o.isNew && <i className="dot" style={{ ['--c' as string]: o.color }} />}{o.label}
                {o.isNew ? <small>{t('newTag')}</small> : o.group && <small>{o.group}</small>}
              </li>
            ))}
          </ul>
        )}
      </div>}
    </div>
  )
}
