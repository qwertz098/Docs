// Batch editing helpers shared by the bar, the dialogs, Tasks and a document's history (components/Batch.tsx).
import { api, type BatchAction, type BatchOut } from '../api'
import { changed } from './events'
import { fmtDate, typeName } from './docs'
import { toast, toastError } from './toast'
import { t, tMaybe } from '../i18n'

export type BatchKind = 'tag' | 'doc_type' | 'correspondent' | 'object' | 'field' | 'suggest_fields' | 'move' | 'retention' | 'reread' | 'delete'
export const BATCH_KINDS: BatchKind[] = ['tag', 'doc_type', 'correspondent', 'object', 'field', 'suggest_fields', 'move', 'retention', 'reread', 'delete']
export const label = (k: BatchKind) => ({ tag: t('tags'), doc_type: t('type'), correspondent: t('correspondent'), object: t('btObject'), field: t('btField'),
  suggest_fields: `✦ ${t('cfAiSuggest')}`, move: t('btMove'), retention: t('btRetention'), reread: t('reread'), delete: t('btDelete') })[k]

const sleep = (ms: number) => new Promise(r => setTimeout(r, ms))
/** Follow a batch that runs (or is undone) in the background until it is finished. */
export async function follow(out: BatchOut, onTick?: (o: BatchOut) => void): Promise<BatchOut> {
  while (out.status === 'running' || out.status === 'undoing') {
    await sleep(700)
    out = await api.batchStatus(out.id)
    onTick?.(out)
  }
  return out
}

export const reasonText = (r: string) => tMaybe(`btReason_${r}`) ?? r

/** One action as a short phrase (Tasks, the preview's title). */
export function actionText(a: BatchAction, names: { spaces?: Record<string, string>; objects?: Record<string, string> } = {}): string {
  switch (a.type) {
    case 'tag': return t('btDo_tag', [...(a.add ?? []).map(x => `+${x}`), ...(a.remove ?? []).map(x => `−${x}`)].join(' '))
    case 'doc_type': return t('btDo_doc_type', a.value ? typeName(a.value) : t('btNone'))
    case 'correspondent': return t('btDo_correspondent', a.value || t('btNone'))
    case 'object': return t('btDo_object', names.objects?.[a.object_id ?? ''] ?? a.object_id ?? '')
    case 'move': return t('btDo_move', names.spaces?.[a.space_id ?? ''] ?? a.space_id ?? '')
    case 'retention': return t('btDo_retention', fmtDate(a.destroy_after))
    case 'field': return a.field_value == null ? t('btDo_field_clear', a.field ?? '')
      : t('btDo_field', a.field ?? '', typeof a.field_value === 'object' ? Object.values(a.field_value as object).join(' ') : String(a.field_value))
    case 'reread': return t('reread')
    case 'suggest_fields': return t('cfAiSuggest')
    case 'delete': return t('toTrash')
    default: return a.type
  }
}

/** Undo a batch (asked from a toast or the history); follows it when it runs in the background. */
export async function undoBatch(id: string) {
  try {
    const first = await api.batchUndo(id)
    if (first.status === 'undoing') toast(t('btUndoing'))
    const out = await follow(first)
    const u = out.undo ?? { undone: out.change, left: out.skip }
    toast([t('btUndone', u.undone), u.left ? t('btUndoLeft', u.left) : ''].filter(Boolean).join(' · '))
    changed('docs', 'counts', 'tags')
  } catch (e) { toastError(e) }
}

/** The message after a run, with "Undo" when something changed. */
export function doneToast(out: Pick<BatchOut, 'id' | 'status' | 'change' | 'skip'>) {
  const text = [t('btDoneToast', out.change), out.skip ? t('btDoneSkipped', out.skip) : ''].filter(Boolean).join(' · ')
  toast(text, out.change && (out.status === 'done' || out.status === 'failed') ? () => { void undoBatch(out.id) } : undefined)
  changed('docs', 'counts', 'tags')
}

