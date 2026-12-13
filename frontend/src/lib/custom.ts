// Custom field values as text (a document tile, the stack's summary).
import type { CustomValue, Money } from '../api'
import { fmtDate } from './docs'
import { fmtAmount } from './format'
import { getLang, t } from '../i18n'

/** A value to read (the stack's summary, a document tile). */
export function customText(c: CustomValue): string {
  const v = c.value
  if (v == null || v === '') return ''
  if (c.type === 'money' && typeof v === 'object') return fmtAmount((v as Money).amount, (v as Money).currency)
  if (c.type === 'date') return fmtDate(String(v))
  if (c.type === 'boolean') return v ? t('cfYes') : t('cfNo')
  if (c.type === 'number') return typeof v === 'number' ? v.toLocaleString(getLang(), { maximumFractionDigits: 6 }) : String(v)
  if (c.type === 'document') return c.link_title ?? t('cfLinked')
  return String(v)
}
