// The intake app: the scanner of Docs on the intake port, for one person (the code in the address). It can only send:
// no documents, no search, no settings. Scans made while the network is gone wait on the phone and go up when it is
// back; the list of waiting scans shows what has not arrived and why. The intake port's small service worker
// (/i/<code>/sw.js) keeps the page, so the link also opens without network (W10).
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { flush, setTarget } from './capture/queue'
import { http } from './lib/http'
import { initI18n, t } from './i18n'
import { CapturePage } from './pages/Capture'
import { DialogHost } from './components/Dialog'
import { Toasts } from './components/Toasts'
import { toast } from './lib/toast'
import './styles.css'

const base = location.pathname.replace(/\/+$/, '')
setTarget(`${base}/capture`)
if (import.meta.env.PROD && 'serviceWorker' in navigator && /^\/i\/[A-Za-z0-9_-]{20,64}$/.test(base)) {
  navigator.serviceWorker.register(`${base}/sw.js`, { scope: base }).catch(() => undefined)
}

function Intake() {
  const [who, setWho] = useState('')
  useEffect(() => {
    document.title = `${t('intakeApp')} · Docs`
    http.get<{ name?: string }>(`${base}/who`, undefined, { auth: false }).then(j => setWho(j.name ?? '')).catch(() => undefined)
    const up = () => flush().then(r => { if (r.sent) toast(t('uploaded', r.sent)) }).catch(() => undefined)
    up()
    window.addEventListener('online', up)
    return () => window.removeEventListener('online', up)
  }, [])
  return (
    <div className="intake">
      <header className="top"><span className="brand">Docs · {t('intakeApp')}</span><span className="muted small">{who}</span></header>
      <main className="main" id="main"><CapturePage keepDefault={true} /><p className="small muted">{t('intakeHint')}</p></main>
      <DialogHost />
      <Toasts />
    </div>
  )
}

await initI18n()
createRoot(document.getElementById('root')!).render(<StrictMode><Intake /></StrictMode>)
