// The working version in the browser's own PDF viewer (desktop, chosen in the settings): zoom and move inside the
// document, select, search and copy text – the scans' text layer comes from Docs' text recognition. Shown only where
// `working.viewable`: active content was looked for and left out (working.py, archivepdf.strip_active); a version still
// being made, an e-invoice or a signed PDF kept as it is shows page pictures instead (lib/working.ts useBrowserViewer).
import { workingUrl, type DocDetail } from '../api'
import { t } from '../i18n'

export function PdfFrame({ doc }: { doc: DocDetail }) {
  const w = doc.working
  // a new working version (made, turned, a new version) is a new address: the frame loads it again
  const v = encodeURIComponent(`${w?.state ?? ''}${w?.made_at ?? ''}${JSON.stringify(doc.rotation ?? {})}`)
  return (
    <div className="pdf-frame" data-testid="pdf-frame">
      <iframe src={`${workingUrl(doc.id)}?v=${v}#navpanes=0&view=FitH`} title={t('wkFrame', doc.title)} />
    </div>
  )
}
