// The shell: top bar (search, upload), sidebar (desktop) or bottom bar with "More" (phone), the routes, messages.
// A lost connection shows a banner above the page instead of replacing it, so open forms and a scan in progress stay;
// an expired session shows the sign-in over the page and the requests that failed are repeated afterwards.
import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, Route, Routes, useLocation, useNavigate, useSearchParams, Navigate } from 'react-router-dom'
import { api, type Info } from './api'
import { fmtBytes, t, useLang, type Key } from './i18n'
import { flush, rememberedIntake, rememberIntake, useFallbackState, usePending, permanent } from './capture/queue'
import { ApiError, http } from './lib/http'
import { changed, useChanged } from './lib/events'
import { useStored } from './lib/hooks'
import { gateDone, getMe, loadMe, reauth, useGate, useMe, useReachable, viaService } from './lib/session'
import { targetSpace, targetSpaceName, useTargetSpace } from './lib/space'
import { uploadedText } from './lib/uploaded'
import { toast, toastError } from './lib/toast'
import { useLeaveGuard } from './lib/unsaved'
import { confirmDialog, Dialog, DialogHost } from './components/Dialog'
import { ErrorBoundary, NotFound } from './components/Load'
import { ForcedPassword, Login } from './components/Auth'
import { Toasts } from './components/Toasts'
import { ShareIn } from './components/ShareIn'
import { WhatsNewDialog } from './components/WhatsNew'
import { StackPage } from './pages/Stack'
import { DocumentsPage } from './pages/Documents'
import { DocumentPage } from './pages/Document'
import { TasksPage } from './pages/Tasks'

// Loaded when first opened: the scanner (with the PDF library), settings, objects, help.
const CapturePage = lazy(() => import('./pages/Capture').then(m => ({ default: m.CapturePage })))
const SettingsPage = lazy(() => import('./pages/Settings').then(m => ({ default: m.SettingsPage })))
const AdminPage = lazy(() => import('./pages/Admin').then(m => ({ default: m.AdminPage })))
const ObjectsPage = lazy(() => import('./pages/Objects').then(m => ({ default: m.ObjectsPage })))
const ObjectPage = lazy(() => import('./pages/Objects').then(m => ({ default: m.ObjectPage })))
const HelpPage = lazy(() => import('./pages/Help').then(m => ({ default: m.HelpPage })))
const SharedInboxPage = lazy(() => import('./pages/SharedInbox').then(m => ({ default: m.SharedInboxPage })))
const ReplyPage = lazy(() => import('./pages/Reply').then(m => ({ default: m.ReplyPage })))

function useInfo() {
  const [info, setInfo] = useState<Info | null>(null)
  const reload = useCallback(() => { api.info().then(setInfo).catch(() => undefined) }, [])
  useEffect(reload, [reload])
  useChanged(reload, ['counts', 'docs'])
  return info
}

const onScan = () => location.pathname.startsWith('/scan') || location.hash.startsWith('#/scan')

/** Files onto the stack (button, drag and drop, "Open with", the phone's "More"). */
async function uploadFiles(files: File[]) {
  if (!files.length) return
  toast(t('uploading'))
  try {
    const spaces = getMe()?.spaces
    const r = await api.upload(files, targetSpace(spaces))
    if (r.added.length) toast(uploadedText(r.added.length, targetSpaceName(spaces)))
    if (r.errors.length) toastError(`${t('uploadErrors')}: ${r.errors.map(e => `${e.filename}: ${e.code === 'quarantined' ? t('quarantinedFile') : e.message}`).join('; ')}`)
    changed('docs', 'counts')
  } catch (e) { toastError(e) }
}

/** The space new files go to, next to every upload button and on the drop zone (nothing when it is the own one). */
function UploadTarget({ className }: { className?: string }) {
  const me = useMe()
  useTargetSpace()
  const name = targetSpaceName(me?.spaces)
  return name ? <span className={className ?? 'upload-target'}>{t('rv4UploadInto', name)}</span> : null
}

function UploadButton() {
  const [over, setOver] = useState(false)
  useEffect(() => {
    const onDrag = (e: DragEvent) => { if (e.dataTransfer?.types.includes('Files') && !onScan()) { e.preventDefault(); setOver(true) } }
    const onLeave = (e: DragEvent) => { if (!e.relatedTarget) setOver(false) }
    const onDrop = (e: DragEvent) => {
      setOver(false)
      if (onScan()) return
      if (e.dataTransfer?.files.length) { e.preventDefault(); uploadFiles([...e.dataTransfer.files]) }
    }
    window.addEventListener('dragover', onDrag); window.addEventListener('dragleave', onLeave); window.addEventListener('drop', onDrop)
    return () => { window.removeEventListener('dragover', onDrag); window.removeEventListener('dragleave', onLeave); window.removeEventListener('drop', onDrop) }
  }, [])
  return (
    <>
      <label className="btn primary upload" title={t('uploadHint')}>
        {t('upload')}
        <UploadTarget />
        <input type="file" multiple className="sr-only" onChange={e => { uploadFiles([...(e.target.files ?? [])]); e.target.value = '' }} />
      </label>
      {over && <div className="dropzone">{t('dropHere')}<UploadTarget className="upload-target big" /></div>}
    </>
  )
}

// The AI symbol at the right inside the field: shown only when a question would get an answer from the language model
// (GET /me ask_ready, the rules of the command `ask`); a click asks the text as a question (the documents page answers).
function SearchBox() {
  const nav = useNavigate()
  const [params] = useSearchParams()
  const [q, setQ] = useState(params.get('q') ?? '')
  const ai = !!useMe()?.ask_ready
  const input = useRef<HTMLInputElement>(null)
  const ask = () => { if (q.trim()) nav(`/documents?q=${encodeURIComponent(q)}&ask=1`); else input.current?.focus() }
  return (
    <form className={`search${ai ? ' with-ai' : ''}`} role="search" onSubmit={e => { e.preventDefault(); nav(`/documents?q=${encodeURIComponent(q)}`) }}>
      <input ref={input} type="search" value={q} placeholder={t('search')} aria-label={t('search')} onChange={e => setQ(e.target.value)} />
      {ai && <>
        <button type="button" className="search-ai" aria-label={t('aiSearchLabel')} aria-describedby="search-ai-tip" onClick={ask}>
          <span aria-hidden="true">✦</span>{t('aiSearchBadge')}
        </button>
        <span className="search-ai-tip" id="search-ai-tip" role="tooltip">{t('aiSearchHint')}</span>
      </>}
    </form>
  )
}

const Icon = ({ d, size = 22 }: { d: string; size?: number }) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>

// Symbols of the main menu (sidebar and phone bar share them).
const ICON = {
  stack: 'M4 7h16v13H4zM7 3h10', documents: 'M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4', tasks: 'M4 7h16M4 12h16M4 17h10',
  objects: 'M3 11l9-7 9 7M5 9.5V20h14V9.5M10 20v-5h4v5', scan: 'M4 8V5h3M17 4h3v4M20 16v4h-3M7 20H4v-4M9 12a3 3 0 106 0 3 3 0 00-6 0',
  settings: 'M12 15a3 3 0 100-6 3 3 0 000 6zM19 12a7 7 0 00-.1-1l2-1.6-2-3.4-2.4 1a7 7 0 00-1.7-1L14.5 3h-5l-.3 2.5a7 7 0 00-1.7 1l-2.4-1-2 3.4 2 1.6a7 7 0 000 2l-2 1.6 2 3.4 2.4-1a7 7 0 001.7 1l.3 2.5h5l.3-2.5a7 7 0 001.7-1l2.4 1 2-3.4-2-1.6c.1-.3.1-.7.1-1z',
  help: 'M12 21a9 9 0 100-18 9 9 0 000 18zM9.5 9.5a2.5 2.5 0 115 .5c0 1.5-2.5 2-2.5 3.5M12 17h.01',
  info: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 11v6M12 7.5h.01', admin: 'M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6zM9 12l2 2 4-4', collapse: 'M15 6l-6 6 6 6', expand: 'M9 6l6 6-6 6',
  upload: 'M12 16V4M7 9l5-5 5 5M4 20h16', shared: 'M4 13h4l2 3h4l2-3h4M4 13l2-8h12l2 8v6H4z', waiting: 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2',
}
const MORE: [string, Key, string][] = [['/objects', 'obNav', ICON.objects], ['/settings', 'settings', ICON.settings], ['/help', 'help', ICON.help]]
const ADMIN: [string, Key, string] = ['/admin', 'administration', ICON.admin]  // administrators only

// Docs at home is reached over the VPN; on the road without it the installed app still opens. Then a banner says so,
// scans go over the personal intake link (remembered on the device, capture/queue.ts), else they wait in the queue.

type Boot = 'ok' | 'login' | 'password' | null

export default function App() {
  const [boot, setBoot] = useState<Boot>(null)
  const params = new URLSearchParams(location.search)
  // ?share=login: the server's /share had no session (no service worker); ?shared=n: the share waits on the device
  const share = params.get('share') === 'login', shared = params.has('shared')
  const start = useCallback(() => {
    loadMe().then(m => setBoot(m.must_change_password ? 'password' : 'ok'))
      .catch(e => {
        if (!(e instanceof ApiError && e.status === 401)) { setBoot('ok'); return }  // no answer: the app opens with the banner
        if (viaService(e.status, e.code) && reauth(e)) return  // the sign-in service in front shows its portal (M3)
        setBoot('login')
      })
  }, [])
  useEffect(() => { rememberIntake(rememberedIntake()); start() }, [start])
  if (boot === null) return null
  if (boot === 'login') return (
    <main className="auth-page" id="main">
      <Login note={shared ? t('shareInLogin') : share ? t('shareLogin') : undefined} onDone={() => {
        if (share) { history.replaceState(null, '', location.pathname); toast(t('shareAgain')) }
        start()
      }} />
      <DialogHost />
      <Toasts />
    </main>
  )
  if (boot === 'password') return <main className="auth-page" id="main"><ForcedPassword onDone={() => { toast(t('saved')); start() }} /><DialogHost /><Toasts /></main>
  return <Shell />
}

/** Sign-in or new password over the current page; the requests that waited run again afterwards. */
function Gate() {
  const gate = useGate()
  if (!gate) return null
  const done = () => { gateDone().catch(() => undefined) }  // another person: nothing that waited is repeated
  return (
    <Dialog label={gate === 'login' ? t('signIn') : t('passwordForcedTitle')} onClose={() => undefined} closable={false} className="gate">
      <p className="small muted" style={{ margin: '0 0 8px' }}>{gate === 'login' ? t('sessionExpired') : ''}</p>
      {gate === 'login' ? <Login onDone={done} /> : <ForcedPassword onDone={done} />}
    </Dialog>
  )
}

function OfflineBanner() {
  const reachable = useReachable()
  const [online, setOnline] = useState(() => navigator.onLine)
  useEffect(() => {
    const on = () => { setOnline(true); loadMe().catch(() => undefined) }
    const off = () => setOnline(false)
    window.addEventListener('online', on); window.addEventListener('offline', off)
    return () => { window.removeEventListener('online', on); window.removeEventListener('offline', off) }
  }, [])
  const was = useRef(true)
  useEffect(() => {
    // Back again: waiting scans go up, and the open page reloads what it shows.
    if (reachable && online && !was.current) { flush().then(r => { if (r.sent) toast(t('sent')) }).catch(() => undefined); changed() }
    was.current = reachable && online
  }, [reachable, online])
  const fallback = useFallbackState()
  if (reachable && online) return null
  const link = rememberedIntake()
  let host = ''
  try { host = link ? new URL(link).host : '' } catch { /* not a URL */ }
  // "over the intake" only once a scan actually went there (H1); before that the link is only a hope
  const how = !link ? t('offlineQueue') : fallback === 'ok' ? t('offlineIntake', host) : fallback === 'failed' ? t('rvOfflineIntakeFailed', host) : t('rvOfflineIntakeTry', host)
  return (
    <div className="offline-banner" role="status">
      <b>{t('offlineTitle')}</b>
      <span>{t('offlineVpn')} {how}</span>
      <button className="btn sm" onClick={() => { loadMe().catch(() => undefined) }}>{t('retry')}</button>
    </div>
  )
}

const TITLE: [RegExp, Key][] = [[/^\/$/, 'stack'], [/^\/documents$/, 'documents'], [/^\/tasks/, 'tasks'], [/^\/objects/, 'obNav'], [/^\/scan/, 'scan'], [/^\/settings/, 'settings'], [/^\/admin/, 'administration'], [/^\/help/, 'help'], [/^\/shared-inbox/, 'grpSharedInbox']]

function Shell() {
  useLang()  // a new language re-renders everything; nothing is remounted, so open input stays
  const info = useInfo()
  const waiting = usePending()
  // Scans the server refused for good wait for the person, not for the network: say so.
  const refused = waiting.filter(p => permanent(p.status)).length
  const waitLabel = refused ? t('queueRefused', refused) + (waiting.length > refused ? ' · ' + t('queueWaiting', waiting.length - refused) : '') : t('queueWaiting', waiting.length)
  const nav = useNavigate()
  const here = useLocation().pathname
  const [more, setMore] = useState(false)
  const moreActive = MORE.some(([to]) => here.startsWith(to)) || here.startsWith('/shared-inbox') || here.startsWith('/admin')
  const [showInfo, setShowInfo] = useStored('docs.statusLines')
  const [narrow, setNarrow] = useStored('docs.sideCollapsed')
  const mainRef = useRef<HTMLElement>(null)
  const first = useRef(true)
  useEffect(() => {
    const sync = () => { flush().then(r => { if (r.sent) { toast(t('sent')); changed('docs', 'counts') } }).catch(() => undefined) }
    sync()
    window.addEventListener('online', sync)
    return () => window.removeEventListener('online', sync)
  }, [])
  useEffect(() => {
    // Files opened with Docs from the file explorer ("Open with", installed app): onto the stack.
    const lq = (window as unknown as { launchQueue?: { setConsumer: (f: (p: { files?: { getFile: () => Promise<File> }[] }) => void) => void } }).launchQueue
    lq?.setConsumer(async params => { uploadFiles(await Promise.all((params.files ?? []).map(h => h.getFile()))) })
  }, [])
  useEffect(() => {
    // After a share from the phone: ?shared=n (waits in the queue, ShareIn asks) or ?stored=n (the server took it).
    const p = new URLSearchParams(location.search)
    if (!p.has('shared') && !p.has('stored')) return
    const n = Number(p.get('stored') ?? 0)
    if (n) { toast(t('uploaded', n)); changed('docs', 'counts') }
    p.delete('shared'); p.delete('stored')
    history.replaceState(null, '', location.pathname + (p.size ? `?${p}` : '') + location.hash)
  }, [])
  useEffect(() => { http.get<{ link?: string | null }>('/intake-link').then(j => rememberIntake(j?.link ?? null)).catch(() => undefined) }, [])
  // Unsaved changes in a form: links inside the app ask first (W12)
  useLeaveGuard(() => confirmDialog(t('rvUnsavedTitle'), { text: t('rvUnsavedHint'), ok: t('rvLeave'), danger: true }),
    to => { const u = new URL(to); if (u.hash.startsWith('#/')) location.hash = u.hash; else nav(u.pathname + u.search + u.hash) })
  useEffect(() => {
    // A new page: the tab title says where one is, and the focus moves to its heading (screen readers announce it).
    const k = TITLE.find(([re]) => re.test(here))?.[1]
    if (k) document.title = `${t(k)} · Docs`
    if (first.current) { first.current = false; return }
    setMore(false)
    const id = setTimeout(() => {
      const main = mainRef.current
      if (!main || main.contains(document.activeElement) && document.activeElement !== main) return
      const h = main.querySelector<HTMLElement>('h1')
      if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }) } else main.focus({ preventScroll: true })
    }, 60)
    return () => clearTimeout(id)
  }, [here])
  const c = info?.counts ?? {}
  const me = useMe()
  const items: [string, string, string, number?][] = [
    ['/', t('stack'), ICON.stack, c.stack], ['/documents', t('documents'), ICON.documents], ['/tasks', t('tasks'), ICON.tasks, (c.tasks ?? 0) + (c.proposals ?? 0)],
    ['/objects', t('obNav'), ICON.objects], ['/scan', t('scan'), ICON.scan, waiting.length || undefined],
    // the shared inbox of a central scanner: only for who may see it (the count is there only then)
    ...(c.shared_inbox !== undefined ? [['/shared-inbox', t('grpSharedInbox'), ICON.shared, c.shared_inbox] as [string, string, string, number?]] : []),
  ]
  const moreMenu: [string, Key, string][] = me?.is_admin ? [...MORE.slice(0, 2), ADMIN, ...MORE.slice(2)] : MORE
  const moreItems: [string, Key, string][] = c.shared_inbox !== undefined ? [['/shared-inbox', 'grpSharedInbox', ICON.shared], ...moreMenu] : moreMenu
  return (
    <div className={`app ${narrow ? 'narrow' : ''}`}>
      <a className="skip" href="#main" onClick={e => { e.preventDefault(); mainRef.current?.focus() }}>{t('skipToContent')}</a>
      <header className="top">
        <NavLink to="/" className="brand">Docs</NavLink>
        <SearchBox />
        <UploadButton />
      </header>
      <nav className="side" aria-label={t('mainMenu')}>
        {items.map(([to, label, icon, n]) => (
          <NavLink key={to} to={to} end={to === '/'} title={narrow ? label : undefined} className={({ isActive }) => (isActive ? 'active' : '')}>
            <Icon d={icon} size={21} /><span className="label">{label}</span>{n ? <b className="badge" aria-label={String(n)}>{n}</b> : null}
          </NavLink>
        ))}
        <div className="side-bottom">
          <NavLink to="/settings" title={narrow ? t('settings') : undefined} className={({ isActive }) => (isActive ? 'active' : '')}>
            <Icon d={ICON.settings} size={21} /><span className="label">{t('settings')}</span>
          </NavLink>
          {/* administrators only; the quarantine count (administrators only too) sits here and leads there */}
          {me?.is_admin && <NavLink to={c.quarantine ? '/admin/quarantine' : '/admin/people'} title={narrow ? t('administration') : undefined} className={here.startsWith('/admin') ? 'active' : ''}>
            <Icon d={ICON.admin} size={21} /><span className="label">{t('administration')}</span>
            {c.quarantine ? <b className="badge warn-badge" title={t('quarantineCount', c.quarantine)} aria-label={t('quarantineCount', c.quarantine)}>{c.quarantine}</b> : null}
          </NavLink>}
          <NavLink to="/help" title={narrow ? t('help') : undefined} className={({ isActive }) => (isActive ? 'active' : '')}>
            <Icon d={ICON.help} size={21} /><span className="label">{t('help')}</span>
          </NavLink>
          <button type="button" className={showInfo ? 'on' : ''} aria-pressed={showInfo} title={t('statusLines')} onClick={() => setShowInfo(!showInfo)}>
            <Icon d={ICON.info} size={21} /><span className="label">{t('status')}</span>
          </button>
        </div>
        <div className="sysinfo">
          {info && showInfo && !narrow && <>
            <div>{t('ocrEngine')}: {info.ocr.engine === 'off' ? t('off') : info.ocr.engine}{info.ocr.ocr_ai_name ? ` + ${info.ocr.ocr_ai_name}` : ''}</div>
            {!!info.ocr.ocr_languages?.length && <div>{t('ocrLangStatus', info.ocr.ocr_languages.join(', '))}</div>}
            {!!info.ocr.ocr_languages_missing?.length && <div className="warn">{t('ocrLangMissing', info.ocr.ocr_languages_missing.join(', '))}</div>}
            <div>{t('llm')}: {info.ocr.llm ? info.ocr.llm_name || t('on') : t('off')}</div>
            <div>{t('embeddings')}: {info.ocr.embeddings ? info.ocr.embed_name || t('on') : t('off')}</div>
            {/* the PDF renderer for web pages and Office files (profile render): off, reachable or not */}
            {info.render && <div className={info.render.configured && !info.render.reachable ? 'warn' : undefined}>{t('renderer')}: {!info.render.configured ? t('off') : info.render.reachable ? t('rendererUp') : t('rendererDown')}</div>}
            <div>{t('count', c.documents ?? 0)} · {fmtBytes(c.bytes ?? 0)}</div>
            {c.disk_free != null && <div>{t('diskFree', fmtBytes(c.disk_free))}</div>}
            {!!c.quarantine && <div className="warn">{t('quarantineCount', c.quarantine)}</div>}
            <div><a href="/docs" target="_blank" rel="noreferrer">{t('api')}</a> · v{info.version}</div>
          </>}
          {waiting.length > 0 && !narrow && <NavLink to="/scan" className="warn">{waitLabel}</NavLink>}
        </div>
        <button type="button" className="side-toggle" aria-label={narrow ? t('sideExpand') : t('sideCollapse')} title={narrow ? t('sideExpand') : t('sideCollapse')} onClick={() => setNarrow(!narrow)}>
          <Icon d={narrow ? ICON.expand : ICON.collapse} size={21} /><span className="label">{t('sideCollapse')}</span>
        </button>
      </nav>
      <main className="main" id="main" ref={mainRef} tabIndex={-1}>
        <OfflineBanner />
        <WhatsNewDialog />
        <ErrorBoundary key={here}>
          <Suspense fallback={<p className="muted loading" role="status">{t('loading')}</p>}>
            <Routes>
              <Route path="/" element={<StackPage />} />
              <Route path="/documents" element={<DocumentsPage />} />
              <Route path="/documents/:id" element={<DocumentPage />} />
              <Route path="/documents/:id/reply" element={<ReplyPage />} />
              <Route path="/tags" element={<Navigate to="/documents" replace />} />
              <Route path="/help" element={<HelpPage />} />
              <Route path="/help/:topic" element={<HelpPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="/settings/:tab" element={<SettingsPage />} />
              <Route path="/admin" element={<Navigate to="/admin/people" replace />} />
              <Route path="/admin/:tab" element={<AdminPage />} />
              <Route path="/tasks" element={<TasksPage />} />
              <Route path="/ask" element={<Navigate to="/documents" replace />} />
              <Route path="/objects" element={<ObjectsPage />} />
              <Route path="/objects/:id" element={<ObjectPage />} />
              <Route path="/accounts" element={<Navigate to="/objects" replace />} />
              <Route path="/scan" element={<CapturePage keepDefault={info?.keep_capture_metadata ?? true} />} />
              <Route path="/sources" element={<Navigate to="/settings/sources" replace />} />
              <Route path="/shared-inbox" element={<SharedInboxPage />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </ErrorBoundary>
      </main>
      <nav className="bottom" aria-label={t('phoneMenu')}>
        <NavLink to="/" end className={({ isActive }) => (isActive ? 'active' : '')}><Icon d={ICON.stack} />{t('stack')}</NavLink>
        <NavLink to="/documents" className={({ isActive }) => (isActive ? 'active' : '')}><Icon d={ICON.documents} />{t('documents')}</NavLink>
        <NavLink to="/scan" className="scan" aria-label={waiting.length ? `${t('scan')} · ${waitLabel}` : t('scan')}>
          <Icon d={ICON.scan} />{waiting.length > 0 && <b className="badge scan-badge" aria-hidden="true">{waiting.length}</b>}
        </NavLink>
        <NavLink to="/tasks" className={({ isActive }) => (isActive ? 'active' : '')}><Icon d={ICON.tasks} />{t('tasks')}</NavLink>
        <button className={`more-btn ${moreActive ? 'active' : ''}`} aria-expanded={more} aria-haspopup="dialog" onClick={() => setMore(!more)}><Icon d="M5 12h.01M12 12h.01M19 12h.01" />{t('more')}</button>
      </nav>
      {more && (
        <Dialog label={t('more')} onClose={() => setMore(false)} className="sheet-dlg">
          <nav className="sheet" aria-label={t('more')}>
            {moreItems.map(([to, label, d]) => (
              <NavLink key={to} to={to} onClick={() => setMore(false)} className={({ isActive }) => (isActive ? 'active' : '')}><Icon d={d} /><span>{t(label)}</span></NavLink>
            ))}
            <label className="sheet-item">
              <Icon d={ICON.upload} /><span>{t('uploadFiles')} <UploadTarget /></span>
              <input type="file" multiple className="sr-only" onChange={e => { const f = [...(e.target.files ?? [])]; e.target.value = ''; setMore(false); uploadFiles(f) }} />
            </label>
            {waiting.length > 0 && (
              <button type="button" className="sheet-item warn" onClick={() => { setMore(false); nav('/scan') }}><Icon d={ICON.waiting} /><span>{waitLabel}</span></button>
            )}
          </nav>
        </Dialog>
      )}
      <ShareIn />
      <Gate />
      <DialogHost />
      <Toasts />
    </div>
  )
}

