// Administration › Apps: the other apps of the suite (MiniERP, Vereinsheim …), decisions of 2026-12-13 and 2026-12-20.
// Each app reaches Docs with a service token of its own (acts as the app, never as a person, only that app's
// documents); who may read its documents in Docs, the app decides: Docs asks it at its link (address and can-read
// token). A link set in the server's environment is shown here but changed only there; a link set here keeps its token
// encrypted and never shows it again. A token made here is shown once; only its hash is stored (backend apps.py).
import { useRef, useState } from 'react'
import { api, type AppLink, type AppStatus, type AppToken } from '../api'
import { Dialog, confirmDialog } from '../components/Dialog'
import { Load } from '../components/Load'
import { useBusy, useLoad } from '../lib/hooks'
import { toast } from '../lib/toast'
import { fmtDate, t } from '../i18n'

const NO_LINK = { url: '', token: '' }

/** One app: its link (or that it has none) and its documents. */
function AppCard({ app, st, onEdit, onRemove, busy }: { app: string; st: AppStatus; onEdit: (l: AppLink) => void; onRemove: (l: AppLink) => void; busy: boolean }) {
  const ln = st.links.find(l => l.app === app)
  const n = st.documents[app]
  return (
    <div className="card col" style={{ gap: 6 }}>
      <b>{app}</b>
      {!ln?.url && <div className="small warn-text" role="status">{t('appsLinkNone', app)}</div>}
      {/* without sign-in Docs never asks an app (owner's decision of 2026-12-14): the address only, no "asks" */}
      {ln?.url && <div className="small">{t(ln.asks ? 'appsLinkAsks' : 'appsLinkAddress', ln.url)}</div>}
      {ln?.url && !ln.token && <div className="small warn-text" role="status">{t('appsLinkNoToken', app)}</div>}
      {ln?.url && st.no_sign_in && <div className="small warn-text" role="status">{t('appsNoSignIn')}</div>}
      {app === 'erp' && st.erp_attached && <div className="small muted">{t('appsErpFileService')}</div>}
      {n !== undefined && <div className="small">{t('appsDocs', app, String(n), String(st.unbound[app] ?? 0))}</div>}
      {ln?.source === 'env' && <div className="small muted">{t('appsLinkEnv', `${ln.env_url}, ${ln.env_token}`)}</div>}
      {ln?.source === 'settings' && (
        <div className="row" style={{ gap: 8, alignItems: 'center' }}>
          <span className="small muted grow">{t('appsLinkSet', ln.by ?? '?', ln.at ? fmtDate(ln.at, true) : '?')}</span>
          <button className="btn sm ghost" disabled={busy} onClick={() => onEdit(ln)}>{t('appsLinkEdit')}</button>
          <button className="btn sm ghost danger" disabled={busy} onClick={() => onRemove(ln)}>{t('appsLinkRemove')}</button>
        </div>
      )}
    </div>
  )
}

export function AppsPage() {
  const status = useLoad(() => api.apps(), [])
  const [busy, run] = useBusy()
  const [nu, setNu] = useState({ app: 'erp', name: '' })
  const [link, setLink] = useState({ app: '', ...NO_LINK })
  const tokenField = useRef<HTMLInputElement>(null)
  // "Change": the form below takes the app and its address; the token is entered again only for a new address
  const edit = (ln: AppLink) => {
    setLink({ app: ln.app, url: ln.url ?? '', token: '' })
    tokenField.current?.scrollIntoView({ block: 'center' })
    tokenField.current?.focus()
  }
  const [made, setMade] = useState<(AppToken & { token: string }) | null>(null)
  const revoke = async (tk: AppToken) => {
    if (!await confirmDialog(t('appsRevokeAsk', tk.name), { text: t('appsRevokeHint'), ok: t('appsRevoke'), danger: true })) return
    await run(async () => { await api.revokeAppToken(tk.id); status.reload() }, t('appsRevoked', tk.name))
  }
  const removeLink = async (ln: AppLink) => {
    if (!await confirmDialog(t('appsLinkRemoveAsk', ln.app), { text: t('appsLinkRemoveHint', ln.app), ok: t('appsLinkRemove'), danger: true })) return
    await run(async () => { await api.removeAppLink(ln.app); status.reload() }, t('appsLinkRemoved', ln.app))
  }
  const saveLink = () => run(async () => {
    await api.setAppLink(link.app.trim().toLowerCase(), link.url.trim(), link.token.trim())
    setLink({ app: '', ...NO_LINK })
    status.reload()
  }, t('appsLinkSaved', link.app.trim().toLowerCase()))
  return (
    <section className="col" style={{ gap: 14, maxWidth: 980 }}>
      <h2>{t('appsNav')}</h2>
      <div className="small muted">{t('appsHint')}</div>
      <Load state={status}>{st => {
        // every app Docs knows of: with a link, with documents or with a service token
        const apps = [...new Set([...st.links.map(l => l.app), ...Object.keys(st.documents), ...st.env_apps, ...st.tokens.map(x => x.app)])].sort()
        return <>
          <h3>{t('appsLinks')}</h3>
          {apps.length === 0 && <p className="muted small">{t('appsNoApps')}</p>}
          {apps.map(app => <AppCard key={app} app={app} st={st} busy={busy}
            onEdit={edit} onRemove={ln => { removeLink(ln).catch(() => undefined) }} />)}
          {st.link_problems.length > 0 && <div className="small warn-text" role="status">{t('appsLinkEnvBad', st.link_problems.join(', '))}</div>}
          <div className="small muted">{t('appsBind', String(st.bind_hours))}</div>
          <form className="card col" style={{ gap: 8 }} onSubmit={e => { e.preventDefault(); saveLink() }}>
            <b>{t('appsLinkForm')}</b>
            <div className="small muted">{t('appsLinkFormHint')}</div>
            <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
              <input className="field" style={{ width: 140 }} autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder={t('appsApp')} aria-label={t('appsApp')} value={link.app} onChange={e => setLink({ ...link, app: e.target.value })} />
              <input className="field grow" style={{ minWidth: 220 }} type="url" inputMode="url" autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder={t('appsLinkUrl')} aria-label={t('appsLinkUrl')} value={link.url} onChange={e => setLink({ ...link, url: e.target.value })} />
              <input ref={tokenField} className="field" style={{ width: 240 }} type="password" autoComplete="new-password" spellCheck={false} placeholder={t('appsLinkToken')} aria-label={t('appsLinkToken')} value={link.token} onChange={e => setLink({ ...link, token: e.target.value })} />
              <button className="btn" disabled={busy || !link.app.trim() || !link.url.trim()}>{t('appsLinkSave')}</button>
            </div>
          </form>
          <h3>{t('appsTokens')}</h3>
          {st.env_apps.length > 0 && <div className="small muted">{t('appsEnv', st.env_apps.join(', '))}</div>}
          {st.env_problems.length > 0 && <div className="small warn-text">{t('appsEnvBad', st.env_problems.join(', '))}</div>}
          {st.tokens.length === 0 && <p className="muted small">{t('appsNone')}</p>}
          {st.tokens.map(tk => (
            <div key={tk.id} className="card row">
              <b className="grow">{tk.name}</b>
              <span className="small muted">{[tk.app, t('appsMade', fmtDate(tk.created_at)), tk.last_used_at ? t('appsUsed', fmtDate(tk.last_used_at, true)) : t('appsNever')].join(' · ')}</span>
              <button className="btn sm ghost danger" disabled={busy} onClick={() => { revoke(tk).catch(() => undefined) }}>{t('appsRevoke')}</button>
            </div>
          ))}
        </>
      }}</Load>
      <form className="row" onSubmit={e => { e.preventDefault(); run(async () => { setMade(await api.createAppToken(nu.app.trim(), nu.name.trim())); setNu({ app: 'erp', name: '' }); status.reload() }) }}>
        <input className="field" style={{ width: 120 }} autoComplete="off" autoCapitalize="none" spellCheck={false} placeholder={t('appsApp')} aria-label={t('appsApp')} value={nu.app} onChange={e => setNu({ ...nu, app: e.target.value })} />
        <input className="field" style={{ width: 240 }} autoComplete="off" placeholder={t('appsLabel')} aria-label={t('appsLabel')} value={nu.name} onChange={e => setNu({ ...nu, name: e.target.value })} />
        <button className="btn" disabled={busy || !nu.app.trim() || !nu.name.trim()}>{t('appsCreate')}</button>
      </form>
      {made && (
        <Dialog labelledBy="apps-made" onClose={() => setMade(null)} className="ask">
          <div className="col">
            <h2 id="apps-made">{t('appsCreated', made.app)}</h2>
            <code className="mono" style={{ wordBreak: 'break-all' }}>{made.token}</code>
            <p className="small warn-text" style={{ margin: 0 }}>{t('appsCreatedHint')}</p>
            <div className="row dlg-actions">
              <button className="btn ghost" onClick={() => { navigator.clipboard?.writeText(made.token).then(() => toast(t('copied'))).catch(() => undefined) }}>{t('copy')}</button>
              <button className="btn primary" autoFocus onClick={() => setMade(null)}>{t('done')}</button>
            </div>
          </div>
        </Dialog>
      )}
    </section>
  )
}
