// On a document: its reminders (when, what, to whom, sent or open) and a small form for a new one with the "To" field,
// plus the links between a letter and the replies to it, between split or merged pages and their source, and the links by
// a cited reference number (refs.py), with the suggested ones to accept or decline.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type LinkKind, type Target } from '../api'
import { useBusy, useLoad } from '../lib/hooks'
import { afterUndo, toast, useHidden } from '../lib/toast'
import { todoApi, useTodoConnection } from '../lib/opentodo'
import { fmtDate, t, type Key } from '../i18n'
import { targetLabel, useTargets } from '../lib/recipients'
import { RecipientsField } from './Recipients'

/** With an OpenTodo connection the new reminder can instead be a task there, due on the reminder's day (`todo.create`);
 *  without one the reminder works as before. */
export function DocReminders({ id, spaceId, due, version }: { id: string; spaceId?: string | null; due?: string | null; version?: string }) {
  const list = useLoad(async () => (await api.reminders({ document_id: id })).items, [id, version ?? ''])
  const targets = useTargets(spaceId)
  const hidden = useHidden()
  const [nu, setNu] = useState<{ day: string; message: string; to: Target[]; todo?: boolean } | null>(null)
  const todoConn = useTodoConnection()
  const [busy, run] = useBusy()
  const items = (list.data ?? []).filter(r => !hidden.has(`rem:${r.id}`))
  return (
    <div className="card col">
      <div className="row"><span className="small muted grow">{t('rmReminders')}</span>
        {!nu && <button className="btn sm" onClick={() => setNu({ day: due ?? new Date(Date.now() + 7 * 86400_000).toISOString().slice(0, 10), message: '', to: [] })}>⏰ {t('rmNew')}</button>}
      </div>
      {items.map(r => (
        <div key={r.id} className="row small list-row">
          <span className="mono">{fmtDate(r.day)}{r.hour !== 8 ? ` ${String(r.hour).padStart(2, '0')}:00` : ''}</span>
          <span className="grow">{r.message || '–'} <span className="muted">→ {r.to.length ? r.to.map(x => targetLabel(x, targets.data)).join(', ') : (r.created_by_name ?? t('rmCreator'))}</span></span>
          {r.sent_at ? <span className="chip">{t('rmSent', r.told ?? 0)}</span> : <span className="chip status">{t('rmOpen')}</span>}
          <button className="btn icon ghost danger sm" aria-label={`${t('remove')}: ${t('rmReminders')} ${fmtDate(r.day)}`} title={t('remove')}
            onClick={() => afterUndo(t('rmRemovedToast'), `rem:${r.id}`, async () => { await api.deleteReminder(r.id); list.reload() })}>×</button>
        </div>
      ))}
      {nu && (
        <form className="col" style={{ gap: 6 }} onSubmit={e => {
          e.preventDefault()
          if (nu.todo && todoConn) {
            run(async () => { const x = await todoApi.create(id, { kind: 'task', title: nu.message.trim() || undefined, due: nu.day }); setNu(null); toast(t('otCreated', x.title ?? '')) })
            return
          }
          run(async () => { await api.saveReminder({ document_id: id, day: nu.day, message: nu.message, to: nu.to }); setNu(null); list.reload() }, t('saved'))
        }}>
          <div className="row">
            <input className="field" type="date" required value={nu.day} onChange={e => setNu({ ...nu, day: e.target.value })} aria-label={t('rmDay')} />
            <input className="field grow" style={{ minWidth: 160 }} value={nu.message} placeholder={t('message')} onChange={e => setNu({ ...nu, message: e.target.value })} aria-label={t('message')} />
          </div>
          {todoConn && <label className="row small"><input type="checkbox" checked={!!nu.todo} onChange={e => setNu({ ...nu, todo: e.target.checked })} />{t('otRemindAsTask')}</label>}
          {!nu.todo && <RecipientsField value={nu.to} onChange={to => setNu({ ...nu, to })} targets={targets.data} emptyLabel={t('rmMeDefault')} />}
          <div className="row"><button className="btn primary sm" disabled={busy || !nu.day}>{t('save')}</button><button type="button" className="btn ghost sm" onClick={() => setNu(null)}>{t('cancel')}</button></div>
        </form>
      )}
    </div>
  )
}

const LINK_LABEL: Record<LinkKind, Key> = { reply_to: 'rpReplyTo', reply: 'rpReplies', split_from: 'lnSplitFrom', split_into: 'lnSplitInto', merged_from: 'lnMergedFrom', merged_into: 'lnMergedInto',
  refers_to: 'lnRefersTo', referred_by: 'lnReferredBy' }
const WHAT: Record<string, Key> = { invoice_number: 'lnWhatInvoice', asn: 'lnWhatAsn' }
const what = (w: string) => (w.startsWith('field:') ? w.slice(6) : WHAT[w] ? t(WHAT[w]) : '')

/** "Reply to …" on a reply, "Replies" on a letter; the source of split or merged pages and what was made of them;
 *  "Refers to" by a cited number (invoice, order, customer or file number, ASN) – suggested links to accept or decline. */
export function DocLinks({ id, version }: { id: string; version?: string }) {
  const links = useLoad(async () => await api.links(id), [id, version])
  const [busy, run] = useBusy()
  const items = links.data?.items ?? []
  const suggested = links.data?.suggested ?? []
  if (!items.length && !suggested.length) return null
  const decide = (other: string, accept: boolean) => run(async () => { await api.decideLink(id, other, accept); links.reload() }, accept ? t('lnLinked') : t('lnDeclined'))
  return (
    <div className="card col">
      {(Object.keys(LINK_LABEL) as LinkKind[]).map(kind => {
        const list = items.filter(x => x.kind === kind)
        if (!list.length) return null
        const refs = kind === 'refers_to' || kind === 'referred_by'
        return <div key={kind} className="small"><span className="muted">{t(LINK_LABEL[kind])}: </span>{list.map((x, i) => <span key={x.id}>{i ? ', ' : ''}<Link to={`/documents/${x.id}`}>{x.title}</Link>{x.doc_date && (kind === 'reply' || refs) ? ` (${fmtDate(x.doc_date)})` : ''}
          {refs && <button type="button" className="btn icon sm ghost" disabled={busy} aria-label={t('lnUnlink', x.title)} title={t('lnUnlink', x.title)}
            onClick={() => run(async () => { await api.unlink(id, x.id); links.reload() }, t('lnUnlinked'))}>×</button>}</span>)}</div>
      })}
      {suggested.map(x => (
        <div key={`${x.kind}-${x.id}`} className="row small link-suggestion" role="group" aria-label={t('lnSuggested')}>
          <span className="chip">{t('lnSuggested')}</span>
          <span className="grow">{t(x.kind === 'refers_to' ? 'lnSuggestRefersTo' : 'lnSuggestReferredBy', x.ref || '…')} <Link to={`/documents/${x.id}`}>{x.title}</Link>
            {x.doc_date ? ` (${fmtDate(x.doc_date)})` : ''}{what(x.what) ? <span className="muted"> · {what(x.what)}</span> : null}</span>
          <button type="button" className="btn sm primary" disabled={busy} onClick={() => decide(x.id, true)}>{t('lnLink')}</button>
          <button type="button" className="btn sm ghost" disabled={busy} onClick={() => decide(x.id, false)}>{t('lnNotRelated')}</button>
        </div>
      ))}
    </div>
  )
}
