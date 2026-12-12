// Names of object kinds and cost categories: the built-in ones in the app's language (by code or key), the ones an
// administrator added as they were written.
import type { ObjCategory, ObjKind } from '../api'
import { tMaybe } from '../i18n'

export const kindName = (code?: string | null, name?: string | null) => (code ? tMaybe(`obKind_${code}`) ?? name ?? code : name ?? '')

export function catName(kind: ObjKind | undefined, key?: string | null, fallback?: string): string {
  if (!key) return ''
  const c: ObjCategory | undefined = kind?.categories.find(x => x.key === key)
  return (c?.builtin || !c ? tMaybe(`obCat_${key}`) : undefined) ?? c?.name ?? fallback ?? key
}

/** Colours of the categories in the chart (stable per position). */
export const CAT_COLORS = ['#1F6FD1', '#E08A00', '#2E7D32', '#C62828', '#6A1B9A', '#00838F', '#8D6E63', '#5D6878', '#AD1457', '#9E9D24', '#3949AB', '#00796B']
