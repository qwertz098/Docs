// Settings › Workflows: the toolbox. When (trigger) and (conditions) then (actions); buttons are workflows too.
// Shared workflows (no space) are changed by administrators only when more than one person uses Docs; new workflows
// that are not saved yet stay while another one is saved.
import { useEffect, useState } from 'react'
import { api, type Action, type Cond, type Target, type Targets, type Workflow } from '../api'
import { WorkflowApplyDialog } from '../components/Batch'
import { Load } from '../components/Load'
import { RecipientsField } from '../components/Recipients'
import { useTargets } from '../lib/recipients'
import { wfName } from '../lib/docs'
import { useBusy, useLoad } from '../lib/hooks'
import { canEditShared, useMe } from '../lib/session'
import { afterUndo, useHidden } from '../lib/toast'
import { getLang, t, type Key } from '../i18n'
import { differs, useUnsaved } from '../lib/unsaved'

const TRIGGERS = ['added', 'filed', 'tagged', 'changed', 'date', 'schedule', 'button']
// What the trigger "changed" can watch (own fields by name: fields.<name>; the server knows a few more, e.g. asn)
const WATCH: [string, Key][] = [['tag', 'tags'], ['doc_type', 'type'], ['correspondent', 'correspondent'], ['amount', 'amount'], ['due_date', 'due'],
  ['doc_date', 'date'], ['title', 'title'], ['status', 'f_status'], ['note', 'note']]
const OPS = ['is', 'is_not', 'has', 'has_not', 'contains', 'gt', 'lt', 'set', 'unset']
const FIELDS: [string, Key][] = [['doc_type', 'type'], ['tag', 'tags'], ['correspondent', 'correspondent'], ['amount', 'amount'], ['due_date', 'due'],
  ['status', 'f_status'], ['source', 'f_source'], ['mailbox', 'f_mailbox'], ['text', 'f_text']]
const ACTIONS = ['add_tags', 'remove_tags', 'set_field', 'notify', 'log', 'todo']
const CHANNELS = ['mail', 'push', 'telegram', 'whatsapp', 'ntfy', 'webhook']
const SET_FIELDS = ['due_date', 'doc_date', 'amount', 'title', 'note', 'fields.paid_on']
/** Names of the mailboxes, offered for the condition "mailbox" (owner 2026-12-16: „gesendet vs. posteingang“);
 * empty for who may not list them – the name can still be typed. */
let mailboxNames: Promise<string[]> | null = null
function useMailboxNames(): string[] {
  const [names, setNames] = useState<string[]>([])
  useEffect(() => {
    mailboxNames ??= api.mailboxes().then(r => r.items.map(b => b.name)).catch(() => [])
    void mailboxNames.then(setNames)
  }, [])
  return names
}
/** Names of the custom fields (fields.py): workflows read and set them as `custom.<name>`. */
let customNames: Promise<string[]> | null = null
function useCustomNames(): string[] {
  const [names, setNames] = useState<string[]>([])
  useEffect(() => {
    customNames ??= api.fields().then(r => [...new Set(r.items.map(f => f.name))]).catch(() => [])
    let on = true
    customNames.then(n => { if (on) setNames(n) }).catch(() => undefined)
    return () => { on = false }
  }, [])
  return names
}
const weekday = (n: number) => new Date(2026, 0, 4 + n).toLocaleDateString(getLang(), { weekday: 'long' })  // 2026-01-05 is a Monday

const sel = (value: string, opts: [string, string][], onChange: (v: string) => void, label: string, width = 170) => (
  <select className="field" style={{ width }} value={value} onChange={e => onChange(e.target.value)} aria-label={label}>
    {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
  </select>
)
const num = (value: unknown, onChange: (v: number) => void, label: string, min = 0, max = 99) => (
  <input className="field" type="number" min={min} max={max} style={{ width: 72 }} value={Number(value ?? 0)} onChange={e => onChange(Number(e.target.value))} aria-label={label} />
)

function TriggerEditor({ tr, set }: { tr: Record<string, unknown>; set: (x: Record<string, unknown>) => void }) {
  const type = String(tr.type ?? 'filed')
  return (
    <div className="row">
      <b style={{ width: 60 }}>{t('when')}</b>
      {sel(type, TRIGGERS.map(x => [x, t(`tr_${x}` as Key)]), v => set({ type: v, ...(v === 'date' ? { field: 'due_date', days: 3, hour: 8 } : v === 'schedule' ? { every: 'weekly', weekday: 1, hour: 8 } : v === 'changed' ? { fields: ['tag'] } : {}) }), t('when'), 220)}
      {type === 'tagged' && <input className="field" style={{ width: 160 }} value={String(tr.tag ?? '')} placeholder={t('tags')} onChange={e => set({ ...tr, tag: e.target.value })} aria-label={t('tags')} />}
      {type === 'changed' && <ChangedFields tr={tr} set={set} />}
      {type === 'date' && <>
        {sel(String(tr.field ?? 'due_date'), [['due_date', t('due')], ['doc_date', t('date')]], v => set({ ...tr, field: v }), t('field'), 130)}
        {num(tr.days, v => set({ ...tr, days: v }), t('daysBefore'))}<span className="small">{t('daysBefore')}, {t('atHour')}</span>
        {num(tr.hour ?? 8, v => set({ ...tr, hour: v }), t('hourSuffix'), 0, 23)}<span className="small">{t('hourSuffix')}</span>
      </>}
      {type === 'schedule' && <>
        {sel(String(tr.every ?? 'daily'), ['daily', 'weekly', 'monthly'].map(x => [x, t(`every_${x}` as Key)]), v => set({ ...tr, every: v }), t('tr_schedule'), 140)}
        {tr.every === 'weekly' && sel(String(tr.weekday ?? 1), [1, 2, 3, 4, 5, 6, 7].map(n => [String(n), weekday(n)]), v => set({ ...tr, weekday: Number(v) }), t('weekdayLabel'), 140)}
        {tr.every === 'monthly' && <><span className="small">{t('onDay')}</span>{num(tr.day ?? 1, v => set({ ...tr, day: v }), t('onDay'), 1, 28)}</>}
        <span className="small">{t('atHour')}</span>{num(tr.hour ?? 8, v => set({ ...tr, hour: v }), t('hourSuffix'), 0, 23)}<span className="small">{t('hourSuffix')}</span>
      </>}
    </div>
  )
}

// Trigger "changed": the values whose real change starts the workflow (not every save; its own changes never start it again).
function ChangedFields({ tr, set }: { tr: Record<string, unknown>; set: (x: Record<string, unknown>) => void }) {
  const fields = Array.isArray(tr.fields) ? (tr.fields as string[]) : []
  const own = fields.filter(f => f.startsWith('fields.')).map(f => f.slice(7))
  const [text, setText] = useState(own.join(', '))  // own field names: taken over when leaving the field
  const toggle = (f: string, on: boolean) => set({ ...tr, fields: on ? [...fields, f] : fields.filter(x => x !== f) })
  const custom = useCustomNames()  // typed custom fields: watched as custom.<name>
  return (
    <span className="row small" style={{ gap: 4 }} role="group" aria-label={t('wfWatch')}>
      <span>{t('wfWatch')}</span>
      {WATCH.map(([f, label]) => (
        <label key={f} className="chip" style={{ cursor: 'pointer' }}>
          <input type="checkbox" checked={fields.includes(f)} onChange={e => toggle(f, e.target.checked)} />{t(label)}
        </label>
      ))}
      {custom.map(n => (
        <label key={`custom.${n}`} className="chip" style={{ cursor: 'pointer' }}>
          <input type="checkbox" checked={fields.includes(`custom.${n}`)} onChange={e => toggle(`custom.${n}`, e.target.checked)} />✎ {n}
        </label>
      ))}
      <input className="field" style={{ width: 170 }} value={text} placeholder={t('wfWatchOwn')} aria-label={t('wfWatchOwn')} onChange={e => setText(e.target.value)}
        onBlur={() => set({ ...tr, fields: [...fields.filter(f => !f.startsWith('fields.')), ...text.split(',').map(x => x.trim()).filter(Boolean).map(x => `fields.${x}`)] })} />
    </span>
  )
}

// Who a notify step reaches: its "to"; without one the person who made the workflow, and for workflows nobody made
// (the templates) the people who may write in the document's space.
function ActionEditor({ a, set, remove, targets, made }: { a: Action; set: (x: Action) => void; remove: () => void; targets?: Targets; made: boolean }) {
  const list = (k: string) => (Array.isArray(a[k]) ? (a[k] as string[]) : [])
  return (
    <div className="row" style={{ paddingLeft: 68 }}>
      {sel(a.type, ACTIONS.map(x => [x, t(`act_${x}` as Key)]), v => set({ type: v, ...(v === 'notify' && targets ? { to: [{ type: 'person', id: targets.me }] } : {}) }), t('then'), 190)}
      {(a.type === 'add_tags' || a.type === 'remove_tags') && <input className="field grow" style={{ minWidth: 160 }} value={list('tags').join(', ')} placeholder={t('wfTagsExample')}
        onChange={e => set({ ...a, tags: e.target.value.split(',').map(x => x.trim()).filter(Boolean) })} aria-label={t('tags')} />}
      {a.type === 'set_field' && <>
        <input className="field" list="wf-fields" style={{ width: 150 }} value={String(a.field ?? '')} onChange={e => set({ ...a, field: e.target.value })} aria-label={t('field')} placeholder={t('field')} />
        <input className="field grow" style={{ minWidth: 140 }} value={String(a.value ?? '')} placeholder={t('valueHint')} onChange={e => set({ ...a, value: e.target.value })} aria-label={t('value')} />
      </>}
      {a.type === 'notify' && <>
        <input className="field grow" style={{ minWidth: 160 }} value={String(a.message ?? '')} placeholder={t('message')} onChange={e => set({ ...a, message: e.target.value })} aria-label={t('message')} />
        <span className="row small" style={{ gap: 4 }}>
          {CHANNELS.map(c => (
            <label key={c} className="chip" style={{ cursor: 'pointer' }}>
              <input type="checkbox" checked={list('channels').includes(c)} onChange={e => set({ ...a, channels: e.target.checked ? [...list('channels'), c] : list('channels').filter(x => x !== c) })} />{t(`ch_${c}` as Key)}
            </label>
          ))}
          {list('channels').length === 0 && <span className="muted">({t('allChannels')})</span>}
        </span>
        <div style={{ flexBasis: '100%', order: 1 }}>
          <RecipientsField value={(a.to as Target[] | undefined) ?? []} onChange={to => set({ ...a, to })} targets={targets} docSpace
            emptyLabel={made ? t('rmCreator') : t('rmDocSpaceWrite')} />
        </div>
      </>}
      {a.type === 'log' && <input className="field grow" value={String(a.text ?? '')} onChange={e => set({ ...a, text: e.target.value })} aria-label={t('note')} />}
      {a.type === 'todo' && <>
        {sel(String(a.kind ?? 'task'), [['task', t('otKind_task')], ['note', t('otKind_note')]], v => set({ ...a, kind: v }), t('kind'), 110)}
        <input className="field grow" style={{ minWidth: 140 }} value={String(a.title ?? '')} placeholder={t('otWfTitle')} aria-label={t('title')} onChange={e => set({ ...a, title: e.target.value })} />
        <input className="field" type="number" style={{ width: 90 }} value={a.days == null ? '' : String(a.days)} placeholder={t('otWfDays')} aria-label={t('otWfDays')}
          onChange={e => set({ ...a, days: e.target.value === '' ? undefined : Number(e.target.value) })} />
      </>}
      <button type="button" className="btn ghost" aria-label={`${t('remove')}: ${t(`act_${a.type}` as Key)}`} onClick={remove}>×</button>
    </div>
  )
}

function WorkflowCard({ wf, onSaved, edit, onDiscard, targets }: { wf: Workflow; onSaved: (saved: Workflow) => void; edit: boolean; onDiscard?: () => void; targets?: Targets }) {
  const [w, setW] = useState(wf)
  const [busy, run] = useBusy()
  const [applying, setApplying] = useState(false)
  const customs = useCustomNames()
  const boxes = useMailboxNames()
  const condFields: [string, string][] = [...FIELDS.map(([v, k]) => [v, t(k)] as [string, string]), ...customs.map(n => [`custom.${n}`, `✎ ${n}`] as [string, string]),
    ...w.conditions.filter(c => !FIELDS.some(([v]) => v === c.field) && !customs.some(n => `custom.${n}` === c.field)).map(c => [c.field, c.field] as [string, string])]
  const dirty = JSON.stringify(w) !== JSON.stringify(wf) || !wf.id
  useUnsaved(differs(w, wf))
  const setCond = (i: number, c: Cond | null) => setW({ ...w, conditions: c ? w.conditions.map((x, j) => (j === i ? c : x)) : w.conditions.filter((_, j) => j !== i) })
  const setAct = (i: number, a: Action | null) => setW({ ...w, actions: a ? w.actions.map((x, j) => (j === i ? a : x)) : w.actions.filter((_, j) => j !== i) })
  const save = (x: Workflow) => run(async () => onSaved(await api.saveWorkflow(x)), t('saved'))
  return (
    <fieldset className="card col plain-fieldset" disabled={!edit} style={{ gap: 8, opacity: w.enabled ? 1 : 0.7 }}>
      <div className="row">
        <label className="row small"><input type="checkbox" checked={w.enabled} onChange={() => { const x = { ...w, enabled: !w.enabled }; setW(x); if (w.id) save(x) }} />{w.enabled ? t('on') : t('off')}</label>
        <input className="field grow" style={{ fontWeight: 600 }} value={wfName(w.name)} onChange={e => setW({ ...w, name: e.target.value })} aria-label={t('name')} />
        {w.trigger.type === 'button' && <span className="chip">{t('buttonLabel')}</span>}
        {edit && <button className="btn primary" disabled={!dirty || busy} onClick={() => save(w)}>{t('save')}</button>}
        {edit && w.id && <button className="btn ghost danger" aria-label={`${t('remove')}: ${wfName(w.name)}`} onClick={() => afterUndo(t('removedToast', wfName(w.name)), w.id!, async () => { await api.deleteWorkflow(w.id!); onSaved(w) })}>×</button>}
        {!w.id && onDiscard && <button className="btn ghost" onClick={onDiscard}>{t('cancel')}</button>}
      </div>
      <TriggerEditor tr={w.trigger} set={x => setW({ ...w, trigger: x })} />
      {w.conditions.map((c, i) => (
        <div key={i} className="row" style={{ paddingLeft: 68 }}>
          <span className="small muted" style={{ width: 30 }}>{t('andIf')}</span>
          {sel(c.field, condFields, v => setCond(i, { ...c, field: v, op: v !== 'tag' && (c.op === 'has' || c.op === 'has_not') ? (c.op === 'has' ? 'is' : 'is_not') : c.op }), t('field'), 150)}
          {sel(c.op, OPS.map(o => [o, t(`op_${o}` as Key)]), v => setCond(i, { ...c, op: v }), t('operator'), 140)}
          {c.op !== 'set' && c.op !== 'unset' && <input className="field grow" style={{ minWidth: 120 }} value={String(c.value ?? '')} onChange={e => setCond(i, { ...c, value: e.target.value })} aria-label={t('value')}
            list={c.field === 'mailbox' ? 'wf-mailboxes' : undefined}
            placeholder={c.field === 'doc_type' ? 'invoice' : c.field === 'status' ? 'inbox' : c.field === 'mailbox' ? (boxes[0] ?? '') : ''} />}
          <button type="button" className="btn ghost" aria-label={`${t('remove')}: ${t('andIf')} ${i + 1}`} onClick={() => setCond(i, null)}>×</button>
        </div>
      ))}
      {w.conditions.some(c => c.field === 'mailbox') && <datalist id="wf-mailboxes">{boxes.map(n => <option key={n} value={n} />)}</datalist>}
      {w.actions.map((a, i) => <ActionEditor key={i} a={a} set={x => setAct(i, x)} remove={() => setAct(i, null)} targets={targets} made={!w.id || !!w.created_by} />)}
      {edit && <div className="row" style={{ paddingLeft: 68 }}>
        <button type="button" className="btn ghost" onClick={() => setW({ ...w, conditions: [...w.conditions, { field: 'tag', op: 'has', value: '' }] })}>{t('addCondition')}</button>
        <button type="button" className="btn ghost" onClick={() => setW({ ...w, actions: [...w.actions, { type: 'add_tags', tags: [] }] })}>{t('addAction')}</button>
        <div className="grow" />
        {wf.id && <button type="button" className="btn sm" disabled={dirty} title={dirty ? t('btSaveFirst') : undefined} onClick={() => setApplying(true)}>{t('btApplyExisting')}</button>}
      </div>}
      {applying && wf.id && <WorkflowApplyDialog id={wf.id} name={wfName(wf.name)} onClose={() => setApplying(false)} />}
    </fieldset>
  )
}

export function WorkflowsPage() {
  const hidden = useHidden()
  const me = useMe()
  const admin = canEditShared(me)
  const state = useLoad(async () => (await api.workflows()).items, [])
  const targets = useTargets()
  // New workflows that are not saved yet live apart from the loaded list, so saving another one keeps them.
  const [drafts, setDrafts] = useState<{ key: string; wf: Workflow }[]>([])
  const mayEdit = (w: Workflow) => admin || !!w.space_id
  const customs = useCustomNames()
  return (
    <div className="col" style={{ gap: 14 }}>
      <p className="small muted" style={{ margin: 0 }}>{t('workflowsHint')}</p>
      {!admin && <p className="small note" role="note" style={{ margin: 0 }}>{t('sharedAdminOnly')}</p>}
      <datalist id="wf-fields">{[...SET_FIELDS, ...customs.map(n => `custom.${n}`)].map(f => <option key={f} value={f} />)}</datalist>
      <Load state={state}>{items => items.filter(w => !w.id || !hidden.has(w.id)).map(w => <WorkflowCard key={w.id + JSON.stringify(w)} wf={w} edit={mayEdit(w)} onSaved={state.reload} targets={targets.data} />)}</Load>
      {drafts.map(d => <WorkflowCard key={d.key} wf={d.wf} edit targets={targets.data} onSaved={() => { setDrafts(x => x.filter(y => y.key !== d.key)); state.reload() }} onDiscard={() => setDrafts(x => x.filter(y => y.key !== d.key))} />)}
      {admin && <div className="row">
        <button className="btn" onClick={() => setDrafts([...drafts, { key: crypto.randomUUID(), wf: { name: t('newWorkflow'), enabled: true, position: (state.data?.length ?? 0) + drafts.length, trigger: { type: 'filed' }, conditions: [], actions: [] } }])}>+ {t('newWorkflow')}</button>
      </div>}
    </div>
  )
}
