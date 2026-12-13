// A mail kept as a document (.eml or Outlook .msg) shown as a mail: From, To, Cc, Date, Subject, the body and the names
// of the attachments. The server turns the body into plain text (document.mail); it is shown as text, never as HTML, so
// a mail can neither run a script nor load a picture or a tracking pixel from outside.
import { api } from '../api'
import { Load } from './Load'
import { useLoad } from '../lib/hooks'
import { fmtBytes, fmtDate, t } from '../i18n'

export function MailView({ id, version = '' }: { id: string; version?: string }) {
  const state = useLoad(() => api.mail(id), [id, version])
  return (
    <Load state={state}>{m => (
      <div className="card col mail-view" style={{ gap: 10 }}>
        <div className="row"><b className="grow break">{m.subject || t('mailNoSubject')}</b><span className="chip mono small">{m.format === 'msg' ? 'Outlook' : 'E-Mail'}</span></div>
        <dl className="mail-head small">
          {m.sender && <><dt className="muted">{t('mailFrom')}</dt><dd className="break">{m.sender}</dd></>}
          {m.to && <><dt className="muted">{t('mailTo')}</dt><dd className="break">{m.to}</dd></>}
          {m.cc && <><dt className="muted">{t('mailCc')}</dt><dd className="break">{m.cc}</dd></>}
          {m.date && <><dt className="muted">{t('date')}</dt><dd>{fmtDate(m.date, true)}</dd></>}
        </dl>
        <div className="mail-body">{m.body || t('mailNoBody')}</div>
        {m.attachments.length > 0 && (
          <div className="small"><span className="muted">{t('mailAttachments', m.attachments.length)}</span>
            <ul className="files" style={{ margin: '4px 0 0', paddingLeft: 18 }}>
              {m.attachments.map((a, i) => <li key={i} className="break">{a.name} <span className="muted">· {fmtBytes(a.size)}</span></li>)}
            </ul>
          </div>
        )}
        <div className="small muted">{t(m.body_kind === 'plain' ? 'mailPlainNote' : 'mailAsTextNote')}</div>
      </div>
    )}</Load>
  )
}
