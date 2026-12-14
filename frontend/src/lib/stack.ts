// Pure pieces of the Stack page (tested in stack.test.ts): the order of the documents, the size of the preview picture
// the server renders, and how many chips (tags, suggestions, values) fit on the compact card.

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

/**
 * How many chips of the given widths (in order) fit in `rows` rows of `room` px with `gap` px between chips, followed
 * by the chips that always stay at the end (`tail`, e.g. "+ Tag") and – when not all fit – the "+N" chip (`more` px).
 * The card measures the real widths (ResizeObserver), so a wide compact card shows many chips and a phone what fits.
 * A chip wider than a row counts as one row (it shrinks with an ellipsis).
 */
export function chipsFit(widths: number[], room: number, rows: number, gap: number, tail: number[] = [], more = 0): number {
  if (room <= 0 || rows < 1) return 0
  const fits = (k: number) => {
    let row = 1, x = 0
    for (const w0 of [...widths.slice(0, k), ...(k < widths.length ? [more] : []), ...tail]) {
      const w = Math.min(w0, room)
      if (x > 0 && x + gap + w > room + 0.5) { row++; x = w } else x = x > 0 ? x + gap + w : w
      if (row > rows) return false
    }
    return true
  }
  for (let k = widths.length; k > 0; k--) if (fits(k)) return k
  return 0
}
