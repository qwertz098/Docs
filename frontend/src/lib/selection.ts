// Choosing documents for a batch (document.batch): single ticks, Shift for a range, all shown, or every match of the
// current filter – then the server resolves the filter itself (and its preview fixes exactly which documents run).
import type { DocSummary } from '../api'

export type Selection = {
  /** Ticked document ids, in the list's order. */
  ids: string[]
  /** Every match of the filter, also those not loaded yet. */
  all: boolean
  /** The last ticked id: Shift extends from here. */
  anchor: string | null
}

export const NONE: Selection = { ids: [], all: false, anchor: null }

const inOrder = (order: string[], ids: Set<string>) => order.filter(id => ids.has(id))

/** Tick or untick one document; with `range`, every document between the last ticked one and this one gets the new
 * state of this one. Leaving "all matches" keeps the shown documents ticked. */
export function toggle(sel: Selection, order: string[], id: string, range = false): Selection {
  const have = new Set(sel.all ? order : sel.ids)
  const on = !have.has(id)
  const a = range && sel.anchor ? order.indexOf(sel.anchor) : -1
  const b = order.indexOf(id)
  const span = a >= 0 && b >= 0 ? order.slice(Math.min(a, b), Math.max(a, b) + 1) : [id]
  for (const x of span) { if (on) have.add(x); else have.delete(x) }
  const extra = sel.all ? [] : sel.ids.filter(x => !order.includes(x) && have.has(x))
  return { ids: [...inOrder(order, have), ...extra], all: false, anchor: id }
}

export const selectShown = (order: string[]): Selection => ({ ids: [...order], all: false, anchor: order[order.length - 1] ?? null })

export const selectMatches = (sel: Selection): Selection => ({ ...sel, all: true })

export const isSelected = (sel: Selection, id: string) => sel.all || sel.ids.includes(id)

/** How many documents the batch takes. */
export const selectedCount = (sel: Selection, total: number) => (sel.all ? total : sel.ids.length)

/** Offer "select all N matches" when every shown document is ticked and the filter has more. */
export const offerMatches = (sel: Selection, order: string[], total: number) =>
  !sel.all && total > order.length && order.length > 0 && order.every(id => sel.ids.includes(id))

/** The `ids` or `filter` part of a document.batch request. Paging does not narrow a filter. */
export function batchTarget(sel: Selection, filter: Record<string, unknown>): { ids: string[] } | { filter: Record<string, unknown> } {
  if (!sel.all) return { ids: sel.ids }
  const f = Object.fromEntries(Object.entries(filter).filter(([k, v]) => !['limit', 'offset'].includes(k) && v !== undefined && v !== '' && !(Array.isArray(v) && !v.length)))
  return { filter: f }
}

/** Add documents to a manual selection (the mails and attachments of the ticked ones): those shown join in the list's
 * order; the others are left out (a selection holds what the list shows). */
export function addShown(sel: Selection, order: string[], more: string[]): Selection {
  if (sel.all) return sel
  const have = new Set([...sel.ids, ...more.filter(id => order.includes(id))])
  return { ...sel, ids: [...inOrder(order, have), ...sel.ids.filter(x => !order.includes(x))] }
}

/** Ids that are gone from the list (filtered away, deleted) are dropped from the selection. */
export const keepShown = (sel: Selection, docs: DocSummary[]): Selection =>
  sel.all ? sel : { ...sel, ids: sel.ids.filter(id => docs.some(d => d.id === id)) }
