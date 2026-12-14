// The tag hierarchy in the app: a label may sit under another label (Tag.parent_id, at most MAX_DEPTH levels). A filter
// on a tag also finds the documents of the tags below it (the server does that, document.list). Here: the tags in tree
// order with their depth (Settings › Filing, the filter column), the path "Parent › Child" for chips and search
// results, which tags may become a tag's parent, and the collapsed branches of Settings › Filing (per browser).
import type { Tag } from '../api'
import { groupTags, tagLabel } from './docs'

export const MAX_DEPTH = 5
export const PATH_SEP = ' › '

type TreeTag = Pick<Tag, 'id' | 'name' | 'kind'> & { parent_id?: string | null }
export type TreeRow<T extends TreeTag> = { tag: T; depth: number; ancestors: string[]; children: number }

/** The parent of each tag, if that parent is in the list. */
function parents<T extends TreeTag>(tags: T[]): Map<string, string> {
  const ids = new Set(tags.map(x => x.id))
  return new Map(tags.filter(x => x.parent_id && ids.has(x.parent_id) && x.parent_id !== x.id).map(x => [x.id, x.parent_id!]))
}

/** Parent, grandparent … of a tag (a circle stops the walk). */
function chain(id: string, up: Map<string, string>): string[] {
  const out: string[] = []
  for (let x = up.get(id); x && x !== id && !out.includes(x); x = up.get(x)) out.push(x)
  return out
}

/** The tags in tree order: each parent followed by the tags below it (in the order of the list), with depth (0 at the
 *  top). `hidden` tags (deleted, waiting for Undo) are left out; the tags below them move up to the next shown tag above,
 *  as the server will do. A circle in the data shows its first tag at the top. */
export function tagTree<T extends TreeTag>(tags: T[], hidden: Set<string> = new Set()): TreeRow<T>[] {
  const up = parents(tags)
  const shown = tags.filter(x => !hidden.has(x.id))
  const shownUp = new Map<string, string>()
  for (const x of shown) {
    const above = chain(x.id, up).find(a => !hidden.has(a))
    if (above) shownUp.set(x.id, above)
  }
  const kids = new Map<string, T[]>()
  for (const x of shown) { const p = shownUp.get(x.id); if (p) kids.set(p, [...(kids.get(p) ?? []), x]) }
  const out: TreeRow<T>[] = []
  const seen = new Set<string>()
  const walk = (x: T, ancestors: string[]) => {
    if (seen.has(x.id)) return
    seen.add(x.id)
    out.push({ tag: x, depth: ancestors.length, ancestors, children: kids.get(x.id)?.length ?? 0 })
    for (const c of kids.get(x.id) ?? []) walk(c, [...ancestors, x.id])
  }
  for (const x of shown) if (!shownUp.has(x.id)) walk(x, [])
  for (const x of shown) walk(x, [])  // tags of a circle: nothing above them reached them
  return out
}

/** "Parent › Child" in the reader's language (status tags translated). */
export function tagPath<T extends TreeTag>(tag: T, tags: T[]): string {
  const byId = new Map(tags.map(x => [x.id, x]))
  return [...chain(tag.id, parents(tags)).reverse().map(id => byId.get(id)!), tag].map(tagLabel).join(PATH_SEP)
}

/** The path of the tag with this name (the name itself when it is no tag here). */
export function pathOfName<T extends TreeTag>(name: string, tags: T[]): string {
  const tag = tags.find(x => x.name === name) ?? tags.find(x => x.name.toLowerCase() === name.toLowerCase())
  return tag ? tagPath(tag, tags) : name
}

/** Levels of the subtree under and with this tag (1: no tags below it). */
export function height<T extends TreeTag>(id: string, tags: T[]): number {
  const kids = new Map<string, string[]>()
  for (const [c, p] of parents(tags)) kids.set(p, [...(kids.get(p) ?? []), c])
  const seen = new Set<string>()
  const down = (x: string): number => {
    if (seen.has(x)) return 0
    seen.add(x)
    return 1 + Math.max(0, ...(kids.get(x) ?? []).map(down))
  }
  return down(id)
}

/** The tags this tag may be put under: labels that are not the tag itself, not below it and not too deep. */
export function parentChoices<T extends TreeTag>(tag: T | null, tags: T[]): T[] {
  if (tag?.kind === 'status') return []
  const up = parents(tags)
  const levels = tag ? height(tag.id, tags) : 1
  return tags.filter(x => x.kind !== 'status' && (!tag || (x.id !== tag.id && !chain(x.id, up).includes(tag.id)))
    && chain(x.id, up).length + 1 + levels <= MAX_DEPTH)
}

/** Tree rows by the group of their top tag (as groupTags groups tags): a tag stays under its parent whatever its own group. */
export function groupTree<T extends TreeTag & { group?: string | null }>(rows: TreeRow<T>[]): [string, TreeRow<T>[]][] {
  const groups = new Map<string, TreeRow<T>[]>()
  let current: TreeRow<T>[] = []
  for (const r of rows) {
    if (r.depth === 0) {
      const key = groupTags([r.tag])[0][0]
      current = groups.get(key) ?? []
      groups.set(key, current)
    }
    current.push(r)
  }
  return [...groups.entries()]
}

/** Rows not inside a collapsed branch. */
export const openRows = <T extends TreeTag>(rows: TreeRow<T>[], collapsed: Set<string>) => rows.filter(r => !r.ancestors.some(a => collapsed.has(a)))

const COLLAPSED_KEY = 'docs.tagTree.collapsed'

/** Branches collapsed in Settings › Filing on this browser (nothing when the browser keeps nothing). */
export function loadCollapsed(): Set<string> {
  try {
    const v = JSON.parse(localStorage.getItem(COLLAPSED_KEY) ?? '[]')
    return new Set(Array.isArray(v) ? v.filter(x => typeof x === 'string') : [])
  } catch {
    return new Set()
  }
}

export function saveCollapsed(ids: Set<string>) {
  try { localStorage.setItem(COLLAPSED_KEY, JSON.stringify([...ids])) } catch { /* private window, storage blocked: not kept */ }
}
