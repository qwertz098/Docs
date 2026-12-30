// Batch editing (document.batch, workflow.apply_existing): the bar under a selection, the dialog that asks for the
// action's values, shows the server's preview ("37 documents: 34 change, 3 skipped – no right"), runs exactly that
// preview, follows a batch that runs in the background, and the toast with "Undo" (document.batch_undo).
import { useEffect, useMemo, useState } from 'react'
import { api, type BatchAction, type BatchOut, type FieldDef, type Named, type Obj, type Tag } from '../api'
import { parseAmount } from '../lib/format'
import { Dialog, confirmDialog } from './Dialog'
import { BATCH_KINDS, actionText, doneToast, follow, label, reasonText, undoBatch, type BatchKind } from '../lib/batch'
import { tagLabel, typeName } from '../lib/docs'
import { useBusy, useMedia } from '../lib/hooks'
import { useMe } from '../lib/session'
import { writableSpaces } from '../lib/space'
import { toastError } from '../lib/toast'
import { t } from '../i18n'

/** What a preview (or a run) says: counts, the reasons for skipped documents, what cannot be undone, the documents. */
export function BatchSummary({ out }: { out: BatchOut }) {
  const [all, setAll] = useState(false)
  const rank: Record<string, number> = { skip: 0, changed_since: 0, no_right: 0, not_found: 0, change: 1, undone: 1, same: 2 }
  const sorted = [...out.items].sort((a, b) => (rank[a.outcome] ?? 0) - (rank[b.outcome] ?? 0))  // skipped first: the ones to look at
  const items = all ? sorted : sorted.slice(0, 8)
  const icon = (o: string) => (o === 'change' || o === 'undone' ? '✓' : o === 'same' ? '=' : '–')
  return (
    <div className="col batch-summary" style={{ gap: 8 }}>
      <p style={{ margin: 0 }} aria-live="polite"><b>{t('btSummary', out.total, out.change, out.same, out.skip)}</b></p>
      {out.skip > 0 && (
        <ul className="plain-list small" aria-label={t('btSkippedHead')}>
          {Object.entries(out.reasons).map(([r, n]) => <li key={r}><span className="warn-text">{n}</span> × {reasonText(r)}</li>)}
        </ul>
      )}
      {out.not_undoable.length > 0 && <p className="small muted" style={{ margin: 0 }}>⚠ {t('btNotUndoable')}</p>}
      {out.items.length > 0 && (
        <details className="small" open={out.total <= 8}>
          <summary>{t('details')}</summary>
          <ul className="plain-list batch-items">
            {items.map(d => (
              <li key={d.id} className={`row batch-item ${d.outcome}`} style={{ flexWrap: 'nowrap', gap: 6 }}>
                <span aria-hidden="true" className="mono">{icon(d.outcome)}</span>
                <span className="grow ellipsis">{d.title ?? t('btHidden')}</span>
                <span className="muted ellipsis" style={{ maxWidth: '45%' }}>{d.reason ? reasonText(d.reason) : t(`btOut_${d.outcome === 'undone' ? 'change' : d.outcome}` as 'btOut_change')}</span>
              </li>
            ))}
          </ul>
          {!all && out.items.length > 8 && <button type="button" className="btn sm ghost" onClick={() => setAll(true)}>{t('moreItems', out.items.length - 8)}</button>}
          {out.truncated && all && <p className="muted">{t('btMore', out.total - out.items.length)}</p>}
        </details>
      )}
    </div>
  )
}

type Target = { ids: string[] } | { filter: Record<string, unknown> }

/** Values of an action (tags to add or remove, a type, a space …); `null` while incomplete. */
function useParams(kind: BatchKind) {
  const [add, setAdd] = useState('')
  const [remove, setRemove] = useState('')
  const [value, setValue] = useState('')
  const [cur, setCur] = useState('')
  const [lists, setLists] = useState<{ tags: Tag[]; types: Named[]; corrs: Named[]; objects: Obj[]; fields: FieldDef[] }>({ tags: [], types: [], corrs: [], objects: [], fields: [] })
  const me = useMe()
  const spaces = writableSpaces(me?.spaces)
  useEffect(() => {
    let on = true
    const load = async () => {
      const [tags, types, corrs, objects, fields] = await Promise.all([
        kind === 'tag' ? api.tags().then(r => r.items) : [],
        kind === 'doc_type' ? api.docTypes().then(r => r.items) : [],
        kind === 'correspondent' ? api.correspondents().then(r => r.items) : [],
        kind === 'object' ? api.objects().then(r => r.items.filter(o => o.writable)) : [],
        kind === 'field' ? api.fields().then(r => r.items) : [],
      ])
      // fields by name: a field of that name in each document's space (spaces without it are skipped)
      const byName = new Map<string, FieldDef>()
      for (const f of fields as FieldDef[]) if (!byName.has(f.name.toLowerCase())) byName.set(f.name.toLowerCase(), f)
      if (on) setLists({ tags: tags as Tag[], types: types as Named[], corrs: corrs as Named[], objects: objects as Obj[], fields: [...byName.values()] })
    }
    load().catch(toastError)
    return () => { on = false }
  }, [kind])
  const split = (s: string) => s.split(',').map(x => x.trim()).filter(Boolean)
  const fld = lists.fields.find(f => f.name === add)
  const fieldValue = (): unknown => {
    if (!fld || remove === 'clear') return null
    if (fld.type === 'boolean') return value === '' ? undefined : value === 'true'
    if (!value.trim()) return undefined
    if (fld.type === 'number' || fld.type === 'money') {
      const n = parseAmount(value)
      if (n === null || Number.isNaN(n)) return undefined
      return fld.type === 'money' ? { amount: n, currency: (cur || fld.currency || '').toUpperCase() } : n
    }
    return value.trim()
  }
  const fv = kind === 'field' ? fieldValue() : undefined
  const action: BatchAction | null = kind === 'tag' ? (split(add).length || split(remove).length ? { type: 'tag', add: split(add), remove: split(remove) } : null)
    : kind === 'doc_type' || kind === 'correspondent' ? { type: kind, value }
    : kind === 'object' ? (value ? { type: 'object', object_id: value } : null)
    : kind === 'move' ? (value ? { type: 'move', space_id: value } : null)
    : kind === 'retention' ? (value ? { type: 'retention', destroy_after: value } : null)
    : kind === 'field' ? (fld && fv !== undefined ? { type: 'field', field: fld.name, field_value: fv } : null)
    : { type: kind }
  const names = { spaces: Object.fromEntries((me?.spaces ?? []).map(s => [s.id, s.name])), objects: Object.fromEntries(lists.objects.map(o => [o.id, o.name])) }
  const form = (
    <div className="col" style={{ gap: 10 }}>
      {kind === 'tag' && <>
        <datalist id="batch-tags">{lists.tags.map(x => <option key={x.id} value={x.name}>{tagLabel(x)}</option>)}</datalist>
        <label className="f">{t('btAddTags')}<input className="field" list="batch-tags" value={add} onChange={e => setAdd(e.target.value)} autoFocus /></label>
        <label className="f">{t('btRemoveTags')}<input className="field" list="batch-tags" value={remove} onChange={e => setRemove(e.target.value)} /></label>
        <span className="small muted">{t('btTagsHint')}</span>
      </>}
      {kind === 'doc_type' && <label className="f">{t('type')}
        <select className="field" value={value} onChange={e => setValue(e.target.value)} autoFocus>
          <option value="">{t('btNone')}</option>
          {lists.types.map(x => <option key={x.id} value={x.code ?? ''}>{typeName(x.code, x.name)}</option>)}
        </select></label>}
      {kind === 'correspondent' && <>
        <datalist id="batch-corrs">{lists.corrs.map(x => <option key={x.id} value={x.name} />)}</datalist>
        <label className="f">{t('correspondent')}<input className="field" list="batch-corrs" value={value} onChange={e => setValue(e.target.value)} placeholder={t('btNone')} autoFocus /></label>
      </>}
      {kind === 'object' && <label className="f">{t('btObject')}
        <select className="field" value={value} onChange={e => setValue(e.target.value)} autoFocus>
          <option value="" disabled>…</option>
          {lists.objects.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}
        </select><span className="small muted">{t('btObjectHint')}</span></label>}
      {kind === 'move' && <label className="f">{t('btSpace')}
        <select className="field" value={value} onChange={e => setValue(e.target.value)} autoFocus>
          <option value="" disabled>…</option>
          {spaces.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
        </select></label>}
      {kind === 'field' && <>
        <label className="f">{t('btField')}
          <select className="field" value={add} onChange={e => { setAdd(e.target.value); setValue(''); setCur('') }} autoFocus>
            <option value="" disabled>…</option>
            {lists.fields.map(f => <option key={f.id} value={f.name}>{f.name}</option>)}
          </select></label>
        {fld && <label className="row small" style={{ gap: 6 }}><input type="checkbox" checked={remove === 'clear'} onChange={e => setRemove(e.target.checked ? 'clear' : '')} />{t('btFieldClear')}</label>}
        {fld && remove !== 'clear' && <label className="f">{t('value')}
          {fld.type === 'select' ? <select className="field" value={value} onChange={e => setValue(e.target.value)}><option value="" disabled>…</option>{fld.options.map(o => <option key={o} value={o}>{o}</option>)}</select>
            : fld.type === 'boolean' ? <select className="field" value={value} onChange={e => setValue(e.target.value)}><option value="" disabled>…</option><option value="true">{t('cfYes')}</option><option value="false">{t('cfNo')}</option></select>
              : fld.type === 'date' ? <input className="field" type="date" value={value} onChange={e => setValue(e.target.value)} />
                : <span className="row" style={{ gap: 6, flexWrap: 'nowrap' }}>
                  <input className="field grow" inputMode={fld.type === 'number' || fld.type === 'money' ? 'decimal' : undefined} value={value} onChange={e => setValue(e.target.value)} />
                  {fld.type === 'money' && <input className="field mono cf-cur" maxLength={3} value={cur || fld.currency || ''} aria-label={t('cfCurrency')} onChange={e => setCur(e.target.value.toUpperCase())} />}
                </span>}
        </label>}
        <span className="small muted">{t('btFieldHint')}</span>
      </>}
      {kind === 'retention' && <label className="f">{t('btDestroyAfter')}
        <input className="field" type="date" value={value} onChange={e => setValue(e.target.value)} autoFocus />
        <span className="small muted">{t('btRetentionHint')}</span></label>}
    </div>
  )
  return { action, form, names }
}

/** The steps of a batch: values → preview → run (with progress) → toast with Undo. */
export function BatchDialog({ kind, count, target, onClose, onDone }: { kind: BatchKind; count: number; target: Target; onClose: () => void; onDone: () => void }) {
  const { action, form, names } = useParams(kind)
  const direct = kind === 'reread' || kind === 'delete' || kind === 'suggest_fields'
  const preview = (a: BatchAction) => api.batch({ ...target, actions: [a], dry_run: true })
  const run = (out: BatchOut) => api.batch({ preview_id: out.id })
  return <BatchSteps title={`${label(kind)} · ${t('btSelected', count)}`} danger={kind === 'delete'} params={direct ? null : form} action={action}
    preview={preview} run={run} names={names} onClose={onClose} onDone={onDone} />
}

/** A workflow applied to the documents already there (Settings › Workflows). */
export function WorkflowApplyDialog({ id, name, onClose }: { id: string; name: string; onClose: () => void }) {
  return <BatchSteps title={t('btWorkflowTitle', name)} params={null} action={{ type: 'workflow', workflow_id: id }} hint={t('btWorkflowHint')}
    preview={() => api.applyWorkflow(id, { dry_run: true })} run={out => api.applyWorkflow(id, { preview_id: out.id })} onClose={onClose} onDone={() => undefined} />
}

function BatchSteps({ title, params, action, preview, run, names, hint, danger, onClose, onDone }: {
  title: string; params: React.ReactNode | null; action: BatchAction | null; preview: (a: BatchAction) => Promise<BatchOut>; run: (out: BatchOut) => Promise<BatchOut>
  names?: Parameters<typeof actionText>[1]; hint?: string; danger?: boolean; onClose: () => void; onDone: () => void
}) {
  const [out, setOut] = useState<BatchOut | null>(null)
  const [progress, setProgress] = useState<BatchOut | null>(null)
  const [busy, go] = useBusy()
  const show = () => action && go(async () => setOut(await preview(action)))
  useEffect(() => { if (!params) void show() }, []) // eslint-disable-line react-hooks/exhaustive-deps
  const what = useMemo(() => (action ? actionText(action, names) : ''), [action, names])
  const apply = () => out && go(async () => {
    let r = await run(out)
    if (r.status === 'running') { setProgress(r); r = await follow(r, setProgress) }
    onClose()
    onDone()
    doneToast(r)
  })
  return (
    <Dialog label={title} onClose={() => { if (!progress) onClose() }} closable={!progress}>
      <div className="col" style={{ gap: 12 }}>
        <h2 style={{ margin: 0 }}>{title}</h2>
        {hint && <p className="small muted" style={{ margin: 0 }}>{hint}</p>}
        {!out && params}
        {out && !progress && <>{action?.type !== 'workflow' && <p className="small" style={{ margin: 0 }}>{what}</p>}<BatchSummary out={out} /></>}
        {progress && (
          <div className="col" style={{ gap: 6 }} role="status">
            <span>{t('btRunning', progress.done, progress.total)}</span>
            <progress max={progress.total || 1} value={progress.done} style={{ width: '100%' }} />
          </div>
        )}
        {!out && busy && <p className="muted" role="status">{t('processing')}</p>}
        <div className="row dlg-actions">
          {!progress && <button type="button" className="btn" onClick={out && params ? () => setOut(null) : onClose}>{out && params ? t('back') : t('cancel')}</button>}
          {!out && params && <button type="button" className="btn primary" disabled={!action || busy} onClick={show}>{t('btShow')}</button>}
          {out && !progress && (out.change > 0
            ? <button type="button" className={`btn primary ${danger ? 'danger-fill' : ''}`} disabled={busy} onClick={apply}>{t('btRun', out.change)}</button>
            : <span className="muted">{t('btNothing')}</span>)}
        </div>
      </div>
    </Dialog>
  )
}

/** The most documents one "send by mail" takes (document.send_mail). */
export const MAIL_MAX = 50
/** The most documents one question takes (document.ask). */
export const ASK_MAX = 20
/** The most documents one OpenTodo batch takes (todo.create_many). */
export const TODO_MAX = 50

/** The bar under a selection: how many, "select all N matches", and the actions. */
export function BatchBar({ count, offerAll, total, allSelected, onShown, onAll, onClear, onAction, onMerge, onMail, onWithMail, onTodo, onAsk }: {
  count: number; offerAll: boolean; total: number; allSelected: boolean; onShown: () => void; onAll: () => void; onClear: () => void; onAction: (k: BatchKind) => void
  /** Merge the ticked documents into a new one (only for a few ticked ones, not "all matches"). */
  onMerge?: () => void
  /** "Send by mail" for the selection (null: too many for one mail, at most MAIL_MAX). */
  onMail?: (() => void) | null
  /** Tick the mails and attachments that came with the ticked documents (only for a few ticked ones). */
  onWithMail?: () => void
  /** Tasks in OpenTodo for the selection (only with a connection; null: too many, at most TODO_MAX). */
  onTodo?: (() => void) | null
  /** Questions about the ticked documents (only with a model for questions; null: too many, at most ASK_MAX). */
  onAsk?: (() => void) | null
}) {
  const suggestReady = !!useMe()?.suggest_ready  // the AI proposes custom field values only with a model
  const phone = useMedia('(max-width: 760px)')
  const choose = <>
    {offerAll && <button type="button" className="btn sm ghost" onClick={onAll}>{t('btSelectAll', total)}</button>}
    {!offerAll && !allSelected && count < total && <button type="button" className="btn sm ghost" onClick={onShown}>{t('btSelectShown')}</button>}
  </>
  const withMail = <>
    {onWithMail && <button type="button" className="btn sm ghost" onClick={onWithMail} title={t('btWithMailHint')}>✉ {t('btWithMail')}</button>}
  </>
  return (
    <div className="batch-bar" role="toolbar" aria-label={t('btBar')}>
      <div className="row batch-head" style={{ gap: 8 }}>
        <b aria-live="polite">{allSelected ? t('btAllSelected', total) : t('btSelected', count)}</b>
        {choose}
        {!phone && withMail}
        <div className="grow" />
        <button type="button" className="btn icon sm ghost" onClick={onClear} aria-label={t('btClear')} title={`${t('btClear')} (Esc)`}>✕</button>
      </div>
      <div className="row batch-actions">
        {BATCH_KINDS.filter(k => k !== 'suggest_fields' || suggestReady).map(k => <button key={k} type="button" className={`btn sm ${k === 'delete' ? 'danger' : ''}`} onClick={() => onAction(k)}>{label(k)}</button>)}
        {onMerge && <button type="button" className="btn sm" onClick={onMerge} title={t('mgHint')}>⧉ {t('mgMerge')}</button>}
        {onMail !== undefined && <button type="button" className="btn sm" disabled={!onMail} title={onMail ? t('smHint') : t('smTooMany', MAIL_MAX)} onClick={() => onMail?.()}>✉ {t('smButton')}</button>}
        {onAsk !== undefined && <button type="button" className="btn sm" disabled={!onAsk} title={onAsk ? t('askSelectionHint') : t('askTooMany', ASK_MAX)} onClick={() => onAsk?.()} data-testid="ask-selection">✦ {t('askSelection')}</button>}
        {onTodo !== undefined && <button type="button" className="btn sm" disabled={!onTodo} title={onTodo ? t('otBatchHint') : t('otTooMany', TODO_MAX)} onClick={() => onTodo?.()}>☐ {t('otBatch')}</button>}
        {phone && withMail}  {/* the row above has no room for it */}
      </div>
    </div>
  )
}

/** "Undo batch" in a document's history: asks with the preview of the undo (what goes back, what was changed since). */
export function BatchUndoButton({ id }: { id: string }) {
  const [busy, go] = useBusy()
  const ask = () => go(async () => {
    const pre = await api.batchUndo(id, true)
    const text = [t('btUndoWould', pre.change), pre.skip ? Object.entries(pre.reasons).map(([r, n]) => `${n} × ${reasonText(r)}`).join(', ') : '',
      pre.not_undoable.length ? t('btNotUndoable') : ''].filter(Boolean).join(' · ')
    if (!(await confirmDialog(t('btUndoBatch'), { text, ok: t('undo') }))) return
    await undoBatch(id)
  })
  return <button type="button" className="btn sm ghost" disabled={busy} onClick={ask}>{t('btUndoBatch')}</button>
}
