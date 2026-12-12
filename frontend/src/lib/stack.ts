// Pure pieces of the Stack page (tested in stack.test.ts): the order of the documents, the size of the preview picture
// the server renders, and how many tag chips fit on the phone card.

/** The order on the stack: what is left, the ones put back for later at the end, an undone one back on top. */
export function stackOrder(ids: string[], gone: string[], skipped: string[], front: string | null): string[] {
  const left = ids.filter(i => !gone.includes(i))
  const rest = [...left.filter(i => !skipped.includes(i)), ...skipped.filter(i => left.includes(i))]
  return front && rest.includes(front) ? [front, ...rest.filter(i => i !== front)] : rest
}

/** Widths the server renders a page at; a few fixed steps, so the browser cache and the prefetch hit the same picture. */
export const PREVIEW_STEPS = [480, 720, 960, 1200, 1600]

/**
 * The picture width for a page shown in a box of `w` × `h` CSS pixels on a screen with `dpr` device pixels per CSS
 * pixel: a page is about 1:1.41 (A4), so a tall box shows it at its width, a wide box at the height's page width.
 */
export function previewWidth(w: number, h: number, dpr = 1): number {
  const shown = Math.max(1, Math.min(w, h > 0 ? h / 1.41 : w)) * Math.min(Math.max(dpr, 1), 3)
  return PREVIEW_STEPS.find(s => s >= shown) ?? PREVIEW_STEPS[PREVIEW_STEPS.length - 1]
}

/** How many of `n` tags the one-line tag row of the phone card shows, and how many hide behind "+N". */
export function tagsShown(n: number, room: number): { shown: number; more: number } {
  const max = Math.max(0, room)
  if (n <= max) return { shown: n, more: 0 }
  const shown = Math.max(0, max - 1)  // the "+N" chip takes the place of one tag
  return { shown, more: n - shown }
}
