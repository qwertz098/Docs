// The message area: notes as status (read out politely), errors as alerts that stay until closed.
import { Link } from 'react-router-dom'
import { dismiss, runUndo, useToasts } from '../lib/toast'
import { t } from '../i18n'
import { Icon } from './Icon'

export function Toasts() {
  const list = useToasts()
  return (
    <div className="toasts" role="status" aria-live="polite">
      {list.map(x => (
        <div key={x.id} className={`toast ${x.kind}`} role={x.kind === 'error' ? 'alert' : undefined}>
          <span className="toast-text">{x.text}{x.details && <details className="small"><summary>{t('rv4Details')}</summary><code className="mono">{x.details}</code></details>}</span>
          {x.links?.map(l => <Link key={l.to} className="link" to={l.to} onClick={() => dismiss(x)}>{l.label}</Link>)}
          {x.undo && <button className="toast-undo" onClick={() => runUndo(x)} title={t('undo')} aria-label={t('undo')}><Icon name="undo" big /></button>}
          <button className="toast-x" aria-label={t('close')} title={t('close')} onClick={() => dismiss(x)}>×</button>
        </div>
      ))}
    </div>
  )
}
