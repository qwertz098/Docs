// CSV statement import: the column mapping and its preview as the server sends them.
export type CsvMap = {
  preset?: string | null; encoding: string; delimiter: string; header_row: number; decimal: string; date_format: string
  columns: Record<string, string | string[]>; debit_marks?: string[]; confirmed?: string[]
}
export type CsvPreview = {
  mapping: CsvMap; header: string[]; rows: string[][]; parsed: (Record<string, string | null> | null)[]; complete: boolean; error?: string | null
  issues?: string[]; guess?: { decimal: string; date_format: string }
}

/** The decimal sign and date format the data speak for, unless the person chose them: applied after a preview. */
export function applyGuess(map: CsvMap, guess: CsvPreview['guess'], touched: Set<string>): CsvMap | null {
  if (!guess) return null
  const patch: Partial<CsvMap> = {}
  if (!touched.has('decimal') && guess.decimal !== map.decimal) patch.decimal = guess.decimal
  if (!touched.has('date_format') && guess.date_format !== map.date_format) patch.date_format = guess.date_format
  return Object.keys(patch).length ? { ...map, ...patch } : null
}
