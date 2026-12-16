// The working version (working.py, owner 2026-12-16): the PDF people view, download and send; the original stays in the
// background. At the desktop it can be shown in the browser's own PDF viewer instead of page pictures (zoom, move,
// select and search text), chosen in the settings (owner: „Dann umschaltbar am desktop“, „in einstelung viewer wählbar“).
import type { DocDetail } from '../api'
import { useMedia, useStored } from './hooks'

export const PDF_VIEWER = 'docs.pdf-viewer'
/** A desktop: a wide window and a mouse (phones and tablets keep the page pictures; PDF viewers in frames fail there). */
export const DESKTOP = '(min-width: 900px) and (pointer: fine)'

/** The person's choice for this browser: the browser's PDF viewer (true) or page pictures (false, the default). */
export function usePdfViewerChoice(): [boolean, (v: boolean) => void] {
  return useStored(PDF_VIEWER, false)
}

/** Whether the document has a working version other than nothing (ready, the original itself, or being made). */
export const hasWorking = (doc: DocDetail): boolean => !!doc.working && doc.working.state !== 'none'

/** A working version that differs from the original (stored, or being made): then the original is offered beside it.
 *  Not for a password-protected PDF: its working version holds the unlocked pages, the original is what is downloaded. */
export const workingDiffers = (doc: DocDetail): boolean =>
  (doc.working?.state === 'ready' || doc.working?.state === 'pending') && !doc.working.protected

/** What the download buttons give: the working version, unless there is none or it holds unlocked pages. */
export const downloadsWorking = (doc: DocDetail): boolean => hasWorking(doc) && !doc.working?.protected

/** Whether this document is shown in the browser's PDF viewer here: chosen, on a desktop, and its working version had its
 *  active content left out (not while it is made, not an e-invoice or a signed PDF kept as it is). */
export function useBrowserViewer(doc: DocDetail): boolean {
  const [chosen] = usePdfViewerChoice()
  const desktop = useMedia(DESKTOP)
  return chosen && desktop && !!doc.working?.viewable
}
