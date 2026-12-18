import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, HashRouter } from 'react-router-dom'
import App from './App'
import { initI18n } from './i18n'
import './wb-themes.css'
import './wb-icons.css'
import './styles.css'
import { initIconStyle } from './lib/themes'
import './components/Icon'

initIconStyle()  // before the first paint: never the wrong icon style first
const demo = import.meta.env.VITE_DEMO === '1'
if (demo) (await import('./demo/mock')).install()
const Router = demo ? HashRouter : BrowserRouter
await initI18n()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Router>
      <App />
    </Router>
  </StrictMode>,
)
