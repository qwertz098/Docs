// OpenTodo on a document (backend todos.py): the box of linked tasks and notes with "create task", "create note" and
// "link…", the create dialog (prefilled from the document by the server), the search to link an existing one, the
// action on a stack card, and the dialog for many documents. Everything here shows only with a connection.
import { useState } from 'react'
import { Dialog } from './Dialog'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, toast, useHidden } from '../lib/toast'
import { todoApi, useTodoConnection, type TodoConnection, type TodoItem, type TodoKind, type TodoLink } from '../lib/opentodo'
import { fmtDate, t, type Key } from '../i18n'

const ICON: Record<TodoKind, string> = { task: '☐', note: '🗒' }

/** The document's tasks and notes in OpenTodo (hidden without a connection). */
export function DocTodos({ id, readOnly }: { id: string; readOnly?: boolean }) {
  const conn = useTodoConnection()
  if (!conn) return null
  return <DocTodosBox id={id} conn={conn} readOnly={readOnly} />
}

function DocTodosBox({ id, conn, readOnly }: { id: string; conn: TodoConnection; readOnly?: boolean }) {
  const list = useLoad(() => todoApi.list(id, true), [id])
  const hidden = useHidden()
  const [create, setCreate] = useState<TodoKind | null>(null)
  const [linking, setLinking] = useState(false)
  const items = (list.data?.items ?? []).filter(x => !hidden.has(`todo:${x.id}`))
  return (
    <div className="card col todo-box" aria-label={t('otBox')}>
      <div className="row"><span className="small muted grow">{t('otBox')}</span></div>
      {items.length === 0 && list.data && <div className="small muted">{t('otNone')}</div>}
      {items.map(x => <TodoRow key={x.id} x={x} onUnlink={() => afterUndo(t('otUnlinked', x.title ?? t(`otKind_${x.kind}` as Key)), `todo:${x.id}`,
        async () => { await todoApi.unlink(id, x.id); list.reload() })} />)}
      {list.data?.stale && <div className="small warn-text" role="status">{t('otStale')}</div>}
      {!readOnly && <div className="row" style={{ gap: 6 }}>
        <button type="button" className="btn sm" onClick={() => setCreate('task')}>{ICON.task} {t('otCreateTask')}</button>
        <button type="button" className="btn sm" onClick={() => setCreate('note')}>{ICON.note} {t('otCreateNote')}</button>
        <button type="button" className="btn sm ghost" onClick={() => setLinking(true)}>🔗 {t('otLink')}</button>
      </div>}
      {create && <TodoCreateDialog ids={[id]} kind={create} conn={conn} onClose={() => setCreate(null)} onDone={() => list.reload()} />}
      {linking && <TodoLinkDialog id={id} conn={conn} onClose={() => setLinking(false)} onDone={() => list.reload()} />}
    </div>
  )
}

function TodoRow({ x, onUnlink }: { x: TodoLink; onUnlink: () => void }) {
  const name = x.title ?? t('otEncryptedTitle')
  return (
    <div className={`row small list-row todo-row ${x.state}`}>
      <span aria-hidden="true">{x.state === 'done' ? '☑' : ICON[x.kind]}</span>
      <span className="grow ellipsis" style={x.state !== 'open' ? { textDecoration: 'line-through' } : undefined} title={name}>{name}</span>
      {x.due && <span className="mono">{fmtDate(x.due)}</span>}
      <span className={`chip mini ${x.state === 'open' ? 'status' : ''}`}>{t(`otState_${x.state}` as Key)}</span>
      {x.state !== 'deleted' && <a className="btn ghost sm" href={x.url} target="_blank" rel="noreferrer noopener" title={t('otOpen')} aria-label={`${t('otOpen')}: ${name}`}>↗</a>}
      <button type="button" className="btn icon ghost danger sm" title={t('otUnlink')} aria-label={`${t('otUnlink')}: ${name}`} onClick={onUnlink}>×</button>
    </div>
  )
}

/** Projects to choose from: the connection's default, the Inbox, and the account's projects (when they can be read). */
function ProjectSelect({ conn, value, onChange }: { conn: TodoConnection; value: string; onChange: (v: string) => void }) {
  const projects = useLoad(async () => (await todoApi.projects()).items, [])
  return (
    <label className="f">{t('otProject')}
      <select className="field" value={value} onChange={e => onChange(e.target.value)}>
        <option value="">{conn.default_project_id ? t('otProjectDefault', conn.default_project_name ?? conn.default_project_id) : t('otInbox')}</option>
        {conn.default_project_id && <option value="inbox">{t('otInbox')}</option>}
        {(projects.data ?? []).filter(p => p.id !== conn.default_project_id).map(p => <option key={p.id} value={p.id}>{p.name ?? `${t('otEncryptedTitle')} ${p.id.slice(0, 8)}`}</option>)}
      </select>
    </label>
  )
}

/** Create a task or note from one document (prefilled by the server's draft) or for several (one each, or one for all). */
export function TodoCreateDialog({ ids, kind: kind0, conn, due: due0, title: title0, onClose, onDone }: {
  ids: string[]; kind: TodoKind; conn: TodoConnection; due?: string; title?: string; onClose: () => void; onDone?: () => void
}) {
  const one = ids.length === 1
  const [kind, setKind] = useState<TodoKind>(kind0)
  const [mode, setMode] = useState<'each' | 'one'>('each')
  const [form, setForm] = useState<{ title: string; due: string; description: string; project: string } | null>(one ? null : { title: '', due: due0 ?? '', description: '', project: '' })
  const [busy, run] = useBusy()
  useLoad(async () => {
    if (!one) return null
    const d = await todoApi.draft(ids[0], kind)
    setForm(f => ({ title: f?.title || title0 || d.title, due: f?.due || due0 || (d.due ?? ''), description: d.description, project: f?.project ?? '' }))
    return d
  }, [kind])
  const submit = () => form && run(async () => {
    if (one) {
      const x = await todoApi.create(ids[0], { kind, title: form.title, due: kind === 'task' && form.due ? form.due : null, clear_due: kind === 'task' && !form.due,
        project_id: form.project || null, description: form.description })
      toast(t('otCreated', x.title ?? form.title))
    } else {
      const out = await todoApi.createMany({ ids, mode, kind, title: mode === 'one' ? form.title : undefined, due: kind === 'task' && form.due ? form.due : null,
        project_id: form.project || null })
      toast(out.skipped.length ? `${t('otBatchDone', out.items.length)} · ${t('otBatchSkipped', out.skipped.length)}` : t('otBatchDone', out.items.length))
    }
    onDone?.()
    onClose()
  })
  const title = one ? t(kind === 'task' ? 'otCreateTask' : 'otCreateNote') : t('otBatchTitle', ids.length)
  return (
    <Dialog label={title} onClose={onClose}>
      <form className="col" style={{ gap: 10 }} onSubmit={e => { e.preventDefault(); void submit() }}>
        <h2 style={{ margin: 0 }}>{title}</h2>
        {!one && <>
          <div className="row" role="radiogroup" aria-label={t('otMode')}>
            {(['each', 'one'] as const).map(m => <label key={m} className="row small"><input type="radio" name="todo-mode" checked={mode === m} onChange={() => setMode(m)} />{t(m === 'each' ? 'otModeEach' : 'otModeOne')}</label>)}
          </div>
          <div className="row" role="radiogroup" aria-label={t('kind')}>
            {(['task', 'note'] as const).map(k => <label key={k} className="row small"><input type="radio" name="todo-kind" checked={kind === k} onChange={() => setKind(k)} />{t(`otKind_${k}` as Key)}</label>)}
          </div>
        </>}
        {!form ? <p className="muted loading" role="status">{t('loading')}</p> : <>
          {(one || mode === 'one') && <label className="f">{t('title')}<input className="field" value={form.title} placeholder={one ? undefined : t('otBatchTitleHint')}
            onChange={e => setForm({ ...form, title: e.target.value })} required={one} /></label>}
          <div className="kv">
            {kind === 'task' && <label className="f">{t('due')}<input className="field" type="date" value={form.due} onChange={e => setForm({ ...form, due: e.target.value })} /></label>}
            <ProjectSelect conn={conn} value={form.project} onChange={project => setForm({ ...form, project })} />
          </div>
          {one && <label className="f">{t('otDescription')}<textarea className="field" rows={6} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></label>}
          {!one && <div className="small muted">{t(mode === 'each' ? 'otModeEachHint' : 'otModeOneHint')}</div>}
        </>}
        <div className="row dlg-actions">
          <button type="button" className="btn ghost" onClick={onClose}>{t('cancel')}</button>
          <button className="btn primary" disabled={busy || !form}>{t('create')}</button>
        </div>
      </form>
    </Dialog>
  )
}

/** Find a task or note (words, or a pasted link or id) and link it to the document. */
export function TodoLinkDialog({ id, conn, onClose, onDone }: { id: string; conn: TodoConnection; onClose: () => void; onDone?: () => void }) {
  const [q, setQ] = useState('')
  const [kind, setKind] = useState<'all' | TodoKind>('all')
  const [hits, setHits] = useState<{ encrypted: boolean; items: TodoItem[] } | null>(null)
  const [busy, run] = useBusy()
  const find = () => run(async () => setHits(await todoApi.search(q.trim(), kind, id)))
  const take = (x: TodoItem) => run(async () => {
    const l = await todoApi.link(id, x.url, x.kind)
    toast(t('otLinked', l.title ?? x.title ?? t(`otKind_${x.kind}` as Key)))
    onDone?.()
    onClose()
  })
  return (
    <Dialog label={t('otLinkTitle')} onClose={onClose}>
      <div className="col" style={{ gap: 10 }}>
        <h2 style={{ margin: 0 }}>{t('otLinkTitle')}</h2>
        {conn.encrypted && <p className="small muted" style={{ margin: 0 }}>{t('otSearchEncrypted')}</p>}
        <form className="row" onSubmit={e => { e.preventDefault(); if (q.trim()) void find() }}>
          <input className="field grow" style={{ minWidth: 180 }} value={q} autoFocus placeholder={t('otSearchPlaceholder')} aria-label={t('otSearchPlaceholder')} onChange={e => setQ(e.target.value)} />
          <select className="field long" style={{ width: 'auto' }} value={kind} onChange={e => setKind(e.target.value as 'all' | TodoKind)} aria-label={t('kind')}>
            <option value="all">{t('otKindAll')}</option><option value="task">{t('otKind_task')}</option><option value="note">{t('otKind_note')}</option>
          </select>
          <button className="btn primary" disabled={busy || !q.trim()}>{t('otFind')}</button>
        </form>
        {hits?.encrypted && hits.items.length === 0 && <div className="small warn-text" role="status">{t('otSearchEncrypted')}</div>}
        {hits && !hits.encrypted && hits.items.length === 0 && <div className="small muted" role="status">{t('otNoHits')}</div>}
        {hits && hits.items.length > 0 && (
          <div className="col todo-hits" style={{ gap: 2, maxHeight: '50vh', overflow: 'auto' }}>
            {hits.items.map(x => (
              <div key={`${x.kind}:${x.id}`} className="row small list-row">
                <span aria-hidden="true">{ICON[x.kind]}</span>
                <span className="grow ellipsis">{x.title ?? `${t('otEncryptedTitle')} ${x.id.slice(0, 8)}`}</span>
                {x.due && <span className="mono">{fmtDate(x.due)}</span>}
                {x.state !== 'open' && <span className="chip mini">{t(`otState_${x.state}` as Key)}</span>}
                {x.linked ? <span className="chip mini status">{t('otAlreadyLinked')}</span>
                  : <button type="button" className="btn sm" disabled={busy} onClick={() => void take(x)}>{t('otLinkThis')}</button>}
              </div>
            ))}
          </div>
        )}
        <div className="row dlg-actions"><button type="button" className="btn ghost" onClick={onClose}>{t('close')}</button></div>
      </div>
    </Dialog>
  )
}

/** "Task" on a stack card's details: a small button, not one of the big decisions (hidden without a connection). */
export function TodoQuick({ id }: { id: string }) {
  const conn = useTodoConnection()
  const [open, setOpen] = useState(false)
  if (!conn) return null
  return <>
    <button type="button" className="btn sm" onClick={() => setOpen(true)} title={t('otCreateTask')}>{ICON.task} {t('otStackAction')}</button>
    {open && <TodoCreateDialog ids={[id]} kind="task" conn={conn} onClose={() => setOpen(false)} />}
  </>
}
