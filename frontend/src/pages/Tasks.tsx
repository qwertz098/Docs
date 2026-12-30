// Tasks: documents tagged "to do" (by due date), and the proposals agents made, as readable sentences with a link to
// the document. Proposals that delete something or change who may do what ask once more before they run.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DocSummary, type Proposal } from '../api'
import { actionText, doneToast, follow } from '../lib/batch'
import { confirmDialog } from '../components/Dialog'
import { IncompleteChoice } from '../components/Pages'
import { ApiError, errorText } from '../lib/http'
import { Load } from '../components/Load'
import { WorkflowButtons } from '../components/WorkflowButtons'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { useMe } from '../lib/session'
import { toast, toastError } from '../lib/toast'
import { t, tMaybe } from '../i18n'
import { GiroCode } from './Payment'

const list = (v: unknown) => (Array.isArray(v) ? v.map(String).join(', ') : v == null ? '' : String(v))
// Commands whose proposal needs a second "yes": they remove something or change access.
const RISKY = ['document.delete', 'document.trash', 'document.move', 'space.member', 'user.save', 'quarantine.release', 'tag.delete', 'correspondent.delete', 'doc_type.delete', 'workflow.delete', 'space.group', 'group.member', 'group.delete', 'shared_inbox.assign', 'shared_inbox.return', 'scan.settings_save', 'document.retention', 'document.batch', 'document.batch_undo', 'document.send_mail']

/** A sentence for a proposal, in the chosen language; unknown commands are named with their details. */
function proposalText(p: Proposal, names: Parameters<typeof actionText>[1] = {}): string {
  const x = p.payload ?? {}
  if (p.batch) return p.batch.undo ? t('prop_batch_undo', p.batch.count) : t('prop_batch', p.batch.count, p.batch.actions.map(a => actionText(a, names)).join('; '))
  const doc = p.document_title ? t('quoted', p.document_title) : t('propSomeDoc')
  const changes = Object.entries(x).filter(([k]) => !['id', 'document_id', 'clear'].includes(k)).map(([k, v]) => `${k}: ${list(v)}`).join(', ')
  switch (p.command) {
    case 'document.delete': case 'document.trash': return t('prop_delete', doc)
    case 'document.file': return t('prop_file', doc)
    case 'document.update': return t('prop_update', doc, changes)
    case 'document.tag': {
      const parts = [list(x.add) && `+ ${list(x.add)}`, list(x.remove) && `− ${list(x.remove)}`].filter(Boolean).join(' ')
      return t('prop_tag', doc, parts)
    }
    case 'document.move': return t('prop_move', doc, list(x.space_id ?? x.space))
    case 'space.member': return t('prop_member', list(x.user_id ?? x.user), list(x.access), list(x.id ?? x.space_id))
    case 'user.save': return t('prop_user', list(x.name ?? x.login), changes)
    case 'quarantine.release': return t('prop_release', p.document_title ?? list(x.filename ?? x.id))
    case 'document.retention': return t('prop_retention', doc, x.destroy_after ? fmtDate(String(x.destroy_after)) : t('propNoDestroyDate'), list(x.reason))
    case 'document.incomplete_accept': return t('prop_incomplete', doc)
    case 'document.send_mail': {  // sending outside: the recipients and what goes, plainly
      const ids = Array.isArray(x.ids) ? x.ids : []
      return t('prop_send_mail', ids.length === 1 ? doc : t('count', ids.length), list(x.to))
    }
    default: return t('prop_other', p.command, changes)
  }
}

function ProposalCard({ p, onDone }: { p: Proposal; onDone: () => void }) {
  const [busy, run] = useBusy()
  const me = useMe()
  const names = { spaces: Object.fromEntries((me?.spaces ?? []).map(s => [s.id, s.name])) }
  const risky = RISKY.includes(p.command)
  const text = proposalText(p, names)
  // an incomplete scan: accepting shows what is carried over and asks where both documents differ (input.choose)
  const [choosing, setChoosing] = useState<{ fullTitle: string } | null>(null)
  // a proposal the server could not run without a choice it cannot be given here: said plainly, with the document
  const [needs, setNeeds] = useState<string | null>(null)
  const finish = (accept: boolean, r?: Proposal) => {
    if (accept && r?.result?.batch_id && p.command === 'document.batch') {  // one batch for the whole group: its result, with Undo
      void (async () => doneToast(r.result!.status === 'running' ? await follow(await api.batchStatus(r.result!.batch_id)) : { id: r.result!.batch_id, ...r.result! }))()
    } else toast(accept ? t('propAccepted') : t('rejected'))
    onDone(); changed('docs', 'counts')
  }
  const decide = async (accept: boolean) => {
    if (accept && p.asks?.includes('choose') && p.command === 'document.incomplete_accept') {
      const other = String(p.payload.other_id ?? '')
      const fullTitle = await api.get(other).then(x => x.title, () => '…')
      setChoosing({ fullTitle })
      return
    }
    if (accept && risky && !(await confirmDialog(t('propConfirmTitle'), { text, ok: t('accept'), danger: true }))) return
    run(async () => {
      try {
        finish(accept, await api.decide(p.id, accept))
      } catch (e) {
        if (e instanceof ApiError && e.status === 409 && p.document_id != null) { setNeeds(errorText(e)); return }
        throw e
      }
    })
  }
  return (
    <li className={`card col proposal-card ${risky ? 'risky' : ''}`} style={{ gap: 6 }}>
      <div className="row nowrap" style={{ gap: 8, alignItems: 'flex-start' }}>
        <span className="grow">{risky && <span aria-hidden="true">⚠ </span>}{text}</span>
        {p.document_id != null && <Link className="btn sm ghost" to={`/documents/${p.document_id}`}>{t('open')}</Link>}
      </div>
      {p.batch && p.batch.titles.length > 0 && (
        <details className="small"><summary>{t('btDocsOf', p.batch.count)}</summary>
          <ul className="plain-list batch-items">{p.batch.titles.map((x, i) => <li key={i} className="batch-item ellipsis">{x}</li>)}
            {p.batch.count > p.batch.titles.length && <li className="muted">{t('btMore', p.batch.count - p.batch.titles.length)}</li>}</ul>
        </details>
      )}
      <div className="small muted">{t('propBy', p.actor, fmtDate(p.created_at))}</div>
      <details className="small muted"><summary>{t('details')}</summary><code className="mono" style={{ wordBreak: 'break-all' }}>{p.command} {JSON.stringify(p.payload)}</code></details>
      {needs && <p className="small warn" role="alert" style={{ margin: 0 }}>{needs} {t('propDecideOnDoc')} <Link to={`/documents/${p.document_id}`}>{t('open')}</Link></p>}
      <div className="row">
        <button className="btn primary" disabled={busy} onClick={() => decide(true)}>{p.asks?.includes('choose') ? `${t('accept')}…` : t('accept')}</button>
        <button className="btn" disabled={busy} onClick={() => decide(false)}>{t('reject')}</button>
      </div>
      {choosing && <IncompleteChoice partId={String(p.payload.id ?? p.document_id ?? '')} fullId={String(p.payload.other_id ?? '')}
        partTitle={p.document_title ?? '…'} fullTitle={choosing.fullTitle} onClose={() => setChoosing(null)}
        onGo={async choose => { const r = await api.decide(p.id, true, { choose }); setChoosing(null); finish(true, r) }} />}
    </li>
  )
}

function TaskRow({ d, onDone }: { d: DocSummary; onDone: () => void }) {
  const [qr, setQr] = useState(false)
  const [busy, run] = useBusy()
  const today = new Date().toISOString().slice(0, 10)
  return (
    <li className="col" style={{ gap: 0 }}>
      <div className="card row task-row">
        <span className={`mono ${d.due_date && d.due_date <= today ? 'warn' : 'muted'}`}>{fmtDate(d.due_date) || '—'}</span>
        <Link to={`/documents/${d.id}`} className="grow task-title">{d.title}</Link>
        <span className="muted small task-info">{[d.correspondent, fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ')}</span>
        <div className="row btn-row">
        <WorkflowButtons id={d.id} onDone={() => { onDone(); changed('docs', 'counts') }} />
        <button className="btn" disabled={busy} onClick={() => run(async () => {
          await api.tag(d.id, ['done'])
          toast(`${tMaybe('st_done') ?? t('done')}: ${d.title}`, () => { api.tag(d.id, ['todo'], ['done']).then(() => { onDone(); changed('docs', 'counts') }).catch(toastError) })
          onDone(); changed('docs', 'counts')
        })}>✓ {t('done')}</button>
        {d.tags.some(x => x.name === 'unpaid') && <button className="btn ghost" aria-expanded={qr} onClick={() => setQr(!qr)} title={t('bankQr')}>▦ QR</button>}
        </div>
      </div>
      {qr && <div className="card"><GiroCode id={d.id} /></div>}
    </li>
  )
}

export function TasksPage() {
  usePageTitle(t('tasks'))
  const tasks = useLoad(async () => (await api.tasks()).items, [], ['docs'])
  const props = useLoad(async () => (await api.proposals()).items, [], ['docs', 'counts'])
  return (
    <section className="col" style={{ gap: 20 }}>
      <div className="page-head"><h1>{t('tasks')}</h1></div>
      <Load state={tasks} empty={t('tasksEmpty')}>{items => <ul className="plain-list col">{items.map(d => <TaskRow key={d.id} d={d} onDone={tasks.reload} />)}</ul>}</Load>
      <Load state={props}>{items => items.length > 0 && (
        <div className="col">
          <h2>{t('proposals')}</h2>
          <ul className="plain-list col">{items.map(p => <ProposalCard key={p.id} p={p} onDone={props.reload} />)}</ul>
        </div>
      )}</Load>
    </section>
  )
}
