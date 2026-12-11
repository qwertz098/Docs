// The intake app: the scanner of Docs on the intake port, for one person (the code in the address). It can only send:
// no documents, no search, no settings. Scans made offline wait in the queue and go up when the phone is online.
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { flush, setTarget } from './capture/queue'
import { initI18n, t } from './i18n'
import { CapturePage } from './pages/Capture'
import { Toasts, toast } from './ui'
import './styles.css'

const base = location.pathname.replace(/\/+$/, '')
setTarget(`${base}/capture`)

function Intake() {
  const [who, setWho] = useState('')
  useEffect(() => {
    fetch(`${base}/who`).then(r => r.json()).then(j => setWho(j.name ?? '')).catch(() => undefined)
    const up = () => flush().then(n => { if (n) toast(t('uploaded', n)) }).catch(() => undefined)
    up()
    window.addEventListener('online', up)
    return () => window.removeEventListener('online', up)
  }, [])
  return (
    <div className="intake">
      <header className="top"><span className="brand">Docs · {t('intakeApp')}</span><span className="muted small">{who}</span></header>
      <main className="main"><CapturePage keepDefault={true} /><p className="small muted">{t('intakeHint')}</p></main>
      <Toasts />
    </div>
  )
}

await initI18n()
createRoot(document.getElementById('root')!).render(<StrictMode><Intake /></StrictMode>)
