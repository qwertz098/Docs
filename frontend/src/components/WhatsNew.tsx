// "What's new" once after an update (system.whats_new): the short texts of each version newer than the person last
// saw, in the app's language (wn_<key>). Closing it – the button, Esc or a click beside it – marks it seen for this
// person until the next update (system.whats_new_seen).
import { useEffect, useState } from 'react'
import { api, type WhatsNew } from '../api'
import { t, tMaybe } from '../i18n'
import { Dialog } from './Dialog'

export function WhatsNewDialog() {
  const [data, setData] = useState<WhatsNew | null>(null)
  useEffect(() => { api.whatsNew().then(x => { if (x.show) setData(x) }).catch(() => undefined) }, [])
  if (!data) return null
  const close = () => { setData(null); api.whatsNewSeen().catch(() => undefined) }
  return (
    <Dialog labelledBy="wn-title" onClose={close}>
      <div className="col" style={{ gap: 10, maxWidth: 560 }} data-testid="whats-new">
        <h2 id="wn-title" style={{ margin: 0 }}>{t('wnTitle', data.version)}</h2>
        {data.entries.map(e => (
          <div key={e.version} className="col" style={{ gap: 4, maxHeight: '60dvh', overflowY: 'auto' }}>
            {data.entries.length > 1 && <b className="small">{e.version}</b>}
            <ul style={{ margin: 0, paddingLeft: 20 }}>{e.keys.map(k => { const text = tMaybe(`wn_${k}`); return text ? <li key={k}>{text}</li> : null })}</ul>
          </div>
        ))}
        <p className="small muted" style={{ margin: 0 }}>{t('wnMore')}</p>
        <div className="row dlg-actions"><button type="button" className="btn primary" onClick={close} data-autofocus>{t('wnOk')}</button></div>
      </div>
    </Dialog>
  )
}
