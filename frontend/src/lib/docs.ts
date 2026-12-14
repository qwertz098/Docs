// Names and small helpers around documents that several pages need.
import type { FileInfo, ReceiptData, Tag } from '../api'
import { fmtDate as i18nDate, t, tMaybe, type Key } from '../i18n'
import { toast } from './toast'

export const fmtDate = (d?: string | null) => i18nDate(d)

/** Status tags in the chosen language, own tags as named. */
export const tagLabel = (x: Pick<Tag, 'kind' | 'name'>) => (x.kind === 'status' ? tMaybe(`st_${x.name}`) ?? x.name : x.name)

/** Tags by group: status first, then the own groups, "Tags" for those without a group. */
export function groupTags<T extends Pick<Tag, 'kind'> & { group?: string | null }>(tags: T[]): [string, T[]][] {
  const g = new Map<string, T[]>()
  for (const x of tags) {
    const k = x.kind === 'status' ? t('statusGroup') : x.group || t('labels')
    g.set(k, [...(g.get(k) ?? []), x])
  }
  return [...g.entries()]
}

/** Names of the workflows Docs ships, in the chosen language while nobody renamed them. */
const WF_TEMPLATES: Record<string, Key> = { 'Rechnung erkennen': 'wf_invoice', 'Erinnern vor Fälligkeit': 'wf_remind', 'Unbearbeitete Dokumente': 'wf_unprocessed', 'Papier vernichten': 'wf_destroy', 'Bezahlt': 'wf_paid' }
export const wfName = (name: string) => (WF_TEMPLATES[name] ? t(WF_TEMPLATES[name]) : name)

/** Name of a document type: built-in types in the chosen language, own types as named. */
export const typeName = (code?: string | null, name?: string | null) => (code ? tMaybe(`dt_${code}`) ?? name ?? code : '')

/** Drag a document out to the desktop or the file explorer (Chrome and Edge store the original there).
 *  Elsewhere dragging simply does nothing; the download button stays. */
export function dragOut(e: React.DragEvent, url: string, filename: string, contentType = 'application/octet-stream') {
  const abs = new URL(url, location.href).href
  const name = filename.replace(/[:\\/]/g, '_')
  e.dataTransfer.setData('DownloadURL', `${contentType}:${name}:${abs}`)
  e.dataTransfer.setData('text/uri-list', abs)
  e.dataTransfer.effectAllowed = 'copy'
}

/** Keyboard shortcuts only when nothing else wants the key: focus on the page itself or on `zone` (the stack card),
 *  never on links, buttons or fields, and never while a dialog is open. */
export function shortcutAllowed(e: KeyboardEvent, zone?: HTMLElement | null): boolean {
  if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return false
  if (document.querySelector('dialog[open]')) return false
  const el = e.target as HTMLElement | null
  if (!el || el === document.body || el === document.documentElement) return true
  if (zone && el === zone) return true
  // After a page change the focus sits on the page heading or the main area: that counts as "the page itself".
  return el.matches('main#main, main#main h1')
}

/** Docs recognised the document's file as a bank file (statement, payment file; fields set when it was stored or read again). */
export const isBankFile = (d: { fields?: Record<string, unknown> }) => typeof d.fields?.bank_format === 'string'
/** An e-invoice (XRechnung XML, ZUGFeRD/Factur-X PDF): what the server read of it (field `_einvoice`), or null. */
export const einvoiceOf = (d: { fields?: Record<string, unknown> }) => {
  const v = d.fields?._einvoice
  return v && typeof v === 'object' ? v as { format?: string; embedded?: boolean; kind?: string; warnings?: string[] } : null
}
/** The TSE code of a receipt (KassenSichV) the server read from the scan (field `_receipt`), or null. */
export const receiptOf = (d: { fields?: Record<string, unknown> }) => {
  const v = d.fields?._receipt
  return v && typeof v === 'object' && !Array.isArray(v) ? v as ReceiptData : null
}
const COLUMNS = ['doc_date', 'due_date', 'amount', 'currency', 'doc_type', 'correspondent']
/** Keys of an e-invoice's suggestions (source "einvoice", or another exact source such as "receipt_qr") the document has
 * no value for yet: what "Take over" fills in. A value a person set (or took over before) is never replaced. */
export function einvoicePending(d: { fields?: Record<string, unknown>; suggestions?: Record<string, unknown> } & Record<string, unknown>, source = 'einvoice'): string[] {
  return Object.entries(d.suggestions ?? {}).filter(([k, v]) => {
    if (!v || typeof v !== 'object' || Array.isArray(v) || (v as { source?: string }).source !== source) return false
    const own = COLUMNS.includes(k) ? d[k] : d.fields?.[k]
    return own == null || own === ''
  }).map(([k]) => k)
}
const MAIL_TYPES = ['message/rfc822', 'application/vnd.ms-outlook']
/** A mail kept as a document (.eml, Outlook .msg): shown as a mail, not as pages. */
export const isMail = (d: { files: FileInfo[] }) => d.files.some(f => f.role === 'main' && (MAIL_TYPES.includes(f.content_type) || /\.(eml|msg)$/i.test(f.filename)))
/** The PDF the renderer made of a web page or an Office file (the original stays the document's file), or undefined. */
export const renderedFile = (d: { files: FileInfo[] }) => d.files.find(f => f.role === 'derived' && f.derived?.how === 'rendered')
/** The file whose pages are shown: the PDF made of a web page or an Office file, else the original. */
export const viewFile = (d: { files: FileInfo[] }) => renderedFile(d) ?? d.files.find(f => f.role === 'main')
/** "Made from HTML" / "Made from Word" …: the label of a rendered PDF by what it was made from. */
export const renderedLabel = (f: FileInfo) => tMaybe(`rendered_${f.derived?.source ?? ''}`) ?? t('rendered_other')
/** A PDF that needs its password before it can be read; false once a person made the unlocked copy. */
export const isLocked = (d: { fields?: Record<string, unknown>; files: FileInfo[] }) => d.fields?._locked === true && !d.files.some(f => f.role === 'derived' && f.derived?.how !== 'rendered')

/** Remove a tag and offer to put it back (the message's Undo, or Z / Ctrl+Z). */
export function removeTag(tag: Pick<Tag, 'kind' | 'name'> & { group?: string | null }, remove: (name: string) => void, add: (name: string, group?: string | null) => void) {
  remove(tag.name)
  toast(t('tagRemovedToast', tagLabel(tag)), () => add(tag.name, tag.group))
}
