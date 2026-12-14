// The documents that came with the same mail (document.get `mail_group`): on an attachment "From the mail: <subject>",
// a link when the mail itself is a document I may open, "the mail itself was not kept" when only the attachments were;
// on the mail its attachments. Only what I may open is named, the rest only counted.
import { Link } from 'react-router-dom'
import type { DocDetail } from '../api'
import { t } from '../i18n'

export function MailGroup({ d }: { d: DocDetail }) {
  const g = d.mail_group
  if (!g) return null
  const isMail = g.part === 'mail'
  if (isMail && !g.attachments.length && !g.hidden) return null
  const subject = g.subject || t('mailNoSubject')
  return (
    <div className="card col small mail-group" style={{ gap: 4 }}>
      {!isMail && (
        <div className="break"><span className="muted">{t('mgrpFromMail')}: </span>
          {g.mail ? <Link to={`/documents/${g.mail.id}`}>{subject}</Link> : <span>{subject}</span>}
          {!g.mail_kept && <span className="muted"> ({t('mgrpNotKept')})</span>}
        </div>
      )}
      {g.attachments.length > 0 && (
        <div className="break"><span className="muted">{t(isMail ? 'mgrpAttachments' : 'mgrpOthers')}: </span>
          {g.attachments.map((x, i) => <span key={x.id}>{i ? ', ' : ''}<Link to={`/documents/${x.id}`}>{x.title}</Link></span>)}
        </div>
      )}
      {g.hidden > 0 && <div className="muted">{t('mgrpHidden', g.hidden)}</div>}
    </div>
  )
}
