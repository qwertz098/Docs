// A row of settings with many fields: on a phone it shows only its name (and count); this button opens the rest. On a
// wider screen every field is in sight and the button is not there (styles: .fold-row).
import { t } from '../i18n'

export function FoldButton({ open, label, onClick }: { open: boolean; label: string; onClick: () => void }) {
  return <button type="button" className="btn icon ghost fold-btn" aria-expanded={open} aria-label={`${t('edit')}: ${label}`} title={t('edit')} onClick={onClick}><span aria-hidden="true">{open ? '▴' : '✎'}</span></button>
}
