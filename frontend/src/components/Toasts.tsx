// The message area: notes as status (read out politely), errors as alerts that stay until closed.
import { dismiss, runUndo, useToasts } from '../lib/toast'
import { t } from '../i18n'

export function Toasts() {
  const list = useToasts()
  return (
    <div className="toasts" role="status" aria-live="polite">
      {list.map(x => (
        <div key={x.id} className={`toast ${x.kind}`} role={x.kind === 'error' ? 'alert' : undefined}>
          <span>{x.text}</span>
          {x.undo && <button className="link" onClick={() => runUndo(x)}>{t('undo')}</button>}
          <button className="toast-x" aria-label={t('close')} title={t('close')} onClick={() => dismiss(x)}>×</button>
        </div>
      ))}
    </div>
  )
}
