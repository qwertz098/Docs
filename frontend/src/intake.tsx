// The intake app: the scanner of Docs on the intake port, for one person (the code in the address). It can only send:
// no documents, no search, no settings. Scans made while the network is gone wait on the phone and go up when it is
// back; the list of waiting scans shows what has not arrived and why. The intake port's small service worker
// (/i/<code>/sw.js) keeps the page, so the link also opens without network (W10). It is also a target of the phone's
// share menu: its service worker puts shared files into the same waiting queue and opens this page with ?shared=n
// (public/share-sw.js), where a short dialog asks Send / Delete (closing keeps them unsent in the list); without the
// service worker the intake port takes the share and answers ?stored=n&refused=m.
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { flush, rememberLimits, setTarget } from './capture/queue'
import { http } from './lib/http'
import { initI18n, t } from './i18n'
import { CapturePage } from './pages/Capture'
import { DialogHost } from './components/Dialog'
import { IntakeShareIn } from './components/IntakeShareIn'
import { Toasts } from './components/Toasts'
import { toast, toastError } from './lib/toast'
import './wb-themes.css'
import './wb-icons.css'
import './styles.css'
import { initIconStyle } from './lib/themes'
import './components/Icon'

initIconStyle()
const base = location.pathname.replace(/\/+$/, '')
setTarget(`${base}/capture`)
if (import.meta.env.PROD && 'serviceWorker' in navigator && /^\/i\/[A-Za-z0-9_-]{20,64}$/.test(base)) {
  navigator.serviceWorker.register(`${base}/sw.js`, { scope: base }).catch(() => undefined)
}

function Intake() {
  const [who, setWho] = useState('')
  useEffect(() => {
    document.title = `${t('intakeApp')} · Docs`
    http.get<{ name?: string; max_upload_mb?: number }>(`${base}/who`, undefined, { auth: false })
      .then(j => { setWho(j.name ?? ''); rememberLimits(j.max_upload_mb) }).catch(() => undefined)
    const q = new URLSearchParams(location.search)
    const stored = Number(q.get('stored') ?? 0), refused = Number(q.get('refused') ?? 0)
    if (q.size) history.replaceState(null, '', location.pathname)
    if (stored) toast(t('rv4IntakeSent', stored))
    if (refused) toastError(t('shareInRefused', refused))
    const up = () => flush().then(r => { if (r.sent) toast(t('rv4IntakeSent', r.sent)) }).catch(() => undefined)
    up()
    window.addEventListener('online', up)
    return () => window.removeEventListener('online', up)
  }, [])
  return (
    <div className="intake">
      <header className="top"><span className="brand">Docs · {t('intakeApp')}</span><span className="muted small">{who}</span></header>
      <main className="main" id="main"><CapturePage keepDefault={true} /><p className="small muted">{t('intakeHint')}</p></main>
      <IntakeShareIn />
      <DialogHost />
      <Toasts />
    </div>
  )
}

await initI18n()
createRoot(document.getElementById('root')!).render(<StrictMode><Intake /></StrictMode>)
