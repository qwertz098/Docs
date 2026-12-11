// The shared inbox of a central scanner: documents whose recipient was not sure. Each shows the recipient read from the
// address block; one click assigns it (with undo: the step runs when the undo time is over), and Docs learns from it.
// Only administrators see it, or everyone when it is set so; nobody else ever sees these documents.
import { Link } from 'react-router-dom'
import { api, thumbUrl, type DocSummary, type Recipient } from '../api'
import { HelpLink } from '../components/HelpLink'
import { ErrorBox, Load } from '../components/Load'
import { changed } from '../lib/events'
import { fmtDate } from '../lib/docs'
import { useLoad, usePageTitle } from '../lib/hooks'
import { useMe } from '../lib/session'
import { afterUndo, useHidden } from '../lib/toast'
import { t } from '../i18n'

type Item = DocSummary & { recipient?: Recipient }

export function SharedInboxPage() {
  usePageTitle(t('grpSharedInbox'))
  const me = useMe()
  const space = me?.spaces.find(s => s.kind === 'inbox')
  const hidden = useHidden()
  const state = useLoad(async () => {
    if (!space) return { items: [] as Item[], targets: [] as { space_id: string; name: string; kind: string }[] }
    const [docs, targets] = await Promise.all([api.list({ space_id: space.id, limit: 100 }), api.recipients()])
    const items: Item[] = await Promise.all(docs.items.map(async d => ({ ...d, recipient: (await api.get(d.id)).suggestions?._recipient as unknown as Recipient | undefined })))
    return { items, targets: targets.items }
  }, [space?.id], ['docs'])
  if (me && !space) return <section className="col"><div className="page-head"><h1>{t('grpSharedInbox')}</h1></div><ErrorBox error={new Error(t('grpSharedInboxNone'))} /></section>
  const assign = (d: Item, sid: string, name: string) => afterUndo(t('grpAssignedToast', d.title, name), `si:${d.id}`, async () => { await api.assign(d.id, sid); changed('docs', 'counts'); state.reload() })
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <div className="page-head"><h1>{t('grpSharedInbox')}</h1><HelpLink topic="scan" /></div>
      <div className="small muted">{t('grpSharedInboxPageHint')}</div>
      <Load state={state} empty={t('grpSharedInboxEmpty')} isEmpty={x => x.items.filter(d => !hidden.has(`si:${d.id}`)).length === 0}>{({ items, targets }) => items.filter(d => !hidden.has(`si:${d.id}`)).map(d => {
        const top = d.recipient?.candidates?.[0]
        return (
          <div key={d.id} className="card row" style={{ alignItems: 'flex-start' }}>
            <Link to={`/documents/${d.id}`} className="thumb" style={{ width: 72, flex: 'none' }}><img src={thumbUrl(d.id)} alt="" loading="lazy" style={{ width: '100%' }} onError={e => { (e.target as HTMLImageElement).style.visibility = 'hidden' }} /></Link>
            <div className="col grow" style={{ gap: 6 }}>
              <Link to={`/documents/${d.id}`}><b>{d.title}</b></Link>
              <span className="small muted">{fmtDate(d.created_at)}{d.recipient?.held ? ` · ${t('grpHeld')}` : ''}</span>
              <span className="small">{top ? t('grpRecipientGuess', top.name) : t('grpRecipientUnknown')}</span>
              <div className="row">
                {top && <button className="btn primary sm" onClick={() => assign(d, top.space_id, top.name)}>{t('grpAssignTo', top.name)}</button>}
                <select className="field" style={{ width: 240 }} value="" aria-label={t('grpAssignOther')} onChange={e => { const x = targets.find(r => r.space_id === e.target.value); if (x) assign(d, x.space_id, x.name) }}>
                  <option value="">{t('grpAssignOther')}…</option>
                  {targets.map(r => <option key={r.space_id} value={r.space_id}>{r.name}{r.kind === 'entity' ? ` (${t('entity')})` : ''}</option>)}
                </select>
              </div>
            </div>
          </div>
        )
      })}</Load>
    </section>
  )
}
