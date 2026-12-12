// Tasks: documents tagged "to do" (by due date), and the proposals agents made, as readable sentences with a link to
// the document. Proposals that delete something or change who may do what ask once more before they run.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type DocSummary, type Proposal } from '../api'
import { confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { WorkflowButtons } from '../components/WorkflowButtons'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { fmtAmount } from '../lib/format'
import { useBusy, useLoad, usePageTitle } from '../lib/hooks'
import { toast, toastError } from '../lib/toast'
import { t, tMaybe } from '../i18n'
import { GiroCode } from './Payment'

const list = (v: unknown) => (Array.isArray(v) ? v.map(String).join(', ') : v == null ? '' : String(v))
// Commands whose proposal needs a second "yes": they remove something or change access.
const RISKY = ['document.delete', 'document.trash', 'document.move', 'space.member', 'user.save', 'quarantine.release', 'tag.delete', 'correspondent.delete', 'doc_type.delete', 'workflow.delete', 'space.group', 'group.member', 'group.delete', 'shared_inbox.assign', 'shared_inbox.return', 'scan.settings_save', 'document.retention']

/** A sentence for a proposal, in the chosen language; unknown commands are named with their details. */
function proposalText(p: Proposal): string {
  const x = p.payload ?? {}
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
    default: return t('prop_other', p.command, changes)
  }
}

function ProposalCard({ p, onDone }: { p: Proposal; onDone: () => void }) {
  const [busy, run] = useBusy()
  const risky = RISKY.includes(p.command)
  const decide = async (accept: boolean) => {
    if (accept && risky && !(await confirmDialog(t('propConfirmTitle'), { text: proposalText(p), ok: t('accept'), danger: true }))) return
    run(async () => { await api.decide(p.id, accept); toast(accept ? t('propAccepted') : t('rejected')); onDone(); changed('docs', 'counts') })
  }
  return (
    <li className={`card col proposal-card ${risky ? 'risky' : ''}`} style={{ gap: 6 }}>
      <div className="row" style={{ gap: 8 }}>
        <span className="grow">{risky && <span aria-hidden="true">⚠ </span>}{proposalText(p)}</span>
        {p.document_id != null && <Link className="btn sm ghost" to={`/documents/${p.document_id}`}>{t('open')}</Link>}
      </div>
      <div className="small muted">{t('propBy', p.actor, fmtDate(p.created_at))}</div>
      <details className="small muted"><summary>{t('details')}</summary><code className="mono" style={{ wordBreak: 'break-all' }}>{p.command} {JSON.stringify(p.payload)}</code></details>
      <div className="row">
        <button className="btn primary" disabled={busy} onClick={() => decide(true)}>{t('accept')}</button>
        <button className="btn" disabled={busy} onClick={() => decide(false)}>{t('reject')}</button>
      </div>
    </li>
  )
}

function TaskRow({ d, onDone }: { d: DocSummary; onDone: () => void }) {
  const [qr, setQr] = useState(false)
  const [busy, run] = useBusy()
  const today = new Date().toISOString().slice(0, 10)
  return (
    <li className="col" style={{ gap: 0 }}>
      <div className="card row">
        <span className={`mono ${d.due_date && d.due_date <= today ? 'warn' : 'muted'}`} style={{ width: 96 }}>{fmtDate(d.due_date) || '—'}</span>
        <Link to={`/documents/${d.id}`} className="grow" style={{ color: 'inherit', fontWeight: 600 }}>{d.title}</Link>
        <span className="muted small">{[d.correspondent, fmtAmount(d.amount, d.currency)].filter(Boolean).join(' · ')}</span>
        {d.tags.some(x => x.name === 'unpaid') && <button className="btn ghost" aria-expanded={qr} onClick={() => setQr(!qr)} title={t('bankQr')}>▦ QR</button>}
        <WorkflowButtons id={d.id} onDone={() => { onDone(); changed('docs', 'counts') }} />
        <button className="btn" disabled={busy} onClick={() => run(async () => {
          await api.tag(d.id, ['done'])
          toast(`${tMaybe('st_done') ?? t('done')}: ${d.title}`, () => { api.tag(d.id, ['todo'], ['done']).then(() => { onDone(); changed('docs', 'counts') }).catch(toastError) })
          onDone(); changed('docs', 'counts')
        })}>✓ {t('done')}</button>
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
