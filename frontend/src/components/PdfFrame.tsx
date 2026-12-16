// The working version in the browser's own PDF viewer (desktop, chosen in the settings): zoom and move inside the
// document, select, search and copy text – the scans' text layer comes from Docs' text recognition. Only the working
// version is shown here: active content is left out of it (working.py); the original stays one click away.
import { workingUrl, type DocDetail } from '../api'
import { t } from '../i18n'

export function PdfFrame({ doc }: { doc: DocDetail }) {
  const w = doc.working
  // a new working version (made, turned, a new version) is a new address: the frame loads it again
  const v = encodeURIComponent(`${w?.state ?? ''}${w?.made_at ?? ''}${JSON.stringify(doc.rotation ?? {})}`)
  return (
    <div className="pdf-frame" data-testid="pdf-frame">
      {w?.state === 'pending' && <div className="small muted pdf-frame-note" role="status">{t('wkPending')}</div>}
      <iframe src={`${workingUrl(doc.id)}?v=${v}#navpanes=0&view=FitH`} title={t('wkFrame', doc.title)} />
    </div>
  )
}
