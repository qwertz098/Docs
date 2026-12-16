// Pages of a document (components/Pages.tsx): which files have pages, how many, how a page is turned, and turning one
// with Undo in the message. The original file never changes; the server turns the pictures.
import { api, type DocDetail } from '../api'
import { changed } from './events'
import { toast, toastError } from './toast'
import { t } from '../i18n'
import { viewFile } from './docs'

const PAGED = ['application/pdf', 'image/png', 'image/jpeg', 'image/webp', 'image/tiff', 'image/gif', 'image/bmp']

/** The file whose pages are shown: the original, or the PDF the renderer made of a web page or an Office file. */
export const mainFile = (d: DocDetail) => viewFile(d)
/** Pages Docs can show (and turn): PDFs and pictures. */
export const hasPages = (d: DocDetail) => { const f = mainFile(d); return !!f && PAGED.includes(f.content_type) }
export const pageCount = (d: DocDetail) => { const f = mainFile(d); return f?.content_type === 'application/pdf' ? Math.max(1, f.pages ?? 1) : 1 }
export const turnOf = (d: { rotation?: Record<string, number> }, page: number) => d.rotation?.[String(page)] ?? 0
/** A page is turned for display: then "as shown" differs from the original (download, export). */
export const turnedPages = (d: DocDetail) => hasPages(d) && Object.values(d.rotation ?? {}).some(v => v % 360 !== 0)

/** "1–3, 5" */
export function pagesLabel(pages: number[]): string {
  const out: string[] = []
  for (let i = 0; i < pages.length; i++) {
    let j = i
    while (j + 1 < pages.length && pages[j + 1] === pages[j] + 1) j++
    out.push(i === j ? String(pages[i]) : `${pages[i]}–${pages[j]}`)
    i = j
  }
  return out.join(', ')
}

/** Turn one page with Undo in the message. */
export async function turnPage(d: DocDetail, page: number, by: number, set: (x: DocDetail) => void) {
  const before = turnOf(d, page), next = (before + by + 360) % 360
  try {
    set(await api.rotate(d.id, { pages: { [page]: next } }))
    changed('docs')
    toast(t('pgTurned', page), async () => { try { set(await api.rotate(d.id, { pages: { [page]: before } })); changed('docs') } catch (e) { toastError(e) } })
  } catch (e) { toastError(e) }
}
